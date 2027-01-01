"""Tech 101, episode 61: How does a computer add two numbers?
(logic gates from transistors, binary, a half adder, a full adder, and carries rippling through a chain)
Style: blueprint. Format: myth-buster (three common beliefs, true or false).
All drawings are generic gate and switch diagrams: no real chip, brand or product."""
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
ONE = CYAN                     # a wire carrying 1 (high voltage)
OFF = (58, 72, 110)            # a wire carrying 0 (low voltage)
SUM = GREEN                    # sum outputs
CARRY = AMBER                  # carries
GATE = PURPLE                  # gate outlines

BASE = 10.0
def tl(t, dur): return t * BASE / max(dur, 1e-6)
def kin(T, a, d=0.5): return prog(T, a, a + d)

# ---- worked-example values, checked when the module loads ----
def bits(n, w=4): return [(n >> i) & 1 for i in range(w - 1, -1, -1)]      # MSB first
def ripple(a, b, cin=0, w=4):
    """Bit-by-bit ripple-carry add. Returns sums (MSB first), carries into each column (LSB first), carry out."""
    c, sums, cins = cin, [], []
    for i in range(w):
        x, y = (a >> i) & 1, (b >> i) & 1
        cins.append(c)
        sums.append(x ^ y ^ c)
        c = (x & y) | (c & (x ^ y))
    return sums[::-1], cins, c
assert ripple(7, 6)[0] == bits(13) and ripple(7, 6)[2] == 0
assert ripple(15, 1)[0] == bits(0) and ripple(15, 1)[2] == 1
assert ripple(7, (~6) & 15, 1)[0] == bits(1) and ripple(7, (~6) & 15, 1)[2] == 1    # 7 - 6 with two's complement
assert 2 ** 64 == 18446744073709551616                                               # "about 18 quintillion"
assert 3.3e38 < 2 ** 128 < 3.5e38                                                      # "about 340 trillion trillion trillion"
assert abs(64 * 10 - 640) < 1 and abs(1e12 / 4e9 - 250) < 1e-9                        # example: 64 x 10 ps; 4 GHz tick = 250 ps

# ---------------- drawing helpers ----------------
def dot(d, x, y, r, col, k=1.0):
    if k > 0.01: d.ellipse([x - r, y - r, x + r, y + r], fill=F(col, k))

def ring(d, x, y, r, col, k=1.0, width=4):
    if k > 0.01: d.ellipse([x - r, y - r, x + r, y + r], outline=F(col, k), width=width)

def tx(d, x, y, s, size=30, col=TXT, k=1.0, w="Bold", a="mm", mono=False): S.text(d, (x, y), s, size, col, w, a, mono, k)

def card(d, x0, y0, x1, y1, col, k=1.0): S.box(d, (x0, y0, x1, y1), PANEL, col, 18, 4, k)

def stamp(d, x, y, s, col, k=1.0, size=56):
    if k <= 0.01: return
    f = S.font(size, "Black")
    tw = d.textlength(s, font=f)
    sc = 1 + 0.4 * (1 - clamp(k * 1.5))
    d.rounded_rectangle([x - tw / 2 - 30, y - size * 0.8, x + tw / 2 + 30, y + size * 0.8], 14, outline=F(col, k), width=int(7 * sc))
    tx(d, x, y, s, int(size * sc), col, k, "Black")

def check(d, x, y, s, col, k=1.0, width=8):
    if k > 0.01: d.line([x - s, y, x - s * 0.3, y + s * 0.7, x + s, y - s * 0.8], fill=F(col, k), width=width, joint="curve")

def cross(d, x, y, s, col, k=1.0, width=8):
    if k > 0.01:
        d.line([x - s, y - s, x + s, y + s], fill=F(col, k), width=width)
        d.line([x - s, y + s, x + s, y - s], fill=F(col, k), width=width)

def wire(d, pts, v, k=1.0, width=5, col=None):
    if k > 0.01: d.line(pts, fill=F(col or (ONE if v else OFF), k), width=width, joint="curve")

def bit(d, x, y, v, k=1.0, size=44, col=None, box=True):
    """A single 0/1 in a small square."""
    if k <= 0.01: return
    c = col or (ONE if v else DIM)
    if box:
        r = size * 0.62
        d.rounded_rectangle([x - r, y - r, x + r, y + r], 10, fill=F(mix(PANEL, c, 0.18 if v else 0.0), k), outline=F(c, k), width=3)
    tx(d, x, y, str(v), size, c, k, "Bold", mono=True)

def lamp(d, x, y, on, k=1.0, r=26):
    if k <= 0.01: return
    if on:
        for i in range(4, 0, -1): dot(d, x, y, r + i * 9, mix(BG, AMBER, 0.12 * (5 - i)), k)
    dot(d, x, y, r, AMBER if on else mix(PANEL, DIM, 0.4), k)
    ring(d, x, y, r, TXT if on else DIM, k, 3)

# ---- logic gate symbols (x = left edge, y = centre) ----
def _bez(p0, p1, p2, n=16):
    return [((1 - u) ** 2 * p0[0] + 2 * (1 - u) * u * p1[0] + u * u * p2[0],
             (1 - u) ** 2 * p0[1] + 2 * (1 - u) * u * p1[1] + u * u * p2[1]) for u in [i / n for i in range(n + 1)]]

def gate(d, kind, x, y, w=130, h=96, col=GATE, k=1.0, lit=False, label=None):
    """Draws a gate; returns (input pins, output pin)."""
    ins = [(x, y - h * 0.25), (x, y + h * 0.25)]
    fill = F(mix(PANEL, col, 0.28 if lit else 0.10), k)
    if kind == "and":
        r = h / 2
        pts = [(x, y - r), (x + w - r, y - r)]
        pts += [(x + w - r + r * math.cos(a), y + r * math.sin(a)) for a in [math.radians(-90 + 180 * i / 20) for i in range(21)]]
        pts += [(x, y + r)]
        out = (x + w, y)
    elif kind in ("or", "xor"):
        x0 = x + (16 if kind == "xor" else 0)
        ww = w - (16 if kind == "xor" else 0)
        dep = 0.24 * ww
        top = _bez((x0, y - h / 2), (x0 + ww * 0.62, y - h / 2), (x0 + ww, y))
        bot = _bez((x0 + ww, y), (x0 + ww * 0.62, y + h / 2), (x0, y + h / 2))
        back = [(x0 + dep * (1 - ((yy - y) / (h / 2)) ** 2), yy) for yy in [y + h / 2 - h * i / 16 for i in range(17)]]
        pts = top + bot[1:] + back[1:]
        out = (x0 + ww, y)
        ins = [(x0 + dep * 0.75 - (16 if kind == "xor" else 0), yy) for (_, yy) in ins]
    else:  # not
        pts = [(x, y - h / 2), (x + w - 20, y), (x, y + h / 2)]
        out = (x + w, y)
        ins = [(x, y)]
    if k > 0.01:
        d.polygon(pts, fill=fill, outline=F(col, k))
        d.line(pts + [pts[0]], fill=F(col, k), width=4, joint="curve")
        if kind == "xor":
            bk = [(x + 0.24 * (w - 16) * (1 - ((yy - y) / (h / 2)) ** 2), yy) for yy in [y + h / 2 - h * i / 16 for i in range(17)]]
            d.line(bk, fill=F(col, k), width=4, joint="curve")
        if kind == "not":
            ring(d, x + w - 10, y, 10, col, k, 4)
        if label: tx(d, x + w * 0.42 + (8 if kind in ("or", "xor") else 0), y, label, 24, TXT, k, "Bold")
    return ins, out

