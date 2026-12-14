"""Local-only S0 / A1 interface check. Run with Python 3 and KiCad CLI 10."""
import csv
from hashlib import sha256
from itertools import product
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

here = Path(__file__).resolve().parent
root = here.parents[1]
a1 = root/'design/uart-a1/uart'
cli = sys.argv[1] if len(sys.argv)>1 else 'kicad-cli'
if not __debug__:
    raise RuntimeError('Assertions required')

def digest(path):
    return sha256(path.read_bytes()).hexdigest()

def rows(path):
    with path.open(encoding='utf-8') as f:
        return list(csv.DictReader(f))

# Verify only dependencies used here. Previous checks are not re-executed.
for path, expected in {
    'research/rk3588-interfaces.csv':'96a6d3c826ab39dcf755d30be3dddf2443c64862ace93182e874b760f86715f5',
    'research/check_rk3588_startup.py':'6170fed784fee0517800293d97098ca2e18d09567a6497b04296c7bd5f3d0ea9',
    'design/uart-a1/uart/uart.kicad_sch':'57d007a7a7a1cd9db0d8e00f5e9c26341eb71093cbf1f8e80af148056464dab8',
    'design/rk3588-a0/budget.py':'372d1350634b9d59c1d69211ff9e1241e56a01f30df5f181256f86cd9019767e',
    'design/power-review/dual/connections.csv':'3e135751cdafb2f60f56023f0c00cc2377d26ad166050c6db15c18b36107d498',
    'boards/rk3588-balls.csv':'65ca1b03cf90754d9fcae3853680883b3931b90071654de15cfde0b66badafaf',
}.items():
    assert digest(root/path)==expected, path
sys.path[:0] = [str(root/'research'), str(root/'design/rk3588-a0')]
from check_rk3588_startup import pins
from budget import isol

base = rows(root/'research/rk3588-interfaces.csv')
patch = rows(here/'interfaces.csv')
balls = {r['位置']:r for r in rows(root/'boards/rk3588-balls.csv')}
rails = {r['球位']:r for r in rows(root/'design/power-review/dual/connections.csv')}
assert all(balls[pins[k]]['两板占位']=='有球' for k in
           ('UART2_TX_M0','UART2_RX_M0','PMUIO2','PMUIO2_1V8'))
states = '独立冷启 进入下载 串口调试 核心失电 外设失电 待机带请求'.split()
# Bridge disconnected at cold boot/download. Powered and still requesting in retention.
def interface(data, supply):
    steady = [r for r in base if r['核心板端'] not in ('UART_TX','UART_RX')]
    assert len(steady)==9 and len(data)==4
    assert len({r['核心板端'] for r in steady+data})==13
    for key in ('PMUIO2','PMUIO2_1V8'):
        assert rails[pins[key]]['域']==key
    assert supply==pins['PMUIO2']=='P28'
    assert pins['PMUIO2_1V8']=='R27'
    for p,channel,mv in [('P28','M-P4','3300'),('R27','M-P6','1800')]:
        assert [rails[p][k] for k in ('候选通道','图示默认mV','DTS待机')]==[channel,mv,'on']
    expected = {
        '调试发送':'BR_RX BRIDGE_RX J8 Z/Z Z/Z O/I Z/I Z/Z Z/I',
        '调试接收':'BR_TX BRIDGE_TX J1 Z/Z Z/Z I/O I/Z Z/Z I/O',
        '调试侧电源':'VIO_BR BRIDGE_VIO J7 Z/Z Z/Z I/O I/O Z/Z I/O',
        '调试请求':'DBG_REQ BRIDGE_REQ LOCAL_GATE>J6 Z/Z Z/Z I/O Z/Z Z/Z I/O',
    }
    assert [r["功能"] for r in data]==list(expected)
    for r in data:
        assert r['未定约束'] and None not in r
        assert [r.get(k) for k in ['核心板端','测试底板端','A1边界']+states]==expected[r['功能']].split()

def export(folder, name, erc=False):
    def run(*args):
        subprocess.run([cli,'sch',*args,name+'.kicad_sch'],cwd=folder,check=True,capture_output=True)
    if erc:
        run('erc','--severity-all','--exit-code-violations','-o','erc.txt')
    run('export','netlist','--format','kicadxml','-o','net.xml')
    xml = ET.parse(folder/'net.xml')
    comps = xml.findall('components/comp')
    ns = xml.findall('nets/net')
    if name=='series':
        assert all({'exclude_from_board','exclude_from_bom'} <=
                   {p.get('name') for p in c.findall('property')} for c in comps)
    nets = {n.get('name').lstrip('/'):sorted(p.get('ref')+'.'+p.get('pin') for p in n) for n in ns}
    parts = {c.get('ref'):c.findtext('value') for c in comps}
    assert len(nets)==len(ns) and len(parts)==len(comps)
    return parts,nets

