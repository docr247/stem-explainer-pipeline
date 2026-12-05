"""Thumbnail for Tech 101 episode 34 (blueprint): ionisation vs photoelectric smoke alarms."""
import os, math, random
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

g = Image.new("RGB", im.size, (0, 0, 0))
gd = ImageDraw.Draw(g)
gd.ellipse((40, 90, 580, 630), fill=(20, 60, 80))
g = g.filter(ImageFilter.GaussianBlur(55))
im = Image.fromarray(np.clip(np.asarray(im, int) + np.asarray(g, int), 0, 255).astype("uint8"))
d = ImageDraw.Draw(im)

# optical chamber seen from below: labyrinth, LED beam, smoke scattering light onto the sensor
cx, cy, R = 310, 370, 230
oct_ = [(cx + (R + 30) * math.cos(math.pi / 8 + i * math.pi / 4), cy + (R + 30) * math.sin(math.pi / 8 + i * math.pi / 4)) for i in range(8)]
d.polygon(oct_, fill=(6, 9, 18), outline=S.LINE)
metal = (120, 136, 176)
for i in range(16):
    a = i * 2 * math.pi / 16
    p0 = (cx + (R + 22) * math.cos(a), cy + (R + 22) * math.sin(a))
    p1 = (cx + (R - 18) * math.cos(a + 0.28), cy + (R - 18) * math.sin(a + 0.28))
    p2 = (p1[0] + 24 * math.cos(a + 1.8), p1[1] + 24 * math.sin(a + 1.8))
    d.line([p0, p1, p2], fill=metal, width=8, joint="curve")
led = (255, 120, 140)
lx, ly = cx - R + 40, cy
tx = cx + R - 40
d.polygon([(lx + 30, ly - 14), (tx, ly - 40), (tx, ly + 40), (lx + 30, ly + 14)], fill=(90, 44, 62))
d.line([lx + 30, ly, tx, ly], fill=led, width=4)
d.rounded_rectangle([lx - 40, ly - 26, lx + 26, ly + 26], 8, fill=led)
d.polygon([(lx + 26, ly - 26), (lx + 44, ly), (lx + 26, ly + 26)], fill=led)
d.rounded_rectangle([tx - 10, ly - 48, tx + 26, ly + 48], 6, fill=(2, 3, 8), outline=S.DIM, width=3)
pa = math.radians(118)
px, py = cx + (R - 50) * math.cos(pa), cy + (R - 50) * math.sin(pa)
rnd = random.Random(5)
for i in range(16):
    x = lx + 60 + rnd.random() * (tx - lx - 120)
    y = ly + rnd.uniform(-55, 55)
    if abs(y - ly) < 30: d.line([x, y, px, py], fill=(200, 100, 120), width=3)
    d.ellipse([x - 15, y - 15, x + 15, y + 15], fill=(150, 152, 166))
d.rounded_rectangle([px - 32, py - 32, px + 32, py + 32], 8, fill=S.ACCENT)

# headline
tracked(d, (610, 105), "RADIATION", font(F, 104), S.TXT, -3)
tracked(d, (610, 225), "VS LIGHT", font(F, 104), S.HILITE, -3)
tracked(d, (614, 350), "INSIDE YOUR SMOKE ALARM", font(F, 44), S.TXT, -1)

# tilted tag
tag = Image.new("RGBA", (440, 84), (0, 0, 0, 0))
td = ImageDraw.Draw(tag)
td.rounded_rectangle([2, 2, 436, 80], 14, fill=(30, 20, 50), outline=S.EXTRA, width=5)
td.text((219, 42), "WHICH IS BETTER?", font=font(MONO, 34), fill=S.EXTRA, anchor="mm")
tag = tag.rotate(4, expand=True, resample=Image.BICUBIC)
im.paste(tag, (640, 440), tag)

im.save("thumbs/ep34_thumbnail.jpg", quality=92)
print("thumbs/ep34_thumbnail.jpg", os.path.getsize("thumbs/ep34_thumbnail.jpg"))
