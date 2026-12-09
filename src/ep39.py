"""Tech 101, episode 39: How does your phone keep a call going as you move between cell towers? (cells, handover).
Style: paper. Format: myth-buster (nearest tower? who decides? does the switch cut the call?)."""
import math, sys
import numpy as np
from PIL import Image, ImageDraw
import style
from style import clamp, ease, prog, pop, grow, mix
from ep5 import stamp, tick_mark, cross_mark
from ep15 import dashed, dot, poly, panel
from ep24 import card
from ep36 import plot, waves_arcs

S = style.get("paper")
W, H, FPS = S.W, S.H, S.FPS
VOICE, SPEED, LANG = S.VOICE, S.SPEED, S.LANG

# one colour per idea, used the same way in every scene
MAST = (84, 88, 112)         # masts and antennas
OLD = S.ACCENT               # the old (serving) cell
NEW = S.HILITE               # the new (target) cell
THIRD = S.EXTRA              # a third cell / the core network
CORE = S.EXTRA
PHONE = S.BLUE               # the phone
OK, BAD = S.GOOD, S.BAD
ROAD = (150, 146, 160)
BLDG = (176, 160, 140)
CELLS = [OLD, NEW, THIRD]

# ---------------- timing helpers ----------------
BASE = 12.0
def tl(t, dur): return t * BASE / max(dur, 1e-6)
def kin(T, a, d=0.45): return prog(T, a, a + d)
def drop(T, a, dist=60): return (1 - pop(T, a, a + 0.6)) * dist
def popk(T, a, d=0.55): return pop(T, a, a + d)
def step_title(n, name): return f"STEP {n} · {name}"
def pastel(c, a=0.30, st=None): return mix((st or S).PANEL, c, a)

# ---------------- drawing helpers ----------------
def mast(d, x, y, h, k, col=MAST, st=None):
    """A lattice mast standing on (x, y) with three antenna panels at the top. Returns the antenna point."""
    st = st or S
    top = y - h
    if k <= 0.01: return (x, top + h * 0.06)
    w0, w1 = h * 0.15, h * 0.035
    lw = max(3, int(h * 0.025))
    st.line(d, [(x - w0, y), (x - w1, top)], col, lw, k)
    st.line(d, [(x + w0, y), (x + w1, top)], col, lw, k)
    zz = []
    for i in range(7):
        v = i / 6
        ww = w0 + (w1 - w0) * v
        zz.append((x - ww if i % 2 == 0 else x + ww, y - h * v))
    st.line(d, zz, col, max(2, int(h * 0.014)), k)
    for dx in (-1, 0, 1):
        px = x + dx * h * 0.085
        st.box(d, (px - h * 0.028, top - h * 0.03, px + h * 0.028, top + h * 0.15), mix(col, st.PANEL, 0.15), None,
               max(2, int(h * 0.012)), 0, k, shadow=False)
    return (x, top + h * 0.06)

def phone(d, c, s, k, bars=4, col=PHONE, st=None, call=False, t=0.0):
    """A phone seen from the front, s = height. Signal bars at the top of the screen."""
    st = st or S
    if k <= 0.01: return
    x, y = c
    st.box(d, (x - s * 0.29, y - s * 0.5, x + s * 0.29, y + s * 0.5), col, None, int(s * 0.09), 0, k)
    st.box(d, (x - s * 0.24, y - s * 0.42, x + s * 0.24, y + s * 0.40), st.PANEL, None, int(s * 0.04), 0, k, shadow=False)
    for i in range(4):
        bx = x - s * 0.19 + i * s * 0.07
        bh = s * (0.04 + 0.035 * i)
        cc = st.TXT if i < bars else mix(st.PANEL, st.DIM, 0.4)
        st.box(d, (bx, y - s * 0.30 - bh, bx + s * 0.045, y - s * 0.30), cc, None, 1, 0, k, shadow=False)
    if call:
        # a little call handset glyph and sound bars
        st.circle(d, (x, y + s * 0.05), s * 0.12, OK, None, k=k, shadow=False)
        for q in range(3):
            hh = s * (0.03 + 0.05 * abs(math.sin(t * 7 + q)))
            st.box(d, (x - s * 0.1 + q * s * 0.08, y + s * 0.27 - hh, x - s * 0.06 + q * s * 0.08, y + s * 0.27), st.DIM, None, 1, 0, k, shadow=False)

def car(d, x, yb, s, k, col=PHONE, st=None):
    """A side-view car whose wheels sit on y = yb. Returns the roof point."""
    st = st or S
    if k <= 0.01: return (x, yb - s)
    poly(d, [(x - s * 0.5, yb - s * 0.62), (x - s * 0.28, yb - s * 1.0), (x + s * 0.38, yb - s * 1.0), (x + s * 0.62, yb - s * 0.62)],
         mix(col, st.PANEL, 0.25), k, st=st)
    poly(d, [(x - s * 0.40, yb - s * 0.64), (x - s * 0.24, yb - s * 0.92), (x + s * 0.02, yb - s * 0.92), (x + s * 0.02, yb - s * 0.64)],
         mix(st.PANEL, st.BLUE, 0.15), k, shadow=False, st=st)
    poly(d, [(x + s * 0.08, yb - s * 0.64), (x + s * 0.08, yb - s * 0.92), (x + s * 0.34, yb - s * 0.92), (x + s * 0.50, yb - s * 0.64)],
         mix(st.PANEL, st.BLUE, 0.15), k, shadow=False, st=st)
    st.box(d, (x - s, yb - s * 0.66, x + s, yb - s * 0.2), col, None, int(s * 0.16), 0, k)
    for sg in (-1, 1):
        st.circle(d, (x + sg * s * 0.58, yb - s * 0.2), s * 0.2, st.TXT, None, k=k, shadow=False)
        st.circle(d, (x + sg * s * 0.58, yb - s * 0.2), s * 0.08, st.PANEL, None, k=k, shadow=False)
    return (x, yb - s * 1.0)

def building(d, xy, k, col=BLDG, st=None):
    st = st or S
    if k <= 0.01: return
    x0, y0, x1, y1 = xy
    st.box(d, xy, col, None, 6, 0, k)
    for yy in np.arange(y0 + 28, y1 - 40, 52):
        for xx in np.arange(x0 + 22, x1 - 30, 46):
            st.box(d, (xx, yy, xx + 24, yy + 30), mix(col, st.PANEL, 0.55), None, 3, 0, k, shadow=False)

def hex_pts(c, r): return [(c[0] + r * math.cos(math.radians(60 * i)), c[1] + r * math.sin(math.radians(60 * i))) for i in range(6)]

def hex_grid(x0, y0, cols, rows, r):
    """Flat-topped hexagons, odd columns shifted down. Returns [(col, row, cx, cy, colour_index)]."""
    out = []
    for q in range(cols):
        for j in range(rows):
            cx = x0 + q * 1.5 * r
            cy = y0 + j * math.sqrt(3) * r + (math.sqrt(3) / 2 * r if q % 2 else 0)
            ax_r = j - (q - (q & 1)) // 2
            out.append((q, j, cx, cy, (q - ax_r) % 3))
    return out

def hex_cell(d, c, r, fill, k, outline=None, width=4, st=None):
    st = st or S
    if k <= 0.01: return
    poly(d, hex_pts(c, r - 3), fill, k, shadow=False, st=st)
    st.line(d, hex_pts(c, r - 3), outline or mix(st.PANEL, st.LINE, 0.35), width, k, closed=True)

