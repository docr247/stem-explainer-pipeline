"""Thumbnail for episode 54 (paper style): writes thumbs/ep54_thumbnail.jpg. Run from src/."""
import os
import numpy as np
from PIL import Image, ImageDraw
import style
from style import mix
from ep54 import hexmirror, sun, layer_y, HEAT, COLD, SHIELD, SUNC, SKY, ORBIT

S = style.get("paper")
im, d = S.thumb_canvas()

# big subject on the left: gold segmented mirror above a five-layer sunshield, Sun below
d.rounded_rectangle([30, 40, 640, 680], 30, fill=SKY)
rr = np.random.default_rng(4)
for q in range(30):
    x, y = 50 + rr.random() * 570, 60 + rr.random() * 330
    r = 1.5 + rr.random() * 2
    d.ellipse([x - r, y - r, x + r, y + r], fill=(230, 230, 245))
hexmirror(d, (335, 270), 230, 1.0, st=S)
for i in range(5):
    col = mix(mix(HEAT, SHIELD, 0.4), mix(COLD, SHIELD, 0.3), i / 4)
    xs = np.linspace(60, 610, 30)
    S.line(d, [(x, layer_y(i, x, 335, 560, 0.86, 1.4)) for x in xs], col, 9)
sun(d, (110, 660), 70, 1.0)
d.text((560, 440), "−233 °C", font=S.font(34, "Bold"), fill=(200, 215, 255), anchor="mm")

# headline on the right, one word highlighted
d.text((680, 50), "SPACE ISN'T", font=S.font(96, "Black"), fill=S.TXT)
d.text((672, 150), "COLD", font=S.font(200, "Black"), fill=S.HILITE)
d.text((680, 360), "ENOUGH", font=S.font(110, "Black"), fill=S.TXT)

# one slightly tilted tag
fs = S.font(42, "Bold")
s = "How it stays cold"
tw = int(d.textlength(s, font=fs)) + 56
tile = Image.new("RGBA", (tw + 30, 110), (0, 0, 0, 0))
td = ImageDraw.Draw(tile)
td.rounded_rectangle([12, 18, 12 + tw, 96], 22, fill=(90, 70, 50, 70))
td.rounded_rectangle([4, 8, 4 + tw, 86], 22, fill=COLD + (255,))
td.text((4 + tw / 2, 47), s, font=fs, fill=S.ON_ACCENT + (255,), anchor="mm")
tile = tile.rotate(4, expand=True, resample=Image.BICUBIC)
im.paste(tile, (690, 520), tile)

os.makedirs("thumbs", exist_ok=True)
im.save("thumbs/ep54_thumbnail.jpg", quality=92)
print("thumbs/ep54_thumbnail.jpg", os.path.getsize("thumbs/ep54_thumbnail.jpg"))
