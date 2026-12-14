"""Rebuild the exact C3 R2 review layout recipe in a new directory. Never edits the input CAD."""

import csv
import math
import os
import shutil
import subprocess
import sys
import uuid
import xml.etree.ElementTree as ET
from pathlib import Path

if __name__ != "__main__" or not __debug__ or len(sys.argv) != 2:
    raise SystemExit("python3 -B rebuild_cad.py NEW_OUTPUT_DIRECTORY")
source = Path(__file__).resolve().parent
output = Path(sys.argv[1]).absolute()
if output.exists():
    raise SystemExit("Refusing to overwrite an existing path")
cli = shutil.which(os.environ.get("KICAD_CLI", "kicad-cli"))
if not cli:
    raise SystemExit("KiCad CLI is required")
cli = Path(cli).absolute()
os.environ["KICAD_CLI"] = str(cli)
output.mkdir()
shutil.copyfile(source / "export.sh", output / "export.sh")
(output / "cad").mkdir()
shutil.copyfile(source / "cad/c3.kicad_pro", output / "cad/c3.kicad_pro")
os.chdir(output / "cad")
# Symbol definitions. Coordinates below are multiples of the 1.27 mm drawing grid.


def ident(s):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "AiPCB/c3-r2/" + s))


root = ident("sheet")


def font(sz=1.27, hide=False):
    return f"(effects (font (size {sz} {sz})) {'hide' if hide else ''})"


def prop(k, v, x, y, off=False):
    return f'(property "{k}" "{v}" (at {x} {y} 0) {font(1.27, off)})'


stroke = "(stroke (width 0.254) (type default)) (fill (type none))"


def rect(a, b):
    return f"(rectangle (start {-a} {b}) (end {a} {-b}) {stroke})"


def line(x):
    return f"(polyline (pts (xy {x} 1.6) (xy {x} -1.6)) {stroke})"


def poly(*pts):
    return "(polyline (pts " + "".join(f"(xy {x} {y})" for x, y in pts) + ") " + stroke + ")"


types = {}
devices = {}
pos = {}
boms = {}


def ic(key, ref, left, right, names, pints=None, w=10):
    if pints is None:
        pints = {}
    h = 2 * max(len(left), len(right))
    pins = {}
    for side, seq in [(-1, left), (1, right)]:
        for i, n in enumerate(seq):
            if n:
                pins[n] = (names[n - 1], pints.get(n, "passive"), side * (w + 3), h - 2 - i * 4)
    types[key] = (ref, [pins[i] for i in range(1, len(names) + 1)], rect(w * 1.27, h * 1.27), h + 2)


v = "V33"
g = "GND"
f = "VIN5"
b = "BR_VIO"
M = "ESP32-C3-MINI-1-N4X"
mn = ["NC"] * 53
for n in [1, 2, 11, 14, *range(36, 54)]:
    mn[n - 1] = g
for n, k in {
    3: "3V3",
    5: "IO2",
    6: "IO3",
    8: "EN",
    12: "IO0",
    13: "IO1",
    16: "IO10",
    18: "IO4",
    19: "IO5",
    20: "IO6",
    21: "IO7",
    22: "IO8",
    23: "IO9",
    26: "IO18",
    27: "IO19",
    30: "RXD0",
    31: "TXD0",
}.items():
    mn[n - 1] = k
mtypes = {
    n: "power_in"
    if k in [g, "3V3"]
    else "passive"
    if k == "NC"
    else "input"
    if n in [8, 30]
    else "output"
    if n in [6, 31]
    else "bidirectional"
    for n, k in enumerate(mn, 1)
}
ic(
    M,
    "M",
    [3, 8, None, 5, 22, 23, None, 6, 31, 30, None, 12, 13, 16, 18, 19, 20, 21, None, 26, 27, 4, 7, 9, 10, 15, 17],
    [1, 2, 11, 14, *range(36, 54), 24, 25, 28, 29, 32, 33, 34, 35],
    mn,
    mtypes,
    11,
)
# Fixed pin order, source references in design.md.
ef="TPS259470ARPWR"
L="TLV75733PDYDR"
mon5="TPS3703A5500DSER"
mon3="TPS3703A5330DSER"
mux="SN74LVC1G97DBVR"
buf="SN74LVC1G17DBVR"
drain="SN74LVC1G07DBVR"
H="HOLD"
Z="power_in"
O="open_collector"
ic(ef,"U",[5,1,2,9,8],[6,7,10,3,4],
   "EN/UVLO OVLO AUXOFF FLT IN OUT dVdt GND ILM ITIMER".split(),
   {1:"input",2:"input",3:O,4:O,5:Z,6:"power_out",8:Z},10)
ic(L,"U",[1,3,4],[5,2,6],"IN GND EN NC OUT EP".split(),
   {1:Z,2:Z,3:"input",5:"power_out",6:Z},8)
for name in [mon5,mon3]:
    ic(name,"U",[2,1,6],[4,3,5],"SENSE VDD CT RESET~ GND MR~".split(),
       {1:"input",2:Z,4:O,5:Z,6:"input"},9)
