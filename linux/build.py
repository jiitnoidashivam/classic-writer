"""Build from a Debian 13 amd64 host. See BUILD.md for the toolchain."""
import shutil,subprocess,sys,re,os
from pathlib import Path as P
src=P(__file__).resolve().parents[1]
out=P(sys.argv[1]).resolve()
out.mkdir(parents=True,exist_ok=True)
stage=out/'stage'
if stage.exists():raise SystemExit('Choose a new build directory')
root=stage/'opt/classic-writer'
editor=src/'editor/pkg'
def copy(a,b):
    a=P(a);b=P(b);b.parent.mkdir(parents=True,exist_ok=True)
    if a.is_dir():shutil.copytree(a,b,ignore=shutil.ignore_patterns('__pycache__','*.pyc','*.pyi','*.a','*.h','*.o'))
    else:shutil.copy2(a,b)
def cmd(*args):subprocess.run(args,check=True)
copy(editor/'usr/share/classic-writer',root/'app')
for name in ['applications','icons','doc']:
    if (editor/'usr/share'/name).exists():copy(editor/'usr/share'/name,stage/'usr/share'/name)
cmd('gcc','-O2','-s',src/'linux/launcher.c','-o',root/'classic-writer')
(stage/'usr/bin').mkdir(exist_ok=True)
(stage/'usr/bin/classic-writer').symlink_to('../../opt/classic-writer/classic-writer')
copy('/usr/lib/python3.13',root/'lib/python3.13')
for name in ['python3.13','pdftohtml','pdftoppm','tesseract','pandoc','setsid','antiword']:
    f=P('/usr/bin')/name
    if f.exists():copy(f,root/'bin'/name)
copy('/usr/lib/python3/dist-packages/PIL',root/'modules/PIL')
qt=P('/usr/lib/python3/dist-packages/PyQt5')
for name in ['__init__.py','sip.cpython-313-x86_64-linux-gnu.so']+[n+'.abi3.so' for n in ('QtCore','QtGui','QtWidgets','QtPrintSupport','QtSvg','QtTest')]:
    copy(qt/name,root/'modules/PyQt5'/name)
plugins=P('/usr/lib/x86_64-linux-gnu/qt5/plugins')
for folder in ['imageformats','platforminputcontexts','printsupport','iconengines']:
    copy(plugins/folder,root/'plugins'/folder)
for name in ['libqxcb.so','libqoffscreen.so','libqminimal.so']:
    copy(plugins/'platforms'/name,root/'plugins/platforms'/name)
(root/'bin/qt.conf').write_text('[Paths]\nPrefix=..\nPlugins=plugins\n')
assets=P(os.environ['CW_ASSETS'])
copy(assets/'hunspell',root/'hunspell')
anti=P(os.getenv('ANTIWORD_PREFIX','/usr'))
copy(anti/'bin/antiword',root/'bin/antiword')
copy(anti/'share/antiword',root/'antiword')
copy(anti/'share/doc/antiword/copyright',root/'licenses/antiword.txt')
copy('/usr/share/tesseract-ocr/5/tessdata',root/'tessdata')
copy(assets/'ocr/tessdata/hin.traineddata',root/'tessdata/hin.traineddata')
for face in (assets/'app/fonts').glob('LiberationSans*.ttf'):copy(face,root/'app/fonts'/face.name)
for f in P('/usr/share/fonts/truetype/noto').glob('NotoSansDevanagari*.ttf'):copy(f,root/'app/fonts'/f.name)
copy('/usr/lib/x86_64-linux-gnu/libhunspell-1.7.so.0',root/'lib/libhunspell-1.7.so.0')
# Keep glibc, display drivers and OS services on the host.
libs={}
for p in [*root.rglob('*.so'),*root.glob('bin/*'),root/'lib/libhunspell-1.7.so.0']:
    if p.name=='qt.conf':continue
    result=subprocess.check_output(['ldd',p],text=True)
    if 'not found' in result:raise RuntimeError(result)
    for name,path in re.findall(r'(\S+) => (/\S+) ',result):
        if re.fullmatch(r'lib(c|m|pthread|dl|rt|util|resolv|anl|mvec)\.so\.\d+',name):continue
        libs[name]=path
for name,path in libs.items():copy(path,root/'lib'/name)
licenses=root/'licenses'
copy('/usr/share/common-licenses',licenses/'common')
for path in P('/usr/share/doc').glob('*/copyright'):
    if path.is_file():copy(path,licenses/(path.parent.name+'.txt'))
(stage/'DEBIAN').mkdir()
(stage/'DEBIAN/control').write_text("""Package: classic-writer
Version: 2.0.0-1
Architecture: amd64
Section: editors
Priority: optional
Maintainer: Classic Writer project <maintainer@localhost>
Depends: libc6 (>= 2.39)
Description: Classic Writer desktop editor with private Qt and Python runtime
 Includes local conversion tools, spelling and bundled fonts.
""")
cmd('dpkg-deb','-Zxz','-z4','--threads-max=3','--root-owner-group','--build',stage,out/'classic-writer_2.0.0-1_amd64.deb')
