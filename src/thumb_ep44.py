"""Thumbnail for Tech 101 ep 44 (chalk): writes thumbs/ep44_thumbnail.jpg (run from src/)."""
import os
from PIL import Image, ImageDraw
import style
from ep44 import cochlea, array_on_spiral, pitch_col, pulse_train, DEV

S = style.get("chalk")
im, d = S.thumb_canvas()

# ---- subject (left): a big pitch-coloured cochlea with the electrode array in it
cochlea(d, 270, 340, 210, 1.0, S, colour=True)
array_on_spiral(d, 270, 340, 210, 1.0, S, ins=0.5, lead_from=(30, 150),
                glow=lambda j: pitch_col((j + 0.5) / 12 * 0.5), dot=10)
pulse_train(d, 40, 640, 470, 44, 10, 26, DEV, 1.0, 8, st=S, width=5)

# ---- headline (right): 3 heavy lines, one highlighted word
hx = 560
S.text(d, (hx, 120), "Not louder.", 96, S.TXT, "Bold", "lm")
S.text(d, (hx, 255), "ELECTRIC", 124, S.HILITE, "Bold", "lm")
S.line(d, [(hx, 335), (hx + S.textlen(d, "ELECTRIC", 124, "Bold"), 339)], S.HILITE, 8)
S.text(d, (hx, 420), "hearing", 96, S.TXT, "Bold", "lm")

# ---- one tilted tag, away from the bottom-right corner
tag = Image.new("RGBA", (470, 96), (0, 0, 0, 0))
td = ImageDraw.Draw(tag)
td.rounded_rectangle([4, 4, 466, 92], 22, fill=S.PANEL + (255,), outline=S.GOOD + (255,), width=6)
td.text((235, 50), "cochlear implant", font=S.font(52, "Bold"), fill=S.GOOD, anchor="mm")
tag = tag.rotate(-5, expand=True, resample=Image.BICUBIC)
im.paste(tag, (580, 520), tag)

im = S.finish(im)
os.makedirs("thumbs", exist_ok=True)
im.save("thumbs/ep44_thumbnail.jpg", quality=92)
print("thumbs/ep44_thumbnail.jpg", os.path.getsize("thumbs/ep44_thumbnail.jpg"), "bytes")
