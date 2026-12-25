"""Build a fourth OTA slot using only the free tail of this specific board."""
import binascii
import hashlib
from pathlib import Path
import struct

HERE = Path(__file__).resolve().parent
PRIVATE = HERE / 'private'
FW = HERE / 'firmware'
MPY = 0xc20000
FS = 0xe20000
SELECT = 0x610000
OLD_HASH = '3c398310d6ecff0938567f94b265c6ccc2223d1063ed267942b77f0d11ce307f'
BINARY_HASH = '20e5137d209bce30d4739d0bcc8df7c82142f438ea1d634b6c5532990cd8988c'

def check(test, msg):
    if not test:
        raise RuntimeError(msg)

def sha(b):
    return hashlib.sha256(b).hexdigest()

def selector(n):
    if not n:
        return b'\xff' * 8192
    seq = struct.pack('<I', n)
    record = seq + b'\xff'*20 + struct.pack('<II', 2, binascii.crc32(seq, 0xffffffff))
    return (b'\xff' * (4096 if n % 2 == 0 else 0) + record).ljust(8192,b'\xff')

def prepare():
    backup = (PRIVATE/'before-mpy.bin').read_bytes()
    check(sha(backup)=='fe82a2f26cf48a3b54bdbc9bc32200dfa426def728be173469c842a095ec0e1e','Backup mismatch')
    old = backup[0x8000:0x8c00]
    check(sha(old) == OLD_HASH and backup[0x8c00:0x9000] == b'\xff'*1024, 'Unexpected partition table')
    check(backup[MPY:] == b'\xff'*(len(backup)-MPY), 'Tail is in use')
    check(sha(backup[0x10000:0x55aab0])=='85a02ddc8160574ad0d288dcc0b03f5ec88bbb3de265b916e8b5e082e78dfd1c','Unexpected YOLO')
    for pos, length, digest in [(0x620000,988144,'7c2d70909cb25be054f447cbd4a6ed1f4febaf9bb823c0f71c27e8a9163c13bb'),
                                (0x920000,1019168,'dd883125fcc55cc31637b2683494e9757e335ca5904c27899d6e97334990ec1d')]:
        check(sha(backup[pos:pos+length])==digest,'Unexpected application at '+hex(pos))
    new = old[:192]
    for kind, sub, pos, length, name in ((0,18,MPY,FS-MPY,b'mpy'),(1,0x81,FS,len(backup)-FS,b'vfs')):
        new += struct.pack('<HBBII16sI',0x50aa,kind,sub,pos,length,name,0)
    new += b'\xeb\xeb'+b'\xff'*14+hashlib.md5(new).digest()
    image = (FW/'firmware-v1.29.0-FREENOVE_ESP32S3_CAM.bin').read_bytes()
    check(sha(image)==BINARY_HASH, 'Firmware asset does not match upstream')
    app = image[65536:]
    check(len(app) <= FS-MPY and app[0]==233 and app[12]==9 and hashlib.sha256(app[:-32]).digest()==app[-32:], 'Invalid S3 app')
    (PRIVATE/'empty-tail.bin').write_bytes(backup[MPY:])
    (PRIVATE/'mpy.bin').write_bytes(app)
    (PRIVATE/'table.bin').write_bytes(new.ljust(4096,b'\xff'))
    (PRIVATE/'old-table.bin').write_bytes(backup[0x8000:0x9000])
    (PRIVATE/'old-select.bin').write_bytes(backup[SELECT:SELECT+8192])
    for i, name in enumerate(('YOLO','Flow','Preview','MicroPython')):
        (PRIVATE/(name+'.bin')).write_bytes(selector(i))
    print('Backup',sha(backup),'Application',sha(app))

if __name__ == '__main__':
    prepare()
