#!/bin/bash
# Rebuild emr_driver: schematic, board, routing, checks, OSH Park zip. Needs KiCad 10, freerouting, and PYTHON with apcb's requirements.
set -euo pipefail
cd "$(dirname "$0")/.."; ROOT=$PWD; PY=${PYTHON:-python3}
K=/Applications/KiCad/KiCad.app/Contents; KPY=$K/Frameworks/Python.framework/Versions/Current/bin/python3
export PYTHONDONTWRITEBYTECODE=1 PATH=$K/MacOS:$PATH
B=hardware/emr_driver; mkdir -p debug/drill backups
apcb() { "$PY" -m apcb "$@"; }
if [ "${1:-}" != finish ]; then   # "finish" keeps the present routing, "place" stops before routing
"$PY" hardware/driver_spec.py md
[ -f $B.kicad_pro ] || echo '{"meta":{"filename":"emr_driver.kicad_pro","version":3}}' > $B.kicad_pro
apcb sch from-md $B.kicad_sch.md
"$KPY" hardware/driver_spec.py blank $B.kicad_pcb
PYTHONPATH=$ROOT "$KPY" -c 'import sys; from pathlib import Path; from apcb import sch_sync; sch_sync.sync_board(Path(sys.argv[1]), Path(sys.argv[2]))' $B.kicad_pcb $B.kicad_sch
apcb pcb stackup $B.kicad_pcb; apcb pcb netclasses $B.kicad_pcb
"$PY" hardware/driver_spec.py place debug/place_drv.json; apcb pcb place $B.kicad_pcb debug/place_drv.json
"$KPY" hardware/driver_spec.py hand $B.kicad_pcb
kicad-cli pcb drc --severity-error --format json -o debug/drc_placed.json $B.kicad_pcb
[ "${1:-}" = place ] && exit 0
R=debug/route_drv; "$KPY" hardware/driver_spec.py split $B.kicad_pcb $R.kicad_pcb; cp $B.kicad_pro $R.kicad_pro; cp $B.kicad_sch.md $R.kicad_sch.md; cp $B.kicad_sch $R.kicad_sch
apcb layout freerouting $R.kicad_pcb --headless --skip-drc-check   # its keepouts cover our own tracks; the real board is checked below
"$KPY" hardware/driver_spec.py merge $B.kicad_pcb $R.kicad_pcb
fi
"$KPY" hardware/driver_spec.py zones $B.kicad_pcb
kicad-cli pcb drc --schematic-parity --severity-all --format json -o debug/drc_drv.json $B.kicad_pcb
"$PY" - debug/drc_drv.json <<'P'
import json, sys
d = json.load(open(sys.argv[1])); bad = [v for v in d["violations"] if v["severity"] == "error"] + d["unconnected_items"]
print(f"KiCad DRC: {len(bad)} errors/unconnected"); sys.exit(bool(bad))
P
apcb export fab $B.kicad_pcb --name emr_driver_v3
kicad-cli pcb export drill --format excellon --excellon-units mm -o debug/drill/ $B.kicad_pcb
"$PY" - hardware/production/emr_driver_v3 debug/drill/emr_driver.drl <<'P'
import sys, zipfile
src = zipfile.ZipFile(sys.argv[1] + ".zip"); ext = dict(gtl="GTL", gbl="GBL", gts="GTS", gbs="GBS", gto="GTO", gbo="GBO", gm1="GKO")
with zipfile.ZipFile(sys.argv[1] + "_oshpark.zip", "w", zipfile.ZIP_DEFLATED) as z:
    for n in src.namelist():
        e = ext.get(n.rsplit(".", 1)[1])
        if e: z.writestr(f"emr_driver.{e}", src.read(n))
    z.write(sys.argv[2], "emr_driver.XLN"); print("oshpark zip:", z.namelist())
P
