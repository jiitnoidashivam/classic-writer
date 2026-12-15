"""Small WordprocessingML reader/writer for paragraph-based documents."""
import os
import tempfile
import zipfile
from pathlib import Path
from objects import table_format,read_picture,write_picture,NS
from PyQt5.QtGui import QTextTable,QTextFormat,QTextListFormat
from xml.etree import ElementTree as E
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QColor, QBrush, QTextCharFormat, QTextBlockFormat, QTextCursor, QFont

W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
REL = 'http://schemas.openxmlformats.org/package/2006/relationships'
CONTENT = 'http://schemas.openxmlformats.org/package/2006/content-types'
E.register_namespace('w', W)
def w(name):
    return '{%s}%s' % (W,name)
def put(parent,name,**attrs):
    return E.SubElement(parent,w(name),{w(k):str(v) for k,v in attrs.items()})
def value(obj,key,attribute='val'):
    el=obj.find(w(key)) if obj is not None else None
    return el.get(w(attribute)) if el is not None else None
def xml(el):
    return E.tostring(el,encoding='utf-8',xml_declaration=True)

PAGES={'A4':(11906,16838),'Letter':(12240,15840),'Legal':(12240,20160),'A5':(8391,11906),'A3':(16838,23811),'A6':(5953,8391),'B5 (ISO)':(9978,14173),'Tabloid':(15840,24480),'Executive':(10440,15120)}
from PyQt5.QtGui import QPageSize
for _index in range(QPageSize.LastPageSize+1):
    if _index==QPageSize.Custom:continue
    _page=QPageSize(_index)
    if _page.isValid():
        _mm=_page.size(QPageSize.Millimeter)
        _size=tuple(sorted(round(x*1440/25.4) for x in (_mm.width(),_mm.height())))
        if not any(max(abs(x-y) for x,y in zip(_size,s))<4 for s in PAGES.values()):
            PAGES.setdefault(_page.name(),_size)
DOC_PROPERTIES=('marginTwips','Header','Footer','PageNumber','Orientation','Size','Title','Author','Subject','Keywords','sources')
def copy_properties(source,target):
    for key in DOC_PROPERTIES:target.setProperty(key,source.property(key))
