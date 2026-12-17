"""Entry point for the private Windows runtime."""
import os,sys,traceback,ctypes
from pathlib import Path
root=Path(__file__).resolve().parents[1]
logs=Path(os.environ['LOCALAPPDATA'])/'Classic Writer'
logs.mkdir(exist_ok=True)
log=logs/'startup.log'
sys.stderr=sys.stdout=log.open('w',encoding='utf8',buffering=1)
os.environ.update(CW_HOME=str(root),QT_PLUGIN_PATH=str(root/'plugins'),
 QT_QPA_PLATFORM_PLUGIN_PATH=str(root/'plugins/platforms'),QT_QPA_PLATFORM='windows',
 TESSDATA_PREFIX=str(root/'ocr/tessdata'))
def alert(text,error=False):
    ctypes.windll.user32.MessageBoxW(None,text,'Classic Writer 2.0',16 if error else 64)
try:
    from PyQt5.QtCore import Qt,QCoreApplication
    QCoreApplication.setAttribute(Qt.AA_EnableHighDpiScaling)
    QCoreApplication.setAttribute(Qt.AA_UseHighDpiPixmaps)
    import editor
    if sys.argv[1:]==['--self-test']:
        from diagnostics import check
        alert(check(root))
    else:editor.main()
except Exception:
    traceback.print_exc()
    alert('Startup or diagnostic check failed. See '+str(log),True)
    sys.exit(1)
