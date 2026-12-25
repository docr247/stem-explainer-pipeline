"""Tech 101, episode 54: How does an infrared space telescope stay cold enough to see?
(why heat glows in infrared, a sunshield with layers, a far-away orbit, radiators and coolers).
Style: paper. Format: deep-dive (step by step)."""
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
HEAT = S.BAD             # heat, warm glow
COLD = S.BLUE            # cold, the dark sky
SUNC = S.HILITE          # sunlight
SIG = S.EXTRA            # faint infrared light from the sky (the signal)
ORBIT = S.ACCENT         # orbits, distances
GOLD = (210, 160, 46)
SHIELD = (168, 160, 206)
DARK = (58, 58, 76)
SKY = (44, 48, 78)
EARTHC = (60, 128, 214)
LAND = (84, 172, 96)
MOONC = (176, 176, 186)

# ---------------- timing helpers ----------------
BASE = 12.0
def tl(t, dur): return t * BASE / max(dur, 1e-6)
def kin(T, a, d=0.45): return prog(T, a, a + d)
def drop(T, a, dist=60): return (1 - pop(T, a, a + 0.6)) * dist
def popk(T, a, d=0.55): return pop(T, a, a + d)
def step_title(n, name): return f"STEP {n} · {name}"

# ---------------- physics used on screen (all computed here) ----------------
C2 = 14388.0      # second radiation constant, µm·K
WIEN = 2898.0     # Wien's displacement constant, µm·K
SIGMA = 5.670e-8  # Stefan-Boltzmann constant, W/m²/K⁴
SOLAR = 1361.0    # sunlight near Earth, W/m² (typical value)
def planck(lam_um, T):
    x = C2 / (lam_um * T)
    return 0.0 if x > 700 else 1.0 / lam_um ** 5 / (math.exp(x) - 1.0)
def peak_um(T): return WIEN / T
P_SUN, P_YOU, P_ROOM, P_SCOPE, P_MIRI = (peak_um(T) for T in (5800, 310, 300, 40, 7))
assert abs(P_SUN - 0.50) < 0.01 and abs(P_YOU - 9.35) < 0.01 and abs(P_SCOPE - 72.45) < 0.01
R10 = planck(10, 300) / planck(10, 40)            # ~3.5e13 at 10 µm
assert 3.4e13 < R10 < 3.6e13
SB = (300 / 40) ** 4                               # ~3,164
T_EQ = (SOLAR / (4 * SIGMA)) ** 0.25               # ~278 K for a spinning black ball near Earth
assert 277 < T_EQ < 279
L2_KM, MOON_KM = 1.5e6, 384_400
L2_X_MOON = L2_KM / MOON_KM                        # ~3.9
SOLAR_KM = 1.5e8                                   # Sun-Earth distance (approx.)

def r10_text():
    e = int(math.floor(math.log10(R10)))
    return f"{R10 / 10 ** e:.1f} × 10^{e}"

# ---------------- drawing helpers ----------------
def sun(d, c, r, k, t=0.0, st=None):
    st = st or S
    if k <= 0.01: return
    for q in range(12):
        a = q / 12 * 2 * math.pi + t * 0.3
        st.line(d, [(c[0] + r * 1.15 * math.cos(a), c[1] + r * 1.15 * math.sin(a)),
                    (c[0] + r * 1.45 * math.cos(a), c[1] + r * 1.45 * math.sin(a))], SUNC, max(4, int(r * 0.08)), k)
    st.circle(d, c, r, SUNC, None, k=k)
    st.circle(d, c, r * 0.72, mix(SUNC, (255, 230, 120), 0.6), None, k=k, shadow=False)

def earth(d, c, r, k, st=None):
    st = st or S
    if k <= 0.01: return
    st.circle(d, c, r, EARTHC, None, k=k)
    for (ox, oy, rr) in ((-0.3, -0.25, 0.32), (0.25, 0.2, 0.28), (0.35, -0.35, 0.16), (-0.2, 0.42, 0.18)):
        st.circle(d, (c[0] + ox * r, c[1] + oy * r), rr * r, LAND, None, k=k, shadow=False)

def moon(d, c, r, k, st=None):
    st = st or S
    if k <= 0.01: return
    st.circle(d, c, r, MOONC, None, k=k)
    for (ox, oy, rr) in ((-0.3, -0.2, 0.22), (0.3, 0.25, 0.18)):
        st.circle(d, (c[0] + ox * r, c[1] + oy * r), rr * r, mix(MOONC, DARK, 0.2), None, k=k, shadow=False)

def wavy(d, a, b, col, k, amp=10, wl=40, phase=0.0, width=5, head=True, st=None, frac=1.0):
    """A wavy 'light ray' from a to b (drawn up to frac of its length)."""
    st = st or S
    if k <= 0.01 or frac <= 0.01: return
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
    nx, ny = -uy, ux
    n = max(8, int(L / 6))
    pts = []
    for i in range(int(n * clamp(frac)) + 1):
        s_ = L * i / n
        taper = min(1.0, s_ / 30, (L - s_) / 30 + 0.2)
        w = amp * math.sin(2 * math.pi * s_ / wl - phase) * taper
        pts.append((a[0] + ux * s_ + nx * w, a[1] + uy * s_ + ny * w))
    st.line(d, pts, col, width, k)
    if head and frac >= 0.99:
        hl = 12 + width * 1.6
        ang = math.atan2(uy, ux)
        p = [b, (b[0] - hl * math.cos(ang - .45), b[1] - hl * math.sin(ang - .45)),
             (b[0] - hl * math.cos(ang + .45), b[1] - hl * math.sin(ang + .45))]
        d.polygon(p, fill=st.fade(col, k))

def thermo(d, x, ytop, h, frac, col, k, st=None):
    st = st or S
    if k <= 0.01: return
    st.box(d, (x - 24, ytop, x + 24, ytop + h), st.PANEL, DARK, 24, 3, k)
    st.circle(d, (x, ytop + h + 22), 40, st.PANEL, DARK, 3, k=k)
    fh = (h - 30) * clamp(frac)
    d.rounded_rectangle([x - 12, ytop + h - fh, x + 12, ytop + h + 10], 12, fill=st.fade(col, k))
    st.circle(d, (x, ytop + h + 22), 30, col, None, k=k, shadow=False)
    for q in range(5):
        yy = ytop + 30 + q * (h - 60) / 4
        st.line(d, [(x + 26, yy), (x + 40, yy)], DARK, 3, k)

def layer_y(i, x, cx, cy, s, spread=1.0):
    """y of sunshield layer i (0 = sun-facing, bottom) at x; gaps widen towards the edges."""
    u = abs(x - cx) / (320 * s)
    return cy + (2 - i) * 13 * s * (1 + 1.6 * spread * u * u)

def shield_layers(d, cx, cy, s, k, cols=None, half=320, st=None):
    st = st or S
    for i in range(5):
        col = cols[i] if cols else mix(mix(HEAT, SHIELD, 0.55), mix(COLD, SHIELD, 0.4), i / 4)
        xs = np.linspace(cx - half * s, cx + half * s, 24)
        st.line(d, [(x, layer_y(i, x, cx, cy, s)) for x in xs], col, max(3, int(6 * s)), k)

def scope_side(d, cx, cy, s, k, t=0.0, glow=0.0, shield_cols=None, bus=True, st=None):
    """Side view of a generic infrared space telescope: 5-layer sunshield (sun below), mirror on top."""
    st = st or S
    if k <= 0.01: return
    if glow > 0.01:
        for q in range(10):
            a = q / 10 * 2 * math.pi + 0.3
            r0, r1 = 230 * s, 330 * s
            ox, oy = cx, cy - 250 * s
            wavy(d, (ox + r0 * math.cos(a), oy + r0 * math.sin(a) * 0.9), (ox + r1 * math.cos(a), oy + r1 * math.sin(a) * 0.9),
                 HEAT, k * glow, 6 * s, 22 * s, t * 8, max(3, int(4 * s)), False, st)
    if bus:
        st.box(d, (cx - 230 * s, cy + 70 * s, cx - 80 * s, cy + 92 * s), COLD, None, 4, 0, k)      # solar panel
        for q in range(4):
            xx = cx - 230 * s + (q + 1) * 30 * s
            st.line(d, [(xx, cy + 70 * s), (xx, cy + 92 * s)], st.PANEL, 2, k)
        st.box(d, (cx - 75 * s, cy + 48 * s, cx + 75 * s, cy + 120 * s), DARK, None, int(10 * s), 0, k)  # warm electronics
    shield_layers(d, cx, cy, s, k, shield_cols, st=st)
    st.line(d, [(cx, cy - 30 * s), (cx, cy - 120 * s)], DARK, max(4, int(10 * s)), k)                 # tower
    st.box(d, (cx - 60 * s, cy - 175 * s, cx + 60 * s, cy - 120 * s), (120, 124, 146), None, int(8 * s), 0, k)  # instruments
    xs = np.linspace(-200, 200, 30)
    arc = [(cx + x * s, cy - 150 * s - 48 * s * (x / 200) ** 2) for x in xs]
    st.line(d, [(x, y + 8 * s) for x, y in arc], DARK, max(3, int(6 * s)), k)
    st.line(d, arc, GOLD, max(5, int(14 * s)), k)
    sec = (cx, cy - 430 * s)
    for ex in (-185, 185):
        st.line(d, [(cx + ex * s, cy - 190 * s), (sec[0] + ex * 0.08 * s, sec[1] + 10 * s)], DARK, max(2, int(4 * s)), k)
    st.box(d, (sec[0] - 30 * s, sec[1] - 6 * s, sec[0] + 30 * s, sec[1] + 10 * s), GOLD, None, int(6 * s), 0, k)

