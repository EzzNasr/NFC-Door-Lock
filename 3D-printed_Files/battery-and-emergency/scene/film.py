"""Blender films of the two iterations: 1 = outside key, 2 = battery backup.

    python film.py 1 stills OUT_DIR [NAME ...]     still pictures
    python film.py 1 frames OUT_DIR PART PARTS     render every PARTS-th unique frame not yet in OUT_DIR
    python film.py 1 film FRAMES_DIR OUT.mp4       join the frames, add captions
    python film.py 1 info                          frame count and unique frames

Reuses the scene in ../../magnetic-hook-lock/scene and the checked angles of both folders.
Iteration 1 shows the hook with its lift bar and no battery. Iteration 2 shows the lock as it is and the battery tray.
Needs bpy, cadquery, numpy, pillow and ffmpeg.
"""
import json
import math
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "cad"), str(HERE.parents[1] / "magnetic-hook-lock" / "scene")]
import upgrade as up
from upgrade import u, lock, p, C
import scene as S
import bpy
from mathutils import Vector

FPS = S.FPS
MO = json.loads((HERE.parent / "checks" / "motion.json").read_text())
MM, H, R = S.MM, S.H, S.R
WALL_Z = -12.0
TRAY = (-190.0, 20.0)
READER = (4.0, 5.0)              # outside, on the frame
LIGHTS = {}
KEY = sys.argv[1:2] != ["2"]       # iteration 1


def glow(name, rgb):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*[c ** 2.2 for c in rgb], 1)
    b.inputs["Emission Color"].default_value = (*[c ** 2.2 for c in rgb], 1)
    b.inputs["Emission Strength"].default_value = 0
    return m


def cable(name, pts, r, material):
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = r * MM; cu.bevel_resolution = 4
    s = cu.splines.new("BEZIER"); s.bezier_points.add(len(pts) - 1)
    for b, q in zip(s.bezier_points, pts):
        b.co = S.w(*q); b.handle_left_type = b.handle_right_type = "AUTO"
    cu.materials.append(material)
    o = bpy.data.objects.new(name, cu); bpy.context.scene.collection.objects.link(o)
    return o


def build():
    new = {k: f() for k, f in up.CHANGED.items()} if KEY else {}
    old = {k: getattr(lock, k) for k in new}
    for k, v in new.items():                 # the lock's scene picks its parts by these names
        lock.PRINTED[k] = lambda v=v: v
        setattr(lock, k, lock.PRINTED[k])
    pivot = up.pivot(); rod, lock.rod = lock.rod, lambda: pivot      # room side only: nothing goes through the frame
    S.build()
    lock.rod = rod
    for k, v in old.items():
        setattr(lock, k, v)
    M = bpy.data.materials
    lever, supply = S.mat("key lever", (.60, .22, .70), .38), S.mat("supply", (.16, .17, .20), .45)
    tray, brass = S.mat("tray", (.86, .88, .90), .45), S.mat("brass", (.85, .65, .30), .25, 1.0)
    white, card = S.mat("white plastic", (.93, .93, .93), .4), S.mat("card", (.10, .55, .85), .35)
    black = S.mat("cable", (.10, .10, .11), .5)
    if KEY:
        build_key(M, lever, brass)
    build_wall(M, tray, supply, white, black)
    build_outside(M, card)


def build_key(M, lever, brass):
    S.add_part("lift_bar", up.lift_bar(), M["hook"], R["hook"])
    S.add_part("bar_screws", up.bar_screw(), M["steel"], R["hook"])

    d = R["door_body"]
    S.add_part("key_plate", up.key_plate(), M["front plate"], d)
    S.add_part("cylinder", up.cylinder(), M["steel"], d)
    ax = R["lever"] = S.empty("key_axis", (S.SX * C[0] * MM, 0, C[1] * MM), d)
    shift = lambda s: s.translate((-C[0], -C[1], 0))
    for k in ("key_hub", "key_lever", "key_cap"):
        S.add_part(k, shift(up.NEW[k]()), lever, ax)
    S.add_part("cap_screw", up.cyl(0, 0, 58.5, 60.5, 5.5), M["steel"], ax)
    S.add_part("plug", up.cyl(0, 0, -44, -42.5, 14), brass, ax)
    k = R["key"] = S.empty("key_slide", parent=ax)
    # the arm rests at `home`; the key is upright there
    key = up.box(-1.2, 1.2, -4, 4, -75, -30).union(up.cyl(0, 0, -78, -75, 0.1))
    bow = up.cq.Workplane("YZ", origin=(-1.4, 0, 0)).center(0, -88).circle(13).extrude(2.8)
    bow = bow.cut(up.cq.Workplane("YZ", origin=(-3, 0, 0)).center(0, -92).circle(4).extrude(6))
    S.add_part("key", key.union(bow).rotate((0, 0, 0), (0, 0, 1), -u.home), brass, k)


