"""Tech 101, episode 36: How does a speaker turn electricity into sound? (voice coils, magnets and cones). Style: paper.
Format: what-happens-if (follow one drum hit: numbers -> voltage -> push -> air -> box -> ear)."""
import math, sys
import numpy as np
from PIL import Image, ImageDraw
import style
from style import clamp, ease, prog, pop, grow, mix
from ep5 import stamp, tick_mark, cross_mark
from ep15 import dashed, dot, poly, panel
from ep24 import card

S = style.get("paper")
W, H, FPS = S.W, S.H, S.FPS
VOICE, SPEED, LANG = S.VOICE, S.SPEED, S.LANG

# one colour per idea, used the same way in every scene
STEEL = (84, 88, 112)        # magnet steel (pole piece, plates)
MAGNET = (206, 96, 96)       # the permanent magnet ring
CONE = (214, 194, 160)       # paper cone
CAP = (190, 168, 132)        # dust cap
COIL = S.HILITE              # voice coil (copper)
SIG = S.ACCENT               # the electrical signal
AIR = S.BLUE                 # air / pressure
FIELD = S.EXTRA              # magnetic field
PUSH = S.GOOD                # force
HEAT = S.BAD
FRAME = (150, 146, 160)
SOFT = (120, 120, 132)       # surround / spider
OK, BAD = S.GOOD, S.BAD

# ---------------- timing helpers ----------------
BASE = 12.0
def tl(t, dur): return t * BASE / max(dur, 1e-6)
def kin(T, a, d=0.45): return prog(T, a, a + d)
def drop(T, a, dist=60): return (1 - pop(T, a, a + 0.6)) * dist
def popk(T, a, d=0.55): return pop(T, a, a + d)
def step_title(n, name): return f"STEP {n} · {name}"

# ---------------- signals ----------------
def drum(u):
    """A drum hit: a sharp attack, then a low decaying thump (u in 0..1)."""
    if u < 0.08: return 0.0
    v = u - 0.08
    return math.exp(-v * 5.0) * math.sin(2 * math.pi * 5.2 * v) * min(1, v * 40)

# ---------------- drawing helpers ----------------
def plot(d, box, fn, k, col, upto=1.0, width=5, axis=True, n=260, st=None):
    st = st or S
    if k <= 0.01: return
    x0, y0, x1, y1 = box
    ym = (y0 + y1) / 2
    if axis: st.line(d, [(x0, ym), (x1, ym)], mix(st.PANEL, st.LINE, 0.35), 3, k)
    m = max(2, int(n * clamp(upto)))
    pts = [(x0 + (x1 - x0) * i / (n - 1), ym - (y1 - y0) / 2 * fn(i / (n - 1))) for i in range(m)]
    st.line(d, pts, col, width, k)

def dotx(d, c, r, col, k, st=None, into=False):
    """Current direction symbol: dot = out of the screen, cross = into the screen."""
    st = st or S
    if k <= 0.01: return
    st.circle(d, c, r, st.PANEL, col, max(3, int(r * 0.18)), k=k, shadow=False)
    if into:
        a = r * 0.5
        st.line(d, [(c[0] - a, c[1] - a), (c[0] + a, c[1] + a)], col, max(3, int(r * 0.18)), k)
        st.line(d, [(c[0] - a, c[1] + a), (c[0] + a, c[1] - a)], col, max(3, int(r * 0.18)), k)
    else:
        st.circle(d, c, r * 0.28, col, None, k=k, shadow=False)

def speaker_cut(d, cx, cy, s, k, dx=0.0, st=None, glow=0.0, labels=(), lab_k=1.0, cur=0.0, lsize=None):
    """Side cross-section of a moving-coil speaker, facing right. s = scale (100 = small).
    dx moves the cone + coil (in the same units, roughly -12..12). cur>0 / <0 shows current symbols."""
    st = st or S
    if k <= 0.01: return {}
    u = s / 100.0
    X = lambda v: cx + v * u
    Y = lambda v: cy + v * u
    m = dx
    # frame (basket)
    for sg in (-1, 1):
        st.line(d, [(X(-58), Y(sg * 88)), (X(74), Y(sg * 140))], FRAME, max(3, int(5 * u)), k)
        st.box(d, (X(70), min(Y(sg * 128), Y(sg * 152)), X(82), max(Y(sg * 128), Y(sg * 152))), FRAME, None, int(3 * u), 0, k, shadow=False)
    # magnet assembly
    st.box(d, (X(-152), Y(-92), X(-130), Y(92)), STEEL, None, int(4 * u), 0, k)
    st.box(d, (X(-131), Y(-22), X(-58), Y(22)), STEEL, None, int(3 * u), 0, k, shadow=False)
    for sg in (-1, 1):
        a, b = sorted((Y(sg * 90), Y(sg * 38)))
        st.box(d, (X(-131), a, X(-84), b), MAGNET, None, int(3 * u), 0, k, shadow=False)
        a, b = sorted((Y(sg * 90), Y(sg * 34)))
        st.box(d, (X(-85), a, X(-58), b), STEEL, None, int(3 * u), 0, k, shadow=False)
    # spider (zigzag, inner end moves)
    for sg in (-1, 1):
        p0, p1 = (X(-48 + m), Y(sg * 29)), (X(-26), Y(sg * 102))
        pts = []
        for i in range(9):
            v = i / 8
            x = p0[0] + (p1[0] - p0[0]) * v + (0 if i in (0, 8) else (6 * u if i % 2 else -6 * u))
            pts.append((x, p0[1] + (p1[1] - p0[1]) * v))
        st.line(d, pts, SOFT, max(2, int(3 * u)), k)
    # coil former + coil
    ccol = mix(COIL, st.BAD, 0.6 * glow)
    for sg in (-1, 1):
        a, b = sorted((Y(sg * 25), Y(sg * 27.5)))
        st.box(d, (X(-90 + m), a, X(-40 + m), b), mix(CONE, st.TXT, 0.3), None, 1, 0, k, shadow=False)
        a, b = sorted((Y(sg * 27.5), Y(sg * 32)))
        st.box(d, (X(-84 + m), a, X(-58 + m), b), ccol, None, int(2 * u), 0, k, shadow=False)
    # cone (two strips in cross-section) + surround
    for sg in (-1, 1):
        poly(d, [(X(-44 + m), Y(sg * 25)), (X(62 + m), Y(sg * 124)), (X(66 + m), Y(sg * 118)), (X(-38 + m), Y(sg * 22))], CONE, k, shadow=False, st=st)
        a, b = (X(64 + m), Y(sg * 122)), (X(74), Y(sg * 138))
        mid = ((a[0] + b[0]) / 2 + 10 * u, (a[1] + b[1]) / 2 - sg * 2 * u)
        pts = [(a[0] * (1 - v) ** 2 + 2 * mid[0] * v * (1 - v) + b[0] * v * v, a[1] * (1 - v) ** 2 + 2 * mid[1] * v * (1 - v) + b[1] * v * v) for v in np.linspace(0, 1, 12)]
        st.line(d, pts, SOFT, max(3, int(5 * u)), k)
    # dust cap
    cap = [(X(-40 + m) + 26 * u * math.cos(a), cy + 25 * u * math.sin(a)) for a in np.linspace(-math.pi / 2, math.pi / 2, 20)]
    poly(d, cap + [(X(-40 + m), Y(25))], CAP, k, shadow=False, st=st)
    # current symbols on the coil
    if abs(cur) > 0.05:
        r = 9 * u
        for i in range(2):
            xx = X(-78 + m + i * 14)
            dotx(d, (xx, Y(-30)), r, st.TXT, k * min(1, abs(cur) * 2), st=st, into=cur < 0)
            dotx(d, (xx, Y(30)), r, st.TXT, k * min(1, abs(cur) * 2), st=st, into=cur > 0)
    # labels
    ls = lsize or max(18, int(22 * u))
    where = {
        "magnet": ((X(-108), Y(-64)), (X(-200), Y(-140)), MAGNET),
        "voice coil": ((X(-70 + m), Y(-30)), (X(-70), Y(-150)), COIL),
        "cone": ((X(20 + m), Y(-80)), (X(40), Y(-150)), mix(CONE, st.TXT, 0.5)),
        "surround": ((X(70), Y(-130)), (X(160), Y(-115)), SOFT),
        "spider": ((X(-37), Y(65)), (X(10), Y(150)), SOFT),
        "gap": ((X(-71), Y(30)), (X(-110), Y(150)), STEEL),
        "dust cap": ((X(-18 + m), Y(8)), (X(100), Y(40)), mix(CAP, st.TXT, 0.4)),
        "pole piece": ((X(-110), Y(0)), (X(-230), Y(110)), STEEL),
    }
    for q, name in enumerate(labels):
        if name not in where: continue
        p, tpos, col = where[name]
        kk = k * clamp(lab_k * len(labels) - q)
        if kk <= 0.01: continue
        st.line(d, [p, tpos], st.LINE, 3, kk)
        dot(d, p, 6, st.LINE, kk, st=st)
        st.pill(d, tpos, name, ls, col, kk)
    return dict(front=X(66 + m), rim=Y(-140), back=X(-152))