for name in [buf,drain]:
    ic(name,"U",[5,2,1],[0,4,3],"NC A GND Y VCC".split(),
       {2:"input",3:Z,4:O if name==drain else "output",5:Z},7)
ic(mux,"U",[1,3,6],[5,4,2],"B GND A Y VCC C".split(),
   {1:"input",2:Z,3:"input",4:"output",5:Z,6:"input"},7)
ic("B3F", "SW", [4, 2], [3, 1], ["B", "B", "A", "A"], {}, 5)
for key, names, pints in [
    ("Supply", ["5V", "0V"], {1: "power_out", 2: "power_out"}),
    ("Bridge", ["3V3", "RX", "TX", "0V"], {1: "power_out", 2: "input", 3: "output"}),
    ("Expand", ["0", "1", "10", "4", "5", "6", "7", "0V"], {}),
]:
    ic(key, "J", [], list(range(1, len(names) + 1)), names, pints, 4)
P = [("~", "passive", -4, 0), ("~", "passive", 4, 0)]
for kind, d in [
    ("R", rect(2.54, 1.016)),
    ("C", line(-0.508) + line(0.508)),
    (
        "D",
        poly((-1.6, 1.45), (-1.6, -1.45))
        + poly((-1.6, 0), (1.6, 1.45), (1.6, -1.45), (-1.6, 0))
        + poly((0.3, 1.6), (1.7, 3), (1.0, 3))
        + poly((1.45, 1.6), (2.85, 3), (2.15, 3)),
    ),
]:
    types[kind] = (kind, P if kind != "D" else [("K", "passive", -4, 0), ("A", "passive", 4, 0)], d, 4)


# Per-part schematic grid point (sx,sy), PCB origin (x,y), rotation and order code.
def dev(r, k, val, p, ns, sx, sy, x, y, a=0, mpn=None):
    devices[r] = (k, val, p, ns, sx, sy)
    pos[r] = (x, y, a)
    boms[r] = mpn or val
    assert len(types[k][1]) == len(ns)


types["Polar"]=("C",[("+","passive",-4,0),("-","passive",4,0)],line(-0.508)+line(0.508)+poly((-2,1),(-1,1))+poly((-1.5,.5),(-1.5,1.5)),4)
dev("M1",M,M,"MINI1",[
    {3:v,6:"LED",30:"U_RX",31:"U_TX",26:None,27:None}.get(n,None if k=="NC" else k)
    for n,k in enumerate(mn,1)],227,110,23.8,2.85)
dev("U1",ef,ef,"RPW10",["UV","OV",None,None,f,H,"SLEW",g,"ILIM",None],77,56,-9,15)
dev("U2",L,L,"DYD5",[H,g,H,None,v,g],61,135,6.5,19.3)
dev("U3",buf,buf,"DBV5",[None,"TX_F",g,"TX_BUF",v],336,58,36,4.35)
dev("U4",mon5,mon5,"DSE6",[f,H,"CT5","EN",g,None],46,210,-9,29)
dev("U5",mon3,mon3,"DSE6",[v,H,"CT3","EN",g,None],122,210,0,29)
dev("U6",drain,drain,"DBV5",[None,"TX_BUF",g,"BR_RX",v],406,58,43,5.3)
dev("U7",mux,mux,"DBV6",[v,g,"BR_TX","U_RX",v,b],336,108,40,12,180)
for idx,(key,ns,sx,sy,x,y,a) in enumerate([
    ("Supply",[f,g],23,56,-15.5,9,0),
    ("Bridge",[b,"BR_RX","BR_TX",g],406,108,55,3.71,0),
    ("Expand",["IO0","IO1","IO10","IO4","IO5","IO6","IO7",g],349,223,14.9,38,90)],1):
    dev(f"J{idx}",key,["5V IN","3V3 UART","GPIO"][idx-1],f"H{len(ns)}",ns,sx,sy,x,y,a,f"TSW-10{len(ns)}-07-G-S")
for i,(sig,x,sx,sy) in enumerate([("RST_N",6.8,231,249),("IO9",40.8,410,223)],1):
    dev(f"SW{i}","B3F","RESET" if i==1 else "BOOT","B3F",[g,g,sig,sig],sx,sy,x,33.9,0,"B3F-1002-G")
dev("D1","D","RED","LED0603",[g,"AN"],262,200,3.6,5.55,0,"LTST-C190KRKT")
def res(n,value,code,first,second,sx,sy,x,y,a=0,pkg="R0603"):
    dev("R"+str(n),"R",value,pkg,[first,second],sx,sy,x,y,a,"RC"+pkg[1:]+"FR-07"+code+"L")
