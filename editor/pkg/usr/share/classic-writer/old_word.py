"""Recover Word 97-2003 main story text from a binary piece table."""
from struct import unpack_from
import olefile,re
def extract(path):
    with olefile.OleFileIO(str(path)) as ole:
        doc=ole.openstream('WordDocument').read()
        flags=unpack_from('<H',doc,10)[0]
        if flags&256:raise ValueError('Encrypted Word files cannot be imported.')
        tbl=ole.openstream('1Table' if flags&512 else '0Table').read()
    length=unpack_from('<I',doc,76)[0]
    start,size=unpack_from('<II',doc,418)
    clx=tbl[start:start+size]
    i=0
    while clx[i]==1:i+=3+unpack_from('<H',clx,i+1)[0]
    if clx[i]!=2:raise ValueError('Unsupported legacy Word file.')
    size=unpack_from('<I',clx,i+1)[0]
    data=clx[i+5:i+5+size]
    if len(data)!=size or size<4 or (size-4)%12:raise ValueError('Invalid piece table.')
    count=(size-4)//12
    pieces=[]
    for j in range(count):
        a,b=unpack_from('<II',data,j*4)
        if a>=length:break
        pos=unpack_from('<I',data,4*(count+1)+8*j+2)[0]
        compressed=bool(pos&0x40000000)
        pos&=0x3fffffff
        if compressed:pos//=2
        n=(min(length,b)-a)*(1 if compressed else 2)
        if n<0 or pos+n>len(doc) or length>16000000:raise ValueError('Unsupported Word text size.')
        pieces.append(doc[pos:pos+n].decode('cp1252' if compressed else 'utf-16-le','replace'))
    text=re.sub(r'\x13[^\x14\x15]*\x14','', ''.join(pieces))
    return re.sub(r'[\x00-\x08\x0e-\x1f]','',text.replace('\r','\n').replace('\x07','\t'))
