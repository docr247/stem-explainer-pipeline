"""Tech 101, episode 34: How does a smoke alarm actually detect smoke? (ionisation vs photoelectric)
Style: blueprint. Format: versus (look inside each kind, race them on three fires, then decide what goes on the ceiling)."""
import math, sys, random
from PIL import ImageDraw
import style
from style import clamp, ease, prog, mix

S = style.get("blueprint")
W, H, FPS = S.W, S.H, S.FPS
VOICE, SPEED, LANG = S.VOICE, S.SPEED, S.LANG
BG, PANEL, LINE, TXT, DIM = S.BG, S.PANEL, S.LINE, S.TXT, S.DIM
CYAN, AMBER, GREEN, RED, PURPLE, BLUE = S.ACCENT, S.HILITE, S.GOOD, S.BAD, S.EXTRA, S.BLUE
F = S.fade

# one colour per idea, used the same way in every scene
ION = PURPLE           # the ionisation alarm
PHOTO = CYAN           # the photoelectric alarm
ALPHA = AMBER          # alpha particles / the radioactive source
POS, NEG = (255, 130, 110), (110, 170, 255)   # positive ions, negative charges
SMOKE = (150, 152, 166)
FIRE = (255, 130, 60)
ALERT = RED
HOUSE = (30, 40, 70)
METAL = (120, 136, 176)

# ---------------- timing ----------------
BASE = 10.0
def tl(t, dur): return t * BASE / max(dur, 1e-6)
def kin(T, a, d=0.5): return prog(T, a, a + d)

# ---------------- drawing helpers ----------------
def dot(d, x, y, r, col, k=1.0):
    if k > 0.01: d.ellipse([x - r, y - r, x + r, y + r], fill=F(col, k))

def ring(d, x, y, r, col, k=1.0, width=4):
    if k > 0.01 and r > 1: d.ellipse([x - r, y - r, x + r, y + r], outline=F(col, k), width=width)

def lerp(a, b, u): return (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u)

def block(d, x0, y0, x1, y1, title, sub=None, col=CYAN, k=1.0, size=34):
    if k <= 0.01: return
    S.box(d, (x0, y0, x1, y1), PANEL, col, 14, 4, k)
    cy = (y0 + y1) / 2
    S.text(d, ((x0 + x1) / 2, cy - (18 if sub else 0)), title, size, TXT, "Bold", "mm", k=k)
    if sub: S.text(d, ((x0 + x1) / 2, cy + 24), sub, 24, DIM, "Medium", "mm", k=k)

def tick(d, x, y, r, col=GREEN, k=1.0, width=6):
    if k <= 0.01: return
    d.line([x - r, y, x - r * 0.3, y + r * 0.7, x + r, y - r * 0.7], fill=F(col, k), width=width, joint="curve")

def cross(d, x, y, r, col=RED, k=1.0, width=6):
    if k <= 0.01: return
    d.line([x - r, y - r, x + r, y + r], fill=F(col, k), width=width)
    d.line([x - r, y + r, x + r, y - r], fill=F(col, k), width=width)

def particles(seed, n, x0, y0, x1, y1):
    rnd = random.Random(seed)
    return [(rnd.uniform(x0, x1), rnd.uniform(y0, y1), rnd.random(), rnd.random()) for _ in range(n)]

def drift(p, T, x0, y0, x1, y1, vx=0.0, vy=-12.0, wob=10):
    """Move a particle (x, y, a, b) slowly, wrapping inside the box."""
    x, y, a, b = p
    w, h = x1 - x0, y1 - y0
    nx = x0 + ((x - x0 + vx * T + wob * math.sin(T * (0.7 + a) + b * 6)) % w)
    ny = y0 + ((y - y0 + vy * T + wob * math.cos(T * (0.6 + b) + a * 6)) % h)
    return nx, ny

def alarm(d, x, y, r=110, k=1.0, col=DIM, ringing=0.0, T=0.0, label=None):
    """Side view of a ceiling-mounted alarm: a flattened dome hanging under the ceiling line at y."""
    if k <= 0.01: return
    d.rounded_rectangle([x - r, y, x + r, y + r * 0.42], int(r * 0.2), fill=F(PANEL, k), outline=F(col, k), width=4)
    for i in range(5):
        xx = x - r * 0.6 + i * r * 0.3
        d.line([xx, y + r * 0.12, xx, y + r * 0.3], fill=F(mix(BG, col, 0.6), k), width=3)
    on = ringing > 0.01 and (math.sin(T * 9) > -0.3)
    dot(d, x + r * 0.78, y + r * 0.21, r * 0.07, ALERT if on else mix(BG, GREEN, 0.6), k)
    if ringing > 0.01:
        for i in range(3):
            ph = (T * 0.9 + i / 3) % 1.0
            rr = r * (0.6 + 0.9 * ph)
            d.arc([x - rr, y + r * 0.42 - rr * 0.6, x + rr, y + r * 0.42 + rr * 0.9], 30, 150, fill=F(ALERT, k * ringing * (1 - ph)), width=5)
    if label: S.text(d, (x, y - 34), label, 30, col, "Bold", "mm", k=k)

def flame(d, x, y, s, T, k=1.0, seed=0):
    """A flickering flame standing on (x, y)."""
    if k <= 0.01: return
    for layer, (col, sc) in enumerate(((FIRE, 1.0), (AMBER, 0.62), ((255, 236, 170), 0.32))):
        pts = []
        for i in range(25):
            u = i / 24
            a = math.pi * u
            wob = 1 + 0.12 * math.sin(T * 5 + seed + i * 0.9)
            hx = math.cos(a) * 60 * s * sc
            hy = -math.sin(a) ** 0.6 * 150 * s * sc * wob * (1 + 0.6 * math.sin(a) ** 6)
            pts.append((x + hx, y + hy * (1 + 0.5 * (1 - abs(math.cos(a))))))
        pts = [(x + 60 * s * sc, y)] + pts + [(x - 60 * s * sc, y)]
        d.polygon(pts, fill=F(col, k))

def bin_(d, x, y, k=1.0):
    """A waste-paper bin standing on (x, y)."""
    if k <= 0.01: return
    d.polygon([(x - 70, y - 150), (x + 70, y - 150), (x + 55, y), (x - 55, y)], fill=F(HOUSE, k), outline=F(DIM, k))
    for i in range(4): d.line([x - 50 + i * 33, y - 140, x - 42 + i * 28, y - 10], fill=F(LINE, k), width=3)

def sofa(d, x, y, k=1.0, glow=0.0, T=0.0):
    """A generic sofa standing on (x, y), with a smouldering spot that glows."""
    if k <= 0.01: return
    c = mix(BG, (120, 90, 140), 0.8)
    d.rounded_rectangle([x - 200, y - 190, x + 200, y - 90], 26, fill=F(c, k))
    d.rounded_rectangle([x - 240, y - 130, x - 170, y - 20], 20, fill=F(mix(c, BG, 0.2), k))
    d.rounded_rectangle([x + 170, y - 130, x + 240, y - 20], 20, fill=F(mix(c, BG, 0.2), k))
    d.rounded_rectangle([x - 175, y - 100, x + 175, y - 30], 16, fill=F(mix(c, TXT, 0.08), k))
    d.rectangle([x - 210, y - 20, x - 190, y], fill=F(DIM, k)); d.rectangle([x + 190, y - 20, x + 210, y], fill=F(DIM, k))
    if glow > 0.01:
        g = glow * (0.75 + 0.25 * math.sin(T * 3))
        d.ellipse([x + 30, y - 85, x + 110, y - 55], fill=F(mix((120, 40, 20), FIRE, g), k))
        dot(d, x + 70, y - 70, 10, mix(FIRE, (255, 236, 170), g), k * g)

def toaster(d, x, y, k=1.0, T=0.0, burnt=0.0):
    if k <= 0.01: return
    d.rounded_rectangle([x - 130, y - 150, x + 130, y], 30, fill=F(METAL, k), outline=F(DIM, k), width=3)
    for sx in (-55, 25):
        d.rectangle([x + sx, y - 150, x + sx + 30, y - 138], fill=F(BG, k))
        toast = mix((220, 180, 110), (60, 40, 25), burnt)
        d.rounded_rectangle([x + sx - 4, y - 205, x + sx + 34, y - 140], 10, fill=F(toast, k))
    d.rectangle([x + 130, y - 90, x + 150, y - 70], fill=F(DIM, k))

