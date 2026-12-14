"""E3 partial schematic only. Adapted from the project's R1 drawing primitives."""
import os, sys, uuid, subprocess
from pathlib import Path
if not __debug__ or len(sys.argv)!=2:raise SystemExit('sheet.py NEW_DIRECTORY')
cli=os.environ.get('KICAD_CLI','kicad-cli')
dest=Path(sys.argv[1])
dest.mkdir()
os.chdir(dest)
def ident(s):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "AiPCB/c3-e3/" + s))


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



def add(r,k,x,y,nets,val=None):
    labels=nets.split()
    assert r not in devices and len(types[k][1])==len(labels)
    devices[r]=(k,val or k,None,[None if n=='-' else n for n in labels],x,y)
def part(r,k,x,y,pins,nets,left,right,signals=None,w=9):
    ic(k,r.rstrip('0123456789'),left,right,pins.split(),signals,w)
    add(r,k,x,y,nets)
I,O,A,Z='input','output','open_collector','power_in'
part('U2','TPS7A8300ARGRR',115,48,
    'OUT SNS FB PG 50m 100m 200m GND 400m 800m 1600m BIAS NRSS EN IN IN IN GND OUT OUT EP',
    'V33 V33 FB - - GND - GND - GND GND - SOFT HOLD HOLD HOLD HOLD GND V33 V33 GND',
    [15,16,17,14,13,12,0,8,18,21],[1,19,20,2,3,4,5,6,7,9,10,11],
    {1:'power_out',2:I,4:A,8:Z,14:I,15:Z,16:Z,17:Z,18:Z,21:Z},10)
part('U4','TPS3703A5500DSER',51,123,'SENSE VDD CT RESET~ GND MR~',
     'VIN5 HOLD DELAY EN GND EXT_OK',[2,1,6],[4,3,5],{1:I,2:Z,4:A,5:Z,6:I})
part('U5','REF3425IDBVR',51,86,'GND_F GND_S EN IN OUT_S OUT_F',
     'GND GND HOLD HOLD REF REF',[4,3,1],[6,5,2],{1:Z,2:I,3:I,4:Z,5:I,6:O})
part('U6','TLV3601DBVR',145,86,'OUT VEE IN+ IN- VCC',
     'FAST_OK GND SCALED REF HOLD',[5,3,4],[1,0,2],{1:O,2:Z,3:I,4:I,5:Z})
def logic(r,x,y,nets,open_drain=True):
    key='SN74LVC1G07DBVR' if open_drain else 'SN74LVC1G17DBVR'
    if key not in types:
        ic(key,'U',[5,2,1],[0,4,3],['NC','A','GND','Y','VCC'],{2:I,3:Z,4:A if open_drain else O,5:Z},6)
    add(r,key,x,y,nets)
logic('U7',209,86,'- FAST_OK GND EN V33')
logic('U10',116,123,'- FAST_OK GND DIS V33')
logic('U11',211,123,'- MEM GND EXT_OK HOLD',False)
logic('U12',271,123,'- EXT_OK GND EN V33')
part('U8','SN74LVC1G97DBVR',129,167,'B GND A Y VCC C',
    'V33 GND BR_TX U_RX V33 BR_VIO',[1,3,6],[5,4,2],{1:I,2:Z,3:I,4:O,5:Z,6:I},7)
logic('U9',198,168,'- TX_F GND BR_RX V33')
ic('Supply','J',[],[1,2],['5V','0V'],{1:'power_out',2:'power_out'},5)
add('J1','Supply',26,33,'VIN5 GND','5V IN')
ic('Bridge','J',[],[1,2,3,4],['VIO','RX','TX','0V'],{1:O,2:I,3:O},6)
add('J2','Bridge',33,168,'BR_VIO BR_RX BR_TX GND','UART 3V3')
ic('Boundary','X',[1,2,3,4,5],[],['V33','0V','EN','RXD','TXD'],{1:Z,2:Z,3:I,4:I,5:O},6)
add('X1','Boundary',283,168,'V33 GND EN U_RX U_TX','C3 interface')
ic('Switch','SW',[4,2],[3,1],['B','B','A','A'],{},5)
add('SW1','Switch',295,85,'GND GND KEY KEY','RESET')
ic('Schottky','D',[2],[1],['K','A'],{1:'power_out'},4)
add('D2','Schottky',66,33,'HOLD VIN5','STPS2L25U')
P = [("~", "passive", -4, 0), ("~", "passive", 4, 0)]
for kind, d in [
    ("R", rect(2.54, 1.016)),
    ("C", line(-0.508) + line(0.508)),
]:
    types[kind]=(kind,P,d,4)
