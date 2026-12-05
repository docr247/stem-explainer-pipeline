"""Tech 101, episode 32: How does face unlock recognise you?  (chalk style, myth-buster format)

Three myths, tested: 1 "a photo can fool it" (depends: depth sensing rejects flat photos, some camera-only
systems are weaker), 2 "it stores a picture of your face" (mostly false: an embedding / template, kept
encrypted in a secure area), 3 "it needs light" (false for infrared systems).
Chapters: 1 find + align, 2 myth 1 (pixels, structured light, triangulation, depth map, time of flight),
3 myth 2 (network, embedding space, training, enrolment, secure storage), 4 match (distance, threshold,
odds), 5 myth 3 (flood illuminator), 6 living with it (template updates, attention, passcode fallback).

Numbers are labelled as examples: a 128-number embedding is a common example size; "about 1 in a million"
is one maker's published figure for a random stranger; ~2 ns is the light round trip for 30 cm.
No brands, logos or real people: generic sketches only.
"""
import math, sys, random
import style
from style import clamp, ease, prog, grow, mix
from ep4 import A, lerp, write, sketch_box, node, cross, tick
from ep20 import chalk, chalk_arrow, wave
from ep14 import verdict, myth_card

S = style.get("chalk")
W, H, FPS = S.W, S.H, S.FPS
VOICE, SPEED, LANG = S.VOICE, S.SPEED, S.LANG

HI, OK, BAD = S.HILITE, S.GOOD, S.BAD
IR = S.EXTRA                       # infrared (really invisible), drawn in purple
SKIN = mix(S.BG, (230, 200, 170), 0.22)
CHIP = mix(S.BG, S.LINE, 0.12)


# ======================================================================= drawing helpers
def _rot(cx, cy, a):
    ca, sa = math.cos(a), math.sin(a)
    return lambda x, y: (cx + x * ca - y * sa, cy + x * sa + y * ca)


def face(d, cx, cy, s, col, k, st=S, tilt=0.0, fill=None, feat=True):
    """A generic hand-drawn face: oval head, ears, eyes, brows, nose and mouth (s=1: 220 x 290 px)."""
    if k <= 0.01: return
    R = _rot(cx, cy, tilt)
    head = [R(110 * s * math.cos(a), 145 * s * math.sin(a)) for a in [i / 40 * 2 * math.pi for i in range(41)]]
    if fill: d.polygon(head, fill=st.fade(fill, k))
    chalk(d, head, col, k, max(3, int(5 * s)), st)
    if not feat: return
    kf = clamp(k * 1.5 - 0.5)
    w = max(2, int(4 * s))
    for sx in (-1, 1):
        ex, ey = 42 * sx * s, -22 * s
        chalk(d, [R(ex + 16 * s * math.cos(a), ey + 9 * s * math.sin(a)) for a in [i / 16 * 2 * math.pi for i in range(17)]], col, kf, w, st)
        chalk(d, [R(ex - 24 * s * sx, ey - 26 * s), R(ex, ey - 32 * s), R(ex + 24 * s * sx, ey - 27 * s)], col, kf, w, st)
        chalk(d, [R(sx * 110 * s, -20 * s), R(sx * 124 * s, -6 * s), R(sx * 122 * s, 24 * s), R(sx * 108 * s, 34 * s)], col, kf, w, st)
    chalk(d, [R(-2 * s, -8 * s), R(-14 * s, 38 * s), R(4 * s, 44 * s)], col, kf, w, st)
    chalk(d, [R(x * s, 78 * s + 10 * s * (1 - (x / 40) ** 2)) for x in range(-40, 41, 8)], col, kf, w, st)


def depth(u, v):
    """Toy depth of a face at normalised (u, v) inside the head oval: 0 far .. 1 near."""
    r2 = u * u + v * v
    if r2 >= 1: return None
    base = math.sqrt(1 - r2) * 0.7
    nose = 0.45 * math.exp(-(u / 0.15) ** 2 - ((v - 0.08) / 0.26) ** 2)
    eyes = -0.16 * sum(math.exp(-((u - sx * 0.38) / 0.15) ** 2 - ((v + 0.15) / 0.1) ** 2) for sx in (-1, 1))
    return clamp(base + nose + eyes)


def depth_col(z, st=S): return mix(mix(st.BG, st.BLUE, 0.9), st.HILITE, z) if z < 0.6 else mix(st.HILITE, st.BAD, (z - 0.6) / 0.4)


def face_dots(d, cx, cy, s, k, st=S, mode="ir", flat=False, step=0.1, shift=0.0, r=None):
    """Dot grid over the head oval. mode 'ir' = projected dots, 'depth' = coloured by depth."""
    if k <= 0.01: return
    r = r or 4.2 * s
    n = int(2 / step) + 1
    pts = []
    for i in range(n):
        for j in range(n):
            u, v = -1 + i * step, -1 + j * step
            z = depth(u, v)
            if z is None: continue
            if flat: z = 0.45
            pts.append((u, v, z))
    pts.sort(key=lambda p: (p[1], p[0]))
    m = int(len(pts) * clamp(k * 1.2))
    for u, v, z in pts[:m]:
        x, y = cx + u * 110 * s + shift * z * 30 * s, cy + v * 145 * s
        col = IR if mode == "ir" else depth_col(z, st)
        rr = r * (0.85 if mode == "ir" else 1.25)
        d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=st.fade(col, k))


def phone(d, x0, y0, w, h, k, st=S, col=None, screen=None):
    """A generic phone: rounded body, a sensor strip at the top."""
    if k <= 0.01: return
    sketch_box(d, (x0, y0, x0 + w, y0 + h), col or st.TXT, k, int(w * 0.14), 5, fill=screen, st=st)
    chalk(d, [(x0 + w * 0.32, y0 + h * 0.045), (x0 + w * 0.68, y0 + h * 0.045)], st.DIM, k, 6, st)


def lock(d, cx, cy, s, col, k, open_=0.0, st=S):
    if k <= 0.01: return
    sketch_box(d, (cx - 34 * s, cy, cx + 34 * s, cy + 52 * s), col, k, int(8 * s), max(3, int(4 * s)), st=st)
    lift = 26 * s * ease(open_)
    pts = [(cx - 22 * s, cy - lift)] + [(cx + 22 * s * math.cos(a), cy - lift - 6 * s - 26 * s * math.sin(a))
                                       for a in [math.pi - i / 14 * math.pi for i in range(15)]] + [(cx + 22 * s, cy - (0 if open_ < 0.5 else lift))]
    chalk(d, pts, col, k, max(3, int(5 * s)), st)
    S_ = st
    S_.circle(d, (cx, cy + 22 * s), 6 * s, col, None, 2, k)


def numbers_col(d, x, y, vals, k, st=S, size=30, col=None, gap=44):
    """A vertical list of numbers in square brackets (an embedding)."""
    if k <= 0.01: return
    for i, v in enumerate(vals):
        kk = clamp(k * len(vals) - i)
        write(d, (x, y + i * gap), v, size, col or st.TXT, kk, "Bold", "mm", mono=True, st=st)
    h = gap * len(vals)
    for sx in (-1, 1):
        bx = x + sx * 90
        chalk(d, [(bx - sx * 14, y - 30), (bx, y - 30), (bx, y + h - 14), (bx - sx * 14, y + h - 14)], st.DIM, k, 4, st)


EMB = ["0.12", "-0.80", "0.33", "1.07", "-0.41", "...", "0.58"]


def cluster(rnd, c, n, spread):
    return [(c[0] + rnd.gauss(0, spread), c[1] + rnd.gauss(0, spread)) for _ in range(n)]


def space_axes(d, x0, y0, x1, y1, k, st=S):
    sketch_box(d, (x0, y0, x1, y1), st.LINE, k, st=st)
    for i in range(1, 6):
        xx = x0 + (x1 - x0) * i / 6
        yy = y0 + (y1 - y0) * i / 6
        chalk(d, [(xx, y0 + 10), (xx, y1 - 10)], mix(st.BG, st.LINE, 0.18), k, 2, st)
        chalk(d, [(x0 + 10, yy), (x1 - 10, yy)], mix(st.BG, st.LINE, 0.18), k, 2, st)


def dot(d, p, r, col, k, st=S):
    if k <= 0.01: return
    d.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=st.fade(col, k))


