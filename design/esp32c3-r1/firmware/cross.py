"""Independent ESP-Emulator check. The only serial connection is virtual UART on loopback."""
import argparse, hashlib, os, socket, subprocess, tempfile, time, contextlib
from pathlib import Path
import serial
from esptool.targets.esp32c3 import ESP32C3ROM
if not __debug__: raise SystemExit('enable assertions')
os.environ['ESP_EMU_DISABLE_AUTOUPDATES']='1'
emu=os.environ.get('ESP_EMU','esp-emu')
version=subprocess.check_output([emu,'--version'],text=True,stderr=subprocess.DEVNULL)
assert '1.5.0' in version
parser=argparse.ArgumentParser()
parser.add_argument('--recovery',choices=['joint','uart-control'])
parser.add_argument('--wafer',choices=['0.3','1.1'],help='synthetic identity in a temporary emulator image')
parser.add_argument('--identity',action='store_true',help='read only the simulated revision via UART-only control')
parser.add_argument('--no-usb-control',action='store_true',help='counterfactual model only, never a board acceptance result')
parser.add_argument('--gpio3-high',action='store_true',help='Exercise the other level on the LED pin during reset')
args=parser.parse_args()
spi=15 if args.gpio3_high else 13
joint=7 if args.gpio3_high else 5
assert spi & 13 == 13 and joint & 13 == 5
fixture=os.getenv('C3_EMU_PROFILE')
if fixture:assert args.wafer=='1.1' and not args.no_usb_control and os.getenv('C3_ROM_ELF')
if args.no_usb_control:assert args.wafer=='1.1' and os.getenv('C3_ROM_ELF') and not args.recovery
assert not (args.identity and args.recovery)

rom_file=os.getenv('C3_ROM_ELF')
if rom_file:
    assert hashlib.sha256(Path(rom_file).read_bytes()).hexdigest()=='9495e1453f36f7eec4112714ea1dca22d77808776adffa93dda7dda4393e8336'
    print('N4X v1.1 ROM ELF override')
else:print('default emulator ROM')
expected=b'esp32c3-eco7-20230720' if rom_file else b'esp32c3-api1-20210207'
print('ESP-Emulator 1.5.0; esptool 4.5.1, no stub; virtual UART0')
@contextlib.contextmanager
def device(mode,save=False):
    with socket.socket() as s:
        s.bind(('127.0.0.1',0))
        addr='127.0.0.1:'+str(s.getsockname()[1])
    cmd=[emu,'--chip','esp32c3','--firmware',str(flash),'--strap-mode',hex(mode),
         '--uart-tcp',addr,'--timeout','6s']
    if save:cmd[cmd.index('6s')]='25s';cmd.append('--save-state')
    if args.wafer:cmd+=['--efuse',str(meta)]
    if rom_file:cmd+=['--rom',rom_file]
    with subprocess.Popen(cmd,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL) as proc:
        try:
            for _ in range(500):
                assert proc.poll() is None
                try:port=serial.serial_for_url('socket://'+addr,timeout=.6)
                except serial.SerialException:time.sleep(.001)
                else:break
            else:raise TimeoutError('loopback UART')
            try:
                yield port
                if save:proc.wait(timeout=30)
            finally:port.close()
        finally:
            if proc.poll() is None:proc.terminate()
            proc.wait(timeout=3)
