"""Thumbnail for Tech 101 episode 28 (blueprint): your phone feels gravity (accelerometer vs gyroscope)."""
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

def rot(pts, cx, cy, a):
    c, s = math.cos(a), math.sin(a)
    return [(cx + x * c + y * s, cy - x * s + y * c) for x, y in pts]

def rrect(w, h, r, steps=6):
    pts = []
    for (cx, cy, a0) in ((w / 2 - r, -h / 2 + r, -90), (w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180)):
        for i in range(steps + 1):
            a = math.radians(a0 + 90 * i / steps)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts

def arrow(d, a, b, col, width):
    ang = math.atan2(b[1] - a[1], b[0] - a[0]); hl = 16 + width * 1.8
    base = (b[0] - hl * 0.8 * math.cos(ang), b[1] - hl * 0.8 * math.sin(ang))
    d.line([a, base], fill=col, width=width)
    d.polygon([b, (b[0] - hl * math.cos(ang - .45), b[1] - hl * math.sin(ang - .45)), (b[0] - hl * math.cos(ang + .45), b[1] - hl * math.sin(ang + .45))], fill=col)

os.makedirs("thumbs", exist_ok=True)
im, d = S.thumb_canvas(W, H)

g = Image.new("RGB", im.size, (0, 0, 0))
gd = ImageDraw.Draw(g)
gd.ellipse((60, 80, 560, 640), fill=(20, 50, 100))
gd.rectangle((505, 60, 625, 380), fill=(100, 66, 10))
g = g.filter(ImageFilter.GaussianBlur(50))
im = Image.fromarray(np.clip(np.asarray(im, int) + np.asarray(g, int), 0, 255).astype("uint8"))
d = ImageDraw.Draw(im)

# tilted phone
cx, cy, ang = 300, 390, math.radians(28)
body = rot(rrect(250, 470, 34), cx, cy, ang)
d.polygon(body, fill=(30, 40, 70)); d.line(body + [body[0]], fill=S.DIM, width=6)
scr = rot(rrect(210, 390, 14), cx, cy, ang)
d.polygon(scr, fill=(28, 46, 92))
cam = rot([(0, -212)], cx, cy, ang)[0]
d.ellipse((cam[0] - 7, cam[1] - 7, cam[0] + 7, cam[1] + 7), fill=S.DIM)
# phone axes
ex = rot([(220, 0)], cx, cy, ang)[0]; ey = rot([(0, -270)], cx, cy, ang)[0]
arrow(d, (cx, cy), ex, (255, 110, 110), 9)
arrow(d, (cx, cy), ey, (110, 230, 140), 9)
d.ellipse((cx - 22, cy - 22, cx + 22, cy + 22), outline=(110, 160, 255), width=6)
d.ellipse((cx - 7, cy - 7, cx + 7, cy + 7), fill=(110, 160, 255))
# the 1 g reading, straight up
arrow(d, (565, 620), (565, 110), S.HILITE, 14)
d.text((480, 630), "1 g", font=font(MONO, 44), fill=S.HILITE)

# headline
tracked(d, (650, 120), "YOUR PHONE", font(F, 82), S.TXT, -3)
tracked(d, (650, 220), "FEELS", font(F, 82), S.TXT, -3)
tracked(d, (650, 320), "GRAVITY", font(F, 96), S.HILITE, -3)

# tilted tag
tag = Image.new("RGBA", (420, 84), (0, 0, 0, 0))
td = ImageDraw.Draw(tag)
td.rounded_rectangle([2, 2, 416, 80], 14, fill=(10, 30, 44), outline=S.ACCENT, width=5)
td.text((209, 42), "ACCEL vs GYRO", font=font(MONO, 34), fill=S.ACCENT, anchor="mm")
tag = tag.rotate(4, expand=True, resample=Image.BICUBIC)
im.paste(tag, (660, 470), tag)

im.save("thumbs/ep28_thumbnail.jpg", quality=92)
print("thumbs/ep28_thumbnail.jpg", os.path.getsize("thumbs/ep28_thumbnail.jpg"))
