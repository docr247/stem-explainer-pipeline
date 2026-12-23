"""Tech 101, episode 52: How does a wind turbine turn wind into electricity?
(blades that work like wings, pitch and yaw control, gearbox or direct drive, the generator,
and why the blades are so long)
Style: blueprint. Format: what-happens-if (follow one gust of wind from the sky to your socket).
All turbines are generic shapes drawn in code; values marked 'example' or 'typical' on screen."""
import math, sys
import numpy as np
import style
from style import clamp, prog, mix

S = style.get("blueprint")
W, H, FPS = S.W, S.H, S.FPS
VOICE, SPEED, LANG = S.VOICE, S.SPEED, S.LANG
BG, PANEL, LINE, TXT, DIM = S.BG, S.PANEL, S.LINE, S.TXT, S.DIM
CYAN, AMBER, GREEN, RED, PURPLE, BLUE = S.ACCENT, S.HILITE, S.GOOD, S.BAD, S.EXTRA, S.BLUE
F = S.fade

# one colour per idea, the same in every scene
WIND = CYAN                 # moving air
BLADE = (214, 224, 244)     # blades / turbine body
LIFT = GREEN                # lift / useful force
THRUST = RED                # push back on the tower
POWER = AMBER               # electrical power
MAG = PURPLE                # magnets / generator
GEAR = BLUE                 # gears and shafts

BASE = 10.0
def tl(t, dur): return t * BASE / max(dur, 1e-6)
def kin(T, a, d=0.5): return prog(T, a, a + d)

# ---------------- small helpers ----------------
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

def axes(d, x0, y0, x1, y1, k=1.0, xl=None, yl=None):
    if k <= 0.01: return
    S.arrow(d, (x0, y1), (x1, y1), DIM, 4, k); S.arrow(d, (x0, y1), (x0, y0), DIM, 4, k)
    if xl: tx(d, x1, y1 + 36, xl, 26, DIM, k, "Medium", "rm")
    if yl: tx(d, x0 + 14, y0 - 8, yl, 26, DIM, k, "Medium", "lm")

def rot(px, py, a):
    c, s = math.cos(a), math.sin(a)
    return px * c - py * s, px * s + py * c

def wind_streaks(d, x0, x1, y0, y1, T, col=WIND, k=1.0, n=7, speed=1.0, seg=70, width=4, rows=None):
    """Moving dashes of air between x0..x1 on n rows."""
    if k <= 0.01: return
    span = x1 - x0
    rows = rows or [y0 + (y1 - y0) * (i + 0.5) / n for i in range(n)]
    for i, y in enumerate(rows):
        for j in range(3):
            off = ((T * 120 * speed + j * span / 3 + i * 53) % span)
            xa = x0 + off; xb = min(x1, xa + seg)
            fade = clamp(min(off / 60, (span - off) / 60))
            if xb > xa + 4: d.line([xa, y, xb, y], fill=F(col, k * fade), width=width)

# ---------------- turbine drawings ----------------
def chord(s):
    """Blade width along its length (s = 0 at hub, 1 at tip): widest near the root, tapering to the tip."""
    if s < 0.18: return 0.55 + 0.45 * (s / 0.18)
    return 1.0 - 0.78 * ((s - 0.18) / 0.82)

def blade_front(d, cx, cy, ang, L, wmax, col=BLADE, k=1.0, outline=None):
    ux, uy = math.sin(ang), -math.cos(ang)
    px, py = -uy, ux
    left, right = [], []
    for s in np.linspace(0.06, 1.0, 16):
        w = wmax * chord(s)
        bx, by = cx + ux * L * s, cy + uy * L * s
        left.append((bx + px * w * 0.35, by + py * w * 0.35))
        right.append((bx - px * w * 0.65, by - py * w * 0.65))
    pts = left + right[::-1]
    d.polygon(pts, fill=F(col, k))
    if outline: d.line(pts + [pts[0]], fill=F(outline, k), width=3)

def turbine_front(d, cx, hub_y, L, ang, k=1.0, ground=None, col=BLADE, tower=True, wmax=None):
    if k <= 0.01: return
    wmax = wmax or L * 0.11
    if tower:
        g = ground if ground is not None else hub_y + L * 1.7
        tw0, tw1 = L * 0.035, L * 0.07
        d.polygon([(cx - tw0, hub_y), (cx + tw0, hub_y), (cx + tw1, g), (cx - tw1, g)], fill=F(mix(BG, col, 0.75), k))
    for i in range(3):
        blade_front(d, cx, hub_y, ang + i * 2 * math.pi / 3, L, wmax, col, k)
    dot(d, cx, hub_y, max(6, L * 0.07), mix(col, BG, 0.15), k)
    dot(d, cx, hub_y, max(3, L * 0.03), mix(BG, col, 0.5), k)

def turbine_side(d, x, hub_y, L, k=1.0, ground=None, col=BLADE, nac=None, blade_k=1.0, feather=0.0):
    """Side view (wind from the left): tower, nacelle, nose cone, blades seen edge-on."""
    if k <= 0.01: return
    g = ground if ground is not None else hub_y + L * 1.7
    tw0, tw1 = L * 0.035, L * 0.07
    nl = nac or L * 0.38
    d.polygon([(x - tw0, hub_y), (x + tw0, hub_y), (x + tw1, g), (x - tw1, g)], fill=F(mix(BG, col, 0.75), k))
    d.rounded_rectangle([x - nl * 0.3, hub_y - L * 0.075, x + nl * 0.7, hub_y + L * 0.075], int(L * 0.03), fill=F(mix(BG, col, 0.85), k))
    nx = x - nl * 0.3
    d.ellipse([nx - L * 0.09, hub_y - L * 0.07, nx + L * 0.05, hub_y + L * 0.07], fill=F(col, k))
    bw = L * 0.05 * (1 - 0.7 * feather) + 3
    for sgn in (-1, 1):
        d.polygon([(nx - bw, hub_y), (nx + bw, hub_y), (nx + 3, hub_y + sgn * L), (nx - 3, hub_y + sgn * L)], fill=F(col, k * blade_k))

def airfoil(cx, cy, c, ang, thick=0.13, camber=0.045, n=26):
    """NACA-like aerofoil; leading edge at the start of the chord. ang = chord direction (radians, screen coords).
    Returns polygon points centred on the quarter chord."""
    up, lo = [], []
    p = 0.4
    for i in range(n + 1):
        xx = (1 - math.cos(math.pi * i / n)) / 2
        yt = 5 * thick * (0.2969 * math.sqrt(xx) - 0.126 * xx - 0.3516 * xx ** 2 + 0.2843 * xx ** 3 - 0.1015 * xx ** 4)
        yc = camber / p ** 2 * (2 * p * xx - xx ** 2) if xx < p else camber / (1 - p) ** 2 * ((1 - 2 * p) + 2 * p * xx - xx ** 2)
        up.append((xx, yc + yt)); lo.append((xx, yc - yt))
    pts = up + lo[::-1]
    out = []
    for (xx, yy) in pts:
        px, py = (xx - 0.25) * c, -yy * c       # screen y points down, so the camber side is "up" on screen
        rx, ry = rot(px, py, ang)
        out.append((cx + rx, cy + ry))
    return out

def foil(d, cx, cy, c, ang, col=BLADE, k=1.0, outline=None, **kw):
    if k <= 0.01: return
    pts = airfoil(cx, cy, c, ang, **kw)
    d.polygon(pts, fill=F(col, k))
    if outline: d.line(pts + [pts[0]], fill=F(outline, k), width=3)

def gear(d, cx, cy, r, teeth, a, col=GEAR, k=1.0, fill=None):
    if k <= 0.01: return
    pts = []
    tooth = r * 0.14
    for i in range(teeth * 4):
        th = a + 2 * math.pi * i / (teeth * 4)
        rr = r + (tooth if (i % 4) in (1, 2) else 0)
        pts.append((cx + rr * math.cos(th), cy + rr * math.sin(th)))
    d.polygon(pts, fill=F(fill or mix(BG, col, 0.35), k), outline=F(col, k))
    ring(d, cx, cy, r * 0.62, col, k, 3)
    dot(d, cx, cy, r * 0.16, col, k)
    # one spoke so the turning is visible
    d.line([cx, cy, cx + r * 0.6 * math.cos(a), cy + r * 0.6 * math.sin(a)], fill=F(col, k), width=5)

