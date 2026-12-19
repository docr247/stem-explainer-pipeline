"""Tech 101, episode 48: How does a car's airbag know when to fire?
(crash-sensing accelerometers, the decision in milliseconds, and the gas generator).
Style: paper. Format: what-happens-if (follow one crash, millisecond by millisecond)."""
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
CRASH = S.BAD           # the crash / force
SENS = S.BLUE           # sensors and their signals
DECIDE = S.EXTRA        # the decision (control unit)
FIRE = S.HILITE         # igniter / firing
GAS = S.ACCENT          # gas
SAFE = S.GOOD           # safe outcome / belt
CARC = (92, 142, 206)   # car body
GLASS = (206, 226, 240)
DARK = (58, 58, 76)
PERSON = (112, 96, 150)
BAGC = (255, 255, 252)
BAGL = (150, 150, 168)
BRICK = (196, 112, 84)
BELT = (70, 72, 92)

# ---------------- timing helpers ----------------
BASE = 12.0
def tl(t, dur): return t * BASE / max(dur, 1e-6)
def kin(T, a, d=0.45): return prog(T, a, a + d)
def drop(T, a, dist=60): return (1 - pop(T, a, a + 0.6)) * dist
def popk(T, a, d=0.55): return pop(T, a, a + d)
def step_title(n, name): return f"STEP {n} · {name}"

# ---------------- example crash signals (illustrative, in g, time in ms) ----------------
def a_crash(t):
    if t <= 0 or t >= 100: return 0.0
    e = math.sin(math.pi * t / 100)
    return max(0.0, 32 * e ** 1.3 + 3 * math.sin(t * 0.35) * e)
def a_pothole(t):
    return 18 * math.exp(-((t - 10) / 1.3) ** 2) - 6 * math.exp(-((t - 13) / 1.3) ** 2)
def a_brake(t):
    return 1.0 + 0.08 * math.sin(t * 0.7) if t > 0 else 0.0

_DV = {}
def dv_curve(fn, tmax=40.0, n=400):
    """Speed lost (km/h) from 0 to t: integral of deceleration. Returns (ts, dv)."""
    key = (fn.__name__, tmax, n)
    if key in _DV: return _DV[key]
    ts = np.linspace(0, tmax, n)
    a = np.array([fn(x) for x in ts])
    dv = np.concatenate([[0], np.cumsum((a[1:] + a[:-1]) / 2 * np.diff(ts))]) * 9.81 / 1000 * 3.6
    _DV[key] = (ts, dv)
    return ts, dv
THRESH = 3.5   # km/h, illustrative

# ---------------- drawing helpers ----------------
def car(d, x0, yb, L, k, col=CARC, crush=0.0, st=None):
    """A generic side-view car facing right. yb = ground line. crush = px squashed off the front."""
    st = st or S
    if k <= 0.01: return
    x1 = x0 + L - crush
    cab_r = min(x0 + 0.76 * L, x1 - 0.12 * L)
    poly(d, [(x0 + 0.16 * L, yb - 0.21 * L), (x0 + 0.30 * L, yb - 0.37 * L), (x0 + 0.60 * L, yb - 0.37 * L),
             (cab_r, yb - 0.21 * L)], col, k, st=st)
    poly(d, [(x0 + 0.21 * L, yb - 0.215 * L), (x0 + 0.32 * L, yb - 0.345 * L), (x0 + 0.44 * L, yb - 0.345 * L),
             (x0 + 0.44 * L, yb - 0.215 * L)], GLASS, k, shadow=False, st=st)
    poly(d, [(x0 + 0.47 * L, yb - 0.215 * L), (x0 + 0.47 * L, yb - 0.345 * L), (x0 + 0.585 * L, yb - 0.345 * L),
             (cab_r - 0.03 * L, yb - 0.215 * L)], GLASS, k, shadow=False, st=st)
    st.box(d, (x0, yb - 0.23 * L, x1, yb - 0.07 * L), col, None, int(0.05 * L), 0, k)
    if crush > 2:
        for q in range(4):
            xx = x1 - 6 - q * min(14, crush / 4)
            st.line(d, [(xx, yb - 0.22 * L), (xx - 10, yb - 0.18 * L), (xx, yb - 0.14 * L), (xx - 10, yb - 0.10 * L)],
                    mix(col, DARK, 0.5), 3, k)
    st.box(d, (x1 - 0.05 * L, yb - 0.19 * L, x1 - 0.01 * L, yb - 0.16 * L), (255, 236, 160), None, 4, 0, k, shadow=False)
    for wx in (x0 + 0.2 * L, x0 + 0.8 * L - crush * 0.35):
        st.circle(d, (wx, yb - 0.075 * L), 0.085 * L, DARK, None, k=k)
        st.circle(d, (wx, yb - 0.075 * L), 0.035 * L, (170, 170, 184), None, k=k, shadow=False)

def wall(d, x, y0, y1, w, k, st=None):
    st = st or S
    if k <= 0.01: return
    st.box(d, (x, y0, x + w, y1), BRICK, None, 6, 0, k)
    bh = 34
    y = y0 + bh
    row = 0
    while y < y1 - 4:
        st.line(d, [(x + 2, y), (x + w - 2, y)], mix(BRICK, (255, 255, 255), 0.45), 2, k)
        y += bh; row += 1
    for r in range(int((y1 - y0) / bh) + 1):
        xx = x + (w / 2 if r % 2 else w / 4)
        ya, yb2 = y0 + r * bh, min(y1, y0 + (r + 1) * bh)
        if yb2 - ya > 6: st.line(d, [(xx, ya + 2), (xx, yb2 - 2)], mix(BRICK, (255, 255, 255), 0.45), 2, k)

def limb(d, a, b, w, col, k, st=None):
    st = st or S
    if k <= 0.01: return
    d.line([a, b], fill=st.fade(col, k), width=int(w))
    for p in (a, b):
        d.ellipse([p[0] - w / 2, p[1] - w / 2, p[0] + w / 2, p[1] + w / 2], fill=st.fade(col, k))

def cabin(d, ox, oy, s, k, lean=0.0, bag=0.0, vent=0.0, belt=True, tension=0.0, st=None, wall_glow=0.0):
    """Cut-away side view of the driver's seat (facing right). lean 0..1 moves the body forward;
    bag 0..1 inflates the airbag from the wheel hub; vent 0..1 lets it go soft."""
    st = st or S
    P = lambda x, y: (ox + x * s, oy + y * s)
    if k <= 0.01:
        sh0 = P(205 + 150 * lean, 190 + 40 * lean)
        return dict(head=(sh0[0] + (25 + 45 * lean) * s, sh0[1] - (75 - 10 * lean) * s), sh=sh0, hub=P(485, 255), hip=P(190, 370))
    # floor, dashboard, windscreen
    poly(d, [P(0, 470), P(720, 470), P(720, 500), P(0, 500)], mix(st.PANEL, st.LINE, 0.12), k, shadow=False, st=st)
    poly(d, [P(540, 300), P(720, 250), P(720, 430), P(590, 430)], mix(st.PANEL, DARK, 0.35), k, st=st)
    st.line(d, [P(540, 300), P(380, 40)], mix(GLASS, DARK, 0.25), max(3, int(10 * s)), k)
    # steering column and wheel (seen edge-on)
    hub = P(485, 255)
    st.line(d, [P(600, 360), hub], DARK, max(3, int(22 * s)), k)
    # seat
    poly(d, [P(60, 130), P(120, 118), P(170, 410), P(110, 425)], mix(PERSON, DARK, 0.6), k, st=st)
    st.box(d, (P(100, 390)[0], P(100, 390)[1], P(340, 440)[0], P(340, 440)[1]), mix(PERSON, DARK, 0.6), None, int(18 * s), 0, k)
    # driver
    hip = P(190, 370)
    sh = P(205 + 150 * lean, 190 + 40 * lean)
    head = (sh[0] + (25 + 45 * lean) * s, sh[1] - (75 - 10 * lean) * s)
    knee, foot = P(380, 345), P(430, 460)
    hand = P(470, 220 + 25 * lean)
    limb(d, hip, knee, 62 * s, mix(PERSON, DARK, 0.25), k, st)
    limb(d, knee, foot, 48 * s, mix(PERSON, DARK, 0.25), k, st)
    limb(d, hip, sh, 92 * s, PERSON, k, st)
    limb(d, sh, hand, 34 * s, mix(PERSON, (255, 255, 255), 0.15), k, st)
    st.circle(d, head, 52 * s, mix(PERSON, (255, 255, 255), 0.25), None, k=k)
    # belt (shoulder strap + lap)
    if belt:
        bc = mix(BELT, SAFE, clamp(tension))
        bw = max(3, int((12 + 6 * tension) * s))
        anchor = P(95, 150)
        st.line(d, [anchor, (sh[0] + 8 * s, sh[1] + 25 * s), (hip[0] + 35 * s, hip[1] - 5 * s)], bc, bw, k)
        st.line(d, [P(140, 395), P(290, 385)], bc, bw, k)
    # wheel rim drawn over the hands
    st.line(d, [P(470, 170), P(505, 340)], DARK, max(3, int(18 * s)), k)
    # airbag
    if bag > 0.01:
        b = clamp(bag)
        rx = (125 * b) * (1 - 0.28 * vent) * s
        ry = (140 * b) * (1 - 0.12 * vent) * s
        cx, cy = hub[0] - (rx * 0.85), hub[1] - 10 * s * b
        d.ellipse([cx - rx + 6, cy - ry + 9, cx + rx + 6, cy + ry + 9], fill=st.fade(mix(st.BG, (90, 70, 50), 0.18), k))
        d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=st.fade(BAGC, k), outline=st.fade(BAGL, k), width=max(2, int(4 * s)))
        for q in range(3):
            fy = cy - ry * 0.5 + q * ry * 0.5
            st.line(d, [(cx - rx * 0.6, fy), (cx + rx * 0.4, fy + 6 * s)], mix(BAGC, BAGL, 0.5), 2, k * b)
    return dict(head=head, sh=sh, hub=hub, hip=hip)