def read_docx(path,document):
    with zipfile.ZipFile(path) as z:
        info=z.getinfo('word/document.xml')
        if info.file_size>32*1024*1024:
            raise ValueError('Document XML exceeds the supported size (32 MB).')
        body=E.fromstring(z.read(info)).find(w('body'))
        if body is None:raise ValueError('Missing document body.')
        relname='word/_rels/document.xml.rels'
        rels={el.get('Id'):el.get('Target') for el in E.fromstring(z.read(relname)) if el.get('TargetMode')!='External'} if relname in z.namelist() else {}
        links={el.get('Id'):el.get('Target') for el in E.fromstring(z.read(relname)) if el.get('Type')==NS['r']+'/hyperlink'} if relname in z.namelist() else {}
        import json
        if 'customXml/cwSources.xml' in z.namelist():
            entries=E.fromstring(z.read('customXml/cwSources.xml'))
            document.setProperty('sources',json.dumps([[el.findtext(k,'') for k in ('author','year','title')] for el in entries.findall('source')]))
        comments={}
        if 'word/comments.xml' in z.namelist():
            for note in E.fromstring(z.read('word/comments.xml')):
                comments[note.get(w('id'))]=' '.join(t.text or '' for t in note.iter(w('t')))
        notes={}
        for kind in ('footnote','endnote'):
            name='word/'+kind+'s.xml'
            if name in z.namelist():
                for el in E.fromstring(z.read(name)):notes[kind,el.get(w('id'))]=' '.join(t.text or '' for t in el.iter(w('t')))
        if 'docProps/core.xml' in z.namelist():
            cp=E.fromstring(z.read('docProps/core.xml'))
            for el in cp:
                name={'title':'Title','creator':'Author','subject':'Subject','keywords':'Keywords'}.get(el.tag.split('}')[-1])
                if name:document.setProperty(name,el.text or '')
        numbers={}
        if 'word/numbering.xml' in z.namelist():
            nr=E.fromstring(z.read('word/numbering.xml'));abstract={a.get(w('abstractNumId')):value(a.find(w('lvl')),'numFmt') for a in nr.findall(w('abstractNum'))}
            numbers={n.get(w('numId')):abstract.get(value(n,'abstractNumId')) for n in nr.findall(w('num'))}
        section=body.find(w('sectPr'));margin=value(section,'pgMar','left')
        if margin and margin.isdigit():document.setProperty('marginTwips',int(margin))
        for name in ('Header','Footer'):
            ref=section.find(w(name.lower()+'Reference')) if section is not None else None
            if ref is not None:
                from posixpath import normpath,join
                target=rels.get(ref.get('{'+NS['r']+'}id'))
                if target:
                    part=E.fromstring(z.read(normpath(join('word',target)).lstrip('/')))
                    document.setProperty(name,' '.join(t.text or '' for t in part.iter(w('t')) if t.text))
                    if name=='Footer' and any('PAGE' in el.get(w('instr'),'').split() for el in part.iter(w('fldSimple'))):document.setProperty('PageNumber',True)
        width=value(section,'pgSz','w');height=value(section,'pgSz','h')
        if width and height and width.isdigit() and height.isdigit():
            x,y=int(width),int(height);document.setProperty('Orientation','Landscape' if x>y else 'Portrait')
            document.setProperty('Size',min(PAGES,key=lambda k:sum(abs(a-b) for a,b in zip(sorted((x,y)),PAGES[k]))))
        number_lists={}
        cursor=QTextCursor(document);need_block=False
        for item in body:
            if item.tag==w('sectPr'):continue
            if item.tag==w('p'):
                if need_block:cursor.insertBlock()
                read_paragraph(item,cursor,z,rels,comments,numbers,links,notes,number_lists);need_block=True
            elif item.tag==w('tbl'):
                rows=item.findall(w('tr'))
                cells=[row.findall(w('tc')) for row in rows]
                if not cells or not cells[0] or any(len(row)!=len(cells[0]) for row in cells) or item.find('.//'+w('gridSpan')) is not None or item.find('.//'+w('vMerge')) is not None:
                    raise ValueError('Merged or irregular tables are not supported.')
                fmt=table_format()
                edges=item.find(w('tblPr')+'/'+w('tblBorders'))
                if edges is not None and len(edges) and all(el.get(w('val')) in ('none','nil') for el in edges):fmt.setBorder(0)
                widths=[int(v.get(w('w'),'0')) if v.get(w('w'),'0').isdigit() else 0 for v in item.findall(w('tblGrid')+'/'+w('gridCol'))]
                if widths and 0<sum(widths)<100000:fmt.setProperty(QTextFormat.UserProperty+710,sum(widths))
                if len(widths)==len(cells[0]) and min(widths)>0:
                    from PyQt5.QtGui import QTextLength
                    fmt.setColumnWidthConstraints([QTextLength(QTextLength.PercentageLength,100*v/sum(widths)) for v in widths])
                table=cursor.insertTable(len(cells),len(cells[0]),fmt)
                for i,row in enumerate(cells):
                    for j,cell in enumerate(row):
                        if cell.find(w('tbl')) is not None:raise ValueError('Nested tables are not supported.')
                        qcell=table.cellAt(i,j);shade=value(cell.find(w('tcPr')),'shd','fill')
                        if shade and QColor('#'+shade).isValid():
                            fmt=qcell.format();fmt.setBackground(QColor('#'+shade));qcell.setFormat(fmt)
                        c=qcell.firstCursorPosition()
                        for k,para in enumerate(cell.findall(w('p'))):
                            if k:c.insertBlock()
                            read_paragraph(para,c,z,rels,comments,numbers,links,notes,number_lists)
                cursor=table.lastCursorPosition();cursor.movePosition(QTextCursor.NextBlock);need_block=False
            else:raise ValueError('Unsupported document block.')
        document.setModified(False)

