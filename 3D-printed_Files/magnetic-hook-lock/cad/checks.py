"""Numeric checks on the real part geometry. Writes ../checks/results.json and motion.json.

    python checks.py          (about a minute on four cores)
All results are calculations. Nothing here is a physical test.
"""
import json, math
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path
import numpy as np
import manifold3d as m3
from scipy.integrate import quad
from scipy.optimize import brentq
from scipy.special import j0, j1
import lock
from lock import p

OUT = Path(__file__).resolve().parent.parent / "checks"

# ---- assumptions -----------------------------------------------------------
G = 9.81
STEEL = 7.85e-6        # kg/mm3
STEEL_YIELD = 235.0    # MPa, plain mild steel
RHO = 1.27e-6          # kg/mm3, PETG, taken as solid (heavier than a real print)
MU = 0.35              # plastic on steel / plastic on plastic, dry
MU_LINK = 0.25         # fork on motor disc, smooth and greased
BR = 1.18              # T, N35 magnet
SERVO_STALL = 1.8 * G / 100   # N m, SG90 data sheet value at 4.8 V (1.8 kgf cm)
SERVO_USABLE = 0.5 * SERVO_STALL   # half of stall: weak 5 V supply, cheap copies
PULL = 200.0           # N, design pull on the door at the lock
PETG_YIELD = 45.0      # MPa, printed flat, load along the layers
BOLT_YIELD = 210.0     # MPa, plain A2-50 stainless bolt (weakest common grade)
M4_AREA = 8.78         # mm2
STEP = 2.0
# ----------------------------------------------------------------------------


def to_manifold(s):
    v, t = s.val().tessellate(0.05, 0.2)
    v = np.round([q.toTuple() for q in v], 4)
    v, idx = np.unique(v, axis=0, return_inverse=True)
    t = idx.ravel()[np.array(t)]
    t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]
    m = m3.Manifold(m3.Mesh(v.astype(np.float32), t.astype(np.uint32)))
    assert m.status() == m3.Error.NoError and m.volume() > 0
    return m


@lru_cache(None)
def M():
    g = {k: to_manifold(f()) for k, f in {**lock.PRINTED, **lock.BOUGHT}.items()}
    g["holder"] = g["hook"]
    g["hook"] = g["holder"] + g["bracket"] + g["bracket_screw"]          # they move as one
    return g


def rot(m, a):
    return m.rotate([0, 0, a])


def hit(a, b):
    return (a ^ b).volume()


def moving(theta):
    return rot(M()["hook"], theta), rot(M()["release_peg"], theta)


def disc_force(gap):
    """Pull between two equal, aligned disc magnets (surface charge model), N."""
    R, t = p.mag_d / 2e3, p.mag_t / 1e3
    g = gap / 1e3
    f = lambda k: j1(k * R) ** 2 / k * math.exp(-k * g) * (1 - math.exp(-k * t)) ** 2
    s = quad(f, 1e-6, 60 / (g + 2e-4), limit=300)[0]
    return math.pi * BR**2 * R**2 / (4e-7 * math.pi) * s


def mag_torque(delta, gap):
    """Magnet torque (N m) when the hook is delta degrees away from a stop with this seated gap."""
    return disc_force(gap + p.mag_r * math.sin(math.radians(max(delta, 0)))) * p.mag_r / 1e3


@lru_cache(None)
def hook_mass():
    parts = [(M()["holder"], RHO), (M()["release_peg"], RHO), (M()["bracket"], STEEL), (M()["bracket_screw"], STEEL)]
    w = [g.volume() * r for g, r in parts]
    com = sum(np.array(mean_point(g)) * k for (g, _), k in zip(parts, w)) / sum(w)
    return sum(w) + 3 * 0.64e-3, com


def mean_point(m):
    me = m.to_mesh()
    v = np.array(me.vert_properties)[:, :3]; t = np.array(me.tri_verts)
    a, b, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]
    vol = np.einsum("ij,ij->i", a, np.cross(b, c)) / 6
    return ((a + b + c) / 4 * vol[:, None]).sum(0) / vol.sum()


