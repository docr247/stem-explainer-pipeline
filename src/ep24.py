"""Tech 101, episode 24: How does a tap-to-pay card or phone (NFC) actually work? Style: paper. Format: myth-buster."""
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
FIELD = S.ACCENT       # the reader's magnetic field
POWER = S.HILITE       # energy / the chip waking up
DATA = S.BLUE          # bits and messages
MYTH = S.BAD           # myths, failures
OK = S.GOOD
SEC = S.EXTRA          # security: keys, codes, tokens
CARD = (70, 96, 160)   # the plastic card
COPPER = (226, 150, 70)
GOLD = (232, 186, 84)
DARK = (58, 58, 76)    # terminal body
SOFT = (232, 224, 210)

# ---------------- timing helpers ----------------
BASE = 12.0
def tl(t, dur): return t * BASE / max(dur, 1e-6)
def kin(T, a, d=0.45): return prog(T, a, a + d)
def drop(T, a, dist=60): return (1 - pop(T, a, a + 0.6)) * dist
def popk(T, a, d=0.55): return pop(T, a, a + d)

# ---------------- drawing helpers ----------------
def coil_pts(x0, y0, x1, y1, turns, gap):
    """A rectangular spiral (the card's antenna), from the outside in."""
    pts = []
    for i in range(turns):
        a = i * gap
        pts += [(x0 + a, y0 + a), (x1 - a, y0 + a), (x1 - a, y1 - a), (x0 + a, y1 - a), (x0 + a, y0 + a + gap)]
    return pts

def bank_card(d, c, w, k=1.0, coil=1.0, chip=1.0, glow=0.0, st=None, col=None, turns=4, number=None):
    """A generic plastic card seen from the front, with an x-ray view of its coil (coil = how much is drawn, 0..1)."""
    st = st or S
    if k <= 0.01: return
    col = col or CARD
    h = w * 0.63
    x0, y0 = c[0] - w / 2, c[1] - h / 2
    st.box(d, (x0, y0, x0 + w, y0 + h), col, None, int(w * 0.06), 0, k)
    if coil > 0.01:
        g = w * 0.035
        pts = coil_pts(x0 + w * 0.05, y0 + w * 0.05, x0 + w - w * 0.05, y0 + h - w * 0.05, turns, g)
        cc = mix(mix(col, COPPER, 0.85), POWER, clamp(glow))
        st.line(d, grow(pts, coil), cc, max(2, int(w / 120)), k)
    if chip > 0.01:
        cx0, cy0 = x0 + w * 0.2, y0 + h * 0.36
        cw, chh = w * 0.15, w * 0.12
        if glow > 0.02:
            st.circle(d, (cx0 + cw / 2, cy0 + chh / 2), w * 0.11 * (0.8 + 0.4 * glow), mix(col, POWER, 0.6 * glow), None, k=k * chip, shadow=False)
        st.box(d, (cx0, cy0, cx0 + cw, cy0 + chh), mix(GOLD, POWER, glow * 0.5), None, int(w * 0.02), 0, k * chip, shadow=False)
        lc = st.fade(mix(GOLD, DARK, 0.45), k * chip)
        d.line([(cx0, cy0 + chh / 2), (cx0 + cw, cy0 + chh / 2)], fill=lc, width=max(1, int(w / 200)))
        d.line([(cx0 + cw / 2, cy0), (cx0 + cw / 2, cy0 + chh)], fill=lc, width=max(1, int(w / 200)))
    if number:
        st.text(d, (x0 + w * 0.08, y0 + h * 0.78), number, int(w * 0.07), mix(col, (255, 255, 255), 0.8), "Bold", "lm", k=k, mono=True)

def terminal(d, x, y, w, k=1.0, screen="", scol=None, st=None, ring=1.0, ssize=None):
    """A generic card terminal: dark body, screen at the top, tap pad below. Returns the pad centre."""
    st = st or S
    h = w * 1.45
    pc = (x + w / 2, y + h * 0.66)
    if k <= 0.01: return pc
    st.box(d, (x, y, x + w, y + h), DARK, None, int(w * 0.08), 0, k)
    st.box(d, (x + w * 0.09, y + w * 0.09, x + w * 0.91, y + w * 0.52), mix(st.PANEL, SOFT, 0.3), None, int(w * 0.04), 0, k, shadow=False)
    if screen:
        st.text(d, (x + w / 2, y + w * 0.305), screen, ssize or int(w * 0.13), scol or st.TXT, "Bold", "mm", k=k)
    st.circle(d, pc, w * 0.3, mix(DARK, (255, 255, 255), 0.08), None, k=k, shadow=False)
    if ring > 0.01:
        st.circle(d, pc, w * 0.3, None, mix(DARK, FIELD, 0.7), max(2, int(w / 60)), k=k * ring)
        st.circle(d, pc, w * 0.22, None, mix(DARK, FIELD, 0.5), max(2, int(w / 80)), k=k * ring)
    return pc

def field_bubble(d, c, k=1.0, n=4, r0=60, dr=50, t=0.0, col=None, st=None, flat=1.0, up_only=False):
    """Nested field loops around a reader pad. A brightness pulse runs outward with time t."""
    st = st or S
    if k <= 0.01: return
    col = col or FIELD
    for i in range(n):
        r = r0 + i * dr
        pulse = 0.5 + 0.5 * math.cos((t * 2.2 - i * 0.9))
        a = (0.25 + 0.55 * pulse) * (1 - i / (n + 1.5))
        a0, a1 = (math.pi, 2 * math.pi) if up_only else (0, 2 * math.pi)
        pts = [(c[0] + r * 1.25 * math.cos(u), c[1] + r * flat * math.sin(u)) for u in np.linspace(a0, a1, 90)]
        st.line(d, pts, mix(st.BG, col, a * k), 4, 1)

def ellipse_ring(d, c, rx, ry, col, width, k, st=None, front=None):
    st = st or S
    pts = [(c[0] + rx * math.cos(u), c[1] + ry * math.sin(u)) for u in np.linspace(0, 2 * math.pi, 120)]
    st.line(d, pts, col, width, k)

def wave(d, x0, x1, y, f, col, width=4, k=1.0, n=600, upto=1.0, st=None):
    """Polyline y + f(u) for u in 0..1 between x0 and x1 (drawn up to `upto`)."""
    st = st or S
    if k <= 0.01: return
    m = max(2, int(n * clamp(upto)))
    pts = [(x0 + (x1 - x0) * i / (n - 1), y + f(i / (n - 1))) for i in range(m)]
    st.line(d, pts, col, width, k)

def gauge(d, c, r, v, k=1.0, col=None, label="", st=None):
    """A dial meter, v 0..1."""
    st = st or S
    if k <= 0.01: return
    col = col or POWER
    st.circle(d, c, r, st.PANEL, None, k=k)
    a0, a1 = math.radians(200), math.radians(-20)
    pts = [(c[0] + r * 0.8 * math.cos(a0 + (a1 - a0) * u), c[1] - r * 0.8 * math.sin(a0 + (a1 - a0) * u)) for u in np.linspace(0, 1, 50)]
    st.line(d, pts, mix(st.PANEL, st.LINE, 0.25), 8, k)
    st.line(d, grow(pts, clamp(v)), col, 8, k)
    a = a0 + (a1 - a0) * clamp(v)
    st.line(d, [c, (c[0] + r * 0.62 * math.cos(a), c[1] - r * 0.62 * math.sin(a))], st.TXT, 6, k)
    dot(d, c, 12, st.TXT, k, st=st)
    if label: st.text(d, (c[0], c[1] + r * 0.45), label, int(r * 0.2), st.DIM, "Bold", "mm", k=k)

def phone(d, c, h, k=1.0, st=None, xray=0.0, screen=None, scol=None):
    """A generic phone, front view. xray 0..1 shows its coil and NFC chip."""
    st = st or S
    if k <= 0.01: return
    w = h * 0.5
    x0, y0 = c[0] - w / 2, c[1] - h / 2
    st.box(d, (x0, y0, x0 + w, y0 + h), DARK, None, int(w * 0.16), 0, k)
    st.box(d, (x0 + w * 0.07, y0 + w * 0.12, x0 + w * 0.93, y0 + h - w * 0.12), mix(st.PANEL, SOFT, 0.25), None, int(w * 0.1), 0, k, shadow=False)
    if xray > 0.01:
        pts = coil_pts(x0 + w * 0.2, c[1] - w * 0.15, x0 + w * 0.8, c[1] + w * 0.45, 3, w * 0.06)
        st.line(d, grow(pts, xray), COPPER, max(2, int(w / 70)), k)
        st.box(d, (c[0] - w * 0.14, c[1] - w * 0.55, c[0] + w * 0.14, c[1] - w * 0.3), mix(DARK, POWER, 0.6), None, 6, 0, k * xray, shadow=False)
    if screen:
        st.text(d, (c[0], y0 + h * 0.2), screen, int(w * 0.16), scol or st.TXT, "Bold", "mm", k=k)

