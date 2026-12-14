"""Read-only checks for the two pinned research snapshots. Does not run board files."""
from collections import defaultdict
from hashlib import sha256
from io import BytesIO
from math import dist
from pathlib import Path
import re
from struct import unpack_from
from zipfile import ZipFile
from xlrd.compdoc import CompDoc
from check_rk3588_byte import expected

ROOT = Path(__file__).resolve().parents[1] / "boards" / "original"
SCALE = 0.00000254  # Altium coordinate tick, mm
nets = {f"DDR_CH0_{n}_A": n for n in expected}
ki_nets = {"/" + n: name for n, name in nets.items()}
for pn in "PN":
    ki_nets[f"/DDR_CH0_CK_A_{pn}"] = "CLK" + pn
    ki_nets[f"/DDR_CH0_DQS0_A_{pn}"] = "DQS0" + pn


def snapshot(name, digest):
    data = (ROOT/name).read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError("unexpected snapshot")
    return ZipFile(BytesIO(data))


def records(doc, table, kind=None):
    """Only the record variants used in this pinned PcbDoc."""
    data = doc.get_named_stream(table + "6/Data")
    pos = 0
    for _ in range(unpack_from("<I", doc.get_named_stream(table + "6/Header"))[0]):
        if kind:
            if data[pos] != kind:
                raise ValueError("unexpected record type")
            pos += 1
        parts = []
        for _ in range(6 if kind == 2 else 1):
            length = unpack_from("<I", data, pos)[0]
            pos += 4
            parts.append(data[pos:pos+length])
            pos += length
        if kind:
            yield parts
        else:
            fields = parts[0].decode("gb18030", "replace").rstrip("\0").split("|")
            yield dict(f.split("=", 1) for f in fields if "=" in f)
    if pos != len(data):
        raise ValueError("record boundary mismatch")


def altium():
    with snapshot("sp-69064b64.zip", "68cf95d92ea63e6d1388331400544fba42cab394254103bd43917071423df17f") as z:
        doc = CompDoc(z.read("RK3588/RK3588核心板/0.PCB1.PcbDoc"))
        cam = ZipFile(BytesIO(z.read(next(x for x in z.namelist() if x.endswith("gerber.zip")))))
    stack = next(records(doc, "Board"))
    parts = list(records(doc, "Components"))
    print("SuperPixel", [(p["SOURCEDESIGNATOR"],p["SOURCELIBREFERENCE"]) for p in parts
                          if p.get("SOURCEDESIGNATOR") in ("U8","U9","U10")])
    print("Altium layer sequence", [stack[f"V9_STACK_LAYER{i}_NAME"] for i in range(3,14,2)])
    print("Dielectrics (design)",[(stack[f"V9_STACK_LAYER{i}_DIELHEIGHT"],stack[f"V9_STACK_LAYER{i}_DIELCONST"]) for i in range(4,13,2)])
    netnames = [n["NAME"] for n in records(doc, "Nets")]
    active = {i:nets[n] for i,n in enumerate(netnames) if n in nets}
    ground = netnames.index("GND")
    ground_vias = []
    print("Plane net declarations", stack["PLANE1NETNAME"], stack["PLANE2NETNAME"])
    pads, tracks, vias = defaultdict(list),defaultdict(list),defaultdict(list)
    for kind, table in [(2,"Pads"),(4,"Tracks"),(3,"Vias"),(1,"Arcs")]:
        for parts6 in records(doc, table, kind):
            b = parts6[4 if kind==2 else 0]
            net = unpack_from("<H", b, 3)[0]
            if kind == 3 and net == ground and b[29:31] == bytes([1,32]):
                ground_vias.append(unpack_from("<ii", b, 13))
            n = active.get(net)
            if not n:
                continue
            if kind==1:
                raise ValueError("unhandled arc")
            x,y,a,c = unpack_from("<iiii",b,13)
            if kind==2:
                ref = parts[unpack_from("<H",b,7)[0]]["SOURCEDESIGNATOR"]
                pads[n].append((ref, parts6[0][1:].decode(), (b[0],x,y,min(a,c)/2)))
            if kind==4:
                radius=unpack_from("<i",b,29)[0]/2
                tracks[n].append(((b[0],x,y,radius),(b[0],a,c,radius)))
            if kind==3:
                if b[29:31] != bytes([1,32]):
                    raise ValueError("unexpected via span")
                vias[n].append(((1,x,y,a/2),(3,x,y,a/2)))  # only L1 and L4 carry these nets
    check_cam(cam,stack,tracks,vias)
    print("GND through vias",len(ground_vias),"- nearest XY centre distances only, mm")
    for name in expected:
        if vias[name]:
            print(name, [round(min(dist(a[1:3],g) for g in ground_vias)*SCALE,4) for a,_ in vias[name]])
    return pads,tracks,vias


