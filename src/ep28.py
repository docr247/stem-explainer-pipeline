"""Tech 101, episode 28: How does your phone know which way is up? (accelerometers and gyroscopes)
Style: blueprint. Format: versus (accelerometer vs gyroscope, then how the phone fuses them)."""
import math, sys, random
from PIL import ImageDraw
import style
from style import clamp, ease, prog, mix

S = style.get("blueprint")
W, H, FPS = S.W, S.H, S.FPS
VOICE, SPEED, LANG = S.VOICE, S.SPEED, S.LANG
BG, PANEL, LINE, TXT, DIM = S.BG, S.PANEL, S.LINE, S.TXT, S.DIM
CYAN, AMBER, GREEN, RED, PURPLE, BLUE = S.ACCENT, S.HILITE, S.GOOD, S.BAD, S.EXTRA, S.BLUE
F = S.fade

# one colour per idea, used the same way in every scene
ACC = CYAN           # accelerometer
GYRO = PURPLE        # gyroscope
GRAV = AMBER         # gravity / the "1 g" reading
FUSED = GREEN        # the fused (combined) estimate
XC, YC, ZC = (255, 110, 110), (110, 230, 140), (110, 160, 255)   # axis colours X, Y, Z
MASS = (150, 166, 206)   # proof mass (silicon)
SPRING = (120, 136, 176)
PHONE = (30, 40, 70)

# ---------------- timing ----------------
BASE = 10.0
def tl(t, dur): return t * BASE / max(dur, 1e-6)
def kin(T, a, d=0.5): return prog(T, a, a + d)

# ---------------- drawing helpers ----------------
def dot(d, x, y, r, col, k=1.0):
    if k > 0.01: d.ellipse([x - r, y - r, x + r, y + r], fill=F(col, k))

def ring(d, x, y, r, col, k=1.0, width=4):
    if k > 0.01 and r > 1: d.ellipse([x - r, y - r, x + r, y + r], outline=F(col, k), width=width)

def lerp(a, b, u): return (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u)

def rot(pts, cx, cy, a):
    """Rotate points (given relative to (cx, cy)) by a radians, counter-clockwise as seen on screen."""
    c, s = math.cos(a), math.sin(a)
    return [(cx + x * c + y * s, cy - x * s + y * c) for x, y in pts]

def rrect_local(w, h, r, steps=5):
    pts = []
    for (cx, cy, a0) in ((w / 2 - r, -h / 2 + r, -90), (w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180)):
        for i in range(steps + 1):
            a = math.radians(a0 + 90 * i / steps)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts

def phone(d, cx, cy, w, h, ang=0.0, k=1.0, glow=None, arrow_up=True):
    """A generic phone (no brand), centred at (cx, cy), rotated by ang (radians, CCW)."""
    if k <= 0.01: return
    body = rot(rrect_local(w, h, w * 0.14), cx, cy, ang)
    d.polygon(body, fill=F(PHONE, k), outline=F(DIM, k))
    d.line(body + [body[0]], fill=F(DIM, k), width=4)
    scr = rot(rrect_local(w * 0.84, h * 0.82, w * 0.06), cx, cy, ang)
    d.polygon(scr, fill=F(mix(BG, glow or BLUE, 0.28), k))
    cam = rot([(0, -h / 2 + h * 0.045)], cx, cy, ang)[0]
    dot(d, cam[0], cam[1], max(3, w * 0.03), DIM, k)
    if arrow_up and w >= 80:
        a, b = rot([(0, h * 0.18), (0, -h * 0.2)], cx, cy, ang)
        S.arrow(d, a, b, mix(BG, TXT, 0.6), max(3, int(w / 40)), k)

def spring(d, a, b, coils=6, amp=16, col=SPRING, k=1.0, width=4):
    if k <= 0.01: return
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    if L < 1: return
    ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
    nx, ny = -uy, ux
    lead = min(14, L * 0.15)
    pts = [a, (a[0] + ux * lead, a[1] + uy * lead)]
    n = coils * 2
    for i in range(1, n):
        s = lead + (L - 2 * lead) * i / n
        o = amp * (1 if i % 2 else -1)
        pts.append((a[0] + ux * s + nx * o, a[1] + uy * s + ny * o))
    pts += [(b[0] - ux * lead, b[1] - uy * lead), b]
    d.line(pts, fill=F(col, k), width=width, joint="curve")

def mass(d, x0, y0, x1, y1, k=1.0, label="mass"):
    if k <= 0.01: return
    d.rounded_rectangle([x0, y0, x1, y1], 8, fill=F(mix(BG, MASS, 0.55), k), outline=F(MASS, k), width=4)
    if label: S.text(d, ((x0 + x1) / 2, (y0 + y1) / 2), label, 28, TXT, "Bold", "mm", k=k)

def readout(d, x, y, rows, k=1.0, w=360, title=None, size=34):
    """A small instrument panel: rows = [(label, value, colour)]."""
    if k <= 0.01: return
    h = 30 + len(rows) * (size + 18) + (44 if title else 0)
    S.box(d, (x, y, x + w, y + h), PANEL, LINE, 14, 3, k)
    yy = y + 22
    if title:
        S.text(d, (x + 24, yy), title, 24, DIM, "Bold", "la", k=k); yy += 44
    for lab, val, col in rows:
        S.text(d, (x + 24, yy), lab, size, col, "Bold", "la", k=k)
        S.text(d, (x + w - 24, yy), val, size, TXT, "Bold", "ra", mono=True, k=k)
        yy += size + 18

def zaxis(d, x, y, r, k=1.0, col=ZC):
    """Z axis pointing out of the screen: the 'arrow tip' symbol, a circle with a dot."""
    ring(d, x, y, r, col, k, 4)
    dot(d, x, y, r * 0.3, col, k)

def plot(d, x0, y0, w, h, fn, u, col, k=1.0, width=5, n=160, lo=-1.0, hi=1.0):
    """Plot fn(s) for s in 0..u (fraction of the time axis) in the box (x0, y0, w, h)."""
    if k <= 0.01 or u <= 0: return None
    pts = []
    m = max(2, int(n * clamp(u)))
    for i in range(m + 1):
        s = clamp(u) * i / m
        v = (fn(s) - lo) / (hi - lo)
        pts.append((x0 + w * s, y0 + h * (1 - clamp(v))))
    d.line(pts, fill=F(col, k), width=width, joint="curve")
    return pts[-1]

def axes_box(d, x0, y0, w, h, k=1.0, xl="time", yl=None):
    if k <= 0.01: return
    d.line([x0, y0, x0, y0 + h, x0 + w, y0 + h], fill=F(LINE, k), width=3)
    S.text(d, (x0 + w, y0 + h + 30), xl, 24, DIM, "Bold", "rm", k=k)
    if yl: S.text(d, (x0 + 10, y0 - 26), yl, 24, DIM, "Bold", "lm", k=k)

def cross(d, x, y, r, col=RED, k=1.0, width=6):
    if k <= 0.01: return
    d.line([x - r, y - r, x + r, y + r], fill=F(col, k), width=width)
    d.line([x - r, y + r, x + r, y - r], fill=F(col, k), width=width)

def tick(d, x, y, r, col=GREEN, k=1.0, width=6):
    if k <= 0.01: return
    d.line([x - r, y, x - r * 0.3, y + r * 0.7, x + r, y - r * 0.7], fill=F(col, k), width=width, joint="curve")

def noise(s, seed=0):
    """Smooth-ish deterministic noise in about -1..1."""
    return (math.sin(s * 91.3 + seed) * 0.5 + math.sin(s * 47.1 + seed * 2.3) * 0.3 + math.sin(s * 173.9 + seed * 0.7) * 0.2)

def comb(d, cx, cy, off, k=1.0, n=4, sp=44, flen=120, fixed_col=DIM, move_col=MASS, show_gaps=False):
    """Interleaved comb capacitor seen from above: a moving finger between two fixed fingers, n times.
    off shifts the moving fingers up/down (pixels)."""
    if k <= 0.01: return
    top = cy - n * sp
    for i in range(n):
        y = top + i * 2 * sp
        # fixed fingers above and below (anchored on the left)
        for yy in (y, y + 2 * sp):
            d.rectangle([cx - flen, yy - 6, cx + 30, yy + 6], fill=F(fixed_col, k))
        # moving finger in between (attached to the mass on the right)
        ym = y + sp + off
        d.rectangle([cx - 30, ym - 6, cx + flen, ym + 6], fill=F(move_col, k))
        if show_gaps and i == n - 1:
            pass
    d.rectangle([cx - flen - 30, top - 20, cx - flen, top + 2 * n * sp + 20], fill=F(fixed_col, k))      # fixed anchor
    d.rectangle([cx + flen, top + sp + off - 30, cx + flen + 30, top + (2 * n - 1) * sp + off + 30], fill=F(move_col, k))

