"""Tech 101, episode 15: How do brain-computer interfaces decode thoughts? Style: paper. Format: deep-dive."""
import math, sys
import numpy as np
from PIL import Image, ImageDraw
import style
from style import clamp, ease, prog, pop, grow, mix
from ep5 import stamp, tick_mark, cross_mark

S = style.get("paper")
W, H, FPS = S.W, S.H, S.FPS
VOICE, SPEED, LANG = S.VOICE, S.SPEED, S.LANG

# one colour per recording method, used the same way in every scene
EEGC, ECOGC, IMPC = S.BLUE, S.EXTRA, S.HILITE
NEUC = S.ACCENT                                   # neurons
PINK, PINK_D = (238, 176, 178), (196, 112, 122)   # brain tissue (generic)
SKIN, BONE, CSF, WHITE = (238, 204, 176), (236, 228, 208), (196, 222, 236), (250, 238, 226)

# ---------------- timing helpers ----------------
BASE = 12.0
def tl(t, dur): return t * BASE / max(dur, 1e-6)
def kin(T, a, d=0.45): return prog(T, a, a + d)
def drop(T, a, dist=60): return (1 - pop(T, a, a + 0.6)) * dist
def popk(T, a, d=0.55): return pop(T, a, a + d)

# ---------------- deterministic noise ----------------
_rng = np.random.default_rng(15)
_ROUGH = [_rng.normal(0, 1, 6000) for _ in range(10)]
def _smooth(a, n):
    k = np.ones(n) / n
    b = np.convolve(a, k, mode="same")
    return b / (b.std() + 1e-9)
_SMOOTH = [_smooth(_rng.normal(0, 1, 6000), 60) for _ in range(10)]
def _interp(a, u):
    x = (u % 1.0) * (len(a) - 1); j = int(x); f = x - j
    return a[j] * (1 - f) + a[min(j + 1, len(a) - 1)] * f
def rough(i, u): return _interp(_ROUGH[i % 10], u)
def smooth(i, u): return _interp(_SMOOTH[i % 10], u)

# ---------------- signal shapes ----------------
def ap_mv(ms, s=1.0):
    """Intracellular action potential (typical textbook values), mV vs ms."""
    if ms < s: return -70.0
    x = ms - s
    if x < 0.6: return -70 + 15 * (x / 0.6) ** 2
    x -= 0.6
    if x < 0.35: return -55 + 85 * math.sin(x / 0.35 * math.pi / 2)
    x -= 0.35
    if x < 0.7: return 30 - 110 * (0.5 - 0.5 * math.cos(x / 0.7 * math.pi))
    x -= 0.7
    return -70 - 10 * math.exp(-x / 0.8)

def ext_spike(x):
    """Extracellular spike seen by a nearby electrode: a sharp dip then a small bump (x in ms from the spike)."""
    return -math.exp(-(x / 0.22) ** 2) + 0.38 * math.exp(-((x - 0.55) / 0.35) ** 2)

SPK_TIMES = [0.07, 0.16, 0.29, 0.36, 0.52, 0.61, 0.74, 0.86, 0.93]
def spike_band(u, times=SPK_TIMES, span_ms=400.0, noise=0.17, seed=0):
    v = noise * rough(seed, u * 0.5)
    for s in times:
        v += ext_spike((u - s) * span_ms)
    return v

# ---------------- drawing helpers ----------------
def trace(d, f, x0, x1, ymid, amp, col, k=1.0, reveal=1.0, width=4, step=2, st=None):
    st = st or S
    if k <= 0.01 or reveal <= 0: return None
    pts, n = [], int((x1 - x0) * clamp(reveal) / step)
    for i in range(n + 1):
        px = x0 + i * step
        pts.append((px, ymid - amp * f((px - x0) / (x1 - x0))))
    if len(pts) > 1: st.line(d, pts, col, width, k)
    return pts[-1] if pts else None

def dashed(d, a, b, col, width=3, k=1.0, dash=16, st=None):
    st = st or S
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    n = max(1, int(L / dash))
    for i in range(0, n, 2):
        u0, u1 = i / n, min(1, (i + 1) / n)
        st.line(d, [(a[0] + (b[0] - a[0]) * u0, a[1] + (b[1] - a[1]) * u0),
                    (a[0] + (b[0] - a[0]) * u1, a[1] + (b[1] - a[1]) * u1)], col, width, k)

def dot(d, xy, r, col, k=1.0, st=None): (st or S).circle(d, xy, r, col, None, k=k, shadow=False)
def along(pts, u): return grow(pts, clamp(u))[-1]

def poly(d, pts, col, k=1.0, shadow=True, outline=None, width=4, st=None):
    st = st or S
    if k <= 0.01: return
    if shadow and st.NAME == "paper":
        d.polygon([(x + 6, y + 9) for x, y in pts], fill=mix(st.BG, (90, 70, 50), 0.22 * clamp(k)))
    d.polygon(pts, fill=st.fade(col, k))
    if outline: st.line(d, list(pts), outline, width, k, closed=True)

def neuron(d, cx, cy, s, col, k=1.0, fire=0.0, axon=True, st=None, seed=0):
    """A generic cut-out neuron: dendrites on the left, soma, axon to the right. fire 0..1 lights it up."""
    st = st or S
    if k <= 0.01: return
    c = mix(col, st.HILITE, clamp(fire))
    r = 42 * s
    for i, a in enumerate((150, 180, 210, 125, 235, 195)[: 6 if s > 0.5 else 4]):
        L = (170 + 30 * ((i + seed) % 3)) * s
        ar = math.radians(a)
        e = (cx + L * math.cos(ar), cy + L * math.sin(ar))
        st.line(d, [(cx, cy), e], c, max(3, int(9 * s)), k)
        for da in (-28, 26):
            br = math.radians(a + da)
            m = (cx + 0.6 * L * math.cos(ar), cy + 0.6 * L * math.sin(ar))
            st.line(d, [m, (m[0] + 0.45 * L * math.cos(br), m[1] + 0.45 * L * math.sin(br))], c, max(2, int(6 * s)), k)
    if axon:
        ax1 = cx + 560 * s
        st.line(d, [(cx, cy), (ax1, cy)], c, max(3, int(9 * s)), k)
        for j in range(4):
            x = cx + (110 + j * 110) * s
            st.box(d, (x, cy - 16 * s, x + 80 * s, cy + 16 * s), mix(st.PANEL, c, 0.35), None, int(14 * s), 0, k, shadow=False)
        for da in (-35, 0, 35):
            br = math.radians(da)
            e = (ax1 + 70 * s * math.cos(br), cy + 70 * s * math.sin(br))
            st.line(d, [(ax1, cy), e], c, max(2, int(6 * s)), k)
            st.circle(d, e, 9 * s, c, None, k=k, shadow=False)
    st.circle(d, (cx, cy), r, c, None, k=k)
    if fire > 0.05:
        st.circle(d, (cx, cy), r * (1.3 + 0.5 * fire), None, st.HILITE, 4, k * fire)

def brain_pts(cx, cy, s=1.0):
    """Generic side-view brain outline (front to the left)."""
    pts = []
    for i in range(72):
        a = 2 * math.pi * i / 72
        x, y = math.cos(a), math.sin(a)
        rx, ry = 270, 190
        if y > 0: ry = 150 - 40 * max(0, x)          # flatter underside, tucked in at the back
        if y > 0 and -0.3 < x < 0.5: ry += 30 * math.exp(-((x - 0.05) / 0.3) ** 2)   # temporal lobe
        pts.append((cx + rx * x * s, cy + ry * y * s))
    return pts

def brain(d, cx, cy, s=1.0, k=1.0, st=None, folds=True):
    st = st or S
    if k <= 0.01: return
    # cerebellum and brainstem first (behind)
    st.circle(d, (cx + 175 * s, cy + 120 * s), 70 * s, mix(PINK, PINK_D, 0.35), None, k=k)
    st.box(d, (cx + 60 * s, cy + 110 * s, cx + 115 * s, cy + 240 * s), mix(PINK, PINK_D, 0.25), None, int(20 * s), 0, k)
    poly(d, brain_pts(cx, cy, s), PINK, k)
    if folds:
        fc = mix(PINK, PINK_D, 0.8)
        for j, (y0, amp, ph) in enumerate(((-110, 14, 0), (-55, 16, 1.3), (0, 14, 2.1), (55, 12, 0.7))):
            x0, x1 = cx - (210 - abs(j - 1.5) * 20) * s, cx + (200 - abs(j - 1.5) * 25) * s
            pts = [(x, cy + y0 * s + amp * s * math.sin((x - cx) / (34 * s) + ph)) for x in np.arange(x0, x1, 6)]
            st.line(d, pts, fc, max(2, int(5 * s)), k)
        # central sulcus: a curve running down from the top
        pts = [(cx + (20 - 40 * u) * s + 10 * s * math.sin(u * 9), cy + (-185 + 230 * u) * s) for u in np.linspace(0, 1, 30)]
        st.line(d, pts, PINK_D, max(3, int(6 * s)), k)

def head_top(d, cx, cy, r, k=1.0, st=None, col=None):
    """Generic top view of a head: circle, nose bump at the top, ears at the sides."""
    st = st or S
    if k <= 0.01: return
    col = col or SKIN
    poly(d, [(cx - 34, cy - r + 8), (cx, cy - r - 44), (cx + 34, cy - r + 8)], col, k)
    for sx in (-1, 1):
        st.box(d, (cx + sx * r - 22, cy - 50, cx + sx * r + 22, cy + 50), col, None, 20, 0, k)
    st.circle(d, (cx, cy), r, col, None, k=k)
    st.text(d, (cx, cy - r - 70), "front", 24, st.DIM, "Bold", "mm", k=k)

def screen(d, xy, k=1.0, st=None):
    st = st or S
    x0, y0, x1, y1 = xy
    st.box(d, xy, st.PANEL, st.LINE, 20, 5, k)
    st.box(d, ((x0 + x1) / 2 - 40, y1, (x0 + x1) / 2 + 40, y1 + 40), st.LINE, None, 4, 0, k, shadow=False)
    st.box(d, ((x0 + x1) / 2 - 110, y1 + 36, (x0 + x1) / 2 + 110, y1 + 54), st.LINE, None, 9, 0, k, shadow=False)

def cursor(d, x, y, s=1.0, col=None, k=1.0, st=None):
    st = st or S
    col = col or st.TXT
    if k <= 0.01: return
    pts = [(x, y), (x, y + 46 * s), (x + 12 * s, y + 34 * s), (x + 22 * s, y + 56 * s), (x + 32 * s, y + 51 * s),
           (x + 22 * s, y + 30 * s), (x + 38 * s, y + 30 * s)]
    d.polygon(pts, fill=st.fade(col, k))

def target(d, c, r, col, k=1.0, st=None):
    st = st or S
    st.circle(d, c, r, None, col, 6, k)
    st.circle(d, c, r * 0.55, None, col, 6, k)
    dot(d, c, r * 0.2, col, k, st)

