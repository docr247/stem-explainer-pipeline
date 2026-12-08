"""Tech 101, episode 38: How does a rocket engine push itself through empty space?  (chalk style, deep-dive)

Hook: the belief that rockets push against the air. They don't: they throw mass backwards (Newton's third law,
momentum), and they actually make MORE thrust in a vacuum, because outside air pressure pushes back on the nozzle exit.
Chapters: 1 the push (skateboard, momentum, balloon, vacuum), 2 the fire (own oxidiser, propellants, chamber,
cooling, turbopumps), 3 the nozzle (plain hole, converge to the speed of sound, supersonic diverge, exhaust speed,
sea-level vs vacuum bells, thrust), 4 the fuel maths (rocket equation, orbit, stages), 5 steering and space.

Numbers are typical ranges or labelled examples: chamber gas around 3,000 degC; exhaust about 2-4.5 km/s;
orbit about 7.8 km/s, about 9-10 km/s of total speed change to reach low orbit including losses; the rocket
equation example is computed with math.exp at render time. Thrust = mass flow x exhaust speed (+ a pressure term).
No brands, logos, real vehicles or real people: generic sketches only.
"""
import math, sys
import style
from style import clamp, ease, prog, grow, mix
from ep4 import A, lerp, write, sketch_box, node, cross, tick
from ep20 import chalk, chalk_arrow

S = style.get("chalk")
W, H, FPS = S.W, S.H, S.FPS
VOICE, SPEED, LANG = S.VOICE, S.SPEED, S.LANG

HI, OK, BAD = S.HILITE, S.GOOD, S.BAD
FUEL = S.ACCENT                      # fuel is always chalk-blue
OXI = S.EXTRA                        # oxidiser is always violet
FIRE = (250, 170, 90)                # flame / hot gas: warm orange chalk
DARK = mix(S.BG, (0, 0, 0), 0.18)

# rocket equation example (computed, not typed)
DV_ORBIT = 9.4                       # km/s, a typical budget to low orbit including losses (example)
VE_EX = 3.0                          # km/s, an example exhaust speed
RATIO = math.exp(DV_ORBIT / VE_EX)   # ~23
PROP_FRAC = 1 - 1 / RATIO            # ~96 %


# ======================================================================= drawing helpers
def rot(pts, cx, cy, ang):
    ca, sa = math.cos(ang), math.sin(ang)
    return [(cx + x * ca - y * sa, cy + x * sa + y * ca) for x, y in pts]


def flame_shape(d, cx, cy, s, ang, length, t, k, st=S, y0=178):
    """A flickering flame starting at local y=y0 below the nozzle, pointing along +y (local)."""
    if k <= 0.01 or length <= 0.01: return
    L = length * (1 + 0.08 * math.sin(t * 23) + 0.05 * math.sin(t * 37 + 1))
    outer = [(-40, y0), (-48, y0 + 50 * L), (-22, y0 + 130 * L), (0, y0 + 190 * L), (22, y0 + 130 * L), (48, y0 + 50 * L), (40, y0)]
    inner = [(-20, y0), (-22, y0 + 40 * L), (0, y0 + 110 * L), (22, y0 + 40 * L), (20, y0)]
    P = lambda pts: rot([(x * s, y * s) for x, y in pts], cx, cy, ang)
    d.polygon(P(outer), fill=st.fade(mix(S.BG, FIRE, 0.75), k))
    d.polygon(P(inner), fill=st.fade(mix(S.BG, HI, 0.9), k))
    chalk(d, P(outer), FIRE, k, 4, st)


def rocket(d, cx, cy, s, k, ang=0.0, flame=0.0, t=0.0, col=None, st=S, stage_line=False, tilt=0.0):
    """A generic sketched rocket, pointing up when ang=0 (positive ang turns clockwise). Origin = middle of body.
    tilt = engine gimbal angle in radians (nozzle and flame only)."""
    if k <= 0.01: return
    col = col or st.TXT
    P = lambda pts: rot([(x * s, y * s) for x, y in pts], cx, cy, ang)
    body = [(-50, -200), (50, -200), (50, 120), (-50, 120)]
    d.polygon(P(body), fill=st.fade(DARK, k))
    chalk(d, P(body + [body[0]]), col, k, 5, st)
    nose = [(-50, -200), (-34, -258), (0, -300), (34, -258), (50, -200)]
    d.polygon(P(nose), fill=st.fade(DARK, k))
    chalk(d, P(nose), col, k, 5, st)
    wc = P([(0, -120)])[0]
    st.circle(d, wc, 17 * s, None, FUEL, 4, k)
    for sg in (1, -1):
        fin = [(sg * 50, 40), (sg * 100, 150), (sg * 50, 120)]
        chalk(d, P(fin), col, k, 5, st)
    if stage_line:
        chalk(d, P([(-50, -30), (50, -30)]), st.DIM, k, 4, st)
    # nozzle, pivoting at (0,120) by `tilt`
    noz = rot([(-24, 0), (-42, 56), (42, 56), (24, 0)], 0, 0, tilt)
    noz = [(x, y + 120) for x, y in noz]
    chalk(d, P(noz), col, k, 5, st)
    if flame > 0.01:
        # flame frame: local origin at the nozzle pivot, rotated by ang + tilt
        px, py = P([(0, 120)])[0]
        flame_shape(d, px, py, s, ang + tilt, flame, t, k, st, y0=58)


def dots_box(d, x0, y0, x1, y1, t, n, col, k, r=6, speed=1.0, seed=1, st=S):
    """Gas molecules bouncing around inside a box (deterministic)."""
    if k <= 0.01: return
    for i in range(n):
        a = (i * 0.618 + seed * 0.37) % 1
        b = (i * 0.414 + seed * 0.71) % 1
        vx = (0.35 + 0.65 * ((i * 0.293) % 1)) * speed * (1 if i % 2 else -1)
        vy = (0.35 + 0.65 * ((i * 0.771) % 1)) * speed * (1 if i % 3 else -1)
        u = (a + t * vx * 0.3) % 2; u = u if u < 1 else 2 - u
        v = (b + t * vy * 0.3) % 2; v = v if v < 1 else 2 - v
        x, y = x0 + r + (x1 - x0 - 2 * r) * u, y0 + r + (y1 - y0 - 2 * r) * v
        d.ellipse([x - r, y - r, x + r, y + r], fill=st.fade(col, k))


def stick_person(d, x, y, k, arm=0.0, st=S, col=None):
    """A stick figure standing with feet at (x, y). arm 0..1 swings the throwing arm backwards (to the left)."""
    if k <= 0.01: return
    col = col or st.TXT
    st.circle(d, (x, y - 190), 26, None, col, 5, k)
    chalk(d, [(x, y - 164), (x, y - 70)], col, k, 5, st)
    chalk(d, [(x, y - 70), (x - 30, y)], col, k, 5, st)
    chalk(d, [(x, y - 70), (x + 30, y)], col, k, 5, st)
    chalk(d, [(x, y - 140), (x + 40, y - 110)], col, k, 5, st)
    a = math.radians(200 - 70 * (1 - arm))
    chalk(d, [(x, y - 140), (x + 70 * math.cos(a), y - 140 + 70 * math.sin(a))], col, k, 5, st)


def skateboard(d, x, y, k, st=S):
    if k <= 0.01: return
    chalk(d, [(x - 90, y - 8), (x - 80, y), (x + 80, y), (x + 90, y - 8)], st.LINE, k, 6, st)
    for wx in (x - 55, x + 55):
        st.circle(d, (wx, y + 18), 13, None, st.LINE, 4, k)


def earth_arc(d, k, cy=1500, r=900, col=None, st=S):
    if k <= 0.01: return
    pts = [(W / 2 + r * math.cos(a), cy + r * math.sin(a)) for a in [math.pi + 0.35 + i * (math.pi - 0.7) / 40 for i in range(41)]]
    chalk(d, pts, col or OK, k, 6, st)