def mini_mast(d, c, s, k, col=MAST, st=None):
    """A tiny mast icon centred on c (for maps)."""
    st = st or S
    if k <= 0.01: return
    x, y = c
    st.line(d, [(x - s * 0.35, y + s * 0.5), (x, y - s * 0.5), (x + s * 0.35, y + s * 0.5)], col, max(3, int(s * 0.12)), k)
    dot(d, (x, y - s * 0.5), s * 0.16, col, k, st=st)

def claim(d, T, n, text, k0=0.3, st=None):
    """The myth, written on a card across the top."""
    st = st or S
    k = kin(T, k0)
    if k <= 0.01: return
    y = 250 + drop(T, k0, 40)
    st.box(d, (110, y, 1810, y + 140), st.PANEL, None, 28, 0, k)
    st.pill(d, (150, y + 70), f"MYTH {n}", 30, BAD, k, anchor="lm")
    st.text(d, (390, y + 70), f"“{text}”", 46, st.TXT, "Bold", "lm", k=k)

def link(d, a, b, col, k, ok=True, width=6, st=None):
    st = st or S
    if ok: st.line(d, [a, b], col, width, k)
    else: dashed(d, a, b, col, width, k, 18, st=st)

def verdict(d, T, word, col, items, sz=96):
    """Big tilted verdict tag on the left, three explanation cards on the right."""
    S.box(d, (110, 250, 860, 860), S.PANEL, None, 30, 0, kin(T, 0.2))
    S.text(d, (485, 330), "VERDICT", 34, S.DIM, "Bold", "mm", k=kin(T, 0.4))
    if T > 1.0:
        stamp(d, (485, 540), word, col, sz, -6, kin(T, 1.0), popk(T, 1.0))
    for q, (a, b, c) in enumerate(items):
        st = 2.4 + q * 1.8
        kk = kin(T, st)
        if kk <= 0.01: continue
        card(d, 920, 270 + q * 195 + drop(T, st, 30), 890, 165, a, b, c, kk, 42, 30)

# ================= scenes =================
TOWERS = [(330, OLD), (960, NEW), (1590, THIRD)]

