"""Blender scene of the lock on a door, built from the CAD parts in ../cad.

    python scene.py stills OUT_DIR          still pictures
    python scene.py frames OUT_DIR A B      frames A..B-1 of the film
    python scene.py film FRAMES_DIR OUT.mp4 [SHOTS]   join the frames, add captions
    python scene.py info                    frame count and unique frames
    python scene.py blend FILE              save a .blend to continue from

Needs the bpy, cadquery, numpy and pillow packages, and ffmpeg. Angles come from ../checks/motion.json.
build() and pose() can be reused for other films: pose() sets every moving part.
"""
import json, math, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "cad"))
import numpy as np
import bpy
from mathutils import Matrix, Vector
import addon_utils
import lock
from lock import p

FPS = 24
MO = json.loads((HERE.parent / "checks" / "motion.json").read_text())
SX = -1                     # frame on the right, seen from inside the room
H = 1050.0                  # lock height above the floor, mm
MIS = dict(dx=7, dy=-8, dz=8, roll=1.0)     # same values as in checks.py
DOOR_W, DOOR_H, DOOR_T = 800.0, 2030.0, 40.0
MM = 0.001


def mat(name, rgb, rough=0.5, metal=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*[c ** 2.2 for c in rgb], 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    return m


def w(x, y, z):
    """CAD position (mm) to world position (m)."""
    return Vector((SX * x * MM, -z * MM, (y + H) * MM))


def add_mesh(name, verts, faces, material, parent=None, flip=False, smooth=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], [f[::-1] for f in faces] if flip else faces)
    me.materials.append(material)
    if smooth:
        me.shade_smooth()
        me.set_sharp_from_angle(angle=math.radians(28))
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    o.parent = parent
    return o


def add_part(name, shape, material, parent):
    v, t = shape.val().tessellate(0.04, 0.12)
    v = np.round([q.toTuple() for q in v], 4)
    v, idx = np.unique(v, axis=0, return_inverse=True)
    t = idx.ravel()[np.array(t)]
    t = [tuple(map(int, f)) for f in t if len(set(f)) == 3]
    # room is -Y in Blender: one swap keeps the handedness, SX mirrors it
    vs = [(SX * a * MM, -c * MM, b * MM) for a, b, c in v]
    return add_mesh(name, vs, t, material, parent, flip=SX < 0)


def add_box(name, x0, x1, y0, y1, z0, z1, material, parent=None, bevel=0.0):
    """Box in CAD axes, mm, relative to its parent (or to the lock pivot)."""
    c = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    vs = [(SX * x * MM, -z * MM, y * MM) for x, y, z in c]
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    o = add_mesh(name, vs, f, material, parent, smooth=False)
    bpy.context.view_layer.update()
    if bevel:
        b = o.modifiers.new("bevel", "BEVEL"); b.width = bevel * MM; b.segments = 2
    return o


def empty(name, loc=(0, 0, 0), parent=None):
    o = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(o)
    o.location = loc
    o.parent = parent
    return o