# ======================================================================= hook + cover
def s_hook(d, t, dur):
    S.chrome(d, "", "", "It works in the dark, it isn't fooled by a flat photo, and yet it keeps no photo of you.", t, dur)
    k = A(t, dur, 0.0, 0.12)
    phone(d, 240, 300, 300, 560, k)
    kl = A(t, dur, 0.08, 0.18)
    lock(d, 390, 520, 1.5, HI if t / dur < 0.62 else OK, kl, open_=A(t, dur, 0.6, 0.7))
    write(d, (390, 700), "locked" if t / dur < 0.62 else "unlocked", 36, HI if t / dur < 0.62 else OK, kl, "Bold", "mm")
    kf = A(t, dur, 0.15, 0.3)
    face(d, 1300, 560, 1.35, S.TXT, kf, fill=SKIN)
    # invisible beam from the phone to the face
    kb = A(t, dur, 0.3, 0.42)
    for a in (-0.18, -0.06, 0.06, 0.18):
        chalk(d, [(545, 340), (1110, 560 + a * 900)], mix(S.BG, IR, 0.55), kb, 2)
    face_dots(d, 1300, 560, 1.35, A(t, dur, 0.38, 0.6), step=0.11)
    S.pill(d, (1300, 300), "invisible infrared, drawn in purple", 26, IR, A(t, dur, 0.42, 0.52))
    tick(d, (1580, 830), 30, OK, A(t, dur, 0.68, 0.76))
    write(d, (1300, 830), "it's you", 40, OK, A(t, dur, 0.66, 0.74), "Bold", "mm")


