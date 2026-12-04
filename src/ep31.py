"""Tech 101, episode 31: How does an electric car's motor drive the wheels and charge the battery when you brake?
Style: blueprint. Format: what-happens-if (follow one press of the pedal, then one lift of the foot, through the drive train)."""
import math, sys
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
DRIVE = CYAN          # energy flowing battery -> wheels
REGEN = GREEN         # energy flowing wheels -> battery
FIELD = AMBER         # the rotating magnetic field
PA, PB, PC = (255, 110, 110), (110, 230, 140), (110, 160, 255)   # phases A, B, C
NORTH, SOUTH = (255, 96, 96), (90, 150, 255)
COPPER = (214, 140, 72)
STEEL = (120, 136, 176)
CAR = (30, 40, 70)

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

def polar(cx, cy, r, a): return (cx + r * math.cos(a), cy - r * math.sin(a))

def path_point(pts, u):
    seg = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts[:-1], pts[1:])]
    L = sum(seg); target = (u % 1.0) * L
    for (a, b), l in zip(zip(pts[:-1], pts[1:]), seg):
        if target <= l: return lerp(a, b, target / l if l else 0)
        target -= l
    return pts[-1]

def flow(d, pts, col, phase, k=1.0, n=6, r=9, width=6, reverse=False):
    """A pipe of energy along a polyline with dots moving along it."""
    if k <= 0.01: return
    d.line(pts, fill=F(mix(BG, col, 0.35), k), width=width, joint="curve")
    for i in range(n):
        u = (phase + i / n) % 1.0
        if reverse: u = 1 - u
        x, y = path_point(pts, u)
        dot(d, x, y, r, col, k)

def car(d, x, y, s=1.0, k=1.0, wheel_ang=0.0, glow=None):
    """Generic side-view car (no brand), front to the right. (x, y) = ground point under the middle."""
    if k <= 0.01: return
    body = [(-300, -40), (-300, -110), (-250, -130), (-150, -140), (-90, -205), (90, -205), (170, -140), (280, -120), (305, -80), (305, -40)]
    pts = [(x + px * s, y + py * s) for px, py in body]
    d.polygon(pts, fill=F(CAR, k))
    d.line(pts + [pts[0]], fill=F(DIM, k), width=max(2, int(4 * s)))
    win = [(-75, -190), (80, -190), (140, -145), (-140, -145)]
    d.polygon([(x + px * s, y + py * s) for px, py in win], fill=F(mix(BG, glow or BLUE, 0.3), k))
    for wx in (-185, 185):
        cx, cy, r = x + wx * s, y - 38 * s, 50 * s
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=F((16, 20, 34), k), outline=F(DIM, k), width=max(2, int(4 * s)))
        for j in range(3):
            a = wheel_ang + j * 2 * math.pi / 3
            d.line([cx, cy, cx + r * 0.75 * math.cos(a), cy + r * 0.75 * math.sin(a)], fill=F(DIM, k), width=max(2, int(4 * s)))

def battery(d, x0, y0, x1, y1, k=1.0, level=0.7, col=DRIVE, label=True, cells=True):
    if k <= 0.01: return
    S.box(d, (x0, y0, x1, y1), PANEL, col, 12, 4, k)
    if cells:
        n = max(3, int((x1 - x0) / 46))
        cw = (x1 - x0 - 24) / n
        for i in range(n):
            cx0 = x0 + 12 + i * cw
            fill = mix(BG, col, 0.55) if (i + 0.5) / n <= level else mix(BG, LINE, 0.4)
            d.rounded_rectangle([cx0 + 3, y0 + 14, cx0 + cw - 3, y1 - 14], 5, fill=F(fill, k))
    if label: S.text(d, ((x0 + x1) / 2, y1 + 30), "battery", 28, DIM, "Bold", "mm", k=k)

def block(d, x0, y0, x1, y1, title, sub=None, col=CYAN, k=1.0, size=34):
    if k <= 0.01: return
    S.box(d, (x0, y0, x1, y1), PANEL, col, 14, 4, k)
    cy = (y0 + y1) / 2
    S.text(d, ((x0 + x1) / 2, cy - (18 if sub else 0)), title, size, TXT, "Bold", "mm", k=k)
    if sub: S.text(d, ((x0 + x1) / 2, cy + 24), sub, 24, DIM, "Medium", "mm", k=k)

def coil(d, x, y, w, h, col, k=1.0, turns=5, ang=0.0):
    """A small wound coil centred at (x, y), long axis along angle ang (radians)."""
    if k <= 0.01: return
    ca, sa = math.cos(ang), math.sin(ang)
    def P(u, v): return (x + u * ca - v * sa, y - (u * sa + v * ca))
    for i in range(turns):
        u = -w / 2 + w * (i + 0.5) / turns
        d.line([P(u - w / turns * 0.3, -h / 2), P(u + w / turns * 0.3, h / 2)], fill=F(col, k), width=5)

def stator(d, cx, cy, R, k=1.0, currents=(0, 0, 0), show_labels=True, rin=None):
    """Stator ring with six coils: A at 90°, then B at 210°, C at 330°, and their returns opposite (A', B', C')."""
    if k <= 0.01: return
    rin = rin or R * 0.66
    d.ellipse([cx - R, cy - R, cx + R, cy + R], fill=F(mix(BG, STEEL, 0.25), k), outline=F(STEEL, k), width=5)
    d.ellipse([cx - rin, cy - rin, cx + rin, cy + rin], fill=F(BG, k), outline=F(STEEL, k), width=4)
    names = (("A", PA, 90), ("B", PB, 210), ("C", PC, 330))
    for (n, col, a0), i in zip(names, currents):
        for flip in (0, 1):
            a = math.radians(a0 + 180 * flip)
            x, y = polar(cx, cy, (R + rin) / 2, a)
            inten = clamp(abs(i))
            c = mix(mix(BG, col, 0.35), col, inten)
            coil(d, x, y, (R - rin) * 0.75, (R - rin) * 0.45, c, k, 4, a + math.pi / 2)
            if show_labels:
                lx, ly = polar(cx, cy, R + 34, a)
                S.text(d, (lx, ly), n + ("'" if flip else ""), 30, col, "Bold", "mm", k=k)

def field_angle(theta):
    """Direction of the stator field for electrical angle theta, with phase currents cos(theta), cos(theta-120), cos(theta-240)."""
    ia, ib, ic = math.cos(theta), math.cos(theta - 2 * math.pi / 3), math.cos(theta - 4 * math.pi / 3)
    fx = ia * math.cos(math.radians(90)) + ib * math.cos(math.radians(210)) + ic * math.cos(math.radians(330))
    fy = ia * math.sin(math.radians(90)) + ib * math.sin(math.radians(210)) + ic * math.sin(math.radians(330))
    return math.atan2(fy, fx), (ia, ib, ic)

def rotor_pm(d, cx, cy, r, ang, k=1.0):
    """Two-pole permanent-magnet rotor; ang = direction of its north pole."""
    if k <= 0.01: return
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=F(mix(BG, STEEL, 0.4), k), outline=F(STEEL, k), width=4)
    for col, off, lab in ((NORTH, 0, "N"), (SOUTH, math.pi, "S")):
        a = ang + off
        pts = [polar(cx, cy, r * 0.92, a + math.radians(s)) for s in range(-55, 56, 5)] + \
              [polar(cx, cy, r * 0.5, a + math.radians(s)) for s in range(55, -56, -5)]
        d.polygon(pts, fill=F(col, k))
        lx, ly = polar(cx, cy, r * 0.71, a)
        S.text(d, (lx, ly), lab, int(r * 0.24), BG, "Bold", "mm", k=k)
    dot(d, cx, cy, r * 0.14, DIM, k)

