import math, os, random, subprocess, sys
from PIL import Image, ImageDraw
from render import (font, clamp, ease, prog, mix, fade, text, box, arrow, chip, chrome,
                    BG, PANEL, LINE, TXT, DIM, CYAN, AMBER, GREEN, RED, W, H, FPS)

PURPLE = (180, 140, 255)
BLUE = (90, 150, 255)
EARTH = (18, 44, 80)
EARTH_L = (44, 86, 140)
SOLAR = (30, 60, 120)
C = 299792.458                    # speed of light, km/s

# ---------------- helpers ----------------
def earth(d, cx, cy, r, k=1.0):
    """A globe with simple latitude/longitude lines (centre may be off-screen)."""
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=fade(EARTH, k), outline=fade(BLUE, k), width=4)
    g = fade(EARTH_L, k)
    for f in (-0.66, -0.33, 0.0, 0.33, 0.66):
        y = cy + f * r; hw = r * math.sqrt(1 - f * f)
        d.line([cx - hw, y, cx + hw, y], fill=g, width=2)
    for f in (0.33, 0.66):
        d.ellipse([cx - r * f, cy - r, cx + r * f, cy + r], outline=g, width=2)
    d.line([cx, cy - r, cx, cy + r], fill=g, width=2)

def surface_y(x, cx, cy, r):
    return cy - math.sqrt(max(0.0, r * r - (x - cx) ** 2))

def sat(d, x, y, s=1.0, col=CYAN, k=1.0):
    """Generic satellite: a body with two solar panels."""
    w = 26 * s
    for sg in (-1, 1):
        d.line([x + sg * w * 0.5, y, x + sg * w * 0.85, y], fill=fade(DIM, k), width=max(2, int(3 * s)))
        xa, xb = x + sg * w * 0.85, x + sg * w * 2.3
        d.rectangle([min(xa, xb), y - w * 0.38, max(xa, xb), y + w * 0.38], fill=fade(SOLAR, k), outline=fade(BLUE, k), width=2)
        for q in (0.33, 0.66):
            xx = xa + (xb - xa) * q
            d.line([xx, y - w * 0.38, xx, y + w * 0.38], fill=fade(BLUE, k), width=1)
    d.rectangle([x - w * 0.5, y - w * 0.5, x + w * 0.5, y + w * 0.5], fill=fade(PANEL, k), outline=fade(col, k), width=3)
    d.line([x, y + w * 0.5, x, y + w * 0.85], fill=fade(col, k), width=max(2, int(3 * s)))

def phone(d, x, y, s=1.0, k=1.0, col=AMBER):
    """A generic phone standing with its bottom centre at (x, y)."""
    w, h = 34 * s, 60 * s
    d.rounded_rectangle([x - w / 2, y - h, x + w / 2, y], int(7 * s), fill=fade(PANEL, k), outline=fade(col, k), width=3)
    d.rectangle([x - w / 2 + 5 * s, y - h + 8 * s, x + w / 2 - 5 * s, y - 10 * s], fill=fade(mix(BG, col, 0.25), k))

def ring(d, cx, cy, r, col, k=1.0, width=4):
    if r <= 1: return
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=fade(col, k), width=width)

def dot(d, x, y, r, col, k=1.0):
    d.ellipse([x - r, y - r, x + r, y + r], fill=fade(col, k))

def dashed(d, a, b, col, k=1.0, width=3, on=14, off=10):
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    if L == 0: return
    ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
    s = 0.0
    while s < L:
        e = min(L, s + on)
        d.line([a[0] + ux * s, a[1] + uy * s, a[0] + ux * e, a[1] + uy * e], fill=fade(col, k), width=width)
        s += on + off

def clock_face(d, cx, cy, r, t, col, k=1.0, rate=1.0):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=fade(PANEL, k), outline=fade(col, k), width=5)
    for i in range(12):
        a = i / 12 * 2 * math.pi
        d.line([cx + 0.82 * r * math.sin(a), cy - 0.82 * r * math.cos(a), cx + 0.94 * r * math.sin(a), cy - 0.94 * r * math.cos(a)],
               fill=fade(DIM, k), width=3)
    a = t * rate * 2 * math.pi / 4
    d.line([cx, cy, cx + 0.8 * r * math.sin(a), cy - 0.8 * r * math.cos(a)], fill=fade(col, k), width=5)
    d.line([cx, cy, cx + 0.5 * r * math.sin(a / 12), cy - 0.5 * r * math.cos(a / 12)], fill=fade(TXT, k), width=7)
    dot(d, cx, cy, 8, col, k)

def prn(seed, n=48):
    r = random.Random(seed)
    return [r.choice((-1, 1)) for _ in range(n)]

def circ_int(p0, r0, p1, r1):
    """Two intersection points of two circles (or [])."""
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    dd = math.hypot(dx, dy)
    if dd == 0 or dd > r0 + r1 or dd < abs(r0 - r1): return []
    a = (r0 * r0 - r1 * r1 + dd * dd) / (2 * dd)
    h = math.sqrt(max(0.0, r0 * r0 - a * a))
    xm, ym = p0[0] + a * dx / dd, p0[1] + a * dy / dd
    return [(xm + h * dy / dd, ym - h * dx / dd), (xm - h * dy / dd, ym + h * dx / dd)]

def chrome_over(d, step, title, caption, t, dur):
    """chrome() drawn on top of a big Earth: a dark panel keeps the caption readable."""
    from render import wrap
    n = len(wrap(caption, 64))
    y = H - 70 - 52 * n
    d.rectangle([0, y - 24, W, H], fill=BG)
    d.line([0, y - 24, W, y - 24], fill=LINE, width=2)
    chrome(d, step, title, caption, t, dur)

# shared layout for the trilateration scenes (a flat drawing, not to scale)
ECX, ECY, ER = 960, 1460, 760
PX = 960; PY = ECY - ER            # "you", on the Earth's surface (y = 700)
SA, SB, SC = (800, 520), (990, 470), (1160, 530)
def dist(a, b): return math.hypot(a[0] - b[0], a[1] - b[1])
RA, RB, RC = dist(SA, (PX, PY)), dist(SB, (PX, PY)), dist(SC, (PX, PY))

def tri_base(d, k, sats=(SA, SB, SC)):
    earth(d, ECX, ECY, ER, k)
    for s in sats: sat(d, s[0], s[1], 1.0, CYAN, k)

# ---------------- chapter 0 ----------------
def s_hook(d, t, dur):
    k = prog(t, 0.2, 0.7)
    earth(d, 960, 1350, 640, k)
    sats = [(400, 330), (780, 250), (1160, 270), (1520, 350)]
    for i, (x, y) in enumerate(sats):
        for j in range(3):
            r = (t * 150 + j * 150 + i * 47) % 450
            ring(d, x, y, r, mix(BG, CYAN, 0.6 * (1 - r / 450)), k, 3)
    for (x, y) in sats: sat(d, x, y, 1.2, CYAN, k)
    phone(d, 960, 712, 1.3, k)
    kk = prog(t, 2.0, 2.5)
    text(d, (960, 140), "satellites: transmit only", 44, CYAN, "Bold", "mm", k=kk)
    kk = prog(t, 3.0, 3.5)
    box(d, (1060, 600, 1500, 680), PANEL, AMBER, 14, 3, kk)
    text(d, (1280, 640), "your phone: listens only", 34, AMBER, "Bold", "mm", k=kk)
    chrome_over(d, "", "", "GPS satellites don't know where you are. They only broadcast. Your phone listens, and works out where it is by itself.", t, dur)