def sine(d, x0, x1, ymid, amp, cycles, phase, col, k=1.0, width=4, prog_k=1.0):
    if k <= 0.01: return
    xe = x0 + (x1 - x0) * clamp(prog_k)
    xs = np.linspace(x0, xe, 160)
    pts = [(x, ymid - amp * math.sin(2 * math.pi * cycles * (x - x0) / (x1 - x0) + phase)) for x in xs]
    if len(pts) > 1: d.line(pts, fill=F(col, k), width=width, joint="curve")

def house(d, x, y, s, col, k=1.0):
    if k <= 0.01: return
    d.polygon([(x - s, y), (x, y - s * 0.9), (x + s, y)], fill=F(col, k))
    d.rectangle([x - s * 0.75, y, x + s * 0.75, y + s * 1.1], fill=F(col, k))
    d.rectangle([x - s * 0.2, y + s * 0.45, x + s * 0.2, y + s * 1.1], fill=F(BG, k))

def pylon(d, x, y, h, col, k=1.0):
    if k <= 0.01: return
    c = F(col, k)
    d.line([x - h * 0.18, y, x, y - h, x + h * 0.18, y], fill=c, width=4)
    for f in (0.55, 0.8):
        yy = y - h * f
        d.line([x - h * 0.22, yy, x + h * 0.22, yy], fill=c, width=4)

def transformer(d, x, y, k=1.0, col=POWER):
    if k <= 0.01: return
    for dx in (-22, 22):
        for i in range(4):
            d.arc([x + dx - 16, y - 50 + i * 26, x + dx + 16, y - 50 + i * 26 + 26], 270 if dx < 0 else 90, 90 if dx < 0 else 270, fill=F(col, k), width=4)
    d.line([x - 3, y - 54, x - 3, y + 54], fill=F(col, k), width=3)
    d.line([x + 3, y - 54, x + 3, y + 54], fill=F(col, k), width=3)

def power_of(v):
    """Example power curve, as a fraction of rated power: cut-in 3, rated 12, cut-out 25 m/s."""
    if v < 3 or v > 25: return 0.0
    if v >= 12: return 1.0
    return (v ** 3 - 27) / (12 ** 3 - 27)

# ======================= chapter 0 =======================
def s_hook(d, t, dur):
    T = tl(t, dur)
    k = kin(T, 0.1)
    cx, hy, L = 470, 440, 250
    ang = T * 0.55
    wind_streaks(d, 90, 900, 260, 760, T, WIND, 0.5 * k, 6, 0.9)
    turbine_front(d, cx, hy, L, ang, k, ground=820)
    # trace the tip
    tipx, tipy = cx + L * math.sin(ang), hy - L * math.cos(ang)
    k2 = kin(T, 1.4)
    if k2 > 0.01:
        d.arc([cx - L - 6, hy - L - 6, cx + L + 6, hy + L + 6], 0, 360, fill=F(mix(BG, AMBER, 0.35), k2), width=2)
        dot(d, tipx, tipy, 12, AMBER, k2)
    tx(d, 1360, 320, "it looks slow...", 52, TXT, kin(T, 1.0))
    tx(d, 1360, 410, "but the tips move at", 40, DIM, kin(T, 2.4), "Medium")
    tx(d, 1360, 500, "≈ 79 m/s  ≈ 283 km/h", 60, AMBER, kin(T, 3.2), "Black")
    S.pill(d, (1360, 590), "example: 50 m blade, 15 turns a minute", 24, DIM, kin(T, 3.8))
    k3 = kin(T, 5.4)
    card(d, 1000, 650, 1720, 770, CYAN, k3)
    tx(d, 1360, 710, "so how does that become electricity?", 34, CYAN, k3, "SemiBold")
    S.chrome(d, "", "", "Giant blades turning lazily. But the tips can be moving at close to 300 km/h.", t, dur)

def s_cover(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "", "Follow one gust: from the sky to your socket", "Six stops: the wind, the blades, the steering, the gearbox, the generator, and the grid.", t, dur)
    steps = [("1", "The wind", "how much energy?", WIND), ("2", "The blades", "wings, not sails", LIFT), ("3", "Steering", "yaw and pitch", CYAN),
             ("4", "Gearbox", "slow to fast", GEAR), ("5", "Generator", "magnets and coils", MAG), ("6", "Why so big?", "length and height", AMBER)]
    for i, (n, a, b, c) in enumerate(steps):
        kk = kin(T, 0.5 + i * 0.9)
        x = 110 + i * 285
        card(d, x, 300, x + 255, 700, c, kk)
        dot(d, x + 127, 390, 44, c, kk); tx(d, x + 127, 390, n, 46, BG, kk, "Black")
        tx(d, x + 127, 500, a, 36, TXT, kk)
        for j, ln in enumerate(style.wrap(b, 14)): tx(d, x + 127, 570 + j * 40, ln, 28, DIM, kk, "Medium")
        if i < 5: S.arrow(d, (x + 258, 500), (x + 282, 500), TXT, 4, kin(T, 1.0 + i * 0.9))

