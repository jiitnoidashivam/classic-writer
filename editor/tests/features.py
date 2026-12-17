import os,sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile
from xml.etree import ElementTree as E
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'pkg/usr/share/classic-writer'))
from editor import Editor,QApplication,QInputDialog,QFileDialog
from files import save,read_docx,w
from objects import add_image
from PyQt5.QtGui import QTextCursor,QImage,QColor,QTextDocument
from PyQt5.QtWidgets import QMessageBox
def warning(parent,title,msg,*args):raise RuntimeError(title+" "+msg)
QMessageBox.warning=warning
app=QApplication([]);win=Editor();win.show();app.processEvents()
assert [win.tabs.tabText(i) for i in range(7)]==['Home','Insert','Page Layout','References','Mailings','Review','View']
with TemporaryDirectory() as temp:
    folder=Path(temp);file=folder/'sample.docx';win.edit.insertPlainText('Quarterly report');win.apply_style(18,True)
    c=win.edit.textCursor();c.movePosition(QTextCursor.End);c.insertBlock();c.insertText('Hello «Name»');win.edit.setTextCursor(c)
    with patch.object(QInputDialog,'getInt',side_effect=[(2,True),(2,True)]):win.actions['Table'].trigger()
    c=win.edit.textCursor();table=c.currentTable();assert table
    table.cellAt(1,1).firstCursorPosition().insertText('Cell 4')
    c=table.lastCursorPosition();c.movePosition(QTextCursor.NextBlock);win.edit.setTextCursor(c)
    image=QImage(16,16,QImage.Format_RGB32);image.fill(QColor('blue'));add_image(c,image,16,16)
    c.movePosition(QTextCursor.End);c.insertBlock();c.insertText('A comment target');win.edit.setTextCursor(c)
    with patch.object(QInputDialog,'getMultiLineText',return_value=('Review this',True)):win.actions['New Comment'].trigger()
    c=win.edit.textCursor();c.movePosition(QTextCursor.End);win.edit.setTextCursor(c)
    with patch.object(QInputDialog,'getMultiLineText',return_value=('Footnote content',True)):win.actions['Insert Footnote'].trigger()
    with patch.object(QInputDialog,'getText',return_value=('Office report',True)):win.actions['Header'].trigger()
    with patch.object(QInputDialog,'getItem',return_value=('Show',True)):win.actions['Page Number'].trigger()
    with patch.object(QFileDialog,'getSaveFileName',return_value=(str(file),'*.docx')):assert win.save()
    with ZipFile(file) as z:
        for n in ['word/header.xml','word/footer.xml','word/comments.xml','word/footnotes.xml','word/media/image1.png']:assert n in z.namelist(),n
    win2=Editor();assert win2.load(file);assert win2.comments() and win2.edit.document().property('Header')=='Office report';assert 'Cell 4' in win2.edit.toPlainText()
    assert win2.heading_list()
    # Verify imported tables/images can be exported a second time.
    save(folder/'roundtrip.docx',win2.edit.document())
    csv=folder/'names.csv';csv.write_text('Name\nShivam\nAlex\n')
    with patch.object(QFileDialog,'getOpenFileName',return_value=(str(csv),'CSV')):win.actions['Select Recipients'].trigger()
    target=folder/'letters.zip'
    with patch.object(QFileDialog,'getSaveFileName',return_value=(str(target),'ZIP')):win.actions['Finish & Merge'].trigger()
    with ZipFile(target) as z:
        assert len(z.namelist())==2
        for i,n in enumerate(z.namelist()):
            with ZipFile(z.open(n)) as doc:
                xml=doc.read('word/document.xml');assert ['Shivam','Alex'][i].encode() in xml and '«Name»'.encode() not in xml
    if os.environ.get('CW_FIXTURE'):
        import shutil
        shutil.copy(file,os.environ['CW_FIXTURE'])
    win.edit.document().setModified(False);win.close();win2.close()
print('Passed seven-tab, heading, table, image, comment, footnote, header, footer page number, DOCX reopen and two-recipient mail merge checks.')
