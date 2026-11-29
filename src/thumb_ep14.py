"""Thumbnail for Tech 101 ep 14 (chalk): writes thumbs/ep14_thumbnail.jpg (run from src/)."""
import os, math
from PIL import Image, ImageDraw
import style
from ep14 import hand, electrode, plot, emg_vals

S = style.get("chalk")
im, d = S.thumb_canvas()

# ---- subject (left): forearm with two electrodes, a big prosthetic hand, an EMG burst above
cy = 400
S.line(d, [(-10, cy - 90), (260, cy - 70)], S.LINE, 7)
S.line(d, [(-10, cy + 90), (260, cy + 70)], S.LINE, 7)
S.line(d, [(150, cy - 110), (330, cy - 100), (360, cy - 30), (360, cy + 30), (330, cy + 100), (150, cy + 110)], S.DIM, 6)
electrode(d, 220, cy - 78, S.HILITE, 1, 1.3)
electrode(d, 220, cy + 78, S.HILITE, 1, 1.3)
hand(d, 450, cy, 1.25, S.GOOD, 1, 0.35)
plot(d, 30, 150, 520, 70, emg_vals(180, seed=4), 1, S.HILITE, 5)
S.text(d, (290, 610), "EMG", 70, S.HILITE, "Bold", "mm")

# ---- headline (right): 3 heavy lines, one highlighted word
x0 = 670
S.text(d, (x0, 150), "It doesn't", 100, S.TXT, "Bold", "lm")
S.text(d, (x0, 280), "read your", 100, S.TXT, "Bold", "lm")
S.text(d, (x0, 420), "MIND", 150, S.HILITE, "Bold", "lm")
S.line(d, [(x0, 492), (x0 + S.textlen(d, "MIND", 150, "Bold"), 496)], S.HILITE, 8)

# ---- one tilted tag, away from the bottom-right corner
tag = Image.new("RGBA", (420, 96), (0, 0, 0, 0))
td = ImageDraw.Draw(tag)
td.rounded_rectangle([4, 4, 416, 92], 22, fill=S.PANEL + (255,), outline=S.BAD + (255,), width=6)
td.text((210, 50), "MYTH BUSTED", font=S.font(42, "Bold"), fill=S.BAD, anchor="mm")
tag = tag.rotate(5, expand=True, resample=Image.BICUBIC)
im.paste(tag, (660, 540), tag)

im = S.finish(im)
os.makedirs("thumbs", exist_ok=True)
im.save("thumbs/ep14_thumbnail.jpg", quality=92)
print("thumbs/ep14_thumbnail.jpg", os.path.getsize("thumbs/ep14_thumbnail.jpg"), "bytes")
