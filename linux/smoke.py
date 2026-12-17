"""Run with private python -S -B. No system Python or site-packages on sys.path."""
from pathlib import Path
import os,sys,tempfile,time
home=Path(os.environ['CW_HOME'])
sys.path.insert(0,str(home/'app'))
from editor import Editor,QApplication,QMessageBox,QTextCursor
from proofing import Dictionary
from printing import prepare
from files import save
import PyQt5, PIL
assert all(Path(x.__file__).is_relative_to(home) for x in (PyQt5,PIL,os))
app=QApplication([]);t=time.perf_counter()
editor=Editor();editor.show();app.processEvents()
print('First offscreen window after QApplication:',round(time.perf_counter()-t,3),'s')
QMessageBox.warning=lambda w,title,msg:print(title,msg)
d=Dictionary();assert d.spell('test');d.close()
with tempfile.TemporaryDirectory() as tmp:
    for f in sys.argv[1:]:
        assert editor.load(Path(f).resolve()),f
        assert editor.edit.toPlainText()
        print(f,editor.edit.toPlainText()[:25])
    editor.new();editor.edit.insertPlainText('Sample नमस्ते')
    target=Path(tmp)/'test.docx';save(target,editor.edit.document())
    editor.edit.document().setModified(False)
    assert editor.load(target) and editor.edit.toPlainText()=='Sample नमस्ते'
    assert editor.close()
print('PASS')
