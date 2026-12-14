"""Independent R2 readback. Run here with a pinned Espressif .kicad_mod as argument."""
import sys, math, csv, json, hashlib, warnings, xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path
from sexpdata import loads
from gerbonara import GerberFile, ExcellonFile
from gerbonara.utils import MM
from shapely import Point, LineString, Polygon, box, unary_union
if not __debug__: raise SystemExit("assertions required")
def items(obj,kind):return [a for a in obj if type(a)==list and str(a[0])==kind]
def one(obj,kind):return items(obj,kind)[0][1:]
def val(obj,kind):return one(obj,kind)[0]
def read(filename):
    with open(filename) as f:return list(csv.DictReader(f))
def reject(label,test,*args):
    try:test(*args)
    except AssertionError:print('REJECT',label)
    else:raise AssertionError('escaped '+label)
def rn(x):return round(x,5)
def at(x,y):return rn(x-100),rn(101-y)
def anchor(obj):
    x,y,*a=one(obj,'at')
    return *at(x,y),a[0] if a else 0
def pads(obj):
    for p in items(obj,'pad'):
        x,y,*a=one(p,'at')
        w,h=one(p,'size')
        if a and a[0]%180:w,h=h,w
        yield p,x,y,w,h
def refshape(obj):
    shapes=[]
    for p,x,y,w,h in pads(obj):
        if str(p[3])=='custom':
            points=items(one(one(one(p,'primitives'),'gr_poly'),'pts'),'xy')
            assert sorted((t[1],t[2]) for t in points)==sorted([(.725,.725),(-.725,.725),(-.725,-.125),(-.125,-.725),(.725,-.725)])
            w=h=1.45
        if str(p[3])=='roundrect':
            assert str(val(p,'chamfer'))=='top_left' and abs(w*val(p,'chamfer_ratio')-.6)<1e-5
        shapes.append((p[1],x,y,w,h))
    return sorted(shapes)
pcb=loads(Path('cad/c3.kicad_pcb').read_text())
fps={one(fp,'property')[1]:fp for fp in items(pcb,'footprint')}
assert len(fps)==len(items(pcb,'footprint'))==53
ext=Path(sys.argv[1]).read_bytes()
assert hashlib.sha256(ext).hexdigest()=='f1899b54ab6c007d50e76334f3fb8f340a827bc1d26f1ba24003333c214a7626'
assert refshape(fps['M1'])==refshape(loads(ext.decode()))
def antenna(x,y,rot):
    assert rot==0 and 0<x-6.6<x+6.6<76 and y+2.9>=41 and y+2.6<=40.75
antenna(*anchor(fps['M1']))
reject('M1 shifted inward 0.10mm',antenna,41.8,38.05,0)
print('PASS 61 lands vs Espressif, EP chamfer, antenna nominal overlap 0mm, nominal free gap %.3f mm'%(anchor(fps['M1'])[1]+2.9-41))
# Independent pin matrix. "-" is exactly one intentional no-connect.
rows={
 'M1':'GND GND V33 - IO2 LED - EN - - GND IO0 IO1 GND - IO10 - IO4 IO5 IO6 IO7 IO8 IO9 - - - - - - U_RX U_TX - - - -'+' GND'*18,
 'U1':'UV OV - - VIN5 HOLD SLEW GND ILIM -',
 'U2':'HOLD GND HOLD - V33 GND','U3':'- TX_F GND TX_BUF V33',
 'U4':'VIN5 HOLD CT5 EN GND -','U5':'V33 HOLD CT3 EN GND -',
 'U6':'- TX_BUF GND BR_RX V33','U7':'V33 GND BR_TX U_RX V33 BR_VIO',
 'SW1':'GND GND RST_N RST_N','SW2':'GND GND IO9 IO9','D1':'GND AN',
 'J1':'VIN5 GND','J2':'BR_VIO BR_RX BR_TX GND','J3':'IO0 IO1 IO10 IO4 IO5 IO6 IO7 GND',
 'R1':'V33 IO2','R2':'AN LED','R3':'EN V33','R4':'EN RST_N','R5':'U_TX TX_F',
 'R6':'V33 TX_F','R7':'IO8 V33','R8':'IO9 V33','R9':'V33 GND','R10':'VIN5 GND',
 'R11':'VIN5 UV','R12':'UV GND','R13':'VIN5 OV','R14':'OV GND',
 'R15':'BR_VIO GND','R16':'BR_TX GND','R17':'BR_VIO BR_RX','R18':'VIN5 GND','R19':'ILIM GND'}