def s_cover(d, t, dur):
    chrome(d, "", "Here's what we'll cover", "We'll follow one location fix: the satellites, their signal, turning time into distance, the fix itself, Einstein's part, and what throws it off.", t, dur)
    items = [("1", "The sky", "satellites and their clocks", CYAN), ("2", "The signal", "a whisper from 20,000 km", PURPLE),
             ("3", "Distance", "turning time into metres", AMBER), ("4", "The fix", "why it takes four satellites", GREEN),
             ("5", "Einstein", "clocks that run fast", BLUE), ("6", "Errors", "what throws it off", RED)]
    for i, (n, a, b, c) in enumerate(items):
        kk = prog(t, 0.4 + i * 0.45, 0.8 + i * 0.45)
        col, row = i % 2, i // 2
        x, y = 200 + col * 800, 270 + row * 170
        box(d, (x, y, x + 720, y + 130), PANEL, c, 16, 3, kk)
        d.ellipse([x + 26, y + 30, x + 96, y + 100], fill=fade(c, kk))
        text(d, (x + 61, y + 65), n, 38, BG, "Bold", "mm", k=kk)
        text(d, (x + 130, y + 46), a, 40, TXT, "Bold", "lm", k=kk)
        text(d, (x + 130, y + 94), b, 28, DIM, "Medium", "lm", k=kk)

# ---------------- chapter 1: the sky ----------------
def s_orbits(d, t, dur):
    chrome(d, "STEP 1 · THE SKY", "A ring of satellites", "At least 24 satellites in six orbital planes, about 20,200 km up. Each circles the Earth about twice a day.", t, dur)
    k = prog(t, 0.2, 0.6)
    cx, cy, rx, ry = 560, 520, 400, 110
    orbs = []
    for j, ang in enumerate((-35, 0, 35)):
        a = math.radians(ang)
        pts = []
        for i in range(0, 361, 4):
            u = math.radians(i)
            x, y = rx * math.cos(u), ry * math.sin(u)
            pts.append((cx + x * math.cos(a) - y * math.sin(a), cy + x * math.sin(a) + y * math.cos(a)))
        d.line(pts, fill=fade(mix(BG, CYAN, 0.45), k), width=3)
        orbs.append(a)
    earth(d, cx, cy, 150, k)
    for j, a in enumerate(orbs):
        for m in range(2):
            u = t * 0.35 + j * 2.1 + m * math.pi
            x, y = rx * math.cos(u), ry * math.sin(u)
            px, py = cx + x * math.cos(a) - y * math.sin(a), cy + x * math.sin(a) + y * math.cos(a)
            if math.sin(u) < 0 and math.hypot(px - cx, py - cy) < 155: continue   # behind the Earth
            sat(d, px, py, 0.8, CYAN, k)
    text(d, (cx, 800), "(not to scale)", 24, DIM, "Medium", "mm", k=k)
    facts = [("about 20,200 km up", "roughly 3 Earth radii above the surface", CYAN),
             ("one lap: about 12 hours", "so each goes round twice a day", AMBER),
             ("24+ satellites, 6 planes", "several above you almost anywhere", GREEN)]
    for i, (a, b, c) in enumerate(facts):
        kk = prog(t, 1.0 + i * 0.8, 1.5 + i * 0.8)
        y = 280 + i * 165
        box(d, (1060, y, 1760, y + 135), PANEL, c, 16, 3, kk)
        text(d, (1100, y + 48), a, 40, c, "Bold", "lm", k=kk)
        text(d, (1100, y + 100), b, 28, TXT, "Medium", "lm", k=kk)

def s_clock(d, t, dur):
    chrome(d, "STEP 1 · THE SKY", "Atomic clocks, watched from the ground", "Each satellite carries atomic clocks. Ground stations track every satellite's orbit and clock, and upload corrections.", t, dur)
    k = prog(t, 0.2, 0.6)
    sat(d, 520, 320, 2.6, CYAN, k)
    text(d, (520, 410), "satellite", 32, CYAN, "Bold", "mm", k=k)
    kk = prog(t, 1.4, 1.9)
    # ground station: a dish on a mast
    gx, gy = 520, 740
    d.line([gx, gy, gx, gy - 70], fill=fade(DIM, kk), width=8)
    d.chord([gx - 70, gy - 150, gx + 70, gy - 30], 180, 360, fill=fade(PANEL, kk), outline=fade(GREEN, kk), width=4)
    d.line([gx - 160, gy, gx + 160, gy], fill=fade(LINE, kk), width=4)
    text(d, (gx + 110, gy - 100), "ground station", 30, GREEN, "Bold", "lm", k=kk)
    kj = prog(t, 2.2, 2.7)
    arrow(d, (gx - 30, gy - 160), (gx - 30, 450), GREEN, 5, kj)
    arrow(d, (gx + 30, 450), (gx + 30, gy - 160), DIM, 5, kj)
    text(d, (gx - 50, 530), "corrections up", 26, GREEN, "Bold", "rm", k=kj)
    text(d, (gx + 50, 530), "signals down", 26, DIM, "Bold", "lm", k=kj)
    kc = prog(t, 0.8, 1.3)
    clock_face(d, 1320, 450, 170, t, AMBER, kc)
    text(d, (1320, 680), "atomic clocks on board", 36, AMBER, "Bold", "mm", k=kc)
    text(d, (1320, 730), "extremely stable timekeepers", 28, TXT, "Medium", "mm", k=kc)

def s_message(d, t, dur):
    chrome(d, "STEP 1 · THE SKY", "What every satellite broadcasts", "Each satellite broadcasts who it is, its orbit, its clock correction and the time. Slowly: just 50 bits per second.", t, dur)
    k = prog(t, 0.2, 0.6)
    sat(d, 260, 420, 2.0, CYAN, k)
    for j in range(3):
        r = (t * 120 + j * 90) % 260
        d.arc([260 - r, 420 - r, 260 + r, 420 + r], -40, 40, fill=fade(mix(BG, CYAN, 0.7 * (1 - r / 260)), k), width=4)
    rows = [("WHO", "I am satellite 12", CYAN), ("WHERE", "here is my exact orbit", GREEN),
            ("CLOCK", "here is my clock correction", PURPLE), ("WHEN", "this part left me at 10:31:06.000", AMBER)]
    for i, (a, b, c) in enumerate(rows):
        kk = prog(t, 0.8 + i * 0.7, 1.2 + i * 0.7)
        y = 270 + i * 105
        box(d, (620, y, 1720, y + 85), PANEL, c, 14, 3, kk)
        text(d, (660, y + 43), a, 30, c, "Bold", "lm", mono=True, k=kk)
        n = int(len(b) * clamp((t - (0.9 + i * 0.7)) / 0.7))
        text(d, (820, y + 43), b[:n], 34, TXT, "Medium", "lm", k=kk)
    kk = prog(t, 3.8, 4.3)
    text(d, (1170, 730), "(example contents)", 24, DIM, "Medium", "mm", k=kk)
    box(d, (150, 640, 560, 720), PANEL, AMBER, 14, 3, kk)
    text(d, (355, 680), "50 bits per second", 34, AMBER, "Bold", "mm", k=kk)

