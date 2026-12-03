"""Thumbnail for episode 27 (paper style): writes thumbs/ep27_thumbnail.jpg. Run from src/."""
import os, math
from PIL import Image, ImageDraw
import style
from style import mix
from ep27 import wafer, beam, SI_D, LIGHT, DARK, OXIDE
from ep15 import poly

S = style.get("paper")
im, d = S.thumb_canvas()

# big subject on the left: UV light through a mask onto a wafer of chips
cx = 330
S.box(d, (cx - 110, 40, cx + 110, 96), DARK, None, 14, 0)
S.text(d, (cx, 68), "UV light", 30, (250, 250, 255), "Bold", "mm")
beam(d, (cx - 100, cx + 100, 96), (cx - 150, cx + 150, 150), LIGHT, 0.45, 1.0)
S.box(d, (cx - 170, 150, cx + 170, 172), mix(S.PANEL, OXIDE, 0.25), None, 5, 0, 1.0, shadow=False)
for j in range(6):
    S.box(d, (cx - 158 + j * 56, 150, cx - 128 + j * 56, 172), DARK, None, 2, 0, 1.0, shadow=False)
beam(d, (cx - 150, cx + 150, 172), (cx - 60, cx + 60, 330), LIGHT, 0.5, 1.0)
wafer(d, (cx, 480), 225, 1.0, n=9,
      colf=lambda i, j, idx: mix(SI_D, LIGHT, 0.75) if idx in (21, 22, 30, 31) else None)

# headline on the right, one word highlighted
d.text((640, 70), "YOUR CHIP", font=S.font(100, "Black"), fill=S.TXT)
d.text((640, 185), "WAS PRINTED", font=S.font(84, "Black"), fill=S.TXT)
d.text((636, 285), "WITH LIGHT", font=S.font(112, "Black"), fill=S.HILITE)

# one slightly tilted tag
fs = S.font(42, "Bold")
s = "How chips are made"
tw = int(d.textlength(s, font=fs)) + 56
tile = Image.new("RGBA", (tw + 30, 110), (0, 0, 0, 0))
td = ImageDraw.Draw(tile)
td.rounded_rectangle([12, 18, 12 + tw, 96], 22, fill=(90, 70, 50, 70))
td.rounded_rectangle([4, 8, 4 + tw, 86], 22, fill=S.ACCENT + (255,))
td.text((4 + tw / 2, 47), s, font=fs, fill=S.ON_ACCENT + (255,), anchor="mm")
tile = tile.rotate(4, expand=True, resample=Image.BICUBIC)
im.paste(tile, (660, 450), tile)

os.makedirs("thumbs", exist_ok=True)
im.save("thumbs/ep27_thumbnail.jpg", quality=92)
print("thumbs/ep27_thumbnail.jpg", os.path.getsize("thumbs/ep27_thumbnail.jpg"))
