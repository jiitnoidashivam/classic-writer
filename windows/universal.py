"""Build one offline installer. Each distinct file is stored once."""
import sys,os,hashlib,subprocess,shutil
from pathlib import Path
src=Path(__file__).parent.resolve()
out=Path(sys.argv[1]).resolve()
staging=Path('payloads').resolve()
if staging.exists():raise SystemExit("Choose an empty working directory or remove the old payloads folder.")
staging.mkdir()
groups={}
names=set()
dirs=set()
for ver in ['312','38','x86']:
    root=Path('stage'+ver).resolve()
    assert (root/'ClassicWriter.exe').is_file()
    for f in root.rglob('*'):
        if not f.is_file():continue
        rel=f.relative_to(root)
        names.add(rel)
        dirs.update(rel.parents)
        key=(rel,hashlib.sha256(f.read_bytes()).digest())
        groups.setdefault(key,[]).append((ver,f))
for (rel,_),members in groups.items():
    dest=staging/'-'.join(v for v,_ in members)/rel
    dest.parent.mkdir(parents=True,exist_ok=True)
    try:os.link(members[0][1],dest)
    except OSError:shutil.copy2(members[0][1],dest)
with open('install.nsh','w') as f:
    for folder in sorted(staging.iterdir()):
        for i,v in enumerate(folder.name.split('-')):
            print('  $'+('{If}' if i==0 else '{OrIf}')+' $target == "'+v+'"',file=f)
        print('    SetOutPath "$INSTDIR"',file=f)
        print('    File /r "'+str(folder)+'/*"',file=f)
        print('  ${EndIf}',file=f)
with open('remove.nsh','w') as f:
    for path in sorted(names,reverse=True):
        print('Delete "$INSTDIR\\'+str(path).replace('/','\\')+'"',file=f)
    for path in sorted(dirs,reverse=True):
        if path!=Path('.'):print('RMDir "$INSTDIR\\'+str(path).replace('/','\\')+'"',file=f)
subprocess.run(['makensis','-V2','-NOCD','-DOUT='+str(out),'-DINSTALL='+str(Path('install.nsh').resolve()),'-DREMOVE='+str(Path('remove.nsh').resolve()),str(src/'single.nsi')],check=True)