def panel(d, xy, title, col, k, tsize=30, st=None):
    st = st or S
    st.box(d, xy, st.PANEL, None, 24, 0, k)
    if title: st.text(d, (xy[0] + 28, xy[1] + 36), title, tsize, col, "Bold", "lm", k=k)

def spikes_raster(d, times, x0, x1, y, h, col, k=1.0, upto=1.0, width=5, st=None):
    st = st or S
    for s in times:
        if s <= upto:
            x = x0 + (x1 - x0) * s
            st.line(d, [(x, y - h / 2), (x, y + h / 2)], col, width, k)

def rate_times(n, seed):
    r = np.random.default_rng(seed)
    return sorted(r.uniform(0.02, 0.98, n).tolist())

# ================= scenes =================
# ---------- hook + cover ----------
def s_hook(d, t, dur):
    S.chrome(d, "", "Reading minds?", "Imagine reaching for a cup... and a cursor moves. Is the computer reading a mind?", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.2)
    hx, hy = 470, 470
    oy = drop(T, 0.2)
    S.box(d, (hx - 170, hy + 110 + oy, hx + 170, hy + 360 + oy), mix(S.LINE, S.PANEL, 0.75), None, 90, 0, k)
    S.circle(d, (hx, hy + oy), 105, SKIN, None, k=k)
    ix, iy = hx + 40, hy - 100 + oy
    dot(d, (ix, iy), 16, IMPC, kin(T, 1.0))
    if T > 1.2:
        ph = (t * 1.2) % 1
        S.circle(d, (ix, iy), 18 + 40 * ph, None, IMPC, 4, (1 - ph) * kin(T, 1.2))
    path = [(ix, iy), (ix + 160, iy - 70), (900, iy - 70), (1040, 380)]
    kk = prog(T, 1.4, 2.4)
    if kk > 0: S.line(d, grow(path, kk), S.DIM, 5)
    if T > 2.6:
        for j in range(3):
            dot(d, along(path, (t * 0.6 + j / 3) % 1), 9, IMPC, kin(T, 2.6))
    sk = kin(T, 0.9)
    screen(d, (1040, 280, 1720, 700), sk)
    tg = (1560, 420)
    target(d, tg, 50, S.GOOD, kin(T, 1.6))
    u = ease(prog(T, 3.2, 7.0))
    sx, sy = 1160, 600
    cx, cy = sx + (tg[0] - sx) * u, sy + (tg[1] - sy) * u - 60 * math.sin(u * math.pi)
    cursor(d, cx - 8, cy - 6, 1.0, S.TXT, sk)
    # thought bubble
    bk = kin(T, 4.5)
    for i, (bx, by, br) in enumerate(((hx + 110, hy - 150, 12), (hx + 145, hy - 182, 18))):
        S.circle(d, (bx, by + oy), br, S.PANEL, S.LINE, 3, bk)
    S.pill(d, (hx + 330, hy - 225), "reach for the cup...", 30, S.EXTRA, kin(T, 4.8))
    if T > 8.0:
        stamp(d, (1380, 790), "NOT QUITE!", S.BAD, 46, -6, kin(T, 8.0), popk(T, 8.0))

def s_cover(d, t, dur):
    S.chrome(d, "", "Here's what we'll cover", "Where the signal comes from, how we listen, clean it, decode it, then tricks without surgery and the loop.", t, dur)
    T = tl(t, dur)
    items = [("1", "The spark", "how neurons signal", NEUC), ("2", "Listening in", "three places for an electrode", EEGC),
             ("3", "Cleaning up", "amplify, filter, count", ECOGC), ("4", "Decoding", "from spikes to intended movement", IMPC),
             ("5", "No surgery", "three EEG tricks", S.GOOD), ("6", "The loop", "and what's still hard", S.BAD)]
    hi = int(t / 1.4) % 6 if T > 6.0 else -1
    for i, (n, a, b, c) in enumerate(items):
        st = 0.5 + i * 0.6
        kk = kin(T, st, 0.35)
        if kk <= 0.01: continue
        col, row = i % 2, i // 2
        x, y = 170 + col * 810, 250 + row * 180 + drop(T, st, 50)
        S.box(d, (x, y, x + 760, y + 150), S.PANEL, c if i == hi else None, 20, 5, kk)
        p = popk(T, st + 0.15)
        S.circle(d, (x + 75, y + 75), 42 * max(0.01, p), c, None, k=kk)
        S.text(d, (x + 75, y + 75), n, 40, S.ON_ACCENT, "Bold", "mm", k=kk)
        S.text(d, (x + 145, y + 52), a, 42, S.TXT, "Bold", "lm", k=kk)
        S.text(d, (x + 145, y + 104), b, 30, S.DIM, "SemiBold", "lm", k=kk)

