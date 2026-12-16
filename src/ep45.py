"""Tech 101, episode 45: How does a smart speaker hear its wake word without sending everything to the cloud?
(always-on microphones, keyword spotting on the device). Style: paper. Format: myth-buster (3 common beliefs)."""
import math, sys
import numpy as np
from PIL import Image, ImageDraw
import style
from style import clamp, ease, prog, pop, grow, mix
from ep5 import stamp, tick_mark, cross_mark
from ep15 import dashed, dot, poly, panel
from ep24 import card
from ep36 import waves_arcs

S = style.get("paper")
W, H, FPS = S.W, S.H, S.FPS
VOICE, SPEED, LANG = S.VOICE, S.SPEED, S.LANG

# one colour per idea, used the same way in every scene
MYTH = S.BAD            # myths, false alarms
SOUND = S.ACCENT        # sound / audio data
LOCAL = S.GOOD          # stays on the device
CLOUDC = S.BLUE         # the cloud
WAKE = S.HILITE         # the wake word / waking up
NET = S.EXTRA           # the little neural network
SPK = (74, 78, 100)     # speaker body
SPK_TOP = (100, 104, 128)
RING = (70, 150, 235)   # light ring when awake
DARK = (58, 58, 76)
WAKEWORD = "Hey Pico"   # an invented wake word

# ---------------- timing helpers ----------------
BASE = 12.0
def tl(t, dur): return t * BASE / max(dur, 1e-6)
def kin(T, a, d=0.45): return prog(T, a, a + d)
def drop(T, a, dist=60): return (1 - pop(T, a, a + 0.6)) * dist
def popk(T, a, d=0.55): return pop(T, a, a + d)
def step_title(n, name): return f"STEP {n} · {name}"

# ---------------- signals ----------------
def _bump(u, a, b):
    if u <= a or u >= b: return 0.0
    return math.sin(math.pi * (u - a) / (b - a)) ** 0.6

def speech(u, words=((0.08, 0.26), (0.32, 0.5), (0.58, 0.8)), seed=0):
    """A made-up voice waveform in -1..1: bursts (words) of mixed tones plus a little room noise."""
    e = sum(_bump(u, a, b) for a, b in words)
    v = 0.6 * math.sin(2 * math.pi * u * (70 + seed * 7)) + 0.4 * math.sin(2 * math.pi * u * (131 + seed * 5) + 1.3)
    v *= 0.55 + 0.45 * math.sin(2 * math.pi * u * 9 + seed)
    n = 0.06 * math.sin(u * 997 + seed * 3.1) * math.sin(u * 433 + 0.7)
    return clamp(e * v + n, -1, 1)

def music(u): return 0.55 * math.sin(2 * math.pi * u * 23) + 0.3 * math.sin(2 * math.pi * u * 47 + 0.5)

def trace(d, box, fn, col, k, upto=1.0, width=4, n=420, axis=False, st=None):
    st = st or S
    if k <= 0.01: return
    x0, y0, x1, y1 = box
    ym = (y0 + y1) / 2
    if axis: st.line(d, [(x0, ym), (x1, ym)], mix(st.PANEL, st.LINE, 0.3), 2, k)
    m = max(2, int(n * clamp(upto)))
    st.line(d, [(x0 + (x1 - x0) * i / (n - 1), ym - (y1 - y0) / 2 * fn(i / (n - 1))) for i in range(m)], col, width, k)

# the wake-word score over a made-up 10 seconds: a near-miss at 0.30, the real wake word at 0.66
def score(u, fake=0.0):
    s = 0.05 + 0.03 * math.sin(u * 61) * math.sin(u * 23 + 1)
    s += 0.42 * math.exp(-((u - 0.30) / 0.025) ** 2)
    s += 0.88 * math.exp(-((u - 0.66) / 0.03) ** 2)
    s += fake * 0.80 * math.exp(-((u - 0.30) / 0.025) ** 2)
    return clamp(s, 0, 0.97)

# ---------------- a made-up spectrogram ----------------
_SPEC = {}
def spec_array(nt=160, nf=36, seed=1):
    key = (nt, nf, seed)
    if key in _SPEC: return _SPEC[key]
    rng = np.random.default_rng(seed)
    f = np.linspace(0, 1, nf)[:, None]
    u = np.linspace(0, 1, nt)[None, :]
    a = 0.06 + 0.06 * rng.random((nf, nt))
    for (w0, w1, f1a, f1b, f2a, f2b) in ((0.06, 0.26, 0.12, 0.2, 0.55, 0.45), (0.30, 0.50, 0.22, 0.15, 0.40, 0.62),
                                         (0.56, 0.78, 0.10, 0.18, 0.62, 0.50), (0.83, 0.97, 0.16, 0.12, 0.48, 0.58)):
        env = np.clip(np.sin(np.pi * np.clip((u - w0) / (w1 - w0), 0, 1)), 0, 1) ** 0.6
        p = np.clip((u - w0) / (w1 - w0), 0, 1)
        f1 = f1a + (f1b - f1a) * p
        f2 = f2a + (f2b - f2a) * p
        band = np.exp(-((f - f1) / 0.05) ** 2) + 0.75 * np.exp(-((f - f2) / 0.06) ** 2) + 0.25 * np.exp(-((f - 0.82) / 0.08) ** 2)
        harm = 0.75 + 0.25 * np.cos(f * 2 * np.pi * 9)
        a = a + env * band * harm
    a = np.clip(a / a.max() * 1.15, 0, 1)
    _SPEC[key] = a
    return a

_SIC = {}
def spec_img(w, h, cols=None, seed=1, st=None):
    st = st or S
    key = (w, h, cols, seed)
    if key in _SIC: return _SIC[key]
    a = spec_array(seed=seed)
    if cols: a = a[:, cols[0]:cols[1]]
    v = a[::-1]                                     # low pitch at the bottom
    c0, c1, c2 = np.array(mix(st.PANEL, SOUND, 0.12), np.float32), np.array(SOUND, np.float32), np.array(WAKE, np.float32)
    v3 = v[..., None]
    rgb = np.where(v3 < 0.55, c0 + (c1 - c0) * (v3 / 0.55), c1 + (c2 - c1) * ((v3 - 0.55) / 0.45))
    im = Image.fromarray(np.clip(rgb, 0, 255).astype("uint8")).resize((int(w), int(h)), Image.NEAREST)
    if len(_SIC) > 200: _SIC.clear()
    _SIC[key] = im
    return im

def spectro(d, xy, k, upto=1.0, cols=None, seed=1, st=None):
    st = st or S
    if k <= 0.01: return
    x0, y0, x1, y1 = xy
    st.shadow(d, xy, 10, k)
    im = spec_img(x1 - x0, y1 - y0, cols, seed, st)
    wv = int((x1 - x0) * clamp(upto))
    if wv < 2: return
    im = im.crop((0, 0, wv, int(y1 - y0)))
    if k < 1: im = Image.blend(Image.new("RGB", im.size, st.BG), im, clamp(k))
    d._image.paste(im, (int(x0), int(y0)))

# ---------------- drawing helpers ----------------
def speaker(d, c, s, k, ring=0.0, muted=False, st=None, mics=True):
    """A generic cylindrical smart speaker (front view): fabric body, a top with mic holes and a light ring."""
    st = st or S
    if k <= 0.01: return
    x, y = c
    w, h = s, s * 1.25
    top = y - h / 2
    body = (x - w / 2, top + s * 0.12, x + w / 2, y + h / 2)
    st.box(d, body, SPK, None, int(s * 0.16), 0, k)
    for r_ in range(7):
        for q in range(8):
            px = x - w * 0.38 + q * w * 0.108 + (r_ % 2) * w * 0.054
            py = top + s * 0.34 + r_ * s * 0.12
            if px < x + w * 0.42 and py < y + h / 2 - s * 0.1:
                d.ellipse([px - s * 0.014, py - s * 0.014, px + s * 0.014, py + s * 0.014], fill=st.fade(mix(SPK, (255, 255, 255), 0.18), k))
    et = (x - w / 2, top, x + w / 2, top + s * 0.24)
    d.ellipse(et, fill=st.fade(SPK_TOP, k))
    rc = MYTH if muted else mix(mix(SPK_TOP, (255, 255, 255), 0.15), RING, clamp(ring))
    d.ellipse((et[0] + s * 0.05, et[1] + s * 0.02, et[2] - s * 0.05, et[3] - s * 0.02), outline=st.fade(rc, k), width=max(3, int(s * 0.035)))
    if ring > 0.05 and not muted:
        g = clamp(ring) * 0.35
        d.ellipse((et[0] - s * 0.02, et[1] - s * 0.03, et[2] + s * 0.02, et[3] + s * 0.03), outline=st.fade(mix(st.BG, RING, g), k), width=max(2, int(s * 0.02)))
    if mics:
        for q in range(6):
            a = q / 6 * 2 * math.pi
            px, py = x + w * 0.3 * math.cos(a), top + s * 0.12 + s * 0.065 * math.sin(a)
            d.ellipse([px - s * 0.012, py - s * 0.012, px + s * 0.012, py + s * 0.012], fill=st.fade(DARK, k))

