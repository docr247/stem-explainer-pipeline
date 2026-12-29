"""Tech 101, episode 58: How does a drone hover and stay steady in the wind?
(four propellers spinning in opposite directions, tilting to move, gyroscope and accelerometer,
and a control loop that corrects hundreds of times a second)
Style: blueprint. Format: what-happens-if (follow one gust of wind through the system).
All drawings are generic: no real drone, brand or product photo.
Numbers are worked examples, computed below where they appear on screen."""
import math, sys
import numpy as np
import style
from style import clamp, prog, mix

S = style.get("blueprint")
W, H, FPS = S.W, S.H, S.FPS
VOICE, SPEED, LANG = S.VOICE, S.SPEED, S.LANG
BG, PANEL, LINE, TXT, DIM = S.BG, S.PANEL, S.LINE, S.TXT, S.DIM
CYAN, AMBER, GREEN, RED, PURPLE, BLUE = S.ACCENT, S.HILITE, S.GOOD, S.BAD, S.EXTRA, S.BLUE
F = S.fade

# one colour per idea, the same in every scene
FRAME = (168, 178, 196)        # the drone's body and arms
CW = CYAN                      # propellers spinning clockwise (seen from above)
CCW = AMBER                    # propellers spinning anticlockwise
THRUST = GREEN                 # thrust
WEIGHT = RED                   # weight / gravity
WIND = (150, 200, 255)         # wind and gusts
GYRO = PURPLE                  # gyroscope
ACC = BLUE                     # accelerometer
POS = GREEN                    # position sensing

BASE = 10.0
def tl(t, dur): return t * BASE / max(dur, 1e-6)
def kin(T, a, d=0.5): return prog(T, a, a + d)

# ---------------- worked numbers (shown on screen) ----------------
G = 9.81
MASS = 1.0                                  # example drone: 1 kg
WEIGHT_N = MASS * G                         # 9.81 N
PER_MOTOR = WEIGHT_N / 4                    # 2.45 N each
TILT = 20.0                                 # example tilt
TILT_EXTRA = 1 / math.cos(math.radians(TILT)) - 1          # +6.4 % thrust to hold height
TILT_ACC = G * math.tan(math.radians(TILT))                # 3.57 m/s^2 sideways
SPEED_FOR_10PC = math.sqrt(1.10) - 1                       # +4.9 % speed for +10 % thrust
DRAG = 2.0                                  # example steady wind drag on the drone, N
LEAN = math.degrees(math.atan(DRAG / WEIGHT_N))            # 11.5 degrees
BIAS = 0.5                                  # example gyro bias, deg/s
assert abs(PER_MOTOR - 2.45) < 0.01 and abs(TILT_EXTRA - 0.064) < 0.001 and abs(TILT_ACC - 3.57) < 0.01
assert abs(LEAN - 11.5) < 0.1 and abs(SPEED_FOR_10PC - 0.049) < 0.001

# ---------------- drawing helpers ----------------
def dot(d, x, y, r, col, k=1.0):
    if k > 0.01: d.ellipse([x - r, y - r, x + r, y + r], fill=F(col, k))

def ring(d, x, y, r, col, k=1.0, width=4):
    if k > 0.01: d.ellipse([x - r, y - r, x + r, y + r], outline=F(col, k), width=width)

def tx(d, x, y, s, size=30, col=TXT, k=1.0, w="Bold", a="mm", mono=False): S.text(d, (x, y), s, size, col, w, a, mono, k)

def card(d, x0, y0, x1, y1, col, k=1.0): S.box(d, (x0, y0, x1, y1), PANEL, col, 18, 4, k)

def check(d, x, y, s, col, k=1.0, width=8):
    if k > 0.01: d.line([x - s, y, x - s * 0.3, y + s * 0.7, x + s, y - s * 0.8], fill=F(col, k), width=width, joint="curve")

def cross(d, x, y, s, col, k=1.0, width=8):
    if k > 0.01:
        d.line([x - s, y - s, x + s, y + s], fill=F(col, k), width=width)
        d.line([x - s, y + s, x + s, y - s], fill=F(col, k), width=width)

def label(d, a, b, s, col, k, size=28, anchor="lm"):
    if k <= 0.01: return
    S.line(d, [a, b], mix(BG, col, 0.6), 2, k)
    dot(d, a[0], a[1], 5, col, k)
    off = 12 if anchor == "lm" else -12
    tx(d, b[0] + off, b[1], s, size, col, k, "SemiBold", anchor)

def spin_arrow(d, x, y, r, cw, col, k=1.0, width=4):
    """Curved arrow round a rotor: clockwise or anticlockwise as seen on screen (from above)."""
    if k <= 0.01: return
    a0, a1 = (-150, 60) if cw else (120, 330)
    d.arc([x - r, y - r, x + r, y + r], a0, a1, fill=F(col, k), width=width)
    th = math.radians(a1 if cw else a0)
    px, py = x + r * math.cos(th), y + r * math.sin(th)
    tdx, tdy = (-math.sin(th), math.cos(th)) if cw else (math.sin(th), -math.cos(th))
    hl = 16
    nx, ny = -tdy, tdx
    d.polygon([(px + tdx * hl, py + tdy * hl), (px + nx * hl * 0.6, py + ny * hl * 0.6), (px - nx * hl * 0.6, py - ny * hl * 0.6)], fill=F(col, k))

# order of motors everywhere: front-left, front-right, rear-right, rear-left
MOTORS = ["front-left", "front-right", "rear-right", "rear-left"]
DIRS = [True, False, True, False]          # clockwise? diagonal pairs spin the same way

def top_drone(d, cx, cy, s, k, t, speeds=(1, 1, 1, 1), yaw=0.0, arrows=True, front=True, glow=None):
    """Quadcopter seen from above (X layout). s = centre-to-motor distance. speeds scale blade spin and disc glow."""
    if k <= 0.01: return []
    pos = []
    for i, base in enumerate((-135, -45, 45, 135)):
        a = math.radians(base) + yaw
        pos.append((cx + s * math.cos(a), cy + s * math.sin(a)))
    for (x, y) in pos:
        d.line([cx, cy, x, y], fill=F(FRAME, k), width=max(8, int(s * 0.09)))
    rr = s * 0.55
    for i, (x, y) in enumerate(pos):
        col = CW if DIRS[i] else CCW
        sp = speeds[i]
        g = 0.18 + 0.25 * clamp((sp - 0.6) / 0.8) if glow is None else glow[i]
        d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=F(mix(PANEL, col, g), k), outline=F(col, k), width=3)
        ang = (1 if DIRS[i] else -1) * t * 9.0 * sp + i
        for j in range(2):
            b = ang + j * math.pi
            d.line([x - rr * 0.9 * math.cos(b), y - rr * 0.9 * math.sin(b), x + rr * 0.9 * math.cos(b), y + rr * 0.9 * math.sin(b)],
                   fill=F(mix(PANEL, TXT, 0.75), k), width=6)
        dot(d, x, y, rr * 0.16, mix(PANEL, TXT, 0.85), k)
        if arrows: spin_arrow(d, x, y, rr + 16, DIRS[i], col, k, 4)
    # body
    bs = s * 0.32
    pts = []
    for a0 in (-135, -45, 45, 135):
        a = math.radians(a0) + yaw
        pts.append((cx + bs * math.cos(a), cy + bs * math.sin(a)))
    d.polygon(pts, fill=F(mix(PANEL, FRAME, 0.55), k), outline=F(FRAME, k))
    if front:
        a = yaw - math.pi / 2
        fx, fy = cx + bs * 0.75 * math.cos(a), cy + bs * 0.75 * math.sin(a)
        d.polygon([(fx + 14 * math.cos(a), fy + 14 * math.sin(a)),
                   (fx + 12 * math.cos(a + 2.3), fy + 12 * math.sin(a + 2.3)),
                   (fx + 12 * math.cos(a - 2.3), fy + 12 * math.sin(a - 2.3))], fill=F(TXT, k))
    return pos