def tank(d, xy, label, col, k, fill=1.0, st=S, size=30):
    if k <= 0.01: return
    x0, y0, x1, y1 = xy
    sketch_box(d, xy, col, k, 30, 5, st=st)
    if fill > 0.01:
        top = y1 - (y1 - y0 - 16) * clamp(fill)
        d.rounded_rectangle((x0 + 10, top, x1 - 10, y1 - 10), 20, fill=st.fade(mix(st.BG, col, 0.35), k))
    write(d, ((x0 + x1) / 2, (y0 + y1) / 2), label, size, col, (k - 0.3) / 0.7, "Bold", "mm", st=st)


def nozzle_walls(cx0=300, cy=520):
    """Chamber + converging-diverging nozzle, flow left to right. Returns (upper, lower, half(x))."""
    xs = [cx0, cx0 + 420, cx0 + 640, cx0 + 1140]
    hs = [140, 140, 46, 210]
    up = [(x, cy - h) for x, h in zip(xs, hs)]
    lo = [(x, cy + h) for x, h in zip(xs, hs)]

    def half(x):
        if x <= xs[0]: return hs[0]
        for (xa, ha), (xb, hb) in zip(zip(xs, hs), zip(xs[1:], hs[1:])):
            if x <= xb: return ha + (hb - ha) * (x - xa) / (xb - xa)
        return hs[-1]
    return up, lo, half, xs


def draw_nozzle(d, k, cy=520, cx0=300, show_conv=1.0, show_div=1.0, st=S):
    up, lo, half, xs = nozzle_walls(cx0, cy)
    n = 1 + (1 if show_conv > 0 else 0) + (1 if show_div > 0 else 0)
    upk = up[: n + 1]
    lok = lo[: n + 1]
    d.polygon(upk + [(upk[-1][0], cy - 260), (upk[0][0], cy - 260)], fill=st.fade(mix(st.BG, st.LINE, 0.12), k))
    d.polygon(lok + [(lok[-1][0], cy + 260), (lok[0][0], cy + 260)], fill=st.fade(mix(st.BG, st.LINE, 0.12), k))
    chalk(d, [(cx0, cy - 140), (cx0, cy + 140)], st.LINE, k, 6, st)
    chalk(d, upk, st.LINE, k, 6, st)
    chalk(d, lok, st.LINE, k, 6, st)
    return half, xs


def flow_dots(d, t, half, x_from, x_to, cy, k, col, n=26, accel=2.2, speed=0.22, r=6, st=S):
    """Dots flowing left to right, speeding up along x (spacing stretches), held inside half(x)."""
    if k <= 0.01: return
    for i in range(n):
        u = ((i / n) + t * speed) % 1
        x = x_from + (x_to - x_from) * u ** accel
        lane = ((i * 0.618) % 1) * 1.6 - 0.8
        y = cy + lane * (half(x) - 14)
        d.ellipse([x - r, y - r, x + r, y + r], fill=st.fade(col, k))


def thrust_arrow(d, a, b, k, label=None, col=None, st=S, size=32, dy=-40):
    if k <= 0.01: return
    col = col or OK
    chalk_arrow(d, a, b, col, k, 9, st)
    if label: write(d, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + dy), label, size, col, (k - 0.4) / 0.6, "Bold", "mm", st=st)


def turbine(d, cx, cy, r, t, spin, col, k, st=S):
    if k <= 0.01: return
    st.circle(d, (cx, cy), r, None, col, 5, k)
    a0 = t * 8 * spin
    for i in range(6):
        a = a0 + i * math.pi / 3
        chalk(d, [(cx, cy), (cx + r * 0.85 * math.cos(a), cy + r * 0.85 * math.sin(a)),
                  (cx + r * 0.6 * math.cos(a + 0.5), cy + r * 0.6 * math.sin(a + 0.5))], col, k, 4, st)


# ======================================================================= hook + cover
def s_hook(d, t, dur):
    S.chrome(d, "", "", "In space there's no air to push against. So what is a rocket actually pushing on?", t, dur)
    k = A(t, dur, 0.0, 0.18)
    for i in range(26):
        x, y = (i * 397) % 1800 + 60, (i * 211) % 560 + 260
        S.circle(d, (x, y), 3, S.DIM, None, k=k * (0.5 + 0.5 * math.sin(i + t * 2)))
    rocket(d, 560, 520, 0.95, k, ang=math.radians(60), flame=A(t, dur, 0.1, 0.25), t=t)
    kq = A(t, dur, 0.35, 0.5)
    sketch_box(d, (1060, 300, 1760, 470), HI, kq)
    write(d, (1410, 350), "no air out here...", 38, S.TXT, (kq - 0.2) / 0.8, "Bold", "mm")
    write(d, (1410, 415), "so what does it push on?", 38, HI, (kq - 0.4) / 0.6, "Bold", "mm")
    km = A(t, dur, 0.62, 0.75)
    S.pill(d, (1410, 560), "myth: rockets push against the air", 28, BAD, km)
    write(d, (1410, 660), "actually: they work BETTER in space", 34, OK, A(t, dur, 0.78, 0.9), "Bold", "mm")


def s_cover(d, t, dur):
    S.chrome(d, "", "What we'll cover", "The push, the fire, the nozzle, the fuel maths, and how a rocket steers in space.", t, dur)
    steps = [("1", "the push", "Newton's 3rd law", S.TXT), ("2", "the fire", "fuel + oxidiser", FIRE),
             ("3", "the nozzle", "speeding up gas", FUEL), ("4", "fuel maths", "the rocket equation", HI),
             ("5", "steering", "and coasting", OK)]
    for i, (n, a, b, col) in enumerate(steps):
        kk = A(t, dur, 0.06 + i * 0.13, 0.18 + i * 0.13)
        x = 110 + i * 345
        sketch_box(d, (x, 330, x + 320, 640), col, kk)
        write(d, (x + 160, 400), n, 64, col, (kk - 0.2) / 0.8, "Bold", "mm")
        write(d, (x + 160, 500), a, 40, S.TXT, (kk - 0.3) / 0.7, "Bold", "mm")
        write(d, (x + 160, 565), b, 27, S.DIM, (kk - 0.5) / 0.5, "Regular", "mm")
        if i < 4: chalk_arrow(d, (x + 322, 485), (x + 343, 485), S.DIM, kk, 4)


# ======================================================================= chapter 1: the push
def s_skate(d, t, dur):
    S.chrome(d, "STEP 1 · THE PUSH", "Throw something backwards...", "Stand on a skateboard and throw heavy balls backwards. Each throw pushes you forwards. No wall needed.", t, dur)
    kb = A(t, dur, 0.02, 0.15)
    move = 260 * A(t, dur, 0.35, 0.9)
    x = 820 + move
    chalk(d, [(140, 720), (1780, 720)], S.DIM, kb, 4)
    skateboard(d, x, 685, kb)
    throw = A(t, dur, 0.3, 0.4)
    stick_person(d, x, 668, kb, arm=throw)
    # balls flying left after each throw
    for j, t0 in enumerate((0.33, 0.52, 0.71)):
        kk = A(t, dur, t0, t0 + 0.25)
        if kk > 0.01:
            bx = 820 + 260 * A(t0 * dur, dur, 0.35, 0.9) - 80 - 600 * kk
            by = 520 + 140 * kk ** 2
            S.circle(d, (bx, by), 24, mix(S.BG, BAD, 0.6), BAD, 4, 1.0)
            if kk > 0.2: chalk_arrow(d, (bx + 70, by - 50), (bx + 10, by - 50), BAD, 1.0, 4)
    kp = A(t, dur, 0.4, 0.55)
    thrust_arrow(d, (x + 110, 470), (x + 280, 470), kp, "you roll forward", OK)
    write(d, (300, 400), "ball thrown back", 32, BAD, A(t, dur, 0.38, 0.5), "Bold", "mm")


