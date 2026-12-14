"""Read-only, pinned research snapshots. Emit local comparison, never an EDA library."""
import csv
import math
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from struct import unpack_from
from zipfile import ZipFile

from audit_rk3588_copper import CompDoc, SCALE, records, snapshot
from check_rk3588_byte import hashes, expected
from check_rk3588_startup import pins

rows = 'A B C D E F G H J K L M N P R T U V W Y AA AB AC AD AE AF AG AH AJ AK AL AM AN AP'.split()
grid = {r+str(c+1): ((c-16.5)*.65,(i-16.5)*.65) for i,r in enumerate(rows) for c in range(34)}
mask_hash = '566af60b6538d9f4fcbdef7a77184aa09b62b7993434c4861a50ba0af716f114'


def require(ok, why):
    if not ok:
        raise ValueError(why)


def unique(pairs):
    out = {}
    for key,val in pairs:
        require(key not in out, 'duplicate '+key)
        out[key] = val
    return out


def mask(keys):
    return ''.join('1' if k in keys else '0' for k in grid)


def valid(keys):
    return len(keys)==1088 and set(keys)<=grid.keys() and sha256(mask(keys).encode()).hexdigest()==mask_hash


def radxa(data):
    # Extract without consulting either symbol dictionary. Dimensions in PDF points.
    xml = subprocess.check_output(['pdftotext','-bbox','-f','10','-l','19','-','-'],input=data)
    for pg,page in enumerate(ET.fromstring(xml).iterfind('.//{*}page'),10):
        words = [(float(w.get('xMin')),float(w.get('xMax')),float(w.get('yMin')),w.text)
                 for w in page.iterfind('.//{*}word')]
        for x,z,y,k in words:
            if k not in grid or y>555 or (pg==15 and x<245) or (pg==12 and y>450):
                continue  # title blocks, translator and inductor
            layouts = [(4.3,2.4),(5.9,3.1),(8.5,4.6),(6.2,2.7)]
            label, = [s for a,c,yy,s in words if any(abs(max(a-z,x-c)-u)<.21 and
                       abs(yy-y-v)<.11 for u,v in layouts)]
            yield k,(label,pg)


def sp_symbols(archive):
    units = {}
    for path in archive.namelist():
        if not path.endswith('.SchDoc'):
            continue
        data = CompDoc(archive.read(path)).get_named_stream('FileHeader')
        if b'LibReference=SOC_RK3588' not in data:
            continue
        owners,refs = {},{}
        pos,index = 0,-1
        while pos<len(data):
            size = unpack_from('<I',data,pos)[0]
            end = pos+4+(size & 0xffffff)
            require(end<=len(data),'truncated SchDoc')
            payload = data[pos+4:end] if not size>>24 else b''
            pos = end
            f = dict(v.split('=',1) for v in payload.decode('gb18030','replace').rstrip('\0').split('|') if '=' in v)
            owner = int(f.get('OwnerIndex','0'))
            if f.get('RECORD')=='1' and f.get('LibReference')=='SOC_RK3588':
                u = f['CurrentPartId']
                require(u not in units,'repeated U8 unit')
                owners[index] = u
                units[u] = []
            if owner in owners:
                if f.get('RECORD')=='2':
                    units[owners[owner]].append((f['Designator'],(f['Name'],f['OwnerPartId'])))
                if f.get('RECORD')=='34' and f.get('Name')=='Designator':
                    refs[owner] = f['Text']
            index += 1
        require(all(refs.get(i)=='U8' for i in owners),'unexpected U8 reference')
    require(set(units)==set(map(str,range(1,27))),'U8 units')
    copies = {u:unique(pairs) for u,pairs in units.items()}
    require(all(m==copies['1'] for m in copies.values()),'inconsistent symbol copies')
    return unique((k,name) for u,m in copies.items() for k,(name,unit) in m.items() if u==unit)


def superpixel(archive):
    doc = CompDoc(archive.read('RK3588/RK3588核心板/0.PCB1.PcbDoc'))
    i,p = next((i,p) for i,p in enumerate(records(doc,'Components')) if p['SOURCEDESIGNATOR']=='U8')
    require(p['LAYER']=='TOP' and p['SOURCELIBREFERENCE']=='SOC_RK3588' and
            float(p['ROTATION'])==225 and 'BGA1088' in p['PATTERN'],'U8 identity or transform')
    ox,oy = [float(p[k][:-3])*.0254 for k in 'XY']
    nets = [n['NAME'] for n in records(doc,'Nets')]
    pads = {}
    for entry in records(doc,'Pads',2):
        raw = entry[4]
        if unpack_from('<H',raw,7)[0]!=i:
            continue
        k = entry[0][1:].decode()
        code = unpack_from('<H',raw,3)[0]
        x,y,w,h = [v*SCALE for v in unpack_from('<iiii',raw,13)]
        require(k not in pads and raw[0]==1 and w==h and abs(w-.30)<.0001,'U8 pad '+k)
        # Invert 225 degrees in native +Y up, then change to +Y down.
        pos = ((ox-x+oy-y)/math.sqrt(2),(ox-x+y-oy)/math.sqrt(2))
        pads[k] = (pos,nets[code] if code!=65535 else '',(x,y))
    return pads,next(records(doc,'Board'))


