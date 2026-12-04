"""Tech 101, episode 29: How does a fibre-optic cable carry the internet on light?  (chalk style, what-happens-if format)

Follow one bit across an ocean:
1 light on (bits to flashes, the laser, how short a flash is), 2 trapped (the fibre in cross-section,
refraction, total internal reflection, single-mode vs multimode), 3 fading (0.2 dB/km, scattering and the
low-loss window, bends), 4 boosted (why amplifiers, erbium-doped fibre amplifiers, the undersea repeater
and its power feed, noise), 5 smeared and shared (dispersion, wavelength-division multiplexing, capacity),
6 light off (landing station, the photodiode, fibre to the home, the delay, why glass).

Numbers are typical values, labelled as such on screen: standard single-mode fibre has a ~9 um core,
125 um cladding and ~250 um coating; loss ~0.2 dB/km near 1550 nm (so ~1% left after 100 km, half after
~15 km); light in silica travels at ~2/3 c (~5 us per km). The 6,000 km cable and 10 Gb/s link are examples.
"""
import math, sys, random
import style
from style import clamp, ease, prog, grow, mix
from ep4 import A, lerp, write, sketch_box, node, cross, tick
from ep20 import chalk, chalk_arrow, wave, baseline

S = style.get("chalk")
W, H, FPS = S.W, S.H, S.FPS
VOICE, SPEED, LANG = S.VOICE, S.SPEED, S.LANG

HI = S.HILITE
LIGHT = (255, 178, 110)        # the (really invisible) infrared signal, drawn in orange
PUMP = S.EXTRA                 # 980 nm pump light
OK, BAD = S.GOOD, S.BAD
CORE = mix(S.BG, S.ACCENT, 0.30)
CLAD = mix(S.BG, S.LINE, 0.16)
SEA = mix(S.BG, S.BLUE, 0.18)
LAND = mix(S.BG, (190, 160, 120), 0.35)
BITS = [1, 0, 1, 1, 0, 0, 1, 0]


# ======================================================================= drawing helpers
def glow(d, c, r, col, k=1.0, st=S):
    """A soft glowing dot (a flash of light)."""
    if k <= 0.01: return
    x, y = c
    for i, (rr, a) in enumerate(((2.4, 0.18), (1.7, 0.35), (1.2, 0.65), (0.75, 1.0))):
        d.ellipse([x - r * rr, y - r * rr, x + r * rr, y + r * rr], fill=st.fade(col, k * a))
    d.ellipse([x - r * 0.35, y - r * 0.35, x + r * 0.35, y + r * 0.35], fill=st.fade(mix(col, (255, 255, 255), 0.6), k))


def fibre(d, x0, x1, yc, k, core=14, clad=46, st=S, label=False):
    """A straight length of fibre seen from the side: cladding band with the core along the middle."""
    if k <= 0.01: return
    xe = x0 + (x1 - x0) * clamp(k * 1.3)
    d.rectangle([x0, yc - clad, xe, yc + clad], fill=st.fade(CLAD, k))
    d.rectangle([x0, yc - core, xe, yc + core], fill=st.fade(CORE, k))
    chalk(d, [(x0, yc - clad), (x1, yc - clad)], st.LINE, k, 4, st)
    chalk(d, [(x0, yc + clad), (x1, yc + clad)], st.LINE, k, 4, st)
    chalk(d, [(x0, yc - core), (x1, yc - core)], mix(st.BG, st.ACCENT, 0.7), k, 2, st)
    chalk(d, [(x0, yc + core), (x1, yc + core)], mix(st.BG, st.ACCENT, 0.7), k, 2, st)


def pulses(d, x0, x1, yc, bits, offset, k, r=12, col=LIGHT, spacing=70, st=S):
    """A stream of flashes moving right along y=yc, clipped to [x0, x1]. offset in px."""
    if k <= 0.01: return
    n = len(bits)
    for j in range(-n, int((x1 - x0) / spacing) + n):
        x = x0 + j * spacing + offset % (spacing * n)
        if x0 + r <= x <= x1 - r and bits[j % n]:
            glow(d, (x, yc), r, col, k, st)


def laser(d, x, y, k, st=S, label="laser"):
    sketch_box(d, (x, y - 55, x + 170, y + 55), st.ACCENT, k, st=st)
    write(d, (x + 85, y), label, 34, st.ACCENT, (k - 0.3) / 0.7, "Bold", "mm", st=st)


def photodiode(d, x, y, k, st=S, s=1.0):
    """Diode symbol (triangle + bar) with two incoming arrows."""
    if k <= 0.01: return
    h = 50 * s
    st.line(d, [(x - h, y - h), (x - h, y + h), (x + h * 0.6, y), (x - h, y - h)], st.TXT, 5, k)
    st.line(d, [(x + h * 0.6, y - h), (x + h * 0.6, y + h)], st.TXT, 5, k)
    st.line(d, [(x - h * 1.6, y), (x - h, y)], st.TXT, 4, k)
    st.line(d, [(x + h * 0.6, y), (x + h * 1.6, y)], st.TXT, 4, k)
    for dx in (-0.2, 0.35):
        chalk_arrow(d, (x + dx * h - 40 * s, y - h - 70 * s), (x + dx * h, y - h * 0.6), LIGHT, k, 4, st)


def amp_tri(d, cx, cy, s, k, col=None, st=S):
    if k <= 0.01: return
    st.line(d, [(cx - s, cy - s), (cx + s, cy), (cx - s, cy + s)], col or OK, 5, k, closed=True)


def ocean(d, k, x0=120, x1=1800, sea=360, bed=690, st=S, t=0.0):
    """Cross-section: two coasts, the sea and the sea floor."""
    if k <= 0.01: return
    d.polygon([(x0, sea - 40), (x0 + 160, sea - 40), (x0 + 250, bed), (x0, bed)], fill=st.fade(LAND, k))
    d.polygon([(x1, sea - 40), (x1 - 160, sea - 40), (x1 - 250, bed), (x1, bed)], fill=st.fade(LAND, k))
    d.polygon([(x0 + 160, sea), (x1 - 160, sea), (x1 - 250, bed), (x0 + 250, bed)], fill=st.fade(SEA, k))
    pts = [(x, sea + 6 * math.sin(x / 40 + t * 2)) for x in range(x0 + 160, x1 - 158, 12)]
    chalk(d, pts, mix(st.BG, st.BLUE, 0.8), k, 3, st)
    chalk(d, [(x0, bed), (x1, bed)], st.DIM, k, 4, st)


def cable_path(x0=120, x1=1800, sea=360, bed=690):
    return [(x0 + 120, sea - 40), (x0 + 220, bed - 14), (x1 - 220, bed - 14), (x1 - 120, sea - 40)]


def along(pts, u):
    """Point a fraction u along a polyline."""
    seg = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts[:-1], pts[1:])]
    target = sum(seg) * clamp(u)
    for (a, b), L in zip(zip(pts[:-1], pts[1:]), seg):
        if target <= L: return lerp(a, b, target / L if L else 0)
        target -= L
    return pts[-1]


def square_wave(d, x0, y, bitw, bits, h, col, k, st=S):
    pts, x = [], x0
    for i, b in enumerate(bits):
        yy = y - h if b else y
        if pts: pts.append((x, yy))
        else: pts.append((x, yy))
        x += bitw
        pts.append((x, yy))
    chalk(d, pts, col, k, 5, st)


# ======================================================================= hook + cover
def s_hook(d, t, dur):
    S.chrome(d, "", "", "Most video from another continent crossed the ocean as light, inside a glass thread on the sea floor.", t, dur)
    k = A(t, dur, 0.0, 0.12)
    ocean(d, k, sea=380, bed=720, t=t)
    path = cable_path(sea=380, bed=720)
    kc = A(t, dur, 0.12, 0.3)
    chalk(d, path, S.TXT, kc, 6)
    for i in range(4):
        u = ((t / dur) * 1.6 + i * 0.07) % 1.0
        if kc > 0.9: glow(d, along(path, u), 12, LIGHT, 1)
    write(d, (300, 300), "one continent", 34, S.TXT, A(t, dur, 0.1, 0.2), "Bold", "mm")
    write(d, (1620, 300), "another", 34, S.TXT, A(t, dur, 0.15, 0.25), "Bold", "mm")
    write(d, (960, 780), "a cable on the sea floor", 34, S.DIM, A(t, dur, 0.25, 0.35), "Regular", "mm")
    # call-out: the glass thread
    ki = A(t, dur, 0.45, 0.58)
    sketch_box(d, (700, 430, 1220, 640), HI, ki, fill=mix(S.BG, (0, 0, 0), 0.25))
    write(d, (960, 470), "inside: glass threads", 32, HI, ki, "Bold", "mm")
    fibre(d, 740, 1180, 545, A(t, dur, 0.55, 0.65), core=6, clad=22)
    pulses(d, 740, 1180, 545, BITS, t * 160, A(t, dur, 0.62, 0.7), r=7, spacing=40)
    write(d, (960, 610), "about as thick as a hair", 28, S.TXT, A(t, dur, 0.66, 0.74), "Regular", "mm")