def s_momentum(d, t, dur):
    S.chrome(d, "STEP 1 · THE PUSH", "Equal and opposite", "Newton's third law: push something backwards, and it pushes you forwards just as hard. A rocket throws gas.", t, dur)
    k = A(t, dur, 0.02, 0.18)
    rocket(d, 1150, 520, 0.85, k, ang=math.radians(90), flame=A(t, dur, 0.15, 0.3), t=t)
    kg = A(t, dur, 0.2, 0.35)
    for i in range(14):
        u = ((i / 14) + t * 0.5) % 1
        x = 870 - 600 * u
        y = 520 + ((i * 0.618) % 1 - 0.5) * 80 * (0.4 + u)
        S.circle(d, (x, y), 7, FIRE, None, k=kg * (1 - u * 0.6))
    kf = A(t, dur, 0.35, 0.5)
    thrust_arrow(d, (1420, 380), (1700, 380), kf, "rocket pushed forward", OK, size=30)
    thrust_arrow(d, (620, 380), (300, 380), A(t, dur, 0.45, 0.6), "gas pushed back", FIRE, size=30)
    ke = A(t, dur, 0.62, 0.78)
    sketch_box(d, (360, 640, 1560, 790), HI, ke)
    write(d, (960, 690), "big mass, slowly   =   small mass, very fast", 36, S.TXT, (ke - 0.2) / 0.8, "Bold", "mm")
    write(d, (960, 750), "(the rocket)                           (the exhaust gas)", 26, S.DIM, (ke - 0.4) / 0.6, "Regular", "mm")


def s_balloon(d, t, dur):
    S.chrome(d, "STEP 1 · THE PUSH", "Where the push really lands", "Gas pushes on every inside wall. Where there's an opening, nothing pushes back, so the front wall wins.", t, dur)
    cx, cy, rx, ry = 820, 520, 330, 200
    k = A(t, dur, 0.02, 0.18)
    pts = [(cx + rx * math.cos(a), cy + ry * math.sin(a)) for a in [math.radians(200 + i * 320 / 48) for i in range(49)]]
    chalk(d, pts, S.TXT, k, 6)
    mouth = [pts[0], (cx - rx - 70, cy - 40), (cx - rx - 70, cy + 40), pts[-1]]
    chalk(d, [pts[0], (cx - rx - 70, cy - 40)], S.TXT, k, 5)
    chalk(d, [pts[-1], (cx - rx - 70, cy + 40)], S.TXT, k, 5)
    dots_box(d, cx - 240, cy - 120, cx + 240, cy + 120, t, 22, FIRE, A(t, dur, 0.12, 0.25), r=5, speed=1.4)
    kp = A(t, dur, 0.25, 0.45)
    for a_deg in (0, 40, -40, 90, -90, 130, -130):
        a = math.radians(a_deg)
        ex, ey = cx + rx * 0.98 * math.cos(a), cy + ry * 0.98 * math.sin(a)
        sx, sy = cx + rx * 0.62 * math.cos(a), cy + ry * 0.62 * math.sin(a)
        chalk_arrow(d, (sx, sy), (ex, ey), HI, kp, 4)
    ko = A(t, dur, 0.5, 0.62)
    write(d, (cx - rx - 70, cy + 110), "opening:", 30, BAD, ko, "Bold", "mm")
    write(d, (cx - rx - 70, cy + 150), "nothing to push on", 30, BAD, ko, "Bold", "mm")
    chalk_arrow(d, (cx - rx - 90, cy), (cx - rx - 260, cy), FIRE, ko, 6)
    kn = A(t, dur, 0.68, 0.82)
    thrust_arrow(d, (cx + rx + 50, cy), (cx + rx + 330, cy), kn, "unbalanced push", OK)
    write(d, (cx + rx + 190, cy + 60), "= thrust", 34, OK, kn, "Bold", "mm")


def s_vacuum(d, t, dur):
    S.chrome(d, "STEP 1 · THE PUSH", "Air only gets in the way", "Outside air presses back on the nozzle's exit. Take the air away and the same engine pushes harder.", t, dur)
    for i, (label, air, tl) in enumerate((("at sea level", True, 170), ("in a vacuum", False, 240))):
        kk = A(t, dur, 0.05 + i * 0.28, 0.25 + i * 0.28)
        cx = 520 + i * 880
        write(d, (cx, 285), label, 42, HI if air else OK, kk, "Bold", "mm")
        rocket(d, cx, 530, 0.62, kk, ang=0, flame=kk * 0.8, t=t)
        if air:
            for j in range(40):
                x = cx - 330 + ((j * 0.6180339) % 1) * 660
                y = 360 + ((j * 0.7548777 + 0.3) % 1) * 400
                if abs(x - cx) < 90 and y > 300: continue
                S.circle(d, (x + 6 * math.sin(t * 3 + j), y), 6, S.DIM, None, k=kk * 0.8)
            for sg in (-1, 1):
                chalk_arrow(d, (cx + sg * 150, 700), (cx + sg * 50, 670), S.DIM, (kk - 0.4) / 0.6, 4)
        thrust_arrow(d, (cx + 160, 530 + tl / 2), (cx + 160, 530 - tl / 2), (kk - 0.3) / 0.7, None, OK)
        write(d, (cx + 240, 530), "thrust", 30, OK, (kk - 0.5) / 0.5, "Bold", "lm")
    S.pill(d, (960, 790), "same engine: more thrust in a vacuum", 30, OK, A(t, dur, 0.72, 0.84))


# ======================================================================= chapter 2: the fire
def s_oxidiser(d, t, dur):
    S.chrome(d, "STEP 2 · THE FIRE", "It brings its own oxygen", "Burning needs oxygen. A jet engine gulps it from the air. A rocket carries its own oxidiser, so it works anywhere.", t, dur)
    kj = A(t, dur, 0.04, 0.22)
    write(d, (480, 290), "jet engine", 42, S.TXT, kj, "Bold", "mm")
    sketch_box(d, (260, 420, 700, 560), S.LINE, kj, 60, 5)
    for j in range(5):
        a = t * 6 + j * 2 * math.pi / 5
        chalk(d, [(320, 490), (320 + 12 * math.cos(a), 490 + 55 * math.sin(a))], S.DIM, kj, 4)
    chalk(d, [(380, 470), (620, 470)], S.DIM, kj, 3)
    chalk(d, [(380, 510), (620, 510)], S.DIM, kj, 3)
    write(d, (500, 490), "burns fuel + air", 24, FIRE, kj, "Bold", "mm")
    chalk_arrow(d, (710, 490), (820, 490), FIRE, kj, 5)
    for i in range(6):
        u = ((i / 6) + t * 0.4) % 1
        S.circle(d, (140 + 120 * u, 460 + (i % 3) * 30), 7, S.DIM, None, k=kj)
    chalk_arrow(d, (120, 380), (250, 440), S.DIM, kj, 4)
    write(d, (170, 350), "air in", 30, S.DIM, kj, "Bold", "mm")
    write(d, (480, 650), "needs air: no good in space", 30, BAD, A(t, dur, 0.22, 0.32), "Bold", "mm")
    kr = A(t, dur, 0.38, 0.58)
    write(d, (1380, 290), "rocket", 42, S.TXT, kr, "Bold", "mm")
    tank(d, (1180, 340, 1580, 470), "fuel", FUEL, kr)
    tank(d, (1180, 490, 1580, 620), "oxidiser", OXI, (kr - 0.2) / 0.8)
    chalk_arrow(d, (1380, 630), (1380, 700), FIRE, (kr - 0.5) / 0.5, 5)
    write(d, (1380, 740), "burns with no air at all", 30, OK, A(t, dur, 0.65, 0.78), "Bold", "mm")


