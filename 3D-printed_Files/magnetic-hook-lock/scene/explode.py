"""Fifth film: the lock comes apart in layers and each layer is explained.

    python explode.py stills OUT_DIR
    python explode.py frames OUT_DIR A B        moving part, frames A..B-1
    python explode.py big OUT_DIR               large still, layer map and pointer positions
    python explode.py film FRAMES_DIR OUT.mp4
"""
import json, math, sys
from pathlib import Path
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector as V
import scene as S
S.SX = -1                        # drawn with the frame on the left
from scene import lock, p, smooth, FPS, MM, SX

# layer: (parts, how far it moves along the axis in mm, title, what it does)
LAYERS = [
    ("servo", 565, "Servo motor", "Turns 90 degrees when a card or phone is accepted."),
    ("bracket", 470, "Servo bracket", "Holds the motor still, in line with the hook's axis."),
    ("disc", 400, "Motor disc", "Fixed to the motor. Three magnets sit in its far side."),
    ("fork", 330, "Fork", "Only the magnets turn it. If the hook is moved by key, they slip."),
    ("peg", 270, "Red release peg", "Joins fork and hook. From inside, pull it out to free the hook."),
    ("plate", 196, "Front plate", "Keeps the hook and its holder in place."),
    ("hook", 95, "Steel hook", "An ordinary 75 x 50 mm angle bracket from a hardware store."),
    ("holder", 5, "Hook holder", "Printed. Joins the steel hook to the rod, the magnets and the peg."),
    ("ring", 95, "Ring on the frame", "Extra wide, so the hook still finds it when the door is out of line."),
    ("magnets", 0, "Holding magnets", "Pull the hook the last bit and hold it, locked or unlocked."),
    ("base", -105, "Base", "Screwed to the inside of the door. Carries the hook."),
    ("rod", -200, "Steel rod through the door", "The hook turns with it. It links the hook to the key outside."),
    ("kplate", -275, "Key plate", "Guides the end of the rod on the outside of the door."),
    ("arm", -335, "Key arm", "Clamped on the rod. In normal use it swings freely."),
    ("cam", -390, "Cam", "Turns with the key and pushes the arm round."),
    ("box", -480, "Outside box", "Covers the end of the rod and holds the key lock."),
    ("lock", -585, "Key lock", "An ordinary cam lock. Works with no power and no card."),
]
HOLD = 2.9                       # seconds for each layer
APART, REST = 3.4, 1.3           # seconds to come apart, and to rest before it
AIM = V((-0.02, 0.050, 0.0))
FROM = V((0.72, -0.62, 0.40)).normalized()
E, OBJ = {}, {}


