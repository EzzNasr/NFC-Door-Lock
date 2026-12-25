"""Magnetic hook lock: parametric CAD (CadQuery).

Axes: x = from the hook pivot towards the door, y = up, z = out of the wall into
the room. The pivot is the origin and z = 0 is the face of the frame and door.
The model is drawn with the door on the right; HANDS mirrors it for the other side.

    python lock.py            write ../stl and ../step
"""
import math
from dataclasses import dataclass
from pathlib import Path
import cadquery as cq


@dataclass
class P:
    # door (measure these)
    door_edge: float = 60.0      # pivot to door edge
    frame_gap: float = 3.0       # gap between frame and door edge
    # wanted misalignment, each way
    tol_x: float = 10.5
    tol_y: float = 10.5
    tol_z: float = 9.0
    # hook
    travel: float = 80.0         # degrees, locked = 0
    hook_z0: float = 12.5        # back of hook
    hook_t: float = 11.0
    arm_lo: float = -7.0
    arm_hi: float = 11.0
    claw_r: float = 98.0         # centre radius of the claw
    claw_w: float = 12.0
    claw_drop: float = 37.0      # claw tip below the pivot
    hub_r: float = 12.0
    knob_x: float = 91.0         # lift knob
    knob_h: float = 14.0
    gap: float = 0.5             # hook to base / front plate
    # pin
    pin_d: float = 4.0           # M4 bolt
    pin_hole: float = 4.4
    # magnets: 6 x 3 mm discs
    mag_d: float = 6.0
    mag_t: float = 3.0
    mag_fit: float = 0.2
    mag_r: float = 38.0
    mag_gap_locked: float = 4.5  # air gap between the seated magnets; weight helps here
    mag_gap_raised: float = 3.5
    # housing
    r_house: float = 57.0
    x_min: float = -28.0
    y_min: float = -31.0
    plate_t: float = 6.0
    rib_z: float = 35.0
    # fork and release peg
    peg_r: float = 28.0
    peg_d: float = 8.0
    fork_play: float = 12.0      # degrees each way
    fork_z0: float = 32.0
    fork_t: float = 4.0
    # servo (SG90 type)
    case_top_z: float = 40.4
    sv_l: float = 22.7
    sv_w: float = 12.2
    sv_h: float = 22.7
    sv_short: float = 5.9        # shaft to near end of case
    sv_tab: float = 4.2          # case top to tab
    sv_tab_l: float = 32.3
    sv_holes: float = 28.0
    # ring on the door
    ring_back: float = 3.2
    ring_h: float = 12.0
    ring_wall: float = 4.5
    ring_front: float = 5.5
    funnel: float = 4.0


p = P()
FRAME_SCREWS = [(49, -21), (20, -23), (-21, -24), (-21, 50)]
LEGS = [(-22.5, 13), (-21, -12), (6, -24)]
hook_z1 = p.hook_z0 + p.hook_t
z_mid = p.hook_z0 + p.hook_t / 2
base_z = p.hook_z0 - p.gap            # floor of the base
wall_z = hook_z1 + p.gap              # top of the base walls
plate_z = wall_z + p.plate_t


def wp(z=0):
    return cq.Workplane("XY", origin=(0, 0, z))


def cyl(x, y, z0, z1, d):
    return wp(z0).center(x, y).circle(d / 2).extrude(z1 - z0)


def poly(pts, z0, z1):
    return wp(z0).polyline(pts).close().extrude(z1 - z0)


def box(x0, x1, y0, y1, z0, z1):
    return wp(z0).center((x0 + x1) / 2, (y0 + y1) / 2).rect(x1 - x0, y1 - y0).extrude(z1 - z0)


def pol(r, a, off=0.0):
    a = math.radians(a)
    return (r * math.cos(a) - off * math.sin(a), r * math.sin(a) + off * math.cos(a))


def sector(r, a0, a1, z0, z1):
    n = 24
    return poly([(0, 0)] + [pol(r, a0 + (a1 - a0) * i / n) for i in range(n + 1)], z0, z1)