def check_cam(cam, stack, tracks, vias):
    if cam.testzip() is not None:
        raise ValueError("bad Gerber archive")
    copper = {}
    for ext in ("GTL","GP1","G1","G2","GP2","GBL"):
        s = cam.read("pcb3/0.PCB1."+ext).decode("latin1")
        layer = int(re.search(r"Layer_Physical_Order=(\d+)",s)[1])
        if "%FSLAX24Y24*%" not in s or "%MOIN*%" not in s or layer in copper:
            raise ValueError("Gerber format")
        copper[layer] = (ext,s)
    print("CAM copper",[(i,v[0]) for i,v in sorted(copper.items())])
    origin = [float(stack["ORIGIN"+k][:-3])*10 for k in "XY"]
    def xy(p):
        return tuple(round(v/1000-o) for v,o in zip(p[1:3], origin))
    for layer,physical in [(1,1),(3,4)]:
        previous = None
        edges = set()
        x=y=None
        for line in copper[physical][1].splitlines():
            m=re.fullmatch(r"(?:X(-?\d+))?(?:Y(-?\d+))?D0([123])\*",line)
            if not m:continue
            if m[1]:x=int(m[1])
            if m[2]:y=int(m[2])
            point=(x,y)
            if previous is not None and m[3]=="1":
                edges.add(frozenset([previous, point]))
            previous=point
        sample = [frozenset([xy(u),xy(v)]) for row in tracks.values() for u,v in row if u[0]==layer]
        print("CAM exact endpoint pairs L%d"%physical, sum(e in edges for e in sample), "/",len(sample))
        grid=defaultdict(set)
        for edge in edges:
            for point in edge:
                grid[point].update(edge-{point})
        def near(edge):
            if len(edge)!=2:return edge in edges
            (a,b),(c,d)=edge
            return any(max(abs(x-c),abs(y-d))<=1 for dx in (-1,0,1) for dy in (-1,0,1)
                       for x,y in grid.get((a+dx,b+dy),()))
        print("CAM within one output tick per axis",sum(near(edge) for edge in sample),"/",len(sample))
    drill = cam.read("pcb3/0.PCB1-RoundHoles.TXT").decode("latin1")
    if "INCH,LZ" not in drill or "FILE_FORMAT=2:4" not in drill:
        raise ValueError("drill units")
    holes=set()
    x=y=None
    for line in drill.splitlines():
        if line=="T02": break  # skip the non-plated drill tool
        if line.startswith(("X","Y")):
            for axis,val in re.findall(r"([XY])(-?\d+)",line):
                # INCH,LZ keeps leading zeros, suppressing trailing zeros.
                tick=int(val.lstrip("-").ljust(6,"0"))*(-1 if val.startswith("-") else 1)
                if axis=="X": x=tick
                else: y=tick
            holes.add((x,y))
    targets = {xy(v[0]) for vs in vias.values() for v in vs}
    for n,rows in vias.items():
        for pair in rows:
            u,v=xy(pair[0])
            if (u,v) not in holes:
                print("Unmatched drill",n,(u,v), "nearest",min(holes,key=lambda p:dist(p,(u,v))))
    print("Drill XY match",len(holes & targets),"/",len(targets))
    print("Drill within one output tick per axis",sum(any(max(abs(x-u),abs(y-v))<=1 for u,v in holes)
                                                           for x,y in targets),"/",len(targets))