def gravity(theta):
    m, c = hook_mass()
    r, a = math.hypot(c[0], c[1]), math.atan2(c[1], c[0])
    return m * G * r / 1e3 * math.cos(math.radians(theta) + a)      # + pulls the hook down


def friction():
    m, _ = hook_mass()
    return MU * m * G * p.pin_d / 2e3 + MU * m * G * 7 / 1e3        # pin plus side face


# ---- magnet link between motor and fork ---------------------------------------
@lru_cache(None)
def link_tables():
    """Energy and pull of one magnet pair against sideways offset, at the link's gap."""
    R, t = p.mag_d / 2e3, p.mag_t / 1e3
    k = np.linspace(1, 12000, 12000); dk = k[1] - k[0]
    f = math.pi * BR**2 * R**2 / (4e-7 * math.pi) * j1(k * R) ** 2 * np.exp(-k * p.link_gap / 1e3) * (1 - np.exp(-k * t)) ** 2 * dk
    d = np.linspace(0, 2.05 * p.link_r / 1e3, 300)
    return d, np.array([-(f / k**2 * j0(k * x)).sum() for x in d]), np.array([(f / k * j0(k * x)).sum() for x in d])


@lru_cache(None)
def link():
    """Angle fork minus motor (deg), torque pulling the fork ahead (N m), friction (N m)."""
    d, U, F = link_tables()
    ph = np.arange(-110, 110.01, 0.25)
    e, n = np.zeros_like(ph), np.zeros_like(ph)
    for a in p.link_angles:
        for b in p.link_angles:
            c = 2 * p.link_r / 1e3 * np.abs(np.sin(np.radians(a + ph - b) / 2))
            e += np.interp(c, d, U); n += np.interp(c, d, F)
    r = (p.spigot_d / 2 + 0.9) / 1e3
    return ph, -np.gradient(e, np.radians(ph)), MU_LINK * np.maximum(n, 0) * r, n


def link_follow(motor, fork, lo, hi):
    """Where the fork ends when the motor runs through these angles and the peg keeps the fork in lo..hi."""
    ph, tq, fr, _ = link()
    for m in motor:
        for _ in range(4000):
            x = fork - m
            t = np.interp(x, ph, tq)
            if abs(t) <= np.interp(x, ph, fr): break
            new = min(max(fork + math.copysign(0.05, t), lo), hi)
            if new == fork: break
            fork = new
    return fork


# ---- job functions (run in parallel) ----------------------------------------
def job_travel(theta):
    """Hook at theta, fork anywhere it can be while the hook is there."""
    r = {}
    h, pg = moving(theta)
    fixed = ["base", "front_plate", "servo_bracket", "servo", "rod", "ring"]
    turned = {f: rot(M()[f], theta) if f == "rod" else M()[f] for f in fixed}      # the rod turns with the hook
    for f in fixed:
        r["hook-" + f] = hit(h, turned[f])
        r["peg-" + f] = hit(pg, turned[f])
    for d in (-p.fork_play + 0.3, 0, p.fork_play - 0.3):
        fk = rot(M()["fork"], theta + d)
        md = rot(M()["motor_disc"] + M()["horn"], theta + d)
        for f in ["front_plate", "servo_bracket", "servo", "rod"]:
            r["disc-" + f] = max(r.get("disc-" + f, 0), hit(md, turned[f]))
        r["disc-peg"] = max(r.get("disc-peg", 0), hit(md, pg))
        r["disc-fork"] = max(r.get("disc-fork", 0), max(hit(rot(md, s), rot(M()["fork"], theta + d)) for s in (0, 40, -80)))
        for f in ["base", "front_plate", "servo_bracket", "rod"]:
            r["fork-" + f] = max(r.get("fork-" + f, 0), hit(fk, turned[f]))
        r["fork-peg"] = max(r.get("fork-peg", 0), hit(fk, pg))
        r["fork-hook"] = max(r.get("fork-hook", 0), hit(fk, h))
    return theta, r


def ring_at(dx, dy, dz, roll=0.0, yaw=0.0):
    r = M()["ring"]
    cx = p.br_x + p.br_l
    r = r.translate([-cx, 18, 0]).rotate([0, yaw, roll]).translate([cx, -18, 0])
    return r.translate([dx, dy, dz])