def speaker_top(d, c, r, k, n=6, hl=None, st=None):
    """Seen from above: a circle with n microphones around the edge."""
    st = st or S
    if k <= 0.01: return
    st.circle(d, c, r, SPK_TOP, None, k=k)
    st.circle(d, c, r * 0.8, None, mix(SPK_TOP, (255, 255, 255), 0.2), 4, k=k)
    pts = []
    for q in range(n):
        a = q / n * 2 * math.pi - math.pi / 2
        p = (c[0] + r * 0.62 * math.cos(a), c[1] + r * 0.62 * math.sin(a))
        pts.append(p)
        st.circle(d, p, r * 0.08, (hl[q] if hl else DARK), None, k=k, shadow=False)
    return pts

def cloud(d, c, s, col, k, st=None, label=None, lsize=None):
    st = st or S
    if k <= 0.01: return
    x, y = c
    for (dx, dy, r) in ((-0.55, 0.1, 0.38), (-0.15, -0.18, 0.5), (0.35, -0.05, 0.42), (0.7, 0.15, 0.3)):
        st.circle(d, (x + dx * s, y + dy * s), r * s, col, None, k=k)
    st.box(d, (x - 0.85 * s, y + 0.05 * s, x + 0.95 * s, y + 0.45 * s), col, None, int(0.2 * s), 0, k, shadow=False)
    for (dx, dy, r) in ((-0.55, 0.1, 0.38), (-0.15, -0.18, 0.5), (0.35, -0.05, 0.42), (0.7, 0.15, 0.3)):
        st.circle(d, (x + dx * s, y + dy * s), r * s, col, None, k=k, shadow=False)
    if label: st.text(d, (x + 0.05 * s, y + 0.15 * s), label, lsize or int(s * 0.3), st.ON_ACCENT, "Bold", "mm", k=k)

def person(d, c, s, k, col=None, st=None):
    st = st or S
    if k <= 0.01: return
    col = col or (112, 96, 150)
    x, y = c
    st.circle(d, (x, y - s * 0.55), s * 0.25, col, None, k=k)
    st.box(d, (x - s * 0.38, y - s * 0.22, x + s * 0.38, y + s * 0.6), col, None, int(s * 0.3), 0, k)

def ring_buffer(d, c, R, n, head, k, frac=1.0, st=None, width=None, label=True, lsize=30):
    """A loop of n memory slots. head = slot being written now (float). Older slots are paler."""
    st = st or S
    if k <= 0.01: return
    width = width or R * 0.32
    st.circle(d, c, R + 10, None, None, k=k)
    st.shadow(d, (c[0] - R, c[1] - R, c[0] + R, c[1] + R), k=k, ellipse=True)
    gap = 0.035
    hi = int(head) % n
    for i in range(n):
        a0 = -math.pi / 2 + 2 * math.pi * i / n + gap
        a1 = -math.pi / 2 + 2 * math.pi * (i + 1) / n - gap
        age = (hi - i) % n
        filled = i < frac * n
        col = mix(st.PANEL, SOUND, 0.15 + 0.85 * (1 - age / n)) if filled else st.PANEL
        if i == hi: col = WAKE
        outer = [(c[0] + R * math.cos(a), c[1] + R * math.sin(a)) for a in np.linspace(a0, a1, 10)]
        inner = [(c[0] + (R - width) * math.cos(a), c[1] + (R - width) * math.sin(a)) for a in np.linspace(a1, a0, 10)]
        d.polygon(outer + inner, fill=st.fade(col, k))
    a = -math.pi / 2 + 2 * math.pi * (hi + 0.5) / n
    p0 = (c[0] + (R - width - 70) * math.cos(a), c[1] + (R - width - 70) * math.sin(a))
    p1 = (c[0] + (R - width - 12) * math.cos(a), c[1] + (R - width - 12) * math.sin(a))
    st.arrow(d, p0, p1, WAKE, 6, k)
    if label:
        st.text(d, (c[0], c[1] - lsize * 0.6), "last few", lsize, st.TXT, "Bold", "mm", k=k)
        st.text(d, (c[0], c[1] + lsize * 0.6), "seconds", lsize, st.TXT, "Bold", "mm", k=k)

def nnet(d, xy, k, T=0.0, layers=(5, 6, 6, 1), glow=0.0, st=None, out=None, osize=34):
    st = st or S
    if k <= 0.01: return
    x0, y0, x1, y1 = xy
    pos = []
    for j, n in enumerate(layers):
        x = x0 + (x1 - x0) * j / (len(layers) - 1)
        pos.append([(x, (y0 + y1) / 2 + (q - (n - 1) / 2) * min(70, (y1 - y0) / max(n, 1))) for q in range(n)])
    for j in range(len(pos) - 1):
        for a in pos[j]:
            for b in pos[j + 1]:
                d.line([a, b], fill=st.fade(mix(st.PANEL, NET, 0.35), k), width=2)
    for j, col in enumerate(pos):
        for q, p in enumerate(col):
            ph = 0.5 + 0.5 * math.sin(T * 3 + q * 1.7 + j * 2.3)
            cc = mix(mix(st.PANEL, NET, 0.45), NET, ph * 0.6 + 0.4 * glow)
            st.circle(d, p, 18 if j < len(pos) - 1 else 40, cc, None, k=k)
    if out is not None:
        p = pos[-1][0]
        st.text(d, (p[0], p[1]), out, osize, st.ON_ACCENT, "Bold", "mm", k=k)
    return pos

def chipbox(d, x, y, w, h, label, sub, col, k, st=None):
    (st or S).chip(d, x, y, w, h, label, sub, col, k)

def house(d, xy, k, col=None, st=None):
    st = st or S
    if k <= 0.01: return
    x0, y0, x1, y1 = xy
    col = col or mix(st.PANEL, LOCAL, 0.12)
    roof = y0 + (y1 - y0) * 0.28
    poly(d, [(x0 - 30, roof), ((x0 + x1) / 2, y0), (x1 + 30, roof)], mix(col, LOCAL, 0.5), k, st=st)
    st.box(d, (x0, roof, x1, y1), col, None, 18, 0, k)

def tv(d, c, w, k, st=None, glow=0.0):
    st = st or S
    if k <= 0.01: return
    x, y = c
    h = w * 0.6
    st.box(d, (x - w / 2, y - h / 2, x + w / 2, y + h / 2), DARK, None, 16, 0, k)
    st.box(d, (x - w / 2 + 14, y - h / 2 + 14, x + w / 2 - 14, y + h / 2 - 14), mix((70, 90, 130), (150, 180, 230), glow), None, 8, 0, k, shadow=False)
    st.box(d, (x - w * 0.15, y + h / 2, x + w * 0.15, y + h / 2 + 20), DARK, None, 4, 0, k, shadow=False)

def note(d, c, s, col, k, st=None):
    """A musical note drawn from shapes (the fonts have no note glyph)."""
    st = st or S
    if k <= 0.01: return
    x, y = c
    d.ellipse([x - s * 0.32, y + s * 0.2, x + s * 0.18, y + s * 0.55], fill=st.fade(col, k))
    st.line(d, [(x + s * 0.14, y + s * 0.38), (x + s * 0.14, y - s * 0.55)], col, max(3, int(s * 0.1)), k)
    st.line(d, [(x + s * 0.14, y - s * 0.55), (x + s * 0.45, y - s * 0.35)], col, max(3, int(s * 0.12)), k)

