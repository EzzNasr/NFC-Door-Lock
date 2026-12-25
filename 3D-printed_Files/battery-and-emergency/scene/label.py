"""Adds the part names to a still picture.

    python label.py key_lifting_hook.png ../iteration-1-key/media/labelled.jpg
    python label.py battery_tray.png ../iteration-2-battery/media/labelled.jpg
"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

# text, where the text sits, what it points at (pixels in the 1920 x 1080 still)
LABELS = {
    "key_lifting_hook": [("Hub, turned by the key outside", (60, 200), (715, 345)), ("Lever", (60, 470), (800, 440)), ("Ring on the door", (60, 690), (760, 740)),
                         ("Hook with lift bar", (1010, 200), (985, 385)), ("Green fork, parked: the lever never pushes the servo", (880, 950), (1150, 660)),
                         ("Servo", (1420, 790), (1235, 745))],
    "battery_tray": [("Your battery", (560, 800), (930, 660)), ("5 V booster", (480, 470), (905, 580)), ("Type-C charger and switch-over", (1210, 440), (1030, 560)),
                     ("Adapter", (1400, 900), (1245, 860)), ("Lock electronics", (1200, 200), (1080, 300)), ("Original lock, no changes", (30, 960), (390, 800))]}

im = Image.open(sys.argv[1]).convert("RGB")
d = ImageDraw.Draw(im, "RGBA")
font = ImageFont.truetype("DejaVuSans-Bold.ttf", 30)
for text, (x, y), (tx, ty) in LABELS[Path(sys.argv[1]).stem]:
    w = d.textlength(text, font=font)
    sx = min(max(tx, x), x + w + 32)
    d.line((sx, y + 27, tx, ty), fill=(18, 22, 30), width=8)
    d.line((sx, y + 27, tx, ty), fill="white", width=4)
    d.ellipse((tx - 9, ty - 9, tx + 9, ty + 9), fill="white", outline=(18, 22, 30), width=3)
    d.rounded_rectangle((x, y, x + w + 32, y + 54), 10, fill=(18, 22, 30))
    d.text((x + 16, y + 27), text, font=font, fill="white", anchor="lm")
im.save(sys.argv[2], quality=88)