def join(cell, series):
    parts,nets = cell
    values,wires = series
    assert all(parts[r['A1边界']]==r['核心板端'] for r in patch[:3])
    assert parts['J6']=='DBG_EN' and parts['J3']=='VIO_CORE'
    assert parts['U1']=='TXU0202DCUR' and parts['R1']=='10k'
    assert nets=={'CORE_TX':['J5.1','U1.5'],'BR_RX':['J8.1','U1.8'],
                  'BR_TX':['J1.1','U1.1'],'CORE_RX':['J4.1','U1.4'],
                  'VIO_CORE':['C1.1','J3.1','U1.3'],'VIO_BR':['C2.1','J7.1','U1.7'],
                  'DBG_EN':['J6.1','R1.1','U1.6'],'GND':['C1.2','C2.2','J2.1','J9.1','R1.2','U1.2']}
    assert values==dict(X1=pins['UART2_TX_M0'],X3=pins['UART2_RX_M0'],
                        X2='A1.J5',X4='A1.J4',R2='100',R3='100')
    for i,signal in enumerate(('TX','RX')):
        local = 'CORE_'+signal
        assert values['X'+str(2*i+2)]=='A1.'+nets[local][0].split('.')[0]
        assert wires[local]==['R%d.2'%(i+2),'X%d.1'%(2*i+2)]
        assert wires['UART2_'+signal+'_M0']==['R%d.1'%(i+2),'X%d.1'%(2*i+1)]
    assert len(wires)==4

def reject(name, function, *args):
    try:
        function(*args)
    except AssertionError:
        print('REJECT',name)
        return
    raise RuntimeError('Missed '+name)

print('Review only | KiCad',subprocess.check_output([cli,'version'],text=True).strip())
interface(patch,'P28')
print('13 roles = 9 inherited + 4 revised/new | 4 x 5 cells + 4 retention cases')
print('P28 M-P4 3300 mV candidate -> J3 | R27 M-P6 1800 mV separate | J7 bridge only')
for name,idx,key,bad in [('request wired directly to OE',3,'A1边界','J6'),
        ('shared supply',2,'测试底板端','VIN'),('raw TX retained after isolation',0,'外设失电','O/Z'),
        ('drive into lost core',3,'核心失电','I/O'),('retention output active',0,'待机带请求','O/I')]:
    copy = [r.copy() for r in patch]
    copy[idx][key] = bad
    reject(name,interface,copy,'P28')
reject('missing VIO_BR',interface,[r for r in patch if r['核心板端']!='VIO_BR'],'P28')
reject('R27 mistaken for UART voltage',interface,patch,'R27')

with tempfile.TemporaryDirectory() as tmp:
    d = Path(tmp)
    shutil.copytree(a1,d/'uart')
    cell = export(d/'uart','uart')
    for f in ('series.kicad_pro','S0.kicad_sym','sym-lib-table'):
        shutil.copy(here/f,d/f)
    source = here/'series.kicad_sch'
    sch = d/source.name
    original = source.read_text()
    sch.write_text(original)
    join(cell,export(d,'series',True))
    print('S0 ERC 0 errors/warnings | 6 abstract parts | 4 nets joined to A1 via X2/X4')
    print('P29 -> R2 -> A1.J5 -> U1.5/8 -> J8 -> BRIDGE_RX')
    print('BRIDGE_TX -> J1 -> U1.1/4 -> A1.J4 -> R3 -> R29')
    for name,a,b in [('swap SoC balls','P29','R29'),('swap A1 ports','A1.J4','A1.J5'),
                     ('bypass R2','100','0')]:
        old,new = ['"Value" "'+x+'"' for x in (a,b)]
        modified = original.replace(old,'TEMP_SWAP',1).replace(new,old).replace('TEMP_SWAP',new)
        assert modified!=original
        sch.write_text(modified)
        negative = export(d,'series',True)
        reject('ERC clean but '+name,join,cell,negative)
    sch.write_text(original)
    join(cell,export(d,'series',True))
    print('Restored copy matches native endpoints and values')

# Proposed hardware permission, NOT present in A1. Inputs represent qualified
# flags. A static high line or a live PMU bank alone does not qualify the port.
def permit(a_ok, b_ok, uart_ready, bridge_req):
    return all(v is True for v in (a_ok,b_ok,uart_ready,bridge_req))

cases = list(product((False,True,None), repeat=4))
assert [c for c in cases if permit(*c)] == [(True,)*4]
print('Proposed OE permission 1/81 combinations | no hardware gate in cell')
a = int(rails[pins['PMUIO2']]['图示默认mV'])/1000
b = 3.3  # what-if bridge, not specified
for state in states:
    bridge_on = patch[2][state]=='I/O'
    requested = patch[3][state]=='I/O'
    core_power = state!='核心失电'
    ready = state=='串口调试'
    oe = permit(core_power,bridge_on,ready,requested)
    output = isol(a if core_power else 0,b if bridge_on else 0,oe)
    assert output==('ENABLED' if state=='串口调试' else 'OUTPUT_HIZ')
    assert (patch[0][state]=='O/I')==oe
    print(state,'bridge',int(bridge_on),'req',int(requested),'OE intent',int(oe),'model',output)
    if state=='待机带请求':
        assert isol(a,b,requested)=='ENABLED' and not oe
        print('COUNTEREXAMPLE bypassing local gate enables translator in retained sleep')
for x,y in [(a,.5),(.5,b)]:
    assert isol(x,y,0)=='UNKNOWN'
    print('Rail transition',x,y,'command 0 | actual state UNKNOWN')
# SCES942A §7.10, table 8-1. Hand-read limits, not a complete path budget.
assert a==b==3.3
print('3.3 +/-0.3 V both sides, -40..125 C, 5 pF / 10 kohm, 1.5 Mbaud ONLY')
print('tpd max 11 ns each way = %.2f%% UI | OE enable A/B max 32/29 ns | disable 39/42 ns'%(11e-9*1.5e6*100))
print('OPEN: target revision/pulls, TVS/load, bridge, powered-off request input, hardware permission, early log and leakage tests')
