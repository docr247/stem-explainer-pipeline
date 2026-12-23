"""Thumbnail for Tech 101 episode 52 (blueprint): how a wind turbine turns wind into electricity.
Writes thumbs/ep52_thumbnail.jpg. Run from src/."""
import os, math
from PIL import Image, ImageDraw, ImageFont
import style
from ep52 import turbine_front, foil, BLADE, WIND, LIFT

S = style.get("blueprint")
W, H = 1280, 720
F = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
def font(p, s): return ImageFont.truetype(p, s)

os.makedirs("thumbs", exist_ok=True)
im, d = S.thumb_canvas(W, H)
# big subject: a turbine with a blade cross-section showing lift
for i, y in enumerate((150, 260, 380)):
    d.line([30, y, 140 + (i % 2) * 40, y], fill=WIND, width=6)
turbine_front(d, 330, 300, 250, 0.35, 1.0, ground=760, wmax=34)
foil(d, 150, 640, 210, math.radians(-8), (255, 255, 255))
d.line([140, 632, 140, 540], fill=LIFT, width=10)
d.polygon([(118, 550), (162, 550), (140, 510)], fill=LIFT)
d.text((172, 525), "lift", font=font(F, 40), fill=LIFT)
d.text((640, 80), "THE", font=font(F, 112), fill=S.TXT)
d.text((640, 205), "BLADES ARE", font=font(F, 92), fill=S.TXT)
d.text((640, 320), "WINGS", font=font(F, 150), fill=S.HILITE)
tag = Image.new("RGBA", (420, 84), (0, 0, 0, 0)); td = ImageDraw.Draw(tag)
td.rounded_rectangle([2, 2, 416, 80], 14, fill=(18, 40, 52), outline=S.ACCENT, width=5)
td.text((209, 42), "NOT SAILS", font=font(MONO, 46), fill=S.ACCENT, anchor="mm")
tag = tag.rotate(-4, expand=True, resample=Image.BICUBIC)
im.paste(tag, (650, 505), tag)
im.save("thumbs/ep52_thumbnail.jpg", quality=92)
print(os.path.getsize("thumbs/ep52_thumbnail.jpg"))