def barebones(archive):
    root = 'hardware/motherboard/'
    schem = archive.read(root+'barebones_chip.kicad_sch').decode()
    sym, = re.findall(r'^\t\t\(symbol "RK3588:RK3588".*?^\t\t\)$',schem,re.M|re.S)
    pin_blocks = re.findall(r'^\t\t\t\t\(pin \w+ \w+\n.*?^\t\t\t\t\)$',sym,re.M|re.S)
    def field(block,key):
        return re.search(r'\('+key+r' "([^"]+)"',block)[1]
    symbol = unique((field(b,'number'),(field(b,'name'),b.split()[1])) for b in pin_blocks)
    pcb = archive.read(root+'barebones.kicad_pcb').decode()
    foot, = [f for f in re.findall(r'^\t\(footprint .*?^\t\)$',pcb,re.M|re.S)
             if '(property "Reference" "U1"' in f]
    require('(property "Value" "RK3588"' in foot and '(at 264.525 315.375)' in foot and
            '(layer "F.Cu")' in foot and 'BGA1088' in foot,'U1 identity or transform')
    pads = {}
    for pad in re.findall(r'^\t\t\(pad .*?^\t\t\)$',foot,re.M|re.S):
        k = field(pad,'pad')
        name,kind = symbol[k]
        require(k not in pads and field(pad,'pinfunction')==name+'_'+k and
                field(pad,'pintype').split('+')[0]==kind,'U1 pin mismatch '+k)
        require('(size 0.34 0.34)' in pad and '(layers "F.Cu" "F.Mask" "F.Paste")' in pad,'U1 land')
        pos = tuple(map(float,re.search(r'\(at ([-.\d]+) ([-.\d]+)\)',pad).groups()))
        pads[k] = (pos,field(pad,'net'),field(pad,'pintype'))
    require(pads.keys()==symbol.keys(),'U1 symbol vs PCB')
    return pads,{k:v[0] for k,v in symbol.items()}


def cam_check(archive,board,pads):
    data = ZipFile(BytesIO(archive.read(next(n for n in archive.namelist() if n.endswith('gerber.zip')))))
    offset = [float(board['ORIGIN'+k][:-3])*10 for k in 'XY']
    target = {k:tuple(round(v/.00254-o) for v,o in zip(p[2],offset)) for k,p in pads.items()}
    top = {}
    for layer,code,diam in [('GTL','36','0.0118'),('GTS','75','0.0198'),('GTP','36','0.0118')]:
        raw = data.read('pcb3/0.PCB1.'+layer).decode('latin1')
        require(all(t in raw for t in ['%FSLAX24Y24*%','%MOIN*%',f'%ADD{code}C,{diam}*%']),layer)
        x=y=aperture=None
        flashes = []
        for line in raw.splitlines():
            sel = re.fullmatch(r'D([1-9]\d+)\*',line)
            if sel:
                aperture = sel[1]
            m = re.fullmatch(r'(?:X(-?\d+))?(?:Y(-?\d+))?D0([123])\*',line)
            if m:
                if m[1]: x=int(m[1])
                if m[2]: y=int(m[2])
                if m[3]=='3' and aperture==code: flashes.append((x,y))
        points = set(flashes)
        require(len(points)==len(flashes)==1088,'flash count')
        for k,(x,y) in target.items():
            hit, = [(x+i,y+j) for i in (-1,0,1) for j in (-1,0,1) if (x+i,y+j) in points]
            points.remove(hit)
            if layer=='GTL':
                top[k] = hit
        exact = len(set(target.values()) & set(flashes))
        print(f'{layer} D{code} {diam} in: exact {exact}, within one tick/axis incl exact {len(flashes)}')

    raw = data.read('pcb3/0.PCB1-RoundHoles.TXT').decode('latin1')
    require(all(t in raw for t in ('INCH,LZ','FILE_FORMAT=2:4',';TYPE=PLATED\r\nT1F00S00C0.0118')), 'drill header')
    holes = set()
    x=y=None
    for line in raw.splitlines():
        if line=='T02': break
        if line.startswith(('X','Y')):
            for axis,val in re.findall(r'([XY])(-?\d+)',line):
                v = int(val.lstrip('-').ljust(6,'0'))*(-1 if val.startswith('-') else 1)
                if axis=='X': x=v
                else: y=v
            holes.add((x,y))
    require(len(holes)==1909,'drill count')
    # T1 drill and D36 flash are each 118 output ticks across. No inference on filled or capped vias.
    distances = {k:min(math.dist(p,h) for h in holes) for k,p in top.items()}
    print('GTL D36 vs T1 nominal projected overlap',sum(d<118 for d in distances.values()),
          'same XY',sum(d==0 for d in distances.values()),'M31 ticks',distances['M31'])
    return distances


