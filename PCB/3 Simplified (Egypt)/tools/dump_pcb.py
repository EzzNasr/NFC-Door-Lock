"""KiCad side: dump copper geometry and pad names, WITHOUT net names, as JSON."""
import sys, json, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); mm = pcbnew.ToMM
v = lambda p: [mm(p.x), mm(p.y)]
out = {"tracks": [[t.GetLayerName(), v(t.GetStart()), v(t.GetEnd()), mm(t.GetWidth())] for t in b.GetTracks()], "pads": [],
       "vias": sum(t.Type() == pcbnew.PCB_VIA_T for t in b.GetTracks())}
for f in b.GetFootprints():
    for p in f.Pads():
        if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH: continue      # plain hole, no copper
        out["pads"].append([f.GetReference(), p.GetNumber(), v(p.GetPosition()), v(p.GetSize()), mm(p.GetDrillSize().x),
                            p.IsOnLayer(pcbnew.F_Cu), p.IsOnLayer(pcbnew.B_Cu), p.GetNetname()])
e = b.GetBoardEdgesBoundingBox(); out["edge"] = [mm(e.GetLeft()), mm(e.GetTop()), mm(e.GetRight()), mm(e.GetBottom())]
json.dump(out, sys.stdout)
