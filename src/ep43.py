"""Tech 101, episode 43: How does video streaming keep playing when your internet slows down?
(compression, buffering and adaptive bitrate)
Style: blueprint. Format: myth-buster (three common beliefs about streaming, tested one by one)."""
import math, sys, random
import style
from style import clamp, prog, mix

S = style.get("blueprint")
W, H, FPS = S.W, S.H, S.FPS
VOICE, SPEED, LANG = S.VOICE, S.SPEED, S.LANG
BG, PANEL, LINE, TXT, DIM = S.BG, S.PANEL, S.LINE, S.TXT, S.DIM
CYAN, AMBER, GREEN, RED, PURPLE, BLUE = S.ACCENT, S.HILITE, S.GOOD, S.BAD, S.EXTRA, S.BLUE
F = S.fade

# one colour per idea, the same in every scene
NET = (255, 128, 96)       # connection speed
BUF = (150, 230, 200)      # the buffer
KEY = AMBER                # keyframes
PRED = CYAN                # predicted frames
SERVER = PURPLE
# the little test picture used everywhere (an invented scene)
SKY, SKY2, SUN = (40, 70, 130), (90, 140, 200), (255, 200, 90)
HILL1, HILL2, BALL = (50, 130, 95), (34, 95, 70), (255, 96, 96)
# example bitrate ladder (Mbit/s), lowest to highest
LADDER = [("240p", 0.4, PURPLE), ("480p", 1.4, BLUE), ("720p", 3.0, CYAN), ("1080p", 5.0, GREEN), ("4K", 16.0, AMBER)]

BASE = 10.0
def tl(t, dur): return t * BASE / max(dur, 1e-6)
def kin(T, a, d=0.5): return prog(T, a, a + d)

# ---------------- drawing helpers ----------------
def dot(d, x, y, r, col, k=1.0):
    if k > 0.01: d.ellipse([x - r, y - r, x + r, y + r], fill=F(col, k))

def tx(d, x, y, s, size=30, col=TXT, k=1.0, w="Bold", a="mm", mono=False): S.text(d, (x, y), s, size, col, w, a, mono, k)

def card(d, x0, y0, x1, y1, col, k=1.0): S.box(d, (x0, y0, x1, y1), PANEL, col, 18, 4, k)

def hill_back(u): return 0.62 + 0.08 * math.sin(u * 4.5 + 0.3)
def hill_front(u): return 0.80 + 0.05 * math.sin(u * 8 + 1)

def scene_col(u, v, bx, asp, ball=True):
    if ball and ((u - bx) * asp) ** 2 + (v - 0.5) ** 2 < 0.075 ** 2: return BALL
    if v > hill_front(u): return HILL2
    if v > hill_back(u): return HILL1
    if ((u - 0.78) * asp) ** 2 + (v - 0.24) ** 2 < 0.11 ** 2: return SUN
    return mix(SKY, SKY2, v)

def ball_x(T): return 0.2 + 0.6 * (0.5 + 0.5 * math.sin(T * 0.9))

def picture(d, x0, y0, w, h, k=1.0, T=0.0, block=0, bx=None, ball=True, outline=LINE):
    """The invented test picture: sky, sun, two hills and a moving ball. block > 0 draws it as coarse squares."""
    if k <= 0.01: return
    bx = ball_x(T) if bx is None else bx
    if block <= 0:
        n = 10
        for i in range(n):
            d.rectangle([x0, y0 + h * i / n, x0 + w, y0 + h * (i + 1) / n + 1], fill=F(mix(SKY, SKY2, (i + 0.5) / n), k))
        sx, sy, sr = x0 + 0.78 * w, y0 + 0.24 * h, 0.11 * h
        d.ellipse([sx - sr, sy - sr, sx + sr, sy + sr], fill=F(SUN, k))
        for f, col in ((hill_back, HILL1), (hill_front, HILL2)):
            pts = [(x0 + w * u, y0 + h * f(u)) for u in [j / 40 for j in range(41)]]
            d.polygon(pts + [(x0 + w, y0 + h), (x0, y0 + h)], fill=F(col, k))
        if ball:
            r, cx, cy = 0.075 * h, x0 + bx * w, y0 + 0.5 * h
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=F(BALL, k))
    else:
        nx, ny = max(1, round(w / block)), max(1, round(h / block))
        cw, ch, asp = w / nx, h / ny, w / h
        for i in range(nx):
            for j in range(ny):
                c = scene_col((i + 0.5) / nx, (j + 0.5) / ny, bx, asp, ball)
                d.rectangle([x0 + i * cw, y0 + j * ch, x0 + (i + 1) * cw, y0 + (j + 1) * ch], fill=F(c, k))
    if outline: d.rectangle([x0, y0, x0 + w, y0 + h], outline=F(outline, k), width=3)

def spinner(d, cx, cy, r, T, k=1.0):
    if k <= 0.01: return
    for i in range(8):
        a = 2 * math.pi * i / 8
        b = ((i - T * 8) % 8) / 8
        dot(d, cx + r * math.cos(a), cy + r * math.sin(a), r * 0.2, mix(BG, TXT, 0.25 + 0.75 * b), k)

def player(d, x0, y0, w, h, k=1.0, T=0.0, block=0, q=None, qcol=CYAN, played=0.3, buffered=0.5, spin=0.0, bx=None):
    """A generic video player: picture, progress bar (played and buffered), quality badge."""
    if k <= 0.01: return
    S.box(d, (x0, y0, x0 + w, y0 + h), PANEL, LINE, 14, 3, k)
    pw, ph = w - 28, h - 74
    picture(d, x0 + 14, y0 + 14, pw, ph, k, T, block, bx)
    if spin > 0.01:
        d.rounded_rectangle([x0 + w / 2 - 80, y0 + 14 + ph / 2 - 80, x0 + w / 2 + 80, y0 + 14 + ph / 2 + 80], 24, fill=F((10, 14, 28), k * spin))
        spinner(d, x0 + w / 2, y0 + 14 + ph / 2, 46, T, k * spin)
    by, bxa, bxb = y0 + h - 30, x0 + 30, x0 + w - 30
    d.rounded_rectangle([bxa, by - 5, bxb, by + 5], 5, fill=F(mix(BG, LINE, 0.35), k))
    d.rounded_rectangle([bxa, by - 5, bxa + (bxb - bxa) * clamp(buffered), by + 5], 5, fill=F(mix(BG, BUF, 0.6), k))
    d.rounded_rectangle([bxa, by - 5, bxa + (bxb - bxa) * clamp(played), by + 5], 5, fill=F(CYAN, k))
    dot(d, bxa + (bxb - bxa) * clamp(played), by, 11, TXT, k)
    if q: S.pill(d, (x0 + w - 96, y0 + 54), q, 28, qcol, k)

def stamp(d, x, y, s, col, k=1.0, size=56):
    if k <= 0.01: return
    f = S.font(size, "Black")
    tw = d.textlength(s, font=f)
    sc = 1 + 0.4 * (1 - clamp(k * 1.5))
    d.rounded_rectangle([x - tw / 2 - 30, y - size * 0.8, x + tw / 2 + 30, y + size * 0.8], 14, outline=F(col, k), width=int(7 * sc))
    tx(d, x, y, s, int(size * sc), col, k, "Black")

