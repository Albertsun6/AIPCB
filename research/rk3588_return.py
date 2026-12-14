"""SuperPixelElectronics 69064b64 only, local CC BY-NC-SA 4.0 study, coordinates in mm."""
from hashlib import sha256
import contextlib
import io
import math
import re
from collections import Counter, defaultdict
from struct import unpack_from
from zipfile import ZipFile

import cv2
import numpy as np

from audit_rk3588_copper import CompDoc, SCALE, altium, records, snapshot, linked

TICK = 0.00254
NAMES = ("DQ4", "DQ5")
LAYERS = {2:"GP1", 3:"G1", 5:"GP2"}
# Local analysis window contains only the board interior.
CROP = (45, 38, 61, 54)


def read_inputs():
    with contextlib.redirect_stdout(io.StringIO()):
        pads, tracks, _ = altium()  # also verifies the fixed snapshot and CAM format
    with snapshot("sp-69064b64.zip", "68cf95d92ea63e6d1388331400544fba42cab394254103bd43917071423df17f") as z:
        doc = CompDoc(z.read("RK3588/RK3588核心板/0.PCB1.PcbDoc"))
        cam = ZipFile(io.BytesIO(z.read(next(x for x in z.namelist() if x.endswith("gerber.zip")))))
    def file(ext):
        return cam.read("pcb3/0.PCB1" + ext).decode("latin1")
    if "DrillLayers=gtl,gp1,g1,g2,gp2,gbl" not in file(".LDP"):
        raise ValueError("unexpected drill stack")
    drill = file("-RoundHoles.TXT")
    if not all(k in drill for k in ["INCH,LZ", "FILE_FORMAT=2:4", ";TYPE=PLATED\r\nT1F00S00C0.0118"]):
        raise ValueError("unexpected plated file")
    holes = set()
    xy = {}
    for line in drill.split("T01\r\n")[1].split("T02\r\n")[0].splitlines():
        for axis,num in re.findall(r"([XY])(-?\d+)", line):
            xy[axis] = int(num.lstrip("-").ljust(6,"0")) * (-1 if num.startswith("-") else 1)
        if line.startswith(("X","Y")):
            holes.add((xy["X"], xy["Y"]))
    stack = next(records(doc,"Board"))
    origin = [float(stack["ORIGIN"+k][:-3]) * 0.0254 for k in "XY"]
    def mm(p):
        return tuple(val*SCALE-o for val,o in zip(p,origin))
    nets = [n["NAME"] for n in records(doc,"Nets")]
    vias = {}
    for (b,) in records(doc,"Vias",3):
        point = mm(unpack_from("<ii",b,13))
        if b[29:31] != bytes([1,32]) or abs(unpack_from("<i",b,25)[0]*SCALE-.30) > .00001:
            raise ValueError("unexpected span or drill diameter")
        net = unpack_from("<H",b,3)[0]
        vias[point] = nets[net] if net!=65535 else "no_net"
    pol = list(records(doc,"Polygons"))
    for layer in ["PLANE1","PLANE2"]:
        print(layer,"native split polygons",sorted(set(nets[int(r["NET"])] for r in pol if r["LAYER"]==layer)))
    print("native through vias",len(vias),"plated holes",len(holes))
    thickness=[float(stack[f"V9_STACK_LAYER{i}_"+("COPTHICK" if i%2 else "DIELHEIGHT")][:-3])*.0254
               for i in range(3,14)]
    z=[sum(thickness[:i])+thickness[i]/2 for i in range(0,11,2)]
    print("gap mm L1-2, L3-4, L4-5",*[round(thickness[i],5) for i in (1,5,7)])
    print("nominal Cu midplanes L1-4, L4-6 mm",round(z[3]-z[0],5),round(z[5]-z[3],5))
    for r in pol:
        if r["LAYER"]!="MID1" or r.get("POURINDEX") not in ("61","65","182"):continue
        pts=[]
        while f"VX{len(pts)}" in r:
            j=len(pts)
            if r[f"KIND{j}"]!="0":raise ValueError("curved polygon")
            pts.append([float(r[f"V{k}{j}"][:-3])*.0254-u for k,u in zip("XY",origin)])
        print("L3 polygon index, net, contains A/B/C",r["POURINDEX"],nets[int(r["NET"])],
              [int(cv2.pointPolygonTest(np.array(pts,np.float32),p,False))
               for p in [(52.8174,50.66),(53.75,51.6164),(54.60,51.6164)]])
    cap_checks(doc,nets,mm,vias)
    signals = {}
    for n in NAMES:
        ends = {r:mm(p[1:3]) for r,_,p in pads[n]}
        points = [p for p,k in vias.items() if k=="DDR_CH0_"+n+"_A"]
        if len(points)!=2: raise ValueError(n)
        for p in points:
            ref = min(ends,key=lambda k:math.dist(p,ends[k]))
            signals[n+"-"+ref] = p
    routes = {(n,layer):[(mm(a[1:3]),mm(b[1:3])) for a,b in tracks[n] if a[0]==raw]
              for n in NAMES for layer,raw in [(1,1),(4,3)]}
    return {k:file("."+v) for k,v in LAYERS.items()}, vias, signals, holes, routes


