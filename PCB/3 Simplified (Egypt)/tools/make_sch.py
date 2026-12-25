"""Writes the KiCad 9 schematic and the id file make_pcb.py uses.
python3 make_sch.py <kicad symbols dir> <out.kicad_sch> <ids.json>"""
import sys, re, json, uuid, pathlib
from design import *
LIB, OUT, IDS = sys.argv[1:4]
U = lambda s: str(uuid.uuid5(uuid.NAMESPACE_URL, "simple_board/" + s))
ROOT = U("root"); PRJ = "simple_board"

def lib(file, name, ren={}):
    t = pathlib.Path(LIB, file + ".kicad_sym").read_text(encoding="utf-8")
    body = "\t(symbol \"%s\"" % name + t.split('\n\t(symbol "%s"' % name, 1)[1].split("\n\t)\n", 1)[0] + "\n\t)\n"
    for a, b in ren.items(): body = body.replace(f'(number "{a}"', f'(number "\x00{b}"')
    body = body.replace("\x00", "")
    pins = {}
    for m in re.finditer(r'\(pin \w+ \w+\s*\(at ([-\d.]+) ([-\d.]+) (\d+)\).*?\(number "([^"]+)"', body, re.S):
        pins[m[4]] = (float(m[1]), float(m[2]))
    return body.replace(f'(symbol "{name}"', f'(symbol "{PRJ}:{name}"', 1), pins

ESP = ["3V3", "EN", "GPIO36", "GPIO39", "GPIO34", "GPIO35", "GPIO32", "GPIO33", "GPIO25", "GPIO26", "GPIO27", "GPIO14", "GPIO12", "GND", "GPIO13", "GPIO9", "GPIO10", "GPIO11", "5V"]
def esp():
    b = f'\t(symbol "{PRJ}:ESP32_DevKitC_side"\n\t\t(pin_names (offset 1.016)) (exclude_from_sim no) (in_bom yes) (on_board yes)\n'
    for p, v, y in (("Reference", "U", 26.67), ("Value", "ESP32_DevKitC_side", -26.67), ("Footprint", "", 0), ("Datasheet", "", 0), ("Description", "ESP32 DevKitC 38-pin, signal side only", 0)):
        b += f'\t\t(property "{p}" "{v}" (at 0 {y} 0) (effects (font (size 1.27 1.27)){" (hide yes)" if y == 0 else ""}))\n'
    b += '\t\t(symbol "ESP32_DevKitC_side_0_1" (rectangle (start -7.62 25.4) (end 10.16 -25.4) (stroke (width 0.254) (type default)) (fill (type background))))\n\t\t(symbol "ESP32_DevKitC_side_1_1"\n'
    pins = {}
    for i, n in enumerate(ESP):
        y = round(22.86 - 2.54 * i, 2); pins[str(i + 1)] = (-12.7, y)
        b += f'\t\t\t(pin passive line (at -12.7 {y} 0) (length 5.08) (name "{n}" (effects (font (size 1.27 1.27)))) (number "{i+1}" (effects (font (size 1.27 1.27)))))\n'
    return b + "\t\t)\n\t)\n", pins

AK, PM = {"1": "K", "2": "A"}, {"1": "+", "2": "-"}
L = {"R": lib("Device", "R"), "LED": lib("Device", "LED", AK), "D_Schottky": lib("Device", "D_Schottky", AK), "C_Polarized": lib("Device", "C_Polarized", PM),
     "Buzzer": lib("Device", "Buzzer", PM), "SW_SPST": lib("Switch", "SW_SPST"), "Conn_01x01": lib("Connector_Generic", "Conn_01x01"),
     "Screw_Terminal_01x02": lib("Connector", "Screw_Terminal_01x02"), "Conn_01x03": lib("Connector_Generic", "Conn_01x03"),
     "Conn_01x04": lib("Connector_Generic", "Conn_01x04"), "ESP32_DevKitC_side": esp()}
o, ids, where = [], {}, {}
G = lambda v: round(v * 1.27, 2)
f2 = lambda v: f"{round(v, 2):g}"

