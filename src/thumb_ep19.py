"""Thumbnail for Tech 101 episode 19 (blueprint): what happens after you press Enter."""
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

def glow(im, box, col, blur=30):
    g = Image.new("RGB", im.size, (0, 0, 0))
    ImageDraw.Draw(g).rounded_rectangle(box, 30, fill=col)
    g = g.filter(ImageFilter.GaussianBlur(blur))
    return Image.fromarray(np.clip(np.asarray(im, int) + np.asarray(g, int), 0, 255).astype("uint8"))

os.makedirs("thumbs", exist_ok=True)
im, d = S.thumb_canvas(W, H)

# packet trail from the laptop up to a far server (behind everything)
srv = (470, 90)
for i in range(5):
    u = i / 4
    x = 160 + (390 - 160) * u
    y = 225 - (225 - 175) * u - 30 * math.sin(u * math.pi)
    s = 0.6 + 0.4 * u
    w, h = 44 * s, 30 * s
    d.rectangle([x - w / 2, y - h / 2, x + w / 2, y + h / 2], fill=(20, 60, 80), outline=S.ACCENT, width=3)
    d.line([(x - w / 2, y - h / 2), (x, y + 1), (x + w / 2, y - h / 2)], fill=S.ACCENT, width=2)
for i in range(3):
    y0 = srv[1] - 50 + i * 40
    d.rounded_rectangle([srv[0] - 60, y0, srv[0] + 60, y0 + 32], 6, fill=S.PANEL, outline=S.GOOD, width=3)
    d.ellipse([srv[0] + 34, y0 + 10, srv[0] + 46, y0 + 22], fill=S.GOOD)

# big laptop
lx, ly, lw, lh = 60, 250, 420, 270
d.rounded_rectangle([lx, ly, lx + lw, ly + lh], 18, fill=S.PANEL, outline=S.HILITE, width=6)
d.polygon([(lx - 40, ly + lh + 34), (lx + lw + 40, ly + lh + 34), (lx + lw + 12, ly + lh + 8), (lx - 12, ly + lh + 8)], fill=(90, 74, 40))
d.rounded_rectangle([lx + 24, ly + 24, lx + lw - 24, ly + 76], 12, fill=S.BG, outline=S.LINE, width=3)
d.text((lx + 44, ly + 50), "example.com", font=font(MONO, 32), fill=S.TXT, anchor="lm")
for i in range(3):
    yy = ly + 110 + i * 42
    d.rounded_rectangle([lx + 24, yy, lx + 24 + 300 - 70 * i, yy + 20], 8, fill=(60, 72, 104))
# glowing Enter key
kb = (150, 590, 400, 680)
im = glow(im, kb, (130, 90, 10), 26)
d = ImageDraw.Draw(im)
d.rounded_rectangle(kb, 16, fill=(40, 30, 10), outline=S.HILITE, width=6)
d.text(((kb[0] + kb[2]) / 2, (kb[1] + kb[3]) / 2), "ENTER ⏎", font=font(F, 44), fill=S.HILITE, anchor="mm")

# headline
tracked(d, (600, 120), "WHAT HAPPENS", font(F, 78), S.TXT, -3)
tracked(d, (600, 215), "AFTER YOU", font(F, 78), S.TXT, -3)
tracked(d, (600, 310), "PRESS ENTER?", font(F, 92), S.HILITE, -4)

# tilted tag
tag = Image.new("RGBA", (520, 84), (0, 0, 0, 0))
td = ImageDraw.Draw(tag)
td.rounded_rectangle([2, 2, 516, 80], 14, fill=(10, 30, 44), outline=S.ACCENT, width=5)
td.text((259, 42), "DNS → TCP → TLS → HTTP", font=font(MONO, 32), fill=S.ACCENT, anchor="mm")
tag = tag.rotate(4, expand=True, resample=Image.BICUBIC)
im.paste(tag, (610, 460), tag)

im.save("thumbs/ep19_thumbnail.jpg", quality=92)
print("thumbs/ep19_thumbnail.jpg", os.path.getsize("thumbs/ep19_thumbnail.jpg"))
