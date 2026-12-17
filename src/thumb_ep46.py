"""Thumbnail for Tech 101 episode 46 (blueprint): how a lift stops itself from falling. Writes thumbs/ep46_thumbnail.jpg. Run from src/."""
import os
from PIL import Image, ImageDraw, ImageFont
import style
from ep46 import car, sheave, ropes, RAIL, SAFE, RED, CAR

S = style.get("blueprint")
W, H = 1280, 720
F = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
def font(p, s): return ImageFont.truetype(p, s)

os.makedirs("thumbs", exist_ok=True)
im, d = S.thumb_canvas(W, H)
big = im.resize((W * 2, H * 2)); bd = ImageDraw.Draw(big)
# big subject: a lift car between two guide rails, ropes snapped, green wedges gripping the rails
xa, xb = 150, 1050
for x in (xa, xb):
    bd.rectangle([x - 22, 0, x + 22, H * 2], fill=RAIL)
cx, cy, cw, ch = 600, 820, 760, 640
car(bd, cx, cy, cw, ch, 1.0, CAR)
# snapped rope ends above the car
ropes(bd, (cx, cy - ch / 2 - 30), (cx + 40, cy - ch / 2 - 230), RED, 1.0, 3, 22, 12)
ropes(bd, (cx - 30, 0), (cx - 60, 200), RED, 1.0, 3, 22, 12)
# wedges clamping each rail beside the car
for x in (xa, xb):
    for sg in (-1, 1):
        x_in = x + sg * 24
        bd.polygon([(x_in, cy + ch / 2 - 40), (x_in + sg * 70, cy + ch / 2 - 40), (x_in + sg * 110, cy + ch / 2 + 140), (x_in, cy + ch / 2 + 140)], fill=SAFE, outline=S.TXT)
im = big.resize((W, H), Image.LANCZOS); d = ImageDraw.Draw(im)
d.text((640, 90), "WHAT IF", font=font(F, 108), fill=S.TXT)
d.text((640, 210), "THE ROPES", font=font(F, 100), fill=S.TXT)
d.text((640, 330), "SNAP?", font=font(F, 128), fill=S.HILITE)
tag = Image.new("RGBA", (470, 84), (0, 0, 0, 0)); td = ImageDraw.Draw(tag)
td.rounded_rectangle([2, 2, 466, 80], 14, fill=(20, 45, 35), outline=S.GOOD, width=5)
td.text((234, 42), "IT CATCHES ITSELF", font=font(MONO, 36), fill=S.GOOD, anchor="mm")
tag = tag.rotate(3, expand=True, resample=Image.BICUBIC)
im.paste(tag, (650, 500), tag)
im.save("thumbs/ep46_thumbnail.jpg", quality=92)
print(os.path.getsize("thumbs/ep46_thumbnail.jpg"))