def table(d, x, y, heads, rows, hi=None, k=1.0, cw=74, rh=48, size=30, cols=None):
    """Truth table with the top-left at (x, y). hi: index of the highlighted row."""
    if k <= 0.01: return
    n = len(heads)
    cols = cols or [TXT] * n
    d.rounded_rectangle([x, y, x + n * cw, y + (len(rows) + 1) * rh], 12, fill=F(PANEL, k), outline=F(LINE, k), width=2)
    for j, h_ in enumerate(heads): tx(d, x + j * cw + cw / 2, y + rh / 2, h_, size - 4, cols[j], k, "Bold")
    d.line([x + 6, y + rh, x + n * cw - 6, y + rh], fill=F(LINE, k), width=2)
    for i, r in enumerate(rows):
        yy = y + (i + 1) * rh
        if hi == i: d.rectangle([x + 4, yy + 3, x + n * cw - 4, yy + rh - 3], fill=F(mix(PANEL, AMBER, 0.25), k))
        for j, v in enumerate(r): tx(d, x + j * cw + cw / 2, yy + rh / 2, str(v), size, cols[j] if hi == i else TXT, k, "Bold", mono=True)

def switch(d, x, y, on, k=1.0, L=90, col=None):
    """A simple switch between (x, y) and (x + L, y). Closed when on."""
    if k <= 0.01: return
    c = col or (ONE if on else DIM)
    dot(d, x, y, 7, c, k); dot(d, x + L, y, 7, c, k)
    ang = 0 if on else -30
    ex, ey = x + L * math.cos(math.radians(ang)), y + L * math.sin(math.radians(ang))
    d.line([x, y, ex, ey], fill=F(c, k), width=6)

def transistor(d, cx, cy, on, k=1.0, s=1.0):
    """Generic field-effect transistor drawn as a switch: gate on the left, current flows top to bottom."""
    if k <= 0.01: return
    c = ONE if on else DIM
    h = 80 * s
    d.line([cx - 30 * s, cy - h * 0.7, cx - 30 * s, cy + h * 0.7], fill=F(AMBER if on else DIM, k), width=int(7 * s))   # gate plate
    d.line([cx - 150 * s, cy, cx - 30 * s, cy], fill=F(AMBER if on else DIM, k), width=int(5 * s))                       # gate lead
    for i in range(3):                                                                                               # channel
        y0 = cy - h * 0.7 + i * h * 0.5
        d.line([cx - 8 * s, y0, cx - 8 * s, y0 + h * 0.4], fill=F(c, k), width=int(7 * s))
    if on: d.line([cx - 8 * s, cy - h * 0.7, cx - 8 * s, cy + h * 0.7], fill=F(c, k), width=int(7 * s))
    for yy in (cy - h * 0.5, cy + h * 0.5):
        d.line([cx - 8 * s, yy, cx + 40 * s, yy], fill=F(c, k), width=int(5 * s))
    d.line([cx + 40 * s, cy - h * 0.5, cx + 40 * s, cy - h * 1.55], fill=F(c, k), width=int(5 * s))
    d.line([cx + 40 * s, cy + h * 0.5, cx + 40 * s, cy + h * 1.55], fill=F(c, k), width=int(5 * s))

def flow(d, pts, t, col, k=1.0, gap=46, r=6):
    """Moving dots along a polyline (current flowing)."""
    if k <= 0.01: return
    segs, total = [], 0.0
    for a, b in zip(pts, pts[1:]):
        L = math.hypot(b[0] - a[0], b[1] - a[1]); segs.append((a, b, L)); total += L
    off = (t * 120) % gap
    s = off
    while s < total:
        acc = 0.0
        for a, b, L in segs:
            if s <= acc + L:
                u = (s - acc) / L
                dot(d, a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u, r, col, k)
                break
            acc += L
        s += gap

def half_adder(d, x, y, a, b, k=1.0, s=1.0, lbl=True):
    """Inputs at the left (x), XOR on top, AND below. Returns (sum pin, carry pin)."""
    gx = x + 240 * s
    xi, xo = gate(d, "xor", gx, y - 90 * s, int(130 * s), int(96 * s), GATE, 0, a ^ b)
    ai, ao = gate(d, "and", gx, y + 90 * s, int(130 * s), int(96 * s), GATE, 0, a & b)
    ya, yb = y - 40 * s, y + 40 * s
    # wires first, then the gate bodies on top
    wire(d, [(x, ya), (gx - 60 * s, ya), (gx - 60 * s, xi[0][1]), xi[0]], a, k)
    wire(d, [(gx - 60 * s, ya), (gx - 60 * s, ai[0][1]), ai[0]], a, k)
    wire(d, [(x, yb), (gx - 100 * s, yb), (gx - 100 * s, xi[1][1]), xi[1]], b, k)
    wire(d, [(gx - 100 * s, yb), (gx - 100 * s, ai[1][1]), ai[1]], b, k)
    dot(d, gx - 60 * s, ya, 7, ONE if a else OFF, k); dot(d, gx - 100 * s, yb, 7, ONE if b else OFF, k)
    gate(d, "xor", gx, y - 90 * s, int(130 * s), int(96 * s), GATE, k, a ^ b, "XOR" if lbl else None)
    gate(d, "and", gx, y + 90 * s, int(130 * s), int(96 * s), GATE, k, a & b, "AND" if lbl else None)
    wire(d, [xo, (xo[0] + 110 * s, xo[1])], a ^ b, k)
    wire(d, [ao, (ao[0] + 110 * s, ao[1])], a & b, k)
    return (xo[0] + 110 * s, xo[1]), (ao[0] + 110 * s, ao[1])

def fa_block(d, cx, cy, a, b, cin, k=1.0, w=190, h=150, lit=1.0, done=True):
    """Full adder as a box: A and B from the top, carry in from the right, carry out to the left, sum at the bottom."""
    if k <= 0.01: return
    s_, co = a ^ b ^ cin, (a & b) | (cin & (a ^ b))
    x0, y0, x1, y1 = cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2
    d.rounded_rectangle([x0, y0, x1, y1], 16, fill=F(mix(PANEL, GATE, 0.10 + 0.15 * lit * done), k), outline=F(GATE, k), width=4)
    tx(d, cx, cy - 12, "full", 28, TXT, k, "SemiBold"); tx(d, cx, cy + 22, "adder", 28, TXT, k, "SemiBold")
    return s_, co

# ======================= chapter 0 =======================
def s_hook(d, t, dur):
    T = tl(t, dur)
    k = kin(T, 0.2)
    tx(d, 480, 360, "7 + 6 = 13", 110, TXT, k, "Black")
    k2 = kin(T, 2.4)
    S.arrow(d, (480, 450), (480, 560), DIM, 6, k2)
    tx(d, 480, 640, "0111", 80, ONE, k2, "Bold", mono=True)
    tx(d, 480, 720, "+ 0110", 80, ONE, kin(T, 2.8), "Bold", mono=True)
    d.line([300, 775, 660, 775], fill=F(TXT, kin(T, 3.2)), width=4)
    tx(d, 480, 830, "1101", 80, SUM, kin(T, 3.6), "Bold", mono=True)
    # a grid of tiny switches flickering
    k3 = kin(T, 4.4)
    for i in range(10):
        for j in range(7):
            on = (math.sin(i * 1.7 + j * 2.3 + t * 3.1) > 0.1)
            x, y = 1080 + i * 72, 330 + j * 72
            d.rounded_rectangle([x, y, x + 50, y + 50], 8, fill=F(mix(PANEL, ONE, 0.6) if on else PANEL, k3), outline=F(ONE if on else LINE, k3), width=2)
    tx(d, 1404, 860, "billions of tiny switches: on or off", 32, DIM, k3, "Medium")
    S.chrome(d, "", "", "Your computer adds billions of numbers a second. It has no digits, only switches.", t, dur)

def s_myths(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "", "Three myths about computer maths", "True or false? We'll test each one. First, let's build some logic from switches.", t, dur)
    items = [("\"Computers do maths", "in decimal, like us\""), ("\"The answers come from", "a giant table\""), ("\"Adding two numbers", "is instant\"")]
    for i, (a, b) in enumerate(items):
        kk = kin(T, 0.8 + i * 1.6)
        x = 150 + i * 560
        card(d, x, 290, x + 500, 760, AMBER, kk)
        dot(d, x + 250, 390, 50, AMBER, kk); tx(d, x + 250, 390, str(i + 1), 52, BG, kk, "Black")
        tx(d, x + 250, 520, a, 34, TXT, kk, "SemiBold"); tx(d, x + 250, 570, b, 34, TXT, kk, "SemiBold")
        S.pill(d, (x + 250, 680), "true or false?", 26, DIM, kin(T, 1.4 + i * 1.6))