def smoke_plume(d, x, y, T, k=1.0, n=26, height=380, spread=120, size=(10, 22), seed=1, col=SMOKE, vy=1.0):
    """Puffs rising from (x, y)."""
    if k <= 0.01: return
    rnd = random.Random(seed)
    for i in range(n):
        ph = (T * 0.12 * vy + i / n) % 1.0
        sx = rnd.uniform(-1, 1)
        r = size[0] + (size[1] - size[0]) * rnd.random()
        px = x + sx * spread * ph + 18 * math.sin(T + i)
        py = y - height * ph
        dot(d, px, py, r * (0.6 + ph), mix(BG, col, 0.75 * (1 - ph * 0.7)), k)

def battery_sym(d, x, y, k=1.0, col=DIM):
    """Battery symbol, centred on (x, y), terminals left/right."""
    if k <= 0.01: return
    d.line([x - 60, y, x - 12, y], fill=F(col, k), width=4)
    d.line([x - 12, y - 32, x - 12, y + 32], fill=F(col, k), width=6)
    d.line([x + 12, y - 18, x + 12, y + 18], fill=F(col, k), width=10)
    d.line([x + 12, y, x + 60, y], fill=F(col, k), width=4)

def meter(d, x, y, r, val, k=1.0, col=ION, label="current"):
    """A round analogue meter, val 0..1."""
    if k <= 0.01: return
    d.ellipse([x - r, y - r, x + r, y + r], fill=F(PANEL, k), outline=F(col, k), width=4)
    d.arc([x - r * 0.8, y - r * 0.8, x + r * 0.8, y + r * 0.8], 200, 340, fill=F(LINE, k), width=4)
    a = math.radians(200 + 140 * clamp(val))
    d.line([x, y, x + r * 0.72 * math.cos(a), y + r * 0.72 * math.sin(a)], fill=F(TXT, k), width=5)
    dot(d, x, y, 8, TXT, k)
    S.text(d, (x, y + r * 0.45), label, 22, DIM, "Bold", "mm", k=k)

def plates(d, x0, y0, x1, y1, k=1.0, col=ION):
    """Ionisation chamber: + plate at top, - plate at bottom (inside box x0..x1, y0..y1)."""
    if k <= 0.01: return
    S.box(d, (x0, y0, x1, y1), mix(BG, PANEL, 0.6), LINE, 16, 3, k)
    d.rectangle([x0 + 30, y0 + 24, x1 - 30, y0 + 40], fill=F(POS, k))
    d.rectangle([x0 + 30, y1 - 40, x1 - 30, y1 - 24], fill=F(NEG, k))
    S.text(d, (x0 - 34, y0 + 32), "+", 46, POS, "Bold", "mm", k=k)
    S.text(d, (x0 - 34, y1 - 32), "−", 46, NEG, "Bold", "mm", k=k)

def source(d, x, y, k=1.0):
    """The americium source: a small disc on the bottom plate."""
    if k <= 0.01: return
    d.rounded_rectangle([x - 46, y - 18, x + 46, y + 4], 6, fill=F(ALPHA, k))
    S.text(d, (x, y + 34), "source", 22, ALPHA, "Bold", "mm", k=k)

def ion_cloud(d, x0, y0, x1, y1, T, k=1.0, n=40, seed=3, smoke=0.0, sx=None):
    """Positive ions drift down to the − plate, negative charges drift up to the + plate.
    With smoke, many charges stick to slow smoke particles instead."""
    if k <= 0.01: return
    rnd = random.Random(seed)
    hh = y1 - y0
    for i in range(n):
        x = rnd.uniform(x0 + 20, x1 - 20)
        ph = (T * 0.25 + rnd.random()) % 1.0
        stuck = rnd.random() < smoke * 0.85
        if stuck: continue
        if i % 2 == 0:
            y = y0 + 20 + (hh - 40) * ph
            col, s = POS, "+"
        else:
            y = y1 - 20 - (hh - 40) * ph
            col, s = NEG, "−"
        dot(d, x, y, 11, mix(BG, col, 0.85), k)
        S.text(d, (x, y - 1), s, 20, BG, "Bold", "mm", k=k)

def alpha_tracks(d, x, y, T, k=1.0, n=7, L=150):
    if k <= 0.01: return
    for i in range(n):
        a = math.radians(30 + 120 * (i + 0.5) / n)
        ph = (T * 0.6 + i * 0.37) % 1.0
        r0, r1 = L * max(0, ph - 0.35), L * ph
        p0 = (x + r0 * math.cos(a), y - 20 - r0 * math.sin(a))
        p1 = (x + r1 * math.cos(a), y - 20 - r1 * math.sin(a))
        d.line([p0, p1], fill=F(ALPHA, k * (1 - ph * 0.6)), width=5)
        dot(d, p1[0], p1[1], 6, ALPHA, k * (1 - ph * 0.6))

def octagon(cx, cy, r, rot=math.pi / 8):
    return [(cx + r * math.cos(rot + i * math.pi / 4), cy + r * math.sin(rot + i * math.pi / 4)) for i in range(8)]

def photo_chamber(d, cx, cy, R, k=1.0, baffles=True):
    """Dark optical chamber (seen from below) with a ring of angled baffles: the labyrinth."""
    if k <= 0.01: return
    d.polygon(octagon(cx, cy, R + 30), fill=F((6, 9, 18), k), outline=F(LINE, k))
    if baffles:
        for i in range(16):
            a = i * 2 * math.pi / 16
            p0 = (cx + (R + 22) * math.cos(a), cy + (R + 22) * math.sin(a))
            p1 = (cx + (R - 18) * math.cos(a + 0.28), cy + (R - 18) * math.sin(a + 0.28))
            d.line([p0, p1], fill=F(METAL, k), width=7)
            p2 = (cx + (R - 18) * math.cos(a + 0.28) + 22 * math.cos(a + 1.8), cy + (R - 18) * math.sin(a + 0.28) + 22 * math.sin(a + 1.8))
            d.line([p1, p2], fill=F(METAL, k), width=7)

LED_A, PD_A = math.radians(180), math.radians(118)   # LED on the left; photodiode below, off the beam

def led_pd(d, cx, cy, R, k=1.0, beam=1.0, T=0.0, smoke=0.0, scatter_seed=5, n_smoke=18, pd_level=0.0):
    """LED fires a beam across the chamber into a light trap; the photodiode sits off to the side."""
    lx, ly = cx + (R - 40) * math.cos(LED_A), cy + (R - 40) * math.sin(LED_A)
    tx, ty = cx + (R - 40), cy
    px, py = cx + (R - 50) * math.cos(PD_A), cy + (R - 50) * math.sin(PD_A)
    if k <= 0.01: return (lx, ly), (px, py), (tx, ty)
    # beam
    if beam > 0.01:
        d.polygon([(lx + 30, ly - 12), (tx, ty - 34), (tx, ty + 34), (lx + 30, ly + 12)], fill=F(mix(BG, (255, 120, 140), 0.28), k * beam))
        d.line([lx + 30, ly, tx, ty], fill=F((255, 120, 140), k * beam), width=3)
    # light trap
    d.rounded_rectangle([tx - 10, ty - 44, tx + 26, ty + 44], 6, fill=F((2, 3, 8), k), outline=F(DIM, k), width=3)
    # LED
    d.rounded_rectangle([lx - 36, ly - 22, lx + 24, ly + 22], 8, fill=F((255, 120, 140), k))
    d.polygon([(lx + 24, ly - 22), (lx + 40, ly), (lx + 24, ly + 22)], fill=F((255, 120, 140), k))
    # photodiode
    ang = math.atan2(cy - py, cx - px)
    c, s = math.cos(ang), math.sin(ang)
    sq = [(-26, -30), (26, -30), (26, 30), (-26, 30)]
    pts = [(px + u * c - v * s, py + u * s + v * c) for u, v in sq]
    d.polygon(pts, fill=F(mix(BG, PHOTO, 0.4 + 0.6 * clamp(pd_level)), k), outline=F(PHOTO, k))
    # smoke in the beam, scattering light toward the photodiode
    if smoke > 0.01:
        rnd = random.Random(scatter_seed)
        for i in range(n_smoke):
            u = rnd.uniform(0.15, 0.85)
            x = lx + (tx - lx) * u + 8 * math.sin(T + i)
            y = ly + rnd.uniform(-60, 60) + 10 * math.cos(T * 0.8 + i)
            kk = k * clamp(smoke * n_smoke - i)
            if kk <= 0.01: continue
            dot(d, x, y, 13, SMOKE, kk)
            if abs(y - ly) < 28 * beam + 1 and beam > 0.3:
                d.line([x, y, px, py], fill=F(mix(BG, (255, 120, 140), 0.7), kk * beam), width=3)
    return (lx, ly), (px, py), (tx, ty)

