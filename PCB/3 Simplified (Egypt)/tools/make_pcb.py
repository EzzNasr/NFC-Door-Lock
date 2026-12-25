"""Builds the single-layer board. Run with KiCad 9's Python: python3 make_pcb.py out.kicad_pcb"""
import sys, json, pcbnew
from pcbnew import VECTOR2I, FromMM
from design import *
OX, OY = 40.0, 40.0
mm = lambda x, y: VECTOR2I(FromMM(round(OX + x * P, 4)), FromMM(round(OY + y * P, 4)))
b = pcbnew.BOARD()
link = json.load(open(sys.argv[2]))          # symbol ids and unused-pin nets from the schematic
ds = b.GetDesignSettings()
# Local maker limit found in research is 0.6 mm; be coarser than that where possible.
ds.m_TrackMinWidth = FromMM(1.0); ds.m_MinClearance = FromMM(0.6)
ds.m_CopperEdgeClearance = FromMM(1.0); ds.m_HoleClearance = FromMM(0.5)
ds.m_HoleToHoleMin = FromMM(0.8); ds.m_ViasMinAnnularWidth = FromMM(0.35)
ds.m_MinThroughDrill = FromMM(0.8)
nc = ds.m_NetSettings.GetDefaultNetclass(); nc.SetClearance(FromMM(0.6)); nc.SetTrackWidth(FromMM(1.0))
nets = {}
for n in EXPECTED:
    nets[n] = pcbnew.NETINFO_ITEM(b, n); b.Add(nets[n])
pn = pin_nets()
DRILL = {"J1": 1.3, "J2": 1.5, "J3": 1.5, "SW1": 1.5, "D4": 1.1, "D5": 1.1, "D1": .9, "D2": .9, "D3": .9, "D6": .9,
         "R2": .9, "R3": .9, "R4": .9, "R5": .9, "W1": .9}
SIZE = {"J1": (3.0, 3.0), "J2": (3.0, 3.0), "J3": (3.0, 3.0), "SW1": (3.0, 3.0), "D4": (2.2, 2.2), "D5": (2.2, 2.2), "C1": (2.4, 2.4),
        "R2": (1.8, 1.8), "R3": (1.8, 1.8), "R4": (1.8, 1.8), "R5": (1.8, 1.8), "BZ1": (2.0, 2.0), "W1": (1.8, 1.8)}
both = pcbnew.LSET(); [both.AddLayer(l) for l in (pcbnew.F_Cu, pcbnew.B_Cu, pcbnew.B_Mask)]
bcu = pcbnew.LSET(); bcu.AddLayer(pcbnew.B_Cu); bcu.AddLayer(pcbnew.B_Mask)

def fp(ref, val, pins, prefix=None):
    f = pcbnew.FOOTPRINT(b); f.SetReference(ref); f.SetValue(val)
    xs = [h[0] for h in pins.values()]; ys = [h[1] for h in pins.values()]
    f.SetPosition(mm(xs[0], ys[0])); f.SetAttributes(pcbnew.FP_THROUGH_HOLE | pcbnew.FP_EXCLUDE_FROM_POS_FILES)
    f.SetFPID(pcbnew.LIB_ID("simple_board", ref))
    if ref in link["ids"]: f.SetPath(pcbnew.KIID_PATH("/" + link["ids"][ref]))
    else: f.SetAttributes(f.GetAttributes() | pcbnew.FP_BOARD_ONLY)
    b.Add(f)
    for num, h in pins.items():
        p = pcbnew.PAD(f); p.SetNumber(num)
        p.SetAttribute(pcbnew.PAD_ATTRIB_PTH); p.SetLayerSet(both if ref == "W1" else bcu)
        sx, sy = SIZE.get(ref, (1.8, 1.8))
        if ref in ("U1", "U1B", "M1", "J4"): sx, sy = 1.8, 2.3
        if ref == "U1": sy = 2.0
        if ref == "U1B": sy = 1.8
        p.SetShape(pcbnew.PAD_SHAPE_CIRCLE if sx == sy else pcbnew.PAD_SHAPE_OVAL)
        p.SetSize(VECTOR2I(FromMM(sx), FromMM(sy))); d = FromMM(DRILL.get(ref, 1.0))
        p.SetDrillSize(VECTOR2I(d, d)); p.SetPosition(mm(*h)); f.Add(p)
        n = JUMPERS[ref][0] if ref in JUMPERS else pn.get(f"{ref}.{num}")
        n = n or link["nc"].get(f"{ref}.{num}")
        if n and n not in nets: nets[n] = pcbnew.NETINFO_ITEM(b, n); b.Add(nets[n])
        if n: p.SetNet(nets[n])
    return f

