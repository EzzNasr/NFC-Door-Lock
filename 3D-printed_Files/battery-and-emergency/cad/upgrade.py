"""Battery holder and outside key release for the magnetic hook lock: parametric CAD (CadQuery).

Uses the lock in ../../magnetic-hook-lock/cad/lock.py and the same axes: x = from the hook pivot
towards the door, y = up, z = out of the wall into the room. That lock's files are not changed;
the parts that need a new shape are made here as variants.

    python upgrade.py         write ../stl and ../step
"""
import math
import sys
from dataclasses import dataclass
from pathlib import Path
import cadquery as cq

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "magnetic-hook-lock" / "cad"))
import lock
from lock import p, box, cyl, poly, pol, wp

# The wide fork needs room, so two of the three servo bracket legs move outwards.
lock.LEGS = [(-22.5, 36), (-21, -12), (34, -24)]


@dataclass
class U:
    # key lever. All positions are on the door, measured from the hook pivot
    kx: float = 110.0            # key axis
    ky: float = 76.0
    arm: float = 88.0            # key axis to pin
    pin_d: float = 6.0
    pin_z0: float = 38.5
    arm_z0: float = 51.0
    arm_t: float = 5.0
    arm_w: float = 9.0
    home: float = -60.0          # arm angle with the key out
    end: float = -190.0          # arm angle at the hard stop
    # lift bar on the front of the hook (takes the place of the knob)
    bar_y: float = -2.0          # lower face, seen with the hook locked
    bar_w: float = 4.5
    bar_r0: float = 40.0
    bar_r1: float = 101.0
    bar_z0: float = 36.5
    bar_z1: float = 48.0
    # hub that turns with the key
    hub_d: float = 17.0
    fl_d: float = 27.0           # flange behind the key plate
    fl_t: float = 4.0
    z_fl: float = 3.0            # room for the cylinder's steel back plate
    plate_t: float = 10.0
    tail_w: float = 6.4          # slot for the cylinder's flat tail bar. Measure yours
    tail_t: float = 2.6
    # wide fork: the hook can move freely between locked and raised while the fork is parked
    play: float = 43.0           # degrees each way
    park: float = 40.0
    f_lock: float = -28.0
    f_unlock: float = 120.2
    # backup supply (measure the one you buy)
    ups_l: float = 116.0
    ups_w: float = 60.0
    ups_h: float = 26.0
    ups_fit: float = 1.5
    wall: float = 2.6


u = U()
C = (u.kx, u.ky)


def tri_holes(r, a0, n=3):
    return [(C[0] + r * math.cos(math.radians(a0 + 360 / n * i)), C[1] + r * math.sin(math.radians(a0 + 360 / n * i))) for i in range(n)]


BAR_SCREWS = [(66, 6.6), (94, 6.6)]


def hook():
    """The lock's hook without its knob, with two holes for the lift bar."""
    z1 = lock.hook_z1
    h = lock.hook().cut(cyl(p.knob_x, 2, z1, z1 + 20, 14))
    for x, y in BAR_SCREWS:
        h = h.cut(cyl(x, y, z1 - 7, z1 + 1, 2.6))
    return h


def lift_bar():
    """Bar on the hook. The key lever pushes its lower face; from inside a hand can lift it."""
    z0 = lock.hook_z1
    y0, y1 = u.bar_y, u.bar_y + u.bar_w
    b = box(u.bar_r0, u.bar_r1, y0, y1, u.bar_z0, u.bar_z1).union(box(60.5, u.bar_r1, y0, y1, z0, u.bar_z0 + 1))
    b = b.edges("|Y and >Z").chamfer(2.0)
    for x, y in BAR_SCREWS:
        b = b.union(box(x - 5, x + 5, y0, y + 4, z0, z0 + 5))
        b = b.cut(cyl(x, y, z0 - 1, z0 + 6, 3.4))
    return b


def bar_screw():
    s = None
    for x, y in BAR_SCREWS:
        q = cyl(x, y, lock.hook_z1 - 5, lock.hook_z1 + 5, 2.5).union(cyl(x, y, lock.hook_z1 + 5, lock.hook_z1 + 7, 5.5))
        s = q if s is None else s.union(q)
    return s