res(1,"10k","10K",v,"IO2",192,181,11.8,4.75)
res(2,"1k","1K","AN","LED",214,200,7.6,5.55)
res(3,"10k","10K","EN",v,199,230,13.5,7.975,-90)
res(4,"100","100R","EN","RST_N",257,230,15.55,7.975,-90)
res(5,"499","499R","U_TX","TX_F",318,81,32.23,4.32)
res(6,"47k","47K",v,"TX_F",358,81,32.92,2.10,-90)
res(7,"10k","10K","IO8",v,229,181,27,14.1,-90)
res(8,"10k","10K","IO9",v,266,181,30,14.1,-90)
res(9,"560","560R",v,g,130,166,11.5,24)
res(10,"270","270R",f,g,26,98,-15,4,-90,"R1206")
res(11,"26k1","26K1",f,"UV",26,74,-11.35,13.475,-90)
res(12,"10k","10K","UV",g,26,86,-13.05,13.475,90)
res(13,"39k","39K",f,"OV",64,74,-11.35,16.725,90)
res(14,"10k","10K","OV",g,64,86,-13.05,16.725,-90)
res(15,"33k","33K",b,g,319,137,48,14.4)
res(16,"33k","33K","BR_TX",g,361,137,48,10.85)
res(17,"2k2","2K2",b,"BR_RX",405,81,49,4.98,-90)
res(18,"270","270R",f,g,64,98,-12.4,4,-90,"R1206")
res(19,"1k65","1K65","ILIM",g,109,86,-5.65,14)
def cap(n,net,sx,sy,x,y,a=0,size="100n"):
    mpn,pkg={"100n":("GRM188R71H104KA93D","C0603"),
             "10u":("GRM21BR61C106KE15L","C0805"),
             "4n7":("GRM1885C1H472JA01D","C0603")}[size]
    dev("C"+str(n),"C",size,pkg,[net,g],sx,sy,x,y,a,mpn)

cap(1,v,203,41,14,2.375,90)
cap(2,v,251,41,11,2.20,90,"10u")
cap(3,f,134,56,-9.95,10.75,180,"10u")
dev("C4","Polar","470u 6V3","RAD8",[H,g],133,122,-3,22.20,-90,"6SEPC470M")
cap(5,v,128,135,9.85,19.3,-90,"10u")
cap(6,v,336,41,36,1.45,180)
cap(7,v,406,41,43,2.25,180)
cap(8,v,404,137,36,12,180)
cap(9,"SLEW",109,74,-6,16.7,0,"4n7")
cap(10,H,46,227,-11.52,29,90)
cap(11,H,122,227,-2.52,29,90)
cap(12,H,26,135,3.15,19.3,-90,"10u")
for i in range(4):
    cap(13+i,"CT5" if i<2 else "CT3",27+38*i,244,[-11.5,-9,-2.5,0][i],32.3,-90)
for i in range(4):
    cap(17+i,v,22+34*i,154,[11.95,14.05,9.85,11.95][i],[19.3,19.3,12.95,12.95][i],-90,"10u")


def library(key, prefix):
    ref, pins, drawing, h = types[key]
    s = f'(symbol "{prefix}{key}" (pin_names (offset 0.762)) (in_bom yes) (on_board yes) '
    s += (
        prop("Reference", ref, 0, h * 1.27)
        + prop("Value", key, 0, -h * 1.27)
        + prop("Footprint", "", 0, 0, True)
        + prop("Datasheet", "", 0, 0, True)
    )
    s += f'(symbol "{key}_0_1" {drawing}) (symbol "{key}_1_1" '
    for i, (label, t, x, y) in enumerate(pins, 1):
        length = {"R": 2.54, "C": 4.572, "D": 3.48}.get(key, 3.81)
        s += f'(pin {t} line (at {x * 1.27} {y * 1.27} {180 if x > 0 else 0}) (length {length}) (name "{label}" {font()}) (number "{i}" {font(1)}))\n'
    return s + "))"


Path("C3.kicad_sym").write_text(
    "(kicad_symbol_lib (version 20231120) (generator kicad_symbol_editor)\n"
    + "\n".join(library(k, "") for k in types)
    + ")\n"
)
for role, uri in [("sym", "C3.kicad_sym"), ("fp", "C3.pretty")]:
    Path(role + "-lib-table").write_text(
        "("
        + role
        + '_lib_table (version 7) (lib (name "C3")(type "KiCad")(uri "${KIPRJMOD}/'
        + uri
        + '")(options "")(descr "R2 local library")))\n'
    )


def mm(x):
    return round(x * 1.27, 4)


sch = (
    f'(kicad_sch (version 20231120) (generator eeschema) (uuid {root}) (paper "A2") (title_block (title "AiPCB   /   C3 MINI   ·   UART recovery") (rev "R2") (comment 1 "Digital review   /   Common ground   /   No hot plug")) (lib_symbols\n'
    + "\n".join(library(k, "C3:") for k in types)
    + ")\n"
)


def note(txt, x, y, size):
    return f'(text "{txt}" (at {mm(x)} {mm(y)} 0) (effects (font (size {size} {size})) (justify left bottom)) (uuid {ident(txt)}))\n'