_rng = random.Random(28)

# ======================= chapter 0 =======================
def s_hook(d, t, dur):
    T = tl(t, dur)
    k = kin(T, 0.2)
    # table and a phone lying on it, seen from the side
    d.line([200, 640, 1000, 640], fill=F(LINE, k), width=8)
    for x in (260, 940): d.line([x, 640, x, 800], fill=F(LINE, k), width=8)
    d.rounded_rectangle([430, 606, 770, 636], 10, fill=F(PHONE, k), outline=F(DIM, k), width=3)
    S.text(d, (600, 580), "phone, lying still", 28, DIM, "Bold", "mm", k=k)
    # readout
    kr = kin(T, 1.2)
    readout(d, 1150, 330, [("X", "0.0", XC), ("Y", "0.0", YC), ("Z", "+9.8", ZC)], kr, 420, "ACCELEROMETER (m/s²)", 40)
    ku = kin(T, 2.6)
    S.arrow(d, (600, 560), (600, 330), GRAV, 8, ku)
    S.text(d, (640, 380), "reads 9.8 m/s² upward", 34, GRAV, "Bold", "lm", k=ku)
    S.text(d, (1360, 690), "It isn't moving.", 40, TXT, "Bold", "mm", k=kin(T, 4.0))
    S.text(d, (1360, 750), "It isn't broken.", 40, AMBER, "Bold", "mm", k=kin(T, 5.0))
    S.chrome(d, "", "", "A phone lying still says it's accelerating upward at 9.8 m/s². That reading is how it knows which way is up.", t, dur)

def s_cover(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "", "Accelerometer vs gyroscope", "Two tiny sensors, side by side. Look inside each one, catch each one failing, then see how your phone combines them.", t, dur)
    items = [("1", "Meet the pair", "three axes, two questions", BLUE), ("2", "Inside the accelerometer", "a weight on silicon springs", ACC),
             ("3", "Finding down", "why it feels gravity", GRAV), ("4", "Inside the gyroscope", "a vibrating mass and Coriolis", GYRO),
             ("5", "Head to head", "noise versus drift", RED), ("6", "Teamwork", "sensor fusion and a compass", FUSED)]
    for i, (num, a, b, c) in enumerate(items):
        kk = kin(T, 0.6 + i * 0.6)
        col, row = i % 2, i // 2
        x, y = 200 + col * 800, 270 + row * 150
        S.box(d, (x, y, x + 720, y + 120), PANEL, c, 16, 3, kk)
        dot(d, x + 58, y + 60, 32, c, kk)
        S.text(d, (x + 58, y + 60), num, 34, BG, "Bold", "mm", k=kk)
        S.text(d, (x + 120, y + 42), a, 36, TXT, "Bold", "lm", k=kk)
        S.text(d, (x + 120, y + 85), b, 26, DIM, "Medium", "lm", k=kk)

