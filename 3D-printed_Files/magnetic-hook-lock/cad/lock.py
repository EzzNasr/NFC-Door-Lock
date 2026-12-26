"""Magnetic hook lock: parametric CAD (CadQuery).

Axes: x = from the hook pivot towards the frame, y = up, z = out of the wall into
the room. The pivot is the origin and z = 0 is the inside face of the door and frame.
The lock sits on the door and the ring on the frame. The model is drawn with the
frame on the right; HANDS mirrors it for the other side.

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
    # steel angle bracket, 75 x 50 mm, 20 wide, 3 thick (measure yours)
    br_l: float = 75.0           # long side, outside
    br_leg: float = 50.0         # short side, outside
    br_w: float = 20.0
    br_t: float = 3.0
    br_hole: float = 48.5        # screw hole, from the pivot = 36.5 mm from the end of the long side
    br_x: float = 12.0           # where it sits, from the pivot
    br_y: float = 5.6
    br_z: float = 12.5
    # holder and hook
    travel: float = 80.0         # degrees, locked = 0
    hook_z0: float = 10.5        # back of the holder
    hook_t: float = 22.0
    holder_r: float = 56.0
    arm_lo: float = -7.0
    arm_hi: float = 14.0
    hub_r: float = 12.0
    gap: float = 0.5             # hook to base / front plate
    # pin
    pin_d: float = 4.0           # M4 bolt
    pin_hole: float = 4.4
    # magnets: 6 x 3 mm discs
    mag_d: float = 6.0
    mag_t: float = 3.0
    mag_fit: float = 0.2
    mag_r: float = 38.0
    mag_gap_locked: float = 8.0  # air gap between the seated magnets; the steel hook's weight does most here
    mag_gap_raised: float = 2.8
    # housing
    r_house: float = 57.0
    x_min: float = -28.0
    y_min: float = -31.0
    plate_t: float = 6.0
    rib_z: float = 44.0
    # fork and release peg
    peg_r: float = 28.0
    peg_d: float = 8.0
    fork_play: float = 12.0      # degrees each way
    fork_z0: float = 40.0
    fork_t: float = 4.0
    # magnet link between motor and fork: 3 pairs of the same discs
    link_r: float = 14.5
    link_angles: tuple = (55.0, 140.0, -100.0)   # uneven, so all three meet in one position only
    link_face: float = 0.6       # fork to motor disc
    link_gap: float = 0.8        # magnet to magnet
    link_rim: float = 18.5
    spigot_d: float = 10.0
    disc_t: float = 4.0
    # servo (SG90 type)
    case_top_z: float = 55.2
    sv_l: float = 22.7
    sv_w: float = 12.2
    sv_h: float = 22.7
    sv_short: float = 5.9        # shaft to near end of case
    sv_tab: float = 4.2          # case top to tab
    sv_tab_l: float = 32.3
    sv_holes: float = 28.0
    # ring on the frame
    ring_back: float = 3.2
    ring_h: float = 14.0
    ring_wall: float = 4.5
    ring_front: float = 8.0
    funnel: float = 4.0
    # key release on the outside
    wall: float = 40.0           # door thickness (measure this)
    nut_pocket: float = 6.6      # two thin-set M4 nuts locked together in the hook
    box: float = 80.0            # outside box, square
    box_d: float = 44.0          # how far it stands out
    box_r: float = 36.0          # room inside for the cam
    lock_d: float = 19.0         # barrel of an ordinary 20 mm cam lock
    lock_flat: float = 16.0
    lock_len: float = 20.0       # head to cam
    cam_w: float = 14.0          # 12 to 16 fits
    cam_l: float = 30.0          # centre to end, 24 to 34 fits
    cam_t: float = 2.5
    cam_rest: float = -45.0      # key turns the cam from here by 90 degrees
    dog_r: float = 16.0
    dog_d: float = 6.0


p = P()
DOOR_SCREWS = [(49, -21), (20, -23), (-21, -24), (-21, 50)]
LEGS = [(-22.5, 13), (-21, -12), (6, -24)]
hook_z1 = p.hook_z0 + p.hook_t
z_mid = p.hook_z0 + p.hook_t / 2
base_z = p.hook_z0 - p.gap            # floor of the base
wall_z = hook_z1 + p.gap              # top of the base walls
plate_z = wall_z + p.plate_t
disc_z = p.fork_z0 + p.fork_t + p.link_face
horn_z = disc_z + p.disc_t - 1.8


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


def hexa(z0, z1, af):
    return wp(z0).polygon(6, af / math.cos(math.pi / 6)).extrude(z1 - z0)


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
    for x, y in DOOR_SCREWS:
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
    for x, y in DOOR_SCREWS:
        f = f.cut(cyl(x, y, wall_z - 1, p.rib_z + 1, 4.6), clean=False)
        f = f.cut(cyl(x, y, plate_z - 2.5, p.rib_z + 1, 9.2), clean=False)
    for x, y in LEGS:
        f = f.cut(cyl(x, y, wall_z - 1, plate_z + 1, 3.4), clean=False)
    return f


def bracket():
    """Bought steel angle bracket: the hook itself. The long side is the arm, the short side drops into the ring."""
    x1, y1, t = p.br_x + p.br_l, p.br_y + p.br_t, p.br_t
    prof = [(p.br_x, p.br_y), (x1 - t, p.br_y), (x1 - t, y1 - p.br_leg), (x1, y1 - p.br_leg), (x1, y1), (p.br_x, y1)]
    b = poly(prof, p.br_z, p.br_z + p.br_w)
    b = b.edges(cq.selectors.NearestToPointSelector((x1, y1, p.br_z + p.br_w / 2))).fillet(4.0)
    b = b.edges(cq.selectors.NearestToPointSelector((x1 - t, p.br_y, p.br_z + p.br_w / 2))).fillet(1.0)
    return b.cut(cq.Workplane("XZ", origin=(p.br_hole, 50, p.br_z + p.br_w / 2)).circle(2.3).extrude(100))


def hook():
    """Printed holder: joins the steel bracket to the rod, and carries the magnets and the release peg."""
    z0, z1 = p.hook_z0, hook_z1
    h = box(0, 70, p.arm_lo, p.arm_hi, z0, z1).intersect(cyl(0, 0, z0, z1, 2 * p.holder_r))
    h = h.union(cyl(0, 0, z0, z1, 2 * p.hub_r)).clean()
    h = h.faces("<Z or >Z").edges().chamfer(0.8)
    h = h.cut(box(p.br_x - 0.3, 80, p.br_y - 0.1, p.br_y + p.br_t + 0.1, p.br_z - 0.05, z1 + 1))      # slot for the bracket, open to the front
    h = h.cut(cyl(0, 0, z0 - 1, z1 + 1, p.pin_hole))
    h = h.cut(hexa(z1 - p.nut_pocket, z1 + 1, 7.3))          # two M4 nuts: the hook turns with the rod
    h = h.cut(cyl(p.peg_r, 0, z1 - 6.5, z1 + 1, p.peg_d + 0.5))
    h = h.cut(cyl(p.peg_r, 0, z1 - 6.5 - p.mag_t - 0.2, z1, p.mag_d + p.mag_fit))
    # M4 countersunk screw through a hole of the bracket, nut underneath
    zc = p.br_z + p.br_w / 2
    q = cq.Workplane("XZ", origin=(p.br_hole, p.arm_hi + 1, zc))
    h = h.cut(q.circle(2.2).extrude(40))
    h = h.cut(cq.Workplane("XZ", origin=(p.br_hole, p.arm_hi + 0.01, zc)).circle(4.4).workplane(offset=2.4).circle(2.2).loft())
    h = h.cut(cq.Workplane("XZ", origin=(p.br_hole, p.arm_lo + 3.6, zc)).polygon(6, 7.3 / math.cos(math.pi / 6)).extrude(10))
    return h.cut(magnet_cut(0, p.arm_lo, 1, HOOK_RECESS)).cut(magnet_cut(0, p.arm_hi, -1, HOOK_RECESS))


def bracket_screw():
    zc = p.br_z + p.br_w / 2
    s = cq.Workplane("XZ", origin=(p.br_hole, p.arm_hi - 0.3, zc)).circle(2.0).extrude(20)
    s = s.union(cq.Workplane("XZ", origin=(p.br_hole, p.arm_hi - 0.3, zc)).circle(3.9).workplane(offset=2.0).circle(2.0).loft())
    return s.union(cq.Workplane("XZ", origin=(p.br_hole, p.arm_lo + 3.5, zc)).polygon(6, 7.0 / math.cos(math.pi / 6)).extrude(3.2))


def link_pockets(z0, z1):
    c = None
    for a in p.link_angles:
        q = cyl(*pol(p.link_r, a), z0, z1, p.mag_d + p.mag_fit)
        c = q if c is None else c.union(q)
    return c


def fork():
    """Turns freely on the motor disc. Only magnets carry it round."""
    z0, z1 = p.fork_z0, p.fork_z0 + p.fork_t
    half = p.peg_r * math.sin(math.radians(p.fork_play)) + p.peg_d / 2
    f = cyl(20, 0, z0, z1, 33).union(cyl(0, 0, z0, z1, 2 * p.link_rim))
    jaw = box(20, 50, -half, half, z0 - 1, z1 + 1).union(cyl(20, 0, z0 - 1, z1 + 1, 2 * half - 1.2))
    f = f.cut(jaw).intersect(cyl(0, 0, z0, z1, 72))
    f = f.cut(cyl(0, 0, z0 - 1, z1 + 1, p.spigot_d + 0.4))
    return f.cut(link_pockets(z1 - p.mag_t - 0.1, z1 + 1))


def motor_disc():
    """Fixed to the servo horn. Its magnets face the ones in the fork."""
    z0, z1, zh = disc_z, disc_z + p.disc_t, horn_z
    d = cyl(0, 0, z0, z1, 2 * p.link_rim)
    d = d.union(cyl(0, 0, z0 - p.link_face, z0 + 1, p.spigot_d + 3.2))          # shoulder the fork runs on
    d = d.union(cyl(0, 0, p.fork_z0 + 0.4, z0 + 1, p.spigot_d))
    d = d.cut(cyl(0, 0, p.fork_z0 - 1, z1 + 1, 5.2)).cut(cyl(0, 0, zh, z1 + 1, 7.6))
    d = d.cut(poly([(-17.0, -2.4), (0, -3.4), (10.4, -2.8), (10.4, 2.8), (0, 3.4), (-17.0, 2.4)], zh, z1 + 1))
    for x in (-14, -10, 8):
        d = d.cut(cyl(x, 0, z0 - 1, z1 + 1, 1.6))
    return d.cut(link_pockets(z0 - 1, z0 + p.mag_t + 0.1))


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
    """Inside edges of the ring in x: the bracket's short side, everywhere it passes the ring on its way down."""
    x1, tip = p.br_x + p.br_l, p.br_leg - p.br_y - p.br_t
    return x1 - p.br_t - 0.8 - p.tol_x, math.hypot(x1, tip) + p.tol_x


