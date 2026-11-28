from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'pkg/usr/share/classic-writer'))
from editor import *
from PyQt5.QtTest import QTest
from unittest.mock import patch
from tempfile import TemporaryDirectory
app=QApplication([]);app.setStyle('Fusion')
with TemporaryDirectory() as scratch:
    path=Path(scratch)/'test.docx';win=Editor();win.show();app.processEvents()
    QTest.keyClicks(win.edit,'A paragraph');QTest.keyClick(win.edit,Qt.Key_Return)
    QTest.keyClick(win.edit,Qt.Key_B,Qt.ControlModifier);QTest.keyClicks(win.edit,'Bold Word')
    assert win.edit.toPlainText()=='A paragraph\nBold Word'
    with patch.object(QFileDialog,'getSaveFileName',return_value=(str(path),'Word document (*.docx)')):
        QTest.keyClick(win.edit,Qt.Key_S,Qt.ControlModifier)
    assert path.exists() and not win.edit.document().isModified()
    assert win.close();win=Editor();win.show();assert win.load(path)
    assert win.edit.toPlainText()=='A paragraph\nBold Word'
    assert win.edit.document().lastBlock().begin().fragment().charFormat().fontWeight()==QFont.Bold
    for i in range(win.tabs.count()):
        if not win.tabs.isTabVisible(i):continue
        QTest.mouseClick(win.tabs,Qt.LeftButton,pos=win.tabs.tabRect(i).center());assert win.ribbon.currentIndex()==i
    win.tabs.setCurrentIndex(0);app.processEvents()
    win.grab().save('/tmp/classic-writer-window.png')
    assert win.close()
print('Window opened, typed, Ctrl+B, Ctrl+S, closed, reopened DOCX, checked bold and clicked every ribbon tab.')
