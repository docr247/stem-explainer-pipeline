"""Tech 101, episode 62: How does a pacemaker keep a heart beating on time?  (chalk style, what-happens-if)

Follow one missed heartbeat through the system.
Chapters: 1 the heart's own clock (sinoatrial node cells drift up to threshold and fire; the wave spreads over the
atria, waits ~0.1 s in the atrioventricular node, then races down to the ventricles; P, QRS and T on an ECG),
2 when the timing fails (pauses from a slow sinus node; heart block: P waves with no QRS; slow backup rhythms,
often only 20-40 per minute from the ventricles; dizziness, fainting, tiredness), 3 the device (generator under the
skin below the collarbone, lead through a vein into the right ventricle, leadless capsules; tip fixed by a tiny screw
or tines; one wire both listens and pulses; example pulse 2.5 V for 0.4 ms, capture threshold and margin, pacing
spike + wide beat on the ECG; not a defibrillator), 4 listening first (millivolt signals, amplifier, filter,
sensitivity line; lower rate 60/min = 1000 ms countdown reset by every sensed beat; the missed beat: the countdown
runs out and it paces; blanking and refractory periods), 5 two chambers and exercise (letter code VVI / AAI / DDD;
sense the atrium, wait an AV delay, pace the ventricle only if needed; accelerometer rate response, upper rate),
6 power for years (example 1 Ah battery over 10 years = ~11 uA average; example pulse energy V^2/R x t = ~5 uJ,
~5 uW at 60/min; typically ~5-15 years; generator swap, leads usually stay; wireless checks), replay, recap.

Numbers are computed below and example values are labelled as examples on screen.
No brands, logos, real products or real people: generic heart and device sketches only.
"""
import math, sys
import numpy as np
import style
from style import clamp, ease, prog, grow, mix
from ep4 import A, lerp, write, sketch_box, cross, tick
from ep20 import chalk, chalk_arrow, wave

S = style.get("chalk")
W, H, FPS = S.W, S.H, S.FPS
VOICE, SPEED, LANG = S.VOICE, S.SPEED, S.LANG

HI, OK, BAD = S.HILITE, S.GOOD, S.BAD
ELEC = HI                 # the electrical wave: chalk yellow
MUSC = BAD                # heart muscle: pink
DEV = S.ACCENT            # the device: chalk blue
TMR = OK                  # timer: green
METAL = (190, 196, 206)
DARK = mix(S.BG, (0, 0, 0), 0.22)

# ---- numbers (computed; quoted in narration)
BEATS_DAY = 70 * 60 * 24                      # at an example 70 beats a minute
assert 100_000 <= BEATS_DAY <= 101_000        # "about a hundred thousand"
BEATS_10Y = BEATS_DAY * 365.25 * 10
assert 3.6e8 < BEATS_10Y < 3.8e8              # "over three hundred and sixty million"
LOWER = 60                                    # example lower rate, beats per minute
LRI_MS = 60000 / LOWER
assert LRI_MS == 1000
V_PULSE, T_PULSE, R_LEAD = 2.5, 0.4e-3, 500.0 # example pulse and lead resistance
E_PULSE = V_PULSE ** 2 / R_LEAD * T_PULSE     # joules, simple resistive model
assert abs(E_PULSE - 5e-6) < 1e-9             # 5 microjoules
P_PACE = E_PULSE * LOWER / 60                 # watts if every beat is paced at 60/min
assert abs(P_PACE - 5e-6) < 1e-9
BATT_AH, YEARS = 1.0, 10                      # example battery capacity and life
I_AVG_UA = BATT_AH / (YEARS * 8766) * 1e6     # average current, microamps
assert 11.0 < I_AVG_UA < 11.6                 # "about eleven microamps"
THRESH_V = 0.8                                # example capture threshold


# ======================================================================= geometry helpers
def catmull(pts, n=10, closed=False):
    """Smooth a polyline through its points (Catmull-Rom)."""
    P = list(pts)
    if closed: P = [P[-1]] + P + [P[0], P[1]]
    else: P = [P[0]] + P + [P[-1]]
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for j in range(n):
            u = j / n
            u2, u3 = u * u, u * u * u
            out.append(tuple(0.5 * ((2 * p1[c]) + (-p0[c] + p2[c]) * u + (2 * p0[c] - 5 * p1[c] + 4 * p2[c] - p3[c]) * u2 +
                                    (-p0[c] + 3 * p1[c] - 3 * p2[c] + p3[c]) * u3) for c in range(2)))
    out.append(P[-2])
    return out


# heart in unit coordinates (x right, y down; viewer's left = the patient's right side)
TOP = [(-0.85, -0.15), (-0.9, -0.45), (-0.72, -0.72), (-0.42, -0.86), (-0.12, -0.8), (0.1, -0.86), (0.42, -0.92),
       (0.72, -0.74), (0.9, -0.46), (0.88, -0.2)]
BOT = [(0.88, -0.2), (0.86, 0.15), (0.72, 0.5), (0.5, 0.8), (0.28, 1.0), (0.1, 0.95), (-0.2, 0.72), (-0.5, 0.45),
       (-0.75, 0.15), (-0.85, -0.15)]
AVL = [(-0.85, -0.15), (-0.4, -0.2), (0.05, -0.2), (0.5, -0.22), (0.88, -0.2)]
SA = (-0.55, -0.62)
AV = (0.02, -0.24)
HIS = [(0.02, -0.24), (0.06, -0.02)]
LBB = [(0.06, -0.02), (0.16, 0.3), (0.26, 0.62), (0.3, 0.86)]
RBB = [(0.06, -0.02), (-0.02, 0.3), (0.08, 0.66), (0.24, 0.88)]
PURK_L = [(0.3, 0.86), (0.5, 0.72), (0.68, 0.45), (0.78, 0.1)]
PURK_R = [(0.24, 0.88), (0.0, 0.7), (-0.35, 0.45), (-0.66, 0.12)]
LEAD = [(-0.5, -1.45), (-0.5, -0.86), (-0.46, -0.45), (-0.3, 0.05), (-0.08, 0.5), (0.14, 0.84)]
TOP_S, BOT_S, AVL_S = catmull(TOP), catmull(BOT), catmull(AVL)


def hp(c, s, p, beat=0.0):
    """Unit heart point -> screen, with a small squeeze when beat > 0."""
    sq = 1 - 0.05 * beat
    return (c[0] + p[0] * s * sq, c[1] + p[1] * s * sq)


def heart(d, c, s, k, atria=0.0, vent=0.0, beat=0.0, st=S, labels=False, width=5, lk=None):
    """Schematic heart: outline, atria/ventricle divide, septum. atria/vent tint the chambers (0..1)."""
    if k <= 0.01: return
    P = lambda pts: [hp(c, s, p, beat) for p in pts]
    top, bot, avl = P(TOP_S), P(BOT_S), P(AVL_S)
    base = mix(st.BG, MUSC, 0.16)
    d.polygon(top + avl[::-1], fill=st.fade(mix(base, MUSC, 0.5 * clamp(atria)), k))
    d.polygon(bot + avl, fill=st.fade(mix(base, MUSC, 0.5 * clamp(vent)), k))
    # vessels on top (generic stubs)
    for x0 in (-0.5, -0.38):
        chalk(d, P([(x0, -0.84), (x0, -1.12)]), st.LINE, k, 4, st)
    chalk(d, P([(0.02, -0.82), (0.0, -1.05), (0.2, -1.2), (0.45, -1.12), (0.5, -0.92)]), st.LINE, k, 4, st)
    chalk(d, top + bot[1:], MUSC, k, width, st)
    chalk(d, avl, mix(st.BG, st.LINE, 0.6), k, 3, st)
    chalk(d, P([(0.03, -0.8), (0.02, -0.22)]), mix(st.BG, st.LINE, 0.6), k, 3, st)
    chalk(d, P(catmull([(0.04, -0.2), (0.12, 0.3), (0.24, 0.9)])), mix(st.BG, st.LINE, 0.6), k, 3, st)
    if labels:
        kk = k if lk is None else lk
        sz = max(24, int(s * 0.095))
        for txt, p in (("right atrium", (-0.44, -0.44)), ("left atrium", (0.5, -0.48)),
                       ("right ventricle", (-0.32, 0.22)), ("left ventricle", (0.5, 0.25))):
            write(d, hp(c, s, p, beat), txt, sz, st.DIM, kk, "Regular", "mm", st=st)


