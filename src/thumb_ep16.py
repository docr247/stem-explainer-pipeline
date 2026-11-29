from PIL import Image, ImageDraw, ImageFont, ImageFilter
import numpy as np, math

W, H = 1280, 720
BG = (11, 16, 32); GRID = (24, 33, 61)
RED = (255, 96, 96); AMBER = (255, 184, 64); TXT = (242, 245, 252); GREY = (154, 166, 200)
CYAN = (64, 214, 255); PANEL = (22, 30, 54); BLUE = (90, 150, 255); PURPLE = (180, 140, 255); GREEN = (90, 230, 140)
EARTH = (18, 44, 80); EARTH_L = (44, 86, 140); SOLAR = (30, 60, 120)
F = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"

def font(p, s): return ImageFont.truetype(p, s)

def tracked(d, xy, s, f, fill, track):
    x, y = xy
    for ch in s:
        d.text((x, y), ch, font=f, fill=fill)
        x += d.textlength(ch, font=f) + track

def sat(d, x, y, s, col):
    w = 26 * s
    for sg in (-1, 1):
        d.line([x + sg * w * 0.5, y, x + sg * w * 0.85, y], fill=GREY, width=3)
        xa, xb = x + sg * w * 0.85, x + sg * w * 2.3
        d.rectangle([min(xa, xb), y - w * 0.38, max(xa, xb), y + w * 0.38], fill=SOLAR, outline=BLUE, width=2)
    d.rectangle([x - w * 0.5, y - w * 0.5, x + w * 0.5, y + w * 0.5], fill=PANEL, outline=col, width=3)

import os; os.makedirs("thumbs", exist_ok=True)
im = Image.new("RGB", (W, H), BG)
d = ImageDraw.Draw(im)
for x in range(0, W, 40): d.line([x, 0, x, H], fill=GRID, width=1)
for y in range(0, H, 40): d.line([0, y, W, y], fill=GRID, width=1)

# Earth at the bottom left, three distance circles meeting at "you"
cx, cy, r = 320, 1080, 560
d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=EARTH, outline=BLUE, width=5)
for f in (-0.66, -0.33, 0.0):
    y = cy + f * r; hw = r * math.sqrt(1 - f * f)
    d.line([cx - hw, y, cx + hw, y], fill=EARTH_L, width=2)
for f in (0.33, 0.66):
    d.ellipse([cx - r * f, cy - r, cx + r * f, cy + r], outline=EARTH_L, width=2)
P = (320, cy - r)
sats = [((140, 250), CYAN), ((330, 170), PURPLE), ((520, 270), GREEN)]
for (sx, sy), c in sats:
    rr = math.hypot(sx - P[0], sy - P[1])
    d.ellipse([sx - rr, sy - rr, sx + rr, sy + rr], outline=c, width=5)
for (sx, sy), c in sats: sat(d, sx, sy, 1.3, c)
# glowing "you" dot
glow = Image.new("RGB", (W, H), (0, 0, 0))
ImageDraw.Draw(glow).ellipse([P[0] - 60, P[1] - 60, P[0] + 60, P[1] + 60], fill=(120, 80, 10))
glow = glow.filter(ImageFilter.GaussianBlur(28))
im = Image.fromarray(np.clip(np.asarray(im, dtype=int) + np.asarray(glow, dtype=int), 0, 255).astype("uint8"))
d = ImageDraw.Draw(im)
d.ellipse([P[0] - 20, P[1] - 20, P[0] + 20, P[1] + 20], fill=AMBER, outline=TXT, width=3)

tag = Image.new("RGBA", (300, 80), (0, 0, 0, 0))
td = ImageDraw.Draw(tag)
td.rounded_rectangle([2, 2, 296, 76], 14, fill=(26, 22, 8), outline=AMBER, width=5)
td.text((149, 40), "1 µs = 300 m", font=font(MONO, 34), fill=AMBER, anchor="mm")
tag = tag.rotate(-4, expand=True, resample=Image.BICUBIC)
im.paste(tag, (440, 600), tag)

d = ImageDraw.Draw(im)
tracked(d, (650, 105), "GPS SATELLITES", font(F, 58), GREY, -2)
tracked(d, (646, 180), "DON'T KNOW", font(F, 86), AMBER, -4)
tracked(d, (650, 310), "WHERE YOU ARE", font(F, 66), TXT, -2)
tracked(d, (650, 395), "SO HOW DOES IT WORK?", font(F, 40), TXT, -1)

im.save("thumbs/ep16_thumbnail.jpg", quality=92)