# Guide v1.0 table 2-10. Family expansion is a hypothesis, not pin electrical modelling.
families = set(('PLL_DVDD0V75 PLL_AVDD1V8 VDD_LOGIC PMU_0V75 PMUIO1_1V8 PMUIO2 PMUIO2_1V8 '
                'EMMCIO_1V8 VCCIO2 VCCIO2_1V8 SARADC_AVDD_1V8 OTP_VDDOTP_0V75 TYPEC0_DP0_VDD_0V85 '
                'TYPEC0_DP0_VDDA_0V85 TYPEC0_DP0_VDDH_1V8 USB20_DVDD_0V75 USB20_AVDD_1V8 USB20_AVDD_3V3').split())
families.update('VDD_'+n+suffix for n in 'CPU_BIG0 CPU_BIG1 CPU_LIT GPU NPU VDENC'.split() for suffix in ('','_MEM'))
families.update('DDR_CH'+i+'_'+n for i in '01' for n in 'PLL_DVDD PLL_AVDD1V8 VDD VDD_MIF VDDQ VDDQ_CK VDDQ_CKE'.split())


def open_net(net):
    return not net or net.startswith('unconnected-')


def compare(a,b):
    if a==b: return '同名'
    if a.upper() in b.upper().split('/'): return '复用项或大小写'
    return '待核名'


def relation(a,b):
    if open_net(a): return '两板均无网' if open_net(b) else '六层无网'
    if open_net(b): return '十层无网'
    return '网名相同' if a==b.lstrip('/') else '网名不同'


def locations(pos):
    return {k for k,p in pos.items() if math.dist(p,grid[k])>.001}


def challenges(pos,func,radxa_labels,anchor,net,required):
    reference = {(round(x/.325),round(y/.325)) for x,y in pos.values()}
    for flip in (1,-1):
        work = {k:(flip*x,y) for k,(x,y) in pos.items()}
        for angle in (0,90,180,270):
            misses = locations(work)
            occupied = {(round(x/.325),round(y/.325)) for x,y in work.values()}
            changed = len(occupied ^ reference)
            if flip==1 and angle==0:
                require(not misses and not changed,'correct orientation rejected')
            else:
                require(misses and changed,'orientation error missed')
            print('mirror',flip<0,'rot',angle,'mismatches',len(misses),'mask changes',changed)
            work = {k:(-y,x) for k,(x,y) in work.items()}
    require(not valid((set(pos)-{'AD4'})|{'A29'}),'NC replaced with missing position')
    require(locations({**pos,'A1':pos['AP34'],'AP34':pos['A1']})=={'A1','AP34'},'same GND swap')
    def exchange(d):
        return {**d,'AM16':d['AL16'],'AL16':d['AM16']}
    wrong = exchange(func)
    require(wrong==exchange(radxa_labels) and Counter(wrong.values())==Counter(func.values()),
            'shared swap did not preserve agreement')
    require({k for k in ('AM16','AL16') if wrong[k]!=anchor[k]}=={'AM16','AL16'},'shared swap missed')
    broken = {**net,'AD3':'GND','AH18':''}
    require({k for k in required if open_net(broken[k]) or broken[k]=='GND'}=={'AD3','AH18'},'supply fault')
    print('REJECT AD4->A29, A1/AP34 GND swap, shared AM16/AL16 swap vs frozen labels, AD3 grounded and AH18 missing')


