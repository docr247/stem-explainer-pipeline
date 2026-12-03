"""Thumbnail for Tech 101 ep 26 (chalk): writes thumbs/ep26_thumbnail.jpg (run from src/)."""
import os
from PIL import Image, ImageDraw
import style
from ep26 import qr, SCRATCH, N

S = style.get("chalk")
im, d = S.thumb_canvas()

# ---- subject (left): the real code with a worn patch (it still decodes), and a big tick
cell = 21
x, y = 70, 100
qr(d, x, y, cell, 1.0, damage=SCRATCH, quiet=1.5)
S.line(d, [(x + 25 * cell - 40, y + 25 * cell + 10), (x + 25 * cell + 10, y + 25 * cell + 60), (x + 25 * cell + 110, y + 25 * cell - 80)], S.GOOD, 14)

# ---- headline (right): 3 heavy lines, one highlighted word
hx = 680
S.text(d, (hx, 140), "Scratched,", 92, S.TXT, "Bold", "lm")
S.text(d, (hx, 280), "STILL", 150, S.HILITE, "Bold", "lm")
S.line(d, [(hx, 360), (hx + S.textlen(d, "STILL", 150, "Bold"), 364)], S.HILITE, 8)
S.text(d, (hx, 445), "scans", 104, S.TXT, "Bold", "lm")

# ---- one tilted tag, away from the bottom-right corner
tag = Image.new("RGBA", (400, 96), (0, 0, 0, 0))
td = ImageDraw.Draw(tag)
td.rounded_rectangle([4, 4, 396, 92], 22, fill=S.PANEL + (255,), outline=S.ACCENT + (255,), width=6)
td.text((200, 50), "~30% fixable", font=S.font(48, "Bold"), fill=S.ACCENT, anchor="mm")
tag = tag.rotate(5, expand=True, resample=Image.BICUBIC)
im.paste(tag, (760, 500), tag)

im = S.finish(im)
os.makedirs("thumbs", exist_ok=True)
im.save("thumbs/ep26_thumbnail.jpg", quality=92)
print("thumbs/ep26_thumbnail.jpg", os.path.getsize("thumbs/ep26_thumbnail.jpg"), "bytes")
