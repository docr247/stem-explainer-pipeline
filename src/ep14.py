"""Tech 101, episode 14: How does a prosthetic hand read muscle signals? (EMG)  (chalk style, myth-buster format)

Tests three common beliefs about myoelectric hands: "it reads your mind", "the signal is the muscle's force",
and "every finger needs its own sensor", explaining surface EMG and how a controller turns it into movement.
All numbers are typical ranges; example values are labelled on screen.
"""
import math, sys
import numpy as np
import style
from style import clamp, ease, prog, grow, mix
from ep4 import A, lerp, write, sketch_box, node, dots, trace, cross, tick

S = style.get("chalk")
W, H, FPS = S.W, S.H, S.FPS
VOICE, SPEED, LANG = S.VOICE, S.SPEED, S.LANG

SIG = S.HILITE      # the EMG signal is always chalk-yellow
MUS = S.BAD         # muscle: chalk-pink
NRV = S.ACCENT      # nerves and the brain: chalk-blue
HND = S.GOOD        # the prosthetic hand: chalk-green
NOI = S.EXTRA       # noise and hum: violet


# ======================================================================= signals (deterministic)
_rng = np.random.default_rng(14)
def _band(n, seed):
    r = np.random.default_rng(seed).normal(size=n + 40)
    lo = np.convolve(r, np.ones(3) / 3, "same")             # take off the very top
    hi = np.convolve(lo, np.ones(17) / 17, "same")          # slow part
    y = (lo - hi)[20:20 + n]
    return y / np.max(np.abs(y))
RAW = _band(1200, 14)


def burst_env(u, centres=(0.3, 0.72), width=0.13, heights=(0.9, 0.55)):
    """A smooth envelope with bursts of activity (contractions) at the given positions."""
    v = 0.04
    for c, h in zip(centres, heights):
        v += h * math.exp(-((u - c) / width) ** 4)
    return min(1.0, v)


def chalk(d, pts, col=None, k=1.0, width=5, st=S):
    if k <= 0.01: return
    st.line(d, grow([tuple(p) for p in pts], clamp(k)), col, width)


def chalk_arrow(d, a, b, col=None, k=1.0, width=5, st=S):
    if k <= 0.03: return
    st.arrow(d, a, lerp(a, b, clamp(k)), col, width)


def plot(d, x0, ym, w, amp, vals, k, col, width=4, st=S):
    """Plot a list of values (about -1..1) across w pixels, centred on ym; k reveals it left to right."""
    if k <= 0.01: return
    n = len(vals)
    m = max(2, int(n * clamp(k)))
    pts = [(x0 + w * i / (n - 1), ym - amp * vals[i]) for i in range(m)]
    st.line(d, pts, col, width)


def emg_vals(n=300, env=burst_env, seed=0, src=RAW):
    off = (seed * 97) % (len(src) - n)
    return [src[off + i] * env(i / (n - 1)) for i in range(n)]


def axes(d, x0, y0, w, h, k, label=None, st=S, mid=False):
    """Simple chalk axes: y axis on the left, x axis along the bottom (or the middle)."""
    yb = y0 + h / 2 if mid else y0 + h
    chalk(d, [(x0, y0), (x0, y0 + h)], st.DIM, k, 3, st)
    chalk(d, [(x0, yb), (x0 + w, yb)], st.DIM, k, 3, st)
    if label: write(d, (x0 + 12, y0 - 4), label, 26, st.DIM, k, "Regular", "lb", st=st)


# ======================================================================= drawings
def hand(d, cx, cy, s, col, k, close=0.0, st=S):
    """A generic jointed prosthetic hand, palm at (cx, cy), fingers pointing right. close: 0 open .. 1 fist."""
    if k <= 0.01: return
    pw, ph = 70 * s, 92 * s
    sketch_box(d, (cx - pw, cy - ph, cx + pw, cy + ph), col, k, int(22 * s), 4, st=st)
    d.ellipse([cx - 16 * s, cy - 16 * s, cx + 16 * s, cy + 16 * s], fill=st.fade(st.DIM, k))
    lens = (100, 112, 106, 88)
    for i, L in enumerate(lens):
        y = cy - ph + 22 * s + i * (2 * ph - 44 * s) / 3
        L = L * s
        a1 = math.radians(78 * close)            # knuckle bend
        a2 = math.radians(150 * close)           # second joint bends further
        p0 = (cx + pw - 4, y)
        p1 = (p0[0] + L * 0.55 * math.cos(a1), p0[1] + L * 0.55 * math.sin(a1))
        p2 = (p1[0] + L * 0.45 * math.cos(a2), p1[1] + L * 0.45 * math.sin(a2))
        chalk(d, [p0, p1, p2], col, k, max(6, int(20 * s)), st)
        for p in (p0, p1):
            d.ellipse([p[0] - 6 * s, p[1] - 6 * s, p[0] + 6 * s, p[1] + 6 * s], fill=st.fade(st.BG, k))
    # thumb from the top of the palm
    at = math.radians(-60 + 70 * close)
    t0 = (cx + 20 * s, cy - ph + 6)
    t1 = (t0[0] + 60 * s * math.cos(at), t0[1] + 60 * s * math.sin(at))
    t2 = (t1[0] + 46 * s * math.cos(at + math.radians(35 * close + 10)), t1[1] + 46 * s * math.sin(at + math.radians(35 * close + 10)))
    chalk(d, [t0, t1, t2], col, k, max(6, int(20 * s)), st)


def residual(d, x0, xs, cy, k, s=1.0, st=S, electrodes=True, el_k=1.0, top_col=None, bot_col=None):
    """A forearm (elbow at x0) ending in a socket from xs to xs+300*s. Returns the wrist point."""
    if k <= 0.01: return (xs + 300 * s, cy)
    hw0, hw1 = 105 * s, 80 * s
    end = xs + 200 * s
    chalk(d, [(x0, cy - hw0), (end, cy - hw1)], st.LINE, k, 5, st)
    chalk(d, [(x0, cy + hw0), (end, cy + hw1)], st.LINE, k, 5, st)
    arc = [(end + 40 * s * math.cos(a), cy + hw1 * math.sin(a)) for a in [-math.pi / 2 + i * math.pi / 12 for i in range(13)]]
    chalk(d, arc, st.LINE, k, 5, st)
    # the socket (shell around the end of the limb)
    kk = clamp((k - 0.3) / 0.7)
    sx0, sx1 = xs, xs + 300 * s
    shell = [(sx0, cy - hw1 - 34 * s), (sx1 - 40 * s, cy - hw1 - 30 * s), (sx1, cy - 30 * s), (sx1, cy + 30 * s),
             (sx1 - 40 * s, cy + hw1 + 30 * s), (sx0, cy + hw1 + 34 * s)]
    chalk(d, shell, st.DIM, kk, 4, st)
    if electrodes:
        for (ex, ey, c) in ((xs + 110 * s, cy - hw1 - 8 * s, top_col or SIG), (xs + 110 * s, cy + hw1 + 8 * s, bot_col or SIG)):
            electrode(d, ex, ey, c, kk * el_k, s, st)
    return (sx1, cy)


def electrode(d, x, y, col, k, s=1.0, st=S):
    if k <= 0.01: return
    d.rounded_rectangle([x - 34 * s, y - 13 * s, x + 34 * s, y + 13 * s], int(8 * s), fill=st.fade(st.PANEL, k))
    st.line(d, st._rr_points((x - 34 * s, y - 13 * s, x + 34 * s, y + 13 * s), 8 * s) + [(x + 26 * s, y - 13 * s)], col, 3, k)
    for dx in (-14, 14):
        d.ellipse([x + dx * s - 6 * s, y - 6 * s, x + dx * s + 6 * s, y + 6 * s], fill=st.fade(col, k))


def head(d, cx, cy, s, col, k, st=S):
    """A side-on head with a squiggly brain inside (generic)."""
    if k <= 0.01: return
    pts = [(cx + 110 * s * math.cos(a), cy + 120 * s * math.sin(a)) for a in [math.radians(v) for v in range(150, 400, 12)]]
    pts += [(cx + 70 * s, cy + 150 * s), (cx + 20 * s, cy + 210 * s)]
    chalk(d, pts, st.LINE, k, 5, st)
    chalk(d, [(cx - 95 * s, cy + 60 * s), (cx - 70 * s, cy + 210 * s)], st.LINE, k, 5, st)
    br = []
    for i in range(40):
        a = math.pi + i / 39 * math.pi
        r = 70 * s + 9 * s * math.sin(i * 1.7)
        br.append((cx - 5 * s + r * math.cos(a) * 1.1, cy - 5 * s + r * math.sin(a) * 0.9))
    chalk(d, br, col, k, 4, st)
    chalk(d, [(cx - 80 * s, cy - 2 * s), (cx + 70 * s, cy - 2 * s)], col, k, 4, st)
    for i in range(3):
        x = cx - 50 * s + i * 45 * s
        chalk(d, [(x, cy - 50 * s), (x + 12 * s, cy - 25 * s), (x - 6 * s, cy - 8 * s)], col, k, 3, st)


def verdict(d, c, txt, col, k, size=96, st=S):
    """A big verdict stamp that lands with a small bounce."""
    if k <= 0.01: return
    sc = 1 + 0.35 * (1 - ease(k))
    sz = int(size * sc)
    tw = st.textlen(d, txt, sz, "Bold")
    x, y = c
    box = (x - tw / 2 - 50 * sc, y - sz * 0.75, x + tw / 2 + 50 * sc, y + sz * 0.75)
    d.rounded_rectangle(box, 20, fill=st.fade(st.PANEL, k))
    st.line(d, st._rr_points(box, 20) + [st._rr_points(box, 20)[0]], col, 8, k)
    inner = (box[0] + 14, box[1] + 14, box[2] - 14, box[3] - 14)
    st.line(d, st._rr_points(inner, 12) + [st._rr_points(inner, 12)[0]], col, 3, k)
    st.text(d, (x, y + 4), txt, sz, col, "Bold", "mm", k=k)


