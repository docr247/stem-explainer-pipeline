"""Thumbnail for Tech 101 episode 49 (blueprint): how a phone's fingerprint sensor reads your finger.
Writes thumbs/ep49_thumbnail.jpg. Run from src/."""
import os, math
from PIL import Image, ImageDraw, ImageFont
import style
import fingerprint as fp
from ep49 import minutiae_px, RIDGE, MINU

S = style.get("blueprint")
W, H = 1280, 720
F = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
def font(p, s): return ImageFont.truetype(p, s)

os.makedirs("thumbs", exist_ok=True)
im, d = S.thumb_canvas(W, H)
# big subject: a generated fingerprint, dimmed, with its minutiae lit up as dots
w = 500
x0, y0 = 60, 30
pr = fp.image("whorl", w, RIDGE, key="thumb")
r, g, b, a = pr.split(); a = a.point(lambda p: int(p * 0.55))
pr = Image.merge("RGBA", (r, g, b, a))
im.paste(pr, (x0, y0), pr)
d = ImageDraw.Draw(im)
for (x, y, ang, s) in minutiae_px(w):
    X, Y = x0 + x, y0 + y
    d.ellipse([X - 16, Y - 16, X + 16, Y + 16], fill=MINU)
    d.line([X, Y, X + 46 * math.cos(ang), Y + 46 * math.sin(ang)], fill=MINU, width=7)
d.text((610, 70), "NO PHOTO", font=font(F, 118), fill=S.HILITE)
d.text((610, 205), "OF YOUR", font=font(F, 112), fill=S.TXT)
d.text((610, 335), "FINGER", font=font(F, 126), fill=S.TXT)
tag = Image.new("RGBA", (380, 84), (0, 0, 0, 0)); td = ImageDraw.Draw(tag)
td.rounded_rectangle([2, 2, 376, 80], 14, fill=(20, 45, 35), outline=S.GOOD, width=5)
td.text((189, 42), "JUST DOTS", font=font(MONO, 44), fill=S.GOOD, anchor="mm")
tag = tag.rotate(-4, expand=True, resample=Image.BICUBIC)
im.paste(tag, (630, 500), tag)
im.save("thumbs/ep49_thumbnail.jpg", quality=92)
print(os.path.getsize("thumbs/ep49_thumbnail.jpg"))