# ======================= 1: switches and gates =======================
def s_switch(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 1 · SWITCHES", "A transistor is a switch", "A voltage on its gate lets current through. High voltage means 1, low means 0.", t, dur)
    for i, on in enumerate((0, 1)):
        kk = kin(T, 0.4 + i * 2.2)
        x = 160 + i * 820
        card(d, x, 260, x + 760, 820, ONE if on else LINE, kk)
        cx, cy = x + 420, 530
        transistor(d, cx, cy, on, kk, 1.3)
        tx(d, cx - 210, cy - 40, "gate", 28, AMBER if on else DIM, kk, "SemiBold")
        tx(d, cx - 210, cy + 40, "high (1)" if on else "low (0)", 30, AMBER if on else DIM, kk, "Bold")
        tx(d, cx + 180, cy - 160, "in", 26, DIM, kk, "Medium", "lm"); tx(d, cx + 180, cy + 160, "out", 26, DIM, kk, "Medium", "lm")
        if on: flow(d, [(cx + 52, cy - 160), (cx + 52, cy + 160)], t, ONE, kin(T, 3.4), 40, 7)
        tx(d, x + 380, 320, "OFF: no current" if not on else "ON: current flows", 36, ONE if on else DIM, kk, "Bold")
        tx(d, x + 380, 770, "reads as 0" if not on else "reads as 1", 32, TXT, kk, "SemiBold")
    S.pill(d, (960, 880 - 40), "simplified symbol", 22, DIM, kin(T, 5.4))

def s_switches(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 1 · SWITCHES", "Two switches make a decision", "In a row, both must be on: that's AND. Side by side, either will do: that's OR.", t, dur)
    # inputs cycle 00, 01, 10, 11
    ph = int(clamp((T - 2.0) / 7.5) * 4) if T > 2.0 else 0
    ph = min(ph, 3)
    a, b = (ph >> 1) & 1, ph & 1
    # AND: series
    k = kin(T, 0.3)
    card(d, 120, 260, 930, 800, GATE, k)
    tx(d, 525, 310, "in a row (series) = AND", 34, TXT, k, "Bold")
    y = 520
    S.line(d, [(190, y), (300, y)], ONE, 5, k)
    switch(d, 300, y, a, k); S.line(d, [(390, y), (480, y)], ONE if a else OFF, 5, k)
    switch(d, 480, y, b, k); S.line(d, [(570, y), (720, y)], ONE if (a and b) else OFF, 5, k)
    lamp(d, 750, y, a and b, k)
    tx(d, 345, y + 60, f"A = {a}", 30, ONE if a else DIM, k, "Bold", mono=True)
    tx(d, 525, y + 60, f"B = {b}", 30, ONE if b else DIM, k, "Bold", mono=True)
    tx(d, 190, y - 40, "power", 24, DIM, k, "Medium", "lm")
    tx(d, 525, 720, f"lamp {'ON' if a and b else 'off'}: both must be 1", 30, AMBER if (a and b) else DIM, k, "SemiBold")
    # OR: parallel
    k2 = kin(T, 1.2)
    card(d, 990, 260, 1800, 800, GATE, k2)
    tx(d, 1395, 310, "side by side (parallel) = OR", 34, TXT, k2, "Bold")
    y1, y2 = 450, 590
    S.line(d, [(1060, 520), (1140, 520), (1140, y1), (1240, y1)], ONE, 5, k2)
    S.line(d, [(1140, 520), (1140, y2), (1240, y2)], ONE, 5, k2)
    switch(d, 1240, y1, a, k2); switch(d, 1240, y2, b, k2)
    S.line(d, [(1330, y1), (1440, y1), (1440, y2), (1330, y2)], ONE if a else OFF, 5, k2)
    if b: S.line(d, [(1330, y2), (1440, y2), (1440, 520)], ONE, 5, k2)
    S.line(d, [(1440, 520), (1590, 520)], ONE if (a or b) else OFF, 5, k2)
    lamp(d, 1620, 520, a or b, k2)
    tx(d, 1285, y1 - 40, f"A = {a}", 28, ONE if a else DIM, k2, "Bold", mono=True)
    tx(d, 1285, y2 + 44, f"B = {b}", 28, ONE if b else DIM, k2, "Bold", mono=True)
    tx(d, 1395, 720, f"lamp {'ON' if a or b else 'off'}: either can be 1", 30, AMBER if (a or b) else DIM, k2, "SemiBold")
    S.pill(d, (960, 860 - 20), "idea only: real chips use pairs of transistors (CMOS)", 22, DIM, kin(T, 5.0))

def s_gates(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 1 · SWITCHES", "Logic gates", "Engineers draw these little switch circuits as gates. Four of them are all we need today.", t, dur)
    specs = [("not", "NOT", "flips it", ["A", "out"], [(0, 1), (1, 0)]),
             ("and", "AND", "both 1", ["A", "B", "out"], [(0, 0, 0), (0, 1, 0), (1, 0, 0), (1, 1, 1)]),
             ("or", "OR", "either 1", ["A", "B", "out"], [(0, 0, 0), (0, 1, 1), (1, 0, 1), (1, 1, 1)]),
             ("xor", "XOR", "one or the other, not both", ["A", "B", "out"], [(0, 0, 0), (0, 1, 1), (1, 0, 1), (1, 1, 0)])]
    hi = int(t * 1.2) % 4
    for i, (kind, name, sub, heads, rows) in enumerate(specs):
        kk = kin(T, 0.4 + i * 1.3)
        x = 110 + i * 430
        card(d, x, 250, x + 400, 860, AMBER if kind == "xor" else GATE, kk)
        tx(d, x + 200, 300, name, 44, AMBER if kind == "xor" else TXT, kk, "Black")
        for j, ln in enumerate(style.wrap(sub, 16)): tx(d, x + 200, 350 + j * 34, ln, 26, DIM, kk, "Medium")
        gx, gy = x + 135, 470
        ins, out = gate(d, kind, gx, gy, 130, 96, GATE, 0)
        for p in ins: wire(d, [(p[0] - 60, p[1]), p], 1, kk, 4, DIM)
        gate(d, kind, gx, gy, 130, 96, GATE, kk)
        wire(d, [out, (out[0] + 50, out[1])], 1, kk, 4, DIM)
        r = hi % len(rows)
        table(d, x + 200 - len(heads) * 37, 570, heads, rows, r, kk, 74, 48, 28)

def s_xor(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 1 · SWITCHES", "Gates from gates", "XOR can be built from the others: (A OR B) AND NOT (A AND B). Every gate is a few transistors.", t, dur)
    ph = min(3, int(t * 0.9) % 4)
    a, b = (ph >> 1) & 1, ph & 1
    k = kin(T, 0.3)
    xA, yA, yB = 230, 420, 620
    oi, oo = gate(d, "or", 560, 400, 130, 96, GATE, 0)
    ai, ao = gate(d, "and", 560, 640, 130, 96, GATE, 0)
    ni, no = gate(d, "not", 830, 640, 120, 80, GATE, 0)
    fi, fo = gate(d, "and", 1120, 520, 140, 110, GATE, 0)
    wire(d, [(xA, yA), (420, yA), (420, oi[0][1]), oi[0]], a, k)
    wire(d, [(420, yA), (420, ai[0][1]), ai[0]], a, k)
    wire(d, [(xA, yB), (470, yB), (470, oi[1][1]), oi[1]], b, k)
    wire(d, [(470, yB), (470, ai[1][1]), ai[1]], b, k)
    dot(d, 420, yA, 7, ONE if a else OFF, k); dot(d, 470, yB, 7, ONE if b else OFF, k)
    o1, a1 = a | b, a & b
    wire(d, [oo, (1040, oo[1]), (1040, fi[0][1]), fi[0]], o1, k)
    wire(d, [ao, ni[0]], a1, k)
    wire(d, [no, (1040, no[1]), (1040, fi[1][1]), fi[1]], 1 - a1, k)
    gate(d, "or", 560, 400, 130, 96, GATE, k, o1, "OR")
    gate(d, "and", 560, 640, 130, 96, GATE, k, a1, "AND")
    gate(d, "not", 830, 640, 120, 80, GATE, k, 1 - a1)
    gate(d, "and", 1120, 520, 140, 110, GATE, k, a ^ b, "AND")
    wire(d, [fo, (fo[0] + 90, fo[1])], a ^ b, k)
    bit(d, xA - 50, yA, a, k); tx(d, xA - 110, yA, "A", 34, TXT, k, "Bold")
    bit(d, xA - 50, yB, b, k); tx(d, xA - 110, yB, "B", 34, TXT, k, "Bold")
    bit(d, fo[0] + 130, fo[1], a ^ b, k, 50, SUM if a ^ b else DIM)
    tx(d, fo[0] + 130, fo[1] - 70, "XOR", 30, AMBER, k, "Bold")
    k2 = kin(T, 4.0)
    card(d, 1480, 700, 1800, 840, CYAN, k2)
    tx(d, 1640, 745, "each gate:", 28, DIM, k2, "Medium")
    tx(d, 1640, 795, "a few transistors", 32, CYAN, k2, "Bold")

# ======================= 2: myth 1 (decimal) =======================
def s_binary(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 2 · MYTH 1", "\"Computers do maths in decimal\"", "With only on and off, each column is worth double the one to its right: 1, 2, 4, 8.", t, dur)
    k = kin(T, 0.3)
    # decimal place values
    card(d, 160, 260, 860, 560, LINE, k)
    tx(d, 510, 305, "decimal: ten digits", 32, DIM, k, "SemiBold")
    for i, (pv, dig) in enumerate([("100", "0"), ("10", "1"), ("1", "3")]):
        x = 310 + i * 200
        tx(d, x, 380, pv, 30, DIM, k, "Medium")
        tx(d, x, 470, dig, 80, TXT, k, "Bold", mono=True)
    # binary place values
    k2 = kin(T, 1.6)
    card(d, 960, 260, 1760, 560, ONE, k2)
    tx(d, 1360, 305, "binary: two digits, 0 and 1", 32, ONE, k2, "SemiBold")
    bb = bits(13)
    for i, (pv, v) in enumerate(zip([8, 4, 2, 1], bb)):
        x = 1090 + i * 180
        kk = kin(T, 2.2 + i * 0.5)
        tx(d, x, 380, str(pv), 32, AMBER, kk, "Bold")
        bit(d, x, 470, v, kk, 64)
    k3 = kin(T, 4.6)
    card(d, 160, 620, 1760, 800, AMBER, k3)
    tx(d, 960, 670, "1101 in binary  =  8 + 4 + 0 + 1  =  13", 46, TXT, k3, "Bold")
    tx(d, 960, 745, "the same number, just written with two symbols", 30, DIM, kin(T, 5.6), "Medium")

def s_count(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 2 · MYTH 1", "Counting with four switches", "Four bits count from 0 to 15. A 64-bit processor handles numbers up to about 18 quintillion.", t, dur)
    k = kin(T, 0.3)
    n = int(clamp((T - 0.8) / 6.0) * 15.999)
    bb = bits(n)
    for i, v in enumerate(bb):
        x = 360 + i * 210
        lamp(d, x, 470, v, k, 54)
        tx(d, x, 580, str([8, 4, 2, 1][i]), 34, AMBER, k, "Bold")
        tx(d, x, 360, str(v), 56, ONE if v else DIM, k, "Bold", mono=True)
    card(d, 1240, 330, 1760, 610, ONE, k)
    tx(d, 1500, 390, "decimal value", 30, DIM, k, "Medium")
    tx(d, 1500, 500, str(n), 130, TXT, k, "Black", mono=True)
    k2 = kin(T, 7.0)
    card(d, 250, 680, 1760, 820, AMBER, k2)
    tx(d, 1005, 725, "4 bits: 16 values (0 to 15)   ·   64 bits: 2⁶⁴ values", 36, TXT, k2, "SemiBold")
    tx(d, 1005, 780, "≈ 18,446,744,073,709,551,616", 32, AMBER, k2, "Bold", mono=True)

def s_rules(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 2 · MYTH 1", "Adding in binary: four rules", "Same idea as school: add a column, write a digit, carry the rest. In binary, 1 + 1 = 10.", t, dur)
    k = kin(T, 0.3)
    # decimal column add, carry
    card(d, 140, 260, 760, 820, LINE, k)
    tx(d, 450, 305, "school method (decimal)", 30, DIM, k, "SemiBold")
    tx(d, 560, 420, "47", 90, TXT, k, "Bold", mono=True)
    tx(d, 560, 530, "+38", 90, TXT, k, "Bold", mono=True)
    d.line([360, 595, 660, 595], fill=F(TXT, k), width=4)
    kc = kin(T, 1.6)
    tx(d, 560 - 27, 350, "1", 40, CARRY, kc, "Bold", mono=True)
    tx(d, 560, 665, "85", 90, SUM, kin(T, 2.2), "Bold", mono=True)
    tx(d, 450, 770, "7 + 8 = 15: write 5, carry 1", 30, CARRY, kc, "SemiBold")
    rows = [("0 + 0", "0", None, 3.0), ("0 + 1", "1", None, 3.8), ("1 + 0", "1", None, 4.6), ("1 + 1", "10", "write 0, carry 1", 5.4), ("1 + 1 + 1", "11", "write 1, carry 1", 7.0)]
    for i, (a, b, note, st) in enumerate(rows):
        kk = kin(T, st)
        y = 270 + i * 110
        c = CARRY if note else ONE
        card(d, 840, y, 1780, y + 92, c, kk)
        tx(d, 890, y + 46, a, 40, TXT, kk, "Bold", "lm", mono=True)
        tx(d, 1200, y + 46, "=  " + b, 40, SUM, kk, "Bold", "lm", mono=True)
        if note: tx(d, 1740, y + 46, note, 30, CARRY, kk, "SemiBold", "rm")
    S.pill(d, (1310, 850), "the last one happens when a carry comes in", 22, DIM, kin(T, 7.4))

def s_verdict1(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 2 · MYTH 1", "Do computers do maths in decimal?", "No. Inside, numbers are binary. Decimal digits are made only for your screen.", t, dur)
    cols = [("inside:", "binary, 1s and 0s as voltages", ONE, True), ("your screen:", "converted to decimal for you", AMBER, False), ("even decimal formats:", "stored as bits", DIM, False)]
    for i, (a, b, c, ok) in enumerate(cols):
        kk = kin(T, 0.4 + i * 1.2)
        x = 180 + i * 540
        card(d, x, 290, x + 480, 620, c, kk)
        tx(d, x + 240, 360, a, 38, c, kk)
        for j, ln in enumerate(style.wrap(b, 20)): tx(d, x + 240, 450 + j * 50, ln, 34, TXT, kk, "SemiBold")
        if ok: check(d, x + 430, 330, 18, GREEN, kin(T, 1.0 + i * 1.2), 6)
    stamp(d, 960, 760, "MYTH 1: FALSE", RED, kin(T, 5.0, 0.4), 56)

# ======================= 3: myth 2 (giant table) =======================
def s_table(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 3 · MYTH 2", "\"The answers come from a giant table\"", "A table of every 64-bit sum would need about 340 trillion trillion trillion rows. Impossible.", t, dur)
    k = kin(T, 0.3)
    # a scrolling table
    card(d, 140, 260, 760, 820, LINE, k)
    tx(d, 450, 305, "a table of every answer?", 30, DIM, k, "SemiBold")
    off = (t * 90) % 50
    for i in range(10):
        y = 360 + i * 50 - off
        if y < 345 or y > 770: continue
        n = int(t * 1.8) + i
        a, b = (n * 37) % 256, (n * 91) % 256
        tx(d, 450, y, f"{a:3d} + {b:3d} = {a + b:3d}", 30, TXT if i % 2 else DIM, k, "Medium", mono=True)
    tx(d, 450, 790, "...", 34, DIM, k)
    rows = [("8-bit + 8-bit", "2¹⁶ = 65,536 rows", ONE, 1.6), ("32-bit + 32-bit", "2⁶⁴ ≈ 18 quintillion rows", AMBER, 3.0), ("64-bit + 64-bit", "2¹²⁸ ≈ 3.4 × 10³⁸ rows", RED, 4.4)]
    for i, (a, b, c, st) in enumerate(rows):
        kk = kin(T, st)
        y = 270 + i * 140
        card(d, 840, y, 1780, y + 118, c, kk)
        tx(d, 880, y + 40, a, 30, DIM, kk, "Medium", "lm")
        tx(d, 880, y + 84, b, 38, c, kk, "Bold", "lm")
    k4 = kin(T, 6.2)
    card(d, 840, 700, 1780, 820, GREEN, k4)
    tx(d, 1310, 760, "instead: a tiny circuit for ONE column, repeated", 32, GREEN, k4, "SemiBold")

def s_half(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 3 · MYTH 2", "The half adder: two gates", "XOR gives the sum digit. AND gives the carry. That's one column of addition.", t, dur)
    ph = 0 if T < 2.0 else min(3, int((T - 2.0) / 1.7))
    a, b = (ph >> 1) & 1, ph & 1
    k = kin(T, 0.3)
    x0, y0 = 260, 540
    sp, cp = half_adder(d, x0, y0, a, b, k, 1.25)
    bit(d, x0 - 50, y0 - 50, a, k); tx(d, x0 - 110, y0 - 50, "A", 34, TXT, k)
    bit(d, x0 - 50, y0 + 50, b, k); tx(d, x0 - 110, y0 + 50, "B", 34, TXT, k)
    bit(d, sp[0] + 40, sp[1], a ^ b, k, 48, SUM if a ^ b else DIM); tx(d, sp[0] + 110, sp[1], "sum", 32, SUM, k, "Bold", "lm")
    bit(d, cp[0] + 40, cp[1], a & b, k, 48, CARRY if a & b else DIM); tx(d, cp[0] + 110, cp[1], "carry", 32, CARRY, k, "Bold", "lm")
    table(d, 1380, 330, ["A", "B", "carry", "sum"], [(0, 0, 0, 0), (0, 1, 0, 1), (1, 0, 0, 1), (1, 1, 1, 0)], ph if T >= 2.0 else None,
          kin(T, 1.0), 96, 62, 34, [TXT, TXT, CARRY, SUM])
    tx(d, 1572, 700, f"{a} + {b} = {(a & b)}{a ^ b}" if T >= 2.0 else "", 44, AMBER, kin(T, 2.0), "Bold", mono=True)
    tx(d, 1572, 760, "(carry, sum)", 26, DIM, kin(T, 2.0), "Medium")

def s_full(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 3 · MYTH 2", "The full adder: add the carry too", "Two half adders and an OR gate add A, B and the carry coming in from the column to the right.", t, dur)
    a, b, c = (1, 1, 1) if T > 5.0 else ((1, 1, 0) if T > 2.5 else (1, 0, 0))
    k = kin(T, 0.3)
    s = 0.85
    # half adder 1: A + B
    x0, y0 = 250, 430
    sp1, cp1 = half_adder(d, x0, y0, a, b, k, s, False)
    # half adder 2: (A xor B) + Cin
    x1, y1 = sp1[0] + 30, 690
    s1 = a ^ b
    wire(d, [sp1, (x1, sp1[1]), (x1, y1 - 40 * s)], s1, k)
    wire(d, [(120, 820), (x1 - 30, 820), (x1 - 30, y1 + 40 * s), (x1, y1 + 40 * s)], c, k)
    sp2, cp2 = half_adder(d, x1, y1, s1, c, k, s, False)
    c2 = s1 & c
    # OR the two carries
    ox, oy = 1380, 520
    oi, oo = gate(d, "or", ox, oy, 130, 96, GATE, 0)
    wire(d, [cp1, (ox - 60, cp1[1]), (ox - 60, oi[0][1]), oi[0]], a & b, k)
    wire(d, [cp2, (ox - 20, cp2[1]), (ox - 20, oi[1][1]), oi[1]], c2, k)
    cout = (a & b) | c2
    gate(d, "or", ox, oy, 130, 96, GATE, k, cout, "OR")
    wire(d, [oo, (oo[0] + 70, oo[1])], cout, k)
    ssum = s1 ^ c
    bit(d, x0 - 50, y0 - 40 * s, a, k, 40); tx(d, x0 - 110, y0 - 40 * s, "A", 32, TXT, k)
    bit(d, x0 - 50, y0 + 40 * s, b, k, 40); tx(d, x0 - 110, y0 + 40 * s, "B", 32, TXT, k)
    tx(d, 130, 780, "carry in", 26, CARRY, k, "SemiBold", "lm")
    bit(d, 96, 820, c, k, 36, CARRY if c else DIM)
    bit(d, sp2[0] + 40, sp2[1], ssum, k, 44, SUM if ssum else DIM); tx(d, sp2[0] + 100, sp2[1], "sum", 30, SUM, k, "Bold", "lm")
    bit(d, oo[0] + 110, oo[1], cout, k, 44, CARRY if cout else DIM); tx(d, oo[0] + 110, oo[1] - 64, "carry out", 28, CARRY, k, "Bold")
    tx(d, 600, 290, "half adder", 24, DIM, k, "Medium"); tx(d, x1 + 300, y1 + 150, "half adder", 24, DIM, k, "Medium")
    k2 = kin(T, 5.4)
    card(d, 1390, 700, 1800, 840, AMBER, k2)
    tx(d, 1595, 745, f"{a} + {b} + {c} = {cout}{ssum}", 40, AMBER, k2, "Bold", mono=True)
    tx(d, 1595, 800, "a few dozen transistors", 26, DIM, k2, "Medium")

def s_verdict2(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 3 · MYTH 2", "Does the computer look up the answer?", "No giant table. A few gates per column, copied once for every bit.", t, dur)
    k = kin(T, 0.4)
    card(d, 240, 280, 900, 640, RED, k)
    tx(d, 570, 350, "one giant table", 40, RED, k)
    tx(d, 570, 420, "far too big to build", 32, TXT, k, "SemiBold")
    cross(d, 570, 545, 60, RED, kin(T, 1.4), 12)
    k2 = kin(T, 2.2)
    card(d, 1020, 280, 1680, 640, GREEN, k2)
    tx(d, 1350, 350, "a few gates per bit", 40, GREEN, k2)
    tx(d, 1350, 420, "the same circuit, repeated", 32, TXT, k2, "SemiBold")
    check(d, 1350, 545, 50, GREEN, kin(T, 3.0), 12)
    S.pill(d, (960, 690), "some chips (FPGAs) use tiny tables for a few bits at a time, never one giant one", 22, DIM, kin(T, 3.6))
    stamp(d, 960, 800, "MYTH 2: FALSE", RED, kin(T, 4.6, 0.4), 56)

# ======================= 4: chain of adders =======================
def chain(d, T, t, a, b, cin0=0, k=1.0, y=520, start=1.2, step=1.2, invert=False, labels=True):
    """Four full adders in a row (bit 3 on the left, bit 0 on the right). The carry ripples right to left."""
    sums, cins, cout = ripple(a, b, cin0)
    ab, bb = bits(a), bits(b)
    xs = [420 + i * 330 for i in range(4)]             # column x for bit 3..0
    for col in range(4):
        i = 3 - col                                    # bit index
        x = xs[col]
        ready = kin(T, start + i * step, 0.4)          # this column finishes when its carry arrives
        ai, bi, ci = ab[col], bb[col], cins[i]
        fa_block(d, x, y, ai, bi, ci, k, lit=ready)
        # inputs from the top
        wire(d, [(x - 45, y - 190), (x - 45, y - 75)], ai, k)
        wire(d, [(x + 45, y - 190), (x + 45, y - 75)], bi, k)
        bit(d, x - 45, y - 225, ai, k, 38); bit(d, x + 45, y - 225, bi, k, 38)
        # carry in from the right
        xr = x + 165 if col == 3 else x + 330 - 95
        wire(d, [(xr, y), (x + 95, y)], ci if (i == 0 or T > start + (i - 1) * step + 0.4) else 0, k,
             col=(CARRY if ci and (i == 0 or T > start + (i - 1) * step + 0.4) else OFF))
        # sum out at the bottom
        sv = sums[col]
        wire(d, [(x, y + 75), (x, y + 150)], sv if ready > 0.5 else 0, k, col=(SUM if (sv and ready > 0.5) else OFF))
        bit(d, x, y + 195, sv, k * ready, 48, SUM if sv else DIM)
        if labels: tx(d, x, y - 290, f"bit {i}", 26, DIM, k, "Medium")
    # carry out on the far left
    done = kin(T, start + 3 * step + 0.4, 0.4)
    wire(d, [(xs[0] - 95, y), (xs[0] - 190, y)], cout if done > 0.5 else 0, k, col=(CARRY if (cout and done > 0.5) else OFF))
    bit(d, xs[0] - 230, y, cout, k * done, 40, CARRY if cout else DIM)
    tx(d, xs[0] - 230, y - 95, "carry out", 24, CARRY, k * done, "SemiBold")
    return sums, cout, done

def s_chain(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 4 · A CHAIN OF ADDERS", "Four columns: 7 + 6", "Line up one full adder per bit. Each column's carry feeds the next one to the left.", t, dur)
    k = kin(T, 0.3)
    sums, cout, done = chain(d, T, t, 7, 6, 0, k, 520, 1.6, 1.4)
    tx(d, 1530, 280, "A = 0111 (7)", 28, ONE, k, "Bold", "lm", mono=True)
    tx(d, 1530, 320, "B = 0110 (6)", 28, ONE, k, "Bold", "lm", mono=True)
    k2 = kin(T, 7.6)
    card(d, 560, 800, 1360, 870 + 10, SUM, k2)
    tx(d, 960, 840, "sum = 1101 = 13", 40, SUM, k2, "Bold", mono=True)

def s_overflow(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 4 · A CHAIN OF ADDERS", "Run out of columns: 15 + 1 = 0?", "Four bits can't hold 16. The carry falls off the end, and the processor flags it.", t, dur)
    k = kin(T, 0.3)
    sums, cout, done = chain(d, T, t, 15, 1, 0, k, 520, 1.2, 1.3)
    tx(d, 1530, 280, "A = 1111 (15)", 28, ONE, k, "Bold", "lm", mono=True)
    tx(d, 1530, 320, "B = 0001 (1)", 28, ONE, k, "Bold", "lm", mono=True)
    k2 = kin(T, 7.0)
    ring(d, 190, 520, 48, RED, k2, 5)
    card(d, 300, 770, 1100, 855, RED, k2)
    tx(d, 700, 812, "4-bit answer: 0000, plus a carry flag", 32, RED, k2, "SemiBold")
    k3 = kin(T, 8.0)
    card(d, 1160, 770, 1780, 855, AMBER, k3)
    tx(d, 1470, 812, "programs can check that flag", 30, AMBER, k3, "SemiBold")

def s_subtract(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 4 · A CHAIN OF ADDERS", "The same adder subtracts", "To do 7 − 6, flip every bit of 6 and add 1. That's two's complement. Drop the final carry: 0001.", t, dur)
    k = kin(T, 0.3)
    # left: the recipe
    card(d, 120, 260, 760, 830, AMBER, k)
    tx(d, 440, 300, "7 − 6 = 7 + (flip 6) + 1", 32, AMBER, k, "Bold")
    rows = [("6", "0110", DIM, 0.8), ("flip bits (NOT)", "1001", ONE, 2.0), ("carry in = 1", "+ 1", CARRY, 3.2)]
    for i, (a, b, c, st) in enumerate(rows):
        kk = kin(T, st)
        y = 390 + i * 100
        tx(d, 170, y, a, 30, c, kk, "SemiBold", "lm")
        tx(d, 710, y, b, 48, c, kk, "Bold", "rm", mono=True)
    k2 = kin(T, 4.4)
    tx(d, 170, 700, "7", 30, DIM, k2, "SemiBold", "lm")
    tx(d, 710, 700, "0111", 48, ONE, k2, "Bold", "rm", mono=True)
    # right: the addition
    k3 = kin(T, 4.8)
    card(d, 840, 260, 1780, 830, SUM, k3)
    tx(d, 1500, 380, "0111", 70, ONE, k3, "Bold", "rm", mono=True)
    tx(d, 1500, 470, "+ 1001", 70, ONE, k3, "Bold", "rm", mono=True)
    tx(d, 1500, 560, "+    1", 70, CARRY, k3, "Bold", "rm", mono=True)
    d.line([1060, 615, 1520, 615], fill=F(TXT, k3), width=4)
    k4 = kin(T, 6.2)
    tx(d, 1500, 680, "0001", 70, SUM, k4, "Bold", "rm", mono=True)
    tx(d, 1300, 680, "1", 70, RED, k4 * 0.55, "Bold", "rm", mono=True)
    d.line([1258, 650, 1300, 710], fill=F(RED, k4), width=5)
    tx(d, 1600, 680, "= 1", 50, SUM, kin(T, 7.0), "Bold", "lm")
    tx(d, 1310, 770, "dropped carry (crossed out), answer 0001", 26, DIM, kin(T, 7.0), "Medium")

# ======================= 5: myth 3 (instant) =======================
def s_delay(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 5 · MYTH 3", "\"Adding two numbers is instant\"", "Every gate takes a moment to switch: in modern chips, a tiny fraction of a nanosecond. Not zero.", t, dur)
    k = kin(T, 0.3)
    # a NOT gate with input and output traces
    gi, go = gate(d, "not", 260, 420, 150, 110, GATE, 0)
    flip = T > 3.0
    outv = 1 if T < 4.2 else 0
    wire(d, [(140, 420), gi[0]], 1 if flip else 0, k)
    gate(d, "not", 260, 420, 150, 110, GATE, k, outv)
    wire(d, [go, (go[0] + 90, 420)], outv, k)
    tx(d, 140, 350, "in", 28, DIM, k, "Medium"); tx(d, go[0] + 80, 350, "out", 28, DIM, k, "Medium")
    # timing diagram
    x0, x1 = 700, 1760
    k2 = kin(T, 0.8)
    def trace(y, t_edge, high_first, col, lab):
        xe = x0 + (x1 - x0) * t_edge
        lo, hi = y + 50, y - 50
        a, b = (hi, lo) if high_first else (lo, hi)
        d.line([(x0, a), (xe, a), (xe, b), (x1, b)], fill=F(col, k2), width=5)
        tx(d, x0 - 20, y, lab, 30, col, k2, "Bold", "rm")
    trace(370, 0.35, False, ONE, "in")
    trace(570, 0.55, True, SUM, "out")
    k3 = kin(T, 4.6)
    xa, xb = x0 + (x1 - x0) * 0.35, x0 + (x1 - x0) * 0.55
    for xx in (xa, xb): d.line([xx, 300, xx, 660], fill=F(mix(BG, AMBER, 0.6), k3), width=2)
    S.arrow(d, (xa, 690), (xb, 690), AMBER, 4, k3)
    tx(d, (xa + xb) / 2, 730, "gate delay", 32, AMBER, k3, "Bold")
    S.pill(d, (1230, 820), "delay hugely exaggerated", 22, DIM, kin(T, 1.6))
    k4 = kin(T, 6.2)
    card(d, 160, 640, 600, 820, AMBER, k4)
    tx(d, 380, 690, "transistors need time", 28, TXT, k4, "SemiBold")
    tx(d, 380, 740, "to charge the wires", 28, TXT, k4, "SemiBold")
    tx(d, 380, 785, "they drive", 28, DIM, k4, "Medium")

def s_ripple(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 5 · MYTH 3", "The ripple problem", "In a chain, the top column may wait for a carry from the bottom one. At 64 bits, that's slow.", t, dur)
    k = kin(T, 0.3)
    # 64 little columns with a carry racing through them
    n = 64
    x0, y0, cw = 150, 330, 25.5
    u = clamp((T - 1.0) / 5.0)
    reached = int(u * n)
    for i in range(n):
        x = x0 + (n - 1 - i) * cw
        lit = i < reached
        d.rectangle([x, y0, x + cw - 5, y0 + 90], fill=F(mix(PANEL, CARRY, 0.7) if lit else PANEL, k), outline=F(LINE, k), width=1)
    tx(d, x0 + n * cw - 10, y0 + 130, "bit 0", 24, DIM, k, "Medium", "rm"); tx(d, x0, y0 + 130, "bit 63", 24, DIM, k, "Medium", "lm")
    tx(d, 960, y0 - 30, "worst case: 1111...1 + 1, the carry crosses every column", 28, CARRY, k, "SemiBold")
    # timing bars
    k2 = kin(T, 6.4)
    sc = 1.9
    card(d, 150, 560, 1780, 830, AMBER, k2)
    tx(d, 190, 610, "example: 10 ps per column", 28, DIM, k2, "Medium", "lm")
    d.rectangle([190, 650, 190 + 640 * sc * kin(T, 6.6, 1.0), 700], fill=F(mix(PANEL, RED, 0.75), k2))
    tx(d, 1770 - 20, 610, "64 columns ≈ 640 ps", 30, RED, kin(T, 7.0), "Bold", "rm")
    d.rectangle([190, 730, 190 + 250 * sc, 780], fill=F(mix(PANEL, GREEN, 0.75), kin(T, 7.6)))
    tx(d, 210 + 250 * sc, 755, "one clock tick at 4 GHz = 250 ps", 30, GREEN, kin(T, 7.6), "Bold", "lm")

def s_lookahead(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 5 · MYTH 3", "The fix: look ahead", "Each column says at once whether it makes a carry or passes one on. Carries are then worked out in parallel.", t, dur)
    k = kin(T, 0.3)
    card(d, 140, 260, 900, 560, AMBER, k)
    tx(d, 520, 305, "each column, straight away:", 30, DIM, k, "SemiBold")
    tx(d, 180, 380, "generate", 40, CARRY, k, "Bold", "lm"); tx(d, 870, 380, "A AND B", 32, TXT, k, "Bold", "rm", mono=True)
    tx(d, 180, 425, "both 1: makes a carry", 26, DIM, k, "Medium", "lm")
    tx(d, 180, 490, "propagate", 40, ONE, kin(T, 1.0), "Bold", "lm"); tx(d, 870, 490, "A XOR B", 32, TXT, kin(T, 1.0), "Bold", "rm", mono=True)
    tx(d, 180, 535, "one 1: passes a carry on", 26, DIM, kin(T, 1.0), "Medium", "lm")
    # a tree combining 8 columns in 3 levels
    k2 = kin(T, 2.2)
    xs = [1040 + i * 96 for i in range(8)]
    ys = [320, 450, 580, 710]
    for i, x in enumerate(xs):
        d.rounded_rectangle([x - 30, ys[0] - 26, x + 30, ys[0] + 26], 8, fill=F(PANEL, k2), outline=F(LINE, k2), width=2)
        tx(d, x, ys[0], f"b{7 - i}", 22, DIM, k2, "SemiBold")
    for lev in range(3):
        kk = kin(T, 3.0 + lev * 1.2)
        span = 2 ** lev
        for i in range(8):
            x = xs[i]
            dot(d, x, ys[lev + 1], 12, AMBER, kk)
            S.line(d, [(x, ys[lev] + (26 if lev == 0 else 12)), (x, ys[lev + 1] - 12)], mix(BG, AMBER, 0.6), 2, kk)
            j = i + span
            if j < 8: S.line(d, [(xs[j], ys[lev] + (26 if lev == 0 else 12)), (x + 6, ys[lev + 1] - 10)], AMBER, 3, kk)
        tx(d, 1830, ys[lev + 1], f"level {lev + 1}", 24, AMBER, kk, "SemiBold", "rm")
    k3 = kin(T, 6.6)
    card(d, 140, 620, 900, 830, GREEN, k3)
    tx(d, 520, 670, "8 bits: 3 levels, not 8 steps", 32, GREEN, k3, "SemiBold")
    tx(d, 520, 725, "64 bits: about 6 levels", 32, GREEN, k3, "SemiBold")
    tx(d, 520, 785, "cost: many more gates", 26, DIM, k3, "Medium")
    S.pill(d, (1380, 820), "a prefix-tree idea, simplified", 22, DIM, kin(T, 4.0))

def s_verdict3(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 5 · MYTH 3", "Is adding instant?", "No, but it's fast enough: a fast adder usually finishes within a single clock tick.", t, dur)
    rows = [("every gate", "takes a moment", AMBER, 0.6), ("a simple chain", "waits for carries", RED, 2.0), ("fast adders", "look ahead, in one tick", GREEN, 3.4)]
    for i, (a, b, c, st) in enumerate(rows):
        kk = kin(T, st)
        card(d, 260, 280 + i * 140, 1660, 390 + i * 140, c, kk)
        tx(d, 310, 335 + i * 140, a, 38, TXT, kk, "SemiBold", "lm")
        tx(d, 1610, 335 + i * 140, b, 38, c, kk, "Bold", "rm")
    stamp(d, 960, 790, "MYTH 3: FALSE", RED, kin(T, 5.0, 0.4), 56)

# ======================= scorecard, recap, end =======================
def s_score(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "", "Scorecard", "", t, dur)
    rows = [("\"Computers do maths in decimal\"", "FALSE", RED, "inside it's all binary; decimal is only for display"),
            ("\"The answers come from a giant table\"", "FALSE", RED, "a few gates per column, repeated for every bit"),
            ("\"Adding two numbers is instant\"", "FALSE", RED, "gates take time; clever adders hide it in one tick")]
    for i, (a, v, c, sub) in enumerate(rows):
        kk = kin(T, 0.4 + i * 1.8)
        y = 270 + i * 190
        card(d, 160, y, 1760, y + 160, c, kk)
        tx(d, 210, y + 55, a, 38, TXT, kk, "SemiBold", "lm")
        tx(d, 210, y + 112, sub, 28, DIM, kk, "Medium", "lm")
        S.pill(d, (1620, y + 80), v, 32, c, kin(T, 1.0 + i * 1.8))

def s_recap(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "RECAP", "How a computer adds", "Switches make gates, bits make numbers, two gates add a column, a chain adds the rest.", t, dur)
    steps = [("Switches", "transistors, on or off", ONE), ("Gates", "AND, OR, NOT, XOR", GATE), ("Binary", "1 + 1 = 10", AMBER),
             ("Adders", "half, then full", SUM), ("A chain", "carries ripple, or look ahead", CARRY)]
    for i, (a, b, c) in enumerate(steps):
        k = kin(T, 0.4 + i * 1.1); x = 110 + i * 345
        card(d, x, 300, x + 300, 700, c, k)
        dot(d, x + 150, 385, 44, c, k); tx(d, x + 150, 385, str(i + 1), 44, BG, k)
        tx(d, x + 150, 490, a, 40, TXT, k)
        for j, ln in enumerate(style.wrap(b, 15)): tx(d, x + 150, 560 + j * 40, ln, 29, DIM, k)
        if i < 4: S.arrow(d, (x + 304, 500), (x + 341, 500), TXT, 4, kin(T, 1.2 + i * 1.1))

def s_end(d, t, dur):
    T = tl(t, dur)
    k = kin(T, 0.3, 1.0)
    tx(d, W // 2, 400, "NEXT EPISODE", 34, CYAN, k)
    tx(d, W // 2, 500, "How does a pacemaker keep", 68, TXT, k)
    tx(d, W // 2, 590, "a heart beating on time?", 68, TXT, k)
    tx(d, W // 2, 740, "Subscribe so you don't miss it", 36, DIM, kin(T, 2.0, 1.0), "Medium")

SCENES = [("01_hook", s_hook, 8), ("02_myths", s_myths, 8),
          ("03_switch", s_switch, 8), ("04_switches", s_switches, 8), ("05_gates", s_gates, 8), ("06_xor", s_xor, 8),
          ("07_binary", s_binary, 8), ("08_count", s_count, 8), ("09_rules", s_rules, 8), ("10_verdict1", s_verdict1, 8),
          ("11_table", s_table, 8), ("12_half", s_half, 8), ("13_full", s_full, 8), ("14_verdict2", s_verdict2, 8),
          ("15_chain", s_chain, 8), ("16_overflow", s_overflow, 8), ("17_subtract", s_subtract, 8),
          ("18_delay", s_delay, 8), ("19_ripple", s_ripple, 8), ("20_lookahead", s_lookahead, 8), ("21_verdict3", s_verdict3, 8),
          ("22_score", s_score, 8), ("23_recap", s_recap, 8), ("24_end", s_end, 6)]

NARRATION = {
 "01_hook": "Your computer can add billions of numbers every second. But here's the strange part. It has no idea what a number is. There are no digits inside it, no sevens and no sixes. All it has are billions of tiny switches, each one either on or off. So how do switches add seven and six?",
 "02_myths": "Today, we'll test three things a lot of people believe. One: computers do maths in decimal, like we do. Two: the answers come from a giant table, stored somewhere inside the chip. And three: adding two numbers is instant. True or false? First, let's build some logic out of switches.",
 "03_switch": "Step one: switches. A processor is built from transistors, and for our purposes, a transistor is a switch, controlled by a voltage. Put a low voltage on its gate, and no current flows. Put a high voltage on it, and current flows through. Engineers call high voltage a one, and low voltage a zero. That's a bit.",
 "04_switches": "Now connect two switches. Put them in a row, one after the other, and the lamp only lights if the first and the second are both on. That's called AND. Put them side by side, and either one is enough to light the lamp. That's called OR. Real chips use pairs of complementary transistors, but the idea is the same.",
 "05_gates": "Engineers draw these little circuits as symbols, called logic gates. NOT flips its input, so a one becomes a zero. AND gives a one only when both inputs are one. OR gives a one when either input is one. And XOR, exclusive or, gives a one when exactly one input is one, but not both. Remember that one. It's going to add numbers.",
 "06_xor": "Gates can be built from other gates. Here's XOR, made from an OR, an AND, and a NOT. It says: A or B, but not A and B. Watch it as the inputs change. Only when the inputs are different does the output light up. Each of these gates takes just a few transistors.",
 "07_binary": "Step two. Myth one: computers do maths in decimal, like us. In decimal, each column is worth ten times the one to its right: ones, tens, hundreds. But a switch has only two states. So in binary, each column is worth double: one, two, four, eight. One, one, zero, one in binary means eight, plus four, plus one. Thirteen.",
 "08_count": "Watch four switches count. Zero, one, one zero, one one, and so on, all the way up to one one one one, which is fifteen. Four bits give sixteen different values. A sixty four bit processor works with numbers up to about eighteen quintillion, all as patterns of ones and zeros.",
 "09_rules": "And adding works just like you learned at school. Add a column, write down a digit, and carry the rest to the next column. Seven plus eight is fifteen: write five, carry one. Binary has only four rules. Zero plus zero is zero. Zero plus one is one. One plus zero is one. And one plus one is one zero: write zero, carry one. With a carry coming in, one plus one plus one is one one.",
 "10_verdict1": "So, myth one. Do computers do maths in decimal? No. Inside the processor, numbers are binary, stored as high and low voltages. The decimal digits you see are converted just for your screen. Even the special formats that keep decimal digits store every digit as bits. Verdict: false.",
 "11_table": "Step three. Myth two: the answers come from a giant table. Could a chip just store every answer? For two eight bit numbers, you'd need sixty five thousand rows. That's fine. But for two sixty four bit numbers, you'd need about three hundred and forty trillion trillion trillion rows. No chip could ever hold that. Instead, there's a tiny circuit for one column, repeated.",
 "12_half": "Here it is. It's called a half adder, and it's just two gates. The inputs, A and B, go into an XOR gate and an AND gate at the same time. XOR gives the sum digit. AND gives the carry. Zero plus zero, zero. Zero plus one, one. One plus zero, one. And one plus one: sum zero, carry one. That's exactly the binary rules.",
 "13_full": "But a real column also has to add the carry coming in from the column to its right. So we use a full adder. The first half adder adds A and B. The second adds the carry in. An OR gate combines the two possible carries. One plus one plus one gives sum one, carry one. A full adder takes a few dozen transistors.",
 "14_verdict2": "So, myth two. Does the computer look up the answer in a giant table? No. It uses a few gates per column, and the same little circuit is copied once for every bit. Some programmable chips do use tiny tables for a few bits at a time, but never one giant table of sums. Verdict: false.",
 "15_chain": "Step four: a chain of adders. Line up one full adder for each bit, and connect each carry out to the next column on the left. Let's add seven and six. Bit zero: one plus zero is one. Bit one: one plus one is zero, carry one. Bit two: one plus one plus the carry is one, carry one. Bit three: the carry gives one. The answer: one one zero one. Thirteen.",
 "16_overflow": "But what if we run out of columns? Add fifteen and one in four bits. Every column makes a carry, and it ripples all the way to the left. The four bit answer is zero zero zero zero, with a carry falling off the end. That's called overflow. The processor records it in a flag, so the program can check.",
 "17_subtract": "And here's a neat trick: the same adder can subtract. To work out seven minus six, flip every bit of six with NOT gates, and add one, by setting the first carry in. This is called two's complement. Add it to seven, and you get one zero zero zero one. Drop the carry off the end, and the answer is zero zero zero one. One.",
 "18_delay": "Step five. Myth three: adding two numbers is instant. Every gate takes a moment to respond. When its input changes, the transistors need time to charge and discharge the wires they drive. In modern chips, that delay is a tiny fraction of a nanosecond. Small, but not zero.",
 "19_ripple": "And in a chain, those delays add up. In the worst case, like adding one to a number that's all ones, the carry has to travel through every column, one after another. As an example, if each column took ten picoseconds, sixty four columns would take six hundred and forty. But at four gigahertz, one clock tick is only two hundred and fifty picoseconds.",
 "20_lookahead": "So engineers look ahead. Each column works out two things at once. Generate: if A and B are both one, it definitely makes a carry. Propagate: if exactly one is one, it passes a carry along. Then a tree of logic combines these in parallel. Eight bits take three levels instead of eight steps. Sixty four bits take about six. It costs more gates, but it's much faster.",
 "21_verdict3": "So, myth three. Is adding instant? No. Every gate takes time, and a simple chain has to wait for its carries. But fast adders look ahead, and usually finish within a single clock tick. Many processors can even do several additions in the same tick. Verdict: false, but impressively close.",
 "22_score": "Here's the scorecard. Computers do maths in decimal: false. Inside, it's all binary. The answers come from a giant table: false. It's a few gates per column, repeated. And adding is instant: false. Gates take time, but clever adders hide it inside one clock tick.",
 "23_recap": "Let's recap. Transistors are switches, on or off. Switches make gates: AND, OR, NOT and XOR. Numbers are written in binary, where one plus one is one zero. A half adder and a full adder add one column. And a chain of them adds whole numbers, with carries rippling, or looked ahead.",
 "24_end": "Next episode: how does a pacemaker keep a heart beating on time? Subscribe so you don't miss it.",
}
OUTPUT = "how_computers_add_ep61_narrated.mp4"

def render(name, fn, dur): S.render_to("ep61", name, fn, dur)

if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(S.preview("ep61", SCENES))
