"""Thumbnail for Tech 101 episode 61 (blueprint): how a computer adds two numbers.
Writes thumbs/ep61_thumbnail.jpg. Run from src/."""
import os
from PIL import Image, ImageDraw, ImageFont
import style
from ep61 import half_adder, bit, tx, SUM, CARRY, ONE

S = style.get("blueprint")
W, H = 1280, 720
F = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
def font(p, s): return ImageFont.truetype(p, s)

os.makedirs("thumbs", exist_ok=True)
im, d = S.thumb_canvas(W, H)
# big subject: a half adder adding 1 + 1
sp, cp = half_adder(d, 100, 380, 1, 1, 1.0, 1.0, True)
bit(d, 70, 334, 1, 1.0, 46); bit(d, 70, 426, 1, 1.0, 46)
bit(d, sp[0] + 30, sp[1], 0, 1.0, 54, S.DIM)
bit(d, cp[0] + 30, cp[1], 1, 1.0, 54, CARRY)
d.text((70, 560), "1+1=", font=font(MONO, 96), fill=ONE)
d.text((70 + 4 * 58, 560), "10", font=font(MONO, 96), fill=SUM)
d.text((690, 80), "NO DIGITS.", font=font(F, 92), fill=S.TXT)
d.text((690, 200), "JUST", font=font(F, 100), fill=S.TXT)
d.text((690, 315), "SWITCHES", font=font(F, 98), fill=S.HILITE)
tag = Image.new("RGBA", (420, 84), (0, 0, 0, 0)); td = ImageDraw.Draw(tag)
td.rounded_rectangle([2, 2, 416, 80], 14, fill=(20, 35, 60), outline=S.ACCENT, width=5)
td.text((209, 42), "SO HOW DOES IT ADD?", font=font(MONO, 32), fill=S.ACCENT, anchor="mm")
tag = tag.rotate(-4, expand=True, resample=Image.BICUBIC)
im.paste(tag, (700, 470), tag)
im.save("thumbs/ep61_thumbnail.jpg", quality=92)
print(os.path.getsize("thumbs/ep61_thumbnail.jpg"))
