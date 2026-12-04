"""Tech 101, episode 30: How does a robot vacuum map your home? (lidar, bump sensors and SLAM). Style: paper.
Format: deep-dive (feel, count, see, map, locate, plan)."""
import math, sys
import numpy as np
from PIL import Image, ImageDraw
import style
from style import clamp, ease, prog, pop, grow, mix
from ep5 import stamp, tick_mark, cross_mark
from ep15 import dashed, dot, poly, panel
from ep24 import card
from ep27 import car_icon

S = style.get("paper")
W, H, FPS = S.W, S.H, S.FPS
VOICE, SPEED, LANG = S.VOICE, S.SPEED, S.LANG

# one colour per idea, used the same way in every scene
BODY = (84, 88, 112)        # robot body
BUMPER = (160, 164, 186)    # bumper shell
TURRET = (46, 48, 64)       # lidar turret
LASER = S.BAD               # laser beam / lidar dots
WALL = (58, 58, 76)
DARK = WALL
UNK = (224, 218, 204)       # unknown grid cell
FREE = S.PANEL              # free grid cell
OCC = WALL                  # occupied grid cell
TRUE_C = S.GOOD             # where it really is
EST = S.HILITE              # where it thinks it is
PATH_C = S.ACCENT
SOFA = (196, 150, 120)
BED = (150, 170, 214)
WOOD = (176, 130, 90)
ROOM_A = (150, 214, 220)
ROOM_B = (246, 196, 150)
OK, BAD = S.GOOD, S.BAD

# ---------------- timing helpers ----------------
BASE = 12.0
def tl(t, dur): return t * BASE / max(dur, 1e-6)
def kin(T, a, d=0.45): return prog(T, a, a + d)
def drop(T, a, dist=60): return (1 - pop(T, a, a + 0.6)) * dist
def popk(T, a, d=0.55): return pop(T, a, a + d)
def step_title(n, name): return f"STEP {n} · {name}"

# ---------------- the example home (metres; x right, y down) ----------------
def rect_segs(x0, y0, x1, y1): return [(x0, y0, x1, y0), (x1, y0, x1, y1), (x1, y1, x0, y1), (x0, y1, x0, y0)]
RW, RH = 6.0, 4.0
SOFA_R = (0.4, 0.3, 2.4, 1.0)
BED_R = (4.3, 0.25, 5.75, 2.1)
CUP_R = (5.2, 3.4, 5.9, 3.9)
LEGS = [(1.3, 2.5), (2.3, 2.5), (1.3, 3.2), (2.3, 3.2)]
LEG = 0.05
SEGS = rect_segs(0, 0, RW, RH) + [(3.6, 0, 3.6, 1.5), (3.6, 2.4, 3.6, 4.0)]
SEGS += rect_segs(*SOFA_R) + rect_segs(*BED_R) + rect_segs(*CUP_R)
for lx, ly in LEGS: SEGS += rect_segs(lx - LEG, ly - LEG, lx + LEG, ly + LEG)
SEG = np.array(SEGS, float)

def cast(x, y, angs, maxr=8.0):
    """Ray-cast from (x, y) at the given angles against every wall/furniture segment. Returns ranges."""
    angs = np.asarray(angs, float)
    dx, dy = np.cos(angs)[:, None], np.sin(angs)[:, None]
    x1, y1, x2, y2 = SEG.T
    ex, ey = x2 - x1, y2 - y1
    den = dx * ey - dy * ex
    wx, wy = x1 - x, y1 - y
    with np.errstate(divide="ignore", invalid="ignore"):
        t = (wx * ey - wy * ex) / den
        u = (wx * dy - wy * dx) / den
    ok = (np.abs(den) > 1e-9) & (t > 1e-6) & (u >= -1e-9) & (u <= 1 + 1e-9)
    t = np.where(ok, t, np.inf)
    return np.minimum(t.min(1), maxr)

class View:
    def __init__(self, ox, oy, sc): self.ox, self.oy, self.sc = ox, oy, sc
    def p(self, x, y): return (self.ox + x * self.sc, self.oy + y * self.sc)
    def r(self, xy0, xy1):
        a, b = self.p(*xy0), self.p(*xy1); return (a[0], a[1], b[0], b[1])

def draw_room(d, v, k=1.0, floor=True, furniture=True, walls=True, wall_col=WALL, wall_k=1.0, st=None, wall_w=None):
    st = st or S
    if k <= 0.01: return
    if floor: st.box(d, v.r((0, 0), (RW, RH)), FREE, None, 6, 0, k)
    if furniture:
        st.box(d, v.r(SOFA_R[:2], SOFA_R[2:]), SOFA, None, int(v.sc * 0.12), 0, k, shadow=False)
        st.box(d, v.r(BED_R[:2], BED_R[2:]), BED, None, int(v.sc * 0.1), 0, k, shadow=False)
        st.box(d, v.r(CUP_R[:2], CUP_R[2:]), WOOD, None, int(v.sc * 0.05), 0, k, shadow=False)
        a, b = v.p(1.15, 2.35), v.p(2.45, 3.35)
        st.box(d, (a[0], a[1], b[0], b[1]), mix(S.BG, WOOD, 0.35), None, int(v.sc * 0.08), 0, k * 0.8, shadow=False)
        for lx, ly in LEGS: dot(d, v.p(lx, ly), max(3, v.sc * 0.06), WOOD, k, st=st)
    if walls:
        w = wall_w or max(4, int(v.sc * 0.06))
        for x0, y0, x1, y1 in SEGS[:6]:
            st.line(d, [v.p(x0, y0), v.p(x1, y1)], wall_col, w, k * wall_k)

def robot(d, c, r, ang, k=1.0, st=None, spin=None, body=None, bumper_shift=0.0):
    """Top-down robot vacuum: round body, bumper on the front half, lidar turret. ang = heading (rad)."""
    st = st or S
    if k <= 0.01: return
    body = body or BODY
    st.circle(d, c, r, body, None, k=k)
    cx, cy = c[0] - bumper_shift * math.cos(ang), c[1] - bumper_shift * math.sin(ang)
    outer = [(cx + r * math.cos(a), cy + r * math.sin(a)) for a in np.linspace(ang - 1.65, ang + 1.65, 28)]
    inner = [(cx + r * 0.83 * math.cos(a), cy + r * 0.83 * math.sin(a)) for a in np.linspace(ang + 1.65, ang - 1.65, 28)]
    poly(d, outer + inner, BUMPER, k, shadow=False, st=st)
    tc = (c[0] - r * 0.14 * math.cos(ang), c[1] - r * 0.14 * math.sin(ang))
    st.circle(d, tc, r * 0.36, TURRET, None, k=k, shadow=False)
    if spin is not None:
        st.line(d, [tc, (tc[0] + r * 0.32 * math.cos(spin), tc[1] + r * 0.32 * math.sin(spin))], LASER, max(2, int(r * 0.12)), k)

def robot_side(d, x, yf, w=360, k=1.0, st=None, face=1):
    """Side view of a robot vacuum standing on the floor line yf, facing +x (face=1) or -x."""
    st = st or S
    hgt = w * 0.26
    if k <= 0.01: return yf - hgt - 30
    st.box(d, (x - w / 2, yf - hgt - 14, x + w / 2, yf - 14), BODY, None, int(hgt * 0.4), 0, k)
    fx = x + face * w / 2
    st.box(d, (min(fx, fx - face * 26), yf - hgt - 10, max(fx, fx - face * 26), yf - 18), BUMPER, None, 10, 0, k, shadow=False)
    st.box(d, (x - w * 0.16, yf - hgt - 46, x + w * 0.1, yf - hgt - 12), TURRET, None, 12, 0, k, shadow=False)
    for sx in (-0.26, 0.22):
        st.circle(d, (x + face * w * sx, yf - 22), 22, TURRET, None, k=k, shadow=False)
        st.circle(d, (x + face * w * sx, yf - 22), 8, (200, 200, 210), None, k=k, shadow=False)
    return yf - hgt - 30   # height of the lidar beam

# ---------------- the mapping run (precomputed once) ----------------
CELL, GX0, GY0 = 0.1, -0.2, -0.2
GW, GH = 64, 44
WAYPTS = [(2.9, 2.0), (2.9, 1.4), (1.0, 1.6), (0.7, 2.0), (0.7, 3.6), (3.0, 3.6), (3.1, 2.0), (4.1, 1.95), (4.0, 2.75),
          (5.6, 2.9), (5.6, 2.4), (4.1, 2.4)]
def _poses(pts, step=0.12):
    out = []
    for (x0, y0), (x1, y1) in zip(pts[:-1], pts[1:]):
        L = math.hypot(x1 - x0, y1 - y0); n = max(1, int(L / step)); h = math.atan2(y1 - y0, x1 - x0)
        for i in range(n): out.append((x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n, h))
    out.append((pts[-1][0], pts[-1][1], out[-1][2]))
    return out
POSES = _poses(WAYPTS)
NA = 180
ANGS = np.linspace(0, 2 * math.pi, NA, endpoint=False)
_SS = np.arange(0, 8.0, 0.05)

def _cells(xs, ys):
    i = np.clip(np.floor((ys - GY0) / CELL).astype(int), 0, GH - 1)
    j = np.clip(np.floor((xs - GX0) / CELL).astype(int), 0, GW - 1)
    return np.unique(i * GW + j)

def _build():
    L = np.zeros(GH * GW, np.float32)
    grids, scans = [], []
    for x, y, h in POSES:
        r = cast(x, y, ANGS)
        scans.append(r)
        c, s_ = np.cos(ANGS)[:, None], np.sin(ANGS)[:, None]
        m = _SS[None, :] < (r[:, None] - 0.06)
        fx, fy = (x + c * _SS[None, :])[m], (y + s_ * _SS[None, :])[m]
        hit = r < 7.99
        hx, hy = x + np.cos(ANGS[hit]) * (r[hit] + 0.01), y + np.sin(ANGS[hit]) * (r[hit] + 0.01)
        hc = _cells(hx, hy)
        fc = np.setdiff1d(_cells(fx, fy), hc)
        L[fc] -= 0.4; L[hc] += 0.9
        np.clip(L, -2.0, 3.5, out=L)
        grids.append(L.copy())
    return grids, scans
GRIDS, SCANS = _build()
NP = len(POSES)

