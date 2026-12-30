#!/bin/bash
# Rebuild emr_tile from the spec and coil script: schematic, board, checks, OSH Park zip.
# Needs KiCad 10 and python 3.12+ with apcb's requirements (set PYTHON to choose one).
set -euo pipefail
cd "$(dirname "$0")/.."; ROOT=$PWD; PY=${PYTHON:-python3}
K=/Applications/KiCad/KiCad.app/Contents; KPY=$K/Frameworks/Python.framework/Versions/Current/bin/python3
export PYTHONDONTWRITEBYTECODE=1 PATH=$K/MacOS:$PATH
B=hardware/emr_tile; mkdir -p debug backups erc
apcb() { "$PY" -m apcb "$@"; }
"$PY" hardware/coil_layout.py check
[ -f $B.kicad_pro ] || echo '{"meta":{"filename":"emr_tile.kicad_pro","version":3}}' > $B.kicad_pro
apcb sch from-md $B.kicad_sch.md
"$KPY" hardware/coil_layout.py blank $B.kicad_pcb
PYTHONPATH=$ROOT "$KPY" -c 'import sys; from pathlib import Path; from apcb import sch_sync; print(sch_sync.sync_board(Path(sys.argv[1]), Path(sys.argv[2])))' $B.kicad_pcb $B.kicad_sch
apcb pcb stackup $B.kicad_pcb
apcb pcb netclasses $B.kicad_pcb
"$PY" hardware/coil_layout.py payloads debug
apcb pcb place $B.kicad_pcb debug/place.json
apcb pcb edit-traces $B.kicad_pcb debug/traces.json
kicad-cli pcb drc --schematic-parity --severity-all --format json -o debug/drc.json $B.kicad_pcb
apcb layout check $B.kicad_pcb --kicad-drc --out debug/check.json || true
"$PY" - debug/drc.json <<'P'
import json, sys
d = json.load(open(sys.argv[1])); bad = [v for v in d["violations"] if v["severity"] == "error"] + d["unconnected_items"]
print(f"KiCad DRC: {len(bad)} errors/unconnected"); sys.exit(bool(bad))
P
apcb export fab $B.kicad_pcb --name emr_tile_v1
# OSH Park's documented names: outline .GKO, drills .XLN; no drill maps, paste or empty NPTH file
"$PY" - hardware/production/emr_tile_v1 <<'P'
import sys, zipfile
src = zipfile.ZipFile(sys.argv[1] + ".zip"); ext = dict(gtl="GTL", gbl="GBL", gts="GTS", gbs="GBS", gto="GTO", gbo="GBO", gm1="GKO")
with zipfile.ZipFile(sys.argv[1] + "_oshpark.zip", "w", zipfile.ZIP_DEFLATED) as z:
    for n in src.namelist():
        e = "XLN" if n.endswith("-PTH.drl") and "NPTH" not in n else ext.get(n.rsplit(".", 1)[1])
        if e: z.writestr(f"emr_tile.{e}", src.read(n))
    print("oshpark zip:", z.namelist())
P
