"""Tech 101, episode 18: How does a satellite stay up without falling back to Earth? Style: paper. Format: myth-buster."""
import math, sys
import numpy as np
from PIL import Image, ImageDraw
import style
from style import clamp, ease, prog, pop, grow, mix
from ep5 import stamp, tick_mark, cross_mark
from ep15 import dashed, dot, poly, panel

S = style.get("paper")
W, H, FPS = S.W, S.H, S.FPS
VOICE, SPEED, LANG = S.VOICE, S.SPEED, S.LANG

# one colour per idea, used the same way in every scene
GRAV = S.BAD            # gravity pulls
VEL = S.ACCENT          # sideways speed
SATC = S.HILITE         # satellites
AIRC = S.EXTRA          # air / atmosphere
OCEAN, OCEAN_D = (98, 150, 214), (70, 116, 184)
LAND = (116, 180, 104)
ROCK = (168, 150, 130)
SUN = (246, 176, 40)

# ---------------- timing helpers ----------------
BASE = 12.0
def tl(t, dur): return t * BASE / max(dur, 1e-6)
def kin(T, a, d=0.45): return prog(T, a, a + d)
def drop(T, a, dist=60): return (1 - pop(T, a, a + 0.6)) * dist
def popk(T, a, d=0.55): return pop(T, a, a + d)

# ---------------- drawing helpers ----------------
LANDS = [(-2.2, 0.45, 0.28, 0.2), (-0.6, 0.55, 0.22, 0.3), (1.2, 0.5, 0.3, 0.18), (2.6, 0.32, 0.18, 0.14), (0.3, 0.1, 0.15, 0.12)]

def earth(d, c, r, k=1.0, st=None, spin=0.0, air=0.0):
    """A generic cut-out Earth (made-up land blobs). air > 0 draws a pale atmosphere ring that thick (px)."""
    st = st or S
    if k <= 0.01: return
    if air > 0:
        st.circle(d, c, r + air, mix(st.BG, AIRC, 0.22), None, k=k, shadow=False)
    st.circle(d, c, r, OCEAN, None, k=k)
    for a, f, rx, ry in LANDS:
        a2 = a + spin
        x, y = c[0] + r * f * math.cos(a2), c[1] + r * f * math.sin(a2)
        d.ellipse([x - rx * r, y - ry * r, x + rx * r, y + ry * r], fill=st.fade(LAND, k))

def rot(pts, c, ang):
    ca, sa = math.cos(ang), math.sin(ang)
    return [(c[0] + x * ca - y * sa, c[1] + x * sa + y * ca) for x, y in pts]

def sat(d, c, s=1.0, k=1.0, st=None, ang=0.0, col=None):
    """A generic satellite: a body with two solar panels."""
    st = st or S
    if k <= 0.01: return
    col = col or SATC
    for sx in (-1, 1):
        p = [(sx * 22 * s, -14 * s), (sx * 74 * s, -14 * s), (sx * 74 * s, 14 * s), (sx * 22 * s, 14 * s)]
        poly(d, rot(p, c, ang), st.BLUE, k, shadow=False, st=st)
        for j in (40, 57):
            q = rot([(sx * j * s, -14 * s), (sx * j * s, 14 * s)], c, ang)
            st.line(d, q, mix(st.BLUE, st.PANEL, 0.5), max(2, int(3 * s)), k)
    body = [(-22 * s, -22 * s), (22 * s, -22 * s), (22 * s, 22 * s), (-22 * s, 22 * s)]
    poly(d, rot(body, c, ang), col, k, st=st)

def rocket(d, c, s=1.0, ang=0.0, k=1.0, st=None, flame=0.0):
    """Generic rocket pointing up when ang=0 (ang in radians, clockwise on screen)."""
    st = st or S
    if k <= 0.01: return
    if flame > 0.02:
        fl = [(-12 * s, 60 * s), (0, (60 + 70 * flame) * s), (12 * s, 60 * s)]
        poly(d, rot(fl, c, ang), S.HILITE, k, shadow=False, st=st)
    body = [(0, -80 * s), (18 * s, -46 * s), (18 * s, 60 * s), (-18 * s, 60 * s), (-18 * s, -46 * s)]
    for sx in (-1, 1):
        fin = [(sx * 18 * s, 20 * s), (sx * 38 * s, 62 * s), (sx * 18 * s, 56 * s)]
        poly(d, rot(fin, c, ang), S.BAD, k, shadow=False, st=st)
    poly(d, rot(body, c, ang), st.PANEL, k, outline=st.LINE, width=max(2, int(3 * s)), st=st)
    w = rot([(0, -14 * s)], c, ang)[0]
    st.circle(d, w, 8 * s, OCEAN, None, k=k, shadow=False)

def arc_ground(d, cx, cy, R, x0, x1, ybot, col, k=1.0, st=None):
    """Top of a huge circle (centre cx, cy, radius R) between x0..x1, filled down to ybot."""
    st = st or S
    if k <= 0.01: return
    pts = [(x, cy - math.sqrt(max(0, R * R - (x - cx) ** 2))) for x in np.linspace(x0, x1, 120)]
    d.polygon(pts + [(x1, ybot), (x0, ybot)], fill=st.fade(col, k))

def dashed_circle(d, c, r, col, width=3, k=1.0, n=72, st=None, a0=0.0, a1=2 * math.pi):
    st = st or S
    if k <= 0.01: return
    for i in range(0, n, 2):
        u0, u1 = a0 + (a1 - a0) * i / n, a0 + (a1 - a0) * (i + 1) / n
        st.line(d, [(c[0] + r * math.cos(u0), c[1] + r * math.sin(u0)), (c[0] + r * math.cos(u1), c[1] + r * math.sin(u1))], col, width, k)

def mountain_cannon(d, top, s=1.0, k=1.0, st=None):
    """A little mountain whose peak is at `top`, with a cannon pointing right."""
    st = st or S
    if k <= 0.01: return
    x, y = top
    poly(d, [(x - 70 * s, y + 70 * s), (x, y), (x + 70 * s, y + 70 * s)], ROCK, k, st=st)
    st.box(d, (x - 6 * s, y - 22 * s, x + 46 * s, y - 4 * s), st.LINE, None, int(6 * s), 0, k, shadow=False)
    st.circle(d, (x, y - 8 * s), 13 * s, st.LINE, None, k=k, shadow=False)

def orbit_path(v, r0=1.0, rmin=0.75, tmax=7.0, n=4000, rmax=9.0):
    """Integrate a cannonball fired sideways from the top (0, r0) at speed v (GM = 1). Returns math-space points."""
    x, y, vx, vy = 0.0, r0, v, 0.0
    dt = tmax / n
    pts = [(x, y)]
    ang = 0.0
    for _ in range(n):
        r3 = (x * x + y * y) ** 1.5
        vx -= x / r3 * dt; vy -= y / r3 * dt
        x += vx * dt; y += vy * dt
        pts.append((x, y))
        r = math.hypot(x, y)
        if r < rmin or r > rmax: break
        if len(pts) > 10 and abs(x) < 0.02 and y > 0 and pts[-2][0] < 0: break    # back at the start
    return pts

_PATHS = {}
def path_px(v, c, scale, rmin, start_ang=-math.pi / 2, rmax=9.0):
    key = (v, rmin, rmax)
    if key not in _PATHS: _PATHS[key] = orbit_path(v, 1.0, rmin, rmax=rmax)
    # math: start at (0, 1) moving +x (clockwise when y is up). Rotate so the start sits at start_ang on screen.
    out = []
    rot_a = start_ang - (-math.pi / 2)
    ca, sa = math.cos(rot_a), math.sin(rot_a)
    for x, y in _PATHS[key]:
        sx, sy = x, -y                     # screen coordinates: y down
        out.append((c[0] + scale * (sx * ca - sy * sa), c[1] + scale * (sx * sa + sy * ca)))
    return out

def myth_card(d, t, dur, n, quote, icon):
    T = tl(t, dur)
    k = kin(T, 0.3)
    oy = drop(T, 0.3, 70)
    S.box(d, (300, 260 + oy, 1620, 800 + oy), S.PANEL, None, 30, 0, k)
    S.pill(d, (420, 320 + oy), f"MYTH {n}", 34, GRAV, k, anchor="lm")
    for i, ln in enumerate(quote):
        S.text(d, (420, 410 + i * 88 + oy), ln, 72, S.TXT, "Bold", "la", k=kin(T, 0.8 + i * 0.3))
    icon(d, T, (1400, 600 + oy), kin(T, 1.6))
    if T > 7.6:
        stamp(d, (1360, 360), "FALSE!", GRAV, 70, -8, kin(T, 7.6), popk(T, 7.6))
    S.text(d, (420, 730 + oy), "“common belief”", 30, S.DIM, "SemiBold", "lm", k=kin(T, 1.4))

