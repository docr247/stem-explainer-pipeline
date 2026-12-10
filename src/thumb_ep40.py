"""Thumbnail for Tech 101 episode 40 (blueprint): induction hobs. Writes thumbs/ep40_thumbnail.jpg. Run from src/."""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import style
from ep40 import halfpan_egg

S = style.get("blueprint")
W, H = 1280, 720
F = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
def font(p, s): return ImageFont.truetype(p, s)

os.makedirs("thumbs", exist_ok=True)
im, d = S.thumb_canvas(W, H)
g = Image.new("RGB", im.size, (0, 0, 0))
ImageDraw.Draw(g).ellipse((60, 160, 480, 600), fill=(130, 40, 14))
g = g.filter(ImageFilter.GaussianBlur(60))
im = Image.fromarray(np.clip(np.asarray(im, int) + np.asarray(g, int), 0, 255).astype("uint8"))
# big subject: half a hot pan, one egg, half cooked
big = im.resize((W * 2, H * 2)); bd = ImageDraw.Draw(big)
halfpan_egg(bd, 720, 770, 1.0, 1.0, 1.0, 2.0)
bd.rectangle([0, 0, 0, 0])
# smooth text sizes on the reduced image
im = big.resize((W, H), Image.LANCZOS); d = ImageDraw.Draw(im)
d.rectangle([570, 90, 1280, 680], fill=S.BG)
for x in range(600, W, 40): d.line([x, 90, x, 680], fill=(24, 33, 61), width=1)
for y in range(120, 680, 40): d.line([570, y, W, y], fill=(24, 33, 61), width=1)
d.text((255, 60), "COOKED", font=font(F, 58), fill=(255, 110, 80), anchor="mm")
d.text((470, 60), "RAW", font=font(F, 58), fill=(140, 220, 220), anchor="mm")
d.text((640, 110), "WHY IS", font=font(F, 108), fill=S.TXT)
d.text((640, 230), "ONE SIDE", font=font(F, 108), fill=S.TXT)
d.text((640, 350), "RAW?", font=font(F, 128), fill=S.HILITE)
tag = Image.new("RGBA", (470, 84), (0, 0, 0, 0)); td = ImageDraw.Draw(tag)
td.rounded_rectangle([2, 2, 466, 80], 14, fill=(30, 20, 50), outline=S.EXTRA, width=5)
td.text((234, 42), "SAME INDUCTION HOB", font=font(MONO, 36), fill=S.EXTRA, anchor="mm")
tag = tag.rotate(3, expand=True, resample=Image.BICUBIC)
im.paste(tag, (640, 530), tag)
im.save("thumbs/ep40_thumbnail.jpg", quality=92)
print(os.path.getsize("thumbs/ep40_thumbnail.jpg"))
