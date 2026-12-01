"""Thumbnail for episode 21 (paper style): writes thumbs/ep21_thumbnail.jpg. Run from src/."""
import os
from PIL import Image, ImageDraw
import style
from style import mix
from ep21 import bubble, token, TOK, PROB, NUM, SOFT

S = style.get("paper")
im, d = S.thumb_canvas()

# big subject on the left: a chat bubble with the next-word guesses
bubble(d, (50, 70, 610, 600), mix(S.PANEL, SOFT, 0.3), 1.0, side="left")
x = 90
for wd in ("The", "cat", "sat"):
    x = token(d, x, 150, wd, TOK, 1.0, 50) + 12
x = 90
for wd in ("on", "the"):
    x = token(d, x, 250, wd, TOK, 1.0, 50) + 12
S.box(d, (x, 250 - 42, x + 150, 250 + 42), mix(S.PANEL, PROB, 0.3), None, 16, 0, 1.0, shadow=False)
S.text(d, (x + 75, 250), "?", 64, PROB, "Bold", "mm")
for i, (wd, fr, col) in enumerate((("mat", 0.41, PROB), ("floor", 0.18, NUM), ("sofa", 0.12, NUM))):
    y = 360 + i * 78
    S.text(d, (220, y), wd, 44, S.TXT, "Bold", "rm")
    S.box(d, (240, y - 26, 240 + 700 * fr, y + 26), col, None, 12, 0, 1.0, shadow=False)
    S.text(d, (255 + 700 * fr, y), f"{round(fr * 100)}%", 38, S.TXT, "Bold", "lm")

# headline on the right, one word highlighted
d.text((680, 60), "EVERY WORD", font=S.font(86, "Black"), fill=S.TXT)
d.text((680, 165), "IS A", font=S.font(86, "Black"), fill=S.TXT)
d.text((672, 255), "GUESS", font=S.font(170, "Black"), fill=S.HILITE)

# one slightly tilted tag
fs = S.font(42, "Bold")
s = "How chatbots really work"
tw = int(d.textlength(s, font=fs)) + 56
tile = Image.new("RGBA", (tw + 30, 110), (0, 0, 0, 0))
td = ImageDraw.Draw(tile)
td.rounded_rectangle([12, 18, 12 + tw, 96], 22, fill=(90, 70, 50, 70))
td.rounded_rectangle([4, 8, 4 + tw, 86], 22, fill=S.ACCENT + (255,))
td.text((4 + tw / 2, 47), s, font=fs, fill=S.ON_ACCENT + (255,), anchor="mm")
tile = tile.rotate(4, expand=True, resample=Image.BICUBIC)
im.paste(tile, (690, 490), tile)

os.makedirs("thumbs", exist_ok=True)
im.save("thumbs/ep21_thumbnail.jpg", quality=92)
print("thumbs/ep21_thumbnail.jpg", os.path.getsize("thumbs/ep21_thumbnail.jpg"))
