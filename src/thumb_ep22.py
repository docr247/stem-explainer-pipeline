"""Thumbnail for Tech 101 episode 22 (blueprint): your camera can't see colour."""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import style

S = style.get("blueprint")
W, H = 1280, 720
F = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
def font(p, s): return ImageFont.truetype(p, s)
RC, GC, BC = (255, 96, 96), (90, 230, 140), (90, 150, 255)

def tracked(d, xy, s, f, fill, track):
    x, y = xy
    for ch in s:
        d.text((x, y), ch, font=f, fill=fill)
        x += d.textlength(ch, font=f) + track

os.makedirs("thumbs", exist_ok=True)
im, d = S.thumb_canvas(W, H)

# glow behind the sensor
g = Image.new("RGB", im.size, (0, 0, 0))
ImageDraw.Draw(g).rounded_rectangle((70, 120, 540, 590), 40, fill=(30, 60, 90))
g = g.filter(ImageFilter.GaussianBlur(40))
im = Image.fromarray(np.clip(np.asarray(im, int) + np.asarray(g, int), 0, 255).astype("uint8"))
d = ImageDraw.Draw(im)

# a sensor: left half grey (colour-blind pixels), right half the colour filter mosaic
x0, y0, cs, n = 90, 140, 75, 6
d.rounded_rectangle((x0 - 20, y0 - 20, x0 + n * cs + 20, y0 + n * cs + 20), 18, fill=S.PANEL, outline=S.LINE, width=4)
for r in range(n):
    for c in range(n):
        if c < 3:
            gv = 70 + ((r * 3 + c * 5) % 7) * 22
            col = (gv, gv, gv)
        else:
            col = (RC, GC)[c % 2] if r % 2 == 0 else (GC, BC)[c % 2]
        d.rectangle((x0 + c * cs + 3, y0 + r * cs + 3, x0 + (c + 1) * cs - 3, y0 + (r + 1) * cs - 3), fill=col)
d.line((x0 + 3 * cs, y0 - 34, x0 + 3 * cs, y0 + n * cs + 34), fill=S.HILITE, width=6)

# headline
tracked(d, (620, 120), "YOUR CAMERA", font(F, 82), S.TXT, -3)
tracked(d, (620, 220), "CAN'T SEE", font(F, 82), S.TXT, -3)
tracked(d, (620, 320), "COLOUR", font(F, 110), S.HILITE, -4)

# tilted tag
tag = Image.new("RGBA", (440, 84), (0, 0, 0, 0))
td = ImageDraw.Draw(tag)
td.rounded_rectangle([2, 2, 436, 80], 14, fill=(10, 30, 44), outline=S.ACCENT, width=5)
td.text((219, 42), "HOW SENSORS WORK", font=font(MONO, 32), fill=S.ACCENT, anchor="mm")
tag = tag.rotate(4, expand=True, resample=Image.BICUBIC)
im.paste(tag, (630, 470), tag)

im.save("thumbs/ep22_thumbnail.jpg", quality=92)
print("thumbs/ep22_thumbnail.jpg", os.path.getsize("thumbs/ep22_thumbnail.jpg"))
