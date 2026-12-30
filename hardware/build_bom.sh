#!/bin/bash
# DigiKey order list for 3 sensor boards, 1 driver and the extras in parts.py. "check" also asks DigiKey for stock and price.
set -euo pipefail
cd "$(dirname "$0")/.."; PY=${PYTHON:-python3}; export PYTHONDONTWRITEBYTECODE=1; O=hardware/production; T=debug/bom; mkdir -p $T
"$PY" hardware/driver_spec.py md; "$PY" hardware/flat_layout.py md
NT=(); for i in 1 2 3 4 5 6 7 8 9 10; do NT+=(--exclude NT$i); done
"$PY" -m apcb bom order hardware/emr_flat.kicad_sch.md --boards 3 --out $T/sensor.csv --exclude H1 --exclude H2 "${NT[@]}" > $T/log.txt
"$PY" -m apcb bom order hardware/emr_driver.kicad_sch.md --out $T/driver.csv --exclude H1 --exclude H2 --exclude H3 --exclude TP1 --exclude TP2 --exclude TP3 --exclude TP4 >> $T/log.txt
"$PY" hardware/parts.py $T/extras.csv
R=0; "$PY" -m apcb bom merge $T/sensor.csv $T/driver.csv $T/extras.csv --best-price --check-stock --out $O/digikey_order.csv || R=$?
[ $R -le 1 ] || exit $R                                                  # 1 = something is out of stock (named above)
"$PY" - $O/digikey_order.csv > $O/digikey_bulk_add.txt <<'PYEND'
import csv, sys                                                          # same list as "quantity,part number,reference"
for r in csv.DictReader(open(sys.argv[1])): print(r["Quantity"], r["Digi-Key Part Number"], r["Customer Reference"].replace(",", ";"), sep=",")
PYEND
if [ "${1:-}" = check ]; then
"$PY" -m apcb digikey check $O/digikey_order.csv --json $T/check.json & A=$!; "$PY" -m apcb digikey verify $O/digikey_order.csv > $T/verify.txt 2>&1 & B=$!
S=$R; wait $A || S=1; wait $B || S=1; cat $T/verify.txt; exit $S; fi
exit $R
