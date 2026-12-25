"""Checks for the wide fork and the outside key release, on the real part shapes.

    python checks.py          writes ../checks/results.json and motion.json (under a minute on four cores)
All results are calculations. Nothing here is a physical test.
"""
import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path
import numpy as np
import upgrade as up
from upgrade import u, C, lock, p

sys.path.insert(0, str(Path(lock.__file__).parent))
import importlib.util
_s = importlib.util.spec_from_file_location("lock_checks", Path(lock.__file__).parent / "checks.py")
lc = importlib.util.module_from_spec(_s)
_s.loader.exec_module(lc)                    # the lock's own magnet, weight and friction formulas
m3, hit, rot = lc.m3, lc.hit, lc.rot
OUT = Path(__file__).resolve().parent.parent / "checks"

DOOR_X, DOOR_Y, DOOR_Z = 3.0, 4.0, (-2.0, 5.0)     # door position errors to survive after fitting, mm
MU = lc.MU
E_PETG = 2000.0                              # MPa, assumed
PARK_ERR = 2.5                               # degrees, servo parking error to survive


@lru_cache(None)
def M():
    parts = {**up.CHANGED, **up.NEW, **up.BATTERY, **up.SAME, **up.BOUGHT, **up.IN_TRAY}
    m = {}
    for k, f in parts.items():
        s = f()
        m[k] = sum((lc.to_manifold(up.cq.Workplane(obj=q)) for q in s.solids().vals()), m3.Manifold())
    m["hook_all"] = m["hook"] + m["lift_bar"] + m["bar_screws"]
    m["fork_all"] = m["fork"] + m["horn"]
    m["lever_all"] = m["key_hub"] + m["key_lever"] + m["key_cap"]
    m["frame_side"] = m["base"] + m["front_plate"] + m["servo_bracket"] + m["servo"]
    if up.PIVOT_TURNS:
        m["hook_all"] += m["bolt"]
    else:
        m["frame_side"] += m["bolt"]
    m["door_leaf"] = m3.Manifold.cube([800, 600, 40]).translate([p.door_edge, -300, -40])
    return m


def lever(phi, d=(0, 0, 0)):
    return M()["lever_all"].translate([-C[0], -C[1], 0]).rotate([0, 0, phi]).translate([C[0] + d[0], C[1] + d[1], d[2]])


def hook_from_lever(phi, dx=0.0, dy=0.0):
    """Hook angle at which the bar's lower face just rests on the pin (None: pin not under the bar)."""
    x = C[0] + dx + u.arm * math.cos(math.radians(phi))
    y = C[1] + dy + u.arm * math.sin(math.radians(phi))
    r = math.hypot(x, y)
    off = u.bar_y - u.pin_d / 2
    th = math.degrees(math.atan2(y, x) - math.asin(off / r))
    along = math.sqrt(r * r - off * off)
    return th, along


# ---- jobs ------------------------------------------------------------------
def job_servo(th):
    """Every place the fork can be with the hook at th, against everything else."""
    r = {}
    h, pg = rot(M()["hook_all"], th), rot(M()["release_peg"], th)
    for k in ("frame_side", "ring", "key_plate"):
        r["hook-" + k] = hit(h, M()[k]); r["peg-" + k] = hit(pg, M()[k])
    for d in ((0, 0, 0), (-DOOR_X, -DOOR_Y, DOOR_Z[0]), (-DOOR_X, DOOR_Y, DOOR_Z[1]), (-DOOR_X, -DOOR_Y, DOOR_Z[1]), (DOOR_X, DOOR_Y, DOOR_Z[0])):
        r["hook-lever at rest"] = max(r.get("hook-lever at rest", 0), hit(h, lever(u.home, d)))
        r["hook-key plate, door off"] = max(r.get("hook-key plate, door off", 0), hit(h, M()["key_plate"].translate(d)))
    lo, hi = max(u.f_lock, th - u.play + 0.3), min(u.f_unlock, th + u.play - 0.3)
    for f in np.linspace(lo, hi, 7):
        fk = rot(M()["fork_all"], f)
        for k, o in (("frame_side", M()["base"] + M()["front_plate"] + M()["servo_bracket"] + rot(M()["bolt"], th if up.PIVOT_TURNS else 0)), ("peg", pg), ("hook", h), ("lever at rest", lever(u.home))):
            r["fork-" + k] = max(r.get("fork-" + k, 0), hit(fk, o))
    return th, r


def job_parked(e):
    """Fork parked (with an error of e degrees): can the hook go all the way by hand or key?"""
    fk = rot(M()["fork_all"], u.park + e)
    return e, max(hit(fk, rot(M()["release_peg"], t)) for t in np.arange(0, p.travel + 0.1, 2))


