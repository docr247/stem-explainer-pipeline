"""Tech 101, episode 47: How does an aeroplane wing actually create lift?  (chalk style, myth-buster)

Three myths, tested: 1 "equal transit time" (false: air over the top reaches the trailing edge first, nothing makes
the halves meet, the path is only a few percent longer and the story can't explain flat or inverted wings),
2 "it's Bernoulli OR Newton" (false: pressure on the surface and downwash are two descriptions of one flow),
3 "a wing needs a curved top" (false: angle of attack turns the air; flat paper wings and symmetric aerofoils lift;
inverted flight works with enough angle; camber adds lift at zero angle and efficiency).
Chapters: 1 myth 1 (smoke-puff race), 2 turning air (downwash, Newton, the pressure pattern, speed and pressure,
how small the pressure difference is), 3 the angle (angle of attack, what lift depends on, stall, flaps and slats),
4 myth 3 (flat, symmetric, inverted), 5 the wingtips (vortices, induced drag, long wings and winglets, spacing),
6 up high (thin air, faster true speed).

The streamlines, smoke-puff race, pressure colours, surface arrows and the speeds quoted come from an ideal
(inviscid) potential-flow model of a Joukowski aerofoil with the Kutta condition (src/wingflow.py), labelled
on screen as a model. The stall scene, the lift-vs-angle chart and the tip vortices are hand-drawn sketches
and labelled illustrative. Numbers: stall "often around 15 degrees for many wings" (typical); example wing
loading 700 kg/m^2 -> 700 x 9.81 = about 6,900 Pa, vs 101,325 Pa standard sea-level pressure (computed);
density at about 11 km roughly 30% of sea level (standard atmosphere, typical) -> speed factor sqrt(1/0.3)
computed. No brands, logos or real aircraft: generic sketches only.
"""
import math, sys, cmath
import numpy as np
from PIL import Image
import style
from style import clamp, ease, prog, grow, mix
from ep4 import A, lerp, write, sketch_box, cross, tick
from ep20 import chalk, chalk_arrow
from ep14 import verdict, myth_card
import wingflow as WF

S = style.get("chalk")
W, H, FPS = S.W, S.H, S.FPS
VOICE, SPEED, LANG = S.VOICE, S.SPEED, S.LANG

HI, OK, BAD = S.HILITE, S.GOOD, S.BAD
AIR = S.ACCENT                      # moving air: chalk blue
LIFT = S.GOOD                       # lift arrows: green
DOWN = S.EXTRA                      # downwash: lilac
LOWC, HIGHC = (110, 170, 250), (250, 120, 110)   # low pressure blue, high pressure red
WINGF = mix(S.BG, S.LINE, 0.28)     # wing fill
DARK = mix(S.BG, (0, 0, 0), 0.18)

ALPHA = 6.0                          # angle of attack used for most model pictures (example)
MU = (-0.09, 0.09)                   # cambered Joukowski aerofoil (about 12% thick)
MU_SYM = (-0.09, 0.0)                # symmetric aerofoil
MU_INV = (-0.09, -0.09)              # the cambered wing, flipped upside down

# ---- numbers computed from the model / simple arithmetic (shown on screen and quoted in the narration)
_P = WF.params(ALPHA, complex(*MU))
def _speed(x, y, P=_P):
    c, ok = WF.velocity(WF.unrot(complex(x, y), P[0]), P)
    return abs(c)
_surf = WF.surface(_P)
_top0 = max(p.imag for p in _surf if abs(p.real) < 0.05)
_bot0 = min(p.imag for p in _surf if abs(p.real) < 0.05)
V_TOP = _speed(0.0, _top0 + 0.08)    # about 1.35 x the oncoming air
V_BOT = _speed(0.0, _bot0 - 0.08)    # about 0.82 x
LOAD = 700                           # example wing loading, kg per square metre
DP = LOAD * 9.81                     # Pa
P_ATM = 101325
DP_PCT = 100 * DP / P_ATM
RHO_HIGH = 0.30                      # density at ~11 km as a fraction of sea level (typical, standard atmosphere)
SPEED_UP = math.sqrt(1 / RHO_HIGH)


# ======================================================================= model drawing helpers
def view(cx, cy, sc):
    return lambda x, y: (cx + x * sc, cy - y * sc)


def wing_poly(v, alpha=ALPHA, mu=MU, flip=False):
    P = WF.params(alpha, complex(*mu))
    return [v(p.real, -p.imag if flip else p.imag) for p in WF.surface(P, 120)]


def wing(d, v, k, alpha=ALPHA, mu=MU, col=None, fill=None, st=S, width=5):
    if k <= 0.01: return
    poly = wing_poly(v, alpha, mu)
    d.polygon(poly, fill=st.fade(fill or WINGF, clamp(k * 1.5)))
    chalk(d, poly, col or st.LINE, k, width, st)


def stag(alpha=ALPHA, mu=MU):
    return _stag(alpha, mu)


_STAG = {}
def _stag(alpha, mu):
    key = (alpha, mu)
    if key not in _STAG: _STAG[key] = WF.stagnation_y(alpha, mu)
    return _STAG[key]


OFFS = (-1.9, -1.35, -0.9, -0.5, -0.2, 0.2, 0.5, 0.85, 1.25, 1.7, 2.2)


def lines_y(alpha=ALPHA, mu=MU, offs=OFFS):
    s0 = stag(alpha, mu)
    return [round(s0 + o, 4) for o in offs]


def clip_pts(pts, box):
    x0, y0, x1, y1 = box
    segs, cur = [], []
    for p in pts:
        if x0 <= p[0] <= x1 and y0 <= p[1] <= y1: cur.append(p)
        else:
            if len(cur) > 1: segs.append(cur)
            cur = []
    if len(cur) > 1: segs.append(cur)
    return segs


def streamlines(d, v, k, box, alpha=ALPHA, mu=MU, col=None, width=3, offs=OFFS, st=S, colfn=None):
    if k <= 0.01: return
    for i, y in enumerate(lines_y(alpha, mu, offs)):
        path = WF.trace(y, alpha, mu)
        pts = [v(x, yy) for _, x, yy in path[::5]]
        c = colfn(i, y) if colfn else (col or mix(st.BG, AIR, 0.7))
        for seg in clip_pts(pts, box):
            chalk(d, seg, c, k, width, st)


def flow_dots(d, v, t, k, box, alpha=ALPHA, mu=MU, col=None, rate=0.9, gap=0.55, r=6, offs=OFFS, st=S):
    """Dots carried along the streamlines at the model's local speed (equal time steps between dots)."""
    if k <= 0.01: return
    for y in lines_y(alpha, mu, offs):
        path = WF.trace(y, alpha, mu)
        T = path[-1][0]
        n = int(T / gap)
        for j in range(n):
            tt = (t * rate + j * gap) % T
            p = v(*WF.at_time(path, tt))
            if box[0] <= p[0] <= box[2] and box[1] <= p[1] <= box[3]:
                st.circle(d, p, r, col or AIR, None, 3, k)


_PIMG = {}
def pressure_img(v, box, alpha=ALPHA, mu=MU, res=6):
    """Colour map of the model's pressure: blue = below the surrounding air pressure, red = above."""
    key = (box, alpha, mu, v(0, 0), v(1, 0))
    if key in _PIMG: return _PIMG[key]
    x0, y0, x1, y1 = box
    (ox, oy), (px, _) = v(0, 0), v(1, 0)
    sc = px - ox
    nx, ny = int((x1 - x0) / res), int((y1 - y0) / res)
    cp = WF.cp_field(alpha, nx, ny, (x0 - ox) / sc, (x1 - ox) / sc, (oy - y1) / sc, (oy - y0) / sc, mu)
    rgba = np.zeros((ny, nx, 4), np.float32)
    lo = np.clip(-np.nan_to_num(cp, nan=0.0) / 1.3, 0, 1)
    hi = np.clip(np.nan_to_num(cp, nan=0.0) / 0.8, 0, 1)
    for c in range(3):
        rgba[..., c] = np.where(lo > 0, LOWC[c], HIGHC[c])
    rgba[..., 3] = 255 * 0.85 * np.maximum(lo, hi) ** 0.8
    rgba[np.isnan(cp), 3] = 0
    im = Image.fromarray(rgba.astype("uint8"), "RGBA").resize((int(x1 - x0), int(y1 - y0)), Image.BICUBIC)
    _PIMG[key] = im
    return im


def paste_pressure(d, v, box, k, alpha=ALPHA, mu=MU):
    if k <= 0.01: return
    im = pressure_img(v, box, alpha, mu)
    if k < 0.99:
        a = im.getchannel("A").point(lambda p: int(p * k))
        im = im.copy(); im.putalpha(a)
    d._image.paste(im, (int(box[0]), int(box[1])), im)


