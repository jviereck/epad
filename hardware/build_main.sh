#!/bin/bash
# Rebuild epad_main, or with BOARD=power_board the power breakout, BOARD=power_2l its two-layer version for milling, BOARD=mini the small epad_mini: schematic, board, routing, checks, OSH Park zip. "place" stops before routing, "finish" keeps the present
# routing, "bom" writes the DigiKey order list. Needs KiCad 10, freerouting, and PYTHON with apcb's requirements.
set -euo pipefail
cd "$(dirname "$0")/.."; ROOT=$PWD; PY=${PYTHON:-python3}; MODE=${1:-all}
K=/Applications/KiCad/KiCad.app/Contents; KPY=$K/Frameworks/Python.framework/Versions/Current/bin/python3
export PYTHONDONTWRITEBYTECODE=1 PATH=$K/MacOS:$PATH
V=${BOARD:-main}; N=epad_$V; SPEC=hardware/${V}_spec.py; B=hardware/$N; O=hardware/production; mkdir -p debug/drill_$V debug/bom backups
PLANES=In1.Cu,In2.Cu; [ $V = mini ] && PLANES=In1.Cu        # the small board needs the 3.3 V layer for signals too; ground stays whole
CU=F.Cu,In1.Cu,In2.Cu,B.Cu; [ $V = power_2l ] && { CU=F.Cu,B.Cu; }      # two layers, routed by hand in its spec
apcb() { "$PY" -m apcb "$@"; }
if [ "$MODE" = bom ]; then
"$PY" $SPEC md; X=(); for i in 1 2 3 4 5 6 7 8 9 10 11 12; do X+=(--exclude TP$i); done
apcb bom order $B.kicad_sch.md --out debug/bom/$V.csv $([ $V != mini ] && echo --exclude H2) --exclude H1 "${X[@]}"
apcb bom merge debug/bom/$V.csv --best-price --check-stock --out $O/${N}_digikey.csv; exit; fi
if [ "$MODE" != finish ]; then
"$PY" $SPEC md
[ -f $B.kicad_pro ] || echo '{"meta":{"filename":"'$N'.kicad_pro","version":3}}' > $B.kicad_pro
"$PY" hardware/main_spec.py md; apcb sch from-md hardware/epad_power.kicad_sch.md; apcb sch from-md $B.kicad_sch.md      # the power sheet is shared
for f in main power_board power_2l mini; do [ ! -f hardware/epad_$f.kicad_sch ] || apcb sch sync-instances hardware/epad_$f.kicad_sch > /dev/null; done
"$KPY" $SPEC blank $B.kicad_pcb
PYTHONPATH=$ROOT "$KPY" -c 'import sys; from pathlib import Path; from apcb import sch_sync; sch_sync.sync_board(Path(sys.argv[1]), Path(sys.argv[2]))' $B.kicad_pcb $B.kicad_sch
apcb pcb stackup $B.kicad_pcb; apcb pcb netclasses $B.kicad_pcb
"$KPY" $SPEC place $B.kicad_pcb
"$KPY" $SPEC hand $B.kicad_pcb
kicad-cli pcb drc --severity-all --format json -o debug/drc_${V}_placed.json $B.kicad_pcb
[ "$MODE" = place ] && exit 0
[ $V = power_2l ] || apcb layout freerouting $B.kicad_pcb --headless --power-layers $PLANES --skip-drc-check --max-passes ${PASSES:-20} --timeout ${ROUTE_S:-300} || echo "apcb could not read the router's summary; the KiCad check below decides"
fi
"$KPY" $SPEC zones $B.kicad_pcb
kicad-cli pcb drc --schematic-parity --severity-all --format json -o debug/drc_$V.json $B.kicad_pcb
"$PY" - debug/drc_$V.json <<'P'
import collections, json, sys
d = json.load(open(sys.argv[1])); bad = [v for v in d["violations"] if v["severity"] == "error"] + d["unconnected_items"] + d.get("schematic_parity", [])
print(f"KiCad DRC: {len(bad)} errors/unconnected/parity", dict(collections.Counter(v["type"] for v in bad))); sys.exit(bool(bad))
P
G=debug/gerber_$V; rm -rf $G; mkdir -p $G       # own export: OSH Park wants its own file names
kicad-cli pcb export gerbers -l $CU,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,F.Paste,Edge.Cuts -o $G/ $B.kicad_pcb
kicad-cli pcb export drill --format excellon --excellon-units mm -o debug/drill_$V/ $B.kicad_pcb
"$KPY" hardware/check_main.py $B.kicad_pcb > debug/check_$V.txt || { grep BAD debug/check_$V.txt; exit 1; }
"$PY" - $O/${N}_v1 debug/drill_$V/$N.drl $G $N $CU <<'P'
import pathlib, sys, zipfile
got = set()
ext = {"F_Cu": "GTL", "In1_Cu": "G2L", "In2_Cu": "G3L", "B_Cu": "GBL", "F_Mask": "GTS", "B_Mask": "GBS", "F_Silkscreen": "GTO", "B_Silkscreen": "GBO", "Edge_Cuts": "GKO"}
ext = {k: e for k, e in ext.items() if not k.endswith("_Cu") or k.replace("_", ".") in sys.argv[5].split(",")}
with zipfile.ZipFile(sys.argv[1] + "_oshpark.zip", "w", zipfile.ZIP_DEFLATED) as z:
    for f in sorted(pathlib.Path(sys.argv[3]).iterdir()):
        for k, e in ext.items():
            if f"-{k}." in f.name: z.write(f, f"{sys.argv[4]}.{e}"); got.add(k)
        if "-F_Paste." in f.name: pathlib.Path(sys.argv[1] + "_stencil.gtp").write_bytes(f.read_bytes())
    z.write(sys.argv[2], sys.argv[4] + ".XLN")
if got != set(ext): sys.exit(f"layers missing from the OSH Park zip: {set(ext) - got}")
print("OSH Park zip:", *z.namelist())
P
"$KPY" $SPEC drawing $B.kicad_pcb $O/${N}_v1_assembly.svg