def put(ref, name, gx, gy, rot=0, tx=(0, -3), vx=(0, 3)):
    x, y = G(gx), G(gy); pins = L[name][1]; ids[ref] = U("sym/" + ref); val = PARTS[ref][0]
    for n, (px, py) in pins.items():
        q = {0: (px, -py), 180: (-px, py), 90: (-py, -px), 270: (py, px)}[rot]
        where[f"{ref}.{n}"] = (round(x + q[0], 2), round(y + q[1], 2))
    pr = lambda p, v, d, h: f'(property "{p}" "{v}" (at {f2(x+G(d[0]))} {f2(y+G(d[1]))} {90 if rot in (90, 270) else 0}) (effects (font (size 1.27 1.27)){" (hide yes)" if h else ""}))'
    o.append(f'(symbol (lib_id "{PRJ}:{name}") (at {f2(x)} {f2(y)} {rot}) (unit 1) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) (uuid "{ids[ref]}") '
      + pr("Reference", ref, tx, 0) + pr("Value", val, vx, 0) + pr("Footprint", f"simple_board:{ref}", (0, 0), 1) + pr("Datasheet", "", (0, 0), 1) + pr("Description", "", (0, 0), 1)
      + "".join(f'(pin "{n}" (uuid "{U(ref + "/" + n)}"))' for n in pins)
      + f'(instances (project "{pathlib.Path(OUT).stem}" (path "/{ROOT}" (reference "{ref}") (unit 1)))))')
def wire(a, b):
    if a != b: o.append(f'(wire (pts (xy {f2(a[0])} {f2(a[1])}) (xy {f2(b[0])} {f2(b[1])})) (stroke (width 0) (type default)) (uuid "{U(str((a, b)))}"))')
def label(net, at, rot):
    o.append(f'(global_label "{net}" (shape passive) (at {f2(at[0])} {f2(at[1])} {rot}) (effects (font (size 1.27 1.27)) (justify {"right" if rot in (180, 270) else "left"})) (uuid "{U("l" + net + str(at))}"))')
DIR = {"l": (-1, 0, 180), "r": (1, 0, 0), "u": (0, -1, 90), "d": (0, 1, 270)}
def tag(pin, d, n=2):
    dx, dy, r = DIR[d]; a = where[pin]; b = (round(a[0] + G(dx * n), 2), round(a[1] + G(dy * n), 2)); wire(a, b); label(pin_nets()[pin], b, r)
def text(t, gx, gy, s=1.5, bold=False):
    o.append(f'(text "{t}" (exclude_from_sim no) (at {f2(G(gx))} {f2(G(gy))} 0) (effects (font (size {s} {s}){" (bold yes)" if bold else ""}) (justify left bottom)) (uuid "{U("t" + t)}"))')
def frame(t, a, b, c, d):
    o.append(f'(rectangle (start {f2(G(a))} {f2(G(b))}) (end {f2(G(c))} {f2(G(d))}) (stroke (width 0.2) (type dash)) (fill (type none)) (uuid "{U("r" + t)}"))'); text(t, a + 1, b + 3, 2, True)

