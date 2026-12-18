"""Thumbnail for Tech 101 ep 47 (chalk): writes thumbs/ep47_thumbnail.jpg (run from src/)."""
import os
from PIL import Image, ImageDraw
import style
from style import mix
import numpy as np
from ep47 import view, wing, streamlines, pressure_img, lift_arrow, AIR, LIFT

S = style.get("chalk")
im, d = S.thumb_canvas()

# ---- subject (left): a big wing with its computed pressure field, streamlines and a lift arrow
v = view(300, 400, 120)
box = (0, 0, 640, 720)
p = pressure_img(v, box).copy()
a = np.asarray(p.getchannel("A"), np.float32)
xs = np.clip((620 - np.arange(a.shape[1])) / 160, 0, 1)        # feather the right edge into the board
p.putalpha(Image.fromarray((a * xs[None, :]).astype("uint8")))
im.paste(p, (0, 0), p)
streamlines(d, v, 0.8, (0, 0, 560, 720), col=mix(S.BG, AIR, 0.7), width=3, offs=(-1.5, -0.9, -0.4, 0.4, 0.9, 1.5, 2.1))
wing(d, v, 1.0, width=6)
lift_arrow(d, v(-0.4, 0.35), 230, 1.0, label="", width=12)

# ---- headline (right): 3 heavy lines, one highlighted word
hx = 640
S.text(d, (hx, 120), "You were", 96, S.TXT, "Bold", "lm")
S.text(d, (hx, 240), "taught it", 96, S.TXT, "Bold", "lm")
S.text(d, (hx, 375), "WRONG", 140, S.HILITE, "Bold", "lm")
S.line(d, [(hx, 460), (hx + S.textlen(d, "WRONG", 140, "Bold"), 464)], S.HILITE, 8)

# ---- one tilted tag, away from the bottom-right corner
tag = Image.new("RGBA", (440, 96), (0, 0, 0, 0))
td = ImageDraw.Draw(tag)
td.rounded_rectangle([4, 4, 436, 92], 22, fill=S.PANEL + (255,), outline=S.GOOD + (255,), width=6)
td.text((220, 50), "how wings lift", font=S.font(54, "Bold"), fill=S.GOOD, anchor="mm")
tag = tag.rotate(-5, expand=True, resample=Image.BICUBIC)
im.paste(tag, (650, 530), tag)

im = S.finish(im)
os.makedirs("thumbs", exist_ok=True)
im.save("thumbs/ep47_thumbnail.jpg", quality=92)
print("thumbs/ep47_thumbnail.jpg", os.path.getsize("thumbs/ep47_thumbnail.jpg"), "bytes")
