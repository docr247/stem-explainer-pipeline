"""Thumbnail for Tech 101 episode 25 (blueprint): sunlight into electricity, nothing moves."""
import os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import style

S = style.get("blueprint")
W, H = 1280, 720
F = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
def font(p, s): return ImageFont.truetype(p, s)

def tracked(d, xy, s, f, fill, track):
    x, y = xy
    for ch in s:
        d.text((x, y), ch, font=f, fill=fill)
        x += d.textlength(ch, font=f) + track

os.makedirs("thumbs", exist_ok=True)
im, d = S.thumb_canvas(W, H)

# warm glow behind the sun, cool glow behind the panel
g = Image.new("RGB", im.size, (0, 0, 0))
gd = ImageDraw.Draw(g)
gd.ellipse((20, 10, 280, 270), fill=(110, 70, 10))
gd.rounded_rectangle((90, 200, 560, 660), 40, fill=(20, 50, 100))
g = g.filter(ImageFilter.GaussianBlur(45))
im = Image.fromarray(np.clip(np.asarray(im, int) + np.asarray(g, int), 0, 255).astype("uint8"))
d = ImageDraw.Draw(im)

# sun
cx, cy, r = 150, 140, 62
for i in range(12):
    a = i * math.pi / 6
    d.line([cx + (r + 14) * math.cos(a), cy + (r + 14) * math.sin(a), cx + (r + 42) * math.cos(a), cy + (r + 42) * math.sin(a)], fill=S.HILITE, width=8)
d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=S.HILITE)

# panel: 4 x 5 cells in perspective-free grid
x0, y0, cs = 150, 260, 92
d.rounded_rectangle((x0 - 14, y0 - 14, x0 + 4 * cs + 10, y0 + 4 * cs + 10), 10, fill=(170, 180, 200))
for j in range(4):
    for i in range(4):
        cx0, cy0 = x0 + i * cs, y0 + j * cs
        d.rectangle((cx0, cy0, cx0 + cs - 6, cy0 + cs - 6), fill=(24, 44, 100))
        for k in range(1, 8):
            yy = cy0 + (cs - 6) * k / 8
            d.line((cx0 + 2, yy, cx0 + cs - 8, yy), fill=(70, 90, 140), width=1)
        for f in (0.33, 0.66):
            d.line((cx0 + (cs - 6) * f, cy0, cx0 + (cs - 6) * f, cy0 + cs - 6), fill=(200, 210, 230), width=3)

# light rays into the panel
def wavy(a, b, amp=8, wl=28, width=5):
    L = math.hypot(b[0] - a[0], b[1] - a[1]); ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
    pts = [(a[0] + ux * s - uy * amp * math.sin(2 * math.pi * s / wl), a[1] + uy * s + ux * amp * math.sin(2 * math.pi * s / wl)) for s in range(0, int(L), 3)]
    d.line(pts, fill=S.HILITE, width=width)
for (a, b) in (((200, 200), (300, 330)), ((230, 180), (420, 300)), ((180, 220), (210, 380))):
    wavy(a, b)

# electrons streaming out of the panel
for i, (ex, ey) in enumerate(((540, 420), (575, 470), (610, 405), (560, 540))):
    d.ellipse((ex - 14, ey - 14, ex + 14, ey + 14), fill=S.ACCENT)
    d.line((ex - 7, ey, ex + 7, ey), fill=S.BG, width=4)

# headline
tracked(d, (650, 110), "SUNLIGHT IN.", font(F, 76), S.TXT, -3)
d.text((650, 205), "POWER OUT.", font=font(F, 76), fill=S.TXT)
tracked(d, (650, 300), "NOTHING MOVES", font(F, 70), S.HILITE, -3)

# tilted tag
tag = Image.new("RGBA", (430, 84), (0, 0, 0, 0))
td = ImageDraw.Draw(tag)
td.rounded_rectangle([2, 2, 426, 80], 14, fill=(10, 30, 44), outline=S.ACCENT, width=5)
td.text((214, 42), "HOW SOLAR WORKS", font=font(MONO, 32), fill=S.ACCENT, anchor="mm")
tag = tag.rotate(4, expand=True, resample=Image.BICUBIC)
im.paste(tag, (660, 450), tag)

im.save("thumbs/ep25_thumbnail.jpg", quality=92)
print("thumbs/ep25_thumbnail.jpg", os.path.getsize("thumbs/ep25_thumbnail.jpg"))
