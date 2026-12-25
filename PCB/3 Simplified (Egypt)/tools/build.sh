#!/bin/sh
# Rebuild and check everything. KICAD = command prefix that has KiCad 9 (empty if installed locally).
# Python needs shapely; the drawings also need node + playwright.
set -e
cd "$(dirname "$0")"; export PYTHONDONTWRITEBYTECODE=1
T=../_t; mkdir -p $T; P=DoorLock_Simplified_Egypt
python3 verify_perfboard.py
$KICAD python3 make_sch.py "${KICAD_SYMBOLS:-/usr/share/kicad/symbols}" ../single_layer/$P.kicad_sch $T/ids.json
$KICAD python3 make_pcb.py ../single_layer/$P.kicad_pcb $T/ids.json
# KiCad 9 flags bottom-only pads as "different from library" even when the copies are identical, so that one check is off.
python3 - <<'PY'
import json; f = "../single_layer/DoorLock_Simplified_Egypt.kicad_pro"; d = json.load(open(f))
d["board"]["design_settings"]["rule_severities"]["lib_footprint_mismatch"] = "ignore"; json.dump(d, open(f, "w"), indent=2)
PY
$KICAD python3 dump_pcb.py ../single_layer/$P.kicad_pcb > $T/pcb.json
python3 verify_pcb.py $T/pcb.json
cd ../single_layer
$KICAD kicad-cli sch export netlist --format kicadsexpr -o $T/$P.net $P.kicad_sch
python3 ../tools/verify_sch.py $T/$P.net
$KICAD kicad-cli sch erc --severity-all --exit-code-violations -o erc_report.txt $P.kicad_sch
$KICAD kicad-cli pcb drc --schematic-parity --severity-all --exit-code-violations --units mm -o drc_report.txt $P.kicad_pcb
rm -rf gerber; mkdir gerber
$KICAD kicad-cli pcb export gerbers -l B.Cu,B.Mask,F.SilkS,Edge.Cuts -o gerber $P.kicad_pcb
$KICAD kicad-cli pcb export drill -o gerber/ --excellon-separate-th $P.kicad_pcb
$KICAD kicad-cli sch export pdf -o schematic.pdf $P.kicad_sch
$KICAD kicad-cli pcb export pdf --mode-single -l B.Cu,Edge.Cuts --black-and-white --drill-shape-opt 1 -o copper_1to1_toner.pdf $P.kicad_pcb
$KICAD kicad-cli pcb export svg --mode-single --page-size-mode 2 --exclude-drawing-sheet -l F.SilkS,B.Cu,Edge.Cuts -o layout.svg $P.kicad_pcb
sed -i 's/#F2EDA1/#202020/g; s/#4D7FC4/#7FA6DC/g' layout.svg
for s in top bottom; do $KICAD kicad-cli pcb render --side $s --quality basic -w 1200 --height 1400 -o board_$s.png $P.kicad_pcb; done
cd ../tools && python3 pack.py && python3 draw.py && node render.js
rm -rf $T ../single_layer/layout.svg ../single_layer/$P.kicad_prl
