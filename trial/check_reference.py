"""Endpoint connectivity audit for this one board, not a KiCad DRC."""
from pathlib import Path
from collections import defaultdict
import math, re, subprocess, csv
root = Path(__file__).resolve().parent / 'reference'
assert subprocess.check_output(['git','rev-parse','HEAD'], cwd=root).decode().strip()=='2dcdb8e72065eb6cd8a07c45829a6733ef5a8b55'
pcb = next(root.rglob('*.kicad_pcb')).read_text()
pads = defaultdict(dict)
def xy(block,tag):
    return list(map(float, re.search(r'\('+tag+r' ([^)]+)\)',block)[1].split()))
def net(block):
    return int(re.search(r'\(net (\d+)',block)[1])
for fp in re.findall(r'\n\t\(footprint .*?\n\t\)',pcb,re.S):
    ref=re.search(r'\(property "Reference" "(.*?)"',fp)[1]
    if ref=='REF**': continue
    x,y,*rot=xy(fp,'at')
    a=-math.radians(rot[0] if rot else 0)
    for pad in re.findall(r'\n\t\t\(pad .*?\n\t\t\)',fp,re.S):
        u,v=xy(pad,'at')[:2]
        pt=(round(x+u*math.cos(a)-v*math.sin(a),6),round(y+u*math.sin(a)+v*math.cos(a),6))
        pads[net(pad)][pt]=ref+'.'+re.search(r'\(pad "(.*?)"',pad)[1]
assert [sorted(pads[n].values()) for n in range(1,5)]==[
    ['BT1.2','D1.1'],['BT1.1','SW1.2','SW1.2'],['D1.2','R1.1'],['R1.2','SW1.1','SW1.1']]
lines=[s for s in re.findall(r'\n\t\((?:segment|gr_line)\n.*?\n\t\)',pcb,re.S) if '(layer "F.Cu")' in s]
assert len(lines)==13 and sum('(segment' in s for s in lines)==12
def missing(copper):
    gaps={}
    for n,points in sorted(pads.items()):
        reached={next(iter(points))}
        for _ in range(len(copper)):
            for line in copper:
                if net(line)!=n: continue
                ends={tuple(xy(line,'start')),tuple(xy(line,'end'))}
                if ends & reached: reached.update(ends)
        if points.keys()-reached: gaps[n]=[points[p] for p in sorted(points.keys()-reached)]
    return gaps
for n,points in sorted(pads.items()): print(n,sorted(points.values()))
assert not missing(lines)
print('CONFIRMED: 4/4 reference nets connected by center-to-center F.Cu endpoints (10 physical pads). DRC not run.')
assert missing([s for s in lines if '(segment' in s])=={1:['D1.1']}
print('REFUTED: 12 segments alone suffice. Dropping net-assigned F.Cu gr_line disconnects D1.1.')
assert all(missing(lines[:i]+lines[i+1:]) for i in range(len(lines)))
print('CONFIRMED: all 13 single-edge deletion controls detected.')
assert len(missing([]))==4
print('CONFIRMED: stripped control detects all four open nets.')
with (root/'LED Key/KiCad Export BOM.csv').open() as f:
    bom={r['Reference']:r for r in csv.DictReader(f)}
assert bom['D1']['MPN']=='WP56BID' and bom['R1']['Value']=='100'
spec=subprocess.check_output(['pdftotext','-layout',str(root/'Datasheets/Kingbright LED.pdf'),'-']).decode()
minimum=float(re.search(r'Operation voltage from ([\d.]+)V',spec)[1])
assert 'WP56BID' in spec and 'built-in blinking IC' in spec and minimum>3.0
print(f'REFUTED: original D1 is qualified for steady operation on a nominal 3.0V CR2032. Blinking IC, minimum {minimum}V.')
from zipfile import ZipFile
with ZipFile(next(root.rglob('*gbr.zip'))) as z:
    gbr=z.read(next(k for k in z.namelist() if k.endswith('F_Cu.gbr'))).decode()
    drill=z.read(next(k for k in z.namelist() if k.endswith('-PTH.drl'))).decode()
assert '%FSLAX46Y46*%' in gbr and '%MOMM*%' in gbr
gc={(int(x)/1e6,-int(y)/1e6) for x,y in re.findall(r'X(-?\d+)Y(-?\d+)D03',gbr)}
holes={(float(x),-float(y)) for x,y in re.findall(r'X(-?[\d.]+)Y(-?[\d.]+)',drill)}
with ZipFile(next(root.rglob('*odb.zip'))) as z:
    features=z.read('steps/pcb/layers/f.cu/features').decode()
odb={(float(x),-float(y)) for x,y in re.findall(r'^P (\S+) (\S+) ',features,re.M)}
allpads={p:v for group in pads.values() for p,v in group.items()}
assert len(gc)==len(odb)==10 and len(holes)==8 and holes<=gc
assert odb==set(allpads)
assert sorted(allpads[p] for p in odb-gc)==['R1.1','R1.2']
print('CONFIRMED: ODB++ F.Cu centers match PCB 10/10. All 8 plated drills align with Gerber flashes.')
for p in sorted(odb-gc):
    q=min(gc-odb,key=lambda v:math.dist(p,v))
    print('REFUTED: Gerber matches PCB',allpads[p],p,'vs',q,round(math.dist(p,q),3),'mm delta')
