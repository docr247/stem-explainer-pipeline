"""Tech 101, episode 27: How is a computer chip actually made? (from sand to silicon). Style: paper. Format: what-happens-if
(follow one piece of quartz all the way to a packaged chip)."""
import math, sys
import numpy as np
from PIL import Image, ImageDraw
import style
from style import clamp, ease, prog, pop, grow, mix
from ep5 import stamp, tick_mark, cross_mark
from ep15 import dashed, dot, poly, panel
from ep24 import card, wave

S = style.get("paper")
W, H, FPS = S.W, S.H, S.FPS
VOICE, SPEED, LANG = S.VOICE, S.SPEED, S.LANG

# one colour per idea, used the same way in every scene
SI = (128, 138, 176)        # silicon / wafers
SI_D = (96, 104, 146)       # dies on a wafer
QUARTZ = (214, 206, 228)
HOT = S.HILITE              # heat, melt
LIGHT = S.EXTRA             # ultraviolet light
RESIST = (226, 120, 150)    # photoresist
OXIDE = (120, 196, 204)     # insulator / film
COPPER = (214, 134, 64)
NDOPE = S.BLUE              # doped regions
GATE = (90, 84, 110)
OK, BAD = S.GOOD, S.BAD
DARK = (58, 58, 76)
SOFT = (232, 224, 210)

# ---------------- timing helpers ----------------
BASE = 12.0
def tl(t, dur): return t * BASE / max(dur, 1e-6)
def kin(T, a, d=0.45): return prog(T, a, a + d)
def drop(T, a, dist=60): return (1 - pop(T, a, a + 0.6)) * dist
def popk(T, a, d=0.55): return pop(T, a, a + d)

# ---------------- drawing helpers ----------------
def wafer(d, c, r, k=1.0, dies=1.0, n=9, colf=None, st=None, notch=True, lines=0.0):
    """A wafer seen from above with a grid of dies. dies 0..1 = how many are drawn. colf(i, j, idx) -> colour or None."""
    st = st or S
    if k <= 0.01: return []
    st.circle(d, c, r, SI, None, k=k)
    st.circle(d, c, r * 0.965, None, mix(SI, (255, 255, 255), 0.35), max(2, int(r / 90)), k=k)
    s = 2 * r * 0.9 / n
    ox, oy = c[0] - n * s / 2, c[1] - n * s / 2
    cells = []
    for i in range(n):
        for j in range(n):
            x0, y0 = ox + j * s, oy + i * s
            if all(math.hypot(px - c[0], py - c[1]) < r * 0.93 for px, py in ((x0, y0), (x0 + s, y0), (x0, y0 + s), (x0 + s, y0 + s))):
                cells.append((i, j, x0, y0))
    m = int(round(len(cells) * clamp(dies)))
    g = max(1, int(s * 0.07))
    for idx, (i, j, x0, y0) in enumerate(cells[:m]):
        col = (colf(i, j, idx) if colf else None) or SI_D
        st.box(d, (x0 + g, y0 + g, x0 + s - g, y0 + s - g), col, None, max(2, int(s * 0.08)), 0, k, shadow=False)
    if lines > 0.01:
        lc = mix(SI, DARK, 0.6)
        for j in range(n + 1):
            x = ox + j * s
            h = math.sqrt(max(0, r * r - (x - c[0]) ** 2))
            st.line(d, [(x, c[1] - h), (x, c[1] - h + 2 * h * clamp(lines))], lc, 3, k)
        for i in range(n + 1):
            y = oy + i * s
            h = math.sqrt(max(0, r * r - (y - c[1]) ** 2))
            st.line(d, [(c[0] - h, y), (c[0] - h + 2 * h * clamp(lines * 1.2 - 0.2), y)], lc, 3, k)
    if notch:
        st.circle(d, (c[0], c[1] + r), max(4, r * 0.035), st.BG, None, k=k, shadow=False)
    return cells

def ingot_v(d, x, y0, y1, w, k=1.0, phase=0.0, st=None):
    """A vertical single-crystal ingot (cylinder), turning: bright bands slide across it."""
    st = st or S
    if k <= 0.01 or y1 - y0 < 2: return
    st.box(d, (x - w / 2, y0, x + w / 2, y1), SI, None, int(min(w * 0.18, (y1 - y0) / 2)), 0, k)
    for j in range(3):
        u = (phase + j / 3) % 1
        bx = x - w / 2 + w * (0.1 + 0.8 * u)
        bw = w * 0.07 * math.sin(math.pi * u) + 1
        st.box(d, (bx - bw / 2, y0 + 6, bx + bw / 2, y1 - 6), mix(SI, (255, 255, 255), 0.35), None, int(bw / 2), 0, k, shadow=False)

def ingot_h(d, x0, x1, y, h, k=1.0, st=None, cone=True):
    """A horizontal ingot lying on its side, with a cone at the seed end (left)."""
    st = st or S
    if k <= 0.01: return
    cl = h * 0.45 if cone else 0
    if x1 < x0 + cl + h * 0.3: return
    poly(d, [(x0, y - h * 0.08), (x0 + cl, y - h / 2), (x0 + cl, y + h / 2), (x0, y + h * 0.08)], SI, k, st=st)
    st.box(d, (x0 + cl - 4, y - h / 2, x1, y + h / 2), SI, None, int(h * 0.12), 0, k)
    st.box(d, (x0 + cl + 10, y - h * 0.32, x1 - 14, y - h * 0.22), mix(SI, (255, 255, 255), 0.35), None, int(h * 0.05), 0, k, shadow=False)
    st.box(d, (x0 + cl + 10, y + h * 0.18, x1 - 14, y + h * 0.26), mix(SI, DARK, 0.25), None, int(h * 0.04), 0, k, shadow=False)

def rock(d, c, s, col, k=1.0, seed=0, st=None):
    st = st or S
    if k <= 0.01: return
    rng = np.random.default_rng(seed)
    n = 9
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        rr = s * (0.75 + 0.3 * rng.random())
        pts.append((c[0] + rr * math.cos(a), c[1] + rr * 0.75 * math.sin(a)))
    poly(d, pts, col, k, st=st)
    for i in range(0, n, 3):
        st.line(d, [c, pts[i]], mix(col, (255, 255, 255), 0.45), 3, k)

def flame(d, c, s, k, t, st=None):
    st = st or S
    if k <= 0.01: return
    for j, (cc, f) in enumerate(((HOT, 1.0), ((250, 200, 80), 0.6))):
        w = s * 0.5 * f
        hh = s * f * (1 + 0.12 * math.sin(t * 9 + j))
        poly(d, [(c[0] - w, c[1]), (c[0] - w * 0.6, c[1] - hh * 0.5), (c[0], c[1] - hh), (c[0] + w * 0.6, c[1] - hh * 0.5), (c[0] + w, c[1])],
             cc, k, shadow=False, st=st)

def person(d, c, h, k=1.0, st=None):
    """A generic person in a full-body clean-room suit (no face)."""
    st = st or S
    if k <= 0.01: return
    x, y = c  # feet centre
    wc = (250, 250, 253)
    st.box(d, (x - h * 0.17, y - h * 0.72, x + h * 0.17, y - h * 0.08), wc, None, int(h * 0.08), 0, k)
    st.box(d, (x - h * 0.15, y - h * 0.12, x - h * 0.03, y), (190, 200, 220), None, int(h * 0.03), 0, k, shadow=False)
    st.box(d, (x + h * 0.03, y - h * 0.12, x + h * 0.15, y), (190, 200, 220), None, int(h * 0.03), 0, k, shadow=False)
    st.circle(d, (x, y - h * 0.84), h * 0.15, wc, None, k=k)
    st.box(d, (x - h * 0.1, y - h * 0.89, x + h * 0.1, y - h * 0.8), DARK, None, int(h * 0.04), 0, k, shadow=False)
    st.line(d, [(x - h * 0.16, y - h * 0.62), (x - h * 0.27, y - h * 0.35)], wc, int(h * 0.07), k)
    st.line(d, [(x + h * 0.16, y - h * 0.62), (x + h * 0.27, y - h * 0.35)], wc, int(h * 0.07), k)
    st.circle(d, (x - h * 0.27, y - h * 0.34), h * 0.04, (150, 190, 230), None, k=k, shadow=False)
    st.circle(d, (x + h * 0.27, y - h * 0.34), h * 0.04, (150, 190, 230), None, k=k, shadow=False)

def beam(d, top, bot, col, a, k, st=None):
    """A translucent trapezoid of light. top/bot = (x_left, x_right, y)."""
    st = st or S
    if k <= 0.01: return
    poly(d, [(top[0], top[2]), (top[1], top[2]), (bot[1], bot[2]), (bot[0], bot[2])], mix(st.BG, col, a * k), 1, shadow=False, st=st)

def chip_pkg(d, c, s, k=1.0, st=None, label=None):
    """A generic packaged chip seen from above: green substrate, metal lid."""
    st = st or S
    if k <= 0.01: return
    x, y = c
    st.box(d, (x - s / 2, y - s / 2, x + s / 2, y + s / 2), (58, 120, 90), None, int(s * 0.06), 0, k)
    st.box(d, (x - s * 0.34, y - s * 0.34, x + s * 0.34, y + s * 0.34), (196, 200, 210), None, int(s * 0.05), 0, k, shadow=False)
    st.box(d, (x - s * 0.3, y - s * 0.3, x + s * 0.3, y - s * 0.24), (222, 226, 234), None, int(s * 0.02), 0, k, shadow=False)
    if label: st.text(d, (x, y + s * 0.05), label, int(s * 0.13), DARK, "Bold", "mm", k=k)

def mosfet(d, x0, x1, ytop, k=1.0, on=0.0, t=0.0, st=None, labels=True, doped=1.0):
    """Cross-section of a planar transistor. Returns gate box."""
    st = st or S
    if k <= 0.01: return None
    w = x1 - x0
    st.box(d, (x0, ytop, x1, ytop + w * 0.26), mix(SI, SOFT, 0.35), None, 16, 0, k)
    sw = w * 0.26
    for sx in (x0 + w * 0.06, x1 - w * 0.06 - sw):
        if doped > 0.01:
            st.box(d, (sx, ytop, sx + sw, ytop + w * 0.11), mix(mix(SI, SOFT, 0.35), NDOPE, 0.75 * doped), None, 14, 0, k, shadow=False)
    gx0, gx1 = x0 + w * 0.36, x1 - w * 0.36
    st.box(d, (gx0 - 6, ytop - 12, gx1 + 6, ytop), OXIDE, None, 4, 0, k, shadow=False)
    st.box(d, (gx0, ytop - w * 0.12, gx1, ytop - 12), mix(GATE, HOT, 0.5 * on), None, 10, 0, k)
    if on > 0.02:
        cy = ytop + 10
        st.box(d, (x0 + w * 0.06 + sw - 10, cy - 6, x1 - w * 0.06 - sw + 10, cy + 8), mix(st.BG, NDOPE, on), None, 6, 0, k, shadow=False)
        for j in range(5):
            u = (t * 0.6 + j / 5) % 1
            ex = x0 + w * 0.12 + (w * 0.76) * u
            dot(d, (ex, cy + 1), 7, (250, 250, 255), k * on, st=st)
    if labels:
        st.text(d, (x0 + w * 0.06 + sw / 2, ytop - 30), "source", 30, st.TXT, "Bold", "mm", k=k)
        st.text(d, (x1 - w * 0.06 - sw / 2, ytop - 30), "drain", 30, st.TXT, "Bold", "mm", k=k)
        st.text(d, ((gx0 + gx1) / 2, ytop - w * 0.06 - 6), "gate", 30, (250, 250, 255), "Bold", "mm", k=k)
        st.text(d, (x0 + w * 0.12, ytop + w * 0.2), "silicon", 28, st.DIM, "Bold", "mm", k=k)
    return (gx0, ytop - w * 0.12, gx1, ytop)