def myth_card(d, xy, n, s, k, st=S):
    sketch_box(d, xy, S.LINE, k)
    x0, y0, x1, y1 = xy
    write(d, (x0 + 30, y0 + 44), f"MYTH {n}", 30, S.HILITE, (k - 0.2) / 0.8, "Bold", "lm")
    write(d, (x0 + 30, y0 + 100), s, 40, S.TXT, (k - 0.4) / 0.6, "Bold", "lm")


def cross_section(d, cx, cy, rx, ry, k, flex_k=0.0, ext_k=0.0, st=S):
    """Forearm cross-section: two bones, extensors on top, flexors underneath (palm side)."""
    if k <= 0.01: return
    if ext_k > 0.01:
        d.chord([cx - rx * 0.86, cy - ry * 0.86, cx + rx * 0.86, cy + ry * 0.86], 200, 340, fill=st.fade(mix(st.BG, MUS, 0.5), ext_k))
    if flex_k > 0.01:
        d.chord([cx - rx * 0.86, cy - ry * 0.86, cx + rx * 0.86, cy + ry * 0.86], 20, 160, fill=st.fade(mix(st.BG, MUS, 0.75), flex_k))
    n = 40
    chalk(d, [(cx + rx * math.cos(2 * math.pi * i / n), cy + ry * math.sin(2 * math.pi * i / n)) for i in range(n + 1)], st.LINE, k, 5, st)
    for bx in (-0.35, 0.38):
        st.circle(d, (cx + rx * bx, cy), ry * 0.16, st.fade(st.LINE, 0.35 * k), st.LINE, 3, k)


def ring_points(cx, cy, rx, ry, n=8, start=-90):
    return [(cx + rx * math.cos(math.radians(start + 360 * i / n)), cy + ry * math.sin(math.radians(start + 360 * i / n))) for i in range(n)]


def cup(d, cx, cy, s, col, k, st=S):
    chalk(d, [(cx - 50 * s, cy - 70 * s), (cx - 40 * s, cy + 70 * s), (cx + 40 * s, cy + 70 * s), (cx + 50 * s, cy - 70 * s)], col, k, 5, st)
    n = 16
    chalk(d, [(cx + 50 * s * math.cos(2 * math.pi * i / n), cy - 70 * s + 12 * s * math.sin(2 * math.pi * i / n)) for i in range(n + 1)], col, k, 4, st)


def spike_train(n, period, phase, jitter_seed, shape=(0, 0.5, 1.0, -0.8, -0.3, 0)):
    """A row of identical biphasic motor-unit spikes."""
    r = np.random.default_rng(jitter_seed)
    out = [0.0] * n
    p = phase
    while p < n - len(shape):
        for j, v in enumerate(shape): out[int(p) + j] += v
        p += period * (0.85 + 0.3 * r.random())
    return out


