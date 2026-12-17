"""Isolated local conversion. The editor opens the resulting DOCX only on success."""
import base64,csv,html,io,json,re,sys,zipfile
from html.parser import HTMLParser
from pathlib import Path
from xml.etree import ElementTree as ET
from PyQt5.QtCore import QUrl
from PyQt5.QtGui import QImage,QTextCursor,QTextDocument,QTextBlockFormat
from PyQt5.QtWidgets import QApplication
from objects import table_format,add_image
from pdf_import import load_pdf,run
from files import save

class CleanHTML(HTMLParser):
    allowed=set('p b strong em i u s sup sub del strike ul ol li hr br h1 h2 h3 h4 h5 h6 blockquote pre code table thead tbody tfoot tr td th a div span'.split())
    def __init__(self,doc,archive=None):
        super().__init__();self.doc=doc;self.archive=archive;self.out=[];self.skip=0
        self.images=0;self.omitted=0;self.depth=0
    def handle_starttag(self,tag,attrs):
        attrs=dict(attrs)
        if tag in ('script','style','head'):self.skip+=1;return
        if self.skip:return
        if tag=='img':
            source=attrs.get('src','') or ''
            data=b''
            if source.startswith('data:image/') and ';base64,' in source:
                data=base64.b64decode(source.split(',',1)[1])
            elif self.archive and source in self.archive.namelist() and self.archive.getinfo(source).file_size<=32000000:
                data=self.archive.read(source)
            img=QImage.fromData(data)
            if img.isNull():
                self.omitted+=1;self.out.append(html.escape(attrs.get('alt') or '[Linked image]'));return
            name='embedded-'+str(self.images);self.images+=1
            self.doc.addResource(QTextDocument.ImageResource,QUrl(name),img)
            scale=min(1,570/img.width(),850/img.height())
            self.out.append(f'<img src="{name}" width="{round(img.width()*scale)}" height="{round(img.height()*scale)}">')
        elif tag in self.allowed:
            extra=''
            if tag=='table':
                self.depth+=1
                if self.depth>1:raise ValueError('Nested tables are not supported.')
                extra=' border="1" cellspacing="0" cellpadding="4"'
            if tag=='a' and (attrs.get('href') or '').startswith(('https://','http://','mailto:')):
                extra=' href="'+html.escape(attrs['href'])+'"'
            self.out.append('<'+tag+extra+'>')
    def handle_endtag(self,tag):
        if tag in ('script','style','head'):self.skip=max(0,self.skip-1);return
        if tag=='table':self.depth=max(0,self.depth-1)
        if not self.skip and tag in self.allowed:self.out.append('</'+tag+'>')
    def handle_data(self,text):
        if not self.skip:self.out.append(html.escape(text))
    def finish(self):
        self.close();self.doc.setHtml(''.join(self.out))
        return ['Some linked or unsupported images were omitted.'] if self.omitted else []

def odt(z):
    if sum(i.file_size for i in z.infolist())>200000000:raise ValueError('ODT content is too large.')
    root=ET.fromstring(z.read('content.xml'))
    def key(k):return k.split('}')[-1]
    def attrs(el):return {key(k):v for k,v in el.attrib.items()}
    tags={'p':'p','table':'table','table-row':'tr','table-cell':'td','covered-table-cell':'td','list':'ul','list-item':'li','span':'span'}
    styles={}
    for el in root.iter():
        if key(el.tag)=='style':
            props={k:v for child in el for k,v in attrs(child).items()}
            styles[attrs(el).get('name')]=[tag for k,val,tag in [('font-weight','bold','b'),('font-style','italic','i'),('text-underline-style','solid','u')] if props.get(k)==val]
    def convert(el):
        tag=key(el.tag);a=attrs(el)
        if tag=='image':return '<img src="'+html.escape(a.get('href',''))+'">'
        if tag=='line-break':return '<br>'
        if tag=='s':return '&nbsp;'*min(1000,int(a.get('c',1)))
        if tag=='tab':return '&#9;'
        if tag in ('annotation','tracked-changes','binary-data'):return ''
        content=html.escape(el.text or '')+''.join(convert(c)+html.escape(c.tail or '') for c in el)
        for style in styles.get(a.get('style-name'),[]):content=f'<{style}>{content}</{style}>'
        wrap='h'+a.get('outline-level','1') if tag=='h' else tags.get(tag)
        if wrap:content=f'<{wrap}>{content}</{wrap}>'
        repeat=int(a.get('number-columns-repeated',a.get('number-rows-repeated','1')))
        if not 1<=repeat<=1000 or repeat*len(content)>8000000:raise ValueError('ODT repetition limit exceeded.')
        return content*repeat
    return convert(next(el for el in root.iter() if key(el.tag)=='body'))