def locks(dx, dy, dz, roll=0.0, yaw=0.0, step=4.0):
    """True if the hook swings home without touching the ring, and then holds the door."""
    r = ring_at(dx, dy, dz, roll, yaw)
    h = M()["hook"]
    n = int(p.travel / step)
    for i in range(n + 1):
        if hit(rot(h, p.travel * i / n), r) > 0.02:
            return False
    # the ring must not touch the housing on the door
    if hit(r, M()["base"]) + hit(r, M()["front_plate"]) > 0.02:
        return False
    # the end of the bracket must be inside the ring by at least 5 mm
    if p.br_y + p.br_t - p.br_leg > p.br_y - 0.7 - p.tol_y + dy - 5:
        return False
    # push the door into the room: the ring must stop the hook before it clears (25 mm)
    return max(hit(h, r.translate([0, 0, -s])) for s in (6, 12, 18, 25)) > 50


def job_limit(a):
    name, axis, sign, base = a
    kw = dict(base)
    lo, hi = 0.0, 24.0
    while hi - lo > 0.1:
        mid = (lo + hi) / 2
        kw[axis] = sign * mid
        lo, hi = (mid, hi) if locks(**kw) else (lo, mid)
    return name, sign * lo


def job_peg(_):
    """Pull the release peg straight out with the lock closed, and prove the checker can see a clash."""
    others = ["motor_disc", "hook", "front_plate", "servo_bracket", "servo", "ring", "base"]
    pg, fk = M()["release_peg"], rot(M()["fork"], 0)
    worst = max(max(hit(pg.translate([0, 0, s]), M()[o]) for o in others) + hit(pg.translate([0, 0, s]), fk) for s in range(0, 41, 2))
    clash = hit(rot(M()["hook"], -3), M()["base"]) > 1 and hit(rot(M()["fork"], 20), M()["release_peg"]) > 1
    return worst, clash


def job_combo(c):
    return c, locks(**c)


def job_open(dx):
    """Hook raised, door opening (800 mm wide). Seen from the lock, the frame and ring swing away."""
    h, pg = moving(p.travel)
    worst = 0
    door = m3.Manifold.cube([800, 400, 40]).translate([p.door_edge, -200, -40])
    edge = max(-p.frame_gap, min(p.frame_gap, dx))      # the door itself can only shift by the frame gap
    for dz in (-9, 0, 9):
        g = ring_at(dx, 10, dz) + door.translate([edge, 0, dz])
        for a in (0, 0.5, 1, 1.5, 2, 3, 5, 8, 12, 20, 40):
            q = g.translate([740, 0, 40]).rotate([0, a, 0]).translate([-740, 0, -40])
            worst = max(worst, hit(q, h), hit(q, pg), hit(q, M()["front_plate"]), hit(q, M()["base"]))
    return dx, worst


def cam_push():
    """Angle by which the cam's middle trails the dog when they touch."""
    return math.degrees(math.asin((p.cam_w + p.dog_d) / 2 / p.dog_r))


def job_key(_):
    """Key release: free in normal use, and lifts the hook all the way when the key turns."""
    g = M(); fixed = g["key_box"] + g["key_plate"] + g["cam_lock"]; rest = rot(g["cam"], p.cam_rest)
    normal = max(hit(rot(g["key_arm"], t), fixed) + hit(rot(g["key_arm"], t), rest) for t in np.arange(0, p.travel + 0.1, 2))
    turn, touch = 0, []
    for c in np.arange(p.cam_rest, p.cam_rest + 90.1, 2.5):
        t = min(max(0, c + cam_push()), p.travel); q = rot(g["cam"], min(c, p.travel - cam_push()))
        turn = max(turn, hit(q, rot(g["key_arm"], t + 0.2)), hit(q, fixed), hit(rot(g["key_arm"], t), fixed))
        if 0 < c + cam_push() < p.travel:
            touch.append(hit(q, rot(g["key_arm"], t - 1.5)) > 0)
    still = max(hit(g["rod"], g[k]) for k in ("base", "front_plate", "hook", "key_plate", "key_arm", "cam_lock")) + hit(g["rod"], rest)
    return normal, turn, all(touch), still


