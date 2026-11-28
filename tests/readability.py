from pathlib import Path
import os,sys,tempfile
from zipfile import ZipFile
from xml.etree import ElementTree as ET
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'pkg/usr/share/classic-writer'))
from editor import Editor,QApplication,Qt,QFileDialog,QInputDialog
from PyQt5.QtTest import QTest
from PyQt5.QtGui import QTextCursor,QFontDatabase,QFontInfo,QFont
from files import w
app=QApplication([]);win=Editor();win.show();app.processEvents()
doc=win.edit.document()
print('font:',doc.defaultFont().toString(),win.edit.currentFont().toString(),win.sizes.currentText(),'page:',doc.pageSize(),doc.pageCount())
assert doc.defaultFont().pointSize()==14 and win.sizes.currentText()=='14'
assert win.zoom==100 and win.scroll.transform().m11()==1.4
QTest.keyClick(win.edit,Qt.Key_Period,Qt.ControlModifier|Qt.ShiftModifier);assert win.sizes.currentText()=='16',win.sizes.currentText()
QTest.keyClick(win.edit,Qt.Key_Less,Qt.ControlModifier|Qt.ShiftModifier);assert win.sizes.currentText()=='14'
for mode,raw,expected in [(1,'namaste aap kaise ho ','नमस्ते आप कैसे हो '),(2,'ueLrs fganh ','नमस्ते हिंदी ')]:
    win.input_mode.setCurrentIndex(mode);QTest.keyClicks(win.edit,raw)
    assert win.edit.toPlainText().endswith(expected),win.edit.toPlainText()
win.input_mode.setCurrentIndex(0);win.actions['Page Break'].trigger();win.edit.insertPlainText('Page two')
assert doc.pageCount()==2,doc.pageCount()
c=win.edit.textCursor();assert doc.documentLayout().blockBoundingRect(c.block()).top()>=doc.pageSize().height()
with tempfile.TemporaryDirectory() as tmp:
    path=Path(tmp)/'unicode.docx'
    with patch.object(QFileDialog,'getSaveFileName',return_value=(str(path),'Word Document')):assert win.save()
    with ZipFile(path) as z:
        root=ET.fromstring(z.read('word/document.xml'));assert 'नमस्ते' in ''.join(root.itertext());assert root.find('.//'+w('pgSz')).get(w('w'))=='11906'
    win.set_zoom(300);assert win.scroll.transform().m11()>4
    assert not doc.isModified() and doc.pageCount()==2
    assert win.sizes.currentText()=='14'
    win.edit.setPlainText('\n'.join('Line '+str(i) for i in range(180)));app.processEvents()
    pages=doc.pageCount();assert pages>=3,(pages,doc.pageSize());print('180 lines:',pages,'A4 pages')
    with patch.object(QInputDialog,'getItem',return_value=('A3',True)):win.page_size('Size')
    assert doc.pageCount()<pages
    win.set_zoom(100)
    assert doc.pageSize().width()>1100 and doc.pageSize().height()>1500
    doc.setModified(False);win.close()
print('Font size, zoom independence, Hindi typing, DOCX, keyboard shortcuts, manual and automatic pagination passed.')
