"""Second film: a person opens the door in each supported way. Uses scene.py for the door and lock.

    python people.py stills OUT_DIR [STEP]                 one picture per step
    python people.py frames OUT_DIR A B                    frames A..B-1
    python people.py info
    python people.py film FRAMES_DIR LOCK_FRAMES OUT.mp4   LOCK_FRAMES are the frames of scene.py
"""
import json, math, sys
from pathlib import Path
import bpy
from mathutils import Matrix, Vector as V
import scene as S
from scene import smooth, MO, FPS

UPZ = V((0, 0, 1))
F = {}                              # figure parts
READER = V((0.17, 0.110, 1.16))     # on the outside wall
STAND = V((0.36, 0.66, 0))          # where the person taps


# ---- figure -------------------------------------------------------------------
def lathe(name, rings, mat, seg=28, power=2.4):
    """Closed body from (z, half width x, half depth y, centre y) rings."""
    vs, fs = [], []
    for z, a, b, cy in rings:
        for k in range(seg):
            t = 2 * math.pi * k / seg
            c, s = math.cos(t), math.sin(t)
            vs.append((a * math.copysign(abs(c) ** (2 / power), c), cy + b * math.copysign(abs(s) ** (2 / power), s), z))
    n = len(rings)
    for i in range(n - 1):
        for k in range(seg):
            j = (k + 1) % seg
            fs.append((i * seg + k, i * seg + j, (i + 1) * seg + j, (i + 1) * seg + k))
    fs += [tuple(range(seg))[::-1], tuple(range((n - 1) * seg, n * seg))]
    return S.add_mesh(name, vs, fs, mat)


def limb(name, length, r0, r1, mat):
    """Capsule along +z from 0 to length."""
    rings = []
    for i in range(7):
        a = math.pi / 2 * i / 6
        rings.append((-r0 * math.cos(a), max(r0 * math.sin(a), 1e-4), max(r0 * math.sin(a), 1e-4), 0))
    for i in range(7):
        a = math.pi / 2 * (1 - i / 6)
        rings.append((length + r1 * math.cos(a), max(r1 * math.sin(a), 1e-4), max(r1 * math.sin(a), 1e-4), 0))
    return lathe(name, rings, mat, 20, 2)


