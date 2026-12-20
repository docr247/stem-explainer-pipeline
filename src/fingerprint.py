"""Procedural, generic fingerprints for Tech 101 episode 49 (no real person's print).
Ridges are the bright parts of cos(phase). Minutiae are placed on purpose as phase defects
(a +/-1 twist in the phase), which is exactly where a ridge ends or splits in a stripe pattern."""
import math
import numpy as np
from PIL import Image

_cache = {}

def field(kind, w, h, period=0.07, defects=(), twist=0.0):
    """Ridge strength 0..1 and fingertip mask 0..1 on a w x h grid. Coordinates: u in [-1, 1] across,
    v in [-1.3, 1.3] down (image y). defects = [(u, v, sign), ...]."""
    v, u = np.mgrid[-1.3:1.3:h * 1j, -1:1:w * 1j]
    if kind == "whorl":
        cx, cy = 0.04, -0.02
        du, dv = u - cx, (v - cy) / 1.28
        r = np.hypot(du, dv); th = np.arctan2(dv, du)
        g = r * (1 + 0.05 * np.sin(2 * th + 0.6)) + period * th / (2 * math.pi)
    elif kind == "loop":
        z = ((u - 0.1) + 1j * (v + 0.15)) * np.exp(1j * math.pi * 0.30)
        g = np.abs(z) * np.cos(np.angle(z) / 2) + 0.4 * np.clip(-(v + 0.15), 0, None) ** 2
    else:  # arch
        g = v + 0.42 * np.exp(-(u / 0.5) ** 2) * np.exp(-((v - 0.15) / 0.8) ** 2)
    ph = 2 * math.pi * g / period + twist
    for (a, b, s) in defects:
        ph = ph + s * np.arctan2(v - b, u - a)
    ridge = np.clip((np.cos(ph) - 0.05) * 2.2 + 0.5, 0, 1)
    m = (u / 0.93) ** 2 + (v / 1.24) ** 2
    mask = np.clip((1 - m) / 0.06, 0, 1)
    return ridge, mask

MINUTIAE = [(-0.42, -0.55, 1), (0.38, -0.35, -1), (-0.55, 0.15, -1), (0.5, 0.35, 1), (-0.15, 0.62, 1),
            (0.22, 0.85, -1), (-0.35, -0.05, 1), (0.6, -0.75, 1), (0.12, -0.8, -1), (-0.62, 0.62, 1)]

def image(kind, w, col, bg=None, period=0.07, defects=None, key=None):
    """RGBA fingerprint image of width w (height 1.3 w). Ridges in col; valleys transparent unless bg."""
    h = int(w * 1.3)
    defects = MINUTIAE if defects is None else defects
    k = (kind, w, col, bg, period, key or len(defects))
    if k in _cache: return _cache[k]
    ridge, mask = field(kind, w, h, period, defects)
    a = (ridge * mask * 255).astype("uint8")
    rgb = np.zeros((h, w, 3), np.uint8) + np.array(col, np.uint8)
    if bg is not None:
        rgb = (np.array(bg)[None, None] * (1 - ridge[..., None]) + np.array(col)[None, None] * ridge[..., None]).astype("uint8")
        a = (mask * 255).astype("uint8")
    im = Image.fromarray(np.dstack([rgb, a]), "RGBA")
    _cache[k] = im
    return im

def to_px(w, u, v):
    """Grid coordinates (u, v) -> pixel position inside an image of width w."""
    h = int(w * 1.3)
    return (u + 1) / 2 * (w - 1), (v + 1.3) / 2.6 * (h - 1)

def paste(d, im, x, y, k=1.0):
    """Paste an RGBA image at (x, y) (top-left) onto the frame behind ImageDraw d, faded by k."""
    if k <= 0.01: return
    if k < 0.99:
        r, g, b, a = im.split()
        a = a.point(lambda p: int(p * k))
        im = Image.merge("RGBA", (r, g, b, a))
    d._image.paste(im, (int(x), int(y)), im)
