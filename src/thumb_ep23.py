"""Thumbnail for Tech 101 ep 23 (chalk): writes thumbs/ep23_thumbnail.jpg (run from src/)."""
import os, math
from PIL import Image, ImageDraw
import style
from style import mix
from ep23 import h2o

S = style.get("chalk")
im, d = S.thumb_canvas()

# ---- subject (left): a microwave oven with a big water molecule glowing inside, waves around it
x0, y0, x1, y1 = 40, 150, 600, 560
d.rounded_rectangle([x0, y0, x1, y1], 24, fill=S.PANEL)
S.line(d, S._rr_points((x0, y0, x1, y1), 24), S.LINE, 7, closed=True)
px = x0 + (x1 - x0) * 0.74
S.line(d, [(px, y0 + 10), (px, y1 - 10)], S.LINE, 5)
win = (x0 + 34, y0 + 50, px - 30, y1 - 50)
d.rounded_rectangle(win, 16, fill=mix(S.PANEL, S.HILITE, 0.22))
S.line(d, S._rr_points(win, 16), S.DIM, 5, closed=True)
d.rounded_rectangle([px + 20, y0 + 40, x1 - 20, y0 + 100], 8, fill=mix(S.BG, (0, 0, 0), 0.25))
S.text(d, ((px + x1) / 2, y0 + 70), "0:30", 40, S.GOOD, "Bold", "mm")
for r in range(3):
    for c in range(2):
        S.circle(d, (px + 45 + c * 55, y0 + 160 + r * 70), 16, None, S.DIM, 4)
cx, cy = (win[0] + win[2]) / 2, (win[1] + win[3]) / 2
for sgn in (-1, 1):
    pts = [(cx + sgn * (150 + 8 * math.sin(i * 0.9)), cy - 100 + i * 11) for i in range(21)]
    S.line(d, pts, S.ACCENT, 5)
h2o(d, (cx, cy + 15), -math.pi / 2, 2.0, 1.0, labels=True)

# ---- headline (right): 3 heavy lines, one highlighted word
hx = 650
S.text(d, (hx, 130), "Microwaves", 96, S.TXT, "Bold", "lm")
S.text(d, (hx, 270), "SHAKE", 140, S.HILITE, "Bold", "lm")
S.line(d, [(hx, 345), (hx + S.textlen(d, "SHAKE", 140, "Bold"), 349)], S.HILITE, 8)
S.text(d, (hx, 430), "your food", 96, S.TXT, "Bold", "lm")

# ---- one tilted tag, away from the bottom-right corner
tag = Image.new("RGBA", (380, 96), (0, 0, 0, 0))
td = ImageDraw.Draw(tag)
td.rounded_rectangle([4, 4, 376, 92], 22, fill=S.PANEL + (255,), outline=S.ACCENT + (255,), width=6)
td.text((190, 50), "2.45 GHz", font=S.font(48, "Bold"), fill=S.ACCENT, anchor="mm")
tag = tag.rotate(5, expand=True, resample=Image.BICUBIC)
im.paste(tag, (650, 540), tag)

im = S.finish(im)
os.makedirs("thumbs", exist_ok=True)
im.save("thumbs/ep23_thumbnail.jpg", quality=92)
print("thumbs/ep23_thumbnail.jpg", os.path.getsize("thumbs/ep23_thumbnail.jpg"), "bytes")