# ================= scenes =================
def s_hook(d, t, dur):
    S.chrome(d, "", "It's falling right now", "A space station is falling toward Earth every second. It never lands. Why?", t, dur)
    T = tl(t, dur)
    c = (560, 545)
    earth(d, c, 180, kin(T, 0.2), air=10)
    dashed_circle(d, c, 290, mix(S.BG, S.LINE, 0.5), 3, kin(T, 0.8))
    a = -math.pi / 2 + max(0, T - 1.0) * 0.25
    p = (c[0] + 290 * math.cos(a), c[1] + 290 * math.sin(a))
    ks = kin(T, 1.0)
    sat(d, p, 0.75, ks, ang=a + math.pi / 2)
    if T > 2.0:
        tang = (-math.sin(a), math.cos(a))
        tang = (math.cos(a + math.pi / 2), math.sin(a + math.pi / 2))
        S.arrow(d, p, (p[0] + 150 * tang[0], p[1] + 150 * tang[1]), VEL, 7, kin(T, 2.0))
    if T > 3.0:
        S.arrow(d, p, (p[0] - 95 * math.cos(a), p[1] - 95 * math.sin(a)), GRAV, 7, kin(T, 3.0))
    S.pill(d, (560, 830), "not to scale", 22, S.LINE, kin(T, 1.2))
    for i, (big, small, col) in enumerate((("Falling", "toward Earth, every second", GRAV),
                                           ("25+ years", "and still falling", S.TXT),
                                           ("0 landings", "it never hits the ground", S.GOOD))):
        st = 3.8 + i * 1.1
        kk = kin(T, st)
        if kk <= 0.01: continue
        y = 270 + i * 175 + drop(T, st, 40)
        S.box(d, (1000, y, 1760, y + 145), S.PANEL, None, 24, 0, kk)
        S.text(d, (1040, y + 50), big, 56, col, "Bold", "lm", k=kk)
        S.text(d, (1040, y + 108), small, 30, S.DIM, "SemiBold", "lm", k=kk)
    if T > 8.6:
        stamp(d, (1580, 250), "WHY?", S.HILITE, 52, 6, kin(T, 8.6), popk(T, 8.6))

def s_cover(d, t, dur):
    S.chrome(d, "", "Here's the plan", "Three myths to bust, one big idea, why higher is slower, and why nothing stays up forever.", t, dur)
    T = tl(t, dur)
    items = [("MYTH 1", "There's no gravity in space", GRAV), ("BIG IDEA", "An orbit is falling sideways", VEL),
             ("MYTH 2", "Satellites need engines to stay up", GRAV), ("BONUS", "Why higher orbits are slower", S.BLUE),
             ("MYTH 3", "Satellites stay up forever", GRAV)]
    hi = int(t / 1.3) % 5 if T > 5.0 else -1
    for i, (tag, txt, c) in enumerate(items):
        st = 0.5 + i * 0.6
        kk = kin(T, st, 0.35)
        if kk <= 0.01: continue
        y = 255 + i * 118 + drop(T, st, 40)
        S.box(d, (330, y, 1590, y + 100), S.PANEL, c if i == hi else None, 22, 5, kk)
        S.box(d, (350, y + 20, 590, y + 80), c, None, 20, 0, kk, shadow=False)
        S.text(d, (470, y + 50), tag, 32, S.ON_ACCENT, "Bold", "mm", k=kk)
        S.text(d, (630, y + 50), txt, 44, S.TXT, "Bold", "lm", k=kk)
        if tag.startswith("MYTH"):
            cross_mark(d, (1520, y + 50), 40 * max(0.01, popk(T, 6.0 + i * 0.2)), GRAV, kin(T, 6.0 + i * 0.2))

# ---------- MYTH 1 ----------
def icon_nograv(d, T, c, k):
    earth(d, c, 110, k)
    for i in range(8):
        a = i * math.pi / 4
        p0 = (c[0] + 210 * math.cos(a), c[1] + 210 * math.sin(a))
        p1 = (c[0] + 140 * math.cos(a), c[1] + 140 * math.sin(a))
        S.arrow(d, p0, p1, GRAV, 6, k * (0.35 + 0.65 * (0.5 + 0.5 * math.sin(T * 2 + i))))
    S.pill(d, (c[0], c[1] - 250), "gravity off?", 28, S.LINE, k)

def s_myth1(d, t, dur):
    S.chrome(d, "MYTH 1 · NO GRAVITY UP THERE", "“There's no gravity in space”", "Astronauts float, so gravity must switch off up there. Right? Let's check.", t, dur)
    myth_card(d, t, dur, 1, ["There's no", "gravity in space"], icon_nograv)

