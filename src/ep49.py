"""Tech 101, episode 49: How does a phone's fingerprint sensor read your finger?
(capacitive, optical and ultrasonic sensors, ridges and valleys, matching minutiae,
and why a photo of a fingerprint usually isn't enough)
Style: blueprint. Format: myth-buster (three common beliefs, true or false).
All fingerprints are generated in code (fingerprint.py): generic patterns, nobody's real print."""
import math, sys
import numpy as np
from PIL import Image
import style
from style import clamp, prog, mix
import fingerprint as fp

S = style.get("blueprint")
W, H, FPS = S.W, S.H, S.FPS
VOICE, SPEED, LANG = S.VOICE, S.SPEED, S.LANG
BG, PANEL, LINE, TXT, DIM = S.BG, S.PANEL, S.LINE, S.TXT, S.DIM
CYAN, AMBER, GREEN, RED, PURPLE, BLUE = S.ACCENT, S.HILITE, S.GOOD, S.BAD, S.EXTRA, S.BLUE
F = S.fade

# one colour per idea, the same in every scene
RIDGE = CYAN                 # ridges / the fingerprint itself
MINU = AMBER                 # minutiae (ridge endings and splits)
CHARGE = GREEN               # capacitive: electric charge
LIGHT = (255, 236, 150)      # optical: light
SOUND = PURPLE               # ultrasonic: sound
SECURE = GREEN               # the locked-away template
SKIN = (150, 112, 112)       # finger cross-sections (generic, muted)
SKIN_EDGE = (226, 176, 166)

BASE = 10.0
def tl(t, dur): return t * BASE / max(dur, 1e-6)
def kin(T, a, d=0.5): return prog(T, a, a + d)

# ---------------- drawing helpers ----------------
def dot(d, x, y, r, col, k=1.0):
    if k > 0.01: d.ellipse([x - r, y - r, x + r, y + r], fill=F(col, k))

def ring(d, x, y, r, col, k=1.0, width=4):
    if k > 0.01: d.ellipse([x - r, y - r, x + r, y + r], outline=F(col, k), width=width)

def tx(d, x, y, s, size=30, col=TXT, k=1.0, w="Bold", a="mm", mono=False): S.text(d, (x, y), s, size, col, w, a, mono, k)

def card(d, x0, y0, x1, y1, col, k=1.0): S.box(d, (x0, y0, x1, y1), PANEL, col, 18, 4, k)

def stamp(d, x, y, s, col, k=1.0, size=56):
    if k <= 0.01: return
    f = S.font(size, "Black")
    tw = d.textlength(s, font=f)
    sc = 1 + 0.4 * (1 - clamp(k * 1.5))
    d.rounded_rectangle([x - tw / 2 - 30, y - size * 0.8, x + tw / 2 + 30, y + size * 0.8], 14, outline=F(col, k), width=int(7 * sc))
    tx(d, x, y, s, int(size * sc), col, k, "Black")

def dashed(d, a, b, col, k=1.0, width=3, dash=16):
    if k <= 0.01: return
    L = math.hypot(b[0] - a[0], b[1] - a[1]); n = max(2, int(L / dash))
    for i in range(0, n, 2):
        p, q = i / n, min(1, (i + 1) / n)
        d.line([a[0] + (b[0] - a[0]) * p, a[1] + (b[1] - a[1]) * p, a[0] + (b[0] - a[0]) * q, a[1] + (b[1] - a[1]) * q], fill=F(col, k), width=width)

def axes(d, x0, y0, x1, y1, k=1.0, xl=None, yl=None):
    if k <= 0.01: return
    S.arrow(d, (x0, y1), (x1, y1), DIM, 4, k); S.arrow(d, (x0, y1), (x0, y0), DIM, 4, k)
    if xl: tx(d, x1, y1 + 34, xl, 26, DIM, k, "Medium", "rm")
    if yl: tx(d, x0 + 14, y0 - 6, yl, 26, DIM, k, "Medium", "lm")

def phone(d, cx, cy, w, h, k=1.0, col=TXT, screen=None):
    if k <= 0.01: return
    d.rounded_rectangle([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2], int(w * 0.14), fill=F(PANEL, k), outline=F(col, k), width=5)
    d.rounded_rectangle([cx - w / 2 + 16, cy - h / 2 + 16, cx + w / 2 - 16, cy + h / 2 - 16], int(w * 0.09),
                        fill=F(screen or mix(BG, PANEL, 0.5), k))
    d.rounded_rectangle([cx - w * 0.12, cy - h / 2 + 26, cx + w * 0.12, cy - h / 2 + 38], 6, fill=F(BG, k))

def lock(d, cx, cy, s, col, k=1.0, opened=0.0):
    """Padlock: body centred on (cx, cy); the shackle lifts as opened goes 0 -> 1."""
    if k <= 0.01: return
    up = s * 0.45 * clamp(opened)
    d.arc([cx - s * 0.62, cy - s * 1.25 - up, cx + s * 0.62, cy - s * 0.05 - up], 180, 360, fill=F(col, k), width=max(4, int(s * 0.16)))
    d.line([cx - s * 0.62 + 2, cy - s * 0.65 - up, cx - s * 0.62 + 2, cy - s * 0.25 - up * (1 - clamp(opened))], fill=F(col, k), width=max(4, int(s * 0.16)))
    d.line([cx + s * 0.62 - 2, cy - s * 0.65 - up, cx + s * 0.62 - 2, cy - s * 0.25 - up], fill=F(col, k), width=max(4, int(s * 0.16)))
    d.rounded_rectangle([cx - s * 0.85, cy - s * 0.3, cx + s * 0.85, cy + s * 0.75], int(s * 0.15), fill=F(col, k))
    dot(d, cx, cy + s * 0.15, s * 0.14, BG, k)

def check(d, x, y, s, col, k=1.0, width=8):
    if k > 0.01: d.line([x - s, y, x - s * 0.3, y + s * 0.7, x + s, y - s * 0.8], fill=F(col, k), width=width, joint="curve")

def cross(d, x, y, s, col, k=1.0, width=8):
    if k > 0.01:
        d.line([x - s, y - s, x + s, y + s], fill=F(col, k), width=width)
        d.line([x - s, y + s, x + s, y - s], fill=F(col, k), width=width)

# ---- finger cross-sections (ridges point down, touching the surface at ybase) ----
def valleyness(x, x0, period, phase=0.0):
    c = math.cos(2 * math.pi * (x - x0) / period + phase)
    return clamp(0.5 - 0.5 * c) ** 0.8

def finger_xsec(d, x0, x1, ytop, ybase, amp, period, k=1.0, phase=0.0, col=SKIN, edge=SKIN_EDGE, lift=0.0):
    """Skin seen from the side: a block of skin whose lower surface has ridges (touching y = ybase) and valleys (raised by amp)."""
    if k <= 0.01: return
    pts = [(x, ybase - lift - amp * valleyness(x, x0, period, phase)) for x in np.linspace(x0, x1, 160)]
    d.polygon([(x0, ytop)] + pts + [(x1, ytop)], fill=F(col, k))
    d.line(pts, fill=F(edge, k), width=4, joint="curve")

def ridge_xs(x0, x1, period, phase=0.0):
    out, j = [], -2
    while True:
        x = x0 + (j - phase / (2 * math.pi)) * period
        if x > x1: break
        if x >= x0: out.append(x)
        j += 1
    return out

def fp_low(kind, cols, rows, period, grey=True):
    """Low-resolution fingerprint (one value per sensor pixel) as a numpy array 0..1, rows x cols."""
    ridge, mask = fp.field(kind, cols, rows, period, fp.MINUTIAE)
    return ridge, mask