def read_paragraph(p,cursor,z,rels,comments,numbers,links,notes,number_lists):
        bf=QTextBlockFormat()
        align=value(p.find(w('pPr')),'jc')
        bf.setAlignment({'center':Qt.AlignHCenter,'right':Qt.AlignRight,'both':Qt.AlignJustify}.get(align,Qt.AlignLeft))
        pp=p.find(w('pPr'))
        level=value(pp,'outlineLvl')
        if level and level.isdigit():bf.setHeadingLevel(min(6,int(level)+1))
        if pp is not None and pp.find(w('pageBreakBefore')) is not None:bf.setPageBreakPolicy(QTextFormat.PageBreak_AlwaysBefore)
        for attr,setter in [('before',bf.setTopMargin),('after',bf.setBottomMargin)]:
            val=value(pp,'spacing',attr)
            if val and val.isdigit():setter(int(val)/15)
        val=value(pp,'ind','left')
        if val and val.isdigit():bf.setLeftMargin(int(val)/15)
        right=value(pp,'ind','right')
        if right and right.isdigit():bf.setRightMargin(int(right)/15)
        hanging=value(pp,'ind','hanging')
        if hanging and hanging.isdigit():bf.setTextIndent(-int(hanging)/15)
        line=value(pp,'spacing','line')
        if line and line.isdigit():bf.setLineHeight(int(line)*100/240,QTextBlockFormat.ProportionalHeight)
        cursor.setBlockFormat(bf)
        num=pp.find(w('numPr')) if pp is not None else None
        if num is not None:
            numid=value(num,'numId')
            if numid in number_lists:number_lists[numid].add(cursor.block())
            else:number_lists[numid]=cursor.createList(QTextListFormat.ListDecimal if numbers.get(numid)!='bullet' else QTextListFormat.ListDisc)
        active=None
        parents={c:e for e in p.iter() for c in e}
        for r in p.iter():
            if r.tag==w('commentRangeStart'):active=r.get(w('id'));continue
            if r.tag==w('commentRangeEnd'):active=None;continue
            if r.tag!=w('r'):continue
            fmt=QTextCharFormat()
            rp=r.find(w('rPr'))
            if rp is not None:
                for key,callback in [('b',lambda b:fmt.setFontWeight(QFont.Bold if b else QFont.Normal)),('i',fmt.setFontItalic),('u',fmt.setFontUnderline),('strike',fmt.setFontStrikeOut)]:
                    if rp.find(w(key)) is not None: callback(value(rp,key) not in ('none','false','0','off'))
                size=value(rp,'sz')
                if size and size.isdigit() and 0<int(size)<=3276: fmt.setFontPointSize(int(size)/2)
                family=value(rp,'rFonts','ascii')
                if family:fmt.setFontFamily(family)
                for key,attr,setter in [('color','val',fmt.setForeground),('shd','fill',fmt.setBackground)]:
                    color=QColor('#'+(value(rp,key,attr) or ''))
                    if color.isValid():setter(QBrush(color))
            if active in comments:
                fmt.setProperty(QTextFormat.UserProperty+1,'import-'+active);fmt.setProperty(QTextFormat.UserProperty+2,comments[active]);fmt.setToolTip(comments[active])
            parent=parents.get(r)
            if parent is not None and parent.tag==w('hyperlink'):
                from objects import tag
                url=links.get(parent.get(tag('r:id')))
                if url:fmt.setAnchor(True);fmt.setAnchorHref(url);fmt.setFontUnderline(True)
            if rp is not None:
                if rp.find(w('smallCaps')) is not None:fmt.setFontCapitalization(QFont.SmallCaps)
                elif rp.find(w('caps')) is not None:fmt.setFontCapitalization(QFont.AllUppercase)
            vert=value(rp,'vertAlign')
            if vert in ('superscript','subscript'):fmt.setVerticalAlignment(QTextCharFormat.AlignSuperScript if vert=='superscript' else QTextCharFormat.AlignSubScript)
            for n in r:
                if n.tag in (w('footnoteReference'),w('endnoteReference')):
                    kind=n.tag.split('}')[-1].replace('Reference','');idx=n.get(w('id'));text=notes.get((kind,idx),'')
                    fmt.setVerticalAlignment(QTextCharFormat.AlignSuperScript);fmt.setProperty(QTextFormat.UserProperty+3,kind);fmt.setProperty(QTextFormat.UserProperty+4,text);fmt.setToolTip(text);cursor.insertText(idx or '*',fmt)
                elif n.tag==w('drawing'):read_picture(cursor,n,z,rels)
                elif n.tag==w('t'):cursor.insertText(n.text or '',fmt)
                elif n.tag==w('tab'):cursor.insertText('\t',fmt)
                elif n.tag in (w('br'),w('cr')):cursor.insertText('\u2028',fmt)

