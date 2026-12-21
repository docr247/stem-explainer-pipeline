"""Tech 101, episode 50: How does a quartz watch keep time?  (chalk style, deep-dive)

Chapters: 1 counting time (every clock counts a regular beat; small errors add up over 86,400 s a day),
2 the crystal (piezoelectricity both ways; the tuning-fork crystal in a vacuum can; how it vibrates and is
laser-trimmed; why it rings so cleanly), 3 the oscillator (amplifier + crystal loop, noise grows into a steady
wave; why 32,768 Hz; shaping into clean pulses), 4 the counter (a flip-flop halves the frequency; 15 halvings
give 1 Hz; the 15-bit counter rolls over once a second), 5 the tick (stepping motor, alternating pulses,
180-degree rotor steps, 30:1 gearing to the second hand, then 60 and 12; digital watches), 6 how accurate
(parts per million; typical ~15 s/month; temperature curve with a turnover near 25 C; digital trimming by
skipping pulses; a microamp-level current), 7 everywhere (real-time-clock crystals; 1927 and 1969).

Numbers are computed below from simple arithmetic. Typical values are labelled typical/example on screen:
~15 s a month (a common quartz spec), "several seconds a day" for a mechanical watch (example 5 s/day),
temperature coefficient -0.034 ppm/C^2 with a turnover near 25 C (typical tuning-fork crystal datasheet
values), "on the order of a microamp" average current and an example 30 mAh cell. Dates: first quartz clock
1927, first quartz wristwatches on sale 1969. No brands, logos or real products: generic sketches only.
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
QZ = S.ACCENT                          # quartz / the crystal: chalk blue
SIG = S.EXTRA                          # electrical signals: lilac
METAL = (225, 200, 120)                # electrodes and metal parts: pale gold chalk
QFILL = mix(S.BG, S.ACCENT, 0.22)
DARK = mix(S.BG, (0, 0, 0), 0.18)

# ---- numbers (computed; shown on screen and quoted in the narration)
F = 32768                              # Hz, = 2**15
STAGES = 15
assert 2 ** STAGES == F
DAY = 86400
ERR_1E4 = DAY / 10000                  # 1 part in 10,000 -> 8.64 s a day
PPM_DAY = DAY * 1e-6                   # 0.0864 s a day per ppm
PPM_MONTH = 30 * DAY * 1e-6            # 2.59 s a month per ppm
QUARTZ_S_MONTH = 15                    # typical quartz watch spec, seconds a month
QUARTZ_PPM = QUARTZ_S_MONTH / PPM_MONTH        # about 5.8 ppm
MECH_S_DAY = 5                         # example mechanical watch, seconds a day
MECH_PPM = MECH_S_DAY / PPM_DAY                # about 58 ppm
TC, T0 = -0.034, 25.0                  # ppm per C^2, turnover temperature (typical datasheet values)
def drift_ppm(T): return TC * (T - T0) ** 2
T_COLD = 5
COLD_PPM = drift_ppm(T_COLD)           # about -13.6 ppm
COLD_S_DAY = COLD_PPM * PPM_DAY        # about -1.2 s a day
BATT_MAH, I_UA = 30, 1.0               # example cell and example average current
BATT_YEARS = BATT_MAH * 1000 / I_UA / 24 / 365   # about 3.4 years


# ======================================================================= drawing helpers
def arc(d, c, r, a0, a1, col, k, width=4, st=S):
    pts = [(c[0] + r * math.cos(math.radians(a)), c[1] - r * math.sin(math.radians(a))) for a in np.linspace(a0, a1, 24)]
    chalk(d, pts, col, k, width, st)


def fork(d, cx, cy, s, k, bend=0.0, col=None, st=S, electrodes=True, width=4):
    """The quartz tuning-fork crystal, tines up. bend: -1..1, tine tips move apart (+) or together (-)."""
    if k <= 0.01: return
    col = col or QZ
    root, tip = cy + 40 * s, cy - 150 * s
    base = [(cx - 62 * s, root), (cx + 62 * s, root), (cx + 62 * s, cy + 150 * s), (cx - 62 * s, cy + 150 * s)]
    d.polygon(base, fill=st.fade(QFILL, clamp(k * 1.5)))
    for sg in (-1, 1):
        xin, xout = cx + sg * 20 * s, cx + sg * 62 * s
        n = 12
        inner, outer = [], []
        for i in range(n + 1):
            u = i / n
            y = root + (tip - root) * u
            dx = sg * bend * 16 * s * u * u
            inner.append((xin + dx, y)); outer.append((xout + dx, y))
        poly = inner + outer[::-1]
        d.polygon(poly, fill=st.fade(QFILL, clamp(k * 1.5)))
        chalk(d, outer + [inner[-1]] + inner[::-1], col, k, width, st)
        if electrodes:
            ep = [((a[0] + b[0]) / 2, a[1]) for a, b in zip(inner[1:-1], outer[1:-1])]
            chalk(d, ep, METAL, k, max(2, int(5 * s)), st)
    chalk(d, [(cx - 20 * s, root), (cx - 62 * s, root), (cx - 62 * s, cy + 150 * s), (cx + 62 * s, cy + 150 * s),
              (cx + 62 * s, root), (cx + 20 * s, root)], col, k, width, st)
    arc(d, (cx, root), 20 * s, 0, 180, col, k, width, st)


def can(d, cx, cy, s, k, st=S, open_k=0.0):
    """The tiny sealed metal can a watch crystal lives in (lying on its side), with two leads."""
    if k <= 0.01: return
    x0, x1, y0, y1 = cx - 160 * s, cx + 160 * s, cy - 55 * s, cy + 55 * s
    sketch_box(d, (x0, y0, x1, y1), st.LINE, k, int(50 * s), 4, fill=mix(st.BG, st.LINE, 0.2), st=st)
    for dy in (-22, 22):
        chalk(d, [(x0, cy + dy * s), (x0 - 140 * s, cy + dy * s)], METAL, k, 4, st)


def watch(d, c, r, k, sec=0.0, mins=10, hrs=10, st=S, col=None):
    """A generic analogue watch face. sec in seconds (0..60)."""
    if k <= 0.01: return
    col = col or st.LINE
    x, y = c
    st.circle(d, c, r * 1.12, mix(st.BG, st.LINE, 0.12), col, 6, k)
    st.circle(d, c, r, st.PANEL, col, 3, k)
    for i in range(12):
        a = math.radians(90 - i * 30)
        r0 = r * (0.8 if i % 3 == 0 else 0.87)
        chalk(d, [(x + r0 * math.cos(a), y - r0 * math.sin(a)), (x + r * 0.95 * math.cos(a), y - r * 0.95 * math.sin(a))],
              st.TXT, k, 5 if i % 3 == 0 else 3, st)
    def hand(frac, L, w, cc):
        a = math.radians(90 - frac * 360)
        chalk(d, [(x, y), (x + L * math.cos(a), y - L * math.sin(a))], cc, k, w, st)
    hand((hrs % 12 + mins / 60) / 12, r * 0.5, 9, st.TXT)
    hand(mins / 60, r * 0.75, 6, st.TXT)
    hand(sec / 60, r * 0.85, 3, BAD)
    st.circle(d, c, 9, BAD, None, 2, k)


def tick_sec(t, start=0.0):
    """Second hand that jumps once a second with a tiny settle (like a quartz watch)."""
    tt = max(0.0, t - start)
    return math.floor(tt) + ease(clamp((tt % 1) / 0.08))


def square(d, x0, ym, w, amp, period, col, k, width=4, phase=0.0, st=S):
    """A square wave, high for the first half of each period. phase in pixels."""
    if k <= 0.01: return
    pts = []
    x = -((phase) % period)
    while x < w:
        for a, b, lvl in ((x, x + period / 2, 1), (x + period / 2, x + period, -1)):
            a2, b2 = max(0, a), min(w, b)
            if b2 > a2:
                pts += [(x0 + a2, ym - amp * lvl), (x0 + b2, ym - amp * lvl)]
        x += period
    chalk(d, pts, col, k, width, st)


def gear(d, c, r, n, ang, col, k, width=4, st=S, fill=True):
    if k <= 0.01: return
    pts = []
    for i in range(n * 4):
        a = ang + i * 2 * math.pi / (n * 4)
        rr = r if (i % 4) in (0, 1) else r * 0.86
        pts.append((c[0] + rr * math.cos(a), c[1] - rr * math.sin(a)))
    pts.append(pts[0])
    if fill: d.polygon(pts, fill=st.fade(mix(st.BG, st.LINE, 0.15), clamp(k * 1.5)))
    chalk(d, pts, col, k, width, st)
    st.circle(d, c, max(6, r * 0.12), None, col, 3, k)


SEG = {"0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd", "4": "fgbc", "5": "afgcd", "6": "afgedc",
       "7": "abc", "8": "abcdefg", "9": "abcdfg"}


def seg7(d, x, y, ch, s, col, k, st=S):
    """A seven-segment digit, top-left at (x, y), 60s wide, 110s tall."""
    if k <= 0.01: return
    w, h = 60 * s, 110 * s
    P = {"a": [(x, y), (x + w, y)], "b": [(x + w, y), (x + w, y + h / 2)], "c": [(x + w, y + h / 2), (x + w, y + h)],
         "d": [(x, y + h), (x + w, y + h)], "e": [(x, y + h / 2), (x, y + h)], "f": [(x, y), (x, y + h / 2)],
         "g": [(x, y + h / 2), (x + w, y + h / 2)]}
    for sname, pts in P.items():
        on = sname in SEG.get(ch, "")
        chalk(d, pts, col if on else mix(st.BG, st.LINE, 0.18), k, int(9 * s) if on else 3, st)


def motor(d, cx, cy, s, k, ang, cur=0, st=S):
    """A sketch of a watch stepping motor: a coil on an iron stator, a two-pole magnet rotor in the gap."""
    if k <= 0.01: return
    iron = mix(st.BG, st.LINE, 0.5)
    # stator: a ring with a gap round the rotor, and a long arm carrying the coil
    st.circle(d, (cx, cy), 120 * s, None, iron, 18, k)
    chalk(d, [(cx - 120 * s, cy), (cx - 120 * s, cy + 220 * s), (cx + 120 * s, cy + 220 * s), (cx + 120 * s, cy)], iron, k, 18, st)
    # coil
    bx = (cx - 90 * s, cy + 180 * s, cx + 90 * s, cy + 260 * s)
    d.rounded_rectangle(bx, 12, fill=st.fade(mix(st.BG, METAL, 0.35), k))
    for i in range(10):
        xx = bx[0] + 12 * s + i * 17 * s
        chalk(d, [(xx, bx[1]), (xx + 8 * s, bx[3])], METAL, k, 3, st)
    if cur:
        col = HI if cur > 0 else SIG
        write(d, (cx, cy + 310 * s), "pulse +" if cur > 0 else "pulse -", int(30 * s), col, k, "Bold", "mm", st=st)
        for sg in (-1, 1):
            chalk_arrow(d, (cx + sg * 150 * s, cy + 200 * s), (cx + sg * 150 * s, cy + 40 * s) if cur * sg > 0 else
                        (cx + sg * 150 * s, cy + 200 * s), col, k, 4, st)
    # rotor: N/S halves
    r = 70 * s
    a = math.degrees(ang)
    box = [cx - r, cy - r, cx + r, cy + r]
    d.pieslice(box, -a - 90, -a + 90, fill=st.fade(mix(st.BG, BAD, 0.6), k))
    d.pieslice(box, -a + 90, -a + 270, fill=st.fade(mix(st.BG, QZ, 0.6), k))
    st.circle(d, (cx, cy), r, None, st.TXT, 4, k)
    for lab, off in (("N", 0), ("S", math.pi)):
        aa = ang + off
        write(d, (cx + r * 0.55 * math.cos(aa), cy - r * 0.55 * math.sin(aa)), lab, int(34 * s), st.TXT, k, "Bold", "mm", st=st)


def rotor_angle(t, start=0.0):
    """Half a turn per second, snapping quickly after each pulse."""
    tt = max(0.0, t - start)
    return math.pi * (math.floor(tt) + ease(clamp((tt % 1) / 0.18)))


# ======================================================================= hook + cover
def s_hook(d, t, dur):
    S.chrome(d, "", "", "A quartz watch isn't really timing seconds. It's counting vibrations: 32,768 of them for every tick.", t, dur)
    k = A(t, dur, 0.02, 0.18)
    watch(d, (520, 540), 250, k, sec=tick_sec(t, 0.5), mins=10, hrs=10)
    kz = A(t, dur, 0.25, 0.42)
    chalk(d, [(640, 470), (1120, 330)], S.DIM, kz, 2)
    chalk(d, [(640, 610), (1120, 800)], S.DIM, kz, 2)
    sketch_box(d, (1120, 260, 1800, 860), HI, kz)
    fork(d, 1460, 520, 1.0, A(t, dur, 0.3, 0.45), bend=math.sin(t * 9) * 0.9)
    for sg in (-1, 1):
        for j in range(3):
            arc(d, (1460 + sg * 100, 420), 30 + j * 22, 90 - sg * 90 - 35, 90 - sg * 90 + 35, QZ, A(t, dur, 0.4, 0.5) * (0.5 + 0.5 * math.sin(t * 9 + j)), 3)
    write(d, (1460, 760), "32,768 vibrations", 44, HI, A(t, dur, 0.5, 0.62), "Bold", "mm")
    write(d, (1460, 815), "for every tick", 38, S.TXT, A(t, dur, 0.58, 0.7), "Bold", "mm")
    S.pill(d, (520, 880 - 30), "generic sketch", 22, S.DIM, A(t, dur, 0.75, 0.85))


def s_cover(d, t, dur):
    S.chrome(d, "", "What we'll cover", "Six steps: counting time, the crystal, the oscillator, the counter, the tick, and how accurate it is.", t, dur)
    stops = [("1", "counting time", "every clock counts"), ("2", "the crystal", "quartz that bends"),
             ("3", "the oscillator", "a loop that rings"), ("4", "the counter", "halve it 15 times"),
             ("5", "the tick", "a tiny motor"), ("6", "how accurate?", "heat, trimming, power")]
    for i, (n, a, b) in enumerate(stops):
        kk = A(t, dur, 0.06 + i * 0.11, 0.2 + i * 0.11)
        col, row = i % 3, i // 3
        x, y = 150 + col * 560, 270 + row * 290
        sketch_box(d, (x, y, x + 500, y + 240), [S.LINE, QZ, SIG, HI, OK, S.LINE][i], kk)
        write(d, (x + 60, y + 70), n, 60, HI, (kk - 0.2) / 0.8, "Bold", "mm")
        write(d, (x + 110, y + 70), a, 42, S.TXT, (kk - 0.3) / 0.7, "Bold", "lm")
        write(d, (x + 250, y + 165), b, 32, S.DIM, (kk - 0.5) / 0.5, "Regular", "mm")


# ======================================================================= step 1: counting time
def s_regular(d, t, dur):
    S.chrome(d, "STEP 1 · COUNTING TIME", "Every clock counts something", "A pendulum, a balance wheel, a quartz crystal: each repeats a motion at a steady rate, and the clock counts it.", t, dur)
    items = [("pendulum", "about 1 swing a second", S.LINE), ("balance wheel", "a few swings a second", S.LINE),
             ("quartz crystal", "32,768 a second", HI)]
    for i, (lab, rate, col) in enumerate(items):
        kk = A(t, dur, 0.05 + i * 0.25, 0.2 + i * 0.25)
        x0 = 140 + i * 560
        cx = x0 + 260
        sketch_box(d, (x0, 260, x0 + 520, 820), col, kk)
        write(d, (cx, 310), lab, 40, S.TXT, kk, "Bold", "mm")
        if i == 0:
            a = 0.35 * math.sin(t * math.pi)       # one swing per second
            p = (cx + 300 * math.sin(a), 380 + 300 * math.cos(a))
            chalk(d, [(cx - 60, 370), (cx + 60, 370)], S.LINE, kk, 6)
            chalk(d, [(cx, 370), p], S.TXT, kk, 4)
            S.circle(d, p, 38, mix(S.BG, METAL, 0.5), METAL, 4, kk)
        elif i == 1:
            ang = 1.6 * math.sin(t * 2 * math.pi * 1.5)
            c = (cx, 540)
            S.circle(d, c, 120, None, METAL, 8, kk)
            for j in range(4):
                aa = ang + j * math.pi / 2
                chalk(d, [c, (c[0] + 118 * math.cos(aa), c[1] - 118 * math.sin(aa))], METAL, kk, 4)
            pts = []
            for u in np.linspace(0, 1, 60):
                rr = 15 + 70 * u
                aa = ang * 0.3 + u * 5 * math.pi
                pts.append((c[0] + rr * math.cos(aa), c[1] - rr * math.sin(aa)))
            chalk(d, pts, S.DIM, kk, 2)
        else:
            fork(d, cx, 540, 1.0, kk, bend=math.sin(t * 11) * 0.9)
        write(d, (cx, 770), rate, 32, col if i == 2 else S.DIM, (kk - 0.4) / 0.6, "Bold", "mm")


def s_beat(d, t, dur):
    S.chrome(d, "STEP 1 · COUNTING TIME", "Tiny errors add up", f"A day is 86,400 seconds. A beat just 1 part in 10,000 off would make you about {ERR_1E4:.1f} seconds wrong every day.", t, dur)
    k = A(t, dur, 0.03, 0.2)
    write(d, (160, 300), "a perfect beat", 34, OK, k, "Bold", "lm")
    for i in range(14):
        x = 160 + i * 115
        chalk(d, [(x, 340), (x, 410)], OK, (k * 14 - i), 5)
    kb = A(t, dur, 0.2, 0.38)
    write(d, (160, 480), "a beat that's slightly slow", 34, BAD, kb, "Bold", "lm")
    for i in range(14):
        x = 160 + i * 115 * 1.04
        chalk(d, [(x, 520), (x, 590)], BAD, (kb * 14 - i), 5)
        chalk(d, [(160 + i * 115, 600), (160 + i * 115, 610)], mix(S.BG, OK, 0.6), (kb * 14 - i), 3)
    write(d, (W // 2, 655), "the gap grows with every beat (exaggerated)", 28, S.DIM, A(t, dur, 0.35, 0.45), "Regular", "mm")
    kc = A(t, dur, 0.5, 0.65)
    sketch_box(d, (360, 700, 1560, 860), HI, kc)
    write(d, (W // 2, 745), "1 part in 10,000  x  86,400 seconds a day", 36, S.TXT, kc, "Bold", "mm")
    write(d, (W // 2, 815), f"= about {ERR_1E4:.1f} seconds wrong per day", 40, HI, A(t, dur, 0.62, 0.75), "Bold", "mm")


# ======================================================================= step 2: the crystal
def s_piezo(d, t, dur):
    S.chrome(d, "STEP 2 · THE CRYSTAL", "Quartz is piezoelectric", "Squeeze quartz and electric charge appears on its faces. Put a voltage across it and it bends. It works both ways.", t, dur)
    k = A(t, dur, 0.03, 0.18)
    # left: squeeze -> voltage
    sketch_box(d, (120, 250, 920, 830), S.LINE, k)
    write(d, (520, 295), "squeeze it...", 38, S.TXT, k, "Bold", "mm")
    sq = 0.5 + 0.5 * math.sin(t * 2.5)
    ks = A(t, dur, 0.1, 0.3)
    h = 200 - 30 * sq * ks
    bx = (420, 560 - h / 2, 620, 560 + h / 2)
    d.rectangle(bx, fill=S.fade(QFILL, ks))
    chalk(d, [(bx[0], bx[1]), (bx[2], bx[1]), (bx[2], bx[3]), (bx[0], bx[3]), (bx[0], bx[1])], QZ, ks, 4)
    chalk_arrow(d, (520, bx[1] - 110), (520, bx[1] - 10), S.TXT, ks, 6)
    chalk_arrow(d, (520, bx[3] + 110), (520, bx[3] + 10), S.TXT, ks, 6)
    kc = A(t, dur, 0.25, 0.4) * sq
    for j in range(4):
        write(d, (445 + j * 50, bx[1] + 28), "+", 34, HI, kc, "Bold", "mm")
        write(d, (445 + j * 50, bx[3] - 28), "-", 40, SIG, kc, "Bold", "mm")
    write(d, (780, 560), "a voltage", 34, HI, A(t, dur, 0.3, 0.42), "Bold", "mm")
    write(d, (780, 600), "appears", 34, HI, A(t, dur, 0.3, 0.42), "Bold", "mm")
    # right: voltage -> bends
    kr = A(t, dur, 0.45, 0.6)
    sketch_box(d, (1000, 250, 1800, 830), S.LINE, kr)
    write(d, (1400, 295), "...or push charge in", 38, S.TXT, kr, "Bold", "mm")
    v = math.sin(t * 2.5) * kr
    pts_top, pts_bot = [], []
    for u in np.linspace(0, 1, 30):
        x = 1180 + 440 * u
        yb = 60 * v * (u ** 2)
        pts_top.append((x, 520 - yb)); pts_bot.append((x, 600 - yb))
    d.polygon(pts_top + pts_bot[::-1], fill=S.fade(QFILL, kr))
    chalk(d, pts_top + pts_bot[::-1] + [pts_top[0]], QZ, kr, 4)
    chalk(d, [(1160, 470), (1160, 650)], S.LINE, kr, 10)
    chalk(d, [(1250, 505), (1550, 505 - 40 * v)], METAL, kr, 4)
    chalk(d, [(1250, 615), (1550, 615 - 40 * v)], METAL, kr, 4)
    write(d, (1400, 720), "it bends" if v >= 0 else "it bends back", 38, QZ, A(t, dur, 0.55, 0.65), "Bold", "mm")
    write(d, (1400, 780), "+  /  -  voltage flips", 30, S.DIM, A(t, dur, 0.6, 0.7), "Regular", "mm")


def s_fork(d, t, dur):
    S.chrome(d, "STEP 2 · THE CRYSTAL", "A tiny quartz tuning fork", "Inside is a tuning fork cut from quartz, a few millimetres long, with metal electrodes, sealed in a can with the air removed.", t, dur)
    k = A(t, dur, 0.03, 0.2)
    can(d, 430, 420, 1.3, k)
    write(d, (430, 560), "the metal can", 34, S.TXT, k, "Bold", "mm")
    write(d, (430, 605), "(a few millimetres long, typical)", 28, S.DIM, A(t, dur, 0.1, 0.25), "Regular", "mm")
    kz = A(t, dur, 0.25, 0.4)
    chalk(d, [(640, 380), (1060, 300)], S.DIM, kz, 2)
    chalk(d, [(640, 460), (1060, 840)], S.DIM, kz, 2)
    sketch_box(d, (1060, 250, 1820, 860), QZ, kz)
    kf = A(t, dur, 0.3, 0.45)
    fork(d, 1300, 560, 1.4, kf)
    ke = A(t, dur, 0.5, 0.62)
    write(d, (1500, 330), "quartz", 36, QZ, ke, "Bold", "lm")
    chalk_arrow(d, (1495, 335), (1395, 370), QZ, ke, 3)
    write(d, (1500, 470), "metal electrodes", 34, METAL, A(t, dur, 0.55, 0.65), "Bold", "lm")
    chalk_arrow(d, (1495, 475), (1360, 480), METAL, A(t, dur, 0.55, 0.65), 3)
    write(d, (1500, 640), "vacuum inside:", 34, HI, A(t, dur, 0.6, 0.7), "Bold", "lm")
    write(d, (1500, 685), "air would damp", 30, S.TXT, A(t, dur, 0.62, 0.72), "Regular", "lm")
    write(d, (1500, 725), "the vibration", 30, S.TXT, A(t, dur, 0.64, 0.74), "Regular", "lm")
    write(d, (430, 760), "made in batches, like chips", 30, S.DIM, A(t, dur, 0.7, 0.8), "Regular", "mm")


def s_vibrate(d, t, dur):
    S.chrome(d, "STEP 2 · THE CRYSTAL", "The tines swing in and out", "Alternating voltage makes the tines swing in and out. Their length and width set the pitch, then a laser trims each one.", t, dur)
    k = A(t, dur, 0.03, 0.18)
    b = math.sin(t * 8)
    fork(d, 480, 560, 1.6, k, bend=b)
    for sg in (-1, 1):
        chalk_arrow(d, (480 + sg * 150, 330), (480 + sg * (150 + 50 * b), 330), HI, A(t, dur, 0.1, 0.2), 4)
    write(d, (480, 840 - 10), "32,768 times a second (slowed down here)", 28, S.DIM, A(t, dur, 0.15, 0.28), "Regular", "mm")
    kr = A(t, dur, 0.35, 0.5)
    sketch_box(d, (900, 260, 1820, 520), S.LINE, kr)
    write(d, (940, 310), "what sets the pitch", 36, HI, kr, "Bold", "lm")
    write(d, (940, 380), "longer tines  ->  lower frequency", 32, S.TXT, (kr - 0.3) / 0.7, "Bold", "lm")
    write(d, (940, 440), "wider tines  ->  higher frequency", 32, S.TXT, (kr - 0.4) / 0.6, "Bold", "lm")
    kl = A(t, dur, 0.6, 0.75)
    sketch_box(d, (900, 560, 1820, 830), METAL, kl)
    write(d, (940, 610), "factory trimming", 36, METAL, kl, "Bold", "lm")
    write(d, (940, 680), "a laser removes a little metal", 32, S.TXT, (kl - 0.3) / 0.7, "Bold", "lm")
    write(d, (940, 735), "from the tips: lighter tips ring higher", 32, S.TXT, (kl - 0.4) / 0.6, "Bold", "lm")
    if kl > 0.8 and (t * 3) % 1 < 0.5:
        S.circle(d, (480 - 70 * 1.6, 560 - 145 * 1.6), 12, HI, None, 2, 1.0)


def s_ring(d, t, dur):
    S.chrome(d, "STEP 2 · THE CRYSTAL", "It rings very cleanly", "Tap it and quartz keeps ringing for a long time. It only responds strongly in a very narrow band around its own frequency.", t, dur)
    k = A(t, dur, 0.03, 0.2)
    sketch_box(d, (120, 260, 920, 820), S.LINE, k)
    write(d, (520, 300), "tap it, and listen", 34, S.TXT, k, "Bold", "mm")
    write(d, (160, 420), "a metal ruler", 28, S.DIM, k, "Bold", "lm")
    wave(d, 160, 500, 720, 60, 14, 0, BAD, A(t, dur, 0.1, 0.3), 3, f=lambda u: math.exp(-6 * u) * math.sin(2 * math.pi * 14 * u))
    write(d, (160, 620), "quartz", 28, QZ, A(t, dur, 0.25, 0.35), "Bold", "lm")
    wave(d, 160, 700, 720, 60, 14, 0, QZ, A(t, dur, 0.28, 0.48), 3, f=lambda u: math.exp(-0.25 * u) * math.sin(2 * math.pi * 14 * u))
    write(d, (520, 790), "keeps going and going", 28, QZ, A(t, dur, 0.4, 0.5), "Regular", "mm")
    kr = A(t, dur, 0.5, 0.65)
    sketch_box(d, (1000, 260, 1800, 820), S.LINE, kr)
    write(d, (1400, 300), "how strongly it responds", 34, S.TXT, kr, "Bold", "mm")
    x0, x1, yb = 1060, 1740, 720
    chalk(d, [(x0, yb), (x1, yb)], S.DIM, kr, 3)
    chalk(d, [(x0, yb), (x0, 360)], S.DIM, kr, 3)
    pts = [(x0 + (x1 - x0) * u, yb - 330 / (1 + ((u - 0.5) / 0.012) ** 2)) for u in np.linspace(0, 1, 300)]
    chalk(d, pts, QZ, A(t, dur, 0.55, 0.75), 4)
    write(d, ((x0 + x1) / 2, 760), "32,768 Hz", 30, HI, A(t, dur, 0.7, 0.8), "Bold", "mm")
    write(d, (x1, 760), "frequency", 24, S.DIM, kr, "Regular", "rm")
    S.pill(d, (1640, 400), "sketch, not to scale", 20, S.DIM, A(t, dur, 0.75, 0.85))


# ======================================================================= step 3: the oscillator
def s_loop(d, t, dur):
    S.chrome(d, "STEP 3 · THE OSCILLATOR", "A loop that rings by itself", "An amplifier feeds the crystal, and the crystal feeds the amplifier. Random noise grows into one steady frequency.", t, dur)
    k = A(t, dur, 0.03, 0.2)
    # amplifier triangle (an inverter) and the crystal in its feedback path
    ax, ay = 560, 420
    tri = [(ax - 90, ay - 70), (ax - 90, ay + 70), (ax + 60, ay), (ax - 90, ay - 70)]
    chalk(d, tri, SIG, k, 5)
    S.circle(d, (ax + 72, ay), 12, None, SIG, 4, k)
    write(d, (ax - 15, ay + 120), "amplifier", 30, SIG, k, "Bold", "mm")
    chalk(d, [(ax - 90, ay), (260, ay), (260, 640), (420, 640)], S.LINE, k, 4)
    chalk(d, [(ax + 84, ay), (860, ay), (860, 640), (700, 640)], S.LINE, k, 4)
    # crystal symbol
    kq = A(t, dur, 0.1, 0.25)
    d.rectangle((530, 600, 590, 680), fill=S.fade(QFILL, kq))
    chalk(d, [(530, 600), (590, 600), (590, 680), (530, 680), (530, 600)], QZ, kq, 4)
    chalk(d, [(505, 590), (505, 690)], S.LINE, kq, 5); chalk(d, [(615, 590), (615, 690)], S.LINE, kq, 5)
    chalk(d, [(420, 640), (505, 640)], S.LINE, kq, 4); chalk(d, [(615, 640), (700, 640)], S.LINE, kq, 4)
    write(d, (560, 730), "crystal", 30, QZ, kq, "Bold", "mm")
    for x in (330, 790):
        chalk(d, [(x, 640), (x, 700)], S.LINE, kq, 3)
        chalk(d, [(x - 30, 700), (x + 30, 700)], S.LINE, kq, 5); chalk(d, [(x - 30, 720), (x + 30, 720)], S.LINE, kq, 5)
        chalk(d, [(x, 720), (x, 760)], S.LINE, kq, 3)
    write(d, (560, 800), "plus two small capacitors", 26, S.DIM, kq, "Regular", "mm")
    # moving dots round the loop
    if kq > 0.9:
        loop = [(260, ay), (260, 640), (505, 640), (615, 640), (860, 640), (860, ay), (ax + 84, ay), (ax - 90, ay), (260, ay)]
        L = sum(math.dist(loop[i], loop[i + 1]) for i in range(len(loop) - 1))
        for j in range(5):
            s_ = (t * 260 + j * L / 5) % L
            for i in range(len(loop) - 1):
                seg = math.dist(loop[i], loop[i + 1])
                if s_ <= seg:
                    S.circle(d, lerp(loop[i], loop[i + 1], s_ / seg), 8, HI, None, 2, 1.0); break
                s_ -= seg
    # right: the wave building up from noise
    kw = A(t, dur, 0.35, 0.5)
    sketch_box(d, (1000, 260, 1820, 820), S.LINE, kw)
    write(d, (1410, 300), "switch on...", 34, S.TXT, kw, "Bold", "mm")
    rng = np.random.default_rng(5)
    noise = rng.normal(0, 1, 401)
    grow_k = A(t, dur, 0.45, 0.85)
    def f(u):
        env = clamp((u - 0.15) / 0.6) ** 2
        i = int(u * 400)
        return 0.25 * noise[i] * (1 - env) + env * math.sin(2 * math.pi * 16 * u)
    wave(d, 1040, 560, 740, 150, 16, 0, SIG, grow_k, 3, f=f)
    write(d, (1100, 760), "noise", 30, S.DIM, A(t, dur, 0.5, 0.6), "Bold", "lm")
    write(d, (1740, 760), "one steady frequency", 30, HI, A(t, dur, 0.72, 0.8), "Bold", "rm")


def s_why(d, t, dur):
    S.chrome(d, "STEP 3 · THE OSCILLATOR", "Why 32,768?", "It's 2 to the power 15, it's above human hearing, it needs little power, and the fork stays tiny.", t, dur)
    rows = [("2 to the power 15", "halve it 15 times: exactly 1 per second", HI),
            ("above our hearing", "we hear up to about 20,000 Hz", QZ),
            ("low power", "chip power grows with frequency", OK),
            ("small", "a tuning fork rings low in a tiny size", SIG)]
    for i, (a, b, col) in enumerate(rows):
        kk = A(t, dur, 0.05 + i * 0.2, 0.18 + i * 0.2)
        cx, row = i % 2, i // 2
        x, y = 140 + cx * 840, 270 + row * 290
        sketch_box(d, (x, y, x + 800, y + 250), col, kk)
        write(d, (x + 400, y + 80), a, 50, col, (kk - 0.2) / 0.8, "Bold", "mm")
        write(d, (x + 400, y + 170), b, 32, S.TXT, (kk - 0.4) / 0.6, "Regular", "mm")


def s_shape(d, t, dur):
    S.chrome(d, "STEP 3 · THE OSCILLATOR", "From a wave to clean pulses", "The chip squares the smooth wave up into clean on-off pulses: 32,768 of them every second, ready to count.", t, dur)
    k = A(t, dur, 0.03, 0.2)
    write(d, (160, 330), "from the crystal", 32, S.DIM, k, "Bold", "lm")
    wave(d, 160, 450, 600, 90, 4, -t * 4, SIG, k, 4)
    kb = A(t, dur, 0.25, 0.4)
    sketch_box(d, (820, 380, 1100, 520), HI, kb)
    write(d, (960, 430), "squaring", 34, HI, kb, "Bold", "mm")
    write(d, (960, 475), "circuit", 34, HI, kb, "Bold", "mm")
    chalk_arrow(d, (770, 450), (815, 450), S.LINE, kb, 4)
    chalk_arrow(d, (1105, 450), (1150, 450), S.LINE, kb, 4)
    ks = A(t, dur, 0.4, 0.55)
    write(d, (1160, 330), "to the counter", 32, S.DIM, ks, "Bold", "lm")
    square(d, 1160, 450, 600, 80, 150, HI, ks, 4, phase=t * 4 / (2 * math.pi) * 150)
    kc = A(t, dur, 0.6, 0.75)
    sketch_box(d, (460, 620, 1460, 820), S.LINE, kc)
    write(d, (W // 2, 680), "each pulse = 1/32,768 of a second", 40, S.TXT, kc, "Bold", "mm")
    write(d, (W // 2, 760), "about 30 microseconds", 36, HI, A(t, dur, 0.7, 0.82), "Bold", "mm")


# ======================================================================= step 4: the counter
def s_ff(d, t, dur):
    S.chrome(d, "STEP 4 · THE COUNTER", "A flip-flop halves it", "A flip-flop flips its output on every rising edge. Two pulses in, one pulse out: half the frequency.", t, dur)
    k = A(t, dur, 0.03, 0.2)
    sketch_box(d, (160, 470, 420, 660), HI, k)
    write(d, (290, 530), "flip-flop", 36, HI, k, "Bold", "mm")
    write(d, (290, 600), "÷ 2", 50, S.TXT, k, "Bold", "mm")
    P = 160
    x0, wv = 600, 1160
    kw = A(t, dur, 0.15, 0.6)
    write(d, (x0 - 20, 400), "in", 32, S.DIM, kw, "Bold", "rm")
    square(d, x0, 400, wv, 50, P, SIG, kw, 4)
    write(d, (x0 - 20, 680), "out", 32, S.DIM, kw, "Bold", "rm")
    # output toggles on every rising edge of the input (rising edges at x = 0, P, 2P, ...)
    pts, lvl = [], 1
    n = int(wv / P) + 1
    for i in range(n):
        a, b = i * P, min(wv, (i + 1) * P)
        pts += [(x0 + a, 680 - 50 * lvl), (x0 + b, 680 - 50 * lvl)]
        lvl = -lvl
    chalk(d, pts, HI, A(t, dur, 0.3, 0.75), 4)
    ke = A(t, dur, 0.4, 0.55)
    for i in range(n):
        chalk(d, [(x0 + i * P, 330), (x0 + i * P, 760)], mix(S.BG, S.DIM, 0.5), ke, 2)
    chalk_arrow(d, (425, 565), (560, 520), S.LINE, k, 3)
    write(d, (W // 2 + 200, 820), "every rising edge flips the output", 30, S.DIM, A(t, dur, 0.6, 0.7), "Regular", "mm")


CHAIN = [F // 2 ** (i + 1) for i in range(STAGES)]


def s_chain(d, t, dur):
    S.chrome(d, "STEP 4 · THE COUNTER", "Halve it 15 times", "Chain 15 flip-flops: 32,768, 16,384, 8,192... down to exactly 1 pulse a second.", t, dur)
    k = A(t, dur, 0.02, 0.12)
    write(d, (150, 300), "32,768 Hz in", 34, SIG, k, "Bold", "lm")
    chalk_arrow(d, (150, 330), (150, 395), SIG, k, 4)
    for i, f in enumerate(CHAIN):
        kk = A(t, dur, 0.08 + i * 0.045, 0.14 + i * 0.045)
        row, col = i // 8, i % 8
        x = 100 + col * 215
        y = 410 + row * 230
        last = i == STAGES - 1
        sketch_box(d, (x, y, x + 180, y + 110), HI if last else S.LINE, kk)
        write(d, (x + 90, y + 55), "÷2", 40, HI if last else S.TXT, kk, "Bold", "mm")
        write(d, (x + 90, y + 145), f"{f:,}", 32 if not last else 40, HI if last else S.DIM, (kk - 0.4) / 0.6, "Bold", "mm")
        if col < 7 and not last:
            chalk_arrow(d, (x + 182, y + 55), (x + 213, y + 55), S.LINE, kk, 3)
    kr = A(t, dur, 0.4, 0.45)
    chalk(d, [(1785, 520), (1830, 520), (1830, 600), (60, 600), (60, 695), (98, 695)], S.LINE, kr, 3)
    write(d, (100 + 6 * 215 + 90, 820), "1 per second!", 36, HI, A(t, dur, 0.78, 0.9), "Bold", "mm")


def s_bits(d, t, dur):
    S.chrome(d, "STEP 4 · THE COUNTER", "A counter that rolls over", "Together the 15 flip-flops count 0 to 32,767 in binary. Each roll-over back to zero is one second.", t, dur)
    k = A(t, dur, 0.03, 0.15)
    u = A(t, dur, 0.2, 0.8)
    val = (32758 + int(u * 14)) % 32768
    rolled = 32758 + int(u * 14) >= 32768
    bits = format(val, "015b")
    for i, ch in enumerate(bits):
        x = 190 + i * 104
        on = ch == "1"
        sketch_box(d, (x, 330, x + 90, 450), HI if on else S.LINE, k, fill=mix(S.BG, HI, 0.25) if on else None)
        write(d, (x + 45, 390), ch, 54, HI if on else S.DIM, k, "Bold", "mm", mono=True)
    write(d, (190, 490), "flip-flop 15 ...", 24, S.DIM, k, "Regular", "lm")
    write(d, (190 + 15 * 104 - 14, 490), "... flip-flop 1", 24, S.DIM, k, "Regular", "rm")
    write(d, (W // 2, 590), f"count: {val:,}", 56, S.TXT, k, "Bold", "mm")
    write(d, (W // 2, 660), "(slowed down enormously)", 26, S.DIM, k, "Regular", "mm")
    if rolled:
        kt = clamp((u - (10 / 14)) * 6)
        sketch_box(d, (660, 720, 1260, 850), OK, kt)
        write(d, (W // 2, 785), "back to 0: TICK", 52, OK, kt, "Bold", "mm")


# ======================================================================= step 5: the tick
def s_motor(d, t, dur):
    S.chrome(d, "STEP 5 · THE TICK", "A tiny stepping motor", "Once a second the chip sends a short pulse through a coil. The magnet rotor flips half a turn. Next pulse: opposite way.", t, dur)
    k = A(t, dur, 0.03, 0.2)
    st = 0.25 * dur
    ang = rotor_angle(t, st) + math.pi / 2
    tt = t - st
    cur = 0
    if tt > 0 and (tt % 1) < 0.25: cur = 1 if int(tt) % 2 == 0 else -1
    motor(d, 560, 440, 1.25, k, ang, cur)
    write(d, (560, 830), "coil", 30, METAL, A(t, dur, 0.1, 0.2), "Bold", "mm")
    write(d, (300, 290), "magnet rotor", 30, S.TXT, A(t, dur, 0.1, 0.2), "Bold", "mm")
    chalk_arrow(d, (360, 310), (470, 380), S.TXT, A(t, dur, 0.12, 0.22), 3)
    # pulse train: alternating polarity, one per second
    kp = A(t, dur, 0.3, 0.45)
    sketch_box(d, (1000, 270, 1820, 700), S.LINE, kp)
    write(d, (1410, 310), "pulses to the coil", 32, S.TXT, kp, "Bold", "mm")
    x0, yb = 1050, 500
    chalk(d, [(x0, yb), (1780, yb)], S.DIM, kp, 2)
    for i in range(6):
        x = x0 + 40 + i * 120
        sg = 1 if i % 2 == 0 else -1
        col = HI if sg > 0 else SIG
        chalk(d, [(x, yb), (x, yb - sg * 110), (x + 18, yb - sg * 110), (x + 18, yb)], col, (kp * 6 - i), 4)
    for i in range(6):
        write(d, (x0 + 49 + i * 120, 650), f"{i}s", 26, S.DIM, kp, "Regular", "mm")
    write(d, (1410, 760), "each pulse a few milliseconds (typical)", 28, S.DIM, A(t, dur, 0.55, 0.65), "Regular", "mm")
    write(d, (1410, 820), "the rest of the time: nothing", 30, HI, A(t, dur, 0.65, 0.75), "Bold", "mm")


def s_gears(d, t, dur):
    S.chrome(d, "STEP 5 · THE TICK", "Gears do the rest", "Half a turn a second is geared down 30 to 1 for the second hand. Then 60 to 1 for minutes, and 12 to 1 for hours.", t, dur)
    k = A(t, dur, 0.03, 0.2)
    r_ang = rotor_angle(t, 0.2 * dur)
    gear(d, (250, 520), 50, 8, r_ang, S.TXT, k)
    write(d, (250, 640), "rotor", 30, S.TXT, k, "Bold", "mm")
    write(d, (250, 680), "1/2 turn a second", 26, S.DIM, k, "Regular", "mm")
    stages = [("÷ 30", "second hand", "1 turn a minute", (640, 520), 140, BAD, r_ang / 30),
              ("÷ 60", "minute hand", "1 turn an hour", (1060, 520), 140, S.TXT, r_ang / 1800),
              ("÷ 12", "hour hand", "1 turn in 12 hours", (1480, 520), 140, S.TXT, r_ang / 21600)]
    for i, (rat, lab, sub, c, r, col, ang) in enumerate(stages):
        kk = A(t, dur, 0.2 + i * 0.2, 0.35 + i * 0.2)
        gear(d, c, r * 0.8, 24, -ang, S.LINE, kk)
        a = math.pi / 2 - ang
        chalk(d, [c, (c[0] + r * 0.7 * math.cos(a), c[1] - r * 0.7 * math.sin(a))], col, kk, 6)
        write(d, (c[0], 330), rat, 48, HI, kk, "Bold", "mm")
        write(d, (c[0], 680), lab, 34, S.TXT, kk, "Bold", "mm")
        write(d, (c[0], 725), sub, 26, S.DIM, kk, "Regular", "mm")
        prev = (250, 520) if i == 0 else stages[i - 1][3]
        chalk_arrow(d, (prev[0] + 70 + (0 if i == 0 else 60), 330), (c[0] - 70, 330), S.DIM, kk, 3)
    S.pill(d, (W // 2, 820), "sketch: real gear trains use several smaller steps", 22, S.DIM, A(t, dur, 0.85, 0.92))


def s_digital(d, t, dur):
    S.chrome(d, "STEP 5 · THE TICK", "Digital watches count on", "A digital watch uses the same crystal and counter. More counters track seconds, minutes, hours and the date, and drive the display.", t, dur)
    k = A(t, dur, 0.03, 0.2)
    sketch_box(d, (260, 330, 1100, 720), S.LINE, k, 60, 6)
    sketch_box(d, (320, 390, 1040, 660), QZ, k, 20, 3, fill=mix(S.BG, QZ, 0.12))
    secs = int(max(0.0, t - 0.2 * dur)) + 7
    txt = f"10{secs // 60 + 9:02d}"
    for i, ch in enumerate(txt):
        x = 380 + i * 150 + (40 if i >= 2 else 0)
        seg7(d, x, 440, ch, 1.4, S.TXT, A(t, dur, 0.1 + i * 0.05, 0.2 + i * 0.05))
    if (t % 1) < 0.5:
        S.circle(d, (680, 490), 9, S.TXT, None, 2, k); S.circle(d, (680, 570), 9, S.TXT, None, 2, k)
    write(d, (680, 770), f"seconds: {secs % 60:02d}", 34, S.DIM, k, "Bold", "mm")
    kc = A(t, dur, 0.4, 0.55)
    chain = [("1 Hz", HI), ("÷ 60  seconds", S.TXT), ("÷ 60  minutes", S.TXT), ("÷ 24  hours", S.TXT), ("days, dates", S.TXT)]
    for i, (s_, col) in enumerate(chain):
        kk = A(t, dur, 0.4 + i * 0.08, 0.5 + i * 0.08)
        y = 300 + i * 110
        sketch_box(d, (1240, y, 1720, y + 80), col, kk)
        write(d, (1480, y + 40), s_, 34, col, kk, "Bold", "mm")
        if i < 4: chalk_arrow(d, (1480, y + 82), (1480, y + 108), S.DIM, kk, 3)


# ======================================================================= step 6: how accurate
def s_ppm(d, t, dur):
    S.chrome(d, "STEP 6 · HOW ACCURATE?", "Parts per million", f"A typical quartz watch keeps within about {QUARTZ_S_MONTH} seconds a month: about {QUARTZ_PPM:.0f} parts per million. Many mechanical watches drift several seconds a day.", t, dur)
    k = A(t, dur, 0.03, 0.2)
    sketch_box(d, (140, 260, 900, 520), S.LINE, k)
    write(d, (520, 310), "1 part per million (ppm)", 36, HI, k, "Bold", "mm")
    write(d, (520, 390), f"= {PPM_DAY * 1000:.1f} milliseconds a day", 32, S.TXT, (k - 0.3) / 0.7, "Bold", "mm")
    write(d, (520, 450), f"= about {PPM_MONTH:.1f} seconds a month", 32, S.TXT, (k - 0.4) / 0.6, "Bold", "mm")
    rows = [("typical quartz watch", f"about {QUARTZ_S_MONTH} s a month", f"about {QUARTZ_PPM:.0f} ppm", OK, QUARTZ_PPM),
            ("mechanical watch (example)", f"{MECH_S_DAY} s a day", f"about {MECH_PPM:.0f} ppm", BAD, MECH_PPM)]
    for i, (lab, a, b, col, ppm) in enumerate(rows):
        kk = A(t, dur, 0.35 + i * 0.2, 0.5 + i * 0.2)
        y = 290 + i * 230
        write(d, (1000, y), lab, 34, col, kk, "Bold", "lm")
        write(d, (1000, y + 50), f"{a}  =  {b}", 32, S.TXT, kk, "Regular", "lm")
        bw = 760 * ppm / MECH_PPM
        d.rectangle((1000, y + 95, 1000 + bw * kk, y + 135), fill=mix(S.BG, col, 0.6))
    S.pill(d, (520, 600), "typical and example values", 22, S.DIM, A(t, dur, 0.75, 0.85))
    write(d, (520, 700), "error bar: shorter is better", 28, S.DIM, A(t, dur, 0.75, 0.85), "Regular", "mm")


def s_temp(d, t, dur):
    S.chrome(d, "STEP 6 · HOW ACCURATE?", "Temperature matters", f"A watch crystal runs fastest near {T0:.0f}°C and slower when hotter or colder. On a wrist it stays close to that sweet spot.", t, dur)
    k = A(t, dur, 0.03, 0.2)
    x0, x1, y0, y1 = 220, 1180, 300, 800
    Tmin, Tmax = -10, 60
    pmin = drift_ppm(Tmin)
    def P(T, p): return (x0 + (x1 - x0) * (T - Tmin) / (Tmax - Tmin), y0 + (y1 - y0) * (0 - p) / (0 - pmin) * 0.95 + 20)
    chalk(d, [(x0, y0), (x0, y1), (x1, y1)], S.DIM, k, 3)
    chalk(d, [P(Tmin, 0), P(Tmax, 0)], mix(S.BG, S.DIM, 0.6), k, 2)
    for T in (0, 25, 50):
        write(d, (P(T, 0)[0], y1 + 30), f"{T}°C", 26, S.DIM, k, "Regular", "mm")
    write(d, (x0 - 20, P(Tmin, 0)[1]), "0", 26, S.DIM, k, "Regular", "rm")
    write(d, (x0 + 20, y0 - 20), "speed error (ppm)", 26, S.DIM, k, "Regular", "lm")
    pts = [P(T, drift_ppm(T)) for T in np.linspace(Tmin, Tmax, 80)]
    chalk(d, pts, QZ, A(t, dur, 0.15, 0.45), 5)
    kw = A(t, dur, 0.45, 0.6)
    a, b = P(28, 0), P(34, 0)
    d.rectangle((P(27, 0)[0], y0 + 10, P(34, 0)[0], y1), fill=S.fade(mix(S.BG, OK, 0.25), kw))
    write(d, (P(30.5, 0)[0], y1 - 30), "on a wrist", 28, OK, kw, "Bold", "mm")
    kc = A(t, dur, 0.6, 0.75)
    pc = P(T_COLD, COLD_PPM)
    S.circle(d, pc, 12, BAD, None, 2, kc)
    write(d, (pc[0] + 30, pc[1] + 10), f"{T_COLD}°C: {COLD_PPM:.0f} ppm", 28, BAD, kc, "Bold", "lm")
    sketch_box(d, (1260, 330, 1820, 720), S.LINE, A(t, dur, 0.5, 0.65))
    write(d, (1540, 380), "left in the cold", 34, S.TXT, A(t, dur, 0.55, 0.65), "Bold", "mm")
    write(d, (1540, 450), f"at {T_COLD}°C, about", 32, S.DIM, kc, "Regular", "mm")
    write(d, (1540, 530), f"{abs(COLD_S_DAY):.1f} s a day slow", 48, BAD, kc, "Bold", "mm")
    write(d, (1540, 610), f"curve: {TC} ppm per °C²", 26, S.DIM, kc, "Regular", "mm")
    S.pill(d, (1540, 780), "typical datasheet values", 22, S.DIM, A(t, dur, 0.75, 0.85))


def s_trim(d, t, dur):
    S.chrome(d, "STEP 6 · HOW ACCURATE?", "Skipping a few pulses", "No two crystals are identical. Many watches use a crystal set slightly fast, and the chip skips a few pulses now and then.", t, dur)
    k = A(t, dur, 0.03, 0.2)
    write(d, (160, 320), "pulses from a slightly fast crystal", 32, S.TXT, k, "Bold", "lm")
    kp = A(t, dur, 0.1, 0.4)
    skip = {7, 19}
    for i in range(26):
        x = 160 + i * 62
        col = BAD if i in skip else SIG
        chalk(d, [(x, 470), (x, 400), (x + 26, 400), (x + 26, 470)], col, kp * 26 - i, 4)
    ks = A(t, dur, 0.4, 0.55)
    for i in skip:
        x = 160 + i * 62 + 13
        cross(d, (x, 435), 30, BAD, ks)
    write(d, (W // 2, 540), "the chip leaves these out of the count", 32, BAD, ks, "Bold", "mm")
    kc = A(t, dur, 0.6, 0.75)
    sketch_box(d, (360, 620, 1560, 840), OK, kc)
    write(d, (W // 2, 680), "how many to skip is measured and", 34, S.TXT, kc, "Bold", "mm")
    write(d, (W // 2, 730), "stored for each watch, once", 34, S.TXT, kc, "Bold", "mm")
    write(d, (W // 2, 800), "(used in many movements, not all)", 26, S.DIM, kc, "Regular", "mm")


def s_power(d, t, dur):
    S.chrome(d, "STEP 6 · HOW ACCURATE?", "Years on one small cell", "All this runs on a tiny current, often around a microamp on average. That's why a small button cell can last years.", t, dur)
    k = A(t, dur, 0.03, 0.2)
    S.circle(d, (450, 520), 190, mix(S.BG, S.LINE, 0.2), S.LINE, 6, k)
    S.circle(d, (450, 520), 150, None, S.DIM, 3, k)
    write(d, (450, 520), "+", 90, S.TXT, k, "Bold", "mm")
    write(d, (450, 760), "button cell", 34, S.TXT, k, "Bold", "mm")
    kc = A(t, dur, 0.3, 0.45)
    sketch_box(d, (840, 300, 1800, 760), HI, kc)
    write(d, (1320, 360), "example arithmetic", 34, HI, kc, "Bold", "mm")
    write(d, (1320, 450), f"{BATT_MAH} mAh cell  ÷  {I_UA:.0f} microamp", 40, S.TXT, A(t, dur, 0.4, 0.55), "Bold", "mm")
    write(d, (1320, 530), f"= {BATT_MAH * 1000 / I_UA:,.0f} hours", 40, S.TXT, A(t, dur, 0.5, 0.62), "Bold", "mm")
    write(d, (1320, 630), f"= about {BATT_YEARS:.1f} years", 60, OK, A(t, dur, 0.6, 0.72), "Bold", "mm")
    S.pill(d, (1320, 820), "example values; real cells and watches vary", 22, S.DIM, A(t, dur, 0.75, 0.85))


# ======================================================================= step 7: everywhere
def s_rtc(d, t, dur):
    S.chrome(d, "STEP 7 · EVERYWHERE", "The same crystal, everywhere", "Many computers, phones and microcontroller boards use a 32,768 Hz crystal for their real-time clock, even while asleep.", t, dur)
    k = A(t, dur, 0.03, 0.2)
    sketch_box(d, (160, 280, 1100, 820), OK, k, 20, 5, fill=mix(S.BG, OK, 0.15))
    write(d, (630, 320), "a circuit board (generic)", 28, S.DIM, k, "Regular", "mm")
    kc = A(t, dur, 0.15, 0.3)
    S.chip(d, 300, 420, 300, 260, "MCU", "with RTC", S.TXT, kc)
    kx = A(t, dur, 0.3, 0.45)
    can(d, 860, 470, 0.6, kx)
    write(d, (860, 540), "32.768 kHz", 30, QZ, kx, "Bold", "mm")
    chalk(d, [(776, 457), (700, 457), (700, 500), (600, 500)], METAL, kx, 3)
    chalk(d, [(776, 483), (720, 483), (720, 600), (600, 600)], METAL, kx, 3)
    kb = A(t, dur, 0.4, 0.55)
    S.circle(d, (860, 700), 70, mix(S.BG, S.LINE, 0.2), S.LINE, 4, kb)
    write(d, (860, 700), "coin cell", 24, S.TXT, kb, "Bold", "mm")
    kr = A(t, dur, 0.5, 0.65)
    sketch_box(d, (1180, 300, 1820, 800), HI, kr)
    lines = [("real-time clock", HI, 40), ("keeps the date and time", S.TXT, 32), ("with the main chip asleep", S.TXT, 32),
             ("or the device switched off", S.TXT, 32), ("", S.TXT, 20), ("phones also correct", S.DIM, 28), ("their clock from the network", S.DIM, 28)]
    y = 360
    for i, (s_, col, sz) in enumerate(lines):
        write(d, (1500, y), s_, sz, col, A(t, dur, 0.5 + i * 0.035, 0.58 + i * 0.035), "Bold", "mm")
        y += sz + 26


def s_history(d, t, dur):
    S.chrome(d, "STEP 7 · EVERYWHERE", "From the lab to your wrist", "The first quartz clock, in 1927, was a big laboratory instrument. The first quartz wristwatches went on sale in 1969.", t, dur)
    k = A(t, dur, 0.03, 0.2)
    chalk(d, [(200, 560), (1720, 560)], S.LINE, k, 5)
    marks = [(1927, "first quartz clock", "a big lab instrument", 320), (1969, "first quartz", "wristwatches on sale", 960),
             (None, "today", "cheap, and everywhere", 1600)]
    for i, (yr, a, b, x) in enumerate(marks):
        kk = A(t, dur, 0.1 + i * 0.25, 0.25 + i * 0.25)
        S.circle(d, (x, 560), 16, HI, None, 2, kk)
        if yr: write(d, (x, 470), str(yr), 60, HI, kk, "Bold", "mm")
        else: write(d, (x, 470), "now", 60, HI, kk, "Bold", "mm")
        write(d, (x, 640), a, 36, S.TXT, kk, "Bold", "mm")
        write(d, (x, 690), b, 30, S.DIM, kk, "Regular", "mm")
    kx = A(t, dur, 0.15, 0.3)
    # a big cabinet
    sketch_box(d, (250, 270, 390, 410), S.LINE, kx, 6, 3)
    for j in range(3): chalk(d, [(270, 300 + j * 35), (370, 300 + j * 35)], S.DIM, kx, 2)
    watch(d, (960, 330), 50, A(t, dur, 0.4, 0.55), sec=tick_sec(t))
    fork(d, 1600, 340, 0.45, A(t, dur, 0.65, 0.8), bend=math.sin(t * 9) * 0.9)


# ======================================================================= recap + end
def s_recap(d, t, dur):
    S.chrome(d, "RECAP", "How a quartz watch keeps time", "Quartz fork, oscillator loop, 32,768 pulses a second, halved 15 times, one motor step a second, a few ppm.", t, dur)
    rows = [("1", "a quartz fork vibrates"), ("2", "piezo: bending <-> voltage"),
            ("3", "a loop keeps it ringing"), ("4", "32,768 halved 15 times = 1"),
            ("5", "a motor steps once a second"), ("6", "a few seconds a month")]
    for i, (n, s_) in enumerate(rows):
        kk = A(t, dur, 0.05 + i * 0.12, 0.15 + i * 0.12)
        col, row = i % 2, i // 2
        x, y = 140 + col * 830, 270 + row * 165
        sketch_box(d, (x, y, x + 800, y + 140), S.LINE, kk)
        write(d, (x + 40, y + 70), n, 56, HI, kk, "Bold", "lm")
        write(d, (x + 100, y + 70), s_, 36, S.TXT, (kk - 0.3) / 0.7, "Bold", "lm")


def s_end(d, t, dur):
    k = A(t, dur, 0.02, 0.14)
    write(d, (W // 2, 250), "NEXT EPISODE", 40, S.ACCENT, k, "Bold", "mm")
    write(d, (W // 2, 370), "How does a computer", 80, S.TXT, A(t, dur, 0.08, 0.3), "Bold", "mm")
    write(d, (W // 2, 465), "make a random number?", 80, S.TXT, A(t, dur, 0.18, 0.4), "Bold", "mm")
    ke = A(t, dur, 0.4, 0.55)
    # a chalk die
    sketch_box(d, (W / 2 - 90, 600, W / 2 + 90, 780), S.LINE, ke, 24, 5)
    for dx, dy in ((-45, -45), (45, 45), (0, 0), (45, -45), (-45, 45)):
        S.circle(d, (W / 2 + dx, 690 + dy), 14, S.TXT, None, 2, ke)
    write(d, (W // 2, 900), "Subscribe so you don't miss it", 40, S.DIM, A(t, dur, 0.6, 0.75), "Regular", "mm")


# ======================================================================= scenes + narration
SCENES = [
    ("01_hook", s_hook, 12), ("02_cover", s_cover, 12),
    ("03_regular", s_regular, 15), ("04_beat", s_beat, 15),
    ("05_piezo", s_piezo, 16), ("06_fork", s_fork, 16), ("07_vibrate", s_vibrate, 16), ("08_ring", s_ring, 16),
    ("09_loop", s_loop, 17), ("10_why", s_why, 17), ("11_shape", s_shape, 13),
    ("12_ff", s_ff, 15), ("13_chain", s_chain, 15), ("14_bits", s_bits, 14),
    ("15_motor", s_motor, 16), ("16_gears", s_gears, 16), ("17_digital", s_digital, 14),
    ("18_ppm", s_ppm, 16), ("19_temp", s_temp, 17), ("20_trim", s_trim, 15), ("21_power", s_power, 14),
    ("22_rtc", s_rtc, 16), ("23_history", s_history, 14),
    ("24_recap", s_recap, 15), ("25_end", s_end, 8),
]

NARRATION = {
 "01_hook": "Your watch isn't really timing seconds. Inside it, a tiny piece of quartz is vibrating thirty-two thousand, seven hundred and sixty-eight times every second. And the watch counts every single one. So how does a vibrating crystal turn into a ticking second hand?",
 "02_cover": "We'll go step by step. Why every clock is really a counter. The crystal, and the strange trick quartz can do. The circuit that keeps it vibrating. The counter that turns those vibrations into seconds. The tiny motor that makes the tick. And finally, just how accurate it all is.",
 "03_regular": "Right. Every clock ever made counts something that repeats. A pendulum clock counts swings, often about one a second. A mechanical watch counts the swings of a little balance wheel, a few times a second. A quartz watch counts the vibrations of a crystal. Thirty-two thousand, seven hundred and sixty-eight of them a second.",
 "04_beat": f"And a clock is only as good as its beat. A day has eighty-six thousand, four hundred seconds. If each beat were off by just one part in ten thousand, you'd gain or lose about {ERR_1E4:.1f} seconds every single day. So what you want is a beat that is fast, steady, and hard to disturb. That's where quartz comes in.",
 "05_piezo": "Quartz is a crystal of silicon dioxide, and it has a useful property: it's piezoelectric. Squeeze or bend it, and electric charge appears on its surfaces, so you get a small voltage. And it works the other way round too. Put a voltage across it, and it bends slightly. Flip the voltage, and it bends back.",
 "06_fork": "So what's actually inside a quartz watch? A tiny tuning fork, cut from quartz, often just a few millimetres long. Thin metal electrodes are laid onto its surfaces. And it's sealed inside a little metal can, with the air removed, because air would damp the vibration. They're made in large batches, a bit like computer chips.",
 "07_vibrate": "Drive the electrodes with an alternating voltage, and the two tines swing in and out, just like a tuning fork. The shape sets the pitch: longer tines vibrate more slowly, wider ones faster. At the factory, a laser removes tiny amounts of metal from the tips, which makes them lighter, and nudges the frequency up, until it's just right.",
 "08_ring": "Now, here's the clever bit. Tap a metal ruler, and its vibration dies away quickly. A quartz tuning fork, in a vacuum, keeps ringing for a very long time, because it loses very little energy on each swing. And it only responds strongly to a very narrow band of frequencies, right around its own.",
 "09_loop": "Step three: keeping it going. The watch chip has a small amplifier, wired in a loop with the crystal, plus two tiny capacitors. When you put the battery in, the loop starts with nothing but random electrical noise. The crystal passes its own frequency, and blocks the rest. So that one frequency gets amplified, again and again, until it settles into one steady wave.",
 "10_why": "So why thirty-two thousand, seven hundred and sixty-eight? First, it's two to the power fifteen, so halving it fifteen times gives exactly one per second. Second, it's above the range of human hearing, which tops out around twenty thousand hertz. Third, the chip's power use grows with frequency, so lower is better for the battery. And fourth, a tuning fork can vibrate this slowly while still being tiny.",
 "11_shape": "The chip then squares that smooth wave up into clean on and off pulses. Each one lasts one thirty-two thousand, seven hundred and sixty-eighth of a second. That's about thirty microseconds. Now we just have to count them.",
 "12_ff": "Step four: the counter. The basic building block is a flip-flop. Here, it flips its output every time the input goes from low to high. So it takes two input pulses to make one full output pulse. Out comes exactly half the frequency.",
 "13_chain": "Now chain them together. Thirty-two thousand, seven hundred and sixty-eight becomes sixteen thousand, three hundred and eighty-four. Then eight thousand, one hundred and ninety-two. Keep halving, fifteen times in all, and what comes out of the last flip-flop is exactly one pulse per second.",
 "14_bits": "Another way to see it: the fifteen flip-flops together form a fifteen-bit binary counter. It counts from zero up to thirty-two thousand, seven hundred and sixty-seven. On the next pulse, every bit rolls over back to zero, just like a car's odometer. And each roll-over marks one second.",
 "15_motor": "Step five: the tick. In an analogue watch, once a second, the chip sends a short pulse of current through a tiny coil, usually just a few milliseconds long. The coil magnetises an iron frame around a little magnet, called the rotor, and the rotor flips half a turn. The next pulse goes the opposite way, so the rotor keeps turning in the same direction.",
 "16_gears": "Then gears do the rest. The rotor turns half a turn every second. Gear that down thirty to one, and the second hand jumps one step a second, and goes round once a minute. Down another sixty to one for the minute hand, and twelve to one for the hour hand.",
 "17_digital": "A digital watch uses exactly the same crystal and the same counter. Instead of a motor, more counters keep going: sixty seconds make a minute, sixty minutes an hour, twenty-four hours a day. And the chip drives the segments of the display to show the result.",
 "18_ppm": f"Step six: how accurate is it? Watchmakers measure accuracy in parts per million. One part per million is about {PPM_DAY * 1000:.0f} milliseconds a day, or roughly {PPM_MONTH:.1f} seconds a month. A typical quartz watch is rated to within about fifteen seconds a month. That's around {QUARTZ_PPM:.0f} parts per million. Many mechanical watches drift by several seconds a day.",
 "19_temp": f"The biggest enemy is temperature. A typical watch crystal runs fastest at around twenty-five degrees Celsius, and gets slower as it gets hotter or colder. On your wrist, the watch stays fairly close to that sweet spot. But leave it somewhere at {T_COLD} degrees, and with typical values, it would lose about {abs(COLD_S_DAY):.1f} seconds a day.",
 "20_trim": "And no two crystals are perfectly identical. So many watches use a crystal tuned slightly fast. At the factory, the watch is measured, and the chip is told how many pulses to quietly skip, every so often, to bring it back on time. It's a simple digital correction, set once.",
 "21_power": f"All of this sips power. On average, the whole watch typically draws only around a microamp. As an example, a thirty milliamp-hour button cell, at one microamp, would last about three and a half years, before you even count the cell's own ageing. That's why watch batteries last years.",
 "22_rtc": "And chances are, the same kind of crystal is inside the device you're watching this on. Many computers, phones and microcontroller boards use a thirty-two thousand, seven hundred and sixty-eight hertz crystal for their real-time clock, which keeps track of the date and time, using very little power, even while the main processor is asleep. Phones also correct their clocks from the network.",
 "23_history": "The idea isn't new. The first quartz clock was built in nineteen twenty-seven, and it was a large laboratory instrument. The first quartz wristwatches went on sale in nineteen sixty-nine, and they were expensive. Today, the same idea costs very little, and it's everywhere.",
 "24_recap": "Right, let's recap. A tiny quartz tuning fork vibrates. Because quartz is piezoelectric, bending makes a voltage, and a voltage makes it bend. An amplifier loop keeps it ringing at thirty-two thousand, seven hundred and sixty-eight hertz. Fifteen flip-flops halve that down to one pulse a second. A tiny motor steps the hands. And the result is accurate to a few seconds a month.",
 "25_end": "Next episode: how does a computer make a random number? Thanks for watching, and subscribe, so you don't miss it.",
}
OUTPUT = "quartz_watch_ep50_narrated.mp4"


def render(name, fn, dur): S.render_to("ep50", name, fn, dur)


if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(S.preview("ep50", SCENES))