def card(d, x, y, w, h, a, b, col, kk, asize=40, bsize=30):
    S.box(d, (x, y, x + w, y + h), S.PANEL, None, 22, 0, kk)
    S.box(d, (x, y, x + 22, y + h), col, None, 8, 0, kk, shadow=False)
    S.text(d, (x + 50, y + h * 0.36), a, asize, S.TXT, "Bold", "lm", k=kk)
    S.text(d, (x + 50, y + h * 0.72), b, bsize, S.DIM, "SemiBold", "lm", k=kk)

def msg(d, xy, s, col, k, side="left", size=34, st=None):
    """A chat bubble with text."""
    st = st or S
    if k <= 0.01: return
    x0, y0, x1, y1 = xy
    tx = x0 + 40 if side == "left" else x1 - 40
    sgn = 1 if side == "left" else -1
    poly(d, [(tx, y1 - 10), (tx + sgn * 4, y1 + 26), (tx + sgn * 38, y1 - 10)], col, k, st=st)
    st.box(d, xy, col, None, 24, 0, k)
    st.text(d, ((x0 + x1) / 2, (y0 + y1) / 2), s, size, st.ON_ACCENT, "Bold", "mm", k=k)

def keyicon(d, c, s, col, k, st=None):
    st = st or S
    if k <= 0.01: return
    st.circle(d, (c[0] - s * 0.5, c[1]), s * 0.32, col, None, k=k, shadow=False)
    st.circle(d, (c[0] - s * 0.5, c[1]), s * 0.13, st.PANEL, None, k=k, shadow=False)
    st.line(d, [(c[0] - s * 0.2, c[1]), (c[0] + s * 0.6, c[1])], col, max(3, int(s * 0.14)), k)
    st.line(d, [(c[0] + s * 0.42, c[1]), (c[0] + s * 0.42, c[1] + s * 0.25)], col, max(3, int(s * 0.12)), k)
    st.line(d, [(c[0] + s * 0.58, c[1]), (c[0] + s * 0.58, c[1] + s * 0.2)], col, max(3, int(s * 0.12)), k)

def lock(d, c, s, col, k, st=None):
    st = st or S
    if k <= 0.01: return
    pts = [(c[0] + s * 0.3 * math.cos(u), c[1] - s * 0.1 + s * 0.35 * math.sin(u)) for u in np.linspace(math.pi, 2 * math.pi, 30)]
    st.line(d, [(c[0] - s * 0.3, c[1] + s * 0.1)] + pts + [(c[0] + s * 0.3, c[1] + s * 0.1)], col, max(4, int(s * 0.1)), k)
    st.box(d, (c[0] - s * 0.45, c[1], c[0] + s * 0.45, c[1] + s * 0.6), col, None, int(s * 0.1), 0, k, shadow=False)

def myth_card(d, t, dur, n, quote, icon):
    T = tl(t, dur)
    k = kin(T, 0.3)
    oy = drop(T, 0.3, 70)
    S.box(d, (260, 260 + oy, 1660, 800 + oy), S.PANEL, None, 30, 0, k)
    S.pill(d, (380, 320 + oy), f"MYTH {n}", 34, MYTH, k, anchor="lm")
    for i, ln in enumerate(quote):
        S.text(d, (380, 410 + i * 88 + oy), ln, 68, S.TXT, "Bold", "la", k=kin(T, 0.8 + i * 0.3))
    S.text(d, (380, 730 + oy), "“common belief”", 30, S.DIM, "SemiBold", "lm", k=kin(T, 1.4))
    icon(d, T, (1390, 590 + oy), kin(T, 1.6))
    if T > 7.6:
        stamp(d, (1390, 330), "TRUE OR FALSE?", S.HILITE, 46, -6, kin(T, 7.6), popk(T, 7.6))

# ================= scenes =================
def s_hook(d, t, dur):
    S.chrome(d, "", "Tap. Beep. Paid.", "No plug, no battery, no button, and it never touches the machine. So how does a card pay?", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.2)
    paid = T > 3.2
    pc = terminal(d, 200, 250, 360, k, "PAID" if paid else "TAP", OK if paid else S.TXT)
    if paid: tick_mark(d, (500, 358), 40, OK, kin(T, 3.2))
    if T > 2.2:
        field_bubble(d, pc, kin(T, 2.2) * (1 - 0.6 * prog(T, 4.5, 6)), 4, 90, 55, t)
    u = prog(T, 0.6, 2.6)
    c = (900 + (pc[0] + 40 - 900) * u, 470 + (pc[1] - 470) * u)
    bank_card(d, c, 300, kin(T, 0.4), coil=0, chip=1, glow=prog(T, 2.4, 3.0) * (1 - prog(T, 5, 6)))
    for i, (big, small, col) in enumerate((("No battery", "nothing to charge, ever", POWER),
                                           ("A few cm", "it only works up close", FIELD),
                                           ("Under a second", "a whole conversation", DATA))):
        st = 4.0 + i * 1.1
        kk = kin(T, st)
        if kk <= 0.01: continue
        y = 260 + i * 180 + drop(T, st, 40)
        S.box(d, (1060, y, 1790, y + 150), S.PANEL, None, 24, 0, kk)
        S.text(d, (1100, y + 52), big, 54, col, "Bold", "lm", k=kk)
        S.text(d, (1100, y + 112), small, 30, S.DIM, "SemiBold", "lm", k=kk)
    if T > 8.6:
        stamp(d, (1620, 250), "HOW?", S.HILITE, 52, 6, kin(T, 8.6), popk(T, 8.6))

def s_cover(d, t, dur):
    S.chrome(d, "", "Three myths to bust", "Three myths, one big idea about coils and fields, and a bonus: how your phone does it.", t, dur)
    T = tl(t, dur)
    items = [("MYTH 1", "The card has a battery inside", MYTH), ("BIG IDEA", "Two coils and a magnetic field", FIELD),
             ("MYTH 2", "It can be read from across a room", MYTH), ("MYTH 3", "Every tap gives away your card", MYTH),
             ("BONUS", "How your phone pays", SEC)]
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
            S.text(d, (1520, y + 50), "?", 54, MYTH, "Bold", "mm", k=kin(T, 6.0 + i * 0.2))

# ---------- MYTH 1 ----------
def icon_battery(d, T, c, k):
    bank_card(d, c, 360, k, coil=0, chip=1)
    bx, by = c[0] + 40, c[1] - 30
    S.box(d, (bx, by, bx + 120, by + 64), S.PANEL, S.LINE, 10, 4, k, shadow=False)
    S.box(d, (bx + 120, by + 20, bx + 132, by + 44), S.LINE, None, 3, 0, k, shadow=False)
    lvl = 0.5 + 0.5 * math.sin(T * 2)
    S.box(d, (bx + 8, by + 8, bx + 8 + 104 * lvl, by + 56), POWER, None, 6, 0, k, shadow=False)
    S.text(d, (c[0], c[1] - 160), "a hidden battery?", 30, S.DIM, "Bold", "mm", k=k)

def s_myth1(d, t, dur):
    S.chrome(d, "MYTH 1 · A BATTERY INSIDE", "“The card has a battery”", "It runs a chip and talks to the terminal, so it must have its own power. Right?", t, dur)
    myth_card(d, t, dur, 1, ["There's a battery", "in the card"], icon_battery)

def s_inside(d, t, dur):
    S.chrome(d, "MYTH 1 · A BATTERY INSIDE", "Look inside the card", "Inside: a coil of thin wire looping around the edge, and a tiny chip on its ends. No battery.", t, dur)
    T = tl(t, dur)
    c, w = (600, 560), 760
    bank_card(d, c, w, kin(T, 0.3), coil=prog(T, 1.0, 4.0), chip=kin(T, 4.2), turns=4)
    S.pill(d, (600, 845), "x-ray view, simplified", 24, S.LINE, kin(T, 1.0))
    items = [("Coil antenna", "a few loops around the edge", COPPER, 2.0, (c[0] + w / 2 - 18, c[1] - 120)),
             ("Tiny chip", "joined to the coil's ends", GOLD, 4.6, (c[0] - w / 2 + w * 0.27, c[1] - 30)),
             ("No battery", "nowhere in the card", MYTH, 6.8, None)]
    for i, (a, b, col, st, tgt) in enumerate(items):
        kk = kin(T, st)
        if kk <= 0.01: continue
        y = 270 + i * 190 + drop(T, st, 30)
        card(d, 1160, y, 630, 160, a, b, col, kk, 44, 30)
        if tgt: S.line(d, [(1160, y + 80), tgt], mix(S.BG, col, 0.9), 4, kk)
        if i == 2: cross_mark(d, (1730, y + 80), 50, MYTH, kin(T, st + 0.4))

