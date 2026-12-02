"""Tech 101, episode 25: How does a solar panel turn sunlight into electricity?
Style: blueprint. Format: build-up (start from one silicon atom and add layers until it powers a socket)."""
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
LIGHT = AMBER        # photons, sunlight
ELEC = CYAN          # electrons
HOLE = RED           # holes (missing electrons)
NCOL = BLUE          # n-type silicon / phosphorus
PCOL = PURPLE        # p-type silicon / boron
POWER = GREEN        # useful electrical output
SI = (120, 136, 176) # silicon atoms
CELL = (24, 44, 92)  # the dark blue of a finished cell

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

def partial(d, pts, u, col, k=1.0, width=4):
    if u <= 0 or k <= 0.01: return None
    seg = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts[:-1], pts[1:])]
    target = sum(seg) * clamp(u)
    out = [pts[0]]
    for (a, b), L in zip(zip(pts[:-1], pts[1:]), seg):
        if target <= L:
            out.append(lerp(a, b, target / L if L else 0)); break
        out.append(b); target -= L
    d.line(out, fill=F(col, k), width=width, joint="curve")
    return out[-1]

def wavy(d, a, b, col, k=1.0, u=1.0, amp=10, wl=34, width=4):
    """A wiggly light ray from a to b, drawn up to fraction u. Returns the tip."""
    if k <= 0.01 or u <= 0: return a
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
    n = max(2, int(L * clamp(u) / 4))
    pts = []
    for i in range(n + 1):
        s = L * clamp(u) * i / n
        o = amp * math.sin(2 * math.pi * s / wl)
        pts.append((a[0] + ux * s - uy * o, a[1] + uy * s + ux * o))
    d.line(pts, fill=F(col, k), width=width, joint="curve")
    return pts[-1]

def photon(d, x, y, k=1.0, col=LIGHT, r=9):
    if k <= 0.01: return
    ring(d, x, y, r + 6, mix(BG, col, 0.5), k, 2)
    dot(d, x, y, r, col, k)

def electron(d, x, y, k=1.0, r=10):
    if k <= 0.01: return
    dot(d, x, y, r, ELEC, k)
    d.line([x - r * 0.5, y, x + r * 0.5, y], fill=F(BG, k), width=3)

def hole(d, x, y, k=1.0, r=11):
    if k <= 0.01: return
    ring(d, x, y, r, HOLE, k, 4)
    d.line([x - r * 0.45, y, x + r * 0.45, y], fill=F(HOLE, k), width=3)
    d.line([x, y - r * 0.45, x, y + r * 0.45], fill=F(HOLE, k), width=3)

def cross(d, x, y, r, col=RED, k=1.0, width=6):
    if k <= 0.01: return
    d.line([x - r, y - r, x + r, y + r], fill=F(col, k), width=width)
    d.line([x - r, y + r, x + r, y - r], fill=F(col, k), width=width)

def ion(d, x, y, sign, col, k=1.0, r=20):
    """A fixed charged atom: circle with + or -."""
    if k <= 0.01: return
    d.ellipse([x - r, y - r, x + r, y + r], fill=F(mix(BG, col, 0.35), k), outline=F(col, k), width=3)
    d.line([x - r * 0.5, y, x + r * 0.5, y], fill=F(TXT, k), width=4)
    if sign > 0: d.line([x, y - r * 0.5, x, y + r * 0.5], fill=F(TXT, k), width=4)

def sun(d, x, y, r, k=1.0, T=0.0):
    if k <= 0.01: return
    for i in range(12):
        a = i * math.pi / 6 + T * 0.15
        d.line([x + (r + 14) * math.cos(a), y + (r + 14) * math.sin(a), x + (r + 40) * math.cos(a), y + (r + 40) * math.sin(a)],
               fill=F(LIGHT, k), width=6)
    dot(d, x, y, r, LIGHT, k)

def bulb(d, x, y, glow, k=1.0):
    """A generic light bulb, centred at (x, y); glow 0..1."""
    if k <= 0.01: return
    if glow > 0.02:
        for i, rr in enumerate((110, 85, 64)):
            dot(d, x, y, rr, mix(BG, LIGHT, 0.12 * (i + 1) * glow), k)
    d.ellipse([x - 48, y - 52, x + 48, y + 44], fill=F(mix(PANEL, LIGHT, 0.85 * glow), k), outline=F(TXT, k), width=4)
    d.rectangle([x - 22, y + 40, x + 22, y + 78], fill=F(DIM, k))
    for yy in (50, 60, 70): d.line([x - 22, y + yy, x + 22, y + yy], fill=F(BG, k), width=2)
    d.line([x - 14, y + 8, x - 6, y - 12, x + 6, y + 8, x + 14, y - 12], fill=F(BG if glow > 0.5 else DIM, k), width=3)

def cell_square(d, x0, y0, s, k=1.0, fingers=True, col=CELL):
    """A finished cell seen from the front: dark blue with thin fingers and two busbars."""
    if k <= 0.01: return
    d.rectangle([x0, y0, x0 + s, y0 + s], fill=F(col, k), outline=F(mix(BG, NCOL, 0.7), k), width=2)
    if fingers and s >= 30:
        n = max(4, int(s / 12))
        for i in range(1, n):
            yy = y0 + s * i / n
            d.line([x0 + 2, yy, x0 + s - 2, yy], fill=F(mix(col, (200, 210, 230), 0.45), k), width=1)
        for f in (0.3, 0.7):
            xx = x0 + s * f
            d.line([xx, y0 + 1, xx, y0 + s - 1], fill=F((200, 210, 230), k), width=max(2, int(s / 40)))

def panel_grid(d, x0, y0, nx, ny, cs, k=1.0, gap=4, tilt=0.0):
    for j in range(ny):
        for i in range(nx):
            cell_square(d, x0 + i * cs, y0 + j * cs, cs - gap, k)

# ---------------- the silicon lattice ----------------
def lattice(d, x0, y0, nx, ny, sp, k=1.0, special=None, missing=(), skip_atoms=(), r=40):
    """Flattened 2D silicon crystal. special = {(i, j): (label, col)}; missing = set of (bond, slot)
    where bond = ((i, j), (i2, j2)) and slot 0/1 removes that bonding electron (drawn instead as nothing)."""
    special = special or {}
    for j in range(ny):
        for i in range(nx):
            for (di, dj) in ((1, 0), (0, 1)):
                i2, j2 = i + di, j + dj
                if i2 >= nx or j2 >= ny: continue
                a = (x0 + i * sp, y0 + j * sp); b = (x0 + i2 * sp, y0 + j2 * sp)
                for off in (-7, 7):
                    if di: d.line([a[0] + r, a[1] + off, b[0] - r, b[1] + off], fill=F(LINE, k), width=3)
                    else: d.line([a[0] + off, a[1] + r, b[0] + off, b[1] - r], fill=F(LINE, k), width=3)
                m = lerp(a, b, 0.5)
                for slot, off in enumerate((-14, 14)):
                    if (((i, j), (i2, j2)), slot) in missing: continue
                    ex, ey = (m[0] + off, m[1]) if di else (m[0], m[1] + off)
                    electron(d, ex, ey, k, 8)
    for j in range(ny):
        for i in range(nx):
            if (i, j) in skip_atoms: continue
            x, y = x0 + i * sp, y0 + j * sp
            lab, col = special.get((i, j), ("Si", SI))
            d.ellipse([x - r, y - r, x + r, y + r], fill=F(mix(BG, col, 0.3), k), outline=F(col, k), width=4)
            S.text(d, (x, y), lab, 30, TXT, "Bold", "mm", k=k)

def bond_slot(x0, y0, sp, a, b, slot):
    """Screen position of bonding electron `slot` (0/1) on the bond between atoms a and b."""
    pa = (x0 + a[0] * sp, y0 + a[1] * sp); pb = (x0 + b[0] * sp, y0 + b[1] * sp)
    m = lerp(pa, pb, 0.5)
    off = (-14, 14)[slot]
    return (m[0] + off, m[1]) if b[0] != a[0] else (m[0], m[1] + off)

# deterministic randomness
_rng = random.Random(25)

