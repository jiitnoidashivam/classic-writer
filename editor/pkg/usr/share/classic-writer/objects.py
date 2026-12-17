"""Inline pictures and rectangular tables shared by the editor and DOCX filters."""
import posixpath
import uuid
from xml.etree import ElementTree as E
from PyQt5.QtCore import QByteArray,QBuffer,QIODevice,QUrl
from PyQt5.QtGui import QImage,QTextDocument,QTextImageFormat,QTextTableFormat,QTextLength
NS={
'wp':'http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing',
'a':'http://schemas.openxmlformats.org/drawingml/2006/main',
'pic':'http://schemas.openxmlformats.org/drawingml/2006/picture',
'r':'http://schemas.openxmlformats.org/officeDocument/2006/relationships'}
for k,v in NS.items():E.register_namespace(k,v)
def tag(name):
    ns,local=name.split(':');return '{%s}%s'%(NS[ns],local)
def child(parent,element,**attrs):return E.SubElement(parent,tag(element),attrs)
def table_format():
    f=QTextTableFormat();f.setBorder(1);f.setCellPadding(4);f.setCellSpacing(0);f.setWidth(QTextLength(QTextLength.PercentageLength,96));return f
def add_image(cursor,img,width,height):
    if img.isNull():raise ValueError('Unsupported picture.')
    name='cw-image-'+uuid.uuid4().hex
    cursor.document().addResource(QTextDocument.ImageResource,QUrl(name),img)
    f=QTextImageFormat();f.setName(name);f.setWidth(width);f.setHeight(height);cursor.insertImage(f)
def read_picture(cursor,el,archive,rels):
    blip=el.find('.//'+tag('a:blip'));extent=el.find('.//'+tag('wp:extent'))
    rid=blip.get(tag('r:embed')) if blip is not None else None
    if rid not in rels:raise ValueError('This drawing is not an embedded picture.')
    entry=posixpath.normpath(posixpath.join('word',rels[rid])).lstrip('/')
    if archive.getinfo(entry).file_size>32*1024*1024:raise ValueError('Picture exceeds 32 MB.')
    img=QImage.fromData(archive.read(entry))
    x,y=(float(extent.get('cx'))/9525,float(extent.get('cy'))/9525) if extent is not None else (img.width(),img.height())
    add_image(cursor,img,x,y)
def write_picture(doc,fmt,node,images):
    img=doc.resource(QTextDocument.ImageResource,QUrl(fmt.name()))
    if not isinstance(img,QImage):raise ValueError('Could not encode embedded image.')
    data=QByteArray();buf=QBuffer(data);buf.open(QIODevice.WriteOnly)
    if not img.save(buf,'PNG'):raise ValueError('Could not encode picture.')
    i=len(images)+1;images.append(bytes(data));rid='img'+str(i)
    size={'cx':str(round(fmt.width()*9525)),'cy':str(round(fmt.height()*9525))}
    inline=child(node,'wp:inline');child(inline,'wp:extent',**size);child(inline,'wp:docPr',id=str(i),name='Picture '+str(i))
    graphic=child(inline,'a:graphic');pic=child(child(graphic,'a:graphicData',uri=NS['pic']),'pic:pic')
    nv=child(pic,'pic:nvPicPr');child(nv,'pic:cNvPr',id=str(i),name='Picture');child(nv,'pic:cNvPicPr')
    fill=child(pic,'pic:blipFill');child(fill,'a:blip',**{tag('r:embed'):rid});child(child(fill,'a:stretch'),'a:fillRect')
    shape=child(pic,'pic:spPr');xf=child(shape,'a:xfrm');child(xf,'a:off',x='0',y='0');child(xf,'a:ext',**size)
    child(child(shape,'a:prstGeom',prst='rect'),'a:avLst')