def build_wall(M, tray, supply, white, black):
    """Adapter, electronics box and, in iteration 2, the battery in its tray."""
    LIGHTS["bat"] = glow("led battery", (.15, .9, .35))
    if not KEY:
        g = S.empty("wall_parts", (S.SX * TRAY[0] * MM, -WALL_Z * MM, (TRAY[1] + H) * MM))
        S.add_part("battery_tray", up.battery_tray(), tray, g)
        S.add_part("battery_strap", up.battery_strap(), M["housing"], g)
        S.add_part("battery", up.battery(), S.mat("battery", (.10, .42, .80), .4), g)
        S.add_part("boards", up.boards(), S.mat("boards", (.06, .36, .20), .5), g)
        z, y = 7 + u.bay_h + 3, up._tray_w() / 2 + u.wall + 4
        for q in (-1, 1):
            S.add_part("strap_screw", up.cyl(0, q * y, z, z + 2, 5.5), M["steel"], g)
        S.add_part("bat_led", up.cyl(-25, up._tray_w() / 2 - 11, 12, 13.5, 4), LIGHTS["bat"], g)
    e = S.empty("electronics", (S.SX * TRAY[0] * MM, -WALL_Z * MM, (TRAY[1] + 105 + H) * MM))
    S.add_part("electronics_box", up.box(-55, 55, -36, 36, 0, 30).edges("|Z").fillet(5).edges(">Z").chamfer(1.5), M["housing"], e)
    LIGHTS["on"] = glow("led on", (1, .12, .08)); LIGHTS["open"] = glow("led open", (.15, .95, .3))
    S.add_part("led_on", up.cyl(-30, 0, 29.5, 32, 6), LIGHTS["on"], e)
    S.add_part("led_open", up.cyl(-10, 0, 29.5, 32, 6), LIGHTS["open"], e)
    a = S.empty("adapter", (S.SX * -300 * MM, -WALL_Z * MM, (-105 + H) * MM))
    S.add_part("socket", up.box(-42, 42, -42, 42, 0, 9).edges("|Z").fillet(6), white, a)
    S.add_part("adapter", up.box(-20, 20, -24, 24, 9, 42).edges("|Z").fillet(5), supply, a)
    LIGHTS["mains"] = glow("led mains", (.2, .6, 1))
    S.add_part("led_mains", up.cyl(0, 10, 42, 43, 5), LIGHTS["mains"], a)
    if KEY:
        cable("cable_in", [(-300, -80, 20), (-300, 20, 14), (-280, 100, 8), (-244, 125, 6)], 2.2, black)
    else:
        cable("cable_in", [(-300, -80, 20), (-300, -10, 18), (-275, 32, 12), (-222, 34, 10)], 2.2, black)
        cable("cable_out", [(-158, 34, 10), (-122, 45, 8), (-108, 90, 6), (-134, 125, 6)], 2.2, black)
    cable("cable_servo", [(-134, 140, 6), (-90, 130, 8), (-50, 60, 20), (-24, 6, 45)], 1.6, black)


