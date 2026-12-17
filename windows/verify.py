"""Extract setup and compare every installed file with the staged version."""
from pathlib import Path
from tempfile import TemporaryDirectory
from hashlib import sha256
import subprocess,sys,zipfile
stage=Path(sys.argv[1])
exe=Path(sys.argv[2])
def digest(p):
    with p.open('rb') as f:
        return sha256(f.read()).hexdigest()
with TemporaryDirectory() as temp:
    subprocess.run(['7z','x','-y','-o'+temp,str(exe)],check=True,stdout=subprocess.DEVNULL)
    base=next(Path(temp).rglob('ClassicWriter.exe')).parent
    count=0
    for p in stage.rglob('*'):
        if p.is_dir():continue
        assert digest(p)==digest(base/p.relative_to(stage)),p
        count+=1
    for p in ['app/startup.py','app/editor.py','app/diagnostics.py','app/import_worker.py',
              'modules/PyQt5/QtWidgets.pyd','plugins/platforms/qwindows.dll','plugins/platforms/qoffscreen.dll',
              'plugins/imageformats/qwebp.dll','plugins/printsupport/windowsprintersupport.dll',
              'pythonw.exe','pandoc/pandoc.exe','poppler/bin/pdftoppm.exe','poppler/bin/pdftohtml.exe',
              'ocr/tesseract.exe','ocr/tessdata/hin.traineddata','ocr/tessdata/eng.traineddata',
              'hunspell/phonetic.sqlite']:
        if (base/"x86.flag").exists() and p.startswith(("pandoc/","poppler/","ocr/tesseract")):continue
        assert (base/p).is_file(),p
    assert list((base/'modules/PyQt5').glob('sip.*.pyd'))
    assert len(list((base/'app/ribbon').glob('*.webp')))==7
    import struct
    small=(base/"x86.flag").exists()
    if small:assert list((base/"modules/fitz").glob("*.pyd"))
    for f in base.rglob("*"):
        if f.suffix.lower() in (".exe",".pyd",".dll") and f.name!="Uninstall.exe" and "$PLUGINSDIR" not in f.parts:
            with f.open("rb") as stream:
                stream.seek(60)
                stream.seek(struct.unpack("<I",stream.read(4))[0]+4)
                assert struct.unpack("<H",stream.read(2))[0]==(332 if small else 34404),f
    print(count,'files verified',exe.name,digest(exe))