_pix = {}
def pixel_print(kind, cols, cell, col, period=0.12):
    """Fingerprint rendered as visible square sensor pixels (grey levels mapped BG -> col)."""
    key = (kind, cols, cell, col, period)
    if key in _pix: return _pix[key]
    rows = int(cols * 1.3)
    ridge, mask = fp.field(kind, cols, rows, period, fp.MINUTIAE)
    rgb = (np.array(PANEL)[None, None] * (1 - ridge[..., None]) + np.array(col)[None, None] * ridge[..., None])
    a = (np.clip(mask * 1.4, 0, 1) * 255).astype("uint8")
    im = Image.fromarray(np.dstack([rgb.astype("uint8"), a]), "RGBA").resize((cols * cell, rows * cell), Image.NEAREST)
    # thin grid lines between pixels
    arr = np.array(im)
    arr[::cell, :, :3] = (arr[::cell, :, :3] * 0.6).astype("uint8")
    arr[:, ::cell, :3] = (arr[:, ::cell, :3] * 0.6).astype("uint8")
    im = Image.fromarray(arr, "RGBA")
    _pix[key] = im
    return im

def crop_rows(im, frac):
    """Top `frac` of an image (for 'building up row by row')."""
    h = int(im.height * clamp(frac))
    if h <= 0: return None
    return im.crop((0, 0, im.width, h))

def ridge_dir(kind, u, v, period=0.07):
    """Direction (radians, image coords) along the ridges at grid point (u, v): perpendicular to the phase gradient."""
    e = 0.004
    def ph(a, b):
        r, _ = None, None
        if kind == "whorl":
            du, dv = a - 0.04, (b + 0.02) / 1.28
            rr = math.hypot(du, dv); th = math.atan2(dv, du)
            return rr * (1 + 0.05 * math.sin(2 * th + 0.6))
        return b
    gx = (ph(u + e, v) - ph(u - e, v)) / (2 * e)
    gy = (ph(u, v + e) - ph(u, v - e)) / (2 * e)
    return math.atan2(gx, -gy)

# minutiae of the main (whorl) print, as pixel positions inside a print of width w, plus ridge direction
def minutiae_px(w):
    out = []
    for (a, b, s) in fp.MINUTIAE:
        x, y = fp.to_px(w, a, b)
        out.append((x, y, ridge_dir("whorl", a, b), s))
    return out

# ======================= chapter 0 =======================
def s_hook(d, t, dur):
    T = tl(t, dur)
    k = kin(T, 0.1)
    cx, cy, pw, ph_ = 560, 560, 340, 640
    phone(d, cx, cy, pw, ph_, k)
    sx, sy = cx, cy + 200
    touch = kin(T, 1.2, 0.6)
    ring(d, sx, sy, 46, DIM, k * (1 - touch), 3)
    if touch > 0.01:
        im = fp.image("whorl", 120, RIDGE)
        fp.paste(d, im, sx - 60, sy - 78, touch)
        # scan line sweeping over the print
        sc = kin(T, 1.8, 1.6)
        if 0.02 < sc < 0.98:
            yy = sy - 78 + 156 * sc
            d.line([sx - 70, yy, sx + 70, yy], fill=F(LIGHT, k), width=4)
    op = kin(T, 3.6, 0.5)
    lock(d, cx, cy - 120, 46, GREEN if op > 0.5 else TXT, k, op)
    check(d, cx + 90, cy - 40, 22, GREEN, kin(T, 3.8), 7)
    k2 = kin(T, 1.0)
    tx(d, 1350, 330, "touch", 52, TXT, k2)
    tx(d, 1350, 400, "and it knows it's you", 40, DIM, kin(T, 2.0), "Medium")
    tx(d, 1350, 460, "in a fraction of a second", 40, DIM, kin(T, 3.0), "Medium")
    k3 = kin(T, 5.6)
    card(d, 1000, 560, 1700, 720, AMBER, k3)
    tx(d, 1350, 615, "smaller than your fingertip", 36, TXT, k3, "SemiBold")
    tx(d, 1350, 670, "and it keeps no picture of it", 36, AMBER, kin(T, 6.6))
    S.chrome(d, "", "", "In a fraction of a second, your phone knows it's you. So what is it actually doing?", t, dur)

def s_myths(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "", "Three myths about fingerprint sensors", "True or false? We'll test each one. But first, the finger itself.", t, dur)
    items = [("\"The sensor is", "a tiny camera\""), ("\"Your phone keeps a", "picture of your finger\""), ("\"A photo of your print", "could unlock it\"")]
    for i, (a, b) in enumerate(items):
        kk = kin(T, 0.8 + i * 1.6)
        x = 150 + i * 560
        card(d, x, 290, x + 500, 760, AMBER, kk)
        dot(d, x + 250, 390, 50, AMBER, kk); tx(d, x + 250, 390, str(i + 1), 52, BG, kk, "Black")
        tx(d, x + 250, 520, a, 36, TXT, kk, "SemiBold"); tx(d, x + 250, 570, b, 36, TXT, kk, "SemiBold")
        S.pill(d, (x + 250, 680), "true or false?", 26, DIM, kin(T, 1.4 + i * 1.6))

