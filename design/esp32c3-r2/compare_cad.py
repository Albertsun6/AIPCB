"""Cross-check R2 reconstruction against the frozen CAD and fabrication snapshot."""

import json
import re
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

from gerbonara import GerberFile
from gerbonara.utils import MM
from sexpdata import dumps, loads

if not __debug__ or len(sys.argv) != 2:
    raise SystemExit("python3 -B compare_cad.py REBUILT_DIRECTORY")
base = Path(__file__).resolve().parent
trial = Path(sys.argv[1]).resolve()
assert trial != base and not (trial / "cad/c3.kicad_pcb").samefile(base / "cad/c3.kicad_pcb")
for name in [
    "cad/c3.kicad_sch",
    "cad/C3.kicad_sym",
    "cad/sym-lib-table",
    "cad/fp-lib-table",
    "bom.csv",
    "assembly/all.csv",
    "assembly/smt.csv",
]:
    assert (base / name).read_bytes() == (trial / name).read_bytes(), name


def footprints(folder):
    return {x.name: x.read_bytes() for x in (folder / "cad/C3.pretty").glob("*.kicad_mod")}


assert len(footprints(base)) == 16 and footprints(base) == footprints(trial)
print("PASS exact schematic, symbols, library tables, 16 footprints, BOM and both placement tables")


def board(folder):
    def clean(item):
        if not isinstance(item, list):
            return item
        # KiCad assigns new object UUIDs. Preserve all geometry, nets, paths and internal list order.
        return [clean(x) for x in item if not (isinstance(x, list) and x and str(x[0]) == "uuid")]

    tree = loads((folder / "cad/c3.kicad_pcb").read_text())
    assert str(tree[0]) == "kicad_pcb"
    return Counter(dumps(item) for item in clean(tree)[1:])


expected_board = board(base)
assert expected_board == board(trial), "PCB differs beyond UUIDs or top-level order"
print("PASS PCB", expected_board.total(), "top-level records excluding UUIDs and top-level order")


def netlist(folder):
    xml = ET.parse(folder / "cad/c3.xml")
    xml.find("design/date").text = ""
    return ET.tostring(xml.getroot())


def job(folder):
    data = json.loads((folder / "fab/c3-job.gbrjob").read_text())
    del data["Header"]["CreationDate"]
    return data


def drill(folder):
    return [
        x
        for x in (folder / "fab/c3.drl").read_text().splitlines()
        if not x.startswith(("; DRILL file KiCad", "; #@! TF.CreationDate,"))
    ]


assert netlist(base) == netlist(trial)
assert drill(base) == drill(trial)
assert job(base) == job(trial)
print("PASS netlist, drill tool and coordinate program, Gerber job excluding dates")


def layers(folder):
    return {x.name for x in (folder / "fab").glob("*.gbr")}


assert len(layers(trial)) == 9 and layers(base) == layers(trial)


def marks(g):
    # This board only uses dark objects. With clear objects the order would be material.
    assert all(o.polarity_dark and o.unit == MM for o in g.objects)
    return Counter(
        (repr(p), tuple(sorted(o.attrs.items())) if isinstance(o.attrs, dict) else ())
        for o in g.objects
        for p in o.to_primitives(unit=MM)
    )


for layer in sorted(layers(base)):
    ref, new = [GerberFile.open(d / "fab" / layer) for d in (base, trial)]
    for key in (".FileFunction", ".FilePolarity"):
        assert ref.file_attrs.get(key) == new.file_attrs.get(key)
    expected = marks(ref)
    assert expected and marks(new) == expected, layer
    print("PASS", layer, expected.total(), "primitives")
    if layer == "c3-F_Silkscreen.gbr":
        line = next(o for o in new.objects if type(o).__name__ == "Line")
        line.x1 += 0.001
        assert marks(new) != expected
        print("REJECT 1 um change in one silk line endpoint, unchanged object count")
drc = json.loads((trial / "reports/drc.json").read_text())
assert all(drc[k] == [] for k in ("violations", "unconnected_items", "schematic_parity"))
assert re.search(r"ERC messages: 0\s+Errors 0\s+Warnings 0", (trial / "reports/erc.txt").read_text())
print(
    "PASS rebuilt ERC, DRC, unrouted, schematic parity all zero. Compare physical connectivity separately with verify.py."
)
