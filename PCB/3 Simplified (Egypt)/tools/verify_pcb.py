"""Rebuilds connectivity of the single-layer board from copper shapes alone and compares it with CIRCUIT.md."""
import sys, json, itertools, hashlib
from shapely.geometry import LineString, box
from shapely.ops import unary_union
from design import *
d = json.load(open(sys.argv[1])); quiet = len(sys.argv) > 2
def pad(c, s):
    r = min(s) / 2; h = (max(s) / 2 - r); x, y = c
    a = ((x - h, y), (x + h, y)) if s[0] > s[1] else ((x, y - h), (x, y + h))
    return LineString(a if h else [(x, y), (x, y + 1e-6)]).buffer(r, 32)
bad = []
bot = [LineString([a, c]).buffer(w / 2, 32) for l, a, c, w in d["tracks"] if l == "B.Cu"]
pads = [(f"{r}.{n}", pad(c, s), c, dr, s) for r, n, c, s, dr, f, bk, _ in d["pads"] if bk]
u = unary_union(bot + [p[1] for p in pads]); isl = list(u.geoms)
where = {n: next(i for i, g in enumerate(isl) if g.intersects(p)) for n, p, *_ in pads}
assert {n: 0 for n, *_ in pads}.keys() == where.keys() and len(pads) == len(where)
par = list(range(len(isl)))
par[where["W1.1"]] = where["W1.2"]                      # the wire link
g = {}
for n, i in where.items():
    if not n.startswith("W1"): g.setdefault(par[i], set()).add(n)
got = {frozenset(x) for x in g.values()}
used = set().union(*EXPECTED.values())
want = set(EXPECTED.values()) | {frozenset([n]) for n in where if n not in used and not n.startswith("W1")}
bad += [f"wrong group {sorted(x)}" for x in got ^ want]
if hashlib.sha256(circuit_table().encode()).hexdigest()[:16] != CIRCUIT_SHA: bad.append("CIRCUIT.md changed")
top = [t for t in d["tracks"] if t[0] == "F.Cu"]
if len(top) != len(W1_PATH) - 1 or d["vias"]: bad.append("top layer holds more than the wire link")
gap = min(a.distance(b) for a, b in itertools.combinations(isl, 2))
ring = min((min(s) - dr) / 2 for *_, dr, s in pads)
edge = u.distance(box(*d["edge"]).exterior)
ox, oy = 40, 40; A = box(ox + ANTENNA[0]*P, oy + ANTENNA[1]*P, ox + ANTENNA[2]*P, oy + ANTENNA[3]*P)
if any(t.intersects(A) for t in bot): bad.append("track under ESP32 antenna")
if gap < .6: bad.append(f"gap {gap:.2f}")
area = u.area
if bad: print("\n".join("FAIL " + b for b in bad)); sys.exit(1)
if not quiet:
    e = d["edge"]
    print(f"PASS single layer: {len(EXPECTED)} nets match CIRCUIT.md, 1 wire link, no vias\n"
          f"smallest gap {gap:.2f} mm, thinnest track {min(t[3] for t in d['tracks']):.1f} mm, thinnest pad ring {ring:.2f} mm, "
          f"copper to edge {edge:.2f} mm, smallest hole {min(p[3] for p in pads):.1f} mm, board {e[2]-e[0]:.1f} x {e[3]-e[1]:.1f} mm")
