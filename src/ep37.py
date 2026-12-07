"""Tech 101, episode 37: How does a heat pump move heat from cold air into a warm house?
(refrigerant, compressor and the vapour-compression cycle)
Style: blueprint. Format: myth-buster (three common beliefs, tested one by one, with the real mechanism in between)."""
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
COLD = (80, 150, 255)       # cold refrigerant / cold outdoor air
COOL = (140, 220, 255)      # cool vapour after the evaporator
HOT = (255, 104, 72)        # hot vapour after the compressor
WARM = AMBER                # warm liquid after the condenser / heat delivered
ELEC = PURPLE               # electricity
HEAT = (255, 150, 70)       # heat flow arrows
METAL = (120, 136, 176)
HOUSE = (30, 40, 70)
SNOW = (225, 235, 250)
TRUE_C, FALSE_C = GREEN, RED

# ---------------- timing ----------------
BASE = 10.0
def tl(t, dur): return t * BASE / max(dur, 1e-6)
def kin(T, a, d=0.5): return prog(T, a, a + d)

# ---------------- drawing helpers ----------------
def dot(d, x, y, r, col, k=1.0):
    if k > 0.01: d.ellipse([x - r, y - r, x + r, y + r], fill=F(col, k))

def ring(d, x, y, r, col, k=1.0, width=4):
    if k > 0.01 and r > 1: d.ellipse([x - r, y - r, x + r, y + r], outline=F(col, k), width=width)

def block(d, x0, y0, x1, y1, title, sub=None, col=CYAN, k=1.0, size=34):
    if k <= 0.01: return
    S.box(d, (x0, y0, x1, y1), PANEL, col, 14, 4, k)
    cy = (y0 + y1) / 2
    S.text(d, ((x0 + x1) / 2, cy - (18 if sub else 0)), title, size, TXT, "Bold", "mm", k=k)
    if sub: S.text(d, ((x0 + x1) / 2, cy + 24), sub, 24, DIM, "Medium", "mm", k=k)

def tick(d, x, y, r, col=GREEN, k=1.0, width=7):
    if k <= 0.01: return
    d.line([x - r, y, x - r * 0.3, y + r * 0.7, x + r, y - r * 0.7], fill=F(col, k), width=width, joint="curve")

def cross(d, x, y, r, col=RED, k=1.0, width=7):
    if k <= 0.01: return
    d.line([x - r, y - r, x + r, y + r], fill=F(col, k), width=width)
    d.line([x - r, y + r, x + r, y - r], fill=F(col, k), width=width)

def stamp(d, x, y, word, col, k=1.0, size=60):
    """A verdict stamp: TRUE / FALSE / MOSTLY FALSE in a thick double border."""
    if k <= 0.01: return
    f = S.font(size, "Black")
    tw = d.textlength(word, font=f)
    s = 0.85 + 0.15 * k
    w2, h2 = (tw / 2 + 40) * s, (size * 0.9) * s
    d.rounded_rectangle([x - w2, y - h2, x + w2, y + h2], 14, fill=F(mix(BG, col, 0.12), k), outline=F(col, k), width=7)
    d.rounded_rectangle([x - w2 + 12, y - h2 + 12, x + w2 - 12, y + h2 - 12], 8, outline=F(col, k * 0.6), width=3)
    S.text(d, (x, y), word, size, col, "Black", "mm", k=k)

def bolt(d, x, y, s, col=ELEC, k=1.0):
    """A lightning bolt centred on (x, y), height about 2*s."""
    if k <= 0.01: return
    p = [(0.15, -1), (-0.55, 0.12), (-0.02, 0.12), (-0.2, 1), (0.55, -0.15), (0.02, -0.15)]
    d.polygon([(x + u * s, y + v * s) for u, v in p], fill=F(col, k))

def squiggle(d, a, b, T, k=1.0, col=HEAT, n=3, amp=12, L=110, width=6, speed=0.35):
    """Wavy heat arrows travelling from a to b."""
    if k <= 0.01: return
    dx, dy = b[0] - a[0], b[1] - a[1]
    D = math.hypot(dx, dy) or 1
    ux, uy = dx / D, dy / D
    nx, ny = -uy, ux
    for i in range(n):
        ph = (T * speed + i / n) % 1.0
        c = ph * max(1, D - L)
        pts = []
        for j in range(25):
            u = j / 24
            s_ = c + u * L
            w = amp * math.sin(u * 4 * math.pi + T * 3) * (1 - u * 0.6)
            pts.append((a[0] + ux * s_ + nx * w, a[1] + uy * s_ + ny * w))
        kk = k * math.sin(math.pi * ph) ** 0.6
        d.line(pts, fill=F(col, kk), width=width, joint="curve")
        tip = (a[0] + ux * (c + L + 16), a[1] + uy * (c + L + 16))
        d.polygon([tip, (tip[0] - ux * 22 + nx * 13, tip[1] - uy * 22 + ny * 13),
                   (tip[0] - ux * 22 - nx * 13, tip[1] - uy * 22 - ny * 13)], fill=F(col, kk))

def thermo(d, x, y0, y1, level, col, k=1.0, label=None, width=24):
    """Vertical thermometer from y0 (top) to y1 (bulb centre); level 0..1."""
    if k <= 0.01: return
    d.rounded_rectangle([x - width, y0, x + width, y1], width, fill=F(PANEL, k), outline=F(TXT, k), width=4)
    top = y1 - (y1 - y0 - 20) * clamp(level)
    d.rounded_rectangle([x - width / 2, top, x + width / 2, y1], int(width / 2), fill=F(col, k))
    d.ellipse([x - width * 1.9, y1 - width * 1.6, x + width * 1.9, y1 + width * 2.2], fill=F(col, k), outline=F(TXT, k), width=4)
    if label: S.text(d, (x, y1 + width * 2.2 + 34), label, 30, col, "Bold", "mm", k=k)

def fan(d, cx, cy, r, T, k=1.0, col=METAL, spin=1.0):
    if k <= 0.01: return
    ring(d, cx, cy, r, col, k, 5)
    for i in range(4):
        a = T * 5 * spin + i * math.pi / 2
        p0 = (cx + r * 0.15 * math.cos(a), cy + r * 0.15 * math.sin(a))
        p1 = (cx + r * 0.88 * math.cos(a - 0.25), cy + r * 0.88 * math.sin(a - 0.25))
        p2 = (cx + r * 0.88 * math.cos(a + 0.35), cy + r * 0.88 * math.sin(a + 0.35))
        d.polygon([p0, p1, p2], fill=F(mix(BG, col, 0.7), k))
    dot(d, cx, cy, r * 0.14, col, k)
    for j in range(1, 4):
        d.line([cx - r * 0.95, cy - r + j * r / 2, cx + r * 0.95, cy - r + j * r / 2], fill=F(mix(BG, col, 0.45), k), width=2)

def outdoor_unit(d, x, y, w=420, h=300, k=1.0, T=0.0, frost=0.0, spin=1.0):
    """Outdoor unit of an air-source heat pump, top-left corner (x, y)."""
    if k <= 0.01: return
    S.box(d, (x, y, x + w, y + h), PANEL, METAL, 16, 4, k)
    fan(d, x + w * 0.4, y + h / 2, h * 0.38, T, k, METAL, spin)
    for i in range(7):
        xx = x + w * 0.76 + i * w * 0.028
        d.line([xx, y + 30, xx, y + h - 30], fill=F(mix(BG, METAL, 0.7), k), width=3)
    d.rectangle([x + 30, y + h, x + 60, y + h + 26], fill=F(DIM, k))
    d.rectangle([x + w - 60, y + h, x + w - 30, y + h + 26], fill=F(DIM, k))
    if frost > 0.01:
        d.rounded_rectangle([x - 6, y - 22, x + w + 6, y + 10], 14, fill=F(SNOW, k * frost))
        rnd = random.Random(4)
        for i in range(70):
            px, py = x + 14 + rnd.random() * (w - 28), y + 14 + rnd.random() * (h - 28)
            dot(d, px, py, rnd.uniform(2, 5), SNOW, k * frost * 0.8)