def convert(path,doc):
    ext=path.suffix.lower()
    if path.stat().st_size>160*1024**2:raise ValueError('Import size limit is 160 MB.')
    if ext=='.pdf':
        import shutil
        shutil.copyfile(path,'source.pdf')
        return load_pdf(doc)
    if ext in ('.png','.jpg','.jpeg','.webp','.bmp'):
        image=QImage(str(path))
        if image.isNull():raise ValueError('Invalid picture.')
        ratio=min(1,580/image.width(),900/image.height())
        add_image(QTextCursor(doc),image,image.width()*ratio,image.height()*ratio)
        return []
    if ext=='.doc':
        if sys.platform=='win32':
            from old_word import extract
            text=extract(path)
        else:text=run(['antiword','-m','UTF-8.txt',str(path)]).decode('utf8','replace')
        doc.setPlainText(text);return ['Legacy DOC imported as plain text only.']
    if ext=='.odt':
        with zipfile.ZipFile(path) as z:
            parser=CleanHTML(doc,z);parser.feed(odt(z));return parser.finish()
    if ext in ('.csv','.tsv'):
        with path.open(encoding='utf-8-sig',newline='') as f:
            data=list(csv.reader(f,delimiter=',' if ext=='.csv' else '\t'))
        cols=max((len(r) for r in data),default=0)
        if not cols or cols>100 or cols*len(data)>50000:raise ValueError('Expected a table with up to 100 columns and 50,000 cells.')
        table=QTextCursor(doc).insertTable(len(data),cols,table_format())
        for i,row in enumerate(data):
            for j,val in enumerate(row):table.cellAt(i,j).firstCursorPosition().insertText(val)
        return []
    parser=CleanHTML(doc)
    if ext in ('.rtf','.md','.markdown'):
        fmt='rtf' if ext=='.rtf' else 'markdown-raw_html-raw_tex'
        from paths import compact
        if compact():
            if ext=='.rtf':
                from striprtf.striprtf import rtf_to_text
                doc.setPlainText(rtf_to_text(path.read_bytes().decode('latin1'),errors='replace'))
                return ['32-bit RTF import keeps text only.']
            import mistune
            raw=mistune.create_markdown(escape=True,plugins=['table'])(path.read_text(encoding='utf-8-sig'))
        else:raw=run(['pandoc','--sandbox','-f',fmt,'-t','html','--wrap=none'],data=path.read_bytes()).decode()
    elif ext in ('.html','.htm'):raw=path.read_text(encoding='utf-8-sig')
    else:raise ValueError('Unsupported format.')
    parser.feed(raw);return parser.finish()

if __name__=='__main__':
    app=QApplication([])
    try:
        doc=QTextDocument();notes=convert(Path(sys.argv[1]),doc)
        if doc.isEmpty() and not doc.rootFrame().childFrames():raise ValueError('No readable content was found.')
        save(Path('result.docx'),doc)
        if Path(sys.argv[1]).suffix.lower()=='.pdf':
            with zipfile.ZipFile('result.docx') as saved:
                xml=saved.read('word/document.xml')
                notes.insert(0,f"{xml.count(b'<w:tbl>')} tables, {xml.count(b'<w:drawing>')} pictures.")
        Path('notes.json').write_text(json.dumps(notes))
    except Exception as ex:
        Path('error.txt').write_text(str(ex) or 'Unable to convert document.')
        sys.exit(1)
