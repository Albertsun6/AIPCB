"""Loopback only. Use R1 for read-only snapshots and an independent image for UART counters."""
import hashlib
import os
from pathlib import Path
import re
import select
import socket
import subprocess
import sys
import tempfile
import time

if not __debug__ or len(sys.argv) not in (2,3):
    raise SystemExit('uart_probe.py R1_IMAGES [PROBE_APP] with assertions enabled')
emu = os.environ['ESP_EMU']
rom = Path(os.environ['C3_ROM_ELF'])
meta = Path(os.environ['C3_EMU_PROFILE'])
os.environ['ESP_EMU_DISABLE_AUTOUPDATES']='1'
assert '1.5.0' in subprocess.check_output([emu,'--version'],text=True,stderr=subprocess.DEVNULL)
assert hashlib.sha256(rom.read_bytes()).hexdigest()=='9495e1453f36f7eec4112714ea1dca22d77808776adffa93dda7dda4393e8336'
assert hashlib.sha256(meta.read_bytes()).hexdigest()=='7c19efa6ecf5025a7ba704ad5428de040ba77698e837d56f2cc96eff76cb9a42'
images = Path(sys.argv[1])
flash = bytearray(b'\xff'*4194304)
for off,name in [(0,'bootloader'),(32768,'partitions'),(57344,'boot_app0'),(65536,'firmware')]:
    data=(images/(name+'.bin')).read_bytes()
    flash[off:off+len(data)]=data
digest=hashlib.sha256(flash).hexdigest()
print('ESP-Emulator 1.5.0 rev101 virtual v1.1, 4MB SHA256',digest,flush=True)
assert digest=='8ca2364ddf92fc783be973d4aa30315c59c3ce73afff48bf091208d281e50712'
diagnostic = len(sys.argv)==3
if diagnostic:
    app = Path(sys.argv[2]).read_bytes()
    assert 0<len(app)<0x140000
    flash[65536:]=b'\xff'*(4194304-65536)
    flash[65536:65536+len(app)]=app
    print('Probe only, application SHA256',hashlib.sha256(app).hexdigest())

def port():
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0))
        return sock.getsockname()[1]

def collect(io,stop,timeout):
    end=time.monotonic()+timeout
    result=b''
    while time.monotonic()<end and not stop(result):
        io.settimeout(max(.001,end-time.monotonic()))
        try: block=io.recv(4096)
        except socket.timeout: break
        if not block: raise RuntimeError('UART closed early')
        result+=block
    return result

def counter(io):
    banner = collect(io,lambda d:b'E1 HAL' in d and b'SEND' in d,3)
    assert b'eco7-20230720' in banner and b'boot:0xd' in banner and b'E1 HAL' in banner, 'missing probe banner'
    trace=banner[banner.index(b'E1 HAL'):]
    for i in (1,2):
        assert trace.count(b'SEND')==i
        io.sendall(b'\x55'*32)
        trace+=collect(io,lambda d:b'RECEIVED 32' in d and (i==2 or any(w in d for w in [b'SEND',b'BUSY'])),1.5)
        if b'BUSY' in trace: break
    return check_trace(trace)

def check_trace(trace):
    print(trace.decode().replace('\r','').strip())
    assert trace.count(b'RECEIVED 32')==trace.count(b'SEND')>0
    assert b'E1 TRM' in trace and trace.count(b'RECEIVED 32')==2 and b'BUSY' not in trace
    rows=re.findall(rb'(BEFORE|AFTER) ID=(\w+) CONF=(\w+) FILTER=(\w+) EDGE=(\d+) PULSE=([\d,]+)',trace)
    assert len(rows)==2*trace.count(b'SEND')
    changes=[]
    for a,b in zip(rows[::2],rows[1::2]):
        assert a[0]==b'BEFORE' and b[0]==b'AFTER'
        assert int(a[2],16)&(1<<27) and int(b[2],16)&(1<<27)
        changes.append(a[4:]!=b[4:])
    print('Counters changed HAL / TRM:',*changes)
    return rows

