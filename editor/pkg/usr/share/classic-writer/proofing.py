"""Local Hunspell dictionary lookup using its C API."""
from ctypes import (CDLL, POINTER, byref, c_char_p, c_int, c_void_p)
from ctypes.util import find_library
from pathlib import Path

class Dictionary:
    def __init__(self,language='en_US'):
        from paths import dictionaries
        path=next((d/language for d in dictionaries() if (d/language).with_suffix('.dic').exists()),Path('/usr/share/hunspell')/language)
        self.lib=CDLL('libhunspell-1.7.so.0')
        arglist=POINTER(c_char_p)
        for name,args,result in [('create',[c_char_p,c_char_p],c_void_p),('destroy',[c_void_p],None),
                                 ('get_dic_encoding',[c_void_p],c_char_p),('spell',[c_void_p,c_char_p],c_int),
                                 ('suggest',[c_void_p,POINTER(arglist),c_char_p],c_int),
                                 ('free_list',[c_void_p,POINTER(arglist),c_int],None)]:
            f=getattr(self.lib,'Hunspell_'+name);f.argtypes=args;f.restype=result
        if not path.with_suffix('.dic').exists():raise OSError('Install the requested Hunspell dictionary.')
        self.handle=self.lib.Hunspell_create(bytes(path.with_suffix('.aff')),bytes(path.with_suffix('.dic')))
        if not self.handle:raise OSError('Could not load spelling dictionary.')
        self.encoding=self.lib.Hunspell_get_dic_encoding(self.handle).decode()
    def spell(self,word):return bool(self.lib.Hunspell_spell(self.handle,word.encode(self.encoding,'replace')))
    def suggest(self,word):
        ptr=POINTER(c_char_p)();n=self.lib.Hunspell_suggest(self.handle,byref(ptr),word.encode(self.encoding,'replace'))
        try:return [ptr[i].decode(self.encoding,'replace') for i in range(n)]
        finally:self.lib.Hunspell_free_list(self.handle,byref(ptr),n)
    def close(self):self.lib.Hunspell_destroy(self.handle)

class PortableDictionary:
    def __init__(self,language='en_US'):
        import os
        from spylls.hunspell import Dictionary as Reader
        self.engine=Reader.from_files(str(Path(os.environ['CW_HOME'])/'hunspell'/language))
    def spell(self,word):return self.engine.lookup(word)
    def suggest(self,word):
        from itertools import islice
        return list(islice(self.engine.suggest(word),8))
    def close(self):pass

if __import__('sys').platform=='win32':Dictionary=PortableDictionary
