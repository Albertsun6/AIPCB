#!/bin/sh
# Run in a fresh copy so web snapshots remain immutable.
set -eu
cd "$(dirname "$0")/cad"
k=${KICAD_CLI:-kicad-cli}
mkdir -p ../reports ../fab ../assembly
"$k" version
"$k" sch erc --severity-all --exit-code-violations -o ../reports/erc.txt c3.kicad_sch
"$k" sch export netlist --format kicadxml -o c3.xml c3.kicad_sch
python3 -c "from pathlib import Path; p=Path('c3.xml'); p.write_text(p.read_text().replace(str(Path.cwd())+'/', ''))"
"$k" pcb drc --refill-zones --schematic-parity --severity-all --exit-code-violations --format json -o ../reports/drc.json c3.kicad_pcb
"$k" sch export pdf --exclude-pdf-hierarchical-links --exclude-pdf-property-popups --exclude-pdf-metadata -o ../assembly/schematic.pdf c3.kicad_sch
"$k" pcb export pdf --mode-single --black-and-white --scale 0 --no-property-popups --exclude-value -l F.Fab,F.Silkscreen,Edge.Cuts -o ../assembly/assembly.pdf c3.kicad_pcb
"$k" pcb export pdf --mode-multipage --scale 0 --no-property-popups --common-layers Edge.Cuts -l F.Cu,In1.Cu,In2.Cu,B.Cu -o ../assembly/copper.pdf c3.kicad_pcb
"$k" pcb export gerbers --no-protel-ext --use-drill-file-origin -o ../fab/ -l F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask,B.Mask,F.Paste,F.Silkscreen,Edge.Cuts c3.kicad_pcb
"$k" pcb export drill --format excellon --drill-origin plot --excellon-units mm -o ../fab/ c3.kicad_pcb
"$k" pcb export pos --format csv --units mm --side front --use-drill-file-origin --smd-only -o ../assembly/smt.csv c3.kicad_pcb
"$k" pcb export pos --format csv --units mm --side front --use-drill-file-origin -o ../assembly/all.csv c3.kicad_pcb
# Flatten PDF actions, preserving vector geometry. Never touch the native design.
for f in ../assembly/*.pdf; do
    pdftocairo -pdf "$f" ../flat.tmp
    mv ../flat.tmp "$f"
done
