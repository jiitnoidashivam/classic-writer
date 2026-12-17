"""Run conversions outside the GUI thread in a temporary working directory."""
import sys,json,tempfile,os,signal,shutil
from pathlib import Path
from PyQt5.QtCore import QProcess,QProcessEnvironment,Qt,QTimer
from PyQt5.QtWidgets import QProgressDialog
from files import read_docx

FILTERS='Supported files (*.docx *.pdf *.odt *.rtf *.doc *.html *.htm *.md *.markdown *.csv *.tsv *.txt *.png *.jpg *.jpeg *.webp *.bmp);;PDF (*.pdf);;Documents (*.docx *.doc *.odt *.rtf *.txt);;Web and Markdown (*.html *.htm *.md *.markdown);;Tables (*.csv *.tsv);;Pictures (*.png *.jpg *.jpeg *.webp *.bmp);;All files (*)'

def import_file(parent,path,doc):
    with tempfile.TemporaryDirectory(prefix='classic-writer-') as folder:
        base=Path(folder)
        dialog=QProgressDialog('Converting '+path.name+'…','Cancel',0,0,parent)
        dialog.setWindowTitle('Import document');dialog.setWindowModality(Qt.ApplicationModal)
        dialog.setMinimumDuration(0);dialog.setMinimumWidth(390);dialog.setAutoClose(False)
        process=QProcess(dialog);process.setWorkingDirectory(folder)
        env=QProcessEnvironment.systemEnvironment();env.insert('QT_QPA_PLATFORM','offscreen')
        process.setProcessEnvironment(env)
        def update():
            data=bytes(process.readAllStandardOutput()).decode('utf8','replace').splitlines()
            if data:dialog.setLabelText(data[-1])
        process.readyReadStandardOutput.connect(update)
        process.finished.connect(lambda *_:dialog.accept())
        exe=str(Path(os.environ['CW_HOME'])/'pythonw.exe') if sys.platform=='win32' else sys.executable
        cmd=[exe,*(['-S'] if os.getenv('CW_HOME') else []),'-B',str(Path(__file__).with_name('import_worker.py').resolve()),str(path.resolve())]
        group=None if sys.platform=='win32' else shutil.which('setsid')
        if group:cmd.insert(0,group)
        process.start(cmd[0],cmd[1:])
        if not process.waitForStarted():raise ValueError('Cannot start document converter.')
        if process.state()!=QProcess.NotRunning:dialog.exec_()
        if process.state()!=QProcess.NotRunning:
            dialog.deleteLater()
            if group:
                try:
                    pid=process.processId()
                    if pid>1:os.killpg(pid,signal.SIGKILL)
                except ProcessLookupError:process.kill()
            else:process.kill()
            process.waitForFinished(3000)
            return None
        dialog.deleteLater()
        if (base/'error.txt').exists():raise ValueError((base/'error.txt').read_text())
        if process.exitCode()!=0 or not (base/'notes.json').exists():raise ValueError('Import failed. The source is unchanged. '+bytes(process.readAllStandardError()).decode('utf8','replace')[-300:])
        read_docx(base/'result.docx',doc)
        return json.loads((base/'notes.json').read_text())
