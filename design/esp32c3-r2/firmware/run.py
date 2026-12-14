"""ESP32-C3 digital boot, UART, corruption and real ROM protocol on QEMU only."""
import sys, argparse, contextlib, hashlib, json, os, select, socket, subprocess, tempfile, time
from pathlib import Path
from esptool.targets.esp32c3 import ESP32C3ROM
if not __debug__: raise SystemExit('assertions required')
qemu = os.environ.get('QEMU','qemu-system-riscv32')
parser=argparse.ArgumentParser()
from esptool.util import FatalError
parser.add_argument('strap',type=int,choices=[5,7])
parser.add_argument('test',choices=['boot','sessions','restore','negative','old','pilot','challenge','direct'])
args=parser.parse_args()
strap=args.strap
spi=strap|8
print('Joint',hex(strap),'SPI',hex(spi),args.test)
rom_directory=os.environ['C3_ROM_DIR']
assert not any(k.startswith('E2_') for k in os.environ), "clear ambient E2_ settings"
profile=Path(os.environ['C3_EMU_PROFILE']).read_bytes()
sha=lambda b:hashlib.sha256(b).hexdigest()
assert sha(profile)=='7c19efa6ecf5025a7ba704ad5428de040ba77698e837d56f2cc96eff76cb9a42'
assert sha((Path(rom_directory)/'esp32c3-rom.bin').read_bytes())=='8b41b9b114e110e373a58188e6e86b044719f3b4e6da0441c6e8b68b72986651'
def identity(message):
    assert b'esp32c3-eco7-20230720' in message
images=Path(__file__).resolve().parent/'images'
subprocess.run([sys.executable,'-IB',str(images.parent/'check.py'),str(images)],check=True,stdout=subprocess.DEVNULL)
def uart_read(proc,length,timeout):
    if not select.select([proc.stdout],[],[],timeout)[0]:return b''
    data=os.read(proc.stdout.fileno(),length)
    if not data: raise RuntimeError('emulator exited')
    return data
class Channel:
    """esptool serial adapter. Only reads/writes pipes to the spawned emulator."""
    timeout=3
    def __init__(self,proc):
        self.proc=proc
        self.rx=bytearray()
        self.tx=bytearray()
    def flushInput(self):
        while uart_read(self.proc,4096,0): pass
    def flushOutput(self): pass
    def write(self,b):
        self.tx.extend(b)
        n=self.proc.stdin.write(b)
        assert n==len(b)
        return n
    def read(self,n):
        b=uart_read(self.proc,n,self.timeout) if n else b""
        self.rx.extend(b)
        return b
    def inWaiting(self):return 0
    def expect(self,needle,timeout=8):
        buf=b''
        until=time.monotonic()+timeout
        while needle not in buf and time.monotonic()<until:
            buf+=uart_read(self.proc,4096,.1)
            if len(buf)>65536:break
        if needle not in buf:
            for line in buf.splitlines()[:8]:
                if line.startswith((b'ESP-ROM:',b'rst:',b'Guru Meditation',b'PC ')):
                    print(line.decode(errors='replace')[:100])
            print('FAIL missing',repr(needle))
            raise AssertionError('missing UART marker')
        return buf