def hexmirror(d, c, R, k, st=None, col=GOLD):
    """Front view: 18 hexagonal segments around an empty centre."""
    st = st or S
    if k <= 0.01: return
    pts = []
    for q in range(-2, 3):
        for r in range(-2, 3):
            s_ = -q - r
            if max(abs(q), abs(r), abs(s_)) in (1, 2):
                pts.append((q, r))
    a = R / 4.6
    for q, r in pts:
        x = c[0] + a * 1.5 * q
        y = c[1] + a * math.sqrt(3) * (r + q / 2)
        hx = [(x + a * 0.94 * math.cos(math.pi / 3 * i), y + a * 0.94 * math.sin(math.pi / 3 * i)) for i in range(6)]
        poly(d, hx, col, k, shadow=True, st=st)
        poly(d, [(x + (px - x) * 0.6 - a * 0.1, y + (py - y) * 0.6 - a * 0.12) for px, py in hx],
             mix(col, (255, 240, 190), 0.35), k, shadow=False, st=st)

def galaxy(d, c, r, k, t=0.0, col=SIG, st=None):
    st = st or S
    if k <= 0.01: return
    for q in range(2):
        pts = []
        for i in range(40):
            u = i / 39
            a = q * math.pi + u * 3.4 + t * 0.2
            rr = r * (0.15 + 0.85 * u)
            pts.append((c[0] + rr * math.cos(a), c[1] + rr * 0.6 * math.sin(a)))
        st.line(d, pts, col, max(3, int(r * 0.12)), k)
    st.circle(d, c, r * 0.22, mix(col, (255, 255, 255), 0.4), None, k=k, shadow=False)

def chipbox(d, c, w, h, label, col, k, st=None, size=30):
    st = st or S
    if k <= 0.01: return
    x, y = c
    st.box(d, (x - w / 2, y - h / 2, x + w / 2, y + h / 2), col, None, 16, 0, k)
    st.text(d, c, label, size, st.ON_ACCENT, "Bold", "mm", k=k)

def numcircle(d, c, n, col, k, r=38):
    S.circle(d, c, r, col, None, k=k)
    S.text(d, c, str(n), int(r * 0.95), S.ON_ACCENT, "Bold", "mm", k=k)

# ================= scenes =================
def s_hook(d, t, dur):
    S.chrome(d, "", "A telescope that wears a sunshade", "Its sunny side can top 80 °C. Its shady side sits near −233 °C. Why does a telescope in cold space need all that?", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.2)
    sun(d, (200, 800), 80, kin(T, 0.4), t)
    for q in range(4):
        wavy(d, (290, 780 - q * 20), (560 + q * 110, 740), SUNC, kin(T, 0.8 + q * 0.2), 8, 34, t * 6, 4,
             frac=prog(T, 0.8 + q * 0.2, 1.8 + q * 0.2))
    scope_side(d, 760, 700, 0.95, kin(T, 0.3), t)
    kt = kin(T, 2.8)
    S.box(d, (1260, 260, 1820, 860), S.PANEL, None, 28, 0, kt)
    thermo(d, 1400, 340, 330, prog(T, 3.0, 4.6) * 0.92, HEAT, kt)
    S.text(d, (1400, 300), "sunny side", 30, HEAT, "Bold", "mm", k=kt)
    S.text(d, (1400, 800), "80 °C +", 52, HEAT, "Bold", "mm", k=kin(T, 4.4))
    thermo(d, 1680, 340, 330, 1 - prog(T, 5.0, 6.6) * 0.95, COLD, kin(T, 4.8))
    S.text(d, (1680, 300), "shady side", 30, COLD, "Bold", "mm", k=kin(T, 4.8))
    S.text(d, (1680, 800), "−233 °C", 52, COLD, "Bold", "mm", k=kin(T, 6.4))
    if T > 7.6:
        stamp(d, (520, 330), "ISN'T SPACE COLD ALREADY?", S.HILITE, 40, -4, kin(T, 7.6), popk(T, 7.6))

def s_cover(d, t, dur):
    S.chrome(d, "", "Six steps to a cold telescope", "Why heat is a problem, why space doesn't cool you for free, then the shield, the orbit, radiators and coolers.", t, dur)
    T = tl(t, dur)
    cards = [("1", "Everything glows", "heat is infrared light", HEAT), ("2", "Space isn't a fridge", "no air to carry heat", COLD),
             ("3", "The sunshield", "five thin layers", SHIELD), ("4", "The far orbit", "Sun, Earth, Moon behind", ORBIT),
             ("5", "Radiators + coolers", "dump the last heat", S.GOOD), ("6", "Follow the light", "one photon's trip", SIG)]
    for q, (n, a, b, c) in enumerate(cards):
        st = 0.4 + q * 1.0
        kk = kin(T, st)
        if kk <= 0.01: continue
        col, row = q % 3, q // 3
        x, y = 150 + col * 550, 280 + row * 270 + drop(T, st, 50)
        S.box(d, (x, y, x + 510, y + 230), S.PANEL, None, 24, 0, kk)
        numcircle(d, (x + 70, y + 70), n, c, kk, 40)
        S.text(d, (x + 125, y + 70), a, 40, S.TXT, "Bold", "lm", k=kk)
        S.text(d, (x + 40, y + 165), b, 30, S.DIM, "SemiBold", "lm", k=kk)

# ---------- STEP 1 · EVERYTHING GLOWS ----------
def lx(um, x0=200, x1=1720, lo=-1, hi=3):
    return x0 + (x1 - x0) * (math.log10(um) - lo) / (hi - lo)