def snow(d, T, k, x0, y0, x1, y1, n=40, seed=2):
    if k <= 0.01: return
    rnd = random.Random(seed)
    for i in range(n):
        x = rnd.uniform(x0, x1) + 14 * math.sin(T * 0.8 + i)
        y = y0 + ((rnd.random() * (y1 - y0) + T * 30 * (0.6 + rnd.random())) % (y1 - y0))
        dot(d, x, y, rnd.uniform(3, 6), SNOW, k * 0.85)

def house(d, x0, y0, x1, y1, k=1.0, glow=0.0):
    """Cross-section of a house: walls, floor and roof; optional warm interior glow."""
    if k <= 0.01: return
    if glow > 0.01: d.rectangle([x0, y0, x1, y1], fill=F(mix(BG, (90, 50, 30), glow), k))
    d.polygon([(x0 - 40, y0), ((x0 + x1) / 2, y0 - 150), (x1 + 40, y0)], fill=F(HOUSE, k), outline=F(DIM, k))
    d.rectangle([x0, y0, x1, y1], outline=F(DIM, k), width=6)
    d.line([x0 - 60, y1, x1 + 60, y1], fill=F(LINE, k), width=6)

def radiator(d, x, y, w, h, k=1.0, warm=1.0, fins=None):
    """A panel radiator, top-left (x, y)."""
    if k <= 0.01: return
    col = mix(METAL, HOT, clamp(warm) * 0.85)
    d.rounded_rectangle([x, y, x + w, y + h], 10, fill=F(mix(BG, col, 0.35), k), outline=F(col, k), width=4)
    n = fins or max(3, int(w / 34))
    for i in range(1, n):
        xx = x + i * w / n
        d.line([xx, y + 10, xx, y + h - 10], fill=F(col, k), width=4)
    d.rectangle([x + 12, y + h, x + 24, y + h + 20], fill=F(DIM, k))
    d.rectangle([x + w - 24, y + h, x + w - 12, y + h + 20], fill=F(DIM, k))

def coil(d, x0, y0, x1, y1, col, k=1.0, n=8, width=10):
    """Finned coil: a serpentine tube with thin fins."""
    if k <= 0.01: return
    S.box(d, (x0 - 18, y0 - 18, x1 + 18, y1 + 18), mix(BG, PANEL, 0.7), mix(BG, col, 0.6), 12, 3, k)
    for i in range(12):
        xx = x0 + i * (x1 - x0) / 11
        d.line([xx, y0 - 6, xx, y1 + 6], fill=F(mix(BG, METAL, 0.45), k), width=2)
    pts = []
    for i in range(n):
        y = y0 + i * (y1 - y0) / (n - 1)
        pts += [(x0, y), (x1, y)] if i % 2 == 0 else [(x1, y), (x0, y)]
    d.line(pts, fill=F(col, k), width=width, joint="curve")

def compressor(d, cx, cy, r, k=1.0, T=0.0, col=HOT, run=1.0):
    """A compressor: a domed cylinder with a piston pumping inside, electricity in at the top."""
    if k <= 0.01: return
    d.rounded_rectangle([cx - r * 0.75, cy - r, cx + r * 0.75, cy + r], int(r * 0.5), fill=F(PANEL, k), outline=F(col, k), width=5)
    py = cy + r * 0.2 + r * 0.32 * math.sin(T * 7 * run)
    d.rectangle([cx - r * 0.45, cy - r * 0.62, cx + r * 0.45, cy + r * 0.72], outline=F(mix(BG, METAL, 0.8), k), width=3)
    d.rectangle([cx - r * 0.42, py - r * 0.12, cx + r * 0.42, py + r * 0.12], fill=F(METAL, k))
    d.line([cx, py, cx, cy + r * 0.9], fill=F(METAL, k), width=5)

def valve(d, cx, cy, s, col=COLD, k=1.0):
    """Expansion valve: a bow-tie with a small stem."""
    if k <= 0.01: return
    d.polygon([(cx - s, cy - s * 0.7), (cx, cy), (cx - s, cy + s * 0.7)], fill=F(PANEL, k), outline=F(col, k))
    d.polygon([(cx + s, cy - s * 0.7), (cx, cy), (cx + s, cy + s * 0.7)], fill=F(PANEL, k), outline=F(col, k))
    d.line([(cx - s, cy - s * 0.7), (cx, cy), (cx - s, cy + s * 0.7), (cx - s, cy - s * 0.7)], fill=F(col, k), width=5)
    d.line([(cx + s, cy - s * 0.7), (cx, cy), (cx + s, cy + s * 0.7), (cx + s, cy - s * 0.7)], fill=F(col, k), width=5)
    d.line([cx, cy, cx, cy - s * 1.1], fill=F(col, k), width=5)
    d.rectangle([cx - s * 0.35, cy - s * 1.3, cx + s * 0.35, cy - s * 1.05], fill=F(col, k))

def bar(d, x0, y, w, frac, col, k=1.0, label=None, h=50, value=None):
    if k <= 0.01: return
    d.rounded_rectangle([x0, y - h / 2, x0 + w, y + h / 2], 10, fill=F(mix(BG, LINE, 0.4), k))
    if frac > 0.005: d.rounded_rectangle([x0, y - h / 2, x0 + w * clamp(frac), y + h / 2], 10, fill=F(col, k))
    if label: S.text(d, (x0 - 24, y), label, 30, col, "Bold", "rm", k=k)
    if value: S.text(d, (x0 + w * clamp(frac) + 20, y), value, 30, TXT, "Bold", "lm", k=k)

def flask(d, cx, cy, k=1.0, T=0.0, boil=1.0, col=COLD, r=120, neck=150, plume=90):
    """A round-bottomed flask of liquid refrigerant, boiling."""
    if k <= 0.01: return
    d.rectangle([cx - 34, cy - r - neck, cx + 34, cy - r + 20], outline=F(TXT, k), width=5)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=F(PANEL, k), outline=F(TXT, k), width=5)
    d.chord([cx - r + 8, cy - r + 8, cx + r - 8, cy + r - 8], 10, 170, fill=F(mix(BG, col, 0.75), k))
    rnd = random.Random(3)
    for i in range(16):
        ph = (T * 0.6 * (0.6 + rnd.random()) + rnd.random()) % 1.0
        x = cx + rnd.uniform(-0.66, 0.66) * r
        y = cy + 0.75 * r - ph * 0.9 * r
        dot(d, x, y, 5 + 7 * ph, mix(col, TXT, 0.5), k * boil * (1 - ph * 0.4))
    for i in range(6):
        ph = (T * 0.4 + i / 6) % 1.0
        x = cx + 10 * math.sin(T * 2 + i * 1.7)
        y = cy - r - neck - ph * plume
        dot(d, x, y, 10 + 10 * ph, mix(BG, COOL, 0.6 * (1 - ph)), k * boil)

# ---------------- the cycle (chapter 3 and later) ----------------
LX, RX, TY, BY = 470, 1450, 310, 740          # loop rectangle
CMP = (960, TY)                                 # compressor on the top run
VLV = (960, BY)                                 # expansion valve on the bottom run
EVAP = (LX - 80, 400, LX + 80, 650)             # evaporator coil (outside)
COND = (RX - 80, 400, RX + 80, 650)             # condenser coil (inside)

def _seglen():
    h, w = BY - TY, RX - LX
    return [h, w, h, w]

def path_pos(s):
    s = s % 1.0
    L = _seglen(); tot = sum(L); dist = s * tot
    pts = [(LX, BY), (LX, TY), (RX, TY), (RX, BY), (LX, BY)]
    for i, l in enumerate(L):
        if dist <= l:
            u = dist / l
            a, b = pts[i], pts[i + 1]
            return (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u)
        dist -= l
    return pts[0]

