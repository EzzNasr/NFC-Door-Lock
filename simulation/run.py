#!/usr/bin/env python3
"""Runs every SPICE check of the door lock circuit. Needs ngspice, numpy, matplotlib.
Usage: python3 run.py      Writes netlists/*.cir, plots/*.png and results.txt. Assumptions: README.md"""
import os, subprocess, tempfile
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE)
os.makedirs("netlists", exist_ok=True); os.makedirs("plots", exist_ok=True)

MODELS = """* diode models: common published values, typical parts
.model D1N5819 D(IS=31.7u RS=0.051 N=1.373 CJO=110p M=0.35 VJ=0.35 BV=40 IBV=1m TT=5n)
.model D1N4148 D(IS=2.52n RS=0.568 N=1.752 CJO=4p M=0.4 TT=20n BV=100 IBV=100u)
.model D1N4007 D(IS=7.03n RS=0.0342 N=1.808 CJO=10p M=0.333 VJ=0.7 BV=1000 IBV=5u TT=10u)
"""
def sim(name, body, out, tran):
    """run one transient, return dict of arrays"""
    with tempfile.TemporaryDirectory() as d:
        deck = f"* {name}\n{MODELS}{body.strip()}\n.options reltol=1e-4\n.tran {tran}\n.end\n"
        open(f"netlists/{name}.cir", "w").write(deck)
        vecs = " ".join(out.values())
        ctl = f"* driver\nset wr_singlescale\nset wr_vecnames\nsource {HERE}/netlists/{name}.cir\nrun\nwrdata {d}/o.txt {vecs}\nquit\n"
        open(f"{d}/c.sp", "w").write(f"* wrapper\n.control\n{ctl[9:]}.endc\n.end\n")
        r = subprocess.run(["ngspice", "-b", f"{d}/c.sp"], capture_output=True, text=True, timeout=110)
        if not os.path.exists(f"{d}/o.txt"): raise RuntimeError(name + r.stdout[-1500:] + r.stderr[-1500:])
        a = np.loadtxt(f"{d}/o.txt", skiprows=1)
    res = {"t": a[:, 0]}
    for i, k in enumerate(out): res[k] = a[:, i + 1]
    return res

LOG = []
def say(s=""): LOG.append(s); print(s)

# ------------------------------------------------------------------ 1. 5 V rail
LDO_DROP, V33_MIN = 1.1, 3.0
CASES = {  # name: (steady mA for ESP32 + PN532 + LED, Wi-Fi burst mA, extra servo start spike mA)
    "A": (166, 0, 0), "B": (256, 330, 0), "C": (256, 330, 600)}
def rail(path, rc, cap, case):
    base, wifi, spk = CASES[case]
    ser = {"usb": "Dser b rail D1N5819   ; the DevKit's own Schottky (assumed)", "adapter": "D5 b rail D1N5819", "link": "Rlink b rail 0.01   ; D5 replaced by a wire"}[path]
    c = f"C1 rail c1 {cap}u IC=4.6\nResr c1 0 0.1\n" if cap else ""
    return f"""* supply: {path}. Load case {case}
Vsrc src 0 5
Rcable src a {rc}
Lcable a b 1u
{ser}
Cdevkit rail 0 10u
{c}* ESP32, PN532, power LED; Wi-Fi bursts of 1 ms every 10 ms
Iesp rail 0 DC {base}m PULSE({base}m {base+wifi}m 5m 10u 10u 1m 10m)
* servo stalls at 20 ms for 60 ms
Iservo rail 0 PULSE(10m 600m 20m 50u 50u 60m 1)
Istart rail 0 PULSE(0 {spk}m 20m 20u 20u 300u 5m)
* AMS1117-3.3 on the DevKit: follows the input minus {LDO_DROP} V, never above 3.3 V
B33 v33 0 V=min(3.3, max(0, V(rail)-{LDO_DROP}))
R33 v33 0 1meg"""
RC = {0.2: "good short cable", 0.5: "ordinary cable", 1.0: "thin or long cable"}
jobs = {(p, k, r, c): (f"rail_{p}_case{k}_{r}ohm_{c}uF", rail(p, r, c, k), {"v": "v(rail)", "v33": "v(v33)"}, "10u 100m 0 10u")
        for p in ("usb", "adapter", "link") for k in CASES for r in RC for c in (0, 470, 1000)}
