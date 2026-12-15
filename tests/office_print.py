import os,sys,subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
tmp=TemporaryDirectory()
folder=Path(tmp.name)
os.environ['XDG_CONFIG_HOME']=str(folder)
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'pkg/usr/share/classic-writer'))
from editor import Editor,QApplication,QFileDialog,QMessageBox,QTextCursor
from PyQt5.QtCore import QTimer,Qt
from PyQt5.QtWidgets import QPushButton,QDialog
from PyQt5.QtGui import QPageSize
from office import Options,OfficeMenu,settings,recent
from printing import PrintDialog,prepare,ranges,sheets,paper_list
app=QApplication([]);app.setStyle('Fusion');w=Editor();w.show();app.processEvents()
for i in range(18):recent(folder/f'Example-{i}.docx')
menu=OfficeMenu(w);menu.pin(str(folder/'Example-5.docx'))
assert len(recent())==17 and recent()[0].endswith('Example-5.docx')
menu.panel('Print');assert len(menu.items)==3
menu.close()
w.edit.insertPlainText('Alpha')
def click(label):
    dlg=app.activeModalWidget()
    next(b for b in dlg.findChildren(QPushButton) if b.text()==label).click()
for label,expected in [('Cancel',False),('&No',True),('&Yes',False)]:
    QTimer.singleShot(0,lambda l=label:click(l))
    with patch.object(QFileDialog,'getSaveFileName',return_value=('','')):
        assert w.discard()==expected
assert w.edit.document().isModified()
for text in ['Bravo','Charlie','Delta']:
    w.page_break();w.edit.insertPlainText(text)
w.edit.document().setProperty('Footer','Test footer')
app.processEvents()
d=prepare(w)
assert d.pageCount()==4,d.pageCount()
assert ranges('1, 3–4, 2-1',4)==[1,3,4,2,1]
for bad in ['0','-5','1-','1,','6','1-5','']:
    try:ranges(bad,4)
    except ValueError:continue
    raise AssertionError(bad)
assert sheets([1,2,3],2,2,False)==[[1,2],[1,2],[3],[3]]
def output(dlg,name):
    path=folder/(name+'.pdf')
    with patch.object(QFileDialog,'getSaveFileName',return_value=(str(path),'PDF')),patch.object(QMessageBox,'warning',side_effect=lambda _,t,m:(_ for _ in ()).throw(AssertionError(m))):
        dlg.submit()
    assert path.exists() and dlg.result()==QDialog.Accepted
    return subprocess.check_output(['pdftotext',str(path),'-']).decode().split('\f')[:-1]
def dialog():
    dlg=PrintDialog(w);dlg.file.setChecked(True);return dlg
dlg=dialog();dlg.pages.setChecked(True);dlg.entry.setText('3,1-2');dlg.copies.setValue(2)
pages=output(dlg,'range')
assert len(pages)==6 and all(a in b for a,b in zip(['Charlie','Alpha','Bravo']*2,pages)),pages
dlg=dialog();dlg.parity.setCurrentIndex(2);dlg.nup.setCurrentIndex(1)
dlg.scale.setCurrentIndex(1+next(i for i,x in enumerate(dlg.media_sizes) if x.id()==QPageSize.A3))
pages=output(dlg,'two')
assert len(pages)==1 and 'Bravo' in pages[0] and 'Delta' in pages[0] and 'Alpha' not in pages[0],pages
assert b'A3' in subprocess.check_output(['pdfinfo',str(folder/'two.pdf')])
dlg=dialog();dlg.current.setChecked(True);assert 'Delta' in output(dlg,'current')[0]
w.edit.moveCursor(QTextCursor.Start);w.edit.moveCursor(QTextCursor.EndOfBlock,QTextCursor.KeepAnchor)
dlg=dialog();dlg.selection.setChecked(True);pages=output(dlg,'selection')
assert len(pages)==1 and 'Alpha' in pages[0] and 'Bravo' not in pages[0]
opts=Options(w);opts.fields['propertiesPage'].setChecked(True);opts.fields['gaps'].setChecked(False);opts.accept()
assert not w.edit.gaps and prepare(w).pageCount()==5
assert len(paper_list())>100
w.edit.document().setModified(False);w.close()
print('Passed menu, save prompt, options, page selection, copies, 2-up, A3 PDF and range tests.')
