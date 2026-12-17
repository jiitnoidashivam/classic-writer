import sys,os,subprocess,shutil
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'pkg/usr/share/classic-writer'))
from editor import QApplication,Editor
from printing import prepare,pdf_printer
from image_print import submit_images
app=QApplication([])
with TemporaryDirectory() as temp:
    os.environ['XDG_CONFIG_HOME']=temp
    w=Editor();w.show();app.processEvents()
    if len(sys.argv)>1:assert w.load(Path(sys.argv[1]).resolve())
    else:
        w.edit.insertPlainText('Sheet 1');w.page_break();w.edit.insertPlainText('Sheet 2')
    app.processEvents()
    d=prepare(w);assert d.pageCount()==2
    p=pdf_printer(w)
    real=subprocess.run
    jobs=[]
    def capture(args,**kwargs):
        if args[0]!='lp':return real(args,**kwargs)
        assert args[1:3]==['-d','EPSON_L3100'] and 'media=A4' in args
        jobs.append(args)
        shutil.copy(args[-1],Path(temp)/'actual.pdf')
        return subprocess.CompletedProcess(args,0,b'job 123',b'')
    with patch.object(subprocess,'run',side_effect=capture):
        assert submit_images(p,d,[[1],[2]],1,False,'EPSON_L3100')=='job 123'
        assert len(jobs)==1
        if len(sys.argv)>2:shutil.copy(Path(temp)/'actual.pdf',sys.argv[2])
        w.edit.clear();app.processEvents()
        try:submit_images(p,prepare(w),[[1]],1,False,'EPSON_L3100')
        except ValueError as ex:assert 'blank' in str(ex)
        else:raise AssertionError('blank sheet not rejected')
        assert len(jobs)==1
    w.edit.document().setModified(False);w.close()
print('Image print output, mock CUPS submission and blank guard passed.')