# --------------------------------------------------- 2. servo PWM, 3. LED sweep, 4. spike, 5. backfeed
def pwm(us, load): return f"""* GPIO 26: 3.3 V, 30 ohm output resistance (assumed); 50 Hz, {us} us pulse; servo input 50 k
Vg g 0 PULSE(0 3.3 1m 20n 20n {us}u 20m)
Rg g sig 30
{load}
Rservo sig 0 50k"""
BAD = "* fault: C1 1000 uF on the servo signal\nC1 sig e 1000u IC=0\nResr e 0 0.1"
OK = "* corrected: only wire and pin capacitance\nCw sig 0 100p"
for us in (499, 1450):
    for k, l in (("fault", BAD), ("fixed", OK)):
        jobs["pwm", us, k] = (f"pwm_{us}us_{k}", pwm(us, l), {"v": "v(sig)", "i": "i(vg)"}, "5u 600m 0 5u UIC" if k == "fault" else "2u 45m 0 2u UIC")
LED = {"red": (2.0, 1.9), "yellow": (2.1, 1.9), "green": (2.2, 1.9), "white": (3.1, 2.7)}   # V at 20 mA, V at 1 mA
def ledmodel(n):
    v20, v1 = LED[n]; rs = 5.0; nvt = (v20 - v1 - rs * 19e-3) / np.log(20); nvt = max(nvt, 0.035)
    return nvt, 1e-3 / np.exp((v1 - rs * 1e-3) / nvt), rs
for n in LED:
    for R in (470, 500, 100):
        src, ro = (4.6, 0) if n == "red" else (3.3, 30)
        N, IS, rs = ledmodel(n)
        jobs["led", n, R] = (f"led_{n}_{R}ohm", f"""* {n} LED: {LED[n][0]} V at 20 mA, {LED[n][1]} V at 1 mA (typical)
.model LEDX D(IS={IS:.4g} N={N/0.02585:.4g} RS={rs})
Vs s 0 {src}
Rout s a {ro or 0.001}
R1 a k {R}
D1 k 0 LEDX""", {"i": "i(vs)"}, "1u 10u")
def spike(kind, diode, cap):
    d = f"D4 0 rail {diode}" if diode else "* no D4"
    c = f"C1 rail c1 {cap}u IC=4.6\nResr c1 0 0.1" if cap else "* no C1"
    # pull: supply cut while motor current still flows out of the rail; push: bridge returns motor current into the rail
    n = "rail 0" if kind == "pull" else "0 rail"
    return f"""* {kind}: motor winding 1 mH, 8.3 ohm, 600 mA at t=0 (assumed SG90 values)
Lm {n.split()[0]} m 1m IC=0.6
Rm m {n.split()[1]} 8.3
{d}
{c}
Cdevkit rail 0 10u IC=4.6
Resp rail 0 {'1k' if kind=='pull' else '25'}"""
for kind in ("pull", "push"):
    for d in (None, "D1N4148", "D1N4007", "D1N5819"):
        for c in (0, 1000):
            jobs["spike", kind, d, c] = (f"spike_{kind}_{d or 'noD4'}_{'C1' if c else 'noC1'}", spike(kind, d, c), {"v": "v(rail)", "id": "@d4[id]" if d else "v(rail)"}, "0.2u 3m 0 0.2u UIC")
