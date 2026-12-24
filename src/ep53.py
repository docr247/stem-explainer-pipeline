"""Tech 101, episode 53: How do USB and Ethernet cables carry fast data without errors?  (chalk style, myth-buster)

Chapters: 1 the problem (one wire against ground and a threshold; where noise comes from), 2 myth 1 "more wires
side by side is faster" (parallel buses; skew: 1 ns per bit at 1 Gbit/s, ~20 cm/ns in cable, 5 cm = 1/4 bit;
crosstalk and ribbon cables with a ground wire between signals; verdict: fast links are serial pairs that recover
timing from the data), 3 the pair (opposite copies, receiver looks at the difference; worked subtraction example;
small swings, low emissions, ground offsets; matched pairs and length-matching wiggles; impedance and echoes,
~90 ohm USB, ~100 ohm Ethernet), 4 myth 2 "the twists are for tidiness" (magnetic loop pickup flips every half
twist; electric pickup shared by swapping places; different twist rate per pair), 5 myth 3 "digital never makes
errors" (example error-rate target 1 in 10^10 -> ~1 bad bit every 10 s at 1 Gbit/s; 32-bit CRC on Ethernet
frames; TCP resends; USB packet CRC and retry; streams may glitch), 6 real cables (USB 2: 4 wires and one
half-duplex pair at 480 Mbit/s; USB 3 adds two shielded pairs; gigabit Ethernet on all four pairs both ways
with echo cancellation, transformers, up to 100 m).

Numbers are computed below. Example values are labelled on screen (the +-0.2 V / 0.5 V subtraction, the 5 cm
length difference, the error-rate target). No brands, logos or real products: generic sketches only.
"""
import math, sys
import numpy as np
import style
from style import clamp, ease, prog, grow, mix
from ep4 import A, lerp, write, sketch_box, cross, tick, resistor
from ep20 import chalk, chalk_arrow
from ep14 import verdict, myth_card

S = style.get("chalk")
W, H, FPS = S.W, S.H, S.FPS
VOICE, SPEED, LANG = S.VOICE, S.SPEED, S.LANG

HI, OK, BAD = S.HILITE, S.GOOD, S.BAD
CA = S.ACCENT                          # wire A ("+"): chalk blue
CB = S.EXTRA                           # wire B ("-"): lilac
NZ = BAD                               # noise: pink
DF = OK                                # the difference A - B: green
COPPER = (226, 172, 112)
DARK = mix(S.BG, (0, 0, 0), 0.18)

# ---- numbers (computed; shown on screen and quoted in the narration)
RATE = 1e9                             # bits per second (gigabit)
BIT_NS = 1e9 / RATE                    # 1 ns per bit
V_CM_NS = 20.0                         # typical signal speed in cable, cm per ns (~2/3 of light speed)
assert abs(0.66 * 29.98 - V_CM_NS) < 0.5
BIT_CM = BIT_NS * V_CM_NS              # 20 cm of cable per bit
EXTRA_CM = 5.0                         # example extra wire length
SKEW_BITS = EXTRA_CM / BIT_CM          # 0.25 of a bit
VA, VB, VN = 0.2, -0.2, 0.5            # example wire voltages and noise spike
DIFF0 = VA - VB                        # 0.4 V
DIFF1 = (VA + VN) - (VB + VN)          # still 0.4 V
assert abs(DIFF0 - DIFF1) < 1e-12
BER = 1e-10                            # example error-rate target
SEC_PER_ERR = 1 / (BER * RATE)         # 10 s

BITS = [1, 0, 1, 1, 0, 0, 1, 0]


# ======================================================================= helpers
def bit(u, bits=BITS):
    return bits[min(len(bits) - 1, max(0, int(u * len(bits))))]


def bump(u, c, w): return math.exp(-((u - c) / w) ** 2)


def noise(u):
    """Example noise: a slow wobble plus one big spike (lands on the 6th bit, a 0)."""
    return 0.95 * bump(u, 0.69, 0.035) + 0.16 * math.sin(2 * math.pi * 2.3 * u + 0.7)


def plot(d, x0, ym, w, amp, f, col, k, width=4, st=S, n=None):
    """Plot f(u) for u in 0..1 from x0 to x0+w around ym (amp pixels per unit); k reveals left to right."""
    if k <= 0.01: return
    n = n or max(60, int(w / 3))
    pts = [(x0 + w * i / n, ym - amp * f(i / n)) for i in range(n + 1)]
    chalk(d, pts, col, k, width, st)


def twisted(d, x0, x1, y, amp, turns, k, ca=CA, cb=CB, width=8, phase=0.0, st=S):
    """A twisted pair drawn left to right: back segments first, then front, so the strands cross over."""
    if k <= 0.01: return
    xe = x0 + (x1 - x0) * clamp(k)
    n = max(40, int((xe - x0) / 4))
    th = [phase + 2 * math.pi * turns * (x0 + (xe - x0) * i / n - x0) / (x1 - x0) for i in range(n + 1)]
    xs = [x0 + (xe - x0) * i / n for i in range(n + 1)]
    for front in (False, True):
        for sgn, col in ((1, ca), (-1, cb)):
            run = []
            for x, a in zip(xs, th):
                is_front = (math.cos(a) * sgn) > 0
                if is_front == front:
                    run.append((x, y + sgn * amp * math.sin(a)))
                else:
                    if len(run) > 1: st.line(d, run, col if front else mix(S.BG, col, 0.6), width)
                    run = []
            if len(run) > 1: st.line(d, run, col if front else mix(S.BG, col, 0.6), width)


def straight_pair(d, x0, x1, y, gap, k, ca=CA, cb=CB, width=8, st=S):
    chalk(d, [(x0, y - gap / 2), (x1, y - gap / 2)], ca, k, width, st)
    chalk(d, [(x0, y + gap / 2), (x1, y + gap / 2)], cb, k, width, st)


def receiver(d, c, s, k, st=S, label=True):
    """A difference receiver: triangle with + and - inputs on the left, output on the right."""
    if k <= 0.01: return
    x, y = c
    tri = [(x - 70 * s, y - 80 * s), (x - 70 * s, y + 80 * s), (x + 80 * s, y), (x - 70 * s, y - 80 * s)]
    d.polygon(tri[:3], fill=st.fade(st.PANEL, k))
    chalk(d, tri, st.LINE, k, 5, st)
    write(d, (x - 48 * s, y - 40 * s), "+", int(40 * s), CA, k, "Bold", "mm", st=st)
    write(d, (x - 48 * s, y + 40 * s), "-", int(48 * s), CB, k, "Bold", "mm", st=st)
    if label: write(d, (x, y + 120 * s), "receiver: A - B", int(30 * s), DF, k, "Bold", "mm", st=st)


def bits_text(d, x0, y, bits, gap, col, k, size=40, bad=None, st=S):
    for i, b in enumerate(bits):
        kk = clamp(k * len(bits) - i)
        c = BAD if bad is not None and i == bad else col
        write(d, (x0 + i * gap, y), str(b), size, c, kk, "Bold", "mm", mono=True, st=st)


def zap(d, a, b, col, k, width=4, st=S, n=6, amp=18):
    """A zig-zag 'noise' bolt from a to b."""
    if k <= 0.01: return
    pts = []
    for i in range(n + 1):
        u = i / n
        x, y = lerp(a, b, u)
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy) or 1
        off = (amp if i % 2 else -amp) if 0 < i < n else 0
        pts.append((x - dy / L * off, y + dx / L * off))
    chalk(d, pts, col, k, width, st)


def motor_icon(d, c, r, k, st=S):
    st.circle(d, c, r, mix(st.BG, st.LINE, 0.15), st.LINE, 4, k)
    write(d, c, "M", int(r * 0.9), st.TXT, k, "Bold", "mm", st=st)


def xsection(d, c, R, k, pairs, st=S, shield=True, extra=()):
    """Cable cross-section. pairs: list of (dx, dy, colA, colB, labelOrNone). extra: (dx, dy, col, label) single wires."""
    if k <= 0.01: return
    x, y = c
    st.circle(d, c, R, mix(st.BG, (0, 0, 0), 0.25), st.LINE, 6, k)
    if shield: st.circle(d, c, R - 16, None, COPPER, 3, k)
    for i, (dx, dy, ca, cb, lab) in enumerate(pairs):
        kk = clamp(k * 1.6 - 0.15 * i)
        px, py = x + dx, y + dy
        for sg, col in ((-1, ca), (1, cb)):
            st.circle(d, (px + sg * 26, py), 24, mix(st.BG, col, 0.55), col, 4, kk)
            st.circle(d, (px + sg * 26, py), 9, COPPER, None, 2, kk)
        if lab: write(d, (px, py + 50), lab, 24, st.DIM, kk, "Bold", "mm", st=st)
    for dx, dy, col, lab in extra:
        st.circle(d, (x + dx, y + dy), 24, mix(st.BG, col, 0.55), col, 4, k)
        st.circle(d, (x + dx, y + dy), 9, COPPER, None, 2, k)
        if lab: write(d, (x + dx, y + dy + 46), lab, 22, st.DIM, k, "Bold", "mm", st=st)