def s_cover(d, t, dur):
    S.chrome(d, "", "Follow one bit across an ocean", "Light on. Trapped. Fading. Boosted. Smeared and shared. Light off.", t, dur)
    steps = [("1", "light on"), ("2", "trapped"), ("3", "fading"),
             ("4", "boosted"), ("5", "smeared + shared"), ("6", "light off")]
    for i, (n, s) in enumerate(steps):
        kk = A(t, dur, 0.1 + i * 0.1, 0.2 + i * 0.1)
        col, row = i % 3, i // 3
        x, y = 170 + col * 540, 300 + row * 280
        sketch_box(d, (x, y, x + 480, y + 210), HI if i in (0, 5) else S.LINE, kk)
        write(d, (x + 40, y + 70), n, 64, HI, kk, "Bold", "lm")
        write(d, (x + 110, y + 110), s, 42, S.TXT, (kk - 0.3) / 0.7, "Bold", "lm")
        if i < 5 and col < 2:
            chalk_arrow(d, (x + 488, y + 105), (x + 532, y + 105), S.DIM, A(t, dur, 0.2 + i * 0.1, 0.26 + i * 0.1), 4)


# ======================================================================= chapter 1: light on
def s_bits(d, t, dur):
    S.chrome(d, "STEP 1 · LIGHT ON", "A bit becomes a flash", "The simplest scheme: a 1 is a flash of light, a 0 is dark (or very dim).", t, dur)
    bw = 150
    x0 = 360
    for i, b in enumerate(BITS):
        kk = A(t, dur, 0.04 + i * 0.03, 0.1 + i * 0.03)
        write(d, (x0 + i * bw + bw / 2, 300), str(b), 60, HI, kk, "Bold", "mm", mono=True)
    write(d, (170, 300), "bits", 36, S.DIM, A(t, dur, 0.02, 0.1), "Bold", "lm")
    kv = A(t, dur, 0.3, 0.45)
    write(d, (170, 450), "voltage", 36, S.DIM, kv, "Bold", "lm")
    square_wave(d, x0, 500, bw, BITS, 110, S.ACCENT, kv)
    kf = A(t, dur, 0.5, 0.6)
    write(d, (170, 690), "light", 36, S.DIM, kf, "Bold", "lm")
    fibre(d, x0 - 20, x0 + 8 * bw + 20, 690, kf, core=24, clad=60)
    for i, b in enumerate(BITS):
        kk = A(t, dur, 0.6 + i * 0.03, 0.66 + i * 0.03)
        cx = x0 + i * bw + bw / 2
        if b: glow(d, (cx, 690), 24, LIGHT, kk)
        else: write(d, (cx, 690), "dark", 24, S.DIM, kk, "Regular", "mm")


def s_laser(d, t, dur):
    S.chrome(d, "STEP 1 · LIGHT ON", "A tiny laser, switched very fast", "A semiconductor laser, and a modulator that switches or shapes its beam. Long links use infrared near 1550 nm.", t, dur)
    k = A(t, dur, 0.02, 0.14)
    laser(d, 150, 380, k)
    chalk_arrow(d, (330, 380), (430, 380), LIGHT, A(t, dur, 0.1, 0.18), 6)
    km = A(t, dur, 0.15, 0.27)
    sketch_box(d, (440, 325, 680, 435), HI, km)
    write(d, (560, 380), "modulator", 34, HI, (km - 0.3) / 0.7, "Bold", "mm")
    write(d, (560, 530), "data in", 28, S.DIM, km, "Regular", "mm")
    chalk_arrow(d, (560, 500), (560, 442), S.DIM, km, 4)
    kf = A(t, dur, 0.25, 0.35)
    fibre(d, 690, 1780, 380, kf, core=12, clad=36)
    pulses(d, 690, 1780, 380, BITS, t * 220, kf, r=11, spacing=60)
    # spectrum
    ks = A(t, dur, 0.42, 0.6)
    sx0, sx1, sy = 200, 1720, 700
    nm = lambda v: sx0 + (v - 350) / (1700 - 350) * (sx1 - sx0)
    if ks > 0.01:
        rainbow = [(150, 90, 220), (80, 120, 255), (70, 200, 230), (110, 220, 110), (240, 230, 90), (250, 160, 70), (240, 80, 70)]
        x_a, x_b = nm(400), nm(700)
        for i in range(int(x_b - x_a)):
            u = i / (x_b - x_a) * (len(rainbow) - 1)
            c = mix(rainbow[int(u)], rainbow[min(len(rainbow) - 1, int(u) + 1)], u - int(u))
            d.line([x_a + i, sy - 30, x_a + i, sy + 30], fill=S.fade(c, ks))
        chalk(d, [(sx0, sy + 30), (sx1, sy + 30)], S.LINE, ks, 4)
    write(d, ((nm(400) + nm(700)) / 2, sy - 70), "what your eyes see", 30, S.TXT, ks, "Bold", "mm")
    write(d, ((nm(800) + nm(1700)) / 2, sy - 70), "infrared: invisible", 30, S.DIM, A(t, dur, 0.55, 0.62), "Bold", "mm")
    for i, (v, lab, col) in enumerate(((850, "850", S.DIM), (1310, "1310", S.TXT), (1550, "1550 nm", HI))):
        kk = A(t, dur, 0.6 + i * 0.07, 0.67 + i * 0.07)
        chalk(d, [(nm(v), sy - 30), (nm(v), sy + 46)], col, kk, 5)
        write(d, (nm(v), sy + 80), lab, 32, col, kk, "Bold", "mm")
    S.pill(d, (1235, 480), "drawn in orange here", 24, LIGHT, A(t, dur, 0.82, 0.9))


def s_fast(d, t, dur):
    S.chrome(d, "STEP 1 · LIGHT ON", "How long is one flash?", "Example: at 10 billion bits per second, each bit lasts 0.1 ns. Light in glass covers about 2 cm in that time.", t, dur)
    k = A(t, dur, 0.02, 0.15)
    rows = [("example link", "10,000,000,000 bits / s"), ("one bit lasts", "0.1 nanoseconds"), ("light in glass goes", "about 2 cm")]
    for i, (a, b) in enumerate(rows):
        kk = A(t, dur, 0.05 + i * 0.13, 0.15 + i * 0.13)
        write(d, (180, 310 + i * 90), a, 38, S.DIM, kk, "Bold", "lm")
        write(d, (760, 310 + i * 90), b, 44, HI if i == 2 else S.TXT, kk, "Bold", "lm")
    # a ruler in cm with flashes 2 cm long
    kr = A(t, dur, 0.5, 0.62)
    rx0, ry, cm = 180, 720, 95
    fibre(d, rx0, rx0 + 16 * cm, ry, kr, core=22, clad=48)
    for i, b in enumerate(BITS):
        if b and kr > 0.5:
            x = rx0 + i * 2 * cm
            d.rounded_rectangle([x + 6, ry - 18, x + 2 * cm - 6, ry + 18], 14, fill=S.fade(LIGHT, A(t, dur, 0.6 + i * 0.025, 0.66 + i * 0.025)))
    for j in range(17):
        chalk(d, [(rx0 + j * cm, ry + 60), (rx0 + j * cm, ry + (90 if j % 2 == 0 else 76))], S.LINE, kr, 3)
        if j % 2 == 0: write(d, (rx0 + j * cm, ry + 118), f"{j}", 26, S.DIM, kr, "Regular", "mm")
    write(d, (rx0 + 16 * cm + 40, ry + 118), "cm", 26, S.DIM, kr, "Regular", "lm")