def main(args):
    require(len(args)==3,'ROCK 1.423.pdf 1.45.pdf comparison.csv')
    maps = []
    for filename,digest in zip(args[:2],hashes):
        data = Path(filename).read_bytes()
        require(sha256(data).hexdigest()==digest,'wrong ROCK revision/order')
        maps.append(unique(radxa(data)))
    with snapshot('sp-69064b64.zip','68cf95d92ea63e6d1388331400544fba42cab394254103bd43917071423df17f') as sp:
        symbols = sp_symbols(sp)
        six,board = superpixel(sp)
        distances = cam_check(sp,board,six)
    with snapshot('barebones-90c73e0c.zip','cf0c192ad2d336b6c8118851f395baabe74cfe14c685e2183ea3d524310331ef') as bb:
        ten,names = barebones(bb)
    require(all(valid(x) for x in (six,ten,symbols,names,*maps)),'ball set')
    require(maps[0]==maps[1] and symbols=={k:n for k,(n,pg) in maps[0].items()},'Radxa vs SuperPixel')
    print('1088 occupied / 68 absent, 34 x 34. Radxa x2 and SP exact labels. Mask SHA256',mask_hash)
    for board in (six,ten):
        pos = {k:v[0] for k,v in board.items()}
        require(not locations(pos),'position drift')
        print('max residual mm %.7f'%max(math.dist(p,grid[k]) for k,p in pos.items()))
    status = {k:compare(n,names[k]) for k,n in symbols.items()}
    unresolved = sorted(k for k in status if status[k]=='待核名')
    print('names',dict(Counter(status.values())),unresolved)
    require(unresolved==['K29','M31'],'new name conflicts')
    anchor = {k:n for n,k in pins.items()}
    for name,(k,_,_) in expected.items():
        anchor[k] = 'DDR_CH0_'+{'CLKP':'CK','CLKN':'CKB'}.get(name,name)+'_A'
    require(len(anchor)==45 and [k for k,n in anchor.items() if n not in names[k].split('/')]==['M31'],
            '32 startup + 13 DDR symbol anchors')
    print('45 role anchors: 44 verbatim mux tokens, M31 NPOR vs NPOR_u')
    spnet = {k:p[1] for k,p in six.items()}
    bbnet = {k:p[1] for k,p in ten.items()}
    links = {k:relation(spnet[k],bbnet[k]) for k in six}
    print('nets',dict(Counter(links.values())))
    ground = {k for k,n in symbols.items() if re.fullmatch(r'(?:A?VSS_\d+|TVSS|PLL_AVSS|DDR_CH[01]_PLL_AVSS)',n)}
    require(len(ground)==422 and all(spnet[k]==bbnet[k]=='GND' for k in ground),'common ground')
    extras = sorted(k for k in six if k not in ground and 'GND' in (spnet[k],bbnet[k]))
    print('422 reference grounds. Additional GND:',extras)
    group = {k:re.sub(r'_\d+$','',n) for k,n in symbols.items()}
    first = {k for k in six if group[k] in families}
    require({group[k] for k in first}==families,'unrepresented supply family')
    print('table 2-10 proposed expansion',len(families),'names',len(first),'positions')
    for nets in (spnet,bbnet):
        print('missing/GND',sorted(k for k in first if open_net(nets[k]) or nets[k]=='GND'))
    require(symbols['AD4']=='NC' and symbols['AF18']=='TSADC_TEST_OUT_TS' and
            all(open_net(n[k]) for n in (spnet,bbnet) for k in ('AD4','AF18')),'special pins')
    require({k for k in first if open_net(bbnet[k]) or bbnet[k]=='GND'}=={'AD3','AH18'},'first power exceptions')
    print('AD4 present, NC. AF18 test output. BB types',ten['AD4'][2],ten['AF18'][2])
    challenges(pos,symbols,{k:v[0] for k,v in maps[0].items()},anchor,spnet,first)
    with Path(args[2]).open('x',encoding='utf-8',newline='') as f:
        writer = csv.writer(f,lineterminator='\n')
        writer.writerow(['位置','顶视X_毫米','顶视Y_毫米','两板占位','两版ROCK页','六层与ROCK名称','十层名称对照',
                         '两板网名比较','首上电候选组','六层缺网或接地','十层缺网或接地','特别核对','六层顶铜与T1孔投影重叠'])
        for k,(x,y) in grid.items():
            entry = [k,f'{x:.3f}',f'{y:.3f}']
            if k not in symbols:
                writer.writerow(entry+['空位']+['']*9)
                continue
            flag = '参考地' if k in ground else '额外接地' if k in extras else '核对特殊脚' if k in ('AD3','AD4','AF18','AH18','AM16','AL16') else ''
            power = ['是' if open_net(m[k]) or m[k]=='GND' else '否' for m in (spnet,bbnet)] if k in first else ['','']
            writer.writerow(entry+['有球',maps[0][k][1],'同名',status[k],links[k],group[k] if k in first else '',*power,flag,'是' if distances[k]<118 else '否'])
    print('REFERENCE ONLY. Controlled ball map, silicon errata, land pattern, domain limits and hardware not verified.')


if __name__=='__main__':
    main(sys.argv[1:])
