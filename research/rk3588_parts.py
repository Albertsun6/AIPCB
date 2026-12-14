"""Local noncommercial check of SuperPixelElectronics' pinned Altium design, CC BY-NC-SA 4.0."""
import csv
from collections import defaultdict
from struct import unpack_from
import sys
from audit_rk3588_copper import CompDoc, records, snapshot


def components(data):
    s = CompDoc(data).get_named_stream("FileHeader")
    pos, index = 0, -1  # file header precedes record zero
    parts = {}
    while pos < len(s):
        size = unpack_from("<I", s, pos)[0]
        pos += 4
        payload = s[pos:pos+(size & 0xffffff)]
        pos += len(payload)
        if len(payload) != (size & 0xffffff):
            raise ValueError("truncated SchDoc")
        if not (size >> 24):
            fields = dict(v.split("=", 1) for v in payload.decode("gb18030", "replace").rstrip("\0").split("|") if "=" in v)
            if fields.get("RECORD") == "1":
                parts[index] = {"lib": fields["LibReference"]}
            if fields.get("RECORD") in ("34", "41") and fields.get("Name") in ("Comment", "Designator"):
                owner = int(fields.get("OwnerIndex", "-1"))
                if owner in parts:
                    parts[owner][fields["Name"]] = fields.get("Text", "")
        index += 1
    return parts.values()


with snapshot("sp-69064b64.zip", "68cf95d92ea63e6d1388331400544fba42cab394254103bd43917071423df17f") as z:
    pcb = CompDoc(z.read("RK3588/RK3588核心板/0.PCB1.PcbDoc"))
    physical = {}
    for comp in records(pcb, "Components"):
        ref = comp["SOURCEDESIGNATOR"]
        if ref in physical:
            raise ValueError("duplicate designator: " + ref)
        physical[ref] = (comp["SOURCELIBREFERENCE"], comp["PATTERN"])
    schem = defaultdict(set)
    for path in z.namelist():
        if path.endswith(".SchDoc"):
            for sym in components(z.read(path)):
                schem[sym["Designator"]].add((sym["lib"], sym.get("Comment", "")))
    out = csv.writer(sys.stdout, lineterminator="\n")
    out.writerow(["位号", "原理图库名", "图中标注（非实装确认）", "PCB库名", "封装", "仅核对位号与库名"])
    for ref in sorted(set(physical) | set(schem)):
        lib, pattern = physical.get(ref, ("", ""))
        symbols = sorted(schem[ref]) or [("", "")]
        for name, comment in symbols:
            status = "一致" if lib and lib == name and len(symbols) == 1 else "待查"
            if any(s.startswith(("=", "+", "-", "@")) for s in (ref, name, comment, lib, pattern)):
                raise ValueError("unsafe spreadsheet field: " + ref)
            out.writerow([ref, name, comment, lib, pattern, status])