# ======================= chapter 1: meet the pair =======================
def s_axes(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 1 · MEET THE PAIR", "Three axes", "X runs across the screen, Y runs up it, and Z points out of the glass toward you. The accelerometer measures push along each one.", t, dur)
    cx, cy = 620, 540
    k = kin(T, 0.2)
    phone(d, cx, cy, 250, 470, 0, k, arrow_up=False)
    kx = kin(T, 1.0)
    S.arrow(d, (cx, cy), (cx + 330, cy), XC, 7, kx)
    S.text(d, (cx + 350, cy), "X", 48, XC, "Bold", "lm", k=kx)
    ky = kin(T, 2.0)
    S.arrow(d, (cx, cy), (cx, cy - 330), YC, 7, ky)
    S.text(d, (cx + 30, cy - 330), "Y", 48, YC, "Bold", "lm", k=ky)
    kz = kin(T, 3.0)
    zaxis(d, cx, cy, 26, kz)
    S.text(d, (cx - 50, cy + 10), "Z", 48, ZC, "Bold", "rm", k=kz)
    rows = [("X: across the screen", XC, 1.0), ("Y: up the screen", YC, 2.0), ("Z: out of the glass, toward you", ZC, 3.0)]
    for i, (s, c, st) in enumerate(rows):
        S.text(d, (1080, 380 + i * 80), s, 38, c, "Bold", "lm", k=kin(T, st))
    S.text(d, (1080, 650), "the accelerometer measures", 34, TXT, "Medium", "lm", k=kin(T, 4.4))
    S.text(d, (1080, 700), "push along all three", 34, ACC, "Bold", "lm", k=kin(T, 4.4))
    S.pill(d, (1300, 790), "circle with a dot = arrow pointing at you", 22, DIM, kin(T, 3.4))

def s_pair(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 1 · MEET THE PAIR", "Two different questions", "The accelerometer: which way am I being pushed? The gyroscope: how fast am I turning? Both answer hundreds of times a second.", t, dur)
    for i, (name, q, unit, col) in enumerate((("ACCELEROMETER", "Which way am I pushed?", "metres per second²  (m/s²)", ACC),
                                              ("GYROSCOPE", "How fast am I turning?", "degrees per second  (°/s)", GYRO))):
        kk = kin(T, 0.3 + i * 2.2)
        x0 = 170 + i * 820
        S.box(d, (x0, 260, x0 + 760, 800), PANEL, col, 18, 4, kk)
        S.text(d, (x0 + 380, 315), name, 44, col, "Bold", "mm", k=kk)
        S.text(d, (x0 + 380, 375), q, 36, TXT, "Bold", "mm", k=kk)
        S.text(d, (x0 + 380, 740), unit, 28, DIM, "Bold", "mm", k=kk)
        cx, cy = x0 + 380, 560
        if i == 0:
            off = 120 * math.sin(T * 1.6) * kk
            phone(d, cx + off, cy, 110, 200, 0, kk, arrow_up=False)
            S.arrow(d, (cx + off - 200, cy), (cx + off - 80, cy), ACC, 8, kk)
            S.arrow(d, (cx + off + 80, cy), (cx + off + 200, cy), ACC, 8, kk * 0.4)
        else:
            a = T * 1.4
            phone(d, cx, cy, 110, 200, a, kk, arrow_up=False)
            pts = [(cx + 170 * math.cos(math.radians(th)), cy - 170 * math.sin(math.radians(th))) for th in range(200, 340, 4)]
            d.line(pts, fill=F(GYRO, kk), width=7)
            S.arrow(d, pts[-2], (cx + 170 * math.cos(math.radians(345)), cy - 170 * math.sin(math.radians(345))), GYRO, 7, kk)

# ======================= chapter 2: inside the accelerometer =======================
def s_springmass(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 2 · INSIDE THE ACCELEROMETER", "A weight between two springs", "Speed the box up and the weight lags behind, squashing one spring. More acceleration, more movement.", t, dur)
    k = kin(T, 0.2)
    acc = kin(T, 2.0, 1.0) * (1 - kin(T, 6.5, 1.0))
    shift = 260 * ease(clamp((T - 2.0) / 5.0))
    bx0, bx1, by0, by1 = 300 + shift, 1000 + shift, 380, 640
    S.box(d, (bx0, by0, bx1, by1), PANEL, LINE, 12, 4, k)
    cxm = (bx0 + bx1) / 2 - 90 * acc
    spring(d, (bx0 + 4, 510), (cxm - 80, 510), 6, 22, SPRING, k, 5)
    spring(d, (cxm + 80, 510), (bx1 - 4, 510), 6, 22, SPRING, k, 5)
    mass(d, cxm - 80, 445, cxm + 80, 575, k, "mass")
    # rest mark
    d.line([(bx0 + bx1) / 2, by0 + 10, (bx0 + bx1) / 2, by0 + 50], fill=F(DIM, k), width=3)
    d.line([(bx0 + bx1) / 2, by1 - 50, (bx0 + bx1) / 2, by1 - 10], fill=F(DIM, k), width=3)
    S.arrow(d, (bx1 + 30, 510), (bx1 + 30 + 160 * acc, 510), ACC, 8, acc)
    S.text(d, (bx1 + 40, 450), "accelerate", 30, ACC, "Bold", "lm", k=acc)
    if acc > 0.2:
        S.text(d, (cxm, 680), "the weight lags behind", 32, AMBER, "Bold", "mm", k=acc)
    S.text(d, (W // 2, 790), "how far it moves tells you how hard you accelerated", 34, TXT, "Bold", "mm", k=kin(T, 5.5))

def s_mems(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 2 · INSIDE THE ACCELEROMETER", "Carved out of silicon", "In the chip, the weight is a slab of silicon on thin silicon beams that act as springs: a MEMS device.", t, dur)
    k = kin(T, 0.2)
    off = 26 * math.sin(T * 2.2) * kin(T, 3.0)
    x0, y0, x1, y1 = 260, 300, 1000, 800
    d.rectangle([x0, y0, x1, y1], outline=F(LINE, k), width=3)
    S.text(d, (x0, y0 - 24), "top view (simplified)", 24, DIM, "Bold", "lm", k=k)
    # anchors
    for ax, ay in ((340, 380), (920, 380), (340, 720), (920, 720)):
        d.rectangle([ax - 26, ay - 26, ax + 26, ay + 26], fill=F(DIM, k))
    # mass (moves in x)
    mx0, mx1, my0, my1 = 470 + off, 790 + off, 430, 670
    # folded beams from anchors to mass corners
    kb = kin(T, 1.0)
    for (ax, ay), (cx2, cy2) in (((340, 380), (mx0, my0 + 20)), ((340, 720), (mx0, my1 - 20)), ((920, 380), (mx1, my0 + 20)), ((920, 720), (mx1, my1 - 20))):
        midy = ay + (cy2 - ay) * 0.5
        d.line([(ax, ay), (ax, midy), (cx2, midy), (cx2, cy2)], fill=F(SPRING, kb), width=5)
    d.rectangle([mx0, my0, mx1, my1], fill=F(mix(BG, MASS, 0.5), k), outline=F(MASS, k), width=4)
    # etch holes in the mass
    for i in range(5):
        for j in range(4):
            hx, hy = mx0 + 40 + i * 60, my0 + 40 + j * 55
            d.rectangle([hx - 8, hy - 8, hx + 8, hy + 8], fill=F(BG, k))
    S.text(d, ((mx0 + mx1) / 2, my1 + 40), "moving silicon slab", 26, MASS, "Bold", "mm", k=k)
    S.text(d, (1080, 380), "beams act as springs", 36, SPRING, "Bold", "lm", k=kb)
    S.text(d, (1080, 450), "the slab is the weight", 36, MASS, "Bold", "lm", k=kin(T, 2.0))
    S.text(d, (1080, 560), "M E M S:", 38, ACC, "Bold", "lm", k=kin(T, 3.4))
    S.text(d, (1080, 615), "micro-electro-mechanical system", 34, TXT, "Bold", "lm", k=kin(T, 3.4))
    S.text(d, (1080, 710), "parts far thinner than a human hair", 32, AMBER, "Bold", "lm", k=kin(T, 5.0))
    S.pill(d, (1340, 790), "not to scale", 22, DIM, kin(T, 5.6))

def s_comb(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 2 · INSIDE THE ACCELEROMETER", "Fingers that form capacitors", "Moving fingers sit between fixed ones. When the slab shifts, one gap shrinks and the other grows; the chip measures the difference.", t, dur)
    k = kin(T, 0.2)
    off = 18 * math.sin((T - 2.0) * 1.4) * kin(T, 2.0)
    cx, cy = 620, 560
    n, sp = 3, 46
    comb(d, cx, cy, off, k, n, sp, 150)
    S.text(d, (cx - 190, cy - n * sp - 50), "fixed", 28, DIM, "Bold", "mm", k=k)
    S.text(d, (cx + 200, cy - n * sp - 50), "moves with the slab", 28, MASS, "Bold", "mm", k=k)
    # gap labels on the last pair
    kg = kin(T, 1.4)
    top = cy - n * sp
    yf1, yf2, ym = top + 2 * (n - 1) * sp, top + 2 * n * sp, top + (2 * n - 1) * sp + off
    gx = cx + 60
    d.line([gx, yf1 + 6, gx, ym - 6], fill=F(AMBER, kg), width=4)
    d.line([gx + 24, ym + 6, gx + 24, yf2 - 6], fill=F(CYAN, kg), width=4)
    S.text(d, (1080, 360), "each finger pair is a capacitor", 36, TXT, "Bold", "lm", k=kg)
    g1, g2 = sp - off, sp + off
    c1, c2 = 1.0 / max(g1, 1) * sp, 1.0 / max(g2, 1) * sp
    kc = kin(T, 2.6)
    S.text(d, (1080, 450), "smaller gap → more capacitance", 32, AMBER, "Bold", "lm", k=kc)
    for i, (lab, c, col) in enumerate((("C₁", c1, AMBER), ("C₂", c2, CYAN))):
        y = 540 + i * 70
        S.text(d, (1080, y), lab, 34, col, "Bold", "lm", k=kc)
        d.rectangle([1150, y - 18, 1150 + 260 * c, y + 18], fill=F(mix(BG, col, 0.8), kc))
    S.text(d, (1080, 720), "C₁ − C₂  →  how far it moved", 34, ACC, "Bold", "lm", k=kin(T, 4.6))

def s_three(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 2 · INSIDE THE ACCELEROMETER", "Three directions, one tiny chip", "One structure per direction: X, Y and Z, in a package a few millimetres across, read hundreds of times a second.", t, dur)
    k = kin(T, 0.2)
    S.chip(d, 220, 340, 620, 360, "", None, ACC, k)
    for i, (lab, col) in enumerate((("X", XC), ("Y", YC), ("Z", ZC))):
        kk = kin(T, 0.8 + i * 0.7)
        x = 260 + i * 195
        S.box(d, (x, 380, x + 170, 660), mix(BG, col, 0.12), col, 10, 3, kk)
        jig = 8 * math.sin(T * 3 + i * 2) * kin(T, 3.0)
        if i == 0: d.rectangle([x + 50 + jig, 470, x + 120 + jig, 570], fill=F(mix(BG, MASS, 0.6), kk))
        elif i == 1: d.rectangle([x + 50, 470 + jig, x + 120, 570 + jig], fill=F(mix(BG, MASS, 0.6), kk))
        else:
            s = 1 + 0.08 * math.sin(T * 3 + 4) * kin(T, 3.0)
            d.rectangle([x + 85 - 35 * s, 520 - 50 * s, x + 85 + 35 * s, 520 + 50 * s], fill=F(mix(BG, MASS, 0.6), kk))
        S.text(d, (x + 85, 620), lab, 40, col, "Bold", "mm", k=kk)
    S.pill(d, (530, 760), "package: a few mm across", 24, DIM, kin(T, 2.6))
    # live numbers
    kr = kin(T, 3.4)
    vals = [0.1 * noise(T * 0.08, 1), 0.1 * noise(T * 0.08, 2), 9.8 + 0.04 * noise(T * 0.08, 3)]
    readout(d, 1050, 330, [("X", f"{vals[0]:+.1f}", XC), ("Y", f"{vals[1]:+.1f}", YC), ("Z", f"{vals[2]:+.1f}", ZC)], kr, 440, "OUTPUT (m/s², example)", 40)
    S.text(d, (1270, 700), "three numbers,", 34, TXT, "Bold", "mm", k=kin(T, 4.4))
    S.text(d, (1270, 750), "hundreds of times a second", 34, ACC, "Bold", "mm", k=kin(T, 4.4))

# ======================= chapter 3: finding down =======================
def s_gravity(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 3 · FINDING DOWN", "Gravity looks like accelerating up", "Standing still, gravity pulls the weight down and squashes the lower spring, exactly as accelerating upward at 1 g would.", t, dur)
    k = kin(T, 0.2)
    sag = 70 * kin(T, 1.0, 1.5)
    for i, (title, x0, up) in enumerate((("on a table", 200, False), ("in deep space, accelerating up at 1 g", 1240, True))):
        kk = kin(T, 0.2 + i * 3.0)
        bx0, bx1, by0, by1 = x0, x0 + 320, 300, 760
        S.box(d, (bx0, by0, bx1, by1), PANEL, LINE, 12, 4, kk)
        cy = (by0 + by1) / 2 + (sag if i == 0 else 70 * kin(T, 3.6, 1.5))
        cx = (bx0 + bx1) / 2
        spring(d, (cx, by0 + 4), (cx, cy - 60), 6, 22, SPRING, kk, 5)
        spring(d, (cx, cy + 60), (cx, by1 - 4), 4, 22, SPRING, kk, 5)
        mass(d, cx - 70, cy - 60, cx + 70, cy + 60, kk, "")
        S.text(d, (cx, by1 + 40), title, 28, TXT, "Bold", "mm", k=kk)
        if i == 0:
            d.line([bx0 - 60, by1 + 4, bx1 + 60, by1 + 4], fill=F(LINE, kk), width=6)
            S.arrow(d, (bx1 + 60, 420), (bx1 + 60, 600), GRAV, 7, kin(T, 0.8))
            S.text(d, (bx1 + 80, 510), "gravity", 28, GRAV, "Bold", "lm", k=kin(T, 0.8))
        else:
            S.arrow(d, (bx1 + 60, 640), (bx1 + 60, 400), ACC, 7, kin(T, 3.4))
            S.text(d, (bx1 + 80, 520), "rocket push", 28, ACC, "Bold", "lm", k=kin(T, 3.4))
    S.text(d, (880, 400), "=", 90, AMBER, "Bold", "mm", k=kin(T, 5.2))
    S.text(d, (880, 500), "same squash,", 30, AMBER, "Bold", "mm", k=kin(T, 5.6))
    S.text(d, (880, 545), "same reading", 30, AMBER, "Bold", "mm", k=kin(T, 5.6))
    S.text(d, (880, 620), "+1 g", 44, GRAV, "Bold", "mm", mono=True, k=kin(T, 6.2))

def s_freefall(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 3 · FINDING DOWN", "Drop it, and the reading vanishes", "In free fall the box and weight fall together, the springs relax, and the reading drops to almost zero.", t, dur)
    k = kin(T, 0.2)
    fall = clamp((T - 1.5) / 3.0)
    by = 300 + 300 * fall ** 2
    landed = T > 4.5
    bx0, bx1 = 300, 520
    S.box(d, (bx0, by, bx1, by + 200), PANEL, LINE, 10, 3, k)
    cx = (bx0 + bx1) / 2
    sag = 40 if (T < 1.5 or landed) else 0
    cy = by + 100 + sag
    spring(d, (cx, by + 4), (cx, cy - 34), 4, 16, SPRING, k, 4)
    spring(d, (cx, cy + 34), (cx, by + 196), 3, 16, SPRING, k, 4)
    mass(d, cx - 44, cy - 34, cx + 44, cy + 34, k, "")
    d.line([200, 806, 640, 806], fill=F(LINE, k), width=6)
    if 1.5 < T < 4.5: S.text(d, (cx + 150, by + 100), "falling", 30, AMBER, "Bold", "lm", k=1.0)
    # graph of the reading
    kg = kin(T, 0.6)
    gx, gy, gw, gh = 820, 300, 900, 380
    axes_box(d, gx, gy, gw, gh, kg, "time", "reading (g)")
    def fn(s):
        tt = s * 10
        if tt < 1.5: return 1.0
        if tt < 4.5: return 0.04 * noise(s, 5)
        if tt < 4.9: return 1.0 + 2.2 * math.sin((tt - 4.5) / 0.4 * math.pi)
        return 1.0
    plot(d, gx, gy, gw, gh, fn, clamp(T / 10), ACC, kg, 5, 300, -0.2, 3.3)
    for v, lab in ((1.0, "1 g"), (0.0, "0")):
        yy = gy + gh * (1 - (v + 0.2) / 3.5)
        S.text(d, (gx - 14, yy), lab, 24, DIM, "Bold", "rm", k=kg)
    S.pill(d, (gx + 560, gy + 40), "illustration", 22, DIM, kg)
    S.text(d, (gx, 760), "laptops with spinning hard drives used this to park the heads before impact", 26, TXT, "Medium", "lm", k=kin(T, 6.0))

def s_tilt(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 3 · FINDING DOWN", "Tilt splits gravity between the axes", "Upright, gravity lands on Y. Sideways, on X. In between, it splits, and the ratio gives the angle.", t, dur)
    k = kin(T, 0.2)
    ang = math.radians(90) * (0.5 - 0.5 * math.cos(clamp((T - 1.0) / 7.0) * 2 * math.pi * 0.75))
    cx, cy = 560, 540
    phone(d, cx, cy, 200, 380, ang, k, arrow_up=False)
    # phone axes
    ex = rot([(240, 0)], cx, cy, ang)[0]
    ey = rot([(0, -240)], cx, cy, ang)[0]
    S.arrow(d, (cx, cy), ex, XC, 5, k); S.text(d, (ex[0] + 20 * math.cos(ang), ex[1] - 20 * math.sin(ang)), "X", 36, XC, "Bold", "mm", k=k)
    S.arrow(d, (cx, cy), ey, YC, 5, k); S.text(d, (ey[0] - 26 * math.sin(ang), ey[1] - 26 * math.cos(ang)), "Y", 36, YC, "Bold", "mm", k=k)
    # gravity reading: points UP in the world (that's what the sensor reports)
    kg = kin(T, 0.6)
    S.arrow(d, (cx + 330, 700), (cx + 330, 420), GRAV, 8, kg)
    S.text(d, (cx + 330, 380), "1 g reading", 28, GRAV, "Bold", "mm", k=kg)
    gx, gy = math.sin(ang), math.cos(ang)     # components on X and Y
    kb = kin(T, 1.0)
    bx = 1150
    for i, (lab, v, col) in enumerate((("X", gx, XC), ("Y", gy, YC))):
        y = 360 + i * 110
        S.text(d, (bx, y), lab, 40, col, "Bold", "lm", k=kb)
        d.rectangle([bx + 60, y - 22, bx + 60 + 380, y + 22], outline=F(LINE, kb), width=2)
        d.rectangle([bx + 60, y - 22, bx + 60 + 380 * v, y + 22], fill=F(mix(BG, col, 0.8), kb))
        S.text(d, (bx + 460, y), f"{9.8 * v:4.1f}", 34, TXT, "Bold", "lm", mono=True, k=kb)
    ka = kin(T, 3.0)
    S.text(d, (bx, 620), "tilt = arctan( X ÷ Y )", 38, AMBER, "Bold", "lm", k=ka)
    S.text(d, (bx, 690), f"= {math.degrees(ang):4.0f}°", 44, TXT, "Bold", "lm", mono=True, k=ka)

def s_rotate(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 3 · FINDING DOWN", "How your screen knows to rotate", "Turn far enough and the screen flips; a margin stops flicker near 45°. Lying flat, gravity is all on Z, so it stays put.", t, dur)
    k = kin(T, 0.2)
    cx, cy, R = 520, 560, 250
    # dial: 0° (portrait) at the top, 90° (landscape) to the right
    for a0, a1, col, lab in ((0, 55, YC, "portrait"), (35, 90, XC, "landscape")):
        pts = [(cx + R * math.sin(math.radians(a)), cy - R * math.cos(math.radians(a))) for a in range(a0, a1 + 1, 2)]
        off = 0 if lab == "portrait" else 26
        pts = [(cx + (R + off) * math.sin(math.radians(a)), cy - (R + off) * math.cos(math.radians(a))) for a in range(a0, a1 + 1, 2)]
        d.line(pts, fill=F(col, k), width=14)
    S.text(d, (cx - 20, cy - R - 40), "portrait", 28, YC, "Bold", "rm", k=k)
    S.text(d, (cx + R + 50, cy + 30), "landscape", 28, XC, "Bold", "lm", k=k)
    kh = kin(T, 1.4)
    S.text(d, (cx + 240, cy - 250), "overlap = margin", 26, AMBER, "Bold", "lm", k=kh)
    # needle sweeping, state with hysteresis
    sweep = 0.5 - 0.5 * math.cos(clamp((T - 1.0) / 5.0) * 2 * math.pi)
    a = 85 * sweep
    rising = (T - 1.0) / 5.0 < 0.5
    global _rot_state
    state = "landscape" if (a > 55 or (not rising and a > 35)) else "portrait"
    if T < 1.0 or T > 6.0: state = "portrait"
    nx, ny = cx + (R - 30) * math.sin(math.radians(a)), cy - (R - 30) * math.cos(math.radians(a))
    if T < 6.4:
        d.line([cx, cy, nx, ny], fill=F(TXT, k), width=6); dot(d, cx, cy, 12, TXT, k)
        S.text(d, (cx, cy + 70), f"tilt {a:3.0f}°", 32, TXT, "Bold", "mm", mono=True, k=k)
    # the phone and its screen
    px, py = 1250, 520
    kp = kin(T, 0.6) * (1 - kin(T, 6.2, 0.4))
    land = state == "landscape"
    if kp > 0.01:
        phone(d, px, py, 190, 340, math.radians(-a), kp, arrow_up=False)
        S.text(d, (px, py + 280), "screen: " + state, 34, XC if land else YC, "Bold", "mm", k=kp)
    kf = kin(T, 6.6)
    if kf > 0:
        # flat phone, seen from the side, on a table
        d.line([1000, 600, 1500, 600], fill=F(LINE, kf), width=6)
        d.rounded_rectangle([1130, 570, 1370, 596], 8, fill=F(PHONE, kf), outline=F(DIM, kf), width=3)
        S.arrow(d, (1250, 560), (1250, 380), ZC, 7, kf)
        S.text(d, (1280, 420), "all on Z", 32, ZC, "Bold", "lm", k=kf)
        S.text(d, (1250, 680), "neither X nor Y wins:", 32, TXT, "Bold", "mm", k=kin(T, 7.4))
        S.text(d, (1250, 730), "screen stays as it was", 32, AMBER, "Bold", "mm", k=kin(T, 7.4))

# ======================= chapter 4: inside the gyroscope =======================
def s_gyroold(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 4 · INSIDE THE GYROSCOPE", "No spinning wheel inside", "A classic gyroscope is a spinning wheel. Your phone's is a tiny vibrating mass, and it relies on the Coriolis effect.", t, dur)
    k = kin(T, 0.2)
    cx, cy = 520, 540
    # classic gyroscope: ring frame + spinning wheel (seen at an angle)
    ring(d, cx, cy, 190, DIM, k, 5)
    d.ellipse([cx - 160, cy - 50, cx + 160, cy + 50], outline=F(GYRO, k), width=8)
    for i in range(8):
        a = i * math.pi / 4 + T * 3
        d.line([cx, cy, cx + 150 * math.cos(a), cy + 45 * math.sin(a)], fill=F(mix(BG, GYRO, 0.6), k), width=3)
    d.line([cx, cy - 230, cx, cy + 230], fill=F(TXT, k), width=6)
    S.text(d, (cx, cy + 280), "classic spinning gyroscope", 30, TXT, "Bold", "mm", k=k)
    kx = kin(T, 2.4)
    cross(d, cx + 220, cy - 220, 30, RED, kx, 8)
    S.text(d, (cx + 270, cy - 220), "not in your phone", 30, RED, "Bold", "lm", k=kx)
    # MEMS version: vibrating mass
    km = kin(T, 3.6)
    mx, my = 1350, 540
    off = 60 * math.sin(T * 9) * km
    spring(d, (mx - 260, my), (mx - 70 + off, my), 5, 18, SPRING, km, 4)
    spring(d, (mx + 70 + off, my), (mx + 260, my), 5, 18, SPRING, km, 4)
    for x in (mx - 270, mx + 270): d.rectangle([x - 12, my - 60, x + 12, my + 60], fill=F(DIM, km))
    mass(d, mx - 70 + off, my - 60, mx + 70 + off, my + 60, km, "")
    S.arrow(d, (mx - 90, my - 110), (mx - 150, my - 110), AMBER, 5, km); S.arrow(d, (mx + 90, my - 110), (mx + 150, my - 110), AMBER, 5, km)
    S.text(d, (mx, my + 140), "a tiny vibrating mass", 30, GYRO, "Bold", "mm", k=km)
    S.text(d, (mx, my + 190), "+ the Coriolis effect", 30, AMBER, "Bold", "mm", k=kin(T, 5.0))

def s_coriolis(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 4 · INSIDE THE GYROSCOPE", "The Coriolis effect", "Roll a ball straight out on a spinning roundabout. To someone riding along, it seems to curve sideways.", t, dur)
    k = kin(T, 0.2)
    cx, cy, R = 560, 560, 270
    spin = T * 0.5
    d.ellipse([cx - R, cy - R, cx + R, cy + R], fill=F(PANEL, k), outline=F(LINE, k), width=4)
    for i in range(6):
        a = spin + i * math.pi / 3
        d.line([cx, cy, cx + R * math.cos(a), cy - R * math.sin(a)], fill=F(LINE, k), width=2)
    # rotation arrow (counter-clockwise)
    pts = [(cx + (R + 40) * math.cos(math.radians(th)), cy - (R + 40) * math.sin(math.radians(th))) for th in range(20, 80, 3)]
    d.line(pts, fill=F(GYRO, k), width=6)
    S.arrow(d, pts[-2], (cx + (R + 40) * math.cos(math.radians(84)), cy - (R + 40) * math.sin(math.radians(84))), GYRO, 6, k)
    S.text(d, (cx + 250, cy - 300), "spinning", 28, GYRO, "Bold", "lm", k=k)
    # path as seen by a rider (rotating frame): roundabout spins CCW, so the ball curves clockwise (to its right)
    kb = kin(T, 1.2)
    u = clamp((T - 1.6) / 4.0)
    if kb > 0:
        path = []
        for i in range(61):
            s = i / 60 * u
            r = R * 0.95 * s
            th = math.pi / 2 - 1.1 * s
            path.append((cx + r * math.cos(th), cy - r * math.sin(th)))
        if len(path) > 1: d.line(path, fill=F(AMBER, kb), width=6)
        bx, by = path[-1]
        dot(d, bx, by, 18, AMBER, kb)
        d.line([cx, cy, cx, cy - R * 0.95], fill=F(DIM, kb * 0.6), width=3)
        S.text(d, (cx - 20, cy - R * 0.6), "aimed straight", 24, DIM, "Bold", "rm", k=kb)
    S.text(d, (1040, 380), "to a rider, the ball", 36, TXT, "Bold", "lm", k=kin(T, 3.6))
    S.text(d, (1040, 430), "curves sideways", 36, AMBER, "Bold", "lm", k=kin(T, 3.6))
    S.text(d, (1040, 540), "faster spin → bigger push", 34, GYRO, "Bold", "lm", k=kin(T, 5.0))
    S.text(d, (1040, 600), "faster ball → bigger push", 34, AMBER, "Bold", "lm", k=kin(T, 5.8))
    S.pill(d, (1300, 720), "path as seen by someone riding along", 22, DIM, kin(T, 4.4))

def s_vibrate(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 4 · INSIDE THE GYROSCOPE", "Vibrate, then feel the sideways push", "The mass is driven back and forth. Rotate the phone and Coriolis pushes it sideways, in step. Faster rotation, bigger wobble.", t, dur)
    k = kin(T, 0.2)
    rate = kin(T, 4.0, 1.5)       # rotation turned on
    cx, cy = 600, 540
    S.box(d, (cx - 340, cy - 230, cx + 340, cy + 230), PANEL, LINE, 12, 3, k)
    ph = T * 7.0
    x = 180 * math.sin(ph)
    y = -110 * rate * math.cos(ph)
    # trace of the path
    trail = [(cx + 180 * math.sin(ph - i * 0.05), cy - 110 * rate * math.cos(ph - i * 0.05)) for i in range(0, 120)]
    d.line(trail, fill=F(mix(BG, AMBER, 0.5), k), width=3)
    mass(d, cx + x - 50, cy + y - 50, cx + x + 50, cy + y + 50, k, "")
    S.text(d, (cx, cy + 270), "drive: back and forth", 28, TXT, "Bold", "mm", k=k)
    if rate > 0.05:
        S.text(d, (cx + 360, cy - 140), "sideways", 28, AMBER, "Bold", "lm", k=rate)
        S.text(d, (cx + 360, cy - 105), "(Coriolis)", 28, AMBER, "Bold", "lm", k=rate)
    S.text(d, (1080, 300), "phone still:", 34, DIM, "Bold", "lm", k=kin(T, 1.0))
    S.text(d, (1300, 300), "straight line", 34, TXT, "Bold", "lm", k=kin(T, 1.0))
    S.text(d, (1080, 360), "phone turning:", 34, GYRO, "Bold", "lm", k=kin(T, 4.0))
    S.text(d, (1340, 360), "sideways wobble", 34, AMBER, "Bold", "lm", k=kin(T, 4.0))
    S.pill(d, (1350, 470), "driven thousands of times a second", 22, DIM, kin(T, 2.0))
    S.text(d, (1080, 600), "faster rotation", 34, TXT, "Bold", "lm", k=kin(T, 6.6))
    S.text(d, (1080, 650), "→ bigger sideways wobble", 34, GYRO, "Bold", "lm", k=kin(T, 6.6))

def s_sense(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 4 · INSIDE THE GYROSCOPE", "Rate, not angle", "Comb fingers sense the sideways motion, and the chip turns it into degrees per second, around X, Y and Z.", t, dur)
    k = kin(T, 0.2)
    # mini comb on the side of the mass
    off = 14 * math.sin(T * 6) * kin(T, 1.0)
    comb(d, 420, 540, off, k, 3, 40, 120)
    S.text(d, (420, 330), "sense fingers", 28, MASS, "Bold", "mm", k=k)
    S.arrow(d, (640, 540), (780, 540), DIM, 5, kin(T, 1.6))
    # gauge
    kg = kin(T, 1.8)
    gx, gy, R = 1020, 600, 190
    pts = [(gx + R * math.cos(math.radians(a)), gy - R * math.sin(math.radians(a))) for a in range(0, 181, 3)]
    d.line(pts, fill=F(LINE, kg), width=8)
    val = 45 * kin(T, 2.4, 2.0)
    na = math.radians(180 - (val + 90))
    d.line([gx, gy, gx + (R - 20) * math.cos(na), gy - (R - 20) * math.sin(na)], fill=F(GYRO, kg), width=7)
    dot(d, gx, gy, 12, GYRO, kg)
    S.text(d, (gx, gy + 50), f"{val:+.0f} °/s", 40, TXT, "Bold", "mm", mono=True, k=kg)
    S.text(d, (gx, gy - R - 40), "rotation rate", 28, GYRO, "Bold", "mm", k=kg)
    kr = kin(T, 4.4)
    S.text(d, (1300, 420), "three structures:", 32, TXT, "Bold", "lm", k=kr)
    S.text(d, (1300, 470), "around X, Y and Z", 32, TXT, "Bold", "lm", k=kr)
    S.text(d, (1300, 580), "how fast you're turning", 32, GREEN, "Bold", "lm", k=kin(T, 5.6))
    S.text(d, (1300, 640), "not which way you face", 32, RED, "Bold", "lm", k=kin(T, 6.4))
    tick(d, 1270, 582, 14, GREEN, kin(T, 5.6)); cross(d, 1270, 642, 12, RED, kin(T, 6.4), 5)

# ======================= chapter 5: head to head =======================
def s_shake(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 5 · HEAD TO HEAD", "Accelerometer weakness 1: it's fooled by motion", "It can't tell gravity from any other push. Brake, accelerate or shake, and the tilt estimate jumps around.", t, dur)
    k = kin(T, 0.2)
    gx, gy, gw, gh = 220, 300, 1100, 420
    axes_box(d, gx, gy, gw, gh, k, "time", "tilt angle")
    def truth(s): return 0.3
    def accel(s):
        bump = math.exp(-((s - 0.35) / 0.04) ** 2) * 0.45 + math.exp(-((s - 0.7) / 0.08) ** 2) * (-0.35)
        return 0.3 + 0.08 * noise(s, 2) + bump + (0.18 * noise(s * 3, 7) if 0.55 < s < 0.85 else 0)
    u = clamp((T - 0.6) / 7.0)
    plot(d, gx, gy, gw, gh, truth, u, DIM, k, 4, 50, -0.5, 1.0)
    plot(d, gx, gy, gw, gh, accel, u, ACC, k, 4, 400, -0.5, 1.0)
    for s, lab in ((0.35, "brake"), (0.7, "shake")):
        if u > s: S.text(d, (gx + gw * s, gy + 24), lab, 26, AMBER, "Bold", "mm", k=1.0)
    S.text(d, (1360, 380), "true tilt", 30, DIM, "Bold", "lm", k=k)
    S.text(d, (1360, 430), "accelerometer", 30, ACC, "Bold", "lm", k=k)
    S.pill(d, (1500, 520), "illustration", 22, DIM, k)
    S.text(d, (1360, 640), "noisy in the short run", 32, RED, "Bold", "lm", k=kin(T, 6.0))

def s_yaw(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 5 · HEAD TO HEAD", "Accelerometer weakness 2: blind to heading", "Turn a flat phone like a dial: gravity still points through the glass, so the accelerometer sees nothing. The gyroscope sees it all.", t, dur)
    k = kin(T, 0.2)
    cx, cy = 520, 560
    turning = kin(T, 1.0) * (1 - kin(T, 7.5))
    ang = 0.9 * math.sin(clamp((T - 1.0) / 6.5) * math.pi * 1.5)
    S.text(d, (cx, 290), "phone flat on a table (seen from above)", 28, DIM, "Bold", "mm", k=k)
    ring(d, cx, cy, 250, LINE, k, 2)
    phone(d, cx, cy, 200, 360, ang, k, arrow_up=True)
    zaxis(d, cx + 160, cy + 190, 20, k, GRAV)
    S.text(d, (cx + 190, cy + 190), "gravity, through the glass", 24, GRAV, "Bold", "lm", k=k)
    rate = 0.9 * math.cos(clamp((T - 1.0) / 6.5) * math.pi * 1.5) * math.pi * 1.5 / 6.5 * 10 / dur * 57.3 * (1 if 1.0 < T < 7.5 else 0)
    if abs(rate) < 0.5: rate = 0.0
    readout(d, 1060, 330, [("X", "0.0", XC), ("Y", "0.0", YC), ("Z", "+9.8", ZC)], kin(T, 1.6), 380, "ACCELEROMETER", 34)
    readout(d, 1480, 330, [("Z", f"{rate:+4.0f}", GYRO)], kin(T, 3.0), 300, "GYRO (°/s)", 34)
    S.text(d, (1250, 650), "no change", 34, RED, "Bold", "mm", k=kin(T, 2.4))
    S.text(d, (1630, 520), "sees the turn", 32, GREEN, "Bold", "mm", k=kin(T, 3.6))

def s_integrate(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 5 · HEAD TO HEAD", "From rate to angle: add it up", "The gyro gives degrees per second. To get an angle, the phone adds rate × time, over and over: integration.", t, dur)
    k = kin(T, 0.2)
    gx, gy, gw, gh = 200, 330, 640, 300
    axes_box(d, gx, gy, gw, gh, k, "time: 0 to 1 s", "rate (°/s)")
    n = 10
    u = clamp((T - 1.0) / 5.0)
    for i in range(n):
        s = (i + 0.5) / n
        if s > u: break
        v = 90 if i < 10 else 0
        bh = gh * v / 120
        d.rectangle([gx + gw * i / n + 3, gy + gh - bh, gx + gw * (i + 1) / n - 3, gy + gh], fill=F(mix(BG, GYRO, 0.7), k))
    S.text(d, (gx - 14, gy + gh - gh * 90 / 120), "90", 24, DIM, "Bold", "rm", k=k)
    # running total
    ax, ay, aw, ah = 1060, 330, 640, 300
    ka = kin(T, 1.0)
    axes_box(d, ax, ay, aw, ah, ka, "time: 0 to 1 s", "angle (°)")
    plot(d, ax, ay, aw, ah, lambda s: 90 * s, u, AMBER, ka, 6, 60, 0, 120)
    S.text(d, (ax - 14, ay + ah - ah * 90 / 120), "90", 24, DIM, "Bold", "rm", k=ka)
    S.text(d, (W // 2, 720), "90 °/s  ×  1 s  =  90°", 44, TXT, "Bold", "mm", mono=True, k=kin(T, 6.0))
    S.text(d, (W // 2, 790), "angle = sum of (rate × time step)", 30, AMBER, "Bold", "mm", k=kin(T, 7.0))
    S.arrow(d, (880, 480), (1020, 480), DIM, 5, kin(T, 1.0))
    S.text(d, (950, 440), "add up", 26, DIM, "Bold", "mm", k=kin(T, 1.0))

def s_drift(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 5 · HEAD TO HEAD", "Gyroscope weakness: drift", "A tiny bias adds up. 0.01 °/s for an hour is 36° of error, while the phone sits perfectly still.", t, dur)
    k = kin(T, 0.2)
    gx, gy, gw, gh = 220, 300, 1100, 420
    axes_box(d, gx, gy, gw, gh, k, "time: 1 hour", "angle (°)")
    u = clamp((T - 0.6) / 6.0)
    plot(d, gx, gy, gw, gh, lambda s: 0, u, DIM, k, 4, 50, -5, 45)
    plot(d, gx, gy, gw, gh, lambda s: 36 * s + 0.6 * noise(s, 4), u, GYRO, k, 5, 300, -5, 45)
    for v in (0, 36):
        S.text(d, (gx - 14, gy + gh * (1 - (v + 5) / 50)), f"{v}°", 24, DIM, "Bold", "rm", k=k)
    S.text(d, (1360, 360), "true angle: 0° (phone still)", 28, DIM, "Bold", "lm", k=k)
    S.text(d, (1360, 410), "gyroscope estimate", 28, GYRO, "Bold", "lm", k=k)
    S.pill(d, (1520, 500), "example bias: 0.01 °/s", 22, DIM, kin(T, 1.4))
    S.text(d, (1360, 600), "0.01 × 3,600 s = 36°", 32, AMBER, "Bold", "lm", mono=True, k=kin(T, 5.0))
    S.text(d, (1360, 680), "great short-term,", 32, GREEN, "Bold", "lm", k=kin(T, 6.4))
    S.text(d, (1360, 730), "wrong long-term", 32, RED, "Bold", "lm", k=kin(T, 6.4))

def s_score(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 5 · HEAD TO HEAD", "The scorecard", "Each sensor is strong exactly where the other is weak.", t, dur)
    k = kin(T, 0.2)
    x0, cw = 260, [520, 520, 520]
    S.text(d, (x0 + 520 + 260, 300), "ACCELEROMETER", 34, ACC, "Bold", "mm", k=k)
    S.text(d, (x0 + 1040 + 260, 300), "GYROSCOPE", 34, GYRO, "Bold", "mm", k=k)
    rows = [("measures", ("push, incl. gravity", None), ("turning rate", None)),
            ("short run", ("noisy, fooled by motion", False), ("smooth and fast", True)),
            ("long run", ("never drifts", True), ("drifts", False)),
            ("heading", ("blind to it", False), ("sees turns, but drifts", None))]
    for i, (lab, a, b) in enumerate(rows):
        kk = kin(T, 0.8 + i * 1.1)
        y = 380 + i * 105
        S.box(d, (x0 - 20, y - 40, x0 + 1560, y + 40), PANEL, LINE, 10, 2, kk)
        S.text(d, (x0 + 10, y), lab, 32, DIM, "Bold", "lm", k=kk)
        for j, (txt, good) in enumerate((a, b)):
            cx = x0 + 520 + j * 520 + 260
            col = TXT if good is None else (GREEN if good else RED)
            S.text(d, (cx, y), txt, 30, col, "Bold", "mm", k=kk)

# ======================= chapter 6: teamwork =======================
def s_fusion(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 6 · TEAMWORK", "Sensor fusion: a complementary filter", "Trust the gyro for quick changes, then nudge a little toward the accelerometer's tilt. Smooth, and no drift.", t, dur)
    k = kin(T, 0.2)
    S.text(d, (W // 2, 290), "angle = 0.98 × (angle + gyro rate × Δt)  +  0.02 × accelerometer tilt", 32, TXT, "Bold", "mm", mono=True, k=k)
    S.pill(d, (W // 2, 345), "example weights", 22, DIM, k)
    gx, gy, gw, gh = 220, 400, 1100, 360
    kg = kin(T, 1.0)
    axes_box(d, gx, gy, gw, gh, kg, "time", "tilt")
    def truth(s): return 0.25 + 0.35 * clamp((s - 0.3) / 0.15) - 0.2 * clamp((s - 0.7) / 0.1)
    def accel(s): return truth(s) + 0.12 * noise(s, 3) + 0.08 * noise(s * 2.3, 9)
    def gyro(s): return truth(s) + 0.45 * s
    def fused(s): return truth(s) + 0.015 * noise(s, 6)
    u = clamp((T - 1.0) / 6.0)
    plot(d, gx, gy, gw, gh, accel, u, ACC, kg * 0.7, 3, 400, -0.1, 1.2)
    plot(d, gx, gy, gw, gh, gyro, u, GYRO, kg, 4, 200, -0.1, 1.2)
    plot(d, gx, gy, gw, gh, fused, u, FUSED, kin(T, 3.0), 7, 200, -0.1, 1.2)
    for i, (lab, col, st) in enumerate((("accelerometer alone: noisy", ACC, 1.0), ("gyroscope alone: drifts", GYRO, 1.0), ("fused: smooth, no drift", FUSED, 3.0))):
        S.text(d, (1370, 470 + i * 60), lab, 28, col, "Bold", "lm", k=kin(T, st))
    S.pill(d, (1520, 680), "illustration", 22, DIM, kg)

def s_compass(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 6 · TEAMWORK", "Heading needs a third sensor", "Gravity can't fix heading, so phones add a magnetometer: a tiny compass, easily upset by nearby magnets and steel.", t, dur)
    k = kin(T, 0.2)
    cx, cy, R = 520, 560, 220
    ring(d, cx, cy, R, LINE, k, 5)
    for i, lab in enumerate(("N", "E", "S", "W")):
        a = math.pi / 2 - i * math.pi / 2
        S.text(d, (cx + (R + 40) * math.cos(a), cy - (R + 40) * math.sin(a)), lab, 34, AMBER if lab == "N" else DIM, "Bold", "mm", k=k)
    dist = kin(T, 4.6) * (1 - kin(T, 7.6))
    wob = 0.5 * math.sin(T * 5) * dist
    a = math.pi / 2 + 0.1 * math.sin(T * 1.3) + wob
    tip = (cx + (R - 30) * math.cos(a), cy - (R - 30) * math.sin(a))
    tail = (cx - (R - 60) * math.cos(a), cy + (R - 60) * math.sin(a))
    d.line([tail, (cx, cy)], fill=F(DIM, k), width=10)
    d.line([(cx, cy), tip], fill=F(RED, k), width=10)
    dot(d, cx, cy, 14, TXT, k)
    S.text(d, (1050, 360), "magnetometer:", 36, TXT, "Bold", "lm", k=kin(T, 1.0))
    S.text(d, (1050, 410), "feels Earth's magnetic field", 36, AMBER, "Bold", "lm", k=kin(T, 1.0))
    S.text(d, (1050, 490), "fixes heading drift", 34, GREEN, "Bold", "lm", k=kin(T, 2.4))
    km = kin(T, 4.6)
    # a magnet nearby
    d.rectangle([800, 640, 870, 700], fill=F(RED, km)); d.rectangle([870, 640, 940, 700], fill=F(BLUE, km))
    S.text(d, (870, 730), "magnet / steel", 24, DIM, "Bold", "mm", k=km)
    S.text(d, (1050, 580), "easily disturbed", 34, RED, "Bold", "lm", k=km)
    # figure of eight
    kf = kin(T, 6.2)
    if kf > 0:
        pts = [(1500 + 130 * math.sin(s / 40 * 2 * math.pi), 700 + 50 * math.sin(s / 40 * 4 * math.pi)) for s in range(41)]
        d.line(pts, fill=F(CYAN, kf), width=5)
        S.text(d, (1300, 700), "recalibrate:", 30, CYAN, "Bold", "rm", k=kf)

def s_uses(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 6 · TEAMWORK", "Where you'll find them", "Screen rotation, step counting, steadier photos, tilt games, level-flying drones, and wearables that study how people walk.", t, dur)
    items = [("screen rotation", YC), ("step counting", ACC), ("steadier photos and video", BLUE),
             ("tilt-to-steer games", AMBER), ("drones holding level", GYRO), ("wearables that measure walking", GREEN)]
    for i, (lab, col) in enumerate(items):
        kk = kin(T, 0.5 + i * 0.8)
        c, r = i % 3, i // 3
        x0, y0 = 200 + c * 520, 290 + r * 270
        S.box(d, (x0, y0, x0 + 480, y0 + 230), PANEL, col, 16, 3, kk)
        cx, cy = x0 + 240, y0 + 95
        if i == 0:
            phone(d, cx - 50, cy, 50, 90, 0, kk, arrow_up=False); S.arrow(d, (cx - 10, cy - 40), (cx + 20, cy - 40), col, 4, kk)
            phone(d, cx + 60, cy, 50, 90, math.radians(-90), kk, arrow_up=False)
        elif i == 1:
            for j in range(4):
                xx = cx - 90 + j * 60
                d.ellipse([xx - 16, cy - 30 + (j % 2) * 30, xx + 16, cy + 10 + (j % 2) * 30], fill=F(col, kk))
        elif i == 2:
            d.rounded_rectangle([cx - 70, cy - 40, cx + 70, cy + 40], 12, outline=F(col, kk), width=5)
            ring(d, cx, cy, 26, col, kk, 5)
        elif i == 3:
            d.line([cx - 90, cy + 30, cx + 90, cy - 20], fill=F(col, kk), width=8)
            dot(d, cx + 30 + 20 * math.sin(T), cy - 10, 16, col, kk)
        elif i == 4:
            d.line([cx - 90, cy, cx + 90, cy], fill=F(col, kk), width=8)
            for xx in (cx - 90, cx + 90): d.ellipse([xx - 40, cy - 14, xx + 40, cy - 2], outline=F(col, kk), width=4)
            d.rectangle([cx - 24, cy - 10, cx + 24, cy + 20], fill=F(col, kk))
        else:
            d.line([cx - 30, cy - 50, cx - 30, cy + 50], fill=F(TXT, kk), width=10)
            d.line([cx + 30, cy - 50, cx + 30 + 30 * math.sin(T * 2), cy + 50], fill=F(TXT, kk), width=10)
            d.rectangle([cx - 46, cy - 6, cx - 14, cy + 22], fill=F(col, kk))
        S.text(d, (cx, y0 + 190), lab, 28, TXT, "Bold", "mm", k=kk)

def s_recap(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "RECAP", "Accelerometer + gyroscope", "Accelerometer: knows down, noisy, blind to heading. Gyroscope: knows turning, drifts. Fuse them, add a compass.", t, dur)
    for i, (name, col, lines) in enumerate((("ACCELEROMETER", ACC, ["mass on springs", "feels gravity → knows down", "noisy, blind to heading"]),
                                            ("GYROSCOPE", GYRO, ["vibrating mass + Coriolis", "knows how fast you turn", "drifts over time"]))):
        kk = kin(T, 0.4 + i * 1.8)
        x0 = 200 + i * 800
        S.box(d, (x0, 270, x0 + 720, 600), PANEL, col, 18, 4, kk)
        S.text(d, (x0 + 360, 320), name, 40, col, "Bold", "mm", k=kk)
        for j, ln in enumerate(lines):
            S.text(d, (x0 + 360, 410 + j * 62), ln, 32, TXT if j < 2 else DIM, "Bold", "mm", k=kin(T, 0.8 + i * 1.8 + j * 0.4))
    kf = kin(T, 4.8)
    S.text(d, (W // 2, 690), "fused, plus a compass  →  your phone knows which way is up", 38, FUSED, "Bold", "mm", k=kf)
    S.text(d, (W // 2, 440), "+", 80, AMBER, "Bold", "mm", k=kin(T, 4.0))

def s_end(d, t, dur):
    T = tl(t, dur)
    k = kin(T, 0.3, 1.0)
    S.text(d, (W // 2, 400), "NEXT EPISODE", 34, CYAN, "Bold", "mm", k=k)
    S.text(d, (W // 2, 500), "How does a fibre-optic cable", 68, TXT, "Bold", "mm", k=k)
    S.text(d, (W // 2, 590), "carry the internet on light?", 68, TXT, "Bold", "mm", k=k)
    S.text(d, (W // 2, 740), "Subscribe so you don't miss it", 36, DIM, "Medium", "mm", k=kin(T, 2.0, 1.0))

SCENES = [("01_hook", s_hook, 8), ("02_cover", s_cover, 8),
          ("03_axes", s_axes, 8), ("04_pair", s_pair, 8),
          ("05_springmass", s_springmass, 8), ("06_mems", s_mems, 8), ("07_comb", s_comb, 8), ("08_three", s_three, 8),
          ("09_gravity", s_gravity, 8), ("10_freefall", s_freefall, 8), ("11_tilt", s_tilt, 8), ("12_rotate", s_rotate, 8),
          ("13_gyroold", s_gyroold, 8), ("14_coriolis", s_coriolis, 8), ("15_vibrate", s_vibrate, 8), ("16_sense", s_sense, 8),
          ("17_shake", s_shake, 8), ("18_yaw", s_yaw, 8), ("19_integrate", s_integrate, 8), ("20_drift", s_drift, 8), ("21_score", s_score, 8),
          ("22_fusion", s_fusion, 8), ("23_compass", s_compass, 8), ("24_uses", s_uses, 8),
          ("25_recap", s_recap, 8), ("26_end", s_end, 6)]

NARRATION = {
 "01_hook": "Put your phone flat on a table and ask its accelerometer what it feels. It says it's accelerating upward, at nine point eight metres per second squared. It isn't moving, and it isn't broken. That strange reading is exactly how your phone knows which way is up.",
 "02_cover": "Today it's accelerometer versus gyroscope: two tiny sensors sitting side by side in almost every phone. We'll look inside each one, see how the accelerometer finds down, catch each sensor failing, and then see how your phone combines them so their weaknesses cancel out.",
 "03_axes": "Step one: meet the pair. Your phone describes motion along three axes. X runs across the screen. Y runs up the screen. And Z points straight out of the glass, toward your face. The accelerometer measures how hard the phone is being pushed along each of those three axes.",
 "04_pair": "The gyroscope measures something different: how fast the phone is turning around each axis, in degrees per second. So the accelerometer answers, which way am I being pushed? And the gyroscope answers, how fast am I turning? Both give fresh answers hundreds of times a second.",
 "05_springmass": "Step two: inside the accelerometer. Picture a weight held between two springs, inside a box. Speed the box up to the right, and the weight lags behind, squashing one spring and stretching the other. The harder you accelerate, the further it moves. Measure that movement, and you've measured acceleration.",
 "06_mems": "In your phone, the weight is a tiny slab of silicon, carved out of the chip itself, and held on thin silicon beams that bend like springs. It's a mems device: a micro-electro-mechanical system. Its moving parts are far thinner than a human hair.",
 "07_comb": "So how does the chip see the slab move? With fingers. The slab has comb-like fingers that slot between fixed fingers. Each pair forms a tiny capacitor. When the slab shifts, the gap on one side shrinks and the other grows. The chip measures that difference in capacitance, and turns it into a number.",
 "08_three": "One structure senses one direction. So the chip has structures for X, Y and Z, in a package just a few millimetres across. The output is three numbers, updated hundreds of times a second. And now here's the strange part.",
 "09_gravity": "Step three: finding down. Stand our box on a table. Nothing is moving, yet gravity pulls the weight down and squashes the lower spring. Now imagine the same box in deep space, in a rocket accelerating upward at one g. The spring squashes by exactly the same amount. The sensor can't tell the difference. So at rest, it reads one g, upward.",
 "10_freefall": "Now drop it. In free fall, the box and the weight fall together, so the springs relax, and the reading drops to almost zero. Then it hits the floor, with a big spike. Some laptops with spinning hard drives used exactly this to park the drive heads before impact.",
 "11_tilt": "And that's how your phone finds down. Hold it upright, and that one g reading lands on the Y axis. Turn it sideways, and it moves to X. Tilt it part way, and it splits between the two. The ratio of the two readings gives the tilt angle, with one line of trigonometry: the arc tangent.",
 "12_rotate": "Your screen rotation uses exactly this. Tilt far enough toward X, and the screen flips to landscape. There's a margin built in, so it doesn't flicker back and forth around forty-five degrees. But lay the phone flat on a table, and the reading is all on Z. Neither X nor Y wins, so the screen usually stays as it was.",
 "13_gyroold": "Step four: inside the gyroscope. A classic gyroscope is a fast spinning wheel that resists being turned. But there's no spinning wheel in your phone. Its gyroscope uses a tiny vibrating mass, and a force you may have felt on a playground roundabout: the Coriolis effect.",
 "14_coriolis": "Picture a spinning roundabout. Roll a ball straight out from the middle. To someone riding along, the ball seems to curve sideways, as if something pushed it. The faster the roundabout spins, and the faster the ball moves, the stronger that sideways push appears.",
 "15_vibrate": "A mems gyroscope keeps a tiny mass vibrating back and forth, thousands of times a second. While the phone is still, it just moves in a straight line. But rotate the phone, and the Coriolis effect pushes the mass sideways, first one way, then the other, in step with the vibration. The faster the rotation, the bigger the sideways wobble.",
 "16_sense": "Comb fingers measure that sideways motion, just like in the accelerometer, and the chip turns it into a rotation rate, in degrees per second. Three such structures cover rotation around X, Y and Z. But notice: it measures how fast you're turning, not which way you're facing.",
 "17_shake": "Step five: head to head. The accelerometer's first weakness: it can't tell gravity from any other push. Hold the phone still, and it reads tilt nicely. But brake in a car, or shake your hand, and those pushes get mixed in. The tilt estimate jumps all over the place.",
 "18_yaw": "Its second weakness: turning flat. Lay the phone on a table and turn it like a dial. Gravity still points straight through the glass, so the accelerometer reading doesn't change at all. It's blind to heading. The gyroscope, though, sees that turn clearly.",
 "19_integrate": "So why not just use the gyroscope? Because it reports the rate of turning, not the angle. To get the angle, the phone adds up rate times time, again and again. Turning at ninety degrees per second for one second gives ninety degrees. That adding up is called integration.",
 "20_drift": "And integration has a catch. Every gyroscope has a tiny error, called bias. Say it's just a hundredth of a degree per second. Add that up for an hour, and it becomes thirty six degrees of error, while the phone sits perfectly still. The gyroscope is great in the short run, but it drifts in the long run.",
 "21_score": "So here's the scorecard. The accelerometer is noisy in the short run, but it never drifts, because gravity is always there. The gyroscope is smooth and fast in the short run, but it drifts. Each one is strong exactly where the other is weak.",
 "22_fusion": "Step six: teamwork. So your phone fuses them. A simple way is called a complementary filter. Every update, trust the gyroscope for the quick change, then nudge the answer a little toward the accelerometer's tilt. The gyroscope keeps it smooth, and the accelerometer slowly pulls out the drift. Many devices use fancier filters, but the idea is the same.",
 "23_compass": "That fixes tilt. But heading can still drift, because gravity can't help with turning flat. So most phones add a third sensor: a magnetometer, a tiny compass that feels Earth's magnetic field. It's easily upset by magnets and steel nearby, which is why a map app sometimes asks you to wave your phone in a figure of eight.",
 "24_uses": "Put them together, and you'll find this trio almost everywhere. Screen rotation. Step counting. Steadier photos and video. Games you steer by tilting. Drones that hold themselves level. And wearable sensors that measure how people walk, in sports and in rehabilitation research.",
 "25_recap": "Let's recap. The accelerometer is a mass on springs. It feels gravity, so it knows down, but it's noisy and blind to heading. The gyroscope is a vibrating mass that feels the Coriolis effect. It knows how fast you're turning, but it drifts. Fuse them, add a compass, and your phone knows which way is up.",
 "26_end": "Next episode: how does a fibre-optic cable carry the internet on light? Subscribe so you don't miss it.",
}
OUTPUT = "how_phone_motion_sensors_work_ep28_narrated.mp4"

def render(name, fn, dur): S.render_to("ep28", name, fn, dur)

if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(S.preview("ep28", SCENES))
