"""Small WordprocessingML reader/writer for paragraph-based documents."""
import os
import tempfile
import zipfile
from pathlib import Path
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

def read_docx(path,document):
    with zipfile.ZipFile(path) as z:
        info=z.getinfo('word/document.xml')
        if info.file_size>32*1024*1024:
            raise ValueError('Document XML exceeds the supported size (32 MB).')
        body=E.fromstring(z.read(info)).find(w('body'))
    if body is None: raise ValueError('Missing Word document body.')
    if any(el.tag not in (w('p'),w('sectPr')) for el in body):
        raise ValueError('This file contains tables or other unsupported blocks. Its original contents are safe.')
    if any(node.tag in (w('drawing'),w('pict'),w('object'),w('footnoteReference'),w('endnoteReference')) for node in body.iter()):
        raise ValueError('This document includes drawings, embedded objects or notes that this version cannot display.')
    section=body.find(w('sectPr'))
    margin=value(section,'pgMar','left')
    if margin and margin.isdigit():document.setProperty('marginTwips',min(3000,max(100,int(margin))))
    cursor=QTextCursor(document)
    for idx,p in enumerate(body.findall(w('p'))):
        if idx: cursor.insertBlock()
        bf=QTextBlockFormat()
        align=value(p.find(w('pPr')),'jc')
        bf.setAlignment({'center':Qt.AlignHCenter,'right':Qt.AlignRight,'both':Qt.AlignJustify}.get(align,Qt.AlignLeft))
        cursor.setBlockFormat(bf)
        for r in p.iter(w('r')):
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
            for n in r:
                if n.tag==w('t'):cursor.insertText(n.text or '',fmt)
                elif n.tag==w('tab'):cursor.insertText('\t',fmt)
                elif n.tag in (w('br'),w('cr')):cursor.insertText('\u2028',fmt)
    document.setModified(False)

def write_docx(path,document):
    root=E.Element(w('document')); body=put(root,'body')
    block=document.begin()
    while block.isValid():
        p=put(body,'p')
        alignment=block.blockFormat().alignment()
        jc='center' if alignment & Qt.AlignHCenter else 'right' if alignment & Qt.AlignRight else 'both' if alignment & Qt.AlignJustify else 'left'
        put(put(p,'pPr'),'jc',val=jc)
        it=block.begin()
        while not it.atEnd():
            f=it.fragment();it+=1
            if not f.isValid():continue
            r=put(p,'r');props=put(r,'rPr');fmt=f.charFormat()
            font=fmt.font().resolve(document.defaultFont())
            put(props,'rFonts',ascii=font.family(),hAnsi=font.family())
            put(props,'sz',val=max(1,round(font.pointSizeF()*2)))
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
        block=block.next()
    sect=put(body,'sectPr');put(sect,'pgSz',w=11906,h=16838);margin=document.property('marginTwips') or 1440;put(sect,'pgMar',top=margin,bottom=margin,left=margin,right=margin)
    ct=E.Element('Types',xmlns=CONTENT)
    E.SubElement(ct,'Default',Extension='rels',ContentType='application/vnd.openxmlformats-package.relationships+xml')
    E.SubElement(ct,'Override',PartName='/word/document.xml',ContentType='application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml')
    rel=E.Element('Relationships',xmlns=REL)
    E.SubElement(rel,'Relationship',Id='rId1',Type='http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument',Target='word/document.xml')
    with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as z:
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