def fork():
    """Wide fork, drawn at angle 0. A finger on each side, free over 2 x play."""
    z0, z1 = p.fork_z0, p.fork_z0 + p.fork_t
    half = p.peg_d / 2
    f = cyl(0, 0, z0, z1, 21).union(box(-18.5, 0, -4.5, 4.5, z0, z1))
    a = u.play + 12
    f = f.union(lock.sector(21.5, -a, a, z0, z1))
    for s in (-1, 1):
        fin = box(6, 33, min(s * half, s * (half + 6)), max(s * half, s * (half + 6)), z0, z1).edges("|Z and >X").fillet(1.5)
        f = f.union(fin.rotate((0, 0, 0), (0, 0, 1), s * u.play))
    f = f.cut(cyl(0, 0, z0 - 1, z1 + 1, 7.6))
    f = f.cut(poly([(-17.5, -2.4), (0, -3.4), (10.4, -2.8), (10.4, 2.8), (0, 3.4), (-17.5, 2.4)], z0 - 1, z0 + 1.8))
    for x in (-14, -10, 8):
        f = f.cut(cyl(x, 0, z0 - 1, z1 + 1, 1.6))
    return f


def base():
    return lock.base()


def front_plate():
    f = lock.front_plate()
    x, y = lock.LEGS[2]                      # the leg stands beside the rib
    return f.cut(cyl(x, y, lock.plate_z, p.rib_z + 1, 10), clean=False)


def servo_bracket():
    zt = p.case_top_z + p.sv_tab
    zb = zt - 4
    xa, xb = p.sv_short - p.sv_l, p.sv_short
    cx = (xa + xb) / 2
    b = box(cx - 19, cx + 19, -9.6, 9.6, zb, zt)
    b = b.union(poly([(-27, 36), (-22.5, 40.5), (-18, 36), (-13, 9), (5, 2), (10, -8), (37, -20), (36, -28.3), (-20, -16.5), (-26, -12)], zb, zt))
    for x, y in lock.LEGS:
        b = b.union(cyl(x, y, lock.plate_z, zt, 9))
    b = b.cut(box(xa - 0.3, xb + 0.3, -p.sv_w / 2 - 0.25, p.sv_w / 2 + 0.25, zb - 1, zt + 1))
    for s in (-1, 1):
        b = b.cut(cyl(cx + s * p.sv_holes / 2, 0, zb - 1, zt + 1, 1.7))
    for x, y in lock.LEGS:
        b = b.cut(cyl(x, y, lock.plate_z - 1, zt + 1, 3.4))
    return b


# ---- key lever on the door -----------------------------------------------------
PLATE_SCREWS = [(C[0] + 25 * math.cos(math.radians(a)), C[1] + 25 * math.sin(math.radians(a))) for a in (130, 36, -58)]
Z_PLATE = u.z_fl + u.fl_t + 0.4             # inside face of the key plate's roof
Z_TOP = Z_PLATE + 6.0


def c_cyl(z0, z1, d):
    return cyl(C[0], C[1], z0, z1, d)


def turn(s, a):
    return s.rotate((C[0], C[1], 0), (C[0], C[1], 1), a)


def key_plate():
    """Bearing for the hub, screwed to the door over the cylinder's back plate."""
    k = c_cyl(0, Z_TOP, 35)
    for x, y in PLATE_SCREWS:
        k = k.union(cq.Workplane("XY").add(cq.Solid.extrudeLinear(
            cq.Wire.assembleEdges(wp(0).center((x + C[0]) / 2, (y + C[1]) / 2).transformed(
                rotate=(0, 0, math.degrees(math.atan2(y - C[1], x - C[0])))).slot2D(25 + 9, 9).val().Edges()), [], cq.Vector(0, 0, 5))))
    k = k.union(c_cyl(0, Z_TOP + 6, 24)).clean()
    k = k.cut(c_cyl(-1, Z_PLATE, u.fl_d + 1.0)).cut(c_cyl(-1, Z_TOP + 10, u.hub_d + 0.5))
    for x, y in PLATE_SCREWS:
        k = k.cut(cyl(x, y, -1, 9, 3.8)).cut(wp(3.0).center(x, y).circle(1.9).workplane(offset=2.01).circle(3.8).loft())
    # stop lug, inside the flange's cut-out
    lug = c_cyl(u.z_fl - 0.5, Z_PLATE + 0.5, u.fl_d + 2).cut(c_cyl(0, 20, u.hub_d + 1.6))
    lug = lug.intersect(turn(box(C[0], C[0] + 30, C[1] - 3, C[1] + 3, 0, 20), LUG_A))
    return k.union(lug)


