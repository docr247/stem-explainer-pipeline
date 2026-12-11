"""Thumbnail for Tech 101 ep 41 (chalk): writes thumbs/ep41_thumbnail.jpg (run from src/)."""
import os, math
from PIL import Image, ImageDraw
import style
from ep41 import cpu_chip, ram_stick, dotted, packet, RAMC, CORE

S = style.get("chalk")
im, d = S.thumb_canvas()

# ---- subject (left): a chip, a far-away memory stick, a long dotted trip
cpu_chip(d, 190, 230, 1.0, 1.0, "CPU", st=S)
ram_stick(d, 60, 520, 440, 130, 1.0, st=S, label="")
dotted(d, [(320, 230), (480, 230), (480, 500)], S.HILITE, 1.0, width=6, st=S)
packet(d, 480, 400, RAMC, 1.0, r=18, st=S)
S.text(d, (280, 690), "320 ticks...", 44, S.HILITE, "Bold", "mm")

# ---- headline (right): 3 heavy lines, one highlighted word
hx = 580
S.text(d, (hx, 120), "Your RAM is", 92, S.TXT, "Bold", "lm")
S.text(d, (hx, 255), "too SLOW", 120, S.HILITE, "Bold", "lm")
S.line(d, [(hx, 335), (hx + S.textlen(d, "too SLOW", 120, "Bold"), 339)], S.HILITE, 8)
S.text(d, (hx, 420), "for your CPU", 80, S.TXT, "Bold", "lm")

# ---- one tilted tag, away from the bottom-right corner
tag = Image.new("RGBA", (380, 96), (0, 0, 0, 0))
td = ImageDraw.Draw(tag)
td.rounded_rectangle([4, 4, 376, 92], 22, fill=S.PANEL + (255,), outline=S.GOOD + (255,), width=6)
td.text((190, 50), "CPU cache", font=S.font(54, "Bold"), fill=S.GOOD, anchor="mm")
tag = tag.rotate(-5, expand=True, resample=Image.BICUBIC)
im.paste(tag, (600, 520), tag)

im = S.finish(im)
os.makedirs("thumbs", exist_ok=True)
im.save("thumbs/ep41_thumbnail.jpg", quality=92)
print("thumbs/ep41_thumbnail.jpg", os.path.getsize("thumbs/ep41_thumbnail.jpg"), "bytes")