def server(d, x, y, s, col=SERVER, k=1.0, label=None):
    if k <= 0.01: return
    for i in range(3):
        yy = y - s * 0.75 + i * s * 0.52
        d.rounded_rectangle([x - s * 0.6, yy, x + s * 0.6, yy + s * 0.42], 8, fill=F(PANEL, k), outline=F(col, k), width=4)
        dot(d, x + s * 0.38, yy + s * 0.21, s * 0.06, GREEN, k)
        d.line([x - s * 0.42, yy + s * 0.21, x + s * 0.12, yy + s * 0.21], fill=F(col, k), width=4)
    if label: tx(d, x, y + s * 0.95, label, 28, col, k)

def house(d, x, y, s, col=TXT, k=1.0):
    if k <= 0.01: return
    d.polygon([(x - s * 0.6, y - s * 0.4), (x, y - s * 0.95), (x + s * 0.6, y - s * 0.4)], fill=F(col, k))
    d.rectangle([x - s * 0.45, y - s * 0.42, x + s * 0.45, y + s * 0.3], fill=F(mix(BG, col, 0.5), k))
    d.rectangle([x - s * 0.12, y - s * 0.1, x + s * 0.12, y + s * 0.3], fill=F(BG, k))

def tank(d, x0, y0, w, h, level, k=1.0, col=BUF, ticks=True):
    if k <= 0.01: return
    lv = clamp(level)
    if lv > 0.005: d.rectangle([x0 + 6, y0 + h - (h - 12) * lv - 6, x0 + w - 6, y0 + h - 6], fill=F(mix(BG, col, 0.75), k))
    d.rounded_rectangle([x0, y0, x0 + w, y0 + h], 12, outline=F(LINE, k), width=5)
    if ticks:
        for i in range(1, 4):
            yy = y0 + h * i / 4
            d.line([x0 + w - 30, yy, x0 + w - 6, yy], fill=F(LINE, k), width=3)

def axes(d, x0, y0, x1, y1, k=1.0, xl=None, yl=None):
    if k <= 0.01: return
    S.arrow(d, (x0, y1), (x1, y1), DIM, 4, k); S.arrow(d, (x0, y1), (x0, y0), DIM, 4, k)
    if xl: tx(d, x1, y1 + 32, xl, 26, DIM, k, "Medium", "rm")
    if yl: tx(d, x0 + 14, y0 - 4, yl, 26, DIM, k, "Medium", "lm")

def ladder_grid(d, x0, y0, cw, chh, ncol, k=1.0, T=0.0, reveal=None, path=None, dim_others=0.0, labels=True, gap=8):
    """Rows = rungs of the ladder (top = highest), columns = chunks."""
    n = len(LADDER)
    for r in range(n):
        name, mb, col = LADDER[n - 1 - r]
        y = y0 + r * (chh + gap)
        if labels:
            tx(d, x0 - 24, y + chh / 2 - 14, name, 32, col, k, a="rm")
            tx(d, x0 - 24, y + chh / 2 + 18, f"{mb:g} Mbit/s", 22, DIM, k, "Medium", "rm")
        for c in range(ncol):
            kk = k * (reveal(c, r) if reveal else 1.0)
            if kk <= 0.01: continue
            chosen = path is not None and path[c] == n - 1 - r
            f = 1.0 if (path is None or chosen) else 1 - 0.7 * dim_others
            x = x0 + c * (cw + gap)
            d.rounded_rectangle([x, y, x + cw, y + chh], 8, fill=F(mix(BG, col, 0.55 * f), kk), outline=F(mix(BG, col, f), kk), width=3 if not chosen else 5)
            if chosen: d.rectangle([x + 4, y + 4, x + 14, y + chh - 4], fill=F(KEY, kk))

def bitrate_of(t): return 5.0 if t < 22 else 1.4 if t < 44 else 3.0 if t < 50 else 5.0
def speed_of(t): return 20.0 if t < 18 else 2.5 if t < 40 else 20.0

# ======================= chapter 0 =======================
def s_hook(d, t, dur):
    T = tl(t, dur)
    k = kin(T, 0.1)
    sp = 20 if T < 3 else (3 if T < 7.5 else 20)
    q, blk, qc = ("1080p", 0, GREEN) if T < 4.2 else (("480p", 20, BLUE) if T < 8.2 else (("720p", 9, CYAN) if T < 9.1 else ("1080p", 0, GREEN)))
    played = 0.25 + 0.035 * T
    buf = played + (0.25 if T < 3 else max(0.12, 0.25 - 0.06 * (T - 3)) if T < 7.5 else min(0.25, 0.12 + 0.08 * (T - 7.5)))
    player(d, 150, 250, 1060, 620, k, T, blk, q, qc, played, buf)
    k2 = kin(T, 0.6)
    tx(d, 1520, 330, "your internet", 34, DIM, k2, "Medium")
    card(d, 1300, 370, 1740, 560, NET, k2)
    tx(d, 1520, 440, f"{sp} Mbit/s", 64, NET, k2)
    tx(d, 1520, 510, "dropping" if 3 <= T < 7.5 else "steady", 30, RED if 3 <= T < 7.5 else GREEN, k2)
    k3 = kin(T, 4.6)
    tx(d, 1520, 650, "video: still playing", 38, GREEN, k3)
    tx(d, 1520, 705, "just a little softer", 32, TXT, k3, "Medium")
    S.chrome(d, "", "", "Your internet slows right down. The video keeps playing, just a little softer.", t, dur)

def s_cover(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "", "Three myths about streaming", "True or false? We'll test each one, and see what your player is deciding.", t, dur)
    items = [("MYTH 1", "A video is sent as a", "series of pictures"), ("MYTH 2", "You're downloading", "one big file"), ("MYTH 3", "Buffering means your", "internet is too slow")]
    for i, (n, a, b) in enumerate(items):
        kk = kin(T, 0.8 + i * 1.6)
        x = 150 + i * 560
        card(d, x, 290, x + 500, 760, AMBER, kk)
        tx(d, x + 250, 360, n, 40, AMBER, kk)
        tx(d, x + 250, 500, a, 36, TXT, kk, "SemiBold"); tx(d, x + 250, 550, b, 36, TXT, kk, "SemiBold")
        tx(d, x + 250, 690, "true or false?", 30, DIM, kin(T, 1.4 + i * 1.6), "Medium")

# ======================= 1: myth 1 =======================
def s_myth1(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 1 · MYTH 1", "\"A video is a series of pictures\"", "One full H D picture: about 2 million pixels, 3 bytes each. Around 6 MB.", t, dur)
    k = kin(T, 0.2)
    picture(d, 140, 300, 760, 428, k, T)
    zx, zy, zs = 140 + 760 * 0.30, 300 + 428 * 0.60, 50
    d.rectangle([zx, zy, zx + zs, zy + zs], outline=F(TXT, kin(T, 1.6)), width=4)
    k2 = kin(T, 2.0)
    S.line(d, [(zx + zs, zy), (1000, 300)], DIM, 3, k2); S.line(d, [(zx + zs, zy + zs), (1000, 728)], DIM, 3, k2)
    g, cs = 6, 428 / 6
    for i in range(g):
        for j in range(g):
            u, v = 0.30 + (i + 0.5) / g * zs / 760, 0.60 + (j + 0.5) / g * zs / 428
            c = scene_col(u, v, ball_x(T), 760 / 428)
            c = mix(c, (255, 255, 255), 0.08 * ((i + j) % 2))
            d.rectangle([1000 + i * cs, 300 + j * cs, 1000 + (i + 1) * cs - 3, 300 + (j + 1) * cs - 3], fill=F(c, k2))
    k3 = kin(T, 3.2)
    tx(d, 1640, 330, "one pixel =", 32, DIM, k3, "Medium")
    for i, (a, c) in enumerate((("red", RED), ("green", GREEN), ("blue", BLUE))):
        d.rounded_rectangle([1480 + i * 110, 370, 1580 + i * 110, 440], 10, fill=F(mix(BG, c, 0.5), k3), outline=F(c, k3), width=3)
        tx(d, 1530 + i * 110, 405, "1 byte", 22, TXT, k3)
    rows = [("1920 × 1080", "≈ 2 million pixels", 4.4), ("× 3 bytes", "of colour each", 5.6), ("≈ 6 MB", "for one picture", 6.8)]
    for i, (a, b, st) in enumerate(rows):
        kk = kin(T, st)
        tx(d, 1640, 520 + i * 90, a, 44 if i < 2 else 56, AMBER if i == 2 else TXT, kk)
        tx(d, 1640, 560 + i * 90, b, 24, DIM, kk, "Medium")