def phone_icon(d, c, h, k, st=None):
    st = st or S
    w = h * 0.5
    st.box(d, (c[0] - w / 2, c[1] - h / 2, c[0] + w / 2, c[1] + h / 2), DARK, None, int(w * 0.18), 0, k)
    st.box(d, (c[0] - w * 0.42, c[1] - h * 0.42, c[0] + w * 0.42, c[1] + h * 0.42), mix(st.PANEL, OXIDE, 0.3), None, int(w * 0.1), 0, k, shadow=False)

def laptop_icon(d, c, s, k, st=None):
    st = st or S
    st.box(d, (c[0] - s * 0.42, c[1] - s * 0.38, c[0] + s * 0.42, c[1] + s * 0.12), DARK, None, int(s * 0.04), 0, k)
    st.box(d, (c[0] - s * 0.37, c[1] - s * 0.33, c[0] + s * 0.37, c[1] + s * 0.07), mix(st.PANEL, OXIDE, 0.3), None, int(s * 0.02), 0, k, shadow=False)
    poly(d, [(c[0] - s * 0.48, c[1] + s * 0.14), (c[0] + s * 0.48, c[1] + s * 0.14), (c[0] + s * 0.54, c[1] + s * 0.24), (c[0] - s * 0.54, c[1] + s * 0.24)], (120, 120, 140), k, st=st)

def car_icon(d, c, s, k, st=None):
    st = st or S
    poly(d, [(c[0] - s * 0.3, c[1] - s * 0.08), (c[0] - s * 0.16, c[1] - s * 0.3), (c[0] + s * 0.18, c[1] - s * 0.3), (c[0] + s * 0.32, c[1] - s * 0.08)], (70, 110, 190), k, st=st)
    st.box(d, (c[0] - s * 0.5, c[1] - s * 0.1, c[0] + s * 0.5, c[1] + s * 0.14), (70, 110, 190), None, int(s * 0.08), 0, k)
    for sx in (-0.28, 0.28):
        st.circle(d, (c[0] + s * sx, c[1] + s * 0.16), s * 0.11, DARK, None, k=k)
        st.circle(d, (c[0] + s * sx, c[1] + s * 0.16), s * 0.045, (200, 200, 210), None, k=k, shadow=False)

def step_title(n, name): return f"STEP {n} · {name}"