def build():
    S.build()
    for o in list(bpy.data.objects):
        if o is not S.R["cam"]:
            bpy.data.objects.remove(o)
    M = lambda n: bpy.data.materials[n]
    steel = M("steel")
    dark = S.mat("outside box", (.20, .22, .25), .45); purple = S.mat("arm", (.55, .25, .75), .4)
    yellow = S.mat("cam", (.90, .80, .25), .3, .8); brass = S.mat("brass", (.85, .66, .30), .25, 1.0)
    blue, pink = S.mat("magnet", (.10, .32, .95), .25, .6), S.mat("motor magnet", (.95, .20, .65), .25, .5)
    wood = S.mat("door piece", (.72, .56, .38), .6)
    for n, *_ in LAYERS:
        E[n] = S.empty("layer_" + n); OBJ[n] = []

    def add(layer, name, shape, m):
        o = S.add_part(name, shape, m, E[layer]); OBJ[layer].append(o); return o
    add("servo", "servo", lock.servo(), M("servo"))
    add("bracket", "servo_bracket", lock.servo_bracket(), M("housing"))
    add("disc", "motor_disc", lock.motor_disc(), M("horn")); add("disc", "horn", lock.horn(), M("horn"))
    add("fork", "fork", lock.fork(), M("fork")); add("peg", "release_peg", lock.peg(), M("release"))
    add("plate", "front_plate", lock.front_plate(), M("front plate")); add("holder", "holder", lock.hook(), M("hook"))
    add("hook", "steel_hook", lock.bracket(), S.mat("hook steel", (.62, .65, .70), .42, .55))
    add("ring", "ring", lock.ring(), M("ring")); add("base", "base", lock.base(), M("housing"))
    add("rod", "rod", lock.rod(), steel)
    add("rod", "door_piece", lock.box(-50, 57, -50, 60, -p.wall + .2, -.2).cut(lock.cyl(0, 0, -p.wall - 1, 1, 10))
        .cut(lock.box(-60, 9, -7, 70, -p.wall - 1, 1)), wood)          # cut open to show the rod
    add("kplate", "key_plate", lock.key_plate(), dark); add("arm", "key_arm", lock.key_arm(), purple)
    add("cam", "cam", lock.cam().rotate((0, 0, 0), (0, 0, 1), p.cam_rest), yellow)
    add("box", "key_box", lock.key_box(), dark); add("lock", "cam_lock", lock.cam_lock(), steel)
    o = lock.out
    key = lock.box(-3.6, 3.6, -.6, .6, o(-15), o(14)).union(lock.cyl(0, 0, -1.1, 1.1, 21).cut(lock.cyl(0, 6, -2, 2, 4.5)).rotate((0, 0, 0), (1, 0, 0), 90).translate((0, 0, o(-23))))
    K = add("lock", "key", key.rotate((0, 0, 0), (0, 0, 1), p.cam_rest), brass)
    # magnets: (object, layer, where it goes when apart: x, y, z in mm)
    E["loose"] = []
    y0, t0 = lock.HOOK_RECESS, p.mag_t
    a = math.radians(p.travel); n = (-math.sin(a), math.cos(a))
    for nm, ang, ya, z, mv in (("hook_low", 0, p.arm_lo + y0, 5, (0, -16, 0)), ("hook_high", 0, p.arm_hi - y0 - t0, 5, (0, 16, 0)),
                               ("stop_low", 0, p.arm_lo - p.mag_gap_locked + y0 - t0, -105, (0, 20, 14)),
                               ("stop_high", p.travel, p.arm_hi + p.mag_gap_raised - y0, -105, (-20 * n[0], -20 * n[1], 14))):
        c = lock.cq.Workplane("XZ", origin=(p.mag_r, ya, lock.z_mid)).circle(p.mag_d / 2).extrude(-t0).rotate((0, 0, 0), (0, 0, 1), ang)
        E["loose"].append((add("magnets", "magnet_" + nm, c, blue), z, mv))
    for i, a in enumerate(p.link_angles):
        x, y = lock.pol(p.link_r, a); f = p.fork_z0 + p.fork_t - .1
        E["loose"].append((add("fork", f"link_fork{i}", lock.cyl(x, y, f - t0, f, p.mag_d), blue), 0, (0, 0, 12)))
        E["loose"].append((add("disc", f"link_motor{i}", lock.cyl(x, y, lock.disc_z + .1, lock.disc_z + .1 + t0, p.mag_d), pink), 0, (0, 0, -16)))
    E["key"] = K
    sc = bpy.context.scene
    sc.render.film_transparent = True; sc.render.image_settings.color_mode = "RGBA"

    def area(loc, size, power):
        l = bpy.data.lights.new("l", "AREA"); l.size, l.energy = size, power
        q = bpy.data.objects.new("l", l); sc.collection.objects.link(q); q.location = loc
        q.rotation_euler = (AIM - V(loc)).to_track_quat("-Z", "Y").to_euler()
    area((1.3, -1.3, 1.7), .9, 75); area((-1.2, -1.2, .8), 1.4, 26); area((.6, 1.5, 1.2), 1.2, 32)
    sc.world.node_tree.nodes["Background"].inputs[1].default_value = .38


