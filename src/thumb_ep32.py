"""Thumbnail for Tech 101 ep 32 (chalk): writes thumbs/ep32_thumbnail.jpg (run from src/)."""
import os
from PIL import Image, ImageDraw
import style
from ep32 import face, face_dots, IR, SKIN

S = style.get("chalk")
im, d = S.thumb_canvas()

# ---- subject (left): a face covered in infrared dots, coloured by depth on one half
face(d, 300, 370, 1.95, S.TXT, 1.0, fill=SKIN)
face_dots(d, 300, 370, 1.95, 1.0, step=0.09, r=7)

# ---- headline (right): 3 heavy lines, one highlighted word
hx = 640
S.text(d, (hx, 140), "Your phone", 92, S.TXT, "Bold", "lm")
S.text(d, (hx, 255), "sees you", 92, S.TXT, "Bold", "lm")
S.text(d, (hx, 400), "in 3D", 170, S.HILITE, "Bold", "lm")
S.line(d, [(hx, 490), (hx + S.textlen(d, "in 3D", 170, "Bold"), 494)], S.HILITE, 8)

# ---- one tilted tag, away from the bottom-right corner
tag = Image.new("RGBA", (440, 96), (0, 0, 0, 0))
td = ImageDraw.Draw(tag)
td.rounded_rectangle([4, 4, 436, 92], 22, fill=S.PANEL + (255,), outline=IR + (255,), width=6)
td.text((220, 50), "invisible IR dots", font=S.font(48, "Bold"), fill=IR, anchor="mm")
tag = tag.rotate(-5, expand=True, resample=Image.BICUBIC)
im.paste(tag, (650, 540), tag)

im = S.finish(im)
os.makedirs("thumbs", exist_ok=True)
im.save("thumbs/ep32_thumbnail.jpg", quality=92)
print("thumbs/ep32_thumbnail.jpg", os.path.getsize("thumbs/ep32_thumbnail.jpg"), "bytes")
