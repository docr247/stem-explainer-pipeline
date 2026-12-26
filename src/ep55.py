"""Tech 101, episode 55: How does a hard disk drive store data on a spinning platter?
(magnetic regions, a read/write head flying a tiny gap above the disk, tracks and sectors)
Style: blueprint. Format: myth-buster (three common beliefs, true or false).
All drawings are generic: no real drive, brand or product photo."""
import math, sys
import numpy as np
from PIL import Image
import style
from style import clamp, prog, mix

S = style.get("blueprint")
W, H, FPS = S.W, S.H, S.FPS
VOICE, SPEED, LANG = S.VOICE, S.SPEED, S.LANG
BG, PANEL, LINE, TXT, DIM = S.BG, S.PANEL, S.LINE, S.TXT, S.DIM
CYAN, AMBER, GREEN, RED, PURPLE, BLUE = S.ACCENT, S.HILITE, S.GOOD, S.BAD, S.EXTRA, S.BLUE
F = S.fade

# one colour per idea, the same in every scene
METAL = (168, 178, 196)        # platter, arm, case parts
UP = CYAN                      # magnetised "up"
DOWN = AMBER                   # magnetised "down"
HEAD = PURPLE                  # the read/write head and slider
AIR = (150, 200, 255)          # air flow / the air cushion
DATA = GREEN                   # a file's data
FREE = DIM                     # space marked free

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

def check(d, x, y, s, col, k=1.0, width=8):
    if k > 0.01: d.line([x - s, y, x - s * 0.3, y + s * 0.7, x + s, y - s * 0.8], fill=F(col, k), width=width, joint="curve")

def cross(d, x, y, s, col, k=1.0, width=8):
    if k > 0.01:
        d.line([x - s, y - s, x + s, y + s], fill=F(col, k), width=width)
        d.line([x - s, y + s, x + s, y - s], fill=F(col, k), width=width)

def label(d, a, b, s, col, k, size=28, anchor="lm"):
    """Leader line from a (on the drawing) to b, with text just past b."""
    if k <= 0.01: return
    S.line(d, [a, b], mix(BG, col, 0.6), 2, k)
    dot(d, a[0], a[1], 5, col, k)
    off = 12 if anchor == "lm" else -12
    tx(d, b[0] + off, b[1], s, size, col, k, "SemiBold", anchor)

def updown(d, x, y, up, col, k=1.0, s=1.0):
    """Small arrow for a magnetised region: up or down."""
    if k <= 0.01: return
    h = 22 * s
    a, b = ((x, y + h), (x, y - h)) if up else ((x, y - h), (x, y + h))
    S.arrow(d, a, b, col, max(3, int(4 * s)), k)

# ---- the drive, seen from above ----
def platter(d, cx, cy, R, k=1.0, angle=0.0, tracks=6, hub=0.18):
    if k <= 0.01: return
    for i in range(10):                       # soft metallic rings
        r = R * (1 - i * 0.07)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=F(mix(PANEL, METAL, 0.30 + 0.05 * (i % 3)), k))
    d.ellipse([cx - R, cy - R, cx + R, cy + R], outline=F(METAL, k), width=4)
    for i in range(tracks):
        r = R * (hub + 0.12 + (0.86 - hub - 0.12) * i / max(1, tracks - 1))
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=F(mix(PANEL, METAL, 0.55), k), width=1)
    # a sheen line that turns with the platter, so you can see it spin
    for da in (0.0, math.pi):
        a = angle + da
        d.line([cx + R * hub * 1.2 * math.cos(a), cy + R * hub * 1.2 * math.sin(a), cx + R * 0.96 * math.cos(a), cy + R * 0.96 * math.sin(a)],
               fill=F(mix(PANEL, TXT, 0.55), k * 0.8), width=3)
    r = R * hub
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=F(mix(PANEL, METAL, 0.8), k), outline=F(TXT, k), width=3)
    dot(d, cx, cy, r * 0.35, BG, k)

def arm(d, px, py, L, ang, k=1.0, col=METAL):
    """Actuator arm from pivot (px, py) at angle ang (radians); returns the head position."""
    hx, hy = px + L * math.cos(ang), py + L * math.sin(ang)
    if k <= 0.01: return hx, hy
    nx, ny = -math.sin(ang), math.cos(ang)
    w0, w1 = 26, 8
    d.polygon([(px + nx * w0, py + ny * w0), (hx + nx * w1, hy + ny * w1), (hx - nx * w1, hy - ny * w1), (px - nx * w0, py - ny * w0)], fill=F(col, k))
    # the voice-coil end behind the pivot
    bx, by = px - 70 * math.cos(ang), py - 70 * math.sin(ang)
    d.polygon([(px + nx * 34, py + ny * 34), (bx + nx * 52, by + ny * 52), (bx - nx * 52, by - ny * 52), (px - nx * 34, py - ny * 34)],
              fill=F(mix(PANEL, AMBER, 0.45), k), outline=F(AMBER, k))
    dot(d, px, py, 22, mix(PANEL, TXT, 0.7), k); dot(d, px, py, 9, BG, k)
    # slider with the head on it
    d.rectangle([hx - 10, hy - 10, hx + 10, hy + 10], fill=F(HEAD, k))
    return hx, hy

def head_angle(px, py, L, cx, cy, r):
    """Arm angle that puts the head on radius r of a platter centred at (cx, cy)."""
    D = math.hypot(cx - px, cy - py)
    base = math.atan2(cy - py, cx - px)
    c = clamp((L * L + D * D - r * r) / (2 * L * D), -1, 1)
    return base + math.acos(c)

def drive_top(d, cx, cy, R, k, spin, track_r=None, case=True, ramp=True, park=0.0):
    """Generic drive: case, platter, ramp and arm. track_r: head radius as a fraction of R. park 0..1 swings the arm onto the ramp."""
    if case and k > 0.01:
        S.box(d, (cx - R * 1.22, cy - R * 1.2, cx + R * 1.95, cy + R * 1.2), mix(BG, PANEL, 0.6), LINE, 22, 3, k)
    platter(d, cx, cy, R, k, spin)
    px, py, L = cx + R * 1.45, cy + R * 0.85, R * 1.42
    if ramp and k > 0.01:
        rx, ry = cx + R * 1.02, cy - R * 0.62
        d.polygon([(rx - 10, ry - 30), (rx + 50, ry - 50), (rx + 64, ry - 10), (rx + 2, ry + 12)], fill=F(mix(PANEL, DIM, 0.6), k))
    r = R * (track_r if track_r is not None else 0.6)
    a_on = head_angle(px, py, L, cx, cy, r)
    a_park = head_angle(px, py, L, cx, cy, R * 1.12)
    a = a_on + (a_park - a_on) * clamp(park)
    hx, hy = arm(d, px, py, L, a, k)
    return (px, py), (hx, hy)

# ---- the platter seen from the side: a strip of magnetised regions ----
PATTERN = [1, 1, 0, 1, 0, 0, 0, 1, 1, 0, 1, 0, 1, 1, 0, 0, 1, 0]

def media_strip(d, x0, y0, cell, h, bits, k=1.0, arrows=True, upto=None, s=1.0):
    n = len(bits) if upto is None else upto
    for i in range(n):
        b = bits[i]
        col = UP if b else DOWN
        x = x0 + i * cell
        d.rectangle([x + 1, y0, x + cell - 1, y0 + h], fill=F(mix(PANEL, col, 0.45), k), outline=F(col, k))
        if arrows: updown(d, x + cell / 2, y0 + h / 2, b, col, k, s)
    d.rectangle([x0, y0 + h, x0 + len(bits) * cell, y0 + h + 22], fill=F(mix(PANEL, METAL, 0.5), k))