def build_outside(M, card):
    d = R["door_body"]
    o = S.empty("reader", (S.SX * READER[0] * MM, 110 * MM, (READER[1] + H) * MM))
    S.add_part("reader", up.box(-32, 32, -45, 45, -14, 0).edges("|Z").fillet(8).edges("<Z").chamfer(2), M["housing"], o)
    LIGHTS["reader"] = glow("reader ring", (.2, .7, 1))
    S.add_part("reader_ring", up.cyl(0, 0, -15, -13.5, 34).cut(up.cyl(0, 0, -20, 0, 28)), LIGHTS["reader"], o)
    cd = R["card"] = S.empty("card", parent=o)
    S.add_part("card", up.box(-43, 43, -27, 27, -1, 0).edges("|Z").fillet(3), card, cd)
    # a plain pull handle outside
    for y in (-150, -60):
        S.add_part("pull_post", up.cyl(p.door_edge + 60, y, -75, -40, 12), M["steel"], d)
    S.add_box("pull", p.door_edge + 53, p.door_edge + 67, -165, -45, -87, -73, M["steel"], d, 5)
    for l in bpy.data.lights:
        LIGHTS["lamp_" + l.name] = (l, l.energy)
    hall = bpy.data.lights["hall"]
    # the corridor camera needs its own light near the reader
    n = bpy.data.lights.new("hall2", "AREA"); n.size, n.energy = 0.7, 16
    q = bpy.data.objects.new("hall2", n); bpy.context.scene.collection.objects.link(q)
    q.location = (0.55, 1.1, 1.9)
    q.rotation_euler = (Vector((-.05, .05, 1.05)) - q.location).to_track_quat("-Z", "Y").to_euler()
    LIGHTS["lamp_hall2"] = (n, n.energy)


def pose(hook=0.0, fork=None, key=None, key_in=0.0, door=0.0, card=None, mains=1.0, battery=1.0, opened=0.0, lit=None, **peg):
    """key: lever angle; key_in: 0 away, 1 in the lock; card: distance from the reader in mm, None = hidden."""
    S.pose(hook=hook, fork=fork, door=door, **peg)
    if KEY:
        key = u.home if key is None else key
        R["lever"].rotation_euler = (0, -S.SX * math.radians(key), 0)
        for o in R["key"].children:
            o.hide_render = key_in <= 0
        R["key"].location = (0, (1 - key_in) * 90 * MM, 0)
    for o in R["card"].children:
        o.hide_render = card is None
    if card is not None:
        R["card"].location = (-S.SX * .5 * card * MM, (16 + card) * MM, -.35 * card * MM)
        R["card"].rotation_euler = (0, math.radians(8), 0)
    battery = 0 if KEY else battery
    power = max(mains, battery)
    lv = {"mains": mains, "bat": battery, "on": power, "open": opened * power, "reader": power if lit is None else lit}
    for k, v in lv.items():
        LIGHTS[k].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 5 * v
    room = 0.30 + 0.70 * mains
    for k, v in LIGHTS.items():
        if k.startswith("lamp_"):
            v[0].energy = v[1] * room
    bpy.data.worlds["world"].node_tree.nodes["Background"].inputs[1].default_value = 0.35 * (0.55 + 0.45 * mains)


sm = S.smooth
WIDE = ((0.28, -0.98, 1.30), (0.055, 0, 1.065), 40)
NEAR = ((0.07, -0.50, 1.24), (-0.058, -0.015, 1.082), 40)
OUT = ((-0.10, 0.66, 1.20), (-0.062, 0.06, 1.078), 36)
OUTFAR = ((-0.75, 1.15, 1.40), (-0.32, -0.10, 1.05), 30)
TRAYCAM = ((-0.02, -0.62, 1.36), (0.185, 0, 1.095), 36)
KEYHOLE = ((-0.32, 0.42, 1.26), (-0.10, 0.06, 1.11), 42)


def track(name, t0, dur, t):
    m = {**S.MO, **MO}[name]
    i = min(max((t - t0) / dur, 0), 1) * (len(m) - 1)
    a, b, f = m[int(i)], m[min(int(i) + 1, len(m) - 1)], i - int(i)
    return a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f


def s_cut(t):
    return dict(mains=1 - sm(.7, .95, t)), WIDE if KEY else TRAYCAM


def s_key(t):
    return dict(mains=0, key_in=max(.001, sm(.2, 1.3, t)), key=u.home + (MO["key"][-1][0] - u.home) * sm(1.6, 3.2, t)), KEYHOLE


REST = S.MO["fork_locked"]


def slipped(h):
    """Servo stopped at locked; the hook takes the fork along and the magnets slide apart."""
    return dict(hook=h, fork=max(REST, h - p.fork_play), disc=REST)


def s_open(t):
    return dict(slipped(p.travel), mains=0, key_in=1, key=MO["key"][-1][0], door=42 * sm(.4, 2.4, t)), OUTFAR


def s_servo(mains):
    def f(t):
        f, h = track("unlock", .5, 2.6, t)
        return dict(mains=mains, fork=f, hook=h, opened=float(t > .5)), NEAR
    return f