def ring():
    x0, x1 = ring_span()
    top = p.br_y - 0.7 - p.tol_y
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
    for x, y in [(x0 + 5, 6), (x1 - 5, 6), (x1 + w + 7, (top + bot) / 2)]:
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
    z = horn_z
    h = poly([(-16.5, -2), (0, -3.1), (10, -2.4), (10, 2.4), (0, 3.1), (-16.5, 2)], z + 0.1, z + 1.7)
    return h.union(cyl(0, 0, z + 0.1, z + 4.2, 7)).cut(cyl(0, 0, z + 1.2, z + 5, 4.9))


# ---- key release, on the outside of the door ----------------------------------
def out(d):
    """z of a point d mm behind the front face of the outside box."""
    return -p.wall - p.box_d + d


def key_box():
    """Screwed over the rod end. Holds the cam lock in line with the pivot."""
    h = p.box / 2
    b = box(-h, h, -h, h, out(0), out(p.box_d)).edges("|Z").fillet(8).faces("<Z").edges().chamfer(1.2)
    b = b.cut(cyl(0, 0, out(4), out(p.box_d) + 1, 2 * p.box_r))
    g = 0.3
    hole = cyl(0, 0, out(-1), out(5), p.lock_d + g).intersect(box(-20, 20, -(p.lock_flat + g) / 2, (p.lock_flat + g) / 2, out(-1), out(5)))
    b = b.cut(hole.rotate((0, 0, 0), (0, 0, 1), p.cam_rest))
    for x in (-1, 1):
        for y in (-1, 1):
            c = h - 8.5
            b = b.cut(cyl(x * c, y * c, out(-1), out(p.box_d) + 1, 4.6)).cut(cyl(x * c, y * c, out(-1), out(p.box_d - 8), 9.2))
    return b