for x,y,msg,size in [
 (16,16,"AiPCB   /   C3 MINI      R2      •      DIGITAL REVIEW",3.4),
 (16,30,"01   /   INPUT    +    CONTROLLED START",2.2),
 (16,112,"02   /   3.3 V RAIL    +    HOLDUP",2.2),
 (16,187,"03   /   SUPPLY SUPERVISION    •    WIRED LOW",2.2),
 (183,30,"04   /   N4X    +    ANTENNA",2.2),
 (183,191,"05   /   LED    +    MANUAL RESET",2.2),
 (305,30,"06   /   UART0    •    115200 8N1    /    BRIDGE PIN NAMES",2.1),
 (305,186,"07   /   EXPANSION    +    BOOT",2.2),
 (305,158,"J2 pin 1 senses bridge VIO and biases RX via R17.",1.65),
 (305,166,"3.3 V logic only. Connect ground first. No hot plug.",1.65),
 (16,272,"START     Apply 4.9 to 5.1 V to J1. Wait for AIPCB C3 R2 READY. Leave J3 unloaded.",2),
 (16,282,"RECOVERY     After the rails settle, hold BOOT and pulse RESET low for 50 ms. Hold BOOT through EN release.",2),
 (16,292,"ASSEMBLY     C4 positive to HOLD. U2 exposed pad to ground. Module antenna projects beyond the north edge.",1.85),
 (16,302,"REVIEW ONLY     See power and timing limits before any hardware decision. No manufacturing authorization.",1.85)]:
    sch+=note(msg,x,y,size)
for ref, (sym, val, pkg, pins, x, y) in devices.items():
    h = types[sym][3]
    uid = ident(ref)
    sch += f'(symbol (lib_id "C3:{sym}") (at {mm(x)} {mm(y)} 0) (unit 1) (in_bom yes) (on_board yes) (uuid {uid})'
    sch += (
        prop("Reference", ref, mm(x), mm(y - h))
        + prop("Value", val, mm(x), mm(y + h), sym.startswith("Port"))
        + prop("Footprint", "C3:" + pkg, mm(x), mm(y), True)
        + prop("Datasheet", "", mm(x), mm(y), True)
    )
    sch += "".join(f'(pin "{i}" (uuid {ident(ref + "." + str(i))}))' for i in range(1, len(pins) + 1))
    sch += f'(instances (project "c3" (path "/{root}" (reference "{ref}") (unit 1)))))\n'
    for j, (_, _, ox, oy) in enumerate(types[sym][1]):
        direction = 1 if ox > 0 else -1
        xx, yy = mm(x + ox), mm(y - oy)
        if pins[j] is None:
            sch += f"(no_connect (at {xx} {yy}) (uuid {ident(ref + 'nc' + str(j))}))"
            continue
        end = mm(x + ox + 4 * direction)
        sch += f"(wire (pts (xy {xx} {yy}) (xy {end} {yy})) (stroke (width 0) (type default)) (uuid {ident(ref + 'w' + str(j))}))\n"
        sch += f'(label "{pins[j]}" (at {end} {yy} {0 if direction > 0 else 180}) (effects (font (size 1.27 1.27)) (justify {"left" if direction > 0 else "right"} bottom)) (uuid {ident(ref + "l" + str(j))}))\n'
Path("c3.kicad_sch").write_text(sch + '(sheet_instances (path "/" (page "1"))))\n')
# The PCB receives net names and codes from KiCad, independently of the placement list.
subprocess.run(
    [cli, "sch", "export", "netlist", "--format", "kicadxml", "-o", "c3.xml", "c3.kicad_sch"], check=True
)


# Footprint geometry and board coordinates in mm, positive y points down.
def xy(x, y):
    return f"{118 + x:.5f} {60 + y:.5f}"


def packet(pkg):
    if pkg == "MINI1":
        z = []
        for i in range(11):
            z.append((-5.9, -1.3 + 0.8 * i, 0.8, 0.4))
        for i in range(13):
            z.append((-4.8 + 0.8 * i, 7.6, 0.4, 0.8))
        for i in range(11):
            z.append((5.9, 6.7 - 0.8 * i, 0.8, 0.4))
        for i in range(13):
            z.append((4.8 - 0.8 * i, -2.2, 0.4, 0.8))
        return (
            z
            + [(x, y, 1.45, 1.45) for x in [-1.975, 0, 1.975] for y in [0.725, 2.7, 4.675]]
            + [(x, y, 0.7, 0.7) for x, y in [(5.95, -2.25), (5.95, 7.65), (-5.95, 7.65), (-5.95, -2.25)]]
        )
    if pkg=="RPW10":
        # TI RPW0010A. Last four rectangles complete the corner terminals.
        return [(-.9,-.7,.6,.3),(-.9,-.225,.6,.25),(-.9,.225,.6,.25),(-.9,.7,.6,.3),
                (-.25,0,.3,2.4),(.25,0,.3,2.4),(.9,.7,.6,.3),(.9,.225,.6,.25),
                (.9,-.225,.6,.25),(.9,-.7,.6,.3)]+[(x,y,.25,.65) for x in [-.725,.725] for y in [-.875,.875]]
    if pkg=="DSE6":
        return [(-.55,-.5,.8,.25),(-.6,0,.7,.25),(-.6,.5,.7,.25),
                (.6,.5,.7,.25),(.6,0,.7,.25),(.6,-.5,.7,.25)]
    if pkg=="DYD5":
        return [(-1.2825,y,.865,.6) for y in [-.95,0,.95]]+[(1.2825,y,.865,.6) for y in [.95,-.95]]+[(.207,0,.934,1.7)]
    if pkg in ["DBV5","DBV6"]:
        return [(-1.3,y,1.1,.6) for y in [-.95,0,.95]]+[(1.3,y,1.1,.6) for y in ([.95,-.95] if pkg=="DBV5" else [.95,0,-.95])]
    if pkg=="RAD8":
        return [(-1.75,0,2,2),(1.75,0,2,2)]
    if pkg[0] == "H":
        return [(0, i * 2.54, 1.8, 1.8) for i in range(int(pkg[1:]))]
    if pkg == "B3F":
        return [(x, y, 1.8, 1.8) for y in [2.25, -2.25] for x in [3.25, -3.25]]
    x, w, h = {
        "R1206": (1.55, 1.2, 1.8),
        "R0603": (0.825, 0.8, 0.95),
        "C0603": (0.775, 0.9, 0.95),
        "C0805": (0.95, 1.0, 1.45),
        "LED0603": (0.75, 0.8, 0.8),
    }[pkg]
    return [(-x, 0, w, h), (x, 0, w, h)]