def pose(u):
    """u = 0 together, 1 apart"""
    for n, d, *_ in LAYERS:
        E[n].location = (0, -d * u * MM, 0)
    E["ring"].location = (SX * 30 * u * MM, -5 * u * MM, -12 * u * MM)
    v = smooth(.25, 1, u)
    for o, z, (x, y, dz) in E["loose"]:
        o.location = (SX * x * v * MM, -(z * u + dz * v) * MM, y * v * MM)
    E["key"].location = (0, 45 * v * MM, 0)
    # the camera moves back as the lock grows
    dist = 1.02 + 1.80 * u
    S.look(AIM * u + V((0, .03, .01)) * (1 - u) + FROM * dist, AIM * u + V((0, .03, .01)) * (1 - u), 80)


def spread(t):
    return smooth(REST, REST + APART, t)


def anchors():
    bpy.context.view_layer.update(); sc = bpy.context.scene; r = {}
    for n, *_ in LAYERS:
        o = OBJ[n][1] if n == "magnets" else OBJ[n][0]
        pts = [world_to_camera_view(sc, S.R["cam"], o.matrix_world @ V(c)) for c in o.bound_box]
        xs, ys = [q.x for q in pts], [1 - q.y for q in pts]
        r[n] = [(min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, min(xs), max(xs), min(ys), max(ys)]
    return r


def big(out, w, h):
    sc = bpy.context.scene; r = sc.render
    pose(1); r.resolution_x, r.resolution_y = w, h
    S.render(out / "big.png")
    (out / "anchors.json").write_text(json.dumps(anchors()))
    # flat colour for every layer, so the film can fade the others
    sc.view_settings.view_transform, sc.view_settings.look = "Raw", "None"
    sc.cycles.use_denoising, sc.cycles.samples = False, 4
    for i, (n, *_) in enumerate(LAYERS):
        m = bpy.data.materials.new("id"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
        e, q = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeOutputMaterial")
        e.inputs[0].default_value = ((i + 1) % 3 / 2, (i + 1) // 3 % 3 / 2, (i + 1) // 9 / 2, 1); nt.links.new(e.outputs[0], q.inputs[0])
        for o in OBJ[n]:
            o.data.materials[0] = m
    r.resolution_x, r.resolution_y = w // 3, h // 3
    S.render(out / "ids.png")


def film(src, path):
    import subprocess
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
    ft = lambda n: ImageFont.truetype("DejaVuSans-Bold.ttf", n)
    src = Path(src); W, H = 1920, 1080
    y = np.linspace(0, 1, H)[:, None, None]; top, bot = np.array([[[238, 241, 245]]]), np.array([[[196, 203, 213]]])
    bg = Image.fromarray(np.broadcast_to(top + (bot - top) * y, (H, W, 3)).astype("uint8")).convert("RGBA")
    pic = Image.open(src / "big.png").convert("RGBA"); BW, BH = pic.size
    an = json.loads((src / "anchors.json").read_text())
    ids = np.asarray(Image.open(src / "ids.png").convert("RGBA")).astype(int)
    lay = np.rint(ids[..., 0] / 127.5) + 3 * np.rint(ids[..., 1] / 127.5) + 9 * np.rint(ids[..., 2] / 127.5)
    faded, spot = [], []
    base_a = np.asarray(pic)[..., 3].astype('float32')
    for i in range(len(LAYERS)):
        m = Image.fromarray(((lay == i + 1) & (ids[..., 3] > 40)).astype("uint8") * 255).filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(1.2))
        faded.append(m)
        # the pointer ends on the part itself: the spot well inside it that is nearest to its middle
        on = Image.fromarray(((lay == i + 1) & (ids[..., 3] > 40)).astype("uint8") * 255)
        for size in (13, 7, 3, 1):
            yy, xx = np.nonzero(np.asarray(on.filter(ImageFilter.MinFilter(size))))
            if LAYERS[i][0] == "magnets" and len(xx):            # the top one, in front of the hook
                near = abs(yy / lay.shape[0] - an["magnets"][1]) < .02; yy, xx = yy[near], xx[near]
            if len(xx):
                break
        q = an[LAYERS[i][0]]; h_, w_ = lay.shape
        b = np.argmin((xx / w_ - q[0]) ** 2 + ((yy / h_ - q[1]) * h_ / w_) ** 2); spot.append((xx[b] / w_, yy[b] / h_))
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1920x1080", "-r", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-map_metadata", "-1",
                           "-fflags", "+bitexact", "-flags:v", "+bitexact", str(path)], stdin=subprocess.PIPE)
    send = lambda im: ff.stdin.write(im.convert("RGB").tobytes())
    n = round((REST + APART) * FPS); un = unique()

    def moving(i, title):
        im = Image.alpha_composite(bg, Image.open(src / f"e{un[i]:04d}.png").convert("RGBA").resize((W, H), Image.LANCZOS))
        d = ImageDraw.Draw(im, "RGBA"); w = d.textlength(title, font=ft(40))
        d.rounded_rectangle((60, 60, 120 + w, 132), 14, fill=(18, 22, 30, 225)); d.text((90, 96), title, font=ft(40), fill="white", anchor="lm")
        send(im)
    for i in range(n):
        moving(i, "Magnetic hook lock: what is inside")

    # views: centre and width in parts of the large still
    full = (.5, .5, 1.0)
    def close(k):
        x, y_, x0, x1, y0, y1 = an[LAYERS[k][0]]
        w = min(max((x1 - x0) * 3.4, (y1 - y0) * 2.8, .20), .40)
        cx = min(max(x + .10 * w, w / 2), 1 - w / 2); cy = min(max(y_ + .10 * w, w / 2), 1 - w / 2)
        return cx, cy, w
    def view(v, img):
        cx, cy, w = v; bw, bh = BW * w, BH * w
        return Image.alpha_composite(bg, img.crop((round(cx * BW - bw / 2), round(cy * BH - bh / 2), round(cx * BW + bw / 2), round(cy * BH + bh / 2))).resize((W, H), Image.BICUBIC))
    ease = lambda u: u * u * (3 - 2 * u)
    arr = np.asarray(pic).copy()
    def tint(k):
        """The large still with every layer but k faded."""
        a = arr.copy(); m = np.asarray(faded[k].resize(pic.size)).astype("float32") / 255
        a[..., 3] = (base_a * (1 - .78 * (1 - m))).astype("uint8"); return Image.fromarray(a)
    before = pic
    prev = full
    for k, (nm, _, title, text) in enumerate(LAYERS):
        v1 = close(k); N = round(HOLD * FPS); mv = round(.75 * FPS); foc = tint(k)
        still = None
        for j in range(N):
            u = ease(min(j / mv, 1)); v = tuple(a + (b - a) * u for a, b in zip(prev, v1))
            if j < mv:
                im = Image.blend(view(v, before), view(v, foc), u)
            else:
                still = still or view(v1, foc); im = still.copy()
            q = min(max((j - mv * .6) / 8, 0), 1)
            if q > 0:
                d = ImageDraw.Draw(im, "RGBA"); al = int(255 * q)
                ax, ay = spot[k]
                px, py = ((ax - v[0]) / v[2] + .5) * W, ((ay - v[1]) / v[2] + .5) * H
                wd = max(d.textlength(title, font=ft(46)) + 90, d.textlength(text, font=ft(29))) + 72
                bx, by = 70, 868
                ex, ey = min(max(px, bx + 60), bx + wd - 60), by
                d.line((ex, ey, px, py), fill=(18, 22, 30, al), width=5)
                d.ellipse((px - 11, py - 11, px + 11, py + 11), fill=(255, 255, 255, al), outline=(18, 22, 30, al), width=5)
                d.rounded_rectangle((bx, by, bx + wd, by + 146), 16, fill=(18, 22, 30, int(235 * q)))
                d.ellipse((bx + 30, by + 22, bx + 86, by + 78), fill=(255, 205, 110, al)); d.text((bx + 58, by + 50), str(k + 1), font=ft(28), fill=(18, 22, 30, al), anchor="mm")
                d.text((bx + 106, by + 50), title, font=ft(46), fill=(255, 255, 255, al), anchor="lm")
                d.text((bx + 34, by + 108), text, font=ft(29), fill=(214, 222, 234, al), anchor="lm")
            send(im)
        prev, before = v1, foc
    for j in range(round(1.0 * FPS)):
        u = ease(min(j / (.9 * FPS), 1)); v = tuple(a + (b - a) * u for a, b in zip(prev, full)); send(Image.blend(view(v, before), view(v, pic), u))
    im = view(full, pic); d = ImageDraw.Draw(im, "RGBA")
    UP = {"bracket": 90, "fork": 150, "ring": 175, "hook": 115, "magnets": 95, "rod": 110, "arm": 262, "box": 95}
    DOWN = {"servo": 60, "disc": 128, "peg": 70, "plate": 112, "holder": 118, "base": 50, "kplate": 160, "cam": 90, "lock": 190}
    SIDE = {"magnets": 78, "peg": 50, "hook": -40}
    for k, (nm, _, title, _t) in enumerate(LAYERS):         # names on the whole picture
        x, y_ = spot[k][0] * W, spot[k][1] * H; f = ft(20)
        ly = an[nm][4] * H - UP[nm] if nm in UP else an[nm][5] * H + DOWN[nm]
        wd = d.textlength(title, font=f) + 52; bx = min(max(x - wd / 2 + SIDE.get(nm, 0), 14), W - wd - 14)
        d.line((x, ly, x, y_), fill=(18, 22, 30), width=2); d.ellipse((x - 5, y_ - 5, x + 5, y_ + 5), fill="white", outline=(18, 22, 30), width=2)
        d.rounded_rectangle((bx, ly - 18, bx + wd, ly + 18), 10, fill=(18, 22, 30)); d.text((bx + 9, ly), str(k + 1), font=f, fill=(255, 205, 110), anchor="lm")
        d.text((bx + 42, ly), title, font=f, fill="white", anchor="lm")
    note = "Designed and calculated. Not yet printed or tested."
    nx = W - 180 - d.textlength(note, font=ft(30)); d.rounded_rectangle((nx - 30, 960, W - 150, 1024), 14, fill=(18, 22, 30, 225)); d.text((nx, 992), note, font=ft(30), fill=(255, 205, 110), anchor="lm")
    im.convert("RGB").save(Path(path).with_name("exploded_view.jpg"), quality=90, optimize=True)
    for j in range(round(4.0 * FPS)):
        send(im)
    for i in list(range(n - 1, round(REST * FPS), -1)) + [round(REST * FPS)] * round(1.2 * FPS):
        moving(i, "And back together")
    ff.stdin.close()
    assert ff.wait() == 0


def unique():
    seen = {}
    return [seen.setdefault(round(spread(i / FPS), 4), i) for i in range(round((REST + APART) * FPS))]


def main():
    cmd = sys.argv[1]
    if cmd == "film":
        film(*sys.argv[2:4]); return
    build(); r = bpy.context.scene.render; c = bpy.context.scene.cycles
    c.use_adaptive_sampling, c.samples = False, 10
    out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
    if cmd == "big":
        c.samples = 16; big(out, 6000, 3375); return
    if cmd == "stills":
        r.resolution_x, r.resolution_y = 960, 540
        for u in (0, .3):
            pose(u); S.render(out / f"u{u}.png")
        big(out, 1920, 1080); return
    r.resolution_x, r.resolution_y = 1600, 900
    for i in sorted(set(unique())):
        f = out / f"e{i:04d}.png"
        if int(sys.argv[3]) <= i < int(sys.argv[4]) and not f.exists():
            pose(spread(i / FPS)); S.render(f)


if __name__ == "__main__":
    main()