R = {}


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    c = sc.cycles
    c.samples, c.use_denoising, c.use_adaptive_sampling, c.adaptive_threshold = 24, True, True, 0.05
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces = 4, 2, 2
    c.caustics_reflective = c.caustics_refractive = False
    sc.render.use_persistent_data = True
    sc.render.resolution_x, sc.render.resolution_y, sc.render.fps = 1920, 1080, FPS
    sc.render.use_stamp = False
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"

    M = {"house": mat("housing", (.30, .35, .42), .45), "plate": mat("front plate", (.86, .88, .90), .4),
         "hook": mat("hook", (.96, .45, .10), .38), "fork": mat("fork", (.08, .62, .58), .4),
         "peg": mat("release", (.85, .08, .12), .35), "ring": mat("ring", (.98, .76, .18), .4),
         "servo": mat("servo", (.12, .30, .75), .3), "horn": mat("horn", (.95, .95, .95), .4),
         "steel": mat("steel", (.75, .75, .77), .25, 1.0), "wall": mat("wall", (.80, .78, .74), .9),
         "frame": mat("frame", (.93, .92, .90), .5), "door": mat("door", (.52, .36, .24), .5),
         "panel": mat("door panel", (.46, .31, .20), .5), "floor": mat("floor", (.50, .42, .35), .6),
         "hall": mat("hall", (.72, .80, .88), .9)}

    root = R["root"] = empty("lock_on_frame", (0, 0, H * MM))
    for k, m in (("base", "house"), ("front_plate", "plate"), ("servo_bracket", "house")):
        add_part(k, lock.PRINTED[k](), M[m], root)
    add_part("servo", lock.servo(), M["servo"], root)
    R["hook"] = empty("hook_pivot", parent=root)
    add_part("hook", lock.hook(), M["hook"], R["hook"])
    add_part("rod", lock.rod(), M["steel"], R["hook"])
    R["peg"] = empty("peg_slide", parent=R["hook"])
    add_part("release_peg", lock.peg(), M["peg"], R["peg"])
    R["fork"] = empty("fork_axis", parent=root)
    add_part("fork", lock.fork(), M["fork"], R["fork"])
    R["disc"] = empty("motor_axis", parent=root)
    add_part("motor_disc", lock.motor_disc(), M["horn"], R["disc"])
    add_part("horn", lock.horn(), M["horn"], R["disc"])
    for i, (x, y) in enumerate(lock.DOOR_SCREWS):
        add_part(f"screw{i}", lock.cyl(x, y, lock.plate_z - 2.5, lock.plate_z + 0.3, 8), M["steel"], root)
    for i, (x, y) in enumerate(lock.LEGS):
        zt = p.case_top_z + p.sv_tab
        add_part(f"leg_screw{i}", lock.cyl(x, y, zt, zt + 2, 5.5), M["steel"], root)

    # magnets: two in the hook, two in the base stops
    mg = mat("magnet", (.10, .32, .95), .25, 0.6)
    y0, t0 = lock.HOOK_RECESS, p.mag_t
    for nm, ang, ya, par in (("hook_low", 0, p.arm_lo + y0, R["hook"]), ("hook_high", 0, p.arm_hi - y0 - t0, R["hook"]),
                             ("stop_low", 0, p.arm_lo - p.mag_gap_locked + y0 - t0, root), ("stop_high", p.travel, p.arm_hi + p.mag_gap_raised - y0, root)):
        c = lock.cq.Workplane("XZ", origin=(p.mag_r, ya, lock.z_mid)).circle(p.mag_d / 2).extrude(-t0).rotate((0, 0, 0), (0, 0, 1), ang)
        R["mag_" + nm] = add_part("magnet_" + nm, c, mg, par)

    # door: hinge empty -> misalignment empty -> door parts
    hx = p.door_edge + DOOR_W
    R["hinge"] = empty("door_hinge", w(hx, 0, 0))
    R["door"] = empty("door_offset", parent=R["hinge"])
    d = R["door_body"] = empty("door_body", (-SX * hx * MM, 0, 0), R["door"])
    lo, hi = 8 - H, DOOR_H - H
    add_box("door_leaf", p.door_edge, hx, lo, hi, -DOOR_T, 0, M["door"], d, 2)
    for a, b in ((lo + 190, -190), (190, hi - 150)):
        add_box("door_panel", p.door_edge + 150, hx - 130, a, b, -1, 5, M["panel"], d, 4)
    add_part("ring", lock.ring(), M["ring"], d)
    x0, x1 = lock.ring_span()
    hy = -95
    add_part("handle_rose", lock.cyl(p.door_edge + 60, hy, 0, 8, 52), M["steel"], d)
    add_part("handle_neck", lock.cyl(p.door_edge + 60, hy, 0, 48, 18), M["steel"], d)
    add_box("handle_lever", p.door_edge + 50, p.door_edge + 175, hy - 9, hy + 9, 40, 54, M["steel"], d, 5)

    # frame, wall, floor, corridor (fixed)
    s = empty("room", (0, 0, H * MM))
    fe, top = p.door_edge - p.frame_gap, DOOR_H + 4 - H
    add_box("frame_lock_side", fe - 105, fe, -H, top + 105, -110, 0, M["frame"], s, 2)
    add_box("frame_top", fe, hx + 3, top, top + 105, -110, 0, M["frame"], s, 2)
    add_box("frame_hinge_side", hx + 3, hx + 108, -H, top + 105, -110, 0, M["frame"], s, 2)
    add_box("stop", fe, fe + 14, -H, top, -110, -DOOR_T - 12, M["frame"], s)
    add_box("wall_r", fe - 3000, fe - 105, -H, 1700, -110, -12, M["wall"], s)
    add_box("wall_l", hx + 108, hx + 3000, -H, 1700, -110, -12, M["wall"], s)
    add_box("wall_t", fe - 105, hx + 108, top + 105, 1700, -110, -12, M["wall"], s)
    add_box("floor", fe - 3000, hx + 3000, -H - 20, -H, -2500, 4000, M["floor"], s)
    add_box("hall_wall", fe - 3000, hx + 3000, -H, 1700, -1520, -1500, M["hall"], s)

    def area(name, loc, target, size, power, rgb=(1, 1, 1)):
        l = bpy.data.lights.new(name, "AREA"); l.size, l.energy, l.color = size, power, rgb
        o = bpy.data.objects.new(name, l); sc.collection.objects.link(o)
        o.location = loc
        o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    area("key", (0.9, -1.5, 2.3), (0, 0, 1.05), 0.7, 45, (1, .95, .88))
    area("fill", (-1.6, -1.8, 1.6), (0, 0, 1.05), 1.4, 22, (.88, .94, 1))
    area("hall", (-0.4, 0.9, 2.2), (-0.4, 0.3, 0.6), 0.8, 30, (.9, .95, 1))
    wd = bpy.data.worlds.new("world"); sc.world = wd; wd.use_nodes = True
    wd.node_tree.nodes["Background"].inputs[0].default_value = (.75, .8, .9, 1)
    wd.node_tree.nodes["Background"].inputs[1].default_value = 0.35
    cam = bpy.data.cameras.new("cam"); cam.sensor_width = 36; cam.clip_start = 0.01
    R["cam"] = bpy.data.objects.new("cam", cam); sc.collection.objects.link(R["cam"]); sc.camera = R["cam"]


