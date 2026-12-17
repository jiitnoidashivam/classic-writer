from pathlib import Path
import sys,pefile
r=Path(sys.argv[1])
cache={}
for p in r.rglob('*'):
 if p.suffix not in ('.exe','.pyd','.dll'):continue
 pe=pefile.PE(str(p),fast_load=True)
 pe.parse_data_directories(directories=[1])
 for lib in getattr(pe,'DIRECTORY_ENTRY_IMPORT',[]):
  name=lib.dll.decode().lower()
  dirs=[p.parent]
  if not p.relative_to(r).parts[0] in ['poppler','ocr','pandoc']:dirs.append(r)
  found=next((f for d in dirs for f in d.glob('*.dll') if f.name.lower()==name),None)
  if not found:
   if any(f.name.lower()==name for f in r.rglob('*.dll')):print('not reachable',p,name)
   continue
  if found not in cache:
   q=pefile.PE(str(found),fast_load=True,max_symbol_exports=100000)
   q.parse_data_directories(directories=[0])
   cache[found]={s.name for s in q.DIRECTORY_ENTRY_EXPORT.symbols}
  bad=[n.name for n in lib.imports if n.name and n.name not in cache[found]]
  if bad:print(p,found,len(bad),bad[:2])