def _frac(x, y):
    """s value of a point on the loop."""
    L = _seglen(); tot = sum(L)
    if x == LX and y != BY: return (BY - y) / tot
    if y == TY: return (L[0] + (x - LX)) / tot
    if x == RX: return (L[0] + L[1] + (y - TY)) / tot
    return (L[0] + L[1] + L[2] + (RX - x)) / tot

S_CMP = _frac(*CMP)       # 1/3
S_VLV = _frac(*VLV)       # 5/6
S_EV0, S_EV1 = _frac(LX, EVAP[3]), _frac(LX, EVAP[1])
S_CD0, S_CD1 = _frac(RX, COND[1]), _frac(RX, COND[3])

def temp_col(s):
    s = s % 1.0
    if s < S_EV0: return COLD
    if s < S_EV1: return mix(COLD, COOL, (s - S_EV0) / (S_EV1 - S_EV0))
    if s < S_CMP: return COOL
    if s < S_CD0: return HOT
    if s < S_CD1: return mix(HOT, WARM, (s - S_CD0) / (S_CD1 - S_CD0))
    if s < S_VLV: return WARM
    return COLD

def mirror_s(s):
    h, w = BY - TY, RX - LX
    return ((2 * h + w) / (2 * h + 2 * w) - s) % 1.0

def cycle(d, T, k=1.0, focus=None, flow=1.0, halves=True, labels=True, n_dots=34, reverse=False):
    """The whole vapour-compression loop. focus: None or one of 'evap', 'comp', 'cond', 'valve'."""
    if k <= 0.01: return
    if halves:
        d.rectangle([150, 250, 955, 830], fill=F(mix(BG, (20, 40, 80), 0.6), k))
        d.rectangle([965, 250, 1770, 830], fill=F(mix(BG, (70, 40, 25), 0.5), k))
        S.text(d, (190, 280), "OUTSIDE", 28, COLD, "Bold", "lm", k=k)
        S.text(d, (1730, 280), "INSIDE", 28, WARM, "Bold", "rm", k=k)
    # pipe, coloured by refrigerant temperature
    N = 160
    for i in range(N):
        s0, s1 = i / N, (i + 1) / N
        c = temp_col(s0 if not reverse else mirror_s(s0))
        d.line([path_pos(s0), path_pos(s1)], fill=F(mix(BG, c, 0.75), k), width=14)
    # moving refrigerant
    for i in range(n_dots):
        s = (i / n_dots + T * 0.05 * flow) % 1.0
        if reverse: s = 1 - s
        x, y = path_pos(s)
        dot(d, x, y, 8, temp_col(mirror_s(s) if reverse else s), k)
    def kf(name): return k if focus in (None, name) else k * 0.3
    coil(d, *EVAP, HOT if reverse else COLD, kf("evap"))
    coil(d, *COND, COLD if reverse else HOT, kf("cond"))
    compressor(d, CMP[0], CMP[1], 64, kf("comp"), T, HOT)
    bolt(d, CMP[0] - 100, CMP[1] - 6, 30, ELEC, kf("comp"))
    valve(d, VLV[0], VLV[1], 40, COLD, kf("valve"))
    if labels:
        S.text(d, (LX - 110, EVAP[3] + 56), "evaporator", 28, COLD, "Bold", "mm", k=kf("evap"))
        S.text(d, (RX + 110, COND[3] + 56), "condenser", 28, HOT, "Bold", "mm", k=kf("cond"))
        S.text(d, (CMP[0] + 100, CMP[1] - 40), "compressor", 28, HOT, "Bold", "lm", k=kf("comp"))
        S.text(d, (VLV[0], VLV[1] + 60), "expansion valve", 28, COLD, "Bold", "mm", k=kf("valve"))

# ======================= chapter 0 =======================
def s_hook(d, t, dur):
    T = tl(t, dur)
    k = kin(T, 0.2)
    snow(d, T, k, 120, 240, 820, 900, 46)
    outdoor_unit(d, 230, 520, 420, 300, k, T, frost=0.8)
    S.text(d, (440, 300), "−5 °C outside", 46, COLD, "Bold", "mm", k=kin(T, 0.6))
    house(d, 1080, 420, 1720, 860, k, glow=kin(T, 2.0, 2.0) * 0.7)
    radiator(d, 1250, 700, 300, 120, k, warm=kin(T, 2.0, 2.0))
    S.text(d, (1400, 520), "21 °C inside", 46, WARM, "Bold", "mm", k=kin(T, 2.4))
    squiggle(d, (680, 640), (1220, 700), T, kin(T, 1.2), HEAT, 3, 14, 130)
    S.pill(d, (930, 470), "heat taken from freezing air", 26, HEAT, kin(T, 3.2))
    S.chrome(d, "", "", "It's minus five outside, and this box is pulling heat out of the freezing air to warm the house.", t, dur)

def s_cover(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "", "Three myths about heat pumps", "We'll test three things people believe about heat pumps, and see how the machine really works along the way.", t, dur)
    items = [("1", "“It's just a fancy electric heater”", "and how it moves heat instead", HEAT),
             ("2", "“It can't work when it's freezing”", "heat hiding in cold air", COLD),
             ("3", "“It's really an air conditioner”", "the same loop, run backwards", GREEN)]
    for i, (num, a, b, c) in enumerate(items):
        kk = kin(T, 0.6 + i * 1.0)
        x, y = 260, 280 + i * 175
        S.box(d, (x, y, x + 1400, y + 140), PANEL, c, 16, 3, kk)
        dot(d, x + 72, y + 70, 40, c, kk)
        S.text(d, (x + 72, y + 70), num, 42, BG, "Bold", "mm", k=kk)
        S.text(d, (x + 145, y + 50), a, 42, TXT, "Bold", "lm", k=kk)
        S.text(d, (x + 145, y + 102), b, 28, DIM, "Medium", "lm", k=kk)
        S.text(d, (x + 1330, y + 70), "?", 70, c, "Black", "mm", k=kin(T, 4.0))

