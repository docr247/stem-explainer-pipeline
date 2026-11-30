"""Tech 101, episode 17: How does a lithium-ion battery actually store energy?  (chalk style, deep-dive format)

Inside the cell (layers, separator, electrolyte), why lithium, discharge (ions inside, electrons outside),
charging (CC/CV, graphite intercalation), cells into packs (series/parallel, Wh, BMS), and ageing and safety
(SEI growth, stress factors, thermal runaway). Voltages and energy figures are typical values, labelled as such.
"""
import math, sys
import style
from style import clamp, ease, prog, grow, mix
from ep4 import A, lerp, write, sketch_box, node, trace, cross, tick

S = style.get("chalk")
W, H, FPS = S.W, S.H, S.FPS
VOICE, SPEED, LANG = S.VOICE, S.SPEED, S.LANG

ION = S.HILITE          # lithium ions: chalk-yellow
ELE = S.ACCENT          # electrons: chalk-blue
ANO = S.DIM             # graphite anode: grey-green
CAT = S.EXTRA           # metal-oxide cathode: violet
HOT = S.BAD             # heat / danger: pink
OK = S.GOOD
CU = mix(S.BAD, S.HILITE, 0.45)   # copper foil
AL = S.LINE                        # aluminium foil


# ======================================================================= helpers
def chalk(d, pts, col=None, k=1.0, width=5, st=S):
    if k <= 0.01: return
    st.line(d, grow([tuple(p) for p in pts], clamp(k)), col, width)


def chalk_arrow(d, a, b, col=None, k=1.0, width=5, st=S):
    if k <= 0.03: return
    st.arrow(d, a, lerp(a, b, clamp(k)), col, width)


def along(pts, u):
    """Point at fraction u (0..1) of the length of a polyline."""
    u = u % 1.0
    seg = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts[:-1], pts[1:])]
    target = sum(seg) * u
    for (a, b), L in zip(zip(pts[:-1], pts[1:]), seg):
        if target <= L:
            return lerp(a, b, target / L if L else 0)
        target -= L
    return pts[-1]


def axes(d, x0, y0, w, h, k, ylab=None, xlab=None, st=S):
    chalk(d, [(x0, y0), (x0, y0 + h)], st.DIM, k, 3, st)
    chalk(d, [(x0, y0 + h), (x0 + w, y0 + h)], st.DIM, k, 3, st)
    if ylab: write(d, (x0 + 12, y0 - 6), ylab, 26, st.DIM, k, "Regular", "lb", st=st)
    if xlab: write(d, (x0 + w, y0 + h + 36), xlab, 26, st.DIM, k, "Regular", "rm", st=st)


def li(d, c, k=1.0, r=13, st=S, col=None):
    """A lithium ion: a yellow dot with a plus."""
    if k <= 0.01: return
    x, y = c
    d.ellipse([x - r, y - r, x + r, y + r], fill=st.fade(col or ION, k))
    st.text(d, (x, y - 1), "+", int(r * 1.7), st.BG, "Bold", "mm", k=k)


def el(d, c, k=1.0, r=8, st=S):
    """An electron: a small blue dot."""
    if k <= 0.01: return
    x, y = c
    d.ellipse([x - r, y - r, x + r, y + r], fill=st.fade(ELE, k))


def graphite(d, xy, k, n=5, st=S, col=None):
    """Graphite seen edge-on: stacked carbon sheets (wobbly horizontal lines with little hex bumps)."""
    x0, y0, x1, y1 = xy
    for j in range(n):
        y = y0 + (y1 - y0) * (j + 0.5) / n
        pts = [(x, y + (5 if (int((x - x0) / 22) % 2) else -5)) for x in range(int(x0) + 6, int(x1) - 4, 22)]
        chalk(d, pts, col or ANO, k, 4, st)


def oxide(d, xy, k, n=5, st=S, col=None):
    """Layered metal oxide: rows of metal (big) and oxygen (small) dots."""
    if k <= 0.01: return
    x0, y0, x1, y1 = xy
    c = col or CAT
    for j in range(n):
        y = y0 + (y1 - y0) * (j + 0.5) / n
        for i, x in enumerate(range(int(x0) + 22, int(x1) - 10, 36)):
            r = 9 if i % 2 == 0 else 5
            d.ellipse([x - r, y - r, x + r, y + r], fill=st.fade(c if i % 2 == 0 else mix(st.BG, c, 0.55), k))


def slots(xy, n_layers=5, per_row=4):
    """Spaces between the layers where lithium can sit."""
    x0, y0, x1, y1 = xy
    out = []
    for j in range(n_layers - 1):
        y = y0 + (y1 - y0) * (j + 1) / n_layers
        for i in range(per_row):
            out.append((x0 + (x1 - x0) * (i + 0.5) / per_row + (18 if j % 2 else -18), y))
    return out


# the standard big cell used in most scenes
CELL = (360, 400, 1560, 780)
ANODE = (392, 400, 850, 780)
CATH = (1070, 400, 1528, 780)
SEP_X = 960


def cell(d, k, st=S, labels=True, xy=None, sep=True):
    """Cross-section of one cell: Cu foil | graphite | electrolyte + separator | metal oxide | Al foil."""
    if k <= 0.01: return
    x0, y0, x1, y1 = xy or CELL
    sx = lambda v: x0 + (v - CELL[0]) * (x1 - x0) / (CELL[2] - CELL[0])
    # electrolyte everywhere between the foils
    d.rectangle([sx(392), y0, sx(1528), y1], fill=st.fade(mix(st.BG, ELE, 0.12), k))
    d.rectangle([sx(360), y0, sx(392), y1], fill=st.fade(CU, k))
    d.rectangle([sx(1528), y0, sx(1560), y1], fill=st.fade(AL, k))
    graphite(d, (sx(392), y0, sx(850), y1), k, st=st)
    oxide(d, (sx(1070), y0, sx(1528), y1), k, st=st)
    if sep:
        for i in range(12):
            ya = y0 + (y1 - y0) * i / 12
            chalk(d, [(sx(SEP_X), ya + 4), (sx(SEP_X), ya + (y1 - y0) / 24)], st.TXT, k, 4, st)
    chalk(d, [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)], st.LINE, k, 4, st)
    if labels:
        kl = clamp((k - 0.4) / 0.6)
        write(d, ((sx(392) + sx(850)) / 2, y1 + 36), "graphite (−)", 30, st.TXT, kl, "Bold", "mm", st=st)
        write(d, ((sx(1070) + sx(1528)) / 2, y1 + 36), "metal oxide (+)", 30, CAT, kl, "Bold", "mm", st=st)
        write(d, (sx(SEP_X), y1 + 36), "separator", 26, st.DIM, kl, "Regular", "mm", st=st)


def ions(d, f, k=1.0, st=S, n_show=None, xy_a=None, xy_c=None, wave=True):
    """12 lithium ions. f = 0: all in the graphite; f = 1: all in the oxide. Each crosses in its own time slot."""
    A_ = slots(xy_a or ANODE)
    C_ = slots(xy_c or CATH)
    n = len(A_)
    for i in range(n if n_show is None else n_show):
        a, c = A_[i], C_[(i * 5) % n]
        u = ease(clamp((f - i / n * 0.75) / 0.25))
        p = lerp(a, c, u)
        if wave and 0 < u < 1: p = (p[0], p[1] + 22 * math.sin(u * math.pi * 3 + i))
        li(d, p, k, st=st)


CIRC = [(376, 400), (376, 300), (880, 300)]          # left foil up to the device
CIRC2 = [(1040, 300), (1544, 300), (1544, 400)]      # device over to the right foil