def key_limits(w):
    """Free angle left at rest and the hook angle reached, for a cam of width w."""
    a = math.degrees(math.asin((w + p.dog_d) / 2 / p.dog_r))
    return round(-(p.cam_rest + a), 1), round(min(p.cam_rest + 90 + a, p.travel), 1)


def job_unlocked_clear(_):
    b = moving(p.travel)[0].bounding_box()
    return b[3], b[4]


# ---- stroke -------------------------------------------------------------------
def stroke():
    """Pull-in range at the raised stop (deg) and peak servo torque each way (N m)."""
    fr = friction()
    gl, gr = p.mag_gap_locked, p.mag_gap_raised
    # pull-in range at the raised stop: magnet beats gravity and friction with a factor of 1.5
    need = lambda d: mag_torque(d, gr) - 1.5 * (max(gravity(p.travel - d), 0) + fr)
    eps_up = brentq(need, 0, 25)
    up = [mag_torque(t, gl) + gravity(t) + fr - mag_torque(p.travel - t, gr) for t in np.arange(0, p.travel - eps_up, 0.25)]
    # coming down the fork pushes until gravity takes over
    down = [mag_torque(p.travel - t, gr) - gravity(t) + fr - mag_torque(t, gl) for t in np.arange(p.travel, 0, -0.25)]
    return eps_up, max(up), max(down)


