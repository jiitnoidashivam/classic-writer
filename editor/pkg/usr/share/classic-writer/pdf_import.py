"""Reconstruct editable document elements from Poppler positions and page rules."""
import csv,io,re,subprocess,shutil,sys
from pathlib import Path
from xml.etree import ElementTree as ET
from dataclasses import dataclass
from bisect import bisect_right
from PIL import Image
from PyQt5.QtCore import Qt
from PyQt5.QtGui import (QTextCursor,QTextDocument,QTextBlockFormat,QTextCharFormat,
                         QFont,QColor,QImage,QTextFormat,QTextLength)
from objects import add_image,table_format
from files import PAGES

from paths import tool,compact
def run(args,timeout=100,data=None):
    try:
        result=subprocess.run([tool(args[0]),*args[1:]],creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0),input=data,capture_output=True,timeout=timeout)
    except FileNotFoundError:
        raise ValueError('Missing conversion utility: '+args[0]+'. Install the recommended package.')
    if result.returncode:
        raise ValueError(result.stderr.decode('utf8','replace')[-450:] or 'Conversion failed.')
    return result.stdout

@dataclass
class Item:
    x:float
    y:float
    width:float
    height:float
    text:str=''
    fmt:object=None
    image:object=None
    cells:object=None
    widths:object=None
    row_heights:object=None

def lines(items):
    rows=[]
    for item in sorted(items,key=lambda t:t.y+t.height/2):
        if not rows or abs(item.y+item.height/2-rows[-1][0].y-rows[-1][0].height/2)>max(3,.4*max(rows[-1][0].height,item.height)):
            rows.append([])
        rows[-1].append(item)
    return [sorted(row,key=lambda t:t.x) for row in rows]

