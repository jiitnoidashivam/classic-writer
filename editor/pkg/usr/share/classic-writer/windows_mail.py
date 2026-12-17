def draft(path):
    import ctypes as c
    uint=c.c_uint32
    ptr=c.c_void_p
    string=c.c_wchar_p
    class File(c.Structure):
        _fields_=[('reserved',uint),('flags',uint),('position',uint),('path',string),('name',string),('type',ptr)]
    class Message(c.Structure):
        _fields_=[('reserved',uint),('subject',string),('text',string),('kind',string),('date',string),('id',string),('flags',uint),('sender',ptr),('count',uint),('recipients',ptr),('files',uint),('attachments',c.POINTER(File))]
    item=File(0,0,0xffffffff,str(path),path.name,None)
    msg=Message(subject=path.name,files=1,attachments=c.pointer(item))
    try:return c.WinDLL('MAPI32.dll').MAPISendMailW(0,0,c.byref(msg),9,0) in (0,1)
    except (AttributeError,OSError):return False