# ======================= 1: the wind =======================
def s_air(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 1 · THE WIND", "Moving air has mass", "A cubic metre of air weighs about 1.2 kg. Moving air carries kinetic energy: ½ m v².", t, dur)
    k = kin(T, 0.2)
    # a cube of air drifting to the right
    off = (T * 40) % 260
    x0, y0, s = 220 + off, 360, 240
    dz = 70
    c = F(mix(BG, WIND, 0.3), k); o = F(WIND, k)
    d.polygon([(x0, y0), (x0 + s, y0), (x0 + s + dz, y0 - dz), (x0 + dz, y0 - dz)], fill=c, outline=o)
    d.polygon([(x0 + s, y0), (x0 + s + dz, y0 - dz), (x0 + s + dz, y0 + s - dz), (x0 + s, y0 + s)], fill=F(mix(BG, WIND, 0.2), k), outline=o)
    d.rectangle([x0, y0, x0 + s, y0 + s], fill=F(mix(BG, WIND, 0.4), k), outline=o, width=3)
    tx(d, x0 + s / 2, y0 + s / 2 - 22, "1 m³ of air", 34, TXT, k)
    tx(d, x0 + s / 2, y0 + s / 2 + 26, "≈ 1.2 kg", 40, WIND, kin(T, 1.2), "Black")
    wind_streaks(d, 120, 820, 300, 720, T, WIND, 0.45 * k, 5, 1.2)
    S.pill(d, (480, 760), "sea level, ordinary temperature", 22, DIM, kin(T, 1.6))
    k2 = kin(T, 2.6)
    card(d, 1060, 290, 1780, 470, AMBER, k2)
    tx(d, 1420, 345, "kinetic energy", 34, DIM, k2, "Medium")
    tx(d, 1420, 412, "E = ½ · m · v²", 54, AMBER, k2, "Bold", mono=True)
    k3 = kin(T, 4.4)
    card(d, 1060, 520, 1780, 760, CYAN, k3)
    tx(d, 1420, 575, "every second, a whole column", 32, TXT, k3, "SemiBold")
    tx(d, 1420, 620, "of air flows through the rotor", 32, TXT, k3, "SemiBold")
    # column of air through a disc
    dot_k = kin(T, 5.2)
    d.ellipse([1180, 650, 1220, 740], outline=F(BLADE, dot_k), width=4)
    d.rectangle([1200, 650, 1200 + 380 * kin(T, 5.4, 1.5), 740], fill=F(mix(BG, WIND, 0.3), dot_k))
    d.ellipse([1180, 650, 1220, 740], outline=F(BLADE, dot_k), width=4)
    tx(d, 1640, 695, "length = v × 1 s", 26, WIND, kin(T, 6.6), "SemiBold")

def s_cube(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 1 · THE WIND", "Power grows with the cube of wind speed", "Double the wind speed and the power goes up eight times. Speed matters enormously.", t, dur)
    k = kin(T, 0.2)
    card(d, 140, 280, 900, 470, AMBER, k)
    tx(d, 520, 350, "P = ½ · ρ · A · v³", 60, AMBER, k, "Bold", mono=True)
    tx(d, 520, 425, "ρ air density · A swept area · v wind speed", 26, DIM, kin(T, 1.0), "Medium")
    k2 = kin(T, 2.0)
    tx(d, 520, 540, "more air per second  ×  more energy in each kilogram", 26, TXT, k2, "SemiBold")
    tx(d, 520, 590, "v   ×   v²   =   v³", 46, CYAN, kin(T, 2.8), "Bold", mono=True)
    # bars
    bx0, by1 = 1080, 770
    axes(d, bx0, 290, 1800, by1, kin(T, 3.2), None, "power (relative)")
    tx(d, 1440, by1 + 75, "wind speed", 26, DIM, kin(T, 3.2), "Medium")
    data = [("5 m/s", 1, 4.0), ("10 m/s", 8, 5.2), ("15 m/s", 27, 6.4)]
    for i, (lab, v, st) in enumerate(data):
        kk = kin(T, st, 0.8)
        x = bx0 + 90 + i * 210
        h = 430 * v / 27 * kk
        if h > 5: d.rectangle([x, by1 - h, x + 140, by1 - 4], fill=F(mix(BG, AMBER, 0.75), kin(T, st)))
        tx(d, x + 70, by1 - h - 30, f"× {v}", 36, AMBER, kin(T, st + 0.4))
        tx(d, x + 70, by1 + 30, lab, 26, DIM, kin(T, st), "Medium")

def s_betz(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 1 · THE WIND", "You can't take all of it", "Air must keep flowing out the back. The theoretical limit is 16/27, about 59% (the Betz limit).", t, dur)
    k = kin(T, 0.2)
    # stream tube: narrow upstream, wide downstream, rotor disc in the middle
    rx = 620
    for sgn in (-1, 1):
        pts = []
        for x in np.linspace(150, 1080, 60):
            u = (x - rx) / 260
            half = 120 + 55 * (1 + math.tanh(u * 1.6))
            pts.append((x, 530 + sgn * half))
        S.line(d, pts, WIND, 4, k)
    d.ellipse([rx - 22, 530 - 178, rx + 22, 530 + 178], outline=F(BLADE, k), width=6)
    tx(d, rx, 300, "rotor", 28, BLADE, k, "SemiBold")
    for i, (x0, spd, lab) in enumerate([(200, 1.4, "fast"), (760, 0.7, "slower, wider")]):
        kk = kin(T, 1.2 + i * 1.0)
        wind_streaks(d, x0, x0 + 300, 470, 590, T, WIND, kk, 3, spd, 50)
        tx(d, x0 + 150, 700 if i == 0 else 660, lab, 30, WIND, kk, "SemiBold")
    tx(d, 620, 810, "stop the air completely and nothing more could flow in", 26, DIM, kin(T, 3.0), "Medium")
    bars = [("energy in the wind", 1.0, DIM, 3.6), ("Betz limit (theory)", 16 / 27, AMBER, 4.6), ("good rotor at its best", 0.48, GREEN, 5.8)]
    for i, (lab, v, c, st) in enumerate(bars):
        kk = kin(T, st, 0.7)
        y = 330 + i * 140
        tx(d, 1180, y, lab, 30, TXT, kin(T, st), "SemiBold", "lm")
        d.rectangle([1180, y + 30, 1180 + 450 * v * kk, y + 72], fill=F(mix(BG, c, 0.8), kin(T, st)))
        tx(d, 1790, y + 51, {0: "100%", 1: "≈ 59%", 2: "≈ 45–50%"}[i], 30, c, kin(T, st + 0.5), "Bold", "rm")
    S.pill(d, (1460, 760), "typical peak values, not a specific model", 22, DIM, kin(T, 6.6))

# ======================= 2: the blades =======================
def s_sail(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 2 · THE BLADES", "Not a sail: a wing", "A flat paddle is just pushed, and can't move faster than the wind. A wing-shaped blade gets lift.", t, dur)
    k = kin(T, 0.2)
    card(d, 130, 270, 900, 800, RED, k)
    tx(d, 515, 320, "pushed (drag)", 38, RED, k)
    # paddle pushed by wind
    px = 560 + 40 * math.sin(T * 0.8)
    wind_streaks(d, 170, px - 30, 400, 640, T, WIND, k, 4, 1.0, 50)
    d.rectangle([px - 10, 380, px + 10, 660], fill=F(BLADE, k))
    S.arrow(d, (px + 20, 520), (px + 150, 520), RED, 7, kin(T, 1.2))
    tx(d, 515, 730, "paddle can't go faster than the wind", 28, DIM, kin(T, 1.8), "Medium")
    k2 = kin(T, 3.0)
    card(d, 1020, 270, 1790, 800, GREEN, k2)
    tx(d, 1405, 320, "lifted (like a wing)", 38, GREEN, k2)
    wind_streaks(d, 1060, 1750, 0, 0, T, WIND, k2, 4, 1.4, 60, rows=[430, 480, 600, 650])
    foil(d, 1400, 540, 380, math.radians(-8), BLADE, k2)
    S.arrow(d, (1380, 520), (1380, 380), LIFT, 8, kin(T, 4.2))
    tx(d, 1460, 400, "lift", 34, LIFT, kin(T, 4.2), "Bold", "lm")
    tx(d, 1405, 730, "blade tips move several times faster than the wind", 26, DIM, kin(T, 5.4), "Medium")

def s_apparent(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 2 · THE BLADES", "What the blade feels", "Wind from the front plus the blade's own motion: a slanted wind. Lift turns the rotor and pushes the tower.", t, dur)
    k = kin(T, 0.2)
    ox, oy = 640, 560            # blade section
    vw, vb = 260, 300           # illustrative lengths
    th = math.atan2(vb, vw)
    # wind vector
    k1 = kin(T, 0.6)
    S.arrow(d, (ox - 330, oy - 280), (ox - 330 + vw, oy - 280), WIND, 7, k1)
    tx(d, ox - 330 + vw / 2, oy - 315, "wind", 30, WIND, k1)
    # blade motion: blade moves up the screen, so the air seems to come down at it
    k2 = kin(T, 1.6)
    S.arrow(d, (ox + 230, oy + 150), (ox + 230, oy - 150), BLADE, 7, k2)
    tx(d, ox + 260, oy, "blade moves", 28, BLADE, k2, "SemiBold", "lm")
    # apparent wind
    k3 = kin(T, 2.8)
    sx, sy = ox - 300 * math.cos(th), oy - 300 * math.sin(th)
    S.arrow(d, (sx - 40, sy - 46), (ox - 70 * math.cos(th), oy - 70 * math.sin(th)), AMBER, 8, k3)
    tx(d, 150, 430, "slanted", 28, AMBER, k3, "Bold", "lm")
    tx(d, 150, 468, "'apparent' wind", 28, AMBER, k3, "Bold", "lm")
    foil(d, ox, oy, 260, th - math.radians(6), BLADE, k)
    # lift, perpendicular to the apparent wind, and its two parts
    k4 = kin(T, 4.2)
    L = 230
    lx, ly = math.sin(th), -math.cos(th)
    S.arrow(d, (ox, oy), (ox + L * lx, oy + L * ly), LIFT, 8, k4)
    tx(d, ox + L * lx + 20, oy + L * ly - 20, "lift", 34, LIFT, k4, "Bold", "lm")
    k5 = kin(T, 5.4)
    S.arrow(d, (ox, oy), (ox, oy + L * ly), LIFT, 5, k5)
    S.arrow(d, (ox, oy), (ox + L * lx, oy), THRUST, 5, k5)
    card(d, 1150, 330, 1790, 470, LIFT, k5)
    tx(d, 1470, 375, "this part turns the rotor", 32, LIFT, k5, "SemiBold")
    tx(d, 1470, 425, "(along the blade's motion)", 26, DIM, k5, "Medium")
    k6 = kin(T, 6.6)
    card(d, 1150, 520, 1790, 660, THRUST, k6)
    tx(d, 1470, 565, "this part pushes the tower", 32, THRUST, k6, "SemiBold")
    tx(d, 1470, 615, "(downwind: thrust)", 26, DIM, k6, "Medium")
    S.pill(d, (1470, 730), "illustrative arrows, not to scale", 22, DIM, kin(T, 7.4))

def s_twist(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 2 · THE BLADES", "Why the blade is twisted", "The tip moves much faster than the root, so each part meets the air at a different slant.", t, dur)
    k = kin(T, 0.2)
    # the blade lying flat, root on the left
    x0, x1, yb = 160, 1060, 400
    pts_up, pts_lo = [], []
    for s in np.linspace(0.0, 1.0, 30):
        x = x0 + (x1 - x0) * s
        w = 90 * chord(max(0.06, s))
        pts_up.append((x, yb - w * 0.4)); pts_lo.append((x, yb + w * 0.6))
    d.polygon(pts_up + pts_lo[::-1], fill=F(BLADE, k))
    tx(d, x0, yb + 110, "root", 28, DIM, k, "SemiBold")
    tx(d, x1, yb + 110, "tip", 28, DIM, k, "SemiBold")
    stations = [(0.2, 1.0, 46, 2.0), (0.55, 2.7, 25, 3.4), (0.95, 4.6, 9, 4.8)]
    for (s, spd, pitch, st) in stations:
        kk = kin(T, st)
        x = x0 + (x1 - x0) * s
        dot(d, x, yb, 8, AMBER, kk)
        S.line(d, [(x, yb + 20), (x, 570)], mix(BG, AMBER, 0.6), 3, kk)
        # section seen end-on, at its own angle to the rotation plane
        foil(d, x, 660, 150 * chord(s) + 50, math.radians(pitch), BLADE, kk, AMBER)
        S.arrow(d, (x - 60, 770), (x - 60 + 40 * spd, 770), mix(BG, BLADE, 0.8), 5, kk)
    k2 = kin(T, 5.8)
    card(d, 1180, 290, 1790, 470, AMBER, k2)
    tx(d, 1485, 340, "root: moves slowly", 32, TXT, k2, "SemiBold")
    tx(d, 1485, 400, "set at a steep angle", 32, AMBER, k2, "SemiBold")
    k3 = kin(T, 6.8)
    card(d, 1180, 510, 1790, 690, AMBER, k3)
    tx(d, 1485, 560, "tip: moves fast", 32, TXT, k3, "SemiBold")
    tx(d, 1485, 620, "set nearly flat, and narrower", 32, AMBER, k3, "SemiBold")
    tx(d, 1485, 750, "arrows: blade speed (illustrative)", 24, DIM, kin(T, 7.4), "Medium")

def s_three(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 2 · THE BLADES", "Why three blades?", "Three is the usual compromise: smooth and balanced, without paying for blades that add little.", t, dur)
    opts = [(2, "two blades", "must spin faster, noisier;", "uneven loads as it turns", RED), (3, "three blades", "smooth and balanced;", "the usual choice", GREEN), (5, "many blades", "more cost and weight", "for little extra energy", RED)]
    for i, (n, a, b, c, col) in enumerate(opts):
        kk = kin(T, 0.4 + i * 1.6)
        x = 130 + i * 570
        card(d, x, 280, x + 520, 800, col, kk)
        cx, cy = x + 260, 470
        ang = T * (0.9 if n == 2 else 0.6 if n == 3 else 0.35)
        for j in range(n):
            blade_front(d, cx, cy, ang + j * 2 * math.pi / n, 140, 22, BLADE, kk)
        dot(d, cx, cy, 14, BLADE, kk)
        tx(d, cx, 660, a, 38, col, kk)
        tx(d, cx, 715, b, 28, TXT, kk, "Medium")
        tx(d, cx, 755, c, 28, TXT, kk, "Medium")

# ======================= 3: steering =======================
def s_yaw(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 3 · STEERING", "Turning to face the wind (yaw)", "Sensors on top measure the wind's direction. Yaw motors turn the whole nacelle to face it.", t, dur)
    k = kin(T, 0.2)
    # top view: wind from the left, nacelle swinging to face it
    cx, cy = 600, 540
    wind_streaks(d, 140, 1060, 300, 790, T, WIND, 0.6 * k, 6, 1.0)
    yaw = math.radians(35) * (1 - kin(T, 2.0, 3.0))
    tx(d, 600, 270, "seen from above", 28, DIM, k, "Medium")
    def P(px, py): rx, ry = rot(px, py, yaw); return (cx + rx, cy + ry)
    d.polygon([P(-60, -50), P(200, -50), P(200, 50), P(-60, 50)], fill=F(mix(BG, BLADE, 0.8), k))
    d.polygon([P(-110, -36), P(-60, -50), P(-60, 50), P(-110, 36)], fill=F(BLADE, k))
    # rotor seen from above: a line through the nose
    d.line([P(-90, -230), P(-90, 230)], fill=F(BLADE, k), width=12)
    ring(d, cx, cy, 30, DIM, k, 3)
    # wind vane on top
    vk = kin(T, 1.0)
    d.line([P(150, 0), (P(150, 0)[0] + 70, P(150, 0)[1])], fill=F(AMBER, vk), width=5)
    d.polygon([(P(150, 0)[0] + 70, P(150, 0)[1] - 18), (P(150, 0)[0] + 70, P(150, 0)[1] + 18), (P(150, 0)[0] + 100, P(150, 0)[1])], fill=F(AMBER, vk))
    tx(d, 600, 830 - 30, "the rotor ends up square to the wind", 26, DIM, kin(T, 5.2), "Medium")
    items = [("wind vane: direction", AMBER, 1.2), ("anemometer: speed", CYAN, 2.2), ("yaw motors turn the nacelle", GREEN, 3.2)]
    for i, (s, c, st) in enumerate(items):
        kk = kin(T, st)
        card(d, 1180, 300 + i * 150, 1790, 410 + i * 150, c, kk)
        tx(d, 1220, 355 + i * 150, s, 32, c, kk, "SemiBold", "lm")
    S.pill(d, (1485, 770), "big turbines face into the wind, rotor in front", 22, DIM, kin(T, 6.0))

def s_pitch(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 3 · STEERING", "Twisting each blade (pitch)", "Motors at the root turn each blade on its long axis: catch more wind, or spill some.", t, dur)
    k = kin(T, 0.2)
    states = [("light wind", "angled to catch the most", 8, GREEN), ("strong wind", "turned to spill some", 30, AMBER), ("storm", "feathered: edge-on, parked", 84, RED)]
    for i, (a, b, ang, col) in enumerate(states):
        kk = kin(T, 0.6 + i * 1.8)
        x = 130 + i * 570
        card(d, x, 280, x + 520, 790, col, kk)
        tx(d, x + 260, 330, a, 38, col, kk)
        wind_streaks(d, x + 30, x + 490, 0, 0, T, WIND, kk * 0.8, 3, 0.6 + i * 0.6, 40, rows=[430, 540, 650])
        # rotation-plane reference line
        S.line(d, [(x + 260, 400), (x + 260, 700)], mix(BG, DIM, 0.6), 2, kk)
        a_now = math.radians(-90 + ang) if i == 0 else math.radians(-90 + 8 + (ang - 8) * kin(T, 1.2 + i * 1.8, 1.0))
        foil(d, x + 260, 550, 220, a_now, BLADE, kk)
        tx(d, x + 260, 740, b, 28, TXT, kk, "Medium")
    tx(d, 960, 830 - 20, "blade sections seen from the tip; wind from the left; grey line: rotation plane", 22, DIM, kin(T, 6.4), "Medium")

def s_curve(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 3 · STEERING", "The power curve", "Starts at about 3 m/s, full power near 12, then shuts down above about 25 m/s.", t, dur)
    k = kin(T, 0.2)
    x0, y0, x1, y1 = 220, 300, 1400, 760
    axes(d, x0, y0, x1, y1, k, None, "power")
    tx(d, (x0 + x1) / 2, y1 + 72, "wind speed (m/s)", 26, DIM, k, "Medium")
    def X(v): return x0 + (x1 - x0 - 40) * v / 30
    def Y(p): return y1 - (y1 - y0 - 60) * p
    for v in (0, 5, 10, 15, 20, 25, 30):
        tx(d, X(v), y1 + 30, str(v), 24, DIM, k, "Medium")
    pk = kin(T, 0.8, 4.0)
    vmax = 30 * pk
    pts = []
    for v in np.linspace(0, vmax, 300):
        pts.append((X(v), Y(power_of(v))))
    if len(pts) > 1: d.line(pts, fill=F(AMBER, k), width=6, joint="curve")
    dashed_y = Y(1.0)
    for xx in range(int(x0), int(x1), 30): d.line([xx, dashed_y, xx + 14, dashed_y], fill=F(mix(BG, DIM, 0.6), k), width=2)
    tx(d, X(18.5), dashed_y + 30, "rated (full) power", 24, DIM, k, "Medium")
    marks = [(3, "cut-in ≈ 3", 1.6, CYAN), (12, "rated ≈ 12", 3.0, GREEN), (25, "cut-out ≈ 25", 4.6, RED)]
    for v, lab, st, c in marks:
        kk = kin(T, st)
        S.line(d, [(X(v), y1), (X(v), Y(1.0) - 10)], mix(BG, c, 0.6), 3, kk)
        if v == 3: tx(d, X(v) + 14, Y(0.55), lab, 26, c, kk, "Bold", "lm")
        else: tx(d, X(v), Y(1.0) - 40, lab, 26, c, kk)
    k2 = kin(T, 5.6)
    card(d, 1480, 300, 1800, 450, AMBER, k2)
    tx(d, 1640, 350, "below rated:", 28, DIM, k2, "Medium")
    tx(d, 1640, 400, "rises like v³", 32, AMBER, k2)
    k3 = kin(T, 6.6)
    card(d, 1480, 480, 1800, 630, GREEN, k3)
    tx(d, 1640, 530, "above rated:", 28, DIM, k3, "Medium")
    tx(d, 1640, 580, "pitch holds it flat", 32, GREEN, k3)
    S.pill(d, (1640, 700), "example turbine", 24, DIM, kin(T, 7.2))

# ======================= 4: the nacelle =======================
def s_slow(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 4 · THE NACELLE", "A slow rotor, a fast generator", "The rotor turns about 10 to 20 times a minute. A typical generator wants well over 1,000.", t, dur)
    k = kin(T, 0.2)
    # cut-away nacelle (side view), wind from the left
    nx0, nx1, ny0, ny1 = 330, 1500, 380, 640
    d.rounded_rectangle([nx0, ny0, nx1, ny1], 40, fill=F(mix(BG, PANEL, 0.8), k), outline=F(BLADE, k), width=4)
    d.ellipse([170, 400, 380, 620], fill=F(BLADE, k))
    d.polygon([(250, 420), (290, 420), (280, 290), (262, 290)], fill=F(BLADE, k))
    d.polygon([(250, 600), (290, 600), (280, 730), (262, 730)], fill=F(BLADE, k))
    d.rectangle([880, ny1, 960, 790], fill=F(mix(BG, BLADE, 0.7), k))
    parts = [(380, 640, "main shaft", GEAR, 1.0, 40), (660, 960, "gearbox", GEAR, 2.0, 120), (960, 1080, "fast shaft", GEAR, 3.0, 20), (1080, 1330, "generator", MAG, 3.8, 110), (1350, 1470, "converter", POWER, 4.6, 80)]
    for (a, b, lab, c, st, hh) in parts:
        kk = kin(T, st)
        d.rounded_rectangle([a, 510 - hh / 2, b, 510 + hh / 2], 10, fill=F(mix(BG, c, 0.5), kk), outline=F(c, kk), width=3)
        tx(d, (a + b) / 2, 510 - hh / 2 - 28 if hh > 50 else 510 + 60, lab, 26, c, kk, "SemiBold")
    k2 = kin(T, 5.6)
    card(d, 330, 680, 840, 790, CYAN, k2)
    tx(d, 585, 735, "rotor: ≈ 10–20 turns a minute", 28, CYAN, k2, "SemiBold")
    k3 = kin(T, 6.4)
    card(d, 1000, 680, 1500, 790, MAG, k3)
    tx(d, 1250, 735, "generator: often ≈ 1,000–1,800", 28, MAG, k3, "SemiBold")
    tx(d, 1680, 510, "typical", 26, DIM, kin(T, 6.8), "Medium")
    tx(d, 1680, 545, "values", 26, DIM, kin(T, 6.8), "Medium")

def s_gearbox(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 4 · THE NACELLE", "The gearbox multiplies the speed", "A big gear drives a small one, stage after stage. Example: 15 turns a minute × 100 = 1,500.", t, dur)
    k = kin(T, 0.2)
    a = T * 0.25
    R1, R2 = 190, 64
    gear(d, 420, 540, R1, 30, a, GEAR, k)
    gear(d, 420 + R1 + R2 + 10, 540, R2, 10, -a * R1 / R2 + 0.3, AMBER, kin(T, 0.8))
    tx(d, 420, 790, "big gear: slow", 28, GEAR, k, "SemiBold")
    tx(d, 420 + R1 + R2 + 10, 650, "small: ≈ 3× faster", 28, AMBER, kin(T, 0.8), "SemiBold")
    stages = [("stage 1", "× 5", 2.4), ("stage 2", "× 5", 3.4), ("stage 3", "× 4", 4.4)]
    for i, (s, m, st) in enumerate(stages):
        kk = kin(T, st)
        x = 960 + i * 270
        card(d, x, 300, x + 230, 440, GEAR, kk)
        tx(d, x + 115, 340, s, 26, DIM, kk, "Medium")
        tx(d, x + 115, 395, m, 44, GEAR, kk, "Black")
        if i < 2: S.arrow(d, (x + 232, 370), (x + 268, 370), TXT, 4, kin(T, st + 0.4))
    k2 = kin(T, 5.6)
    card(d, 960, 490, 1770, 620, AMBER, k2)
    tx(d, 1365, 555, "15 rpm  ×  100  =  1,500 rpm", 46, AMBER, k2, "Bold", mono=True)
    S.pill(d, (1365, 680), "example numbers; designs vary", 24, DIM, kin(T, 6.4))
    tx(d, 1365, 760, "gearboxes take huge forces, so they need care", 28, DIM, kin(T, 7.0), "Medium")

def s_direct(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 4 · THE NACELLE", "Or skip the gearbox: direct drive", "A wide generator with many magnet poles turns at rotor speed. Fewer moving parts, more size and weight.", t, dur)
    k = kin(T, 0.2)
    cx, cy, R = 540, 545, 230
    a = T * 0.18
    # stator coils (fixed, outside)
    for i in range(36):
        th = 2 * math.pi * i / 36
        x, y = cx + (R + 30) * math.cos(th), cy + (R + 30) * math.sin(th)
        d.ellipse([x - 9, y - 9, x + 9, y + 9], outline=F(POWER, k), width=3)
    ring(d, cx, cy, R + 52, DIM, k, 3)
    # rotor with many alternating magnets
    n = 32
    for i in range(n):
        th0 = a + 2 * math.pi * i / n
        th1 = th0 + 2 * math.pi / n * 0.85
        col = MAG if i % 2 == 0 else BLUE
        pts = [(cx + R * math.cos(th0), cy + R * math.sin(th0)), (cx + R * math.cos(th1), cy + R * math.sin(th1)),
               (cx + (R - 40) * math.cos(th1), cy + (R - 40) * math.sin(th1)), (cx + (R - 40) * math.cos(th0), cy + (R - 40) * math.sin(th0))]
        d.polygon(pts, fill=F(col, kin(T, 0.6)))
    ring(d, cx, cy, R - 40, LINE, k, 3)
    dot(d, cx, cy, 30, BLADE, k)
    S.pill(d, (cx, 280), "N and S magnets alternate", 24, MAG, kin(T, 1.4))
    items = [("no gearbox: fewer moving parts", GREEN, 2.4), ("many poles: plenty of output at low speed", CYAN, 3.6), ("but wide, heavy, and lots of magnet material", RED, 4.8)]
    for i, (s, c, st) in enumerate(items):
        kk = kin(T, st)
        card(d, 960, 300 + i * 150, 1790, 410 + i * 150, c, kk)
        tx(d, 1000, 355 + i * 150, s, 30, c, kk, "SemiBold", "lm")
    tx(d, 1375, 770, "both designs are common today", 28, DIM, kin(T, 6.0), "Medium")

# ======================= 5: the generator =======================
def s_faraday(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 5 · THE GENERATOR", "Moving magnets make electricity", "A magnet sweeping past a coil pushes current back and forth: alternating current (Faraday's law).", t, dur)
    k = kin(T, 0.2)
    cx, cy = 470, 540
    a = T * 1.6
    # coil (two windings either side)
    for sgn in (-1, 1):
        x = cx + sgn * 190
        for i in range(6):
            d.ellipse([x - 40, cy - 110 + i * 36, x + 40, cy - 110 + i * 36 + 30], outline=F(POWER, k), width=4)
    d.line([cx - 190, cy + 110, cx - 190, 760, 900, 760], fill=F(POWER, k), width=4)
    d.line([cx + 190, cy + 110, cx + 190, 720, 900, 720], fill=F(POWER, k), width=4)
    # rotating bar magnet
    ux, uy = math.cos(a), math.sin(a)
    px, py = -uy, ux
    Lm, Wm = 120, 34
    n_pts = [(cx, cy), (cx + ux * Lm + px * Wm, cy + uy * Lm + py * Wm), (cx + ux * Lm - px * Wm, cy + uy * Lm - py * Wm)]
    def half(sg, col):
        d.polygon([(cx + px * Wm, cy + py * Wm), (cx - px * Wm, cy - py * Wm),
                   (cx + sg * ux * Lm - px * Wm, cy + sg * uy * Lm - py * Wm), (cx + sg * ux * Lm + px * Wm, cy + sg * uy * Lm + py * Wm)], fill=F(col, k))
    half(1, RED); half(-1, BLUE)
    tx(d, cx + ux * 80, cy + uy * 80, "N", 34, TXT, k)
    tx(d, cx - ux * 80, cy - uy * 80, "S", 34, TXT, k)
    tx(d, cx, 340, "spun by the shaft", 28, DIM, k, "Medium")
    # output trace, in step with the magnet
    k2 = kin(T, 1.6)
    axes(d, 1020, 330, 1780, 770, k2, "time", "voltage")
    mid = 550
    span_c = 2.5
    xs = np.linspace(1020, 1760, 200)
    pts = [(x, mid - 150 * math.cos(a - 2 * math.pi * span_c * (1760 - x) / 740)) for x in xs]
    if k2 > 0.01: d.line(pts, fill=F(POWER, k2), width=5, joint="curve")
    d.line([1020, mid, 1760, mid], fill=F(mix(BG, DIM, 0.5), k2), width=2)
    S.pill(d, (1400, 300 - 0), "faster spin → higher voltage and frequency", 22, DIM, kin(T, 3.4))

def s_converter(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 5 · THE GENERATOR", "Matching the grid's rhythm", "The rotor's speed changes with the wind, but the grid runs at a fixed 50 or 60 Hz. Power electronics fix that.", t, dur)
    k = kin(T, 0.2)
    boxes = [(140, "generator", "speed varies", MAG, 0.2), (700, "rectifier", "AC → DC", POWER, 1.6), (1260, "inverter", "DC → AC", GREEN, 3.2)]
    for (x, a, b, c, st) in boxes:
        kk = kin(T, st)
        card(d, x, 300, x + 460, 420, c, kk)
        tx(d, x + 230, 340, a, 36, c, kk)
        tx(d, x + 230, 390, b, 28, DIM, kk, "Medium")
    for x in (600, 1160):
        S.arrow(d, (x + 4, 360), (x + 96, 360), TXT, 5, kin(T, 1.0 if x == 600 else 2.6))
    # waveforms below each box
    k1 = kin(T, 0.8)
    xs = np.linspace(160, 580, 200)
    ph = 0; pts = []
    for x in xs:
        f = 2.2 + 1.6 * math.sin((x - 160) / 420 * math.pi * 1.5 + T * 0.4)
        ph += f * (xs[1] - xs[0]) / 420 * 2 * math.pi
        pts.append((x, 600 - 100 * math.sin(ph)))
    if k1 > 0.01: d.line(pts, fill=F(MAG, k1), width=5, joint="curve")
    tx(d, 370, 750, "wobbly frequency", 28, MAG, k1, "SemiBold")
    k2 = kin(T, 2.2)
    d.line([720, 560, 1140, 560], fill=F(POWER, k2), width=6)
    tx(d, 930, 750, "steady DC", 28, POWER, k2, "SemiBold")
    k3 = kin(T, 3.8)
    sine(d, 1280, 1700, 600, 100, 4, T * 2, GREEN, k3, 5)
    tx(d, 1490, 750, "exactly 50 or 60 Hz, in step", 28, GREEN, k3, "SemiBold")
    S.pill(d, (960, 815), "many designs convert all of the power; others only part of it", 22, DIM, kin(T, 5.4))

def s_grid(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 5 · THE GENERATOR", "Up to the grid", "A transformer raises the voltage, so the same power needs less current and less is lost as heat.", t, dur)
    k = kin(T, 0.2)
    gy = 700
    d.line([100, gy, 1820, gy], fill=F(mix(BG, LINE, 0.8), k), width=3)
    turbine_front(d, 220, 360, 110, T * 0.6, k, ground=gy)
    tx(d, 220, gy + 40, "often < 1,000 V", 24, DIM, k, "SemiBold")
    k2 = kin(T, 1.4)
    transformer(d, 560, 600, k2)
    tx(d, 560, gy + 40, "transformer", 26, POWER, k2, "SemiBold")
    tx(d, 560, gy + 76, "→ tens of kV", 24, DIM, k2, "SemiBold")
    k3 = kin(T, 2.6)
    S.line(d, [(250, 640), (510, 640)], POWER, 4, k2)
    # cable to a substation, then pylons, then a house
    S.line(d, [(610, 640), (900, 640)], POWER, 4, k3)
    card(d, 900, 560, 1100, gy, POWER, k3)
    tx(d, 1000, 630, "substation", 24, POWER, k3, "SemiBold")
    k4 = kin(T, 3.6)
    for i, x in enumerate((1220, 1440, 1660)):
        pylon(d, x, gy, 240, BLADE, k4)
    S.line(d, [(1100, 590), (1220, 500), (1440, 500), (1660, 500), (1760, 590)], POWER, 3, k4)
    house(d, 1770, 640, 50, BLADE, kin(T, 4.4))
    # flow dots along the route
    route = [(250, 640), (510, 640), (610, 640), (900, 640), (1100, 590), (1220, 500), (1440, 500), (1660, 500), (1760, 590)]
    kd = kin(T, 4.8)
    if kd > 0.01:
        segs = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(route[:-1], route[1:])]
        tot = sum(segs)
        for j in range(8):
            u = ((T * 0.12 + j / 8) % 1) * tot
            for (a_, b_), Ls in zip(zip(route[:-1], route[1:]), segs):
                if u <= Ls:
                    f = u / Ls; dot(d, a_[0] + (b_[0] - a_[0]) * f, a_[1] + (b_[1] - a_[1]) * f, 7, AMBER, kd); break
                u -= Ls
    k5 = kin(T, 5.6)
    card(d, 760, 270, 1760, 400, AMBER, k5)
    tx(d, 1260, 310, "same power, higher voltage → lower current", 32, AMBER, k5, "SemiBold")
    tx(d, 1260, 360, "heat lost in cables grows with current²", 28, DIM, k5, "Medium")

# ======================= 6: why so big =======================
def s_length(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 6 · WHY SO BIG?", "Longer blades sweep much more air", "Swept area grows with the square of blade length: double the length, four times the power.", t, dur)
    k = kin(T, 0.2)
    cx1, cy = 380, 540
    L1 = 110
    d.ellipse([cx1 - L1, cy - L1, cx1 + L1, cy + L1], fill=F(mix(BG, WIND, 0.25), k), outline=F(WIND, k), width=3)
    turbine_front(d, cx1, cy, L1, T * 0.5, k, tower=False)
    tx(d, cx1, cy + L1 + 50, "length L", 30, TXT, k, "SemiBold")
    tx(d, cx1, cy + L1 + 95, "area × 1", 34, WIND, k)
    k2 = kin(T, 1.8)
    cx2, L2 = 960, 220
    d.ellipse([cx2 - L2, cy - L2, cx2 + L2, cy + L2], fill=F(mix(BG, WIND, 0.25), k2), outline=F(WIND, k2), width=3)
    turbine_front(d, cx2, cy, L2, T * 0.32, k2, tower=False)
    tx(d, cx2 + L2 + 30, cy + 140, "length 2L", 30, TXT, k2, "SemiBold", "lm")
    tx(d, cx2 + L2 + 30, cy + 190, "area × 4", 40, WIND, kin(T, 2.6), "Black", "lm")
    k3 = kin(T, 3.8)
    card(d, 1300, 280, 1800, 440, AMBER, k3)
    tx(d, 1550, 330, "A = π · L²", 46, AMBER, k3, "Bold", mono=True)
    tx(d, 1550, 395, "power grows with swept area", 28, DIM, k3, "Medium")
    k4 = kin(T, 5.2)
    card(d, 1300, 480, 1800, 640, CYAN, k4)
    tx(d, 1550, 530, "the largest offshore blades", 28, TXT, k4, "SemiBold")
    tx(d, 1550, 585, "are longer than a football pitch", 28, CYAN, k4, "SemiBold")
    S.pill(d, (1550, 700), "illustrative sizes", 22, DIM, kin(T, 6.0))

def s_height(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 6 · WHY SO BIG?", "Taller towers reach better wind", "Near the ground, friction slows the air. Higher up, wind is faster and steadier, and power goes as v³.", t, dur)
    k = kin(T, 0.2)
    gy = 780
    d.rectangle([100, gy, 1000, gy + 14], fill=F(mix(BG, GREEN, 0.4), k))
    for i, (x, h) in enumerate([(160, 40), (210, 60), (840, 50), (930, 34)]):
        d.polygon([(x - 24, gy), (x, gy - h), (x + 24, gy)], fill=F(mix(BG, GREEN, 0.6), k))
    turbine_side(d, 700, 410, 150, k, ground=gy)
    # wind profile arrows: longer higher up
    for i in range(8):
        y = gy - 40 - i * 58
        Lw = 70 + 260 * (1 - math.exp(-(i + 0.6) / 2.6))
        kk = kin(T, 0.8 + i * 0.25)
        S.arrow(d, (150, y), (150 + Lw, y), WIND, 5, kk)
    tx(d, 290, 270, "wind speed vs height", 26, DIM, kin(T, 2.6), "Medium")
    k2 = kin(T, 3.6)
    card(d, 1120, 290, 1790, 470, AMBER, k2)
    tx(d, 1455, 340, "just 10% faster wind:", 32, TXT, k2, "SemiBold")
    tx(d, 1455, 405, "1.1³ ≈ 1.33 → +33% power", 40, AMBER, kin(T, 4.4), "Bold", mono=True)
    k3 = kin(T, 5.6)
    card(d, 1120, 520, 1790, 680, CYAN, k3)
    tx(d, 1455, 570, "steadier wind up high also means", 28, TXT, k3, "SemiBold")
    tx(d, 1455, 620, "smoother loads on the blades", 28, CYAN, k3, "SemiBold")
    S.pill(d, (1455, 740), "illustrative profile; it depends on the site", 22, DIM, kin(T, 6.4))

def s_storm(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 6 · WHY SO BIG?", "Built to survive storms, not to work in them", "Above about 25 m/s, the blades turn edge-on and a brake holds the rotor: parked.", t, dur)
    k = kin(T, 0.2)
    slow = 1 - kin(T, 1.5, 3.0)
    ang = 1.2 * T * slow + 0.6
    wind_streaks(d, 100, 1050, 280, 780, T, WIND, 0.7 * k, 9, 2.6, 110, 5)
    turbine_front(d, 500, 420, 240, ang, k, ground=800, wmax=26 * (1 - 0.5 * kin(T, 1.5, 2.0)) + 6)
    stamp(d, 1440, 760, "PARKED", RED, kin(T, 4.8, 0.4), 44)
    items = [("pitch blades edge-on (feathered)", AMBER, 1.6), ("rotor slows almost to a stop", CYAN, 2.8), ("brake holds it; nacelle keeps facing the wind", GREEN, 4.0)]
    for i, (s, c, st) in enumerate(items):
        kk = kin(T, st)
        card(d, 1080, 300 + i * 140, 1800, 400 + i * 140, c, kk)
        tx(d, 1110, 350 + i * 140, s, 30, c, kk, "SemiBold", "lm")
    S.pill(d, (1440, 268), "typical cut-out; designs vary", 22, DIM, kin(T, 6.0))

def s_capacity(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 6 · WHY SO BIG?", "Not full power all the time", "Wind comes and goes. Over a year, many turbines give a quarter to a half of their full-power output.", t, dur)
    k = kin(T, 0.2)
    x0, y0, x1, y1 = 200, 300, 1300, 760
    axes(d, x0, y0, x1, y1, k, "an example week (hours)", "output")
    vals = [0.15, 0.32, 0.6, 0.95, 1.0, 0.82, 0.55, 0.3, 0.1, 0.05, 0.2, 0.45, 0.7, 0.66, 0.4, 0.22, 0.12, 0.28, 0.5, 0.38, 0.18, 0.08, 0.14, 0.36, 0.58, 0.48, 0.3, 0.2]
    n = len(vals)
    bw = (x1 - x0 - 60) / n
    for i, v in enumerate(vals):
        kk = kin(T, 0.6 + i * 0.12, 0.4)
        bx = x0 + 20 + i * bw
        if 400 * v * kk > 4: d.rectangle([bx, y1 - 400 * v * kk, bx + bw - 6, y1 - 3], fill=F(mix(BG, POWER, 0.7), kk))
    full = y1 - 400
    for xx in range(x0, x1 - 40, 28): d.line([xx, full, xx + 14, full], fill=F(DIM, k), width=2)
    tx(d, x1 - 40, full - 24, "full power", 24, DIM, k, "Medium", "rm")
    mean = sum(vals) / n
    km = kin(T, 4.4)
    ym = y1 - 400 * mean
    d.line([x0, ym, x1 - 40, ym], fill=F(GREEN, km), width=5)
    S.pill(d, (1120, ym - 44), f"average ≈ {round(mean * 100)}%", 26, GREEN, km)
    k2 = kin(T, 5.4)
    card(d, 1380, 300, 1800, 520, GREEN, k2)
    tx(d, 1590, 350, "capacity factor", 34, GREEN, k2)
    tx(d, 1590, 410, "often ≈ 25–50%", 36, TXT, k2)
    tx(d, 1590, 465, "depends on the site", 26, DIM, k2, "Medium")
    k3 = kin(T, 6.6)
    card(d, 1380, 560, 1800, 720, CYAN, k3)
    tx(d, 1590, 610, "windy sites, like out at sea,", 26, TXT, k3, "SemiBold")
    tx(d, 1590, 660, "are often at the high end", 26, CYAN, k3, "SemiBold")

# ======================= recap, end =======================
def s_recap(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "RECAP", "From one gust to your socket", "Wind energy, caught by wing-shaped blades, steered, sped up, turned into AC, and sent to the grid.", t, dur)
    steps = [("Wind", "½ρAv³, up to 59%", WIND), ("Blades", "lift, not push", LIFT), ("Steering", "yaw + pitch", CYAN),
             ("Gearbox", "or direct drive", GEAR), ("Generator", "magnets, coils, converter", MAG), ("Grid", "transformer up", POWER)]
    for i, (a, b, c) in enumerate(steps):
        k = kin(T, 0.4 + i * 1.0); x = 90 + i * 295
        card(d, x, 300, x + 260, 690, c, k)
        dot(d, x + 130, 385, 42, c, k); tx(d, x + 130, 385, str(i + 1), 42, BG, k)
        tx(d, x + 130, 490, a, 38, TXT, k)
        for j, ln in enumerate(style.wrap(b, 14)): tx(d, x + 130, 560 + j * 40, ln, 28, DIM, k, "Medium")
        if i < 5: S.arrow(d, (x + 263, 490), (x + 292, 490), TXT, 4, kin(T, 1.0 + i * 1.0))

def s_end(d, t, dur):
    T = tl(t, dur)
    k = kin(T, 0.3, 1.0)
    tx(d, W // 2, 380, "NEXT EPISODE", 34, CYAN, k)
    tx(d, W // 2, 480, "How do USB and Ethernet cables", 64, TXT, k)
    tx(d, W // 2, 570, "carry fast data without errors?", 64, TXT, k)
    tx(d, W // 2, 720, "Subscribe so you don't miss it", 36, DIM, kin(T, 2.0, 1.0), "Medium")

SCENES = [("01_hook", s_hook, 8), ("02_cover", s_cover, 8),
          ("03_air", s_air, 8), ("04_cube", s_cube, 8), ("05_betz", s_betz, 8),
          ("06_sail", s_sail, 8), ("07_apparent", s_apparent, 8), ("08_twist", s_twist, 8), ("09_three", s_three, 8),
          ("10_yaw", s_yaw, 8), ("11_pitch", s_pitch, 8), ("12_curve", s_curve, 8),
          ("13_slow", s_slow, 8), ("14_gearbox", s_gearbox, 8), ("15_direct", s_direct, 8),
          ("16_faraday", s_faraday, 8), ("17_converter", s_converter, 8), ("18_grid", s_grid, 8),
          ("19_length", s_length, 8), ("20_height", s_height, 8), ("21_storm", s_storm, 8), ("22_capacity", s_capacity, 8),
          ("23_recap", s_recap, 8), ("24_end", s_end, 6)]

NARRATION = {
 "01_hook": "From a distance, a wind turbine's blades seem to turn lazily. But on a big turbine, with blades fifty metres long turning fifteen times a minute, the tips are moving at nearly eighty metres per second. That's close to three hundred kilometres an hour. So how does that motion become the electricity in your wall socket?",
 "02_cover": "Let's follow one gust of wind, from the sky to your socket, in six stops. The energy in the wind. Why the blades are really wings. How the turbine steers. The gearbox. The generator. And why everything is so enormous.",
 "03_air": "Step one: the wind. Air feels like nothing, but it has mass. A cubic metre of air at sea level weighs about one point two kilograms. When it moves, it carries kinetic energy: one half, m, v squared. And every second, a whole column of that moving air flows through the circle swept by the blades.",
 "04_cube": "That gives the most important formula in wind power. Power equals one half, times air density, times the swept area, times the wind speed cubed. Why cubed? Faster wind brings more air through every second, and each kilogram of it carries more energy. So doubling the wind speed gives eight times the power. Tripling it gives twenty-seven times.",
 "05_betz": "But a turbine can never catch all of that energy. If it stopped the air completely, the air would pile up behind it, and no fresh wind could flow in. So the air has to slow down, spread out, and keep moving. Physics sets the maximum at sixteen twenty-sevenths, about fifty-nine percent: the Betz limit. A good modern rotor, at its best, typically captures around forty-five to fifty percent.",
 "06_sail": "Step two: the blades. Here's the surprise. A turbine blade isn't pushed along like a sail or a paddle. Something that's simply pushed can never move faster than the wind pushing it. Instead, each blade is shaped like an aeroplane wing. Air flowing around it creates lift, and lift lets the tips race along at several times the speed of the wind.",
 "07_apparent": "Imagine riding on a blade. The wind comes from straight ahead, but you're also moving sideways, fast. Add the two together, and the blade feels one slanted wind. Lift acts at right angles to that slanted wind. Part of it pulls the blade around, and turns the rotor. The other part pushes the whole turbine backwards. That's called thrust, and the tower has to be strong enough to take it.",
 "08_twist": "That's why a blade is twisted. Near the hub, the blade moves slowly, so the wind it feels comes mostly from the front, and that part is set at a steep angle. Out at the tip, it moves many times faster, so its wind comes almost from the side, and the tip is set nearly flat, and narrower. Each slice is angled for the wind it actually meets.",
 "09_three": "Why three blades? With two, the rotor must spin faster to catch the same energy, which is noisier, and the loads get uneven as the turbine turns. With more than three, you pay for heavy, expensive blades that add very little energy. Three is the usual compromise: smooth, balanced, and efficient.",
 "10_yaw": "Step three: steering. The wind keeps changing direction, so the turbine has to follow it. On top of the nacelle, the housing behind the blades, sensors measure the wind. A wind vane reads its direction, and an anemometer reads its speed. When the wind shifts, yaw motors slowly turn the whole nacelle, until the rotor faces square into the wind.",
 "11_pitch": "The blades can turn too. Motors at the root of each blade twist it around its long axis. This is called pitch. In light wind, the blades are angled to catch as much as possible. In strong wind, they turn to spill some of it, so the turbine doesn't overload. And in a storm, they turn edge-on to the wind. That's called feathering.",
 "12_curve": "Put it together, and you get the power curve. Below about three metres per second, there isn't enough wind to bother. Above that cut-in speed, power climbs steeply, roughly with the cube of the wind speed. Around twelve metres per second, the turbine reaches full rated power, and pitch control holds it there. Above about twenty-five, it shuts down to protect itself. These are typical example numbers.",
 "13_slow": "Step four: inside the nacelle. Here's a problem. The rotor turns slowly, roughly ten to twenty times a minute on a typical large turbine, and even slower on the biggest ones. But a typical generator works best at well over a thousand turns a minute. Something has to bridge that gap.",
 "14_gearbox": "One answer is a gearbox. A big gear drives a smaller, faster one, and several stages in a row multiply the speed. For example, a rotor turning fifteen times a minute, through a ratio of one hundred, spins the generator at fifteen hundred. Gearboxes handle enormous forces, so they need careful design and maintenance.",
 "15_direct": "The other answer is to skip the gearbox. This is called direct drive. The generator turns at the rotor's slow speed, so to make useful power it needs many magnet poles around a wide ring. Fewer moving parts, but a bigger, heavier generator, with a lot of magnet material. Both designs are common today.",
 "16_faraday": "Step five: the generator. This is where motion finally becomes electricity. When a magnet sweeps past a coil of wire, the changing magnetic field pushes the electrons in the wire, first one way, then the other. That's Faraday's law of induction, and it gives alternating current. Spin it faster, and the voltage and the frequency both go up.",
 "17_converter": "But the wind keeps changing, so the rotor's speed changes, and so does the generator's frequency. The grid, though, runs at a fixed fifty or sixty hertz, depending on the country. So power electronics step in. A rectifier turns the wobbly alternating current into direct current, and an inverter builds fresh alternating current, at exactly the grid's frequency, and in step with it. Some designs convert all of the power this way, others only part of it.",
 "18_grid": "The generator's output is often below a thousand volts. A transformer steps that up to tens of thousands of volts. Why? For the same power, a higher voltage means a lower current, and the heat wasted in cables grows with the square of the current. From there, cables carry the power to a substation, onto the grid, and on to your home.",
 "19_length": "Step six: why is everything so big? Remember, power depends on the area the blades sweep. That area grows with the square of the blade length. Double the length, and you sweep four times the area, so you catch about four times the power. That's why blades keep getting longer. On the largest offshore turbines, a single blade can be longer than a football pitch.",
 "20_height": "Height matters too. Near the ground, trees, buildings and hills slow the air down. Higher up, the wind is usually faster and steadier. And because power goes with the cube of the wind speed, a small gain makes a big difference: wind just ten percent faster carries about thirty-three percent more power.",
 "21_storm": "So what happens in a storm? A turbine is built to survive winds far stronger than it works in. Above its cut-out speed, typically around twenty-five metres per second, the blades pitch edge-on, so they stop making lift. The rotor slows almost to a stop, a brake holds it, and the turbine waits it out, parked.",
 "22_capacity": "And because the wind comes and goes, a turbine isn't at full power most of the time. Some hours it's flat out, some hours it barely turns. Over a whole year, many turbines produce somewhere around a quarter to a half of what they would at full power, nonstop. That's called the capacity factor. Windy sites, like out at sea, are often at the higher end.",
 "23_recap": "Let's recap the journey. Moving air carries energy that grows with the cube of its speed, and at most about fifty-nine percent can be caught. Wing-shaped blades turn it into lift. Yaw and pitch steer the rotor. A gearbox, or a direct drive generator, bridges the slow speed. Magnets and coils make alternating current, power electronics match the grid, and a transformer sends it on its way.",
 "24_end": "Next episode: how do U S B and Ethernet cables carry fast data without errors? Subscribe so you don't miss it.",
}
OUTPUT = "how_wind_turbines_work_ep52_narrated.mp4"

def render(name, fn, dur): S.render_to("ep52", name, fn, dur)

if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(S.preview("ep52", SCENES))