def s_spectrum(d, t, dur):
    S.chrome(d, step_title(1, "EVERYTHING GLOWS"), "Infrared: light past the red", "Your eyes see a thin slice, about 0.4 to 0.7 microns. Infrared runs from just past red to about a millimetre.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    panel(d, (110, 250, 1810, 860), "WAVELENGTH, IN MICRONS (log scale)", S.DIM, k, 28)
    y0, y1 = 420, 520
    S.line(d, [(200, y1 + 40), (1720, y1 + 40)], S.LINE, 4, k)
    for um, lab in ((0.1, "0.1"), (1, "1"), (10, "10"), (100, "100"), (1000, "1,000")):
        x = lx(um)
        S.line(d, [(x, y1 + 30), (x, y1 + 52)], S.LINE, 4, k)
        S.text(d, (x, y1 + 86), lab, 30, S.TXT, "Bold", "mm", k=k)
    # visible rainbow slice
    kv = kin(T, 1.0)
    rain = [(140, 70, 200), (60, 110, 230), (60, 170, 110), (240, 210, 60), (245, 140, 40), (220, 60, 50)]
    xa, xb = lx(0.4), lx(0.7)
    for i, c in enumerate(rain):
        S.box(d, (xa + (xb - xa) * i / 6, y0, xa + (xb - xa) * (i + 1) / 6, y1), c, None, 0, 0, kv, shadow=False)
    S.pill(d, ((xa + xb) / 2, y0 - 50), "your eyes", 28, S.TXT, kv)
    # infrared band
    ki = kin(T, 2.6)
    xi0, xi1 = lx(0.7), lx(1000)
    d.rounded_rectangle([xi0 + 4, y0, xi0 + 4 + (xi1 - xi0 - 4) * prog(T, 2.6, 4.2), y1], 14, fill=S.fade(mix(HEAT, S.PANEL, 0.35), ki))
    S.text(d, ((xi0 + xi1) / 2, (y0 + y1) / 2), "INFRARED", 50, S.ON_ACCENT, "Bold", "mm", k=kin(T, 3.8))
    S.text(d, (lx(0.17), (y0 + y1) / 2), "ultraviolet", 30, S.DIM, "Bold", "mm", k=kin(T, 1.6))
    # telescope range
    kr = kin(T, 5.6)
    xr0, xr1 = lx(0.6), lx(28)
    if kr > 0.01:
        d.rounded_rectangle([xr0, 700, xr1, 760], 30, fill=S.fade(SIG, kr))
        S.text(d, ((xr0 + xr1) / 2, 730), "a big infrared telescope: about 0.6 to 28 microns", 26, S.ON_ACCENT, "Bold", "mm", k=kr)
        S.line(d, [(xr0, 700), (xr0, y1 + 40)], SIG, 3, kr)
        S.line(d, [(xr1, 700), (xr1, y1 + 40)], SIG, 3, kr)
    S.pill(d, (lx(300), 730), "1,000 microns = 1 mm", 26, S.DIM, kin(T, 7.0))

def s_glow(d, t, dur):
    S.chrome(d, step_title(1, "EVERYTHING GLOWS"), "The colder it is, the longer its glow", "Every object glows. The Sun peaks in visible light. You peak near 9 microns. Cold, at 40 kelvin, the peak moves out past 70.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    x0, x1, yb, yt = 220, 1240, 800, 330
    panel(d, (110, 250, 1300, 870), "", S.DIM, k)
    S.line(d, [(x0, yb), (x1, yb)], S.LINE, 4, k)
    for um, lab in ((0.1, "0.1"), (1, "1"), (10, "10"), (100, "100"), (1000, "1,000 µm")):
        x = lx(um, x0, x1)
        S.line(d, [(x, yb), (x, yb + 14)], S.LINE, 3, k)
        S.text(d, (x, yb + 36), lab, 24, S.DIM, "Bold", "mm", k=k)
    xa, xb = lx(0.4, x0, x1), lx(0.7, x0, x1)
    d.rectangle([xa, yt, xb, yb], fill=S.fade(mix(S.PANEL, SUNC, 0.25), k))
    S.text(d, ((xa + xb) / 2, yt - 14), "visible", 22, S.DIM, "Bold", "mm", k=k)
    S.text(d, (x1, yt - 14), "glow (each curve scaled to its own peak)", 22, S.DIM, "Bold", "rm", k=k)
    curves = [(5800, "Sun", SUNC, 1.0, P_SUN), (310, "you", HEAT, 3.0, P_YOU), (40, "cold telescope", COLD, 5.4, P_SCOPE)]
    for Tk, lab, col, st, pk in curves:
        kk = kin(T, st)
        if kk <= 0.01: continue
        lams = np.logspace(-1, 3, 220)
        vals = np.array([planck(l, Tk) * l for l in lams])   # per log-wavelength
        vals = vals / vals.max()
        pts = [(lx(l, x0, x1), yb - (yb - yt - 20) * v) for l, v in zip(lams, vals)]
        S.line(d, grow(pts, prog(T, st, st + 1.2)), col, 6, kk)
        px = lx(pk, x0, x1)
        if T > st + 1.0:
            dashed(d, (px, yt + 10), (px, yb), col, 3, kin(T, st + 1.0), 14)
    rows = [("Sun", "5,800 K", f"peak ~{P_SUN:.1f} µm", SUNC, 1.6), ("You", "310 K", f"peak ~{P_YOU:.1f} µm", HEAT, 3.6),
            ("Cold telescope", "40 K", f"peak ~{P_SCOPE:.0f} µm", COLD, 6.0)]
    for q, (a, b, c_, col, st) in enumerate(rows):
        kk = kin(T, st)
        if kk <= 0.01: continue
        y = 280 + q * 170 + drop(T, st, 30)
        S.box(d, (1350, y, 1810, y + 145), S.PANEL, None, 22, 0, kk)
        S.box(d, (1350, y, 1372, y + 145), col, None, 8, 0, kk, shadow=False)
        S.text(d, (1400, y + 42), a, 36, S.TXT, "Bold", "lm", k=kk)
        S.text(d, (1780, y + 42), b, 30, col, "Bold", "rm", k=kk)
        S.text(d, (1400, y + 104), c_, 30, S.DIM, "SemiBold", "lm", k=kk)
    S.pill(d, (1580, 820), "peak = 2,898 ÷ temperature", 24, S.DIM, kin(T, 8.0))

def s_why_ir(d, t, dur):
    S.chrome(d, step_title(1, "EVERYTHING GLOWS"), "Why look in infrared at all?", "Light from the most distant galaxies is stretched into infrared. Infrared slips through dust. And cool things glow in it.", t, dur)
    T = tl(t, dur)
    items = [("Stretched light", "far galaxies, redshifted", SIG), ("Through the dust", "see inside star nurseries", HEAT),
             ("Cool things glow", "planets, dust discs", COLD)]
    for q, (a, b, col) in enumerate(items):
        st = 0.5 + q * 2.6
        kk = kin(T, st)
        if kk <= 0.01: continue
        x = 140 + q * 570
        y = 260 + drop(T, st, 40)
        S.box(d, (x, y, x + 530, y + 580), S.PANEL, None, 28, 0, kk)
        S.box(d, (x, y, x + 530, y + 22), col, None, 10, 0, kk, shadow=False)
        S.text(d, (x + 265, y + 90), a, 46, S.TXT, "Bold", "mm", k=kk)
        S.text(d, (x + 265, y + 148), b, 28, S.DIM, "SemiBold", "mm", k=kk)
        cx, cy = x + 265, y + 380
        if q == 0:
            galaxy(d, (cx - 170, cy - 60), 60, kk, t)
            # wave stretching from short (blue) to long (red)
            pts = []
            for i in range(120):
                u = i / 119
                xx = cx - 200 + 400 * u
                wl = 20 + 70 * u
                ph = sum(2 * math.pi * 3.33 / (20 + 70 * (j / 119)) for j in range(i))
                pts.append((xx, cy + 70 + 26 * math.sin(ph - t * 4)))
            S.line(d, grow(pts, prog(T, st + 0.6, st + 2.0)), mix(COLD, HEAT, 0.5), 5, kk)
            S.text(d, (cx - 200, cy + 140), "short", 24, COLD, "Bold", "lm", k=kk)
            S.text(d, (cx + 200, cy + 140), "stretched long", 24, HEAT, "Bold", "rm", k=kk)
        elif q == 1:
            for j in range(9):
                a_ = j * 0.7
                S.circle(d, (cx - 40 + 70 * math.cos(a_ * 2.1), cy - 10 + 60 * math.sin(a_ * 1.7)), 70, (150, 120, 100), None, k=kk * 0.8, shadow=False)
            S.circle(d, (cx - 40, cy - 10), 20, SUNC, None, k=kk, shadow=False)
            wavy(d, (cx + 60, cy + 20), (cx + 230, cy + 20), HEAT, kin(T, st + 1.2), 8, 28, t * 6, 5)
            S.text(d, (cx + 130, cy + 60), "infrared gets out", 24, HEAT, "Bold", "mm", k=kin(T, st + 1.2))
            S.text(d, (cx - 40, cy + 130), "visible light is blocked", 24, S.DIM, "Bold", "mm", k=kin(T, st + 1.0))
        else:
            S.circle(d, (cx - 60, cy), 90, mix(COLD, S.PANEL, 0.3), None, k=kk)
            S.line(d, [(cx - 150, cy - 10), (cx + 30, cy + 10)], mix(COLD, DARK, 0.3), 6, kk)
            for j in range(5):
                a_ = -0.7 + j * 0.35
                wavy(d, (cx + 40 + 0 * j, cy - 40 + j * 20), (cx + 210, cy - 120 + j * 60), HEAT, kin(T, st + 1.0), 5, 22, t * 6, 3, head=False)
            S.text(d, (cx, cy + 140), "too cool to shine visibly", 24, S.DIM, "Bold", "mm", k=kin(T, st + 1.0))

def s_selfglow(d, t, dur):
    S.chrome(d, step_title(1, "EVERYTHING GLOWS"), "A warm telescope blinds itself", "At room temperature, a telescope glows brightest in the infrared, right where it wants to look.", t, dur)
    T = tl(t, dur)
    for j, (lab, glow, col, st) in enumerate((("WARM TELESCOPE · 300 K", 1.0, HEAT, 0.4), ("COLD TELESCOPE · 40 K", 0.0, COLD, 3.6))):
        kk = kin(T, st)
        if kk <= 0.01: continue
        x0 = 110 + j * 860
        S.box(d, (x0, 250, x0 + 840, 760), SKY, None, 26, 0, kk)
        S.text(d, (x0 + 28, 290), lab, 30, (240, 240, 250), "Bold", "lm", k=kk)
        rr = np.random.default_rng(3)
        for q in range(26):
            dot(d, (x0 + 30 + rr.random() * 780, 330 + rr.random() * 400), 2 + rr.random() * 2, (230, 230, 245), kk)
        scope_side(d, x0 + 420, 690, 0.55, kk, t, glow=glow, bus=False)
        gx, gy = x0 + 640, 380
        if j == 0:
            for q in range(14):
                a = q / 14 * 2 * math.pi + t
                S.circle(d, (gx + 40 * math.cos(a), gy + 30 * math.sin(a)), 22, mix(HEAT, SKY, 0.45), None, k=kk * 0.8, shadow=False)
            galaxy(d, (gx, gy), 28, kk * 0.35, t)
            S.text(d, (gx, gy + 70), "galaxy? lost in the glow", 24, (240, 220, 220), "Bold", "mm", k=kin(T, st + 1.6))
        else:
            galaxy(d, (gx, gy), 34, kk, t)
            S.text(d, (gx, gy + 70), "faint galaxy stands out", 24, (220, 230, 255), "Bold", "mm", k=kin(T, st + 1.6))
    S.pill(d, (960, 815), f"ideal glow at 10 µm: 40 K is ~{R10 / 1e12:.0f} trillion times dimmer than 300 K", 30, SUNC, kin(T, 7.2))

# ---------- STEP 2 · SPACE ISN'T A FRIDGE ----------
def s_vacuum(d, t, dur):
    S.chrome(d, step_title(2, "SPACE ISN'T A FRIDGE"), "Space doesn't take heat away for you", "Heat moves three ways: touch, moving air, and glow. In a vacuum, only glow is left. Space is more like a vacuum flask.", t, dur)
    T = tl(t, dur)
    items = [("Touch", "conduction", 0.5), ("Moving air", "convection", 2.0), ("Glow", "radiation", 3.5)]
    for q, (a, b, st) in enumerate(items):
        kk = kin(T, st)
        if kk <= 0.01: continue
        x = 140 + q * 420
        y = 270 + drop(T, st, 40)
        S.box(d, (x, y, x + 380, y + 420), S.PANEL, None, 26, 0, kk)
        S.text(d, (x + 190, y + 60), a, 42, S.TXT, "Bold", "mm", k=kk)
        S.text(d, (x + 190, y + 110), b, 28, S.DIM, "SemiBold", "mm", k=kk)
        cx, cy = x + 190, y + 270
        if q == 0:
            S.box(d, (cx - 130, cy - 20, cx - 10, cy + 60), HEAT, None, 10, 0, kk)
            S.box(d, (cx + 10, cy - 20, cx + 130, cy + 60), COLD, None, 10, 0, kk)
            S.arrow(d, (cx - 60, cy - 50), (cx + 60, cy - 50), HEAT, 5, kk)
        elif q == 1:
            for j in range(3):
                pts = [(cx - 100 + j * 70 + 14 * math.sin(i / 3 + t * 3), cy + 80 - i * 14) for i in range(12)]
                S.line(d, pts, mix(HEAT, S.PANEL, 0.3), 5, kk)
        else:
            S.circle(d, (cx, cy), 46, HEAT, None, k=kk)
            for j in range(8):
                a_ = j / 8 * 2 * math.pi
                wavy(d, (cx + 60 * math.cos(a_), cy + 60 * math.sin(a_)), (cx + 120 * math.cos(a_), cy + 120 * math.sin(a_)),
                     HEAT, kk, 4, 18, t * 6, 3, head=False)
        if q < 2 and T > 5.4:
            cross_mark(d, (x + 190, y + 270), 170, S.BAD, kin(T, 5.4 + q * 0.3))
            S.pill(d, (x + 190, y + 470), "no air in space", 26, S.BAD, kin(T, 5.4 + q * 0.3))
        if q == 2 and T > 6.2:
            tick_mark(d, (x + 330, y + 60), 50, S.GOOD, kin(T, 6.2))
            S.pill(d, (x + 190, y + 470), "the only way out", 26, S.GOOD, kin(T, 6.2))
    kf = kin(T, 7.0)
    if kf > 0.01:
        x, y = 1440, 300
        S.box(d, (x, y, x + 360, y + 480), S.PANEL, None, 26, 0, kf)
        S.box(d, (x + 110, y + 70, x + 250, y + 400), (150, 156, 176), None, 30, 0, kf)
        S.box(d, (x + 128, y + 88, x + 232, y + 382), mix(S.PANEL, COLD, 0.15), None, 22, 0, kf, shadow=False)
        S.box(d, (x + 145, y + 105, x + 215, y + 365), HEAT, None, 18, 0, kf, shadow=False)
        S.text(d, (x + 180, y + 440), "vacuum flask", 30, S.TXT, "Bold", "mm", k=kf)
        S.text(d, (x + 180, y + 40), "vacuum gap", 24, S.DIM, "Bold", "mm", k=kf)
    if T > 8.6:
        stamp(d, (1620, 830), "SPACE INSULATES", S.HILITE, 32, -5, kin(T, 8.6), popk(T, 8.6))

def s_balance(d, t, dur):
    S.chrome(d, step_title(2, "SPACE ISN'T A FRIDGE"), "In sunlight, things settle surprisingly warm", f"Sunlight in, glow out. A dark, spinning ball at Earth's distance from the Sun settles near {T_EQ:.0f} K: about {T_EQ - 273.15:.0f} °C.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    sun(d, (230, 560), 110, k, t)
    c = (860, 560)
    for q in range(5):
        y = 420 + q * 70
        wavy(d, (380, y), (740, y), SUNC, kin(T, 0.8 + q * 0.15), 9, 36, t * 6, 5, frac=prog(T, 0.8 + q * 0.15, 2.0 + q * 0.15))
    S.pill(d, (560, 340), f"sunlight ~{SOLAR:,.0f} W per m²", 26, SUNC, kin(T, 1.4))
    S.circle(d, c, 120, (70, 70, 86), None, k=kin(T, 0.6))
    for q in range(12):
        a = q / 12 * 2 * math.pi
        wavy(d, (c[0] + 140 * math.cos(a), c[1] + 140 * math.sin(a)), (c[0] + 230 * math.cos(a), c[1] + 230 * math.sin(a)),
             HEAT, kin(T, 3.0 + q * 0.08), 6, 22, t * 6, 4, head=True, frac=prog(T, 3.0, 4.4))
    S.text(d, c, "dark ball", 30, (240, 240, 250), "Bold", "mm", k=kin(T, 0.6))
    S.pill(d, (860, 860 - 40), "glows from all sides", 26, HEAT, kin(T, 4.0))
    kb = kin(T, 5.0)
    S.box(d, (1240, 280, 1810, 800), S.PANEL, None, 26, 0, kb)
    S.text(d, (1525, 340), "heat in = heat out", 40, S.TXT, "Bold", "mm", k=kb)
    S.text(d, (1525, 400), "at a balance temperature", 28, S.DIM, "SemiBold", "mm", k=kb)
    S.text(d, (1525, 520), f"~{T_EQ:.0f} K", 100, HEAT, "Bold", "mm", k=kin(T, 6.0))
    S.text(d, (1525, 620), f"about {T_EQ - 273.15:.0f} °C", 44, HEAT, "Bold", "mm", k=kin(T, 6.4))
    S.pill(d, (1525, 720), "far too warm for infrared", 28, S.BAD, kin(T, 7.6))
    S.pill(d, (560, 780), "ideal black ball, spinning", 22, S.DIM, kin(T, 1.4))

def s_sources(d, t, dur):
    S.chrome(d, step_title(2, "SPACE ISN'T A FRIDGE"), "Heat sources, and one huge cold sink", "Sun, Earth, Moon and its own electronics all warm it. Deep space is only about 2.7 K. Block the heat, face the cold.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    panel(d, (110, 250, 820, 860), "HEAT SOURCES", HEAT, k, 30)
    srcs = [("the Sun", "by far the biggest", 0.6), ("the Earth", "warm, and it glows", 1.6), ("the Moon", "sunlit and warm", 2.6),
            ("its own electronics", "computers, radios", 3.6)]
    for q, (a, b, st) in enumerate(srcs):
        kk = kin(T, st)
        if kk <= 0.01: continue
        y = 350 + q * 125
        if q == 0: sun(d, (200, y + 10), 34, kk, t)
        elif q == 1: earth(d, (200, y + 10), 42, kk)
        elif q == 2: moon(d, (200, y + 10), 32, kk)
        else: chipbox(d, (200, y + 10), 80, 60, "CPU", DARK, kk, size=24)
        S.text(d, (280, y - 8), a, 36, S.TXT, "Bold", "lm", k=kk)
        S.text(d, (280, y + 34), b, 26, S.DIM, "SemiBold", "lm", k=kk)
    kc = kin(T, 4.8)
    S.box(d, (1100, 250, 1810, 860), SKY, None, 26, 0, kc)
    rr = np.random.default_rng(8)
    for q in range(40):
        dot(d, (1130 + rr.random() * 650, 280 + rr.random() * 550), 2 + rr.random() * 2, (230, 230, 245), kc)
    S.text(d, (1455, 300), "DEEP SPACE", 30, (220, 230, 255), "Bold", "mm", k=kc)
    S.text(d, (1455, 520), "~2.7 K", 110, (200, 215, 255), "Bold", "mm", k=kin(T, 5.4))
    S.text(d, (1455, 610), "the afterglow of the Big Bang", 28, (220, 230, 255), "SemiBold", "mm", k=kin(T, 5.8))
    S.arrow(d, (840, 520), (1080, 520), S.TXT, 7, kin(T, 7.0))
    S.pill(d, (960, 470), "plan", 26, S.ACCENT, kin(T, 7.0))
    S.pill(d, (1455, 740), "block the heat · face the cold", 30, S.GOOD, kin(T, 7.6))

# ---------- STEP 3 · THE SUNSHIELD ----------
def s_layers(d, t, dur):
    S.chrome(d, step_title(3, "THE SUNSHIELD"), "Five thin layers, with gaps", "Each layer: plastic film thinner than a hair, coated with shiny aluminium. Spread out, it's about tennis-court size.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    panel(d, (110, 250, 1150, 860), "SUNSHIELD, SIDE VIEW (gaps exaggerated)", S.DIM, k, 28)
    cx, cy, s = 630, 560, 1.45
    for i in range(5):
        kk = kin(T, 0.8 + i * 0.4)
        col = mix(mix(HEAT, SHIELD, 0.55), mix(COLD, SHIELD, 0.4), i / 4)
        xs = np.linspace(cx - 320 * s * 0.95, cx + 320 * s * 0.95, 30)
        pts = [(x, layer_y(i, x, cx, cy, s, 1.4)) for x in xs]
        S.line(d, pts, col, 8, kk)
        S.text(d, (pts[-1][0] + 26, pts[-1][1]), str(i + 1), 30, col, "Bold", "lm", k=kk)
    S.text(d, (cx, 790), "Sun is down here", 28, SUNC, "Bold", "mm", k=kin(T, 2.8))
    S.arrow(d, (cx, 760), (cx, 680), SUNC, 6, kin(T, 2.8))
    S.text(d, (cx, 330), "telescope up here, in the shade", 28, COLD, "Bold", "mm", k=kin(T, 2.8))
    items = [("Thin plastic film", "thinner than a human hair", SHIELD), ("Shiny coating", "aluminium reflects sunlight", SUNC),
             ("Gaps between layers", "widest at the edges", ORBIT), ("About 21 × 14 m", "tennis-court sized, folded at launch", HEAT)]
    for q, (a, b, col) in enumerate(items):
        st = 3.4 + q * 1.3
        kk = kin(T, st)
        if kk <= 0.01: continue
        card(d, 1190, 255 + q * 152 + drop(T, st, 30), 620, 132, a, b, col, kk, 36, 26)

def s_bounce(d, t, dur):
    S.chrome(d, step_title(3, "THE SUNSHIELD"), "Heat escapes out of the sides", "Layer 1 reflects most sunlight. What it soaks up, it glows away, much of it out through the open edges. Each layer gets colder.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    cx, cy, s = 820, 560, 1.6
    S.box(d, (110, 250, 1810, 860), S.PANEL, None, 26, 0, k)
    S.text(d, (138, 286), "SIMPLIFIED: how heat moves between layers", 28, S.DIM, "Bold", "lm", k=k)
    for i in range(5):
        col = mix(mix(HEAT, SHIELD, 0.4), mix(COLD, SHIELD, 0.3), i / 4)
        xs = np.linspace(cx - 290 * s, cx + 290 * s, 30)
        S.line(d, [(x, layer_y(i, x, cx, cy, s, 1.4)) for x in xs], col, 8, k)
    # incoming sunlight and reflection
    for q in range(3):
        x = cx - 150 + q * 150
        wavy(d, (x - 60, 860), (x, layer_y(0, x, cx, cy, s, 1.4) + 8), SUNC, kin(T, 0.8), 8, 30, t * 6, 5, frac=prog(T, 0.8, 1.8))
        wavy(d, (x + 4, layer_y(0, x, cx, cy, s, 1.4) + 12), (x + 70, 860), mix(SUNC, S.PANEL, 0.3), kin(T, 2.0), 6, 30, t * 6, 4,
             frac=prog(T, 2.0, 3.0))
    S.pill(d, (cx - 420, 800), "most sunlight bounces back", 26, SUNC, kin(T, 2.4))
    # sideways escape between layers, strongest low down
    for i in range(4):
        st = 3.4 + i * 0.6
        kk = kin(T, st)
        if kk <= 0.01: continue
        for side in (-1, 1):
            xe = cx + side * 220 * s
            ym = (layer_y(i, xe, cx, cy, s, 1.4) + layer_y(i + 1, xe, cx, cy, s, 1.4)) / 2
            wavy(d, (cx + side * 200 * s, ym), (cx + side * 330 * s, ym + (2 - i) * 6), HEAT, kk, 5, 22, t * 6, max(2, 6 - i), frac=prog(T, st, st + 0.8))
    S.pill(d, (cx + 470, 330), "heat leaks out the sides", 26, HEAT, kin(T, 4.4))
    # weaker and weaker upward glow
    for i in range(4):
        st = 5.4 + i * 0.5
        y_a = layer_y(i, cx, cx, cy, s, 1.4) - 4
        y_b = layer_y(i + 1, cx, cx, cy, s, 1.4) + 4
        S.line(d, [(cx, y_a), (cx, y_b)], HEAT, max(2, 10 - 2 * i), kin(T, st))
    labels = [("layer 1", "hot", HEAT), ("layer 5", "very cold", COLD)]
    S.pill(d, (cx + 360, layer_y(0, cx + 360, cx, cy, s, 1.4) + 60), "layer 1: hot", 26, HEAT, kin(T, 6.6))
    S.pill(d, (cx + 360, layer_y(4, cx + 360, cx, cy, s, 1.4) - 60), "layer 5: very cold", 26, COLD, kin(T, 7.2))
    S.pill(d, (cx - 420, 330), "no air: layers only swap glow", 26, S.DIM, kin(T, 8.2))

def s_t4(d, t, dur):
    S.chrome(d, step_title(3, "THE SUNSHIELD"), "Colder things glow much, much less", f"Glow goes with temperature to the 4th power. Halve the temperature: 1/16 of the glow. 300 K to 40 K: {SB:,.0f}× less.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    panel(d, (110, 250, 900, 860), "HALVE THE TEMPERATURE…", S.DIM, k, 28)
    S.text(d, (505, 360), "glow grows as T × T × T × T", 50, S.TXT, "Bold", "mm", k=kin(T, 0.6))
    for i in range(16):
        r, c = i // 4, i % 4
        x, y = 345 + c * 84, 440 + r * 84
        on = i == 0 or T < 3.0
        S.box(d, (x, y, x + 72, y + 72), HEAT if on else mix(S.PANEL, HEAT, 0.12), None, 12, 0, kin(T, 1.2 + i * 0.05, 0.3), shadow=False)
    S.pill(d, (505, 800), "½ × ½ × ½ × ½ = 1/16 of the glow", 28, HEAT, kin(T, 3.2))
    kb = kin(T, 4.6)
    S.box(d, (960, 250, 1810, 860), S.PANEL, None, 26, 0, kb)
    S.text(d, (1385, 310), "300 K down to 40 K", 50, S.TXT, "Bold", "mm", k=kb)
    S.text(d, (1385, 380), "(300 ÷ 40) to the 4th power", 30, S.DIM, "SemiBold", "mm", k=kb)
    S.text(d, (1385, 520), f"~{SB:,.0f}×", 120, COLD, "Bold", "mm", k=kin(T, 5.4))
    S.text(d, (1385, 620), "less glow, in total", 36, COLD, "Bold", "mm", k=kin(T, 5.8))
    S.pill(d, (1385, 740), "so each colder layer passes on far less", 28, S.GOOD, kin(T, 7.4))

def s_hotcold(d, t, dur):
    S.chrome(d, step_title(3, "THE SUNSHIELD"), "Hot on one side, frozen on the other", "The sunny side can top 80 °C. The shady side gets down to about −233 °C, near 40 K. A difference of over 300 degrees.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    sun(d, (200, 790), 70, k, t)
    scope_side(d, 760, 700, 0.95, k, t)
    thermo(d, 1270, 560, 210, prog(T, 1.4, 3.0) * 0.9, HEAT, kin(T, 1.0))
    S.text(d, (1340, 640), "sunny side", 30, HEAT, "Bold", "lm", k=kin(T, 1.0))
    S.text(d, (1340, 700), "80 °C or more", 46, HEAT, "Bold", "lm", k=kin(T, 2.8))
    thermo(d, 1270, 270, 210, 1 - prog(T, 3.6, 5.2) * 0.95, COLD, kin(T, 3.4))
    S.text(d, (1340, 340), "shady side", 30, COLD, "Bold", "lm", k=kin(T, 3.4))
    S.text(d, (1340, 400), "about −233 °C", 46, COLD, "Bold", "lm", k=kin(T, 5.0))
    S.text(d, (1340, 450), "~40 K", 34, COLD, "Bold", "lm", k=kin(T, 5.0))
    S.line(d, [(1150, 380), (1150, 680)], S.DIM, 4, kin(T, 6.2))
    if T > 6.6:
        stamp(d, (1600, 790), "300+ DEGREES APART", S.HILITE, 34, -4, kin(T, 6.6), popk(T, 6.6))
    S.pill(d, (760, 260), "typical values", 22, S.DIM, kin(T, 1.0))

# ---------- STEP 4 · THE FAR ORBIT ----------
def s_leo(d, t, dur):
    S.chrome(d, step_title(4, "THE FAR ORBIT"), "Why not just orbit close to Earth?", "Low down, the warm, glowing Earth fills almost half the sky. And every 90 minutes or so you swing from sunlight to shadow.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    S.box(d, (110, 250, 1810, 860), SKY, None, 26, 0, k)
    c, R = (620, 1300), 700
    circ = [(min(1805, max(115, c[0] + R * math.cos(a))), min(855, c[1] + R * math.sin(a))) for a in np.linspace(0, 2 * math.pi, 200)]
    d.polygon(circ, fill=S.fade(EARTHC, k))
    for (lx_, ly_, rr) in ((420, 690, 70), (770, 660, 60), (1000, 760, 50), (260, 800, 40)):
        S.circle(d, (lx_, ly_), rr, LAND, None, k=k, shadow=False)
    for q in range(9):
        a = -math.pi / 2 + (q - 4) * 0.12
        p0 = (c[0] + (R + 10) * math.cos(a), c[1] + (R + 10) * math.sin(a))
        p1 = (c[0] + (R + 110) * math.cos(a), c[1] + (R + 110) * math.sin(a))
        wavy(d, p0, p1, HEAT, kin(T, 1.6), 5, 20, t * 6, 3, head=False)
    S.pill(d, (620, 340), "warm Earth glows in infrared", 28, HEAT, kin(T, 1.8))
    # small telescope on a low orbit arc
    a = -math.pi / 2 - 0.35 + 0.15 * math.sin(t * 0.4)
    p = (c[0] + 830 * math.cos(a), c[1] + 830 * math.sin(a))
    S.circle(d, p, 18, (230, 230, 240), None, k=kin(T, 1.0), shadow=False)
    S.text(d, (p[0] + 30, p[1] - 30), "telescope", 24, (230, 230, 240), "Bold", "lm", k=kin(T, 1.0))
    items = [("Earth fills the view", "almost half the sky", HEAT), ("Sun, shade, sun…", "about every 90 minutes", SUNC),
             ("Temperatures swing", "hard to stay steady and cold", S.BAD)]
    for q, (a_, b, col) in enumerate(items):
        st = 3.4 + q * 1.6
        kk = kin(T, st)
        if kk <= 0.01: continue
        card(d, 1220, 290 + q * 180 + drop(T, st, 30), 560, 150, a_, b, col, kk, 36, 26)

def s_l2(d, t, dur):
    S.chrome(d, step_title(4, "THE FAR ORBIT"), "Go 1.5 million km out: L2", f"Past Earth, away from the Sun, about {L2_X_MOON:.0f} times farther than the Moon. From there, Sun, Earth and Moon are on one side.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    S.box(d, (110, 250, 1810, 860), SKY, None, 26, 0, k)
    S.text(d, (1780, 290), "not to scale", 24, (200, 205, 225), "Bold", "rm", k=k)
    ys = 560
    sun(d, (250, ys), 90, k, t)
    ec = (1050, ys)
    S.line(d, [(350, ys), (1700, ys)], (90, 96, 130), 3, k)
    earth(d, ec, 50, kin(T, 0.8))
    mc = (ec[0] + 150 * math.cos(t * 0.5), ys + 150 * math.sin(t * 0.5))
    S.circle(d, ec, 150, None, (110, 116, 150), 3, k=kin(T, 1.0))
    moon(d, mc, 18, kin(T, 1.0))
    lp = (1560, ys)
    kl = kin(T, 2.0)
    S.circle(d, lp, 14, ORBIT, None, k=kl, shadow=False)
    S.text(d, (lp[0] + 70, ys + 40), "L2", 40, ORBIT, "Bold", "mm", k=kl)
    S.line(d, [(ec[0], 760), (lp[0], 760)], ORBIT, 4, kin(T, 2.6))
    for x in (ec[0], lp[0]):
        S.line(d, [(x, 745), (x, 775)], ORBIT, 4, kin(T, 2.6))
    S.text(d, ((ec[0] + lp[0]) / 2, 800), "~1.5 million km", 32, ORBIT, "Bold", "mm", k=kin(T, 2.6))
    S.text(d, (ec[0], 680), "Moon's orbit ~384,000 km", 24, (200, 205, 225), "Bold", "mm", k=kin(T, 3.4))
    # shield at L2 facing everything
    ks = kin(T, 5.0)
    if ks > 0.01:
        for i in range(5):
            x = lp[0] - 24 + i * 7
            S.line(d, [(x, ys - 90), (x, ys + 90)], mix(mix(HEAT, SHIELD, 0.5), mix(COLD, SHIELD, 0.4), i / 4), 4, ks)
        S.line(d, [(lp[0] + 30, ys - 60), (lp[0] + 70, ys - 60)], GOLD, 8, ks)
        for a_ in (-0.12, 0.0, 0.12):
            dashed(d, (lp[0] - 30, ys + a_ * 600), (380, ys + a_ * 2400), SUNC, 2, ks, 18)
    S.pill(d, (700, 330), "Sun, Earth and Moon: all in one direction", 30, S.GOOD, kin(T, 6.4))
    S.pill(d, (lp[0], 360), "one shield blocks all three", 26, SHIELD, kin(T, 7.4))

def s_halo(d, t, dur):
    S.chrome(d, step_title(4, "THE FAR ORBIT"), "Looping around L2, out of the shadow", "It circles L2 in a big loop, so Earth never blocks the Sun from its solar panel. Small thruster nudges keep it on track.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    S.box(d, (110, 250, 1810, 860), SKY, None, 26, 0, k)
    S.text(d, (1780, 290), "not to scale", 24, (200, 205, 225), "Bold", "rm", k=k)
    ys = 560
    earth(d, (300, ys), 70, k)
    kshadow = kin(T, 1.0)
    poly(d, [(300, ys - 70), (300, ys + 70), (1500, ys + 8), (1500, ys - 8)], (24, 26, 46), kshadow, shadow=False)
    S.text(d, (760, ys + 90), "Earth's shadow", 26, (200, 205, 225), "Bold", "mm", k=kshadow)
    S.text(d, (190, 300), "Sun is this way", 26, SUNC, "Bold", "lm", k=k)
    lp = (1250, ys)
    S.circle(d, lp, 10, ORBIT, None, k=kin(T, 1.6), shadow=False)
    S.text(d, (lp[0], ys - 30), "L2", 32, ORBIT, "Bold", "mm", k=kin(T, 1.6))
    pts = [(lp[0] + 120 * math.cos(a), ys + 230 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 80)]
    S.line(d, grow(pts, prog(T, 2.2, 4.2)), ORBIT, 5, kin(T, 2.2), closed=False)
    a = t * 0.7
    sp = (lp[0] + 120 * math.cos(a), ys + 230 * math.sin(a))
    S.circle(d, sp, 16, (235, 235, 245), None, k=kin(T, 3.4), shadow=False)
    S.box(d, (sp[0] - 40, sp[1] - 6, sp[0] - 18, sp[1] + 6), COLD, None, 2, 0, kin(T, 3.4), shadow=False)
    if T > 6.0 and (int(t * 2) % 3 == 0):
        for j in range(4):
            dot(d, (sp[0] + 24 + j * 10, sp[1] + j * 3), 5 - j, SUNC, kin(T, 6.0))
    items = [("Never in shadow", "the loop stays clear of it", ORBIT), ("Steady sunlight", "power, and steady temperatures", SUNC),
             ("Small nudges", "L2 is like balancing on a hilltop", S.GOOD)]
    for q, (a_, b, col) in enumerate(items):
        st = 4.4 + q * 1.4
        kk = kin(T, st)
        if kk <= 0.01: continue
        card(d, 1410, 300 + q * 180 + drop(T, st, 30), 380, 150, a_, b, col, kk, 30, 20)

def s_pointing(d, t, dur):
    S.chrome(d, step_title(4, "THE FAR ORBIT"), "It can never look back at the Sun", "The shield must always face the Sun, so it sees one wide band of sky at a time. Over a year, the whole sky comes round.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    panel(d, (110, 250, 1180, 860), "TOP VIEW (not to scale)", S.DIM, k, 28)
    c, R = (645, 580), 230
    sun(d, c, 55, k, t)
    S.circle(d, c, R, None, ORBIT, 3, k=kin(T, 0.6))
    for q in range(4):
        a = -math.pi / 2 + q * math.pi / 2 + (t * 0.25 if q == 0 else 0)
        p = (c[0] + R * math.cos(a), c[1] + R * math.sin(a))
        kk = kin(T, 1.0 + q * 1.2)
        if kk <= 0.01: continue
        # field of view band: a wedge pointing away from the Sun, at right angles to it
        for side in (1, -1):
            b0 = a + side * math.radians(90)
            fan = [p] + [(p[0] + 130 * math.cos(b0 + side * u), p[1] + 130 * math.sin(b0 + side * u)) for u in np.linspace(-0.35, 0.45, 8)]
            poly(d, fan, mix(SIG, S.PANEL, 0.6), kk * 0.9, shadow=False)
        nx, ny = math.cos(a), math.sin(a)
        S.line(d, [(p[0] - ny * 26 - nx * 8, p[1] + nx * 26 - ny * 8), (p[0] + ny * 26 - nx * 8, p[1] - nx * 26 - ny * 8)], SHIELD, 7, kk)
        S.circle(d, p, 9, GOLD, None, k=kk, shadow=False)
    S.text(d, (c[0], c[1] + 100), "Sun", 26, SUNC, "Bold", "mm", k=k)
    items = [("Shield faces the Sun", "always, so it stays cold", SHIELD), ("Sees a wide band", "never towards the Sun", SIG),
             ("Whole sky in a year", "as it circles the Sun", ORBIT)]
    for q, (a_, b, col) in enumerate(items):
        st = 2.8 + q * 1.8
        kk = kin(T, st)
        if kk <= 0.01: continue
        card(d, 1220, 290 + q * 180 + drop(T, st, 30), 590, 150, a_, b, col, kk, 36, 26)

# ---------- STEP 5 · RADIATORS AND COOLERS ----------
def s_radiators(d, t, dur):
    S.chrome(d, step_title(5, "RADIATORS AND COOLERS"), "Glow the leftover heat into the dark", "The cameras still make heat. Radiators facing deep space glow it away. Thin supports let little heat creep up from below.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    S.box(d, (110, 250, 1150, 860), SKY, None, 26, 0, k)
    cx, cy, s = 630, 720, 0.9
    scope_side(d, cx, cy, s, k, t)
    # instrument box behind mirror with radiator fins
    kr = kin(T, 1.4)
    ib = (cx - 54 * s, cy - 175 * s)
    for side in (-1, 1):
        x0 = cx + side * 70 * s
        S.box(d, (min(x0, x0 + side * 120), cy - 300 * s, max(x0, x0 + side * 120), cy - 290 * s), (230, 232, 240), None, 2, 0, kr, shadow=False)
        for j in range(4):
            yy = cy - 290 * s + j * 4
            wavy(d, (x0 + side * 60, cy - 310 * s), (x0 + side * 60 + side * 40, cy - 420 * s - j * 8), HEAT, kin(T, 2.4), 4, 16, t * 6, 3, head=False)
    S.text(d, (cx - 310, cy - 340), "radiator", 26, (230, 232, 240), "Bold", "mm", k=kr)
    S.text(d, (cx + 320, cy - 340), "radiator", 26, (230, 232, 240), "Bold", "mm", k=kr)
    S.pill(d, (cx, 300), "glows heat out to ~2.7 K sky", 26, HEAT, kin(T, 2.8))
    items = [("Radiators", "dark sky on one side, no Sun", HEAT), ("Thin supports", "very little heat creeps up", SHIELD),
             ("Warm parts below", "electronics on the sunny side", DARK)]
    for q, (a_, b, col) in enumerate(items):
        st = 4.0 + q * 1.6
        kk = kin(T, st)
        if kk <= 0.01: continue
        card(d, 1190, 290 + q * 180 + drop(T, st, 30), 620, 150, a_, b, col, kk, 38, 26)

def s_passive(d, t, dur):
    S.chrome(d, step_title(5, "RADIATORS AND COOLERS"), "Cold with no fridge at all", "Shade, orbit and radiators alone bring the mirror and most cameras to about 40 K. After launch, cooling down took weeks.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    panel(d, (110, 250, 1150, 860), "MIRROR TEMPERATURE AFTER LAUNCH (shape only)", S.DIM, k, 26)
    x0, x1, y0, y1 = 220, 1100, 340, 760
    S.line(d, [(x0, y0), (x0, y1), (x1, y1)], S.LINE, 4, k)
    S.text(d, (x1, y1 + 36), "time (weeks)", 26, S.DIM, "Bold", "rm", k=k)
    S.text(d, (x0 + 10, y0 - 10), "warm", 24, HEAT, "Bold", "lm", k=k)
    yc = y1 - 50
    dashed(d, (x0, yc), (x1, yc), COLD, 3, kin(T, 1.0), 16)
    S.text(d, (x1 - 10, yc - 24), "~40 K", 28, COLD, "Bold", "rm", k=kin(T, 1.0))
    pts = [(x0 + (x1 - x0) * u, yc - (yc - y0 - 30) * math.exp(-4.5 * u)) for u in np.linspace(0, 1, 60)]
    S.line(d, grow(pts, prog(T, 1.4, 5.0)), mix(HEAT, COLD, 0.5), 7, kin(T, 1.4))
    kh = kin(T, 5.4)
    S.box(d, (1190, 250, 1810, 860), S.PANEL, None, 26, 0, kh)
    hexmirror(d, (1500, 500), 210, kh)
    S.text(d, (1500, 760), "gold-coated mirror", 36, GOLD, "Bold", "mm", k=kh)
    S.text(d, (1500, 810), "gold reflects infrared very well", 26, S.DIM, "SemiBold", "mm", k=kin(T, 6.4))
    S.pill(d, (660, 820), "no pumps, no coolant: passive cooling", 26, S.GOOD, kin(T, 7.4))

def s_cryo(d, t, dur):
    S.chrome(d, step_title(5, "RADIATORS AND COOLERS"), "The coldest camera gets a fridge", "Mid-infrared detectors must be below about 7 K. A cryocooler squeezes helium on the warm side; it expands at the detector.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    S.box(d, (110, 250, 1810, 860), S.PANEL, None, 26, 0, k)
    S.text(d, (138, 286), "CRYOCOOLER (simplified)", 28, S.DIM, "Bold", "lm", k=k)
    # warm side box (bottom) and cold detector (top), shield between
    ks = kin(T, 0.6)
    for i in range(5):
        S.line(d, [(220, 600 + (2 - i) * 12), (1300, 600 + (2 - i) * 12)], mix(mix(HEAT, SHIELD, 0.55), mix(COLD, SHIELD, 0.4), i / 4), 5, ks)
    S.text(d, (220, 560), "sunshield", 26, S.DIM, "Bold", "lm", k=ks)
    kc = kin(T, 1.2)
    chipbox(d, (420, 760), 280, 110, "compressor", HEAT, kc, size=32)
    S.text(d, (420, 840), "warm side", 24, HEAT, "Bold", "mm", k=kc)
    kd = kin(T, 1.8)
    chipbox(d, (1060, 380), 280, 110, "detector", COLD, kd, size=34)
    S.text(d, (1060, 460), "below ~7 K", 28, COLD, "Bold", "mm", k=kd)
    # pipe loop
    up = [(520, 705), (760, 705), (760, 380), (920, 380)]
    back = [(1060, 325), (1060, 300), (300, 300), (300, 705)]
    S.line(d, up, mix(HEAT, COLD, 0.3), 8, kin(T, 2.4))
    S.line(d, back, mix(COLD, S.PANEL, 0.2), 8, kin(T, 2.4))
    for q in range(6):
        u = ((t * 0.25) + q / 6) % 1
        p = grow(up, u)[-1]
        dot(d, p, 9, S.ON_ACCENT, kin(T, 3.0))
        dot(d, p, 6, HEAT if u < 0.5 else COLD, kin(T, 3.0))
    S.pill(d, (600, 660), "squeezed helium", 26, HEAT, kin(T, 3.4))
    S.pill(d, (900, 520), "expands: gets colder", 26, COLD, kin(T, 4.6))
    if T > 5.4:
        for q in range(6):
            a = q / 6 * 2 * math.pi + t
            S.text(d, (1060 + 180 * math.cos(a), 380 + 60 * math.sin(a)), "*", 30, COLD, "Bold", "mm", k=kin(T, 5.4))
    items = [("Same idea as a fridge", "squeeze a gas, let it expand", COLD), ("Runs on electricity", "nothing to run out", S.GOOD)]
    for q, (a_, b, col) in enumerate(items):
        st = 6.2 + q * 1.4
        kk = kin(T, st)
        if kk <= 0.01: continue
        card(d, 1400, 360 + q * 190 + drop(T, st, 30), 390, 160, a_, b, col, kk, 30, 22)

def s_helium(d, t, dur):
    S.chrome(d, step_title(5, "RADIATORS AND COOLERS"), "The old way: a tank of liquid helium", "Older telescopes carried liquid helium that slowly boiled away. One ran out in 2009, then worked on at short wavelengths.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    panel(d, (110, 250, 900, 860), "COOLANT TANK", S.DIM, k, 28)
    lvl = 1 - prog(T, 1.4, 6.0)
    x0, y0, x1, y1 = 330, 330, 680, 790
    S.box(d, (x0, y0, x1, y1), (220, 224, 236), DARK, 40, 4, k)
    fh = (y1 - y0 - 40) * lvl
    if fh > 4: d.rounded_rectangle([x0 + 20, y1 - 20 - fh, x1 - 20, y1 - 20], 26, fill=S.fade(COLD, k))
    for q in range(7):
        u = ((t * 0.6) + q / 7) % 1
        bx = x0 + 60 + (q * 47) % (x1 - x0 - 120)
        by = y1 - 30 - (fh + 60) * u
        if lvl > 0.02: S.circle(d, (bx, by), 8, (235, 240, 255), None, k=k * (1 - u), shadow=False)
    for q in range(3):
        wavy(d, (x0 + 120 + q * 60, y0 - 10), (x0 + 100 + q * 70, y0 - 60), mix(COLD, S.PANEL, 0.4), kin(T, 1.6), 4, 14, t * 6, 3, head=False)
    S.text(d, (790, 330), "boils off", 24, S.DIM, "Bold", "mm", k=kin(T, 1.6))
    S.text(d, (790, 362), "into space", 24, S.DIM, "Bold", "mm", k=kin(T, 1.6))
    S.pill(d, ((x0 + x1) / 2, 820), f"helium left: {max(0, lvl) * 100:.0f}%", 28, COLD if lvl > 0.05 else S.BAD, kin(T, 1.0))
    rows = [("2003", "launched with liquid helium", COLD, 2.0), ("2009", "helium runs out", S.BAD, 4.0),
            ("2009–2020", "kept working 'warm', shortest wavelengths only", SUNC, 6.0)]
    for q, (a_, b, col, st) in enumerate(rows):
        kk = kin(T, st)
        if kk <= 0.01: continue
        y = 280 + q * 180 + drop(T, st, 30)
        S.box(d, (960, y, 1810, y + 150), S.PANEL, None, 22, 0, kk)
        S.box(d, (960, y, 982, y + 150), col, None, 8, 0, kk, shadow=False)
        S.text(d, (1010, y + 50), a_, 42, col, "Bold", "lm", k=kk)
        S.text(d, (1010, y + 108), b, 28, S.TXT, "SemiBold", "lm", k=kk)
    S.pill(d, (1385, 830), "one earlier infrared space telescope", 22, S.DIM, kin(T, 2.0))

# ---------- STEP 6 · FOLLOW THE LIGHT ----------
def s_journey(d, t, dur):
    S.chrome(d, step_title(6, "FOLLOW THE LIGHT"), "One photon's trip to the detector", "Stretched into infrared, it arrives in the shade, bounces off cold gold mirrors, and hits a cold detector that barely glows.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    S.box(d, (110, 250, 1240, 860), SKY, None, 26, 0, k)
    cx, cy, s = 600, 760, 1.0
    scope_side(d, cx, cy, s, k, t, bus=False)
    galaxy(d, (1120, 320), 46, kin(T, 0.6), t)
    # path: galaxy -> primary (right side) -> secondary -> down to instruments
    pm = (cx + 120 * s, cy - 150 * s - 48 * s * (120 / 200) ** 2)
    sec = (cx, cy - 424 * s)
    ins = (cx, cy - 175 * s)
    wavy(d, (1080, 350), pm, SIG, kin(T, 1.0), 8, 30, t * 6, 5, frac=prog(T, 1.0, 2.6))
    if T > 2.8: wavy(d, pm, (sec[0] + 8, sec[1] + 16), SIG, kin(T, 2.8), 6, 26, t * 6, 4, frac=prog(T, 2.8, 3.8))
    if T > 4.0: wavy(d, (sec[0], sec[1] + 20), (ins[0], ins[1] - 4), SIG, kin(T, 4.0), 6, 26, t * 6, 4, frac=prog(T, 4.0, 5.0))
    if T > 5.2:
        S.circle(d, ins, 26 * popk(T, 5.2), SIG, None, k=kin(T, 5.2), shadow=False)
    stops = [("1", "Stretched to infrared", "on a very long trip", SIG, 0.8), ("2", "Arrives in the shade", "Sun, Earth, Moon blocked", SHIELD, 2.4),
             ("3", "Cold gold mirrors", "about 40 K", GOLD, 3.6), ("4", "Cold detector", "40 K, or below 7 K", COLD, 5.0)]
    for q, (n, a_, b, col, st) in enumerate(stops):
        kk = kin(T, st)
        if kk <= 0.01: continue
        y = 260 + q * 140
        S.box(d, (1280, y, 1810, y + 122), S.PANEL, None, 22, 0, kk)
        numcircle(d, (1335, y + 61), n, col, kk, 30)
        S.text(d, (1385, y + 40), a_, 34, S.TXT, "Bold", "lm", k=kk)
        S.text(d, (1385, y + 88), b, 24, S.DIM, "SemiBold", "lm", k=kk)
    if T > 7.0:
        stamp(d, (880, 815), "FAINT SIGNAL, QUIET BACKGROUND", S.GOOD, 30, -4, kin(T, 7.0), popk(T, 7.0))

def s_defence(d, t, dur):
    S.chrome(d, step_title(6, "FOLLOW THE LIGHT"), "Four lines of defence against heat", "Sunlight: the shield. Earth and Moon: the far orbit. Its own heat: radiators. The last few kelvin: a cryocooler.", t, dur)
    T = tl(t, dur)
    rows = [("Sunlight", "five-layer sunshield", SUNC, SHIELD), ("Earth and Moon glow", "far orbit: all on one side", EARTHC, ORBIT),
            ("Its own heat", "radiators facing deep space", HEAT, S.GOOD), ("The last few kelvin", "a cryocooler", S.DIM, COLD)]
    for q, (a_, b, ca, cb) in enumerate(rows):
        st = 0.5 + q * 1.8
        kk = kin(T, st)
        if kk <= 0.01: continue
        y = 260 + q * 150 + drop(T, st, 30)
        S.box(d, (140, y, 780, y + 124), S.PANEL, None, 22, 0, kk)
        S.box(d, (140, y, 162, y + 124), ca, None, 8, 0, kk, shadow=False)
        S.text(d, (190, y + 62), a_, 40, S.TXT, "Bold", "lm", k=kk)
        S.arrow(d, (810, y + 62), (1000, y + 62), S.TXT, 7, kin(T, st + 0.5))
        S.box(d, (1030, y, 1780, y + 124), cb, None, 22, 0, kin(T, st + 0.7))
        S.text(d, (1405, y + 62), b, 40, S.ON_ACCENT, "Bold", "mm", k=kin(T, st + 0.7))

def s_recap(d, t, dur):
    S.chrome(d, "RECAP", "How an infrared telescope stays cold", "Heat glows in infrared, so the telescope must be cold. Space won't do it for free: shade, a far orbit, radiators, coolers do.", t, dur)
    T = tl(t, dur)
    cards = [("1", "Glow", "warm things glow in infrared", HEAT), ("2", "No free cold", "space is a vacuum flask", COLD),
             ("3", "Sunshield", "five layers, heat out the sides", SHIELD), ("4", "L2", "Sun, Earth, Moon on one side", ORBIT),
             ("5", "Radiators", "~40 K with no fridge", S.GOOD), ("6", "Cryocooler", "below 7 K for mid-infrared", SIG)]
    for q, (n, a, b, c) in enumerate(cards):
        st = 0.4 + q * 1.1
        kk = kin(T, st)
        if kk <= 0.01: continue
        col, row = q % 3, q // 3
        x, y = 150 + col * 550, 270 + row * 270 + drop(T, st, 50)
        S.box(d, (x, y, x + 510, y + 230), S.PANEL, None, 24, 0, kk)
        numcircle(d, (x + 70, y + 70), n, c, kk, 40)
        S.text(d, (x + 125, y + 70), a, 42, S.TXT, "Bold", "lm", k=kk)
        S.text(d, (x + 40, y + 165), b, 30, S.DIM, "SemiBold", "lm", k=kk)

def platter(d, c, r, k, t, st=None):
    st = st or S
    if k <= 0.01: return
    st.circle(d, c, r, (196, 200, 214), None, k=k)
    for q in range(1, 6):
        st.circle(d, c, r * q / 6, None, (170, 174, 190), 2, k=k)
    st.circle(d, c, r * 0.14, DARK, None, k=k, shadow=False)
    a = 0.55 + 0.12 * math.sin(t * 1.5)
    tip = (c[0] + r * 0.7 * math.cos(math.pi + a), c[1] - r * 0.7 * math.sin(a))
    st.line(d, [(c[0] + r * 1.05, c[1] + r * 0.85), tip], DARK, 12, k)
    st.circle(d, (c[0] + r * 1.05, c[1] + r * 0.85), 22, DARK, None, k=k, shadow=False)

def s_end(d, t, dur):
    T = tl(t, dur)
    k = kin(T, 0.3, 0.6)
    S.pill(d, (W // 2, 230 + drop(T, 0.3, 30)), "NEXT EPISODE", 30, S.ACCENT, k)
    S.text(d, (W // 2, 330), "How does a hard disk store data", 56, S.TXT, "Bold", "mm", k=kin(T, 0.8, 0.6))
    S.text(d, (W // 2, 400), "on a spinning platter?", 44, S.DIM, "Bold", "mm", k=kin(T, 0.8, 0.6))
    platter(d, (W // 2 - 40, 640), 190, kin(T, 1.8), t)
    S.text(d, (W // 2, 960), "Subscribe so you don't miss it", 40, S.TXT, "SemiBold", "mm", k=kin(T, 3.0))

SCENES = [("01_hook", s_hook, 12), ("02_cover", s_cover, 12),
          ("03_spectrum", s_spectrum, 12), ("04_glow", s_glow, 12), ("05_why_ir", s_why_ir, 12), ("06_selfglow", s_selfglow, 12),
          ("07_vacuum", s_vacuum, 12), ("08_balance", s_balance, 12), ("09_sources", s_sources, 12),
          ("10_layers", s_layers, 12), ("11_bounce", s_bounce, 12), ("12_t4", s_t4, 12), ("13_hotcold", s_hotcold, 12),
          ("14_leo", s_leo, 12), ("15_l2", s_l2, 12), ("16_halo", s_halo, 12), ("17_pointing", s_pointing, 12),
          ("18_radiators", s_radiators, 12), ("19_passive", s_passive, 12), ("20_cryo", s_cryo, 12), ("21_helium", s_helium, 12),
          ("22_journey", s_journey, 12), ("23_defence", s_defence, 12), ("24_recap", s_recap, 12), ("25_end", s_end, 8)]

NARRATION = {
 "01_hook": "Here's a strange thing. Some space telescopes carry a sunshade the size of a tennis court. Its sunny side can get hotter than eighty degrees Celsius. Its shady side sits at about minus two hundred and thirty three. But wait, isn't space already freezing? Why go to all that trouble?",
 "02_cover": "Let's find out, step by step. First, why heat is such a problem for an infrared telescope. Then, why space doesn't actually cool you down for free. Then the sunshield, the far-away orbit, the radiators and coolers. And finally, we'll follow one particle of light all the way in.",
 "03_spectrum": "Step one: everything glows. Your eyes see a thin slice of light, from about zero point four to zero point seven microns. Infrared is the light just past red, stretching all the way out to about a millimetre. A big infrared telescope works from about zero point six to around twenty eight microns.",
 "04_glow": "And here's the key idea. Every object glows, and the colder it is, the longer the wavelength of its glow. The Sun peaks in visible light. You, at body temperature, glow brightest near nine microns, in the infrared. Cool something down to forty kelvin, and its peak moves way out, past seventy microns.",
 "05_why_ir": "So why look in infrared at all? Light from the most distant galaxies gets stretched as the universe expands, so it arrives as infrared. Infrared slips through clouds of dust, so we can see stars being born inside them. And cool things, like planets and dusty discs, glow in infrared even when they don't shine visibly.",
 "06_selfglow": "Now here's the problem. A telescope at room temperature glows brightest right in the infrared, exactly where it's trying to look. It's like hunting for fireflies with a lamp inside your binoculars. Cool the mirror to forty kelvin, and at ten microns, its glow drops by about thirty five trillion times.",
 "07_vacuum": "Step two: space isn't a fridge. Heat can move in three ways: by touch, by moving air, and by glowing. In space, there's no air, so there's nothing to carry heat away. Only glow is left. That makes space less like a freezer, and more like a vacuum flask that keeps your tea hot.",
 "08_balance": "So what temperature does something settle at in sunlight? Sunlight pours in, and the object glows heat back out, until the two balance. A dark, spinning ball at Earth's distance from the Sun settles near two hundred and seventy eight kelvin. That's about five degrees Celsius. Way too warm for infrared work!",
 "09_sources": "So where does the heat come from? The Sun, by far. But also the Earth, which is warm and glows in infrared, the sunlit Moon, and the telescope's own electronics. And the cold? Deep space itself is only about two point seven kelvin. So the plan is simple: block the heat, and face the cold.",
 "10_layers": "Step three: the sunshield. It's made of five layers of plastic film, each thinner than a human hair, coated with shiny aluminium. There are gaps between the layers, and the gaps get wider towards the edges. Unfolded, a big one is about twenty one by fourteen metres. That's roughly a tennis court.",
 "11_bounce": "So how does it work? The first layer reflects most of the sunlight straight back. The bit it soaks up warms it, and it glows. With no air in between, glowing is the only way heat can move. Much of that glow escapes sideways, out through the open edges. So each layer ends up colder than the one before.",
 "12_t4": "And colder things glow much, much less. The total glow goes with the temperature to the fourth power. Halve the temperature, and you get just one sixteenth of the glow. Go from three hundred kelvin down to forty, and the glow drops by more than three thousand times. So each colder layer passes on far less heat.",
 "13_hotcold": "Put it all together, and the result is amazing. The sunny side can get hotter than eighty degrees Celsius. The shady side, where the telescope lives, gets down to about minus two hundred and thirty three degrees. That's near forty kelvin. More than three hundred degrees of difference, across five thin sheets.",
 "14_leo": "Step four: the far orbit. Why not just orbit close to Earth? Because from low orbit, the warm, glowing Earth fills almost half of the sky. And you'd swing from sunlight into shadow and back, about every ninety minutes. Keeping things steady and cold that way is really hard.",
 "15_l2": "So instead, go far away. About one and a half million kilometres from Earth, on the side away from the Sun, there's a special spot called L two. That's about four times farther than the Moon. From there, the Sun, the Earth and the Moon are all in roughly the same direction. So one shield can block all three!",
 "16_halo": "The telescope doesn't sit exactly at L two. It loops around it in a big orbit, so the Earth never gets in the way of the Sun and casts a shadow on its solar panel. That means steady power, and steady temperatures. L two is a bit like balancing on a hilltop, so small thruster nudges keep it on track.",
 "17_pointing": "There's one rule it can never break. The shield must always face the Sun. So at any moment, the telescope can see a wide band of sky, but never anything towards the Sun. As it travels around the Sun with the Earth over a year, that band sweeps round, and the whole sky comes into view.",
 "18_radiators": "Step five: radiators and coolers. Even in the shade, the cameras and their electronics make some heat. So radiator panels, facing the dark sky, glow that heat away into space. The warmest electronics live down on the sunny side. And thin supports let very little heat creep up from below.",
 "19_passive": "With just shade, the far orbit and radiators, the mirror and most of the cameras cool down to around forty kelvin. No pumps, no coolant. It's called passive cooling, and after launch it took weeks to get that cold. The mirror is also coated with gold, because gold reflects infrared really well.",
 "20_cryo": "But one camera needs even colder. Mid-infrared detectors have to be below about seven kelvin. So it gets its own fridge, called a cryocooler. On the warm side, a compressor squeezes helium gas. The helium flows up to the detector, and when it's allowed to expand, it gets even colder. That's the same basic idea as the fridge in your kitchen.",
 "21_helium": "The old way was a tank of liquid helium. It kept the instruments cold, but it slowly boiled away into space. One earlier infrared space telescope launched in two thousand and three. Its helium ran out in two thousand and nine. After that, it kept working for years, but only with its shortest wavelengths. A cryocooler just needs electricity, so there's nothing to run out.",
 "22_journey": "Step six: let's follow the light. A photon leaves a faraway galaxy. Over its very long trip, it gets stretched into infrared. It arrives in the deep shade of the shield, with the Sun, Earth and Moon all blocked. It bounces off the cold gold mirrors, and lands on a detector so cold that it barely glows. So the faint signal finally stands out.",
 "23_defence": "So, four lines of defence against heat. Sunlight is stopped by the five-layer shield. The glow of the Earth and Moon is handled by the far orbit, where they're all on one side. The telescope's own heat goes out through radiators. And for the last few kelvin, a cryocooler.",
 "24_recap": "Let's recap! Warm things glow in infrared, so an infrared telescope has to be very cold. Space doesn't cool you for free, it's more like a vacuum flask. So we add a five-layer sunshield, a far orbit at L two, radiators that glow heat into deep space, and a cryocooler for the coldest camera.",
 "25_end": "Next episode: how does a hard disk drive store data on a spinning platter? Subscribe so you don't miss it!",
}
OUTPUT = "how_infrared_space_telescopes_stay_cold_ep54_narrated.mp4"

def render(name, fn, dur): S.render_to("ep54", name, fn, dur)

if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(S.preview("ep54", SCENES))