def side_drone(d, cx, cy, a_deg, k, t=0.0, L=230, thrust=None, tcol=THRUST, scale=1.0, tlen=130, body=True):
    """Quadcopter seen from the side (two of its rotors). a_deg > 0 tips the right side down.
    thrust = (left, right) arrow scales. Returns a function mapping body coords to screen coords."""
    a = math.radians(a_deg)
    ca, sa = math.cos(a), math.sin(a)
    def P(x, y): return (cx + (x * ca - y * sa) * scale, cy + (x * sa + y * ca) * scale)
    if k <= 0.01: return P
    d.line([P(-L, 0), P(L, 0)], fill=F(FRAME, k), width=int(12 * scale))
    if body:
        d.polygon([P(-70, -22), P(70, -22), P(80, 26), P(-80, 26)], fill=F(mix(PANEL, FRAME, 0.55), k), outline=F(FRAME, k))
        d.line([P(-40, 26), P(-60, 70)], fill=F(FRAME, k), width=int(6 * scale))
        d.line([P(40, 26), P(60, 70)], fill=F(FRAME, k), width=int(6 * scale))
    pr = 120
    for sx in (-1, 1):
        d.polygon([P(sx * L - 16, -8), P(sx * L + 16, -8), P(sx * L + 16, -40), P(sx * L - 16, -40)], fill=F(mix(PANEL, TXT, 0.7), k))
        # spinning prop: a blurred bar that pulses in length
        ph = abs(math.cos(t * 23 + sx))
        w = pr * (0.55 + 0.45 * ph)
        d.line([P(sx * L - pr, -46), P(sx * L + pr, -46)], fill=F(mix(PANEL, TXT, 0.3), k), width=int(5 * scale))
        d.line([P(sx * L - w, -46), P(sx * L + w, -46)], fill=F(mix(PANEL, TXT, 0.8), k), width=int(7 * scale))
    if thrust:
        for sx, sc in zip((-1, 1), thrust):
            if sc > 0.01: S.arrow(d, P(sx * L, -56), P(sx * L, -56 - tlen * sc), tcol, int(6 * scale), k)
    return P

def bars(d, x0, y0, vals, cols, labels, k, w=70, gap=40, hmax=220, vmax=1.5):
    """Vertical bars (motor speeds etc.). y0 is the baseline."""
    if k <= 0.01: return
    for i, (v, c, s) in enumerate(zip(vals, cols, labels)):
        x = x0 + i * (w + gap)
        h = hmax * clamp(v / vmax)
        d.rectangle([x, y0 - hmax, x + w, y0], outline=F(mix(BG, LINE, 0.8), k), width=2)
        d.rectangle([x + 4, y0 - h, x + w - 4, y0 - 2], fill=F(mix(PANEL, c, 0.75), k))
        tx(d, x + w / 2, y0 + 30, s, 24, c, k, "SemiBold")

def wind_arrows(d, x0, y0, x1, y1, t, k, n=5, speed=420, col=WIND, length=90, rows=4):
    if k <= 0.01: return
    span = x1 - x0
    for j in range(rows):
        y = y0 + (y1 - y0) * (j + 0.5) / rows
        for i in range(n):
            x = x0 + ((i * span / n + t * speed + j * 57) % span)
            S.arrow(d, (x, y), (min(x1, x + length), y), mix(BG, col, 0.85), 4, k)

def plot(d, x0, y0, w, h, ys, lo, hi, col, k, upto=1.0, width=4):
    if k <= 0.01: return
    n = max(2, int(len(ys) * clamp(upto)))
    pts = [(x0 + w * i / (len(ys) - 1), y0 + h - h * clamp((ys[i] - lo) / (hi - lo), -0.05, 1.05)) for i in range(n)]
    d.line(pts, fill=F(col, k), width=width, joint="curve")

def axes(d, x0, y0, w, h, k, zero=None, lo=None, hi=None, xlabel="time", ylabel="tilt"):
    if k <= 0.01: return
    d.rectangle([x0, y0, x0 + w, y0 + h], outline=F(LINE, k), width=2)
    if zero is not None:
        yz = y0 + h - h * (zero - lo) / (hi - lo)
        for xx in range(int(x0), int(x0 + w), 26): d.line([xx, yz, xx + 13, yz], fill=F(DIM, k), width=2)
    tx(d, x0 + w - 10, y0 + h + 28, xlabel + " →", 24, DIM, k, "Medium", "rm")
    tx(d, x0 + 14, y0 + 24, ylabel, 24, DIM, k, "Medium", "lm")

# ---------------- simulations (used for the plots; illustrative units) ----------------
def sim_pid(kp, kd, ki, gust=None, steady=0.0, T=3.0, dt=0.002, t_on=0.3):
    """Tilt angle of a simple model: angular acceleration = control + disturbance.
    gust: (strength, length) pulse; steady: constant push starting at t_on."""
    th, om, integ, out = 0.0, 0.0, 0.0, []
    for i in range(int(T / dt)):
        tt = i * dt
        dist = 0.0
        if gust and t_on <= tt < t_on + gust[1]: dist += gust[0]
        if tt >= t_on: dist += steady
        err = -th
        integ += err * dt
        u = kp * err - kd * om + ki * integ
        om += (u + dist) * dt
        th += om * dt
        out.append(th)
    return np.array(out[::5])

P_ONLY = sim_pid(60, 0, 0, gust=(300, 0.12))
PD = sim_pid(60, 11, 0, gust=(300, 0.12))
PD_STEADY = sim_pid(60, 11, 0, steady=60, T=3.0)
PID_STEADY = sim_pid(60, 11, 120, steady=60, T=3.0)

def sim_fusion(T=60.0, dt=0.05, seed=4):
    """A drone held level (true tilt 0) with a few small wobbles. Gyro has a bias; accel is noisy."""
    rng = np.random.default_rng(seed)
    n = int(T / dt)
    tt = np.arange(n) * dt
    true = 4 * np.sin(tt * 0.9) * np.exp(-((tt - 20) / 6) ** 2) + 3 * np.sin(tt * 1.3) * np.exp(-((tt - 42) / 5) ** 2)
    rate = np.gradient(true, dt) + BIAS
    gyro = np.cumsum(rate) * dt
    acc = true + rng.normal(0, 3.0, n)
    fused = np.zeros(n); a = 0.98
    for i in range(1, n):
        fused[i] = a * (fused[i - 1] + rate[i] * dt) + (1 - a) * acc[i]
    return true, gyro, acc, fused
F_TRUE, F_GYRO, F_ACC, F_FUSED = sim_fusion()

# ======================= chapter 0 =======================
def s_hook(d, t, dur):
    T = tl(t, dur)
    k = kin(T, 0.1)
    wobble = 6 * math.sin(t * 2.3) * math.exp(-((T - 4.5) / 2.5) ** 2) + 3 * math.sin(t * 5.1) * kin(T, 2.0)
    side_drone(d, 660, 560, wobble, k, t, thrust=(1 + wobble / 30, 1 - wobble / 30))
    wind_arrows(d, 90, 380, 290, 760, t, kin(T, 2.0), n=3, length=60)
    tx(d, 190, 330, "gusts", 28, WIND, kin(T, 2.0), "SemiBold")
    k2 = kin(T, 3.2)
    card(d, 1100, 300, 1800, 470, AMBER, k2)
    tx(d, 1450, 350, "looks still...", 36, TXT, k2, "SemiBold")
    tx(d, 1450, 415, "but it is never still", 36, AMBER, kin(T, 4.0))
    k3 = kin(T, 5.2)
    card(d, 1100, 510, 1800, 700, CYAN, k3)
    tx(d, 1450, 560, "its controller corrects", 34, TXT, k3, "SemiBold")
    tx(d, 1450, 615, "hundreds of times", 40, CYAN, k3)
    tx(d, 1450, 665, "every second", 34, TXT, k3, "SemiBold")
    S.chrome(d, "", "", "A hovering drone isn't sitting still. It's catching itself, hundreds of times a second.", t, dur)