for d5 in (0, 1):
    jobs["back", d5] = (f"backfeed_{'D5' if d5 else 'noD5'}", f"""* USB plugged in, switch on, adapter lead out of the wall: 1 k stands for the dead adapter
Vusb u 0 5
Rc u a 0.5
Dusb a rail D1N5819
Rload rail 0 18
{'D5 j1 rail D1N5819' if d5 else 'Rlink j1 rail 0.01'}
Radapter j1 0 1k""", {"v": "v(j1)"}, "10u 1m")
with ThreadPoolExecutor(4) as ex:
    R = dict(zip(jobs, ex.map(lambda j: sim(*j), jobs.values())))

say("1. 5 V RAIL, 600 mA servo stall for 60 ms")
say("   Case A: Wi-Fi off, as on the tested breadboard. Case B: A + Wi-Fi on. Case C: B + 300 us 600 mA start spikes")
say(f"   Each cell: lowest 5 V rail, then PASS if the ESP32's own supply stays at {V33_MIN} V or more (regulator drop {LDO_DROP} V)")
say("   supply                 case  cable     no C1          470 uF         1000 uF")
for p, nm in (("usb", "USB"), ("adapter", "adapter, D5 fitted"), ("link", "adapter, link for D5")):
    for k in CASES:
        for r in RC:
            cells = []
            for c in (0, 470, 1000):
                x = R[p, k, r, c]; m = x["t"] > 4e-3
                cells.append(f"{x['v'][m].min():.2f} V {'PASS' if x['v33'][m].min() >= V33_MIN else 'FAIL'}")
            say(f"   {nm:21}  {k}     {r} ohm   " + "    ".join(cells))
say(); say("2. SERVO SIGNAL ON GPIO 26 (servo needs a clear pulse, about 2 V or more, once every 20 ms)")
for us in (499, 1450):
    for k in ("fault", "fixed"):
        x = R["pwm", us, k]; m = x["t"] > x["t"][-1] - .02
        tr = x["v"][m].max() - x["v"][m].min(); ip = -x["i"].min() * 1e3
        w = 0
        hi = x["v"][m] > 1.65; w = np.trapezoid(hi.astype(float), x["t"][m]) * 1e6 if hasattr(np, "trapezoid") else np.trapz(hi.astype(float), x["t"][m]) * 1e6
        say(f"   {us:5} us  C1 {'on signal' if k=='fault' else 'moved    '}  high {x['v'][m].max():5.3f} V  low {x['v'][m].min():5.3f} V  pulse seen {w:5.0f} us  peak GPIO current {ip:6.1f} mA  {'PASS' if abs(w-us)<20 and ip<40 else 'FAIL'}")
say(); say("3. LED CURRENT (mA)     470 ohm   500 ohm   100 ohm")
for n in LED:
    say(f"   {n:8} {'(+5V rail)' if n=='red' else '(GPIO)    '}   " + "   ".join(f"{-R['led',n,r]['i'][-1]*1e3:6.2f} " for r in (470, 500, 100)))
say(); say("4. MOTOR SPIKE ON THE RAIL (600 mA in a 1 mH winding). Rail starts at 4.6 V")
say("   With C1 there is no spike: the rail only runs down slowly as the motor empties C1 (3 ms shown).")
say("   D4        C1       supply cut: lowest V   current pushed back: highest V")
for d in (None, "D1N4148", "D1N4007", "D1N5819"):
    for c in (0, 1000):
        say(f"   {(d or 'none')[-6:]:8}  {'1000uF' if c else 'none  '}   {R['spike','pull',d,c]['v'].min():6.2f}                 {R['spike','push',d,c]['v'].max():6.2f}")
say(); say("5. USB IN, ADAPTER UNPLUGGED FROM THE WALL: voltage on the adapter lead")
say(f"   without D5 {R['back',0]['v'][-1]:.2f} V   with D5 {R['back',1]['v'][-1]:.2f} V")
open("results.txt", "w").write("\n".join(LOG) + "\n")

