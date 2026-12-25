"""Perfboard drawings (SVG) from design.py: component side and mirrored solder side."""
import pathlib
from design import *
from verify_perfboard import holes
S, L, T = 34, 70, 110
W, H = L * 2 + S * (COLS - 1), T + 60 + S * (ROWS - 1)
COL = {"+5V": "#d11f1f", "GND": "#111111", "5V_IN": "#e07b00", "5V_SW": "#b0561a", "3V3": "#c2188f", "SDA": "#0a8f4d",
       "SCL": "#0b63c5", "SERVO_PWM": "#c79a00", "BUZZER": "#7a3fd1"}
c = lambda n: COL.get(n, "#0095a8")
pn = pin_nets()
SHORT = {"D1": "D1 white", "D2": "D2 yellow", "D3": "D3 green", "D6": "D6 red", "C1": "C1 1000uF"}

def draw(solder):
    X = lambda x: L + S * ((COLS - x) if solder else (x - 1)); Y = lambda y: T + S * (y - 1)
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Arial,sans-serif">',
         f'<rect width="{W}" height="{H}" fill="#fff"/>']
    def t(x, y, s, z=13, f="#111", a="middle", w="bold", halo=True, rot=0):
        h = ' stroke="#fff" stroke-width="3.5" paint-order="stroke"' if halo else ""
        o.append(f'<text x="{x}" y="{y}" font-size="{z}" fill="{f}" text-anchor="{a}" font-weight="{w}"{h}'
                 + (f' transform="rotate({rot} {x} {y})"' if rot else "") + f'>{s}</text>')
    t(W/2, 30, "SIMPLIFIED (EGYPT): SOLDER SIDE (flipped)" if solder else "SIMPLIFIED (EGYPT): COMPONENT SIDE", 24)
    t(W/2, 54, "Column numbers run right to left here. Thick lines = bare wire." if solder else
      "Faint lines = wires underneath. Dashed = insulated wire W1 on top.", 14, "#444", w="normal")
    for x in range(1, COLS + 1): t(X(x), T - 24, x, 13, "#555"); t(X(x), Y(ROWS) + 34, x, 13, "#555")
    for y in range(1, ROWS + 1): t(X(1) + (34 if solder else -34), Y(y) + 5, y, 13, "#555"); t(X(COLS) + (-34 if solder else 34), Y(y) + 5, y, 13, "#555")
    o.append(f'<rect x="{L-20}" y="{T-18}" width="{S*(COLS-1)+40}" height="{S*(ROWS-1)+36}" fill="#f6ecd6" stroke="#a08850" stroke-width="2"/>')
    for x in range(1, COLS + 1):
        for y in range(1, ROWS + 1): o.append(f'<circle cx="{X(x)}" cy="{Y(y)}" r="5" fill="#fff" stroke="#c9a45a" stroke-width="1.5"/>')
    if not solder:
        x0, x1 = X(19 - 16.7), X(22.6)
        o.append(f'<rect x="{L-18}" y="{Y(18.5)}" width="{X(22.7)-L+18}" height="{Y(29.5)-Y(18.5)}" fill="#26323a" fill-opacity=".10" stroke="#26323a" stroke-dasharray="7 5"/>')
        o.append(f'<rect x="{X(20)}" y="{Y(20)}" width="{X(22.7)-X(20)}" height="{Y(27.4)-Y(20)}" fill="#c0392b" fill-opacity=".10" stroke="#c0392b"/>')
        t(X(21.35), Y(23.7), "ANTENNA: keep wires away", 13, "#a32718", rot=90)
        t(X(12), Y(22), "ESP32 DevKitC, on female headers", 17); t(X(12), Y(23), "USB socket on the left, antenna on the right", 14, w="normal")
        t(X(3.5), Y(25), "USB", 18)
        t(X(12), Y(26.7), "Support header only, not wired. Fit ONE row:", 13, w="normal")
    for name, r in SECOND_ROW.items():
        o.append(f'<rect x="{min(X(3),X(21))-13}" y="{Y(r)-12}" width="{S*18+26}" height="24" fill="none" stroke="#777" stroke-dasharray="4 4"/>')
        t(X(23.1), Y(r) + 5, name, 13, "#444")
    for i, n, p in WIRES:
        pts = " ".join(f"{X(a)},{Y(b)}" for a, b in p)
        o.append(f'<polyline points="{pts}" fill="none" stroke="{c(n)}" stroke-width="{(11 if n in ("GND","+5V","5V_IN","5V_SW") else 7) if solder else 5}" stroke-linejoin="round" stroke-linecap="round" opacity="{.8 if solder else .28}"/>')
    if not solder:
        for r, b in BODIES.items():
            fill = {"D1": "#ffffff", "D2": "#ffe14d", "D3": "#5fd36a", "D6": "#ff6b6b", "C1": "#b9c7d6", "BZ1": "#9aa3a8", "U1": "#39474f", "M1": "#e8a87c", "J4": "#e8a87c", "J1": "#7fc98a", "D4": "#444", "D5": "#444"}.get(r, "#e6cfa5")
            if b[0] == "r": o.append(f'<rect x="{X(b[1])}" y="{Y(b[2])}" width="{S*(b[3]-b[1])}" height="{S*(b[4]-b[2])}" rx="4" fill="{fill}" fill-opacity=".72" stroke="#222" stroke-width="1.5"/>')
            else: o.append(f'<circle cx="{X(b[1])}" cy="{Y(b[2])}" r="{b[3]/2/P*S}" fill="{fill}" fill-opacity=".6" stroke="#222" stroke-width="1.5"/>')
        for r in ("D4", "D5"):   # leads and stripe
            (ax, ay), (kx, ky) = PARTS[r][1]["A"], PARTS[r][1]["K"]; b = BODIES[r]
            o.append(f'<path d="M{X(ax)} {Y(ay)}V{Y(b[2])}M{X(kx)} {Y(b[4])}V{Y(ky)}" stroke="#555" stroke-width="3"/><rect x="{X(b[1])}" y="{Y(b[4]-.45)}" width="{S*1.1}" height="9" fill="#fff" stroke="#222"/>')
        for r in ("R2", "R3", "R4", "R5"):
            a, k = PARTS[r][1]["1"], PARTS[r][1]["2"]; b = BODIES[r]
            o.append(f'<path d="M{X(a[0])} {Y(a[1])}H{X(b[1])}M{X(b[3])} {Y(a[1])}H{X(k[0])}" stroke="#555" stroke-width="3"/>')
        o.append(f'<polyline points="{" ".join(f"{X(a)},{Y(b)}" for a, b in W1_PATH)}" fill="none" stroke="{c("3V3")}" stroke-width="6" stroke-dasharray="14 5"/>')
    for r, (_, ps) in PARTS.items():
        for p, (x, y) in ps.items():
            n = pn.get(f"{r}.{p}"); f = c(n) if n else "#aaa"
            o.append(f'<circle cx="{X(x)}" cy="{Y(y)}" r="8" fill="{f}" stroke="#fff" stroke-width="1.5"/>')
    for w, (n, a, k) in JUMPERS.items():
        for h in (a, k): o.append(f'<rect x="{X(h[0])-8}" y="{Y(h[1])-8}" width="16" height="16" fill="{c(n)}" stroke="#fff"/>')
    PIN = {19: "5V", 15: "13", 14: "GND", 12: "14", 11: "27", 10: "26", 9: "25", 8: "33", 7: "32", 1: "3V3"}
    for p, s in PIN.items(): t(X(esp_x(p)), Y(20) + (-9 if p not in (19,14) else -9), s, 12)
    if solder:
        for r, x, y in (("J1 +", 10, 1), ("J1 -", 12, 1), ("TYPE C -", 14.6, 1), ("TYPE C +", 7.8, 1), ("SWITCH", 5, 1), ("D5", 5, 6), ("D4", 14, 6), ("C1 -", 18, 4), ("C1 +", 18, 9), ("R5", 9, 7), ("D6", 8, 6),
                        ("M1 servo: - + S", 20, 12), ("J4: SCL SDA V G", 7.2, 13), ("BZ +", 10.3, 11), ("BZ -", 15, 12), ("R2", 15, 16), ("R3", 16, 17), ("R4", 17, 18), ("D1", 16, 13.6), ("D2", 19, 13.6), ("D3", 22, 13.6), ("W1", 22, 18), ("W1", 6.9, 16)):
            t(X(x), Y(y) + 5, r, 14)
    else:
        for r, x, y in (("SWITCH", 5, 1), ("J1 spare 5V", 11, 1.05), ("+", 10, 3.1), ("-", 12, 3.1), ("TYPE C +", 7.4, 3), ("TYPE C -", 14.6, 1), ("D5", 5.3, 5.5), ("stripe down", 5.9, 6.7), ("D4", 14, 5.4), ("stripe", 14.3, 6.8),
                        ("C1 1000uF", 18, 6.4), ("- (stripe)", 18, 4), ("+", 18, 9.1), ("D6 red", 8.6, 5.4), ("R5 470", 9, 7), ("M1 SERVO", 20, 9.85), ("S", 19, 12), ("+", 20, 12), ("-", 21, 12), ("J4 READER", 7.5, 12.4),
                        ("G", 6, 13.2), ("V", 7, 13.2), ("SDA", 8, 13.2), ("SCL", 9.2, 13.2), ("BZ1", 12.5, 12), ("+", 11, 11.2), ("-", 14, 11.2), ("R2 470", 15, 16), ("R3 470", 16, 17), ("R4 470", 17, 18),
                        ("D1 white", 17, 12.3), ("D2 yellow", 20, 12.75), ("D3 green", 22.8, 12.3), ("W1 insulated, 3V3", 10.6, 14.75)):
            t(X(x), Y(y) + 5, r, 13)
    return "\n".join(o + ["</svg>"])