def rotor_cage(d, cx, cy, r, ang, k=1.0, glow=0.0):
    """Induction-motor rotor seen end-on: a steel disc with conductor bars around its edge."""
    if k <= 0.01: return
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=F(mix(BG, STEEL, 0.4), k), outline=F(STEEL, k), width=4)
    for i in range(16):
        a = ang + i * 2 * math.pi / 16
        x, y = polar(cx, cy, r * 0.8, a)
        g = glow * (0.5 + 0.5 * math.cos(i * 2 * math.pi / 16 * 2))
        dot(d, x, y, r * 0.09, mix(mix(BG, COPPER, 0.6), (255, 210, 140), clamp(g)), k)
    dot(d, cx, cy, r * 0.14, DIM, k)

def vec(d, cx, cy, L, a, col, k=1.0, width=8):
    S.arrow(d, (cx, cy), polar(cx, cy, L, a), col, width, k)

def sine_plot(d, x0, y0, w, h, fn, u0, u1, col, k=1.0, width=5, n=200):
    if k <= 0.01 or u1 <= u0: return
    pts = []
    for i in range(n + 1):
        s = u0 + (u1 - u0) * i / n
        pts.append((x0 + w * s, y0 + h / 2 - fn(s) * h / 2))
    d.line(pts, fill=F(col, k), width=width, joint="curve")

def axes(d, x0, y0, w, h, k=1.0, xl=None, yl=None, mid=True):
    if k <= 0.01: return
    d.line([x0, y0, x0, y0 + h], fill=F(LINE, k), width=3)
    yy = y0 + h / 2 if mid else y0 + h
    d.line([x0, yy, x0 + w, yy], fill=F(LINE, k), width=3)
    if xl: S.text(d, (x0 + w, yy + 30), xl, 24, DIM, "Bold", "rm", k=k)
    if yl: S.text(d, (x0 + 12, y0 - 24), yl, 24, DIM, "Bold", "lm", k=k)

def switch(d, x, y, on, k=1.0, col=CYAN):
    """A transistor drawn as a switch between (x, y-40) and (x, y+40)."""
    if k <= 0.01: return
    d.line([x, y - 60, x, y - 30], fill=F(LINE, k), width=5)
    d.line([x, y + 30, x, y + 60], fill=F(LINE, k), width=5)
    dot(d, x, y + 30, 7, LINE, k)
    end = (x, y - 30) if on else (x + 30, y - 22)
    d.line([x, y + 30, end[0], end[1]], fill=F(col if on else DIM, k), width=6)
    dot(d, x, y - 30, 7, LINE, k)

def pedal(d, x, y, press, k=1.0, col=DRIVE):
    """Side view of a foot pedal hinged at the floor (x, y); press 0..1."""
    if k <= 0.01: return
    d.line([x - 160, y, x + 160, y], fill=F(LINE, k), width=6)
    a = math.radians(68 - 26 * press)
    tip = (x + 220 * math.cos(a), y - 220 * math.sin(a))
    d.line([x, y, tip[0], tip[1]], fill=F(col, k), width=22)
    dot(d, x, y, 14, DIM, k)

def tick(d, x, y, r, col=GREEN, k=1.0, width=6):
    if k <= 0.01: return
    d.line([x - r, y, x - r * 0.3, y + r * 0.7, x + r, y - r * 0.7], fill=F(col, k), width=width, joint="curve")

def cross(d, x, y, r, col=RED, k=1.0, width=6):
    if k <= 0.01: return
    d.line([x - r, y - r, x + r, y + r], fill=F(col, k), width=width)
    d.line([x - r, y + r, x + r, y - r], fill=F(col, k), width=width)

# ======================= chapter 0 =======================
def s_hook(d, t, dur):
    T = tl(t, dur)
    k = kin(T, 0.2)
    regen = kin(T, 5.0, 0.8)
    v = 1.0
    car(d, 960, 640, 1.25, k, wheel_ang=T * 2.4)
    d.line([200, 642, 1720, 642], fill=F(LINE, k), width=4)
    for i in range(12):
        x = 200 + ((i * 140 - T * 90) % 1520)
        d.line([x, 670, x + 60, 670], fill=F(DIM, k * 0.6), width=4)
    # battery under the floor, motor at the back axle
    battery(d, 800, 545, 1120, 595, k, 0.6 + 0.04 * regen, DRIVE if regen < 0.5 else REGEN, False)
    S.box(d, (650, 540, 740, 600), PANEL, AMBER, 10, 3, k)
    S.text(d, (695, 570), "M", 34, AMBER, "Bold", "mm", k=k)
    path = [(800, 570), (740, 570)]
    flow(d, path, DRIVE, T * 0.8, k * (1 - regen), 3, 7, 5)
    flow(d, path, REGEN, T * 0.8, k * regen, 3, 7, 5, reverse=True)
    S.text(d, (960, 300), "press the pedal: battery → motor → wheels", 40, DRIVE, "Bold", "mm", k=kin(T, 1.2) * (1 - regen))
    S.text(d, (960, 300), "lift your foot: wheels → motor → battery", 40, REGEN, "Bold", "mm", k=regen)
    S.chrome(d, "", "", "No gearbox to shift, no clutch. And when you lift your foot, the same motor that drives the car starts charging its battery.", t, dur)

def s_cover(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "", "Follow one press of the pedal", "We'll follow the energy from your foot to the road, then lift off and follow it back again.", t, dur)
    items = [("1", "Press", "the pedal asks for torque", BLUE), ("2", "DC to AC", "the inverter's fast switches", DRIVE),
             ("3", "Spin", "a magnetic field that turns", FIELD), ("4", "Torque", "full push from standstill", PURPLE),
             ("5", "Wheels", "one gear, no gearbox", TXT), ("6", "Lift off", "the motor becomes a generator", REGEN)]
    for i, (num, a, b, c) in enumerate(items):
        kk = kin(T, 0.6 + i * 0.6)
        col, row = i % 2, i // 2
        x, y = 200 + col * 800, 270 + row * 150
        S.box(d, (x, y, x + 720, y + 120), PANEL, c, 16, 3, kk)
        dot(d, x + 58, y + 60, 32, c, kk)
        S.text(d, (x + 58, y + 60), num, 34, BG, "Bold", "mm", k=kk)
        S.text(d, (x + 120, y + 42), a, 36, TXT, "Bold", "lm", k=kk)
        S.text(d, (x + 120, y + 85), b, 26, DIM, "Medium", "lm", k=kk)