def rbox(name, sx, sy, sz, r, mat):
    vs = [(x * sx / 2, y * sy / 2, z * sz / 2) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
    fs = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    o = S.add_mesh(name, vs, fs, mat, smooth=False)
    b = o.modifiers.new("b", "BEVEL"); b.width, b.segments = r, 3
    return o


L = dict(up=0.29, fore=0.255, thigh=0.43, shin=0.43)


def hand(side, skin):
    """Hand along +z from the wrist, palm towards +y, thumb towards side * x."""
    root = S.empty("hand" + side)
    s = 1 if side == "R" else -1
    p = rbox("palm" + side, .078, .030, .088, .012, skin); p.parent = root; p.location = (0, 0, .045)
    for i in range(4):
        x = (-.028 + i * .0187)
        a = limb(f"f{side}{i}", .036, .0092, .0088, skin); a.parent = root; a.location = (x, 0, .088)
        a.rotation_euler = (-.45, 0, 0)
        b = limb(f"g{side}{i}", .030, .0088, .0075, skin); b.parent = root
        b.location = (x, .036 * math.sin(.45), .088 + .036 * math.cos(.45)); b.rotation_euler = (-1.0, 0, 0)
    t = limb("t" + side, .048, .0118, .0092, skin); t.parent = root; t.location = (-s * .036, .010, .032)
    t.rotation_euler = (-.75, -s * .35, 0)
    return root


def build():
    S.build()
    skin = S.mat("skin", (.80, .60, .47), .5); hair = S.mat("hair", (.13, .10, .09), .7)
    shirt = S.mat("shirt", (.24, .46, .66), .8); trousers = S.mat("trousers", (.20, .22, .27), .85)
    shoe = S.mat("shoe", (.88, .88, .86), .5); black = S.mat("black", (.07, .07, .08), .3)
    white = S.mat("white", (.93, .93, .94), .35); gold = S.mat("chip", (.86, .70, .36), .3, 1.0)
    F["torso"] = lathe("torso", [(-.02, .10, .07, 0), (.0, .155, .10, 0), (.10, .160, .105, 0), (.22, .150, .098, 0), (.36, .172, .108, 0),
                                 (.46, .196, .102, 0), (.52, .182, .080, 0), (.555, .09, .065, 0), (.565, .05, .05, 0)], shirt)
    F["hips"] = lathe("hips", [(-.12, .08, .07, 0), (-.09, .145, .10, 0), (.0, .158, .104, 0), (.03, .154, .10, 0)], trousers)
    F["neck"] = limb("neck", .10, .052, .050, skin)
    hd = F["head"] = S.empty("head")
    for n, m, rg, loc in (("skull", skin, [(math.sin(a) * .122, max(math.cos(a), .02) * .078, max(math.cos(a), .02) * .096, 0) for a in [math.pi * (k / 14 - .5) for k in range(15)]], (0, 0, .12)),
                          ("hair", hair, [(math.sin(a) * .130, max(math.cos(a), .02) * .086, max(math.cos(a), .02) * .100, 0) for a in [math.pi / 2 * (k / 10 * 1.12 - .12) for k in range(11)]], (0, -.014, .135))):
        o = lathe(n, rg, m, 28, 2); o.parent = hd; o.location = loc
    o = lathe("hair_back", [(-.07, .058, .04, 0), (-.03, .078, .055, 0), (.04, .083, .07, 0), (.08, .07, .06, 0)], hair, 28, 2); o.parent = hd; o.location = (0, -.045, .115)
    o = limb("nose", .022, .011, .013, skin); o.parent = hd; o.location = (0, .090, .122); o.rotation_euler = (math.pi, 0, 0)
    for s in (-1, 1):
        o = limb(f"ear{s}", .022, .014, .015, skin); o.parent = hd; o.location = (s * .078, -.004, .105)
    for s in "LR":
        F["sh" + s] = limb("shoulder" + s, .001, .045, .045, shirt)
        F["up" + s] = limb("upper_arm" + s, L["up"], .059, .045, shirt)
        F["fo" + s] = limb("forearm" + s, L["fore"], .043, .032, shirt)
        F["cu" + s] = limb("wrist" + s, .03, .028, .027, skin)
        F["hand" + s] = hand(s, skin)
        F["th" + s] = limb("thigh" + s, L["thigh"], .083, .062, trousers)
        F["si" + s] = limb("shin" + s, L["shin"], .060, .044, trousers)
        f = F["ft" + s] = S.empty("foot" + s)
        o = rbox("shoe" + s, .090, .255, .075, .030, shoe); o.parent = f; o.location = (0, .055, -.040)
    # things to hold, in hand space
    F["items"] = {}
    for n, size, m in (("nfc", (.0856, .0014, .054), white), ("visa", (.0856, .0014, .054), S.mat("bank card", (.10, .18, .46), .3)), ("phone", (.073, .009, .148), black)):
        e = F["items"][n] = S.empty(n)
        o = rbox(n + "_body", *size, .0006 if size[1] < .003 else .004, m); o.parent = e
        if n == "nfc":
            for r in (.008, .014, .020):
                S_arc(e, r, S.mat("blue", (.10, .45, .85), .4), -.0011)
        if n == "visa":
            q = rbox("chip", .012, .0006, .010, .0002, gold); q.parent = e; q.location = (-.026, -.0010, .004)
            q = rbox("stripe", .0856, .0004, .009, .0001, gold); q.parent = e; q.location = (0, -.0010, -.018)
        if n == "phone":
            scr = bpy.data.materials.new("screen"); scr.use_nodes = True
            b = scr.node_tree.nodes["Principled BSDF"]
            b.inputs["Base Color"].default_value = (.02, .05, .12, 1); b.inputs["Emission Color"].default_value = (.15, .40, .95, 1); b.inputs["Emission Strength"].default_value = 1.2
            q = rbox("screen", .066, .0006, .140, .0002, scr); q.parent = e; q.location = (0, .0047, 0)
            q = rbox("lens", .022, .002, .022, .0008, S.mat("lens", (.16, .16, .18), .2)); q.parent = e; q.location = (-.019, -.0052, .055)

    # reader and its light, outside handle, room behind the door
    b = rbox("reader", .085, .022, .125, .008, S.mat("reader", (.16, .17, .19), .45)); b.location = READER + V((0, .011, 0))
    arcs = S.empty("arcs"); arcs.location = READER + V((0, .0228, -.022))
    for r in (.010, .018, .026):
        S_arc(arcs, r, white, 0)
    led = bpy.data.materials.new("led"); led.use_nodes = True; F["led"] = led.node_tree.nodes["Principled BSDF"]
    o = rbox("led", .046, .003, .007, .001, led); o.location = READER + V((0, .0225, .044))
    d, hy, T = S.R["door_body"], -95, -S.DOOR_T
    st = bpy.data.materials["steel"]
    x = S.p.door_edge + 60
    S.add_part("out_rose", S.lock.cyl(x, hy, T - 8, T, 52), st, d)
    S.add_part("out_neck", S.lock.cyl(x, hy, T - 48, T, 18), st, d)
    S.add_box("out_lever", x - 10, x + 115, hy - 9, hy + 9, T - 54, T - 40, st, d, 5)
    for n in ("hall_wall",):
        bpy.data.objects.remove(bpy.data.objects[n])
    rm = bpy.data.objects["room"]
    wall = bpy.data.materials["wall"]
    S.add_box("room_back", -3500, 3500, -S.H, 1700, 3000, 3020, bpy.data.materials["hall"], rm)
    S.add_box("hall_far", -3500, 3500, -S.H, 1700, -3420, -3400, wall, rm)
    for n, loc, tgt, size, pw in (("hall_key", (-1.1, 2.1, 2.5), (.1, .3, 1.1), .9, 55), ("hall_fill", (1.7, 2.0, 1.9), (.1, .2, 1.1), 1.2, 18), ("room_lamp", (-1.3, -1.8, 2.4), (-.6, -.3, .5), 1.0, 40)):
        l = bpy.data.lights.new(n, "AREA"); l.size, l.energy = size, pw
        o = bpy.data.objects.new(n, l); bpy.context.scene.collection.objects.link(o)
        o.location = loc; o.rotation_euler = (V(tgt) - V(loc)).to_track_quat("-Z", "Y").to_euler()


def S_arc(parent, r, m, y):
    """Three-quarter view of the usual contactless waves, facing +-y."""
    vs, fs, n, w = [], [], 14, .0016
    for i in range(n + 1):
        a = math.radians(40 + 100 * i / n)
        for q in (r - w, r + w):
            for yy in (y - .0004, y + .0004):
                vs.append((q * math.cos(a), yy, q * math.sin(a)))
    for i in range(n):
        a, b = i * 4, i * 4 + 4
        fs += [(a, b, b + 1, a + 1), (a + 2, a + 3, b + 3, b + 2), (a, a + 2, b + 2, b), (a + 1, b + 1, b + 3, a + 3)]
    S.add_mesh("wave", vs, fs, m, parent, smooth=False)


def basis(z, y):
    """Rotation with local z along z and local y as near to y as possible."""
    z = V(z).normalized(); x = V(y).cross(z).normalized(); y = z.cross(x)
    return Matrix((x, y, z)).transposed().to_4x4()


def put(o, at, z, y=(0, 0.01, 1)):
    if abs(V(z).normalized().dot(V(y).normalized())) > .995:
        y = (1, 0, 0)
    o.matrix_world = Matrix.Translation(at) @ basis(z, y)


def ik(a, b, l1, l2, hint):
    d = b - a; n = min(max(d.length, abs(l1 - l2) + .01), l1 + l2 - .004)
    u = d.normalized(); b = a + u * n
    h = (hint - u * hint.dot(u)).normalized()
    c = (l1 * l1 + n * n - l2 * l2) / (2 * l1 * n)
    return a + u * l1 * c + h * l1 * math.sqrt(max(1 - c * c, 0)), b


def person(at, face, step=0.0, lean=0.0, R=None, Lh=None, item=None, look_at=None):
    """at: floor point. face: heading in degrees, 0 looks along +y. step: walk phase.
    R and Lh: (wrist, finger direction, palm direction) for each hand, or None to hang."""
    f = V((-math.sin(math.radians(face)), math.cos(math.radians(face)), 0)); r = f.cross(UPZ)
    bob = .016 * abs(math.cos(math.pi * step)) if step else 0
    hip = V((at[0], at[1], .925 - .012 + bob * .6)); up = (UPZ + f * lean).normalized()
    put(F["hips"], hip, UPZ, f); put(F["torso"], hip, up, f)
    chest = hip + up * .50; nk = hip + up * .555
    put(F["neck"], nk - up * .02, up, f)
    hf = f
    if look_at is not None:
        q = V(look_at) - (nk + UPZ * .2); hf = (f * .55 + q.normalized()).normalized()
    hu = (UPZ - hf * hf.dot(UPZ)).normalized()
    F["head"].matrix_world = Matrix.Translation(nk + up * .045) @ basis(hu, hf)
    for s, sg in (("R", 1), ("L", -1)):
        ph = step + (0 if s == "R" else .5)
        sw = math.sin(2 * math.pi * ph) if step else 0
        a = hip + r * sg * .088 - UPZ * .035
        lift = max(math.cos(2 * math.pi * ph), 0) * .07 if step else 0
        ank = V((at[0], at[1], .083 + lift)) + r * sg * .095 + f * (sw * .24 if step else sg * .03)
        k, ank = ik(a, ank, L["thigh"], L["shin"], f)
        put(F["th" + s], a, k - a, f); put(F["si" + s], k, ank - k, f)
        put(F["ft" + s], ank, UPZ * 1 + f * (-.25 * sw if lift else 0), f)
        sh = chest + r * sg * .185 - up * .03
        tgt = R if s == "R" else Lh
        if tgt is None:
            w_ = sh - UPZ * .50 + r * sg * .05 + f * (.07 - sw * .16); fd, pd = -UPZ + f * .25, -r * sg
        else:
            w_, fd, pd = tgt
        e, wr = ik(sh, V(w_), L["up"], L["fore"], -UPZ * 1.0 + r * sg * .55 - f * .25)
        put(F["sh" + s], sh, UPZ, f); put(F["up" + s], sh, e - sh, f); put(F["fo" + s], e, wr - e, f); put(F["cu" + s], wr - (wr - e).normalized() * .012, wr - e, f)
        put(F["hand" + s], wr, V(fd), V(pd))
        if s == "R":
            for n, it in F["items"].items():
                on = item == n
                for c in [it, *it.children_recursive]:
                    c.hide_render = not on
                if on:
                    # card: gripped by its lower edge. phone: lies in the palm
                    off = Matrix.Translation((0, .034, .142)) if n != "phone" else Matrix.Translation((0, .026, .105))
                    it.matrix_world = Matrix.Translation(wr) @ basis(V(fd), V(pd)) @ off


def light(c):
    col = {"off": (.03, .03, .03), "white": (.9, .9, .9), "green": (.05, 1, .15)}[c]
    F["led"].inputs["Base Color"].default_value = (*col, 1)
    F["led"].inputs["Emission Color"].default_value = (*col, 1)
    F["led"].inputs["Emission Strength"].default_value = 0 if c == "off" else 5


# ---- steps ---------------------------------------------------------------------
def mix(a, b, u):
    return V(a) * (1 - u) + V(b) * u


OUT = ((-0.98, 1.72, 1.62), (0.02, 0.16, 1.17), 30)
WIDE = ((-1.55, 2.95, 1.75), (0.05, 0.30, 1.02), 30)
IN = ((0.44, -0.84, 1.44), (-0.07, -0.09, 1.10), 40)
TAP, GREEN = 0.9, 1.25
DOORWAY = V((-.30, .54, 0))


def handle_out(door):
    """Outside handle in the world for a door angle, degrees."""
    a = math.radians(door); hx = -(S.p.door_edge + S.DOOR_W) / 1000
    x, y = S.DOOR_W / 1000 - .10, .09
    return V((hx + x * math.cos(a) + y * math.sin(a), -x * math.sin(a) + y * math.cos(a), S.H / 1000 - .095))


def enter(t, item):
    """After the lock has opened: hand to the handle, push, walk through."""
    u, g = smooth(0, .7, t), smooth(.8, 2.0, t)
    at = mix(STAND, DOORWAY, u) + V((-.12, -.50, 0)) * smooth(1.0, 2.0, t)
    door = 52 * g
    h = handle_out(door) + V((.0, .055, .012))
    k = smooth(.35, .8, t)
    rest = at + V((-.24, -.18, .98))
    left = at + V((.225, -.03 - .05 * math.sin(3 * t), .90))       # kept close, clear of the frame
    d = dict(at=at, face=180, Lh=(left, V((0, -.2, -1)), V((-1, 0, 0))), step=(.02 + 1.0 * t) if .02 < t < 2.05 else 0, lean=.05 * g,
             R=(mix(rest, h + V((0, .085, 0)), k), V((0, -1, -.1)), V((0, -.15, -1))), look_at=h)
    return d, dict(S.UP, door=door), "green"


def tap(item, t, tilt):
    """Raise the item to the reader and back."""
    if t > 2.0:
        return enter(t - 2.0, item)
    k = smooth(.1, TAP, t) - smooth(1.55, 2.0, t)
    fd, pd = V((0, -.35, 1)).normalized(), V((0, -1, -.35)).normalized()
    if item == "phone":
        c, back = READER + V((0, .034, -.035)), V((0, .034, 0))
    else:
        c, back = READER + V((0, .030, -.010)), V((0, .034, 0))
    wr = c - fd * (.105 if item == "phone" else .142) - pd * (.026 if item == "phone" else .034)
    rest = STAND + V((-.20, -.20, 1.02))
    led = "off" if t < TAP - .05 else "white" if t < GREEN else "green"
    hook = dict(S.UP) if t >= 1.9 else {}
    d = dict(at=STAND, face=180, R=(mix(rest, wr, k), fd, pd), item=item, look_at=READER)
    return d, hook, led


def intro(t):
    u = min(t / 2.3, 1)
    at = mix((.62, 2.35, 0), STAND, u)
    return dict(at=at, face=180 - 9 * (1 - u), step=(.05 + 2.4 * t / 2.3) if u < 1 else 0, look_at=READER), {}, "off", WIDE


def nfc(t):  return (*tap("nfc", t, 0), OUT)
def apple(t): return (*tap("phone", t, 0), OUT)
def visa(t): return (*tap("visa", t, 0), OUT)


PRESS = 1.5


def wifi(t):
    """Phone in the right hand, the left finger presses the button on the web page."""
    if t > 3.0:
        return (*enter(t - 3.0, None), OUT)
    k = smooth(0, .6, t)
    c = STAND + V((-.03, -.33, 1.20))
    fd, pd = V((.12, -.42, .9)).normalized(), V((0, .9, .42)).normalized()
    wr = c - fd * .105
    p_ = smooth(.8, PRESS, t) - smooth(PRESS + .15, 2.2, t)
    lw = mix(STAND + V((.20, -.22, .98)), c + V((.115, .055, -.045)), p_)
    d = dict(at=STAND, face=180, R=(mix(STAND + V((-.20, -.20, 1.02)), wr, k), fd, pd), item="phone",
             Lh=(lw, V((-.85, -.35, .35)), V((-.3, -1, 0))), look_at=c)
    return d, dict(S.UP) if t > 2.6 else {}, "green" if t > PRESS + .1 else "off", OUT


def manual(t):
    """From inside, one hand: pull the peg, put it away, lift the hook, open the door."""
    out = 42 * smooth(.9, 1.5, t)
    pull = smooth(1.5, 2.1, t)
    hook = S.MO["travel"] * smooth(2.9, 3.9, t)
    door = 24 * smooth(4.8, 5.8, t)
    at = V((-.30, -.56, 0)) + V((-.10, -.14, 0)) * smooth(4.7, 5.8, t)
    rest = at + V((.22, .16, .98))
    fd = V((0, 1, .05))
    peg = S.w(28, 0, 46) + V((0, -out / 1000, 0))
    w_peg = peg - fd * .115 + V((0, 0, .016))
    away = 230 * pull
    w_peg = w_peg + V((.5 * away, -.4 * away, -away)) / 1000
    a = math.radians(hook)
    kn = S.w(S.p.knob_x * math.cos(a) - 2 * math.sin(a), S.p.knob_x * math.sin(a) + 2 * math.cos(a), 34)
    w_kn = kn + V((-.004, -.112, -.020))
    ad = math.radians(door); hx = -(S.p.door_edge + S.DOOR_W) / 1000; dx, dy = S.DOOR_W / 1000 - .11, .052
    hd = V((hx + dx * math.cos(ad) - dy * math.sin(ad), -dx * math.sin(ad) - dy * math.cos(ad), S.H / 1000 - .095))
    k1, k2 = smooth(2.2, 2.85, t), smooth(4.0, 4.65, t)
    wr = mix(mix(mix(rest, w_peg, smooth(.1, .85, t)), w_kn, k1), hd + V((-.01, -.105, .014)), k2)
    pd = V((0, .1, -1 if k1 < .5 or k2 > .5 else 1))
    # once lowered, the peg goes into the pocket
    return (dict(at=at, face=0, R=(wr, fd, pd), lean=.03, look_at=mix(S.w(30, 0, 30), hd, k2)),
            dict(hook=hook, peg_out=out, peg_away=away if t < 2.2 else 5000, door=door), "off", IN)


OK_, NOT = "Tested on the breadboard", "In the firmware, not yet tested on the hardware"
PAY = "Would use the bank card reading. Not tested, it may not work"
STEPS = [("Walk up to the door", "", intro, 2.9, None),
         ("1  NFC card", OK_, nfc, 4.3, GREEN), ("2  Apple Pay on a phone", PAY, apple, 4.3, GREEN), ("3  Visa card", NOT, visa, 4.3, GREEN),
         ("4  Wi-Fi: the lock's web page", NOT, wifi, 5.3, PRESS + .1),
         ("5  By hand, from inside: pull the red peg, lift the hook", "Works without power. Not yet printed or tested", manual, 6.1, None)]


def timeline():
    o = []
    for i, (cap, note, f, dur, g) in enumerate(STEPS):
        for k in range(round(dur * FPS)):
            o.append((i, k / FPS, *f(k / FPS)))
    return o


def key(a):
    c = lambda v: [round(float(q), 4) for q in v]
    def h(v):
        if isinstance(v, (tuple, list)): return [h(q) for q in v]
        return c(v) if isinstance(v, V) else round(v, 4) if isinstance(v, float) else v
    return json.dumps([{k: h(v) for k, v in a[2].items()}, {k: h(v) for k, v in a[3].items()}, a[4], h(a[5])])


def unique(tl):
    seen = {}
    return [seen.setdefault(key(a), i) for i, a in enumerate(tl)]


def show(a):
    S.pose(**a[3]); S.look(*a[5]); person(**a[2]); light(a[4])


def phone_page(pressed, opened):
    """The page from web.h, as it looks on a phone."""
    from PIL import Image, ImageDraw, ImageFont
    ft = lambda n: ImageFont.truetype("DejaVuSans-Bold.ttf", n)
    im = Image.new("RGBA", (300, 560), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, 299, 559), 40, fill=(70, 72, 78)); d.rounded_rectangle((8, 8, 291, 551), 33, fill="black")
    d.rounded_rectangle((26, 92, 273, 470), 24, fill=(28, 28, 30))
    d.text((150, 132), "UNLOCKED" if opened else "Locked", font=ft(25), fill="white", anchor="mm")
    c = (255, 190, 60)
    d.arc((130 + (20 if opened else 0), 166, 170 + (20 if opened else 0), 214), 180, 360, fill=c, width=7)
    d.rounded_rectangle((120, 190, 180, 236), 8, fill=c)
    d.rounded_rectangle((46, 262, 253, 306), 12, fill=(51, 51, 51)); d.text((150, 284), "\u2022\u2022\u2022\u2022", font=ft(24), fill="white", anchor="mm")
    d.rounded_rectangle((46, 320, 253, 368), 12, fill=(5, 90, 190) if pressed else (10, 132, 255)); d.text((150, 344), "UNLOCK", font=ft(20), fill="white", anchor="mm")
    d.rounded_rectangle((46, 382, 253, 430), 12, fill=(255, 69, 58)); d.text((150, 406), "LOCK", font=ft(20), fill="white", anchor="mm")
    if pressed:
        d.ellipse((190, 322, 236, 368), fill=(255, 255, 255, 150))
    return im