out = pathlib.Path(__file__).resolve().parent.parent / "perfboard"; out.mkdir(exist_ok=True)
for name, s in (("component_side", False), ("solder_side_mirrored", True)): (out / f"{name}.svg").write_text(draw(s))
rows = ["| Wire | Net | Holes (column,row), in order |", "|---|---|---|"]
rows += [f"| {i} | {n} | " + " → ".join(f"{a},{b}" for a, b in p) + " |" for i, n, p in WIRES]
(out / "wire_list.md").write_text("# Wire list\n\nWritten by `tools/draw.py` from the checked design. Holes are column,row as printed on the drawings.\n\n"
 "## Top side, insulated wire\n| Wire | Net | Path |\n|---|---|---|\n| W1 | 3V3 | " + " → ".join(f"{a},{b}" for a, b in W1_PATH) +
 " |\n\nSolder W1 only at its two ends.\n\n## Solder side, bare wire\nSolder at the ends, the corners and every part leg the wire passes.\n\n" + "\n".join(rows) + "\n\n"
 "## Where each part leg goes\n| Part | Value | Legs |\n|---|---|---|\n" + "\n".join(f"| {r} | {v} | " + (", ".join(f"{p}: {x},{y}" for p, (x, y) in ps.items()) if r != "U1" else "pin 19 (5V) at 3,19 to pin 1 (3V3) at 21,19") + " |" for r, (v, ps) in PARTS.items()) + "\n")