def key_plate():
    """Bearing for the outside end of the rod. Goes on first and centres the box."""
    k = cyl(0, 0, out(p.box_d - 4), out(p.box_d), 2 * p.box_r - 0.6)
    k = k.cut(cyl(0, 0, out(0), 0, p.pin_hole))
    for a in (90, 210, 330):
        x, y = pol(26, a)
        z = out(p.box_d - 4)
        k = k.cut(cyl(x, y, z - 1, z + 6, 3.8)).cut(cq.Workplane("XY", origin=(x, y, z - 0.01)).circle(3.9).workplane(offset=2.0).circle(1.9).loft())
    return k


def key_arm():
    """Clamped on the rod between two nuts. The cam pushes its dog round."""
    z0, z1 = out(28), out(36)
    k = cyl(0, 0, z0, z1, 20).union(cyl(p.dog_r, 0, z0, z1, 11)).union(box(0, p.dog_r, -5.5, 5.5, z0, z1))
    k = k.union(cyl(p.dog_r, 0, out(18.5), z0 + 1, p.dog_d))
    k = k.cut(cyl(0, 0, z0 - 1, z1 + 1, p.pin_hole)).cut(hexa(z0 - 1, z0 + 3.4, 7.3))
    return k


def rod():
    """M4 threaded rod with its nuts: the pivot, and the link to the outside."""
    r = cyl(0, 0, out(28.6), plate_z - 1.1, p.pin_d)
    for z in (hook_z1 - 6.5, hook_z1 - 3.25):
        r = r.union(hexa(z, z + 3.2, 7.0))
    return r.union(hexa(out(28.7), out(31.3), 7.0)).union(hexa(out(36), out(39.2), 7.0))


