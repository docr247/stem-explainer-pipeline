"""Thumbnail for episode 48 (paper style): writes thumbs/ep48_thumbnail.jpg. Run from src/."""
import os
from PIL import Image, ImageDraw
import style
from ep48 import cabin, CRASH, FIRE

S = style.get("paper")
im, d = S.thumb_canvas()

# big subject on the left: a driver meeting a freshly inflated airbag
d.rounded_rectangle([30, 40, 640, 680], 30, fill=(238, 232, 244))
cabin(d, 40, 150, 0.84, 1.0, lean=0.35, bag=1.0, tension=1.0, st=S)
S.pill(d, (335, 100), "about 50 ms", 36, FIRE)

# headline on the right, one word highlighted
d.text((680, 70), "FULL", font=S.font(120, "Black"), fill=S.TXT)
d.text((680, 200), "BEFORE YOU", font=S.font(92, "Black"), fill=S.TXT)
d.text((675, 300), "BLINK", font=S.font(170, "Black"), fill=S.HILITE)

# one slightly tilted tag
fs = S.font(42, "Bold")
s = "How airbags know"
tw = int(d.textlength(s, font=fs)) + 56
tile = Image.new("RGBA", (tw + 30, 110), (0, 0, 0, 0))
td = ImageDraw.Draw(tile)
td.rounded_rectangle([12, 18, 12 + tw, 96], 22, fill=(90, 70, 50, 70))
td.rounded_rectangle([4, 8, 4 + tw, 86], 22, fill=CRASH + (255,))
td.text((4 + tw / 2, 47), s, font=fs, fill=S.ON_ACCENT + (255,), anchor="mm")
tile = tile.rotate(4, expand=True, resample=Image.BICUBIC)
im.paste(tile, (690, 520), tile)

os.makedirs("thumbs", exist_ok=True)
im.save("thumbs/ep48_thumbnail.jpg", quality=92)
print("thumbs/ep48_thumbnail.jpg", os.path.getsize("thumbs/ep48_thumbnail.jpg"))