# ------------------------------------------------------------------ plots
C = ["#257de0", "#f47230", "#00b894"]; INK, MUTE, GRID, SURF = "#191919", "#666666", "#e7e7e7", "#ffffff"
plt.rcParams.update({"font.size": 10, "axes.edgecolor": GRID, "axes.labelcolor": MUTE, "xtick.color": MUTE, "ytick.color": MUTE, "text.color": INK,
    "axes.axisbelow": True, "axes.grid": True, "grid.color": GRID, "grid.linewidth": .7, "axes.spines.top": False, "axes.spines.right": False, "figure.facecolor": SURF, "axes.facecolor": SURF,
    "axes.titlesize": 11, "axes.titleweight": "bold", "axes.titlelocation": "left", "lines.linewidth": 2, "legend.frameon": False})
def save(f, n): f.savefig(f"plots/{n}.png", dpi=150); plt.close(f)
f, ax = plt.subplots(1, 3, figsize=(12, 4.3), sharey=True, layout="constrained")
for a, r in zip(ax, RC):
    for c, col in zip((0, 470, 1000), C):
        x = R["usb", "C", r, c]; m = (x["t"] > .015) & (x["t"] < .040)
        a.plot(x["t"][m] * 1e3, x["v"][m], color=col, label=f"C1 {c} uF" if c else "no C1")
    a.axhline(V33_MIN + LDO_DROP, color=MUTE, ls="--", lw=1); a.set_title(f"{r} ohm: {RC[r]}"); a.set_xlabel("time (ms)")
ax[0].text(15, V33_MIN + LDO_DROP - .07, "ESP32 needs the rail above this", color=MUTE, fontsize=9); ax[0].set_ylabel("5 V rail (V)"); ax[2].legend(loc="upper right")
f.suptitle("USB power, Wi-Fi on, servo stalls at 20 ms (case C): C1 smooths short dips but not a long stall", x=.01, ha="left"); save(f, "rail_stall")
f, ax = plt.subplots(1, 2, figsize=(12, 3.9), sharey=True, layout="constrained")
for a, k, t in zip(ax, ("fault", "fixed"), ("C1 on the signal (old schematic)", "C1 moved to +5V (corrected)")):
    x = R["pwm", 1450, k]; t0 = x["t"][-1] - .044 if k == "fault" else 0; m = x["t"] >= t0
    a.plot((x["t"][m] - t0) * 1e3, x["v"][m], color=C[0]); a.set_title(t); a.set_xlabel("time (ms)"); a.set_ylim(-.1, 3.6)
ax[0].text(1, .45, "the servo sees no pulse", color=MUTE); ax[0].set_ylabel("GPIO 26 (V)"); save(f, "servo_pwm")
f, ax = plt.subplots(1, 2, figsize=(12, 4.2), layout="constrained")
for a, k, t in zip(ax, ("pull", "push"), ("Supply cut while the motor still pulls current", "Motor pushes current back into the rail")):
    for (d, c, l), col in zip(((None, 0, "no D4, no C1"), ("D1N5819", 0, "D4 only"), ("D1N5819", 1000, "D4 and C1")), C):
        x = R["spike", k, d, c]; m = x["t"] < 1.0e-3
        a.plot(x["t"][m] * 1e3, x["v"][m], color=col, label=l, ls="--" if l == "D4 only" else "-", zorder=3 if l == "D4 only" else 2)
    a.set_title(t); a.set_xlabel("time (ms)"); a.legend()
ax[0].set_ylabel("5 V rail (V)"); save(f, "motor_spike")
f, a = plt.subplots(figsize=(7, 3.2), layout="constrained")
v = [-R["led", n, 470]["i"][-1] * 1e3 for n in LED]; b = a.barh(list(LED)[::-1], v[::-1], color=C[0], height=.5); a.bar_label(b, fmt="%.1f mA", padding=4, color=INK)
a.grid(axis="y", visible=False); a.set_xlabel("LED current with 470 ohm (mA)"); a.set_title("All LED currents are safe; white will be the dimmest"); a.set_xlim(0, max(v) * 1.2); save(f, "led_current")
