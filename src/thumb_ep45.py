"""Thumbnail for episode 45 (paper style): writes thumbs/ep45_thumbnail.jpg. Run from src/."""
import os, math
from PIL import Image, ImageDraw
import style
from ep45 import speaker, SOUND, RING, MYTH, WAKE
from ep36 import waves_arcs

S = style.get("paper")
im, d = S.thumb_canvas()

# big subject on the left: a generic smart speaker with its light ring on, sound arriving from the left
d.rounded_rectangle([30, 40, 610, 680], 30, fill=(232, 240, 240))
for r in (90, 150, 210):
    waves_arcs(d, (40, 300), [r], -0.6, 0.6, SOUND, 1.0, 9, st=S)
speaker(d, (360, 410), 330, 1.0, ring=1.0, st=S)
S.pill(d, (360, 110), "always on", 34, SOUND)

# headline on the right, one word highlighted
d.text((650, 70), "IT HEARS", font=S.font(110, "Black"), fill=S.TXT)
d.text((645, 185), "ONE", font=S.font(190, "Black"), fill=S.HILITE)
d.text((650, 390), "WORD", font=S.font(110, "Black"), fill=S.TXT)

# one slightly tilted tag
fs = S.font(42, "Bold")
s = "Not everything"
tw = int(d.textlength(s, font=fs)) + 56
tile = Image.new("RGBA", (tw + 30, 110), (0, 0, 0, 0))
td = ImageDraw.Draw(tile)
td.rounded_rectangle([12, 18, 12 + tw, 96], 22, fill=(90, 70, 50, 70))
td.rounded_rectangle([4, 8, 4 + tw, 86], 22, fill=MYTH + (255,))
td.text((4 + tw / 2, 47), s, font=fs, fill=S.ON_ACCENT + (255,), anchor="mm")
tile = tile.rotate(4, expand=True, resample=Image.BICUBIC)
im.paste(tile, (660, 535), tile)

os.makedirs("thumbs", exist_ok=True)
im.save("thumbs/ep45_thumbnail.jpg", quality=92)
print("thumbs/ep45_thumbnail.jpg", os.path.getsize("thumbs/ep45_thumbnail.jpg"))
