"""Thumbnail for episode 24 (paper style): writes thumbs/ep24_thumbnail.jpg. Run from src/."""
import os
from PIL import Image, ImageDraw
import style
from style import mix
from ep24 import bank_card, terminal, field_bubble, FIELD, POWER, MYTH
from ep5 import cross_mark

S = style.get("paper")
im, d = S.thumb_canvas()

# big subject on the left: a terminal's field waking an x-ray card
pc = terminal(d, 60, 150, 290, 1.0, "TAP", S.TXT)
field_bubble(d, pc, 1.0, 4, 80, 45, 0.0)
bank_card(d, (430, 430), 440, 1.0, coil=1.0, chip=1.0, glow=0.8)
cross_mark(d, (620, 300), 64, MYTH, 1.0)

# headline on the right, one word highlighted
d.text((690, 70), "YOUR CARD", font=S.font(96, "Black"), fill=S.TXT)
d.text((690, 180), "HAS NO", font=S.font(96, "Black"), fill=S.TXT)
d.text((682, 280), "BATTERY", font=S.font(128, "Black"), fill=S.HILITE)

# one slightly tilted tag
fs = S.font(42, "Bold")
s = "How tap-to-pay works"
tw = int(d.textlength(s, font=fs)) + 56
tile = Image.new("RGBA", (tw + 30, 110), (0, 0, 0, 0))
td = ImageDraw.Draw(tile)
td.rounded_rectangle([12, 18, 12 + tw, 96], 22, fill=(90, 70, 50, 70))
td.rounded_rectangle([4, 8, 4 + tw, 86], 22, fill=S.ACCENT + (255,))
td.text((4 + tw / 2, 47), s, font=fs, fill=S.ON_ACCENT + (255,), anchor="mm")
tile = tile.rotate(4, expand=True, resample=Image.BICUBIC)
im.paste(tile, (700, 470), tile)

os.makedirs("thumbs", exist_ok=True)
im.save("thumbs/ep24_thumbnail.jpg", quality=92)
print("thumbs/ep24_thumbnail.jpg", os.path.getsize("thumbs/ep24_thumbnail.jpg"))