# ---------------- chapter 2: the signal ----------------
def s_journey(d, t, dur):
    k = prog(t, 0.2, 0.6)
    earth(d, 960, 1700, 1000, k)
    py = 700
    phone(d, 960, py + 6, 1.2, k)
    sx, sy = 960, 250
    sat(d, sx, sy, 1.4, CYAN, k)
    lx, ly = 330, 470
    sat(d, lx, ly, 1.1, PURPLE, k)
    d.line([sx, sy + 40, 960, py - 80], fill=fade(mix(BG, CYAN, 0.4), k), width=3)
    dashed(d, (lx + 30, ly + 10), (930, py - 50), mix(BG, PURPLE, 0.6), k)
    u = clamp((t - 0.8) / 3.0)
    dot(d, sx, sy + 40 + (py - 120 - sy) * u, 11, CYAN, k)
    ms = 67.4 * u
    box(d, (1200, 330, 1700, 470), PANEL, CYAN, 16, 3, k)
    text(d, (1450, 375), "travel time", 28, DIM, "Bold", "mm", k=k)
    text(d, (1450, 430), f"{ms:5.1f} ms", 52, CYAN, "Bold", "mm", mono=True, k=k)
    kk = prog(t, 3.6, 4.1)
    text(d, (1000, 440), "≈ 20,200 km", 30, CYAN, "Bold", "lm", k=kk)
    text(d, (300, 560), "low in the sky: farther,", 28, PURPLE, "Bold", "lm", k=kk)
    text(d, (300, 600), "up to about 86 ms", 28, PURPLE, "Bold", "lm", k=kk)
    chrome_over(d, "STEP 2 · THE SIGNAL", "A 67-millisecond trip", "Straight overhead, the signal travels about 20,200 km: about 67 milliseconds. From low in the sky it's farther, up to about 86.", t, dur)

def s_weak(d, t, dur):
    chrome(d, "STEP 2 · THE SIGNAL", "Quieter than the noise", "By the time it arrives, the signal is weaker than the random radio noise around it. You can't see it by just looking.", t, dur)
    k = prog(t, 0.2, 0.6)
    x0, w, yc = 200, 1520, 470
    rr = random.Random(int(t * 12))
    pts = [(x0 + px, yc + rr.gauss(0, 55)) for px in range(0, w, 6)]
    d.line(pts, fill=fade(DIM, k), width=3)
    kk = prog(t, 1.4, 1.9)
    sig = [(x0 + px, yc + 14 * math.sin(px / 23.0)) for px in range(0, w, 3)]
    d.line(sig, fill=fade(CYAN, kk * 0.8), width=3)
    text(d, (x0, 300), "what the antenna picks up", 30, DIM, "Bold", "lm", k=k)
    kj = prog(t, 2.2, 2.7)
    text(d, (x0 + w, 650), "the GPS signal is in here too, smaller than the noise", 30, CYAN, "Bold", "rm", k=kj)
    arrow(d, (1500, 625), (1460, 500), CYAN, 4, kj)
    text(d, (x0, 740), "(illustration)", 24, DIM, "Medium", "lm", k=kj)

def s_code(d, t, dur):
    chrome(d, "STEP 2 · THE SIGNAL", "Slide the code until it matches", "Each satellite repeats its own code of 1,023 chips every millisecond. The phone slides a copy until it lines up.", t, dur)
    k = prog(t, 0.2, 0.6)
    code = prn(16)
    n, cw, x0 = 24, 52, 330
    off = 6.0 * (1 - prog(t, 0.9, 3.6))
    yr, yl = 340, 500
    text(d, (x0 - 30, yr), "received", 30, DIM, "Bold", "rm", k=k)
    text(d, (x0 - 30, yl), "phone's copy", 30, AMBER, "Bold", "rm", k=k)
    # received: the code is hidden under noise (drawn faintly)
    pts = []
    for i in range(n):
        v = code[i]
        pts += [(x0 + i * cw, yr - v * 32), (x0 + (i + 1) * cw, yr - v * 32)]
    d.line(pts, fill=fade(mix(BG, CYAN, 0.35), k), width=3)
    rr = random.Random(int(t * 12))
    d.line([(x0 + px, yr + rr.gauss(0, 30)) for px in range(0, n * cw, 6)], fill=fade(DIM, k), width=2)
    # local copy, shifted by `off` chips
    pts = []
    for px in range(0, n * cw, 2):
        i = math.floor(px / cw - off) % len(code)
        pts.append((x0 + px, yl - code[i] * 32))
    d.line(pts, fill=fade(AMBER, k), width=4)
    # match meter: correlation of the two patterns at this shift
    s = 0.0; m = 0
    for px in range(0, n * cw, 4):
        s += code[math.floor(px / cw) % len(code)] * code[math.floor(px / cw - off) % len(code)]; m += 1
    c = max(0.0, s / m)
    text(d, (x0 - 30, 640), "match", 30, GREEN, "Bold", "rm", k=k)
    box(d, (x0, 615, x0 + n * cw, 665), PANEL, LINE, 10, 2, k)
    if c > 0.02: d.rounded_rectangle([x0 + 4, 619, x0 + 4 + (n * cw - 8) * c, 661], 8, fill=fade(GREEN if c > 0.9 else mix(BG, GREEN, 0.6), k))
    kk = prog(t, 3.7, 4.2)
    text(d, (x0 + n * cw, 720), "lined up: the signal adds up, the noise doesn't", 30, GREEN, "Bold", "rm", k=kk)
    text(d, (x0, 720), "(a short stretch shown)", 24, DIM, "Medium", "lm", k=kk)

def s_doppler(d, t, dur):
    chrome(d, "STEP 2 · THE SIGNAL", "Searching timing and frequency", "Satellites move at almost 4 km per second, so the frequency is Doppler-shifted. The phone searches a grid of timing and frequency.", t, dur)
    k = prog(t, 0.2, 0.6)
    sat(d, 340, 380, 1.6, CYAN, k)
    arrow(d, (420, 380), (580, 330), CYAN, 5, k)
    text(d, (360, 480), "≈ 3.9 km per second", 32, CYAN, "Bold", "mm", k=k)
    text(d, (360, 540), "Doppler shift:", 30, TXT, "Bold", "mm", k=prog(t, 0.8, 1.3))
    text(d, (360, 580), "a few kHz", 30, TXT, "Bold", "mm", k=prog(t, 0.8, 1.3))
    gx, gy, cols, rows, cw, ch = 720, 270, 16, 8, 60, 56
    hit = (11, 5)
    scan = int(clamp((t - 1.0) / 2.8) * (cols * rows))
    for r in range(rows):
        for cidx in range(cols):
            idx = r * cols + cidx
            x, y = gx + cidx * cw, gy + r * ch
            col = PANEL
            if idx < scan: col = mix(PANEL, DIM, 0.25)
            if idx == scan and scan < cols * rows: col = mix(PANEL, AMBER, 0.6)
            if (cidx, r) == hit and idx < scan: col = GREEN
            d.rectangle([x + 2, y + 2, x + cw - 2, y + ch - 2], fill=fade(col, k), outline=fade(LINE, k))
    text(d, (gx + cols * cw / 2, gy + rows * ch + 34), "code timing →", 28, DIM, "Bold", "mm", k=k)
    text(d, (gx - 14, gy + rows * ch / 2), "frequency", 28, DIM, "Bold", "rm", k=k)
    kk = prog(t, 3.8, 4.3)
    hx, hy = gx + hit[0] * cw + cw / 2, gy + hit[1] * ch + ch / 2
    ring(d, hx, hy, 40, GREEN, kk, 4)
    text(d, (gx + cols * cw, gy - 26), "found it", 30, GREEN, "Bold", "rm", k=kk)