def lift(d, clash=True):
    """Turn the key from rest to the stop with the door off by d. Returns hook end angle, overtravel and overlap."""
    worst, th = 0.0, 0.0
    end = 0.0
    r_used = []
    for phi in np.arange(u.home, u.end - 0.1, -3.0):
        t, along = hook_from_lever(phi, d[0], d[1])
        if along <= u.bar_r1 + 0.5 and t > th:
            th = min(t, p.travel); end = max(end, t); r_used.append(along)
        if clash:
            q = lever(phi, d)
            # the pin rests on the bar, so the hook is tried a hair above it
            h = rot(M()["hook_all"] + M()["release_peg"], min(th + 0.3, p.travel) if th > 0 else 0)
            if end <= p.travel:
                worst = max(worst, hit(q, h))
            worst = max(worst, hit(q, M()["frame_side"]), hit(q, M()["ring"].translate(d)), hit(q, rot(M()["fork_all"], u.park)))
    return end, worst, (min(r_used), max(r_used)) if r_used else None


def job_lift(d):
    return d, lift(d)


def job_back(_):
    """Key turned back to rest while the magnet keeps the hook up."""
    h = rot(M()["hook_all"] + M()["release_peg"], p.travel)
    return max(hit(lever(f), h) for f in np.arange(-180, u.home + 0.1, 4))


def job_open(a):
    """Hook up, door swinging open with the lever at rest and with the key still turned."""
    phi, dz = a
    h = rot(M()["hook_all"] + M()["release_peg"], p.travel) + M()["frame_side"]
    g = lever(phi, (0, 0, dz)) + (M()["key_plate"] + M()["ring"] + M()["door_leaf"]).translate([0, 0, dz])
    w = 0
    for o in (0, 0.5, 1, 2, 3, 5, 8, 12, 20, 40):
        w = max(w, hit(g.translate([-860, 0, 40]).rotate([0, o, 0]).translate([860, 0, -40]), h))
    return a, w


def job_fixed(_):
    a = M()
    pl, lv = a["key_plate"], lever(u.home)
    return {"lever-key plate, whole turn": max(hit(lever(f), pl) for f in np.arange(u.home, u.end - 0.1, -3)),
            "lever-back plate, whole turn": max(hit(lever(f), a["cylinder"]) for f in np.arange(u.home, u.end - 0.1, -6)),
            "key plate-ring": hit(pl, a["ring"]), "battery and boards-tray": hit(a["battery"] + a["boards"], a["battery_tray"] + a["battery_strap"]),
            "tray-lock": hit((a["battery_tray"] + a["battery_strap"]).translate(list(up.TRAY_AT)), a["frame_side"]),
            "self test: 6 degrees past the stop is a clash": hit(lever(u.end - 6), pl) > 1 and hit(lever(u.home + 6), pl) > 1}


def job_ring(d):
    """The lock still finds the ring with the lift bar fitted (door off, as in the lock's own checks)."""
    r = M()["ring"].translate(d)
    h = M()["hook_all"]
    return d, max(hit(rot(h, a), r) for a in np.arange(0, p.travel + 0.1, 4)) < 0.02