def conduction(d, c, s, k_sa=0.0, k_atria=0.0, k_av=0.0, k_his=0.0, k_purk=0.0, beat=0.0, st=S, glow=1.0):
    """The wiring: SA node, spread over the atria, AV node, His bundle, branches and Purkinje fibres."""
    P = lambda pts: [hp(c, s, p, beat) for p in pts]
    col = mix(st.BG, ELEC, 0.45 + 0.55 * glow)
    if k_sa > 0.01:
        st.circle(d, hp(c, s, SA, beat), max(8, s * 0.05), col, None, 2, k_sa)
    if k_atria > 0.01:
        for q in ((0.55, -0.2), (0.0, -0.3), (-0.75, -0.25), (0.3, -0.7)):
            chalk_arrow(d, hp(c, s, SA, beat), hp(c, s, (SA[0] + (q[0] - SA[0]) * 0.9, SA[1] + (q[1] - SA[1]) * 0.9), beat),
                        col, k_atria, 3, st)
    if k_av > 0.01:
        st.circle(d, hp(c, s, AV, beat), max(7, s * 0.04), col, None, 2, k_av)
    if k_his > 0.01:
        chalk(d, P(HIS), col, k_his * 3, 5, st)
        chalk(d, P(catmull(LBB)), col, k_his * 3 - 1, 4, st)
        chalk(d, P(catmull(RBB)), col, k_his * 3 - 1, 4, st)
    if k_purk > 0.01:
        chalk(d, P(catmull(PURK_L)), col, k_purk, 3, st)
        chalk(d, P(catmull(PURK_R)), col, k_purk, 3, st)


def lead(d, c, s, k, st=S, tip=True, width=6, col=None):
    """A pacing lead entering from the top vein and ending at the right-ventricle apex."""
    if k <= 0.01: return
    pts = [hp(c, s, p) for p in catmull(LEAD)]
    chalk(d, pts, col or DEV, k, width, st)
    if tip and k > 0.95:
        st.circle(d, hp(c, s, LEAD[-1]), max(7, s * 0.035), METAL, None, 2, 1)


def generator(d, c, w, h, k, st=S, label=True):
    """A pacemaker generator: a small rounded metal can with a clear header block on top."""
    if k <= 0.01: return
    x, y = c
    sketch_box(d, (x - w / 2, y - h / 2 + h * 0.18, x + w / 2, y + h / 2), METAL, k, w * 0.32, 4, fill=mix(st.BG, METAL, 0.3), st=st)
    sketch_box(d, (x - w * 0.32, y - h / 2, x + w * 0.32, y - h / 2 + h * 0.22), DEV, k, 6, 3, fill=mix(st.BG, DEV, 0.2), st=st)
    if label and w > 120:
        write(d, (x, y + h * 0.18), "battery + circuits", int(w * 0.11), st.DIM, (k - 0.5) / 0.5, "Regular", "mm", st=st)


# ======================================================================= ECG helpers
def g(t, mu, sig, a): return a * math.exp(-0.5 * ((t - mu) / sig) ** 2)


def ecg_val(t, beats):
    """Surface-ECG-like value at time t (s). beats: list of (time, kind):
    'n' normal (P then QRS then T), 'p' a P wave only (blocked), 'v' a paced ventricular beat (wide), 'e' slow escape (wide)."""
    y = 0.0
    for tb, kind in beats:
        dt = t - tb
        if dt < -0.3 or dt > 0.9: continue
        if kind in ("n", "p", "pv"):
            y += g(t, tb, 0.028, 0.16)
        if kind == "n":
            q = tb + 0.16
            y += g(t, q - 0.022, 0.009, -0.12) + g(t, q, 0.011, 1.0) + g(t, q + 0.024, 0.011, -0.28) + g(t, q + 0.3, 0.05, 0.3)
        if kind in ("v", "e", "pv"):
            q = tb + (0.16 if kind == "pv" else 0.0)
            y += g(t, q + 0.05, 0.035, 0.75) + g(t, q + 0.11, 0.03, -0.25) + g(t, q + 0.38, 0.06, -0.28)
    return y


def spikes_of(beats):
    return [tb + (0.16 if kind == "pv" else 0.0) for tb, kind in beats if kind in ("v", "pv")]


def ecg_strip(d, x0, y0, w, h, beats, tspan, k, col=None, st=S, width=4, t0=0.0, spike_col=None):
    """Draw an ECG over tspan seconds; k reveals it left to right. Pacing spikes drawn as thin tall lines."""
    if k <= 0.01: return
    n = max(60, int(w / 3))
    pts = []
    for i in range(n + 1):
        u = i / n
        pts.append((x0 + w * u, y0 - h * ecg_val(t0 + tspan * u, beats)))
    chalk(d, pts, col or st.TXT, k, width, st)
    for ts in spikes_of(beats):
        u = (ts - t0) / tspan
        if 0 <= u <= clamp(k):
            x = x0 + w * u
            chalk(d, [(x, y0 + 6), (x, y0 - h * 1.25)], spike_col or DEV, 1, 3, st)


def timer_bar(d, x0, y, w, frac, k, st=S, label=None, col=TMR):
    """A countdown bar: fills left to right as time since the last beat passes."""
    if k <= 0.01: return
    sketch_box(d, (x0, y - 22, x0 + w, y + 22), st.LINE, k, 12, 3, fill=DARK, st=st)
    fw = (w - 12) * clamp(frac)
    if fw > 2:
        d.rounded_rectangle((x0 + 6, y - 16, x0 + 6 + fw, y + 16), 8, fill=st.fade(mix(st.BG, col if frac < 0.999 else HI, 0.8), k))
    if label: write(d, (x0 + w + 20, y), label, 28, st.DIM, k, "Bold", "lm", st=st)


def bolt(d, c, s, col, k, st=S):
    if k <= 0.01: return
    x, y = c
    pts = [(x + 0.15 * s, y - s), (x - 0.35 * s, y + 0.1 * s), (x + 0.05 * s, y + 0.1 * s), (x - 0.15 * s, y + s),
           (x + 0.35 * s, y - 0.1 * s), (x - 0.05 * s, y - 0.1 * s)]
    d.polygon(pts, fill=st.fade(mix(st.BG, col, 0.7), k))
    chalk(d, pts + [pts[0]], col, k, 4, st)


def torso(d, c, s, k, st=S):
    """A simple front-view chest outline with collarbones."""
    if k <= 0.01: return
    x, y = c
    P = lambda pts: [(x + px * s, y + py * s) for px, py in pts]
    chalk(d, P(catmull([(-0.16, -1.05), (-0.14, -0.86), (-0.55, -0.78), (-0.78, -0.6), (-0.82, 0.2), (-0.7, 0.9)])), st.LINE, k, 5, st)
    chalk(d, P(catmull([(0.16, -1.05), (0.14, -0.86), (0.55, -0.78), (0.78, -0.6), (0.82, 0.2), (0.7, 0.9)])), st.LINE, k, 5, st)
    chalk(d, P(catmull([(-0.1, -0.74), (-0.35, -0.7), (-0.6, -0.64)])), mix(st.BG, st.LINE, 0.55), k, 4, st)
    chalk(d, P(catmull([(0.1, -0.74), (0.35, -0.7), (0.6, -0.64)])), mix(st.BG, st.LINE, 0.55), k, 4, st)


def heart_in_torso(c, s):
    """Screen centre and size of the heart inside torso(c, s)."""
    return (c[0] + 0.1 * s, c[1] - 0.02 * s), 0.27 * s


# ======================================================================= hook + route
def s_hook(d, t, dur):
    S.chrome(d, "", "", f"At about 70 beats a minute, your heart beats about {BEATS_DAY:,} times a day. What if one beat just... doesn't come?", t, dur)
    k = A(t, dur, 0.02, 0.18)
    c, s = (560, 560), 250
    period = 1.0
    ph = (t % period) / period
    beat = 0.0 if A(t, dur, 0.5, 0.52) >= 1 and A(t, dur, 0.5, 0.75) < 1 else max(0.0, math.sin(ph * math.pi * 2)) * (1 - ph)
    heart(d, c, s, k, atria=beat, vent=beat, beat=beat)
    write(d, (1340, 330), f"~{BEATS_DAY // 1000 * 1000:,}", 110, HI, A(t, dur, 0.08, 0.25), "Bold", "mm")
    write(d, (1340, 430), "beats a day", 44, S.TXT, A(t, dur, 0.12, 0.28), "Bold", "mm")
    # a strip with one beat missing
    kk = A(t, dur, 0.3, 0.6)
    beats = [(0.2, "n"), (1.2, "n"), (3.2, "n")]
    ecg_strip(d, 1000, 700, 700, 110, beats, 4.0, kk)
    kq = A(t, dur, 0.6, 0.72)
    if kq > 0.01:
        S.circle(d, (1000 + 700 * 2.35 / 4, 650), 70, None, HI, 4, kq)
        write(d, (1000 + 700 * 2.35 / 4, 540), "missing!", 38, HI, kq, "Bold", "mm")
    write(d, (1350, 820), "example heart trace", 24, S.DIM, kk, "Regular", "mm")