def bar(d, x0, y, w, frac, col, k=1.0, label=None, h=46, thresh=None):
    if k <= 0.01: return
    d.rounded_rectangle([x0, y - h / 2, x0 + w, y + h / 2], 10, fill=F(mix(BG, LINE, 0.4), k))
    if frac > 0.005: d.rounded_rectangle([x0, y - h / 2, x0 + w * clamp(frac), y + h / 2], 10, fill=F(col, k))
    if thresh is not None:
        tx = x0 + w * thresh
        d.line([tx, y - h / 2 - 12, tx, y + h / 2 + 12], fill=F(ALERT, k), width=4)
    if label: S.text(d, (x0 - 24, y), label, 32, col, "Bold", "rm", k=k)

def house(d, x0, y0, x1, y1, k=1.0):
    """Cross-section of a two-room house: walls, ceiling and roof."""
    if k <= 0.01: return
    d.polygon([(x0 - 30, y0), ((x0 + x1) / 2, y0 - 120), (x1 + 30, y0)], fill=F(HOUSE, k), outline=F(DIM, k))
    d.rectangle([x0, y0, x1, y1], outline=F(DIM, k), width=5)
    d.line([x0, y1, x1, y1], fill=F(LINE, k), width=6)

def piezo(d, x, y, r, T, k=1.0, amp=1.0):
    """A piezo disc seen side-on, flexing, with sound waves."""
    if k <= 0.01: return
    bend = 14 * amp * math.sin(T * 14)
    pts_top = [(x - r + 2 * r * i / 20, y - 8 - bend * math.sin(math.pi * i / 20)) for i in range(21)]
    pts_bot = [(x - r + 2 * r * i / 20, y + 8 - bend * math.sin(math.pi * i / 20)) for i in range(20, -1, -1)]
    d.polygon(pts_top + pts_bot, fill=F(AMBER, k))
    for i in range(4):
        ph = (T * 0.8 + i / 4) % 1.0
        rr = r * 0.6 + 380 * ph
        d.arc([x - rr, y - rr, x + rr, y + rr], 230, 310, fill=F(TXT, k * amp * (1 - ph)), width=5)

# ======================= chapter 0 =======================
def s_hook(d, t, dur):
    T = tl(t, dur)
    k = kin(T, 0.2)
    d.line([160, 300, 1760, 300], fill=F(LINE, k), width=6)
    toast = kin(T, 1.0) * (1 - kin(T, 5.0))
    smoul = kin(T, 5.4)
    alarm(d, 640, 300, 120, k, ION, ringing=kin(T, 3.0, 0.3) * (1 - kin(T, 5.0)), T=T, label=None)
    alarm(d, 1280, 300, 120, k, PHOTO, ringing=kin(T, 7.6, 0.3), T=T, label=None)
    S.text(d, (640, 255), "ionisation", 32, ION, "Bold", "mm", k=k)
    S.text(d, (1280, 255), "photoelectric", 32, PHOTO, "Bold", "mm", k=k)
    toaster(d, 640, 800, toast, T, burnt=kin(T, 1.4, 2.0))
    smoke_plume(d, 640, 590, T, toast * kin(T, 1.6), 20, 160, 80, (8, 16), 2)
    sofa(d, 1280, 820, smoul, glow=kin(T, 5.8), T=T)
    smoke_plume(d, 1350, 740, T, smoul * kin(T, 6.0), 26, 260, 110, (12, 26), 4, vy=0.6)
    S.chrome(d, "", "", "Burnt toast sets off one alarm. A smouldering sofa sets off the other one first. Same job, two different kinds of physics.", t, dur)

def s_cover(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "", "Ionisation vs photoelectric", "Look inside each kind, race them on three different fires, then decide what belongs on your ceiling.", t, dur)
    items = [("1", "Smoke", "what an alarm actually senses", SMOKE), ("2", "Ionisation", "charged air and a tiny current", ION),
             ("3", "Photoelectric", "a dark maze and scattered light", PHOTO), ("4", "Head to head", "flames, smoulder and toast", FIRE),
             ("5", "The rest", "the chip, the horn, the chirp", AMBER), ("6", "Which one?", "what to put on your ceiling", GREEN)]
    for i, (num, a, b, c) in enumerate(items):
        kk = kin(T, 0.6 + i * 0.6)
        col, row = i % 2, i // 2
        x, y = 200 + col * 800, 270 + row * 150
        S.box(d, (x, y, x + 720, y + 120), PANEL, c, 16, 3, kk)
        dot(d, x + 58, y + 60, 32, c, kk)
        S.text(d, (x + 58, y + 60), num, 34, BG, "Bold", "mm", k=kk)
        S.text(d, (x + 120, y + 42), a, 36, TXT, "Bold", "lm", k=kk)
        S.text(d, (x + 120, y + 85), b, 26, DIM, "Medium", "lm", k=kk)