def s_hook(d, t, dur):
    S.chrome(d, "", "Your call is jumping towers", "As you drive, your call is handed from cell to cell, and you never hear a thing.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.2)
    S.box(d, (80, 750, 1840, 820), mix(S.PANEL, ROAD, 0.55), None, 10, 0, k)
    for x in range(100, 1840, 120):
        S.box(d, (x, 781, x + 60, 789), S.PANEL, None, 3, 0, k, shadow=False)
    tops = []
    for q, (x, col) in enumerate(TOWERS):
        kk = kin(T, 0.4 + q * 0.4)
        tops.append(mast(d, x, 700, 300, kk))
    u = clamp((T - 1.6) / 9.6)
    cx = 150 + 1620 * u
    serving = 0 if cx < 700 else (1 if cx < 1330 else 2)
    for q, (x, col) in enumerate(TOWERS):
        kw = kin(T, 0.8 + q * 0.4) * (1.0 if q == serving else 0.35)
        for r in range(3):
            v = (t * 0.6 + r / 3) % 1
            waves_arcs(d, tops[q], [40 + v * 120], -math.pi * 0.95, -math.pi * 0.05, col, kw * (1 - v), 5)
    roof = car(d, cx, 776, 70, kin(T, 1.2))
    if T > 1.6:
        col = TOWERS[serving][1]
        S.line(d, [roof, tops[serving]], col, 6, kin(T, 1.6))
        S.pill(d, (cx, roof[1] - 40), "on a call", 26, PHONE, kin(T, 1.6))
    for q, bx in enumerate((700, 1330)):
        if cx > bx and cx < bx + 220:
            stamp(d, (bx + 60, 300), "HANDOVER!", TOWERS[q + 1][1], 40, -5, 1.0, popk((cx - bx) / 60, 0))

def s_cover(d, t, dur):
    S.chrome(d, "", "Three myths to test", "Nearest tower? Who decides? Does the switch cut your call? Let's check each one.", t, dur)
    T = tl(t, dur)
    items = [("1", "Your phone always uses the nearest tower", "the closest mast wins?"),
             ("2", "Your phone decides when to switch", "or does someone else?"),
             ("3", "Switching towers cuts your call for a moment", "a tiny silence?")]
    for q, (n, a, b) in enumerate(items):
        st = 0.6 + q * 2.0
        kk = kin(T, st)
        if kk <= 0.01: continue
        y = 260 + q * 180 + drop(T, st, 40)
        S.box(d, (230, y, 1690, y + 150), S.PANEL, None, 26, 0, kk)
        S.circle(d, (310, y + 75), 46 * max(0.01, popk(T, st + 0.1)), BAD, None, k=kk)
        S.text(d, (310, y + 75), n, 44, S.ON_ACCENT, "Bold", "mm", k=kk)
        S.text(d, (390, y + 56), a, 46, S.TXT, "Bold", "lm", k=kk)
        S.text(d, (390, y + 110), b, 30, S.DIM, "SemiBold", "lm", k=kk)
        S.text(d, (1600, y + 75), "?", 80, BAD, "Bold", "mm", k=kin(T, st + 0.5))
    S.pill(d, (W // 2, 832), "true or false?", 30, S.HILITE, kin(T, 7.0))

# ---------- STEP 1: CELLS ----------
def s_cells(d, t, dur):
    S.chrome(d, step_title(1, "CELLS"), "A patchwork of cells", "The land is split into areas called cells, each served by an antenna site. Hence: cellular.", t, dur)
    T = tl(t, dur)
    grid = hex_grid(210, 340, 6, 3, 100)
    for i, (q, j, cx, cy, ci) in enumerate(grid):
        st = 0.3 + i * 0.12
        kk = kin(T, st, 0.35)
        hex_cell(d, (cx, cy), 100, pastel(CELLS[i % 3], 0.22), kk)
        mini_mast(d, (cx, cy), 34, kin(T, st + 0.2, 0.35))
    # a phone wandering across the patchwork
    if T > 3.4:
        u = ((T - 3.4) / 8.0) % 1
        px, py = 160 + 760 * u, 470 + 60 * math.sin(u * 6)
        phone(d, (px, py), 60, kin(T, 3.4))
    items = [("Cell", "the area one antenna site serves", OLD), ("In a busy city", "often a few hundred metres across", NEW),
             ("In the countryside", "several kilometres, or more", THIRD)]
    for q, (a, b, col) in enumerate(items):
        st = 3.0 + q * 2.0
        kk = kin(T, st)
        if kk <= 0.01: continue
        card(d, 1120, 270 + q * 190 + drop(T, st, 30), 700, 160, a, b, col, kk, 42, 30)

def wedge(d, c, R, a0, a1, col, k, st=None):
    st = st or S
    pts = [c] + [(c[0] + R * math.cos(a), c[1] + R * math.sin(a)) for a in np.linspace(a0, a1, 30)]
    poly(d, pts, col, k, shadow=False, st=st)

def s_sectors(d, t, dur):
    S.chrome(d, step_title(1, "CELLS"), "One mast, often three cells", "Antennas are often split three ways, about 120 degrees each. Each slice, a sector, acts as its own cell.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    panel(d, (110, 250, 940, 860), "FROM ABOVE", S.DIM, k, 28)
    c = (525, 575)
    for q, col in enumerate(CELLS):
        a0 = math.radians(-150 + q * 120)
        kk = kin(T, 1.0 + q * 0.8)
        wedge(d, c, 255 * max(0.05, ease(kk)), a0 + 0.03, a0 + math.radians(120) - 0.03, pastel(col, 0.45), kk)
        am = a0 + math.radians(60)
        S.pill(d, (c[0] + 170 * math.cos(am), c[1] + 170 * math.sin(am)), f"sector {q + 1}", 26, col, kin(T, 1.4 + q * 0.8))
    S.circle(d, c, 34, MAST, None, k=k)
    for q in range(3):
        am = math.radians(-90 + q * 120)
        p = (c[0] + 46 * math.cos(am), c[1] + 46 * math.sin(am))
        S.circle(d, p, 12, CELLS[q], None, k=kin(T, 1.0 + q * 0.8), shadow=False)
    items = [("Often 3 sectors", "about 120 degrees each", OLD), ("Each is its own cell", "with its own identity", NEW),
             ("Same mast, new cell", "moving round it can mean a handover", THIRD)]
    for q, (a, b, col) in enumerate(items):
        st = 3.6 + q * 2.0
        kk = kin(T, st)
        if kk <= 0.01: continue
        card(d, 990, 270 + q * 190 + drop(T, st, 30), 830, 160, a, b, col, kk, 42, 30)

def s_reuse(d, t, dur):
    S.chrome(d, step_title(1, "CELLS"), "Reusing the same airwaves", "Older networks gave neighbours different frequencies. 4G and 5G often reuse one, and tell cells apart by an ID.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    panel(d, (110, 250, 940, 860), "OLDER: NEIGHBOURS DIFFER", S.DIM, k, 28)
    for i, (q, j, cx, cy, ci) in enumerate(hex_grid(235, 400, 6, 3, 70)):
        kk = kin(T, 0.6 + i * 0.08, 0.3)
        hex_cell(d, (cx, cy), 70, pastel(CELLS[ci], 0.45), kk)
        S.text(d, (cx, cy), f"f{ci + 1}", 28, S.TXT, "Bold", "mm", k=kk)
    S.pill(d, (525, 815), "f1, f2, f3: three frequencies", 26, S.DIM, kin(T, 2.6))
    kb = kin(T, 4.4)
    panel(d, (980, 250, 1810, 860), "4G AND 5G: OFTEN ONE FREQUENCY", S.DIM, kb, 28)
    for i, (q, j, cx, cy, ci) in enumerate(hex_grid(1105, 400, 6, 3, 70)):
        kk = kin(T, 4.8 + i * 0.08, 0.3)
        hex_cell(d, (cx, cy), 70, pastel(OLD, 0.25), kk)
        S.text(d, (cx, cy), str(101 + (i * 37) % 400), 26, S.TXT, "Bold", "mm", k=kk)
    S.pill(d, (1395, 815), "each cell's ID (example numbers)", 26, OLD, kin(T, 7.2))

# ---------- STEP 2: MYTH 1 ----------
STREET = dict(phone=(1000, 720), near=640, far=1650, ground=850, bld=(720, 430, 880, 850))

def street(d, T, k, reveal=0.0):
    P = STREET
    S.box(d, (110, P["ground"] - 6, 1810, P["ground"] + 8), mix(S.PANEL, ROAD, 0.6), None, 4, 0, k, shadow=False)
    near_top = mast(d, P["near"], P["ground"], 330, k)
    far_top = mast(d, P["far"], P["ground"], 330, k)
    building(d, P["bld"], k)
    phone(d, P["phone"], 120, k, bars=3)
    S.pill(d, (P["near"], P["ground"] - 380), "near: 0.4 km", 26, S.DIM, k)
    S.pill(d, (P["far"], P["ground"] - 380), "far: 1.2 km", 26, S.DIM, k)
    return near_top, far_top

def s_myth1(d, t, dur):
    S.chrome(d, step_title(2, "MYTH 1"), "The nearest tower?", "The closest mast is hidden behind a concrete building. A further one has a clear view. Which wins?", t, dur)
    T = tl(t, dur)
    claim(d, T, 1, "Your phone always uses the nearest tower")
    k = kin(T, 1.6)
    near_top, far_top = street(d, T, k)
    kl = kin(T, 4.0)
    pp = (STREET["phone"][0], STREET["phone"][1] - 50)
    dashed(d, pp, near_top, S.DIM, 5, kl)
    dashed(d, pp, far_top, S.DIM, 5, kl)
    if T > 6.0:
        S.pill(d, (1300, 560), "which one?", 34, S.HILITE, kin(T, 6.0))
    S.pill(d, (1560, 880 - 40), "example distances", 22, S.DIM, kin(T, 3.0))

DBM_TOP, DBM_BOT = -50.0, -130.0
def s_falloff(d, t, dur):
    S.chrome(d, step_title(2, "MYTH 1"), "Signals fade, and get blocked", "Phones measure received power in dBm. About -70 is strong, -110 weak. Every 10 dB is 10 times less power.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    panel(d, (110, 250, 1810, 860), "", S.DIM, k)
    x0, x1, y0, y1 = 330, 1740, 300, 790
    Y = lambda v: y0 + (DBM_TOP - v) / (DBM_TOP - DBM_BOT) * (y1 - y0)
    X = lambda u: x0 + (x1 - x0) * u
    S.line(d, [(x0, y0), (x0, y1), (x1, y1)], S.LINE, 4, k)
    for v in (-60, -80, -100, -120):
        S.line(d, [(x0, Y(v)), (x1, Y(v))], mix(S.PANEL, S.LINE, 0.12), 2, k)
        S.text(d, (x0 - 16, Y(v)), f"{v} dBm", 26, S.DIM, "Bold", "rm", k=k)
    S.text(d, (x1 - 70, y1 + 30), "distance from the mast", 28, S.DIM, "Bold", "rm", k=k)
    S.arrow(d, (x1 - 60, y1 + 30), (x1, y1 + 30), S.DIM, 4, k)
    clear = lambda u: -55 - 32 * math.log10(1 + 30 * u)
    blocked = lambda u: clear(u) - 22 * prog(u, 0.30, 0.36)
    up = prog(T, 0.8, 4.0)
    n = 160
    pa = [(X(i / n), Y(clear(i / n))) for i in range(int(n * up) + 1)]
    if len(pa) > 1: S.line(d, pa, OK, 7, k)
    kb = kin(T, 4.4)
    ub = prog(T, 4.4, 7.0)
    pb = [(X(i / n), Y(blocked(i / n))) for i in range(int(n * 0.28), int(n * 0.28 + n * 0.72 * ub) + 1)]
    if len(pb) > 1: S.line(d, pb, BAD, 7, kb)
    S.pill(d, (X(0.78), Y(clear(0.78)) - 40), "clear view", 26, OK, kin(T, 3.0))
    S.pill(d, (X(0.62), Y(blocked(0.62)) + 44), "behind a building", 26, BAD, kin(T, 6.0))
    S.pill(d, (X(0.18), Y(-70) - 2), "-70: strong", 24, S.DIM, kin(T, 7.4))
    S.pill(d, (X(0.18), Y(-110)), "-110: weak", 24, S.DIM, kin(T, 7.8))
    S.pill(d, (1480, 290), "example values", 22, S.DIM, kin(T, 1.0))
    S.pill(d, (1060, 290), "every 10 dB = 10× less power", 26, S.HILITE, kin(T, 8.6))

BARS = [("Cell A", "nearest, but blocked", -105, BAD), ("Cell B", "", -88, OK), ("Cell C", "", -97, NEW)]
def s_best(d, t, dur):
    S.chrome(d, step_title(2, "MYTH 1"), "Measure, compare, choose", "Your phone keeps measuring nearby cells. The network sets the rules: preferred bands, busy cells. Distance isn't measured.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    c = (330, 560)
    phone(d, c, 230, k, bars=3)
    for r in range(3):
        v = (t * 0.5 + r / 3) % 1
        waves_arcs(d, c, [150 + v * 140], -math.pi, math.pi, PHONE, k * (1 - v) * 0.8, 4)
    kp = kin(T, 0.8)
    panel(d, (640, 250, 1810, 700), "WHAT YOUR PHONE MEASURES", S.DIM, kp, 28)
    for q, (a, b, v, col) in enumerate(BARS):
        st = 1.4 + q * 1.0
        kk = kin(T, st)
        if kk <= 0.01: continue
        y = 360 + q * 110
        S.text(d, (680, y), a, 38, S.TXT, "Bold", "lm", k=kk)
        if b: S.text(d, (680, y + 38), b, 24, S.DIM, "SemiBold", "lm", k=kk)
        L = (130 + v) / 60 * 640 * prog(T, st, st + 1.2)
        S.box(d, (960, y - 26, 960 + max(10, L), y + 26), col, None, 14, 0, kk)
        S.text(d, (980 + L, y), f"{v} dBm", 30, S.TXT, "Bold", "lm", k=kin(T, st + 1.0))
    if T > 5.0:
        tick_mark(d, (1640, 470), 60, OK, kin(T, 5.0))
        S.pill(d, (1640, 405), "best", 26, OK, kin(T, 5.0))
    S.pill(d, (980, 760), "network rules: some bands preferred", 28, NEW, kin(T, 6.6))
    S.pill(d, (1460, 828), "a busy cell can push you elsewhere", 28, THIRD, kin(T, 7.8))
    S.pill(d, (1640, 660), "example values", 22, S.DIM, kin(T, 2.0))

def s_verdict1(d, t, dur):
    S.chrome(d, step_title(2, "MYTH 1"), "Myth 1: false", "Best signal, by the network's rules. Often that's the nearest mast, but not always.", t, dur)
    T = tl(t, dur)
    verdict(d, T, "FALSE", BAD, [("Best signal wins", "strength and quality, measured", OK),
                                  ("By the network's rules", "bands, priorities, how busy", NEW),
                                  ("Often the nearest", "but buildings and hills change it", OLD)])

# ---------- STEP 3: MYTH 2 ----------
def s_myth2(d, t, dur):
    S.chrome(d, step_title(3, "MYTH 2"), "Who decides?", "It depends what your phone is doing: idle, with nothing to send, or connected, on a call.", t, dur)
    T = tl(t, dur)
    claim(d, T, 2, "Your phone decides when to switch")
    for q, (title, sub, col, call) in enumerate((("IDLE", "in your pocket, nothing to send", S.DIM, False),
                                                  ("CONNECTED", "on a call", OK, True))):
        st = 2.0 + q * 2.6
        kk = kin(T, st)
        if kk <= 0.01: continue
        x0 = 110 + q * 870
        S.box(d, (x0, 430 + drop(T, st, 30), x0 + 830, 800), S.PANEL, None, 28, 0, kk)
        S.text(d, (x0 + 40, 490), title, 46, col, "Bold", "lm", k=kk)
        S.text(d, (x0 + 40, 545), sub, 30, S.DIM, "SemiBold", "lm", k=kk)
        phone(d, (x0 + 600, 660), 210, kk, bars=4, call=call, t=t)
        if not call:
            for z in range(3):
                S.text(d, (x0 + 720 + z * 26, 590 - z * 34), "z", 34 + z * 6, S.DIM, "Bold", "mm", k=kin(T, st + 0.6 + z * 0.4))
        else:
            for r in range(3):
                v = (t * 0.7 + r / 3) % 1
                waves_arcs(d, (x0 + 600, 660), [130 + v * 80], -2.6, -0.5, OK, kk * (1 - v), 5)
    S.pill(d, (W // 2, 845), "different rules for each", 28, S.HILITE, kin(T, 8.0))

def s_idle(d, t, dur):
    S.chrome(d, step_title(3, "MYTH 2"), "Idle: your phone chooses", "It camps on one cell, keeps measuring neighbours, and moves itself: cell reselection, using the network's rules.", t, dur)
    T = tl(t, dur)
    grid = hex_grid(210, 340, 6, 3, 100)
    u = ((T - 1.6) / 9.0) % 1 if T > 1.6 else 0.0
    px, py = 150 + 800 * u, 430 + 180 * u
    best = min(grid, key=lambda g: (g[2] - px) ** 2 + (g[3] - py) ** 2)
    for i, (q, j, cx, cy, ci) in enumerate(grid):
        kk = kin(T, 0.3 + i * 0.05, 0.3)
        cam = (q, j) == (best[0], best[1]) and T > 1.6
        hex_cell(d, (cx, cy), 100, pastel(OLD, 0.45) if cam else pastel(S.DIM, 0.12), kk, outline=OLD if cam else None, width=7 if cam else 4)
        mini_mast(d, (cx, cy), 30, kk)
    if T > 1.6:
        S.line(d, [(px, py - 30), (best[2], best[3] - 16)], OLD, 5, kin(T, 1.6))
        phone(d, (px, py), 70, kin(T, 1.6))
        S.pill(d, (px, py - 70), "camped here", 22, OLD, kin(T, 2.2))
    items = [("Camps on one cell", "and listens to its broadcasts", OLD), ("Measures neighbours", "every so often", PHONE),
             ("Moves itself", "this is called cell reselection", OK)]
    for q, (a, b, col) in enumerate(items):
        st = 2.6 + q * 2.0
        kk = kin(T, st)
        if kk <= 0.01: continue
        card(d, 1120, 270 + q * 190 + drop(T, st, 30), 700, 160, a, b, col, kk, 42, 30)

def s_paging(d, t, dur):
    S.chrome(d, step_title(3, "MYTH 2"), "So how does a call find you?", "The network knows your tracking area, a group of cells. For an incoming call, every cell in it pages your phone.", t, dur)
    T = tl(t, dur)
    grid = hex_grid(200, 350, 6, 3, 85)
    area = lambda q, j: q <= 2
    for i, (q, j, cx, cy, ci) in enumerate(grid):
        kk = kin(T, 0.3 + i * 0.04, 0.3)
        inside = area(q, j) and T > 1.6
        hex_cell(d, (cx, cy), 85, pastel(THIRD, 0.32) if inside else pastel(S.DIM, 0.12), kk,
                 outline=THIRD if inside else None, width=5 if inside else 4)
        mini_mast(d, (cx, cy), 26, kk)
    S.pill(d, (330, 268), "your tracking area", 26, THIRD, kin(T, 1.8))
    target = [g for g in grid if g[0] == 1 and g[1] == 1][0]
    pp = (target[2] + 30, target[3] + 30)
    phone(d, pp, 64, kin(T, 1.0))
    if T > 4.2:
        for g in grid:
            if not area(g[0], g[1]): continue
            for r in range(2):
                v = ((t * 0.8 + r / 2) % 1)
                S.circle(d, (g[2], g[3]), 20 + v * 60, None, THIRD, 3, k=kin(T, 4.2) * (1 - v), shadow=False)
        S.pill(d, (520, 830), "paging: “phone 4821, are you here?”", 26, THIRD, kin(T, 4.6))
    if T > 7.4:
        S.arrow(d, (pp[0] + 40, pp[1] - 30), (target[2] + 6, target[3] - 40), OK, 6, kin(T, 7.4))
        stamp(d, (pp[0] + 150, pp[1] - 110), "that's me!", OK, 34, -6, kin(T, 7.4), popk(T, 7.4))
    items = [("Network knows the area", "not the exact cell", THIRD), ("Phone checks in", "when it enters a new area", PHONE),
             ("Incoming call", "all cells in the area page it", OK)]
    for q, (a, b, col) in enumerate(items):
        st = 2.4 + q * 2.0
        kk = kin(T, st)
        if kk <= 0.01: continue
        card(d, 1100, 270 + q * 190 + drop(T, st, 30), 720, 160, a, b, col, kk, 40, 30)

def s_connected(d, t, dur):
    S.chrome(d, step_title(3, "MYTH 2"), "On a call: the network decides", "The network tells your phone what to measure. Your phone sends reports. The base station decides.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    top = mast(d, 270, 840, 430, k, col=MAST)
    S.pill(d, (270, 870 - 30), "base station", 26, OLD, kin(T, 0.6))
    pc = (830, 640)
    phone(d, pc, 220, kin(T, 0.6), bars=3, call=True, t=t)
    ka = kin(T, 1.6)
    S.arrow(d, (360, 470), (700, 520), OLD, 7, ka)
    S.pill(d, (560, 430), "measure cells B and C", 26, OLD, ka)
    kb = kin(T, 4.0)
    S.arrow(d, (700, 640), (360, 600), PHONE, 7, kb)
    S.pill(d, (520, 690), "report: B is stronger", 26, PHONE, kb)
    items = [("Network says", "which cells to measure, and when to report", OLD), ("Phone measures", "and sends measurement reports", PHONE),
             ("Base station decides", "if, when, and to which cell", OK)]
    for q, (a, b, col) in enumerate(items):
        st = 2.4 + q * 2.2
        kk = kin(T, st)
        if kk <= 0.01: continue
        card(d, 1060, 270 + q * 190 + drop(T, st, 30), 760, 160, a, b, col, kk, 40, 28)

# graph of the old and new cell as you drive (dBm)
G_TOP, G_BOT = -70.0, -125.0
def sig_old(u): return -80 - 30 * u + 1.2 * math.sin(u * 40)
def sig_new(u): return -112 + 30 * u + 1.2 * math.sin(u * 47 + 1)
MARGIN, TTT = 3.0, 0.10       # margin in dB; timer as a fraction of the drive shown

def s_trigger(d, t, dur):
    S.chrome(d, step_title(3, "MYTH 2"), "When is it time to report?", "When the new cell beats the old one by a set margin, and stays ahead for a set time, the phone reports.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    panel(d, (110, 250, 1810, 860), "", S.DIM, k)
    x0, x1, y0, y1 = 320, 1740, 300, 780
    Y = lambda v: y0 + (G_TOP - v) / (G_TOP - G_BOT) * (y1 - y0)
    X = lambda u: x0 + (x1 - x0) * u
    S.line(d, [(x0, y0), (x0, y1), (x1, y1)], S.LINE, 4, k)
    for v in (-80, -100, -120):
        S.text(d, (x0 - 16, Y(v)), f"{v} dBm", 26, S.DIM, "Bold", "rm", k=k)
    S.text(d, (x1 - 70, y1 + 32), "you drive on", 28, S.DIM, "Bold", "rm", k=k)
    S.arrow(d, (x1 - 60, y1 + 32), (x1, y1 + 32), S.DIM, 4, k)
    up = prog(T, 0.8, 6.0)
    n = 200
    m = int(n * up) + 1
    po = [(X(i / n), Y(sig_old(i / n))) for i in range(m)]
    pn = [(X(i / n), Y(sig_new(i / n))) for i in range(m)]
    pm = [(X(i / n), Y(sig_old(i / n) + MARGIN)) for i in range(m)]
    km = kin(T, 2.0)
    if len(pm) > 1:
        for a, b in zip(pm[::4][:-1], pm[::4][1:]): S.line(d, [a, b], mix(S.PANEL, OLD, 0.55), 3, km)
    if len(po) > 1:
        S.line(d, po, OLD, 7, k); S.line(d, pn, NEW, 7, k)
    S.pill(d, (X(0.12), Y(sig_old(0.12)) - 40), "old cell", 26, OLD, kin(T, 1.0))
    S.pill(d, (X(0.12), Y(sig_new(0.12)) + 40), "new cell", 26, NEW, kin(T, 1.4))
    # find where new > old + margin
    us = [i / 1000 for i in range(1000)]
    ua = next(u for u in us if sig_new(u) > sig_old(u) + MARGIN)
    ub = ua + TTT
    if up > ua:
        ka = kin(T, 0.8 + 5.2 * ua)
        S.line(d, [(X(ua), y0 + 20), (X(ua), y1)], S.DIM, 3, ka)
        S.pill(d, (X(ua) - 150, y0 + 30), "3 dB ahead", 26, NEW, ka)
    if up > ub:
        kb = kin(T, 0.8 + 5.2 * ub)
        S.line(d, [(X(ub), y0 + 20), (X(ub), y1)], S.DIM, 3, kb)
        yb = Y(-121)
        S.arrow(d, (X(ua), yb), (X(ub), yb), S.TXT, 4, kb)
        S.pill(d, ((X(ua) + X(ub)) / 2, yb - 40), "timer", 24, S.TXT, kb)
        stamp(d, (X(ub) + 170, y0 + 110), "REPORT SENT", PHONE, 34, -5, kb, popk(T, 0.8 + 5.2 * ub))
    S.pill(d, (X(0.87), Y(-121)), "example: 3 dB, 0.32 s", 24, S.DIM, kin(T, 7.0))

def flicker(u, which):
    if which == 0: return 0.10 - 0.20 * u + 0.07 * math.sin(23 * u) + 0.04 * math.sin(53 * u + 1)
    return -0.10 + 0.20 * u + 0.07 * math.sin(27 * u + 2) + 0.04 * math.sin(49 * u)

def serving_track(margin, hold, n=400):
    cur, since, out = 0, None, []
    for i in range(n):
        u = i / (n - 1)
        oth = 1 - cur
        if flicker(u, oth) > flicker(u, cur) + margin:
            since = u if since is None else since
            if u - since >= hold: cur, since = oth, None
        else: since = None
        out.append(cur)
    return out

TRACK_A, TRACK_B = serving_track(0.0, 0.0), serving_track(0.08, 0.05)

def s_pingpong(d, t, dur):
    S.chrome(d, step_title(3, "MYTH 2"), "Why the margin and the timer?", "At the border, signals flicker. Without them, the call would bounce between cells: ping-pong.", t, dur)
    T = tl(t, dur)
    for q, (title, track, col) in enumerate((("NO MARGIN, NO TIMER", TRACK_A, BAD), ("WITH MARGIN AND TIMER", TRACK_B, OK))):
        st = 0.3 + q * 4.0
        kk = kin(T, st)
        if kk <= 0.01: continue
        x0 = 110 + q * 870
        panel(d, (x0, 250, x0 + 830, 860), title, col, kk, 28)
        bx = (x0 + 40, 320, x0 + 790, 700)
        up = prog(T, st + 0.4, st + 3.4)
        plot(d, bx, lambda u: flicker(u, 0) * 3, kk, OLD, upto=up, width=5, axis=False)
        plot(d, bx, lambda u: flicker(u, 1) * 3, kk, NEW, upto=up, width=5, axis=False)
        nn = len(track)
        m = int(nn * up)
        sw = 0
        for i in range(m):
            x = bx[0] + (bx[2] - bx[0]) * i / (nn - 1)
            S.line(d, [(x, 730), (x, 770)], OLD if track[i] == 0 else NEW, 3, kk)
            if i and track[i] != track[i - 1]: sw += 1
        S.text(d, (x0 + 40, 810), f"handovers: {sw}", 36, col, "Bold", "lm", k=kk)
        S.text(d, (x0 + 790, 810), "colour = serving cell", 26, S.DIM, "Bold", "rm", k=kk)

def s_verdict2(d, t, dur):
    S.chrome(d, step_title(3, "MYTH 2"), "Myth 2: half true", "Idle: your phone picks its cell. On a call: your phone reports, the network decides.", t, dur)
    T = tl(t, dur)
    verdict(d, T, "HALF TRUE", S.HILITE, [("Idle: your phone picks", "using the network's rules", PHONE),
                                          ("On a call: network decides", "from your phone's reports", OLD),
                                          ("Phone: the eyes", "Network: the boss", OK)], sz=84)

# ---------- STEP 4: HANDOVER ----------
LANES = [("Your phone", 290, PHONE), ("Old cell", 780, OLD), ("New cell", 1270, NEW), ("Core network", 1680, CORE)]
MSGS = [(0, 1, "measurement report", PHONE, True),
        (1, 2, "handover request: can you take it?", OLD, True),
        (2, 1, "yes: here's the setup", NEW, True),
        (1, 0, "handover command: go to new cell", OLD, True),
        (1, 2, "forward waiting data", OLD, False),
        (0, 2, "access signal: hello", PHONE, True),
        (0, 2, "handover complete", PHONE, True),
        (2, 3, "path switch: I have it now", NEW, True),
        (3, 2, "done: route updated", CORE, True),
        (2, 1, "release old resources", NEW, True)]
SEQ_Y0, SEQ_DY = 372, 52

def seq(d, T, show_to, new_from):
    k = kin(T, 0.2)
    for name, x, col in LANES:
        S.box(d, (x - 165, 236, x + 165, 296), col, None, 22, 0, k)
        S.text(d, (x, 266), name, 32, S.ON_ACCENT, "Bold", "mm", k=k)
        dashed(d, (x, 302), (x, 870), mix(S.PANEL, S.DIM, 0.6), 3, k)
    for i, (a, b, label, col, solid) in enumerate(MSGS[:show_to]):
        y = SEQ_Y0 + i * SEQ_DY
        xa, xb = LANES[a][1], LANES[b][1]
        sg = 1 if xb > xa else -1
        if i < new_from:
            kk = 0.32 * k
            gk = 1.0
        else:
            st = 0.8 + (i - new_from) * 2.6
            kk = kin(T, st)
            gk = prog(T, st, st + 1.0)
        if kk <= 0.01: continue
        xe = xa + (xb - xa) * gk
        if solid: S.arrow(d, (xa + sg * 10, y), (xe - sg * 10, y), col, 6, kk)
        else:
            dashed(d, (xa + sg * 10, y), (xe - sg * 10, y), col, 5, kk, 14)
            if gk > 0.95: S.arrow(d, (xe - sg * 40, y), (xe - sg * 10, y), col, 5, kk)
        S.pill(d, ((xa + xb) / 2, y - 24), label, 25, col, kk)

def s_cast(d, t, dur):
    S.chrome(d, step_title(4, "HANDOVER"), "", "Four players: your phone, the old cell, the new cell and the core network. It starts with a report.", t, dur)
    T = tl(t, dur)
    seq(d, T, 1, 0)
    if T > 4.0:
        stamp(d, (1300, 470), "old base station: time to move", OLD, 34, -4, kin(T, 4.0), popk(T, 4.0))

def s_prepare(d, t, dur):
    S.chrome(d, step_title(4, "HANDOVER"), "", "Prepare: the old cell asks the new one directly. The new cell reserves room and sends back a setup.", t, dur)
    seq(d, tl(t, dur), 3, 1)

def s_command(d, t, dur):
    S.chrome(d, step_title(4, "HANDOVER"), "", "Command: your phone is told where to go. Any waiting data is forwarded to the new cell, so none is lost.", t, dur)
    seq(d, tl(t, dur), 5, 3)

def s_switch(d, t, dur):
    S.chrome(d, step_title(4, "HANDOVER"), "", "Switch: your phone tunes to the new cell, locks on to its timing, says hello, then: handover complete.", t, dur)
    seq(d, tl(t, dur), 7, 5)

def s_path(d, t, dur):
    S.chrome(d, step_title(4, "HANDOVER"), "", "Path switch: the core sends your call to the new cell, and the old cell lets go. All in a fraction of a second.", t, dur)
    seq(d, tl(t, dur), 10, 7)

# ---------- STEP 5: MYTH 3 ----------
def s_myth3(d, t, dur):
    S.chrome(d, step_title(5, "MYTH 3"), "Does the switch cut your call?", "In 4G there is a gap: break before make. But it's typically just tens of milliseconds.", t, dur)
    T = tl(t, dur)
    claim(d, T, 3, "Switching towers cuts your call for a moment")
    k = kin(T, 1.6)
    panel(d, (110, 420, 1810, 860), "3 SECONDS OF A CALL, TO SCALE", S.DIM, k, 28)
    x0, x1 = 170, 1750
    px_ms = (x1 - x0) / 3000.0
    gx0 = 960
    gx1 = gx0 + 40 * px_ms
    up = prog(T, 2.0, 5.0)
    yb = 560
    xe = x0 + (x1 - x0) * up
    S.box(d, (x0, yb - 30, min(xe, gx0), yb + 30), OLD, None, 14, 0, k, shadow=False)
    if xe > gx1:
        S.box(d, (gx1, yb - 30, xe, yb + 30), NEW, None, 14, 0, k, shadow=False)
    S.text(d, (x0 + 20, yb), "old cell", 30, S.ON_ACCENT, "Bold", "lm", k=k)
    if xe > gx1 + 200: S.text(d, (x1 - 20, yb), "new cell", 30, S.ON_ACCENT, "Bold", "rm", k=k)
    kz = kin(T, 5.4)
    if kz > 0.01:
        S.line(d, [(gx0 + 6, yb + 34), (720, 680)], S.DIM, 3, kz)
        S.line(d, [(gx1 - 4, yb + 34), (1200, 680)], S.DIM, 3, kz)
        S.box(d, (720, 680, 1200, 800), S.PANEL, S.DIM, 20, 3, kz)
        S.box(d, (740, 710, 900, 770), OLD, None, 10, 0, kz, shadow=False)
        S.box(d, (1020, 710, 1180, 770), NEW, None, 10, 0, kz, shadow=False)
        S.text(d, (960, 740), "gap", 34, BAD, "Bold", "mm", k=kz)
    S.pill(d, (1500, 740), "example: about 40 ms", 26, BAD, kin(T, 6.6))
    S.pill(d, (430, 740), "break before make", 28, S.HILITE, kin(T, 8.0))

def s_hidden(d, t, dur):
    S.chrome(d, step_title(5, "MYTH 3"), "Why you don't hear it", "Your voice travels as small packets. A short buffer smooths the flow, and a lost one gets a good guess.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    phone(d, (190, 450), 170, k, call=True, t=t)
    # packets flowing towards the buffer, one every '20 ms'; a few missing during the gap
    kp = kin(T, 1.0)
    for i in range(14):
        u = ((t * 0.32) + i / 14) % 1
        x = 300 + u * 700
        idx = int(t * 0.32 * 14 + 14 - i)
        if idx % 14 == 6: continue  # the gap
        S.box(d, (x - 22, 428, x + 22, 472), PHONE, None, 10, 0, kp * min(1, (1 - u) * 6, u * 10), shadow=False)
    S.pill(d, (650, 365), "a voice packet about every 20 ms", 26, PHONE, kin(T, 1.6))
    kb = kin(T, 3.4)
    S.box(d, (1040, 370, 1340, 530), OLD, None, 24, 0, kb)
    S.text(d, (1190, 430), "buffer", 40, S.ON_ACCENT, "Bold", "mm", k=kb)
    S.text(d, (1190, 478), "a few packets", 26, S.ON_ACCENT, "SemiBold", "mm", k=kb)
    S.arrow(d, (1350, 450), (1420, 450), S.LINE, 6, kin(T, 4.4))
    plot(d, (1430, 380, 1790, 520), lambda u: 0.6 * math.sin(2 * math.pi * 3 * u - t * 4) * (0.6 + 0.4 * math.sin(u * 7)), kin(T, 4.6), OK, width=5)
    items = [("Every 20 ms", "a small voice packet", PHONE), ("A short buffer", "smooths out late packets", OLD),
             ("A missing one?", "covered by a good guess", NEW)]
    for q, (a, b, col) in enumerate(items):
        st = 5.4 + q * 1.4
        kk = kin(T, st)
        if kk <= 0.01: continue
        card(d, 110 + q * 580, 620 + drop(T, st, 30), 540, 160, a, b, col, kk, 40, 28)

def s_soft(d, t, dur):
    S.chrome(d, step_title(5, "MYTH 3"), "Some networks skip the gap", "3G calls used soft handover: two cells at once, make before break. Newer 4G and 5G add options like it.", t, dur)
    T = tl(t, dur)
    for q, (title, both, col) in enumerate((("3G: SOFT HANDOVER", True, OK), ("4G: HARD HANDOVER", False, S.HILITE))):
        st = 0.3 + q * 3.6
        kk = kin(T, st)
        if kk <= 0.01: continue
        x0 = 110 + q * 870
        panel(d, (x0, 250, x0 + 830, 800), title, col, kk, 30)
        ta = mast(d, x0 + 150, 740, 300, kk)
        tb = mast(d, x0 + 680, 740, 300, kk)
        pc = (x0 + 415, 600)
        phone(d, pc, 120, kk, call=True, t=t)
        sw = prog(T, st + 1.2, st + 3.0)
        if both:
            S.line(d, [(pc[0] - 30, pc[1] - 40), ta], OLD, 6, kk * (1 - 0.7 * prog(T, st + 2.4, st + 3.2)))
            S.line(d, [(pc[0] + 30, pc[1] - 40), tb], NEW, 6, kk * prog(T, st + 0.8, st + 1.4))
            S.pill(d, (pc[0], 360), "make before break", 28, OK, kin(T, st + 1.6))
        else:
            if sw < 0.5: S.line(d, [(pc[0] - 30, pc[1] - 40), ta], OLD, 6, kk * (1 - sw * 2))
            else: S.line(d, [(pc[0] + 30, pc[1] - 40), tb], NEW, 6, kk * (sw - 0.5) * 2)
            S.pill(d, (pc[0], 360), "break before make", 28, S.HILITE, kin(T, st + 1.6))
    S.pill(d, (W // 2, 838), "newer 4G and 5G: options to keep both links during the switch", 26, S.DIM, kin(T, 8.4))

def s_verdict3(d, t, dur):
    S.chrome(d, step_title(5, "MYTH 3"), "Myth 3: mostly false", "A gap, if any, is far too short to hear. Calls drop when there's nowhere good to go, or no time to switch.", t, dur)
    T = tl(t, dur)
    verdict(d, T, "MOSTLY FALSE", OK, [("Any gap: tens of ms", "far too short to hear", OK),
                                       ("Calls do drop when...", "there's no good cell to move to", BAD),
                                       ("...or it's too late", "the new cell is full, or signal fades fast", NEW)], sz=70)

def s_score(d, t, dur):
    S.chrome(d, "SCORECARD", "Three myths, tested", "Nearest tower: false. Phone decides: half true. Switch cuts your call: mostly false.", t, dur)
    T = tl(t, dur)
    rows = [("Always the nearest tower", "it's the best signal, by the network's rules", "FALSE", BAD),
            ("Your phone decides", "idle: yes. On a call: the network does", "HALF TRUE", S.HILITE),
            ("Switching cuts your call", "any gap is tens of milliseconds", "MOSTLY FALSE", OK)]
    for q, (a, b, v, col) in enumerate(rows):
        st = 0.4 + q * 2.4
        kk = kin(T, st)
        if kk <= 0.01: continue
        y = 260 + q * 195 + drop(T, st, 30)
        S.box(d, (110, y, 1810, y + 170), S.PANEL, None, 26, 0, kk)
        S.text(d, (160, y + 62), a, 46, S.TXT, "Bold", "lm", k=kk)
        S.text(d, (160, y + 122), b, 30, S.DIM, "SemiBold", "lm", k=kk)
        if T > st + 1.0:
            stamp(d, (1540, y + 85), v, col, 44, -5, kin(T, st + 1.0), popk(T, st + 1.0))

def s_recap(d, t, dur):
    S.chrome(d, "RECAP", "Cell to cell, mid-sentence", "Cells. Measure. Idle: phone picks. On a call: network decides. Handover. Path switch.", t, dur)
    T = tl(t, dur)
    cards = [("1", "Cells", "a patchwork of areas", OLD), ("2", "Measure", "your phone never stops", PHONE),
             ("3", "Idle", "your phone picks its cell", S.DIM), ("4", "On a call", "phone reports, network decides", NEW),
             ("5", "Handover", "a few quick messages", THIRD), ("6", "Path switch", "and you keep talking", OK)]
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

def hob(d, c, s, k, t=0.0):
    x, y = c
    S.box(d, (x - s, y, x + s, y + s * 0.22), (52, 54, 70), None, 18, 0, k)
    # pan
    S.box(d, (x - s * 0.62, y - s * 0.34, x + s * 0.62, y - s * 0.02), (90, 94, 112), None, 16, 0, k)
    S.box(d, (x + s * 0.62, y - s * 0.26, x + s * 1.15, y - s * 0.18), (90, 94, 112), None, 6, 0, k)
    for q in range(3):
        v = (t * 0.6 + q / 3) % 1
        S.line(d, [(x - s * 0.3 + q * s * 0.3, y - s * 0.4 - v * s * 0.4), (x - s * 0.3 + q * s * 0.3 + 10 * math.sin(t * 3 + q), y - s * 0.5 - v * s * 0.4)],
               S.BAD, 6, k * (1 - v))
    for q in range(5):
        xx = x - s * 0.5 + q * s * 0.25
        S.line(d, [(xx, y + s * 0.06), (xx, y + s * 0.16)], S.HILITE, 5, k)

def s_end(d, t, dur):
    T = tl(t, dur)
    k = kin(T, 0.3, 0.6)
    S.pill(d, (W // 2, 230 + drop(T, 0.3, 30)), "NEXT EPISODE", 30, S.ACCENT, k)
    S.text(d, (W // 2, 330), "How does an induction hob heat the pan", 56, S.TXT, "Bold", "mm", k=kin(T, 0.8, 0.6))
    S.text(d, (W // 2, 400), "but not the glass?", 44, S.DIM, "Bold", "mm", k=kin(T, 0.8, 0.6))
    hob(d, (W // 2 - 60, 680), 260, kin(T, 1.8), t)
    S.text(d, (W // 2, 930), "Subscribe so you don't miss it", 40, S.TXT, "SemiBold", "mm", k=kin(T, 3.0))

SCENES = [("01_hook", s_hook, 12), ("02_cover", s_cover, 12),
          ("03_cells", s_cells, 12), ("04_sectors", s_sectors, 12), ("05_reuse", s_reuse, 12),
          ("06_myth1", s_myth1, 12), ("07_falloff", s_falloff, 12), ("08_best", s_best, 12), ("09_verdict1", s_verdict1, 12),
          ("10_myth2", s_myth2, 12), ("11_idle", s_idle, 12), ("12_paging", s_paging, 12), ("13_connected", s_connected, 12),
          ("14_trigger", s_trigger, 12), ("15_pingpong", s_pingpong, 12), ("16_verdict2", s_verdict2, 12),
          ("17_cast", s_cast, 12), ("18_prepare", s_prepare, 12), ("19_command", s_command, 12), ("20_switch", s_switch, 12),
          ("21_path", s_path, 12),
          ("22_myth3", s_myth3, 12), ("23_hidden", s_hidden, 12), ("24_soft", s_soft, 12), ("25_verdict3", s_verdict3, 12),
          ("26_score", s_score, 12), ("27_recap", s_recap, 12), ("28_end", s_end, 8)]

NARRATION = {
 "01_hook": "You're on a call, in a moving car. As you drive, your phone may hand that call from one cell site to the next, again and again. The voice never stops. You never hear a click. So how does a conversation jump between towers, mid-sentence? Let's find out.",
 "02_cover": "People believe a few things about this. Myth one: your phone always connects to the nearest tower. Myth two: your phone decides when to switch. And myth three: switching towers cuts your call for a moment. Let's test each one, and see how the whole system really works.",
 "03_cells": "Step one: cells. A mobile network splits the land into a patchwork of areas called cells, each one served by an antenna site. That's why it's called a cellular network. In a busy city, a cell might cover a few hundred metres. In the countryside, one can reach several kilometres, or more.",
 "04_sectors": "A single mast usually serves more than one cell. Look from above. The antennas are often split into three groups, each covering a slice of about a hundred and twenty degrees. Each slice is called a sector, and each one acts as its own cell, with its own identity. So even moving around one mast can mean a handover.",
 "05_reuse": "Why so many cells? Because radio spectrum is limited, so the same frequencies have to be reused, over and over. Older networks gave neighbouring cells different frequencies, so they wouldn't interfere. Four G and five G often use the same frequency in every cell, and tell the cells apart with an identity number carried in each cell's signal.",
 "06_myth1": "Myth one: your phone always connects to the nearest tower. It sounds obvious. But look at this street. The closest mast is just behind a tall concrete building. A mast further away has a clear view of your phone. So which one should your phone use?",
 "07_falloff": "Radio signals fade with distance, and walls, hills, and even trees soak them up too. Phones measure the power they receive, in units called d B m. Around minus seventy is strong. Around minus one hundred and ten is weak. And every ten d B means ten times less power. So distance alone tells you very little.",
 "08_best": "So your phone keeps measuring the cells around it, and compares their strength and quality. Here, the nearest cell is actually the weakest. The network also sets the rules. It may prefer certain frequency bands, or steer phones away from a cell that's too busy. Distance itself isn't what gets measured.",
 "09_verdict1": "So, myth one: false. Your phone ends up on the cell with the best signal, according to the network's rules. Very often, that is the nearest mast. But a building, a hill, or a busy cell can easily change the answer.",
 "10_myth2": "Myth two: your phone decides when to switch. The honest answer is: it depends what your phone is doing. A phone in your pocket, with nothing to send, is idle. A phone on a call is connected. And the rules are different for each.",
 "11_idle": "When it's idle, your phone really does choose for itself. It camps on one cell, listening to that cell's broadcasts, and keeps measuring its neighbours. When a neighbour becomes clearly better, it simply moves over. This is called cell reselection. And the thresholds and priorities it uses are broadcast by the network.",
 "12_paging": "But then, how does a call find you? The network doesn't track an idle phone cell by cell. It knows a bigger area, called a tracking area: a group of cells. Your phone checks in when it enters a new one. When someone calls you, every cell in that area sends out a page. Your phone recognises its own identity, and answers.",
 "13_connected": "On a call, it's different. Now the network is in charge. It tells your phone which neighbouring cells to measure, and what counts as worth reporting. Your phone sends back measurement reports. And the base station uses them to decide if, and when, to move you, and to which cell.",
 "14_trigger": "A common rule looks like this. As you drive, the old cell fades, and the new one rises. When the new cell is stronger by a set margin, say three d B, and stays ahead for a set time, say a third of a second, your phone sends a report. Then the network can order the handover.",
 "15_pingpong": "Why the margin, and the timer? Right at the border, two signals can be almost equal, flickering up and down. Without them, the call could bounce back and forth between the two cells, again and again. Engineers call this ping-pong. The margin and the timer turn it into one clean switch.",
 "16_verdict2": "So, myth two: half true. When your phone is idle, it picks its own cell, using the network's rules. When you're on a call, your phone measures and reports, but the network makes the decision. Your phone is the eyes. The network is the boss.",
 "17_cast": "Step four: the handover itself. There are four players: your phone, the old cell, the new cell, and the core network, which routes your call. It starts with that measurement report. The new cell looks better, and the old base station decides: time to move.",
 "18_prepare": "First, preparation. The old base station contacts the new one directly. I've got a phone coming your way: can you take it? The new cell checks that it has room, reserves resources, and replies with a set of instructions, ready for your phone.",
 "19_command": "Next, the old cell passes those instructions to your phone, as a handover command: go to this cell. At the same time, it starts forwarding any of your data that's still waiting, across to the new cell, so nothing gets lost.",
 "20_switch": "Now your phone leaves the old cell. It tunes to the new one, locks on to its timing, and sends a short access signal, to say hello and get its own timing right. Then it sends: handover complete. From here on, your voice flows through the new cell.",
 "21_path": "One last job. The core network is still sending your incoming voice to the old cell. So the new cell tells the core: I have this phone now. The core switches the path, and the old cell is told to release its resources. The whole handover takes a fraction of a second.",
 "22_myth3": "Step five. Myth three: switching towers cuts your call for a moment. Well, in four G there really is a gap. Your phone lets go of the old cell before it connects to the new one. Engineers call this break before make. But the gap is typically just tens of milliseconds.",
 "23_hidden": "So why don't you hear it? On a four G call, your voice travels as small packets, typically one every twenty milliseconds. Your phone keeps a short buffer to smooth out packets that arrive late, and it can cover a missing one with a good guess. A gap that short simply slips by.",
 "24_soft": "Some networks avoid the gap altogether. Three G voice calls used soft handover. Your phone could talk to two or more cells at once, and only drop the old one once the new link was solid. Make before break. Newer versions of four G and five G add options to stay connected to both during the switch, too.",
 "25_verdict3": "So, myth three: mostly false. There can be a tiny gap, but it's far too short to hear. Calls do drop sometimes, though. Usually because there's no good cell to move to, the new cell is full, or the signal fades so fast that the handover can't finish in time.",
 "26_score": "The scorecard. Always the nearest tower? False. It's the best signal, by the network's rules. Your phone decides? Half true. When idle, yes. On a call, the network decides. Switching cuts your call? Mostly false. Any gap is tens of milliseconds.",
 "27_recap": "Let's recap! The land is split into cells. Your phone measures the cells around it, all the time. When idle, it picks its own. On a call, it reports, and the network decides. The cells hand over your call in a few quick messages, forward your data, and switch the path. And you just keep talking.",
 "28_end": "Next episode: how does an induction hob heat the pan, but not the glass? Subscribe so you don't miss it!",
}
OUTPUT = "how_cell_handover_works_ep39_narrated.mp4"

def render(name, fn, dur): S.render_to("ep39", name, fn, dur)

if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(S.preview("ep39", SCENES))