def s_route(d, t, dur):
    S.chrome(d, "", "Follow one missed beat", "We'll meet the heart's own clock, see how it fails, then follow a pacemaker as it listens, waits, and steps in.", t, dur)
    steps = [("1", "the heart's own clock"), ("2", "when the timing fails"), ("3", "the device"),
             ("4", "listening first"), ("5", "two chambers + exercise"), ("6", "power for years")]
    for i, (n, s_) in enumerate(steps):
        kk = A(t, dur, 0.04 + i * 0.1, 0.16 + i * 0.1)
        col, row = i % 2, i // 2
        x, y = 160 + col * 820, 280 + row * 190
        S.circle(d, (x + 40, y + 60), 40, S.PANEL, HI, 4, kk)
        write(d, (x + 40, y + 62), n, 44, HI, kk, "Bold", "mm")
        write(d, (x + 110, y + 60), s_, 44, S.TXT, (kk - 0.2) / 0.8, "Bold", "lm")


# ======================================================================= step 1: the heart's own clock
def s_sa(d, t, dur):
    S.chrome(d, "STEP 1 · THE HEART'S OWN CLOCK", "A clock made of cells", "A small patch of cells in the right atrium, the sinoatrial node, sets the pace. Its voltage creeps up until it fires.", t, dur)
    k = A(t, dur, 0.03, 0.2)
    c, s = (500, 610), 250
    heart(d, c, s, k, labels=True, lk=A(t, dur, 0.1, 0.25))
    conduction(d, c, s, k_sa=A(t, dur, 0.15, 0.25), glow=0.5 + 0.5 * math.sin(t * 5))
    ks = A(t, dur, 0.2, 0.3)
    sa = hp(c, s, SA)
    chalk_arrow(d, (sa[0] - 150, sa[1] - 110), (sa[0] - 16, sa[1] - 14), HI, ks, 4)
    write(d, (sa[0] - 150, sa[1] - 140), "S A node", 32, HI, ks, "Bold", "mm")
    # pacemaker-cell voltage: slow ramp, fire, reset
    x0, y0, w, h = 980, 760, 760, 360
    kg = A(t, dur, 0.3, 0.45)
    chalk(d, [(x0, y0 - h), (x0, y0), (x0 + w, y0)], S.LINE, kg, 4)
    write(d, (x0 + w / 2, y0 + 45), "time", 26, S.DIM, kg, "Regular", "mm")
    write(d, (x0 + 10, y0 - h - 24), "voltage across a S A node cell", 26, S.DIM, kg, "Regular", "lm")
    thr = y0 - h * 0.55
    kt = A(t, dur, 0.4, 0.5)
    for j in range(12):
        xa = x0 + j * w / 12
        chalk(d, [(xa, thr), (xa + w / 24, thr)], HI, kt, 3)
    write(d, (x0 + w + 10, thr), "fire!", 28, HI, kt, "Bold", "lm")
    kc = A(t, dur, 0.45, 0.8)
    pts = []
    for i in range(241):
        u = i / 240
        ph = (u * 3) % 1
        if ph < 0.75: v = 0.15 + 0.4 * (ph / 0.75) ** 1.3
        elif ph < 0.82: v = 0.55 + 0.35 * (ph - 0.75) / 0.07
        else: v = 0.9 - 0.75 * (ph - 0.82) / 0.18
        pts.append((x0 + w * u, y0 - h * v))
    chalk(d, pts, OK, kc, 5)
    write(d, (x0 + w * 0.13, y0 - h * 0.15 - 30), "slow creep", 26, OK, A(t, dur, 0.55, 0.65), "Bold", "mm")


def s_spread(d, t, dur):
    S.chrome(d, "STEP 1 · THE HEART'S OWN CLOCK", "One wave, a planned route", "The wave sweeps over both atria, waits about a tenth of a second in the A V node, then races down to the ventricles.", t, dur)
    k = A(t, dur, 0.03, 0.15)
    c, s = (520, 580), 280
    u = (t / dur * 1.6) % 1.0 if t / dur > 0.15 else 0.0
    k_sa = 1.0 if u > 0 else 0.6
    k_at = clamp(u / 0.25)
    k_av = clamp((u - 0.22) / 0.05)
    k_his = clamp((u - 0.45) / 0.15)
    k_pk = clamp((u - 0.58) / 0.12)
    at = clamp(k_at) * (1 - clamp((u - 0.5) / 0.2))
    ve = clamp((u - 0.6) / 0.1) * (1 - clamp((u - 0.9) / 0.1))
    heart(d, c, s, k, atria=at, vent=ve, beat=ve * 0.8)
    conduction(d, c, s, k_sa, k_at, k_av, k_his, k_pk, beat=ve * 0.8)
    rows = [("1", "S A node fires", ELEC, 0.2), ("2", "atria squeeze", MUSC, 0.3),
            ("3", "A V node: a short wait", ELEC, 0.4), ("4", "fast wiring to the ventricles", ELEC, 0.5),
            ("5", "ventricles squeeze", MUSC, 0.6)]
    for i, (n, s_, col, a) in enumerate(rows):
        kk = A(t, dur, a, a + 0.1)
        y = 300 + i * 95
        write(d, (1080, y), n, 44, HI, kk, "Bold", "mm")
        write(d, (1130, y), s_, 38, col, kk, "Bold", "lm")
    kd = A(t, dur, 0.7, 0.82)
    sketch_box(d, (1060, 770, 1780, 840), HI, kd)
    write(d, (1420, 805), "wait: about 0.1 s, so the atria finish first", 28, HI, kd, "Bold", "mm")


def s_ecg(d, t, dur):
    S.chrome(d, "STEP 1 · THE HEART'S OWN CLOCK", "The beat on an E C G", "Skin electrodes see the wave: a small P wave for the atria, a tall Q R S spike for the ventricles, a T wave as they reset.", t, dur)
    k = A(t, dur, 0.05, 0.5)
    x0, y0, w, h = 200, 640, 1520, 300
    beats = [(0.15, "n"), (1.15, "n"), (2.15, "n")]
    ecg_strip(d, x0, y0, w, h, beats, 3.0, k, width=5)
    labs = [(0.15, 0.16, "P", "atria", 0.55, 0), (0.31, 1.0, "QRS", "ventricles", 0.62, 40), (0.61, 0.3, "T", "reset", 0.69, 0)]
    for tb, v, s_, sub, a, dy in labs:
        kk = A(t, dur, a, a + 0.08)
        x = x0 + w * tb / 3.0
        y = y0 - h * v - 40
        write(d, (x, y - 10), s_, 40, HI, kk, "Bold", "mm")
        write(d, (x, y0 + 60 + dy), sub, 28, S.DIM, kk, "Regular", "mm")
    kr = A(t, dur, 0.72, 0.84)
    chalk(d, [(x0 + w * 0.31 / 3, 770), (x0 + w * 1.31 / 3, 770)], OK, kr, 4)
    write(d, (x0 + w * 1.31 / 3 + 30, 770), "1 second here = 60 beats a minute", 28, OK, kr, "Bold", "lm")


# ======================================================================= step 2: when the timing fails
def s_fail(d, t, dur):
    S.chrome(d, "STEP 2 · WHEN THE TIMING FAILS", "Two ways the beat goes missing", "The clock can slow or pause. Or the wave can get stuck at the A V node: the atria beat, but the ventricles never hear.", t, dur)
    k = A(t, dur, 0.04, 0.2)
    sketch_box(d, (120, 270, 900, 830), S.LINE, k)
    write(d, (510, 320), "the clock pauses", 38, HI, k, "Bold", "mm")
    ecg_strip(d, 150, 620, 720, 150, [(0.2, "n"), (1.2, "n"), (4.0, "n")], 4.0, A(t, dur, 0.15, 0.45))
    write(d, (510, 760), "nothing at all for a while", 28, S.DIM, A(t, dur, 0.4, 0.5), "Regular", "mm")
    k2 = A(t, dur, 0.45, 0.6)
    sketch_box(d, (1020, 270, 1800, 830), S.LINE, k2)
    write(d, (1410, 320), "heart block", 38, HI, k2, "Bold", "mm")
    beats = [(0.2, "n"), (1.0, "p"), (1.8, "n"), (2.6, "p"), (3.4, "p")]
    ecg_strip(d, 1050, 620, 720, 150, beats, 4.0, A(t, dur, 0.55, 0.8))
    for tb in (1.0, 2.6, 3.4):
        kk = A(t, dur, 0.75, 0.85)
        x = 1050 + 720 * tb / 4.0
        write(d, (x, 560), "P", 28, HI, kk, "Bold", "mm")
    write(d, (1410, 760), "P waves with no beat after them", 28, S.DIM, A(t, dur, 0.8, 0.9), "Regular", "mm")
    S.pill(d, (960, 880), "sketches, not real recordings", 22, S.DIM, A(t, dur, 0.85, 0.95))