pn = {}
netids = {}
for net in ET.parse("c3.xml").findall("./nets/net"):
    name = net.get("name")
    netids[name.lstrip("/")] = int(net.get("code"))
    for nd in net:
        pn[nd.get("ref") + nd.get("pin").zfill(3)] = name


def key(r, n):
    return r + str(n).zfill(3)


def box(x, y, w, h, l):
    return f'(fp_rect (start {x - w / 2} {y - h / 2}) (end {x + w / 2} {y + h / 2}) (stroke (width 0.05) (type default)) (fill none) (layer "{l}"))\n'


def fp(pkg, r=None):
    lib = not r
    th = pkg[0] == "H" or pkg in ("B3F","RAD8")
    a = 0
    if lib:
        s = f'(footprint "{pkg}" (version 20240108) (generator pcbnew) (layer "F.Cu")'
        r, val = "REF**", pkg
    else:
        sym, val, _, signals, *_ = devices[r]
        x0, y0, a = pos[r]
        s = f'(footprint "C3:{pkg}" (layer "F.Cu") (uuid {ident(r + "pc")}) (at {xy(x0, y0)} {a}) (path "/{ident(r)}") (sheetname "/") (sheetfile "c3.kicad_sch")'
    for field, value, yy in [("Reference", r, 0), ("Value", val, 1.3)]:
        s += f' (property "{field}" "{value}" (at {2.05 if pkg[0] == "H" else 0} {yy} {a}) (layer "F.Fab") {"hide" if yy else ""} (effects (font (size 0.6 0.6) (thickness 0.1))))\n'
    s += ("(attr through_hole)" if th else "(attr smd)") + "\n"
    if pkg[0] == "H":
        y = (int(pkg[1:]) - 1) * 1.27
        s += box(0, y, 3.04, 2 * y + 3.04, "F.CrtYd") + box(0, y, 2.54, 2 * y + 2.54, "F.Fab")
    else:
        w, h, cw, ch = {
            "MINI1": (13.2, 16.6, 13.8, 17.2),
            "RPW10":(2.,2.,2.95,2.95),
            "DSE6":(1.5,1.5,2.45,2.10),
            "DYD5":(1.6,2.9,4.05,3.6),
            "DBV5":(1.6,2.9,4.25,3.6),
            "DBV6":(1.6,2.9,4.25,3.6),
            "R1206":(3.2,1.6,4.8,2.4),
            "RAD8":(8,8,9.1,9.1),
            "B3F": (6, 6, 8.8, 6.8),
            "C0805": (2, 1.25, 3.35, 1.9),
        }.get(pkg, (1.6, 0.8, 2.85, 1.4))
        s += box(0, 0, cw, ch, "F.CrtYd") + box(0, 0, w, h, "F.Fab")
        if pkg == "MINI1":
            s += box(0, -5.6, 13.2, 5.4, "F.Fab")
        dots={"RPW10":(-1.5,-1.42),"DSE6":(-1.22,-1.08),"DYD5":(-1.8,-1.7),
              "DBV5":(-1.95,-1.65),"DBV6":(-1.95,-1.65),"MINI1":(-6.78,-1.3),"LED0603":(-1.55,0)}
        if pkg=="RAD8":
            s+='(fp_circle (center 0 0) (end 4 0) (stroke (width 0.15) (type default)) (fill none) (layer "F.SilkS"))'
            s+='(fp_line (start -3.4 0) (end -2.98 0) (stroke (width 0.15) (type default)) (layer "F.SilkS"))'
            s+='(fp_line (start -3.19 -.21) (end -3.19 .21) (stroke (width 0.15) (type default)) (layer "F.SilkS"))'
        if pkg in dots:
            X,Y=dots[pkg]
            s += f'(fp_circle (center {X} {Y}) (end {X + 0.12} {Y}) (stroke (width 0.12) (type default)) (fill solid) (layer "F.SilkS"))\n'
    for i, (x, y, w, h) in enumerate(packet(pkg), 1):
        n = i if i < 49 else max(49, i - 8)
        if pkg=="RPW10" and i>10: n=[1,4,10,7][i-11]
        shape = "rect"
        dr = ""
        layers = '"F.Cu" "F.Mask" "F.Paste"'
        extra = ""
        if th:
            if n != 1:
                shape = "circle"
            dr = " (drill 1.02)" if pkg[0] == "H" else " (drill 1)"
            layers = '"*.Cu" "*.Mask"'
        if pkg=="DYD5" and i==6:
            shape="custom"; w=h=.2
            extra=" (options (clearance outline) (anchor circle)) (primitives (gr_poly (pts (xy -.467 -.85) (xy .181 -.85) (xy .467 -.275) (xy .467 .275) (xy .181 .85) (xy -.467 .85)) (width 0) (fill yes)))"
        if i == 49:
            shape = "roundrect"
            extra = " (roundrect_rratio 0) (chamfer_ratio 0.4137931) (chamfer top_left)"
        s += f'(pad "{n}" {"thru_hole" if th else "smd"} {shape} (at {x:.5f} {y:.5f} {a}) (size {w} {h}){dr} (layers {layers}){extra}'
        if not lib:
            name = pn[key(r, n)]
            assert signals[n - 1] == name[1:] or not signals[n - 1] and name.startswith("unconnected-")
            s += f' (net {netids[name.lstrip("/")]} "{name}") (pintype "{types[sym][1][n - 1][1]}")'
        s += ")\n"
    return s + ")\n"