# ======================================================================= chapter 0
def s_hook(d, t, dur):
    S.chrome(d, "", "", "The hand opens and closes when its wearer wants it to. No buttons. So how does it know?", t, dur)
    k = A(t, dur, 0.0, 0.1)
    wrist = residual(d, 160, 620, 560, k, 1.0, electrodes=True, el_k=A(t, dur, 0.5, 0.58))
    u = t / dur
    close = 0.0 if u < 0.2 else ease(clamp((u - 0.2) / 0.12)) if u < 0.6 else 1 - ease(clamp((u - 0.6) / 0.1)) if u < 0.75 else ease(clamp((u - 0.82) / 0.1))
    hand(d, wrist[0] + 80, 560, 1.0, HND, A(t, dur, 0.04, 0.14), close)
    cup(d, wrist[0] + 300, 590, 1.0, S.DIM, A(t, dur, 0.06, 0.14))
    write(d, (W // 2, 230), "How does it know?", 72, S.TXT, A(t, dur, 0.28, 0.4), "Bold", "mm")
    S.pill(d, (1580, 820), "no button to press", 30, S.HILITE, A(t, dur, 0.42, 0.5))
    if u > 0.5:
        write(d, (730, 360), "sensors in here", 30, SIG, A(t, dur, 0.52, 0.6), "Bold", "mm")
        chalk_arrow(d, (730, 380), (730, 445), SIG, A(t, dur, 0.55, 0.62), 4)


def s_cover(d, t, dur):
    S.chrome(d, "", "Three myths, tested", "One: it reads your mind. Two: the signal is the muscle's force. Three: every finger needs its own sensor.", t, dur)
    myths = ["It reads your mind", "The signal is the muscle's force", "Every finger needs its own sensor"]
    for i, m in enumerate(myths):
        kk = A(t, dur, 0.06 + i * 0.14, 0.16 + i * 0.14)
        y = 270 + i * 190
        myth_card(d, (300, y, 1380, y + 160), i + 1, m, kk)
        write(d, (1520, y + 82), "true or false?", 34, S.DIM, A(t, dur, 0.55 + i * 0.06, 0.62 + i * 0.06), "Regular", "mm")
    write(d, (W // 2, 860), "plus: what the sensors really pick up, and how it becomes movement", 30, S.ACCENT, A(t, dur, 0.75, 0.88), "Regular", "mm")


# ======================================================================= chapter 1: myth 1
def s_m1_claim(d, t, dur):
    S.chrome(d, "STEP 1 · MYTH 1", "“It reads your mind”", "The wearer thinks 'close', and the hand closes. But the electrodes never touch the brain.", t, dur)
    k = A(t, dur, 0.0, 0.1)
    head(d, 330, 470, 1.15, NRV, k)
    write(d, (330, 330), "close!", 40, NRV, A(t, dur, 0.1, 0.18), "Bold", "mm")
    # a dashed "thought beam" straight to the hand, with a question mark
    kb = A(t, dur, 0.16, 0.36)
    for i in range(10):
        a = lerp((520, 470), (1330, 470), i / 10); b = lerp((520, 470), (1330, 470), i / 10 + 0.06)
        if kb > i / 10: chalk(d, [a, b], NRV, 1, 4)
    hand(d, 1450, 470, 1.0, HND, A(t, dur, 0.06, 0.16), ease(clamp((t / dur - 0.34) / 0.1)))
    write(d, (925, 420), "?", 110, S.HILITE, A(t, dur, 0.36, 0.44), "Bold", "mm")
    kc = A(t, dur, 0.55, 0.65)
    sketch_box(d, (560, 700, 1360, 840), S.HILITE, kc)
    write(d, (960, 745), "the electrodes sit on the skin,", 36, S.TXT, (kc - 0.3) / 0.7, "Bold", "mm")
    write(d, (960, 800), "inside the socket", 36, S.HILITE, (kc - 0.5) / 0.5, "Bold", "mm")


def s_path(d, t, dur):
    S.chrome(d, "STEP 1 · MYTH 1", "Follow one command", "Brain, spinal cord, motor neuron, nerve, muscle. Each pulse is an all-or-nothing spike.", t, dur)
    xs = [220, 640, 1060, 1500]
    labels = [("brain", "motor areas"), ("spinal cord", "motor neurons"), ("nerve", "long fibres"), ("muscle", "fibres contract")]
    cols = [NRV, NRV, NRV, MUS]
    for i, (x, (a, b), c) in enumerate(zip(xs, labels, cols)):
        kk = A(t, dur, 0.04 + i * 0.12, 0.14 + i * 0.12)
        node(d, (x - 170, 330, x + 170, 490), a, c, kk, b, 40)
        if i < 3:
            chalk_arrow(d, (x + 180, 410), (xs[i + 1] - 180, 410), S.DIM, A(t, dur, 0.12 + i * 0.12, 0.2 + i * 0.12), 5)
    # a travelling spike along the chain
    if t / dur > 0.5:
        u = ((t / dur - 0.5) * 2.2) % 1.0
        x = xs[0] + (xs[3] - xs[0]) * u
        d.ellipse([x - 12, 398, x + 12, 422], fill=S.HILITE)
    # one action potential: all or nothing
    ka = A(t, dur, 0.6, 0.72)
    axes(d, 640, 590, 640, 220, ka, "voltage")
    spike = lambda u: 0.12 + (0.85 * math.exp(-((u - 0.45) / 0.04) ** 2)) - (0.1 * math.exp(-((u - 0.55) / 0.06) ** 2))
    trace(d, 640, 590, 640, 220, spike, A(t, dur, 0.64, 0.8), S.HILITE, 5)
    write(d, (1310, 640), "action potential", 34, S.HILITE, A(t, dur, 0.74, 0.82), "Bold", "la")
    write(d, (1310, 690), "all or nothing", 30, S.DIM, A(t, dur, 0.78, 0.86), "Regular", "la")
    S.pill(d, (500, 700), "illustration", 24, S.DIM, A(t, dur, 0.7, 0.76))


def s_motorunit(d, t, dur):
    S.chrome(d, "STEP 1 · MYTH 1", "The motor unit", "One motor neuron plus every muscle fibre it connects to. When it fires, they all fire.", t, dur)
    k = A(t, dur, 0.0, 0.1)
    # the neuron cell body and its axon
    S.circle(d, (220, 520), 46, S.PANEL, NRV, 5, k)
    write(d, (220, 620), "motor neuron", 32, NRV, k, "Bold", "mm")
    chalk(d, [(266, 520), (760, 520)], NRV, A(t, dur, 0.05, 0.16), 6)
    # branches to 5 fibres
    ys = [330, 425, 520, 615, 710]
    fire = (t / dur > 0.4) and ((t * 1.3) % 1.0 < 0.35)
    for i, y in enumerate(ys):
        kb = A(t, dur, 0.14 + i * 0.03, 0.24 + i * 0.03)
        chalk(d, [(760, 520), (900, y)], NRV, kb, 4)
        kf = A(t, dur, 0.2 + i * 0.03, 0.3 + i * 0.03)
        fib = (900, y - 26, 1500, y + 26)
        fillc = MUS if fire else mix(S.BG, MUS, 0.35)
        if kf > 0.01:
            d.rounded_rectangle(fib, 24, fill=S.fade(fillc, kf))
            S.line(d, S._rr_points(fib, 24) + [S._rr_points(fib, 24)[0]], MUS, 3, kf)
        d.ellipse([892, y - 8, 908, y + 8], fill=S.fade(NRV, kb))
        if fire:
            # the electrical wave running along the fibre
            u = (t * 1.3) % 1.0 / 0.35
            x = 900 + 600 * u
            chalk(d, [(x - 30, y), (x - 10, y - 18), (x + 10, y + 18), (x + 30, y)], S.HILITE, 1, 4)
    write(d, (1200, 790), "muscle fibres", 32, MUS, A(t, dur, 0.3, 0.38), "Bold", "mm")
    kn = A(t, dur, 0.55, 0.65)
    sketch_box(d, (1560, 330, 1850, 720), S.LINE, kn)
    write(d, (1705, 380), "fibres per unit", 28, S.TXT, kn, "Bold", "mm")
    write(d, (1705, 470), "fine control:", 28, S.DIM, (kn - 0.2) / 0.8, "Regular", "mm")
    write(d, (1705, 515), "a few", 40, S.HILITE, (kn - 0.3) / 0.7, "Bold", "mm")
    write(d, (1705, 600), "big muscles:", 28, S.DIM, (kn - 0.4) / 0.6, "Regular", "mm")
    write(d, (1705, 645), "hundreds+", 40, S.HILITE, (kn - 0.5) / 0.5, "Bold", "mm")


def s_residual(d, t, dur):
    S.chrome(d, "STEP 1 · MYTH 1", "The muscles are still there", "After a below-elbow amputation, forearm muscles that moved the fingers often remain. Electrodes pick up their activity: EMG.", t, dur)
    k = A(t, dur, 0.0, 0.1)
    act = 0.5 + 0.5 * math.sin(t * 3)
    # muscle bellies inside the forearm
    km = A(t, dur, 0.1, 0.2)
    for (y0, y1) in ((440, 500), (560, 620)):
        d.ellipse([260, y0, 820, y1], fill=S.fade(mix(S.BG, MUS, 0.4 + 0.4 * act * (t / dur > 0.4)), km))
    wrist = residual(d, 160, 620, 530, k, 1.0, el_k=A(t, dur, 0.3, 0.4))
    hand(d, wrist[0] + 80, 530, 1.0, HND, A(t, dur, 0.04, 0.14), 0.25 + 0.5 * act * (t / dur > 0.4))
    write(d, (540, 345), "forearm muscles", 32, MUS, A(t, dur, 0.14, 0.22), "Bold", "mm")
    # the nerve still reaches them
    kn = A(t, dur, 0.2, 0.3)
    chalk(d, [(60, 530), (200, 525), (320, 535), (480, 530)], NRV, kn, 4)
    write(d, (110, 495), "nerve", 28, NRV, kn, "Bold", "mm")
    # EMG trace coming out of the electrode
    ke = A(t, dur, 0.45, 0.55)
    write(d, (1430, 300), "electrodes record:", 32, S.TXT, ke, "Bold", "mm")
    plot(d, 1220, 380, 420, 50, emg_vals(200, seed=1), A(t, dur, 0.48, 0.7), SIG, 3)
    kw = A(t, dur, 0.68, 0.78)
    sketch_box(d, (1180, 700, 1700, 850), SIG, kw)
    write(d, (1440, 745), "EMG", 52, SIG, (kw - 0.2) / 0.8, "Bold", "mm")
    write(d, (1440, 805), "electro-myo-graphy", 30, S.DIM, (kw - 0.4) / 0.6, "Regular", "mm")


def s_m1_verdict(d, t, dur):
    S.chrome(d, "STEP 1 · MYTH 1", "Verdict", "A myoelectric hand listens to muscles, not the brain. Reading the brain directly is a brain-computer interface.", t, dur)
    write(d, (W // 2, 290), "“It reads your mind”", 54, S.TXT, A(t, dur, 0.02, 0.12), "Bold", "mm")
    verdict(d, (W // 2, 440), "FALSE", S.BAD, A(t, dur, 0.12, 0.22))
    kk = A(t, dur, 0.3, 0.42)
    node(d, (300, 610, 860, 780), "this hand", HND, kk, "listens to forearm muscles", 40)
    node(d, (1060, 610, 1620, 780), "brain-computer interface", NRV, A(t, dur, 0.55, 0.67), "reads the brain itself", 38)
    S.pill(d, (1340, 830), "next episode", 26, S.HILITE, A(t, dur, 0.7, 0.76))


# ======================================================================= chapter 2: the signal
def s_sum(d, t, dur):
    S.chrome(d, "STEP 2 · THE SIGNAL", "Many units, one messy sum", "Dozens of motor units fire at their own rhythms. The electrode sees their sum: the interference pattern.", t, dur)
    n = 260
    rows = [spike_train(n, 38, 5, 1), spike_train(n, 29, 14, 2), spike_train(n, 47, 22, 3)]
    cols = [NRV, S.GOOD, S.EXTRA]
    for i, (r, c) in enumerate(zip(rows, cols)):
        kk = A(t, dur, 0.04 + i * 0.1, 0.18 + i * 0.1)
        y = 300 + i * 120
        write(d, (380, y), f"unit {i + 1}", 30, c, kk, "Bold", "rm")
        plot(d, 420, y, 1100, 45, r, kk, c, 3)
    write(d, (380, 650), "+ dozens more", 28, S.DIM, A(t, dur, 0.38, 0.46), "Regular", "rm")
    ks = A(t, dur, 0.5, 0.72)
    chalk(d, [(420, 690), (1520, 690)], S.DIM, A(t, dur, 0.46, 0.5), 2)
    write(d, (380, 780), "electrode", 30, SIG, ks, "Bold", "rm")
    plot(d, 420, 780, 1100, 85, emg_vals(400, env=lambda u: 0.75, seed=3), ks, SIG, 3)
    write(d, (1700, 780), "interference", 30, SIG, A(t, dur, 0.72, 0.8), "Bold", "mm")
    write(d, (1700, 820), "pattern", 30, SIG, A(t, dur, 0.74, 0.82), "Bold", "mm")
    S.pill(d, (1700, 330), "illustration", 24, S.DIM, A(t, dur, 0.2, 0.26))


def s_tiny(d, t, dur):
    S.chrome(d, "STEP 2 · THE SIGNAL", "A whisper of a signal", "Surface EMG: typically a few microvolts to a few millivolts, mostly between about 20 and 500 Hz.", t, dur)
    k = A(t, dur, 0.02, 0.12)
    # bar comparison (not to scale, the EMG bar would be invisible)
    base = 820
    d.rectangle([300, base - 390 * k, 460, base], fill=S.fade(S.LINE, 0.5 * k))
    write(d, (380, base - 420 * k), "1.5 V", 40, S.TXT, k, "Bold", "mm")
    write(d, (380, base + 36), "AA battery", 30, S.DIM, k, "Regular", "mm")
    ke = A(t, dur, 0.14, 0.22)
    d.rectangle([600, base - 6 * ke, 760, base], fill=S.fade(SIG, ke))
    write(d, (680, base - 50), "microvolts to mV", 34, SIG, ke, "Bold", "mm")
    write(d, (680, base + 36), "surface EMG", 30, S.DIM, ke, "Regular", "mm")
    write(d, (530, 300), "hundreds to thousands of times smaller", 34, S.HILITE, A(t, dur, 0.22, 0.32), "Bold", "mm")
    S.pill(d, (680, 690), "not to scale", 24, S.DIM, A(t, dur, 0.3, 0.36))
    # frequency band
    kf = A(t, dur, 0.45, 0.55)
    x0, y0, w, h = 1040, 360, 760, 330
    axes(d, x0, y0, w, h, kf, "energy")
    def spec(u):
        y = (u / 0.17) ** 1.5
        return 0.05 + 0.82 * y * math.exp(1 - y)
    trace(d, x0, y0, w, h, spec, A(t, dur, 0.5, 0.68), SIG, 5)
    for hz, lab in ((20, "20"), (500, "500")):
        x = x0 + w * hz / 600
        chalk(d, [(x, y0 + h), (x, y0 + h + 18)], S.DIM, kf, 3)
        write(d, (x, y0 + h + 44), lab, 28, S.DIM, kf, "Bold", "mm")
    write(d, (x0 + w, y0 + h + 44), "Hz", 28, S.DIM, kf, "Bold", "rm")
    write(d, (x0 + w / 2, 800), "so: sample fast, often 1,000+ times a second", 30, S.TXT, A(t, dur, 0.72, 0.84), "Bold", "mm")
    S.pill(d, (x0 + w - 120, 330), "typical shape", 24, S.DIM, A(t, dur, 0.6, 0.66))


def s_noise(d, t, dur):
    S.chrome(d, "STEP 2 · THE SIGNAL", "Drowned in hum", "Mains wiring induces a 50 or 60 Hz hum that can dwarf the signal. Movement and sweat add slow wobbles.", t, dur)
    n = 320
    e = emg_vals(n, env=lambda u: 0.2, seed=5)
    hum = [0.6 * math.sin(2 * math.pi * i / 26) for i in range(n)]
    drift = [0.25 * math.sin(2 * math.pi * i / n * 1.3 + 0.5) for i in range(n)]
    rows = [("muscle signal", e, SIG), ("+ mains hum", hum, NOI), ("+ movement", drift, S.BLUE)]
    for i, (lab, v, c) in enumerate(rows):
        kk = A(t, dur, 0.04 + i * 0.12, 0.16 + i * 0.12)
        y = 320 + i * 125
        write(d, (400, y), lab, 30, c, kk, "Bold", "rm")
        plot(d, 440, y, 900, 55, v, kk, c, 3)
    km = A(t, dur, 0.45, 0.62)
    chalk(d, [(440, 680), (1340, 680)], S.DIM, A(t, dur, 0.42, 0.46), 2)
    write(d, (400, 770), "what you get", 30, S.TXT, km, "Bold", "rm")
    plot(d, 440, 770, 900, 50, [a + b + c for a, b, c in zip(e, hum, drift)], km, S.TXT, 3)
    # the body as an antenna
    ka = A(t, dur, 0.2, 0.3)
    cx, cy = 1620, 470
    for i in range(3):
        r = 50 + i * 45 + 10 * math.sin(t * 3 + i)
        arc = [(cx + r * math.cos(a), cy + r * math.sin(a)) for a in [math.radians(v) for v in range(-60, 61, 10)]]
        chalk(d, arc, NOI, ka, 4)
    write(d, (cx - 30, cy), "~", 80, NOI, ka, "Bold", "mm")
    write(d, (cx + 20, 650), "your body", 30, S.TXT, A(t, dur, 0.26, 0.34), "Bold", "mm")
    write(d, (cx + 20, 690), "acts like an antenna", 30, S.DIM, A(t, dur, 0.28, 0.36), "Regular", "mm")


def s_diff(d, t, dur):
    S.chrome(d, "STEP 2 · THE SIGNAL", "Subtract the noise", "Two electrodes along the muscle and a reference. The hum is common to both and largely cancels.", t, dur)
    k = A(t, dur, 0.0, 0.1)
    # the muscle seen from above, electrodes along it
    d.ellipse([120, 420, 760, 560], fill=S.fade(mix(S.BG, MUS, 0.45), k))
    write(d, (440, 600), "muscle", 30, MUS, k, "Bold", "mm")
    ke = A(t, dur, 0.08, 0.16)
    electrode(d, 330, 490, SIG, ke, 1.1); write(d, (330, 450), "A", 30, SIG, ke, "Bold", "mm")
    electrode(d, 550, 490, SIG, ke, 1.1); write(d, (550, 450), "B", 30, SIG, ke, "Bold", "mm")
    kr = A(t, dur, 0.18, 0.26)
    electrode(d, 440, 760, S.DIM, kr, 1.1)
    write(d, (440, 820), "reference (often over bone)", 28, S.DIM, kr, "Regular", "mm")
    # the differential amplifier: a triangle with + and -
    ka = A(t, dur, 0.28, 0.38)
    tri = [(1000, 330), (1000, 650), (1250, 490), (1000, 330)]
    chalk(d, tri, S.LINE, ka, 5)
    write(d, (1030, 410), "+", 44, S.TXT, ka, "Bold", "mm")
    write(d, (1030, 570), "−", 44, S.TXT, ka, "Bold", "mm")
    chalk(d, [(330, 470), (330, 380), (860, 380), (860, 410), (1000, 410)], SIG, A(t, dur, 0.3, 0.42), 4)
    chalk(d, [(550, 510), (550, 600), (860, 600), (860, 570), (1000, 570)], SIG, A(t, dur, 0.32, 0.44), 4)
    write(d, (1125, 700), "amplifies A − B", 30, S.TXT, A(t, dur, 0.4, 0.48), "Bold", "mm")
    # small plots: A has hum + signal, B has hum + different signal, output: just signal, bigger
    n = 160
    hum = [0.55 * math.sin(2 * math.pi * i / 20) for i in range(n)]
    ea = emg_vals(n, env=lambda u: 0.3, seed=7)
    kp = A(t, dur, 0.46, 0.6)
    plot(d, 640, 300, 300, 28, [h + e for h, e in zip(hum, ea)], kp, NOI, 2)
    write(d, (790, 260), "A and B: hum + signal", 26, NOI, kp, "Regular", "mm")
    ko = A(t, dur, 0.6, 0.76)
    chalk_arrow(d, (1250, 490), (1340, 490), S.LINE, ko, 5)
    plot(d, 1360, 490, 440, 110, emg_vals(220, env=lambda u: 0.9, seed=8), ko, SIG, 3)
    write(d, (1580, 340), "hum gone, signal boosted", 30, SIG, A(t, dur, 0.7, 0.8), "Bold", "mm")
    write(d, (1580, 660), "gain: often ×1,000 or more", 30, S.TXT, A(t, dur, 0.76, 0.86), "Bold", "mm")


# ======================================================================= chapter 3: myth 2
def s_m2_claim(d, t, dur):
    S.chrome(d, "STEP 3 · MYTH 2", "“The signal is the muscle's force”", "Squeeze harder and the signal grows. So is EMG a force sensor? Let's clean the signal up and see.", t, dur)
    u = t / dur
    eff = 0.3 + 0.6 * (0.5 + 0.5 * math.sin(t * 1.6)) if u > 0.2 else 0.3
    k = A(t, dur, 0.0, 0.1)
    # a muscle pulling a spring scale
    d.ellipse([200, 420 - 40 * eff, 700, 580 + 40 * eff], fill=S.fade(mix(S.BG, MUS, 0.3 + 0.5 * eff), k))
    write(d, (450, 500), "muscle", 34, S.TXT, k, "Bold", "mm")
    chalk(d, [(700, 500), (780, 500)], S.LINE, k, 5)
    coil = [(780 + i * 12, 500 + (20 if i % 2 else -20)) for i in range(int(14 - 6 * eff))]
    chalk(d, coil, S.LINE, k, 4)
    write(d, (880, 420), "force", 32, S.TXT, k, "Bold", "mm")
    # the EMG bar and the force bar
    kb = A(t, dur, 0.15, 0.25)
    for i, (lab, c, v) in enumerate((("EMG", SIG, eff), ("force", S.LINE, eff))):
        x = 1200 + i * 250
        d.rectangle([x, 760 - 380 * v * kb, x + 140, 760], fill=S.fade(c, 0.7 * kb))
        write(d, (x + 70, 800), lab, 34, c, kb, "Bold", "mm")
    write(d, (1395, 320), "same thing?", 50, S.HILITE, A(t, dur, 0.4, 0.5), "Bold", "mm")
    S.pill(d, (1395, 860), "illustration", 24, S.DIM, A(t, dur, 0.3, 0.36))


def s_chain(d, t, dur):
    S.chrome(d, "STEP 3 · MYTH 2", "Filter, rectify, smooth", "Band-pass about 20–450 Hz, flip negatives positive, then smooth. What's left is the envelope.", t, dur)
    n = 220
    raw = emg_vals(n, seed=11)
    rect = [abs(v) for v in raw]
    win = 15
    smooth = [sum(rect[max(0, i - win):i + win + 1]) / len(rect[max(0, i - win):i + win + 1]) for i in range(n)]
    smax = max(smooth)
    env = [2.2 * v / smax * 0.45 for v in smooth]
    stages = [("1  band-pass", raw, "keep ~20–450 Hz", True), ("2  rectify", rect, "negatives flipped", False),
              ("3  smooth", env, "moving average", False)]
    for i, (lab, v, sub, mid) in enumerate(stages):
        kk = A(t, dur, 0.06 + i * 0.22, 0.2 + i * 0.22)
        x = 130 + i * 590
        sketch_box(d, (x, 280, x + 540, 700), SIG if i == 2 else S.LINE, kk)
        write(d, (x + 30, 325), lab, 36, S.TXT, kk, "Bold", "lm")
        write(d, (x + 30, 370), sub, 28, S.DIM, (kk - 0.3) / 0.7, "Regular", "lm")
        if mid:
            chalk(d, [(x + 30, 560), (x + 510, 560)], S.DIM, kk, 2)
            plot(d, x + 30, 560, 480, 100, v, (kk - 0.3) / 0.7, SIG, 3)
        else:
            chalk(d, [(x + 30, 660), (x + 510, 660)], S.DIM, kk, 2)
            plot(d, x + 30, 660, 480, 200, v, (kk - 0.3) / 0.7, SIG, 3 if i == 1 else 6)
        if i < 2: chalk_arrow(d, (x + 545, 490), (x + 585, 490), S.LINE, A(t, dur, 0.2 + i * 0.22, 0.26 + i * 0.22), 5)
    write(d, (1600, 760), "the envelope", 40, SIG, A(t, dur, 0.78, 0.86), "Bold", "mm")
    write(d, (650, 760), "mains hum: handled by the differential amp, sometimes a notch filter", 28, S.DIM, A(t, dur, 0.3, 0.4), "Regular", "mm")


def s_grade(d, t, dur):
    S.chrome(d, "STEP 3 · MYTH 2", "How muscles grade effort", "More effort: more motor units join in (small ones first), and each fires faster.", t, dur)
    levels = [("light", 2, 0.25), ("medium", 4, 0.55), ("hard", 6, 0.9)]
    for i, (lab, nu, envv) in enumerate(levels):
        kk = A(t, dur, 0.06 + i * 0.18, 0.18 + i * 0.18)
        x = 140 + i * 560
        sketch_box(d, (x, 270, x + 500, 800), S.LINE, kk)
        write(d, (x + 250, 315), lab, 40, S.TXT, kk, "Bold", "mm")
        # motor units: dots, active ones lit; bigger ones join later
        for j in range(6):
            r = 14 + j * 4
            cx, cy = x + 70 + j * 72, 410
            act = j < nu
            S.circle(d, (cx, cy), r, MUS if act else None, MUS, 3, kk * (1 if act else 0.5))
        write(d, (x + 250, 475), f"{nu} of 6 units on", 28, S.DIM, (kk - 0.3) / 0.7, "Regular", "mm")
        # spike rate: tick marks
        rate = [6, 9, 13][i]
        for j in range(rate):
            xx = x + 50 + j * (400 / rate)
            chalk(d, [(xx, 560), (xx, 520)], NRV, (kk - 0.4) / 0.6, 3)
        write(d, (x + 250, 600), "firing rate", 28, NRV, (kk - 0.4) / 0.6, "Regular", "mm")
        d.rectangle([x + 60, 700 - 70 * envv * clamp((kk - 0.5) / 0.5), x + 440, 700], fill=S.fade(SIG, 0.75 * clamp((kk - 0.5) / 0.5)))
        write(d, (x + 250, 740), "envelope", 28, SIG, (kk - 0.5) / 0.5, "Bold", "mm")
    S.pill(d, (W // 2, 860), "so far, the myth looks true", 28, S.HILITE, A(t, dur, 0.75, 0.82))


def s_notforce(d, t, dur):
    S.chrome(d, "STEP 3 · MYTH 2", "Electrical activity, not force", "The EMG-force link is not a straight line, and it shifts with fatigue, sweat, socket position and crosstalk.", t, dur)
    k = A(t, dur, 0.02, 0.12)
    x0, y0, w, h = 180, 290, 640, 480
    axes(d, x0, y0, w, h, k, "EMG envelope")
    write(d, (x0 + w, y0 + h + 40), "force", 28, S.DIM, k, "Regular", "rm")
    # dashed straight line (what people imagine) vs real curves (fresh, tired)
    kl = A(t, dur, 0.1, 0.2)
    for i in range(8):
        a = (x0 + i * w / 8, y0 + h - i * h / 8); b = (x0 + (i + 0.5) * w / 8, y0 + h - (i + 0.5) * h / 8)
        if kl > i / 8: chalk(d, [a, b], S.DIM, 1, 3)
    write(d, (x0 + 30, y0 + 30), "dashed: a straight line?", 26, S.DIM, kl, "Regular", "la")
    trace(d, x0, y0, w, h, lambda u: 0.05 + 0.75 * u ** 1.35, A(t, dur, 0.22, 0.38), SIG, 5)
    write(d, (x0 + w + 10, y0 + h - 0.8 * h), "fresh", 28, SIG, A(t, dur, 0.34, 0.4), "Bold", "lm")
    trace(d, x0, y0, w, h, lambda u: 0.08 + 0.9 * u ** 1.1, A(t, dur, 0.4, 0.56), S.BAD, 5)
    write(d, (x0 + w + 10, y0 + h - 0.98 * h + 10), "tired", 28, S.BAD, A(t, dur, 0.52, 0.58), "Bold", "lm")
    S.pill(d, (x0 + w / 2, y0 + h + 90), "illustration, shape varies", 24, S.DIM, A(t, dur, 0.4, 0.46))
    items = [("fatigue", "same force, different signal"), ("sweat and skin", "changes the contact"),
             ("socket shifts", "electrode moves"), ("crosstalk", "a neighbouring muscle leaks in")]
    for i, (a, b) in enumerate(items):
        kk = A(t, dur, 0.5 + i * 0.08, 0.58 + i * 0.08)
        y = 300 + i * 125
        sketch_box(d, (1050, y, 1780, y + 105), MUS, kk)
        write(d, (1080, y + 35), a, 34, S.TXT, kk, "Bold", "lm")
        write(d, (1080, y + 76), b, 28, S.DIM, (kk - 0.4) / 0.6, "Regular", "lm")


def s_m2_verdict(d, t, dur):
    S.chrome(d, "STEP 3 · MYTH 2", "Verdict", "The envelope tracks effort, which is useful. But it's an electrical estimate, so each user's settings are tuned.", t, dur)
    write(d, (W // 2, 290), "“The signal is the muscle's force”", 54, S.TXT, A(t, dur, 0.02, 0.12), "Bold", "mm")
    verdict(d, (W // 2, 440), "HALF TRUE", S.HILITE, A(t, dur, 0.12, 0.22))
    kk = A(t, dur, 0.32, 0.44)
    node(d, (300, 610, 860, 780), "true", S.GOOD, kk, "more effort, bigger envelope", 44)
    node(d, (1060, 610, 1620, 780), "but", S.BAD, A(t, dur, 0.46, 0.58), "it is not a force sensor", 44)
    S.pill(d, (W // 2, 830), "clinicians tune gains and thresholds", 26, S.ACCENT, A(t, dur, 0.66, 0.74))


# ======================================================================= chapter 4: two muscles, one hand
def s_twosite(d, t, dur):
    S.chrome(d, "STEP 4 · TWO MUSCLES, ONE HAND", "Two electrode sites", "Flexors (palm side) close the hand. Extensors (back of the forearm) open it. Same intention as before.", t, dur)
    u = t / dur
    phase = 0 if u < 0.45 else (1 if u < 0.7 else 2)    # 0: none, 1: flexors, 2: extensors
    cyc = (t % 3.0) / 3.0
    flex = 1.0 if (phase == 1) else 0.0
    ext = 1.0 if (phase == 2) else 0.0
    k = A(t, dur, 0.0, 0.1)
    cx, cy = 480, 540
    cross_section(d, cx, cy, 250, 190, k, 0.4 + 0.6 * flex, 0.4 + 0.6 * ext)
    write(d, (cx, 300), "extensors", 32, MUS, k, "Bold", "mm")
    write(d, (cx, 785), "flexors", 32, MUS, k, "Bold", "mm")
    write(d, (cx, 850), "cross-section of the forearm", 26, S.DIM, k, "Regular", "mm")
    ke = A(t, dur, 0.12, 0.2)
    electrode(d, cx, cy - 200, SIG, ke)
    electrode(d, cx, cy + 200, SIG, ke)
    write(d, (cx + 180, cy - 212), "site 1", 26, SIG, ke, "Bold", "lm")
    write(d, (cx + 180, cy + 212), "site 2", 26, SIG, ke, "Bold", "lm")
    # the two envelopes and the hand
    kp = A(t, dur, 0.22, 0.32)
    write(d, (880, 330), "extensors", 28, S.TXT, kp, "Bold", "lm")
    write(d, (880, 520), "flexors", 28, S.TXT, kp, "Bold", "lm")
    for row, (y, on) in enumerate(((410, ext), (600, flex))):
        chalk(d, [(880, y + 40), (1260, y + 40)], S.DIM, kp, 2)
        lvl = 0.1 + 0.8 * on * ease(clamp(cyc * 3))
        d.rectangle([880, y + 40 - 70 * lvl * kp, 1260, y + 40], fill=S.fade(SIG, 0.7 * kp))
    close = 0.5 if phase == 0 else (ease(clamp(cyc * 2)) if phase == 1 else 1 - ease(clamp(cyc * 2)))
    close = 0.5 + (close - 0.5) * 1.0
    hand(d, 1520, 540, 1.1, HND, A(t, dur, 0.06, 0.16), clamp(close))
    lab = "" if phase == 0 else ("closes" if phase == 1 else "opens")
    if lab: write(d, (1580, 800), lab, 44, HND, 1, "Bold", "mm")


def s_threshold(d, t, dur):
    S.chrome(d, "STEP 4 · TWO MUSCLES, ONE HAND", "Threshold, then proportional", "Below the threshold, nothing happens. Above it, the motor runs, and many hands go faster with more effort.", t, dur)
    k = A(t, dur, 0.02, 0.12)
    x0, y0, w, h = 160, 300, 1100, 380
    axes(d, x0, y0, w, h, k, "flexor envelope")
    write(d, (x0 + w, y0 + h + 36), "time", 28, S.DIM, k, "Regular", "rm")
    env = lambda u: 0.08 + 0.06 * math.sin(u * 40) * (u < 0.2) + 0.45 * math.exp(-((u - 0.4) / 0.09) ** 4) + 0.8 * math.exp(-((u - 0.75) / 0.1) ** 4)
    kth = A(t, dur, 0.1, 0.2)
    thr = 0.3
    yth = y0 + h - thr * h
    for i in range(14):
        a = x0 + i * w / 14; b = a + w / 28
        if kth > i / 14: chalk(d, [(a, yth), (b, yth)], S.BAD, 1, 4)
    write(d, (x0 + w + 20, yth), "threshold", 30, S.BAD, kth, "Bold", "lm")
    kr = A(t, dur, 0.2, 0.75)
    trace(d, x0, y0, w, h, lambda u: min(1, env(u)), kr, SIG, 5)
    # labels for each region
    write(d, (x0 + 0.1 * w, y0 + h - 90), "twitch: ignored", 26, S.DIM, A(t, dur, 0.3, 0.36), "Regular", "mm")
    write(d, (x0 + 0.4 * w, y0 + 60), "gentle: slow", 28, S.TXT, A(t, dur, 0.46, 0.52), "Bold", "mm")
    write(d, (x0 + 0.75 * w, y0 - 20), "hard: fast", 28, S.TXT, A(t, dur, 0.66, 0.72), "Bold", "mm")
    # motor speed meter
    u = clamp((t / dur - 0.2) / 0.55)
    v = max(0.0, env(u) - thr) / (0.88 - thr) if t / dur > 0.2 else 0
    km = A(t, dur, 0.14, 0.24)
    cx, cy = 1600, 520
    S.circle(d, (cx, cy), 150, S.PANEL, HND, 5, km)
    write(d, (cx, cy + 200), "hand motor speed", 30, HND, km, "Bold", "mm")
    a = math.radians(210 - 240 * clamp(v))
    if km > 0.01:
        S.line(d, [(cx, cy), (cx + 120 * math.cos(a), cy - 120 * math.sin(a))], S.HILITE, 7, km)
        write(d, (cx, cy + 70), "0" if v <= 0 else f"{int(100 * clamp(v))}%", 40, S.TXT, km, "Bold", "mm")


def s_modes(d, t, dur):
    S.chrome(d, "STEP 4 · TWO MUSCLES, ONE HAND", "More grips, same two signals", "Two signals give open and close. To change grip, many hands use a trigger, like a quick co-contraction.", t, dur)
    grips = [("power grip", 1.0), ("pinch", 0.6), ("point", 0.3)]
    sel = int((t / dur - 0.45) / 0.15) % 3 if t / dur > 0.45 else 0
    for i, (nm, c) in enumerate(grips):
        kk = A(t, dur, 0.06 + i * 0.1, 0.16 + i * 0.1)
        x = 200 + i * 400
        on = i == sel
        sketch_box(d, (x, 300, x + 340, 640), S.HILITE if on else S.LINE, kk)
        hand(d, x + 120, 450, 0.8, HND, kk, c)
        write(d, (x + 170, 600), nm, 34, S.HILITE if on else S.TXT, kk, "Bold", "mm")
    # co-contraction: both envelopes up at once
    kc = A(t, dur, 0.35, 0.45)
    x0 = 1400
    write(d, (x0 + 200, 300), "switch grip:", 32, S.TXT, kc, "Bold", "mm")
    for j, (lab, y) in enumerate((("extensors", 400), ("flexors", 540))):
        write(d, (x0, y - 40), lab, 26, S.DIM, kc, "Regular", "lm")
        chalk(d, [(x0, y + 40), (x0 + 400, y + 40)], S.DIM, kc, 2)
        trace(d, x0, y - 20, 400, 60, lambda u: 0.05 + 0.9 * math.exp(-((u - 0.5) / 0.08) ** 4), A(t, dur, 0.4, 0.55), SIG, 5)
    write(d, (x0 + 200, 650), "both at once", 32, SIG, A(t, dur, 0.5, 0.58), "Bold", "mm")
    S.pill(d, (x0 + 200, 720), "one common trigger", 24, S.DIM, A(t, dur, 0.55, 0.6))
    write(d, (W // 2, 790), "it works, but stepping through grips one at a time can feel slow", 32, S.HILITE, A(t, dur, 0.72, 0.84), "Bold", "mm")


# ======================================================================= chapter 5: myth 3
def s_m3_claim(d, t, dur):
    S.chrome(d, "STEP 5 · MYTH 3", "“Every finger needs its own sensor”", "Two sites gave two movements. So do more movements need more sensors, one per finger?", t, dur)
    k = A(t, dur, 0.02, 0.12)
    hand(d, 520, 520, 1.6, HND, k, 0.0)
    tips = []
    for i, L in enumerate((100, 112, 106, 88)):
        y = 520 - 92 * 1.6 + 22 * 1.6 + i * (2 * 92 * 1.6 - 44 * 1.6) / 3
        tips.append((520 + 70 * 1.6 + L * 1.6, y))
    tips.insert(0, (520 + 20 * 1.6 + 106 * 1.6 * 0.5, 520 - 92 * 1.6 - 90))
    for i, p in enumerate(tips):
        kk = A(t, dur, 0.2 + i * 0.07, 0.28 + i * 0.07)
        sx, sy = 1300, 280 + i * 115
        chalk(d, [(p[0] + 10, p[1]), (sx - 60, sy)], S.DIM, kk, 3)
        electrode(d, sx, sy, SIG, kk)
        write(d, (sx + 60, sy), f"sensor {i + 1}?", 32, SIG, kk, "Bold", "lm")
    write(d, (1600, 860), "", 30, S.TXT, 0)
    S.pill(d, (520, 830), "is this how it works?", 28, S.HILITE, A(t, dur, 0.62, 0.7))


def s_ring(d, t, dur):
    S.chrome(d, "STEP 5 · MYTH 3", "A ring of electrodes", "Often six to eight electrodes around the forearm. Each gesture makes its own pattern across the channels.", t, dur)
    k = A(t, dur, 0.0, 0.1)
    cx, cy = 380, 540
    gest = ["fist", "point", "pinch"]
    pats = [[0.3, 0.2, 0.25, 0.4, 0.85, 0.9, 0.7, 0.45], [0.75, 0.55, 0.3, 0.2, 0.35, 0.6, 0.3, 0.2], [0.2, 0.35, 0.7, 0.8, 0.5, 0.25, 0.2, 0.3]]
    g = int((t / dur - 0.35) / 0.2) % 3 if t / dur > 0.35 else 0
    gp = pats[g] if t / dur > 0.35 else [0.1] * 8
    cross_section(d, cx, cy, 230, 200, k, 0.35, 0.35)
    pts = ring_points(cx, cy, 250, 220)
    for i, p in enumerate(pts):
        kk = A(t, dur, 0.08 + i * 0.025, 0.14 + i * 0.025)
        glow = gp[i]
        S.circle(d, p, 24, mix(S.PANEL, SIG, glow), SIG, 3, kk)
        S.text(d, p, str(i + 1), 24, S.TXT if glow < 0.6 else S.BG, "Bold", "mm", k=kk)
    # three gesture fingerprints as bar charts
    for j, (nm, pat) in enumerate(zip(gest, pats)):
        kk = A(t, dur, 0.3 + j * 0.14, 0.42 + j * 0.14)
        x0, y0 = 800, 290 + j * 195
        on = (j == g) and t / dur > 0.35
        sketch_box(d, (x0, y0, x0 + 1000, y0 + 170), S.HILITE if on else S.LINE, kk)
        hand(d, x0 + 110, y0 + 85, 0.42, HND, kk, [1.0, 0.25, 0.6][j])
        write(d, (x0 + 250, y0 + 85), nm, 36, S.TXT, kk, "Bold", "lm")
        for i, v in enumerate(pat):
            bx = x0 + 450 + i * 64
            d.rectangle([bx, y0 + 150 - 120 * v * clamp(kk), bx + 44, y0 + 150], fill=S.fade(SIG, 0.75 * kk))
    write(d, (cx, 860), "example patterns", 26, S.DIM, A(t, dur, 0.4, 0.46), "Regular", "mm")


def s_window(d, t, dur):
    S.chrome(d, "STEP 5 · MYTH 3", "Short windows, simple features", "Chop each channel into windows of about 0.1–0.25 s. Measure size, zero crossings and wiggliness.", t, dur)
    k = A(t, dur, 0.02, 0.12)
    n = 400
    v = emg_vals(n, env=lambda u: 0.6 + 0.3 * math.sin(u * 6), seed=13)
    chalk(d, [(140, 420), (1780, 420)], S.DIM, k, 2)
    plot(d, 140, 420, 1640, 110, v, A(t, dur, 0.02, 0.2), SIG, 3)
    write(d, (140, 280), "one channel", 28, S.DIM, k, "Regular", "lm")
    # sliding window
    u = clamp((t / dur - 0.22) / 0.5)
    wx = 140 + (1640 - 260) * u
    kw = A(t, dur, 0.2, 0.26)
    S.line(d, [(wx, 300), (wx + 260, 300), (wx + 260, 545), (wx, 545)], S.HILITE, 5, kw, closed=True)
    write(d, (wx + 130, 575), "one window", 28, S.HILITE, kw, "Bold", "mm")
    # features
    feats = [("average size", "mean absolute value"), ("zero crossings", "how often it crosses 0"), ("wiggliness", "total length of the trace")]
    for i, (a, b) in enumerate(feats):
        kk = A(t, dur, 0.4 + i * 0.1, 0.5 + i * 0.1)
        x = 140 + i * 450
        sketch_box(d, (x, 640, x + 410, 820), S.LINE, kk)
        write(d, (x + 205, 690), a, 34, S.TXT, kk, "Bold", "mm")
        write(d, (x + 205, 740), b, 26, S.DIM, (kk - 0.3) / 0.7, "Regular", "mm")
        write(d, (x + 205, 785), ["0.42", "31", "18.6"][i], 30, SIG, (kk - 0.5) / 0.5, "Bold", "mm", mono=True)
    kv = A(t, dur, 0.72, 0.82)
    chalk_arrow(d, (1500, 730), (1580, 730), S.LINE, kv, 5)
    write(d, (1690, 700), "× every", 30, S.TXT, kv, "Bold", "mm")
    write(d, (1690, 745), "channel", 30, S.TXT, kv, "Bold", "mm")
    write(d, (1690, 795), "= one list", 28, S.HILITE, kv, "Bold", "mm")
    S.pill(d, (1690, 860), "example values", 22, S.DIM, A(t, dur, 0.6, 0.66))


def s_classify(d, t, dur):
    S.chrome(d, "STEP 5 · MYTH 3", "Learn the patterns", "Train by repeating each movement. A classifier, often a simple one, sorts every new window into a movement.", t, dur)
    k = A(t, dur, 0.02, 0.12)
    x0, y0, w, h = 160, 280, 760, 560
    axes(d, x0, y0, w, h, k)
    write(d, (x0 + w, y0 + h + 30), "feature A", 26, S.DIM, k, "Regular", "rm")
    write(d, (x0 + 14, y0 - 4), "feature B", 26, S.DIM, k, "Regular", "lb")
    clusters = [("rest", (0.18, 0.2), S.DIM), ("fist", (0.75, 0.75), S.BAD), ("point", (0.25, 0.72), S.ACCENT), ("pinch", (0.72, 0.28), S.GOOD)]
    r = np.random.default_rng(3)
    for j, (nm, (mx, my), c) in enumerate(clusters):
        kk = A(t, dur, 0.1 + j * 0.08, 0.2 + j * 0.08)
        if kk <= 0.01: continue
        for i in range(14):
            px = x0 + w * (mx + 0.07 * r.normal()); py = y0 + h - h * (my + 0.07 * r.normal())
            if i / 14 < kk: d.ellipse([px - 7, py - 7, px + 7, py + 7], fill=S.fade(c, kk))
        write(d, (x0 + w * mx, y0 + h - h * (my + 0.17)), nm, 30, c, kk, "Bold", "mm")
    # boundaries
    kb = A(t, dur, 0.45, 0.6)
    chalk(d, [(x0 + w * 0.5, y0), (x0 + w * 0.5, y0 + h)], S.LINE, kb, 3)
    chalk(d, [(x0, y0 + h * 0.5), (x0 + w, y0 + h * 0.5)], S.LINE, kb, 3)
    # a new window lands in "fist"
    kn = A(t, dur, 0.62, 0.72)
    if kn > 0.01:
        p = lerp((x0 + w + 160, y0 + 40), (x0 + w * 0.7, y0 + h - h * 0.68), ease(kn))
        S.circle(d, p, 16, S.HILITE, S.TXT, 3, 1)
    write(d, (1350, 330), "1. train", 40, S.TXT, A(t, dur, 0.1, 0.2), "Bold", "lm")
    write(d, (1350, 380), "repeat each movement a few times", 28, S.DIM, A(t, dur, 0.14, 0.24), "Regular", "lm")
    write(d, (1350, 480), "2. learn", 40, S.TXT, A(t, dur, 0.42, 0.5), "Bold", "lm")
    write(d, (1350, 530), "e.g. linear discriminant analysis", 28, S.DIM, A(t, dur, 0.46, 0.54), "Regular", "lm")
    write(d, (1350, 630), "3. use", 40, S.TXT, A(t, dur, 0.62, 0.7), "Bold", "lm")
    write(d, (1350, 680), "new window = “fist”, so the hand closes", 28, S.HILITE, A(t, dur, 0.7, 0.78), "Bold", "lm")
    write(d, (1350, 730), "many times a second", 28, S.DIM, A(t, dur, 0.76, 0.84), "Regular", "lm")
    S.pill(d, (1450, 820), "illustration", 22, S.DIM, A(t, dur, 0.3, 0.36))


def s_m3_verdict(d, t, dur):
    S.chrome(d, "STEP 5 · MYTH 3", "Verdict", "A handful of electrodes plus pattern recognition can tell several movements apart. Not perfect, but no mode switching.", t, dur)
    write(d, (W // 2, 290), "“Every finger needs its own sensor”", 54, S.TXT, A(t, dur, 0.02, 0.12), "Bold", "mm")
    verdict(d, (W // 2, 440), "FALSE", S.BAD, A(t, dur, 0.12, 0.22))
    probs = ["arm position", "fatigue", "socket shifts"]
    write(d, (W // 2, 610), "can still confuse it:", 34, S.TXT, A(t, dur, 0.4, 0.48), "Bold", "mm")
    for i, p in enumerate(probs):
        S.pill(d, (560 + i * 400, 690), p, 30, MUS, A(t, dur, 0.48 + i * 0.06, 0.54 + i * 0.06))
    S.pill(d, (W // 2, 800), "retraining helps", 28, S.GOOD, A(t, dur, 0.7, 0.76))


# ======================================================================= chapter 6: what's still hard
def s_feedback(d, t, dur):
    S.chrome(d, "STEP 6 · WHAT'S STILL HARD", "No sense of touch", "Most myoelectric hands send little or nothing back, so wearers watch the hand. Researchers are working on feedback.", t, dur)
    k = A(t, dur, 0.02, 0.12)
    nodes = [((180, 330, 560, 470), "intention", NRV), ((760, 330, 1140, 470), "EMG", SIG), ((1340, 330, 1720, 470), "hand moves", HND)]
    for i, (xy, s, c) in enumerate(nodes):
        node(d, xy, s, c, A(t, dur, 0.04 + i * 0.1, 0.14 + i * 0.1), None, 40)
    chalk_arrow(d, (570, 400), (750, 400), S.LINE, A(t, dur, 0.12, 0.2), 5)
    chalk_arrow(d, (1150, 400), (1330, 400), S.LINE, A(t, dur, 0.22, 0.3), 5)
    # the missing return path (dashed, crossed out)
    kr = A(t, dur, 0.34, 0.5)
    path = [(1530, 480), (1530, 620), (370, 620), (370, 480)]
    seg = grow(path, kr)
    full = grow(path, 1)
    L = 0
    for a, b in zip(seg[:-1], seg[1:]):
        n = int(math.hypot(b[0] - a[0], b[1] - a[1]) / 40)
        for i in range(n):
            if i % 2 == 0: chalk(d, [lerp(a, b, i / n), lerp(a, b, (i + 1) / n)], S.BAD, 1, 4)
    write(d, (950, 590), "touch, grip force?", 32, S.BAD, A(t, dur, 0.4, 0.48), "Bold", "mm")
    cross(d, (950, 660), 26, S.BAD, A(t, dur, 0.48, 0.56))
    # vision fills the gap
    write(d, (950, 740), "so wearers rely on their eyes", 34, S.TXT, A(t, dur, 0.56, 0.64), "Bold", "mm")
    kk = A(t, dur, 0.7, 0.8)
    S.pill(d, (650, 830), "research: vibration on the skin", 26, S.ACCENT, kk)
    S.pill(d, (1270, 830), "research: stimulating nerves", 26, S.ACCENT, A(t, dur, 0.76, 0.84))


def s_tmr(d, t, dur):
    S.chrome(d, "STEP 6 · WHAT'S STILL HARD", "New muscles for old nerves", "Targeted muscle reinnervation reroutes arm nerves into other muscles, such as in the chest, creating new EMG sites.", t, dur)
    k = A(t, dur, 0.02, 0.12)
    # a simple torso outline with a short upper arm
    torso = [(560, 300), (500, 420), (520, 820), (1000, 820), (1020, 420), (960, 300), (560, 300)]
    chalk(d, torso, S.LINE, k, 5)
    chalk(d, [(960, 300), (1100, 330), (1180, 420), (1160, 470), (1080, 430), (1020, 420)], S.LINE, k, 5)
    write(d, (1200, 500), "above-elbow", 28, S.DIM, k, "Regular", "lm")
    write(d, (1200, 540), "amputation", 28, S.DIM, k, "Regular", "lm")
    # chest muscle patches
    km = A(t, dur, 0.2, 0.3)
    act = 0.5 + 0.5 * math.sin(t * 3)
    patches = [(640, 420, 760, 500), (780, 420, 900, 500), (680, 520, 860, 590)]
    for i, p in enumerate(patches):
        lit = (t / dur > 0.6) and (i == int(t) % 3)
        d.ellipse(p, fill=S.fade(mix(S.BG, MUS, 0.85 if lit else 0.4), km))
    # rerouted nerves
    kn = A(t, dur, 0.3, 0.5)
    for i, p in enumerate(patches):
        cx, cy = (p[0] + p[2]) / 2, (p[1] + p[3]) / 2
        chalk(d, [(1120, 400), (1000, 380 + i * 20), (cx + 40, cy)], NRV, kn, 4)
    write(d, (1150, 360), "nerves rerouted", 30, NRV, kn, "Bold", "lm")
    ke = A(t, dur, 0.55, 0.65)
    for p in patches:
        electrode(d, (p[0] + p[2]) / 2, p[1] - 8, SIG, ke, 0.8)
    write(d, (300, 460), "think", 32, S.TXT, A(t, dur, 0.6, 0.68), "Bold", "mm")
    write(d, (300, 505), "“close hand”", 32, S.HILITE, A(t, dur, 0.62, 0.7), "Bold", "mm")
    chalk_arrow(d, (380, 540), (620, 560), S.HILITE, A(t, dur, 0.66, 0.74), 4)
    write(d, (300, 620), "a chest patch", 28, S.DIM, A(t, dur, 0.7, 0.78), "Regular", "mm")
    write(d, (300, 660), "contracts", 28, S.DIM, A(t, dur, 0.72, 0.8), "Regular", "mm")
    S.pill(d, (1450, 700), "a surgical option", 26, S.ACCENT, A(t, dur, 0.76, 0.84))


# ======================================================================= recap + end
def s_recap(d, t, dur):
    S.chrome(d, "RECAP", "Three myths, tested", "It listens to muscles. Tiny signal, differential amp, envelope tracks effort. Two sites, or pattern recognition.", t, dur)
    rows = [("It reads your mind", "FALSE", S.BAD, "it listens to forearm muscles"),
            ("The signal is the force", "HALF TRUE", S.HILITE, "the envelope tracks effort, not force"),
            ("A sensor per finger", "FALSE", S.BAD, "a ring of electrodes + pattern recognition")]
    for i, (m, v, c, why) in enumerate(rows):
        kk = A(t, dur, 0.06 + i * 0.18, 0.18 + i * 0.18)
        y = 280 + i * 165
        sketch_box(d, (160, y, 1760, y + 140), c, kk)
        write(d, (200, y + 48), m, 40, S.TXT, kk, "Bold", "lm")
        write(d, (200, y + 102), why, 30, S.DIM, (kk - 0.3) / 0.7, "Regular", "lm")
        write(d, (1720, y + 70), v, 52, c, (kk - 0.4) / 0.6, "Bold", "rm")
    write(d, (W // 2, 810), "still hard: feeling what the hand touches", 34, S.ACCENT, A(t, dur, 0.74, 0.84), "Bold", "mm")


def s_end(d, t, dur):
    k = A(t, dur, 0.02, 0.14)
    write(d, (W // 2, 290), "NEXT EPISODE", 40, S.ACCENT, k, "Bold", "mm")
    write(d, (W // 2, 410), "Brain-computer interfaces", 100, S.TXT, A(t, dur, 0.08, 0.3), "Bold", "mm")
    write(d, (W // 2, 530), "how do they decode thoughts?", 50, S.HILITE, A(t, dur, 0.26, 0.5), "Bold", "mm")
    head(d, 760, 700, 0.75, NRV, A(t, dur, 0.4, 0.55))
    kc = A(t, dur, 0.5, 0.65)
    plot(d, 900, 700, 420, 40, emg_vals(160, env=lambda u: 0.7, seed=21), kc, NRV, 3)
    chalk_arrow(d, (1330, 700), (1420, 700), S.LINE, kc, 5)
    S.circle(d, (1470, 700), 34, None, S.HILITE, 4, kc)
    write(d, (W // 2, 900), "Subscribe so you don't miss it", 40, S.DIM, A(t, dur, 0.55, 0.7), "Regular", "mm")


# ======================================================================= scenes + narration
SCENES = [
    ("01_hook", s_hook, 14), ("02_cover", s_cover, 16),
    ("03_m1_claim", s_m1_claim, 16), ("04_path", s_path, 16), ("05_motorunit", s_motorunit, 16), ("06_residual", s_residual, 16),
    ("07_m1_verdict", s_m1_verdict, 16),
    ("08_sum", s_sum, 16), ("09_tiny", s_tiny, 16), ("10_noise", s_noise, 16), ("11_diff", s_diff, 16),
    ("12_m2_claim", s_m2_claim, 16), ("13_chain", s_chain, 16), ("14_grade", s_grade, 16), ("15_notforce", s_notforce, 16),
    ("16_m2_verdict", s_m2_verdict, 16),
    ("17_twosite", s_twosite, 16), ("18_threshold", s_threshold, 16), ("19_modes", s_modes, 16),
    ("20_m3_claim", s_m3_claim, 16), ("21_ring", s_ring, 16), ("22_window", s_window, 16), ("23_classify", s_classify, 16),
    ("24_m3_verdict", s_m3_verdict, 16),
    ("25_feedback", s_feedback, 16), ("26_tmr", s_tmr, 16),
    ("27_recap", s_recap, 16), ("28_end", s_end, 8),
]

NARRATION = {
 "01_hook": "Someone reaches for a cup with a prosthetic hand. The hand opens, then closes around the cup, just when they want it to. There's no button to press. So how does the hand know? Ask around, and you'll hear three popular ideas. Today, let's test all three.",
 "02_cover": "Right. Here are the three beliefs. One: the hand reads your mind. Two: the sensor measures how hard your muscle is pulling. Three: to move each finger, you need a sensor for every finger. Along the way, we'll see what the sensors really pick up, and how a small computer turns that into movement.",
 "03_m1_claim": "Step one. Myth number one: a prosthetic hand reads your mind. It's easy to see why people say this. The wearer thinks, close, and the hand closes. But the electrodes on a typical myoelectric hand never touch the brain. They sit on the skin, inside the socket. So what are they listening to?",
 "04_path": "Let's follow one command. When you decide to grip, neurons in the motor areas of your brain fire. The command travels down the spinal cord to motor neurons, whose long fibres carry it out along a nerve to the muscles. Each pulse is an all-or-nothing spike, called an action potential.",
 "05_motorunit": "One motor neuron, together with all the muscle fibres it connects to, is called a motor unit. When the neuron fires, every fibre in its unit fires too. In muscles for fine control, a unit may have only a few fibres. In big muscles, it can have hundreds or more. And each firing fibre sends a small electrical wave along its length.",
 "06_residual": "Now, after an amputation below the elbow, many of the forearm muscles that used to move the fingers are often still there, and their nerves still reach them. So when the wearer tries to close their missing hand, those muscles still contract. Electrodes in the socket pick up their electrical activity. That's E M G: electromyography.",
 "07_m1_verdict": "So, verdict: false. A myoelectric hand doesn't read your mind. It listens to your muscles. The intention starts in the brain, of course, but what the electrodes hear is muscle activity in the forearm. Reading signals from the brain itself is a different technology: a brain-computer interface. That's our next episode.",
 "08_sum": "Step two: the signal. What do the electrodes actually see? Not one neat spike. Many motor units fire at once, each at its own rhythm, and their waves overlap under the skin. The electrode sees the sum: a jagged signal called the interference pattern. The harder you try, the bigger and busier it gets.",
 "09_tiny": "And it's tiny. On the skin, surface E M G is typically between a few microvolts and a few millivolts. One A A battery gives one and a half volts: hundreds to thousands of times more. Most of the signal's energy lies between about twenty and five hundred hertz, so it's often sampled a thousand times a second or more.",
 "10_noise": "Here's the problem. Your body acts like an antenna. Mains wiring all around you induces a hum, at fifty or sixty hertz, that can be much bigger than the muscle signal. Movement of the socket, and sweat under the electrodes, add slow wobbles too. So how do you hear a whisper in all that?",
 "11_diff": "Now, here's the clever bit. Use two electrodes, a short distance apart along the muscle, plus a reference electrode, often over bone. The hum reaches both electrodes almost equally, but the muscle signal doesn't. A differential amplifier amplifies only the difference. The hum largely cancels, and the muscle signal is boosted, often a thousand times or more.",
 "12_m2_claim": "Step three. Myth number two: the E M G signal tells you how hard the muscle is pulling. It sounds reasonable. Squeeze harder, and the signal grows. To test it, let's first see how the hand's controller cleans the signal up.",
 "13_chain": "First, a band-pass filter keeps roughly twenty to four hundred and fifty hertz, cutting slow wobbles and very high-frequency noise. Next, rectify: flip every negative part positive. Then smooth it, with a moving average. What's left is the envelope: one smooth curve that rises and falls with muscle activity.",
 "14_grade": "Why does the envelope grow with effort? Your nervous system grades effort in two ways. It recruits more motor units, usually small ones first, then bigger ones. And it makes each unit fire faster. Both put more electrical activity under the electrode. More effort, bigger envelope. So far, the myth looks true.",
 "15_notforce": "But here's the catch. E M G measures electrical activity, not force. The link between them usually isn't a straight line, and it differs between people and muscles. As a muscle tires, its signal changes, even at the same force. Sweat, a shifted socket, or a neighbouring muscle leaking in, called crosstalk, can change the reading too.",
 "16_m2_verdict": "So, verdict: half true. The envelope does track effort, and that's very useful. But it's an electrical estimate, not a force sensor. That's why wearers practise with their hand, and why clinicians tune each person's gains and thresholds, so the same effort gives a dependable result.",
 "17_twosite": "Step four: two muscles, one hand. A classic myoelectric hand uses just two electrode sites. One sits over the forearm flexors, on the palm side, which used to close the hand. The other sits over the extensors, which used to open it. Contract the flexors, and the hand closes. Contract the extensors, and it opens.",
 "18_threshold": "The controller compares each envelope with a threshold. Below it, nothing happens, so small twitches and noise are ignored. Above it, the motor runs. Many hands are also proportional: the further above the threshold, the faster the hand moves. A gentle squeeze for a paper cup, a harder one for a jar.",
 "19_modes": "But two signals only give you open and close. So how does a multi-grip hand choose between a power grip, a pinch, or a pointing finger? A common trick is a special trigger, such as a quick co-contraction of both muscles at once. It works, but stepping through grips one at a time can feel slow.",
 "20_m3_claim": "Step five. Myth number three: to control more movements, you need a separate sensor for each one. A sensor per finger. After all, two sites gave us two movements. But that's not how newer systems work. They use pattern recognition.",
 "21_ring": "Instead of two sites, place a ring of electrodes around the forearm, often six to eight. Now make a fist, then point, then pinch. Each gesture uses a different mix of muscles, so each produces a different pattern across the channels. Not a sensor per finger, but a fingerprint per gesture.",
 "22_window": "The controller chops the signals into short windows, typically a tenth to a quarter of a second long. For each window and each channel, it measures a few simple things: how big the signal is on average, how often it crosses zero, and how much it wiggles. Together, those numbers describe that moment.",
 "23_classify": "During training, the wearer performs each movement a few times while the system records examples. A classifier, often a simple one such as linear discriminant analysis, learns which patterns belong to which movement. After that, every new window is sorted into a movement, and the hand responds, many times a second.",
 "24_m3_verdict": "So, verdict: false. You don't need a sensor for every finger. A handful of electrodes, plus pattern recognition, can tell several movements apart. It isn't perfect. Arm position, fatigue and a shifted socket can confuse it, so retraining helps. But it saves wearers from switching modes.",
 "25_feedback": "Step six: what's still hard? Feeling. Most myoelectric hands send little or nothing back. The wearer can't feel how hard they're gripping, so they watch the hand instead. Researchers are testing ways to close the loop, from small vibration motors on the skin, to stimulating the nerves directly.",
 "26_tmr": "And after an amputation above the elbow, few of the hand's muscles remain. One surgical answer is targeted muscle reinnervation. Surgeons reroute the remaining arm nerves into other muscles, for example in the chest. Once the nerves grow in, trying to close the hand makes a patch of that muscle contract, giving the electrodes new signals to read.",
 "27_recap": "Right, let's recap. A myoelectric hand doesn't read your mind. It listens to muscles. Their signal is tiny, so a differential amplifier pulls it out of the hum. Filtered, rectified and smoothed, it tracks effort, but it isn't force. Two sites can open and close a hand, and pattern recognition gets more from a ring of electrodes. What's still hard is feeling.",
 "28_end": "Next episode: the technology that really does listen to the brain. How do brain-computer interfaces decode thoughts? Thanks for watching, and subscribe, so you don't miss it.",
}
OUTPUT = "how_prosthetic_hands_read_muscles_ep14_narrated.mp4"


def render(name, fn, dur): S.render_to("ep14", name, fn, dur)


if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(S.preview("ep14", SCENES))
