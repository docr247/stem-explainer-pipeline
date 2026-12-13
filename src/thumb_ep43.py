"""Thumbnail for Tech 101 episode 43 (blueprint): video streaming. Writes thumbs/ep43_thumbnail.jpg. Run from src/."""
import os
from PIL import Image, ImageDraw, ImageFont
import style
from ep43 import picture, spinner

S = style.get("blueprint")
W, H = 1280, 720
F = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
def font(p, s): return ImageFont.truetype(p, s)

os.makedirs("thumbs", exist_ok=True)
im, d = S.thumb_canvas(W, H)
big = im.resize((W * 2, H * 2)); bd = ImageDraw.Draw(big)
# big subject: one video frame, sharp on the left half, blocky on the right half
x0, y0, pw, ph = 60, 300, 1060, 840
bd.rounded_rectangle([x0 - 24, y0 - 24, x0 + pw + 24, y0 + ph + 24], 28, fill=S.PANEL, outline=S.LINE, width=6)
picture(bd, x0, y0, pw, ph, 1.0, 0, 0, 0.42, True, None)
half = Image.new("RGB", (pw, ph)); hd = ImageDraw.Draw(half)
picture(hd, 0, 0, pw, ph, 1.0, 0, 44, 0.42, True, None)
big.paste(half.crop((pw // 2, 0, pw, ph)), (x0 + pw // 2, y0))
bd.line([x0 + pw // 2, y0, x0 + pw // 2, y0 + ph], fill=S.TXT, width=8)
im = big.resize((W, H), Image.LANCZOS); d = ImageDraw.Draw(im)
for (cx, s, c) in ((175, "1080p", S.GOOD), (440, "480p", S.BLUE)):
    d.rounded_rectangle([cx - 85, 82, cx + 85, 138], 14, fill=(14, 20, 40), outline=c, width=4)
    d.text((cx, 110), s, font=font(F, 40), fill=c, anchor="mm")
d.text((307, 110), "→", font=font(F, 48), fill=S.TXT, anchor="mm")
d.text((640, 110), "WHY IT", font=font(F, 112), fill=S.TXT)
d.text((640, 235), "GOES", font=font(F, 112), fill=S.TXT)
d.text((640, 360), "BLURRY", font=font(F, 120), fill=S.HILITE)
tag = Image.new("RGBA", (380, 84), (0, 0, 0, 0)); td = ImageDraw.Draw(tag)
td.rounded_rectangle([2, 2, 376, 80], 14, fill=(30, 20, 50), outline=S.EXTRA, width=5)
td.text((189, 42), "ON PURPOSE", font=font(MONO, 40), fill=S.EXTRA, anchor="mm")
tag = tag.rotate(3, expand=True, resample=Image.BICUBIC)
im.paste(tag, (660, 520), tag)
im.save("thumbs/ep43_thumbnail.jpg", quality=92)
print(os.path.getsize("thumbs/ep43_thumbnail.jpg"))
