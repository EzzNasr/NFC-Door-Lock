"""Third film: opening from outside with the key, no power needed.

    python key.py stills OUT_DIR
    python key.py frames OUT_DIR A B
    python key.py film FRAMES_DIR OUT.mp4
"""
import math, sys
from pathlib import Path
import bpy
import scene as S
import people
from scene import lock, p, smooth, FPS, MO

TRAIL = math.degrees(math.asin((p.cam_w + p.dog_d) / 2 / p.dog_r))
HIDE = ("base", "key_box", "key_plate", "frame_lock_side", "stop", "wall_r", "wall_t", "frame_top", "door_leaf", "door_panel", "led", "reader", "wave",
        "handle", "out_", "screw", "ring", "floor")
CAM_A = ((0.20, 0.72, 1.27), (-0.150, 0.05, 1.035), 52)
CAM_B = ((0.20, 0.42, 1.22), (-0.115, 0.02, 1.066), 50)
CAM_IN = ((-0.13, -0.52, 1.16), (-0.090, 0, 1.075), 42)


def build():
    people.build()
    people.light("off")
    for n in people.F:
        q = people.F[n]
        if isinstance(q, bpy.types.Object):
            for c in (q, *q.children_recursive):
                c.hide_render = True
    for q in people.F["items"].values():
        for c in (q, *q.children_recursive):
            c.hide_render = True


def lift(c):
    """Hook angle for a cam angle: the cam pushes, the magnet finishes."""
    t = max(0.0, c + TRAIL)
    return p.travel if t > 75 else t


def state(shot, t):
    """cam angle, hook angle, fork angle, how far the key is pulled out"""
    c0 = p.cam_rest
    if shot == 0:
        c = c0 + 90 * smooth(1.3, 2.7, t); out = 45 * (1 - smooth(.3, 1.0, t)); h = lift(c)
        return c, h, max(MO["fork_locked"], h - p.fork_play), out
    c = c0 + 90 * smooth(.6, 2.2, t) - 90 * smooth(2.7, 3.7, t); out = 0
    top = lift(c0 + 90 * smooth(.6, 2.2, t))
    h = top - p.travel * smooth(4.3, 5.9, t)
    return c, h, max(MO["fork_locked"], h - p.fork_play), out


def disc_at(shot, t):
    """The motor stays put while the key turns. In normal use it moves with the fork."""
    if shot == 0 or t < 3.8:
        return MO["fork_locked"]
    return max(MO["fork_locked"], state(shot, t)[2])


def show(shot, t, cam=None):
    c, h, f, out = state(shot, t)
    S.pose(hook=h, fork=f, disc=disc_at(shot, t), cam=c, key_out=out); S.look(*(cam or (CAM_A, CAM_B)[shot]))
    for o in bpy.data.objects:
        if o.name.startswith(HIDE) and o.type == "MESH":
            o.hide_render = shot == 1 and cam is None


SHOTS = [(4.0, "No power: the key outside lifts the hook"), (6.2, "Outside box and door removed")]


def frames():
    return [(n, i // 2 * 2 / FPS) for n, (d, _) in enumerate(SHOTS) for i in range(round(d * FPS))]


def unique(fr):
    seen = {}
    return [seen.setdefault((n, *[round(x, 3) for x in state(n, t)]), i) for i, (n, t) in enumerate(fr)]


def film(src, path):
    import subprocess
    from PIL import Image, ImageDraw, ImageFont
    ft = lambda n: ImageFont.truetype("DejaVuSans-Bold.ttf", n)
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1920x1080", "-r", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-preset", "slow", "-crf", "21", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-map_metadata", "-1",
                           "-fflags", "+bitexact", "-flags:v", "+bitexact", str(path)], stdin=subprocess.PIPE)
    fr = frames(); un = unique(fr)
    for i, (n, t) in enumerate(fr):
        im = Image.open(Path(src) / f"k{un[i]:04d}.png").convert("RGB").resize((1920, 1080), Image.LANCZOS)
        d = ImageDraw.Draw(im, "RGBA")
        cap = SHOTS[n][1]
        note = "Not yet printed or tested" if n == 0 else "The key turns the yellow cam, which pushes the arm and rod round" if t < 4 else "Normal use: the arm moves freely, the key stays still"
        wd = max(d.textlength(cap, font=ft(42)), d.textlength(note, font=ft(28)))
        d.rounded_rectangle((48, 900, 112 + wd, 1036), 16, fill=(18, 22, 30, 222))
        d.text((80, 942), cap, font=ft(42), fill="white", anchor="lm"); d.text((80, 1001), note, font=ft(28), fill=(255, 205, 110), anchor="lm")
        if n == 0:
            q = Image.open(Path(src) / f"i{un[i]:04d}.png").convert("RGB").resize((600, 540), Image.LANCZOS)
            im.paste(q, (1272, 492)); d.rectangle((1269, 489, 1874, 1034), outline=(18, 22, 30), width=5)
            d.rectangle((1272, 492, 1420, 532), fill=(18, 22, 30)); d.text((1346, 512), "Inside", font=ft(24), fill="white", anchor="mm")
        ff.stdin.write(im.tobytes())
    ff.stdin.close()
    assert ff.wait() == 0


def main():
    cmd = sys.argv[1]
    if cmd == "film":
        film(*sys.argv[2:4]); return
    build(); r = bpy.context.scene.render; c = bpy.context.scene.cycles
    S.quick()
    out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
    fr = frames(); un = unique(fr)
    if cmd == "stills":
        r.resolution_x, r.resolution_y = 640, 360
        for n, t in ((0, .2), (0, 2.0), (0, 3.5), (1, .1), (1, 1.4), (1, 2.5), (1, 3.9), (1, 5.1)):
            show(n, t); S.render(out / f"k{n}_{t}.png")
        show(0, 2.0, CAM_IN); S.render(out / "z.png")
        return
    a, b = int(sys.argv[3]), int(sys.argv[4])
    for i in sorted(set(un)):
        n, t = fr[i]
        if not a <= i < b:
            continue
        r.resolution_x, r.resolution_y = 1280, 720
        if not (out / f"k{i:04d}.png").exists():
            show(n, t); S.render(out / f"k{i:04d}.png")
        if n == 0 and not (out / f"i{i:04d}.png").exists():
            r.resolution_x, r.resolution_y = 600, 540
            show(n, t, CAM_IN); S.render(out / f"i{i:04d}.png")


if __name__ == "__main__":
    main()
