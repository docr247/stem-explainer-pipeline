"""Thumbnail for episode 18 (paper style): writes thumbs/ep18_thumbnail.jpg. Run from src/."""
import os, math
from PIL import Image, ImageDraw
import style
from ep18 import earth, sat, dashed_circle, GRAV, VEL

S = style.get("paper")
im, d = S.thumb_canvas()

# big subject on the left: Earth, an orbit, a satellite with its speed and gravity arrows
c = (320, 380)
earth(d, c, 190, 1.0, air=12)
dashed_circle(d, c, 285, S.LINE, 5, 1.0)
a = -math.pi * 0.25
p = (c[0] + 285 * math.cos(a), c[1] + 285 * math.sin(a))
sat(d, p, 1.0, 1.0, ang=a + math.pi / 2)
tg = (math.cos(a + math.pi / 2), math.sin(a + math.pi / 2))
S.arrow(d, (p[0] + 50 * tg[0], p[1] + 50 * tg[1]), (p[0] + 190 * tg[0], p[1] + 190 * tg[1]), VEL, 12)
S.arrow(d, (p[0] - 50 * math.cos(a), p[1] - 50 * math.sin(a)), (p[0] - 150 * math.cos(a), p[1] - 150 * math.sin(a)), GRAV, 12)

# headline on the right, one word highlighted
d.text((680, 70), "IT NEVER", font=S.font(100, "Black"), fill=S.TXT)
d.text((680, 180), "STOPS", font=S.font(100, "Black"), fill=S.TXT)
d.text((672, 280), "FALLING", font=S.font(150, "Black"), fill=S.HILITE)

# one slightly tilted tag
fs = S.font(42, "Bold")
s = "How orbits really work"
tw = int(d.textlength(s, font=fs)) + 56
tile = Image.new("RGBA", (tw + 30, 110), (0, 0, 0, 0))
td = ImageDraw.Draw(tile)
td.rounded_rectangle([12, 18, 12 + tw, 96], 22, fill=(90, 70, 50, 70))
td.rounded_rectangle([4, 8, 4 + tw, 86], 22, fill=S.ACCENT + (255,))
td.text((4 + tw / 2, 47), s, font=fs, fill=S.ON_ACCENT + (255,), anchor="mm")
tile = tile.rotate(4, expand=True, resample=Image.BICUBIC)
im.paste(tile, (690, 480), tile)

os.makedirs("thumbs", exist_ok=True)
im.save("thumbs/ep18_thumbnail.jpg", quality=92)
print("thumbs/ep18_thumbnail.jpg", os.path.getsize("thumbs/ep18_thumbnail.jpg"))
