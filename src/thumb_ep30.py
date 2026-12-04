"""Thumbnail for episode 30 (paper style): writes thumbs/ep30_thumbnail.jpg. Run from src/."""
import os, math
from PIL import Image, ImageDraw
import style
from ep30 import View, draw_grid, robot, rays, GRIDS, SCANS, POSES, NP

S = style.get("paper")
im, d = S.thumb_canvas()

# big subject on the left: the occupancy-grid map with the robot and its laser rays
v = View(40, 150, 95)
i = NP - 1
x, y, h = POSES[i]
draw_grid(d, v, GRIDS[i], 1.0)
rays(d, v, x, y, SCANS[i], 1.0, every=5, width=3)
robot(d, v.p(x, y), 34, h, 1.0, spin=0.6)

# headline on the right, one word highlighted
d.text((650, 70), "IT DRAWS", font=S.font(104, "Black"), fill=S.TXT)
d.text((646, 185), "A MAP", font=S.font(130, "Black"), fill=S.HILITE)
d.text((650, 330), "OF YOUR HOME", font=S.font(76, "Black"), fill=S.TXT)

# one slightly tilted tag
fs = S.font(42, "Bold")
s = "Lidar + SLAM"
tw = int(d.textlength(s, font=fs)) + 56
tile = Image.new("RGBA", (tw + 30, 110), (0, 0, 0, 0))
td = ImageDraw.Draw(tile)
td.rounded_rectangle([12, 18, 12 + tw, 96], 22, fill=(90, 70, 50, 70))
td.rounded_rectangle([4, 8, 4 + tw, 86], 22, fill=S.ACCENT + (255,))
td.text((4 + tw / 2, 47), s, font=fs, fill=S.ON_ACCENT + (255,), anchor="mm")
tile = tile.rotate(4, expand=True, resample=Image.BICUBIC)
im.paste(tile, (680, 450), tile)

os.makedirs("thumbs", exist_ok=True)
im.save("thumbs/ep30_thumbnail.jpg", quality=92)
print("thumbs/ep30_thumbnail.jpg", os.path.getsize("thumbs/ep30_thumbnail.jpg"))