# ======================= 1: your finger =======================
def s_ridges(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 1 · YOUR FINGER", "Ridges and valleys", "Raised lines of skin are ridges; the grooves between are valleys. Typically about half a millimetre apart.", t, dur)
    k = kin(T, 0.2)
    w = 380
    x0, y0 = 160, 250
    fp.paste(d, fp.image("whorl", w, RIDGE), x0, y0, k)
    # magnifier on a patch of the print, linked to the cross-section
    zx, zy = x0 + 300, y0 + 260
    k2 = kin(T, 1.6)
    ring(d, zx, zy, 48, AMBER, k2, 5)
    S.line(d, [(zx + 48, zy - 10), (880, 380)], mix(BG, AMBER, 0.6), 3, k2)
    S.line(d, [(zx + 44, zy + 22), (880, 700)], mix(BG, AMBER, 0.6), 3, k2)
    # side view of the skin, ridges pointing down to a flat surface
    xa, xb, base, per = 900, 1780, 660, 170
    k3 = kin(T, 2.0)
    d.rectangle([xa, base + 2, xb, base + 40], fill=F(mix(BG, LINE, 0.7), k3))
    tx(d, xb - 10, base + 70, "a flat surface", 26, DIM, k3, "Medium", "rm")
    finger_xsec(d, xa, xb, 380, base, 70, per, k3, phase=0.4)
    tx(d, xa + 10, 410, "skin, seen from the side", 28, TXT, k3, "SemiBold", "lm")
    rx = ridge_xs(xa, xb, per, 0.4)
    k4 = kin(T, 3.2)
    if len(rx) >= 3:
        S.arrow(d, (rx[1], base + 120), (rx[1], base + 10), RIDGE, 4, k4)
        tx(d, rx[1], base + 150, "ridge", 34, RIDGE, k4)
        vx = (rx[1] + rx[2]) / 2
        S.arrow(d, (vx, base + 170), (vx, base - 62), AMBER, 4, kin(T, 4.0))
        tx(d, vx, base + 200, "valley", 34, AMBER, kin(T, 4.0))
        k5 = kin(T, 5.2)
        yy = 470
        S.arrow(d, (rx[2] + 20, yy), (rx[2] + per - 10, yy), TXT, 3, k5)
        S.arrow(d, (rx[2] + per - 20, yy), (rx[2] + 10, yy), TXT, 3, k5)
        tx(d, rx[2] + per / 2, yy - 34, "≈ 0.5 mm", 30, TXT, k5)
    S.pill(d, (1340, 300), "typical adult finger, not to scale", 22, DIM, kin(T, 5.8))

def s_patterns(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 1 · YOUR FINGER", "Patterns, and the details that matter", "Loops, whorls and arches are families. What makes yours unique is where ridges end and split.", t, dur)
    names = [("loop", "loop"), ("whorl", "whorl"), ("arch", "arch")]
    for i, (kd, nm) in enumerate(names):
        kk = kin(T, 0.4 + i * 0.8)
        x = 120 + i * 330
        fp.paste(d, fp.image(kd, 280, RIDGE, key=f"pat{kd}"), x, 270, kk)
        tx(d, x + 140, 670 + 50, nm, 36, RIDGE, kk)
    facts = [("they form before you're born", AMBER, 3.0), ("identical twins' prints differ", AMBER, 4.4), ("details matter more than the pattern", GREEN, 5.8)]
    for i, (s, c, st) in enumerate(facts):
        kk = kin(T, st)
        card(d, 1140, 300 + i * 150, 1800, 410 + i * 150, c, kk)
        tx(d, 1470, 355 + i * 150, s, 32, c, kk, "SemiBold")

# ======================= 2: myth 1 =======================
PLATE = (180, 196, 220)

def capacitive_stack(d, xa, xb, base, per, k, charge=0.0, phase=0.4, coat=18, glow=0.0):
    """Finger touching a thin coating over a row of metal plates (three per ridge period)."""
    finger_xsec(d, xa, xb, 300, base, 60, per, k, phase)
    d.rectangle([xa, base + 2, xb, base + coat], fill=F(mix(BG, LINE, 0.8), k))
    pw = per / 3
    n = int((xb - xa) / pw)
    vals = []
    for i in range(n):
        px = xa + (i + 0.5) * pw
        gap = 60 * valleyness(px, xa, per, phase) + coat
        c = (coat + 4) / (gap + 4)          # capacitance ~ 1 / distance (normalised)
        vals.append((px, c))
        col = mix(PLATE, CHARGE, clamp(charge) * clamp((c - 0.2) / 0.8)) if charge > 0 else PLATE
        d.rectangle([px - pw * 0.38, base + coat + 10, px + pw * 0.38, base + coat + 34], fill=F(col, k))
        if glow > 0.01:
            hgt = 140 * c * glow
            d.rectangle([px - pw * 0.25, base + coat + 150 - hgt + 60, px + pw * 0.25, base + coat + 210], fill=F(mix(BG, CHARGE, 0.4 + 0.6 * c), k * glow))
    d.rectangle([xa, base + coat + 40, xb, base + coat + 64], fill=F(mix(BG, CYAN, 0.25), k))
    return vals

def s_capacitive(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 2 · MYTH 1", "\"The sensor is a tiny camera\"", "The common capacitive kind: a grid of many thousands of tiny metal plates under a thin coating.", t, dur)
    k = kin(T, 0.2)
    # small phone icons: sensor on a button, or on the back
    phone(d, 220, 470, 150, 290, k)
    ring(d, 220, 570, 22, CHARGE, k, 4)
    tx(d, 220, 660, "button or back", 26, DIM, k, "Medium")
    xa, xb, base, per = 420, 1460, 560, 180
    k2 = kin(T, 1.2)
    capacitive_stack(d, xa, xb, base, per, k2)
    labels = [(base - 160, base - 160, "finger", SKIN_EDGE, 2.2), (base - 30, base + 10, "thin protective coating", TXT, 3.0),
              (base + 40, base + 40, "metal plates: one per pixel", PLATE, 3.8), (base + 110, base + 92, "sensor chip", CYAN, 4.6)]
    for (y, ty, s, c, st) in labels:
        kk = kin(T, st)
        S.line(d, [(xb + 10, ty), (xb + 60, y)], mix(BG, c, 0.6), 2, kk)
        tx(d, xb + 75, y, s, 28, c, kk, "SemiBold", "lm")
    # plate grid seen from above
    k3 = kin(T, 5.6)
    gx, gy = 560, 760
    for i in range(16):
        for j in range(3):
            d.rectangle([gx + i * 46, gy + j * 30, gx + i * 46 + 30, gy + j * 30 + 18], fill=F(mix(BG, PLATE, 0.7), k3))
    tx(d, gx + 16 * 46 + 30, gy + 40, "seen from above: a grid", 28, DIM, k3, "Medium", "lm")

def s_charge(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 2 · MYTH 1", "Charge, not light", "Ridge close to a plate: higher capacitance. Valley with an air gap: lower. Each reading becomes a grey pixel.", t, dur)
    k = kin(T, 0.2)
    xa, xb, base, per = 140, 1040, 450, 180
    ch = kin(T, 1.4, 1.2)
    vals = capacitive_stack(d, xa, xb, base, per, k, ch, glow=kin(T, 2.6, 1.0))
    tx(d, (xa + xb) / 2, base + 260, "measured at each plate (illustrative)", 26, DIM, kin(T, 3.0), "Medium")
    k2 = kin(T, 3.4)
    card(d, 1120, 270, 1790, 400, CHARGE, k2)
    tx(d, 1455, 315, "closer skin → more capacitance", 32, CHARGE, k2)
    tx(d, 1455, 362, "C grows as the gap shrinks", 28, DIM, k2, "Medium")
    # the image builds up row by row
    im = pixel_print("whorl", 48, 6, (230, 236, 250), period=0.25)
    part = crop_rows(im, kin(T, 4.2, 4.0))
    if part is not None: fp.paste(d, part, 1300, 440, k2)
    d.rectangle([1296, 436, 1304 + im.width, 444 + im.height], outline=F(LINE, kin(T, 4.0)), width=3)
    tx(d, 1640, 600, "grey-scale", 26, DIM, kin(T, 4.6), "Medium", "lm")
    tx(d, 1640, 636, "image", 26, DIM, kin(T, 4.6), "Medium", "lm")

def s_thick(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 2 · MYTH 1", "Why it hides in a button", "The signal weakens with distance, so capacitive sensors want a thin coating, not thick screen glass.", t, dur)
    for i, (lab, thick, col, st) in enumerate([("thin coating", 18, GREEN, 0.4), ("thick screen glass", 150, RED, 2.0)]):
        kk = kin(T, st)
        x0 = 140 + i * 860
        x1 = x0 + 760
        base = 420
        finger_xsec(d, x0, x1, 270, base, 50, 150, kk, 0.4)
        d.rectangle([x0, base + 2, x1, base + thick], fill=F(mix(BG, LINE, 0.8), kk))
        for j in range(12):
            px = x0 + 30 + j * 60
            d.rectangle([px, base + thick + 10, px + 36, base + thick + 30], fill=F(PLATE, kk))
        # field lines from plates to skin: crisp when thin, fuzzy when thick
        for j in range(0, 12, 2):
            px = x0 + 48 + j * 60
            for m in range(3 if thick < 50 else 1):
                dashed(d, (px, base + thick + 6), (px, base + 6), col, kk * (1.0 if thick < 50 else 0.45), 3, 10)
        tx(d, (x0 + x1) / 2, base + thick + 80, lab, 34, col, kk)
        # signal strength bar
        bh = 220 if thick < 50 else 60
        bx = (x0 + x1) / 2
        d.rectangle([bx - 160, 820 - 30, bx + 160, 820], outline=F(DIM, kk), width=2)
        d.rectangle([bx - 160, 820 - 30, bx - 160 + 320 * (bh / 220) * kin(T, st + 0.6, 1.0), 820], fill=F(col, kk))
        tx(d, bx - 180, 805, "signal", 26, DIM, kk, "Medium", "rm")
    S.pill(d, (960, 270), "illustrative", 22, DIM, kin(T, 3.0))

def s_optical(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 2 · MYTH 1", "Under the screen: light", "An optical sensor is a tiny camera. The screen lights your finger; reflections pass between pixels to a sensor.", t, dur)
    k = kin(T, 0.2)
    xa, xb, base, per, phs = 160, 1260, 400, 200, 0.4
    finger_xsec(d, xa, xb, 260, base, 55, per, k, phs)
    # layers
    layers = [(base + 2, base + 60, mix(BG, LINE, 0.8), "cover glass", TXT),
              (base + 60, base + 100, None, "display pixels, with gaps", LIGHT),
              (base + 140, base + 175, None, "tiny lenses", CYAN),
              (base + 250, base + 285, mix(BG, CYAN, 0.35), "image sensor (a camera chip)", CYAN)]
    k2 = kin(T, 0.8)
    d.rectangle([xa, base + 2, xb, base + 60], fill=F(layers[0][2], k2))
    gap_xs = []
    for i in range(int((xb - xa) / 60)):
        px = xa + i * 60
        d.rectangle([px + 4, base + 64, px + 40, base + 96], fill=F(mix(BG, LIGHT, 0.3 + 0.7 * kin(T, 1.6)), k2))
        gap_xs.append(px + 50)
    for gx in gap_xs[:-1]:
        d.ellipse([gx - 16, base + 140, gx + 16, base + 175], outline=F(CYAN, kin(T, 1.2)), width=3)
    d.rectangle([xa, base + 250, xb, base + 285], fill=F(layers[3][2], kin(T, 1.2)))
    for (y0, y1, _, s, c), st in zip(layers, (2.0, 2.4, 2.8, 3.2)):
        kk = kin(T, st)
        y = (y0 + y1) / 2
        S.line(d, [(xb + 10, y), (xb + 50, y)], mix(BG, c, 0.6), 2, kk)
        tx(d, xb + 65, y, s, 28, c, kk, "SemiBold", "lm")
    # rays: up from a display pixel, reflect at the glass, down through a gap
    kr = kin(T, 3.6, 1.0)
    for i, gx in enumerate(gap_xs[1:-2:2]):
        src = gx - 28
        top = base + 4
        v = valleyness(gx, xa, per, phs)
        bright = 0.25 + 0.75 * v                      # valley (air gap) reflects strongly; ridge contact lets light into the skin
        S.line(d, [(src, base + 64), (gx - 8, top)], LIGHT, 3, kr)
        S.arrow(d, (gx - 8, top), (gx, base + 240), mix(BG, LIGHT, bright), 3 if bright > 0.5 else 2, kr * bright)
        dot(d, gx, base + 268, 10, mix(BG, LIGHT, bright), kin(T, 4.6))
    k3 = kin(T, 5.6)
    card(d, 260, 725, 1160, 830, LIGHT, k3)
    tx(d, 480, 777, "valleys (air gap): bright", 30, LIGHT, k3, "SemiBold")
    tx(d, 940, 777, "ridges (touching): darker", 30, DIM, k3, "SemiBold")
    S.pill(d, (1560, 300), "simplified, not to scale", 22, DIM, kin(T, 6.0))

def s_ultra(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 2 · MYTH 1", "Under the screen: sound", "An ultrasonic sensor sends a pulse too high to hear. Valleys echo strongly; ridges let more sound into the skin.", t, dur)
    k = kin(T, 0.2)
    xa, xb, base, per, phs = 160, 1260, 400, 200, 0.4
    finger_xsec(d, xa, xb, 260, base, 55, per, k, phs)
    d.rectangle([xa, base + 2, xb, base + 70], fill=F(mix(BG, LINE, 0.8), k))
    d.rectangle([xa, base + 70, xb, base + 110], fill=F(mix(BG, LIGHT, 0.25), k))
    d.rectangle([xa, base + 240, xb, base + 280], fill=F(mix(BG, SOUND, 0.6), k))
    for (y, s, c, st) in ((base + 36, "glass", TXT, 1.0), (base + 90, "display", LIGHT, 1.4), (base + 260, "ultrasonic transducer", SOUND, 1.8)):
        kk = kin(T, st)
        S.line(d, [(xb + 10, y), (xb + 50, y)], mix(BG, c, 0.6), 2, kk)
        tx(d, xb + 65, y, s, 28, c, kk, "SemiBold", "lm")
    # pulse going up as wavefronts
    up = clamp((T - 2.2) / 1.6)
    if 0 < up < 1:
        y = base + 240 - 236 * up
        for m in range(3):
            yy = y + m * 18
            if yy < base + 240: d.line([xa + 20, yy, xb - 20, yy], fill=F(SOUND, k * (1 - m * 0.3)), width=4)
    # echoes coming back: strong under valleys, weak under ridges
    ke = kin(T, 4.0, 1.0)
    for i in range(18):
        x = xa + 40 + i * 58
        v = valleyness(x, xa, per, phs)
        strength = 0.2 + 0.8 * v
        S.arrow(d, (x, base + 10), (x, base + 230), mix(BG, SOUND, strength), int(2 + 5 * strength), ke * strength)
    k3 = kin(T, 5.8)
    card(d, 160, 725, 1260, 830, SOUND, k3)
    tx(d, 360, 777, "valley: strong echo", 30, SOUND, k3, "SemiBold")
    tx(d, 720, 777, "ridge: weak echo", 30, DIM, k3, "SemiBold")
    tx(d, 1060, 777, "can sense some depth", 30, TXT, kin(T, 6.6), "SemiBold")
    S.pill(d, (1560, 300), "simplified, not to scale", 22, DIM, kin(T, 6.0))

def s_verdict1(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 2 · MYTH 1", "Is it a tiny camera?", "One kind is. The others measure charge or listen for echoes. All of them map ridges and valleys.", t, dur)
    cols = [("capacitive", "electric charge", "buttons, back", CHARGE), ("optical", "light: a camera", "under the screen", LIGHT), ("ultrasonic", "sound echoes", "under the screen", SOUND)]
    for i, (a, b, c, col) in enumerate(cols):
        kk = kin(T, 0.4 + i * 1.0)
        x = 180 + i * 540
        card(d, x, 270, x + 480, 640, col, kk)
        tx(d, x + 240, 330, a, 42, col, kk)
        tx(d, x + 240, 410, "senses with", 26, DIM, kk, "Medium")
        tx(d, x + 240, 460, b, 36, TXT, kk)
        tx(d, x + 240, 540, "often found:", 26, DIM, kk, "Medium")
        tx(d, x + 240, 585, c, 30, TXT, kk, "SemiBold")
        if i == 1: check(d, x + 430, 310, 18, GREEN, kin(T, 3.4), 6)
        else: cross(d, x + 430, 310, 14, RED, kin(T, 3.4), 6)
    stamp(d, 960, 770, "MYTH 1: MOSTLY FALSE", AMBER, kin(T, 5.0, 0.4), 52)

# ======================= 3: the image =======================
def s_dpi(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 3 · THE IMAGE", "About 500 dots per inch", "A pixel roughly every twentieth of a millimetre: one ridge plus one valley spans about ten pixels.", t, dur)
    k = kin(T, 0.2)
    im = pixel_print("whorl", 48, 7, (230, 236, 250), period=0.25)
    fp.paste(d, im, 160, 250, k)
    bx, by, bs = 160 + 130, 250 + 190, 70
    k2 = kin(T, 1.2)
    d.rectangle([bx, by, bx + bs, by + bs], outline=F(AMBER, k2), width=4)
    S.line(d, [(bx + bs, by), (760, 270)], mix(BG, AMBER, 0.6), 3, k2)
    S.line(d, [(bx + bs, by + bs), (760, 830)], mix(BG, AMBER, 0.6), 3, k2)
    # zoom: 30 x 20 sensor pixels of gently curving stripes, period 10 px
    cell, nx, ny = 28, 30, 18
    x0, y0 = 760, 270
    for j in range(ny):
        for i in range(nx):
            ph = 2 * math.pi * (i + 0.004 * (j - 10) ** 2 * 10 + 0.25 * j) / 10.0
            val = clamp((math.cos(ph) - 0.05) * 1.4 + 0.5)
            kk = kin(T, 1.6 + 0.08 * j, 0.6)
            d.rectangle([x0 + i * cell, y0 + j * cell, x0 + i * cell + cell - 3, y0 + j * cell + cell - 3], fill=F(mix(PANEL, (230, 236, 250), val), kk))
    k3 = kin(T, 4.4)
    yy = y0 + ny * cell + 26
    S.arrow(d, (x0 + 3 * cell, yy), (x0 + 13 * cell, yy), AMBER, 4, k3)
    S.arrow(d, (x0 + 13 * cell, yy), (x0 + 3 * cell, yy), AMBER, 4, k3)
    tx(d, x0 + 8 * cell + 160, yy, "≈ 10 pixels = one ridge + one valley", 28, AMBER, k3, "SemiBold", "lm")
    S.pill(d, (1640, 300), "typical values", 22, DIM, kin(T, 5.0))

def s_window(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 3 · THE IMAGE", "A small window", "Each touch sees only a patch. Setup asks for many touches, adding patches into a bigger map.", t, dur)
    w = 420
    x0, y0 = 220, 250
    full = fp.image("whorl", w, RIDGE)
    fp.paste(d, full, x0, y0, 0.18 * kin(T, 0.2))
    patches = [(0.35, 0.35), (0.6, 0.3), (0.15, 0.55), (0.45, 0.6), (0.7, 0.62), (0.3, 0.82), (0.62, 0.86), (0.4, 0.12)]
    ps = 170
    n_done = 0
    for i, (pu, pv) in enumerate(patches):
        st = 1.0 + i * 0.75
        kk = kin(T, st, 0.4)
        if kk <= 0.01: continue
        n_done = i + 1
        px, py = int(pu * w - ps / 2), int(pv * w * 1.3 - ps / 2)
        px, py = max(0, min(w - ps, px)), max(0, min(int(w * 1.3) - ps, py))
        fp.paste(d, full.crop((px, py, px + ps, py + ps)), x0 + px, y0 + py, kk)
        cur = (T < st + 0.75) or i == len(patches) - 1
        if cur: d.rectangle([x0 + px, y0 + py, x0 + px + ps, y0 + py + ps], outline=F(AMBER, kk), width=4)
    # enrolment progress ring
    cx, cy, r = 1360, 520, 150
    k2 = kin(T, 0.8)
    ring(d, cx, cy, r, LINE, k2, 14)
    frac = n_done / len(patches)
    if frac > 0: d.arc([cx - r, cy - r, cx + r, cy + r], -90, -90 + 360 * frac, fill=F(GREEN, k2), width=14)
    tx(d, cx, cy - 12, f"touch {max(1, n_done)}", 48, TXT, k2)
    tx(d, cx, cy + 40, "lift, and touch again", 26, DIM, k2, "Medium")
    tx(d, cx, cy + 230, "the sensor sees one patch at a time", 30, AMBER, kin(T, 2.4), "SemiBold")
    S.pill(d, (cx, 300), "illustrative setup", 22, DIM, kin(T, 3.0))

# ======================= 4: myth 2 =======================
def ending_diagram(d, cx, cy, k, col=RIDGE, s=1.0):
    for j in range(-2, 3):
        y = cy + j * 46 * s
        if j == 0:
            d.line([cx - 150 * s, y, cx + 10 * s, y], fill=F(col, k), width=int(16 * s))
            dot(d, cx + 10 * s, y, 8 * s, col, k)
        else:
            bend = 10 * s * (1 if j > 0 else -1) * (1 if abs(j) == 1 else 0.5)
            d.line([cx - 150 * s, y, cx, y, cx + 150 * s, y - bend * -1 * (-1)], fill=F(col, k), width=int(16 * s), joint="curve")

def split_diagram(d, cx, cy, k, col=RIDGE, s=1.0):
    for j in (-2, 2):
        y = cy + j * 46 * s
        d.line([cx - 150 * s, y, cx + 150 * s, y], fill=F(col, k), width=int(16 * s))
    d.line([cx - 150 * s, cy, cx - 10 * s, cy], fill=F(col, k), width=int(16 * s))
    d.line([cx - 14 * s, cy, cx + 40 * s, cy - 30 * s, cx + 150 * s, cy - 40 * s], fill=F(col, k), width=int(16 * s), joint="curve")
    d.line([cx - 14 * s, cy, cx + 40 * s, cy + 30 * s, cx + 150 * s, cy + 40 * s], fill=F(col, k), width=int(16 * s), joint="curve")

def s_minutiae(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 4 · MYTH 2", "\"Your phone keeps a picture of your finger\"", "Look at the tiny details, called minutiae: ridge endings, and bifurcations where one ridge splits in two.", t, dur)
    k = kin(T, 0.2)
    w = 380
    x0, y0 = 150, 250
    fp.paste(d, fp.image("whorl", w, RIDGE), x0, y0, k)
    for i, (x, y, a, s) in enumerate(minutiae_px(w)):
        ring(d, x0 + x, y0 + y, 16, MINU, kin(T, 4.4 + i * 0.25, 0.3), 4)
    k2 = kin(T, 1.2)
    card(d, 700, 280, 1220, 640, RIDGE, k2)
    ending_diagram(d, 960, 450, k2)
    ring(d, 970, 450, 34, MINU, kin(T, 1.8), 5)
    tx(d, 960, 590, "ridge ending", 36, MINU, k2)
    k3 = kin(T, 2.6)
    card(d, 1280, 280, 1800, 640, RIDGE, k3)
    split_diagram(d, 1540, 450, k3)
    ring(d, 1528, 450, 34, MINU, kin(T, 3.2), 5)
    tx(d, 1540, 590, "bifurcation (split)", 36, MINU, k3)
    tx(d, 1250, 730, "a whole fingertip has dozens of them", 34, TXT, kin(T, 4.6), "SemiBold")

def s_template(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 4 · MYTH 2", "From picture to points", "For each point: where it is, and which way its ridge runs. That list is the template.", t, dur)
    w = 380
    x0, y0 = 150, 250
    fade_img = 1 - kin(T, 2.4, 1.6)
    fp.paste(d, fp.image("whorl", w, RIDGE), x0, y0, kin(T, 0.2) * max(0.08, fade_img))
    pts = minutiae_px(w)
    for i, (x, y, a, s) in enumerate(pts):
        kk = kin(T, 0.6 + i * 0.12)
        X, Y = x0 + x, y0 + y
        dot(d, X, Y, 9, MINU, kk)
        L = 34
        d.line([X, Y, X + L * math.cos(a), Y + L * math.sin(a)], fill=F(MINU, kk * kin(T, 1.6)), width=4)
    # template table
    k2 = kin(T, 3.6)
    card(d, 780, 270, 1400, 830, MINU, k2)
    tx(d, 1090, 315, "template (example values)", 30, MINU, k2)
    tx(d, 870, 370, "x", 28, DIM, k2, "SemiBold"); tx(d, 1030, 370, "y", 28, DIM, k2, "SemiBold"); tx(d, 1230, 370, "angle", 28, DIM, k2, "SemiBold")
    for i, (x, y, a, s) in enumerate(pts[:8]):
        kk = kin(T, 4.0 + i * 0.3, 0.3)
        yy = 420 + i * 50
        ang = int(round(math.degrees(a))) % 180
        tx(d, 870, yy, f"{int(x):3d}", 30, TXT, kk, "Regular", mono=True)
        tx(d, 1030, yy, f"{int(y):3d}", 30, TXT, kk, "Regular", mono=True)
        tx(d, 1230, yy, f"{ang:3d}°", 30, TXT, kk, "Regular", mono=True)
    k3 = kin(T, 6.6)
    card(d, 1460, 380, 1800, 700, GREEN, k3)
    tx(d, 1630, 450, "stored:", 30, DIM, k3, "Medium")
    tx(d, 1630, 500, "the template", 36, GREEN, k3)
    tx(d, 1630, 590, "not kept:", 30, DIM, k3, "Medium")
    tx(d, 1630, 640, "the image", 36, RED, k3)

def transform(pts, ang, dx, dy, cx, cy):
    out = []
    for (x, y, a, s) in pts:
        X, Y = x - cx, y - cy
        out.append((cx + X * math.cos(ang) - Y * math.sin(ang) + dx, cy + X * math.sin(ang) + Y * math.cos(ang) + dy, a + ang, s))
    return out

def s_match(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 4 · MYTH 2", "Matching: line them up", "The new touch is rotated, shifted and partial. Align the points, count how many agree: a score.", t, dur)
    w = 380
    ox, oy = 300, 240
    tpl = minutiae_px(w)
    k = kin(T, 0.2)
    d.rounded_rectangle([ox - 40, oy - 10, ox + w + 40, oy + w * 1.3 + 10], 30, outline=F(LINE, k), width=3)
    tx(d, ox + w / 2, oy + w * 1.3 + 40, "amber: saved template   cyan: new touch", 26, DIM, k, "Medium")
    for (x, y, a, s) in tpl:
        dot(d, ox + x, oy + y, 10, MINU, k)
    # the new touch: 7 of the 10 points, plus small measurement jitter
    sub = [tpl[i] for i in (0, 1, 3, 4, 6, 7, 8)]
    jit = [(4, -3), (-3, 5), (5, 2), (-4, -4), (2, 4), (-5, 1), (3, -5)]
    sub = [(x + jx, y + jy, a, s) for (x, y, a, s), (jx, jy) in zip(sub, jit)]
    al = kin(T, 2.0, 2.4)
    cx, cy = w / 2, w * 0.65
    cur = transform(sub, math.radians(28) * (1 - al), 120 * (1 - al), -40 * (1 - al), cx, cy)
    k2 = kin(T, 0.8)
    for (x, y, a, s) in cur:
        ring(d, ox + x, oy + y, 16, CYAN, k2, 4)
    # matched pairs once aligned
    k3 = kin(T, 4.6)
    n_match = 0
    for (x, y, a, s), (xs, ys, _, _) in zip(cur, sub):
        if al > 0.95:
            n_match += 1
    # score bar
    bx0, bx1, by = 1060, 1760, 520
    k4 = kin(T, 4.8)
    tx(d, bx0, 420, "similarity score", 34, TXT, k4, "Bold", "lm")
    d.rectangle([bx0, by - 30, bx1, by + 30], outline=F(DIM, k4), width=3)
    sc = 0.78 * kin(T, 5.0, 1.4)
    d.rectangle([bx0 + 3, by - 27, bx0 + 3 + (bx1 - bx0 - 6) * sc, by + 27], fill=F(GREEN if sc > 0.62 else CYAN, k4))
    thx = bx0 + (bx1 - bx0) * 0.62
    d.line([thx, by - 60, thx, by + 60], fill=F(AMBER, k4), width=5)
    tx(d, thx, by + 90, "the line", 28, AMBER, k4, "SemiBold")
    tx(d, bx0, 650, f"{len(sub)} points agree", 36, CYAN, k3, "Bold", "lm")
    tx(d, bx0, 710, "in position and direction", 30, DIM, k3, "Medium", "lm")
    stamp(d, 1410, 820, "MATCH", GREEN, kin(T, 6.6, 0.4), 50)
    S.pill(d, (1600, 300), "illustrative", 22, DIM, kin(T, 5.6))

def gauss(x, m, s): return math.exp(-0.5 * ((x - m) / s) ** 2)

def s_threshold(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 4 · MYTH 2", "Where to draw the line", "Too low: a stranger gets in (false accept). Too high: you get rejected more often (false reject).", t, dur)
    x0, x1, y0, y1 = 200, 1300, 280, 790
    k = kin(T, 0.2)
    axes(d, x0, y0, x1, y1, k, "similarity score", "how often")
    def X(s): return x0 + 20 + (x1 - x0 - 60) * s
    def Y(v): return y1 - 420 * v
    xs = np.linspace(0, 1, 160)
    stranger = [(X(s), Y(gauss(s, 0.28, 0.09))) for s in xs]
    owner = [(X(s), Y(0.9 * gauss(s, 0.74, 0.1))) for s in xs]
    k1, k2 = kin(T, 0.8, 0.8), kin(T, 1.8, 0.8)
    d.line(stranger, fill=F(RED, k1), width=5)
    d.line(owner, fill=F(GREEN, k2), width=5)
    tx(d, X(0.28), Y(1.0) - 30, "strangers", 32, RED, k1)
    tx(d, X(0.74), Y(0.9) - 30, "your finger", 32, GREEN, k2)
    th = 0.5 + 0.12 * math.sin(clamp((T - 3.0) / 4.0) * 2 * math.pi) * kin(T, 3.0)
    k3 = kin(T, 2.6)
    # shaded tails
    if k3 > 0.01:
        fa = [(X(s), Y(gauss(s, 0.28, 0.09))) for s in xs if s >= th]
        fr = [(X(s), Y(0.9 * gauss(s, 0.74, 0.1))) for s in xs if s <= th]
        if len(fa) > 1: d.polygon(fa + [(fa[-1][0], y1), (fa[0][0], y1)], fill=F(mix(BG, RED, 0.6), k3))
        if len(fr) > 1: d.polygon(fr + [(fr[-1][0], y1), (fr[0][0], y1)], fill=F(mix(BG, GREEN, 0.5), k3))
        d.line([X(th), y0 + 20, X(th), y1], fill=F(AMBER, k3), width=5)
        tx(d, X(th), y0, "the line", 28, AMBER, k3, "SemiBold")
    k4 = kin(T, 4.2)
    card(d, 1360, 300, 1800, 460, RED, k4)
    tx(d, 1580, 345, "false accept", 34, RED, k4)
    tx(d, 1580, 400, "a stranger gets in", 28, TXT, k4, "Medium")
    k5 = kin(T, 5.0)
    card(d, 1360, 490, 1800, 650, GREEN, k5)
    tx(d, 1580, 535, "false reject", 34, GREEN, k5)
    tx(d, 1580, 590, "you have to try again", 28, TXT, k5, "Medium")
    k6 = kin(T, 6.4)
    card(d, 1360, 690, 1800, 830, AMBER, k6)
    tx(d, 1580, 735, "typical design target:", 26, DIM, k6, "Medium")
    tx(d, 1580, 785, "~1 in 50,000 strangers", 32, AMBER, k6)
    S.pill(d, (1120, 250), "illustrative curves", 22, DIM, kin(T, 3.4))

def s_secure(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 4 · MYTH 2", "Locked away", "On most modern phones the template is encrypted in a secure area of the chip. Apps just get yes or no.", t, dur)
    k = kin(T, 0.2)
    card(d, 620, 270, 1300, 820, CYAN, k)
    tx(d, 960, 310, "the phone's processor", 30, CYAN, k)
    for i in range(7):
        x = 640 + i * 95
        d.rectangle([x, 252, x + 20, 270], fill=F(DIM, k)); d.rectangle([x, 820, x + 20, 838], fill=F(DIM, k))
    k2 = kin(T, 1.0)
    S.box(d, (720, 380, 1200, 760), mix(BG, SECURE, 0.12), SECURE, 18, 5, k2)
    tx(d, 960, 420, "secure area", 32, SECURE, k2)
    lock(d, 1120, 470, 30, SECURE, k2)
    # template dots inside
    pts = minutiae_px(200)
    for (x, y, a, s) in pts:
        dot(d, 860 + x * 0.6, 470 + y * 0.6, 6, MINU, kin(T, 1.6))
    tx(d, 960, 720, "encrypted template", 28, TXT, kin(T, 2.0), "SemiBold")
    # an app asks
    k3 = kin(T, 3.0)
    S.box(d, (100, 440, 380, 620), PANEL, BLUE, 26, 4, k3)
    tx(d, 240, 500, "an app", 34, BLUE, k3)
    tx(d, 240, 555, "e.g. banking", 26, DIM, k3, "Medium")
    k4 = kin(T, 3.8)
    S.arrow(d, (390, 500), (610, 500), BLUE, 5, k4)
    tx(d, 500, 460, "owner?", 28, BLUE, k4, "SemiBold")
    k5 = kin(T, 5.2)
    S.arrow(d, (610, 580), (390, 580), GREEN, 5, k5)
    tx(d, 500, 625, "yes / no", 30, GREEN, k5)
    k6 = kin(T, 6.4)
    card(d, 1380, 380, 1800, 700, RED, k6)
    tx(d, 1590, 440, "apps never see", 30, TXT, k6, "Medium")
    tx(d, 1590, 490, "the template", 34, RED, k6)
    cross(d, 1590, 600, 40, RED, k6, 10)

def s_verdict2(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 4 · MYTH 2", "Does it keep a picture of your finger?", "On a well-designed phone: no. It keeps an encrypted template of points and directions.", t, dur)
    k = kin(T, 0.4)
    card(d, 260, 290, 900, 680, RED, k)
    fp.paste(d, fp.image("whorl", 180, RIDGE), 490, 320, k * 0.6)
    cross(d, 580, 437, 90, RED, kin(T, 1.4), 14)
    tx(d, 580, 620, "a picture", 40, RED, k)
    k2 = kin(T, 2.2)
    card(d, 1020, 290, 1660, 680, GREEN, k2)
    for (x, y, a, s) in minutiae_px(180):
        dot(d, 1250 + x, 320 + y, 8, MINU, k2)
        d.line([1250 + x, 320 + y, 1250 + x + 22 * math.cos(a), 320 + y + 22 * math.sin(a)], fill=F(MINU, k2), width=3)
    check(d, 1580, 360, 26, GREEN, kin(T, 3.0), 8)
    tx(d, 1340, 620, "a template", 40, GREEN, k2)
    stamp(d, 960, 800, "MYTH 2: FALSE", RED, kin(T, 4.6, 0.4), 56)

# ======================= 5: myth 3 =======================
def s_photo(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 5 · MYTH 3", "\"A photo of your print could unlock it\"", "A printed photo is flat: no real ridges, no air gaps. Charge and echoes come back even.", t, dur)
    k = kin(T, 0.2)
    # the printed photo
    S.box(d, (150, 280, 470, 640), (236, 236, 226), LINE, 6, 3, k)
    fp.paste(d, fp.image("loop", 220, (60, 60, 70), key="paperprint"), 200, 310, k)
    tx(d, 310, 690, "a printed photo", 32, TXT, k)
    panels = [("capacitive", CHARGE, 1.4), ("ultrasonic", SOUND, 2.8)]
    for i, (lab, col, st) in enumerate(panels):
        kk = kin(T, st)
        x0, x1 = 620 + i * 600, 1160 + i * 600
        base = 470
        # flat paper on the sensor
        d.rectangle([x0, base - 60, x1, base], fill=F((236, 236, 226), kk))
        d.rectangle([x0, base + 2, x1, base + 22], fill=F(mix(BG, LINE, 0.8), kk))
        for j in range(10):
            px = x0 + 22 + j * 52
            if i == 0:
                d.rectangle([px, base + 32, px + 34, base + 52], fill=F(mix(PLATE, DIM, 0.4), kk))
            else:
                S.arrow(d, (px + 17, base + 30), (px + 17, base + 150), mix(BG, SOUND, 0.6), 4, kk * kin(T, st + 0.6))
        tx(d, (x0 + x1) / 2, base - 100, lab, 34, col, kk)
        tx(d, (x0 + x1) / 2, base + 210, "even readings: no ridges", 28, DIM, kin(T, st + 0.8), "Medium")
    k3 = kin(T, 5.4)
    card(d, 640, 740, 1760, 840, LIGHT, k3)
    tx(d, 1200, 790, "a good optical sensor also checks for a real finger", 30, LIGHT, k3, "SemiBold")

def s_fake(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 5 · MYTH 3", "But a careful fake is different", "Researchers have fooled sensors with moulded copies. So sensors add anti-spoofing checks.", t, dur)
    k = kin(T, 0.2)
    xa, xb, base, per = 150, 900, 520, 150
    # moulded fake: same ridges, but a different, non-skin material
    finger_xsec(d, xa, xb, 340, base, 45, per, k, 0.4, col=(120, 120, 150), edge=(200, 200, 230))
    d.rectangle([xa, base + 2, xb, base + 24], fill=F(mix(BG, LINE, 0.8), k))
    tx(d, (xa + xb) / 2, 300, "a moulded copy of a print", 32, TXT, k)
    tx(d, (xa + xb) / 2, base + 70, "e.g. glue or gelatin (research tests)", 26, DIM, kin(T, 1.2), "Medium")
    S.pill(d, (525, 700), "has real ridges: it can fool a sensor", 26, RED, kin(T, 2.2))
    checks = [("conducts like skin?", CHARGE, 3.2), ("light passes in like skin?", LIGHT, 4.2), ("presses and flattens like a fingertip?", CYAN, 5.2)]
    tx(d, 1380, 300, "anti-spoofing checks (examples)", 30, AMBER, kin(T, 2.8))
    for i, (s, c, st) in enumerate(checks):
        kk = kin(T, st)
        card(d, 1000, 350 + i * 140, 1780, 460 + i * 140, c, kk)
        tx(d, 1040, 405 + i * 140, s, 32, c, kk, "SemiBold", "lm")
    tx(d, 1380, 820, "no check is perfect, but each makes faking harder", 28, DIM, kin(T, 6.4), "Medium")

def s_pin(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 5 · MYTH 3", "Your PIN is still the master key", "After a restart or several failed tries, the phone asks for it. And a PIN can be changed.", t, dur)
    k = kin(T, 0.2)
    phone(d, 400, 560, 330, 620, k)
    # PIN dots and keypad
    for i in range(6):
        dot(d, 300 + i * 40, 380, 10, CYAN if i < int(kin(T, 1.0, 2.0) * 6) else LINE, k)
    for r in range(4):
        for c in range(3):
            lab = ["1", "2", "3", "4", "5", "6", "7", "8", "9", "", "0", ""][r * 3 + c]
            if not lab: continue
            x, y = 320 + c * 80, 470 + r * 80
            ring(d, x, y, 30, LINE, k, 3)
            tx(d, x, y, lab, 30, TXT, k, "SemiBold")
    items = [("after a restart", CYAN, 2.0), ("after several failed tries", CYAN, 3.0)]
    tx(d, 900, 300, "the phone asks for your PIN:", 32, DIM, kin(T, 1.6), "Medium", "lm")
    for i, (s, c, st) in enumerate(items):
        kk = kin(T, st)
        card(d, 900, 340 + i * 120, 1700, 430 + i * 120, c, kk)
        tx(d, 940, 385 + i * 120, s, 34, c, kk, "SemiBold", "lm")
    k2 = kin(T, 4.6)
    card(d, 900, 640, 1700, 820, AMBER, k2)
    tx(d, 1300, 690, "you can change a PIN", 36, GREEN, k2)
    tx(d, 1300, 760, "you can't change a fingerprint", 36, RED, kin(T, 5.6))

def s_verdict3(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 5 · MYTH 3", "Can a photo of your print unlock it?", "A flat photo: usually not. A careful fake: sometimes. That's why checks, and your PIN, exist.", t, dur)
    rows = [("a flat photo", "usually fails", GREEN, 0.6), ("a careful moulded fake", "sometimes works", RED, 2.0), ("so: liveness checks + your PIN", "stay in charge", AMBER, 3.4)]
    for i, (a, b, c, st) in enumerate(rows):
        kk = kin(T, st)
        card(d, 260, 280 + i * 140, 1660, 390 + i * 140, c, kk)
        tx(d, 310, 335 + i * 140, a, 38, TXT, kk, "SemiBold", "lm")
        tx(d, 1610, 335 + i * 140, b, 38, c, kk, "Bold", "rm")
    stamp(d, 960, 790, "MYTH 3: MOSTLY FALSE", AMBER, kin(T, 5.0, 0.4), 52)

# ======================= scorecard, recap, end =======================
def s_score(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "", "Scorecard", "", t, dur)
    rows = [("\"The sensor is a tiny camera\"", "MOSTLY FALSE", AMBER, "only optical ones use light"),
            ("\"Your phone keeps a picture of your finger\"", "FALSE", RED, "it keeps a template of points"),
            ("\"A photo of your print could unlock it\"", "MOSTLY FALSE", AMBER, "flat photos fail; careful fakes are why checks exist")]
    for i, (a, v, c, sub) in enumerate(rows):
        kk = kin(T, 0.4 + i * 1.8)
        y = 270 + i * 190
        card(d, 160, y, 1760, y + 160, c, kk)
        tx(d, 210, y + 55, a, 38, TXT, kk, "SemiBold", "lm")
        tx(d, 210, y + 112, sub, 28, DIM, kk, "Medium", "lm")
        S.pill(d, (1600, y + 80), v, 32, c, kin(T, 1.0 + i * 1.8))

def s_recap(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "RECAP", "How a fingerprint sensor reads you", "Ridges, sensed by charge, light or sound, become points, a score, and a locked-away template.", t, dur)
    steps = [("Ridges", "and valleys on your skin", RIDGE), ("Sense", "charge, light or sound", CHARGE), ("Points", "endings and splits", MINU), ("Score", "against a set line", AMBER), ("Locked", "in a secure area", SECURE)]
    for i, (a, b, c) in enumerate(steps):
        k = kin(T, 0.4 + i * 1.1); x = 110 + i * 345
        card(d, x, 300, x + 300, 700, c, k)
        dot(d, x + 150, 385, 44, c, k); tx(d, x + 150, 385, str(i + 1), 44, BG, k)
        tx(d, x + 150, 490, a, 44, TXT, k)
        for j, ln in enumerate(style.wrap(b, 15)): tx(d, x + 150, 560 + j * 40, ln, 29, DIM, k)
        if i < 4: S.arrow(d, (x + 304, 500), (x + 341, 500), TXT, 4, kin(T, 1.2 + i * 1.1))

def s_end(d, t, dur):
    T = tl(t, dur)
    k = kin(T, 0.3, 1.0)
    tx(d, W // 2, 400, "NEXT EPISODE", 34, CYAN, k)
    tx(d, W // 2, 500, "How does a quartz watch", 68, TXT, k)
    tx(d, W // 2, 590, "keep time?", 68, TXT, k)
    tx(d, W // 2, 740, "Subscribe so you don't miss it", 36, DIM, kin(T, 2.0, 1.0), "Medium")

SCENES = [("01_hook", s_hook, 8), ("02_myths", s_myths, 8),
          ("03_ridges", s_ridges, 8), ("04_patterns", s_patterns, 8),
          ("05_capacitive", s_capacitive, 8), ("06_charge", s_charge, 8), ("07_thick", s_thick, 8),
          ("08_optical", s_optical, 8), ("09_ultra", s_ultra, 8), ("10_verdict1", s_verdict1, 8),
          ("11_dpi", s_dpi, 8), ("12_window", s_window, 8),
          ("13_minutiae", s_minutiae, 8), ("14_template", s_template, 8), ("15_match", s_match, 8),
          ("16_threshold", s_threshold, 8), ("17_secure", s_secure, 8), ("18_verdict2", s_verdict2, 8),
          ("19_photo", s_photo, 8), ("20_fake", s_fake, 8), ("21_pin", s_pin, 8), ("22_verdict3", s_verdict3, 8),
          ("23_score", s_score, 8), ("24_recap", s_recap, 8), ("25_end", s_end, 6)]

NARRATION = {
 "01_hook": "You touch your phone, and in a fraction of a second, it knows it's you. The sensor is smaller than your fingertip. It never sees your whole print. And on most phones, a picture of your finger isn't even kept. So what is it actually doing?",
 "02_myths": "Today, we'll test three things a lot of people believe. One: the sensor is a tiny camera. Two: your phone keeps a picture of your fingerprint. And three: a photo of your fingerprint could unlock it. True or false? Let's start with the finger itself.",
 "03_ridges": "Step one: your finger. Look closely at a fingertip, and you'll see raised lines of skin, called ridges, with low grooves between them, called valleys. On a typical adult finger, the ridges are roughly half a millimetre apart. Every fingerprint sensor, whatever kind it is, is really trying to tell ridges from valleys.",
 "04_patterns": "The overall pattern usually falls into a few families, like loops, whorls, and arches. But the pattern alone isn't what makes your print yours. It's the tiny details: where ridges end, and where they split. These form before you're born, and even identical twins have different fingerprints.",
 "05_capacitive": "Step two. Myth one: the sensor is a tiny camera. Let's start with the most common kind, the capacitive sensor, often found in a button, or on the back of the phone. Under a thin protective coating sits a grid of many thousands of tiny metal plates. Each plate is one pixel.",
 "06_charge": "Your skin conducts electricity a little, so each plate and the skin above it act like the two sides of a capacitor. Where a ridge touches down, the skin is closer, and the capacitance is higher. Over a valley, there's a tiny air gap, so it's lower. The chip measures every plate, and turns the readings into a grey scale image.",
 "07_thick": "So that's charge, not light. But it has a limit. The signal gets weaker the further the finger is from the plates, so it struggles through thick glass. That's why capacitive sensors sit under a thin coating, on a button or the back of the phone, and why sensors under the screen usually use something else.",
 "08_optical": "One option is light. An optical sensor under the screen really is a tiny camera. That bright spot you see is the display lighting up your finger. Ridges touching the glass, and valleys with an air gap, reflect the light differently. The reflections pass through small gaps between the screen's pixels, through tiny lenses, onto an image sensor below.",
 "09_ultra": "The other option is sound. An ultrasonic sensor sends a pulse of sound, far too high to hear, up through the screen. Over a valley, the sound meets glass and then air, and most of it bounces back. Over a ridge, more of it passes into your skin. Measuring the echoes builds the picture, and it can even sense some depth.",
 "10_verdict1": "So, myth one. Is the sensor a tiny camera? One kind is. The optical sensor really does take a picture with light. But capacitive sensors measure electric charge, and ultrasonic sensors listen for echoes. They all map ridges and valleys, just not always with light. Verdict: mostly false.",
 "11_dpi": "Step three: the image. A typical sensor captures around five hundred dots per inch. That's a pixel roughly every twentieth of a millimetre, so one ridge and one valley together span about ten pixels. That's enough to see every ridge clearly, and the tiny details along them.",
 "12_window": "But the sensor's window is small, often much smaller than your fingertip, so each touch sees only a patch. That's why setup asks you to touch again and again, and move your finger around. Each touch adds another patch, until the phone has a much bigger map of your print to compare against.",
 "13_minutiae": "Step four. Myth two: your phone keeps a picture of your fingerprint. To see why not, look at those tiny details. They're called minutiae. The two most important are a ridge ending, where a ridge simply stops, and a bifurcation, where one ridge splits into two. A whole fingertip has dozens of them.",
 "14_template": "During setup, software finds these points, and for each one, it records where it is, and which way its ridge is running. Many matchers also note the ridge texture around them. The result is a template: a compact description of your finger, rather than a photo of it. Phones are designed to store the template, not the image.",
 "15_match": "When you unlock, the same thing happens to the new touch. But it's probably rotated, shifted, and only a partial patch. So the matcher tries to line the two sets of points up, and then counts how many agree, in position and in direction. That gives a similarity score.",
 "16_threshold": "Then comes one decision: where to draw the line. Your own finger usually scores high, and strangers score low, but the two can overlap a little. Set the line too low, and a stranger might get in. That's a false accept. Set it too high, and you get rejected more often. Phone makers typically aim for around one stranger in fifty thousand being wrongly accepted.",
 "17_secure": "And the template doesn't sit with your photos. On most modern phones, it's encrypted, and kept in a locked-off, secure area of the processor. Apps never see it. When a banking app asks, is this the owner, it just gets back a yes, or a no.",
 "18_verdict2": "So, myth two. Does your phone keep a picture of your fingerprint? On a well designed phone, no. It keeps an encrypted template of points and directions, locked away from apps. Verdict: false.",
 "19_photo": "Step five. Myth three: a photo of your fingerprint could unlock your phone. Usually, it isn't enough. A printed photo is flat. There are no real ridges and valleys, and no air gaps, so a capacitive sensor feels no pattern of charge, and an ultrasonic sensor hears no pattern of echoes. And a good optical sensor checks for signs of a real finger, not just light and dark lines.",
 "20_fake": "But a careful fake finger is different. Security researchers have fooled sensors with moulded copies of a print, made from materials like glue, or gelatin. So makers add anti-spoofing checks. Does it conduct like skin? Does light pass into it like skin? Does it press and flatten like a real fingertip? No check is perfect, but each one makes faking much harder.",
 "21_pin": "And your pin is still the master key. After a restart, or several failed tries, your phone asks for it. That matters, because if your fingerprint were ever copied, you can't change it. You can always change a pin. A fingerprint is a quick convenience, backed up by a secret that only you know.",
 "22_verdict3": "So, myth three. Could a photo of your print unlock your phone? A flat photo, usually not. A carefully made fake finger sometimes can, which is why sensors check for signs of a real finger, and why your pin stays in charge. Verdict: mostly false.",
 "23_score": "Here's the scorecard. The sensor is a tiny camera: mostly false. Only optical ones use light. Your phone keeps a picture of your finger: false. It keeps a template. And a photo of your print can unlock it: mostly false. Flat photos fail, but careful fakes are why the checks exist.",
 "24_recap": "Let's recap. Your finger is ridges and valleys. A sensor reads them with charge, light, or sound. Software turns the tiny details into a template of points. A matcher scores each new touch against a line. And the template stays locked in a secure corner of your phone.",
 "25_end": "Next episode: how does a quartz watch keep time? Subscribe so you don't miss it.",
}
OUTPUT = "how_fingerprint_sensors_work_ep49_narrated.mp4"

def render(name, fn, dur): S.render_to("ep49", name, fn, dur)

if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(S.preview("ep49", SCENES))