def kicad():
    with snapshot("barebones-90c73e0c.zip","cf0c192ad2d336b6c8118851f395baabe74cfe14c685e2183ea3d524310331ef") as z:
        s = z.read("hardware/motherboard/barebones.kicad_pcb").decode()
    copper = re.findall(r'\(\d+ "([^"]+\.Cu)"',s)
    print("Barebones layer sequence",copper)
    pads, tracks, vias = defaultdict(list),defaultdict(list),defaultdict(list)
    def point(text, field="at"):
        return list(map(float,re.search(r"\("+field+r" ([^)]*)\)",text)[1].split()))
    def key(text):
        m=re.search(r'\(net "([^"]+)"',text)
        return ki_nets.get(m[1]) if m else None
    for f in re.findall(r'^\t\(footprint .*?^\t\)$',s,re.M|re.S):
        ref=re.search(r'\(property "Reference" "([^"]*)"',f)
        if not ref or ref[1] not in ("U1","U32","U33"):
            continue
        origin=point(f)
        print(ref[1], re.search(r'\(property "Value" "([^"]*)"',f)[1])
        for p in re.findall(r'^\t\t\(pad .*?^\t\t\)$',f,re.M|re.S):
            n=key(p)
            if n:
                if origin[2:] not in ([],[180.0]) or '(layers "F.Cu"' not in p:
                    raise ValueError("unexpected transform")
                sign=-1 if origin[2:] else 1
                x,y=[a+sign*b for a,b in zip(origin[:2],point(p))]
                pads[n].append((ref[1],p.split('"')[1],("F.Cu",x,y,min(point(p,"size"))/2)))
    for kind,v in re.findall(r'^\t\((segment|via|arc)\b(.*?)^\t\)$',s,re.M|re.S):
        n=key(v)
        if not n: continue
        if kind=="arc": raise ValueError("unhandled arc")
        if kind=="segment":
            layer=re.search(r'\(layer "([^"]+)"',v)[1]
            radius=point(v,"width")[0]/2
            tracks[n].append(((layer,*point(v,"start"),radius),(layer,*point(v,"end"),radius)))
        if kind=="via":
            layers=re.search(r'\(layers "([^"]+)" "([^"]+)"',v).groups()
            a,b=sorted(copper.index(l) for l in layers)
            vias[n].append(tuple((l,*point(v),point(v,"size")[0]/2) for l in copper[a:b+1]))
    return pads,tracks,vias


def linked(points,edges):
    # Connect same-layer endpoint discs using actual track / land widths.
    # Each segment or via joins its own ends. No zones or mid-segment hits.
    def touch(a,b):
        return a[0]==b[0] and dist(a[1:3],b[1:3]) <= a[3]+b[3]
    reached = {points[0]}
    while True:
        before=len(reached)
        for edge in edges:
            if all(q in reached for q in edge):continue
            if any(touch(p,q) for p in reached for q in edge):
                reached.update(edge)
        if len(reached)==before:break
    return any(touch(p,points[1]) for p in reached)


def report(data,unit,refs):
    pads,tracks,vias=data
    print("name pads match traces vias layers planar_mm endpoint_chain")
    for n,(soc,mem,_) in expected.items():
        row=pads[n]
        if len(row)!=2:raise ValueError((n,row))
        names={r:b for r,b,_ in row}
        ends=[p for _,_,p in row]
        mm=sum(dist(x[1:3],y[1:3]) for x,y in tracks[n])*unit
        print(n, names, names==dict(zip(refs,(soc,mem))),len(tracks[n]),len(vias[n]),
              sorted({x[0] for x,y in tracks[n]}),round(mm,4),linked(ends,tracks[n]+vias[n]))
    probe="DQ1" if refs[0]=="U8" else "DQ3"
    ends=[p for _,_,p in pads[probe]]
    if not linked(ends,tracks[probe]+vias[probe]) or linked(ends,tracks[probe]):
        raise ValueError("via control failed")
    print("REJECT",probe,"with via edges removed")


if __name__=="__main__":
    report(altium(),SCALE,("U8","U9"))
    report(kicad(),1,("U1","U32"))