def grid_rgb(L, room_split=None):
    L = L.reshape(GH, GW)
    unk, fr, oc = np.array(UNK, float), np.array(FREE, float), np.array(OCC, float)
    fk = np.clip((-L - 0.1) / 0.6, 0, 1)[..., None]
    okk = np.clip((L - 0.2) / 1.0, 0, 1)[..., None]
    out = unk + (fr - unk) * fk
    out = np.where(L[..., None] > 0, unk + (oc - unk) * okk, out)
    if room_split is not None:
        xs = GX0 + (np.arange(GW) + 0.5) * CELL
        ca, cb = np.array(mix(FREE, ROOM_A, room_split), float), np.array(mix(FREE, ROOM_B, room_split), float)
        free = (L < -0.5)
        out = np.where(free[..., None] & (xs[None, :, None] < 3.6), ca, out)
        out = np.where(free[..., None] & (xs[None, :, None] > 3.6), cb, out)
    return out

def draw_grid(d, v, L, k=1.0, lines=False, room_split=None, st=None):
    st = st or S
    if k <= 0.01: return
    arr = grid_rgb(L, room_split)
    bg = np.array(st.BG, float)
    arr = bg + (arr - bg) * clamp(k)
    im = Image.fromarray(arr.astype("uint8")).resize((int(round(GW * CELL * v.sc)), int(round(GH * CELL * v.sc))), Image.NEAREST)
    x0, y0 = v.p(GX0, GY0)
    d._image.paste(im, (int(x0), int(y0)))
    if lines:
        lc = st.fade(mix(UNK, WALL, 0.18), k)
        for j in range(GW + 1):
            x = x0 + j * CELL * v.sc; d.line([(x, y0), (x, y0 + GH * CELL * v.sc)], fill=lc, width=1)
        for i in range(GH + 1):
            y = y0 + i * CELL * v.sc; d.line([(x0, y), (x0 + GW * CELL * v.sc, y)], fill=lc, width=1)

def pose_at(u):
    """Interpolated pose along the mapping run, u in 0..1."""
    f = clamp(u) * (NP - 1); i = int(f); a = f - i
    if i >= NP - 1: return POSES[-1], NP - 1
    (x0, y0, h0), (x1, y1, h1) = POSES[i], POSES[i + 1]
    dh = (h1 - h0 + math.pi) % (2 * math.pi) - math.pi
    return (x0 + (x1 - x0) * a, y0 + (y1 - y0) * a, h0 + dh * a), i

def rays(d, v, x, y, r, k, every=4, a0=0, upto=None, col=None, width=2, st=None):
    st = st or S
    n = len(r) if upto is None else upto
    for q in range(0, n, every):
        a = ANGS[q] + a0
        st.line(d, [v.p(x, y), v.p(x + math.cos(a) * r[q], y + math.sin(a) * r[q])], mix(st.BG, col or LASER, 0.45), width, k)

def scan_dots(d, v, x, y, r, k, upto=None, rad=4, col=None, st=None, every=1):
    n = len(r) if upto is None else upto
    for q in range(0, n, every):
        if r[q] > 7.99: continue
        a = ANGS[q]
        dot(d, v.p(x + math.cos(a) * r[q], y + math.sin(a) * r[q]), rad, col or LASER, k, st=st)

def arrow_path(d, pts, col, width, k, st=None):
    st = st or S
    if len(pts) < 2 or k <= 0.01: return
    st.line(d, pts[:-1], col, width, k)
    st.arrow(d, pts[-2], pts[-1], col, width, k)

def battery(d, c, w, level, k, col=None, st=None):
    st = st or S
    x, y = c; h = w * 0.5
    st.box(d, (x - w / 2, y - h / 2, x + w / 2, y + h / 2), DARK, None, int(h * 0.2), 0, k)
    st.box(d, (x + w / 2, y - h * 0.2, x + w / 2 + w * 0.08, y + h * 0.2), DARK, None, 4, 0, k, shadow=False)
    st.box(d, (x - w / 2 + 8, y - h / 2 + 8, x - w / 2 + 8 + (w - 16) * clamp(level), y + h / 2 - 8),
           col or (OK if level > 0.3 else BAD), None, int(h * 0.12), 0, k, shadow=False)

