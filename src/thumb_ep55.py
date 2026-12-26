"""Thumbnail for Tech 101 episode 55 (blueprint): how a hard disk drive stores data.
Writes thumbs/ep55_thumbnail.jpg. Run from src/."""
import os
from PIL import Image, ImageDraw, ImageFont
import style
from ep55 import platter, arm, head_angle

S = style.get("blueprint")
W, H = 1280, 720
F = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
def font(p, s): return ImageFont.truetype(p, s)

os.makedirs("thumbs", exist_ok=True)
im, d = S.thumb_canvas(W, H)
# big subject: a generic drive platter with its arm, head over the disk
cx, cy, R = 300, 340, 240
platter(d, cx, cy, R, 1.0, 0.7)
px, py, L = cx + R * 1.0, cy + R * 0.82, R * 1.2
arm(d, px, py, L, head_angle(px, py, L, cx, cy, R * 0.62), 1.0)
d.text((610, 70), "IT NEVER", font=font(F, 118), fill=S.TXT)
d.text((610, 205), "TOUCHES", font=font(F, 120), fill=S.HILITE)
d.text((610, 340), "THE DISK", font=font(F, 118), fill=S.TXT)
tag = Image.new("RGBA", (420, 84), (0, 0, 0, 0)); td = ImageDraw.Draw(tag)
td.rounded_rectangle([2, 2, 416, 80], 14, fill=(20, 35, 60), outline=S.ACCENT, width=5)
td.text((209, 42), "3 MYTHS BUSTED", font=font(MONO, 40), fill=S.ACCENT, anchor="mm")
tag = tag.rotate(-4, expand=True, resample=Image.BICUBIC)
im.paste(tag, (630, 500), tag)
im.save("thumbs/ep55_thumbnail.jpg", quality=92)
print(os.path.getsize("thumbs/ep55_thumbnail.jpg"))