def film(src, lock_src, path):
    import subprocess
    from PIL import Image, ImageDraw, ImageFont
    ft = lambda n: ImageFont.truetype("DejaVuSans-Bold.ttf", n)
    tl = timeline(); un = unique(tl)
    ltl = S.timeline(); lun = S.unique(ltl)
    shots = {n: [i for i, a in enumerate(ltl) if a[0] == n] for n in (1, 6)}

    def lock_view(n, t):
        """Close-up of the lock from the first film, shot n at time t."""
        ix = shots[n]; pic = lambda i: Image.open(Path(lock_src) / f"u{lun[i]:04d}.png").convert("RGBA")
        q = Image.alpha_composite(pic(ix[0]), pic(ix[min(max(round(t * FPS), 0), len(ix) - 1)]))
        return q.convert("RGB").crop((400, 0, 1400, 900)).resize((500, 450), Image.LANCZOS)

    def by_hand(t):
        """Time in the release shot that matches the hand in manual()."""
        p = ((0, 0), (.9, .8), (1.5, 1.8), (2.1, 2.7), (2.9, 2.7), (3.9, 4.1), (9, 9.2))
        k = next(k for k in range(1, len(p)) if t <= p[k][0]); (a, x), (b, y) = p[k - 1], p[k]
        return x + (y - x) * (t - a) / (b - a)

    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1920x1080", "-r", str(FPS),
                           "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "21", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                           "-map_metadata", "-1", "-fflags", "+bitexact", "-flags:v", "+bitexact", str(path)], stdin=subprocess.PIPE)
    for i, a in enumerate(tl):
        cap, note, _, dur, green = STEPS[a[0]]
        im = Image.open(Path(src) / f"p{un[i]:04d}.png").convert("RGB")
        if im.size != (1920, 1080):
            im = im.resize((1920, 1080), Image.LANCZOS)
        d = ImageDraw.Draw(im, "RGBA")
        wd = max(d.textlength(cap, font=ft(42)), d.textlength(note, font=ft(26)))
        d.rounded_rectangle((48, 904, 48 + wd + 64, 1036 if note else 984), 16, fill=(18, 22, 30, 222))
        d.text((80, 944), cap, font=ft(42), fill="white", anchor="lm")
        if note:
            d.text((80, 1002), note, font=ft(26), fill=(120, 225, 150) if note == OK_ else (255, 205, 110), anchor="lm")
        if green or a[0] == 5 and a[1] < 4.7:
            im.paste(lock_view(1, 1.2 + a[1] - green) if green else lock_view(6, by_hand(a[1])), (1372, 582))
            d.rectangle((1369, 579, 1874, 1034), outline=(18, 22, 30), width=5); tag = "Inside" if green else "Close-up"
            d.rectangle((1372, 582, 1532, 622), fill=(18, 22, 30)); d.text((1452, 602), tag, font=ft(24), fill="white", anchor="mm")
        if a[0] == 4 and .3 < a[1] < 4.4:
            ph = phone_page(PRESS - .05 < a[1] < PRESS + .25, a[1] > PRESS + .45)
            im.paste(ph, (48, 318), ph)
        ff.stdin.write(im.tobytes())
    ff.stdin.close()
    assert ff.wait() == 0


