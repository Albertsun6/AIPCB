"""ESP32-C3 digital boot, UART, corruption and real ROM protocol on QEMU only."""
import argparse, contextlib, hashlib, json, os, select, socket, subprocess, tempfile, time
from pathlib import Path
from esptool.targets.esp32c3 import ESP32C3ROM
if not __debug__: raise SystemExit('assertions required')
qemu = os.environ.get('QEMU','qemu-system-riscv32')
parser=argparse.ArgumentParser()
parser.add_argument('--uart-control',action='store_true',help='QEMU-only UART mode 2, never target signoff')
parser.add_argument('--probe',action='store_true',help='Check SYNC only in 20 fresh emulator instances')
args=parser.parse_args()
strap=2 if args.uart_control else 5
print('CONTROL 0x2 UART0 only' if args.uart_control else 'TARGET 0x5 joint download')
images=Path(__file__).parent/'images'
def uart_read(proc,length,timeout):
    if not select.select([proc.stdout],[],[],timeout)[0]:return b''
    data=os.read(proc.stdout.fileno(),length)
    if not data: raise RuntimeError('emulator exited')
    return data
class Channel:
    """esptool serial adapter. Only reads/writes pipes to the spawned emulator."""
    timeout=3
    def __init__(self,proc):self.proc=proc
    def write(self,b):return self.proc.stdin.write(b)
    def read(self,n):return uart_read(self.proc,n,self.timeout) if n else b""
    def inWaiting(self):return 0
    def expect(self,needle,timeout=8):
        buf=b''
        until=time.monotonic()+timeout
        while needle not in buf and time.monotonic()<until:
            buf+=uart_read(self.proc,4096,.1)
            if len(buf)>65536:break
        assert needle in buf,(needle,buf[-480:])
        return buf
@contextlib.contextmanager
def machine(flash,strap):
    qmp=flash.parent/'qmp'
    qmp.unlink(missing_ok=True)
    cmd=[qemu,'-global',f'driver=esp32c3.gpio,property=strap_mode,value={strap}','-M','esp32c3','-S','-display','none','-nic','none','-monitor','none',
         '-qmp','unix:'+str(qmp)+',server=on,wait=off','-serial','stdio',
         '-drive','if=mtd,format=raw,file='+str(flash)]
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.PIPE,bufsize=0)
    try:
        with socket.socket(socket.AF_UNIX) as sk:
            sk.settimeout(4)
            for _ in range(100):
                if qmp.exists():break
                time.sleep(.02)
            sk.connect(str(qmp))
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
def handshake(io):
    out=io.expect(b'download\r\n')
    assert b'boot:0x%x'%strap in out and (b'UART0_BOOT' if strap==2 else b'DOWNLOAD') in out
    time.sleep(.01)
    rom=ESP32C3ROM(io)
    try:
        rom.sync()
    except Exception:
        time.sleep(.05)
        dump=uart_read(io.proc,2048,.2)
        for s in dump.splitlines():
            if b'MTVAL' in s or b'PC      :' in s or b'Meditation' in s:print(s.decode(errors='replace')[:120])
        raise
    assert not rom.sync_stub_detected
    return rom
def normal(flash):
    with machine(flash,13) as io:
        out=io.expect(b'AIPCB C3 R1 READY\r\n')
        assert b'POWERON' in out and b'SPI_FAST_FLASH_BOOT' in out and b'mode:DIO' in out and b'boot:0xd' in out
        print('boot 0xd SPI_FAST_FLASH_BOOT, DIO, READY')
        for line,reply in [('PING','PONG R1'),('LED ON','OK ON'),('ECHO 735b194','735b194'),('LED OFF','OK OFF'),('ECHO '+'x'*27,'ERR'),('PING','PONG R1')]:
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
    if args.probe:
        passed=0
        for attempt in range(20):
            with machine(filename,strap) as io:
                try:handshake(io)
                except Exception as e: print(attempt+1,'FAIL',str(e)[:110])
                else:
                    passed+=1
                    print(attempt+1,'SYNC')
        print('SYNC',passed,'/ 20')
        raise SystemExit(0 if passed==20 else 1)
    normal(filename)
    before=filename.read_bytes()
    with filename.open('r+b') as file:
        file.seek(65536)
        file.write(b'\0')
    with machine(filename,13) as io:
        fail=io.expect(b'SPI_FAST_FLASH_BOOT')
        end=time.monotonic()+2
        while time.monotonic()<end and len(fail)<16000:fail+=uart_read(io.proc,4096,.1)
        assert b'READY' not in fail and fail.count(b'RTC_SW_SYS_RST')>=2,fail[:300]
        print('REJECT corrupted app, at least two RTC_SW_SYS_RST and no READY')
    with machine(filename,strap) as io:
        rom=handshake(io)
        rom.flash_spi_attach(0)
        rom.flash_set_parameters(len(flash))
        blocks=rom.flash_begin(len(blob),65536)
        size=rom.FLASH_WRITE_SIZE
        for seq in range(blocks):rom.flash_block(blob[size*seq:size*(seq+1)].ljust(size,b'\xff'),seq)
        assert rom.flash_md5sum(65536,len(blob))==hashlib.md5(blob).hexdigest()
        print('PASS ROM sync, erase and write',blocks,'blocks, ROM MD5 matches')
        # Manual reset is the design path. Relaunch SPI after the verified write.
    assert filename.read_bytes()==before
    print('PASS entire emulated flash matches pre-corruption copy')
    normal(filename)
    print('CONTROL ONLY' if strap==2 else 'TARGET SAMPLE', 'boot, exchange and ROM recovery; no physical UART or RF test.')
