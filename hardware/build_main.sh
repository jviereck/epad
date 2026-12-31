#!/bin/bash
# Rebuild epad_main: schematic, board, routing, checks, OSH Park zip. "place" stops before routing, "finish" keeps the present
# routing, "bom" writes the DigiKey order list. Needs KiCad 10, freerouting, and PYTHON with apcb's requirements.
set -euo pipefail
cd "$(dirname "$0")/.."; ROOT=$PWD; PY=${PYTHON:-python3}; MODE=${1:-all}
K=/Applications/KiCad/KiCad.app/Contents; KPY=$K/Frameworks/Python.framework/Versions/Current/bin/python3
export PYTHONDONTWRITEBYTECODE=1 PATH=$K/MacOS:$PATH
B=hardware/epad_main; O=hardware/production; mkdir -p debug/drill_main debug/bom backups
apcb() { "$PY" -m apcb "$@"; }
if [ "$MODE" = bom ]; then
"$PY" hardware/main_spec.py md; X=(); for i in 1 2 3 4 5 6 7 8 9 10 11 12; do X+=(--exclude TP$i); done
apcb bom order $B.kicad_sch.md --out debug/bom/main.csv --exclude H1 --exclude H2 "${X[@]}"
apcb bom merge debug/bom/main.csv --best-price --check-stock --out $O/epad_main_digikey.csv; exit; fi
if [ "$MODE" != finish ]; then
"$PY" hardware/main_spec.py md
[ -f $B.kicad_pro ] || echo '{"meta":{"filename":"epad_main.kicad_pro","version":3}}' > $B.kicad_pro
apcb sch from-md $B.kicad_sch.md
"$KPY" hardware/main_spec.py blank $B.kicad_pcb
PYTHONPATH=$ROOT "$KPY" -c 'import sys; from pathlib import Path; from apcb import sch_sync; sch_sync.sync_board(Path(sys.argv[1]), Path(sys.argv[2]))' $B.kicad_pcb $B.kicad_sch
apcb pcb stackup $B.kicad_pcb; apcb pcb netclasses $B.kicad_pcb
"$KPY" hardware/main_spec.py place $B.kicad_pcb
"$KPY" hardware/main_spec.py hand $B.kicad_pcb
kicad-cli pcb drc --severity-all --format json -o debug/drc_main_placed.json $B.kicad_pcb
[ "$MODE" = place ] && exit 0
apcb layout freerouting $B.kicad_pcb --headless --power-layers In1.Cu,In2.Cu --skip-drc-check --timeout ${ROUTE_S:-300} || echo "apcb could not read the router's summary; the KiCad check below decides"
fi
"$KPY" hardware/main_spec.py zones $B.kicad_pcb
kicad-cli pcb drc --schematic-parity --severity-all --format json -o debug/drc_main.json $B.kicad_pcb
"$PY" - debug/drc_main.json <<'P'
import collections, json, sys
d = json.load(open(sys.argv[1])); bad = [v for v in d["violations"] if v["severity"] == "error"] + d["unconnected_items"] + d.get("schematic_parity", [])
print(f"KiCad DRC: {len(bad)} errors/unconnected/parity", dict(collections.Counter(v["type"] for v in bad))); sys.exit(bool(bad))
P
G=debug/gerber_main; rm -rf $G; mkdir -p $G       # own export: OSH Park wants its own file names
kicad-cli pcb export gerbers -l F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,F.Paste,Edge.Cuts -o $G/ $B.kicad_pcb
kicad-cli pcb export drill --format excellon --excellon-units mm -o debug/drill_main/ $B.kicad_pcb
"$KPY" hardware/check_main.py $B.kicad_pcb > debug/check_main.txt || { grep BAD debug/check_main.txt; exit 1; }
"$PY" - $O/epad_main_v1 debug/drill_main/epad_main.drl $G <<'P'
import pathlib, sys, zipfile
got = set()
ext = {"F_Cu": "GTL", "In1_Cu": "G2L", "In2_Cu": "G3L", "B_Cu": "GBL", "F_Mask": "GTS", "B_Mask": "GBS", "F_Silkscreen": "GTO", "B_Silkscreen": "GBO", "Edge_Cuts": "GKO"}
with zipfile.ZipFile(sys.argv[1] + "_oshpark.zip", "w", zipfile.ZIP_DEFLATED) as z:
    for f in sorted(pathlib.Path(sys.argv[3]).iterdir()):
        for k, e in ext.items():
            if f"-{k}." in f.name: z.write(f, f"epad_main.{e}"); got.add(k)
        if "-F_Paste." in f.name: pathlib.Path(sys.argv[1] + "_stencil.gtp").write_bytes(f.read_bytes())
    z.write(sys.argv[2], "epad_main.XLN")
if got != set(ext): sys.exit(f"layers missing from the OSH Park zip: {set(ext) - got}")
print("OSH Park zip:", *z.namelist())
P
"$KPY" hardware/main_spec.py drawing $B.kicad_pcb $O/epad_main_v1_assembly.svg