# ---- magnetic grains (a Voronoi pattern, cached) ----
_gr = {}
def grain_image(w, h, cell, bits, seed=5, n=None):
    key = (w, h, cell, tuple(bits), seed)
    if key in _gr: return _gr[key]
    from scipy.spatial import cKDTree
    rng = np.random.default_rng(seed)
    n = n or int(w * h / 650)
    pts = np.column_stack([rng.uniform(0, w, n), rng.uniform(0, h, n)])
    tree = cKDTree(pts)
    yy, xx = np.mgrid[0:h, 0:w]
    dd, idx = tree.query(np.column_stack([xx.ravel(), yy.ravel()]), k=2)
    edge = (dd[:, 1] - dd[:, 0]) < 2.2
    gx = pts[idx[:, 0], 0]
    bi = np.clip((gx // cell).astype(int), 0, len(bits) - 1)
    up = np.array(bits)[bi] == 1
    # a few grains near the boundaries point the "wrong" way: real boundaries are rough
    wrong = rng.random(n) < 0.0
    shade = 0.38 + 0.25 * rng.random(n)
    sh = shade[idx[:, 0]]
    cu, cd = np.array(UP, float), np.array(DOWN, float)
    pan = np.array(PANEL, float)
    col = np.where(up[:, None], cu, cd)
    rgb = pan * (1 - sh[:, None]) + col * sh[:, None]
    rgb[edge] = np.array(BG, float)
    im = Image.fromarray(rgb.reshape(h, w, 3).astype("uint8"), "RGB")
    _gr[key] = im
    return im

def paste(d, im, x, y, k=1.0):
    if k <= 0.01: return
    base = d._image
    if k >= 0.99:
        base.paste(im, (int(x), int(y)))
    else:
        region = base.crop((int(x), int(y), int(x) + im.width, int(y) + im.height))
        base.paste(Image.blend(region, im, k), (int(x), int(y)))

# ---- read-back waveform: smooth levels plus noise (illustrative) ----
def wave(bits, n_per=40, noise=0.18, seed=3):
    rng = np.random.default_rng(seed)
    lv = np.repeat(np.array(bits, float) * 2 - 1, n_per)
    ker = np.exp(-0.5 * (np.arange(-30, 31) / 10.0) ** 2); ker /= ker.sum()
    sm = np.convolve(np.pad(lv, 30, mode="edge"), ker, mode="valid")
    nz = np.convolve(rng.normal(0, 1, len(sm) + 8), np.ones(9) / 3, mode="valid")[: len(sm)]
    return sm * 0.8 + noise * nz

def plot_wave(d, x0, y0, w, h, ys, k, upto=1.0, col=CYAN, width=4, div=2.4):
    if k <= 0.01: return
    n = max(2, int(len(ys) * clamp(upto)))
    pts = [(x0 + w * i / (len(ys) - 1), y0 + h / 2 - clamp(ys[i] / (div / 2), -0.95, 0.95) * h / 2) for i in range(n)]
    d.line(pts, fill=F(col, k), width=width, joint="curve")

# ======================= chapter 0 =======================
def s_hook(d, t, dur):
    T = tl(t, dur)
    k = kin(T, 0.1)
    drive_top(d, 470, 560, 250, k, t * 5.0, 0.62)
    # zoom: side view of the head flying over the surface
    k2 = kin(T, 2.0)
    card(d, 1060, 270, 1800, 620, HEAD, k2)
    d.rectangle([1100, 520, 1760, 560], fill=F(mix(PANEL, METAL, 0.6), k2))
    for i in range(7):
        xx = 1100 + ((i * 100 + t * 260) % 660)
        S.arrow(d, (xx, 540), (min(1760, xx + 60), 540), mix(PANEL, TXT, 0.5), 3, k2)
    d.polygon([(1310, 430), (1530, 440), (1530, 505), (1310, 500)], fill=F(HEAD, k2))
    tx(d, 1420, 400, "the head", 30, HEAD, k2)
    k3 = kin(T, 3.2)
    S.line(d, [(1300, 502), (1300, 518)], AMBER, 3, k3)
    tx(d, 1290, 450, "a gap of a", 28, AMBER, k3, "SemiBold", "rm")
    tx(d, 1290, 485, "few nanometres", 28, AMBER, k3, "Bold", "rm")
    tx(d, 1430, 590, "not to scale", 22, DIM, k3, "Medium")
    k4 = kin(T, 5.0)
    card(d, 1060, 670, 1800, 830, AMBER, k4)
    tx(d, 1430, 720, "thousands of times thinner", 36, TXT, k4, "SemiBold")
    tx(d, 1430, 775, "than a human hair", 36, AMBER, kin(T, 5.8))
    S.chrome(d, "", "", "Inside a hard drive, the head flies a few nanometres above a disk spinning at highway speed.", t, dur)

def s_myths(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "", "Three myths about hard drives", "True or false? We'll test each one. But first, let's open the box.", t, dur)
    items = [("\"Each bit is one", "tiny magnet\""), ("\"The head touches the disk,", "like a record needle\""), ("\"Deleting a file", "wipes the data\"")]
    for i, (a, b) in enumerate(items):
        kk = kin(T, 0.8 + i * 1.6)
        x = 150 + i * 560
        card(d, x, 290, x + 500, 760, AMBER, kk)
        dot(d, x + 250, 390, 50, AMBER, kk); tx(d, x + 250, 390, str(i + 1), 52, BG, kk, "Black")
        tx(d, x + 250, 520, a, 34, TXT, kk, "SemiBold"); tx(d, x + 250, 570, b, 34, TXT, kk, "SemiBold")
        S.pill(d, (x + 250, 680), "true or false?", 26, DIM, kin(T, 1.4 + i * 1.6))

# ======================= 1: inside the box =======================
def s_inside(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 1 · INSIDE THE BOX", "Platter, arm and head", "Spinning platters coated in a thin magnetic layer, an arm that swings, and a head at its tip.", t, dur)
    k = kin(T, 0.2)
    cx, cy, R = 560, 560, 250
    (px, py), (hx, hy) = drive_top(d, cx, cy, R, k, t * 4.0, 0.55)
    labs = [((cx - R * 0.6, cy - R * 0.55), (1240, 300), "platter: glass or aluminium disk", METAL, 1.2),
            ((cx - R * 0.6, cy - R * 0.55), (1240, 345), "with a thin magnetic coating", DIM, 1.6),
            ((cx, cy), (1240, 410), "spindle motor (spins it)", TXT, 2.4),
            ((hx, hy), (1240, 480), "read/write head", HEAD, 3.2),
            (((hx + px) / 2, (hy + py) / 2), (1240, 550), "actuator arm", METAL, 4.0),
            ((px + 40, py + 30), (1240, 620), "voice coil motor (swings it)", AMBER, 4.8),
            ((cx + R * 1.06, cy - R * 0.66), (1240, 690), "parking ramp", DIM, 5.6)]
    for (a, b, s, c, st) in labs:
        kk = kin(T, st)
        if s.startswith("with"):
            tx(d, b[0] + 12, b[1], s, 26, c, kk, "Medium", "lm"); continue
        label(d, a, b, s, c, kk)
    tx(d, 1250, 780, "a controller board sits underneath", 28, DIM, kin(T, 6.6), "Medium", "lm")
    S.pill(d, (560, 250), "generic drive, simplified", 22, DIM, kin(T, 6.0))

def s_tracks(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 1 · INSIDE THE BOX", "Tracks and sectors", "Data sits in rings called tracks, cut into sectors. Rings, not a spiral like a vinyl record.", t, dur)
    k = kin(T, 0.2)
    cx, cy, R = 520, 570, 300
    platter(d, cx, cy, R, k, 0.0, tracks=0)
    # concentric tracks, with more sectors on outer ones
    kt = kin(T, 1.0, 1.5)
    rings = [(0.38, 12), (0.52, 16), (0.66, 20), (0.80, 24), (0.93, 28)]
    for i, (fr, nsec) in enumerate(rings):
        kk = kin(T, 1.0 + i * 0.3)
        r = R * fr
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=F(CYAN, kk), width=3)
        for j in range(nsec):
            a = 2 * math.pi * j / nsec
            d.line([cx + (r - 18) * math.cos(a), cy + (r - 18) * math.sin(a), cx + (r + 0) * math.cos(a), cy + (r + 0) * math.sin(a)], fill=F(CYAN, kk * 0.8), width=2)
    # highlight one sector
    ks = kin(T, 3.2)
    if ks > 0.01:
        r0, r1 = R * 0.80 - 18, R * 0.80 + 18
        a0, a1 = -60, -45
        d.arc([cx - r1 + 9, cy - r1 + 9, cx + r1 - 9, cy + r1 - 9], a0, a1, fill=F(AMBER, ks), width=22)
        label(d, (cx + R * 0.80 * math.cos(math.radians(-52)), cy + R * 0.80 * math.sin(math.radians(-52))), (980, 300), "one sector", AMBER, ks)
    k2 = kin(T, 4.2)
    card(d, 1000, 380, 1800, 520, AMBER, k2)
    tx(d, 1400, 425, "a sector holds 512 or 4,096 bytes", 32, TXT, k2, "SemiBold")
    tx(d, 1400, 475, "modern drives mostly use 4,096", 28, DIM, k2, "Medium")
    k3 = kin(T, 5.4)
    card(d, 1000, 560, 1800, 700, CYAN, k3)
    tx(d, 1400, 605, "outer tracks are longer", 32, CYAN, k3, "SemiBold")
    tx(d, 1400, 655, "so they hold more sectors", 28, DIM, k3, "Medium")
    k4 = kin(T, 6.6)
    card(d, 1000, 740, 1800, 840, GREEN, k4)
    tx(d, 1400, 790, "rings, not a spiral", 32, GREEN, k4, "SemiBold")
    S.pill(d, (cx, 250), "far fewer tracks than real (illustrative)", 22, DIM, kin(T, 2.0))

def s_speed(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 1 · INSIDE THE BOX", "Spinning fast", "At 7,200 rpm the platter turns 120 times a second. Its outer edge moves at about 130 km/h.", t, dur)
    k = kin(T, 0.2)
    cx, cy, R = 470, 570, 270
    platter(d, cx, cy, R, k, t * 6.0)
    # motion arc at the rim
    km = kin(T, 2.6)
    if km > 0.01:
        a0 = math.degrees(t * 6.0) % 360
        d.arc([cx - R - 24, cy - R - 24, cx + R + 24, cy + R + 24], a0, a0 + 60, fill=F(AMBER, km), width=6)
    rows = [("common speeds", "5,400 or 7,200 rpm", TXT, 0.8), ("7,200 rpm", "= 120 turns a second", CYAN, 1.8),
            ("one turn", "≈ 8.3 milliseconds", CYAN, 3.0), ("outer edge (3.5-inch disk)", "≈ 130 km/h", AMBER, 4.4)]
    for i, (a, b, c, st) in enumerate(rows):
        kk = kin(T, st)
        y = 300 + i * 130
        card(d, 900, y, 1800, y + 104, c, kk)
        tx(d, 940, y + 52, a, 30, DIM, kk, "Medium", "lm")
        tx(d, 1760, y + 52, b, 36, c, kk, "Bold", "rm")
    tx(d, 1350, 850, "≈ 95 mm across × π × 120 per second ≈ 36 m/s", 26, DIM, kin(T, 5.6), "Medium")

# ======================= 2: myth 1 =======================
def s_bits(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 2 · MYTH 1", "\"Each bit is one tiny magnet\"", "Zoom into one track. Data is stored as small regions magnetised one way or the other.", t, dur)
    k = kin(T, 0.2)
    # small platter with a zoom box
    platter(d, 260, 520, 170, k, 0.0)
    zx, zy = 260 + 170 * 0.72, 520 - 30
    k2 = kin(T, 1.0)
    d.rectangle([zx - 18, zy - 12, zx + 18, zy + 12], outline=F(AMBER, k2), width=3)
    S.line(d, [(zx + 18, zy - 12), (560, 330)], mix(BG, AMBER, 0.6), 2, k2)
    S.line(d, [(zx + 18, zy + 12), (560, 640)], mix(BG, AMBER, 0.6), 2, k2)
    k3 = kin(T, 1.4)
    card(d, 560, 330, 1800, 640, AMBER, k3)
    n = int(len(PATTERN) * kin(T, 1.6, 2.4))
    media_strip(d, 600, 410, 64, 120, PATTERN, k3, True, n)
    tx(d, 1180, 370, "one track, seen from the side (illustrative)", 26, DIM, k3, "Medium")
    k4 = kin(T, 4.6)
    tx(d, 640, 600, "up", 30, UP, k4, "Bold", "lm"); tx(d, 720, 600, "or", 28, DIM, k4, "Medium", "lm"); tx(d, 780, 600, "down", 30, DOWN, k4, "Bold", "lm")
    k5 = kin(T, 5.4)
    card(d, 560, 690, 1800, 840, CYAN, k5)
    tx(d, 1180, 740, "since the mid-2000s: regions stand upright", 32, TXT, k5, "SemiBold")
    tx(d, 1180, 790, "older drives laid them flat, end to end", 28, DIM, k5, "Medium")

def s_grains(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 2 · MYTH 1", "Not one magnet: many grains", "The coating is made of tiny magnetic grains. Each bit is a group of them, with rough edges.", t, dur)
    k = kin(T, 0.2)
    bits = PATTERN[:9]
    cell = 180
    im = grain_image(cell * len(bits), 300, cell, bits)
    x0, y0 = (W - im.width) // 2, 300
    paste(d, im, x0, y0, k)
    d.rectangle([x0 - 2, y0 - 2, x0 + im.width + 2, y0 + im.height + 2], outline=F(LINE, k), width=3)
    kb = kin(T, 2.2)
    for i in range(1, len(bits)):
        x = x0 + i * cell
        for yy in range(y0, y0 + 300, 24):
            d.line([x, yy, x, yy + 12], fill=F(TXT, kb * 0.6), width=2)
    for i, b in enumerate(bits):
        kk = kin(T, 3.0 + i * 0.15)
        tx(d, x0 + i * cell + cell / 2, y0 + 340, "1" if b else "0", 40, UP if b else DOWN, kk, "Bold", mono=True)
    k3 = kin(T, 4.8)
    card(d, 220, 720, 940, 840, CYAN, k3)
    tx(d, 580, 780, "one bit = a group of grains", 32, CYAN, k3, "SemiBold")
    k4 = kin(T, 5.8)
    card(d, 980, 720, 1700, 840, AMBER, k4)
    tx(d, 1340, 780, "edges between bits are rough", 32, AMBER, k4, "SemiBold")
    S.pill(d, (1600, 260), "illustrative: real grains are nanometres", 22, DIM, kin(T, 1.2))

def s_write(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 2 · MYTH 1", "Writing: a tiny electromagnet", "Current through the write head's coil makes a field. Flip the current, and the grains beneath flip.", t, dur)
    k = kin(T, 0.2)
    cell, x0, y0 = 70, 180, 560
    n = 20
    bits = (PATTERN + PATTERN)[:n]
    old = [1 - b if i % 3 else b for i, b in enumerate(bits)]
    pos = kin(T, 1.4, 6.6)                    # head travels along the track
    hx = x0 + pos * n * cell
    done = int((hx - x0) / cell)
    cur = [bits[i] if i < done else old[i] for i in range(n)]
    media_strip(d, x0, y0, cell, 110, cur, k, True)
    # head above
    hh = 120
    d.polygon([(hx - 60, y0 - 40 - hh), (hx + 60, y0 - 40 - hh), (hx + 60, y0 - 40), (hx - 60, y0 - 40)], fill=F(mix(PANEL, HEAD, 0.6), k), outline=F(HEAD, k))
    for j in range(5):
        yy = y0 - 40 - hh + 22 + j * 20
        d.line([hx - 50, yy, hx + 50, yy + 8], fill=F(AMBER, k), width=4)
    tx(d, hx, y0 - 40 - hh - 30, "write head", 28, HEAD, k)
    bnow = bits[min(n - 1, max(0, done))]
    updown(d, hx, y0 - 20, bnow, UP if bnow else DOWN, k * kin(T, 1.4), 0.9)
    k2 = kin(T, 0.8)
    tx(d, 180, 300, "current direction sets", 28, DIM, k2, "Medium", "lm")
    tx(d, 180, 340, "the field: up or down", 28, TXT, k2, "SemiBold", "lm")
    tx(d, (x0 + x0 + n * cell) / 2, y0 + 190, "new data", 30, GREEN, kin(T, 2.0), "SemiBold")
    S.arrow(d, (x0 + 40, y0 + 230), (x0 + 400, y0 + 230), DIM, 4, kin(T, 2.0))
    tx(d, x0 + 420, y0 + 230, "track moves under the head", 26, DIM, kin(T, 2.0), "Medium", "lm")
    S.pill(d, (1660, 830), "illustrative", 22, DIM, kin(T, 3.0))

def s_read(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 2 · MYTH 1", "Reading: a wiggly signal", "A separate read sensor changes its resistance with the field below. Out comes an analogue signal, with noise.", t, dur)
    k = kin(T, 0.2)
    bits = PATTERN[:16]
    cell, x0, y0 = 90, 240, 300
    media_strip(d, x0, y0, cell, 90, bits, k, True, s=0.8)
    pos = kin(T, 1.0, 7.0)
    hx = x0 + pos * len(bits) * cell
    d.rectangle([hx - 30, y0 - 80, hx + 30, y0 - 14], fill=F(mix(PANEL, HEAD, 0.6), k), outline=F(HEAD, k))
    tx(d, hx + 40, y0 - 47, "read sensor", 26, HEAD, k, "SemiBold", "lm")
    # the signal plot
    ys = wave(bits)
    k2 = kin(T, 0.6)
    d.rectangle([x0, 500, x0 + len(bits) * cell, 820], outline=F(LINE, k2), width=2)
    d.line([x0, 660, x0 + len(bits) * cell, 660], fill=F(mix(BG, LINE, 0.5), k2), width=1)
    plot_wave(d, x0, 500, len(bits) * cell, 320, ys, k2, pos)
    tx(d, x0 - 20, 520, "signal", 26, DIM, k2, "Medium", "rm")
    S.pill(d, (380, 250), "illustrative signal", 22, DIM, kin(T, 2.0))

def s_decode(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 2 · MYTH 1", "Best guess, then error correction", "Signal processing picks the most likely bits. Extra check bits in every sector find and fix mistakes.", t, dur)
    k = kin(T, 0.2)
    bits = PATTERN[:12]
    x0, w, y0, h = 160, 1100, 280, 300
    ys = wave(bits, seed=8, noise=0.3)
    d.rectangle([x0, y0, x0 + w, y0 + h], outline=F(LINE, k), width=2)
    plot_wave(d, x0, y0, w, h, ys, k, div=3.2)
    n = len(bits); per = len(ys) / n
    guess = list(bits); guess[7] = 1 - guess[7]       # one bit read wrong
    for i in range(n):
        kk = kin(T, 1.4 + i * 0.18, 0.3)
        xi = x0 + w * (i + 0.5) / n
        yi = y0 + h / 2 - clamp(ys[int((i + 0.5) * per)] / 1.6, -0.95, 0.95) * h / 2
        dot(d, xi, yi, 9, TXT, kk)
        g = guess[i]
        fixed = i == 7 and T > 6.0
        col = RED if (i == 7 and not fixed) else (UP if g else DOWN)
        val = bits[i] if fixed else g
        if fixed: col = GREEN
        tx(d, xi, y0 + h + 50, str(val), 40, col, kk, "Bold", mono=True)
    ring(d, x0 + w * 7.5 / n, y0 + h + 50, 32, RED if T < 6.0 else GREEN, kin(T, 4.4), 4)
    k2 = kin(T, 3.6)
    card(d, 1320, 280, 1800, 430, TXT, k2)
    tx(d, 1560, 330, "+ check bits", 34, AMBER, k2)
    tx(d, 1560, 385, "stored in every sector", 26, DIM, k2, "Medium")
    k3 = kin(T, 4.8)
    card(d, 1320, 470, 1800, 620, RED, k3)
    tx(d, 1560, 520, "a bit read wrong?", 32, RED, k3)
    tx(d, 1560, 575, "the code spots it", 28, TXT, k3, "Medium")
    k4 = kin(T, 6.0)
    card(d, 1320, 660, 1800, 810, GREEN, k4)
    tx(d, 1560, 710, "and fixes it", 34, GREEN, k4)
    tx(d, 1560, 765, "before you ever see it", 26, DIM, k4, "Medium")

def s_verdict1(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 2 · MYTH 1", "Is each bit one tiny magnet?", "Partly. Bits are magnetised up or down, but each is many grains, read as a noisy best guess.", t, dur)
    cols = [("true:", "magnetised up or down", GREEN, True), ("but:", "each bit is many grains", AMBER, False), ("and:", "read as a noisy signal + error correction", AMBER, False)]
    for i, (a, b, c, ok) in enumerate(cols):
        kk = kin(T, 0.4 + i * 1.2)
        x = 180 + i * 540
        card(d, x, 290, x + 480, 620, c, kk)
        tx(d, x + 240, 360, a, 40, c, kk)
        for j, ln in enumerate(style.wrap(b, 20)): tx(d, x + 240, 450 + j * 50, ln, 34, TXT, kk, "SemiBold")
        if ok: check(d, x + 420, 340, 18, GREEN, kin(T, 1.0 + i * 1.2), 6)
    stamp(d, 960, 760, "MYTH 1: HALF TRUE", AMBER, kin(T, 5.0, 0.4), 54)

# ======================= 3: myth 2 =======================
def s_needle(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 3 · MYTH 2", "\"The head touches the disk\"", "A record needle rides in its groove. A hard drive head must never touch: it flies.", t, dur)
    k = kin(T, 0.2)
    # left: a generic record player needle in a groove (side view)
    card(d, 160, 290, 900, 720, RED, k)
    d.rectangle([200, 560, 860, 600], fill=F(mix(PANEL, TXT, 0.25), k))
    for i in range(10):
        x = 220 + i * 64
        d.polygon([(x, 560), (x + 20, 560), (x + 10, 580)], fill=F(BG, k))
    d.line([420, 380, 520, 545], fill=F(METAL, k), width=10)
    d.polygon([(512, 540), (530, 540), (522, 562)], fill=F(TXT, k))
    tx(d, 530, 330, "record needle: touches", 32, TXT, k, "SemiBold")
    tx(d, 530, 660, "contact", 34, RED, k)
    # right: the drive head flying
    k2 = kin(T, 2.0)
    card(d, 1020, 290, 1760, 720, GREEN, k2)
    d.rectangle([1060, 560, 1720, 600], fill=F(mix(PANEL, METAL, 0.6), k2))
    for i in range(6):
        xx = 1060 + ((i * 110 + t * 300) % 660)
        S.arrow(d, (xx, 580), (min(1720, xx + 60), 580), mix(PANEL, TXT, 0.5), 3, k2)
    d.polygon([(1290, 480), (1490, 488), (1490, 540), (1290, 534)], fill=F(HEAD, k2))
    S.line(d, [(1500, 542), (1500, 556)], AMBER, 3, kin(T, 3.0))
    tx(d, 1390, 330, "drive head: flies", 32, TXT, k2, "SemiBold")
    tx(d, 1390, 660, "a cushion of air", 34, GREEN, k2)
    cross(d, 840, 340, 22, RED, kin(T, 4.0), 7)
    check(d, 1700, 340, 22, GREEN, kin(T, 4.6), 7)
    S.pill(d, (960, 800), "not to scale", 22, DIM, kin(T, 5.0))

def s_air(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 3 · MYTH 2", "A cushion of moving air", "The spinning disk drags air along. The slider is shaped so that air pushes it up, like a tiny wing.", t, dur)
    k = kin(T, 0.2)
    x0, x1, ys = 140, 1780, 640
    d.rectangle([x0, ys, x1, ys + 60], fill=F(mix(PANEL, METAL, 0.6), k))
    tx(d, x1 - 10, ys + 100, "disk surface moving this way →", 28, DIM, k, "Medium", "rm")
    # streamlines dragged along by the disk, squeezing under the slider
    ka = kin(T, 1.0)
    for j in range(3):
        base_y = ys - 22 - j * 34
        for i in range(9):
            xx = x0 + ((i * 190 + t * (380 - j * 80)) % (x1 - x0 - 80))
            if j >= 1 and 700 < xx < 1230: continue
            S.arrow(d, (xx, base_y), (xx + 60, base_y), mix(BG, AIR, 0.9 - j * 0.2), 3, ka)
    # slider, slightly tilted: front edge higher
    lift = 8 * kin(T, 2.6, 1.0)
    d.polygon([(760, 420 - lift), (1220, 470 - lift), (1220, 600 - lift), (760, 580 - lift)], fill=F(HEAD, k), outline=F(TXT, k))
    tx(d, 990, 380, "slider (carries the head)", 30, HEAD, k)
    dot(d, 1200, 590 - lift, 9, AMBER, k)
    label(d, (1200, 592 - lift), (1340, 400), "read/write elements at the back", AMBER, kin(T, 3.2), 26)
    k3 = kin(T, 4.2)
    S.line(d, [(1240, 600 - lift), (1240, ys)], AMBER, 4, k3)
    label(d, (1240, 620), (1340, 470), "gap: a few nanometres", AMBER, k3, 30)
    k4 = kin(T, 5.6)
    card(d, 140, 290, 700, 420, CYAN, k4)
    tx(d, 420, 335, "lift from moving air", 30, CYAN, k4, "SemiBold")
    tx(d, 420, 380, "balanced by a light spring", 28, DIM, k4, "Medium")
    S.pill(d, (1640, 300), "not to scale", 22, DIM, kin(T, 2.0))

def s_scale(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 3 · MYTH 2", "How small is a few nanometres?", "A hair is tens of thousands of nanometres thick. Even a speck of smoke would be a boulder under the head.", t, dur)
    k = kin(T, 0.2)
    x0, x1, y0 = 360, 1720, 300
    # log scale: 1 nm .. 100,000 nm
    def X(nm): return x0 + (x1 - x0) * (math.log10(nm) / 5.0)
    d.line([x0, 780, x1, 780], fill=F(DIM, k), width=3)
    for e in range(6):
        xx = X(10 ** e)
        d.line([xx, 770, xx, 790], fill=F(DIM, k), width=3)
        tx(d, xx, 820, ["1 nm", "10 nm", "100 nm", "1 µm", "10 µm", "100 µm"][e], 26, DIM, k, "Medium")
    rows = [("human hair", 70000, TXT, 1.0, "≈ 50–100 µm"), ("dust speck", 5000, TXT, 2.2, "≈ a few µm and up"),
            ("smoke particle", 500, TXT, 3.4, "≈ 0.1–1 µm"), ("head gap", 3, AMBER, 4.8, "≈ a few nm")]
    for i, (s, nm, c, st, note) in enumerate(rows):
        kk = kin(T, st, 0.8)
        y = y0 + 20 + i * 115
        tx(d, x0 - 20, y + 30, s, 32, c, kin(T, st), "SemiBold", "rm")
        d.rectangle([x0, y + 10, x0 + (X(nm) - x0) * kk + 6, y + 50], fill=F(mix(PANEL, c, 0.7), kin(T, st)))
        tx(d, x0 + (X(nm) - x0) * kk + 24, y + 30, note, 26, c, kin(T, st + 0.6), "Medium", "lm")
    S.pill(d, (1600, 260), "log scale, typical sizes", 22, DIM, kin(T, 1.0))

def s_park(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 3 · MYTH 2", "Parking, crashes and clean air", "Power off, and the heads park on a ramp. A touch at full speed is a head crash: scraped coating, lost data.", t, dur)
    k = kin(T, 0.2)
    pk = kin(T, 1.0, 1.6)
    spin = t * 5.0 * (1 - 0.7 * pk)
    drive_top(d, 420, 560, 230, k, spin, 0.6, park=pk)
    tx(d, 420, 870 - 40, "heads parked on the ramp", 28, GREEN, kin(T, 2.6), "SemiBold")
    k2 = kin(T, 3.4)
    card(d, 1000, 290, 1800, 470, RED, k2)
    tx(d, 1400, 340, "head crash", 38, RED, k2)
    tx(d, 1400, 400, "touch at speed: scraped coating", 28, TXT, k2, "Medium")
    tx(d, 1400, 440, "data in that spot is lost", 28, DIM, k2, "Medium")
    k3 = kin(T, 5.0)
    card(d, 1000, 500, 1800, 650, CYAN, k3)
    tx(d, 1400, 550, "built in clean rooms, sealed", 32, CYAN, k3, "SemiBold")
    tx(d, 1400, 600, "dust is the enemy", 28, DIM, k3, "Medium")
    k4 = kin(T, 6.4)
    card(d, 1000, 680, 1800, 830, AMBER, k4)
    tx(d, 1400, 730, "some big drives are filled with helium", 30, AMBER, k4, "SemiBold")
    tx(d, 1400, 780, "less drag, room for more platters", 28, DIM, k4, "Medium")

def s_verdict2(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 3 · MYTH 2", "Does the head touch the disk?", "Not while it's working. It flies a few nanometres up, and parks off the disk when it stops.", t, dur)
    k = kin(T, 0.4)
    card(d, 260, 290, 900, 660, RED, k)
    tx(d, 580, 360, "touching", 40, RED, k)
    tx(d, 580, 430, "= a head crash", 32, TXT, k, "SemiBold")
    cross(d, 580, 560, 60, RED, kin(T, 1.4), 12)
    k2 = kin(T, 2.2)
    card(d, 1020, 290, 1660, 660, GREEN, k2)
    tx(d, 1340, 360, "flying", 40, GREEN, k2)
    tx(d, 1340, 430, "a few nm on moving air", 32, TXT, k2, "SemiBold")
    check(d, 1340, 560, 50, GREEN, kin(T, 3.0), 12)
    stamp(d, 960, 790, "MYTH 2: FALSE", RED, kin(T, 4.6, 0.4), 56)

# ======================= 4: finding your data =======================
def s_seek(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 4 · FINDING YOUR DATA", "Seek: swing to the track", "The voice coil motor swings the arm. Position marks written at the factory keep the head on track.", t, dur)
    k = kin(T, 0.2)
    cx, cy, R = 520, 570, 270
    sw = 0.5 + 0.5 * math.sin(clamp((T - 1.0) / 6.0) * math.pi * 3 - math.pi / 2)
    tr = 0.35 + 0.55 * sw
    platter(d, cx, cy, R, k, t * 4.0)
    # servo wedges: radial marks turning with the platter
    ks = kin(T, 3.0)
    for j in range(16):
        a = t * 4.0 + 2 * math.pi * j / 16
        d.line([cx + R * 0.3 * math.cos(a), cy + R * 0.3 * math.sin(a), cx + R * 0.95 * math.cos(a), cy + R * 0.95 * math.sin(a)], fill=F(GREEN, ks * 0.7), width=2)
    px, py, L = cx + R * 1.45, cy + R * 0.85, R * 1.42
    a = head_angle(px, py, L, cx, cy, R * tr)
    hx, hy = arm(d, px, py, L, a, k)
    label(d, (px + 40, py + 30), (1180, 760), "voice coil motor", AMBER, kin(T, 1.4))
    k2 = kin(T, 1.0)
    card(d, 1180, 290, 1800, 420, AMBER, k2)
    tx(d, 1490, 335, "a seek takes several ms", 32, AMBER, k2, "SemiBold")
    tx(d, 1490, 385, "typical, varies by drive and distance", 24, DIM, k2, "Medium")
    k3 = kin(T, 3.4)
    card(d, 1180, 460, 1800, 640, GREEN, k3)
    tx(d, 1490, 505, "servo marks (green)", 32, GREEN, k3, "SemiBold")
    tx(d, 1490, 550, "tell the head where it is", 28, TXT, k3, "Medium")
    tx(d, 1490, 595, "checked thousands of times a second", 24, DIM, k3, "Medium")

def s_wait(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 4 · FINDING YOUR DATA", "Then wait for it to come round", "On average, half a turn. At 7,200 rpm that's about 4.2 milliseconds, just waiting.", t, dur)
    k = kin(T, 0.2)
    cx, cy, R = 520, 570, 270
    rot = kin(T, 1.4, 5.0)
    ang = -math.pi * 1.0 * rot                 # half a turn
    platter(d, cx, cy, R, k, ang, tracks=0)
    r = R * 0.72
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=F(CYAN, k), width=3)
    # the wanted sector starts opposite the head and turns towards it
    a0 = math.degrees(math.pi + ang) - 6
    d.arc([cx - r - 14, cy - r - 14, cx + r + 14, cy + r + 14], a0 - 8, a0 + 8, fill=F(DATA, k), width=28)
    # head fixed at angle 0 (right side)
    d.rectangle([cx + r - 12, cy - 12, cx + r + 12, cy + 12], fill=F(HEAD, k))
    d.line([cx + r + 12, cy, cx + R + 120, cy], fill=F(METAL, k), width=12)
    tx(d, cx + R + 60, cy + 40, "head waits", 26, HEAD, k, "SemiBold")
    ms = 4.17 * rot
    k2 = kin(T, 1.0)
    card(d, 1100, 300, 1800, 470, DATA, k2)
    tx(d, 1450, 350, "waiting for your sector", 30, DATA, k2, "SemiBold")
    tx(d, 1450, 420, f"{ms:4.1f} ms", 48, TXT, k2, "Bold", mono=True)
    rows = [("one turn at 7,200 rpm", "≈ 8.3 ms", 3.0), ("average wait: half a turn", "≈ 4.2 ms", 4.2)]
    for i, (a, b, st) in enumerate(rows):
        kk = kin(T, st)
        y = 520 + i * 120
        card(d, 1100, y, 1800, y + 96, CYAN, kk)
        tx(d, 1130, y + 48, a, 28, TXT, kk, "Medium", "lm")
        tx(d, 1770, y + 48, b, 32, CYAN, kk, "Bold", "rm")

def s_slow(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 4 · FINDING YOUR DATA", "Why random reads are slow", "Seek plus wait: about ten milliseconds. A 3 GHz processor ticks thirty million times in that.", t, dur)
    k = kin(T, 0.2)
    x0, y0 = 200, 320
    sc = 110                                   # px per ms
    ks = kin(T, 0.6, 1.0)
    d.rectangle([x0, y0, x0 + 5.8 * sc * ks, y0 + 80], fill=F(mix(PANEL, AMBER, 0.6), k))
    tx(d, x0 + 5.8 * sc / 2, y0 + 40, "seek ~6 ms", 30, TXT, ks, "Bold")
    kw = kin(T, 1.8, 1.0)
    d.rectangle([x0 + 5.8 * sc, y0, x0 + 5.8 * sc + 4.2 * sc * kw, y0 + 80], fill=F(mix(PANEL, DATA, 0.6), kw))
    tx(d, x0 + 5.8 * sc + 2.1 * sc, y0 + 40, "wait ~4 ms", 30, TXT, kw, "Bold")
    tx(d, x0 + 10 * sc + 30, y0 + 40, "≈ 10 ms", 38, TXT, kin(T, 2.8), "Bold", "lm")
    tx(d, x0, y0 - 30, "one random read (example values)", 26, DIM, k, "Medium", "lm")
    k3 = kin(T, 3.4)
    card(d, 200, 470, 1000, 640, CYAN, k3)
    tx(d, 600, 520, "3 GHz × 10 ms", 32, DIM, k3, "Medium")
    tx(d, 600, 580, "= 30,000,000 ticks", 40, CYAN, k3, "Bold")
    k4 = kin(T, 5.0)
    card(d, 1060, 470, 1760, 640, GREEN, k4)
    tx(d, 1410, 520, "reading in a row is quicker", 30, GREEN, k4, "SemiBold")
    tx(d, 1410, 580, "up to a few hundred MB/s", 30, TXT, k4, "Medium")
    k5 = kin(T, 6.4)
    card(d, 200, 690, 1760, 830, AMBER, k5)
    tx(d, 980, 740, "an SSD has nothing to move:", 32, TXT, k5, "SemiBold")
    tx(d, 980, 790, "random reads often around a hundred times quicker", 30, AMBER, k5, "Medium")

# ======================= 5: myth 3 =======================
FILES = [("notes.txt", 2, CYAN), ("holiday.jpg", 5, DATA), ("song.mp3", 4, PURPLE), ("report.doc", 3, AMBER)]

def sectors(d, x0, y0, cols, cell, fill, k):
    for i, c in enumerate(fill):
        x, y = x0 + (i % cols) * cell, y0 + (i // cols) * cell
        d.rectangle([x, y, x + cell - 8, y + cell - 8], fill=F(mix(PANEL, c, 0.65) if c else PANEL, k), outline=F(LINE if c else mix(BG, LINE, 0.4), k), width=2)

def layout(deleted=False, overwrite=0):
    fill = []
    for (n, s, c) in FILES: fill += [c] * s
    fill += [None] * (24 - len(fill))
    return fill

def s_delete(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 5 · MYTH 3", "\"Deleting a file wipes the data\"", "Deleting usually just removes the file's entry from the index and marks its sectors as free.", t, dur)
    k = kin(T, 0.2)
    gone = kin(T, 3.0, 0.8)
    card(d, 160, 290, 820, 720, CYAN, k)
    tx(d, 490, 330, "the index (file system)", 30, CYAN, k)
    start = 0
    for i, (n, s, c) in enumerate(FILES):
        y = 400 + i * 70
        kk = k * (1 - gone if n == "holiday.jpg" else 1)
        tx(d, 200, y, n, 30, c, kk, "SemiBold", "lm", mono=True)
        tx(d, 780, y, f"sectors {start}–{start + s - 1}", 26, DIM, kk, "Medium", "rm")
        if n == "holiday.jpg" and gone > 0.01:
            d.line([200, y, 780, y], fill=F(RED, gone), width=4)
        start += s
    fill = layout()
    x0, y0, cell = 960, 300, 100
    sectors(d, x0, y0, 8, cell, fill, kin(T, 1.0))
    tx(d, x0 + 400, y0 + 3 * cell + 30, "the sectors on the platter", 28, DIM, kin(T, 1.0), "Medium")
    kf = kin(T, 4.2)
    for i in range(2, 7):
        x, y = x0 + (i % 8) * cell, y0 + (i // 8) * cell
        tx(d, x + 46, y + 46, "free", 22, TXT, kf, "Bold")
    k3 = kin(T, 5.4)
    card(d, 960, 680, 1760, 830, DATA, k3)
    tx(d, 1360, 730, "the photo's data is still there", 32, DATA, k3, "SemiBold")
    tx(d, 1360, 780, "only the entry is gone", 28, DIM, k3, "Medium")

def s_recover(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 5 · MYTH 3", "Until something writes over it", "Recovery tools scan for data in free space. New files gradually overwrite it, and then it's gone.", t, dur)
    k = kin(T, 0.2)
    fill = layout()
    x0, y0, cell = 300, 300, 110
    ow = int(kin(T, 4.4, 2.0) * 3)          # sectors 2..4 overwritten by a new file
    for i in range(2, 2 + ow): fill[i] = BLUE
    sectors(d, x0, y0, 8, cell, fill, k)
    sc = kin(T, 1.0, 2.4)
    if 0.01 < sc < 0.99:
        xx = x0 + sc * 8 * cell
        d.line([xx, y0 - 20, xx, y0 + 3 * cell + 10], fill=F(AMBER, 1), width=5)
    k2 = kin(T, 2.2)
    tx(d, x0 + 4 * cell, y0 + 3 * cell + 50, "recovery tool: \"photo found in free space\"", 30, AMBER, k2, "SemiBold")
    k3 = kin(T, 4.4)
    d.rectangle([x0 + 4 * cell - 360, 750, x0 + 4 * cell - 320, 790], fill=F(mix(PANEL, BLUE, 0.65), k3))
    tx(d, x0 + 4 * cell - 300, 770, "a new file", 28, BLUE, k3, "SemiBold", "lm")
    d.rectangle([x0 + 4 * cell + 40, 750, x0 + 4 * cell + 80, 790], fill=F(mix(PANEL, DATA, 0.65), k3))
    tx(d, x0 + 4 * cell + 100, 770, "what's left of the photo", 28, DATA, k3, "SemiBold", "lm")
    S.pill(d, (1640, 300), "illustrative", 22, DIM, kin(T, 1.4))

def s_erase(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 5 · MYTH 3", "How to really erase a drive", "Overwrite every sector, use the drive's own secure erase, or destroy it. SSDs work differently.", t, dur)
    items = [("overwrite every sector", "one full pass is generally enough on modern hard drives", CYAN),
             ("the drive's built-in secure erase", "a command the drive runs itself", GREEN),
             ("physical destruction", "for drives that hold very sensitive data", RED)]
    for i, (a, b, c) in enumerate(items):
        kk = kin(T, 0.6 + i * 1.6)
        y = 290 + i * 150
        card(d, 200, y, 1720, y + 124, c, kk)
        dot(d, 270, y + 62, 34, c, kk); tx(d, 270, y + 62, str(i + 1), 36, BG, kk, "Black")
        tx(d, 330, y + 42, a, 36, c, kk, "Bold", "lm")
        tx(d, 330, y + 90, b, 28, DIM, kk, "Medium", "lm")
    S.pill(d, (960, 790), "SSDs store data differently: use their own secure erase", 26, AMBER, kin(T, 5.6))

def s_verdict3(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 5 · MYTH 3", "Does deleting wipe the data?", "No. It frees the space. The data stays until it's overwritten.", t, dur)
    rows = [("delete / empty the bin", "frees the space", AMBER, 0.6), ("the data itself", "stays until overwritten", RED, 2.0), ("to really erase it", "overwrite or secure-erase", GREEN, 3.4)]
    for i, (a, b, c, st) in enumerate(rows):
        kk = kin(T, st)
        card(d, 260, 280 + i * 140, 1660, 390 + i * 140, c, kk)
        tx(d, 310, 335 + i * 140, a, 38, TXT, kk, "SemiBold", "lm")
        tx(d, 1610, 335 + i * 140, b, 38, c, kk, "Bold", "rm")
    stamp(d, 960, 790, "MYTH 3: FALSE", RED, kin(T, 5.0, 0.4), 56)

# ======================= scorecard, recap, end =======================
def s_score(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "", "Scorecard", "", t, dur)
    rows = [("\"Each bit is one tiny magnet\"", "HALF TRUE", AMBER, "up or down, yes; but many grains, read as a best guess"),
            ("\"The head touches the disk\"", "FALSE", RED, "it flies a few nanometres up on moving air"),
            ("\"Deleting a file wipes the data\"", "FALSE", RED, "it frees the space; the data stays until overwritten")]
    for i, (a, v, c, sub) in enumerate(rows):
        kk = kin(T, 0.4 + i * 1.8)
        y = 270 + i * 190
        card(d, 160, y, 1760, y + 160, c, kk)
        tx(d, 210, y + 55, a, 38, TXT, kk, "SemiBold", "lm")
        tx(d, 210, y + 112, sub, 28, DIM, kk, "Medium", "lm")
        S.pill(d, (1600, y + 80), v, 32, c, kin(T, 1.0 + i * 1.8))

def s_recap(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "RECAP", "How a hard drive stores your data", "Spinning platters, magnetised grains, a flying head, seek and wait, and deleting is not erasing.", t, dur)
    steps = [("Platters", "tracks and sectors, spinning", METAL), ("Grains", "magnetised up or down", UP), ("Flying", "a few nm on moving air", HEAD), ("Seek + wait", "milliseconds per random read", AMBER), ("Delete", "frees space, doesn't erase", RED)]
    for i, (a, b, c) in enumerate(steps):
        k = kin(T, 0.4 + i * 1.1); x = 110 + i * 345
        card(d, x, 300, x + 300, 700, c, k)
        dot(d, x + 150, 385, 44, c, k); tx(d, x + 150, 385, str(i + 1), 44, BG, k)
        tx(d, x + 150, 490, a, 40, TXT, k)
        for j, ln in enumerate(style.wrap(b, 15)): tx(d, x + 150, 560 + j * 40, ln, 29, DIM, k)
        if i < 4: S.arrow(d, (x + 304, 500), (x + 341, 500), TXT, 4, kin(T, 1.2 + i * 1.1))

def s_end(d, t, dur):
    T = tl(t, dur)
    k = kin(T, 0.3, 1.0)
    tx(d, W // 2, 400, "NEXT EPISODE", 34, CYAN, k)
    tx(d, W // 2, 500, "How does an MRI scanner", 68, TXT, k)
    tx(d, W // 2, 590, "see inside your body?", 68, TXT, k)
    tx(d, W // 2, 740, "Subscribe so you don't miss it", 36, DIM, kin(T, 2.0, 1.0), "Medium")

SCENES = [("01_hook", s_hook, 8), ("02_myths", s_myths, 8),
          ("03_inside", s_inside, 8), ("04_tracks", s_tracks, 8), ("05_speed", s_speed, 8),
          ("06_bits", s_bits, 8), ("07_grains", s_grains, 8), ("08_write", s_write, 8), ("09_read", s_read, 8),
          ("10_decode", s_decode, 8), ("11_verdict1", s_verdict1, 8),
          ("12_needle", s_needle, 8), ("13_air", s_air, 8), ("14_scale", s_scale, 8), ("15_park", s_park, 8), ("16_verdict2", s_verdict2, 8),
          ("17_seek", s_seek, 8), ("18_wait", s_wait, 8), ("19_slow", s_slow, 8),
          ("20_delete", s_delete, 8), ("21_recover", s_recover, 8), ("22_erase", s_erase, 8), ("23_verdict3", s_verdict3, 8),
          ("24_score", s_score, 8), ("25_recap", s_recap, 8), ("26_end", s_end, 6)]

NARRATION = {
 "01_hook": "Inside a hard drive, a disk is spinning so fast that its outer edge moves at highway speed. And just above it, a tiny head is flying, a few nanometres up. That gap is thousands of times thinner than a human hair. So how does this thing actually store your files?",
 "02_myths": "Today, we'll test three things a lot of people believe. One: each bit is one tiny magnet. Two: the head touches the disk, like a record needle. And three: deleting a file wipes the data. True or false? First, let's open the box.",
 "03_inside": "Step one: inside the box. The data lives on one or more platters. These are smooth disks of glass or aluminium, with a very thin magnetic coating. A spindle motor spins them. An arm swings across them, driven by a voice coil motor, and at its tip is the read write head. When the drive stops, the head parks on a little ramp.",
 "04_tracks": "The surface is organised into rings, called tracks. And unlike a vinyl record, they're separate rings, not one long spiral. Each track is cut into sectors. A sector traditionally held five hundred and twelve bytes, and modern drives mostly use four thousand and ninety six. Outer tracks are longer, so they hold more sectors.",
 "05_speed": "And the platters spin fast. Five thousand four hundred, or seven thousand two hundred revolutions per minute, are common. At seven thousand two hundred, the disk turns a hundred and twenty times every second, so one turn takes about eight milliseconds. On a three and a half inch disk, the outer edge moves at about a hundred and thirty kilometres an hour.",
 "06_bits": "Step two. Myth one: each bit is one tiny magnet. Zoom into one track, and you'll find a line of small regions, each magnetised one way or the other. Since the mid two thousands, drives have stood these regions upright, pointing up or down, which packs them closer. Older drives laid them flat, end to end.",
 "07_grains": "But look closer. The magnetic coating isn't one smooth material. It's made of tiny grains, each just a few nanometres across. One bit isn't one magnet. It's a whole group of grains, magnetised together. And because grains are irregular, the edges between bits are rough, not perfectly straight.",
 "08_write": "To write, the drive uses a tiny electromagnet in the head. Current flows through a coil, and makes a strong, focused magnetic field. Flip the direction of the current, and the field flips. As the track sweeps underneath, the grains below are set, up or down, region after region.",
 "09_read": "Reading uses a separate sensor, right next to the writer. Its electrical resistance changes with the magnetic field beneath it. So as the track goes by, out comes an analogue signal, wiggling up and down. But it's not a clean square wave. It's smeared, and it has noise on top.",
 "10_decode": "So the drive's electronics make a best guess. Signal processing works out the most likely string of bits. And because guesses are sometimes wrong, every sector also stores extra check bits. If a bit is read wrongly, the error correcting code spots it, and fixes it, before your computer ever sees it.",
 "11_verdict1": "So, myth one. Is each bit one tiny magnet? Partly. Bits really are stored as regions magnetised up or down. But each bit is a group of many grains, and reading it back is a careful best guess from a noisy signal, cleaned up with error correction. Verdict: half true.",
 "12_needle": "Step three. Myth two: the head touches the disk, like a record needle. A record needle really does ride in its groove. But a hard drive head must never touch the platter while it's spinning. Instead, it flies.",
 "13_air": "Here's how. The spinning disk drags a thin layer of air along with it. The head sits on a slider, shaped so that this moving air pushes it up, a bit like a tiny wing. A light spring pushes it back down. The two balance, and the slider rides on a cushion of air, just a few nanometres above the surface.",
 "14_scale": "How small is that? A human hair is around fifty to a hundred micrometres thick. That's tens of thousands of nanometres. A speck of dust, or even a particle of smoke, is far bigger than the gap. To the head, it would be like hitting a boulder.",
 "15_park": "That's why drives are assembled in clean rooms, and sealed. When the drive stops, the heads swing off onto a parking ramp. If a head does touch the spinning surface, that's a head crash. It can scrape the coating, and the data in that spot is lost. Some large drives are even filled with helium, which means less drag, and room for more platters.",
 "16_verdict2": "So, myth two. Does the head touch the disk? Not while it's working. It flies on moving air, a few nanometres up, and parks off the disk when it stops. Touching is the failure, not the design. Verdict: false.",
 "17_seek": "Step four: finding your data. First, the arm has to swing to the right track. That's called a seek. The voice coil motor moves it in a few milliseconds. To land precisely, the head reads position marks, written at the factory between the data, many thousands of times a second.",
 "18_wait": "Then, the drive has to wait for the right sector to come round. On average, that's half a turn. At seven thousand two hundred r p m, one turn is about eight point three milliseconds, so the average wait is about four point two milliseconds, just waiting.",
 "19_slow": "Add the seek and the wait, and one random read can take around ten milliseconds. That sounds quick, but a three gigahertz processor ticks thirty million times in that time. Reading data that sits in a row is much faster, up to a few hundred megabytes a second. An S S D has no moving parts, so its random reads are often around a hundred times quicker.",
 "20_delete": "Step five. Myth three: deleting a file wipes the data. When you delete a file, even when you empty the bin, the drive usually doesn't touch the data at all. The file system just removes the file's entry from its index, and marks those sectors as free space. The photo is still sitting there, on the platter.",
 "21_recover": "That's why recovery tools work. They scan the free space, looking for data that still makes sense. But the clock is ticking. Each new file you save may be written over those free sectors, and once the data is overwritten, it's gone.",
 "22_erase": "So how do you really erase a hard drive? Overwrite every sector. For modern hard drives, one full pass is generally considered enough. Or use the drive's own built in secure erase command. Or, for very sensitive data, destroy it. And S S Ds store data differently, so use their own secure erase.",
 "23_verdict3": "So, myth three. Does deleting a file wipe the data? No. Deleting frees the space, but the data stays until something writes over it. To really erase it, overwrite it, or use secure erase. Verdict: false.",
 "24_score": "Here's the scorecard. Each bit is one tiny magnet: half true. Bits are magnetised up or down, but each is many grains, read as a best guess. The head touches the disk: false. It flies. And deleting a file wipes the data: false. It just frees the space.",
 "25_recap": "Let's recap. Spinning platters hold rings of sectors. Each bit is a group of grains, magnetised up or down. The head flies a few nanometres above, on moving air. Finding data means a seek, then a wait. And deleting a file frees the space, but doesn't erase it.",
 "26_end": "Next episode: how does an M R I scanner see inside your body? Subscribe so you don't miss it.",
}
OUTPUT = "how_hard_drives_work_ep55_narrated.mp4"

def render(name, fn, dur): S.render_to("ep55", name, fn, dur)

if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(S.preview("ep55", SCENES))