def rc(num,val,hi,lo,x,y):
    kind='R' if num.startswith('R') else 'C'
    add(num,kind,x,y,hi+' '+lo,val)
rc('R5','499','U_TX','TX_F',242,165)
rc('R17','47k','V33','TX_F',242,181)
rc('RA1','2k2','BR_VIO','BR_RX',36,185)
for i,(x,y) in enumerate([(25,46),(65,46),(25,58),(65,58)],1):
    rc('C'+str(i),'10u' if i<4 else '330u','HOLD','GND',x,y)
for j in range(6):
    rc('C'+str(5+j),'10u','V33','GND',164+43*(j%3),32+(j//3)*12)
for r,v,a,b,x,y in [
 ('R10','130','VIN5','GND',25,70),('C11','100n','SOFT','GND',65,70),
 ('C23','10n','FB','V33',164,56),('R9','560','V33','GND',207,56),
 ('C18','100n','V33','GND',250,56),('C19','100n','V33','GND',293,56),
 ('C12','1u','REF','GND',57,101),('C15','100n','HOLD','GND',25,96),
 ('R11','261','V33','SCALED',97,81),('R12','1k','SCALED','GND',97,93),
 ('C16','100n','HOLD','GND',145,101),('C20','100n','V33','GND',209,101),
 ('R3','4k7','V33','EN',254,81),('R4','100','EN','KEY',254,94),
 ('C13','100n','DELAY','GND',29,137),('C14','100n','DELAY','GND',69,137),
 ('C17','100n','HOLD','GND',25,113),('C21','100n','V33','GND',116,139),
 ('R15','33k','HOLD','MEM',163,112),('R16','680','MEM','DIS',163,124),
 ('C24','220p','MEM','GND',163,136),('C25','100n','HOLD','GND',211,139),
 ('C26','100n','V33','GND',271,139),('R13','33k','BR_VIO','GND',80,161),
 ('R14','33k','BR_TX','GND',80,174),('C22','100n','V33','GND',129,184)]:
    rc(r,v,a,b,x,y)
def number(key,i):
    return 'EP' if key=='TPS7A8300ARGRR' and i==21 else str(i)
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
        s += f'(pin {t} line (at {x * 1.27} {y * 1.27} {180 if x > 0 else 0}) (length {length}) (name "{label}" {font()}) (number "{number(key,i)}" {font(1)}))\n'
    return s + "))"


Path("Control.kicad_sym").write_text(
    "(kicad_symbol_lib (version 20231120) (generator kicad_symbol_editor)\n"
    + "\n".join(library(k, "") for k in types)
    + ")\n"
)
Path("sym-lib-table").write_text('(sym_lib_table (version 7) (lib (name "Control")(type "KiCad")(uri "${KIPRJMOD}/Control.kicad_sym")(options "")(descr "E3")))')
def mm(x):
    return round(x * 1.27, 4)


sch = (
    f'(kicad_sch (version 20231120) (generator eeschema) (uuid {root}) (paper "A3") (title_block (title "AiPCB   /   C3 MINI   ·   Power and UART study") (rev "E3") (comment 1 "Partial study only   /   No PCB release")) (lib_symbols\n'
    + "\n".join(library(k, "Control:") for k in types)
    + ")\n"
)


def note(txt, x, y, size):
    return f'(text "{txt}" (at {mm(x)} {mm(y)} 0) (effects (font (size {size} {size})) (justify left bottom)) (uuid {ident(txt)}))\n'



for x,y,label,scale in [
 (14,13,'AiPCB    /    C3     •     E3      /      POWER, RESET AND UART STUDY',3.3),
 (14,22,'01   /   5 V PROTECTION',1.8),(94,19,'02   /   3.3 V LDO',1.8),
 (151,21,'MLCC BANK    /    C5 – C10    •    25 µF effective minimum',1.8),
 (276,31,'C4    /    POSITIVE = HOLD',1.4),(276,38,'R10   /    0.5 W or greater',1.4),
 (276,45,'EP    /    GROUND RETURN',1.4),
 (156,69,'03   /   FAST UNDERVOLTAGE     •     2.500 V reference     /     3.1525 V nominal trip',1.8),
 (39,109,'04   /   INPUT WINDOW AND RELEASE TIMER',1.6),(193,109,'05   /   SHORT PULSE EXTENSION',1.6),
 (16,150,'06   /   UART    •    J2 pin names follow the bridge',1.9),
 (181,150,'07   /   BOARD INTERFACE    •    X1 is a logical boundary',1.8),
 (19,195,'BRIDGE     Fit RA1 2.2 kΩ from BR_RX to the bridge VIO on the adapter. Common ground first. No onboard bridge supply.',1.65),
 (19,202,'INPUT       R11 and R12 require matched limits. R16 limits C24 discharge. Verify the CT residual voltage on each restart.',1.65),
 (19,209,'SCOPE      Candidate only. Keep the antenna, straps, status LED and firmware on the R1 baseline. No manufacturing release.',1.65)]:
    sch+=note(label,x,y,scale)
for ref, (sym, val, pkg, pins, x, y) in devices.items():
    h = types[sym][3]
    uid = ident(ref)
    included="no" if ref in ("X1","RA1") else "yes"
    sch += f'(symbol (lib_id "Control:{sym}") (at {mm(x)} {mm(y)} 0) (unit 1) (in_bom {included}) (on_board {included}) (uuid {uid})'
    sch += (
        prop("Reference", ref, mm(x), mm(y - h))
        + prop("Value", val, mm(x), mm(y + h), sym.startswith("Port"))
        + prop("Footprint", "", mm(x), mm(y), True)
        + prop("Datasheet", "", mm(x), mm(y), True)
    )
    sch += "".join(f'(pin "{number(sym,i)}" (uuid {ident(ref + "." + str(i))}))' for i in range(1, len(pins) + 1))
    sch += f'(instances (project "control" (path "/{root}" (reference "{ref}") (unit 1)))))\n'
    for j, (_, _, ox, oy) in enumerate(types[sym][1]):
        direction = 1 if ox > 0 else -1
        xx, yy = mm(x + ox), mm(y - oy)
        if pins[j] is None:
            sch += f"(no_connect (at {xx} {yy}) (uuid {ident(ref + 'nc' + str(j))}))"
            continue
        end = mm(x + ox + 4 * direction)
        sch += f"(wire (pts (xy {xx} {yy}) (xy {end} {yy})) (stroke (width 0) (type default)) (uuid {ident(ref + 'w' + str(j))}))\n"
        sch += f'(label "{pins[j]}" (at {end} {yy} {0 if direction > 0 else 180}) (effects (font (size 1.27 1.27)) (justify {"left" if direction > 0 else "right"} bottom)) (uuid {ident(ref + "l" + str(j))}))\n'
Path("control.kicad_sch").write_text(sch + '(sheet_instances (path "/" (page "1"))))\n')

Path("control.kicad_pro").write_text('{"meta":{"filename":"control.kicad_pro","version":1}}\n')
for cmd in [['export','netlist','--format','kicadxml','-o','control.xml'],['export','pdf','--exclude-pdf-property-popups','--exclude-pdf-hierarchical-links','--exclude-pdf-metadata','-o','control.pdf'],['erc','--exit-code-violations','-o','erc.rpt']]:
    subprocess.run([cli,'sch',*cmd,'control.kicad_sch'],check=True)

xml=Path("control.xml")
xml.write_text(xml.read_text().replace(str(Path("control.kicad_sch").resolve()),'control.kicad_sch').replace(str(Path("Control.kicad_sym").resolve()),'Control.kicad_sym'))
# Remove KiCad's embedded document-level JavaScript from the public vector preview.
native=Path('control.pdf')
native.rename('native.pdf')
subprocess.run(['pdftocairo','-pdf','native.pdf',str(native)],check=True)
assert not subprocess.check_output(['pdfinfo','-js',str(native)]).strip()
assert b'file:' not in native.read_bytes()
Path('native.pdf').unlink()
