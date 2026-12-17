import os,sys
from pathlib import Path
from tempfile import TemporaryDirectory
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'pkg/usr/share/classic-writer'))
from editor import QApplication,Editor
from printing import prepare,pdf_printer,render
from image_print import windows_sheets,convert_page
app=QApplication([])
with TemporaryDirectory() as folder:
    os.environ['XDG_CONFIG_HOME']=folder
    w=Editor()
    w.edit.insertPlainText('English पंवार')
    w.page_break()
    w.edit.insertPlainText('Page two')
    app.processEvents()
    layout=Path(folder)/'input.pdf'
    output=Path(folder)/'output.pdf'
    p=pdf_printer(w)
    p.setOutputFileName(str(layout))
    render(p,prepare(w),[[1],[2]],1,False)
    p=pdf_printer(w)
    p.setOutputFileName(str(output))
    windows_sheets(p,layout,2)
    assert all(not convert_page(output,i,folder,96)[1] for i in (1,2))
    print('Both sheets have visible content on a PDF device.')