@contextlib.contextmanager
def machine(flash,strap,**settings):
    meta=flash.parent/'metadata.bin'
    meta.write_bytes(profile)
    env=dict(os.environ,E2_BAUD="115200")
    env.update(settings)
    trace=flash.parent/'trace'
    qmp=flash.parent/'qmp'
    qmp.unlink(missing_ok=True)
    cmd=[qemu,'-global',f'driver=esp32c3.gpio,property=strap_mode,value={strap}','-M','esp32c3','-S','-icount','shift=3,sleep=off','-display','none','-nic','none','-monitor','none',
         '-qmp','unix:'+str(qmp)+',server=on,wait=off','-serial','stdio',
         '-drive','if=mtd,format=raw,file='+str(flash)]
    if rom_directory:cmd+=['-L',rom_directory]
    cmd+=['-drive',f'if=none,format=raw,id=metadata,file={meta}',
              '-global','driver=nvram.esp32c3.efuse,property=drive,value=metadata']
    log=trace.open('wb')
    proc=subprocess.Popen(cmd,stderr=log,env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,bufsize=0)
    try:
        with socket.socket(socket.AF_UNIX) as sk:
            sk.settimeout(4)
            for _ in range(100):
                if proc.poll() is not None:
                    raise RuntimeError(trace.read_text(errors='replace')[-400:])
                try:
                    sk.connect(str(qmp))
                    break
                except (FileNotFoundError,ConnectionRefusedError):
                    time.sleep(.02)
            else: raise TimeoutError('QMP did not listen')
            stream=sk.makefile('rb')
            assert 'QMP' in json.loads(stream.readline())
            def command(action,**kw):
                sk.sendall(json.dumps(dict(execute=action,arguments=kw)).encode()+b'\n')
                while True:
                    msg=json.loads(stream.readline())
                    if 'event' not in msg: break
                assert 'return' in msg,msg
                return msg['return']
            command('qmp_capabilities')
            prop=dict(path='/machine/gpio',property='strap_mode')
            assert command('qom-get',**prop)==strap
            command('cont')
            yield Channel(proc)
            command('quit')
            stream.close()
            proc.wait(timeout=5)
    finally:
        if proc.poll() is None:
            proc.terminate()
            proc.wait(timeout=5)
        log.close()
        assert meta.read_bytes()==profile
sync=bytes.fromhex('c0000824000000000007071220'+'55'*32+'c0')
def joint(io):
    out=io.expect(b'download\r\n')
    identity(out)
    assert b'boot:0x%x'%strap in out and b'DOWNLOAD' in out
    time.sleep(.01)
    return ESP32C3ROM(io)
def request(rom,io):
    rom.flush_input()
    io.rx.clear()
    io.tx.clear()
    try:rom.sync()
    except FatalError as error:
        assert bytes(io.tx)==sync and not io.rx and 'No serial data' in str(error), (len(io.rx),str(error))
        return False
    assert bytes(io.tx)==sync and not rom.sync_stub_detected
    check_ack(io.rx)
    return True
def check_ack(raw):
    assert len(raw)==112, len(raw)
    for j in range(0,112,14):
        a=raw[j:j+14]
        assert a[:5]==bytes.fromhex('c001080400') and a[5:9]!=bytes(4) and a[9:]==bytes.fromhex('00000000c0'),a.hex()
def handshake(io):
    rom=joint(io)
    for n in range(1,6):
        if request(rom,io):break
        time.sleep(.05)
    else: raise AssertionError("no SYNC in session")
    assert (rom.get_major_chip_version(),rom.get_minor_chip_version())==(1,1)
    return rom,n
def records(tag):
    return [list(map(int,l.split()[2:])) for l in trace.read_text().splitlines() if l.startswith('E2 '+tag+' ')]