frame("Power input", 12, 14, 112, 64)
put("J3", "Conn_01x01", 22, 28, 180, (0, -3), (3, 4)); put("SW1", "SW_SPST", 46, 28, 0, (0, -5), (0, 3)); put("D5", "D_Schottky", 74, 28, 180)
put("J2", "Conn_01x01", 22, 38, 180, (0, -3), (3, 4)); put("J1", "Screw_Terminal_01x02", 72, 50, 0, (0, -5), (0, 7))
wire(where["J3.1"], where["SW1.1"]); label("5V_IN", (G(34), G(28)), 90); wire(where["SW1.2"], where["D5.A"]); label("5V_SW", (G(60), G(28)), 90)
tag("D5.K", "r", 4); tag("J2.1", "r", 4); tag("J1.1", "l"); tag("J1.2", "l")
text("USB-C breakout board: V to TYPE C +, G to TYPE C -", 14, 45); text("Use the USB-C board OR J1, never both.", 14, 60)
text("D5 stripe to +5V", 66, 36)
frame("Controller (one side of the ESP32 carries every signal)", 12, 68, 112, 134)
put("U1", "ESP32_DevKitC_side", 56, 101, 0, (1, -22), (1, 22))
frame("NFC reader", 116, 68, 168, 98); put("J4", "Conn_01x04", 148, 82, 0, (0, -6), (0, 9))
frame("Servo, with capacitor and diode at the header", 116, 14, 216, 64)
put("M1", "Conn_01x03", 142, 34, 0, (0, -6), (0, 6)); put("C1", "C_Polarized", 172, 36, 0, (6, -1), (7, 2)); put("D4", "D_Schottky", 200, 36, 270, (-4, 0), (6, 0))
for p, d in (("M1.1", "l"), ("M1.2", "l"), ("M1.3", "l"), ("C1.+", "u"), ("C1.-", "d"), ("D4.K", "u"), ("D4.A", "d")): tag(p, d)
text("C1 is across +5V and GND, never on the servo signal. D4 stripe to +5V.", 118, 60)
frame("Buzzer", 172, 68, 216, 98); put("BZ1", "Buzzer", 200, 82, 0, (0, -5), (0, 6)); tag("BZ1.+", "l", 6); tag("BZ1.-", "l", 6)
frame("Lights", 116, 102, 216, 130)
for i, (r, d) in enumerate((("R2", "D1"), ("R3", "D2"), ("R4", "D3"), ("R5", "D6"))):
    gx, gy = 128 + 46 * (i % 2), 114 + 12 * (i // 2)
    put(r, "R", gx, gy, 90, (0, -2), (0, 2)); put(d, "LED", gx + 16, gy, 180, (0, -3), (0, 3))
    a, b = ("2", "1") if r == "R5" else ("1", "2")
    pins = sorted((where[r + ".1"], where[r + ".2"]))
    if where[f"{r}.{a}"] != pins[0]:      # turn R5 round so its +5V leg faces the label
        o.pop(-2); s = o.pop(); put(r, "R", gx, gy, 270, (0, -2), (0, 2)); o.append(s)
    wire(where[f"{r}.{b}"], where[f"{d}.A"]); q = where[f"{r}.{b}"]; label(pin_nets()[f"{r}.{b}"], (round(q[0] + G(3), 2), q[1]), 90); tag(f"{r}.{a}", "l", 1); tag(f"{d}.K", "r", 1)
for i in "1234": tag("J4." + i, "l", 4)
nc = {}
for i in range(1, 20):
    p = f"U1.{i}"
    if p in pin_nets(): tag(p, "l", 4)
    else: a = where[p]; o.append(f'(no_connect (at {f2(a[0])} {f2(a[1])}) (uuid "{U("nc" + p)}"))')
text("Firmware: BREADBOARD_WIRING 1", 78, 128); text("GPIO 12 left unused", 78, 124)
sch = f'(kicad_sch (version 20250114) (generator "eeschema") (generator_version "9.0") (uuid "{ROOT}") (paper "A4")\n(title_block (title "Smart NFC lock - Simplified (Egypt)") (date "2026-12-25") (rev "3") (comment 1 "Single-layer board. USB-C breakout is the main power input"))\n(lib_symbols\n' \
    + "".join(v[0] for v in L.values()) + ")\n" + "\n".join(o) + '\n(sheet_instances (path "/" (page "1")))\n(embedded_fonts no)\n)\n'
pathlib.Path(OUT).write_text(sch, encoding="utf-8")
D = pathlib.Path(OUT).parent      # project-local libraries, so the project opens without missing parts
(D / "simple_board.kicad_sym").write_text('(kicad_symbol_lib (version 20241209) (generator "kicad_symbol_editor") (generator_version "9.0")\n' + "".join(v[0].replace(f'"{PRJ}:', '"', 1) for v in L.values()) + ")\n", encoding="utf-8")
(D / "sym-lib-table").write_text('(sym_lib_table\n  (version 7)\n  (lib (name "simple_board")(type "KiCad")(uri "${KIPRJMOD}/simple_board.kicad_sym")(options "")(descr ""))\n)\n')
(D / "fp-lib-table").write_text('(fp_lib_table\n  (version 7)\n  (lib (name "simple_board")(type "KiCad")(uri "${KIPRJMOD}/simple_board.pretty")(options "")(descr ""))\n)\n')
json.dump({"ids": ids, "nc": {f"U1.{i}": f"unconnected-(U1-{ESP[i-1]}-Pad{i})" for i in range(1, 20) if f"U1.{i}" not in pin_nets()}}, open(IDS, "w"))