# ======================================================================= chapter 2: trapped
def s_anatomy(d, t, dur):
    S.chrome(d, "STEP 2 · TRAPPED", "A fibre, cut across", "Core about 9 µm (long-distance fibre). Glass cladding 125 µm: about a hair's width. Plastic coating outside.", t, dur)
    cx, cy, px = 520, 565, 1.25     # px per micrometre
    k1 = A(t, dur, 0.04, 0.16)
    S.circle(d, (cx, cy), 125 * px, mix(S.BG, (120, 110, 90), 0.4), S.LINE, 4, k1)
    k2 = A(t, dur, 0.18, 0.3)
    S.circle(d, (cx, cy), 62.5 * px, CLAD, S.TXT, 4, k2)
    k3 = A(t, dur, 0.32, 0.44)
    if k3 > 0.01:
        glow(d, (cx, cy), 4.5 * px * 2.2, LIGHT, k3 * 0.6)
        d.ellipse([cx - 4.5 * px, cy - 4.5 * px, cx + 4.5 * px, cy + 4.5 * px], fill=S.fade(LIGHT, k3))
    labels = [(330, "core", "~9 µm: the light is here", LIGHT, k3, (cx + 8, cy - 6)),
              (480, "cladding", "glass, 125 µm across", S.TXT, k2, (cx + 50, cy - 40)),
              (630, "coating", "plastic, ~250 µm", S.DIM, k1, (cx + 118, cy + 50))]
    for y, a, b, col, kk, tgt in labels:
        chalk_arrow(d, (950, y + 10), tgt, col, kk, 4)
        write(d, (980, y), a, 40, col, kk, "Bold", "lm")
        write(d, (980, y + 46), b, 30, S.DIM, kk, "Regular", "lm")
    kh = A(t, dur, 0.6, 0.72)
    S.circle(d, (1640, 740), 35 * px, mix(S.BG, (150, 110, 70), 0.6), None, 3, kh)
    write(d, (1640, 840), "a hair (typical)", 28, S.DIM, kh, "Regular", "mm")
    write(d, (1640, 650), "50–100 µm", 28, S.DIM, kh, "Regular", "mm")
    S.pill(d, (520, 860), "drawn to scale", 24, S.DIM, A(t, dur, 0.5, 0.6))


def s_refract(d, t, dur):
    S.chrome(d, "STEP 2 · TRAPPED", "Two glasses, one boundary", "Light is a little slower in the core glass. Crossing into the cladding, it bends towards the boundary.", t, dur)
    k = A(t, dur, 0.02, 0.14)
    by = 560
    d.rectangle([150, 270, 1050, by], fill=S.fade(CORE, k))
    d.rectangle([150, by, 1050, 850], fill=S.fade(CLAD, k))
    chalk(d, [(150, by), (1050, by)], S.TXT, k, 5)
    write(d, (180, 310), "core: light a bit slower", 32, S.TXT, k, "Bold", "lm")
    write(d, (180, 810), "cladding: a bit faster", 32, S.TXT, k, "Bold", "lm")
    px = 600
    kn = A(t, dur, 0.15, 0.25)
    for y in range(290, 840, 30):
        chalk(d, [(px, y), (px, y + 14)], S.DIM, kn, 3)
    ki = A(t, dur, 0.25, 0.42)
    a = math.radians(35)
    p0 = (px - 260 * math.tan(a), by - 260)
    chalk(d, [p0, (px, by)], LIGHT, ki, 7)
    b = math.asin(min(1, math.sin(a) * 1.45))      # difference exaggerated so the bend shows
    kr = A(t, dur, 0.42, 0.56)
    chalk(d, [(px, by), (px + 260 * math.tan(b), by + 260)], LIGHT, kr, 7)
    write(d, (px - 170, by - 70), "in", 30, LIGHT, ki, "Bold", "mm")
    write(d, (px + 250, by + 120), "bent", 30, LIGHT, kr, "Bold", "mm")
    kb = A(t, dur, 0.6, 0.72)
    sketch_box(d, (1150, 300, 1790, 560), S.LINE, kb)
    write(d, (1190, 350), "refractive index", 36, S.ACCENT, kb, "Bold", "lm")
    write(d, (1190, 410), "core: about 1.45", 32, S.TXT, (kb - 0.2) / 0.8, "Regular", "lm")
    write(d, (1190, 460), "cladding: under 1% lower", 32, S.TXT, (kb - 0.35) / 0.65, "Regular", "lm")
    write(d, (1190, 510), "(typical values)", 26, S.DIM, (kb - 0.5) / 0.5, "Regular", "lm")
    S.pill(d, (1470, 660), "bend exaggerated to show it", 24, S.DIM, A(t, dur, 0.75, 0.84))


def s_tir(d, t, dur):
    S.chrome(d, "STEP 2 · TRAPPED", "Total internal reflection", "Past the critical angle, no light escapes: it all reflects back into the core, again and again.", t, dur)
    k = A(t, dur, 0.02, 0.12)
    by = 470
    d.rectangle([150, 270, 950, by], fill=S.fade(CORE, k))
    d.rectangle([150, by, 950, 580], fill=S.fade(CLAD, k))
    chalk(d, [(150, by), (950, by)], S.TXT, k, 5)
    rays = [(30, 0.1, "steep: escapes", S.DIM, True), (62, 0.3, "steeper bend", S.DIM, True), (78, 0.5, "shallow: all reflected", LIGHT, False)]
    for i, (deg, a0, lab, col, out) in enumerate(rays):
        kk = A(t, dur, a0, a0 + 0.14)
        a = math.radians(deg)
        px = 300 + i * 230
        L = 180
        p0 = (px - L * math.sin(a), by - L * math.cos(a))
        chalk(d, [p0, (px, by)], col, kk, 5)
        if out:
            b = math.asin(min(0.999, math.sin(a) * 1.12))
            chalk(d, [(px, by), (px + 100 * math.sin(b), by + 100 * math.cos(b))], col, kk, 4)
        else:
            chalk(d, [(px, by), (px + L * math.sin(a), by - L * math.cos(a))], LIGHT, clamp(kk * 2 - 1), 6)
    write(d, (720, 625), "all reflected", 32, LIGHT, A(t, dur, 0.55, 0.62), "Bold", "mm")
    write(d, (330, 625), "escapes", 32, S.DIM, A(t, dur, 0.15, 0.25), "Bold", "mm")
    # zigzag down a fibre
    kz = A(t, dur, 0.62, 0.72)
    fibre(d, 150, 1780, 760, kz, core=40, clad=80)
    pts, x, up = [(150, 760)], 150, True
    while x < 1780:
        x += 110
        pts.append((min(x, 1780), 760 - 38 if up else 760 + 38))
        up = not up
    chalk(d, pts, LIGHT, A(t, dur, 0.7, 0.9), 5)
    kb = A(t, dur, 0.3, 0.42)
    sketch_box(d, (1040, 290, 1790, 560), S.LINE, kb)
    write(d, (1080, 340), "in real fibre:", 34, S.TXT, kb, "Bold", "lm")
    write(d, (1080, 400), "light within a few degrees", 32, S.TXT, (kb - 0.2) / 0.8, "Regular", "lm")
    write(d, (1080, 445), "of the axis stays trapped", 32, S.TXT, (kb - 0.3) / 0.7, "Regular", "lm")
    write(d, (1080, 505), "(angles here exaggerated)", 26, S.DIM, (kb - 0.45) / 0.55, "Regular", "lm")


def s_modes(d, t, dur):
    S.chrome(d, "STEP 2 · TRAPPED", "Many paths, or just one", "Multimode: a fat core, many paths, so flashes smear (short links). Single-mode: one path, flashes stay sharp.", t, dur)
    k1 = A(t, dur, 0.04, 0.16)
    y1, y2 = 400, 720
    write(d, (150, y1 - 100), "multimode · core 50 µm", 36, S.TXT, k1, "Bold", "lm")
    fibre(d, 150, 1250, y1, k1, core=55, clad=85)
    kp = A(t, dur, 0.15, 0.4)
    for amp, step, col in ((0, 1100, LIGHT), (25, 120, mix(LIGHT, S.BG, 0.25)), (50, 70, mix(LIGHT, S.BG, 0.45))):
        pts, x, up = [(150, y1)], 150, True
        if amp == 0: pts.append((1250, y1))
        else:
            while x < 1250:
                x += step; pts.append((min(x, 1250), y1 - amp if up else y1 + amp)); up = not up
        chalk(d, pts, col, kp, 4)
    # output: smeared pulse
    ko = A(t, dur, 0.35, 0.45)
    chalk(d, [(1340, y1 + 40), (1750, y1 + 40)], S.DIM, ko, 3)
    wave(d, 1340, y1 + 40, 410, 70, 1, 0, LIGHT, ko, 5, f=lambda u: math.exp(-((u - 0.5) / 0.22) ** 2))
    write(d, (1545, y1 - 70), "arrives smeared", 32, BAD, ko, "Bold", "mm")
    k2 = A(t, dur, 0.55, 0.67)
    write(d, (150, y2 - 100), "single-mode · core ~9 µm", 36, HI, k2, "Bold", "lm")
    fibre(d, 150, 1250, y2, k2, core=12, clad=85)
    chalk(d, [(150, y2), (1250, y2)], LIGHT, A(t, dur, 0.65, 0.75), 6)
    k3 = A(t, dur, 0.75, 0.85)
    chalk(d, [(1340, y2 + 40), (1750, y2 + 40)], S.DIM, k3, 3)
    wave(d, 1340, y2 + 40, 410, 90, 1, 0, LIGHT, k3, 5, f=lambda u: math.exp(-((u - 0.5) / 0.07) ** 2))
    write(d, (1545, y2 - 70), "stays sharp", 32, OK, k3, "Bold", "mm")


