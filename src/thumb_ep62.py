"""Thumbnail for Tech 101 ep 62 (chalk): writes thumbs/ep62_thumbnail.jpg (run from src/)."""
import os
from PIL import Image, ImageDraw
import style
from ep20 import chalk
from ep62 import heart, lead, conduction, generator, ecg_strip, hp, LEAD, DEV

S = style.get("chalk")
im, d = S.thumb_canvas()

# ---- subject (left): a heart with a pacing lead, the generator above, and a paced beat below
c, s = (270, 380), 210
heart(d, c, s, 1.0, vent=0.6, width=6)
conduction(d, c, s, k_sa=1, k_av=1, k_his=1, k_purk=1)
top = hp(c, s, LEAD[0])
chalk(d, [(470, 60), (380, 70), (top[0] + 10, top[1] - 20), top], DEV, 1.0, 6)
lead(d, c, s, 1.0, width=6)
generator(d, (500, 90), 110, 96, 1.0, label=False)
ecg_strip(d, 40, 680, 520, 60, [(0.15, "n"), (1.35, "v")], 2.0, 1.0, col=S.GOOD, width=5)

# ---- headline (right): 3 heavy lines, one highlighted word
hx = 620
S.text(d, (hx, 120), "It", 92, S.TXT, "Bold", "lm")
S.text(d, (hx + S.textlen(d, "It ", 92, "Bold"), 118), "LISTENS", 104, S.HILITE, "Bold", "lm")
S.line(d, [(hx, 186), (hx + S.textlen(d, "It LISTENS", 100, "Bold"), 190)], S.HILITE, 8)
S.text(d, (hx, 270), "before it", 92, S.TXT, "Bold", "lm")
S.text(d, (hx, 390), "beats", 92, S.TXT, "Bold", "lm")

# ---- one tilted tag, away from the bottom-right corner
tag = Image.new("RGBA", (440, 96), (0, 0, 0, 0))
td = ImageDraw.Draw(tag)
td.rounded_rectangle([4, 4, 436, 92], 22, fill=S.PANEL + (255,), outline=S.ACCENT + (255,), width=6)
td.text((220, 50), "Pacemakers!", font=S.font(54, "Bold"), fill=S.ACCENT, anchor="mm")
tag = tag.rotate(-5, expand=True, resample=Image.BICUBIC)
im.paste(tag, (630, 480), tag)

im = S.finish(im)
os.makedirs("thumbs", exist_ok=True)
im.save("thumbs/ep62_thumbnail.jpg", quality=92)
print("thumbs/ep62_thumbnail.jpg", os.path.getsize("thumbs/ep62_thumbnail.jpg"), "bytes")
