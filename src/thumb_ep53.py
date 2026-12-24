"""Thumbnail for Tech 101 ep 53 (chalk): writes thumbs/ep53_thumbnail.jpg (run from src/)."""
import os, math
from PIL import Image, ImageDraw
import style
from ep53 import twisted, zap, CA, CB, NZ

S = style.get("chalk")
im, d = S.thumb_canvas()

# ---- subject (left): a big twisted pair, running diagonally, with noise bolts
twisted(d, 40, 540, 400, 70, 2.5, 1.0, width=16, st=S)
for x in (120, 300, 470):
    zap(d, (x + 30, 140), (x, 290), NZ, 1.0, 7, st=S, amp=22)
S.text(d, (290, 580), "A - B", 90, S.GOOD, "Bold", "mm")

# ---- headline (right): 3 heavy lines, one highlighted word
hx = 600
S.text(d, (hx, 115), "Your cable", 92, S.TXT, "Bold", "lm")
S.text(d, (hx, 250), "SUBTRACTS", 106, S.HILITE, "Bold", "lm")
S.line(d, [(hx, 322), (hx + S.textlen(d, "SUBTRACTS", 106, "Bold"), 326)], S.HILITE, 8)
S.text(d, (hx, 410), "the noise", 92, S.TXT, "Bold", "lm")

# ---- one tilted tag, away from the bottom-right corner
tag = Image.new("RGBA", (440, 96), (0, 0, 0, 0))
td = ImageDraw.Draw(tag)
td.rounded_rectangle([4, 4, 436, 92], 22, fill=S.PANEL + (255,), outline=S.ACCENT + (255,), width=6)
td.text((220, 50), "USB + Ethernet", font=S.font(52, "Bold"), fill=S.ACCENT, anchor="mm")
tag = tag.rotate(-5, expand=True, resample=Image.BICUBIC)
im.paste(tag, (610, 500), tag)

im = S.finish(im)
os.makedirs("thumbs", exist_ok=True)
im.save("thumbs/ep53_thumbnail.jpg", quality=92)
print("thumbs/ep53_thumbnail.jpg", os.path.getsize("thumbs/ep53_thumbnail.jpg"), "bytes")
