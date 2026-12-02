"""Tech 101, episode 23: How does a microwave oven actually heat your food?  (chalk style, what-happens-if format)

Follow one press of START: power up (relay, transformer, high voltage), the magnetron (hot cathode,
magnets, resonant cavities), the metal box (12 cm waves, waveguide, reflections, standing waves,
turntable), shaking water (polar molecules, dielectric heating, the 'resonance' myth), into the food
(penetration depth, standing time, ice, power levels) and the door and safety (mesh, interlocks,
non-ionising, metal, superheated water).
Numbers are typical values or worked examples, labelled as such on screen.
"""
import math, sys
import style
from style import clamp, ease, prog, grow, mix
from ep4 import A, lerp, write, sketch_box, node, cross, tick, dots, trace
from ep20 import chalk, chalk_arrow, wave, baseline

S = style.get("chalk")
W, H, FPS = S.W, S.H, S.FPS
VOICE, SPEED, LANG = S.VOICE, S.SPEED, S.LANG

WAVE = S.ACCENT        # microwaves: chalk blue
HEAT = S.BAD           # heat: chalk pink
ELEC = S.EXTRA         # electricity / electrons: violet
OK = S.GOOD
HI = S.HILITE


# ======================================================================= drawing helpers
def oven(d, box, k, t=0.0, on=0.0, st=S, display=None, plate=True):
    """A generic microwave oven seen from the front: door window on the left, control panel on the right."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    win = (x0 + w * 0.07, y0 + h * 0.13, x0 + w * 0.66, y1 - h * 0.13)
    if k <= 0.01: return win
    sketch_box(d, box, st.LINE, k, 22, 6, st=st)
    px = x0 + w * 0.74
    chalk(d, [(px, y0 + 10), (px, y1 - 10)], st.LINE, k, 4, st)
    glow = mix(st.PANEL, HI, 0.28 * clamp(on))
    sketch_box(d, win, st.DIM, k, 14, 4, fill=glow, st=st)
    if plate:
        cx, cy = (win[0] + win[2]) / 2, win[3] - (win[3] - win[1]) * 0.16
        rw = (win[2] - win[0]) * 0.36
        pts = [(cx + rw * math.cos(a), cy + rw * 0.18 * math.sin(a)) for a in [i * math.pi / 18 for i in range(37)]]
        chalk(d, pts, st.DIM, k, 3, st)
    # control panel: display + buttons
    dx0, dx1 = px + w * 0.03, x1 - w * 0.03
    sketch_box(d, (dx0, y0 + h * 0.1, dx1, y0 + h * 0.24), st.DIM, k, 8, 3, fill=mix(st.BG, (0, 0, 0), 0.25), st=st)
    if display:
        write(d, ((dx0 + dx1) / 2, y0 + h * 0.17), display, int(h * 0.075), OK, k, "Bold", "mm", st=st)
    for r in range(3):
        for c in range(3):
            bx = dx0 + (dx1 - dx0) * (0.2 + 0.3 * c)
            by = y0 + h * (0.36 + 0.11 * r)
            st.circle(d, (bx, by), h * 0.03, None, st.DIM, 3, k)
    return win


def mug(d, cx, base, k, steam=0.0, t=0.0, st=S, s=1.0):
    if k <= 0.01: return
    w, hh = 60 * s, 80 * s
    chalk(d, [(cx - w, base - hh), (cx - w * 0.9, base), (cx + w * 0.9, base), (cx + w, base - hh)], st.TXT, k, 5, st)
    pts = [(cx + w + 22 * s * math.cos(a), base - hh * 0.55 + 22 * s * math.sin(a)) for a in [-math.pi / 2 + i * math.pi / 10 for i in range(11)]]
    chalk(d, pts, st.TXT, k, 5, st)
    if steam > 0.01:
        for j in (-1, 0, 1):
            pts = [(cx + j * 28 * s + 10 * s * math.sin(i * 0.6 + t * 4 + j), base - hh - 14 * s - i * 9 * s) for i in range(9)]
            chalk(d, pts, mix(st.BG, HEAT, 0.8), steam, 4, st)


MAG_C = (640, 590)
MAG_R = 230


def magnetron(d, k, t=0.0, c=MAG_C, R=MAG_R, glow=0.0, st=S, n=8):
    """Top-down cross-section: copper anode block with n keyhole cavities around a central bore, hot cathode in the middle."""
    if k <= 0.01: return
    cx, cy = c
    st.circle(d, (cx, cy), R, mix(st.BG, (200, 120, 70), 0.35), st.LINE, 5, k)   # copper block
    rb = R * 0.42
    d.ellipse([cx - rb, cy - rb, cx + rb, cy + rb], fill=st.fade(st.BG, k))
    st.circle(d, (cx, cy), rb, None, st.LINE, 4, k, shadow=False)
    for i in range(n):
        a = 2 * math.pi * i / n
        rc = R * 0.68
        hx, hy = cx + rc * math.cos(a), cy + rc * math.sin(a)
        ring = 0.5 + 0.5 * math.sin(t * 9 + i * math.pi)       # neighbouring cavities ring in opposite phase
        fill = mix(st.BG, WAVE, glow * ring * 0.8)
        d.ellipse([hx - R * 0.13, hy - R * 0.13, hx + R * 0.13, hy + R * 0.13], fill=st.fade(fill, k))
        st.circle(d, (hx, hy), R * 0.13, None, st.LINE, 3, k, shadow=False)
        # slot from the bore to the cavity
        sw = 0.07
        p = [(cx + rb * math.cos(a - sw), cy + rb * math.sin(a - sw)), (hx + R * 0.13 * math.cos(a - 1.2), hy + R * 0.13 * math.sin(a - 1.2))]
        q = [(cx + rb * math.cos(a + sw), cy + rb * math.sin(a + sw)), (hx + R * 0.13 * math.cos(a + 1.2), hy + R * 0.13 * math.sin(a + 1.2))]
        d.polygon([p[0], p[1], q[1], q[0]], fill=st.fade(fill if glow > 0 else st.BG, k))
    rk = R * 0.09
    d.ellipse([cx - rk, cy - rk, cx + rk, cy + rk], fill=st.fade(mix(st.BG, HI, 0.9), k))


def electron(d, p, k, st=S, r=7):
    if k > 0.01: d.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=st.fade(ELEC, k))


def spokes(d, t, k, c=MAG_C, R=MAG_R, st=S, n=4):
    """Rotating 'spokes' of electron cloud between the cathode and the anode."""
    if k <= 0.01: return
    cx, cy = c
    rk, rb = R * 0.1, R * 0.4
    for j in range(n):
        base = 2 * math.pi * j / n + t * 1.6
        for i in range(14):
            u = i / 13
            r = rk + (rb - rk) * u
            a = base + 0.9 * u
            for off in (-0.12, 0.0, 0.12):
                electron(d, (cx + r * math.cos(a + off * (0.4 + u)), cy + r * math.sin(a + off * (0.4 + u))), k * (0.5 + 0.5 * u), st, 4)


def h2o(d, c, ang, s, k, st=S, labels=False):
    """A water molecule: big oxygen, two hydrogens at about 104.5 degrees. ang = direction the + end points."""
    if k <= 0.01: return
    cx, cy = c
    half = math.radians(104.5 / 2)
    for sgn in (-1, 1):
        a = ang + sgn * half
        hx, hy = cx + 46 * s * math.cos(a), cy + 46 * s * math.sin(a)
        chalk(d, [(cx, cy), (hx, hy)], st.LINE, k, max(2, int(4 * s)), st)
        st.circle(d, (hx, hy), 18 * s, mix(st.BG, HEAT, 0.7), st.LINE, max(2, int(3 * s)), k, shadow=False)
        if labels:
            write(d, (hx + 34 * s * math.cos(a), hy + 34 * s * math.sin(a)), "+", int(40 * s), HEAT, k, "Bold", "mm", st=st)
    st.circle(d, (cx, cy), 32 * s, mix(st.BG, WAVE, 0.75), st.LINE, max(2, int(3 * s)), k, shadow=False)
    if labels:
        write(d, (cx - 58 * s * math.cos(ang), cy - 58 * s * math.sin(ang)), "-", int(48 * s), WAVE, k, "Bold", "mm", st=st)


def field_arrows(d, x0, x1, y0, y1, direction, k, st=S, col=None):
    """Vertical lines of electric field; direction +1 = pointing down, -1 = up; magnitude scales arrow length."""
    if k <= 0.01: return
    col = col or HI
    for i in range(5):
        x = x0 + (x1 - x0) * (i + 0.5) / 5
        L = (y1 - y0) * 0.38 * abs(direction)
        if L < 8: continue
        ym = (y0 + y1) / 2
        a, b = (x, ym - L * direction / abs(direction)), (x, ym + L * direction / abs(direction))
        st.arrow(d, a, b, col, 4, k)


def food_xs(d, box, k, depth_k=0.0, cond=0.0, st=S):
    """Cross-section of a lump of food: heated rim (depth_k) and heat soaking inwards (cond)."""
    if k <= 0.01: return
    x0, y0, x1, y1 = box
    rings = 18
    for i in range(rings):
        u = i / (rings - 1)                       # 0 = outside, 1 = centre
        direct = math.exp(-u * 4.2) * depth_k
        soaked = cond * 0.55 * (1 - u * 0.6)
        hot = clamp(max(direct, soaked * depth_k))
        col = mix(mix(st.BG, WAVE, 0.35), HEAT, hot)
        ix = (x1 - x0) / 2 * u * 0.95
        iy = (y1 - y0) / 2 * u * 0.95
        d.rounded_rectangle([x0 + ix, y0 + iy, x1 - ix, y1 - iy], max(6, 80 - 70 * u), fill=st.fade(col, k))
    pts = st._rr_points(box, 80)
    chalk(d, pts + [pts[0]], st.LINE, k, 5, st)


def door_mesh(d, box, k, st=S, hole=14, gap=30):
    if k <= 0.01: return
    x0, y0, x1, y1 = box
    d.rectangle(box, fill=st.fade(mix(st.BG, st.DIM, 0.45), k))
    y = y0 + gap / 2
    row = 0
    while y < y1 - gap / 3:
        x = x0 + gap / 2 + (gap / 2 if row % 2 else 0)
        while x < x1 - gap / 3:
            d.ellipse([x - hole / 2, y - hole / 2, x + hole / 2, y + hole / 2], fill=st.fade(st.BG, k))
            x += gap
        y += gap * 0.87
        row += 1


def tri_box(d, box, k, st=S):
    """Side cross-section of the oven used in step 3: cooking cavity on the left, magnetron + waveguide on the right."""
    x0, y0, x1, y1 = box
    chalk(d, [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)], st.LINE, k, 6, st)


# ======================================================================= chapter 0
def s_hook(d, t, dur):
    S.chrome(d, "", "", "Press START. A wave that wiggles about 2.45 billion times a second shakes the water in your food.", t, dur)
    k = A(t, dur, 0.0, 0.14)
    left = max(0, 30 - int(t * 30 / dur))
    on = A(t, dur, 0.12, 0.2)
    win = oven(d, (150, 300, 1050, 820), k, t, on, display=f"0:{left:02d}")
    mug(d, (win[0] + win[2]) / 2, win[3] - 60, k, A(t, dur, 0.3, 0.5), t)
    kn = A(t, dur, 0.35, 0.5)
    write(d, (1460, 380), "2,450,000,000", 76, HI, kn, "Bold", "mm")
    write(d, (1460, 460), "wiggles per second", 40, S.TXT, A(t, dur, 0.42, 0.52), "Bold", "mm")
    wave(d, 1180, 580, 560, 50, 6, -t * 10, WAVE, A(t, dur, 0.45, 0.6), 4)
    write(d, (W // 2, 160), "Press START. Then what?", 60, HI, A(t, dur, 0.62, 0.74), "Bold", "mm")
    S.pill(d, (1460, 700), "the waves are invisible: no glow", 24, S.DIM, A(t, dur, 0.55, 0.62))


def s_cover(d, t, dur):
    S.chrome(d, "", "Follow one press of START", "Power up. The magnetron. The metal box. Shaking water. Into the food. The door and safety.", t, dur)
    steps = [("1", "power up"), ("2", "the magnetron"), ("3", "the metal box"),
             ("4", "shaking water"), ("5", "into the food"), ("6", "door and safety")]
    for i, (n, s) in enumerate(steps):
        kk = A(t, dur, 0.05 + i * 0.1, 0.15 + i * 0.1)
        col, row = i % 3, i // 3
        x, y = 170 + col * 540, 290 + row * 260
        sketch_box(d, (x, y, x + 480, y + 200), WAVE if i == 1 else S.LINE, kk)
        write(d, (x + 40, y + 70), n, 64, HI, kk, "Bold", "lm")
        write(d, (x + 110, y + 100), s, 40, S.TXT, (kk - 0.3) / 0.7, "Bold", "lm")


# ======================================================================= chapter 1: power up
def s_start(d, t, dur):
    S.chrome(d, "STEP 1 · POWER UP", "A switch clicks", "The control board closes a relay. The fan, light and turntable start, and the high-voltage transformer gets power.", t, dur)
    k1 = A(t, dur, 0.02, 0.12)
    node(d, (130, 470, 410, 610), "wall socket", S.TXT, k1, "mains AC", 34)
    k2 = A(t, dur, 0.1, 0.2)
    node(d, (520, 470, 820, 610), "control board", HI, k2, "your START press", 34)
    chalk_arrow(d, (414, 540), (516, 540), S.LINE, k2, 4)
    k3 = A(t, dur, 0.22, 0.32)
    sketch_box(d, (930, 470, 1150, 610), S.LINE, k3)
    write(d, (1040, 500), "relay", 34, S.TXT, k3, "Bold", "mm")
    sw = A(t, dur, 0.32, 0.4)
    chalk(d, [(975, 575), (1010, 575)], S.LINE, k3, 4)
    chalk(d, [(1070, 575), (1105, 575)], S.LINE, k3, 4)
    ang = math.radians(-35 * (1 - sw))
    chalk(d, [(1010, 575), (1010 + 62 * math.cos(ang), 575 + 62 * math.sin(ang))], HI if sw > 0.9 else S.LINE, k3, 5)
    chalk_arrow(d, (824, 540), (926, 540), S.LINE, k3, 4)
    outs = [(330, "fan + light", S.TXT), (540, "turntable motor", S.TXT), (750, "high-voltage transformer", ELEC)]
    for i, (y, lab, col) in enumerate(outs):
        kk = A(t, dur, 0.42 + i * 0.1, 0.52 + i * 0.1)
        chalk_arrow(d, (1154, 540), (1300, y), col, kk, 4)
        node(d, (1310, y - 60, 1800, y + 60), lab, col, kk, None, 34)
        if sw > 0.95: dots(d, (1154, 540), (1300, y), t, col, 3, 0.6, 6, kk)
    if sw > 0.95:
        dots(d, (414, 540), (516, 540), t, ELEC, 2, 0.6, 6, 1)
        dots(d, (824, 540), (926, 540), t, ELEC, 2, 0.6, 6, 1)


def coil(d, x, y0, y1, k, col, st=S, side=1):
    pts = []
    n = 7
    for i in range(n * 8 + 1):
        u = i / (n * 8)
        pts.append((x + side * 22 * abs(math.sin(u * n * math.pi)), y0 + (y1 - y0) * u))
    chalk(d, pts, col, k, 4, st)


def s_hv(d, t, dur):
    S.chrome(d, "STEP 1 · POWER UP", "Thousands of volts", "A transformer steps the mains up to around 2,000 volts. A capacitor and diode roughly double it. Typical values.", t, dur)
    k = A(t, dur, 0.02, 0.12)
    write(d, (250, 330), "mains", 36, S.TXT, k, "Bold", "mm")
    write(d, (250, 375), "230 V or 120 V", 28, S.DIM, k, "Regular", "mm")
    wave(d, 130, 470, 240, 28, 2, -t * 4, ELEC, k, 4)
    kt = A(t, dur, 0.12, 0.28)
    coil(d, 470, 380, 560, kt, S.TXT, side=-1)
    chalk(d, [(505, 370), (505, 570)], S.DIM, kt, 6)
    chalk(d, [(525, 370), (525, 570)], S.DIM, kt, 6)
    coil(d, 560, 340, 600, kt, ELEC, side=1)
    write(d, (515, 640), "transformer", 30, S.TXT, kt, "Bold", "mm")
    chalk_arrow(d, (380, 470), (440, 470), S.LINE, kt, 4)
    k2 = A(t, dur, 0.3, 0.42)
    write(d, (790, 330), "≈ 2,000 V", 40, ELEC, k2, "Bold", "mm")
    wave(d, 650, 470, 280, 70, 2, -t * 4, ELEC, k2, 4)
    chalk_arrow(d, (600, 470), (640, 470), S.LINE, k2, 4)
    k3 = A(t, dur, 0.45, 0.58)
    # capacitor + diode
    chalk(d, [(990, 470), (1050, 470)], S.LINE, k3, 4)
    chalk(d, [(1050, 410), (1050, 530)], S.TXT, k3, 6)
    chalk(d, [(1075, 410), (1075, 530)], S.TXT, k3, 6)
    chalk(d, [(1075, 470), (1140, 470)], S.LINE, k3, 4)
    chalk(d, [(1140, 430), (1140, 510), (1200, 470), (1140, 430)], S.TXT, k3, 5)
    chalk(d, [(1200, 430), (1200, 510)], S.TXT, k3, 6)
    chalk(d, [(1200, 470), (1260, 470)], S.LINE, k3, 4)
    write(d, (1125, 600), "capacitor + diode", 30, S.TXT, k3, "Bold", "mm")
    k4 = A(t, dur, 0.6, 0.7)
    write(d, (1460, 330), "≈ 4,000 V", 48, HI, k4, "Bold", "mm")
    write(d, (1460, 380), "to the magnetron", 28, S.DIM, k4, "Regular", "mm")
    chalk_arrow(d, (1270, 470), (1650, 470), HI, k4, 6)
    kw = A(t, dur, 0.74, 0.84)
    sketch_box(d, (330, 700, 1590, 820), HEAT, kw)
    write(d, (960, 740), "the capacitor can stay charged after unplugging", 32, HEAT, kw, "Bold", "mm")
    write(d, (960, 785), "never open up a microwave oven", 28, S.TXT, (kw - 0.3) / 0.7, "Bold", "mm")
    S.pill(d, (1640, 260), "typical, varies by model", 22, S.DIM, A(t, dur, 0.35, 0.42))


# ======================================================================= chapter 2: the magnetron
def s_magparts(d, t, dur):
    S.chrome(d, "STEP 2 · THE MAGNETRON", "A vacuum tube with magnets", "Inside: a hot cathode in the middle, a copper block with cavities around it, and strong magnets above and below.", t, dur)
    k = A(t, dur, 0.02, 0.2)
    magnetron(d, k, t)
    kc = A(t, dur, 0.25, 0.35)
    chalk_arrow(d, (1030, 360), (MAG_C[0] + 20, MAG_C[1] - 14), HI, kc, 4)
    write(d, (1040, 345), "hot cathode: gives off electrons", 30, HI, kc, "Bold", "lm")
    ka = A(t, dur, 0.38, 0.48)
    chalk_arrow(d, (1030, 520), (MAG_C[0] + 150, MAG_C[1] - 80), S.TXT, ka, 4)
    write(d, (1040, 505), "copper block with cavities", 30, S.TXT, ka, "Bold", "lm")
    write(d, (1040, 545), "(the anode, positive)", 26, S.DIM, ka, "Regular", "lm")
    km = A(t, dur, 0.52, 0.62)
    for (mx, my) in ((MAG_C[0] - 50, MAG_C[1] + 40), (MAG_C[0] + 55, MAG_C[1] - 45), (MAG_C[0] - 40, MAG_C[1] - 60)):
        S.circle(d, (mx, my), 12, None, ELEC, 3, km, shadow=False)
        d.ellipse([mx - 3, my - 3, mx + 3, my + 3], fill=S.fade(ELEC, km))
    write(d, (1040, 680), "magnets above and below:", 30, ELEC, km, "Bold", "lm")
    write(d, (1040, 720), "field points out of the board", 26, S.DIM, km, "Regular", "lm")
    ke = A(t, dur, 0.66, 0.76)
    for i in range(6):
        a = i * 1.05 + t * 0.7
        r = MAG_R * (0.11 + 0.08 * ((t * 0.8 + i * 0.3) % 1))
        electron(d, (MAG_C[0] + r * math.cos(a), MAG_C[1] + r * math.sin(a)), ke)
    S.pill(d, (640, 860 - 20), "simplified top-down cut", 22, S.DIM, A(t, dur, 0.2, 0.26))


def s_spiral(d, t, dur):
    S.chrome(d, "STEP 2 · THE MAGNETRON", "Pulled out, bent sideways", "The voltage pulls electrons outwards. The magnetic field bends their paths, so they swirl round the gap.", t, dur)
    k = A(t, dur, 0.0, 0.08)
    magnetron(d, k, t)
    cx, cy = MAG_C
    # without the magnet: straight
    k1 = A(t, dur, 0.12, 0.3)
    for a in (0.3, 2.4, 4.4):
        chalk_arrow(d, (cx + 25 * math.cos(a), cy + 25 * math.sin(a)), (cx + 92 * math.cos(a), cy + 92 * math.sin(a)), mix(S.BG, ELEC, 0.6), k1 * (1 - A(t, dur, 0.38, 0.44)), 3)
    # with the magnet: curving paths
    k2 = A(t, dur, 0.42, 0.62)
    for j in range(4):
        base = j * math.pi / 2 + t * 0.9
        pts = []
        for i in range(30):
            u = i / 29
            r = 22 + 72 * math.sin(u * math.pi) * 0.95 + 2
            pts.append((cx + r * math.cos(base + 2.2 * u), cy + r * math.sin(base + 2.2 * u)))
        chalk(d, pts, ELEC, k2, 3)
        u = (t * 0.7 + j * 0.25) % 1
        r = 22 + 72 * math.sin(u * math.pi) * 0.95 + 2
        electron(d, (cx + r * math.cos(base + 2.2 * u), cy + r * math.sin(base + 2.2 * u)), k2)
    kt = A(t, dur, 0.2, 0.32)
    sketch_box(d, (1000, 330, 1800, 480), S.LINE, kt)
    write(d, (1040, 380), "voltage: pulls electrons outwards", 32, S.TXT, kt, "Bold", "lm")
    write(d, (1040, 430), "towards the positive copper", 28, S.DIM, kt, "Regular", "lm")
    kb = A(t, dur, 0.45, 0.55)
    sketch_box(d, (1000, 520, 1800, 670), ELEC, kb)
    write(d, (1040, 570), "magnet: pushes them sideways", 32, ELEC, kb, "Bold", "lm")
    write(d, (1040, 620), "so they curve round the gap", 28, S.DIM, kb, "Regular", "lm")
    S.pill(d, (1400, 740), "paths sketched, not to scale", 22, S.DIM, A(t, dur, 0.6, 0.66))


def bottle(d, cx, cy, k, t, st=S):
    pts = [(cx - 20, cy - 150), (cx - 20, cy - 90), (cx - 70, cy - 40), (cx - 70, cy + 110), (cx + 70, cy + 110), (cx + 70, cy - 40), (cx + 20, cy - 90), (cx + 20, cy - 150)]
    chalk(d, pts, st.LINE, k, 5, st)
    for i in range(3):
        u = (t * 0.9 + i / 3) % 1
        chalk(d, [(cx - 120 + 80 * u, cy - 175 - 6 * i), (cx - 40 + 80 * u, cy - 165 - 6 * i)], mix(st.BG, st.TXT, 1 - u), k, 3, st)
    wave(d, cx + 110, cy - 160, 180, 18, 3, -t * 10, WAVE, k, 3, st)


def s_resonate(d, t, dur):
    S.chrome(d, "STEP 2 · THE MAGNETRON", "Cavities that ring", "Swirling electrons sweep past the cavities and make them ring, like blowing across a bottle. Here, the note is 2.45 GHz.", t, dur)
    k = A(t, dur, 0.0, 0.08)
    gl = A(t, dur, 0.3, 0.5)
    magnetron(d, k, t, glow=gl)
    spokes(d, t, A(t, dur, 0.1, 0.25))
    cx, cy = MAG_C
    ka = A(t, dur, 0.55, 0.66)
    ax = cx + MAG_R * 0.68
    chalk(d, [(ax, cy), (ax + MAG_R * 0.32 + 30, cy), (ax + MAG_R * 0.32 + 30, 300)], HI, ka, 5)
    write(d, (ax + MAG_R * 0.32 + 50, 300), "antenna: out to the oven", 28, HI, ka, "Bold", "lm")
    kb = A(t, dur, 0.2, 0.34)
    bottle(d, 1340, 560, kb, t)
    write(d, (1340, 720), "blow across a bottle:", 30, S.TXT, kb, "Bold", "mm")
    write(d, (1340, 760), "it rings at one note", 28, S.DIM, kb, "Regular", "mm")
    kf = A(t, dur, 0.68, 0.78)
    sketch_box(d, (1480, 380, 1830, 560), WAVE, kf)
    write(d, (1655, 430), "2.45 GHz", 50, WAVE, kf, "Bold", "mm")
    write(d, (1655, 500), "microwaves", 30, S.TXT, (kf - 0.3) / 0.7, "Bold", "mm")
    S.pill(d, (1655, 620), "home ovens: often ~600–1,200 W", 22, S.DIM, A(t, dur, 0.8, 0.86))


# ======================================================================= chapter 3: the metal box
def s_wavelength(d, t, dur):
    S.chrome(d, "STEP 3 · THE METAL BOX", "How long is one wave?", "Wavelength = speed of light ÷ frequency. At 2.45 GHz, one wave is about 12 cm long: roughly a hand span.", t, dur)
    k = A(t, dur, 0.02, 0.2)
    x0, w = 220, 1480
    baseline(d, x0, 470, w, k)
    wave(d, x0, 470, w, 90, 3, -t * 1.5, WAVE, k, 6)
    kr = A(t, dur, 0.25, 0.38)
    # ruler bracket over one wavelength
    wl = w / 3
    ph = (t * 1.5) / (2 * math.pi) * wl
    xa = x0 + wl * 0.25 + (ph % wl) * 0  # fixed bracket
    chalk(d, [(x0 + wl, 640), (x0 + 2 * wl, 640)], HI, kr, 5)
    for x in (x0 + wl, x0 + 2 * wl):
        chalk(d, [(x, 615), (x, 665)], HI, kr, 5)
    write(d, (x0 + 1.5 * wl, 700), "one wave ≈ 12 cm", 40, HI, kr, "Bold", "mm")
    kf = A(t, dur, 0.45, 0.6)
    sketch_box(d, (300, 760, 1620, 850), S.LINE, kf)
    write(d, (960, 805), "300,000 km/s  ÷  2,450,000,000 per s  ≈  0.122 m", 34, S.TXT, (kf - 0.2) / 0.8, "Bold", "mm")
    S.pill(d, (1600, 300), "Wi-Fi uses the 2.4 GHz band too, at far lower power", 22, S.DIM, A(t, dur, 0.72, 0.8))


def s_waveguide(d, t, dur):
    S.chrome(d, "STEP 3 · THE METAL BOX", "A metal pipe for waves", "The antenna feeds the microwaves into a waveguide: a hollow metal duct that steers them into the cooking box.", t, dur)
    k = A(t, dur, 0.02, 0.16)
    box = (180, 300, 1180, 820)
    tri_box(d, box, k)
    write(d, (680, 780), "cooking box (metal walls)", 30, S.DIM, k, "Regular", "mm")
    # plate + food
    kf = A(t, dur, 0.1, 0.2)
    chalk(d, [(430, 700), (930, 700)], S.DIM, kf, 5)
    sketch_box(d, (560, 610, 800, 700), HEAT, kf, 30, 4, fill=mix(S.BG, HEAT, 0.3))
    write(d, (680, 655), "food", 28, S.TXT, kf, "Bold", "mm")
    # magnetron + waveguide on the right
    km = A(t, dur, 0.2, 0.32)
    sketch_box(d, (1420, 560, 1660, 760), S.LINE, km, 16, 5)
    write(d, (1540, 660), "magnetron", 30, S.TXT, km, "Bold", "mm")
    kg = A(t, dur, 0.32, 0.48)
    chalk(d, [(1180, 380), (1540, 380), (1540, 560)], S.LINE, kg, 6)
    chalk(d, [(1180, 460), (1460, 460), (1460, 560)], S.LINE, kg, 6)
    write(d, (1600, 350), "waveguide", 34, WAVE, kg, "Bold", "lm")
    write(d, (1600, 395), "a hollow metal duct", 26, S.DIM, kg, "Regular", "lm")
    chalk(d, [(1500, 560), (1500, 520)], HI, kg, 5)
    kw = A(t, dur, 0.5, 0.6)
    if kw > 0.01:
        for i in range(4):
            u = (t * 0.5 + i / 4) % 1
            if u < 0.45:
                y = 540 - (540 - 420) * (u / 0.45); x = 1500
                chalk(d, [(x - 26, y), (x + 26, y)], WAVE, kw, 4)
            else:
                x = 1500 - (1500 - 1180) * ((u - 0.45) / 0.55); y = 420
                chalk(d, [(x, y - 30), (x, y + 30)], WAVE, kw, 4)
    ko = A(t, dur, 0.62, 0.74)
    chalk(d, [(1180, 380), (1180, 460)], HI, ko, 8)
    write(d, (1150, 500), "covered opening", 26, HI, ko, "Bold", "rm")
    S.pill(d, (680, 260), "side view, simplified", 22, S.DIM, A(t, dur, 0.2, 0.26))


def reflect_path(x0, y0, x1, y1, start, vel, steps):
    pts = [start]
    x, y = start
    vx, vy = vel
    for _ in range(steps):
        tx = ((x1 - x) / vx) if vx > 0 else ((x0 - x) / vx)
        ty = ((y1 - y) / vy) if vy > 0 else ((y0 - y) / vy)
        tt = min(tx, ty)
        x, y = x + vx * tt, y + vy * tt
        pts.append((x, y))
        if tx < ty: vx = -vx
        else: vy = -vy
    return pts


def s_bounce(d, t, dur):
    S.chrome(d, "STEP 3 · THE METAL BOX", "Bouncing off the walls", "Metal walls reflect microwaves. The waves bounce around the box many times, until the food soaks them up.", t, dur)
    k = A(t, dur, 0.02, 0.14)
    box = (200, 300, 1240, 820)
    tri_box(d, box, k)
    sketch_box(d, (600, 640, 860, 760), HEAT, k, 30, 4, fill=mix(S.BG, HEAT, 0.25 + 0.4 * A(t, dur, 0.5, 0.9)))
    write(d, (730, 700), "food", 30, S.TXT, k, "Bold", "mm")
    pts = reflect_path(200, 300, 1240, 820, (1240, 380), (-1.0, 0.62), 9)
    kp = A(t, dur, 0.15, 0.6)
    chalk(d, pts, WAVE, kp, 4)
    write(d, (1300, 380), "in", 30, WAVE, k, "Bold", "lm")
    kt = A(t, dur, 0.62, 0.72)
    sketch_box(d, (1340, 420, 1800, 720), S.LINE, kt)
    write(d, (1570, 470), "metal walls", 34, WAVE, kt, "Bold", "mm")
    write(d, (1570, 515), "reflect", 30, S.TXT, (kt - 0.2) / 0.8, "Bold", "mm")
    write(d, (1570, 600), "watery food", 34, HEAT, (kt - 0.3) / 0.7, "Bold", "mm")
    write(d, (1570, 645), "absorbs", 30, S.TXT, (kt - 0.4) / 0.6, "Bold", "mm")
    S.pill(d, (720, 860 - 30), "one ray sketched; really, waves fill the box", 22, S.DIM, A(t, dur, 0.4, 0.46))


def s_standing(d, t, dur):
    S.chrome(d, "STEP 3 · THE METAL BOX", "Hot spots and cold spots", "Reflected waves overlap into a standing pattern. Strong spots and weak spots sit about half a wave apart: ≈ 6 cm.", t, dur)
    k = A(t, dur, 0.02, 0.14)
    x0, x1, ym = 260, 1660, 470
    chalk(d, [(x0, 300), (x0, 640)], S.LINE, k, 10)
    chalk(d, [(x1, 300), (x1, 640)], S.LINE, k, 10)
    write(d, (x0, 670), "wall", 26, S.DIM, k, "Regular", "mm")
    write(d, (x1, 670), "wall", 26, S.DIM, k, "Regular", "mm")
    halfwaves = 5
    kw = A(t, dur, 0.12, 0.35)
    amp = 110 * math.cos(t * 5)
    f = lambda u: math.sin(u * halfwaves * math.pi) * math.cos(t * 5)
    baseline(d, x0, ym, x1 - x0, kw)
    wave(d, x0, ym, x1 - x0, 110, 1, 0, WAVE, kw, 5, f=f)
    ke = A(t, dur, 0.3, 0.45)
    wave(d, x0, ym, x1 - x0, 110, 1, 0, mix(S.BG, WAVE, 0.35), ke, 2, f=lambda u: math.sin(u * halfwaves * math.pi))
    wave(d, x0, ym, x1 - x0, 110, 1, 0, mix(S.BG, WAVE, 0.35), ke, 2, f=lambda u: -math.sin(u * halfwaves * math.pi))
    kh = A(t, dur, 0.45, 0.6)
    seg = (x1 - x0) / halfwaves
    for i in range(halfwaves):
        cx = x0 + seg * (i + 0.5)
        S.circle(d, (cx, 740), 34, mix(S.BG, HEAT, 0.8), HEAT, 3, kh, shadow=False)
        write(d, (cx, 740), "hot", 24, S.BG, kh, "Bold", "mm")
        if i < halfwaves - 1:
            write(d, (x0 + seg * (i + 1), 740), "cold", 24, S.DIM, kh, "Bold", "mm")
    kb = A(t, dur, 0.62, 0.72)
    ya = 820
    xa, xb = x0 + seg * 1.5, x0 + seg * 2.5
    chalk(d, [(xa, ya), (xb, ya)], HI, kb, 5)
    for x in (xa, xb): chalk(d, [(x, ya - 18), (x, ya + 18)], HI, kb, 5)
    write(d, ((xa + xb) / 2 + 300, ya), "≈ 6 cm apart", 36, HI, kb, "Bold", "lm")
    S.pill(d, (1500, 260), "simplified: one direction only", 22, S.DIM, A(t, dur, 0.3, 0.36))


def s_turntable(d, t, dur):
    S.chrome(d, "STEP 3 · THE METAL BOX", "Why the plate turns", "The turntable carries food through the hot and cold spots, so it heats more evenly. Some ovens stir the waves instead.", t, dur)
    k = A(t, dur, 0.02, 0.14)
    cx, cy, R = 600, 570, 260
    hs = [(-150, -120), (-20, -160), (120, -90), (-180, 40), (40, 0), (170, 80), (-80, 150), (100, 190), (-210, -20)]
    for (hx, hy) in hs:
        d.ellipse([cx + hx - 40, cy + hy - 40, cx + hx + 40, cy + hy + 40], fill=S.fade(mix(S.BG, HEAT, 0.45), k))
    write(d, (cx, 270), "fixed hot spots (sketch)", 28, HEAT, k, "Bold", "mm")
    kp = A(t, dur, 0.15, 0.28)
    S.circle(d, (cx, cy), R, None, S.LINE, 5, kp, shadow=False)
    rot = t * 0.6
    for i in range(6):
        a = rot + i * math.pi / 3
        r = 150 if i % 2 else 90
        px, py = cx + r * math.cos(a), cy + r * math.sin(a)
        S.circle(d, (px, py), 26, mix(S.BG, S.TXT, 0.75), S.TXT, 3, kp, shadow=False)
    chalk_arrow(d, (cx + R * math.cos(-0.6), cy + R * math.sin(-0.6) - 30), (cx + R * math.cos(-0.1) + 20, cy + R * math.sin(-0.1) - 20), HI, kp, 5)
    ks = A(t, dur, 0.45, 0.58)
    sketch_box(d, (1060, 330, 1800, 560), S.LINE, ks)
    write(d, (1430, 380), "or: a stirrer fan", 34, S.TXT, ks, "Bold", "mm")
    for i in range(4):
        a = t * 3 + i * math.pi / 2
        chalk(d, [(1430, 480), (1430 + 60 * math.cos(a), 480 + 30 * math.sin(a))], WAVE, ks, 6)
    write(d, (1430, 535), "metal blades scatter the waves", 26, S.DIM, ks, "Regular", "mm")
    kc = A(t, dur, 0.65, 0.76)
    sketch_box(d, (1060, 610, 1800, 820), HI, kc)
    write(d, (1430, 660), "classic test: plate turned off,", 30, S.TXT, kc, "Bold", "mm")
    write(d, (1430, 705), "a bar of chocolate melts", 30, S.TXT, (kc - 0.2) / 0.8, "Bold", "mm")
    write(d, (1430, 750), "in spots a few cm apart", 30, HI, (kc - 0.35) / 0.65, "Bold", "mm")


# ======================================================================= chapter 4: shaking water
def s_dipole(d, t, dur):
    S.chrome(d, "STEP 4 · SHAKING WATER", "Water has two ends", "Water is slightly negative at the oxygen end, slightly positive at the hydrogen end. A field turns it.", t, dur)
    k = A(t, dur, 0.02, 0.16)
    h2o(d, (520, 560), -math.pi / 2 + 0.0, 2.6, k, labels=True)
    write(d, (520, 790), "a water molecule", 32, S.TXT, k, "Bold", "mm")
    kl = A(t, dur, 0.2, 0.32)
    write(d, (230, 700), "oxygen: slightly -", 28, WAVE, kl, "Bold", "lm")
    write(d, (700, 330), "hydrogens: slightly +", 28, HEAT, kl, "Bold", "lm")
    kf = A(t, dur, 0.4, 0.5)
    px0, px1 = 1150, 1750
    chalk(d, [(px0, 330), (px1, 330)], S.TXT, kf, 8)
    chalk(d, [(px0, 790), (px1, 790)], S.TXT, kf, 8)
    write(d, (px1 + 40, 330), "+", 48, HEAT, kf, "Bold", "mm")
    write(d, (px1 + 40, 790), "-", 56, WAVE, kf, "Bold", "mm")
    field_arrows(d, px0, px1, 350, 770, 1, A(t, dur, 0.45, 0.55), col=mix(S.BG, HI, 0.55))
    kr = A(t, dur, 0.55, 0.8)
    ang = lerp((0.6, 0), (-math.pi / 2, 0), ease(kr))[0]   # + end turns up towards the + plate
    h2o(d, (1450, 560), ang, 1.6, kf)
    write(d, (1450, 260 - 0), "in a field: it lines up", 30, HI, A(t, dur, 0.7, 0.78), "Bold", "mm")


def s_flip(d, t, dur):
    S.chrome(d, "STEP 4 · SHAKING WATER", "Flip, flip, flip", "The microwave's field reverses about 4.9 billion times a second. The molecules keep trying to turn round and keep up.", t, dur)
    k = A(t, dur, 0.02, 0.14)
    phase = math.sin(t * 2.2)          # slowed right down so we can see it
    sgn = 1 if phase >= 0 else -1
    ka = A(t, dur, 0.06, 0.16)
    S.arrow(d, (230, 560 + 160 * sgn), (230, 560 - 160 * sgn), HI, 7, ka)
    write(d, (230, 300 - 0), "field", 30, HI, ka, "Bold", "mm")
    import random
    rnd = random.Random(4)
    for r in range(4):
        for c in range(6):
            x, y = 450 + c * 150, 360 + r * 130
            jitter = rnd.uniform(-0.7, 0.7)
            lag = math.sin(t * 2.2 - 0.5)
            ang = (-math.pi / 2) * (1 if lag >= 0 else -1) * min(1, abs(lag) * 2) + jitter * 0.6 + 0.15 * math.sin(t * 7 + r + c)
            h2o(d, (x, y), ang, 0.85, A(t, dur, 0.04 + 0.01 * (r * 6 + c), 0.12 + 0.01 * (r * 6 + c)))
    kn = A(t, dur, 0.5, 0.6)
    sketch_box(d, (1400, 360, 1820, 600), S.LINE, kn)
    write(d, (1610, 410), "2.45 billion cycles", 32, S.TXT, kn, "Bold", "mm")
    write(d, (1610, 455), "= 4.9 billion flips", 32, HI, (kn - 0.2) / 0.8, "Bold", "mm")
    write(d, (1610, 500), "every second", 32, S.TXT, (kn - 0.3) / 0.7, "Bold", "mm")
    write(d, (1610, 560), "(shown hugely slowed)", 24, S.DIM, (kn - 0.4) / 0.6, "Regular", "mm")
    kt = A(t, dur, 0.68, 0.78)
    lvl = A(t, dur, 0.7, 0.98)
    sketch_box(d, (1580, 640, 1640, 830), S.LINE, kt, 26)
    d.rectangle([1592, 818 - 160 * lvl, 1628, 818], fill=S.fade(HEAT, kt))
    write(d, (1560, 740), "warmer", 30, HEAT, kt, "Bold", "rm")


def s_jostle(d, t, dur):
    S.chrome(d, "STEP 4 · SHAKING WATER", "Turning becomes heat", "Each molecule is tugged by its neighbours, so it can't follow smoothly. The jostling spreads out as random jiggling: heat.", t, dur)
    k = A(t, dur, 0.02, 0.14)
    cx, cy = 560, 560
    import random
    rnd = random.Random(9)
    hot = A(t, dur, 0.35, 0.8)
    for i in range(10):
        a = i * 2 * math.pi / 10
        r = 210 + 30 * (i % 2)
        jx = (8 + 16 * hot) * math.sin(t * (9 + i) + i)
        jy = (8 + 16 * hot) * math.cos(t * (8 + i) + 2 * i)
        h2o(d, (cx + r * math.cos(a) + jx, cy + r * math.sin(a) + jy), rnd.uniform(0, 6.28) + t * (1 + hot) * (1 if i % 2 else -1), 0.8, k)
    ang = -math.pi / 2 + 1.2 * math.sin(t * 3)
    h2o(d, (cx, cy), ang, 1.3, k)
    kb = A(t, dur, 0.2, 0.32)
    for i in range(10):
        a = i * 2 * math.pi / 10
        chalk(d, [(cx + 60 * math.cos(a), cy + 60 * math.sin(a)), (cx + 160 * math.cos(a), cy + 160 * math.sin(a))], mix(S.BG, S.DIM, 0.55), kb, 2)
    write(d, (cx, 860 - 30), "neighbours pull back", 30, S.DIM, kb, "Bold", "mm")
    kt = A(t, dur, 0.45, 0.55)
    sketch_box(d, (1060, 330, 1800, 560), HEAT, kt)
    write(d, (1430, 390), "dielectric heating", 38, HEAT, kt, "Bold", "mm")
    write(d, (1430, 445), "the field's energy ends up", 30, S.TXT, (kt - 0.2) / 0.8, "Bold", "mm")
    write(d, (1430, 490), "as random molecular motion", 30, S.TXT, (kt - 0.3) / 0.7, "Bold", "mm")
    ks = A(t, dur, 0.66, 0.76)
    sketch_box(d, (1060, 610, 1800, 800), S.LINE, ks)
    write(d, (1430, 660), "salty food: dissolved ions", 30, S.TXT, ks, "Bold", "mm")
    write(d, (1430, 705), "are pushed back and forth too,", 30, S.TXT, (ks - 0.2) / 0.8, "Bold", "mm")
    write(d, (1430, 750), "adding more heat", 30, HEAT, (ks - 0.3) / 0.7, "Bold", "mm")


def s_myth(d, t, dur):
    S.chrome(d, "STEP 4 · SHAKING WATER", "Myth: water's 'special' frequency", "False. Liquid water absorbs over a wide range of frequencies, and more strongly far above 2.45 GHz.", t, dur)
    k = A(t, dur, 0.02, 0.12)
    write(d, (420, 320), "\"2.45 GHz is the exact", 38, S.TXT, k, "Bold", "mm")
    write(d, (420, 370), "frequency of water\"", 38, S.TXT, k, "Bold", "mm")
    cross(d, (420, 345), 95, HEAT, A(t, dur, 0.14, 0.24))
    write(d, (420, 500), "MYTH", 64, HEAT, A(t, dur, 0.2, 0.28), "Bold", "mm")
    kg = A(t, dur, 0.3, 0.42)
    x0, y0, w, h = 900, 320, 860, 360
    chalk(d, [(x0, y0), (x0, y0 + h), (x0 + w, y0 + h)], S.DIM, kg, 3)
    write(d, (x0 + 12, y0 - 10), "how strongly liquid water absorbs", 24, S.DIM, kg, "Regular", "lb")
    write(d, (x0 + w, y0 + h + 40), "frequency (log scale)", 24, S.DIM, kg, "Regular", "rm")
    f = lambda u: 0.9 * math.exp(-((u - 0.72) / 0.32) ** 2) + 0.03
    trace(d, x0, y0, w, h, f, A(t, dur, 0.35, 0.55), WAVE, 6)
    km = A(t, dur, 0.55, 0.62)
    u24 = 0.2
    chalk(d, [(x0 + w * u24, y0 + 30), (x0 + w * u24, y0 + h)], HI, km, 4)
    write(d, (x0 + w * u24 + 14, y0 + 50), "2.45 GHz", 30, HI, km, "Bold", "lm")
    write(d, (x0 + w * 0.72, y0 + h - f(0.72) * h - 26), "much higher", 28, WAVE, km, "Bold", "mm")
    S.pill(d, (x0 + w - 140, y0 + h - 30), "shape only", 22, S.DIM, km)
    kw = A(t, dur, 0.66, 0.76)
    sketch_box(d, (150, 600, 800, 800), OK, kw)
    write(d, (475, 645), "why 2.45 GHz, then?", 32, OK, kw, "Bold", "mm")
    write(d, (475, 695), "a band set aside for heating", 28, S.TXT, (kw - 0.2) / 0.8, "Bold", "mm")
    write(d, (475, 740), "and it soaks in, not just the skin", 28, S.TXT, (kw - 0.3) / 0.7, "Bold", "mm")


# ======================================================================= chapter 5: into the food
def s_depth(d, t, dur):
    S.chrome(d, "STEP 5 · INTO THE FOOD", "Outside in, not inside out", "Microwaves fade as they go in. The outer layer heats directly; heat then creeps to the middle.", t, dur)
    k = A(t, dur, 0.02, 0.12)
    box = (240, 330, 900, 800)
    dk = A(t, dur, 0.15, 0.45)
    cd = A(t, dur, 0.55, 0.95)
    food_xs(d, box, k, dk, cd)
    for (a, b) in (((120, 565), (230, 565)), ((1020, 565), (910, 565)), ((570, 270), (570, 320))):
        chalk_arrow(d, a, b, WAVE, A(t, dur, 0.1, 0.2), 5)
    kl = A(t, dur, 0.4, 0.5)
    write(d, (570, 835), "cut through a lump of food", 28, S.DIM, k, "Regular", "mm")
    kc = A(t, dur, 0.55, 0.65)
    for (a, b) in (((320, 565), (460, 565)), ((820, 565), (680, 565)), ((570, 410), (570, 500))):
        chalk_arrow(d, a, b, HEAT, kc, 4)
    sketch_box(d, (1060, 330, 1800, 520), WAVE, kl)
    write(d, (1430, 380), "outer layer: heated directly", 32, WAVE, kl, "Bold", "mm")
    write(d, (1430, 430), "depth depends on the food", 28, S.TXT, (kl - 0.2) / 0.8, "Bold", "mm")
    write(d, (1430, 470), "(often around a centimetre or two)", 26, S.DIM, (kl - 0.3) / 0.7, "Regular", "mm")
    sketch_box(d, (1060, 560, 1800, 700), HEAT, kc)
    write(d, (1430, 610), "middle: heated by conduction", 32, HEAT, kc, "Bold", "mm")
    write(d, (1430, 655), "heat creeps inwards, slowly", 28, S.TXT, (kc - 0.2) / 0.8, "Bold", "mm")
    km = A(t, dur, 0.78, 0.86)
    write(d, (1430, 770), "\"cooks from the inside out\"", 30, S.TXT, km, "Bold", "mm")
    cross(d, (1430, 770), 40, HEAT, A(t, dur, 0.84, 0.9))


def s_stand(d, t, dur):
    S.chrome(d, "STEP 5 · INTO THE FOOD", "Why 'stir and let it stand'", "Straight out of the oven, the edges are hot and the middle lags. A minute standing, or a stir, lets the heat even out.", t, dur)
    k = A(t, dur, 0.02, 0.12)
    x0, y0, w, h = 260, 320, 1100, 420
    chalk(d, [(x0, y0), (x0, y0 + h), (x0 + w, y0 + h)], S.DIM, k, 3)
    write(d, (x0 + 12, y0 - 10), "temperature", 26, S.DIM, k, "Regular", "lb")
    write(d, (x0, y0 + h + 40), "edge", 26, S.DIM, k, "Regular", "mm")
    write(d, (x0 + w / 2, y0 + h + 40), "middle", 26, S.DIM, k, "Regular", "mm")
    write(d, (x0 + w, y0 + h + 40), "edge", 26, S.DIM, k, "Regular", "mm")
    s = A(t, dur, 0.45, 0.85)
    f0 = lambda u: 0.15 + 0.75 * (abs(u - 0.5) * 2) ** 2.2
    f1 = lambda u: (1 - s) * f0(u) + s * (0.5 + 0.08 * (abs(u - 0.5) * 2) ** 2)
    trace(d, x0, y0, w, h, f0, A(t, dur, 0.1, 0.35), mix(S.BG, HEAT, 0.45), 3)
    trace(d, x0, y0, w, h, f1 if s > 0 else f0, A(t, dur, 0.1, 0.35), HEAT, 6)
    write(d, (x0 + w / 2, y0 + h - f0(0.5) * h - 40), "cool middle", 30, WAVE, A(t, dur, 0.3, 0.38), "Bold", "mm")
    kk = A(t, dur, 0.45, 0.55)
    sketch_box(d, (1460, 360, 1820, 640), OK, kk)
    write(d, (1640, 410), "standing time", 34, OK, kk, "Bold", "mm")
    write(d, (1640, 470), "heat spreads", 30, S.TXT, (kk - 0.2) / 0.8, "Bold", "mm")
    write(d, (1640, 510), "from hot edges", 30, S.TXT, (kk - 0.3) / 0.7, "Bold", "mm")
    write(d, (1640, 550), "to the middle", 30, S.TXT, (kk - 0.4) / 0.6, "Bold", "mm")
    S.pill(d, (x0 + w - 120, y0 + 10), "illustration", 22, S.DIM, A(t, dur, 0.2, 0.26))


def ice_lattice(d, c, k, st=S):
    cx, cy = c
    for r in range(3):
        for q in range(4):
            x = cx - 180 + q * 120 + (60 if r % 2 else 0)
            y = cy - 120 + r * 110
            h2o(d, (x, y), -math.pi / 2 + (0.5 if (r + q) % 2 else -0.5), 0.7, k, st)
            if q < 3: chalk(d, [(x + 28, y), (x + 92, y)], mix(st.BG, st.DIM, 0.6), k, 2, st)


def s_ice(d, t, dur):
    S.chrome(d, "STEP 5 · INTO THE FOOD", "Why defrosting is tricky", "In ice, molecules are locked in a crystal and can barely turn, so ice heats slowly. Thawed patches heat fast and run ahead.", t, dur)
    k = A(t, dur, 0.02, 0.14)
    sketch_box(d, (130, 290, 900, 640), WAVE, k)
    write(d, (515, 330), "ice: locked in place", 34, WAVE, k, "Bold", "mm")
    ice_lattice(d, (515, 500), k)
    k2 = A(t, dur, 0.2, 0.32)
    sketch_box(d, (1020, 290, 1790, 640), HEAT, k2)
    write(d, (1405, 330), "liquid water: free to turn", 34, HEAT, k2, "Bold", "mm")
    for i in range(7):
        x = 1120 + (i % 4) * 170 + (60 if i >= 4 else 0)
        y = 440 + (i // 4) * 130
        h2o(d, (x, y), t * (2 + i * 0.3) + i, 0.8, k2)
    k3 = A(t, dur, 0.5, 0.62)
    write(d, (300, 730), "frozen block:", 32, S.TXT, k3, "Bold", "lm")
    bars = [("frozen part", 0.15, WAVE), ("thawed patch", 0.85, HEAT)]
    for i, (lab, lv, col) in enumerate(bars):
        y = 710 + i * 70
        kk = A(t, dur, 0.55 + i * 0.1, 0.7 + i * 0.1)
        write(d, (800, y), lab, 30, col, kk, "Bold", "rm")
        d.rectangle([830, y - 20, 830 + 700 * lv * kk, y + 20], fill=S.fade(mix(S.BG, col, 0.7), kk))
    write(d, (1560, 780), "runs ahead", 30, HEAT, A(t, dur, 0.72, 0.8), "Bold", "lm")


def s_power(d, t, dur):
    S.chrome(d, "STEP 5 · INTO THE FOOD", "What 'power level' means", "Often the magnetron is just on or off. Lower power = off for part of each cycle, often several seconds long.", t, dur)
    k = A(t, dur, 0.02, 0.12)
    rows = [("100%", 1.0), ("50%", 0.5), ("30%", 0.3)]
    x0, w = 420, 1200
    cyc = w / 4
    for i, (lab, duty) in enumerate(rows):
        kk = A(t, dur, 0.06 + i * 0.12, 0.2 + i * 0.12)
        y = 360 + i * 140
        write(d, (x0 - 40, y), lab, 44, HI, kk, "Bold", "rm")
        pts = []
        for c in range(4):
            xa = x0 + c * cyc
            xb = xa + cyc * duty
            pts += [(xa, y + 40), (xa, y - 30), (xb, y - 30), (xb, y + 40)]
        pts.append((x0 + w, y + 40))
        chalk(d, pts, WAVE, kk, 5)
    write(d, (x0 + w + 40, 360), "on", 28, WAVE, A(t, dur, 0.2, 0.26), "Bold", "lm")
    kx = A(t, dur, 0.45, 0.52)
    xa = x0 + (t / dur) * w
    chalk(d, [(xa, 300), (xa, 680)], mix(S.BG, S.TXT, 0.5), kx, 2)
    write(d, (x0 + w / 2, 720), "time  (example cycles)", 26, S.DIM, kx, "Regular", "mm")
    kk = A(t, dur, 0.6, 0.72)
    sketch_box(d, (300, 760, 1100, 840), S.LINE, kk)
    write(d, (700, 800), "the same idea as P W M (episode 6), only slower", 28, S.TXT, kk, "Bold", "mm")
    S.pill(d, (1460, 800), "inverter ovens can turn power down smoothly", 22, OK, A(t, dur, 0.76, 0.84))


# ======================================================================= chapter 6: door and safety
def s_mesh(d, t, dur):
    S.chrome(d, "STEP 6 · DOOR AND SAFETY", "A window that blocks microwaves", "The door's metal mesh has holes of a few millimetres. 12 cm microwaves can't get through. Light's tiny waves can.", t, dur)
    k = A(t, dur, 0.02, 0.14)
    mx0, mx1 = 860, 1000
    door_mesh(d, (mx0, 300, mx1, 820), k)
    write(d, (930, 850), "door mesh", 28, S.DIM, k, "Bold", "mm")
    kw = A(t, dur, 0.15, 0.3)
    write(d, (420, 330), "microwaves ≈ 12 cm", 34, WAVE, kw, "Bold", "mm")
    u = (t * 0.25) % 1
    wave(d, 140, 450, 700, 70, 1.8, -t * 4, WAVE, kw, 6)
    kr = A(t, dur, 0.3, 0.42)
    chalk_arrow(d, (820, 520), (600, 600), WAVE, kr, 5)
    write(d, (560, 640), "reflected back", 30, WAVE, kr, "Bold", "mm")
    kl = A(t, dur, 0.48, 0.62)
    write(d, (420, 720), "light: < 0.001 mm", 34, HI, kl, "Bold", "mm")
    wave(d, 140, 780, 700, 10, 30, -t * 20, HI, kl, 3)
    wave(d, 1020, 780, 700, 10, 30, -t * 20, HI, A(t, dur, 0.58, 0.68), 3)
    write(d, (1380, 720), "passes through: you see your food", 30, HI, A(t, dur, 0.62, 0.7), "Bold", "mm")
    kz = A(t, dur, 0.72, 0.82)
    sketch_box(d, (1120, 330, 1800, 560), S.LINE, kz)
    write(d, (1460, 380), "holes much smaller", 32, S.TXT, kz, "Bold", "mm")
    write(d, (1460, 425), "than the wave", 32, S.TXT, (kz - 0.2) / 0.8, "Bold", "mm")
    write(d, (1460, 490), "act like solid metal to it", 28, S.DIM, (kz - 0.3) / 0.7, "Regular", "mm")


def s_interlock(d, t, dur):
    S.chrome(d, "STEP 6 · DOOR AND SAFETY", "Open the door: it stops", "Several interlock switches sit in the door frame. Open the door and they cut the magnetron's power straight away.", t, dur)
    k = A(t, dur, 0.02, 0.14)
    op = A(t, dur, 0.35, 0.5)
    # oven body and swinging door (drawn as a narrowing panel)
    sketch_box(d, (300, 330, 1000, 790), S.LINE, k, 20, 6)
    dw = 520 * (1 - 0.75 * op)
    chalk(d, [(300, 330), (300 - dw * 0.15 * op, 300), (300 - dw * 0.15 * op, 820), (300, 790)], S.TXT, k * (op > 0.02), 5)
    if op <= 0.02:
        sketch_box(d, (340, 370, 860, 750), S.DIM, k, 14, 4)
    for i, y in enumerate((420, 560, 700)):
        kk = A(t, dur, 0.12 + i * 0.05, 0.22 + i * 0.05)
        sketch_box(d, (950, y - 30, 1040, y + 30), HI, kk, 10, 4)
        closed = op < 0.3
        chalk(d, [(1040, y), (1100, y)], S.LINE, kk, 4)
        a = math.radians(0 if closed else -30)
        chalk(d, [(1100, y), (1100 + 60 * math.cos(a), y + 60 * math.sin(a))], OK if closed else HEAT, kk, 5)
    write(d, (995, 290), "interlock switches", 28, HI, A(t, dur, 0.2, 0.3), "Bold", "mm")
    kd = A(t, dur, 0.15, 0.25)
    state_on = op < 0.3
    node(d, (1300, 420, 1760, 560), "magnetron", OK if state_on else HEAT, kd, "ON" if state_on else "OFF: power cut", 38)
    chalk_arrow(d, (1170, 560), (1296, 490), S.LINE, kd, 4)
    ke = A(t, dur, 0.62, 0.74)
    sketch_box(d, (1240, 620, 1820, 800), S.LINE, ke)
    write(d, (1530, 665), "no power, no microwaves", 30, S.TXT, ke, "Bold", "mm")
    write(d, (1530, 710), "the waves left inside are", 28, S.DIM, (ke - 0.2) / 0.8, "Regular", "mm")
    write(d, (1530, 750), "absorbed almost instantly", 28, S.DIM, (ke - 0.3) / 0.7, "Regular", "mm")


def s_nonion(d, t, dur):
    S.chrome(d, "STEP 6 · DOOR AND SAFETY", "Not radioactive", "Microwaves are non-ionising, like radio and light. They can warm food, not make it radioactive.", t, dur)
    k = A(t, dur, 0.02, 0.14)
    x0, x1, y = 180, 1740, 520
    bands = [("radio", 0.0, 0.2), ("micro-\nwaves", 0.2, 0.36), ("infrared", 0.36, 0.52), ("light", 0.52, 0.6), ("UV", 0.6, 0.72), ("X-rays", 0.72, 0.86), ("gamma", 0.86, 1.0)]
    for i, (lab, a, b) in enumerate(bands):
        kk = A(t, dur, 0.05 + i * 0.05, 0.12 + i * 0.05)
        xa, xb = x0 + (x1 - x0) * a, x0 + (x1 - x0) * b
        col = WAVE if lab.startswith("micro") else (HI if lab == "light" else S.LINE)
        sketch_box(d, (xa + 4, y - 60, xb - 4, y + 60), col, kk, 12, 4, fill=mix(S.BG, col, 0.25 if col != S.LINE else 0.1))
        lines = lab.split("\n")
        for j, ln in enumerate(lines):
            write(d, ((xa + xb) / 2, y + (j - (len(lines) - 1) / 2) * 34), ln, 28, S.TXT, kk, "Bold", "mm")
    kw = A(t, dur, 0.15, 0.3)
    wave(d, x0, 360, x1 - x0, 30, 1, 0, S.DIM, kw, 4, f=lambda u: math.sin(2 * math.pi * (2 * u + 18 * u ** 3)))
    write(d, (x0, 300), "longer waves, less energy each", 26, S.DIM, kw, "Regular", "lm")
    write(d, (x1, 300), "shorter waves, more energy each", 26, S.DIM, kw, "Regular", "rm")
    ki = A(t, dur, 0.45, 0.58)
    xu = x0 + (x1 - x0) * 0.64
    chalk(d, [(xu, 610), (x1, 610)], HEAT, ki, 6)
    chalk(d, [(xu, 595), (xu, 625)], HEAT, ki, 6)
    write(d, ((xu + x1) / 2, 660), "ionising: from the higher UV up", 30, HEAT, ki, "Bold", "mm")
    kn = A(t, dur, 0.6, 0.72)
    xm = x0 + (x1 - x0) * 0.28
    chalk(d, [(x0, 610), (xu - 30, 610)], OK, kn, 6)
    write(d, ((x0 + xu) / 2, 660), "non-ionising: can heat, can't ionise", 30, OK, kn, "Bold", "mm")
    S.pill(d, (W // 2, 760), "the food just gets warm, the same as on a stove", 24, S.TXT, A(t, dur, 0.78, 0.86))


def fork(d, x, y, k, st=S):
    chalk(d, [(x, y + 260), (x, y + 70)], st.LINE, k, 8, st)
    chalk(d, [(x - 40, y + 70), (x + 40, y + 70)], st.LINE, k, 8, st)
    for dx in (-40, -13, 13, 40):
        chalk(d, [(x + dx, y + 70), (x + dx, y)], st.LINE, k, 6, st)


def s_metal(d, t, dur):
    S.chrome(d, "STEP 6 · DOOR AND SAFETY", "Metal: walls fine, forks not", "Smooth metal walls just reflect. But sharp points and thin edges concentrate the field and can spark. And never run it empty.", t, dur)
    k = A(t, dur, 0.02, 0.14)
    sketch_box(d, (140, 300, 640, 720), OK, k)
    write(d, (390, 340), "smooth walls", 34, OK, k, "Bold", "mm")
    chalk(d, [(220, 400), (220, 660)], S.LINE, k, 12)
    for i in range(3):
        y = 440 + i * 80
        chalk_arrow(d, (520, y), (240, y + 25), WAVE, A(t, dur, 0.1, 0.2), 4)
        chalk_arrow(d, (240, y + 25), (500, y + 55), WAVE, A(t, dur, 0.2, 0.3), 4)
    write(d, (390, 690), "reflect", 30, S.TXT, k, "Bold", "mm")
    k2 = A(t, dur, 0.3, 0.42)
    sketch_box(d, (720, 300, 1220, 720), HEAT, k2)
    write(d, (970, 340), "sharp points", 34, HEAT, k2, "Bold", "mm")
    fork(d, 970, 410, k2)
    sp = A(t, dur, 0.45, 0.55)
    if sp > 0.01:
        for dx in (-40, -13, 13, 40):
            for j in range(3):
                a = -math.pi / 2 + (j - 1) * 0.6 + 0.3 * math.sin(t * 20 + dx)
                L = 18 + 10 * abs(math.sin(t * 17 + dx + j))
                chalk(d, [(970 + dx, 405), (970 + dx + L * math.cos(a), 405 + L * math.sin(a))], HI, sp, 3)
    write(d, (970, 690), "can spark", 30, HEAT, k2, "Bold", "mm")
    k3 = A(t, dur, 0.62, 0.74)
    sketch_box(d, (1300, 300, 1800, 720), HI, k3)
    write(d, (1550, 340), "never run it empty", 34, HI, k3, "Bold", "mm")
    write(d, (1550, 440), "with nothing to absorb", 28, S.TXT, (k3 - 0.2) / 0.8, "Bold", "mm")
    write(d, (1550, 480), "the energy, much of it", 28, S.TXT, (k3 - 0.3) / 0.7, "Bold", "mm")
    write(d, (1550, 520), "bounces back towards", 28, S.TXT, (k3 - 0.4) / 0.6, "Bold", "mm")
    write(d, (1550, 560), "the magnetron", 28, S.TXT, (k3 - 0.5) / 0.5, "Bold", "mm")
    write(d, (1550, 650), "follow your oven's manual", 26, S.DIM, (k3 - 0.6) / 0.4, "Regular", "mm")


def s_superheat(d, t, dur):
    S.chrome(d, "STEP 6 · DOOR AND SAFETY", "Water that forgets to boil", "Plain water in a smooth cup can heat past boiling without bubbling, then boil suddenly when disturbed. Take care.", t, dur)
    k = A(t, dur, 0.02, 0.14)
    cx, base = 560, 760
    mug(d, cx, base, k, 0, t, s=2.6)
    d.rectangle([cx - 140, base - 190, cx + 140, base - 6], fill=S.fade(mix(S.BG, WAVE, 0.35), k))
    burst = A(t, dur, 0.62, 0.7)
    if burst > 0.01:
        import random
        rnd = random.Random(3)
        for i in range(26):
            bx = cx + rnd.uniform(-130, 130)
            by = base - 20 - rnd.uniform(0, 200) * burst - 40 * burst
            r = rnd.uniform(6, 16) * burst
            S.circle(d, (bx, by), r, None, S.TXT, 3, burst, shadow=False)
    kt = A(t, dur, 0.15, 0.25)
    sketch_box(d, (880, 360, 940, 760), S.LINE, kt, 26)
    lvl = A(t, dur, 0.2, 0.5)
    d.rectangle([892, 748 - 360 * lvl, 928, 748], fill=S.fade(HEAT, kt))
    chalk(d, [(860, 470), (960, 470)], HI, kt, 4)
    write(d, (980, 470), "100 °C at sea level", 28, HI, kt, "Bold", "lm")
    write(d, (980, 400), "a little past it,", 28, HEAT, A(t, dur, 0.45, 0.52), "Bold", "lm")
    write(d, (980, 435), "no bubbles yet", 28, HEAT, A(t, dur, 0.48, 0.55), "Bold", "lm")
    write(d, (cx, 300), "jolt!", 40, HI, burst, "Bold", "mm")
    kk = A(t, dur, 0.74, 0.84)
    sketch_box(d, (1340, 560, 1820, 800), OK, kk)
    write(d, (1580, 610), "take care with", 30, S.TXT, kk, "Bold", "mm")
    write(d, (1580, 655), "plain water:", 30, S.TXT, (kk - 0.1) / 0.9, "Bold", "mm")
    write(d, (1580, 705), "let it stand a moment", 28, OK, (kk - 0.3) / 0.7, "Bold", "mm")
    write(d, (1580, 745), "before lifting it out", 28, OK, (kk - 0.4) / 0.6, "Bold", "mm")


# ======================================================================= recap + end
def s_recap(d, t, dur):
    S.chrome(d, "RECAP", "One press of START", "High voltage. Magnetron. Waves bounce in a metal box. Water molecules flip. Heat soaks inwards. The door keeps it all in.", t, dur)
    rows = [("1", "relay + thousands of volts"), ("2", "magnetron rings at 2.45 GHz"),
            ("3", "12 cm waves bounce: hot spots"), ("4", "water molecules flip: heat"),
            ("5", "outer layer first, then inwards"), ("6", "mesh, interlocks, no sharp metal")]
    for i, (n, s) in enumerate(rows):
        kk = A(t, dur, 0.05 + i * 0.12, 0.15 + i * 0.12)
        col, row = i % 2, i // 2
        x, y = 140 + col * 830, 280 + row * 175
        sketch_box(d, (x, y, x + 800, y + 145), WAVE if i == 1 else S.LINE, kk)
        write(d, (x + 40, y + 72), n, 56, HI, kk, "Bold", "lm")
        write(d, (x + 100, y + 72), s, 32, S.TXT, (kk - 0.3) / 0.7, "Bold", "lm")


def s_end(d, t, dur):
    k = A(t, dur, 0.02, 0.14)
    write(d, (W // 2, 270), "NEXT EPISODE", 40, S.ACCENT, k, "Bold", "mm")
    write(d, (W // 2, 390), "How does tap-to-pay", 88, S.TXT, A(t, dur, 0.08, 0.3), "Bold", "mm")
    write(d, (W // 2, 490), "actually work?", 88, S.TXT, A(t, dur, 0.18, 0.4), "Bold", "mm")
    ke = A(t, dur, 0.4, 0.55)
    sketch_box(d, (740, 600, 1000, 760), S.LINE, ke, 18, 5)
    chalk(d, [(770, 640), (840, 640)], HI, ke, 6)
    for i in range(3):
        r = 40 + i * 30
        pts = [(1040 + r * math.cos(a), 680 + r * math.sin(a)) for a in [-0.7 + j * 0.1 for j in range(15)]]
        chalk(d, pts, WAVE, A(t, dur, 0.45 + i * 0.06, 0.55 + i * 0.06), 5)
    sketch_box(d, (1160, 590, 1260, 770), S.LINE, ke, 18, 5)
    write(d, (W // 2, 900), "Subscribe so you don't miss it", 40, S.DIM, A(t, dur, 0.55, 0.7), "Regular", "mm")


# ======================================================================= scenes + narration
SCENES = [
    ("01_hook", s_hook, 14), ("02_cover", s_cover, 14),
    ("03_start", s_start, 16), ("04_hv", s_hv, 16),
    ("05_magparts", s_magparts, 16), ("06_spiral", s_spiral, 16), ("07_resonate", s_resonate, 16),
    ("08_wavelength", s_wavelength, 16), ("09_waveguide", s_waveguide, 16), ("10_bounce", s_bounce, 16),
    ("11_standing", s_standing, 16), ("12_turntable", s_turntable, 16),
    ("13_dipole", s_dipole, 16), ("14_flip", s_flip, 16), ("15_jostle", s_jostle, 16), ("16_myth", s_myth, 16),
    ("17_depth", s_depth, 16), ("18_stand", s_stand, 16), ("19_ice", s_ice, 16), ("20_power", s_power, 16),
    ("21_mesh", s_mesh, 16), ("22_interlock", s_interlock, 16), ("23_nonion", s_nonion, 16),
    ("24_metal", s_metal, 16), ("25_superheat", s_superheat, 16),
    ("26_recap", s_recap, 16), ("27_end", s_end, 8),
]

NARRATION = {
 "01_hook": "You put a cold mug of coffee in the microwave and press start. Thirty seconds later, it's hot. No flame. No glowing element. Just an invisible wave that wiggles about two and a half billion times a second. So what actually happens after you press that button? Let's follow it.",
 "02_cover": "Right. Here's the route. First, the oven powers up. Then we meet the magnetron, the part that makes the microwaves. Then the metal box they bounce around in. Then the key bit: how they shake water molecules. Then what happens inside the food. And finally, the door, and staying safe.",
 "03_start": "Step one: power up. When you press start, the control board closes a relay: a switch that can handle a lot of current. The fan starts, the light comes on, and the turntable begins to turn. And power flows into a heavy transformer. That's where the real work begins.",
 "04_hv": "The transformer steps the mains voltage up, to roughly two thousand volts in a typical oven. A high-voltage capacitor and a diode then roughly double it, to around four thousand volts. That capacitor can stay charged even after the oven is unplugged. So never open a microwave oven up.",
 "05_magparts": "Step two: the magnetron. It's a vacuum tube, about the size of a fist. In the middle is a cathode, heated until it gives off electrons. Around it is a solid block of copper, the anode, with a ring of carefully shaped cavities cut into it. And above and below sit strong magnets, so a magnetic field runs straight through the gap.",
 "06_spiral": "The high voltage pulls the electrons outwards, towards the positive copper block. Without the magnets, they'd fly straight across the gap. But a magnetic field pushes moving electrons sideways. So instead of crossing straight over, they curve round, and swirl around the cathode, skimming past the openings of all those cavities.",
 "07_resonate": "Now, here's the clever bit. Blow across the top of a bottle, and the air inside rings at one particular note. The magnetron's cavities work in a similar way. The swirling electrons bunch into rotating spokes, and as they sweep past, the cavities ring, at about two point four five gigahertz. A small antenna carries that energy out: typically six hundred to twelve hundred watts in a home oven.",
 "08_wavelength": "Step three: the metal box. First, how big are these waves? Wavelength is the speed of light divided by the frequency. Three hundred thousand kilometres per second, divided by two point four five billion. That's about twelve centimetres: roughly a hand span. Your Wi-Fi uses the same frequency band, by the way, but at a tiny fraction of the power.",
 "09_waveguide": "The antenna sits inside a waveguide. That's just a hollow metal duct, sized to suit these waves. It steers the microwaves from the magnetron into the cooking box, through an opening in the wall. That opening is usually hidden behind a small cover panel, which keeps food splashes out while letting the microwaves through.",
 "10_bounce": "The cooking box is made of metal, and metal reflects microwaves, much like a mirror reflects light. So the waves bounce from wall to wall, many times. Each time they pass through the food, some of their energy is soaked up. Eventually, most of it ends up in the food, which is exactly what we want.",
 "11_standing": "But all those reflections overlap. Where waves meet in step, they add up. Where they meet out of step, they cancel. The result is a standing pattern: fixed hot spots where the field is strong, and cold spots where it's weak. In a simple picture, the hot spots sit about half a wavelength apart: around six centimetres.",
 "12_turntable": "That's why the plate turns. The turntable carries your food through the hot and cold spots, so every part gets its share. Some ovens use a metal stirrer fan instead, to keep shuffling the pattern. In a classic classroom test, with the turntable removed, a bar of chocolate melts in spots a few centimetres apart.",
 "13_dipole": "Step four: shaking water. A water molecule has one oxygen atom and two hydrogen atoms. The oxygen pulls the shared electrons towards itself, so that end is slightly negative, and the hydrogen end is slightly positive. Put a molecule like that in an electric field, and it gets turned, so that it lines up with the field.",
 "14_flip": "A microwave is an electric field that keeps reversing. At two point four five gigahertz, it changes direction about four point nine billion times every second. Each time, the water molecules are twisted to face the other way, again and again. We've slowed this down enormously so you can see it.",
 "15_jostle": "But they can't turn smoothly. Each molecule is tangled up with its neighbours, tugging and bumping them. So the field's energy spreads out as random jiggling of the molecules, and random molecular motion is exactly what heat is. This is called dielectric heating. In salty food, dissolved ions are pushed back and forth too, adding more heat.",
 "16_myth": "Now, a popular myth. Two point four five gigahertz is not a special resonant frequency of water. Liquid water absorbs microwaves across a wide range, and actually more strongly at much higher frequencies. So why this one? It's in a band set aside for heating equipment, and it soaks in a useful distance, instead of just heating the surface.",
 "17_depth": "Step five: into the food. Microwaves fade as they travel into food, because the food is soaking them up. So the outer layer heats directly. How deep depends on the food, but it's often around a centimetre or two. The middle of a big lump warms more slowly, as heat creeps inwards by conduction. So no, a microwave doesn't cook from the inside out.",
 "18_stand": "That's why instructions say stir, or let it stand. Straight out of the oven, the edges can be hot while the middle is still cool. Give it a minute, and heat flows from the hot parts to the cool parts, evening things out. Stirring does the same job, faster.",
 "19_ice": "Frozen food is trickier. In ice, the water molecules are locked into a crystal, so they can barely turn, and ice absorbs microwaves far less than liquid water. But once a patch thaws, it absorbs much more, and runs ahead. Hence cooked edges and a frozen middle. Defrost settings use low power, with pauses, to let the heat spread.",
 "20_power": "And what does a lower power level actually mean? In many ovens, the magnetron is simply on or off. At fifty percent, it's on for half of each cycle, and off for the other half. Those cycles are often several seconds long. It's the same idea as P W M from episode six, just much slower. Inverter ovens can turn the power down smoothly instead.",
 "21_mesh": "Step six: the door, and safety. The door has a metal mesh, with holes just a few millimetres across. To a twelve centimetre microwave, holes that small make the mesh act like solid metal, so the waves are reflected back in. But light waves are less than a thousandth of a millimetre long, so they pass straight through, and you can watch your food.",
 "22_interlock": "The door frame also has several interlock switches. When you open the door, they cut power to the magnetron straight away, so no new microwaves are made. And the ones already inside are absorbed or fade away almost instantly. There's nothing left lingering in the food or the box.",
 "23_nonion": "And microwaves don't make food radioactive. They're non-ionising, like radio waves and visible light. Each little packet of their energy is far too weak to knock electrons off atoms. That only starts in the ultraviolet and beyond: X-rays and gamma rays. Microwaves can only warm things up, just like a stove does.",
 "24_metal": "What about metal? The oven walls are metal, and they're fine, because smooth metal simply reflects. But sharp points and thin edges, like the prongs of a fork or crumpled foil, can concentrate the field so strongly that the air sparks. And never run an empty oven: with nothing to absorb the energy, much of it bounces back towards the magnetron.",
 "25_superheat": "One last one. Plain water, heated in a very smooth, clean cup, can sometimes go past its boiling point without forming bubbles. Then a small jolt, like lifting the cup, can make it boil suddenly and splash. So take care with plain water. Let it stand for a moment before you lift it out.",
 "26_recap": "Right, let's recap. Start closes a relay, and a transformer makes thousands of volts. The magnetron's cavities ring at two point four five gigahertz. Those twelve centimetre waves bounce around the metal box, making hot spots. The flipping field jostles water molecules, making heat. The outer layer heats first, then the middle. And the mesh and interlocks keep the waves inside.",
 "27_end": "Next episode: how does tap-to-pay actually work? Thanks for watching, and subscribe, so you don't miss it.",
}
OUTPUT = "how_a_microwave_oven_works_ep23_narrated.mp4"


def render(name, fn, dur): S.render_to("ep23", name, fn, dur)


if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(S.preview("ep23", SCENES))