def s_follow(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "", "Follow one gust of wind", "We'll follow one gust, from the moment it hits, to the drone holding its spot again.", t, dur)
    steps = [("1", "Staying up", THRUST), ("2", "Not spinning", CCW), ("3", "Tilting", CYAN), ("4", "The gust hits", WIND), ("5", "Catching itself", GYRO), ("6", "Holding its spot", POS)]
    for i, (n, s, c) in enumerate(steps):
        kk = kin(T, 0.6 + i * 0.9)
        x = 130 + i * 280
        card(d, x, 380, x + 250, 640, c, kk)
        dot(d, x + 125, 460, 42, c, kk); tx(d, x + 125, 460, n, 44, BG, kk, "Black")
        for j, ln in enumerate(style.wrap(s, 10)): tx(d, x + 125, 560 + j * 44, ln, 32, TXT, kk, "SemiBold")
        if i < 5: S.arrow(d, (x + 252, 510), (x + 278, 510), DIM, 4, kin(T, 1.0 + i * 0.9))
    wind_arrows(d, 130, 690, 1790, 760, t, kin(T, 6.0), n=8, rows=1, length=80)

# ======================= 1: staying up =======================
def s_props(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 1 · STAYING UP", "Four propellers push air down", "Each propeller throws air downwards. Push air down, and the air pushes the propeller up: thrust.", t, dur)
    k = kin(T, 0.2)
    P = side_drone(d, 560, 480, 0, k, t, thrust=(kin(T, 2.4), kin(T, 2.4)))
    kd = kin(T, 1.2)
    for sx in (-1, 1):
        for j in range(3):
            x = 560 + sx * 230 + (j - 1) * 70
            ph = (t * 1.4 + j * 0.33) % 1.0
            y = 560 + ph * 230
            S.arrow(d, (x, y), (x, y + 60), mix(BG, WIND, 0.9 * (1 - ph * 0.6)), 4, kd)
    tx(d, 560, 860 - 30, "air pushed down", 28, WIND, kd, "SemiBold")
    tx(d, 560, 250, "thrust", 30, THRUST, kin(T, 2.4), "SemiBold")
    k2 = kin(T, 3.6)
    card(d, 1060, 300, 1800, 470, THRUST, k2)
    tx(d, 1430, 350, "faster spin = more thrust", 34, THRUST, k2, "SemiBold")
    tx(d, 1430, 410, "roughly speed squared", 30, TXT, k2, "Medium")
    k3 = kin(T, 5.0)
    card(d, 1060, 510, 1800, 680, CYAN, k3)
    tx(d, 1430, 560, "double the speed", 30, DIM, k3, "Medium")
    tx(d, 1430, 620, "≈ four times the thrust", 38, CYAN, k3, "Bold")
    k4 = kin(T, 6.4)
    card(d, 1060, 720, 1800, 840, AMBER, k4)
    tx(d, 1430, 760, f"+10% thrust needs only ≈ +{SPEED_FOR_10PC * 100:.0f}% speed", 30, AMBER, k4, "SemiBold")
    tx(d, 1430, 805, "fixed propellers: only the speed changes", 24, DIM, k4, "Medium")

def s_hover(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 1 · STAYING UP", "Hover: thrust = weight", "To hover, the four thrusts add up to exactly the drone's weight. A 1 kg drone needs about 2.5 newtons per motor.", t, dur)
    k = kin(T, 0.2)
    side_drone(d, 520, 540, 0, k, t, thrust=(0.9, 0.9))
    kw = kin(T, 1.4)
    S.arrow(d, (520, 600), (520, 800), WEIGHT, 8, kw)
    tx(d, 560, 790, "weight", 30, WEIGHT, kw, "SemiBold", "lm")
    tx(d, 520, 280, "thrust up", 30, THRUST, kin(T, 0.8), "SemiBold")
    rows = [("example drone", f"{MASS:.0f} kg", TXT, 2.4), ("weight  (1 kg × 9.81)", f"≈ {WEIGHT_N:.1f} N", WEIGHT, 3.4),
            ("each of 4 motors", f"≈ {PER_MOTOR:.2f} N", THRUST, 4.6), ("that's like lifting", "≈ 250 g each", THRUST, 5.6)]
    for i, (a, b, c, st) in enumerate(rows):
        kk = kin(T, st)
        y = 290 + i * 128
        card(d, 1000, y, 1800, y + 104, c, kk)
        tx(d, 1040, y + 52, a, 30, DIM, kk, "Medium", "lm")
        tx(d, 1760, y + 52, b, 38, c, kk, "Bold", "rm")
    S.pill(d, (1400, 830), "more thrust: climb · less: descend", 24, DIM, kin(T, 7.0))

# ======================= 2: not spinning =======================
def s_torque(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 2 · NOT SPINNING", "Every propeller twists the drone", "Air resists the spinning blades, so each motor twists the body the opposite way. One rotor alone would spin the drone.", t, dur)
    k = kin(T, 0.2)
    cx, cy = 520, 560
    body_rot = -kin(T, 3.0, 5.0) * 4.0
    # one rotor on a stick: body turns the opposite way
    rr = 150
    d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=F(mix(PANEL, CW, 0.2), k), outline=F(CW, k), width=3)
    ang = t * 9.0
    for j in range(2):
        b = ang + j * math.pi
        d.line([cx - rr * 0.9 * math.cos(b), cy - rr * 0.9 * math.sin(b), cx + rr * 0.9 * math.cos(b), cy + rr * 0.9 * math.sin(b)], fill=F(mix(PANEL, TXT, 0.75), k), width=7)
    spin_arrow(d, cx, cy, rr + 18, True, CW, k, 5)
    tx(d, cx, cy - rr - 110, "propeller: clockwise", 28, CW, k, "SemiBold")
    # the body: a bar under the rotor that rotates the other way
    kb = kin(T, 1.8)
    L = 230
    bx0, by0 = cx + L * math.cos(body_rot), cy + L * math.sin(body_rot)
    bx1, by1 = cx - L * math.cos(body_rot), cy - L * math.sin(body_rot)
    d.line([bx0, by0, bx1, by1], fill=F(FRAME, kb), width=16)
    dot(d, cx, cy, 26, mix(PANEL, TXT, 0.85), kb)
    spin_arrow(d, cx, cy, rr + 70, False, RED, kin(T, 2.4), 5)
    tx(d, cx, cy + rr + 110, "body: twisted anticlockwise", 28, RED, kin(T, 2.4), "SemiBold")
    k2 = kin(T, 3.6)
    card(d, 1060, 320, 1800, 500, TXT, k2)
    tx(d, 1430, 370, "the blades drag on the air", 32, TXT, k2, "SemiBold")
    tx(d, 1430, 430, "the motor pushes back on the body", 28, DIM, k2, "Medium")
    k3 = kin(T, 5.4)
    card(d, 1060, 540, 1800, 720, RED, k3)
    tx(d, 1430, 590, "push one way, get twisted", 32, RED, k3, "SemiBold")
    tx(d, 1430, 650, "the other way (Newton's third law)", 28, DIM, k3, "Medium")

def s_pairs(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 2 · NOT SPINNING", "Two spin one way, two the other", "Diagonal pairs spin in opposite directions. At equal speeds, their twists cancel out, and the drone holds its heading.", t, dur)
    k = kin(T, 0.2)
    top_drone(d, 560, 580, 200, k, t)
    k2 = kin(T, 1.6)
    card(d, 1060, 300, 1800, 440, CW, k2)
    tx(d, 1100, 345, "clockwise pair", 34, CW, k2, "Bold", "lm")
    tx(d, 1100, 400, "front-left + rear-right", 28, DIM, k2, "Medium", "lm")
    k3 = kin(T, 2.8)
    card(d, 1060, 480, 1800, 620, CCW, k3)
    tx(d, 1100, 525, "anticlockwise pair", 34, CCW, k3, "Bold", "lm")
    tx(d, 1100, 580, "front-right + rear-left", 28, DIM, k3, "Medium", "lm")
    k4 = kin(T, 4.4)
    card(d, 1060, 660, 1800, 800, GREEN, k4)
    tx(d, 1430, 705, "equal speeds: twists cancel", 34, GREEN, k4, "SemiBold")
    tx(d, 1430, 760, "no spin, steady heading", 28, DIM, k4, "Medium")
    S.pill(d, (560, 260), "seen from above · front at the top", 22, DIM, kin(T, 1.0))

def s_yaw(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 2 · NOT SPINNING", "Turning on the spot: yaw", "Speed up the clockwise pair and slow the other. Total thrust stays the same, but the drone turns anticlockwise.", t, dur)
    k = kin(T, 0.2)
    u = kin(T, 1.6, 1.0)
    sp = (1 + 0.3 * u, 1 - 0.3 * u, 1 + 0.3 * u, 1 - 0.3 * u)
    yaw = -0.45 * clamp((T - 2.4) / 5.0) * u
    top_drone(d, 520, 580, 180, k, t, sp, yaw)
    spin_arrow(d, 520, 580, 280, False, RED, kin(T, 3.0), 5)
    tx(d, 520, 268, "body turns anticlockwise", 28, RED, kin(T, 3.0), "SemiBold")
    k2 = kin(T, 1.0)
    card(d, 1060, 290, 1800, 600, LINE, k2)
    tx(d, 1430, 330, "motor speeds", 30, DIM, k2, "Medium")
    bars(d, 1150, 540, sp, [CW, CCW, CW, CCW], ["FL", "FR", "RR", "RL"], k2, w=80, gap=70, hmax=160, vmax=1.4)
    k3 = kin(T, 4.4)
    card(d, 1060, 640, 1800, 820, AMBER, k3)
    tx(d, 1430, 690, "faster clockwise pair", 30, CW, k3, "SemiBold")
    tx(d, 1430, 740, "= bigger anticlockwise twist on the body", 26, TXT, k3, "Medium")
    tx(d, 1430, 785, "total lift unchanged", 26, DIM, k3, "Medium")

# ======================= 3: tilting =======================
def s_tilt(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 3 · TILTING TO MOVE", "Faster on one side: it tilts", "Speed up the motors on one side and slow the other. The fast side rises, and the whole drone tilts.", t, dur)
    k = kin(T, 0.2)
    u = kin(T, 1.6, 1.4)
    ang = TILT * u
    side_drone(d, 560, 560, ang, k, t, thrust=(1 + 0.35 * kin(T, 1.0, 0.6) * (1 - 0.6 * u), 1 - 0.35 * kin(T, 1.0, 0.6) * (1 - 0.6 * u)))
    tx(d, 300, 300, "left: faster", 30, THRUST, kin(T, 1.0), "SemiBold")
    tx(d, 820, 300, "right: slower", 30, DIM, kin(T, 1.0), "SemiBold")
    k2 = kin(T, 3.4)
    if k2 > 0.01:
        d.line([300, 800, 820, 800], fill=F(mix(BG, LINE, 0.8), k2), width=2)
        tx(d, 560, 840, f"tilted {ang:.0f}°", 30, AMBER, k2, "Bold")
    k3 = kin(T, 4.4)
    card(d, 1060, 320, 1800, 480, CYAN, k3)
    tx(d, 1430, 370, "tilt left-right: roll", 34, CYAN, k3, "SemiBold")
    tx(d, 1430, 425, "tilt nose up or down: pitch", 34, CYAN, k3, "SemiBold")
    k4 = kin(T, 5.8)
    card(d, 1060, 520, 1800, 680, AMBER, k4)
    tx(d, 1430, 570, "no moving flaps or hinges", 32, AMBER, k4, "SemiBold")
    tx(d, 1430, 625, "just four motor speeds", 30, TXT, k4, "Medium")

def s_vector(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 3 · TILTING TO MOVE", "Tilted thrust pushes sideways", "Tilt the thrust, and part of it pushes sideways. The drone needs a little extra thrust to hold its height.", t, dur)
    k = kin(T, 0.2)
    cx, cy = 520, 620
    side_drone(d, cx, cy, TILT, k, t, L=200)
    a = math.radians(TILT)
    Lt = 300
    tip = (cx + Lt * math.sin(a), cy - 60 - Lt * math.cos(a))
    base = (cx, cy - 60)
    k1 = kin(T, 1.0)
    S.arrow(d, base, tip, THRUST, 8, k1)
    tx(d, tip[0] + 20, tip[1] + 30, "thrust", 30, THRUST, k1, "SemiBold", "lm")
    k2 = kin(T, 2.2)
    S.line(d, [base, (base[0], tip[1])], mix(BG, CYAN, 0.9), 4, k2)
    S.arrow(d, (base[0], tip[1]), tip, AMBER, 6, kin(T, 3.0))
    tx(d, base[0] - 16, (base[1] + tip[1]) / 2, "holds it up", 26, CYAN, k2, "SemiBold", "rm")
    tx(d, base[0] - 16, tip[1] - 30, "pushes it sideways", 26, AMBER, kin(T, 3.0), "SemiBold", "lm")
    rows = [("example tilt", f"{TILT:.0f}°", TXT, 3.8), ("extra thrust to hold height", f"≈ +{TILT_EXTRA * 100:.0f}%", CYAN, 4.8),
            ("sideways acceleration", f"≈ {TILT_ACC:.1f} m/s²", AMBER, 5.8)]
    for i, (a_, b, c, st) in enumerate(rows):
        kk = kin(T, st)
        y = 300 + i * 128
        card(d, 1000, y, 1800, y + 104, c, kk)
        tx(d, 1040, y + 52, a_, 30, DIM, kk, "Medium", "lm")
        tx(d, 1760, y + 52, b, 38, c, kk, "Bold", "rm")
    tx(d, 1400, 720, "1 ÷ cos 20° ≈ 1.064   ·   9.81 × tan 20° ≈ 3.57", 26, DIM, kin(T, 6.8), "Medium", mono=True)

def s_mixer(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 3 · TILTING TO MOVE", "The mixer: four wishes, four motors", "Up, roll, pitch and yaw requests are mixed into four motor speeds. Every move is just a pattern of faster and slower.", t, dur)
    k = kin(T, 0.2)
    cmds = [("up / down", THRUST, ["+", "+", "+", "+"]), ("roll right", CYAN, ["+", "−", "−", "+"]),
            ("nose down (forward)", CYAN, ["−", "−", "+", "+"]), ("turn anticlockwise", AMBER, ["+", "−", "+", "−"])]
    x0, y0 = 200, 300
    colx = [900, 1110, 1320, 1530]
    for j, m in enumerate(["front-left", "front-right", "rear-right", "rear-left"]):
        tx(d, colx[j], y0, m, 26, CW if DIRS[j] else CCW, k, "SemiBold")
    for i, (name, c, signs) in enumerate(cmds):
        kk = kin(T, 1.0 + i * 1.3)
        y = y0 + 80 + i * 120
        card(d, x0, y - 45, 1700, y + 45, c, kk)
        tx(d, x0 + 30, y, name, 32, c, kk, "SemiBold", "lm")
        for j, sg in enumerate(signs):
            col = GREEN if sg == "+" else RED
            tx(d, colx[j], y, "faster" if sg == "+" else "slower", 28, col, kin(T, 1.4 + i * 1.3), "Bold")
    tx(d, 960, 860 - 20, "a flight controller adds these up for each motor, every loop", 26, DIM, kin(T, 6.6), "Medium")

# ======================= 4: the gust hits =======================
def s_unstable(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 4 · THE GUST HITS", "Nothing pulls it back level", "Left alone, a quadcopter has nothing pulling it back level. A small tilt makes it slide, and errors grow until it tumbles.", t, dur)
    k = kin(T, 0.2)
    # left: a pendulum-like thing that rights itself; right: the drone that doesn't
    card(d, 160, 290, 880, 780, GREEN, k)
    tx(d, 520, 330, "a hanging weight", 30, GREEN, k, "SemiBold")
    sw = 25 * math.cos(t * 3.0) * math.exp(-t * 0.25)
    px, py = 520, 400
    bx, by = px + 260 * math.sin(math.radians(sw)), py + 260 * math.cos(math.radians(sw))
    d.line([px, py, bx, by], fill=F(FRAME, k), width=5)
    dot(d, bx, by, 34, mix(PANEL, GREEN, 0.7), k)
    tx(d, 520, 730, "swings back to the middle", 26, DIM, k, "Medium")
    k2 = kin(T, 1.8)
    card(d, 1040, 290, 1760, 780, RED, k2)
    tx(d, 1400, 330, "a drone with no control", 30, RED, k2, "SemiBold")
    u = clamp((T - 3.0) / 5.0)
    u *= 0.75
    ang = 3 + 60 * u ** 2
    side_drone(d, 1400 + 60 * u ** 2, 520 + 50 * u ** 2, ang, k2, t, L=150, scale=0.8)
    tx(d, 1400, 730, "a small tilt keeps growing", 26, DIM, k2, "Medium")
    S.pill(d, (1400, 830), "illustrative", 22, DIM, kin(T, 3.0))

def s_gust(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 4 · THE GUST HITS", "A gust shoves and tips it", "A gust hits from the left. It pushes the drone sideways, and tips it, in a fraction of a second.", t, dur)
    k = kin(T, 0.2)
    g = kin(T, 1.6, 0.8)
    tip = 14 * g
    shift = 120 * kin(T, 1.8, 3.0)
    side_drone(d, 700 + shift, 560, tip, k, t, thrust=(0.8, 0.8))
    kg = kin(T, 1.2) * (1 - kin(T, 4.4, 1.0))
    wind_arrows(d, 120, 420, 520, 720, t, kg, n=3, speed=600, length=100)
    tx(d, 320, 370, "gust", 34, WIND, kg, "Bold")
    k3 = kin(T, 3.0)
    tx(d, 700 + shift, 820 - 10, f"tipped {tip:.0f}° · pushed sideways", 28, AMBER, k3, "SemiBold")
    k4 = kin(T, 5.2)
    card(d, 1260, 290, 1800, 470, GYRO, k4)
    tx(d, 1530, 340, "the controller must", 30, TXT, k4, "SemiBold")
    tx(d, 1530, 400, "notice, then fix it", 34, GYRO, k4, "Bold")
    S.pill(d, (1530, 520), "example angle", 22, DIM, kin(T, 3.4))

def s_imu(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 4 · THE GUST HITS", "Feeling the tip: two tiny sensors", "A gyroscope measures how fast the drone is rotating. An accelerometer feels which way gravity pulls.", t, dur)
    k = kin(T, 0.2)
    # a small chip with two sensors
    S.chip(d, 230, 330, 560, 170, "motion sensor", "on the flight controller board", PURPLE, k)
    k2 = kin(T, 1.4)
    card(d, 160, 580, 900, 830, GYRO, k2)
    tx(d, 530, 625, "gyroscope", 36, GYRO, k2, "Bold")
    tx(d, 530, 680, "rotation speed, degrees per second", 26, TXT, k2, "Medium")
    rate = 40 * math.sin(t * 2.0)
    tx(d, 530, 750, f"{rate:+5.0f} °/s", 40, GYRO, k2, "Bold", mono=True)
    k3 = kin(T, 3.2)
    card(d, 1000, 580, 1760, 830, ACC, k3)
    tx(d, 1380, 625, "accelerometer", 36, ACC, k3, "Bold")
    tx(d, 1380, 680, "which way is down (when steady)", 26, TXT, k3, "Medium")
    S.arrow(d, (1380, 715), (1380, 800), ACC, 6, k3)
    k4 = kin(T, 4.6)
    card(d, 1000, 300, 1760, 520, LINE, k4)
    tx(d, 1380, 345, "both are MEMS chips", 32, TXT, k4, "SemiBold")
    tx(d, 1380, 400, "microscopic moving parts on silicon", 28, DIM, k4, "Medium")
    tx(d, 1380, 455, "three axes each", 28, DIM, k4, "Medium")

def s_fusion(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 4 · THE GUST HITS", "Blend them: fast and honest", "The gyro is fast but drifts. The accelerometer doesn't drift, but it's noisy. Blend them for a steady estimate.", t, dur)
    x0, y0, w, h = 160, 290, 1100, 520
    lo, hi = -14, 36
    k = kin(T, 0.2)
    axes(d, x0, y0, w, h, k, 0, lo, hi, "time (60 s)", "tilt estimate (°)")
    up = kin(T, 0.6, 7.0)
    plot(d, x0, y0, w, h, F_ACC, lo, hi, mix(BG, ACC, 0.7), kin(T, 2.4), up, 2)
    plot(d, x0, y0, w, h, F_GYRO, lo, hi, GYRO, kin(T, 0.6), up, 4)
    plot(d, x0, y0, w, h, F_FUSED, lo, hi, GREEN, kin(T, 4.4), up, 5)
    rows = [("gyro alone: drifts", GYRO, 0.6, f"example bias {BIAS} °/s → 30° in a minute"), ("accelerometer: noisy", ACC, 2.4, "no drift, but jumpy"),
            ("blended", GREEN, 4.4, "98% gyro + 2% accelerometer, each step")]
    for i, (a, c, st, sub) in enumerate(rows):
        kk = kin(T, st)
        y = 300 + i * 160
        card(d, 1320, y, 1800, y + 130, c, kk)
        tx(d, 1350, y + 45, a, 30, c, kk, "Bold", "lm")
        for j, ln in enumerate(style.wrap(sub, 38)): tx(d, 1350, y + 85 + j * 28, ln, 21, DIM, kk, "Medium", "lm")
    S.pill(d, (710, 270), "simulated · real controllers use similar filters", 22, DIM, kin(T, 6.0))

# ======================= 5: catching itself =======================
def s_loop(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 5 · CATCHING ITSELF", "The control loop", "Measure the tilt, compare it with the target, work out a correction, change the motor speeds. Then do it all again.", t, dur)
    k = kin(T, 0.2)
    boxes = [(960, 330, "measure", "gyro + accelerometer", GYRO), (1500, 560, "compare", "target − measured = error", AMBER),
             (960, 790, "correct", "mixer → 4 motor speeds", THRUST), (420, 560, "react", "the drone tilts back", CYAN)]
    for i, (x, y, a, b, c) in enumerate(boxes):
        kk = kin(T, 0.6 + i * 1.0)
        card(d, x - 230, y - 75, x + 230, y + 75, c, kk)
        tx(d, x, y - 22, a, 38, c, kk, "Bold")
        tx(d, x, y + 30, b, 24, DIM, kk, "Medium")
    ka = kin(T, 4.6)
    S.arrow(d, (1195, 360), (1440, 480), TXT, 4, ka)
    S.arrow(d, (1440, 640), (1195, 760), TXT, 4, ka)
    S.arrow(d, (725, 760), (480, 640), TXT, 4, ka)
    S.arrow(d, (480, 480), (725, 360), TXT, 4, ka)
    # a dot running round the loop
    if ka > 0.5:
        ph = (t * 1.2) % 1.0
        pts = [(960, 405), (1500, 560), (960, 715), (420, 560)]
        i = int(ph * 4); u = ph * 4 - i
        a, b = pts[i], pts[(i + 1) % 4]
        dot(d, a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u, 14, AMBER, ka)
    k5 = kin(T, 6.0)
    tx(d, 960, 560 - 20, "round and round", 30, TXT, k5, "SemiBold")
    tx(d, 960, 560 + 22, "hundreds of times a second", 30, AMBER, k5, "Bold")

def pid_panel(d, T, ys, col, lo, hi, k, upto, x0=160, y0=300, w=1100, h=470, zero=0.0):
    axes(d, x0, y0, w, h, k, zero, lo, hi, "time", "tilt")
    plot(d, x0, y0, w, h, ys, lo, hi, col, k, upto, 5)

def s_p(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 5 · CATCHING ITSELF", "P: push back harder for bigger tilts", "The simplest rule: correct in proportion to the error. But on its own, it overshoots, and the drone wobbles back and forth.", t, dur)
    k = kin(T, 0.2)
    lo, hi = -0.9, 0.9
    pid_panel(d, T, P_ONLY / np.abs(P_ONLY).max() * 0.75, RED, lo, hi, k, kin(T, 0.8, 5.5))
    tx(d, 200, 760 - 30, "gust", 26, WIND, kin(T, 1.0), "SemiBold", "lm")
    k2 = kin(T, 1.6)
    card(d, 1320, 300, 1800, 460, AMBER, k2)
    tx(d, 1560, 345, "P = proportional", 32, AMBER, k2, "Bold")
    tx(d, 1560, 405, "correction ∝ error", 30, TXT, k2, "Medium", mono=True)
    k3 = kin(T, 4.6)
    card(d, 1320, 500, 1800, 660, RED, k3)
    tx(d, 1560, 545, "on its own:", 30, TXT, k3, "SemiBold")
    tx(d, 1560, 605, "overshoot, wobble", 34, RED, k3, "Bold")
    S.pill(d, (710, 830), "simulated, simple model", 22, DIM, kin(T, 2.0))

def s_pd(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 5 · CATCHING ITSELF", "D: brake before you overshoot", "Add a term for how fast the tilt is changing. It eases off early, so the drone settles instead of wobbling.", t, dur)
    k = kin(T, 0.2)
    lo, hi = -0.9, 0.9
    sc = np.abs(P_ONLY).max() / 0.75
    pid_panel(d, T, P_ONLY / sc, mix(BG, RED, 0.45), lo, hi, k, 1.0)
    plot(d, 160, 300, 1100, 470, PD / sc, lo, hi, GREEN, kin(T, 1.0), kin(T, 1.0, 4.5), 6)
    tx(d, 1240, 330, "P only", 24, mix(BG, RED, 0.7), k, "SemiBold", "rm")
    tx(d, 1240, 365, "P + D", 24, GREEN, kin(T, 1.0), "SemiBold", "rm")
    k2 = kin(T, 2.0)
    card(d, 1320, 300, 1800, 460, GREEN, k2)
    tx(d, 1560, 345, "D = derivative", 32, GREEN, k2, "Bold")
    tx(d, 1560, 405, "uses the gyro's rate", 28, TXT, k2, "Medium")
    k3 = kin(T, 4.6)
    card(d, 1320, 500, 1800, 660, CYAN, k3)
    tx(d, 1560, 545, "a damper", 32, CYAN, k3, "Bold")
    tx(d, 1560, 605, "like a car's shock absorber", 26, TXT, k3, "Medium")
    S.pill(d, (710, 830), "simulated, simple model", 22, DIM, kin(T, 2.0))

def s_i(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 5 · CATCHING ITSELF", "I: fix the push that won't go away", "A steady push leaves a small leftover tilt. The I term adds up that error over time, and cancels it.", t, dur)
    k = kin(T, 0.2)
    lo, hi = -0.25, 1.25
    sc = PD_STEADY[-1]
    pid_panel(d, T, PD_STEADY / sc, mix(BG, AMBER, 0.9), lo, hi, k, kin(T, 0.6, 3.0))
    plot(d, 160, 300, 1100, 470, PID_STEADY / sc, lo, hi, GREEN, kin(T, 3.6), kin(T, 3.6, 3.0), 6)
    kL = kin(T, 2.6)
    tx(d, 1240, 300 + 470 - 470 * (1 - lo) / (hi - lo) - 30, "P + D: stuck tilted", 24, AMBER, kL, "SemiBold", "rm")
    tx(d, 1240, 735, "P + I + D: back to level", 24, GREEN, kin(T, 5.6), "SemiBold", "rm")
    k2 = kin(T, 1.4)
    card(d, 1320, 300, 1800, 460, AMBER, k2)
    tx(d, 1560, 345, "a steady push", 32, AMBER, k2, "Bold")
    tx(d, 1560, 405, "wind, uneven load", 28, TXT, k2, "Medium")
    k3 = kin(T, 4.4)
    card(d, 1320, 500, 1800, 660, GREEN, k3)
    tx(d, 1560, 545, "I = integral", 32, GREEN, k3, "Bold")
    tx(d, 1560, 605, "adds up the leftover error", 26, TXT, k3, "Medium")
    k4 = kin(T, 6.6)
    card(d, 1320, 700, 1800, 800, CYAN, k4)
    tx(d, 1560, 750, "P + I + D = a PID controller", 28, CYAN, k4, "Bold")

def s_rates(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 5 · CATCHING ITSELF", "Loops inside loops", "The fastest loop controls rotation speed. Around it, a loop for tilt, and around that, a slower loop for position.", t, dur)
    k = kin(T, 0.2)
    loops = [("position", "where am I?", POS, 440, "tens of times a second"), ("tilt angle", "am I level?", AMBER, 320, "hundreds of times a second"),
             ("rotation rate", "am I turning?", GYRO, 190, "hundreds to thousands a second")]
    cx, cy = 640, 590
    for i, (a, b, c, r, rate) in enumerate(loops):
        kk = kin(T, 0.6 + i * 1.6)
        d.ellipse([cx - r, cy - r * 0.5, cx + r, cy + r * 0.5], outline=F(c, kk), width=5)
        ph = (t * (0.4 + i * 0.7)) % 1.0
        a_ = 2 * math.pi * ph
        dot(d, cx + r * math.cos(a_), cy + r * 0.5 * math.sin(a_), 12, c, kk)
        tx(d, cx, cy - r * 0.5 + 34 if i < 2 else cy - 20, a, 30, c, kk, "Bold")
        if i == 2: tx(d, cx, cy + 22, b, 24, DIM, kk, "Medium")
        y = 330 + i * 160
        card(d, 1320, y, 1800, y + 130, c, kk)
        tx(d, 1350, y + 42, a, 30, c, kk, "Bold", "lm")
        tx(d, 1350, y + 90, rate, 24, TXT, kk, "Medium", "lm")
    S.pill(d, (1560, 830), "typical rates, vary by design", 22, DIM, kin(T, 5.4))

# ======================= 6: holding its spot =======================
def s_drift(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 6 · HOLDING ITS SPOT", "Level isn't the same as still", "Even perfectly level, the drone is carried along by moving air. To stay in one place, it has to know where it is.", t, dur)
    k = kin(T, 0.2)
    shift = 520 * kin(T, 1.2, 6.5)
    wind_arrows(d, 120, 360, 1800, 420, t, kin(T, 0.6), n=7, length=80, rows=1)
    wind_arrows(d, 120, 650, 1800, 720, t, kin(T, 0.6), n=7, length=80, rows=1)
    # ghost at the start position
    kg = kin(T, 1.4)
    if kg > 0.01:
        side_drone(d, 520, 560, 0, kg * 0.35, t, body=True)
        tx(d, 520, 330, "where it started", 26, DIM, kg, "Medium")
    side_drone(d, 520 + shift, 560, 0, k, t, thrust=(0.8, 0.8))
    k2 = kin(T, 3.0)
    S.arrow(d, (520, 780), (520 + max(40, shift), 780), AMBER, 5, k2)
    tx(d, 520 + shift / 2, 820, "drifting with the wind", 28, AMBER, k2, "SemiBold")
    k3 = kin(T, 5.6)
    card(d, 1300, 260, 1800, 360, GREEN, k3)
    tx(d, 1550, 310, "level ✓   in place ✗", 32, TXT, k3, "SemiBold")

def s_where(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 6 · HOLDING ITS SPOT", "Sensors that know where it is", "Outdoors, satellite positioning. Low down or indoors, a camera watching the ground. A pressure sensor tracks height.", t, dur)
    items = [("satellite positioning (GNSS)", "position outdoors, a few updates a second", POS, "typical: metres of accuracy"),
             ("downward camera (optical flow)", "watches the ground slide past", CYAN, "good low down, needs texture and light"),
             ("barometer + range sensor", "air pressure and distance for height", AMBER, "pressure changes with height"),
             ("magnetometer", "a compass for heading", PURPLE, "upset by nearby metal")]
    for i, (a, b, c, sub) in enumerate(items):
        kk = kin(T, 0.6 + i * 1.4)
        y = 280 + i * 140
        card(d, 160, y, 1760, y + 118, c, kk)
        dot(d, 220, y + 59, 26, c, kk)
        tx(d, 270, y + 38, a, 32, c, kk, "Bold", "lm")
        tx(d, 270, y + 84, b, 26, TXT, kk, "Medium", "lm")
        tx(d, 1720, y + 59, sub, 24, DIM, kk, "Medium", "rm")

def s_lean(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 6 · HOLDING ITS SPOT", "Lean into the wind", "To hold its spot in a steady wind, the drone leans into it, so part of its thrust pushes back against the wind.", t, dur)
    k = kin(T, 0.2)
    cx, cy = 640, 600
    u = kin(T, 1.2, 1.6)
    ang = -LEAN * u
    side_drone(d, cx, cy, ang, k, t, L=210)
    wind_arrows(d, 90, 420, 270, 760, t, kin(T, 0.4), n=3, length=60)
    tx(d, 180, 380, "wind", 30, WIND, kin(T, 0.4), "Bold")
    a = math.radians(ang)
    Lt = 280
    base = (cx, cy - 60)
    tip = (cx + Lt * math.sin(a), cy - 60 - Lt * math.cos(a))
    k1 = kin(T, 2.6)
    S.arrow(d, base, tip, THRUST, 7, k1)
    tx(d, tip[0] - 16, tip[1] - 34, "thrust", 28, THRUST, k1, "SemiBold", "rm")
    S.arrow(d, (base[0], tip[1]), tip, AMBER, 6, kin(T, 3.4))
    tx(d, tip[0] - 20, tip[1] + 34, "pushes into the wind", 24, AMBER, kin(T, 3.4), "SemiBold", "rm")
    S.arrow(d, (cx + 260, cy + 10), (cx + 140, cy + 10), mix(BG, WIND, 0.9), 6, kin(T, 3.4))
    tx(d, cx + 280, cy + 10, "wind drag", 24, WIND, kin(T, 3.4), "SemiBold", "lm")
    rows = [("example drag on the drone", f"{DRAG:.0f} N", WIND, 4.4), ("weight", f"{WEIGHT_N:.1f} N", WEIGHT, 5.2), ("lean needed", f"≈ {LEAN:.1f}°", AMBER, 6.0)]
    for i, (a_, b, c, st) in enumerate(rows):
        kk = kin(T, st)
        y = 300 + i * 128
        card(d, 1060, y, 1800, y + 104, c, kk)
        tx(d, 1100, y + 52, a_, 30, DIM, kk, "Medium", "lm")
        tx(d, 1760, y + 52, b, 38, c, kk, "Bold", "rm")
    tx(d, 1430, 720, "tan(lean) = drag ÷ weight", 28, DIM, kin(T, 6.8), "Medium", mono=True)
    tx(d, 1430, 770, "the I term holds this lean steady", 26, GREEN, kin(T, 7.4), "SemiBold")

def s_limits(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 6 · HOLDING ITS SPOT", "When the wind wins", "There are limits. Lean more, and there's less thrust left to stay up. Too strong a wind, and the drone simply can't keep up.", t, dur)
    items = [("thrust to spare", "a common rule of thumb: about twice its weight in total thrust", THRUST),
             ("a maximum tilt", "the controller caps the lean so it keeps enough lift", AMBER),
             ("a wind rating", "makers state the strongest wind a model can handle", WIND),
             ("gusty places", "near buildings, trees and cliffs, the air churns", RED)]
    for i, (a, b, c) in enumerate(items):
        kk = kin(T, 0.6 + i * 1.5)
        y = 280 + i * 140
        card(d, 160, y, 1760, y + 118, c, kk)
        dot(d, 230, y + 59, 32, c, kk); tx(d, 230, y + 59, str(i + 1), 34, BG, kk, "Black")
        tx(d, 290, y + 38, a, 32, c, kk, "Bold", "lm")
        tx(d, 290, y + 84, b, 26, TXT, kk, "Medium", "lm")

# ======================= replay, recap, end =======================
def s_replay(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "REPLAY", "One gust, start to finish", "The gust tips it, the gyro feels it, the loop speeds up the low side, the drone levels, then leans into the wind to hold its spot.", t, dur)
    events = [("gust hits", "tips and shoves the drone", WIND), ("gyro feels it", "rotation detected at once", GYRO),
              ("loop reacts", "low side speeds up, high side slows", AMBER), ("levels out", "P and D catch it without wobbling", GREEN),
              ("leans into wind", "position loop + I term hold its spot", POS)]
    x0, x1, y = 200, 1720, 420
    k = kin(T, 0.2)
    if k > 0.01: d.line([x0, y, x1, y], fill=F(LINE, k), width=4)
    for i, (a, b, c) in enumerate(events):
        kk = kin(T, 0.8 + i * 1.4)
        x = x0 + (x1 - x0) * i / 4
        dot(d, x, y, 22, c, kk)
        card(d, x - 150, y + 70, x + 150, y + 300, c, kk)
        for j, ln in enumerate(style.wrap(a, 14)): tx(d, x, y + 115 + j * 40, ln, 30, c, kk, "Bold")
        for j, ln in enumerate(style.wrap(b, 20)): tx(d, x, y + 200 + j * 32, ln, 22, TXT, kk, "Medium")
    tx(d, x0, y - 50, "first instant", 24, DIM, k, "Medium", "lm")
    tx(d, x1, y - 50, "moments later", 24, DIM, k, "Medium", "rm")
    S.pill(d, (960, 330), "the whole sequence takes a fraction of a second to a few seconds", 22, DIM, kin(T, 7.0))

def s_recap(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "RECAP", "How a drone stays steady", "Thrust, opposite spins, tilting, sensing, a fast control loop, and knowing where it is.", t, dur)
    steps = [("Thrust", "= weight to hover", THRUST), ("Opposite", "spins cancel twist", CCW), ("Tilt", "to move sideways", CYAN),
             ("Sense", "gyro + accelerometer", GYRO), ("Correct", "PID, hundreds of times a second", AMBER), ("Hold", "lean into the wind", POS)]
    for i, (a, b, c) in enumerate(steps):
        kk = kin(T, 0.4 + i * 1.0); x = 110 + i * 288
        card(d, x, 300, x + 255, 700, c, kk)
        dot(d, x + 127, 385, 42, c, kk); tx(d, x + 127, 385, str(i + 1), 42, BG, kk)
        tx(d, x + 127, 490, a, 38, TXT, kk)
        for j, ln in enumerate(style.wrap(b, 13)): tx(d, x + 127, 560 + j * 40, ln, 27, DIM, kk)

def s_end(d, t, dur):
    T = tl(t, dur)
    k = kin(T, 0.3, 1.0)
    tx(d, W // 2, 400, "NEXT EPISODE", 34, CYAN, k)
    tx(d, W // 2, 500, "How does wireless charging", 68, TXT, k)
    tx(d, W // 2, 590, "power your phone through the case?", 64, TXT, k)
    tx(d, W // 2, 740, "Subscribe so you don't miss it", 36, DIM, kin(T, 2.0, 1.0), "Medium")

SCENES = [("01_hook", s_hook, 8), ("02_follow", s_follow, 8),
          ("03_props", s_props, 8), ("04_hover", s_hover, 8),
          ("05_torque", s_torque, 8), ("06_pairs", s_pairs, 8), ("07_yaw", s_yaw, 8),
          ("08_tilt", s_tilt, 8), ("09_vector", s_vector, 8), ("10_mixer", s_mixer, 8),
          ("11_unstable", s_unstable, 8), ("12_gust", s_gust, 8), ("13_imu", s_imu, 8), ("14_fusion", s_fusion, 8),
          ("15_loop", s_loop, 8), ("16_p", s_p, 8), ("17_pd", s_pd, 8), ("18_i", s_i, 8), ("19_rates", s_rates, 8),
          ("20_drift", s_drift, 8), ("21_where", s_where, 8), ("22_lean", s_lean, 8), ("23_limits", s_limits, 8),
          ("24_replay", s_replay, 8), ("25_recap", s_recap, 8), ("26_end", s_end, 6)]

NARRATION = {
 "01_hook": "Watch a drone hovering on a breezy day. It looks like it's just sitting there in the air. But it is never actually still. Its flight controller is measuring, and correcting, hundreds of times every second. So what's really going on?",
 "02_follow": "Today, we'll follow one gust of wind as it hits a hovering drone. To understand what happens, we need six things: how it stays up, why it doesn't spin, how it tilts, how it feels the gust, how it catches itself, and how it holds its spot.",
 "03_props": "Step one: staying up. Each propeller throws air downwards. Push air down, and the air pushes the propeller up. That's thrust. Spin faster, and you get more thrust, roughly with the speed squared. Double the speed, and you get about four times the thrust. The propellers are fixed, so the only thing the drone changes is how fast each motor spins.",
 "04_hover": "To hover, the four thrusts must add up to exactly the drone's weight. Take a one kilogram drone as an example. Its weight is about nine point eight newtons, so each motor needs to push about two and a half newtons. That's like each one lifting about two hundred and fifty grams. A bit more thrust, and it climbs. A bit less, and it sinks.",
 "05_torque": "Step two: not spinning. Spinning blades drag on the air, so the air resists them. To keep them turning, the motor has to push, and it pushes back on the drone's body, twisting it the opposite way. With just one rotor, the whole drone would start to spin.",
 "06_pairs": "So a quadcopter uses two pairs. The diagonal pairs spin in opposite directions. Front left and rear right go clockwise. Front right and rear left go anticlockwise. At equal speeds, their twists cancel out, and the drone keeps pointing the same way.",
 "07_yaw": "And that gives it a neat way to turn. Speed up the clockwise pair, and slow down the anticlockwise pair. The total thrust stays the same, so it doesn't climb or sink. But now the twists don't cancel, and the body turns the opposite way, anticlockwise. That's called yaw.",
 "08_tilt": "Step three: tilting. Speed up the motors on one side, and slow the ones on the other. The fast side lifts more, so the whole drone tilts. Tilting left or right is called roll. Tilting the nose up or down is called pitch. And there are no flaps or hinges at all. Just four motor speeds.",
 "09_vector": "Why tilt? Because tilting the thrust makes part of it push sideways. At an example tilt of twenty degrees, the drone needs about six percent more thrust to hold its height, and the sideways part accelerates it at about three and a half metres per second, every second.",
 "10_mixer": "Inside the flight controller, a mixer turns four requests into four motor speeds. Go up: all four faster. Roll right: left side faster, right side slower. Nose down: back faster, front slower. Turn: one pair faster, the other slower. Every move is just a pattern of faster and slower, added together.",
 "11_unstable": "Step four: the gust hits. Here's the catch. A hanging weight swings back to the middle on its own. A quadcopter doesn't. Nothing pulls it back to level. A small tilt makes it slide, and errors grow, until it tumbles. Without its controller, it can't hover at all.",
 "12_gust": "Now the gust arrives, from the left. It shoves the drone sideways, and tips it over a little, all in a fraction of a second. The controller has to notice this, and fix it, before the tilt can grow.",
 "13_imu": "It notices with a tiny motion sensor on the flight controller. A gyroscope measures how fast the drone is rotating, in degrees per second. An accelerometer feels the pull of gravity, so when the drone is steady, it shows which way is down. Both are M E M S chips, with microscopic moving parts on silicon, measuring three axes each.",
 "14_fusion": "Each sensor has a weakness. Add up the gyro's readings to get an angle, and a tiny error slowly builds into drift. An example error of half a degree per second becomes thirty degrees in a minute. The accelerometer doesn't drift, but it's noisy, and it's fooled by vibration. So the controller blends them: trust the gyro from moment to moment, and let the accelerometer slowly pull it back. The result is fast, and steady.",
 "15_loop": "Step five: catching itself. This is the control loop. Measure the tilt. Compare it with the target, usually level, to get an error. Work out a correction, and send it through the mixer to the motors. The drone reacts, and the loop starts again. Round and round, hundreds of times a second.",
 "16_p": "So how big should the correction be? The simplest rule is: push back in proportion to the error. Twice the tilt, twice the push. That's the P, for proportional. But on its own, it overshoots. The drone swings past level, then back again, and wobbles.",
 "17_pd": "So we add a second term, based on how fast the tilt is changing. That comes straight from the gyro. As the drone swings back towards level, this term eases off the push early, like a brake. That's the D, for derivative. It works like a shock absorber, and the drone settles quickly, without wobbling.",
 "18_i": "One problem is left. A steady push, like a constant wind, or a battery that's slightly off centre, leaves a small tilt that never quite goes away. So the third term adds up the error over time. The longer it lasts, the harder it pushes, until the tilt is gone. That's the I, for integral. Put all three together, and you have a P I D controller.",
 "19_rates": "Real drones stack these loops, one inside another. The fastest loop controls how fast the drone is rotating. It's often run hundreds, or even thousands, of times a second. Around it, a loop controls the tilt angle. And around that, a slower loop controls position, maybe tens of times a second.",
 "20_drift": "Step six: holding its spot. Here's something surprising. Even if the drone stays perfectly level, it's still floating in the air. And if the air is moving, the drone moves with it. Level isn't the same as still. To stay in one place, it has to know where it is.",
 "21_where": "So drones carry more sensors. Outdoors, satellite positioning gives its position a few times a second, typically to within a few metres. Low down, or indoors, a downward camera watches the ground slide past. A barometer senses air pressure, which changes with height. And a magnetometer acts as a compass, for heading.",
 "22_lean": "When the position loop sees the drone drifting, it asks for a tilt, into the wind. Now part of the thrust pushes back against the wind. For example, if the wind pushes on our one kilogram drone with two newtons, it needs to lean about eleven and a half degrees. And the I term holds that lean, for as long as the wind keeps blowing.",
 "23_limits": "There are limits. The more it leans, the less thrust is left for staying up. So designers leave thrust to spare. A common rule of thumb is about twice the drone's weight. The controller caps how far it can tilt. And makers give each model a wind rating. Stronger than that, or in very gusty air near buildings, the wind wins.",
 "24_replay": "So, let's replay our gust. It hits, and tips the drone. The gyro feels the rotation almost at once. The loop speeds up the motors on the low side, and slows the high side. P and D bring it back to level without a wobble. Then the position loop leans it into the wind, and the I term holds it there.",
 "25_recap": "Let's recap. Thrust equals weight to hover. Opposite spins cancel the twist. Tilting moves it sideways. A gyro and an accelerometer sense its tilt. A P I D loop corrects it, hundreds of times a second. And position sensors let it lean into the wind, to hold its spot.",
 "26_end": "Next episode: how does wireless charging power your phone, right through the case? Subscribe so you don't miss it.",
}
OUTPUT = "how_drones_hover_ep58_narrated.mp4"

def render(name, fn, dur): S.render_to("ep58", name, fn, dur)

if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(S.preview("ep58", SCENES))