def s_relock(mains):
    def f(t):
        f, h = track("lock", .4, 2.4, t)
        return dict(mains=mains, fork=f, hook=h, opened=float(t < .4)), NEAR
    return f


def s_dead(t):
    return dict(mains=0, card=130 * (1 - sm(.2, 1.0, t)) + 200 * sm(1.7, 2.4, t) if t < 2.4 else None), OUT


def s_lever(t):
    k, h = track("key", .5, 3.0, t)
    return dict(slipped(h), mains=0, key_in=1, key=k), NEAR


def s_hand(t):
    return dict(slipped(p.travel * sm(.7, 2.0, t)), mains=0), NEAR


def s_card(t):
    return dict(mains=0, card=130 * (1 - sm(.3, 1.3, t)), lit=1), OUT


def s_peg(t):
    return dict(mains=0, battery=0, hook=p.travel * sm(2.4, 3.6, t), peg_out=42 * sm(.5, 1.5, t), peg_away=260 * sm(1.5, 2.3, t)), NEAR


if KEY:
    SHOTS = [("Normal day: magnets join the servo to the green fork, and it lifts the hook.", s_servo(1), 3.8),
             ("It locks again. Another magnet holds the hook at each end.", s_relock(1), 3.4),
             ("Power cut.", s_cut, 2.0),
             ("The card does nothing.", s_dead, 2.6),
             ("Emergency: a key, from outside.", s_key, 3.6),
             ("The lever lifts the hook. The magnets slip, so the servo stays still.", s_lever, 4.4),
             ("The door opens.", s_open, 3.0),
             ("Getting out: lift the hook by hand. No key, no power.", s_hand, 3.0)]
else:
    SHOTS = [("The adapter runs the lock and charges the battery at the same time.", lambda t: (dict(), TRAYCAM), 3.0),
             ("Power cut: the battery takes over by itself.", s_cut, 2.8),
             ("The card still works.", s_card, 2.3),
             ("The lock itself stays the same.", s_servo(0), 3.6),
             ("It locks again the same way.", s_relock(0), 3.2),
             ("Battery empty? From inside: pull the red peg, lift the hook.", s_peg, 4.4)]


def timeline():
    out = []
    for i, (cap, f, dur) in enumerate(SHOTS):
        for k in range(round(dur * FPS)):
            ps, cam = f(k / FPS)
            out.append((i, cap, ps, cam))
    return out


def unique(tl):
    seen = {}
    return [seen.setdefault(json.dumps([{k: None if v is None else round(v, 2) for k, v in a[2].items()}, a[3]], sort_keys=True), i) for i, a in enumerate(tl)]


GROUP = {"hook": "hook", "fork": "fork", "disc": "disc", "key": "lever", "key_in": "key", "card": "card", "peg_out": "peg", "peg_away": "peg"}


def moving_box(shot):
    """Part of the picture that changes in a shot (x0, x1, y0, y1 from 0 to 1), or None for all of it."""
    from bpy_extras.object_utils import world_to_camera_view as proj
    first = shot[0][2]
    keys = {k for f in shot for k in {**first, **f[2]} if f[2].get(k) != first.get(k)}
    keys -= {"opened"}                       # that LED is outside the close-up
    if keys - set(GROUP):
        return None
    pts = []
    for f in shot[::4] + shot[-1:]:
        pose(**f[2]); S.look(*f[3]); bpy.context.view_layer.update()
        for k in keys:
            if f[2].get(k, 0) is None:
                continue
            for o in R[GROUP[k]].children_recursive:
                if o.type == "MESH":
                    pts += [proj(bpy.context.scene, R["cam"], o.matrix_world @ v.co) for v in list(o.data.vertices)[::9]]
    if not pts:
        return None
    xs, ys, m = [q.x for q in pts], [q.y for q in pts], .04      # the margin holds the shadows
    return max(min(xs) - m, 0), min(max(xs) + m, 1), max(min(ys) - m - .04, 0), min(max(ys) + m, 1)