for i,s in enumerate('V33 V33 VIN5 HOLD V33 V33 V33 V33 SLEW HOLD HOLD HOLD CT5 CT5 CT3 CT3 V33 V33 V33 V33'.split(),1):rows['C'+str(i)]=s+' GND'
oracle={(ref,str(i)):net for ref,row in rows.items() for i,net in enumerate(row.split(),1)}
def canonical(net):return '-' if net.startswith('unconnected-') else net.removeprefix('/')
xml=ET.parse('cad/c3.xml')
nodes={(nd.get('ref'),nd.get('pin')):net.get('name') for net in xml.findall('./nets/net') for nd in net}
def matrix(data):
    assert {k:canonical(n) for k,n in data.items()}==oracle
    assert all(list(data.values()).count(n)==1 for n in data.values() if canonical(n)=='-')
matrix(nodes)
reject('shared semantic swap RX/TX',matrix,{**nodes,('M1','31'):'/U_RX',('M1','30'):'/U_TX'})
print('PASS pin intent',len(oracle),'logical pins',len(set(nodes.values())),'nets including NC')
bom=read('bom.csv')
values={e.get('ref'):(e.findtext('value'),e.findtext('footprint').split(':')[1]) for e in xml.findall('./components/comp')}
parts={'M1':'ESP32-C3-MINI-1-N4X','U1':'TPS259470ARPWR',
       'U2':'TLV75733PDYDR','U3':'SN74LVC1G17DBVR','U4':'TPS3703A5500DSER',
       'U5':'TPS3703A5330DSER','U6':'SN74LVC1G07DBVR','U7':'SN74LVC1G97DBVR','D1':'LTST-C190KRKT','SW1':'B3F-1002-G','SW2':'B3F-1002-G'}
for i,k in enumerate([2,4,8],1):parts['J'+str(i)]=f'TSW-10{k}-07-G-S'
for i,k in enumerate(['10K','1K','10K','100R','499R','47K','10K','10K','560R','270R','26K1','10K','39K','10K','33K','33K','2K2','270R','1K65'],1):parts['R'+str(i)]=('RC1206' if i in (10,18) else 'RC0603')+'FR-07'+k+'L'
for i,k in enumerate([0,1,1,2,1,0,0,0,3,0,0,1,0,0,0,0,1,1,1,1],1):parts['C'+str(i)]=['GRM188R71H104KA93D','GRM21BR61C106KE15L','6SEPC470M','GRM1885C1H472JA01D'][k]
def material(b):
    assert len(b)==len(fps) and {x['Ref']:x['Part'] for x in b}==parts
    for x in b:
        r=x['Ref']
        assert x['Qty']=='1' and (x['Value'],x['Package'])==values[r]
        assert x['Assembly']==('SMD' if str(val(fps[r],'attr'))=='smd' else 'THT')
material(bom)
reject('wrong UART variant',material,[dict(x,Part='SN74LVC1G07DBVR') if x['Ref']=='U3' else x for x in bom])
def placements(data,smt):
    assert Counter(row['Ref'] for row in data)==Counter(x['Ref'] for x in bom if not smt or x['Assembly']=='SMD')
    for row in data:
        r=row['Ref']
        assert row['Side']=='top' and (row['Val'],row['Package'])==values[r]
        assert tuple(float(row[f]) for f in ['PosX','PosY','Rot'])==anchor(fps[r])
        assert val(fps[r],'layer')=='F.Cu'
for smt,name in [(False,'all'),(True,'smt')]:
    data=read('assembly/'+name+'.csv')
    placements(data,smt)
reject('U2 rotation +180',placements,[dict(x,Rot='180') if x['Ref']=='U2' else x for x in data],True)
print('PASS BOM and coordinates 53 / SMT',len(data))
holes=[];front=[];back=[];paste=[];padnets={};terminals=[]
for r,fp in fps.items():
    X,Y,ang=anchor(fp)
    s,c=math.sin(math.radians(ang)),math.cos(math.radians(ang))
    for p,u,v,w,h in pads(fp):
        x,y=rn(X+c*u+s*v),rn(Y+s*u-c*v)
        if r=='U2' and p[1]=='6':
            assert str(p[3])=='custom' and w==h==.2
            w,h=.934,1.7
        q=(x,y,w,h)
        front.append(q)
        n=val(p,'net')
        assert n==nodes[r,p[1]]
        padnets[r,p[1]]=n
        terminals.append((x,y,n))
        if items(p,'drill'):
            holes.append((x,y,val(p,'drill')))
            back.append(q)
        else:paste.append(q)
matrix(padnets)
def padxy(ref,n):
    fp=fps[ref]; X,Y,a=anchor(fp)
    p=next(t for t in items(fp,'pad') if t[1]==str(n))
    x,y=one(p,'at')[:2]
    return rn(X+math.cos(math.radians(a))*x+math.sin(math.radians(a))*y),rn(Y+math.sin(math.radians(a))*x-math.cos(math.radians(a))*y)
