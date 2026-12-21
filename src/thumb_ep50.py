"""Thumbnail for Tech 101 ep 50 (chalk): writes thumbs/ep50_thumbnail.jpg (run from src/)."""
import os, math
from PIL import Image, ImageDraw
import style
from style import mix
from ep50 import fork, arc, QZ

S = style.get("chalk")
im, d = S.thumb_canvas()

# ---- subject (left): a big vibrating quartz tuning fork with motion arcs
fork(d, 300, 380, 1.75, 1.0, bend=0.8, width=6)
for sg in (-1, 1):
    for j in range(3):
        arc(d, (300 + sg * 150, 150), 40 + j * 32, 90 - sg * 90 - 38, 90 - sg * 90 + 38, QZ, 1.0, 6)

# ---- headline (right): 3 heavy lines, one highlighted word
hx = 600
S.text(d, (hx, 115), "It counts to", 84, S.TXT, "Bold", "lm")
S.text(d, (hx, 255), "32,768", 150, S.HILITE, "Bold", "lm")
S.line(d, [(hx, 345), (hx + S.textlen(d, "32,768", 150, "Bold"), 349)], S.HILITE, 8)
S.text(d, (hx, 430), "every second", 84, S.TXT, "Bold", "lm")

# ---- one tilted tag, away from the bottom-right corner
tag = Image.new("RGBA", (420, 96), (0, 0, 0, 0))
td = ImageDraw.Draw(tag)
td.rounded_rectangle([4, 4, 416, 92], 22, fill=S.PANEL + (255,), outline=S.GOOD + (255,), width=6)
td.text((210, 50), "quartz watch", font=S.font(54, "Bold"), fill=S.GOOD, anchor="mm")
tag = tag.rotate(-5, expand=True, resample=Image.BICUBIC)
im.paste(tag, (610, 520), tag)

im = S.finish(im)
os.makedirs("thumbs", exist_ok=True)
im.save("thumbs/ep50_thumbnail.jpg", quality=92)
print("thumbs/ep50_thumbnail.jpg", os.path.getsize("thumbs/ep50_thumbnail.jpg"), "bytes")