def main():
    OUT.mkdir(exist_ok=True)
    res = {}
    corners = [(x, y, z) for x in (-DOOR_X, DOOR_X) for y in (-DOOR_Y, DOOR_Y) for z in DOOR_Z] + [(0, 0, 0)]
    with ProcessPoolExecutor(4) as ex:
        a = ex.map(job_servo, np.arange(0, p.travel + 0.1, 2.0))
        b = ex.map(job_lift, corners)
        c = ex.map(job_open, [(f, z) for f in (u.home, -180) for z in DOOR_Z])
        d = ex.map(job_ring, [(x, y, z) for x in (-10, 10) for y in (-10, 10) for z in (-8, 8)])
        e = ex.map(job_parked, (-PARK_ERR, 0, PARK_ERR))
        g, k = ex.submit(job_back, 0), ex.submit(job_fixed, 0)
        worst = {}
        for th, r in a:
            for n, v in r.items():
                worst[n] = max(worst.get(n, 0), v)
        res["servo_moves_hook_worst_overlap_mm3"] = {n: round(v, 3) for n, v in worst.items()}
        res["fork_parked_hook_moves_0_to_80_overlap_mm3"] = {str(q): round(v, 3) for q, v in e}
        res["key_lifts_hook"] = [{"door_off_mm": q, "hook_would_reach_deg": round(v[0], 1), "overlap_mm3": round(v[1], 3),
                                  "contact_radius_mm": [round(s, 1) for s in v[2]]} for q, v in b]
        res["door_opens_overlap_mm3"] = [{"lever_deg": q[0], "door_z": q[1], "overlap": round(v, 3)} for q, v in c]
        res["still_locks_with_door_off_10_10_8"] = [bool(v) for _, v in d]
        res["key_back_to_rest_hook_up_overlap_mm3"] = round(g.result(), 3)
        res["fixed_parts"] = {n: v if isinstance(v, bool) else round(v, 3) for n, v in k.result().items()}

    # forces, with the heavier hook
    lc.M = lambda: {"hook": M()["hook"] + M()["lift_bar"], "release_peg": M()["release_peg"]}
    lc.hook_mass.cache_clear()
    fr = lc.friction()
    m, _ = lc.hook_mass()
    m += 2 * 0.7e-3                          # two M3 x 10 screws
    eps, t_up, t_down = lc.stroke()
    T = lambda t: lc.mag_torque(t, p.mag_gap_locked) + lc.gravity(t) + fr
    need = [(phi,) + hook_from_lever(phi) for phi in np.arange(u.home, u.end, -1.0)]
    need = [q for q in need if 0 <= q[1] <= p.travel - eps and q[2] <= u.bar_r1]
    key = []
    for phi, th, r in need:
        dth = (hook_from_lever(phi - 0.5)[0] - hook_from_lever(phi + 0.5)[0])     # hook degrees per key degree
        n = T(th) / (r / 1e3)                                                     # push on the bar, N
        key.append((T(th) * dth + MU * n * u.arm / 1e3, n))
    w, t = u.arm_w, u.arm_t
    I = t * w**3 / 12
    k_arm = 3 * E_PETG * I / u.arm**3
    over = max(max(0, q["hook_would_reach_deg"] - p.travel) for q in res["key_lifts_hook"])
    f_over = k_arm * math.radians(over) * 85
    res["forces"] = {"hook_mass_g": round(m * 1e3, 1), "pull_in_range_deg": round(eps, 1),
                     "servo_needed_to_unlock_Nm": round(t_up, 4), "servo_needed_to_lock_Nm": round(t_down, 4),
                     "servo_usable_Nm": round(lc.SERVO_USABLE, 3), "servo_margin_on_usable": round(lc.SERVO_USABLE / max(t_up, t_down), 2),
                     "raised_magnet_over_weight": round(lc.mag_torque(0, p.mag_gap_raised) / lc.gravity(p.travel), 1),
                     "key_torque_needed_Nm": round(max(q[0] for q in key), 3), "largest_push_on_bar_N": round(max(q[1] for q in key), 2),
                     "arm_stiffness_N_per_mm": round(k_arm, 2), "largest_overtravel_deg": round(over, 1),
                     "arm_force_at_overtravel_N": round(f_over, 1), "arm_bending_MPa": round(f_over * u.arm / (t * w**2 / 6), 1),
                     "key_torque_at_stop_Nm": round(f_over * u.arm / 1e3, 2)}
    # where the parked fork is not: positions passed during a servo move in which it would stop the key
    res["fork_blocks_key_only_between_deg"] = [u.f_lock, round(p.travel - eps - u.play, 1)]
    lim = {"hook must reach": round(p.travel - eps, 1), "smallest hook angle over door errors": min(q["hook_would_reach_deg"] for q in res["key_lifts_hook"])}
    res["key_reach"] = {**lim, "ok": lim["smallest hook angle over door errors"] >= lim["hook must reach"]}
    fork_lo = p.travel - eps + u.play
    res["fork"] = {"lock_deg": u.f_lock, "park_deg": u.park, "unlock_deg": u.f_unlock, "servo_range_used_deg": round(u.f_unlock - u.f_lock, 1),
                   "unlock_window_deg": [round(fork_lo, 1), p.travel + u.play], "hook_pushed_down_to_deg": u.f_lock + u.play,
                   "hook_free_when_parked_deg": [u.park - u.play, u.park + u.play]}
    (OUT / "results.json").write_text(json.dumps(res, indent=1))

    # motion for the film: servo there and back to park, and the key
    def follow(forks, th):
        o = []
        for f in forks:
            th = min(max(th, f - u.play), f + u.play)
            goal = p.travel if p.travel - th <= eps else (0.0 if lc.gravity(th) > fr else th)
            goal = min(max(goal, f - u.play), f + u.play)
            th = min(max(th + max(-4.0, min(4.0, goal - th)), 0.0), p.travel)     # settle rate, for display only
            o.append([round(float(f), 3), round(float(th), 3)])
        return o
    ez = lambda a0, a1, n: [a0 + (a1 - a0) * (0.5 - 0.5 * math.cos(math.pi * i / n)) for i in range(n + 1)]
    mo = {"park": u.park, "travel": p.travel, "home": u.home,
          "unlock": follow(ez(u.park, u.f_unlock, 40) + [u.f_unlock] * 6 + ez(u.f_unlock, u.park, 34), 0.0),
          "lock": follow(ez(u.park, u.f_lock, 40) + [u.f_lock] * 6 + ez(u.f_lock, u.park, 34), p.travel)}
    th, ky = 0.0, []
    for phi in ez(u.home, -181.0, 70):
        t, along = hook_from_lever(phi)
        if along <= u.bar_r1 + 0.5 and t > th:
            th = min(t, p.travel)
        if p.travel - th <= eps:
            th = min(p.travel, th + 1.0)
        ky.append([round(phi, 3), round(th, 3)])
    mo["key"] = ky
    assert mo["unlock"][-1][1] == p.travel and mo["lock"][-1][1] == 0 and ky[-1][1] == p.travel
    (OUT / "motion.json").write_text(json.dumps(mo))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
