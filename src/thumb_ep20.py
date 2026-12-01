"""Thumbnail for Tech 101 ep 20 (chalk): writes thumbs/ep20_thumbnail.jpg (run from src/)."""
import os, math
from PIL import Image, ImageDraw
import style
from style import mix

S = style.get("chalk")
im, d = S.thumb_canvas()


def sine(x0, ym, w, amp, cyc, ph, col, width):
    pts = [(x0 + w * i / 80, ym - amp * math.sin(2 * math.pi * cyc * i / 80 + ph)) for i in range(81)]
    S.line(d, pts, col, width)


# ---- subject (left): headphones, with noise + anti-noise = flat line underneath
cx, cy = 300, 230
pts = [(cx + 170 * math.cos(math.radians(a)), cy + 175 * math.sin(math.radians(a))) for a in range(180, 361, 8)]
S.line(d, pts, S.LINE, 10)
for sx in (-1, 1):
    x = cx + sx * 170
    d.rounded_rectangle([x - 48, cy - 50, x + 48, cy + 110], 30, fill=S.PANEL)
    S.line(d, S._rr_points((x - 48, cy - 50, x + 48, cy + 110), 30), S.LINE, 6, closed=True)
sine(60, 430, 480, 40, 2.5, 0, S.BAD, 7)
S.text(d, (300, 492), "+", 50, S.TXT, "Bold", "mm")
sine(60, 560, 480, 40, 2.5, math.pi, S.ACCENT, 7)
S.text(d, (300, 620), "=", 50, S.TXT, "Bold", "mm")
S.line(d, [(60, 670), (540, 670)], S.GOOD, 9)

# ---- headline (right): 3 heavy lines, one highlighted word
hx = 640
S.text(d, (hx, 130), "Erasing", 100, S.TXT, "Bold", "lm")
S.text(d, (hx, 255), "noise with", 100, S.TXT, "Bold", "lm")
S.text(d, (hx, 395), "SOUND", 130, S.HILITE, "Bold", "lm")
S.line(d, [(hx, 468), (hx + S.textlen(d, "SOUND", 130, "Bold"), 472)], S.HILITE, 8)

# ---- one tilted tag, away from the bottom-right corner
tag = Image.new("RGBA", (380, 96), (0, 0, 0, 0))
td = ImageDraw.Draw(tag)
td.rounded_rectangle([4, 4, 376, 92], 22, fill=S.PANEL + (255,), outline=S.ACCENT + (255,), width=6)
td.text((190, 50), "ANTI-NOISE", font=S.font(46, "Bold"), fill=S.ACCENT, anchor="mm")
tag = tag.rotate(5, expand=True, resample=Image.BICUBIC)
im.paste(tag, (650, 540), tag)

im = S.finish(im)
os.makedirs("thumbs", exist_ok=True)
im.save("thumbs/ep20_thumbnail.jpg", quality=92)
print("thumbs/ep20_thumbnail.jpg", os.path.getsize("thumbs/ep20_thumbnail.jpg"), "bytes")
