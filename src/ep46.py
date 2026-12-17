"""Tech 101, episode 46: How does a lift (elevator) stop itself from falling?
(counterweights, brakes and the overspeed governor)
Style: blueprint. Format: what-happens-if (follow one impossible moment, every rope letting go, through every layer of protection)."""
import math, sys
import style
from style import clamp, prog, mix

S = style.get("blueprint")
W, H, FPS = S.W, S.H, S.FPS
VOICE, SPEED, LANG = S.VOICE, S.SPEED, S.LANG
BG, PANEL, LINE, TXT, DIM = S.BG, S.PANEL, S.LINE, S.TXT, S.DIM
CYAN, AMBER, GREEN, RED, PURPLE, BLUE = S.ACCENT, S.HILITE, S.GOOD, S.BAD, S.EXTRA, S.BLUE
F = S.fade

# one colour per idea, the same in every scene
CAR = CYAN            # the lift car
ROPE = (200, 210, 230)  # main hoist ropes
CW = PURPLE           # counterweight
GOV = AMBER           # overspeed governor and its rope
SAFE = GREEN          # safety gear / things that catch
BRAKE = (255, 128, 96)  # motor brake
RAIL = (120, 140, 180)  # guide rails

BASE = 10.0
def tl(t, dur): return t * BASE / max(dur, 1e-6)
def kin(T, a, d=0.5): return prog(T, a, a + d)

# ---------------- drawing helpers ----------------
def dot(d, x, y, r, col, k=1.0):
    if k > 0.01: d.ellipse([x - r, y - r, x + r, y + r], fill=F(col, k))

def tx(d, x, y, s, size=30, col=TXT, k=1.0, w="Bold", a="mm", mono=False): S.text(d, (x, y), s, size, col, w, a, mono, k)

def card(d, x0, y0, x1, y1, col, k=1.0): S.box(d, (x0, y0, x1, y1), PANEL, col, 18, 4, k)

def rails(d, xa, xb, y0, y1, k=1.0, col=RAIL, w=10):
    if k <= 0.01: return
    for x in (xa, xb):
        d.rectangle([x - w / 2, y0, x + w / 2, y1], fill=F(col, k))
        for yy in range(int(y0) + 40, int(y1), 120):
            d.line([x - w / 2 - 6, yy, x + w / 2 + 6, yy], fill=F(mix(BG, col, 0.6), k), width=3)

def car(d, cx, cy, w, h, k=1.0, col=CAR, doors=0.0, people=True):
    """A generic lift car: box, crosshead on top, split doors, optional passengers. (cx, cy) = centre."""
    if k <= 0.01: return
    x0, y0, x1, y1 = cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2
    d.rounded_rectangle([x0, y0, x1, y1], 10, fill=F(PANEL, k), outline=F(col, k), width=5)
    d.rectangle([cx - w * 0.3, y0 - 14, cx + w * 0.3, y0], fill=F(col, k))  # crosshead
    gap = (w * 0.38) * clamp(doors)
    d.rectangle([x0 + 14, y0 + 16, cx - 4 - gap / 2, y1 - 12], outline=F(mix(BG, col, 0.6), k), width=3)
    d.rectangle([cx + 4 + gap / 2, y0 + 16, x1 - 14, y1 - 12], outline=F(mix(BG, col, 0.6), k), width=3)
    if people and h > 90:
        s = h * 0.55
        for dx in (-w * 0.18, w * 0.16):
            person(d, cx + dx, y1 - 14, s, mix(BG, TXT, 0.75), k)

def person(d, x, yfoot, s, col=TXT, k=1.0, arms_up=False):
    if k <= 0.01: return
    hr = s * 0.12
    d.ellipse([x - hr, yfoot - s, x + hr, yfoot - s + 2 * hr], fill=F(col, k))
    neck, hip = yfoot - s + 2 * hr, yfoot - s * 0.42
    lw = max(3, int(s * 0.06))
    d.line([x, neck, x, hip], fill=F(col, k), width=lw)
    d.line([x, hip, x - s * 0.14, yfoot], fill=F(col, k), width=lw)
    d.line([x, hip, x + s * 0.14, yfoot], fill=F(col, k), width=lw)
    ay = neck + s * 0.1
    if arms_up:
        d.line([x, ay, x - s * 0.2, ay - s * 0.2], fill=F(col, k), width=lw)
        d.line([x, ay, x + s * 0.2, ay - s * 0.2], fill=F(col, k), width=lw)
    else:
        d.line([x, ay, x - s * 0.16, ay + s * 0.25], fill=F(col, k), width=lw)
        d.line([x, ay, x + s * 0.16, ay + s * 0.25], fill=F(col, k), width=lw)

def sheave(d, cx, cy, r, ang=0.0, col=TXT, k=1.0, spokes=4):
    if k <= 0.01: return
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=F(PANEL, k), outline=F(col, k), width=6)
    d.ellipse([cx - r + 12, cy - r + 12, cx + r - 12, cy + r - 12], outline=F(mix(BG, col, 0.5), k), width=3)
    for i in range(spokes):
        a = ang + math.pi * i / spokes
        d.line([cx - (r - 14) * math.cos(a), cy - (r - 14) * math.sin(a), cx + (r - 14) * math.cos(a), cy + (r - 14) * math.sin(a)], fill=F(col, k), width=4)
    dot(d, cx, cy, r * 0.16, col, k)

def counterweight(d, cx, top, w, h, k=1.0, col=CW):
    if k <= 0.01: return
    n = 5
    for i in range(n):
        y = top + i * h / n
        d.rectangle([cx - w / 2, y, cx + w / 2, y + h / n - 4], fill=F(mix(BG, col, 0.55), k), outline=F(col, k), width=3)
    d.rectangle([cx - w * 0.3, top - 10, cx + w * 0.3, top], fill=F(col, k))

def ropes(d, a, b, col=ROPE, k=1.0, n=3, gap=7, width=3):
    if k <= 0.01: return
    for i in range(n):
        o = (i - (n - 1) / 2) * gap
        d.line([a[0] + o, a[1], b[0] + o, b[1]], fill=F(col, k), width=width)

def motor(d, x, y, k=1.0, col=TXT):
    if k <= 0.01: return
    d.rounded_rectangle([x - 70, y - 40, x + 70, y + 40], 10, fill=F(PANEL, k), outline=F(col, k), width=4)
    for i in range(5): d.line([x - 50 + i * 25, y - 40, x - 50 + i * 25, y + 40], fill=F(mix(BG, col, 0.4), k), width=2)
    tx(d, x, y, "M", 40, col, k, "Black")

def rig(d, xc, xw, sy, car_cy, cw_top, k=1.0, ang=0.0, car_w=220, car_h=200, snap=0.0, cw_h=220, show_motor=True, rope_col=ROPE):
    """Traction lift: sheave at top centre, car hanging on the left, counterweight on the right."""
    r = (xw - xc) / 2
    sx = (xc + xw) / 2
    if show_motor:
        motor(d, sx + r + 120, sy, k)
        S.line(d, [(sx, sy), (sx + r + 50, sy)], DIM, 6, k)
    car_top = car_cy - car_h / 2 - 14
    if snap < 0.01:
        ropes(d, (xc, sy), (xc, car_top), rope_col, k)
        ropes(d, (xw, sy), (xw, cw_top - 10), rope_col, k)
        if k > 0.01:
            for i in range(3):
                o = (i - 1) * 7
                d.arc([sx - r + o, sy - r + o, sx + r - o, sy + r - o], 180, 360, fill=F(rope_col, k), width=3)
    else:
        # ropes broken: short frayed ends hanging from the sheave, stubs on the car
        ln = 120
        ropes(d, (xc, sy), (xc - 10 * snap, sy + ln), RED, k)
        ropes(d, (xc, car_top), (xc + 8 * snap, car_top - 50), RED, k)
        ropes(d, (xw, sy), (xw, cw_top - 10), rope_col, k)
        if k > 0.01:
            for i in range(3):
                o = (i - 1) * 7
                d.arc([sx - r + o, sy - r + o, sx + r - o, sy + r - o], 180, 360, fill=F(rope_col, k), width=3)
    sheave(d, sx, sy, r, ang, TXT, k)
    counterweight(d, xw, cw_top, car_w * 0.42, cw_h, k)
    car(d, xc, car_cy, car_w, car_h, k)