def s_raw(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 1 · MYTH 1", "Thirty pictures a second", "Raw pictures: about 1.5 gigabits a second. A typical H D stream: about 5 megabits.", t, dur)
    k = kin(T, 0.2)
    for i in range(6):
        off = (5 - i) * 26
        picture(d, 160 + off, 300 + off * 0.6, 420, 236, k, T + i * 0.3, 0, None, True, LINE)
    tx(d, 470, 650, "× 30 every second", 40, TXT, kin(T, 1.0))
    tx(d, 470, 700, "≈ 186 MB a second", 34, DIM, kin(T, 1.6), "Medium")
    k2 = kin(T, 2.6)
    x0, wmax = 900, 900
    tx(d, x0, 330, "raw pictures", 34, RED, k2, a="lm")
    d.rounded_rectangle([x0, 360, x0 + wmax * kin(T, 2.8, 1.2), 430], 10, fill=F(RED, k2))
    tx(d, x0 + wmax, 470, "≈ 1,500 Mbit/s", 34, RED, kin(T, 3.6), a="rm")
    k3 = kin(T, 4.4)
    tx(d, x0, 560, "typical H D stream", 34, GREEN, k3, a="lm")
    d.rounded_rectangle([x0, 590, x0 + 6, 660], 3, fill=F(GREEN, k3))
    tx(d, x0 + 30, 625, "≈ 5 Mbit/s", 34, GREEN, k3, a="lm")
    k4 = kin(T, 6.0)
    card(d, x0 + 330, 700, x0 + 900, 830, AMBER, k4)
    tx(d, x0 + 615, 765, "about 300 × smaller", 44, AMBER, k4)
    S.pill(d, (x0 + 130, 765), "typical values", 24, DIM, kin(T, 6.4))

# ======================= 2: the squeeze =======================
def s_keyframe(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 2 · THE SQUEEZE", "Keyframes and predicted frames", "A full picture now and then. In between, frames that only describe the changes.", t, dur)
    n, fw, fh, gap, x0, y0 = 8, 186, 105, 24, 130, 300
    for i in range(n):
        kk = kin(T, 0.3 + i * 0.45)
        x = x0 + i * (fw + gap)
        key = i in (0, 7)
        bx = 0.25 + 0.06 * i
        if key: picture(d, x, y0, fw, fh, kk, 0, 0, bx, True, KEY)
        else:
            d.rectangle([x, y0, x + fw, y0 + fh], fill=F(mix(BG, PANEL, 0.7), kk), outline=F(PRED, kk), width=3)
            r = 0.075 * fh
            dot(d, x + (bx - 0.06) * fw, y0 + fh / 2, r, mix(BG, BALL, 0.3), kk)
            dot(d, x + bx * fw, y0 + fh / 2, r, BALL, kk)
            S.arrow(d, (x + (bx - 0.06) * fw - 20, y0 + fh / 2 + 26), (x + bx * fw + 14, y0 + fh / 2 + 26), PRED, 3, kk)
        tx(d, x + fw / 2, y0 + fh + 34, "KEY" if key else "P", 30, KEY if key else PRED, kk)
        hh = 300 if key else 34
        base = 790
        d.rounded_rectangle([x + 50, base - hh * kin(T, 0.6 + i * 0.45, 0.8), x + fw - 50, base], 8, fill=F(KEY if key else PRED, kk))
    S.line(d, [(110, 790), (1830, 790)], LINE, 3, kin(T, 0.3))
    tx(d, 960, 520, "data needed for each frame", 30, DIM, kin(T, 2.0), "Medium")
    S.pill(d, (960, 590), "sizes illustrative", 24, DIM, kin(T, 4.0))

def s_motion(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 2 · THE SQUEEZE", "Motion vectors", "For each block: copy it from the last frame, shifted a little, then add a small fix.", t, dur)
    k = kin(T, 0.2)
    fw, fh = 700, 394
    ax, bxx, y0 = 150, 1070, 290
    picture(d, ax, y0, fw, fh, k, 0, 0, 0.42)
    picture(d, bxx, y0, fw, fh, k, 0, 0, 0.56)
    tx(d, ax + fw / 2, y0 + fh + 40, "previous frame", 32, DIM, k, "Medium")
    tx(d, bxx + fw / 2, y0 + fh + 40, "current frame", 32, DIM, k, "Medium")
    k2 = kin(T, 1.4)
    nb = 10
    bw = fw / nb
    if k2 > 0.01:
        for i in range(1, nb): d.line([bxx + i * bw, y0, bxx + i * bw, y0 + fh], fill=F(mix(BG, TXT, 0.45), k2), width=1)
        for j in range(1, int(fh / bw) + 1): d.line([bxx, y0 + j * bw, bxx + fw, y0 + j * bw], fill=F(mix(BG, TXT, 0.45), k2), width=1)
    k3 = kin(T, 3.0)
    ci, cj = int(0.56 * nb), int((fh / 2) / bw)
    cx0, cy0 = bxx + ci * bw, y0 + cj * bw
    d.rectangle([cx0, cy0, cx0 + bw, cy0 + bw], outline=F(AMBER, k3), width=5)
    sx0 = ax + ci * bw - 0.14 * fw
    d.rectangle([sx0, cy0, sx0 + bw, cy0 + bw], outline=F(AMBER, kin(T, 4.0)), width=5)
    p = kin(T, 4.6, 1.2)
    if p > 0.01:
        S.arrow(d, (sx0 + bw / 2, cy0 - 20), (sx0 + bw / 2 + (cx0 - sx0) * p, cy0 - 20), AMBER, 6, p)
    k5 = kin(T, 6.2)
    card(d, 560, 770, 1360, 860, AMBER, k5)
    tx(d, 960, 815, "send: \"copy from over there\" + a small fix", 32, TXT, k5)

def s_colour(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 2 · THE SQUEEZE", "More tricks", "Colour is stored at lower resolution, and detail we'd hardly notice is rounded away.", t, dur)
    rnd = random.Random(3)
    k = kin(T, 0.3)
    tx(d, 330, 290, "brightness", 34, TXT, k)
    for i in range(12):
        for j in range(12):
            v = 60 + int(150 * (0.5 + 0.5 * math.sin(i * 0.7 + j * 0.4)) * (0.7 + 0.3 * rnd.random()))
            d.rectangle([150 + i * 30, 330 + j * 30, 150 + i * 30 + 28, 330 + j * 30 + 28], fill=F((v, v, v), k))
    tx(d, 330, 730, "full detail", 30, GREEN, k)
    k2 = kin(T, 1.8)
    tx(d, 780, 290, "colour", 34, TXT, k2)
    for i in range(6):
        for j in range(6):
            c = mix(BLUE, AMBER, 0.5 + 0.5 * math.sin(i * 0.9 + j * 0.6))
            d.rectangle([600 + i * 60, 330 + j * 60, 600 + i * 60 + 58, 330 + j * 60 + 58], fill=F(c, k2))
    tx(d, 780, 730, "a quarter of the detail", 30, AMBER, k2)
    tx(d, 780, 775, "(eyes are less sharp for colour)", 24, DIM, k2, "Medium")
    k3 = kin(T, 3.6)
    steps = [("raw pictures", 1.0, RED), ("+ only send changes", 0.30, AMBER), ("+ colour at lower detail", 0.16, PURPLE), ("+ round off fine detail", 0.035, GREEN)]
    for i, (a, f, c) in enumerate(steps):
        kk = kin(T, 3.6 + i * 1.1)
        y = 340 + i * 110
        tx(d, 1130, y, a, 30, c, kk, a="lm")
        d.rounded_rectangle([1130, y + 24, 1130 + max(8, 640 * kin(T, 3.7 + i * 1.1, 0.8) * f), y + 64], 8, fill=F(c, kk))
    tx(d, 1450, 800, "1.5 Gbit/s → a few Mbit/s", 32, TXT, kin(T, 8.0))
    S.pill(d, (1660, 290), "not to scale", 22, DIM, k3)

def s_blocky(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 2 · THE SQUEEZE", "Myth 1: false", "What travels is mostly changes. With too few bits, you see blocks and smudges.", t, dur)
    k = kin(T, 0.2)
    picture(d, 150, 330, 700, 394, k, T)
    tx(d, 500, 770, "enough bits", 34, GREEN, k)
    k2 = kin(T, 1.6)
    picture(d, 1070, 330, 700, 394, k2, T, 30)
    tx(d, 1420, 770, "too few bits for the scene", 34, RED, k2)
    stamp(d, 960, 270, "MYTH 1: FALSE", RED, kin(T, 3.4, 0.4), 50)

# ======================= 3: myth 2 =======================
def s_myth2(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 3 · MYTH 2", "\"You're downloading one big file\"", "The video is cut into short chunks, often 2 to 10 seconds, fetched one by one.", t, dur)
    k = kin(T, 0.2)
    x0, x1, y = 140, 1780, 330
    n = 12
    cw = (x1 - x0) / n
    sep = 14 * kin(T, 2.0, 1.0)
    for i in range(n):
        xa = x0 + i * cw + sep * (i - n / 2) / n * 2
        d.rounded_rectangle([xa, y, xa + cw - sep * 0.6, y + 110], 8, fill=F(mix(BG, CYAN, 0.35), k), outline=F(CYAN, k), width=3)
        d.rectangle([xa + 4, y + 4, xa + 12, y + 106], fill=F(KEY, kin(T, 2.6)))
        tx(d, xa + cw / 2, y + 55, f"{i + 1}", 34, TXT, kin(T, 2.2))
    tx(d, x0, y - 30, "one video", 30, DIM, k, "Medium", "lm")
    for i in range(1, n):
        xx = x0 + i * cw
        d.line([xx, y - 16, xx, y + 126], fill=F(AMBER, kin(T, 0.8 + i * 0.08) * (1 - kin(T, 2.4))), width=4)
    k3 = kin(T, 3.4)
    S.pill(d, (1600, y + 165), "each chunk: a few seconds", 26, AMBER, k3)
    for i in range(5):
        kk = kin(T, 3.6 + i * 0.9)
        yy = 560 + i * 60
        tx(d, 200, yy, f"GET  /video/chunk_{i + 1}", 32, TXT, kk, "Bold", "lm", True)
        tx(d, 760, yy, "→ arrived", 30, GREEN, kin(T, 4.1 + i * 0.9), "Medium", "lm")
    k4 = kin(T, 4.6)
    card(d, 1100, 560, 1780, 790, BLUE, k4)
    tx(d, 1440, 625, "ordinary web requests", 36, BLUE, k4)
    tx(d, 1440, 690, "the same kind that loads", 30, TXT, k4, "Medium")
    tx(d, 1440, 735, "a web page", 30, TXT, k4, "Medium")

def s_ladder(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 3 · MYTH 2", "The bitrate ladder", "Every chunk is made several times, from low quality to high. Same moment, different squeeze.", t, dur)
    ladder_grid(d, 420, 270, 150, 82, 8, kin(T, 0.2), T, reveal=lambda c, r: kin(T, 0.6 + c * 0.35 + (4 - r) * 0.25))
    tx(d, 420 + 4 * 158, 750, "chunks →", 30, DIM, kin(T, 1.0), "Medium")
    S.pill(d, (1660, 750), "example ladder", 24, DIM, kin(T, 2.0))

def s_manifest(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 3 · MYTH 2", "The manifest: a menu", "First the player fetches a small text file listing every quality, and where each chunk is.", t, dur)
    k = kin(T, 0.2)
    card(d, 140, 270, 1060, 820, BLUE, k)
    tx(d, 180, 320, "manifest (simplified)", 30, BLUE, k, "Bold", "lm", True)
    rows = [("4K", "16.0"), ("1080p", "5.0"), ("720p", "3.0"), ("480p", "1.4"), ("240p", "0.4")]
    for i, (a, b) in enumerate(rows):
        kk = kin(T, 1.0 + i * 0.5)
        col = LADDER[4 - i][2]
        y = 400 + i * 62
        tx(d, 180, y, f"{a:<6}{b:>5} Mbit/s  /{a}/chunk_N", 30, col, kk, "Bold", "lm", True)
    tx(d, 180, 740, "chunk length: 4 s", 30, DIM, kin(T, 3.8), "Bold", "lm", True)
    k2 = kin(T, 4.4)
    S.arrow(d, (1090, 540), (1240, 540), TXT, 6, k2)
    player(d, 1270, 380, 520, 330, k2, T, 0, None, CYAN, 0.05, 0.1)
    tx(d, 1530, 750, "your player reads it", 30, TXT, k2, "Medium")
    k3 = kin(T, 6.0)
    S.pill(d, (1420, 300), "HLS", 30, AMBER, k3); S.pill(d, (1600, 300), "DASH", 30, AMBER, k3)
    tx(d, 1510, 345, "two common formats", 24, DIM, k3, "Medium")

def s_switch(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 3 · MYTH 2", "Pick a rung, chunk by chunk", "Each chunk starts with a keyframe, so the player can switch at any chunk.", t, dur)
    path = [3, 3, 3, 2, 1, 1, 2, 3]
    p = kin(T, 1.0, 5.0)
    ncol = 8
    ladder_grid(d, 420, 270, 150, 82, ncol, kin(T, 0.2), T, path=path, dim_others=kin(T, 0.6))
    pts = [(420 + c * 158 + 75, 270 + (4 - path[c]) * 90 + 41) for c in range(ncol)]
    S.line(d, style.grow(pts, p), TXT, 5, kin(T, 1.0))
    if p > 0.01:
        gp = style.grow(pts, p)
        dot(d, gp[-1][0], gp[-1][1], 14, TXT, 1)
    k2 = kin(T, 6.4)
    d.rectangle([1500, 770, 1514, 812], fill=F(KEY, k2))
    tx(d, 1530, 791, "= keyframe at the start", 28, DIM, k2, "Medium", "lm")
    tx(d, 420, 791, "good  →  worse  →  better", 30, TXT, kin(T, 3.0), "SemiBold", "lm")

# ======================= 4: the delivery =======================
def s_cdn(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 4 · THE DELIVERY", "Copies close to you", "Chunks are plain web files, so copies sit on servers near viewers: a content delivery network.", t, dur)
    k = kin(T, 0.2)
    server(d, 260, 520, 120, SERVER, k, "original copy")
    tx(d, 260, 330, "far away", 30, DIM, k, "Medium")
    edges = [(980, 360), (1060, 560), (940, 760)]
    for i, (ex, ey) in enumerate(edges):
        kk = kin(T, 1.4 + i * 0.6)
        pts = [(330, 520), (ex - 70, ey)]
        S.line(d, style.grow(pts, kin(T, 1.0 + i * 0.6, 1.0)), mix(BG, SERVER, 0.6), 4, kk)
        server(d, ex, ey, 70, BLUE, kk)
    tx(d, 1000, 285, "nearby copies", 30, BLUE, kin(T, 2.0))
    homes = [(1560, 340), (1700, 470), (1520, 600), (1680, 720), (1430, 800)]
    for j, (hx, hy) in enumerate(homes):
        kk = kin(T, 3.2 + j * 0.3)
        house(d, hx, hy, 70, TXT, kk)
        ex, ey = edges[min(2, j * 3 // 5)]
        S.line(d, [(ex + 60, ey), (hx - 50, hy - 20)], mix(BG, CYAN, 0.5), 3, kk)
        ph = (T * 0.6 + j * 0.23) % 1.0
        if T > 4.5: d.rounded_rectangle([ex + 60 + (hx - 50 - ex - 60) * ph - 14, ey + (hy - 20 - ey) * ph - 9, ex + 60 + (hx - 50 - ex - 60) * ph + 14, ey + (hy - 20 - ey) * ph + 9], 4, fill=F(CYAN, kk))
    S.pill(d, (1580, 250), "short trip for most chunks", 24, CYAN, kin(T, 5.4))

def s_verdict2(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 4 · THE DELIVERY", "Myth 2: false", "Not one file: a long series of small ones, each with a quality chosen as you go.", t, dur)
    stamp(d, 960, 300, "MYTH 2: FALSE", RED, kin(T, 0.4, 0.4), 50)
    items = [("many small chunks", CYAN), ("several qualities each", GREEN), ("often from nearby", BLUE)]
    for i, (a, c) in enumerate(items):
        kk = kin(T, 1.6 + i * 0.9)
        x = 170 + i * 540
        card(d, x, 420, x + 500, 540, c, kk)
        tx(d, x + 250, 480, a, 36, c, kk)
    k2 = kin(T, 5.0)
    for i in range(9):
        ph = (T * 0.35 + i / 9) % 1.0
        col = LADDER[[3, 3, 2, 1, 1, 2, 3, 3, 3][i]][2]
        x = 1500 - 1100 * ph
        d.rounded_rectangle([x, 640, x + 100, 700], 8, fill=F(mix(BG, col, 0.6), k2 * clamp(ph * 5) * clamp((1 - ph) * 5)), outline=F(col, k2 * clamp(ph * 5) * clamp((1 - ph) * 5)), width=3)
    tx(d, 960, 780, "so who chooses each quality, and how?", 38, AMBER, kin(T, 6.0))

# ======================= 5: myth 3 =======================
def s_tank(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 5 · MYTH 3", "\"Buffering means slow internet\"", "The buffer is a tank: chunks pour in, playback drains one second of video per second.", t, dur)
    k = kin(T, 0.2)
    x0, y0, w, h = 760, 300, 400, 440
    lv = 0.55 + 0.12 * math.sin(T * 0.8)
    tank(d, x0, y0, w, h, lv, k)
    rnd = random.Random(4)
    for i in range(6):
        ph = (T * 0.5 + i / 6) % 1.0
        top = y0 + h - (h - 12) * lv - 30
        yy = 240 + (top - 240) * ph
        col = LADDER[rnd.choice([2, 3, 3])][2]
        if T > 1.0: d.rounded_rectangle([x0 + 120 + rnd.random() * 120, yy, x0 + 210 + rnd.random() * 120, yy + 34], 6, fill=F(col, k * clamp((1 - ph) * 4)))
    tx(d, x0 - 40, 340, "chunks arrive", 34, CYAN, kin(T, 1.0), a="rm")
    tx(d, x0 - 40, 382, "(download)", 28, DIM, kin(T, 1.0), "Medium", "rm")
    k2 = kin(T, 2.4)
    S.line(d, [(x0 + w / 2, y0 + h), (x0 + w / 2, y0 + h + 50), (1300, y0 + h + 50)], BUF, 10, k2)
    player(d, 1310, 600, 460, 250, k2, T, 0, None, CYAN, 0.4, 0.7)
    tx(d, 1540, 560, "1 second of video", 30, BUF, k2)
    tx(d, 1540, 520, "playback drains", 30, BUF, k2)
    tx(d, 560, 640, "buffer", 40, BUF, kin(T, 3.6), a="rm")
    tx(d, 560, 690, f"{int(30 * lv)} s of video", 30, TXT, kin(T, 3.6), "Medium", "rm")
    S.pill(d, (450, 770), "example level", 24, DIM, kin(T, 4.2))

def s_measure(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 5 · MYTH 3", "Timing every chunk", "A 4 second chunk at 5 Mbit/s is 20 megabits. Arriving in 1 second means about 20 Mbit/s.", t, dur)
    k = kin(T, 0.2)
    p = kin(T, 1.2, 2.0)
    x0, x1, y = 220, 1100, 360
    server(d, 160, y + 20, 70, BLUE, k)
    player(d, 1130, 270, 300, 200, k, T, 0, None, CYAN, 0.3, 0.5)
    S.line(d, [(230, y + 20), (1120, y + 20)], LINE, 3, k)
    cx = x0 + (x1 - x0 - 160) * p
    d.rounded_rectangle([cx, y - 6, cx + 160, y + 46], 8, fill=F(mix(BG, GREEN, 0.6), k), outline=F(GREEN, k), width=3)
    tx(d, cx + 80, y + 20, "4 s @ 5 Mbit/s", 22, TXT, k)
    # stopwatch
    k2 = kin(T, 1.0)
    sx, sy = 1640, 380
    d.ellipse([sx - 110, sy - 110, sx + 110, sy + 110], outline=F(TXT, k2), width=6)
    a = -math.pi / 2 + 2 * math.pi * p
    d.line([sx, sy, sx + 90 * math.cos(a), sy + 90 * math.sin(a)], fill=F(AMBER, k2), width=7)
    tx(d, sx, sy + 150, f"{p * 1.0:.1f} s", 40, AMBER, k2)
    k3 = kin(T, 3.6)
    lines = [("4 s × 5 Mbit/s = 20 megabits", TXT), ("= 2.5 MB of data", DIM), ("20 megabits in 1 s ≈ 20 Mbit/s", NET)]
    for i, (s, c) in enumerate(lines):
        tx(d, 220, 600 + i * 70, s, 40 if i != 1 else 32, c, kin(T, 3.6 + i * 1.0), "Bold", "lm")
    k4 = kin(T, 6.2)
    vals = [18, 22, 19, 21, 20]
    for i, v in enumerate(vals):
        d.rounded_rectangle([1260 + i * 90, 820 - v * 9, 1320 + i * 90, 820], 6, fill=F(NET, kin(T, 6.2 + i * 0.25)))
    S.line(d, [(1240, 820 - 20 * 9), (1700, 820 - 20 * 9)], AMBER, 4, kin(T, 7.6))
    tx(d, 1480, 590, "running estimate", 30, AMBER, kin(T, 7.6))
    S.pill(d, (1000, 600), "worked example", 24, DIM, k4)

def s_rules(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 5 · MYTH 3", "Two kinds of rule", "Pick by measured speed, with a safety margin, or by how full the tank is. Many blend both.", t, dur)
    k = kin(T, 0.3)
    card(d, 130, 260, 930, 840, NET, k)
    tx(d, 530, 310, "by speed", 42, NET, k)
    est, margin = 6.0, 0.8
    for i, (name, mb, col) in enumerate(LADDER):
        y = 760 - i * 82
        w = 560 * min(1.0, mb / 16)
        ok = mb <= est * margin
        best = name == "720p"
        kk = kin(T, 0.8 + i * 0.3)
        tx(d, 260, y, name, 30, col, kk, a="rm")
        d.rounded_rectangle([290, y - 24, 290 + max(12, w), y + 24], 8, fill=F(mix(BG, col, 0.75 if ok else 0.25), kk), outline=F(TXT, kk) if best and T > 3.6 else None, width=4)
    lx = 290 + 560 * est * margin / 16
    S.line(d, [(lx, 380), (lx, 790)], NET, 4, kin(T, 2.4))
    tx(d, lx + 12, 395, "estimate 6 Mbit/s, keep 20% spare", 24, NET, kin(T, 2.4), "SemiBold", "lm")
    tx(d, 530, 810, "→ choose 720p", 30, TXT, kin(T, 3.6))
    k2 = kin(T, 4.6)
    card(d, 990, 260, 1790, 840, BUF, k2)
    tx(d, 1390, 310, "by the tank", 42, BUF, k2)
    tx0, ty0, tw, th = 1060, 370, 240, 420
    lv = 0.5 + 0.42 * math.sin(T * 0.9)
    for j, (c, a) in enumerate(((RED, "low: go down"), (AMBER, "middle: hold"), (GREEN, "full: go up"))):
        yb = ty0 + th - j * th / 3
        d.rectangle([tx0 - 26, yb - th / 3 + 4, tx0 - 10, yb - 4], fill=F(c, k2))
        zone = min(2, int(clamp(lv, 0, 0.999) * 3))
        tx(d, 1360, yb - th / 6, a, 34, c if zone == j else mix(BG, c, 0.4), k2, a="lm")
    tank(d, tx0, ty0, tw, th, lv, k2, BUF, False)

def s_drop(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 5 · MYTH 3", "When your internet slows down", "Speed drops. The player steps down, lives off the buffer, then climbs back up.", t, dur)
    k = kin(T, 0.2)
    x0, x1, ya0, ya1 = 220, 1720, 270, 560
    axes(d, x0, ya0, x1, ya1, k, None, "Mbit/s")
    tmax = 60
    X = lambda tt: x0 + (x1 - x0 - 30) * tt / tmax
    Y = lambda v: ya1 - (ya1 - ya0 - 30) * v / 20
    p = kin(T, 0.6, 7.0)
    tn = tmax * p
    for v in (5, 10, 15, 20):
        tx(d, x0 - 14, Y(v), str(v), 22, DIM, k, "Medium", "rm")
    sp = [(X(tt / 2), Y(speed_of(tt / 2))) for tt in range(0, int(tn * 2) + 1)]
    if len(sp) > 1: d.line(sp, fill=F(NET, k), width=5)
    i = 0
    while i < tn:
        j = min(tn, i + 1)
        b = bitrate_of(i)
        col = {5.0: GREEN, 3.0: CYAN, 1.4: BLUE}[b]
        d.rectangle([X(i), Y(b) - 4, X(j), Y(b) + 4], fill=F(col, k))
        i += 1
    tx(d, X(4), Y(20) - 26, "your connection", 26, NET, k, "SemiBold", "lm")
    tx(d, X(4), Y(5) - 26, "quality chosen", 26, GREEN, k, "SemiBold", "lm")
    # buffer panel
    yb0, yb1 = 640, 840
    axes(d, x0, yb0, x1, yb1, kin(T, 0.4), "time →", "buffer")
    def buf(tt):
        if tt < 18: return 30
        if tt < 22: return 30 - 2 * (tt - 18)
        if tt < 26: return 22 - 0.25 * (tt - 22)
        return min(30, 21 + 0.45 * (tt - 26))
    bp = [(X(tt / 2), yb1 - 170 * buf(tt / 2) / 30) for tt in range(0, int(tn * 2) + 1)]
    if len(bp) > 1: d.line(bp, fill=F(BUF, k), width=5)
    for tt, s, c in ((18, "speed drops", NET), (22, "steps down", BLUE), (40, "speed back", NET), (44, "climbs back", CYAN)):
        if tn > tt:
            kk = clamp((tn - tt) / 3)
            S.line(d, [(X(tt), ya0 + 20), (X(tt), yb1)], mix(BG, c, 0.5), 2, kk)
            tx(d, X(tt) + 8, ya0 + 22 + (24 if tt in (22, 44) else 0), s, 22, c, kk, "SemiBold", "lm")
    S.pill(d, (1580, 660), "illustrative", 22, DIM, kin(T, 2.0))

def s_start(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 5 · MYTH 3", "Why videos often start blurry", "Empty tank, little known about your connection: start low, then climb.", t, dur)
    k = kin(T, 0.2)
    lvl = 0 if T < 2 else 1 if T < 4 else 2 if T < 6 else 3
    blk = [40, 22, 10, 0][lvl]
    name, _, col = LADDER[lvl]
    player(d, 140, 280, 860, 520, k, T, blk, name, col, 0.02 + 0.01 * T, 0.05 + 0.04 * T)
    x0, y1 = 1150, 760
    for i in range(4):
        kk = kin(T, 0.5 + i * 2.0)
        nm, _, c = LADDER[i]
        d.rounded_rectangle([x0 + i * 120, y1 - 80 - i * 90, x0 + i * 120 + 100, y1], 8, fill=F(mix(BG, c, 0.6), kk), outline=F(c, kk), width=3)
        tx(d, x0 + i * 120 + 50, y1 + 30, nm, 26, c, kk)
    tx(d, x0 + 230, 300, "first few chunks", 32, TXT, k)
    tank(d, 1690, 380, 110, 380, clamp(T / 9) * 0.8, k, BUF, False)
    tx(d, 1745, 800, "buffer", 26, BUF, k)

def s_stall(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 5 · MYTH 3", "When it really stalls", "A sudden, deep drop, a skip ahead, or a live stream with almost no tank.", t, dur)
    k = kin(T, 0.2)
    x0, x1, y0, y1 = 180, 1000, 300, 700
    axes(d, x0, y0, x1, y1, k, "time →", None)
    p = kin(T, 0.6, 5.0)
    tn = 40 * p
    X = lambda tt: x0 + (x1 - x0 - 30) * tt / 40
    spd = lambda tt: 300 if tt < 12 else 8
    bf = lambda tt: 280 if tt < 12 else max(0, 280 - 12 * (tt - 12))
    a = [(X(tt / 2), y1 - spd(tt / 2)) for tt in range(int(tn * 2) + 1)]
    b = [(X(tt / 2), y1 - bf(tt / 2)) for tt in range(int(tn * 2) + 1)]
    if len(a) > 1: d.line(a, fill=F(NET, k), width=5)
    if len(b) > 1: d.line(b, fill=F(BUF, k), width=5)
    tx(d, X(1), y1 - 330, "connection", 26, NET, k, "SemiBold", "lm")
    tx(d, X(1), y1 - 250, "buffer", 26, BUF, k, "SemiBold", "lm")
    if tn > 12: tx(d, X(12) + 10, y1 - 40, "into a tunnel", 26, NET, clamp((tn - 12) / 3), "SemiBold", "lm")
    if tn > 35.3: tx(d, X(35.3) - 40, y1 - 75, "empty", 28, RED, clamp((tn - 35.3) / 2))
    spin = clamp((tn - 35.3) / 2)
    player(d, 1100, 290, 680, 400, k, T if spin < 0.5 else 4.0, 18, "240p", PURPLE, 0.5, 0.5, spin, None)
    k2 = kin(T, 6.6)
    card(d, 1100, 730, 1780, 840, AMBER, k2)
    tx(d, 1440, 785, "live: can't fill far ahead of now", 32, AMBER, k2)

def s_verdict3(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 5 · MYTH 3", "Myth 3: mostly false", "The spinning wheel means the tank ran dry. A slow but steady line just gets a softer picture.", t, dur)
    stamp(d, 960, 280, "MYTH 3: MOSTLY FALSE", AMBER, kin(T, 0.4, 0.4), 46)
    for i, (a, b, c, blk, sp, st) in enumerate((("slow but steady", "→ softer picture", GREEN, 14, 0.0, 1.6), ("drops out, or swings wildly", "→ tank runs dry → wait", RED, 14, 1.0, 3.6))):
        kk = kin(T, st); x = 170 + i * 820
        player(d, x, 380, 760, 360, kk, T, blk, None, CYAN, 0.4, 0.45 if i == 0 else 0.4, sp)
        tx(d, x + 380, 780, a, 34, c, kk)
        tx(d, x + 380, 828, b, 28, TXT, kk, "Medium")

# ======================= 6: in your home =======================
def s_auto(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 6 · IN YOUR HOME", "Leave it on auto", "Force the top quality and the player can't step down when the line dips. So it waits.", t, dur)
    p = kin(T, 1.0, 6.0)
    tn = 30 * p
    for i, (a, c, fixed, st) in enumerate((("Auto", GREEN, False, 0.3), ("Fixed at top quality", RED, True, 0.3))):
        k = kin(T, st); y0 = 290 + i * 290
        card(d, 140, y0, 1780, y0 + 250, c, k)
        tx(d, 180, y0 + 40, a, 38, c, k, a="lm")
        X = lambda tt: 560 + 1050 * tt / 30
        S.line(d, [(560, y0 + 210), (1640, y0 + 210)], LINE, 3, k)
        def lvl(tt):
            if tt < 10: return 1.0
            if fixed: return max(0.0, 1.0 - (tt - 10) / 9)
            return max(0.75, 1.0 - (tt - 10) / 16)
        pts = [(X(tt / 2), y0 + 210 - 150 * lvl(tt / 2)) for tt in range(int(tn * 2) + 1)]
        if len(pts) > 1: d.line(pts, fill=F(BUF, k), width=5)
        tx(d, 540, y0 + 130, "buffer", 26, BUF, k, "SemiBold", "rm")
        if tn > 10: tx(d, X(10), y0 + 40, "line dips", 26, NET, clamp((tn - 10) / 2), "SemiBold", "lm")
        if fixed:
            sp = clamp((tn - 19) / 2)
            if sp > 0: spinner(d, X(23), y0 + 150, 30, T, k * sp); tx(d, X(23) + 50, y0 + 150, "waiting", 30, RED, k * sp, a="lm")
        else:
            if tn > 14: tx(d, X(18), y0 + 165, "steps down, keeps playing", 30, GREEN, clamp((tn - 14) / 2), a="lm")

def s_wifi(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 6 · IN YOUR HOME", "Often the slow part is indoors", "Distance, walls and other devices sharing the line. Moving closer, or a cable, often helps.", t, dur)
    k = kin(T, 0.2)
    x0, y0, x1, y1 = 140, 280, 1040, 840
    d.rectangle([x0, y0, x1, y1], outline=F(LINE, k), width=6)
    d.line([620, y0, 620, 600], fill=F(LINE, k), width=6); d.line([620, 700, 620, y1], fill=F(LINE, k), width=6)
    d.line([x0, 560, 420, 560], fill=F(LINE, k), width=6)
    rx, ry = 300, 680
    d.rounded_rectangle([rx - 50, ry - 20, rx + 50, ry + 20], 8, fill=F(PANEL, k), outline=F(CYAN, k), width=4)
    d.line([rx - 30, ry - 20, rx - 40, ry - 60], fill=F(CYAN, k), width=4); d.line([rx + 30, ry - 20, rx + 40, ry - 60], fill=F(CYAN, k), width=4)
    tx(d, rx, ry + 50, "router", 26, CYAN, k)
    for j in range(5):
        r = 70 + ((T * 30 + j * 30) % 150)
        a = clamp(1 - (r - 70) / 160)
        d.ellipse([rx - r, ry - r, rx + r, ry + r], outline=F(CYAN, k * a * 0.8), width=3)
    px, py = 880, 720
    d.rounded_rectangle([px - 30, py - 55, px + 30, py + 55], 10, fill=F(PANEL, k), outline=F(TXT, k), width=4)
    tx(d, px, py + 90, "weak here", 26, RED, kin(T, 2.0))
    for i, (dx, dy, s) in enumerate(((800, 380, "TV"), (480, 400, "laptop"), (920, 470, "console"))):
        kk = kin(T, 2.6 + i * 0.4)
        d.rounded_rectangle([dx - 46, dy - 28, dx + 46, dy + 28], 6, fill=F(PANEL, kk), outline=F(PURPLE, kk), width=3)
        tx(d, dx, dy + 52, s, 24, PURPLE, kk, "Medium")
    tips = [("move closer to the router", GREEN), ("or use a cable", GREEN), ("fewer big downloads at once", AMBER)]
    for i, (s, c) in enumerate(tips):
        kk = kin(T, 4.4 + i * 1.0)
        card(d, 1140, 330 + i * 160, 1780, 450 + i * 160, c, kk)
        tx(d, 1460, 390 + i * 160, s, 34, c, kk)

# ======================= scorecard, recap and end =======================
def s_score(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "", "Scorecard", "", t, dur)
    rows = [("A video is sent as a series of pictures", "FALSE", "mostly changes", RED),
            ("You're downloading one big file", "FALSE", "many small chunks", RED),
            ("Buffering means your internet is too slow", "MOSTLY FALSE", "the tank ran dry", AMBER)]
    for i, (a, v, b, c) in enumerate(rows):
        kk = kin(T, 0.5 + i * 2.2); y = 300 + i * 200
        card(d, 140, y, 1780, y + 160, c, kk)
        tx(d, 190, y + 55, a, 40, TXT, kk, a="lm")
        tx(d, 190, y + 112, b, 30, DIM, kin(T, 1.4 + i * 2.2), "Medium", "lm")
        S.pill(d, (1600, y + 80), v, 34, c, kin(T, 1.2 + i * 2.2))

def s_recap(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "RECAP", "Five ideas, one smooth video", "Your player keeps measuring, and keeps choosing the rung that won't let the tank run dry.", t, dur)
    steps = [("Squeeze", "pictures become changes", KEY), ("Chunks", "a few seconds each", CYAN), ("Ladder", "several qualities, one menu", GREEN), ("Nearby", "copies close to you", BLUE), ("Choose", "measure, then pick a rung", BUF)]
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
    tx(d, W // 2, 500, "How does a cochlear implant", 68, TXT, k)
    tx(d, W // 2, 590, "let a deaf person hear?", 68, TXT, k)
    tx(d, W // 2, 740, "Subscribe so you don't miss it", 36, DIM, kin(T, 2.0, 1.0), "Medium")

SCENES = [("01_hook", s_hook, 8), ("02_cover", s_cover, 8),
          ("03_myth1", s_myth1, 8), ("04_raw", s_raw, 8),
          ("05_keyframe", s_keyframe, 8), ("06_motion", s_motion, 8), ("07_colour", s_colour, 8), ("08_blocky", s_blocky, 8),
          ("09_myth2", s_myth2, 8), ("10_ladder", s_ladder, 8), ("11_manifest", s_manifest, 8), ("12_switch", s_switch, 8),
          ("13_cdn", s_cdn, 8), ("14_verdict2", s_verdict2, 8),
          ("15_tank", s_tank, 8), ("16_measure", s_measure, 8), ("17_rules", s_rules, 8), ("18_drop", s_drop, 8),
          ("19_start", s_start, 8), ("20_stall", s_stall, 8), ("21_verdict3", s_verdict3, 8),
          ("22_auto", s_auto, 8), ("23_wifi", s_wifi, 8),
          ("24_score", s_score, 8), ("25_recap", s_recap, 8), ("26_end", s_end, 6)]

NARRATION = {
 "01_hook": "You're watching a video, and halfway through, your internet speed drops to a fraction of what it was. The video doesn't stop. Look closely, and the picture goes a little softer for a while, then sharpens again. That wasn't luck. Your video player chose to do that, on purpose.",
 "02_cover": "To see how, we'll test three things a lot of people believe about streaming. That a video is sent as a series of pictures. That you're downloading one big file. And that buffering simply means your internet is too slow. Along the way, we'll see what your player is quietly deciding, every few seconds.",
 "03_myth1": "Step one. Myth one: a video is sent as a series of pictures. It sounds reasonable. A video is just pictures, shown quickly. So let's do the maths for one full H D frame. That's nineteen twenty by ten eighty pixels, about two million, each with three bytes of colour. That's around six megabytes, for one picture.",
 "04_raw": "Now show thirty of those every second. That's about a hundred and eighty six megabytes a second, or roughly one and a half gigabits. A typical H D stream uses around five megabits a second. So sending raw pictures would need about three hundred times more. Something else must be going on.",
 "05_keyframe": "Step two: the squeeze. Most of the time, very little changes from one frame to the next. So the encoder sends a complete picture only now and then, called a keyframe. In between, it sends predicted frames, which only describe what changed. They can be a tiny fraction of the size.",
 "06_motion": "How does it describe a change? It cuts the picture into blocks. For each block, it searches the previous frame for the best match, and sends a motion vector: copy that block from over there, shifted a little. Then it adds a small correction for whatever the copy got wrong.",
 "07_colour": "There are more tricks. Our eyes see fine detail in brightness much better than in colour, so colour is usually stored at a quarter of the resolution. And fine detail we're unlikely to notice is rounded away. Put together, H D video shrinks from about one and a half gigabits a second to a few megabits.",
 "08_blocky": "So, myth one is false. Your screen shows pictures, but what travels down the wire is mostly instructions for changing the last one. And when there aren't enough bits to describe a busy scene, you see the side effect: smudges and blocky squares, especially in fast motion, like confetti or splashing water.",
 "09_myth2": "Step three. Myth two: you're downloading one big video file. You're not. Before it ever reaches you, the video is cut into short chunks, often between two and ten seconds long. Your player downloads them one after another, using the same kind of web request that loads a web page.",
 "10_ladder": "And here's the clever part. Every chunk is prepared several times, at different qualities. From low resolution and very few bits, all the way up to high resolution and many more. This set of versions is called a bitrate ladder. Each rung is the same moment of video, just squeezed by a different amount.",
 "11_manifest": "When you press play, the player first fetches a small text file called a manifest. Think of it as a menu. It lists every rung of the ladder, how many bits each one needs, and where to find every chunk. Two common formats for this are called H L S, and DASH.",
 "12_switch": "Now the player can choose, chunk by chunk. A high rung while the connection is good, a lower one when it isn't. Every chunk begins with a keyframe, so it doesn't need anything from the chunk before. That's why the switch is so smooth. The picture just gets softer, or sharper.",
 "13_cdn": "Step four: the delivery. Because chunks are ordinary web files, they can be copied to servers all over the world. A network of copies like this is called a content delivery network. Popular videos are often stored close to you, sometimes inside your own internet provider's network. So most chunks only travel a short distance.",
 "14_verdict2": "So myth two is false too. You're not downloading one file. You're downloading a long series of small ones, often from a server nearby, with a quality chosen for each one as you go. Which brings us to the big question: who does the choosing, and how?",
 "15_tank": "Step five. Myth three: buffering means your internet is too slow. First, what is a buffer? Picture a tank. Downloaded chunks pour in at the top. Playback drains it from the bottom, at exactly one second of video, every second. As long as the tank isn't empty, the picture keeps moving.",
 "16_measure": "Every time a chunk arrives, the player times it. Say a four second chunk at five megabits a second, that's twenty megabits, or two and a half megabytes, arrives in one second. That suggests a connection of about twenty megabits a second. The player keeps a running estimate from the last few chunks.",
 "17_rules": "Then it applies rules. One kind looks at the speed estimate, and picks the highest rung that fits comfortably underneath it, with a safety margin. Another kind looks at the tank. Plenty of video stored? Go higher. Running low? Drop down. Many real players blend the two.",
 "18_drop": "So here's what happens when your internet slows down. The next chunk takes longer than expected. The estimate falls, and the player steps down a rung or two. While it adjusts, it lives off the buffer, so the picture keeps moving. When the speed comes back, it climbs again, usually a step at a time.",
 "19_start": "That's also why many videos start blurry. At the very beginning, the tank is empty, and the player knows little about your connection. So it often starts on a low rung, to get the picture moving quickly. Then, as the buffer fills and the measurements come in, it climbs up the ladder.",
 "20_stall": "So when does it actually stall? When the drop is so sudden and so deep that even the lowest rung can't keep up, like a train going into a tunnel. Or when you skip ahead, and the tank starts empty. Live streams are more fragile, because they can't fill the tank far ahead of the live moment.",
 "21_verdict3": "So myth three is mostly false. The spinning wheel doesn't simply mean your internet is slow. It means the tank ran dry. A slow but steady connection usually just gets you a softer picture. A connection that vanishes, or swings wildly, is what really causes the wait.",
 "22_auto": "Step six: in your home. This explains a common mistake. In players that let you choose, forcing the top quality switches off the ladder. When your connection dips, the player can't step down, so it waits instead. Leaving it on auto lets it trade a little sharpness for smooth playback.",
 "23_wifi": "And if your videos often drop to a low rung, the slow part is frequently inside your home. Distance and walls weaken Wi-Fi, and other devices share the same connection. Moving closer to the router, or using a cable, often helps more than paying for a faster plan.",
 "24_score": "So, the scorecard. Video is sent as a series of pictures? False: it's mostly changes. You're downloading one big file? False: it's many small chunks. Buffering means your internet is too slow? Mostly false: it means the tank ran empty.",
 "25_recap": "Let's recap. Compression turns pictures into changes, hundreds of times smaller. The video is cut into chunks, and each one is made at several qualities. A manifest tells your player what's available. Servers nearby deliver it. And your player keeps measuring, and keeps choosing the rung that won't let the tank run dry.",
 "26_end": "Next episode: how does a cochlear implant let a deaf person hear? Subscribe so you don't miss it.",
}
OUTPUT = "how_video_streaming_works_ep43_narrated.mp4"

def render(name, fn, dur): S.render_to("ep43", name, fn, dur)

if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(S.preview("ep43", SCENES))
