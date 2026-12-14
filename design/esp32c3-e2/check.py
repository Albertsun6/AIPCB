"""Offline consistency, independent pulse reconstruction, optional ngspice. No device I/O."""
from pathlib import Path
import subprocess, sys, re
if not __debug__: raise SystemExit('Use assertions')
base=Path(__file__).resolve().parent
def get(name): return (base/name).read_text()
def straps(variable):
    import xml.etree.ElementTree as ET
    nets={n.get("name"):{v.get("ref")+"."+v.get("pin") for v in n}
          for n in ET.parse(base.parent/'esp32c3-r1/cad/c3.xml').findall('.//net')}
    assert {'R1.1','R7.2','R8.2'}<=nets['/V33']
    assert nets['/IO2']=={'M1.5','R1.2'} and nets['/IO8']=={'M1.22','R7.1'}
    assert nets['/IO9']=={'M1.23','R8.1','SW2.3','SW2.4'} and nets['/LED']=={'M1.6','R2.2'}
    positions=[2,3,8,9]
    return {sum((1<<i) for i,gpio in enumerate(positions) if gpio in (2,8) and gpio!=variable or gpio==variable and high) for high in (0,1)}
assert straps(3)=={5,7} and straps(2)!={5,7}
print('R1 XML straps GPIO3 varies, reject varying GPIO2')
def check(s,mode):
    pre=f'Joint {hex(mode)} SPI {hex(mode|8)} '
    assert [l[len(pre):] for l in s.splitlines() if l.startswith(pre)]==['old','direct','pilot','sessions','restore','negative','challenge']
    assert 'READY, no PONG, first frame rejected' in s
    assert 'N sensitivity requests 2 count 347 div16 5568' in s
    def obs(name):
        return [[int(j) for j in x.split()[2:]] for x in s.splitlines() if x.startswith('E2 '+name+' ')]
    flips=obs('edge')
    t=flips[0][0]
    # Independently reconstruct a SLIP delimiter and request header, LSB first.
    bits=''.join('0'+format(b,'08b')[::-1]+'1' for b in bytes.fromhex('c000082400'))
    events=[(t+i//10*86805+i%10*10**9//115200,int(v)) for i,v in enumerate(bits) if v!=('1'+bits)[i]]
    assert flips==[[ns,v,i+1] for i,(ns,v) in enumerate(events)],'edge timeline'
    count=40000000//115200-1
    assert obs('pulse')==[[40,count],[44,count]],'counter encoding'
    assert obs('divisor')[-1][1]==(count+1)*16
    assert obs('ep1-status')==[[2]] and obs('detect')[0]==[1,0,0]
    for index,ns,baud,div,valid,fifo,total in obs('frame'):
        assert valid and baud==115200 and 1<=fifo<=128
        if index<46:assert ns==t+(index+1)*86805
    cases=s.split(pre+'sessions\n')[1].split(pre+'restore\n')[0].splitlines()
    assert cases[-1]=='sessions 20 / 20 first 0 / 20' and len(cases)==22
    for i,line in enumerate(cases[1:-1],1):
        m=re.fullmatch(fr'{i} requests 2 ACKs 8 rev 1\.1 poll (\d+) 346 346 693 693 off (\d+) (\d+) div16 5552 pop 100',line)
        assert m,'session record'
        poll,off,end=map(int,m.groups())
        assert 0<poll<=end and 0<off<46
    assert s.count(f'boot {hex(mode|8)} SPI_FAST_FLASH_BOOT, DIO, READY')==2
    assert s.count('PING => PONG R1')==4 and s.count('ECHO 735b194 => 735b194')==2
    assert 'REJECT corrupted app, at least two RTC_SW_SYS_RST and no READY' in s
    assert 'PASS ROM sync, erase and write 265 blocks, ROM MD5 matches' in s
    assert 'RESTORED 8ca2364ddf92fc783be973d4aa30315c59c3ce73afff48bf091208d281e50712 requests 2' in s,'flash digest'
    assert s.count('no ACK, drops')==2 and 'truncated delimiter no response, intact retry ACKs 8' in s
    assert 'EP1 early packet consumed 46, EP1 TX last 112 bytes verified, UART TX 0 during probes' in s
    for baud in (115200,110592,112896,117504,119808):
        n=40000000//baud
        assert f'baud {baud} requests 2 pulse {n-1} div16 {16*n} first TX at byte 92' in s
for mode in (5,7):
    s=get(f'joint-{mode}.txt')
    check(s,mode)
    for old,new,why in [('E2 edge ','E2 omitted ','edge timeline'),('E2 pulse 40 346','E2 pulse 40 347','counter encoding'),('20 requests 2 ACKs 8','20 requests 2 ACKs 7','session record'),('RESTORED 8','RESTORED 0','flash digest')]:
        try:check(s.replace(old,new,1),mode)
        except AssertionError as e:assert str(e)==why
        else:raise AssertionError('accepted mutation '+why)
        print(hex(mode),'REJECT',why)
def run(*args):
    return subprocess.run([sys.executable,'-IB',*args],cwd=base,capture_output=True,text=True)
report=run('bounds.py')
assert report.returncode==0 and report.stdout==get('bounds.txt'),report.stderr
if '--spice' in sys.argv:
    old=run('reset.py','7')
    assert old.returncode==1 and old.stderr.endswith('AssertionError: premature release on slow supply\n'),old.stderr
    new=run('reset.py','140')
    assert new.returncode==0,new.stderr
    assert old.stdout+old.stderr.splitlines()[-1]+'\n'+new.stdout==get('reset.txt')
    print('ngspice reproduced both ramp outcomes and retained the fast-dip failure')
print('E2 transcript and calculations consistent. Not a ROM rerun or board signoff.')