def governor(d, cx, cy, r, ang=0.0, spread=0.0, k=1.0, col=GOV, tripped=False):
    """Overspeed governor: a wheel with two flyweights on hinged arms."""
    if k <= 0.01: return
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=F(PANEL, k), outline=F(col, k), width=6)
    for sgn in (1, -1):
        a = ang + (0 if sgn > 0 else math.pi)
        arm = r * (0.35 + 0.3 * clamp(spread))
        px, py = cx + arm * math.cos(a), cy + arm * math.sin(a)
        d.line([cx, cy, px, py], fill=F(col, k), width=6)
        dot(d, px, py, r * 0.16, RED if tripped else col, k)
    dot(d, cx, cy, r * 0.1, TXT, k)

def spring(d, x, y0, y1, w=30, n=7, col=TXT, k=1.0, width=4):
    """Vertical zigzag spring from y0 to y1."""
    if k <= 0.01: return
    pts = [(x, y0)]
    for i in range(1, 2 * n):
        pts.append((x + (w / 2 if i % 2 else -w / 2), y0 + (y1 - y0) * i / (2 * n)))
    pts.append((x, y1))
    d.line(pts, fill=F(col, k), width=width)

def hspring(d, x0, x1, y, h=26, n=6, col=TXT, k=1.0, width=4):
    if k <= 0.01: return
    pts = [(x0, y)]
    for i in range(1, 2 * n):
        pts.append((x0 + (x1 - x0) * i / (2 * n), y + (h / 2 if i % 2 else -h / 2)))
    pts.append((x1, y))
    d.line(pts, fill=F(col, k), width=width)

def stamp(d, x, y, s, col, k=1.0, size=56):
    if k <= 0.01: return
    f = S.font(size, "Black")
    tw = d.textlength(s, font=f)
    sc = 1 + 0.4 * (1 - clamp(k * 1.5))
    d.rounded_rectangle([x - tw / 2 - 30, y - size * 0.8, x + tw / 2 + 30, y + size * 0.8], 14, outline=F(col, k), width=int(7 * sc))
    tx(d, x, y, s, int(size * sc), col, k, "Black")

def axes(d, x0, y0, x1, y1, k=1.0, xl=None, yl=None):
    if k <= 0.01: return
    S.arrow(d, (x0, y1), (x1, y1), DIM, 4, k); S.arrow(d, (x0, y1), (x0, y0), DIM, 4, k)
    if xl: tx(d, x1, y1 + 34, xl, 26, DIM, k, "Medium", "rm")
    if yl: tx(d, x0 + 14, y0 - 6, yl, 26, DIM, k, "Medium", "lm")

def dashed(d, a, b, col, k=1.0, width=3, dash=16):
    if k <= 0.01: return
    L = math.hypot(b[0] - a[0], b[1] - a[1]); n = int(L / dash)
    for i in range(0, n, 2):
        p, q = i / n, min(1, (i + 1) / n)
        d.line([a[0] + (b[0] - a[0]) * p, a[1] + (b[1] - a[1]) * p, a[0] + (b[0] - a[0]) * q, a[1] + (b[1] - a[1]) * q], fill=F(col, k), width=width)

def safety_gear(d, rx, cy, engage, k=1.0, scale=1.0, col=SAFE, rail_w=40, rail_h=520):
    """Close-up: a rail with a tapered housing either side; wedges rise and pinch the rail as engage goes 0 -> 1."""
    if k <= 0.01: return
    s = scale
    d.rectangle([rx - rail_w / 2 * s, cy - rail_h / 2 * s, rx + rail_w / 2 * s, cy + rail_h / 2 * s], fill=F(RAIL, k))
    hh, top_w, bot_w = 260 * s, 70 * s, 150 * s
    for sgn in (-1, 1):
        xin = rx + sgn * (rail_w / 2 * s + 6)
        # housing: thick plate with a sloping inner face (narrow gap at top, wide at bottom)
        xo = rx + sgn * (rail_w / 2 * s + 200 * s)
        poly = [(xin + sgn * top_w, cy - hh / 2), (xo, cy - hh / 2), (xo, cy + hh / 2), (xin + sgn * bot_w, cy + hh / 2)]
        d.polygon(poly, fill=F(mix(BG, CAR, 0.3), k), outline=F(CAR, k))
        # wedge: slides up along the sloping face; gap to rail closes as it rises
        e = clamp(engage)
        yb = cy + hh / 2 - 10 - 90 * s * e
        yt = yb - 120 * s
        def face(y): return xin + sgn * (top_w + (bot_w - top_w) * (y - (cy - hh / 2)) / hh)
        gap = 26 * s * (1 - e)
        wpoly = [(xin + sgn * gap, yt), (face(yt), yt), (face(yb), yb), (xin + sgn * gap, yb)]
        d.polygon(wpoly, fill=F(col, k), outline=F(TXT, k))

# ======================= chapter 0 =======================
def s_hook(d, t, dur):
    T = tl(t, dur)
    k = kin(T, 0.1)
    cy = 640 - 160 * math.sin(clamp(T / 5) * math.pi / 2)
    snap = kin(T, 6.0, 0.3)
    rails(d, 350, 690, 250, 900, k)
    rig(d, 520, 760, 290, cy if snap < 0.01 else cy + 60 * kin(T, 6.0, 1.0), 760 - (640 - cy), k, ang=-(640 - cy) / 120, car_w=260, car_h=230, snap=snap, show_motor=False)
    k2 = kin(T, 1.4)
    tx(d, 1400, 360, "a metal box", 46, TXT, k2)
    tx(d, 1400, 420, "dozens of metres up", 40, DIM, k2, "Medium")
    tx(d, 1400, 480, "on a few steel ropes", 40, DIM, kin(T, 2.4), "Medium")
    k3 = kin(T, 6.2)
    card(d, 1060, 600, 1740, 760, RED, k3)
    tx(d, 1400, 680, "What if every rope snapped?", 44, RED, k3)
    S.chrome(d, "", "", "What would really happen if every rope holding your lift snapped?", t, dur)

def s_history(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "", "1854: cut the rope on purpose", "At a New York exhibition, an inventor had his platform's only rope cut. It stopped.", t, dur)
    k = kin(T, 0.2)
    x0, x1, ytop, ybot = 520, 940, 260, 880
    for x in (x0, x1):
        d.rectangle([x - 14, ytop, x + 14, ybot], fill=F(mix(BG, RAIL, 0.7), k))
        for yy in range(ytop + 10, ybot, 36):  # ratchet teeth on the inner faces
            sg = 1 if x == x0 else -1
            d.polygon([(x + sg * 14, yy), (x + sg * 34, yy + 28), (x + sg * 14, yy + 28)], fill=F(RAIL, k))
    cut = kin(T, 3.0, 0.2)
    drop = 36 * kin(T, 3.2, 0.5)
    py = 560 + drop
    # platform
    d.rectangle([x0 + 40, py, x1 - 40, py + 26], fill=F(mix(BG, AMBER, 0.6), k), outline=F(AMBER, k), width=3)
    person(d, 730, py, 170, TXT, k, arms_up=cut > 0.5)
    # wagon spring above the platform: flat when the rope pulls it, bowed (and pushing pawls out) when the rope is cut
    bow = 34 * cut
    sy = py - 210
    d.line([(x0 + 40, py), (x0 + 40, sy)], fill=F(AMBER, k), width=5); d.line([(x1 - 40, py), (x1 - 40, sy)], fill=F(AMBER, k), width=5)
    pts = [(x0 + 40 + (x1 - x0 - 80) * i / 20, sy - bow * math.sin(math.pi * i / 20) * (-1)) for i in range(21)]
    d.line(pts, fill=F(TXT, k), width=6)
    for sg, x in ((1, x0 + 40), (-1, x1 - 40)):
        ext = 10 + 24 * cut
        d.polygon([(x, sy - 8), (x - sg * ext, sy + 6), (x, sy + 14)], fill=F(GREEN if cut > 0.5 else TXT, k))
    # rope
    if cut < 0.5:
        d.line([730, ytop, 730, sy], fill=F(ROPE, k), width=6)
    else:
        d.line([730, ytop, 730, ytop + 120], fill=F(RED, k), width=6)
        d.line([730, sy, 736, sy - 60], fill=F(RED, k), width=6)
    tx(d, 800, ytop + 170, "cut", 40, RED, kin(T, 2.4) * (1 - kin(T, 4.0)), "Black", "lm")
    k2 = kin(T, 1.0)
    tx(d, 1400, 340, "1854, New York", 44, AMBER, k2)
    tx(d, 1400, 400, "a public demonstration", 34, DIM, k2, "Medium")
    k3 = kin(T, 4.4)
    card(d, 1080, 480, 1720, 720, GREEN, k3)
    tx(d, 1400, 540, "rope cut → spring snaps", 34, TXT, k3)
    tx(d, 1400, 590, "hooks into the teeth", 34, TXT, k3)
    tx(d, 1400, 660, "platform stops", 40, GREEN, k3)
    tx(d, 1400, 800, "the same idea is in lifts today", 32, CYAN, kin(T, 6.4), "SemiBold")
    S.pill(d, (300, 850), "simplified drawing", 22, DIM, kin(T, 5.0))