def outline(z0, z1):
    b = box(p.x_min, p.r_house, p.y_min, p.r_house, z0, z1).edges("|Z").fillet(5)
    keep = cyl(0, 0, z0, z1, 2 * p.r_house).union(box(-60, 0, -60, 90, z0, z1)).union(box(-60, 90, -60, 0, z0, z1))
    return b.intersect(keep)


def magnet_cut(hook_angle, edge, into, extra):
    """Pocket for a magnet whose axis is square to an arm edge. into = +1/-1 along +y of the arm."""
    d = p.mag_d + p.mag_fit
    c = cq.Workplane("XZ", origin=(p.mag_r, edge, z_mid)).circle(d / 2).extrude(-into * (p.mag_t + extra))
    c = c.union(cq.Workplane("XZ", origin=(p.mag_r, edge, z_mid)).circle(d / 2).extrude(into * 0.6))
    return c.rotate((0, 0, 0), (0, 0, 1), hook_angle)


HOOK_RECESS = 0.2


def base():
    b = outline(0, wall_z).faces("<Z").edges().chamfer(0.6)
    # room for the hook: between the locked edge and the raised edge
    t, e, L = p.travel, 0.7, 130
    cav = poly([(0, p.arm_lo - e), (28, p.arm_lo - e), (30, p.arm_lo), (L, p.arm_lo), (L, L),
                pol(L, t, p.arm_hi), pol(30, t, p.arm_hi), pol(28, t, p.arm_hi + e), pol(0, t, p.arm_hi + e)],
               base_z, wall_z + 1)
    cav = cav.union(cyl(0, 0, base_z, wall_z + 1, 2 * p.hub_r + 1.4))
    b = b.cut(cav)
    b = b.union(cyl(0, 0, base_z - 1, base_z + p.gap - 0.1, 14))        # low-friction boss
    b = b.cut(cyl(0, 0, -1, wall_z, p.pin_hole))
    b = b.cut(wp(0).polygon(6, 7.3 / math.cos(math.pi / 6)).extrude(4.0))   # bolt head, 7 mm hex
    for x, y in FRAME_SCREWS:
        b = b.cut(cyl(x, y, -1, wall_z + 1, 4.6))
    for x, y in LEGS:
        b = b.cut(cyl(x, y, wall_z - 10, wall_z + 1, 2.7))
    b = b.cut(magnet_cut(0, p.arm_lo, -1, p.mag_gap_locked - HOOK_RECESS))
    b = b.cut(magnet_cut(t, p.arm_hi, 1, p.mag_gap_raised - HOOK_RECESS))
    return b


def front_plate():
    f = outline(wall_z, plate_z).faces(">Z").edges().chamfer(1.0)
    rib = cyl(0, 0, wall_z, p.rib_z, 2 * p.r_house).cut(cyl(0, 0, wall_z - 1, p.rib_z + 1, 78))
    rib = rib.union(box(39, p.r_house, p.y_min, 0, wall_z, p.rib_z)).intersect(outline(wall_z, p.rib_z))
    rib = rib.intersect(box(14, 90, -60, 90, wall_z, p.rib_z)).faces(">Z").edges().chamfer(1.0)
    f = f.union(rib, clean=False)
    # slot for the release peg
    hw = p.peg_d / 2 + 0.8
    a0, a1 = -3, p.travel + 3
    s = sector(p.peg_r + hw, a0, a1, wall_z - 1, p.rib_z + 1).cut(cyl(0, 0, wall_z - 1, p.rib_z + 1, 2 * (p.peg_r - hw)))
    for a in (a0, a1):
        s = s.union(cyl(*pol(p.peg_r, a), wall_z - 1, p.rib_z + 1, 2 * hw))
    f = f.cut(s, clean=False)
    f = f.cut(cyl(0, 0, wall_z - 1, plate_z + 1, p.pin_hole), clean=False)
    f = f.cut(wp(plate_z - 3.6).polygon(6, 7.3 / math.cos(math.pi / 6)).extrude(5), clean=False)   # M4 nut
    for x, y in FRAME_SCREWS:
        f = f.cut(cyl(x, y, wall_z - 1, p.rib_z + 1, 4.6), clean=False)
        f = f.cut(cyl(x, y, plate_z - 2.5, p.rib_z + 1, 9.2), clean=False)
    for x, y in LEGS:
        f = f.cut(cyl(x, y, wall_z - 1, plate_z + 1, 3.4), clean=False)
    return f


