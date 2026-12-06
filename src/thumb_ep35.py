"""Thumbnail for Tech 101 ep 35 (chalk): writes thumbs/ep35_thumbnail.jpg (run from src/)."""
import os
from PIL import Image, ImageDraw
import style
from ep35 import sha, blender, HASHC, SALTC

S = style.get("chalk")
im, d = S.thumb_canvas()

# ---- subject (left): a password going into the one-way blender, hex coming out
S.text(d, (300, 70), "sunshine", 64, S.TXT, "Bold", "mm")
S.arrow(d, (300, 115), (300, 165), S.TXT, 6)
blender(d, 300, 360, 1.0, 0.0, 0.0, st=S, s=1.05, label=None)
S.text(d, (300, 600), sha("sunshine", 10), 44, HASHC, "Bold", "mm", mono=True)
S.arrow(d, (300, 515), (300, 565), HASHC, 6)

# ---- headline (right): 3 heavy lines, one highlighted word
hx = 600
S.text(d, (hx, 120), "Websites", 100, S.TXT, "Bold", "lm")
S.text(d, (hx, 240), "don't know your", 80, S.TXT, "Bold", "lm")
S.text(d, (hx, 370), "PASSWORD", 112, S.HILITE, "Bold", "lm")
S.line(d, [(hx, 440), (hx + S.textlen(d, "PASSWORD", 112, "Bold"), 444)], S.HILITE, 8)

# ---- one tilted tag, away from the bottom-right corner
tag = Image.new("RGBA", (460, 96), (0, 0, 0, 0))
td = ImageDraw.Draw(tag)
td.rounded_rectangle([4, 4, 456, 92], 22, fill=S.PANEL + (255,), outline=SALTC + (255,), width=6)
td.text((230, 50), "hashing + salt", font=S.font(52, "Bold"), fill=SALTC, anchor="mm")
tag = tag.rotate(-5, expand=True, resample=Image.BICUBIC)
im.paste(tag, (610, 520), tag)

im = S.finish(im)
os.makedirs("thumbs", exist_ok=True)
im.save("thumbs/ep35_thumbnail.jpg", quality=92)
print("thumbs/ep35_thumbnail.jpg", os.path.getsize("thumbs/ep35_thumbnail.jpg"), "bytes")
