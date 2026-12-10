"""Tech 101, episode 40: How does an induction hob heat the pan but not the glass?
(eddy currents and magnetic fields)
Style: blueprint. Format: what-happens-if (press the power button, then follow the energy into the pan)."""
import math, sys, random
import style
from style import clamp, prog, mix

S = style.get("blueprint")
W, H, FPS = S.W, S.H, S.FPS
VOICE, SPEED, LANG = S.VOICE, S.SPEED, S.LANG
BG, PANEL, LINE, TXT, DIM = S.BG, S.PANEL, S.LINE, S.TXT, S.DIM
CYAN, AMBER, GREEN, RED, PURPLE, BLUE = S.ACCENT, S.HILITE, S.GOOD, S.BAD, S.EXTRA, S.BLUE
F = S.fade

# one colour per idea, the same in every scene
COPPER = (226, 130, 74)     # the coil
FIELD = CYAN                # magnetic field
EDDY = AMBER                # swirling current in the pan
HOT = (255, 90, 60)         # heat
GLASS = (110, 190, 190)     # glass
METAL = (132, 148, 186)     # the pan
WATER = (64, 130, 220)
MAINS = PURPLE              # electricity in

BASE = 10.0
def tl(t, dur): return t * BASE / max(dur, 1e-6)
def kin(T, a, d=0.5): return prog(T, a, a + d)

# ---------------- drawing helpers ----------------
def dot(d, x, y, r, col, k=1.0):
    if k > 0.01: d.ellipse([x - r, y - r, x + r, y + r], fill=F(col, k))

def ring(d, x, y, r, col, k=1.0, width=4, sq=1.0):
    if k > 0.01 and r > 1: d.ellipse([x - r, y - r * sq, x + r, y + r * sq], outline=F(col, k), width=width)

def tx(d, x, y, s, size=30, col=TXT, k=1.0, w="Bold", a="mm"): S.text(d, (x, y), s, size, col, w, a, k=k)

def wavy(d, x0, x1, y, amp, cycles, col, k=1.0, ph=0.0, width=5, rect=False):
    if k <= 0.01: return
    n, pts = 160, []
    for i in range(n + 1):
        u = i / n
        v = math.sin(2 * math.pi * cycles * u - ph)
        if rect: v = abs(v)
        pts.append((x0 + (x1 - x0) * u, y - amp * v))
    d.line(pts, fill=F(col, k), width=width, joint="curve")

def rise(d, x, y, T, k=1.0, col=HOT, n=3, gap=70, L=80, amp=9, width=6):
    """Wavy heat lines rising from (x, y), n side by side."""
    if k <= 0.01: return
    for i in range(n):
        x0 = x + (i - (n - 1) / 2) * gap
        pts = [(x0 + amp * math.sin(j * 0.55 + T * 4 + i), y - j * L / 16) for j in range(17)]
        d.line(pts, fill=F(col, k * (0.65 + 0.35 * math.sin(T * 3 + i))), width=width, joint="curve")
        tx_, ty = pts[-1]
        d.polygon([(tx_, ty - 18), (tx_ - 11, ty + 4), (tx_ + 11, ty + 4)], fill=F(col, k))

def pan(d, cx, y, w, h, k=1.0, heat=0.0, T=0.0, water=0.6, boil=0.0, handle=True, col=METAL, steam=False):
    """Cutaway side view of a pan; y is the underside of the base."""
    if k <= 0.01: return
    x0, x1, th = cx - w / 2, cx + w / 2, max(16, w * 0.045)
    if water > 0:
        wy = y - th - (h - th) * water
        d.rectangle([x0 + 8, wy, x1 - 8, y - th], fill=F(mix(BG, WATER, 0.55), k))
        rnd = random.Random(5)
        for i in range(int(26 * boil)):
            ph = (T * 0.5 * (0.6 + rnd.random()) + rnd.random()) % 1.0
            dot(d, x0 + 24 + rnd.random() * (w - 48), y - th - 8 - ph * (y - th - wy - 12), 4 + 5 * ph, mix(WATER, TXT, 0.6), k * 0.9)
        if steam and boil > 0.05:
            for i in range(5):
                ph = (T * 0.3 + i / 5) % 1.0
                dot(d, cx + (i - 2) * w * 0.16 + 10 * math.sin(T * 2 + i), y - h - 10 - 70 * ph, 10 + 12 * ph, mix(BG, TXT, 0.35 * (1 - ph)), k * boil)
    d.rectangle([x0, y - h, x0 + 12, y], fill=F(col, k))
    d.rectangle([x1 - 12, y - h, x1, y], fill=F(col, k))
    d.rounded_rectangle([x0, y - th, x1, y], 5, fill=F(mix(col, HOT, clamp(heat)), k))
    if heat > 0.05: d.rectangle([x0 + 6, y - 6, x1 - 6, y], fill=F(mix(col, (255, 190, 90), clamp(heat)), k))
    if handle: d.rounded_rectangle([x1, y - h + 18, x1 + w * 0.42, y - h + 46], 12, fill=F(mix(BG, METAL, 0.6), k))

def glass(d, x0, x1, y, k=1.0, warm=0.0, th=26, label=None):
    """The glass-ceramic top: y is its upper surface."""
    if k <= 0.01: return
    d.rectangle([x0, y, x1, y + th], fill=F(mix(mix(BG, GLASS, 0.45), HOT, warm * 0.35), k), outline=F(GLASS, k), width=3)
    if label: tx(d, x1 + 18, y + th / 2, label, 28, GLASS, k, a="lm")

def coil_side(d, cx, y, w, k=1.0, amp=0.0, n=7, r=13, ferrite=True, gap=46):
    """Cross-section of the flat coil: wire going into the page on one side, out of it on the other."""
    if k <= 0.01: return
    for side in (-1, 1):
        for i in range(n):
            x = cx + side * (gap + i * (w / 2 - gap) / max(1, n - 1))
            c = mix(mix(BG, COPPER, 0.65), (255, 220, 160), abs(amp))
            dot(d, x, y, r, c, k)
            if amp * side < -0.1: dot(d, x, y, r * 0.35, BG, k)
            elif amp * side > 0.1:
                q = r * 0.5
                d.line([x - q, y - q, x + q, y + q], fill=F(BG, k), width=3); d.line([x - q, y + q, x + q, y - q], fill=F(BG, k), width=3)
    if ferrite:
        for side in (-1, 1):
            xa, xb = cx + side * 26, cx + side * (w / 2 + 24)
            d.rectangle([min(xa, xb), y + r + 12, max(xa, xb), y + r + 34], fill=F((74, 78, 100), k))

