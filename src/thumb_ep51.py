"""Thumbnail for episode 51 (paper style): writes thumbs/ep51_thumbnail.jpg. Run from src/."""
import os
from PIL import Image, ImageDraw
import style
from ep51 import die, cpu, number_tile, MYTH, PRNG, SEEDC

S = style.get("paper")
im, d = S.thumb_canvas()

# big subject on the left: two dice coming out of a chip, with a "seed" tag
d.rounded_rectangle([30, 40, 640, 680], 30, fill=(232, 238, 248))
cpu(d, (335, 470), 250, 1.0, "CPU", st=S)
die(d, (200, 220), 190, 6, 1.0, st=S)
die(d, (470, 250), 170, 3, 1.0, st=S)
S.pill(d, (335, 640), "seed 7", 34, SEEDC)

# headline on the right, one word highlighted
d.text((680, 60), "RANDOM?", font=S.font(118, "Black"), fill=S.TXT)
d.text((680, 200), "IT'S", font=S.font(110, "Black"), fill=S.TXT)
d.text((675, 300), "FAKE", font=S.font(190, "Black"), fill=S.HILITE)

# one slightly tilted tag
fs = S.font(42, "Bold")
s = "How randomness works"
tw = int(d.textlength(s, font=fs)) + 56
tile = Image.new("RGBA", (tw + 30, 110), (0, 0, 0, 0))
td = ImageDraw.Draw(tile)
td.rounded_rectangle([12, 18, 12 + tw, 96], 22, fill=(90, 70, 50, 70))
td.rounded_rectangle([4, 8, 4 + tw, 86], 22, fill=PRNG + (255,))
td.text((4 + tw / 2, 47), s, font=fs, fill=S.ON_ACCENT + (255,), anchor="mm")
tile = tile.rotate(4, expand=True, resample=Image.BICUBIC)
im.paste(tile, (690, 520), tile)

os.makedirs("thumbs", exist_ok=True)
im.save("thumbs/ep51_thumbnail.jpg", quality=92)
print("thumbs/ep51_thumbnail.jpg", os.path.getsize("thumbs/ep51_thumbnail.jpg"))