def pose(hook=0.0, fork=None, peg_out=0.0, peg_away=0.0, door=0.0, dx=0.0, dy=0.0, dz=0.0, roll=0.0, cut=0, disc=None):
    """Angles in degrees and offsets in mm, in the CAD axes used by the checks."""
    fork = MO["fork_locked"] if fork is None else fork
    # a turn from CAD x towards CAD y, seen in the Blender axes
    for o in bpy.data.objects:
        if o.name in ("front_plate", "servo_bracket", "servo", "rod", "release_peg", "fork", "motor_disc", "horn") or "screw" in o.name:
            o.hide_render = bool(cut)
    for n in ("base", "hook"):
        o = bpy.data.objects[n]
        if cut and "cut" not in o.modifiers:
            k = bpy.data.objects.get("cutter") or add_box("cutter", -200, 200, -200, 200, lock.z_mid, 120, bpy.data.materials["hook"], R["root"])
            k.hide_render = True
            if not k.get("ok"):              # the mirrored box has its faces inside out
                k.data.flip_normals(); k["ok"] = 1
            m = o.modifiers.new("cut", "BOOLEAN"); m.object, m.operation, m.solver = k, "DIFFERENCE", "EXACT"
        if "cut" in o.modifiers:
            o.modifiers["cut"].show_render = o.modifiers["cut"].show_viewport = bool(cut)
    R["hook"].rotation_euler = (0, -SX * math.radians(hook), 0)
    R["fork"].rotation_euler = (0, -SX * math.radians(fork), 0)
    R["disc"].rotation_euler = (0, -SX * math.radians(fork if disc is None else disc), 0)
    R["peg"].location = (-SX * 0.5 * peg_away * MM, -(peg_out + 0.4 * peg_away) * MM, -peg_away * MM)
    R["hinge"].rotation_euler = (0, 0, SX * math.radians(door))
    # tilt is about the ring centre, as in the checks
    c = Vector((SX * (p.br_x + p.br_l - p.door_edge - DOOR_W) * MM, 0, -18 * MM))
    r = Matrix.Rotation(-SX * math.radians(roll), 4, "Y")
    R["door"].matrix_basis = Matrix.Translation(Vector((SX * dx * MM, -dz * MM, dy * MM))) @ Matrix.Translation(c) @ r @ Matrix.Translation(-c)