Path("C3.pretty").mkdir(exist_ok=True)
for pkg in sorted({d[2] for d in devices.values()}):
    Path("C3.pretty/" + pkg + ".kicad_mod").write_text(fp(pkg))
board = """(kicad_pcb (version 20240108) (generator pcbnew)
 (general (thickness 1.6))
 (paper "A4")
 (title_block (title "AiPCB   /   C3 MINI") (rev "R2"))
 (layers (0 "F.Cu" signal) (1 "In1.Cu" power) (2 "In2.Cu" power) (31 "B.Cu" signal) (34 "B.Paste" user "B.Paste") (35 "F.Paste" user "F.Paste") (36 "B.SilkS" user "B.Silkscreen") (37 "F.SilkS" user "F.Silkscreen") (38 "B.Mask" user "B.Mask") (39 "F.Mask" user "F.Mask") (44 "Edge.Cuts" user) (47 "F.CrtYd" user "F.Courtyard") (49 "F.Fab" user))
 (setup (stackup
(layer "F.SilkS" (type "Top Silk Screen"))
(layer "F.Paste" (type "Top Solder Paste"))
(layer "F.Mask" (type "Top Solder Mask") (thickness 0.01))
(layer "F.Cu" (type "copper") (thickness 0.035))
(layer "dielectric 1" (type "prepreg") (thickness 0.2) (material "FR4"))
(layer "In1.Cu" (type "copper") (thickness 0.018))
(layer "dielectric 2" (type "core") (thickness 1.074) (material "FR4"))
(layer "In2.Cu" (type "copper") (thickness 0.018))
(layer "dielectric 3" (type "prepreg") (thickness 0.2) (material "FR4"))
(layer "B.Cu" (type "copper") (thickness 0.035))
(layer "B.Mask" (type "Bottom Solder Mask") (thickness 0.01))
(layer "B.Paste" (type "Bottom Solder Paste"))
(layer "B.SilkS" (type "Bottom Silk Screen"))
(copper_finish "ENIG") (dielectric_constraints no))
 (pad_to_mask_clearance 0) (aux_axis_origin 100 101) (grid_origin 100 60))
 (net 0 "")
"""
for net, n in netids.items():
    board += f'(net {n} "{"" if net.startswith("unconnected-") else "/"}{net}")\n'
for r, d in devices.items():
    board += fp(d[2], r)
board += '(gr_rect (start 100 60) (end 176 101) (stroke (width 0.05) (type default)) (fill none) (layer "Edge.Cuts"))\n'


def text(s, x, y, h=0.85):
    global board
    board += (
        f'(gr_text "{s}" (at {xy(x, y)}) (layer "F.SilkS") (effects (font (size {h} {h}) (thickness 0.14))))\n'
    )


def pin(r, n):
    x, y, a = pos[r]
    dx, dy = packet(devices[r][2])[n - 1 if n <= 49 else n + 7][:2]
    return (
        round(x + dx * math.cos(math.radians(a)) + dy * math.sin(math.radians(a)), 5),
        round(y + dy * math.cos(math.radians(a)) - dx * math.sin(math.radians(a)), 5),
    )


def route(net, *points, w=0.2, layer="F.Cu"):
    global board
    for a, z in zip(points, points[1:]):
        if a != z:
            board += (
                f'(segment (start {xy(*a)}) (end {xy(*z)}) (width {w}) (layer "{layer}") (net {netids[net]}))\n'
            )


def via(net, pt, *chain, w=0.32):
    global board
    if chain:
        route(net, *chain, pt, w=w)
    board += f'(via (at {xy(*pt)}) (size 0.6) (drill 0.3) (layers "F.Cu" "B.Cu") (net {netids[net]}))\n'
    return pt


def p(n):
    return pin("M1", n)


def u(n):
    return pin("U2", n)


def i(n):
    return pin("U3", n)


def c(n, m=1):
    return pin("C" + str(n), m)


def r(n, m=1):
    return pin("R" + str(n), m)



