"""Guard the installed factory slot and prepare an ESP-IDF ota_0 selector."""
from pathlib import Path
import hashlib, struct, binascii
root = Path('private')
old = (root/'verified.bin').read_bytes()
part = (root/'b/partition_table/partition-table.bin').read_bytes()
app = (root/'b/s3flow.bin').read_bytes()
assert hashlib.sha256(old).hexdigest() == '1c063dca89f39fa7e1b11606a78a0c8fd667cee679102f83320d976855db276e'
assert len(old) == 0x1000000 and len(part) <= 4096
assert hashlib.sha256(old[0x10000:0x55aab0]).hexdigest() == '85a02ddc8160574ad0d288dcc0b03f5ec88bbb3de265b916e8b5e082e78dfd1c'
assert old[0x610000:0x920000] == b'\xff'*0x310000
assert old[0x920000:0xc20000] == b'\xff'*0x300000
assert part[:96] == old[0x8000:0x8060]
assert struct.unpack_from('<HBBII',part,96) == (0x50AA,1,0,0x610000,8192)
assert struct.unpack_from('<HBBII',part,128) == (0x50AA,0,16,0x620000,0x300000)
assert struct.unpack_from('<HBBII',part,160) == (0x50AA,0,17,0x920000,0x300000)
assert 0xd0000 < len(app) <= 0x300000 and b'synthetic shift test' in app
seq = struct.pack('<I',1)
record = seq + b'\xff'*20 + struct.pack('<II',2,binascii.crc32(seq,0xffffffff))
(root/'select-flow.bin').write_bytes(record.ljust(8192,b'\xff'))
seq = struct.pack('<I',2)
record = seq + b'\xff'*20 + struct.pack('<II',2,binascii.crc32(seq,0xffffffff))
(root/'select-preview.bin').write_bytes(b'\xff'*4096 + record.ljust(4096,b'\xff'))
