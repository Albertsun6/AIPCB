"""KiCad 10 UART cell only. Compare A0 and A1 on copies. No fabrication outputs."""
import csv
import math
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

here = Path(__file__).resolve().parent
a0 = here.parent/'rk3588-a0'
cli = sys.argv[1] if len(sys.argv) > 1 else 'kicad-cli'


def require(condition, label):
    if not condition:
        raise ValueError(label)


def blocks(board, key):
    return re.findall(r'^\t\('+key+r'\s.*?^\t\)$', board, re.M | re.S)


def xy(obj, key='at'):
    return tuple(map(float, re.search(r'\('+key+r' ([-\d.]+) ([-\d.]+)[ )]', obj).groups()))


def net(obj):
    return re.search(r'\(net "/(\w+)"\)', obj)[1]


def geometry(folder):
    board = (folder/'uart/uart.kicad_pcb').read_text()
    parts = {re.search(r'\(property "Reference" "(\w+)"', f)[1]: f for f in blocks(board,'footprint')}
    require(len(parts) == len(blocks(board,'footprint')) == 13, 'missing or duplicate footprint')
    tracks = blocks(board, 'segment')
    require(all('(layer "F.Cu")' in t for t in tracks), 'not single side traces')
    edges = {(net(t),xy(t,'start'),xy(t,'end')) for t in tracks}
    vias = blocks(board, 'via')
    ground = {xy(v) for v in vias if net(v)=='GND' and '(layers "F.Cu" "B.Cu")' in v}
    require(len(ground) == len(vias) == 6, 'ground vias')
    zone, = blocks(board, 'zone')
    require(net(zone)=='GND' and zone.count('(filled_polygon')==1 and '(layer "B.Cu")' in zone, 'GND fill')
    pts = [tuple(map(float,p)) for p in re.findall(r'\(xy ([\d.]+) ([\d.]+)\)', zone.split('(filled_polygon')[1])]
    # A convex fill implies the straight projections remain inside its outline.
    require(len(pts)>=3 and all((bx-ax)*(y-ay) >= (by-ay)*(x-ax)-1e-8
             for (ax,ay),(bx,by) in zip(pts,pts[1:]+pts[:1]) for x,y in pts+list(ground)), 'fill shape')
    def pad(ref,n,signal):
        f = parts[ref]
        x,y = xy(f)
        angle = float(re.search(r'\(at [\d.]+ [\d.]+(?: ([-\d.]+))?\)', f)[1] or 0)
        require(angle in (0,180), 'orientation')
        p = f.split('(pad "'+str(n)+'" ')[1].split('\n\t\t)')[0]
        require(net(p) == signal, ref+' pin '+str(n))
        dx,dy = xy(p)
        sign = -1 if angle else 1
        return round(x+sign*dx,6),round(y+sign*dy,6)
    def ground_via(ref):
        p = pad(ref,2,'GND')
        q, = [b for sig,a,b in edges if sig=='GND' and a==p and b in ground]
        require(math.isclose(math.dist(p,q),1.1),'GND stub')
        return q
    require(pad('U1',1,'BR_TX')==(118.45,94.25) and '(center -1.02 -1.32)' in parts['U1'], 'U1 pin 1')
    via_u = ground_via('U1')
    distances = []
    for pin,ref,rail in [(3,'C1','VIO_CORE'),(7,'C2','VIO_BR')]:
        start = pad('U1',pin,rail)
        end = pad(ref,1,rail)
        mid, = [b for sig,a,b in edges if sig==rail and a==start and (sig,b,end) in edges]
        length = math.dist(start,mid)+math.dist(mid,end)
        require(math.isclose(length,.65+math.sqrt(2)),'supply segment')
        q = ground_via(ref)
        distances.append(math.dist(via_u,q))
        print(f'{folder.name} {ref}: supply {length:.4f} mm, each GND stub 1.10, via {q} to {via_u} projected {distances[-1]:.4f} mm')
    return distances, parts


old,_ = geometry(a0)
new,parts = geometry(here)
require(all(x<y for x,y in zip(new,old)), 'no improvement in GND via separation')

# Frozen assembly intent, KiCad native origin with Y inverted in POS output.
intent = {'U1':('TXU0202DCUR','DCU8',120,-95,0,'top'),
          'R1':('10k','R0603',124.025,-96.25,0,'top'),
          'C1':('100n','C0603',116.025,-96.25,0,'top'),
          'C2':('100n','C0603',123.975,-93.75,180,'top')}