def main():
    OUT.mkdir(exist_ok=True)
    res = {}
    beta = p.fork_play
    demo = dict(dx=7, dy=-8, dz=8, roll=1.0)          # the door position shown in the video
    combos = [dict(dx=x, dy=y, dz=z, roll=r, yaw=w) for x in (-7, 7) for y in (-7, 7) for z in (-6, 6)
              for r, w in ((0, 0), (1.5, 0.6), (-1.5, 0.6), (1.5, -0.6), (-1.5, -0.6))]
    full = [dict(dx=x, dy=y, dz=z) for x in (-10, 10) for y in (-10, 10) for z in (-8, 8)]
    lim = [(f"{ax}{'+' if s > 0 else '-'}", ax, s, {"dx": 0, "dy": 0, "dz": 0}) for ax in ("dx", "dy", "dz", "roll") for s in (1, -1)]
    with ProcessPoolExecutor(4) as ex:
        a = ex.map(job_travel, np.arange(0, p.travel + 0.1, STEP))
        b = ex.map(job_limit, lim)
        c = ex.map(job_combo, full + combos + [demo])
        d = ex.map(job_open, (-10, -5, 0, 5, 10))
        pg = ex.submit(job_peg, 0)
        ky = ex.submit(job_key, 0)
        worst = {}
        for th, r in a:
            for k, v in r.items():
                if v > worst.get(k, (0, 0))[0]:
                    worst[k] = (round(v, 3), float(th))
        res["overlap_mm3_full_travel"] = {"worst_pairs": {k: v for k, v in worst.items() if v[0] > 0.02}, "pairs_checked": len(r), "angle_step_deg": STEP}
        res["single_axis_limits"] = dict(b)
        cc = list(c)
        res["all_three_axes_at_10_10_8"] = [[k, v] for k, v in cc[:len(full)]]
        res["combined_7_7_6_with_tilt"] = {"tried": len(combos), "locked": sum(v for _, v in cc[len(full):-1])}
        res["video_misaligned_door"] = cc[-1]
        res["raised_hook_vs_opening_door_mm3"] = {str(k): round(v, 3) for k, v in d}
        res["release_peg_pull_out_overlap_mm3"] = round(pg.result()[0], 3)
        kn, kt, kc, ks = ky.result()
        res["self_test_known_clashes_detected"] = pg.result()[1]
    x, y = job_unlocked_clear(0)
    res["raised_hook_clear_of_frame_mm"] = round(p.door_edge - x, 1)

    eps, up, down = stroke()
    m, com = hook_mass()
    tl, tr = mag_torque(0, p.mag_gap_locked), mag_torque(0, p.mag_gap_raised)
    res["magnet"] = {"force_locked_stop_N": round(disc_force(p.mag_gap_locked), 2), "force_raised_stop_N": round(disc_force(p.mag_gap_raised), 2),
                     "force_if_touching_N": round(disc_force(0.02), 1),
                     "holding_torque_locked_Nm": round(tl, 4), "holding_torque_raised_Nm": round(tr, 4),
                     "weight_torque_locked_Nm": round(gravity(0), 4), "weight_torque_raised_Nm": round(gravity(p.travel), 4),
                     "raised_hold_over_weight": round(tr / gravity(p.travel), 1),
                     "lift_force_at_end_of_arm_N": round((tl + gravity(0) + friction()) / ((p.br_x + p.br_l) / 1e3), 2),
                     "pull_in_range_deg": round(eps, 1), "hook_and_peg_mass_g": round(m * 1e3, 1)}
    # fork centre window: finger must bring the hook into pull-in range, without pressing on the stop
    lo, hi = p.travel - eps + beta - 90, p.travel + beta - 90
    ph, ltq, lfr, ln = link(); mid = len(ph) // 2
    peak = float(np.abs(ltq).max())
    lag = float(ph[mid + np.argmax(np.abs(ltq[mid:]) > lfr[mid:])])         # friction can leave the fork this far behind
    give = float(ph[mid + np.argmax(np.abs(ltq[mid:]) > 0.35 * peak)])      # the link gives this much when the fork meets the stop
    lo, hi = lo + lag, hi + give
    c0 = round((lo + hi) / 2, 1)
    res["servo"] = {"stall_Nm": round(SERVO_STALL, 3), "usable_Nm": round(SERVO_USABLE, 3),
                    "needed_to_unlock_Nm": round(up, 4), "needed_to_lock_Nm": round(down, 4),
                    "margin_on_usable": round(SERVO_USABLE / max(up, down), 2), "margin_on_stall": round(SERVO_STALL / max(up, down), 2),
                    "fork_angle_locked_deg": c0, "position_error_allowed_deg": round((hi - lo) / 2, 1),
                    "free_play_each_way_deg": beta}
    # key release: lift the hook while turning a servo that still holds at full stall torque
    slip = peak + float(lfr[mid])
    tq = min(SERVO_STALL, slip) + up
    up_run, down_run = np.arange(c0, c0 + 90.1, 0.5), np.arange(c0 + 90, c0 - 0.1, -0.5)
    f1 = link_follow(up_run, p.travel - p.fork_play, p.travel - p.fork_play, p.travel + p.fork_play)
    f2 = link_follow(down_run, link_follow(up_run, c0, -p.fork_play, p.fork_play), -p.fork_play, p.fork_play)
    res["magnet_link"] = {"pairs": len(p.link_angles), "gap_mm": p.link_gap, "pull_between_parts_N": round(float(ln[mid]), 1),
                          "grip_Nm": round(peak, 3), "friction_Nm": round(float(lfr[mid]), 3), "slips_at_most_Nm": round(slip, 3),
                          "grip_over_need": round(peak / max(up, down), 2), "servo_stall_over_slip": round(SERVO_STALL / slip, 2),
                          "fork_lag_deg": round(lag, 1),
                          "after_key_next_unlock_leaves_offset_deg": round(f1 - (c0 + 90), 1), "after_jam_next_lock_leaves_offset_deg": round(f2 - c0, 1)}
    assert peak > 1.5 * max(up, down) and slip < 0.8 * SERVO_STALL
    root = 3.14                                             # M4 thread root, mm
    t_rod = 0.577 * BOLT_YIELD * math.pi * root**3 / 16 / 1e3
    t_hex = PETG_YIELD * (7 / math.sqrt(3)) ** 2 * 6.4 / 2 / 1e3
    t_arm = t_hex * 2.6 / 6.4
    dog = tq * 1e3 / p.dog_r * (28 - p.lock_len) / (math.pi * p.dog_d**3 / 32)
    length = p.wall + 44.3
    twist = math.degrees(tq * 1e3 * length / (77000 * math.pi * root**4 / 32))
    res["key_release"] = {"overlap_normal_use_mm3": round(kn, 3), "overlap_key_turning_mm3": round(kt, 3), "overlap_rod_mm3": round(ks, 3),
                          "cam_stays_on_dog": kc, "free_angle_and_hook_angle_by_cam_width": {str(w): key_limits(w) for w in (12, 14, 16)},
                          "hook_must_reach_deg": round(p.travel - eps, 1), "torque_dead_servo_free_Nm": round(up, 3),
                          "torque_with_servo_holding_Nm": round(tq, 3), "rod_yield_Nm": round(t_rod, 2), "nuts_in_hook_Nm": round(t_hex, 2),
                          "nut_in_arm_Nm": round(t_arm, 2), "dog_bending_factor": round(PETG_YIELD / dog, 1), "rod_twist_deg": round(twist, 1),
                          "rod_length_mm": round(length)}
    tip = SERVO_USABLE / ((p.br_x + p.br_l) / 1e3)
    a = math.radians(45)
    res["draw_in_force_N"] = round(tip * (math.cos(a) - MU * math.sin(a)) / (math.sin(a) + MU * math.cos(a)), 2)

    # strength: door pushed into the room. The ring's front bar holds the bracket back, which bends and twists
    # over the edge of the base, and its other end presses on the front plate
    x0, x1 = lock.ring_span()
    xl, edge, inner = p.br_x + p.br_l, p.r_house, p.br_x + 4
    zb = p.br_t * (p.br_w**2 - 4.6**3 / p.br_w) / 6
    top = p.br_y - 0.7 - p.tol_y
    sb = PULL * (xl - edge) / zb
    tw = 3 * PULL * (p.br_y + p.br_t / 2 - (top - p.ring_h / 2)) / (p.br_w * p.br_t**2)
    vm = math.hypot(sb, math.sqrt(3) * tw)
    inn = PULL * (xl - edge) / (edge - inner)
    sp = inn * 45 / 4 / (45 * p.plate_t**2 / 6)
    bar = PULL * (x1 - x0 + p.ring_wall) / 4 / (p.ring_h * p.ring_front**2 / 6)      # as if its ends were hinged
    lift = PULL * (17 - top + p.ring_h / 2) / (17 - 6)
    bolt_shear = PULL / M4_AREA
    res["strength"] = {"pull_N": PULL, "bracket_bending_MPa": round(sb), "bracket_twist_shear_MPa": round(tw), "bracket_combined_MPa": round(vm),
                       "bracket_factor": round(STEEL_YIELD / vm, 2), "front_plate_load_N": round(inn), "front_plate_factor": round(PETG_YIELD / sp, 2),
                       "ring_bar_bending_MPa": round(bar, 1), "ring_bar_factor": round(PETG_YIELD / bar, 2),
                       "ring_screws_together_N": round(lift),
                       "pin_shear_if_pulled_sideways_MPa": round(bolt_shear, 1), "pin_factor": round(0.577 * BOLT_YIELD / bolt_shear, 1),
                       "torque_on_servo_from_pull_Nm": 0.0}
    free = p.tol_z + 0.3
    res["door_movement_before_ring_stops_it_mm"] = {"nominal": round(free, 1), "worst_8_out_of_line": round(free + 8, 1)}
    (OUT / "results.json").write_text(json.dumps(res, indent=1))

    # motion for the video: fork angle in, hook angle out, from the same contact rules
    def run(phis, th):
        o = []
        for ph in phis:
            th = max(th, ph - beta); th = min(th, ph + beta)
            if p.travel - th <= eps: goal = p.travel
            elif gravity(th) > friction() and th < p.travel - eps: goal = 0.0
            else: goal = th
            goal = min(max(goal, ph - beta), ph + beta)
            th += max(-3.0, min(3.0, goal - th))      # settle rate per sample, for display only
            th = min(max(th, 0.0), p.travel)
            o.append([round(float(ph), 3), round(float(th), 3)])
        return o
    n = 60
    ease = [0.5 - 0.5 * math.cos(math.pi * i / n) for i in range(n + 1)] + [1.0] * 12
    mo = {"fork_locked": c0, "fork_unlocked": c0 + 90, "travel": p.travel,
          "unlock": run([c0 + 90 * e for e in ease], 0.0), "lock": run([c0 + 90 - 90 * e for e in ease], p.travel)}
    assert mo["unlock"][-1][1] == p.travel and mo["lock"][-1][1] == 0
    (OUT / "motion.json").write_text(json.dumps(mo))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