def s_gravity(d, t, dur):
    S.chrome(d, "MYTH 1 · NO GRAVITY UP THERE", "Gravity is still about 90% up there", "A station about 400 km up is barely above Earth's surface, so gravity is still about 90% as strong.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    panel(d, (120, 240, 1000, 850), "TO SCALE", S.DIM, k, 26)
    R = 1500
    cx, cy = 560, 700 + R
    arc_ground(d, cx, cy, R + 14, 140, 980, 830, mix(S.BG, AIRC, 0.25), k)
    arc_ground(d, cx, cy, R, 140, 980, 830, OCEAN, k)
    arc_ground(d, cx, cy, R - 4, 300, 820, 830, LAND, k)
    hs = 400 / 6371 * R                       # 400 km at this scale (about 94 px)
    ks = kin(T, 1.4)
    sp = (560, 700 - hs)
    sat(d, sp, 0.55, ks)
    S.line(d, [(680, 700), (680, 700 - hs)], S.TXT, 4, kin(T, 2.2))
    S.line(d, [(668, 700), (692, 700)], S.TXT, 4, kin(T, 2.2))
    S.line(d, [(668, 700 - hs), (692, 700 - hs)], S.TXT, 4, kin(T, 2.2))
    S.text(d, (705, 700 - hs / 2), "about 400 km", 28, S.TXT, "Bold", "lm", k=kin(T, 2.2))
    S.pill(d, (560, 780), "Earth's radius: about 6,400 km", 26, OCEAN_D, kin(T, 3.0))
    S.text(d, (560, 330), "Earth's curve, with a station drawn to scale", 26, S.DIM, "SemiBold", "mm", k=kin(T, 1.0))
    # gravity bars
    kb = kin(T, 4.4)
    panel(d, (1060, 240, 1800, 850), "STRENGTH OF GRAVITY", GRAV, kb, 26)
    for i, (lab, frac, col, st) in enumerate((("on the ground", 1.0, S.LINE, 4.8), ("at about 400 km", 0.886, GRAV, 6.0))):
        kk = kin(T, st)
        y = 400 + i * 190
        S.text(d, (1100, y), lab, 32, S.TXT, "Bold", "lm", k=kk)
        L = 600 * frac * prog(T, st, st + 1.2)
        S.box(d, (1100, y + 40, 1100 + 640, y + 110), mix(S.PANEL, S.LINE, 0.08), None, 16, 0, kk, shadow=False)
        if L > 10: S.box(d, (1100, y + 40, 1100 + L, y + 110), col, None, 16, 0, kk, shadow=False)
        S.text(d, (1100 + L - 18, y + 75), "100%" if i == 0 else "about 90%", 30, S.ON_ACCENT, "Bold", "rm", k=kin(T, st + 1.0))
    S.pill(d, (1430, 800), "approximate", 24, S.LINE, kin(T, 7.0))

def s_freefall(d, t, dur):
    S.chrome(d, "MYTH 1 · NO GRAVITY UP THERE", "Floating = falling together", "If you and everything around you fall at the same rate, nothing seems to weigh anything.", t, dur)
    T = tl(t, dur)
    ka, kb = kin(T, 0.3), kin(T, 3.6)
    panel(d, (140, 240, 930, 770), "BOX STANDING STILL", S.DIM, ka, 26)
    panel(d, (990, 240, 1780, 770), "BOX FALLING TOO", GRAV, kb, 26)
    # left: ball drops to the floor of a still box
    bx0, by0, bx1, by1 = 400, 320, 670, 680
    S.box(d, (bx0, by0, bx1, by1), mix(S.PANEL, S.LINE, 0.06), S.LINE, 16, 5, ka)
    u = ((max(0, T - 1.2)) % 2.4) / 1.2
    u = min(1.0, u)
    by = by0 + 70 + (by1 - by0 - 110) * u * u
    S.circle(d, ((bx0 + bx1) / 2, by), 34, S.HILITE, None, k=ka)
    S.pill(d, (535, 728), "the ball hits the floor", 26, S.LINE, kin(T, 2.2))
    # right: box and ball fall together (looping)
    v = (max(0, T - 4.0) % 2.0) / 2.0
    off = 200 * v * v
    fx0, fy0 = 1250, 310 + off
    a = kb * (1 - clamp((v - 0.85) / 0.15))
    if a > 0.01:
        S.box(d, (fx0, fy0, fx0 + 270, fy0 + 240), mix(S.PANEL, S.LINE, 0.06), S.LINE, 16, 5, a)
        S.circle(d, (fx0 + 135, fy0 + 120), 34, S.HILITE, None, k=a)
        S.arrow(d, (fx0 - 50, fy0 + 60), (fx0 - 50, fy0 + 200), GRAV, 6, a)
        S.arrow(d, (fx0 + 320, fy0 + 60), (fx0 + 320, fy0 + 200), GRAV, 6, a)
    S.pill(d, (1385, 728), "the ball floats inside", 26, S.GOOD, kin(T, 5.6))
    if T > 7.8:
        stamp(d, (960, 826), "WEIGHTLESS = FREE FALL", S.HILITE, 40, -4, kin(T, 7.8), popk(T, 7.8))

# ---------- BIG IDEA ----------
def s_cannon(d, t, dur):
    S.chrome(d, "BIG IDEA · FALLING SIDEWAYS", "Newton's cannon", "Fire sideways from a tall mountain. Faster lands farther. Fast enough, and it never lands.", t, dur)
    T = tl(t, dur)
    c, scale = (640, 560), 240
    k = kin(T, 0.3)
    earth(d, c, 180, k)
    top = (c[0], c[1] - 180 - 2)
    mountain_cannon(d, (top[0], top[1] - 56), 0.9, k)
    muzzle = (c[0], c[1] - scale)
    speeds = [(0.55, S.DIM, 1.2), (0.75, S.BLUE, 2.8), (0.88, S.EXTRA, 4.4), (1.0, S.GOOD, 6.0)]
    for i, (v, col, st) in enumerate(speeds):
        pts = path_px(v, c, scale, 0.76)
        g = prog(T, st, st + (1.2 if v < 1 else 2.2))
        if g <= 0: continue
        part = grow(pts, g)
        S.line(d, part, col, 6, 1)
        dot(d, part[-1], 11, col, 1)
    S.pill(d, (640, 860 - 30), "no air, a very tall mountain: a thought experiment", 24, S.LINE, kin(T, 0.8))
    labels = [("slow", "lands nearby", S.DIM), ("faster", "lands farther away", S.BLUE), ("faster still", "lands round the curve", S.EXTRA),
              ("fast enough", "never lands: an orbit!", S.GOOD)]
    for i, (a, b, col) in enumerate(labels):
        st = speeds[i][2] + 0.6
        kk = kin(T, st)
        if kk <= 0.01: continue
        y = 270 + i * 140 + drop(T, st, 30)
        S.box(d, (1140, y, 1780, y + 120), S.PANEL, None, 22, 0, kk)
        S.circle(d, (1195, y + 60), 22, col, None, k=kk)
        S.text(d, (1240, y + 40), a, 38, S.TXT, "Bold", "lm", k=kk)
        S.text(d, (1240, y + 86), b, 28, S.DIM, "SemiBold", "lm", k=kk)

def s_curve(d, t, dur):
    S.chrome(d, "BIG IDEA · FALLING SIDEWAYS", "The 8 km coincidence", "You fall about 5 m in the first second. Earth curves down about 5 m every 8 km. So: about 8 km/s.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    panel(d, (120, 240, 1150, 860), "", S.DIM, k)
    x0, x1 = 200, 1080
    def gy(x): return 400 + 330 * ((x - x0) / (x1 - x0)) ** 2
    pts = [(x, gy(x)) for x in np.linspace(x0, x1, 80)]
    kg = kin(T, 0.6)
    d.polygon(pts + [(x1, 840), (x0, 840)], fill=S.fade(LAND, kg))
    S.line(d, pts, mix(LAND, S.LINE, 0.4), 5, kg)
    S.text(d, (300, 790), "Earth's surface", 28, S.TXT, "Bold", "lm", k=kg)
    kt = kin(T, 1.6)
    dashed(d, (x0, 400), (x1, 400), S.LINE, 4, kt)
    S.text(d, (x1 - 10, 375), "straight line", 26, S.DIM, "Bold", "rm", k=kt)
    # bracket for 5 m
    kb = kin(T, 3.0)
    S.line(d, [(x1 + 20, 400), (x1 + 34, 400), (x1 + 34, gy(x1)), (x1 + 20, gy(x1))], GRAV, 4, kb)
    S.pill(d, (x1 - 70, 470), "about 5 m", 28, GRAV, kb)
    # 8 km ruler
    kr = kin(T, 2.2)
    S.line(d, [(x0, 285), (x0, 305), (x0, 295), (x1, 295), (x1, 285), (x1, 305)], S.TXT, 4, kr)
    S.text(d, ((x0 + x1) / 2, 270), "8 km", 32, S.TXT, "Bold", "mm", k=kr)
    # the ball, flying sideways and falling with the curve
    u = prog(T, 4.0, 7.5)
    if u > 0:
        bp = [(x, gy(x) - 70) for x in np.linspace(x0, x0 + (x1 - x0) * u, 60)]
        dashed(d, bp[0], bp[0], VEL, 1)
        S.line(d, bp, VEL, 5, 1)
        S.circle(d, bp[-1], 20, VEL, None, k=1)
    S.pill(d, (640, 330), "curve exaggerated", 22, S.LINE, kin(T, 1.0))
    facts = [("In 1 second", "anything falls about 5 m", GRAV, 3.4), ("Over 8 km", "Earth curves down about 5 m", LAND, 5.0),
             ("So at ~8 km/s", "you keep missing the ground", VEL, 7.0)]
    for i, (a, b, col, st) in enumerate(facts):
        kk = kin(T, st)
        if kk <= 0.01: continue
        y = 260 + i * 190 + drop(T, st, 30)
        S.box(d, (1200, y, 1800, y + 165), S.PANEL, None, 22, 0, kk)
        S.box(d, (1200, y, 1222, y + 165), col, None, 8, 0, kk, shadow=False)
        S.text(d, (1250, y + 55), a, 40, S.TXT, "Bold", "lm", k=kk)
        S.text(d, (1250, y + 115), b, 30, S.DIM, "SemiBold", "lm", k=kk)
    S.pill(d, (1500, 840), "near the surface, ignoring air", 22, S.LINE, kin(T, 7.4))

def s_orbit(d, t, dur):
    S.chrome(d, "BIG IDEA · FALLING SIDEWAYS", "Sideways speed + gravity = orbit", "Without gravity: a straight line. Without speed: straight down. Together: a curve that keeps missing.", t, dur)
    T = tl(t, dur)
    c, r = (620, 545), 280
    k = kin(T, 0.3)
    earth(d, c, 160, k, air=8)
    dashed_circle(d, c, r, mix(S.BG, S.GOOD, 0.6), 4, kin(T, 6.0))
    a = -math.pi * 0.62 + max(0, T - 6.5) * 0.18
    p = (c[0] + r * math.cos(a), c[1] + r * math.sin(a))
    tg = (math.cos(a + math.pi / 2), math.sin(a + math.pi / 2))
    ks = kin(T, 0.8)
    sat(d, p, 0.7, ks, ang=a + math.pi / 2)
    kv = kin(T, 1.6)
    if T > 1.6:
        S.arrow(d, p, (p[0] + 190 * tg[0], p[1] + 190 * tg[1]), VEL, 8, kv)
        dashed(d, (p[0] + 190 * tg[0], p[1] + 190 * tg[1]), (p[0] + 420 * tg[0], p[1] + 420 * tg[1]), VEL, 4, kin(T, 2.4))
    if T > 3.4:
        S.arrow(d, p, (p[0] - 120 * math.cos(a), p[1] - 120 * math.sin(a)), GRAV, 8, kin(T, 3.4))
    cards = [("Only speed", "flies off in a straight line", VEL, 2.0), ("Only gravity", "falls straight down", GRAV, 3.8),
             ("Both together", "falls around Earth: an orbit", S.GOOD, 6.0)]
    for i, (a1, b1, col, st) in enumerate(cards):
        kk = kin(T, st)
        if kk <= 0.01: continue
        y = 260 + i * 175 + drop(T, st, 30)
        S.box(d, (1100, y, 1790, y + 150), S.PANEL, None, 22, 0, kk)
        S.circle(d, (1160, y + 75), 26, col, None, k=kk)
        S.text(d, (1210, y + 52), a1, 40, S.TXT, "Bold", "lm", k=kk)
        S.text(d, (1210, y + 106), b1, 30, S.DIM, "SemiBold", "lm", k=kk)
    if T > 8.4:
        stamp(d, (620, 860 - 50), "ORBIT = FALLING + MISSING", S.HILITE, 36, -3, kin(T, 8.4), popk(T, 8.4))

def sun_icon(d, c, r, k=1.0, st=None, rays=True):
    st = st or S
    if k <= 0.01: return
    if rays:
        for i in range(12):
            a = i * math.pi / 6
            st.line(d, [(c[0] + (r + 12) * math.cos(a), c[1] + (r + 12) * math.sin(a)),
                        (c[0] + (r + 30) * math.cos(a), c[1] + (r + 30) * math.sin(a))], SUN, max(3, int(r / 6)), k)
    st.circle(d, c, r, SUN, None, k=k)

def s_sunrise(d, t, dur):
    S.chrome(d, "BIG IDEA · FALLING SIDEWAYS", "How fast is that?", "About 400 km up: about 7.7 km/s, one lap in about 90 minutes, 15 or 16 sunrises a day.", t, dur)
    T = tl(t, dur)
    facts = [("about 7.7 km/s", "sideways speed", VEL), ("about 28,000 km/h", "the same, per hour", S.BLUE), ("about 90 min", "for one lap of Earth", S.GOOD)]
    for i, (a, b, col) in enumerate(facts):
        st = 0.4 + i * 1.2
        kk = kin(T, st)
        if kk <= 0.01: continue
        y = 260 + i * 180 + drop(T, st, 40)
        S.box(d, (140, y, 900, y + 155), S.PANEL, None, 24, 0, kk)
        S.text(d, (180, y + 62), a, 58, col, "Bold", "lm", k=kk)
        S.text(d, (180, y + 122), b, 30, S.DIM, "SemiBold", "lm", k=kk)
    S.pill(d, (520, 830), "typical for a station about 400 km up", 24, S.LINE, kin(T, 3.4))
    # 24-hour ring of sunrises
    c, r = (1380, 540), 230
    kr = kin(T, 4.0)
    S.circle(d, c, r + 60, S.PANEL, None, k=kr)
    earth(d, c, 110, kr)
    S.text(d, c, "", 10, S.TXT, k=kr)
    n = int(16 * prog(T, 4.6, 8.6))
    for i in range(16):
        if i >= n: break
        a = -math.pi / 2 + 2 * math.pi * i / 15.5
        sun_icon(d, (c[0] + r * math.cos(a), c[1] + r * math.sin(a)), 15, 1, rays=False)
    S.text(d, (c[0], c[1] - r - 95 + 10), "one day", 30, S.TXT, "Bold", "mm", k=kr)
    if T > 8.8:
        stamp(d, (1380, 830), "15 or 16 sunrises a day", S.HILITE, 36, -4, kin(T, 8.8), popk(T, 8.8))

def s_moon(d, t, dur):
    S.chrome(d, "BIG IDEA · FALLING SIDEWAYS", "The Moon is falling too", "Same gravity as a falling apple. 60 times farther away, so about 3,600 times weaker.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    ec = (330, 560)
    earth(d, ec, 95, k)
    # apple: drops near the surface
    ka = kin(T, 1.0)
    u = prog(T, 1.4, 2.6)
    ap = (ec[0] + 130, ec[1] - 205 + 60 * u * u)
    S.circle(d, ap, 16, S.BAD, None, k=ka)
    S.line(d, [(ap[0], ap[1] - 16), (ap[0] + 6, ap[1] - 30)], S.LINE, 4, ka)
    S.pill(d, (ec[0] + 130, ec[1] - 260), "apple: falls about 5 m in 1 s", 24, S.BAD, kin(T, 2.2))
    # Moon on a big arc around Earth
    R = 1150
    km = kin(T, 3.0)
    dashed_circle(d, ec, R, mix(S.BG, S.LINE, 0.4), 3, km, n=40, a0=-0.27, a1=0.27)
    mp = (ec[0] + R, ec[1])
    S.circle(d, mp, 46, (214, 212, 206), None, k=km)
    for (dx, dy, rr) in ((-12, -10, 10), (14, 12, 7), (8, -20, 5)):
        S.circle(d, (mp[0] + dx, mp[1] + dy), rr, (184, 182, 176), None, k=km, shadow=False)
    S.arrow(d, (mp[0], mp[1] - 60), (mp[0], mp[1] - 290), VEL, 6, kin(T, 3.8))
    S.text(d, (mp[0] + 30, mp[1] - 250), "straight on", 26, VEL, "Bold", "lm", k=kin(T, 3.8))
    S.arrow(d, (mp[0] - 60, mp[1]), (mp[0] - 200, mp[1]), GRAV, 6, kin(T, 4.6))
    S.text(d, (mp[0] - 130, mp[1] + 40), "falls toward Earth", 26, GRAV, "Bold", "mm", k=kin(T, 4.6))
    S.pill(d, (mp[0] - 130, mp[1] + 95), "just over 1 mm each second", 24, GRAV, kin(T, 8.4))
    S.line(d, [(ec[0], ec[1] + 150), (mp[0], mp[1] + 150 + 0)], S.TXT, 3, kin(T, 5.6))
    S.text(d, ((ec[0] + mp[0]) / 2, ec[1] + 185), "about 60 Earth radii (not to scale)", 26, S.TXT, "Bold", "mm", k=kin(T, 5.6))
    if T > 6.8:
        stamp(d, (840, 470), "60× farther, 3,600× weaker", S.HILITE, 38, -3, kin(T, 6.8), popk(T, 6.8))

# ---------- MYTH 2 ----------
def icon_engine(d, T, c, k):
    rocket(d, (c[0], c[1] - 30), 1.4, 0.0, k, flame=0.6 + 0.4 * math.sin(T * 9))
    S.pill(d, (c[0], c[1] - 230), "always burning?", 28, S.LINE, k)

def s_myth2(d, t, dur):
    S.chrome(d, "MYTH 2 · ENGINES", "“Satellites need engines to stay up”", "Planes need engines, cars stop without power... so satellites must burn fuel all the time?", t, dur)
    myth_card(d, t, dur, 2, ["Satellites need", "engines to stay up"], icon_engine)

def s_coast(d, t, dur):
    S.chrome(d, "MYTH 2 · ENGINES", "Nothing to slow it down", "Almost no air up there, so once it's moving it keeps moving. Gravity just bends the path.", t, dur)
    T = tl(t, dur)
    ka, kb = kin(T, 0.3), kin(T, 3.6)
    panel(d, (140, 240, 930, 760), "ON THE GROUND", S.DIM, ka, 26)
    panel(d, (990, 240, 1780, 760), "IN ORBIT", VEL, kb, 26)
    # rolling ball slows to a stop
    S.box(d, (180, 640, 890, 660), ROCK, None, 6, 0, ka, shadow=False)
    u = prog(T, 0.8, 3.4)
    x = 240 + 540 * (1 - (1 - u) ** 2)
    spd = 1 - u
    S.circle(d, (x, 595), 44, S.HILITE, None, k=ka)
    if spd > 0.05: S.arrow(d, (x + 50, 520), (x + 50 + 180 * spd, 520), VEL, 6, ka)
    for j in range(5):
        S.line(d, [(x - 70 - j * 22, 560 + j * 14), (x - 100 - j * 22, 560 + j * 14)], AIRC, 3, ka * 0.6 * spd)
    S.pill(d, (535, 710), "friction and air slow it down", 26, S.LINE, kin(T, 2.4))
    # satellite in orbit coasting, arrow constant
    c = (1385, 760)
    a = -math.pi / 2 + 0.6 * math.sin(max(0, T - 4.0) * 0.35)
    r = 380
    p = (c[0] + r * math.cos(a), c[1] + r * math.sin(a))
    dashed_circle(d, c, r, mix(S.BG, S.LINE, 0.5), 3, kb, n=40, a0=-math.pi / 2 - 0.85, a1=-math.pi / 2 + 0.85)
    sat(d, p, 0.65, kb, ang=a + math.pi / 2)
    tg = (math.cos(a + math.pi / 2), math.sin(a + math.pi / 2))
    S.arrow(d, (p[0] + 70 * tg[0], p[1] + 70 * tg[1] - 40), (p[0] + 230 * tg[0], p[1] + 230 * tg[1] - 40), VEL, 6, kb)
    S.pill(d, (1385, 710), "almost no air: it keeps its speed", 26, S.GOOD, kin(T, 5.0))
    if T > 7.6:
        stamp(d, (960, 822), "GRAVITY NEEDS NO FUEL", S.HILITE, 38, -4, kin(T, 7.6), popk(T, 7.6))

def s_speeds(d, t, dur):
    S.chrome(d, "MYTH 2 · ENGINES", "Speed sets the shape", "Too slow: falls back. Just right: a circle. Faster: an ellipse. About 11.2 km/s: it escapes.", t, dur)
    T = tl(t, dur)
    c, scale = (760, 560), 150
    k = kin(T, 0.3)
    panel(d, (120, 240, 1220, 850), "", S.DIM, k)
    earth(d, c, 80, k)
    start = (c[0] + scale, c[1])
    for i, (v, col, st, rmax) in enumerate(((0.8, S.BAD, 1.0, 9), (1.0, S.GOOD, 2.6, 9), (1.22, S.HILITE, 4.4, 9), (1.55, S.EXTRA, 6.4, 4.0))):
        pts = path_px(v, c, scale, 0.54, start_ang=0.0, rmax=rmax)
        pts = [p for p in pts if 130 < p[0] < 1210 and 250 < p[1] < 840] if v > 1.4 else pts
        g = prog(T, st, st + 1.6)
        if g <= 0: continue
        part = grow(pts, g)
        S.line(d, part, col, 6, 1)
        dot(d, part[-1], 10, col, 1)
    sat(d, start, 0.45, kin(T, 0.6))
    rows = [("too slow", "falls back to Earth", S.BAD), ("about 8 km/s*", "a circle", S.GOOD),
            ("faster", "a stretched ellipse", S.HILITE), ("about 11.2 km/s*", "escapes Earth", S.EXTRA)]
    for i, (a, b, col) in enumerate(rows):
        st = (1.0, 2.6, 4.4, 6.4)[i] + 0.4
        kk = kin(T, st)
        if kk <= 0.01: continue
        y = 260 + i * 140 + drop(T, st, 30)
        S.box(d, (1260, y, 1800, y + 120), S.PANEL, None, 22, 0, kk)
        S.circle(d, (1310, y + 60), 20, col, None, k=kk)
        S.text(d, (1350, y + 40), a, 36, S.TXT, "Bold", "lm", k=kk)
        S.text(d, (1350, y + 86), b, 28, S.DIM, "SemiBold", "lm", k=kk)
    S.pill(d, (1530, 838), "*near the surface, ignoring air", 22, S.LINE, kin(T, 7.6))

def kepler_pos(M, e):
    E = M
    for _ in range(12): E = E - (E - e * math.sin(E) - M) / (1 - e * math.cos(E))
    x = math.cos(E) - e
    y = math.sqrt(1 - e * e) * math.sin(E)
    return x, y

def s_ellipse(d, t, dur):
    S.chrome(d, "MYTH 2 · ENGINES", "Most orbits are ellipses", "Close to Earth it speeds up; far away it slows down. Height and speed trade places.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    a, e = 330, 0.55
    b = a * math.sqrt(1 - e * e)
    fc = (480, 555)                   # Earth at one focus; perigee to the left
    cc = (fc[0] + a * e, fc[1])
    pts = [(cc[0] - a * math.cos(u), cc[1] + b * math.sin(u)) for u in np.linspace(0, 2 * math.pi, 160)]
    S.line(d, pts, mix(S.BG, S.LINE, 0.55), 4, kin(T, 0.8))
    earth(d, fc, 70, k)
    M = max(0, T - 1.5) * 0.7
    x, y = kepler_pos(M, e)
    p = (fc[0] - a * x - 0, fc[1] - b * y / math.sqrt(1 - e * e) * math.sqrt(1 - e * e))
    p = (cc[0] - a * (x + e), cc[1] - a * y)
    r = math.hypot(x, y)
    spd = math.sqrt(2 / r - 1)
    # velocity direction from neighbouring point
    x2, y2 = kepler_pos(M + 0.01, e)
    p2 = (cc[0] - a * (x2 + e), cc[1] - a * y2)
    L = math.hypot(p2[0] - p[0], p2[1] - p[1]) or 1
    dv = ((p2[0] - p[0]) / L, (p2[1] - p[1]) / L)
    ks = kin(T, 1.4)
    sat(d, p, 0.5, ks)
    S.arrow(d, (p[0] + 40 * dv[0], p[1] + 40 * dv[1]), (p[0] + (40 + 70 * spd) * dv[0], p[1] + (40 + 70 * spd) * dv[1]), VEL, 6, ks)
    S.pill(d, (fc[0] - a * (1 - e) - 10, fc[1] + 110), "closest: fastest", 26, VEL, kin(T, 3.0))
    S.pill(d, (cc[0] + a - 40, fc[1] + 110), "farthest: slowest", 26, S.BLUE, kin(T, 4.0))
    S.pill(d, (fc[0] + 10, fc[1] - 110), "Earth's centre: a focus", 22, S.LINE, kin(T, 2.0))
    # right: the bowl analogy
    kb = kin(T, 5.6)
    panel(d, (1240, 260, 1790, 760), "LIKE A BALL IN A BOWL", S.TXT, kb, 26)
    bowl = [(x, 640 - 0.0028 * (x - 1515) ** 2) for x in np.linspace(1290, 1740, 60)]
    S.line(d, bowl, S.LINE, 6, kb)
    ph = math.sin(max(0, T - 6.0) * 1.3)
    bx = 1515 + 200 * ph
    S.circle(d, (bx, 640 - 0.0028 * (bx - 1515) ** 2 - 26), 24, S.HILITE, None, k=kb)
    S.text(d, (1515, 712), "low = fast, high = slow", 30, S.TXT, "Bold", "mm", k=kin(T, 6.4))

def s_launch(d, t, dur):
    S.chrome(d, "MYTH 2 · ENGINES", "A rocket's real job: going sideways", "Climb out of the thick air, then tip over and speed up. Most of the energy goes into speed, not height.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    panel(d, (120, 240, 1100, 850), "", S.DIM, k)
    R = 2600
    cx, cy = 610, 790 + R
    arc_ground(d, cx, cy, R + 60, 130, 1090, 840, mix(S.BG, AIRC, 0.22), k)
    arc_ground(d, cx, cy, R, 130, 1090, 840, LAND, k)
    S.text(d, (780, 690), "thick air", 24, AIRC, "Bold", "mm", k=k)
    # gravity-turn path: up first, then curving over toward horizontal
    path = []
    for u in np.linspace(0, 1, 80):
        x = 220 + 820 * (u ** 1.6)
        y = 790 - 480 * (1 - (1 - u) ** 2.2)
        path.append((x, y))
    g = prog(T, 1.0, 6.0)
    if g > 0:
        part = grow(path, g)
        dashed(d, part[0], part[0], S.LINE, 1)
        S.line(d, part, mix(S.BG, S.LINE, 0.5), 5, 1)
        p = part[-1]
        q = grow(path, max(0, g - 0.02))[-1]
        ang = math.atan2(p[1] - q[1], p[0] - q[0]) + math.pi / 2 if g > 0.03 else 0
        rocket(d, p, 0.55, ang, 1, flame=0.7 + 0.3 * math.sin(t * 20))
    else:
        rocket(d, path[0], 0.55, 0, k)
    S.pill(d, (300, 300), "up through the air...", 26, S.LINE, kin(T, 1.6))
    S.pill(d, (860, 300), "...then sideways, fast", 26, VEL, kin(T, 4.0))
    # energy bar
    kb = kin(T, 6.4)
    panel(d, (1160, 260, 1800, 760), "ENERGY TO REACH ~400 km ORBIT", S.TXT, kb, 24)
    S.box(d, (1200, 380, 1760, 470), mix(S.PANEL, S.LINE, 0.08), None, 18, 0, kb, shadow=False)
    f = 0.11
    gb = prog(T, 6.8, 8.0)
    xm = 1200 + 560 * f
    if gb > 0:
        S.box(d, (1200, 380, 1200 + 560 * f * gb, 470), S.BLUE, None, 18, 0, 1, shadow=False)
        S.box(d, (xm, 380, xm + (1760 - xm) * gb, 470), VEL, None, 18, 0, 1, shadow=False)
    S.text(d, (1200, 510), "height: about a tenth", 28, S.BLUE, "Bold", "lm", k=kin(T, 7.4))
    S.text(d, (1200, 560), "speed: nearly nine tenths", 28, VEL, "Bold", "lm", k=kin(T, 7.8))
    S.text(d, (1200, 610), "(ignoring air and gravity losses)", 22, S.DIM, "SemiBold", "lm", k=kin(T, 7.8))
    S.pill(d, (1480, 700), "launch east: borrow Earth's spin", 24, S.GOOD, kin(T, 8.6))

def s_thrusters(d, t, dur):
    S.chrome(d, "MYTH 2 · ENGINES", "So what are thrusters for?", "Small changes: adjust the orbit, keep position, dodge debris, and leave at the end of life.", t, dur)
    T = tl(t, dur)
    c = (960, 545)
    k = kin(T, 0.3)
    sat(d, c, 1.6, k)
    for i, a in enumerate((0, math.pi / 2, math.pi, 3 * math.pi / 2)):
        on = 0.5 + 0.5 * math.sin(t * 6 + i * 1.7)
        p0 = (c[0] + 50 * math.cos(a + math.pi / 4), c[1] + 50 * math.sin(a + math.pi / 4))
        for j in range(3):
            q = (p0[0] + (30 + 16 * j) * math.cos(a + math.pi / 4), p0[1] + (30 + 16 * j) * math.sin(a + math.pi / 4))
            S.circle(d, q, 8 - 2 * j, mix(S.PANEL, AIRC, 0.6), None, k=k * on * kin(T, 1.0), shadow=False)
    cards = [("Adjust the orbit", "raise or lower it", (150, 270)), ("Station keeping", "hold the right spot", (1250, 270)),
             ("Dodge debris", "a small sidestep", (150, 590)), ("End of life", "steer out of the way", (1250, 590))]
    for i, (a1, b1, (x, y)) in enumerate(cards):
        st = 1.4 + i * 1.2
        kk = kin(T, st)
        if kk <= 0.01: continue
        y += drop(T, st, 30)
        S.box(d, (x, y, x + 520, y + 190), S.PANEL, None, 24, 0, kk)
        S.circle(d, (x + 60, y + 95), 32, VEL, None, k=kk)
        S.text(d, (x + 60, y + 95), str(i + 1), 34, S.ON_ACCENT, "Bold", "mm", k=kk)
        S.text(d, (x + 115, y + 75), a1, 38, S.TXT, "Bold", "lm", k=kk)
        S.text(d, (x + 115, y + 125), b1, 30, S.DIM, "SemiBold", "lm", k=kk)
    if T > 7.0:
        stamp(d, (960, 820 - 30), "not needed just to stay up", S.HILITE, 36, -3, kin(T, 7.0), popk(T, 7.0))

# ---------- HIGHER IS SLOWER ----------
def s_higher(d, t, dur):
    S.chrome(d, "BONUS · HIGHER IS SLOWER", "Higher up, slower lap", "Gravity is weaker farther out, so less speed keeps you missing, and the lap is longer.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    c = (380, 545)
    earth(d, c, 70, k)
    rings = [(110, S.GOOD, 1.2), (175, S.BLUE, 2.6), (235, S.HILITE, 4.0), (290, S.EXTRA, 5.4)]
    for i, (r, col, st) in enumerate(rings):
        kk = kin(T, st)
        dashed_circle(d, c, r, col, 3, kk, n=60)
        w = [0.9, 0.3, 0.18, 0.05][i]
        a = -math.pi / 2 + max(0, T - st) * w
        dot(d, (c[0] + r * math.cos(a), c[1] + r * math.sin(a)), 13, col, kk)
    S.pill(d, (380, 870 - 30), "not to scale", 22, S.LINE, kin(T, 1.0))
    # table
    kt = kin(T, 0.8)
    x0 = 760
    S.box(d, (x0, 250, 1800, 330), S.LINE, None, 20, 0, kt)
    for txt, x in (("orbit", x0 + 30), ("height", x0 + 380), ("speed", x0 + 640), ("one lap", x0 + 860)):
        S.text(d, (x, 290), txt, 30, S.ON_ACCENT, "Bold", "lm", k=kt)
    rows = [("Space station", "~400 km", "~7.7 km/s", "~90 min", S.GOOD), ("GPS", "~20,200 km", "~3.9 km/s", "~12 h", S.BLUE),
            ("Geostationary", "~35,800 km", "~3.1 km/s", "1 day", S.HILITE), ("The Moon", "~384,000 km*", "~1 km/s", "~27 days", S.EXTRA)]
    for i, (n, h, v, p, col) in enumerate(rows):
        st = rings[i][2] + 0.3
        kk = kin(T, st)
        if kk <= 0.01: continue
        y = 345 + i * 112
        S.box(d, (x0, y, 1800, y + 100), S.PANEL, None, 20, 0, kk)
        S.circle(d, (x0 + 38, y + 50), 14, col, None, k=kk, shadow=False)
        S.text(d, (x0 + 64, y + 50), n, 32, S.TXT, "Bold", "lm", k=kk)
        S.text(d, (x0 + 380, y + 50), h, 32, S.TXT, "SemiBold", "lm", k=kk)
        S.text(d, (x0 + 640, y + 50), v, 32, VEL, "Bold", "lm", k=kk)
        S.text(d, (x0 + 860, y + 50), p, 32, S.TXT, "Bold", "lm", k=kk)
    S.text(d, (1800, 812), "approximate · *distance from Earth's centre", 24, S.DIM, "SemiBold", "rm", k=kin(T, 6.4))

def s_geo(d, t, dur):
    S.chrome(d, "BONUS · HIGHER IS SLOWER", "The one-day orbit", "About 35,800 km above the equator, one lap takes a day. The satellite seems to hang still in the sky.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    c, rg = (600, 545), 290
    spin = max(0, T - 2.0) * 0.45
    earth(d, c, 150, k, spin=spin)
    dashed_circle(d, c, rg, mix(S.BG, S.HILITE, 0.6), 3, kin(T, 0.8))
    a = -math.pi / 2 + spin
    dish = (c[0] + 150 * math.cos(a), c[1] + 150 * math.sin(a))
    sp = (c[0] + rg * math.cos(a), c[1] + rg * math.sin(a))
    kd = kin(T, 1.0)
    S.circle(d, dish, 16, S.TXT, None, k=kd)
    dashed(d, dish, sp, S.HILITE, 4, kin(T, 1.6))
    sat(d, sp, 0.6, kin(T, 1.2), ang=a + math.pi / 2)
    S.pill(d, (600, 140 + 700), "view from above the North Pole (not to scale)", 22, S.LINE, kin(T, 1.0))
    facts = [("about 35,800 km up", "above the equator", S.HILITE), ("one lap = one day", "about 23 h 56 min", S.BLUE),
             ("hangs still in the sky", "so a dish can stay fixed", S.GOOD)]
    for i, (a1, b1, col) in enumerate(facts):
        st = 3.0 + i * 1.5
        kk = kin(T, st)
        if kk <= 0.01: continue
        y = 270 + i * 180 + drop(T, st, 30)
        S.box(d, (1080, y, 1790, y + 155), S.PANEL, None, 22, 0, kk)
        S.box(d, (1080, y, 1102, y + 155), col, None, 8, 0, kk, shadow=False)
        S.text(d, (1130, y + 58), a1, 42, S.TXT, "Bold", "lm", k=kk)
        S.text(d, (1130, y + 115), b1, 30, S.DIM, "SemiBold", "lm", k=kk)

# ---------- MYTH 3 ----------
def icon_forever(d, T, c, k):
    sat(d, (c[0], c[1] - 60), 1.2, k)
    pts = []
    for u in np.linspace(0, 2 * math.pi, 80):
        s = math.sin(u)
        pts.append((c[0] + 120 * math.cos(u) / (1 + s * s), c[1] + 90 + 120 * s * math.cos(u) / (1 + s * s)))
    S.line(d, pts, S.LINE, 8, k, closed=True)

def s_myth3(d, t, dur):
    S.chrome(d, "MYTH 3 · FOREVER", "“Satellites stay up forever”", "If nothing slows them down, surely they just keep going forever? Remember: ALMOST no air.", t, dur)
    myth_card(d, t, dur, 3, ["Satellites stay", "up forever"], icon_forever)

def s_drag(d, t, dur):
    S.chrome(d, "MYTH 3 · FOREVER", "Thin air, slow sinking", "Low orbits brush the top of the atmosphere. Tiny drag every lap, and the orbit slowly sinks.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    c = (520, 545)
    earth(d, c, 150, k, air=95)
    S.text(d, (c[0], c[1] - 270), "very thin upper air (exaggerated)", 24, AIRC, "Bold", "mm", k=kin(T, 1.0))
    # spiral decay, exaggerated
    g = prog(T, 1.4, 7.0)
    pts = []
    for u in np.linspace(0, 3 * 2 * math.pi * g, max(2, int(300 * g))):
        r = 238 - 60 * (u / (6 * math.pi))
        pts.append((c[0] + r * math.cos(u - math.pi / 2), c[1] + r * math.sin(u - math.pi / 2)))
    if len(pts) > 1:
        S.line(d, pts, mix(S.BG, S.LINE, 0.5), 3, 1)
        sat(d, pts[-1], 0.45, 1)
    r = np.random.default_rng(3)
    for j in range(40):
        aa, rr = r.uniform(0, 2 * math.pi), r.uniform(160, 240)
        dot(d, (c[0] + rr * math.cos(aa + t * 0.05), c[1] + rr * math.sin(aa + t * 0.05)), 3, AIRC, kin(T, 1.0) * 0.7)
    # sawtooth: altitude over time with boosts
    kb = kin(T, 4.0)
    panel(d, (960, 250, 1790, 760), "HEIGHT OVER TIME (illustration)", S.TXT, kb, 24)
    x0, x1, yt, yb = 1010, 1750, 360, 700
    S.line(d, [(x0, yt - 20), (x0, yb), (x1, yb)], S.LINE, 4, kb)
    gp = prog(T, 4.6, 8.6)
    seg = []
    for x in np.linspace(x0, x0 + (x1 - x0) * gp, max(2, int(200 * gp))):
        u = (x - x0) / (x1 - x0)
        ph = (u * 3) % 1
        seg.append((x, yt + 40 + 170 * ph))
    # vertical jumps happen at the wrap: draw as one polyline
    if len(seg) > 1: S.line(d, seg, VEL, 5, 1)
    for j in (1, 2):
        if gp > j / 3: S.pill(d, (x0 + (x1 - x0) * j / 3, yt - 2), "boost", 22, S.GOOD, 1)
    S.text(d, ((x0 + x1) / 2, yb + 30), "time", 24, S.DIM, "Bold", "mm", k=kb)
    S.text(d, (x0 - 14, yt + 40), "height", 24, S.DIM, "Bold", "rm", k=kb) if False else None
    if T > 8.8:
        stamp(d, (1370, 830 - 20), "a station needs regular boosts", S.HILITE, 32, -3, kin(T, 8.8), popk(T, 8.8))

def s_sun(d, t, dur):
    S.chrome(d, "MYTH 3 · FOREVER", "The Sun changes the rules", "An active Sun heats the upper atmosphere and puffs it up: more drag, and low satellites sink faster.", t, dur)
    T = tl(t, dur)
    act = prog(T, 4.0, 5.5)
    k = kin(T, 0.3)
    sun_icon(d, (230, 545), 90 + 20 * act, k)
    for j in range(3):
        u = ((t * 0.6 + j / 3) % 1)
        x = 360 + 300 * u
        S.line(d, [(x, 545 - 60 + 40 * j), (x + 50, 545 - 60 + 40 * j)], SUN, 5, k * act * (1 - u))
    c = (1080, 545)
    earth(d, c, 150, k, air=40 + 90 * act)
    rs = 250
    dashed_circle(d, c, rs, mix(S.BG, S.LINE, 0.5), 3, kin(T, 0.8))
    a = -math.pi / 2 + t * 0.2
    sat(d, (c[0] + rs * math.cos(a), c[1] + rs * math.sin(a)), 0.45, kin(T, 0.8), ang=a + math.pi / 2)
    S.pill(d, (230, 760), "quiet Sun" if act < 0.5 else "active Sun", 28, S.LINE if act < 0.5 else S.HILITE, kin(T, 1.0))
    S.pill(d, (1080, 860 - 30), "upper air: thin" if act < 0.5 else "upper air: puffed up, more drag", 26,
           S.GOOD if act < 0.5 else S.BAD, kin(T, 1.0))
    kb = kin(T, 6.8)
    S.box(d, (1440, 300, 1800, 560), S.PANEL, None, 22, 0, kb)
    S.text(d, (1620, 360), "solar cycle", 32, S.TXT, "Bold", "mm", k=kb)
    S.text(d, (1620, 430), "about 11", 54, S.HILITE, "Bold", "mm", k=kb)
    S.text(d, (1620, 495), "years", 32, S.DIM, "Bold", "mm", k=kb)
    S.pill(d, (1620, 640), "higher orbits: far less affected", 22, S.BLUE, kin(T, 8.2))

def s_eol(d, t, dur):
    S.chrome(d, "MYTH 3 · FOREVER", "The end of a satellite", "Low ones are often steered down to burn up. Geostationary ones are pushed up into a graveyard orbit.", t, dur)
    T = tl(t, dur)
    ka, kb = kin(T, 0.3), kin(T, 4.2)
    panel(d, (140, 240, 930, 820), "LOW ORBIT: DOWN", S.BAD, ka, 26)
    panel(d, (990, 240, 1780, 820), "GEOSTATIONARY: UP", S.BLUE, kb, 26)
    R = 1500
    cx, cy = 535, 760 + R
    arc_ground(d, cx, cy, R + 70, 150, 920, 810, mix(S.BG, AIRC, 0.25), ka)
    arc_ground(d, cx, cy, R, 150, 920, 810, OCEAN, ka)
    g = prog(T, 1.0, 3.6)
    path = [(220 + 600 * u, 360 + 330 * u ** 2.2) for u in np.linspace(0, 1, 50)]
    if g > 0:
        part = grow(path, g)
        S.line(d, part, mix(S.BG, S.LINE, 0.5), 4, 1)
        p = part[-1]
        hot = clamp((p[1] - 560) / 120)
        if hot > 0:
            for j in range(4):
                S.circle(d, (p[0] - 18 * j - 20, p[1] - 10 * j - 12), 16 - 3 * j, S.HILITE if j % 2 else S.BAD, None, k=hot, shadow=False)
        sat(d, p, 0.45 * (1 - 0.7 * hot), 1 - 0.6 * hot)
    else:
        sat(d, path[0], 0.45, ka)
    S.pill(d, (690, 340), "mostly burns up in the air", 26, S.BAD, kin(T, 3.4))
    # right: GEO ring and graveyard ring
    c = (1385, 900)
    for r, col, lab, st, ly in ((420, S.HILITE, "geostationary", 4.6, 900 - 420 + 34), (520, S.DIM, "graveyard: a few hundred km higher", 5.4, 900 - 520 - 50)):
        dashed_circle(d, c, r, col, 4, kin(T, st), n=50, a0=-math.pi / 2 - 0.62, a1=-math.pi / 2 + 0.62)
        S.text(d, (c[0], ly), lab, 26, col, "Bold", "mm", k=kin(T, st))
    u = prog(T, 6.2, 8.2)
    sp = (c[0], c[1] - 420 - 100 * u)
    sat(d, sp, 0.5, kb)
    if 0 < u < 1:
        S.arrow(d, (sp[0] + 70, sp[1] + 30), (sp[0] + 70, sp[1] - 30), S.BLUE, 5, 1)
    if T > 8.8:
        stamp(d, (1385, 690), "dead satellites = space junk", S.EXTRA, 34, -2, kin(T, 8.8), popk(T, 8.8))

def s_recap(d, t, dur):
    S.chrome(d, "RECAP", "Not floating. Falling.", "Gravity is still strong up there. Orbits are falling sideways. No engine needed. Higher is slower. Low orbits sink.", t, dur)
    T = tl(t, dur)
    cards = [("1", "Gravity is there", "about 90% at 400 km", GRAV), ("2", "Floating = falling", "free fall feels weightless", S.HILITE),
             ("3", "Falling sideways", "about 8 km/s keeps missing", VEL), ("4", "No engine to coast", "almost no air to slow it", S.GOOD),
             ("5", "Higher is slower", "one day at ~35,800 km", S.BLUE), ("6", "Nothing is forever", "drag slowly pulls low orbits down", AIRC)]
    for i, (n, a, b, c) in enumerate(cards):
        st = 0.4 + i * 1.1
        k = kin(T, st)
        if k <= 0.01: continue
        col, row = i % 3, i // 3
        x, y = 150 + col * 550, 270 + row * 270 + drop(T, st, 50)
        S.box(d, (x, y, x + 510, y + 230), S.PANEL, None, 24, 0, k)
        S.circle(d, (x + 70, y + 70), 40 * max(0.01, popk(T, st + 0.1)), c, None, k=k)
        S.text(d, (x + 70, y + 70), n, 38, S.ON_ACCENT, "Bold", "mm", k=k)
        S.text(d, (x + 130, y + 70), a, 40, S.TXT, "Bold", "lm", k=k)
        S.text(d, (x + 40, y + 165), b, 28, S.DIM, "SemiBold", "lm", k=k)

def s_end(d, t, dur):
    T = tl(t, dur)
    k = kin(T, 0.3, 0.6)
    S.pill(d, (W // 2, 230 + drop(T, 0.3, 30)), "NEXT EPISODE", 30, S.ACCENT, k)
    S.text(d, (W // 2, 330), "How does a web page actually reach you?", 76, S.TXT, "Bold", "mm", k=kin(T, 0.8, 0.6))
    ke = kin(T, 1.8)
    A, B = (360, 640), (1560, 640)
    nodes = [(700, 520), (960, 720), (1220, 540)]
    route = [A, nodes[0], nodes[1], nodes[2], B]
    for i in range(len(route) - 1):
        S.line(d, [route[i], route[i + 1]], S.LINE, 5, ke)
    S.line(d, [nodes[0], nodes[2]], mix(S.BG, S.LINE, 0.4), 4, ke)
    S.box(d, (A[0] - 110, A[1] - 80, A[0] + 110, A[1] + 70), S.PANEL, S.LINE, 16, 5, ke)
    S.box(d, (B[0] - 90, B[1] - 110, B[0] + 90, B[1] + 110), S.BLUE, None, 16, 0, ke)
    for j in range(3):
        S.box(d, (B[0] - 60, B[1] - 80 + j * 55, B[0] + 60, B[1] - 50 + j * 55), S.PANEL, None, 6, 0, ke, shadow=False)
    for n_ in nodes: S.circle(d, n_, 34, S.ACCENT, None, k=ke)
    if T > 3.0:
        for j in range(3):
            u = ((t * 0.35 + j / 3) % 1)
            p = grow(route[::-1], u)[-1]
            S.box(d, (p[0] - 18, p[1] - 14, p[0] + 18, p[1] + 14), S.HILITE, None, 6, 0, kin(T, 3.0), shadow=False)
    S.text(d, (W // 2, 900), "Subscribe so you don't miss it", 40, S.TXT, "SemiBold", "mm", k=kin(T, 3.4))

SCENES = [("01_hook", s_hook, 12), ("02_cover", s_cover, 12),
          ("03_myth1", s_myth1, 12), ("04_gravity", s_gravity, 12), ("05_freefall", s_freefall, 12),
          ("06_cannon", s_cannon, 12), ("07_curve", s_curve, 12), ("08_orbit", s_orbit, 12), ("09_sunrise", s_sunrise, 12),
          ("10_moon", s_moon, 12),
          ("11_myth2", s_myth2, 12), ("12_coast", s_coast, 12), ("13_speeds", s_speeds, 12), ("14_ellipse", s_ellipse, 12),
          ("15_launch", s_launch, 12), ("16_thrusters", s_thrusters, 12),
          ("17_higher", s_higher, 12), ("18_geo", s_geo, 12),
          ("19_myth3", s_myth3, 12), ("20_drag", s_drag, 12), ("21_sun", s_sun, 12), ("22_eol", s_eol, 12),
          ("23_recap", s_recap, 12), ("24_end", s_end, 8)]

NARRATION = {
 "01_hook": "Right now, about four hundred kilometres above you, a space station is falling. It's been falling for more than twenty-five years. It falls toward Earth every single second, and yet it never lands. So what's going on? How does a satellite stay up without falling back down?",
 "02_cover": "Here's the plan. We'll bust three common myths about satellites. Along the way, we'll meet the one big idea behind every orbit: falling sideways. Then we'll see why higher orbits are slower. And finally, why nothing in a low orbit stays up forever.",
 "03_myth1": "Myth number one: there's no gravity in space. It's easy to see why people believe it. Astronauts float around, water drifts in wobbly blobs, and nothing seems to weigh anything. So surely, up there, gravity just switches off. Right? Wrong! Let's check the numbers.",
 "04_gravity": "Here's Earth's curve, drawn to scale, with a space station about four hundred kilometres up. That's barely above the surface! Earth's radius is about six thousand four hundred kilometres, so the station is only a little farther from Earth's centre than you are. Gravity there is still about ninety percent as strong as on the ground.",
 "05_freefall": "So why do astronauts float? Because they're falling. Picture a box with a ball inside. If the box stands still, the ball drops to the floor. But if the box and the ball fall together, at the same rate, the ball never reaches the floor. Everything falls together, so nothing seems to weigh anything. That's free fall.",
 "06_cannon": "Now, the big idea: falling sideways. Isaac Newton imagined a cannon on a very tall mountain, firing sideways, with no air in the way. A slow cannonball curves down and lands nearby. Faster, and it lands farther away. Fire it fast enough, and the ground curves away beneath it as fast as it falls. It never lands!",
 "07_curve": "So how fast is fast enough? Here's a neat coincidence. In its first second, anything you drop falls about five metres. And over eight kilometres, Earth's surface curves down by about five metres. So if you travel sideways at about eight kilometres per second, you fall five metres while the ground drops five metres. You keep missing!",
 "08_orbit": "And that's what an orbit is. The satellite moves sideways, very fast, while gravity pulls it toward Earth's centre. With only its speed, it would fly off in a straight line. With only gravity, it would fall straight down. Put the two together, and you get a curved path that keeps falling around Earth, and keeps missing it.",
 "09_sunrise": "And the speeds are wild. A station about four hundred kilometres up travels at about seven point seven kilometres per second. That's around twenty-eight thousand kilometres per hour. It laps the whole planet in about ninety minutes, so the crew sees fifteen or sixteen sunrises every single day.",
 "10_moon": "Here's the beautiful part. The Moon is doing exactly the same thing. Newton realised that the pull that drops an apple also holds the Moon. The Moon is about sixty times farther from Earth's centre than we are, so gravity there is about thirty-six hundred times weaker. Each second, the Moon falls just over a millimetre away from a straight line.",
 "11_myth2": "Myth number two: satellites need engines to stay up. After all, a plane needs its engines to stay in the air, and a car slows to a stop when you take your foot off the pedal. So surely a satellite must be burning fuel all the time, just to keep going. Right? Nope!",
 "12_coast": "On the ground, a rolling ball slows down because of friction and air. But in orbit, there's almost no air, so there's almost nothing to slow a satellite down. Once it's moving, it keeps moving. That's Newton's first law. Gravity just bends its path into a curve, and gravity doesn't need any fuel.",
 "13_speeds": "In fact, speed decides the shape of the path. Too slow, and the path dips into Earth: it falls back. Just right, and you get a circle. Near the surface, ignoring air, that's about eight kilometres per second. A bit faster, and the orbit stretches into an ellipse. And above about eleven point two kilometres per second, you escape Earth completely.",
 "14_ellipse": "Most real orbits are ellipses, slightly stretched circles, with Earth's centre at one focus. On an ellipse, a satellite speeds up as it swoops in close to Earth, and slows down as it climbs away. It's like a ball rolling in a bowl: low means fast, high means slow. Height and speed keep trading places.",
 "15_launch": "So what is a rocket's real job? Not mostly going up. Going sideways! A rocket climbs out of the thick lower air, then tips over and speeds up along the horizon. For a station's orbit, nearly nine tenths of the energy goes into speed, not height. And rockets often launch eastward, to borrow a little extra speed from Earth's spin.",
 "16_thrusters": "So what are a satellite's thrusters for? Small changes. Raising or lowering the orbit. Holding exactly the right spot, which is called station keeping. Sidestepping a piece of debris. And at the end of its life, steering out of the way. None of that is needed just to stay up.",
 "17_higher": "Now, a surprise: the higher the orbit, the slower it goes. Gravity is weaker farther out, so you need less speed to keep missing Earth, and each lap is longer too. A station four hundred kilometres up laps Earth in about ninety minutes. G P S satellites, about twenty thousand kilometres up, take about twelve hours. And the Moon takes about twenty-seven days.",
 "18_geo": "There's one very special height: about thirty-five thousand eight hundred kilometres above the equator. Up there, one lap takes one day, so the satellite keeps pace with Earth's spin. From the ground, it seems to hang still in the sky. That's why a satellite dish on a roof can stay pointed at one fixed spot.",
 "19_myth3": "Myth number three: satellites stay up forever. If nothing slows them down, surely they just keep going, for ever and ever? Well, not quite. Remember when I said there's almost no air up there? That little word, almost, really matters.",
 "20_drag": "Low orbits still brush the very top of the atmosphere. The air there is incredibly thin, but at nearly eight kilometres per second, it adds up. Every lap, a tiny bit of drag steals a little energy, and the orbit slowly sinks. That's why the space station needs regular boosts from its engines, or it would gradually spiral down.",
 "21_sun": "And the Sun changes the rules. The Sun's activity rises and falls over a cycle of about eleven years. When it's active, extra energy heats Earth's upper atmosphere, and it puffs up. So satellites in low orbits suddenly meet thicker air, feel more drag, and sink faster. Higher orbits are far less affected.",
 "22_eol": "So what happens at the end? Many low satellites are steered down on purpose, so they mostly burn up in the atmosphere. Geostationary satellites are too high for that, so they're pushed a few hundred kilometres higher, into a graveyard orbit, out of the way. Leaving dead satellites in busy orbits just adds to the space junk problem.",
 "23_recap": "Let's recap! Gravity is still strong up there: about ninety percent. Astronauts float because they're falling. An orbit is falling sideways, fast enough to keep missing Earth. No engine is needed to coast. Higher orbits are slower. And low orbits slowly sink, so nothing stays up forever. Satellites aren't floating. They're falling, beautifully.",
 "24_end": "Next episode: how does a web page actually reach you? Subscribe so you don't miss it!",
}
OUTPUT = "how_satellites_stay_up_ep18_narrated.mp4"

def render(name, fn, dur): S.render_to("ep18", name, fn, dur)

if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(S.preview("ep18", SCENES))