# ================= scenes =================
def s_hook(d, t, dur):
    S.chrome(d, "", "It draws a map", "Early robot vacuums bumped around at random. Many newer ones map your home on their first run.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.2)
    v = View(150, 290, 135)
    u = prog(T, 0.6, 10.5)
    (x, y, h), i = pose_at(u)
    draw_grid(d, v, GRIDS[i] if u > 0 else np.zeros(GH * GW), k)
    rays(d, v, x, y, SCANS[i], k * kin(T, 0.6), every=6)
    robot(d, v.p(x, y), 0.19 * v.sc, h, k, spin=t * 9)
    items = [("Never seen your home", "nobody hands it a floor plan", S.ACCENT),
             ("Draws a map as it drives", "walls, rooms, furniture", S.HILITE),
             ("Knows where it is on it", "and plans where to go next", OK)]
    for q, (a, b, col) in enumerate(items):
        st = 3.0 + q * 1.4
        kk = kin(T, st)
        if kk <= 0.01: continue
        card(d, 1060, 280 + q * 170 + drop(T, st, 40), 740, 145, a, b, col, kk, 46, 30)
    if T > 8.2:
        stamp(d, (1430, 820), "HOW?", S.HILITE, 52, 6, kin(T, 8.2), popk(T, 8.2))

ROUTE = [("1", "Feel", "bumpers and cliff sensors", S.HILITE), ("2", "Count", "wheel turns", S.BLUE),
         ("3", "See", "a spinning laser", LASER), ("4", "Map", "a grid of squares", WALL),
         ("5", "Locate", "SLAM", OK), ("6", "Plan", "rooms, lanes, the way home", S.EXTRA)]

def s_route(d, t, dur):
    S.chrome(d, "", "Six steps", "Feel, count, see, map, locate, and plan.", t, dur)
    T = tl(t, dur)
    hi = int(t / 1.2) % 6 if T > 5.6 else -1
    for q, (n, a, b, c) in enumerate(ROUTE):
        st = 0.4 + q * 0.8
        kk = kin(T, st, 0.35)
        if kk <= 0.01: continue
        y = 250 + q * 100 + drop(T, st, 30)
        S.box(d, (520, y, 1700, y + 86), S.PANEL, c if q == hi else None, 22, 5, kk)
        S.circle(d, (575, y + 43), 28, c, None, k=kk, shadow=False)
        S.text(d, (575, y + 43), n, 32, S.ON_ACCENT, "Bold", "mm", k=kk)
        S.text(d, (630, y + 43), a, 44, S.TXT, "Bold", "lm", k=kk)
        S.text(d, (900, y + 43), b, 34, S.DIM, "SemiBold", "lm", k=kk)
    k0 = kin(T, 0.3)
    robot(d, (300, 430), 120, -math.pi / 2, k0, spin=t * 6)
    S.arrow(d, (300, 580), (300, 650), S.LINE, 6, kin(T, 2.5))
    v = View(170, 680, 40)
    draw_grid(d, v, GRIDS[-1], kin(T, 4.0))

# ---------- STEP 1: FEEL ----------
def _bounce():
    rng = np.random.default_rng(4)
    x, y, a = 3.0, 2.0, 0.55
    pts = [(x, y)]
    for _ in range(26):
        c, s_ = math.cos(a), math.sin(a)
        cand = []
        if c > 1e-6: cand.append(((5.8 - x) / c, (-1, 0)))
        if c < -1e-6: cand.append(((0.2 - x) / c, (1, 0)))
        if s_ > 1e-6: cand.append(((3.8 - y) / s_, (0, -1)))
        if s_ < -1e-6: cand.append(((0.2 - y) / s_, (0, 1)))
        tm, nrm = min(cand)
        x, y = x + c * tm, y + s_ * tm
        pts.append((x, y))
        a = math.atan2(nrm[1], nrm[0]) + rng.uniform(-1.25, 1.25)
    return pts
BOUNCE = _bounce()

def s_random(d, t, dur):
    S.chrome(d, step_title(1, "FEEL"), "No map at all", "The earliest robot vacuums drove until they hit something, turned a random amount, and set off again.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    v = View(140, 280, 135)
    S.box(d, v.r((0, 0), (6, 4)), FREE, None, 8, 0, k)
    for x0, y0, x1, y1 in SEGS[:4]: S.line(d, [v.p(x0, y0), v.p(x1, y1)], WALL, 8, k)
    u = prog(T, 0.8, 10.5)
    pts = [v.p(*p) for p in BOUNCE]
    g = grow(pts, u)
    if len(g) > 1: S.line(d, g, mix(FREE, PATH_C, 0.55), 6, k)
    if u > 0:
        hx = g[-1]; prev = g[-2] if len(g) > 1 else pts[0]
        robot(d, hx, 0.19 * v.sc, math.atan2(hx[1] - prev[1], hx[0] - prev[0]) if len(g) > 1 else 0.5, k)
    kp = kin(T, 1.6)
    panel(d, (1080, 280, 1800, 760), "THE OLD RULES", S.DIM, kp, 28)
    rules = [("1", "Drive straight"), ("2", "Bump: turn a random amount"), ("3", "Repeat (plus spirals,"), ("", "wall following)")]
    for q, (n, s) in enumerate(rules):
        kk = kin(T, 2.2 + q * 0.6)
        y = 380 + q * 80
        if n:
            S.circle(d, (1130, y), 24, S.HILITE, None, k=kk, shadow=False)
            S.text(d, (1130, y), n, 28, S.ON_ACCENT, "Bold", "mm", k=kk)
        S.text(d, (1175, y), s, 38, S.TXT, "Bold", "lm", k=kk)
    S.pill(d, (1440, 700), "covers the floor... eventually", 28, S.LINE, kin(T, 6.0))

def s_bumper(d, t, dur):
    S.chrome(d, step_title(1, "FEEL"), "The bumper", "The bumper is a shell on springs. Pushed in, it presses a switch, or blocks a tiny beam of light.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    r = 210
    yy = 760 - 150 * prog(T, 0.8, 3.0)
    c = (620, yy)
    S.box(d, (420, 352, 540, 424), WOOD, None, 12, 0, k)
    S.text(d, (480, 388), "chair leg", 26, S.ON_ACCENT, "Bold", "mm", k=k)
    hit = prog(T, 3.0, 3.4)
    robot(d, c, r, -math.pi / 2, k, bumper_shift=12 * hit, spin=t * 4)
    for q, a in enumerate((-math.pi / 2 - 0.75, -math.pi / 2 + 0.75)):
        sx, sy = c[0] + r * 0.74 * math.cos(a), c[1] + r * 0.74 * math.sin(a)
        on = hit if q == 0 else 0
        S.box(d, (sx - 18, sy - 12, sx + 18, sy + 12), mix(TURRET, S.HILITE, on), None, 5, 0, k, shadow=False)
    S.text(d, (c[0] - 150, c[1] + 40), "L", 34, S.TXT if hit < 0.5 else S.HILITE, "Bold", "mm", k=k)
    S.text(d, (c[0] + 150, c[1] + 40), "R", 34, S.TXT, "Bold", "mm", k=k)
    items = [("Shell on springs", "the whole front half", BUMPER), ("Pushed in", "presses a switch or blocks a light beam", S.HILITE),
             ("Which side?", "one sensor on each side", OK)]
    for q, (a, b, col) in enumerate(items):
        st = 1.0 + q * 1.4
        kk = kin(T, st)
        if kk <= 0.01: continue
        card(d, 1000, 270 + q * 160 + drop(T, st, 30), 800, 135, a, b, col, kk, 42, 28)
    if T > 6.4:
        stamp(d, (1400, 800), "hit on the left: turn right", S.ACCENT, 38, 3, kin(T, 6.4), popk(T, 6.4))
    if T > 7.0:
        ang = -math.pi / 2 + 0.8 * prog(T, 7.0, 9.0)
        S.arrow(d, (c[0], c[1]), (c[0] + 130 * math.cos(ang), c[1] + 130 * math.sin(ang)), S.ACCENT, 10, kin(T, 7.0))

def s_cliff(d, t, dur):
    S.chrome(d, step_title(1, "FEEL"), "Cliff sensors", "Infrared light shines at the floor. Over a drop, the reflection fades, so the robot stops and reverses.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    yf, edge, ylow = 640, 1020, 840
    S.box(d, (100, yf, edge, yf + 26), mix(WOOD, FREE, 0.3), None, 4, 0, k)
    S.box(d, (edge - 20, yf, edge, ylow), mix(WOOD, FREE, 0.45), None, 4, 0, k, shadow=False)
    S.box(d, (edge - 20, ylow, 1180, ylow + 26), mix(WOOD, FREE, 0.3), None, 4, 0, k, shadow=False)
    S.text(d, (1120, 760), "stairs", 30, S.DIM, "Bold", "mm", k=k)
    fwd = prog(T, 0.6, 5.0); back = prog(T, 6.0, 7.6)
    x = 360 + (edge - 360 + 10) * fwd - 160 * back
    sx = x + 150
    robot_side(d, x - 0, yf, 360, k)
    over = sx > edge
    ybot = ylow if over else yf
    S.line(d, [(sx, yf - 16), (sx, ybot)], mix(S.BG, LASER, 0.6), 5, k)
    if not over:
        S.line(d, [(sx + 2, yf), (sx + 14, yf - 16)], mix(S.BG, LASER, 0.6), 4, k)
    refl = 0.15 if over else 0.9
    kp = kin(T, 1.0)
    panel(d, (1240, 270, 1800, 560), "REFLECTED LIGHT", S.DIM, kp, 28)
    S.box(d, (1290, 380, 1750, 440), UNK, None, 14, 0, kp, shadow=False)
    S.box(d, (1290, 380, 1290 + 460 * refl, 440), OK if not over else BAD, None, 14, 0, kp, shadow=False)
    S.text(d, (1520, 500), "floor below: carry on" if not over else "drop! stop and reverse", 32,
           S.TXT if not over else BAD, "Bold", "mm", k=kp)
    kr = kin(T, 7.8)
    panel(d, (1240, 600, 1800, 860), "BUT...", S.DIM, kr, 28)
    S.box(d, (1290, 680, 1500, 800), (40, 40, 52), None, 10, 0, kr)
    S.text(d, (1395, 740), "dark rug", 26, (220, 220, 230), "Bold", "mm", k=kr)
    S.text(d, (1650, 720), "reflects", 30, S.TXT, "Bold", "mm", k=kr)
    S.text(d, (1650, 762), "very little", 30, S.TXT, "Bold", "mm", k=kr)

# ---------- STEP 2: COUNT ----------
NSLOT = 12
def slot_open(rot):
    """Is a slot under the light gate (at the top of the disc)?"""
    rel = ((-math.pi / 2 - rot) % (2 * math.pi / NSLOT)) / (2 * math.pi / NSLOT)
    return 1 if rel < 0.5 else 0

def s_encoder(d, t, dur):
    S.chrome(d, step_title(2, "COUNT"), "Wheel encoders", "A slotted disc chops a beam of light as the wheel turns. Count the pulses to know how far it rolled.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    c = (430, 560)
    w = 0.55
    rot = w * max(0, T - 1.0)
    S.circle(d, c, 250, TURRET, None, k=k)
    S.circle(d, c, 200, (90, 92, 110), None, k=k, shadow=False)
    S.circle(d, c, 170, mix(S.PANEL, BUMPER, 0.4), None, k=k, shadow=False)
    for q in range(NSLOT):
        a = rot + q * 2 * math.pi / NSLOT
        a0, a1 = a - math.pi / NSLOT / 2, a + math.pi / NSLOT / 2
        pts = [(c[0] + 120 * math.cos(b), c[1] + 120 * math.sin(b)) for b in np.linspace(a0, a1, 5)]
        pts += [(c[0] + 160 * math.cos(b), c[1] + 160 * math.sin(b)) for b in np.linspace(a1, a0, 5)]
        poly(d, pts, S.BG, k, shadow=False)
    S.circle(d, c, 36, TURRET, None, k=k, shadow=False)
    # light gate at the top
    gx, gy = c[0], c[1] - 140
    S.box(d, (gx - 70, gy - 70, gx - 30, gy + 50), S.ACCENT, None, 8, 0, k, shadow=False)
    S.box(d, (gx + 30, gy - 70, gx + 70, gy + 50), S.ACCENT, None, 8, 0, k, shadow=False)
    lit = slot_open(rot) if T > 1.0 else 0
    if lit: S.line(d, [(gx - 30, gy - 10), (gx + 30, gy - 10)], LASER, 6, k)
    S.text(d, (gx, 282), "light gate", 30, S.TXT, "Bold", "mm", k=k)
    # pulse train
    kp = kin(T, 1.2)
    panel(d, (820, 270, 1800, 520), "PULSES", S.DIM, kp, 28)
    pts = []
    for qq in range(301):
        uu = qq / 300
        tau = T - (1 - uu) * 4.0
        lev = slot_open(w * max(0, tau - 1.0)) if tau > 1.0 else 0
        pts.append((860 + 900 * uu, 470 - 90 * lev))
    S.line(d, pts, S.ACCENT, 5, kp)
    cnt = int(rot / (2 * math.pi / NSLOT)) if T > 1.0 else 0
    S.text(d, (1770, 306), f"count: {cnt}", 34, S.TXT, "Bold", "ra", k=kp, mono=True)
    ke = kin(T, 5.2)
    panel(d, (820, 560, 1800, 860), "HOW FAR?", S.DIM, ke, 28)
    S.text(d, (860, 660), "1 turn = 3.14 × wheel diameter", 40, S.TXT, "Bold", "lm", k=ke)
    S.text(d, (860, 740), "3.14 × 7 cm = about 22 cm", 48, S.HILITE, "Bold", "lm", k=kin(T, 6.4))
    S.pill(d, (1600, 800), "example wheel", 24, S.LINE, kin(T, 6.4))

def s_turn(d, t, dur):
    S.chrome(d, step_title(2, "COUNT"), "Two wheels, no steering", "Same speed: straight. One faster: it curves. Opposite: it spins. Tracking both wheels is odometry.", t, dur)
    T = tl(t, dur)
    cases = [("Same speed", "straight ahead", 1.0, 1.0), ("Left faster", "curves right", 1.0, 0.45), ("Opposite", "spins on the spot", 1.0, -1.0)]
    for q, (a, b, vl, vr) in enumerate(cases):
        st = 0.4 + q * 2.6
        kk = kin(T, st)
        x0 = 120 + q * 570
        panel(d, (x0, 260, x0 + 540, 860), "", S.DIM, kk)
        cx = x0 + 270
        u = prog(T, st + 0.5, st + 2.6)
        if q == 0:
            pts = [(cx, 700 - 300 * s) for s in np.linspace(0, u, 30)]
            pos, h = pts[-1], -math.pi / 2
        elif q == 1:
            R = 230; C = (cx - 110 + R, 700)
            ph = np.linspace(0, 1.25 * u, 30)
            pts = [(C[0] - R * math.cos(p), C[1] - R * math.sin(p)) for p in ph]
            pos, h = pts[-1], math.atan2(-math.cos(ph[-1]), math.sin(ph[-1]))
        else:
            pts = [(cx, 560)]; pos, h = (cx, 560), -math.pi / 2 + 2 * math.pi * u
        if q < 2 and len(pts) > 1: S.line(d, pts, mix(S.PANEL, PATH_C, 0.6), 8, kk)
        if q == 0: pos = (cx, pos[1])
        if q == 1: pos = (pos[0], pos[1])
        robot(d, pos, 60, h, kk)
        for side, vv in ((-1, vl), (1, vr)):
            wa = h + side * math.pi / 2
            wx, wy = pos[0] + 72 * math.cos(wa), pos[1] + 72 * math.sin(wa)
            L = 70 * vv
            S.arrow(d, (wx, wy), (wx + L * math.cos(h), wy + L * math.sin(h)), S.HILITE, 7, kk * kin(T, st + 0.3))
        if q == 2:
            arc = [(cx + 120 * math.cos(a), 560 + 120 * math.sin(a)) for a in np.linspace(-2.6, -0.2, 20)]
            arrow_path(d, arc, S.ACCENT, 6, kin(T, st + 0.8))
        S.text(d, (cx, 790), a, 40, S.TXT, "Bold", "mm", k=kk)
        S.text(d, (cx, 836), b, 30, S.DIM, "SemiBold", "mm", k=kk)

# drift: a true loop and the estimate that comes from counting wheel turns alone
def _drift():
    corners = [(1.0, 1.0), (5.0, 1.0), (5.0, 3.0), (1.0, 3.0), (1.0, 1.25)]
    tp = []
    for (x0, y0), (x1, y1) in zip(corners[:-1], corners[1:]):
        L = math.hypot(x1 - x0, y1 - y0); n = int(L / 0.05)
        for i in range(n): tp.append((x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n))
    tp.append(corners[-1])
    ep = [tp[0]]; bias = 0.0
    for (x0, y0), (x1, y1) in zip(tp[:-1], tp[1:]):
        h = math.atan2(y1 - y0, x1 - x0) + bias
        L = math.hypot(x1 - x0, y1 - y0) * 1.03
        ep.append((ep[-1][0] + L * math.cos(h), ep[-1][1] + L * math.sin(h)))
        bias += 0.0017
    return tp, ep
TRUEP, ESTP = _drift()

def s_drift(d, t, dur):
    S.chrome(d, step_title(2, "COUNT"), "Small errors add up", "Wheels slip and jolt. A tiny heading error grows into a big position error. A gyroscope helps, but it drifts.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    v = View(150, 300, 130)
    S.box(d, v.r((0, 0), (6, 4)), FREE, None, 8, 0, k)
    for x0, y0, x1, y1 in SEGS[:4]: S.line(d, [v.p(x0, y0), v.p(x1, y1)], mix(FREE, WALL, 0.35), 6, k)
    u = prog(T, 0.8, 9.0)
    n = max(2, int(len(TRUEP) * u))
    tp = [v.p(*p) for p in TRUEP[:n]]; ep = [v.p(*p) for p in ESTP[:n]]
    S.line(d, tp, TRUE_C, 6, k)
    for a, b in zip(ep[:-1:6], ep[3::6]): S.line(d, [a, b], EST, 6, k)
    h = math.atan2(tp[-1][1] - tp[-2][1], tp[-1][0] - tp[-2][0])
    he = math.atan2(ep[-1][1] - ep[-2][1], ep[-1][0] - ep[-2][0])
    robot(d, ep[-1], 22, he, k * 0.55, body=mix(S.BG, EST, 0.8))
    robot(d, tp[-1], 22, h, k)
    kl = kin(T, 2.0)
    S.box(d, (1000, 290, 1040, 312), TRUE_C, None, 6, 0, kl, shadow=False)
    S.text(d, (1060, 301), "where it really is", 32, S.TXT, "Bold", "lm", k=kl)
    for q in range(3): S.box(d, (1000 + q * 15, 352, 1010 + q * 15, 372), EST, None, 3, 0, kl, shadow=False)
    S.text(d, (1060, 362), "where it thinks it is", 32, S.TXT, "Bold", "lm", k=kl)
    items = [("Wheel slip", "on rugs and carpets", S.BAD), ("Bumps", "door thresholds, cables", S.HILITE),
             ("Gyroscope", "keeps the heading honest", S.BLUE)]
    for q, (a, b, col) in enumerate(items):
        st = 3.0 + q * 1.3
        kk = kin(T, st)
        if kk <= 0.01: continue
        card(d, 1000, 430 + q * 145 + drop(T, st, 30), 800, 125, a, b, col, kk, 40, 28)

# ---------- STEP 3: SEE ----------
SEE_POSE = (2.9, 2.0)
SEE_R = cast(*SEE_POSE, ANGS)

def s_lidar(d, t, dur):
    S.chrome(d, step_title(3, "SEE"), "A spinning laser", "The bump on top is a lidar: a laser distance sensor that spins, measuring hundreds of distances per turn.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    v = View(140, 290, 130)
    draw_room(d, v, k)
    x, y = SEE_POSE
    rev = max(0.0, (T - 1.0) / 3.2)
    a = 2 * math.pi * rev
    q = min(NA, int(NA * rev))
    scan_dots(d, v, x, y, SEE_R, k, upto=q, rad=5)
    if T > 1.0:
        qa = int(NA * (rev % 1)) % NA
        ra = SEE_R[qa]
        S.line(d, [v.p(x, y), v.p(x + math.cos(ANGS[qa]) * ra, y + math.sin(ANGS[qa]) * ra)], LASER, 4, k)
    robot(d, v.p(x, y), 0.19 * v.sc, -math.pi / 2, k, spin=ANGS[int(NA * (rev % 1)) % NA] if T > 1 else None)
    kp = kin(T, 2.0)
    c = (1450, 470)
    S.circle(d, c, 170, BODY, None, k=kp)
    S.circle(d, c, 110, TURRET, None, k=kp, shadow=False)
    ang = a
    wx, wy = c[0] + 90 * math.cos(ang), c[1] + 90 * math.sin(ang)
    S.circle(d, (wx, wy), 22, LASER, None, k=kp, shadow=False)
    S.line(d, [(wx, wy), (wx + 220 * math.cos(ang), wy + 220 * math.sin(ang))], mix(S.BG, LASER, 0.6), 6, kp)
    S.text(d, (c[0], c[1]), "turret", 30, (230, 230, 240), "Bold", "mm", k=kp)
    S.pill(d, (1450, 720), "several turns a second", 28, S.ACCENT, kin(T, 4.4))
    S.pill(d, (1450, 800), "hundreds of distances per turn", 28, LASER, kin(T, 5.6))
    S.pill(d, (1735, 720), "typical", 20, S.LINE, kin(T, 4.4))

def s_tof(d, t, dur):
    S.chrome(d, step_title(3, "SEE"), "Way 1: time of flight", "Send a pulse of light and time the echo. Light covers about 30 cm per nanosecond: 3 m away means 20 ns.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    yb = 470
    S.box(d, (160, yb - 70, 330, yb + 70), TURRET, None, 18, 0, k)
    S.circle(d, (330, yb), 18, LASER, None, k=k, shadow=False)
    S.text(d, (245, yb), "lidar", 32, (230, 230, 240), "Bold", "mm", k=k)
    wx = 1640
    S.box(d, (wx, 300, wx + 60, 640), WALL, None, 8, 0, k)
    S.text(d, (wx + 30, 670), "wall", 30, S.DIM, "Bold", "mm", k=k)
    # dimension
    kd = kin(T, 1.0)
    S.line(d, [(350, 290), (wx - 10, 290)], S.LINE, 3, kd)
    S.line(d, [(350, 275), (350, 305)], S.LINE, 3, kd); S.line(d, [(wx - 10, 275), (wx - 10, 305)], S.LINE, 3, kd)
    S.box(d, ((350 + wx) / 2 - 60, 266, (350 + wx) / 2 + 60, 314), S.BG, None, 10, 0, kd, shadow=False)
    S.text(d, ((350 + wx) / 2, 290), "3 m", 36, S.TXT, "Bold", "mm", k=kd)
    # pulse travelling out and back, looping
    ph = ((T - 1.6) / 3.0) % 1 if T > 1.6 else -1
    if ph >= 0:
        L = wx - 350
        if ph < 0.5:
            px = 350 + L * ph * 2; yl = yb - 20
        else:
            px = wx - L * (ph - 0.5) * 2; yl = yb + 20
        S.box(d, (px - 40, yl - 8, px + 40, yl + 8), LASER, None, 8, 0, k, shadow=False)
        ns = 20 * ph
        S.text(d, (1250, 580), f"t = {ns:4.1f} ns", 44, S.TXT, "Bold", "mm", k=k, mono=True)
    S.text(d, (700, yb - 50), "out", 28, S.DIM, "Bold", "mm", k=kin(T, 1.6))
    S.text(d, (700, yb + 62), "back", 28, S.DIM, "Bold", "mm", k=kin(T, 1.6))
    ke = kin(T, 5.0)
    panel(d, (300, 640, 1620, 860), "", S.DIM, ke)
    S.text(d, (340, 700), "light: about 30 cm per nanosecond", 38, S.TXT, "Bold", "lm", k=ke)
    S.text(d, (340, 790), "3 m there + 3 m back = 6 m", 38, S.TXT, "Bold", "lm", k=kin(T, 6.2))
    S.text(d, (1580, 790), "= 20 ns", 50, S.HILITE, "Bold", "rm", k=kin(T, 7.4))

def s_tri(d, t, dur):
    S.chrome(d, step_title(3, "SEE"), "Way 2: triangulation", "A laser and a tiny camera sit side by side. Where the dot lands on the camera's sensor gives the distance.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    lx, ly = 420, 620
    cx, cy = 600, 620
    sy = 700
    u = 0.5 + 0.5 * math.sin((T - 2.0) * 0.9) if T > 2.0 else 1.0
    oy = 280 + (460 - 280) * u
    S.box(d, (lx - 40, ly - 10, lx + 40, ly + 60), TURRET, None, 10, 0, k)
    S.text(d, (lx, ly + 95), "laser", 30, S.TXT, "Bold", "mm", k=k)
    S.box(d, (cx - 60, cy - 10, cx + 90, sy + 20), TURRET, None, 10, 0, k)
    S.circle(d, (cx, cy), 16, S.ACCENT, None, k=k, shadow=False)
    S.box(d, (cx + 10, sy - 8, cx + 80, sy + 4), (120, 200, 120), None, 3, 0, k, shadow=False)
    S.text(d, (cx + 160, sy + 20), "camera", 30, S.TXT, "Bold", "lm", k=k)
    S.box(d, (lx - 160, oy - 26, lx + 120, oy), WOOD, None, 8, 0, k)
    S.line(d, [(lx, ly - 10), (lx, oy)], LASER, 5, k)
    dot(d, (lx, oy), 12, LASER, k)
    spx = cx + (cx - lx) * (sy - cy) / (cy - oy)
    S.line(d, [(lx, oy), (cx, cy), (spx, sy - 2)], mix(S.BG, LASER, 0.5), 3, k)
    dot(d, (spx, sy - 2), 8, LASER, k)
    S.text(d, (lx - 20, oy - 50), "object", 30, S.DIM, "Bold", "mm", k=k)
    # baseline
    kb = kin(T, 1.2)
    S.line(d, [(lx, ly + 130), (cx, ly + 130)], S.HILITE, 4, kb)
    S.pill(d, ((lx + cx) / 2 + 160, ly + 130), "a few cm apart", 22, S.HILITE, kb)
    items = [("Near object", "dot lands at one end", S.BAD), ("Far object", "dot lands nearer the other", S.BLUE),
             ("Geometry", "spot position gives distance", OK)]
    for q, (a, b, col) in enumerate(items):
        st = 3.0 + q * 1.4
        kk = kin(T, st)
        if kk <= 0.01: continue
        card(d, 1000, 280 + q * 170 + drop(T, st, 30), 800, 140, a, b, col, kk, 42, 30)

def s_scan(d, t, dur):
    S.chrome(d, step_title(3, "SEE"), "One full turn: a scan", "A ring of dots, each a distance at an angle. A table shows up as just four legs. No colours, no objects.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    v1, v2 = View(130, 320, 125), View(1040, 320, 125)
    x, y = SEE_POSE
    panel(d, (100, 250, 920, 860), "WHAT IT SEES", LASER, k, 28)
    S.box(d, v1.r((0, 0), (6, 4)), mix(S.PANEL, UNK, 0.25), None, 8, 0, k, shadow=False)
    q = int(NA * prog(T, 0.8, 4.0))
    scan_dots(d, v1, x, y, SEE_R, k, upto=q, rad=5)
    robot(d, v1.p(x, y), 0.19 * v1.sc, -math.pi / 2, k)
    k2 = kin(T, 4.4)
    panel(d, (1010, 250, 1830, 860), "WHAT'S REALLY THERE", S.DIM, k2, 28)
    draw_room(d, v2, k2)
    robot(d, v2.p(x, y), 0.19 * v2.sc, -math.pi / 2, k2)
    kl = kin(T, 6.0)
    lp = v1.p(1.8, 2.85)
    S.pill(d, (lp[0], lp[1] + 120), "table: just 4 legs", 24, S.HILITE, kl)
    rp = v1.p(4.8, 3.0)
    S.pill(d, (rp[0], rp[1] + 20), "hidden behind the wall", 24, S.LINE, kin(T, 7.4))

# ---------- STEP 4: MAP ----------
def s_grid(d, t, dur):
    S.chrome(d, step_title(4, "MAP"), "An occupancy grid", "The floor becomes a grid of small squares. Each one is unknown, free, or occupied.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    v = View(150, 290, 130)
    u = prog(T, 2.0, 9.5) * 0.45
    (x, y, h), i = pose_at(u)
    L = GRIDS[i] if T > 2.0 else np.zeros(GH * GW)
    draw_grid(d, v, L, k, lines=True)
    if T > 2.0:
        rays(d, v, x, y, SCANS[i], k, every=8)
        robot(d, v.p(x, y), 0.19 * v.sc, h, k)
    leg = [("unknown", UNK, "not seen yet"), ("free", FREE, "open floor"), ("occupied", OCC, "something solid")]
    for q, (a, col, b) in enumerate(leg):
        st = 1.0 + q * 0.8
        kk = kin(T, st)
        y0 = 320 + q * 150 + drop(T, st, 30)
        S.box(d, (1100, y0, 1210, y0 + 110), col, mix(UNK, WALL, 0.3), 10, 3, kk)
        S.text(d, (1250, y0 + 38), a, 44, S.TXT, "Bold", "lm", k=kk)
        S.text(d, (1250, y0 + 82), b, 30, S.DIM, "SemiBold", "lm", k=kk)
    S.pill(d, (1400, 800), "each square: a few cm", 28, S.LINE, kin(T, 4.0))

def _ray_cells():
    x0, y0 = 1.5, 6.5
    x1, y1 = 21.5, 2.5
    cells = []
    for s in np.linspace(0, 1, 400):
        c = (int(x0 + (x1 - x0) * s), int(y0 + (y1 - y0) * s))
        if c not in cells: cells.append(c)
    return cells
RAY_FANS = []
for _ty in (2.5, 5.5, 8.5, 0.5):
    _x0, _y0, _x1 = 1.5, 6.5, 21.5
    _cs = []
    for _s in np.linspace(0, 1, 400):
        _c = (int(_x0 + (_x1 - _x0) * _s), int(_y0 + (_ty - _y0) * _s))
        if _c not in _cs: _cs.append(_c)
    RAY_FANS.append((_ty, _cs))

def s_ray(d, t, dur):
    S.chrome(d, step_title(4, "MAP"), "One reading, a line of squares", "Squares the beam passed through must be empty. The square where it hit is probably occupied.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    cs, gx0, gy0, nx, ny = 56, 150, 270, 24, 10
    state = {}
    for fi, (ty, cells) in enumerate(RAY_FANS):
        st = 1.2 if fi == 0 else 6.0 + (fi - 1) * 1.2
        u = prog(T, st, st + (2.4 if fi == 0 else 0.8))
        n = int(len(cells) * u)
        for c in cells[:n - 1]:
            state[c] = state.get(c, 0) or -1
        if u >= 1:
            state[cells[-1]] = 1
    for i in range(ny):
        for j in range(nx):
            col = UNK
            s_ = state.get((j, i), 0)
            if s_ == -1: col = FREE
            if s_ == 1: col = OCC
            if j >= 22: col = mix(UNK, WALL, 0.12) if s_ == 0 else col
            S.box(d, (gx0 + j * cs + 2, gy0 + i * cs + 2, gx0 + (j + 1) * cs - 2, gy0 + (i + 1) * cs - 2), col, None, 6, 0, k, shadow=False)
    S.line(d, [(gx0 + 22 * cs, gy0 - 6), (gx0 + 22 * cs, gy0 + ny * cs + 6)], WALL, 10, k)
    S.text(d, (gx0 + 22 * cs + 30, gy0 + ny * cs + 30), "wall", 30, S.DIM, "Bold", "mm", k=k)
    for fi, (ty, cells) in enumerate(RAY_FANS):
        st = 1.2 if fi == 0 else 6.0 + (fi - 1) * 1.2
        u = prog(T, st, st + (2.4 if fi == 0 else 0.8))
        if u <= 0: continue
        a = (gx0 + 1.5 * cs, gy0 + 6.5 * cs)
        b = (gx0 + 22 * cs, gy0 + ty * cs)
        S.line(d, [a, (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u)], LASER, 4, k if fi == 0 else k * 0.8)
    robot(d, (gx0 + 1.5 * cs, gy0 + 6.5 * cs), 40, 0, k)
    kl = kin(T, 4.0)
    S.box(d, (1260, 112, 1300, 152), FREE, mix(UNK, WALL, 0.3), 6, 3, kl)
    S.text(d, (1315, 132), "passed through: free", 30, S.TXT, "Bold", "lm", k=kl)
    S.box(d, (1260, 172, 1300, 212), OCC, None, 6, 0, kin(T, 4.6))
    S.text(d, (1315, 192), "hit: occupied", 30, S.TXT, "Bold", "lm", k=kin(T, 4.6))

def s_evid(d, t, dur):
    S.chrome(d, step_title(4, "MAP"), "Keep score, don't trust one reading", "Hits nudge a square towards occupied, pass-throughs towards free. Walls become certain; people fade.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    # two score meters
    wall_ev = [(1.2 + 0.9 * q, +0.9) for q in range(8)]
    pers_ev = [(1.6, +0.9), (2.5, +0.9)] + [(3.6 + 0.7 * q, -0.4) for q in range(10)]
    for m, (name, ev, x) in enumerate((("wall square", wall_ev, 330), ("where a person walked", pers_ev, 760))):
        kk = kin(T, 0.4 + m * 0.4)
        L = 0.0; last = None
        for te, dv in ev:
            if T >= te: L = max(-2.0, min(3.5, L + dv)); last = (te, dv)
        y0, y1 = 300, 780
        yv = lambda v_: y1 - (v_ + 2.0) / 5.5 * (y1 - y0)
        S.box(d, (x - 50, y0, x + 50, y1), UNK, None, 18, 0, kk)
        S.box(d, (x - 50, y0, x + 50, yv(0.5)), mix(UNK, OCC, 0.25), None, 18, 0, kk, shadow=False)
        S.box(d, (x - 50, yv(-0.4), x + 50, y1), mix(UNK, FREE, 0.8), None, 18, 0, kk, shadow=False)
        yy = yv(L)
        S.box(d, (x - 74, yy - 9, x + 74, yy + 9), OCC if L > 0.5 else (S.ACCENT if L < -0.4 else S.HILITE), None, 9, 0, kk, shadow=False)
        S.text(d, (x, y0 - 28), "occupied", 26, S.DIM, "Bold", "mm", k=kk)
        S.text(d, (x, y1 + 28), "free", 26, S.DIM, "Bold", "mm", k=kk)
        S.text(d, (x, 860), name, 30, S.TXT, "Bold", "mm", k=kk)
        if last and T - last[0] < 0.7:
            kp = 1 - (T - last[0]) / 0.7
            S.text(d, (x + 110, yy), "+ hit" if last[1] > 0 else "- miss", 30, OCC if last[1] > 0 else S.ACCENT, "Bold", "lm", k=kk * kp)
    # mini map: a person walks through and fades
    kmap = kin(T, 1.0)
    cs, mx0, my0 = 70, 1060, 300
    for i in range(7):
        for j in range(10):
            col = UNK if j == 0 else FREE
            if j == 9: col = mix(UNK, OCC, clamp(0.3 + 0.1 * T))
            S.box(d, (mx0 + j * cs + 2, my0 + i * cs + 2, mx0 + (j + 1) * cs - 2, my0 + (i + 1) * cs - 2), col, None, 6, 0, kmap, shadow=False)
    for i in range(7):
        tp = 1.4 + i * 0.35
        if T > tp:
            f = clamp(1 - (T - tp - 1.2) / 3.0)
            j = 4
            S.box(d, (mx0 + j * cs + 2, my0 + i * cs + 2, mx0 + (j + 1) * cs - 2, my0 + (i + 1) * cs - 2), mix(FREE, OCC, 0.8 * f), None, 6, 0, kmap, shadow=False)
    pu = prog(T, 1.2, 4.0)
    if 0 < pu < 1:
        py = my0 + 7 * cs * pu
        S.circle(d, (mx0 + 4.5 * cs, py), 26, S.EXTRA, None, k=kmap)
    S.text(d, (mx0 + 5 * cs, my0 + 7 * cs + 40), "the person fades; the wall stays", 30, S.DIM, "Bold", "mm", k=kin(T, 5.0))

# ---------- STEP 5: LOCATE ----------
def s_chicken(d, t, dur):
    S.chrome(d, step_title(5, "LOCATE"), "Chicken and egg", "To build the map, you need your position. To know your position, you need the map. SLAM does both at once.", t, dur)
    T = tl(t, dur)
    ka, kb = kin(T, 0.4), kin(T, 2.2)
    S.box(d, (200, 290, 860, 680), S.PANEL, None, 30, 0, ka)
    S.text(d, (530, 350), "To build the map...", 42, S.TXT, "Bold", "mm", k=ka)
    draw_grid(d, View(340, 400, 50), GRIDS[-1], ka)
    S.text(d, (530, 640), "...you need your position", 36, S.HILITE, "Bold", "mm", k=kin(T, 1.2))
    S.box(d, (1060, 290, 1720, 680), S.PANEL, None, 30, 0, kb)
    S.text(d, (1390, 350), "To know your position...", 42, S.TXT, "Bold", "mm", k=kb)
    robot(d, (1390, 490), 70, -math.pi / 2, kb)
    S.text(d, (1390, 640), "...you need the map", 36, S.HILITE, "Bold", "mm", k=kin(T, 3.0))
    top = [(880 + 160 * s, 400 - 60 * math.sin(math.pi * s)) for s in np.linspace(0, 1, 20)]
    bot = [(1040 - 160 * s, 580 + 60 * math.sin(math.pi * s)) for s in np.linspace(0, 1, 20)]
    arrow_path(d, top, S.ACCENT, 8, kin(T, 3.6))
    arrow_path(d, bot, S.ACCENT, 8, kin(T, 4.2))
    kS = kin(T, 5.6)
    S.box(d, (360, 730, 1560, 840), OK, None, 40, 0, kS)
    S.text(d, (960, 785), "SLAM: Simultaneous Localisation And Mapping", 42, S.ON_ACCENT, "Bold", "mm", k=kS)

MATCH_POSE = (2.0, 2.05, 0.0)
MATCH_R = cast(MATCH_POSE[0], MATCH_POSE[1], ANGS)
MATCH_OFF = (0.38, -0.28, 0.16)

def s_match(d, t, dur):
    S.chrome(d, step_title(5, "LOCATE"), "Scan matching", "Odometry guesses. The new scan is shifted and rotated until it lines up with the map. That shift is the fix.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    v = View(140, 290, 130)
    draw_grid(d, v, GRIDS[-1], k)
    a = 1 - prog(T, 3.6, 8.0)
    x0, y0, h0 = MATCH_POSE
    px, py, ph = x0 + MATCH_OFF[0] * a, y0 + MATCH_OFF[1] * a, MATCH_OFF[2] * a
    ks = kin(T, 1.2)
    for q in range(0, NA, 2):
        r = MATCH_R[q]
        if r > 7.99: continue
        rx, ry = math.cos(ANGS[q]) * r, math.sin(ANGS[q]) * r
        wx = px + rx * math.cos(ph) - ry * math.sin(ph)
        wy = py + rx * math.sin(ph) + ry * math.cos(ph)
        dot(d, v.p(wx, wy), 5, LASER, ks)
    robot(d, v.p(px, py), 0.19 * v.sc, -math.pi / 2 + ph, k, body=mix(BODY, EST, 0.5 * a))
    steps = [("1", "Odometry: a first guess", EST), ("2", "Shift and rotate the scan", S.ACCENT), ("3", "Best fit = the correction", OK)]
    for q, (n, s, col) in enumerate(steps):
        st = 1.0 + q * 2.2
        kk = kin(T, st)
        y = 300 + q * 110
        S.circle(d, (1050, y), 30, col, None, k=kk, shadow=False)
        S.text(d, (1050, y), n, 32, S.ON_ACCENT, "Bold", "mm", k=kk)
        S.text(d, (1100, y), s, 38, S.TXT, "Bold", "lm", k=kk)
    kf = kin(T, 3.0)
    panel(d, (1020, 640, 1800, 840), "HOW WELL IT FITS", S.DIM, kf, 26)
    fit = 0.25 + 0.75 * (1 - a)
    S.box(d, (1060, 720, 1760, 780), UNK, None, 16, 0, kf, shadow=False)
    S.box(d, (1060, 720, 1060 + 700 * fit, 780), OK if a < 0.1 else S.HILITE, None, 16, 0, kf, shadow=False)

def _loop():
    tp = [(0.9, 1.6), (3.0, 1.6), (3.1, 3.4), (0.8, 3.5), (0.85, 1.75)]
    pts = []
    for (x0, y0), (x1, y1) in zip(tp[:-1], tp[1:]):
        L = math.hypot(x1 - x0, y1 - y0); n = int(L / 0.05)
        for i in range(n): pts.append((x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n))
    pts.append(tp[-1])
    est = [pts[0]]; bias = 0.0
    for (x0, y0), (x1, y1) in zip(pts[:-1], pts[1:]):
        h = math.atan2(y1 - y0, x1 - x0) + bias
        L = math.hypot(x1 - x0, y1 - y0) * 1.04
        est.append((est[-1][0] + L * math.cos(h), est[-1][1] + L * math.sin(h)))
        bias += 0.0018
    n = len(est) - 1
    ex, ey = est[-1][0] - pts[-1][0], est[-1][1] - pts[-1][1]
    fixed = [(p[0] - ex * i / n, p[1] - ey * i / n) for i, p in enumerate(est)]
    return pts, est, fixed
LOOP_T, LOOP_E, LOOP_F = _loop()

def s_loop(d, t, dur):
    S.chrome(d, step_title(5, "LOCATE"), "Loop closure", "When a new scan matches a place seen before, the robot learns its drift and corrects the whole path.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    v = View(140, 290, 140)
    draw_room(d, v, k, furniture=False, wall_k=0.5)
    S.box(d, v.r((3.6, 0), (6, 4)), S.BG, None, 0, 0, k, shadow=False)
    u = prog(T, 0.6, 5.5)
    fx = prog(T, 6.8, 9.6)
    n = max(2, int(len(LOOP_E) * u))
    pts = [v.p(e[0] + (f[0] - e[0]) * fx, e[1] + (f[1] - e[1]) * fx) for e, f in zip(LOOP_E[:n], LOOP_F[:n])]
    S.line(d, pts, mix(EST, OK, fx), 7, k)
    st = v.p(*LOOP_T[0])
    S.circle(d, st, 20, None, OK, 5, k=k)
    S.text(d, (st[0], st[1] - 44), "start", 28, S.TXT, "Bold", "mm", k=k)
    h = math.atan2(pts[-1][1] - pts[-2][1], pts[-1][0] - pts[-2][0])
    robot(d, pts[-1], 24, h, k)
    if T > 5.6:
        stamp(d, (st[0] + 150, st[1] + 140), "I've been here!", OK, 36, 5, kin(T, 5.6), popk(T, 5.6))
    items = [("Drift creeps in", "over a long run", EST), ("A familiar place", "new scan matches old map", OK),
             ("Spread the fix back", "along the whole path", S.ACCENT)]
    for q, (a, b, col) in enumerate(items):
        stt = 1.5 + q * 2.4
        kk = kin(T, stt)
        if kk <= 0.01: continue
        card(d, 1000, 290 + q * 170 + drop(T, stt, 30), 800, 140, a, b, col, kk, 42, 30)

def _particles():
    rng = np.random.default_rng(12)
    out = []
    Lf = GRIDS[-1].reshape(GH, GW)
    while len(out) < 140:
        x, y = rng.uniform(0.2, 5.8), rng.uniform(0.2, 3.8)
        i, j = int((y - GY0) / CELL), int((x - GX0) / CELL)
        if Lf[i, j] < -0.5: out.append((x, y, rng.uniform(0, 2 * math.pi), rng.random()))
    return out
PARTS = _particles()
KID_TO = (4.95, 2.85)

def s_kidnap(d, t, dur):
    S.chrome(d, step_title(5, "LOCATE"), "Picked up and moved?", "Wheel counts are useless now. It tries many possible positions and keeps the one where its scan fits best.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    v = View(140, 290, 130)
    draw_grid(d, v, GRIDS[-1], k)
    lift = prog(T, 0.8, 2.6)
    a, b = v.p(1.9, 2.0), v.p(*KID_TO)
    if lift < 1:
        p = (a[0] + (b[0] - a[0]) * lift, a[1] + (b[1] - a[1]) * lift - 120 * math.sin(math.pi * lift))
        robot(d, p, 0.19 * v.sc * (1 + 0.3 * math.sin(math.pi * lift)), -math.pi / 2, k)
        if lift > 0: dashed(d, a, p, S.LINE, 3, k)
    else:
        sp = prog(T, 3.0, 9.0)
        kk = kin(T, 3.0)
        for x, y, h, w_ in PARTS:
            fade = 1 - clamp((sp - w_ * 0.8) * 4) if w_ > 0.12 else 1.0
            px = x + (KID_TO[0] - x) * ease(sp) * (1 if w_ <= 0.12 else 0.3)
            py = y + (KID_TO[1] - y) * ease(sp) * (1 if w_ <= 0.12 else 0.3)
            if fade * kk <= 0.02: continue
            c = v.p(px, py)
            dot(d, c, 6, S.EXTRA, kk * fade)
            S.line(d, [c, (c[0] + 14 * math.cos(h), c[1] + 14 * math.sin(h))], S.EXTRA, 3, kk * fade)
        robot(d, b, 0.19 * v.sc, -math.pi / 2, k)
        if sp > 0.9:
            S.circle(d, b, 50, None, OK, 6, k=kin(T, 8.4))
    steps = [("1", "Odometry: lost", BAD), ("2", "Try many positions", S.EXTRA), ("3", "Keep the best fit", OK)]
    for q, (n, s, col) in enumerate(steps):
        st = 1.0 + q * 2.6
        kk = kin(T, st)
        y = 330 + q * 130
        S.circle(d, (1060, y), 32, col, None, k=kk, shadow=False)
        S.text(d, (1060, y), n, 34, S.ON_ACCENT, "Bold", "mm", k=kk)
        S.text(d, (1115, y), s, 42, S.TXT, "Bold", "lm", k=kk)

def s_camera(d, t, dur):
    S.chrome(d, step_title(5, "LOCATE"), "No lidar? Use a camera", "Some robots watch the ceiling instead, tracking corners, lights and door frames as they move.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    yf, yc, xl, xr = 820, 300, 140, 1000
    S.box(d, (xl, yc, xr, yf), FREE, None, 10, 0, k)
    S.line(d, [(xl, yc), (xl, yf), (xr, yf), (xr, yc), (xl, yc)], WALL, 8, k)
    S.box(d, (760, 470, 860, yf), mix(FREE, WOOD, 0.3), WOOD, 4, 6, k, shadow=False)
    S.box(d, (470, yc, 610, yc + 24), BUMPER, None, 6, 0, k, shadow=False)
    feats = [(xl, yc), (xr, yc), (470, yc + 24), (610, yc + 24), (760, 470), (860, 470)]
    u = prog(T, 1.0, 9.0)
    rx = 330 + 300 * u
    robot_side(d, rx, yf, 260, k)
    cam = (rx + 40, yf - 100)
    poly(d, [cam, (cam[0] - 220, yc + 30), (cam[0] + 300, yc + 30)], mix(FREE, S.ACCENT, 0.22), k, shadow=False)
    dot(d, cam, 10, S.ACCENT, k)
    kf = kin(T, 2.0)
    for fx, fy in feats: S.circle(d, (fx, fy), 14, None, S.HILITE, 5, k=kf)
    kp = kin(T, 2.6)
    panel(d, (1080, 270, 1800, 860), "WHAT THE CAMERA SEES", S.ACCENT, kp, 26)
    S.box(d, (1120, 330, 1760, 800), (60, 62, 80), None, 14, 0, kp, shadow=False)
    for fx, fy in feats:
        for lag in (0.0, 0.08, 0.16, 0.24):
            uu = max(0.0, u - lag)
            rxx = 330 + 300 * uu + 40
            dx, dy = fx - rxx, (yf - 100) - fy
            ix = 1440 + 330 * dx / max(dy, 60)
            iy = 565 - 120 * (dy - 300) / 300
            if 1130 < ix < 1750:
                dot(d, (ix, iy), 9 if lag == 0 else 5, S.HILITE, kp * (1 if lag == 0 else 0.35))
    S.text(d, (1440, 828), "features slide as it moves", 26, S.DIM, "Bold", "mm", k=kin(T, 4.0))

# ---------- STEP 6: PLAN ----------
def phone_frame(d, c, h, k):
    w = h * 0.5
    S.box(d, (c[0] - w / 2, c[1] - h / 2, c[0] + w / 2, c[1] + h / 2), DARK, None, int(w * 0.14), 0, k)
    S.box(d, (c[0] - w * 0.44, c[1] - h * 0.44, c[0] + w * 0.44, c[1] + h * 0.44), S.PANEL, None, int(w * 0.08), 0, k, shadow=False)

def s_rooms(d, t, dur):
    S.chrome(d, step_title(6, "PLAN"), "Split into rooms", "Narrow gaps like doorways split the map into rooms, so you can send the robot to clean just one.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    v = View(140, 290, 130)
    rs = prog(T, 3.0, 4.5)
    draw_grid(d, v, GRIDS[-1], k, room_split=rs)
    kd = kin(T, 1.4)
    dashed(d, v.p(3.6, 1.5), v.p(3.6, 2.4), BAD, 6, kd, dash=12)
    S.pill(d, (v.p(3.6, 1.95)[0], v.p(0, 4.0)[1] + 50), "doorway: a narrow gap", 26, BAD, kd)
    S.text(d, v.p(1.8, 1.6), "Room 1", 40, S.TXT, "Bold", "mm", k=kin(T, 4.0))
    S.text(d, v.p(4.8, 2.9), "Room 2", 40, S.TXT, "Bold", "mm", k=kin(T, 4.0))
    kp = kin(T, 5.0)
    c = (1450, 560)
    phone_frame(d, c, 560, kp)
    S.box(d, (1330, 380, 1430, 540), ROOM_A, None, 10, 0, kp, shadow=False)
    S.box(d, (1440, 380, 1570, 540), ROOM_B, None, 10, 0, kp, shadow=False)
    S.text(d, (1380, 460), "1", 40, S.TXT, "Bold", "mm", k=kp)
    S.text(d, (1505, 460), "2", 40, S.TXT, "Bold", "mm", k=kp)
    kb = kin(T, 6.5)
    S.box(d, (1340, 640, 1560, 710), S.HILITE, None, 30, 0, kb, shadow=False)
    S.text(d, (1450, 675), "Clean room 2", 28, S.ON_ACCENT, "Bold", "mm", k=kb)
    S.pill(d, (1450, 880 - 40), "app view (illustration)", 20, S.LINE, kp)

def _lanes():
    m = 0.22
    edge = [(m, 1.2), (m, 4 - m), (3.6 - m, 4 - m), (3.6 - m, m), (2.6, m), (2.6, 1.2), (m, 1.2)]
    lanes = []
    ys = np.arange(1.5, 4 - m + 1e-6, 0.3)
    for q, yy in enumerate(ys):
        a, b = (0.5, yy), (3.6 - 0.5, yy)
        lanes += [a, b] if q % 2 == 0 else [b, a]
    return edge, lanes
EDGE, LANES = _lanes()

def s_lanes(d, t, dur):
    S.chrome(d, step_title(6, "PLAN"), "Edges, then lanes", "Edges first, then neat, slightly overlapping back-and-forth lanes. The map records what's been cleaned.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    v = View(160, 262, 150)
    S.box(d, v.r((0, 0), (3.6, 4)), FREE, None, 6, 0, k)
    sw = int(0.34 * v.sc)
    ue = prog(T, 0.8, 4.0); ul = prog(T, 4.2, 10.4)
    swc = mix(FREE, PATH_C, 0.3)
    ge = grow([v.p(*p) for p in EDGE], ue)
    if len(ge) > 1: S.line(d, ge, swc, sw, k)
    gl = grow([v.p(*p) for p in LANES], ul)
    if len(gl) > 1 and ul > 0: S.line(d, gl, swc, sw, k)
    S.box(d, v.r(SOFA_R[:2], SOFA_R[2:]), SOFA, None, 14, 0, k, shadow=False)
    for lx, ly in LEGS: dot(d, v.p(lx, ly), 8, WOOD, k)
    for x0, y0, x1, y1 in [(0, 0, 3.6, 0), (0, 0, 0, 4), (0, 4, 3.6, 4), (3.6, 0, 3.6, 1.5), (3.6, 2.4, 3.6, 4)]:
        S.line(d, [v.p(x0, y0), v.p(x1, y1)], WALL, 8, k)
    cur = gl if ul > 0 else ge
    if len(cur) > 1:
        robot(d, cur[-1], 0.17 * v.sc, math.atan2(cur[-1][1] - cur[-2][1], cur[-1][0] - cur[-2][0]), k)
    items = [("Edges first", "along walls and furniture", S.ACCENT), ("Then lanes", "back and forth, slightly overlapping", S.HILITE),
             ("Nothing missed", "the map shows what's been cleaned", OK)]
    for q, (a, b, col) in enumerate(items):
        st = 1.0 + q * 3.0
        kk = kin(T, st)
        if kk <= 0.01: continue
        card(d, 900, 290 + q * 175 + drop(T, st, 30), 900, 145, a, b, col, kk, 44, 30)

def s_blind(d, t, dur):
    S.chrome(d, step_title(6, "PLAN"), "Lidar's blind spots", "It sees one thin slice. Low clutter hides below it, glass lets light through, mirrors bounce it away.", t, dur)
    T = tl(t, dur)
    # panel A: too low
    ka = kin(T, 0.3)
    panel(d, (100, 250, 680, 740), "TOO LOW", S.HILITE, ka, 28)
    yf = 640
    S.line(d, [(130, yf), (650, yf)], WALL, 5, ka)
    by = robot_side(d, 280, yf, 230, ka)
    S.line(d, [(370, by), (650, by)], mix(S.PANEL, LASER, 0.6), 5, ka)
    S.text(d, (560, by - 26), "laser slice", 24, LASER, "Bold", "mm", k=ka)
    cab = [(470 + 8 * q, yf - 10 - 8 * math.sin(q * 0.7)) for q in range(22)]
    S.line(d, cab, (60, 60, 70), 9, kin(T, 1.2))
    S.text(d, (470, yf + 50), "cable: below its view", 28, S.TXT, "Bold", "mm", k=kin(T, 1.6))
    # panel B: glass
    kb = kin(T, 3.2)
    panel(d, (720, 250, 1300, 740), "GLASS", S.ACCENT, kb, 28)
    rc = (820, 520)
    robot(d, rc, 44, 0, kb)
    S.box(d, (1050, 320, 1070, 700), mix(S.PANEL, S.ACCENT, 0.35), None, 4, 0, kb, shadow=False)
    S.line(d, [(1250, 320), (1250, 700)], WALL, 8, kb)
    S.line(d, [(860, 520), (1246, 520)], LASER, 4, kb)
    dot(d, (1246, 520), 9, LASER, kb)
    S.text(d, (1010, 660), "passes straight through", 26, S.TXT, "Bold", "mm", k=kin(T, 4.2))
    # panel C: mirror
    kc = kin(T, 5.6)
    panel(d, (1340, 250, 1820, 740), "MIRROR", S.EXTRA, kc, 28)
    rc = (1420, 560)
    robot(d, rc, 44, 0, kc)
    S.line(d, [(1600, 620), (1720, 500)], mix(S.PANEL, S.EXTRA, 0.8), 10, kc)
    S.line(d, [(1462, 560), (1660, 560), (1660, 330)], LASER, 4, kc)
    dot(d, (1660, 330), 9, LASER, kc)
    dashed(d, (1660, 560), (1790, 560), LASER, 3, kin(T, 6.6))
    S.circle(d, (1790, 560), 10, None, LASER, 3, k=kin(T, 6.6))
    S.text(d, (1580, 680), "a phantom wall", 26, S.TXT, "Bold", "mm", k=kin(T, 6.6))
    kf = kin(T, 7.8)
    S.box(d, (330, 780, 1590, 850), OK, None, 35, 0, kf)
    S.text(d, (960, 815), "Fix: front sensors, and on some robots a camera to spot clutter", 32, S.ON_ACCENT, "Bold", "mm", k=kf)

DOCK_PATH = [(5.2, 2.85), (4.05, 2.75), (4.05, 2.0), (3.2, 1.95), (0.45, 2.0)]

def s_dock(d, t, dur):
    S.chrome(d, step_title(6, "PLAN"), "The way home", "The map gives a path back to the dock. For the final approach, many docks send out infrared signals.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    v = View(140, 290, 130)
    draw_grid(d, v, GRIDS[-1], k)
    dk = v.p(0.12, 2.0)
    S.box(d, (dk[0] - 14, dk[1] - 50, dk[0] + 22, dk[1] + 50), S.ACCENT, None, 8, 0, k)
    kir = kin(T, 7.0)
    if kir > 0.01:
        for q, col in enumerate((mix(S.BG, S.BAD, 0.35), mix(S.BG, S.BLUE, 0.35))):
            sgn = -1 if q == 0 else 1
            poly(d, [(dk[0] + 22, dk[1]), (dk[0] + 260, dk[1] + sgn * 10), (dk[0] + 260, dk[1] + sgn * 110)], col, kir, shadow=False)
    pts = [v.p(*p) for p in DOCK_PATH]
    kp = kin(T, 2.2)
    for a, b in zip(grow(pts, prog(T, 2.2, 3.6))[:-1], grow(pts, prog(T, 2.2, 3.6))[1:]):
        dashed(d, a, b, S.HILITE, 5, kp, dash=14)
    u = prog(T, 4.0, 9.6)
    g = grow(pts, u)
    pos = g[-1]
    h = math.atan2(g[-1][1] - g[-2][1], g[-1][0] - g[-2][0]) if len(g) > 1 else math.pi
    robot(d, pos, 0.19 * v.sc, h, k)
    lvl = 0.18 if u < 1 else 0.18 + 0.8 * prog(T, 9.8, 11.5)
    kc = kin(T, 0.8)
    panel(d, (1040, 270, 1800, 450), "BATTERY", S.DIM, kc, 26)
    battery(d, (1250, 370), 200, lvl, kc)
    S.text(d, (1400, 370), "low: head home" if u < 1 else "charging", 36, BAD if u < 1 else OK, "Bold", "lm", k=kc)
    items = [("Plan a path", "around obstacles, on the map", S.HILITE), ("Infrared guide", "for the final approach", S.BAD)]
    for q, (a, b, col) in enumerate(items):
        st = 2.6 + q * 4.0
        kk = kin(T, st)
        if kk <= 0.01: continue
        card(d, 1040, 490 + q * 170 + drop(T, st, 30), 760, 140, a, b, col, kk, 42, 30)

def s_recap(d, t, dur):
    S.chrome(d, "RECAP", "How a robot vacuum maps your home", "Feel. Count. See. Map. Locate. Plan.", t, dur)
    T = tl(t, dur)
    cards = [("1", "Feel", "bumpers and cliff sensors", S.HILITE), ("2", "Count", "wheel encoders: odometry", S.BLUE),
             ("3", "See", "lidar: distances all around", LASER), ("4", "Map", "an occupancy grid", WALL),
             ("5", "Locate", "scan matching, loop closure", OK), ("6", "Plan", "rooms, lanes, the way home", S.EXTRA)]
    for q, (n, a, b, c) in enumerate(cards):
        st = 0.4 + q * 1.1
        k = kin(T, st)
        if k <= 0.01: continue
        col, row = q % 3, q // 3
        x, y = 150 + col * 550, 270 + row * 270 + drop(T, st, 50)
        S.box(d, (x, y, x + 510, y + 230), S.PANEL, None, 24, 0, k)
        S.circle(d, (x + 70, y + 70), 40 * max(0.01, popk(T, st + 0.1)), c, None, k=k)
        S.text(d, (x + 70, y + 70), n, 38, S.ON_ACCENT, "Bold", "mm", k=k)
        S.text(d, (x + 125, y + 70), a, 42, S.TXT, "Bold", "lm", k=k)
        S.text(d, (x + 40, y + 165), b, 30, S.DIM, "SemiBold", "lm", k=k)

def s_end(d, t, dur):
    T = tl(t, dur)
    k = kin(T, 0.3, 0.6)
    S.pill(d, (W // 2, 230 + drop(T, 0.3, 30)), "NEXT EPISODE", 30, S.ACCENT, k)
    S.text(d, (W // 2, 320), "How does an electric car's motor drive the wheels", 54, S.TXT, "Bold", "mm", k=kin(T, 0.8, 0.6))
    S.text(d, (W // 2, 390), "and charge the battery when you brake?", 54, S.TXT, "Bold", "mm", k=kin(T, 0.8, 0.6))
    ke = kin(T, 1.8)
    car_icon(d, (960, 640), 420, ke)
    ph = (t * 0.8) % 1
    S.arrow(d, (620, 560), (760, 560), S.HILITE, 8, kin(T, 2.6))
    S.arrow(d, (1300, 560), (1160, 560), OK, 8, kin(T, 3.2))
    S.text(d, (520, 560), "drive", 36, S.HILITE, "Bold", "mm", k=kin(T, 2.6))
    S.text(d, (1400, 560), "brake", 36, OK, "Bold", "mm", k=kin(T, 3.2))
    S.text(d, (W // 2, 900), "Subscribe so you don't miss it", 40, S.TXT, "SemiBold", "mm", k=kin(T, 3.6))

SCENES = [("01_hook", s_hook, 12), ("02_route", s_route, 12),
          ("03_random", s_random, 12), ("04_bumper", s_bumper, 12), ("05_cliff", s_cliff, 12),
          ("06_encoder", s_encoder, 12), ("07_turn", s_turn, 12), ("08_drift", s_drift, 12),
          ("09_lidar", s_lidar, 12), ("10_tof", s_tof, 12), ("11_tri", s_tri, 12), ("12_scan", s_scan, 12),
          ("13_grid", s_grid, 12), ("14_ray", s_ray, 12), ("15_evid", s_evid, 12),
          ("16_chicken", s_chicken, 12), ("17_match", s_match, 12), ("18_loop", s_loop, 12), ("19_kidnap", s_kidnap, 12),
          ("20_camera", s_camera, 12),
          ("21_rooms", s_rooms, 12), ("22_lanes", s_lanes, 12), ("23_blind", s_blind, 12), ("24_dock", s_dock, 12),
          ("25_recap", s_recap, 12), ("26_end", s_end, 8)]

NARRATION = {
 "01_hook": "Put a robot vacuum in a home it has never seen. The earliest ones just bumped around at random. But many newer ones come back from their very first run with a floor plan of your home, and they know where they are on it. So how does a little disc on wheels pull that off? Let's find out.",
 "02_route": "Here's the plan. First, how a robot feels its way around. Then, how it counts its own wheel turns. Next, how a spinning laser lets it see. Then we'll build a map, square by square, work out how the robot locates itself on that map, and finally, how it plans its cleaning.",
 "03_random": "Step one: feel. The earliest robot vacuums had no map at all. They drove until they hit something, turned a random amount, and set off again, with a few extra moves like spirals and wall following. Given enough time, they covered most of the floor. Just not very efficiently.",
 "04_bumper": "Even mapping robots still rely on touch. The front bumper is a curved shell on springs. When it's pushed in, it presses a switch, or blocks a tiny beam of light. With a sensor on each side, the robot can tell whether it hit something on its left, or on its right, and turn away.",
 "05_cliff": "Underneath, cliff sensors stop it from falling down the stairs. Each one shines infrared light at the floor, and measures how much bounces back. Over a drop, the reflection suddenly fades, so the robot stops and reverses. Very dark rugs can fool them, because they reflect so little light.",
 "06_encoder": "Step two: count. Each drive wheel has an encoder, often a slotted disc that chops a beam of light as the wheel turns. Count the pulses, and you know how far the wheel has rolled. For example, one full turn of a seven centimetre wheel moves the robot about twenty-two centimetres.",
 "07_turn": "There's no steering. The robot has two drive wheels, one on each side. Same speed, and it goes straight. One faster than the other, and it curves. Opposite directions, and it spins on the spot. By tracking both wheels, it can estimate its position and heading. That's called odometry.",
 "08_drift": "The trouble is, small errors add up. Wheels slip on rugs, and jolt over door thresholds. And a tiny error in heading grows into a big error in position. A gyroscope helps keep the heading honest, but over a long run, counting wheel turns alone drifts further and further off. The robot needs to see.",
 "09_lidar": "Step three: see. That round bump on top of many robot vacuums is a lidar: a laser distance sensor on a spinning turret. As it spins, typically several times a second, it measures the distance to whatever is around it, hundreds of times per turn. The laser is infrared, and low power, designed to be eye-safe.",
 "10_tof": "There are two common ways to measure each distance. One is time of flight. Send out a short pulse of light, and time the echo. Light travels about thirty centimetres every nanosecond. So for a wall three metres away, the round trip is six metres, and the echo comes back after just twenty nanoseconds.",
 "11_tri": "Many low-cost lidars use triangulation instead. The laser and a tiny camera sit side by side, a few centimetres apart. Where the laser dot appears on the camera's sensor depends on how far away it is. Near things land at one end, far things towards the other. Simple geometry turns that position into a distance.",
 "12_scan": "Put one full turn together, and you get a scan: a ring of dots, each one a distance at an angle. Walls become lines of dots. A table shows up as just its four legs. And anything hidden behind an obstacle is simply missing. That's all the robot sees. No colours, no objects. Just distances.",
 "13_grid": "Step four: map. The robot divides the floor into a grid of small squares, each a few centimetres across. Every square starts out unknown. As scans come in, each one is marked as free, meaning open floor, or occupied, meaning something solid is there. This is called an occupancy grid.",
 "14_ray": "Each laser reading actually tells you two things. The square where the beam hit is probably occupied. And every square the beam passed through on the way must be empty, or the beam would have stopped sooner. So a single reading clears a whole line of squares, and marks one solid square at the end.",
 "15_evid": "Readings are noisy, so the robot doesn't trust any single one. Each square keeps a running score. Every hit nudges it towards occupied, and every pass-through nudges it towards free. Walls get hit again and again, and become certain. But someone walking past only shows up briefly, and soon fades from the map.",
 "16_chicken": "Step five: locate. But here's the catch. To add a scan to the map, the robot needs to know exactly where it was standing. And to know where it's standing, it needs the map. It's a chicken-and-egg problem. Solving both at once is called SLAM: simultaneous localisation and mapping.",
 "17_match": "The key trick is scan matching. Odometry gives a first guess of where the robot is. Then the new scan is shifted and rotated, a little at a time, until its dots line up best with the walls already in the map. The shift that fits best is the correction. Odometry guesses, and the lidar corrects.",
 "18_loop": "Small errors still creep in over a long run. So the robot watches for places it has been before. When a new scan matches an old part of the map, that's called a loop closure. Now the robot knows how far it has drifted, and it spreads the correction back along its whole path, pulling the map straight.",
 "19_kidnap": "SLAM also handles surprises. Pick the robot up and put it down in another room, and its wheel counts are useless. So it compares what its lidar sees with the saved map. It considers many possible positions, drops the ones that don't fit, and keeps the best match. And it knows where it is again.",
 "20_camera": "Not every robot vacuum has a lidar. Some use a camera instead, often angled up towards the ceiling. They track distinctive features, like corners, light fittings, and door frames, and watch how those features shift as the robot moves. The idea is the same: recognise landmarks, and work out where you are.",
 "21_rooms": "Step six: plan. With a map, the robot can finally clean on purpose. Its software looks for narrow gaps, like doorways, and splits the map into rooms. That's how the app can show your home as coloured rooms, and let you send the robot to clean just one of them.",
 "22_lanes": "Inside each room, it usually cleans along the edges first, then fills in the middle with neat back-and-forth lanes that overlap slightly, like mowing a lawn. Because the map records where it has cleaned, it can skip what's done, and come back for any spots it missed.",
 "23_blind": "Lidar does have blind spots. It only sees a thin slice at the height of its turret, so a cable or a sock on the floor sits below its view. Glass can let the beam pass straight through, and mirrors bounce it somewhere else. That's why robots add front sensors, and some use a camera to spot clutter.",
 "24_dock": "And when the battery runs low, the map shows the way home. The robot plans a path around obstacles, back to its dock. For the final approach, many docks send out infrared signals that guide the robot onto the charging contacts. Some robots then head back out to finish the job.",
 "25_recap": "Let's recap! Bumpers and cliff sensors feel. Wheel encoders count. A spinning laser measures distances all around. Those readings fill an occupancy grid. Scan matching and loop closures keep the robot located on that map. And with the map, it plans rooms, lanes, and the way home.",
 "26_end": "Next episode: how does an electric car's motor drive the wheels, and charge the battery when you brake? Subscribe so you don't miss it!",
}
OUTPUT = "how_robot_vacuums_map_your_home_ep30_narrated.mp4"

def render(name, fn, dur): S.render_to("ep30", name, fn, dur)

if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(S.preview("ep30", SCENES))
