"""Thumbnail for episode 57 (paper style): writes thumbs/ep57_thumbnail.jpg. Run from src/."""
import os
from PIL import Image, ImageDraw
import style
from ep57 import padlock, browser_bar, DARK, MYTH, SECRET

S = style.get("paper")
im, d = S.thumb_canvas()

# big subject on the left: a giant padlock with a question mark, above an address bar
d.rounded_rectangle([30, 40, 640, 680], 30, fill=S.PANEL)
padlock(d, (300, 300), 4.6, DARK, 1.0)
d.text((540, 330), "?", font=S.font(220, "Black"), fill=S.HILITE, anchor="mm")
browser_bar(d, 60, 570, 610, "https://...", 1.0, size=40)

# headline on the right, one word highlighted
d.text((680, 50), "THE PADLOCK", font=S.font(76, "Black"), fill=S.TXT)
d.text((680, 150), "DOESN'T MEAN", font=S.font(76, "Black"), fill=S.TXT)
d.text((672, 245), "SAFE", font=S.font(200, "Black"), fill=S.HILITE)

# one slightly tilted tag
fs = S.font(42, "Bold")
s = "How HTTPS really works"
tw = int(d.textlength(s, font=fs)) + 56
tile = Image.new("RGBA", (tw + 30, 110), (0, 0, 0, 0))
td = ImageDraw.Draw(tile)
td.rounded_rectangle([12, 18, 12 + tw, 96], 22, fill=(90, 70, 50, 70))
td.rounded_rectangle([4, 8, 4 + tw, 86], 22, fill=S.ACCENT + (255,))
td.text((4 + tw / 2, 47), s, font=fs, fill=S.ON_ACCENT + (255,), anchor="mm")
tile = tile.rotate(4, expand=True, resample=Image.BICUBIC)
im.paste(tile, (690, 500), tile)

os.makedirs("thumbs", exist_ok=True)
im.save("thumbs/ep57_thumbnail.jpg", quality=92)
print("thumbs/ep57_thumbnail.jpg", os.path.getsize("thumbs/ep57_thumbnail.jpg"))