def contrast(path,tool):
    trm_args=['--inject-on','SEND HAL','--inject','U'*32,'--inject-on','SEND TRM','--inject','U'*32]
    if tool=='inject':
        args=[emu,'--chip','esp32c3','--firmware',path,'--strap-mode','0xd','--efuse',fixture,
              '--rom',rom,'--timeout','6s']+trm_args
        banner=b'eco7-20230720'
    else:
        q=os.environ['QEMU']
        version=subprocess.check_output([q,'--version'],text=True).splitlines()[0]
        assert '9.2.2_20261109' in version
        print(version,'stock ROM only')
        args=[q,'-M','esp32c3','-global','driver=esp32c3.gpio,property=strap_mode,value=13',
              '-display','none','-nic','none','-monitor','none','-serial','stdio',
              '-drive','if=mtd,format=raw,file='+str(path)]
        banner=b'api1-20210207'
    with subprocess.Popen(args,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL) as p:
        try:
            end=time.monotonic()+5
            buf=b''
            count=0
            while time.monotonic()<end and select.select([p.stdout],[],[],2)[0]:
                extra=os.read(p.stdout.fileno(),4096)
                if not extra: break
                buf+=extra
                if tool=='stdio' and buf.count(b'SEND')>count:
                    p.stdin.write(b'U'*32)
                    p.stdin.flush()
                    count+=1
                if b'E1 END' in buf or b'BUSY' in buf: break
            assert banner in buf and b'E1 HAL' in buf and b'E1 END' in buf
            return check_trace(buf[buf.index(b'E1 HAL'):])
        finally:
            if p.poll() is None: p.terminate()
            p.wait(timeout=3)

def inspect(io,gdb_port,mode,send):
    banner=collect(io,lambda d:b'download\r\n' in d,1)
    assert b'eco7-20230720' in banner and ('boot:'+hex(mode)).encode() in banner and b'download\r\n' in banner, 'missing ROM banner'
    if send: time.sleep(send/1000)
    if send: io.sendall(bytes.fromhex('c0 00 08 24 00 00 00 00 00 07 07 12 20')+b'\x55'*32+b'\xc0')
    ack=bytes.fromhex('c0 01 08 04 00 07 07 12 20 00 00 00 00 c0')
    data=collect(io,lambda d:False,.25)
    # Read PC/RA and status only. No access to the FIFO data register.
    args=[os.environ['C3_GDB'],'-q','-nx','-batch','-iex','set auto-load off',rom,
          '-ex','target remote 127.0.0.1:'+str(gdb_port),'-ex','info reg pc ra']
    addresses = [0x60004038]+[0x60000000+off for off in [0x14,0x18,0x1c,0x20,0x28,0x2c,0x30,0x68,0x70,0x74,0x80]]
    for address in addresses: args+=['-ex','x/1wx '+hex(address)]
    out=subprocess.check_output(args+['-ex','detach'],timeout=5,text=True)
    regs={int(k,16):int(v,16) for k,v in re.findall(r'^0x([a-f0-9]+):\s+0x(\w+)',out,re.M)}
    assert regs[addresses[0]]&15==mode
    pc,ra=[re.search('^'+r+r'\s+0x\w+\s+0x\w+ <([^>]+)>',out,re.M)[1] for r in ('pc','ra')]
    print(hex(mode),'SYNC+%dms'%send if send else 'idle','bytes',len(data),'acks',data.count(ack),pc,ra)
    print(' '.join('%08x'%regs[a] for a in addresses),flush=True)
    if mode==2 and send: assert ack in data
    if not send: assert not data

def experiment(path,mode,send):
    uart=port()
    args=[emu,'--chip','esp32c3','--firmware',path,'--strap-mode',hex(mode),'--uart-tcp',
          '127.0.0.1:'+str(uart),'--efuse',fixture,'--rom',rom,'--timeout','12s']
    if not diagnostic:
        debug=port()
        assert debug!=uart
        args+=['--gdb',str(debug)]
    with subprocess.Popen(args,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL) as p:
        try:
            for _ in range(1000):
                assert p.poll() is None
                try: io=socket.create_connection(('127.0.0.1',uart),timeout=.2)
                except OSError: time.sleep(.0002)
                else: break
            else: raise TimeoutError('virtual UART')
            with io:
                if diagnostic: return counter(io)
                else: inspect(io,debug,mode,send)
        finally:
            if p.poll() is None: p.terminate()
            p.wait(timeout=3)

with tempfile.TemporaryDirectory() as tmp:
    path=Path(tmp)/'virtual.bin'
    path.write_bytes(flash)
    fixture=Path(tmp)/"sim.efuse"
    fixture.write_bytes(meta.read_bytes())
    if diagnostic:
        print('TCP')
        tcp=experiment(path,13,False)
        assert fixture.read_bytes()==meta.read_bytes()
        print('Internal inject')
        inject=contrast(path,'inject')
        assert tcp==inject and all(int(row[3],16)==0x104 for row in tcp[2:])
        print('QEMU stdio')
        stock=contrast(path,'stdio')
        print('ESP and QEMU counter fields match:',[r[4:] for r in tcp]==[r[4:] for r in stock])
    else:
        print('STRAP DIV FILTER STATUS CONF0 LOW HIGH RXD FIFO_ADDR POS NEG ID (hex)')
        for mode in (5,7,2):
            for send in (0,2,50,350):
                assert fixture.read_bytes()==meta.read_bytes()
                experiment(path,mode,send)
    assert fixture.read_bytes()==meta.read_bytes() and path.read_bytes()==flash