def main():
    cmd = sys.argv[1]
    if cmd == "film":
        film(*sys.argv[2:5]); return
    tl = timeline(); un = unique(tl)
    if cmd == "info":
        from collections import Counter
        print(len(tl), len(tl) / FPS, len(set(un)), sorted(Counter(tl[i][0] for i in set(un)).items())); return
    build()
    rd = bpy.context.scene.render; cy = bpy.context.scene.cycles
    cy.use_adaptive_sampling = False; cy.samples = 8
    out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
    if cmd == "stills":
        rd.resolution_x, rd.resolution_y = 640, 360
        want = [int(x) for x in sys.argv[3:]] or range(len(STEPS))
        for i in want:
            for t in ((1.2,) if i == 0 else (1.3, 3.6) if i in (1, 4) else (1.3,) if i < 4 else (1.3, 2.0, 3.4, 5.6)):
                show((i, t, *STEPS[i][2](t))); S.render(out / f"s{i}_{t}.png")
        return
    a, b = int(sys.argv[3]), int(sys.argv[4])
    rd.resolution_x, rd.resolution_y = 1280, 720      # film() scales up, the captions stay sharp
    for i in sorted(set(un)):
        f = out / f"p{i:04d}.png"
        if a <= i < b and not f.exists():
            show(tl[i]); S.render(f)


if __name__ == "__main__":
    main()
