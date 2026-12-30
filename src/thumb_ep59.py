"""Thumbnail for Tech 101 ep 59 (chalk): writes thumbs/ep59_thumbnail.jpg (run from src/)."""
import os
from PIL import Image, ImageDraw
import style
from ep59 import coil_side, loops, phone_side, pad_side, bolt, COPPER

S = style.get("chalk")
im, d = S.thumb_canvas()

# ---- subject (left): phone lifted above a pad, two coils, field lines between them
pad_side(d, 290, 520, 480, 70, 1.0)
loops(d, 290, 500, 200, 1.0, 1.0, n=3, squash=0.8, width=4)
coil_side(d, 290, 500, 200, 1.0, sign=1, r=11)
coil_side(d, 290, 330, 200, 1.0, sign=0, r=11)
phone_side(d, 60, 240, 460, 70, 1.0)
bolt(d, (290, 140), 70, S.GOOD, 1.0)

# ---- headline (right): 3 heavy lines, one highlighted word
hx = 600
S.text(d, (hx, 120), "NOT really", 92, S.TXT, "Bold", "lm")
S.text(d, (hx, 250), "WIRELESS", 118, S.HILITE, "Bold", "lm")
S.line(d, [(hx, 316), (hx + S.textlen(d, "WIRELESS", 118, "Bold"), 320)], S.HILITE, 8)
S.text(d, (hx, 410), "charging", 92, S.TXT, "Bold", "lm")

# ---- one tilted tag, away from the bottom-right corner
tag = Image.new("RGBA", (400, 96), (0, 0, 0, 0))
td = ImageDraw.Draw(tag)
td.rounded_rectangle([4, 4, 396, 92], 22, fill=S.PANEL + (255,), outline=S.ACCENT + (255,), width=6)
td.text((200, 50), "Just 2 coils!", font=S.font(54, "Bold"), fill=S.ACCENT, anchor="mm")
tag = tag.rotate(-5, expand=True, resample=Image.BICUBIC)
im.paste(tag, (610, 500), tag)

im = S.finish(im)
os.makedirs("thumbs", exist_ok=True)
im.save("thumbs/ep59_thumbnail.jpg", quality=92)
print("thumbs/ep59_thumbnail.jpg", os.path.getsize("thumbs/ep59_thumbnail.jpg"), "bytes")
