from pathlib import Path
import sys
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'pkg/usr/share/classic-writer'))
from editor import Editor,QApplication
from PyQt5.QtTest import QTest
from PyQt5.QtCore import Qt,QTimer,QPoint
from PyQt5.QtWidgets import QMessageBox
from ribbon_ui import artwork
app=QApplication([])
w=Editor();w.resize(1842,1010);w.show();app.processEvents()
r=w.controls
def tab(i):
    QTest.mouseClick(w.tabs,Qt.LeftButton,pos=w.tabs.tabRect(i).center())
    app.processEvents()
    assert w.ribbon.currentIndex()==i and not artwork(i).isNull()
def click(n,pos=QPoint()):
    b=next(x for x in r.buttons[n] if x.isVisible())
    assert b.isEnabled(),n
    QTest.mouseClick(b,Qt.LeftButton,pos=pos)
    app.processEvents()
def close_menu():
    popup=app.activePopupWidget()
    assert popup and len(popup.actions())>=2
    popup.close()
tab(0)
for n,pt in [('Paste',QPoint(24,65)),('Underline',QPoint(35,12)),('Bullets',QPoint(35,12)),('Numbering',QPoint(35,12))]:
    QTimer.singleShot(30,close_menu)
    click(n,pt)
w.edit.insertPlainText('Test');w.edit.selectAll()
click('Bold');click('Grow Font')
assert w.edit.currentFont().bold() and w.edit.currentFont().pointSize()>14
w.resize(1340,760);app.processEvents();click('Style Down');assert r.panels[0].offset==1
click('Style Up');assert r.panels[0].offset==0
w.resize(1842,1010);app.processEvents()
tab(1)
with patch.object(r,'edit_rows',return_value=[['test','12']]):click('Chart')
assert '\ufffc' in w.edit.toPlainText()
click('Page Break')
tab(2)
r.spins['Right'].setValue(.5)
assert w.edit.textCursor().blockFormat().rightMargin()==48
click('Line Numbers');assert w.edit.line_numbers
tab(3)
with patch.object(r,'choose',return_value='Level 2'):click('Add Text')
assert w.edit.textCursor().blockFormat().headingLevel()==2
r.citation.setCurrentIndex(1);assert w.citation_style=='MLA'
w.people=[{'First':'A'},{'First':'B'}]
tab(4);click('Next Record');assert w.record==1
tab(5)
with patch.object(QMessageBox,'information') as msg:
    click('Word Count');assert msg.called
tab(6);click('Gridlines');assert w.edit.grid
click('Split');assert r.second.isVisible()
click('Split');assert not r.second.isVisible()
w.edit.document().setModified(False);w.close()
print('Passed seven-tab click, dropdown, gallery, chart, paragraph, citation, recipient and split checks.')
