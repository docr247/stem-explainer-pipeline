"""Thumbnail for episode 60 (paper style): writes thumbs/ep60_thumbnail.jpg. Run from src/."""
import os, math
from PIL import Image, ImageDraw
import style
from ep60 import door_front, person, arcs, WAVE, ECHO, DARK

S = style.get("paper")
im, d = S.thumb_canvas()

# big subject on the left: a sliding door opening, radar waves reaching a walker
d.rounded_rectangle([30, 40, 650, 680], 30, fill=S.PANEL)
door_front(d, 340, 640, 230, 420, 0.55, 1.0)
arcs(d, (340, 250), [70, 130, 190, 250], math.radians(100), math.radians(160), WAVE, 1.0, 8)
person(d, (200, 640), 0.95, 1.0, phase=0.9)
d.text((560, 140), "?", font=S.font(170, "Black"), fill=S.HILITE, anchor="mm")

# headline on the right, one phrase highlighted
d.text((690, 50), "THE DOOR", font=S.font(92, "Black"), fill=S.TXT)
d.text((690, 160), "CAN'T", font=S.font(92, "Black"), fill=S.TXT)
d.text((684, 262), "SEE YOU", font=S.font(132, "Black"), fill=S.HILITE)

# one slightly tilted tag
fs = S.font(38, "Bold")
s = "How auto doors really work"
tw = int(d.textlength(s, font=fs)) + 56
tile = Image.new("RGBA", (tw + 30, 110), (0, 0, 0, 0))
td = ImageDraw.Draw(tile)
td.rounded_rectangle([12, 18, 12 + tw, 96], 22, fill=(90, 70, 50, 70))
td.rounded_rectangle([4, 8, 4 + tw, 86], 22, fill=S.ACCENT + (255,))
td.text((4 + tw / 2, 47), s, font=fs, fill=S.ON_ACCENT + (255,), anchor="mm")
tile = tile.rotate(4, expand=True, resample=Image.BICUBIC)
im.paste(tile, (680, 450), tile)

os.makedirs("thumbs", exist_ok=True)
im.save("thumbs/ep60_thumbnail.jpg", quality=92)
print("thumbs/ep60_thumbnail.jpg", os.path.getsize("thumbs/ep60_thumbnail.jpg"))