def measure(n,detail=False):
    frames=records('frame')
    assert records('model')==[[115200,40000000]] and records('ep1-status')==[[2]]
    assert not records('ep1-pop') and not records('drop')
    assert records('sampling')==[[3700000,40000000]] and records('filter')==[[260]]
    assert len(frames)>=min(100,n*46) and len(records('pop'))>=min(n*46,100)
    for i,(index,ns,rate,div,valid,rx,edges) in enumerate(frames[:46*n]):
        assert index==i and rate==115200 and valid and 1<=rx<=128
        if i%46: assert ns-frames[i-1][1]==86805
    edges=records('edge')
    t0=edges[0][0]
    bits=[]
    last=1
    for k,b in enumerate(sync[:5]):
        for j,level in enumerate([0]+[(b>>i)&1 for i in range(8)]+[1]):
            if level!=last:bits.append([t0+k*86805+j*10**9//115200,level,len(bits)+1])
            last=level
    assert edges==bits
    poll=records('poll')[-1]
    assert poll[0]>0 and poll[1:]==[346,346,693,693],poll
    assert records('pulse')==[[40,346],[44,346]]
    count=records('detect')[-1]
    assert count[0]==0 and count[2]>=poll[0]
    assert records('divisor')[-1][1]==5552
    print('requests',n,'ACKs 8 rev 1.1 poll',*poll,'off',*count[1:],'div16 5552 pop',len(records('pop')))
    if detail:
        for line in trace.read_text().splitlines():
            if line.startswith('E2 ') and not line.startswith(('E2 frame','E2 pop')):print(line)
            elif line.startswith(('E2 frame','E2 pop')) and int(line.split()[2]) in (0,1,45,46,91,count[1]-1,count[1]):print(line)
def normal(flash):
    with machine(flash,spi) as io:
        out=io.expect(b'AIPCB C3 R2 READY\r\n')
        identity(out)
        assert b'POWERON' in out and b'SPI_FAST_FLASH_BOOT' in out and b'mode:DIO' in out and b'boot:0x%x'%spi in out
        print('boot',hex(spi),'SPI_FAST_FLASH_BOOT, DIO, READY')
        for line,reply in [('PING','PONG R2'),('LED ON','OK ON'),('ECHO 735b194','735b194'),('LED OFF','OK OFF'),('ECHO '+'x'*27,'ERR'),('PING','PONG R2')]:
            io.write((line+'\n').encode())
            expected=(reply+'\r\n').encode()
            assert io.expect(expected)==expected
            print(line,'=>',reply)
print(subprocess.check_output([qemu,'--version'],text=True).splitlines()[0])
with tempfile.TemporaryDirectory(prefix='c3-',dir='/tmp') as folder:
    filename=Path(folder)/'spi.bin'
    flash=bytearray(b'\xff'*4194304)
    for off,name in [(0,'bootloader'),(32768,'partitions'),(57344,'boot_app0'),(65536,'firmware')]:
        blob=(images/(name+'.bin')).read_bytes()
        flash[off:off+len(blob)]=blob
    filename.write_bytes(flash)

    trace=filename.parent/'trace'
    # Ignore ELF identifier and its two checksums only in the rebuild comparison.
    # check.py verifies image integrity separately. The ROM receives the untouched files.
    norm=bytearray(flash)
    app=memoryview(norm)[65536:65536+len(blob)]
    app[176:208]=bytes(32)
    app[-33:]=bytes(33)
    assert sha(norm)=='8cc812cb3da1943c93f54a0b5c7683e0e710d109475cf90af84c3e3bd34af2b8',sha(norm)
    print('R2 SHA256',sha(flash),'normalized',sha(norm))
    if args.test=='boot':
        with machine(filename,spi) as io:
            out=io.expect(b'AIPCB C3 R2 READY\r\n')
            identity(out)
            assert b'POWERON' in out and b'SPI_FAST_FLASH_BOOT' in out and b'mode:DIO' in out and b'boot:0x%x'%spi in out
            print('boot',hex(spi),'SPI_FAST_FLASH_BOOT, DIO, R2 READY')
        raise SystemExit
    if args.test=='old':
        with machine(filename,spi,E2_OLD='1') as io:
            identity(io.expect(b'AIPCB C3 R2 READY\r\n'))
            io.write(b'PING\n')
            assert not uart_read(io.proc,4096,.5)
        assert records('drop')[0]==[0,0,0] and records('divisor')[-1][1]==11111
        print('READY, no PONG, first frame rejected',records('frame')[0],records('sampling'))
        raise SystemExit
    if args.test in ('sessions','pilot'):
        rounds=20 if args.test=='sessions' else 1
        first=0
        for attempt in range(rounds):
            with machine(filename,strap) as io:
                rom,n=handshake(io)
            assert filename.read_bytes()==flash
            print(attempt+1,end=' ')
            measure(n,args.test=='pilot')
            first+=n==1
        print('sessions',rounds,'/',rounds,'first',first,'/',rounds)
        raise SystemExit
    if args.test=='direct':
        with machine(filename,strap,E2_DIRECT_COUNT='1') as io:
            rom,n=handshake(io)
        count=records('pulse')[0][1]
        assert count==347 and count+1!=40000000//115200
        print('N sensitivity requests',n,'count',count,'div16',records('divisor')[-1][1])
        raise SystemExit
    if args.test=='challenge':
        for pct in (0,-4,-2,2,4):
            rate=115200*(100+pct)//100
            with machine(filename,strap,E2_PROBE='1',E2_BAUD=str(rate)) as io:
                rom,n=handshake(io)
            tx=records('sent')
            check_ack(bytes(b for _,b in tx[:112]))
            assert tx[0][0]>=46*(n-1)+1
            print('baud',rate,'requests',n,'pulse',records('pulse')[0][1],'div16',records('divisor')[-1][1],'first TX at byte',tx[0][0])
        for prefix in (b'\x55',b'\x55'*32,sync):
            with machine(filename,strap,E2_PROBE='1') as io:
                joint(io)
                io.write(prefix+sync)
                raw=b''
                while len(raw)<112:
                    out=uart_read(io.proc,256,.25)
                    if not out:break
                    raw+=out
                if raw:check_ack(raw)
            tx=records('sent')
            assert raw==bytes(b for _,b in tx)
            print('continuous prefix',len(prefix),'RX frames',len(records('frame')),'off',records('detect')[-1],'first TX',tx[0][0] if tx else '-', 'bytes',len(raw))
        with machine(filename,strap,E2_USB=sync.hex(),E2_PROBE='1') as io:
            rom=joint(io)
            assert not request(rom,io)
            assert not request(rom,io)
        data=bytes(b for b, in records('ep1-tx'))
        check_ack(data[-112:])
        assert not records('sent') and len(records('ep1-pop'))==46
        print('EP1 early packet consumed 46, EP1 TX last 112 bytes verified, UART TX 0 during probes')
        raise SystemExit
    if args.test=='negative':
        with machine(filename,strap) as io:
            rom=joint(io)
            assert not request(rom,io)
            io.write(sync[:-1])
            assert not uart_read(io.proc,4096,.25)
            assert request(rom,io)
        print('truncated delimiter no response, intact retry ACKs 8')
        for opts in [dict(E2_AFTER='46',E2_NEW='57600'),dict(E2_80MHZ='1')]:
            with machine(filename,strap,**opts) as io:
                rom=joint(io)
                for _ in range(3):
                    assert not request(rom,io)
                    time.sleep(.05)
            print(opts,'no ACK, drops',len(records('drop')),'pulses',records('pulse'),'div16',records('divisor')[-1])
            assert len(records('frame'))==100 and records('drop')
        with machine(filename,strap,E2_USB=sync.hex()) as io:
            rom=joint(io)
            print('EP1 fixture serial result', [request(rom,io) for _ in range(2)])
        print('EP1 status',records('ep1-status'),'pops',len(records('ep1-pop')),'flushes',records('ep1-flush')[:15])
        assert records('ep1-status')==[[6]] and len(records('ep1-pop'))==46
        raise SystemExit
    normal(filename)
    before=filename.read_bytes()
    with filename.open('r+b') as file:
        file.seek(65536)
        file.write(b'\0')
    with machine(filename,spi) as io:
        fail=io.expect(b'SPI_FAST_FLASH_BOOT')
        identity(fail)
        end=time.monotonic()+2
        while time.monotonic()<end and len(fail)<16000:fail+=uart_read(io.proc,4096,.1)
        assert b'READY' not in fail and fail.count(b'RTC_SW_SYS_RST')>=2,fail[:300]
        print('REJECT corrupted app, at least two RTC_SW_SYS_RST and no READY')
    with machine(filename,strap) as io:
        rom,n=handshake(io)
        rom.flash_spi_attach(0)
        rom.flash_set_parameters(len(flash))
        blocks=rom.flash_begin(len(blob),65536)
        size=rom.FLASH_WRITE_SIZE
        for seq in range(blocks):rom.flash_block(blob[size*seq:size*(seq+1)].ljust(size,b'\xff'),seq)
        assert rom.flash_md5sum(65536,len(blob))==hashlib.md5(blob).hexdigest()
        print('PASS ROM sync, erase and write',blocks,'blocks, ROM MD5 matches')
        # Manual reset is the design path. Relaunch SPI after the verified write.
    measure(n)
    assert filename.read_bytes()==before
    print('PASS entire emulated flash matches pre-corruption copy')
    normal(filename)
    print('RESTORED',sha(before),'requests',n)
