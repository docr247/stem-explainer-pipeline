"""Thumbnail for Tech 101 episode 37 (blueprint): heat pumps. Writes thumbs/ep37_thumbnail.jpg. Run from src/."""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import style
from ep37 import outdoor_unit, snow, squiggle, HEAT, COLD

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

# cold blue glow behind the unit, warm glow where the heat goes
g = Image.new("RGB", im.size, (0, 0, 0))
gd = ImageDraw.Draw(g)
gd.ellipse((20, 140, 520, 640), fill=(16, 50, 96))
gd.ellipse((420, 260, 700, 560), fill=(80, 36, 10))
g = g.filter(ImageFilter.GaussianBlur(55))
im = Image.fromarray(np.clip(np.asarray(im, int) + np.asarray(g, int), 0, 255).astype("uint8"))
d = ImageDraw.Draw(im)

# big subject: a frosty outdoor unit in falling snow, pushing heat out to the right
snow(d, 1.3, 1.0, 30, 60, 560, 700, 34, seed=5)
outdoor_unit(d, 70, 240, 440, 320, 1.0, 0.7, frost=1.0)
d.text((290, 160), "−10 °C", font=font(F, 64), fill=COLD, anchor="mm")
squiggle(d, (500, 330), (620, 330), 1.43, 1.0, HEAT, 1, 16, 90, 10)
squiggle(d, (500, 460), (620, 460), 1.43, 1.0, HEAT, 1, 16, 90, 10)

# headline: 3 lines, one highlighted word
tracked(d, (640, 95), "IT DOESN'T", font(F, 100), S.TXT, -3)
tracked(d, (640, 210), "MAKE", font(F, 100), S.TXT, -3)
tracked(d, (978, 210), "HEAT", font(F, 100), S.HILITE, -3)
tracked(d, (644, 335), "HOW HEAT PUMPS REALLY WORK", font(F, 36), S.TXT, -1)

# tilted tag
tag = Image.new("RGBA", (420, 84), (0, 0, 0, 0))
td = ImageDraw.Draw(tag)
td.rounded_rectangle([2, 2, 416, 80], 14, fill=(30, 20, 50), outline=S.EXTRA, width=5)
td.text((209, 42), "3 MYTHS TESTED", font=font(MONO, 36), fill=S.EXTRA, anchor="mm")
tag = tag.rotate(4, expand=True, resample=Image.BICUBIC)
im.paste(tag, (660, 420), tag)

im.save("thumbs/ep37_thumbnail.jpg", quality=92)
print("thumbs/ep37_thumbnail.jpg", os.path.getsize("thumbs/ep37_thumbnail.jpg"))
