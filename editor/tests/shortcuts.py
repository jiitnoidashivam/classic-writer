"""Exercise the page through its visible graphics viewport."""
import sys
from pathlib import Path
from PyQt5.QtCore import QPointF, Qt
from PyQt5.QtGui import QTextCursor
from PyQt5.QtTest import QTest
from PyQt5.QtWidgets import QApplication
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'pkg/usr/share/classic-writer'))
from editor import Editor

app = QApplication([])
w = Editor()
w.resize(1340, 850)
w.show()
app.processEvents()
e = w.edit
page = w.scroll.viewport()
ctrl, shift, alt = Qt.ControlModifier, Qt.ShiftModifier, Qt.AltModifier
e.setPlainText('English prefix and suffix')
w.fonts.showPopup()
app.processEvents()
choices = w.fonts.view()
index = w.fonts.model().index(w.fonts.findText('Kruti Dev 010'), 0)
choices.scrollTo(index)
QTest.mouseClick(choices.viewport(), Qt.LeftButton, pos=choices.visualRect(index).center())
app.processEvents()
assert e.typing_family == 'Kruti Dev 010'
for pos in (7, 3):
    c = e.textCursor()
    c.setPosition(pos)
    pt = w.scroll.mapFromScene(w.scroll.sheet.mapToScene(QPointF(e.cursorRect(c).center())))
    QTest.mouseClick(page, Qt.LeftButton, pos=pt)
    assert e.textCursor().position() == pos
    assert w.fonts.currentText() == 'Kruti Dev 010', w.fonts.currentText()
    QTest.keyClicks(page, 'f')
    assert e.textCursor().charFormat().fontFamily() == 'Kruti Dev 010'
assert e.document().firstBlock().begin().fragment().text() == 'Eng'
for key, size in [(Qt.Key_Period,16),(Qt.Key_Greater,18),(Qt.Key_Less,16),(Qt.Key_Comma,14)]:
    QTest.keyClick(page,key,ctrl|shift)
    assert w.sizes.currentText()==str(size)
QTest.keyClick(page,Qt.Key_A,ctrl)
QTest.keyClick(page,Qt.Key_Greater,ctrl|shift)
assert e.textCursor().hasSelection() and w.sizes.currentText()=='16'
w.install_doc(w.blank())
assert e.typing_family is None
QTest.keyClicks(page,'20B9')
QTest.keyClick(page,Qt.Key_X,alt)
assert e.toPlainText()=='₹'
QTest.keyClick(page,Qt.Key_A,ctrl)
QTest.keyClick(page,Qt.Key_F3,ctrl)
assert not e.toPlainText()
QTest.keyClick(page,Qt.Key_F3,ctrl|shift)
assert e.toPlainText()=='₹'
QTest.keyClick(page,Qt.Key_F10)
QTest.keyClick(page,Qt.Key_N)
assert w.tabs.tabText(w.tabs.currentIndex())=='Insert'
QTest.keyClick(page,Qt.Key_Alt)
QTest.keyClick(page,Qt.Key_H)
assert w.tabs.tabText(w.tabs.currentIndex())=='Home'
table=e.textCursor().insertTable(1,2)
e.setTextCursor(table.cellAt(0,0).firstCursorPosition())
QTest.keyClick(page,Qt.Key_Tab)
assert table.cellAt(e.textCursor()).column()==1
QTest.keyClick(page,Qt.Key_Tab)
assert table.rows()==2
QTest.keyClick(page,Qt.Key_Tab,ctrl)
assert e.textCursor().block().text()=='\t'
e.document().setModified(False)
w.close()
print('Passed page clicks, typed font, selected and unselected preset steps, Unicode, Spike and tab KeyTips.')