def strokes(im):
    # Find continuous rules, compress adjacent pixels of a thick line.
    width,height=im.size
    data=im.tobytes()
    runs=re.compile(b'\x00{32,}')
    found={}
    for y in range(height):
        for m in runs.finditer(data,y*width,(y+1)*width):
            a,b=m.start()-y*width,m.end()-y*width
            key=(a//5,b//5)
            seq=found.setdefault(key,[])
            if seq and y<=seq[-1]+3:continue
            seq.append(y)
    return found

def rules(im):
    im=im.convert('L').point(lambda p:0 if p<198 else 255)
    hor=strokes(im);ver=strokes(im.transpose(getattr(Image,"Transpose",Image).TRANSPOSE))
    for (a,b),ys in hor.items():
        if len(ys)<3:continue
        for (c,d),xs in ver.items():
            if len(xs)<3 or len(xs)>81 or len(ys)>1001:continue
            if max(abs(xs[0]-a*5),abs(xs[-1]-b*5),abs(ys[0]-c*5),abs(ys[-1]-d*5))<=8:
                yield xs,ys

def group_tables(items,im):
    for xs,ys in rules(im):
        inside=[];cells=[[[] for _ in xs[1:]] for _ in ys[1:]]
        for t in items:
            x,y=t.x+t.width/2,t.y+t.height/2
            if t.cells is not None or not(xs[0]<=x<xs[-1] and ys[0]<=y<ys[-1]):continue
            cells[bisect_right(ys,y)-1][bisect_right(xs,x)-1].append(t)
            inside.append(t)
        if len(inside)<2:continue
        ids={id(t) for t in inside}
        items[:]=[t for t in items if id(t) not in ids]
        items.append(Item(xs[0],ys[0],xs[-1]-xs[0],ys[-1]-ys[0],cells=cells,widths=[b-a for a,b in zip(xs,xs[1:])],row_heights=[b-a for a,b in zip(ys,ys[1:])]))
    # Borderless rows need repeated column starts, generous gutters and compact cells.
    rows=lines(t for t in items if t.text)
    i=0
    while i<len(rows):
        first=rows[i];j=i
        if 2<=len(first)<=16 and all(t.width<im.width*.45 for t in first):
            while j<len(rows):
                row=rows[j]
                if len(row)!=len(first) or any(abs(t.x-u.x)>7 for t,u in zip(first,row)):break
                if any(v.x-u.x-u.width<15 for u,v in zip(row,row[1:])):break
                if j>i and row[0].y-rows[j-1][0].y>max(56,3*row[0].height):break
                j+=1
        if j-i>=3:
            cells=[[[t] for t in row] for row in rows[i:j]]
            ids={id(t) for row in rows[i:j] for t in row}
            items[:]=[t for t in items if id(t) not in ids]
            steps=[rows[v][0].y-rows[v-1][0].y for v in range(i+1,j)]
            items.append(Item(first[0].x,first[0].y,0,0,cells=cells,row_heights=steps+[steps[-1]]));i=j
        else:i+=1

def style(font,node):
    f=QTextCharFormat()
    name=font.get('family','').split('+')[-1]
    family=re.sub(r'[-,](bold|italic|regular|oblique|medium|light).*','',name,flags=re.I)
    if family:f.setFontFamily({'Helvetica':'Liberation Sans','Times-Roman':'Liberation Serif','Courier':'Liberation Mono'}.get(family,family))
    f.setFontPointSize(max(5,min(144,round(float(font.get('size',16))*1.5)/2)))
    if node.find('.//b') is not None or 'bold' in name.lower():f.setFontWeight(QFont.Bold)
    if node.find('.//i') is not None or re.search('italic|oblique',name,re.I):f.setFontItalic(True)
    ink=QColor(font.get('color','#000000'))
    if ink.isValid():f.setForeground(ink)
    link=node.find('.//a')
    if link is not None and link.get('href','').startswith(('https://','http://','mailto:')):
        f.setAnchor(True);f.setAnchorHref(link.get('href'));f.setFontUnderline(True)
    return f

def ocr(page):
    if compact():
        from compact_pdf import words
        result=[]
        try:rows=words(int(page))
        except RuntimeError:return []
        for left,top,right,bottom,text,*_ in rows:
            f=QTextCharFormat();f.setFontPointSize(max(8,min(30,bottom-top)))
            result.append(Item(left*4/3,top*4/3,(right-left)*4/3,(bottom-top)*4/3,text,f))
        return result
    if not shutil.which(tool('tesseract')):return []
    langs=run(['tesseract','--list-langs']).decode().split()
    language='+'.join(x for x in ('eng','hin') if x in langs)
    if not language:return []
    run(['pdftoppm','-f',page,'-l',page,'-singlefile','-r','240','-gray','source.pdf','scan'])
    data=run(['tesseract','scan.pgm','stdout','-l',language,'--psm','6','tsv'],180)
    result=[]
    for row in csv.DictReader(io.StringIO(data.decode()),delimiter='\t',quoting=csv.QUOTE_NONE):
        text=(row.get('text') or '').strip()
        if not text or row['level']!='5':continue
        x,y,w,h=[int(row[k])/2.5 for k in ('left','top','width','height')]
        f=QTextCharFormat();f.setFontPointSize(max(8,min(30,round(h*.91))))
        result.append(Item(x,y,w,h,text,f))
    return result

def insert_inline(cur,row,available):
    prev=None
    for t in row:
        if t.image is not None:
            img=QImage(str(t.image))
            if img.isNull():raise ValueError('A PDF image could not be decoded.')
            scale=min(1,available/max(1,t.width),900/max(1,t.height))
            add_image(cur,img,max(1,t.width*scale),max(1,t.height*scale))
        elif t.text:
            if prev and not prev.text.endswith(' ') and not t.text.startswith(' ') and t.x-prev.x-prev.width>1.5:
                cur.insertText(' ',t.fmt)
            cur.insertText(t.text,t.fmt)
        prev=t

def ordered_events(items,available):
    events=[(r[0].y,r[0].x,r) for r in lines(t for t in items if t.text)]
    events.extend((t.y,t.x,[t]) for t in items if not t.text)
    # A sustained wide centre gutter between long text runs is a two-column region.
    pairs=[]
    for y,x,row in sorted(events,key=lambda v:v[:2]):
        split=next((i for i in range(1,len(row)) if row[i].x-row[i-1].x-row[i-1].width>available*.04 and
                    row[i].x>available*.48 and row[i].x<available*.75),None)
        if split and sum(len(t.text) for t in row)>55:pairs.append((y,row[split].x))
    if len(pairs)>=3 and max(x for y,x in pairs)-min(x for y,x in pairs)<14:
        boundary=min(x for y,x in pairs)-10
        top,bottom=pairs[0][0],pairs[-1][0]
        regions=[[],[],[],[]]
        for y,x,row in events:
            if y<top or y>bottom:regions[0 if y<top else 3].append((y,x,row))
            else:
                for j,part in enumerate(([v for v in row if v.x<boundary],[v for v in row if v.x>=boundary])):
                    if part:regions[j+1].append((y,part[0].x,part))
        return [v for region in regions for v in sorted(region,key=lambda v:v[:2])]
    return sorted(events,key=lambda v:v[:2])

def emit_page(cur,items,available,new_page):
    events=ordered_events(items,available)
    need_block=bool(new_page)
    previous=None
    for _,__,row in events or [(0,0,[Item(0,0,0,0)])]:
        t=row[0]
        bf=QTextBlockFormat()
        if new_page:bf.setPageBreakPolicy(QTextFormat.PageBreak_AlwaysBefore)
        gap=t.y-previous.y-previous.height if previous else 0
        if gap>5:bf.setTopMargin(min(28,gap))
        last=row[-1]
        span=last.x+last.width-t.x
        center=(t.x+last.x+last.width)/2
        if not t.cells and span<available*.88 and abs(center-available*.56)<available*.032:
            bf.setAlignment(Qt.AlignCenter)
        join=(previous and previous.text and t.text and not new_page and
              -4<=gap<max(6,t.height*.5) and abs(t.x-previous.x)<10 and
              previous.width>available*.62 and abs(previous.height-t.height)<3 and
              not re.match(r'^(?:[•●▪]|[0-9]+[.)] )',t.text))
        if join:
            if not previous.text.endswith(('-', ' ')):cur.insertText(' ',t.fmt)
        elif need_block:cur.insertBlock(bf,QTextCharFormat())
        else:cur.setBlockFormat(bf)
        new_page=False
        if t.cells:
            fmt=table_format()
            if not t.widths:fmt.setBorder(0)
            if t.widths:
                fmt.setColumnWidthConstraints([QTextLength(QTextLength.PercentageLength,100*x/sum(t.widths)) for x in t.widths])
            fmt.setProperty(QTextFormat.UserProperty+710,round(min(available,t.width or available)*15))
            table=cur.insertTable(len(t.cells),len(t.cells[0]),fmt)
            for i,cells in enumerate(t.cells):
                for j,cell in enumerate(cells):
                    q=table.cellAt(i,j).firstCursorPosition()
                    if t.row_heights:
                        h=t.row_heights[i]
                        b=QTextBlockFormat()
                        pad=min(36,max(0,(h-max((v.height for v in cell),default=16)-4)/2))
                        b.setTopMargin(pad);b.setBottomMargin(pad)
                        q.setBlockFormat(b)
                    for k,r in enumerate(lines(cell)):
                        if k:q.insertText(chr(8232))
                        insert_inline(q,r,available/len(cells))
            cur.movePosition(QTextCursor.End);need_block=False
        else:
            insert_inline(cur,row,available);need_block=True
        previous=Item(t.x,t.y,span,t.height,''.join(v.text for v in row))

def load_pdf(doc):
    if compact():
        from compact_pdf import layout,raster
        root=layout()
    else:
        run(['pdftohtml','-xml','-zoom','1.333333','-nomerge','-hidden','-fontfullname','source.pdf','layout.xml'],180)
        root=ET.parse('layout.xml').getroot()
    pages=root.findall('page')
    if not pages:raise ValueError('No pages found in the PDF.')
    fonts={};cur=QTextCursor(doc);notes=set()
    for i,page in enumerate(pages):
        num=str(i+1);width,height=[int(page.get(k)) for k in ('width','height')]
        if sys.stdout:print('Reading page '+num+' of '+str(len(pages)),flush=True)
        if width*height>25000000 or min(width,height)<1:raise ValueError('PDF page dimensions exceed the conversion limit.')
        if i and (width,height)!=first_size:notes.add('Mixed page sizes converted to the first size.')
        if not i:
            first_size=width,height
            size=sorted((width*15,height*15))
            doc.setProperty('Size',min(PAGES,key=lambda k:sum(abs(a-b) for a,b in zip(size,PAGES[k]))))
            doc.setProperty('Orientation','Landscape' if width>height else 'Portrait')
            doc.setProperty('marginTwips',round(min(48,width*.06,height*.06)*15))
        fonts.update({f.get('id'):f for f in page.findall('fontspec')})
        items=[]
        for n in page:
            if n.tag not in ('text','image'):continue
            t=Item(*(float(n.get(k)) for k in ('left','top','width','height')))
            if n.tag=='text':
                t.text=''.join(n.itertext()).replace('\xa0',' ')
                if not t.text.strip():continue
                t.fmt=style(fonts.get(n.get('font'),{}),n)
            else:
                t.image=Path(n.get('src')).name
                if not Path(t.image).is_file():continue
            items.append(t)
        if compact():raster('source.pdf',i+1,'raster',96,gray=True)
        else:run(['pdftoppm','-f',num,'-l',num,'-r','96','-singlefile','-gray','source.pdf','raster'])
        with Image.open('raster.pgm') as im:
            large=[t for t in items if t.image and t.width*t.height>.7*width*height]
            if not any(t.text for t in items) and (large or not items) and im.getextrema()[0]<200:
                try:words=ocr(num)
                except (ValueError,subprocess.TimeoutExpired):words=[]
                if words:
                    items=[t for t in items if t not in large]+words
                    notes.add('OCR used. Check spelling and numbers.')
                elif not items:
                    name='fallback'+num+'.png'
                    if compact():raster('source.pdf',i+1,'fallback'+num,144,png=True)
                    else:run(['pdftoppm','-f',num,'-l',num,'-r','144','-singlefile','-png','source.pdf','fallback'+num])
                    items=[Item(0,0,width,height,image=name)]
                    notes.add('Unrecognized pages kept as images.')
                else:notes.add('Scanned pages kept as images.')
            elif large and any(t.text for t in items):
                items=[t for t in items if t not in large]
                notes.add('Page-sized backgrounds omitted to avoid duplicate text.')
            group_tables(items,im)
        if not i:
            left=min((t.x for t in items if t.text or t.cells),default=width*.06)
            margin=max(12,min(left,width*.12,height*.12,96))
            doc.setProperty('marginTwips',round(margin*15))
        emit_page(cur,items,width-doc.property('marginTwips')/7.5,i>0)
        Path('raster.pgm').unlink(missing_ok=True)
        for node in page.findall('image'):
            name=Path(node.get('src')).name
            if name.startswith('layout-'):Path(name).unlink(missing_ok=True)
    return sorted(notes)