with tempfile.TemporaryDirectory() as tmp:
    flash=Path(tmp)/'virtual.bin'
    buf=bytearray(b'\xff'*4194304)
    for off,name in [(0,'bootloader'),(32768,'partitions'),(57344,'boot_app0'),(65536,'firmware')]:
        data=(Path(__file__).parent/'images'/(name+'.bin')).read_bytes()
        buf[off:off+len(data)]=data
    flash.write_bytes(buf)
    if args.wafer:
        if not rom_file:print('CONTROL ONLY: mismatched ROM and wafer')
        # QEMU-format emulator data. Set wafer identity only, keep block major at 1.
        meta=Path(tmp)/'metadata.bin'
        fields=bytearray(336)
        major,minor=map(int,args.wafer.split('.'))
        fields[24+12:24+16]=(minor<<18).to_bytes(4,'little')
        fields[24+20:24+24]=(major<<24).to_bytes(4,'little')
        fields[48+16]=1
        if fixture:
            official=Path(fixture).read_bytes()
            assert hashlib.sha256(official).hexdigest()=='7c19efa6ecf5025a7ba704ad5428de040ba77698e837d56f2cc96eff76cb9a42'
            fields[24:30]=official[24:30]
            assert fields==official
            print('ESP-Emulator v1.5.0 make-efuse virtual profile, default simulated MAC')
        if args.no_usb_control:
            print('CONTROL ONLY: temporary virtual metadata with USB download disabled')
            fields[16]=16
        meta.write_bytes(fields)
        print('Synthetic wafer',args.wafer,'SHA256',hashlib.sha256(fields).hexdigest())
    if args.identity or args.wafer:
        with device(2) as io:
            banner=io.read_until(b'download\r\n')
            assert b'boot:0x2' in banner and b'UART0_BOOT' in banner
            assert expected in banner
            print(banner.splitlines()[0].decode())
            rom=ESP32C3ROM(io)
            rom.sync()
            assert not rom.sync_stub_detected
            rev=f'{rom.get_major_chip_version()}.{rom.get_minor_chip_version()}'
            print('0x2 control ROM readback, simulated chip revision',rev)
            if args.wafer:
                assert rev==args.wafer and meta.read_bytes()==fields
                flag=rom.read_reg(rom.EFUSE_BASE+0x3c)>>4 & 1
                assert flag==int(args.no_usb_control)
                print('Virtual DIS_USB_SERIAL_JTAG_DOWNLOAD_MODE',flag)
        if args.identity:raise SystemExit(0)
    with device(spi) as io:
        banner=io.read_until(b'READY\r\n')
        print(banner.splitlines()[0].decode())
        assert expected in banner and b'boot:0x%x '%spi in banner and b'AIPCB C3 R1 READY' in banner,banner[-90:]
        for cmd,ans in [(b'PING',b'PONG R1'),(b'ECHO trial3',b'trial3'),(b'LED ON',b'OK ON'),(b'LED OFF',b'OK OFF')]:
            io.write(cmd+b'\n')
            assert io.readline()==ans+b'\r\n'
        print('PASS',hex(spi),'READY, PING, ECHO, LED ON/OFF')
    if args.recovery:
        assert rom_file, 'Set C3_ROM_ELF to the official v1.1 file'
        control=args.recovery=='uart-control'
        print('CONTROL ONLY 0x2' if control else 'TARGET '+hex(joint))
        buf[65536]=0
        flash.write_bytes(buf)
        with device(spi) as io:
            bad=io.read(1800)
            assert b'boot:0x%x '%spi in bad and b'READY' not in bad and bad.count(b'RTC_SW_SYS_RST')>=2,bad[:420]
            print('REJECT damaged image, repeated software resets without READY')
        mode=2 if control else joint
        with device(mode,save=True) as io:
            banner=io.read_until(b'download\r\n')
            assert expected in banner and b'boot:0x%x '%mode in banner,banner[:120]
            print(banner.decode(errors='replace').strip())
            for attempt in range(5):
                io.reset_input_buffer()
                rom=ESP32C3ROM(io)
                time.sleep(.05)
                try:rom.sync()
                except Exception as e:print('FAIL SYNC',attempt+1,str(e)[:90])
                else:break
            else:raise AssertionError('ROM synchronization failed')
            assert not rom.sync_stub_detected
            rom.flash_spi_attach(0)
            rom.flash_set_parameters(len(buf))
            blocks=rom.flash_begin(len(data),65536)
            size=rom.FLASH_WRITE_SIZE
            for seq in range(blocks):rom.flash_block(data[size*seq:size*(seq+1)].ljust(size,b'\xff'),seq)
            assert rom.flash_md5sum(65536,len(data))==hashlib.md5(data).hexdigest()
            print('PASS ROM MD5 after',blocks,'blocks, awaiting emulator state save')
        buf[65536]=data[0]
        assert flash.read_bytes()==buf
        with device(spi) as io:
            banner=io.read_until(b'READY\r\n')
            assert expected in banner and b'boot:0x%x '%spi in banner and b'AIPCB C3 R1 READY' in banner
            io.write(b'PING\n')
            assert io.readline()==b'PONG R1\r\n'
        print('FLASH EQUAL, READY and PONG after restart',args.recovery)
        raise SystemExit(0)
    print(hex(joint),'DOWNLOAD joint, 20 fresh instances, UART0 only')
    good=0
    for i in range(20):
        with device(joint) as io:
            banner=io.read_until(b'waiting for download\r\n')
            assert expected in banner,banner[:100]
            if not (b'boot:0x%x '%joint in banner and b'DOWNLOAD' in banner and b'waiting for download' in banner):
                print(i+1,'unconfirmed banner');continue
            time.sleep(.01)
            rom=ESP32C3ROM(io)
            try:
                rom.sync()
                assert not rom.sync_stub_detected
            except Exception as exc:
                more=io.read(1100)
                print(i+1,'FAIL',str(exc)[:90], 'load fault' if b'Load access fault' in more else 'unclassified')
            else:
                good+=1
                print(i+1,'SYNC')
    print(hex(joint),'SYNC',good,'/ 20')
    assert good==20
