"""Cross-check two complete, independently checked build directories including ELF provenance."""
from pathlib import Path
import sys,hashlib
if not __debug__:raise SystemExit('enable assertions')
def checked(path):
    blob=(path/'firmware.bin').read_bytes()
    assert blob[176:208]==hashlib.sha256((path/'firmware.elf').read_bytes()).digest()
    assert blob[-32:]==hashlib.sha256(blob[:-32]).digest()
    print('ELF SHA verified. App SHA256',hashlib.sha256(blob).hexdigest())
    return blob
a,b=map(Path,sys.argv[1:3])
for n in ['bootloader.bin','partitions.bin']:assert (a/n).read_bytes()==(b/n).read_bytes()
x,y=checked(a),checked(b)
assert len(x)==len(y) and x[:176]==y[:176] and x[208:-33]==y[208:-33]
print('Byte-identical',x==y)
print('PASS equal outside embedded ELF SHA256 at 0xb0, image XOR and trailing SHA256')