def film(src, path):
    import subprocess
    from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont
    cur = base = None
    tl = timeline(); un = unique(tl)
    font, small = ImageFont.truetype("DejaVuSans-Bold.ttf", 34), ImageFont.truetype("DejaVuSans-Bold.ttf", 27)
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1920x1080", "-r", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-preset", "slow", "-crf", "21", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                           "-map_metadata", "-1", "-fflags", "+bitexact", "-flags:v", "+bitexact", str(path)], stdin=subprocess.PIPE)
    for i, (shot, cap, ps, _c) in enumerate(tl):
        im = Image.open(Path(src) / f"u{un[i]:04d}.png").convert("RGBA")
        if shot != cur:
            cur, base = shot, im
        else:                               # soft edge where the moving part meets the still picture
            al, (W, Hh) = im.getchannel("A"), im.size
            bb = al.getbbox()
            if bb and bb != (0, 0, W, Hh):
                m = Image.new("L", im.size, 0)
                m.paste(255, tuple(v if v in (0, lim) else v + k * 9 for v, lim, k in zip(bb, (W, Hh) * 2, (1, 1, -1, -1))))
                im.putalpha(ImageChops.multiply(al, m.filter(ImageFilter.GaussianBlur(4))))
            im = Image.alpha_composite(base, im)
        im = im.convert("RGB").resize((1920, 1080), Image.LANCZOS)
        g = 1 + .28 * (1 - ps.get("mains", 1))                    # the power cut stays readable on a phone
        im = im.point([round(255 * (v / 255) ** (1 / g)) for v in range(256)] * 3)
        d = ImageDraw.Draw(im, "RGBA")
        wd = d.textlength(cap, font=font)
        d.rounded_rectangle((960 - wd / 2 - 28, 968, 960 + wd / 2 + 28, 1034), 14, fill=(18, 22, 30, 215))
        d.text((960, 1001), cap, font=font, fill="white", anchor="mm")
        x = 48
        for name, on, words in [("Mains", ps.get("mains", 1) > .5, ("ON", "OFF")), ("Battery", ps.get("battery", 1) > .5, ("OK", "EMPTY"))][:1 if KEY else 2]:
            tx = f"{name}: {words[0] if on else words[1]}"
            w = d.textlength(tx, font=small)
            d.rounded_rectangle((x, 40, x + w + 66, 92), 12, fill=(18, 22, 30, 215))
            d.ellipse((x + 18, 56, x + 38, 76), fill=(70, 210, 110) if on else (240, 80, 70))
            d.text((x + 50, 66), tx, font=small, fill="white", anchor="lm")
            x += w + 84
        ff.stdin.write(im.tobytes())
    ff.stdin.close()
    assert ff.wait() == 0


if KEY:
    STILLS = {"key_lifting_hook": (dict(mains=.8, key_in=1, key=MO["key"][47][0], **slipped(MO["key"][47][1])), NEAR),
              "outside_key": (dict(mains=.8, key_in=.45), KEYHOLE)}
else:
    STILLS = {"battery_and_lock": (dict(), WIDE), "battery_tray": (dict(), TRAYCAM)}


def main():
    cmd = sys.argv[2]
    tl = timeline(); un = unique(tl)
    if cmd == "info":
        print(len(tl), len(tl) / FPS, len(set(un))); return
    if cmd == "film":
        film(sys.argv[3], sys.argv[4]); return
    build()
    out = Path(sys.argv[3]); out.mkdir(parents=True, exist_ok=True)
    sc = bpy.context.scene
    if cmd == "stills":
        sc.cycles.samples = 32
        for k, (ps, cam) in STILLS.items():
            if len(sys.argv) > 4 and k not in sys.argv[4:]:
                continue
            pose(**ps); S.look(*cam); S.render(out / f"{k}.png")
        return
    part, parts = int(sys.argv[4]), int(sys.argv[5])
    sc.cycles.samples, sc.cycles.use_adaptive_sampling = 8, False
    sc.render.image_settings.color_mode = "RGBA"
    firsts, boxes = {}, {}
    for i, a in enumerate(tl):
        firsts.setdefault(a[0], i)
    full = {un[i] for i in firsts.values()}
    sc.render.resolution_percentage = 67
    sc.render.threads_mode, sc.render.threads = "FIXED", 1
    for i in sorted(set(un))[part::parts]:
        f = out / f"u{i:04d}.png"
        if not f.exists():
            n = tl[i][0]
            if n not in boxes:
                boxes[n] = moving_box([a for a in tl if a[0] == n])
            rd = sc.render
            rd.use_border = i not in full and boxes[n] is not None
            if rd.use_border:
                rd.border_min_x, rd.border_max_x, rd.border_min_y, rd.border_max_y = boxes[n]
            pose(**tl[i][2]); S.look(*tl[i][3]); S.render(f)


if __name__ == "__main__":
    main()