def acu(d, xy, k, label="CONTROL UNIT", st=None, glow=0.0):
    st = st or S
    if k <= 0.01: return
    x0, y0, x1, y1 = xy
    st.box(d, xy, mix(DARK, DECIDE, 0.35 + 0.4 * glow), None, 18, 0, k)
    st.text(d, ((x0 + x1) / 2, y0 + 34), label, 26, st.ON_ACCENT, "Bold", "mm", k=k)
    cw = (x1 - x0 - 60) / 3
    for q, lab in enumerate(("accel", "brain", "power")):
        cx = x0 + 20 + q * (cw + 10)
        st.box(d, (cx, y0 + 64, cx + cw, y1 - 18), mix(DARK, (255, 255, 255), 0.15), None, 10, 0, k, shadow=False)
        st.text(d, (cx + cw / 2, (y0 + 64 + y1 - 18) / 2), lab, 22, st.ON_ACCENT, "Bold", "mm", k=k)

def zigzag(a, b, n=8, amp=14):
    pts = [a]
    for i in range(1, n):
        u = i / n
        x = a[0] + (b[0] - a[0]) * u
        y = a[1] + (b[1] - a[1]) * u + (amp if i % 2 else -amp)
        pts.append((x, y))
    pts.append(b)
    return pts

def mems(d, c, s, k, disp=0.0, st=None):
    """A comb accelerometer from above: a proof mass on springs with fingers between fixed fingers."""
    st = st or S
    if k <= 0.01: return
    x, y = c
    mw, mh = 300 * s, 150 * s
    dx = disp * 40 * s
    # anchors
    for sx in (-1, 1):
        ax = x + sx * (mw / 2 + 140 * s)
        st.box(d, (ax - 26 * s, y - 40 * s, ax + 26 * s, y + 40 * s), DARK, None, 6, 0, k)
        inner = x + dx + sx * mw / 2
        st.line(d, zigzag((ax - sx * 26 * s, y), (inner, y), 8, 14 * s), st.LINE, max(2, int(5 * s)), k)
    # fixed fingers (top and bottom rails)
    for sy in (-1, 1):
        ry = y + sy * (mh / 2 + 70 * s)
        st.box(d, (x - mw / 2 - 30 * s, ry - 14 * s, x + mw / 2 + 30 * s, ry + 14 * s), DARK, None, 6, 0, k)
        for q in range(6):
            fx = x - mw / 2 + 10 * s + q * (mw - 20 * s) / 5
            st.box(d, (fx - 7 * s, min(ry, y + sy * (mh / 2 + 12 * s)), fx + 7 * s, max(ry, y + sy * (mh / 2 + 12 * s))),
                   mix(DARK, (255, 255, 255), 0.2), None, 3, 0, k, shadow=False)
    # proof mass with its own fingers
    st.box(d, (x - mw / 2 + dx, y - mh / 2, x + mw / 2 + dx, y + mh / 2), SENS, None, 14, 0, k)
    st.text(d, (x + dx, y), "mass", int(34 * s), st.ON_ACCENT, "Bold", "mm", k=k)
    for sy in (-1, 1):
        for q in range(5):
            fx = x - mw / 2 + 10 * s + (q + 0.5) * (mw - 20 * s) / 5 + dx
            y_a = y + sy * mh / 2
            y_b = y + sy * (mh / 2 + 58 * s)
            st.box(d, (fx - 7 * s, min(y_a, y_b), fx + 7 * s, max(y_a, y_b)), SENS, None, 3, 0, k, shadow=False)

EVENTS = [(0, "impact", CRASH), (17, "decide", DECIDE), (22, "fire", FIRE), (50, "bag full", GAS),
          (75, "you meet it", PERSON), (120, "soft, emptying", S.DIM)]

def timeline(d, x0, x1, y, now, k, events=EVENTS, tmax=150, st=None, show=None, size=24, note=True):
    st = st or S
    if k <= 0.01: return
    X = lambda ms: x0 + (x1 - x0) * clamp(ms / tmax)
    st.box(d, (x0 - 30, y - 22, x1 + 30, y + 22), st.PANEL, None, 22, 0, k)
    st.box(d, (x0, y - 8, x1, y + 8), mix(st.PANEL, st.LINE, 0.18), None, 8, 0, k, shadow=False)
    if now > 0: st.box(d, (x0, y - 8, X(now), y + 8), FIRE, None, 8, 0, k, shadow=False)
    for ms in range(0, tmax + 1, 25):
        st.text(d, (X(ms), y + 48), f"{ms} ms", size - 2, st.DIM, "Bold", "mm", k=k)
    for j, (ms, lab, col) in enumerate(events):
        if show is not None and j >= show: break
        on = now >= ms
        dot(d, (X(ms), y), 14, col if on else mix(st.PANEL, col, 0.35), k, st=st)
        yy = y - 50 - (j % 3) * (size + 20)
        st.pill(d, (X(ms), yy), lab, size, col if on else mix(st.PANEL, col, 0.45), k)
    if now >= 0:
        px = X(now)
        poly(d, [(px, y + 14), (px - 14, y + 36), (px + 14, y + 36)], st.TXT, k, shadow=False, st=st)
    if note: st.text(d, (x1 + 30, y + 86), "typical frontal crash, illustrative", 20, st.DIM, "SemiBold", "rm", k=k)

def graph_axes(d, xy, k, xl, yl, st=None):
    st = st or S
    x0, y0, x1, y1 = xy
    st.box(d, (x0 - 40, y0 - 40, x1 + 40, y1 + 50), st.PANEL, None, 22, 0, k)
    st.line(d, [(x0, y1), (x1, y1)], st.LINE, 4, k)
    st.line(d, [(x0, y0), (x0, y1)], st.LINE, 4, k)
    st.text(d, (x1, y1 - 22), xl, 22, st.DIM, "Bold", "rm", k=k)
    st.text(d, (x0 + 14, y0 - 4), yl, 22, st.DIM, "Bold", "la", k=k)

def plot(d, xy, fn, xmax, ymax, col, k, upto=1.0, width=5, st=None, n=300, ymin=0.0):
    st = st or S
    if k <= 0.01: return
    x0, y0, x1, y1 = xy
    m = max(2, int(n * clamp(upto)))
    pts = []
    for i in range(m):
        xv = xmax * i / (n - 1)
        yv = clamp((fn(xv) - ymin) / (ymax - ymin), -0.05, 1.05)
        pts.append((x0 + (x1 - x0) * i / (n - 1), y1 - (y1 - y0) * yv))
    st.line(d, pts, col, width, k)
    return pts

def inflator(d, c, s, k, burn=0.0, st=None, t=0.0):
    """Cross-section of a round driver inflator: igniter in the middle, propellant, filter, gas holes."""
    st = st or S
    if k <= 0.01: return
    x, y = c
    R = 200 * s
    st.circle(d, c, R, mix(DARK, (255, 255, 255), 0.25), None, k=k)
    st.circle(d, c, R * 0.86, mix(st.PANEL, st.LINE, 0.35), None, k=k, shadow=False)        # filter ring
    for q in range(28):
        a = q / 28 * 2 * math.pi
        p = (x + R * 0.86 * math.cos(a), y + R * 0.86 * math.sin(a))
        st.line(d, [(x + R * 0.78 * math.cos(a), y + R * 0.78 * math.sin(a)), p], mix(st.LINE, st.PANEL, 0.3), 2, k)
    st.circle(d, c, R * 0.76, mix(st.PANEL, FIRE, 0.08 + 0.5 * burn), None, k=k, shadow=False)  # propellant chamber
    rng = np.random.default_rng(3)
    for q in range(46):
        a, r = rng.random() * 2 * math.pi, R * (0.3 + 0.42 * rng.random())
        p = (x + r * math.cos(a), y + r * math.sin(a))
        left = clamp(1 - burn * 1.25 + rng.random() * 0.25)
        if left > 0.05:
            st.circle(d, p, 12 * s * left, mix((150, 120, 90), FIRE, burn), None, k=k, shadow=False)
    st.circle(d, c, R * 0.2, FIRE if burn > 0 else DARK, None, k=k, shadow=False)            # igniter
    st.text(d, c, "igniter", int(24 * s), st.ON_ACCENT, "Bold", "mm", k=k)
    if burn > 0.05:
        for q in range(8):
            a = q / 8 * 2 * math.pi + 0.2
            u = (t * 1.4 + q * 0.13) % 1
            r0, r1 = R * 1.02, R * (1.1 + 0.6 * u)
            st.arrow(d, (x + r0 * math.cos(a), y + r0 * math.sin(a)), (x + r1 * math.cos(a), y + r1 * math.sin(a)),
                     GAS, max(3, int(7 * s)), k * clamp(burn * 2) * (1 - u * 0.6))

