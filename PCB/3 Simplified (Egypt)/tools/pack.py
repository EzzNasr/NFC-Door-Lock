"""Writes the parts file and the one zip to send to a PCB maker."""
import csv, zipfile, pathlib
R = pathlib.Path(__file__).resolve().parent.parent / "single_layer"
B = [("U1", 2, "Female header 1x19, 2.54 mm", "cut from 1x40; the ESP32 DevKitC 38-pin plugs in"), ("J2/J3", 1, "USB-C female breakout board, power", "V to TYPE C +, G to TYPE C -; needs 5.1k CC resistors for C-to-C chargers"),
     ("SW1", 1, "Rocker switch, 2 pins, 1 A or more", "two wires to SWITCH"), ("J1", 1, "Screw terminal 2-pin, 5.08 mm", "optional spare 5 V input"),
     ("C1", 1, "Electrolytic capacitor 1000 uF, 10 V or more", "holes 7.62 mm apart, up to 16 mm wide"), ("D4, D5", 2, "1N5819 Schottky diode, DO-41", "stripe to +5V"),
     ("R2-R5", 4, "Resistor 470 ohm 1/4 W", ""), ("D1", 1, "LED white 5 mm", ""), ("D2", 1, "LED yellow 5 mm", ""), ("D3", 1, "LED green 5 mm", ""), ("D6", 1, "LED red 5 mm", "power light"),
     ("BZ1", 1, "Buzzer 12 mm, 7.6 mm pins", "the tested one"), ("M1", 1, "Male header 1x3", "servo"), ("J4", 1, "Male header 1x4", "PN532 reader"), ("W1", 1, "Insulated wire link, 5 cm", "top side")]
with open(R / "parts_list.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\n"); w.writerow(["Ref", "Qty", "Part", "Note"]); w.writerows(B)
note = """PCB ORDER - Smart NFC lock, Simplified (Egypt)
Layers: 1 (single-sided). Copper on the BOTTOM.
Size: 62.3 x 75.3 mm. Thickness: 1.6 mm FR4. Copper: 1 oz (35 um).
Smallest track 1.0 mm, smallest gap 0.64 mm, smallest hole 0.9 mm.
Plated holes are NOT needed. Solder mask: bottom. White printing: top.
Files: B_Cu = copper, B_Mask = solder mask, F_Silkscreen = printing, Edge_Cuts = outline, PTH + NPTH .drl = drilling (mm).
"""
with zipfile.ZipFile(R / "Simplified (Egypt) - SEND TO PCB MAKER.zip", "w", zipfile.ZIP_DEFLATED) as z:
    def add(n, b):
        i = zipfile.ZipInfo(n, (2026, 12, 25, 0, 0, 0)); i.compress_type = zipfile.ZIP_DEFLATED; z.writestr(i, b)
    add("ORDER_NOTES.txt", note)
    for p in sorted((R / "gerber").iterdir()): add(p.name, p.read_bytes())
print("packed", len(list((R / "gerber").iterdir())), "files")