def hook():
    ro, ri = p.claw_r + p.claw_w / 2, p.claw_r - p.claw_w / 2
    z0, z1 = p.hook_z0, hook_z1
    h = box(0, 120, p.arm_lo, p.arm_hi, z0, z1).intersect(cyl(0, 0, z0, z1, 2 * ro))
    tip = math.degrees(math.asin(p.claw_drop / p.claw_r))
    # claw follows a circle about the pivot; both flanks close in to a round tip
    n, out, inn = 16, [], []
    for i in range(n + 1):
        u = i / n
        a = 3 - (tip - 1.5 + 3) * u
        w = p.claw_w / 2 * (1 - 0.45 * max(0, u - 0.35) / 0.65)
        out.append(pol(p.claw_r + w, a)); inn.append(pol(p.claw_r - w, a))
    h = h.union(poly(out + inn[::-1], z0, z1))
    h = h.union(cyl(*pol(p.claw_r, -(tip - 1.8)), z0, z1, p.claw_w * 0.55 + 0.4))
    # web in the inside corner
    h = h.union(poly([(ri - 8, p.arm_lo + 1), (ri - 8, p.arm_lo), (ri + 0.5, p.arm_lo - 8), (ri + 4, p.arm_lo + 1)], z0, z1))
    h = h.union(cyl(0, 0, z0, z1, 2 * p.hub_r)).clean()
    h = h.faces("<Z or >Z").edges().chamfer(0.8)
    # knob for lifting the hook by hand
    h = h.union(cyl(p.knob_x, 2, z1 - 1, z1 + p.knob_h, 11).faces(">Z").edges().chamfer(1.5))
    # thin the claw towards the tip so it finds the ring: long slope in front,
    # 45 degrees at the back so the hook still prints flat without supports
    yt = -p.claw_drop - 1
    front = [(-18, z1), (yt, z1 - 3.2), (yt - 3, z1 - 3.2), (yt - 3, z1 + 1), (-18, z1 + 1)]
    back = [(yt + 4.5, z0), (yt, z0 + 4.5), (yt - 3, z0 + 4.5), (yt - 3, z0 - 1), (yt + 4.5, z0 - 1)]
    for pts in (front, back):
        h = h.cut(cq.Workplane("YZ", origin=(60, 0, 0)).polyline(pts).close().extrude(60))
    # bevel along the lower back edge: leads the hook over a door that stands proud
    bev = (cq.Workplane("YZ", origin=(62, 0, 0))
           .polyline([(p.arm_lo - 1, z0 - 1), (p.arm_lo + 3, z0 - 1), (p.arm_lo - 1, z0 + 3)]).close().extrude(22))
    h = h.cut(bev)
    h = h.cut(cyl(0, 0, z0 - 1, z1 + 1, p.pin_hole))
    h = h.cut(cyl(p.peg_r, 0, z1 - 6.5, z1 + 1, p.peg_d + 0.5))
    h = h.cut(cyl(p.peg_r, 0, z1 - 6.5 - p.mag_t - 0.2, z1, p.mag_d + p.mag_fit))
    h = h.cut(magnet_cut(0, p.arm_lo, 1, HOOK_RECESS)).cut(magnet_cut(0, p.arm_hi, -1, HOOK_RECESS))
    return h


def fork():
    z0, z1 = p.fork_z0, p.fork_z0 + p.fork_t
    half = p.peg_r * math.sin(math.radians(p.fork_play)) + p.peg_d / 2
    f = cyl(20, 0, z0, z1, 33).union(cyl(0, 0, z0, z1, 21)).union(box(-18.5, 0, -4.5, 4.5, z0, z1))
    f = f.union(box(0, 14, -10.5, 10.5, z0, z1))
    jaw = box(20, 50, -half, half, z0 - 1, z1 + 1).union(cyl(20, 0, z0 - 1, z1 + 1, 2 * half - 1.2))
    f = f.cut(jaw).intersect(cyl(0, 0, z0, z1, 72))
    # two-arm servo horn, from the wall side, with loose fit
    f = f.cut(cyl(0, 0, z0 - 1, z1 + 1, 7.6))
    f = f.cut(poly([(-17.5, -2.4), (0, -3.4), (10.4, -2.8), (10.4, 2.8), (0, 3.4), (-17.5, 2.4)], z0 - 1, z0 + 1.8))
    for x in (-14, -10, 8):
        f = f.cut(cyl(x, 0, z0 - 1, z1 + 1, 1.6))
    return f