# ================= scenes =================
def s_hook(d, t, dur):
    S.chrome(d, "", "Printed with light", "Billions of tiny switches, printed with light onto pure silicon. And it all started as rock.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.2)
    lit = int(t * 3)
    wafer(d, (520, 540), 270, k, dies=prog(T, 0.5, 3.0), n=10,
          colf=lambda i, j, idx: mix(SI_D, LIGHT, 0.55) if (idx * 7 + lit) % 23 == 0 else None)
    S.pill(d, (520, 848), "a wafer of chips", 24, S.LINE, kin(T, 1.0))
    items = [("Billions of switches", "each far too small to see", NDOPE),
             ("Printed with light", "layer after layer", LIGHT),
             ("It started as rock", "quartz, made incredibly pure", HOT)]
    for i, (a, b, col) in enumerate(items):
        st = 3.4 + i * 1.3
        kk = kin(T, st)
        if kk <= 0.01: continue
        card(d, 1000, 260 + i * 190 + drop(T, st, 40), 790, 160, a, b, col, kk, 50, 32)
    if T > 8.4:
        stamp(d, (1640, 250), "HOW?", S.HILITE, 52, 6, kin(T, 8.4), popk(T, 8.4))

ROUTE = [("1", "Purify the silicon", HOT), ("2", "Grow one giant crystal", SI), ("3", "Slice it into wafers", SI_D),
         ("4", "Print patterns with light", LIGHT), ("5", "Build the transistors", NDOPE), ("6", "Wire them up", COPPER),
         ("7", "Test, cut and package", OK)]

def s_route(d, t, dur):
    S.chrome(d, "", "The route: rock to chip", "Purify, grow a crystal, slice wafers, print with light, build and wire transistors, then test and package.", t, dur)
    T = tl(t, dur)
    hi = int(t / 1.1) % 7 if T > 6.4 else -1
    for i, (n, txt, c) in enumerate(ROUTE):
        st = 0.4 + i * 0.75
        kk = kin(T, st, 0.35)
        if kk <= 0.01: continue
        y = 248 + i * 88 + drop(T, st, 30)
        S.box(d, (380, y, 1540, y + 76), S.PANEL, c if i == hi else None, 20, 5, kk)
        S.circle(d, (430, y + 38), 26, c, None, k=kk, shadow=False)
        S.text(d, (430, y + 38), n, 32, S.ON_ACCENT, "Bold", "mm", k=kk)
        S.text(d, (480, y + 38), txt, 42, S.TXT, "Bold", "lm", k=kk)
    # the object being followed, at the side
    rock(d, (220, 420), 70, QUARTZ, kin(T, 0.6), seed=3)
    S.arrow(d, (220, 520), (220, 640), S.LINE, 6, kin(T, 3.0))
    chip_pkg(d, (220, 740), 130, kin(T, 5.6))

# ---------- STEP 1: PURIFY ----------
def s_quartz(d, t, dur):
    S.chrome(d, step_title(1, "PURIFY"), "Silicon is everywhere", "Silicon is the second most common element in Earth's crust, but it's locked up with oxygen as quartz.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    panel(d, (120, 250, 900, 860), "EARTH'S CRUST, BY MASS", S.DIM, k, 26)
    bars = [("Oxygen", 46, OXIDE), ("Silicon", 28, SI), ("Aluminium", 8, S.LINE), ("Iron", 5, HOT)]
    for i, (name, v, col) in enumerate(bars):
        st = 0.8 + i * 0.6
        kk = kin(T, st)
        y = 340 + i * 120
        S.text(d, (160, y + 30), name, 34, S.TXT, "Bold", "lm", k=kk)
        L = 420 * v / 46 * prog(T, st, st + 1.2)
        if L > 2: S.box(d, (370, y + 8, 370 + L, y + 52), col if i != 1 else mix(SI, HOT, 0.25 + 0.2 * math.sin(t * 3)), None, 10, 0, kk, shadow=False)
        S.text(d, (380 + L + 10, y + 30), f"~{v}%", 32, S.DIM, "Bold", "lm", k=kin(T, st + 1.0))
    S.pill(d, (510, 820), "approximate", 22, S.LINE, kin(T, 2.0))
    # SiO2 molecule and quartz
    kq = kin(T, 4.0)
    cx, cy = 1340, 420
    for sx in (-1, 1):
        S.line(d, [(cx, cy), (cx + sx * 150, cy + 40)], S.LINE, 10, kq)
    for sx in (-1, 1):
        S.circle(d, (cx + sx * 150, cy + 40), 52, OXIDE, None, k=kq)
        S.text(d, (cx + sx * 150, cy + 40), "O", 44, S.ON_ACCENT, "Bold", "mm", k=kq)
    S.circle(d, (cx, cy), 66, SI, None, k=kq)
    S.text(d, (cx, cy), "Si", 46, S.ON_ACCENT, "Bold", "mm", k=kq)
    S.text(d, (cx, cy + 135), "silicon dioxide (SiO2) = quartz", 34, S.TXT, "Bold", "mm", k=kin(T, 4.6))
    kr = kin(T, 6.2)
    for i, (x, y, s) in enumerate(((1060, 720, 60), (1170, 760, 48), (1250, 700, 42))):
        rock(d, (x, y), s, mix(QUARTZ, (255, 255, 255), 0.2 * i), kr, seed=i + 1)
    card(d, 1320, 650, 470, 170, "Not beach sand", "very pure quartz rock", HOT, kin(T, 6.8), 40, 28)

def furnace(d, x, y, w, h, k, t, glow=1.0):
    S.box(d, (x, y, x + w, y + h), (170, 90, 70), None, 26, 0, k)
    S.box(d, (x + 30, y + 40, x + w - 30, y + h - 30), mix((70, 40, 40), HOT, 0.55 * glow * (0.85 + 0.15 * math.sin(t * 7))), None, 18, 0, k, shadow=False)
    for i in range(3):
        ex = x + w * (0.3 + 0.2 * i)
        S.box(d, (ex - 18, y - 120, ex + 18, y + h * 0.55), (70, 70, 84), None, 8, 0, k, shadow=False)
    for i in range(5):
        u = (t * 0.7 + i / 5) % 1
        bx = x + 60 + (w - 120) * ((i * 0.37) % 1)
        dot(d, (bx, y + h - 50 - (h - 120) * u), 8 * (1 - u) + 2, (250, 210, 120), k * glow * (1 - u))

def s_furnace(d, t, dur):
    S.chrome(d, step_title(1, "PURIFY"), "Steal the oxygen", "In an arc furnace near 2,000 °C, carbon pulls the oxygen off. The silicon is about 98 to 99% pure.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    furnace(d, 300, 360, 520, 420, k, t, glow=prog(T, 1.0, 2.0))
    S.text(d, (560, 880 - 40), "electric arc furnace (simplified)", 28, S.DIM, "Bold", "mm", k=k)
    for i, (lab, col, x) in enumerate((("quartz", QUARTZ, 160), ("carbon", DARK, 960))):
        kk = kin(T, 0.8 + i * 0.4)
        rock(d, (x, 330), 46, col, kk, seed=5 + i)
        S.text(d, (x, 410), lab, 30, S.TXT, "Bold", "mm", k=kk)
        S.arrow(d, (x + (60 if i == 0 else -60), 360), (x + (180 if i == 0 else -180), 420), S.LINE, 5, kk)
    S.pill(d, (560, 300), "around 2,000 °C", 28, HOT, kin(T, 1.8))
    ke = kin(T, 3.2)
    S.box(d, (1060, 400, 1800, 560), S.PANEL, None, 24, 0, ke)
    S.text(d, (1430, 450), "SiO2 + 2C", 46, S.TXT, "Bold", "mm", k=ke, mono=True)
    S.text(d, (1430, 515), "→ Si + 2CO", 46, HOT, "Bold", "mm", k=ke, mono=True)
    kp = kin(T, 5.2)
    S.box(d, (1060, 600, 1800, 840), S.PANEL, None, 24, 0, kp)
    S.text(d, (1100, 645), "metallurgical-grade silicon", 30, S.DIM, "Bold", "lm", k=kp)
    S.text(d, (1100, 715), "98–99% pure", 64, S.TXT, "Bold", "lm", k=kp)
    S.text(d, (1100, 790), "fine for metal alloys", 30, S.DIM, "SemiBold", "lm", k=kp)
    if T > 7.6:
        stamp(d, (1560, 300), "NOT PURE ENOUGH", BAD, 40, -5, kin(T, 7.6), popk(T, 7.6))

def s_purer(d, t, dur):
    S.chrome(d, step_title(1, "PURIFY"), "Distil it, again and again", "Turned into a liquid, distilled over and over, then grown back onto hot rods: polysilicon, nine nines pure.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    panel(d, (120, 250, 560, 860), "1 · DISTIL", OXIDE, k, 26)
    S.box(d, (290, 370, 390, 740), mix(S.PANEL, OXIDE, 0.25), S.LINE, 20, 3, k)
    for j in range(6):
        S.line(d, [(300, 410 + j * 55), (380, 410 + j * 55)], S.LINE, 3, k)
    for j in range(4):
        u = (t * 0.8 + j / 4) % 1
        dot(d, (340, 720 - 360 * u), 9, OXIDE, k * (1 - u * 0.5))
    S.circle(d, (340, 770), 60, mix(OXIDE, S.PANEL, 0.2), None, k=k)
    flame(d, (340, 845), 40, k, t)
    S.text(d, (340, 335), "trichlorosilane", 26, S.TXT, "Bold", "mm", k=kin(T, 0.9))
    S.text(d, (470, 560), "repeat", 26, S.DIM, "Bold", "mm", k=kin(T, 1.6))
    kb = kin(T, 2.6)
    S.arrow(d, (575, 560), (640, 560), S.LINE, 6, kb)
    panel(d, (650, 250, 1110, 860), "2 · GROW ON HOT RODS", HOT, kb, 26)
    S.box(d, (690, 320, 1070, 790), mix(S.PANEL, SOFT, 0.4), S.LINE, 30, 3, kb)
    g = prog(T, 3.0, 8.0)
    for i, x in enumerate((790, 970)):
        w = 16 + 46 * g
        S.box(d, (x - w / 2, 400, x + w / 2, 760), mix(SI, HOT, 0.35 * (0.7 + 0.3 * math.sin(t * 4))), None, int(w / 2.2), 0, kb)
    S.line(d, [(790, 400), (790, 370), (970, 370), (970, 400)], SI, 14, kb)
    for j in range(6):
        u = (t * 0.5 + j / 6) % 1
        dot(d, (720 + 330 * ((j * 0.43) % 1), 780 - 300 * u), 7, OXIDE, kb * (1 - u))
    S.text(d, (880, 830), "the rods get thicker", 26, S.DIM, "Bold", "mm", k=kb)
    kn = kin(T, 7.0)
    S.box(d, (1170, 300, 1800, 800), S.PANEL, None, 26, 0, kn)
    S.text(d, (1485, 370), "polysilicon", 36, S.DIM, "Bold", "mm", k=kn)
    S.text(d, (1485, 480), "99.9999999%", 84, S.TXT, "Bold", "mm", k=kn)
    S.text(d, (1485, 580), "“nine nines” or better", 38, HOT, "Bold", "mm", k=kin(T, 7.6))
    S.text(d, (1485, 680), "about 1 stray atom", 32, S.DIM, "SemiBold", "mm", k=kin(T, 8.2))
    S.text(d, (1485, 725), "in a billion", 32, S.DIM, "SemiBold", "mm", k=kin(T, 8.2))

# ---------- STEP 2: ONE CRYSTAL ----------
def grains(d, box, k, seeds, gap, st=None, perfect=False, hl=0.0):
    st = st or S
    x0, y0, x1, y1 = box
    rng = np.random.default_rng(4)
    angs = [rng.random() * math.pi / 2 for _ in seeds]
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    pts = []
    for gi, (sx, sy) in enumerate(seeds):
        a = 0 if perfect else angs[gi]
        ca, sa = math.cos(a), math.sin(a)
        R = int(max(x1 - x0, y1 - y0) / gap) + 2
        for i in range(-R, R + 1):
            for j in range(-R, R + 1):
                px = cx + (i * ca - j * sa) * gap + (0 if perfect else gi * 7)
                py = cy + (i * sa + j * ca) * gap + (0 if perfect else gi * 5)
                if not (x0 + 14 < px < x1 - 14 and y0 + 14 < py < y1 - 14): continue
                near = min(range(len(seeds)), key=lambda q: (px - seeds[q][0]) ** 2 + (py - seeds[q][1]) ** 2)
                if near != gi and not perfect: continue
                bd = sorted((px - q[0]) ** 2 + (py - q[1]) ** 2 for q in seeds)
                edge = (not perfect) and len(bd) > 1 and (math.sqrt(bd[1]) - math.sqrt(bd[0])) < gap * 0.9
                pts.append((px, py, edge))
        if perfect: break
    for px, py, edge in pts:
        dot(d, (px, py), gap * 0.26, mix(SI, BAD, 0.8 * hl) if edge else SI, k, st=st)

def s_crystal(d, t, dur):
    S.chrome(d, step_title(2, "ONE CRYSTAL"), "Pure isn't enough", "Polysilicon is many tiny crystals jumbled together. Chips need one crystal, with every atom in step.", t, dur)
    T = tl(t, dur)
    ka = kin(T, 0.3)
    panel(d, (130, 250, 930, 830), "POLYSILICON: MANY CRYSTALS", BAD, ka, 26)
    grains(d, (170, 300, 890, 760), ka, [(300, 400), (700, 380), (420, 660), (780, 650), (560, 520)], 38, hl=prog(T, 3.0, 4.0))
    S.text(d, (530, 795), "boundaries (red) get in the way", 28, S.DIM, "Bold", "mm", k=kin(T, 3.4))
    kb = kin(T, 5.0)
    panel(d, (990, 250, 1790, 830), "SINGLE CRYSTAL", OK, kb, 26)
    grains(d, (1030, 300, 1750, 760), kb, [(1390, 530)], 38, perfect=True)
    S.text(d, (1390, 795), "one repeating pattern, all the way", 28, S.DIM, "Bold", "mm", k=kin(T, 5.6))
    if T > 7.6:
        tick_mark(d, (1720, 290), 46, OK, kin(T, 7.6))
        cross_mark(d, (860, 290), 40, BAD, kin(T, 7.8))

def s_pull(d, t, dur):
    S.chrome(d, step_title(2, "ONE CRYSTAL"), "Pull a crystal from the melt", "Melt it, dip in a seed crystal, then pull slowly while turning. Atoms freeze on in the seed's pattern.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    cx, surf = 620, 690
    # crucible with melt and heaters
    S.box(d, (360, 600, 880, 860), mix(QUARTZ, S.LINE, 0.15), None, 60, 0, k)
    S.box(d, (390, surf, 850, 830), mix(HOT, (250, 200, 80), 0.3 + 0.15 * math.sin(t * 3)), None, 40, 0, k, shadow=False)
    for sx in (-1, 1):
        for j in range(4):
            S.box(d, (cx + sx * 300 - 14, 620 + j * 60, cx + sx * 300 + 14, 650 + j * 60), BAD, None, 6, 0, k, shadow=False)
    S.text(d, (cx, 790), "molten silicon", 30, S.ON_ACCENT, "Bold", "mm", k=k)
    u = prog(T, 1.6, 9.0)
    L = 20 + 340 * u
    top = surf - L
    S.box(d, (cx - 10, 250, cx + 10, top), S.LINE, None, 4, 0, k, shadow=False)
    dipped = kin(T, 0.8)
    S.box(d, (cx - 22, top - 34, cx + 22, top + 2), mix(SI, DARK, 0.3), None, 6, 0, dipped, shadow=False)
    if u > 0.01:
        wide = 30 + 100 * prog(T, 2.2, 4.2)
        ingot_v(d, cx, top + 2, surf + 4, wide * 2, k, phase=t * 0.35)
    for sx in (-1, 1):
        a = t * 2.2 + (0 if sx > 0 else math.pi)
        S.arrow(d, (cx - 60 * math.cos(a), 300), (cx + 60 * math.cos(a), 300), S.DIM, 4, kin(T, 1.6) * 0.8 * abs(math.cos(a)) if sx > 0 else 0)
    S.arrow(d, (cx + 60, 420), (cx + 60, 340), S.TXT, 6, kin(T, 1.6))
    S.text(d, (cx + 80, 380), "pull up, slowly", 28, S.TXT, "Bold", "lm", k=kin(T, 1.6))
    S.text(d, (cx - 40, top - 16), "seed", 28, S.TXT, "Bold", "rm", k=dipped)
    items = [("Just over 1,400 °C", "silicon's melting point", HOT, 1.0), ("A seed crystal", "sets the atom pattern", SI, 3.0),
             ("Slow and turning", "atoms freeze on in step", OK, 5.2)]
    for i, (a, b, col, st) in enumerate(items):
        kk = kin(T, st)
        if kk <= 0.01: continue
        card(d, 1120, 260 + i * 200 + drop(T, st, 30), 680, 170, a, b, col, kk, 42, 30)
    S.text(d, (1460, 880 - 20), "Czochralski method", 30, S.DIM, "Bold", "mm", k=kin(T, 7.0))

def s_ingot(d, t, dur):
    S.chrome(d, step_title(2, "ONE CRYSTAL"), "One giant crystal", "An ingot: one crystal, often 300 mm across and over a metre long. A pinch of boron or phosphorus sets how it conducts.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    u = prog(T, 0.3, 1.6)
    ingot_h(d, 220, 220 + 1280 * u, 430, 230, k)
    kd = kin(T, 2.0)
    S.line(d, [(1560, 315), (1560, 545)], S.LINE, 4, kd)
    S.line(d, [(1540, 315), (1580, 315)], S.LINE, 4, kd)
    S.line(d, [(1540, 545), (1580, 545)], S.LINE, 4, kd)
    S.text(d, (1590, 410), "often", 28, S.DIM, "Bold", "lm", k=kd)
    S.text(d, (1590, 455), "300 mm", 40, S.TXT, "Bold", "lm", k=kd)
    kl = kin(T, 3.0)
    dashed(d, (230, 590), (1500, 590), S.LINE, 4, kl)
    S.text(d, (865, 625), "can be longer than a metre", 32, S.TXT, "Bold", "mm", k=kl)
    cards = [("One single crystal", "every atom in step", SI, 4.4), ("Boron or phosphorus", "a tiny, measured pinch", NDOPE, 5.8),
             ("Thousands of chips", "will come from it", OK, 7.2)]
    for i, (a, b, col, st) in enumerate(cards):
        kk = kin(T, st)
        if kk <= 0.01: continue
        card(d, 130 + i * 570, 675 + drop(T, st, 30), 540, 150, a, b, col, kk, 38, 28)

# ---------- STEP 3: WAFERS ----------
def s_slice(d, t, dur):
    S.chrome(d, step_title(3, "WAFERS"), "Slice it into wafers", "A wire saw cuts the ingot into wafers less than a millimetre thick. Then they're polished mirror-flat.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    ingot_h(d, 140, 760, 520, 260, k, cone=False)
    kw = kin(T, 1.0)
    for j in range(9):
        x = 230 + j * 58
        S.line(d, [(x, 340), (x, 700)], (150, 150, 165), 2, kw)
    S.box(d, (190, 320, 750, 345), (120, 120, 140), None, 8, 0, kw, shadow=False)
    S.text(d, (470, 300), "wire saw: many cuts at once", 28, S.TXT, "Bold", "mm", k=kw)
    for j in range(3):
        st = 2.2 + j * 0.8
        u = prog(T, st, st + 1.4)
        if u <= 0.01: continue
        x = 780 + 140 * u + j * 40
        S.box(d, (x, 390, x + 18, 650), mix(SI, (255, 255, 255), 0.2), None, 8, 0, kin(T, st))
    kf = kin(T, 4.6)
    c = (1440, 500)
    wafer(d, c, 220, kf, dies=0, notch=True)
    sh = (t * 0.25) % 1
    if kf > 0.01:
        pts = [(c[0] - 220 + 440 * sh - 60, c[1] - 160), (c[0] - 220 + 440 * sh + 60, c[1] + 160)]
        S.line(d, pts, mix(SI, (255, 255, 255), 0.55), 26, kf * math.sin(math.pi * sh))
    S.text(d, (1440, 500), "300 mm", 44, S.ON_ACCENT, "Bold", "mm", k=kf)
    S.arrow(d, (1560, 790), (1455, 730), S.TXT, 4, kin(T, 5.6))
    S.text(d, (1580, 800), "notch: crystal direction", 28, S.TXT, "Bold", "lm", k=kin(T, 5.6))
    S.pill(d, (470, 790), "less than 1 mm thick", 28, SI_D, kin(T, 6.6))
    S.pill(d, (1440, 250 + 20), "polished mirror-flat", 26, OK, kin(T, 7.6))

def s_clean(d, t, dur):
    S.chrome(d, step_title(3, "WAFERS"), "Into the clean room", "A speck of dust is bigger than what's printed, so the air is filtered nonstop. People wear suits; robots carry the wafers.", t, dur)
    T = tl(t, dur)
    ka = kin(T, 0.3)
    panel(d, (120, 250, 700, 860), "ONE SPECK OF DUST", BAD, ka, 26)
    rng = np.random.default_rng(9)
    pts = [(410 + 180 * (0.8 + 0.3 * rng.random()) * math.cos(a), 560 + 150 * (0.8 + 0.3 * rng.random()) * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 14)[:-1]]
    poly(d, pts, (176, 150, 120), ka)
    kl = kin(T, 1.8)
    for j in range(12):
        S.box(d, (250 + j * 26, 760, 260 + j * 26, 800), LIGHT, None, 2, 0, kl, shadow=False)
    S.text(d, (410, 830), "real chip lines are far finer still", 24, S.DIM, "Bold", "mm", k=kl)
    S.pill(d, (410, 330), "illustrative", 22, S.LINE, ka)
    kb = kin(T, 3.4)
    panel(d, (740, 250, 1180, 860), "FULL-BODY SUITS", S.ACCENT, kb, 26)
    person(d, (960, 800), 440, kb)
    for j in range(5):
        u = (t * 0.6 + j / 5) % 1
        S.line(d, [(780 + 80 * j, 320 + 460 * u), (780 + 80 * j, 340 + 460 * u)], mix(S.PANEL, OXIDE, 0.6), 4, kb * (1 - u))
    kc = kin(T, 5.6)
    panel(d, (1220, 250, 1800, 860), "ROBOTS MOVE WAFERS", OK, kc, 26)
    S.box(d, (1250, 360, 1770, 384), DARK, None, 8, 0, kc, shadow=False)
    u = (t * 0.12) % 1
    px = 1280 + 380 * u
    S.line(d, [(px + 50, 384), (px + 50, 440)], DARK, 6, kc)
    S.box(d, (px, 440, px + 100, 540), (200, 206, 220), None, 14, 0, kc)
    S.text(d, (px + 50, 490), "pod", 26, DARK, "Bold", "mm", k=kc)
    for j in range(3):
        S.box(d, (1270 + j * 175, 640, 1410 + j * 175, 800), mix(S.PANEL, SI, 0.35), None, 14, 0, kc)
        S.text(d, (1340 + j * 175, 720), "tool", 26, S.DIM, "Bold", "mm", k=kc)
    S.text(d, (1510, 590), "sealed pods on overhead tracks", 26, S.DIM, "Bold", "mm", k=kc)

def s_batch(d, t, dur):
    S.chrome(d, step_title(3, "WAFERS"), "Hundreds of chips at once", "Each wafer holds a grid of identical chips, and every step works on the whole wafer at once.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    sweep = prog(T, 2.0, 6.0)
    wafer(d, (600, 560), 310, k, dies=prog(T, 0.6, 2.0), n=12,
          colf=lambda i, j, idx: mix(SI_D, OK, 0.7) if (i + j) / 22 < sweep and T < 9 else None)
    S.pill(d, (1420, 850), "example layout", 22, S.LINE, kin(T, 1.0))
    items = [("Often hundreds", "of chips on one wafer", SI_D, 3.0), ("One step, all chips", "the whole wafer at once", OK, 5.0),
             ("Lower cost per chip", "complex, yet affordable", HOT, 7.0)]
    for i, (a, b, col, st) in enumerate(items):
        kk = kin(T, st)
        if kk <= 0.01: continue
        card(d, 1040, 270 + i * 195 + drop(T, st, 30), 760, 170, a, b, col, kk, 46, 30)

# ---------- STEP 4: PRINT WITH LIGHT ----------
LOOP = [("Add a layer", OXIDE), ("Coat with resist", RESIST), ("Expose to light", LIGHT), ("Develop", NDOPE), ("Etch", HOT), ("Strip the resist", OK)]

def s_loop(d, t, dur):
    S.chrome(d, step_title(4, "PRINT WITH LIGHT"), "Photolithography is a loop", "Add a layer, coat it with resist, expose it to a light pattern, develop, etch, strip. Repeat.", t, dur)
    T = tl(t, dur)
    cx, cy, rx, ry = 960, 560, 560, 240
    hi = int((t - 0) / 0.9) % 6 if T > 6.2 else -1
    pos = []
    for i in range(6):
        a = -math.pi / 2 + i * math.pi / 3
        pos.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
    for i in range(6):
        st = 0.5 + i * 0.8
        ka = kin(T, st + 0.4)
        a0 = -math.pi / 2 + i * math.pi / 3 + 0.3
        a1 = a0 + math.pi / 3 - 0.6
        arc = [(cx + rx * math.cos(a), cy + ry * math.sin(a)) for a in np.linspace(a0, a1, 20)]
        if ka > 0.01:
            S.line(d, arc[:-2], S.LINE, 5, ka)
            S.arrow(d, arc[-3], arc[-1], S.LINE, 5, ka)
    for i, ((lab, col), p) in enumerate(zip(LOOP, pos)):
        st = 0.5 + i * 0.8
        kk = kin(T, st, 0.35)
        if kk <= 0.01: continue
        w = S.textlen(d, lab, 38, "Bold") + 110
        x0, y0 = p[0] - w / 2, p[1] - 40 + drop(T, st, 30)
        S.box(d, (x0, y0, x0 + w, y0 + 80), S.PANEL, col if i == hi else None, 22, 6, kk)
        S.circle(d, (x0 + 40, y0 + 40), 22, col, None, k=kk, shadow=False)
        S.text(d, (x0 + 40, y0 + 40), str(i + 1), 28, S.ON_ACCENT, "Bold", "mm", k=kk)
        S.text(d, (x0 + 72, y0 + 40), lab, 38, S.TXT, "Bold", "lm", k=kk)
    kc = kin(T, 5.6)
    S.text(d, (cx, cy - 20), "repeat", 64, S.HILITE, "Bold", "mm", k=kc)
    S.text(d, (cx, cy + 45), "dozens of times", 34, S.DIM, "Bold", "mm", k=kc)

def s_expose(d, t, dur):
    S.chrome(d, step_title(4, "PRINT WITH LIGHT"), "Light through a mask", "UV light passes through a mask holding one layer's pattern. Lenses shrink it, often 4×, onto the wafer, patch by patch.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    cx = 600
    on = kin(T, 1.4)
    S.box(d, (cx - 160, 250, cx + 160, 320), DARK, None, 16, 0, k)
    S.text(d, (cx, 285), "UV light", 30, (250, 250, 255), "Bold", "mm", k=k)
    beam(d, (cx - 150, cx + 150, 320), (cx - 210, cx + 210, 390), LIGHT, 0.35, on)
    # mask
    km = kin(T, 0.8)
    S.box(d, (cx - 250, 390, cx + 250, 420), mix(S.PANEL, OXIDE, 0.25), None, 6, 0, km, shadow=False)
    for j in range(6):
        S.box(d, (cx - 230 + j * 80, 390, cx - 190 + j * 80, 420), DARK, None, 2, 0, km, shadow=False)
    S.text(d, (cx + 270, 405), "mask", 30, S.TXT, "Bold", "lm", k=km)
    beam(d, (cx - 210, cx + 210, 420), (cx - 170, cx + 170, 480), LIGHT, 0.3, on)
    kl = kin(T, 1.0)
    for j in range(3):
        y = 500 + j * 52
        S.circle(d, (cx, y), 1, None, None, k=0)
        pts = [(cx + (190 - j * 20) * math.cos(a), y + 22 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 60)]
        poly(d, pts, mix(OXIDE, (255, 255, 255), 0.4), kl, shadow=False)
    S.text(d, (cx + 230, 552), "lenses shrink it", 30, S.TXT, "Bold", "lm", k=kl)
    beam(d, (cx - 130, cx + 130, 640), (cx - 50, cx + 50, 770), LIGHT, 0.45, on)
    kw = kin(T, 0.6)
    pts = [(cx + 300 * math.cos(a), 790 + 34 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 80)]
    poly(d, pts, SI, kw)
    S.text(d, (cx + 320, 800), "wafer", 30, S.TXT, "Bold", "lm", k=kw)
    # top view: stepping patch by patch
    kt = kin(T, 4.0)
    step = int(max(0, T - 4.6) * 2.2)
    wafer(d, (1450, 540), 260, kt, n=7, colf=lambda i, j, idx: mix(SI_D, LIGHT, 0.85) if idx == step % 37 else (mix(SI_D, LIGHT, 0.35) if idx < step % 37 else None))
    S.text(d, (1450, 840), "the same pattern, patch by patch", 28, S.DIM, "Bold", "mm", k=kt)
    S.pill(d, (1450, 250), "seen from above", 22, S.LINE, kt)

XS = (150, 1290)  # cross-section x range for s_etch
def s_etch(d, t, dur):
    S.chrome(d, step_title(4, "PRINT WITH LIGHT"), "The loop, in cross-section", "Light changes the resist; the developer washes those parts away; plasma etches the uncovered film; strip the resist.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    x0, x1 = XS
    gaps = [(380, 500), (680, 800), (980, 1100)]
    exp_k = prog(T, 1.6, 2.6)
    dev = prog(T, 3.6, 4.8)
    etch = prog(T, 5.8, 7.6)
    strip = prog(T, 8.6, 9.6)
    S.box(d, (x0, 640, x1, 800), mix(SI, SOFT, 0.35), None, 12, 0, k)
    S.text(d, (x0 + 30, 760), "silicon", 28, S.DIM, "Bold", "lm", k=k)
    # film with etched holes
    fy0, fy1 = 570, 640
    S.box(d, (x0, fy0, x1, fy1), OXIDE, None, 6, 0, k, shadow=False)
    for gx0, gx1 in gaps:
        if etch > 0.01:
            S.box(d, (gx0, fy0, gx1, fy0 + (fy1 - fy0) * etch), S.BG, None, 2, 0, k, shadow=False)
    S.text(d, (x1 + 20, 605), "film", 28, S.TXT, "Bold", "lm", k=k)
    # resist
    ry0, ry1 = 520, 570
    if strip < 0.99:
        kr = k * (1 - strip)
        prev = x0
        for gx0, gx1 in gaps + [(x1, x1)]:
            S.box(d, (prev, ry0, gx0, ry1), RESIST, None, 6, 0, kr, shadow=False)
            prev = gx1
        for gx0, gx1 in gaps:
            if dev < 0.99:
                S.box(d, (gx0, ry0, gx1, ry1), mix(RESIST, LIGHT, 0.8 * exp_k), None, 4, 0, kr * (1 - dev), shadow=False)
        S.text(d, (x1 + 20, 545), "resist", 28, RESIST, "Bold", "lm", k=kr)
    # mask and light
    km = kin(T, 0.8) * (1 - prog(T, 3.0, 3.6))
    if km > 0.01:
        prev = x0
        for gx0, gx1 in gaps + [(x1, x1)]:
            S.box(d, (prev, 300, gx0, 330), DARK, None, 4, 0, km, shadow=False)
            prev = gx1
        S.text(d, (x1 + 20, 315), "mask", 28, S.TXT, "Bold", "lm", k=km)
        for gx0, gx1 in gaps:
            beam(d, (gx0, gx1, 330), (gx0, gx1, ry0), LIGHT, 0.5 * exp_k, km)
            for j in range(3):
                u = (t * 1.5 + j / 3) % 1
                S.arrow(d, ((gx0 + gx1) / 2, 340 + 140 * u), ((gx0 + gx1) / 2, 370 + 140 * u), LIGHT, 4, km * exp_k * (1 - u))
    if 5.6 < T < 8.0:
        for gx0, gx1 in gaps:
            for j in range(4):
                u = (t * 1.8 + j / 4) % 1
                x = gx0 + (gx1 - gx0) * (0.2 + 0.6 * ((j * 0.37) % 1))
                dot(d, (x, 380 + 180 * u), 7, HOT, kin(T, 5.6) * (1 - u))
        S.text(d, (720, 330), "plasma etch", 34, HOT, "Bold", "mm", k=kin(T, 5.6) * (1 - prog(T, 7.6, 8.0)))
    stages = [("Expose", LIGHT, 1.4), ("Develop", NDOPE, 3.4), ("Etch", HOT, 5.6), ("Strip", OK, 8.4)]
    cur = max([i for i, s in enumerate(stages) if T >= s[2]], default=-1)
    for i, (lab, col, st) in enumerate(stages):
        kk = kin(T, st)
        if kk <= 0.01: continue
        y = 290 + i * 140
        S.box(d, (1480, y, 1800, y + 110), S.PANEL, col if i == cur else None, 22, 6, kk)
        S.circle(d, (1530, y + 55), 24, col, None, k=kk, shadow=False)
        S.text(d, (1530, y + 55), str(i + 1), 28, S.ON_ACCENT, "Bold", "mm", k=kk)
        S.text(d, (1575, y + 55), lab, 40, S.TXT, "Bold", "lm", k=kk)
    if T > 10.0:
        stamp(d, (720, 860 - 20), "PATTERN CARVED IN", OK, 36, -3, kin(T, 10.0), popk(T, 10.0))

def s_wave(d, t, dur):
    S.chrome(d, step_title(4, "PRINT WITH LIGHT"), "Shorter light, finer detail", "The finest detail depends on the wavelength. Deep UV at 193 nm is the workhorse, with water and several passes as tricks.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    panel(d, (120, 250, 1100, 860), "WAVELENGTH (ILLUSTRATIVE)", S.DIM, k, 26)
    rows = [("Visible light", "about 400–700 nm", (60, 170, 90), 3), ("Deep UV", "193 nm", LIGHT, 9), ("Extreme UV", "13.5 nm", BAD, 26)]
    for i, (a, b, col, cyc) in enumerate(rows):
        st = 0.8 + i * 1.6
        kk = kin(T, st)
        if kk <= 0.01: continue
        y = 360 + i * 170
        S.text(d, (160, y - 30), a, 36, S.TXT, "Bold", "lm", k=kk)
        S.text(d, (160, y + 20), b, 32, col, "Bold", "lm", k=kk)
        wave(d, 520, 1060, y, lambda u, c=cyc: -40 * math.sin(u * 2 * math.pi * c - t * 4), col, 4, kk, n=500, upto=prog(T, st, st + 1.2))
    items = [("Shorter wavelength", "finer detail", LIGHT, 5.6), ("Water under the lens", "sharpens deep UV", OXIDE, 7.0),
             ("Several passes", "per layer, for the finest", HOT, 8.4)]
    for i, (a, b, col, st) in enumerate(items):
        kk = kin(T, st)
        if kk <= 0.01: continue
        card(d, 1150, 270 + i * 195 + drop(T, st, 30), 650, 170, a, b, col, kk, 42, 30)

def s_euv(d, t, dur):
    S.chrome(d, step_title(4, "PRINT WITH LIGHT"), "Extreme ultraviolet", "For the finest layers: 13.5 nm light from laser-blasted tin droplets, in a vacuum, steered by mirrors, not lenses.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    S.box(d, (120, 250, 1240, 860), mix(S.PANEL, DARK, 0.06), None, 26, 0, k)
    dashed(d, (140, 270), (1220, 270), S.DIM, 3, k)
    dashed(d, (140, 840), (1220, 840), S.DIM, 3, k)
    S.text(d, (680, 300), "vacuum: even air absorbs this light", 28, S.DIM, "Bold", "mm", k=k)
    P = (380, 560)
    # droplets
    kd = kin(T, 0.8)
    for j in range(7):
        u = (t * 0.9 + j / 7) % 1
        y = 360 + 400 * u
        if abs(y - P[1]) > 16 or T < 2.6:
            dot(d, (P[0], y), 9, (176, 176, 190), kd)
    S.text(d, (P[0] - 30, 380), "tin droplets", 26, S.TXT, "Bold", "rm", k=kd)
    kl = kin(T, 2.0)
    S.line(d, [(150, 640), P], BAD, 8, kl)
    S.text(d, (170, 680), "laser", 28, BAD, "Bold", "lm", k=kl)
    if T > 2.6:
        fl = 0.6 + 0.4 * abs(math.sin(t * 9))
        S.circle(d, P, 46 * fl, mix(S.BG, LIGHT, 0.55), None, k=kin(T, 2.6), shadow=False)
        S.circle(d, P, 22 * fl, (250, 240, 255), None, k=kin(T, 2.6), shadow=False)
        S.text(d, (P[0] + 60, P[1] + 80), "glowing plasma", 26, LIGHT, "Bold", "mm", k=kin(T, 2.8))
    kc = kin(T, 3.6)
    arc = [(P[0] - 120 * math.cos(a), P[1] + 120 * math.sin(a)) for a in np.linspace(-1.1, 1.1, 30)]
    S.line(d, arc, (200, 204, 220), 12, kc)
    path = [P, (760, 410), (1080, 500), (820, 640), (1000, 790)]
    kp = kin(T, 4.4)
    if kp > 0.01:
        S.line(d, grow(path, prog(T, 4.4, 7.0)), mix(S.BG, LIGHT, 0.8), 8, kp)
    for (x, y), lab, st in (((760, 410), "mirror", 4.6), ((1080, 500), "mask (reflective)", 5.4), ((820, 640), "mirror", 6.0)):
        kk = kin(T, st)
        S.box(d, (x - 50, y - 12, x + 50, y + 12), (210, 214, 228), None, 8, 0, kk)
        S.text(d, (x, y - 40), lab, 26, S.TXT, "Bold", "mm", k=kk)
    pts = [(1000 + 140 * math.cos(a), 800 + 20 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 60)]
    poly(d, pts, SI, kin(T, 6.6))
    S.text(d, (1150, 760), "wafer", 26, S.TXT, "Bold", "lm", k=kin(T, 6.6))
    items = [("13.5 nm", "extreme ultraviolet", LIGHT, 1.0), ("Mirrors, not lenses", "ultra-smooth, in a vacuum", (150, 160, 190), 4.0),
             ("Tin plasma", "the light source", BAD, 6.8)]
    for i, (a, b, col, st) in enumerate(items):
        kk = kin(T, st)
        if kk <= 0.01: continue
        card(d, 1290, 270 + i * 195 + drop(T, st, 30), 510, 170, a, b, col, kk, 40, 28)

# ---------- STEP 5: TRANSISTORS ----------
def s_switch(d, t, dur):
    S.chrome(d, step_title(5, "TRANSISTORS"), "A transistor is a switch", "Source, drain, and a gate on a thin insulator. A voltage on the gate opens a channel, so current flows.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    on = 0.0
    if T > 4.0:
        ph = ((T - 4.0) / 3.0) % 2
        on = prog(ph, 0, 0.3) if ph < 1 else 1 - prog(ph, 1, 1.3)
    mosfet(d, 160, 1240, 520, k, on, t)
    S.text(d, (700, 830), "thin insulator under the gate", 28, OXIDE, "Bold", "mm", k=kin(T, 2.4))
    S.arrow(d, (700, 800), (700, 525), OXIDE, 4, kin(T, 2.4))
    kp = kin(T, 3.0)
    panel(d, (1340, 260, 1800, 840), "GATE VOLTAGE", HOT, kp, 26)
    S.box(d, (1430, 350, 1710, 470), mix(S.PANEL, HOT, 0.25 + 0.55 * on), None, 60, 0, kp, shadow=False)
    S.circle(d, (1490 + 160 * on, 410), 50, S.PANEL, None, k=kp)
    S.text(d, (1570, 540), "ON" if on > 0.5 else "OFF", 72, OK if on > 0.5 else S.DIM, "Bold", "mm", k=kp)
    S.text(d, (1570, 640), "channel open:" if on > 0.5 else "no channel:", 32, S.TXT, "Bold", "mm", k=kp)
    S.text(d, (1570, 690), "current flows" if on > 0.5 else "no current", 32, S.TXT, "Bold", "mm", k=kp)
    S.pill(d, (1570, 790), "simplified", 22, S.LINE, kp)

def s_dope(d, t, dur):
    S.chrome(d, step_title(5, "TRANSISTORS"), "Firing atoms into silicon", "An ion implanter fires phosphorus or boron atoms into the open areas. Resist blocks the rest. Heat settles them in.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    x0, x1 = 160, 1240
    S.box(d, (x0, 560, x1, 820), mix(SI, SOFT, 0.35), None, 16, 0, k)
    opens = [(300, 560), (840, 1100)]
    fill = prog(T, 2.0, 6.0)
    for a, b in opens:
        S.box(d, (a, 560, b, 560 + 110 * fill), mix(mix(SI, SOFT, 0.35), NDOPE, 0.75 * fill), None, 14, 0, k, shadow=False)
    prev = x0
    blocks = []
    for a, b in opens + [(x1, x1)]:
        if a > prev: blocks.append((prev, a))
        prev = b
    kr = k * (1 - prog(T, 6.6, 7.2))
    for a, b in blocks:
        S.box(d, (a, 500, b, 560), RESIST, None, 6, 0, kr, shadow=False)
    S.text(d, (700, 530), "resist", 28, S.ON_ACCENT, "Bold", "mm", k=kr)
    if 1.2 < T < 6.4:
        kb = kin(T, 1.2) * (1 - prog(T, 6.0, 6.4))
        for j in range(26):
            u = (t * 1.3 + j * 0.137) % 1
            x = x0 + 40 + (x1 - x0 - 80) * ((j * 0.383) % 1)
            inside = any(a < x < b for a, b in opens)
            yend = 620 if inside else 500
            y = 260 + (yend - 260) * u
            dot(d, (x, y), 8, NDOPE, kb * (1 - 0.3 * u))
        S.text(d, (700, 290), "ion beam", 32, NDOPE, "Bold", "mm", k=kb)
    if T > 7.2:
        g = kin(T, 7.2) * (1 - prog(T, 9.6, 10.4))
        S.box(d, (x0 - 10, 820, x1 + 10, 850), mix(S.BG, BAD, 0.6 + 0.3 * math.sin(t * 6)), None, 10, 0, g, shadow=False)
        S.text(d, (700, 455), "a quick burst of heat", 34, BAD, "Bold", "mm", k=g)
    items = [("Ion implanter", "fires atoms at set doses", NDOPE, 1.0), ("Phosphorus or boron", "changes how it conducts", S.ACCENT, 3.4),
             ("Resist blocks", "only open areas get dosed", RESIST, 5.0), ("Heat", "repairs the crystal", BAD, 7.4)]
    for i, (a, b, col, st) in enumerate(items):
        kk = kin(T, st)
        if kk <= 0.01: continue
        card(d, 1300, 260 + i * 150 + drop(T, st, 30), 500, 132, a, b, col, kk, 36, 26)

def s_fin(d, t, dur):
    S.chrome(d, step_title(5, "TRANSISTORS"), "Wrap the gate around", "Modern channels stand up as fins, or stacked sheets, and the gate wraps around them for tighter control.", t, dur)
    T = tl(t, dur)
    cols = [("FLAT", "gate on 1 side", 0.4), ("FIN", "gate on 3 sides", 2.8), ("STACKED SHEETS", "gate all around", 5.2)]
    for i, (title, sub, st) in enumerate(cols):
        kk = kin(T, st)
        if kk <= 0.01: continue
        x = 130 + i * 565
        oy = drop(T, st, 30)
        panel(d, (x, 250 + oy, x + 535, 830 + oy), title, NDOPE, kk, 28)
        cx, base = x + 267, 700 + oy
        S.box(d, (x + 40, base, x + 495, base + 70), mix(SI, SOFT, 0.35), None, 10, 0, kk, shadow=False)
        S.box(d, (x + 40, base - 16, x + 495, base), OXIDE, None, 4, 0, kk, shadow=False)
        if i == 0:
            S.box(d, (cx - 160, base - 26, cx + 160, base), NDOPE, None, 6, 0, kk, shadow=False)
            S.box(d, (cx - 160, base - 130, cx + 160, base - 36), GATE, None, 14, 0, kk)
            S.box(d, (cx - 160, base - 36, cx + 160, base - 26), OXIDE, None, 2, 0, kk, shadow=False)
        elif i == 1:
            S.box(d, (cx - 140, base - 290, cx + 140, base - 16), GATE, None, 20, 0, kk)
            S.box(d, (cx - 46, base - 230, cx + 46, base - 16), OXIDE, None, 10, 0, kk, shadow=False)
            S.box(d, (cx - 34, base - 220, cx + 34, base - 16), NDOPE, None, 8, 0, kk, shadow=False)
        else:
            S.box(d, (cx - 160, base - 330, cx + 160, base - 16), GATE, None, 20, 0, kk)
            for j in range(3):
                y = base - 90 - j * 85
                S.box(d, (cx - 112, y - 30, cx + 112, y + 30), OXIDE, None, 12, 0, kk, shadow=False)
                S.box(d, (cx - 100, y - 20, cx + 100, y + 20), NDOPE, None, 8, 0, kk, shadow=False)
        S.text(d, (cx, 330 + oy), sub, 32, S.TXT, "Bold", "mm", k=kk)
    S.pill(d, (700, 855), "cross-section across the channel · blue = channel, dark = gate", 22, S.LINE, kin(T, 1.2))
    if T > 8.0:
        stamp(d, (1640, 852), "LESS LEAKAGE", OK, 34, 3, kin(T, 8.0), popk(T, 8.0))

def s_scale(d, t, dur):
    S.chrome(d, step_title(5, "TRANSISTORS"), "How small is “3 nm”?", "“3 nm” is a generation name, not the size of any one part. Key features are tens of nm: far narrower than a hair.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    S.box(d, (130, 260, 700, 840), S.PANEL, None, 26, 0, k)
    S.text(d, (415, 420), "“3 nm”", 120, S.TXT, "Bold", "mm", k=k)
    S.text(d, (415, 540), "a generation name", 40, LIGHT, "Bold", "mm", k=kin(T, 1.4))
    S.text(d, (415, 600), "not the size of", 34, S.DIM, "Bold", "mm", k=kin(T, 2.2))
    S.text(d, (415, 645), "any one part", 34, S.DIM, "Bold", "mm", k=kin(T, 2.2))
    if T > 2.8: stamp(d, (415, 760), "IT'S A LABEL", HOT, 36, -4, kin(T, 2.8), popk(T, 2.8))
    kp = kin(T, 3.6)
    panel(d, (760, 260, 1800, 840), "SIZES, LOG SCALE (ROUGH)", S.DIM, kp, 26)
    rows = [("Human hair", "~50,000–100,000 nm", 4.9, (176, 132, 96), 4.0), ("Key chip features", "tens of nm", 1.5, NDOPE, 5.2),
            ("Silicon atoms apart", "about 0.2 nm", -0.7, SI, 6.4)]
    for i, (a, b, lg, col, st) in enumerate(rows):
        kk = kin(T, st)
        if kk <= 0.01: continue
        y = 360 + i * 150
        S.text(d, (800, y), a, 34, S.TXT, "Bold", "lm", k=kk)
        S.text(d, (800, y + 45), b, 28, S.DIM, "SemiBold", "lm", k=kk)
        L = (lg + 1.2) / 6.2 * 590 * prog(T, st, st + 1.0)
        S.box(d, (1170, y - 6, 1170 + max(12, L), y + 40), col, None, 10, 0, kk, shadow=False)
    S.text(d, (1280, 800), "a phone chip: billions of transistors", 32, S.HILITE, "Bold", "mm", k=kin(T, 8.0))

# ---------- STEP 6: WIRING ----------
def s_wires(d, t, dur):
    S.chrome(d, step_title(6, "WIRE IT UP"), "A city of copper above", "Above the transistors: often more than ten layers of copper wires, linked by tiny vias. Fine at the bottom, thick on top.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    x0, x1 = 150, 1200
    S.box(d, (x0, 790, x1, 860), mix(SI, SOFT, 0.35), None, 10, 0, k)
    for j in range(16):
        gx = x0 + 30 + j * 65
        S.box(d, (gx, 760, gx + 26, 790), GATE, None, 4, 0, k, shadow=False)
    S.text(d, (x1 + 20, 800), "transistors", 28, S.TXT, "Bold", "lm", k=k)
    layers = [(16, 22, 742), (16, 22, 704), (12, 26, 662), (12, 30, 614), (8, 36, 558), (6, 44, 490), (4, 56, 408), (3, 70, 310)]
    nl = int(prog(T, 1.0, 7.0) * len(layers) + 0.999)
    rng = np.random.default_rng(2)
    for li, (n, h, y) in enumerate(layers[:nl]):
        kk = kin(T, 1.0 + li * 0.75)
        S.box(d, (x0, y - h / 2 - 6, x1, y + h / 2 + 6), mix(S.PANEL, OXIDE, 0.25), None, 4, 0, kk * 0.9, shadow=False)
        pitch = (x1 - x0) / n
        for j in range(n):
            wx = x0 + j * pitch + pitch * 0.18
            S.box(d, (wx, y - h / 2, wx + pitch * 0.64, y + h / 2), COPPER, None, max(2, int(h / 5)), 0, kk, shadow=False)
            if li > 0 and rng.random() < 0.5:
                vy0 = layers[li - 1][2]
                S.box(d, (wx + pitch * 0.25, y, wx + pitch * 0.38, vy0), mix(COPPER, DARK, 0.2), None, 2, 0, kk, shadow=False)
    S.text(d, (x1 + 20, 720), "finest wires", 28, S.DIM, "Bold", "lm", k=kin(T, 2.0))
    S.text(d, (x1 + 20, 310), "thickest wires", 28, S.DIM, "Bold", "lm", k=kin(T, 7.0))
    items = [("10+ layers", "of copper wiring", COPPER, 5.0), ("Vias", "tiny plugs between layers", mix(COPPER, DARK, 0.2), 7.4)]
    for i, (a, b, col, st) in enumerate(items):
        kk = kin(T, st)
        if kk <= 0.01: continue
        card(d, 1430, 400 + i * 200 + drop(T, st, 30), 370, 170, a, b, col, kk, 38, 26)
    S.pill(d, (1615, 830), "simplified cross-section", 22, S.LINE, kin(T, 1.0))

def s_damascene(d, t, dur):
    S.chrome(d, step_title(6, "WIRE IT UP"), "Fill the trenches, polish flat", "Etch trenches in the insulator, cover everything in copper, then polish the top flat. That polish is called CMP.", t, dur)
    T = tl(t, dur)
    for i, (title, st) in enumerate((("1 · ETCH TRENCHES", 0.4), ("2 · FILL WITH COPPER", 3.0), ("3 · POLISH FLAT (CMP)", 5.8))):
        kk = kin(T, st)
        if kk <= 0.01: continue
        x = 130 + i * 565
        oy = drop(T, st, 30)
        panel(d, (x, 260 + oy, x + 535, 820 + oy), title, [OXIDE, COPPER, OK][i], kk, 26)
        bx0, bx1, by0, by1 = x + 40, x + 495, 500 + oy, 720 + oy
        S.box(d, (bx0, by0, bx1, by1), mix(OXIDE, S.PANEL, 0.2), None, 6, 0, kk, shadow=False)
        trenches = [(bx0 + 60, bx0 + 150), (bx0 + 200, bx0 + 260), (bx0 + 320, bx0 + 400)]
        for a, b in trenches:
            if i == 0:
                S.box(d, (a, by0, b, by0 + 110), S.PANEL, None, 4, 0, kk, shadow=False)
            else:
                S.box(d, (a, by0, b, by0 + 110), COPPER, None, 4, 0, kk, shadow=False)
        if i == 1:
            S.box(d, (bx0, by0 - 70, bx1, by0 + 4), COPPER, None, 14, 0, kk, shadow=False)
        if i == 2:
            u = (t * 0.8) % 1
            px = bx0 + (bx1 - bx0 - 160) * (0.5 + 0.5 * math.sin(t * 1.5))
            S.box(d, (px, by0 - 80, px + 160, by0 - 10), (150, 150, 168), None, 14, 0, kk)
            S.text(d, (px + 80, by0 - 45), "pad", 26, (250, 250, 255), "Bold", "mm", k=kk)
        S.text(d, (x + 267, 770 + oy), ["insulator with trenches", "copper over everything", "copper only in trenches"][i], 28, S.DIM, "Bold", "mm", k=kk)
    if T > 8.6:
        stamp(d, (960, 845), "FLAT FOR THE NEXT LAYER", OK, 34, -3, kin(T, 8.6), popk(T, 8.6))

def s_count(d, t, dur):
    S.chrome(d, step_title(6, "WIRE IT UP"), "Add it all up", "Over a thousand steps for the most advanced chips, a few months in the fab, and dozens of layers lined up to a few nm.", t, dur)
    T = tl(t, dur)
    items = [("1,000+", "steps for advanced chips", HOT), ("A few months", "from bare wafer to chips", S.ACCENT),
             ("Dozens", "of patterned layers", LIGHT), ("A few nm", "layer-to-layer alignment", OK)]
    for i, (a, b, col) in enumerate(items):
        st = 0.6 + i * 1.5
        kk = kin(T, st)
        if kk <= 0.01: continue
        x = 180 + (i % 2) * 800
        y = 255 + (i // 2) * 290 + drop(T, st, 40)
        S.box(d, (x, y, x + 760, y + 250), S.PANEL, None, 26, 0, kk)
        S.box(d, (x, y, x + 26, y + 250), col, None, 10, 0, kk, shadow=False)
        S.text(d, (x + 70, y + 100), a, 80, col, "Bold", "lm", k=kk)
        S.text(d, (x + 70, y + 190), b, 36, S.DIM, "SemiBold", "lm", k=kk)
    S.pill(d, (960, 860), "typical figures; they vary by chip and factory", 22, S.LINE, kin(T, 7.0))

# ---------- STEP 7: TEST AND PACKAGE ----------
def s_test(d, t, dur):
    S.chrome(d, step_title(7, "TEST AND PACKAGE"), "Test every chip on the wafer", "A probe card touches each chip's pads and runs quick tests. Failures are marked. The share that work is the yield.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    n = 9
    probed = int(prog(T, 1.6, 8.0) * 61)
    bad = {5, 13, 22, 40, 47, 58}
    cells = wafer(d, (560, 545), 285, k, n=n,
                  colf=lambda i, j, idx: (mix(SI_D, BAD, 0.85) if idx in bad else mix(SI_D, OK, 0.8)) if idx < probed else None)
    if cells and 1.6 < T < 8.2:
        i, j, x0, y0 = cells[min(probed, len(cells) - 1)]
        s = 2 * 285 * 0.9 / n
        cx, cy = x0 + s / 2, y0 + s / 2
        S.box(d, (cx - 60, cy - 150, cx + 60, cy - 70), DARK, None, 12, 0, k)
        for q in range(4):
            S.line(d, [(cx - 45 + q * 30, cy - 70), (cx - 30 + q * 20, cy - 12)], (200, 200, 210), 3, k)
    S.text(d, (560, 860), "green = passed · red = failed (example)", 26, S.DIM, "Bold", "mm", k=kin(T, 2.4))
    kp = kin(T, 4.6)
    panel(d, (1040, 260, 1800, 840), "YIELD", OK, kp, 30)
    S.text(d, (1420, 400), "working chips", 40, S.TXT, "Bold", "mm", k=kp)
    S.line(d, [(1200, 450), (1640, 450)], S.TXT, 5, kp)
    S.text(d, (1420, 500), "all chips", 40, S.TXT, "Bold", "mm", k=kp)
    tot = min(probed, len(cells) if cells else 1)
    good = sum(1 for q in range(tot) if q not in bad)
    if tot > 0:
        S.text(d, (1420, 640), f"{good} / {tot}", 80, OK, "Bold", "mm", k=kin(T, 5.2), mono=True)
    S.text(d, (1420, 760), "one of the most watched numbers", 30, S.DIM, "Bold", "mm", k=kin(T, 7.0))

def s_package(d, t, dur):
    S.chrome(d, step_title(7, "TEST AND PACKAGE"), "Cut apart, then packaged", "The wafer is cut into dies. Each good die is joined to a package by solder bumps or fine wires, then covered.", t, dur)
    T = tl(t, dur)
    ka = kin(T, 0.3)
    panel(d, (120, 250, 640, 860), "1 · CUT APART", SI_D, ka, 26)
    wafer(d, (380, 560), 210, ka, n=7, lines=prog(T, 0.8, 3.0))
    S.text(d, (380, 820), "a saw or a laser", 28, S.DIM, "Bold", "mm", k=ka)
    kb = kin(T, 3.2)
    panel(d, (680, 250, 1240, 860), "2 · JOIN TO A PACKAGE", COPPER, kb, 26)
    flip = prog(T, 3.6, 5.6)
    dx, dy = 960, 380 + 240 * flip
    S.box(d, (760, 700, 1160, 740), (58, 120, 90), None, 8, 0, kb)
    if kb > 0.01:
        S.box(d, (dx - 120, dy - 30, dx + 120, dy + 30), SI_D, None, 8, 0, kb)
        for q in range(7):
            dot(d, (dx - 96 + q * 32, dy + 40), 10, (190, 190, 200), kb, )
    S.text(d, (960, 800), "tiny solder bumps", 28, S.DIM, "Bold", "mm", k=kin(T, 4.0))
    S.text(d, (960, 320), "die", 30, S.TXT, "Bold", "mm", k=kb * (1 - flip))
    kc = kin(T, 6.4)
    panel(d, (1280, 250, 1800, 860), "3 · COVER IT", OK, kc, 26)
    chip_pkg(d, (1540, 540), 300, kc)
    S.text(d, (1540, 760), "lid spreads the heat", 28, S.DIM, "Bold", "mm", k=kc)

def s_bins(d, t, dur):
    S.chrome(d, step_title(7, "TEST AND PACKAGE"), "Test again, sort, ship", "Chips from one wafer differ slightly, so faster or more efficient ones can be sold as higher grades: binning.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    bins = [("higher grade", OK, 280), ("standard", S.ACCENT, 560), ("reject", BAD, 840)]
    S.box(d, (150, 360, 950, 390), DARK, None, 10, 0, k, shadow=False)
    for i, (lab, col, x) in enumerate(bins):
        kk = kin(T, 0.6 + i * 0.3)
        S.box(d, (x - 110, 620, x + 110, 820), col, None, 20, 0, kk)
        S.text(d, (x, 860), lab, 30, S.TXT, "Bold", "mm", k=kk)
    seq = [0, 1, 1, 0, 1, 2, 1, 0]
    for j in range(8):
        st = 1.4 + j * 0.8
        u = prog(T, st, st + 1.6)
        if u <= 0 or u >= 1: continue
        tx = bins[seq[j]][2]
        x = 150 + (tx - 150) * min(1, u * 1.4)
        y = 330 if u < 0.7 else 330 + (720 - 330) * prog(u, 0.7, 1.0)
        chip_pkg(d, (x, y), 70, kin(T, st))
    kd = kin(T, 6.0)
    panel(d, (1040, 260, 1800, 860), "OFF TO WORK", S.HILITE, kd, 28)
    phone_icon(d, (1180, 540), 220, kd)
    laptop_icon(d, (1440, 560), 220, kin(T, 6.6))
    car_icon(d, (1660, 580), 200, kin(T, 7.2))
    S.text(d, (1420, 780), "phones, laptops, cars...", 32, S.DIM, "Bold", "mm", k=kin(T, 7.6))

def s_recap(d, t, dur):
    S.chrome(d, "RECAP", "Rock to chip", "Purify. Grow one crystal. Slice wafers. Print with light, again and again. Build and wire transistors. Test and package.", t, dur)
    T = tl(t, dur)
    cards = [("1", "Purify", "quartz to nine nines silicon", HOT), ("2", "One crystal", "pulled from the melt", SI),
             ("3", "Wafers", "sliced, polished, in a clean room", SI_D), ("4", "Print with light", "mask, expose, etch: repeat", LIGHT),
             ("5", "Transistors + wires", "billions, joined by copper", NDOPE), ("6", "Test and package", "cut, mounted, sorted", OK)]
    for i, (n, a, b, c) in enumerate(cards):
        st = 0.4 + i * 1.1
        k = kin(T, st)
        if k <= 0.01: continue
        col, row = i % 3, i // 3
        x, y = 150 + col * 550, 270 + row * 270 + drop(T, st, 50)
        S.box(d, (x, y, x + 510, y + 230), S.PANEL, None, 24, 0, k)
        S.circle(d, (x + 70, y + 70), 40 * max(0.01, popk(T, st + 0.1)), c, None, k=k)
        S.text(d, (x + 70, y + 70), n, 38, S.ON_ACCENT, "Bold", "mm", k=k)
        S.text(d, (x + 125, y + 70), a, 38, S.TXT, "Bold", "lm", k=k)
        S.text(d, (x + 40, y + 165), b, 28, S.DIM, "SemiBold", "lm", k=k)

def s_end(d, t, dur):
    T = tl(t, dur)
    k = kin(T, 0.3, 0.6)
    S.pill(d, (W // 2, 230 + drop(T, 0.3, 30)), "NEXT EPISODE", 30, S.ACCENT, k)
    S.text(d, (W // 2, 330), "How does your phone know which way is up?", 62, S.TXT, "Bold", "mm", k=kin(T, 0.8, 0.6))
    ke = kin(T, 1.8)
    ang = 0.5 * math.sin(t * 1.2)
    c = (960, 600)
    w, h = 150, 300
    pts = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
    rot = [(c[0] + x * math.cos(ang) - y * math.sin(ang), c[1] + x * math.sin(ang) + y * math.cos(ang)) for x, y in pts]
    poly(d, rot, DARK, ke)
    S.arrow(d, (1240, 760), (1240, 470), S.HILITE, 10, kin(T, 2.6))
    S.text(d, (1280, 600), "up", 44, S.HILITE, "Bold", "lm", k=kin(T, 2.6))
    S.text(d, (W // 2, 900), "Subscribe so you don't miss it", 40, S.TXT, "SemiBold", "mm", k=kin(T, 3.4))

SCENES = [("01_hook", s_hook, 12), ("02_route", s_route, 12),
          ("03_quartz", s_quartz, 12), ("04_furnace", s_furnace, 12), ("05_purer", s_purer, 12),
          ("06_crystal", s_crystal, 12), ("07_pull", s_pull, 12), ("08_ingot", s_ingot, 12),
          ("09_slice", s_slice, 12), ("10_clean", s_clean, 12), ("11_batch", s_batch, 12),
          ("12_loop", s_loop, 12), ("13_expose", s_expose, 12), ("14_etch", s_etch, 12), ("15_wave", s_wave, 12), ("16_euv", s_euv, 12),
          ("17_switch", s_switch, 12), ("18_dope", s_dope, 12), ("19_fin", s_fin, 12), ("20_scale", s_scale, 12),
          ("21_wires", s_wires, 12), ("22_damascene", s_damascene, 12), ("23_count", s_count, 12),
          ("24_test", s_test, 12), ("25_package", s_package, 12), ("26_bins", s_bins, 12),
          ("27_recap", s_recap, 12), ("28_end", s_end, 8)]

NARRATION = {
 "01_hook": "The chip in your phone holds billions of tiny switches, each far too small to see. Nobody assembled them one by one. They were printed, with light, onto a disc of almost perfectly pure silicon. And that silicon started out as rock. So what happens on the way from rock to chip? Let's follow it.",
 "02_route": "Here's the route. First, we purify the silicon. Then we grow it into one giant crystal, and slice it into wafers. Next comes the clever part: printing patterns with light, layer after layer, to build the transistors, and then wire them up. Finally, every chip is tested, cut out, and packaged.",
 "03_quartz": "Step one. Silicon is the second most common element in Earth's crust, after oxygen. But you never find it on its own. It's locked up with oxygen, as silicon dioxide. That's quartz, the mineral that makes up most sand. Chip makers don't actually scoop up beach sand, though. They start from very pure quartz rock.",
 "04_furnace": "First, the oxygen has to go. The quartz is heated with carbon, in an electric arc furnace, at around two thousand degrees Celsius. The carbon pulls the oxygen away, leaving liquid silicon that's about ninety-eight to ninety-nine percent pure. That's good enough for metal alloys. But for chips, it's nowhere near pure enough.",
 "05_purer": "So the silicon is turned into a liquid chemical called trichlorosilane, which can be distilled, again and again, to remove impurities. Then it's broken down on hot silicon rods, which slowly grow thicker. The result is polysilicon that's ninety-nine point nine nine nine nine nine nine nine percent pure, or better. Nine nines. That's about one stray atom in a billion.",
 "06_crystal": "Step two. But pure isn't enough. Polysilicon is made of countless tiny crystals, jumbled together, and the boundaries between them would wreck a transistor. Chips need a single crystal, where every atom sits in one perfect, repeating pattern, all the way across.",
 "07_pull": "This is the Czochralski method. The polysilicon is melted in a quartz crucible, at just over fourteen hundred degrees. A small seed crystal is dipped into the melt, then pulled upward very slowly, while it turns. Silicon atoms freeze onto it, copying the seed's pattern exactly, and the crystal grows wider and longer as it rises.",
 "08_ingot": "Many hours later, out comes an ingot: one single crystal, often three hundred millimetres across, and longer than a metre. A tiny, carefully measured amount of boron or phosphorus is usually added to the melt, to set how the silicon conducts. Thousands of chips will come from this one crystal.",
 "09_slice": "Step three. The ingot is ground into a perfect cylinder. Then a wire saw, with many wires side by side, slices it into thin discs called wafers, each less than a millimetre thick. A small notch marks the direction of the crystal. Then each wafer is polished, until it's flatter and smoother than a mirror.",
 "10_clean": "From here on, everything happens in a clean room. A single speck of dust can be far bigger than the patterns being printed, and would ruin a chip. So the air is filtered constantly, and is far cleaner than a hospital operating room. People wear full-body suits, and wafers travel in sealed pods, carried by robots on overhead tracks.",
 "11_batch": "And here's the big idea. Chips aren't made one at a time. Each wafer holds a grid of identical chips, often hundreds of them, and every step that follows is done to the whole wafer at once. That's how something so complex can still be affordable.",
 "12_loop": "Step four: printing with light. It's called photolithography, and it's really a loop. Add a thin layer. Coat it with a light-sensitive material, called photoresist. Shine a pattern of light onto it. Develop it, to wash away the parts the light changed. Etch the layer where it's uncovered. Then strip off the resist. And repeat, dozens of times.",
 "13_expose": "Let's zoom in on the exposure. Ultraviolet light shines through a mask, a plate carrying the pattern for one layer. A system of lenses then shrinks that pattern, often four times, and focuses it onto the wafer. The machine steps across the wafer, printing the same pattern again and again, one patch at a time.",
 "14_etch": "Here's that loop in cross-section. The light changes the resist wherever it lands, and a developer washes those parts away. Now the film underneath is uncovered, in exactly the shape of the pattern. A plasma etch eats into the uncovered film, while the resist protects the rest. Strip off the resist, and the pattern is carved into the layer.",
 "15_wave": "How fine can you print? That depends on the wavelength of the light. Shorter wavelength, finer detail. So chip makers moved deeper into the ultraviolet. Deep ultraviolet, at a hundred and ninety-three nanometres, is the workhorse. Putting water between the lens and the wafer sharpens it further, and for the finest layers, a pattern can be printed in several passes.",
 "16_euv": "And for the very finest layers, the most advanced chips use extreme ultraviolet light, at thirteen and a half nanometres. This light is absorbed by almost everything, even air. So it all happens in a vacuum, and lenses are replaced by ultra-smooth mirrors. The light comes from tiny droplets of molten tin, blasted by a powerful laser into a glowing plasma.",
 "17_switch": "Step five: the transistors. Here, a transistor is a tiny switch with three parts: a source, a drain, and a gate, sitting on a very thin insulating layer. Put a voltage on the gate, and a thin channel forms underneath, so current can flow from source to drain. Take the voltage away, and the switch turns off.",
 "18_dope": "To make the source and drain, the wafer goes into an ion implanter. It fires atoms like phosphorus or boron into the silicon, at carefully controlled energies and doses. Resist blocks the beam where it isn't wanted. Then a quick burst of heat repairs the crystal, and lets those atoms settle into place.",
 "19_fin": "Modern transistors aren't flat any more. The channel stands up as a thin fin, and the gate wraps around three sides of it. In the newest chips, the channel is a stack of thin sheets, with the gate wrapped all the way around each one. More grip means better control, so the switch leaks less when it's off.",
 "20_scale": "You've probably heard names like five nanometre, or three nanometre. Those are generation names, not the size of any one part of the transistor. Many key features are tens of nanometres across. That's still thousands of times narrower than a human hair. And a phone chip packs in billions of these switches.",
 "21_wires": "Step six: wiring them up. Billions of switches are useless until they're connected. So above the transistors, the fab builds a stack of copper wiring, often more than ten layers deep, with insulator in between, and tiny vertical plugs, called vias, joining one layer to the next. The finest wires are at the bottom, and they get thicker towards the top.",
 "22_damascene": "Copper is hard to etch cleanly, so it's laid in a clever way. First, trenches are etched into the insulator. Then copper is deposited over everything, filling the trenches. Finally, the top is polished flat, leaving copper only in the trenches. That polishing step is called C M P, and it also keeps each layer flat for the next one.",
 "23_count": "Add it all up, and the most advanced chips take over a thousand individual steps, and a few months in the factory, from bare wafer to finished chips. That's dozens of patterned layers, each one lined up with the layers beneath it to within a few nanometres.",
 "24_test": "Step seven. Before anything is cut, a probe card touches the tiny pads on every chip, and runs quick electrical tests. Chips that fail are recorded, and later thrown away. The share of chips that work is called the yield, and it's one of the most closely watched numbers in the whole factory.",
 "25_package": "Then the wafer is cut apart, with a saw or a laser, into individual chips, called dies. Each good die is mounted onto a package, which connects its microscopic pads to much larger contacts, using tiny solder bumps or fine wires. A cover goes on top to protect it, and to help spread the heat.",
 "26_bins": "Finally, the packaged chips are tested again, and sorted. Chips from the same wafer don't all turn out exactly the same, so ones that run faster, or use less power, can be sold as higher grades. This is called binning. And then they're off to work, in phones, laptops, cars, and much more.",
 "27_recap": "Let's recap! Quartz is turned into silicon that's nine nines pure. It's grown into one giant crystal, and sliced into wafers. Light prints each layer through a mask, again and again. Implants and fins build billions of transistors, and layers of copper wire them up. Then every chip is tested, cut out, and packaged.",
 "28_end": "Next episode: how does your phone know which way is up? Subscribe so you don't miss it!",
}
OUTPUT = "how_computer_chips_are_made_ep27_narrated.mp4"

def render(name, fn, dur): S.render_to("ep27", name, fn, dur)

if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(S.preview("ep27", SCENES))
