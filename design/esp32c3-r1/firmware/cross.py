"""Independent ESP-Emulator check. The only serial connection is virtual UART on loopback."""
import os, socket, subprocess, tempfile, time, contextlib
from pathlib import Path
import serial
from esptool.targets.esp32c3 import ESP32C3ROM
if not __debug__: raise SystemExit('enable assertions')
os.environ['ESP_EMU_DISABLE_AUTOUPDATES']='1'
emu=os.environ.get('ESP_EMU','esp-emu')
version=subprocess.check_output([emu,'--version'],text=True,stderr=subprocess.DEVNULL)
assert '1.5.0' in version
print('ESP-Emulator 1.5.0; esptool 4.5.1, no stub; virtual UART0')
@contextlib.contextmanager
def device(mode):
    with socket.socket() as s:
        s.bind(('127.0.0.1',0))
        addr='127.0.0.1:'+str(s.getsockname()[1])
    cmd=[emu,'--chip','esp32c3','--firmware',str(flash),'--strap-mode',hex(mode),
         '--uart-tcp',addr,'--timeout','6s']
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
    with device(13) as io:
        banner=io.read_until(b'READY\r\n')
        assert b'boot:0xd' in banner and b'AIPCB C3 R1 READY' in banner,banner[-90:]
        for cmd,ans in [(b'PING',b'PONG R1'),(b'ECHO trial3',b'trial3'),(b'LED ON',b'OK ON'),(b'LED OFF',b'OK OFF')]:
            io.write(cmd+b'\n')
            assert io.readline()==ans+b'\r\n'
        print('PASS 0xd READY, PING, ECHO, LED ON/OFF')
    good=0
    for i in range(20):
        with device(5) as io:
            banner=io.read_until(b'waiting for download\r\n')
            if not (b'boot:0x5' in banner and b'DOWNLOAD' in banner and b'waiting for download' in banner):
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
    print('0x5 SYNC',good,'/ 20')
    assert good==20
