"""Thumbnail for Tech 101 ep 38 (chalk): writes thumbs/ep38_thumbnail.jpg (run from src/)."""
import os, math
from PIL import Image, ImageDraw
import style
from ep38 import rocket, FIRE, OXI

S = style.get("chalk")
im, d = S.thumb_canvas()

# ---- subject (left): a rocket in space with a big flame, stars around
for i in range(22):
    x, y = (i * 137) % 520 + 20, (i * 89) % 680 + 20
    S.circle(d, (x, y), 3, S.DIM, None)
rocket(d, 280, 330, 1.05, 1.0, ang=math.radians(20), flame=1.0, t=0.3, st=S)

# ---- headline (right): 3 heavy lines, one highlighted word
hx = 600
S.text(d, (hx, 120), "Rockets don't", 96, S.TXT, "Bold", "lm")
S.text(d, (hx, 240), "push against", 96, S.TXT, "Bold", "lm")
S.text(d, (hx, 370), "AIR", 140, S.HILITE, "Bold", "lm")
S.line(d, [(hx, 450), (hx + S.textlen(d, "AIR", 140, "Bold"), 454)], S.HILITE, 8)

# ---- one tilted tag, away from the bottom-right corner
tag = Image.new("RGBA", (470, 96), (0, 0, 0, 0))
td = ImageDraw.Draw(tag)
td.rounded_rectangle([4, 4, 466, 92], 22, fill=S.PANEL + (255,), outline=FIRE + (255,), width=6)
td.text((235, 50), "Newton's 3rd law", font=S.font(50, "Bold"), fill=FIRE, anchor="mm")
tag = tag.rotate(-5, expand=True, resample=Image.BICUBIC)
im.paste(tag, (610, 520), tag)

im = S.finish(im)
os.makedirs("thumbs", exist_ok=True)
im.save("thumbs/ep38_thumbnail.jpg", quality=92)
print("thumbs/ep38_thumbnail.jpg", os.path.getsize("thumbs/ep38_thumbnail.jpg"), "bytes")
