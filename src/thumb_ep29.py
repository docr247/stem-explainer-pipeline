"""Thumbnail for Tech 101 ep 29 (chalk): writes thumbs/ep29_thumbnail.jpg (run from src/)."""
import os, math
from PIL import Image, ImageDraw
import style
from style import mix
from ep29 import glow, LIGHT, CORE, CLAD

S = style.get("chalk")
im, d = S.thumb_canvas()

# ---- subject (left): a fibre cut across (glowing core), with a light ray zigzagging out of it
cx, cy = 300, 330
S.circle(d, (cx, cy), 210, mix(S.BG, (120, 110, 90), 0.45), S.LINE, 6)
S.circle(d, (cx, cy), 150, CLAD, S.TXT, 6)
glow(d, (cx, cy), 46, LIGHT, 1.0)
d.ellipse([cx - 34, cy - 34, cx + 34, cy + 34], fill=LIGHT)
# side view below: light bouncing down a core
y = 625
d.rectangle([40, y - 46, 600, y + 46], fill=CLAD)
d.rectangle([40, y - 20, 600, y + 20], fill=CORE)
pts, x, up = [(40, y)], 40, True
while x < 600:
    x += 70; pts.append((min(x, 600), y - 17 if up else y + 17)); up = not up
S.line(d, pts, LIGHT, 7)

# ---- headline (right): 3 heavy lines, one highlighted word
hx = 680
S.text(d, (hx, 140), "Your internet", 84, S.TXT, "Bold", "lm")
S.text(d, (hx, 255), "is made of", 84, S.TXT, "Bold", "lm")
S.text(d, (hx, 395), "LIGHT", 160, S.HILITE, "Bold", "lm")
S.line(d, [(hx, 480), (hx + S.textlen(d, "LIGHT", 160, "Bold"), 484)], S.HILITE, 8)

# ---- one tilted tag, away from the bottom-right corner
tag = Image.new("RGBA", (420, 96), (0, 0, 0, 0))
td = ImageDraw.Draw(tag)
td.rounded_rectangle([4, 4, 416, 92], 22, fill=S.PANEL + (255,), outline=S.ACCENT + (255,), width=6)
td.text((210, 50), "glass, hair-thin", font=S.font(48, "Bold"), fill=S.ACCENT, anchor="mm")
tag = tag.rotate(-5, expand=True, resample=Image.BICUBIC)
im.paste(tag, (700, 530), tag)

im = S.finish(im)
os.makedirs("thumbs", exist_ok=True)
im.save("thumbs/ep29_thumbnail.jpg", quality=92)
print("thumbs/ep29_thumbnail.jpg", os.path.getsize("thumbs/ep29_thumbnail.jpg"), "bytes")