def look(pos, target, lens):
    o = R["cam"]
    o.location = pos
    o.rotation_euler = (Vector(target) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
    o.data.lens = lens


# ---- the film ----------------------------------------------------------------
def smooth(a, b, t):
    u = min(max((t - a) / (b - a), 0), 1)
    return u * u * (3 - 2 * u)


def stroke(kind, t0, dur, t):
    """Fork and hook angles from the checked motion, played over dur seconds from t0."""
    m = MO[kind]
    i = min(max((t - t0) / dur, 0), 1) * (len(m) - 1)
    a, b, f = m[int(i)], m[min(int(i) + 1, len(m) - 1)], i - int(i)
    return dict(fork=a[0] + (b[0] - a[0]) * f, hook=a[1] + (b[1] - a[1]) * f)


FAR = ((0.50, -1.25, 1.42), (-0.17, 0, 1.04), 44)
NEAR = ((0.10, -0.42, 1.20), (-0.030, -0.015, 1.066), 47)
SIDE = ((-0.16, -0.40, 1.245), (-0.058, -0.015, 1.066), 40)
CUT = ((-0.02, -0.42, 1.12), (-0.022, 0, 1.078), 46)
UP = dict(fork=MO["fork_unlocked"], hook=MO["travel"])
STOP = p.hook_z0 - p.ring_back           # door movement until the hook stops it
STOP_DEG = math.degrees(STOP / (DOOR_W - 40))


def shot_pull(t):
    tug = sum(smooth(a, a + .18, t) - smooth(a + .45, a + .8, t) for a in (1.7, 2.7))
    return dict(door=STOP_DEG * 0.97 * tug), FAR


def shot_unlock(t):
    return stroke("unlock", 1.2, 1.7, t), NEAR


def shot_open(t):
    return dict(UP, door=38 * (smooth(.4, 2.2, t) - smooth(2.6, 4.2, t))), FAR


def shot_lock(t):
    return stroke("lock", .8, 1.7, t), NEAR


def shot_shift(t):
    """The door is moved out of line while the hook is up."""
    return dict(UP, **{k: v * smooth(.8, 2.2, t) for k, v in MIS.items()}), SIDE


def shot_mis(t):
    return dict(stroke("lock", .6, 1.9, t), **MIS), SIDE


def shot_release(t):
    return dict(hook=MO["travel"] * smooth(2.7, 4.1, t), peg_out=42 * smooth(.8, 1.8, t), peg_away=260 * smooth(1.8, 2.7, t)), NEAR


MIS_CAPTION = "Door out of line: 8 mm low, 8 mm towards the room, 7 mm sideways, tilted 1°. It still locks."
def shot_magnets(t):
    """Front removed and the solid parts cut level with the magnets."""
    a = stroke("unlock", .8, 2.0, t) if t < 3.6 else stroke("lock", 3.9, 2.0, t)
    return dict(a, cut=1), CUT


SHOTS = [("Locked. The hook holds the door shut.", shot_pull, 4.2),
         ("Unlock: the fork pushes the hook up, a magnet pulls it home.", shot_unlock, 4.4),
         ("The door is free to open.", shot_open, 4.8),
         ("Lock: the hook drops through the wide ring.", shot_lock, 4.0),
         (MIS_CAPTION, shot_shift, 2.9),
         (MIS_CAPTION, shot_mis, 4.6),
         ("No power? From inside: pull the red peg out, lift the hook.", shot_release, 5.2),
         ("Cut open: the blue magnets pull the hook home at each end and hold it.", shot_magnets, 6.6)]
ORDER = [0, 1, 7, 2, 3, 4, 5, 6]         # order in the film


def timeline():
    out = []
    for i, (cap, f, dur) in enumerate(SHOTS):
        for k in range(round(dur * FPS)):
            out.append((i, cap, *f(k / FPS)))
    return out


def unique(tl):
    """First frame that shows the same picture, so still moments are rendered once."""
    seen = {}
    return [seen.setdefault(json.dumps([{k: round(v, 3) for k, v in a[2].items()}, a[3]]), i) for i, a in enumerate(tl)]


def moving_box(frames):
    """Part of the picture that changes in a shot, as x0, x1, y0, y1 from 0 to 1."""
    from bpy_extras.object_utils import world_to_camera_view as proj
    pts, first = [], frames[0][2]
    keys = {k for f in frames for k in {**first, **f[2]} if f[2].get(k) != first.get(k)}
    grp = {"cut": "hook", "hook": "hook", "peg_out": "peg", "peg_away": "peg", "fork": "fork"}
    if keys - set(grp):
        return 0, 1, 0, 1
    for f in frames[::3] + frames[-1:]:
        pose(**f[2]); look(*f[3]); bpy.context.view_layer.update()
        for k in keys:
            for o in R[grp[k]].children_recursive:
                if o.type == "MESH":
                    pts += [proj(bpy.context.scene, R["cam"], o.matrix_world @ v.co) for v in list(o.data.vertices)[::7]]
    xs, ys = [q.x for q in pts], [q.y for q in pts]
    m = 0.035
    return max(min(xs) - m, 0), min(max(xs) + m, 1), max(min(ys) - m - .02, 0), min(max(ys) + m, 1)


def film(src, path, shots=()):
    """Joins the rendered pieces, adds captions and writes the video. shots picks some by number."""
    import subprocess
    from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont
    tl = timeline(); un = unique(tl)
    font = ImageFont.truetype("DejaVuSans-Bold.ttf", 34)
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1920x1080", "-r", str(FPS),
                           "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "21", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                           "-map_metadata", "-1", "-fflags", "+bitexact", "-flags:v", "+bitexact", str(path)], stdin=subprocess.PIPE)
    base, cur, last = None, None, None
    order = shots or ORDER
    for i in sorted((i for i, a in enumerate(tl) if a[0] in order), key=lambda i: (order.index(tl[i][0]), i)):
        shot, cap, ps, cam = tl[i]
        if shot != cur:
            cur, base = shot, None
        if last != (shot, un[i]):
            im = Image.open(Path(src) / f"u{un[i]:04d}.png").convert("RGBA")
            if base is None:
                base = im
            else:                       # soft edge where the moving part meets the still picture
                al = im.getchannel("A")
                bb = al.getbbox()
                if bb and bb != (0, 0, 1920, 1080):
                    m = Image.new("L", im.size, 0)
                    m.paste(255, tuple(v if v in (0, lim) else v + s * 14 for v, lim, s in zip(bb, (1920, 1080) * 2, (1, 1, -1, -1))))
                    im.putalpha(ImageChops.multiply(al, m.filter(ImageFilter.GaussianBlur(6))))
            im = Image.alpha_composite(base, im).convert("RGB")
            d = ImageDraw.Draw(im, "RGBA")
            wd = d.textlength(cap, font=font)
            d.rounded_rectangle((960 - wd / 2 - 28, 968, 960 + wd / 2 + 28, 1034), 14, fill=(18, 22, 30, 215))
            d.text((960, 1001), cap, font=font, fill="white", anchor="mm")
            raw, last = im.tobytes(), (shot, un[i])
        ff.stdin.write(raw)
    ff.stdin.close()
    assert ff.wait() == 0


def render(path):
    bpy.context.scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


STILLS = {"locked": (dict(), NEAR), "unlocked": (UP, NEAR), "half_way": (stroke("unlock", 0, 1, .42), NEAR),
          "misaligned_locked": (MIS, SIDE), "on_the_door": (dict(), FAR), "door_open": (dict(UP, door=38), FAR),
          "manual_release": (dict(peg_out=42), NEAR)}


def main():
    cmd = sys.argv[1]
    tl = timeline(); un = unique(tl)
    if cmd == "info":
        print(len(tl), len(tl) / FPS, len(set(un))); return
    if cmd == "film":
        film(sys.argv[2], sys.argv[3], [int(a) for a in sys.argv[4:]]); return
    build(); pose(); look(*NEAR)
    if cmd == "blend":
        bpy.ops.wm.save_as_mainfile(filepath=sys.argv[2], compress=True); return
    out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
    if cmd == "stills":
        c = bpy.context.scene.cycles; c.samples = 48
        for k, (ps, cam) in STILLS.items():
            if len(sys.argv) > 3 and k not in sys.argv[3:]: continue
            pose(**ps); look(*cam); render(out / f"{k}.png")
        return
    a, b = int(sys.argv[3]), int(sys.argv[4])
    rd = bpy.context.scene.render
    rd.image_settings.color_mode = "RGBA"
    bpy.context.scene.cycles.samples = 8
    bpy.context.scene.cycles.use_adaptive_sampling = False
    boxes, firsts = {}, {}
    for i, f in enumerate(tl):
        firsts.setdefault(f[0], i)
    for i in sorted(set(un)):
        f = out / f"u{i:04d}.png"
        if not a <= i < b or f.exists():
            continue
        n = tl[i][0]
        if n not in boxes:
            boxes[n] = moving_box([q for q in tl if q[0] == n])
        # the first frame of a shot is complete, later ones only cover what moves
        rd.use_border = i != firsts[n] and i not in {un[k] for k in firsts.values()}
        rd.border_min_x, rd.border_max_x, rd.border_min_y, rd.border_max_y = boxes[n]
        pose(**tl[i][2]); look(*tl[i][3]); render(f)


if __name__ == "__main__":
    main()