def render(data,layer,box,step):
    """Pinned file subset: circles, straight strokes and single closed region contours."""
    negative = layer in (2,5)
    if ("FilePolarity,"+("Negative" if negative else "Positive") not in data or
        f"Layer_Physical_Order={layer}*" not in data or "%FSLAX24Y24*%" not in data or "%MOIN*%" not in data):
        raise ValueError("polarity/order/grid")
    x0,y0,x1,y1 = box
    img = np.zeros((round((y1-y0)/step)+1, round((x1-x0)/step)+1), np.uint8)
    def pixel(u,v):
        return (round((u*TICK-x0)/step),round((v*TICK-y0)/step))
    apertures = {}
    flashes = {}
    color,region,arc = 1,None,False
    x=y=tool=None
    for line in data.splitlines():
        if line.startswith(("G04","%FS","%MO")) or line in ("G70*","G75*","M02*"): continue
        if line.startswith("%ADD"):
            m=re.fullmatch(r"%ADD(\d+)C,([0-9.]+)\*%",line)
            apertures[int(m[1])] = float(m[2])*25.4/2
        elif line in ("%LPD*%","%LPC*%"):
            color=int(line=="%LPD*%")
        elif line in ("G01*","G03*"):
            arc=line=="G03*"
        elif line=="G36*":
            region=[]
        elif line=="G37*":
            if region[0]!=region[-1]: raise ValueError("open contour")
            cv2.fillPoly(img,[np.array(region,dtype=np.int32)],color)
            region=None
        elif re.fullmatch(r"D[1-9]\d+\*",line):
            tool=int(line[1:-1])
        else:
            m=re.fullmatch(r"(?:X(-?\d+))?(?:Y(-?\d+))?(?:I(-?\d+)J(-?\d+))?D0([123])\*",line)
            if not m: raise ValueError(line)
            old=(x,y)
            x,y=int(m[1]) if m[1] else x, int(m[2]) if m[2] else y
            at=pixel(x,y)
            if region is not None:
                if line=="D02*": continue  # closing modal move
                if (m[5]=="2") != (len(region)==0) or arc: raise ValueError("extra contour")
                region.append(at)
            elif m[5]=="3":
                r=apertures[tool]
                cv2.circle(img,at,round(r/step),color,-1)
                flashes[(x,y)]=r
            elif m[5]=="1":
                if arc:  # four circular mounting features, entirely outside both windows
                    if old!=(x,y) or not m[3] or (y+math.hypot(int(m[3]),int(m[4]))+500)*TICK >= y0 and (y-math.hypot(int(m[3]),int(m[4]))-500)*TICK<=y1:
                        raise ValueError("local arc")
                else:
                    cv2.line(img,pixel(*old),at,color,max(1,round(2*apertures[tool]/step)))
    return (1-img if negative else img),flashes


def at(p,box,step):
    return tuple(round((u-x)/step) for u,x in zip(p,box))


