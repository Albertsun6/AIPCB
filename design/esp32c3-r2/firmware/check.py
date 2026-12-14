"""Verify image envelopes and offline recovery from a single corrupt app."""
from pathlib import Path
import hashlib, struct, sys, functools, operator
if not __debug__: raise SystemExit('assertions required')
folder=Path(sys.argv[1])
items={0:'bootloader',0x8000:'partitions',0xe000:'boot_app0',0x10000:'firmware'}
data={addr:(folder/(f+'.bin')).read_bytes() for addr,f in items.items()}
for off in data: print(hex(off),items[off],len(data[off]),hashlib.sha256(data[off]).hexdigest())
def image(blob):
    assert blob[0]==0xe9 and 0<blob[1]<=16
    assert blob[2:4]==bytes([2,32]) and blob[12:14]==bytes([5,0]) and blob[23]==1
    idx=24
    xor=0xef
    for _ in range(blob[1]):
        length=struct.unpack_from('<I',blob,idx+4)[0]
        idx+=8
        assert length%4==0 and idx+length<=len(blob)-33
        xor=functools.reduce(operator.xor,blob[idx:idx+length],xor)
        idx+=length
    idx=idx//16*16+15
    assert blob[idx]==xor and blob[idx+1:]==hashlib.sha256(blob[:idx+1]).digest()
image(data[0])
image(data[65536])
assert b'AIPCB C3 R2 READY' in data[65536] and b'PONG R2' in data[65536]
p=data[0x8000]
pos=0
part={}
end=0x9000
while p[pos:pos+2]==b'\xaaP':
    typ,sub,offset,length,label=struct.unpack_from('<BBII16s',p,pos+2)
    assert length>0 and offset>=end and offset+length<=4*1024**2
    end=offset+length
    part[label.rstrip(b'\0')]=(typ,sub,offset,length)
    pos+=32
assert p[pos:pos+2]==b'\xeb\xeb' and p[pos+16:pos+32]==hashlib.md5(p[:pos]).digest()
assert part[b'app0']==(0,16,0x10000,0x140000) and part[b'otadata']==(1,0,0xe000,0x2000)
assert len(data[0])<=32768 and len(p)<=4096 and len(data[0xe000])==8192 and len(data[65536])<=0x140000
flash=bytearray(b'\xff'*4194304)
def restore():
    for off,blob in data.items():flash[off:off+len(blob)]=blob
def app():return flash[65536:65536+len(data[65536])]
restore()
before=hashlib.sha256(flash).digest()
flash[65536+512]^=1
try:image(app())
except AssertionError:print('REFUTED corrupt app accepted')
else:raise AssertionError('bad checksum accepted')
restore()
image(app())
assert hashlib.sha256(flash).digest()==before
print('PASS ESP32-C3 4MB DIO 40MHz, checksum + SHA, partition ranges + MD5, offline reflash equality')
print('NOT TESTED ROM execution, OTA selection at runtime, radio, physical flash or UART.')