# TI DYD0005A: thermal pad is offset 0.207 mm, two 0.286 x 0.575 cuts.
assert padxy('U2',6)==(24.707,21.7), 'DYD pad centre'
assert padxy('U1',5)==(8.75,26) and padxy('U1',6)==(9.25,26)
assert padxy('U2',1)==(23.2175,22.65) and padxy('U2',5)==(25.7825,22.65)
assert padxy('U3',1)==(52.7,37.6) and padxy('U6',4)==(62.3,34.75)
assert padxy('U4',1)==(8.45,12.5) and padxy('U5',4)==(18.6,11.5)
assert padxy('U7',1)==(59.3,28.05) and padxy('U7',6)==(56.7,28.05)
assert padxy('C4',1)==(15,20.55) and padxy('C4',2)==(15,17.05)
assert Counter(p[1] for p in items(fps['U1'],'pad'))==Counter(map(str,[*range(1,11),1,4,7,10]))
reject('C4 reversed',matrix,{**nodes,('C4','1'):'/GND',('C4','2'):'/HOLD'})
reject('sense tied to HOLD',matrix,{**nodes,('U4','1'):'/HOLD'})
reject('bridge bias reversed',matrix,{**nodes,('U7','1'):'/BR_VIO',('U7','6'):'/V33'})
assert padxy('D1',1)[0]<padxy('D1',2)[0] and padxy('M1',1)==(35.9,39.45)
for sw in ['SW1','SW2']:
    x,y,a=anchor(fps[sw])
    assert [padxy(sw,k) for k in range(1,5)]==[(rn(x+dx),rn(y+dy)) for dx,dy in [(3.25,-2.25),(-3.25,-2.25),(3.25,2.25),(-3.25,2.25)]]
vias=[]
for obj in items(pcb,'via'):
    x,y=at(*one(obj,'at'))
    holes.append((x,y,val(obj,'drill')))
    vias.append((x,y,val(obj,'size'),val(obj,'size')))
    terminals.append((x,y,val(obj,'net')))
print('PASS orientation, SMT aperture count',len(paste),'component holes',len(back),'vias',len(vias))
folder=Path('fab')
job=json.loads((folder/'c3-job.gbrjob').read_text())
layers=['F_Cu','In1_Cu','In2_Cu','B_Cu','F_Paste','F_Silkscreen','F_Mask','B_Mask','Edge_Cuts']
def files(paths):assert set(paths)=={'c3-'+l+'.gbr' for l in layers}
files(p.name for p in folder.glob('*.gbr'))
files(e['Path'] for e in job['FilesAttributes'])
reject('missing L2',files,[p.name for p in folder.glob('*.gbr') if 'In1' not in p.name])
assert job['GeneralSpecs']['LayerNumber']==4 and job['GeneralSpecs']['BoardThickness']==1.6
ger={l:GerberFile.open(folder/('c3-'+l+'.gbr')) for l in layers}
for l,kind in zip(layers,['Copper,L1,Top','Copper,L2,Inr','Copper,L3,Inr','Copper,L4,Bot','Paste,Top','Legend,Top','Soldermask,Top','Soldermask,Bot','Profile,NP']):
    assert ','.join(ger[l].file_attrs['.FileFunction'])==kind and ger[l].objects
def ends(p1,p2):return tuple(sorted([tuple(map(rn,p1)),tuple(map(rn,p2))]))
def ends_g(o):return ends((o.x1,o.y1),(o.x2,o.y2))
corners=[(0,0),(76,0),(76,41),(0,41)]
assert Counter(ends_g(o) for o in ger['Edge_Cuts'].objects)==Counter(ends(p,corners[i-1]) for i,p in enumerate(corners))
def flash(o):
    (x,y),(u,v)=o.bounding_box(MM)
    return rn(o.x),rn(o.y),rn(u-x),rn(v-y)
def named(o,t):return type(o).__name__==t
for layer,expected in [('F_Mask',front),('B_Mask',back),('F_Paste',paste),('F_Cu',front+vias),('In1_Cu',back+vias),('In2_Cu',back+vias),('B_Cu',back+vias)]:
    actual=Counter(flash(o) for o in ger[layer].objects if named(o,'Flash'))
    assert actual==Counter(expected),(layer,actual-Counter(expected),Counter(expected)-actual)
def thermal(points):
    expected={(24.24,20.85),(24.24,22.55),(24.888,20.85),(24.888,22.55),(25.174,21.425),(25.174,21.975)}
    assert {(rn(x),rn(y)) for x,y in points}==expected
    assert abs(Polygon(points).area-(.934*1.7-.286*.575))<1e-7
for layer in ('F_Cu','F_Mask','F_Paste'):
    ep,=[o for o in ger[layer].objects if named(o,'Flash') and flash(o)[:2]==(24.707,21.7)]
    poly,=ep.to_primitives(unit=MM)
    thermal(poly.outline)
