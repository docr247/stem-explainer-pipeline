"""Thumbnail for Tech 101 ep 17 (chalk): writes thumbs/ep17_thumbnail.jpg (run from src/)."""
import os, math
from PIL import Image, ImageDraw
import style
from style import mix
from ep17 import li, graphite, oxide, slots

S = style.get("chalk")
im, d = S.thumb_canvas()

# ---- subject (left): a big cell cross-section, graphite packed with lithium, a crossed-out lightning bolt above
x0, y0, x1, y1 = 40, 250, 600, 640
d.rectangle([x0 + 22, y0, x1 - 22, y1], fill=mix(S.BG, S.ACCENT, 0.12))
d.rectangle([x0, y0, x0 + 22, y1], fill=mix(S.BAD, S.HILITE, 0.45))
d.rectangle([x1 - 22, y0, x1, y1], fill=S.LINE)
an = (x0 + 22, y0, 300, y1)
ca = (340, y0, x1 - 22, y1)
graphite(d, an, 1, 5)
oxide(d, ca, 1, 5)
for i in range(10):
    ya = y0 + (y1 - y0) * i / 10
    S.line(d, [(320, ya + 4), (320, ya + (y1 - y0) / 20)], S.TXT, 4)
S.line(d, [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)], S.LINE, 5)
for p in slots(an, 5, 3):
    li(d, p, 1, r=19)
# lightning bolt, crossed out
bx, by = 300, 130
S.line(d, [(bx + 10, by - 80), (bx - 30, by + 5), (bx + 15, by + 5), (bx - 15, by + 85)], S.HILITE, 9)
S.line(d, [(bx - 80, by - 80), (bx + 80, by + 80)], S.BAD, 9)
S.line(d, [(bx + 80, by - 80), (bx - 80, by + 80)], S.BAD, 9)
S.text(d, (320, 680), "Li-ion cell", 44, S.DIM, "Bold", "mm")

# ---- headline (right): 3 heavy lines, one highlighted word
hx = 650
S.text(d, (hx, 140), "What's really", 92, S.TXT, "Bold", "lm")
S.text(d, (hx, 260), "in your", 92, S.TXT, "Bold", "lm")
S.text(d, (hx, 395), "BATTERY?", 112, S.HILITE, "Bold", "lm")
S.line(d, [(hx, 462), (hx + S.textlen(d, "BATTERY?", 112, "Bold"), 466)], S.HILITE, 8)


# ---- one tilted tag, away from the bottom-right corner
tag = Image.new("RGBA", (440, 96), (0, 0, 0, 0))
td = ImageDraw.Draw(tag)
td.rounded_rectangle([4, 4, 436, 92], 22, fill=S.PANEL + (255,), outline=S.ACCENT + (255,), width=6)
td.text((220, 50), "IT STORES LITHIUM", font=S.font(40, "Bold"), fill=S.ACCENT, anchor="mm")
tag = tag.rotate(5, expand=True, resample=Image.BICUBIC)
im.paste(tag, (650, 530), tag)

im = S.finish(im)
os.makedirs("thumbs", exist_ok=True)
im.save("thumbs/ep17_thumbnail.jpg", quality=92)
print("thumbs/ep17_thumbnail.jpg", os.path.getsize("thumbs/ep17_thumbnail.jpg"), "bytes")