# ======================================================================= chapter 3: fading
def s_loss(d, t, dur):
    S.chrome(d, "STEP 3 · FADING", "A little lost every kilometre", "Typical loss near 1550 nm: about 0.2 dB per km. Half the light is gone after ~15 km; ~1% is left after 100 km.", t, dur)
    k = A(t, dur, 0.02, 0.14)
    ox, oy, gw, gh = 220, 800, 1000, 470
    chalk_arrow(d, (ox, oy), (ox + gw + 40, oy), S.LINE, k, 4)
    chalk_arrow(d, (ox, oy), (ox, oy - gh - 40), S.LINE, k, 4)
    write(d, (ox + gw + 40, oy - 30), "km", 30, S.DIM, k, "Regular", "rm")
    write(d, (ox - 20, oy - gh - 50), "light left", 30, S.DIM, k, "Regular", "lm")
    for km_ in (0, 25, 50, 75, 100):
        write(d, (ox + km_ / 100 * gw, oy + 35), str(km_), 26, S.DIM, k, "Regular", "mm")
    write(d, (ox - 20, oy - gh), "100%", 26, S.DIM, k, "Regular", "rm")
    kc = A(t, dur, 0.15, 0.6)
    f = lambda km_: 10 ** (-0.02 * km_)
    pts = [(ox + km_ / 100 * gw, oy - gh * f(km_)) for km_ in range(0, 101, 2)]
    chalk(d, pts, LIGHT, kc, 6)
    marks = [(15, "half gone", 0.35), (50, "10% left", 0.5), (100, "1% left", 0.62)]
    for km_, lab, a0 in marks:
        kk = A(t, dur, a0, a0 + 0.08)
        x, y = ox + km_ / 100 * gw, oy - gh * f(km_)
        S.circle(d, (x, y), 10, HI, None, 3, kk)
        write(d, (x + 20, y - 40) if km_ < 100 else (x - 30, y - 60), lab, 30, HI, kk, "Bold", "lm" if km_ < 100 else "rm")
    kb = A(t, dur, 0.7, 0.82)
    sketch_box(d, (1330, 330, 1790, 600), S.LINE, kb)
    write(d, (1560, 385), "0.2 dB per km", 40, HI, kb, "Bold", "mm")
    write(d, (1560, 450), "every 10 dB:", 30, S.TXT, (kb - 0.2) / 0.8, "Regular", "mm")
    write(d, (1560, 495), "÷10 the light", 30, S.TXT, (kb - 0.3) / 0.7, "Regular", "mm")
    write(d, (1560, 555), "(typical modern fibre)", 26, S.DIM, (kb - 0.45) / 0.55, "Regular", "mm")


def s_scatter(d, t, dur):
    S.chrome(d, "STEP 3 · FADING", "Where the light goes", "Tiny frozen-in variations in the glass scatter light, as air makes the sky blue. Glass is clearest near 1550 nm.", t, dur)
    k = A(t, dur, 0.02, 0.14)
    sketch_box(d, (150, 290, 820, 760), S.LINE, k, fill=CLAD)
    rnd = random.Random(29)
    dots_ = [(rnd.uniform(180, 790), rnd.uniform(320, 730), rnd.uniform(3, 7)) for _ in range(70)]
    for x, y, r in dots_:
        d.ellipse([x - r, y - r, x + r, y + r], fill=S.fade(mix(CLAD, S.TXT, 0.35), k))
    write(d, (485, 800), "glass, hugely magnified", 28, S.DIM, k, "Regular", "mm")
    kr = A(t, dur, 0.15, 0.35)
    chalk_arrow(d, (110, 525), (800, 525), LIGHT, kr, 7)
    for i, (x, ang) in enumerate(((330, -50), (470, 120), (560, -140), (680, 60))):
        kk = A(t, dur, 0.3 + i * 0.05, 0.38 + i * 0.05)
        a = math.radians(ang)
        chalk_arrow(d, (x, 525), (x + 110 * math.cos(a), 525 + 110 * math.sin(a)), mix(LIGHT, S.BG, 0.3), kk, 4)
    # loss vs wavelength
    kg = A(t, dur, 0.5, 0.62)
    gx, gy, gw, gh = 1000, 760, 760, 420
    chalk_arrow(d, (gx, gy), (gx + gw + 20, gy), S.LINE, kg, 4)
    chalk_arrow(d, (gx, gy), (gx, gy - gh - 20), S.LINE, kg, 4)
    write(d, (gx + 10, gy - gh - 40), "loss", 30, S.DIM, kg, "Regular", "lm")
    write(d, (gx + gw, gy + 85), "wavelength", 28, S.DIM, kg, "Regular", "rm")
    lam = lambda u: 800 + u * 900
    def loss(u):
        l = lam(u) / 1000
        return 0.9 / l ** 4 + 0.2 * math.exp((l - 1.75) / 0.07)
    pts = []
    for i in range(0, 101):
        u = i / 100
        pts.append((gx + u * gw, gy - min(gh, loss(u) / 1.5 * gh)))
    chalk(d, pts, S.ACCENT, A(t, dur, 0.58, 0.75), 5)
    for v, lab, col in ((1310, "1310", S.TXT), (1550, "1550 nm", HI)):
        u = (v - 800) / 900
        kk = A(t, dur, 0.75, 0.85)
        chalk(d, [(gx + u * gw, gy), (gx + u * gw, gy - 130)], col, kk, 3)
        write(d, (gx + u * gw, gy + 40), lab, 28, col, kk, "Bold", "mm")
    write(d, (gx + 0.82 * gw, gy - 300), "lowest", 30, HI, A(t, dur, 0.8, 0.88), "Bold", "mm")
    write(d, (gx + 0.2 * gw, gy - 300), "scattering", 28, S.DIM, A(t, dur, 0.66, 0.74), "Regular", "lm")
    S.pill(d, (gx + gw / 2, 300), "shape only: not to scale", 22, S.DIM, kg)


def s_bend(d, t, dur):
    S.chrome(d, "STEP 3 · FADING", "Gentle curves only", "On a gentle curve the light still stays trapped. In a tight bend it hits the wall too steeply and leaks out.", t, dur)
    k = A(t, dur, 0.04, 0.2)
    # gentle curve
    g = [(150 + i * 14, 560 - 140 * math.sin(i / 50 * math.pi)) for i in range(51)]
    for off, col, w in ((0, CLAD, 60), (0, CORE, 18)):
        if k > 0.01: d.line(grow(g, k), fill=S.fade(col, k), width=w, joint="curve")
    pulses_on = A(t, dur, 0.2, 0.3)
    for i in range(5):
        u = ((t / dur) * 1.2 + i * 0.2) % 1
        if pulses_on > 0.5: glow(d, g[int(u * 50)], 10, LIGHT, 1)
    write(d, (500, 330), "gentle: stays in", 34, OK, A(t, dur, 0.25, 0.35), "Bold", "mm")
    tick(d, (720, 330), 22, OK, A(t, dur, 0.3, 0.36))
    # tight loop
    kt = A(t, dur, 0.45, 0.6)
    cx, cy, r = 1420, 580, 110
    loop = [(cx - 380, cy + r)] + [(cx + r * math.sin(a), cy + r * math.cos(a)) for a in [i / 40 * 2 * math.pi for i in range(41)]] + [(cx + 380, cy + r)]
    for col, w in ((CLAD, 60), (CORE, 18)):
        if kt > 0.01: d.line(grow(loop, kt), fill=S.fade(col, kt), width=w, joint="curve")
    kl = A(t, dur, 0.62, 0.75)
    for i, a in enumerate((2.3, 3.0, 3.7, 4.3)):
        p = (cx + r * math.sin(a), cy + r * math.cos(a))
        q = (cx + (r + 140) * math.sin(a - 0.5), cy + (r + 140) * math.cos(a - 0.5))
        chalk_arrow(d, p, q, LIGHT, clamp(kl * 2 - i * 0.3), 4)
    write(d, (1420, 800), "tight: leaks out", 34, BAD, A(t, dur, 0.6, 0.7), "Bold", "mm")
    cross(d, (1640, 800), 20, BAD, A(t, dur, 0.66, 0.72))