def shape(par, kind, layer, a, c, w=0.15):
    s = pcbnew.PCB_SHAPE(par, kind); s.SetLayer(layer); s.SetWidth(FromMM(w))
    s.SetStart(a); s.SetEnd(c); par.Add(s); return s
def text(par, t, x, y, layer=pcbnew.F_SilkS, size=1.0, rot=0, mirror=False, thick=None):
    o = pcbnew.PCB_TEXT(par); o.SetText(t); o.SetLayer(layer); o.SetPosition(mm(x, y))
    o.SetTextSize(VECTOR2I(FromMM(size), FromMM(size))); o.SetTextThickness(FromMM(thick or size * .15))
    o.SetTextAngleDegrees(rot); o.SetMirrored(mirror); par.Add(o)

LABEL = {"J1": (11, 1.45), "D5": (5.1, 4.9), "R5": (9, 7), "D6": (8.6, 5.7),
 "D4": (12, 6), "C1": (18, 6.5), "M1": (20, 10), "J4": (4.5, 14.9), "BZ1": (13.2, 13), "R2": (15, 16), "R3": (16, 17),
 "R4": (17, 18), "D1": (18.6, 13.5), "D2": (21.6, 13.5), "D3": (22, 15.3), "U1": (12, 22.6), "U1B": (12, 27)}
fps = {r: fp(r, v, pins) for r, (v, pins) in PARTS.items()}
for w, (_, a, c) in JUMPERS.items():
    f = fps[w] = fp(w, "insulated wire", {"1": a, "2": c})
    # The wire link is drawn on F.Cu so that DRC checks it. F.Cu is never etched.
    for p, q in zip(W1_PATH, W1_PATH[1:]):
        t = pcbnew.PCB_TRACK(b); t.SetLayer(pcbnew.F_Cu); t.SetWidth(FromMM(1.0)); t.SetStart(mm(*p)); t.SetEnd(mm(*q)); t.SetNet(nets["3V3"]); b.Add(t)
        shape(b, pcbnew.SHAPE_T_SEGMENT, pcbnew.F_SilkS, mm(*p), mm(*q), .2)
    text(b, "W1 wire", 10.6, 15.45, size=.8)
sup = {}
for i, (name, row) in enumerate(SECOND_ROW.items()):
    for k in range(19): sup[f"{20 + k}{'ab'[i]}"] = (3 + k, row)
fps["U1B"] = fp("U1B", "support header, fit ONE row", sup)
for r, f in fps.items():
    f.Value().SetVisible(False)
    t = f.Reference(); t.SetTextSize(VECTOR2I(FromMM(.9), FromMM(.9))); t.SetTextThickness(FromMM(.14))
    if r in LABEL: t.SetPosition(mm(*LABEL[r]))
    else: t.SetVisible(False)
    if r in BODIES:
        q = BODIES[r]
        if r in ("D4", "D5"): shape(b, pcbnew.SHAPE_T_SEGMENT, pcbnew.F_SilkS, mm(q[1], q[4] - .35), mm(q[3], q[4] - .35), .6)
        if q[0] == "r": shape(b, pcbnew.SHAPE_T_RECT, pcbnew.F_SilkS, mm(q[1], q[2]), mm(q[3], q[4]))
        else: shape(b, pcbnew.SHAPE_T_CIRCLE, pcbnew.F_SilkS, mm(q[1], q[2]), mm(q[1] + q[3] / 2 / P, q[2]))
for net, w, pts in TRACKS:
    for a, c in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b); t.SetLayer(pcbnew.B_Cu); t.SetWidth(FromMM(w))
        t.SetStart(mm(*a)); t.SetEnd(mm(*c)); t.SetNet(nets[net]); b.Add(t)