def tick(p):
    return tuple(round(v/TICK) for v in p)


def connected(img):
    return cv2.connectedComponents(img,connectivity=4)[1]


def ring(cc,p,box,step,radius=.178):
    x,y=at(p,box,step)
    a=np.arange(48)*(2*np.pi/48)
    ix=x+np.rint(np.cos(a)*radius/step).astype(int)
    iy=y+np.rint(np.sin(a)*radius/step).astype(int)
    hits=set(map(int,cc[iy,ix]))
    return hits.pop() if len(hits)==1 else -1


def cap_checks(doc,nets,mm,vias):
    parts=list(records(doc,"Components"))
    caps=defaultdict(dict)
    for rec in records(doc,"Pads",2):
        b=rec[4]
        i=unpack_from("<H",b,7)[0]
        if i>=len(parts):continue
        ref=parts[i]["SOURCEDESIGNATOR"]
        if not re.fullmatch(r"C\d+",ref):continue
        k=unpack_from("<H",b,3)[0]
        if k<len(nets):
            x,y,w,h=unpack_from("<iiii",b,13)
            caps[ref][nets[k]]=(b[0],*mm((x,y)),min(w,h)*SCALE/2)
    copper=defaultdict(list)
    for (b,) in records(doc,"Tracks",4):
        k=unpack_from("<H",b,3)[0]
        if b[0]!=32 or k>=len(nets):continue
        x,y,u,v,w=unpack_from("<iiiii",b,13)
        copper[nets[k]].append(((32,*mm((x,y)),w*SCALE/2),(32,*mm((u,v)),w*SCALE/2)))
    rails={"VDDQ_DDR","VCC1V8_PMU_DDR_S3"}
    print("C refs spanning both rails",sorted(r for r,d in caps.items() if set(d)==rails))
    for rail in sorted(rails):
        d,ref=min((math.dist(p[rail][1:3],(53.75,51.6164)),r) for r,p in caps.items() if set(p)=={rail,"GND"})
        print("nearest rail pad to B",ref,rail,round(d,4),"mm")
        for net,pad in caps[ref].items():
            v=min((p for p,k in vias.items() if k==net),key=lambda p:math.dist(pad[1:3],p))
            local=[e for e in copper[net] if math.dist(e[0][1:3],pad[1:3])<1]
            print("pad",ref,net,"layer",pad[0],"nearest via",tick(v),"bottom endpoint chain",
                  linked([pad,(32,*v,.205)],local))


def common_ground(projection, contacts, anchors):
    """Only accept the very same PTH, its two contacts and the actual local trace projections."""
    return [p for p,ids in contacts.items() if all(i>0 and ids[k]==i and anchors[k].get(i)=={"GND"}
            for k,i in enumerate(projection))]


def straight_ray(p,g,flashes,cc,ground_id,box,step):
    # Probe only the nominal straight line from just outside the signal antipad to the GND annulus.
    d=math.dist(p,g)
    v=(np.array(g)-p)/d
    a=np.array(p)+v*.315
    length=d-.315-.178
    count=math.ceil(length/.001)
    pts=a+v*np.linspace(0,length,count)[:,None]
    ix,iy=np.rint((pts-box[:2])/step).astype(int).T
    blocked=np.count_nonzero(cc[iy,ix]!=ground_id)*length/count
    cuts=[]
    for h,r in flashes.items():
        delta=np.array(h)*TICK-a
        if math.dist(delta,v*np.clip(delta@v,0,length))<r:
            cuts.append(h)
    return round(blocked,4),cuts