def field(d, cx, y, w, k=1.0, amp=1.0, n=3, T=0.0, up=1.0):
    """Field loops round the windings: up through the middle, out, and back down the outside."""
    if k <= 0.01: return
    a = abs(amp)
    for side in (-1, 1):
        for j in range(n):
            rx, ry = w * (0.15 + 0.055 * j), (44 + 30 * j) * up
            ox = cx + side * w * 0.27
            d.ellipse([ox - rx, y - ry, ox + rx, y + ry], outline=F(FIELD, k * (0.25 + 0.75 * a)), width=4)
            for m in range(2):
                th = -math.pi / 2 + m * math.pi
                s = (1 if amp >= 0 else -1) * side * (1 if m == 0 else -1)
                px, py = ox + rx * math.cos(th), y + ry * math.sin(th)
                if a > 0.12: d.polygon([(px + 15 * s, py), (px - 9 * s, py - 10), (px - 9 * s, py + 10)], fill=F(FIELD, k * (0.3 + 0.7 * a)))

def spiral(d, cx, cy, r0, r1, turns, col, k=1.0, width=6, sq=1.0, part=1.0):
    if k <= 0.01: return
    n = int(turns * 60)
    pts = []
    for i in range(n + 1):
        u = i / n; a = 2 * math.pi * turns * u; r = r0 + (r1 - r0) * u
        pts.append((cx + r * math.cos(a), cy + r * sq * math.sin(a)))
    pts = style.grow(pts, part)
    if len(pts) > 1: d.line(pts, fill=F(col, k), width=width, joint="curve")

def eddies(d, cx, cy, r, T, k=1.0, col=EDDY, n=4, sq=1.0, w=5):
    """Swirling currents seen from above, reversing back and forth."""
    if k <= 0.01: return
    sw = math.sin(T * 2.4)
    for j in range(n):
        rr = r * (0.3 + 0.7 * j / max(1, n - 1))
        ring(d, cx, cy, rr, col, k * 0.55, w, sq)
        m = 4 + 2 * j
        for i in range(m):
            a = 2 * math.pi * i / m + sw * 1.4
            x, y = cx + rr * math.cos(a), cy + rr * sq * math.sin(a)
            s = 1 if math.cos(T * 2.4) >= 0 else -1
            ux, uy = -math.sin(a) * s, math.cos(a) * sq * s
            L = math.hypot(ux, uy) or 1; ux, uy = ux / L, uy / L
            d.polygon([(x + ux * 17, y + uy * 17), (x - ux * 9 - uy * 11, y - uy * 9 + ux * 11), (x - ux * 9 + uy * 11, y - uy * 9 - ux * 11)], fill=F(col, k))

def flame(d, x, y, s, T, k=1.0):
    if k <= 0.01: return
    f = 1 + 0.12 * math.sin(T * 9 + x)
    for c, q in (((70, 130, 255), 1.0), ((150, 200, 255), 0.55)):
        p = [(0.5 * s * q * math.sin(math.pi * u) * (1 - u) ** 0.8, y - s * f * q * u) for u in [i / 12 for i in range(13)]]
        d.polygon([(x + a, b) for a, b in p] + [(x - a, b) for a, b in reversed(p)], fill=F(c, k))

def magnet(d, cx, cy, s, k=1.0):
    """Horseshoe magnet, poles pointing down."""
    if k <= 0.01: return
    wd = int(s * 0.34)
    d.arc([cx - s, cy - s, cx + s, cy + s], 180, 360, fill=F(RED, k), width=wd)
    for sd in (-1, 1):
        xa = cx + sd * s; xb = cx + sd * (s - wd)
        d.rectangle([min(xa, xb), cy, max(xa, xb), cy + s * 0.5], fill=F(RED, k))
        d.rectangle([min(xa, xb), cy + s * 0.5, max(xa, xb), cy + s * 0.85], fill=F(TXT, k))

def button(d, x, y, r, k=1.0, on=0.0):
    if k <= 0.01: return
    col = mix(DIM, GREEN, on)
    d.ellipse([x - r, y - r, x + r, y + r], fill=F(PANEL, k), outline=F(col, k), width=5)
    d.arc([x - r * 0.45, y - r * 0.45, x + r * 0.45, y + r * 0.45], -60, 240, fill=F(col, k), width=6)
    d.line([x, y - r * 0.6, x, y - r * 0.05], fill=F(col, k), width=6)

def card(d, x0, y0, x1, y1, col, k=1.0): S.box(d, (x0, y0, x1, y1), PANEL, col, 18, 4, k)

def bar(d, x0, y, w, frac, col, k=1.0, label=None, value=None, h=64):
    if k <= 0.01: return
    if frac > 0.01: d.rounded_rectangle([x0, y - h / 2, x0 + w * clamp(frac), y + h / 2], 10, fill=F(col, k))
    if label: tx(d, x0 - 24, y, label, 34, TXT, k, a="rm")
    if value: tx(d, x0 + w * clamp(frac) + 20, y, value, 34, col, k, a="lm")

def halfpan_egg(d, cx, y, k=1.0, cook=0.0, T=0.0, s=1.0):
    """Seen from above: half a frying pan on glass, with one egg lying across the cut edge."""
    if k <= 0.01: return
    R = 220 * s
    d.rounded_rectangle([cx - 520 * s, y - 280 * s, cx + 400 * s, y + 280 * s], 26, fill=F(mix(BG, GLASS, 0.16), k), outline=F(GLASS, k), width=4)
    ring(d, cx, y, 250 * s, GLASS, k * 0.5, 3)
    d.pieslice([cx - R, y - R, cx + R, y + R], 90, 270, fill=F(mix((62, 70, 96), HOT, 0.5 * cook), k), outline=F(METAL, k), width=6)
    d.rounded_rectangle([cx - R - 200 * s, y - 22 * s, cx - R + 6, y + 22 * s], 16, fill=F((62, 70, 96), k), outline=F(METAL, k), width=4)
    # egg white: the half on metal turns white, the half on glass stays clear and runny
    blob = [(cx + (118 + 14 * math.sin(3 * a) + 9 * math.sin(5 * a + 1)) * s * math.cos(a), y + (104 + 12 * math.cos(3 * a)) * s * math.sin(a)) for a in [i * math.pi / 36 for i in range(72)]]
    raw = mix(BG, (200, 220, 190), 0.42)
    d.polygon([(min(px, cx), py) for px, py in blob], fill=F(mix(raw, (250, 250, 245), cook), k))
    d.polygon([(max(px, cx), py) for px, py in blob], fill=F(raw, k), outline=F((150, 180, 160), k))
    d.ellipse([cx - 44 * s, y - 44 * s, cx + 44 * s, y + 44 * s], fill=F((255, 190, 40), k))
    d.line([cx, y - R, cx, y - 112 * s], fill=F(TXT, k), width=4); d.line([cx, y + 112 * s, cx, y + R], fill=F(TXT, k), width=4)