reject('wrong thermal chamfer, same envelope',thermal,[(x,21.711 if rn(y)==21.975 else y) for x,y in poly.outline])
print('PASS U2 thermal land, mask, paste, offset and both chamfers')
for layer,side in [('F_Cu','F.Cu'),('B_Cu','B.Cu')]:
    actual=Counter((ends_g(o),rn(o.aperture.diameter),o.attrs['.N'][0]) for o in ger[layer].objects if named(o,'Line'))
    expected=Counter((ends(at(*one(tr,'start')),at(*one(tr,'end'))),val(tr,'width'),val(tr,'net')) for tr in items(pcb,'segment') if val(tr,'layer')==side)
    assert actual==expected
for obj in ger['F_Cu'].objects:
    if named(obj,'Flash') and '.P' in obj.attrs:assert nodes[obj.attrs['.P'][:2]]==obj.attrs['.N'][0]
with warnings.catch_warnings(record=True) as messages:
    warnings.simplefilter('always')
    drill=ExcellonFile.open(folder/'c3.drl')
    for m in messages:
        assert 'G90 header statement found after end of header' in str(m.message)
        print('NOTE Excellon G90 after %; second check reads absolute coordinates.')
measured=[(rn(o.x),rn(o.y),o.aperture.diameter) for o in drill.objects]
def holecheck(h):
    # Excellon decimal coordinates have three places, CAD up to six.
    remaining=list(holes);maxerr=0
    for x,y,d in h:
        found=[a for a in remaining if a[2]==d and max(abs(a[0]-x),abs(a[1]-y))<=.00050000001]
        assert len(found)==1
        u,v,_=found[0];remaining.remove(found[0])
        maxerr=max(maxerr,abs(u-x),abs(v-y))
    assert not remaining
    return maxerr
holecheck(measured)
tools={};raw=[]
for line in (folder/'c3.drl').read_text().splitlines():
    if line.startswith('T') and 'C' in line:
        key,dia=line.split('C');tools[key]=float(dia)
    elif line.startswith('T'):diameter=tools[line]
    elif line.startswith('X'):
        x,y=line[1:].split('Y');raw.append((float(x),float(y),diameter))
assert Counter(raw)==Counter(measured)
print('Drill max per axis error %.4f mm'%holecheck(raw))
reject('first hole shifted 1um',holecheck,[(raw[0][0]+.001,*raw[0][1:])]+raw[1:])
reject('hole shifted 0.2mm',holecheck,[(raw[0][0]+.2,*raw[0][1:])]+raw[1:])
print('PASS 9 layers; outline centerline 76 x 41 mm; drill',len(raw),'track segments',len(items(pcb,'segment')))
# Independent connectivity from positive Gerber polygons, without using X2 net names.
def shape(o):
    assert o.polarity_dark and o.unit==MM
    if named(o,'Region'):return Polygon(o.outline).buffer(0)
    if named(o,'Line'):return LineString([(o.x1,o.y1),(o.x2,o.y2)]).buffer(o.aperture.diameter/2)
    assert named(o,'Flash')
    if named(o.aperture,'CircleAperture'):return Point(o.x,o.y).buffer(o.aperture.diameter/2)
    if named(o.aperture,'RectangleAperture'):
        a,b=o.bounding_box(MM);return box(*a,*b)
    assert named(o.aperture,'ApertureMacroInstance')
    return Polygon(next(iter(o.to_primitives(unit=MM))).outline)
def physical(skip=None):
    parts=[];sets=[]
    for l in layers[:4]:
        cu=unary_union([shape(o) for o in ger[l].objects if o is not skip])
        assert box(.25,.25,75.75,40.75).covers(cu)
        cells=list(cu.geoms) if cu.geom_type=='MultiPolygon' else [cu]
        sets.append(list(range(len(parts),len(parts)+len(cells))))
        parts.extend(cells)
    parent=list(range(len(parts)))
    def root(i):
        while i!=parent[i]:i=parent[i]
        return i
    def locate(k,x,y):
        ids=[i for i in sets[k] if parts[i].covers(Point(x,y))]
        assert len(ids)==1
        return ids[0]
    for x,y,d in measured:
        top=locate(0,x,y)
        for k in [1,2,3]:parent[root(locate(k,x,y))]=root(top)
    nets=defaultdict(set);islands=defaultdict(set)
    for x,y,n in terminals:
        a=root(locate(0,x,y))
        nets[n].add(a);islands[a].add(n)
    assert all(len(s)==1 for s in nets.values()) and all(len(s)==1 for s in islands.values())
    assert len(islands)==len(set(nodes.values()))
physical()
reject('open LED trace in rendered copper',physical,next(o for o in ger['F_Cu'].objects if named(o,'Line') and o.attrs['.N']==('/AN',)))
print('PASS 4-layer nominal polygon connectivity, independent from X2 labels; no fabrication tolerance model.')
