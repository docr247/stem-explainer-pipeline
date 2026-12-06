"""Thumbnail for episode 36 (paper style): writes thumbs/ep36_thumbnail.jpg. Run from src/."""
import os, math
from PIL import Image, ImageDraw
import style
from ep36 import speaker_front, waves_arcs, AIR

S = style.get("paper")
im, d = S.thumb_canvas()

# big subject on the left: a speaker driver with sound waves
speaker_front(d, (280, 360), 245, 1.0, wob=0.6)
waves_arcs(d, (280, 360), [268, 300, 332], -0.55, 0.55, AIR, 1.0, 9)

# headline on the right, one word highlighted
d.text((650, 90), "YOUR SPEAKER", font=S.font(76, "Black"), fill=S.TXT)
d.text((650, 180), "IS A", font=S.font(96, "Black"), fill=S.TXT)
d.text((640, 290), "MOTOR", font=S.font(170, "Black"), fill=S.HILITE)

# one slightly tilted tag
fs = S.font(42, "Bold")
s = "How speakers work"
tw = int(d.textlength(s, font=fs)) + 56
tile = Image.new("RGBA", (tw + 30, 110), (0, 0, 0, 0))
td = ImageDraw.Draw(tile)
td.rounded_rectangle([12, 18, 12 + tw, 96], 22, fill=(90, 70, 50, 70))
td.rounded_rectangle([4, 8, 4 + tw, 86], 22, fill=S.ACCENT + (255,))
td.text((4 + tw / 2, 47), s, font=fs, fill=S.ON_ACCENT + (255,), anchor="mm")
tile = tile.rotate(4, expand=True, resample=Image.BICUBIC)
im.paste(tile, (660, 500), tile)

os.makedirs("thumbs", exist_ok=True)
im.save("thumbs/ep36_thumbnail.jpg", quality=92)
print("thumbs/ep36_thumbnail.jpg", os.path.getsize("thumbs/ep36_thumbnail.jpg"))