def speaker_front(d, c, r, k, wob=0.0, st=None, cone=CONE):
    """Front view of a driver: frame ring, surround, cone, dust cap. wob -1..1 makes it bulge."""
    st = st or S
    if k <= 0.01: return
    st.circle(d, c, r, FRAME, None, k=k)
    for q in range(4):
        a = math.pi / 4 + q * math.pi / 2
        dot(d, (c[0] + r * 0.93 * math.cos(a), c[1] + r * 0.93 * math.sin(a)), max(3, r * 0.035), mix(FRAME, st.TXT, 0.5), k, st=st)
    st.circle(d, c, r * 0.86, mix(SOFT, st.PANEL, 0.3), None, k=k, shadow=False)
    rr = r * (0.76 + 0.02 * wob)
    st.circle(d, c, rr, cone, None, k=k, shadow=False)
    for q in range(3):
        st.circle(d, c, rr * (0.45 + q * 0.18), None, mix(cone, st.TXT, 0.18), max(2, int(r * 0.012)), k=k, shadow=False)
    st.circle(d, c, r * (0.28 + 0.03 * wob), CAP, None, k=k, shadow=False)
    st.circle(d, (c[0] - r * 0.08, c[1] - r * 0.08), r * 0.1, mix(CAP, st.PANEL, 0.4), None, k=k, shadow=False)

def air_dots(d, box, disp, k, col=AIR, gap=26, r=5, st=None, colfn=None):
    """Air molecules on a grid; disp(x) gives the sideways shift in px of the column at x."""
    st = st or S
    if k <= 0.01: return
    x0, y0, x1, y1 = box
    for i, x in enumerate(np.arange(x0, x1, gap)):
        dxp = disp(x)
        if x + dxp > x1 + 10: continue
        cc = colfn(x) if colfn else col
        for j, y in enumerate(np.arange(y0, y1, gap)):
            jit = ((i * 7 + j * 13) % 5 - 2) * 1.5
            dot(d, (x + dxp, y + jit), r, cc, k, st=st)

def waves_arcs(d, c, rs, a0, a1, col, k, width=5, st=None):
    st = st or S
    for r in rs:
        if r <= 4: continue
        pts = [(c[0] + r * math.cos(a), c[1] + r * math.sin(a)) for a in np.linspace(a0, a1, 24)]
        st.line(d, pts, col, width, k)

def chip_box(d, x, y, w, h, label, col, k, sub=None, st=None):
    st = st or S
    st.chip(d, x, y, w, h, label, sub, col, k)

def amp_tri(d, c, s, k, col=STEEL, st=None, label="AMP"):
    st = st or S
    if k <= 0.01: return
    x, y = c
    poly(d, [(x - s, y - s), (x - s, y + s), (x + s, y)], col, k, st=st)
    st.text(d, (x - s * 0.35, y), label, int(s * 0.42), st.ON_ACCENT, "Bold", "mm", k=k)

def ear(d, x, y, s, k, drum_dx=0.0, glow=0.0, st=None):
    """Simplified ear: outer ear, canal, eardrum, three small bones, cochlea spiral, nerve."""
    st = st or S
    if k <= 0.01: return {}
    u = s / 100
    skin = (232, 188, 160)
    poly(d, [(x, y - 120 * u), (x + 40 * u, y - 140 * u), (x + 70 * u, y - 100 * u), (x + 60 * u, y - 30 * u),
             (x + 90 * u, y - 16 * u), (x + 90 * u, y + 16 * u), (x + 60 * u, y + 40 * u), (x + 50 * u, y + 120 * u),
             (x + 10 * u, y + 130 * u), (x - 10 * u, y + 40 * u)], skin, k, st=st)
    st.box(d, (x + 60 * u, y - 16 * u, x + 230 * u, y + 16 * u), mix(skin, st.BG, 0.35), None, int(10 * u), 0, k, shadow=False)
    ex = x + 232 * u + drum_dx * u
    st.box(d, (ex - 4 * u, y - 34 * u, ex + 4 * u, y + 34 * u), S.HILITE, None, int(4 * u), 0, k, shadow=False)
    bones = [(ex + 16 * u, y - 6 * u, 11), (ex + 38 * u, y - 18 * u, 9), (ex + 58 * u, y - 4 * u, 8)]
    for q, (bx, by, br) in enumerate(bones):
        st.circle(d, (bx + drum_dx * u * 0.7, by), br * u, (240, 232, 214), mix((240, 232, 214), st.TXT, 0.5), max(2, int(2 * u)), k=k, shadow=False)
    # cochlea: a spiral, coloured from high pitch (base) to low pitch (apex)
    cc = (x + 140 * u + 0 * u, y + 0)
    ccx, ccy = ex + 120 * u, y + 10 * u
    pts = []
    for i in range(140):
        v = i / 139
        a = -math.pi * 0.9 + v * 2.6 * 2 * math.pi
        rr = 52 * u * (1 - 0.8 * v)
        pts.append((ccx + rr * math.cos(a), ccy + rr * math.sin(a)))
    st.line(d, [(ex + 66 * u, y - 4 * u), pts[0]], mix(AIR, st.TXT, 0.2), max(4, int(12 * u)), k)
    for i in range(len(pts) - 1):
        col = mix(S.HILITE, S.EXTRA, i / (len(pts) - 1))
        if glow > 0: col = mix(col, S.GOOD, glow * (0.5 + 0.5 * math.sin(i * 0.3)))
        st.line(d, [pts[i], pts[i + 1]], col, max(4, int(12 * u * (1 - 0.5 * i / len(pts)))), k)
    st.line(d, [(ccx + 20 * u, ccy - 10 * u), (ccx + 120 * u, ccy - 60 * u)], S.GOOD if glow > 0.3 else st.DIM, max(3, int(5 * u)), k)
    return dict(drum=(ex, y), cochlea=(ccx, ccy), nerve=(ccx + 120 * u, ccy - 60 * u), canal=(x + 60 * u, y))

