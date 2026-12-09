"""Thumbnail for episode 39 (paper style): writes thumbs/ep39_thumbnail.jpg. Run from src/."""
import os, math
from PIL import Image, ImageDraw
import style
from ep36 import waves_arcs
from ep39 import mast, phone, OLD, NEW

S = style.get("paper")
im, d = S.thumb_canvas()

# big subject on the left: two masts, a phone, the link jumping from one to the other
a = mast(d, 120, 640, 420, 1.0)
b = mast(d, 520, 640, 420, 1.0)
waves_arcs(d, a, [60, 95], -math.pi * 0.95, -math.pi * 0.05, OLD, 1.0, 7)
waves_arcs(d, b, [60, 95, 130], -math.pi * 0.95, -math.pi * 0.05, NEW, 1.0, 7)
pc = (320, 520)
S.line(d, [(pc[0] - 20, pc[1] - 70), a], OLD, 8, 0.45)
S.line(d, [(pc[0] + 20, pc[1] - 70), b], NEW, 10, 1.0)
phone(d, pc, 170, 1.0, bars=4, call=True)

# headline on the right, one word highlighted
d.text((650, 80), "YOUR CALL", font=S.font(100, "Black"), fill=S.TXT)
d.text((640, 190), "JUMPS", font=S.font(190, "Black"), fill=S.HILITE)
d.text((650, 390), "TOWERS", font=S.font(100, "Black"), fill=S.TXT)

# one slightly tilted tag
fs = S.font(42, "Bold")
s = "How handover works"
tw = int(d.textlength(s, font=fs)) + 56
tile = Image.new("RGBA", (tw + 30, 110), (0, 0, 0, 0))
td = ImageDraw.Draw(tile)
td.rounded_rectangle([12, 18, 12 + tw, 96], 22, fill=(90, 70, 50, 70))
td.rounded_rectangle([4, 8, 4 + tw, 86], 22, fill=S.ACCENT + (255,))
td.text((4 + tw / 2, 47), s, font=fs, fill=S.ON_ACCENT + (255,), anchor="mm")
tile = tile.rotate(4, expand=True, resample=Image.BICUBIC)
im.paste(tile, (660, 520), tile)

os.makedirs("thumbs", exist_ok=True)
im.save("thumbs/ep39_thumbnail.jpg", quality=92)
print("thumbs/ep39_thumbnail.jpg", os.path.getsize("thumbs/ep39_thumbnail.jpg"))