def s_cover(d, t, dur):
    S.chrome(d, "", "Three myths, tested", "Myth 1: a photo fools it. Myth 2: it keeps your picture. Myth 3: it needs light. Plus how it decides.", t, dur)
    myths = [("1", "A photo of you", "can fool it"), ("2", "It keeps a picture", "of your face"), ("3", "It needs light", "to work")]
    for i, (n, a, b) in enumerate(myths):
        kk = A(t, dur, 0.08 + i * 0.14, 0.2 + i * 0.14)
        x = 140 + i * 560
        sketch_box(d, (x, 290, x + 520, 560), S.LINE, kk)
        write(d, (x + 30, 340), f"MYTH {n}", 34, HI, kk, "Bold", "lm")
        write(d, (x + 30, 420), a, 42, S.TXT, (kk - 0.3) / 0.7, "Bold", "lm")
        write(d, (x + 30, 480), b, 42, S.TXT, (kk - 0.4) / 0.6, "Bold", "lm")
        write(d, (x + 470, 340), "?", 60, HI, (kk - 0.6) / 0.4, "Bold", "mm")
    steps = ["find", "measure", "encode", "compare"]
    kp = A(t, dur, 0.6, 0.72)
    for i, s_ in enumerate(steps):
        kk = clamp(kp * 4 - i)
        x = 250 + i * 400
        node(d, (x, 640, x + 280, 760), s_, S.ACCENT, kk)
        if i < 3: chalk_arrow(d, (x + 290, 700), (x + 390, 700), S.DIM, kk, 4)
    write(d, (W // 2, 800), "and how it actually decides", 30, S.DIM, kp, "Regular", "mm")


# ======================================================================= chapter 1: find the face
def s_find(d, t, dur):
    S.chrome(d, "STEP 1 · FIND THE FACE", "Where is the face?", "The image is a grid of numbers. A detector scans it for face-like patterns and boxes the best match.", t, dur)
    k = A(t, dur, 0.02, 0.14)
    x0, y0, x1, y1 = 160, 270, 1060, 860
    sketch_box(d, (x0, y0, x1, y1), S.LINE, k, fill=mix(S.BG, (0, 0, 0), 0.15))
    # a little scene: a window, a lamp, and the face
    chalk(d, [(220, 330), (420, 330), (420, 520), (220, 520), (220, 330)], S.DIM, k, 3)
    chalk(d, [(320, 330), (320, 520)], S.DIM, k, 3)
    chalk(d, [(940, 860), (940, 560), (900, 520), (1000, 520), (940, 560)], S.DIM, k, 3)
    face(d, 640, 590, 0.95, S.TXT, A(t, dur, 0.05, 0.18), fill=SKIN)
    # scanning windows
    ks = A(t, dur, 0.2, 0.62)
    if 0.01 < ks < 0.999:
        sizes = [(180, 220), (260, 320)]
        idx = int(ks * 24)
        sw, sh = sizes[idx // 12]
        cx = x0 + 20 + ((idx % 12) % 4) * (x1 - x0 - sw - 40) / 3
        cy = y0 + 20 + ((idx % 12) // 4) * (y1 - y0 - sh - 40) / 2
        chalk(d, [(cx, cy), (cx + sw, cy), (cx + sw, cy + sh), (cx, cy + sh), (cx, cy)], S.ACCENT, 1, 4)
    kb = A(t, dur, 0.62, 0.72)
    chalk(d, [(510, 420), (770, 420), (770, 760), (510, 760), (510, 420)], OK, kb, 6)
    write(d, (640, 395), "face: 98% (example)", 28, OK, kb, "Bold", "mm")
    # right: zoom into pixels
    kz = A(t, dur, 0.3, 0.45)
    write(d, (1460, 300), "what the chip sees", 32, S.TXT, kz, "Bold", "mm")
    rnd = random.Random(32)
    for i in range(6):
        for j in range(6):
            v = int(60 + 150 * (0.5 + 0.5 * math.sin(i * 0.9 + j * 0.5)) * rnd.uniform(0.85, 1))
            x, y = 1230 + i * 78, 350 + j * 78
            d.rectangle([x, y, x + 74, y + 74], fill=S.fade(mix(S.BG, S.TXT, v / 255), kz))
            if (i + j) % 2 == 0:
                write(d, (x + 37, y + 37), str(v), 22, S.BG if v > 140 else S.TXT, (kz - 0.4) / 0.6, "Bold", "mm", mono=True)
    write(d, (1460, 850), "brightness numbers", 28, S.DIM, kz, "Regular", "mm")


def s_align(d, t, dur):
    S.chrome(d, "STEP 1 · FIND THE FACE", "Line it up", "Find a few landmarks (eyes, nose, mouth corners), then rotate and scale to a standard upright crop.", t, dur)
    k = A(t, dur, 0.02, 0.15)
    tilt = 0.32
    cx, cy, s = 460, 570, 1.25
    face(d, cx, cy, s, S.TXT, k, tilt=tilt, fill=SKIN)
    R = lambda x, y: _rot(cx, cy, tilt)(x * s, y * s)
    marks = [(-42, -22), (42, -22), (0, 40), (-38, 78), (38, 78)]
    for i, (x, y) in enumerate(marks):
        kk = A(t, dur, 0.18 + i * 0.05, 0.24 + i * 0.05)
        S.circle(d, R(x, y), 11, HI, None, 3, kk)
    write(d, (460, 300), "5 landmarks", 34, HI, A(t, dur, 0.2, 0.3), "Bold", "mm")
    ka = A(t, dur, 0.45, 0.56)
    chalk_arrow(d, (780, 570), (1000, 570), S.TXT, ka, 6)
    write(d, (890, 520), "rotate + scale", 28, S.DIM, ka, "Bold", "mm")
    kc = A(t, dur, 0.52, 0.66)
    sketch_box(d, (1080, 290, 1660, 850), S.ACCENT, kc, fill=mix(S.BG, (0, 0, 0), 0.15))
    face(d, 1370, 570, 1.45, S.TXT, kc, fill=SKIN)
    for x, y in marks:
        S.circle(d, (1370 + x * 1.45, 570 + y * 1.45), 11, HI, None, 3, A(t, dur, 0.66, 0.72))
    kg = A(t, dur, 0.72, 0.82)
    for yy in (570 - 22 * 1.45, 570 + 78 * 1.45):
        for x in range(1100, 1650, 36):
            chalk(d, [(x, yy), (x + 18, yy)], S.ACCENT, kg, 2)
    write(d, (1370, 885), "same size and angle every time", 28, S.ACCENT, kg, "Bold", "mm")


# ======================================================================= chapter 2: myth 1
def photo(d, cx, cy, s, k, st=S, col=None):
    """A printed photo held up: a white-ish card with a face drawn on it."""
    if k <= 0.01: return
    w, h = 170 * s, 220 * s
    sketch_box(d, (cx - w, cy - h, cx + w, cy + h), col or st.TXT, k, 10, 5, fill=mix(st.BG, st.TXT, 0.12), st=st)
    face(d, cx, cy, s * 1.05, st.TXT, k, st, fill=SKIN)


def s_m1_claim(d, t, dur):
    S.chrome(d, "STEP 2 · MYTH 1", "\"Hold up a photo and it unlocks\"", "A fair worry: from the front, a good photo looks just like the face.", t, dur)
    myth_card(d, (140, 280, 900, 460), 1, "A photo of you can fool it", A(t, dur, 0.04, 0.2))
    phone(d, 340, 520, 220, 360, A(t, dur, 0.2, 0.32))
    lock(d, 450, 660, 1.0, HI, A(t, dur, 0.25, 0.35))
    kp = A(t, dur, 0.35, 0.5)
    photo(d, 1350, 590, 1.15, kp)
    chalk(d, [(1100, 900), (1160, 790)], S.DIM, kp, 8)
    write(d, (1060, 860), "hand", 26, S.DIM, kp, "Regular", "mm")
    kq = A(t, dur, 0.55, 0.65)
    chalk_arrow(d, (1140, 590), (590, 640), S.DIM, kq, 4)
    write(d, (860, 560), "will it unlock?", 40, HI, kq, "Bold", "mm")


def s_flat(d, t, dur):
    S.chrome(d, "STEP 2 · MYTH 1", "A camera sees pixels, not shape", "To an ordinary camera, a real face and a sharp photo of it can give almost the same image.", t, dur)
    k1 = A(t, dur, 0.04, 0.18)
    face(d, 330, 470, 1.0, S.TXT, k1, fill=SKIN)
    write(d, (330, 690), "real face (round)", 32, OK, k1, "Bold", "mm")
    k2 = A(t, dur, 0.14, 0.28)
    sketch_box(d, (180, 730, 480, 760), S.TXT, k2, 6, 4)
    write(d, (330, 810), "photo, side view (flat)", 32, BAD, k2, "Bold", "mm")
    # arrows to camera images
    ka = A(t, dur, 0.3, 0.42)
    chalk_arrow(d, (520, 470), (720, 470), S.DIM, ka, 5)
    chalk_arrow(d, (520, 745), (720, 600), S.DIM, ka, 5)
    write(d, (620, 420), "camera", 26, S.DIM, ka, "Regular", "mm")
    kc = A(t, dur, 0.4, 0.6)
    for n, (x, lab) in enumerate(((760, "image of the face"), (1290, "image of the photo"))):
        kk = clamp(kc * 2 - n)
        sketch_box(d, (x, 300, x + 440, 760), S.LINE, kk, fill=mix(S.BG, (0, 0, 0), 0.15))
        rnd = random.Random(5)
        for i in range(9):
            for j in range(11):
                u, v = (i - 4) / 4.2, (j - 5) / 5.3
                z = depth(u, v)
                c = mix(S.BG, (225, 200, 175), 0.1) if z is None else mix(S.BG, (225, 200, 175), 0.25 + 0.5 * z + rnd.uniform(-0.04, 0.04))
                d.rectangle([x + 22 + i * 44, y_ := 315 + j * 40, x + 62 + i * 44, y_ + 36], fill=S.fade(c, kk))
        write(d, (x + 220, 800), lab, 30, S.TXT, kk, "Bold", "mm")
    write(d, (1260, 530), "≈", 70, HI, A(t, dur, 0.62, 0.7), "Bold", "mm")
    S.pill(d, (1260, 870), "so many systems also measure depth", 26, HI, A(t, dur, 0.75, 0.84))


def s_dots(d, t, dur):
    S.chrome(d, "STEP 2 · MYTH 1", "Thousands of invisible dots", "A projector throws a known pattern of infrared dots onto your face. An infrared camera photographs them.", t, dur)
    k = A(t, dur, 0.02, 0.14)
    # phone top edge, seen from the front, enlarged
    sketch_box(d, (130, 330, 610, 470), S.TXT, k, 40, 5)
    parts = [("dot projector", 220, IR), ("IR camera", 520, S.ACCENT)]
    for i, (lab, x, col) in enumerate(parts):
        kk = A(t, dur, 0.1 + i * 0.1, 0.2 + i * 0.1)
        S.circle(d, (x, 400), 26, mix(S.BG, col, 0.35), col, 4, kk)
        write(d, (x, 520), lab, 30, col, kk, "Bold", "mm")
    write(d, (370, 300), "top of the phone (enlarged)", 28, S.DIM, k, "Regular", "mm")
    kb = A(t, dur, 0.3, 0.45)
    for a in (-0.35, -0.12, 0.12, 0.35):
        chalk(d, [(246, 400), (1150, 560 + a * 700)], mix(S.BG, IR, 0.5), kb, 2)
    kf = A(t, dur, 0.35, 0.48)
    face(d, 1350, 570, 1.6, S.DIM, kf, fill=SKIN)
    face_dots(d, 1350, 570, 1.6, A(t, dur, 0.45, 0.72), step=0.08)
    kc = A(t, dur, 0.7, 0.8)
    chalk_arrow(d, (1150, 760), (560, 440), mix(S.BG, S.ACCENT, 0.8), kc, 4)
    write(d, (800, 700), "photographs where they land", 30, S.ACCENT, kc, "Bold", "mm")
    S.pill(d, (1350, 290), "real systems: thousands of dots", 26, IR, A(t, dur, 0.6, 0.7))


def s_shift(d, t, dur):
    S.chrome(d, "STEP 2 · MYTH 1", "The dot moves with distance", "Projector and camera sit a little apart, so a nearer dot shows up shifted sideways. The shift gives the distance.", t, dur)
    k = A(t, dur, 0.02, 0.14)
    P, C = (300, 820), (620, 820)
    S.circle(d, P, 24, mix(S.BG, IR, 0.35), IR, 4, k)
    S.circle(d, C, 24, mix(S.BG, S.ACCENT, 0.35), S.ACCENT, 4, k)
    write(d, (P[0], 880), "projector", 28, IR, k, "Bold", "mm")
    write(d, (C[0], 880), "camera", 28, S.ACCENT, k, "Bold", "mm")
    chalk(d, [(P[0], 850), (C[0], 850)], S.DIM, k, 2)
    write(d, ((P[0] + C[0]) / 2, 835), "a few cm apart", 22, S.DIM, k, "Regular", "mm")
    # one projector ray going up-right
    ang = math.radians(-70)
    ray_end = (P[0] + 520 / math.tan(math.radians(70)), 820 - 520)
    kr = A(t, dur, 0.15, 0.3)
    chalk(d, [P, ray_end], IR, kr, 5)
    pn = lerp(P, ray_end, 0.42)      # nearer surface (nose)
    pf = lerp(P, ray_end, 0.85)      # farther surface (cheek)
    kn = A(t, dur, 0.3, 0.42)
    chalk(d, [(pn[0] - 90, pn[1]), (pn[0] + 90, pn[1])], OK, kn, 6)
    write(d, (pn[0] - 110, pn[1]), "nearer (nose)", 28, OK, kn, "Bold", "rm")
    S.circle(d, pn, 10, IR, None, 2, kn)
    kfar = A(t, dur, 0.42, 0.54)
    chalk(d, [(pf[0] - 90, pf[1]), (pf[0] + 90, pf[1])], HI, kfar, 6)
    write(d, (pf[0] - 110, pf[1]), "farther (cheek)", 28, HI, kfar, "Bold", "rm")
    S.circle(d, pf, 10, IR, None, 2, kfar)
    kl = A(t, dur, 0.5, 0.62)
    chalk(d, [pn, C], mix(S.BG, OK, 0.7), kl, 3)
    chalk(d, [pf, C], mix(S.BG, HI, 0.7), kl, 3)
    # what the camera's sensor sees
    ks = A(t, dur, 0.6, 0.72)
    sx0, sx1, sy = 1000, 1760, 560
    sketch_box(d, (sx0, sy - 130, sx1, sy + 130), S.ACCENT, ks, fill=mix(S.BG, (0, 0, 0), 0.25))
    write(d, ((sx0 + sx1) / 2, sy - 170), "the camera's image", 32, S.ACCENT, ks, "Bold", "mm")
    xn, xf = 1180, 1520
    S.circle(d, (xn, sy), 16, OK, None, 2, A(t, dur, 0.66, 0.72))
    S.circle(d, (xf, sy), 16, HI, None, 2, A(t, dur, 0.68, 0.74))
    write(d, (xn, sy + 60), "near", 26, OK, ks, "Bold", "mm")
    write(d, (xf, sy + 60), "far", 26, HI, ks, "Bold", "mm")
    kd = A(t, dur, 0.74, 0.84)
    chalk_arrow(d, (xf - 20, sy - 60), (xn + 20, sy - 60), S.TXT, kd, 4)
    write(d, ((xn + xf) / 2, sy - 95), "shift", 28, S.TXT, kd, "Bold", "mm")
    S.pill(d, (1380, 780), "triangulation", 30, HI, A(t, dur, 0.82, 0.9))


def s_depthmap(d, t, dur):
    S.chrome(d, "STEP 2 · MYTH 1", "A depth map", "Every dot's distance makes a rough 3D shape. A real face has a nose and eye sockets. A photo is flat.", t, dur)
    k1 = A(t, dur, 0.06, 0.35)
    write(d, (520, 290), "real face", 40, OK, A(t, dur, 0.04, 0.12), "Bold", "mm")
    face(d, 520, 570, 1.55, S.DIM, A(t, dur, 0.02, 0.1), feat=False)
    face_dots(d, 520, 570, 1.55, k1, mode="depth", step=0.075, r=4.6)
    write(d, (1400, 290), "printed photo", 40, BAD, A(t, dur, 0.38, 0.46), "Bold", "mm")
    face(d, 1400, 570, 1.55, S.DIM, A(t, dur, 0.36, 0.44), feat=False)
    face_dots(d, 1400, 570, 1.55, A(t, dur, 0.42, 0.66), mode="depth", flat=True, step=0.075, r=4.6)
    # legend
    kl = A(t, dur, 0.7, 0.8)
    for i in range(20):
        z = i / 19
        d.rectangle([860 + i * 10, 520, 870 + i * 10, 560], fill=S.fade(depth_col(z), kl))
    write(d, (860, 590), "far", 24, S.DIM, kl, "Regular", "lm")
    write(d, (1060, 590), "near", 24, S.DIM, kl, "Regular", "rm")
    write(d, (520, 830), "nose sticks out, eyes dip in", 30, OK, A(t, dur, 0.3, 0.38), "Bold", "mm")
    write(d, (1400, 830), "everything at one distance", 30, BAD, A(t, dur, 0.64, 0.72), "Bold", "mm")
    cross(d, (1650, 300), 22, BAD, A(t, dur, 0.74, 0.8))
    tick(d, (750, 300), 24, OK, A(t, dur, 0.34, 0.4))


def s_tof(d, t, dur):
    S.chrome(d, "STEP 2 · MYTH 1", "Or: time the light", "Time of flight: send infrared light, measure how long it takes to come back. Nearer parts return sooner.", t, dur)
    k = A(t, dur, 0.02, 0.14)
    phone(d, 160, 360, 200, 360, k)
    S.circle(d, (260, 400), 14, mix(S.BG, IR, 0.4), IR, 3, k)
    face(d, 1350, 560, 1.4, S.TXT, A(t, dur, 0.05, 0.18), fill=SKIN)
    # pulse out and back
    u = (t / dur * 2.2) % 1
    kp = A(t, dur, 0.15, 0.25)
    if kp > 0.5:
        if u < 0.5:
            x = 290 + (1180 - 290) * (u / 0.5); y = 400 + (520 - 400) * (u / 0.5)
            col = IR
        else:
            x = 1180 - (1180 - 290) * ((u - 0.5) / 0.5); y = 520 - (520 - 400) * ((u - 0.5) / 0.5)
            col = mix(IR, S.TXT, 0.3)
        for i in range(4):
            dot(d, (x - (i * 18 if u < 0.5 else -i * 18), y), 9 - i * 2, col, 1 - i * 0.2)
    chalk_arrow(d, (300, 370), (1160, 480), mix(S.BG, IR, 0.6), kp, 3)
    chalk_arrow(d, (1160, 580), (300, 450), mix(S.BG, IR, 0.6), kp, 3)
    write(d, (720, 380), "out", 28, IR, kp, "Bold", "mm")
    write(d, (720, 560), "back", 28, IR, kp, "Bold", "mm")
    kc = A(t, dur, 0.4, 0.55)
    sketch_box(d, (440, 640, 1000, 850), HI, kc)
    write(d, (720, 690), "face 30 cm away (example)", 30, S.TXT, kc, "Bold", "mm")
    write(d, (720, 745), "60 cm round trip", 30, S.DIM, (kc - 0.2) / 0.8, "Regular", "mm")
    write(d, (720, 805), "≈ 2 nanoseconds", 40, HI, (kc - 0.3) / 0.7, "Bold", "mm")
    kn = A(t, dur, 0.62, 0.74)
    write(d, (1350, 830), "nose returns slightly sooner", 30, OK, kn, "Bold", "mm")
    S.pill(d, (1350, 300), "measured as a delay in a flickering signal", 24, S.DIM, A(t, dur, 0.75, 0.84))


def s_m1_verdict(d, t, dur):
    S.chrome(d, "STEP 2 · MYTH 1", "Can a photo fool it?", "Depth sensing rejects a flat photo. Some camera-only systems can be fooled, so some phones limit what they unlock.", t, dur)
    verdict(d, (W // 2, 330), "IT DEPENDS", HI, A(t, dur, 0.04, 0.16), 90)
    cols = [("measures depth", ["a flat photo fails", "lifelike 3D masks:", "much harder; many are", "trained to spot them"], OK),
            ("camera only", ["some can be fooled", "by a good photo, so some", "phones won't let it", "approve payments"], BAD)]
    for i, (h_, lines, col) in enumerate(cols):
        kk = A(t, dur, 0.25 + i * 0.2, 0.38 + i * 0.2)
        x = 200 + i * 800
        sketch_box(d, (x, 460, x + 720, 850), col, kk)
        write(d, (x + 40, 510), h_, 40, col, kk, "Bold", "lm")
        for j, ln in enumerate(lines):
            write(d, (x + 40, 590 + j * 60), ln, 32, S.TXT, (kk - 0.2 - j * 0.1) / 0.5, "Regular", "lm")
        (tick if i == 0 else cross)(d, (x + 660, 510), 22, col, (kk - 0.5) / 0.5)


# ======================================================================= chapter 3: myth 2
def s_m2_claim(d, t, dur):
    S.chrome(d, "STEP 3 · MYTH 2", "\"It keeps a picture of your face\"", "Comparing raw pictures would work badly: change the light or your expression and millions of pixels change.", t, dur)
    myth_card(d, (140, 280, 980, 460), 2, "It keeps a picture of your face", A(t, dur, 0.04, 0.2))
    k1 = A(t, dur, 0.25, 0.38)
    for i, (lab, lit, smile) in enumerate((("Monday, bright", 1.0, 0), ("Friday, dim", 0.45, 1))):
        x = 330 + i * 560
        sketch_box(d, (x - 190, 500, x + 190, 820), S.LINE, clamp(k1 * 2 - i), fill=mix(S.BG, (0, 0, 0), 0.15 + 0.25 * (1 - lit)))
        face(d, x, 660, 0.85, mix(S.BG, S.TXT, 0.4 + 0.6 * lit), clamp(k1 * 2 - i), fill=mix(S.BG, (230, 200, 170), 0.1 + 0.15 * lit))
        write(d, (x, 850), lab, 28, S.DIM, clamp(k1 * 2 - i), "Regular", "mm")
    kn = A(t, dur, 0.5, 0.62)
    write(d, (610, 660), "≠", 80, BAD, kn, "Bold", "mm")
    kb = A(t, dur, 0.58, 0.7)
    sketch_box(d, (1180, 520, 1790, 780), HI, kb)
    write(d, (1485, 580), "pixel by pixel:", 34, S.TXT, kb, "Bold", "mm")
    write(d, (1485, 640), "very different", 40, BAD, (kb - 0.2) / 0.8, "Bold", "mm")
    write(d, (1485, 715), "same person!", 40, OK, (kb - 0.4) / 0.6, "Bold", "mm")


def s_net(d, t, dur):
    S.chrome(d, "STEP 3 · MYTH 2", "Boil the face down to numbers", "A neural network turns the aligned face (plus depth, if measured) into a short list of numbers: an embedding.", t, dur)
    k = A(t, dur, 0.02, 0.14)
    sketch_box(d, (120, 380, 420, 760), S.ACCENT, k, fill=mix(S.BG, (0, 0, 0), 0.15))
    face(d, 270, 570, 1.05, S.TXT, k, fill=SKIN)
    write(d, (270, 810), "aligned face", 30, S.TXT, k, "Bold", "mm")
    # layers
    layers = [8, 7, 5, 4, 3]
    xs = [560 + i * 190 for i in range(len(layers))]
    pos = [[(x, 570 + (j - (n - 1) / 2) * 62) for j in range(n)] for x, n in zip(xs, layers)]
    kl = A(t, dur, 0.18, 0.55)
    for li in range(len(layers) - 1):
        kk = clamp(kl * (len(layers) - 1) - li)
        for a in pos[li]:
            for b in pos[li + 1]:
                chalk(d, [a, b], mix(S.BG, S.LINE, 0.25), kk, 1)
    for li, col in enumerate(pos):
        kk = clamp(kl * len(layers) - li)
        for p in col:
            S.circle(d, p, 14, S.PANEL, S.ACCENT, 3, kk)
    chalk_arrow(d, (430, 570), (530, 570), S.DIM, kl, 5)
    write(d, (940, 300), "neural network", 36, S.ACCENT, kl, "Bold", "mm")
    ka = A(t, dur, 0.55, 0.62)
    chalk_arrow(d, (1350, 570), (1450, 570), S.DIM, ka, 5)
    numbers_col(d, 1620, 420, EMB, A(t, dur, 0.6, 0.78), size=32)
    write(d, (1620, 340), "embedding", 36, HI, A(t, dur, 0.6, 0.7), "Bold", "mm")
    S.pill(d, (1620, 820), "example: 128 numbers", 26, HI, A(t, dur, 0.8, 0.88))


def s_space(d, t, dur):
    S.chrome(d, "STEP 3 · MYTH 2", "Each face is a point", "Your face, on different days and in different light, lands in a tight cluster. Other people land elsewhere.", t, dur)
    k = A(t, dur, 0.02, 0.14)
    x0, y0, x1, y1 = 160, 270, 1160, 860
    space_axes(d, x0, y0, x1, y1, k)
    rnd = random.Random(7)
    you = cluster(rnd, (520, 470), 9, 22)
    others = [cluster(rnd, c, 5, 26) for c in ((900, 380), (860, 720), (360, 740), (1010, 560))]
    for i, p in enumerate(you):
        dot(d, p, 11, HI, A(t, dur, 0.18 + i * 0.025, 0.22 + i * 0.025))
    S.circle(d, (520, 470), 90, None, HI, 4, A(t, dur, 0.42, 0.52))
    write(d, (520, 335), "you", 38, HI, A(t, dur, 0.42, 0.5), "Bold", "mm")
    cols = [S.ACCENT, S.GOOD, S.BLUE, S.BAD]
    for ci, cl in enumerate(others):
        for i, p in enumerate(cl):
            dot(d, p, 10, cols[ci], A(t, dur, 0.52 + ci * 0.06, 0.58 + ci * 0.06))
    kb = A(t, dur, 0.55, 0.68)
    sketch_box(d, (1240, 300, 1790, 620), S.LINE, kb)
    write(d, (1280, 350), "close together:", 32, S.TXT, kb, "Bold", "lm")
    write(d, (1280, 400), "same person", 32, HI, (kb - 0.2) / 0.8, "Bold", "lm")
    write(d, (1280, 470), "far apart:", 32, S.TXT, (kb - 0.3) / 0.7, "Bold", "lm")
    write(d, (1280, 520), "different people", 32, S.ACCENT, (kb - 0.4) / 0.6, "Bold", "lm")
    S.pill(d, (1515, 720), "really ~128 dimensions, drawn in 2", 24, S.DIM, A(t, dur, 0.78, 0.86))


def s_training(d, t, dur):
    S.chrome(d, "STEP 3 · MYTH 2", "Trained long before you bought it", "The maker trained the network on a very large number of faces: same person together, different people apart.", t, dur)
    k = A(t, dur, 0.02, 0.14)
    x0, y0, x1, y1 = 160, 270, 1100, 860
    space_axes(d, x0, y0, x1, y1, k)
    u = A(t, dur, 0.15, 0.7)
    rnd = random.Random(11)
    cents = [(420, 430), (850, 420), (480, 720), (880, 730)]
    cols = [HI, S.ACCENT, OK, S.BLUE]
    for ci, (c, col) in enumerate(zip(cents, cols)):
        for i in range(6):
            sx, sy = rnd.uniform(x0 + 60, x1 - 60), rnd.uniform(y0 + 60, y1 - 60)
            p = (sx + (c[0] + rnd.gauss(0, 18) - sx) * u, sy + (c[1] + rnd.gauss(0, 18) - sy) * u)
            dot(d, p, 10, col, k)
    kp = A(t, dur, 0.3, 0.5)
    chalk_arrow(d, (560, 575), (480, 480), OK, kp, 5)
    chalk_arrow(d, (700, 575), (800, 480), BAD, kp, 5)
    kb = A(t, dur, 0.4, 0.55)
    sketch_box(d, (1180, 300, 1790, 560), S.LINE, kb)
    write(d, (1220, 350), "during training:", 32, S.TXT, kb, "Bold", "lm")
    write(d, (1220, 410), "pull same person together", 30, OK, (kb - 0.2) / 0.8, "Regular", "lm")
    write(d, (1220, 460), "push different people apart", 30, BAD, (kb - 0.3) / 0.7, "Regular", "lm")
    write(d, (1220, 515), "(repeated millions of times)", 26, S.DIM, (kb - 0.45) / 0.55, "Regular", "lm")
    kc = A(t, dur, 0.7, 0.82)
    sketch_box(d, (1180, 620, 1790, 820), HI, kc)
    write(d, (1485, 680), "your phone just runs", 32, S.TXT, kc, "Bold", "mm")
    write(d, (1485, 740), "the finished network", 32, HI, (kc - 0.2) / 0.8, "Bold", "mm")


def s_enrol(d, t, dur):
    S.chrome(d, "STEP 3 · MYTH 2", "Setting it up", "You turn your head while it captures you from several angles. Each capture becomes numbers: your template.", t, dur)
    k = A(t, dur, 0.02, 0.14)
    ang = 0.35 * math.sin(t / dur * 2 * math.pi * 2) if t / dur > 0.1 else 0
    face(d, 360, 560, 1.3, S.TXT, k, tilt=ang * 0.6, fill=SKIN)
    S.circle(d, (360, 560), 250, None, S.ACCENT, 4, A(t, dur, 0.05, 0.4))
    write(d, (360, 860), "turn your head slowly", 30, S.DIM, k, "Regular", "mm")
    for i in range(5):
        kk = A(t, dur, 0.2 + i * 0.07, 0.27 + i * 0.07)
        x = 760 + i * 120
        sketch_box(d, (x, 360, x + 100, 480), S.LINE, kk, 10, 3)
        face(d, x + 50, 420, 0.3, S.TXT, kk, tilt=(i - 2) * 0.25)
        chalk_arrow(d, (x + 50, 490), (x + 50, 560), S.DIM, kk, 3)
        write(d, (x + 50, 600), "[ ... ]", 24, S.DIM, kk, "Bold", "mm", mono=True)
    kt = A(t, dur, 0.6, 0.72)
    chalk(d, [(810, 650), (1290, 650)], S.DIM, kt, 3)
    chalk_arrow(d, (1050, 650), (1050, 700), S.DIM, kt, 4)
    sketch_box(d, (850, 710, 1250, 830), HI, kt)
    write(d, (1050, 770), "your template", 38, HI, (kt - 0.3) / 0.7, "Bold", "mm")
    S.pill(d, (1560, 770), "numbers, not photos", 28, OK, A(t, dur, 0.78, 0.86))


def s_vault(d, t, dur):
    S.chrome(d, "STEP 3 · MYTH 2", "Locked away on the chip", "On well-designed phones the template is encrypted in a separate, secure area. Apps only ever get yes or no.", t, dur)
    k = A(t, dur, 0.02, 0.15)
    S.chip(d, 220, 340, 760, 440, "", None, S.LINE, k)
    write(d, (300, 380), "the phone's main chip", 30, S.DIM, k, "Bold", "lm")
    ks = A(t, dur, 0.15, 0.3)
    sketch_box(d, (560, 470, 940, 740), HI, ks, fill=mix(S.BG, (0, 0, 0), 0.25))
    write(d, (750, 505), "secure area", 32, HI, ks, "Bold", "mm")
    lock(d, 640, 600, 1.0, HI, ks)
    write(d, (820, 620), "template", 28, S.TXT, ks, "Bold", "mm")
    write(d, (820, 660), "(encrypted)", 24, S.DIM, ks, "Regular", "mm")
    ka = A(t, dur, 0.32, 0.45)
    sketch_box(d, (270, 470, 510, 740), S.LINE, ka)
    write(d, (390, 520), "apps", 32, S.TXT, ka, "Bold", "mm")
    for i in range(3):
        sketch_box(d, (310, 560 + i * 55, 470, 600 + i * 55), S.DIM, ka, 8, 3)
    kq = A(t, dur, 0.45, 0.6)
    sketch_box(d, (1120, 300, 1780, 400), S.ACCENT, kq)
    write(d, (1450, 350), "banking app: \"is this the owner?\"", 30, S.ACCENT, (kq - 0.2) / 0.8, "Bold", "mm")
    chalk_arrow(d, (1240, 410), (950, 560), S.ACCENT, kq, 4)
    kr = A(t, dur, 0.6, 0.72)
    chalk_arrow(d, (950, 640), (1240, 560), OK, kr, 4)
    sketch_box(d, (1250, 500, 1650, 620), OK, kr)
    write(d, (1450, 560), "only: yes / no", 36, OK, (kr - 0.3) / 0.7, "Bold", "mm")
    kn = A(t, dur, 0.75, 0.86)
    write(d, (1450, 700), "face data stays here,", 30, S.TXT, kn, "Bold", "mm")
    write(d, (1450, 745), "normally never uploaded", 30, S.TXT, kn, "Bold", "mm")


def s_m2_verdict(d, t, dur):
    S.chrome(d, "STEP 3 · MYTH 2", "Does it keep a picture of you?", "What gets matched is a list of numbers made for comparing, not a photo for looking at.", t, dur)
    verdict(d, (W // 2, 340), "MOSTLY FALSE", BAD, A(t, dur, 0.04, 0.16), 90)
    k = A(t, dur, 0.25, 0.38)
    sketch_box(d, (260, 500, 760, 820), S.LINE, k, fill=mix(S.BG, (0, 0, 0), 0.15))
    face(d, 510, 660, 0.85, S.DIM, k)
    cross(d, (510, 660), 120, BAD, A(t, dur, 0.38, 0.48))
    write(d, (510, 860), "not a stored photo", 30, BAD, k, "Bold", "mm")
    kn = A(t, dur, 0.45, 0.62)
    numbers_col(d, 1300, 530, EMB, kn, size=30, gap=40)
    tick(d, (1500, 660), 30, OK, A(t, dur, 0.62, 0.7))
    write(d, (1300, 860), "a template of numbers", 30, OK, kn, "Bold", "mm")


# ======================================================================= chapter 4: the match
def s_distance(d, t, dur):
    S.chrome(d, "STEP 4 · THE MATCH", "Close enough?", "Each glance gives a fresh point. If it lands within the threshold of your template, the phone unlocks.", t, dur)
    k = A(t, dur, 0.02, 0.14)
    x0, y0, x1, y1 = 160, 270, 1160, 860
    space_axes(d, x0, y0, x1, y1, k)
    T = (560, 520)
    dot(d, T, 16, HI, A(t, dur, 0.1, 0.18))
    write(d, (T[0], T[1] - 50), "template", 30, HI, A(t, dur, 0.1, 0.18), "Bold", "mm")
    kc = A(t, dur, 0.2, 0.34)
    S.circle(d, T, 160, None, mix(S.BG, HI, 0.7), 4, kc)
    write(d, (T[0] + 120, T[1] + 190), "threshold", 28, HI, kc, "Bold", "lm")
    kn = A(t, dur, 0.36, 0.48)
    Pn = (620, 580)
    dot(d, Pn, 13, OK, kn)
    chalk(d, [T, Pn], OK, kn, 4)
    write(d, (700, 610), "you, today", 28, OK, kn, "Bold", "lm")
    ks = A(t, dur, 0.55, 0.66)
    Ps = (960, 330)
    dot(d, Ps, 13, BAD, ks)
    chalk(d, [T, Ps], mix(S.BG, BAD, 0.7), ks, 3)
    write(d, (960, 300), "stranger", 28, BAD, ks, "Bold", "mm")
    ku = A(t, dur, 0.45, 0.55)
    sketch_box(d, (1240, 330, 1780, 500), OK, ku)
    write(d, (1290, 415), "inside: unlock", 38, OK, (ku - 0.3) / 0.7, "Bold", "lm")
    tick(d, (1720, 415), 22, OK, (ku - 0.5) / 0.5)
    kx = A(t, dur, 0.66, 0.76)
    sketch_box(d, (1240, 560, 1780, 730), BAD, kx)
    write(d, (1290, 645), "outside: locked", 38, BAD, (kx - 0.3) / 0.7, "Bold", "lm")
    cross(d, (1720, 645), 20, BAD, (kx - 0.5) / 0.5)


def s_threshold(d, t, dur):
    S.chrome(d, "STEP 4 · THE MATCH", "Where to draw the line", "Strict: it sometimes rejects you. Loose: it might accept someone else. Designers make false accepts very rare.", t, dur)
    k = A(t, dur, 0.02, 0.14)
    ox, oy, gw, gh = 240, 820, 1100, 500
    chalk_arrow(d, (ox, oy), (ox + gw + 40, oy), S.LINE, k, 4)
    chalk_arrow(d, (ox, oy), (ox, oy - gh - 30), S.LINE, k, 4)
    write(d, (ox, oy + 40), "strict", 28, S.DIM, k, "Bold", "mm")
    write(d, (ox + gw, oy + 40), "loose", 28, S.DIM, k, "Bold", "mm")
    write(d, (ox + gw / 2, oy + 40), "threshold", 28, S.DIM, k, "Regular", "mm")
    write(d, (ox + 20, oy - gh - 40), "how often it goes wrong", 28, S.DIM, k, "Regular", "lm")
    fr = [(ox + u * gw, oy - gh * math.exp(-u / 0.22)) for u in [i / 60 for i in range(61)]]
    fa = [(ox + u * gw, oy - gh * math.exp(-(1 - u) / 0.22)) for u in [i / 60 for i in range(61)]]
    chalk(d, fr, S.ACCENT, A(t, dur, 0.15, 0.4), 5)
    chalk(d, fa, BAD, A(t, dur, 0.35, 0.6), 5)
    write(d, (ox + 60, oy - gh + 40), "false rejects (you, refused)", 30, S.ACCENT, A(t, dur, 0.3, 0.4), "Bold", "lm")
    write(d, (ox + gw - 60, oy - gh + 40), "false accepts (someone else, let in)", 30, BAD, A(t, dur, 0.52, 0.6), "Bold", "rm")
    km = A(t, dur, 0.65, 0.75)
    mx = ox + 0.28 * gw
    for y in range(oy - gh + 90, oy, 30):
        chalk(d, [(mx, y), (mx, y + 16)], HI, km, 4)
    write(d, (mx + 20, oy - 150), "set here", 32, HI, km, "Bold", "lm")
    kb = A(t, dur, 0.75, 0.85)
    sketch_box(d, (1400, 380, 1800, 640), HI, kb)
    write(d, (1600, 440), "accepts: very rare", 30, BAD, kb, "Bold", "mm")
    write(d, (1600, 500), "rejects: now and", 30, S.ACCENT, (kb - 0.2) / 0.8, "Bold", "mm")
    write(d, (1600, 545), "then, try again", 30, S.ACCENT, (kb - 0.3) / 0.7, "Bold", "mm")
    S.pill(d, (1600, 720), "shape only", 22, S.DIM, kb)


def s_odds(d, t, dur):
    S.chrome(d, "STEP 4 · THE MATCH", "How rare is rare?", "One maker quotes about 1 in a million for a random stranger. Higher for twins, close relatives and children.", t, dur)
    k = A(t, dur, 0.04, 0.18)
    write(d, (W // 2, 330), "about 1 in 1,000,000", 88, HI, k, "Bold", "mm")
    write(d, (W // 2, 420), "chance a random stranger unlocks it (one maker's published figure)", 30, S.DIM, A(t, dur, 0.12, 0.24), "Regular", "mm")
    items = [("identical twins", 2), ("close relatives", 1), ("young children", 0)]
    for i, (lab, kind) in enumerate(items):
        kk = A(t, dur, 0.35 + i * 0.12, 0.47 + i * 0.12)
        x = 340 + i * 620
        sketch_box(d, (x - 250, 480, x + 250, 790), BAD, kk)
        if kind == 2:
            face(d, x - 70, 610, 0.55, S.TXT, kk, fill=SKIN); face(d, x + 70, 610, 0.55, S.TXT, kk, fill=SKIN)
        elif kind == 1:
            face(d, x - 70, 610, 0.55, S.TXT, kk, fill=SKIN); face(d, x + 70, 620, 0.5, S.DIM, kk, fill=SKIN)
        else:
            face(d, x - 70, 600, 0.55, S.TXT, kk, fill=SKIN); face(d, x + 80, 640, 0.38, S.TXT, kk, fill=SKIN)
        write(d, (x, 745), lab, 34, S.TXT, kk, "Bold", "mm")
    write(d, (W // 2, 845), "a much higher chance of a false match: worried? use a passcode", 32, BAD, A(t, dur, 0.75, 0.85), "Bold", "mm")


# ======================================================================= chapter 5: myth 3
def moon(d, c, r, k, st=S):
    if k <= 0.01: return
    x, y = c
    d.ellipse([x - r, y - r, x + r, y + r], fill=st.fade(mix(st.BG, (240, 236, 200), 0.75), k))
    d.ellipse([x - r + r * 0.55, y - r - r * 0.15, x + r + r * 0.55, y + r - r * 0.15], fill=st.fade(st.BG, k) if k < 1 else mix(st.BG, (0, 0, 0), 0.35))


def s_m3_claim(d, t, dur):
    S.chrome(d, "STEP 5 · MYTH 3", "\"It won't work in the dark\"", "A camera can't see in the dark, so face unlock must need light. Or does it?", t, dur)
    myth_card(d, (140, 280, 900, 460), 3, "It needs light to work", A(t, dur, 0.04, 0.2))
    k = A(t, dur, 0.22, 0.36)
    d.rectangle([1000, 280, 1780, 860], fill=S.fade(mix(S.BG, (0, 0, 0), 0.35), k))
    chalk(d, [(1000, 280), (1780, 280), (1780, 860), (1000, 860), (1000, 280)], S.LINE, k, 4)
    moon(d, (1640, 380), 50, k)
    face(d, 1300, 620, 1.1, mix(S.BG, S.TXT, 0.3), A(t, dur, 0.3, 0.44), fill=mix(S.BG, (0, 0, 0), 0.15))
    write(d, (1390, 830), "a dark bedroom", 30, S.DIM, k, "Regular", "mm")
    phone(d, 380, 520, 200, 340, A(t, dur, 0.4, 0.52))
    write(d, (700, 690), "?", 120, HI, A(t, dur, 0.6, 0.7), "Bold", "mm")


def s_ir(d, t, dur):
    S.chrome(d, "STEP 5 · MYTH 3", "It brings its own light", "A flood illuminator lights your face with near-infrared you can't see. The infrared camera sees it clearly.", t, dur)
    k = A(t, dur, 0.02, 0.14)
    d.rectangle([120, 270, 1800, 870], fill=S.fade(mix(S.BG, (0, 0, 0), 0.35), k))
    phone(d, 200, 380, 220, 380, k)
    S.circle(d, (270, 420), 14, mix(S.BG, IR, 0.4), IR, 3, k)
    S.circle(d, (350, 420), 14, mix(S.BG, S.ACCENT, 0.4), S.ACCENT, 3, k)
    write(d, (260, 800), "flood illuminator", 26, IR, k, "Bold", "lm")
    kb = A(t, dur, 0.15, 0.32)
    if kb > 0.01:
        d.polygon([(285, 420), (1000, 300), (1000, 820)], fill=S.fade(mix(S.BG, IR, 0.22), kb))
    write(d, (640, 330), "near-infrared: invisible to you", 28, IR, kb, "Bold", "mm")
    kf = A(t, dur, 0.25, 0.4)
    face(d, 820, 560, 1.15, mix(S.BG, S.TXT, 0.35 + 0.5 * kb), kf, fill=mix(S.BG, IR, 0.12 * kb))
    ka = A(t, dur, 0.45, 0.55)
    chalk_arrow(d, (1020, 560), (1180, 560), S.ACCENT, ka, 5)
    kc = A(t, dur, 0.5, 0.65)
    sketch_box(d, (1200, 320, 1740, 800), S.ACCENT, kc, fill=mix(S.BG, (0, 0, 0), 0.1))
    face(d, 1470, 560, 1.15, (225, 225, 225), kc, fill=(110, 110, 110))
    write(d, (1470, 845), "what the IR camera sees", 28, S.ACCENT, kc, "Bold", "mm")
    S.pill(d, (1470, 300), "even, black-and-white", 24, S.ACCENT, A(t, dur, 0.68, 0.76))


def s_m3_verdict(d, t, dur):
    S.chrome(d, "STEP 5 · MYTH 3", "Does it need light?", "Infrared systems work in complete darkness. Camera-only ones need some light. Some sunglasses block infrared.", t, dur)
    verdict(d, (W // 2, 330), "FALSE*", OK, A(t, dur, 0.04, 0.16), 100)
    write(d, (W // 2, 430), "*for infrared systems", 32, S.DIM, A(t, dur, 0.14, 0.22), "Regular", "mm")
    rows = [("infrared systems", "work in complete darkness", OK, tick),
            ("camera-only systems", "need some light (some brighten the screen)", HI, None),
            ("some sunglasses", "block infrared, so they can get in the way", BAD, cross)]
    for i, (a, b, col, mark) in enumerate(rows):
        kk = A(t, dur, 0.3 + i * 0.15, 0.42 + i * 0.15)
        y = 520 + i * 120
        sketch_box(d, (180, y - 48, 1740, y + 48), col, kk)
        write(d, (220, y), a, 36, col, kk, "Bold", "lm")
        write(d, (720, y), b, 32, S.TXT, (kk - 0.3) / 0.7, "Regular", "lm")
        if mark: mark(d, (1680, y), 20, col, (kk - 0.5) / 0.5)


# ======================================================================= chapter 6: living with it
def s_change(d, t, dur):
    S.chrome(d, "STEP 6 · LIVING WITH IT", "Your face changes", "Beard, new glasses, getting older. Many systems update the template a little after a successful unlock.", t, dur)
    k = A(t, dur, 0.02, 0.14)
    stages = [("day 1", 0), ("new glasses", 1), ("a beard", 2)]
    for i, (lab, kind) in enumerate(stages):
        kk = A(t, dur, 0.04 + i * 0.12, 0.14 + i * 0.12)
        x = 260 + i * 330
        face(d, x, 470, 0.8, S.TXT, kk, fill=SKIN)
        if kind >= 1:
            for sx in (-1, 1):
                S.circle(d, (x + sx * 34 * 0.8, 470 - 18 * 0.8), 22, None, S.ACCENT, 4, kk)
            chalk(d, [(x - 12, 456), (x + 12, 456)], S.ACCENT, kk, 4)
        if kind >= 2:
            beard = [(x - 88 * 0.8 + j * 4, 470 + 40 + 70 * math.sin(j / 44 * math.pi) * 0.8) for j in range(45)]
            chalk(d, beard, S.DIM, kk, 10)
        write(d, (x, 650), lab, 30, S.DIM, kk, "Bold", "mm")
    # template drift
    kd = A(t, dur, 0.45, 0.6)
    x0, y0, x1, y1 = 1180, 290, 1780, 700
    space_axes(d, x0, y0, x1, y1, kd)
    path = [(1300, 600), (1420, 540), (1540, 470), (1650, 400)]
    for i, p in enumerate(path):
        dot(d, p, 14 if i == len(path) - 1 else 10, HI if i == len(path) - 1 else mix(S.BG, HI, 0.5), A(t, dur, 0.55 + i * 0.07, 0.6 + i * 0.07))
    chalk(d, path, mix(S.BG, HI, 0.6), A(t, dur, 0.55, 0.8), 3)
    write(d, (1480, 740), "the template follows you", 30, HI, A(t, dur, 0.75, 0.84), "Bold", "mm")
    chalk_arrow(d, (230, 760), (960, 760), S.DIM, A(t, dur, 0.3, 0.45), 4)
    write(d, (600, 800), "months and years", 28, S.DIM, A(t, dur, 0.35, 0.45), "Regular", "mm")


def s_safety(d, t, dur):
    S.chrome(d, "STEP 6 · LIVING WITH IT", "A convenience, not a replacement", "Some systems check your eyes are open and looking. After a restart or failed tries, it asks for the passcode.", t, dur)
    k = A(t, dur, 0.04, 0.18)
    sketch_box(d, (140, 290, 900, 840), S.LINE, k)
    write(d, (520, 340), "attention check (some systems)", 32, S.ACCENT, k, "Bold", "mm")
    # open vs closed eyes
    for i, (open_, col, mark) in enumerate(((True, OK, tick), (False, BAD, cross))):
        kk = A(t, dur, 0.15 + i * 0.15, 0.27 + i * 0.15)
        x = 330 + i * 380
        face(d, x, 570, 0.9, S.TXT, kk, fill=SKIN, feat=open_)
        if not open_:
            for sx in (-1, 1):
                chalk(d, [(x + sx * 42 * 0.9 - 14, 550), (x + sx * 42 * 0.9 + 14, 550)], S.TXT, kk, 4)
            chalk(d, [(x - 12, 562), (x - 2, 600), (x + 4, 604)], S.TXT, kk, 3)
            chalk(d, [(x - 30, 640), (x + 30, 640)], S.TXT, kk, 3)
            write(d, (x + 110, 440), "z z", 36, S.DIM, kk, "Bold", "mm")
        mark(d, (x, 750), 26, col, (kk - 0.4) / 0.6)
        write(d, (x, 800), "eyes open, looking" if open_ else "asleep", 26, col, kk, "Bold", "mm")
    kp = A(t, dur, 0.5, 0.65)
    phone(d, 1050, 300, 280, 520, kp)
    for i in range(3):
        for j in range(3):
            S.circle(d, (1130 + j * 62, 520 + i * 70), 22, None, S.DIM, 3, kp)
    write(d, (1190, 440), "passcode", 30, HI, kp, "Bold", "mm")
    kr = A(t, dur, 0.62, 0.78)
    for i, s_ in enumerate(("after a restart", "after several failed tries")):
        write(d, (1400, 500 + i * 70), "· " + s_, 32, S.TXT, clamp(kr * 2 - i), "Bold", "lm")
    write(d, (1400, 680), "it asks for this instead", 30, HI, A(t, dur, 0.75, 0.85), "Bold", "lm")


# ======================================================================= recap + end
def s_recap(d, t, dur):
    S.chrome(d, "RECAP", "How face unlock knows it's you", "Find and align. Measure depth. Turn it into numbers. Compare with a threshold. Infrared works in the dark.", t, dur)
    rows = [("1", "find the face, line it up"), ("2", "infrared depth: a photo is flat"),
            ("3", "a network makes a list of numbers"), ("4", "close to your template? unlock"),
            ("5", "its own infrared light, so dark is fine"), ("6", "template adapts; passcode backs it up")]
    verd = [None, "DEPENDS", "MOSTLY FALSE", None, "FALSE*", None]
    for i, (n, s_) in enumerate(rows):
        kk = A(t, dur, 0.05 + i * 0.12, 0.15 + i * 0.12)
        col, row = i % 2, i // 2
        x, y = 140 + col * 830, 280 + row * 175
        sketch_box(d, (x, y, x + 800, y + 145), HI if verd[i] else S.LINE, kk)
        write(d, (x + 40, y + 60), n, 56, HI, kk, "Bold", "lm")
        write(d, (x + 100, y + 60), s_, 32, S.TXT, (kk - 0.3) / 0.7, "Bold", "lm")
        if verd[i]: write(d, (x + 100, y + 112), "myth: " + verd[i], 26, HI, (kk - 0.5) / 0.5, "Bold", "lm")


def s_end(d, t, dur):
    k = A(t, dur, 0.02, 0.14)
    write(d, (W // 2, 270), "NEXT EPISODE", 40, S.ACCENT, k, "Bold", "mm")
    write(d, (W // 2, 390), "How does an SSD remember", 88, S.TXT, A(t, dur, 0.08, 0.3), "Bold", "mm")
    write(d, (W // 2, 490), "your files with the power off?", 88, S.TXT, A(t, dur, 0.18, 0.4), "Bold", "mm")
    ke = A(t, dur, 0.4, 0.55)
    S.chip(d, 760, 640, 400, 150, "flash", "memory", S.ACCENT, ke)
    write(d, (W // 2, 900), "Subscribe so you don't miss it", 40, S.DIM, A(t, dur, 0.6, 0.75), "Regular", "mm")


# ======================================================================= scenes + narration
SCENES = [
    ("01_hook", s_hook, 14), ("02_cover", s_cover, 14),
    ("03_find", s_find, 16), ("04_align", s_align, 16),
    ("05_m1_claim", s_m1_claim, 14), ("06_flat", s_flat, 16), ("07_dots", s_dots, 16), ("08_shift", s_shift, 16),
    ("09_depthmap", s_depthmap, 16), ("10_tof", s_tof, 16), ("11_m1_verdict", s_m1_verdict, 16),
    ("12_m2_claim", s_m2_claim, 16), ("13_net", s_net, 16), ("14_space", s_space, 16), ("15_training", s_training, 16),
    ("16_enrol", s_enrol, 16), ("17_vault", s_vault, 16), ("18_m2_verdict", s_m2_verdict, 14),
    ("19_distance", s_distance, 16), ("20_threshold", s_threshold, 16), ("21_odds", s_odds, 16),
    ("22_m3_claim", s_m3_claim, 12), ("23_ir", s_ir, 16), ("24_m3_verdict", s_m3_verdict, 16),
    ("25_change", s_change, 16), ("26_safety", s_safety, 16),
    ("27_recap", s_recap, 16), ("28_end", s_end, 8),
]

NARRATION = {
 "01_hook": "You glance at your phone, and it unlocks. It works in a dark room. A flat photo of you usually won't fool it. And yet, on a well-designed phone, it doesn't keep a photo of your face at all. So how does face unlock actually recognise you?",
 "02_cover": "Let's test three common beliefs. Myth one: a photo of you can fool it. Myth two: your phone keeps a picture of your face. Myth three: it needs light to work. Along the way, we'll see how it finds your face, measures it, turns it into numbers, and decides that it's really you.",
 "03_find": "First, the basics. Step one: find the face. To the phone, the camera's image is just a grid of brightness numbers. A face detector, usually a small neural network, scans that grid for face-like patterns, at different positions and sizes, and draws a box around the most likely face.",
 "04_align": "Next, it finds a few landmarks: the eyes, the tip of the nose, and the corners of the mouth. Using those points, it rotates and scales the face into a standard, upright crop. That way, a tilted head, or a phone held a little further away, still gives a similar picture to work with.",
 "05_m1_claim": "Step two: myth one. Hold up a printed photo of the owner, and the phone unlocks. It's a fair worry, because from the front, a good photo looks just like a face. To answer it, we need to know what the phone is actually measuring.",
 "06_flat": "To an ordinary camera, a real face and a sharp photo of it can look almost the same. Both are just a grid of coloured pixels. The camera has no direct way of knowing that one is round, and the other is flat. So many face unlock systems also measure depth.",
 "07_dots": "One way is called structured light. A tiny projector throws thousands of invisible infrared dots onto your face, in a known pattern. Next to it, an infrared camera photographs where those dots land. Your eyes can't see any of this, but the camera can.",
 "08_shift": "Now, here's the clever bit. The projector and the camera sit a short distance apart. So a dot that lands on something nearer, like the tip of your nose, shows up shifted sideways in the camera's image, compared with a dot on your cheek. Measure the shift of every dot, and you can work out its distance. That's triangulation.",
 "09_depthmap": "Put all those distances together, and you get a depth map: a rough 3D shape of your face. A real face has a nose that sticks out, and eye sockets that dip in. A printed photo, however sharp, is flat. Every dot sits at about the same distance.",
 "10_tof": "Other phones use a different trick, called time of flight. They send out infrared light, and measure how long it takes to bounce back, usually as a tiny delay in a rapidly flickering signal. For a face thirty centimetres away, the round trip takes about two nanoseconds. Nearer parts of the face reply slightly sooner.",
 "11_m1_verdict": "So, the verdict: it depends. A system that measures depth sees that a photo is flat, and rejects it. Some camera-only systems can be fooled by a good photo, which is why some phones won't let that kind of face unlock approve payments. Lifelike 3D masks are much harder, and many systems are trained to spot them.",
 "12_m2_claim": "Step three: myth two. Your phone keeps a picture of your face, and compares every new photo with it. It sounds reasonable. But comparing raw pictures would work badly. Change the lighting, or your expression, and millions of pixels change, even though it's the same person. So what does it compare instead?",
 "13_net": "The aligned face, plus its depth map on systems that measure one, goes into a neural network. Layer by layer, the network boils the image down to a short list of numbers, often called an embedding. A common example size is a hundred and twenty-eight numbers.",
 "14_space": "Think of each list of numbers as a point in space. With a hundred and twenty-eight numbers, that space has a hundred and twenty-eight dimensions, but we'll draw it in two. Your face, on different days and in different light, lands in a tight cluster. Other people land somewhere else.",
 "15_training": "How does the network know to do that? It was trained by the maker, long before you bought the phone, on images of a very large number of faces. Training pulled pictures of the same person together, and pushed different people apart. Your phone only runs the finished network.",
 "16_enrol": "When you set up face unlock, you turn your head slowly while it captures you from several angles. Each capture becomes a list of numbers, and together they form your template. That template is what every future unlock is compared with.",
 "17_vault": "On well-designed phones, the template is encrypted, and kept in a separate, secure part of the chip, walled off from the apps. It normally never leaves the phone. When a banking app asks, is this the owner? it only gets back a yes or a no. Never your face data.",
 "18_m2_verdict": "So, the verdict: mostly false. What gets matched isn't a photo, but a list of numbers: a compact description of your face, made for comparing, not for looking at. And on well-designed phones, it stays in a protected part of the chip.",
 "19_distance": "Step four: the match. Each time you look at the phone, it runs the same steps, and gets a fresh list of numbers. Then it measures the distance between that new point and your template. If it's close enough, inside a threshold, the phone unlocks. A stranger's point lands too far away.",
 "20_threshold": "So where should the threshold go? Make it strict, and the phone sometimes refuses you: a false reject. Make it loose, and it might accept someone else: a false accept. You can't push both to zero. Designers set it so false accepts are very rare, and accept that you'll occasionally have to try again.",
 "21_odds": "How rare? One maker quotes about one in a million, for the chance that a random stranger could unlock your phone with their face. The odds are much higher for identical twins, close relatives, and young children, whose faces are still developing. If that worries you, use a passcode instead.",
 "22_m3_claim": "Step five: myth three. Face unlock needs light, so it won't work in a dark bedroom. After all, a camera can't see in the dark. Can it? Well, that depends on which light we mean.",
 "23_ir": "Systems built for this carry their own light. A flood illuminator bathes your face in near-infrared, which your eyes can't see, while the infrared camera takes the picture. The depth dots are infrared too. So even in a dark room, the phone gets a clear, evenly lit image of your face.",
 "24_m3_verdict": "Verdict: false, for infrared systems. They work in complete darkness. A camera-only system does need some light, and some phones brighten the screen to help. And here's a twist: some sunglasses block infrared, so they can stop an infrared system from seeing your eyes.",
 "25_change": "Step six: living with it. Your face changes. You grow a beard, get new glasses, or simply get older. Many systems handle this by updating your template a little, after a successful unlock. So the template slowly follows you, instead of staying frozen on the day you set it up.",
 "26_safety": "There are a few more safeguards. Some systems check that your eyes are open and looking at the screen, so the phone won't unlock while you're asleep. And after a restart, or several failed attempts, phones ask for your passcode instead. Face unlock is a convenience on top of your passcode, not a replacement for it.",
 "27_recap": "Right, let's recap. Find the face, and line it up. Measure depth with infrared dots or timing, so a flat photo fails. A trained network turns your face into a list of numbers. Compare its distance to your template, against a threshold. And its own infrared light lets it work in the dark.",
 "28_end": "Next episode: how does an S S D remember your files with the power off? Thanks for watching, and subscribe, so you don't miss it.",
}
OUTPUT = "face_unlock_ep32_narrated.mp4"


def render(name, fn, dur): S.render_to("ep32", name, fn, dur)


if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(S.preview("ep32", SCENES))