def s_escape(d, t, dur):
    S.chrome(d, "STEP 2 · WHEN THE TIMING FAILS", "The backup is slow", "Lower parts of the heart have backup clocks, but they're slow: from the ventricles, often only about 20 to 40 a minute.", t, dur)
    k = A(t, dur, 0.04, 0.2)
    rows = [("S A node", "usually 60 to 100 / min at rest", OK), ("near the A V node", "often about 40 to 60 / min", HI),
            ("ventricles", "often only about 20 to 40 / min", BAD)]
    for i, (a, b, col) in enumerate(rows):
        kk = A(t, dur, 0.06 + i * 0.12, 0.18 + i * 0.12)
        y = 300 + i * 130
        sketch_box(d, (140, y, 1000, y + 105), col, kk)
        write(d, (180, y + 52), a, 36, col, kk, "Bold", "lm")
        write(d, (960, y + 52), b, 28, S.TXT, (kk - 0.3) / 0.7, "Regular", "rm")
    kr = A(t, dur, 0.5, 0.65)
    sketch_box(d, (1120, 300, 1790, 665), S.LINE, kr)
    write(d, (1455, 350), "too slow, and you may feel", 30, S.TXT, kr, "Bold", "mm")
    for i, s_ in enumerate(("dizzy", "faint", "breathless, tired")):
        kk = A(t, dur, 0.58 + i * 0.07, 0.66 + i * 0.07)
        write(d, (1455, 440 + i * 70), s_, 40, BAD, kk, "Bold", "mm")
    kb = A(t, dur, 0.78, 0.9)
    ecg_strip(d, 200, 850, 1500, 90, [(0.3, "e"), (2.8, "e"), (5.3, "e")], 6.0, kb, col=BAD)
    write(d, (1760, 820), "slow backup", 26, BAD, kb, "Bold", "rm")


# ======================================================================= step 3: the device
def s_parts(d, t, dur):
    S.chrome(d, "STEP 3 · THE DEVICE", "A can and a wire", "The generator sits under the skin below the collarbone. A thin lead runs through a vein into the right ventricle.", t, dur)
    k = A(t, dur, 0.03, 0.2)
    c, s = (560, 600), 330
    torso(d, c, s, k)
    hc, hs = heart_in_torso(c, s)
    heart(d, hc, hs, A(t, dur, 0.1, 0.25), width=4)
    gx, gy = c[0] + 0.42 * s, c[1] - 0.5 * s
    generator(d, (gx, gy), 110, 96, A(t, dur, 0.25, 0.4), label=False)
    kl = A(t, dur, 0.4, 0.7)
    top = hp(hc, hs, LEAD[0])
    route = catmull([(gx - 30, gy - 40), (gx - 90, gy - 70), (c[0] + 0.05 * s, gy - 60), (top[0], top[1] - 20)]) + \
        [hp(hc, hs, p) for p in catmull(LEAD)]
    chalk(d, route, DEV, kl, 5)
    if kl > 0.95: S.circle(d, hp(hc, hs, LEAD[-1]), 7, METAL, None, 2, 1)
    kr = A(t, dur, 0.5, 0.62)
    sketch_box(d, (1120, 280, 1800, 480), METAL, kr)
    write(d, (1160, 330), "generator", 36, METAL, kr, "Bold", "lm")
    write(d, (1160, 385), "sealed metal case:", 28, S.DIM, kr, "Regular", "lm")
    write(d, (1160, 430), "battery + electronics", 28, S.DIM, kr, "Regular", "lm")
    k2 = A(t, dur, 0.62, 0.74)
    sketch_box(d, (1120, 510, 1800, 680), DEV, k2)
    write(d, (1160, 560), "lead", 36, DEV, k2, "Bold", "lm")
    write(d, (1160, 615), "insulated wire, through a vein", 28, S.DIM, k2, "Regular", "lm")
    k3 = A(t, dur, 0.78, 0.9)
    sketch_box(d, (1120, 710, 1800, 880), S.LINE, k3)
    write(d, (1160, 760), "leadless type", 36, S.TXT, k3, "Bold", "lm")
    write(d, (1160, 815), "a capsule inside the heart itself", 28, S.DIM, k3, "Regular", "lm")
    S.pill(d, (900, 290), "sketch, not to scale", 22, S.DIM, A(t, dur, 0.5, 0.6))


def s_tip(d, t, dur):
    S.chrome(d, "STEP 3 · THE DEVICE", "The tip touches the heart wall", "The lead's tip is held in the heart muscle by a tiny screw or soft tines. The same wire both listens and delivers pulses.", t, dur)
    k = A(t, dur, 0.03, 0.2)
    # a zoom on the heart wall
    wall = [(200 + i * 40, 740 + 25 * math.sin(i * 0.7)) for i in range(21)]
    d.polygon(wall + [(1000, 900), (200, 900)], fill=S.fade(mix(S.BG, MUSC, 0.35), k))
    chalk(d, wall, MUSC, k, 6)
    write(d, (600, 860), "heart muscle (inner wall)", 30, S.TXT, k, "Bold", "mm")
    kl = A(t, dur, 0.15, 0.4)
    tx, ty = 600, 735
    d.rectangle((tx - 26, 300, tx + 26, ty - 40), fill=S.fade(mix(S.BG, DEV, 0.35), kl))
    chalk(d, [(tx - 26, 300), (tx - 26, ty - 40)], DEV, kl, 4)
    chalk(d, [(tx + 26, 300), (tx + 26, ty - 40)], DEV, kl, 4)
    write(d, (tx + 60, 380), "insulated lead", 30, DEV, kl, "Bold", "lm")
    ks = A(t, dur, 0.35, 0.55)
    if ks > 0.01:
        d.rectangle((tx - 30, ty - 44, tx + 30, ty - 10), fill=S.fade(METAL, ks))
        pts = []
        for i in range(60):
            u = i / 59
            pts.append((tx + 18 * math.sin(u * 2 * math.pi * 3), ty - 10 + 60 * u * ks))
        chalk(d, pts, METAL, 1, 4)
    write(d, (tx + 60, ty - 70), "metal tip + tiny screw", 30, METAL, ks, "Bold", "lm")
    kr = A(t, dur, 0.55, 0.7)
    sketch_box(d, (1150, 300, 1790, 540), HI, kr)
    write(d, (1470, 350), "one wire, two jobs", 36, HI, kr, "Bold", "mm")
    write(d, (1470, 420), "listen: tiny voltages", 30, OK, A(t, dur, 0.6, 0.7), "Bold", "mm")
    write(d, (1470, 475), "pace: short pulses", 30, DEV, A(t, dur, 0.65, 0.75), "Bold", "mm")
    write(d, (1470, 640), "other leads hold on", 28, S.DIM, A(t, dur, 0.75, 0.85), "Regular", "mm")
    write(d, (1470, 680), "with soft tines, like barbs", 28, S.DIM, A(t, dur, 0.78, 0.88), "Regular", "mm")


def s_pulse(d, t, dur):
    S.chrome(d, "STEP 3 · THE DEVICE", "A tiny, short pulse", "Example: 2.5 volts for 0.4 milliseconds. If it's above the heart's threshold, the muscle fires and a whole beat follows.", t, dur)
    k = A(t, dur, 0.03, 0.2)
    x0, y0, w, h = 180, 560, 700, 240
    chalk(d, [(x0, y0 - h - 20), (x0, y0), (x0 + w, y0)], S.LINE, k, 4)
    write(d, (x0 + w / 2, y0 + 45), "time (zoomed in)", 26, S.DIM, k, "Regular", "mm")
    kp = A(t, dur, 0.15, 0.35)
    px = x0 + 260
    chalk(d, [(x0, y0), (px, y0), (px, y0 - h), (px + 90, y0 - h), (px + 90, y0), (x0 + w, y0)], DEV, kp, 6)
    write(d, (px + 45, y0 - h - 40), "2.5 V", 36, DEV, kp, "Bold", "mm")
    write(d, (px + 45, y0 + 90), "0.4 ms", 32, DEV, kp, "Bold", "mm")
    kt = A(t, dur, 0.3, 0.42)
    ty = y0 - h * THRESH_V / V_PULSE
    for j in range(14):
        xa = x0 + j * w / 14
        chalk(d, [(xa, ty), (xa + w / 28, ty)], HI, kt, 3)
    write(d, (x0 + w + 10, ty), f"threshold, e.g. {THRESH_V} V", 26, HI, kt, "Bold", "lm")
    S.pill(d, (x0 + w / 2, 760), "example values; set for each patient", 22, S.DIM, A(t, dur, 0.4, 0.5))
    kc = A(t, dur, 0.5, 0.75)
    ecg_strip(d, 1150, 620, 620, 200, [(0.3, "v")], 1.4, kc, width=5)
    kk = A(t, dur, 0.6, 0.7)
    write(d, (1150 + 620 * 0.3 / 1.4, 330), "pacing spike", 28, DEV, kk, "Bold", "mm")
    write(d, (1460, 760), "then a wider beat", 30, S.TXT, A(t, dur, 0.7, 0.8), "Bold", "mm")
    write(d, (1460, 810), "(it spreads from the tip)", 26, S.DIM, A(t, dur, 0.74, 0.84), "Regular", "mm")


