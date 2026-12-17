from pathlib import Path as P
import shutil,sys,os,sqlite3,subprocess,zipfile
v=sys.argv[1]
assert v in ('38','312','x86')
small=v=='x86'
py='38' if small else v
mode='-mi386pe' if small else '-mi386pep'
src=P(__file__).resolve().parent
r=P('stage'+v).resolve()
if r.exists():shutil.rmtree(r)
r.mkdir()
app=r/'app'
shutil.copytree(src.parent/'editor/pkg/usr/share/classic-writer',app,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
for f in P('/usr/share/fonts/truetype/liberation').glob('LiberationSans*.ttf'):shutil.copy(f,app/'fonts')
with zipfile.ZipFile({'x86':'x86','38':'3.8.10','312':'3.12.10'}[v]+'.zip') as z:z.extractall(r)
(r/f'python{py}._pth').write_text(f'python{py}.zip\n.\napp\nmodules\n')
def unpack(z,name,path):
 path.parent.mkdir(exist_ok=True,parents=True)
 path.write_bytes(z.read(name))
for wheel in list(P(v).glob('*.whl'))+([] if small else list(P('extra').glob('*.whl'))):
 with zipfile.ZipFile(wheel) as z:
  for n in z.namelist():
   f=P(n).name
   if n.endswith('/'):continue
   if '.dist-info/' in n:dest=r/'modules'/n
   elif n.startswith('PyQt5/Qt5/'):
    if small and f.startswith(('msvcp','vcruntime')) and f.endswith('.dll'):dest=r/f
    elif f in ['Qt5'+x+'.dll' for x in 'Core Gui Widgets PrintSupport Svg Network Xml'.split()]:dest=r/f
    elif '/plugins/' in n and ('/imageformats/' in n or f in ['qwindows.dll','qoffscreen.dll','windowsprintersupport.dll']):dest=r/'plugins'/P(n).parent.name/f
    else:continue
   elif wheel.name.startswith('msvc'):
    if not f.startswith(('msvcp','vcruntime','concrt')) or not f.endswith('.dll'):continue
    dest=r/f
   elif 'pandoc' in wheel.name:
    if f!='pandoc.exe' and 'license' not in f.lower():continue
    dest=r/'pandoc'/f
   elif n.startswith('PyQt5/') and not f.startswith('sip.') and f not in ['QtCore.pyd','QtGui.pyd','QtWidgets.pyd','QtPrintSupport.pyd','QtSvg.pyd','sip.pyd','__init__.py']:continue
   else:dest=r/'modules'/n
   unpack(z,n,dest)
(r/'ocr/tessdata').mkdir(parents=True)
for f in P('.').glob('*.traineddata'):shutil.copy(f,r/'ocr/tessdata')
if small:
 (r/'x86.flag').touch()
else:
 with zipfile.ZipFile('poppler.zip') as z:
  for n in z.namelist():
   if '/Library/bin/' in n and (n.endswith('.dll') or P(n).name in ['pdftohtml.exe','pdftoppm.exe']) and not P(n).name.startswith(('poppler-glib','poppler-cpp')):unpack(z,n,r/'poppler/bin'/P(n).name)
   elif '/share/' in n and not n.endswith('/'):unpack(z,n,r/'poppler/share'/n.split('/share/',1)[1])
 for f in [*P('tess').glob('*.dll'),P('tess/tesseract.exe')]:shutil.copy(f,r/'ocr')
 for f in r.glob('msvcp*.dll'):shutil.copy(f,r/'poppler/bin')
 for f in r.glob('vcruntime*.dll'):shutil.copy(f,r/'poppler/bin')
d=r/'hunspell';d.mkdir()
for f in [*P('/usr/share/hunspell').glob('en_US.*'),P('hi_IN.dic'),P('hi_IN.aff'),P('README_hi_IN.txt'),P('/usr/share/doc/hunspell-en-us/copyright')]:shutil.copy(f,d)
os.environ['CW_HOME']=str(r)
sys.path.insert(0,str(app))
import hindi
lookup=hindi.dictionary_index()
db=sqlite3.connect(d/'phonetic.sqlite')
db.execute('create table lookup(k text primary key, words text not null) without rowid')
db.executemany('insert into lookup values (?,?)',((k,' '.join(words)) for k,words in lookup.items()))
db.commit();db.close();print(len(lookup))
def call(*args):subprocess.run(args,check=True)
libs=[]
for dll,names in [('kernel32',['GetCommandLineW','ExitProcess']),('shell32',['CommandLineToArgvW']),('python'+py,['Py_Main'])]:
 prefix=v+dll
 P(prefix+'.def').write_text('LIBRARY '+dll+'.dll\nEXPORTS\n'+'\n'.join(names)+'\n')
 P(prefix+'.s').write_text('.text\n'+''.join('.globl '+n+'\n'+n+': ret\n' for n in names))
 if small:
  stub=P(prefix+'.s')
  stub.write_text(stub.read_text().replace('.globl ','.globl _').replace('\n'+names[0]+':','\n_'+names[0]+':').replace('\n'+names[-1]+':','\n_'+names[-1]+':'))
 call('as','--32' if small else '--64',prefix+'.s','-o',prefix+'.o')
 call('ld',mode,'-shared',prefix+'.o',prefix+'.def','--out-implib',prefix+'.a','-o',prefix+'.dll')
 libs.append(prefix+'.a')
call('gcc','-m32' if small else '-m64','-Os','-fno-ident','-mabi=ms','-fshort-wchar','-mno-red-zone','-ffreestanding','-fno-stack-protector','-fno-asynchronous-unwind-tables',*(['-fno-pie','-fleading-underscore','-mstackrealign'] if small else ['-fpie']),'-c',src/'launch.c','-o',v+'.o')
call('ld',mode,'-e','_start' if small else 'start','--subsystem','windows','--dynamicbase','--nxcompat','--stack','8388608','-s',v+'.o',*libs,'-o',r/'ClassicWriter.exe')
with open('remove'+v+'.nsh','w') as out:
 for f in sorted(r.rglob('*'),reverse=True):
  print(('RMDir' if f.is_dir() else 'Delete')+' "$INSTDIR\\'+str(f.relative_to(r)).replace('/','\\')+'"',file=out)