# ---------- STEP 1 · THE SPARK ----------
def s_neuron(d, t, dur):
    S.chrome(d, "STEP 1 · THE SPARK", "Tens of billions of tiny batteries", "Each neuron holds a small voltage across its membrane: typically about -70 mV at rest.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.4)
    neuron(d, 760, 520 + drop(T, 0.4), 1.0, NEUC, k)
    for i, (lab, x, y) in enumerate((("dendrites: inputs", 430, 300), ("cell body", 760, 650), ("axon: output", 1100, 440))):
        S.pill(d, (x, y), lab, 26, S.LINE, kin(T, 2.0 + i * 0.5))
    # a cut-out battery
    bk = kin(T, 4.4)
    bx, by = 1540, 560 + drop(T, 4.4)
    S.box(d, (bx - 90, by - 150, bx + 90, by + 150), S.PANEL, S.LINE, 22, 5, bk)
    S.box(d, (bx - 34, by - 176, bx + 34, by - 150), S.LINE, None, 6, 0, bk, shadow=False)
    S.box(d, (bx - 74, by + 10, bx + 74, by + 134), NEUC, None, 14, 0, bk, shadow=False)
    S.text(d, (bx, by - 70), "-70", 54, S.TXT, "Bold", "mm", k=bk)
    S.text(d, (bx, by - 22), "mV", 32, S.DIM, "Bold", "mm", k=bk)
    S.text(d, (bx, by + 72), "inside", 30, S.ON_ACCENT, "Bold", "mm", k=bk)
    S.text(d, (bx, by + 196), "typical resting value", 26, S.DIM, "SemiBold", "mm", k=kin(T, 5.0))
    if T > 6.5:
        stamp(d, (420, 760), "tens of billions of neurons", S.EXTRA, 34, -4, kin(T, 6.5), popk(T, 6.5))

def s_spike(d, t, dur):
    S.chrome(d, "STEP 1 · THE SPARK", "A spike: all or nothing", "For about a millisecond the voltage flips, to around +30 mV, then snaps back.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    x0, x1, y0, y1 = 360, 1580, 270, 800
    S.box(d, (x0 - 60, y0 - 20, x1 + 60, y1 + 10), S.PANEL, None, 24, 0, k)
    def ym(mv): return 740 - (mv + 90) / 130 * 440
    def xm(ms): return x0 + 60 + (ms / 5.0) * (x1 - x0 - 120)
    for mv, lab, c in ((-70, "rest  -70 mV", S.DIM), (-55, "threshold  about -55 mV", S.BAD), (0, "0 mV", S.DIM)):
        dashed(d, (xm(0), ym(mv)), (xm(5), ym(mv)), mix(S.PANEL, c, 0.6), 3, kin(T, 0.8))
        S.text(d, (xm(5) - 10, ym(mv) - 20), lab, 24, c, "Bold", "rm", k=kin(T, 0.8))
    rv = prog(T, 1.4, 5.5)
    pts = [(xm(ms), ym(ap_mv(ms))) for ms in np.linspace(0, 5.0 * rv, max(2, int(400 * rv)))]
    if len(pts) > 1: S.line(d, pts, NEUC, 7, k)
    pk = kin(T, 5.8)
    S.pill(d, (xm(1.95) + 170, ym(30)), "about +30 mV", 28, NEUC, pk)
    # 1 ms bracket
    bk = kin(T, 6.6)
    S.line(d, [(xm(1.6), ym(-88)), (xm(1.6), ym(-80)), (xm(2.6), ym(-80)), (xm(2.6), ym(-88))], S.TXT, 4, bk)
    S.text(d, (xm(2.1), ym(-88) + 22), "about 1 ms", 26, S.TXT, "Bold", "mm", k=bk)
    S.text(d, (x0 - 30, y0 + 10), "voltage", 24, S.DIM, "Bold", "lm", k=k)
    S.pill(d, (1580, 230), "typical values", 24, S.LINE, kin(T, 1.0))
    if T > 8.0:
        stamp(d, (1380, 330), "ALL OR NOTHING", S.HILITE, 44, -5, kin(T, 8.0), popk(T, 8.0))

def s_rate(d, t, dur):
    S.chrome(d, "STEP 1 · THE SPARK", "The code is in the rhythm", "Every spike looks the same, so the message is in when, and how often, they happen.", t, dur)
    T = tl(t, dur)
    rows = [("quiet", 3, 31, S.DIM), ("busy", 14, 32, NEUC), ("very busy", 45, 33, S.HILITE)]
    head = prog(T, 1.5, 8.0)
    x0, x1 = 520, 1500
    for i, (lab, n, seed, c) in enumerate(rows):
        a = 0.4 + i * 0.4
        k = kin(T, a)
        y = 330 + i * 165 + drop(T, a, 40)
        S.box(d, (150, y - 62, 1770, y + 62), S.PANEL, None, 22, 0, k)
        S.text(d, (190, y), lab, 38, S.TXT, "Bold", "lm", k=k)
        S.line(d, [(x0, y + 38), (x1, y + 38)], mix(S.PANEL, S.LINE, 0.3), 3, k)
        ts = rate_times(n, seed)
        spikes_raster(d, ts, x0, x1, y, 60, c, k, head, 5)
        cnt = sum(1 for s in ts if s <= head)
        S.text(d, (1640, y), str(cnt), 54, c if c != S.DIM else S.TXT, "Bold", "mm", k=k)
    if 0 < head < 1:
        x = x0 + (x1 - x0) * head
        S.line(d, [(x, 250), (x, 790)], S.BAD, 3, kin(T, 1.5))
    S.text(d, ((x0 + x1) / 2, 812), "one second", 28, S.DIM, "Bold", "mm", k=kin(T, 1.0))
    S.text(d, (1640, 250), "spikes", 26, S.DIM, "Bold", "mm", k=kin(T, 1.0))
    S.pill(d, (300, 812), "example rates", 24, S.LINE, kin(T, 1.0))

def s_field(d, t, dur):
    S.chrome(d, "STEP 1 · THE SPARK", "Listening from outside the cell", "Close up: one neuron's sharp blips. Further away: many neurons blur into slower waves.", t, dur)
    T = tl(t, dur)
    ka, kb = kin(T, 0.3), kin(T, 4.2)
    panel(d, (140, 240, 930, 810), "UP CLOSE", IMPC, ka)
    panel(d, (990, 240, 1780, 810), "FURTHER AWAY", EEGC, kb)
    fire = max(0, 1 - ((t * 1.1) % 1.6) / 0.25) if T > 1.5 else 0
    neuron(d, 400, 470, 0.55, NEUC, ka, fire, axon=True)
    # current ripples
    if fire > 0:
        for r in (70, 110):
            S.circle(d, (400, 470), r, None, mix(S.PANEL, NEUC, 0.5), 3, ka * fire)
    # needle electrode
    S.line(d, [(560, 280), (470, 420)], IMPC, 8, kin(T, 0.9))
    dot(d, (470, 420), 8, IMPC, kin(T, 0.9))
    S.text(d, (580, 300), "electrode tip", 24, IMPC, "Bold", "lm", k=kin(T, 1.1))
    ts = [0.15, 0.48, 0.81]
    trace(d, lambda u: 0.12 * rough(3, u * 0.3) + sum(ext_spike((u - s) * 60) for s in ts), 190, 880, 700, 70, IMPC, ka,
          prog(T, 1.6, 3.6), 5)
    S.text(d, (535, 785), "sharp blips: single spikes", 26, S.DIM, "SemiBold", "mm", k=kin(T, 3.0))
    # far panel: many small neurons
    r = np.random.default_rng(4)
    pos = [(1060 + r.uniform(0, 650), 470 + r.uniform(0, 150)) for _ in range(40)]
    for j, (x, y) in enumerate(pos):
        f = 0.5 + 0.5 * math.sin(t * 3 + j * 1.7)
        S.circle(d, (x, y), 11, mix(NEUC, S.HILITE, f * 0.6), None, k=kb, shadow=False)
    S.box(d, (1300, 300, 1470, 340), EEGC, None, 18, 0, kin(T, 4.8))
    S.text(d, (1385, 370), "distant electrode", 24, EEGC, "Bold", "mm", k=kin(T, 5.0))
    trace(d, lambda u: 0.5 * math.sin(u * 2 * math.pi * 2.2) + 0.35 * smooth(2, u * 0.06), 1040, 1730, 700, 55,
          EEGC, kb, prog(T, 5.2, 7.4), 5)
    S.text(d, (1385, 785), "many neurons summed: slow waves", 26, S.DIM, "SemiBold", "mm", k=kin(T, 6.6))
    S.pill(d, (535, 240), "within a fraction of a millimetre", 26, IMPC, kin(T, 2.4))

# ---------- STEP 2 · LISTENING IN ----------
def cortex_y(x): return 520 + 12 * math.sin(x / 38) + 6 * math.sin(x / 15)

def layers(d, T, x0=160, x1=1320, k=1.0):
    S.box(d, (x0, 300, x1, 830), WHITE, None, 26, 0, k)
    bands = [(300, 362, SKIN, "scalp"), (362, 452, BONE, "skull"), (452, 500, CSF, "fluid + membranes")]
    for i, (a, b, c, lab) in enumerate(bands):
        kk = kin(T, 0.3 + i * 0.3)
        d.rectangle([x0, a, x1, b], fill=S.fade(c, kk))
        S.text(d, (x0 + 24, (a + b) / 2), lab, 26, S.TXT, "Bold", "lm", k=kk)
    kk = kin(T, 1.2)
    pts = [(x, cortex_y(x)) for x in range(x0, x1 + 1, 6)] + [(x1, 720), (x0, 720)]
    d.polygon(pts, fill=S.fade(PINK, kk))
    S.text(d, (x0 + 24, 640), "cortex (grey matter)", 26, S.TXT, "Bold", "lm", k=kk)
    S.text(d, (x0 + 24, 775), "white matter", 26, S.DIM, "Bold", "lm", k=kk)
    r = np.random.default_rng(9)
    for j in range(26):
        x, y = x0 + 420 + r.uniform(0, x1 - x0 - 460), 570 + r.uniform(0, 130)
        poly(d, [(x, y - 10), (x - 8, y + 6), (x + 8, y + 6)], mix(PINK, NEUC, 0.7), kk, shadow=False)

def s_layers(d, t, dur):
    S.chrome(d, "STEP 2 · LISTENING IN", "Three places to listen", "On the scalp, on the brain's surface, or inside the tissue. Closer means clearer, and more surgery.", t, dur)
    T = tl(t, dur)
    layers(d, T)
    # 1 EEG disc on the scalp
    k1 = kin(T, 2.2)
    S.box(d, (560, 268 + drop(T, 2.2, 40), 660, 300 + drop(T, 2.2, 40)), EEGC, None, 14, 0, k1)
    S.text(d, (610, 245), "1", 34, EEGC, "Bold", "mm", k=k1)
    # 2 ECoG strip on the cortex
    k2 = kin(T, 3.2)
    pts = [(x, cortex_y(x) - 8) for x in range(820, 1000, 6)]
    S.line(d, pts, ECOGC, 12, k2)
    for x in range(835, 1000, 40): dot(d, (x, cortex_y(x) - 8), 7, S.PANEL, k2)
    S.text(d, (910, cortex_y(910) - 46), "2", 34, ECOGC, "Bold", "mm", k=k2)
    # 3 implant needles
    k3 = kin(T, 4.2)
    S.box(d, (1110, cortex_y(1110) - 34, 1250, cortex_y(1110) - 14), IMPC, None, 6, 0, k3, shadow=False)
    for x in range(1120, 1250, 22):
        S.line(d, [(x, cortex_y(1110) - 14), (x, cortex_y(1110) - 14 + 110 * prog(T, 4.4, 5.0))], IMPC, 5, k3)
    S.text(d, (1180, cortex_y(1110) - 66), "3", 34, IMPC, "Bold", "mm", k=k3)
    # legend
    items = [("1", "Scalp: EEG", "no surgery", EEGC), ("2", "Brain surface: ECoG", "under the skull", ECOGC),
             ("3", "Inside the cortex", "an implant", IMPC)]
    for i, (n, a, b, c) in enumerate(items):
        kk = kin(T, 5.4 + i * 0.5)
        y = 330 + i * 150 + drop(T, 5.4 + i * 0.5, 40)
        S.box(d, (1370, y, 1790, y + 124), S.PANEL, None, 20, 0, kk)
        S.circle(d, (1424, y + 62), 32, c, None, k=kk)
        S.text(d, (1424, y + 62), n, 32, S.ON_ACCENT, "Bold", "mm", k=kk)
        S.text(d, (1476, y + 44), a, 30, S.TXT, "Bold", "lm", k=kk)
        S.text(d, (1476, y + 86), b, 26, S.DIM, "SemiBold", "lm", k=kk)

def eeg_wave(u, closed_from=0.5):
    ts = u * 4.0
    v = 0.35 * smooth(5, u * 0.8) + 0.18 * rough(6, u * 0.2)
    if u > closed_from:
        env = 0.75 + 0.25 * math.sin(ts * 2.3)
        v += env * math.sin(2 * math.pi * 10 * ts) * prog(u, closed_from, closed_from + 0.05)
    return v

def s_eeg(d, t, dur):
    S.chrome(d, "STEP 2 · LISTENING IN", "EEG: listening through the skull", "No surgery. But the skull blurs things: tens of microvolts, from patches centimetres across.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    hx, hy = 470, 560
    head_top(d, hx, hy + drop(T, 0.3), 210, k)
    r = np.random.default_rng(3)
    sites = [(0, -150), (-80, -130), (80, -130), (-150, -60), (-60, -60), (60, -60), (150, -60), (-170, 20), (-80, 20),
             (0, 20), (80, 20), (170, 20), (-150, 100), (-60, 100), (60, 100), (150, 100), (-80, 165), (0, 175), (80, 165)]
    for i, (sx, sy) in enumerate(sites):
        dot(d, (hx + sx, hy + sy + drop(T, 0.3)), 15, EEGC, kin(T, 1.0 + i * 0.06))
    S.pill(d, (hx, 850 - 40), "electrodes in a cap", 26, EEGC, kin(T, 2.4))
    kp = kin(T, 2.8)
    panel(d, (860, 250, 1780, 640), "ONE EEG CHANNEL", EEGC, kp)
    trace(d, eeg_wave, 900, 1740, 470, 85, EEGC, kp, prog(T, 3.2, 7.6), 4)
    S.text(d, (1110, 600), "eyes open", 26, S.DIM, "Bold", "mm", k=kin(T, 4.2))
    S.text(d, (1530, 600), "eyes closed: alpha, about 10 Hz", 26, S.TXT, "Bold", "mm", k=kin(T, 6.4))
    dashed(d, (1320, 300), (1320, 620), S.LINE, 3, kin(T, 5.6))
    S.line(d, [(1750, 268), (1750, 318)], S.TXT, 4, kin(T, 4.0))
    S.text(d, (1736, 293), "50 µV", 22, S.TXT, "Bold", "rm", k=kin(T, 4.0))
    for i, s in enumerate(("tens of microvolts", "centimetre-sized patches", "no surgery")):
        S.pill(d, (980 + i * 300 + (i * 10), 720), s, 26, (EEGC, S.LINE, S.GOOD)[i], kin(T, 7.8 + i * 0.5))

def s_ecog(d, t, dur):
    S.chrome(d, "STEP 2 · LISTENING IN", "ECoG: on the brain's surface", "Under the skull, a thin electrode sheet hears larger, sharper signals. Often used in epilepsy care.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    bx, by = 520, 540 + drop(T, 0.3)
    brain(d, bx, by, 1.0, k)
    # electrode sheet on the side of the brain
    ks = kin(T, 1.6)
    sx0, sy0 = bx - 170, by - 120
    S.box(d, (sx0, sy0, sx0 + 300, sy0 + 150), mix(S.PANEL, ECOGC, 0.25), ECOGC, 14, 4, ks)
    for i in range(8):
        for j in range(4):
            dot(d, (sx0 + 26 + i * 35, sy0 + 24 + j * 34), 8, ECOGC, ks)
    S.line(d, [(sx0 + 300, sy0 + 20), (sx0 + 420, sy0 - 60), (sx0 + 520, sy0 - 70)], ECOGC, 6, ks)
    S.pill(d, (bx, by + 290), "a thin sheet of electrodes", 26, ECOGC, kin(T, 2.4))
    kp = kin(T, 3.0)
    panel(d, (960, 250, 1780, 790), "SAME ACTIVITY, TWO VIEWS", S.TXT, kp)
    S.text(d, (1000, 340), "scalp (EEG)", 26, EEGC, "Bold", "lm", k=kp)
    trace(d, lambda u: 0.5 * smooth(7, u * 0.6), 1000, 1740, 430, 35, EEGC, kp, prog(T, 3.4, 6.0), 4)
    S.text(d, (1000, 540), "surface (ECoG)", 26, ECOGC, "Bold", "lm", k=kin(T, 4.4))
    trace(d, lambda u: 0.55 * smooth(7, u * 0.6) * 2 + 0.25 * rough(7, u * 0.6) * (0.4 + 0.6 * max(0, math.sin(u * 9))),
          1000, 1740, 645, 26, ECOGC, kin(T, 4.4), prog(T, 4.6, 7.2), 4)
    S.text(d, (1370, 768), "larger, sharper, millimetre detail", 26, S.DIM, "SemiBold", "mm", k=kin(T, 7.0))
    if T > 8.0:
        stamp(d, (520, 300), "often used to plan epilepsy surgery", S.EXTRA, 28, -4, kin(T, 8.0), popk(T, 8.0))

def s_implant(d, t, dur):
    S.chrome(d, "STEP 2 · LISTENING IN", "An implant: inside the cortex", "A tiny grid of needle electrodes, a few millimetres across. Each tip hears single neurons.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    # side view: base + needles into cortex
    panel(d, (140, 240, 1000, 810), "SIDE VIEW (not to scale)", S.DIM, k, 24)
    ytop = 420
    pts = [(x, ytop + 8 * math.sin(x / 40)) for x in range(170, 971, 6)] + [(970, 790), (170, 790)]
    d.polygon(pts, fill=S.fade(PINK, k))
    r = np.random.default_rng(11)
    cells = [(200 + r.uniform(0, 750), 470 + r.uniform(0, 290)) for _ in range(22)]
    fire_i = int(t * 1.3) % len(cells)
    for j, (x, y) in enumerate(cells):
        f = max(0, 1 - ((t * 1.3) % 1) * 3) if j == fire_i else 0
        poly(d, [(x, y - 14), (x - 11, y + 8), (x + 11, y + 8)], mix(mix(PINK, NEUC, 0.7), S.HILITE, f), k, shadow=False)
    kb = kin(T, 1.2)
    by = 330 + drop(T, 1.2, 50)
    S.box(d, (330, by, 810, by + 40), IMPC, None, 8, 0, kb)
    for i in range(10):
        x = 350 + i * 49
        S.line(d, [(x, by + 40), (x, by + 40 + 230 * prog(T, 1.6, 2.6))], mix(IMPC, S.TXT, 0.3), 6, kb)
        dot(d, (x, by + 270), 6 * prog(T, 2.4, 2.6), IMPC, kb)
    S.line(d, [(830, by + 40), (830, by + 270)], S.TXT, 3, kin(T, 3.0))
    S.text(d, (846, by + 155), "about 1 mm", 24, S.TXT, "Bold", "lm", k=kin(T, 3.0))
    S.line(d, [(350, by - 22), (791, by - 22)], S.TXT, 3, kin(T, 3.4))
    S.text(d, (570, by - 48), "a few millimetres", 24, S.TXT, "Bold", "mm", k=kin(T, 3.4))
    # top view grid
    kg = kin(T, 4.4)
    panel(d, (1060, 240, 1780, 520), "TOP VIEW", S.DIM, kg, 24)
    for i in range(10):
        for j in range(10):
            dot(d, (1320 + i * 22, 300 + j * 22), 6, IMPC, kin(T, 4.6 + (i + j) * 0.03))
    S.text(d, (1600, 400), "about", 28, S.DIM, "Bold", "mm", k=kg)
    S.text(d, (1600, 450), "100", 54, IMPC, "Bold", "mm", k=kg)
    # per-electrode channels
    kc = kin(T, 6.2)
    panel(d, (1060, 560, 1780, 810), "", S.DIM, kc)
    for c in range(3):
        ts = rate_times(4 + c * 3, 50 + c)
        trace(d, lambda u, ts=ts: 0.12 * rough(c, u * 0.3) + sum(ext_spike((u - s) * 90) for s in ts),
              1100, 1740, 615 + c * 72, 26, IMPC, kc, prog(T, 6.4 + c * 0.4, 8.4 + c * 0.4), 3)
    S.pill(d, (1420, 830), "one channel per electrode", 24, IMPC, kin(T, 8.6))

def s_tradeoff(d, t, dur):
    S.chrome(d, "STEP 2 · LISTENING IN", "The trade-off", "The closer you listen, the sharper the picture, and the bigger the surgery and risk.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    ox, oy, x1, y1 = 360, 780, 1500, 280
    S.box(d, (ox - 120, y1 - 40, 1790, oy + 60), S.PANEL, None, 24, 0, k)
    S.arrow(d, (ox, oy), (x1, oy), S.TXT, 5, kin(T, 0.6))
    S.arrow(d, (ox, oy), (ox, y1), S.TXT, 5, kin(T, 0.6))
    S.text(d, ((ox + x1) / 2, oy + 32), "more surgery and risk", 28, S.TXT, "Bold", "mm", k=kin(T, 0.9))
    S.text(d, (ox - 20, y1 + 10), "detail", 28, S.TXT, "Bold", "rm", k=kin(T, 0.9))
    dashed(d, (ox + 60, oy - 40), (x1 - 60, y1 + 50), mix(S.PANEL, S.LINE, 0.5), 4, kin(T, 7.0))
    pts = [("EEG", "safe and easy, but blurry", EEGC, (ox + 170, oy - 110)),
           ("ECoG", "clearer, needs surgery", ECOGC, (ox + 580, oy - 270)),
           ("Implant", "sharpest, from a tiny patch", IMPC, (ox + 960, oy - 420))]
    for i, (n, sub, c, (x, y)) in enumerate(pts):
        a = 1.8 + i * 1.6
        p = popk(T, a)
        if p <= 0.02: continue
        S.circle(d, (x, y), 30 * p, c, None, k=1)
        S.text(d, (x + 50, y - 16), n, 40, c, "Bold", "lm", k=kin(T, a + 0.2))
        S.text(d, (x + 50, y + 26), sub, 26, S.DIM, "SemiBold", "lm", k=kin(T, a + 0.4))
    S.pill(d, (720, 300), "depends on the job", 26, S.GOOD, kin(T, 8.4))

# ---------- STEP 3 · CLEANING UP ----------
def s_amp(d, t, dur):
    S.chrome(d, "STEP 3 · CLEANING UP", "Amplify, then digitise", "Spikes at an implant are tiny: tens to hundreds of microvolts. Amplify them, then sample fast.", t, dur)
    T = tl(t, dur)
    y = 500
    k1 = kin(T, 0.3)
    panel(d, (130, 330, 520, 670), "AT THE TIP", IMPC, k1, 26)
    ts = [0.3, 0.7]
    f = lambda u: 0.14 * rough(1, u * 0.3) + sum(ext_spike((u - s) * 40) for s in ts)
    trace(d, f, 160, 490, y + 20, 22, IMPC, k1, prog(T, 0.6, 2.0), 3)
    S.pill(d, (325, 620), "about 100 µV (example)", 22, S.LINE, kin(T, 1.6))
    # amplifier triangle
    ka = kin(T, 2.4)
    S.line(d, [(520, y), (600, y)], S.LINE, 5, ka)
    poly(d, [(600, y - 110), (600, y + 110), (790, y)], S.GOOD, ka)
    S.text(d, (668, y), "×1000+", 30, S.ON_ACCENT, "Bold", "mm", k=ka)
    S.text(d, (695, y + 150), "amplifier", 26, S.DIM, "Bold", "mm", k=ka)
    S.line(d, [(790, y), (840, y)], S.LINE, 5, ka)
    k2 = kin(T, 3.4)
    panel(d, (840, 330, 1230, 670), "BIGGER", S.GOOD, k2, 26)
    trace(d, f, 870, 1200, y + 20, 110, S.GOOD, k2, prog(T, 3.6, 5.0), 4)
    # ADC
    kc = kin(T, 5.4)
    S.line(d, [(1230, y), (1290, y)], S.LINE, 5, kc)
    S.chip(d, 1290, y - 90, 220, 180, "ADC", "digitise", ECOGC, kc)
    S.line(d, [(1510, y), (1560, y)], S.LINE, 5, kc)
    # sample stream
    kd = kin(T, 6.4)
    for i in range(9):
        x = 1575 + ((t * 70 + i * 30) % 200)
        v = int(500 + 400 * math.sin(i * 1.7 + t))
        S.text(d, (x, y - 120 + i * 30), str(v), 22, S.TXT, "Bold", "lm", mono=True, k=kd * (1 - abs(x - 1675) / 120))
    if T > 7.4:
        stamp(d, (1380, 760), "often ~30 000 samples a second", ECOGC, 32, -4, kin(T, 7.4), popk(T, 7.4))

def broadband(u):
    return 0.9 * math.sin(u * 2 * math.pi * 3) + 0.35 * smooth(4, u * 0.4) + 0.6 * spike_band(u, span_ms=300)

def s_filter(d, t, dur):
    S.chrome(d, "STEP 3 · CLEANING UP", "Split it in two", "Below a few hundred hertz: slow field potentials. A few hundred to a few thousand hertz: spikes.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    panel(d, (300, 240, 1620, 450), "RAW SIGNAL", S.TXT, k, 26)
    trace(d, broadband, 340, 1580, 360, 45, S.TXT, k, prog(T, 0.6, 2.6), 3)
    for i, (x, lab, c) in enumerate(((560, "low-pass filter", EEGC), (1360, "high-pass filter", IMPC))):
        kk = kin(T, 3.0 + i * 0.4)
        S.arrow(d, (x, 455), (x, 520), S.LINE, 5, kk)
        S.pill(d, (x, 548), lab, 26, c, kk)
    ka = kin(T, 4.0)
    panel(d, (140, 590, 940, 830), "SLOW: local field potential", EEGC, ka, 26)
    trace(d, lambda u: 0.9 * math.sin(u * 2 * math.pi * 3) + 0.35 * smooth(4, u * 0.4), 180, 900, 730, 38, EEGC, ka,
          prog(T, 4.2, 6.0), 4)
    S.text(d, (900, 628), "below a few hundred Hz", 22, S.DIM, "Bold", "rm", k=ka)
    kb = kin(T, 6.2)
    panel(d, (980, 590, 1780, 830), "FAST: spikes", IMPC, kb, 26)
    trace(d, lambda u: spike_band(u, span_ms=300), 1020, 1740, 720, 55, IMPC, kb, prog(T, 6.4, 8.2), 3)
    S.text(d, (1740, 628), "~300 Hz to a few kHz", 22, S.DIM, "Bold", "rm", k=kb)

def s_threshold(d, t, dur):
    S.chrome(d, "STEP 3 · CLEANING UP", "Count the spikes", "Set a threshold a few times the noise. Each crossing counts as a spike, then count them per bin.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    x0, x1, ym, amp = 200, 1720, 430, 150
    panel(d, (150, 240, 1770, 610), "", S.TXT, k)
    rv = prog(T, 0.6, 3.0)
    trace(d, lambda u: spike_band(u), x0, x1, ym, amp, IMPC, k, rv, 3)
    thr = -0.6
    kt = kin(T, 3.2)
    dashed(d, (x0, ym - amp * thr), (x1, ym - amp * thr), S.BAD, 4, kt)
    S.text(d, (x0 + 10, 268), "threshold (a few × the noise)", 24, S.BAD, "Bold", "lm", k=kt)
    head = prog(T, 4.0, 7.5)
    xs = [x0 + (x1 - x0) * s for s in SPK_TIMES]
    for i, s in enumerate(SPK_TIMES):
        if s <= head:
            dot(d, (xs[i], ym + amp * 0.98), 12, S.BAD, 1)
            S.line(d, [(xs[i], 650), (xs[i], 700)], S.TXT, 6, 1)
    if 0 < head < 1:
        x = x0 + (x1 - x0) * head
        S.line(d, [(x, 250), (x, 600)], S.TXT, 2, kt)
    S.text(d, (150, 675), "spikes", 24, S.DIM, "Bold", "lm", k=kin(T, 4.0))
    # bins
    kb = kin(T, 7.8)
    nb = 8
    for b in range(nb):
        a, c = b / nb, (b + 1) / nb
        bx0, bx1 = x0 + (x1 - x0) * a, x0 + (x1 - x0) * c
        n = sum(1 for s in SPK_TIMES if a <= s < c)
        S.box(d, (bx0 + 6, 730, bx1 - 6, 800), mix(S.PANEL, IMPC, 0.15 + 0.3 * n), None, 12, 0, kin(T, 7.8 + b * 0.12))
        S.text(d, ((bx0 + bx1) / 2, 765), str(n), 34, S.TXT, "Bold", "mm", k=kin(T, 7.8 + b * 0.12))
    S.pill(d, (1600, 690), "one bin, e.g. 20 ms", 24, S.HILITE, kin(T, 8.8))

def s_matrix(d, t, dur):
    S.chrome(d, "STEP 3 · CLEANING UP", "Brain activity, as a table", "One row per electrode, one column per time bin, refreshed many times a second. Just counts.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    rows, cols = 10, 18
    x0, y0, cw, ch = 360, 300, 66, 46
    shift = int(t * 3)
    r = np.random.default_rng(21)
    rates = r.uniform(0.3, 3.5, rows)
    S.box(d, (x0 - 20, y0 - 20, x0 + cols * cw + 20, y0 + rows * ch + 20), S.PANEL, None, 20, 0, k)
    for j in range(cols):
        kc = kin(T, 0.6 + j * 0.12)
        if kc <= 0.01: continue
        col_id = j + shift
        for i in range(rows):
            lam = rates[i] * (1 + 0.6 * math.sin(col_id * 0.35 + i))
            n = int((abs(math.sin(col_id * 12.9898 + i * 78.233)) * 43758.5453) % 1 * 2 * max(0.2, lam))
            n = max(0, min(6, n))
            x, y = x0 + j * cw, y0 + i * ch
            S.box(d, (x + 3, y + 3, x + cw - 3, y + ch - 3), mix(S.PANEL, IMPC, min(1, n / 5)), None, 8, 0, kc, shadow=False)
            S.text(d, (x + cw / 2, y + ch / 2), str(n), 24, S.TXT, "Bold", "mm", mono=True, k=kc)
    S.text(d, (x0 - 40, y0 + rows * ch / 2), "electrodes", 28, S.TXT, "Bold", "rm", k=kin(T, 2.0))
    S.text(d, (x0 + cols * cw / 2, y0 + rows * ch + 50), "time bins", 28, S.TXT, "Bold", "mm", k=kin(T, 2.0))
    if T > 7.0:
        stamp(d, (1250, 248), "no thoughts in here: just counts", S.EXTRA, 30, 4, kin(T, 7.0), popk(T, 7.0))

# ---------- STEP 4 · DECODING ----------
def s_tuning(d, t, dur):
    S.chrome(d, "STEP 4 · DECODING", "Neurons with favourite directions", "In motor cortex, many neurons fire fastest for one reach direction, and less for others.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    cx, cy = 450, 530
    panel(d, (140, 250, 760, 810), "REACH DIRECTION", S.TXT, k, 26)
    ang = (t * 0.6) % (2 * math.pi) if T > 3.0 else 0.0
    for i in range(8):
        a = i * math.pi / 4
        dot(d, (cx + 210 * math.cos(a), cy - 210 * math.sin(a)), 16, S.LINE, kin(T, 0.8 + i * 0.08))
    dot(d, (cx, cy), 18, S.TXT, k)
    S.arrow(d, (cx, cy), (cx + 190 * math.cos(ang), cy - 190 * math.sin(ang)), S.HILITE, 8, kin(T, 1.6))
    # tuning curves
    kp = kin(T, 2.2)
    px0, px1, py0, py1 = 880, 1720, 300, 700
    panel(d, (820, 250, 1780, 810), "FIRING RATE", S.TXT, kp, 26)
    S.line(d, [(px0, py1), (px1, py1)], S.LINE, 4, kp)
    for i, lab in enumerate(("right", "up", "left", "down", "right")):
        x = px0 + (px1 - px0) * i / 4
        S.text(d, (x, py1 + 30), lab, 24, S.DIM, "Bold", "mm", k=kp)
    def rate(a, pd): return 0.5 + 0.45 * math.cos(a - pd)
    for pd, c, lab, a0 in ((0.0, NEUC, "neuron A: likes right", 3.0), (math.pi / 2, S.EXTRA, "neuron B: likes up", 5.0)):
        kk = kin(T, a0)
        pts = [(px0 + (px1 - px0) * u, py1 - (py1 - py0) * rate(u * 2 * math.pi, pd)) for u in np.linspace(0, 1, 120)]
        S.line(d, grow(pts, prog(T, a0, a0 + 1.2)), c, 6, kk)
        if T > a0 + 1.2:
            u = ang / (2 * math.pi)
            dot(d, (px0 + (px1 - px0) * u, py1 - (py1 - py0) * rate(ang, pd)), 14, c, 1)
        S.text(d, (1110 if pd == 0 else 1420, 286), lab, 24, c, "Bold", "lm", k=kk)
    if T > 8.0:
        stamp(d, (450, 790), "first mapped in the 1980s", S.HILITE, 28, -3, kin(T, 8.0), popk(T, 8.0))

def s_population(d, t, dur):
    S.chrome(d, "STEP 4 · DECODING", "Let the neurons vote", "Each neuron votes for its favourite direction, weighted by its firing. The sum points the way.", t, dur)
    T = tl(t, dur)
    cx, cy = 760, 540
    k = kin(T, 0.3)
    S.box(d, (180, 250, 1340, 820), S.PANEL, None, 26, 0, k)
    theta = math.radians(35)
    n = 14
    pds = [2 * math.pi * i / n + 0.2 for i in range(n)]
    noise = [0.25 * math.sin(i * 2.3 + 1) for i in range(n)]
    L = 210
    sx = sy = 0.0
    for i, pd in enumerate(pds):
        w = math.cos(theta - pd) + noise[i]
        sx += w * math.cos(pd); sy += w * math.sin(pd)
        kk = kin(T, 0.8 + i * 0.1)
        S.line(d, [(cx, cy), (cx + L * math.cos(pd), cy - L * math.sin(pd))], mix(S.PANEL, S.LINE, 0.25), 3, kk)
        g = prog(T, 3.0, 4.6)
        ln = L * (1 + (abs(w) - 1) * g) * 0.95
        c = NEUC if w > 0 else S.DIM
        a = pd if w > 0 or g < 0.5 else pd + math.pi
        if g >= 0.5 and w < 0: ln *= 0.8
        S.arrow(d, (cx, cy), (cx + ln * math.cos(a), cy - ln * math.sin(a)), c, 4, kk)
    dot(d, (cx, cy), 14, S.TXT, k)
    ks = kin(T, 6.0)
    ang = math.atan2(sy, sx)
    ls = 330 * prog(T, 6.0, 7.2)
    if ls > 5:
        S.arrow(d, (cx, cy), (cx + ls * math.cos(ang), cy - ls * math.sin(ang)), S.HILITE, 12, ks)
    kd = kin(T, 7.6)
    dashed(d, (cx, cy), (cx + 360 * math.cos(theta), cy - 360 * math.sin(theta)), S.GOOD, 5, kd)
    # legend
    for i, (c, s) in enumerate(((NEUC, "votes for its favourite"), (S.DIM, "votes against"),
                                (S.HILITE, "sum: decoded direction"), (S.GOOD, "intended direction"))):
        kk = kin(T, (1.0, 4.2, 6.2, 7.8)[i])
        S.circle(d, (1420, 340 + i * 90), 18, c, None, k=kk)
        S.text(d, (1456, 340 + i * 90), s, 30, S.TXT, "Bold", "lm", k=kk)
    if T > 8.6:
        stamp(d, (1580, 740), "population vector", S.HILITE, 36, -5, kin(T, 8.6), popk(T, 8.6))

def s_calibrate(d, t, dur):
    S.chrome(d, "STEP 4 · DECODING", "Learning from examples", "The person imagines moving a cursor that moves by itself. Pair the counts with the direction, then fit.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    screen(d, (150, 270, 700, 640), k)
    cx, cy = 425, 455
    tgts = [(cx + 190, cy), (cx, cy - 130), (cx - 190, cy), (cx, cy + 130)]
    ph = (t / 2.2)
    i = int(ph) % 4
    u = ease(clamp((ph % 1) * 1.5))
    tx, ty = tgts[i]
    target(d, (tx, ty), 26, S.GOOD, kin(T, 1.0))
    cursor(d, cx + (tx - cx) * u - 6, cy + (ty - cy) * u - 6, 0.8, S.TXT, kin(T, 1.0))
    S.pill(d, (425, 760), "watch, and imagine moving it", 26, S.EXTRA, kin(T, 1.8))
    S.arrow(d, (730, 455), (830, 455), S.LINE, 6, kin(T, 3.0))
    # table of pairs
    kt = kin(T, 3.2)
    panel(d, (850, 250, 1380, 810), "RECORDED PAIRS", S.TXT, kt, 26)
    dirs = ["→", "↑", "←", "↓", "→", "↑", "←"]
    for j in range(7):
        kk = kin(T, 3.6 + j * 0.45)
        y = 330 + j * 66
        r = np.random.default_rng(100 + j)
        cnts = r.integers(0, 6, 5)
        for c in range(5):
            S.box(d, (885 + c * 52, y, 929 + c * 52, y + 46), mix(S.PANEL, IMPC, cnts[c] / 6), None, 8, 0, kk, shadow=False)
            S.text(d, (907 + c * 52, y + 23), str(cnts[c]), 22, S.TXT, "Bold", "mm", mono=True, k=kk)
        S.arrow(d, (1160, y + 23), (1210, y + 23), S.DIM, 4, kk)
        ar = math.radians({"→": 0, "↑": 90, "←": 180, "↓": 270}[dirs[j]])
        S.arrow(d, (1290 - 24 * math.cos(ar), y + 23 + 20 * math.sin(ar)), (1290 + 24 * math.cos(ar), y + 23 - 20 * math.sin(ar)), S.GOOD, 6, kk)
    S.arrow(d, (1400, 530), (1480, 530), S.LINE, 6, kin(T, 7.0))
    p = popk(T, 7.2)
    if p > 0.02:
        S.box(d, (1630 - 140 * p, 530 - 110 * p, 1630 + 140 * p, 530 + 110 * p), S.HILITE, None, 24, 0, min(1, p * 1.5))
        S.text(d, (1630, 490), "fit a", 30, S.ON_ACCENT, "Bold", "mm", k=kin(T, 7.6))
        S.text(d, (1630, 540), "decoder", 44, S.ON_ACCENT, "Bold", "mm", k=kin(T, 7.6))
        S.text(d, (1630, 590), "counts to velocity", 24, S.ON_ACCENT, "SemiBold", "mm", k=kin(T, 7.6))
    S.pill(d, (1630, 720), "e.g. a Kalman filter", 26, S.LINE, kin(T, 8.4))

def s_live(d, t, dur):
    S.chrome(d, "STEP 4 · DECODING", "Many tiny predictions a second", "Every few tens of milliseconds: fresh counts in, a velocity out, and the cursor moves a little.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    tick = int(t * 2.5)
    # column of counts
    panel(d, (150, 300, 330, 760), "", S.TXT, k)
    for i in range(8):
        n = int((abs(math.sin(tick * 3.1 + i * 1.9)) * 997) % 6)
        S.box(d, (185, 325 + i * 54, 295, 371 + i * 54), mix(S.PANEL, IMPC, n / 6), None, 8, 0, k, shadow=False)
        S.text(d, (240, 348 + i * 54), str(n), 26, S.TXT, "Bold", "mm", mono=True, k=k)
    S.text(d, (240, 800), "new counts", 26, S.DIM, "Bold", "mm", k=k)
    S.arrow(d, (350, 530), (440, 530), S.LINE, 6, kin(T, 1.0))
    S.chip(d, 450, 440, 260, 180, "decoder", None, S.HILITE, kin(T, 1.2))
    S.arrow(d, (730, 530), (820, 530), S.LINE, 6, kin(T, 1.6))
    # velocity
    kv = kin(T, 1.8)
    S.circle(d, (950, 530), 110, S.PANEL, None, k=kv)
    tgt = (1560, 380)
    path_u = prog(T, 3.0, 10.0)
    sx, sy = 1060 + 120, 680
    # cursor path towards target, in small steps
    steps = int(path_u * 24)
    pts = []
    for s in range(steps + 1):
        u = s / 24
        pts.append((sx + (tgt[0] - sx) * u + 30 * math.sin(u * 7), sy + (tgt[1] - sy) * u + 25 * math.sin(u * 5)))
    if len(pts) >= 2:
        a, b = pts[-2], pts[-1]
        ang = math.atan2(-(b[1] - a[1]), b[0] - a[0])
    else:
        ang = math.atan2(sy - tgt[1], tgt[0] - sx)
    S.arrow(d, (950, 530), (950 + 85 * math.cos(ang), 530 - 85 * math.sin(ang)), S.GOOD, 8, kv)
    S.text(d, (950, 680), "velocity", 26, S.DIM, "Bold", "mm", k=kv)
    ks = kin(T, 2.4)
    screen(d, (1110, 280, 1780, 730), ks)
    target(d, tgt, 44, S.GOOD, ks)
    for p in pts: dot(d, p, 5, mix(S.PANEL, S.TXT, 0.4), ks)
    if pts: cursor(d, pts[-1][0] - 6, pts[-1][1] - 6, 0.9, S.TXT, ks)
    else: cursor(d, sx - 6, sy - 6, 0.9, S.TXT, ks)
    S.pill(d, (950, 300), f"update #{tick}", 26, S.LINE, kin(T, 3.0))

def s_intent(d, t, dur):
    S.chrome(d, "STEP 4 · DECODING", "Intent, not thoughts", "It decodes intended movement from one small patch of cortex. Attempted speech is being researched too.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    bx, by = 560, 540 + drop(T, 0.3)
    brain(d, bx, by, 1.15, k)
    # motor strip in front of the central sulcus
    km = kin(T, 1.6)
    strip = [(bx + (0 - 40 * u) * 1.15 - 34, by + (-185 + 230 * u) * 1.15) for u in np.linspace(0, 1, 30)]
    S.line(d, strip, mix(PINK_D, S.HILITE, 0.4), 22, km)
    S.text(d, (bx - 250, by - 250), "movement areas", 26, S.TXT, "Bold", "mm", k=km)
    S.line(d, [(bx - 180, by - 235), (bx - 60, by - 190)], S.TXT, 3, km)
    ka = kin(T, 3.0)
    ax, ay = strip[7]
    S.circle(d, (ax, ay), 26, IMPC, None, k=ka)
    S.circle(d, (ax, ay), 26 + 12 * (0.5 + 0.5 * math.sin(t * 4)), None, IMPC, 4, ka)
    kp = kin(T, 5.6)
    sx, sy = strip[22]
    S.circle(d, (sx, sy), 24, S.EXTRA, None, k=kp)
    # cards
    c1 = kin(T, 3.4)
    S.box(d, (1050, 260 + drop(T, 3.4, 40), 1780, 470 + drop(T, 3.4, 40)), S.PANEL, None, 22, 0, c1)
    S.circle(d, (1110, 365 + drop(T, 3.4, 40)), 26, IMPC, None, k=c1)
    S.text(d, (1160, 335 + drop(T, 3.4, 40)), "Arm area", 38, S.TXT, "Bold", "lm", k=c1)
    S.text(d, (1160, 390 + drop(T, 3.4, 40)), "intended reaching movements", 28, S.DIM, "SemiBold", "lm", k=c1)
    c2 = kin(T, 5.8)
    S.box(d, (1050, 510 + drop(T, 5.8, 40), 1780, 720 + drop(T, 5.8, 40)), S.PANEL, None, 22, 0, c2)
    S.circle(d, (1110, 615 + drop(T, 5.8, 40)), 26, S.EXTRA, None, k=c2)
    S.text(d, (1160, 585 + drop(T, 5.8, 40)), "Lips, tongue, voice box", 38, S.TXT, "Bold", "lm", k=c2)
    S.text(d, (1160, 640 + drop(T, 5.8, 40)), "attempted speech (research)", 28, S.DIM, "SemiBold", "lm", k=c2)
    if T > 8.0:
        stamp(d, (1420, 785), "INTENT, NOT THOUGHTS", S.BAD, 38, -4, kin(T, 8.0), popk(T, 8.0))

# ---------- STEP 5 · NO SURGERY ----------
GRID = ["ABCDEF", "GHIJKL", "MNOPQR", "STUVWX", "YZ1234", "56789_"]
TGT_R, TGT_C = 0, 4          # the letter E

def flash_seq(i):
    """Pseudo-random flash order: 0-5 rows, 6-11 columns."""
    return int((abs(math.sin(i * 7.31 + 0.5)) * 1000) % 12)

def letter_grid(d, x0, y0, cell, k, flash, st=None, size=44, hi=None):
    st = st or S
    for r_, row in enumerate(GRID):
        for c_, ch in enumerate(row):
            on = (flash == r_) or (flash == 6 + c_)
            x, y = x0 + c_ * cell, y0 + r_ * cell
            col = mix(st.PANEL, st.HILITE, 0.85) if on else st.PANEL
            st.box(d, (x + 4, y + 4, x + cell - 4, y + cell - 4), col, st.GOOD if hi == (r_, c_) else None, 12, 5, k, shadow=False)
            st.text(d, (x + cell / 2, y + cell / 2), ch, size, st.ON_ACCENT if on else st.TXT, "Bold", "mm", k=k)

def p300(u, peak=1.0):
    """EEG response vs time (u = 0..1 over 0..600 ms): a positive bump near 300 ms."""
    ms = u * 600
    return peak * math.exp(-((ms - 320) / 70) ** 2) - 0.3 * peak * math.exp(-((ms - 180) / 40) ** 2)

def s_p300(d, t, dur):
    S.chrome(d, "STEP 5 · NO SURGERY", "The P300 speller", "Rows and columns flash. When your letter flashes, the EEG shows a small bump about 300 ms later.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    i = int(t * 4)
    fl = flash_seq(i) if T > 2.0 else -1
    S.box(d, (140, 250, 760, 820), S.PANEL, None, 24, 0, k)
    letter_grid(d, 170, 270, 92, k, fl, hi=(TGT_R, TGT_C) if T > 1.2 else None)
    S.pill(d, (450, 245), "want: E", 26, S.GOOD, kin(T, 1.2))
    kp = kin(T, 3.4)
    px0, px1, ym = 900, 1740, 520
    panel(d, (850, 250, 1780, 800), "EEG AFTER A FLASH", EEGC, kp, 26)
    S.line(d, [(px0, ym + 150), (px1, ym + 150)], S.LINE, 3, kp)
    for ms in (0, 300, 600):
        x = px0 + (px1 - px0) * ms / 600
        S.text(d, (x, ym + 186), f"{ms} ms", 24, S.DIM, "Bold", "mm", k=kp)
    trace(d, lambda u: 0.25 * smooth(8, u * 0.2), px0, px1, ym + 60, 60, S.DIM, kin(T, 4.0), prog(T, 4.0, 5.6), 4)
    S.text(d, (px1, ym + 110), "other letters", 24, S.DIM, "Bold", "rm", k=kin(T, 5.0))
    trace(d, lambda u: p300(u) + 0.2 * smooth(9, u * 0.2), px0, px1, ym - 10, 170, EEGC, kin(T, 6.0), prog(T, 6.0, 7.8), 5)
    S.text(d, (px1 - 10, 290), "your letter: the P300", 26, EEGC, "Bold", "rm", k=kin(T, 7.6))
    dashed(d, (px0 + (px1 - px0) * 0.5, 300), (px0 + (px1 - px0) * 0.5, ym + 150), S.HILITE, 3, kin(T, 7.8))

def s_p300avg(d, t, dur):
    S.chrome(d, "STEP 5 · NO SURGERY", "Average it out", "One response hides in noise. Average many flashes, and the bump stands out. Row × column = letter.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    n = 1 + int(19 * prog(T, 1.0, 7.0))
    panel(d, (140, 250, 1100, 810), "", S.TXT, k)
    S.text(d, (170, 290), f"flashes averaged: {n}", 32, S.TXT, "Bold", "lm", k=k)
    def avg(u, tgt):
        v = sum(0.9 * smooth(j, u * 0.15 + j * 0.07) for j in range(n)) / n
        return v + (p300(u) if tgt else 0)
    for row, (tgt, lab, c, y) in enumerate(((True, "row with E", EEGC, 470), (False, "other rows", S.DIM, 680))):
        S.text(d, (170, y - 80), lab, 26, c, "Bold", "lm", k=k)
        trace(d, lambda u, tgt=tgt: avg(u, tgt), 180, 1060, y, 70, c, k, 1.0, 4)
    kg = kin(T, 7.6)
    S.box(d, (1170, 250, 1780, 810), S.PANEL, None, 24, 0, kg)
    cell = 84
    gx, gy = 1225, 290
    for r_, row in enumerate(GRID):
        for c_, ch in enumerate(row):
            on_r, on_c = r_ == TGT_R, c_ == TGT_C
            col = S.PANEL
            if on_r or on_c: col = mix(S.PANEL, S.HILITE, 0.35)
            if on_r and on_c: col = S.GOOD
            x, y = gx + c_ * cell, gy + r_ * cell
            S.box(d, (x + 4, y + 4, x + cell - 4, y + cell - 4), col, None, 10, 0, kg, shadow=False)
            S.text(d, (x + cell / 2, y + cell / 2), ch, 36,
                   S.ON_ACCENT if (on_r and on_c) else S.TXT, "Bold", "mm", k=kg)
    S.pill(d, (1475, 830), "a few letters a minute (typical)", 24, S.LINE, kin(T, 8.6))

def s_ssvep(d, t, dur):
    S.chrome(d, "STEP 5 · NO SURGERY", "Follow the flicker", "Each button flickers at its own rate. Look at one, and your visual cortex ripples at that rate.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    freqs = [(8, EEGC), (10, ECOGC), (12, S.GOOD), (15, IMPC)]
    look = 2
    for i, (f, c) in enumerate(freqs):
        x, y = 200 + (i % 2) * 300, 300 + (i // 2) * 250
        kk = kin(T, 0.4 + i * 0.25)
        # gentle pulse (slowed down on purpose; the real flicker is f times a second)
        b = 0.5 + 0.5 * math.sin(t * 2 * math.pi * f / 6)
        S.box(d, (x, y, x + 250, y + 200), mix(S.PANEL, c, 0.35 + 0.5 * b), S.TXT if (i == look and T > 3.0) else None, 24, 6, kk)
        S.text(d, (x + 125, y + 100), f"{f} Hz", 46, S.TXT, "Bold", "mm", k=kk)
    S.pill(d, (450, 800), "you look at: 12 Hz", 28, S.GOOD, kin(T, 3.0))
    S.text(d, (450, 255), "example rates", 24, S.DIM, "Bold", "mm", k=k)
    kp = kin(T, 4.0)
    px0, px1, yb, yt = 960, 1720, 720, 320
    panel(d, (880, 250, 1780, 810), "EEG SPECTRUM, BACK OF THE HEAD", EEGC, kp, 26)
    S.line(d, [(px0, yb), (px1, yb)], S.LINE, 4, kp)
    g = prog(T, 4.6, 7.0)
    for f in range(4, 21):
        x = px0 + (px1 - px0) * (f - 4) / 16
        base = 0.12 + 0.06 * abs(math.sin(f * 1.7))
        h = base + (0.75 if f == 12 else 0)
        c = S.GOOD if f == 12 else mix(S.PANEL, EEGC, 0.6)
        S.box(d, (x - 16, yb - (yb - yt) * h * g, x + 16, yb), c, None, 6, 0, kp, shadow=False)
        if f % 4 == 0: S.text(d, (x, yb + 30), str(f), 24, S.DIM, "Bold", "mm", k=kp)
    S.text(d, ((px0 + px1) / 2, yb + 66), "frequency (Hz)", 24, S.DIM, "Bold", "mm", k=kp)
    if T > 7.4:
        stamp(d, (px0 + (px1 - px0) * 0.5 + 40, 360), "peak at 12 Hz!", S.GOOD, 34, -5, kin(T, 7.4), popk(T, 7.4))

def s_imagery(d, t, dur):
    S.chrome(d, "STEP 5 · NO SURGERY", "Imagine moving a hand", "Imagine your left hand, and the mu rhythm (8–13 Hz) weakens over the right side. And vice versa.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    hx, hy = 520, 560
    head_top(d, hx, hy, 220, k)
    S.text(d, (hx - 225, 820), "left", 26, S.DIM, "Bold", "rm", k=k)
    S.text(d, (hx + 225, 820), "right", 26, S.DIM, "Bold", "lm", k=k)
    # motor strip
    km = kin(T, 0.9)
    S.line(d, [(hx - 190, hy - 10), (hx - 90, hy - 40), (hx, hy - 50), (hx + 90, hy - 40), (hx + 190, hy - 10)],
           mix(SKIN, S.HILITE, 0.6), 18, km)
    phase = 0 if T < 6.5 else 1          # 0: imagine LEFT hand, 1: imagine RIGHT hand
    act = prog(T, 2.8, 3.6) if phase == 0 else prog(T, 6.5, 7.3)
    L_mu = 1.0 - (0.0 if phase == 0 else 0.6 * act)
    R_mu = 1.0 - (0.6 * act if phase == 0 else 0.0)
    for side, x, mu in ((-1, hx - 130, L_mu), (1, hx + 130, R_mu)):
        dot(d, (x, hy - 30), 22, EEGC, kin(T, 1.2))
    kp = kin(T, 1.6)
    panel(d, (900, 250, 1780, 810), "MU RHYTHM OVER EACH SIDE", EEGC, kp, 26)
    for i, (lab, mu) in enumerate((("left side", L_mu), ("right side", R_mu))):
        y = 400 + i * 200
        S.text(d, (940, y - 50), lab, 28, S.TXT, "Bold", "lm", k=kp)
        trace(d, lambda u, mu=mu: mu * math.sin(u * 2 * math.pi * 11) + 0.15 * smooth(i, u * 0.3), 940, 1500, y + 20, 55,
              EEGC, kp, 1.0, 4)
        S.box(d, (1560, y + 70 - 120 * mu, 1640, y + 70), EEGC if mu > 0.7 else S.BAD, None, 10, 0, kp, shadow=False)
    S.text(d, (1600, 760), "power", 24, S.DIM, "Bold", "mm", k=kp)
    if T > 2.6:
        txt = "imagine: LEFT hand" if phase == 0 else "imagine: RIGHT hand"
        S.pill(d, (hx, 270), txt, 32, S.EXTRA, kin(T, 2.6 if phase == 0 else 6.5))
    # cursor moves accordingly
    kc = kin(T, 4.0)
    S.line(d, [(hx - 200, 860 - 40), (hx + 200, 860 - 40)], S.LINE, 4, kc)
    off = -150 * prog(T, 4.0, 5.5) + 300 * prog(T, 7.8, 9.5)
    dot(d, (hx + off, 860 - 40), 18, S.HILITE, kc)

# ---------- STEP 6 · THE LOOP ----------
def s_loop(d, t, dur):
    S.chrome(d, "STEP 6 · THE LOOP", "Two learners", "The person sees the cursor and adjusts. The brain adapts to the decoder, and the decoder to the brain.", t, dur)
    T = tl(t, dur)
    cx, cy, R = 960, 530, 250
    k = kin(T, 0.3)
    nodes = [("brain", -90, NEUC), ("decoder", 0, S.HILITE), ("cursor", 90, S.GOOD), ("eyes", 180, EEGC)]
    pts = [(cx + R * math.cos(math.radians(a)), cy + R * math.sin(math.radians(a))) for a in np.linspace(-90, 270, 120)]
    S.line(d, grow(pts, prog(T, 0.6, 2.4)), mix(S.PANEL, S.LINE, 0.4), 8)
    if T > 2.4:
        for j in range(5):
            dot(d, along(pts, (t * 0.18 + j / 5) % 1), 10, S.TXT, kin(T, 2.4))
    labels = ["signals", "commands", "what you see", "adjust"]
    for i, (n, a, c) in enumerate(nodes):
        kk = kin(T, 0.8 + i * 0.5)
        x, y = cx + R * math.cos(math.radians(a)), cy + R * math.sin(math.radians(a))
        p = popk(T, 0.8 + i * 0.5)
        S.circle(d, (x, y), 76 * max(0.01, p), c, None, k=kk)
        S.text(d, (x, y), n, 32, S.ON_ACCENT, "Bold", "mm", k=kk)
        am = math.radians(a + 45)
        S.text(d, (cx + (R + 90) * math.cos(am), cy + (R + 70) * math.sin(am)), labels[i], 26, S.DIM, "Bold", "mm", k=kin(T, 2.8 + i * 0.3))
    for i, (s, c, x) in enumerate((("the brain learns", NEUC, 330), ("the decoder updates", S.HILITE, 1590))):
        kk = kin(T, 5.5 + i * 1.0)
        S.box(d, (x - 210, 470 + drop(T, 5.5 + i, 40), x + 210, 590 + drop(T, 5.5 + i, 40)), S.PANEL, c, 22, 5, kk)
        S.text(d, (x, 530 + drop(T, 5.5 + i, 40)), s, 34, S.TXT, "Bold", "mm", k=kk)

def s_hard(d, t, dur):
    S.chrome(d, "STEP 6 · THE LOOP", "What's still hard", "Signals drift, scar tissue can muffle implants, and brain surgery carries risk. Most implants are in trials.", t, dur)
    T = tl(t, dur)
    cards = [("Signals drift", "recalibrate often", EEGC), ("Scar tissue", "can muffle an implant", IMPC),
             ("Surgery risk", "any brain surgery", S.BAD)]
    for i, (a, b, c) in enumerate(cards):
        st = 0.4 + i * 2.2
        k = kin(T, st)
        if k <= 0.01: continue
        x0 = 150 + i * 560
        oy = drop(T, st, 60)
        S.box(d, (x0, 260 + oy, x0 + 500, 760 + oy), S.PANEL, None, 26, 0, k)
        S.box(d, (x0, 260 + oy, x0 + 500, 340 + oy), c, None, 26, 0, k, shadow=False)
        S.text(d, (x0 + 250, 300 + oy), a, 40, S.ON_ACCENT, "Bold", "mm", k=k)
        S.text(d, (x0 + 250, 715 + oy), b, 28, S.DIM, "SemiBold", "mm", k=k)
        icx, icy = x0 + 250, 520 + oy
        if i == 0:
            for day, col in ((0, S.DIM), (1, EEGC)):
                sh = 40 * day * prog(T, st + 0.8, st + 1.6)
                trace(d, lambda u, sh=sh: ext_spike((u - 0.5) * 30 + sh / 30) + 0.1 * rough(day, u * 0.2), x0 + 40, x0 + 460,
                      icy - 50 + day * 110, 70, col, k, 1.0, 4)
            S.text(d, (x0 + 50, icy - 120), "Monday", 22, S.DIM, "Bold", "lm", k=k)
            S.text(d, (x0 + 50, icy + 0), "Friday", 22, EEGC, "Bold", "lm", k=k)
        elif i == 1:
            g = prog(T, st + 0.8, st + 2.0)
            S.circle(d, (icx, icy + 40), 40 + 60 * g, mix(S.PANEL, (200, 190, 180), 0.8), None, k=k, shadow=False)
            S.line(d, [(icx, icy - 120), (icx, icy + 60)], IMPC, 10, k)
            dot(d, (icx, icy + 60), 8, IMPC, k)
            for j in range(6):
                a = j * math.pi / 3 + 0.3
                x, y = icx + 150 * math.cos(a), icy + 40 + 110 * math.sin(a)
                poly(d, [(x, y - 14), (x - 11, y + 8), (x + 11, y + 8)], mix(PINK, NEUC, 0.7), k, shadow=False)
        else:
            poly(d, [(icx, icy - 110), (icx - 120, icy + 90), (icx + 120, icy + 90)], S.HILITE, k)
            S.text(d, (icx, icy + 20), "!", 110, S.ON_ACCENT, "Bold", "mm", k=k)
    if T > 8.2:
        stamp(d, (960, 810), "most implanted BCIs are still in research trials", S.EXTRA, 30, -2, kin(T, 8.2), popk(T, 8.2))

def s_recap(d, t, dur):
    S.chrome(d, "RECAP", "Not mind reading: pattern reading", "Spikes, three ways to listen, clean and count, decode intent, EEG tricks, and a loop.", t, dur)
    T = tl(t, dur)
    cards = [("1", "Spikes", "neurons talk in rhythm", NEUC), ("2", "Listen", "scalp, surface, or inside", EEGC),
             ("3", "Clean", "amplify, filter, count", ECOGC), ("4", "Decode", "counts into intended movement", IMPC),
             ("5", "No surgery", "P300, flicker, imagery", S.GOOD), ("6", "Loop", "brain and decoder adapt", S.BAD)]
    for i, (n, a, b, c) in enumerate(cards):
        st = 0.4 + i * 1.1
        k = kin(T, st)
        if k <= 0.01: continue
        col, row = i % 3, i // 3
        x, y = 150 + col * 550, 270 + row * 270 + drop(T, st, 50)
        S.box(d, (x, y, x + 510, y + 230), S.PANEL, None, 24, 0, k)
        S.circle(d, (x + 70, y + 70), 40 * max(0.01, popk(T, st + 0.1)), c, None, k=k)
        S.text(d, (x + 70, y + 70), n, 38, S.ON_ACCENT, "Bold", "mm", k=k)
        S.text(d, (x + 130, y + 70), a, 44, S.TXT, "Bold", "lm", k=k)
        S.text(d, (x + 40, y + 165), b, 32, S.DIM, "SemiBold", "lm", k=k)

def s_end(d, t, dur):
    T = tl(t, dur)
    k = kin(T, 0.3, 0.6)
    S.pill(d, (W // 2, 230 + drop(T, 0.3, 30)), "NEXT EPISODE", 30, S.ACCENT, k)
    S.text(d, (W // 2, 330), "How does GPS know where you are?", 80, S.TXT, "Bold", "mm", k=kin(T, 0.8, 0.6))
    ke = kin(T, 2.0)
    S.circle(d, (960, 1480), 720, mix(S.BG, S.BLUE, 0.35), None, k=ke)
    me = (960, 760)
    sats = [(520, 540), (1400, 540), (960, 470)]
    for i, (x, y) in enumerate(sats):
        kk = kin(T, 2.4 + i * 0.4)
        S.box(d, (x - 34, y - 20, x + 34, y + 20), S.HILITE, None, 8, 0, kk)
        S.box(d, (x - 90, y - 10, x - 40, y + 10), S.BLUE, None, 4, 0, kk, shadow=False)
        S.box(d, (x + 40, y - 10, x + 90, y + 10), S.BLUE, None, 4, 0, kk, shadow=False)
        g = prog(T, 3.0 + i * 0.4, 4.0 + i * 0.4)
        if g > 0: dashed(d, (x, y + 24), (x + (me[0] - x) * g, y + 24 + (me[1] - y - 24) * g), S.HILITE, 4, kk)
    p = popk(T, 4.6)
    if p > 0.02: S.circle(d, me, 20 * p, S.BAD, None, k=1)
    S.text(d, (W // 2, 900), "Subscribe so you don't miss it", 40, S.TXT, "SemiBold", "mm", k=kin(T, 3.4))

SCENES = [("01_hook", s_hook, 12), ("02_cover", s_cover, 12),
          ("03_neuron", s_neuron, 12), ("04_spike", s_spike, 12), ("05_rate", s_rate, 12), ("06_field", s_field, 12),
          ("07_layers", s_layers, 12), ("08_eeg", s_eeg, 12), ("09_ecog", s_ecog, 12), ("10_implant", s_implant, 12),
          ("11_tradeoff", s_tradeoff, 12),
          ("12_amp", s_amp, 12), ("13_filter", s_filter, 12), ("14_threshold", s_threshold, 12), ("15_matrix", s_matrix, 12),
          ("16_tuning", s_tuning, 12), ("17_population", s_population, 12), ("18_calibrate", s_calibrate, 12),
          ("19_live", s_live, 12), ("20_intent", s_intent, 12),
          ("21_p300", s_p300, 12), ("22_p300avg", s_p300avg, 12), ("23_ssvep", s_ssvep, 12), ("24_imagery", s_imagery, 12),
          ("25_loop", s_loop, 12), ("26_hard", s_hard, 12), ("27_recap", s_recap, 12), ("28_end", s_end, 8)]

NARRATION = {
 "01_hook": "Someone who can't move their arm imagines reaching for a cup, and a cursor glides across a screen. It looks like the computer is reading their mind. But it isn't, quite. What it's really reading is your brain's electricity, and it's cleverer than mind reading.",
 "02_cover": "Here's the plan. First, where the signal comes from. Then, three places to listen. Next, how we clean the signal up, and decode it into movement. Then some clever tricks that need no surgery at all. And finally, the loop that makes it work, and what's still hard.",
 "03_neuron": "Step one: the spark. Your brain has tens of billions of neurons. Each one takes in signals through its branching dendrites, and sends its own signal out along its axon. And each keeps a small voltage across its membrane, typically about minus seventy millivolts. Like a tiny battery, charged and waiting.",
 "04_spike": "When enough input arrives, the voltage crosses a threshold, and the neuron fires. For about a millisecond, the voltage flips, rising to around plus thirty millivolts, then snaps back down. That's an action potential, or a spike. And it's all or nothing: a neuron's spikes are always about the same size.",
 "05_rate": "So if every spike looks the same, where's the information? It's in when the spikes happen, and how often. A neuron might fire just a few times a second when it's quiet, and tens of times a second when it's busy. The brain's code is written in rhythm.",
 "06_field": "Each spike pushes a little current through the salty fluid around the cell. An electrode tip within a fraction of a millimetre can pick that up as a sharp blip. Listen from further away, and you mostly hear many thousands of neurons at once, blurred together into slower waves.",
 "07_layers": "Step two: listening in. There are three main places to put an electrode. On the scalp, outside the skull. On the surface of the brain, under the skull. Or inside the brain tissue itself. The closer you get, the clearer the signal, but the bigger the surgery.",
 "08_eeg": "On the scalp, that's E E G. No surgery, just electrodes in a cap. But the skull blurs and weakens everything. So E E G sees tens of microvolts, from patches of brain centimetres across. It's great for rhythms, like the alpha rhythm, around ten hertz, which grows when you relax with your eyes closed.",
 "09_ecog": "Under the skull, a thin sheet of electrodes can rest right on the brain's surface. That's called E-cog. Without bone in the way, signals are larger and sharper, with detail down to millimetres. Hospitals often use it for a few days, to pinpoint where seizures start before epilepsy surgery.",
 "10_implant": "Closest of all is an implant: a tiny grid of needle electrodes, a few millimetres across, that sits in the outer layer of the cortex. Each tip is close enough to hear individual neurons spiking. A typical research array has around a hundred electrodes, and each one becomes its own channel.",
 "11_tradeoff": "So it's a trade off. E E G is safe and easy, but blurry. E-cog is clearer, but needs surgery. An implant gives the sharpest picture, but only of a tiny patch of brain, and with the biggest risk. The right choice depends on what you need the B C I to do.",
 "12_amp": "Step three: cleaning up. At an implant, a spike is typically tens to a few hundred microvolts. That's tiny. So first, an amplifier boosts it, often a thousand times or more. Then an analogue to digital converter samples it. Spikes are fast, so it samples fast: often around thirty thousand times a second.",
 "13_filter": "Next, filters split the signal in two. The slow part, below a few hundred hertz, carries the combined activity of many neurons. It's called the local field potential. The fast part, from a few hundred to a few thousand hertz, is where the sharp spikes live.",
 "14_threshold": "To find the spikes, a simple trick works surprisingly well. Set a threshold, a few times bigger than the background noise. Every time the signal crosses it, count one spike. Then count the spikes in short time bins, say twenty milliseconds each, on every electrode.",
 "15_matrix": "Now the brain's activity has become a table of numbers. One row per electrode, one column per time bin, with a fresh column many times a second. There are no thoughts in this table. Just counts. Everything that follows is maths on these numbers.",
 "16_tuning": "Step four: decoding. In the motor cortex, which helps plan and control movement, many neurons have a favourite direction. One fires fastest when you reach to the right, and less for other directions. Another prefers up. Scientists mapped this in the nineteen eighties, and it's still a foundation of movement B C Is.",
 "17_population": "No single neuron is reliable on its own. So combine many. Each neuron votes for its favourite direction, weighted by how much faster or slower than usual it's firing. Add up all the votes, and the total points close to the intended movement. This idea is called the population vector.",
 "18_calibrate": "Modern decoders learn from examples. During calibration, a cursor moves to targets by itself, while the person imagines, or attempts, moving it. The system records the spike counts alongside the direction. Then it fits a model, such as a Kalman filter, that turns counts into a velocity.",
 "19_live": "Then it runs live. Every few tens of milliseconds, a fresh column of spike counts goes into the decoder, and out comes a velocity: which way, and how fast. The cursor moves a little. Then again, and again. Smooth control is really many tiny predictions every second.",
 "20_intent": "Notice what's being decoded. Not thoughts in general, but intended movement, from a small patch of cortex that controls the arm. The same idea is being used to decode attempted speech, from areas that control the lips, tongue and voice box. That's still research, but it's moving quickly.",
 "21_p300": "Step five: no surgery. Without an implant, B C Is use clever tricks with E E G. One is the P three hundred speller. Letters sit in a grid, and rows and columns flash in random order. When the letter you want flashes, your brain responds with a small bump, about three hundred milliseconds later.",
 "22_p300avg": "But one bump is buried in noise. So every row and column flashes many times, and the responses are averaged. The noise cancels out, and the bump stands out. The row and the column that both show it give you the letter. It's slow, often a few letters a minute, but it needs no surgery.",
 "23_ssvep": "Another trick uses flicker. Give each button its own flashing rate, for example eight, ten, twelve, and fifteen times a second. Look at one, and the visual cortex, at the back of your head, ripples at that same rate. Find the peak in the E E G's spectrum, and you know which button you chose.",
 "24_imagery": "A third trick uses imagination. Over the movement areas, the E E G carries a rhythm of around eight to thirteen hertz, called the mu rhythm. Imagine moving your left hand, and it weakens over the right side of the brain, because each side controls the opposite hand. Imagine your right hand, and the left side changes.",
 "25_loop": "Step six: the loop. A B C I isn't a one way street. The person watches the cursor, sees mistakes, and adjusts. Over time, the brain adapts to the decoder, while the decoder is updated to fit the brain. Two learners, teaching each other.",
 "26_hard": "So what's still hard? Signals drift from day to day, as electrodes shift slightly and the neurons they hear change, so decoders need recalibrating. The body treats an implant as a foreign object, and scar tissue can slowly muffle its signals. And any brain surgery carries risk. That's why most implanted B C Is are still in research trials.",
 "27_recap": "Let's recap! Neurons talk in spikes. Electrodes listen from the scalp, the brain's surface, or inside the cortex. The signal is amplified, filtered, and turned into spike counts. A trained decoder turns counts into intended movement. Without surgery, E E G tricks use attention, flicker and imagination. And it all works as a loop. Not mind reading: pattern reading.",
 "28_end": "Next episode: how does GPS actually know where you are? Subscribe so you don't miss it!",
}
OUTPUT = "how_brain_computer_interfaces_work_ep15_narrated.mp4"

def render(name, fn, dur): S.render_to("ep15", name, fn, dur)

if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(S.preview("ep15", SCENES))
