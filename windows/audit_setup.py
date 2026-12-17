"""Check installer structure, embedded signature status and NSIS CRC."""
import sys,struct,zlib,hashlib
from pathlib import Path
for arg in sys.argv[1:]:
    b=Path(arg).read_bytes()
    pe=struct.unpack_from('<I',b,60)[0]
    assert b[:2]==b'MZ' and b[pe:pe+4]==b'PE\0\0'
    optional=pe+24
    sig=struct.unpack_from('<II',b,optional+96+4*8)
    header=b.index(b'\xef\xbe\xad\xdeNullsoftInst')-4
    end=header+struct.unpack_from('<I',b,header+24)[0]
    assert end<=len(b) and zlib.crc32(b[512:end-4])==struct.unpack_from('<I',b,end-4)[0],arg
    print(Path(arg).name,'embedded signature directory',sig,'NSIS CRC passed',hashlib.sha256(b).hexdigest())
