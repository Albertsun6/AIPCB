"""Rebuild the exact C3 R1 layout recipe in a new directory. Never edits the input CAD."""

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
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "AiPCB/c3-r1/" + s))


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
b = "VBR"
M = "ESP32-C3-MINI-1-N4X"
L = "TLV76733DGNR"
I = "ISO6721RBDR"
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
ic(
    L,
    "U",
    [8, 5, 7, 3, None],
    [1, 2, 4, 6, 9],
    ["OUT", "SNS", "NC", g, "EN", g, "NC", "IN", "EP"],
    {1: "power_out", 2: "input", 4: "power_in", 5: "input", 6: "power_in", 8: "power_in", 9: "power_in"},
    8,
)
ic(
    I,
    "U",
    [1, 2, 3, 4],
    [8, 7, 6, 5],
    ["VCC1", "INA", "OUTB", "GND1", "GND2", "INB", "OUTA", "VCC2"],
    {
        1: "power_in",
        2: "input",
        3: "output",
        4: "power_in",
        5: "power_in",
        6: "input",
        7: "output",
        8: "power_in",
    },
    9,
)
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


dev(
    "M1",
    M,
    M,
    "MINI1",
    [
        {3: v, 6: "LED", 30: "U_RX", 31: "U_TX", 26: None, 27: None}.get(n, None if k == "NC" else k)
        for n, k in enumerate(mn, 1)
    ],
    153,
    102,
    23.8,
    2.88,
)
dev("U2", L, L, "DGN8", [v, v, None, g, f, g, None, f, g], 55, 45, 9, 20, 180)
dev("U3", I, I, "SO8", [v, "TX_F", "U_RX", g, g, "BR_TX", "BR_RX", b], 246, 45, 37.7, 5.9)
for idx, (key, ns, sx, sy, x, y, a) in enumerate(
    [
        ("Supply", [f, g], 24, 45, 2, 20.975, 0),
        ("Bridge", [b, "BR_RX", "BR_TX", g], 289, 45, 45.4, 3.45, 0),
        ("Expand", ["IO0", "IO1", "IO10", "IO4", "IO5", "IO6", "IO7", g], 214, 145, 14.9, 38, 90),
    ],
    1,
):
    dev(
        f"J{idx}",
        key,
        ["5V IN", "3V3 UART", "GPIO"][idx - 1],
        f"H{len(ns)}",
        ns,
        sx,
        sy,
        x,
        y,
        a,
        f"TSW-10{len(ns)}-07-G-S",
    )
for i, (sig, x, y) in enumerate([("RST_N", 6.8, 33.9), ("IO9", 40.8, 33.9)], 1):
    dev(
        f"SW{i}",
        "B3F",
        "RESET" if i == 1 else "BOOT",
        "B3F",
        [g, g, sig, sig],
        68 if i == 1 else 279,
        143,
        x,
        y,
        0,
        "B3F-1002-G",
    )
for i, (u, x, y, a, sx, sy) in enumerate(
    [
        ("100n", 14, 2.385, 90, 98, 42),
        ("10u", 11, 2.21, 90, 98, 54),
        ("1u", 11.5, 7.975, -90, 32, 143),
        ("10u", 4.75, 21.925, -90, 29, 68),
        ("10u", 13.25, 21.925, -90, 63, 68),
        ("100n", 35, 2.1, 0, 215, 68),
        ("100n", 40.4, 2.1, 180, 260, 68),
    ],
    1,
):
    part = {"100n": "GRM188R71H104KA93D", "10u": "GRM21BR61C106KE15L", "1u": "GRM188R71C105KA12D"}[u]
    dev(
        "C" + str(i),
        "C",
        u,
        "C0805" if u == "10u" else "C0603",
        [{3: "EN", 4: f, 7: b}.get(i, v), g],
        sx,
        sy,
        x,
        y,
        a,
        part,
    )