def s_notjolt(d, t, dur):
    S.chrome(d, "STEP 3 · THE DEVICE", "Not a jolt", "A pacemaker doesn't shock a stopped heart back to life. That's a different device, a defibrillator. This one sends tiny nudges.", t, dur)
    k = A(t, dur, 0.04, 0.2)
    sketch_box(d, (140, 280, 900, 820), OK, k)
    write(d, (520, 330), "pacemaker", 44, OK, k, "Bold", "mm")
    rows = ["fixes a beat that's too slow", "or missing", "tiny pulses, microjoules", "you don't usually feel them"]
    for i, s_ in enumerate(rows):
        write(d, (520, 420 + i * 80), s_, 32, S.TXT, A(t, dur, 0.15 + i * 0.07, 0.25 + i * 0.07), "Bold", "mm")
    k2 = A(t, dur, 0.45, 0.6)
    sketch_box(d, (1020, 280, 1780, 820), BAD, k2)
    write(d, (1400, 330), "defibrillator (I C D)", 40, BAD, k2, "Bold", "mm")
    rows2 = ["watches for dangerous", "fast rhythms", "can give a big shock", "many also pace"]
    for i, s_ in enumerate(rows2):
        write(d, (1400, 420 + i * 80), s_, 32, S.TXT, A(t, dur, 0.55 + i * 0.07, 0.65 + i * 0.07), "Bold", "mm")
    bolt(d, (1400, 760), 40, BAD, A(t, dur, 0.82, 0.9))


# ======================================================================= step 4: listening first
def s_sense(d, t, dur):
    S.chrome(d, "STEP 4 · LISTENING FIRST", "Hearing the heart from inside", "Between pulses, the lead picks up the heart's own signal: a few millivolts. It's amplified, filtered, and compared with a line.", t, dur)
    k = A(t, dur, 0.03, 0.2)
    blocks = [("lead tip", "a few mV", METAL), ("amplify", "", DEV), ("filter", "keep the beat", DEV), ("compare", "above the line?", HI)]
    for i, (a, b, col) in enumerate(blocks):
        kk = A(t, dur, 0.04 + i * 0.08, 0.14 + i * 0.08)
        x = 220 + i * 380
        sketch_box(d, (x - 150, 280, x + 150, 420), col, kk)
        write(d, (x, 330 if b else 350), a, 34, col, kk, "Bold", "mm")
        if b: write(d, (x, 385), b, 26, S.DIM, kk, "Regular", "mm")
        if i < 3: chalk_arrow(d, (x + 152, 350), (x + 228, 350), S.DIM, kk, 4)
    # signal with a sensitivity line
    x0, y0, w, h = 200, 780, 1300, 250
    kw = A(t, dur, 0.35, 0.7)
    beats = [(0.2, "n"), (1.05, "n"), (1.9, "n"), (2.75, "n")]
    ecg_strip(d, x0, y0, w, h, beats, 3.4, kw, col=OK)
    kl = A(t, dur, 0.5, 0.6)
    ly = y0 - h * 0.55
    for j in range(26):
        xa = x0 + j * w / 26
        chalk(d, [(xa, ly), (xa + w / 52, ly)], HI, kl, 3)
    write(d, (x0 + w + 20, ly), "sensitivity", 28, HI, kl, "Bold", "lm")
    write(d, (x0 + w + 20, ly + 38), "line", 28, HI, kl, "Bold", "lm")
    for i, (tb, _) in enumerate(beats):
        kk = A(t, dur, 0.62 + i * 0.06, 0.7 + i * 0.06)
        x = x0 + w * (tb + 0.16) / 3.4
        tick(d, (x + 30, y0 - h - 20), 16, OK, kk)
    write(d, (x0, y0 + 80), "each tick = \"a beat happened\"", 28, OK, A(t, dur, 0.8, 0.9), "Bold", "lm")


