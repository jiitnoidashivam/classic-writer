"""CUPS API fallback on desktops without the lp command."""
import ctypes as c
def send(args):
    lib=c.CDLL('libcups.so.2')
    names=[('cupsAddOption',[c.c_char_p,c.c_char_p,c.c_int,c.POINTER(c.c_void_p)],c.c_int),
           ('cupsPrintFile',[c.c_char_p,c.c_char_p,c.c_char_p,c.c_int,c.c_void_p],c.c_int),
           ('cupsFreeOptions',[c.c_int,c.c_void_p],None),('cupsLastErrorString',[],c.c_char_p)]
    for key,params,ret in names:
        fn=getattr(lib,key);fn.argtypes=params;fn.restype=ret
    options=c.c_void_p();count=0
    try:
        for i in range(7,len(args)-1,2):
            key,value=args[i+1].split('=',1)
            count=lib.cupsAddOption(key.encode(),value.encode(),count,c.byref(options))
        job=lib.cupsPrintFile(args[2].encode(),args[-1].encode(),args[4].encode(),count,options)
        if job<=0:raise RuntimeError((lib.cupsLastErrorString() or b'CUPS rejected job').decode(errors='replace'))
        return f'CUPS job {job} submitted'
    finally:lib.cupsFreeOptions(count,options)