for i, (u, l, r, x, y, a, sx, sy) in enumerate(
    [
        ("10k", v, "IO2", 11.8, 4.78, 0, 32, 88),
        ("1k", "AN", "LED", 7.6, 5.58, 0, 213, 100),
        ("10k", "EN", v, 13.5, 8.025, -90, 32, 125),
        ("100", "EN", "RST_N", 15.55, 8.025, -90, 69, 125),
        ("499", "U_TX", "TX_F", 32.23, 4.35, 0, 211, 44),
        ("47k", b, "BR_TX", 41.25, 11.25, 0, 288, 69),
        ("10k", "IO8", v, 27, 14.1, -90, 64, 88),
        ("10k", "IO9", v, 30, 14.1, -90, 96, 88),
        ("2k7", v, g, 8, 26.3, 0, 97, 68),
    ],
    1,
):
    dev(
        "R" + str(i),
        "R",
        u,
        "R0603",
        [l, r],
        sx,
        sy,
        x,
        y,
        a,
        "RC0603FR-07"
        + {"10k": "10K", "1k": "1K", "100": "100R", "499": "499R", "47k": "47K", "2k7": "2K7"}[u]
        + "L",
    )
dev("D1", "D", "RED", "LED0603", [g, "AN"], 253, 100, 3.6, 5.58, 0, "LTST-C190KRKT")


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
        + '")(options "")(descr "R1 local library")))\n'
    )


def mm(x):
    return round(x * 1.27, 4)


sch = (
    f'(kicad_sch (version 20231120) (generator eeschema) (uuid {root}) (paper "A3") (title_block (title "AiPCB   /   C3 MINI   ·   UART recovery") (rev "R1") (comment 1 "Digital review   /   Common ground   /   No hot plug")) (lib_symbols\n'
    + "\n".join(library(k, "C3:") for k in types)
    + ")\n"
)


def note(txt, x, y, size):
    return f'(text "{txt}" (at {mm(x)} {mm(y)} 0) (effects (font (size {size} {size})) (justify left bottom)) (uuid {ident(txt)}))\n'