# ======================= chapter 1: myth 1 =======================
def s_heater(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 1 · MYTH 1", "“Just a fancy electric heater?”", "An electric heater turns each unit of electricity into one unit of heat. A heat pump can deliver three or more.", t, dur)
    k = kin(T, 0.2)
    # electric heater row
    block(d, 160, 330, 560, 490, "Electric heater", "a hot wire", AMBER, kin(T, 0.4))
    bar(d, 900, 380, 640, 1 / 4, ELEC, kin(T, 0.8), "electricity in", 44, "1 kWh")
    bar(d, 900, 450, 640, 1 / 4, HEAT, kin(T, 1.4), "heat out", 44, "1 kWh")
    # heat pump row
    block(d, 160, 580, 560, 740, "Heat pump", "a refrigerant loop", CYAN, kin(T, 2.6))
    bar(d, 900, 630, 640, 1 / 4, ELEC, kin(T, 3.0), "electricity in", 44, "1 kWh")
    bar(d, 900, 700, 640, 3 / 4 * kin(T, 3.6, 2.0), HEAT, kin(T, 3.6), "heat out", 44, "about 3 kWh" if T > 5.4 else None)
    S.pill(d, (1600, 300), "typical example", 24, DIM, kin(T, 4.0))

def s_downhill(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 1 · MYTH 1", "Heat flows downhill", "On its own, heat only flows from hot to cold, like water running downhill. To move it uphill, you need a pump.", t, dur)
    k = kin(T, 0.2)
    # left: water analogy
    d.polygon([(160, 820), (160, 760), (820, 520), (820, 820)], fill=F(mix(BG, LINE, 0.4), k * 0))
    d.rectangle([180, 680, 380, 820], outline=F(DIM, k), width=4)
    d.rectangle([620, 380, 820, 820], outline=F(DIM, k), width=4)
    lvl_lo = 0.5 + 0.2 * kin(T, 4.0, 4.0)
    d.rectangle([184, 820 - 136 * lvl_lo, 376, 816], fill=F(mix(BG, BLUE, 0.7), k))
    d.rectangle([624, 816 - 436 * (0.55 - 0.15 * kin(T, 4.0, 4.0)), 816, 816], fill=F(mix(BG, BLUE, 0.7), k))
    S.text(d, (280, 640), "low", 28, DIM, "Bold", "mm", k=k)
    S.text(d, (720, 340), "high", 28, DIM, "Bold", "mm", k=k)
    kp = kin(T, 3.0)
    d.line([380, 790, 500, 790, 500, 360, 640, 360], fill=F(mix(BG, BLUE, 0.8), kp), width=10, joint="curve")
    block(d, 440, 520, 560, 620, "pump", None, ELEC, kp, 28)
    for i in range(5):
        ph = (T * 0.4 + i / 5) % 1.0
        y = 790 - 430 * ph
        dot(d, 500, y, 8, BLUE, kp * (1 - kin(T, 9.5)))
    # right: heat analogy
    kh = kin(T, 1.2)
    S.box(d, (1060, 340, 1320, 520), mix(BG, HOT, 0.35), HOT, 14, 4, kh)
    S.text(d, (1190, 430), "hot", 40, TXT, "Bold", "mm", k=kh)
    S.box(d, (1500, 640, 1760, 820), mix(BG, COLD, 0.35), COLD, 14, 4, kh)
    S.text(d, (1630, 730), "cold", 40, TXT, "Bold", "mm", k=kh)
    squiggle(d, (1290, 520), (1530, 650), T, kh, HEAT, 2, 10, 90)
    S.text(d, (1500, 470), "by itself", 28, DIM, "Bold", "mm", k=kh)
    S.arrow(d, (1560, 610), (1360, 520), ELEC, 6, kin(T, 4.6))
    S.text(d, (1240, 640), "needs a pump", 28, ELEC, "Bold", "mm", k=kin(T, 4.6))

def s_cop(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 1 · MYTH 1", "Moved, not made", "Heat out = heat taken from outside + the electricity used. That ratio is the coefficient of performance, or C O P.", t, dur)
    k = kin(T, 0.2)
    x0, w = 300, 1320
    y = 420
    k1 = kin(T, 0.6); k2 = kin(T, 1.8)
    d.rounded_rectangle([x0, y - 50, x0 + w * 2 / 3 * k1, y + 50], 12, fill=F(COLD, k1))
    S.text(d, (x0 + w / 3, y), "2 units: heat taken from outside air", 32, BG, "Bold", "mm", k=kin(T, 1.0))
    d.rounded_rectangle([x0 + w * 2 / 3 + 8, y - 50, x0 + w * 2 / 3 + 8 + (w / 3 - 8) * k2, y + 50], 12, fill=F(ELEC, k2))
    S.text(d, (x0 + w * 5 / 6 + 4, y), "1 unit: electricity", 32, BG, "Bold", "mm", k=kin(T, 2.2))
    k3 = kin(T, 3.2)
    d.rounded_rectangle([x0, y + 120, x0 + w * k3, y + 220], 12, fill=F(HEAT, k3))
    S.text(d, (x0 + w / 2, y + 170), "3 units of heat into the house", 34, BG, "Bold", "mm", k=kin(T, 3.6))
    S.text(d, (960, 760), "C O P  =  heat delivered ÷ electricity used  =  3", 44, TXT, "Bold", "mm", k=kin(T, 4.6))
    stamp(d, 1600, 300, "FALSE", FALSE_C, kin(T, 6.4, 0.3), 54)
    S.pill(d, (380, 300), "example numbers", 24, DIM, kin(T, 0.8))

# ======================= chapter 2: the trick =======================
def s_boil(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 2 · THE TRICK", "A liquid that boils below freezing", "The working fluid is a refrigerant. Propane, used as R-290, boils at about −42 °C at normal pressure.", t, dur)
    k = kin(T, 0.2)
    flask(d, 700, 660, k, T, boil=kin(T, 1.2), col=COLD)
    thermo(d, 320, 380, 720, 0.25, COLD, kin(T, 0.8), "−42 °C")
    S.text(d, (1400, 380), "boiling soaks up heat", 40, TXT, "Bold", "mm", k=kin(T, 2.6))
    squiggle(d, (1400, 470), (860, 640), T, kin(T, 3.0), HEAT, 3, 10, 100)
    S.text(d, (1400, 700), "from anything warmer,", 30, DIM, "Bold", "mm", k=kin(T, 4.4))
    S.text(d, (1400, 745), "even freezing air", 30, DIM, "Bold", "mm", k=kin(T, 4.4))
    S.pill(d, (1400, 560), "like sweat cooling your skin", 26, COOL, kin(T, 5.6))

def s_pressure(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 2 · THE TRICK", "Pressure moves the boiling point", "Squeeze a liquid and it boils at a higher temperature. That's how a pressure cooker gets hotter than 100 °C.", t, dur)
    x0, y0, w, h = 300, 290, 1000, 470
    k = kin(T, 0.2)
    d.line([x0, y0, x0, y0 + h, x0 + w, y0 + h], fill=F(LINE, k), width=3)
    S.text(d, (x0 + 14, y0 - 24), "boiling point of water", 26, DIM, "Bold", "lm", k=k)
    S.text(d, (x0 + w, y0 + h + 34), "pressure", 26, DIM, "Bold", "rm", k=k)
    # boiling point of water vs absolute pressure (bar): 0.3 -> 69, 0.5 -> 81, 1 -> 100, 2 -> 120, 3 -> 134
    data = [(0.3, 69), (0.5, 81), (0.7, 90), (1.0, 100), (1.5, 111), (2.0, 120), (2.5, 127), (3.0, 134)]
    def px(p): return x0 + w * (p - 0.2) / 2.9
    def py(c): return y0 + h - h * (c - 60) / 85
    u = kin(T, 0.8, 3.0)
    pts = [(px(p), py(c)) for p, c in data]
    n = max(2, int(len(pts) * u + 0.999))
    d.line(pts[:n], fill=F(CYAN, k), width=6, joint="curve")
    for (p, c, lab, st) in ((0.33, 71, "high mountain: ~70 °C", 3.4), (1.0, 100, "sea level: 100 °C", 4.4), (2.0, 120, "pressure cooker: ~120 °C", 5.4)):
        kk = kin(T, st)
        dot(d, px(p), py(c), 12, AMBER, kk)
        S.text(d, (px(p) + 26, py(c) + 34), lab, 28, TXT, "Bold", "lm", k=kk)
    S.text(d, (px(1.0), y0 + h + 34), "1 bar", 24, DIM, "Bold", "mm", k=k)
    S.text(d, (px(2.0), y0 + h + 34), "2 bar", 24, DIM, "Bold", "mm", k=k)
    kr = kin(T, 6.6)
    S.box(d, (1400, 380, 1780, 660), PANEL, CYAN, 16, 3, kr)
    S.text(d, (1590, 450), "more pressure", 34, TXT, "Bold", "mm", k=kr)
    S.text(d, (1590, 510), "→ higher", 34, TXT, "Bold", "mm", k=kr)
    S.text(d, (1590, 570), "boiling point", 34, TXT, "Bold", "mm", k=kr)

def s_twoends(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 2 · THE TRICK", "One fluid, two pressures", "Keep the refrigerant at low pressure outside, so it boils cold. Squeeze it inside, so it condenses hot.", t, dur)
    k = kin(T, 0.2)
    kl = kin(T, 0.6); kr = kin(T, 2.6)
    S.box(d, (180, 320, 860, 760), mix(BG, COLD, 0.15), COLD, 18, 4, kl)
    S.text(d, (520, 380), "LOW pressure · outside", 36, COLD, "Bold", "mm", k=kl)
    flask(d, 520, 650, kl, T, boil=kl, col=COLD, r=90, neck=90, plume=40)
    S.text(d, (520, 800), "boils at, say, −10 °C: takes in heat", 30, TXT, "Bold", "mm", k=kl)
    S.box(d, (1060, 320, 1740, 760), mix(BG, HOT, 0.12), HOT, 18, 4, kr)
    S.text(d, (1400, 380), "HIGH pressure · inside", 36, HOT, "Bold", "mm", k=kr)
    # condensing: droplets forming on a cool plate
    d.rounded_rectangle([1200, 480, 1600, 520], 10, fill=F(METAL, kr))
    rnd = random.Random(8)
    for i in range(14):
        x = 1215 + i * 27
        ph = (T * 0.35 + rnd.random()) % 1.0
        dot(d, x, 530 + ph * 140, 7 + 6 * (1 - ph), mix(HOT, WARM, 0.5), kr * (1 - ph * 0.6))
    squiggle(d, (1400, 560), (1400, 720), T, kr, HEAT, 2, 10, 70)
    S.text(d, (1400, 800), "condenses at, say, 50 °C: gives out heat", 30, TXT, "Bold", "mm", k=kr)
    S.pill(d, (960, 540), "same fluid", 26, AMBER, kin(T, 4.6))

# ======================= chapter 3: the cycle =======================
def s_loop(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 3 · THE CYCLE", "Four parts in a loop", "A sealed loop with four parts: evaporator, compressor, condenser and expansion valve. The refrigerant goes round and round.", t, dur)
    cycle(d, T, kin(T, 0.3, 1.0), None, flow=kin(T, 1.2, 1.0))

def s_evap(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 3 · THE CYCLE", "1. Evaporator: soak up heat", "Outside, a fan blows air over the cold coil. The air is warmer than the refrigerant, so heat flows in and the refrigerant boils.", t, dur)
    k = kin(T, 0.2)
    cycle(d, T, k, "evap")
    fan(d, 230, 530, 70, T, kin(T, 0.6), METAL)
    squiggle(d, (130, 450), (380, 490), T, kin(T, 1.0), HEAT, 2, 8, 80, 5)
    squiggle(d, (130, 620), (380, 570), T, kin(T, 1.0), HEAT, 2, 8, 80, 5)
    S.pill(d, (250, 380), "air 0 °C", 26, COOL, kin(T, 1.6))
    S.pill(d, (650, 610), "refrigerant −10 °C", 26, COLD, kin(T, 2.4), anchor="lm")
    S.pill(d, (650, 680), "liquid → vapour", 26, COOL, kin(T, 3.4), anchor="lm")
    S.pill(d, (1180, 560), "example temperatures", 24, DIM, kin(T, 4.2))

def s_comp(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 3 · THE CYCLE", "2. Compressor: squeeze", "The compressor squeezes the cool vapour into a smaller space. Pressure and temperature shoot up. This is where the electricity goes.", t, dur)
    k = kin(T, 0.2)
    cycle(d, T, k, "comp")
    S.pill(d, (660, 420), "cool vapour, about 0 °C", 26, COOL, kin(T, 1.2))
    S.pill(d, (1260, 420), "hot vapour, e.g. 70 °C", 26, HOT, kin(T, 2.4))
    S.pill(d, (960, 560), "low → high pressure", 28, AMBER, kin(T, 3.4))
    S.text(d, (1080, 200), "", 20, k=0)

def s_cond(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 3 · THE CYCLE", "3. Condenser: give heat away", "Inside, the hot vapour flows through a coil that heats water for the radiators, or room air. It cools and turns back into liquid.", t, dur)
    k = kin(T, 0.2)
    cycle(d, T, k, "cond")
    radiator(d, 1580, 420, 160, 190, kin(T, 0.6), warm=kin(T, 1.0, 3.0), fins=5)
    squiggle(d, (1540, 560), (1590, 560), T, 0, HEAT)
    for i, y in enumerate((460, 590)):
        squiggle(d, (1470, y), (1600, y), T, kin(T, 1.0), HEAT, 2, 8, 50, 5)
    S.pill(d, (1660, 370), "water 35–45 °C", 24, WARM, kin(T, 2.0))
    S.pill(d, (1200, 610), "vapour → liquid", 26, WARM, kin(T, 3.2))
    S.pill(d, (1200, 680), "releases its heat", 26, HEAT, kin(T, 3.8))

def s_valve(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 3 · THE CYCLE", "4. Expansion valve: let go", "The warm liquid squeezes through a narrow valve. Its pressure drops suddenly, part of it flashes to vapour, and it turns icy cold again.", t, dur)
    k = kin(T, 0.2)
    cycle(d, T, k, "valve")
    S.pill(d, (1220, 670), "warm liquid, high pressure", 26, WARM, kin(T, 1.0))
    S.pill(d, (700, 670), "cold, e.g. −10 °C", 26, COLD, kin(T, 2.4))
    S.pill(d, (960, 580), "like a spray can going cold", 26, COOL, kin(T, 4.2))

def s_full(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 3 · THE CYCLE", "Round and round", "Boil cold, squeeze, condense hot, let go. Each lap carries heat from outside to inside. The electricity mostly runs the compressor.", t, dur)
    k = kin(T, 0.2)
    cycle(d, T, k, None, flow=1.6)
    squiggle(d, (160, 560), (380, 560), T, kin(T, 1.0), HEAT, 2, 10, 80)
    squiggle(d, (1540, 560), (1760, 560), T, kin(T, 1.4), HEAT, 2, 10, 80)
    S.pill(d, (960, 470), "heat in + electricity = heat out", 28, AMBER, kin(T, 3.0))

# ======================= chapter 4: myth 2 =======================
def s_cold(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 4 · MYTH 2", "“It can't work when it's freezing”", "Cold air still holds plenty of heat. Minus 10 °C is 263 degrees above absolute zero, where there's no heat left at all.", t, dur)
    k = kin(T, 0.2)
    x, y0, y1 = 520, 300, 820
    def ty(c): return y1 - (y1 - y0) * (c + 273) / (273 + 40)
    d.rounded_rectangle([x - 26, y0 - 10, x + 26, y1 + 10], 26, fill=F(PANEL, k), outline=F(TXT, k), width=4)
    fill = kin(T, 0.6, 2.5)
    d.rounded_rectangle([x - 14, ty(-273 + 283 * fill), x + 14, y1], 14, fill=F(mix(COLD, HOT, 0.2), k))
    for c, lab, col, st in ((-273, "−273 °C  absolute zero: no heat left", DIM, 0.8), (-10, "−10 °C  a cold winter day", COLD, 3.0), (21, "21 °C  your living room", WARM, 3.8)):
        kk = kin(T, st)
        d.line([x + 30, ty(c), x + 80, ty(c)], fill=F(col, kk), width=4)
        S.text(d, (x + 100, ty(c) + {-10: 26, 21: -26}.get(c, 0)), lab, 32, col if c != -273 else TXT, "Bold", "lm", k=kk)
    kb = kin(T, 5.0)
    d.line([x - 60, ty(-273), x - 60, ty(-10)], fill=F(AMBER, kb), width=6)
    d.line([x - 76, ty(-273), x - 44, ty(-273)], fill=F(AMBER, kb), width=6)
    d.line([x - 76, ty(-10), x - 44, ty(-10)], fill=F(AMBER, kb), width=6)
    S.text(d, (x - 90, (ty(-273) + ty(-10)) / 2), "263 degrees", 32, AMBER, "Bold", "rm", k=kb)
    S.text(d, (x - 90, (ty(-273) + ty(-10)) / 2 + 40), "of heat to tap", 26, AMBER, "Bold", "rm", k=kb)

def s_gap(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 4 · MYTH 2", "The bigger the lift, the harder", "What matters is the gap between outside and the water it heats. A bigger gap means a lower C O P. Physics sets a hard upper limit.", t, dur)
    k = kin(T, 0.2)
    S.text(d, (960, 290), "ideal limit:  C O P max  =  T hot ÷ (T hot − T cold),  in kelvin", 34, TXT, "Bold", "mm", k=kin(T, 0.4))
    cases = [("mild day", "7 °C outside → 35 °C water", 308.15 / 28, 4, 1.2), ("cold day", "−10 °C outside → 45 °C water", 318.15 / 55, 2, 3.2)]
    for i, (name, sub, ideal, real, st) in enumerate(cases):
        y = 430 + i * 230
        kk = kin(T, st)
        S.text(d, (180, y), name, 38, COLD if i else COOL, "Bold", "lm", k=kk)
        S.text(d, (180, y + 46), sub, 26, DIM, "Medium", "lm", k=kk)
        bar(d, 860, y - 10, 760, ideal / 12 * kin(T, st + 0.3, 1.0), mix(BG, CYAN, 0.55), kk, "ideal", 40, f"{ideal:.1f}")
        bar(d, 860, y + 50, 760, real / 12 * kin(T, st + 0.8, 1.0), HEAT, kk, "real (typical)", 40, f"about {real}")
    S.pill(d, (960, 880 - 70 - 104 - 10), "", 10, DIM, 0)
    S.pill(d, (180, 360), "examples", 24, DIM, kin(T, 1.0), anchor="lm")

def s_frost(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 4 · MYTH 2", "Frost and defrost", "Near freezing, moisture from the air can ice up the outdoor coil. The unit briefly runs in reverse to melt it, often with a puff of steam.", t, dur)
    k = kin(T, 0.2)
    fr = kin(T, 0.6, 2.5) * (1 - kin(T, 5.6, 1.4))
    outdoor_unit(d, 300, 420, 480, 340, k, T, frost=fr, spin=1 - kin(T, 4.0, 0.6) + kin(T, 7.6, 0.6))
    defrost = kin(T, 4.4) * (1 - kin(T, 7.4))
    for i in range(5):
        ph = (T * 0.5 + i / 5) % 1.0
        x = 420 + i * 70 + 12 * math.sin(T + i)
        dot(d, x, 400 - ph * 200, 18 + 22 * ph, mix(BG, TXT, 0.5 * (1 - ph)), k * defrost)
    S.pill(d, (540, 340 - 0), "steam, not smoke", 26, TXT, defrost)
    steps = [("ice builds on the coil", COOL, 1.0), ("unit reverses for a few minutes", AMBER, 3.6), ("hot refrigerant melts the ice", HOT, 4.8), ("back to heating", GREEN, 7.8)]
    for i, (s_, col, st) in enumerate(steps):
        kk = kin(T, st)
        y = 380 + i * 110
        dot(d, 1010, y, 26, col, kk)
        S.text(d, (1010, y), str(i + 1), 28, BG, "Bold", "mm", k=kk)
        S.text(d, (1060, y), s_, 34, TXT, "Bold", "lm", k=kk)

def s_verdict2(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 4 · MYTH 2", "Verdict: mostly false", "Many units keep heating well below freezing, just less efficiently. Cold-climate models are designed for much harsher winters.", t, dur)
    k = kin(T, 0.2)
    x0, y0, w, h = 260, 320, 1000, 420
    d.line([x0, y0, x0, y0 + h, x0 + w, y0 + h], fill=F(LINE, k), width=3)
    S.text(d, (x0 + 12, y0 - 24), "C O P", 26, DIM, "Bold", "lm", k=k)
    S.text(d, (x0 + w, y0 + h + 76), "outside temperature", 26, DIM, "Bold", "rm", k=k)
    def px(c): return x0 + w * (c + 20) / 35
    def py(v): return y0 + h - h * v / 5
    for c in (-20, -10, 0, 10):
        S.text(d, (px(c), y0 + h + 34), f"{c} °C".replace("-", "−"), 24, DIM, "Bold", "mm", k=k)
    d.line([x0, py(1), x0 + w, py(1)], fill=F(AMBER, kin(T, 1.0)), width=3)
    S.text(d, (x0 + w + 16, py(1)), "electric heater = 1", 26, AMBER, "Bold", "lm", k=kin(T, 1.0))
    u = kin(T, 1.6, 3.0)
    pts = []
    for i in range(61):
        c = -20 + 35 * i / 60 * u
        v = 1.6 + 2.6 * (c + 20) / 35
        pts.append((px(c), py(v)))
    if len(pts) > 1: d.line(pts, fill=F(HEAT, k), width=7, joint="curve")
    S.pill(d, (px(-2), py(4.6)), "illustrative curve", 24, DIM, kin(T, 2.0))
    S.text(d, (px(5), py(0.45)), "still above 1 in the cold", 28, TXT, "Bold", "mm", k=kin(T, 4.4))
    stamp(d, 1590, 520, "MOSTLY FALSE", FALSE_C, kin(T, 5.6, 0.3), 46)

# ======================= chapter 5: myth 3 =======================
def fridge(d, x, y, k=1.0, T=0.0):
    """Side view of a fridge, top-left (x, y), with the warm coil at the back."""
    if k <= 0.01: return
    S.box(d, (x, y, x + 280, y + 480), PANEL, METAL, 18, 4, k)
    d.line([x + 10, y + 170, x + 270, y + 170], fill=F(METAL, k), width=4)
    d.rectangle([x + 240, y + 60, x + 256, y + 140], fill=F(METAL, k))
    d.rectangle([x + 240, y + 220, x + 256, y + 320], fill=F(METAL, k))
    pts = []
    for i in range(9):
        yy = y + 40 + i * 50
        pts += [(x - 50, yy), (x - 14, yy)] if i % 2 == 0 else [(x - 14, yy), (x - 50, yy)]
    d.line(pts, fill=F(HOT, k), width=7, joint="curve")

def s_fridge(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 5 · MYTH 3", "You already own one", "Your fridge is a heat pump. It pumps heat out of the food compartment and gets rid of it through a warm coil at the back or sides.", t, dur)
    k = kin(T, 0.2)
    fridge(d, 760, 330, k, T)
    S.text(d, (900, 420), "4 °C", 40, COLD, "Bold", "mm", k=kin(T, 1.0))
    for i in range(6):
        dot(d, 830 + (i % 3) * 70, 620 + (i // 3) * 70, 22, mix(BG, COLD, 0.6), k)
    squiggle(d, (900, 560), (700, 560), T, kin(T, 1.6), HEAT, 2, 10, 90)
    squiggle(d, (700, 600), (420, 600), T, kin(T, 2.4), HEAT, 3, 12, 110)
    S.text(d, (420, 450), "warm coil", 34, HOT, "Bold", "mm", k=kin(T, 2.4))
    S.text(d, (420, 495), "heat leaves here", 28, DIM, "Bold", "mm", k=kin(T, 2.4))
    S.text(d, (1440, 460), "same four parts:", 34, TXT, "Bold", "mm", k=kin(T, 4.0))
    for i, (s_, col) in enumerate((("evaporator inside", COLD), ("compressor", HOT), ("condenser outside", WARM), ("expansion device", COOL))):
        S.text(d, (1440, 530 + i * 54), s_, 30, col, "Bold", "mm", k=kin(T, 4.4 + i * 0.4))

def s_reverse(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 5 · MYTH 3", "Flip it for summer", "Many heat pumps have a reversing valve. Swap the flow direction, and the inside coil becomes the cold one. Now it's an air conditioner.", t, dur)
    k = kin(T, 0.2)
    rev = T > 4.6
    if not rev:
        cycle(d, T, k, None, flow=1.0, labels=False)
        S.pill(d, (960, 560), "winter: heating", 30, HEAT, kin(T, 1.0))
    else:
        kk = kin(T, 4.6, 0.6)
        cycle(d, T, kk, None, flow=1.0, labels=False, reverse=True)
        S.pill(d, (960, 560), "summer: cooling", 30, COOL, kin(T, 5.2))
        squiggle(d, (1760, 560), (1540, 560), T, kin(T, 5.6), HEAT, 2, 10, 80)
        squiggle(d, (380, 560), (160, 560), T, kin(T, 6.2), HEAT, 2, 10, 80)
    S.text(d, (960, 470), "reversing valve", 30, AMBER, "Bold", "mm", k=kin(T, 3.6) * (1 - kin(T, 9.6)))

def s_verdict3(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 5 · MYTH 3", "Verdict: true", "An air conditioner is a heat pump pointed the other way. Heating models are built for winter: big outdoor coils, defrost, and cold-weather compressors.", t, dur)
    k = kin(T, 0.2)
    for i, (x, title, a, col) in enumerate(((560, "Air conditioner", "pumps heat out of the room", COOL), (1360, "Heat pump", "pumps heat into the room", HEAT))):
        kk = kin(T, 0.4 + i * 1.2)
        S.box(d, (x - 330, 330, x + 330, 620), PANEL, col, 18, 4, kk)
        S.text(d, (x, 400), title, 46, col, "Bold", "mm", k=kk)
        S.text(d, (x, 470), a, 30, TXT, "Bold", "mm", k=kk)
        S.text(d, (x, 540), "same vapour-compression loop", 26, DIM, "Bold", "mm", k=kk)
    S.text(d, (960, 475), "=", 80, TXT, "Bold", "mm", k=kin(T, 2.6))
    stamp(d, 960, 740, "TRUE", TRUE_C, kin(T, 3.6, 0.3), 58)

# ======================= chapter 6: in your home =======================
def s_types(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 6 · IN YOUR HOME", "Where the heat comes from", "Air-to-air units warm rooms directly. Air-to-water units feed radiators and hot water. Ground-source ones take heat from pipes buried in the ground.", t, dur)
    cards = [("Air-to-air", "outdoor air → room air", "often cools too", COOL, 0.4),
             ("Air-to-water", "outdoor air → radiators", "and hot water", HEAT, 1.8),
             ("Ground-source", "the ground → water", "steadier source", GREEN, 3.2)]
    for i, (a, b, c, col, st) in enumerate(cards):
        kk = kin(T, st)
        x = 160 + i * 560
        S.box(d, (x, 300, x + 500, 780), PANEL, col, 18, 3, kk)
        S.text(d, (x + 250, 360), a, 40, col, "Bold", "mm", k=kk)
        cx, cy = x + 250, 530
        if i == 0:
            outdoor_unit(d, cx - 150, cy - 90, 200, 150, kk, T)
            d.rounded_rectangle([cx + 70, cy - 90, cx + 200, cy - 40], 10, fill=F(PANEL, kk), outline=F(TXT, kk), width=3)
            squiggle(d, (cx + 135, cy - 30), (cx + 135, cy + 60), T, kk, HEAT, 2, 6, 40, 4)
        elif i == 1:
            outdoor_unit(d, cx - 190, cy - 90, 200, 150, kk, T)
            radiator(d, cx + 40, cy - 70, 150, 110, kk, 1.0, 4)
            d.line([cx + 10, cy, cx + 40, cy], fill=F(WARM, kk), width=6)
        else:
            d.line([x + 40, cy - 60, x + 460, cy - 60], fill=F(LINE, kk), width=5)
            d.rectangle([x + 40, cy - 56, x + 460, cy + 90], fill=F(mix(BG, (90, 70, 50), 0.6), kk))
            pts = []
            for j in range(7):
                xx = x + 110 + j * 48
                pts += [(xx, cy - 60), (xx, cy + 70)] if j % 2 == 0 else [(xx, cy + 70), (xx, cy - 60)]
            d.line(pts, fill=F(COOL, kk), width=6)
        S.text(d, (x + 250, 680), b, 28, TXT, "Bold", "mm", k=kk)
        S.text(d, (x + 250, 725), c, 26, DIM, "Medium", "mm", k=kk)

def s_lowflow(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 6 · IN YOUR HOME", "Low and slow", "Heat pumps work best making water at lower temperatures. Bigger radiators or underfloor heating give the same warmth from cooler water.", t, dur)
    k = kin(T, 0.2)
    k1, k2 = kin(T, 0.6), kin(T, 2.4)
    radiator(d, 330, 420, 260, 220, k1, 1.0, 6)
    S.text(d, (460, 370), "small radiator", 32, TXT, "Bold", "mm", k=k1)
    S.text(d, (460, 700), "needs hotter water, e.g. 55 °C", 28, HOT, "Bold", "mm", k=k1)
    S.text(d, (460, 750), "bigger lift → lower C O P", 28, DIM, "Bold", "mm", k=k1)
    radiator(d, 1060, 440, 560, 200, k2, 0.55, 14)
    S.text(d, (1340, 370), "bigger radiator or underfloor", 32, TXT, "Bold", "mm", k=k2)
    S.text(d, (1340, 700), "same heat from e.g. 35 °C water", 28, WARM, "Bold", "mm", k=k2)
    S.text(d, (1340, 750), "smaller lift → higher C O P", 28, GREEN, "Bold", "mm", k=k2)
    S.pill(d, (960, 840 - 140), "", 10, DIM, 0)

def s_scorecard(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 6 · IN YOUR HOME", "The scorecard", "Not a heater: it moves heat. Works in the cold, less efficiently. And yes, it's the same machine as your air conditioner.", t, dur)
    rows = [("“Just a fancy electric heater”", "FALSE", FALSE_C, "it moves about 3 units of heat per unit of electricity"),
            ("“Useless when it's freezing”", "MOSTLY FALSE", FALSE_C, "works below freezing, with a lower C O P"),
            ("“Really an air conditioner”", "TRUE", TRUE_C, "same loop, run in the other direction")]
    for i, (myth, verdict, col, why) in enumerate(rows):
        kk = kin(T, 0.5 + i * 1.4)
        y = 330 + i * 165
        S.box(d, (160, y - 60, 1760, y + 80), PANEL, col, 16, 3, kk)
        S.text(d, (200, y - 10), myth, 38, TXT, "Bold", "lm", k=kk)
        S.text(d, (200, y + 42), why, 28, DIM, "Medium", "lm", k=kk)
        S.text(d, (1720, y + 10), verdict, 40, col, "Black", "rm", k=kk)

# ======================= recap and end =======================
def s_recap(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "RECAP", "How a heat pump really works", "A refrigerant boils cold outside, gets squeezed hot, condenses inside, and is let go to cool again. It moves heat; it doesn't make it.", t, dur)
    steps = [("Boil", "cold refrigerant soaks up outdoor heat", COLD), ("Squeeze", "the compressor makes it hot", HOT),
             ("Condense", "it gives heat to the house", WARM), ("Let go", "the valve makes it cold again", COOL)]
    for i, (a, b, col) in enumerate(steps):
        kk = kin(T, 0.4 + i * 1.0)
        x = 160 + i * 410
        S.box(d, (x, 320, x + 370, 680), PANEL, col, 18, 4, kk)
        dot(d, x + 185, 400, 40, col, kk)
        S.text(d, (x + 185, 400), str(i + 1), 40, BG, "Bold", "mm", k=kk)
        S.text(d, (x + 185, 490), a, 44, TXT, "Bold", "mm", k=kk)
        for j, ln in enumerate(style.wrap(b, 22)):
            S.text(d, (x + 185, 550 + j * 38), ln, 26, DIM, "Bold", "mm", k=kk)
        if i < 3: S.arrow(d, (x + 375, 480), (x + 405, 480), TXT, 4, kk)
    S.text(d, (960, 760), "about 3 units of heat for 1 of electricity, on a typical day", 34, AMBER, "Bold", "mm", k=kin(T, 5.0))

def s_end(d, t, dur):
    T = tl(t, dur)
    k = kin(T, 0.3, 1.0)
    S.text(d, (W // 2, 400), "NEXT EPISODE", 34, CYAN, "Bold", "mm", k=k)
    S.text(d, (W // 2, 500), "How does a rocket engine push", 68, TXT, "Bold", "mm", k=k)
    S.text(d, (W // 2, 590), "itself through empty space?", 68, TXT, "Bold", "mm", k=k)
    S.text(d, (W // 2, 740), "Subscribe to Tech101Daily so you don't miss it", 36, DIM, "Medium", "mm", k=kin(T, 2.0, 1.0))

SCENES = [("01_hook", s_hook, 8), ("02_cover", s_cover, 8),
          ("03_heater", s_heater, 8), ("04_downhill", s_downhill, 8), ("05_cop", s_cop, 8),
          ("06_boil", s_boil, 8), ("07_pressure", s_pressure, 8), ("08_twoends", s_twoends, 8),
          ("09_loop", s_loop, 8), ("10_evap", s_evap, 8), ("11_comp", s_comp, 8), ("12_cond", s_cond, 8),
          ("13_valve", s_valve, 8), ("14_full", s_full, 8),
          ("15_cold", s_cold, 8), ("16_gap", s_gap, 8), ("17_frost", s_frost, 8), ("18_verdict2", s_verdict2, 8),
          ("19_fridge", s_fridge, 8), ("20_reverse", s_reverse, 8), ("21_verdict3", s_verdict3, 8),
          ("22_types", s_types, 8), ("23_lowflow", s_lowflow, 8), ("24_scorecard", s_scorecard, 8),
          ("25_recap", s_recap, 8), ("26_end", s_end, 6)]

NARRATION = {
 "01_hook": "It's minus five outside. And this box is pulling heat out of that freezing air, and pumping it into a warm house. For every unit of electricity it uses, it can deliver around three units of heat. That sounds like it breaks the laws of physics. It doesn't. Here's how.",
 "02_cover": "This is a heat pump, and people believe a lot of things about them. So let's test three common myths. Is it just a fancy electric heater? Does it stop working when it's freezing? And is it really just an air conditioner? Along the way, we'll see exactly how the machine works.",
 "03_heater": "Myth one: a heat pump is just a fancy electric heater. An electric heater pushes current through a resistance wire. Every unit of electricity becomes one unit of heat, no more. A heat pump, on a typical day, uses one unit of electricity, and delivers around three units of heat into your home.",
 "04_downhill": "So where does the extra heat come from? Heat naturally flows from hot to cold, like water running downhill. Getting water uphill takes a pump. A heat pump does the same thing with heat. It uses electricity to move heat from the cold outdoors, uphill, into the warmer house.",
 "05_cop": "So the heat delivered is the heat taken from outside, plus the electricity used. In this example, two units come from the outdoor air, and one from electricity. Three out, one paid for. That ratio is called the coefficient of performance, or C O P. So, myth one: false. It moves heat, rather than making it.",
 "06_boil": "Step two: the trick that makes it possible. The fluid inside is a refrigerant, chosen because it boils at a very low temperature. Propane, used as refrigerant R two ninety, boils at about minus forty two degrees at normal pressure. And boiling soaks up a lot of heat, just as evaporating sweat cools your skin.",
 "07_pressure": "The second half of the trick is pressure. Squeeze a liquid, and its boiling point goes up. Lower the pressure, and it boils at a lower temperature. Water boils at about seventy degrees on a high mountain, a hundred at sea level, and around a hundred and twenty inside a pressure cooker.",
 "08_twoends": "Put those together. Keep the refrigerant at low pressure outside, and it boils at, say, minus ten, taking in heat even from freezing air. Squeeze the same fluid to high pressure inside, and it condenses back to liquid at, say, fifty degrees, giving that heat out. Same fluid, two pressures.",
 "09_loop": "Step three: the cycle. A heat pump is a sealed loop with four main parts. An evaporator outside, a compressor, a condenser inside, and an expansion valve. The refrigerant goes round and round this loop, and never gets used up. Let's follow it once.",
 "10_evap": "First, the evaporator. A fan blows outdoor air across a coil of cold tubes. Even at zero degrees, the air is warmer than the refrigerant inside, at around minus ten in this example. So heat flows from the air into the refrigerant, and the refrigerant boils into a cool vapour.",
 "11_comp": "Next, the compressor. It squeezes that cool vapour into a much smaller space. Squeezing a gas raises its pressure, and its temperature, so the vapour comes out hot, perhaps seventy degrees. This is where most of the electricity goes. The compressor is the pump in heat pump.",
 "12_cond": "Then the condenser, inside. The hot vapour flows through a coil that's in contact with water for the radiators, or with room air. The water is cooler than the vapour, so heat flows into it. As the refrigerant gives up its heat, it condenses back into a warm liquid.",
 "13_valve": "Finally, the expansion valve. The warm, high pressure liquid is forced through a narrow opening. On the other side, the pressure drops suddenly. Some of the liquid flashes into vapour, and that chills the rest, to well below the outdoor temperature. A bit like a spray can getting cold as you use it.",
 "14_full": "And we're back where we started, ready to boil again. Boil cold, squeeze, condense hot, let go. Every lap carries heat from outside to inside, and the electricity mostly just runs the compressor and the fans. That's the vapour-compression cycle.",
 "15_cold": "Myth two: a heat pump can't work when it's freezing. It sounds sensible, but cold air still holds plenty of heat. Temperature is measured from absolute zero, minus two hundred and seventy three degrees, where there's no heat left to take. Minus ten is still two hundred and sixty three degrees above that.",
 "16_gap": "What really matters is the gap between the outdoor air and the water you're heating. The bigger the gap, the harder the pump works, and the lower the C O P. Physics sets an upper limit. On a mild day the ideal is about eleven, and real machines manage around four. On a cold day, the limit drops to about six, and real machines get around two.",
 "17_frost": "Cold weather does bring one extra job: frost. Near freezing, moisture in the air can freeze onto the cold outdoor coil, and ice blocks the airflow. So every so often, many units briefly run the cycle in reverse, sending hot refrigerant to melt it. If you see a cloud of steam from the unit, that's normal.",
 "18_verdict2": "So, myth two: mostly false. Many heat pumps keep heating well below freezing. They just get less efficient as it gets colder, and in very cold weather some need a backup heater. Cold-climate models are designed for much harsher winters. And even in the cold, the C O P usually stays above one.",
 "19_fridge": "Myth three: a heat pump is really just an air conditioner. Start with something you already own. Your fridge is a heat pump. It pulls heat out of the food compartment, and gets rid of it through a warm coil at the back or sides. Same four parts, same cycle.",
 "20_reverse": "Many heat pumps have a reversing valve. In winter, refrigerant flows one way, and the indoor coil is the hot one. Flip the valve, and the flow reverses. Now the indoor coil is the cold one, pulling heat out of your room and dumping it outside. It has become an air conditioner.",
 "21_verdict3": "So, myth three: true. An air conditioner is a heat pump pointed the other way. The difference is in the design. Heat pumps built for heating are tuned for winter, with larger outdoor coils, defrost controls, and compressors that cope with cold air.",
 "22_types": "Step six: in your home. Air-to-air heat pumps warm the room air directly, and often cool too. Air-to-water heat pumps heat water for radiators and your hot water tank. And ground-source heat pumps take heat from pipes buried in the ground, where the temperature a few metres down stays much steadier through the year.",
 "23_lowflow": "One thing helps a lot: lower water temperatures. A small radiator might need water at fifty five degrees to heat a room. A bigger radiator, or underfloor heating, can give the same warmth from water at about thirty five. That shrinks the gap the heat pump has to lift across, so its C O P goes up.",
 "24_scorecard": "So, the scorecard. Just a fancy electric heater? False. It moves heat, around three units for every unit of electricity on a typical day. Useless when it's freezing? Mostly false. It keeps working, just less efficiently. Really an air conditioner? True. It's the same loop, run the other way.",
 "25_recap": "Let's recap. A refrigerant boils cold outside, soaking up heat even from freezing air. The compressor squeezes it hot. It condenses inside, giving that heat to your home. Then the valve lets it go, and it's cold again. A heat pump doesn't make heat. It moves it.",
 "26_end": "Next episode: how does a rocket engine push itself through empty space? Subscribe to Tech one oh one Daily so you don't miss it.",
}
OUTPUT = "how_heat_pumps_work_ep37_narrated.mp4"

def render(name, fn, dur): S.render_to("ep37", name, fn, dur)

if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(S.preview("ep37", SCENES))