def s_timer(d, t, dur):
    S.chrome(d, "STEP 4 · LISTENING FIRST", f"A {LRI_MS / 1000:.0f}-second countdown", f"Example lower rate: {LOWER} a minute, so {LRI_MS:.0f} milliseconds. Every beat it hears restarts the countdown. No pulse needed.", t, dur)
    k = A(t, dur, 0.03, 0.2)
    write(d, (W // 2, 300), f"{LOWER} beats a minute  =  one every {LRI_MS:.0f} ms", 44, HI, k, "Bold", "mm")
    # animated: natural beats every 0.85 s keep resetting the bar
    period = 0.85
    tt = max(0.0, t - dur * 0.2)
    since = tt % period if tt > 0 else 0.0
    kb = A(t, dur, 0.2, 0.3)
    timer_bar(d, 360, 470, 1100, since / (LRI_MS / 1000), kb, label=f"of {LRI_MS:.0f} ms")
    write(d, (360, 420), "time since the last beat", 28, S.DIM, kb, "Regular", "lm")
    write(d, (360 + 1100 * period / (LRI_MS / 1000), 530), "beat!", 26, OK, kb if since < 0.2 and tt > 0 else 0, "Bold", "mm")
    x0, y0, w, h = 360, 720, 1100, 160
    n = int(tt / period) + 1
    span = 4.0
    t0 = max(0.0, tt - span)
    beats = [(i * period - 0.16, "n") for i in range(1, n + 2)]
    if kb > 0.01:
        n2 = max(60, int(w / 3))
        pts = []
        for i in range(n2 + 1):
            u = i / n2
            tau = t0 + span * u
            if tau > tt: break
            pts.append((x0 + w * u, y0 - h * ecg_val(tau, beats)))
        if len(pts) > 1: chalk(d, pts, OK, 1, 4)
    kr = A(t, dur, 0.6, 0.72)
    sketch_box(d, (560, 790, 1360, 850), OK, kr)
    write(d, (960, 820), "heart on time: the pacemaker stays quiet", 30, OK, kr, "Bold", "mm")


def s_missed(d, t, dur):
    S.chrome(d, "STEP 4 · LISTENING FIRST", "The missed beat", "No beat comes. The countdown runs on to 1000 milliseconds, and the pacemaker sends its pulse. Beat restored.", t, dur)
    k = A(t, dur, 0.03, 0.15)
    c, s = (420, 600), 240
    u = t / dur
    # timeline in seconds of 'story time': beat at 0, no beat, pace at 1.0
    st_t = 1.6 * clamp((u - 0.12) / 0.6)
    paced = st_t >= 1.0
    vent = clamp(1 - (st_t - 1.0) / 0.35) if paced else 0.0
    heart(d, c, s, k, vent=vent, beat=vent * 0.8)
    lead(d, c, s, k, width=5)
    if paced and st_t < 1.15:
        tipp = hp(c, s, LEAD[-1])
        for j in range(3):
            S.circle(d, tipp, 20 + j * 22 + (st_t - 1.0) * 300, None, DEV, 3, 1 - (st_t - 1.0) / 0.15)
    frac = min(1.0, st_t / 1.0)
    timer_bar(d, 860, 350, 760, frac, k, label=f"{min(st_t, 1.0) * 1000:.0f} ms", col=TMR if frac < 1 else HI)
    write(d, (860, 300), "countdown since the last beat", 28, S.DIM, k, "Regular", "lm")
    kx = A(t, dur, 0.3, 0.4)
    if not paced:
        write(d, (1240, 440), "listening... no beat yet", 32, HI, kx, "Bold", "mm")
    else:
        write(d, (1240, 440), "time's up: PACE", 40, DEV, 1, "Bold", "mm")
    x0, y0, w, h = 860, 800, 900, 170
    beats = [(-0.16, "n"), (1.0, "v")]
    span = 2.0
    reveal = clamp((st_t + 0.35) / span)
    ecg_strip(d, x0, y0, w, h, beats, span, reveal * k, t0=-0.35, col=OK)
    kk = A(t, dur, 0.85, 0.95)
    write(d, (x0 + w / 2, y0 + 70), "one paced beat fills the gap", 30, OK, kk, "Bold", "mm")


def s_blank(d, t, dur):
    S.chrome(d, "STEP 4 · LISTENING FIRST", "Don't count the wrong things", "Right after a beat or a pulse, it briefly ignores its input, so it doesn't count its own pulse or the T wave as a new beat.", t, dur)
    k = A(t, dur, 0.04, 0.3)
    x0, y0, w, h = 160, 640, 1600, 240
    beats = [(0.2, "n"), (1.25, "n")]
    ecg_strip(d, x0, y0, w, h, beats, 2.2, k, col=OK)
    kb = A(t, dur, 0.3, 0.45)
    for tb in (0.36, 1.41):
        xa = x0 + w * tb / 2.2
        xb = x0 + w * (tb + 0.3) / 2.2
        if kb > 0.01:
            d.rectangle((xa, y0 - h - 60, xa + (xb - xa) * kb, y0 + 20), fill=S.fade(mix(S.BG, S.DIM, 0.25), kb))
        write(d, ((xa + xb) / 2, y0 - h - 90), "ignore", 30, S.DIM, kb, "Bold", "mm")
    kt = A(t, dur, 0.45, 0.55)
    write(d, (x0 + w * 0.66 / 2.2, y0 + 80), "T wave: not a new beat", 28, HI, kt, "Bold", "mm")
    chalk_arrow(d, (x0 + w * 0.66 / 2.2, y0 + 50), (x0 + w * 0.66 / 2.2, y0 - h * 0.3 + 10), HI, kt, 3)
    kr = A(t, dur, 0.6, 0.72)
    sketch_box(d, (160, 800, 900, 900), BAD, kr)
    write(d, (530, 850), "count too much: pulses skipped", 30, BAD, kr, "Bold", "mm")
    k2 = A(t, dur, 0.7, 0.82)
    sketch_box(d, (1020, 800, 1760, 900), BAD, k2)
    write(d, (1390, 850), "count too little: extra pulses", 30, BAD, k2, "Bold", "mm")
    S.pill(d, (960, 960), "so the settings are checked and adjusted", 22, S.DIM, A(t, dur, 0.85, 0.93))


# ======================================================================= step 5: two chambers and exercise
def s_code(d, t, dur):
    S.chrome(d, "STEP 5 · TWO CHAMBERS AND EXERCISE", "Three letters say what it does", "First letter: which chamber it paces. Second: which it senses. Third: what it does when it senses a beat.", t, dur)
    k = A(t, dur, 0.04, 0.2)
    heads = [("paces", "A, V or D (both)"), ("senses", "A, V or D (both)"), ("on a sensed beat", "I = hold back, D = both")]
    for i, (a, b) in enumerate(heads):
        kk = A(t, dur, 0.06 + i * 0.1, 0.16 + i * 0.1)
        x = 340 + i * 620
        sketch_box(d, (x - 280, 270, x + 280, 420), HI, kk)
        write(d, (x, 320), a, 34, HI, kk, "Bold", "mm")
        write(d, (x, 378), b, 26, S.DIM, kk, "Regular", "mm")
    ex = [("V V I", "ventricle only: pace it unless it beats by itself"), ("A A I", "atrium only: for a slow S A node"),
          ("D D D", "both chambers: keeps them in step")]
    for i, (a, b) in enumerate(ex):
        kk = A(t, dur, 0.45 + i * 0.13, 0.57 + i * 0.13)
        y = 510 + i * 120
        write(d, (220, y), a, 56, DEV, kk, "Bold", "lm", mono=True)
        write(d, (520, y), b, 32, S.TXT, kk, "Bold", "lm")
    write(d, (960, 880), "A = atrium,  V = ventricle,  D = dual", 28, S.DIM, A(t, dur, 0.85, 0.95), "Regular", "mm")


def s_ddd(d, t, dur):
    S.chrome(d, "STEP 5 · TWO CHAMBERS AND EXERCISE", "Filling in for a blocked wave", "In heart block, it hears the atrium beat, waits a short delay, and paces the ventricle only if it hasn't beaten by itself.", t, dur)
    k = A(t, dur, 0.03, 0.2)
    c, s = (440, 600), 240
    u = (t / dur * 2.2) % 1.0 if t / dur > 0.2 else 0.0
    at = clamp(u / 0.1) * (1 - clamp((u - 0.3) / 0.2))
    paced = u > 0.45
    ve = clamp((u - 0.45) / 0.08) * (1 - clamp((u - 0.75) / 0.15)) if paced else 0.0
    heart(d, c, s, k, atria=at, vent=ve, beat=ve * 0.8)
    # two leads: atrium and ventricle
    lead(d, c, s, k, width=4)
    chalk(d, [hp(c, s, p) for p in catmull([(-0.44, -1.45), (-0.44, -0.86), (-0.6, -0.75), (-0.7, -0.58)])], DEV, k, 4)
    S.circle(d, hp(c, s, (-0.7, -0.58)), 6, METAL, None, 2, k)
    conduction(d, c, s, k_sa=1 if u > 0 else 0, k_atria=clamp(u / 0.15), k_av=clamp((u - 0.15) / 0.05), glow=0.8)
    if k > 0.5:
        cross(d, hp(c, s, (0.04, -0.05)), 16, BAD, A(t, dur, 0.15, 0.25))
    steps = [("sense the atrium", 0.0, OK), ("wait: A V delay", 0.15, HI), ("no beat? pace the ventricle", 0.45, DEV)]
    for i, (s_, a, col) in enumerate(steps):
        kk = A(t, dur, 0.2 + i * 0.1, 0.3 + i * 0.1)
        on = u >= a
        y = 340 + i * 120
        sketch_box(d, (960, y - 45, 1780, y + 45), col if on else S.DIM, kk)
        write(d, (1000, y), f"{i + 1}. {s_}", 36, col if on else S.DIM, kk, "Bold", "lm")
    ke = A(t, dur, 0.55, 0.7)
    write(d, (1370, 760), "delay: e.g. about 150 ms", 30, HI, ke, "Bold", "mm")
    write(d, (1370, 810), "follows the heart's own rhythm", 30, S.TXT, A(t, dur, 0.65, 0.78), "Bold", "mm")
    S.pill(d, (1370, 870), "example setting", 22, S.DIM, A(t, dur, 0.75, 0.85))


def s_rate(d, t, dur):
    S.chrome(d, "STEP 5 · TWO CHAMBERS AND EXERCISE", "Speeding up when you move", "If the heart's own clock can't speed up, a motion sensor inside the can notices activity and raises the pacing rate.", t, dur)
    k = A(t, dur, 0.03, 0.2)
    # accelerometer: mass on springs inside a box
    bx, by = 420, 540
    sketch_box(d, (bx - 200, by - 160, bx + 200, by + 160), METAL, k)
    jig = 18 * math.sin(t * 9) * A(t, dur, 0.3, 0.4) * (1 - A(t, dur, 0.85, 0.95))
    sketch_box(d, (bx - 50 + jig, by - 50, bx + 50 + jig, by + 50), HI, k, 10, 4, fill=mix(S.BG, HI, 0.35))
    for side in (-1, 1):
        x1 = bx + side * 50 + jig
        x2 = bx + side * 190
        pts = [(x1 + (x2 - x1) * i / 12, by + (14 if i % 2 else -14) * (0 < i < 12)) for i in range(13)]
        chalk(d, pts, S.LINE, k, 3)
    write(d, (bx, by + 210), "motion sensor (accelerometer)", 30, S.TXT, k, "Bold", "mm")
    # rate graph
    x0, y0, w, h = 900, 820, 820, 460
    kg = A(t, dur, 0.3, 0.45)
    chalk(d, [(x0, y0 - h), (x0, y0), (x0 + w, y0)], S.LINE, kg, 4)
    write(d, (x0 + w / 2, y0 + 45), "time", 26, S.DIM, kg, "Regular", "mm")
    write(d, (x0 + 10, y0 - h - 24), "pacing rate (beats / min)", 26, S.DIM, kg, "Regular", "lm")
    r = lambda u: 60 + 50 * clamp((u - 0.3) / 0.15) * (1 - clamp((u - 0.7) / 0.2))
    yr = lambda v: y0 - h * (v - 40) / 100
    pts = [(x0 + w * u, yr(r(u))) for u in np.linspace(0, 1, 100)]
    chalk(d, pts, DEV, A(t, dur, 0.4, 0.75), 6)
    for v, lab, col in ((60, "lower rate, e.g. 60", S.DIM), (130, "upper limit, e.g. 130", BAD)):
        kk = A(t, dur, 0.45, 0.55)
        for j in range(16):
            xa = x0 + j * w / 16
            chalk(d, [(xa, yr(v)), (xa + w / 32, yr(v))], col, kk, 3)
        write(d, (x0 + w - 10, yr(v) - 24), lab, 24, col, kk, "Bold", "rm")
    write(d, (x0 + w * 0.5, yr(110) - 40), "walking", 28, HI, A(t, dur, 0.6, 0.7), "Bold", "mm")
    S.pill(d, (420, 880), "some use breathing instead", 22, S.DIM, A(t, dur, 0.8, 0.9))


# ======================================================================= step 6: power for years
def s_battery(d, t, dur):
    S.chrome(d, "STEP 6 · POWER FOR YEARS", "A battery that sips", f"Example: a 1 amp-hour lithium battery lasting 10 years means an average of only about {I_AVG_UA:.0f} microamps.", t, dur)
    k = A(t, dur, 0.03, 0.2)
    generator(d, (420, 580), 380, 380, k, label=False)
    kb = A(t, dur, 0.15, 0.3)
    sketch_box(d, (290, 560, 550, 700), OK, kb, 14, 4, fill=mix(S.BG, OK, 0.25))
    write(d, (420, 630), "lithium battery", 28, OK, kb, "Bold", "mm")
    km = A(t, dur, 0.3, 0.5)
    sketch_box(d, (900, 290, 1790, 560), HI, km)
    write(d, (1345, 340), "example", 28, S.DIM, km, "Regular", "mm")
    write(d, (1345, 410), f"1 Ah  ÷  ({YEARS} years × 8,766 h)", 40, S.TXT, km, "Bold", "mm")
    write(d, (1345, 500), f"≈ {I_AVG_UA:.0f} µA on average", 52, HI, A(t, dur, 0.45, 0.6), "Bold", "mm")
    kc = A(t, dur, 0.62, 0.78)
    sketch_box(d, (900, 620, 1790, 860), S.LINE, kc)
    write(d, (1345, 680), f"{YEARS} years at 70 beats a minute:", 32, S.TXT, kc, "Bold", "mm")
    write(d, (1345, 760), f"about {BEATS_10Y / 1e6:.0f} million beats", 44, OK, A(t, dur, 0.7, 0.82), "Bold", "mm")
    write(d, (1345, 820), "watched, one by one", 28, S.DIM, A(t, dur, 0.76, 0.86), "Regular", "mm")


def s_energy(d, t, dur):
    S.chrome(d, "STEP 6 · POWER FOR YEARS", "Microjoules per beat", f"Simple model: 2.5 V across 500 ohms for 0.4 ms is about {E_PULSE * 1e6:.0f} microjoules. At 60 a minute, about {P_PACE * 1e6:.0f} microwatts.", t, dur)
    k = A(t, dur, 0.03, 0.2)
    sketch_box(d, (160, 290, 1000, 650), HI, k)
    write(d, (580, 340), "energy of one pulse", 32, S.DIM, k, "Bold", "mm")
    write(d, (580, 430), "E = V² ÷ R × t", 56, S.TXT, A(t, dur, 0.1, 0.25), "Bold", "mm")
    write(d, (580, 510), "2.5² ÷ 500 × 0.0004", 40, S.TXT, A(t, dur, 0.2, 0.35), "Bold", "mm", mono=True)
    write(d, (580, 595), f"≈ {E_PULSE * 1e6:.0f} µJ", 44, HI, A(t, dur, 0.3, 0.45), "Bold", "mm")
    k2 = A(t, dur, 0.45, 0.6)
    sketch_box(d, (1100, 290, 1780, 650), DEV, k2)
    write(d, (1440, 340), "paced every beat, 60 / min", 30, S.DIM, k2, "Bold", "mm")
    write(d, (1440, 460), f"≈ {P_PACE * 1e6:.0f} µW", 80, DEV, A(t, dur, 0.5, 0.65), "Bold", "mm")
    k3 = A(t, dur, 0.68, 0.8)
    sketch_box(d, (360, 700, 1560, 860), S.LINE, k3)
    write(d, (960, 750), "and when the heart beats by itself,", 32, S.TXT, k3, "Bold", "mm")
    write(d, (960, 810), "that pulse is never sent", 36, OK, A(t, dur, 0.74, 0.86), "Bold", "mm")
    S.pill(d, (960, 930), "simple model, example values", 22, S.DIM, A(t, dur, 0.85, 0.93))


def s_replace(d, t, dur):
    S.chrome(d, "STEP 6 · POWER FOR YEARS", "When the battery runs low", "Batteries typically last around 5 to 15 years. The whole can is swapped, usually keeping the same leads, and checked wirelessly.", t, dur)
    k = A(t, dur, 0.03, 0.2)
    rows = [("typically about 5 to 15 years", "depends on how often it paces and its settings", HI),
            ("it warns ahead of time", "the clinic sees the battery getting low", OK),
            ("swap the can", "leads are usually left in place and reconnected", DEV),
            ("checked wirelessly", "a programmer reads it and adjusts settings", S.ACCENT)]
    for i, (a, b, col) in enumerate(rows):
        kk = A(t, dur, 0.06 + i * 0.17, 0.18 + i * 0.17)
        y = 280 + i * 150
        sketch_box(d, (160, y, 1300, y + 125), col, kk)
        write(d, (200, y + 45), a, 36, col, kk, "Bold", "lm")
        write(d, (200, y + 92), b, 28, S.DIM, (kk - 0.3) / 0.7, "Regular", "lm")
    kg = A(t, dur, 0.3, 0.45)
    generator(d, (1570, 450), 260, 240, kg, label=False)
    kw = A(t, dur, 0.6, 0.75)
    for j in range(3):
        pts = [(1570 + (60 + j * 40) * math.cos(a), 640 + (60 + j * 40) * math.sin(a)) for a in np.linspace(0.6, 2.54, 10)]
        chalk(d, pts, S.ACCENT, kw, 3)
    sketch_box(d, (1440, 760, 1700, 880), S.ACCENT, kw, 14, 4, fill=DARK)
    write(d, (1570, 820), "programmer", 28, S.ACCENT, kw, "Bold", "mm")


# ======================================================================= replay, recap, end
def s_replay(d, t, dur):
    S.chrome(d, "REPLAY", "The missed beat, start to finish", "A beat, then the countdown. No beat comes, so at 1000 ms: one pulse. Next time the heart beats by itself: no pulse.", t, dur)
    k = A(t, dur, 0.03, 0.15)
    x0, y0, w, h = 160, 640, 1600, 200
    beats = [(0.2, "n"), (1.36, "v"), (2.16, "n")]
    ecg_strip(d, x0, y0, w, h, beats, 3.0, A(t, dur, 0.08, 0.7), col=OK, width=5)
    marks = [(0.36, "beat heard", OK, 0.2), (0.9, "listening...", HI, 0.35), (1.36, "1000 ms: pace", DEV, 0.5),
             (2.32, "heart beats itself: no pulse", OK, 0.68)]
    for tb, s_, col, a in marks:
        kk = A(t, dur, a, a + 0.08)
        x = x0 + w * tb / 3.0
        write(d, (x, y0 + 80), s_, 30, col, kk, "Bold", "mm")
        chalk(d, [(x, y0 + 45), (x, y0 + 20)], col, kk, 3)
    kt = A(t, dur, 0.2, 0.55)
    timer_bar(d, x0 + w * 0.36 / 3.0, 340, w * 1.0 / 3.0, clamp((t / dur - 0.2) / 0.35), kt)
    write(d, (x0 + w * 0.36 / 3.0, 295), "countdown", 26, S.DIM, kt, "Regular", "lm")
    write(d, (960, 830), "listen first, pace only when needed", 40, HI, A(t, dur, 0.8, 0.92), "Bold", "mm")


def s_recap(d, t, dur):
    S.chrome(d, "RECAP", "How a pacemaker keeps time", "The heart has its own clock and wiring. When a beat goes missing, a pacemaker that's always listening sends a tiny pulse, for years.", t, dur)
    rows = [("1", "S A node clock, A V node wait"), ("2", "slow clock or blocked wave"),
            ("3", "a can, a lead, a tiny pulse"), ("4", "listen: countdown reset by every beat"),
            ("5", "two chambers, faster when you move"), ("6", "microamps, for years")]
    for i, (n, s_) in enumerate(rows):
        kk = A(t, dur, 0.05 + i * 0.12, 0.15 + i * 0.12)
        col, row = i % 2, i // 2
        x, y = 140 + col * 830, 270 + row * 165
        sketch_box(d, (x, y, x + 800, y + 140), S.LINE, kk)
        write(d, (x + 40, y + 70), n, 56, HI, kk, "Bold", "lm")
        write(d, (x + 100, y + 70), s_, 32, S.TXT, (kk - 0.3) / 0.7, "Bold", "lm")


def s_end(d, t, dur):
    k = A(t, dur, 0.02, 0.14)
    write(d, (W // 2, 250), "NEXT EPISODE", 40, S.ACCENT, k, "Bold", "mm")
    write(d, (W // 2, 370), "How does an e-ink screen", 76, S.TXT, A(t, dur, 0.08, 0.3), "Bold", "mm")
    write(d, (W // 2, 465), "show a page with no power?", 76, S.TXT, A(t, dur, 0.18, 0.4), "Bold", "mm")
    ke = A(t, dur, 0.4, 0.55)
    sketch_box(d, (W / 2 - 200, 560, W / 2 + 200, 880), S.LINE, ke, 18, 5, fill=mix(S.BG, S.LINE, 0.12))
    for j in range(6):
        y = 610 + j * 42
        chalk(d, [(W / 2 - 150, y), (W / 2 + 150 - (80 if j == 5 else 0), y)], S.DIM, ke, 4)
    write(d, (W // 2, 955), "Subscribe so you don't miss it", 40, S.DIM, A(t, dur, 0.6, 0.75), "Regular", "mm")


# ======================================================================= scenes + narration
SCENES = [
    ("01_hook", s_hook, 12), ("02_route", s_route, 12),
    ("03_sa", s_sa, 16), ("04_spread", s_spread, 16), ("05_ecg", s_ecg, 15),
    ("06_fail", s_fail, 16), ("07_escape", s_escape, 15),
    ("08_parts", s_parts, 16), ("09_tip", s_tip, 15), ("10_pulse", s_pulse, 16), ("11_notjolt", s_notjolt, 14),
    ("12_sense", s_sense, 16), ("13_timer", s_timer, 16), ("14_missed", s_missed, 16), ("15_blank", s_blank, 16),
    ("16_code", s_code, 15), ("17_ddd", s_ddd, 16), ("18_rate", s_rate, 16),
    ("19_battery", s_battery, 16), ("20_energy", s_energy, 16), ("21_replace", s_replace, 16),
    ("22_replay", s_replay, 14), ("23_recap", s_recap, 15), ("24_end", s_end, 8),
]

NARRATION = {
 "01_hook": "At around seventy beats a minute, your heart beats about a hundred thousand times a day, every day, without you thinking about it. But what happens if one of those beats just doesn't come? Let's follow one missed heartbeat, and the tiny device that fills the gap.",
 "02_route": "Here's the route. First, the heart's own clock, and the wiring it uses. Then, how that timing can fail. Then we'll meet the pacemaker itself: how it listens, how it decides to step in, how it handles two chambers and exercise, and how it runs for years on one small battery.",
 "03_sa": "Right. Your heart has its own built-in clock. It's a small patch of special cells in the wall of the right atrium, called the sinoatrial node, or S A node. The voltage across these cells creeps slowly upwards by itself. When it crosses a threshold, they fire, reset, and start creeping up again. Every heartbeat starts here.",
 "04_spread": "That electrical wave spreads across both atria, the two upper chambers, and they squeeze. Then it reaches the atrioventricular node, the A V node, which holds it back for about a tenth of a second, so the atria can finish emptying. Then it races down fast wiring in the wall between the ventricles, and spreads out, so the big lower chambers squeeze together.",
 "05_ecg": "You can see all of this on an E C G, using electrodes on the skin. The small bump is the P wave: the atria firing. The tall spike is the Q R S: the ventricles firing. And the gentler T wave is the ventricles resetting, ready for the next beat. At sixty beats a minute, there's one of these every second.",
 "06_fail": "Now, here's how beats go missing. Sometimes the clock itself slows down, or pauses, and for a moment, nothing happens at all. Or the clock is fine, but the wave gets stuck at the A V node. That's called heart block. On the trace, you see P waves, the atria beating, with no ventricle beat after them.",
 "07_escape": "The heart does have backup clocks, lower down. But they're slow. At rest, the S A node usually runs at about sixty to a hundred beats a minute. Backup cells near the A V node often manage only about forty to sixty. And from the ventricles, often only about twenty to forty. Too slow, and a person can feel dizzy, faint, breathless, or very tired.",
 "08_parts": "Step three: the device. A pacemaker has two main parts. The generator is a small, sealed metal case, holding a battery and electronics, usually placed under the skin just below the collarbone. From it, a thin insulated wire, called a lead, runs through a vein into the heart, often ending in the right ventricle. Some newer pacemakers have no lead at all: a small capsule sits inside the heart itself.",
 "09_tip": "At the end of the lead is a metal tip, held against the inner wall of the heart. Some leads use a tiny screw that twists into the muscle. Others use soft tines that catch, a bit like barbs. And here's the clever bit. The same wire does two jobs. It listens to the heart's own tiny voltages, and it delivers pulses.",
 "10_pulse": "A pacing pulse is tiny and short. As an example, two and a half volts, for less than half a millisecond. The muscle fires only if the pulse is above its threshold, so the output is set comfortably above it, with a safety margin. On an E C G, you see a sharp pacing spike, then a wider beat, because the wave spreads out from the tip, instead of through the fast wiring.",
 "11_notjolt": "A quick myth check. A pacemaker doesn't shock a stopped heart back to life. That's a different device: an implanted defibrillator, or I C D, which watches for dangerous fast rhythms and can deliver a big shock. Many of those can pace too. A pacemaker's pulses are just microjoules, and people usually don't feel them.",
 "12_sense": "Step four: listening. Most of the time, the pacemaker is simply listening. Through the lead, it picks up the heart's own electrical signal, just a few millivolts. It amplifies it, filters out what isn't a heartbeat, and compares it with a threshold line, called the sensitivity. Each time the signal crosses that line, it counts one beat.",
 "13_timer": "Then it runs a countdown. Say the lower rate is set to sixty beats a minute. That's one beat every thousand milliseconds. Every time it hears a beat, the countdown starts again from zero. While the heart keeps beating on time, the countdown never runs out, and the pacemaker sends nothing at all.",
 "14_missed": "Now, the missed beat. The last beat is heard, and the countdown starts. Two hundred milliseconds. Five hundred. Eight hundred. Still nothing. At a thousand milliseconds, time's up. The pacemaker sends its pulse down the lead. The ventricle fires, the beat happens, and the countdown starts over, listening again.",
 "15_blank": "There's a catch. Right after a beat, or its own pulse, the pacemaker briefly ignores its input. Otherwise it might count its own pulse, or the T wave, as a new beat. Count too much, and it holds back pulses that are needed. Count too little, and it sends pulses that aren't. So these settings are checked and adjusted for each person.",
 "16_code": "Step five. Pacemakers are described by a short letter code. The first letter says which chamber it paces: A for atrium, V for ventricle, or D for both. The second says which it senses. The third says what it does when it senses a beat: I means it holds back. So V V I paces the ventricle unless it beats by itself. And D D D works with both chambers, and keeps them in step.",
 "17_ddd": "That matters in heart block. A dual chamber pacemaker has a second lead in the right atrium. It hears the atrium beat, then waits a short delay, for example about a hundred and fifty milliseconds, just like the A V node would. If the ventricle hasn't beaten by then, it paces it. So the ventricles follow the heart's own rhythm.",
 "18_rate": "But what if the heart's own clock can't speed up when you exercise? Many pacemakers have a motion sensor, an accelerometer, inside the case. When you start moving, it notices, and raises the pacing rate, up to a set upper limit. When you stop, the rate comes back down. Some use changes in breathing instead.",
 "19_battery": "Step six: power. All of this runs on a small lithium battery, sealed inside the can. Here's an example. A one amp-hour battery that lasts ten years gives an average current of only about eleven microamps. And in those ten years, at seventy beats a minute, it watches over about three hundred and sixty-eight million heartbeats.",
 "20_energy": "Why so little? Take a simple model. Two and a half volts across five hundred ohms, for four tenths of a millisecond, is about five microjoules per pulse. Pacing every beat at sixty a minute, that's about five microwatts. And whenever the heart beats by itself, that pulse is never sent at all.",
 "21_replace": "Even so, batteries run down. They typically last somewhere around five to fifteen years, depending on how often it paces, and its settings. It warns ahead of time, and the whole can is replaced, usually keeping the same leads. In between, clinics check and adjust it wirelessly, with a programmer, or remote monitoring.",
 "22_replay": "So let's replay that missed beat. A beat is heard, and the countdown starts. The pacemaker listens. No beat comes. At a thousand milliseconds, it sends one tiny pulse, and the ventricles squeeze. Next time, the heart beats by itself, so no pulse is sent. Listen first, and pace only when it's needed.",
 "23_recap": "Right, let's recap. The S A node is the heart's clock, and the A V node times the handover. Beats go missing when the clock slows, or the wave is blocked. A pacemaker is a can, a lead, and a tiny pulse. It listens, with a countdown reset by every beat. It can handle two chambers, and speed up when you move. And it does it all on microamps, for years.",
 "24_end": "Next episode: how does an e-ink screen show a page with no power? Thanks for watching, and subscribe, so you don't miss it.",
}
OUTPUT = "pacemaker_ep62_narrated.mp4"


def render(name, fn, dur): S.render_to("ep62", name, fn, dur)


if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(S.preview("ep62", SCENES))