# Routed segments and through vias, relative to the upper left of the outline.
route(g, p(2), p(1), p(53), p(48), p(36), p(50), w=0.35)
for x in (19.8, 23.8, 27.8):
    via(g, (x, 1.75), (x, 0.65))
for n, pt in [(11, (16.75, 10.5)), (14, (20.6, 11.55)), (51, (30.9, 10.5))]:
    via(g, pt, p(n))
route(g, p(11), p(52), w=0.32)
for y in [3.575, 5.55, 7.525]:
    route(g, (21.825, y), (25.775, y), w=0.5)
for x in [21.825, 23.8, 25.775]:
    route(g, (x, 0.65), (x, 7.525), w=0.4)
for x in (22.8125, 24.7575):
    for y in (4.5625, 6.5375):
        via(g, (x, y), (x, y - 0.9875))
route(v, p(3), (15.65, 3.15), w=0.38)
route(v, (15.65, 3.15), c(1), c(2), w=0.55)
for x in (15.65, 12.55):
    via(v, (x, 3.15))
for n, x in [(1, 15.2), (2, 9.65)]:
    via(g, (x, c(n, 2)[1]), c(n, 2))
route("IO2", p(5), r(1, 2))
via(v, (9.92, 4.75), r(1))
route("LED", p(6), r(2, 2))
route("AN", r(2), pin("D1", 2))
via(g, (1.55, 5.55), pin("D1", 1))
route("EN",p(8),r(4),r(3))
via("EN",(11.75,7.15),r(3))
via(v, (13.5, 10), r(3, 2))
via("RST_N", (15.55, 10), r(4, 2))
route("RST_N", (15.55, 10), (15.55, 26.15), pin("SW1", 3), layer="B.Cu")
for n, k in [(1, "RST_N"), (2, "IO9")]:
    route(k, pin("SW" + str(n), 3), pin("SW" + str(n), 4))

# Input / eFuse and storage
def e(n):
    return pin("U1",n)
j=pin("J1",1)
route(f,j,(-16.75,7.75),(-16.75,3.3),(-15.9,2.45),r(10),r(18),w=.44)
for n in (10,18):
    via(g,(r(n)[0],7.15),r(n,2),w=.44)
route(f,j,(-10.2,9),c(3),(-9,12.25),(-9.25,12.5),(-9.25,13.3),w=.83)
route(f,(-9.25,13.3),e(5),w=.30)
via(g,(-12.28,10.75),c(3,2),w=.5)
route(f,(-9.25,12.5),(-9.4,12.65),r(11))
route("UV",e(1),r(11,2),r(12))
route("OV",e(2),(-10.36,14.775),r(13,2),r(14))
via(g,(-14.25,12.65),r(12,2))
via(g,(-14.25,17.55),r(14,2))
route(f,j,(-16.95,10.45),(-16.95,18.2),(-16.3,18.85),(-12.65,18.85),r(13),w=.33)
route("ILIM",e(9),(-7.55,14.775),r(19))
via(g,(-3.6,14),r(19,2))
via(g,(-7.18,15.225),e(8),w=.18)
route("SLEW",e(7),(-7.775,15.7),c(9))
via(g,(-4,16.7),c(9,2))
route(H,e(6),(-8.75,17.05),w=.3)
route(H,(-8.75,17.05),(-8.75,19.45),(-7.75,20.45),c(4),(-.9,18.35),c(12),w=1)
route(H,c(12),u(1),w=.6)
route(H,u(1),(4.55,18.35),(4.24,18.66),(4.24,19.94),(4.55,20.25),u(3))
via(g,(3.15,21.6),c(12,2),w=.47)
route(g,u(2),(6.5,19.3),w=.5)
for y in (17.95,20.65):
    via(g,(6.5,y),(6.5,19.3),w=.55)
route(v,u(5),c(5),c(17),c(18),w=.6)
route(v,c(19),c(20),w=.65)
for n in (5,17,18,19,20):
    x,y=c(n)
    via(v,(x,y-1.32),c(n),w=.5)
    via(g,(x,c(n,2)[1]+1.32),c(n,2),w=.5)
via(v,(9.45,24),r(9))
via(g,(13.55,24),r(9,2))

# Supervisors
via(H,(-7.75,20.45))
route(f,(-16.3,18.85),(-16.3,23.5),(-13.65,26.15),(-10.15,26.15),(-9.55,27.75),pin("U4",1))
via(v,(-.55,27.25),pin("U5",1),w=.22)
route("EN",(11.75,7.15),(8,10.9),(8,24.2),(1.65,30.55),(-7.35,30.55),layer="B.Cu")
for x,key,k in [(-9,"CT5",0),(0,"CT3",1)]:
    ref="U"+str(k+4)
    route(H,pin(ref,2),(x-1.745,29),c(10+k),w=.23)
    via(g,(x-2.52,27.0),c(10+k,2))
    via(H,(x-3.7,29.775),c(10+k))
    route(H,(x-3.7,29.775),(x-3.7,26.8),(-7.75,26.8-abs(x-3.7+7.75)),(-7.75,20.45),layer="B.Cu")
    route(key,pin(ref,3),(x-.6,30.925),c(14+2*k),c(13+2*k))
    for n in (13+2*k,14+2*k):
        via(g,(c(n)[0],34.27),c(n,2))
    via(g,(x+1.65,28.55),pin(ref,5),(x+1.2,29),w=.19)
    via("EN",(x+1.65,30.55),pin(ref,4),(x+1.1,29.5),w=.19)