def mic_icon(d, c, s, col, k, slash=False, st=None):
    st = st or S
    if k <= 0.01: return
    x, y = c
    st.box(d, (x - s * 0.22, y - s * 0.6, x + s * 0.22, y + s * 0.1), col, None, int(s * 0.22), 0, k, shadow=False)
    pts = [(x + s * 0.4 * math.cos(a), y - s * 0.05 + s * 0.4 * math.sin(a)) for a in np.linspace(0, math.pi, 20)]
    st.line(d, pts, col, max(3, int(s * 0.08)), k)
    st.line(d, [(x, y + s * 0.35), (x, y + s * 0.55)], col, max(3, int(s * 0.08)), k)
    st.line(d, [(x - s * 0.25, y + s * 0.55), (x + s * 0.25, y + s * 0.55)], col, max(3, int(s * 0.08)), k)
    if slash: st.line(d, [(x - s * 0.55, y - s * 0.6), (x + s * 0.55, y + s * 0.6)], MYTH, max(4, int(s * 0.1)), k)

def score_plot(d, xy, T, st0, k, fake=0.0, thr=0.7, upto=None, st=None, lab=True, lsize=26, width=6):
    """Score (0..1) vs time, with a dashed threshold. Returns the x of the first crossing (or None)."""
    st = st or S
    if k <= 0.01: return None
    x0, y0, x1, y1 = xy
    st.box(d, (x0 - 30, y0 - 30, x1 + 30, y1 + 30), st.PANEL, None, 22, 0, k)
    st.line(d, [(x0, y1), (x1, y1)], st.LINE, 4, k)
    st.line(d, [(x0, y0), (x0, y1)], st.LINE, 4, k)
    yt = y1 - (y1 - y0) * thr
    dashed(d, (x0, yt), (x1, yt), WAKE, 4, k, 18, st=st)
    if lab:
        st.pill(d, (x1 - 110, yt - lsize * 1.3), "threshold", lsize, WAKE, k)
        st.text(d, (x0 + 16, y0 + 6), "sounds like the wake word?", lsize, st.DIM, "Bold", "la", k=k)
    u = prog(T, st0, st0 + 5.0) if upto is None else upto
    n = 300
    m = max(2, int(n * u))
    pts = [(x0 + (x1 - x0) * i / (n - 1), y1 - (y1 - y0) * score(i / (n - 1), fake)) for i in range(m)]
    st.line(d, pts, NET, width, k)
    cross = None
    for i in range(m):
        if score(i / (n - 1), fake) > thr:
            cross = pts[i]; break
    return cross

def myth_card(d, t, dur, n, quote, icon):
    T = tl(t, dur)
    k = kin(T, 0.3)
    oy = drop(T, 0.3, 70)
    S.box(d, (260, 260 + oy, 1660, 800 + oy), S.PANEL, None, 30, 0, k)
    S.pill(d, (380, 320 + oy), f"MYTH {n}", 34, MYTH, k, anchor="lm")
    for i, ln in enumerate(quote):
        S.text(d, (380, 410 + i * 88 + oy), ln, 68, S.TXT, "Bold", "la", k=kin(T, 0.8 + i * 0.3))
    S.text(d, (380, 730 + oy), "“common belief”", 30, S.DIM, "SemiBold", "lm", k=kin(T, 1.4))
    icon(d, T, (1400, 590 + oy), kin(T, 1.6), t)
    if T > 7.6:
        stamp(d, (1390, 300), "TRUE OR FALSE?", S.HILITE, 46, -6, kin(T, 7.6), popk(T, 7.6))

def icon_sleep(d, T, c, k, t):
    speaker(d, (c[0] - 20, c[1] + 10), 190, k)
    for q, (dx, dy, s) in enumerate(((90, -110, 36), (135, -150, 46), (185, -195, 56))):
        S.text(d, (c[0] + dx, c[1] + dy), "z", s, S.DIM, "Bold", "mm", k=kin(T, 2.0 + q * 0.4))

def icon_upload(d, T, c, k, t):
    speaker(d, (c[0] - 90, c[1] + 50), 150, k)
    cloud(d, (c[0] + 120, c[1] - 110), 85, CLOUDC, k)
    for q in range(3):
        u = (t * 0.6 + q / 3) % 1
        a = (c[0] - 40 + 140 * u, c[1] - 20 - 110 * u)
        dot(d, a, 10, SOUND, k * (1 - u))

def icon_brain(d, T, c, k, t):
    speaker(d, (c[0] - 60, c[1] + 50), 150, k)
    for q, w_ in enumerate(("weather?", "dinner", "Tuesday")):
        S.pill(d, (c[0] + 110, c[1] - 170 + q * 70), w_, 26, NET, kin(T, 2.0 + q * 0.4))

def verdict(d, T, at, txt, c=(960, 840), size=44, ang=-4):
    if T > at: stamp(d, c, txt, MYTH, size, ang, kin(T, at), popk(T, at))

