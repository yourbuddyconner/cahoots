#!/bin/sh
# Regenerate the kit board from design.py: schematic, parts list, board, routing, checks, renders.
set -e
cd "$(dirname "$0")"
PY=/Applications/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
CLI=/Applications/KiCad.app/Contents/MacOS/kicad-cli
JAVA=${JAVA:-java}; FR=${FREEROUTING:-freerouting.jar}
python3 design.py | tail -3
python3 models/make_models.py && python3 make_sch.py && python3 make_bom.py
$PY make_pcb.py | grep -E "wrote|wanted"; $PY route.py export || true   # pcbnew can crash on exit after the export; the file is already written
test -s kit.dsn
$JAVA -Djava.awt.headless=true -jar "$FR" -de kit.dsn -do kit.ses -mp 100 -da | grep -E "Auto-routing stage completed" | sed -e 's/^.*final score/final score/' -e 's/, using.*$//'
$PY route.py import && $PY check.py
T=$(mktemp -d)
$CLI sch erc --severity-error -o "$T/erc.rpt" kit.kicad_sch >/dev/null 2>&1; grep -E "ERC messages|Total" "$T/erc.rpt" | tail -1
$CLI pcb drc --severity-error -o "$T/drc.rpt" kit.kicad_pcb | grep Found
$CLI pcb render --side top --width 1200 --height 2000 --zoom 0.9 --background opaque -o front.png kit.kicad_pcb >/dev/null
$CLI pcb render --side bottom --width 1200 --height 2000 --zoom 0.9 --background opaque -o back.png kit.kicad_pcb >/dev/null
$CLI sch export svg -o . kit.kicad_sch >/dev/null 2>&1 && mv kit.svg schematic.svg
rm -f kit.dsn kit.ses