# ================= scenes =================
def s_hook(d, t, dur):
    S.chrome(d, "", "A motor for air", "A speaker is a coil of wire, a magnet and a paper cone: a motor that pushes air back and forth.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.2)
    amp = 7 * prog(T, 1.0, 2.0)
    speaker_cut(d, 560, 560, 220, k, dx=amp * math.sin(t * 2 * math.pi * 2.2), cur=math.sin(t * 2 * math.pi * 2.2) * prog(T, 1.0, 2.0))
    ka = kin(T, 2.0)
    for q in range(3):
        u = (t * 0.6 + q / 3) % 1
        waves_arcs(d, (760, 560), [80 + u * 260], -0.6, 0.6, AIR, ka * (1 - u), 6)
    items = [("A coil of wire", "light, and free to move", COIL), ("A strong magnet", "it never moves", MAGNET),
             ("A paper cone", "glued to the coil", mix(CONE, S.TXT, 0.4))]
    for q, (a, b, col) in enumerate(items):
        st = 2.8 + q * 1.4
        kk = kin(T, st)
        if kk <= 0.01: continue
        card(d, 1130, 270 + q * 165 + drop(T, st, 40), 680, 140, a, b, col, kk, 44, 30)
    if T > 7.6:
        stamp(d, (1460, 800), "IT'S A MOTOR", S.HILITE, 48, 6, kin(T, 7.6), popk(T, 7.6))

ROUTE = [("1", "Numbers", "the drum hit, stored as samples", SIG), ("2", "Voltage", "a D A C, then an amplifier", S.EXTRA),
         ("3", "Push", "coil + magnet = force", COIL), ("4", "Air", "squeeze, stretch, travel", AIR),
         ("5", "Box", "keeping the bass alive", STEEL), ("6", "Ear", "and back into a signal", OK)]

def s_route(d, t, dur):
    S.chrome(d, "", "Follow one drum hit", "Numbers, voltage, push, air, box, ear: six stops from your phone to your brain.", t, dur)
    T = tl(t, dur)
    hi = int(t / 1.2) % 6 if T > 5.6 else -1
    for q, (n, a, b, c) in enumerate(ROUTE):
        st = 0.4 + q * 0.8
        kk = kin(T, st, 0.35)
        if kk <= 0.01: continue
        y = 250 + q * 100 + drop(T, st, 30)
        S.box(d, (700, y, 1780, y + 86), S.PANEL, c if q == hi else None, 22, 5, kk)
        S.circle(d, (755, y + 43), 28, c, None, k=kk, shadow=False)
        S.text(d, (755, y + 43), n, 32, S.ON_ACCENT, "Bold", "mm", k=kk)
        S.text(d, (810, y + 43), a, 44, S.TXT, "Bold", "lm", k=kk)
        S.text(d, (1080, y + 43), b, 32, S.DIM, "SemiBold", "lm", k=kk)
    # the drum hit travelling down a path on the left
    path = [(180, 300), (560, 300), (560, 480), (180, 480), (180, 660), (560, 660), (560, 820)]
    S.line(d, grow(path, prog(T, 0.4, 5.0)), mix(S.PANEL, S.LINE, 0.3), 10, kin(T, 0.4))
    if T > 5.0:
        p = grow(path, (t * 0.18) % 1)[-1]
        S.circle(d, p, 24, S.HILITE, None, k=kin(T, 5.0))
    for q in range(6):
        p = grow(path, q / 5)[-1]
        S.circle(d, p, 14, ROUTE[q][3], None, k=kin(T, 0.4 + q * 0.8), shadow=False)

# ---------- STEP 1: NUMBERS ----------
def s_sound(d, t, dur):
    S.chrome(d, step_title(1, "NUMBERS"), "Sound is a pressure wave", "Air is squeezed, then stretched, over and over, and that pattern travels outwards. The changes are tiny.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    panel(d, (110, 250, 1100, 860), "AIR, MOVING", S.DIM, k, 28)
    lam = 300
    ph = t * 2.2 if T > 1.0 else 0
    disp = lambda x: 11 * math.sin(2 * math.pi * (x - 150) / lam - ph) * prog(T, 1.0, 2.0)
    air_dots(d, (150, 320, 1070, 640), disp, k)
    # pressure curve: compression where neighbours bunch up
    kp = kin(T, 2.4)
    pres = lambda v: -math.cos(2 * math.pi * (v * 920) / lam - ph) * 0.85 * prog(T, 1.0, 2.0)
    plot(d, (150, 680, 1070, 820), pres, kp, AIR, width=5)
    S.text(d, (150, 668), "pressure", 26, S.DIM, "Bold", "lm", k=kp)
    items = [("Squeeze", "air bunched up: higher pressure", AIR), ("Stretch", "air spread out: lower pressure", S.HILITE),
             ("Tiny", "talking changes it by under a millionth", S.EXTRA)]
    for q, (a, b, col) in enumerate(items):
        st = 3.0 + q * 2.0
        kk = kin(T, st)
        if kk <= 0.01: continue
        card(d, 1150, 280 + q * 175 + drop(T, st, 30), 670, 145, a, b, col, kk, 44, 28)

def s_samples(d, t, dur):
    S.chrome(d, step_title(1, "NUMBERS"), "A wave, stored as numbers", "Measure the wave's height many thousands of times a second. Each measurement, a sample, is just a number.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    panel(d, (110, 250, 1180, 860), "ONE DRUM HIT", S.DIM, k, 28)
    box = (160, 330, 1130, 790)
    plot(d, box, drum, k, mix(S.PANEL, SIG, 0.5), upto=prog(T, 0.3, 2.0), width=4)
    n = 40
    ks = prog(T, 2.2, 5.0)
    ym = (box[1] + box[3]) / 2
    vals = []
    for i in range(n):
        v = drum(i / (n - 1))
        vals.append(v)
        if i / n > ks: continue
        x = box[0] + (box[2] - box[0]) * i / (n - 1)
        y = ym - (box[3] - box[1]) / 2 * v
        S.line(d, [(x, ym), (x, y)], SIG, 4, k)
        dot(d, (x, y), 8, SIG, k)
    kl = kin(T, 5.2)
    panel(d, (1230, 250, 1810, 860), "THE FILE", S.DIM, kl, 28)
    for q in range(8):
        i = 4 + q * 2
        kk = kin(T, 5.4 + q * 0.25)
        S.text(d, (1300, 330 + q * 52), f"{int(round(vals[i] * 20000)):>7,}", 34, S.TXT, "Bold", "la", mono=True, k=kk)
    S.pill(d, (1520, 790), "example values", 24, S.DIM, kin(T, 6.0))
    S.pill(d, (650, 800), "often 44,100 or 48,000 samples per second", 26, S.HILITE, kin(T, 7.0))

# ---------- STEP 2: VOLTAGE ----------
def s_dac(d, t, dur):
    S.chrome(d, step_title(2, "VOLTAGE"), "Numbers become a voltage", "A D A C turns each number into a voltage. A filter smooths the steps into a wave.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    # numbers in
    for q in range(5):
        kk = kin(T, 0.4 + q * 0.2)
        v = drum(0.1 + q * 0.05)
        S.text(d, (150, 360 + q * 70), f"{int(round(v * 20000)):>7,}", 32, S.TXT, "Bold", "la", mono=True, k=kk)
    S.arrow(d, (330, 520), (420, 520), S.LINE, 6, kin(T, 1.4))
    S.chip(d, 440, 440, 260, 160, "DAC", "digital to analog", S.EXTRA, kin(T, 1.6))
    S.arrow(d, (720, 520), (800, 520), S.LINE, 6, kin(T, 2.4))
    kp = kin(T, 2.6)
    panel(d, (820, 260, 1800, 860), "", S.DIM, kp)
    box = (870, 300, 1760, 820)
    n = 40
    ym = (box[1] + box[3]) / 2
    stair = []
    for i in range(n):
        v = drum(i / n)
        x0 = box[0] + (box[2] - box[0]) * i / n
        x1 = box[0] + (box[2] - box[0]) * (i + 1) / n
        y = ym - (box[3] - box[1]) / 2 * v
        stair += [(x0, y), (x1, y)]
    S.line(d, [(box[0], ym), (box[2], ym)], mix(S.PANEL, S.LINE, 0.35), 3, kp)
    S.line(d, grow(stair, prog(T, 2.8, 5.0)), mix(S.PANEL, S.EXTRA, 0.75), 5, kp)
    S.pill(d, (1100, 300), "steps", 26, S.EXTRA, kin(T, 3.2))
    ks = kin(T, 5.6)
    plot(d, box, lambda v: drum(v), ks, SIG, upto=prog(T, 5.6, 7.6), width=7, axis=False)
    S.pill(d, (1560, 300), "smoothed", 26, SIG, kin(T, 6.4))

def s_amp(d, t, dur):
    S.chrome(d, step_title(2, "VOLTAGE"), "Too weak to push", "An amplifier makes a bigger copy, with much more current behind it. The volume knob sets how big.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    vol = 0.45 + 0.4 * prog(T, 6.0, 7.5)
    panel(d, (110, 300, 560, 720), "IN: SMALL", S.DIM, k, 28)
    plot(d, (140, 440, 530, 640), lambda v: 0.18 * math.sin(2 * math.pi * 2 * v - t * 3), k, SIG, width=5)
    S.arrow(d, (580, 510), (680, 510), S.LINE, 6, kin(T, 1.0))
    amp_tri(d, (800, 510), 110, kin(T, 1.2))
    S.arrow(d, (930, 510), (1030, 510), S.LINE, 6, kin(T, 2.0))
    kb = kin(T, 2.2)
    panel(d, (1050, 260, 1800, 760), "OUT: BIG", S.DIM, kb, 28)
    plot(d, (1080, 320, 1770, 720), lambda v: vol * math.sin(2 * math.pi * 2 * v - t * 3), kb, SIG, width=8)
    # volume knob
    kk = kin(T, 5.4)
    c = (800, 760)
    S.circle(d, c, 58, STEEL, None, k=kk)
    a = math.radians(140 + 260 * (vol - 0.45) / 0.4 * 0.6 + 40)
    S.line(d, [c, (c[0] + 46 * math.cos(a), c[1] + 46 * math.sin(a))], S.PANEL, 8, kk)
    S.text(d, (900, 760), "volume", 30, S.DIM, "Bold", "lm", k=kk)
    S.pill(d, (1420, 810), "speaker: about 4 to 8 ohms", 28, S.HILITE, kin(T, 8.0))

def s_classd(d, t, dur):
    S.chrome(d, step_title(2, "VOLTAGE"), "A clever amplifier: class D", "Switch fully on and off, very fast. Pulse widths follow the music; the speaker feels only the average.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    panel(d, (110, 250, 1810, 840), "", S.DIM, k)
    box = (170, 300, 1750, 780)
    x0, y0, x1, y1 = box
    hi_y, lo_y = y0 + 30, y1 - 30
    sig = lambda v: 0.75 * math.sin(2 * math.pi * 1.5 * v)
    n = 46
    kp = kin(T, 0.8)
    pts = []
    for i in range(int(n * prog(T, 0.8, 4.0))):
        a = x0 + (x1 - x0) * i / n
        b = x0 + (x1 - x0) * (i + 1) / n
        duty = 0.5 + 0.5 * sig((i + 0.5) / n)
        m = a + (b - a) * duty
        pts += [(a, lo_y), (a, hi_y), (m, hi_y), (m, lo_y), (b, lo_y)]
    if len(pts) > 1: S.line(d, pts, mix(S.PANEL, STEEL, 0.6), 3, kp)
    S.text(d, (x0 - 10, hi_y), "on", 26, S.DIM, "Bold", "rm", k=kp)
    S.text(d, (x0 - 10, lo_y), "off", 26, S.DIM, "Bold", "rm", k=kp)
    ka = kin(T, 4.4)
    plot(d, (x0, hi_y, x1, lo_y), sig, ka, SIG, upto=prog(T, 4.4, 6.4), width=8, axis=False)
    S.pill(d, (1460, 280), "average = the music", 28, SIG, kin(T, 6.0))
    S.pill(d, (560, 280), "like P W M, episode 6", 28, S.EXTRA, kin(T, 2.0))
    S.pill(d, (W // 2, 810), "little power wasted: good for batteries", 28, OK, kin(T, 8.0))

# ---------- STEP 3: PUSH ----------
def s_anatomy(d, t, dur):
    S.chrome(d, step_title(3, "PUSH"), "A speaker, cut in half", "A magnet with a ring-shaped gap. A voice coil in the gap, glued to the cone. Two flexible rings hold it.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    labs = ("magnet", "pole piece", "gap", "voice coil", "cone", "dust cap", "surround", "spider")
    speaker_cut(d, 900, 565, 195, k, labels=labs, lab_k=prog(T, 1.2, 9.0), lsize=26)
    S.pill(d, (1620, 300), "cut-away, side view", 26, S.DIM, kin(T, 0.8))
    if T > 9.4:
        dxx = 5 * math.sin(t * 6)
        S.arrow(d, (1620, 780), (1760, 780), PUSH, 8, kin(T, 9.4))
        S.arrow(d, (1620, 780), (1480, 780), PUSH, 8, kin(T, 9.4))
        S.text(d, (1620, 730), "slides in and out", 28, S.TXT, "Bold", "mm", k=kin(T, 9.4))

def s_force(d, t, dur):
    S.chrome(d, step_title(3, "PUSH"), "Current + field = a push", "A wire carrying current in a magnetic field feels a push, at right angles to both. Reverse the current: reverse the push.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    flip = T > 6.0
    cur = (1 if not flip else -1) * (1 if T > 2.0 else 0)
    for q, (cx, rev) in enumerate(((520, False), (1360, True))):
        kk = kin(T, 0.3 if q == 0 else 6.0)
        if kk <= 0.01: continue
        panel(d, (cx - 380, 250, cx + 380, 860), "CURRENT OUT OF SCREEN" if not rev else "CURRENT REVERSED", S.DIM, kk, 26)
        S.box(d, (cx - 220, 320, cx + 220, 400), MAGNET, None, 14, 0, kk)
        S.text(d, (cx, 360), "N", 44, S.ON_ACCENT, "Bold", "mm", k=kk)
        S.box(d, (cx - 220, 720, cx + 220, 800), (90, 120, 200), None, 14, 0, kk)
        S.text(d, (cx, 760), "S", 44, S.ON_ACCENT, "Bold", "mm", k=kk)
        kf = kin(T, 1.0 if q == 0 else 6.4)
        for i in range(5):
            x = cx - 180 + i * 90
            if abs(x - cx) < 10: continue
            S.arrow(d, (x, 420), (x, 700), FIELD, 4, kf)
        S.text(d, (cx - 355, 560), "field", 28, FIELD, "Bold", "lm", k=kf)
        kc = kin(T, 2.0 if q == 0 else 6.8)
        dotx(d, (cx, 560), 44, COIL, kc, into=rev)
        kp = kin(T, 3.4 if q == 0 else 7.6)
        sgn = -1 if rev else 1
        wob = 8 * math.sin(t * 8) * kp
        S.arrow(d, (cx + sgn * 60, 560), (cx + sgn * 200 + wob * sgn, 560), PUSH, 12, kp)
        S.pill(d, (cx + sgn * 150, 640), "push", 28, PUSH, kp)
    S.pill(d, (1400, 215), "double the current: double the push", 28, S.HILITE, kin(T, 9.5))

def s_coil(d, t, dur):
    S.chrome(d, step_title(3, "PUSH"), "Why a coil, in a ring?", "The gap's field points across it, all the way round. Every turn of the coil gets pushed the same way.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    c = (560, 560)
    panel(d, (130, 250, 990, 860), "LOOKING INTO THE GAP", S.DIM, k, 26)
    S.circle(d, c, 260, STEEL, None, k=k)
    S.circle(d, c, 205, S.PANEL, None, k=k, shadow=False)
    S.circle(d, c, 150, STEEL, None, k=k, shadow=False)
    S.text(d, c, "pole", 32, S.ON_ACCENT, "Bold", "mm", k=k)
    kf = kin(T, 1.4)
    for q in range(12):
        a = q * math.pi / 6
        S.arrow(d, (c[0] + 152 * math.cos(a), c[1] + 152 * math.sin(a)), (c[0] + 200 * math.cos(a), c[1] + 200 * math.sin(a)), FIELD, 4, kf)
    kc = kin(T, 3.0)
    S.circle(d, c, 178, None, COIL, 12, k=kc, shadow=False)
    if kc > 0.01:
        ph = t * 1.4
        for q in range(4):
            a = ph + q * math.pi / 2
            p = (c[0] + 178 * math.cos(a), c[1] + 178 * math.sin(a))
            tg = (-math.sin(a), math.cos(a))  # clockwise on screen (y down)
            S.arrow(d, (p[0] - tg[0] * 22, p[1] - tg[1] * 22), (p[0] + tg[0] * 26, p[1] + tg[1] * 26), S.TXT, 5, kc)
    items = [("Field: across the gap", "pointing outwards, all the way round", FIELD), ("Current: round the coil", "every turn crosses the field", COIL),
             ("Push: along the axis", "here, out of the screen, towards you", PUSH)]
    for q, (a, b, col) in enumerate(items):
        st = 1.6 + q * 2.4
        kk = kin(T, st)
        if kk <= 0.01: continue
        card(d, 1040, 270 + q * 165 + drop(T, st, 30), 780, 140, a, b, col, kk, 40, 28)
    if T > 8.6:
        dotx(d, (1430, 820), 34, PUSH, kin(T, 8.6))
        S.text(d, (1480, 820), "more turns, more push", 30, S.TXT, "Bold", "lm", k=kin(T, 8.6))

def s_follow(d, t, dur):
    S.chrome(d, step_title(3, "PUSH"), "The cone follows the signal", "Voltage up: the cone moves out. Voltage down: it moves in. The cone traces the drum hit, in motion.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    panel(d, (110, 250, 900, 860), "THE SIGNAL", S.DIM, k, 28)
    box = (150, 330, 870, 800)
    plot(d, box, drum, k, SIG, width=6)
    u = ((T - 2.0) / 7.5) % 1 if T > 2.0 else 0
    v = drum(u)
    x = box[0] + (box[2] - box[0]) * u
    ym = (box[1] + box[3]) / 2
    if T > 2.0:
        S.line(d, [(x, box[1]), (x, box[3])], S.HILITE, 3, k)
        dot(d, (x, ym - (box[3] - box[1]) / 2 * v), 12, S.HILITE, k)
    ks = kin(T, 1.0)
    speaker_cut(d, 1330, 540, 200, ks, dx=12 * v, cur=v * 2 if abs(v) > 0.05 else 0)
    S.line(d, [(1462, 300), (1462, 780)], S.DIM, 2, ks)
    if abs(v) > 0.08:
        lab = "out" if v > 0 else "in"
        S.pill(d, (1120, 830), f"cone moves {lab}", 28, PUSH, ks)
    S.pill(d, (1560, 830), "at normal volume: a tiny distance", 26, S.DIM, kin(T, 9.0))

def s_spring(d, t, dur):
    S.chrome(d, step_title(3, "PUSH"), "Springs bring it back", "The surround and spider act like springs. No current: the coil sits back in the middle of the gap.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    # push out, then release and settle with a damped wobble
    if T < 3.0: dx = 12 * prog(T, 1.0, 2.6)
    else:
        v = T - 3.0
        dx = 12 * math.exp(-v * 1.1) * math.cos(v * 6)
    speaker_cut(d, 760, 560, 185, k, dx=dx, labels=("surround", "spider"), lab_k=prog(T, 0.6, 2.0), cur=1 if T < 3.0 and T > 1.0 else 0, lsize=28)
    S.pill(d, (380, 840), "current on" if T < 3.0 else "current off", 28, COIL if T < 3.0 else S.DIM, kin(T, 1.0))
    items = [("Like springs", "they pull the cone back to centre", SOFT), ("Keep it centred", "the coil never scrapes the magnet", COIL),
             ("Ready again", "up to thousands of times a second", OK)]
    for q, (a, b, col) in enumerate(items):
        st = 3.4 + q * 2.0
        kk = kin(T, st)
        if kk <= 0.01: continue
        card(d, 1180, 280 + q * 170 + drop(T, st, 30), 640, 140, a, b, col, kk, 40, 28)

# ---------- STEP 4: AIR ----------
def s_push(d, t, dur):
    S.chrome(d, step_title(4, "AIR"), "The cone pushes the air", "Forward squeezes the air, back stretches it. Each squeeze passes from molecule to molecule, at about 340 m/s.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    f = 0.9
    ph = 2 * math.pi * f * t
    a = prog(T, 0.8, 1.8)
    dx = 10 * math.sin(ph) * a
    r = speaker_cut(d, 300, 560, 170, k, dx=dx)
    x0 = 430
    lam = 380
    disp = lambda x: (14 * math.sin(ph - 2 * math.pi * (x - x0) / lam) * a) if x > x0 else 0
    air_dots(d, (x0, 300, 1780, 820), disp, kin(T, 0.6))
    if T > 3.0:
        # follow one molecule: it only jiggles in place
        mx = 1100
        S.circle(d, (mx + disp(mx), 560), 14, S.HILITE, None, k=kin(T, 3.0), shadow=False)
        S.pill(d, (mx, 870), "this molecule just jiggles in place", 26, S.HILITE, kin(T, 3.4))
    S.arrow(d, (1500, 270), (1760, 270), AIR, 6, kin(T, 6.0))
    S.text(d, (1480, 270), "the wave travels", 28, AIR, "Bold", "rm", k=kin(T, 6.0))

def s_pitch(d, t, dur):
    S.chrome(d, step_title(4, "AIR"), "How fast = pitch, how far = loud", "100 times a second is a low hum; 10,000 is a high hiss. Young ears hear roughly 20 to 20,000.", t, dur)
    T = tl(t, dur)
    rows = [("100 Hz", "low hum", 2, 0.5, AIR), ("10,000 Hz", "high hiss", 26, 0.5, S.HILITE), ("louder", "same pitch, bigger moves", 2, 0.95, PUSH)]
    for q, (a, b, cyc, amp, col) in enumerate(rows):
        st = 0.4 + q * 2.8
        kk = kin(T, st)
        if kk <= 0.01: continue
        y = 270 + q * 195 + drop(T, st, 30)
        S.box(d, (110, y, 1810, y + 175), S.PANEL, None, 22, 0, kk)
        S.text(d, (150, y + 62), a, 44, S.TXT, "Bold", "lm", k=kk)
        S.text(d, (150, y + 120), b, 30, S.DIM, "SemiBold", "lm", k=kk)
        plot(d, (540, y + 20, 1780, y + 155), lambda v, c=cyc, am=amp: am * math.sin(2 * math.pi * c * v - t * 2), kk, col, width=5, n=600)

def s_wavelength(d, t, dur):
    S.chrome(d, step_title(4, "AIR"), "Waves come in very different sizes", "At 100 Hz, one wave is over three metres long. At 10,000 Hz, it's about three centimetres.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    panel(d, (110, 250, 1810, 560), "100 Hz: about 3.4 m", S.DIM, k, 30)
    plot(d, (160, 330, 1760, 530), lambda v: 0.8 * math.sin(2 * math.pi * v), k, AIR, upto=prog(T, 0.5, 2.5), width=7)
    kb = kin(T, 4.0)
    panel(d, (110, 600, 1810, 870), "10,000 Hz: about 3.4 cm", S.DIM, kb, 30)
    plot(d, (160, 690, 1760, 840), lambda v: 0.8 * math.sin(2 * math.pi * 100 * v), kb, S.HILITE, upto=prog(T, 4.2, 6.0), width=3, n=2400)
    S.pill(d, (1460, 640), "100 waves in the same length", 26, S.HILITE, kin(T, 6.4))
    S.pill(d, (1460, 290), "this size matters soon", 26, S.EXTRA, kin(T, 8.0))

# ---------- STEP 5: BOX ----------
def s_backwave(d, t, dur):
    S.chrome(d, step_title(5, "BOX"), "The back wave problem", "The back of the cone makes sound too, upside down. Long bass waves wrap round the edge and cancel the front.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    c = (900, 560)
    dx = 8 * math.sin(t * 5)
    speaker_cut(d, c[0], c[1], 160, k, dx=dx)
    ka = kin(T, 1.4)
    for q in range(3):
        u = (t * 0.35 + q / 3) % 1
        waves_arcs(d, (c[0] + 110, c[1]), [60 + u * 420], -0.9, 0.9, AIR, ka * (1 - u) ** 0.7, 7)
        waves_arcs(d, (c[0] - 250, c[1]), [60 + u * 420], math.pi - 0.9, math.pi + 0.9, S.BAD, ka * (1 - u) ** 0.7, 7)
    S.pill(d, (1480, 300), "front: squeeze +", 30, AIR, ka)
    S.pill(d, (330, 300), "back: stretch −", 30, S.BAD, ka)
    kw = kin(T, 4.0)
    for sg in (-1, 1):
        pts = [(c[0] - 250 + 400 * math.cos(a), c[1] + sg * 280 * math.sin(a)) for a in np.linspace(math.pi * 0.55, math.pi * 0.05, 20)]
        S.line(d, grow(pts, prog(T, 4.0, 6.0)), S.BAD, 6, kw)
    if T > 6.2:
        stamp(d, (1380, 800), "BASS CANCELS", S.BAD, 44, -5, kin(T, 6.2), popk(T, 6.2))
        S.pill(d, (520, 820), "a bare speaker sounds thin", 28, S.DIM, kin(T, 7.4))

def box_driver(d, x, y, w, h, k, port=False, wob=0.0, inner=0.0):
    """Speaker box seen in cross-section from above: driver on the front (right) face."""
    S.box(d, (x, y, x + w, y + h), (176, 128, 86), None, 16, 0, k)
    S.box(d, (x + 22, y + 22, x + w - 22, y + h - 22), mix(S.PANEL, (176, 128, 86), 0.15), None, 10, 0, k, shadow=False)
    speaker_cut(d, x + w - 60, y + h * 0.42, 95, k, dx=wob)
    if inner > 0:
        for q in range(3):
            u = (inner + q / 3) % 1
            waves_arcs(d, (x + w - 200, y + h * 0.42), [30 + u * 140], math.pi - 0.8, math.pi + 0.8, S.BAD, k * (1 - u), 5)
    if port:
        py = y + h * 0.8
        S.box(d, (x + w - 200, py - 26, x + w + 4, py + 26), (120, 86, 58), None, 8, 0, k, shadow=False)
        S.box(d, (x + w - 196, py - 18, x + w + 4, py + 18), mix(S.PANEL, (176, 128, 86), 0.15), None, 6, 0, k, shadow=False)
        return (x + w + 4, py)
    return None

def s_box(d, t, dur):
    S.chrome(d, step_title(5, "BOX"), "Put it in a box", "A sealed box traps the back wave. A ported box adds a tuned tube that reinforces the deep bass.", t, dur)
    T = tl(t, dur)
    for q, (title, port, col) in enumerate((("SEALED", False, AIR), ("PORTED", True, S.HILITE))):
        st = 0.4 + q * 4.0
        kk = kin(T, st)
        if kk <= 0.01: continue
        x0 = 130 + q * 860
        panel(d, (x0, 250, x0 + 800, 860), title, col, kk, 30)
        wob = 6 * math.sin(t * 5)
        p = box_driver(d, x0 + 60, 340, 520, 420, kk, port=port, wob=wob, inner=t * 0.4)
        for r in range(3):
            u = (t * 0.4 + r / 3) % 1
            waves_arcs(d, (x0 + 640, 340 + 420 * 0.42), [30 + u * 120], -0.8, 0.8, AIR, kk * (1 - u), 5)
        if p:
            for r in range(2):
                u = (t * 0.4 + r / 2) % 1
                waves_arcs(d, p, [20 + u * 110], -0.7, 0.7, S.HILITE, kk * (1 - u), 5)
            S.pill(d, (x0 + 400, 805), "port: the round hole", 26, S.HILITE, kin(T, st + 1.6))
        else:
            S.pill(d, (x0 + 400, 805), "back wave stays inside", 26, S.BAD, kin(T, st + 1.6))

def s_sizes(d, t, dur):
    S.chrome(d, step_title(5, "BOX"), "Woofer and tweeter", "Deep bass needs lots of air moved: a big cone. Highs need fast moves: a small, light one.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    S.box(d, (560, 250, 1360, 870), (176, 128, 86), None, 26, 0, k)
    kt = kin(T, 3.8)
    speaker_front(d, (960, 370), 85, kt, wob=math.sin(t * 40))
    speaker_front(d, (960, 650), 200, k, wob=math.sin(t * 5))
    if kt > 0.01:
        for q in range(4):
            u = (t * 1.6 + q / 4) % 1
            waves_arcs(d, (960, 370), [100 + u * 60], -0.5, 0.5, S.HILITE, kt * (1 - u), 3)
    items = [("Woofer", "big cone, lots of air: the lows", AIR), ("But heavy", "too slow for high notes", S.BAD)]
    for q, (a, b, col) in enumerate(items):
        st = 1.0 + q * 1.4
        kk = kin(T, st)
        if kk <= 0.01: continue
        card(d, 110, 470 + q * 170 + drop(T, st, 30), 420, 150, a, b, col, kk, 40, 24)
    items = [("Tweeter", "small and light: the highs", S.HILITE), ("Split the job", "each does what it's good at", OK)]
    for q, (a, b, col) in enumerate(items):
        st = 4.2 + q * 1.6
        kk = kin(T, st)
        if kk <= 0.01: continue
        card(d, 1390, 280 + q * 170 + drop(T, st, 30), 430, 150, a, b, col, kk, 40, 24)

def s_crossover(d, t, dur):
    S.chrome(d, step_title(5, "BOX"), "The crossover", "An inductor passes lows and resists highs: it feeds the woofer. A capacitor does the opposite, for the tweeter.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    mixw = lambda v: 0.55 * math.sin(2 * math.pi * 2 * v - t * 2) + 0.3 * math.sin(2 * math.pi * 22 * v - t * 6)
    panel(d, (110, 410, 560, 700), "FROM THE AMP", S.DIM, k, 26)
    plot(d, (140, 480, 530, 670), mixw, k, SIG, width=4, n=500)
    kl = kin(T, 1.4)
    S.line(d, [(560, 555), (640, 555), (640, 380), (760, 380)], S.LINE, 6, kl)
    S.line(d, [(640, 555), (640, 740), (760, 740)], S.LINE, 6, kin(T, 4.6))
    # inductor (coil symbol)
    pts = []
    for i in range(80):
        v = i / 79
        pts.append((770 + v * 200, 380 - 30 * abs(math.sin(v * 4 * math.pi))))
    S.line(d, pts, COIL, 6, kl)
    S.text(d, (870, 450), "inductor (a coil)", 28, COIL, "Bold", "mm", k=kl)
    S.line(d, [(980, 380), (1060, 380)], S.LINE, 6, kl)
    kw = kin(T, 2.4)
    plot(d, (1060, 300, 1400, 460), lambda v: 0.55 * math.sin(2 * math.pi * 2 * v - t * 2), kw, AIR, width=5)
    speaker_front(d, (1600, 380), 120, kw, wob=math.sin(t * 5))
    S.text(d, (1600, 530), "woofer: lows", 30, AIR, "Bold", "mm", k=kw)
    # capacitor
    kc = kin(T, 4.6)
    S.line(d, [(760, 740), (850, 740)], S.LINE, 6, kc)
    S.line(d, [(850, 690), (850, 790)], S.EXTRA, 9, kc)
    S.line(d, [(880, 690), (880, 790)], S.EXTRA, 9, kc)
    S.line(d, [(880, 740), (1060, 740)], S.LINE, 6, kc)
    S.text(d, (865, 830), "capacitor", 28, S.EXTRA, "Bold", "mm", k=kc)
    kt = kin(T, 5.6)
    plot(d, (1060, 680, 1400, 800), lambda v: 0.4 * math.sin(2 * math.pi * 22 * v - t * 6), kt, S.HILITE, width=3, n=500)
    speaker_front(d, (1600, 740), 75, kt, wob=math.sin(t * 40))
    S.text(d, (1600, 845), "tweeter: highs", 30, S.HILITE, "Bold", "mm", k=kt)

def s_heat(d, t, dur):
    S.chrome(d, step_title(5, "BOX"), "Mostly, it makes heat", "Typically only about one percent of the power, or less, comes out as sound. Most of the rest warms the coil.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    panel(d, (110, 250, 1100, 860), "WHERE THE POWER GOES", S.DIM, k, 28)
    S.pill(d, (900, 290), "example", 24, S.DIM, k)
    S.text(d, (160, 380), "power in", 34, S.TXT, "Bold", "lm", k=k)
    S.box(d, (160, 420, 1050, 490), SIG, None, 16, 0, k)
    S.text(d, (605, 455), "100 %", 34, S.ON_ACCENT, "Bold", "mm", k=k)
    kh = kin(T, 2.0)
    S.text(d, (160, 570), "heat in the coil", 34, S.TXT, "Bold", "lm", k=kh)
    S.box(d, (160, 610, 160 + 881 * prog(T, 2.0, 3.6), 680), HEAT, None, 16, 0, kh)
    S.text(d, (600, 645), "about 99 %", 34, S.ON_ACCENT, "Bold", "mm", k=kin(T, 3.4))
    ks = kin(T, 4.0)
    S.text(d, (160, 760), "sound", 34, S.TXT, "Bold", "lm", k=ks)
    S.box(d, (160, 790, 172, 840), AIR, None, 4, 0, ks)
    S.text(d, (200, 815), "about 1 % or less", 34, AIR, "Bold", "lm", k=ks)
    speaker_cut(d, 1450, 520, 170, kin(T, 1.0), glow=prog(T, 2.0, 4.0) * (0.7 + 0.3 * math.sin(t * 6)))
    S.pill(d, (1450, 820), "too much power: the coil can overheat", 26, HEAT, kin(T, 7.0))

# ---------- STEP 6: EAR ----------
def s_ear(d, t, dur):
    S.chrome(d, step_title(6, "EAR"), "Back into a signal", "The eardrum vibrates. Three tiny bones pass it on to the cochlea, where hair cells turn it into nerve signals.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    ka = kin(T, 0.8)
    for q in range(3):
        u = (t * 0.5 + q / 3) % 1
        waves_arcs(d, (140, 560), [40 + u * 200], -0.5, 0.5, AIR, ka * (1 - u), 6)
    vib = 6 * math.sin(t * 9) * prog(T, 1.5, 2.2)
    r = ear(d, 470, 560, 200, k, drum_dx=vib / 3, glow=prog(T, 6.5, 7.5))
    if not r: return
    labs = [("eardrum", r["drum"], (r["drum"][0], 300), S.HILITE, 2.0), ("three tiny bones", (r["drum"][0] + 120, 520), (1300, 300), (200, 190, 170), 3.6),
            ("cochlea", r["cochlea"], (1500, 760), S.EXTRA, 5.0), ("to the brain", r["nerve"], (1620, 400), OK, 7.0)]
    for name, p, tp, col, st in labs:
        kk = kin(T, st)
        if kk <= 0.01: continue
        S.line(d, [p, tp], S.LINE, 3, kk)
        S.pill(d, tp, name, 28, col, kk)
    S.pill(d, (1150, 850), "high pitches near the start, low near the tip", 26, S.DIM, kin(T, 6.0))

def s_mic(d, t, dur):
    S.chrome(d, "STEP 6 · EAR", "Now run it backwards", "Sound moves the cone, the coil moves through the field, and that makes a voltage: a dynamic microphone.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    ka = kin(T, 0.8)
    for q in range(3):
        u = (t * 0.5 + q / 3) % 1
        waves_arcs(d, (1480, 560), [40 + u * 220], math.pi - 0.6, math.pi + 0.6, AIR, ka * (1 - u), 6)
    dx = 8 * math.sin(t * 5) * prog(T, 1.5, 2.5)
    speaker_cut(d, 900, 560, 210, k, dx=dx, cur=math.cos(t * 5) * prog(T, 3.0, 3.6))
    S.arrow(d, (1300, 300), (1130, 300), AIR, 6, kin(T, 1.5))
    S.text(d, (1310, 300), "sound in", 30, AIR, "Bold", "lm", k=kin(T, 1.5))
    kp = kin(T, 3.6)
    panel(d, (110, 300, 520, 640), "VOLTAGE OUT", S.DIM, kp, 26)
    plot(d, (140, 380, 490, 610), lambda v: 0.6 * math.sin(2 * math.pi * 2 * v - t * 5), kp, SIG, width=5)
    S.line(d, [(520, 470), (620, 470), (640, 520)], SIG, 5, kp)
    S.pill(d, (900, 840), "same parts, used the other way round", 28, S.HILITE, kin(T, 6.5))

def s_recap(d, t, dur):
    S.chrome(d, "RECAP", "From numbers to your ear", "Numbers. Voltage. Push. Air. Box. Ear.", t, dur)
    T = tl(t, dur)
    cards = [("1", "Numbers", "a pressure wave, sampled", SIG), ("2", "Voltage", "D A C, then amplifier", S.EXTRA),
             ("3", "Push", "current in a field: force", COIL), ("4", "Air", "squeeze and stretch", AIR),
             ("5", "Box", "stop the back wave, split the job", STEEL), ("6", "Ear", "eardrum, bones, cochlea", OK)]
    for q, (n, a, b, c) in enumerate(cards):
        st = 0.4 + q * 1.1
        k = kin(T, st)
        if k <= 0.01: continue
        col, row = q % 3, q // 3
        x, y = 150 + col * 550, 270 + row * 270 + drop(T, st, 50)
        S.box(d, (x, y, x + 510, y + 230), S.PANEL, None, 24, 0, k)
        S.circle(d, (x + 70, y + 70), 40 * max(0.01, popk(T, st + 0.1)), c, None, k=k)
        S.text(d, (x + 70, y + 70), n, 38, S.ON_ACCENT, "Bold", "mm", k=k)
        S.text(d, (x + 125, y + 70), a, 42, S.TXT, "Bold", "lm", k=k)
        S.text(d, (x + 40, y + 165), b, 30, S.DIM, "SemiBold", "lm", k=k)

def heat_pump(d, c, s, k, t=0.0):
    x, y = c
    S.box(d, (x - s, y - s * 0.3, x - s * 0.05, y + s * 0.6), mix(S.PANEL, S.BLUE, 0.15), None, 18, 0, k)
    S.circle(d, (x - s * 0.52, y + s * 0.15), s * 0.3, STEEL, None, k=k, shadow=False)
    for q in range(3):
        a = t * 6 + q * 2 * math.pi / 3
        S.line(d, [(x - s * 0.52, y + s * 0.15), (x - s * 0.52 + s * 0.26 * math.cos(a), y + s * 0.15 + s * 0.26 * math.sin(a))], S.PANEL, 8, k)
    poly(d, [(x + s * 0.15, y - s * 0.1), (x + s * 0.6, y - s * 0.55), (x + s * 1.05, y - s * 0.1), (x + s * 1.05, y + s * 0.6), (x + s * 0.15, y + s * 0.6)], S.HILITE, k)
    S.arrow(d, (x - s * 0.05, y + s * 0.15), (x + s * 0.3, y + s * 0.15), S.BAD, 8, k)

def s_end(d, t, dur):
    T = tl(t, dur)
    k = kin(T, 0.3, 0.6)
    S.pill(d, (W // 2, 230 + drop(T, 0.3, 30)), "NEXT EPISODE", 30, S.ACCENT, k)
    S.text(d, (W // 2, 330), "How does a heat pump move heat", 56, S.TXT, "Bold", "mm", k=kin(T, 0.8, 0.6))
    S.text(d, (W // 2, 400), "from cold air into a warm house?", 44, S.DIM, "Bold", "mm", k=kin(T, 0.8, 0.6))
    heat_pump(d, (940, 660), 190, kin(T, 1.8), t)
    S.text(d, (W // 2, 930), "Subscribe so you don't miss it", 40, S.TXT, "SemiBold", "mm", k=kin(T, 3.0))

SCENES = [("01_hook", s_hook, 12), ("02_route", s_route, 12),
          ("03_sound", s_sound, 12), ("04_samples", s_samples, 12),
          ("05_dac", s_dac, 12), ("06_amp", s_amp, 12), ("07_classd", s_classd, 12),
          ("08_anatomy", s_anatomy, 12), ("09_force", s_force, 12), ("10_coil", s_coil, 12),
          ("11_follow", s_follow, 12), ("12_spring", s_spring, 12),
          ("13_push", s_push, 12), ("14_pitch", s_pitch, 12), ("15_wavelength", s_wavelength, 12),
          ("16_backwave", s_backwave, 12), ("17_box", s_box, 12), ("18_sizes", s_sizes, 12),
          ("19_crossover", s_crossover, 12), ("20_heat", s_heat, 12),
          ("21_ear", s_ear, 12), ("22_mic", s_mic, 12), ("23_recap", s_recap, 12), ("24_end", s_end, 8)]

NARRATION = {
 "01_hook": "Every song you've ever heard from a speaker came out of a surprisingly simple machine: a coil of wire, a magnet, and a paper cone. Really, it's a motor, one that pushes the air back and forth, up to thousands of times a second. So what happens when you hit play? Let's follow one drum hit, all the way from your phone to your ear.",
 "02_route": "Here's the journey. The drum hit starts life as a list of numbers. Those numbers become a voltage, and an amplifier makes it stronger. That current pushes a cone. The cone pushes the air. The box around the speaker shapes the sound. And finally, your ear turns it back into a signal. Six stops. Let's go!",
 "03_sound": "Step one: numbers. But first, what is sound? It's a wave of pressure. The air gets squeezed together a little, then stretched apart, over and over, and that pattern travels outwards. The changes are tiny. Even ordinary conversation changes the air pressure by less than a millionth. Your ears are amazingly sensitive.",
 "04_samples": "So how do you store a wave? You measure its height, very often. Music files commonly use forty four thousand, one hundred, or forty eight thousand measurements every second. Each one is called a sample, and each sample is just a number. Even a compressed song gets decoded back into samples like these before it plays.",
 "05_dac": "Step two: voltage. A chip called a digital to analog converter, or D A C, turns each number into a voltage, one after another, right on time. That gives a staircase. Then a filter smooths away the steps, leaving a voltage that rises and falls just like the original wave.",
 "06_amp": "But that signal is far too weak to move a speaker. So an amplifier makes a bigger copy of it, with much more current behind it. Turn up the volume, and the copy gets bigger still. A typical home speaker has an impedance, a kind of resistance to the signal, of roughly four to eight ohms.",
 "07_classd": "Many modern amplifiers, including the ones in phones, use a neat trick. They're called class D. They switch fully on and fully off, very fast, just like the P W M from episode six. The width of each pulse follows the music, and the speaker only responds to the smoothed out average. Switching wastes very little power, which is great for batteries.",
 "08_anatomy": "Step three: the push. Here's a speaker, cut in half. At the back is a strong permanent magnet, with steel parts that guide its field into a narrow, ring shaped gap. A coil of fine wire, called the voice coil, sits in that gap, and it's glued to the cone. Two flexible rings, the surround and the spider, hold the cone in place, but let it slide in and out.",
 "09_force": "Now the key idea. Put a wire in a magnetic field, send a current through it, and the wire feels a push. The push is at right angles to both the field and the current. Reverse the current, and the push reverses too. And double the current, and you double the push.",
 "10_coil": "Inside the speaker, the gap's field points straight across it, outwards, all the way around the ring. The voice coil wraps around that same ring, so the current in every turn crosses the field in the same way. Every turn gets pushed in the same direction, straight along the speaker's axis. Many turns add up to a strong push, and the coil drags the cone along with it.",
 "11_follow": "Because the push follows the current, the cone follows the signal. When the voltage swings positive, the cone moves out. When it swings negative, the cone moves in. So the cone traces out the drum hit, in motion. At normal listening volume, it's only moving a tiny distance.",
 "12_spring": "So what brings the cone back? The surround and the spider act like springs. When the current stops, they pull the coil back to the middle of the gap, centred and ready. They also keep the coil from scraping against the magnet, as it moves back and forth, up to thousands of times a second.",
 "13_push": "Step four: the air. As the cone moves forward, it squeezes the air in front of it. As it moves back, it stretches it. Each squeeze is passed along, from air molecules to their neighbours, travelling at about three hundred and forty metres a second. But watch one molecule. It doesn't fly across the room. It just jiggles in place, and passes the wave on.",
 "14_pitch": "How fast the cone moves sets the pitch. A hundred times a second is a low hum. Ten thousand times a second is a high hiss. Young ears hear roughly twenty to twenty thousand cycles a second, and the top end drops as we get older. And how far the cone moves sets the loudness. Same pitch, bigger moves, louder sound.",
 "15_wavelength": "Those waves come in very different sizes. At a hundred hertz, one wavelength is over three metres long, taller than a person. At ten thousand hertz, it's only about three centimetres. That's a hundred times shorter. Keep that size difference in mind, because it matters a lot in a moment.",
 "16_backwave": "Step five: the box. Here's a problem. The back of the cone makes sound too, but it's upside down. When the front squeezes the air, the back stretches it. For low notes, with their long waves, the back wave simply wraps around the edge, and cancels the front wave. That's why a bare speaker sounds thin, with hardly any bass.",
 "17_box": "The fix is to put the speaker in a box. A sealed box traps the back wave, so it can't reach the front and cancel it. A ported box adds a tube, tuned so the air moving in the port reinforces the deep bass instead. That's the round hole you see on the front or back of many speakers.",
 "18_sizes": "Remember those wave sizes? Moving lots of air for deep bass needs a big cone. But a big cone is heavy, and it can't change direction fast enough for high notes. So many speakers split the job. A big woofer handles the lows, and a small, light tweeter handles the highs.",
 "19_crossover": "A circuit called a crossover decides who gets what. A coil of wire, an inductor, lets low frequencies through easily, but resists high ones. So it feeds the woofer. A capacitor does the opposite. It blocks the lows and lets the highs through, to the tweeter. Each driver only gets the notes it's good at.",
 "20_heat": "Here's a surprise. Speakers are very inefficient. Of the electrical power going in, typically about one percent or less comes out as sound. Most of the rest simply warms up the voice coil. That's one reason speakers come with a power rating. Feed them too much, and the coil can overheat.",
 "21_ear": "Step six: your ear. The sound wave reaches your eardrum, and makes it vibrate, like the cone, but in reverse. Three tiny bones pass the motion on to the cochlea, a fluid filled spiral. Hair cells along it respond to different pitches, high ones near the start and low ones near the tip, and turn the motion into nerve signals. Your brain hears: thump!",
 "22_mic": "And here's a neat twist. Run a speaker backwards, and it becomes a microphone. Sound pushes the cone, the coil moves through the magnetic field, and that generates a small voltage that follows the sound. That's exactly how a dynamic microphone works. The same coil, magnet, and cone, used the other way round.",
 "23_recap": "Let's recap! Sound is a pressure wave, stored as numbers. A D A C turns them into a voltage, and an amplifier boosts it. Current in the voice coil, inside the magnet's field, pushes the cone. The cone squeezes and stretches the air. The box and the crossover shape the sound. And your ear turns it back into a signal.",
 "24_end": "Next episode: how does a heat pump move heat from cold air into a warm house? Subscribe so you don't miss it!",
}
OUTPUT = "how_a_speaker_works_ep36_narrated.mp4"

def render(name, fn, dur): S.render_to("ep36", name, fn, dur)

if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(S.preview("ep36", SCENES))