# ======================= chapter 1: press =======================
def s_pedal(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 1 · PRESS", "The pedal is a sensor", "There's no cable to a throttle. Sensors measure how far the pedal moves, and send that as a number.", t, dur)
    k = kin(T, 0.2)
    press = kin(T, 1.5, 2.5)
    pedal(d, 420, 720, press, k)
    # two position sensors at the hinge
    for i, (yy, lab) in enumerate(((420, "sensor 1"), (520, "sensor 2"))):
        ks = kin(T, 2.5 + i * 0.6)
        S.box(d, (640, yy - 36, 840, yy + 36), PANEL, DRIVE, 12, 3, ks)
        S.text(d, (740, yy), lab, 28, TXT, "Bold", "mm", k=ks)
        d.line([500, 700, 640, yy], fill=F(mix(BG, DRIVE, 0.5), ks), width=3)
        S.arrow(d, (840, yy), (1040, 470), DRIVE, 4, ks)
    kc = kin(T, 3.8)
    S.box(d, (1060, 360, 1640, 580), PANEL, LINE, 16, 3, kc)
    S.text(d, (1350, 410), "PEDAL POSITION", 26, DIM, "Bold", "mm", k=kc)
    S.text(d, (1350, 490), f"{int(40 * press):d} %", 80, DRIVE, "Bold", "mm", mono=True, k=kc)
    S.pill(d, (1350, 650), "two sensors: they must agree", 26, AMBER, kin(T, 5.2))
    S.text(d, (1350, 740), "example value", 24, DIM, "Medium", "mm", k=kc)

def s_request(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 1 · PRESS", "A request for torque", "The car's computer turns pedal position into a torque request, then checks it against the battery's and motor's limits.", t, dur)
    k = kin(T, 0.2)
    block(d, 140, 400, 440, 540, "Pedal", "40 %", BLUE, k)
    kc = kin(T, 1.4)
    S.arrow(d, (450, 470), (600, 470), TXT, 5, kc)
    block(d, 610, 380, 1010, 560, "Vehicle computer", "how much push?", PURPLE, kc)
    kr = kin(T, 2.6)
    S.arrow(d, (1020, 470), (1170, 470), TXT, 5, kr)
    block(d, 1180, 380, 1780, 560, "Torque request", "example: 120 newton-metres", DRIVE, kr)
    # limits feeding in
    lims = [("battery: how much power can it give?", 2.2), ("motor: how hot is it?", 3.0), ("tyres: is a wheel slipping?", 3.8)]
    for i, (s, st) in enumerate(lims):
        kl = kin(T, 3.2 + i * 0.8)
        y = 640 + i * 58
        S.text(d, (810, y), s, 30, AMBER, "Bold", "mm", k=kl)
    S.arrow(d, (810, 615), (810, 570), AMBER, 4, kin(T, 3.2))

# ======================= chapter 2: DC to AC =======================
def s_battery(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 2 · DC TO AC", "The battery gives DC", "Many cells, wired in series and parallel, give several hundred volts of direct current: steady, and flowing one way.", t, dur)
    k = kin(T, 0.2)
    # pack of cells in series
    n_rows, n_cols = 4, 12
    for r in range(n_rows):
        for c in range(n_cols):
            kk = kin(T, 0.3 + (r * n_cols + c) * 0.04, 0.3)
            x, y = 160 + c * 62, 300 + r * 110
            d.rounded_rectangle([x, y, x + 48, y + 86], 8, fill=F(mix(BG, DRIVE, 0.4), kk), outline=F(DRIVE, kk), width=2)
            d.rectangle([x + 16, y - 8, x + 32, y], fill=F(DIM, kk))
    S.text(d, (530, 780), "many cells, wired in series and parallel", 30, DIM, "Bold", "mm", k=kin(T, 2.5))
    kp = kin(T, 3.0)
    axes(d, 1050, 330, 680, 380, kp, "time", "voltage", mid=False)
    d.line([1050, 420, 1050 + 680 * kin(T, 3.2, 1.5), 420], fill=F(DRIVE, kp), width=7)
    S.text(d, (1390, 380), "example: 400 V, steady", 34, DRIVE, "Bold", "mm", k=kin(T, 4.0))
    S.text(d, (1390, 560), "many cars: about 400 V", 30, TXT, "Bold", "mm", k=kin(T, 5.0))
    S.text(d, (1390, 610), "some newer ones: about 800 V", 30, TXT, "Bold", "mm", k=kin(T, 5.6))

def s_needac(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 2 · DC TO AC", "But the motor wants AC", "Most EV motors need three alternating currents, and their timing sets the speed. A box called the inverter makes them.", t, dur)
    k = kin(T, 0.2)
    battery(d, 140, 420, 440, 520, k, 0.7)
    S.text(d, (290, 380), "DC", 40, DRIVE, "Bold", "mm", k=k)
    ki = kin(T, 1.6)
    S.arrow(d, (450, 470), (640, 470), DRIVE, 6, ki)
    block(d, 650, 360, 1050, 580, "INVERTER", "DC in, 3 × AC out", AMBER, ki, 44)
    for i, (col, lab) in enumerate(((PA, "A"), (PB, "B"), (PC, "C"))):
        kk = kin(T, 3.0 + i * 0.5)
        y = 400 + i * 70
        d.line([1060, y, 1200, y], fill=F(col, kk), width=5)
        sine_plot(d, 1210, y - 28, 300, 56, lambda s, i=i: math.sin(2 * math.pi * (2 * s + T * 0.3) - i * 2 * math.pi / 3), 0, 1, col, kk, 5, 120)
        S.text(d, (1540, y), lab, 34, col, "Bold", "lm", k=kk)
    ring(d, 1700, 470, 80, STEEL, kin(T, 4.5), 6)
    S.text(d, (1700, 470), "motor", 30, TXT, "Bold", "mm", k=kin(T, 4.5))
    S.text(d, (W // 2, 720), "three currents, each a third of a cycle apart", 34, TXT, "Bold", "mm", k=kin(T, 5.5))

def s_bridge(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 2 · DC TO AC", "Six switches", "Inside: six power transistors in three pairs. Each pair connects one motor wire to either plus or minus.", t, dur)
    k = kin(T, 0.2)
    top, bot = 290, 760
    d.line([300, top, 1500, top], fill=F(RED, k), width=6)
    d.line([300, bot, 1500, bot], fill=F(BLUE, k), width=6)
    S.text(d, (260, top), "+", 50, RED, "Bold", "mm", k=k)
    S.text(d, (260, bot), "−", 50, BLUE, "Bold", "mm", k=k)
    battery(d, 140, 480, 240, 580, k, 0.7, DRIVE, False, False)
    d.line([190, 480, 190, top], fill=F(RED, k), width=4); d.line([190, 580, 190, bot], fill=F(BLUE, k), width=4)
    d.line([190, top, 300, top], fill=F(RED, k), width=4); d.line([190, bot, 300, bot], fill=F(BLUE, k), width=4)
    cyc = (T * 0.35) % 1.0
    for i, (col, lab) in enumerate(((PA, "A"), (PB, "B"), (PC, "C"))):
        kk = kin(T, 1.0 + i * 0.7)
        x = 560 + i * 360
        hi = math.sin(2 * math.pi * cyc - i * 2 * math.pi / 3) > 0
        d.line([x, top, x, top + 60], fill=F(LINE, kk), width=5)
        switch(d, x, top + 120, hi, kk, col)
        switch(d, x, bot - 120, not hi, kk, col)
        d.line([x, bot - 60, x, bot], fill=F(LINE, kk), width=5)
        d.line([x, top + 180, x, bot - 180], fill=F(LINE, kk), width=5)
        mid = (top + bot) / 2
        dot(d, x, mid, 9, col, kk)
        d.line([x, mid, x + 150, mid], fill=F(col, kk), width=6)
        S.text(d, (x + 170, mid), lab, 38, col, "Bold", "lm", k=kk)
    S.text(d, (1700, 525), "to the", 30, DIM, "Bold", "mm", k=kin(T, 3.0))
    S.text(d, (1700, 565), "motor", 30, DIM, "Bold", "mm", k=kin(T, 3.0))
    S.pill(d, (1680, 330), "one of each pair on", 24, AMBER, kin(T, 4.5))

def s_pwm(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 2 · DC TO AC", "Switching fast makes a wave", "Each switch flicks on and off thousands of times a second. Vary how long it stays on, and the average traces a smooth wave.", t, dur)
    k = kin(T, 0.2)
    x0, y0, w, h = 200, 300, 1520, 420
    axes(d, x0, y0, w, h, k, "time", "voltage on wire A")
    n = 40
    u = kin(T, 0.8, 4.0)
    mid = y0 + h / 2
    for i in range(int(n * u)):
        s = (i + 0.5) / n
        duty = 0.5 + 0.45 * math.sin(2 * math.pi * s)
        xa = x0 + w * i / n
        xb = xa + w / n * duty
        if xb > xa + 2: d.rectangle([xa + 2, y0 + 30, xb, mid], fill=F(mix(BG, DRIVE, 0.45), k))
        if xa + w / n - 2 > xb: d.rectangle([xb, mid, xa + w / n - 2, y0 + h - 30], fill=F(mix(BG, BLUE, 0.3), k))
    ks = kin(T, 5.0, 1.0)
    sine_plot(d, x0, y0 + 30, w, h - 60, lambda s: math.sin(2 * math.pi * s) * 0.9, 0, ks, PA, ks, 8)
    S.text(d, (x0 + w * 0.25, y0 - 6), "mostly on", 28, DRIVE, "Bold", "mm", k=kin(T, 2.0))
    S.text(d, (x0 + w * 0.75, y0 - 6), "mostly off", 28, BLUE, "Bold", "mm", k=kin(T, 3.5))
    S.text(d, (x0 + w * 0.5, y0 + h + 40), "the average: a smooth wave (same trick as P W M dimming an LED)", 30, PA, "Bold", "mm", k=kin(T, 6.0))

def s_threephase(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 2 · DC TO AC", "Three phases", "Do the same on all three wires, each a third of a cycle later. Speed up the waves, and the motor speeds up.", t, dur)
    k = kin(T, 0.2)
    x0, y0, w, h = 200, 290, 1100, 460
    axes(d, x0, y0, w, h, k)
    for i, (col, lab) in enumerate(((PA, "A"), (PB, "B"), (PC, "C"))):
        kk = kin(T, 0.8 + i * 0.8)
        sine_plot(d, x0, y0, w, h, lambda s, i=i: 0.85 * math.cos(2 * math.pi * 2 * s - i * 2 * math.pi / 3), 0, 1, col, kk, 6)
        S.text(d, (x0 + w + 40, y0 + 80 + i * 70), lab, 40, col, "Bold", "lm", k=kk)
    cur = kin(T, 3.4)
    s = (T * 0.08) % 1.0
    x = x0 + w * s
    d.line([x, y0, x, y0 + h], fill=F(TXT, cur), width=3)
    for i, col in enumerate((PA, PB, PC)):
        v = 0.85 * math.cos(2 * math.pi * 2 * s - i * 2 * math.pi / 3)
        dot(d, x, y0 + h / 2 - v * h / 2, 12, col, cur)
    S.text(d, (1600, 560), "120° apart", 38, AMBER, "Bold", "mm", k=kin(T, 4.4))
    S.text(d, (1600, 620), "(a third of a cycle)", 28, DIM, "Bold", "mm", k=kin(T, 4.4))

# ======================= chapter 3: spin =======================
def s_stator(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 3 · SPIN", "A magnetic field that turns", "The three currents feed coils spaced around the motor. Together their fields add up to one field, and it rotates.", t, dur)
    k = kin(T, 0.2)
    cx, cy, R = 620, 540, 270
    theta = T * 0.9 * kin(T, 1.5, 1.0) + 0.3
    fa, cur = field_angle(theta)
    stator(d, cx, cy, R, k, cur if T > 1.5 else (0, 0, 0))
    kv = kin(T, 2.5)
    vec(d, cx, cy, 150, fa, FIELD, kv, 12)
    # trail of the field tip
    if kv > 0.1:
        pts = [polar(cx, cy, 150, fa - j * 0.05) for j in range(40)]
        d.line(pts, fill=F(mix(BG, FIELD, 0.4), kv), width=4)
    S.text(d, (1300, 360), "nothing here moves", 40, TXT, "Bold", "mm", k=kin(T, 3.5))
    S.text(d, (1300, 420), "but the field rotates", 40, FIELD, "Bold", "mm", k=kin(T, 3.5))
    for i, (col, lab) in enumerate(((PA, "A"), (PB, "B"), (PC, "C"))):
        kk = kin(T, 1.5)
        y = 540 + i * 70
        S.text(d, (1120, y), lab, 34, col, "Bold", "mm", k=kk)
        d.rectangle([1160, y - 18, 1560, y + 18], outline=F(LINE, kk), width=2)
        v = cur[i]
        xm = 1360
        d.rectangle([min(xm, xm + 195 * v), y - 16, max(xm, xm + 195 * v), y + 16], fill=F(mix(BG, col, 0.8), kk))
    S.text(d, (1360, 760), "current in each coil, right now", 26, DIM, "Bold", "mm", k=kin(T, 1.5))

def s_rotor(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 3 · SPIN", "The rotor follows", "In many EVs the rotor carries strong permanent magnets. The turning field pulls them round, like a compass chasing a magnet.", t, dur)
    k = kin(T, 0.2)
    cx, cy, R = 620, 540, 270
    theta = T * 0.9 + 0.3
    fa, cur = field_angle(theta)
    stator(d, cx, cy, R, k, cur)
    rotor_pm(d, cx, cy, 150, fa - math.radians(70), kin(T, 0.8))
    vec(d, cx, cy, 165, fa, FIELD, k, 8)
    S.text(d, (1340, 330), "PERMANENT-MAGNET MOTOR", 34, NORTH, "Bold", "mm", k=kin(T, 1.6))
    lines = [("rotor spins in step with the field", TXT, 2.6), ("the field stays just ahead,", AMBER, 3.6),
             ("so the magnets are always pulled on", AMBER, 3.6), ("strong, light and efficient", GREEN, 5.0)]
    for i, (s, c, st) in enumerate(lines):
        S.text(d, (1340, 420 + i * 70), s, 32, c, "Bold", "mm", k=kin(T, st))
    S.pill(d, (1340, 760), "it's called a synchronous motor", 24, DIM, kin(T, 6.0))

def s_induction(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 3 · SPIN", "Or: no magnets at all", "An induction motor has metal bars instead. The turning field induces currents in them, and those currents get pulled round.", t, dur)
    k = kin(T, 0.2)
    cx, cy, R = 620, 540, 270
    theta = T * 0.9 + 0.3
    fa, cur = field_angle(theta)
    stator(d, cx, cy, R, k, cur)
    rotor_cage(d, cx, cy, 150, fa * 0.93 - math.radians(30), kin(T, 0.8), glow=kin(T, 2.0))
    vec(d, cx, cy, 165, fa, FIELD, k, 8)
    S.text(d, (1340, 330), "INDUCTION MOTOR", 34, COPPER, "Bold", "mm", k=kin(T, 1.6))
    lines = [("field sweeps past the bars", TXT, 2.4), ("→ currents flow in the bars", COPPER, 3.2),
             ("→ the rotor is dragged along", COPPER, 4.0), ("it always lags a little: 'slip'", AMBER, 5.2)]
    for i, (s, c, st) in enumerate(lines):
        S.text(d, (1340, 420 + i * 70), s, 32, c, "Bold", "mm", k=kin(T, st))
    S.pill(d, (1340, 760), "both kinds are used in EVs", 24, DIM, kin(T, 6.2))

def s_position(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 3 · SPIN", "Timing is everything", "A sensor reports exactly where the rotor is, thousands of times a second, so the controller can aim the field at the best angle.", t, dur)
    k = kin(T, 0.2)
    cx, cy = 560, 540
    ang = T * 0.7
    rotor_pm(d, cx, cy, 170, ang, k)
    ks = kin(T, 1.2)
    S.box(d, (790, 500, 930, 580), PANEL, PURPLE, 12, 3, ks)
    S.text(d, (860, 540), "angle", 26, PURPLE, "Bold", "mm", k=ks)
    d.line([735, 540, 790, 540], fill=F(PURPLE, ks), width=4)
    kc = kin(T, 2.2)
    S.arrow(d, (930, 540), (1060, 540), PURPLE, 5, kc)
    block(d, 1070, 430, 1450, 650, "Controller", f"rotor at {int(math.degrees(ang) % 360):3d}°", PURPLE, kc)
    kf = kin(T, 3.4)
    S.arrow(d, (1450, 540), (1580, 540), AMBER, 5, kf)
    S.text(d, (1700, 500), "aim the", 30, AMBER, "Bold", "mm", k=kf)
    S.text(d, (1700, 545), "field", 30, AMBER, "Bold", "mm", k=kf)
    S.text(d, (1700, 590), "just ahead", 30, AMBER, "Bold", "mm", k=kf)
    vec(d, cx, cy, 230, ang + math.radians(90), FIELD, kf, 8)
    S.text(d, (W // 2, 780), "too early or too late, and push is wasted", 32, TXT, "Bold", "mm", k=kin(T, 5.0))

# ======================= chapter 4: torque =======================
def s_knobs(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 4 · TORQUE", "Two knobs", "How fast the field turns sets the motor's speed. How much current flows sets how hard it pushes: its torque.", t, dur)
    for i, (title, sub, col, st) in enumerate((("FREQUENCY", "how fast the waves repeat", FIELD, 0.4), ("CURRENT", "how big the waves are", DRIVE, 2.6))):
        kk = kin(T, st)
        x0 = 170 + i * 820
        S.box(d, (x0, 260, x0 + 760, 790), PANEL, col, 18, 4, kk)
        S.text(d, (x0 + 380, 315), title, 44, col, "Bold", "mm", k=kk)
        S.text(d, (x0 + 380, 365), sub, 30, DIM, "Bold", "mm", k=kk)
        cyc = 1.5 + (2.0 * kin(T, st + 1.0, 2.0) if i == 0 else 0)
        amp = 0.35 + (0.5 * kin(T, st + 1.0, 2.0) if i == 1 else 0)
        sine_plot(d, x0 + 60, 420, 640, 220, lambda s: amp * math.sin(2 * math.pi * cyc * s), 0, 1, col, kk, 6)
        S.text(d, (x0 + 380, 720), "→ speed" if i == 0 else "→ torque (push)", 40, TXT, "Bold", "mm", k=kin(T, st + 1.4))

def s_curve(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 4 · TORQUE", "Full push from standstill", "An electric motor can give its full torque from zero speed. A petrol engine makes almost none until it's revving.", t, dur)
    k = kin(T, 0.2)
    x0, y0, w, h = 260, 280, 1180, 460
    axes(d, x0, y0, w, h, k, "speed", "torque", mid=False)
    ke = kin(T, 1.0, 2.0)
    def ev(s): return 0.85 if s < 0.35 else 0.85 * 0.35 / s
    if ke > 0.01:
        pts = [(x0 + w * (0.9 * ke * i / 160), y0 + h - ev(0.9 * ke * i / 160) * h) for i in range(161)]
        d.line(pts, fill=F(DRIVE, k), width=8, joint="curve")
    kp = kin(T, 3.4, 2.0)
    def ice(s):
        if s < 0.12: return -1
        return 0.5 * math.exp(-((s - 0.5) / 0.28) ** 2) + 0.05 - 1
    if kp > 0.01:
        pts = []
        for i in range(161):
            s = 0.12 + (0.9 - 0.12) * i / 160 * kp
            pts.append((x0 + w * s, y0 + h - (ice(s) + 1) * h))
        d.line(pts, fill=F(DIM, k), width=6)
    S.text(d, (x0 + 30, y0 + 40), "electric motor", 32, DRIVE, "Bold", "lm", k=ke)
    S.text(d, (x0 + w * 0.5, y0 + h * 0.72), "petrol engine", 32, DIM, "Bold", "lm", k=kp)
    S.pill(d, (1640, 340), "example shapes", 24, DIM, k)
    S.text(d, (1640, 480), "flat at first,", 32, DRIVE, "Bold", "mm", k=kin(T, 5.6))
    S.text(d, (1640, 525), "then power-limited", 32, DRIVE, "Bold", "mm", k=kin(T, 5.6))
    S.text(d, (1640, 620), "engine must idle", 32, DIM, "Bold", "mm", k=kin(T, 6.6))
    S.text(d, (1640, 665), "and needs gears", 32, DIM, "Bold", "mm", k=kin(T, 6.6))

def s_backemf(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 4 · TORQUE", "The motor pushes back", "A spinning motor also generates a voltage that opposes the battery. The faster it spins, the bigger it gets.", t, dur)
    k = kin(T, 0.2)
    spd = kin(T, 1.0, 5.0)
    x0, y0 = 220, 300
    S.text(d, (x0, y0), "motor speed", 32, TXT, "Bold", "lm", k=k)
    d.rectangle([x0, y0 + 30, x0 + 700, y0 + 80], outline=F(LINE, k), width=2)
    d.rectangle([x0, y0 + 30, x0 + 700 * spd, y0 + 80], fill=F(mix(BG, FIELD, 0.7), k))
    bars = [("battery voltage", 1.0, DRIVE), ("voltage the motor makes", 0.85 * spd, REGEN), ("left over to push current", 1.0 - 0.85 * spd, AMBER)]
    for i, (lab, v, col) in enumerate(bars):
        kk = kin(T, 1.6 + i * 0.8)
        y = 480 + i * 100
        S.text(d, (x0, y), lab, 30, col, "Bold", "lm", k=kk)
        d.rectangle([x0 + 420, y - 24, x0 + 420 + 600 * v, y + 24], fill=F(mix(BG, col, 0.75), kk))
    S.text(d, (1480, 470), "this is the same effect", 32, TXT, "Bold", "mm", k=kin(T, 5.0))
    S.text(d, (1480, 520), "that makes regen work", 32, REGEN, "Bold", "mm", k=kin(T, 5.0))
    S.text(d, (1480, 640), "at high speed, less push", 30, DIM, "Bold", "mm", k=kin(T, 6.0))

# ======================= chapter 5: wheels =======================
def gear(d, cx, cy, r, teeth, ang, col, k=1.0):
    if k <= 0.01: return
    pts = []
    for i in range(teeth * 2):
        a = ang + i * math.pi / teeth
        rr = r if i % 2 == 0 else r * 0.86
        pts += [polar(cx, cy, rr, a - math.pi / teeth * 0.4), polar(cx, cy, rr, a + math.pi / teeth * 0.4)]
    d.polygon(pts, fill=F(mix(BG, col, 0.45), k), outline=F(col, k))
    dot(d, cx, cy, r * 0.18, BG, k)

def s_gear(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 5 · WHEELS", "One gear, no gearbox", "The motor spins much faster than the wheels, so one fixed reduction gear slows it down, and multiplies the torque.", t, dur)
    k = kin(T, 0.2)
    a = T * 1.8
    gear(d, 520, 480, 70, 10, a, AMBER, k)
    gear(d, 830, 480, 240, 34, -a * 10 / 34 * 1.0, STEEL, k)
    S.text(d, (520, 600), "motor", 30, AMBER, "Bold", "mm", k=k)
    S.text(d, (830, 760), "to the wheels", 30, DIM, "Bold", "mm", k=k)
    rows = [("example ratio", "9 : 1", TXT, 1.4), ("at 100 km/h, wheels", "≈ 800 rpm", DRIVE, 2.6), ("motor", "≈ 7,200 rpm", AMBER, 3.6),
            ("torque at the wheels", "× 9 (minus losses)", GREEN, 4.8)]
    for i, (lab, val, col, st) in enumerate(rows):
        kk = kin(T, st)
        y = 330 + i * 95
        S.text(d, (1160, y), lab, 30, DIM, "Bold", "lm", k=kk)
        S.text(d, (1160, y + 40), val, 38, col, "Bold", "lm", k=kk)
    S.pill(d, (1400, 740), "no clutch, no gear changes", 26, AMBER, kin(T, 6.0))

def s_reverse(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 5 · WHEELS", "Reverse without a reverse gear", "Swap the order of two phases, A-B-C becomes A-C-B, and the field turns the other way. So does the motor.", t, dur)
    k = kin(T, 0.2)
    flip = kin(T, 4.0, 0.6)
    for side in (0, 1):
        kk = k if side == 0 else kin(T, 3.6)
        cx = 520 + side * 880
        stator(d, cx, 520, 200, kk, (0.4, 0.4, 0.4), show_labels=True, rin=135)
        direction = 1 if side == 0 else -1
        a = direction * T * 1.1
        vec(d, cx, 520, 115, a, FIELD, kk, 8)
        pts = [polar(cx, 520, 270, a0) for a0 in [math.radians(60 + direction * j * 3) for j in range(0, 20)]]
        d.line(pts, fill=F(FIELD, kk), width=6)
        S.arrow(d, pts[-2], pts[-1], FIELD, 6, kk)
        S.text(d, (cx, 800), "A → B → C : forward" if side == 0 else "A → C → B : reverse", 34, TXT if side == 0 else AMBER, "Bold", "mm", k=kk)

def s_efficiency(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 5 · WHEELS", "Little is wasted", "Inverter, motor and gear together often turn around nine tenths of the battery's energy into motion. The rest is heat.", t, dur)
    k = kin(T, 0.2)
    stages = [("battery", 100, DRIVE), ("inverter", 97, DRIVE), ("motor", 91, DRIVE), ("gear", 89, DRIVE)]
    x = 220
    for i, (lab, v, col) in enumerate(stages):
        kk = kin(T, 0.6 + i * 1.0)
        hgt = 4.2 * v
        y1 = 760; y0 = y1 - hgt
        d.rectangle([x, y0, x + 190, y1], fill=F(mix(BG, col, 0.6), kk), outline=F(col, kk), width=3)
        S.text(d, (x + 95, y0 - 30), f"{v}", 34, TXT, "Bold", "mm", mono=True, k=kk)
        S.text(d, (x + 95, 795), lab, 28, DIM, "Bold", "mm", k=kk)
        if i:
            S.text(d, (x - 40, y0 - 70), "heat", 24, RED, "Bold", "mm", k=kk)
            S.arrow(d, (x - 40, y0 - 10), (x - 40, y0 - 48), RED, 4, kk)
        x += 300
    S.pill(d, (1580, 340), "example numbers", 24, DIM, k)
    S.text(d, (1580, 470), "≈ 90 % reaches", 36, GREEN, "Bold", "mm", k=kin(T, 5.0))
    S.text(d, (1580, 520), "the wheels", 36, GREEN, "Bold", "mm", k=kin(T, 5.0))
    S.text(d, (1580, 640), "a petrol engine loses", 28, DIM, "Bold", "mm", k=kin(T, 6.2))
    S.text(d, (1580, 680), "most of its fuel energy as heat", 28, DIM, "Bold", "mm", k=kin(T, 6.2))

# ======================= chapter 6: lift off =======================
def s_liftoff(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 6 · LIFT OFF", "Now take your foot off", "The car is still rolling. The controller asks the motor for negative torque: instead of pushing, resist.", t, dur)
    k = kin(T, 0.2)
    lift = kin(T, 1.0, 1.5)
    pedal(d, 360, 700, 1 - lift, k, REGEN if lift > 0.5 else DRIVE)
    S.text(d, (420, 400), "pedal released", 32, REGEN, "Bold", "mm", k=lift)
    kc = kin(T, 2.6)
    S.box(d, (760, 320, 1160, 480), PANEL, PURPLE, 14, 4, kc)
    S.text(d, (960, 365), "Torque request", 34, TXT, "Bold", "mm", k=kc)
    tq = 120 - 180 * kin(T, 3.0, 2.0)
    S.text(d, (960, 435), f"{int(tq):+d} N·m", 40, REGEN if tq < 0 else DRIVE, "Bold", "mm", mono=True, k=kc)
    S.pill(d, (960, 520), "example values", 22, DIM, kc)
    km = kin(T, 4.2)
    car(d, 1460, 760, 0.6, km, wheel_ang=T * 2.0)
    S.arrow(d, (1640, 600), (1780, 600), TXT, 6, km)
    S.text(d, (1710, 560), "still moving", 26, TXT, "Bold", "mm", k=km)
    S.arrow(d, (1400, 640), (1260, 640), REGEN, 8, kin(T, 5.2))
    S.text(d, (1330, 600), "slow down", 26, REGEN, "Bold", "mm", k=kin(T, 5.2))

def s_generator(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 6 · LIFT OFF", "Every motor is a generator", "Now the wheels turn the motor. Magnets sweeping past the coils make a voltage in them. That's a generator.", t, dur)
    k = kin(T, 0.2)
    cx, cy, R = 560, 540, 260
    ang = T * 1.1
    stator(d, cx, cy, R, k, (0.15, 0.15, 0.15), show_labels=False)
    rotor_pm(d, cx, cy, 145, ang, k)
    S.text(d, (cx, cy + R + 50), "wheels turn the rotor", 30, TXT, "Bold", "mm", k=k)
    kp = kin(T, 2.0)
    x0, y0, w, h = 1020, 330, 760, 360
    axes(d, x0, y0, w, h, kp, "time", "voltage in coil A")
    sine_plot(d, x0, y0, w, h, lambda s: 0.8 * math.cos(2 * math.pi * 2.5 * s - ang), 0, kin(T, 2.2, 2.5), PA, kp, 6)
    S.text(d, (x0 + w / 2, y0 + h + 60), "moving magnet + coil = voltage (Faraday)", 32, REGEN, "Bold", "mm", k=kin(T, 5.0))

def s_regenflow(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 6 · LIFT OFF", "The inverter runs backwards", "The same six switches steer that current back into the battery as DC. Driving that current takes force, which slows the car.", t, dur)
    k = kin(T, 0.2)
    battery(d, 160, 440, 460, 540, k, 0.55 + 0.08 * kin(T, 2.0, 6.0), REGEN)
    block(d, 700, 380, 1060, 600, "INVERTER", "AC in, DC out", AMBER, k, 40)
    ring(d, 1360, 490, 100, STEEL, k, 8)
    S.text(d, (1360, 490), "motor", 30, TXT, "Bold", "mm", k=k)
    car(d, 1640, 800, 0.38, k, wheel_ang=T * 1.6)
    kf = kin(T, 1.4)
    flow(d, [(1530, 640), (1460, 560)], REGEN, T * 0.5, kf, 3, 7, 5, reverse=False)
    for i, col in enumerate((PA, PB, PC)):
        y = 450 + i * 40
        flow(d, [(1260, y), (1070, y)], col, T * 0.5 + i * 0.1, kf, 3, 6, 4)
    flow(d, [(690, 490), (470, 490)], REGEN, T * 0.5, kin(T, 2.4), 4, 9, 7)
    S.text(d, (580, 420), "charging", 30, REGEN, "Bold", "mm", k=kin(T, 2.4))
    S.text(d, (W // 2, 760), "the magnetic drag on the rotor is what slows you", 34, TXT, "Bold", "mm", k=kin(T, 4.8))

def s_energy(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 6 · LIFT OFF", "How much comes back?", "Friction brakes turn all of the car's movement energy into heat. Regen sends part of it back to the battery.", t, dur)
    k = kin(T, 0.2)
    S.pill(d, (420, 300), "example: 1,800 kg car at 50 km/h", 26, DIM, k)
    S.text(d, (420, 400), "½ m v²  ≈  174 kJ", 52, TXT, "Bold", "mm", mono=True, k=kin(T, 1.0))
    S.text(d, (420, 470), "≈ 0.05 kWh", 52, AMBER, "Bold", "mm", mono=True, k=kin(T, 2.0))
    S.text(d, (420, 560), "small for one stop,", 32, DIM, "Bold", "mm", k=kin(T, 3.0))
    S.text(d, (420, 605), "but city driving stops a lot", 32, DIM, "Bold", "mm", k=kin(T, 3.0))
    for i, (title, frac, col, lab, st) in enumerate((("friction brakes", 0.0, RED, "all heat", 3.8), ("regen", 0.6, REGEN, "part back to the battery", 5.0))):
        kk = kin(T, st)
        y = 330 + i * 230
        S.text(d, (900, y), title, 36, col, "Bold", "lm", k=kk)
        x0, x1 = 900, 1760
        d.rectangle([x0, y + 40, x1, y + 110], fill=F(mix(BG, RED, 0.45), kk))
        if frac: d.rectangle([x0, y + 40, x0 + (x1 - x0) * frac * kin(T, st + 0.5, 1.0), y + 110], fill=F(mix(BG, REGEN, 0.7), kk))
        S.text(d, (x1, y + 150), lab, 28, col, "Bold", "rm", k=kk)
    S.text(d, (1330, 790), "some is always lost as heat on the way", 26, DIM, "Bold", "mm", k=kin(T, 6.4))

def s_blend(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 6 · LIFT OFF", "Blending with the brakes", "Press the brake pedal lightly, and most cars slow you with regen first. Press harder, and the friction brakes join in.", t, dur)
    k = kin(T, 0.2)
    x0, y0, w, h = 260, 300, 1100, 420
    axes(d, x0, y0, w, h, k, "how hard you brake", "braking force", mid=False)
    u = kin(T, 1.0, 4.0)
    cap = 0.45
    n = 24
    for i in range(int(n * u)):
        s = (i + 0.5) / n
        need = s
        rg = min(need, cap)
        fr = need - rg
        bx = x0 + 20 + i * (w - 40) / n
        bw = (w - 40) / n - 8
        d.rectangle([bx, y0 + h - rg * h * 0.95, bx + bw, y0 + h], fill=F(mix(BG, REGEN, 0.75), k))
        if fr > 0: d.rectangle([bx, y0 + h - need * h * 0.95, bx + bw, y0 + h - rg * h * 0.95], fill=F(mix(BG, RED, 0.75), k))
    S.text(d, (1600, 380), "regen", 36, REGEN, "Bold", "mm", k=kin(T, 2.0))
    S.text(d, (1600, 470), "friction brakes", 36, RED, "Bold", "mm", k=kin(T, 4.0))
    S.pill(d, (1600, 580), "example split", 24, DIM, k)
    S.text(d, (1600, 680), "the friction brakes", 28, TXT, "Bold", "mm", k=kin(T, 5.6))
    S.text(d, (1600, 720), "are always there", 28, TXT, "Bold", "mm", k=kin(T, 5.6))

def s_limits(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 6 · LIFT OFF", "When regen can't help", "Regen is limited when the battery is full or cold, near a stop, and in an emergency stop. Then the friction brakes do the work.", t, dur)
    cards = [("Battery full", "nowhere to put the energy", 0.4), ("Battery cold", "it can only take charge slowly", 1.4),
             ("Nearly stopped", "little speed, little energy left", 2.4), ("Emergency stop", "needs more force than regen can give", 3.4)]
    for i, (a, b, st) in enumerate(cards):
        kk = kin(T, st)
        col, row = i % 2, i // 2
        x, y = 190 + col * 800, 280 + row * 250
        S.box(d, (x, y, x + 740, y + 200), PANEL, RED, 16, 3, kk)
        S.text(d, (x + 40, y + 70), a, 40, TXT, "Bold", "lm", k=kk)
        S.text(d, (x + 40, y + 135), b, 30, DIM, "Bold", "lm", k=kk)
        cross(d, x + 670, y + 70, 22, RED, kk)

# ======================= recap and end =======================
def s_recap(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "RECAP", "Press, then lift", "Pedal asks for torque. Inverter makes three-phase AC. The field turns, the rotor follows. Lift off, and it all runs in reverse.", t, dur)
    steps = [("pedal", "torque request", BLUE), ("inverter", "DC → 3 × AC", DRIVE), ("field", "rotates", FIELD),
             ("rotor", "follows", PURPLE), ("gear", "to the wheels", TXT)]
    for i, (a, b, col) in enumerate(steps):
        kk = kin(T, 0.4 + i * 0.7)
        x = 140 + i * 340
        S.box(d, (x, 330, x + 290, 470), PANEL, col, 16, 3, kk)
        S.text(d, (x + 145, 380), a, 34, TXT, "Bold", "mm", k=kk)
        S.text(d, (x + 145, 425), b, 26, DIM, "Bold", "mm", k=kk)
        if i: S.arrow(d, (x - 46, 400), (x - 6, 400), DRIVE, 5, kk)
    kr = kin(T, 4.4)
    flow(d, [(1580, 540), (1580, 600), (300, 600), (300, 540)], REGEN, T * 0.3, kr, 10, 8, 5)
    S.text(d, (W // 2, 660), "lift off: the motor generates, the inverter charges the battery", 34, REGEN, "Bold", "mm", k=kr)

def s_end(d, t, dur):
    T = tl(t, dur)
    k = kin(T, 0.3, 1.0)
    S.text(d, (W // 2, 400), "NEXT EPISODE", 34, CYAN, "Bold", "mm", k=k)
    S.text(d, (W // 2, 500), "How does face unlock", 68, TXT, "Bold", "mm", k=k)
    S.text(d, (W // 2, 590), "recognise you?", 68, TXT, "Bold", "mm", k=k)
    S.text(d, (W // 2, 740), "Subscribe so you don't miss it", 36, DIM, "Medium", "mm", k=kin(T, 2.0, 1.0))

SCENES = [("01_hook", s_hook, 8), ("02_cover", s_cover, 8),
          ("03_pedal", s_pedal, 8), ("04_request", s_request, 8),
          ("05_battery", s_battery, 8), ("06_needac", s_needac, 8), ("07_bridge", s_bridge, 8), ("08_pwm", s_pwm, 8), ("09_threephase", s_threephase, 8),
          ("10_stator", s_stator, 8), ("11_rotor", s_rotor, 8), ("12_induction", s_induction, 8), ("13_position", s_position, 8),
          ("14_knobs", s_knobs, 8), ("15_curve", s_curve, 8), ("16_backemf", s_backemf, 8),
          ("17_gear", s_gear, 8), ("18_reverse", s_reverse, 8), ("19_efficiency", s_efficiency, 8),
          ("20_liftoff", s_liftoff, 8), ("21_generator", s_generator, 8), ("22_regenflow", s_regenflow, 8), ("23_energy", s_energy, 8),
          ("24_blend", s_blend, 8), ("25_limits", s_limits, 8),
          ("26_recap", s_recap, 8), ("27_end", s_end, 6)]

NARRATION = {
 "01_hook": "An electric car has no gearbox to shift, no clutch, and no engine idling at the lights. Just a battery, a box of switches, and a motor. And when you lift your foot off the pedal, that same motor turns around and starts charging the battery.",
 "02_cover": "So let's follow one press of the pedal, from your foot all the way to the road. We'll see how a battery's direct current becomes a spinning magnetic field, why the car pulls so hard from a standstill, and then lift off, and follow the energy back again.",
 "03_pedal": "Step one: press. In an electric car, the accelerator pedal isn't connected to anything mechanical. It's a sensor. In fact, it's usually two sensors, measuring the same pedal position. The car checks that they agree, so a single faulty sensor can't make the car lurch forward.",
 "04_request": "That pedal position becomes a request for torque, a twisting force. The car's computer decides how much push you're asking for, then checks the limits. How much power can the battery give right now? Is the motor getting hot? Is a wheel starting to slip? The answer is a torque target.",
 "05_battery": "Step two: D C to A C. The battery pack is made of many lithium-ion cells, wired in series and in parallel, giving several hundred volts. Many cars use around four hundred volts, and some newer ones around eight hundred. Either way, it's direct current: steady, and flowing one way.",
 "06_needac": "But the motors in most electric cars don't run on steady direct current. They need three alternating currents, rising and falling, each a third of a cycle behind the next. And the timing of those waves sets the motor's speed. The box that makes them is called the inverter.",
 "07_bridge": "Inside the inverter are six power transistors, used as switches, arranged in three pairs. Each pair feeds one of the motor's three wires. Turn on the top switch, and that wire connects to battery plus. Turn on the bottom one, and it connects to minus. Never both at once.",
 "08_pwm": "But a switch is only on or off. So how do you make a smooth wave? By switching thousands of times a second. Stay on for most of each tiny slot, and the average voltage is high. Stay on briefly, and it's low. Vary that smoothly, and the average traces out a wave. It's the same P W M trick that dims an LED.",
 "09_threephase": "Do the same on all three wires, with each wave a third of a cycle behind the last, and you have three-phase alternating current. Make the waves repeat faster, and the motor spins faster. Make them bigger, and more current flows.",
 "10_stator": "Step three: spin. Those three currents flow into coils of copper wire, spaced evenly around the inside of the motor. This part is called the stator, because it stays still. Each coil makes its own magnetic field. Added together, they make one strong field. And as the currents rise and fall in turn, that field rotates, even though nothing is moving.",
 "11_rotor": "In the middle sits the rotor, the part that turns. In many electric cars, it carries strong permanent magnets. The rotating field pulls those magnets around, a bit like a compass needle chasing a magnet you move in a circle. The rotor turns in step with the field, so this is called a synchronous motor.",
 "12_induction": "Some electric cars use a different design, called an induction motor, with no magnets in the rotor at all. Instead, it has metal bars. As the field sweeps past them, it induces currents in the bars, and those currents get dragged along by the field. This rotor always lags slightly behind the field. That lag is called slip.",
 "13_position": "For the most push, timing matters. So a sensor reports exactly where the rotor is, many thousands of times a second. The controller uses that angle to keep the field pointing just ahead of the rotor's magnets, at the angle that gives the most torque. Get the timing wrong, and current is wasted as heat.",
 "14_knobs": "Step four: torque. So the inverter has two knobs. The frequency of the waves, how quickly they repeat, sets how fast the motor spins. And the size of the current sets how hard it pushes. Press the pedal further, and the controller turns up the current.",
 "15_curve": "And here's why electric cars feel so quick off the line. An electric motor can deliver its full torque from zero speed. A petrol engine makes almost no torque at very low revs, so it has to keep idling, and it needs a clutch and gears to get going. At higher speeds, the electric motor's torque falls, because its power is limited.",
 "16_backemf": "There's a second reason torque falls at speed. A spinning motor also acts as a generator, making its own voltage that opposes the battery. It's often called back E M F. The faster the motor spins, the bigger that voltage, and the less is left over to push current in. Remember this effect. It's about to become very useful.",
 "17_gear": "Step five: the wheels. The motor spins much faster than the wheels, so a single fixed gear slows it down, and multiplies the torque. With an example ratio of nine to one, at a hundred kilometres per hour the wheels turn about eight hundred times a minute, and the motor about seven thousand two hundred. No gear changes needed.",
 "18_reverse": "So how does an electric car reverse, with no reverse gear? It just swaps the order of two phases. A, B, C becomes A, C, B. The magnetic field now rotates the other way, and so does the motor. Reverse is just a change in the inverter's timing.",
 "19_efficiency": "And very little is wasted along the way. The inverter, the motor and the gear each lose a few percent as heat. Together, they often turn around nine tenths of the energy drawn from the battery into motion. A petrol engine, by comparison, loses most of its fuel's energy as heat.",
 "20_liftoff": "Step six: lift off. Now take your foot off the pedal. The car is still rolling forward, carrying a lot of energy. The controller now asks the motor for negative torque. Instead of pushing the car forward, it should resist, and slow the car down.",
 "21_generator": "Remember back E M F? Every motor is also a generator. Now the wheels are turning the motor, so the rotor's magnets keep sweeping past the stator coils. A moving magnet near a coil induces a voltage in it. That's Faraday's law, and it's how power stations make electricity too.",
 "22_regenflow": "The inverter now works in reverse. The same six switches are timed so that current flows out of the motor, and back into the battery as direct current. And here's the clever part. Driving that current takes force. That magnetic drag on the rotor is exactly what slows the car down. That's regenerative braking.",
 "23_energy": "How much comes back? Take an example car of eighteen hundred kilograms at fifty kilometres per hour. Its movement energy, one half m v squared, is about a hundred and seventy four kilojoules. Friction brakes turn all of it into heat. Regen sends part of it back to the battery, though some is always lost on the way. Stop-start city driving gains the most.",
 "24_blend": "What about the brake pedal? In many cars, a light press is handled mostly by regen, and the friction brakes stay idle. Press harder, and the car blends in the friction brakes to add the extra force. The driver just feels one smooth brake, and the friction brakes are always ready.",
 "25_limits": "Regen can't always help, though. When the battery is full, there's nowhere to put the energy. When it's cold, it can only accept charge slowly. Near a stop, there's little movement energy left to recover. And an emergency stop needs more force than regen alone can give. In all of these, the friction brakes do the work.",
 "26_recap": "Let's recap. The pedal asks for torque. The inverter's six switches turn the battery's direct current into three-phase alternating current. The coils make a rotating field, and the rotor follows it. A single gear drives the wheels. Lift your foot, and it all runs in reverse: the motor generates, and the inverter charges the battery.",
 "27_end": "Next episode: how does face unlock recognise you? Subscribe so you don't miss it.",
}
OUTPUT = "how_ev_motors_and_regen_work_ep31_narrated.mp4"

def render(name, fn, dur): S.render_to("ep31", name, fn, dur)

if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(S.preview("ep31", SCENES))