def formula(d, x, y, parts, size, col, k, st=None):
    """Draw text with subscripts: parts = [(text, is_sub)]. Returns end x. y = vertical middle."""
    st = st or S
    for txt, sub in parts:
        sz = int(size * 0.62) if sub else size
        yy = y + (size * 0.32 if sub else 0)
        st.text(d, (x, yy), txt, sz, col, "Bold", "lm", k=k)
        x += st.textlen(d, txt, sz, "Bold")
    return x

def child_seat(d, c, s, k, st=None):
    """A rear-facing child seat (generic), side view, facing left (backwards)."""
    st = st or S
    if k <= 0.01: return
    x, y = c
    poly(d, [(x - 120 * s, y - 160 * s), (x - 60 * s, y - 180 * s), (x + 100 * s, y + 40 * s), (x + 40 * s, y + 70 * s)],
         (230, 160, 70), k, st=st)
    st.box(d, (x - 120 * s, y + 40 * s, x + 120 * s, y + 90 * s), mix((230, 160, 70), DARK, 0.3), None, int(20 * s), 0, k)

def seat_side(d, x, yb, s, k, col=None, occupant=True, st=None, small=False):
    st = st or S
    if k <= 0.01: return
    col = col or mix(PERSON, DARK, 0.6)
    poly(d, [(x, yb - 300 * s), (x + 50 * s, yb - 310 * s), (x + 90 * s, yb - 30 * s), (x + 40 * s, yb - 20 * s)], col, k, st=st)
    st.box(d, (x + 30 * s, yb - 50 * s, x + 240 * s, yb), col, None, int(14 * s), 0, k)
    if occupant:
        f = 0.7 if small else 1.0
        hip = (x + 90 * s, yb - 70 * s)
        sh = (x + 100 * s, yb - (70 + 190 * f) * s)
        limb(d, hip, sh, 80 * s * f, PERSON, k, st)
        st.circle(d, (sh[0] + 20 * s, sh[1] - 70 * s * f), 46 * s * f, mix(PERSON, (255, 255, 255), 0.25), None, k=k)
        limb(d, hip, (x + 230 * s, yb - 80 * s), 54 * s * f, mix(PERSON, DARK, 0.25), k, st)

