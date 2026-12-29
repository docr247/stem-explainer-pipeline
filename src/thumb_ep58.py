"""Thumbnail for Tech 101 episode 58 (blueprint): how a drone hovers in the wind.
Writes thumbs/ep58_thumbnail.jpg. Run from src/."""
import os, math
from PIL import Image, ImageDraw, ImageFont
import style
from ep58 import side_drone, THRUST, WIND

S = style.get("blueprint")
W, H = 1280, 720
F = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
def font(p, s): return ImageFont.truetype(p, s)

os.makedirs("thumbs", exist_ok=True)
im, d = S.thumb_canvas(W, H)
# big subject: a generic quadcopter leaning into wind, with thrust arrows
side_drone(d, 345, 420, -14, 1.0, 0.3, L=210, thrust=(1.3, 1.3), scale=0.8, tlen=150)
for j, y in enumerate((300, 400, 500, 600)):
    for x in (14,):
        S.arrow(d, (x, y), (x + 60, y), WIND, 6)
d.text((620, 60), "FIGHTING", font=font(F, 116), fill=S.TXT)
d.text((620, 195), "TO STAY", font=font(F, 116), fill=S.TXT)
d.text((620, 330), "STILL", font=font(F, 136), fill=S.HILITE)
tag = Image.new("RGBA", (400, 84), (0, 0, 0, 0)); td = ImageDraw.Draw(tag)
td.rounded_rectangle([2, 2, 396, 80], 14, fill=(20, 35, 60), outline=S.ACCENT, width=5)
td.text((199, 42), "HOW IT HOVERS", font=font(MONO, 40), fill=S.ACCENT, anchor="mm")
tag = tag.rotate(-4, expand=True, resample=Image.BICUBIC)
im.paste(tag, (640, 505), tag)
im.save("thumbs/ep58_thumbnail.jpg", quality=92)
print(os.path.getsize("thumbs/ep58_thumbnail.jpg"))
