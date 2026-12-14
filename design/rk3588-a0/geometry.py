"""A0 KiCad 10 geometry only, units mm. Not a CAM or process approval."""
from pathlib import Path
from math import dist,isclose
from itertools import combinations
import re
pcb=Path('uart/uart.kicad_pcb').read_text()
def blocks(tag):
    return re.findall(r'^\t\('+tag+r'(?=\s).*?^\t\)$',pcb,re.M|re.S)
def pair(key,obj):
    m=re.search(r'\('+key+r' ([-\d.]+) ([-\d.]+)\)',obj)
    return tuple(map(float,m.groups()))
def val(key,obj):
    return float(re.search(r'\('+key+r' ([.\d]+)\)',obj)[1])
def require(ok,desc):
    if not ok:raise ValueError(desc)
u=next(b for b in blocks('footprint') if '"A0:DCU8"' in b)
coords=re.findall(r'\(pad "(\d)" smd rect\s+\(at ([-.\d]+) ([-.\d]+)\)\s+\(size ([.\d]+) ([.\d]+)\)',u)
want=[(i,-1.55 if i<=4 else 1.55,.5*(i-2.5 if i<=4 else 6.5-i),.85,.3) for i in range(1,9)]
require(sorted(tuple(map(float,p)) for p in coords)==want,'TI DCU footprint')
pads=[p for p in blocks('footprint') if '"A0:Probe"' in p]
require(len(pads)==9 and all('(size 1.1 1.1)' in p and '"F.Paste"' not in p for p in pads),'probe pads')
spacing=min(dist(pair('at',a),pair('at',b)) for a,b in combinations(pads,2))
print('TI DCU pads 8 x 0.85 x 0.30 | pitch 0.50 | row centres 3.10 | nominal adjacent gap 0.20')
print('Exposed probes 9 x 1.10 | min pitch %.2f | edge gap %.2f | fixture tolerance unknown'%(spacing,spacing-1.1))
vias=blocks('via')
def via_ok(d,h):return h>=.15 and d>=.25 and round(d-h,5)>=.10
require(len(vias)==6 and all('"/GND"' in v and via_ok(val('size',v),val('drill',v)) for v in vias),'vias')
require(not via_ok(.37,.3),'undersize annulus not caught')
tracks=blocks('segment')
w=min(val('width',t) for t in tracks)
require(w>=.1 and len(tracks)==19,'min track')
print('6 GND vias | min radial ring %.3f | min width %.2f | REJECT fictitious via 0.37/0.30'%
      (min((val('size',v)-val('drill',v))/2 for v in vias),w))
length={}
for t in tracks:
    k=re.search(r'\(net "/(\w+)"',t)[1]
    length[k]=length.get(k,0)+dist(pair('start',t),pair('end',t))
for n in ['CORE_TX','CORE_RX','BR_TX','BR_RX']:
    require(isclose(length[n],3.75),'unexpected path')
    print(n,'mm',length[n],'signal vias 0')
# Hypothesis only. 1.8 -> 3.3 V and reverse, TI SCES942A §§7.8 and 8. Not a UART eye.
def timing(direction,cl_pf,rl_kohm):
    if (cl_pf,rl_kohm)!=(5,10):return 'UNKNOWN'
    return {'A-B':(15,44,62),'B-A':(19,70,71)}[direction]
for direction in ('A-B','B-A'):
    tpd,t_en,t_dis=timing(direction,5,10)
    outside=timing(direction,20,10)
    require(outside=='UNKNOWN','loading extrapolation')
    ui=1e9/1500000
    print(direction,'5pF/10k | tpd_max_ns',tpd,'ten_max_ns',t_en,'tdis_max_ns',t_dis,
          'tpd/UI %.3f%% | 20pF: %s'%(100*tpd/ui,outside))