def write_docx(path,document):
    root=E.Element(w('document'));body=put(root,'body');images=[];comments=[];urls=[];lists={};notes={'footnote':[],'endnote':[]}
    def paragraph(parent,block):
        p=put(parent,'p')
        alignment=block.blockFormat().alignment()
        jc='center' if alignment & Qt.AlignHCenter else 'right' if alignment & Qt.AlignRight else 'both' if alignment & Qt.AlignJustify else 'left'
        pp=put(p,'pPr');put(pp,'jc',val=jc);bf=block.blockFormat()
        if bf.headingLevel():put(pp,'outlineLvl',val=bf.headingLevel()-1)
        if bf.pageBreakPolicy() & QTextFormat.PageBreak_AlwaysBefore:put(pp,'pageBreakBefore')
        spacing={'before':round(bf.topMargin()*15),'after':round(bf.bottomMargin()*15)}
        if bf.lineHeightType()==QTextBlockFormat.ProportionalHeight:spacing.update(line=round(bf.lineHeight()*2.4),lineRule='auto')
        put(pp,'spacing',**spacing);put(pp,'ind',left=round(bf.leftMargin()*15),right=round(bf.rightMargin()*15),hanging=max(0,round(-bf.textIndent()*15)))
        listing=block.textList()
        if listing:
            token=listing.objectIndex();numid=lists.setdefault(token,(len(lists)+1,listing.format().style()))[0]
            num=put(pp,'numPr');put(num,'ilvl',val=0);put(num,'numId',val=numid)
        it=block.begin()
        while not it.atEnd():
            f=it.fragment();it+=1
            if not f.isValid():continue
            fmt=f.charFormat();anchor=p;note=fmt.property(QTextFormat.UserProperty+1)
            if note:
                n=len(comments);comments.append(str(fmt.property(QTextFormat.UserProperty+2)));put(p,'commentRangeStart',id=n)
            if fmt.isAnchor() and fmt.anchorHref():
                urls.append(fmt.anchorHref());anchor=put(p,'hyperlink');anchor.set('{'+NS['r']+'}id','link'+str(len(urls)))
            r=put(anchor,'r');props=put(r,'rPr')
            if note:
                put(p,'commentRangeEnd',id=n);put(put(p,'r'),'commentReference',id=n)
            kind=fmt.property(QTextFormat.UserProperty+3)
            if kind in notes:
                notes[kind].append(fmt.property(QTextFormat.UserProperty+4) or '');put(r,kind+'Reference',id=len(notes[kind]));continue
            if fmt.isImageFormat():
                write_picture(document,fmt.toImageFormat(),put(r,'drawing'),images);continue
            if fmt.verticalAlignment() in (QTextCharFormat.AlignSuperScript,QTextCharFormat.AlignSubScript):put(props,'vertAlign',val='superscript' if fmt.verticalAlignment()==QTextCharFormat.AlignSuperScript else 'subscript')
            font=fmt.font().resolve(document.defaultFont())
            put(props,'rFonts',ascii=font.family(),hAnsi=font.family(),cs=font.family())
            put(props,'sz',val=max(1,round(font.pointSizeF()*2)));put(props,'szCs',val=max(1,round(font.pointSizeF()*2)))
            if font.capitalization()==QFont.SmallCaps:put(props,'smallCaps')
            if font.capitalization()==QFont.AllUppercase:put(props,'caps')
            if font.bold():put(props,'b')
            if font.italic():put(props,'i')
            if font.underline():put(props,'u',val='single')
            if font.strikeOut():put(props,'strike')
            for brush,key,attr in [(fmt.foreground(),'color','val'),(fmt.background(),'shd','fill')]:
                if brush.style()!=Qt.NoBrush:put(props,key,**{attr:brush.color().name()[1:].upper()})
            for idx,line in enumerate(f.text().split('\u2028')):
                if idx: put(r,'br')
                for i,part in enumerate(line.split('\t')):
                    if i:put(r,'tab')
                    if part:
                        t=put(r,'t');t.set('{http://www.w3.org/XML/1998/namespace}space','preserve');t.text=part
    it=document.rootFrame().begin()
    while not it.atEnd():
        frame=it.currentFrame();block=it.currentBlock()
        if isinstance(frame,QTextTable):
            tbl=put(body,'tbl');pr=put(tbl,'tblPr')
            table_width=frame.format().property(QTextFormat.UserProperty+710) or 9000
            put(pr,'tblW',w=table_width,type='dxa')
            borders=put(pr,'tblBorders')
            for side in ('top','left','bottom','right','insideH','insideV'):put(borders,side,val='single' if frame.format().border()>0 else 'nil',sz=4,color='999999')
            grid=put(tbl,'tblGrid')
            limits=frame.format().columnWidthConstraints()
            widths=[v.rawValue() for v in limits]
            if len(widths)!=frame.columns() or min(widths)<=0:widths=[1]*frame.columns()
            for weight in widths:put(grid,'gridCol',w=round(table_width*weight/sum(widths)))
            for i in range(frame.rows()):
                row=put(tbl,'tr')
                for j in range(frame.columns()):
                    cell=frame.cellAt(i,j);tc=put(row,'tc');b=cell.firstCursorPosition().block()
                    color=cell.format().background()
                    props=put(tc,'tcPr')
                    put(props,'tcW',w=round(table_width*widths[j]/sum(widths)),type='dxa')
                    if color.style()!=Qt.NoBrush:put(props,'shd',val='clear',fill=color.color().name()[1:])
                    while b.isValid() and b.position()<=cell.lastCursorPosition().position():
                        paragraph(tc,b);b=b.next()
        elif block.isValid():paragraph(body,block)
        it+=1
    sect=put(body,'sectPr');width,height=PAGES.get(document.property('Size'),PAGES['A4']);land=document.property('Orientation')=='Landscape';put(sect,'pgSz',w=height if land else width,h=width if land else height,orient='landscape' if land else 'portrait');margin=document.property('marginTwips') or 1440;put(sect,'pgMar',top=margin,bottom=margin,left=margin,right=margin)
    ct=E.Element('Types',xmlns=CONTENT)
    E.SubElement(ct,'Default',Extension='rels',ContentType='application/vnd.openxmlformats-package.relationships+xml')
    E.SubElement(ct,'Override',PartName='/word/document.xml',ContentType='application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml')
    rel=E.Element('Relationships',xmlns=REL)
    E.SubElement(rel,'Relationship',Id='rId1',Type='http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument',Target='word/document.xml')
    with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as z:
        links=E.Element('Relationships',xmlns=REL)
        def part(name,kind,element):
            E.SubElement(ct,'Override',PartName='/word/'+name+'.xml',ContentType='application/vnd.openxmlformats-officedocument.wordprocessingml.'+kind+'+xml')
            E.SubElement(links,'Relationship',Id=name,Type=NS['r']+'/'+name,Target=name+'.xml')
            z.writestr('word/'+name+'.xml',xml(element))
        core='http://schemas.openxmlformats.org/package/2006/metadata/core-properties';dc='http://purl.org/dc/elements/1.1/'
        props=E.Element('{'+core+'}coreProperties')
        for name,local in [('Title','title'),('Author','creator'),('Subject','subject'),('Keywords','keywords')]:
            val=document.property(name)
            if val:E.SubElement(props,'{'+(core if name=='Keywords' else dc)+'}'+local).text=val
        if document.property('sources'):
            import json
            entries=E.Element('sources')
            for source in json.loads(document.property('sources')):
                el=E.SubElement(entries,'source')
                for k,value in zip(('author','year','title'),source):E.SubElement(el,k).text=value
            z.writestr('customXml/cwSources.xml',xml(entries));E.SubElement(ct,'Override',PartName='/customXml/cwSources.xml',ContentType='application/xml')
            E.SubElement(links,'Relationship',Id='cwSources',Type=NS['r']+'/customXml',Target='../customXml/cwSources.xml')
        if len(props):
            z.writestr('docProps/core.xml',xml(props));E.SubElement(rel,'Relationship',Id='properties',Type=REL+'/metadata/core-properties',Target='docProps/core.xml')
            E.SubElement(ct,'Override',PartName='/docProps/core.xml',ContentType='application/vnd.openxmlformats-package.core-properties+xml')
        for name in ('Header','Footer'):
            text=document.property(name);page=name=='Footer' and document.property('PageNumber')
            if text or page:
                kind=name.lower();el=E.Element(w('hdr' if name=='Header' else 'ftr'));p=put(el,'p')
                if text:put(put(p,'r'),'t').text=text
                if page:put(p,'fldSimple',instr=' PAGE ')
                ref=E.Element(w(kind+'Reference'),{w('type'):'default','{'+NS['r']+'}id':kind});sect.insert(0,ref);part(kind,kind,el)
        for kind,items in notes.items():
            if not items:continue
            el=E.Element(w(kind+'s'))
            for i,text in enumerate(items,1):
                para=put(put(el,kind,id=i),'p');put(put(para,'r'),kind+'Ref');put(put(para,'r'),'t').text=' '+text
            part(kind+'s',kind+'s',el)
        if comments:
            notes=E.Element(w('comments'))
            for i,text in enumerate(comments):put(put(put(put(notes,'comment',id=i,author='Editor'),'p'),'r'),'t').text=text
            part('comments','comments',notes)
        for i,url in enumerate(urls,1):E.SubElement(links,'Relationship',Id='link'+str(i),Type=NS['r']+'/hyperlink',Target=url,TargetMode='External')
        if lists:
            nr=E.Element(w('numbering'))
            for i,style in lists.values():
                ordered=style==QTextListFormat.ListDecimal;a=put(nr,'abstractNum',abstractNumId=i);lvl=put(a,'lvl',ilvl=0);put(lvl,'start',val=1);put(lvl,'numFmt',val='decimal' if ordered else 'bullet');put(lvl,'lvlText',val='%1.' if ordered else '•')
            for i,style in lists.values():put(put(nr,'num',numId=i),'abstractNumId',val=i)
            part('numbering','numbering',nr)
        if images:
            E.SubElement(ct,'Default',Extension='png',ContentType='image/png')
            for i,data in enumerate(images,1):
                target='media/image%d.png'%i;z.writestr('word/'+target,data)
                E.SubElement(links,'Relationship',Id='img'+str(i),Type=NS['r']+'/image',Target=target)
        if len(links):z.writestr('word/_rels/document.xml.rels',xml(links))
        for name,el in [('[Content_Types].xml',ct),('_rels/.rels',rel),('word/document.xml',root)]:z.writestr(name,xml(el))

def save(path,doc):
    path=Path(path)
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as temp:stage=Path(temp.name)
    try:
        if path.suffix.lower()=='.docx':write_docx(stage,doc)
        elif path.suffix.lower()=='.txt':stage.write_text(doc.toPlainText(),encoding='utf-8')
        else:raise ValueError('Choose .docx or .txt.')
        if path.exists():stage.chmod(path.stat().st_mode & 0o777)
        os.replace(stage,path)
    finally:stage.unlink(missing_ok=True)