for x, y, s, z in [
    (17, 19, "AiPCB     /     C3 MINI      +      R1      /      FLASH   •   UART   •   RECOVERY", 3.5),
    (17, 29, "01    /    INPUT    4.9 – 5.1 V   +   3.3 V REGULATION", 2),
    (127, 29, "02    /    RADIO    +    FLASH", 2),
    (195, 29, "03    /    UART0      115200 8N1    ·    BRIDGE PIN NAMES", 2),
    (17, 80, "04    /    STRAPS      SPI 111    ·    DOWNLOAD 110    (2, 8, 9)", 2),
    (17, 115, "05    /    RESET     10 ms nominal", 2),
    (195, 86, "06    /    USER LED     HIGH = ON", 2),
    (195, 117, "07    /    EXPANSION    3V3 ONLY     +    BOOT", 2),
    (18, 181, "START     Leave J3 open. Apply 5 V to J1. Wait for READY. Use PING and ECHO over J2.", 1.9),
    (18, 189, "RECOVER     Hold BOOT, press RESET for 50 ms, release RESET, wait 100 ms, release BOOT.", 1.9),
    (
        18,
        197,
        "BRIDGE     Connect all pins before power. VBR and both UART lines must belong to the same 3.3 V domain. Common ground.",
        1.7,
    ),
    (
        18,
        205,
        "ANTENNA     Module projects beyond north edge. Keep enclosure metal and cabling away from the antenna.",
        1.7,
    ),
]:
    sch += note(s, x, y, z)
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
    return f"{100 + x:.5f} {60 + y:.5f}"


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
    if pkg in ["DGN8", "SO8"]:
        x, step, w, h = (2.2, 0.65, 1.4, 0.45) if pkg == "DGN8" else (2.705, 1.27, 1.55, 0.61)
        return [
            (k * x, y * step, w, h)
            for k in [-1, 1]
            for y in ([-1.5, -0.5, 0.5, 1.5] if k < 0 else [1.5, 0.5, -0.5, -1.5])
        ] + ([(0, 0, 1.57, 1.89)] if pkg == "DGN8" else [])
    if pkg[0] == "H":
        return [(0, i * 2.54, 1.8, 1.8) for i in range(int(pkg[1:]))]
    if pkg == "B3F":
        return [(x, y, 1.8, 1.8) for y in [2.25, -2.25] for x in [3.25, -3.25]]
    x, w, h = {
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
    th = pkg[0] == "H" or pkg == "B3F"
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
            "DGN8": (3, 3, 6.25, 3.6),
            "SO8": (3.9, 4.9, 7.5, 5.5),
            "B3F": (6, 6, 8.8, 6.8),
            "C0805": (2, 1.25, 3.35, 1.9),
        }.get(pkg, (1.6, 0.8, 2.85, 1.4))
        s += box(0, 0, cw, ch, "F.CrtYd") + box(0, 0, w, h, "F.Fab")
        if pkg == "MINI1":
            s += box(0, -5.6, 13.2, 5.4, "F.Fab")
        if pkg in ("DGN8", "SO8", "MINI1", "LED0603"):
            X, Y = {"DGN8": (-2.2, -1.65), "SO8": (-3.65, -1.905), "MINI1": (-6.78, -1.3), "LED0603": (-1.55, 0)}[
                pkg
            ]
            s += f'(fp_circle (center {X} {Y}) (end {X + 0.12} {Y}) (stroke (width 0.12) (type default)) (fill solid) (layer "F.SilkS"))\n'
    for i, (x, y, w, h) in enumerate(packet(pkg), 1):
        n = i if i < 49 else max(49, i - 8)
        shape = "rect"
        dr = ""
        layers = '"F.Cu" "F.Mask" "F.Paste"'
        extra = ""
        if th:
            if n != 1:
                shape = "circle"
            dr = " (drill 1.02)" if pkg[0] == "H" else " (drill 1)"
            layers = '"*.Cu" "*.Mask"'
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
 (title_block (title "AiPCB   /   C3 MINI") (rev "R1"))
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
board += '(gr_rect (start 100 60) (end 148 101) (stroke (width 0.05) (type default)) (fill none) (layer "Edge.Cuts"))\n'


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
    via(g, (x, 1.78), (x, 0.68))
for n, pt in [(11, (16.75, 10.53)), (14, (20.6, 11.55)), (51, (30.9, 10.53))]:
    via(g, pt, p(n))
route(g, p(11), p(52), w=0.32)
for y in [3.605, 5.58, 7.555]:
    route(g, (21.825, y), (25.775, y), w=0.5)
for x in [21.825, 23.8, 25.775]:
    route(g, (x, 0.68), (x, 7.555), w=0.4)
for x in (22.8125, 24.7875):
    for y in (4.5925, 6.5675):
        via(g, (x, y), (x, y - 0.9875))
route(v, p(3), (15.65, 3.18), w=0.38)
route(v, (15.65, 3.18), c(1), c(2), w=0.55)
for x in (15.65, 12.55):
    via(v, (x, 3.18))
for n, x in [(1, 15.2), (2, 9.65)]:
    via(g, (x, c(n, 2)[1]), c(n, 2))
route("IO2", p(5), r(1, 2))
via(v, (9.92, 4.78), r(1))
route("LED", p(6), r(2, 2))
route("AN", r(2), pin("D1", 2))
via(g, (1.55, 5.58), pin("D1", 1))
route("EN", p(8), r(4), r(3), c(3))
via(g, (11.5, 10), c(3, 2))
via(v, (13.5, 10), r(3, 2))
via("RST_N", (15.55, 10), r(4, 2))
route("RST_N", (15.55, 10), (15.55, 26.15), pin("SW1", 3), layer="B.Cu")
for n, k in [(1, "RST_N"), (2, "IO9")]:
    route(k, pin("SW" + str(n), 3), pin("SW" + str(n), 4))