# UART, logic supplied by V33. J2 labels refer to bridge pins.
def od(n):
    return pin("U6",n)
def muxpin(n):
    return pin("U7",n)
def uart(n):
    return pin("J2",n)
route("U_TX",p(31),r(5))
route("TX_F",r(5,2),i(2))
route("TX_F",r(6,2),r(5,2))
via(v,(31.78,1.275),r(6))
route("TX_BUF",i(4),od(2))
for k,fn in [(6,i),(7,od)]:
    route(v,fn(5),(fn(5)[0],c(k)[1]+.525),c(k),w=.33)
    via(v,(c(k)[0]+1.2,c(k)[1]),c(k))
    via(g,(c(k)[0]-1.2,c(k)[1]),c(k,2))
    via(g,(fn(3)[0],fn(3)[1]+1),fn(3))
route("BR_RX",od(4),(48.555,6.25),r(17,2),(49.445,6.25),uart(2))
route(b,uart(1),(49.445,3.71),r(17))
via(b,(46,14.4),r(15))
route(b,uart(1),(52.7,3.71),(46,10.41),(46,14.4),layer="B.Cu")
route(b,muxpin(6),(38.7,14.15),(38.95,14.4),(46,14.4))
route("U_RX",p(30),(30.52,5.15),(31.55,6.18),(31.55,9.45),(33.15,11.05),muxpin(4))
route(v,muxpin(5),c(8),w=.32)
via(v,(36.775,13.25),c(8))
via(g,(35.225,13.25),c(8,2))
via(v,(42.65,13.3),muxpin(1),(42.3,12.95))
via(g,(42.65,12),muxpin(2))
route("BR_TX",muxpin(3),(46.975,11.05),r(16),(49.235,8.79),uart(3))
for n in (15,16):
    via(g,(50.05,r(n)[1]),r(n,2))
route("IO8", p(22), r(7))
via(v, (27, 16.15), r(7, 2))
route("IO9", p(23), (27.8, 11.075), r(8), (31.3, 13.275), (37.55, 19.525), pin("SW2", 4))
via(v, (30, 16.15), r(8, 2))
for jj, n in enumerate([12, 13, 16, 18, 19, 20, 21], 1):
    a = p(n)
    z = pin("J3", jj)
    y = 18.5 + min(jj - 1, 7 - jj) * 1.7
    route(devices["M1"][3][n - 1], a, (a[0], y), (z[0], y + abs(z[0] - a[0])), z)
text("AiPCB", 25, 28.7, 1.55)
text("C3 MINI   /   R2", 25, 31, 1)
text("RST", 6.8, 28.9, 1.15)
text("BOOT", 40.8, 28.9, 1.15)
text("5V",-13.05,8.02)
text("G",-13.05,11.3)
text("LED",3.6,3.9)
for jj,s in enumerate(("VIO","RX","TX","G"),1):
    text(s,52.05,uart(jj)[1])
text("J2  /  BRIDGE",50,17.4)
text("3V3 ONLY",50,19.25)
for jj,s in enumerate(("0","1","10","4","5","6","7","G"),1):
    text(s,pin("J3",jj)[0],35.5)
text("J3   GPIO   /   3V3",23.8,33.7)
text("J1   DC IN",-12,22.6)
text("GND FIRST",-12,24.15,.8)
text("HOLD",-3,16.25)
text("DIGITAL REVIEW",47,25,.9)

for net, layer in [(g, "In1.Cu"), (v, "In2.Cu"), (g, "B.Cu")]:
    board += f'''(zone (net {netids[net]}) (net_name "/{net}") (layer "{layer}") (hatch edge 0.5)
 (connect_pads yes (clearance 0.2)) (min_thickness 0.2)
 (fill yes (thermal_gap 0.25) (thermal_bridge_width 0.3))
 (polygon (pts (xy 100.4 60.4) (xy 175.6 60.4) (xy 175.6 100.6) (xy 100.4 100.6))))\n'''
Path("c3.kicad_pcb").write_text(board + ")\n")
with open("../bom.csv", "w") as fcsv:
    out = csv.writer(fcsv, lineterminator="\n")
    out.writerow(["Ref", "Value", "Part", "Package", "Qty", "Assembly"])
    for ref, part in boms.items():
        out.writerow([ref, devices[ref][1], part, devices[ref][2], 1, "THT" if ref[0] in "JS" or ref=="C4" else "SMD"])
# Repour and save in KiCad's native format. Use export.sh to produce all reports again.
subprocess.run(
    [
        cli,
        "pcb",
        "drc",
        "--refill-zones",
        "--save-board",
        "--schematic-parity",
        "--severity-all",
        "--exit-code-violations",
        "-o",
        "../first-drc.txt",
        "c3.kicad_pcb",
    ],
    check=True,
)
subprocess.run(["sh", output / "export.sh"], check=True, cwd=output)
