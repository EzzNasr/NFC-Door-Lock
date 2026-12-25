"""Fourth film: the magnet link between motor and fork. Servo and bracket are left out, the motor disc is see-through.

    python link.py stills OUT_DIR
    python link.py frames OUT_DIR A B
    python link.py film FRAMES_DIR OUT.mp4
"""
import math, sys
from pathlib import Path
import bpy
import scene as S
from scene import lock, p, smooth, FPS, MO

CAM = ((-0.13, -0.40, 1.19), (-0.024, -0.02, 1.076), 58)
SHOTS = [(3.8, "Card or phone: the motor turns the clear disc", "The magnets pull the green fork round with it"),
         (4.4, "Key: the hook and fork turn, the motor stays still", "The magnets slide apart. Not yet printed or tested")]


def build():
    S.build()
    clear = bpy.data.materials.new("clear"); clear.use_nodes = True
    b = clear.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (.80, .88, .95, 1); b.inputs["Alpha"].default_value = .20; b.inputs["Roughness"].default_value = .3
    bpy.data.objects["motor_disc"].data.materials[0] = clear
    low, top = S.mat("fork magnet", (.10, .32, .95), .25, .6), S.mat("motor magnet", (.95, .20, .65), .25, .5)
    for i, a in enumerate(p.link_angles):
        x, y = lock.pol(p.link_r, a); f = p.fork_z0 + p.fork_t - .1
        S.add_part(f"link_fork{i}", lock.cyl(x, y, f - p.mag_t, f, p.mag_d), low, S.R["fork"])
        S.add_part(f"link_motor{i}", lock.cyl(x, y, lock.disc_z + .1, lock.disc_z + .1 + p.mag_t, p.mag_d), top, S.R["disc"])


def state(n, t):
    if n == 0:
        q = S.stroke("unlock", .8, 2.0, t)
        return q["hook"], q["fork"], q["fork"]
    h = p.travel * smooth(.8, 2.8, t); h = p.travel if h > 75 else h
    return h, max(MO["fork_locked"], h - p.fork_play), MO["fork_locked"]


def show(n, t):
    h, f, d = state(n, t)
    S.pose(hook=h, fork=f, disc=d); S.look(*CAM)
    for o in bpy.data.objects:
        if o.name in ("servo", "servo_bracket") or o.name.startswith("leg_screw"):
            o.hide_render = True


def frames():
    return [(n, i / FPS) for n, s in enumerate(SHOTS) for i in range(round(s[0] * FPS))]


def unique(fr):
    seen = {}
    return [seen.setdefault(tuple(round(x, 2) for x in state(n, t)), i) for i, (n, t) in enumerate(fr)]


def film(src, path):
    import subprocess
    from PIL import Image, ImageDraw, ImageFont
    ft = lambda n: ImageFont.truetype("DejaVuSans-Bold.ttf", n)
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1920x1080", "-r", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-preset", "slow", "-crf", "21", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-map_metadata", "-1",
                           "-fflags", "+bitexact", "-flags:v", "+bitexact", str(path)], stdin=subprocess.PIPE)
    fr = frames(); un = unique(fr)
    for i, (n, t) in enumerate(fr):
        im = Image.open(Path(src) / f"m{un[i]:04d}.png").convert("RGB").resize((1920, 1080), Image.LANCZOS)
        d = ImageDraw.Draw(im, "RGBA"); _, cap, note = SHOTS[n]
        wd = max(d.textlength(cap, font=ft(42)), d.textlength(note, font=ft(28)))
        d.rounded_rectangle((48, 900, 112 + wd, 1036), 16, fill=(18, 22, 30, 222))
        d.text((80, 942), cap, font=ft(42), fill="white", anchor="lm"); d.text((80, 1001), note, font=ft(28), fill=(255, 205, 110), anchor="lm")
        ff.stdin.write(im.tobytes())
    ff.stdin.close()
    assert ff.wait() == 0


def main():
    cmd = sys.argv[1]
    if cmd == "film":
        film(*sys.argv[2:4]); return
    build(); r = bpy.context.scene.render; c = bpy.context.scene.cycles
    c.use_adaptive_sampling, c.samples = False, 8
    out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
    if cmd == "stills":
        r.resolution_x, r.resolution_y = 640, 360
        for n, t in ((0, 0), (0, 1.8), (0, 3.6), (1, 0), (1, 1.8), (1, 4)):
            show(n, t); S.render(out / f"m{n}_{t}.png")
        return
    r.resolution_x, r.resolution_y = 1280, 720
    fr = frames(); a, b = int(sys.argv[3]), int(sys.argv[4])
    for i in sorted(set(unique(fr))):
        f = out / f"m{i:04d}.png"
        if a <= i < b and not f.exists():
            show(*fr[i]); S.render(f)


if __name__ == "__main__":
    main()