def surface_arrows(d, v, k, alpha=ALPHA, mu=MU, n=34, scale=60, st=S):
    """Pressure arrows on the surface: pointing away where pressure is low (suction), pushing in where it's high."""
    if k <= 0.01: return
    P = WF.params(alpha, complex(*mu))
    pts = WF.surface(P, 200)
    for i in range(0, 200, max(1, 200 // n)):
        p0, p1 = pts[i], pts[(i + 1) % 200]
        tang = p1 - p0
        if abs(tang) < 1e-9: continue
        nrm = -1j * tang / abs(tang)                    # outward normal (surface runs anticlockwise)
        q = p0 + nrm * 0.06
        c, ok = WF.velocity(WF.unrot(q, P[0]), P)
        if not ok: continue
        cp = 1 - abs(c) ** 2
        L = min(1.6, abs(cp)) * scale / 60
        a = v(p0.real, p0.imag)
        b = v((p0 + nrm * L * 0.55).real, (p0 + nrm * L * 0.55).imag)
        if L * scale < 8: continue
        if cp < 0: chalk_arrow(d, a, b, LOWC, k, 3, st)
        else: chalk_arrow(d, b, a, HIGHC, k, 3, st)


# ======================================================================= sketch helpers
def plane_side(d, cx, cy, s, k, st=S, col=None):
    """A generic airliner seen from the side, nose to the left."""
    if k <= 0.01: return
    col = col or st.LINE
    L, R = cx - 300 * s, cx + 300 * s
    body = [(L + 40 * s, cy - 30 * s), (R - 60 * s, cy - 30 * s), (R, cy - 50 * s), (R + 10 * s, cy - 30 * s),
            (R - 30 * s, cy + 22 * s), (L + 40 * s, cy + 30 * s), (L, cy + 10 * s), (L + 4 * s, cy - 12 * s), (L + 40 * s, cy - 30 * s)]
    d.polygon(body, fill=st.fade(WINGF, k))
    chalk(d, body, col, k, 5, st)
    fin = [(R - 70 * s, cy - 30 * s), (R - 20 * s, cy - 130 * s), (R + 10 * s, cy - 130 * s), (R - 5 * s, cy - 40 * s)]
    chalk(d, fin, col, k, 5, st)
    wg = [(cx - 60 * s, cy + 10 * s), (cx + 90 * s, cy + 22 * s), (cx + 110 * s, cy + 30 * s), (cx - 70 * s, cy + 22 * s), (cx - 60 * s, cy + 10 * s)]
    chalk(d, wg, col, k, 4, st)
    sketch_box(d, (cx - 40 * s, cy + 34 * s, cx + 40 * s, cy + 62 * s), col, k, int(12 * s), 4, st=st)
    for i in range(9):
        st.circle(d, (L + 90 * s + i * 42 * s, cy - 8 * s), 6 * s, None, col, 2, k)


def plane_top(d, cx, cy, s, k, st=S, col=None):
    """A generic airliner seen from above, nose up the screen."""
    if k <= 0.01: return
    col = col or st.LINE
    body = [(cx, cy - 230 * s), (cx + 22 * s, cy - 180 * s), (cx + 22 * s, cy + 190 * s), (cx, cy + 230 * s),
            (cx - 22 * s, cy + 190 * s), (cx - 22 * s, cy - 180 * s), (cx, cy - 230 * s)]
    d.polygon(body, fill=st.fade(WINGF, k))
    chalk(d, body, col, k, 5, st)
    for sg in (1, -1):
        wg = [(cx + sg * 22 * s, cy - 40 * s), (cx + sg * 300 * s, cy + 70 * s), (cx + sg * 300 * s, cy + 95 * s),
              (cx + sg * 22 * s, cy + 50 * s)]
        d.polygon(wg, fill=st.fade(WINGF, k))
        chalk(d, wg, col, k, 5, st)
        tp = [(cx + sg * 20 * s, cy + 160 * s), (cx + sg * 110 * s, cy + 205 * s), (cx + sg * 110 * s, cy + 220 * s), (cx + sg * 20 * s, cy + 200 * s)]
        chalk(d, tp, col, k, 4, st)
    return (cx + 300 * s, cy + 82 * s), (cx - 300 * s, cy + 82 * s)


def arc(d, c, r, a0, a1, col, k, width=4, st=S):
    pts = [(c[0] + r * math.cos(math.radians(a)), c[1] - r * math.sin(math.radians(a)))
           for a in np.linspace(a0, a1, 20)]
    chalk(d, pts, col, k, width, st)


def spiral(d, c, r, t, col, k, turns=2.2, cw=True, width=4, st=S):
    """A spinning spiral (a vortex seen end-on), with an arrowhead showing the spin direction."""
    if k <= 0.01: return
    sg = -1 if cw else 1
    ph = sg * t * 4.0
    pts = []
    n = 60
    for i in range(n + 1):
        u = i / n
        a = ph + sg * u * turns * 2 * math.pi
        rr = r * (0.15 + 0.85 * u)
        pts.append((c[0] + rr * math.cos(a), c[1] - rr * math.sin(a)))
    chalk(d, pts, col, k, width, st)
    st.arrow(d, pts[-4], pts[-1], col, width, k)


def lift_arrow(d, base, length, k, col=None, st=S, label="LIFT", size=34, width=7):
    if k <= 0.03: return
    col = col or LIFT
    tip = (base[0], base[1] - length)
    chalk_arrow(d, base, tip, col, k, width, st)
    if label: write(d, (tip[0] + 24, tip[1] + 30), label, size, col, (k - 0.6) / 0.4, "Bold", "lm", st=st)


def puff(d, p, r, col, k, st=S):
    if k <= 0.01: return
    for dx, dy, rr in ((0, 0, 1.0), (-0.6, 0.25, 0.7), (0.6, 0.2, 0.7)):
        st.circle(d, (p[0] + dx * r, p[1] + dy * r), r * rr, mix(st.BG, col, 0.55), col, 3, k)


# ======================================================================= hook + cover
def s_hook(d, t, dur):
    S.chrome(d, "", "", "A big airliner can weigh hundreds of tonnes at take-off. Its wings hold it all up, using nothing but air.", t, dur)
    k = A(t, dur, 0.02, 0.2)
    bob = 6 * math.sin(t * 1.6)
    plane_side(d, 760, 520 + bob, 1.35, k)
    lift_arrow(d, (760, 560 + bob), 300 * A(t, dur, 0.2, 0.4), 1.0, label="lift from the wings", size=34)
    write(d, (760, 860), "hundreds of tonnes", 40, S.DIM, A(t, dur, 0.3, 0.45), "Bold", "mm")
    chalk_arrow(d, (760, 700 + bob), (760, 820), BAD, A(t, dur, 0.3, 0.45), 6)
    kk = A(t, dur, 0.55, 0.7)
    sketch_box(d, (1340, 300, 1820, 640), HI, kk)
    write(d, (1580, 370), "the textbook", 40, S.TXT, (kk - 0.2) / 0.8, "Bold", "mm")
    write(d, (1580, 430), "explanation...", 40, S.TXT, (kk - 0.3) / 0.7, "Bold", "mm")
    write(d, (1580, 540), "is wrong", 64, BAD, A(t, dur, 0.68, 0.82), "Bold", "mm")
    S.pill(d, (1580, 720), "generic sketch", 22, S.DIM, A(t, dur, 0.8, 0.9))


def s_cover(d, t, dur):
    S.chrome(d, "", "Three myths to test", "Equal time? Bernoulli or Newton? A curved top? Then angles, stalls and wingtips.", t, dur)
    cards = [("air over the top keeps pace with the air below", "MYTH 1"), ("it's Bernoulli OR Newton, not both", "MYTH 2"),
             ("a wing needs a curved top", "MYTH 3")]
    for i, (s_, lab) in enumerate(cards):
        kk = A(t, dur, 0.05 + i * 0.18, 0.2 + i * 0.18)
        y = 270 + i * 150
        sketch_box(d, (160, y, 1760, y + 120), S.LINE, kk)
        write(d, (200, y + 60), lab, 32, HI, (kk - 0.2) / 0.8, "Bold", "lm")
        write(d, (380, y + 60), s_, 42, S.TXT, (kk - 0.3) / 0.7, "Bold", "lm")
        write(d, (1700, y + 60), "?", 60, HI, (kk - 0.6) / 0.4, "Bold", "mm")
    write(d, (W // 2, 770), "plus: the angle  ·  stalls  ·  wingtips  ·  thin air", 36, S.DIM, A(t, dur, 0.65, 0.85), "Bold", "mm")


# ======================================================================= myth 1: equal transit time
def s_m1_claim(d, t, dur):
    S.chrome(d, "MYTH 1", "\"The air must meet up again\"", "The story: the top path is longer, the halves must meet at the back at the same time, so the top air goes faster.", t, dur)
    v = view(760, 580, 190)
    box = (60, 240, 1440, 880)
    k = A(t, dur, 0.02, 0.18)
    wing(d, v, k)
    # two partners split at the front
    u = A(t, dur, 0.2, 0.8)
    top = WF.surface(_P, 160)
    up = [p for p in top if p.imag >= 0]
    upper = sorted([p for p in top if p.imag > -0.25 and p.real > -2.1], key=lambda p: p.real)
    lead = v(-2.0, 0.21)
    xs = -4.2 + (lead[0] - v(-4.2, 0)[0]) / 190 * u * 3
    ka = A(t, dur, 0.15, 0.3)
    p_top = [v(-3.6, 0.21), lead] + [v(p.real, p.imag + 0.18) for p in WF.surface(_P, 160)[:81][::-1]]
    p_bot = [v(-3.6, 0.21), lead] + [v(p.real, p.imag - 0.16) for p in WF.surface(_P, 160)[80:]]
    p_top = [p for p in p_top]
    chalk(d, p_top, HI, A(t, dur, 0.2, 0.6), 4)
    chalk(d, p_bot, AIR, A(t, dur, 0.2, 0.6), 4)
    puff(d, grow(p_top, A(t, dur, 0.2, 0.6))[-1], 16, HI, ka)
    puff(d, grow(p_bot, A(t, dur, 0.2, 0.6))[-1], 16, AIR, ka)
    write(d, v(0, 1.1), "longer path over the top", 30, HI, A(t, dur, 0.3, 0.45), "Bold", "mm")
    write(d, v(0, -0.9), "shorter path underneath", 30, AIR, A(t, dur, 0.3, 0.45), "Bold", "mm")
    km = A(t, dur, 0.6, 0.72)
    write(d, (1660, 330), "\"must arrive", 38, S.TXT, km, "Bold", "mm")
    write(d, (1660, 380), "together\"", 38, S.TXT, km, "Bold", "mm")
    write(d, (1660, 480), "so: faster on top", 32, HI, A(t, dur, 0.7, 0.8), "Bold", "mm")
    write(d, (1660, 530), "lower pressure", 32, LOWC, A(t, dur, 0.76, 0.86), "Bold", "mm")
    write(d, (1660, 580), "lift", 32, LIFT, A(t, dur, 0.82, 0.92), "Bold", "mm")
    write(d, (1660, 700), "?", 90, HI, A(t, dur, 0.86, 0.95), "Bold", "mm")


def s_m1_race(d, t, dur):
    S.chrome(d, "MYTH 1", "The smoke-puff race", "Release a line of puffs at the same moment. The ones over the top reach the back first. They never meet their partners.", t, dur)
    v = view(780, 560, 165)
    box = (40, 230, 1460, 890)
    k = A(t, dur, 0.02, 0.15)
    wing(d, v, k)
    streamlines(d, v, k * 0.6, box, col=mix(S.BG, AIR, 0.35), width=2)
    s0 = stag()
    RACE = (-1.7, -1.4, -1.1, -0.8, -0.55, -0.35, 0.35, 0.55, 0.8, 1.1, 1.4, 1.7, 2.0)   # skip the slow puffs right on the dividing line
    ys = [round(s0 + o, 4) for o in RACE]
    paths = [WF.trace(y, ALPHA, MU, -4.5) for y in ys]
    tau = 6.7 * A(t, dur, 0.18, 0.8)
    pos = [v(*WF.at_time(p, tau)) for p in paths]
    kp = A(t, dur, 0.12, 0.2)
    # the line through the puffs, split at the dividing streamline
    above = [p for p, y in zip(pos, ys) if y > s0]
    below = [p for p, y in zip(pos, ys) if y <= s0]
    chalk(d, above, mix(S.BG, HI, 0.7), kp, 3)
    chalk(d, below, mix(S.BG, AIR, 0.8), kp, 3)
    for p, y in zip(pos, ys):
        col = HI if y > s0 else AIR
        S.circle(d, p, 11, mix(S.BG, col, 0.6), col, 3, kp)
    # a pair of partners: the puffs either side of the dividing line
    ia = RACE.index(0.55)
    if A(t, dur, 0.2, 0.25) > 0.5:
        for i, col in ((ia, HI), (RACE.index(-0.55), AIR)):
            S.circle(d, pos[i], 20, None, col, 4, 1.0)
    te = v(*[(c.real, c.imag) for c in [WF.rot(complex(2, 0), math.radians(ALPHA))]][0])
    chalk(d, [(te[0], te[1] - 140), (te[0], te[1] + 140)], S.DIM, A(t, dur, 0.15, 0.25), 2)
    write(d, (te[0], te[1] + 170), "back edge", 26, S.DIM, A(t, dur, 0.15, 0.25), "Bold", "mm")
    kr = A(t, dur, 0.55, 0.7)
    write(d, (1660, 340), "top puffs", 36, HI, kr, "Bold", "mm")
    write(d, (1660, 390), "arrive FIRST", 40, HI, kr, "Bold", "mm")
    write(d, (1660, 500), "partners", 34, AIR, A(t, dur, 0.7, 0.8), "Bold", "mm")
    write(d, (1660, 545), "never meet", 34, AIR, A(t, dur, 0.7, 0.8), "Bold", "mm")
    S.pill(d, (1660, 690), "computed: ideal-flow model", 22, S.DIM, A(t, dur, 0.75, 0.85))
    S.pill(d, (1660, 750), "wind tunnels show the same", 22, S.DIM, A(t, dur, 0.82, 0.92))


def s_m1_wrong(d, t, dur):
    S.chrome(d, "MYTH 1", "Why the story fails", "Nothing makes the halves meet. The top path is only a few percent longer: far too little. And flat wings fly.", t, dur)
    rows = [("no rule says the halves must meet", "air doesn't keep a date with its neighbour", BAD),
            ("the numbers don't add up", "path only a few percent longer: far too little lift", HI),
            ("flat and upside-down wings fly", "the story can't explain them", AIR)]
    for i, (a, b, col) in enumerate(rows):
        kk = A(t, dur, 0.05 + i * 0.25, 0.2 + i * 0.25)
        y = 280 + i * 190
        sketch_box(d, (150, y, 1300, y + 160), col, kk)
        cross(d, (230, y + 80), 30, BAD, A(t, dur, 0.14 + i * 0.25, 0.24 + i * 0.25))
        write(d, (300, y + 55), a, 42, S.TXT, (kk - 0.2) / 0.8, "Bold", "lm")
        write(d, (300, y + 115), b, 30, S.DIM, (kk - 0.35) / 0.65, "Regular", "lm")
    # path-length comparison
    kp = A(t, dur, 0.3, 0.5)
    v = view(1600, 470, 62)
    wing(d, v, kp, width=3)
    write(d, (1600, 360), "path lengths", 30, S.DIM, kp, "Bold", "mm")
    chalk(d, [(1420, 580), (1420 + 340, 580)], AIR, kp, 6)
    chalk(d, [(1420, 640), (1420 + 340 * 1.04, 640)], HI, kp, 6)
    write(d, (1600, 610), "", 1, S.DIM, kp)
    write(d, (1420, 690), "top: a few % longer", 26, HI, kp, "Bold", "lm")
    S.pill(d, (1600, 760), "illustrative", 22, S.DIM, kp)


def s_m1_verdict(d, t, dur):
    S.chrome(d, "MYTH 1", "Must the air meet up again?", "False. But the top air really is faster and the pressure really is lower. Only the reason was wrong.", t, dur)
    verdict(d, (W // 2, 340), "FALSE", BAD, A(t, dur, 0.04, 0.16), 100)
    k = A(t, dur, 0.35, 0.5)
    sketch_box(d, (200, 520, 900, 740), OK, k)
    write(d, (550, 580), "still true:", 34, OK, (k - 0.2) / 0.8, "Bold", "mm")
    write(d, (550, 650), "faster air, lower pressure on top", 30, S.TXT, (k - 0.3) / 0.7, "Bold", "mm")
    k2 = A(t, dur, 0.55, 0.7)
    sketch_box(d, (1020, 520, 1720, 740), BAD, k2)
    write(d, (1370, 580), "wrong:", 34, BAD, (k2 - 0.2) / 0.8, "Bold", "mm")
    write(d, (1370, 650), "\"because they must meet\"", 30, S.TXT, (k2 - 0.3) / 0.7, "Bold", "mm")


# ======================================================================= step 2: turning air
def s_turn(d, t, dur):
    S.chrome(d, "STEP 2 · TURNING AIR", "A wing turns air downward", "The air follows the wing and leaves the back edge heading slightly down: downwash. Ahead, it rises to meet the wing.", t, dur)
    v = view(900, 560, 190)
    box = (40, 240, 1880, 880)
    k = A(t, dur, 0.02, 0.15)
    wing(d, v, k)
    streamlines(d, v, A(t, dur, 0.1, 0.4), box, col=mix(S.BG, AIR, 0.6), width=3)
    flow_dots(d, v, t, A(t, dur, 0.35, 0.45), box, r=5)
    ku = A(t, dur, 0.55, 0.7)
    chalk_arrow(d, v(-3.2, -0.6), v(-2.3, -0.25), OK, ku, 6)
    write(d, v(-3.4, -1.05), "upwash ahead", 32, OK, ku, "Bold", "mm")
    kd = A(t, dur, 0.4, 0.55)
    chalk_arrow(d, v(2.1, -0.25), v(3.3, -0.62), DOWN, kd, 7)
    write(d, v(3.6, -1.05), "downwash behind", 32, DOWN, kd, "Bold", "mm")
    S.pill(d, (1620, 300), "computed: ideal-flow model", 22, S.DIM, A(t, dur, 0.7, 0.8))


def s_newton(d, t, dur):
    S.chrome(d, "STEP 2 · TURNING AIR", "Push air down, get pushed up", "Newton's third law: the wing pushes air down, so the air pushes the wing up. Every second, a huge mass of air.", t, dur)
    v = view(700, 520, 170)
    k = A(t, dur, 0.02, 0.15)
    wing(d, v, k)
    lift_arrow(d, v(-0.5, 0.25), 170 * A(t, dur, 0.4, 0.6), 1.0, label="air pushes wing UP")
    kd = A(t, dur, 0.2, 0.4)
    for i in range(5):
        x = 2.2 + 0.0 * i
        y0 = -0.3 - i * 0.25
        a = v(1.5 + i * 0.15, y0 + 0.25)
        b = v(2.9 + i * 0.25, y0 - 0.4)
        chalk_arrow(d, a, b, DOWN, (kd - i * 0.06) / 0.7, 5)
    write(d, v(2.6, -1.9), "wing pushes air DOWN", 34, DOWN, kd, "Bold", "mm")
    kb = A(t, dur, 0.6, 0.75)
    sketch_box(d, (1260, 300, 1820, 560), HI, kb)
    write(d, (1540, 360), "more lift from:", 34, HI, (kb - 0.2) / 0.8, "Bold", "mm")
    write(d, (1540, 430), "turning MORE air", 32, S.TXT, (kb - 0.3) / 0.7, "Bold", "mm")
    write(d, (1540, 490), "turning it MORE", 32, S.TXT, (kb - 0.4) / 0.6, "Bold", "mm")
    write(d, (1540, 640), "Newton's third law", 36, OK, A(t, dur, 0.1, 0.25), "Bold", "mm")
    write(d, (1540, 690), "every push has an equal push back", 26, S.DIM, A(t, dur, 0.15, 0.3), "Regular", "mm")


def s_pressure(d, t, dur):
    S.chrome(d, "STEP 2 · TURNING AIR", "The push arrives as pressure", "Blue: below the surrounding air pressure. Red: above it. Strong low pressure on top, gentler high pressure below.", t, dur)
    v = view(820, 570, 200)
    box = (120, 240, 1520, 880)
    paste_pressure(d, v, box, A(t, dur, 0.05, 0.3))
    wing(d, v, A(t, dur, 0.02, 0.15))
    surface_arrows(d, v, A(t, dur, 0.4, 0.6), scale=70)
    write(d, v(0, 1.25), "LOWER pressure", 36, LOWC, A(t, dur, 0.25, 0.4), "Bold", "mm")
    write(d, v(0.2, -0.95), "higher pressure", 32, HIGHC, A(t, dur, 0.32, 0.45), "Bold", "mm")
    kk = A(t, dur, 0.62, 0.75)
    sketch_box(d, (1560, 300, 1860, 600), OK, kk)
    write(d, (1710, 350), "for typical", 28, S.TXT, (kk - 0.2) / 0.8, "Bold", "mm")
    write(d, (1710, 392), "wings, the top", 28, S.TXT, (kk - 0.2) / 0.8, "Bold", "mm")
    write(d, (1710, 434), "does MORE", 30, OK, (kk - 0.3) / 0.7, "Bold", "mm")
    write(d, (1710, 476), "of the lifting", 28, S.TXT, (kk - 0.4) / 0.6, "Bold", "mm")
    S.pill(d, (1710, 700), "computed: ideal-flow model", 20, S.DIM, A(t, dur, 0.75, 0.85))
    S.pill(d, (1710, 760), "6° angle (example)", 20, S.DIM, A(t, dur, 0.78, 0.88))


def s_speed(d, t, dur):
    S.chrome(d, "STEP 2 · TURNING AIR", "Speed and pressure go together", f"Where pressure is lower, the air speeds up (Bernoulli). Here: about {V_TOP:.2f}x on top, {V_BOT:.2f}x below.", t, dur)
    v = view(800, 560, 190)
    box = (60, 240, 1500, 880)
    k = A(t, dur, 0.02, 0.15)
    wing(d, v, k)
    streamlines(d, v, k * 0.7, box, col=mix(S.BG, AIR, 0.45), width=2)
    flow_dots(d, v, t, A(t, dur, 0.1, 0.2), box, col=AIR, r=6, rate=1.0, gap=0.45)
    kg = A(t, dur, 0.35, 0.5)
    for (lab, val, col, y) in (("just above", V_TOP, LOWC, 360), ("just below", V_BOT, HIGHC, 560)):
        sketch_box(d, (1540, y - 40, 1860, y + 110), col, kg)
        write(d, (1700, y), lab, 30, S.TXT, kg, "Bold", "mm")
        write(d, (1700, y + 60), f"{val:.2f} x", 52, col, (kg - 0.3) / 0.7, "Bold", "mm")
    write(d, (1700, 720), "x the oncoming air", 26, S.DIM, kg, "Regular", "mm")
    S.pill(d, (1700, 790), "computed: ideal-flow model", 20, S.DIM, A(t, dur, 0.6, 0.7))
    ks = A(t, dur, 0.7, 0.82)
    write(d, (1560, 150), "two sides of ONE flow", 40, HI, ks, "Bold", "mm")


def s_scale(d, t, dur):
    S.chrome(d, "STEP 2 · TURNING AIR", "A small difference, a big wing", f"Example: 700 kg on every square metre needs about {round(DP, -2):,.0f} pascals of difference. Under {math.ceil(DP_PCT)}% of air pressure.", t, dur)
    k = A(t, dur, 0.03, 0.2)
    # one square metre tile with a weight
    sketch_box(d, (180, 330, 620, 770), S.LINE, k, 8, 5)
    write(d, (400, 800), "1 square metre of wing", 28, S.DIM, k, "Bold", "mm")
    kw = A(t, dur, 0.15, 0.3)
    sketch_box(d, (290, 420, 510, 600), HI, kw, 14, 5, fill=mix(S.BG, HI, 0.2))
    write(d, (400, 510), f"{LOAD} kg", 50, HI, kw, "Bold", "mm")
    write(d, (400, 690), "example load", 26, S.DIM, kw, "Regular", "mm")
    kc = A(t, dur, 0.3, 0.5)
    write(d, (1240, 330), f"{LOAD} kg  x  9.81 N/kg  =  {DP:,.0f} N", 40, S.TXT, kc, "Bold", "mm")
    write(d, (1240, 390), f"so the average difference is about {round(DP, -2):,.0f} Pa", 32, S.DIM, kc, "Regular", "mm")
    # bars: air pressure vs the difference
    kb = A(t, dur, 0.5, 0.75)
    x0, x1 = 760, 1760
    sketch_box(d, (x0, 500, x0 + (x1 - x0) * kb, 580), AIR, 1.0 if kb > 0.02 else 0, 10, 4, fill=mix(S.BG, AIR, 0.3))
    write(d, (x0, 470), "air pressure around us: about 101,325 Pa", 30, AIR, kb, "Bold", "lm")
    kd = A(t, dur, 0.65, 0.8)
    wdp = (x1 - x0) * DP / P_ATM
    sketch_box(d, (x0, 660, x0 + wdp * kd + 4, 740), BAD, 1.0 if kd > 0.02 else 0, 10, 4, fill=mix(S.BG, BAD, 0.4))
    write(d, (x0 + wdp + 30, 700), f"wing's difference: about {DP_PCT:.1f}%", 34, BAD, kd, "Bold", "lm")


# ======================================================================= myth 2
def s_m2_claim(d, t, dur):
    S.chrome(d, "MYTH 2", "\"Bernoulli OR Newton\"", "People argue: is lift low pressure on top (Bernoulli), or air thrown downward (Newton)? Surely only one is right?", t, dur)
    myth_card(d, (140, 260, 1780, 420), 2, "Lift is Bernoulli OR Newton, never both", A(t, dur, 0.03, 0.18))
    ka = A(t, dur, 0.25, 0.4)
    sketch_box(d, (180, 500, 900, 820), LOWC, ka)
    write(d, (540, 550), "team pressure", 40, LOWC, ka, "Bold", "mm")
    v1 = view(540, 700, 70)
    wing(d, v1, ka, width=3)
    for x in (-1.2, -0.4, 0.4, 1.2):
        chalk_arrow(d, v1(x, 0.45), v1(x, 1.3), LOWC, (ka - 0.4) / 0.6, 4)
    write(d, (540, 790), "\"low pressure on top\"", 28, S.TXT, ka, "Bold", "mm")
    kb = A(t, dur, 0.45, 0.6)
    sketch_box(d, (1020, 500, 1740, 820), DOWN, kb)
    write(d, (1380, 550), "team downwash", 40, DOWN, kb, "Bold", "mm")
    v2 = view(1300, 680, 70)
    wing(d, v2, kb, width=3)
    for i in range(3):
        chalk_arrow(d, v2(2.0, -0.2 - i * 0.35), v2(3.6, -0.7 - i * 0.35), DOWN, (kb - 0.4 - i * 0.1) / 0.5, 4)
    write(d, (1380, 790), "\"air thrown down\"", 28, S.TXT, kb, "Bold", "mm")
    write(d, (W // 2, 660), "vs", 50, HI, A(t, dur, 0.6, 0.7), "Bold", "mm")


def s_m2_both(d, t, dur):
    S.chrome(d, "MYTH 2", "One flow, two descriptions", "Pressure is how the force reaches the wing. Downwash is where the air goes. Add up either one: same lift.", t, dur)
    v = view(760, 600, 175)
    box = (60, 260, 1460, 900)
    paste_pressure(d, v, box, A(t, dur, 0.05, 0.25))
    wing(d, v, A(t, dur, 0.02, 0.15))
    kd = A(t, dur, 0.3, 0.45)
    chalk_arrow(d, v(2.0, -0.25), v(3.4, -0.7), DOWN, kd, 7)
    write(d, v(3.3, -1.05), "downwash", 30, DOWN, kd, "Bold", "mm")
    surface_arrows(d, v, A(t, dur, 0.2, 0.35), scale=55)
    km = A(t, dur, 0.45, 0.6)
    sketch_box(d, (1440, 300, 1860, 560), OK, km)
    write(d, (1650, 350), "add up pressure", 30, LOWC, (km - 0.1) / 0.9, "Bold", "mm")
    write(d, (1650, 400), "on the surface", 30, LOWC, (km - 0.1) / 0.9, "Bold", "mm")
    write(d, (1650, 450), "=", 40, OK, (km - 0.3) / 0.7, "Bold", "mm")
    write(d, (1650, 500), "air's change of motion", 26, DOWN, (km - 0.4) / 0.6, "Bold", "mm")
    verdict(d, (1650, 700), "FALSE: BOTH", BAD, A(t, dur, 0.72, 0.84), 46)


# ======================================================================= step 3: the angle
def s_aoa(d, t, dur):
    S.chrome(d, "STEP 3 · THE ANGLE", "Angle of attack", "The angle between the wing and the oncoming air. Not the ground: the air. A bit more angle turns more air: more lift.", t, dur)
    ang = 2 + 8 * A(t, dur, 0.35, 0.75)
    a_show = round(ang)
    v = view(820, 580, 200)
    box = (40, 240, 1500, 880)
    k = A(t, dur, 0.02, 0.15)
    aa = max(0, min(10, a_show - (a_show % 2)))
    aa = [2, 4, 6, 8, 10][min(4, int((ang - 2) / 2))]
    streamlines(d, v, k * 0.55, box, alpha=aa, col=mix(S.BG, AIR, 0.45), width=2)
    wing(d, v, k, alpha=aa)
    # chord line and the oncoming air direction
    th = math.radians(aa)
    le = v(-2.4 * math.cos(th), 2.4 * math.sin(th)); te = v(2.4 * math.cos(th), -2.4 * math.sin(th))
    kc = A(t, dur, 0.15, 0.3)
    chalk(d, [le, te], HI, kc, 3)
    chalk(d, [v(-2.4, 0), v(2.4, 0)], S.DIM, kc, 2)
    arc(d, v(1.2, 0), 160, -aa, 0, HI, kc, 4) if False else arc(d, v(0, 0), 330, 180 - aa, 180, HI, kc, 4)
    write(d, v(-1.9, 0.55), f"{aa}°", 40, HI, kc, "Bold", "mm")
    chalk_arrow(d, (70, 820), (420, 820), AIR, A(t, dur, 0.15, 0.3), 6)
    write(d, (245, 860), "oncoming air", 26, AIR, A(t, dur, 0.15, 0.3), "Bold", "mm")
    CL = WF.lift_coeff(aa, MU)
    lift_arrow(d, v(-0.4, 0.3), 120 * CL * A(t, dur, 0.25, 0.4), 1.0, label="lift", size=32)
    kk = A(t, dur, 0.78, 0.9)
    sketch_box(d, (1520, 330, 1860, 620), HI, kk)
    write(d, (1690, 390), "small angles:", 30, S.TXT, kk, "Bold", "mm")
    write(d, (1690, 450), "lift grows", 32, OK, kk, "Bold", "mm")
    write(d, (1690, 500), "roughly in step", 30, OK, kk, "Bold", "mm")
    write(d, (1690, 550), "with the angle", 30, OK, kk, "Bold", "mm")
    S.pill(d, (1690, 720), "model wing, example angles", 20, S.DIM, A(t, dur, 0.2, 0.3))


def s_formula(d, t, dur):
    S.chrome(d, "STEP 3 · THE ANGLE", "What sets the lift", "Air density, wing area, shape and angle, and speed squared. Double the speed: four times the lift.", t, dur)
    items = [("air density", AIR), ("x  wing area", S.TXT), ("x  shape + angle", HI), ("x  speed²", OK)]
    write(d, (170, 330), "lift grows with", 40, S.DIM, A(t, dur, 0.03, 0.15), "Bold", "lm")
    x = 170
    for i, (s_, col) in enumerate(items):
        kk = A(t, dur, 0.1 + i * 0.1, 0.2 + i * 0.1)
        write(d, (x, 420), s_, 52, col, kk, "Bold", "lm")
        x += S.textlen(d, s_, 52, "Bold") + 36
    kb = A(t, dur, 0.5, 0.75)
    base = 780
    for i, (sp, lab) in enumerate(((1, "speed x1"), (2, "speed x2"))):
        x0 = 300 + i * 420
        h = 60 * sp * sp * kb
        sketch_box(d, (x0, base - h, x0 + 200, base), OK, 1.0 if kb > 0.02 else 0, 10, 4, fill=mix(S.BG, OK, 0.3))
        write(d, (x0 + 100, base + 35), lab, 30, S.TXT, kb, "Bold", "mm")
        write(d, (x0 + 100, base - h - 30), f"lift x{sp * sp}", 34, OK, kb, "Bold", "mm")
    kn = A(t, dur, 0.75, 0.9)
    plane_side(d, 1450, 690, 0.65, kn)
    sketch_box(d, (1150, 520, 1840, 600), HI, kn)
    write(d, (1495, 560), "slow = nose higher (more angle)", 28, HI, kn, "Bold", "mm")
    S.pill(d, (520, 870), "same angle, same air (example)", 20, S.DIM, kb)


def s_stall(d, t, dur):
    S.chrome(d, "STEP 3 · THE ANGLE", "Too much angle: a stall", "Past a critical angle, often around 15° for many wings, the air breaks away from the top. Lift drops sharply.", t, dur)
    # left: lift vs angle sketch
    k = A(t, dur, 0.02, 0.2)
    x0, y0, x1, y1 = 150, 300, 820, 800
    chalk(d, [(x0, y0), (x0, y1), (x1, y1)], S.LINE, k, 5)
    write(d, (x1, y1 + 75), "angle of attack", 28, S.DIM, k, "Regular", "rm")
    write(d, (x0 + 20, y0 - 20), "lift", 30, S.DIM, k, "Regular", "lm")
    kc = A(t, dur, 0.15, 0.55)
    def lc(a):
        return a / 15 if a <= 15 else max(0.55, 1 - (a - 15) * 0.09)
    pts = [(x0 + (x1 - x0) * a / 22, y1 - 420 * lc(a)) for a in np.linspace(0, 22, 60)]
    chalk(d, pts, OK, kc, 6)
    px = x0 + (x1 - x0) * 15 / 22
    chalk(d, [(px, y1), (px, y1 - 420)], BAD, A(t, dur, 0.5, 0.6), 2)
    write(d, (px, y1 + 40), "~15°", 28, BAD, A(t, dur, 0.5, 0.6), "Bold", "mm")
    write(d, (px + 20, y1 - 450), "stall", 34, BAD, A(t, dur, 0.55, 0.65), "Bold", "lm")
    S.pill(d, (480, 260), "illustrative: varies by wing", 20, S.DIM, A(t, dur, 0.55, 0.65))
    # right: a stalled wing with the air breaking away (hand-drawn)
    kw = A(t, dur, 0.3, 0.45)
    v = view(1340, 600, 120)
    th = math.radians(18)
    poly = [(p[0], p[1]) for p in wing_poly(v, 18, MU)]
    if kw > 0.01:
        d.polygon(poly, fill=S.fade(WINGF, kw)); chalk(d, poly, S.LINE, kw, 5)
    for i in range(4):  # smooth flow underneath
        yb = -0.8 - i * 0.35
        pts = [v(x, yb + 0.25 * math.exp(-((x - 0.0) / 1.6) ** 2) * (1 - i * 0.2) - 0.1 * x) for x in np.linspace(-3.6, 3.4, 30)]
        chalk(d, pts, mix(S.BG, AIR, 0.6), kw, 3)
    for i in range(3):  # flow over the top lifts off near the front
        yt = 0.9 + i * 0.4
        pts = [v(x, yt + 0.25 * x + 0.08 * x * x if x < 0 else yt + 0.12 * x) for x in np.linspace(-3.6, 3.4, 30)]
        chalk(d, pts, mix(S.BG, AIR, 0.6), kw, 3)
    ke = A(t, dur, 0.45, 0.6)
    for j, (ex, ey, r) in enumerate(((-0.6, 0.75, 0.32), (0.5, 0.55, 0.4), (1.6, 0.3, 0.45), (2.7, 0.0, 0.5))):
        c = v(ex + (t * 0.25 % 0.6), ey)
        spiral(d, c, r * 120, t + j, BAD, ke, turns=1.4, cw=True, width=3)
    write(d, (1340, 300), "air breaks away", 34, BAD, ke, "Bold", "mm")
    S.pill(d, (1340, 880 - 30), "sketch", 20, S.DIM, ke)
    kn = A(t, dur, 0.75, 0.88)
    sketch_box(d, (1560, 380, 1880, 560), HI, kn)
    write(d, (1720, 430), "about ANGLE,", 30, HI, kn, "Bold", "mm")
    write(d, (1720, 480), "not engines", 30, HI, kn, "Bold", "mm")
    write(d, (1720, 525), "can happen at any speed", 20, S.DIM, kn, "Regular", "mm")


def s_flaps(d, t, dur):
    S.chrome(d, "STEP 3 · THE ANGLE", "Flaps and slats", "For take-off and landing, flaps slide out at the back and slats at the front, so the wing lifts enough at low speed.", t, dur)
    k = A(t, dur, 0.02, 0.15)
    v = view(820, 470, 220)
    wing(d, v, k, alpha=2)
    ke = A(t, dur, 0.25, 0.6)
    # flap: a small aerofoil sliding back and rotating down from the trailing edge
    P = WF.params(2, complex(*MU))
    base = WF.surface(P, 80)
    def part(scale, ang, dx, dy):
        out = []
        for p in base:
            q = p * scale * cmath.exp(-1j * math.radians(ang))
            out.append(v(q.real + dx, q.imag + dy))
        return out
    fl = part(0.28, 2 + 26 * ke, 1.45 + 0.6 * ke, -0.12 - 0.3 * ke)
    d.polygon(fl, fill=S.fade(mix(S.BG, HI, 0.35), clamp(k * 2))); chalk(d, fl, HI, k, 4)
    sl = part(0.18, 2 - 8 * ke, -1.85 - 0.6 * ke, 0.15 - 0.12 * ke)
    ks = A(t, dur, 0.45, 0.7)
    sl = part(0.18, 2 + 14 * ks, -1.85 - 0.62 * ks, 0.12 - 0.2 * ks)
    d.polygon(sl, fill=S.fade(mix(S.BG, OK, 0.35), clamp(k * 2))); chalk(d, sl, OK, k, 4)
    write(d, v(2.6, -1.25), "flap", 38, HI, A(t, dur, 0.4, 0.5), "Bold", "mm")
    write(d, v(-2.6, -0.95), "slat", 38, OK, A(t, dur, 0.6, 0.7), "Bold", "mm")
    write(d, v(2.6, -1.55), "more curve, more area", 26, S.DIM, A(t, dur, 0.45, 0.55), "Regular", "mm")
    write(d, v(-2.6, -1.25), "keeps air attached", 26, S.DIM, A(t, dur, 0.65, 0.75), "Regular", "mm")
    kk = A(t, dur, 0.75, 0.88)
    sketch_box(d, (1500, 330, 1860, 560), AIR, kk)
    write(d, (1680, 390), "enough lift", 32, S.TXT, kk, "Bold", "mm")
    write(d, (1680, 440), "at a much", 32, S.TXT, kk, "Bold", "mm")
    write(d, (1680, 490), "LOWER speed", 34, AIR, kk, "Bold", "mm")
    S.pill(d, (1680, 640), "on many airliners", 22, S.DIM, kk)
    S.pill(d, (820, 860), "sketch, not to scale", 20, S.DIM, A(t, dur, 0.8, 0.9))


# ======================================================================= myth 3
def s_m3_claim(d, t, dur):
    S.chrome(d, "MYTH 3", "\"A wing needs a curved top\"", "Most wings are curved. Engineers call it camber. But is the curve what makes the lift?", t, dur)
    myth_card(d, (140, 260, 1780, 420), 3, "No curved top, no lift", A(t, dur, 0.03, 0.18))
    k = A(t, dur, 0.3, 0.45)
    v = view(W // 2, 640, 230)
    wing(d, v, k, alpha=0)
    P = WF.params(0, complex(*MU))
    sf = WF.surface(P, 160)
    camber = []
    for xx in np.linspace(-1.95, 1.95, 30):
        ups = [p for p in sf if abs(p.real - xx) < 0.06]
        if ups: camber.append(v(xx, (max(p.imag for p in ups) + min(p.imag for p in ups)) / 2))
    chalk(d, camber, HI, A(t, dur, 0.5, 0.7), 4)
    write(d, (W // 2, 820), "the curve (camber)", 34, HI, A(t, dur, 0.6, 0.72), "Bold", "mm")


def paper_plane(d, cx, cy, s, k, st=S):
    pts = [(cx - 160 * s, cy - 20 * s), (cx + 170 * s, cy), (cx - 160 * s, cy + 40 * s), (cx - 120 * s, cy + 6 * s), (cx - 160 * s, cy - 20 * s)]
    chalk(d, pts, st.TXT, k, 4, st)
    chalk(d, [(cx - 120 * s, cy + 6 * s), (cx + 170 * s, cy)], st.TXT, k, 3, st)
    chalk(d, [(cx - 130 * s, cy + 6 * s), (cx - 110 * s, cy + 50 * s), (cx + 100 * s, cy + 6 * s)], st.DIM, k, 3, st)


def s_m3_flat(d, t, dur):
    S.chrome(d, "MYTH 3", "Flat wings fly too", "A paper plane's flat wings glide fine: the angle alone turns the air. A symmetric wing lifts once it's tilted.", t, dur)
    k = A(t, dur, 0.03, 0.2)
    sketch_box(d, (120, 260, 900, 820), S.LINE, k)
    write(d, (510, 300), "flat paper wing", 34, S.TXT, k, "Bold", "mm")
    paper_plane(d, 510, 420 + 6 * math.sin(t * 2), 1.4, k)
    kf = A(t, dur, 0.15, 0.35)
    th = math.radians(8)
    cx, cy = 510, 640
    a = (cx - 220 * math.cos(th), cy + 220 * math.sin(th)); b = (cx + 220 * math.cos(th), cy - 220 * math.sin(th))
    a, b = (cx - 220 * math.cos(th), cy - 220 * math.sin(th) * -1 * -1), None
    le, te = (cx - 220, cy - 30), (cx + 220, cy + 30)
    chalk(d, [le, te], S.TXT, kf, 7)
    for i in range(3):
        y = 560 + i * 70
        chalk(d, [(150, y), (le[0], y), (te[0] + 20, y + 40 + i * 6), (870, y + 90 + i * 10)], mix(S.BG, AIR, 0.6), (kf - i * 0.1) / 0.7, 3)
    lift_arrow(d, (510, 620), 120 * A(t, dur, 0.3, 0.45), 1.0, label="lift", size=28, width=5)
    # right: symmetric aerofoil in the model, tilted
    ks = A(t, dur, 0.45, 0.6)
    sketch_box(d, (1020, 260, 1800, 820), S.LINE, ks)
    write(d, (1410, 300), "symmetric wing, tilted 6°", 34, S.TXT, ks, "Bold", "mm")
    v = view(1410, 560, 150)
    streamlines(d, v, ks * 0.7, (1030, 330, 1790, 810), alpha=6, mu=MU_SYM, col=mix(S.BG, AIR, 0.5), width=2,
                offs=(-1.2, -0.7, -0.3, 0.3, 0.7, 1.2))
    wing(d, v, ks, alpha=6, mu=MU_SYM)
    lift_arrow(d, v(-0.4, 0.2), 120 * WF.lift_coeff(6, MU_SYM) * A(t, dur, 0.6, 0.72), 1.0, label="lift", size=28, width=5)
    S.pill(d, (1410, 780), "computed: ideal-flow model", 20, S.DIM, ks)


def s_m3_camber(d, t, dur):
    S.chrome(d, "MYTH 3", "So what does camber add?", "A cambered wing lifts even at zero angle, and is usually more efficient. Helpful, but not essential.", t, dur)
    k = A(t, dur, 0.03, 0.2)
    rows = [("symmetric", MU_SYM, 0, AIR), ("cambered", MU, 0, HI)]
    for i, (lab, mu, a, col) in enumerate(rows):
        kk = A(t, dur, 0.05 + i * 0.3, 0.25 + i * 0.3)
        x0 = 140 + i * 840
        sketch_box(d, (x0, 270, x0 + 800, 760), col, kk)
        write(d, (x0 + 400, 320), f"{lab}, at 0°", 38, col, kk, "Bold", "mm")
        v = view(x0 + 400, 560, 150)
        streamlines(d, v, kk * 0.7, (x0 + 10, 360, x0 + 790, 750), alpha=a, mu=mu, col=mix(S.BG, AIR, 0.5), width=2,
                    offs=(-1.1, -0.6, -0.25, 0.25, 0.6, 1.1))
        wing(d, v, kk, alpha=a, mu=mu)
        CL = WF.lift_coeff(a, mu)
        if CL > 0.05:
            lift_arrow(d, v(-0.4, 0.3), 120 * CL * (kk - 0.5) * 2, 1.0, label="lift", size=28, width=5)
        else:
            write(d, (x0 + 400, 700), "no lift at 0°", 32, S.DIM, (kk - 0.5) / 0.5, "Bold", "mm")
    S.pill(d, (W // 2, 820), "computed: ideal-flow model", 20, S.DIM, A(t, dur, 0.7, 0.8))


def s_m3_inverted(d, t, dur):
    S.chrome(d, "MYTH 3", "And upside down?", "Inverted, the pilot holds the nose up so the wing meets the air at a positive angle again. So myth three: false.", t, dur)
    k = A(t, dur, 0.02, 0.15)
    v = view(720, 560, 190)
    box = (60, 240, 1400, 880)
    # the cambered wing flipped over, at 10 degrees: the model says it still lifts
    streamlines(d, v, k * 0.6, box, alpha=10, mu=MU_INV, col=mix(S.BG, AIR, 0.5), width=2)
    wing(d, v, k, alpha=10, mu=MU_INV)
    write(d, v(0, -1.3), "curve now on the BOTTOM", 32, HI, A(t, dur, 0.15, 0.3), "Bold", "mm")
    CL = WF.lift_coeff(10, MU_INV)
    lift_arrow(d, v(-0.4, 0.4), 140 * CL * A(t, dur, 0.35, 0.5), 1.0, label="still lifts", size=30)
    write(d, v(-2.8, 1.3), "nose up 10°", 30, S.DIM, A(t, dur, 0.25, 0.4), "Bold", "mm")
    S.pill(d, (720, 850), "computed: ideal-flow model, example angle", 20, S.DIM, A(t, dur, 0.4, 0.5))
    verdict(d, (1660, 420), "FALSE", BAD, A(t, dur, 0.78, 0.9), 70)
    kk = A(t, dur, 0.55, 0.7)
    write(d, (1660, 600), "aerobatic planes", 30, S.TXT, kk, "Bold", "mm")
    write(d, (1660, 645), "often use", 30, S.TXT, kk, "Bold", "mm")
    write(d, (1660, 690), "symmetric wings", 30, AIR, kk, "Bold", "mm")


# ======================================================================= step 5: wingtips
def s_vortex(d, t, dur):
    S.chrome(d, "STEP 5 · THE WINGTIPS", "Air spills round the tips", "High pressure below, low above. At each tip, air spills round from underneath to the top, and swirls: wingtip vortices.", t, dur)
    k = A(t, dur, 0.02, 0.18)
    cy = 560
    # the wing seen from behind
    chalk(d, [(260, cy), (1660, cy)], S.LINE, k, 12)
    S.circle(d, (W // 2, cy + 10), 70, WINGF, S.LINE, 5, k)
    write(d, (W // 2, 330), "seen from behind", 30, S.DIM, k, "Regular", "mm")
    kp = A(t, dur, 0.15, 0.35)
    write(d, (W // 2, 440), "lower pressure on top", 30, LOWC, kp, "Bold", "mm")
    write(d, (W // 2, 700), "higher pressure below", 30, HIGHC, kp, "Bold", "mm")
    for sg in (1, -1):
        for j in range(3):
            xa = W // 2 + sg * (200 + j * 160)
            chalk_arrow(d, (xa, cy + 70), (xa + sg * 110, cy + 70), HIGHC, (kp - j * 0.1) / 0.7, 4)
            chalk_arrow(d, (xa + sg * 110, cy - 60), (xa, cy - 60), LOWC, (kp - j * 0.1) / 0.7, 4)
    kv = A(t, dur, 0.4, 0.6)
    spiral(d, (1700, cy), 120, t, AIR, kv, cw=False, width=4)     # right tip (from behind): anticlockwise
    spiral(d, (220, cy), 120, t, AIR, kv, cw=True, width=4)       # left tip: clockwise
    write(d, (1700, 760), "tip vortex", 32, AIR, kv, "Bold", "mm")
    write(d, (220, 760), "tip vortex", 32, AIR, kv, "Bold", "mm")
    S.pill(d, (W // 2, 840), "sketch", 20, S.DIM, kv)


def s_drag(d, t, dur):
    S.chrome(d, "STEP 5 · THE WINGTIPS", "Swirls cost energy", "This 'induced drag' comes with making lift. Long thin wings and winglets reduce it. Big planes' swirls set their spacing.", t, dur)
    k = A(t, dur, 0.02, 0.2)
    tips = plane_top(d, 420, 520, 0.95, k)
    kt = A(t, dur, 0.2, 0.45)
    if tips:
        for (tx, ty), sg in ((tips[0], 1), (tips[1], -1)):
            pts = [(tx + sg * 18 * math.sin(u * 0.08 + t * 6), ty + u) for u in np.linspace(0, 320, 50)]
            chalk(d, pts, AIR, kt, 4)
    write(d, (420, 900 - 40), "swirls trail behind the tips", 28, AIR, kt, "Bold", "mm")
    # long thin vs short stubby wings
    kw = A(t, dur, 0.4, 0.6)
    sketch_box(d, (860, 280, 1840, 520), S.LINE, kw)
    write(d, (1350, 320), "same lift (example)", 28, S.DIM, kw, "Regular", "mm")
    chalk(d, [(900, 420), (1300, 420)], S.LINE, kw, 30)
    write(d, (1100, 480), "short wide wing: stronger swirls", 24, BAD, kw, "Bold", "mm")
    chalk(d, [(1340, 420), (1820, 420)], S.LINE, kw, 12)
    write(d, (1580, 480), "long thin wing: weaker", 24, OK, kw, "Bold", "mm")
    kx = A(t, dur, 0.6, 0.75)
    sketch_box(d, (860, 560, 1330, 820), HI, kx)
    write(d, (1095, 610), "winglets", 34, HI, kx, "Bold", "mm")
    chalk(d, [(940, 760), (1180, 760), (1230, 680)], S.LINE, kx, 8)
    write(d, (1095, 800 - 10), "", 1, S.DIM, kx)
    ky = A(t, dur, 0.75, 0.9)
    sketch_box(d, (1370, 560, 1840, 820), AIR, ky)
    write(d, (1605, 620), "spacing on", 32, AIR, ky, "Bold", "mm")
    write(d, (1605, 670), "approach:", 32, AIR, ky, "Bold", "mm")
    write(d, (1605, 730), "let the swirls fade", 28, S.TXT, ky, "Bold", "mm")


# ======================================================================= step 6: up high
def s_altitude(d, t, dur):
    S.chrome(d, "STEP 6 · UP HIGH", "Thin air, faster flight", f"Around 11 km up, air is roughly {RHO_HIGH:.0%} as dense. Same lift, same angle: about {SPEED_UP:.1f} times the airspeed.", t, dur)
    k = A(t, dur, 0.03, 0.2)
    # density boxes with dots
    for i, (lab, frac, col) in enumerate((("sea level", 1.0, AIR), ("about 11 km", RHO_HIGH, HI))):
        kk = A(t, dur, 0.05 + i * 0.25, 0.2 + i * 0.25)
        x0 = 180 + i * 520
        sketch_box(d, (x0, 300, x0 + 420, 700), col, kk)
        write(d, (x0 + 210, 740), lab, 34, col, kk, "Bold", "mm")
        rng = np.random.default_rng(3)
        pos = rng.random((60, 2))
        for j in range(int(60 * frac)):
            px = x0 + 30 + pos[j, 0] * 360
            py = 330 + pos[j, 1] * 340
            S.circle(d, (px, py), 8, mix(S.BG, col, 0.6), None, 2, kk)
        write(d, (x0 + 210, 800), "100%" if frac == 1 else f"roughly {frac:.0%}", 30, S.DIM, kk, "Regular", "mm")
    kc = A(t, dur, 0.55, 0.7)
    sketch_box(d, (1240, 330, 1840, 650), OK, kc)
    write(d, (1540, 390), "to make the same lift", 30, S.TXT, kc, "Bold", "mm")
    write(d, (1540, 440), f"speed x sqrt(1 / {RHO_HIGH:.2f})", 30, S.DIM, kc, "Regular", "mm", mono=False)
    write(d, (1540, 520), f"about {SPEED_UP:.1f}x", 64, OK, (kc - 0.3) / 0.7, "Bold", "mm")
    write(d, (1540, 600), "through the air", 28, S.DIM, kc, "Regular", "mm")
    S.pill(d, (1540, 760), "typical values, standard atmosphere", 20, S.DIM, A(t, dur, 0.75, 0.85))


# ======================================================================= scorecard, recap, end
def s_score(d, t, dur):
    S.chrome(d, "", "Scorecard", "Air must meet up? False. Bernoulli or Newton? False: both. Needs a curved top? False: angle does the work.", t, dur)
    rows = [("the air must meet up again", "FALSE", BAD), ("Bernoulli OR Newton", "BOTH", HI), ("a wing needs a curved top", "FALSE", BAD)]
    for i, (s_, v_, col) in enumerate(rows):
        kk = A(t, dur, 0.06 + i * 0.25, 0.2 + i * 0.25)
        y = 330 + i * 160
        sketch_box(d, (160, y - 60, 1760, y + 60), S.LINE, kk)
        write(d, (200, y), f"MYTH {i + 1}", 30, HI, kk, "Bold", "lm")
        write(d, (380, y), s_, 40, S.TXT, (kk - 0.2) / 0.8, "Bold", "lm")
        verdict(d, (1520, y), v_, col, A(t, dur, 0.16 + i * 0.25, 0.26 + i * 0.25), 44)


def s_recap(d, t, dur):
    S.chrome(d, "RECAP", "How a wing really lifts", "Turn air down, get pushed up. Low pressure on top. Angle, area, density, speed squared. Stall. Tip vortices.", t, dur)
    rows = [("1", "a wing turns air downward"), ("2", "the push arrives as pressure"),
            ("3", "low on top, faster air on top"), ("4", "lift: density, area, angle, speed²"),
            ("5", "too much angle: a stall"), ("6", "the tips spill into vortices")]
    for i, (n, s_) in enumerate(rows):
        kk = A(t, dur, 0.05 + i * 0.12, 0.15 + i * 0.12)
        col, row = i % 2, i // 2
        x, y = 140 + col * 830, 270 + row * 165
        sketch_box(d, (x, y, x + 800, y + 140), S.LINE, kk)
        write(d, (x + 40, y + 70), n, 56, HI, kk, "Bold", "lm")
        write(d, (x + 100, y + 70), s_, 34, S.TXT, (kk - 0.3) / 0.7, "Bold", "lm")


def s_end(d, t, dur):
    k = A(t, dur, 0.02, 0.14)
    write(d, (W // 2, 250), "NEXT EPISODE", 40, S.ACCENT, k, "Bold", "mm")
    write(d, (W // 2, 370), "How does a car's airbag", 80, S.TXT, A(t, dur, 0.08, 0.3), "Bold", "mm")
    write(d, (W // 2, 465), "know when to fire?", 80, S.TXT, A(t, dur, 0.18, 0.4), "Bold", "mm")
    ke = A(t, dur, 0.4, 0.55)
    # a generic steering wheel with a puff
    S.circle(d, (W / 2, 700), 120, None, S.LINE, 6, ke)
    S.circle(d, (W / 2, 700), 40, None, S.LINE, 5, ke)
    for a in (210, 330, 270):
        r = math.radians(a)
        chalk(d, [(W / 2 + 40 * math.cos(r), 700 - 40 * math.sin(r)), (W / 2 + 118 * math.cos(r), 700 - 118 * math.sin(r))], S.LINE, ke, 5)
    for cx, cy, r in ((W / 2 - 40, 690, 50), (W / 2 + 20, 670, 60), (W / 2 + 70, 700, 44)):
        S.circle(d, (cx + 200, cy), r * A(t, dur, 0.5, 0.65), None, S.TXT, 4, A(t, dur, 0.5, 0.65))
    write(d, (W // 2, 900), "Subscribe so you don't miss it", 40, S.DIM, A(t, dur, 0.6, 0.75), "Regular", "mm")


# ======================================================================= scenes + narration
SCENES = [
    ("01_hook", s_hook, 12), ("02_cover", s_cover, 12),
    ("03_m1_claim", s_m1_claim, 15), ("04_m1_race", s_m1_race, 16), ("05_m1_wrong", s_m1_wrong, 16), ("06_m1_verdict", s_m1_verdict, 12),
    ("07_turn", s_turn, 16), ("08_newton", s_newton, 15), ("09_pressure", s_pressure, 17), ("10_speed", s_speed, 16), ("11_scale", s_scale, 16),
    ("12_m2_claim", s_m2_claim, 13), ("13_m2_both", s_m2_both, 16),
    ("14_aoa", s_aoa, 16), ("15_formula", s_formula, 16), ("16_stall", s_stall, 17), ("17_flaps", s_flaps, 16),
    ("18_m3_claim", s_m3_claim, 12), ("19_m3_flat", s_m3_flat, 16), ("20_m3_camber", s_m3_camber, 13), ("21_m3_inverted", s_m3_inverted, 16),
    ("22_vortex", s_vortex, 16), ("23_drag", s_drag, 16),
    ("24_altitude", s_altitude, 16),
    ("25_score", s_score, 12), ("26_recap", s_recap, 15), ("27_end", s_end, 8),
]

NARRATION = {
 "01_hook": "A big airliner can weigh hundreds of tonnes at take-off. And its wings hold all of that up, using nothing but air. Most of us learned how that works at school. The trouble is, the most popular explanation is wrong. So, what do wings really do?",
 "02_cover": "We'll test three common myths. One: the air over the top has to keep pace with the air underneath. Two: lift is either Bernoulli or Newton, and only one can be right. Three: a wing needs a curved top. Along the way: angles, stalls, wingtips, and thin air.",
 "03_m1_claim": "Here's the textbook story. The air splits at the front of the wing. The path over the curved top is longer. The two halves must meet up again at the back, at the same moment. So the air on top has to go faster. Faster air has lower pressure, and the wing is pushed up.",
 "04_m1_race": "Now, here's the clever bit. In a wind tunnel, you can release a line of smoke puffs just ahead of a wing, all at the same moment, and watch. The puffs that go over the top race ahead, and reach the back edge first, well before their partners underneath. They never meet up again.",
 "05_m1_wrong": "And nothing in physics says they should. The air has no reason to keep a date with its neighbour. The numbers don't work either: the path over the top is only a few percent longer, which would give far too little lift. And the story can't explain flat paper wings, or planes flying upside down.",
 "06_m1_verdict": "So, myth one: false. But notice: the air over the top really is faster, and the pressure there really is lower. Those parts are right. It's the reason that was wrong. So what does a wing actually do?",
 "07_turn": "A wing is a machine for turning air. It meets the oncoming air at a slight angle. The air flows over and under it, follows its shape, and leaves the back edge heading slightly downward. That's called downwash. And just ahead of the wing, the air even rises a little to meet it.",
 "08_newton": "That's Newton's third law at work. If the wing pushes air down, the air pushes the wing up. Every second, a wing in flight sends a huge mass of air downward. Turn more air, or turn it more sharply, and the push back gets bigger.",
 "09_pressure": "But how does that push actually reach the wing? Through pressure. Here's the pressure pattern around our model wing. Blue is below the surrounding air pressure, red is above it. There's a strong low-pressure zone over the top, and a gentler high-pressure zone underneath. For typical wings, the low pressure on top does more of the lifting.",
 "10_speed": "And pressure and speed go together. Where the pressure drops, the air speeds up. That's what Bernoulli's principle describes. In our model, air just above the middle of the wing moves about a third faster than the oncoming air, and just below, nearly a fifth slower. The speed and the pressure aren't cause and effect. They're two sides of the same flow.",
 "11_scale": "And the pressure difference is surprisingly small. Take an example wing carrying seven hundred kilograms on every square metre. Holding that up needs an average difference of about six thousand nine hundred pascals. The air around us presses at about a hundred and one thousand. So it's under seven percent, spread over a very big wing.",
 "12_m2_claim": "Which brings us to myth two. People love to argue about this one. One side says lift is Bernoulli: low pressure on top. The other side says it's Newton: air thrown downward. Surely only one of them can be right?",
 "13_m2_both": "Actually, both are right, because they describe the same flow. Pressure is how the force reaches the wing's surface. Downwash is where the air goes as a result. Add up the pressure all over the wing, or add up the change in the air's motion, and done properly, you get the same lift. So myth two: false. It's both.",
 "14_aoa": "Step three: the most important setting of all, the angle of attack. That's the angle between the wing and the oncoming air. Not the ground: the air. Tilt the wing up a little more, and it turns more air downward, so it makes more lift. At small angles, lift grows roughly in step with the angle.",
 "15_formula": "So what sets the lift? Four things: how dense the air is, how big the wing is, its shape and angle, and the speed, squared. Double the speed, at the same angle, and you get four times the lift. That's why a slow plane, taking off or landing, flies with its nose higher.",
 "16_stall": "But there's a limit. Past a critical angle, often around fifteen degrees for many wings, the air can no longer follow the curved top. It breaks away into a tumbling, swirling wake, and lift drops sharply. That's a stall. It's about the angle, not the engines, and it can happen at any speed.",
 "17_flaps": "For take-off and landing, wings change shape. Flaps slide out from the back edge, and curve the wing more. On many airliners, slats slide forward from the front edge, helping the air stay attached at bigger angles. Together, they let the plane make enough lift at much lower speeds.",
 "18_m3_claim": "Myth three: a wing has to have a curved top to make lift. It's true that most wings are curved. Engineers call that curve camber. But is the curve what makes the lift?",
 "19_m3_flat": "Think of a paper aeroplane. Its wings are completely flat, and it glides just fine, because the angle alone turns the air. And a symmetric wing, the same shape on top and underneath, makes lift too, as soon as it's tilted.",
 "20_m3_camber": "So what does camber add? A cambered wing makes lift even at zero angle, where a symmetric wing makes none. And it's usually more efficient at the lift a plane needs in cruise. Helpful, but not essential.",
 "21_m3_inverted": "And upside down? Aerobatic planes often use symmetric wings. Flying inverted, the pilot holds the nose up, relative to the flight path, so the wing meets the air at a positive angle again. Even a normal curved wing can lift upside down, with enough angle, just less efficiently. So myth three: false.",
 "22_vortex": "Step five: the wingtips. Remember, higher pressure below, lower pressure above. At the tips, nothing keeps them apart, so air spills around, from underneath up to the top. Add the plane's forward motion, and that spill becomes a pair of swirling tubes of air, trailing behind the tips. These are wingtip vortices.",
 "23_drag": "Those swirls cost energy: a kind of drag that comes with making lift. Long, thin wings, like a glider's, keep it smaller for the same lift. Many airliners add upturned winglets to help. And because big planes leave strong swirls behind them, aircraft are spaced apart on approach, to let them fade.",
 "24_altitude": "Step six: up high. At a typical airliner cruising height, around eleven kilometres, the air is only about thirty percent as dense as at sea level. To make the same lift at the same angle, the plane has to fly almost twice as fast through the air. Which is fine: in the thin air, that extra speed costs roughly the same drag.",
 "25_score": "Scorecard. The air over the top must meet up with the air below? False: it gets there first. Only Bernoulli, or only Newton? False: it's both. A wing needs a curved top? False: the angle does the work.",
 "26_recap": "Right, let's recap. A wing turns air downward, and the air pushes back. That push arrives as pressure: low on top, higher below, with faster air over the top. Lift grows with air density, wing area, angle and speed squared, until too much angle causes a stall. And at the tips, the difference spills over into swirling vortices.",
 "27_end": "Next episode: how does a car's airbag know when to fire? Thanks for watching, and subscribe, so you don't miss it.",
}
OUTPUT = "aeroplane_wing_lift_ep47_narrated.mp4"


def render(name, fn, dur): S.render_to("ep47", name, fn, dur)


if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(S.preview("ep47", SCENES))