# ================= scenes =================
def s_hook(d, t, dur):
    S.chrome(d, "", "Is it listening right now?", "Its microphones are always on. But it's listening for one word, and it decides that on its own.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.2)
    speaker(d, (430, 560), 300, k, ring=prog(T, 7.2, 7.6) * (1 - prog(T, 9.5, 10)))
    trace(d, (110, 300, 700, 400), lambda u: speech((u + t * 0.25) % 1, seed=2), SOUND, kin(T, 0.6), width=4)
    S.pill(d, (405, 270), "your kitchen, all day", 24, S.DIM, kin(T, 0.9))
    for i, (big, small, col) in enumerate((("Microphones: always on", "several of them, all the time", SOUND),
                                           ("Listening for: one word", "its wake word, nothing else", WAKE),
                                           ("Decided: inside the box", "no cloud needed to spot it", LOCAL))):
        st = 2.0 + i * 1.4
        kk = kin(T, st)
        if kk <= 0.01: continue
        card(d, 830, 270 + i * 190 + drop(T, st, 40), 960, 160, big, small, col, kk, 46, 30)
    if T > 8.6:
        stamp(d, (1650, 260), "HOW?", S.HILITE, 52, 6, kin(T, 8.6), popk(T, 8.6))

def s_cover(d, t, dur):
    S.chrome(d, "", "Three myths to bust", "Three common beliefs about smart speakers. True or false? Let's find out.", t, dur)
    T = tl(t, dur)
    items = [("MYTH 1", "It only listens after you say its name"), ("MYTH 2", "It sends everything you say to the cloud"),
             ("MYTH 3", "It understands every word you say")]
    for i, (a, b) in enumerate(items):
        st = 0.5 + i * 1.6
        kk = kin(T, st)
        if kk <= 0.01: continue
        y = 280 + i * 170 + drop(T, st, 40)
        S.box(d, (240, y, 1680, y + 140), S.PANEL, None, 26, 0, kk)
        S.pill(d, (290, y + 70), a, 30, MYTH, kk, anchor="lm")
        S.text(d, (530, y + 70), b, 46, S.TXT, "Bold", "lm", k=kk)
        S.text(d, (1600, y + 70), "?", 70, S.HILITE, "Bold", "mm", k=kin(T, st + 0.5))
    S.pill(d, (960, 820), "plus: its ears, its tiny brain, and your controls", 28, SOUND, kin(T, 6.0))

# ---------- MYTH 1 ----------
def s_myth1(d, t, dur):
    myth_card(d, t, dur, 1, ["It only listens", "after you say its name"], icon_sleep)

def s_always(d, t, dur):
    S.chrome(d, "MYTH 1 · ONLY LISTENS AFTER ITS NAME", "The microphones never switch off", "Several mics, always on. Sound becomes a stream of numbers, often 16,000 a second, sent to a chip inside.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    panel(d, (110, 250, 620, 860), "SEEN FROM ABOVE", S.DIM, k, 26)
    hl = [mix(DARK, SOUND, 0.5 + 0.5 * math.sin(t * 6 + q)) if T > 1.4 else DARK for q in range(6)]
    speaker_top(d, (365, 580), 190, k, 6, hl)
    S.pill(d, (365, 815), "e.g. 6 microphones", 26, SOUND, kin(T, 1.4))
    # waveform -> samples
    kw = kin(T, 2.2)
    panel(d, (680, 250, 1810, 520), "SOUND IN", S.DIM, kw, 26)
    trace(d, (720, 320, 1770, 480), lambda u: speech((u + t * 0.15) % 1, seed=1), SOUND, kw, width=4, axis=True)
    ks = kin(T, 3.6)
    panel(d, (680, 560, 1340, 860), "AS NUMBERS", S.DIM, ks, 26)
    for q in range(24):
        u = q / 23
        v = speech((0.35 + u * 0.08 + t * 0.15) % 1, seed=1)
        x = 720 + q * 25
        y = 720 - 90 * v
        S.line(d, [(x, 720), (x, y)], mix(S.PANEL, SOUND, 0.5), 3, ks)
        dot(d, (x, y), 7, SOUND, ks)
    S.pill(d, (1010, 830), "often 16,000 a second", 24, SOUND, kin(T, 4.4))
    kc = kin(T, 5.6)
    S.arrow(d, (1360, 710), (1430, 710), S.TXT, 6, kc)
    chipbox(d, 1450, 630, 330, 160, "ON-DEVICE", "chip inside", LOCAL, kc)

def s_ring(d, t, dur):
    S.chrome(d, "MYTH 1 · ONLY LISTENS AFTER ITS NAME", "A loop of memory, overwritten", "Sound goes round a rolling buffer: the last few seconds. The oldest is written over. Nothing kept, nothing sent.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    head = t * 4.0
    ring_buffer(d, (560, 560), 280, 24, head, k, frac=clamp(prog(T, 0.5, 3.0) + (1 if T > 3 else 0)))
    S.pill(d, (560, 245 + 20), "newest sound written here", 24, WAKE, kin(T, 1.5))
    items = [("New sound in", "written into the next slot", SOUND), ("Oldest sound out", "written over, again and again", S.DIM),
             ("Nothing saved", "unless the wake word turns up", LOCAL)]
    for q, (a, b, col) in enumerate(items):
        st = 2.5 + q * 1.5
        kk = kin(T, st)
        if kk <= 0.01: continue
        card(d, 1000, 265 + q * 160 + drop(T, st, 30), 800, 140, a, b, col, kk, 44, 30)
    verdict(d, T, 8.0, "MYTH 1: FALSE · always listening, locally", (1400, 820), 36)

# ---------- STEP 2: THE EARS ----------
def s_beam(d, t, dur):
    S.chrome(d, step_title(2, "THE EARS"), "Why several microphones?", "Your voice reaches each mic a tiny fraction of a millisecond apart. Line them up and add: that's beamforming.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    panel(d, (110, 250, 900, 860), "SEEN FROM ABOVE (not to scale)", S.DIM, k, 26)
    pc = (250, 560)
    person(d, pc, 90, k)
    c = (680, 560)
    # wavefronts from the person (drawn first, so they pass under the speaker)
    if T > 1.0:
        for q in range(4):
            r = ((t * 140 + q * 130) % 520)
            waves_arcs(d, (pc[0] + 50, pc[1] - 40), [r], -0.7, 0.7, mix(S.PANEL, SOUND, 0.8 * (1 - r / 520)), kin(T, 1.0), 4)
    mics = speaker_top(d, c, 150, k, 6)
    # three traces arriving at different times
    kt = kin(T, 2.6)
    panel(d, (950, 250, 1810, 860), "", S.DIM, kt)
    order = [4, 3, 5]
    for j, mi in enumerate(order):
        y = 330 + j * 120
        delay = j * 0.04 * (1 - prog(T, 5.2, 6.4))
        trace(d, (990, y - 45, 1500, y + 45), lambda u, dl=delay: _bump(u - dl, 0.1, 0.9) * math.sin(2 * math.pi * (u - dl) * 7), SOUND, kt, width=4, n=200)
        S.text(d, (1530, y), f"mic {j + 1}", 28, S.DIM, "Bold", "lm", k=kt)
    S.pill(d, (1245, 690), "lined up" if T > 6.4 else "arrive at slightly different times", 26, WAKE, kin(T, 3.6))
    ks = kin(T, 6.8)
    trace(d, (990, 730, 1500, 830), lambda u: 1.0 * _bump(u, 0.1, 0.9) * math.sin(2 * math.pi * u * 7), WAKE, ks, width=6, n=200)
    S.text(d, (1530, 780), "added: louder", 28, WAKE, "Bold", "lm", k=ks)
    if T > 8.2:
        stamp(d, (505, 800), "FOCUS ON YOU", SOUND, 34, -5, kin(T, 8.2), popk(T, 8.2))

def s_echo(d, t, dur):
    S.chrome(d, step_title(2, "THE EARS"), "Hearing you over its own music", "It knows what it's playing, so it can predict that sound and subtract it. Echo cancellation, plus noise reduction.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    speaker(d, (300, 560), 260, k)
    if T > 0.8:
        for q in range(3):
            note(d, (470 + q * 50, 360 - 40 * math.sin(t * 2 + q)), 40, NET, kin(T, 0.8))
    rows = [("mic hears", lambda u: 0.55 * music(u) + 0.5 * speech(u, ((0.3, 0.7),), 3), S.TXT, 1.6),
            ("minus: what it's playing", lambda u: 0.55 * music(u), NET, 3.6),
            ("equals: you", lambda u: 0.5 * speech(u, ((0.3, 0.7),), 3), SOUND, 5.6)]
    for j, (lab, fn, col, st) in enumerate(rows):
        kk = kin(T, st)
        if kk <= 0.01: continue
        y = 300 + j * 190
        S.box(d, (620, y - 10 + drop(T, st, 20), 1810, y + 150), S.PANEL, None, 22, 0, kk)
        S.text(d, (660, y + 30), lab, 32, col, "Bold", "lm", k=kk)
        trace(d, (660, y + 60, 1770, y + 140), fn, col, kk, width=4, n=500, axis=True)
        if j > 0: S.text(d, (590, y + 70), "−" if j == 1 else "=", 64, S.TXT, "Bold", "mm", k=kk)
    S.pill(d, (300, 860 - 40), "+ noise reduction: fans, traffic", 24, S.DIM, kin(T, 7.6))

# ---------- MYTH 2 ----------
def s_myth2(d, t, dur):
    myth_card(d, t, dur, 2, ["It sends everything", "you say to the cloud"], icon_upload)

def s_frames(d, t, dur):
    S.chrome(d, "MYTH 2 · EVERYTHING GOES TO THE CLOUD", "A picture of sound", "Cut the sound into short slices, about 10 ms apart. Measure the energy at each pitch. Stack them: a spectrogram.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    x0, x1 = 200, 1720
    panel(d, (110, 250, 1810, 860), "", S.DIM, k)
    trace(d, (x0, 290, x1, 430), lambda u: speech(u, ((0.06, 0.26), (0.30, 0.5), (0.56, 0.78), (0.83, 0.97)), 4), SOUND, k, width=3, n=700, axis=True)
    S.text(d, (x0, 455), "sound", 26, S.DIM, "Bold", "lm", k=k)
    ks = kin(T, 1.8)
    nsl = 40
    up = prog(T, 1.8, 4.0)
    for q in range(int(nsl * up)):
        x = x0 + (x1 - x0) * q / nsl
        S.line(d, [(x, 290), (x, 430)], mix(S.PANEL, WAKE, 0.45), 2, ks)
    S.pill(d, (420, 480 + 6), "slices about 10 ms apart (typical)", 22, WAKE, kin(T, 2.4), anchor="lm")
    kp = kin(T, 4.4)
    spectro(d, (x0, 520, x1, 800), kp, upto=prog(T, 4.4, 8.0))
    S.text(d, (x0 - 20, 540), "high", 24, S.DIM, "Bold", "rm", k=kp)
    S.text(d, (x0 - 20, 780), "low", 24, S.DIM, "Bold", "rm", k=kp)
    S.text(d, (x1 - 60, 830), "time", 24, S.DIM, "Bold", "rm", k=kp)
    S.arrow(d, (x1 - 50, 830), (x1, 830), S.DIM, 3, kp)
    S.pill(d, (960, 830), "a spectrogram (made-up example)", 22, SOUND, kin(T, 6.0))

def s_net(d, t, dur):
    S.chrome(d, "MYTH 2 · EVERYTHING GOES TO THE CLOUD", "A tiny neural network", "It looks at the last second or so of the picture and gives one number: how much does this sound like the wake word?", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    spectro(d, (150, 330, 560, 700), k, cols=(40, 120))
    S.pill(d, (355, 750), "the last second or so", 24, SOUND, kin(T, 0.8))
    kn = kin(T, 1.8)
    S.arrow(d, (590, 515), (680, 515), S.TXT, 6, kn)
    val = 0.03 if T < 6.5 else 0.94
    nnet(d, (760, 300, 1260, 730), kn, T=t, out=f"{val:.2f}", glow=prog(T, 6.5, 7.0), osize=26)
    kc = kin(T, 3.2)
    S.arrow(d, (1310, 515), (1390, 515), S.TXT, 6, kc)
    S.box(d, (1410, 380, 1790, 650), S.PANEL, None, 24, 0, kc)
    S.text(d, (1600, 440), "sounds like", 32, S.DIM, "Bold", "mm", k=kc)
    S.text(d, (1600, 490), f"“{WAKEWORD}”?", 40, S.TXT, "Bold", "mm", k=kc)
    S.text(d, (1600, 575), "0 = no   1 = yes", 30, NET, "Bold", "mm", k=kc)
    S.pill(d, (1010, 790), "trained on many thousands of recordings", 26, NET, kin(T, 4.2))
    S.pill(d, (1600, 700), "made-up wake word", 22, S.DIM, kin(T, 5.0))
    S.pill(d, (1010, 845), "far smaller than the models behind chatbots", 22, S.DIM, kin(T, 5.6))

def s_score(d, t, dur):
    S.chrome(d, "MYTH 2 · EVERYTHING GOES TO THE CLOUD", "Over the line? Wake up", "The score updates many times a second. Usually low. Say the wake word and it jumps over the threshold.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    cross = score_plot(d, (200, 330, 1260, 800), T, 1.0, k)
    S.text(d, (1200, 835), "time", 24, S.DIM, "Bold", "rm", k=k)
    S.arrow(d, (1210, 835), (1260, 835), S.DIM, 3, k)
    S.pill(d, (200 + 1060 * 0.30, 830), "close, but no", 22, S.DIM, kin(T, 2.8))
    awake = cross is not None
    speaker(d, (1560, 560), 260, kin(T, 0.6), ring=1.0 if awake else 0.0)
    if awake:
        stamp(d, (cross[0], cross[1] - 60), "WAKE!", WAKE, 40, -6, 1.0, 1.0)
        S.pill(d, (1560, 280), "it heard its name", 26, WAKE, 1.0)
    S.pill(d, (1560, 860 - 30), "often: must stay high briefly", 22, S.DIM, kin(T, 8.0))

def s_power(d, t, dur):
    S.chrome(d, "MYTH 2 · EVERYTHING GOES TO THE CLOUD", "A cheap guess, then a second opinion", "Many devices, especially phones, use two stages: a tiny low-power chip listens, then wakes a bigger processor to check.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    chipbox(d, 150, 380, 440, 200, "STAGE 1", "tiny, low-power", LOCAL, k)
    S.pill(d, (370, 650), "always listening", 26, LOCAL, kin(T, 1.0))
    S.pill(d, (370, 720), "sips power", 26, S.DIM, kin(T, 1.6))
    ka = kin(T, 2.6)
    S.arrow(d, (610, 480), (790, 480), WAKE, 7, ka)
    S.pill(d, (700, 420), "maybe?", 26, WAKE, ka)
    chipbox(d, 810, 360, 520, 240, "STAGE 2", "main processor: bigger check", NET, kin(T, 3.4))
    S.pill(d, (1070, 670), "only woken when needed", 26, NET, kin(T, 4.2))
    kb = kin(T, 5.6)
    S.arrow(d, (1350, 480), (1470, 480), WAKE, 7, kb)
    S.pill(d, (1410, 420), "yes!", 26, WAKE, kb)
    speaker(d, (1640, 500), 220, kb, ring=kb)
    S.pill(d, (960, 820), "details vary by device", 22, S.DIM, kin(T, 7.0))

def s_verdict2(d, t, dur):
    S.chrome(d, "MYTH 2 · EVERYTHING GOES TO THE CLOUD", "What stays home", "By design, the buffer, the picture and the scores all stay in the speaker. Your voice goes out only after the wake word.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    house(d, (150, 260, 1080, 860), k)
    speaker(d, (330, 640), 200, k)
    for q, (a, col) in enumerate((("rolling buffer", SOUND), ("spectrogram", WAKE), ("wake-word scores", NET))):
        S.pill(d, (780, 520 + q * 95), a, 30, col, kin(T, 1.2 + q * 0.6))
    S.text(d, (615, 820), "stays on the device", 30, LOCAL, "Bold", "mm", k=kin(T, 3.0))
    kc = kin(T, 3.6)
    cloud(d, (1530, 380), 150, CLOUDC, kc, label="CLOUD")
    dashed(d, (1090, 600), (1440, 470), S.DIM, 5, kc, 18)
    cross_mark(d, (1265, 535), 50, MYTH, kin(T, 4.4))
    S.pill(d, (1500, 640), "nothing sent...", 28, S.DIM, kin(T, 4.8))
    S.pill(d, (1500, 720), "...until the wake word", 28, WAKE, kin(T, 5.6))
    verdict(d, T, 8.0, "MYTH 2: FALSE · by design", (1480, 830), 40)

# ---------- STEP 4: AFTER THE WAKE WORD ----------
def s_wake(d, t, dur):
    S.chrome(d, step_title(4, "AFTER THE WAKE WORD"), "Light on, voice goes up", "The light comes on and your request streams to the cloud, often with a moment of audio from just before.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    awake = prog(T, 1.6, 2.2)
    speaker(d, (300, 600), 260, k, ring=awake)
    S.pill(d, (300, 300), "light on: it's listening properly", 24, RING, kin(T, 1.8))
    # timeline
    x0, x1, y = 600, 1780, 690
    kt = kin(T, 2.6)
    S.box(d, (x0, y - 50, x1, y + 50), S.PANEL, None, 20, 0, kt)
    segs = [(0.0, 0.14, "before", mix(S.PANEL, SOUND, 0.55)), (0.14, 0.40, f"“{WAKEWORD}”", WAKE), (0.40, 1.0, "“what's the weather?”", SOUND)]
    for j, (a, b, lab, col) in enumerate(segs):
        kk = kin(T, 3.0 + j * 0.8)
        S.box(d, (x0 + (x1 - x0) * a + 4, y - 44, x0 + (x1 - x0) * b - 4, y + 44), col, None, 16, 0, kk, shadow=False)
        S.text(d, ((x0 + (x1 - x0) * (a + b) / 2), y), lab, 26 if j == 0 else 32, S.ON_ACCENT, "Bold", "mm", k=kk)
    S.pill(d, (x0 + (x1 - x0) * 0.08, y + 95), "from the buffer", 22, S.DIM, kin(T, 4.4))
    kc = kin(T, 5.4)
    cloud(d, (1200, 380), 130, CLOUDC, kc, label="CLOUD")
    sx = x0 + 20
    S.arrow(d, (sx + 60, y - 60), (1080, 440), CLOUDC, 7, kc)
    for q in range(4):
        u = (t * 0.7 + q / 4) % 1
        dot(d, (sx + 60 + (1080 - sx - 60) * u, y - 60 + (440 - y + 60) * u), 9, SOUND, kc * (1 - u))

def s_check(d, t, dur):
    S.chrome(d, step_title(4, "AFTER THE WAKE WORD"), "A second check, in the cloud", "Some systems check the wake word again on bigger computers. A false alarm is dropped, and the light goes off.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    cloud(d, (960, 400), 200, CLOUDC, k, label="CHECK AGAIN", lsize=50)
    for j, (title, sub, col, ok) in enumerate((("Real wake word", "carry on with your request", LOCAL, True),
                                               ("False alarm", "dropped; speaker goes quiet", MYTH, False))):
        st = 2.4 + j * 2.0
        kk = kin(T, st)
        if kk <= 0.01: continue
        x = 220 + j * 800
        S.arrow(d, (960 + (j * 2 - 1) * 120, 560), (x + 340, 630), col, 6, kk)
        S.box(d, (x, 640 + drop(T, st, 30), x + 680, 820), S.PANEL, None, 24, 0, kk)
        (tick_mark if ok else cross_mark)(d, (x + 70, 730), 50, col, kk)
        S.text(d, (x + 140, 700), title, 42, S.TXT, "Bold", "lm", k=kk)
        S.text(d, (x + 140, 765), sub, 30, S.DIM, "SemiBold", "lm", k=kk)
    if T > 7.0:
        speaker(d, (1700, 380), 150, kin(T, 7.0), ring=0.5 + 0.5 * math.cos(t * 5) if T < 8.8 else 0.0)
        S.pill(d, (1700, 250), "on... then off", 24, S.DIM, kin(T, 7.2))

def s_reply(d, t, dur):
    S.chrome(d, step_title(4, "AFTER THE WAKE WORD"), "The real understanding", "Voice to text, text to meaning, meaning to an answer, answer to speech. Usually in a second or two.", t, dur)
    T = tl(t, dur)
    steps = [("VOICE TO TEXT", "“what's the weather?”", SOUND), ("TEXT TO MEANING", "want: forecast, here, today", NET),
             ("ANSWER", "look it up", CLOUDC), ("TEXT TO SPEECH", "“Sunny, 24 degrees”", WAKE)]
    for j, (a, b, col) in enumerate(steps):
        st = 0.5 + j * 1.5
        kk = kin(T, st)
        if kk <= 0.01: continue
        x = 120 + j * 430
        S.box(d, (x, 330 + drop(T, st, 30), x + 390, 600), S.PANEL, None, 24, 0, kk)
        S.box(d, (x, 330 + drop(T, st, 30), x + 390, 400), col, None, 24, 0, kk, shadow=False)
        S.text(d, (x + 195, 365 + drop(T, st, 30)), a, 32, S.ON_ACCENT, "Bold", "mm", k=kk)
        S.text(d, (x + 195, 500), b, 28 if len(b) > 22 else 30, S.TXT, "Bold", "mm", k=kk)
        if j < 3: S.arrow(d, (x + 395, 465), (x + 428, 465), S.TXT, 5, kin(T, st + 0.8))
    S.pill(d, (960, 670), "usually on big servers in the cloud", 30, CLOUDC, kin(T, 6.6))
    S.pill(d, (960, 760), "some devices handle simple requests, like timers, themselves", 26, LOCAL, kin(T, 8.0))
    S.pill(d, (1640, 290), "example", 22, S.DIM, kin(T, 5.0))

# ---------- MYTH 3 ----------
def s_myth3(d, t, dur):
    myth_card(d, t, dur, 3, ["It understands", "every word you say"], icon_brain)

def s_pattern(d, t, dur):
    S.chrome(d, "MYTH 3 · UNDERSTANDS EVERYTHING", "It knows one sound, and that's it", "The detector matches one sound pattern. It doesn't know what words mean, or that other words exist.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    S.box(d, (130, 260, 820, 840), S.PANEL, None, 28, 0, k)
    S.text(d, (475, 310), "WHAT THE DETECTOR KNOWS", 28, S.DIM, "Bold", "mm", k=k)
    spectro(d, (260, 370, 690, 620), k, cols=(48, 82), seed=1)
    S.text(d, (475, 680), f"“{WAKEWORD}”", 54, WAKE, "Bold", "mm", k=k)
    S.text(d, (475, 760), "one sound pattern", 32, S.DIM, "SemiBold", "mm", k=k)
    words = ["weather", "dinner", "tomorrow", "pizza", "homework"]
    for q, w_ in enumerate(words):
        st = 1.6 + q * 1.0
        kk = kin(T, st)
        if kk <= 0.01: continue
        y = 300 + q * 105
        S.pill(d, (1100, y), w_, 32, NET, kk)
        S.arrow(d, (1265, y), (1330, y), S.TXT, 5, kk)
        S.text(d, (1360, y), "not my word", 32, S.DIM, "Bold", "lm", k=kin(T, st + 0.4))
    S.pill(d, (1300, 840 - 10), "like a smoke alarm, for one sound", 26, WAKE, kin(T, 7.6))

def s_falsewake(d, t, dur):
    S.chrome(d, "MYTH 3 · UNDERSTANDS EVERYTHING", "Fooled by a sound-alike", "A similar-sounding word, a voice on TV or a song can cross the line. A false wake, and a few seconds may be sent.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    tv(d, (300, 470), 340, k, glow=0.5 + 0.5 * math.sin(t * 3))
    S.box(d, (150, 660, 640, 760), S.PANEL, None, 24, 0, kin(T, 1.0))
    S.text(d, (395, 710), "“...hey, pick up!”", 38, S.TXT, "Bold", "mm", k=kin(T, 1.0))
    S.pill(d, (395, 820), "an invented example", 22, S.DIM, kin(T, 1.6))
    cross = score_plot(d, (780, 330, 1450, 800), T, 2.0, kin(T, 1.6), fake=1.0, lab=False)
    S.text(d, (800, 300), "wake-word score", 28, S.DIM, "Bold", "la", k=kin(T, 1.6))
    if cross:
        stamp(d, (cross[0] + 20, cross[1] - 60), "OOPS", MYTH, 38, -6, 1.0, 1.0)
    speaker(d, (1660, 560), 220, kin(T, 0.6), ring=1.0 if cross else 0.0)
    S.pill(d, (1660, 290), "a false wake", 26, MYTH, 1.0 if cross else 0.0)

def s_tradeoff(d, t, dur):
    S.chrome(d, "MYTH 3 · UNDERSTANDS EVERYTHING", "Where should the line go?", "Low line: more false wakes. High line: it ignores you. False accepts vs false rejects: you can only pick a balance.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    v = 0.5 + 0.42 * math.sin((T - 1.5) * 0.9) if T > 1.5 else 0.5
    x0, x1, y = 260, 1660, 340
    S.box(d, (x0, y - 10, x1, y + 10), mix(S.PANEL, S.LINE, 0.3), None, 10, 0, k)
    xk = x0 + (x1 - x0) * v
    S.box(d, (x0, y - 10, xk, y + 10), WAKE, None, 10, 0, k, shadow=False)
    S.circle(d, (xk, y), 30, WAKE, None, k=k)
    S.text(d, (x0, y + 60), "low threshold", 28, S.DIM, "Bold", "lm", k=k)
    S.text(d, (x1, y + 60), "high threshold", 28, S.DIM, "Bold", "rm", k=k)
    fa = (1 - v) ** 1.6
    fr = v ** 1.6
    for j, (lab, sub, val, col) in enumerate((("False accepts", "wakes up by mistake", fa, MYTH), ("False rejects", "ignores you saying its name", fr, CLOUDC))):
        kk = kin(T, 1.0 + j * 0.6)
        yy = 500 + j * 160
        S.box(d, (200, yy, 1720, yy + 130), S.PANEL, None, 22, 0, kk)
        S.text(d, (240, yy + 45), lab, 40, S.TXT, "Bold", "lm", k=kk)
        S.text(d, (240, yy + 95), sub, 28, S.DIM, "SemiBold", "lm", k=kk)
        S.box(d, (800, yy + 40, 800 + 860 * max(0.02, val), yy + 90), col, None, 14, 0, kk, shadow=False)
    S.pill(d, (960, 830), "illustrative", 22, S.DIM, kin(T, 2.0))

def s_names(d, t, dur):
    S.chrome(d, "MYTH 3 · UNDERSTANDS EVERYTHING", "Why you can't pick any name", "Each wake word needs its own trained model, so you get a short list. Good ones have several syllables and unusual sounds.", t, dur)
    T = tl(t, dur)
    cands = [(f"“{WAKEWORD}”", "several syllables, unusual sounds", True), ("“Hi”", "short, said all the time", False),
             ("“Okay”", "turns up in everyday chat", False)]
    for q, (a, b, ok) in enumerate(cands):
        st = 0.5 + q * 1.4
        kk = kin(T, st)
        if kk <= 0.01: continue
        y = 270 + q * 170 + drop(T, st, 30)
        S.box(d, (150, y, 1100, y + 145), S.PANEL, None, 24, 0, kk)
        S.text(d, (200, y + 50), a, 48, S.TXT, "Bold", "lm", k=kk)
        S.text(d, (200, y + 110), b, 30, S.DIM, "SemiBold", "lm", k=kk)
        (tick_mark if ok else cross_mark)(d, (1030, y + 72), 52, LOCAL if ok else MYTH, kin(T, st + 0.5))
    kc = kin(T, 4.8)
    S.box(d, (1180, 270, 1770, 750), S.PANEL, None, 24, 0, kc)
    S.text(d, (1475, 320), "EACH WAKE WORD NEEDS", 26, S.DIM, "Bold", "mm", k=kc)
    for q, (a, col) in enumerate((("lots of recordings", SOUND), ("its own trained model", NET), ("careful testing", LOCAL))):
        S.pill(d, (1475, 420 + q * 100), a, 30, col, kin(T, 5.2 + q * 0.6))
    S.pill(d, (625, 800), "invented examples", 22, S.DIM, kin(T, 3.0))
    verdict(d, T, 8.0, "MYTH 3: FALSE", (1475, 820), 44)

# ---------- STEP 6: YOUR CONTROLS ----------
def s_mute(d, t, dur):
    S.chrome(d, step_title(6, "YOUR CONTROLS"), "Mute can mean a real switch", "On many speakers, mute cuts the microphones off in hardware, and a light shows it. It can't hear anything until you unmute.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    off = prog(T, 3.0, 3.6)
    speaker(d, (300, 580), 260, k, muted=off > 0.5)
    S.pill(d, (300, 290), "mute light on" if off > 0.5 else "listening for its name", 24, MYTH if off > 0.5 else S.DIM, k)
    kc = kin(T, 1.4)
    panel(d, (620, 280, 1810, 760), "INSIDE (simplified)", S.DIM, kc, 26)
    mic_icon(d, (760, 540), 120, SOUND, kc)
    y = 540
    S.line(d, [(830, y), (1060, y)], S.LINE, 6, kc)
    # switch: pivot at 1060, contact at 1220
    ang = -0.5 * off
    S.circle(d, (1060, y), 12, S.LINE, None, k=kc, shadow=False)
    S.circle(d, (1220, y), 12, S.LINE, None, k=kc, shadow=False)
    S.line(d, [(1060, y), (1060 + 160 * math.cos(ang), y + 160 * math.sin(ang))], WAKE if off < 0.5 else MYTH, 8, kc)
    S.line(d, [(1220, y), (1420, y)], S.LINE, 6, kc)
    chipbox(d, 1430, 470, 330, 140, "CHIP", None, LOCAL, kc)
    S.pill(d, (1140, 660), "connected" if off < 0.5 else "cut off", 28, LOCAL if off < 0.5 else MYTH, kin(T, 2.0))
    if T > 6.0:
        mic_icon(d, (760, 540), 120, SOUND, kin(T, 6.0), slash=True)
    S.pill(d, (1215, 830), "check how your own model works", 24, S.DIM, kin(T, 7.6))

def phone_list(d, c, h, rows, k, t, st=None):
    st = st or S
    if k <= 0.01: return
    w = h * 0.52
    x0, y0 = c[0] - w / 2, c[1] - h / 2
    st.box(d, (x0, y0, x0 + w, y0 + h), DARK, None, int(w * 0.14), 0, k)
    st.box(d, (x0 + 16, y0 + 40, x0 + w - 16, y0 + h - 40), st.PANEL, None, int(w * 0.08), 0, k, shadow=False)
    st.text(d, (c[0], y0 + 90), "Voice history", 30, st.TXT, "Bold", "mm", k=k)
    for q, (txt, col, kk) in enumerate(rows):
        y = y0 + 150 + q * 92
        st.box(d, (x0 + 34, y, x0 + w - 34, y + 76), mix(st.PANEL, col, 0.18), None, 16, 0, k * kk, shadow=False)
        st.text(d, (x0 + 56, y + 38), txt, 22, st.TXT, "Bold", "lm", k=k * kk)

def s_history(d, t, dur):
    S.chrome(d, step_title(6, "YOUR CONTROLS"), "See what was sent", "Most assistants keep a record. In the app you can usually listen back, delete, or set auto-delete. Worth a look.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    gone = prog(T, 6.0, 6.8)
    rows = [("“set a timer, 10 min”", SOUND, 1.0), ("“what's the weather?”", SOUND, 1.0),
            ("(a false wake: TV)", MYTH, 1 - gone), ("“play some music”", SOUND, 1.0)]
    phone_list(d, (470, 560), 620, rows, k, t)
    items = [("Listen back", "hear what it sent", SOUND), ("Delete", "one request, or all of them", MYTH),
             ("Auto-delete", "after a set time, on many", LOCAL)]
    for q, (a, b, col) in enumerate(items):
        st = 1.6 + q * 1.4
        kk = kin(T, st)
        if kk <= 0.01: continue
        card(d, 880, 280 + q * 180 + drop(T, st, 30), 880, 150, a, b, col, kk, 44, 30)
    S.pill(d, (470, 860 + 0), "example screen", 22, S.DIM, kin(T, 1.0))

def s_scorecard(d, t, dur):
    S.chrome(d, "SCORECARD", "Three myths, three verdicts", "Always listening, but locally. Sends audio only after the wake word. Knows one sound, not your conversation.", t, dur)
    T = tl(t, dur)
    rows = [("It only listens after its name", "always listening, locally"), ("It sends everything to the cloud", "only after the wake word"),
            ("It understands every word", "the detector knows one sound")]
    for q, (a, b) in enumerate(rows):
        st = 0.6 + q * 2.0
        kk = kin(T, st)
        if kk <= 0.01: continue
        y = 270 + q * 190 + drop(T, st, 30)
        S.box(d, (160, y, 1760, y + 160), S.PANEL, None, 24, 0, kk)
        S.text(d, (210, y + 55), a, 44, S.TXT, "Bold", "lm", k=kk)
        S.text(d, (210, y + 115), b, 32, S.DIM, "SemiBold", "lm", k=kin(T, st + 0.8))
        if T > st + 1.0:
            stamp(d, (1580, y + 80), "FALSE", MYTH, 44, -6, kin(T, st + 1.0), popk(T, st + 1.0))

def s_recap(d, t, dur):
    S.chrome(d, "RECAP", "How it hears its name", "Mics on. Rolling buffer. Clean the sound. Tiny network scores it. Over the line? Only then, the cloud.", t, dur)
    T = tl(t, dur)
    cards = [("1", "Mics always on", "several, all the time", SOUND), ("2", "Rolling buffer", "just the last few seconds", S.DIM),
             ("3", "Clean it up", "beamforming, echo cancelling", CLOUDC), ("4", "Tiny network", "scores each moment", NET),
             ("5", "Over the line?", "only then: the cloud", WAKE), ("6", "Mute = mute", "a real switch, on many", MYTH)]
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

def s_end(d, t, dur):
    T = tl(t, dur)
    k = kin(T, 0.3, 0.6)
    S.pill(d, (W // 2, 230 + drop(T, 0.3, 30)), "NEXT EPISODE", 30, S.ACCENT, k)
    S.text(d, (W // 2, 330), "How does a lift stop itself", 56, S.TXT, "Bold", "mm", k=kin(T, 0.8, 0.6))
    S.text(d, (W // 2, 400), "from falling?", 44, S.DIM, "Bold", "mm", k=kin(T, 0.8, 0.6))
    kb = kin(T, 1.8)
    # a generic lift shaft: car, counterweight, cables over a pulley
    S.box(d, (760, 460, 1160, 880), mix(S.PANEL, S.LINE, 0.08), None, 18, 0, kb)
    S.circle(d, (960, 510), 60, S.LINE, None, k=kb, shadow=False)
    S.circle(d, (960, 510), 18, S.PANEL, None, k=kb, shadow=False)
    off = 40 * math.sin(t * 1.2)
    S.line(d, [(900, 510), (900, 600 + off)], S.LINE, 4, kb)
    S.line(d, [(1020, 510), (1020, 700 - off)], S.LINE, 4, kb)
    S.box(d, (800, 600 + off, 990, 790 + off), S.ACCENT, None, 12, 0, kb)
    S.box(d, (995, 700 - off, 1045, 820 - off), (120, 118, 134), None, 8, 0, kb)
    S.pill(d, (1095, 850), "counterweight", 20, S.DIM, kb)
    S.text(d, (W // 2, 950), "Subscribe so you don't miss it", 40, S.TXT, "SemiBold", "mm", k=kin(T, 3.0))

SCENES = [("01_hook", s_hook, 12), ("02_cover", s_cover, 12),
          ("03_myth1", s_myth1, 12), ("04_always", s_always, 12), ("05_ring", s_ring, 12),
          ("06_beam", s_beam, 12), ("07_echo", s_echo, 12),
          ("08_myth2", s_myth2, 12), ("09_frames", s_frames, 12), ("10_net", s_net, 12), ("11_score", s_score, 12),
          ("12_power", s_power, 12), ("13_verdict2", s_verdict2, 12),
          ("14_wake", s_wake, 12), ("15_check", s_check, 12), ("16_reply", s_reply, 12),
          ("17_myth3", s_myth3, 12), ("18_pattern", s_pattern, 12), ("19_falsewake", s_falsewake, 12),
          ("20_tradeoff", s_tradeoff, 12), ("21_names", s_names, 12),
          ("22_mute", s_mute, 12), ("23_history", s_history, 12),
          ("24_score", s_scorecard, 12), ("25_recap", s_recap, 12), ("26_end", s_end, 8)]

NARRATION = {
 "01_hook": "Is your smart speaker listening to you right now? Here's the honest answer: yes. Its microphones are on, all the time. But here's the twist. It's listening for just one thing: its name. And it spots that name all by itself, without asking the cloud. So how does a little box pull that off?",
 "02_cover": "Let's test three things a lot of people believe. One: it only starts listening once you say its name. Two: it sends everything you say to the cloud. And three: it understands every word you say. True or false? Along the way, we'll look at its ears, its tiny brain, and the controls you have.",
 "03_myth1": "Myth number one. My speaker isn't listening at all, until I say its name. It sounds reasonable. After all, the light stays off. But think about it for a second. How could it ever hear its name, if it wasn't already listening?",
 "04_always": "So yes, the microphones really are on, all the time. There are usually several of them, often in a ring around the top. Sound arrives as a stream of numbers, often sixteen thousand of them every second, which is plenty for speech. And all of those numbers go to one place first: a chip inside the speaker itself.",
 "05_ring": "Here's the clever bit. The sound goes into a rolling buffer: a loop of memory that holds just the last few seconds. New sound is written into the next slot, and the oldest sound is written over, again and again. Nothing is kept, and nothing is sent, unless the wake word turns up. So, myth one? False. It's always listening, but only locally.",
 "06_beam": "Step two: the ears. Why several microphones? Because your voice reaches each one at a slightly different moment, just a tiny fraction of a millisecond apart. By shifting those signals so they line up, and then adding them, the speaker boosts sound from your direction and turns down sound from elsewhere. This is called beamforming.",
 "07_echo": "But here's a problem. What if the speaker is playing music, loudly, right next to its own microphones? Well, it knows exactly what it's playing. So it can predict how that sound will reach its microphones, and subtract it. That's called echo cancellation. Add some noise reduction for fans and traffic, and the wake word detector gets a much cleaner signal.",
 "08_myth2": "Myth number two. It sends everything you say to the cloud. This is the one that worries people most. To answer it, we need to see where the wake word is actually spotted. Not on a big server, far away. Right here, on the device, in a few steps.",
 "09_frames": "First, the sound is cut into short, overlapping slices, typically about ten milliseconds apart. For each slice, the chip works out how much energy there is at each pitch, from low to high. Stack those slices side by side, and you get a picture of the sound, called a spectrogram. Each word leaves its own pattern.",
 "10_net": "Next, a tiny neural network looks at the last second or so of that picture. It was trained on many thousands of recordings of the wake word, said by different people, in different rooms, and on lots of sounds that aren't the wake word. It's far smaller than the models behind chatbots. And its job is simple: give one number. How much does this sound like the wake word?",
 "11_score": "That number is updated many times a second. Most of the time it stays low. A word that's a bit similar might nudge it up, but not enough. When you really say the wake word, it jumps over a threshold, and the speaker wakes up. Many systems also want the score to stay high for a moment, so one random click can't set it off.",
 "12_power": "All of this runs day and night, so it has to sip power. Many devices, especially phones, split it into two stages. A tiny, low-power chip does the constant listening. When it thinks it might have heard the wake word, it wakes up the main processor, which runs a bigger, more careful check. A cheap first guess, then a second opinion.",
 "13_verdict2": "So what leaves your home while you're just chatting? By design, none of that audio. The rolling buffer, the spectrogram and the scores all stay inside the speaker. Your voice only starts going to the cloud after the wake word is detected. So myth two is false, by design. But don't relax just yet, because false alarms are real.",
 "14_wake": "Step four: what happens when it does hear its name? The light comes on, so you know it's really listening now. Then it starts streaming your voice to the cloud. And here's a neat detail. It often includes a moment of audio from just before, taken from the rolling buffer, so the start of what you said isn't cut off.",
 "15_check": "Some systems then check the wake word a second time, using much bigger computers in the cloud. If that check decides it was a false alarm, the request is dropped, and the speaker goes quiet again. That's one reason the light sometimes flicks on, and then quietly goes off, without saying a word.",
 "16_reply": "If it was real, the hard work begins. Speech recognition turns your voice into text. Language understanding works out what you want: a forecast, a timer, a song. The answer is found, turned back into speech, and sent home. This usually happens on big servers, in a second or two. Though some devices can now handle simple requests, like timers, by themselves.",
 "17_myth3": "Myth number three. It understands every word you say. After all, it answers questions, sets alarms and tells jokes. So surely that little box is following your whole conversation, right? Let's look at what the wake word detector actually knows.",
 "18_pattern": "Here's the truth. The wake word detector knows one sound pattern, and that's it. It doesn't know what words mean. It doesn't even know that other words exist. Every other sound just gets a low score. Think of it as a smoke alarm for one particular sound. The real understanding only happens after it wakes up.",
 "19_falsewake": "That's also why it can be fooled. A word that sounds a lot like its name, a voice on the TV, or a line in a song can push the score over the threshold. Then it wakes up by mistake, and a few seconds of audio may be sent. Researchers who played hours of TV shows to smart speakers found that accidental wake-ups really do happen.",
 "20_tradeoff": "So where should the threshold go? Set it low, and the speaker wakes up by mistake more often. Set it high, and it starts ignoring you, even when you really do say its name. Engineers call these false accepts and false rejects. Move the line, and one goes down while the other goes up. You can't get rid of both. You can only choose a balance.",
 "21_names": "This also explains why you can't call your speaker anything you like. Each wake word needs lots of recordings, its own trained model, and careful testing. So you usually get a short list to choose from. Good wake words have several syllables and unusual sounds, so they don't turn up by chance in everyday chat. So, myth three? False.",
 "22_mute": "Step six: your controls. On many speakers, the mute button doesn't just ask the software nicely. It cuts the microphones off in hardware, and a light shows that they're off. While it's muted, it can't hear its wake word, or anything else, until you switch it back on. It's worth checking how your own model works.",
 "23_history": "And when it does wake up, most assistants keep a record of what was sent. In the companion app, you can usually listen back to your requests, delete them, and on many, set them to delete automatically after a while. If you're curious, it's worth a look. You might even spot a false wake or two.",
 "24_score": "The scorecard. It only listens after its name? False. It's always listening, but only on the device. It sends everything to the cloud? False, by design. Your voice goes out only after the wake word, including the odd false alarm. It understands every word? False. The detector knows one sound. The understanding comes later.",
 "25_recap": "Let's recap! Several microphones are always on. Sound sits in a rolling buffer, just the last few seconds. Beamforming and echo cancellation clean it up. A tiny neural network on the device scores every moment for one sound. Only when it crosses the line does your voice go to the cloud. And on many speakers, mute really means mute.",
 "26_end": "Next episode: how does a lift stop itself from falling? Subscribe so you don't miss it!",
}
OUTPUT = "how_smart_speakers_hear_wake_words_ep45_narrated.mp4"

def render(name, fn, dur): S.render_to("ep45", name, fn, dur)

if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(S.preview("ep45", SCENES))