def s_reader(d, t, dur):
    S.chrome(d, "BIG IDEA · TWO COILS", "The reader has a coil too", "Under the tap spot is a coil. Current swings through it 13.56 million times a second and makes a magnetic field.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    c = (640, 720)
    kf = kin(T, 3.0)
    field_bubble(d, c, kf, 5, 70, 70, t, flat=1.25, up_only=True)
    S.box(d, (240, 720, 1040, 800), DARK, None, 18, 0, k)
    ellipse_ring(d, c, 300, 46, COPPER, 8, k)
    ellipse_ring(d, c, 250, 36, COPPER, 8, k)
    s = math.sin(t * 2.4)
    if T > 1.6:
        for sx in (-1, 1):
            p = (c[0] + sx * 60 * (1 if s > 0 else -1), c[1] + 46)
            S.arrow(d, (p[0] - sx * 60 * (1 if s > 0 else -1), p[1]), (p[0] + sx * 60 * (1 if s > 0 else -1), p[1]), POWER, 6, kin(T, 1.6) * abs(s))
    S.text(d, (640, 850), "the reader's coil (side view)", 28, S.DIM, "Bold", "mm", k=k)
    S.text(d, (640, 300), "magnetic field", 32, FIELD, "Bold", "mm", k=kf)
    kp = kin(T, 4.6)
    panel(d, (1140, 260, 1800, 840), "CURRENT IN THE COIL", POWER, kp, 26)
    wave(d, 1180, 1760, 470, lambda u: -90 * math.sin(u * 2 * math.pi * 4 + t * 3), POWER, 5, kp, upto=prog(T, 4.8, 6.4))
    S.line(d, [(1180, 470), (1760, 470)], mix(S.PANEL, S.LINE, 0.25), 2, kp)
    S.text(d, (1470, 640), "13.56 MHz", 64, POWER, "Bold", "mm", k=kin(T, 6.6))
    S.text(d, (1470, 705), "13.56 million swings a second", 30, S.TXT, "SemiBold", "mm", k=kin(T, 6.8))
    S.pill(d, (1470, 785), "drawn hugely slowed down", 22, S.LINE, kin(T, 7.2))

def s_induct(d, t, dur):
    S.chrome(d, "BIG IDEA · TWO COILS", "A changing field makes a voltage", "A changing magnetic field through a coil creates a voltage in it: induction. Two coils, like a transformer with an air gap.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    c = (600, 760)
    field_bubble(d, c, k, 5, 60, 64, t, flat=1.2, up_only=True)
    S.box(d, (260, 760, 940, 830), DARK, None, 18, 0, k)
    ellipse_ring(d, c, 260, 40, COPPER, 8, k)
    u = prog(T, 1.2, 6.0)
    cy = 300 + 300 * u
    kc = kin(T, 0.8)
    S.box(d, (360, cy - 24, 840, cy + 24), CARD, None, 12, 0, kc)
    ellipse_ring(d, (600, cy), 210, 16, mix(CARD, COPPER, 0.85), 6, kc)
    S.text(d, (600, cy - 60), "card's coil", 28, S.TXT, "Bold", "mm", k=kc)
    S.text(d, (600, 870 - 15), "reader's coil", 28, S.DIM, "Bold", "mm", k=k)
    if T > 1.2:
        S.arrow(d, (920, 330), (920, 300 + 300 * u - 10), S.DIM, 5, kin(T, 1.2) * (1 - u * 0.7))
        S.text(d, (935, 360), "closer...", 28, S.DIM, "Bold", "lm", k=kin(T, 1.2) * (1 - u))
    v = (0.15 + 0.85 * u ** 2) * (0.85 + 0.15 * math.sin(t * 9)) if T > 1.2 else 0
    gauge(d, (1210, 430), 150, v, kin(T, 1.6), POWER, "induced voltage")
    cards = [("Faraday, 1831", "a changing field makes a voltage", FIELD, 6.4), ("A transformer", "with an air gap in the middle", POWER, 7.8)]
    for i, (a, b, col, st) in enumerate(cards):
        kk = kin(T, st)
        if kk <= 0.01: continue
        card(d, 1060, 620 + i * 115 + drop(T, st, 30), 740, 100, a, b, col, kk, 34, 26)

def s_power(d, t, dur):
    S.chrome(d, "BIG IDEA · TWO COILS", "A tiny power supply", "The card turns that wobbling voltage into steady power: a rectifier, then a small capacitor. The chip wakes up.", t, dur)
    T = tl(t, dur)
    blocks = [("coil", COPPER, 160, 420), ("rectifier", FIELD, 560, 860), ("capacitor", DATA, 1000, 1300), ("chip", GOLD, 1440, 1760)]
    waves = [lambda u: -60 * math.sin(u * 2 * math.pi * 3 + t * 2),
             lambda u: -60 * abs(math.sin(u * 2 * math.pi * 3 + t * 2)),
             lambda u: -48 - 6 * abs(math.sin(u * 2 * math.pi * 3 + t * 2)) + 4,
             None]
    for i, (lab, col, x0, x1) in enumerate(blocks):
        st = 0.5 + i * 1.3
        kk = kin(T, st)
        if kk <= 0.01: continue
        oy = drop(T, st, 40)
        if i == 3:
            gl = prog(T, 6.0, 7.0) * (0.75 + 0.25 * math.sin(t * 4))
            if gl > 0.02: S.circle(d, ((x0 + x1) / 2, 440 + oy), 150 * (0.8 + 0.2 * gl), mix(S.BG, POWER, 0.35 * gl), None, k=kk, shadow=False)
        S.box(d, (x0, 360 + oy, x1, 520 + oy), col if i != 3 else mix(GOLD, POWER, prog(T, 6.0, 7.0) * 0.5), None, 24, 0, kk)
        S.text(d, ((x0 + x1) / 2, 440 + oy), lab, 44, S.ON_ACCENT if i != 3 else S.TXT, "Bold", "mm", k=kk)
        if i < 3:
            S.arrow(d, (x1 + 15, 440), (blocks[i + 1][2] - 15, 440), S.LINE, 6, kin(T, st + 0.8))
            S.box(d, (x0, 600, x1, 780), S.PANEL, None, 18, 0, kk)
            S.line(d, [(x0 + 20, 720), (x1 - 20, 720)], mix(S.PANEL, S.LINE, 0.2), 2, kk)
            wave(d, x0 + 20, x1 - 20, 720 if i else 690, waves[i], col, 5, kk, n=200)
    S.text(d, (290, 820), "wobbling AC", 26, S.DIM, "Bold", "mm", k=kin(T, 1.0))
    S.text(d, (710, 820), "all one way", 26, S.DIM, "Bold", "mm", k=kin(T, 2.3))
    S.text(d, (1150, 820), "smoothed", 26, S.DIM, "Bold", "mm", k=kin(T, 3.6))
    S.text(d, (1600, 620), "awake!", 48, POWER, "Bold", "mm", k=kin(T, 6.4))
    S.text(d, (1600, 680), "powered by the reader", 28, S.DIM, "Bold", "mm", k=kin(T, 6.6))
    if T > 8.2:
        stamp(d, (1560, 790), "MYTH 1: FALSE", MYTH, 46, -5, kin(T, 8.2), popk(T, 8.2))

# ---------- TALKING ----------
BITS = [1, 0, 1, 1, 0, 0, 1, 0]

def s_down(d, t, dur):
    S.chrome(d, "BIG IDEA · TWO COILS", "Reader to card: dips in the field", "The reader sends bits by briefly weakening its field. The card notices the dips and reads them as ones and zeros.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    x0, x1, y = 200, 1720, 470
    nb = len(BITS)
    def env(u):
        b = min(nb - 1, int(u * nb))
        ph = u * nb - b
        return 0.18 if (BITS[b] == 1 and 0.35 < ph < 0.6) else 1.0
    panel(d, (140, 250, 1780, 860), "THE READER'S FIELD STRENGTH", FIELD, k, 26)
    up = prog(T, 1.0, 7.0)
    wave(d, x0, x1, y, lambda u: -150 * env(u) * math.sin(u * 2 * math.pi * 70), FIELD, 3, k, n=1800, upto=up)
    for i, b in enumerate(BITS):
        xc = x0 + (i + 0.5) * (x1 - x0) / nb
        kk = kin(T, 1.0 + 6.0 * (i + 0.7) / nb)
        if kk <= 0.01: continue
        S.box(d, (xc - 44, 680, xc + 44, 760), DATA if b else mix(S.PANEL, S.LINE, 0.15), None, 16, 0, kk, shadow=False)
        S.text(d, (xc, 720), str(b), 46, S.ON_ACCENT if b else S.TXT, "Bold", "mm", k=kk)
        if b: S.arrow(d, (xc, 660), (xc, 640 - 0), DATA, 4, 0)
    S.text(d, (960, 800), "a dip = a 1 here", 30, S.DIM, "Bold", "mm", k=kin(T, 3.0))
    S.pill(d, (1560, 300), "simplified coding", 22, S.LINE, kin(T, 2.0))
    if T > 8.0:
        stamp(d, (1560, 805), "EASY DIRECTION", DATA, 30, -4, kin(T, 8.0), popk(T, 8.0))

def s_up(d, t, dur):
    S.chrome(d, "BIG IDEA · TWO COILS", "Card to reader: load modulation", "The card can't transmit. It switches a small load on and off, drawing a bit more or less energy. The reader feels it.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    panel(d, (120, 250, 760, 860), "INSIDE THE CARD", COPPER, k, 26)
    nb = len(BITS)
    cyc = (T - 1.5) / 7.0
    bi = min(nb - 1, max(0, int(cyc * nb)))
    on = T > 1.5 and BITS[bi] == 1 and cyc < 1
    # coil, switch, load
    for j in range(3):
        ellipse_ring(d, (260, 560), 70 - j * 16, 150 - j * 20, COPPER, 6, k)
    S.line(d, [(330, 430), (560, 430), (560, 470)], S.LINE, 5, k)
    S.line(d, [(330, 690), (560, 690), (560, 650)], S.LINE, 5, k)
    S.box(d, (530, 560, 590, 650), POWER if on else mix(S.PANEL, S.LINE, 0.2), None, 8, 0, k, shadow=False)
    S.text(d, (610, 605), "load", 28, S.TXT, "Bold", "lm", k=k)
    dot(d, (560, 470), 9, S.LINE, k)
    dot(d, (560, 540), 9, S.LINE, k)
    ang = 0 if on else 0.55
    S.line(d, [(560, 540), (560 + 70 * math.sin(ang), 540 - 70 * math.cos(ang))], S.LINE, 6, k)
    S.line(d, [(560, 540), (560, 560)], S.LINE, 5, k)
    S.text(d, (610, 500), "switch", 28, S.TXT, "Bold", "lm", k=k)
    S.text(d, (440, 750), "on" if on else "off", 40, POWER if on else S.DIM, "Bold", "mm", k=kin(T, 1.5))
    kp = kin(T, 1.0)
    panel(d, (820, 250, 1800, 860), "WHAT THE READER SEES (EXAGGERATED)", FIELD, kp, 26)
    x0, x1, y = 860, 1760, 470
    def env(u):
        b = min(nb - 1, int(u * nb))
        return 0.82 if BITS[b] == 1 else 1.0
    wave(d, x0, x1, y, lambda u: -130 * env(u) * math.sin(u * 2 * math.pi * 44), FIELD, 3, kp, n=1400, upto=prog(T, 1.5, 8.5))
    for i, b in enumerate(BITS):
        xc = x0 + (i + 0.5) * (x1 - x0) / nb
        kk = kin(T, 1.5 + 7.0 * (i + 0.8) / nb)
        if kk <= 0.01: continue
        S.box(d, (xc - 40, 680, xc + 40, 750), DATA if b else mix(S.PANEL, S.LINE, 0.15), None, 14, 0, kk, shadow=False)
        S.text(d, (xc, 715), str(b), 42, S.ON_ACCENT if b else S.TXT, "Bold", "mm", k=kk)
    S.text(d, (1310, 800), "real changes are tiny; the reader filters them out", 26, S.DIM, "Bold", "mm", k=kin(T, 4.0))
    if T > 9.0:
        stamp(d, (440, 815), "NO TRANSMITTER", POWER, 30, 4, kin(T, 9.0), popk(T, 9.0))

def s_numbers(d, t, dur):
    S.chrome(d, "BIG IDEA · TWO COILS", "The numbers", "The field runs at 13.56 MHz, data at 106 kbit/s and up, and payment terminals work over just a few centimetres.", t, dur)
    T = tl(t, dur)
    items = [("13.56 MHz", "the field's frequency", FIELD), ("106 kbit/s", "basic data rate; faster ones exist", DATA),
             ("ISO/IEC 14443", "the standard payment cards use", SEC), ("A few cm", "on purpose: about 4 cm at most", POWER)]
    for i, (a, b, col) in enumerate(items):
        st = 0.6 + i * 1.4
        kk = kin(T, st)
        if kk <= 0.01: continue
        x = 180 + (i % 2) * 800
        y = 255 + (i // 2) * 270 + drop(T, st, 40)
        S.box(d, (x, y, x + 760, y + 240), S.PANEL, None, 26, 0, kk)
        S.box(d, (x, y, x + 26, y + 240), col, None, 10, 0, kk, shadow=False)
        S.text(d, (x + 70, y + 95), a, 76, col, "Bold", "lm", k=kk)
        S.text(d, (x + 70, y + 178), b, 34, S.DIM, "SemiBold", "lm", k=kk)
    if T > 7.6:
        stamp(d, (1580, 835), "short range is deliberate", S.HILITE, 32, 4, kin(T, 7.6), popk(T, 7.6))

# ---------- MYTH 2 ----------
def icon_room(d, T, c, k):
    bank_card(d, (c[0] - 150, c[1] + 40), 170, k, coil=0, chip=1)
    terminal(d, c[0] + 120, c[1] - 130, 120, k)
    pts = [(c[0] - 60 + i * 3.4, c[1] - 10 + 18 * math.sin(i * 0.35 - T * 3)) for i in range(50)]
    S.line(d, pts, MYTH, 5, k)
    S.text(d, (c[0], c[1] - 190), "across the room?", 30, S.DIM, "Bold", "mm", k=k)

def s_myth2(d, t, dur):
    S.chrome(d, "MYTH 2 · READ FROM AFAR", "“They can read it from far away”", "A hidden reader walks past and grabs your card from across the room. But first, the card needs power.", t, dur)
    myth_card(d, t, dur, 2, ["It can be read", "across a room"], icon_room)

def axes(d, x0, y0, x1, y1, xl, yl, k, col=None):
    col = col or S.LINE
    S.arrow(d, (x0, y1), (x1, y1), col, 5, k)
    S.arrow(d, (x0, y1), (x0, y0), col, 5, k)
    S.text(d, (x1, y1 + 72), xl, 28, S.DIM, "Bold", "rm", k=k)
    S.text(d, (x0 + 16, y0 + 10), yl, 28, S.DIM, "Bold", "lm", k=k)

def s_falloff(d, t, dur):
    S.chrome(d, "MYTH 2 · READ FROM AFAR", "The field fades very fast", "Near a small coil the field is strong, but it fades fast. Further out, twice the distance means about 1/8 the field.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    panel(d, (120, 250, 1140, 860), "", S.DIM, k)
    x0, y0, x1, y1 = 200, 300, 1090, 760
    axes(d, x0, y0, x1, y1, "distance from the reader", "field strength", k)
    zmax = 6.0
    def B(z): return 1 / (1 + z * z) ** 1.5
    def px(z, v): return (x0 + (x1 - 60 - x0) * z / zmax, y1 - (y1 - y0 - 40) * v)
    up = prog(T, 1.0, 4.0)
    pts = [px(z, B(z)) for z in np.linspace(0, zmax * up, 160)] if up > 0 else []
    if len(pts) > 1: S.line(d, pts, FIELD, 7, 1)
    up2 = prog(T, 5.0, 7.0)
    pts2 = [px(z, min(1.0, 0.25 / (z * z))) for z in np.linspace(0.5, 0.5 + (zmax - 0.5) * up2, 160)] if up2 > 0 else []
    if len(pts2) > 1:
        for a, b in zip(pts2[:-1:2], pts2[1::2]): S.line(d, [a, b], POWER, 5, 1)
    for z, lab in ((2, "2×"), (4, "4×")):
        p = px(z, B(z))
        kk = kin(T, 3.0 + z * 0.3)
        dashed(d, (p[0], y1), p, S.DIM, 3, kk)
        S.text(d, (p[0], y1 + 40), lab, 28, S.TXT, "Bold", "mm", k=kk)
    S.pill(d, (920, 300), "shape of a small coil's field", 22, S.LINE, kin(T, 1.6))
    cards = [("Coil's field", "2× further: about 1/8", FIELD, 4.2), ("A lamp's light", "2× further: 1/4", POWER, 5.4),
             ("Stays close", "wrapped around the reader", OK, 7.6)]
    for i, (a, b, col, st) in enumerate(cards):
        kk = kin(T, st)
        if kk <= 0.01: continue
        card(d, 1190, 260 + i * 200 + drop(T, st, 30), 610, 175, a, b, col, kk, 44, 30)

def s_threshold(d, t, dur):
    S.chrome(d, "MYTH 2 · READ FROM AFAR", "Too weak to wake the chip", "The chip needs a minimum amount of energy. Payments are designed for about 4 cm. Beyond that, the card stays asleep.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    panel(d, (120, 250, 1140, 860), "", S.DIM, k)
    x0, y0, x1, y1 = 200, 300, 1090, 760
    cmax = 12.0
    def B(z): return 1 / (1 + (z / 3.0) ** 2) ** 1.5
    thr = B(4.0)
    def px(z, v): return (x0 + (x1 - 60 - x0) * z / cmax, y1 - (y1 - y0 - 40) * v)
    kz = kin(T, 3.6)
    if kz > 0.01:
        a, b = px(0, 1), px(4, 0)
        S.box(d, (a[0] + 4, a[1], b[0], b[1] - 4), mix(S.PANEL, OK, 0.18), None, 6, 0, kz, shadow=False)
        a, b = px(4, 1), px(cmax - 0.3, 0)
        S.box(d, (a[0], a[1], b[0], b[1] - 4), mix(S.PANEL, MYTH, 0.1), None, 6, 0, kz, shadow=False)
        S.text(d, (px(2, 0.5)[0], px(0, 0.9)[1]), "works", 34, OK, "Bold", "mm", k=kz)
        S.text(d, (px(8, 0)[0], px(0, 0.6)[1]), "card stays asleep", 34, MYTH, "Bold", "mm", k=kz)
    axes(d, x0, y0, x1, y1, "distance (cm)", "energy for the card", k)
    for cm in (0, 2, 4, 6, 8, 10):
        p = px(cm, 0)
        S.text(d, (p[0], y1 + 30), str(cm), 26, S.DIM, "Bold", "mm", k=k)
    up = prog(T, 0.8, 3.0)
    pts = [px(z, B(z)) for z in np.linspace(0, cmax * up, 160)] if up > 0 else []
    if len(pts) > 1: S.line(d, pts, FIELD, 7, 1)
    kt = kin(T, 2.6)
    dashed(d, px(0, thr), px(cmax - 0.3, thr), POWER, 4, kt)
    S.text(d, (px(cmax - 0.5, thr)[0], px(0, thr)[1] - 26), "enough to wake the chip", 26, POWER, "Bold", "rm", k=kt)
    S.pill(d, (960, 300), "illustrative curve", 22, S.LINE, kin(T, 1.2))
    cards = [("About 4 cm", "what payments are designed for", OK, 4.6), ("Tens of cm", "lab tests with big antennas", POWER, 6.0),
             ("Across a room?", "no: far too weak", MYTH, 7.4)]
    for i, (a, b, col, st) in enumerate(cards):
        kk = kin(T, st)
        if kk <= 0.01: continue
        card(d, 1190, 260 + i * 200 + drop(T, st, 30), 610, 175, a, b, col, kk, 44, 30)

def bag(d, c, s, k, st=None):
    st = st or S
    if k <= 0.01: return
    x, y = c
    pts = [(x - s * 0.4 + s * 0.8 * u, y - s * 0.55 - s * 0.35 * math.sin(math.pi * u)) for u in np.linspace(0, 1, 30)]
    st.line(d, pts, mix(SOFT, DARK, 0.6), max(4, int(s * 0.06)), k)
    st.box(d, (x - s * 0.6, y - s * 0.55, x + s * 0.6, y + s * 0.45), (196, 140, 96), None, int(s * 0.12), 0, k)

def s_could(d, t, dur):
    S.chrome(d, "MYTH 2 · READ FROM AFAR", "So could it happen?", "Pressed right up against your bag, a reader could reach a card in principle. Across a room? No.", t, dur)
    T = tl(t, dur)
    ka = kin(T, 0.3)
    panel(d, (130, 250, 930, 830), "RIGHT UP CLOSE", OK, ka, 26)
    bag(d, (440, 560), 330, ka)
    bank_card(d, (440, 560), 220, ka * 0.95, coil=1, chip=1, glow=prog(T, 2.6, 3.4) * (0.7 + 0.3 * math.sin(t * 5)))
    u = prog(T, 1.0, 2.6)
    pc = terminal(d, 900 - 190 * u - 80, 320, 160, kin(T, 0.9), ring=1)
    if T > 2.6: field_bubble(d, pc, kin(T, 2.6), 2, 50, 36, t)
    S.text(d, (530, 790), "within a few cm: possible in principle", 30, S.TXT, "Bold", "mm", k=kin(T, 3.4))
    kb = kin(T, 4.4)
    panel(d, (990, 250, 1790, 830), "ACROSS A ROOM", MYTH, kb, 26)
    bank_card(d, (1160, 560), 180, kb, coil=1, chip=1)
    terminal(d, 1580, 470, 130, kb)
    for i in range(6):
        dot(d, (1290 + i * 48, 560), 6, S.DIM, kin(T, 4.8 + i * 0.1))
    cross_mark(d, (1430, 470), 60, MYTH, kin(T, 5.6))
    S.text(d, (1390, 790), "the card never wakes up", 30, S.TXT, "Bold", "mm", k=kin(T, 6.0))
    if T > 7.8:
        stamp(d, (1390, 388), "MYTH 2: MOSTLY FALSE", MYTH, 36, -4, kin(T, 7.8), popk(T, 7.8))

def s_clash(d, t, dur):
    S.chrome(d, "MYTH 2 · READ FROM AFAR", "Two cards, one wallet", "Tap a wallet with two cards and both may answer. The terminal spots the clash and asks for one card.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    clash = T > 3.4
    pc = terminal(d, 200, 250, 360, k, "ONE CARD" if clash else "TAP", MYTH if clash else S.TXT, ssize=40)
    u = prog(T, 0.6, 2.2)
    cx = 1000 + (780 - 1000) * u
    if T > 2.2: field_bubble(d, pc, kin(T, 2.2), 3, 80, 55, t)
    S.box(d, (cx - 200, 420, cx + 200, 700), (122, 84, 60), None, 30, 0, kin(T, 0.4))
    bank_card(d, (cx - 20, 520), 300, kin(T, 0.4), coil=0, chip=1, col=(160, 70, 90))
    bank_card(d, (cx + 20, 590), 300, kin(T, 0.4), coil=0, chip=1)
    if T > 2.6:
        msg(d, (cx - 230, 730, cx - 30, 800), "me!", (160, 70, 90), kin(T, 2.6), "right", 34)
        msg(d, (cx + 30, 730, cx + 230, 800), "me!", CARD, kin(T, 2.8), "left", 34)
    cards = [("Anti-collision", "the reader can tell cards apart", DATA, 4.6), ("One at a time", "a payment never guesses the account", OK, 6.4)]
    for i, (a, b, col, st) in enumerate(cards):
        kk = kin(T, st)
        if kk <= 0.01: continue
        card(d, 1230, 420 + i * 200 + drop(T, st, 30), 570, 170, a, b, col, kk, 40, 28)

# ---------- MYTH 3 ----------
def icon_copy(d, T, c, k):
    bank_card(d, (c[0] - 100, c[1] - 40), 260, k, coil=0, chip=1, number="1234")
    u = (T * 0.4) % 1
    S.text(d, (c[0] - 40 + 200 * u, c[1] - 140 - 30 * u), "4821...", 30, MYTH, "Bold", "mm", k=k * (1 - u), mono=True)
    bank_card(d, (c[0] + 90, c[1] + 70), 260, k * 0.6, coil=0, chip=1, col=(120, 120, 130), number="copy?")

def s_myth3(d, t, dur):
    S.chrome(d, "MYTH 3 · A TAP GIVES IT AWAY", "“Every tap sends your card number”", "Record one tap, copy the card, and pay with it. There's a grain of truth, so let's listen in.", t, dur)
    myth_card(d, t, dur, 3, ["Record one tap,", "copy the card"], icon_copy)

def s_dialogue(d, t, dur):
    S.chrome(d, "MYTH 3 · A TAP GIVES IT AWAY", "A short conversation", "The terminal picks a payment app, sends the amount, date and a fresh random number. The card replies with a one-time code.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    terminal(d, 150, 300, 260, k, "12.50", ssize=44)
    bank_card(d, (1640, 470), 300, k, coil=0, chip=1)
    S.text(d, (280, 720 + 40), "terminal", 28, S.DIM, "Bold", "mm", k=k)
    S.text(d, (1640, 600), "card", 28, S.DIM, "Bold", "mm", k=k)
    lines = [("Which payment apps do you have?", "left", DATA, 0.8),
             ("This one.", "right", GOLD, 2.4),
             ("Amount, date, and random number 5A0C91E7", "left", DATA, 3.8),
             ("One-time code: 8F2A 61C0 93BE 47D5", "right", SEC, 6.0)]
    for i, (s, side, col, st) in enumerate(lines):
        kk = kin(T, st)
        if kk <= 0.01: continue
        f = S.font(32, "Bold")
        w = d.textlength(s, font=f) + 70
        y = 270 + i * 130 + drop(T, st, 30)
        x0 = 470 if side == "left" else 1450 - w
        msg(d, (x0, y, x0 + w, y + 84), s, col, kk, side, 32)
    S.pill(d, (960, 820), "simplified; example values", 22, S.LINE, kin(T, 4.4))
    if T > 7.6:
        S.arrow(d, (1640, 640), (1640, 760), S.LINE, 5, kin(T, 7.6))
        S.text(d, (1640, 800), "sent on to the bank", 28, S.TXT, "Bold", "mm", k=kin(T, 7.8))

def s_secret(d, t, dur):
    S.chrome(d, "MYTH 3 · A TAP GIVES IT AWAY", "A secret key that never leaves", "The chip mixes a hidden key with the amount, date, random number and a counter. Out comes a one-time code.", t, dur)
    T = tl(t, dur)
    ins = [("amount", "12.50", DATA), ("date", "today", DATA), ("random number", "5A0C91E7", FIELD), ("tap counter", "347", POWER)]
    for i, (a, b, col) in enumerate(ins):
        st = 0.5 + i * 0.6
        kk = kin(T, st)
        if kk <= 0.01: continue
        y = 280 + i * 140 + drop(T, st, 30)
        S.box(d, (130, y, 560, y + 110), S.PANEL, None, 20, 0, kk)
        S.box(d, (130, y, 150, y + 110), col, None, 8, 0, kk, shadow=False)
        S.text(d, (180, y + 36), a, 30, S.DIM, "Bold", "lm", k=kk)
        S.text(d, (180, y + 78), b, 36, S.TXT, "Bold", "lm", k=kk, mono=True)
        S.arrow(d, (575, y + 55), (760, 540 + (i - 1.5) * 50), S.LINE, 5, kin(T, st + 0.5))
    kc = kin(T, 3.2)
    S.box(d, (780, 380, 1140, 700), GOLD, None, 30, 0, kc)
    S.box(d, (820, 420, 1100, 660), mix(GOLD, DARK, 0.25), None, 20, 0, kc, shadow=False)
    keyicon(d, (960, 500), 110, S.PANEL, kc)
    S.text(d, (960, 600), "secret key", 34, S.PANEL, "Bold", "mm", k=kc)
    lock(d, (1100, 380), 70, SEC, kin(T, 3.8))
    S.text(d, (960, 740), "locked inside the chip", 28, S.DIM, "Bold", "mm", k=kin(T, 3.8))
    ko = kin(T, 5.0)
    S.arrow(d, (1160, 540), (1260, 540), S.LINE, 6, ko)
    S.box(d, (1280, 450, 1800, 630), SEC, None, 24, 0, ko)
    S.text(d, (1540, 500), "one-time code", 32, S.ON_ACCENT, "Bold", "mm", k=ko)
    S.text(d, (1540, 572), "8F2A 61C0 93BE 47D5", 38, S.ON_ACCENT, "Bold", "mm", k=ko, mono=True)
    kb = kin(T, 7.0)
    card(d, 1280, 680, 520, 150, "The bank checks it", "it has a copy of the key", OK, kb, 36, 28)
    S.pill(d, (1540, 410), "example values", 22, S.LINE, kin(T, 5.4))

def s_replay(d, t, dur):
    S.chrome(d, "MYTH 3 · A TAP GIVES IT AWAY", "Record it, replay it... declined", "A replayed code was made for a different random number and an old counter. The bank says no.", t, dur)
    T = tl(t, dur)
    for i, (title, rnd, cnt, code, good, col, st) in enumerate(
            (("THE REAL TAP", "5A0C91E7", "347", "8F2A 61C0...", True, OK, 0.4),
             ("A REPLAY, LATER", "3B77D402", "expects 348+", "8F2A 61C0...", False, MYTH, 3.8))):
        kk = kin(T, st)
        if kk <= 0.01: continue
        x0 = 130 + i * 850
        panel(d, (x0, 250, x0 + 810, 770), title, col, kk, 28)
        rows = [("terminal's random number", rnd), ("tap counter", cnt), ("code sent", code)]
        for j, (a, b) in enumerate(rows):
            kr = kin(T, st + 0.6 + j * 0.6)
            y = 350 + j * 120
            S.text(d, (x0 + 40, y), a, 30, S.DIM, "Bold", "lm", k=kr)
            S.text(d, (x0 + 40, y + 46), b, 38, S.TXT, "Bold", "lm", k=kr, mono=True)
        kv = kin(T, st + 2.4)
        if good:
            tick_mark(d, (x0 + 120, 700), 60, OK, kv)
            S.text(d, (x0 + 190, 700), "approved", 44, OK, "Bold", "lm", k=kv)
        else:
            cross_mark(d, (x0 + 120, 700), 54, MYTH, kv)
            S.text(d, (x0 + 190, 700), "declined: code doesn't match", 40, MYTH, "Bold", "lm", k=kv)
    S.pill(d, (1560, 300), "example values", 22, S.LINE, kin(T, 4.4))
    if T > 8.6:
        stamp(d, (960, 830), "A RECORDED TAP CAN'T PAY AGAIN", SEC, 36, -3, kin(T, 8.6), popk(T, 8.6))

def s_truth(d, t, dur):
    S.chrome(d, "MYTH 3 · A TAP GIVES IT AWAY", "The grain of truth", "Up close, many cards still reveal the card number and expiry date. The key and the code on the back are never sent.", t, dur)
    T = tl(t, dur)
    ka = kin(T, 0.4)
    panel(d, (130, 250, 930, 760), "MAY BE READABLE UP CLOSE", POWER, ka, 26)
    for i, (a, b) in enumerate((("Card number", "on many cards"), ("Expiry date", "on many cards"))):
        kk = kin(T, 1.0 + i * 0.8)
        card(d, 180, 340 + i * 200, 700, 160, a, b, POWER, kk, 44, 30)
    kb = kin(T, 3.4)
    panel(d, (990, 250, 1790, 760), "NEVER SENT", OK, kb, 26)
    for i, (a, b) in enumerate((("The secret key", "stays locked in the chip"), ("The 3-digit code", "printed on the back"))):
        kk = kin(T, 4.0 + i * 0.8)
        card(d, 1040, 340 + i * 200, 700, 160, a, b, OK, kk, 44, 30)
        tick_mark(d, (1670, 420 + i * 200), 44, OK, kin(T, 4.4 + i * 0.8))
    if T > 7.4:
        stamp(d, (960, 830), "MYTH 3: MOSTLY FALSE", MYTH, 44, -4, kin(T, 7.4), popk(T, 7.4))

# ---------- BONUS: PHONES ----------
def s_phone(d, t, dur):
    S.chrome(d, "BONUS · YOUR PHONE", "A phone can be the reader or the card", "Phones have a coil and an NFC controller. They can read tags and cards, or act like a card to pay.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    phone(d, (420, 560), 560, k, xray=prog(T, 0.8, 2.6))
    S.text(d, (420, 860), "coil + NFC controller (x-ray)", 28, S.DIM, "Bold", "mm", k=kin(T, 2.0))
    for i, (tag, a, b, col, st) in enumerate((("READER MODE", "Reads tags and cards", "the phone makes the field", FIELD, 3.0),
                                              ("CARD MODE", "Acts like a card", "what happens when you pay", SEC, 5.6))):
        kk = kin(T, st)
        if kk <= 0.01: continue
        y = 255 + i * 270 + drop(T, st, 30)
        S.box(d, (800, y, 1790, y + 240), S.PANEL, None, 24, 0, kk)
        S.pill(d, (840, y + 50), tag, 26, col, kk, anchor="lm")
        S.text(d, (840, y + 125), a, 48, S.TXT, "Bold", "lm", k=kk)
        S.text(d, (840, y + 190), b, 32, S.DIM, "SemiBold", "lm", k=kk)
        if i == 0:
            field_bubble(d, (1640, y + 125), kk, 2, 38, 30, t)
            S.box(d, (1600, y + 95, 1680, y + 155), POWER, None, 10, 0, kk, shadow=False)
            S.text(d, (1640, y + 125), "tag", 26, S.ON_ACCENT, "Bold", "mm", k=kk)
        else:
            terminal(d, 1600, y + 40, 110, kk)
    if T > 8.2:
        stamp(d, (1300, 835), "same conversation as a card", S.HILITE, 32, -3, kin(T, 8.2), popk(T, 8.2))

def s_token(d, t, dur):
    S.chrome(d, "BONUS · YOUR PHONE", "A stand-in number: the token", "Phone wallets usually swap your real card number for a token tied to that one device, and ask you to unlock first.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    bank_card(d, (330, 420), 340, k, coil=0, chip=1, number="4821")
    S.text(d, (330, 580), "your real card number", 28, S.DIM, "Bold", "mm", k=k)
    kb = kin(T, 1.6)
    S.arrow(d, (520, 420), (660, 420), S.LINE, 6, kb)
    S.box(d, (680, 340, 1100, 500), S.PANEL, None, 24, 0, kb)
    keyicon(d, (760, 420), 70, SEC, kb)
    S.text(d, (940, 395), "card issuer", 34, S.TXT, "Bold", "mm", k=kb)
    S.text(d, (940, 445), "makes a token", 30, S.DIM, "SemiBold", "mm", k=kb)
    kt = kin(T, 3.0)
    S.arrow(d, (1120, 420), (1260, 420), S.LINE, 6, kt)
    phone(d, (1420, 440), 330, kt)
    S.box(d, (1355, 400, 1485, 465), SEC, None, 14, 0, kt, shadow=False)
    S.text(d, (1420, 432), "7305", 34, S.ON_ACCENT, "Bold", "mm", k=kt, mono=True)
    S.text(d, (1420, 500), "token", 28, S.TXT, "Bold", "mm", k=kt)
    S.pill(d, (1660, 300), "example numbers", 22, S.LINE, kin(T, 3.4))
    items = [("Token + one-time code", "your real number stays out of the shop", SEC, 4.6),
             ("Unlock first", "face, fingerprint or passcode", OK, 6.0),
             ("Lost phone?", "cancel the token, keep your card", POWER, 7.4)]
    for i, (a, b, col, st) in enumerate(items):
        kk = kin(T, st)
        if kk <= 0.01: continue
        x = 130 + i * 560
        card(d, x, 650 + drop(T, st, 30), 530, 160, a, b, col, kk, 36, 26)

def s_beyond(d, t, dur):
    S.chrome(d, "BONUS · YOUR PHONE", "The same trick, everywhere", "Many transit cards and door badges work this way. An NFC tag can hold a link, and a tap can start pairing.", t, dur)
    T = tl(t, dur)
    tiles = [("Transit cards", "tap in, tap out", FIELD), ("Door badges", "many work this way", POWER),
             ("NFC tags", "a sticker holding a link", SEC), ("Quick pairing", "tap to start Bluetooth", DATA)]
    for i, (a, b, col) in enumerate(tiles):
        st = 0.5 + i * 1.6
        kk = kin(T, st)
        if kk <= 0.01: continue
        x = 140 + i * 420
        y = 270 + drop(T, st, 40)
        S.box(d, (x, y, x + 390, y + 560), S.PANEL, None, 26, 0, kk)
        c = (x + 195, y + 200)
        if i == 0:
            S.box(d, (c[0] - 130, c[1] - 40, c[0] - 100, c[1] + 120), DARK, None, 8, 0, kk, shadow=False)
            S.box(d, (c[0] + 100, c[1] - 40, c[0] + 130, c[1] + 120), DARK, None, 8, 0, kk, shadow=False)
            S.box(d, (c[0] - 100, c[1] + 10, c[0] - 20, c[1] + 30), POWER, None, 6, 0, kk, shadow=False)
            bank_card(d, (c[0] + 10, c[1] - 70), 170, kk, coil=1, chip=0, col=(40, 140, 120), turns=3)
        elif i == 1:
            S.box(d, (c[0] - 90, c[1] - 120, c[0] + 90, c[1] + 130), (176, 132, 96), None, 10, 0, kk)
            dot(d, (c[0] + 60, c[1] + 10), 10, GOLD, kk)
            S.box(d, (c[0] - 70, c[1] - 70, c[0] + 10, c[1] + 50), mix(S.PANEL, DARK, 0.1), None, 14, 0, kk, shadow=False)
        elif i == 2:
            S.box(d, (c[0] - 110, c[1] - 110, c[0] + 110, c[1] + 110), mix(S.PANEL, SEC, 0.15), None, 30, 0, kk)
            pts = coil_pts(c[0] - 90, c[1] - 90, c[0] + 90, c[1] + 90, 4, 14)
            S.line(d, grow(pts, prog(T, st, st + 1.5)), COPPER, 4, kk)
            S.box(d, (c[0] - 20, c[1] - 20, c[0] + 20, c[1] + 20), GOLD, None, 6, 0, kk, shadow=False)
        else:
            arc = [(c[0] + 100 * math.cos(u), c[1] + 10 - 110 * math.sin(u)) for u in np.linspace(0, math.pi, 40)]
            S.line(d, arc, DARK, 16, kk)
            for sx in (-1, 1):
                S.box(d, (c[0] + sx * 100 - 32, c[1] - 10, c[0] + sx * 100 + 32, c[1] + 90), DATA, None, 20, 0, kk)
        S.text(d, (x + 195, y + 430), a, 40, S.TXT, "Bold", "mm", k=kk)
        S.text(d, (x + 195, y + 485), b, 28, S.DIM, "SemiBold", "mm", k=kk)

def s_recap(d, t, dur):
    S.chrome(d, "RECAP", "Tap. Beep. Paid.", "No battery: the reader powers the card. Dips one way, load changes back. A few cm. A new code every tap.", t, dur)
    T = tl(t, dur)
    cards = [("1", "No battery", "the reader's field powers it", POWER), ("2", "Two coils", "induction, like a transformer", FIELD),
             ("3", "Dips and tugs", "the card changes its load", DATA), ("4", "A few cm", "the field fades very fast", OK),
             ("5", "One-time codes", "a recorded tap can't pay", SEC), ("6", "Phones: tokens", "a stand-in card number", S.HILITE)]
    for i, (n, a, b, c) in enumerate(cards):
        st = 0.4 + i * 1.1
        k = kin(T, st)
        if k <= 0.01: continue
        col, row = i % 3, i // 3
        x, y = 150 + col * 550, 270 + row * 270 + drop(T, st, 50)
        S.box(d, (x, y, x + 510, y + 230), S.PANEL, None, 24, 0, k)
        S.circle(d, (x + 70, y + 70), 40 * max(0.01, popk(T, st + 0.1)), c, None, k=k)
        S.text(d, (x + 70, y + 70), n, 38, S.ON_ACCENT, "Bold", "mm", k=k)
        S.text(d, (x + 125, y + 70), a, 38, S.TXT, "Bold", "lm", k=k)
        S.text(d, (x + 40, y + 165), b, 28, S.DIM, "SemiBold", "lm", k=k)

def s_end(d, t, dur):
    T = tl(t, dur)
    k = kin(T, 0.3, 0.6)
    S.pill(d, (W // 2, 230 + drop(T, 0.3, 30)), "NEXT EPISODE", 30, S.ACCENT, k)
    S.text(d, (W // 2, 330), "How does a solar panel turn sunlight into electricity?", 62, S.TXT, "Bold", "mm", k=kin(T, 0.8, 0.6))
    ke = kin(T, 1.8)
    # a generic panel: a grid of cells, with a sun and rays
    x0, y0, n, m, c = 860, 470, 6, 4, 76
    poly(d, [(x0, y0), (x0 + n * c, y0), (x0 + n * c - 60, y0 + m * c * 0.75), (x0 - 60, y0 + m * c * 0.75)], (40, 60, 110), ke)
    for i in range(m):
        for j in range(n):
            ax = x0 + j * c - 60 * (i / m)
            ay = y0 + i * c * 0.75
            poly(d, [(ax + 4, ay + 4), (ax + c - 4, ay + 4), (ax + c - 4 - 15, ay + c * 0.75 - 4), (ax + 4 - 15, ay + c * 0.75 - 4)],
                 (60, 96, 170), ke, shadow=False)
    sun = (600, 520)
    S.circle(d, sun, 70, POWER, None, k=ke)
    if T > 3.0:
        for j in range(4):
            u = (t * 0.5 + j / 4) % 1
            p0, p1 = (sun[0] + 80, sun[1] + 10 + j * 20), (x0 + 60 + j * 110, y0 + 80 + j * 30)
            p = (p0[0] + (p1[0] - p0[0]) * u, p0[1] + (p1[1] - p0[1]) * u)
            S.line(d, [p0, p], mix(S.BG, POWER, 0.8), 5, kin(T, 3.0))
    S.text(d, (W // 2, 900), "Subscribe so you don't miss it", 40, S.TXT, "SemiBold", "mm", k=kin(T, 3.4))

SCENES = [("01_hook", s_hook, 12), ("02_cover", s_cover, 12),
          ("03_myth1", s_myth1, 12), ("04_inside", s_inside, 12), ("05_reader", s_reader, 12), ("06_induct", s_induct, 12),
          ("07_power", s_power, 12), ("08_down", s_down, 12), ("09_up", s_up, 12), ("10_numbers", s_numbers, 12),
          ("11_myth2", s_myth2, 12), ("12_falloff", s_falloff, 12), ("13_threshold", s_threshold, 12), ("14_could", s_could, 12),
          ("15_clash", s_clash, 12),
          ("16_myth3", s_myth3, 12), ("17_dialogue", s_dialogue, 12), ("18_secret", s_secret, 12), ("19_replay", s_replay, 12),
          ("20_truth", s_truth, 12),
          ("21_phone", s_phone, 12), ("22_token", s_token, 12), ("23_beyond", s_beyond, 12),
          ("24_recap", s_recap, 12), ("25_end", s_end, 8)]

NARRATION = {
 "01_hook": "You hold a card near a terminal. Beep. Paid. It takes well under a second, from a few centimetres away. There's no plug, no battery, and no button to press. So how does a flat piece of plastic hold a whole conversation with a machine it never even touches?",
 "02_cover": "Today, we're busting three common myths about tap-to-pay. Myth one: the card has a battery inside. Along the way, we'll meet the big idea: two coils and a magnetic field. Myth two: someone can read your card from across a room. Myth three: every tap gives your card away. And a bonus: how your phone pays.",
 "03_myth1": "Myth one. The card must have a battery in it. After all, it runs a tiny computer chip, and it talks to the terminal. Something has to supply the energy for that. So let's look inside the card, and find out where its power really comes from.",
 "04_inside": "If you could see through the plastic, you'd find just two things. A coil of very thin wire, or a flat printed track, looping a few times around the edge of the card. That's the antenna. And a tiny chip, joined to the two ends of that coil. That's all. There's no battery anywhere.",
 "05_reader": "So the energy has to come from outside. The terminal has a coil too, hidden under the spot where you tap. It drives an alternating current through that coil, swinging back and forth thirteen point five six million times a second. And that current creates a magnetic field, which loops out above the reader, and keeps flipping direction.",
 "06_induct": "Now bring the card close. Some of that changing magnetic field passes through the card's coil. And here's the key physics: a changing magnetic field through a coil creates a voltage in it. That's electromagnetic induction, discovered by Michael Faraday in eighteen thirty-one. The two coils act like a transformer, with an air gap in the middle.",
 "07_power": "That voltage swings back and forth too, but a chip needs steady power. So the card sends it through a rectifier, which makes the current flow one way. Then a small capacitor smooths out the bumps. And the chip wakes up. The card runs entirely on energy from the reader's field. Myth one is false. There's no battery.",
 "08_down": "Now they need to talk. Reader to card is the easy direction. The reader sends bits by briefly weakening its own field, in a carefully timed pattern. The card keeps an eye on the energy it's receiving, spots those short dips, and decodes them as ones and zeros.",
 "09_up": "Card to reader is the clever part. The card has no power to transmit a signal of its own. Instead, it switches a small load on and off across its coil. So it draws a little more energy, then a little less. The reader notices those tiny changes in its own coil, and reads them as data. This is called load modulation.",
 "10_numbers": "A few numbers. The field runs at thirteen point five six megahertz. The basic data rate is a hundred and six kilobits per second, and faster rates exist. Payment cards follow a standard called I S O fourteen four four three. And terminals are designed to work over just a few centimetres, about four at most. That short range is deliberate.",
 "11_myth2": "Myth two. A thief with a hidden reader could walk past and grab your card from across the room. It's a popular worry. But remember how this works. Before the card can say anything at all, the reader's field has to power it up. So how far does that field really reach?",
 "12_falloff": "Right next to a small coil, the magnetic field is strong. But it fades very fast. Once you're a few coil widths away, doubling the distance cuts the field to about one eighth. Compare that with light from a lamp, which only drops to a quarter. The field isn't a beam. It mostly stays wrapped around the reader.",
 "13_threshold": "And the card's chip needs a minimum amount of energy to wake up. Payment systems are designed to work out to about four centimetres. Further away, the field quickly becomes too weak, so the card simply stays asleep, and says nothing. In lab experiments, researchers with large antennas have stretched that to tens of centimetres. Still nothing like across a room.",
 "14_could": "So could someone press a reader right up against your bag on a crowded train? Within a few centimetres, that's possible in principle. But across a room, the card never even wakes up. So myth two is mostly false. And as we'll see next, even a stolen tap is far less useful than you might think.",
 "15_clash": "That short range has a handy side effect. Tap your whole wallet with two contactless cards inside, and both may wake up and answer. The reader has an anti-collision step to tell cards apart, and a payment terminal will normally ask you to present just one card. It should never guess which account to charge.",
 "16_myth3": "Myth three. Every tap sends out your card number, so anyone who records one tap can copy your card, and pay with it. This one has a grain of truth in it. So let's listen in on what the card and the terminal actually say to each other during a payment.",
 "17_dialogue": "It's a short conversation. The terminal asks which payment applications the card supports, and picks one. Then it sends the details of this payment: the amount, the date, and a fresh random number it has just made up. The card answers with a short code, created for this one transaction only. The terminal sends that on to the bank.",
 "18_secret": "Here's how that code is made. Inside the chip is a secret key, put there by the bank, and the chip is built never to reveal it. The chip mixes that key with the amount, the date, the terminal's random number, and a counter that goes up with every transaction. Out comes a one-time code. The bank has a copy of the key, so it can check it.",
 "19_replay": "Now imagine a thief records that whole conversation, and plays it back later. The next terminal sends a different random number, and the bank expects a higher counter. The old code was made for the old numbers, so it doesn't match, and the payment is declined. A recorded tap can't simply be replayed to pay again.",
 "20_truth": "So where's the grain of truth? On many cards, a reader held up close can still see the card number and the expiry date. But the secret key never leaves the chip, and the three-digit security code printed on the back isn't sent at all. So myth three is mostly false.",
 "21_phone": "Bonus: your phone. It has its own coil antenna, and an NFC controller chip. It can act as a reader, making the field itself to read a tag or a card. Or it can act like a card, which is what happens when you pay. To the terminal, it's the same kind of conversation it would have with a plastic card.",
 "22_token": "And phone wallets add an extra layer. When you add a card, your real card number is usually swapped for a stand-in number, called a token, tied to that one device. The phone sends the token and a one-time code, not your real number. You usually unlock with your face, fingerprint or passcode first. Lose the phone, and the token can be cancelled, while your card keeps working.",
 "23_beyond": "And the same trick is everywhere. Many transit cards and office door badges work this way. A small sticker called an NFC tag can hold a web link, and your phone powers it up and reads it, just like a terminal reads a card. And some headphones and speakers use a quick tap to start pairing over Bluetooth.",
 "24_recap": "Let's recap! A contactless card has no battery: the reader's field powers it, coil to coil, by induction. The reader talks by dipping its field, and the card answers by changing how much energy it draws. The field fades very fast, so the range is just a few centimetres. Every payment gets its own one-time code. And phones add a stand-in number on top.",
 "25_end": "Next episode: how does a solar panel turn sunlight into electricity? Subscribe so you don't miss it!",
}
OUTPUT = "how_tap_to_pay_works_ep24_narrated.mp4"

def render(name, fn, dur): S.render_to("ep24", name, fn, dur)

if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(S.preview("ep24", SCENES))
