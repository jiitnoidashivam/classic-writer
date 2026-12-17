"""PDF and OCR backend for the 32-bit package. All coordinates use 96 dpi."""
from pathlib import Path
from xml.etree import ElementTree as ET
import fitz

def raster(source,index,stem,dpi,gray=False,png=False):
    with fitz.open(str(source)) as pdf:
        page=pdf[index-1]
        if page.rect.width*page.rect.height*(dpi/72)**2>32000000:
            raise ValueError('Page exceeds the 32-bit raster limit.')
        pix=page.get_pixmap(dpi=dpi,colorspace=fitz.csGRAY if gray else fitz.csRGB,alpha=False)
        pix.save(str(stem)+('.png' if png else '.pgm' if gray else '.ppm'))

def coords(rect):
    a,b,c,d=[x*4/3 for x in rect]
    return dict(left=str(a),top=str(b),width=str(c-a),height=str(d-b))

def layout():
    root=ET.Element('pdf')
    with fitz.open('source.pdf') as pdf:
        if pdf.needs_pass:raise ValueError('Encrypted PDFs cannot be imported.')
        for i,p in enumerate(pdf):
            page=ET.SubElement(root,'page',width=str(round(p.rect.width*4/3)),height=str(round(p.rect.height*4/3)))
            if p.rect.width*p.rect.height*16/9>25000000:raise ValueError('Oversized PDF page.')
            for j,block in enumerate(p.get_text('dict')['blocks']):
                if block['type']==1:
                    name='layout-%s-%s.%s'%(i,j,block['ext'] if block['ext'] in ('png','jpeg','jpg','bmp','webp') else 'png')
                    if name.endswith('png') and block['ext']!='png':
                        pix=fitz.Pixmap(block['image'])
                        if pix.n>4:pix=fitz.Pixmap(fitz.csRGB,pix)
                        pix.save(name)
                    else:Path(name).write_bytes(block['image'])
                    ET.SubElement(page,'image',src=name,**coords(fitz.Rect(block['bbox'])*p.rotation_matrix))
                for line in block.get('lines',[]):
                    for k,span in enumerate(line['spans']):
                        fid=str(len(page))
                        ET.SubElement(page,'fontspec',id=fid,family=span['font'],size=str(span['size']*4/3),color='#%06x'%span['color'])
                        node=ET.SubElement(page,'text',font=fid,**coords(fitz.Rect(span['bbox'])*p.rotation_matrix))
                        if span['flags']&16:node=ET.SubElement(node,'b')
                        if span['flags']&2:node=ET.SubElement(node,'i')
                        node.text=span['text']
    return root

def words(index):
    with fitz.open('source.pdf') as pdf:
        page=pdf[index-1]
        if page.rect.width*page.rect.height*(200/72)**2>24000000:return []
        text=page.get_textpage_ocr(language='eng+hin',dpi=200,full=True)
        return page.get_text('words',textpage=text)