route(f, pin("J1", 1), c(4), (5.5, 20.975), w=0.72)
route(f, (5.5, 20.975), u(8), w=0.42)
route(f, (5.5, 20.975), (5.5, 19.025), u(5), w=0.26)
route(v, u(1), c(5), w=0.43)
route(v, u(2), (12.025, 20.325), (12.675, 20.975))
for x in (13.25, 14.6):
    via(v, (x, 19.6), (13.25, 20.975), (x, 20.975), w=0.54)
for n in (4, 5):
    via(g, (c(n, 2)[0], 24.18), c(n, 2), w=0.5)
for x in (8.4, 9.6):
    for y in (18.55, 21.45):
        via(g, (x, y), (x, 20), w=0.57)
route(g, u(4), (10.42, 19.025), (9.6, 19.845), w=0.36)
route(g, u(6), (8.4, 19.675), w=0.36)
via(v, (6.05, 26.3), r(9))
via(g, (9.95, 26.3), r(9, 2))
route("U_TX", p(31), r(5))
route("TX_F", r(5, 2), (33.32, 4.35), (34.235, 5.265), i(2))
route("U_RX", p(30), (30.52, 5.18), (31.875, 6.535), i(3))
route(v, i(1), (34.995, 2.87), c(6), w=0.32)
via(v, (33, 2.1), c(6))
via(g, (36.96, 2.1), c(6, 2))
route(b, i(8), (40.405, 2.87), c(7), w=0.32)
via(g, (38.45, 2.1), c(7, 2))
route(b, i(8), (42.7, 3.995), (43.245, 3.45), pin("J2", 1), w=0.35)
via(b, (39.35, 11.25), r(6))
route(b, pin("J2", 1), (43.275, 3.45), (39.35, 7.375), (39.35, 11.25), w=0.3, layer="B.Cu")
route("BR_RX", i(7), (42.75, 5.265), (43.475, 5.99), pin("J2", 2))
route("BR_TX", i(6), (42.1, 6.535), (44.095, 8.53), pin("J2", 3))
route("BR_TX", r(6, 2), (42.075, 6.535))
for n in (4, 5):
    via(g, (i(n)[0], 9), i(n))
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
text("C3 MINI   /   R1", 25, 31, 1)
text("RST", 6.8, 28.9, 1.15)
text("BOOT", 40.8, 28.9, 1.15)
text("5V", 2, 18.65)
text("G", 2, 25.6)
text("LED", 3.6, 3.9)
for jj, s in enumerate(("V", "RX", "TX", "G"), 1):
    text(s, 43.35, pin("J2", jj)[1])
text("J2   /   BRIDGE", 41.8, 13.35)
text("3V3 ONLY", 41.8, 15.15)
for jj, s in enumerate(("0", "1", "10", "4", "5", "6", "7", "G"), 1):
    text(s, pin("J3", jj)[0], 35.5)
text("J3   GPIO   /   3V3", 23.8, 33.7)
text("J1   /   DC", 5, 15.75)
text("GND FIRST", 5, 17.15, 0.8)

for net, layer in [(g, "In1.Cu"), (v, "In2.Cu"), (g, "B.Cu")]:
    board += f'''(zone (net {netids[net]}) (net_name "/{net}") (layer "{layer}") (hatch edge 0.5)
 (connect_pads yes (clearance 0.2)) (min_thickness 0.2)
 (fill yes (thermal_gap 0.25) (thermal_bridge_width 0.3))
 (polygon (pts (xy 100.4 60.4) (xy 147.6 60.4) (xy 147.6 100.6) (xy 100.4 100.6))))\n'''
Path("c3.kicad_pcb").write_text(board + ")\n")
with open("../bom.csv", "w") as fcsv:
    out = csv.writer(fcsv, lineterminator="\n")
    out.writerow(["Ref", "Value", "Part", "Package", "Qty", "Assembly"])
    for ref, part in boms.items():
        out.writerow([ref, devices[ref][1], part, devices[ref][2], 1, "THT" if ref[0] in "JS" else "SMD"])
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
