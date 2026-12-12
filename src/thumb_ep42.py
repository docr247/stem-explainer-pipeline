"""Thumbnail for episode 42 (paper style): writes thumbs/ep42_thumbnail.jpg. Run from src/."""
import os
from PIL import Image, ImageDraw
import style
from ep42 import earth, satellite, SPACE, IR

S = style.get("paper")
im, d = S.thumb_canvas()

# big subject on the left: half the disc in visible (dark at night), half in infrared, a satellite above
d.rounded_rectangle([30, 40, 610, 680], 30, fill=SPACE)
r = 250
c = (320, 400)
vis = earth("vis", 2 * r, True, sun=0.15)
ir = earth("irc", 2 * r, True).transpose(Image.FLIP_LEFT_RIGHT)
half = Image.new("L", (2 * r, 2 * r), 0)
ImageDraw.Draw(half).rectangle([r, 0, 2 * r, 2 * r], fill=255)
mask = Image.composite(ir.getchannel("A"), Image.new("L", (2 * r, 2 * r), 0), half)
im.paste(vis, (c[0] - r, c[1] - r), vis)
im.paste(ir, (c[0] - r, c[1] - r), mask)
d.line([(c[0], c[1] - r), (c[0], c[1] + r)], fill=S.HILITE, width=5)
satellite(d, (320, 105), 55, 1.0)
S.pill(d, (175, 640), "your eyes", 30, S.DIM)
S.pill(d, (465, 640), "infrared", 30, IR)

# headline on the right, one word highlighted
d.text((650, 70), "CLOUDS", font=S.font(110, "Black"), fill=S.TXT)
d.text((640, 185), "IN THE", font=S.font(110, "Black"), fill=S.TXT)
d.text((640, 300), "DARK", font=S.font(190, "Black"), fill=S.HILITE)

# one slightly tilted tag
fs = S.font(42, "Bold")
s = "They see heat"
tw = int(d.textlength(s, font=fs)) + 56
tile = Image.new("RGBA", (tw + 30, 110), (0, 0, 0, 0))
td = ImageDraw.Draw(tile)
td.rounded_rectangle([12, 18, 12 + tw, 96], 22, fill=(90, 70, 50, 70))
td.rounded_rectangle([4, 8, 4 + tw, 86], 22, fill=IR + (255,))
td.text((4 + tw / 2, 47), s, font=fs, fill=S.ON_ACCENT + (255,), anchor="mm")
tile = tile.rotate(4, expand=True, resample=Image.BICUBIC)
im.paste(tile, (670, 530), tile)

os.makedirs("thumbs", exist_ok=True)
im.save("thumbs/ep42_thumbnail.jpg", quality=92)
print("thumbs/ep42_thumbnail.jpg", os.path.getsize("thumbs/ep42_thumbnail.jpg"))