def cam_lock():
    c = cyl(0, 0, out(0), out(p.lock_len), p.lock_d - 0.1)
    c = c.intersect(box(-20, 20, -p.lock_flat / 2, p.lock_flat / 2, out(0), out(30)).rotate((0, 0, 0), (0, 0, 1), p.cam_rest))
    c = c.union(cyl(0, 0, out(-2.5), out(0), 23)).union(cyl(0, 0, out(4), out(9), 25))
    return c.cut(box(-4, 4, -0.7, 0.7, out(-3), out(8)).rotate((0, 0, 0), (0, 0, 1), p.cam_rest))


def cam():
    """Cam of the lock, drawn pointing along +x."""
    z0, z1 = out(p.lock_len), out(p.lock_len + p.cam_t)
    c = box(-p.cam_w / 2, p.cam_l, -p.cam_w / 2, p.cam_w / 2, z0, z1)
    return c.union(cyl(0, 0, z1, out(26.5), 8))


PRINTED = {"base": base, "front_plate": front_plate, "hook": hook, "fork": fork, "motor_disc": motor_disc,
           "release_peg": peg, "servo_bracket": servo_bracket, "ring": ring,
           "key_box": key_box, "key_plate": key_plate, "key_arm": key_arm}
BOUGHT = {"servo": servo, "horn": horn, "rod": rod, "cam_lock": cam_lock, "cam": cam, "bracket": bracket, "bracket_screw": bracket_screw}
HANDS = {"frame-right": 1, "frame-left": -1}     # where the frame is, seen from inside the room


def print_pose(name, s):
    if name == "ring":                       # stands on its lower edge
        s = s.rotate((0, 0, 0), (1, 0, 0), 90)
    if name in ("servo_bracket", "release_peg", "key_plate", "key_arm", "motor_disc"):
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
            if k == "cam":
                s = s.rotate((0, 0, 0), (0, 0, 1), p.cam_rest)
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