def icon_brake(d, cx, cy, k, closed=1.0):
    r = 46
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=F(BRAKE, k), width=6)
    g = 18 * (1 - closed)
    for sg in (-1, 1):
        x = cx + sg * (r + 8 + g)
        d.rounded_rectangle([x - 8 if sg > 0 else x - 8, cy - 40, x + 8, cy + 40], 5, fill=F(BRAKE, k))

def icon_safety(d, cx, cy, k):
    d.rectangle([cx - 8, cy - 60, cx + 8, cy + 60], fill=F(RAIL, k))
    for sg in (-1, 1):
        d.polygon([(cx + sg * 12, cy - 30), (cx + sg * 40, cy - 30), (cx + sg * 56, cy + 30), (cx + sg * 12, cy + 30)], fill=F(SAFE, k))

def icon_buffer(d, cx, cy, k):
    spring(d, cx, cy - 50, cy + 40, 46, 5, SAFE, k, 6)
    d.rectangle([cx - 46, cy + 40, cx + 46, cy + 56], fill=F(DIM, k))
    d.rectangle([cx - 36, cy - 62, cx + 36, cy - 50], fill=F(SAFE, k))

def s_cover(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "", "Follow one impossible moment", "Every rope lets go. Let's see what's waiting for it, layer by layer.", t, dur)
    items = [("The brake", BRAKE), ("The governor", GOV), ("The safety gear", SAFE), ("The buffers", SAFE)]
    for i, (a, c) in enumerate(items):
        kk = kin(T, 0.8 + i * 1.3)
        x = 140 + i * 420
        card(d, x, 300, x + 380, 720, c, kk)
        if kk > 0.01:
            cx, cy = x + 190, 450
            if i == 0: icon_brake(d, cx, cy, kk)
            elif i == 1: governor(d, cx, cy, 70, T * 0.8, 0.6, kk)
            elif i == 2: icon_safety(d, cx, cy, kk)
            else: icon_buffer(d, cx, cy, kk)
        tx(d, x + 190, 600, f"layer {i + 1}", 28, DIM, kk, "Medium")
        tx(d, x + 190, 650, a, 40, c, kk)
    tx(d, 960, 800, "but first: how does a lift hang?", 36, CYAN, kin(T, 6.4), "SemiBold")