def s_props(d, t, dur):
    S.chrome(d, "STEP 2 · THE FIRE", "Popular recipes", "Liquid hydrogen, kerosene or methane, each burned with liquid oxygen. Or a solid: fuel and oxidiser mixed together.", t, dur)
    items = [("liquid hydrogen", "+ liquid oxygen", "very cold: about -253 °C", FUEL),
             ("kerosene", "+ liquid oxygen", "a refined, rocket-grade fuel", HI),
             ("methane", "+ liquid oxygen", "a newer favourite", OK),
             ("solid motor", "fuel + oxidiser mixed", "hard to switch off once lit", FIRE)]
    for i, (a, b, c, col) in enumerate(items):
        kk = A(t, dur, 0.05 + i * 0.16, 0.18 + i * 0.16)
        x = 110 + i * 432
        sketch_box(d, (x, 300, x + 400, 680), col, kk)
        write(d, (x + 200, 380), a, 38, col, (kk - 0.2) / 0.8, "Bold", "mm")
        write(d, (x + 200, 450), b, 32, OXI if "oxygen" in b else S.TXT, (kk - 0.3) / 0.7, "Bold", "mm")
        write(d, (x + 200, 600), c, 25, S.DIM, (kk - 0.5) / 0.5, "Regular", "mm")
        if i < 3:
            S.circle(d, (x + 150, 530), 26, mix(S.BG, col, 0.4), col, 4, (kk - 0.4) / 0.6)
            S.circle(d, (x + 250, 530), 26, mix(S.BG, OXI, 0.4), OXI, 4, (kk - 0.4) / 0.6)
        else:
            for j in range(9):
                S.circle(d, (x + 130 + (j % 3) * 70, 505 + (j // 3) * 25), 9, FIRE if j % 2 else OXI, None, k=(kk - 0.4) / 0.6)
    S.pill(d, (960, 760), "liquid oxygen boils at about -183 °C", 26, S.DIM, A(t, dur, 0.78, 0.88))


def s_chamber(d, t, dur):
    S.chrome(d, "STEP 2 · THE FIRE", "The combustion chamber", "Fuel and oxidiser spray in and burn. The gas gets incredibly hot and is squeezed to enormous pressure.", t, dur)
    k = A(t, dur, 0.02, 0.18)
    x0, y0, x1, y1 = 520, 300, 1160, 740
    sketch_box(d, (x0, y0, x1, y1), S.LINE, k, 40, 7, fill=DARK)
    ki = A(t, dur, 0.12, 0.28)
    for j in range(5):
        y = y0 + 70 + j * 75
        chalk_arrow(d, (x0 - 150, y), (x0 + 10, y), FUEL if j % 2 == 0 else OXI, ki, 4)
    write(d, (x0 - 160, y0 - 30), "fuel + oxidiser in", 28, S.TXT, ki, "Bold", "lm")
    dots_box(d, x0 + 30, y0 + 30, x1 - 30, y1 - 30, t, 46, FIRE, A(t, dur, 0.25, 0.4), r=6, speed=2.4)
    kp = A(t, dur, 0.4, 0.55)
    for (a, b) in (((840, 400), (840, 315)), ((840, 640), (840, 725)), ((640, 520), (535, 520))):
        chalk_arrow(d, a, b, HI, kp, 5)
    chalk_arrow(d, (1080, 520), (1260, 520), FIRE, kp, 7)
    write(d, (1240, 470), "to the nozzle", 28, FIRE, kp, "Bold", "lm")
    kl = A(t, dur, 0.6, 0.75)
    write(d, (1260, 610), "around 3,000 °C", 40, FIRE, kl, "Bold", "lm")
    write(d, (1260, 670), "tens to hundreds of", 32, HI, (kl - 0.2) / 0.8, "Bold", "lm")
    write(d, (1260, 715), "times air pressure", 32, HI, (kl - 0.3) / 0.7, "Bold", "lm")
    S.pill(d, (1450, 330), "typical values", 24, S.DIM, kl)


def s_cooling(d, t, dur):
    S.chrome(d, "STEP 2 · THE FIRE", "Hot enough to melt the engine", "So the walls are cooled by the engine's own fuel, which flows through channels in the wall before it's burned.", t, dur)
    k = A(t, dur, 0.02, 0.18)
    up, lo, half, xs = nozzle_walls(380, 520)
    for wall, sg in ((up, -1), (lo, 1)):
        chalk(d, wall, S.LINE, k, 6)
        outer = [(x, y + sg * 46) for x, y in wall]
        chalk(d, outer, S.LINE, k, 6)
    chalk(d, [(380, 380), (380, 660)], S.LINE, k, 6)
    d.polygon(up + list(reversed([(x, y) for x, y in lo])), fill=S.fade(mix(S.BG, FIRE, 0.25), A(t, dur, 0.1, 0.25)))
    kc = A(t, dur, 0.25, 0.5)
    for wall, sg in ((up, -1), (lo, 1)):
        mid = [(x, y + sg * 23) for x, y in wall]
        pts = list(reversed(mid))
        chalk(d, pts, FUEL, kc, 8)
        for i in range(8):
            u = ((i / 8) + t * 0.15) % 1
            seg = grow(pts, u)
            px, py = seg[-1]
            S.circle(d, (px, py), 7, FUEL, None, k=kc)
    write(d, (1700, 250), "cold fuel in", 32, FUEL, kc, "Bold", "mm")
    chalk_arrow(d, (1690, 275), (1540, 300), FUEL, kc, 4)
    ki = A(t, dur, 0.5, 0.62)
    chalk_arrow(d, (330, 300), (390, 450), FUEL, ki, 5)
    write(d, (300, 280), "then burned", 30, FUEL, ki, "Bold", "mm")
    write(d, (700, 520), "about 3,000 °C gas", 34, FIRE, A(t, dur, 0.15, 0.3), "Bold", "mm")
    S.pill(d, (1240, 780), "regenerative cooling", 30, FUEL, A(t, dur, 0.68, 0.8))


def s_pumps(d, t, dur):
    S.chrome(d, "STEP 2 · THE FIRE", "Forcing it in", "To push propellant into a chamber at huge pressure, big liquid engines use turbopumps, spun by burning a little propellant.", t, dur)
    k = A(t, dur, 0.02, 0.2)
    tank(d, (140, 290, 440, 470), "fuel", FUEL, k)
    tank(d, (140, 520, 440, 700), "oxidiser", OXI, k)
    kp = A(t, dur, 0.2, 0.4)
    chalk(d, [(440, 380), (620, 380), (620, 450)], FUEL, kp, 6)
    chalk(d, [(440, 610), (620, 610), (620, 560)], OXI, kp, 6)
    turbine(d, 700, 505, 70, t, A(t, dur, 0.35, 0.37), HI, kp)
    write(d, (700, 620), "pumps", 30, HI, kp, "Bold", "mm")
    turbine(d, 940, 505, 70, t, A(t, dur, 0.35, 0.37), FIRE, A(t, dur, 0.3, 0.45))
    chalk(d, [(770, 505), (870, 505)], S.LINE, A(t, dur, 0.3, 0.45), 8)
    write(d, (940, 620), "turbine", 30, FIRE, A(t, dur, 0.3, 0.45), "Bold", "mm")
    kg = A(t, dur, 0.45, 0.6)
    sketch_box(d, (860, 280, 1020, 360), FIRE, kg, 12, 4)
    write(d, (940, 320), "small burner", 24, FIRE, kg, "Bold", "mm")
    chalk_arrow(d, (940, 362), (940, 430), FIRE, kg, 4)
    kc = A(t, dur, 0.55, 0.72)
    chalk_arrow(d, (770, 450), (1230, 450), S.TXT, kc, 6)
    sketch_box(d, (1240, 360, 1660, 650), S.LINE, kc, 40, 6, fill=DARK)
    dots_box(d, 1270, 390, 1630, 620, t, 20, FIRE, kc, r=5, speed=2.4)
    write(d, (1450, 700), "chamber: high pressure", 30, S.TXT, kc, "Bold", "mm")
    S.pill(d, (960, 790), "small rockets often just pressurise the tanks instead", 24, S.DIM, A(t, dur, 0.78, 0.88))


# ======================================================================= chapter 3: the nozzle
def s_hole(d, t, dur):
    S.chrome(d, "STEP 3 · THE NOZZLE", "Just a hole?", "With a plain hole, hot gas sprays out in all directions, much of it sideways. That's wasted push.", t, dur)
    k = A(t, dur, 0.02, 0.18)
    x0, y0, x1, y1 = 360, 330, 940, 710
    pts = [(940, 480), (940, 330), (360, 330), (360, 710), (940, 710), (940, 560)]
    d.rectangle((x0, y0, x1, y1), fill=S.fade(DARK, k))
    chalk(d, pts, S.LINE, k, 7)
    dots_box(d, x0 + 20, y0 + 20, x1 - 20, y1 - 20, t, 30, FIRE, A(t, dur, 0.1, 0.25), r=6, speed=2.0)
    ks = A(t, dur, 0.3, 0.5)
    for i, ang in enumerate((-60, -35, -15, 0, 15, 35, 60)):
        a = math.radians(ang)
        L = 260 * (0.55 + 0.45 * math.cos(a))
        chalk_arrow(d, (960, 520), (960 + L * math.cos(a), 520 + L * math.sin(a)), FIRE, ks, 5)
    kw = A(t, dur, 0.55, 0.7)
    write(d, (1420, 330), "sideways gas", 34, BAD, kw, "Bold", "mm")
    write(d, (1420, 380), "= wasted push", 34, BAD, kw, "Bold", "mm")
    write(d, (1420, 690), "and not very fast", 34, BAD, A(t, dur, 0.68, 0.8), "Bold", "mm")


def s_converge(d, t, dur):
    S.chrome(d, "STEP 3 · THE NOZZLE", "Squeeze: up to the speed of sound", "First the passage narrows. The gas speeds up, and at the narrowest point, the throat, it reaches the speed of sound.", t, dur)
    k = A(t, dur, 0.02, 0.18)
    half, xs = draw_nozzle(d, k, show_div=0)
    flow_dots(d, t, half, xs[0] + 10, xs[2], 520, A(t, dur, 0.15, 0.3), FIRE, n=22, accel=1.8, speed=0.25)
    kt = A(t, dur, 0.4, 0.55)
    chalk(d, [(xs[2], 300), (xs[2], 740)], HI, kt, 4)
    write(d, (xs[2], 270), "the throat", 34, HI, kt, "Bold", "mm")
    write(d, (xs[2], 780), "speed of sound", 34, HI, A(t, dur, 0.5, 0.65), "Bold", "mm")
    for i, (x, L) in enumerate(((420, 60), (620, 90), (800, 150))):
        chalk_arrow(d, (x, 690), (x + L, 690), S.TXT, A(t, dur, 0.55 + i * 0.06, 0.65 + i * 0.06), 5)
    write(d, (560, 760), "faster and faster", 30, S.TXT, A(t, dur, 0.65, 0.78), "Bold", "mm")
    S.pill(d, (1450, 400), "converging section", 30, S.DIM, A(t, dur, 0.7, 0.82))


def s_diverge(d, t, dur):
    S.chrome(d, "STEP 3 · THE NOZZLE", "Then widen: even faster", "Past the speed of sound, gas does something odd: in a widening passage it speeds up even more, as it expands and cools.", t, dur)
    k = A(t, dur, 0.02, 0.15)
    half, xs = draw_nozzle(d, k)
    flow_dots(d, t, half, xs[0] + 10, xs[3] + 120, 520, A(t, dur, 0.12, 0.25), FIRE, n=34, accel=2.4, speed=0.22)
    kl = A(t, dur, 0.3, 0.45)
    write(d, (xs[0] + 210, 300), "slow", 32, S.TXT, kl, "Bold", "mm")
    write(d, (xs[2], 300), "speed of sound", 32, HI, kl, "Bold", "mm")
    write(d, (xs[3] + 140, 330), "supersonic!", 40, OK, A(t, dur, 0.4, 0.55), "Bold", "mm")
    kh = A(t, dur, 0.55, 0.7)
    write(d, (xs[0] + 210, 800), "hot, high pressure", 30, FIRE, kh, "Bold", "mm")
    chalk_arrow(d, (xs[0] + 400, 800), (xs[3] - 330, 800), S.DIM, kh, 4)
    write(d, (xs[3] - 150, 800), "cooler, much faster", 30, OK, kh, "Bold", "mm")
    S.pill(d, (xs[2], 710), "heat becomes speed", 28, HI, A(t, dur, 0.72, 0.84))


def s_speed(d, t, dur):
    S.chrome(d, "STEP 3 · THE NOZZLE", "How fast is the exhaust?", "Typical exhaust speeds are about two to four and a half kilometres a second: several times faster than a rifle bullet.", t, dur)
    rows = [("rifle bullet (roughly)", 1.0, S.DIM), ("solid motor", 2.6, FIRE), ("kerosene + oxygen", 3.2, HI), ("hydrogen + oxygen", 4.4, FUEL)]
    for i, (lab, v, col) in enumerate(rows):
        kk = A(t, dur, 0.06 + i * 0.15, 0.22 + i * 0.15)
        y = 330 + i * 120
        write(d, (520, y), lab, 34, col, kk, "Bold", "rm")
        L = 1100 * v / 4.6
        chalk(d, [(560, y), (560 + L * clamp(kk), y)], col, 1.0 if kk > 0.01 else 0, 24)
        write(d, (580 + L, y), f"{v:.1f} km/s", 30, col, (kk - 0.7) / 0.3, "Bold", "lm")
    S.pill(d, (960, 790), "rough, typical values in a vacuum", 26, S.DIM, A(t, dur, 0.75, 0.86))


def s_bells(d, t, dur):
    S.chrome(d, "STEP 3 · THE NOZZLE", "Short bells and huge bells", "Near the ground, air pressure limits how far the gas can expand. In space, much bigger bells squeeze out more speed.", t, dur)
    for i, (lab, scale, col, note) in enumerate((("sea-level engine", 1.0, HI, "short bell"), ("vacuum engine", 2.0, OK, "huge bell"))):
        kk = A(t, dur, 0.05 + i * 0.3, 0.25 + i * 0.3)
        cx = 560 + i * 820
        write(d, (cx, 290), lab, 40, col, kk, "Bold", "mm")
        sketch_box(d, (cx - 70, 340, cx + 70, 440), S.LINE, kk, 20, 5, fill=DARK)
        bell = [(cx - 28, 440), (cx - 28 - 50 * scale, 440 + 110 * scale ** 0.9), (cx + 28 + 50 * scale, 440 + 110 * scale ** 0.9), (cx + 28, 440)]
        chalk(d, [bell[0], bell[1]], col, kk, 6)
        chalk(d, [bell[3], bell[2]], col, kk, 6)
        ey = bell[1][1]
        spread = 1.0 if i == 0 else 3.2
        L = 170 if i == 0 else 180
        fl = 1 + 0.06 * math.sin(t * 23)
        hw = (bell[2][0] - bell[1][0]) / 2
        plume = [(bell[1][0] + 4, ey), (cx - hw * 0.6 - 40 * spread, ey + L * 0.6 * fl), (cx, ey + L * fl),
                 (cx + hw * 0.6 + 40 * spread, ey + L * 0.6 * fl), (bell[2][0] - 4, ey)]
        kf = (kk - 0.5) / 0.5
        if kf > 0.01:
            d.polygon(plume, fill=S.fade(mix(S.BG, FIRE, 0.6), kf))
            chalk(d, plume, FIRE, kf, 4)
        write(d, (cx + 150 + 30 * scale, 500), note, 30, col, (kk - 0.4) / 0.6, "Bold", "lm")
    kp = A(t, dur, 0.68, 0.8)
    write(d, (560, 790), "air keeps the plume narrow", 28, S.DIM, kp, "Regular", "mm")
    write(d, (1380, 790), "used only high up or in space", 28, S.DIM, kp, "Regular", "mm")


def s_thrust(d, t, dur):
    S.chrome(d, "STEP 3 · THE NOZZLE", "Thrust in one line", "Thrust is roughly how much mass you throw out each second, times how fast it leaves. Plus a small pressure term.", t, dur)
    k = A(t, dur, 0.04, 0.2)
    sketch_box(d, (200, 300, 1720, 430), HI, k)
    write(d, (960, 365), "thrust  =  mass per second  ×  exhaust speed", 50, S.TXT, (k - 0.2) / 0.8, "Bold", "mm")
    write(d, (960, 470), "(+ a pressure term at the nozzle exit)", 28, S.DIM, A(t, dur, 0.2, 0.3), "Regular", "mm")
    ke = A(t, dur, 0.4, 0.55)
    write(d, (260, 570), "example:", 34, HI, ke, "Bold", "lm")
    write(d, (440, 570), "1,000 kg/s  ×  3,000 m/s  =  3,000,000 newtons", 38, S.TXT, ke, "Bold", "lm")
    kw = A(t, dur, 0.62, 0.76)
    write(d, (440, 650), "enough to hold up about 300 tonnes against gravity", 34, OK, kw, "Bold", "lm")
    S.pill(d, (960, 760), "example numbers", 26, S.DIM, A(t, dur, 0.78, 0.88))


# ======================================================================= chapter 4: fuel maths
def s_heavy(d, t, dur):
    S.chrome(d, "STEP 4 · FUEL MATHS", "A rocket must lift its own fuel", "Every kilogram of propellant has to be carried until it's burned. So a launch rocket is mostly propellant.", t, dur)
    k = A(t, dur, 0.02, 0.2)
    rocket(d, 520, 545, 0.85, k, flame=0.7 * A(t, dur, 0.15, 0.3), t=t)
    kb = A(t, dur, 0.3, 0.5)
    x0, x1 = 1000, 1700
    sketch_box(d, (x0, 330, x1, 430), S.LINE, kb, 10, 4)
    split = x0 + (x1 - x0) * 0.9 * clamp(kb)
    if split > x0 + 30: d.rounded_rectangle((x0 + 6, 336, split, 424), 8, fill=S.fade(mix(S.BG, FIRE, 0.55), kb))
    write(d, (x0 + 30, 380), "propellant", 34, S.TXT, kb, "Bold", "lm")
    write(d, (1350, 290), "launch mass (typical)", 30, S.DIM, kb, "Regular", "mm")
    kl = A(t, dur, 0.5, 0.62)
    write(d, (1350, 490), "around 90% propellant", 40, FIRE, kl, "Bold", "mm")
    write(d, (1350, 560), "the rest: tanks, engines, payload", 32, S.TXT, (kl - 0.3) / 0.7, "Regular", "mm")
    write(d, (1350, 680), "more fuel = more weight to lift", 34, HI, A(t, dur, 0.7, 0.82), "Bold", "mm")


def s_equation(d, t, dur):
    S.chrome(d, "STEP 4 · FUEL MATHS", "The rocket equation", "The speed you can gain depends on exhaust speed, times the log of full mass over empty mass. Fast exhaust matters most.", t, dur)
    k = A(t, dur, 0.04, 0.22)
    sketch_box(d, (160, 290, 1760, 430), HI, k)
    write(d, (960, 360), "speed gained  =  exhaust speed  ×  ln( full mass ÷ empty mass )", 44, S.TXT, (k - 0.2) / 0.8, "Bold", "mm")
    S.pill(d, (960, 470), "the Tsiolkovsky rocket equation", 26, S.DIM, A(t, dur, 0.2, 0.3))
    kl = A(t, dur, 0.4, 0.58)
    sketch_box(d, (180, 560, 900, 760), FUEL, kl)
    write(d, (540, 610), "double the exhaust speed:", 32, FUEL, (kl - 0.2) / 0.8, "Bold", "mm")
    write(d, (540, 680), "double the speed gained", 36, S.TXT, (kl - 0.4) / 0.6, "Bold", "mm")
    kr = A(t, dur, 0.58, 0.76)
    sketch_box(d, (1020, 560, 1740, 760), BAD, kr)
    write(d, (1380, 610), "double the fuel:", 32, BAD, (kr - 0.2) / 0.8, "Bold", "mm")
    write(d, (1380, 680), "much less than double", 36, S.TXT, (kr - 0.4) / 0.6, "Bold", "mm")


def s_orbit(d, t, dur):
    S.chrome(d, "STEP 4 · FUEL MATHS", "What orbit costs", "Low orbit means about 7.8 kilometres a second sideways. With gravity and drag, a launch needs roughly 9 to 10 in total.", t, dur)
    ke = A(t, dur, 0.02, 0.2)
    if ke > 0.01:
        chalk(d, [(W / 2 + 900 * math.cos(a), 1450 + 900 * math.sin(a)) for a in [math.pi + 0.81 + i * (math.pi - 1.62) / 40 for i in range(41)]], OK, ke, 6)
    write(d, (W / 2, 640), "Earth", 34, OK, ke, "Bold", "mm")
    ko = A(t, dur, 0.15, 0.35)
    pts = [(W / 2 + 1040 * math.cos(a), 1450 + 1040 * math.sin(a)) for a in [math.pi + 0.68 + i * (math.pi - 1.36) / 40 for i in range(41)]]
    for i in range(0, 40, 2):
        chalk(d, [pts[i], pts[i + 1]], S.DIM, ko, 3)
    rocket(d, W / 2, 410, 0.35, ko, ang=math.radians(90), flame=0.6, t=t)
    thrust_arrow(d, (W / 2 + 160, 410), (W / 2 + 400, 410), A(t, dur, 0.3, 0.42), "about 7.8 km/s", OK, size=32)
    kb = A(t, dur, 0.5, 0.65)
    write(d, (160, 300), "budget to orbit:", 30, S.DIM, kb, "Regular", "lm")
    write(d, (160, 350), f"about {DV_ORBIT:.1f} km/s", 40, HI, kb, "Bold", "lm")
    kx = A(t, dur, 0.66, 0.8)
    write(d, (1780, 270), f"with {VE_EX:.0f} km/s exhaust:", 30, S.DIM, kx, "Regular", "rm")
    write(d, (1780, 320), f"full ÷ empty about {RATIO:.0f}", 38, FIRE, kx, "Bold", "rm")
    write(d, (1780, 375), f"= {PROP_FRAC * 100:.0f}% propellant", 38, BAD, (kx - 0.3) / 0.7, "Bold", "rm")
    S.pill(d, (1600, 440), "example numbers", 24, S.DIM, kx)


def s_stages(d, t, dur):
    S.chrome(d, "STEP 4 · FUEL MATHS", "Throw away the empty tanks", "That's why rockets use stages. When a stage runs dry, it drops off, and a lighter rocket carries on.", t, dur)
    k = A(t, dur, 0.02, 0.18)
    sep = A(t, dur, 0.35, 0.75)
    # two-stage stack: upper stage moves up, lower stage drifts down and tilts
    cx = 1300
    up_y = 480 - 170 * sep
    lo_y = 630 + 80 * sep
    # lower stage: a plain cylinder with engine
    lo = [(-50, -90), (50, -90), (50, 90), (-50, 90)]
    P = lambda pts, y, a: rot(pts, cx, y, a)
    ang = 0.5 * sep
    d.polygon(P(lo, lo_y, ang), fill=S.fade(DARK, k))
    chalk(d, P(lo + [lo[0]], lo_y, ang), S.DIM if sep > 0.05 else S.TXT, k, 5)
    chalk(d, P([(-24, 90), (-40, 135), (40, 135), (24, 90)], lo_y, ang), S.DIM, k, 5)
    if sep < 0.05:
        flame_shape(d, *P([(0, 90)], lo_y, 0)[0], 0.7, 0, 0.5, t, k, y0=45)
    rocket(d, cx, up_y, 0.5, k, flame=0.6 * clamp((sep - 0.15) / 0.2), t=t)
    write(d, (cx - 200, lo_y), "stage 1: empty, dropped", 34, S.DIM, A(t, dur, 0.5, 0.65), "Bold", "rm")
    write(d, (cx - 200, up_y - 40), "stage 2: lighter, keeps going", 34, OK, A(t, dur, 0.6, 0.75), "Bold", "rm")
    S.pill(d, (560, 780), "no wasted push on empty tanks", 28, HI, A(t, dur, 0.78, 0.88))


# ======================================================================= chapter 5: steering and space
def s_gimbal(d, t, dur):
    S.chrome(d, "STEP 5 · STEERING", "Tilt the engine", "To steer, the engine swivels by a few degrees. The push no longer lines up with the centre, so the rocket turns.", t, dur)
    k = A(t, dur, 0.02, 0.2)
    tl = math.radians(7) * A(t, dur, 0.3, 0.45)
    turn = math.radians(-12) * A(t, dur, 0.5, 0.85)
    rocket(d, 700, 520, 0.8, k, ang=turn, flame=0.9, t=t, tilt=tl)
    cm = rot([(0, -40 * 0.8)], 700, 520, turn)[0]
    kc = A(t, dur, 0.2, 0.35)
    S.circle(d, cm, 16, None, HI, 4, kc)
    chalk(d, [(cm[0] - 16, cm[1]), (cm[0] + 16, cm[1])], HI, kc, 3)
    chalk(d, [(cm[0], cm[1] - 16), (cm[0], cm[1] + 16)], HI, kc, 3)
    write(d, (cm[0] + 90, cm[1] - 30), "centre of mass", 28, HI, kc, "Bold", "lm")
    ka = A(t, dur, 0.4, 0.55)
    write(d, (1150, 420), "engine tilts a few degrees", 34, FIRE, ka, "Bold", "lm")
    write(d, (1150, 490), "push is off-centre", 34, S.TXT, A(t, dur, 0.5, 0.62), "Bold", "lm")
    write(d, (1150, 560), "rocket rotates", 34, OK, A(t, dur, 0.6, 0.72), "Bold", "lm")
    pts = [(700 + 270 * math.cos(a), 520 + 270 * math.sin(a)) for a in [math.radians(-60 - i * 3) for i in range(21)]]
    kr = A(t, dur, 0.6, 0.75)
    chalk(d, pts[:-1], OK, kr, 5)
    if kr > 0.95: chalk_arrow(d, pts[-4], pts[-1], OK, 1.0, 5)
    S.pill(d, (1400, 690), "small thrusters steer in space too", 26, S.DIM, A(t, dur, 0.76, 0.88))


def s_space(d, t, dur):
    S.chrome(d, "STEP 5 · IN SPACE", "Engine off, still moving", "With no air to slow it, a spacecraft coasts with its engine off. To slow down, it turns round and fires backwards.", t, dur)
    k = A(t, dur, 0.02, 0.15)
    for i in range(22):
        x, y = (i * 331) % 1800 + 60, (i * 173) % 480 + 270
        S.circle(d, (x, y), 3, S.DIM, None, k=k)
    burn = A(t, dur, 0.05, 0.2)
    coast = A(t, dur, 0.2, 0.55)
    x = 300 + 700 * coast
    for j in range(int(18 * coast)):
        xx = 300 + j * 40
        chalk(d, [(xx, 420), (xx + 18, 420)], S.DIM, k, 3)
    rocket(d, x, 420, 0.45, k, ang=math.radians(90), flame=(1 - coast) * burn if coast < 0.1 else 0, t=t)
    write(d, (x, 520), "engine off: coasting", 30, OK, A(t, dur, 0.3, 0.42), "Bold", "mm")
    kr = A(t, dur, 0.6, 0.75)
    rocket(d, 1550, 420, 0.45, kr, ang=math.radians(-90), flame=0.8, t=t)
    write(d, (1550, 300), "to slow down:", 30, S.TXT, kr, "Bold", "mm")
    write(d, (1550, 540), "turn round, fire forwards", 30, BAD, kr, "Bold", "mm")
    S.pill(d, (960, 720), "a burn changes speed; coasting keeps it", 28, HI, A(t, dur, 0.78, 0.88))


# ======================================================================= recap + end
def s_recap(d, t, dur):
    S.chrome(d, "RECAP", "How a rocket pushes on nothing", "Throw gas back, it pushes you forward. Burn your own oxidiser, speed the gas up in a nozzle, and drop empty stages.", t, dur)
    rows = [("1", "throw mass back, get pushed forward"), ("2", "carries its own oxidiser"),
            ("3", "hot gas at enormous pressure"), ("4", "nozzle: squeeze, then widen"),
            ("5", "fast exhaust beats more fuel"), ("6", "stages + a swivelling engine")]
    for i, (n, s_) in enumerate(rows):
        kk = A(t, dur, 0.05 + i * 0.12, 0.15 + i * 0.12)
        col, row = i % 2, i // 2
        x, y = 140 + col * 830, 280 + row * 165
        sketch_box(d, (x, y, x + 800, y + 140), S.LINE, kk)
        write(d, (x + 40, y + 70), n, 56, HI, kk, "Bold", "lm")
        write(d, (x + 100, y + 70), s_, 34, S.TXT, (kk - 0.3) / 0.7, "Bold", "lm")


def s_end(d, t, dur):
    k = A(t, dur, 0.02, 0.14)
    write(d, (W // 2, 250), "NEXT EPISODE", 40, S.ACCENT, k, "Bold", "mm")
    write(d, (W // 2, 370), "How does your phone keep a call", 80, S.TXT, A(t, dur, 0.08, 0.3), "Bold", "mm")
    write(d, (W // 2, 465), "going between cell towers?", 80, S.TXT, A(t, dur, 0.18, 0.4), "Bold", "mm")
    ke = A(t, dur, 0.4, 0.55)
    for cx in (720, 1200):
        chalk(d, [(cx - 50, 800), (cx, 600), (cx + 50, 800)], S.ACCENT, ke, 5)
        chalk(d, [(cx - 30, 720), (cx + 30, 720)], S.ACCENT, ke, 4)
        for r in (40, 70):
            chalk(d, [(cx + r * math.cos(a), 600 + r * math.sin(a)) for a in [(-0.7 + j * 0.07) for j in range(21)]], S.ACCENT, ke, 4)
    sketch_box(d, (930, 660, 990, 760), HI, A(t, dur, 0.5, 0.62), 10, 4)
    write(d, (W // 2, 880), "Subscribe so you don't miss it", 40, S.DIM, A(t, dur, 0.6, 0.75), "Regular", "mm")


# ======================================================================= scenes + narration
SCENES = [
    ("01_hook", s_hook, 12), ("02_cover", s_cover, 12),
    ("03_skate", s_skate, 16), ("04_momentum", s_momentum, 16), ("05_balloon", s_balloon, 16), ("06_vacuum", s_vacuum, 16),
    ("07_oxidiser", s_oxidiser, 16), ("08_props", s_props, 16), ("09_chamber", s_chamber, 16), ("10_cooling", s_cooling, 16),
    ("11_pumps", s_pumps, 16),
    ("12_hole", s_hole, 14), ("13_converge", s_converge, 16), ("14_diverge", s_diverge, 16), ("15_speed", s_speed, 16),
    ("16_bells", s_bells, 16), ("17_thrust", s_thrust, 16),
    ("18_heavy", s_heavy, 16), ("19_equation", s_equation, 16), ("20_orbit", s_orbit, 16), ("21_stages", s_stages, 16),
    ("22_gimbal", s_gimbal, 16), ("23_space", s_space, 16),
    ("24_recap", s_recap, 16), ("25_end", s_end, 8),
]

NARRATION = {
 "01_hook": "Here's a rocket, far out in space. There's no air out here at all. Nothing to push against. So how does it push itself forward? Many people think rockets push against the air. They don't. In fact, a rocket engine works better in space.",
 "02_cover": "Right. Here's the plan. First, the push: what a rocket really pushes on. Then the fire: how it burns with no air. Then the nozzle, the clever bit. Then the fuel maths, and why rockets are mostly fuel. And finally, how a rocket steers, and moves in space.",
 "03_skate": "Step one: the push. Imagine standing on a skateboard, holding a pile of heavy balls. Throw one backwards, hard, and you roll forwards. Throw another, and you speed up a little more. Notice there's no wall behind you. You're not pushing on the air. You're pushing on the balls you throw.",
 "04_momentum": "That's Newton's third law. Push something backwards, and it pushes you forwards, just as hard. A rocket does exactly this, but instead of balls, it throws out hot gas, enormously fast. A big, heavy rocket gains speed slowly. A small mass of gas leaves very fast. The momentum balances.",
 "05_balloon": "But where does the push actually land on the rocket? Think of a balloon. The gas inside pushes outward on every wall, equally. Now open the neck. At the opening, there's no wall, so nothing to push on. But the wall opposite still gets pushed. That unbalanced push is the thrust.",
 "06_vacuum": "So what does the air do? It mostly gets in the way. Down at sea level, the air presses back on the gas leaving the nozzle. Take the air away, in space, and that back-pressure disappears. So the very same engine makes more thrust in a vacuum than on the ground.",
 "07_oxidiser": "Step two: the fire. Burning needs oxygen. A jet engine gulps its oxygen from the air around it, so it can't work in space. A rocket carries its own oxidiser, in a separate tank, next to the fuel. So it can burn anywhere, with no air at all.",
 "08_props": "There are a few popular recipes. Liquid hydrogen with liquid oxygen. Kerosene, a refined fuel, with liquid oxygen. Or methane with liquid oxygen. The liquid gases have to be kept extremely cold. Or there's the solid motor, where fuel and oxidiser are mixed together in a rubbery solid. Once a solid motor is lit, it's hard to switch off.",
 "09_chamber": "Fuel and oxidiser are sprayed into the combustion chamber, and burn. The gas gets incredibly hot, typically around three thousand degrees Celsius. And it's squeezed to enormous pressure, typically tens to hundreds of times normal air pressure. All that pressure pushes on the walls, and the only way out is the nozzle.",
 "10_cooling": "Now, here's a problem. Three thousand degrees is hotter than the melting point of most metals. So many engines use their own fuel as a coolant. Before it's burned, the cold fuel flows through narrow channels inside the walls, carrying the heat away. It's called regenerative cooling.",
 "11_pumps": "And there's another problem. To get propellant into a chamber at such high pressure, you need serious pumps. Big liquid engines use turbopumps. A small burner uses a little of the propellant to make hot gas, which spins a turbine, which drives the pumps. Smaller rockets often just pressurise their tanks instead.",
 "12_hole": "Step three: the nozzle. Suppose the hot gas just escaped through a plain hole. It would spray out in all directions, and much of it would go sideways. Sideways gas is wasted push. And it wouldn't leave especially fast either. We want every bit of gas going straight back, as fast as possible.",
 "13_converge": "So first, the passage narrows. As the gas is squeezed through a narrowing channel, it speeds up. At the narrowest point, called the throat, it reaches the speed of sound, for that hot gas. And here's the strange part: it can't go any faster in a narrowing channel.",
 "14_diverge": "So then the nozzle widens out. Once the gas is past the speed of sound, a widening passage makes it speed up even more. As it expands, it cools down, and its heat and pressure turn into speed, all aimed straight backwards. That's the bell shape you see on every rocket engine.",
 "15_speed": "How fast does the gas leave? Typical exhaust speeds are about two to four and a half kilometres a second. A solid motor is towards the bottom. Kerosene and oxygen is in the middle. Hydrogen and oxygen is near the top. That's several times faster than a rifle bullet.",
 "16_bells": "And the bell's size matters. Near the ground, outside air pressure limits how far the gas can usefully expand, so sea-level engines have shorter bells. In space, there's nothing pressing back, so engines made for space use huge bells, to squeeze out even more speed.",
 "17_thrust": "So here's thrust in one line. It's roughly the mass of gas you throw out each second, times how fast it leaves, plus a small pressure term at the nozzle exit. For example: a thousand kilograms a second, leaving at three thousand metres a second, gives three million newtons. Enough to hold up about three hundred tonnes.",
 "18_heavy": "Step four: the fuel maths. Here's the catch. A rocket has to carry every kilogram of propellant until it's burned. So adding more fuel also adds more weight to lift. That's why a typical launch rocket is mostly propellant, often around ninety percent of its mass at liftoff. The tanks, engines and payload are the rest.",
 "19_equation": "This is captured by the rocket equation. The speed a rocket can gain is its exhaust speed, times the natural log of its full mass divided by its empty mass. Double the exhaust speed, and you double the speed you can gain. But doubling the fuel gives you much less than double. That's why fast exhaust is so prized.",
 "20_orbit": "Now, what does orbit cost? To stay in low orbit, you need about seven point eight kilometres a second, sideways. Add the losses to gravity and air drag on the way up, and a launch needs roughly nine to ten in total. With an example exhaust speed of three kilometres a second, the full rocket would have to be about twenty-three times heavier than the empty one. That's ninety-six percent propellant.",
 "21_stages": "Building one tank that light is extremely hard. So rockets use stages. When the first stage runs out of propellant, it drops away, along with its heavy engines and empty tanks. The next stage lights up, and pushes a much lighter rocket. No push is wasted carrying empty tanks.",
 "22_gimbal": "Step five: steering. A rocket can't rely on the air to steer, the way a plane does, and in space there's no air at all. Instead, the engine swivels, usually by just a few degrees. Now the push doesn't line up with the rocket's centre of mass, so the rocket starts to rotate. In space, small thrusters can do the turning too.",
 "23_space": "And once it's in space, the engine doesn't need to keep running. With no air to slow it down, a spacecraft simply coasts, at the same speed, with its engine off. A burn changes its speed. To slow down, it turns round and fires its engine forwards.",
 "24_recap": "Right, let's recap. A rocket throws mass backwards, and gets pushed forwards. It carries its own oxidiser, so it works without air. It makes hot gas at enormous pressure. A nozzle squeezes, then widens, to turn heat into speed. Fast exhaust beats more fuel. And stages and a swivelling engine do the rest.",
 "25_end": "Next episode: how does your phone keep a call going as you move between cell towers? Thanks for watching, and subscribe, so you don't miss it.",
}
OUTPUT = "rocket_engines_ep38_narrated.mp4"


def render(name, fn, dur): S.render_to("ep38", name, fn, dur)


if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(S.preview("ep38", SCENES))