# ================= scenes =================
def s_hook(d, t, dur):
    S.chrome(d, "", "One tenth of a second", "A crash, a decision and a bag full of gas, all in about the time it takes to blink.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.2)
    # car rolls toward a wall, stops, bag pops
    hit = 3.2
    u = prog(T, 0.4, hit)
    x0 = 160 + 640 * (u * u * 0.3 + u * 0.7)
    crush = 40 * prog(T, hit, hit + 0.4)
    panel(d, (110, 250, 1210, 860), "", S.DIM, k)
    wall(d, 1120, 360, 790, 70, k)
    car(d, x0 - crush * 0, 790, 400, k, crush=crush)
    if T > hit:
        stamp(d, (1000, 330), "BANG", CRASH, 40, -8, kin(T, hit), popk(T, hit))
    kb = kin(T, hit + 1.0)
    cabin(d, 1260, 300, 0.75, kb, lean=0.3 * prog(T, hit + 2.0, hit + 3.0), bag=prog(T, hit + 1.6, hit + 2.0))
    S.pill(d, (1530, 270), "inside, a split second later", 24, S.DIM, kb)
    for i, (big, col) in enumerate((("feel", SENS), ("decide", DECIDE), ("fire", FIRE))):
        S.pill(d, (1350 + i * 170, 760), big, 32, col, kin(T, 7.0 + i * 0.6))
    if T > 9.2: stamp(d, (1560, 840), "HOW DOES IT KNOW?", S.HILITE, 36, -4, kin(T, 9.2), popk(T, 9.2))

def s_cover(d, t, dur):
    S.chrome(d, "", "Follow one crash, millisecond by millisecond", "We'll slow time right down: how the car feels the crash, decides, fires, cushions you, and what comes after.", t, dur)
    T = tl(t, dur)
    items = [("1", "Feel", "sensors that sense slowing", SENS), ("2", "Decide", "crash, or just a pothole?", DECIDE),
             ("3", "Fire", "a tiny charge, a lot of gas", FIRE), ("4", "Cushion", "a bag that lets go", GAS),
             ("5", "Partners", "belts, seats and side bags", SAFE), ("6", "Afterwards", "powder, sensors and you", S.DIM)]
    for q, (n, a, b, c) in enumerate(items):
        st = 0.4 + q * 0.9
        kk = kin(T, st)
        if kk <= 0.01: continue
        col, row = q % 3, q // 3
        x, y = 150 + col * 550, 270 + row * 230 + drop(T, st, 40)
        S.box(d, (x, y, x + 510, y + 200), S.PANEL, None, 24, 0, kk)
        S.circle(d, (x + 70, y + 70), 40 * max(0.01, popk(T, st + 0.1)), c, None, k=kk)
        S.text(d, (x + 70, y + 70), n, 38, S.ON_ACCENT, "Bold", "mm", k=kk)
        S.text(d, (x + 130, y + 70), a, 46, S.TXT, "Bold", "lm", k=kk)
        S.text(d, (x + 40, y + 150), b, 30, S.DIM, "SemiBold", "lm", k=kk)
    S.pill(d, (960, 780 + 30), "all of it inside about 150 milliseconds", 30, FIRE, kin(T, 6.6))

# ---------- STEP 1 · FEEL ----------
def s_setup(d, t, dur):
    S.chrome(d, step_title(1, "FEEL"), "Our example crash", "A belted driver at 50 km/h hits a solid wall head-on. We'll stop the clock at every step.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    panel(d, (110, 250, 1810, 640), "", S.DIM, k)
    wall(d, 1600, 300, 610, 70, k)
    u = prog(T, 0.6, 4.0)
    car(d, 220 + 900 * u, 610, 420, k)
    S.arrow(d, (230 + 900 * u, 360), (420 + 900 * u, 360), S.TXT, 6, k)
    S.pill(d, (330 + 900 * u, 310), "50 km/h", 30, CRASH, k)
    for q, (a, b, col) in enumerate((("Speed", "50 km/h (about 14 m/s)", CRASH), ("Driver", "seat belt on", SAFE),
                                     ("Wall", "solid, head-on", BRICK))):
        st = 4.4 + q * 0.9
        kk = kin(T, st)
        if kk <= 0.01: continue
        card(d, 140 + q * 560, 680 + drop(T, st, 20), 520, 120, a, b, col, kk, 38, 28)
    S.pill(d, (1690, 270 + 0), "example", 22, S.DIM, kin(T, 1.0))

def s_acu(d, t, dur):
    S.chrome(d, step_title(1, "FEEL"), "Where the car feels the crash", "A control unit near the middle holds accelerometers. Many cars add sensors near the front and in the sides.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    panel(d, (110, 250, 1190, 860), "SEEN FROM ABOVE (generic car)", S.DIM, k, 26)
    # top view car
    cx0, cy0, cx1, cy1 = 230, 380, 1080, 760
    S.box(d, (cx0, cy0, cx1, cy1), CARC, None, 90, 0, k)
    S.box(d, (cx0 + 330, cy0 + 30, cx0 + 700, cy1 - 30), mix(CARC, (255, 255, 255), 0.25), None, 40, 0, k, shadow=False)
    S.box(d, (cx0 + 640, cy0 + 40, cx0 + 700, cy1 - 40), GLASS, None, 20, 0, k, shadow=False)
    S.text(d, (cx1 - 70, (cy0 + cy1) / 2), "front", 26, S.ON_ACCENT, "Bold", "mm", k=k)
    ka = kin(T, 1.4)
    acu(d, (cx0 + 400, (cy0 + cy1) / 2 - 70, cx0 + 640, (cy0 + cy1) / 2 + 70), ka, "CONTROL UNIT")
    kf = kin(T, 3.4)
    for yy in (cy0 + 60, cy1 - 60):
        pulse = 0.5 + 0.5 * math.sin(t * 5)
        S.circle(d, (cx1 - 30, yy), 22, mix(SENS, (255, 255, 255), 0.3 * pulse), None, k=kf)
    S.pill(d, (cx1 - 30, cy0 - 30), "front sensors", 22, SENS, kf)
    ks = kin(T, 5.0)
    for yy in (cy0 + 8, cy1 - 8):
        S.circle(d, (cx0 + 520, yy), 18, SENS, None, k=ks)
    S.pill(d, (cx0 + 520, cy1 + 40), "side sensors (in many cars)", 22, SENS, ks)
    items = [("Control unit", "the brain, near the middle", DECIDE), ("Accelerometers", "feel the car slowing", SENS),
             ("Satellite sensors", "front and sides, early warning", SENS)]
    for q, (a, b, col) in enumerate(items):
        st = 1.6 + q * 1.8
        kk = kin(T, st)
        if kk <= 0.01: continue
        card(d, 1240, 270 + q * 190 + drop(T, st, 30), 570, 160, a, b, col, kk, 42, 28)

def s_mems(d, t, dur):
    S.chrome(d, step_title(1, "FEEL"), "A tiny mass on springs", "Inside the chip, a mass on springs lags behind when the car slows. The gaps change, and the chip measures them.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    panel(d, (110, 250, 1150, 860), "INSIDE AN ACCELEROMETER (simplified)", S.DIM, k, 26)
    jolt = prog(T, 4.0, 4.4) * (1 - prog(T, 7.0, 8.0))
    wob = 0.15 * math.sin(t * 18) * math.exp(-max(0, T - 4.4) * 1.2) if T > 4.4 else 0.0
    mems(d, (630, 570), 1.0, k, disp=jolt + wob)
    S.arrow(d, (300, 820), (520, 820), CRASH, 6, kin(T, 4.0))
    S.text(d, (540, 820), "car slows", 26, CRASH, "Bold", "lm", k=kin(T, 4.0))
    S.arrow(d, (900, 360), (1060, 360), SENS, 6, kin(T, 4.4))
    S.text(d, (880, 360), "mass keeps going", 24, SENS, "Bold", "rm", k=kin(T, 4.4))
    items = [("Mass on springs", "carved into the silicon", SENS), ("Fingers and gaps", "a gap change is a capacitance change", FIRE),
             ("Built for crashes", "tens of g, far more than a phone's", CRASH)]
    for q, (a, b, col) in enumerate(items):
        st = 1.4 + q * 2.4
        kk = kin(T, st)
        if kk <= 0.01: continue
        card(d, 1190, 270 + q * 190 + drop(T, st, 30), 620, 160, a, b, col, kk, 40, 26)

def s_ready(d, t, dur):
    S.chrome(d, step_title(1, "FEEL"), "Ready before you need it", "Each time you start the car, it tests itself. And it stores its own energy, in case the battery is cut.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    panel(d, (110, 250, 900, 860), "DASHBOARD", S.DIM, k, 26)
    on = T > 1.2 and T < 4.0
    S.circle(d, (505, 520), 120, mix(DARK, (255, 255, 255), 0.1), None, k=k)
    S.circle(d, (505, 520), 70, FIRE if on else mix(DARK, FIRE, 0.15), None, k=k, shadow=False)
    S.text(d, (505, 520), "SRS", 40, S.ON_ACCENT if on else mix(DARK, (255, 255, 255), 0.3), "Bold", "mm", k=k)
    S.pill(d, (505, 710), "light on at start..." if T < 4.0 else "...then off: all OK", 28, FIRE if T < 4.0 else SAFE, kin(T, 1.2))
    S.pill(d, (505, 790), "stays on = get it checked", 24, CRASH, kin(T, 5.0))
    kc = kin(T, 5.8)
    panel(d, (960, 250, 1810, 860), "ITS OWN ENERGY STORE", S.DIM, kc, 26)
    acu(d, (1010, 400, 1350, 560), kc)
    fill = prog(T, 6.4, 8.6)
    S.box(d, (1480, 360, 1660, 620), mix(S.PANEL, S.LINE, 0.2), None, 18, 0, kc)
    S.box(d, (1495, 605 - 230 * fill, 1645, 605), SAFE, None, 12, 0, kc, shadow=False)
    S.text(d, (1570, 660), "capacitor", 28, S.TXT, "Bold", "mm", k=kc)
    S.arrow(d, (1470, 480), (1370, 480), SAFE, 6, kc)
    S.pill(d, (1385, 760), "can still fire if the battery wire is cut", 24, SAFE, kin(T, 8.0))

# ---------- STEP 2 · DECIDE ----------
GXY = (230, 330, 1100, 780)

def s_signals(d, t, dur):
    S.chrome(d, step_title(2, "DECIDE"), "Three jolts. Only one is a crash", "A pothole spikes hard but briefly. Hard braking is long but gentle, about 1 g. A crash is big and keeps going.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    graph_axes(d, GXY, k, "time (ms)", "slowing (g)")
    for v in (10, 20, 30, 40):
        yy = GXY[3] - (GXY[3] - GXY[1]) * v / 45
        S.text(d, (GXY[0] - 14, yy), str(v), 20, S.DIM, "Bold", "rm", k=k)
    for ms in (0, 25, 50, 75, 100):
        S.text(d, (GXY[0] + (GXY[2] - GXY[0]) * ms / 100, GXY[3] + 24), str(ms), 20, S.DIM, "Bold", "mm", k=k)
    rows = [(a_pothole, "Pothole", "sharp, but over in a few ms", SENS, 1.2), (a_brake, "Hard braking", "about 1 g, long and gentle", SAFE, 3.6),
            (a_crash, "Crash", "tens of g, for tens of ms", CRASH, 6.0)]
    for j, (fn, a, b, col, st) in enumerate(rows):
        kk = kin(T, st)
        if kk <= 0.01: continue
        plot(d, GXY, fn, 100, 45, col, kk, upto=prog(T, st, st + 1.8), width=6, ymin=0)
        card(d, 1200, 290 + j * 175 + drop(T, st, 20), 610, 150, a, b, col, kk, 40, 26)
    S.pill(d, (665, 860 - 30), "illustrative shapes, not real data", 22, S.DIM, kin(T, 8.0))

def s_deltav(d, t, dur):
    S.chrome(d, step_title(2, "DECIDE"), "Add it up: how much speed was lost?", "It keeps a running total of speed lost in the last few tens of ms. Cross the line: deploy. Here, at about 17 ms.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    graph_axes(d, GXY, k, "time (ms)", "speed lost (km/h)")
    for v in (2, 4, 6):
        yy = GXY[3] - (GXY[3] - GXY[1]) * v / 8
        S.text(d, (GXY[0] - 14, yy), str(v), 20, S.DIM, "Bold", "rm", k=k)
    for ms in (0, 10, 20, 30, 40):
        S.text(d, (GXY[0] + (GXY[2] - GXY[0]) * ms / 40, GXY[3] + 24), str(ms), 20, S.DIM, "Bold", "mm", k=k)
    yt = GXY[3] - (GXY[3] - GXY[1]) * THRESH / 8
    dashed(d, (GXY[0], yt), (GXY[2], yt), DECIDE, 4, kin(T, 1.0), 18)
    S.pill(d, (GXY[2] - 200, yt + 34), "deploy line (set by the carmaker)", 22, DECIDE, kin(T, 1.0))
    cross_x = None
    for j, (fn, col, st) in enumerate(((a_pothole, SENS, 2.0), (a_brake, SAFE, 3.4), (a_crash, CRASH, 4.8))):
        kk = kin(T, st)
        if kk <= 0.01: continue
        ts, dv = dv_curve(fn)
        up = prog(T, st, st + 2.4)
        m = max(2, int(len(ts) * up))
        pts = [(GXY[0] + (GXY[2] - GXY[0]) * ts[i] / 40, GXY[3] - (GXY[3] - GXY[1]) * min(dv[i], 8.4) / 8) for i in range(m)]
        S.line(d, pts, col, 6, kk)
        if fn is a_crash:
            for i in range(m):
                if dv[i] >= THRESH: cross_x = (pts[i], ts[i]); break
    labs = [("pothole", SENS), ("braking", SAFE), ("crash", CRASH)]
    for j, (a, col) in enumerate(labs):
        S.pill(d, (1300, 380 + j * 90), a, 30, col, kin(T, 2.0 + j * 1.4), anchor="lm")
    if cross_x:
        p, ms = cross_x
        stamp(d, (p[0] - 20, p[1] - 90), f"DEPLOY at {ms:.0f} ms", DECIDE, 34, -6, 1.0, 1.0)
        S.pill(d, (1530, 720), "pothole and braking stay below", 26, SAFE, 1.0)
    S.pill(d, (665, 860 - 30), "illustrative numbers", 22, S.DIM, kin(T, 8.0))

def gate(d, xy, k, a_on, b_on, out, st=None):
    st = st or S
    x0, y0, x1, y1 = xy
    st.box(d, xy, S.PANEL, None, 30, 0, k)
    st.text(d, ((x0 + x1) / 2, (y0 + y1) / 2 - 20), "BOTH", 40, st.TXT, "Bold", "mm", k=k)
    st.text(d, ((x0 + x1) / 2, (y0 + y1) / 2 + 30), "agree?", 30, st.DIM, "Bold", "mm", k=k)

def s_safing(d, t, dur):
    S.chrome(d, step_title(2, "DECIDE"), "Two must agree", "A second, independent safing sensor has to agree. One faulty sensor, or one software glitch, can't fire it.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    a_on = T > 2.0
    b_on = T > 4.5 and T < 8.0 or T > 9.5
    case2 = T > 8.0 and T < 9.5
    S.chip(d, 150, 300, 420, 170, "MAIN", "crash sensing + maths", SENS if a_on else mix(S.PANEL, SENS, 0.4), k)
    S.chip(d, 150, 600, 420, 170, "SAFING", "its own sensor", SAFE if b_on else mix(S.PANEL, SAFE, 0.4), kin(T, 0.8))
    S.arrow(d, (590, 385), (800, 500), SENS if a_on else S.DIM, 6, k)
    S.arrow(d, (590, 685), (800, 580), SAFE if b_on else S.DIM, 6, kin(T, 0.8))
    S.pill(d, (690, 340), "crash!" if a_on else "...", 26, SENS, kin(T, 2.0))
    S.pill(d, (690, 740), "crash too!" if b_on else ("no crash" if case2 else "..."), 26, SAFE if b_on else CRASH if case2 else S.DIM, kin(T, 4.5))
    gate(d, (820, 420, 1120, 660), k, a_on, b_on, a_on and b_on)
    fire = a_on and b_on
    S.arrow(d, (1140, 540), (1330, 540), FIRE if fire else S.DIM, 8, kin(T, 1.4))
    S.box(d, (1350, 440, 1780, 640), FIRE if fire else mix(S.PANEL, FIRE, 0.25), None, 26, 0, kin(T, 1.4))
    S.text(d, (1565, 540), "FIRE" if fire else "hold", 56, S.ON_ACCENT if fire else S.DIM, "Bold", "mm", k=kin(T, 1.4))
    if case2: S.pill(d, (1565, 720), "one glitch on its own: no airbag", 24, CRASH, 1.0)

def s_why_fast(d, t, dur):
    S.chrome(d, step_title(2, "DECIDE"), "Why such a hurry?", "The car is slowing, but your body isn't yet. The bag must be full before you reach it, so the decision has to come early.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    lean = 0.75 * prog(T, 2.0, 7.0)
    info = cabin(d, 160, 270, 0.95, k, lean=lean, belt=False)
    S.pill(d, (500, 850), "belt hidden, to show the motion", 22, S.DIM, kin(T, 1.0))
    if T > 2.0:
        S.arrow(d, (info["head"][0] + 70, info["head"][1] - 60), (info["head"][0] + 180, info["head"][1] - 60), PERSON, 6, kin(T, 2.0))
    S.pill(d, (1460, 340), "your body keeps moving", 30, PERSON, kin(T, 2.4))
    S.pill(d, (1460, 430), "the gap to the wheel closes", 30, CRASH, kin(T, 3.6))
    S.pill(d, (1460, 520), "the bag must be full first", 30, GAS, kin(T, 5.0))
    timeline(d, 1100, 1800, 720, 75 * prog(T, 2.0, 7.0), kin(T, 5.6), show=5, size=20, note=False)

# ---------- STEP 3 · FIRE ----------
def s_squib(d, t, dur):
    S.chrome(d, step_title(3, "FIRE"), "A pulse of current", "The control unit sends a pulse to the igniter. A tiny wire or element heats in an instant and lights the charge.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    acu(d, (150, 420, 520, 600), k, glow=prog(T, 1.5, 2.0))
    on = prog(T, 2.0, 2.4)
    S.line(d, [(540, 470), (900, 470)], FIRE if on else S.LINE, 6, k)
    S.line(d, [(540, 550), (900, 550)], FIRE if on else S.LINE, 6, k)
    if on > 0.5:
        for q in range(4):
            u = (t * 1.6 + q / 4) % 1
            dot(d, (540 + 360 * u, 470), 9, FIRE, 1 - u * 0.5)
    panel(d, (920, 280, 1800, 840), "IGNITER (simplified)", S.DIM, kin(T, 0.8), 26)
    ki = kin(T, 0.8)
    S.box(d, (1000, 440, 1120, 580), DARK, None, 12, 0, ki)
    S.line(d, [(900, 470), (1060, 470), (1060, 490)], S.LINE, 5, ki)
    S.line(d, [(900, 550), (1060, 550), (1060, 530)], S.LINE, 5, ki)
    heat = prog(T, 2.6, 3.4)
    S.line(d, [(1060, 490), (1240, 490), (1240, 530), (1060, 530)], mix(S.LINE, FIRE, heat), 6, ki)
    S.box(d, (1240, 400, 1540, 620), mix((150, 120, 90), FIRE, prog(T, 3.4, 4.0)), None, 20, 0, ki)
    S.text(d, (1390, 510), "charge", 36, S.ON_ACCENT, "Bold", "mm", k=ki)
    if T > 4.0:
        stamp(d, (1600, 380), "LIT", FIRE, 40, -8, kin(T, 4.0), popk(T, 4.0))
    S.pill(d, (1180, 700), "hot element", 24, FIRE, kin(T, 3.0))
    S.pill(d, (1360, 780), "the same trick fires the belt tighteners", 24, SAFE, kin(T, 7.0))

def s_inflator(d, t, dur):
    S.chrome(d, step_title(3, "FIRE"), "A lot of gas, very fast", "The propellant burns in a few hundredths of a second and makes a lot of gas. A filter cools it and catches bits.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    panel(d, (110, 250, 1000, 860), "INFLATOR, CUT IN HALF (simplified)", S.DIM, k, 26)
    burn = prog(T, 2.0, 6.0)
    inflator(d, (555, 590), 0.95, k, burn=burn, t=t)
    items = [("Igniter", "lights the charge", FIRE), ("Propellant", "burns fast, makes gas", mix(FIRE, DARK, 0.3)),
             ("Filter", "cools the gas, catches bits", S.DIM), ("Gas out", "through holes, into the bag", GAS)]
    for q, (a, b, col) in enumerate(items):
        st = 1.2 + q * 1.6
        kk = kin(T, st)
        if kk <= 0.01: continue
        card(d, 1060, 270 + q * 145 + drop(T, st, 20), 750, 125, a, b, col, kk, 38, 26)

def s_chem(d, t, dur):
    S.chrome(d, step_title(3, "FIRE"), "What makes the gas?", "Older inflators used sodium azide, which breaks down into nitrogen gas. Newer ones use other propellants or stored gas.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    S.box(d, (150, 280, 1770, 520), S.PANEL, None, 26, 0, k)
    S.pill(d, (200, 320), "OLDER DESIGNS", 24, S.DIM, k, anchor="lm")
    y = 420
    x = formula(d, 260, y, [("2 NaN", 0), ("3", 1)], 70, S.TXT, kin(T, 0.8))
    S.arrow(d, (x + 40, y), (x + 170, y), S.TXT, 7, kin(T, 1.6))
    x2 = formula(d, x + 210, y, [("2 Na", 0)], 70, S.TXT, kin(T, 2.2))
    x3 = formula(d, x2 + 30, y, [("+ 3 N", 0), ("2", 1)], 70, GAS, kin(T, 2.8))
    S.text(d, (560, 490), "sodium azide", 26, S.DIM, "Bold", "mm", k=kin(T, 1.0))
    S.text(d, ((x + 210 + x3) / 2 + 60, 490), "sodium   +   nitrogen gas", 26, S.DIM, "Bold", "mm", k=kin(T, 3.0))
    items = [("Nitrogen", "the gas that makes up most of air", GAS), ("Clean-up", "other chemicals lock the sodium away", S.DIM),
             ("Today", "other propellants; some add stored gas", FIRE)]
    for q, (a, b, col) in enumerate(items):
        st = 4.0 + q * 1.6
        kk = kin(T, st)
        if kk <= 0.01: continue
        card(d, 150 + q * 550, 580 + drop(T, st, 20), 520, 170, a, b, col, kk, 40, 25)

def s_burst(d, t, dur):
    S.chrome(d, step_title(3, "FIRE"), "Out through the cover", "The gas rips the cover open along a weakened seam, and folded nylon unfurls. Full in a few tens of milliseconds.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    # front view of a steering wheel hub
    c = (560, 560)
    S.circle(d, c, 260, None, DARK, 34, k=k)
    S.line(d, [(c[0] - 250, c[1] + 30), (c[0] - 110, c[1] + 20)], DARK, 30, k)
    S.line(d, [(c[0] + 250, c[1] + 30), (c[0] + 110, c[1] + 20)], DARK, 30, k)
    S.line(d, [(c[0], c[1] + 110), (c[0], c[1] + 250)], DARK, 30, k)
    open_ = prog(T, 3.0, 3.6)
    S.box(d, (c[0] - 130, c[1] - 100, c[0] + 130, c[1] + 110), mix(DARK, (255, 255, 255), 0.15), None, 40, 0, k)
    dashed(d, (c[0] - 120, c[1] - 10), (c[0] + 120, c[1] - 10), FIRE, 4, kin(T, 1.2) * (1 - open_), 14)
    dashed(d, (c[0], c[1] - 95), (c[0], c[1] + 100), FIRE, 4, kin(T, 1.2) * (1 - open_), 14)
    S.pill(d, (c[0], c[1] - 160), "weakened seam", 24, FIRE, kin(T, 1.2) * (1 - open_))
    b = prog(T, 3.0, 5.0)
    if b > 0.01:
        r = 330 * ease(b)
        d.ellipse([c[0] - r + 8, c[1] - r * 0.95 + 10, c[0] + r + 8, c[1] + r * 0.95 + 10], fill=mix(S.BG, (90, 70, 50), 0.18))
        d.ellipse([c[0] - r, c[1] - r * 0.95, c[0] + r, c[1] + r * 0.95], fill=BAGC, outline=BAGL, width=4)
        for q in range(5):
            a = q / 5 * math.pi * 2 + 0.3
            S.line(d, [(c[0] + r * 0.2 * math.cos(a), c[1] + r * 0.2 * math.sin(a)), (c[0] + r * 0.75 * math.cos(a), c[1] + r * 0.75 * math.sin(a))],
                   mix(BAGC, BAGL, 0.5), 2, b)
    timeline(d, 1080, 1780, 420, 22 + 28 * prog(T, 3.0, 5.0), kin(T, 0.8), show=4, size=20, note=False)
    S.pill(d, (1430, 620), "folded nylon bag", 28, S.DIM, kin(T, 4.0))
    S.pill(d, (1430, 710), "full in a few tens of ms", 28, GAS, kin(T, 5.0))
    S.pill(d, (1430, 800), "passenger bags are bigger", 24, S.DIM, kin(T, 7.0))

# ---------- STEP 4 · CUSHION ----------
def s_vents(d, t, dur):
    S.chrome(d, step_title(4, "CUSHION"), "A bag that lets go", "As you press in, gas escapes through vents. The bag gives way gently, and it's emptying by the time the crash ends.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    lean = 0.55 * prog(T, 1.0, 4.0)
    vent = prog(T, 3.0, 7.5)
    info = cabin(d, 150, 270, 0.95, k, lean=lean, bag=1.0, vent=vent, tension=1.0)
    hub = info["hub"]
    if T > 3.0:
        for q in range(3):
            u = (t * 1.3 + q / 3) % 1
            sx, sy = hub[0] - 120, hub[1] + 120
            dot(d, (sx - 40 * u, sy + 70 * u), 10, GAS, kin(T, 3.0) * (1 - u))
        S.pill(d, (hub[0] - 150, hub[1] + 230), "vent", 24, GAS, kin(T, 3.0))
    timeline(d, 1080, 1780, 420, 50 + 70 * prog(T, 1.0, 7.5), kin(T, 0.8), size=20, note=False)
    S.pill(d, (1430, 620), "full, then you meet it", 28, PERSON, kin(T, 2.0))
    S.pill(d, (1430, 710), "gas pushed out through vents", 28, GAS, kin(T, 3.6))
    S.pill(d, (1430, 800), "a cushion, not a wall", 28, SAFE, kin(T, 6.0))

def s_physics(d, t, dur):
    S.chrome(d, step_title(4, "CUSHION"), "Same speed, longer stop, smaller force", "Stopping from 50 km/h in 5 cm averages about 200 g. Stretch it to 50 cm and it's about 20 g. Ten times gentler.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    rows = [("Stop in 5 cm", "hard surface", 0.05, CRASH, "about 200 g", 1.0), ("Stop in 50 cm", "belt + airbag + crumple", 0.5, SAFE, "about 20 g", 4.0)]
    for j, (a, b, dist, col, res, st) in enumerate(rows):
        kk = kin(T, st)
        if kk <= 0.01: continue
        y = 280 + j * 290 + drop(T, st, 20)
        S.box(d, (130, y, 1790, y + 250), S.PANEL, None, 24, 0, kk)
        S.text(d, (180, y + 55), a, 44, S.TXT, "Bold", "lm", k=kk)
        S.text(d, (180, y + 110), b, 28, S.DIM, "SemiBold", "lm", k=kk)
        x0 = 180
        xs = x0 + 1100 * dist
        S.box(d, (x0, y + 165, x0 + 1100 * 0.5, y + 205), mix(S.PANEL, S.LINE, 0.12), None, 12, 0, kk, shadow=False)
        S.box(d, (x0, y + 165, xs, y + 205), col, None, 12, 0, kk, shadow=False)
        u = prog(T, st + 0.6, st + 2.2)
        S.circle(d, (x0 + (xs - x0) * u, y + 185), 24, PERSON, None, k=kk)
        S.text(d, (xs + 40, y + 185), f"{int(dist * 100)} cm", 26, col, "Bold", "lm", k=kk)
        bar = 1.0 if dist < 0.1 else 0.1
        S.box(d, (1180, y + 70, 1180 + 560 * bar * prog(T, st + 1.4, st + 2.2), y + 120), col, None, 14, 0, kk, shadow=False)
        S.text(d, (1180, y + 165), res, 40, col, "Bold", "la", k=kin(T, st + 2.0))
        S.text(d, (1180, y + 30), "average force", 22, S.DIM, "Bold", "la", k=kk)
    S.pill(d, (960, 870), "example, simplified: steady slowing from 14 m/s", 22, S.DIM, kin(T, 7.0))

def s_spread(d, t, dur):
    S.chrome(d, step_title(4, "CUSHION"), "Spread the load", "Instead of one hard spot, the bag pushes on your whole head and chest, and stops your head whipping forward.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    for j, (title, col, big) in enumerate((("Hard rim", CRASH, False), ("Airbag", SAFE, True))):
        st = 0.6 + j * 3.0
        kk = kin(T, st)
        if kk <= 0.01: continue
        x = 160 + j * 830
        panel(d, (x, 260, x + 770, 840), title.upper(), col, kk, 28)
        hc = (x + 300, 500)
        S.circle(d, hc, 95, mix(PERSON, (255, 255, 255), 0.25), None, k=kk)
        S.box(d, (x + 210, 590, x + 390, 800), PERSON, None, 60, 0, kk)
        if big:
            d.ellipse([x + 400, 330, x + 700, 800], fill=S.fade(BAGC, kk), outline=S.fade(BAGL, kk), width=4)
            for q in range(7):
                yy = 400 + q * 60
                S.arrow(d, (x + 470, yy), (x + 410 - 0 * q, yy), col, 5, kin(T, st + 1.0))
        else:
            S.line(d, [(x + 520, 380), (x + 560, 640)], DARK, 30, kk)
            S.arrow(d, (x + 500, 500), (x + 405, 500), col, 9, kin(T, st + 1.0))
            dot(d, (x + 395, 500), 16, col, kin(T, st + 1.0))
        S.pill(d, (x + 385, 870 - 40), "one small spot" if not big else "spread over head and chest", 26, col, kin(T, st + 1.4))

# ---------- STEP 5 · PARTNERS ----------
def s_belt(d, t, dur):
    S.chrome(d, step_title(5, "PARTNERS"), "The belt goes first", "Pretensioners fire too and pull the slack out. The belt holds you in place. That's why it's called a supplemental restraint.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    ten = prog(T, 1.6, 2.2)
    cabin(d, 150, 270, 0.95, k, lean=0.05 * (1 - ten), bag=prog(T, 4.0, 4.6), tension=ten)
    if T > 1.6:
        stamp(d, (760, 310), "BELT TIGHTENS", SAFE, 30, -6, kin(T, 1.6), popk(T, 1.6))
    items = [("Pretensioner", "pulls the belt tight in milliseconds", SAFE), ("Load limiter", "lets the belt give a little", SAFE),
             ("SRS", "supplemental restraint system", DECIDE)]
    for q, (a, b, col) in enumerate(items):
        st = 3.0 + q * 1.8
        kk = kin(T, st)
        if kk <= 0.01: continue
        card(d, 1070, 280 + q * 180 + drop(T, st, 20), 740, 150, a, b, col, kk, 40, 27)
    S.pill(d, (1440, 830), "airbags are designed to work with belts", 26, CRASH, kin(T, 8.4))

def s_smart(d, t, dur):
    S.chrome(d, step_title(5, "PARTNERS"), "It checks who's sitting there", "Sensors help it pick one stage, both, or none. Never put a rear-facing child seat in front of an active airbag.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    panel(d, (110, 250, 700, 860), "PASSENGER SEAT", S.DIM, k, 26)
    seat_side(d, 250, 730, 1.0, k)
    S.box(d, (290, 734, 500, 748), SENS, None, 6, 0, kin(T, 1.0), shadow=False)
    S.pill(d, (405, 800), "weight / buckle sensors", 22, SENS, kin(T, 1.0))
    kd = kin(T, 2.4)
    panel(d, (740, 250, 1240, 860), "TWO-STAGE INFLATOR", S.DIM, kd, 26)
    for q, (lab, on) in enumerate((("stage 1", T > 3.2), ("stage 2", T > 4.4))):
        S.circle(d, (990, 420 + q * 170), 70, FIRE if on else mix(S.PANEL, FIRE, 0.3), None, k=kd)
        S.text(d, (990, 420 + q * 170), lab, 28, S.ON_ACCENT if on else S.DIM, "Bold", "mm", k=kd)
    S.pill(d, (990, 790), "softer or harder, as needed", 22, FIRE, kin(T, 5.0))
    kc = kin(T, 6.0)
    panel(d, (1280, 250, 1810, 860), "NEVER", CRASH, kc, 28)
    child_seat(d, (1520, 600), 1.2, kc)
    S.arrow(d, (1760, 470), (1680, 500), FIRE, 7, kc)
    cross_mark(d, (1545, 470), 160, CRASH, kin(T, 7.0))
    S.pill(d, (1545, 790), "rear-facing seat + active airbag", 22, CRASH, kin(T, 7.0))

def s_side(d, t, dur):
    S.chrome(d, step_title(5, "PARTNERS"), "Side crashes: even less time", "In a side crash there is very little space, so the decision must be quicker. Curtain airbags often stay up longer.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    panel(d, (110, 250, 1090, 860), "SEEN FROM BEHIND (simplified)", S.DIM, k, 26)
    # car cross-section from behind
    cx = 600
    push = 40 * prog(T, 2.0, 2.6)
    poly(d, [(cx - 300 + push, 760), (cx - 300 + push, 520), (cx - 230, 380), (cx + 230, 380), (cx + 300, 520), (cx + 300, 760)], CARC, k)
    S.box(d, (cx - 220, 410, cx + 220, 500), GLASS, None, 16, 0, k, shadow=False)
    S.circle(d, (cx - 120, 540), 50, mix(PERSON, (255, 255, 255), 0.25), None, k=k)
    S.box(d, (cx - 180, 600, cx - 60, 760), PERSON, None, 40, 0, k)
    # other car from the left
    u = prog(T, 0.6, 2.0)
    S.box(d, (130, 560, 130 + 160 * u + 10, 720), mix(CRASH, DARK, 0.2), None, 20, 0, k)
    if T > 2.0: stamp(d, (240, 470), "SIDE HIT", CRASH, 30, -6, kin(T, 2.0), popk(T, 2.0))
    ks = prog(T, 3.0, 3.4)
    if ks > 0.01:
        d.ellipse([cx - 290 + push, 560, cx - 200 + push, 740], fill=S.fade(BAGC, ks), outline=S.fade(BAGL, ks), width=3)
    kc = prog(T, 3.4, 4.0)
    if kc > 0.01:
        S.box(d, (cx - 260, 390, cx - 160, 520), BAGC, BAGL, 30, 3, kc)
    S.circle(d, (cx - 285 + push, 640), 16, SENS, None, k=kin(T, 1.0))
    S.pill(d, (cx - 160, 820), "pressure sensor in the door (some cars)", 22, SENS, kin(T, 1.0))
    items = [("Very little space", "just the door's thickness", CRASH), ("Faster decision", "sensors close to the impact", SENS),
             ("Curtain airbags", "stay inflated longer, for rollovers", GAS)]
    for q, (a, b, col) in enumerate(items):
        st = 4.0 + q * 1.6
        kk = kin(T, st)
        if kk <= 0.01: continue
        card(d, 1140, 280 + q * 180 + drop(T, st, 20), 670, 150, a, b, col, kk, 40, 27)

# ---------- STEP 6 · AFTERWARDS ----------
def s_powder(d, t, dur):
    S.chrome(d, step_title(6, "AFTERWARDS"), "That cloud isn't smoke", "The white haze is mostly powder, often cornstarch or talc, that helps the folded bag open. Plus a little residue.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    cabin(d, 150, 270, 0.95, k, lean=0.25, bag=1.0, vent=1.0, tension=1.0)
    rng = np.random.default_rng(9)
    for q in range(60):
        a, r = rng.random() * 2 * math.pi, 40 + 260 * rng.random()
        drift = (t * 18 * (0.4 + rng.random())) % 120
        p = (560 + r * math.cos(a) * 1.3, 450 + r * math.sin(a) * 0.7 - drift)
        S.circle(d, p, 6 + 10 * rng.random(), mix(S.BG, (255, 255, 255), 0.85), None, k=kin(T, 0.8) * 0.9, shadow=False)
    if T > 1.6: stamp(d, (560, 300), "NOT A FIRE", SAFE, 34, -5, kin(T, 1.6), popk(T, 1.6))
    items = [("Mostly powder", "helps the folded fabric slide open", S.DIM), ("A little residue", "from the burnt propellant", FIRE),
             ("Bag already soft", "it emptied through its vents", GAS)]
    for q, (a, b, col) in enumerate(items):
        st = 3.0 + q * 1.8
        kk = kin(T, st)
        if kk <= 0.01: continue
        card(d, 1070, 280 + q * 180 + drop(T, st, 20), 740, 150, a, b, col, kk, 40, 27)

def s_once(d, t, dur):
    S.chrome(d, step_title(6, "AFTERWARDS"), "Strictly one use", "A fired airbag can't be refilled: the module is replaced. Many control units also save what the sensors saw.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    panel(d, (110, 250, 900, 860), "", S.DIM, k)
    inflator(d, (505, 520), 0.75, k, burn=1.0, t=0)
    S.pill(d, (505, 760), "used up: replace the module", 28, CRASH, kin(T, 1.4))
    kc = kin(T, 3.4)
    panel(d, (960, 250, 1810, 860), "CRASH DATA (example)", S.DIM, kc, 26)
    gx = (1040, 360, 1730, 640)
    S.line(d, [(gx[0], gx[3]), (gx[2], gx[3])], S.LINE, 3, kc)
    plot(d, gx, a_crash, 100, 40, CRASH, kc, upto=prog(T, 3.8, 6.0), width=5)
    S.text(d, (gx[0], gx[1] - 10), "slowing", 22, S.DIM, "Bold", "la", k=kc)
    for q, (a, col) in enumerate((("speed before the crash", SENS), ("belt buckled?", SAFE), ("when each part fired", FIRE))):
        S.pill(d, (1385, 700 + q * 56), a, 24, col, kin(T, 6.4 + q * 0.6))

def s_distance(d, t, dur):
    S.chrome(d, step_title(6, "AFTERWARDS"), "Give it room to work", "Sit back, about 25 cm (10 in) from chest to wheel centre. Belt on, hands on the sides, feet off the dash.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    info = cabin(d, 150, 270, 0.95, k, lean=0.0, tension=0.0)
    ch = (info["sh"][0] + 40, info["sh"][1] + 60)
    hub = info["hub"]
    kk = kin(T, 1.4)
    S.arrow(d, (ch[0] + 10, ch[1] + 40), (hub[0] - 10, ch[1] + 40), FIRE, 5, kk)
    S.arrow(d, (hub[0] - 10, ch[1] + 40), (ch[0] + 10, ch[1] + 40), FIRE, 5, kk)
    S.pill(d, ((ch[0] + hub[0]) / 2, ch[1] + 90), "about 25 cm", 26, FIRE, kk)
    tips = [("Sit back", "about 25 cm, chest to wheel centre", FIRE), ("Belt on", "every trip, every seat", SAFE),
            ("Hands on the sides", "not across the middle", SENS), ("Feet down", "never on the dashboard", CRASH)]
    for q, (a, b, col) in enumerate(tips):
        st = 2.4 + q * 1.4
        kq = kin(T, st)
        if kq <= 0.01: continue
        card(d, 1070, 270 + q * 145 + drop(T, st, 20), 740, 125, a, b, col, kq, 38, 25)

def s_story(d, t, dur):
    S.chrome(d, "THE WHOLE STORY", "One crash, start to finish", "Impact. Decide at about 17 ms. Fire. Full by about 50. You meet it. By about 120 ms, it's soft and emptying.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    now = 150 * prog(T, 0.8, 9.0)
    timeline(d, 220, 1700, 470, now, k, size=26)
    cabin(d, 700, 540, 0.55, kin(T, 1.0), lean=0.5 * prog(now, 40, 90), bag=prog(now, 22, 50), vent=prog(now, 75, 130), tension=prog(now, 17, 24))
    S.pill(d, (420, 700), f"{now:.0f} ms", 40, FIRE, k)
    S.pill(d, (1500, 700), "a blink takes about 100 ms or more", 24, S.DIM, kin(T, 9.0))

def s_recap(d, t, dur):
    S.chrome(d, "RECAP", "How an airbag knows", "Feel the slowing. Add up speed lost. Two sensors agree. Fire. Fill. Let go. All with your belt doing its job.", t, dur)
    T = tl(t, dur)
    cards = [("1", "Feel", "accelerometers sense slowing", SENS), ("2", "Decide", "speed lost crosses a line", DECIDE),
             ("3", "Agree", "a second sensor must confirm", SAFE), ("4", "Fire", "igniter lights the propellant", FIRE),
             ("5", "Fill & vent", "full fast, then softens", GAS), ("6", "With the belt", "it's a supplement", PERSON)]
    for q, (n, a, b, c) in enumerate(cards):
        st = 0.4 + q * 1.1
        kk = kin(T, st)
        if kk <= 0.01: continue
        col, row = q % 3, q // 3
        x, y = 150 + col * 550, 270 + row * 270 + drop(T, st, 50)
        S.box(d, (x, y, x + 510, y + 230), S.PANEL, None, 24, 0, kk)
        S.circle(d, (x + 70, y + 70), 40 * max(0.01, popk(T, st + 0.1)), c, None, k=kk)
        S.text(d, (x + 70, y + 70), n, 38, S.ON_ACCENT, "Bold", "mm", k=kk)
        S.text(d, (x + 125, y + 70), a, 42, S.TXT, "Bold", "lm", k=kk)
        S.text(d, (x + 40, y + 165), b, 30, S.DIM, "SemiBold", "lm", k=kk)

def s_end(d, t, dur):
    T = tl(t, dur)
    k = kin(T, 0.3, 0.6)
    S.pill(d, (W // 2, 230 + drop(T, 0.3, 30)), "NEXT EPISODE", 30, S.ACCENT, k)
    S.text(d, (W // 2, 330), "How does your phone's fingerprint", 56, S.TXT, "Bold", "mm", k=kin(T, 0.8, 0.6))
    S.text(d, (W // 2, 400), "sensor read your finger?", 44, S.DIM, "Bold", "mm", k=kin(T, 0.8, 0.6))
    kb = kin(T, 1.8)
    c = (W // 2, 660)
    for q in range(7):
        r = 40 + q * 26
        pts = [(c[0] + r * 0.8 * math.cos(a), c[1] + r * math.sin(a)) for a in np.linspace(-math.pi * 0.95, math.pi * 0.15, 30)]
        S.line(d, pts, mix(S.ACCENT, S.TXT, q / 9), 7, kb)
    S.text(d, (W // 2, 950), "Subscribe so you don't miss it", 40, S.TXT, "SemiBold", "mm", k=kin(T, 3.0))

SCENES = [("01_hook", s_hook, 12), ("02_cover", s_cover, 12),
          ("03_setup", s_setup, 12), ("04_acu", s_acu, 12), ("05_mems", s_mems, 12), ("06_ready", s_ready, 12),
          ("07_signals", s_signals, 12), ("08_deltav", s_deltav, 12), ("09_safing", s_safing, 12), ("10_why_fast", s_why_fast, 12),
          ("11_squib", s_squib, 12), ("12_inflator", s_inflator, 12), ("13_chem", s_chem, 12), ("14_burst", s_burst, 12),
          ("15_vents", s_vents, 12), ("16_physics", s_physics, 12), ("17_spread", s_spread, 12),
          ("18_belt", s_belt, 12), ("19_smart", s_smart, 12), ("20_side", s_side, 12),
          ("21_powder", s_powder, 12), ("22_once", s_once, 12), ("23_distance", s_distance, 12),
          ("24_story", s_story, 12), ("25_recap", s_recap, 12), ("26_end", s_end, 8)]

NARRATION = {
 "01_hook": "Imagine a car hitting a wall. Bang. By the time you could blink, an airbag has already burst out, filled up, caught the driver, and started to go soft again. But how does the car know this is a real crash, and not just a pothole? And how does it make a bag of gas appear that fast?",
 "02_cover": "Let's follow one crash, millisecond by millisecond. First, how the car feels the crash. Then, how it decides. Then, how it fires, and how the bag cushions you. Then the partners that work alongside it. And finally, what happens afterwards. All of it, in about a hundred and fifty thousandths of a second.",
 "03_setup": "Step one: feel. Here's our example. A driver, wearing a seat belt, is travelling at fifty kilometres an hour, that's about fourteen metres every second. And they hit a solid wall, head-on. It's a simple, nasty crash. Let's stop the clock, right at the moment the bumper touches the wall.",
 "04_acu": "The car feels the crash with accelerometers. The main ones live in a control unit, usually somewhere near the middle of the car. Many cars also have satellite sensors, near the front, where the crash arrives first, and in the sides, for side impacts. They all report to the control unit, which is the brain of the system.",
 "05_mems": "So what's inside an accelerometer? A tiny mass, carved out of silicon, held on springs. When the car slows suddenly, the mass tries to keep going, so it shifts a little. That changes the gaps between its fingers and the fixed fingers around it, and the chip measures that as a change in capacitance. Crash sensors are built for tens of g, far more than the one in your phone.",
 "06_ready": "And the system gets ready long before any crash. Each time you start the car, the control unit tests itself and its circuits. That's why the airbag light comes on for a moment, then goes out. If it stays on, get it checked. It also keeps its own store of energy in a capacitor, so it can still fire, even if the crash cuts the battery wire.",
 "07_signals": "Step two: decide. Here's the hard part. Cars get jolted all the time. A pothole gives a sharp spike, but it's over in a few milliseconds. Hard braking lasts much longer, but it's gentle, about one g. A crash is different. It's big, tens of g, and it keeps going. The control unit has to tell these apart, every single time.",
 "08_deltav": "One key trick is to add it up. The control unit keeps a running total of how much speed the car has lost, over the last few tens of milliseconds. The pothole barely moves it. Braking creeps up slowly. But the crash shoots up, and crosses the deploy line set by the carmaker. In our example, that happens at about seventeen milliseconds. Real systems also look at the shape of the signal, and the other sensors.",
 "09_safing": "But one sensor saying crash isn't enough. A second, independent sensor, called the safing sensor, has to agree. Only when both say yes can the airbag fire. So a single faulty sensor, or a single software glitch, can't set it off on its own. Two keys, one lock.",
 "10_why_fast": "So why the hurry? Because the car is slowing down, but your body isn't, yet. It keeps moving forward at almost the old speed, and the gap to the steering wheel closes fast. The bag has to be completely full before you reach it. Working backwards from that, the decision has to come within the first couple of tens of milliseconds.",
 "11_squib": "Step three: fire. The control unit sends a pulse of current down the wires to the igniter. Inside, a tiny wire or element heats up in an instant, and lights a small charge. It's a bit like a very fast, very reliable match. And here's a bonus: the same trick is used to fire the seat belt tighteners, too.",
 "12_inflator": "The igniter sets off the main propellant inside the inflator. It burns in a few hundredths of a second, and turns into a lot of gas, very quickly. Before that gas reaches the bag, it goes through a filter, which cools it down and catches any solid bits. Then it rushes out through holes, into the folded bag.",
 "13_chem": "So what's the gas? Many older inflators used a chemical called sodium azide. When it's lit, it breaks down into sodium, and nitrogen gas. Nitrogen is the same gas that makes up most of the air you breathe. Other chemicals were added to lock the sodium away safely. Today, most inflators use other propellants, and some add a bottle of stored gas.",
 "14_burst": "The gas has nowhere to go but out. The steering wheel cover has a weakened seam, built in on purpose, and the bag tears straight through it. Folded nylon unfurls towards you. In our example, the bag is fully inflated around fifty milliseconds after the bumper first touched the wall. The passenger's bag is bigger, because it has to reach right across the dashboard.",
 "15_vents": "Step four: cushion. Here's something surprising. An airbag isn't meant to stay hard. As your body presses into it, gas is pushed out through vents in the fabric. So the bag gives way gently, slowing you down over a longer distance. By the time the crash is over, it's already going soft. A cushion, not a wall.",
 "16_physics": "Why does that matter so much? It's all about stopping distance. Stop from fifty kilometres an hour in just five centimetres, and the average force is about two hundred g. Stretch the same stop over fifty centimetres, thanks to the crumple zone, the belt and the airbag together, and it drops to about twenty g. Same speed, ten times gentler.",
 "17_spread": "The airbag also spreads the force out. Without it, your head might hit a hard rim, and all the force lands on one small spot. With it, the push is spread over your whole face and chest, at once. It also stops your head from whipping forward, while the belt holds your body in place.",
 "18_belt": "Step five: the partners. In fact, the belt usually acts first. At the same moment the airbag is triggered, small charges called pretensioners pull the belt tight, removing the slack. Then a load limiter lets the belt give a little, so it doesn't push too hard on your chest. That's why airbags are called a supplemental restraint system. They're designed to work with belts, not instead of them.",
 "19_smart": "Modern systems also check who's sitting there. Sensors in the seat and the buckle help the control unit decide. Many inflators have two stages, so it can fire one, both, or wait a little between them, for a softer or harder bag. It can also switch the passenger airbag off. And remember: never put a rear-facing child seat in front of an active airbag.",
 "20_side": "Side crashes are even harder. There.s very little crumple space, often not much more than the thickness of a door between you and the other car. So the decision has to be even quicker. In some cars, pressure sensors inside the doors feel the door being squashed. Side airbags and curtain airbags fill the gap, and curtain airbags often stay inflated longer, to help in a rollover.",
 "21_powder": "Step six: afterwards. People often think the car is on fire, because a white cloud fills the cabin. But it's mostly powder, often cornstarch or talc, used to help the tightly folded fabric slide open. Plus a little residue from the propellant. And by now, the bag has already emptied through its vents.",
 "22_once": "An airbag is strictly one use. It can't be refilled. After it fires, the module has to be replaced, along with other parts. And many control units also save a short record of the crash: how fast the car was going, whether the belt was buckled, and when each part fired. Investigators can read it later.",
 "23_distance": "So how do you help your airbag help you? Sit back. A common guide is about twenty five centimetres, or ten inches, from your chest to the centre of the wheel. Wear your belt on every trip. Keep your hands on the sides of the wheel, not across the middle. And never rest your feet on the dashboard.",
 "24_story": "So here's the whole story on one timeline. The bumper hits the wall. At about seventeen milliseconds, the control unit decides. A moment later, the igniter fires. By about fifty, the bag is full. You meet it, and it vents. And by about a hundred and twenty milliseconds, it's soft and emptying. A blink takes about a tenth of a second, or more.",
 "25_recap": "Let's recap! Accelerometers feel the car slowing. The control unit adds up how much speed is lost, and checks it against a line. A second sensor has to agree. An igniter lights the propellant, and the gas fills the bag in a few tens of milliseconds. Then it vents, to catch you gently. And it all works best with your belt on.",
 "26_end": "Next episode: how does your phone's fingerprint sensor read your finger? Subscribe so you don't miss it!",
}
OUTPUT = "how_car_airbags_fire_ep48_narrated.mp4"

def render(name, fn, dur): S.render_to("ep48", name, fn, dur)

if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(S.preview("ep48", SCENES))