# ======================= chapter 0 =======================
def s_hook(d, t, dur):
    T = tl(t, dur)
    k = kin(T, 0.2)
    sun(d, 240, 330, 50, k, T)
    # the panel
    kp = kin(T, 0.5)
    panel_grid(d, 360, 420, 6, 4, 70, kp)
    d.rectangle([352, 412, 360 + 6 * 70 + 4, 420 + 4 * 70 + 4], outline=F(DIM, kp), width=4)
    for i in range(5):
        u = clamp((T - 0.9 - i * 0.35) % 2.2 / 1.0)
        a = (290 + i * 10, 380 + i * 6); b = (420 + i * 80, 470 + (i % 2) * 120)
        wavy(d, a, b, LIGHT, kp, u, 7, 26, 3)
    # wire to a bulb
    kw = kin(T, 2.0)
    if kw > 0:
        pts = [(784, 560), (980, 560), (980, 470), (1080, 470)]
        partial(d, pts, kw, TXT, 1.0, 5)
        pts2 = [(784, 640), (1000, 640), (1000, 700), (1160, 700), (1160, 560)]
        partial(d, pts2, kw, TXT, 1.0, 5)
    bulb(d, 1160, 470, kin(T, 2.6, 0.8), kin(T, 1.8))
    ticks = ["no moving parts", "no fuel", "nothing boils, nothing spins"]
    for i, s in enumerate(ticks):
        kk = kin(T, 3.6 + i * 0.7)
        cross(d, 1340, 400 + i * 80, 13, RED, kk, 6)
        S.text(d, (1390, 400 + i * 80), s, 36, TXT, "Bold", "lm", k=kk)
    S.text(d, (W // 2, 230), "Sunlight in. Electricity out. Nothing moves.", 52, TXT, "Bold", "mm", k=kin(T, 6.0))
    S.chrome(d, "", "", "No moving parts, no fuel, nothing spinning. Light goes in, electricity comes out. Let's build one from a single atom.", t, dur)

def s_cover(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "", "Here's what we'll build", "Seven layers: an atom, freeing electrons, impurities, the junction, a real cell, a panel, and the trip to your socket.", t, dur)
    items = [("1", "One atom", "silicon's four outer electrons", SI), ("2", "Light frees an electron", "and why that isn't enough", LIGHT),
             ("3", "Add impurities", "n-type and p-type silicon", NCOL), ("4", "The junction", "a built-in one-way slope", PCOL),
             ("5", "A real cell", "texture, coating and fingers", CYAN), ("6", "A panel", "cells in series, bypass diodes", GREEN),
             ("7", "To your socket", "max power point and the inverter", RED)]
    for i, (num, a, b, c) in enumerate(items):
        kk = kin(T, 0.6 + i * 0.6)
        col, row = i % 2, i // 2
        x, y = 200 + col * 800, 262 + row * 140
        if i == 6: x = 600
        S.box(d, (x, y, x + 720, y + 115), PANEL, c, 16, 3, kk)
        dot(d, x + 58, y + 57, 32, c, kk)
        S.text(d, (x + 58, y + 57), num, 34, BG, "Bold", "mm", k=kk)
        S.text(d, (x + 120, y + 40), a, 36, TXT, "Bold", "lm", k=kk)
        S.text(d, (x + 120, y + 82), b, 26, DIM, "Medium", "lm", k=kk)

# ======================= chapter 1: one atom =======================
def s_atom(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 1 · ONE ATOM", "Silicon: 14 electrons, 4 that matter", "A silicon atom has 14 electrons. Only the 4 in its outer shell take part in bonding, and that's what we care about.", t, dur)
    cx, cy = 560, 560
    k = kin(T, 0.2)
    dot(d, cx, cy, 46, mix(BG, SI, 0.6), k)
    S.text(d, (cx, cy), "14+", 32, TXT, "Bold", "mm", k=k)
    shells = [(95, 2, DIM, 0.8), (170, 8, DIM, 1.6), (250, 4, ELEC, 2.6)]
    for (r, n, col, st) in shells:
        ks = kin(T, st)
        ring(d, cx, cy, r, mix(BG, LINE, 1.0), ks, 2)
        for i in range(n):
            a = 2 * math.pi * i / n + T * (0.25 if n == 4 else 0.12) + r
            x, y = cx + r * math.cos(a), cy + r * math.sin(a)
            if n == 4:
                electron(d, x, y, ks, 14)
            else:
                dot(d, x, y, 9, mix(BG, TXT, 0.55), ks)
    rows = [("14 electrons in all", TXT, 1.0), ("2 + 8 in the inner shells", DIM, 1.8), ("4 in the outer shell", ELEC, 2.8),
            ("those 4 do all the bonding", AMBER, 4.2)]
    for i, (s, c, st) in enumerate(rows):
        S.text(d, (1000, 380 + i * 90), s, 42, c, "Bold", "lm", k=kin(T, st))
    S.pill(d, (1300, 790), "simplified picture of an atom", 22, DIM, kin(T, 5.0))

def s_lattice(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 1 · ONE ATOM", "A crystal where every electron is busy", "Each atom shares its 4 outer electrons with 4 neighbours. Every electron is held in a bond, so pure silicon conducts poorly.", t, dur)
    k = kin(T, 0.2, 1.0)
    lattice(d, 230, 330, 4, 3, 170, k)
    kh = kin(T, 2.2)
    if kh > 0:
        x, y = 230 + 170, 330 + 170
        ring(d, x, y, 120, AMBER, kh, 4)
    S.text(d, (960, 360), "each atom: 4 neighbours", 38, TXT, "Bold", "lm", k=kin(T, 2.2))
    S.text(d, (960, 420), "each bond: 2 shared electrons", 38, ELEC, "Bold", "lm", k=kin(T, 3.2))
    S.text(d, (960, 530), "every electron is held in a bond", 38, TXT, "Bold", "lm", k=kin(T, 4.4))
    S.text(d, (960, 590), "nothing free to carry a current", 38, RED, "Bold", "lm", k=kin(T, 5.2))
    S.text(d, (960, 680), "→ pure silicon is a poor conductor", 38, AMBER, "Bold", "lm", k=kin(T, 6.2))
    S.pill(d, (520, 810), "drawn flat; the real crystal is 3D", 22, DIM, kin(T, 1.4))

# ======================= chapter 2: light frees an electron =======================
def s_photon(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 2 · LIGHT FREES AN ELECTRON", "A photon breaks a bond", "A photon with enough energy knocks an electron out of its bond. It leaves behind a gap called a hole, which can move too.", t, dur)
    x0, y0, sp = 260, 360, 170
    k = kin(T, 0.2)
    A, B = (1, 1), (2, 1)              # the bond that breaks
    C = (1, 0)                         # neighbour bond whose electron hops into the hole later
    broken = T > 2.3
    hopped = T > 5.2
    miss = set()
    if broken: miss.add(((A, B), 0))
    if hopped:
        miss.discard(((A, B), 0)); miss.add(((C, A), 1))
    lattice(d, x0, y0, 4, 3, sp, k, missing=miss)
    hit = bond_slot(x0, y0, sp, A, B, 0)
    u = kin(T, 0.8, 1.5)
    if T < 2.5:
        wavy(d, (hit[0] - 180, 250), hit, LIGHT, 1.0, u, 9, 30, 4)
        if u >= 1: ring(d, hit[0], hit[1], 20 + 30 * kin(T, 2.3, 0.3), LIGHT, 1 - kin(T, 2.3, 0.3), 3)
    if broken:
        ue = kin(T, 2.3, 2.2)
        free_end = (hit[0] + 420, hit[1] - 60 + 40 * math.sin(T * 2.0))
        p = lerp(hit, free_end, ue)
        electron(d, p[0] + 10 * math.sin(T * 5), p[1], 1.0, 12)
        S.text(d, (p[0] + 30, p[1] - 40), "free electron", 28, ELEC, "Bold", "lm", k=kin(T, 3.0))
        if not hopped:
            hole(d, hit[0], hit[1], 1.0, 13)
        else:
            src = bond_slot(x0, y0, sp, C, A, 1)
            uh = kin(T, 5.2, 0.8)
            e = lerp(src, hit, uh)
            if uh < 1: electron(d, e[0], e[1], 1.0, 8)
            hole(d, src[0], src[1], 1.0, 13)
        hp = hit if not hopped else bond_slot(x0, y0, sp, C, A, 1)
        S.text(d, (hp[0] - 30, hp[1] + 150 if not hopped else hp[1] - 50), "hole", 28, HOLE, "Bold", "rm", k=kin(T, 3.6))
    S.text(d, (1260, 520), "a hole acts like a", 32, TXT, "Medium", "lm", k=kin(T, 4.2))
    S.text(d, (1260, 565), "positive charge", 32, HOLE, "Bold", "lm", k=kin(T, 4.2))
    S.text(d, (1260, 650), "a neighbour's electron hops in:", 28, DIM, "Medium", "lm", k=kin(T, 5.4))
    S.text(d, (1260, 690), "the hole has moved", 28, DIM, "Medium", "lm", k=kin(T, 5.4))

def s_gap(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 2 · LIGHT FREES AN ELECTRON", "Only big enough kicks count", "A photon needs about 1.1 electron volts to free an electron. Weaker infrared passes through. Extra energy becomes heat.", t, dur)
    s = 160
    yb = 780; yf = yb - 1.1 * s
    k = kin(T, 0.2)
    d.line([300, yb, 1760, yb], fill=F(TXT, k), width=5)
    S.text(d, (300, yb + 30), "bound in a bond", 28, TXT, "Bold", "lm", k=k)
    d.line([300, yf, 1760, yf], fill=F(ELEC, k), width=5)
    S.text(d, (300, yf - 32), "free to move", 28, ELEC, "Bold", "lm", k=k)
    kg = kin(T, 0.9)
    S.arrow(d, (230, yb), (230, yf + 4), AMBER, 4, kg)
    S.arrow(d, (230, yf), (230, yb - 4), AMBER, 4, kg)
    S.text(d, (215, (yb + yf) / 2), "gap", 28, AMBER, "Bold", "rm", k=kg)
    S.text(d, (215, (yb + yf) / 2 + 34), "≈ 1.1 eV", 24, AMBER, "Bold", "rm", k=kg)
    cols = [(760, "infrared", 0.8, (200, 90, 90), 1.6), (1160, "red", 1.8, (255, 96, 96), 3.2), (1560, "blue", 2.8, (90, 150, 255), 4.8)]
    for (x, lab, ev, c, st) in cols:
        kc = kin(T, st)
        wavy(d, (x - 150, 290), (x - 30, yb - 20), c, kc, kin(T, st, 0.6), 7, 24 if ev > 2 else (30 if ev > 1 else 44), 3)
        S.text(d, (x + 70, yb + 30), f"{lab}: ~{ev} eV", 26, c, "Bold", "mm", k=kc)
        top = yb - ev * s
        u = kin(T, st + 0.6, 0.8)
        if ev < 1.1:
            if u > 0:
                d.line([x + 20, yb, x + 20, yb - (yb - top) * u], fill=F(c, 1.0), width=6)
                kx = kin(T, st + 1.4)
                S.text(d, (x + 50, top - 6), "too weak:", 26, RED, "Bold", "lm", k=kx)
                S.text(d, (x + 50, top + 26), "passes through", 26, RED, "Bold", "lm", k=kx)
        else:
            if u > 0:
                S.arrow(d, (x + 20, yb), (x + 20, yb - (yb - top) * u), c, 6, 1.0)
            ke = kin(T, st + 1.3)
            electron(d, x + 20, top if ev < 2 or T < st + 1.8 else top + (yf - top) * kin(T, st + 1.8, 0.8), ke, 13)
            if ev > 2:
                kh = kin(T, st + 2.2)
                for j in range(3):
                    yy = top + 20 + j * 48
                    d.line([(x + 60 + 8 * math.sin(i / 3 + T * 6), yy + i * 3) for i in range(12)], fill=F(RED, kh), width=3)
                S.text(d, (x + 90, top + 60), "extra → heat", 26, RED, "Bold", "lm", k=kh)
            else:
                S.text(d, (x + 50, top), "freed", 26, GREEN, "Bold", "lm", k=ke)
    S.pill(d, (1100, 240), "example photon energies; the gap matches light out to about 1,100 nm", 22, DIM, kin(T, 6.4))

# pairs that appear and recombine (s_recomb)
PAIRS = []
for i in range(16):
    t0 = 0.5 + i * 0.42
    PAIRS.append((t0, _rng.uniform(320, 1080), _rng.uniform(380, 730), _rng.uniform(0, 2 * math.pi), _rng.uniform(70, 160)))

def s_recomb(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 2 · LIGHT FREES AN ELECTRON", "But on its own, it goes nowhere", "Freed electrons wander at random and soon fall back into a hole. The energy ends up as a little heat. No current flows.", t, dur)
    k = kin(T, 0.2)
    S.box(d, (260, 320, 1140, 790), PANEL, SI, 14, 3, k)
    S.text(d, (280, 295), "plain silicon in the light", 26, DIM, "Bold", "lm", k=k)
    for (t0, x, y, ang, L) in PAIRS:
        if T < t0: continue
        u = (T - t0) / 2.2
        if u > 1.25: continue
        if u <= 1:
            hole(d, x, y, 1.0, 11)
            r = L * math.sin(math.pi * u)
            ex = x + r * math.cos(ang + 1.5 * u) + 12 * math.sin(u * 17)
            ey = y + r * math.sin(ang + 1.5 * u) + 12 * math.cos(u * 13)
            electron(d, ex, ey, 1.0, 10)
        else:
            f = (u - 1) / 0.25
            ring(d, x, y, 12 + 30 * f, RED, 1 - f, 3)
    km = kin(T, 0.6)
    S.box(d, (1260, 330, 1700, 470), PANEL, LINE, 14, 3, km)
    S.text(d, (1480, 370), "current", 30, DIM, "Bold", "mm", k=km)
    S.text(d, (1480, 430), "0", 52, RED, "Bold", "mm", mono=True, k=km)
    S.text(d, (1260, 540), "they move in all directions", 28, TXT, "Medium", "lm", k=kin(T, 2.4))
    S.text(d, (1260, 585), "then meet a hole again", 28, TXT, "Medium", "lm", k=kin(T, 2.4))
    S.text(d, (1260, 650), "energy → a little heat", 28, RED, "Bold", "lm", k=kin(T, 4.0))
    S.text(d, (1260, 750), "we need a one-way slope", 34, AMBER, "Bold", "lm", k=kin(T, 6.2))

# ======================= chapter 3: add impurities =======================
def s_ntype(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 3 · ADD IMPURITIES", "Phosphorus brings a spare electron", "Swap in a phosphorus atom. It has 5 outer electrons: 4 bond, and one is spare and free to move. That's n-type silicon.", t, dur)
    x0, y0, sp = 260, 360, 170
    k = kin(T, 0.2)
    kp = kin(T, 1.0)
    special = {(1, 1): ("P", mix(SI, NCOL, kp))}
    lattice(d, x0, y0, 4, 3, sp, k, special=special)
    px, py = x0 + sp, y0 + sp
    ring(d, px, py, 60, NCOL, kp, 4)
    ue = kin(T, 3.4, 2.4)
    a = (px + 38, py - 48)
    b = (px + 470, py - 140)
    p = lerp(a, b, ue)
    wob = 12 * math.sin(T * 4) * ue
    electron(d, p[0], p[1] + wob, kin(T, 2.0), 13)
    S.text(d, (p[0] + 10, p[1] - 40 + wob), "spare electron", 26, ELEC, "Bold", "mm", k=kin(T, 2.4))
    S.text(d, (1180, 380), "phosphorus:", 36, NCOL, "Bold", "lm", k=kin(T, 1.2))
    S.text(d, (1180, 430), "5 outer electrons", 36, TXT, "Bold", "lm", k=kin(T, 1.2))
    S.text(d, (1180, 510), "4 bond, 1 is spare", 36, TXT, "Bold", "lm", k=kin(T, 2.4))
    S.text(d, (1180, 600), "→ n-type silicon", 40, NCOL, "Bold", "lm", k=kin(T, 4.6))
    S.text(d, (1180, 650), "(n: negative charges move)", 28, DIM, "Medium", "lm", k=kin(T, 4.6))
    S.pill(d, (560, 810), "only a tiny trace is added: far fewer than 1 atom in 1,000", 22, DIM, kin(T, 5.6))

def s_ptype(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 3 · ADD IMPURITIES", "Boron leaves a hole", "Swap in boron instead. It has only 3 outer electrons, so one bond is an electron short: a hole. That's p-type silicon.", t, dur)
    x0, y0, sp = 260, 360, 170
    k = kin(T, 0.2)
    kb = kin(T, 1.0)
    special = {(1, 1): ("B", mix(SI, PCOL, kb))}
    A, B, C = (1, 1), (2, 1), (2, 0)
    moved = T > 4.6
    miss = set()
    if T > 1.6: miss.add(((A, B), 0))
    if moved:
        miss.discard(((A, B), 0)); miss.add(((B, (2, 2)), 0))
    lattice(d, x0, y0, 4, 3, sp, k, special=special, missing=miss)
    ring(d, x0 + sp, y0 + sp, 60, PCOL, kb, 4)
    h1 = bond_slot(x0, y0, sp, A, B, 0)
    h2 = bond_slot(x0, y0, sp, B, (2, 2), 0)
    if T > 1.6:
        if not moved:
            hole(d, h1[0], h1[1], kin(T, 1.6), 14)
        else:
            uh = kin(T, 4.6, 0.8)
            e = lerp(h2, h1, uh)
            if uh < 1: electron(d, e[0], e[1], 1.0, 8)
            hole(d, h2[0], h2[1], 1.0, 14)
    hp = h1 if not moved else h2
    S.text(d, (hp[0] + 30, hp[1] + 40), "hole", 28, HOLE, "Bold", "lm", k=kin(T, 2.2))
    S.text(d, (1180, 380), "boron:", 36, PCOL, "Bold", "lm", k=kin(T, 1.2))
    S.text(d, (1180, 430), "3 outer electrons", 36, TXT, "Bold", "lm", k=kin(T, 1.2))
    S.text(d, (1180, 510), "one bond is 1 short", 36, TXT, "Bold", "lm", k=kin(T, 2.4))
    S.text(d, (1180, 600), "→ p-type silicon", 40, PCOL, "Bold", "lm", k=kin(T, 4.0))
    S.text(d, (1180, 650), "(p: positive holes move)", 28, DIM, "Medium", "lm", k=kin(T, 4.0))
    S.text(d, (1180, 740), "a neighbour fills it: the hole moves", 28, DIM, "Medium", "lm", k=kin(T, 5.4))

def slab_carriers(n=True):
    rng = random.Random(7 if n else 8)
    return [(rng.uniform(-28, 28), rng.uniform(-28, 28), rng.uniform(0, 6.28)) for _ in range(40)]
NCAR, PCAR = slab_carriers(True), slab_carriers(False)

def s_neutral(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 3 · ADD IMPURITIES", "Neither slab is charged", "n-type isn't negatively charged. Each spare electron is balanced by an extra proton in its phosphorus atom. Same for p-type.", t, dur)
    for si, (x0, col, lab, sign, st) in enumerate(((220, NCOL, "n-type", 1, 0.3), (1000, PCOL, "p-type", -1, 2.4))):
        k = kin(T, st)
        S.box(d, (x0, 330, x0 + 700, 700), mix(BG, col, 0.12), col, 14, 3, k)
        S.text(d, (x0 + 350, 300), lab, 34, col, "Bold", "mm", k=k)
        idx = 0
        for r in range(3):
            for c in range(5):
                cx, cy = x0 + 90 + c * 130, 400 + r * 115
                ion(d, cx, cy, sign, col, k, 20)
                ox, oy, ph = (NCAR if sign > 0 else PCAR)[idx]; idx += 1
                mx, my = cx + 40 + 10 * math.sin(T * 2 + ph), cy + 34 + 8 * math.cos(T * 2.4 + ph)
                if sign > 0: electron(d, mx, my, k, 10)
                else: hole(d, mx, my, k, 11)
        kz = kin(T, st + 1.4)
        S.text(d, (x0 + 350, 750), "total charge: 0", 34, GREEN, "Bold", "mm", mono=True, k=kz)
    S.text(d, (W // 2, 810), "fixed atom (+ or −) and a free carrier that balances it", 26, DIM, "Medium", "mm", k=kin(T, 4.8))

# ======================= chapter 4: the junction =======================
PX0, PX1, NX0, NX1, JX = 240, 940, 980, 1680, 960
COLS_P = [PX0 + 60 + i * 74 for i in range(9)]
COLS_N = [NX0 + 50 + i * 74 for i in range(9)]
ROWS = [380 + r * 82 for r in range(5)]

def junction_base(d, k, depl):
    """Two slabs side by side: p on the left, n on the right. depl 0..1 = depletion zone shown."""
    S.box(d, (PX0, 330, PX1, 790), mix(BG, PCOL, 0.12), PCOL, 12, 3, k)
    S.box(d, (NX0, 330, NX1, 790), mix(BG, NCOL, 0.12), NCOL, 12, 3, k)
    S.text(d, ((PX0 + PX1) / 2, 302), "p-type", 30, PCOL, "Bold", "mm", k=k)
    S.text(d, ((NX0 + NX1) / 2, 302), "n-type", 30, NCOL, "Bold", "mm", k=k)
    if depl > 0.01:
        x0, x1 = COLS_P[-2] - 40, COLS_N[1] + 40
        d.rectangle([x0, 334, x1, 786], fill=F(mix(BG, AMBER, 0.12), depl))
        d.line([x0, 334, x0, 786], fill=F(AMBER, depl), width=2)
        d.line([x1, 334, x1, 786], fill=F(AMBER, depl), width=2)

def carriers(d, T, k, gone):
    """Ions everywhere; a carrier next to each ion unless `gone` says it has crossed and recombined."""
    for ci, x in enumerate(COLS_P):
        for ri, y in enumerate(ROWS):
            ion(d, x, y, -1, PCOL, k, 16)
            if not gone(("p", ci, ri)):
                ph = ci * 1.7 + ri * 2.3
                hole(d, x + 26 + 6 * math.sin(T * 2 + ph), y + 28 + 5 * math.cos(T * 2.3 + ph), k, 10)
    for ci, x in enumerate(COLS_N):
        for ri, y in enumerate(ROWS):
            ion(d, x, y, 1, NCOL, k, 16)
            if not gone(("n", ci, ri)):
                ph = ci * 1.3 + ri * 2.9
                electron(d, x + 26 + 6 * math.sin(T * 2 + ph), y + 28 + 5 * math.cos(T * 2.3 + ph), k, 9)

def s_junction(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 4 · THE JUNCTION", "Put them together", "Where p meets n, spare electrons spill across and fill the nearby holes. A thin zone is left with no free carriers.", t, dur)
    k = kin(T, 0.2)
    depl = kin(T, 5.0, 0.8)
    junction_base(d, k, depl)
    # crossing: n columns 0,1 send electrons to p columns 8,7
    def cross_u(ci, ri): return kin(T, 1.6 + (ci * 5 + ri) * 0.22, 1.0)
    def gone(key):
        side, ci, ri = key
        if side == "n" and ci <= 1: return cross_u(ci, ri) > 0
        if side == "p" and ci >= 7: return cross_u(8 - ci, ri) >= 1
        return False
    carriers(d, T, k, gone)
    for ci in (0, 1):
        for ri, y in enumerate(ROWS):
            u = cross_u(ci, ri)
            if 0 < u < 1:
                a = (COLS_N[ci] + 26, y + 28)
                b = (COLS_P[8 - ci] + 26, y + 28)
                p = lerp(a, b, ease(u))
                electron(d, p[0], p[1] - 30 * math.sin(math.pi * u), 1.0, 9)
            elif u >= 1:
                fl = kin(T, 1.6 + (ci * 5 + ri) * 0.22 + 1.0, 0.4)
                if fl < 1: ring(d, COLS_P[8 - ci] + 26, y + 28, 12 + 26 * fl, RED, 1 - fl, 3)
    S.text(d, (JX, 830), "depletion zone: no free carriers", 30, AMBER, "Bold", "mm", k=depl)

def s_field(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 4 · THE JUNCTION", "The charge left behind makes a field", "Left behind: fixed + atoms on the n side, fixed − atoms on the p side. Their electric field pushes back and stops the spill.", t, dur)
    k = kin(T, 0.2)
    junction_base(d, k, 1.0)
    def gone(key):
        side, ci, ri = key
        return (side == "n" and ci <= 1) or (side == "p" and ci >= 7)
    carriers(d, T, k * 0.35, gone)
    kz = kin(T, 0.8)
    for ci in (7, 8):
        for y in ROWS: ion(d, COLS_P[ci], y, -1, PCOL, kz, 22)
    for ci in (0, 1):
        for y in ROWS: ion(d, COLS_N[ci], y, 1, NCOL, kz, 22)
    kf = kin(T, 2.2)
    for y in (420, 560, 700):
        S.arrow(d, (1080, y - 20), (840, y - 20), AMBER, 6, kf)
    S.text(d, (JX, 352), "field", 28, AMBER, "Bold", "mm", k=kf)
    # an electron that tries to cross and is pushed back
    kt = kin(T, 4.0)
    if kt > 0:
        u = ((T - 4.0) % 3.0) / 3.0
        x = 1300 - 280 * math.sin(math.pi * u) if u < 1 else 1300
        electron(d, x, 760, 1.0, 12)
        S.text(d, (1300, 760), "      pushed back", 24, ELEC, "Bold", "lm", k=kt)
    S.text(d, (JX, 830), "fixed charges + field = a built-in one-way slope", 30, TXT, "Bold", "mm", k=kin(T, 6.0))

def s_sweep(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 4 · THE JUNCTION", "Now light makes a voltage", "Light frees a pair at the junction. The field sweeps electrons to the n side, holes to the p side. Charge piles up.", t, dur)
    k = kin(T, 0.2)
    junction_base(d, k, 1.0)
    for y in (420, 560, 700):
        S.arrow(d, (1080, y - 20), (840, y - 20), mix(BG, AMBER, 0.5), 4, k)
    rng = random.Random(3)
    nn = np_ = 0
    for i in range(14):
        t0 = 0.8 + i * 0.4
        y = rng.uniform(390, 740)
        x = JX + rng.uniform(-60, 60)
        if T < t0: continue
        u = clamp((T - t0) / 0.5)
        if u < 1:
            photon(d, x - 120 * (1 - u), 250 + (y - 250) * u, 1.0)
            continue
        v = kin(T, t0 + 0.5, 1.2)
        electron(d, x + (NX1 - 60 - x) * v, y, 1.0, 10)
        hole(d, x - (x - PX0 - 60) * v, y, 1.0, 11)
        if v >= 1: nn += 1; np_ += 1
    # pile-up markers on the edges
    for j in range(nn):
        S.text(d, (NX1 - 25, 360 + (j % 14) * 30), "−", 30, ELEC, "Bold", "mm")
    for j in range(np_):
        S.text(d, (PX0 + 25, 360 + (j % 14) * 30), "+", 30, HOLE, "Bold", "mm")
    kv = kin(T, 6.2)
    S.box(d, (1740, 470, 1880, 650), PANEL, GREEN, 14, 3, kv)
    S.text(d, (1810, 530), "≈ 0.6", 34, GREEN, "Bold", "mm", mono=True, k=kv)
    S.text(d, (1810, 590), "volts", 26, GREEN, "Bold", "mm", k=kv)
    S.pill(d, (JX, 835), "silicon cell, nothing connected (typical)", 22, DIM, kv)

def s_circuit(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 4 · THE JUNCTION", "Connect a wire, and current flows", "Electrons leave the n side, run through the lamp, and come back into the p side to fill holes. Light keeps the pump going.", t, dur)
    k = kin(T, 0.2)
    x0, x1 = 300, 1100
    d.rectangle([x0, 430, x1, 480], fill=F(mix(BG, NCOL, 0.4), k))
    d.rectangle([x0, 480, x1, 700], fill=F(mix(BG, PCOL, 0.3), k))
    d.line([x0, 480, x1, 480], fill=F(AMBER, k), width=3)
    S.text(d, (x1 + 20, 455), "n layer (thin)", 26, NCOL, "Bold", "lm", k=k)
    S.text(d, (x1 + 20, 590), "p layer", 26, PCOL, "Bold", "lm", k=k)
    S.text(d, (x1 + 20, 488), "junction", 22, AMBER, "Bold", "lm", k=k)
    for fx in (450, 700, 950):
        d.rectangle([fx - 14, 410, fx + 14, 430], fill=F((200, 210, 230), k))
    d.rectangle([x0, 700, x1, 724], fill=F((200, 210, 230), k))
    S.text(d, (x0 - 16, 420), "top contact", 22, DIM, "Bold", "rm", k=k)
    S.text(d, (x0 - 16, 712), "back contact", 22, DIM, "Bold", "rm", k=k)
    kw = kin(T, 1.0)
    wire = [(950, 410), (950, 330), (1500, 330), (1500, 420)]
    wire2 = [(1500, 560), (1500, 790), (700, 790), (700, 724)]
    if kw > 0:
        d.line(wire, fill=F(TXT, kw), width=5); d.line(wire2, fill=F(TXT, kw), width=5)
    on = kin(T, 2.2, 0.8)
    bulb(d, 1500, 470, on, kw)
    # photons in
    for i in range(6):
        u = ((T * 0.6 + i / 6) % 1.0)
        if T > 1.4: photon(d, 380 + i * 120, 300 + 160 * u, 1 - u * 0.5, LIGHT, 7)
    # electrons around the loop
    loop = [(950, 410), (950, 330), (1500, 330), (1500, 420), (1500, 560), (1500, 790), (700, 790), (700, 724)]
    if on > 0:
        segs = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(loop[:-1], loop[1:])]
        L = sum(segs)
        for i in range(16):
            s = ((T * 0.18 + i / 16) % 1.0) * L
            for (a, b), sl in zip(zip(loop[:-1], loop[1:]), segs):
                if s <= sl:
                    p = lerp(a, b, s / sl)
                    if not (420 < p[1] < 560 and p[0] == 1500): electron(d, p[0], p[1], on, 9)
                    break
                s -= sl
    S.text(d, (1580, 640), "electrons flow:", 28, ELEC, "Bold", "lm", k=kin(T, 3.0))
    S.text(d, (1580, 680), "n side → lamp", 28, TXT, "Medium", "lm", k=kin(T, 3.0))
    S.text(d, (1580, 720), "→ back to p side", 28, TXT, "Medium", "lm", k=kin(T, 3.0))
    S.text(d, (700, 840), "the cell stores nothing: it's a pump driven by light", 28, AMBER, "Bold", "mm", k=kin(T, 5.6))
    S.pill(d, (700, 265), "classic layout; many modern cells swap the n and p layers", 22, DIM, kin(T, 4.4))

# ======================= chapter 5: a real cell =======================
def s_texture(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 5 · A REAL CELL", "Stop the light bouncing off", "Flat silicon reflects over 30% of light. Tiny pyramids give light a second chance; a thin coating cuts reflection more.", t, dur)
    k = kin(T, 0.2)
    # left: flat and shiny
    d.rectangle([200, 600, 820, 760], fill=F(mix(BG, SI, 0.45), k))
    S.text(d, (510, 300), "flat, bare silicon", 32, TXT, "Bold", "mm", k=k)
    for i in range(3):
        st = 0.8 + i * 0.5
        a, m = (280 + i * 140, 360), (400 + i * 140, 600)
        u = kin(T, st, 0.6)
        wavy(d, a, m, LIGHT, 1.0, u, 7, 26, 3)
        if i == 1 and u >= 1:
            wavy(d, m, (m[0] + 120, 360), LIGHT, 1.0, kin(T, st + 0.6, 0.6), 7, 26, 3)
    S.text(d, (510, 800), "a lot bounces straight off", 28, RED, "Bold", "mm", k=kin(T, 2.6))
    # right: textured + coated
    kt = kin(T, 3.0)
    base = 760
    xs = [1040 + i * 120 for i in range(6)]
    pts = []
    for x in xs: pts += [(x, base - 20), (x + 60, base - 120)]
    pts.append((xs[-1] + 120, base - 20))
    if kt > 0:
        d.polygon([(1040, base + 0)] + pts + [(xs[-1] + 120, base)], fill=F(mix(BG, SI, 0.45), kt))
        d.line(pts, fill=F(mix(BG, NCOL, 0.95), kt), width=8)
    S.text(d, (1420, 300), "textured + coated", 32, TXT, "Bold", "mm", k=kt)
    ur = kin(T, 4.0, 0.6)
    p1 = (1290, base - 70)
    wavy(d, (1290, 360), p1, LIGHT, 1.0, ur, 7, 26, 3)
    if ur >= 1:
        p2 = (1390, base - 90)
        wavy(d, p1, p2, LIGHT, 1.0, kin(T, 4.6, 0.4), 5, 20, 3)
        S.text(d, (1440, 520), "second chance", 26, GREEN, "Bold", "lm", k=kin(T, 5.0))
    S.text(d, (1400, 795), "blue line: anti-reflective coating", 26, NCOL, "Bold", "mm", k=kin(T, 5.6))
    S.pill(d, (1400, 845), "pyramids are a few micrometres tall (not to scale)", 22, DIM, kin(T, 6.2))

def s_fingers(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 5 · A REAL CELL", "Metal fingers collect the current", "Thin metal fingers gather the electrons; wider busbars carry them off. More metal collects better, but casts shade.", t, dur)
    k = kin(T, 0.2)
    x0, y0, s = 240, 300, 500
    d.rectangle([x0, y0, x0 + s, y0 + s], fill=F(CELL, k), outline=F(NCOL, k), width=3)
    kf = kin(T, 1.0, 1.2)
    n = 18
    for i in range(1, n):
        yy = y0 + s * i / n
        d.line([x0 + 3, yy, x0 + 3 + (s - 6) * kf, yy], fill=F((190, 200, 220), 1.0 if kf > 0 else 0), width=2)
    kb = kin(T, 2.4)
    for f in (0.3, 0.7):
        xx = x0 + s * f
        d.rectangle([xx - 7, y0 + 2, xx + 7, y0 + 2 + (s - 4) * kb], fill=F((220, 226, 240), kb))
    S.text(d, (x0 + s / 2, y0 + s + 34), "one cell, seen from the front", 26, DIM, "Bold", "mm", k=k)
    # zoom: electrons walk to the nearest finger
    kz = kin(T, 3.2)
    zx0, zy0 = 900, 330
    S.box(d, (zx0, zy0, zx0 + 560, zy0 + 400), CELL, AMBER, 6, 3, kz)
    for fy in (zy0 + 60, zy0 + 340):
        d.rectangle([zx0 + 3, fy - 8, zx0 + 557, fy + 8], fill=F((200, 210, 230), kz))
    S.text(d, (zx0 + 580, zy0 + 60), "finger", 26, TXT, "Bold", "lm", k=kz)
    S.text(d, (zx0 + 580, zy0 + 340), "finger", 26, TXT, "Bold", "lm", k=kz)
    rng = random.Random(5)
    for i in range(14):
        sx = zx0 + 40 + rng.uniform(0, 480); sy = rng.uniform(zy0 + 100, zy0 + 300)
        ty = zy0 + 60 if sy < zy0 + 200 else zy0 + 340
        u = ((T - 3.6) * 0.5 + i / 14) % 1.0 if T > 3.6 else 0
        if T > 3.6: electron(d, sx, sy + (ty - sy) * u, 1.0 - 0.6 * u, 8)
    S.text(d, (zx0, 790), "more metal: collects better, but shades the cell", 28, AMBER, "Bold", "lm", k=kin(T, 5.2))
    S.text(d, (zx0, 835), "the back is usually solid metal", 26, DIM, "Medium", "lm", k=kin(T, 6.2))

def meter(d, x, y, val, unit, col, k):
    S.box(d, (x - 110, y - 60, x + 110, y + 60), PANEL, col, 14, 3, k)
    S.text(d, (x, y - 14), val, 40, col, "Bold", "mm", mono=True, k=k)
    S.text(d, (x, y + 30), unit, 22, DIM, "Bold", "mm", k=k)

def s_cellnums(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 5 · A REAL CELL", "Voltage from the material, current from the light", "Any silicon cell gives about half a volt while working. A bigger cell, or brighter light, gives more current, not more voltage.", t, dur)
    cards = [("small cell", 110, 1.0, "≈ 0.5 V", "a little current", 0.3),
             ("big cell", 200, 1.0, "≈ 0.5 V", "more current", 2.0),
             ("big cell, dim light", 200, 0.35, "a bit lower V", "much less current", 3.8)]
    for i, (lab, s, sunk, v, cur, st) in enumerate(cards):
        k = kin(T, st)
        cx = 360 + i * 600
        S.box(d, (cx - 260, 280, cx + 260, 790), PANEL, LINE, 16, 3, k)
        S.text(d, (cx, 315), lab, 32, TXT, "Bold", "mm", k=k)
        sun(d, cx - 170, 400, 22 + 14 * sunk, k * (0.35 + 0.65 * sunk), T)
        cell_square(d, cx - s / 2 + 40, 560 - s / 2, s, k)
        S.text(d, (cx, 700), v, 34, GREEN, "Bold", "mm", k=kin(T, st + 0.6))
        S.text(d, (cx, 745), cur, 28, ELEC, "Bold", "mm", k=kin(T, st + 0.9))
    S.pill(d, (W // 2, 835), "example: a full-size cell in strong sun gives roughly 10 A × 0.5 V ≈ 5 W", 22, DIM, kin(T, 5.6))

# ======================= chapter 6: a panel =======================
def s_series(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 6 · A PANEL", "Chain them up: the volts add", "Half a volt isn't much, so cells are wired in series, front of one to the back of the next. 60 cells give about 30 volts.", t, dur)
    k = kin(T, 0.2)
    n = 6
    for i in range(n):
        kk = kin(T, 0.3 + i * 0.4)
        x = 220 + i * 150
        cell_square(d, x, 330, 110, kk)
        if i < n - 1:
            d.line([x + 80, 330, x + 80, 300, x + 190, 300, x + 190, 452, x + 260, 452, x + 260, 440],
                   fill=F(AMBER, kin(T, 0.7 + i * 0.4)), width=3)
        S.text(d, (x + 55, 480), f"{0.5 * (i + 1):.1f} V", 26, GREEN, "Bold", "mm", mono=True, k=kin(T, 0.7 + i * 0.4))
    S.text(d, (650, 545), "the same current flows through every cell", 28, ELEC, "Bold", "mm", k=kin(T, 3.0))
    # a whole 60-cell panel
    kp = kin(T, 3.8)
    px0, py0, cs = 1180, 280, 56
    for j in range(10):
        for i in range(6):
            cell_square(d, px0 + i * cs, py0 + j * cs, cs - 4, kin(T, 3.8 + (j * 6 + i) * 0.02, 0.3), fingers=False)
    S.text(d, (px0 + 3 * cs + 220, py0 + 120), "6 × 10", 34, TXT, "Bold", "lm", k=kp)
    S.text(d, (px0 + 3 * cs + 220, py0 + 170), "= 60 cells", 34, TXT, "Bold", "lm", k=kp)
    S.text(d, (650, 660), "60 × ≈ 0.5 V", 44, TXT, "Bold", "mm", mono=True, k=kin(T, 5.0))
    S.text(d, (650, 730), "≈ 30 V while working", 44, GREEN, "Bold", "mm", k=kin(T, 5.6))
    S.pill(d, (650, 820), "example 60-cell panel; many panels now use 120 half-cells, same idea", 22, DIM, kin(T, 6.2))

def s_layers(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 6 · A PANEL", "A weatherproof sandwich", "The cells are sealed between layers: tough glass on top, clear plastic around the cells, a backsheet, and an aluminium frame.", t, dur)
    layers = [("tempered glass", (150, 190, 220)), ("clear encapsulant", (120, 130, 150)), ("cells", CELL),
              ("clear encapsulant", (120, 130, 150)), ("backsheet", (210, 210, 210))]
    spread = kin(T, 1.0, 2.0)
    for i, (lab, c) in enumerate(layers):
        kk = kin(T, 0.2 + i * 0.25)
        y = 380 + i * (12 + 80 * spread)
        sk = 140
        pts = [(400, y + 40), (400 + sk, y), (1100 + sk, y), (1100, y + 40)]
        d.polygon(pts, fill=F(mix(BG, c, 0.75), kk), outline=F(TXT, kk))
        if lab == "cells":
            for j in range(8):
                xx = 400 + 20 + j * 86
                d.polygon([(xx, y + 36), (xx + 12, y + 4), (xx + 80, y + 4), (xx + 68, y + 36)], fill=F((40, 70, 140), kk))
        S.text(d, (1300, y + 20), lab, 30, TXT if lab != "cells" else NCOL, "Bold", "lm", k=kin(T, 1.6 + i * 0.3))
    kf = kin(T, 4.4)
    S.text(d, (760, 845), "+ an aluminium frame, and a junction box on the back", 28, AMBER, "Bold", "mm", k=kf)
    S.pill(d, (760, 285), "typical construction, exploded view", 22, DIM, kin(T, 0.6))

def s_shade(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 6 · A PANEL", "One shaded cell drags down the rest", "In a series chain, a shaded cell limits the current for all of them. Bypass diodes let the current skip around a shaded group.", t, dur)
    k = kin(T, 0.2)
    n, cs, x0, y0 = 12, 115, 240, 470
    shade = kin(T, 1.6, 0.6)
    bypass = kin(T, 4.4, 0.6)
    for i in range(n):
        cell_square(d, x0 + i * cs, y0, cs - 10, k, fingers=False)
    # leaf-shaped shadow over cell 5 (group 2)
    if shade > 0:
        cx = x0 + 5 * cs + 52
        d.ellipse([cx - 48, y0 + 4, cx + 48, y0 + 100], fill=F((10, 12, 20), shade))
        S.text(d, (cx, y0 + 125), "shade", 26, RED, "Bold", "mm", k=shade)
    for g in range(3):
        gx0, gx1 = x0 + g * 4 * cs - 4, x0 + (g + 1) * 4 * cs - 14
        d.line([gx0, y0 + 130, gx0, y0 + 145, gx1, y0 + 145, gx1, y0 + 130], fill=F(DIM, k), width=2)
        S.text(d, ((gx0 + gx1) / 2, y0 + 170), f"group {g + 1}", 22, DIM, "Bold", "mm", k=k)
        if bypass > 0:
            yb = y0 - 70
            d.line([gx0, y0, gx0, yb, gx1, yb, gx1, y0], fill=F(AMBER, bypass), width=3)
            mx = (gx0 + gx1) / 2
            d.polygon([(mx - 16, yb - 14), (mx - 16, yb + 14), (mx + 12, yb)], fill=F(AMBER, bypass))
            d.line([mx + 12, yb - 14, mx + 12, yb + 14], fill=F(AMBER, bypass), width=4)
    S.text(d, (x0 + 6 * cs, y0 - 140), "bypass diodes (typically 3 per panel)", 26, AMBER, "Bold", "mm", k=bypass)
    # current dots along the chain
    speed = 1.0 - 0.8 * shade + 0.65 * bypass
    for i in range(22):
        s = ((T * 0.08 * speed + i / 22) % 1.0)
        x = x0 + s * (n * cs - 10)
        in_g2 = x0 + 4 * cs - 4 < x < x0 + 8 * cs - 14
        if bypass > 0.5 and in_g2:
            electron(d, x, y0 - 70, 1.0, 8)
        else:
            electron(d, x, y0 + 52, 1.0 if not (bypass > 0.5 and in_g2) else 0, 8)
    km = kin(T, 0.6)
    status = "full current" if shade < 0.5 else ("current mostly restored" if bypass > 0.5 else "current falls for every cell")
    col = GREEN if shade < 0.5 or bypass > 0.5 else RED
    S.text(d, (W // 2, 760), status, 36, col, "Bold", "mm", k=km)
    S.text(d, (W // 2, 820), "like a kink in a hose: the whole chain slows", 26, DIM, "Medium", "mm", k=kin(T, 2.6))

# ======================= chapter 7: to your socket =======================
def iv(v, isc=1.0):
    return isc * (1 - math.exp((v - 1) / 0.06)) / (1 - math.exp(-1 / 0.06))

def iv_axes(d, gx0, gy0, gx1, gy1, k, labels=True):
    d.line([gx0, gy1, gx0, gy0, gx1, gy0], fill=F(LINE, k), width=3)
    if labels:
        S.text(d, (gx0, gy1 - 28), "current", 24, ELEC, "Bold", "lm", k=k)
        S.text(d, (gx1, gy0 + 30), "voltage →", 24, DIM, "Bold", "rm", k=k)

def s_iv(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 7 · TO YOUR SOCKET", "There's one best operating point", "Shorted: current but no voltage. Open: voltage but no current. Both give zero power. The best point is at the knee.", t, dur)
    k = kin(T, 0.2)
    gx0, gy0, gx1, gy1 = 260, 780, 1160, 320
    iv_axes(d, gx0, gy0, gx1, gy1, k)
    u = kin(T, 0.8, 1.8)
    pts, pw = [], []
    for i in range(0, 201):
        v = i / 200
        if v > u: break
        pts.append((gx0 + (gx1 - gx0) * v * 0.95, gy0 - (gy0 - gy1 - 40) * iv(v)))
    if len(pts) > 1: d.line(pts, fill=ELEC, width=6, joint="curve")
    kp = kin(T, 4.0, 1.2)
    vb, best = 0, 0
    for i in range(0, 201):
        v = i / 200; p = v * iv(v)
        if p > best: best, vb = p, v
    for i in range(0, 201):
        v = i / 200
        if v > kp: break
        pw.append((gx0 + (gx1 - gx0) * v * 0.95, gy0 - (gy0 - gy1 - 40) * (v * iv(v)) / best * 0.75))
    if len(pw) > 1:
        for a, b in zip(pw[:-1:2], pw[1::2]): d.line([a, b], fill=GREEN, width=5)
    S.text(d, (640, 700), "power = volts × amps", 26, GREEN, "Bold", "lm", k=kp)
    ks = kin(T, 2.4)
    dot(d, gx0, gy0 - (gy0 - gy1 - 40), 11, AMBER, ks)
    S.text(d, (gx0 + 24, gy1 + 90), "shorted: 0 V → 0 W", 26, AMBER, "Bold", "lm", k=ks)
    ko = kin(T, 3.2)
    dot(d, gx0 + (gx1 - gx0) * 0.95, gy0, 11, AMBER, ko)
    S.text(d, (gx0 + (gx1 - gx0) * 0.95 - 24, gy0 - 30), "open: 0 A → 0 W", 26, AMBER, "Bold", "rm", k=ko)
    km = kin(T, 5.4)
    mx, my = gx0 + (gx1 - gx0) * vb * 0.95, gy0 - (gy0 - gy1 - 40) * iv(vb)
    ring(d, mx, my, 20, GREEN, km, 5)
    S.text(d, (1250, 420), "maximum power point", 36, GREEN, "Bold", "lm", k=km)
    S.text(d, (1250, 470), "the knee of the curve", 30, TXT, "Medium", "lm", k=km)
    S.text(d, (1250, 560), "the electronics must keep", 30, TXT, "Medium", "lm", k=kin(T, 6.4))
    S.text(d, (1250, 600), "the panel working there", 30, TXT, "Medium", "lm", k=kin(T, 6.4))

def s_mppt(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 7 · TO YOUR SOCKET", "Chasing the knee all day", "Clouds and heat move the knee. A tracker keeps nudging the voltage and follows whichever way the power goes up.", t, dur)
    k = kin(T, 0.2)
    gx0, gy0, gx1, gy1 = 260, 780, 1160, 320
    iv_axes(d, gx0, gy0, gx1, gy1, k)
    # light level slowly changes (a cloud passes)
    lvl = 1.0 - 0.5 * math.sin(math.pi * clamp((T - 1.5) / 6.0))
    pts = [(gx0 + (gx1 - gx0) * (i / 200) * 0.95 * (0.97 + 0.03 * lvl), gy0 - (gy0 - gy1 - 40) * iv(i / 200, lvl)) for i in range(201)]
    d.line(pts, fill=F(ELEC, k), width=6, joint="curve")
    best, vb = 0, 0
    for i in range(201):
        v = i / 200; p = v * iv(v, lvl)
        if p > best: best, vb = p, v
    # the tracker dot jitters around the knee
    vj = vb + 0.025 * math.sin(T * 9)
    tx, ty = gx0 + (gx1 - gx0) * vj * 0.95 * (0.97 + 0.03 * lvl), gy0 - (gy0 - gy1 - 40) * iv(vj, lvl)
    dot(d, tx, ty, 13, GREEN, kin(T, 1.0))
    S.text(d, (tx - 20, ty - 34), "tracker", 24, GREEN, "Bold", "rm", k=kin(T, 1.0))
    cloud = lvl < 0.9
    S.text(d, (1250, 360), "light level", 28, DIM, "Bold", "lm", k=k)
    d.rectangle([1250, 400, 1250 + 400 * lvl, 440], fill=F(LIGHT, k))
    d.rectangle([1250, 400, 1650, 440], outline=F(LINE, k), width=2)
    S.text(d, (1660, 420), "cloud!" if cloud else "", 26, RED, "Bold", "lm", k=k)
    steps = ["1. nudge the voltage a little", "2. did the power go up?", "3. yes: keep going · no: turn back"]
    for i, s in enumerate(steps):
        S.text(d, (1250, 530 + i * 60), s, 30, TXT, "Medium", "lm", k=kin(T, 2.4 + i * 0.8))
    S.text(d, (1250, 750), "maximum power point tracking", 30, GREEN, "Bold", "lm", k=kin(T, 5.6))

def s_inverter(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 7 · TO YOUR SOCKET", "The inverter: direct to alternating", "Panels make direct current; homes use alternating current. The inverter switches fast and smooths it into a sine wave.", t, dur)
    k = kin(T, 0.2)
    # DC in
    panel_grid(d, 160, 380, 3, 4, 50, k)
    S.text(d, (235, 620), "panel", 26, TXT, "Bold", "mm", k=k)
    S.text(d, (440, 380), "DC", 30, AMBER, "Bold", "mm", k=k)
    d.line([340, 460, 540, 460], fill=F(AMBER, k), width=6)
    # inverter box
    ki = kin(T, 0.8)
    S.box(d, (580, 360, 920, 620), PANEL, CYAN, 16, 3, ki)
    S.text(d, (750, 400), "inverter", 32, CYAN, "Bold", "mm", k=ki)
    for i in range(4):
        x = 640 + i * 70
        on = (int(T * 3) + i) % 2 == 0
        d.line([x, 520, x + 30, 470 if on else 500], fill=F(TXT, ki), width=4)
        dot(d, x, 520, 5, TXT, ki); dot(d, x + 34, 470, 5, TXT, ki)
    S.text(d, (750, 580), "fast switches", 24, DIM, "Bold", "mm", k=ki)
    # PWM pulses
    kp = kin(T, 2.0)
    px0, py, pw = 980, 470, 400
    if kp > 0:
        ncy = 24
        for i in range(ncy):
            x = px0 + i * pw / ncy
            duty = 0.5 + 0.45 * math.sin(2 * math.pi * (i + 0.5) / ncy)
            d.rectangle([x, py - 60, x + pw / ncy * duty, py + 60], fill=F(mix(BG, PURPLE, 0.6), kp))
    S.text(d, (px0 + pw / 2, 380), "P W M pulses", 26, PURPLE, "Bold", "mm", k=kp)
    S.text(d, (px0 + pw / 2, 570), "(the trick from episode 6)", 24, DIM, "Medium", "mm", k=kp)
    # smoothed sine
    ks = kin(T, 3.6, 1.2)
    if ks > 0:
        pts = [(1440 + i * 2, 470 - 60 * math.sin(2 * math.pi * i / 200)) for i in range(int(200 * ks) + 1)]
        if len(pts) > 1: d.line(pts, fill=GREEN, width=6)
    S.text(d, (1640, 380), "AC sine wave", 26, GREEN, "Bold", "mm", k=kin(T, 3.6))
    S.arrow(d, (1385, 470), (1430, 470), DIM, 4, kin(T, 3.4))
    S.text(d, (1640, 570), "50 or 60 Hz", 26, TXT, "Bold", "mm", k=kin(T, 4.6))
    S.text(d, (1640, 605), "depending on the country", 22, DIM, "Medium", "mm", k=kin(T, 4.6))
    S.text(d, (W // 2, 740), "grid-tied inverters also match the grid's timing exactly", 30, TXT, "Medium", "mm", k=kin(T, 5.8))

def s_budget(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 7 · TO YOUR SOCKET", "Where the sunlight goes", "Typical silicon panels turn about 20% of sunlight into electricity. Most of the rest becomes heat or passes through.", t, dur)
    k = kin(T, 0.2)
    S.text(d, (200, 300), "strong sunlight on 1 m²: about 1,000 W", 36, LIGHT, "Bold", "lm", k=k)
    x0, x1, y0, y1 = 200, 1720, 380, 480
    segs = [("electricity ≈ 20%", 0.20, GREEN), ("too-weak photons pass through", 0.20, (150, 120, 120)),
            ("extra energy → heat", 0.32, RED), ("reflection and other losses", 0.28, DIM)]
    x = x0
    for i, (lab, f, c) in enumerate(segs):
        kk = kin(T, 1.0 + i * 0.9)
        w = (x1 - x0) * f
        d.rectangle([x, y0, x + w - 4, y1], fill=F(mix(BG, c, 0.8), kk))
        ly = y1 + 40 + (i % 2) * 50
        S.text(d, (x + 10, ly), lab, 26 if i < 3 else 24, c if c != DIM else TXT, "Bold", "lm", k=kk)
        x += w
    S.pill(d, (1450, 300), "segment sizes are a rough sketch", 22, DIM, kin(T, 4.6))
    kc = kin(T, 5.0)
    S.text(d, (200, 680), "a 2 m² panel in strong sun: ≈ 400 W", 34, TXT, "Bold", "lm", k=kc)
    S.text(d, (200, 740), "theory limit for a single silicon junction: about 30%", 30, AMBER, "Bold", "lm", k=kin(T, 6.0))
    S.pill(d, (1450, 690), "example panel", 22, DIM, kc)

def s_heat(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 7 · TO YOUR SOCKET", "Hot panels make less power", "Hotter cells give less voltage. A typical panel loses roughly 0.3 to 0.4% of its power per degree above 25 °C.", t, dur)
    k = kin(T, 0.2)
    # thermometer
    tx = 360
    temp = 25 + 40 * kin(T, 1.2, 3.0)
    d.rounded_rectangle([tx - 24, 300, tx + 24, 700], 24, outline=F(TXT, k), width=4)
    dot(d, tx, 720, 44, RED, k)
    hh = (temp - 15) / 60 * 380
    d.rectangle([tx - 12, 700 - hh, tx + 12, 720], fill=F(RED, k))
    S.text(d, (tx + 70, 700 - hh), f"{temp:.0f} °C", 40, RED, "Bold", "lm", mono=True, k=k)
    S.text(d, (tx, 800), "cell temperature", 26, DIM, "Bold", "mm", k=k)
    # power bar
    pct = 100 - 0.35 * (temp - 25)
    kb = kin(T, 0.8)
    S.text(d, (900, 330), "power out", 32, TXT, "Bold", "lm", k=kb)
    d.rectangle([900, 380, 900 + 7 * 100, 460], outline=F(LINE, kb), width=2)
    d.rectangle([900, 380, 900 + 7 * pct, 460], fill=F(mix(BG, GREEN, 0.8), kb))
    S.text(d, (900 + 7 * pct - 14, 420), f"{pct:.0f}%", 34, BG, "Bold", "rm", mono=True, k=kb)
    S.pill(d, (1250, 530), "example: 0.35% per °C, 25 → 65 °C ≈ 14% less", 22, DIM, kin(T, 4.4))
    S.text(d, (900, 620), "on a hot, sunny roof a panel can run", 30, TXT, "Medium", "lm", k=kin(T, 5.0))
    S.text(d, (900, 665), "far hotter than the air around it", 30, TXT, "Medium", "lm", k=kin(T, 5.0))
    S.text(d, (900, 740), "airflow behind the panel helps it stay cooler", 30, AMBER, "Bold", "lm", k=kin(T, 6.0))

def s_recap(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "RECAP", "From one atom to your socket", "Light frees electrons, doping makes n and p, the junction pushes them apart, cells chain into panels, electronics finish.", t, dur)
    stg = [("Atom", SI), ("Free e⁻", LIGHT), ("Dope", NCOL), ("Junction", PCOL), ("Cell", CYAN), ("Panel", GREEN), ("Inverter", RED)]
    x0, x1, y = 200, 1720, 400
    d.line([x0, y, x0 + (x1 - x0) * kin(T, 0.3, 5.0), y], fill=LINE, width=6)
    for i, (nm, c) in enumerate(stg):
        kk = kin(T, 0.6 + i * 0.7)
        x = x0 + i * (x1 - x0) / 6
        dot(d, x, y, 24, c, kk)
        S.text(d, (x, y - 62), nm, 34, c, "Bold", "mm", k=kk)
    S.text(d, (W // 2, 580), "the junction's built-in field is the whole trick", 40, TXT, "Bold", "mm", k=kin(T, 5.6))
    S.text(d, (W // 2, 660), "no moving parts: just light, silicon and a one-way slope", 36, AMBER, "Bold", "mm", k=kin(T, 6.4))

def s_end(d, t, dur):
    T = tl(t, dur)
    k = kin(T, 0.3, 1.0)
    S.text(d, (W // 2, 400), "NEXT EPISODE", 34, CYAN, "Bold", "mm", k=k)
    S.text(d, (W // 2, 500), "How does a QR code store information", 68, TXT, "Bold", "mm", k=k)
    S.text(d, (W // 2, 590), "and still work when it's scratched?", 68, TXT, "Bold", "mm", k=k)
    S.text(d, (W // 2, 740), "Subscribe so you don't miss it", 36, DIM, "Medium", "mm", k=kin(T, 2.0, 1.0))

SCENES = [("01_hook", s_hook, 8), ("02_cover", s_cover, 8),
          ("03_atom", s_atom, 8), ("04_lattice", s_lattice, 8),
          ("05_photon", s_photon, 8), ("06_gap", s_gap, 8), ("07_recomb", s_recomb, 8),
          ("08_ntype", s_ntype, 8), ("09_ptype", s_ptype, 8), ("10_neutral", s_neutral, 8),
          ("11_junction", s_junction, 8), ("12_field", s_field, 8), ("13_sweep", s_sweep, 8), ("14_circuit", s_circuit, 8),
          ("15_texture", s_texture, 8), ("16_fingers", s_fingers, 8), ("17_cellnums", s_cellnums, 8),
          ("18_series", s_series, 8), ("20_shade", s_shade, 8),
          ("21_iv", s_iv, 8), ("22_mppt", s_mppt, 8), ("23_inverter", s_inverter, 8), ("24_budget", s_budget, 8), ("25_heat", s_heat, 8),
          ("26_recap", s_recap, 8), ("27_end", s_end, 6)]

NARRATION = {
 "01_hook": "A solar panel has no moving parts. No fuel, no turbine, nothing boils or spins. Light goes in, and electricity comes out. So what's happening inside that dark blue glass? Let's build a solar panel from scratch, starting with a single atom.",
 "02_cover": "Here's the plan. One silicon atom. How light frees an electron, and why that isn't enough. Adding impurities, and joining two kinds of silicon into a junction. Then a real cell, a whole panel, and the trip to your socket.",
 "03_atom": "Step one: one atom. Almost every solar panel on a roof is made of silicon. A silicon atom has fourteen electrons: two in the inner shell, eight in the next, and four in the outer shell. Those four outer electrons do all the bonding, and they're the ones light will work on.",
 "04_lattice": "Put many silicon atoms together and they form a crystal. Each atom shares its four outer electrons with four neighbours, so every bond holds two electrons. Every outer electron is held in place. With almost nothing free to move, pure silicon is a poor conductor.",
 "05_photon": "Step two: light frees an electron. Light arrives as packets of energy called photons. A photon with enough energy can knock an electron right out of its bond. That electron is now free to wander. It leaves behind a gap, called a hole. A neighbouring electron can hop into it, so the hole moves too, acting like a positive charge.",
 "06_gap": "But the kick has to be big enough. In silicon, freeing an electron takes about one point one electron volts. Infrared light beyond about eleven hundred nanometres is too weak, and passes through. Red light has enough. Blue light has more than enough, but the surplus doesn't help: it's lost as heat.",
 "07_recomb": "So light on plain silicon makes free electrons and holes. But they wander in random directions. Soon an electron meets a hole, falls back in, and its energy becomes a little heat. Nothing flows one way, so there's no current. We need a one-way slope.",
 "08_ntype": "Step three: add impurities. Replace a tiny fraction of the silicon atoms with phosphorus. Phosphorus has five outer electrons. Four form bonds, like silicon. The fifth is spare, loosely held, and free to move. This is called n-type silicon, n for the negative charges that move.",
 "09_ptype": "Now the opposite. Add a trace of boron instead. Boron has only three outer electrons, so one of its bonds is an electron short. That's a hole, built into the crystal. Neighbours can hop into it, so the hole moves. This is p-type silicon, p for the positive holes that move.",
 "10_neutral": "A common mix-up: n-type silicon is not negatively charged. Each spare electron came from a phosphorus atom, which also has one extra proton. The charges balance. The same goes for p-type, where each hole is balanced by a boron atom with one proton fewer. Both slabs are neutral.",
 "11_junction": "Step four: the junction. Now put p-type and n-type side by side, in one piece of silicon. Near the boundary, spare electrons from the n side spread across and fill the nearby holes. They cancel out, leaving a thin zone with no free carriers. It's called the depletion zone.",
 "12_field": "But look what's left behind. On the n side, phosphorus atoms that lost their spare electron are fixed positive charges. On the p side, boron atoms that gained one are fixed negative charges. Together they create an electric field that pushes electrons back to the n side. The spilling stops. That field is our one-way slope.",
 "13_sweep": "Now shine light on it. A photon frees an electron and a hole near the junction. This time the field sweeps the electron to the n side, and the hole to the p side. Negative charge builds up on one side, positive on the other. That's a voltage: about zero point six volts, with nothing connected.",
 "14_circuit": "Connect a wire through a lamp, and the electrons finally have a way round. They flow out of the n side, through the lamp, and back into the p side to fill holes. As long as light keeps freeing new pairs, the flow continues. A solar cell stores nothing. It's a pump, driven by light.",
 "15_texture": "Step five: a real cell. Flat, bare silicon is shiny: it reflects over thirty percent of the light. So the surface is etched into tiny pyramids. Light bouncing off one pyramid often hits the next, and gets a second chance. A thin anti-reflective coating cuts reflection further. That's why cells look dark blue or black.",
 "16_fingers": "Next, collecting the current. Very thin metal lines, called fingers, are printed across the front, so electrons only travel a short way to reach one. Wider strips called busbars carry the current off. But metal blocks light, so the fingers are kept as thin as possible. The back is usually covered in metal.",
 "17_cellnums": "So what does one cell give you? The voltage is set mostly by the material: roughly half a volt while working. A bigger cell doesn't raise the voltage. It gives more current, and so does brighter light. For example, a full size cell in strong sun might give around ten amps at half a volt. About five watts.",
 "18_series": "Step six: a panel. Half a volt isn't much, so cells are wired in series, front of one to the back of the next, and their voltages add. A sixty cell panel gives roughly thirty volts while working. The same current flows through every cell. Then the cells are sealed under tough glass, with a backsheet and an aluminium frame.",
 "20_shade": "Series wiring has a catch. If one cell is shaded, it limits the current for the whole chain, like a kink in a hose. So panels have bypass diodes, typically three, each looking after a group of cells. When a group is shaded, the current skips around it, and the rest keeps working.",
 "21_iv": "Step seven: to your socket. Short a panel's wires together, and you get current but no voltage: zero power. Leave them open, and you get voltage but no current: zero power again. Somewhere in between, at the knee of this curve, power is highest. That's the maximum power point.",
 "22_mppt": "And the knee keeps moving. A passing cloud cuts the current. Heat lowers the voltage. So the electronics run a tracker. It nudges the voltage a little, checks whether power went up, and keeps going whichever way helps. This is maximum power point tracking.",
 "23_inverter": "Panels make direct current, D C. Your sockets use alternating current, A C. That's the inverter's job. Its switches flip very fast, with pulse widths shaped to follow a sine wave. Remember P W M from episode six? Same trick. A filter smooths it into a fifty or sixty hertz wave, matched to the grid.",
 "24_budget": "How much sunlight do we actually use? In strong sun, about a thousand watts land on each square metre. A typical silicon panel turns roughly twenty percent of that into electricity. Weak photons pass through, the extra energy of strong ones becomes heat, and some is reflected or lost to resistance. Even in theory, one silicon junction tops out around thirty percent.",
 "25_heat": "One last surprise: solar panels don't like heat. A hotter cell gives less voltage, so less power. A typical panel loses roughly a third of a percent for every degree above twenty five Celsius. On a hot roof, a panel runs far hotter than the air, so it's mounted with a gap behind it to let air cool it.",
 "26_recap": "Let's recap. Silicon bonds into a tidy crystal. Light frees an electron, leaving a hole. Phosphorus makes n-type, boron makes p-type. Where they meet, a built-in field sweeps electrons one way and holes the other. Cells in series make a panel, and a tracker and inverter deliver the power to your socket.",
 "27_end": "Next episode: how does a QR code store information, and still work when it's scratched? Subscribe so you don't miss it.",
}
OUTPUT = "how_a_solar_panel_works_ep25_narrated.mp4"

def render(name, fn, dur): S.render_to("ep25", name, fn, dur)

if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(S.preview("ep25", SCENES))