SWEEP = u.home - u.end
LUG_A = 90.0
LUG_HALF = math.degrees(math.asin(3 / 9.3)) + 0.5      # half width of the lug seen from the axis


def key_hub():
    """Turns with the key. Drawn with the arm at angle 0."""
    z1 = u.arm_z0 + u.arm_t
    h = c_cyl(u.z_fl, u.z_fl + u.fl_t, u.fl_d).union(c_cyl(u.z_fl, u.arm_z0, u.hub_d))
    sq = box(C[0] - 5, C[0] + 5, C[1] - 5, C[1] + 5, u.arm_z0 - 1, z1 - 0.2)
    h = h.union(sq)
    # flange cut-out: the fixed lug is met at home on one side and at the end stop on the other
    a0, a1 = LUG_A - u.home - LUG_HALF, LUG_A - u.end + LUG_HALF
    n = 30
    cut = poly([C] + [(C[0] + 30 * math.cos(math.radians(a0 + (a1 - a0) * i / n)), C[1] + 30 * math.sin(math.radians(a0 + (a1 - a0) * i / n)))
                      for i in range(n + 1)], u.z_fl - 1, u.z_fl + u.fl_t).cut(c_cyl(0, 20, u.hub_d))
    h = h.cut(cut)
    h = h.cut(box(C[0] - u.tail_w / 2, C[0] + u.tail_w / 2, C[1] - u.tail_t / 2, C[1] + u.tail_t / 2, 0, u.z_fl + 26))
    h = h.cut(c_cyl(z1 - 12, z1 + 1, 2.6))
    return h


def key_lever():
    """Arm with the pin that lifts the bar. Drawn at angle 0."""
    z0, z1 = u.arm_z0, u.arm_z0 + u.arm_t
    x1 = C[0] + u.arm
    a = c_cyl(z0, z1, 21).union(box(C[0], x1, C[1] - u.arm_w / 2, C[1] + u.arm_w / 2, z0, z1)).union(cyl(x1, C[1], z0, z1, u.arm_w))
    a = a.union(cyl(x1, C[1], u.pin_z0, z0 + 1, u.pin_d).faces("<Z").edges().chamfer(0.8))
    a = a.cut(box(C[0] - 5.12, C[0] + 5.12, C[1] - 5.12, C[1] + 5.12, z0 - 1, z1 + 1))
    return a


def key_cap():
    """Washer that holds the lever on the hub (one M3 screw)."""
    z = u.arm_z0 + u.arm_t
    return c_cyl(z, z + 2.5, 18).faces(">Z").edges().chamfer(0.8).cut(c_cyl(z - 1, z + 4, 3.4))


def cylinder(door_t=40.0):
    """Rim cylinder with steel back plate and tail bar, for checking and pictures only."""
    c = c_cyl(-door_t - 3, -door_t, 38).union(c_cyl(-door_t, -6, 28))
    c = c.union(c_cyl(-0.0, 2.0, 27).cut(box(C[0] - 4, C[0] + 4, C[1] - 4, C[1] + 4, -1, 4)))
    return c


def tail_bar():
    return box(C[0] - 3, C[0] + 3, C[1] - 1.1, C[1] + 1.1, -8, u.z_fl + 24)


# ---- tray for the backup supply --------------------------------------------------
def ups_tray():
    """Open tray on the wall. Drawn with its back on z = 0, long side along x, centred."""
    L, W, H, t = u.ups_l + 2 * u.ups_fit, u.ups_w + 2 * u.ups_fit, u.ups_h, u.wall
    b = box(-L / 2 - t, L / 2 + t, -W / 2 - t, W / 2 + t, 0, H + 6 + t).edges("|Z").fillet(4)
    b = b.cut(box(-L / 2, L / 2, -W / 2, W / 2, 3, H + 60))            # supply rests on ribs, 4 mm air behind it
    for x in (-L / 2 + 14, 0, L / 2 - 14):
        b = b.union(box(x - 2, x + 2, -W / 2, W / 2, 3, 7))
    # air slots in the long sides, wide cable openings in the short sides
    for i in range(-4, 5):
        b = b.cut(box(i * 11 - 2.5, i * 11 + 2.5, -W, W, 9, H))
    b = b.cut(box(-L, L, -W / 2 + 8, W / 2 - 8, 9, H + 60))
    # wall screws
    for x in (-L / 4, L / 4):
        b = b.cut(cyl(x, 0, -1, 9, 4.5)).cut(cyl(x, 0, 2.0, 9, 9))
    # posts for the strap
    for s in (-1, 1):
        y = s * (W / 2 + t + 4)
        b = b.union(cyl(0, y, 0, H + 6 + t, 10)).union(box(-5, 5, min(y, s * W / 2 + s * 0.5), max(y, s * W / 2 + s * 0.5), 0, H + 6 + t))
        b = b.cut(cyl(0, y, H - 8, H + 30, 2.6))
    return b