def hob(d, cx, gy, w, k=1.0, amp=0.0, T=0.0, heat=0.0, boil=0.0, fk=0.0, water=0.6, pw=None, ph=200):
    """The standard side view: pan, glass, coil, ferrite (and field lines if fk > 0)."""
    pw = pw or w * 0.8
    coil_side(d, cx, gy + 78, w * 0.8, k, amp)
    glass(d, cx - w * 0.62, cx + w * 0.62, gy, k)
    pan(d, cx, gy, pw, ph, k, heat, T, water, boil)
    field(d, cx, gy + 60, w * 0.8, fk, amp, 2, T)

# ======================= chapter 0 =======================
def s_hook(d, t, dur):
    T = tl(t, dur)
    k = kin(T, 0.1)
    cook = kin(T, 2.5, 3.0)
    halfpan_egg(d, 960, 440, k, cook, T, 1.05)
    tx(d, 560, 800, "on metal: cooked", 40, HOT, kin(T, 4.5))
    tx(d, 1200, 800, "on glass: still raw", 40, GLASS, kin(T, 6.0))
    S.chrome(d, "", "", "Half a pan, one egg. Only the side on the metal cooks.", t, dur)

def s_cover(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "", "What happens when you press the button?", "We'll follow the energy from the wall socket, through solid glass, into the pan.", t, dur)
    items = [("1", "The coil", COPPER), ("2", "The swirl", EDDY), ("3", "The cool glass", GLASS), ("4", "The right pan", METAL), ("5", "The clever bits", GREEN), ("6", "Is it better?", PURPLE)]
    for i, (n, a, c) in enumerate(items):
        kk = kin(T, 0.8 + i * 0.9)
        x, y = 200 + (i % 3) * 520, 300 + (i // 3) * 260
        card(d, x, y, x + 480, y + 210, c, kk)
        dot(d, x + 80, y + 105, 44, c, kk); tx(d, x + 80, y + 105, n, 44, BG, kk)
        tx(d, x + 150, y + 105, a, 42, TXT, kk, a="lm")

# ======================= 1: the coil =======================
def s_where(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 1 · THE COIL", "Where is the heat made?", "Gas and glowing rings make heat under the pan. Induction makes it in the pan.", t, dur)
    for i, (name, sub, st, c) in enumerate((("Gas", "heat made in the flame", 0.4, BLUE), ("Electric ring", "heat made in the element", 2.4, RED), ("Induction", "heat made in the pan", 4.8, AMBER))):
        k = kin(T, st); cx = 400 + i * 560
        card(d, cx - 250, 260, cx + 250, 830, c, k)
        tx(d, cx, 310, name, 42, c, k)
        py = 600
        pan(d, cx - 20, py, 260, 150, k, 0.9 if i == 2 else 0.25, T, 0.6, 0.6)
        if i == 0:
            for j in range(5): flame(d, cx - 100 + j * 40, py + 78, 64, T, k)
        elif i == 1:
            glass(d, cx - 190, cx + 190, py, k, 1.0, 20)
            for j in range(6): dot(d, cx - 110 + j * 37, py + 50, 13, HOT, k)
        else:
            glass(d, cx - 190, cx + 190, py, k, 0, 20)
            coil_side(d, cx - 20, py + 55, 230, k, math.sin(T * 3), 4, 10, False, 34)
        tx(d, cx, 740, sub, 30, TXT, k)
        tx(d, cx, 785, "then passed to the pan" if i < 2 else "nothing to pass on", 26, DIM, k, "Medium")

def s_cutaway(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 1 · THE COIL", "Lift the lid", "Under the glass: a flat spiral of copper wire, ferrite bars, and electronics.", t, dur)
    cx = 620
    k = kin(T, 0.2)
    y = [290, 440, 600, 740]
    pts = lambda yy, w, h: [(cx - w, yy), (cx, yy - h), (cx + w, yy), (cx, yy + h)]
    d.polygon(pts(y[3], 400, 70), fill=F(mix(BG, (40, 90, 60), 0.8), kin(T, 5.6)), outline=F(GREEN, kin(T, 5.6)))
    kf = kin(T, 4.0)
    for i in range(8):
        a = i * math.pi / 4 + 0.2
        d.line([cx + 70 * math.cos(a), y[2] + 22 * math.sin(a), cx + 330 * math.cos(a), y[2] + 72 * math.sin(a)], fill=F((104, 110, 140), kf), width=24)
    kc = kin(T, 1.6)
    spiral(d, cx, y[1], 60, 330, 9, COPPER, kc, 9, 0.24, kin(T, 1.6, 2.0))
    d.polygon(pts(y[0], 430, 62), fill=F(mix(BG, GLASS, 0.4), k), outline=F(GLASS, k))
    rows = [(y[0], "glass-ceramic top", "a few millimetres thick", GLASS, k), (y[1], "copper coil", "a flat spiral, no glow", COPPER, kc),
            (y[2], "ferrite bars", "steer the magnetism upwards", METAL, kf), (y[3], "electronics and a fan", "drive the coil, keep it cool", GREEN, kin(T, 5.6))]
    for yy, a, b, c, kk in rows:
        S.line(d, [(1070, yy), (1170, yy)], c, 4, kk)
        tx(d, 1200, yy - 20, a, 38, c, kk, a="lm"); tx(d, 1200, yy + 26, b, 28, DIM, kk, "Medium", "lm")

def s_inverter(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 1 · THE COIL", "Speeding up the mains", "The hob rectifies the mains, then chops it into very fast alternating current.", t, dur)
    for i, (a, b, c, st) in enumerate((("Mains", "50 or 60 cycles a second", MAINS, 0.4), ("Rectifier", "flipped to one direction", BLUE, 2.4), ("Inverter", "about 25,000 cycles a second", COPPER, 4.4))):
        k = kin(T, st); x = 130 + i * 570
        card(d, x, 290, x + 510, 760, c, k)
        tx(d, x + 255, 350, a, 44, c, k)
        S.line(d, [(x + 50, 540), (x + 460, 540)], LINE, 3, k)
        if i == 0: wavy(d, x + 50, x + 460, 540, 100, 1.5, c, k, T)
        elif i == 1: wavy(d, x + 50, x + 460, 540, 100, 1.5, c, k, T, rect=True)
        else: wavy(d, x + 50, x + 460, 540, 100, 16, c, k, T * 4, 4)
        tx(d, x + 255, 705, b, 30, TXT, k)
        if i < 2: S.arrow(d, (x + 518, 525), (x + 562, 525), TXT, 5, kin(T, st + 1.4))
    S.pill(d, (1525, 800), "example frequency", 24, DIM, kin(T, 5.4))

def s_field(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 1 · THE COIL", "An invisible, flipping field", "Current makes a magnetic field. Fast-flipping current makes a fast-flipping field.", t, dur)
    k = kin(T, 0.2)
    amp = math.sin(T * 2.2)
    cx, gy = 800, 560
    coil_side(d, cx, gy + 100, 700, k, amp, 8, 18)
    glass(d, cx - 520, cx + 520, gy, k, label="glass")
    field(d, cx, gy + 80, 700, kin(T, 1.2, 1.2), amp, 4, T, 1.5)
    tx(d, 1440, 330, "current", 34, COPPER, kin(T, 2.4)); tx(d, 1440, 460, "field", 34, FIELD, kin(T, 2.4))
    for j, c in enumerate((COPPER, FIELD)):
        S.arrow(d, (1640 - 90 * amp, 330 + 130 * j), (1640 + 90 * amp, 330 + 130 * j), c, 8, kin(T, 2.4) * clamp(abs(amp) * 3))
    tx(d, 1580, 700, "(slowed down a lot)", 28, DIM, kin(T, 3.0), "Medium")

# ======================= 2: the swirl =======================
def s_faraday(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 2 · THE SWIRL", "Faraday's discovery", "A changing magnetic field pushes electric current around in nearby metal.", t, dur)
    k = kin(T, 0.3)
    mv = math.sin(T * 1.5)
    mx = 620
    magnet(d, mx, 430 + 70 * mv, 110, k)
    for i in range(5):
        d.ellipse([mx - 170, 640 + i * 24, mx + 170, 700 + i * 24], outline=F(COPPER, k), width=8)
    S.line(d, [(mx + 170, 690), (1180, 690)], COPPER, 6, k); S.line(d, [(mx + 170, 760), (1180, 760)], COPPER, 6, k)
    ring(d, 1300, 640, 150, TXT, k, 6)
    tx(d, 1300, 740, "current", 30, DIM, k)
    a = math.radians(-90 + 60 * math.cos(T * 1.5))
    S.arrow(d, (1300, 690), (1300 + 120 * math.cos(a), 690 + 120 * math.sin(a)), EDDY, 7, k)
    tx(d, 1300, 360, "magnet moving: needle swings", 34, GREEN, kin(T, 3.0))
    tx(d, 1300, 420, "magnet still: nothing", 34, RED, kin(T, 4.4))
    S.arrow(d, (mx - 220, 400), (mx - 220, 400 + 90 * mv), FIELD, 8, k * clamp(abs(mv) * 3))

def s_eddy(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 2 · THE SWIRL", "Eddy currents", "The pan's base is solid metal, so the current swirls round in loops.", t, dur)
    k = kin(T, 0.2)
    amp = math.sin(T * 2.4)
    hob(d, 480, 600, 600, k, amp, T, kin(T, 5, 3) * 0.6, 0, kin(T, 0.8), 0.5, 420, 200)
    tx(d, 480, 320, "from the side", 32, DIM, k)
    k2 = kin(T, 2.2)
    dot(d, 1360, 560, 250, mix(BG, METAL, 0.35), k2); ring(d, 1360, 560, 250, METAL, k2, 6)
    eddies(d, 1360, 560, 205, T, kin(T, 3.0), EDDY, 4)
    tx(d, 1360, 275, "the base, from above", 32, DIM, k2)
    tx(d, 1735, 540, "eddy", 38, EDDY, kin(T, 4.2)); tx(d, 1735, 585, "currents", 38, EDDY, kin(T, 4.2))

def s_transformer(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 2 · THE SWIRL", "Half of a transformer", "The coil is one winding. The pan is the other, with just a single, shorted turn.", t, dur)
    k = kin(T, 0.3)
    ph = math.sin(T * 2.4)
    cx = 520
    d.rectangle([cx - 200, 330, cx + 200, 760], outline=F((104, 110, 140), k), width=54)
    for j in range(7):
        y = 420 + j * 42
        d.rounded_rectangle([cx - 230, y, cx - 116, y + 22], 10, fill=F(COPPER, k))
    for j in range(5):
        y = 440 + j * 54
        d.rounded_rectangle([cx + 116, y, cx + 230, y + 22], 10, fill=F(EDDY, k))
    tx(d, cx, 800, "ordinary transformer", 32, TXT, k)
    k2 = kin(T, 2.6)
    tx(d, 900, 540, "→", 90, DIM, k2)
    c2 = 1360
    spiral(d, c2, 690, 50, 260, 7, COPPER, k2, 9, 0.3)
    k3 = kin(T, 4.0)
    ring(d, c2, 430, 230, EDDY, k3, 40, 0.3)
    for i in range(6):
        a = 2 * math.pi * i / 6 + ph * 0.8
        dot(d, c2 + 212 * math.cos(a), 430 + 50 * math.sin(a), 9, BG, k3)
    for i in range(3): S.arrow(d, (c2 + (i - 1) * 90, 600), (c2 + (i - 1) * 90, 520), FIELD, 6, k2 * (0.4 + 0.6 * abs(ph)))
    tx(d, c2, 320, "the pan: one shorted turn", 32, EDDY, k3)
    tx(d, c2, 805, "the hob's coil: many turns", 32, COPPER, k2)

def s_resist(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 2 · THE SWIRL", "Resistance turns it into heat", "Electrons bump through the metal, and their energy becomes heat.", t, dur)
    k = kin(T, 0.2)
    heat = kin(T, 2.5, 4.0)
    d.rounded_rectangle([200, 380, 1240, 720], 20, fill=F(mix(PANEL, HOT, heat * 0.45), k), outline=F(METAL, k), width=5)
    rnd = random.Random(8)
    for r in range(4):
        for c in range(11):
            jx, jy = heat * 7 * math.sin(T * 17 + r * 3 + c), heat * 7 * math.cos(T * 15 + c * 2 + r)
            dot(d, 260 + c * 92 + jx, 430 + r * 80 + jy, 20, mix(METAL, HOT, heat), k)
    sw = 60 * math.sin(T * 2.4)
    for i in range(26):
        x = 230 + (rnd.random() * 980 + sw * 1.5) % 980; y = 400 + rnd.random() * 300
        dot(d, x, y, 8, EDDY, k)
    rise(d, 720, 360, T, heat, HOT, 5, 120, 70)
    tx(d, 720, 775, "atoms shaken by moving electrons", 32, DIM, k)
    k2 = kin(T, 4.5)
    card(d, 1330, 400, 1760, 700, HOT, k2)
    tx(d, 1545, 470, "heating power", 36, TXT, k2)
    tx(d, 1545, 560, "I² × R", 76, HOT, k2)
    tx(d, 1545, 645, "current squared × resistance", 25, DIM, k2)

# ======================= 3: the cool glass =======================
def s_glass(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 3 · THE COOL GLASS", "Why the glass doesn't heat itself", "Glass is an electrical insulator. No moving charges, so no current, so no heat.", t, dur)
    for i, (a, c, st) in enumerate((("Metal", METAL, 0.4), ("Glass", GLASS, 3.0))):
        k = kin(T, st); x = 220 + i * 780
        card(d, x, 280, x + 700, 800, c, k)
        tx(d, x + 350, 335, a, 46, c, k)
        for r in range(4):
            for q in range(7):
                px, py = x + 90 + q * 88, 430 + r * 76
                dot(d, px, py, 18, mix(BG, c, 0.8), k)
                ex, ey = (px + 30 + 26 * math.sin(T * 2.4), py + 30) if i == 0 else (px + 22 * math.cos(T * 3 + r + q), py + 22 * math.sin(T * 3 + r + q))
                dot(d, ex, ey, 7, EDDY, k)
        tx(d, x + 350, 755, "free electrons: current flows" if i == 0 else "electrons stay put: no current", 32, GREEN if i == 0 else RED, kin(T, st + 1.0))

def s_warm(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 3 · THE COOL GLASS", "But it can still burn you", "The hot pan warms the glass below it. That's why hobs show an H after cooking.", t, dur)
    k = kin(T, 0.2)
    cx, gy = 620, 570
    off = kin(T, 5.2, 1.2)
    w = kin(T, 1.0, 2.5)
    glass(d, 180, 1060, gy, k, 0, 40)
    d.rectangle([cx - 200, gy + 3, cx + 200, gy + 37], fill=F(mix(mix(BG, GLASS, .45), HOT, w * 0.75), k))
    pan(d, cx, gy - 150 * off, 400, 180, k, 0.9, T, 0.6, 1.0)
    for i in range(4): S.arrow(d, (cx - 120 + i * 80, gy - 4), (cx - 120 + i * 80, gy + 62), HOT, 6, w * (1 - off))
    tx(d, cx, 690, "heat leaks back down from the pan", 34, HOT, kin(T, 1.6))
    k2 = kin(T, 5.6)
    card(d, 1240, 360, 1680, 720, RED, k2)
    tx(d, 1460, 520, "H", 190, RED, k2 * (0.75 + 0.25 * math.sin(T * 5)), "Black")
    tx(d, 1460, 670, "still hot", 40, TXT, k2)

def s_halfpan(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 3 · THE COOL GLASS", "Back to the egg", "The field passes through both halves. Only the metal can turn it into heat.", t, dur)
    k = kin(T, 0.1)
    cx, gy = 960, 560
    amp = math.sin(T * 2.4)
    coil_side(d, cx, gy + 90, 760, k, amp, 8, 18)
    glass(d, 420, 1500, gy, k)
    h = kin(T, 2.0, 2.5)
    d.rectangle([cx - 380, gy - 34, cx, gy], fill=F(mix(METAL, HOT, h * 0.9), k))
    d.polygon([(cx - 380, gy - 34), (cx - 440, gy - 130), (cx - 420, gy - 130), (cx - 362, gy - 34)], fill=F(METAL, k))
    d.polygon([(cx - 180, gy - 34), (cx - 150, gy - 70), (cx - 40, gy - 78), (cx, gy - 70), (cx, gy - 34)], fill=F(mix((120, 140, 130), (250, 250, 245), h), k))
    d.polygon([(cx, gy - 34), (cx, gy - 70), (cx + 70, gy - 26), (cx + 190, gy - 12), (cx + 210, gy), (cx, gy)], fill=F((120, 140, 130), k))
    d.ellipse([cx - 60, gy - 112, cx + 30, gy - 50], fill=F((255, 190, 40), k))
    field(d, cx, gy + 60, 760, kin(T, 1.0), amp, 3, T, 1.2)
    tx(d, 640, 340, "currents → heat → cooked", 36, HOT, kin(T, 3.2)); tx(d, 1290, 340, "no currents → raw", 36, GLASS, kin(T, 5.0))

# ======================= 4: the right pan =======================
def s_magnet(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 4 · THE RIGHT PAN", "The fridge magnet test", "If a magnet grips the base firmly, the pan should work.", t, dur)
    rows = [("Cast iron", True), ("Enamelled steel", True), ("Induction-ready stainless", True), ("Plain copper", False), ("Plain aluminium", False), ("Glass or ceramic", False)]
    k = kin(T, 0.2)
    grab = kin(T, 1.0, 1.2)
    magnet(d, 400, 370 + 110 * grab, 100, k)
    S.box(d, (200, 570, 600, 606), METAL, METAL, 6, 2, k)
    pan_y = 606
    d.rectangle([200, pan_y, 214, pan_y + 120], fill=F(METAL, k)); d.rectangle([586, pan_y, 600, pan_y + 120], fill=F(METAL, k))
    tx(d, 400, 780, "upside-down pan", 30, DIM, k)
    for i, (a, ok) in enumerate(rows):
        kk = kin(T, 1.8 + i * 0.8); y = 280 + i * 92
        c = GREEN if ok else RED
        card(d, 820, y, 1720, y + 78, c, kk)
        tx(d, 860, y + 39, a, 36, TXT, kk, a="lm"); tx(d, 1690, y + 39, "sticks" if ok else "falls off", 34, c, kk, a="rm")

def s_skin(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 4 · THE RIGHT PAN", "Squeezed into a thin skin", "In magnetic steel, the currents crowd into about a tenth of a millimetre.", t, dur)
    for i, (a, b, frac, c, st) in enumerate((("Magnetic steel", "about 0.1 mm", 0.16, HOT, 0.4), ("Copper", "about 0.4 mm", 0.64, EDDY, 3.2))):
        k = kin(T, st); x = 220 + i * 780
        tx(d, x + 350, 290, a, 44, c, k)
        y0, y1 = 340, 680
        d.rectangle([x, y0, x + 700, y1], fill=F(mix(BG, METAL, 0.35), k))
        sk = (y1 - y0) * frac
        n = 14
        for j in range(n):
            yy = y1 - sk * (j + 1) / n
            d.rectangle([x, yy, x + 700, yy + sk / n + 1], fill=F(mix(mix(BG, METAL, 0.35), c, 1 - 0.75 * j / n), kin(T, st + 0.8) * k))
        d.rectangle([x, y0, x + 700, y1], outline=F(METAL, k), width=4)
        tx(d, x + 350, y1 - sk - 34 if i == 0 else y0 + 50, "currents flow here: " + b, 32, TXT, kin(T, st + 1.2))
        tx(d, x + 350, 722, "narrow path → high resistance → hot" if i == 0 else "wide path, good conductor → little heat", 30, c, kin(T, st + 1.8))
    tx(d, 960, 790, "zoomed in on the underside of the base · typical values near 25 kHz", 28, DIM, kin(T, 5.8), "Medium")

def s_copper(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 4 · THE RIGHT PAN", "Too good a conductor", "Copper and aluminium resist so little that the coil would waste the energy itself.", t, dur)
    for i, (a, c, st, hp, hc) in enumerate((("Steel pan", GREEN, 0.4, 0.95, 0.15), ("Copper pan", RED, 3.2, 0.2, 0.95))):
        k = kin(T, st); cx = 530 + i * 860
        card(d, cx - 380, 270, cx + 380, 810, c, k)
        tx(d, cx, 325, a, 44, c, k)
        col = METAL if i == 0 else COPPER
        pan(d, cx - 40, 560, 380, 150, k, hp * kin(T, st + 0.6, 2) if i == 0 else 0.05, T, 0.6, 0.8 if i == 0 else 0, col=col)
        glass(d, cx - 330, cx + 330, 560, k)
        coil_side(d, cx - 40, 640, 400, k, math.sin(T * 3), 6, 14)
        if i: rise(d, cx + 250, 690, T, kin(T, st + 1.4), HOT, 2, 50, 60)
        tx(d, cx, 755, "heat made in the pan" if i == 0 else "heat wasted in the coil", 34, HOT, kin(T, st + 1.4))

def s_hyster(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 4 · THE RIGHT PAN", "A little bonus heat", "Iron's tiny magnetic regions flip with the field too. Most heat is still from currents.", t, dur)
    k = kin(T, 0.2)
    s = math.sin(T * 2.4)
    for r in range(5):
        for c in range(8):
            x, y = 260 + c * 105, 310 + r * 105
            d.rectangle([x - 48, y - 48, x + 48, y + 48], outline=F(LINE, k), width=2)
            a = math.pi / 2 * s + 0.35 * math.sin(r * 5 + c * 3)
            S.arrow(d, (x - 30 * math.cos(a), y + 30 * math.sin(a)), (x + 30 * math.cos(a), y - 30 * math.sin(a)), mix(BLUE, RED, (s + 1) / 2), 5, k)
    tx(d, 628, 820, "magnetic domains in iron", 32, DIM, k)
    k2 = kin(T, 3.6)
    tx(d, 1440, 380, "where the heat comes from", 34, TXT, k2)
    d.rounded_rectangle([1190, 430, 1690, 520], 14, fill=F(EDDY, k2))
    tx(d, 1440, 475, "eddy currents: most", 34, BG, k2)
    d.rounded_rectangle([1190, 550, 1340, 640], 14, fill=F(PURPLE, k2))
    tx(d, 1365, 595, "magnetic flipping", 34, PURPLE, k2, a="lm")
    tx(d, 1440, 700, "(not to scale)", 28, DIM, k2, "Medium")

# ======================= 5: the clever bits =======================
def s_detect(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 5 · THE CLEVER BITS", "How it knows a pan is there", "The hob sends a test pulse. A pan soaks up energy, so the ringing dies quickly.", t, dur)
    for i, (a, c, st, dec) in enumerate((("No pan", RED, 0.4, 0.8), ("Pan", GREEN, 3.0, 5.0))):
        k = kin(T, st); y = 400 + i * 270
        glass(d, 180, 640, y + 40, k); coil_side(d, 410, y + 100, 340, k, 0.6, 5, 12)
        if i: pan(d, 390, y + 40, 260, 110, k, 0.2, T, 0)
        tx(d, 760, y + 20, a, 44, c, k)
        p = kin(T, st + 0.4, 2.0)
        n = int(220 * p)
        pts = [(940 + j * 2.6, y + 40 - 85 * math.exp(-dec * j / 220) * math.sin(j * 0.42)) for j in range(n)]
        if len(pts) > 2: d.line(pts, fill=F(c, k), width=5, joint="curve")
        tx(d, 1560, y + 20, "rings on and on" if i == 0 else "dies away fast", 34, TXT, kin(T, st + 1.6), a="lm")
        tx(d, 1560, y + 66, "→ stays off" if i == 0 else "→ switches on", 34, c, kin(T, st + 2.0), a="lm")

def s_power(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 5 · THE CLEVER BITS", "From fierce boil to gentle simmer", "It changes the frequency to set the power. For a low simmer, many hobs pulse on and off.", t, dur)
    k = kin(T, 0.3)
    x0, y0 = 220, 770
    S.arrow(d, (x0, y0), (x0 + 720, y0), DIM, 4, k); S.arrow(d, (x0, y0), (x0, 290), DIM, 4, k)
    tx(d, x0 + 360, 810, "frequency →", 28, DIM, k); tx(d, x0, 262, "power", 28, DIM, k)
    fp = lambda u: 1 / math.sqrt(1 + ((u - 0.25) / 0.16) ** 2)
    pts = [(x0 + 20 + 660 * u, y0 - 420 * fp(u)) for u in [i / 80 for i in range(81)]]
    d.line(style.grow(pts, kin(T, 0.4, 1.5)), fill=F(COPPER, k), width=6, joint="curve")
    u = 0.27 + 0.6 * (0.5 - 0.5 * math.cos(T * 0.7)); kk = kin(T, 2.0)
    dot(d, x0 + 20 + 660 * u, y0 - 420 * fp(u), 16, HOT, kk)
    tx(d, x0 + 20 + 660 * 0.25, y0 - 450, "resonance", 28, AMBER, kk)
    k2 = kin(T, 4.4)
    tx(d, 1410, 320, "low simmer: on, off, on, off", 36, TXT, k2)
    pts, n = [(1080, 620)], 4
    for j in range(n):
        xx = 1080 + j * 170
        pts += [(xx, 420), (xx + 60, 420), (xx + 60, 620), (xx + 170, 620)]
    d.line(style.grow(pts, kin(T, 4.6, 2.5)), fill=F(GREEN, k2), width=7, joint="curve")
    S.line(d, [(1080, 560), (1760, 560)], AMBER, 4, kin(T, 6.4)); tx(d, 1410, 690, "average: gentle heat", 34, AMBER, kin(T, 6.4))

def s_buzz(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 5 · THE CLEVER BITS", "Why it buzzes", "The fast field is too high to hear. The buzz is the pan itself vibrating.", t, dur)
    k = kin(T, 0.2)
    y = 420
    d.rounded_rectangle([160, y - 50, 1100, y + 50], 16, fill=F(mix(BG, GREEN, 0.45), k))
    tx(d, 630, y, "you can hear: up to about 20,000 Hz", 34, TXT, k)
    k2 = kin(T, 1.8)
    d.rounded_rectangle([1120, y - 50, 1760, y + 50], 16, fill=F(mix(BG, COPPER, 0.5), k2))
    tx(d, 1440, y, "the hob: above that", 34, TXT, k2)
    k3 = kin(T, 3.8)
    j = 5 * math.sin(T * 40)
    glass(d, 560, 1300, 760, k3); pan(d, 900 + j, 760, 360, 150, k3, 0.6, T, 0.5, 0.5, handle=False)
    for sd in (-1, 1):
        for r in (60, 95, 130):
            cx = 900 + sd * 200
            d.arc([cx - r, 690 - r, cx + r, 690 + r], -40 if sd > 0 else 140, 40 if sd > 0 else 220, fill=F(AMBER, k3 * (0.5 + 0.5 * math.sin(T * 6 - r * 0.05))), width=6)
    tx(d, 1370, 660, "power pulses at 100 or 120 Hz", 32, AMBER, kin(T, 5.2), a="lm")
    tx(d, 1370, 710, "shake the metal", 32, AMBER, kin(T, 5.2), a="lm")

# ======================= 6: is it better? =======================
def s_eff(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 6 · IS IT BETTER?", "How much heat reaches the food?", "Gas loses most of its heat around the sides of the pan. Induction wastes far less.", t, dur)
    for i, (a, v, c, lab) in enumerate((("Induction", 0.85, GREEN, "about 85%"), ("Electric ring", 0.75, AMBER, "about 75%"), ("Gas", 0.38, BLUE, "about 30–40%"))):
        k = kin(T, 0.4 + i * 1.5)
        bar(d, 480, 360 + i * 140, 1000, v * kin(T, 0.6 + i * 1.5, 1.4), c, k, a, lab if T > 1.8 + i * 1.5 else None, 84)
    S.pill(d, (960, 775), "typical figures; they vary by hob and pan size", 26, DIM, kin(T, 5.2))

def s_race(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 6 · IS IT BETTER?", "Race to boil one litre", "Same 2 kilowatts in. Just over three minutes, against about seven.", t, dur)
    g = clamp((T - 1.2) / 6.0)      # 0..1 covers 0..420 s
    for i, (a, secs, c) in enumerate((("Induction", 197, GREEN), ("Gas", 420, BLUE))):
        k = kin(T, 0.3); cx = 480 + i * 860
        p = clamp(g * 420 / secs)
        pan(d, cx - 60, 620, 360, 220, k, 0.9 * p, T, 0.6, p)
        if i == 0: glass(d, cx - 330, cx + 290, 620, k); coil_side(d, cx - 60, 680, 320, k, math.sin(T * 3), 5, 12, False)
        else:
            for j in range(6): flame(d, cx - 200 + j * 56, 700, 70, T, k)
        tx(d, cx, 310, a, 46, c, k)
        tx(d, cx, 765, f"{20 + 80 * p:.0f} °C", 52, HOT if p >= 1 else TXT, k)
        s = min(secs, g * 420)
        tx(d, cx, 825, f"{int(s) // 60} min {int(s) % 60:02d} s", 36, c if p >= 1 else DIM, k)
    S.pill(d, (960, 300), "worked example", 26, DIM, kin(T, 0.8))

def s_safety(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 6 · IS IT BETTER?", "Safer, with one caution", "No flame, and no pan means no heat. But keep some distance if you have a pacemaker.", t, dur)
    items = [("No flame", "nothing to catch a sleeve", GREEN), ("Lift the pan", "and the heating stops", GREEN), ("Pacemaker?", "ask your cardiac team; common advice is to stay 60 cm away", AMBER)]
    for i, (a, b, c) in enumerate(items):
        k = kin(T, 0.4 + i * 1.8); x = 150 + i * 560; cx = x + 250
        card(d, x, 290, x + 500, 800, c, k)
        if i == 0:
            flame(d, cx, 490, 120, T, k); d.line([cx - 80, 370, cx + 80, 500], fill=F(RED, k), width=10)
        elif i == 1:
            glass(d, cx - 170, cx + 170, 500, k); pan(d, cx - 30, 480 - 30 * math.sin(T) ** 2, 190, 90, k, 0.2, T, 0.5)
        else:
            pts = [(cx + 16 * 5.2 * math.sin(a) ** 3, 440 - 5.2 * (13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a))) for a in [j * math.pi / 30 for j in range(60)]]
            d.polygon(pts, fill=F(RED, k))
            d.line([cx - 70, 440, cx - 25, 440, cx - 8, 400, cx + 12, 480, cx + 28, 440, cx + 70, 440], fill=F(TXT, k), width=6, joint="curve")
        tx(d, cx, 600, a, 42, c, k)
        for j, ln in enumerate(style.wrap(b, 26)): tx(d, cx, 665 + j * 42, ln, 29, TXT, k, "Medium")

# ======================= recap and end =======================
def s_recap(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "RECAP", "Five steps, one hot pan", "The hob never makes heat for the pan. The pan makes its own.", t, dur)
    steps = [("Switch", "mains chopped to fast AC", MAINS), ("Field", "coil makes a flipping field", FIELD), ("Through", "glass lets it pass", GLASS), ("Swirl", "eddy currents in the pan", EDDY), ("Heat", "resistance does the rest", HOT)]
    for i, (a, b, c) in enumerate(steps):
        k = kin(T, 0.4 + i * 1.1); x = 110 + i * 345
        card(d, x, 330, x + 300, 720, c, k)
        dot(d, x + 150, 415, 44, c, k); tx(d, x + 150, 415, str(i + 1), 44, BG, k)
        tx(d, x + 150, 520, a, 44, TXT, k)
        for j, ln in enumerate(style.wrap(b, 15)): tx(d, x + 150, 585 + j * 40, ln, 29, DIM, k)
        if i < 4: S.arrow(d, (x + 304, 525), (x + 341, 525), TXT, 4, kin(T, 1.2 + i * 1.1))

def s_end(d, t, dur):
    T = tl(t, dur)
    k = kin(T, 0.3, 1.0)
    tx(d, W // 2, 400, "NEXT EPISODE", 34, CYAN, k)
    tx(d, W // 2, 500, "How does a CPU cache", 68, TXT, k)
    tx(d, W // 2, 590, "keep a processor fed?", 68, TXT, k)
    tx(d, W // 2, 740, "Subscribe so you don't miss it", 36, DIM, kin(T, 2.0, 1.0), "Medium")

SCENES = [("01_hook", s_hook, 8), ("02_cover", s_cover, 8),
          ("03_where", s_where, 8), ("04_cutaway", s_cutaway, 8), ("05_inverter", s_inverter, 8), ("06_field", s_field, 8),
          ("07_faraday", s_faraday, 8), ("08_eddy", s_eddy, 8), ("09_transformer", s_transformer, 8), ("10_resist", s_resist, 8),
          ("11_glass", s_glass, 8), ("12_warm", s_warm, 8), ("13_halfpan", s_halfpan, 8),
          ("14_magnet", s_magnet, 8), ("15_skin", s_skin, 8), ("16_copper", s_copper, 8), ("17_hyster", s_hyster, 8),
          ("18_detect", s_detect, 8), ("19_power", s_power, 8), ("20_buzz", s_buzz, 8),
          ("21_eff", s_eff, 8), ("22_race", s_race, 8), ("23_safety", s_safety, 8),
          ("24_recap", s_recap, 8), ("25_end", s_end, 6)]

NARRATION = {
 "01_hook": "Here's a strange experiment. Take a frying pan, cut it in half, and put one half on an induction hob. Now crack an egg right across the cut edge. The half on the metal cooks. The half on the glass stays raw. Same hob, same egg. So where is the heat coming from?",
 "02_cover": "To find out, we'll press the power button, and follow the energy all the way. Through the coil, into a swirl of current, and past the glass that barely notices. Then we'll see why some pans refuse to work, what the electronics are up to, and whether induction is really better.",
 "03_where": "Step one: the coil. On a gas hob, heat is made in the flame, and some of it finds its way into the pan. On a glowing electric ring, it's made in the element, then passed upwards. An induction hob is different. The heat is made inside the metal of the pan itself.",
 "04_cutaway": "Lift off the glass, and there's no burner. There's a flat spiral of copper wire, made of many fine, insulated strands. Beneath it are bars of ferrite, a magnetic ceramic that steers the magnetism upwards. And below those, electronics, with a fan to keep everything cool.",
 "05_inverter": "Press the button, and electricity arrives from the wall, swinging back and forth fifty or sixty times a second. That's far too slow. So the hob first flips it all into one direction. Then fast electronic switches chop it into a new alternating current, at around twenty five thousand cycles a second.",
 "06_field": "That current races through the coil. And any electric current makes a magnetic field around it. Because this current keeps reversing, the field does too: up, down, up, down, tens of thousands of times a second. It passes straight through the glass, as if it weren't there.",
 "07_faraday": "Step two: the swirl. In eighteen thirty one, Michael Faraday showed that moving a magnet near a coil of wire makes a current flow. Hold the magnet still, and nothing happens. It's the change that matters. A changing magnetic field pushes electric charges around in nearby metal.",
 "08_eddy": "And sitting right above our changing field is a big, flat piece of metal: the bottom of your pan. There are no wires in it to follow, so the current just swirls round in loops, like eddies in a river. That's why they're called eddy currents. And they reverse every time the field does.",
 "09_transformer": "If that sounds familiar, it's a transformer. A normal transformer has two coils, linked by a magnetic field. Here, the hob's coil is the first. The pan is the second, with just one turn, connected to itself. In any other machine, that would be called a short circuit. Here, it's dinner.",
 "10_resist": "So why does the pan get hot? Because metal resists current. As electrons are pushed through, they keep jostling the atoms, and the atoms vibrate more. Vibrating atoms are what heat is. The heating power is the current squared, times the resistance. And the currents in the pan are enormous.",
 "11_glass": "Step three: the cool glass. Why doesn't the glass heat up in the same way? In a metal, some electrons are free to roam, so the field can push them along. In glass, the electrons are stuck to their atoms. No free electrons means no eddy currents, and no current means no heat.",
 "12_warm": "But be careful. The glass doesn't heat itself, but it's touching a very hot pan, and heat leaks back down into it. So after cooking, the glass can still burn you. That's why hobs show a letter H, for hot, until it has cooled down.",
 "13_halfpan": "So let's go back to our egg. The magnetic field rises through the whole cooking zone, on both sides of the cut. On the left it meets metal, currents swirl, and the egg fries. On the right there's only glass and raw egg, which carry hardly any current at all. So it stays runny.",
 "14_magnet": "Step four: the right pan. Not every pan works, but there's an easy test. Hold a fridge magnet to the base. Cast iron, enamelled steel, and induction-ready stainless steel all grip it. Plain copper, plain aluminium, and glass won't, and most hobs will ignore them. But copper conducts brilliantly. So why doesn't it work?",
 "15_skin": "The answer is surprising. High frequency currents don't fill the metal. They crowd into a thin layer at the surface. In magnetic steel, that layer is only around a tenth of a millimetre. Forcing a huge current through something so thin means lots of resistance, and lots of heat. In copper, the layer is thicker, and copper hardly resists at all.",
 "16_copper": "So copper and aluminium are simply too good at conducting. The current flows through them with very little heating. To get useful heat, the hob would need far more current in its own coil, and the coil would overheat instead. A few special hobs manage it, using higher frequencies. Most just switch off.",
 "17_hyster": "Iron and steel get a small bonus, too. They're made of tiny magnetic regions, called domains, and the field keeps flipping them back and forth. That constant flipping wastes a little energy as heat. But it's a common mistake to think that's the main effect. Most of the heat comes from the eddy currents.",
 "18_detect": "Step five: the clever bits. With no pan, your hob won't heat. How does it know? It sends a tiny test pulse into the coil, and listens. With nothing above, the pulse rings on, like a bell. Put a pan there, and the metal soaks up the energy, so the ringing dies away fast. Pan found.",
 "19_power": "Then there's control. The coil and a capacitor make a circuit that naturally resonates at one frequency. Run close to it, and you get full power. Shift the frequency away, and the power drops, almost instantly. For a very gentle simmer, many hobs simply pulse on and off, and let the pan average it out.",
 "20_buzz": "And that buzzing noise? The field itself flips too fast for human ears, above twenty thousand times a second. That's partly why engineers chose it. But the power still rises and falls at a hundred, or a hundred and twenty times a second, and that can make the pan's layers vibrate. The rest is usually the fan.",
 "21_eff": "Step six: is it better? With gas, a lot of hot air rushes past the sides of the pan, so only about thirty to forty percent of the energy gets into your food. A glowing electric ring does much better, at around seventy five. Induction is typically about eighty five percent.",
 "22_race": "So let's race. One litre of water, starting at twenty degrees, and two kilowatts of power going into each hob. Induction gets there in just over three minutes. If the gas burner is forty percent efficient, it takes about seven. And your kitchen soaks up all the heat that missed.",
 "23_safety": "It's safer in some ways, too. There's no flame, and if you lift the pan away, the heating stops. One caution, though. Those magnetic fields can affect a pacemaker if you get very close. Common advice is to stay about sixty centimetres away, and to check with your cardiac team.",
 "24_recap": "Let's recap. The hob chops mains electricity into fast alternating current. The coil turns that into a flipping magnetic field. The field passes through the glass, and stirs up eddy currents in the pan. And the pan's own resistance turns those currents into heat. The hob doesn't heat the pan. The pan heats itself.",
 "25_end": "Next episode: how does a CPU cache keep a processor fed? Subscribe so you don't miss it.",
}
OUTPUT = "how_induction_hobs_work_ep40_narrated.mp4"

def render(name, fn, dur): S.render_to("ep40", name, fn, dur)

if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(S.preview("ep40", SCENES))
