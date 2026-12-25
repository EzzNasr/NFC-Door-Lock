"""Compares the netlist KiCad exports from the schematic with CIRCUIT.md."""
import sys, re
from design import *
t = open(sys.argv[1], encoding="utf-8").read(); got = {}
for m in re.finditer(r'\(net \(code "\d+"\) \(name "([^"]*)"\)(.*?)(?=\(net \(code|\Z)', re.sub(r"\s+", " ", t), re.S):
    got[m[1]] = frozenset(f"{a}.{b}" for a, b in re.findall(r'\(node \(ref "([^"]+)"\) \(pin "([^"]+)"\)', m[2]))
real = {k: v for k, v in got.items() if len(v) > 1}
if real != EXPECTED:
    for k in real.keys() | EXPECTED.keys():
        if real.get(k) != EXPECTED.get(k): print("FAIL schematic net", k, sorted(real.get(k, [])), "expected", sorted(EXPECTED.get(k, [])))
    sys.exit(1)
print(f"PASS schematic: {len(real)} nets match CIRCUIT.md")
