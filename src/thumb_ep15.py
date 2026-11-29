"""Thumbnail for episode 15 (paper style): writes thumbs/ep15_thumbnail.jpg. Run from src/."""
import os
from PIL import Image, ImageDraw
import style
from ep15 import brain, trace, spike_band, IMPC, NEUC

S = style.get("paper")
im, d = S.thumb_canvas()

# big subject on the left: a cut-out brain with a needle-array implant and a spike trace
brain(d, 330, 330, 1.05, 1.0)
for i in range(8):
    x = 300 + i * 18
    d.line([(x, 150), (x, 200)], fill=IMPC, width=6)
S.box(d, (288, 132, 446, 152), IMPC, None, 6, 0)
S.box(d, (40, 520, 640, 690), S.PANEL, S.LINE, 26, 5)
trace(d, lambda u: spike_band(u, times=[0.12, 0.33, 0.47, 0.7, 0.88], span_ms=110, noise=0.1), 70, 610, 585, 70, IMPC, 1.0, 1.0, 6)

# headline on the right, one word highlighted
d.text((680, 70), "YOUR BRAIN", font=S.font(96, "Black"), fill=S.TXT)
d.text((680, 180), "SPEAKS IN", font=S.font(96, "Black"), fill=S.TXT)
d.text((676, 280), "SPIKES", font=S.font(170, "Black"), fill=S.HILITE)

# one slightly tilted tag
fs = S.font(42, "Bold")
s = "Brain-computer interfaces"
tw = int(d.textlength(s, font=fs)) + 56
tile = Image.new("RGBA", (tw + 30, 110), (0, 0, 0, 0))
td = ImageDraw.Draw(tile)
td.rounded_rectangle([12, 18, 12 + tw, 96], 22, fill=(90, 70, 50, 70))
td.rounded_rectangle([4, 8, 4 + tw, 86], 22, fill=S.ACCENT + (255,))
td.text((4 + tw / 2, 47), s, font=fs, fill=S.ON_ACCENT + (255,), anchor="mm")
tile = tile.rotate(4, expand=True, resample=Image.BICUBIC)
im.paste(tile, (690, 490), tile)

os.makedirs("thumbs", exist_ok=True)
im.save("thumbs/ep15_thumbnail.jpg", quality=92)
print("thumbs/ep15_thumbnail.jpg", os.path.getsize("thumbs/ep15_thumbnail.jpg"))