def peg():
    z0 = hook_z1 - 6.4
    zk = p.case_top_z - 2.4
    g = cyl(p.peg_r, 0, z0, zk + 1, p.peg_d)
    k = cyl(p.peg_r, 0, zk, zk + 13, 13).faces("<Z or >Z").edges().chamfer(1.2)
    k = k.cut(wp(zk + 6.5).center(p.peg_r, 0).circle(8).circle(5).extrude(3.2))      # finger groove
    g = g.union(k)
    return g.cut(cyl(p.peg_r, 0, z0 - 1, z0 + p.mag_t + 0.1, p.mag_d + 0.15))


def servo_bracket():
    zt = p.case_top_z + p.sv_tab
    zb = zt - 4
    xa, xb = p.sv_short - p.sv_l, p.sv_short
    cx = (xa + xb) / 2
    b = box(cx - 19, cx + 19, -9.6, 9.6, zb, zt)
    b = b.union(poly([(-27, 15), (-24, 17.5), (-15, 17.5), (-11, 9), (-11, -9), (10, -20), (10, -28.5), (2, -28.5), (-26, -16.5)], zb, zt))
    for x, y in LEGS:
        b = b.union(cyl(x, y, plate_z, zt, 9))
    b = b.cut(box(xa - 0.3, xb + 0.3, -p.sv_w / 2 - 0.25, p.sv_w / 2 + 0.25, zb - 1, zt + 1))
    for s in (-1, 1):
        b = b.cut(cyl(cx + s * p.sv_holes / 2, 0, zb - 1, zt + 1, 1.7))
    for x, y in LEGS:
        b = b.cut(cyl(x, y, plate_z - 1, zt + 1, 3.4))
    return b


def ring_span():
    """Inside edges of the ring in x, from the claw's own reach at the vertical limits."""
    ro, ri = p.claw_r + p.claw_w / 2, p.claw_r - p.claw_w / 2
    y_hi, y_lo = 8.0, p.claw_drop
    return (math.sqrt(ri**2 - y_lo**2) - p.tol_x + 1.0, math.sqrt(ro**2 - y_hi**2) + p.tol_x)


def ring():
    x0, x1 = ring_span()
    top = p.arm_lo - 0.7 - p.tol_y
    bot = top - p.ring_h
    zi = hook_z1 + p.tol_z + 0.3
    zo = zi + p.ring_front
    w = p.ring_wall
    r = box(x0 - w, x1 + w, bot, top, 0, zo).edges("|Y and >Z").fillet(6)
    r = r.union(box(x0 - w, x1 + w, bot, 17, 0, p.ring_back))
    r = r.union(box(x1, x1 + w + 14, bot, top, 0, p.ring_back + 1.3))
    r = r.cut(box(x0, x1, bot - 1, top + 1, p.ring_back, zi).edges("|Y and >Z").fillet(3))
    # funnel mouth: opens towards the frame side, far side and room side
    f = p.funnel
    m = (cq.Workplane("XZ", origin=(0, top - f, 0)).center((x0 + x1) / 2, -0).rect(x1 - x0, 2 * zi)
         .workplane(offset=-(f + 0.01)).rect(x1 - x0 + 2 * (w - 1.2), 2 * (zi + f)).loft())
    r = r.cut(m.intersect(box(0, 200, top - f - 1, top + 1, p.ring_back, 100)))
    # sloped top of the back plate: lead-in for a door that stands proud
    r = r.cut(cq.Workplane("YZ", origin=(0, 0, 0)).polyline([(11, p.ring_back), (17, 0.6), (18, 0.6), (18, 9), (11, 9)]).close().extrude(200))
    for x, y in [(x0 + 5, 4), (x1 - 5, 4), (x1 + w + 7, (top + bot) / 2)]:
        t = p.ring_back + (1.3 if x > x1 else 0)
        r = r.cut(cyl(x, y, -1, 9, 3.8))
        r = r.cut(cq.Workplane("XY", origin=(x, y, t - 2.0)).circle(1.9).workplane(offset=2.01).circle(3.9).loft())
    return r