# ======================= chapter 1: smoke =======================
def s_smoke(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 1 · SMOKE", "Smoke is particles", "Smoke is a cloud of tiny particles. Flaming fires make swarms of very small ones; smouldering fires make fewer, bigger ones.", t, dur)
    for i, (cx, title, n, rr, col, st) in enumerate(((560, "flaming fire", 90, (3, 6), FIRE, 0.4), (1360, "smouldering fire", 26, (11, 20), SMOKE, 2.4))):
        kk = kin(T, st)
        ring(d, cx, 540, 250, col, kk, 5)
        rnd = random.Random(10 + i)
        for j in range(n):
            a, r = rnd.uniform(0, 2 * math.pi), 225 * math.sqrt(rnd.random())
            x, y = cx + r * math.cos(a) + 8 * math.sin(T + j), 540 + r * math.sin(a) + 8 * math.cos(T * 0.8 + j)
            if math.hypot(x - cx, y - 540) > 236: continue
            dot(d, x, y, rnd.uniform(*rr), mix(SMOKE, TXT, 0.3), kk * kin(T, st + 0.3 + j * 0.01, 0.4))
        S.text(d, (cx, 245), title, 36, col, "Bold", "mm", k=kk)
    S.text(d, (560, 830), "many tiny particles", 30, TXT, "Bold", "mm", k=kin(T, 1.4))
    S.text(d, (1360, 830), "fewer, bigger particles", 30, TXT, "Bold", "mm", k=kin(T, 3.4))
    S.pill(d, (960, 540), "magnified", 24, DIM, kin(T, 4.4))

def s_asleep(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 1 · SMOKE", "Why it waits on the ceiling", "Smoke won't reliably wake a sleeping person. Hot smoke rises and spreads under the ceiling, so that's where the alarm waits.", t, dur)
    k = kin(T, 0.2)
    house(d, 360, 330, 1560, 860, k)
    d.line([960, 330, 960, 700], fill=F(DIM, k), width=5)
    # bed in the left room, fire in the right room
    d.rounded_rectangle([450, 760, 760, 820], 12, fill=F(mix(BG, BLUE, 0.5), k))
    d.rounded_rectangle([460, 735, 560, 765], 12, fill=F(TXT, k))
    S.text(d, (605, 712), "z z z", 34, DIM, "Bold", "mm", k=k * (0.6 + 0.4 * math.sin(T * 2)))
    bin_(d, 1300, 860, k)
    flame(d, 1300, 712, 0.55, T, kin(T, 0.6))
    # smoke layer filling down from the ceiling
    fill = kin(T, 1.2, 6.0)
    rnd = random.Random(7)
    for j in range(80):
        x = rnd.uniform(380, 1540)
        y = 345 + rnd.uniform(0, 1) * 220 * fill
        if x < 960 and y > 345 + 220 * fill * 0.55 and x < 960 - 200 * (1 - fill): continue
        dot(d, x + 10 * math.sin(T + j), y, rnd.uniform(8, 18), mix(BG, SMOKE, 0.55), k * clamp(fill * 3 - (1540 - x) / 900))
    smoke_plume(d, 1300, 700, T, kin(T, 0.8), 18, 330, 70, (10, 20), 9, vy=1.4)
    alarm(d, 660, 330, 80, k, PHOTO, ringing=kin(T, 6.2, 0.3), T=T)
    S.text(d, (1300, 960 - 70 - 104 - 30), "", 20, DIM, k=0)
    S.pill(d, (1250, 420), "smoke collects up here", 26, SMOKE, kin(T, 3.0))

# ======================= chapter 2: ionisation =======================
CH = (560, 330, 1200, 800)   # the ionisation chamber box used in this chapter

def chamber_base(d, T, k, smoke=0.0, src=True, tracks=0.0, ions=0.0, meter_val=None):
    x0, y0, x1, y1 = CH
    plates(d, x0, y0, x1, y1, k)
    # wiring: + plate -> battery -> meter -> − plate, drawn on the right
    d.line([x1 - 30, y0 + 32, x1 + 120, y0 + 32, x1 + 120, y1 - 32, x1 - 30, y1 - 32], fill=F(LINE, k), width=4)
    d.rectangle([x1 + 96, (y0 + y1) / 2 - 150, x1 + 144, (y0 + y1) / 2 - 30], fill=F(BG, k))
    battery_sym(d, x1 + 120, (y0 + y1) / 2 - 90, k)
    if meter_val is not None:
        meter(d, x1 + 120, (y0 + y1) / 2 + 90, 70, meter_val, k)
    if src: source(d, (x0 + x1) / 2, y1 - 44, k)
    alpha_tracks(d, (x0 + x1) / 2, y1 - 44, T, k * tracks, 7, 170)
    ion_cloud(d, x0 + 20, y0 + 40, x1 - 20, y1 - 50, T, k * ions, 44, 3, smoke)
    if smoke > 0.01:
        for j, p in enumerate(particles(21, 14, x0 + 40, y0 + 60, x1 - 40, y1 - 80)):
            kk = k * clamp(smoke * 14 - j)
            if kk <= 0.01: continue
            x, y = drift(p, T, x0 + 40, y0 + 60, x1 - 40, y1 - 80, 0, -6)
            dot(d, x, y, 20, SMOKE, kk)
            for m in range(3):
                a = m * 2.1 + p[2] * 6
                cx, cy = x + 22 * math.cos(a), y + 22 * math.sin(a)
                dot(d, cx, cy, 8, POS if m % 2 else NEG, kk * 0.9)

def s_ionchamber(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 2 · IONISATION", "Two plates and a gap", "Inside is a small chamber open to the air, with two metal plates and a voltage across the gap. Normally air won't conduct.", t, dur)
    k = kin(T, 0.2)
    chamber_base(d, T, k, src=False, meter_val=0.0)
    rnd = random.Random(4)
    for j in range(40):
        x, y = CH[0] + 40 + rnd.random() * 560, CH[1] + 70 + rnd.random() * 380
        dot(d, x + 6 * math.sin(T + j), y + 6 * math.cos(T + j), 6, mix(BG, DIM, 0.6), kin(T, 1.4))
    S.text(d, (300, 470), "air", 36, DIM, "Bold", "mm", k=kin(T, 1.4))
    S.text(d, (300, 520), "neutral molecules", 26, DIM, "Medium", "mm", k=kin(T, 1.4))
    S.text(d, (300, 640), "no current", 34, TXT, "Bold", "mm", k=kin(T, 3.0))

def s_alpha(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 2 · IONISATION", "A tiny radioactive source", "A speck of americium-241 fires alpha particles into the air. They knock electrons off molecules, leaving charged pairs.", t, dur)
    k = kin(T, 0.2)
    chamber_base(d, T, k, tracks=kin(T, 0.8), ions=kin(T, 3.0), meter_val=None)
    S.text(d, (290, 380), "americium-241", 34, ALPHA, "Bold", "mm", k=kin(T, 1.0))
    S.text(d, (290, 430), "a fraction of a", 26, DIM, "Medium", "mm", k=kin(T, 1.6))
    S.text(d, (290, 465), "millionth of a gram", 26, DIM, "Medium", "mm", k=kin(T, 1.6))
    S.text(d, (290, 580), "alpha particles", 30, ALPHA, "Bold", "mm", k=kin(T, 2.4))
    S.text(d, (290, 620), "go only a few cm in air", 26, DIM, "Medium", "mm", k=kin(T, 2.4))
    # legend
    dot(d, 130, 720, 13, POS, kin(T, 3.4)); S.text(d, (155, 720), "positive ion", 26, POS, "Bold", "lm", k=kin(T, 3.4))
    dot(d, 130, 770, 13, NEG, kin(T, 3.8)); S.text(d, (155, 770), "electron / negative ion", 26, NEG, "Bold", "lm", k=kin(T, 3.8))

def s_current(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 2 · IONISATION", "A tiny, steady current", "The voltage pulls the charges apart: positive to one plate, negative to the other. That's a small current, flowing all the time.", t, dur)
    k = kin(T, 0.2)
    chamber_base(d, T, k, tracks=1.0, ions=1.0, meter_val=0.7 * kin(T, 1.0, 1.5))
    S.text(d, (290, 430), "charges drift", 32, TXT, "Bold", "mm", k=kin(T, 1.6))
    S.text(d, (290, 475), "to the plates", 32, TXT, "Bold", "mm", k=kin(T, 1.6))
    S.pill(d, (290, 620), "far less than", 24, ION, kin(T, 3.0))
    S.pill(d, (290, 675), "a billionth of an amp", 24, ION, kin(T, 3.0))

def s_smokeion(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 2 · IONISATION", "Smoke steals the charges", "Smoke drifts in. Charges stick to the heavy, slow smoke particles instead of reaching the plates, so the current drops.", t, dur)
    k = kin(T, 0.2)
    sm = kin(T, 1.0, 4.0)
    chamber_base(d, T, k, smoke=sm, tracks=1.0, ions=1.0, meter_val=0.7 - 0.45 * sm)
    S.text(d, (290, 430), "smoke in", 34, SMOKE, "Bold", "mm", k=kin(T, 1.0))
    for i in range(3):
        y = 500 + i * 60
        S.arrow(d, (180, y), (420, y), SMOKE, 5, kin(T, 1.2 + i * 0.3))
    S.text(d, (290, 760), "current falls", 34, ALERT, "Bold", "mm", k=kin(T, 4.2))

def s_threshold(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 2 · IONISATION", "Watching for the drop", "The circuit compares the current with a reference. A second, mostly sealed chamber helps cancel slow changes in the air itself.", t, dur)
    x0, y0, w, h = 200, 280, 1000, 460
    k = kin(T, 0.2)
    d.line([x0, y0, x0, y0 + h, x0 + w, y0 + h], fill=F(LINE, k), width=3)
    S.text(d, (x0 + 12, y0 - 24), "chamber current", 24, DIM, "Bold", "lm", k=k)
    S.text(d, (x0 + w, y0 + h + 30), "time", 24, DIM, "Bold", "rm", k=k)
    ty = y0 + h * 0.62
    d.line([x0, ty, x0 + w, ty], fill=F(ALERT, kin(T, 1.0)), width=4)
    S.text(d, (x0 + 20, ty - 26), "alarm level", 26, ALERT, "Bold", "lm", k=kin(T, 1.0))
    u = kin(T, 1.2, 5.0)
    def cur(s):
        base = 0.22 + 0.015 * math.sin(s * 40)
        return base + (0.0 if s < 0.5 else 0.55 * ease((s - 0.5) / 0.4))
    pts = [(x0 + w * s, y0 + h * cur(s)) for s in [i / 200 * u for i in range(201)]]
    if len(pts) > 1: d.line(pts, fill=F(ION, k), width=6, joint="curve")
    S.text(d, (x0 + w * 0.25, y0 + h * 0.12), "clean air", 26, DIM, "Bold", "mm", k=kin(T, 1.6))
    S.text(d, (x0 + w * 0.80, y0 + h * 0.98 - 40), "smoke", 26, SMOKE, "Bold", "mm", k=kin(T, 4.4))
    S.pill(d, (x0 + w * 0.88, y0 + h * 0.85 - 120), "ALARM", 34, ALERT, kin(T, 5.6))
    # reference chamber
    kr = kin(T, 6.6)
    S.box(d, (1340, 330, 1740, 560), PANEL, LINE, 14, 3, kr)
    d.rectangle([1380, 360, 1700, 372], fill=F(POS, kr)); d.rectangle([1380, 518, 1700, 530], fill=F(NEG, kr))
    S.text(d, (1540, 445), "reference chamber", 30, TXT, "Bold", "mm", k=kr)
    S.text(d, (1540, 620), "humidity, temperature", 26, DIM, "Medium", "mm", k=kr)
    S.text(d, (1540, 660), "and pressure affect both", 26, DIM, "Medium", "mm", k=kr)

def s_amsafe(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 2 · IONISATION", "Is that safe?", "Alpha particles can't get through skin or the alarm's case. The risk is from opening it, so don't, and follow local disposal rules.", t, dur)
    cards = [("Stopped easily", "a sheet of paper or your skin stops alpha", ALPHA, 0.4),
             ("Sealed in metal", "the source sits inside a closed chamber", GREEN, 1.6),
             ("Lasts for centuries", "americium-241: half-life about 432 years", ION, 2.8),
             ("Don't open it", "dispose of it as local rules say", ALERT, 4.0)]
    for i, (a, b, col, st) in enumerate(cards):
        kk = kin(T, st)
        c, r = i % 2, i // 2
        x, y = 190 + c * 800, 290 + r * 240
        S.box(d, (x, y, x + 740, y + 190), PANEL, col, 16, 3, kk)
        S.text(d, (x + 40, y + 70), a, 40, TXT, "Bold", "lm", k=kk)
        S.text(d, (x + 40, y + 132), b, 28, DIM, "Bold", "lm", k=kk)
        if i < 3: tick(d, x + 680, y + 70, 22, col, kk)
        else: cross(d, x + 680, y + 70, 20, col, kk)

# ======================= chapter 3: photoelectric =======================
PC = (960, 560, 250)   # photo chamber centre and radius

def s_photochamber(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 3 · PHOTOELECTRIC", "A dark maze", "A photoelectric alarm has a black chamber ringed by baffles: a labyrinth. Smoke can wander in, but outside light can't.", t, dur)
    cx, cy, R = PC
    k = kin(T, 0.2)
    photo_chamber(d, cx, cy, R, k)
    # smoke wandering in through the gaps
    for i in range(6):
        a = math.radians(20 + i * 60)
        ph = (T * 0.18 + i * 0.17) % 1.0
        r = R + 140 - 220 * ph
        x, y = cx + r * math.cos(a + 0.5 * ph), cy + r * math.sin(a + 0.5 * ph)
        dot(d, x, y, 15, SMOKE, kin(T, 1.6) * (1 - ph * 0.5))
    # outside light blocked
    kl = kin(T, 3.4)
    for i, a in enumerate((math.radians(-35), math.radians(215))):
        sx, sy = cx + (R + 260) * math.cos(a), cy + (R + 260) * math.sin(a)
        ex, ey = cx + (R + 40) * math.cos(a), cy + (R + 40) * math.sin(a)
        d.line([sx, sy, ex, ey], fill=F(AMBER, kl), width=6)
        cross(d, ex, ey, 18, ALERT, kin(T, 4.2))
    S.text(d, (300, 380), "smoke: in", 34, SMOKE, "Bold", "mm", k=kin(T, 1.6))
    S.text(d, (1620, 380), "light: blocked", 34, AMBER, "Bold", "mm", k=kin(T, 3.4))
    S.pill(d, (cx, cy), "seen from below", 24, DIM, kin(T, 5.0))

def s_dark(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 3 · PHOTOELECTRIC", "A light that misses on purpose", "An LED, often infrared, shines across the chamber into a trap. The light sensor sits off to the side, out of the beam.", t, dur)
    cx, cy, R = PC
    k = kin(T, 0.2)
    photo_chamber(d, cx, cy, R, k, baffles=True)
    (lx, ly), (px, py), (tx, ty) = led_pd(d, cx, cy, R, k, beam=kin(T, 1.4), T=T)
    S.text(d, (420, ly - 70), "LED", 34, (255, 120, 140), "Bold", "mm", k=kin(T, 1.0))
    S.text(d, (420, ly - 25), "often infrared", 26, DIM, "Medium", "mm", k=kin(T, 1.0))
    S.text(d, (1520, ty - 25), "light trap", 32, DIM, "Bold", "mm", k=kin(T, 2.4))
    S.text(d, (560, 790), "light sensor", 32, PHOTO, "Bold", "mm", k=kin(T, 3.2))
    S.text(d, (560, 832), "(photodiode)", 26, DIM, "Medium", "mm", k=kin(T, 3.2))
    S.pill(d, (1500, 760), "clean air: almost dark", 28, PHOTO, kin(T, 4.6))

def s_scatter(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 3 · PHOTOELECTRIC", "Smoke bounces light sideways", "Smoke particles in the beam scatter light in all directions, and some reaches the sensor. Bigger particles scatter more.", t, dur)
    cx, cy, R = 760, 560, 250
    k = kin(T, 0.2)
    sm = kin(T, 1.0, 4.5)
    photo_chamber(d, cx, cy, R, k)
    led_pd(d, cx, cy, R, k, beam=1.0, T=T, smoke=sm, pd_level=sm)
    # sensor reading
    kb = kin(T, 0.8)
    S.text(d, (1500, 340), "light at the sensor", 30, DIM, "Bold", "mm", k=kb)
    bx0, bw = 1240, 520
    reading = 0.06 + 0.8 * sm
    bar(d, bx0, 420, bw, reading, PHOTO, kb, None, 54, thresh=0.55)
    S.text(d, (bx0 + bw * 0.55, 480), "alarm level", 24, ALERT, "Bold", "mm", k=kb)
    S.pill(d, (1500, 600), "ALARM", 36, ALERT, kin(T, 5.4) * (0.6 + 0.4 * (math.sin(T * 8) > 0)))
    S.text(d, (1500, 720), "more light = more smoke", 30, TXT, "Bold", "mm", k=kin(T, 6.2))

def s_pulse(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 3 · PHOTOELECTRIC", "Blink, look, sleep", "To save the battery, the LED flashes briefly every few seconds. The chip checks each flash, and wants several in a row before it sounds.", t, dur)
    x0, y0, w = 220, 380, 1480
    k = kin(T, 0.2)
    d.line([x0, y0 + 160, x0 + w, y0 + 160], fill=F(LINE, k), width=3)
    S.text(d, (x0, y0 - 40), "LED", 30, (255, 120, 140), "Bold", "lm", k=k)
    S.text(d, (x0 + w, y0 + 200), "time", 24, DIM, "Bold", "rm", k=k)
    n = 9
    u = kin(T, 0.6, 6.0)
    for i in range(n):
        x = x0 + 80 + i * (w - 160) / (n - 1)
        if (i + 0.5) / n > u: break
        d.rectangle([x - 6, y0 + 20, x + 6, y0 + 160], fill=F((255, 120, 140), k))
        hit = i >= 5
        y = y0 + 300
        dot(d, x, y, 22, ALERT if hit else mix(BG, PHOTO, 0.5), k)
        S.text(d, (x, y), "!" if hit else "", 28, BG, "Bold", "mm", k=k)
    S.text(d, (x0, y0 + 300), "check", 28, DIM, "Bold", "rm", k=k)
    S.text(d, (x0 + 80 + 7 * (w - 160) / 8, y0 + 390), "several in a row: sound the alarm", 30, ALERT, "Bold", "mm", k=kin(T, 6.2))
    S.pill(d, (x0 + 340, y0 + 400), "timing is an example", 24, DIM, kin(T, 1.0))

# ======================= chapter 4: head to head =======================
def race(d, T, k, ion_frac, photo_frac, x0=980, y_ion=430, y_photo=580):
    bar(d, x0 + 220, y_ion, 620, ion_frac, ION, k, "ionisation", 54, 1.0)
    bar(d, x0 + 220, y_photo, 620, photo_frac, PHOTO, k, "photoelectric", 54, 1.0)
    if ion_frac >= 1: S.pill(d, (x0 + 840, y_ion - 70), "ALARM", 26, ALERT, k)
    if photo_frac >= 1: S.pill(d, (x0 + 840, y_photo + 70), "ALARM", 26, ALERT, k)

def s_flaming(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 4 · HEAD TO HEAD", "Race 1: a flaming fire", "Fast, flaming fires pour out tiny particles. Ionisation alarms often catch these a little sooner, though both respond.", t, dur)
    k = kin(T, 0.2)
    bin_(d, 470, 820, k)
    flame(d, 470, 676, 0.75, T, kin(T, 0.6))
    smoke_plume(d, 470, 540, T, kin(T, 1.0), 40, 260, 120, (3, 7), 12, vy=2.0)
    u = kin(T, 1.4, 5.5)
    race(d, T, k, clamp(u * 1.15), clamp(u * 0.95))
    S.text(d, (1430, 740), "tiny particles: a small edge to ionisation", 28, TXT, "Bold", "mm", k=kin(T, 7.0))
    S.pill(d, (1430, 300), "typical result, not a lab test", 22, DIM, kin(T, 1.0))

def s_smoulder(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 4 · HEAD TO HEAD", "Race 2: a smouldering fire", "A slow, smouldering fire makes bigger particles. Here photoelectric alarms often sound much earlier, sometimes by many minutes.", t, dur)
    k = kin(T, 0.2)
    sofa(d, 470, 820, k, glow=kin(T, 0.6), T=T)
    smoke_plume(d, 540, 735, T, kin(T, 1.0), 26, 360, 140, (14, 28), 13, vy=0.6)
    u = kin(T, 1.4, 6.5)
    race(d, T, k, clamp(u * 0.45), clamp(u * 1.2))
    S.text(d, (1430, 740), "bigger particles: photoelectric wins clearly", 28, TXT, "Bold", "mm", k=kin(T, 7.0))
    S.pill(d, (1430, 300), "typical result, not a lab test", 22, DIM, kin(T, 1.0))

def s_toast(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 4 · HEAD TO HEAD", "Race 3: burnt toast", "Ionisation alarms are more prone to false alarms from cooking. The real danger is someone pulling the battery out, and forgetting.", t, dur)
    k = kin(T, 0.2)
    toaster(d, 470, 820, k, T, burnt=kin(T, 0.6, 3.0))
    smoke_plume(d, 470, 610, T, kin(T, 1.0), 30, 260, 90, (4, 9), 14, vy=1.6)
    u = kin(T, 1.2, 4.0)
    race(d, T, k, clamp(u * 1.1), clamp(u * 0.4))
    kd = kin(T, 5.4)
    S.box(d, (1140, 680, 1780, 800), PANEL, ALERT, 16, 3, kd)
    S.text(d, (1460, 740), "a disabled alarm protects no one", 30, ALERT, "Bold", "mm", k=kd)

def s_table(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 4 · HEAD TO HEAD", "The scorecard", "Neither one is best at everything. Each has a fire it's quick on, and a weak spot.", t, dur)
    rows = [("", "Ionisation", "Photoelectric"), ("senses", "charges stuck to smoke", "light scattered by smoke"),
            ("quicker on", "fast, flaming fires", "slow, smouldering fires"), ("weaker on", "smouldering fires", "some flaming fires"),
            ("false alarms", "cooking smoke", "steam and dust can trigger it")]
    xs = (200, 560, 1170)
    for i, row in enumerate(rows):
        kk = kin(T, 0.4 + i * 0.7)
        y = 290 + i * 112
        if i: d.line([200, y - 50, 1740, y - 50], fill=F(LINE, kk), width=2)
        for j, cell in enumerate(row):
            col = (ION if j == 1 else PHOTO if j == 2 else DIM) if i == 0 else (DIM if j == 0 else TXT)
            S.text(d, (xs[j], y), cell, 38 if i == 0 else 32, col, "Bold", "lm", k=kk)

# ======================= chapter 5: the rest =======================
def s_brain(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 5 · THE REST", "A low-power chip decides", "Either sensor feeds a small, low-power chip. It reads the sensor, checks the reading holds, then drives the horn.", t, dur)
    k = kin(T, 0.2)
    block(d, 140, 400, 440, 560, "Sensor", "chamber or optics", PHOTO, k)
    S.arrow(d, (450, 480), (590, 480), TXT, 5, kin(T, 1.2))
    block(d, 600, 400, 900, 560, "Amplifier", "tiny signal → usable", AMBER, kin(T, 1.2))
    S.arrow(d, (910, 480), (1050, 480), TXT, 5, kin(T, 2.4))
    block(d, 1060, 380, 1420, 580, "Chip", "compare and confirm", ION, kin(T, 2.4), 40)
    S.arrow(d, (1430, 480), (1570, 480), TXT, 5, kin(T, 3.6))
    block(d, 1580, 400, 1800, 560, "Horn", None, ALERT, kin(T, 3.6))
    kb = kin(T, 4.8)
    block(d, 1060, 680, 1420, 800, "Battery", "or mains + backup", GREEN, kb, 32)
    S.arrow(d, (1240, 670), (1240, 590), GREEN, 4, kb)

def s_horn(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 5 · THE REST", "A piezo horn", "The horn is a piezoelectric disc that flexes when voltage is applied. Driven thousands of times a second, it shrieks.", t, dur)
    k = kin(T, 0.2)
    piezo(d, 560, 640, 170, T, k, amp=kin(T, 1.6))
    S.text(d, (560, 760), "piezo disc", 32, AMBER, "Bold", "mm", k=k)
    S.text(d, (560, 805), "bends with voltage", 26, DIM, "Medium", "mm", k=k)
    kk = kin(T, 3.4)
    S.box(d, (1100, 380, 1720, 640), PANEL, ALERT, 16, 3, kk)
    S.text(d, (1410, 460), "LOUD", 60, ALERT, "Bold", "mm", k=kk)
    S.text(d, (1410, 540), "typically about 85 dB", 32, TXT, "Bold", "mm", k=kk)
    S.text(d, (1410, 588), "measured 3 m away", 26, DIM, "Medium", "mm", k=kk)

def s_chirp(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 5 · THE REST", "The chirp and the button", "The chip also watches its own battery. When it runs low, it chirps. The test button checks the battery, circuit and horn.", t, dur)
    k = kin(T, 0.2)
    x0, y0, w, h = 200, 320, 820, 360
    d.line([x0, y0, x0, y0 + h, x0 + w, y0 + h], fill=F(LINE, k), width=3)
    S.text(d, (x0 + 12, y0 - 24), "battery voltage", 24, DIM, "Bold", "lm", k=k)
    S.text(d, (x0 + w, y0 + h + 30), "months", 24, DIM, "Bold", "rm", k=k)
    ly = y0 + h * 0.62
    d.line([x0, ly, x0 + w, ly], fill=F(AMBER, kin(T, 1.0)), width=4)
    S.text(d, (x0 + 20, ly + 30), "low-battery level", 24, AMBER, "Bold", "lm", k=kin(T, 1.0))
    u = kin(T, 1.0, 4.0)
    pts = [(x0 + w * s, y0 + h * (0.15 + 0.12 * s + 0.6 * max(0, s - 0.7) ** 1.5 * 6)) for s in [i / 120 * u for i in range(121)]]
    d.line(pts, fill=F(GREEN, k), width=6)
    if u > 0.85:
        for i in range(3):
            S.text(d, (x0 + w * 0.9 + i * 0, y0 + 40 + i * 0), "", 20, k=0)
        S.pill(d, (x0 + w * 0.86, y0 + 60), "chirp!", 30, AMBER, kin(T, 4.6) * (0.5 + 0.5 * (math.sin(T * 5) > 0)))
    kb = kin(T, 5.4)
    d.ellipse([1300, 380, 1540, 620], fill=F(PANEL, kb), outline=F(TXT, kb), width=5)
    d.ellipse([1360, 440, 1480, 560], fill=F(mix(BG, ALERT, 0.7), kb))
    S.text(d, (1420, 500), "TEST", 32, TXT, "Bold", "mm", k=kb)
    S.text(d, (1420, 690), "battery · circuit · horn", 30, TXT, "Bold", "mm", k=kin(T, 6.2))

def s_interconnect(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 5 · THE REST", "When one sounds, they all sound", "Interconnected alarms are linked by wire or radio. Smoke in the kitchen sets off the alarm next to your bed too.", t, dur)
    k = kin(T, 0.2)
    house(d, 300, 360, 1620, 860, k)
    d.line([740, 360, 740, 860], fill=F(DIM, k), width=4)
    d.line([1180, 360, 1180, 860], fill=F(DIM, k), width=4)
    xs = (520, 960, 1400)
    for i, x in enumerate(xs):
        S.text(d, (x, 820), ("bedroom", "hall", "kitchen")[i], 28, DIM, "Bold", "mm", k=k)
    bin_(d, 1400, 780, k * 0)
    flame(d, 1480, 780, 0.4, T, kin(T, 0.6))
    smoke_plume(d, 1480, 700, T, kin(T, 0.8), 14, 300, 60, (8, 16), 3)
    first = kin(T, 2.4, 0.3)
    others = kin(T, 4.0, 0.3)
    alarm(d, 1400, 360, 70, k, PHOTO, ringing=first, T=T)
    for x in (960, 520): alarm(d, x, 360, 70, k, PHOTO, ringing=others, T=T)
    kl = kin(T, 3.2)
    for (a, b) in ((1400, 960), (960, 520)):
        for i in range(8):
            ph = (T * 0.5 + i / 8) % 1.0
            dot(d, b + (a - b) * (1 - ph), 470, 6, AMBER, kl)
    S.text(d, (960, 520), "linked", 28, AMBER, "Bold", "mm", k=kl)

# ======================= chapter 6: which one? =======================
def s_both(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 6 · WHICH ONE?", "Why not both?", "Many fire services recommend photoelectric alarms, or a mix of both types, or dual-sensor alarms. Rules differ by country.", t, dur)
    k = kin(T, 0.2)
    for i, (x, title, col, st) in enumerate(((360, "photoelectric", PHOTO, 0.4), (960, "both types", PURPLE, 1.6), (1560, "dual-sensor", GREEN, 2.8))):
        kk = kin(T, st)
        S.box(d, (x - 260, 300, x + 260, 720), PANEL, col, 18, 3, kk)
        S.text(d, (x, 360), title, 40, col, "Bold", "mm", k=kk)
        if i == 0:
            photo_chamber(d, x, 540, 110, kk, baffles=True)
        elif i == 1:
            alarm(d, x - 120, 470, 80, kk, ION); alarm(d, x + 120, 470, 80, kk, PHOTO)
            S.text(d, (x - 120, 560), "ion", 26, ION, "Bold", "mm", k=kk); S.text(d, (x + 120, 560), "photo", 26, PHOTO, "Bold", "mm", k=kk)
            S.text(d, (x, 640), "in different spots", 26, DIM, "Medium", "mm", k=kk)
        else:
            alarm(d, x, 470, 110, kk, GREEN)
            S.text(d, (x, 580), "two sensors,", 26, DIM, "Medium", "mm", k=kk)
            S.text(d, (x, 615), "one case", 26, DIM, "Medium", "mm", k=kk)
    S.pill(d, (960, 790), "check your local fire service's advice", 28, AMBER, kin(T, 4.6))

def s_kitchen(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 6 · WHICH ONE?", "Kitchens get a heat alarm", "Next to a kitchen, a heat alarm is common. It ignores smoke and sounds when it gets hot. Smoke alarms go a little further away.", t, dur)
    k = kin(T, 0.2)
    toaster(d, 520, 820, k, T, burnt=0.6)
    smoke_plume(d, 520, 610, T, kin(T, 0.6), 22, 260, 80, (4, 9), 15, vy=1.4)
    d.line([200, 320, 1720, 320], fill=F(LINE, k), width=6)
    alarm(d, 520, 320, 90, k, AMBER)
    S.text(d, (520, 440), "heat alarm", 30, AMBER, "Bold", "mm", k=k)
    tick(d, 680, 380, 18, GREEN, kin(T, 2.0))
    S.text(d, (840, 560), "toast smoke:", 28, DIM, "Bold", "mm", k=kin(T, 2.0))
    S.text(d, (840, 600), "no alarm", 28, GREEN, "Bold", "mm", k=kin(T, 2.0))
    # thermometer
    kt = kin(T, 3.2)
    tx = 1350
    d.rounded_rectangle([tx - 24, 400, tx + 24, 760], 24, fill=F(PANEL, kt), outline=F(TXT, kt), width=4)
    lvl = 0.25 + 0.6 * kin(T, 4.0, 3.0)
    d.rounded_rectangle([tx - 12, 748 - 330 * lvl, tx + 12, 748], 12, fill=F(ALERT, kt))
    d.ellipse([tx - 46, 730, tx + 46, 822], fill=F(ALERT, kt))
    th = 748 - 330 * 0.72
    d.line([tx - 70, th, tx + 70, th], fill=F(AMBER, kt), width=4)
    S.text(d, (tx + 90, th), "trigger temperature", 28, AMBER, "Bold", "lm", k=kt)
    S.pill(d, (tx + 200, 660), "real fire", 26, ALERT, kin(T, 6.6))

def s_care(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 6 · WHICH ONE?", "Three habits", "Test it regularly. Replace the whole alarm when it reaches the age on its label, often ten years. Never pull the battery.", t, dur)
    cards = [("Press test", "often: many advise monthly", GREEN, 0.4), ("Replace the alarm", "sensors age: often after 10 years", AMBER, 1.6),
             ("Keep it powered", "use the hush button, not the battery", ALERT, 2.8)]
    for i, (a, b, col, st) in enumerate(cards):
        kk = kin(T, st)
        x = 160 + i * 560
        S.box(d, (x, 320, x + 500, 760), PANEL, col, 18, 3, kk)
        dot(d, x + 250, 440, 60, col, kk)
        S.text(d, (x + 250, 440), str(i + 1), 60, BG, "Bold", "mm", k=kk)
        S.text(d, (x + 250, 580), a, 38, TXT, "Bold", "mm", k=kk)
        S.text(d, (x + 250, 640), b, 26, DIM, "Bold", "mm", k=kk)

# ======================= recap and end =======================
def s_recap(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "RECAP", "Two ways to sense smoke", "Ionisation: smoke steals charges and the current drops. Photoelectric: smoke scatters light onto a sensor. Each wins a different race.", t, dur)
    k = kin(T, 0.2)
    for i, (x, title, a, b, col, st) in enumerate(((520, "Ionisation", "alpha source makes ions", "smoke → current drops", ION, 0.4),
                                                   (1400, "Photoelectric", "LED misses the sensor", "smoke → light scattered in", PHOTO, 2.0))):
        kk = kin(T, st)
        S.box(d, (x - 380, 300, x + 380, 640), PANEL, col, 18, 4, kk)
        S.text(d, (x, 370), title, 50, col, "Bold", "mm", k=kk)
        S.text(d, (x, 460), a, 32, TXT, "Bold", "mm", k=kin(T, st + 0.6))
        S.text(d, (x, 520), b, 32, TXT, "Bold", "mm", k=kin(T, st + 1.0))
        S.text(d, (x, 590), "quicker on flaming fires" if i == 0 else "quicker on smouldering fires", 28, DIM, "Bold", "mm", k=kin(T, st + 1.4))
    S.text(d, (960, 740), "test it · replace it · never disable it", 36, GREEN, "Bold", "mm", k=kin(T, 5.0))

def s_end(d, t, dur):
    T = tl(t, dur)
    k = kin(T, 0.3, 1.0)
    S.text(d, (W // 2, 400), "NEXT EPISODE", 34, CYAN, "Bold", "mm", k=k)
    S.text(d, (W // 2, 500), "How does a website store", 68, TXT, "Bold", "mm", k=k)
    S.text(d, (W // 2, 590), "your password without knowing it?", 68, TXT, "Bold", "mm", k=k)
    S.text(d, (W // 2, 740), "Subscribe so you don't miss it", 36, DIM, "Medium", "mm", k=kin(T, 2.0, 1.0))

SCENES = [("01_hook", s_hook, 8), ("02_cover", s_cover, 8),
          ("03_smoke", s_smoke, 8), ("04_asleep", s_asleep, 8),
          ("05_ionchamber", s_ionchamber, 8), ("06_alpha", s_alpha, 8), ("07_current", s_current, 8), ("08_smokeion", s_smokeion, 8),
          ("09_threshold", s_threshold, 8), ("10_amsafe", s_amsafe, 8),
          ("11_photochamber", s_photochamber, 8), ("12_dark", s_dark, 8), ("13_scatter", s_scatter, 8), ("14_pulse", s_pulse, 8),
          ("15_flaming", s_flaming, 8), ("16_smoulder", s_smoulder, 8), ("17_toast", s_toast, 8), ("18_table", s_table, 8),
          ("19_brain", s_brain, 8), ("20_horn", s_horn, 8), ("21_chirp", s_chirp, 8), ("22_interconnect", s_interconnect, 8),
          ("23_both", s_both, 8), ("24_kitchen", s_kitchen, 8), ("25_care", s_care, 8),
          ("26_recap", s_recap, 8), ("27_end", s_end, 6)]

NARRATION = {
 "01_hook": "Here are two smoke alarms on the same ceiling. Burn some toast, and one of them goes off. Leave a sofa smouldering, and the other one sounds first. They do the same job, but they sense smoke in two completely different ways.",
 "02_cover": "So let's put them head to head. First, what smoke actually is. Then we'll look inside each kind of alarm, race them on three different fires, see what else is in the box, and finish with what you should actually put on your ceiling.",
 "03_smoke": "Step one: smoke. To an alarm, smoke isn't a smell. It's a cloud of tiny solid and liquid particles floating in the air. And the kind of fire matters. A fast, flaming fire makes swarms of very small particles. A slow, smouldering fire makes fewer, but bigger ones. Keep that difference in mind.",
 "04_asleep": "Why do we need an alarm at all? Because smoke doesn't reliably wake a sleeping person. Hot smoke rises, hits the ceiling, and spreads out sideways, filling the room from the top down. So the alarm waits up there, on the ceiling, ready to wake you while there's still time to get out.",
 "05_ionchamber": "Step two: ionisation alarms. Inside is a small chamber, open to the air, with two metal plates and a voltage across the gap between them. Normally, air is an insulator. Its molecules are neutral, with no spare charge to carry a current. So on its own, nothing flows.",
 "06_alpha": "Here's the surprising part. On one side sits a tiny radioactive source: a speck of americium two forty one, a fraction of a millionth of a gram. It shoots out alpha particles, which travel only a few centimetres in air. As they go, they knock electrons off air molecules, leaving pairs of positive and negative charges.",
 "07_current": "The voltage pulls those charges apart. Positive ions drift to the negative plate, and negative charges drift to the positive plate. Charge moving between the plates is an electric current. It's tiny, far less than a billionth of an amp, but it's steady, and it flows all the time the alarm is on.",
 "08_smokeion": "Now smoke drifts in. The charges bump into smoke particles and stick to them. Those particles are huge and slow by comparison, so many of those charges never reach the plates. Fewer charges arriving means less current. Smoke doesn't add a signal. It takes one away.",
 "09_threshold": "The circuit watches that current. When it falls below a set level, that's smoke, and the alarm sounds. Many designs add a second, mostly sealed chamber as a reference. Changes in humidity, temperature and air pressure affect both chambers, so comparing them helps ignore those slow changes.",
 "10_amsafe": "Is a radioactive source on your ceiling safe? Alpha particles are stopped by a sheet of paper, or the outer layer of your skin, and the source is sealed inside a metal chamber. Americium two forty one has a half-life of about four hundred and thirty two years, so it far outlasts the alarm. The risk is from taking it apart, so don't. Follow your local disposal rules instead.",
 "11_photochamber": "Step three: photoelectric alarms. These use light instead. Inside is a small black chamber, ringed with angled walls, like a maze. It's called a labyrinth. Smoke can wander in through the gaps, but light from the room can't find its way through. Inside, it's dark.",
 "12_dark": "In the chamber, a small LED, often infrared, shines a beam straight across, into a light trap on the far side. The light sensor, a photodiode, sits off to one side, deliberately out of the beam. So in clean air, almost no light reaches the sensor. The alarm is built to miss.",
 "13_scatter": "Now smoke drifts in. When light hits a smoke particle, it bounces off in all directions. That's called scattering. Some of that scattered light lands on the sensor. More smoke means more light. When the reading passes a set level, the alarm sounds. And bigger particles scatter light more strongly.",
 "14_pulse": "Keeping an LED on all the time would drain the battery. So the alarm blinks instead. The LED flashes briefly every few seconds, the chip takes a reading during each flash, then it goes back to sleep. And to avoid false alarms, it usually wants several high readings in a row before it sounds.",
 "15_flaming": "Step four: head to head. Race one, a fast, flaming fire, like a waste paper bin. Flames pour out huge numbers of tiny particles, which are great at catching charges, but don't scatter much light. So ionisation alarms often respond a little sooner here. Both types do respond, though.",
 "16_smoulder": "Race two, a slow, smouldering fire, like a dropped cigarette in a sofa. It can smoulder for a long time, filling a room with bigger particles. These scatter light well. In tests, photoelectric alarms often sound much earlier in smouldering fires, sometimes by many minutes.",
 "17_toast": "Race three, burnt toast. Cooking makes lots of small particles, so ionisation alarms are more prone to false alarms in and near kitchens. And that matters, because the real danger is someone pulling the battery out to stop the noise, and forgetting to put it back. An alarm with no power protects no one.",
 "18_table": "So here's the scorecard. Ionisation senses charges stolen by smoke. It's often quicker on flaming fires, slower on smouldering ones, and more easily fooled by cooking. Photoelectric senses scattered light. It's quicker on smouldering fires, and steam or dust can sometimes fool it. Neither is best at everything.",
 "19_brain": "Step five: the rest of the alarm. Either sensor's signal is tiny, so it's amplified, then read by a small, low-power chip. The chip compares the reading with its alarm level, checks that it holds, and only then drives the horn. All of it can run for years on a battery, or from mains power with a backup battery.",
 "20_horn": "The horn is usually a piezoelectric disc. Apply a voltage, and the disc flexes slightly. Drive it back and forth thousands of times a second, and it pushes the air into a loud, piercing tone. Typical alarms are around eighty five decibels at three metres, loud enough to wake most people.",
 "21_chirp": "The chip also keeps an eye on its own battery. As the voltage sags below a set level, it gives a short chirp every so often, telling you to change it. And the test button? It checks the battery, the circuit and the horn, so you know the alarm can actually make a noise.",
 "22_interconnect": "Many homes now have interconnected alarms, linked by wires or by radio. When one detects smoke, they all sound. So a fire in the kitchen downstairs sets off the alarm right outside your bedroom too, instead of one muffled beep behind a closed door.",
 "23_both": "Step six: which one should you choose? Many fire services recommend photoelectric alarms, because smouldering fires often start at night. Others suggest having both types around the home, or dual-sensor alarms that combine both in one case. Rules differ from country to country, so check your local fire service's advice.",
 "24_kitchen": "What about the kitchen itself? Right next to the cooker, many homes use a heat alarm instead. It ignores smoke completely, and sounds only when it gets hot, at a set temperature, so burnt toast won't set it off. Smoke alarms then go a little further away, in the hall and bedrooms.",
 "25_care": "And three habits matter more than which type you buy. Test it regularly, many fire services suggest once a month. Replace the whole alarm when it reaches the age printed on it, often ten years, because sensors age. And never pull the battery to silence it. Use the hush button instead.",
 "26_recap": "Let's recap. An ionisation alarm uses a tiny alpha source to make a steady current, and smoke steals the charges, so the current drops. A photoelectric alarm shines light past a sensor, and smoke scatters it in. One is quicker on flaming fires, the other on smouldering ones. Test it, replace it, and never disable it.",
 "27_end": "Next episode: how does a website store your password without knowing it? Subscribe so you don't miss it.",
}
OUTPUT = "how_smoke_alarms_work_ep34_narrated.mp4"

def render(name, fn, dur): S.render_to("ep34", name, fn, dur)

if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(S.preview("ep34", SCENES))