def analyze(inputs,box,step):
    data,vias,signals,holes,routes=inputs
    print("window",box,"grid_mm",step)
    local={p:n for p,n in vias.items() if all(a+.30<u<b-.30 for u,a,b in zip(p,box,box[2:]))}
    matches={}
    for p in vias:
        u,v=tick(p)
        h,=[(u+a,v+b) for a,b in [(0,0), (1,0),(-1,0),(0,1),(0,-1)] if (u+a,v+b) in holes]
        matches[p]=h
    if set(matches.values())!=holes or len(vias)!=len(holes):raise ValueError("drill mismatch")
    print("PTH exact",sum(tick(p)==h for p,h in matches.items()),"local",len(local),"GND",sum(n=="GND" for n in local.values()))
    contacts={p:[] for p,n in local.items() if n=="GND"}
    anchors=[]
    projections=defaultdict(list)
    rays=defaultdict(list)
    signature=[]
    for layer in LAYERS:
        img,flashes=render(data[layer],layer,box,step)
        for h in holes:
            cv2.circle(img,at([u*TICK for u in h],box,step),round(.0118*25.4/2/step),0,-1)
        cc=connected(img)
        labels={p:ring(cc,p,box,step) for p in local}
        anchored=defaultdict(Counter)
        for p,idx in labels.items():
            if idx>0:anchored[idx][local[p]]+=1
        def name(idx):
            if idx==0:return "void"
            if idx==-1:return "partial"
            return "+".join(sorted(anchored[idx])) or "unanchored"
        if layer in (2,5):
            anchors.append({k:set(l) for k,l in anchored.items()})
            for g in contacts:contacts[g].append(labels[g])
            for key,p in sorted(signals.items()):
                g=min(contacts,key=lambda q:math.dist(q,p))
                rays[key].append(straight_ray(p,g,flashes,cc,labels[g],box,step))
                if flashes.get(tick(p))!=.0238*25.4/2 or labels[p]!=0:raise ValueError("antipad")
        print("L",layer,"anchors >=2",[(k,dict(v)) for k,v in anchored.items() if sum(v.values())>=2])
        for n in NAMES:
            length=Counter()
            ids=set()
            for a,b in routes[n,1 if layer==2 else 4]:
                d=math.dist(a,b)
                npts=math.ceil(d/.0025)
                last=None
                for i in range(npts):
                    pt=[u+(v-u)*(i+.5)/npts for u,v in zip(a,b)]
                    x,y=at(pt,box,step)
                    idx=int(cc[y,x])
                    if layer==3 and n=="DQ4" and idx!=last and 50.98<pt[1]<51.63 and 52.81<pt[0]<54.89:
                        print("DQ4 L3 segment sample",tuple(round(k,4) for k in pt),name(idx))
                    last=idx
                    length[name(idx)]+=d/npts
                    if idx:ids.add(idx)
            if layer in (2,5):
                # Any extra non-void island invalidates this simple single-region test.
                projections[n].append(next(iter(ids)) if len(ids)==1 else 0)
            print(n,"projection mm", {k:round(v,4) for k,v in length.items()})
            signature.append(sorted(length))
            if layer==3:
                for idx in sorted(ids):
                    print(n,name(idx),"PTH anchors",sorted(tick(p) for p in labels if labels[p]==idx))
        if layer in (2,5):
            print("C304/C332 ground via component", [name(labels[q]) for h in ((21603,19034),(21145,20049))
                   for q in local if tick(q)==h])
        if layer==5 and box==CROP and step==.005:
            # Inject a full annular break on only one layer, retain the nearest via and hole.
            s=signals["DQ4-U8"]
            g=min(contacts,key=lambda q:math.dist(q,s))
            def inspect(mask):
                groups=connected(mask)
                test={q:[ids[0],ring(groups,q,box,step)] for q,ids in contacts.items()}
                target=int(groups[at((53.75,51.6164),box,step)[::-1]])
                new_nets=defaultdict(set)
                for q,k in local.items():
                    new_nets[ring(groups,q,box,step)].add(k)
                return common_ground([projections["DQ4"][0],target],test,[anchors[0],new_nets]),test[g][1]

            baseline=common_ground(projections["DQ4"],contacts,anchors)
            before=sha256(img).hexdigest()
            if g not in baseline or tick(g)!=(20808,17809):raise ValueError("unexpected baseline")
            altered=img.copy()
            x,y=at(g,box,step)
            patch=np.s_[y-64:y+65,x-64:x+65]
            cv2.circle(altered,(x,y),round(.26/step),0,round(.045/step))
            faulty=sha256(altered).hexdigest()
            candidates,contact=inspect(altered)
            if faulty==before or set(baseline)-set(candidates)!={g} or not candidates or contact<=0:
                raise ValueError("annulus injection failed")
            print("L5 isolated DQ4-U8 GND rejected with copper ring intact",tick(g),
                  "alternative",tick(min(candidates,key=lambda q:math.dist(q,s))))
            # Restore just the modified window, then recompute the complete local component map.
            altered[patch]=img[patch]
            restored,contact=inspect(altered)
            after=sha256(altered).hexdigest()
            if after!=before or restored!=baseline or min(restored,key=lambda q:math.dist(q,s))!=g:
                raise ValueError("rollback or candidate regression")
            print("REPLAY baseline -> isolated -> restored",len(baseline),len(candidates),len(restored),
                  "nearest restored",tick(g))
            print("REPLAY L5 SHA256",before,faulty,after)
        if layer==3:
            print("DQ4 at A,B,C", [name(int(cc[at(q,box,step)[::-1]])) for q in
                  [(52.8174,50.66),(53.75,51.6164),(54.60,51.6164)]])
            print("nearest GND L3 ring", [name(labels[min(contacts,key=lambda g:math.dist(g,p))])
                                          for key,p in sorted(signals.items())])
        del cc
    for key,p in sorted(signals.items()):
        ok=common_ground(projections[key[:3]],contacts,anchors)
        if not ok:raise ValueError("no joint PTH")
        g=min(ok,key=lambda q:math.dist(q,p))
        if matches[p]!=tick(p) or matches[g]!=tick(g):raise ValueError("not exact")
        if g!=min(contacts,key=lambda q:math.dist(q,p)):raise ValueError("closest hole changed")
        print(key,"L2/L5 ray blocked mm, other antipads",rays[key])
        print(key,"signal",tick(p),"joint GND",tick(g),"distance_mm",round(math.dist(p,g),4),
              "other GND anchors",len(ok)-1)
        signature.append(tick(g))
    return signature