# ======================= 1: how it hangs =======================
def s_rig(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 1 · HOW IT HANGS", "Ropes, a wheel and a motor", "Steel ropes run up over a grooved wheel, the sheave, turned by a motor, and down to a counterweight.", t, dur)
    k = kin(T, 0.2)
    mv = 100 * math.sin(T * 0.6)
    rails(d, 260, 600, 300, 880, k)
    rig(d, 430, 690, 380, 680 + mv, 600 - mv, k, ang=mv / 130, car_w=260, car_h=200, cw_h=180)
    labels = [(1280, 330, "sheave (grooved wheel)", TXT, 1.4, (560, 380)), (1280, 420, "electric motor", TXT, 2.2, (880, 380)),
              (1280, 540, "steel ropes", ROPE, 3.0, (437, 500)), (1280, 660, "the car", CAR, 3.8, (560, 690)),
              (1280, 760, "counterweight", CW, 4.6, (735, 700))]
    for (x, y, s, c, st, (px, py)) in labels:
        kk = kin(T, st)
        tx(d, x, y, s, 36, c, kk, "SemiBold", "lm")
        S.line(d, [(x - 20, y), (px + 10, py)], mix(BG, c, 0.5), 2, kk)
        dot(d, px + 10, py, 7, c, kk)
    S.pill(d, (1500, 860), "traction lift, simplified", 24, DIM, kin(T, 5.6))

def s_counter(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 1 · HOW IT HANGS", "The counterweight", "It weighs about the empty car plus 40 to 50% of the rated load. The motor lifts only the difference.", t, dur)
    k = kin(T, 0.2)
    tilt = 0.06 * math.sin(T * 0.7) * kin(T, 3.0)
    cx, cy, L = 760, 360, 420
    d.polygon([(cx, cy + 10), (cx - 50, cy + 470), (cx + 50, cy + 470)], fill=F(mix(BG, LINE, 0.6), k))
    lx, ly = cx - L * math.cos(tilt), cy + L * math.sin(tilt)
    rx, ry = cx + L * math.cos(tilt), cy - L * math.sin(tilt)
    d.line([lx, ly, rx, ry], fill=F(TXT, k), width=10)
    dot(d, cx, cy, 14, TXT, k)
    for (x, y) in ((lx, ly), (rx, ry)): d.line([x, y, x, y + 90], fill=F(DIM, k), width=4)
    car(d, lx, ly + 190, 210, 190, k)
    counterweight(d, rx, ry + 100, 120, 190, k)
    k2 = kin(T, 1.6)
    tx(d, lx, ly + 330, "car + passengers", 30, CAR, k2)
    tx(d, rx, ry + 330, "counterweight", 30, CW, k2)
    k3 = kin(T, 3.4)
    card(d, 1290, 300, 1790, 560, CW, k3)
    tx(d, 1540, 360, "counterweight ≈", 36, CW, k3)
    tx(d, 1540, 425, "empty car", 36, TXT, k3)
    tx(d, 1540, 485, "+ 40–50% of rated load", 32, TXT, k3)
    S.pill(d, (1540, 530 + 0), "typical", 22, DIM, k3)
    k4 = kin(T, 5.6)
    card(d, 1290, 620, 1790, 800, GREEN, k4)
    tx(d, 1540, 680, "motor lifts only", 34, TXT, k4)
    tx(d, 1540, 740, "the difference", 40, GREEN, k4)

def s_traction(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 1 · HOW IT HANGS", "Grip, and more than one rope", "The wheel drives the ropes by friction in its grooves. There are several ropes, each strong on its own.", t, dur)
    k = kin(T, 0.2)
    cx, cy, r = 500, 520, 230
    ang = T * 0.5
    sheave(d, cx, cy, r, ang, TXT, k, 6)
    for i in range(5):
        o = (i - 2) * 16
        d.arc([cx - r - 6 + o * 0.0, cy - r - 6, cx + r + 6, cy + r + 6], 180, 360, fill=F(ROPE, k), width=4)
    for sg in (-1, 1):
        d.line([cx + sg * (r + 6), cy, cx + sg * (r + 6), 900], fill=F(ROPE, k), width=8)
    tx(d, cx - r - 30, 860, "car side", 28, CAR, k, "Medium", "rm")
    tx(d, cx + r + 30, 860, "counterweight side", 28, CW, k, "Medium", "lm")
    # cross-section of grooves
    k2 = kin(T, 2.0)
    x0, y0 = 1060, 300
    card(d, x0, y0, 1790, 560, ROPE, k2)
    tx(d, x0 + 365, y0 + 40, "grooves, seen end-on", 30, DIM, k2, "Medium")
    for i in range(6):
        gx = x0 + 110 + i * 105
        if k2 > 0.01:
            d.polygon([(gx - 44, y0 + 110), (gx + 44, y0 + 110), (gx + 18, y0 + 200), (gx - 18, y0 + 200)], fill=F(mix(BG, TXT, 0.25), k2))
            dot(d, gx, y0 + 165, 26, ROPE, kin(T, 2.6 + i * 0.25))
    tx(d, x0 + 365, y0 + 230, "weight presses each rope into its groove", 26, TXT, kin(T, 3.4), "Medium")
    k3 = kin(T, 4.8)
    card(d, x0, 610, 1790, 840, GREEN, k3)
    tx(d, x0 + 365, 670, "several ropes, often 4 or more", 34, TXT, k3)
    tx(d, x0 + 365, 735, "each one alone can usually", 32, DIM, k3, "Medium")
    tx(d, x0 + 365, 785, "hold the car", 36, GREEN, k3)

def s_factor(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 1 · HOW IT HANGS", "A big safety factor", "Together the ropes are built many times stronger than the heaviest load, often more than ten times.", t, dur)
    k = kin(T, 0.2)
    x0, y1 = 260, 820
    axes(d, x0, 290, 1100, y1, k, None, "strength")
    hmax = 480
    bars = [("heaviest load", 1.0, CAR, 0.8), ("rope strength", 11.0, GREEN, 2.0)]
    for i, (a, v, c, st) in enumerate(bars):
        kk = kin(T, st)
        bx = 380 + i * 360
        hh = hmax * v / 11.0 * kin(T, st, 1.4)
        d.rounded_rectangle([bx, y1 - max(8, hh), bx + 220, y1], 10, fill=F(c, kk))
        tx(d, bx + 110, y1 + 36, a, 30, c, kk)
    tx(d, 850, y1 - hmax - 30, "× 10 or more", 40, GREEN, kin(T, 3.6))
    S.pill(d, (640, 300), "illustrative", 22, DIM, kin(T, 3.6))
    k2 = kin(T, 4.6)
    items = [("inspected regularly", CYAN), ("replaced as they wear", CYAN), ("all snapping at once:", TXT), ("extremely unlikely", GREEN)]
    for i, (s, c) in enumerate(items):
        tx(d, 1250, 380 + i * 90, s, 38, c, kin(T, 4.6 + i * 0.7), "SemiBold", "lm")

# ======================= 2: the first line =======================
def brake_drawing(d, cx, cy, k, closed, powered):
    r = 130
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=F(PANEL, k), outline=F(TXT, k), width=6)
    dot(d, cx, cy, 20, TXT, k)
    tx(d, cx, cy + r + 40, "drum on the motor shaft", 26, DIM, k, "Medium")
    gap = 40 * (1 - closed)
    for sg in (-1, 1):
        xs = cx + sg * (r + 12 + gap)
        d.rounded_rectangle([min(xs, xs + sg * 40), cy - 110, max(xs, xs + sg * 40), cy + 110], 10, fill=F(BRAKE, k))
        xe = cx + sg * (r + 300)
        d.rectangle([min(xe, xe + sg * 24), cy - 140, max(xe, xe + sg * 24), cy + 140], fill=F(DIM, k))
        hspring(d, xs + sg * 40, xe, cy, 50, 7, TXT, k, 6)
    # electromagnet above
    mcol = CYAN if powered else mix(BG, CYAN, 0.3)
    d.rounded_rectangle([cx - 120, cy - r - 150, cx + 120, cy - r - 70], 12, fill=F(PANEL, k), outline=F(mcol, k), width=5)
    for i in range(6): d.line([cx - 100 + i * 40, cy - r - 140, cx - 100 + i * 40, cy - r - 80], fill=F(mcol, k), width=3)
    tx(d, cx, cy - r - 175, "electromagnet", 28, mcol, k, "SemiBold")

def s_brake(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 2 · THE FIRST LINE", "A brake that fails safe", "Springs push the shoes on. Electricity pulls them off. Lose power, and the springs win.", t, dur)
    k = kin(T, 0.2)
    off = kin(T, 5.0, 0.4)
    powered = off < 0.5
    closed = 1.0 - kin(T, 1.2, 0.6) + off
    brake_drawing(d, 620, 600, k, clamp(closed), powered)
    k2 = kin(T, 1.6)
    card(d, 1180, 330, 1790, 520, CYAN, k2)
    tx(d, 1485, 385, "power on", 40, CYAN, k2)
    tx(d, 1485, 450, "shoes pulled off: lift moves", 32, TXT, k2, "Medium")
    k3 = kin(T, 5.2)
    card(d, 1180, 580, 1790, 770, RED, k3)
    tx(d, 1485, 635, "power lost", 40, RED, k3)
    tx(d, 1485, 700, "springs clamp the drum", 32, TXT, k3, "Medium")
    tx(d, 300, 520, "springs" if T < 5 else "springs win", 30, TXT, kin(T, 0.8), "SemiBold")

def switch_sym(d, x, y, openk, col, k):
    d.line([x - 50, y, x - 22, y], fill=F(col, k), width=5)
    d.line([x + 22, y, x + 50, y], fill=F(col, k), width=5)
    dot(d, x - 22, y, 7, col, k); dot(d, x + 22, y, 7, col, k)
    a = -math.radians(35) * openk
    d.line([x - 22, y, x - 22 + 46 * math.cos(a), y + 46 * math.sin(a)], fill=F(col, k), width=5)

def s_chain(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 2 · THE FIRST LINE", "The safety chain", "Door locks, limit switches and safety devices, wired one after another. Open any one, and it all stops.", t, dur)
    k = kin(T, 0.2)
    op = kin(T, 5.2, 0.4)
    col = RED if op > 0.5 else GREEN
    names = ["landing door 1", "landing door 2", "landing door 3", "car door", "limit switch", "governor switch", "safety gear switch"]
    x0, x1, yt, yb = 200, 1500, 340, 720
    S.line(d, [(x0, yt), (x1, yt)], col, 5, k)
    S.line(d, [(x0, yb), (x1, yb)], col, 5, k)
    S.line(d, [(x0, yt), (x0, yb)], col, 5, k)
    n = len(names)
    for i, nm in enumerate(names):
        kk = kin(T, 0.6 + i * 0.45)
        x = x0 + 120 + i * 170
        if i < 4: y = yt
        else: x = x0 + 120 + (i - 4) * 340; y = yb
        d.rectangle([x - 54, y - 12, x + 54, y + 12], fill=F(BG, kk))
        switch_sym(d, x, y, op if i == 1 else 0.0, col, kk)
        tx(d, x, y + (50 if y == yt else -50), nm, 22, DIM, kk, "Medium")
    # controller box on the right end
    kk = kin(T, 0.4)
    d.rectangle([x1 - 10, yt - 12, x1 + 10, yb + 12], fill=F(col, kk))
    card(d, 1540, 400, 1800, 660, col, kk)
    tx(d, 1670, 470, "motor", 36, TXT, kk)
    tx(d, 1670, 520, "+ brake", 36, TXT, kk)
    tx(d, 1670, 600, "RUN" if op < 0.5 else "STOP", 44, col, kk, "Black")
    tx(d, 850, 530, "all closed → lift may move" if op < 0.5 else "one open → motor off, brake drops", 36, col, kin(T, 3.0))

def s_doors(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 2 · THE FIRST LINE", "Locked landing doors", "Each floor's door stays locked unless the car is there. The lift won't move until all are shut.", t, dur)
    k = kin(T, 0.2)
    sx0, sx1 = 520, 900
    floors = [330, 560, 790]
    d.rectangle([sx0, 260, sx1, 880], outline=F(LINE, k), width=4)
    for i, fy in enumerate(floors):
        d.line([200, fy + 60, sx0, fy + 60], fill=F(LINE, k), width=6)
        d.line([sx1, fy + 60, 1100, fy + 60], fill=F(LINE, k), width=3)
        tx(d, 230, fy - 70, f"floor {3 - i}", 26, DIM, k, "Medium", "lm")
        here = i == 1
        op = kin(T, 3.0, 1.0) * (1 - kin(T, 7.0, 0.8)) if here else 0.0
        h = 160
        d.rectangle([sx0 - 30, fy + 60 - h, sx0 - 10, fy + 60 - h + h * (1 - op)], fill=F(AMBER, k))
        lk = GREEN if here else RED
        d.rounded_rectangle([sx0 - 120, fy - 40, sx0 - 70, fy], 6, fill=F(lk, kin(T, 1.4)))
        d.arc([sx0 - 112, fy - 66, sx0 - 78 + (14 if here else 0), fy - 24], 180, 360, fill=F(lk, kin(T, 1.4)), width=6)
    car(d, 710, floors[1] - 25, 300, 160, k, doors=kin(T, 3.0, 1.0) * (1 - kin(T, 7.0, 0.8)))
    k2 = kin(T, 1.8)
    tx(d, 1160, 360, "car not here: locked", 34, RED, k2, "SemiBold", "lm")
    tx(d, 1160, 590, "car here: may open", 34, GREEN, k2, "SemiBold", "lm")
    k3 = kin(T, 5.0)
    card(d, 1140, 700, 1800, 860, CYAN, k3)
    tx(d, 1470, 755, "many modern codes add:", 28, DIM, k3, "Medium")
    tx(d, 1470, 805, "no moving off with doors open", 32, CYAN, k3)

# ======================= 3: the snap =======================
def s_snap(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 3 · THE SNAP", "Imagine the impossible", "Every rope lets go. Gravity adds almost 10 metres per second of speed, every second.", t, dur)
    k = kin(T, 0.2)
    snap = kin(T, 2.0, 0.3)
    tf = max(0.0, T - 2.0)
    fall = min(200, 18 * tf * tf) if snap > 0 else 0
    rails(d, 260, 600, 300, 880, k)
    rig(d, 430, 690, 380, 580 + fall, 600, k, ang=0, car_w=260, car_h=200, snap=snap, cw_h=180)
    if snap > 0.5:
        for j in range(3):
            yy = 580 + fall - 160 - j * 40
            d.line([380 + j * 50, yy, 380 + j * 50, yy - 50], fill=F(DIM, k), width=3)
    k2 = kin(T, 3.0)
    tx(d, 1300, 330, "free fall (no safety at all)", 32, DIM, k2, "Medium")
    rows = [("after 0.1 s", "≈ 1 m/s"), ("after 0.5 s", "≈ 5 m/s"), ("after 1 s", "≈ 10 m/s")]
    for i, (a, b) in enumerate(rows):
        kk = kin(T, 3.4 + i * 0.8)
        tx(d, 1120, 410 + i * 70, a, 36, TXT, kk, "SemiBold", "lm")
        tx(d, 1520, 410 + i * 70, b, 40, RED, kk, "Bold", "lm")
    k3 = kin(T, 6.2)
    card(d, 1060, 660, 1790, 840, BRAKE, k3)
    tx(d, 1425, 715, "the motor brake can't help:", 32, BRAKE, k3)
    tx(d, 1425, 775, "the car isn't attached to it", 32, TXT, k3, "Medium")

def s_speed(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 3 · THE SNAP", "The lift watches its own speed", "Cross a set limit above normal speed, and something trips, in a fraction of a second.", t, dur)
    k = kin(T, 0.2)
    x0, x1, y0, y1 = 250, 1500, 280, 820
    axes(d, x0, y0, x1, y1, k, "time (seconds)", "speed (m/s)")
    tmax, vmax = 0.25, 2.0
    X = lambda tt: x0 + (x1 - x0 - 40) * tt / tmax
    Y = lambda v: y1 - (y1 - y0 - 40) * v / vmax
    for v in (0.5, 1.0, 1.5, 2.0): tx(d, x0 - 16, Y(v), f"{v:g}", 24, DIM, k, "Medium", "rm")
    for tt in (0.05, 0.1, 0.15, 0.2): tx(d, X(tt), y1 + 30, f"{tt:g}", 24, DIM, k, "Medium")
    k1 = kin(T, 1.0)
    dashed(d, (x0, Y(1.0)), (x1 - 40, Y(1.0)), CYAN, k1)
    tx(d, x1 - 30, Y(1.0) + 30, "normal speed: 1.0 m/s", 26, CYAN, k1, "SemiBold", "rm")
    k2 = kin(T, 2.0)
    S.line(d, [(x0, Y(1.2)), (x1 - 40, Y(1.2))], GOV, 5, k2)
    tx(d, x1 - 30, Y(1.2) - 30, "trip limit ≈ 1.2 m/s", 26, GOV, k2, "SemiBold", "rm")
    p = kin(T, 3.0, 3.0)
    tn = 0.2 * p
    pts = [(X(tt), Y(9.81 * tt)) for tt in [tn * i / 40 for i in range(41)]]
    if p > 0.01: d.line(pts, fill=F(RED, k), width=6)
    tc = 1.2 / 9.81
    if tn > tc:
        kk = clamp((tn - tc) / 0.02)
        dot(d, X(tc), Y(1.2), 16, GOV, kk)
        tx(d, X(tc) - 30, Y(1.2) - 55, "trips here, ≈ 0.12 s", 30, GOV, kk, "Bold", "rm")
    tx(d, 470, Y(1.9), "falling car, starting from rest", 28, RED, kin(T, 3.4), "SemiBold", "lm")
    k3 = kin(T, 6.6)
    card(d, 1560, 360, 1800, 600, DIM, k3)
    tx(d, 1680, 430, "example", 30, DIM, k3)
    tx(d, 1680, 480, "values", 30, DIM, k3)
    tx(d, 1680, 540, "(limits vary)", 24, DIM, k3, "Medium")

def gov_loop(d, gx, gy, gr, py, k, ang, spread=0.0, tripped=False, rope_col=GOV):
    governor(d, gx, gy, gr, ang, spread, k, GOV, tripped)
    sheave(d, gx, py, gr * 0.6, ang * 1.6, DIM, k, 3)
    d.line([gx - gr, gy, gx - gr * 0.6, py], fill=F(rope_col, k), width=4)
    d.line([gx + gr, gy, gx + gr * 0.6, py], fill=F(rope_col, k), width=4)

def s_governor(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 3 · THE SNAP", "The overspeed governor", "A wheel at the top with its own rope loop. The car is clamped to it, so the loop moves at the car's speed.", t, dur)
    k = kin(T, 0.2)
    mv = 90 * math.sin(T * 0.6)
    rails(d, 300, 660, 300, 880, k)
    rig(d, 480, 720, 380, 650 + mv, 620 - mv, k, ang=mv / 120, car_w=280, car_h=200, show_motor=False, cw_h=160)
    gx, gy, gr, py = 900, 390, 70, 860
    k2 = kin(T, 1.4)
    gov_loop(d, gx, gy, gr, py, k2, mv / 70)
    # clamp arm from car to the left side of the governor rope
    ca = 650 + mv - 50
    lx = gx - gr + (gr * 0.4) * (ca - gy) / (py - gy)
    S.line(d, [(620, ca), (lx, ca)], GOV, 6, kin(T, 2.6))
    dot(d, lx, ca, 12, GOV, kin(T, 2.6))
    labs = [(1180, 330, "governor wheel", GOV, 2.0), (1180, 560, "governor rope (a loop)", GOV, 3.0), (1180, 640, "clamped to the car", GOV, 3.8), (1180, 840, "tension pulley in the pit", DIM, 4.6)]
    for (x, y, s, c, st) in labs:
        tx(d, x, y, s, 34, c, kin(T, st), "SemiBold", "lm")
    S.line(d, [(1170, 330), (gx + gr + 10, gy)], mix(BG, GOV, 0.5), 2, kin(T, 2.0))
    S.line(d, [(1170, 840), (gx + gr * 0.6 + 10, py)], mix(BG, DIM, 0.6), 2, kin(T, 4.6))
    tx(d, 1180, 720, "car speed = rope speed", 34, TXT, kin(T, 5.6), "Bold", "lm")

def s_flyweights(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 3 · THE SNAP", "Spin faster, swing wider", "First limit: a switch cuts the motor and drops the brake. Further: a jaw grips the governor rope.", t, dur)
    k = kin(T, 0.2)
    sp = clamp((T - 0.8) / 6.5)
    ang = 0.6 * T + 2.2 * sp * sp * T
    gx, gy, gr = 560, 560, 240
    governor(d, gx, gy, gr, ang, sp, k, GOV, sp > 0.85)
    # rope over the wheel
    d.arc([gx - gr - 8, gy - gr - 8, gx + gr + 8, gy + gr + 8], 180, 360, fill=F(GOV, k), width=6)
    d.line([gx - gr - 8, gy, gx - gr - 8, 900], fill=F(GOV, k), width=6)
    d.line([gx + gr + 8, gy, gx + gr + 8, 900], fill=F(GOV, k), width=6)
    # jaw on the left rope
    jk = kin(T, 6.6, 0.3)
    jx, jy = gx - gr - 8, 820
    for sg in (-1, 1):
        off = 40 - 30 * jk
        d.rounded_rectangle([jx + sg * off - 14, jy - 40, jx + sg * off + 14, jy + 40], 6, fill=F(RED if jk > 0.5 else DIM, k))
    # speed meter
    k2 = kin(T, 0.6)
    mx0, mx1, my = 1080, 1760, 360
    d.rounded_rectangle([mx0, my - 20, mx1, my + 20], 10, fill=F(mix(BG, LINE, 0.4), k2))
    d.rounded_rectangle([mx0, my - 20, mx0 + (mx1 - mx0) * sp, my + 20], 10, fill=F(mix(GREEN, RED, sp), k2))
    tx(d, mx0, my - 50, "speed", 28, DIM, k2, "Medium", "lm")
    for f, s, c in ((0.62, "limit 1", AMBER), (0.85, "limit 2", RED)):
        x = mx0 + (mx1 - mx0) * f
        d.line([x, my - 34, x, my + 34], fill=F(c, k2), width=4)
        tx(d, x, my + 60, s, 26, c, k2, "SemiBold")
    k3 = kin(T, 4.2)
    card(d, 1080, 470, 1760, 620, AMBER, k3)
    tx(d, 1420, 520, "limit 1: flip a switch", 34, AMBER, k3)
    tx(d, 1420, 575, "motor off, brake drops", 30, TXT, k3, "Medium")
    k4 = kin(T, 6.0)
    card(d, 1080, 660, 1760, 810, RED, k4)
    tx(d, 1420, 710, "limit 2: grip the rope", 34, RED, k4)
    tx(d, 1420, 765, "the governor rope stops", 30, TXT, k4, "Medium")
    tx(d, gx, 290, "flyweights on hinged arms", 30, GOV, kin(T, 1.0), "SemiBold")

# ======================= 4: the grab =======================
def s_linkage(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 4 · THE GRAB", "The rope stops. The car doesn't.", "So the governor rope yanks a lever on the car, linked to safety gear beside each guide rail.", t, dur)
    k = kin(T, 0.2)
    fall = 60 * kin(T, 1.0, 4.0)
    cx, cy, cw, ch = 760, 520 + fall, 520, 330
    rails(d, cx - cw / 2 - 40, cx + cw / 2 + 40, 260, 900, k)
    car(d, cx, cy, cw, ch, k, people=True)
    # governor rope, fixed in space (stopped), on the right
    rx = cx + cw / 2 + 140
    d.line([rx, 260, rx, 900], fill=F(GOV, k), width=6)
    tx(d, rx + 24, 440, "governor rope: stopped", 28, GOV, kin(T, 0.8), "SemiBold", "lm")
    pull = kin(T, 1.6, 2.4)
    # lever pivoting on the car top
    pvx, pvy = cx + cw / 2 - 20, cy - ch / 2 - 30
    a = math.radians(-8 - 22 * pull)
    ex, ey = pvx + 160 * math.cos(a), pvy + 160 * math.sin(a)
    d.line([pvx, pvy, ex, ey], fill=F(GOV, k), width=10)
    dot(d, pvx, pvy, 12, TXT, k)
    d.line([ex, ey, rx, ey], fill=F(GOV, k), width=5)
    dot(d, rx, ey, 12, GOV, k)
    # linkage bar down the car side to the safety gear at the bottom on both sides
    for sx in (cx - cw / 2 - 40, cx + cw / 2 + 40):
        gy = cy + ch / 2 + 10
        d.line([pvx - 10 if sx > cx else cx - cw / 2 + 20, pvy, sx + (-30 if sx > cx else 30), gy - 40 * pull], fill=F(mix(BG, SAFE, 0.8), kin(T, 3.0)), width=5)
        d.polygon([(sx - 26, gy - 44 * pull), (sx + 26, gy - 44 * pull), (sx + 18, gy + 50 - 44 * pull), (sx - 18, gy + 50 - 44 * pull)], fill=F(SAFE, kin(T, 3.0)))
    S.arrow(d, (390, cy - 50), (390, cy + 50), RED, 6, kin(T, 1.0))
    tx(d, 370, cy, "car still falling", 28, RED, kin(T, 1.0), "SemiBold", "rm")
    tx(d, 1500, 640, "lever pulled up", 32, GOV, kin(T, 3.0), "SemiBold", "lm")
    tx(d, 1500, 700, "relative to the car", 28, DIM, kin(T, 3.0), "Medium", "lm")
    tx(d, 1500, 820, "→ safety gear", 34, SAFE, kin(T, 4.4), "Bold", "lm")

def s_wedges(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 4 · THE GRAB", "Wedges that bite the rail", "Pulled up, wedges jam between the rail and a tapered housing. The harder it falls, the harder they grip.", t, dur)
    k = kin(T, 0.2)
    e = kin(T, 2.0, 2.0)
    safety_gear(d, 640, 570, e, k, 1.0)
    tx(d, 640, 280, "guide rail", 30, RAIL, k)
    tx(d, 380, 400, "housing (on the car)", 26, CAR, kin(T, 0.8), "SemiBold")
    tx(d, 640, 860, "wedges", 30, SAFE, kin(T, 1.0))
    S.arrow(d, (930, 640), (930, 540), SAFE, 6, kin(T, 2.0))
    tx(d, 960, 590, "pulled up", 28, SAFE, kin(T, 2.0), "SemiBold", "lm")
    k2 = kin(T, 4.6)
    items = [("gap closes", TXT), ("wedges pinch the rail", SAFE), ("car's own weight", TXT), ("drives the clamp", SAFE)]
    for i, (s, c) in enumerate(items):
        tx(d, 1240, 380 + i * 80, s, 38, c, kin(T, 4.6 + i * 0.6), "SemiBold", "lm")
    k3 = kin(T, 7.4)
    card(d, 1220, 720, 1780, 840, GREEN, k3)
    tx(d, 1500, 780, "no electricity needed", 38, GREEN, k3)
    S.pill(d, (300, 860), "simplified", 22, DIM, kin(T, 3.0))

def s_progressive(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 4 · THE GRAB", "Grab hard, or slide to a stop", "Slower lifts can grip almost at once. Faster lifts use progressive gear that slides to a stop.", t, dur)
    p = kin(T, 1.0, 4.0)
    for i, (name, sub, c, fn, st) in enumerate((("instantaneous", "slower lifts", AMBER, lambda u: 1.0 if u < 0.25 else max(0.0, 1 - (u - 0.25) / 0.06), 0.3),
                                                 ("progressive", "faster lifts", GREEN, lambda u: 1.0 if u < 0.25 else max(0.0, 1 - (u - 0.25) / 0.55), 0.3))):
        k = kin(T, st)
        x0 = 140 + i * 840
        card(d, x0, 270, x0 + 800, 760, c, k)
        tx(d, x0 + 400, 320, name, 40, c, k)
        tx(d, x0 + 400, 370, sub, 28, DIM, k, "Medium")
        ax0, ax1, ay0, ay1 = x0 + 90, x0 + 740, 420, 700
        axes(d, ax0, ay0, ax1, ay1, k, "time", "speed")
        pts = [(ax0 + (ax1 - ax0 - 30) * u, ay1 - (ay1 - ay0 - 30) * 0.8 * fn(u)) for u in [p * j / 60 for j in range(61)]]
        if p > 0.01: d.line(pts, fill=F(c, k), width=6)
        tx(d, ax0 + (ax1 - ax0) * 0.25, ay0 + 20, "grip", 24, DIM, kin(T, 2.0), "Medium")
        dashed(d, (ax0 + (ax1 - ax0 - 30) * 0.25, ay0 + 40), (ax0 + (ax1 - ax0 - 30) * 0.25, ay1), DIM, kin(T, 2.0), 2)
    k3 = kin(T, 6.0)
    card(d, 400, 790, 1520, 870, CYAN, k3)
    tx(d, 960, 830, "progressive: springs squeeze the rail, so the stop isn't a jolt", 30, CYAN, k3)
    S.pill(d, (1700, 300), "illustrative", 22, DIM, kin(T, 2.0))

# ======================= 5: the last resort =======================
def s_buffers(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 5 · THE LAST RESORT", "Buffers in the pit", "Springs for slower lifts, oil-filled pistons for faster ones. They stop a car that overruns the bottom.", t, dur)
    k = kin(T, 0.2)
    floor_y = 860
    d.rectangle([140, floor_y, 1100, floor_y + 20], fill=F(DIM, k))
    d.line([140, 600, 1100, 600], fill=F(LINE, k), width=3)
    tx(d, 1090, 580, "bottom floor", 24, DIM, k, "Medium", "rm")
    tx(d, 160, 830, "pit", 24, DIM, k, "Medium", "lm")
    # car overrunning onto a spring buffer
    over = kin(T, 1.6, 2.0)
    comp = kin(T, 3.4, 1.2)
    bx = 420
    top = 700 + 40 * comp
    spring(d, bx, top, floor_y, 70, 6, SAFE, k, 7)
    d.rectangle([bx - 60, top - 16, bx + 60, top], fill=F(SAFE, k))
    cy = 470 + (top - 16 - 100 - 470) * over
    car(d, bx, cy, 260, 200, k)
    tx(d, bx, 300 if cy > 400 else 300, "spring buffer", 30, SAFE, kin(T, 0.8))
    # oil buffer
    k2 = kin(T, 4.6)
    ox = 860
    d.rectangle([ox - 50, 700, ox + 50, floor_y], fill=F(mix(BG, AMBER, 0.45), k2), outline=F(AMBER, k2), width=4)
    d.rectangle([ox - 20, 600, ox + 20, 700], fill=F(TXT, k2))
    d.rectangle([ox - 60, 586, ox + 60, 600], fill=F(SAFE, k2))
    for j in range(4): dot(d, ox - 20 + j * 14, 760 + (j % 2) * 30, 6, AMBER, k2)
    tx(d, ox, 540, "oil buffer", 30, AMBER, k2)
    k3 = kin(T, 6.0)
    card(d, 1200, 330, 1790, 560, CYAN, k3)
    tx(d, 1495, 390, "not for catching a fall", 34, CYAN, k3)
    tx(d, 1495, 450, "for a car that runs", 30, TXT, k3, "Medium")
    tx(d, 1495, 495, "past the bottom floor", 30, TXT, k3, "Medium")
    k4 = kin(T, 7.4)
    card(d, 1200, 620, 1790, 760, CW, k4)
    tx(d, 1495, 690, "the counterweight has one too", 30, CW, k4)

def s_upward(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 5 · THE LAST RESORT", "The twist: falling up", "The counterweight outweighs an empty car. If the brake failed, the car could speed upward.", t, dur)
    k = kin(T, 0.2)
    go = kin(T, 3.0, 3.0)
    mv = -170 * go * go
    rails(d, 260, 600, 300, 880, k)
    rig(d, 430, 690, 380, 720 + mv, 470 - mv, k, ang=mv / 130, car_w=260, car_h=200, cw_h=180)
    if go > 0.05:
        S.arrow(d, (300, 720 + mv + 60), (300, 720 + mv - 60), RED, 7, k)
        S.arrow(d, (800, 470 - mv + 40), (800, 470 - mv + 160), CW, 7, k)
    tx(d, 430, 860, "empty car", 28, CAR, k, "SemiBold")
    k2 = kin(T, 1.4)
    card(d, 1080, 300, 1790, 470, CW, k2)
    tx(d, 1435, 350, "counterweight heavier", 36, CW, k2)
    tx(d, 1435, 410, "than an empty car", 32, TXT, k2, "Medium")
    k3 = kin(T, 5.0)
    card(d, 1080, 530, 1790, 820, GREEN, k3)
    tx(d, 1435, 585, "many modern codes require", 30, DIM, k3, "Medium")
    tx(d, 1435, 640, "upward overspeed protection", 34, GREEN, k3)
    tx(d, 1435, 710, "e.g. a rope brake, or safety", 28, TXT, k3, "Medium")
    tx(d, 1435, 755, "gear that grips going up", 28, TXT, k3, "Medium")

def s_layers(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 5 · THE LAST RESORT", "Count the layers", "Each one would have to fail before anyone got hurt.", t, dur)
    items = [("several ropes", "each strong enough alone", ROPE), ("spring brake", "clamps when power is lost", BRAKE),
             ("safety chain", "any open switch stops it", GREEN), ("governor", "watches the speed", GOV),
             ("safety gear", "wedges bite the rails", SAFE), ("buffers", "soften an overrun", CYAN)]
    for i, (a, b, c) in enumerate(items):
        kk = kin(T, 0.5 + i * 1.0)
        y = 270 + i * 98
        x0 = 300 + i * 40
        card(d, x0, y, 1620 - i * 40, y + 84, c, kk)
        dot(d, x0 + 50, y + 42, 26, c, kk); tx(d, x0 + 50, y + 42, str(i + 1), 30, BG, kk)
        tx(d, x0 + 100, y + 42, a, 38, c, kk, "Bold", "lm")
        tx(d, 1580 - i * 40, y + 42, b, 30, TXT, kk, "Medium", "rm")

# ======================= 6: if you're inside =======================
def s_jump(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 6 · IF YOU'RE INSIDE", "\"Jump just before it lands\"?", "It doesn't really work: you'd need perfect timing, and a jump takes off only a couple of m/s.", t, dur)
    k = kin(T, 0.2)
    x0, y1 = 300, 800
    axes(d, x0, 300, 1100, y1, k, None, "speed down")
    bars = [("car falling", 1.0, RED, 0.8), ("minus your jump", 0.86, AMBER, 2.4)]
    for i, (a, f, c, st) in enumerate(bars):
        kk = kin(T, st)
        bx = 400 + i * 340
        hh = 440 * f * kin(T, st, 1.0)
        d.rounded_rectangle([bx, y1 - max(8, hh), bx + 220, y1], 10, fill=F(c, kk))
        tx(d, bx + 110, y1 + 36, a, 30, c, kk)
    if T > 3.4:
        kk = kin(T, 3.4)
        dashed(d, (740, y1 - 440), (960, y1 - 440), TXT, kk)
        S.arrow(d, (1000, y1 - 440), (1000, y1 - 440 * 0.86), TXT, 4, kk)
        tx(d, 1020, y1 - 410, "only a little", 26, TXT, kk, "SemiBold", "lm")
    S.pill(d, (700, 300), "illustrative", 22, DIM, kin(T, 3.0))
    k2 = kin(T, 5.0)
    card(d, 1240, 330, 1790, 560, RED, k2)
    tx(d, 1515, 390, "you'd have to time it", 32, TXT, k2, "Medium")
    tx(d, 1515, 440, "perfectly, without seeing", 32, TXT, k2, "Medium")
    tx(d, 1515, 500, "and it barely helps", 34, RED, k2)
    k3 = kin(T, 6.6)
    card(d, 1240, 610, 1790, 790, GREEN, k3)
    tx(d, 1515, 670, "the real protection:", 30, DIM, k3, "Medium")
    tx(d, 1515, 730, "the safety gear, far earlier", 32, GREEN, k3)

def s_stuck(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 6 · IF YOU'RE INSIDE", "What usually happens instead", "A safety switch trips and the car stops. Press the alarm, and wait. There's plenty of air.", t, dur)
    k = kin(T, 0.2)
    sx0, sx1 = 360, 820
    d.rectangle([sx0, 260, sx1, 880], outline=F(LINE, k), width=4)
    for fy in (420, 740):
        d.line([160, fy, sx0, fy], fill=F(LINE, k), width=6)
    tx(d, 180, 400, "floor 4", 24, DIM, k, "Medium", "lm"); tx(d, 180, 720, "floor 3", 24, DIM, k, "Medium", "lm")
    car(d, 590, 560, 340, 260, k)
    # air flowing through gaps and vents
    for j in range(4):
        ph = (T * 0.4 + j / 4) % 1.0
        yy = 440 + 30 * j
        d.line([590 + 170 + 10 + 60 * ph, yy, 590 + 170 + 40 + 60 * ph, yy], fill=F(CYAN, k * (1 - ph)), width=4)
    tx(d, 900, 470, "air gets in", 26, CYAN, kin(T, 1.0), "SemiBold", "lm")
    # alarm button
    k2 = kin(T, 2.0)
    dot(d, 470, 470, 22, AMBER, k2 * (0.6 + 0.4 * (int(T * 2) % 2)))
    tips = [("press the alarm / intercom", AMBER, 3.0), ("stay inside the car", GREEN, 4.2), ("don't try to climb out", RED, 5.4), ("trained staff move the car", CYAN, 6.6)]
    for i, (s, c, st) in enumerate(tips):
        kk = kin(T, st)
        card(d, 1100, 300 + i * 140, 1790, 410 + i * 140, c, kk)
        tx(d, 1445, 355 + i * 140, s, 34, c, kk)

# ======================= recap and end =======================
def s_recap(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "RECAP", "A lift built to catch itself", "Balanced, braked, switched, watched, and gripped. Every layer fails safe.", t, dur)
    steps = [("Balance", "ropes + counterweight", CW), ("Brake", "springs clamp without power", BRAKE), ("Switches", "one chain, any one stops it", GREEN), ("Governor", "trips on overspeed", GOV), ("Grip", "wedges bite the rails", SAFE)]
    for i, (a, b, c) in enumerate(steps):
        k = kin(T, 0.4 + i * 1.1); x = 110 + i * 345
        card(d, x, 300, x + 300, 700, c, k)
        dot(d, x + 150, 385, 44, c, k); tx(d, x + 150, 385, str(i + 1), 44, BG, k)
        tx(d, x + 150, 490, a, 44, TXT, k)
        for j, ln in enumerate(style.wrap(b, 15)): tx(d, x + 150, 560 + j * 40, ln, 29, DIM, k)
        if i < 4: S.arrow(d, (x + 304, 500), (x + 341, 500), TXT, 4, kin(T, 1.2 + i * 1.1))

def s_end(d, t, dur):
    T = tl(t, dur)
    k = kin(T, 0.3, 1.0)
    tx(d, W // 2, 400, "NEXT EPISODE", 34, CYAN, k)
    tx(d, W // 2, 500, "How does an aeroplane wing", 68, TXT, k)
    tx(d, W // 2, 590, "actually create lift?", 68, TXT, k)
    tx(d, W // 2, 740, "Subscribe so you don't miss it", 36, DIM, kin(T, 2.0, 1.0), "Medium")

SCENES = [("01_hook", s_hook, 8), ("02_history", s_history, 8), ("03_cover", s_cover, 8),
          ("04_rig", s_rig, 8), ("05_counter", s_counter, 8), ("06_traction", s_traction, 8), ("07_factor", s_factor, 8),
          ("08_brake", s_brake, 8), ("09_chain", s_chain, 8), ("10_doors", s_doors, 8),
          ("11_snap", s_snap, 8), ("12_speed", s_speed, 8), ("13_governor", s_governor, 8), ("14_flyweights", s_flyweights, 8),
          ("15_linkage", s_linkage, 8), ("16_wedges", s_wedges, 8), ("17_progressive", s_progressive, 8),
          ("18_buffers", s_buffers, 8), ("19_upward", s_upward, 8), ("20_layers", s_layers, 8),
          ("21_jump", s_jump, 8), ("22_stuck", s_stuck, 8),
          ("23_recap", s_recap, 8), ("24_end", s_end, 6)]

NARRATION = {
 "01_hook": "You step into a lift. The doors close, and now you're standing in a metal box, maybe dozens of metres above the ground, hanging on a few steel ropes. So what would actually happen if every one of those ropes snapped? The answer is one of the cleverest pieces of safety engineering you use every day.",
 "02_history": "In eighteen fifty four, at an exhibition in New York, an inventor rode a lifting platform high above the crowd, and had its only rope cut. The platform dropped a short way, and stopped. With the rope gone, a spring snapped hooks out into teeth along the guide rails. Modern lifts still rely on that same basic idea.",
 "03_cover": "So today, we'll follow one impossible moment, every rope letting go at once, through every layer of protection that's waiting for it. The brake. The governor. The safety gear on the rails. And the buffers at the very bottom. But first, how does a lift actually hang?",
 "04_rig": "Step one: how it hangs. In most lifts in taller buildings, the car hangs from steel ropes that run up to a grooved wheel at the top of the shaft, called the sheave, turned by an electric motor. The ropes go over the wheel and down the other side, to a heavy counterweight. Guide rails keep both of them on track.",
 "05_counter": "The counterweight is the secret. It usually weighs about as much as the empty car, plus around forty to fifty percent of the load the lift is rated to carry. So the motor never lifts the whole car. It only has to move the difference between the two sides, which saves a lot of energy.",
 "06_traction": "Notice the ropes aren't wound onto a drum. The wheel drives them by friction, because the weight on each side presses the ropes into its grooves. And there isn't just one rope. There are several, often four or more, and each one on its own is usually strong enough to hold the car.",
 "07_factor": "On top of that, engineers add a big safety factor. Together, the ropes are built to be many times stronger than the heaviest load they'll ever carry, often more than ten times. They're inspected regularly, and replaced as they wear. That's why every rope snapping at once is so extremely unlikely.",
 "08_brake": "Step two: the first line of defence is the brake on the motor, and it works the opposite way to what you might expect. Strong springs push brake shoes onto a drum, all the time. An electromagnet pulls them off, but only while it has power. So if the power fails, the springs win, and the brake clamps shut.",
 "09_chain": "That fail safe idea runs through the whole lift. A long loop of switches, called the safety chain, passes through every door lock, the limit switches at the ends of the shaft, and every safety device. They're wired one after another. Open any single switch, and the motor stops, and the brake drops.",
 "10_doors": "That's why the doors matter so much. The door on each floor stays locked unless the car is right there, and the lift won't move unless every door is closed and locked. Many modern codes also add a device that stops the car if it ever starts moving away from a floor with its doors open.",
 "11_snap": "Step three: the snap. Now let's imagine the impossible. Every rope lets go at once. With nothing holding it, the car starts to fall, and gravity adds almost ten metres per second of speed, every second. The motor brake can't help now. It's holding a wheel the car is no longer attached to.",
 "12_speed": "But the lift is watching its own speed. Here's a falling car's speed, climbing steeply. And here's a line, set a little above the lift's normal speed. In this example, the moment the car crosses it, something trips. Even starting from rest, a falling car would cross that line in about a tenth of a second.",
 "13_governor": "That something is the overspeed governor. It's a wheel, usually at the top of the shaft, with its own thinner rope that runs in a loop, down to a pulley in the pit, and back up. The car is clamped to one side of this loop, so the rope always moves at exactly the car's speed, and spins the governor wheel.",
 "14_flyweights": "Inside the governor, weights sit on hinged arms. The faster the wheel spins, the further they swing outward. At a first speed limit, they flip a switch, which cuts the motor and drops the brake. If the speed keeps rising, they trigger a jaw that grips the governor rope, and stops it dead.",
 "15_linkage": "Step four: the grab. The governor rope has stopped, but the car is still falling. So relative to the car, the rope is pulled upward, and it yanks a lever on top of the car. That lever is linked to the safety gear, mounted beside each guide rail.",
 "16_wedges": "The safety gear is a set of wedges or rollers, on both sides of the steel guide rail. Pulled upward, they jam into the narrowing gap between the rail and a tapered housing on the car. The more the car tries to fall, the harder they bite. The car's own weight drives the clamp. No electricity needed.",
 "17_progressive": "There are two main kinds. Slower lifts can use instantaneous gear, which grips almost at once. Faster lifts use progressive safety gear. Its wedges squeeze the rail through springs, so the car slides to a stop over a short distance, instead of a sudden jolt. Safety codes limit how hard that stop can be.",
 "18_buffers": "Step five: the last resort. At the bottom of the shaft, in the pit, sit buffers. Springs for slower lifts, or oil filled pistons for faster ones. They aren't really there to catch a falling car. They stop a car that runs past the bottom floor, and soften the impact. The counterweight has buffers too.",
 "19_upward": "And here's a twist. Because the counterweight is heavier than an empty car, a lift whose brake failed might not fall at all. It could speed upward. So many modern codes also require protection against the car overspeeding upward, for example a rope brake, or safety gear that can grip in the upward direction.",
 "20_layers": "So, count the layers. Several ropes, each strong enough on its own. A spring brake that clamps when the power is lost. A chain of switches that stops everything. A governor that watches the speed. Wedges that bite the rails. And buffers at the bottom. Each one would have to fail before anyone got hurt.",
 "21_jump": "Step six: if you're inside. You may have heard that you should jump just before a falling lift hits the bottom. It doesn't really work. You'd need perfect timing, with no way to see the floor coming, and even a good jump only takes a couple of metres per second off your speed. The real protection is the safety gear, far earlier.",
 "22_stuck": "What actually happens is much more boring. A lift stops between floors because a safety switch tripped, often at a door, or because of a power cut. If that happens, press the alarm, or use the intercom, and wait. You won't run out of air: lift cars aren't airtight. And don't try to climb out. Trained people will move the car safely.",
 "23_recap": "Let's recap. The car hangs on several ropes, balanced by a counterweight. A spring brake clamps whenever the power goes. A chain of switches stops everything if anything is wrong. And a governor watches the speed, ready to pull wedges that grip the rails. The lift is built to catch itself.",
 "24_end": "Next episode: how does an aeroplane wing actually create lift? Subscribe so you don't miss it.",
}
OUTPUT = "how_lifts_stop_falling_ep46_narrated.mp4"

def render(name, fn, dur): S.render_to("ep46", name, fn, dur)

if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(S.preview("ep46", SCENES))