def device(d, c, k, kind="bulb", on=0.0, st=S, col=None):
    """A load (bulb or phone) or a charger, centred at c."""
    if k <= 0.01: return
    x, y = c
    col = col or st.LINE
    if kind == "bulb":
        if on > 0.01:
            for i in range(8):
                a = i * math.pi / 4
                chalk(d, [(x + 52 * math.cos(a), y - 8 + 52 * math.sin(a)), (x + 70 * math.cos(a), y - 8 + 70 * math.sin(a))], ION, on * k, 4, st)
        st.circle(d, (x, y - 8), 34, mix(st.BG, ION, 0.8 * on) if on > 0.01 else st.PANEL, col, 4, k)
        d.rectangle([x - 16, y + 22, x + 16, y + 40], fill=st.fade(st.DIM, k))
    elif kind == "phone":
        sketch_box(d, (x - 40, y - 64, x + 40, y + 64), col, k, 14, 4, st=st)
        d.rounded_rectangle([x - 28, y - 50, x + 28, y + 44], 6, fill=st.fade(mix(st.BG, ELE, 0.25 + 0.5 * on), k))
    else:  # charger
        sketch_box(d, (x - 70, y - 40, x + 70, y + 40), col, k, 12, 4, st=st)
        chalk(d, [(x - 12, y - 24), (x - 22, y + 4), (x + 8, y + 2), (x - 2, y + 26)], ION, k, 5, st)


def circuit(d, k, flow, t, kind="bulb", on=0.0, reverse=False, st=S, label=True):
    """External wire from the copper foil, through the device, to the aluminium foil, with electrons flowing."""
    chalk(d, CIRC, st.LINE, k, 5, st)
    chalk(d, CIRC2, st.LINE, k, 5, st)
    device(d, (960, 300), k, kind, on, st)
    if flow > 0.01:
        path = CIRC + [(960, 300)] + CIRC2
        if reverse: path = path[::-1]
        for i in range(7):
            u = (t * 0.22 + i / 7) % 1.0
            p = along(path, u)
            if abs(p[0] - 960) > 70 or p[1] > 330: el(d, p, flow, st=st)
        if label:
            write(d, (620, 262), "electrons", 28, ELE, flow, "Bold", "mm", st=st)


def legend(d, x, y, k, st=S):
    li(d, (x, y), k, st=st); write(d, (x + 28, y), "lithium ion", 26, ION, k, "Bold", "lm", st=st)
    el(d, (x, y + 46), k, st=st); write(d, (x + 28, y + 46), "electron", 26, ELE, k, "Bold", "lm", st=st)


def cylinder(d, x, y, w, h, k, label=None, fill=0.0, st=S, col=None):
    """A cylindrical cell drawn upright (top-left x, y), with an optional fill level."""
    if k <= 0.01: return
    col = col or st.LINE
    if fill > 0.01:
        d.rectangle([x + 4, y + h - (h - 16) * fill, x + w - 4, y + h - 4], fill=st.fade(mix(st.BG, OK, 0.55), k))
    chalk(d, [(x, y + 10), (x, y + h), (x + w, y + h), (x + w, y + 10)], col, k, 4, st)
    n = 14
    chalk(d, [(x + w / 2 + w / 2 * math.cos(2 * math.pi * i / n), y + 10 + 10 * math.sin(2 * math.pi * i / n)) for i in range(n + 1)], col, k, 4, st)
    d.rectangle([x + w / 2 - 10, y - 8, x + w / 2 + 10, y + 2], fill=st.fade(col, k))
    if label: write(d, (x + w / 2, y + h / 2 + 8), label, 26, st.TXT, k, "Bold", "mm", st=st)


def thermo(d, x, y, k, level, st=S):
    if k <= 0.01: return
    chalk(d, [(x - 14, y - 160), (x - 14, y), (x + 14, y), (x + 14, y - 160), (x - 14, y - 160)], st.LINE, k, 4, st)
    st.circle(d, (x, y + 22), 26, HOT, st.LINE, 4, k)
    d.rectangle([x - 7, y - 150 * level, x + 7, y + 4], fill=st.fade(HOT, k))


def flame(d, cx, cy, s, k, t, st=S):
    if k <= 0.01: return
    for j, (c, sc) in enumerate(((HOT, 1.0), (ION, 0.55))):
        pts = []
        for i in range(25):
            a = math.pi * 2 * i / 24
            r = s * sc * (1 + 0.08 * math.sin(t * 9 + i + j))
            stretch = 1.7 if math.sin(a) < 0 else 1.0
            pts.append((cx + r * 0.75 * math.cos(a) * (1 - 0.35 * max(0, -math.sin(a))), cy + r * math.sin(a) * stretch))
        chalk(d, pts, c, k, 5, st)