x0, y0, x1, y1 = BOARD
shape(b, pcbnew.SHAPE_T_RECT, pcbnew.Edge_Cuts, mm(x0, y0), mm(x1, y1), .1)
for i, h in enumerate(MOUNT):
    f = pcbnew.FOOTPRINT(b); f.SetReference(f"H{i+1}"); f.SetFPID(pcbnew.LIB_ID("simple_board", "Hole_3.2mm")); fps[f"H{i+1}"] = f; f.SetValue("3.2 mm hole"); f.SetPosition(mm(*h))
    f.SetAttributes(pcbnew.FP_BOARD_ONLY | pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_EXCLUDE_FROM_POS_FILES); b.Add(f)
    f.Reference().SetVisible(False); f.Value().SetVisible(False)
    p = pcbnew.PAD(f); p.SetAttribute(pcbnew.PAD_ATTRIB_NPTH); p.SetShape(pcbnew.PAD_SHAPE_CIRCLE)
    p.SetSize(VECTOR2I(FromMM(3.2), FromMM(3.2))); p.SetDrillSize(VECTOR2I(FromMM(3.2), FromMM(3.2)))
    p.SetPosition(mm(*h)); f.Add(p)
z = pcbnew.ZONE(b); z.SetIsRuleArea(True); z.SetDoNotAllowTracks(True); z.SetDoNotAllowCopperPour(True)
z.SetDoNotAllowVias(True); z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
z.SetLayerSet(pcbnew.LSET.AllCuMask()); z.SetZoneName("ESP32 antenna")
a = ANTENNA; o = z.Outline(); o.NewOutline()
for x, y in ((a[0], a[1]), (a[2], a[1]), (a[2], a[3]), (a[0], a[3])): o.Append(mm(x, y))
b.Add(z)
for t, x, y, s in (("SWITCH", 5, 1.05, .9), ("G", 6, 13, .9), ("V", 7, 13, .9), ("D", 8, 13, .9), ("C", 9, 13, .9), ("TYPE C +", 7.6, 3.05, .9), ("TYPE C -", 16.4, 2, .9), ("+", 10, 3.05, .9), ("-", 12, 3.05, .9), ("SMART NFC LOCK - SIMPLIFIED (EGYPT)", 11.5, 21.2, 1.1), ("+", 19.2, 8, 1.2), ("S", 19, 12.05, .9),
                   ("+", 20, 12.05, .9), ("-", 21, 12.05, .9), 
                   ("ANTENNA THIS END: no metal", 22.9, 24.3, .9), ("+", 15.6, 14.2, 1.1), ("+", 18.6, 14.2, 1.1), ("+", 21.6, 14.2, 1.1), ("+", 5.6, 6.2, 1.1), ("USB THIS END", 8, 26.5, .9), ("+", 11, 11, 1.2),
                   ("22.86", 1.6, 28, .85), ("25.40", 1.6, 29, .85)):
    text(b, t, x, y, size=s, rot=90 if t.startswith("ANT") else 0)
text(b, "SOLDER SIDE", 12.45, 22.44, pcbnew.B_Cu, 4.2, 0, True, 1.0)   # copper text: 1.0 mm lines, like the thinnest track
pcbnew.SaveBoard(sys.argv[1], b)
import os
lib = os.path.join(os.path.dirname(os.path.abspath(sys.argv[1])), "simple_board.pretty"); os.makedirs(lib, exist_ok=True)
seed = os.path.join(lib, "seed.kicad_mod"); open(seed, "w").write('(footprint "seed" (version 20241229) (generator "pcbnew") (layer "F.Cu"))\n')   # KiCad needs one file to recognise the folder
for f in list(b.GetFootprints()):
    name = str(f.GetFPID().GetLibItemName()); g = pcbnew.Cast_to_FOOTPRINT(f.Duplicate()); g.SetPosition(pcbnew.VECTOR2I(0, 0)); g.SetFPID(pcbnew.LIB_ID("", name))
    g.SetPath(pcbnew.KIID_PATH()); [p.SetNetCode(0) for p in g.Pads()]
    pcbnew.FootprintSave(lib, g)
os.remove(seed)
print("saved", sys.argv[1])
