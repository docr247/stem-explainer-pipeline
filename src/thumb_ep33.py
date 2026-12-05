"""Thumbnail for episode 33 (paper style): writes thumbs/ep33_thumbnail.jpg. Run from src/."""
import os
from PIL import Image, ImageDraw
import style
from ep33 import transistor

S = style.get("paper")
im, d = S.thumb_canvas()

# big subject on the left: a flash cell with electrons locked in its floating gate
transistor(d, 320, 230, 600, 1.0, fg=True, ne=12, labels=False)
d.text((320, 170), "trapped!", font=S.font(54, "Black"), fill=S.HILITE, anchor="mm")

# headline on the right, one word highlighted
d.text((660, 70), "YOUR FILES ARE", font=S.font(68, "Black"), fill=S.TXT)
d.text((654, 150), "TRAPPED", font=S.font(130, "Black"), fill=S.HILITE)
d.text((660, 300), "ELECTRONS", font=S.font(96, "Black"), fill=S.TXT)

# one slightly tilted tag
fs = S.font(42, "Bold")
s = "How SSDs remember"
tw = int(d.textlength(s, font=fs)) + 56
tile = Image.new("RGBA", (tw + 30, 110), (0, 0, 0, 0))
td = ImageDraw.Draw(tile)
td.rounded_rectangle([12, 18, 12 + tw, 96], 22, fill=(90, 70, 50, 70))
td.rounded_rectangle([4, 8, 4 + tw, 86], 22, fill=S.ACCENT + (255,))
td.text((4 + tw / 2, 47), s, font=fs, fill=S.ON_ACCENT + (255,), anchor="mm")
tile = tile.rotate(4, expand=True, resample=Image.BICUBIC)
im.paste(tile, (660, 440), tile)

os.makedirs("thumbs", exist_ok=True)
im.save("thumbs/ep33_thumbnail.jpg", quality=92)
print("thumbs/ep33_thumbnail.jpg", os.path.getsize("thumbs/ep33_thumbnail.jpg"))