# ======================================================================= chapter 0
def s_hook(d, t, dur):
    S.chrome(d, "", "", "A battery doesn't fill up with electricity. It moves lithium to a high-energy place, and lets it fall back.", t, dur)
    k = A(t, dur, 0.0, 0.12)
    # a water tank with a big cross (the wrong picture) next to the real picture: a cell with parked lithium
    sketch_box(d, (200, 330, 560, 700), S.LINE, k)
    lvl = 0.75 * A(t, dur, 0.06, 0.22)
    d.rectangle([210, 690 - 340 * lvl, 550, 690], fill=S.fade(mix(S.BG, ELE, 0.55), k))
    write(d, (380, 290), "a tank of electricity?", 34, S.TXT, A(t, dur, 0.1, 0.2), "Bold", "mm")
    cross(d, (380, 515), 120, HOT, A(t, dur, 0.26, 0.36))
    kc = A(t, dur, 0.38, 0.5)
    xy = (820, 380, 1720, 700)
    cell(d, kc, labels=False, xy=xy)
    a_xy = (844, 380, 1192, 700); c_xy = (1360, 380, 1696, 700)
    ions(d, 0.0, kc, xy_a=a_xy, xy_c=c_xy)
    write(d, (1270, 300), "lithium, parked in the graphite", 34, ION, A(t, dur, 0.5, 0.6), "Bold", "mm")
    write(d, (W // 2, 790), "So what is actually stored?", 52, S.HILITE, A(t, dur, 0.62, 0.72), "Bold", "mm")


def s_cover(d, t, dur):
    S.chrome(d, "", "Here's the plan", "Inside the cell. Why lithium. Discharging. Charging. Cells into packs. And why batteries age.", t, dur)
    steps = [("1", "inside the cell"), ("2", "why lithium?"), ("3", "discharging"),
             ("4", "charging"), ("5", "cells into packs"), ("6", "ageing and safety")]
    for i, (n, s) in enumerate(steps):
        kk = A(t, dur, 0.05 + i * 0.1, 0.15 + i * 0.1)
        col, row = i % 3, i // 3
        x, y = 170 + col * 540, 290 + row * 260
        sketch_box(d, (x, y, x + 480, y + 200), ION if i == 0 else S.LINE, kk)
        write(d, (x + 40, y + 70), n, 64, S.HILITE, kk, "Bold", "lm")
        write(d, (x + 110, y + 100), s, 40, S.TXT, (kk - 0.3) / 0.7, "Bold", "lm")


# ======================================================================= chapter 1: inside the cell
def s_layers(d, t, dur):
    S.chrome(d, "STEP 1 · INSIDE THE CELL", "Five thin layers", "Copper foil, graphite, a porous separator, a metal oxide, aluminium foil. All soaked in electrolyte.", t, dur)
    parts = [((360, 392), "copper foil", CU, 0.04), ((392, 850), "graphite: negative electrode", ANO, 0.14),
             ((930, 990), "separator", S.TXT, 0.26), ((1070, 1528), "metal oxide: positive electrode", CAT, 0.38),
             ((1528, 1560), "aluminium foil", AL, 0.5)]
    k = A(t, dur, 0.0, 0.1)
    kc = A(t, dur, 0.02, 0.55)
    cell(d, kc, labels=False)
    for i, ((a, b), lab, c, s0) in enumerate(parts):
        kk = A(t, dur, s0, s0 + 0.08)
        x = (a + b) / 2
        y = 330 if i % 2 == 0 else 850
        if i % 2 == 0: chalk_arrow(d, (x, y + 18), (x, 395), c, kk, 4)
        else: chalk_arrow(d, (x, y - 26), (x, 785), c, kk, 4)
        write(d, (x, y), lab, 30, c, kk, "Bold", "mm")
    S.pill(d, (1700, 590), "electrolyte", 26, ELE, A(t, dur, 0.62, 0.7))
    chalk_arrow(d, (1620, 590), (1010, 590), ELE, A(t, dur, 0.66, 0.76), 3)
    S.pill(d, (1700, 470), "not to scale", 22, S.DIM, A(t, dur, 0.7, 0.76))


def s_roll(d, t, dur):
    S.chrome(d, "STEP 1 · INSIDE THE CELL", "Rolled up or stacked", "The layers are long and thin, so they're wound into a 'jelly roll' or stacked, then sealed in a can or pouch.", t, dur)
    k = A(t, dur, 0.02, 0.4)
    cx, cy = 500, 540
    # a spiral: the jelly roll seen end-on
    pts = []
    for i in range(int(400 * k) + 2):
        a = i / 400 * 2 * math.pi * 5
        r = 22 + a * 7
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    S.line(d, pts, S.LINE, 5)
    if k > 0.3:
        pts2 = [(cx + (22 + a * 7 + 9) * math.cos(a), cy + (22 + a * 7 + 9) * math.sin(a)) for a in [i / 400 * 2 * math.pi * 5 for i in range(int(400 * k))]]
        S.line(d, pts2, CAT, 3)
    write(d, (cx, 820), "jelly roll, seen end-on", 30, S.DIM, A(t, dur, 0.3, 0.4), "Regular", "mm")
    # cell formats
    kf = A(t, dur, 0.45, 0.55)
    cylinder(d, 1000, 340, 110, 380, kf, None)
    write(d, (1055, 770), "cylinder", 30, S.TXT, kf, "Bold", "mm")
    write(d, (1055, 810), "e.g. 18650", 26, S.DIM, kf, "Regular", "mm")
    kp = A(t, dur, 0.55, 0.65)
    sketch_box(d, (1250, 380, 1490, 720), S.LINE, kp, 20)
    chalk(d, [(1320, 380), (1320, 340)], S.LINE, kp, 8); chalk(d, [(1420, 380), (1420, 340)], S.LINE, kp, 8)
    write(d, (1370, 770), "pouch", 30, S.TXT, kp, "Bold", "mm")
    write(d, (1370, 810), "flat, common in phones", 26, S.DIM, kp, "Regular", "mm")
    kq = A(t, dur, 0.68, 0.78)
    write(d, (1700, 500), "18650 =", 30, S.HILITE, kq, "Bold", "mm")
    write(d, (1700, 545), "18 mm wide,", 28, S.TXT, kq, "Regular", "mm")
    write(d, (1700, 585), "65 mm long", 28, S.TXT, kq, "Regular", "mm")


def s_electrolyte(d, t, dur):
    S.chrome(d, "STEP 1 · INSIDE THE CELL", "A one-way gate", "Electrolyte and separator let lithium ions through, but not electrons. That rule makes the battery work.", t, dur)
    k = A(t, dur, 0.0, 0.1)
    x = 960
    d.rectangle([600, 330, 1320, 770], fill=S.fade(mix(S.BG, ELE, 0.12), k))
    for i in range(14):
        ya = 330 + 440 * i / 14
        chalk(d, [(x, ya + 4), (x, ya + 440 / 28)], S.TXT, k, 5)
    write(d, (x, 300), "separator: porous plastic film", 32, S.TXT, k, "Bold", "mm")
    # an ion that passes, an electron that bounces
    u = (t * 0.35) % 1.0
    ki = A(t, dur, 0.2, 0.3)
    li(d, (640 + 640 * u, 460 + 20 * math.sin(u * 9)), ki, r=18)
    tick(d, (1260, 420), 26, OK, A(t, dur, 0.3, 0.4))
    ke = A(t, dur, 0.4, 0.5)
    ue = (t * 0.35 + 0.3) % 1.0
    xe = 640 + 2 * (x - 30 - 640) * (ue if ue < 0.5 else 1 - ue)
    el(d, (xe, 640), ke, r=12)
    write(d, (720, 700), "electron: blocked", 30, ELE, ke, "Bold", "mm")
    cross(d, (x + 60, 640), 22, HOT, A(t, dur, 0.46, 0.56))
    write(d, (1150, 380), "ion: passes", 30, ION, ki, "Bold", "mm")
    kk = A(t, dur, 0.62, 0.72)
    sketch_box(d, (1400, 380, 1820, 700), S.LINE, kk)
    write(d, (1610, 430), "electrolyte", 34, ELE, kk, "Bold", "mm")
    write(d, (1610, 490), "a lithium salt", 28, S.TXT, (kk - 0.2) / 0.8, "Regular", "mm")
    write(d, (1610, 530), "dissolved in", 28, S.TXT, (kk - 0.3) / 0.7, "Regular", "mm")
    write(d, (1610, 570), "organic solvents", 28, S.TXT, (kk - 0.4) / 0.6, "Regular", "mm")
    write(d, (1610, 640), "(flammable)", 28, HOT, (kk - 0.5) / 0.5, "Bold", "mm")
    write(d, (300, 540), "often around", 26, S.DIM, A(t, dur, 0.74, 0.8), "Regular", "mm")
    write(d, (300, 580), "10–25 µm thick", 30, S.HILITE, A(t, dur, 0.76, 0.82), "Bold", "mm")


# ======================================================================= chapter 2: why lithium
def s_whyli(d, t, dur):
    S.chrome(d, "STEP 2 · WHY LITHIUM?", "Small, light, eager", "Lithium is the lightest metal, it gives up its outer electron very easily, and its ion is tiny.", t, dur)
    k = A(t, dur, 0.02, 0.14)
    cx, cy = 480, 540
    S.circle(d, (cx, cy), 46, ION, None, 4, k)
    write(d, (cx, cy), "Li", 44, S.BG, k, "Bold", "mm")
    for r in (110, 190):
        S.circle(d, (cx, cy), r, None, S.DIM, 3, k)
    write(d, (cx, cy + 250), "3 protons, 3 electrons", 30, S.DIM, k, "Regular", "mm")
    for a in (200, 330):
        p = (cx + 110 * math.cos(math.radians(a)), cy + 110 * math.sin(math.radians(a)))
        el(d, p, k, 11)
    # the outer electron leaves
    u = A(t, dur, 0.2, 0.42)
    a = math.radians(30)
    p0 = (cx + 190 * math.cos(a), cy + 190 * math.sin(a))
    el(d, lerp(p0, (900, 680), u), k, 11)
    write(d, (900, 730), "the outer electron", 28, ELE, A(t, dur, 0.34, 0.42), "Bold", "mm")
    write(d, (900, 770), "leaves easily", 28, ELE, A(t, dur, 0.36, 0.44), "Bold", "mm")
    facts = [("lightest metal", "more energy per kilogram"), ("gives up its electron easily", "a high cell voltage"),
             ("tiny ion", "slips between atom layers")]
    for i, (a_, b_) in enumerate(facts):
        kk = A(t, dur, 0.45 + i * 0.12, 0.55 + i * 0.12)
        y = 290 + i * 170
        sketch_box(d, (1080, y, 1800, y + 140), ION if i == 0 else S.LINE, kk)
        write(d, (1110, y + 48), a_, 36, S.TXT, kk, "Bold", "lm")
        write(d, (1110, y + 100), "so: " + b_, 30, S.HILITE, (kk - 0.3) / 0.7, "Regular", "lm")


def s_hill(d, t, dur):
    S.chrome(d, "STEP 2 · WHY LITHIUM?", "Uphill and downhill", "Lithium in the graphite is high in energy. In the metal oxide, it's low. A charged battery is lithium parked uphill.", t, dur)
    k = A(t, dur, 0.02, 0.2)
    x0, y0, w, h = 260, 300, 1400, 440
    f = lambda u: 0.88 - 0.7 / (1 + math.exp(-(u - 0.5) * 9))
    trace(d, x0, y0, w, h, f, k, S.LINE, 6)
    write(d, (x0 + 140, y0 + h - f(0.08) * h - 110), "in graphite", 34, S.TXT, A(t, dur, 0.18, 0.26), "Bold", "mm")
    write(d, (x0 + 140, y0 + h - f(0.08) * h - 70), "high energy", 28, S.HILITE, A(t, dur, 0.2, 0.28), "Regular", "mm")
    write(d, (x0 + w - 150, y0 + h - f(0.92) * h - 70), "in metal oxide", 34, CAT, A(t, dur, 0.26, 0.34), "Bold", "mm")
    write(d, (x0 + w - 150, y0 + h - f(0.92) * h - 30), "low energy", 28, S.DIM, A(t, dur, 0.28, 0.36), "Regular", "mm")
    # the lithium ball rolls down, then is pushed back up
    u = t / dur
    if u < 0.4: pos = 0.08
    elif u < 0.65: pos = 0.08 + 0.84 * ease((u - 0.4) / 0.25)
    elif u < 0.9: pos = 0.92 - 0.84 * ease((u - 0.65) / 0.25)
    else: pos = 0.08
    p = (x0 + w * pos, y0 + h - f(pos) * h - 24)
    li(d, p, A(t, dur, 0.1, 0.2), r=22)
    if 0.42 < u < 0.66:
        write(d, (W // 2, 800), "discharge: energy out", 40, OK, 1, "Bold", "mm")
    if 0.66 < u < 0.92:
        write(d, (W // 2, 800), "charge: energy in", 40, ELE, 1, "Bold", "mm")
    S.pill(d, (1620, 300), "picture, not to scale", 22, S.DIM, A(t, dur, 0.3, 0.36))


def s_split(d, t, dur):
    S.chrome(d, "STEP 2 · WHY LITHIUM?", "The clever bit", "To get downhill, each lithium splits up: the ion goes through the electrolyte, the electron must go round the wire.", t, dur)
    k = A(t, dur, 0.0, 0.12)
    cell(d, k)
    circuit(d, k, 0, t, "bulb", 0)
    # one lithium atom splits at the graphite edge
    u = A(t, dur, 0.18, 0.3)
    p = (800, 590)
    if u < 1:
        li(d, p, k, r=16); el(d, (p[0] + 14, p[1] - 16), k, 9)
    else:
        v = A(t, dur, 0.3, 0.7)
        li(d, lerp(p, (1180, 590), v), 1, r=16)
        path = [(800, 574), (376, 574), (376, 300), (880, 300), (960, 300), (1040, 300), (1544, 300), (1544, 574), (1200, 574)]
        el(d, along(path, v * 0.999), 1, 10)
        write(d, (1010, 640), "ion: the short way", 28, ION, 1, "Bold", "mm")
        write(d, (1250, 262), "electron: the long way", 28, ELE, 1, "Bold", "mm")
    write(d, (650, 545), "Li atom", 26, S.TXT, A(t, dur, 0.1, 0.18) * (u < 1), "Bold", "mm")
    S.pill(d, (1730, 300), "the useful work", 26, OK, A(t, dur, 0.6, 0.7))


# ======================================================================= chapter 3: discharging
def s_discharge(d, t, dur):
    S.chrome(d, "STEP 3 · DISCHARGING", "Lithium rolls downhill", "Ions cross inside the cell to the oxide. The same number of electrons flow through your device.", t, dur)
    k = A(t, dur, 0.0, 0.1)
    cell(d, k)
    f = A(t, dur, 0.15, 0.95)
    on = A(t, dur, 0.15, 0.22)
    circuit(d, k, on, t, "bulb", on)
    ions(d, f, k)
    legend(d, 1640, 250, A(t, dur, 0.1, 0.18))
    chalk_arrow(d, (870, 830), (1050, 830), ION, A(t, dur, 0.3, 0.4), 4)


def s_balance(d, t, dur):
    S.chrome(d, "STEP 3 · DISCHARGING", "Always in step", "Every ion that crosses is matched by one electron through the wire, so both sides stay electrically balanced.", t, dur)
    k = A(t, dur, 0.02, 0.12)
    node(d, (200, 330, 780, 520), "inside the cell", ION, k, "ions cross the electrolyte", 40)
    node(d, (1140, 330, 1720, 520), "outside the cell", ELE, A(t, dur, 0.1, 0.2), "electrons cross the wire", 40)
    write(d, (960, 425), "=", 90, S.HILITE, A(t, dur, 0.2, 0.28), "Bold", "mm")
    # ticking counters
    kc = A(t, dur, 0.3, 0.4)
    nct = int(20 * A(t, dur, 0.35, 0.9))
    for i in range(nct):
        li(d, (240 + (i % 10) * 54, 600 + (i // 10) * 56), 1, r=14)
        el(d, (1180 + (i % 10) * 54, 600 + (i // 10) * 56), 1, r=12)
    write(d, (490, 760), f"{nct} ions", 34, ION, kc, "Bold", "mm")
    write(d, (1430, 760), f"{nct} electrons", 34, ELE, kc, "Bold", "mm")
    S.pill(d, (W // 2, 640), "cut the wire: both stop", 28, HOT, A(t, dur, 0.7, 0.78))


def s_voltage(d, t, dur):
    S.chrome(d, "STEP 3 · DISCHARGING", "How the voltage changes", "A typical phone-type cell: about 4.2 V full, around 3.6–3.7 V for most of its life, then a drop near empty.", t, dur)
    k = A(t, dur, 0.02, 0.12)
    x0, y0, w, h = 240, 290, 1060, 460
    axes(d, x0, y0, w, h, k, "voltage", "charge used")
    vmin, vmax = 2.8, 4.4
    yv = lambda v: y0 + h - (v - vmin) / (vmax - vmin) * h
    for v in (3.0, 3.7, 4.2):
        write(d, (x0 - 16, yv(v)), f"{v:.1f} V", 26, S.DIM, k, "Regular", "rm")
        for i in range(20):
            if i % 2 == 0: chalk(d, [(x0 + i * w / 20, yv(v)), (x0 + (i + 1) * w / 20, yv(v))], mix(S.BG, S.DIM, 0.5), k, 2)
    def curve(u):
        v = 4.2 - 0.35 * (1 - math.exp(-u * 12)) - 0.35 * u - 0.55 * max(0, (u - 0.85) / 0.15) ** 2.2
        return (v - vmin) / (vmax - vmin)
    trace(d, x0, y0, w, h, lambda u: curve(min(u, 1.0)), A(t, dur, 0.15, 0.6), ION, 6)
    write(d, (x0 + 60, yv(4.2) - 30), "full", 30, OK, A(t, dur, 0.2, 0.28), "Bold", "lm")
    write(d, (x0 + w * 0.5, yv(3.7) - 40), "the long, gentle middle", 30, ION, A(t, dur, 0.38, 0.46), "Bold", "mm")
    write(d, (x0 + w - 10, yv(3.0) + 34), "empty: stop here", 30, HOT, A(t, dur, 0.52, 0.6), "Bold", "rm")
    S.pill(d, (x0 + w - 120, y0 + 10), "typical cell, example", 22, S.DIM, A(t, dur, 0.3, 0.36))
    kk = A(t, dur, 0.66, 0.76)
    sketch_box(d, (1400, 330, 1820, 720), S.LINE, kk)
    write(d, (1610, 380), "why stop at", 30, S.TXT, kk, "Bold", "mm")
    write(d, (1610, 420), "about 3 V?", 30, S.TXT, kk, "Bold", "mm")
    write(d, (1610, 500), "going lower", 28, S.DIM, (kk - 0.3) / 0.7, "Regular", "mm")
    write(d, (1610, 540), "can damage", 28, S.DIM, (kk - 0.4) / 0.6, "Regular", "mm")
    write(d, (1610, 580), "the cell", 28, S.DIM, (kk - 0.5) / 0.5, "Regular", "mm")
    write(d, (1610, 660), "so 0% isn't truly empty", 26, S.HILITE, (kk - 0.6) / 0.4, "Bold", "mm")


def s_chem(d, t, dur):
    S.chrome(d, "STEP 3 · DISCHARGING", "Not one battery, a family", "The metal oxide sets much of the voltage and behaviour. Lithium iron phosphate runs lower, about 3.2 V.", t, dur)
    rows = [("LCO", "lithium cobalt oxide", "common in phones and laptops", "~3.6–3.7 V"),
            ("NMC", "nickel manganese cobalt", "many electric cars", "~3.6–3.7 V"),
            ("LFP", "lithium iron phosphate", "long life, more heat-tolerant", "~3.2 V")]
    for i, (a, b, c, v) in enumerate(rows):
        kk = A(t, dur, 0.06 + i * 0.18, 0.18 + i * 0.18)
        y = 280 + i * 175
        sketch_box(d, (160, y, 1760, y + 150), CAT if i < 2 else OK, kk)
        write(d, (200, y + 75), a, 64, CAT if i < 2 else OK, kk, "Bold", "lm")
        write(d, (430, y + 52), b, 38, S.TXT, (kk - 0.2) / 0.8, "Bold", "lm")
        write(d, (430, y + 104), c, 30, S.DIM, (kk - 0.4) / 0.6, "Regular", "lm")
        write(d, (1720, y + 75), v, 44, S.HILITE, (kk - 0.5) / 0.5, "Bold", "rm")
    S.pill(d, (W // 2, 830), "the negative side is usually graphite in all three", 26, ANO, A(t, dur, 0.72, 0.8))


# ======================================================================= chapter 4: charging
def s_charge(d, t, dur):
    S.chrome(d, "STEP 4 · CHARGING", "Pushing lithium uphill", "The charger pulls electrons out of the oxide and pushes them into the graphite. Ions follow, back across the separator.", t, dur)
    k = A(t, dur, 0.0, 0.1)
    cell(d, k)
    f = 1 - A(t, dur, 0.15, 0.95)
    on = A(t, dur, 0.12, 0.2)
    circuit(d, k, on, t, "charger", 0, reverse=True)
    ions(d, f, k)
    legend(d, 1640, 250, A(t, dur, 0.1, 0.18))


def s_graphite(d, t, dur):
    S.chrome(d, "STEP 4 · CHARGING", "Slipping between the sheets", "Lithium squeezes between graphite's carbon sheets. Fully charged: at most about one lithium for every six carbons.", t, dur)
    k = A(t, dur, 0.02, 0.14)
    x0, x1 = 220, 1180
    n = 6
    gap = 80 + 14 * A(t, dur, 0.3, 0.7)
    top = 540 - gap * (n - 1) / 2
    for j in range(n):
        y = top + j * gap
        pts = []
        for i in range(25):
            x = x0 + i * (x1 - x0) / 24
            pts.append((x, y + (8 if i % 2 else -8)))
        chalk(d, pts, ANO, k, 5)
    # ions slide in from the right into the gaps
    fill = A(t, dur, 0.25, 0.75)
    for j in range(n - 1):
        y = top + (j + 0.5) * gap
        for i in range(6):
            target = x0 + 80 + i * 150
            start = 1500
            u = clamp((fill - (i * 0.1 + j * 0.03)) / 0.35)
            if u > 0: li(d, (start + (target - start) * ease(u), y), 1, r=14)
    write(d, (700, 300 - 20), "carbon sheets, edge-on", 30, ANO, k, "Bold", "mm")
    kk = A(t, dur, 0.6, 0.7)
    sketch_box(d, (1340, 330, 1800, 720), ION, kk)
    write(d, (1570, 400), "full graphite:", 32, S.TXT, kk, "Bold", "mm")
    write(d, (1555, 480), "LiC", 80, S.HILITE, (kk - 0.2) / 0.8, "Bold", "mm")
    write(d, (1555 + S.textlen(d, "LiC", 80, "Bold") / 2 + 4, 500), "6", 46, S.HILITE, (kk - 0.4) / 0.6, "Bold", "lm")
    write(d, (1570, 570), "≈ 1 lithium per", 30, S.TXT, (kk - 0.4) / 0.6, "Regular", "mm")
    write(d, (1570, 610), "6 carbon atoms", 30, S.TXT, (kk - 0.5) / 0.5, "Regular", "mm")
    write(d, (700, 830), "the sheets spread apart a little as lithium moves in", 28, S.DIM, A(t, dur, 0.72, 0.82), "Regular", "mm")


def s_cccv(d, t, dur):
    S.chrome(d, "STEP 4 · CHARGING", "Constant current, then constant voltage", "First a steady current. At the limit (often 4.2 V) the voltage is held and the current tapers off.", t, dur)
    k = A(t, dur, 0.02, 0.12)
    x0, y0, w, h = 240, 300, 1120, 440
    axes(d, x0, y0, w, h, k, None, "time")
    sw = 0.45
    volt = lambda u: (0.35 + 0.5 * (u / sw) ** 0.7) if u < sw else 0.85
    cur = lambda u: 0.6 if u < sw else 0.6 * math.exp(-(u - sw) * 6) + 0.03
    kp = A(t, dur, 0.15, 0.7)
    trace(d, x0, y0, w, h, volt, kp, ION, 6)
    trace(d, x0, y0, w, h, cur, kp, ELE, 6)
    write(d, (x0 + w + 20, y0 + h - 0.85 * h), "voltage", 30, ION, A(t, dur, 0.6, 0.66), "Bold", "lm")
    write(d, (x0 + w + 20, y0 + h - 0.06 * h), "current", 30, ELE, A(t, dur, 0.6, 0.66), "Bold", "lm")
    xs = x0 + w * sw
    kd = A(t, dur, 0.4, 0.48)
    for i in range(10):
        if i % 2 == 0: chalk(d, [(xs, y0 + i * h / 10), (xs, y0 + (i + 1) * h / 10)], S.DIM, kd, 3)
    write(d, (x0 + w * sw / 2, y0 + 40), "constant current", 32, S.TXT, A(t, dur, 0.2, 0.28), "Bold", "mm")
    write(d, (x0 + w * (sw + 1) / 2, y0 + 40), "constant voltage", 32, S.TXT, A(t, dur, 0.46, 0.54), "Bold", "mm")
    write(d, (xs + 20, y0 + h - 0.85 * h + 40), "limit, often 4.2 V", 26, ION, A(t, dur, 0.44, 0.52), "Bold", "lm")
    S.pill(d, (x0 + w / 2, y0 + h + 80), "shape only, example", 22, S.DIM, A(t, dur, 0.3, 0.36))
    kk = A(t, dur, 0.74, 0.84)
    write(d, (1640, 400), "why the", 30, S.TXT, kk, "Bold", "mm")
    write(d, (1640, 440), "last 20%", 30, S.TXT, kk, "Bold", "mm")
    write(d, (1640, 480), "is slow", 30, S.TXT, kk, "Bold", "mm")


def s_fast(d, t, dur):
    S.chrome(d, "STEP 4 · CHARGING", "Why fast charging slows down", "Push lithium in too fast, especially when cold, and it can pile up as metal on the graphite: lithium plating.", t, dur)
    k = A(t, dur, 0.02, 0.12)
    # a graphite particle surface with ions arriving: slow = they slip in, fast = they pile up
    for col, (x0, lab, fast) in enumerate(((180, "gentle charge", False), (1000, "too fast, or too cold", True))):
        kk = A(t, dur, 0.04 + col * 0.35, 0.14 + col * 0.35)
        sketch_box(d, (x0, 300, x0 + 740, 760), OK if not fast else HOT, kk)
        write(d, (x0 + 370, 340), lab, 36, OK if not fast else HOT, kk, "Bold", "mm")
        for j in range(4):
            y = 520 + j * 50
            chalk(d, [(x0 + 40, y), (x0 + 700, y)], ANO, kk, 4)
        rate = 0.3 if not fast else 0.9
        for i in range(8 if not fast else 14):
            u = (t * rate + i / (8 if not fast else 14)) % 1.0
            x = x0 + 70 + (i * 83) % 600
            if not fast or u < 0.5:
                y = 400 + 200 * u if not fast else 400 + 200 * u
                if not fast and y > 495: y = 545 + (i % 3) * 50; x = x0 + 70 + (i * 83 + int(t * 40)) % 600
                li(d, (x, y), kk, r=12)
        if fast:
            kp = A(t, dur, 0.55, 0.7)
            for i in range(10):
                xp = x0 + 70 + i * 62
                li(d, (xp, 486 - 8 * (i % 2)), kp, r=12, col=S.TXT)
            write(d, (x0 + 370, 720), "metal layer on the surface", 28, HOT, kp, "Bold", "mm")
        else:
            write(d, (x0 + 370, 720), "slips between the sheets", 28, OK, kk, "Bold", "mm")
    write(d, (W // 2, 830 - 30), "so chargers slow down as the cell fills, and when it's cold", 30, S.TXT, A(t, dur, 0.78, 0.88), "Bold", "mm")


# ======================================================================= chapter 5: cells into packs
def s_series(d, t, dur):
    S.chrome(d, "STEP 5 · CELLS INTO PACKS", "Series and parallel", "Cells in series add their voltages. Cells in parallel add their capacity. Packs use both.", t, dur)
    k = A(t, dur, 0.02, 0.14)
    # series: 3 cells end to end
    for i in range(3):
        cylinder(d, 240 + i * 170, 380, 110, 300, A(t, dur, 0.04 + i * 0.06, 0.14 + i * 0.06), "3.7 V")
    for i in range(2):
        chalk(d, [(295 + i * 170, 690), (295 + i * 170, 730), (465 + i * 170, 730), (465 + i * 170, 362)], S.LINE, A(t, dur, 0.24, 0.32), 3)
    write(d, (465, 310), "series", 40, S.TXT, k, "Bold", "mm")
    write(d, (465, 790), "3 × 3.7 V ≈ 11 V", 36, S.HILITE, A(t, dur, 0.3, 0.38), "Bold", "mm")
    # parallel
    kp = A(t, dur, 0.45, 0.55)
    for i in range(3):
        cylinder(d, 1130 + i * 170, 380, 110, 300, A(t, dur, 0.45 + i * 0.05, 0.55 + i * 0.05), "3.7 V")
    chalk(d, [(1185, 362), (1185, 340), (1525, 340), (1525, 362)], S.LINE, A(t, dur, 0.6, 0.66), 3)
    chalk(d, [(1355, 340), (1355, 362)], S.LINE, A(t, dur, 0.6, 0.66), 3)
    chalk(d, [(1185, 690), (1185, 720), (1525, 720), (1525, 690)], S.LINE, A(t, dur, 0.62, 0.68), 3)
    chalk(d, [(1355, 690), (1355, 720)], S.LINE, A(t, dur, 0.62, 0.68), 3)
    write(d, (1355, 300), "parallel", 40, S.TXT, kp, "Bold", "mm")
    write(d, (1355, 790), "still 3.7 V, 3 × the capacity", 36, S.HILITE, A(t, dur, 0.66, 0.74), "Bold", "mm")
    S.pill(d, (W // 2, 540), "example values", 22, S.DIM, A(t, dur, 0.3, 0.36))


def s_energy(d, t, dur):
    S.chrome(d, "STEP 5 · CELLS INTO PACKS", "mAh is not energy", "Capacity (mAh) is charge. Energy is charge times voltage, in watt-hours. That's the fair way to compare.", t, dur)
    k = A(t, dur, 0.02, 0.14)
    write(d, (W // 2, 340), "4,000 mAh  ×  3.85 V  ≈  15 Wh", 72, S.TXT, k, "Bold", "mm")
    S.pill(d, (W // 2, 430), "example phone battery", 24, S.DIM, A(t, dur, 0.12, 0.2))
    write(d, (560, 520), "charge", 32, ELE, A(t, dur, 0.18, 0.26), "Bold", "mm")
    write(d, (960, 520), "average voltage", 32, ION, A(t, dur, 0.2, 0.28), "Bold", "mm")
    write(d, (1370, 520), "energy", 32, OK, A(t, dur, 0.22, 0.3), "Bold", "mm")
    items = [("phone", "roughly 10–20 Wh", 0.06), ("laptop", "often 40–100 Wh", 0.22), ("electric car", "tens of kWh", 1.0)]
    for i, (a, b, frac) in enumerate(items):
        kk = A(t, dur, 0.4 + i * 0.12, 0.5 + i * 0.12)
        y = 600 + i * 70
        write(d, (420, y), a, 34, S.TXT, kk, "Bold", "rm")
        d.rectangle([450, y - 16, 450 + 560 * max(0.03, frac) * clamp(kk), y + 16], fill=S.fade(OK, 0.7 * kk))
        write(d, (1040 if frac < 0.9 else 1030, y), b, 30, S.DIM, kk, "Regular", "lm")
    S.pill(d, (1640, 520), "typical ranges", 22, S.DIM, A(t, dur, 0.5, 0.56))


def s_bms(d, t, dur):
    S.chrome(d, "STEP 5 · CELLS INTO PACKS", "The battery's guardian", "A battery management system watches each cell's voltage, the current and temperature, and cuts off if they go out of range.", t, dur)
    k = A(t, dur, 0.02, 0.12)
    lv = [0.82, 0.78, 0.84, 0.8]
    for i in range(4):
        cylinder(d, 220 + i * 160, 420, 110, 300, A(t, dur, 0.04 + i * 0.04, 0.14 + i * 0.04), None, lv[i])
    kc = A(t, dur, 0.22, 0.32)
    S.chip(d, 1000, 470, 300, 160, "BMS", "chip", OK, kc)
    for i in range(4):
        chalk(d, [(275 + i * 160, 410), (275 + i * 160, 360 - i * 12), (1150 - 90 + i * 60, 360 - i * 12), (1150 - 90 + i * 60, 454)], ELE, A(t, dur, 0.3 + i * 0.03, 0.4 + i * 0.03), 3)
    checks = ["each cell's voltage", "current in and out", "temperature", "balance the cells"]
    for i, c in enumerate(checks):
        kk = A(t, dur, 0.45 + i * 0.09, 0.53 + i * 0.09)
        y = 380 + i * 90
        tick(d, (1420, y), 20, OK, kk)
        write(d, (1460, y), c, 34, S.TXT, kk, "Bold", "lm")
    thermo(d, 900, 700, kc, 0.3 + 0.1 * math.sin(t))
    write(d, (530, 780), "four cells in series, slightly mismatched", 26, S.DIM, A(t, dur, 0.2, 0.28), "Regular", "mm")


# ======================================================================= chapter 6: ageing and safety
def s_sei(d, t, dur):
    S.chrome(d, "STEP 6 · AGEING AND SAFETY", "A crust that keeps growing", "The first charges build a thin film on the graphite, the SEI. It protects the cell but slowly grows, trapping lithium.", t, dur)
    k = A(t, dur, 0.02, 0.14)
    # a graphite particle (big circle) with a growing crust
    cx, cy, r = 560, 540, 185
    S.circle(d, (cx, cy), r, mix(S.BG, ANO, 0.35), ANO, 5, k)
    graphite(d, (cx - 150, cy - 120, cx + 150, cy + 120), k, 5)
    g = A(t, dur, 0.2, 0.9)
    th = 8 + 34 * g
    S.circle(d, (cx, cy), r + th, None, HOT, int(4 + 6 * g), A(t, dur, 0.15, 0.25))
    write(d, (cx, cy - r - th - 30), "SEI film", 34, HOT, A(t, dur, 0.2, 0.28), "Bold", "mm")
    write(d, (cx, 815), "graphite particle", 28, S.DIM, k, "Regular", "mm")
    # trapped lithium in the crust
    nt = int(10 * g)
    for i in range(nt):
        a = i * 0.63 + 0.4
        li(d, (cx + (r + th / 2) * math.cos(a), cy + (r + th / 2) * math.sin(a)), 1, r=10, col=mix(ION, S.DIM, 0.5))
    # capacity going down over the cycles
    kk = A(t, dur, 0.45, 0.55)
    x0, y0, w, h = 1050, 320, 700, 380
    axes(d, x0, y0, w, h, kk, "capacity", "charge cycles")
    trace(d, x0, y0, w, h, lambda u: 0.92 - 0.12 * u - 0.05 * u ** 3, A(t, dur, 0.5, 0.8), ION, 5)
    S.pill(d, (x0 + w - 110, y0 + 30), "illustration", 22, S.DIM, kk)
    write(d, (x0 + w / 2, y0 + h + 90), "lithium stuck in the crust can't carry charge", 28, S.TXT, A(t, dur, 0.78, 0.86), "Bold", "mm")


def s_stress(d, t, dur):
    S.chrome(d, "STEP 6 · AGEING AND SAFETY", "What speeds up ageing", "Heat, sitting full for a long time, very fast charging in the cold, and running right down to empty.", t, dur)
    items = [("heat", "speeds up the side reactions", HOT), ("sitting at 100%", "a high voltage stresses the cell", ION),
             ("fast charging in the cold", "risk of lithium plating", ELE), ("draining to empty", "deep discharges add wear", CAT)]
    for i, (a, b, c) in enumerate(items):
        kk = A(t, dur, 0.05 + i * 0.13, 0.15 + i * 0.13)
        col, row = i % 2, i // 2
        x, y = 170 + col * 810, 290 + row * 260
        sketch_box(d, (x, y, x + 760, y + 210), c, kk)
        write(d, (x + 40, y + 70), a, 42, c, kk, "Bold", "lm")
        write(d, (x + 40, y + 140), b, 32, S.TXT, (kk - 0.3) / 0.7, "Regular", "lm")
    S.pill(d, (W // 2, 820), "no 'memory effect' to worry about: partial charges are fine", 26, OK, A(t, dur, 0.7, 0.78))


def s_runaway(d, t, dur):
    S.chrome(d, "STEP 6 · AGEING AND SAFETY", "Thermal runaway", "If a cell is damaged or shorted, heat can trigger reactions that make more heat. That's why the BMS and the separator matter.", t, dur)
    k = A(t, dur, 0.02, 0.12)
    cx, cy, R = 600, 540, 210
    labels = [("heat", -90), ("reactions", 30), ("more heat", 150)]
    for i, (s, a) in enumerate(labels):
        kk = A(t, dur, 0.05 + i * 0.12, 0.15 + i * 0.12)
        p = (cx + R * math.cos(math.radians(a)), cy + R * math.sin(math.radians(a)))
        sketch_box(d, (p[0] - 130, p[1] - 45, p[0] + 130, p[1] + 45), HOT, kk)
        write(d, p, s, 34, HOT if i != 1 else S.TXT, kk, "Bold", "mm")
    for i in range(3):
        a0, a1 = -90 + i * 120 + 30, -90 + i * 120 + 90
        pts = [(cx + R * math.cos(math.radians(a)), cy + R * math.sin(math.radians(a))) for a in range(a0, a1 + 1, 6)]
        kk = A(t, dur, 0.15 + i * 0.12, 0.25 + i * 0.12)
        chalk(d, pts[:-1], HOT, kk, 4)
        if kk > 0.9: S.arrow(d, pts[-3], pts[-1], HOT, 4)
    flame(d, cx, cy + 10, 50, A(t, dur, 0.45, 0.55), t)
    reasons = [("crushed or punctured", None), ("internal short", None), ("overcharged", None), ("overheated", None)]
    write(d, (1400, 300), "common triggers", 34, S.TXT, A(t, dur, 0.5, 0.58), "Bold", "mm")
    for i, (r_, _) in enumerate(reasons):
        S.pill(d, (1400, 380 + i * 90), r_, 30, HOT, A(t, dur, 0.55 + i * 0.06, 0.62 + i * 0.06))
    write(d, (1400, 780), "a swollen battery: stop using it", 30, S.HILITE, A(t, dur, 0.82, 0.9), "Bold", "mm")


# ======================================================================= recap + end
def s_recap(d, t, dur):
    S.chrome(d, "RECAP", "What's really stored", "Lithium parked uphill. Ions inside, electrons outside. Charging pushes it back. BMS on guard. SEI slowly grows.", t, dur)
    rows = [("1", "five thin layers, soaked in electrolyte"), ("2", "lithium in graphite: high energy"),
            ("3", "discharge: ions inside, electrons through you"), ("4", "charge: steady current, then steady volts"),
            ("5", "series adds volts, parallel adds capacity"), ("6", "the SEI grows, heat speeds it up")]
    for i, (n, s) in enumerate(rows):
        kk = A(t, dur, 0.05 + i * 0.12, 0.15 + i * 0.12)
        col, row = i % 2, i // 2
        x, y = 140 + col * 830, 280 + row * 175
        sketch_box(d, (x, y, x + 800, y + 145), ION if i == 2 else S.LINE, kk)
        write(d, (x + 40, y + 72), n, 56, S.HILITE, kk, "Bold", "lm")
        write(d, (x + 100, y + 72), s, 32, S.TXT, (kk - 0.3) / 0.7, "Bold", "lm")


def s_end(d, t, dur):
    k = A(t, dur, 0.02, 0.14)
    write(d, (W // 2, 270), "NEXT EPISODE", 40, S.ACCENT, k, "Bold", "mm")
    write(d, (W // 2, 390), "Why don't satellites fall?", 96, S.TXT, A(t, dur, 0.08, 0.3), "Bold", "mm")
    write(d, (W // 2, 500), "they do. They just keep missing.", 50, S.HILITE, A(t, dur, 0.26, 0.5), "Bold", "mm")
    ke = A(t, dur, 0.35, 0.5)
    cx, cy = 960, 720
    S.circle(d, (cx, cy), 80, mix(S.BG, S.BLUE, 0.5), S.LINE, 4, ke)
    n = 40
    chalk(d, [(cx + 220 * math.cos(2 * math.pi * i / n), cy + 110 * math.sin(2 * math.pi * i / n)) for i in range(n + 1)], S.DIM, ke, 3)
    a = t * 1.2
    S.circle(d, (cx + 220 * math.cos(a), cy + 110 * math.sin(a)), 14, ION, None, 3, ke)
    write(d, (W // 2, 900), "Subscribe so you don't miss it", 40, S.DIM, A(t, dur, 0.55, 0.7), "Regular", "mm")


# ======================================================================= scenes + narration
SCENES = [
    ("01_hook", s_hook, 14), ("02_cover", s_cover, 14),
    ("03_layers", s_layers, 16), ("04_roll", s_roll, 16), ("05_electrolyte", s_electrolyte, 16),
    ("06_whyli", s_whyli, 16), ("07_hill", s_hill, 16), ("08_split", s_split, 16),
    ("09_discharge", s_discharge, 16), ("10_balance", s_balance, 16), ("11_voltage", s_voltage, 16), ("12_chem", s_chem, 16),
    ("13_charge", s_charge, 16), ("14_graphite", s_graphite, 16), ("15_cccv", s_cccv, 16), ("16_fast", s_fast, 16),
    ("17_series", s_series, 16), ("18_energy", s_energy, 16), ("19_bms", s_bms, 16),
    ("20_sei", s_sei, 16), ("21_stress", s_stress, 16), ("22_runaway", s_runaway, 16),
    ("23_recap", s_recap, 16), ("24_end", s_end, 8),
]

NARRATION = {
 "01_hook": "Here's a surprise. When you charge your phone, you're not filling a tank with electricity. Nothing in there is stored as a pool of charge. Instead, you're moving lithium to a high-energy place, and when you use the phone, you let it fall back. So what's really going on inside?",
 "02_cover": "Right. Here's the plan. First, what's inside a cell. Then, why lithium, of all things. Then we'll follow a discharge, and a charge. After that, how cells become packs. And finally, why batteries age, and what makes them dangerous.",
 "03_layers": "Step one: inside the cell. Slice one open, and you find five very thin layers. A copper foil, coated with graphite: that's the negative electrode. A porous plastic separator. A positive electrode made of a lithium metal oxide, coated on aluminium foil. And everything is soaked in a liquid called the electrolyte.",
 "04_roll": "Those layers are long and thin, so they're wound up into a tight spiral, nicknamed a jelly roll, or stacked like sheets of paper. Then they're sealed into a metal can, or a flat foil pouch. A common cylinder, called an eighteen six fifty, is eighteen millimetres wide and sixty-five millimetres long. Phones usually use flat pouch cells.",
 "05_electrolyte": "Now, the separator and the electrolyte do something crucial. The electrolyte is a lithium salt dissolved in organic solvents, which, by the way, are flammable. It lets lithium ions drift through it. But it does not conduct electrons. And the separator keeps the two electrodes from touching. Remember that rule. Ions can pass. Electrons can't.",
 "06_whyli": "Step two: why lithium? Three reasons. It's the lightest metal, so you get more energy per kilogram. It gives up its outer electron very easily, which means a high voltage per cell. And its ion is tiny, small enough to slip in between layers of atoms in both electrodes.",
 "07_hill": "Think of it as a hill. Lithium sitting between the graphite sheets is high in energy. Lithium sitting in the metal oxide is much lower. So a charged battery is really lithium parked at the top of the hill. Discharging lets it roll down, releasing energy. Charging pushes it back up.",
 "08_split": "Now, here's the clever bit. To get downhill, each lithium atom has to split up. The ion can travel the short way, through the electrolyte. But the electron isn't allowed through. Its only route is the long way round: out through the copper foil, along the wire, through your device, and back in the other side. That trip is the useful work.",
 "09_discharge": "Step three: discharging. Connect a load, and the lithium starts rolling downhill. Ions leave the graphite, drift across the separator, and tuck themselves into the metal oxide. At the same time, electrons stream out of the negative side, through your bulb or your phone, and into the positive side.",
 "10_balance": "And these two flows are always in step. For every lithium ion that crosses inside the cell, one electron crosses outside, through the wire. That keeps both electrodes electrically balanced. It also means that if you cut the wire, the ions stop too. That's why a battery can sit on a shelf for months and keep most of its charge.",
 "11_voltage": "As it empties, the voltage changes. A typical phone-type cell starts at about four point two volts when full. It spends most of its life somewhere around three point six to three point seven. Then, near empty, it drops quickly. Devices usually stop at around three volts, or a little higher, because going much lower can damage the cell. So zero percent isn't truly empty.",
 "12_chem": "And lithium-ion isn't one battery: it's a family. The metal oxide sets much of the voltage and behaviour. Lithium cobalt oxide is common in phones and laptops. Nickel manganese cobalt is used in many electric cars. And lithium iron phosphate runs at a lower voltage, around three point two volts, but tends to last longer and handle heat better.",
 "13_charge": "Step four: charging. Now we run everything backwards. The charger acts like a pump. It pulls electrons out of the positive side and pushes them into the negative side. Lithium ions follow, leaving the metal oxide, drifting back across the separator, and squeezing in between the graphite sheets, back up the hill.",
 "14_graphite": "Graphite is made of flat sheets of carbon atoms, stacked like the pages of a book. Lithium slides in between the pages. This is called intercalation. When the graphite is completely full, there's at most about one lithium atom for every six carbon atoms, written L i C six. The sheets spread apart slightly as the lithium moves in.",
 "15_cccv": "Chargers do this in two phases. First comes constant current: a steady flow of charge, while the voltage climbs. Once the cell reaches its limit, often four point two volts, the charger switches to constant voltage. It holds the voltage there, and the current gradually tapers off. That's why the last twenty percent or so takes longer.",
 "16_fast": "Why not just push harder? Because lithium needs time to slip in between the sheets. Push it in too fast, especially when the cell is cold, and lithium can pile up on the surface of the graphite as metal. That's called lithium plating. It wastes lithium, and in bad cases it can cause internal shorts. So fast charging slows down as the cell fills.",
 "17_series": "Step five: cells into packs. One cell only gives a few volts. Connect cells in series, end to end, and their voltages add: three cells give around eleven volts. Connect them in parallel, side by side, and the voltage stays the same, but the capacity adds up. Real packs use both, to get the voltage and the capacity they need.",
 "18_energy": "This is also why milliamp-hours can mislead you. Capacity in milliamp-hours measures charge. Energy is charge times voltage, in watt-hours. For example, four thousand milliamp-hours, at three point eight five volts, is about fifteen watt-hours. A laptop pack is often forty to a hundred watt-hours. An electric car holds tens of kilowatt-hours, in hundreds to thousands of cells.",
 "19_bms": "With that many cells, something has to keep watch: the battery management system. It measures each cell's voltage, the current going in and out, and the temperature. If anything goes out of range, it can stop charging or disconnect the pack. It also balances the cells, so that no single cell gets overcharged while the others catch up.",
 "20_sei": "Step six: ageing and safety. During the very first charges, a little electrolyte reacts on the graphite surface and forms a thin film called the S E I, the solid electrolyte interphase. It's actually useful: it protects the electrolyte from further damage. But it keeps growing slowly, and every lithium atom trapped in it can no longer carry charge. Capacity slowly fades.",
 "21_stress": "Some things speed that ageing up. Heat is the big one, because it speeds up the side reactions. Sitting at a hundred percent for long periods stresses the cell too. So does very fast charging in the cold, and regularly draining it right down to empty. The good news: lithium-ion cells have no real memory effect, so partial top-ups are fine.",
 "22_runaway": "Finally, safety. If a cell is crushed, punctured, overcharged, or overheated, the separator can fail, or the materials can start to break down, releasing heat. That heat speeds up more reactions, which release more heat. That's thermal runaway, and with a flammable electrolyte it can lead to fire. That's why the B M S matters, and why a swollen battery should never be used.",
 "23_recap": "Right, let's recap. A cell is five thin layers soaked in electrolyte. Lithium in graphite is high in energy. Discharging lets it fall back: ions inside, electrons through your device. Charging pushes it back up, with constant current, then constant voltage. Series adds volts, parallel adds capacity, and the B M S keeps watch. And over time, the S E I slowly grows.",
 "24_end": "Next episode: why don't satellites fall back to Earth? The surprising answer is: they do. They just keep missing. Thanks for watching, and subscribe, so you don't miss it.",
}
OUTPUT = "how_lithium_ion_batteries_work_ep17_narrated.mp4"


def render(name, fn, dur): S.render_to("ep17", name, fn, dur)


if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(S.preview("ep17", SCENES))