def controls():
    # False positives and false negatives on synthetic grids; 10 um, not project design limits.
    box=(0,0,4,4)
    step=.01
    v1,v2=(2.,2.),(3.2,2.)
    split=np.ones((401,401),np.uint8)
    split[:350,150:154]=0
    def candidates(img,point,points):
        cc=connected(img)
        pos=int(cc[at(point,box,step)[::-1]])
        lab={p:[1,ring(cc,p,box,step)] for p in points}
        return common_ground([1,pos],lab,[{1:{"GND"}},{i:{"GND"} for i in range(1,int(cc.max())+1)}])
    neg=np.zeros_like(split)
    cv2.circle(neg,(200,200),27,1,6)
    if candidates(1-neg,(1.,2.),[v1,v2])!=[v2]:raise ValueError("isolated ring or missed fallback")
    if candidates(neg,(1.,2.),[v1,v2]):raise ValueError("wrong polarity accepted")
    if candidates(1-neg,(1.,2.),[v2])==candidates(neg,(1.,2.),[v2]):raise ValueError("missed polarity change")
    if candidates(split[:300],(1.,2.),[v1,v2]):raise ValueError("same ground but across split")
    if candidates(split,(1.,2.),[v1,v2])!=[v1,v2]:raise ValueError("outside-window bridge")
    if common_ground([1,1],{v1:[1,0],v2:[0,1]},[{1:{"GND"}}]*2):raise ValueError("separate spans")
    if common_ground([1,1],{v1:[1,1]},[{1:{"GND"}},{1:{"GND","OTHER"}}]):raise ValueError("mixed net")
    print("controls PASS: isolated annulus, alternate hole, polarity, slot, wider window, separate spans, mixed nets")


if __name__=="__main__":
    controls()
    inputs=read_inputs()
    base=analyze(inputs,CROP,.005)
    for box,step in [(CROP,.0025),((41,34,65,58),.005)]:
        if analyze(inputs,box,step)!=base:raise ValueError("changed net set or nearest ground")
    print("PASS: projection net sets and nearest common GND stable")