# ---------------- chapter 3: distance ----------------
def s_distance(d, t, dur):
    chrome(d, "STEP 3 · DISTANCE", "Time becomes distance", "Lining up the code tells the phone the travel time. Multiply by the speed of light, and you have the distance.", t, dur)
    k = prog(t, 0.2, 0.6)
    text(d, (W // 2, 330), "distance = travel time × speed of light", 54, TXT, "Bold", "mm", k=k)
    kk = prog(t, 1.4, 1.9)
    text(d, (W // 2, 450), "0.070 s × 299,792 km/s ≈ 20,985 km", 46, AMBER, "Bold", "mm", mono=True, k=kk)
    text(d, (W // 2, 510), "(example)", 24, DIM, "Medium", "mm", k=kk)
    kj = prog(t, 2.4, 2.9)
    x0, x1, y = 300, 1620, 660
    sat(d, x0, y, 1.0, CYAN, kj)
    phone(d, x1, y + 30, 1.0, kj)
    u = clamp((t - 2.6) / 2.0)
    d.line([x0 + 60, y, x0 + 60 + (x1 - 60 - x0 - 60) * u, y], fill=fade(AMBER, kj), width=5)
    for i in range(6):
        xx = x0 + 60 + (x1 - x0 - 120) * i / 5
        if (xx - x0 - 60) <= (x1 - x0 - 120) * u + 1:
            d.line([xx, y - 14, xx, y + 14], fill=fade(AMBER, kj), width=3)

def s_nanos(d, t, dur):
    chrome(d, "STEP 3 · DISTANCE", "Tiny times, big distances", "Light covers 300 km in a millisecond, 300 m in a microsecond, and about 30 cm in a nanosecond.", t, dur)
    rows = [("1 millisecond", "0.001 s", "300 km", 1.0, PURPLE), ("1 microsecond", "0.000 001 s", "300 m", 0.62, CYAN),
            ("1 nanosecond", "0.000 000 001 s", "30 cm", 0.24, AMBER)]
    for i, (a, b, c, wfr, col) in enumerate(rows):
        kk = prog(t, 0.4 + i * 0.9, 0.9 + i * 0.9)
        y = 290 + i * 150
        text(d, (200, y + 20), a, 40, col, "Bold", "lm", k=kk)
        text(d, (200, y + 70), b, 26, DIM, "Medium", "lm", mono=True, k=kk)
        arrow(d, (660, y + 40), (760, y + 40), DIM, 5, kk)
        d.rounded_rectangle([800, y + 10, 800 + 640 * wfr * kk + 4, y + 70], 10, fill=fade(col, kk))
        text(d, (1720, y + 40), c, 48, col, "Bold", "rm", mono=True, k=kk)
    text(d, (W // 2, 760), "(bars not to scale)", 24, DIM, "Medium", "mm", k=prog(t, 2.6, 3.0))
    kk = prog(t, 3.4, 3.9)
    text(d, (W // 2, 720), "a few metres needs timing to a few billionths of a second", 34, GREEN, "Bold", "mm", k=kk)

def s_where(d, t, dur):
    chrome(d, "STEP 3 · DISTANCE", "But where was the satellite?", "The orbit data in the message lets the phone work out exactly where the satellite was when the signal left.", t, dur)
    k = prog(t, 0.2, 0.6)
    pts = []
    for i in range(0, 181, 3):
        u = math.radians(180 + i)
        pts.append((960 + 760 * math.cos(u), 760 + 480 * math.sin(u)))
    d.line(pts, fill=fade(mix(BG, CYAN, 0.45), k), width=3)
    text(d, (230, 700), "orbit", 28, DIM, "Bold", "mm", k=k)
    u = math.radians(180 + 55 + 20 * prog(t, 0.6, 4.0))
    sx, sy = 960 + 760 * math.cos(u), 760 + 480 * math.sin(u)
    u0 = math.radians(235)
    ox, oy = 960 + 760 * math.cos(u0), 760 + 480 * math.sin(u0)
    kk = prog(t, 1.2, 1.7)
    ring(d, ox, oy, 26, AMBER, kk, 4)
    d.line([ox - 36, oy, ox + 36, oy], fill=fade(AMBER, kk), width=3)
    d.line([ox, oy - 36, ox, oy + 36], fill=fade(AMBER, kk), width=3)
    text(d, (ox - 50, oy - 50), "here, when it sent the signal", 28, AMBER, "Bold", "rm", k=kk)
    sat(d, sx, sy, 1.1, CYAN, k)
    kj = prog(t, 2.4, 2.9)
    px, py = 1380, 720
    phone(d, px, py + 30, 1.0, kj)
    dashed(d, (ox, oy), (px, py - 30), AMBER, kj, 4)
    text(d, ((ox + px) / 2 + 60, (oy + py) / 2 - 20), "measured distance", 30, AMBER, "Bold", "lm", k=kj)
    kq = prog(t, 3.4, 3.9)
    box(d, (1230, 260, 1760, 380), PANEL, GREEN, 14, 3, kq)
    text(d, (1495, 300), "known centre", 32, GREEN, "Bold", "mm", k=kq)
    text(d, (1495, 345), "+ known distance", 32, GREEN, "Bold", "mm", k=kq)

# ---------------- chapter 4: the fix ----------------
def s_one(d, t, dur):
    k = prog(t, 0.2, 0.6)
    tri_base(d, k, (SA,))
    kk = prog(t, 0.8, 2.4)
    ring(d, SA[0], SA[1], RA * kk, CYAN, 1.0 if kk > 0 else 0, 4)
    kj = prog(t, 2.6, 3.1)
    text(d, (1110, 370), "you're somewhere on here", 34, CYAN, "Bold", "lm", k=kj)
    ex, ey = SA[0] + RA * math.cos(-0.52), SA[1] + RA * math.sin(-0.52)
    arrow(d, (1100, 380), (ex + 8, ey - 4), CYAN, 4, kj)
    text(d, (1720, 760), "(flat drawing, not to scale)", 24, DIM, "Medium", "rm", k=kj)
    chrome_over(d, "STEP 4 · THE FIX", "One satellite: a sphere", "One distance puts you somewhere on a giant sphere around the satellite. On this flat drawing, it's a circle.", t, dur)

def s_two(d, t, dur):
    k = prog(t, 0.2, 0.6)
    tri_base(d, k, (SA, SB))
    ring(d, SA[0], SA[1], RA, CYAN, k, 4)
    kk = prog(t, 0.8, 2.2)
    ring(d, SB[0], SB[1], RB * kk, PURPLE, 1.0 if kk > 0 else 0, 4)
    kj = prog(t, 2.4, 2.9)
    for (x, y) in circ_int(SA, RA, SB, RB):
        dot(d, x, y, 14, AMBER, kj)
    text(d, (1720, 760), "(flat drawing, not to scale)", 24, DIM, "Medium", "rm", k=kj)
    text(d, (1720, 330), "in 3D: a ring of points", 34, AMBER, "Bold", "rm", k=kj)
    chrome_over(d, "STEP 4 · THE FIX", "Two satellites: a ring", "Two spheres meet in a circle: a whole ring of possible places. On a flat drawing, that ring shows up as two points.", t, dur)

def s_three(d, t, dur):
    k = prog(t, 0.2, 0.6)
    tri_base(d, k)
    ring(d, SA[0], SA[1], RA, CYAN, k, 4)
    ring(d, SB[0], SB[1], RB, PURPLE, k, 4)
    kk = prog(t, 0.8, 2.2)
    ring(d, SC[0], SC[1], RC * kk, GREEN, 1.0 if kk > 0 else 0, 4)
    kj = prog(t, 2.4, 2.9)
    dot(d, PX, PY, 16, AMBER, kj)
    ring(d, PX, PY, 34, AMBER, kj, 4)
    text(d, (PX + 50, PY - 30), "you", 40, AMBER, "Bold", "lm", k=kj)
    kq = prog(t, 3.2, 3.7)
    text(d, (1460, 330), "trilateration:", 34, TXT, "Bold", "lm", k=kq)
    text(d, (1460, 375), "position from distances", 30, DIM, "Medium", "lm", k=kq)
    chrome_over(d, "STEP 4 · THE FIX", "Three satellites: two points", "A third sphere cuts the ring to two points. One is far out in space and is thrown away. The other is you.", t, dur)

def s_pseudo(d, t, dur):
    k = prog(t, 0.2, 0.6)
    tri_base(d, k)
    bias = 70 * (1 - prog(t, 2.6, 4.6))
    for s, r, c in ((SA, RA, CYAN), (SB, RB, PURPLE), (SC, RC, GREEN)):
        ring(d, s[0], s[1], r + bias, c, k, 4)
    if bias > 3:
        box(d, (1480, 600, 1880, 680), PANEL, RED, 14, 3, k)
        text(d, (1680, 640), "clock error: no single point", 28, RED, "Bold", "mm", k=k)
    else:
        kj = prog(t, 4.6, 5.0)
        dot(d, PX, PY, 16, AMBER, kj)
        box(d, (1480, 600, 1880, 680), PANEL, GREEN, 14, 3, kj)
        text(d, (1680, 640), "clock error solved too", 28, GREEN, "Bold", "mm", k=kj)
    chrome_over(d, "STEP 4 · THE FIX", "The catch: your phone's clock", "Your phone's clock is cheap. Off by 1 ms, every distance is wrong by 300 km, all by the same amount. The circles don't meet.", t, dur)

def s_four(d, t, dur):
    chrome(d, "STEP 4 · THE FIX", "Four unknowns, four satellites", "Three numbers for position, plus the phone's clock error: four unknowns, so at least four satellites.", t, dur)
    items = [("x", CYAN), ("y", CYAN), ("z", CYAN), ("clock", AMBER)]
    for i, (a, c) in enumerate(items):
        kk = prog(t, 0.4 + i * 0.5, 0.8 + i * 0.5)
        x = 260 + i * 260
        box(d, (x, 300, x + 210, 440), PANEL, c, 16, 3, kk)
        text(d, (x + 105, 370), a, 52 if a != "clock" else 42, c, "Bold", "mm", mono=True, k=kk)
    text(d, (515, 480), "position", 28, CYAN, "Bold", "mm", k=prog(t, 1.6, 2.0))
    text(d, (1045, 480), "phone's clock error", 28, AMBER, "Bold", "mm", k=prog(t, 1.8, 2.2))
    kk = prog(t, 2.4, 2.9)
    arrow(d, (1320, 370), (1420, 370), DIM, 6, kk)
    for i in range(4):
        sat(d, 1500 + (i % 2) * 170, 310 + (i // 2) * 120, 1.0, CYAN, kk)
    text(d, (1585, 520), "at least 4", 36, TXT, "Bold", "mm", k=kk)
    kj = prog(t, 3.4, 3.9)
    box(d, (360, 600, 1560, 700), PANEL, GREEN, 16, 3, kj)
    text(d, (960, 650), "bonus: your phone now knows the time very precisely", 34, GREEN, "Bold", "mm", k=kj)

# ---------------- chapter 5: Einstein ----------------
def s_relativity(d, t, dur):
    chrome(d, "STEP 5 · EINSTEIN", "Clocks in orbit tick faster", "Speed slows the satellite clocks by about 7 µs a day. Weaker gravity speeds them up by about 45. Net: about 38 µs a day fast.", t, dur)
    k = prog(t, 0.2, 0.6)
    clock_face(d, 300, 380, 110, t, DIM, k, 1.0)
    text(d, (300, 530), "on the ground", 28, DIM, "Bold", "mm", k=k)
    sat(d, 300, 640, 1.0, CYAN, k)
    text(d, (300, 720), "in orbit", 28, CYAN, "Bold", "mm", k=k)
    zx, sc = 1060, 8.5            # zero line and pixels per microsecond
    d.line([zx, 270, zx, 700], fill=fade(LINE, k), width=3)
    text(d, (zx, 250), "0", 26, DIM, "Bold", "mm", k=k)
    bars = [("moving fast (special relativity)", -7, RED), ("weaker gravity (general relativity)", 45, GREEN),
            ("overall, per day", 38, AMBER)]
    for i, (a, v, c) in enumerate(bars):
        kk = prog(t, 0.8 + i * 1.0, 1.4 + i * 1.0)
        y = 310 + i * 140
        text(d, (zx - 80 if v > 0 else zx + 80, y), a, 28, TXT, "Medium", "rm" if v > 0 else "lm", k=kk)
        x1 = zx + v * sc * kk
        d.rounded_rectangle([min(zx, x1), y + 25, max(zx, x1), y + 75], 8, fill=fade(c, kk))
        lab = f"{v:+d} µs"
        text(d, (x1 + (16 if v > 0 else -16), y + 50), lab, 34, c, "Bold", "lm" if v > 0 else "rm", mono=True, k=kk)
    text(d, (zx, 740), "(approximate, microseconds per day)", 24, DIM, "Medium", "mm", k=prog(t, 3.4, 3.9))

def s_relfix(d, t, dur):
    chrome(d, "STEP 5 · EINSTEIN", "38 microseconds = 11 km", "38 µs of light travel is over 11 km. So the clocks are set to tick slightly slow before launch, and receivers add a small correction.", t, dur)
    k = prog(t, 0.2, 0.6)
    text(d, (W // 2, 320), "38 µs × 299,792 km/s ≈ 11.4 km", 54, AMBER, "Bold", "mm", mono=True, k=k)
    kk = prog(t, 1.4, 1.9)
    box(d, (200, 430, 900, 640), PANEL, GREEN, 16, 3, kk)
    text(d, (550, 490), "before launch", 36, GREEN, "Bold", "mm", k=kk)
    text(d, (550, 550), "clocks set to tick", 30, TXT, "Medium", "mm", k=kk)
    text(d, (550, 595), "very slightly slow", 30, TXT, "Medium", "mm", k=kk)
    kj = prog(t, 2.6, 3.1)
    box(d, (1020, 430, 1720, 640), PANEL, CYAN, 16, 3, kj)
    text(d, (1370, 490), "in the receiver", 36, CYAN, "Bold", "mm", k=kj)
    text(d, (1370, 550), "a small extra correction:", 30, TXT, "Medium", "mm", k=kj)
    text(d, (1370, 595), "orbits aren't perfect circles", 30, TXT, "Medium", "mm", k=kj)
    text(d, (W // 2, 720), "relativity, built into every fix", 34, AMBER, "Bold", "mm", k=prog(t, 3.6, 4.1))

# ---------------- chapter 6: errors ----------------
def s_atmos(d, t, dur):
    chrome(d, "STEP 6 · ERRORS", "The air slows the signal", "The ionosphere and the lower air add delay. Two frequencies are delayed by different amounts, so comparing them cancels most of the ionosphere's error.", t, dur)
    k = prog(t, 0.2, 0.6)
    d.rectangle([120, 330, 1100, 420], fill=fade((40, 30, 70), k))
    text(d, (140, 375), "ionosphere: charged particles", 28, PURPLE, "Bold", "lm", k=k)
    d.rectangle([120, 590, 1100, 660], fill=fade((24, 44, 56), k))
    text(d, (140, 625), "lower air: water vapour", 28, CYAN, "Bold", "lm", k=k)
    d.line([120, 740, 1100, 740], fill=fade(LINE, k), width=4)
    sat(d, 820, 270, 1.1, CYAN, k)
    phone(d, 820, 740, 1.0, k)
    d.line([820, 305, 820, 680], fill=fade(mix(BG, DIM, 0.5), k), width=2)
    def ypos(u, slow):
        # simple travel model: slower inside the layers; `slow` scales the ionosphere slowdown
        y, tt = 305.0, 0.0
        while tt < u and y < 680:
            v = 1.0
            if 330 <= y <= 420: v = 1.0 / (1 + slow)
            if 590 <= y <= 660: v = 0.8
            y += 4 * v; tt += 0.01
        return y
    u = clamp((t - 0.8) / 3.0) * 1.3
    dot(d, 795, ypos(u, 0.9), 11, AMBER, k)
    dot(d, 845, ypos(u, 1.9), 11, GREEN, k)
    kk = prog(t, 1.2, 1.7)
    text(d, (760, 520), "L1", 28, AMBER, "Bold", "rm", mono=True, k=kk)
    text(d, (880, 520), "L5", 28, GREEN, "Bold", "lm", mono=True, k=kk)
    kj = prog(t, 3.0, 3.5)
    box(d, (1200, 330, 1760, 640), PANEL, GREEN, 16, 3, kj)
    text(d, (1480, 390), "two frequencies", 36, GREEN, "Bold", "mm", k=kj)
    text(d, (1480, 460), "delayed by different", 30, TXT, "Medium", "mm", k=kj)
    text(d, (1480, 505), "amounts in the ionosphere", 30, TXT, "Medium", "mm", k=kj)
    text(d, (1480, 575), "compare → cancel most of it", 30, AMBER, "Bold", "mm", k=kj)
    text(d, (1100, 780), "(illustration)", 24, DIM, "Medium", "rm", k=kj)

def s_multipath(d, t, dur):
    chrome(d, "STEP 6 · ERRORS", "Bounced off a building", "In cities, buildings block the direct signal and the phone may hear a reflection. The path is longer, so the satellite looks farther away.", t, dur)
    k = prog(t, 0.2, 0.6)
    gy = 760
    d.line([120, gy, 1800, gy], fill=fade(LINE, k), width=4)
    box(d, (560, 520, 760, gy), PANEL, LINE, 6, 3, k)
    box(d, (1150, 250, 1400, gy), PANEL, LINE, 6, 3, k)
    for bx0, bx1, by in ((560, 760, 520), (1150, 1400, 250)):
        for yy in range(by + 30, gy - 20, 60):
            for xx in range(bx0 + 25, bx1 - 30, 50):
                d.rectangle([xx, yy, xx + 22, yy + 30], fill=fade(mix(PANEL, AMBER, 0.18), k))
    S, P = (250, 280), (950, 760)
    sat(d, S[0], S[1], 1.2, CYAN, k)
    phone(d, P[0], P[1], 1.0, k)
    kk = prog(t, 0.8, 1.4)
    hit = (S[0] + (520 - S[1]) * (P[0] - S[0]) / (P[1] - S[1]), 520)   # where the direct line meets the roof
    dashed(d, S, hit, RED, kk, 4)
    d.line([hit[0] - 18, hit[1] - 18, hit[0] + 18, hit[1] + 18], fill=fade(RED, kk), width=6)
    d.line([hit[0] - 18, hit[1] + 18, hit[0] + 18, hit[1] - 18], fill=fade(RED, kk), width=6)
    text(d, (500, 520), "direct path blocked", 28, RED, "Bold", "rm", k=kk)
    kj = prog(t, 1.8, 2.4)
    R = (1150, S[1] + (1150 - S[0]) * (P[1] - S[1]) / (2 * 1150 - P[0] - S[0]))
    d.line([S, R], fill=fade(AMBER, kj), width=5)
    arrow(d, R, (P[0] + 20, P[1] - 64), AMBER, 5, kj)
    kq = prog(t, 3.0, 3.5)
    box(d, (1440, 300, 1800, 470), PANEL, AMBER, 14, 3, kq)
    text(d, (1620, 345), "reflection", 32, AMBER, "Bold", "mm", k=kq)
    text(d, (1620, 395), "longer path", 28, TXT, "Medium", "mm", k=kq)
    text(d, (1620, 435), "= looks farther", 28, TXT, "Medium", "mm", k=kq)

def strip_poly(c, ang, w, L):
    ux, uy = math.cos(ang), math.sin(ang)
    nx, ny = -uy, ux
    return [(c[0] + ux * L + nx * w, c[1] + uy * L + ny * w), (c[0] - ux * L + nx * w, c[1] - uy * L + ny * w),
            (c[0] - ux * L - nx * w, c[1] - uy * L - ny * w), (c[0] + ux * L - nx * w, c[1] + uy * L - ny * w)]

def overlap_poly(c, a1, a2, w):
    """Parallelogram where two strips (direction a1, a2, half-width w) overlap."""
    n1 = (-math.sin(a1), math.cos(a1)); n2 = (-math.sin(a2), math.cos(a2))
    det = n1[0] * n2[1] - n1[1] * n2[0]
    pts = []
    for s1, s2 in ((1, 1), (1, -1), (-1, -1), (-1, 1)):
        b1, b2 = s1 * w, s2 * w
        x = (b1 * n2[1] - b2 * n1[1]) / det; y = (n1[0] * b2 - n2[0] * b1) / det
        pts.append((c[0] + x, c[1] + y))
    return pts

def s_geometry(d, t, dur):
    chrome(d, "STEP 6 · ERRORS", "Spread out beats bunched up", "Satellites spread across the sky give a small patch of uncertainty. Bunched together, the same errors smear into a long sliver.", t, dur)
    panels = [(520, "spread out", math.radians(45), math.radians(135), GREEN, 0.4),
              (1400, "bunched up", math.radians(75), math.radians(105), RED, 1.8)]
    for cx, name, l1, l2, col, st in panels:
        kk = prog(t, st, st + 0.5)
        cy = 600
        box(d, (cx - 400, 230, cx + 400, 790), PANEL, LINE, 16, 3, kk)
        text(d, (cx, 270), name, 36, col, "Bold", "mm", k=kk)
        for los, sc in ((l1, CYAN), (l2, PURPLE)):
            sx, sy = cx - 210 * math.cos(los), cy - 210 * math.sin(los)
            sat(d, sx, sy, 0.8, sc, kk)
            a = los + math.pi / 2
            d.polygon(strip_poly((cx, cy), a, 22, 250), fill=fade(mix(PANEL, sc, 0.35), kk))
        poly = overlap_poly((cx, cy), l1 + math.pi / 2, l2 + math.pi / 2, 22)
        kj = prog(t, st + 1.0, st + 1.5)
        d.polygon(poly, fill=fade(col, kj))
        text(d, (cx, 760), "small patch" if col == GREEN else "long sliver", 28, col, "Bold", "mm", k=kj)

def s_help(d, t, dur):
    chrome(d, "STEP 6 · ERRORS", "How phones do even better", "Phones download orbit data to start faster, listen to several satellite systems, and use Wi-Fi and motion sensors to fill gaps.", t, dur)
    items = [("Assisted start", "orbit data over the network: faster first fix", CYAN),
             ("More systems", "GPS, Galileo, GLONASS, BeiDou", PURPLE),
             ("Wi-Fi and cell signals", "help in cities and indoors", AMBER),
             ("Motion sensors", "fill in short gaps, like tunnels", GREEN)]
    for i, (a, b, c) in enumerate(items):
        kk = prog(t, 0.4 + i * 0.6, 0.9 + i * 0.6)
        col, row = i % 2, i // 2
        x, y = 160 + col * 820, 270 + row * 190
        box(d, (x, y, x + 780, y + 160), PANEL, c, 16, 3, kk)
        text(d, (x + 40, y + 55), a, 40, c, "Bold", "lm", k=kk)
        text(d, (x + 40, y + 113), b, 29, TXT, "Medium", "lm", k=kk)
    text(d, (W // 2, 720), "open sky: a phone is often within a few metres", 34, GREEN, "Bold", "mm", k=prog(t, 3.2, 3.7))

def s_recap(d, t, dur):
    chrome(d, "RECAP", "From a whisper to a blue dot", "Satellites broadcast time and orbit. The phone matches codes, turns travel time into distance, solves for four unknowns, and corrects the errors.", t, dur)
    stg = [("Broadcast", CYAN), ("Listen", PURPLE), ("Distance", AMBER), ("Solve", GREEN), ("Relativity", BLUE), ("Correct", RED)]
    x0, x1, y = 220, 1700, 330
    d.line([x0, y, x0 + (x1 - x0) * prog(t, 0.3, 4.0), y], fill=LINE, width=6)
    for i, (nm, c) in enumerate(stg):
        s = 0.5 + i * 0.6; kk = prog(t, s, s + 0.4)
        if kk <= 0: continue
        x = x0 + i * (x1 - x0) / 5
        d.ellipse([x - 22, y - 22, x + 22, y + 22], fill=fade(c, kk))
        text(d, (x, y - 60), nm, 34, c, "Bold", "mm", k=kk)
    if t > 4.0:
        kk = prog(t, 4.0, 4.6)
        P = (960, 740)
        for s, c in (((860, 620), CYAN), ((980, 590), PURPLE), ((1080, 640), GREEN)):
            ring(d, s[0], s[1], dist(s, P), c, kk, 3)
            sat(d, s[0], s[1], 0.6, c, kk)
        dot(d, P[0], P[1], 13, AMBER, kk)

def s_end(d, t, dur):
    k = prog(t, 0.2, 0.9)
    text(d, (W // 2, 400), "NEXT EPISODE", 34, CYAN, "Bold", "mm", k=k)
    text(d, (W // 2, 500), "How does a lithium-ion battery", 76, TXT, "Bold", "mm", k=k)
    text(d, (W // 2, 590), "actually store energy?", 76, TXT, "Bold", "mm", k=k)
    text(d, (W // 2, 740), "Subscribe so you don't miss it", 36, DIM, "Medium", "mm", k=prog(t, 1.2, 1.9))

SCENES = [("01_hook", s_hook, 8), ("02_cover", s_cover, 8),
          ("03_orbits", s_orbits, 8), ("04_clock", s_clock, 8), ("05_message", s_message, 8),
          ("06_journey", s_journey, 8), ("07_weak", s_weak, 8), ("08_code", s_code, 8), ("09_doppler", s_doppler, 8),
          ("10_distance", s_distance, 8), ("11_nanos", s_nanos, 8), ("12_where", s_where, 8),
          ("13_one", s_one, 8), ("14_two", s_two, 8), ("15_three", s_three, 8), ("16_pseudo", s_pseudo, 8), ("17_four", s_four, 8),
          ("18_relativity", s_relativity, 8), ("19_relfix", s_relfix, 8),
          ("20_atmos", s_atmos, 8), ("21_multipath", s_multipath, 8), ("22_geometry", s_geometry, 8), ("23_help", s_help, 8),
          ("24_recap", s_recap, 8), ("25_end", s_end, 6)]

NARRATION = {
 "01_hook": "Your phone knows where you are, to within a few metres, almost anywhere on Earth. But here's the twist. The G P S satellites have no idea where you are. They don't even know you exist. They only broadcast. Your phone listens, and does all the work itself. Let's follow one location fix, from space to your screen.",
 "02_cover": "Here's the plan. First, the satellites, and the clocks they carry. Then, the signal, and how your phone hears something so faint. Then how time becomes distance, and why it takes four satellites to find you. Then, Einstein's surprising part in all this. And finally, what throws it off, and how phones fight back.",
 "03_orbits": "Step one: the sky. G P S is built around a constellation of at least twenty four satellites, spread across six orbital planes, about twenty thousand kilometres up. Each one circles the Earth in about twelve hours, so twice a day. They're arranged so that from almost anywhere on Earth, several are above the horizon at any moment.",
 "04_clock": "The heart of every satellite is its clock. Each one carries atomic clocks, which are extraordinarily stable timekeepers. Even so, they're watched constantly. A network of ground stations tracks every satellite, measures its orbit and how its clock is drifting, and uploads corrections. So each satellite always knows where it is, and what time it is.",
 "05_message": "So what does a satellite actually send? Essentially, two things: where it is, and what time it is. Its signal carries a navigation message. Which satellite this is. The details of its orbit. A correction for its clock. And timing information for the moment the signal was sent. And it's sent incredibly slowly, at just fifty bits per second.",
 "06_journey": "Step two: the signal. Let's follow it down. From a satellite straight overhead, the signal travels about twenty thousand kilometres, at the speed of light. That takes about sixty seven thousandths of a second. From a satellite low in the sky, the path is longer, and the trip can take up to about eighty six thousandths of a second.",
 "07_weak": "By the time it reaches you, the signal is astonishingly weak. It has travelled so far, and is spread so thinly, that at your antenna it's actually weaker than the random radio noise all around it. You can't find it by just looking at what the antenna picks up. So how does your phone hear it at all?",
 "08_code": "The trick is a code. Every satellite repeats its own pattern of one thousand and twenty three on-off chips, every millisecond. Your phone knows every satellite's pattern. It makes its own copy, and slides it in time until it lines up with the faint signal. When they match, the signal adds up, and the random noise doesn't. The signal pops out.",
 "09_doppler": "There's one more complication. Each satellite moves at almost four kilometres every second, so its signal arrives slightly shifted in frequency. That's the Doppler effect, and the shift can be a few kilohertz. So the phone searches two things at once: the timing of the code, and the frequency. It checks a grid of possibilities, until one lights up.",
 "10_distance": "Step three: distance. Lining up the code does something else, too. It tells the phone exactly when the signal arrived, and the message says when it was sent. The difference is the travel time. Multiply that by the speed of light, and you get the distance. For example, seventy thousandths of a second means about twenty one thousand kilometres.",
 "11_nanos": "That's why timing is everything. Light covers three hundred kilometres in a thousandth of a second. In a millionth of a second, three hundred metres. And in a billionth of a second, about thirty centimetres. So to find you within a few metres, the timing has to be good to within a few billionths of a second.",
 "12_where": "A distance on its own isn't enough, though. You also need to know where the satellite was, at the moment it sent the signal. That's what the orbit data in the navigation message is for. From it, the phone works out the satellite's position very precisely. Now it has a known centre point, and a known distance from it.",
 "13_one": "Step four: the fix. One satellite, and one distance, tells you that you're somewhere on a giant sphere, centred on that satellite. That's not very useful yet. You could be anywhere on it. On this flat drawing, the sphere shows up as a circle.",
 "14_two": "Add a second satellite. Now you must be somewhere both spheres meet. In three dimensions, two spheres meet in a circle, a whole ring of possible places. On our flat drawing, that ring shows up as just two points.",
 "15_three": "A third satellite cuts that ring down to just two points. One of them is usually far out in space, or makes no sense, so it's thrown away. The other one is you. This is called trilateration: finding a position from distances, rather than angles.",
 "16_pseudo": "But there's a catch. The satellites have atomic clocks. Your phone has a cheap quartz one. If it's off by just one thousandth of a second, every distance is wrong by three hundred kilometres, all by the same amount. These rough distances are called pseudoranges. Now the circles don't meet at one point. So the phone adjusts its clock error until they do.",
 "17_four": "So the phone really has four unknowns. Three numbers for its position, and one for its own clock error. Four unknowns need at least four measurements. That's why G P S needs at least four satellites. In practice, phones often use many more. And there's a bonus: once it's solved, your phone knows the time very precisely too.",
 "18_relativity": "Step five: Einstein. The satellite clocks don't tick at quite the same rate as clocks on the ground. Because they're moving fast, special relativity slows them by about seven microseconds a day. But they're high up, where gravity is weaker, and general relativity speeds them up by about forty five. Overall, they run fast by about thirty eight microseconds every day.",
 "19_relfix": "That sounds tiny. But in thirty eight microseconds, light travels more than eleven kilometres. So relativity is built into the system. The satellite clocks are set to tick very slightly slow before launch, so that in orbit, they match the ground. And receivers apply a small extra correction, because the orbits aren't perfect circles.",
 "20_atmos": "Step six: what throws it off. The signal doesn't travel through empty space the whole way. High up, the ionosphere, a layer of charged particles, slows it down. Lower down, the air and water vapour add a little more delay. Phones use models to correct for this. And phones that receive two frequencies can compare them, because the ionosphere delays each by a different amount. That cancels most of its error.",
 "21_multipath": "In cities, there's another problem. Tall buildings can block the direct signal, and the phone may pick up a reflection instead, bouncing off a wall. The reflected path is longer, so that satellite looks farther away than it really is. This is called multipath, and it's a big reason your location can wander between tall buildings.",
 "22_geometry": "Geometry matters too. If the satellites you're using are spread out across the sky, their circles cross at wide angles, and the uncertainty is a small patch. If they're bunched together, the circles cross at shallow angles, and the same small errors smear your position into a long sliver. Engineers call this dilution of precision.",
 "23_help": "Phones also have some help. Instead of waiting for that slow fifty bit per second message, they can download the satellite orbits over the network, so the first fix comes much faster. Most also listen to other satellite systems, like Galileo, GLONASS and BeiDou. And Wi-Fi and motion sensors fill in the gaps. Under open sky, a phone is often accurate to within a few metres.",
 "24_recap": "Let's recap. The satellites broadcast their position and the time, and nothing else. Your phone finds each faint signal by matching its code. Travel time becomes distance. Four or more distances solve for your position and the phone's clock error. And corrections for relativity, the atmosphere and reflections keep it accurate. All in a moment.",
 "25_end": "Next episode: how does a lithium-ion battery actually store energy? Subscribe so you don't miss it.",
}
OUTPUT = "how_gps_knows_where_you_are_ep16_narrated.mp4"

def frame(fn, t, dur):
    im = Image.new("RGB", (W, H), BG)
    fn(ImageDraw.Draw(im), t, dur)
    a = min(clamp(t / 0.35), clamp((dur - t) / 0.35))
    return im if a >= 1 else Image.blend(Image.new("RGB", (W, H), (0, 0, 0)), im, a)

def render(name, fn, dur):
    out, tmp = f"ep16/{name}.mp4", f"ep16/{name}.tmp.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                          "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "18",
                          "-preset", "veryfast", "-pix_fmt", "yuv420p", tmp], stdin=subprocess.PIPE)
    for i in range(int(round(dur * FPS))):
        p.stdin.write(frame(fn, i / FPS, dur).tobytes())
    p.stdin.close()
    if p.wait() == 0: os.replace(tmp, out)

os.makedirs("ep16", exist_ok=True)
if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    for j in range(0, len(SCENES), 9):
        s = Image.new("RGB", (W * 3, H * 3))
        for i, (_, fn, dur) in enumerate(SCENES[j:j + 9]):
            s.paste(frame(fn, dur * 0.85, dur), ((i % 3) * W, (i // 3) * H))
        s.resize((2880, 1620)).save(f"ep16/sheet{j // 9 + 1}.jpg", quality=85)