probes = {'J1':('BR_TX',118.45,90.5),'J2':('GND',114.6,90.5),
          'J3':('VIO_CORE',116.8,99.5),'J4':('CORE_RX',118.45,99.5),
          'J5':('CORE_TX',121.55,99.5),'J6':('DBG_EN',123.2,99.5),
          'J7':('VIO_BR',123.2,90.5),'J8':('BR_RX',121.55,90.5),
          'J9':('GND',125.4,99.5)}
actual = {}
for ref in probes:
    f = parts[ref]
    require(all(token in f for token in ['(attr smd exclude_from_pos_files exclude_from_bom)',
            '(pad "1" smd circle\n\t\t\t(at 0 0)', '(size 1.1 1.1)', '(layers "F.Cu" "F.Mask")'])
            and 'F.Paste' not in f and f.count('(pad "')==1,ref)
    actual[ref] = (net(f), *xy(f))
require(actual == probes, 'fixture landing')
require({r:(n,240-x,y) for r,(n,x,y) in actual.items()} != probes, 'mirror missed')
print('9 bare copper probes, no paste, REJECT mirrored fixture relative to x=120 mm')
for error in (.20,.30):
    margin = .55-.30-error
    print(f'HYPOTHESIS 0.60 mm tip, {error:.2f} radial error, nominal margin {margin:+.2f} mm')
    require((margin>=0)==(error==.20), 'tip boundary')


def exports(folder, stage):
    cell = stage / folder.name
    shutil.copytree(folder/'uart',cell)
    for args in [('sch','export','bom','--fields','Reference,Value,Footprint','--group-by','','-o','bom.csv','uart.kicad_sch'),
                 ('pcb','export','pos','--format','csv','--units','mm','--side','both','-o','pos.csv','uart.kicad_pcb')]:
        subprocess.run([cli,*args],cwd=cell,capture_output=True,check=True)
    with (cell/'bom.csv').open() as stream:
        bom = [(r['Reference'],r['Value'],r['Footprint']) for r in csv.DictReader(stream)]
    with (cell/'pos.csv').open() as stream:
        pos = [(r['Ref'],r['Val'],r['Package'],float(r['PosX']),float(r['PosY']),float(r['Rot']),r['Side'])
               for r in csv.DictReader(stream)]
    return bom,pos


def correct(bom,pos):
    return (sorted(bom) == sorted((r,i[0],'A0:'+i[1]) for r,i in intent.items()) and
            sorted(pos) == sorted((r,*i) for r,i in intent.items()))


with tempfile.TemporaryDirectory() as temp:
    stage = Path(temp)
    old_bom,old_pos = exports(a0,stage)
    for rows in (old_bom,old_pos):
        require(sorted(r[0] for r in rows)==sorted([*intent,*probes]), 'A0 failure not reproduced')
    require(not correct(old_bom,old_pos), 'accepted A0')
    print('REJECT A0 BOM and POS both include J1..J9: 13 entries each')
    bom,pos = exports(here,stage)
    require(correct(bom,pos),'A1 assembly mismatch')
    print('A1 BOM and POS: 4 populated parts each. U1 pin 1 upper left. REJECT these independent mutations:')
    for name,mat,placement in [
        ('C1/C2 XY swapped',bom,[(*r[:3],*intent[{'C1':'C2','C2':'C1'}[r[0]]][2:4],*r[5:])
                                if r[0] in ('C1','C2') else r for r in pos]),
        ('U1 rotated 180',bom,[(*r[:5],180,r[6]) if r[0]=='U1' else r for r in pos]),
        ('duplicate part',bom,pos+[pos[0]]),
        ('wrong resistor',[(r[0],'1k',r[2]) if r[0]=='R1' else r for r in bom],pos),
        ('bare probe in BOM only',old_bom,pos),('bare probe in POS only',bom,old_pos)]:
        require(not correct(mat,placement),name)
        print(' REJECT',name)
    # Only the A1 revision needs a fresh native connectivity and parity check.
    original = (a0/'check_cell.py').read_text()
    (stage/'check_cell.py').write_text(original.replace('A0 UART ONLY','A1 UART ONLY').replace(
        'BOM and signal roles match','four values and signal roles match'))
    (stage/'uart').symlink_to(here/'uart')
    sys.stdout.flush()
    subprocess.run([sys.executable,'-B',str(stage/'check_cell.py'),cli],cwd=stage,check=True)
