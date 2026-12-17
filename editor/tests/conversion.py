"""End-to-end tests of actual Open, editing, Save and DOCX re-import."""
import sys,os,zipfile,io,subprocess
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest.mock import patch
from xml.etree import ElementTree as ET
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader
from PIL import Image,ImageDraw,ImageFont
tmp=TemporaryDirectory();folder=Path(tmp.name)
os.environ['XDG_CONFIG_HOME']=str(folder)
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'pkg/usr/share/classic-writer'))
from editor import QApplication,Editor,QMessageBox,QFileDialog,QTextCursor
from files import w
app=QApplication([]);win=Editor();win.show()
def fail(parent,title,message):raise ValueError(message)
QMessageBox.warning=fail
pic=folder/'chart.png'
im=Image.new('RGB',(600,180),'#f1f6fa')
pen=ImageDraw.Draw(im)
for i,v in enumerate([70,88,100,120,113,149]):
    x=28+i*95
    pen.rectangle((x,163-v,x+65,163),fill='#187e85' if i==5 else '#426e9b')
im.save(pic)
src=folder/'Quarterly-report.pdf'
c=canvas.Canvas(str(src),pagesize=(595,842))
c.setTitle('Quarterly report')
c.setFillColorRGB(.10,.22,.36);c.setFont('Helvetica-Bold',25);c.drawString(48,772,'Quarterly report')
c.setFont('Helvetica',12);c.drawString(48,739,'The service team completed 137 requests in the second quarter.')
c.drawString(48,721,'The chart shows the monthly trend from January through June.')
c.drawImage(str(pic),48,544,480,144)
c.setFont('Helvetica-Bold',15);c.drawString(48,511,'Requests by team')
c.setStrokeColorRGB(.27,.37,.44);c.grid([48,230,380,528],[488,456,424,392,360])
for i,row in enumerate([['Team','April','May'],['Support','18','23'],['Repairs','12','16'],['Delivery','11','9']]):
    c.setFont('Helvetica-Bold' if not i else 'Helvetica',12)
    for x,val in zip([58,240,390],row):c.drawString(x,467-i*32,val)
c.setFont('Helvetica',11);c.drawString(48,328,'Source: sample data for document conversion testing.')
c.showPage();c.setFont('Helvetica-Bold',18);c.drawString(48,765,'June breakdown')
c.setFont('Helvetica',12)
for i,row in enumerate([['Team','Completed'],['Support','22'],['Repairs','17'],['Delivery','9']]):
    c.drawString(48,725-i*26,row[0]);c.drawString(250,725-i*26,row[1])
c.save()
def check(path,expected,tables=0,images=0):
    original=path.read_bytes()
    assert win.load(path) and win.path is None and win.source==path
    assert expected in win.edit.toPlainText(),win.edit.toPlainText()
    out=path.with_suffix('.docx')
    with patch.object(QFileDialog,'getSaveFileName',return_value=(str(out),'Word document (*.docx)')) as dialog:
        assert win.save()
        assert dialog.call_args.args[2]==str(out)
    assert path.read_bytes()==original
    with zipfile.ZipFile(out) as z:
        root=ET.fromstring(z.read('word/document.xml'))
        assert len(list(root.iter(w('tbl'))))==tables
        assert len(list(root.iter(w('drawing'))))==images
        assert len([n for n in z.namelist() if n.startswith('word/media/')])==images
    assert win.load(out) and expected in win.edit.toPlainText()
    return out
out=check(src,'Quarterly report',2,1)
if len(sys.argv)>1:
    import shutil
    for f in [src,out]:shutil.copy(f,sys.argv[1])
table=win.edit.document().rootFrame().childFrames()[0]
assert table.cellAt(1,2).firstCursorPosition().block().text()=='23'
table.cellAt(1,2).lastCursorPosition().insertText(' edited')
with patch.object(QFileDialog,'getSaveFileName',return_value=(str(folder/'edited.docx'),'Word document (*.docx)')):
    assert win.save()
assert win.load(folder/'edited.docx') and '23 edited' in win.edit.toPlainText()
scan=Image.new('RGB',(1240,1754),'white')
ImageDraw.Draw(scan).text((80,100),'Annual Report 2026',font=ImageFont.truetype('DejaVuSans.ttf',50),fill='black')
c=canvas.Canvas(str(folder/'scan.pdf'),pagesize=(620,877));c.drawInlineImage(scan,0,0,620,877);c.save()
check(folder/'scan.pdf','2026')
for ext,data,term,n in [('md','**Budget**','Budget',0),('rtf',r'{\rtf1\ansi First \b Bold\b0\par}','Bold',0),('html','<table><tr><td>Item</td><td>Cost</td></tr></table>','Cost',1),('csv','Product,Price\n"Red, blue",27','Red, blue',1),('tsv','City\tYear\nNoida\t2026','Noida',1)]:
    path=folder/('example.'+ext);path.write_text(data);check(path,term,n)
check(pic,'',0,1)
odt=folder/'sample.odt'
subprocess.run(['pandoc','-f','markdown','-o',str(odt)],cwd=folder,input=b'Caption\n\n![](chart.png)',check=True)
check(odt,'Caption',0,1)
bad=folder/'bad.pdf';bad.write_bytes(b'bad')
before=win.edit.toPlainText()
with patch.object(QMessageBox,'warning') as warning:
    assert not win.load(bad) and warning.called and win.edit.toPlainText()==before
win.close()
print('PDF, OCR, image, ruled and borderless tables, cell edits, 7 other formats and failure recovery passed.')