def ups_strap():
    W, t = u.ups_w + 2 * u.ups_fit, u.wall
    z = u.ups_h + 6 + t
    y = W / 2 + t + 4
    s = box(-6, 6, -y, y, z, z + 3).union(cyl(0, y, z, z + 3, 12)).union(cyl(0, -y, z, z + 3, 12))
    for q in (-1, 1):
        s = s.cut(cyl(0, q * y, z - 1, z + 4, 3.4))
    return s


def ups_body():
    return box(-u.ups_l / 2, u.ups_l / 2, -u.ups_w / 2, u.ups_w / 2, 7, 7 + u.ups_h).edges("|Z").fillet(6).edges(">Z").fillet(2)


NEW = {"lift_bar": lift_bar, "key_plate": key_plate, "key_hub": key_hub, "key_lever": key_lever, "key_cap": key_cap,
       "ups_tray": ups_tray, "ups_strap": ups_strap}
CHANGED = {"base": base, "front_plate": front_plate, "hook": hook, "fork": fork, "servo_bracket": servo_bracket}
SAME = {"release_peg": lock.peg, "ring": lock.ring}
PIVOT_TURNS = not hasattr(lock, "bolt")      # newer lock: a rod that turns with the hook
BOUGHT = {"servo": lock.servo, "horn": lock.horn, "bolt": lock.rod if PIVOT_TURNS else lock.bolt, "bar_screws": bar_screw, "cylinder": cylinder,
          "tail_bar": tail_bar, "ups_body": ups_body}
TRAY_AT = (-190.0, 20.0, 0.0)               # in the assembly, beside the lock
MOVES = {"fork": u.park, "horn": u.park, "key_hub": u.home, "key_lever": u.home, "tail_bar": u.home, "key_cap": u.home}


def placed(name, s):
    if name in ("fork", "horn"):
        return s.rotate((0, 0, 0), (0, 0, 1), MOVES[name])
    if name in MOVES:
        return turn(s, MOVES[name])
    if name.startswith("ups"):
        return s.translate(TRAY_AT)
    return s


def print_pose(name, s):
    if name == "ring" or name == "lift_bar":
        s = s.rotate((0, 0, 0), (1, 0, 0), 90)
    if name in ("servo_bracket", "release_peg", "key_plate", "key_lever"):
        s = s.rotate((0, 0, 0), (1, 0, 0), 180)
    b = s.val().BoundingBox()
    return s.translate((-(b.xmin + b.xmax) / 2, -(b.ymin + b.ymax) / 2, -b.zmin))


def main():
    root = Path(__file__).resolve().parent.parent
    printed = {**CHANGED, **NEW, **SAME}
    shapes = {k: f() for k, f in {**printed, **BOUGHT}.items()}
    for k in printed:
        v = shapes[k].val()
        assert len(shapes[k].solids().vals()) == 1 and v.isValid(), k
    for hand, sx in lock.HANDS.items():
        for d in ("stl", "step"):
            (root / d / hand).mkdir(parents=True, exist_ok=True)
        asm = cq.Assembly(name="hook_lock_with_backup_" + hand.replace("-", "_"))
        for k, s in shapes.items():
            m = placed(k, s)
            asm.add(m if sx == 1 else m.mirror("YZ"), name=k)
            if k in printed:
                q = print_pose(k, s if sx == 1 else s.mirror("YZ"))
                cq.exporters.export(q, str(root / "stl" / hand / f"{k}.stl"), tolerance=0.03, angularTolerance=0.15)
                cq.exporters.export(q, str(root / "step" / hand / f"{k}.step"))
        asm.export(str(root / "step" / hand / "assembly_locked.step"))
    for k in printed:
        b = print_pose(k, shapes[k]).val().BoundingBox()
        print(f"{k:14s} {b.xlen:6.1f} x {b.ylen:6.1f} x {b.zlen:5.1f} mm   {shapes[k].val().Volume()/1000:6.1f} cm3")


if __name__ == "__main__":
    main()
