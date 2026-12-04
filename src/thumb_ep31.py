"""Thumbnail for Tech 101 episode 31 (blueprint): your electric car charges when you brake (EV motor + regen)."""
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

def polar(cx, cy, r, a): return (cx + r * math.cos(a), cy - r * math.sin(a))

def arrow_arc(d, cx, cy, r, a0, a1, col, width):
    n = 40
    pts = [polar(cx, cy, r, a0 + (a1 - a0) * i / n) for i in range(n + 1)]
    d.line(pts[:-3], fill=col, width=width, joint="curve")
    b = pts[-1]; a = pts[-4]
    ang = math.atan2(b[1] - a[1], b[0] - a[0]); hl = 22 + width
    d.polygon([b, (b[0] - hl * math.cos(ang - .5), b[1] - hl * math.sin(ang - .5)), (b[0] - hl * math.cos(ang + .5), b[1] - hl * math.sin(ang + .5))], fill=col)

os.makedirs("thumbs", exist_ok=True)
im, d = S.thumb_canvas(W, H)

g = Image.new("RGB", im.size, (0, 0, 0))
gd = ImageDraw.Draw(g)
gd.ellipse((40, 100, 560, 620), fill=(20, 70, 50))
g = g.filter(ImageFilter.GaussianBlur(55))
im = Image.fromarray(np.clip(np.asarray(im, int) + np.asarray(g, int), 0, 255).astype("uint8"))
d = ImageDraw.Draw(im)

# motor cross-section: stator ring with coils, magnet rotor
cx, cy, R, rin = 300, 380, 230, 150
steel = (120, 136, 176)
d.ellipse((cx - R, cy - R, cx + R, cy + R), fill=(38, 48, 78), outline=steel, width=7)
d.ellipse((cx - rin, cy - rin, cx + rin, cy + rin), fill=S.BG, outline=steel, width=5)
cols = [(255, 110, 110), (110, 230, 140), (110, 160, 255)]
for i in range(6):
    a = math.radians(90 + i * 60)
    col = cols[i % 3]
    mx, my = polar(cx, cy, (R + rin) / 2, a)
    for j in range(4):
        u = -36 + j * 24
        p0 = (mx + u * math.cos(a + math.pi / 2) - 18 * math.cos(a), my - u * math.sin(a + math.pi / 2) + 18 * math.sin(a))
        p1 = (mx + u * math.cos(a + math.pi / 2) + 18 * math.cos(a), my - u * math.sin(a + math.pi / 2) - 18 * math.sin(a))
        d.line([p0, p1], fill=col, width=7)
rr = 130
d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=(62, 74, 108), outline=steel, width=4)
rot = math.radians(35)
for col, off, lab in (((255, 96, 96), 0, "N"), ((90, 150, 255), math.pi, "S")):
    a = rot + off
    pts = [polar(cx, cy, rr * 0.93, a + math.radians(s)) for s in range(-55, 56, 5)] + [polar(cx, cy, rr * 0.48, a + math.radians(s)) for s in range(55, -56, -5)]
    d.polygon(pts, fill=col)
    lx, ly = polar(cx, cy, rr * 0.71, a)
    d.text((lx, ly), lab, font=font(F, 40), fill=S.BG, anchor="mm")
d.ellipse((cx - 20, cy - 20, cx + 20, cy + 20), fill=S.DIM)
# green regen arc around the motor
arrow_arc(d, cx, cy, R + 45, math.radians(150), math.radians(30), S.GOOD, 12)

# headline
tracked(d, (620, 110), "YOUR CAR", font(F, 92), S.TXT, -3)
tracked(d, (620, 215), "CHARGES", font(F, 92), S.HILITE, -3)
tracked(d, (620, 320), "WHEN YOU BRAKE", font(F, 58), S.TXT, -2)

# tilted tag
tag = Image.new("RGBA", (440, 84), (0, 0, 0, 0))
td = ImageDraw.Draw(tag)
td.rounded_rectangle([2, 2, 436, 80], 14, fill=(10, 36, 28), outline=S.GOOD, width=5)
td.text((219, 42), "REGEN BRAKING", font=font(MONO, 36), fill=S.GOOD, anchor="mm")
tag = tag.rotate(4, expand=True, resample=Image.BICUBIC)
im.paste(tag, (640, 440), tag)

im.save("thumbs/ep31_thumbnail.jpg", quality=92)
print("thumbs/ep31_thumbnail.jpg", os.path.getsize("thumbs/ep31_thumbnail.jpg"))
