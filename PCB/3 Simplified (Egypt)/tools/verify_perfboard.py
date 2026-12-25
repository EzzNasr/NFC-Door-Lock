"""Checks the perfboard wiring by geometry only: wire net labels are not trusted."""
import hashlib, itertools, sys
from design import *

def holes(pts):
    out = []
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        assert x0 == x1 or y0 == y1, f"diagonal wire {pts}"
        n = max(abs(x1 - x0), abs(y1 - y0)); assert n, pts
        out += [(x0 + (x1 - x0) * i // n, y0 + (y1 - y0) * i // n) for i in range(n + 1)]
    return set(out)

def groups(wires, jumpers=JUMPERS):
    par = {}
    def f(a):
        par.setdefault(a, a)
        while par[a] != a: a = par[a]
        return a
    for _, _, pts in wires:
        h = sorted(holes(pts))
        for a in h: par[f(a)] = f(h[0])
    for _, a, b in jumpers.values(): par[f(a)] = f(b)
    g = {}
    for ref, (_, pins) in PARTS.items():
        for p, h in pins.items(): g.setdefault(f(h), set()).add(f"{ref}.{p}")
    return {frozenset(v) for v in g.values()}, f

def expected():
    e = set(EXPECTED.values()); used = set().union(*e)
    allp = {f"{r}.{p}" for r, (_, ps) in PARTS.items() for p in ps}
    assert used <= allp, used - allp
    return e | {frozenset([p]) for p in allp - used}

def clash():
    from shapely.geometry import box, Point
    s = {r: box(*b[1:]) if b[0] == "r" else Point(b[1], b[2]).buffer(b[3] / 2 / P) for r, b in BODIES.items()}
    from shapely.geometry import LineString
    s["W1"] = LineString(W1_PATH).buffer(0.75 / P)      # 1.5 mm insulated wire
    return [(a, b) for a, b in itertools.combinations(s, 2) if s[a].intersection(s[b]).area > 1e-3]

if __name__ == "__main__":
    bad = []
    if hashlib.sha256(circuit_table().encode()).hexdigest()[:16] != CIRCUIT_SHA:
        bad.append("CIRCUIT.md netlist changed: compare it with EXPECTED in design.py")
    got, f = groups(WIRES); exp = expected()
    for g in got - exp: bad.append(f"wrong group {sorted(g)}")
    occ = {}
    for r, (_, ps) in PARTS.items():
        for p, h in ps.items(): occ.setdefault(h, []).append(f"{r}.{p}")
    for w, (_, a, b) in JUMPERS.items():
        for h in (a, b): occ.setdefault(h, []).append(w)
    bad += [f"two leads in hole {h}: {v}" for h, v in occ.items() if len(v) > 1]
    bad += [f"off board {h}" for h in occ if not (1 <= h[0] <= COLS and 1 <= h[1] <= ROWS)]
    pn = pin_nets()
    for i, net, pts in WIRES:       # labels used in the drawings must be right too
        real = {pn[f"{r}.{p}"] for r, (_, ps) in PARTS.items() for p, h in ps.items()
                if f(h) == f(pts[0]) and f"{r}.{p}" in pn}
        if real != {net}: bad.append(f"{i} labelled {net}, really {real}")
        bad += [f"{i} under ESP32 antenna at {h}" for h in holes(pts)
                if h[0] >= ANTENNA[0] and h[1] >= ANTENNA[1]]
    bad += [f"bodies overlap {c}" for c in clash()]
    # The check must notice a missing or a wrong wire
    miss = [w[0] for k, w in enumerate(WIRES) if groups(WIRES[:k] + WIRES[k+1:])[0] == exp]
    if miss: bad.append(f"removing {miss} was not noticed")
    if groups(WIRES + [("X", "", [(11, 13), (12, 13)])])[0] == exp: bad.append("added short not noticed")
    if groups(WIRES, {})[0] == exp: bad.append("missing jumper not noticed")
    print("\n".join("FAIL " + b for b in bad) or
          f"PASS perfboard: {len(EXPECTED)} nets, {len(WIRES)} solder-side wires, {len(JUMPERS)} jumper; "
          f"no shorts, no opens, bodies clear; each of the {len(WIRES)} single-wire removals is detected")
    sys.exit(bool(bad))