def servo():
    """SG90-type servo, for checking and pictures only."""
    zc = p.case_top_z
    xa, xb = p.sv_short - p.sv_l, p.sv_short
    cx = (xa + xb) / 2
    s = box(xa, xb, -p.sv_w / 2, p.sv_w / 2, zc, zc + p.sv_h)
    s = s.union(box(cx - p.sv_tab_l / 2, cx + p.sv_tab_l / 2, -p.sv_w / 2, p.sv_w / 2, zc + p.sv_tab, zc + p.sv_tab + 2.5))
    s = s.union(cyl(0, 0, zc - 4, zc, 11.8)).union(cyl(-6.5, 0, zc - 4, zc, 5.5))
    return s.union(cyl(0, 0, zc - 7, zc - 4, 4.8))


def horn():
    z = p.fork_z0
    h = poly([(-16.5, -2), (0, -3.1), (10, -2.4), (10, 2.4), (0, 3.1), (-16.5, 2)], z + 0.1, z + 1.7)
    return h.union(cyl(0, 0, z + 0.1, z + 4.2, 7)).cut(cyl(0, 0, z + 1.2, z + 5, 4.9))


def bolt():
    b = wp(1.0).polygon(6, 7 / math.cos(math.pi / 6)).extrude(2.9)
    b = b.union(cyl(0, 0, 3.9, 28.9, p.pin_d))
    return b.union(wp(plate_z - 3.5).polygon(6, 7 / math.cos(math.pi / 6)).extrude(3.2))


PRINTED = {"base": base, "front_plate": front_plate, "hook": hook, "fork": fork,
           "release_peg": peg, "servo_bracket": servo_bracket, "ring": ring}
BOUGHT = {"servo": servo, "horn": horn, "bolt": bolt}
HANDS = {"frame-right": -1, "frame-left": 1}     # where the frame is, seen from inside the room


def print_pose(name, s):
    if name == "ring":                       # stands on its lower edge
        s = s.rotate((0, 0, 0), (1, 0, 0), 90)
    if name in ("servo_bracket", "release_peg"):
        s = s.rotate((0, 0, 0), (1, 0, 0), 180)
    b = s.val().BoundingBox()
    return s.translate((-(b.xmin + b.xmax) / 2, -(b.ymin + b.ymax) / 2, -b.zmin))


def main():
    root = Path(__file__).resolve().parent.parent
    parts = {k: f() for k, f in PRINTED.items()}
    extra = {k: f() for k, f in BOUGHT.items()}
    for k, s in parts.items():
        v = s.val()
        assert len(s.solids().vals()) == 1 and v.isValid(), k
    for hand, sx in HANDS.items():
        for d in ("stl", "step"):
            (root / d / hand).mkdir(parents=True, exist_ok=True)
        asm = cq.Assembly(name="magnetic_hook_lock_" + hand.replace("-", "_"))
        for k, s in {**parts, **extra}.items():
            m = s if sx == 1 else s.mirror("YZ")
            asm.add(m, name=k)
            if k in parts:
                q = print_pose(k, m)
                cq.exporters.export(q, str(root / "stl" / hand / f"{k}.stl"), tolerance=0.03, angularTolerance=0.15)
                cq.exporters.export(q, str(root / "step" / hand / f"{k}.step"))
        asm.export(str(root / "step" / hand / "assembly_locked.step"))
    for k, s in parts.items():
        b = print_pose(k, s).val().BoundingBox()
        print(f"{k:14s} {b.xlen:6.1f} x {b.ylen:6.1f} x {b.zlen:5.1f} mm   {s.val().Volume()/1000:6.1f} cm3")


if __name__ == "__main__":
    main()
