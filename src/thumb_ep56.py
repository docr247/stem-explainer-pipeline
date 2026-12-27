"""Thumbnail for Tech 101 ep 56 (chalk): writes thumbs/ep56_thumbnail.jpg (run from src/)."""
import os, math
from PIL import Image, ImageDraw
import style
from ep56 import scanner_front, head_img, pulse_wave, RF

S = style.get("chalk")
im, d = S.thumb_canvas()

# ---- subject (left): a generic scanner with a head slice in the tunnel, radio waves coming out
scanner_front(d, 290, 320, 0.82, 1.0, table=False)
h = head_img("T1", 260)
m = Image.new("L", h.size, 0)
ImageDraw.Draw(m).ellipse([22, 14, 238, 246], fill=255)
im.paste(h, (160, 190), m)
pulse_wave(d, 40, 640, 500, 28, 6, 1.0, RF, 0.0, env=False, width=6)

# ---- headline (right): 3 heavy lines, one highlighted word
hx = 620
S.text(d, (hx, 115), "MRI", 104, S.TXT, "Bold", "lm")
S.text(d, (hx, 250), "LISTENS", 112, S.HILITE, "Bold", "lm")
S.line(d, [(hx, 312), (hx + S.textlen(d, "LISTENS", 112, "Bold"), 316)], S.HILITE, 8)
S.text(d, (hx, 410), "to your water", 84, S.TXT, "Bold", "lm")

# ---- one tilted tag, away from the bottom-right corner
tag = Image.new("RGBA", (380, 96), (0, 0, 0, 0))
td = ImageDraw.Draw(tag)
td.rounded_rectangle([4, 4, 376, 92], 22, fill=S.PANEL + (255,), outline=S.ACCENT + (255,), width=6)
td.text((190, 50), "No X-rays!", font=S.font(54, "Bold"), fill=S.ACCENT, anchor="mm")
tag = tag.rotate(-5, expand=True, resample=Image.BICUBIC)
im.paste(tag, (630, 500), tag)

im = S.finish(im)
os.makedirs("thumbs", exist_ok=True)
im.save("thumbs/ep56_thumbnail.jpg", quality=92)
print("thumbs/ep56_thumbnail.jpg", os.path.getsize("thumbs/ep56_thumbnail.jpg"), "bytes")