# ======================================================================= hook + cover
def s_hook(d, t, dur):
    S.chrome(d, "", "", "A network cable can carry a billion bits a second through noisy copper, and almost every one arrives right. How?", t, dur)
    k = A(t, dur, 0.02, 0.2)
    write(d, (W // 2, 230), "1,000,000,000 bits", 84, HI, A(t, dur, 0.05, 0.22), "Bold", "mm")
    write(d, (W // 2, 320), "every second", 54, S.TXT, A(t, dur, 0.15, 0.28), "Bold", "mm")
    twisted(d, 140, 1780, 560, 26, 14, k, phase=-t * 3)
    # bits flowing along the cable
    kb = A(t, dur, 0.2, 0.3)
    if kb > 0.01:
        for i in range(22):
            x = 140 + ((i * 1640 / 22 + t * 260) % 1640)
            write(d, (x, 490), "10110010"[i % 8], 34, S.TXT, kb, "Bold", "mm", mono=True)
    # noise sources
    kn = A(t, dur, 0.3, 0.45)
    motor_icon(d, (330, 760), 56, kn)
    write(d, (330, 850), "motors", 26, S.DIM, kn, "Bold", "mm")
    chalk(d, [(800, 700), (1120, 700)], S.LINE, kn, 10); chalk(d, [(800, 730), (1120, 730)], S.LINE, kn, 10)
    write(d, (960, 780), "mains cables", 26, S.DIM, kn, "Bold", "mm")
    S.box(d, (1540, 700, 1660, 810), mix(S.BG, S.LINE, 0.15), S.LINE, 14, 4, kn)
    write(d, (1600, 755), "~", 60, S.TXT, kn, "Bold", "mm")
    write(d, (1600, 850), "chargers", 26, S.DIM, kn, "Bold", "mm")
    flick = 0.5 + 0.5 * math.sin(t * 13)
    for (a, b) in (((380, 700), (470, 600)), ((960, 680), (960, 600)), ((1560, 690), (1480, 600))):
        zap(d, a, b, NZ, kn * flick, 4)


def s_cover(d, t, dur):
    S.chrome(d, "", "Three myths to test", "More wires side by side is faster? The twists are just for tidiness? Digital cables never make errors?", t, dur)
    myths = ["more wires side by side = faster", "the twists just keep it tidy", "digital cables never make errors"]
    for i, s_ in enumerate(myths):
        kk = A(t, dur, 0.06 + i * 0.2, 0.22 + i * 0.2)
        myth_card(d, (180, 260 + i * 165, 1180, 400 + i * 165), i + 1, s_, kk)
    kq = A(t, dur, 0.7, 0.85)
    sketch_box(d, (1280, 300, 1760, 720), HI, kq)
    write(d, (1520, 360), "plus the trick", 36, S.TXT, kq, "Bold", "mm")
    write(d, (1520, 410), "behind it all:", 36, S.TXT, kq, "Bold", "mm")
    write(d, (1520, 520), "A - B", 90, DF, A(t, dur, 0.75, 0.88), "Bold", "mm")
    write(d, (1520, 640), "subtraction", 40, HI, A(t, dur, 0.8, 0.9), "Bold", "mm")


# ======================================================================= step 1: the problem
def s_single(d, t, dur):
    S.chrome(d, "STEP 1 · THE PROBLEM", "One wire and a threshold", "The simple way: one wire, measured against ground. Above the line is a 1, below is a 0. A noise spike can flip a bit.", t, dur)
    k = A(t, dur, 0.03, 0.2)
    x0, w, yb, amp = 260, 1400, 720, 380
    chalk(d, [(x0, yb), (x0 + w, yb)], S.DIM, k, 3)
    write(d, (x0 - 20, yb), "0 V", 28, S.DIM, k, "Regular", "rm")
    write(d, (x0 - 20, yb - amp), "high", 28, S.DIM, k, "Regular", "rm")
    kt = A(t, dur, 0.1, 0.25)
    for i in range(0, w, 36):
        chalk(d, [(x0 + i, yb - amp * 0.5), (x0 + i + 18, yb - amp * 0.5)], HI, kt, 3)
    write(d, (x0 + w + 20, yb - amp * 0.5), "threshold", 28, HI, kt, "Bold", "lm")
    kc = A(t, dur, 0.15, 0.4)
    plot(d, x0, yb, w, amp, lambda u: 0.06 + 0.88 * bit(u), CA, kc, 5)
    bits_text(d, x0 + w / 16, 280, BITS, w / 8, S.TXT, A(t, dur, 0.2, 0.35), 40)
    write(d, (x0 - 20, 280), "sent:", 30, S.DIM, A(t, dur, 0.2, 0.3), "Bold", "rm")
    kn = A(t, dur, 0.45, 0.65)
    if kn > 0.01:
        plot(d, x0, yb, w, amp, lambda u: 0.06 + 0.88 * bit(u) + noise(u) * 0.8, NZ, kn, 4)
        zap(d, (x0 + 0.69 * w + 60, 260 + 60), (x0 + 0.69 * w + 10, yb - amp * 0.85), NZ, kn, 4)
    kr = A(t, dur, 0.7, 0.82)
    got = BITS[:]; got[5] = 1
    bits_text(d, x0 + w / 16, 840, got, w / 8, S.TXT, kr, 40, bad=5)
    write(d, (x0 - 20, 840), "read:", 30, S.DIM, kr, "Bold", "rm")
    if kr > 0.6:
        write(d, (x0 + w / 16 + 5 * w / 8, 790), "wrong!", 30, BAD, (kr - 0.6) / 0.4, "Bold", "mm")


def s_sources(d, t, dur):
    S.chrome(d, "STEP 1 · THE PROBLEM", "Noise is everywhere", "Noise comes from magnetic fields, electric fields, neighbouring wires, and devices whose grounds don't quite agree.", t, dur)
    items = [("magnetic fields", "motors, mains, transformers", 0), ("electric fields", "wires at changing voltages", 1),
             ("crosstalk", "neighbouring signals leak", 2), ("ground differences", "two devices, two 'zeros'", 3)]
    for i, (a, b, kind) in enumerate(items):
        kk = A(t, dur, 0.05 + i * 0.18, 0.2 + i * 0.18)
        x = 130 + i * 425
        sketch_box(d, (x, 270, x + 390, 820), [NZ, HI, CB, CA][i], kk)
        write(d, (x + 195, 320), a, 34, S.TXT, kk, "Bold", "mm")
        write(d, (x + 195, 365), b, 24, S.DIM, (kk - 0.3) / 0.7, "Regular", "mm")
        cx, cy = x + 195, 580
        ki = (kk - 0.3) / 0.7
        if kind == 0:
            chalk(d, [(cx, cy - 150), (cx, cy + 150)], S.LINE, ki, 8)
            for j in range(3):
                r = 50 + j * 40
                S.circle(d, (cx, cy), r, None, mix(S.BG, NZ, 0.5 + 0.5 * math.sin(t * 4 - j)), 3, ki)
            write(d, (cx, cy + 190), "changing current", 24, S.DIM, ki, "Regular", "mm")
        elif kind == 1:
            chalk(d, [(cx - 140, cy - 100), (cx + 140, cy - 100)], HI, ki, 8)
            chalk(d, [(cx - 140, cy + 110), (cx + 140, cy + 110)], CA, ki, 6)
            for j in range(5):
                xx = cx - 120 + j * 60
                chalk_arrow(d, (xx, cy - 80), (xx, cy + 80), mix(S.BG, HI, 0.5 + 0.5 * math.sin(t * 5 + j)), ki, 3)
            write(d, (cx, cy + 190), "voltage swings nearby", 24, S.DIM, ki, "Regular", "mm")
        elif kind == 2:
            for j, yy in enumerate((cy - 60, cy + 60)):
                pts = []
                for q in range(61):
                    u = q / 60
                    if j == 0: v = 1 if (u * 4 + t * 0.5) % 1 < 0.5 else -1; amp = 40
                    else:
                        ph = (u * 4 + t * 0.5) % 0.5
                        v = math.exp(-ph * 40) * (1 if (u * 4 + t * 0.5) % 1 < 0.5 else -1); amp = 30
                    pts.append((cx - 150 + 300 * u, yy - amp * v))
                chalk(d, pts, CB if j == 0 else NZ, ki, 4)
            write(d, (cx, cy + 190), "blips on the neighbour", 24, S.DIM, ki, "Regular", "mm")
        else:
            for sg, lab in ((-1, "0 V"), (1, "0.3 V?")):
                bx = (cx + sg * 95 - 60, cy - 70, cx + sg * 95 + 60, cy + 30)
                sketch_box(d, bx, S.LINE, ki, 10, 3)
                chalk(d, [(cx + sg * 95, cy + 30), (cx + sg * 95, cy + 110)], S.LINE, ki, 3)
                for q in range(3):
                    chalk(d, [(cx + sg * 95 - 30 + q * 10, cy + 110 + q * 12), (cx + sg * 95 + 30 - q * 10, cy + 110 + q * 12)], S.LINE, ki, 3)
                write(d, (cx + sg * 95, cy - 20), lab, 26, S.TXT if sg < 0 else NZ, ki, "Bold", "mm")
            write(d, (cx, cy + 190), "example offset", 24, S.DIM, ki, "Regular", "mm")


# ======================================================================= step 2: myth 1, parallel
LANES = 8
LANE_SPEED = [1.0, 0.97, 1.02, 0.95, 1.01, 0.99, 0.94, 1.03]


def lanes(d, x0, x1, y0, gap, k, st=S):
    for i in range(LANES):
        chalk(d, [(x0, y0 + i * gap), (x1, y0 + i * gap)], mix(st.BG, st.LINE, 0.7), k, 4, st)


def s_m1_claim(d, t, dur):
    S.chrome(d, "STEP 2 · MYTH 1", "More wires, more speed?", "Myth 1: send 8 bits side by side on 8 wires and you go 8 times faster. Old printer and drive cables did this.", t, dur)
    k = A(t, dur, 0.03, 0.2)
    x0, x1, y0, gap = 260, 1300, 300, 62
    lanes(d, x0, x1, y0, gap, k)
    kb = A(t, dur, 0.2, 0.3)
    byte = [1, 0, 1, 1, 0, 0, 1, 0]
    if kb > 0.01:
        for rep in range(3):
            x = x0 + ((t * 220 + rep * 350) % (x1 - x0))
            for i in range(LANES):
                write(d, (x, y0 + i * gap), str(byte[i]), 36, HI, kb, "Bold", "mm", mono=True)
    write(d, (x0 - 30, y0 + 3.5 * gap), "8 wires", 30, S.DIM, k, "Bold", "rm")
    kr = A(t, dur, 0.4, 0.55)
    sketch_box(d, (1400, 290, 1800, 520), HI, kr)
    write(d, (1600, 350), "a whole byte", 36, S.TXT, kr, "Bold", "mm")
    write(d, (1600, 400), "at once", 36, S.TXT, kr, "Bold", "mm")
    write(d, (1600, 470), "8 times faster?", 36, HI, A(t, dur, 0.5, 0.6), "Bold", "mm")
    kc = A(t, dur, 0.6, 0.75)
    # a flat ribbon cable sketch
    for i in range(14):
        chalk(d, [(1420 + i * 26, 600), (1420 + i * 26, 800)], mix(S.BG, S.LINE, 0.5 + 0.3 * (i % 2)), kc, 10)
    write(d, (1600, 840), "old ribbon / printer cables", 26, S.DIM, kc, "Regular", "mm")


def s_m1_skew(d, t, dur):
    S.chrome(d, "STEP 2 · MYTH 1", "The bits drift apart", f"No two wires are alike. At 1 Gbit/s a bit lasts 1 ns, about {BIT_CM:.0f} cm of cable. A few cm extra smears the byte.", t, dur)
    k = A(t, dur, 0.03, 0.18)
    x0, x1, y0, gap = 200, 1060, 300, 62
    lanes(d, x0, x1, y0, gap, k)
    chalk(d, [(x1, y0 - 40), (x1, y0 + 7 * gap + 40)], HI, k, 4)
    write(d, (x1 - 10, y0 + 7 * gap + 75), "receiver samples here", 26, HI, k, "Bold", "rm")
    u = A(t, dur, 0.15, 0.55)
    byte = [1, 0, 1, 1, 0, 0, 1, 0]
    for i in range(LANES):
        x = min(x0 + (x1 - x0) * u * LANE_SPEED[i], x1 + 40)
        if u > 0.01:
            write(d, (x, y0 + i * gap), str(byte[i]), 36, BAD if LANE_SPEED[i] < 0.97 else S.TXT, 1.0, "Bold", "mm", mono=True)
    if u >= 1:
        write(d, (x1 - 60, y0 - 60), "late!", 28, BAD, A(t, dur, 0.55, 0.62), "Bold", "mm")
    kr = A(t, dur, 0.45, 0.6)
    sketch_box(d, (1180, 260, 1800, 820), S.LINE, kr)
    rows = [("1 Gbit/s", "1 bit = 1 ns", S.TXT), ("signal speed in cable", f"about {V_CM_NS:.0f} cm per ns (typical)", S.TXT),
            ("so 1 bit", f"= about {BIT_CM:.0f} cm of cable", HI), (f"{EXTRA_CM:.0f} cm longer wire", f"= {SKEW_BITS:.2f} of a bit late", BAD)]
    for i, (a, b, col) in enumerate(rows):
        kk = A(t, dur, 0.5 + i * 0.08, 0.6 + i * 0.08)
        write(d, (1220, 320 + i * 125), a, 32, col, kk, "Bold", "lm")
        write(d, (1220, 365 + i * 125), b, 30, S.DIM if col == S.TXT else col, kk, "Regular", "lm")
    write(d, (630, 860), "skew (exaggerated)", 26, S.DIM, A(t, dur, 0.4, 0.5), "Regular", "mm")


def s_m1_cross(d, t, dur):
    S.chrome(d, "STEP 2 · MYTH 1", "Wires talk to each other", "Every edge on one wire leaks a blip into its neighbour. Some ribbon cables added a ground wire between signals.", t, dur)
    k = A(t, dur, 0.03, 0.2)
    x0, w = 160, 900
    write(d, (x0, 290), "wire switching", 30, CB, k, "Bold", "lm")
    P = 0.25
    plot(d, x0, 400, w, 55, lambda u: 1 if (u % P) < P / 2 else -1, CB, k, 5, n=600)
    kn = A(t, dur, 0.25, 0.45)
    write(d, (x0, 520), "its neighbour (should be quiet)", 30, NZ, kn, "Bold", "lm")
    def blip(u):
        ph = u % (P / 2)
        sgn = 1 if (u % P) < P / 2 else -1
        return sgn * math.exp(-ph * 90) * 0.9
    plot(d, x0, 640, w, 55, blip, NZ, kn, 4, n=600)
    write(d, (x0 + w / 2, 760), "a blip at every edge", 28, S.DIM, A(t, dur, 0.4, 0.5), "Regular", "mm")
    kr = A(t, dur, 0.55, 0.7)
    sketch_box(d, (1180, 260, 1800, 820), S.LINE, kr)
    write(d, (1490, 310), "one fix: ground wires", 32, S.TXT, kr, "Bold", "mm")
    write(d, (1490, 355), "between the signals", 32, S.TXT, kr, "Bold", "mm")
    for i in range(16):
        col = HI if i % 2 == 0 else S.DIM
        chalk(d, [(1250 + i * 34, 430), (1250 + i * 34, 700)], col, (kr - 0.3) / 0.7, 9)
    write(d, (1340, 740), "signal", 26, HI, A(t, dur, 0.7, 0.8), "Bold", "mm")
    write(d, (1640, 740), "ground", 26, S.DIM, A(t, dur, 0.7, 0.8), "Bold", "mm")
    write(d, (1490, 785), "twice the wires", 26, S.DIM, A(t, dur, 0.75, 0.85), "Regular", "mm")


def s_m1_verdict(d, t, dur):
    S.chrome(d, "MYTH 1", "More wires side by side = faster?", "False. Fast links send bits one after another on a pair of wires, and recover the timing from the data itself.", t, dur)
    verdict(d, (W // 2, 330), "FALSE", BAD, A(t, dur, 0.04, 0.16), 100)
    k = A(t, dur, 0.25, 0.4)
    sketch_box(d, (160, 470, 900, 840), OK, k)
    write(d, (530, 520), "fast links today: serial", 34, OK, k, "Bold", "mm")
    twisted(d, 220, 840, 610, 18, 6, (k - 0.2) / 0.8, phase=-t * 3)
    for i, s_ in enumerate(["USB", "SATA (drives)", "PCI Express", "Ethernet"]):
        write(d, (250 + (i % 2) * 330, 700 + (i // 2) * 60), s_, 32, S.TXT, A(t, dur, 0.35 + i * 0.05, 0.45 + i * 0.05), "Bold", "lm")
    k2 = A(t, dur, 0.55, 0.7)
    sketch_box(d, (1020, 470, 1760, 840), HI, k2)
    write(d, (1390, 530), "timing comes from", 34, S.TXT, k2, "Bold", "mm")
    write(d, (1390, 575), "the data itself", 34, S.TXT, k2, "Bold", "mm")
    write(d, (1390, 680), "need more speed?", 32, HI, A(t, dur, 0.68, 0.78), "Bold", "mm")
    write(d, (1390, 725), "add pairs, each its own lane", 30, S.TXT, A(t, dur, 0.72, 0.82), "Regular", "mm")


# ======================================================================= step 3: the pair
def s_pair(d, t, dur):
    S.chrome(d, "STEP 3 · THE PAIR", "Two wires, opposite copies", "A differential pair: one wire carries the signal, the other an upside-down copy. The receiver looks only at the difference.", t, dur)
    k = A(t, dur, 0.03, 0.25)
    x0, w = 200, 1100
    sg = lambda u: 1 if bit(u) else -1
    write(d, (x0 - 20, 380), "A", 40, CA, k, "Bold", "rm")
    plot(d, x0, 380, w, 70, lambda u: sg(u), CA, k, 5, n=500)
    kb = A(t, dur, 0.2, 0.42)
    write(d, (x0 - 20, 620), "B", 40, CB, kb, "Bold", "rm")
    plot(d, x0, 620, w, 70, lambda u: -sg(u), CB, kb, 5, n=500)
    write(d, (x0 + w / 2, 500), "B = A upside down", 30, S.DIM, A(t, dur, 0.35, 0.45), "Regular", "mm")
    kr = A(t, dur, 0.5, 0.65)
    chalk(d, [(x0 + w, 380), (1440, 380), (1440, 455), (1490, 455)], CA, kr, 4)
    chalk(d, [(x0 + w, 620), (1440, 620), (1440, 545), (1490, 545)], CB, kr, 4)
    receiver(d, (1560, 500), 1.15, kr)
    ko = A(t, dur, 0.65, 0.8)
    chalk_arrow(d, (1655, 500), (1780, 500), DF, ko, 5)
    write(d, (1560, 330), "only the difference", 30, DF, ko, "Bold", "mm")
    write(d, (1560, 290), "it reads", 30, DF, ko, "Bold", "mm")


def s_subtract(d, t, dur):
    S.chrome(d, "STEP 3 · THE PAIR", "Noise cancels by subtraction", "Noise hits both wires almost equally. Subtract one from the other: the noise cancels and the signal survives.", t, dur)
    k = A(t, dur, 0.03, 0.2)
    x0, w = 170, 1000
    sg = lambda u: 1 if bit(u) else -1
    kn = A(t, dur, 0.15, 0.35)
    nz = lambda u: noise(u) * 1.0 * kn
    sketch_box(d, (110, 250, 1230, 600), S.LINE, k)
    write(d, (140, 285), "on the wires", 28, S.DIM, k, "Bold", "lm")
    plot(d, x0, 370, w, 40, lambda u: sg(u) + nz(u), CA, k, 4, n=500)
    plot(d, x0, 520, w, 40, lambda u: -sg(u) + nz(u), CB, k, 4, n=500)
    zap(d, (x0 + 0.69 * w + 70, 265), (x0 + 0.69 * w + 20, 300), NZ, kn, 4, amp=8)
    write(d, (x0 + 0.69 * w + 85, 275), "noise on both", 26, NZ, kn, "Bold", "lm")
    kd = A(t, dur, 0.4, 0.55)
    sketch_box(d, (110, 630, 1230, 860), DF, kd)
    write(d, (140, 665), "A - B", 30, DF, kd, "Bold", "lm")
    plot(d, x0, 770, w, 55, lambda u: 2 * sg(u) / 2, DF, kd, 5, n=500)
    kc = A(t, dur, 0.55, 0.7)
    sketch_box(d, (1290, 250, 1820, 860), HI, kc)
    write(d, (1555, 295), "worked example", 32, HI, kc, "Bold", "mm")
    rows = [(f"A = +{VA:.1f} V", CA), (f"B = {VB:.1f} V", CB), (f"A - B = {DIFF0:.1f} V", DF), ("", S.TXT),
            (f"noise: +{VN:.1f} V on both", NZ), (f"A = {VA + VN:.1f} V,  B = {VB + VN:.1f} V", S.TXT), (f"A - B = {DIFF1:.1f} V", DF)]
    for i, (s_, col) in enumerate(rows):
        kk = A(t, dur, 0.6 + i * 0.035, 0.66 + i * 0.035)
        write(d, (1555, 370 + i * 62), s_, 32 if i not in (2, 6) else 38, col, kk, "Bold", "mm")
    S.pill(d, (1555, 820), "example values", 22, S.DIM, A(t, dur, 0.85, 0.9))


def s_bonus(d, t, dur):
    S.chrome(d, "STEP 3 · THE PAIR", "Free bonuses", "Small voltage swings are enough, the pair radiates less, and a difference in ground voltage cancels too.", t, dur)
    items = [("small swings", "a few hundred mV in fast USB", HI), ("less radiated noise", "opposite currents: fields cancel", CA),
             ("ground offsets cancel", "they hit both wires equally", DF)]
    for i, (a, b, col) in enumerate(items):
        kk = A(t, dur, 0.05 + i * 0.25, 0.2 + i * 0.25)
        x = 130 + i * 565
        sketch_box(d, (x, 270, x + 530, 840), col, kk)
        write(d, (x + 265, 320), a, 36, col, kk, "Bold", "mm")
        write(d, (x + 265, 370), b, 26, S.DIM, (kk - 0.3) / 0.7, "Regular", "mm")
        cx, cy = x + 265, 600
        ki = (kk - 0.3) / 0.7
        if i == 0:
            plot(d, cx - 200, cy, 400, 150, lambda u: 1 if (u * 3) % 1 < 0.5 else -1, S.DIM, ki, 3, n=300)
            plot(d, cx - 200, cy, 400, 40, lambda u: 1 if (u * 3) % 1 < 0.5 else -1, HI, ki, 5, n=300)
            write(d, (cx, cy + 190), "smaller swing: quicker, less power", 24, S.TXT, ki, "Regular", "mm")
        elif i == 1:
            chalk(d, [(cx - 200, cy - 40), (cx + 200, cy - 40)], CA, ki, 8)
            chalk(d, [(cx - 200, cy + 40), (cx + 200, cy + 40)], CB, ki, 8)
            chalk_arrow(d, (cx - 80, cy - 75), (cx + 80, cy - 75), CA, ki, 4)
            chalk_arrow(d, (cx + 80, cy + 75), (cx - 80, cy + 75), CB, ki, 4)
            for j in range(3):
                S.circle(d, (cx, cy), 120 + j * 20, None, mix(S.BG, S.DIM, 0.35 - 0.1 * j), 2, ki)
            write(d, (cx, cy + 190), "equal and opposite currents", 24, S.TXT, ki, "Regular", "mm")
        else:
            off = 0.5 + 0.5 * math.sin(t * 2)
            plot(d, cx - 200, cy - 60 - 50 * off, 400, 30, lambda u: 1 if (u * 3) % 1 < 0.5 else -1, CA, ki, 4, n=300)
            plot(d, cx - 200, cy + 10 - 50 * off, 400, 30, lambda u: -1 if (u * 3) % 1 < 0.5 else 1, CB, ki, 4, n=300)
            write(d, (cx, cy + 120), "both shift together...", 24, S.TXT, ki, "Regular", "mm")
            write(d, (cx, cy + 160), "the difference doesn't", 24, DF, ki, "Bold", "mm")


def s_matched(d, t, dur):
    S.chrome(d, "STEP 3 · THE PAIR", "It must be a matched pair", "It only works if both wires get the same noise. So pairs are kept tight together and matched in length.", t, dur)
    k = A(t, dur, 0.03, 0.2)
    # noise source at top-left, two cases
    motor_icon(d, (250, 520), 50, k)
    flick = 0.5 + 0.5 * math.sin(t * 12)
    for j in range(3):
        S.circle(d, (250, 520), 80 + j * 45, None, mix(S.BG, NZ, 0.3 + 0.4 * flick), 2, k)
    kg = A(t, dur, 0.15, 0.3)
    write(d, (480, 300), "tight together", 30, OK, kg, "Bold", "lm")
    straight_pair(d, 480, 1040, 370, 24, kg, width=7)
    write(d, (1060, 370), "same noise: cancels", 28, OK, kg, "Bold", "lm")
    tick(d, (1430, 365), 18, OK, A(t, dur, 0.28, 0.35))
    kb = A(t, dur, 0.35, 0.5)
    write(d, (480, 470), "spread apart", 30, BAD, kb, "Bold", "lm")
    chalk(d, [(480, 520), (1040, 520)], CA, kb, 7)
    chalk(d, [(480, 680), (1040, 680)], CB, kb, 7)
    write(d, (1060, 600), "different noise: leaks through", 28, BAD, kb, "Bold", "lm")
    cross(d, (1520, 600), 18, BAD, A(t, dur, 0.48, 0.55))
    # circuit board tracks with a length-matching wiggle
    kp = A(t, dur, 0.6, 0.75)
    sketch_box(d, (160, 740, 1760, 870), OK, kp, 12, 3, fill=mix(S.BG, OK, 0.12))
    write(d, (200, 805), "on a circuit board:", 28, S.TXT, kp, "Bold", "lm")
    ya, yb = 780, 830
    pa = [(560, ya), (1500, ya)]
    pb = [(560, yb), (900, yb)]
    for i in range(5):
        x = 900 + i * 60
        pb += [(x, yb), (x + 15, yb + 22), (x + 45, yb + 22), (x + 60, yb)]
    pb += [(1200, yb), (1500, yb)]
    chalk(d, pa, COPPER, (kp - 0.3) / 0.7, 5)
    chalk(d, pb, COPPER, (kp - 0.3) / 0.7, 5)
    write(d, (1530, 805), "lengths matched", 26, HI, A(t, dur, 0.75, 0.85), "Bold", "lm")


def s_echo(d, t, dur):
    S.chrome(d, "STEP 3 · THE PAIR", "No echoes allowed", "Fast edges echo off a mismatched end. So cables are built to a set impedance: about 90 ohms for USB, 100 for Ethernet.", t, dur)
    k = A(t, dur, 0.03, 0.2)
    x0, x1 = 200, 1300
    u = ((t - 0.15 * dur) / (0.35 * dur))
    for row, (y, matched) in enumerate(((380, False), (680, True))):
        kk = A(t, dur, 0.05 + row * 0.1, 0.2 + row * 0.1)
        write(d, (x0, y - 110), "end not matched" if not matched else "end matched", 32, BAD if not matched else OK, kk, "Bold", "lm")
        straight_pair(d, x0, x1, y, 60, kk, width=6)
        if matched:
            chalk(d, [(x1, y - 30), (x1 + 40, y - 30)], S.LINE, kk, 4)
            chalk(d, [(x1, y + 30), (x1 + 40, y + 30)], S.LINE, kk, 4)
            resistor(d, (x1 + 40, y - 30), (x1 + 40, y + 30), HI, kk)
            write(d, (x1 + 70, y), "matching resistance", 26, HI, kk, "Bold", "lm")
        else:
            write(d, (x1 + 30, y), "open end", 26, S.DIM, kk, "Bold", "lm")
        # the travelling edge (pulse) and, if unmatched, its echo
        if 0 < u:
            uu = u % 2.4
            if uu <= 1:
                px = x0 + (x1 - x0) * uu
                S.circle(d, (px, y - 60), 14, HI, None, 2, 1.0)
                chalk_arrow(d, (px - 60, y - 60), (px - 18, y - 60), HI, 1.0, 4)
            elif not matched and uu <= 1.7:
                px = x1 - (x1 - x0) * (uu - 1)
                S.circle(d, (px, y - 60), 12, BAD, None, 2, 1.0)
                chalk_arrow(d, (px + 60, y - 60), (px + 18, y - 60), BAD, 1.0, 4)
                write(d, (px, y - 100), "echo", 26, BAD, 1.0, "Bold", "mm")
            elif matched and uu <= 1.3:
                write(d, (x1 + 70, y + 50), "absorbed", 26, OK, 1.0, "Bold", "lm")
    kr = A(t, dur, 0.6, 0.75)
    sketch_box(d, (1560, 470, 1840, 590), S.LINE, kr)
    write(d, (1700, 505), "USB: ~90 ohms", 26, S.TXT, kr, "Bold", "mm")
    write(d, (1700, 555), "Ethernet: ~100", 26, S.TXT, kr, "Bold", "mm")


# ======================================================================= step 4: myth 2, twists
def s_m2_claim(d, t, dur):
    S.chrome(d, "STEP 4 · MYTH 2", "Just to keep it tidy?", "Myth 2: the wires inside a network cable are twisted together just to keep them neat.", t, dur)
    k = A(t, dur, 0.03, 0.3)
    cols = [(CA, CB), (HI, mix(S.BG, HI, 0.5)), (OK, mix(S.BG, OK, 0.5)), (COPPER, mix(S.BG, COPPER, 0.5))]
    turns = [9, 11, 13, 15]
    for i, (ca, cb) in enumerate(cols):
        twisted(d, 160, 1760, 300 + i * 95, 22, turns[i], A(t, dur, 0.03 + i * 0.08, 0.3 + i * 0.08), ca, cb, 8, phase=-t * 2)
    write(d, (W // 2, 270 + 4 * 95), "four twisted pairs", 30, S.DIM, A(t, dur, 0.35, 0.45), "Regular", "mm")
    km = A(t, dur, 0.5, 0.65)
    myth_card(d, (560, 700, 1360, 840), 2, "just to keep it neat?", km)


def s_m2_mag(d, t, dur):
    S.chrome(d, "STEP 4 · MYTH 2", "Twists cancel magnetic noise", "A changing magnetic field pushes a voltage around the loop between the wires. Each twist flips the loop, so it cancels.", t, dur)
    k = A(t, dur, 0.03, 0.2)
    pulse = 0.5 + 0.5 * math.sin(t * 3)
    for row, (y, tw) in enumerate(((420, False), (720, True))):
        kk = A(t, dur, 0.05 + row * 0.35, 0.2 + row * 0.35)
        x0, x1 = 260, 1300
        # the field region
        d.rectangle((x0 + 80, y - 75, x1 - 80, y + 75), fill=S.fade(mix(S.BG, NZ, 0.12 + 0.1 * pulse), kk))
        for j in range(10):
            S.circle(d, (x0 + 140 + j * 95, y - 100 if not tw else y - 100), 5, mix(S.BG, NZ, 0.8), None, 2, kk)
        if not tw:
            straight_pair(d, x0, x1, y, 100, kk, width=7)
            ki = A(t, dur, 0.2, 0.3)
            # one big circulating arrow
            chalk_arrow(d, (x0 + 300, y - 50), (x1 - 300, y - 50), NZ, ki, 5)
            chalk_arrow(d, (x1 - 300, y + 50), (x0 + 300, y + 50), NZ, ki, 5)
            write(d, (x1 + 40, y - 20), "untwisted:", 30, BAD, kk, "Bold", "lm")
            write(d, (x1 + 40, y + 25), "one big loop, adds up", 28, S.TXT, kk, "Regular", "lm")
        else:
            twisted(d, x0, x1, y, 50, 4, kk, width=7)
            ki = A(t, dur, 0.6, 0.72)
            seg = (x1 - x0) / 8
            for j in range(8):
                cx = x0 + seg * (j + 0.5)
                cw = j % 2 == 0
                r = 22
                pts = [(cx + r * math.cos(a), y + r * math.sin(a)) for a in np.linspace(0, 1.6 * math.pi, 14)]
                if not cw: pts = [(2 * cx - p[0], p[1]) for p in pts]
                chalk(d, pts, NZ, ki, 3)
                write(d, (cx, y + 85), "+" if cw else "-", 34, NZ, ki, "Bold", "mm")
            write(d, (x1 + 40, y - 20), "twisted:", 30, OK, kk, "Bold", "lm")
            write(d, (x1 + 40, y + 25), "+ - + - ... cancels", 28, S.TXT, kk, "Regular", "lm")
    write(d, (W // 2 - 140, 290), "changing magnetic field (dots)", 26, S.DIM, k, "Regular", "mm")


def s_m2_elec(d, t, dur):
    S.chrome(d, "STEP 4 · MYTH 2", "Twists share electric noise", "A nearby wire couples more into whichever wire is closer. Twisting swaps them, so both get the same share.", t, dur)
    k = A(t, dur, 0.03, 0.2)
    for row, (y, tw) in enumerate(((420, False), (730, True))):
        kk = A(t, dur, 0.05 + row * 0.35, 0.2 + row * 0.35)
        x0, x1 = 200, 1240
        chalk(d, [(x0, y - 120), (x1, y - 120)], NZ, kk, 8)
        write(d, (x0, y - 155), "noisy wire nearby", 26, NZ, kk, "Bold", "lm")
        if not tw:
            straight_pair(d, x0, x1, y, 70, kk, width=7)
            for j in range(9):
                xx = x0 + 60 + j * 115
                chalk_arrow(d, (xx, y - 108), (xx, y - 45), mix(S.BG, NZ, 0.7), kk, 3)
            write(d, (x1 + 50, y - 40), "untwisted:", 30, BAD, kk, "Bold", "lm")
            write(d, (x1 + 50, y + 5), "A always closer,", 28, S.TXT, kk, "Regular", "lm")
            write(d, (x1 + 50, y + 45), "A gets more noise", 28, S.TXT, kk, "Regular", "lm")
            ka = A(t, dur, 0.22, 0.32)
            bar_a, bar_b = 220, 120
            write(d, (1685, y - 20), "A", 24, CA, ka, "Bold", "rm"); write(d, (1685, y + 20), "B", 24, CB, ka, "Bold", "rm")
            write(d, (1700, y - 60), "noise picked up", 22, S.DIM, ka, "Regular", "lm")
            d.rectangle((1700, y - 30, 1700 + bar_a * ka * 0.5, y - 10), fill=mix(S.BG, CA, 0.7))
            d.rectangle((1700, y + 10, 1700 + bar_b * ka * 0.5, y + 30), fill=mix(S.BG, CB, 0.7))
        else:
            twisted(d, x0, x1, y, 35, 5, kk, width=7)
            for j in range(9):
                xx = x0 + 60 + j * 115
                chalk_arrow(d, (xx, y - 108), (xx, y - 50), mix(S.BG, NZ, 0.7), kk, 3)
            write(d, (x1 + 50, y - 40), "twisted:", 30, OK, kk, "Bold", "lm")
            write(d, (x1 + 50, y + 5), "they take turns,", 28, S.TXT, kk, "Regular", "lm")
            write(d, (x1 + 50, y + 45), "equal shares: cancels", 28, S.TXT, kk, "Regular", "lm")
            ka = A(t, dur, 0.6, 0.7)
            write(d, (1685, y + 90), "A", 24, CA, ka, "Bold", "rm"); write(d, (1685, y + 120), "B", 24, CB, ka, "Bold", "rm")
            d.rectangle((1700, y + 80, 1700 + 85 * ka, y + 100), fill=mix(S.BG, CA, 0.7))
            d.rectangle((1700, y + 110, 1700 + 85 * ka, y + 130), fill=mix(S.BG, CB, 0.7))
    S.pill(d, (1560, 290), "sketch", 22, S.DIM, A(t, dur, 0.8, 0.9))


def s_m2_verdict(d, t, dur):
    S.chrome(d, "MYTH 2", "Are the twists just for tidiness?", "False. Twists keep the noise equal on both wires. Each pair twists at its own rate, so pairs don't talk to each other.", t, dur)
    verdict(d, (W // 2, 330), "FALSE", BAD, A(t, dur, 0.04, 0.16), 100)
    k = A(t, dur, 0.25, 0.45)
    pairs = [(-70, -70, CA, CB, None), (70, -70, HI, mix(S.BG, HI, 0.5), None),
             (-70, 70, OK, mix(S.BG, OK, 0.5), None), (70, 70, COPPER, mix(S.BG, COPPER, 0.5), None)]
    xsection(d, (480, 650), 190, k, pairs, shield=False)
    write(d, (480, 870), "four pairs", 28, S.DIM, k, "Bold", "mm")
    k2 = A(t, dur, 0.5, 0.65)
    turns = [5, 6.5, 8, 9.5]
    cols = [(CA, CB), (HI, mix(S.BG, HI, 0.5)), (OK, mix(S.BG, OK, 0.5)), (COPPER, mix(S.BG, COPPER, 0.5))]
    for i, (ca, cb) in enumerate(cols):
        twisted(d, 900, 1760, 500 + i * 80, 18, turns[i], k2, ca, cb, 6)
    write(d, (1330, 840), "each pair: a different twist rate", 30, HI, A(t, dur, 0.65, 0.75), "Bold", "mm")


# ======================================================================= step 5: myth 3, errors
def s_m3_claim(d, t, dur):
    S.chrome(d, "STEP 5 · MYTH 3", "Digital means perfect?", "Myth 3: digital cables are perfect. Either they work or they don't, so no bit ever goes wrong.", t, dur)
    k = A(t, dur, 0.05, 0.25)
    myth_card(d, (360, 300, 1560, 440), 3, "digital: it works or it doesn't", k)
    kb = A(t, dur, 0.35, 0.6)
    rng = np.random.default_rng(3)
    bits = rng.integers(0, 2, 40)
    flip = 27 if A(t, dur, 0.7, 0.72) >= 1 else None
    for i, b in enumerate(bits):
        x = 220 + i * 37
        v = 1 - b if flip == i else b
        write(d, (x, 620), str(v), 36, BAD if flip == i else S.TXT, clamp(kb * 40 - i), "Bold", "mm", mono=True)
    if flip is not None:
        S.circle(d, (220 + 27 * 37, 620), 32, None, BAD, 4, A(t, dur, 0.72, 0.8))
        write(d, (220 + 27 * 37, 700), "every so often...", 30, BAD, A(t, dur, 0.75, 0.85), "Bold", "mm")


def s_m3_rate(d, t, dur):
    S.chrome(d, "STEP 5 · MYTH 3", "Rare, but not never", f"Example target: 1 wrong bit in 10 billion. At a billion bits a second, that's one about every {SEC_PER_ERR:.0f} seconds flat out.", t, dur)
    k = A(t, dur, 0.03, 0.2)
    sketch_box(d, (260, 280, 1660, 760), HI, k)
    rows = [("example error-rate target", "1 wrong bit in 10,000,000,000", S.TXT),
            ("gigabit link, running flat out", "1,000,000,000 bits a second", S.TXT),
            ("so, on average", f"about 1 wrong bit every {SEC_PER_ERR:.0f} seconds", BAD)]
    for i, (a, b, col) in enumerate(rows):
        kk = A(t, dur, 0.1 + i * 0.2, 0.25 + i * 0.2)
        write(d, (W // 2, 340 + i * 140), a, 30, S.DIM, kk, "Regular", "mm")
        write(d, (W // 2, 395 + i * 140), b, 46, col, kk, "Bold", "mm")
    S.pill(d, (W // 2, 820), "example value; real links vary", 22, S.DIM, A(t, dur, 0.75, 0.85))


def frame_bar(d, x0, y, k, crc_col=HI, bad=False, st=S):
    parts = [("header", 220, CA), ("data ...", 760, S.LINE), ("CRC-32", 220, crc_col)]
    x = x0
    for i, (lab, wpx, col) in enumerate(parts):
        kk = clamp(k * 3 - i)
        sketch_box(d, (x, y, x + wpx, y + 90), col, kk, 8, 4)
        write(d, (x + wpx / 2, y + 45), lab, 30, col if col != S.LINE else S.TXT, kk, "Bold", "mm")
        x += wpx + 10
    if bad and k >= 1:
        cross(d, (x0 + 220 + 10 + 680, y + 45), 22, BAD, 1.0)


def s_m3_crc(d, t, dur):
    S.chrome(d, "STEP 5 · MYTH 3", "A check value on every frame", "Each Ethernet frame ends with a 32-bit check value. The receiver recomputes it; if it doesn't match, the frame is dropped.", t, dur)
    k = A(t, dur, 0.03, 0.2)
    write(d, (200, 270), "sender: computes a CRC over the whole frame and adds it", 30, S.TXT, k, "Bold", "lm")
    frame_bar(d, 200, 310, A(t, dur, 0.08, 0.3))
    kr = A(t, dur, 0.35, 0.5)
    chalk_arrow(d, (W // 2, 420), (W // 2, 490), S.DIM, kr, 4)
    write(d, (200, 530), "receiver: computes it again and compares", 30, S.TXT, kr, "Bold", "lm")
    bad = A(t, dur, 0.55, 0.56) >= 1
    frame_bar(d, 200, 570, kr, crc_col=HI, bad=bad)
    km = A(t, dur, 0.6, 0.72)
    sketch_box(d, (200, 700, 900, 840), OK, km)
    tick(d, (260, 770), 22, OK, km)
    write(d, (300, 770), "match: keep it", 34, OK, km, "Bold", "lm")
    kx = A(t, dur, 0.66, 0.78)
    sketch_box(d, (980, 700, 1720, 840), BAD, kx)
    cross(d, (1040, 770), 20, BAD, kx)
    write(d, (1080, 770), "no match: drop it", 34, BAD, kx, "Bold", "lm")
    S.pill(d, (1560, 270), "catches any burst up to 32 bits", 22, HI, A(t, dur, 0.8, 0.9))


def s_m3_retry(d, t, dur):
    S.chrome(d, "STEP 5 · MYTH 3", "Then it's sent again", "Ethernet drops the bad frame and TCP resends the data. USB checks each packet and retries. Live audio may just glitch.", t, dur)
    cols = [("Ethernet + TCP", ["bad frame: dropped", "TCP notices a gap", "asks again: resent"], CA),
            ("USB", ["packet has its own CRC", "bad: no 'OK' reply", "file copies: sent again"], CB)]
    for i, (title, steps, col) in enumerate(cols):
        kk = A(t, dur, 0.05 + i * 0.3, 0.2 + i * 0.3)
        x = 140 + i * 830
        sketch_box(d, (x, 260, x + 780, 700), col, kk)
        write(d, (x + 390, 310), title, 40, col, kk, "Bold", "mm")
        for j, s_ in enumerate(steps):
            kj = A(t, dur, 0.1 + i * 0.3 + j * 0.06, 0.18 + i * 0.3 + j * 0.06)
            sketch_box(d, (x + 90, 370 + j * 105, x + 690, 450 + j * 105), S.LINE, kj)
            write(d, (x + 390, 410 + j * 105), s_, 32, S.TXT, kj, "Bold", "mm")
            if j < 2: chalk_arrow(d, (x + 390, 452 + j * 105), (x + 390, 473 + j * 105), S.DIM, kj, 3)
    kg = A(t, dur, 0.7, 0.8)
    write(d, (W // 2 - 300, 780), "live audio and video: often no resend, maybe a tiny glitch", 28, S.DIM, kg, "Regular", "mm")
    verdict(d, (1640, 785), "FALSE", BAD, A(t, dur, 0.85, 0.95), 54)


# ======================================================================= step 6: real cables
def s_usb(d, t, dur):
    S.chrome(d, "STEP 6 · REAL CABLES", "Inside a USB cable", "USB 2 has power, ground and one data pair. USB 3 keeps that pair and adds two shielded pairs, one for each direction.", t, dur)
    k = A(t, dur, 0.05, 0.25)
    write(d, (500, 270), "USB 2", 44, HI, k, "Bold", "mm")
    xsection(d, (500, 520), 190, k, [(0, 55, CA, CB, "D+  D-  (twisted)")],
             extra=[(-70, -55, BAD, "power"), (70, -55, S.DIM, "ground")])
    write(d, (500, 770), "up to 480 Mbit/s", 32, S.TXT, A(t, dur, 0.25, 0.35), "Bold", "mm")
    write(d, (500, 815), "taking turns each way", 28, S.DIM, A(t, dur, 0.3, 0.4), "Regular", "mm")
    k2 = A(t, dur, 0.45, 0.65)
    write(d, (1350, 270), "USB 3 adds", 44, HI, k2, "Bold", "mm")
    xsection(d, (1350, 520), 210, k2, [(0, 0, CA, CB, "USB 2 pair"), (-80, -100, OK, mix(S.BG, OK, 0.5), "send"),
                                         (80, 90, COPPER, mix(S.BG, COPPER, 0.5), "receive")],
             extra=[(-110, 90, BAD, None), (110, -90, S.DIM, None)])
    write(d, (1350, 790), "two more pairs: both ways at once", 30, S.TXT, A(t, dur, 0.65, 0.75), "Bold", "mm")
    S.pill(d, (W // 2 - 30, 520), "sketch", 22, S.DIM, A(t, dur, 0.8, 0.9))


def s_ethernet(d, t, dur):
    S.chrome(d, "STEP 6 · REAL CABLES", "Inside a network cable", "Gigabit Ethernet uses all four pairs at once, both ways, and subtracts out its own echo. It works over up to 100 m.", t, dur)
    k = A(t, dur, 0.03, 0.2)
    S.chip(d, 120, 360, 220, 360, "port", "A", S.LINE, k, pins=False)
    S.chip(d, 1580, 360, 220, 360, "port", "B", S.LINE, k, pins=False)
    cols = [(CA, CB), (HI, mix(S.BG, HI, 0.5)), (OK, mix(S.BG, OK, 0.5)), (COPPER, mix(S.BG, COPPER, 0.5))]
    kp = A(t, dur, 0.1, 0.3)
    for i, (ca, cb) in enumerate(cols):
        y = 400 + i * 95
        twisted(d, 420, 1500, y, 14, 10 + i * 2, kp, ca, cb, 6)
    # transformers at each end
    kt = A(t, dur, 0.3, 0.45)
    for x in (380, 1540):
        for i in range(4):
            y = 400 + i * 95
            for j in range(3):
                S.circle(d, (x - 12, y - 18 + j * 18), 9, None, COPPER, 3, kt)
                S.circle(d, (x + 12, y - 18 + j * 18), 9, None, COPPER, 3, kt)
    write(d, (380, 300), "transformer", 24, COPPER, kt, "Bold", "mm")
    write(d, (1540, 300), "transformer", 24, COPPER, kt, "Bold", "mm")
    ka = A(t, dur, 0.45, 0.6)
    if ka > 0.01:
        for i in range(4):
            y = 400 + i * 95
            u = (t * 0.35 + i * 0.2) % 1
            S.circle(d, (430 + 1060 * u, y - 32), 9, HI, None, 2, ka)
            S.circle(d, (1490 - 1060 * u, y + 32), 9, OK, None, 2, ka)
        write(d, (960, 330), "all four pairs, both directions at once", 30, S.TXT, ka, "Bold", "mm")
    ke = A(t, dur, 0.65, 0.8)
    sketch_box(d, (420, 790, 1500, 870), HI, ke)
    write(d, (960, 830), "each end subtracts its own outgoing signal: echo cancellation", 28, HI, ke, "Bold", "mm")
    write(d, (960, 260), "up to 100 m", 34, S.DIM, A(t, dur, 0.8, 0.9), "Bold", "mm")


# ======================================================================= scorecard, recap, end
def s_score(d, t, dur):
    S.chrome(d, "", "Scorecard", "More wires side by side? False. Twists just for tidiness? False. Digital never makes errors? False: it catches them.", t, dur)
    rows = [("more wires side by side = faster", "FALSE", BAD), ("the twists just keep it tidy", "FALSE", BAD),
            ("digital cables never make errors", "FALSE", BAD)]
    for i, (s_, v_, col) in enumerate(rows):
        kk = A(t, dur, 0.06 + i * 0.25, 0.2 + i * 0.25)
        y = 330 + i * 160
        sketch_box(d, (160, y - 60, 1760, y + 60), S.LINE, kk)
        write(d, (200, y), f"MYTH {i + 1}", 30, HI, kk, "Bold", "lm")
        write(d, (380, y), s_, 40, S.TXT, (kk - 0.2) / 0.8, "Bold", "lm")
        verdict(d, (1560, y), v_, col, A(t, dur, 0.16 + i * 0.25, 0.26 + i * 0.25), 44)


def s_recap(d, t, dur):
    S.chrome(d, "RECAP", "How fast cables beat noise", "Serial pairs, opposite copies, subtraction, twists to share the noise, no echoes, and a check value on every frame.", t, dur)
    rows = [("1", "bits one after another"), ("2", "a pair: signal + upside-down copy"),
            ("3", "receiver subtracts: A - B"), ("4", "twists make noise hit both"),
            ("5", "matched impedance: no echoes"), ("6", "check values catch the rest")]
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
    write(d, (W // 2, 370), "How does an infrared space", 76, S.TXT, A(t, dur, 0.08, 0.3), "Bold", "mm")
    write(d, (W // 2, 465), "telescope stay cold enough?", 76, S.TXT, A(t, dur, 0.18, 0.4), "Bold", "mm")
    ke = A(t, dur, 0.4, 0.55)
    # a generic telescope with a sunshield (sketch)
    chalk(d, [(W / 2 - 260, 790), (W / 2 + 260, 790)], S.LINE, ke, 6)
    chalk(d, [(W / 2 - 230, 765), (W / 2 + 230, 765)], S.DIM, ke, 4)
    chalk(d, [(W / 2 - 200, 740), (W / 2 + 200, 740)], S.DIM, ke, 3)
    hexa = [(W / 2 + 85 * math.cos(math.radians(30 + 60 * i)), 650 + 85 * math.sin(math.radians(30 + 60 * i))) for i in range(7)]
    if ke > 0.01: d.polygon(hexa[:6], fill=S.fade(mix(S.BG, HI, 0.25), ke))
    chalk(d, hexa, HI, ke, 5)
    chalk(d, [(W / 2, 730), (W / 2, 740)], S.LINE, ke, 6)
    write(d, (W // 2, 900), "Subscribe so you don't miss it", 40, S.DIM, A(t, dur, 0.6, 0.75), "Regular", "mm")


# ======================================================================= scenes + narration
SCENES = [
    ("01_hook", s_hook, 12), ("02_cover", s_cover, 12),
    ("03_single", s_single, 16), ("04_sources", s_sources, 16),
    ("05_m1_claim", s_m1_claim, 14), ("06_m1_skew", s_m1_skew, 16), ("07_m1_cross", s_m1_cross, 15), ("08_m1_verdict", s_m1_verdict, 15),
    ("09_pair", s_pair, 15), ("10_subtract", s_subtract, 17), ("11_bonus", s_bonus, 15), ("12_matched", s_matched, 15), ("13_echo", s_echo, 16),
    ("14_m2_claim", s_m2_claim, 13), ("15_m2_mag", s_m2_mag, 16), ("16_m2_elec", s_m2_elec, 16), ("17_m2_verdict", s_m2_verdict, 14),
    ("18_m3_claim", s_m3_claim, 12), ("19_m3_rate", s_m3_rate, 14), ("20_m3_crc", s_m3_crc, 16), ("21_m3_retry", s_m3_retry, 16),
    ("22_usb", s_usb, 15), ("23_ethernet", s_ethernet, 16),
    ("24_score", s_score, 12), ("25_recap", s_recap, 15), ("26_end", s_end, 8),
]

NARRATION = {
 "01_hook": "A gigabit network cable carries a billion bits every second, through plain copper, past mains cables, motors and chargers, all spraying electrical noise. And yet almost every bit arrives exactly right. So how does a cable shrug off all that noise?",
 "02_cover": "We'll test three myths. One: sending bits side by side, on lots of wires, is the fast way. Two: the twists inside a network cable just keep it tidy. Three: digital cables are perfect. And along the way, we'll meet the trick behind it all: subtraction.",
 "03_single": "Right. The simplest way to send data is one wire, measured against ground. A high voltage means one, a low voltage means zero, and the receiver checks each bit against a threshold. But watch what happens when a burst of noise lands on the wire. That zero gets pushed over the line, and the receiver reads a one.",
 "04_sources": "And noise is everywhere. Motors and mains wiring make changing magnetic fields. Wires at changing voltages make electric fields. Neighbouring signals leak into each other, which is called crosstalk. And two devices may not quite agree on what zero volts is.",
 "05_m1_claim": "Myth one. If one wire carries one bit at a time, surely eight wires side by side can carry a whole byte at once, eight times faster. And for years, that's what computers did. Old printer cables, and the wide, flat ribbon cables inside old computers, sent many bits in parallel.",
 "06_m1_skew": "The trouble is, no two wires are exactly alike, so the bits drift apart. That's called skew. At a billion bits a second, each bit lasts one nanosecond. In a typical cable, a signal travels about twenty centimetres in that time. So a wire just five centimetres longer delivers its bit a quarter of a bit late.",
 "07_m1_cross": "Then there's crosstalk. Every time a wire switches, it leaks a little blip into its neighbours, and with many wires switching at once, the blips pile up. Some later ribbon cables doubled the number of wires, just to put a ground wire between the signals.",
 "08_m1_verdict": "So, myth one: false. Today's fast links, like U S B, SATA for drives, P C I Express, and Ethernet, send bits one after another, on a pair of wires. The receiver works out the timing from the data itself, so there's no separate clock wire to fall out of step. Need more speed? Add more pairs, each as its own lane.",
 "09_pair": "Step three: the pair. A differential pair is two wires, side by side. When one goes up, the other goes down by the same amount: a signal, and an upside-down copy. The receiver ignores each voltage on its own. It only looks at the difference between them.",
 "10_subtract": "Now, here's the clever bit. The two wires run right next to each other, so noise hits them both almost equally. Say wire A is at plus zero point two volts, and wire B at minus zero point two. The difference is zero point four. A noise spike adds half a volt to both: now they're at zero point seven and zero point three. Subtract: still zero point four.",
 "11_bonus": "And there are bonuses. Because noise cancels, the voltage swings can be small, just a few hundred millivolts in fast U S B, which makes quick switching easier and saves power. Equal and opposite currents mean the magnetic fields mostly cancel, so the pair gives off less noise itself. And a small ground difference between devices hits both wires equally too.",
 "12_matched": "But the trick only works if both wires really get the same noise. Spread them apart, and one picks up more than the other, and the leftover gets through. So pairs are kept tight together, and matched in length. On a circuit board, you can even see little wiggles in one track, to make it exactly as long as its partner.",
 "13_echo": "One more enemy at high speed: echoes. A fast edge can bounce back off the far end of a cable, if the end doesn't match it, and garble the next bits. So the pair is built to a set impedance, about ninety ohms for U S B, and a hundred for Ethernet, and the far end is matched to it, so each edge is absorbed.",
 "14_m2_claim": "Myth two. Cut open a network cable, and you'll find eight wires, twisted together in four pairs. Surely the twisting just keeps things neat? But then why are the twists so tight, and why does each pair twist at a different rate?",
 "15_m2_mag": "First, magnetic noise. A changing magnetic field passing between the two wires pushes a voltage around the loop they form. That voltage is between the wires, so subtraction can't remove it. Now twist them. Every half twist, the wires swap sides and the loop flips over. Neighbouring loops get pushed in opposite directions, and cancel out.",
 "16_m2_elec": "Second, electric noise from a nearby wire. Without twists, one wire of the pair always sits a little closer, so it picks up more noise. With twists, they keep swapping places, so both pick up the same share. And noise that's the same on both wires is exactly what subtraction removes.",
 "17_m2_verdict": "So, myth two: false. The twists are a precise noise-fighting tool. And giving each pair its own twist rate means neighbouring pairs never line up the same way along the cable, which stops them leaking into each other.",
 "18_m3_claim": "Myth three. Digital is just ones and zeros, so a digital cable is perfect, right? Either it works, or it doesn't. But no real link is perfect. Every so often, a bit really does get flipped.",
 "19_m3_rate": "How often? Link standards set targets for the error rate. An example target is no more than one wrong bit in ten billion. That sounds tiny. But at a billion bits a second, flat out, it's still about one bad bit every ten seconds. So the link has to notice errors, and deal with them.",
 "20_m3_crc": "The answer is a check value. Before sending, the network chip runs the whole frame through a calculation called a cyclic redundancy check, and adds the thirty-two bit result to the end. The receiver does the same sum. If its answer doesn't match, the frame was damaged, and it's thrown away. It catches any burst of up to thirty-two flipped bits in a row.",
 "21_m3_retry": "And then? Ethernet just drops the bad frame. Higher up, T C P notices the missing piece, and it's sent again. U S B checks every data packet too. A damaged packet gets no O K reply, so for things like file copies, it's simply resent. Live audio and video usually can't wait, so you might hear a tiny glitch instead. Myth three: false.",
 "22_usb": "Step six: real cables. A classic U S B two cable has four wires: power, ground, and one twisted data pair, D plus and D minus. In high speed mode, that pair carries up to four hundred and eighty megabits a second, taking turns in each direction. U S B three adds two shielded pairs: one to send and one to receive, at the same time.",
 "23_ethernet": "A network cable has four twisted pairs. Gigabit Ethernet uses all four at once, sending in both directions on every pair. Each end subtracts out its own outgoing signal, a trick called echo cancellation, to hear the other side. Small transformers at each end keep the two devices' grounds apart. And it works over up to a hundred metres.",
 "24_score": "Scorecard. More wires side by side is faster? False: they drift apart and talk to each other. The twists are just for tidiness? False: they make the noise cancel. Digital cables never make errors? False: they do, rarely, and they catch them.",
 "25_recap": "Right, let's recap. Fast links send bits one after another, on pairs of wires. Each pair carries a signal and its upside-down copy, and the receiver subtracts one from the other, so shared noise cancels. Twists make sure the noise really is shared. Matched impedance stops echoes. And a check value catches the rare bit that still goes wrong.",
 "26_end": "Next episode: how does an infrared space telescope stay cold enough to see? Thanks for watching, and subscribe, so you don't miss it.",
}
OUTPUT = "fast_data_cables_ep53_narrated.mp4"


def render(name, fn, dur): S.render_to("ep53", name, fn, dur)


if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(S.preview("ep53", SCENES))