# ======================================================================= chapter 4: boosted
def s_problem(d, t, dur):
    S.chrome(d, "STEP 4 · BOOSTED", "An ocean is too far", "Example: 6,000 km × 0.2 dB/km = 1,200 dB of loss. Nothing would arrive. Boost it every 50–100 km.", t, dur)
    k = A(t, dur, 0.02, 0.14)
    x0, x1, y = 200, 1720, 420
    chalk(d, [(x0, y), (x1, y)], S.TXT, k, 6)
    write(d, (x0, y - 60), "0 km", 30, S.DIM, k, "Bold", "mm")
    write(d, (x1, y - 60), "6,000 km (example)", 30, S.DIM, k, "Bold", "rm")
    kd = A(t, dur, 0.1, 0.4)
    for i in range(30):
        u = i / 29
        if u > kd: break
        glow(d, (x0 + u * (x1 - x0), y), 14 * (1 - u) ** 3 + 1, LIGHT, max(0.05, (1 - u) ** 4))
    ke = A(t, dur, 0.3, 0.42)
    write(d, (W // 2, 540), "6,000 × 0.2 = 1,200 dB", 60, BAD, ke, "Bold", "mm", mono=False)
    write(d, (W // 2, 610), "nothing usable would arrive", 34, S.TXT, A(t, dur, 0.38, 0.46), "Regular", "mm")
    kf = A(t, dur, 0.55, 0.85)
    y2 = 760
    chalk(d, [(x0, y2), (x1, y2)], S.TXT, A(t, dur, 0.5, 0.58), 6)
    n = 16
    for i in range(n):
        u = (i + 1) / (n + 1)
        if u > kf: break
        amp_tri(d, x0 + u * (x1 - x0), y2, 18, 1)
    write(d, (W // 2, 840), "boost every 50–100 km: dozens of amplifiers", 34, OK, A(t, dur, 0.75, 0.85), "Bold", "mm")


def s_edfa(d, t, dur):
    S.chrome(d, "STEP 4 · BOOSTED", "Amplifying light with light", "Erbium-doped fibre: a pump laser excites erbium ions, and the signal triggers them to add matching light.", t, dur)
    k = A(t, dur, 0.02, 0.14)
    y = 440
    fibre(d, 120, 560, y, k, core=10, clad=30)
    for i in range(4):
        glow(d, (180 + i * 100, y), 6, LIGHT, k * 0.6)
    write(d, (340, y - 80), "faint signal", 30, S.DIM, k, "Bold", "mm")
    kp = A(t, dur, 0.15, 0.28)
    laser(d, 470, 650, kp, label="pump")
    write(d, (555, 735), "980 nm", 28, PUMP, kp, "Bold", "mm")
    chalk(d, [(640, 650), (700, 650), (700, y + 20)], PUMP, kp, 5)
    write(d, (700, y - 60), "coupler", 26, S.DIM, kp, "Regular", "mm")
    S.circle(d, (700, y), 26, None, S.LINE, 4, kp)
    kc = A(t, dur, 0.28, 0.42)
    # coil of doped fibre
    for i in range(5):
        cx = 830 + i * 60
        S.circle(d, (cx, y), 70, None, HI, 5, clamp(kc * 5 - i))
    write(d, (950, y + 130), "erbium-doped fibre", 32, HI, kc, "Bold", "mm")
    chalk(d, [(726, y), (760, y)], S.LINE, kc, 5)
    chalk(d, [(1140, y), (1180, y)], S.LINE, kc, 5)
    ko = A(t, dur, 0.45, 0.58)
    fibre(d, 1180, 1800, y, ko, core=10, clad=30)
    for i in range(5):
        glow(d, (1240 + i * 120, y), 15, LIGHT, ko)
    write(d, (1490, y - 80), "strong signal", 30, OK, ko, "Bold", "mm")
    write(d, (1490, y + 90), "still light: never electricity", 28, S.TXT, A(t, dur, 0.55, 0.63), "Regular", "mm")
    # energy-level inset
    ke = A(t, dur, 0.62, 0.72)
    bx = 1000
    sketch_box(d, (bx, 600, 1800, 880), S.LINE, ke)
    lv = [(830, "ground"), (720, "excited, waiting"), (640, "pumped up")]
    for yy, lab in lv:
        chalk(d, [(bx + 40, yy), (bx + 260, yy)], S.TXT, ke, 4)
        write(d, (bx + 280, yy), lab, 26, S.DIM, ke, "Regular", "lm")
    chalk_arrow(d, (bx + 80, 826), (bx + 80, 646), PUMP, A(t, dur, 0.66, 0.72), 4)
    chalk_arrow(d, (bx + 130, 646), (bx + 130, 716), S.DIM, A(t, dur, 0.7, 0.76), 3)
    chalk_arrow(d, (bx + 200, 724), (bx + 200, 826), LIGHT, A(t, dur, 0.76, 0.82), 4)
    write(d, (bx + 510, 740), "1 signal photon in,", 28, LIGHT, A(t, dur, 0.78, 0.84), "Bold", "lm")
    write(d, (bx + 510, 790), "2 identical out", 28, LIGHT, A(t, dur, 0.82, 0.88), "Bold", "lm")


def s_repeater(d, t, dur):
    S.chrome(d, "STEP 4 · BOOSTED", "Power on the sea floor", "Amplifiers sit in sealed housings in the cable. A copper layer carries DC power from shore, at thousands of volts.", t, dur)
    k = A(t, dur, 0.02, 0.14)
    ocean(d, k, x0=100, x1=1100, sea=330, bed=700, t=t)
    path = cable_path(x0=100, x1=1100, sea=330, bed=700)
    chalk(d, path, S.TXT, k, 5)
    kr = A(t, dur, 0.15, 0.3)
    for x in (460, 740):
        sketch_box(d, (x - 50, 662, x + 50, 710), OK, kr, 20, 4, fill=mix(S.BG, OK, 0.2))
    write(d, (600, 760), "repeaters (amplifiers inside)", 28, OK, kr, "Bold", "mm")
    ks = A(t, dur, 0.3, 0.42)
    write(d, (230, 250), "shore station", 28, HI, ks, "Bold", "mm")
    write(d, (230, 640), "DC power", 26, HI, A(t, dur, 0.35, 0.45), "Bold", "mm")
    write(d, (230, 672), "thousands of volts", 24, HI, A(t, dur, 0.35, 0.45), "Regular", "mm")
    # power flowing
    if ks > 0.5:
        for i in range(6):
            u = ((t / dur) * 2 + i / 6) % 1
            p = along(path, u)
            d.ellipse([p[0] - 5, p[1] - 5, p[0] + 5, p[1] + 5], fill=S.fade(HI, 0.9))
    # cable cross-section
    kx = A(t, dur, 0.5, 0.62)
    cx, cy = 1450, 560
    layers = [(170, mix(S.BG, (20, 20, 20), 0.5), "plastic insulation", S.DIM),
              (128, mix(S.BG, (200, 120, 60), 0.6), "copper: carries power", HI),
              (110, mix(S.BG, S.LINE, 0.45), "steel wires: strength", S.TXT),
              (58, mix(S.BG, S.ACCENT, 0.25), "tube with the fibres", S.ACCENT)]
    for i, (r, col, lab, lc) in enumerate(layers):
        kk = clamp(kx * 4 - i)
        S.circle(d, (cx, cy), r, col, S.LINE, 3, kk)
    if kx > 0.5:
        for a in range(0, 360, 20):
            ra = math.radians(a)
            S.circle(d, (cx + 84 * math.cos(ra), cy + 84 * math.sin(ra)), 13, mix(S.BG, S.LINE, 0.7), None, 2, kx)
        for i in range(8):
            ra = i / 8 * 2 * math.pi
            d.ellipse([cx + 24 * math.cos(ra) - 7, cy + 24 * math.sin(ra) - 7, cx + 24 * math.cos(ra) + 7, cy + 24 * math.sin(ra) + 7], fill=S.fade(LIGHT, kx))
    write(d, (cx, 300), "deep-sea cable, cut across", 30, S.TXT, kx, "Bold", "mm")
    write(d, (cx, 790), "about garden-hose thick", 30, HI, A(t, dur, 0.7, 0.78), "Bold", "mm")
    write(d, (cx, 836), "(simplified; designs vary)", 24, S.DIM, A(t, dur, 0.72, 0.8), "Regular", "mm")


def s_noise(d, t, dur):
    S.chrome(d, "STEP 4 · BOOSTED", "Every boost adds a little noise", "The signal falls, is boosted, falls again. Each amplifier adds a little noise, and it builds up along the way.", t, dur)
    k = A(t, dur, 0.02, 0.12)
    ox, oy, gw, gh = 180, 800, 1560, 480
    chalk_arrow(d, (ox, oy), (ox + gw + 30, oy), S.LINE, k, 4)
    chalk_arrow(d, (ox, oy), (ox, oy - gh - 30), S.LINE, k, 4)
    write(d, (ox + gw + 30, oy + 40), "distance", 28, S.DIM, k, "Regular", "rm")
    write(d, (ox + 20, oy - gh - 40), "power (log scale)", 28, S.DIM, k, "Regular", "lm")
    n = 7
    seg = gw / n
    ks = A(t, dur, 0.12, 0.7)
    sig, noise = [], []
    for i in range(n):
        x0 = ox + i * seg
        sig += [(x0, oy - 430), (x0 + seg, oy - 250)]
        lvl = 30 + 22 * i
        noise += [(x0, oy - lvl), (x0 + seg, oy - lvl)]
    chalk(d, sig, LIGHT, ks, 5)
    chalk(d, noise, BAD, A(t, dur, 0.3, 0.8), 5)
    ka = A(t, dur, 0.2, 0.6)
    for i in range(1, n):
        if i / n <= ka: amp_tri(d, ox + i * seg, oy - 470, 16, 1)
    write(d, (ox + gw / 2, oy - 520), "amplifiers", 28, OK, ka, "Bold", "mm")
    write(d, (ox + 1.3 * seg, oy - 200), "signal", 30, LIGHT, ks, "Bold", "mm")
    write(d, (ox + gw - 1.2 * seg, oy - 210), "noise builds up", 30, BAD, A(t, dur, 0.7, 0.8), "Bold", "mm")
    S.pill(d, (ox + gw / 2, 860), "a main limit on distance and speed", 26, HI, A(t, dur, 0.82, 0.9))


# ======================================================================= chapter 5: smeared + shared
def s_dispersion(d, t, dur):
    S.chrome(d, "STEP 5 · SMEARED + SHARED", "Flashes spread out", "Even laser light has a narrow spread of wavelengths, each a little different in speed. Flashes blur into each other.", t, dur)
    rows = [("start", 0.22, 0.06), ("after a long way", 0.5, 0.3), ("after much further", 0.95, 0.55)]
    for i, (lab, sig, a0) in enumerate(rows):
        kk = A(t, dur, a0, a0 + 0.14)
        y = 400 + i * 190
        write(d, (160, y - 40), lab, 32, S.TXT, kk, "Bold", "lm")
        baseline(d, 600, y + 40, 1150, kk)
        def f(u, sig=sig):
            v = 0
            for j, b in enumerate(BITS):
                if b: v += math.exp(-((u * 8 - (j + 0.5)) / sig) ** 2)
            return v * (0.22 / sig) ** 0.35
        wave(d, 600, y + 40, 1150, 90, 1, 0, LIGHT, kk, 5, f=f)
    for j, b in enumerate(BITS):
        write(d, (600 + (j + 0.5) * 1150 / 8, 300), str(b), 34, HI, A(t, dur, 0.02, 0.1), "Bold", "mm", mono=True)
    write(d, (160, 850), "bits blur together", 32, BAD, A(t, dur, 0.68, 0.76), "Bold", "mm")
    S.pill(d, (1180, 255), "fix: the receiver's maths undoes it", 24, OK, A(t, dur, 0.82, 0.9))


def s_wdm(d, t, dur):
    S.chrome(d, "STEP 5 · SMEARED + SHARED", "Many wavelengths, one fibre", "Each wavelength is its own channel. Combine them, send them together, split them apart at the far end.", t, dur)
    cols = [(240, 110, 110), LIGHT, (240, 220, 110), (150, 230, 140), (130, 200, 250), (200, 160, 250)]
    k = A(t, dur, 0.04, 0.2)
    for i, c in enumerate(cols):
        y = 300 + i * 80
        kk = clamp(k * 6 - i)
        chalk(d, [(150, y), (520, y), (640, 540)], c, kk, 4)
        for j in range(3):
            x = 200 + ((t * 120 + j * 110 + i * 37) % 300)
            if kk > 0.5: glow(d, (x, y), 9, c, 1)
    km = A(t, dur, 0.18, 0.3)
    S.line(d, [(640, 440), (760, 500), (760, 580), (640, 640)], S.TXT, 5, km, closed=True)
    write(d, (700, 690), "combine", 28, S.DIM, km, "Bold", "mm")
    kf = A(t, dur, 0.3, 0.42)
    fibre(d, 760, 1160, 540, kf, core=22, clad=50)
    for i, c in enumerate(cols):
        if kf > 0.5:
            x = 780 + ((t * 160 + i * 66) % 360)
            glow(d, (x, 540 + (i - 2.5) * 5), 9, c, 1)
    write(d, (960, 470), "one fibre", 30, S.TXT, kf, "Bold", "mm")
    ks = A(t, dur, 0.42, 0.55)
    S.line(d, [(1280, 440), (1160, 500), (1160, 580), (1280, 640)], S.TXT, 5, ks, closed=True)
    write(d, (1220, 690), "split", 28, S.DIM, ks, "Bold", "mm")
    for i, c in enumerate(cols):
        y = 300 + i * 80
        chalk(d, [(1280, 540), (1400, y), (1780, y)], c, clamp(ks * 6 - i), 4)
    kb = A(t, dur, 0.65, 0.77)
    sketch_box(d, (300, 770, 1620, 870), S.LINE, kb)
    write(d, (960, 820), "dozens of channels, often ~100 · all infrared, under 1 nm apart", 32, HI, kb, "Bold", "mm")


def s_capacity(d, t, dur):
    S.chrome(d, "STEP 5 · SMEARED + SHARED", "More than on and off", "Long-haul channels use brightness, phase and two polarisations: 100 Gb/s or more each, tens of Tb/s per fibre.", t, dur)
    k = A(t, dur, 0.02, 0.14)
    items = [("brightness", "how strong"), ("phase", "where in its wave"), ("polarisation × 2", "two ways it can vibrate")]
    for i, (a, b) in enumerate(items):
        kk = A(t, dur, 0.04 + i * 0.12, 0.14 + i * 0.12)
        y = 300 + i * 130
        sketch_box(d, (150, y, 790, y + 105), S.ACCENT, kk)
        write(d, (190, y + 38), a, 36, S.ACCENT, kk, "Bold", "lm")
        write(d, (190, y + 80), b, 28, S.DIM, (kk - 0.3) / 0.7, "Regular", "lm")
    kp = A(t, dur, 0.15, 0.35)
    wave(d, 830, 560, 300, 50, 2.5, t * 3, LIGHT, kp, 4)
    wave(d, 830, 560, 300, 35, 2.5, t * 3 + 1.4, mix(LIGHT, S.BG, 0.4), kp, 3)
    eq = [("1 channel", "100 Gb/s or more", A(t, dur, 0.42, 0.52)),
          ("× ~100 channels", "", A(t, dur, 0.52, 0.62)),
          ("1 fibre", "tens of Tb/s", A(t, dur, 0.62, 0.72))]
    for i, (a, b, kk) in enumerate(eq):
        y = 330 + i * 130
        write(d, (1220, y), a, 40, S.TXT, kk, "Bold", "lm")
        if b: write(d, (1220, y + 52), b, 34, HI, kk, "Bold", "lm")
    kc = A(t, dur, 0.78, 0.88)
    sketch_box(d, (150, 730, 1790, 830), HI, kc)
    write(d, (970, 780), "and one cable holds several fibre pairs (typical modern figures)", 32, HI, kc, "Bold", "mm")


# ======================================================================= chapter 6: light off
def s_landing(d, t, dur):
    S.chrome(d, "STEP 6 · LIGHT OFF", "Ashore, then across land", "The cable lands at a landing station, then fibre networks on land: data centres, exchanges, your street.", t, dur)
    k = A(t, dur, 0.02, 0.14)
    d.polygon([(120, 560), (360, 560), (440, 760), (120, 760)], fill=S.fade(SEA, k))
    chalk(d, [(150, 720), (360, 600), (420, 520)], S.TXT, k, 5)
    write(d, (230, 800), "sea", 28, S.DIM, k, "Regular", "mm")
    nodes = [("landing", "station", 440), ("data", "centre", 790), ("city", "exchange", 1140), ("street", "cabinet", 1490)]
    for i, (a, b, x) in enumerate(nodes):
        kk = A(t, dur, 0.12 + i * 0.12, 0.22 + i * 0.12)
        node(d, (x, 440, x + 270, 600), a, HI if i == 0 else S.TXT, kk, b)
        if i < 3:
            chalk(d, [(x + 270, 520), (x + 350, 520)], LIGHT, A(t, dur, 0.2 + i * 0.12, 0.26 + i * 0.12), 6)
    chalk_arrow(d, (1625, 600), (1625, 700), LIGHT, A(t, dur, 0.6, 0.66), 5)
    write(d, (1625, 740), "you", 34, HI, A(t, dur, 0.64, 0.7), "Bold", "mm")
    kr = A(t, dur, 0.72, 0.84)
    sketch_box(d, (500, 690, 1380, 830), S.LINE, kr)
    write(d, (940, 735), "routers along the way may turn light into", 30, S.TXT, kr, "Regular", "mm")
    write(d, (940, 785), "electricity and back, to read each packet's address", 30, S.TXT, (kr - 0.2) / 0.8, "Regular", "mm")


def s_photo(d, t, dur):
    S.chrome(d, "STEP 6 · LIGHT OFF", "Light back into bits", "A photodiode turns light into current. A circuit compares it with a threshold, and the bits come back out.", t, dur)
    k = A(t, dur, 0.02, 0.14)
    fibre(d, 120, 480, 420, k, core=12, clad=36)
    pulses(d, 120, 480, 420, BITS, t * 200, k, r=11, spacing=60)
    chalk_arrow(d, (480, 420), (560, 420), LIGHT, k, 5)
    photodiode(d, 660, 420, A(t, dur, 0.1, 0.22))
    write(d, (660, 530), "photodiode", 32, S.TXT, A(t, dur, 0.15, 0.25), "Bold", "mm")
    write(d, (660, 570), "photon in, electron freed", 26, S.DIM, A(t, dur, 0.2, 0.3), "Regular", "mm")
    kg = A(t, dur, 0.3, 0.42)
    gx, gy, bw = 900, 520, 110
    write(d, (gx, 280), "current", 30, S.DIM, kg, "Bold", "lm")
    rnd = random.Random(3)
    pts = []
    for i, b in enumerate(BITS):
        for j in range(6):
            pts.append((gx + i * bw + j * bw / 5, gy - (170 if b else 20) - rnd.uniform(-14, 14)))
    chalk(d, pts, S.ACCENT, A(t, dur, 0.32, 0.5), 4)
    kt = A(t, dur, 0.5, 0.58)
    for x in range(gx, gx + 8 * bw, 30):
        chalk(d, [(x, gy - 95), (x + 16, gy - 95)], HI, kt, 3)
    write(d, (gx + 8 * bw - 10, gy - 125), "threshold", 26, HI, kt, "Bold", "rm")
    for i, b in enumerate(BITS):
        write(d, (gx + i * bw + bw / 2, 600), str(b), 54, OK, A(t, dur, 0.58 + i * 0.03, 0.62 + i * 0.03), "Bold", "mm", mono=True)
    kb = A(t, dur, 0.82, 0.9)
    S.pill(d, (960, 740), "long-haul receivers also read the phase, using their own laser", 26, S.DIM, kb)


def s_home(d, t, dur):
    S.chrome(d, "STEP 6 · LIGHT OFF", "The last stretch", "A passive splitter shares one fibre between a group of homes. A box at home turns light into Ethernet, then Wi-Fi.", t, dur)
    k = A(t, dur, 0.02, 0.14)
    fibre(d, 120, 470, 560, k, core=10, clad=28)
    write(d, (295, 490), "from the exchange", 28, S.DIM, k, "Regular", "mm")
    ks = A(t, dur, 0.12, 0.24)
    S.line(d, [(470, 520), (560, 560), (470, 600)], S.TXT, 5, ks, closed=True)
    write(d, (520, 660), "splitter", 28, S.TXT, ks, "Bold", "mm")
    for i in range(5):
        y = 330 + i * 115
        kk = A(t, dur, 0.2 + i * 0.04, 0.28 + i * 0.04)
        chalk(d, [(560, 560), (700, y), (820, y)], LIGHT if i == 2 else mix(LIGHT, S.BG, 0.5), kk, 4)
        # house
        hx = 840
        S.line(d, [(hx, y + 20), (hx, y - 15), (hx + 30, y - 40), (hx + 60, y - 15), (hx + 60, y + 20)], HI if i == 2 else S.DIM, 4, kk, closed=True)
    kh = A(t, dur, 0.42, 0.54)
    chalk_arrow(d, (920, 560), (1010, 560), LIGHT, kh, 5)
    node(d, (1020, 490, 1250, 630), "box", HI, kh, "light to Ethernet", 34)
    kr = A(t, dur, 0.55, 0.66)
    chalk_arrow(d, (1255, 560), (1330, 560), S.ACCENT, kr, 5)
    node(d, (1340, 490, 1530, 630), "router", S.ACCENT, kr, None, 34)
    kw = A(t, dur, 0.66, 0.8)
    for i in range(3):
        r = 40 + i * 35
        S.line(d, [(1560 + r * math.cos(a), 560 + r * math.sin(a)) for a in [(-0.6 + j * 0.1) for j in range(13)]], S.ACCENT, 4, clamp(kw * 3 - i))
    write(d, (1690, 470), "Wi-Fi", 32, S.ACCENT, kw, "Bold", "mm")
    write(d, (1690, 680), "your phone", 28, S.DIM, kw, "Regular", "mm")


def s_latency(d, t, dur):
    S.chrome(d, "STEP 6 · LIGHT OFF", "How long did it take?", "Light in glass: about 200,000 km/s, roughly 2/3 of its speed in a vacuum. About 5 µs per km.", t, dur)
    k = A(t, dur, 0.02, 0.14)
    rows = [("light in a vacuum", "~300,000 km/s", S.DIM), ("light in glass", "~200,000 km/s", HI), ("so, per kilometre", "~5 microseconds", S.TXT)]
    for i, (a, b, col) in enumerate(rows):
        kk = A(t, dur, 0.04 + i * 0.12, 0.14 + i * 0.12)
        write(d, (180, 310 + i * 85), a, 38, S.DIM, kk, "Bold", "lm")
        write(d, (780, 310 + i * 85), b, 42, col, kk, "Bold", "lm")
    x0, x1, y = 180, 1740, 690
    kb = A(t, dur, 0.45, 0.55)
    chalk(d, [(x0, y), (x1, y)], S.TXT, kb, 6)
    write(d, ((x0 + x1) / 2, y - 50), "6,000 km of cable (example)", 32, S.TXT, kb, "Bold", "mm")
    kp = A(t, dur, 0.55, 0.75)
    glow(d, (x0 + (x1 - x0) * kp, y), 16, LIGHT, kp if kp < 0.999 else 1)
    write(d, (x0 + 380, y + 80), "≈ 30 ms one way", 40, HI, A(t, dur, 0.7, 0.78), "Bold", "mm")
    write(d, (x1 - 400, y + 80), "≈ 60 ms there and back", 40, HI, A(t, dur, 0.76, 0.84), "Bold", "mm")
    S.pill(d, (1400, 400), "set by distance, not your plan", 26, S.ACCENT, A(t, dur, 0.86, 0.93))


def s_whyglass(d, t, dur):
    S.chrome(d, "STEP 6 · LIGHT OFF", "Why glass, not copper?", "Far lower loss at high data rates, vastly more capacity, no electrical interference, thin and light.", t, dur)
    k = A(t, dur, 0.02, 0.12)
    write(d, (1050, 290), "copper", 40, S.DIM, k, "Bold", "mm")
    write(d, (1500, 290), "glass fibre", 40, HI, k, "Bold", "mm")
    rows = [("loss at high data rates", "high", "very low"), ("capacity", "limited", "enormous"),
            ("electrical interference", "picks it up", "immune"), ("size and weight", "heavier", "thin, light")]
    for i, (a, c, g) in enumerate(rows):
        kk = A(t, dur, 0.12 + i * 0.15, 0.24 + i * 0.15)
        y = 380 + i * 115
        sketch_box(d, (140, y - 45, 1780, y + 45), S.LINE, kk)
        write(d, (180, y), a, 34, S.TXT, kk, "Bold", "lm")
        write(d, (1050, y), c, 32, S.DIM, (kk - 0.2) / 0.8, "Regular", "mm")
        write(d, (1500, y), g, 34, OK, (kk - 0.3) / 0.7, "Bold", "mm")
        tick(d, (1690, y), 18, OK, (kk - 0.5) / 0.5)


# ======================================================================= recap + end
def s_recap(d, t, dur):
    S.chrome(d, "RECAP", "One bit, one ocean", "Laser flashes. Trapped by reflection. Fading, so boosted. Many wavelengths share. A photodiode reads them.", t, dur)
    rows = [("1", "bits become infrared flashes"), ("2", "total internal reflection traps them"),
            ("3", "scattering slowly dims them"), ("4", "amplifiers every 50–100 km"),
            ("5", "many wavelengths share a fibre"), ("6", "a photodiode turns light to bits")]
    for i, (n, s) in enumerate(rows):
        kk = A(t, dur, 0.05 + i * 0.12, 0.15 + i * 0.12)
        col, row = i % 2, i // 2
        x, y = 140 + col * 830, 280 + row * 175
        sketch_box(d, (x, y, x + 800, y + 145), HI if i == 1 else S.LINE, kk)
        write(d, (x + 40, y + 72), n, 56, HI, kk, "Bold", "lm")
        write(d, (x + 100, y + 72), s, 34, S.TXT, (kk - 0.3) / 0.7, "Bold", "lm")


def s_end(d, t, dur):
    k = A(t, dur, 0.02, 0.14)
    write(d, (W // 2, 270), "NEXT EPISODE", 40, S.ACCENT, k, "Bold", "mm")
    write(d, (W // 2, 390), "How does a robot vacuum", 88, S.TXT, A(t, dur, 0.08, 0.3), "Bold", "mm")
    write(d, (W // 2, 490), "map your home?", 88, S.TXT, A(t, dur, 0.18, 0.4), "Bold", "mm")
    ke = A(t, dur, 0.4, 0.55)
    S.circle(d, (960, 690), 80, S.PANEL, S.LINE, 5, ke)
    S.circle(d, (960, 690), 22, None, S.ACCENT, 4, ke)
    for i in range(10):
        a = i / 10 * 2 * math.pi + t
        chalk(d, [(960 + 30 * math.cos(a), 690 + 30 * math.sin(a)), (960 + 200 * math.cos(a), 690 + 200 * math.sin(a) * 0.5)], mix(S.BG, S.BAD, 0.6), A(t, dur, 0.5, 0.65), 2)
    write(d, (W // 2, 900), "Subscribe so you don't miss it", 40, S.DIM, A(t, dur, 0.6, 0.75), "Regular", "mm")


# ======================================================================= scenes + narration
SCENES = [
    ("01_hook", s_hook, 14), ("02_cover", s_cover, 14),
    ("03_bits", s_bits, 16), ("04_laser", s_laser, 16), ("05_fast", s_fast, 16),
    ("06_anatomy", s_anatomy, 16), ("07_refract", s_refract, 16), ("08_tir", s_tir, 16), ("09_modes", s_modes, 16),
    ("10_loss", s_loss, 16), ("11_scatter", s_scatter, 16), ("12_bend", s_bend, 16),
    ("13_problem", s_problem, 16), ("14_edfa", s_edfa, 16), ("15_repeater", s_repeater, 16), ("16_noise", s_noise, 16),
    ("17_dispersion", s_dispersion, 16), ("18_wdm", s_wdm, 16), ("19_capacity", s_capacity, 16),
    ("20_landing", s_landing, 16), ("21_photo", s_photo, 16), ("22_home", s_home, 16), ("23_latency", s_latency, 16),
    ("24_whyglass", s_whyglass, 16),
    ("25_recap", s_recap, 16), ("26_end", s_end, 8),
]

NARRATION = {
 "01_hook": "If you're watching a video from another continent, it very likely crossed the ocean as flashes of light, racing through a glass thread about as thick as a human hair, in a cable lying on the sea floor. So what actually happens to one bit of your data on that trip? Let's follow it.",
 "02_cover": "Here's the route. First, the bit is turned into light. Then the light is trapped inside the glass. It slowly fades, so it has to be boosted. It gets smeared, and it has to share the fibre. And finally, it's turned back into electricity, near you.",
 "03_bits": "Step one: light on. Inside a computer, a bit is a voltage: high for one, low for zero. To send it down a fibre, the simplest scheme is to switch a light. A flash of light means one. Darkness, or very dim light, means zero. Flash, dark, flash, flash.",
 "04_laser": "The light comes from a tiny semiconductor laser. A modulator switches or shapes its beam, billions of times a second, following the data. And you couldn't see this light. Long-distance links use infrared, usually around fifteen hundred and fifty nanometres. We'll draw it in orange.",
 "05_fast": "So how short is one flash? Take an example link carrying ten billion bits per second. Each bit lasts just a tenth of a nanosecond. In that time, light in glass travels about two centimetres. So each flash is a little packet of light, about two centimetres long, racing down the fibre.",
 "06_anatomy": "Step two: trapped. Here's a fibre, cut across, and drawn to scale. In the middle is the core, where the light travels. In long-distance fibre, it's only about nine micrometres wide. Around it is the cladding, also glass, a hundred and twenty five micrometres across: roughly a hair's width. Then a plastic coating protects it.",
 "07_refract": "So why does light stay in the core? The core and the cladding are both glass, but they're made very slightly different. Light travels a little slower in the core. And when light passes from the core into the cladding, it bends, tilting further towards the boundary.",
 "08_tir": "Now, here's the clever bit. Make the light hit the boundary at a shallower and shallower angle. Past a certain point, called the critical angle, none of it escapes. It all reflects back into the core. That's total internal reflection. In real fibre, light travelling within a few degrees of the fibre's axis stays trapped, kilometre after kilometre.",
 "09_modes": "That zigzag picture is a simplification. In a fatter core, light can take many paths, and the steeper ones take longer, so a sharp flash arrives smeared out. That's multimode fibre, fine for short links inside buildings. Long-distance fibre has that tiny core, so the light travels in just one way, one mode, and the flash stays sharp.",
 "10_loss": "Step three: fading. Even the best glass loses a little light. Modern fibre typically loses about zero point two decibels per kilometre, near fifteen fifty nanometres. That sounds tiny, but it adds up. After about fifteen kilometres, half the light is gone. After a hundred kilometres, only about one percent is left.",
 "11_scatter": "Where does it go? Mostly, it's scattered. As glass cools, it freezes in tiny, random variations, much smaller than the wavelength of light, and they knock some light off course. It's the same kind of scattering that makes the sky blue, and it gets much weaker at longer wavelengths. Impurities absorb a little too. Near fifteen fifty nanometres, the glass is at its clearest.",
 "12_bend": "Bends can cause loss too. Along a gentle curve, the light still meets the boundary at a shallow angle, so it stays trapped. But in a tight bend, it hits the wall too steeply, and leaks out. That's why fibre is laid in gentle curves, and protected inside its cable.",
 "13_problem": "Step four: boosted. Now our bit has to cross an ocean. Take an example cable, six thousand kilometres long. At zero point two decibels per kilometre, that's twelve hundred decibels of loss. Nothing usable would arrive. So the light needs a boost, roughly every fifty to a hundred kilometres.",
 "14_edfa": "And it's boosted without ever becoming electricity. Inside each amplifier is a coil of fibre, doped with a rare earth element called erbium. A pump laser lifts the erbium ions into an excited state. When our faint signal passes through, it triggers them to release more light, at the same wavelength, and in step with it. The flash comes out much stronger.",
 "15_repeater": "These amplifiers sit in sealed housings, built into the cable on the sea floor. They need power, so a copper layer inside the cable carries direct current, at thousands of volts, fed from stations on the shore. In the deep ocean, the whole cable is roughly as thick as a garden hose.",
 "16_noise": "But every amplifier also adds a little random light of its own: noise. One amplifier adds very little. But dozens, one after another, add up. The signal falls, gets boosted, and falls again, while the noise slowly builds. That's one of the main limits on how far, and how fast, a link can go.",
 "17_dispersion": "Step five: smeared and shared. Even laser light contains a narrow spread of wavelengths, and in glass, each travels at a slightly different speed. Over a long distance, each flash spreads out, until neighbouring bits start to blur together. That's called chromatic dispersion. In modern systems, the receiver's signal processing works out the smearing, and undoes it.",
 "18_wdm": "And our bit isn't alone. One fibre carries many wavelengths at once, each one its own channel. Think of them as different colours, although they're all invisible infrared, often less than a nanometre apart. A multiplexer combines them, and at the far end, they're split apart again. One fibre can carry dozens of channels, often around a hundred.",
 "19_capacity": "And modern long-distance channels do more than flash on and off. They encode bits in the light's brightness, its phase, and two polarisations at once. So one channel can carry a hundred billion bits per second, or more. Multiply by around a hundred channels, and one fibre carries tens of terabits per second. And a cable holds several fibre pairs.",
 "20_landing": "Step six: light off. At the far coast, the cable comes ashore at a landing station. From there, the signal joins fibre networks on land: through data centres and exchanges, across the city, to a cabinet near your street. Along the way, routers may turn it into electricity and back, to read where each packet is going.",
 "21_photo": "At each receiver, the light meets a photodiode. Each photon it absorbs can free an electron, so bright light makes a current, and darkness makes almost none. A circuit compares the current with a threshold, and out come the bits again: one, zero, one, one. Long-distance receivers go further, mixing in their own laser to read the phase too.",
 "22_home": "If you have fibre to your home, the last stretch is often shared. A passive splitter divides one fibre's light between a group of homes. At your house, a small box turns the light into ordinary electrical signals, Ethernet, for your router. And your router sends it on to your phone by radio, as Wi-Fi.",
 "23_latency": "So how long did the trip take? In glass, light travels at about two thirds of its speed in a vacuum: roughly two hundred thousand kilometres per second. That's about five microseconds per kilometre. So six thousand kilometres takes about thirty milliseconds one way, and sixty there and back. A faster internet plan can't change that. It's set by the distance.",
 "24_whyglass": "So why glass, and not copper? At high data rates, copper loses signal much faster, so it would need boosting far more often. Fibre carries vastly more data. Light in glass isn't disturbed by electrical interference from motors or power lines. And fibre is thin and light. That's why it carries almost all the traffic between continents.",
 "25_recap": "Right, let's recap. A laser turns bits into flashes of infrared light. Total internal reflection keeps them in a core about nine micrometres wide. Scattering slowly dims them, so amplifiers boost them every fifty to a hundred kilometres. Many wavelengths share one fibre. And a photodiode turns the light back into bits.",
 "26_end": "Next episode: how does a robot vacuum map your home? Thanks for watching, and subscribe, so you don't miss it.",
}
OUTPUT = "fibre_optic_internet_ep29_narrated.mp4"


def render(name, fn, dur): S.render_to("ep29", name, fn, dur)


if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(S.preview("ep29", SCENES))
