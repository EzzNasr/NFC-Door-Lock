"""Tray for the battery backup: parametric CAD (CadQuery). x along the battery, y up, z out of the wall.

    python tray.py         write ../stl and ../step
"""
from dataclasses import dataclass
from pathlib import Path
import cadquery as cq


@dataclass
class U:
    # battery tray (measure your battery and boards)
    bat_l: float = 72.0          # one protected 18650 pack with wires
    bat_w: float = 20.0
    bat_h: float = 20.0
    brd_w: float = 32.0          # bay for the charger, switch-over and booster boards
    bay_l: float = 82.0
    bay_h: float = 24.0
    wall: float = 2.6



u = U()


def cyl(x, y, z0, z1, d):
    return cq.Workplane("XY", origin=(0, 0, z0)).center(x, y).circle(d / 2).extrude(z1 - z0)


def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY", origin=(0, 0, z0)).center((x0 + x1) / 2, (y0 + y1) / 2).rect(x1 - x0, y1 - y0).extrude(z1 - z0)


def battery_tray():
    """Two bays with a wall between: battery on one side, warm boards on the other. Back on z = 0, centred."""
    t, L, H = u.wall, u.bay_l, u.bay_h
    bw = u.bat_w + 2.0
    W = bw + 3.0 + u.brd_w
    z1 = 3 + 4 + H
    b = box(-L / 2 - t, L / 2 + t, -W / 2 - t, W / 2 + t, 0, z1).edges("|Z").fillet(4)
    b = b.cut(box(-L / 2, L / 2, -W / 2, W / 2, 3, z1 + 1))
    yw = -W / 2 + bw                                                # battery below, boards above: heat rises away
    b = b.union(box(-L / 2 - 1, L / 2 + 1, yw, yw + 3, 2, z1 - 4))
    for x in (-L / 2 + 12, 0, L / 2 - 12):
        b = b.union(box(x - 2, x + 2, -W / 2 - 1, W / 2 + 1, 2, 7))    # ribs: 4 mm of air behind everything
    for i in range(-3, 4):
        b = b.cut(box(i * 11 - 2.5, i * 11 + 2.5, -W, W, 9, H))        # air slots, through all three long walls
    for y0, y1 in ((-W / 2 + 6, yw - 6), (yw + 8, W / 2 - 8)):
        b = b.cut(box(-L, L, y0, y1, 9, z1 + 1))                     # cable openings
    for x in (-L / 4, L / 4):
        y = yw + 3 + u.brd_w / 2
        b = b.cut(cyl(x, y, -1, 9, 4.5)).cut(cyl(x, y, 1.8, 3.5, 9))
    for s in (-1, 1):
        y = s * (W / 2 + t + 4)
        b = b.union(cyl(0, y, 0, z1, 10)).union(box(-5, 5, min(y, s * (W / 2 + 0.5)), max(y, s * (W / 2 + 0.5)), 0, z1))
        b = b.cut(cyl(0, y, H - 8, z1 + 1, 2.6))
    return b


def _tray_w():
    return u.bat_w + 2.0 + 3.0 + u.brd_w


def battery_strap():
    y, z = _tray_w() / 2 + u.wall + 4, 7 + u.bay_h
    s = box(-6, 6, -y, y, z, z + 3).union(cyl(0, y, z, z + 3, 12)).union(cyl(0, -y, z, z + 3, 12))
    for q in (-1, 1):
        s = s.cut(cyl(0, q * y, z - 1, z + 4, 3.4))
    return s


def battery():
    y = -_tray_w() / 2 + 1 + u.bat_w / 2
    return cq.Workplane("YZ", origin=(-u.bat_l / 2, y, 7.1 + u.bat_h / 2)).circle(min(u.bat_w, u.bat_h) / 2 - 0.2).extrude(u.bat_l)


def boards():
    """Charger, switch-over and booster, as plain blocks."""
    y = _tray_w() / 2 - u.brd_w / 2
    out = None
    for x0, x1, h in ((-39, -11, 5), (-8, 6, 4), (9, 39, 7)):
        q = box(x0, x1, y - 9, y + 9, 7.1, 7.1 + h)
        out = q if out is None else out.union(q)
    return out


def main():
    root = Path(__file__).resolve().parent.parent
    for d in ("stl", "step"):
        (root / d).mkdir(exist_ok=True)
    for name, f in (("battery_tray", battery_tray), ("battery_strap", battery_strap)):
        s = f()
        assert len(s.solids().vals()) == 1 and s.val().isValid(), name
        b = s.val().BoundingBox()
        s = s.translate((0, 0, -b.zmin))
        cq.exporters.export(s, str(root / "stl" / f"{name}.stl"), tolerance=0.03, angularTolerance=0.15)
        cq.exporters.export(s, str(root / "step" / f"{name}.step"))
        print(f"{name:14s} {b.xlen:6.1f} x {b.ylen:6.1f} x {b.zlen:5.1f} mm")


if __name__ == "__main__":
    main()
