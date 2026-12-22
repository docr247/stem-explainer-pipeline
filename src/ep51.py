"""Tech 101, episode 51: How does a computer make a random number?
(pseudo-random generators, seeds, and true randomness from physical noise).
Style: paper. Format: myth-buster (3 common beliefs, true or false)."""
import math, sys
import numpy as np
from PIL import Image, ImageDraw
import style
from style import clamp, ease, prog, pop, grow, mix
from ep5 import stamp, tick_mark, cross_mark
from ep15 import dashed, dot, poly, panel
from ep24 import card

S = style.get("paper")
W, H, FPS = S.W, S.H, S.FPS
VOICE, SPEED, LANG = S.VOICE, S.SPEED, S.LANG

# one colour per idea, used the same way in every scene
MYTH = S.BAD            # myths
PRNG = S.BLUE           # formula / pseudo-random
SEEDC = S.HILITE        # seeds
NOISE = S.ACCENT        # physical noise / true randomness
SECURE = S.GOOD         # secure generator / secrets
POOL = S.EXTRA          # entropy pool / mixing
DARK = (58, 58, 76)
DIE = (255, 255, 252)
CHIPC = (70, 74, 96)

# ---------------- timing helpers ----------------
BASE = 12.0
def tl(t, dur): return t * BASE / max(dur, 1e-6)
def kin(T, a, d=0.45): return prog(T, a, a + d)
def drop(T, a, dist=60): return (1 - pop(T, a, a + 0.6)) * dist
def popk(T, a, d=0.55): return pop(T, a, a + d)
def step_title(n, name): return f"STEP {n} · {name}"

# ---------------- numbers used on screen (all computed here) ----------------
def lcg(seed, a=5, c=3, m=16, n=17):
    out, x = [seed], seed
    for _ in range(n - 1):
        x = (a * x + c) % m; out.append(x)
    return out
SEQ = lcg(7)                     # 7, 6, 1, 8, 11, 10, 5, 12, 15, 14, 9, 0, 3, 2, 13, 4, 7
assert SEQ[16] == 7 and len(set(SEQ[:16])) == 16

def p_run(n, r):
    """Probability that n fair coin flips contain a run of >= r identical results."""
    dp, hit = {1: 1.0}, 0.0
    for _ in range(1, n):
        nd = {}
        for L, p in dp.items():
            if L + 1 >= r: hit += p * 0.5
            else: nd[L + 1] = nd.get(L + 1, 0) + p * 0.5
            nd[1] = nd.get(1, 0) + p * 0.5
        dp = nd
    return hit
P4 = p_run(20, 4)                # ~0.768
assert 0.76 < P4 < 0.775

def longest_run(s):
    best = cur = 1
    for a, b in zip(s, s[1:]):
        cur = cur + 1 if a == b else 1; best = max(best, cur)
    return best
# a real random sequence (fixed rng seed so the video is reproducible) and a "human-made" one that alternates a lot
_rng = np.random.default_rng(2024)
while True:
    REAL = "".join("H" if v else "T" for v in _rng.integers(0, 2, 20))
    if longest_run(REAL) == 5: break
HUMAN = "HTHHTHTTHTHTHHTHTTHT"
assert longest_run(HUMAN) == 2

# toy lattice generator: x -> (21x + 1) mod 256 (full period), pairs (x_n, x_n+1)
LAT = lcg(1, 21, 1, 256, 257)
SECONDS_PER_DAY = 24 * 60 * 60   # 86,400
MT_OUTPUTS = 624                 # Mersenne Twister state: 624 x 32-bit words
KEY128 = 2 ** 128                # ~3.4e38

def noise_vals(n, seed=5):
    r = np.random.default_rng(seed)
    v = r.normal(0, 1, n)
    v = np.convolve(v, np.ones(3) / 3, mode="same")
    return v / np.max(np.abs(v))
NV = noise_vals(600)

# ---------------- drawing helpers ----------------
PIPS = {1: [(0, 0)], 2: [(-1, -1), (1, 1)], 3: [(-1, -1), (0, 0), (1, 1)], 4: [(-1, -1), (1, -1), (-1, 1), (1, 1)],
        5: [(-1, -1), (1, -1), (0, 0), (-1, 1), (1, 1)], 6: [(-1, -1), (1, -1), (-1, 0), (1, 0), (-1, 1), (1, 1)]}

def die(d, c, s, face, k, col=DIE, pip=DARK, st=None):
    st = st or S
    if k <= 0.01: return
    x, y = c
    st.box(d, (x - s / 2, y - s / 2, x + s / 2, y + s / 2), col, None, int(s * 0.18), 0, k)
    for px, py in PIPS[face]:
        st.circle(d, (x + px * s * 0.27, y + py * s * 0.27), s * 0.085, pip, None, k=k, shadow=False)

def coin(d, c, r, side, k, st=None):
    st = st or S
    if k <= 0.01: return
    col = SEEDC if side == "H" else PRNG
    st.circle(d, c, r, mix(col, DARK, 0.15), None, k=k)
    st.circle(d, c, r * 0.8, col, None, k=k, shadow=False)
    st.text(d, c, side, int(r * 1.0), st.ON_ACCENT, "Bold", "mm", k=k)

def cpu(d, c, s, k, label="CPU", st=None, col=CHIPC):
    st = st or S
    if k <= 0.01: return
    x, y = c
    for i in range(5):
        o = (i - 2) * s * 0.18
        for a, b in (((x + o, y - s * 0.62), (x + o, y - s * 0.5)), ((x + o, y + s * 0.5), (x + o, y + s * 0.62)),
                     ((x - s * 0.62, y + o), (x - s * 0.5, y + o)), ((x + s * 0.5, y + o), (x + s * 0.62, y + o))):
            st.line(d, [a, b], st.LINE, max(3, int(s * 0.05)), k)
    st.box(d, (x - s / 2, y - s / 2, x + s / 2, y + s / 2), col, None, int(s * 0.1), 0, k)
    st.text(d, c, label, int(s * 0.24), st.ON_ACCENT, "Bold", "mm", k=k)

def lock(d, c, s, k, col=SECURE, open_=0.0, st=None):
    st = st or S
    if k <= 0.01: return
    x, y = c
    lift = open_ * s * 0.25
    pts = [(x - s * 0.28, y - s * 0.05 - lift)]
    for i in range(21):
        a = math.pi + math.pi * i / 20
        pts.append((x + s * 0.28 * math.cos(a), y - s * 0.05 - lift + s * 0.34 * math.sin(a)))
    st.line(d, pts, DARK, max(4, int(s * 0.09)), k)
    st.box(d, (x - s * 0.42, y - s * 0.08, x + s * 0.42, y + s * 0.5), col, None, int(s * 0.1), 0, k)
    st.circle(d, (x, y + s * 0.16), s * 0.07, DARK, None, k=k, shadow=False)
    d.rectangle([x - s * 0.025, y + s * 0.16, x + s * 0.025, y + s * 0.32], fill=st.fade(DARK, k))

def clockface(d, c, r, k, sec=0.0, st=None):
    st = st or S
    if k <= 0.01: return
    st.circle(d, c, r, st.PANEL, None, k=k)
    d.ellipse([c[0] - r, c[1] - r, c[0] + r, c[1] + r], outline=st.fade(DARK, k), width=max(3, int(r * 0.07)))
    for i in range(12):
        a = i / 12 * 2 * math.pi
        st.line(d, [(c[0] + r * 0.8 * math.sin(a), c[1] - r * 0.8 * math.cos(a)),
                    (c[0] + r * 0.9 * math.sin(a), c[1] - r * 0.9 * math.cos(a))], DARK, 3, k)
    st.line(d, [c, (c[0] + r * 0.45 * math.sin(1.9), c[1] - r * 0.45 * math.cos(1.9))], DARK, max(4, int(r * 0.08)), k)
    a = sec / 60 * 2 * math.pi
    st.line(d, [c, (c[0] + r * 0.75 * math.sin(a), c[1] - r * 0.75 * math.cos(a))], SEEDC, max(3, int(r * 0.04)), k)
    st.circle(d, c, r * 0.06, DARK, None, k=k, shadow=False)

def bit_cell(d, x, y, b, s, k, col=None, st=None, dim=False):
    st = st or S
    if k <= 0.01: return
    col = col or NOISE
    c = mix(st.PANEL, col, 0.25) if dim else (col if b == "1" else mix(st.PANEL, col, 0.35))
    st.box(d, (x, y, x + s, y + s), c, None, int(s * 0.2), 0, k, shadow=False)
    st.text(d, (x + s / 2, y + s / 2), b, int(s * 0.6), st.ON_ACCENT if (b == "1" and not dim) else st.TXT, "Bold", "mm", k=k)

def number_tile(d, c, s, n, k, col=PRNG, st=None, size=None):
    st = st or S
    if k <= 0.01: return
    x, y = c
    st.box(d, (x - s / 2, y - s / 2, x + s / 2, y + s / 2), col, None, int(s * 0.22), 0, k)
    st.text(d, c, str(n), size or int(s * 0.5), st.ON_ACCENT, "Bold", "mm", k=k)

def noise_trace(d, box, k, t, col=NOISE, speed=40, width=4, thresh=False, st=None):
    st = st or S
    if k <= 0.01: return
    x0, y0, x1, y1 = box
    n = 160
    off = int(t * speed)
    ym = (y0 + y1) / 2
    pts = []
    for i in range(n):
        v = NV[(i + off) % len(NV)]
        pts.append((x0 + (x1 - x0) * i / (n - 1), ym - v * (y1 - y0) * 0.45))
    if thresh: dashed(d, (x0, ym), (x1, ym), DARK, 3, k, 18, st=st)
    st.line(d, pts, col, width, k)
    return off

def myth_card(d, t, dur, n, quote, icon):
    T = tl(t, dur)
    k = kin(T, 0.3)
    oy = drop(T, 0.3, 70)
    S.box(d, (260, 260 + oy, 1660, 800 + oy), S.PANEL, None, 30, 0, k)
    S.pill(d, (380, 320 + oy), f"MYTH {n}", 34, MYTH, k, anchor="lm")
    for i, ln in enumerate(quote):
        S.text(d, (380, 410 + i * 88 + oy), ln, 68, S.TXT, "Bold", "la", k=kin(T, 0.8 + i * 0.3))
    S.text(d, (380, 730 + oy), "“common belief”", 30, S.DIM, "SemiBold", "lm", k=kin(T, 1.4))
    icon(d, T, (1420, 590 + oy), kin(T, 1.6), t)
    if T > 7.6:
        stamp(d, (1390, 300), "TRUE OR FALSE?", S.HILITE, 46, -6, kin(T, 7.6), popk(T, 7.6))

def verdict(d, T, at, txt, c=(960, 840), size=44, ang=-4):
    if T > at: stamp(d, c, txt, MYTH, size, ang, kin(T, at), popk(T, at))

# ================= scenes =================
def s_hook(d, t, dur):
    S.chrome(d, "", "Pick a random number", "A computer follows exact rules. So how can it pick a number nobody could predict? Usually, it fakes it.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.2)
    panel(d, (110, 250, 860, 860), "", S.DIM, k)
    # dice tumbling, then stopping
    for q, (cx, cy) in enumerate(((330, 470), (620, 560))):
        rolling = T < 3.0
        face = 1 + int((t * 9 + q * 3) % 6) if rolling else (4, 2)[q]
        die(d, (cx, cy - 30 * abs(math.sin(t * 6 + q)) * (1 if rolling else 0)), 170, face, kin(T, 0.4 + q * 0.3))
    S.pill(d, (485, 780), "you: easy", 30, SEEDC, kin(T, 1.0))
    kc = kin(T, 3.4)
    cpu(d, (1180, 520), 300, kc)
    S.text(d, (1180, 520 + 0), "", 10, S.TXT, k=kc)
    rules = ["same input", "same steps", "same output"]
    for q, s in enumerate(rules):
        S.pill(d, (1600, 380 + q * 110), s, 32, PRNG, kin(T, 4.2 + q * 0.6))
    if T > 6.4:
        stamp(d, (1180, 790), "SO WHERE'S THE DICE?", MYTH, 40, -4, kin(T, 6.4), popk(T, 6.4))
    if T > 9.0:
        stamp(d, (1560, 270), "IT FAKES IT", S.HILITE, 46, 5, kin(T, 9.0), popk(T, 9.0))

def s_cover(d, t, dur):
    S.chrome(d, "", "Three myths to bust", "Three common beliefs about random numbers. True or false? Plus seeds, streaks, noise and secret keys.", t, dur)
    T = tl(t, dur)
    items = [("MYTH 1", "The random numbers in your apps are truly random"),
             ("MYTH 2", "Computers can't make true randomness at all"),
             ("MYTH 3", "Any random number is fine for a password")]
    for i, (a, b) in enumerate(items):
        st = 0.5 + i * 1.6
        kk = kin(T, st)
        if kk <= 0.01: continue
        y = 280 + i * 170 + drop(T, st, 40)
        S.box(d, (200, y, 1720, y + 140), S.PANEL, None, 26, 0, kk)
        S.pill(d, (250, y + 70), a, 30, MYTH, kk, anchor="lm")
        S.text(d, (490, y + 70), b, 44, S.TXT, "Bold", "lm", k=kk)
        S.text(d, (1650, y + 70), "?", 70, S.HILITE, "Bold", "mm", k=kin(T, st + 0.5))
    for q, (s, col) in enumerate((("seeds", SEEDC), ("streaks", PRNG), ("noise", NOISE), ("secret keys", SECURE))):
        S.pill(d, (560 + q * 270, 815), s, 30, col, kin(T, 6.0 + q * 0.4))

# ---------- STEP 1 · WHAT IS RANDOM? ----------
def s_want(d, t, dur):
    S.chrome(d, step_title(1, "WHAT IS RANDOM?"), "Three jobs for a random generator", "Every number equally likely. No clue about the next one. And nobody can predict it, even knowing how it works.", t, dur)
    T = tl(t, dur)
    items = [("Equally likely", "no number is a favourite", PRNG), ("Independent", "one gives no clue to the next", SEEDC),
             ("Unpredictable", "even if you know the method", SECURE)]
    for q, (a, b, col) in enumerate(items):
        st = 0.5 + q * 2.6
        kk = kin(T, st)
        if kk <= 0.01: continue
        x = 140 + q * 570
        y = 270 + drop(T, st, 40)
        S.box(d, (x, y, x + 530, y + 570), S.PANEL, None, 28, 0, kk)
        S.box(d, (x, y, x + 530, y + 22), col, None, 10, 0, kk, shadow=False)
        S.text(d, (x + 265, y + 90), a, 50, S.TXT, "Bold", "mm", k=kk)
        S.text(d, (x + 265, y + 150), b, 28, S.DIM, "SemiBold", "mm", k=kk)
        cx, cy = x + 265, y + 370
        if q == 0:   # flat histogram of 6 faces
            for f in range(6):
                hh = 150 * clamp(prog(T, st + 0.4, st + 1.6))
                bx = cx - 195 + f * 66
                S.box(d, (bx, cy + 120 - hh, bx + 52, cy + 120), col, None, 8, 0, kk, shadow=False)
                die(d, (bx + 26, cy + 160), 44, f + 1, kk)
        elif q == 1:  # chain with broken links
            for i in range(4):
                number_tile(d, (cx - 180 + i * 120, cy), 86, (3, 11, 6, 14)[i], kin(T, st + 0.4 + i * 0.3), col)
                if i < 3:
                    xm = cx - 120 + i * 120
                    cross_mark(d, (xm, cy - 80), 34, MYTH, kin(T, st + 1.2 + i * 0.3))
            S.text(d, (cx, cy + 110), "no link between them", 26, S.DIM, "Bold", "mm", k=kin(T, st + 1.4))
        else:        # question mark behind a lock
            S.text(d, (cx - 80, cy), "next:", 34, S.DIM, "Bold", "mm", k=kk)
            number_tile(d, (cx + 60, cy), 130, "?", kk, col, size=86)
            S.text(d, (cx, cy + 120), "can't be guessed", 26, S.DIM, "Bold", "mm", k=kin(T, st + 1.0))

def s_streaks(d, t, dur):
    S.chrome(d, step_title(1, "WHAT IS RANDOM?"), "Real randomness is clumpy", f"20 fair coin flips: about a {round(P4 * 100)}% chance of a run of 4 or more in a row. People who fake it switch too often.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    rows = [("Real coin flips (one example)", REAL, NOISE, 0.6), ("Made up by a person (typical)", HUMAN, PRNG, 4.6)]
    for j, (lab, seq, col, st) in enumerate(rows):
        kk = kin(T, st)
        if kk <= 0.01: continue
        y = 300 + j * 250
        panel(d, (110, y - 40, 1810, y + 180), lab, S.DIM, kk, 28)
        # highlight longest run
        best, cur, bi, start = 1, 1, 0, 0
        for i in range(1, len(seq)):
            if seq[i] == seq[i - 1]: cur += 1
            else: cur = 1
            if cur > best: best, bi = cur, i - cur + 1
        for i, ch in enumerate(seq):
            ki = kin(T, st + 0.15 * i, 0.3)
            cx = 190 + i * 81
            coin(d, (cx, y + 90), 34, ch, ki)
        if T > st + 3.4 and best >= 4:
            x0 = 190 + bi * 81 - 46
            x1 = 190 + (bi + best - 1) * 81 + 46
            d.rounded_rectangle([x0, y + 40, x1, y + 140], 30, outline=S.fade(MYTH, kin(T, st + 3.4)), width=6)
            S.pill(d, ((x0 + x1) / 2, y + 2), f"a run of {best}!", 26, MYTH, kin(T, st + 3.4))
        if j == 1:
            S.pill(d, (1600, y + 2), "longest run: 2", 26, PRNG, kin(T, st + 3.4))
    S.pill(d, (960, 830 - 20), f"chance of a run of 4+ in 20 flips: about {round(P4 * 100)}%", 30, SEEDC, kin(T, 8.4))

def s_rules(d, t, dur):
    S.chrome(d, step_title(1, "WHAT IS RANDOM?"), "A computer has no dice inside", "A processor is deterministic: the same program with the same inputs gives the same result, every time.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    panel(d, (110, 250, 1810, 860), "", S.DIM, k)
    for q in range(3):
        st = 0.8 + q * 2.0
        kk = kin(T, st)
        if kk <= 0.01: continue
        y = 330 + q * 170
        S.pill(d, (260, y + 50), f"run {q + 1}", 30, S.DIM, kk)
        number_tile(d, (470, y + 50), 110, 42, kk, SEEDC, size=50)
        S.arrow(d, (540, y + 50), (690, y + 50), S.TXT, 6, kk)
        cpu(d, (800, y + 50), 120, kk, "rules")
        S.arrow(d, (880, y + 50), (1030, y + 50), S.TXT, 6, kk)
        number_tile(d, (1110, y + 50), 110, 17, kk, PRNG, size=50)
        if T > st + 1.0: tick_mark(d, (1230, y + 50), 50, S.GOOD, kin(T, st + 1.0))
    S.text(d, (1530, 420), "same in,", 52, S.TXT, "Bold", "mm", k=kin(T, 6.8))
    S.text(d, (1530, 490), "same out", 52, S.TXT, "Bold", "mm", k=kin(T, 7.0))
    S.pill(d, (1530, 600), "great for a calculator", 28, S.GOOD, kin(T, 7.6))
    S.pill(d, (1530, 690), "bad for dice", 28, MYTH, kin(T, 8.4))
    S.pill(d, (470, 290), "example numbers", 22, S.DIM, kin(T, 1.0))

# ---------- STEP 2 · MYTH 1 ----------
def icon_cards(d, T, c, k, t):
    for q in range(4):
        a = (q - 1.5) * 12
        x, y = c[0] + (q - 1.5) * 60, c[1] + abs(q - 1.5) * 14
        col = (PRNG, MYTH, SEEDC, SECURE)[q]
        S.box(d, (x - 70, y - 100, x + 70, y + 100), col, None, 16, 0, kin(T, 1.6 + q * 0.2))
        S.box(d, (x - 56, y - 86, x + 56, y + 86), mix(col, (255, 255, 255), 0.25), None, 12, 0, kin(T, 1.6 + q * 0.2), shadow=False)
        S.text(d, (x, y), "?", 64, S.ON_ACCENT, "Bold", "mm", k=kin(T, 1.8 + q * 0.2))

def s_myth1(d, t, dur):
    S.chrome(d, step_title(2, "MYTH 1"), "", "", t, dur)
    myth_card(d, t, dur, 1, ["The random numbers", "in your apps are", "truly random"], icon_cards)

def s_formula(d, t, dur):
    S.chrome(d, step_title(2, "MYTH 1"), "Inside: just a formula", "A pseudo-random generator. Toy example: multiply by 5, add 3, keep the remainder after dividing by 16.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    panel(d, (110, 250, 1810, 560), "PSEUDO-RANDOM = FAKE RANDOM (toy numbers)", PRNG, k, 28)
    xs = 200
    parts = [("next", S.TXT), (" = (", S.DIM), ("5", SEEDC), (" × ", S.DIM), ("last", S.TXT), (" + ", S.DIM), ("3", SEEDC),
             (")  remainder after ÷ ", S.DIM), ("16", SEEDC)]
    kf = kin(T, 0.9)
    x = xs
    for s, col in parts:
        S.text(d, (x, 400), s, 60, col, "Bold", "lm", k=kf)
        x += S.textlen(d, s, 60, "Bold")
    S.text(d, (200, 500), "the oldest kind: a linear congruential generator", 28, S.DIM, "SemiBold", "lm", k=kin(T, 2.0))
    # worked steps
    for i in range(5):
        st = 3.0 + i * 1.2
        kk = kin(T, st)
        if kk <= 0.01: continue
        x = 230 + i * 330
        a, b = SEQ[i], SEQ[i + 1]
        number_tile(d, (x, 690), 120, a, kk, SEEDC if i == 0 else PRNG, size=54)
        if i == 0: S.pill(d, (x, 790), "start: 7", 24, SEEDC, kk)
        if i < 4:
            S.arrow(d, (x + 70, 690), (x + 260, 690), S.TXT, 5, kin(T, st + 0.5))
            S.text(d, (x + 165, 640), f"5×{a}+3={5 * a + 3}", 24, S.DIM, "Bold", "mm", k=kin(T, st + 0.5))
            S.text(d, (x + 165, 745), f"gives {b}", 26, PRNG, "Bold", "mm", k=kin(T, st + 0.6))

def s_wheel(d, t, dur):
    S.chrome(d, step_title(2, "MYTH 1"), "Keep going, and it repeats", "After 16 numbers you're back at 7, and the same loop starts again. Real generators have vastly longer loops.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    c, R = (620, 570), 260
    panel(d, (110, 250, 1130, 870), "", S.DIM, k)
    n = int(clamp((T - 0.6) / 7.0) * 16.999)
    for i in range(16):
        a = -math.pi / 2 + i / 16 * 2 * math.pi
        p = (c[0] + R * math.cos(a), c[1] + R * math.sin(a))
        ki = kin(T, 0.6 + i * 0.44, 0.35)
        on = i <= n
        number_tile(d, p, 74, SEQ[i], ki, (SEEDC if i == 0 else PRNG) if on else mix(S.PANEL, PRNG, 0.3), size=34)
    # arrow pointer to current
    cur = min(n, 16) % 16
    a = -math.pi / 2 + cur / 16 * 2 * math.pi
    S.arrow(d, c, (c[0] + (R - 60) * math.cos(a), c[1] + (R - 60) * math.sin(a)), S.TXT, 7, kin(T, 0.8))
    S.circle(d, c, 18, DARK, None, k=k)
    if T > 8.0:
        stamp(d, (620, 660), "BACK TO 7!", MYTH, 40, -5, kin(T, 8.0), popk(T, 8.0))
    items = [("Fixed memory", "a limited number of states", PRNG), ("So it must loop", "back to where it started", MYTH),
             ("Real ones", "loops far too long to ever see", SECURE)]
    for q, (a_, b, col) in enumerate(items):
        st = 2.0 + q * 2.6
        kk = kin(T, st)
        if kk <= 0.01: continue
        card(d, 1190, 280 + q * 190 + drop(T, st, 30), 620, 160, a_, b, col, kk, 42, 28)

def s_seed(d, t, dur):
    S.chrome(d, step_title(2, "MYTH 1"), "The starting number: the seed", "Same seed, same sequence, every time. That's useful: rebuild a game world, rerun a simulation, reproduce a bug.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    for j, (seed, st) in enumerate(((7, 0.6), (7, 2.4), (2, 4.4))):
        kk = kin(T, st)
        if kk <= 0.01: continue
        y = 300 + j * 150
        seq = lcg(seed)
        S.box(d, (110, y - 55, 1180, y + 55), S.PANEL, None, 26, 0, kk)
        S.pill(d, (210, y), f"seed {seed}", 28, SEEDC if seed == 7 else NOISE, kk)
        for i in range(6):
            number_tile(d, (360 + i * 115, y), 80, seq[i + 1], kin(T, st + 0.3 + i * 0.12, 0.3), PRNG, size=36)
        if j == 1 and T > 3.8: S.pill(d, (1100, y), "identical", 24, S.GOOD, kin(T, 3.8))
        if j == 2 and T > 5.8: S.pill(d, (1100, y), "different", 24, NOISE, kin(T, 5.8))
    items = [("Games", "one short code = one whole world", SEEDC), ("Science", "rerun a simulation exactly", PRNG),
             ("Debugging", "make the same bug happen again", SECURE)]
    for q, (a, b, col) in enumerate(items):
        st = 6.6 + q * 1.0
        kk = kin(T, st)
        if kk <= 0.01: continue
        card(d, 1230, 250 + q * 170 + drop(T, st, 30), 580, 150, a, b, col, kk, 40, 26)
    S.pill(d, (645, 790), "toy generator: ×5 +3, remainder ÷16", 24, S.DIM, kin(T, 1.0))

def s_lattice(d, t, dur):
    S.chrome(d, step_title(2, "MYTH 1"), "Hidden patterns", "Plot each number against the next: a simple generator's points line up. RANDU (1960s) put every triple on 15 planes.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    x0, y0, x1, y1 = 300, 340, 820, 790
    S.box(d, (x0 - 60, y0 - 70, x1 + 40, y1 + 60), S.PANEL, None, 22, 0, k)
    S.line(d, [(x0, y1), (x1, y1)], S.LINE, 4, k)
    S.line(d, [(x0, y0), (x0, y1)], S.LINE, 4, k)
    S.text(d, (x1, y1 + 30), "this number", 22, S.DIM, "Bold", "rm", k=k)
    S.text(d, (x0 - 20, y0 - 50), "next number", 22, S.DIM, "Bold", "la", k=k)
    n = int(256 * prog(T, 0.8, 5.0))
    for i in range(n):
        a, b = LAT[i], LAT[i + 1]
        px = x0 + 10 + (x1 - x0 - 20) * a / 255
        py = y1 - 10 - (y1 - y0 - 20) * b / 255
        dot(d, (px, py), 6, PRNG, k)
    S.pill(d, (620, 290), "toy: ×21 +1, remainder ÷256", 22, S.DIM, kin(T, 0.8))
    kr = kin(T, 5.6)
    panel(d, (960, 270, 1810, 860), "RANDU, 1960s: triples in 3D", S.DIM, kr, 28)
    # 15 tilted planes as parallel slanted lines in a box
    bx0, by0, bx1, by1 = 1060, 360, 1700, 780
    if kr > 0.01:
        S.line(d, [(bx0, by0), (bx1, by0), (bx1, by1), (bx0, by1)], S.LINE, 3, kr, closed=True)
        for q in range(15):
            u = (q + 0.5) / 15
            xa = bx0 + 45 + (bx1 - bx0 - 90) * u
            S.line(d, [(xa - 40, by1), (xa + 40, by0)], mix(PRNG, S.PANEL, 0.2), 5, kin(T, 6.0 + q * 0.12, 0.3))
        S.pill(d, ((bx0 + bx1) / 2, by1 + 40), "every point on 15 flat sheets", 26, MYTH, kin(T, 8.2))

def s_modern(d, t, dur):
    S.chrome(d, step_title(2, "MYTH 1"), "Better formulas, but still formulas", "Modern generators mix bits with shifts and XORs. One popular one repeats only after 2^19937 − 1 numbers.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    panel(d, (110, 250, 1000, 860), "MIXING BITS (simplified)", PRNG, k, 28)
    bits = "1011001110001011"
    sh = "0010110011100010"
    xr = "".join("1" if a != b else "0" for a, b in zip(bits, sh))
    for r, (lab, row, st) in enumerate((("state", bits, 0.8), ("shifted", sh, 2.0), ("XOR", xr, 3.2))):
        kk = kin(T, st)
        if kk <= 0.01: continue
        y = 360 + r * 140
        S.text(d, (160, y + 24), lab, 28, S.DIM, "Bold", "lm", k=kk)
        for i, b in enumerate(row):
            bit_cell(d, 330 + i * 40, y, b, 36, kin(T, st + i * 0.03, 0.3), PRNG if r < 2 else SEEDC)
    S.text(d, (555, 790), "repeat many times, keep a big state", 26, S.DIM, "SemiBold", "mm", k=kin(T, 4.4))
    kc = kin(T, 4.8)
    S.box(d, (1060, 270, 1810, 560), S.PANEL, None, 24, 0, kc)
    S.text(d, (1435, 330), "Mersenne Twister repeats after", 30, S.DIM, "Bold", "mm", k=kc)
    S.text(d, (1310, 430), "2", 96, PRNG, "Bold", "mm", k=kc)
    S.text(d, (1340, 400), "19937", 46, PRNG, "Bold", "lm", k=kc)
    S.text(d, (1500, 430), "− 1", 80, PRNG, "Bold", "lm", k=kc)
    S.text(d, (1435, 515), "a number with about 6,000 digits", 26, S.DIM, "SemiBold", "mm", k=kin(T, 5.6))
    S.pill(d, (1435, 620), "passes tough statistical tests", 28, S.GOOD, kin(T, 6.4))
    S.pill(d, (1435, 700), "but still a formula + a seed", 28, PRNG, kin(T, 7.2))
    verdict(d, T, 8.4, "MYTH 1: FALSE · it's pseudo-random", (1435, 800), 36)

# ---------- STEP 3 · SEEDS ----------
def s_seed_source(d, t, dur):
    S.chrome(d, step_title(3, "SEEDS"), "Where does the seed come from?", "Same seed means same numbers. A simple trick: use the current time as the seed, so each run is different.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    panel(d, (110, 250, 1810, 860), "", S.DIM, k)
    sec = (t * 6) % 60
    clockface(d, (380, 540), 200, k, sec)
    S.pill(d, (380, 800), "the clock", 30, SEEDC, k)
    S.arrow(d, (620, 540), (800, 540), S.TXT, 7, kin(T, 1.6))
    S.pill(d, (710, 490), "seed", 26, SEEDC, kin(T, 1.6))
    cpu(d, (960, 540), 200, kin(T, 2.0), "formula", col=PRNG)
    S.arrow(d, (1090, 540), (1230, 540), S.TXT, 7, kin(T, 2.4))
    for j, (tm, st) in enumerate((("run at 09:14:05", 3.2), ("run at 09:14:06", 5.4))):
        kk = kin(T, st)
        if kk <= 0.01: continue
        seq = lcg((5 + j * 6) % 16)
        y = 420 + j * 240
        S.text(d, (1270, y - 40), tm, 28, S.DIM, "Bold", "lm", k=kk)
        for i in range(4):
            number_tile(d, (1310 + i * 120, y + 30), 90, seq[i + 1], kin(T, st + 0.3 + i * 0.15, 0.3), PRNG, size=38)
    S.pill(d, (1530, 860 - 40), "different time, different numbers", 26, S.GOOD, kin(T, 7.6))

def s_guess(d, t, dur):
    S.chrome(d, step_title(3, "SEEDS"), "A clock seed is easy to guess", f"Know roughly when it ran? Try every second: a whole day is only {SECONDS_PER_DAY:,} seeds. Milliseconds: tens of millions.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    panel(d, (110, 250, 1000, 860), "AN ATTACKER'S CHECKLIST", MYTH, k, 28)
    tries = int(SECONDS_PER_DAY * prog(T, 1.0, 7.0))
    rows = ["00:00:00", "00:00:01", "00:00:02", "…", "09:14:04", "09:14:05"]
    for q, r in enumerate(rows):
        kk = kin(T, 1.0 + q * 0.6)
        if kk <= 0.01: continue
        y = 340 + q * 76
        S.text(d, (190, y), f"seed = {r}", 34, S.TXT, "Bold", "lm", k=kk, mono=False)
        if r == "…": continue
        hit = r == "09:14:05" and T > 5.0
        if hit: tick_mark(d, (720, y), 44, S.GOOD, kin(T, 5.0))
        else: cross_mark(d, (720, y), 30, MYTH, kk)
    if T > 5.4: stamp(d, (720, 820), "FOUND IT", S.GOOD, 34, -4, kin(T, 5.4), popk(T, 5.4))
    kc = kin(T, 2.4)
    S.box(d, (1060, 270, 1810, 560), S.PANEL, None, 24, 0, kc)
    S.text(d, (1435, 330), "seconds in one day", 30, S.DIM, "Bold", "mm", k=kc)
    S.text(d, (1435, 430), f"{SECONDS_PER_DAY:,}", 110, SEEDC, "Bold", "mm", k=kc)
    S.text(d, (1435, 520), f"tried so far: {tries:,}", 28, S.DIM, "SemiBold", "mm", k=kc)
    S.pill(d, (1435, 630), "a computer tries them all in moments", 26, MYTH, kin(T, 6.6))
    S.pill(d, (1435, 720), "milliseconds: still only tens of millions", 26, PRNG, kin(T, 8.0))

# ---------- STEP 4 · MYTH 2 ----------
def icon_robot(d, T, c, k, t):
    cpu(d, (c[0], c[1] + 20), 200, k, "rules")
    for q in range(3):
        S.text(d, (c[0] + 130 + q * 40, c[1] - 140 - q * 30), "?", 40 + q * 10, MYTH, "Bold", "mm", k=kin(T, 2.0 + q * 0.4))

def s_myth2(d, t, dur):
    S.chrome(d, step_title(4, "MYTH 2"), "", "", t, dur)
    myth_card(d, t, dur, 2, ["Computers can't", "make true", "randomness at all"], icon_robot)

def resistor(d, a, b, k, col=(196, 150, 100), st=None):
    st = st or S
    x0, y = a; x1 = b[0]
    st.line(d, [(x0, y), (x0 + 60, y)], DARK, 6, k)
    st.line(d, [(x1 - 60, y), (x1, y)], DARK, 6, k)
    st.box(d, (x0 + 60, y - 34, x1 - 60, y + 34), col, None, 16, 0, k)
    for q in range(3):
        xx = x0 + 110 + q * (x1 - x0 - 220) / 2
        d.rectangle([xx - 7, y - 34, xx + 7, y + 34], fill=st.fade((mix(MYTH, DARK, 0.2), PRNG, SEEDC)[q], k))

def s_noise(d, t, dur):
    S.chrome(d, step_title(4, "MYTH 2"), "Listen to the hardware: thermal noise", "Heat jiggles the electrons in every resistor, making a tiny random voltage. Compare it to a middle line: ones and zeros.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    panel(d, (110, 250, 700, 860), "A RESISTOR, UP CLOSE", S.DIM, k, 28)
    resistor(d, (170, 420), (640, 420), k)
    rng = np.random.default_rng(int(t * 30))
    for q in range(14):
        ex = 240 + rng.random() * 330
        ey = 420 + (rng.random() - 0.5) * 50
        dot(d, (ex, ey), 7, S.ON_ACCENT, kin(T, 1.0))
    S.text(d, (405, 520), "warm electrons jiggle", 28, S.TXT, "Bold", "mm", k=kin(T, 1.4))
    S.text(d, (405, 560), "(thermal noise)", 26, S.DIM, "SemiBold", "mm", k=kin(T, 1.4))
    S.arrow(d, (405, 600), (405, 700), S.TXT, 6, kin(T, 2.2))
    S.pill(d, (405, 760), "amplify it", 30, NOISE, kin(T, 2.4))
    kn = kin(T, 2.8)
    panel(d, (760, 250, 1810, 860), "VOLTAGE, MANY TIMES A SECOND", S.DIM, kn, 28)
    box = (820, 330, 1760, 600)
    off = noise_trace(d, box, kn, t, NOISE, 30, 4, thresh=True)
    S.text(d, (1760, 625), "dashed = middle line", 22, S.DIM, "Bold", "rm", k=kn)
    kb = kin(T, 4.6)
    if kb > 0.01:
        nb = 20
        for i in range(nb):
            idx = (int(i * 160 / nb) + 4 + (off or 0)) % len(NV)
            b = "1" if NV[idx] > 0 else "0"
            x = 830 + i * 46
            sx = 820 + (1760 - 820) * (int(i * 160 / nb) + 4) / 159
            dot(d, (sx, 465 - NV[idx] * 270 * 0.45), 7, SEEDC, kb)
            bit_cell(d, x, 680, b, 40, kin(T, 4.6 + i * 0.05, 0.3), NOISE)
        S.text(d, (1290, 770), "above the line = 1, below = 0", 26, S.DIM, "SemiBold", "mm", k=kin(T, 5.6))
    S.pill(d, (1290, 840 - 10), "comes from physics, not a formula", 26, S.GOOD, kin(T, 8.0))

def s_jitter(d, t, dur):
    S.chrome(d, step_title(4, "MYTH 2"), "Wobbly clocks: timing jitter", "A free-running oscillator ticks at a slightly wobbly rate. Sample it with another clock: high or low? Unpredictable.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    panel(d, (110, 250, 1240, 860), "TWO CLOCKS (simplified)", S.DIM, k, 28)
    x0, x1 = 200, 1180
    # fast wobbly square wave
    yH, yL = 380, 470
    pts = []
    x, lvl, j = x0, 0, 0
    rr = np.random.default_rng(9)
    jit = rr.normal(0, 6, 400)
    while x < x1:
        nx = x + 34 + jit[j % 400] + 4 * math.sin(t * 3 + j); j += 1
        y = yH if lvl else yL
        pts += [(x, y), (min(nx, x1), y)]
        lvl ^= 1; x = nx
    S.line(d, pts, NOISE, 5, k)
    S.text(d, (x0, 340), "fast, free-running (wobbly)", 26, NOISE, "Bold", "la", k=k)
    # slow sampling clock with sample points
    ys = 650
    kk = kin(T, 2.2)
    S.text(d, (x0, 560), "slow sampling clock", 26, PRNG, "Bold", "la", k=kk)
    bits = []
    for q in range(6):
        sx = x0 + 80 + q * 165
        S.line(d, [(sx, ys + 50), (sx, ys - 20), (sx + 80, ys - 20), (sx + 80, ys + 50)], PRNG, 5, kk)
        dashed(d, (sx, ys - 20), (sx, 360), PRNG, 2, kin(T, 3.0 + q * 0.3), 12)
        # level of fast wave at sx
        lv = None
        for a, b in zip(pts[::2], pts[1::2]):
            if a[0] <= sx <= b[0]: lv = a[1]
        bit = "1" if lv == yH else "0"
        bits.append(bit)
        dot(d, (sx, lv or yL), 10, SEEDC, kin(T, 3.0 + q * 0.3))
        bit_cell(d, sx - 22, 760, bit, 44, kin(T, 3.2 + q * 0.3), NOISE)
    items = [("Tiny timing wobble", "from electrical noise", NOISE), ("Caught high or low", "a 1 or a 0", SEEDC),
             ("Built into chips", "many CPUs have one built in", SECURE)]
    for q, (a, b, col) in enumerate(items):
        st = 2.0 + q * 2.6
        kc = kin(T, st)
        if kc <= 0.01: continue
        card(d, 1280, 280 + q * 190 + drop(T, st, 30), 530, 160, a, b, col, kc, 38, 22)

def s_pool(d, t, dur):
    S.chrome(d, step_title(4, "MYTH 2"), "Your operating system's entropy pool", "It times events: disk, network, and on many machines keys and mouse moves. The unpredictable parts get stirred in.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    srcs = [("disk", 0.6), ("network", 1.4), ("keys", 2.2), ("mouse", 3.0), ("hardware noise", 3.8)]
    for q, (s, st) in enumerate(srcs):
        kk = kin(T, st)
        if kk <= 0.01: continue
        y = 300 + q * 115
        S.pill(d, (300, y), s, 30, NOISE if q < 4 else SECURE, kk)
        S.text(d, (300, y + 46), f"…{(37 + q * 211) % 1000:03d} µs", 22, S.DIM, "Bold", "mm", k=kk)
        u = (t * 0.5 + q * 0.21) % 1
        a, b = (480, y), (800, 560)
        S.line(d, [a, b], mix(S.PANEL, NOISE, 0.4), 3, kk)
        p = (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u)
        dot(d, p, 10, SEEDC, kk)
    kp = kin(T, 1.0)
    S.circle(d, (1000, 560), 210, mix(POOL, S.PANEL, 0.25), None, k=kp)
    for q in range(10):
        a = t * 1.2 + q * 0.63
        r = 60 + (q % 4) * 34
        dot(d, (1000 + r * math.cos(a), 560 + r * math.sin(a)), 11, (S.ON_ACCENT, SEEDC)[q % 2], kp)
    S.text(d, (1000, 560), "POOL", 50, S.ON_ACCENT, "Bold", "mm", k=kp)
    S.pill(d, (1000, 820), "stirred with a cryptographic hash", 26, POOL, kin(T, 5.0))
    S.arrow(d, (1230, 560), (1400, 560), S.TXT, 7, kin(T, 6.0))
    kc = kin(T, 6.4)
    S.box(d, (1420, 440, 1810, 680), S.PANEL, None, 24, 0, kc)
    S.text(d, (1615, 500), "seeds the", 32, S.DIM, "Bold", "mm", k=kc)
    S.text(d, (1615, 560), "secure", 46, SECURE, "Bold", "mm", k=kc)
    S.text(d, (1615, 620), "generator", 46, SECURE, "Bold", "mm", k=kc)
    S.pill(d, (1615, 740), "only the unpredictable last digits count", 20, S.DIM, kin(T, 4.4))

def s_debias(d, t, dur):
    S.chrome(d, step_title(4, "MYTH 2"), "Fixing lopsided noise", "Read bits in pairs: 01 gives 0, 10 gives 1, throw away 00 and 11. Independent but biased bits become balanced.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    raw = "11011101110110111101"
    panel(d, (110, 250, 1810, 520), "RAW NOISE BITS (example: too many 1s)", S.DIM, k, 28)
    for i, b in enumerate(raw):
        bit_cell(d, 180 + i * 80 + (i // 2) * 0, 330, b, 66, kin(T, 0.6 + i * 0.05, 0.3), NOISE)
    S.pill(d, (1640, 290), f"{raw.count('1')} ones, {raw.count('0')} zeros", 26, MYTH, kin(T, 1.8))
    out = []
    for p in range(10):
        a, b = raw[2 * p], raw[2 * p + 1]
        st = 2.6 + p * 0.45
        kk = kin(T, st)
        if kk <= 0.01: continue
        x = 180 + 2 * p * 80
        d.rounded_rectangle([x - 6, 324, x + 152, 402], 16, outline=S.fade(POOL, kk), width=4)
        res = "0" if (a, b) == ("0", "1") else "1" if (a, b) == ("1", "0") else None
        if res is None:
            cross_mark(d, (x + 73, 470), 34, MYTH, kk)
        else:
            out.append(res)
            S.arrow(d, (x + 73, 420), (x + 73, 470), POOL, 5, kk)
            bit_cell(d, x + 40, 560, res, 66, kk, SECURE)
    S.text(d, (180, 680), "01 makes 0     10 makes 1     00 and 11: thrown away", 36, S.TXT, "Bold", "lm", k=kin(T, 7.4))
    S.pill(d, (380, 750), "a classic trick (von Neumann)", 24, S.DIM, kin(T, 7.8))
    S.pill(d, (860, 750), "real systems mix with hashes", 24, POOL, kin(T, 8.2))
    verdict(d, T, 9.0, "MYTH 2: FALSE · hardware gives true randomness", (1420, 835), 30)

# ---------- STEP 5 · MYTH 3 ----------
def icon_lock(d, T, c, k, t):
    lock(d, (c[0], c[1] - 10), 230, k, SECURE)
    S.pill(d, (c[0], c[1] + 180), "rand()?", 32, PRNG, kin(T, 2.0))

def s_myth3(d, t, dur):
    S.chrome(d, step_title(5, "MYTH 3"), "", "", t, dur)
    myth_card(d, t, dur, 3, ["Any random number", "is fine for a", "password"], icon_lock)

def s_predict(d, t, dur):
    S.chrome(d, step_title(5, "MYTH 3"), "Ordinary generators can be predicted", f"They're built to look random, not to keep secrets. The Mersenne Twister can be rebuilt from {MT_OUTPUTS} outputs.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    panel(d, (110, 250, 1050, 860), "AN ATTACKER WATCHES THE OUTPUTS", MYTH, k, 28)
    seen = int(MT_OUTPUTS * prog(T, 0.8, 5.0))
    rr = np.random.default_rng(51)
    vals = rr.integers(0, 10 ** 6, 40)
    for i in range(40):
        col_, row = i % 8, i // 8
        x, y = 160 + col_ * 110, 330 + row * 70
        on = i < seen * 40 / MT_OUTPUTS
        S.box(d, (x, y, x + 96, y + 52), PRNG if on else mix(S.PANEL, PRNG, 0.25), None, 12, 0, k, shadow=False)
        if on: S.text(d, (x + 48, y + 26), f"{vals[i] % 1000:03d}", 22, S.ON_ACCENT, "Bold", "mm", k=k)
    if T <= 5.2: S.text(d, (580, 720), f"seen: {seen} of {MT_OUTPUTS}", 40, S.TXT, "Bold", "mm", k=kin(T, 0.8))
    S.pill(d, (580, 800), "outputs shown are examples", 22, S.DIM, kin(T, 1.0))
    if T > 5.2:
        stamp(d, (580, 720), "STATE REBUILT", MYTH, 36, -4, kin(T, 5.2), popk(T, 5.2))
    kc = kin(T, 5.8)
    S.box(d, (1100, 270, 1810, 860), S.PANEL, None, 24, 0, kc)
    S.text(d, (1455, 330), "the attacker now knows…", 30, S.DIM, "Bold", "mm", k=kc)
    for q, s in enumerate(("next number", "the one after", "your reset code")):
        kk = kin(T, 6.4 + q * 0.7)
        if kk <= 0.01: continue
        y = 420 + q * 130
        S.text(d, (1180, y), s, 36, S.TXT, "Bold", "lm", k=kk)
        number_tile(d, (1700, y), 90, "", kk, MYTH)
        tick_mark(d, (1700, y), 50, S.ON_ACCENT, kk)

def s_csprng(d, t, dur):
    S.chrome(d, step_title(5, "MYTH 3"), "Secrets need a secure generator", "Seeded from the entropy pool and built from a cipher or hash. Seeing its outputs doesn't reveal the next ones, or the past.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    S.circle(d, (290, 540), 150, mix(POOL, S.PANEL, 0.25), None, k=k)
    S.text(d, (290, 540), "POOL", 44, S.ON_ACCENT, "Bold", "mm", k=k)
    S.pill(d, (290, 740), "fresh noise", 28, NOISE, k)
    S.arrow(d, (460, 540), (600, 540), S.TXT, 7, kin(T, 1.0))
    kc = kin(T, 1.4)
    S.box(d, (620, 380, 1100, 700), SECURE, None, 30, 0, kc)
    S.text(d, (860, 470), "SECURE", 56, S.ON_ACCENT, "Bold", "mm", k=kc)
    S.text(d, (860, 540), "GENERATOR", 56, S.ON_ACCENT, "Bold", "mm", k=kc)
    S.text(d, (860, 620), "built from a cipher or hash", 26, S.ON_ACCENT, "SemiBold", "mm", k=kc)
    lock(d, (1050, 380), 90, kc, mix(SECURE, DARK, 0.3))
    # outputs stream
    rr = np.random.default_rng(int(t * 4))
    for i in range(6):
        u = ((t * 0.35) + i / 6) % 1
        x = 1150 + u * 600
        S.box(d, (x, 520, x + 70, 560), SECURE, None, 10, 0, kc * (1 - u * 0.5), shadow=False)
    S.text(d, (1450, 480), "random bits, as many as you need", 26, S.DIM, "Bold", "mm", k=kc)
    # reseed arrow loop
    S.arrow(d, (290, 380), (700, 360), NOISE, 5, kin(T, 7.6))
    S.pill(d, (500, 320), "reseeds now and then", 24, NOISE, kin(T, 7.6))
    items = [("Seen past outputs?", "still can't guess the next", SECURE), ("Stole the state?", "past outputs stay hidden", SECURE)]
    for q, (a, b, col) in enumerate(items):
        st = 3.6 + q * 2.0
        kk = kin(T, st)
        if kk <= 0.01: continue
        card(d, 1150, 600 + q * 140 + drop(T, st, 20) - 0, 660, 120, a, b, col, kk, 34, 24)

def s_use(d, t, dur):
    S.chrome(d, step_title(5, "MYTH 3"), "Which one should you use?", "Games, shuffles and simulations: a fast ordinary generator. Passwords, keys and tokens: the system's secure source.", t, dur)
    T = tl(t, dur)
    for j, (title, col, items, st, verdict_s) in enumerate((
            ("Ordinary generator", PRNG, ["games and shuffles", "simulations", "replay with a seed"], 0.6, "fast, repeatable"),
            ("Secure source", SECURE, ["passwords", "secret keys", "login and reset tokens"], 3.4, "unpredictable"))):
        kk = kin(T, st)
        if kk <= 0.01: continue
        x = 140 + j * 840
        y = 260 + drop(T, st, 40)
        S.box(d, (x, y, x + 800, y + 480), S.PANEL, None, 28, 0, kk)
        S.box(d, (x, y, x + 800, y + 90), col, None, 28, 0, kk, shadow=False)
        S.text(d, (x + 400, y + 46), title, 48, S.ON_ACCENT, "Bold", "mm", k=kk)
        for q, it in enumerate(items):
            kq = kin(T, st + 0.6 + q * 0.5)
            tick_mark(d, (x + 80, y + 170 + q * 100), 40, col, kq)
            S.text(d, (x + 130, y + 170 + q * 100), it, 40, S.TXT, "Bold", "lm", k=kq)
        S.pill(d, (x + 400, y + 430), verdict_s, 30, col, kin(T, st + 2.0))
    verdict(d, T, 8.2, "MYTH 3: FALSE · secrets need a secure generator", (960, 838), 32)

# ---------- STEP 6 · ALL TOGETHER ----------
def s_pipeline(d, t, dur):
    S.chrome(d, step_title(6, "ALL TOGETHER"), "How your phone makes a secret key", "Noise and timings fill the pool. A hash mixes a seed. A secure generator stretches it. 128 bits: about 3.4 × 10^38 keys.", t, dur)
    T = tl(t, dur)
    stages = [("Noise", "hardware + timings", NOISE), ("Pool", "gathered and stirred", POOL), ("Hash", "mixed into a seed", SEEDC),
              ("Secure generator", "stretches it out", SECURE), ("Key", "128 random bits", MYTH)]
    for q, (a, b, col) in enumerate(stages):
        st = 0.6 + q * 1.3
        kk = kin(T, st)
        if kk <= 0.01: continue
        x = 130 + q * 345
        y = 300 + drop(T, st, 30)
        S.box(d, (x, y, x + 300, y + 200), col, None, 24, 0, kk)
        S.text(d, (x + 150, y + 75), a, 40 if len(a) < 10 else 30, S.ON_ACCENT, "Bold", "mm", k=kk)
        S.text(d, (x + 150, y + 140), b, 24, S.ON_ACCENT, "SemiBold", "mm", k=kk)
        if q < 4: S.arrow(d, (x + 305, y + 100), (x + 342, y + 100), S.TXT, 6, kin(T, st + 0.6))
    kb = kin(T, 7.0)
    rr = np.random.default_rng(128)
    bits = "".join(str(v) for v in rr.integers(0, 2, 128))
    if kb > 0.01:
        S.box(d, (130, 560, 1790, 720), S.PANEL, None, 22, 0, kb)
        for i, b in enumerate(bits):
            r, c = i // 64, i % 64
            if i < 128 * prog(T, 7.0, 8.6):
                S.text(d, (170 + c * 25.2, 600 + r * 70), b, 30, MYTH if b == "1" else S.DIM, "Bold", "mm", k=kb, mono=True)
    kc = kin(T, 8.8)
    parts = [("possible keys: 2", S.TXT, False), ("128", S.TXT, True), (f"  = about {KEY128 / 1e38:.1f} × 10", SECURE, False), ("38", SECURE, True)]
    tw = sum(S.textlen(d, s_, 26 if sup else 44, "Bold") for s_, _, sup in parts)
    x = 960 - tw / 2
    for s_, col, sup in parts:
        S.text(d, (x, 770 if sup else 790), s_, 26 if sup else 44, col, "Bold", "lm", k=kc)
        x += S.textlen(d, s_, 26 if sup else 44, "Bold") + 2

def s_scorecard(d, t, dur):
    S.chrome(d, "SCORECARD", "Three myths, three verdicts", "Myth 1: false, it's a formula. Myth 2: false, hardware noise. Myth 3: false, use a secure generator. Bonus: streaks.", t, dur)
    T = tl(t, dur)
    rows = [("MYTH 1", "Apps' random numbers are truly random", "a formula + a seed", PRNG),
            ("MYTH 2", "Computers can't make true randomness", "hardware noise can", NOISE),
            ("MYTH 3", "Any random is fine for a password", "use a secure generator", SECURE)]
    for i, (a, b, c_, col) in enumerate(rows):
        st = 0.5 + i * 1.8
        kk = kin(T, st)
        if kk <= 0.01: continue
        y = 270 + i * 160 + drop(T, st, 30)
        S.box(d, (140, y, 1780, y + 136), S.PANEL, None, 24, 0, kk)
        S.pill(d, (190, y + 68), a, 28, MYTH, kk, anchor="lm")
        S.text(d, (410, y + 48), b, 38, S.TXT, "Bold", "lm", k=kk)
        S.text(d, (410, y + 100), c_, 28, col, "Bold", "lm", k=kk)
        if T > st + 0.8: stamp(d, (1620, y + 68), "FALSE", MYTH, 36, -6, kin(T, st + 0.8), popk(T, st + 0.8))
    S.pill(d, (960, 790), "bonus: real randomness has streaks", 30, SEEDC, kin(T, 7.4))

def s_recap(d, t, dur):
    S.chrome(d, "RECAP", "How a computer makes random numbers", "Most are pseudo-random: a formula plus a seed. True randomness comes from noise. For secrets, a secure generator.", t, dur)
    T = tl(t, dur)
    cards = [("1", "Rules", "a CPU has no dice inside", PRNG), ("2", "Formula", "pseudo-random numbers", PRNG),
             ("3", "Seed", "same seed, same sequence", SEEDC), ("4", "Noise", "physics gives true randomness", NOISE),
             ("5", "Pool", "timings stirred together", POOL), ("6", "Secrets", "use the secure source", SECURE)]
    for q, (n, a, b, c) in enumerate(cards):
        st = 0.4 + q * 1.1
        kk = kin(T, st)
        if kk <= 0.01: continue
        col, row = q % 3, q // 3
        x, y = 150 + col * 550, 270 + row * 270 + drop(T, st, 50)
        S.box(d, (x, y, x + 510, y + 230), S.PANEL, None, 24, 0, kk)
        S.circle(d, (x + 70, y + 70), 40 * max(0.01, popk(T, st + 0.1)), c, None, k=kk)
        S.text(d, (x + 70, y + 70), n, 38, S.ON_ACCENT, "Bold", "mm", k=kk)
        S.text(d, (x + 125, y + 70), a, 42, S.TXT, "Bold", "lm", k=kk)
        S.text(d, (x + 40, y + 165), b, 30, S.DIM, "SemiBold", "lm", k=kk)

def s_end(d, t, dur):
    T = tl(t, dur)
    k = kin(T, 0.3, 0.6)
    S.pill(d, (W // 2, 230 + drop(T, 0.3, 30)), "NEXT EPISODE", 30, S.ACCENT, k)
    S.text(d, (W // 2, 330), "How does a wind turbine turn", 56, S.TXT, "Bold", "mm", k=kin(T, 0.8, 0.6))
    S.text(d, (W // 2, 400), "wind into electricity?", 44, S.DIM, "Bold", "mm", k=kin(T, 0.8, 0.6))
    kb = kin(T, 1.8)
    c = (W // 2, 640)
    if kb > 0.01:
        poly(d, [(c[0] - 14, c[1]), (c[0] + 14, c[1]), (c[0] + 24, 900), (c[0] - 24, 900)], (150, 156, 172), kb)
        ang = t * 1.5
        for q in range(3):
            a = ang + q * 2 * math.pi / 3
            tip = (c[0] + 220 * math.cos(a), c[1] + 220 * math.sin(a))
            side = (c[0] + 30 * math.cos(a + 1.3), c[1] + 30 * math.sin(a + 1.3))
            poly(d, [c, side, tip], (120, 128, 150), kb)
        S.circle(d, c, 26, S.ACCENT, None, k=kb)
    S.text(d, (W // 2, 960), "Subscribe so you don't miss it", 40, S.TXT, "SemiBold", "mm", k=kin(T, 3.0))

SCENES = [("01_hook", s_hook, 12), ("02_cover", s_cover, 12),
          ("03_want", s_want, 12), ("04_streaks", s_streaks, 12), ("05_rules", s_rules, 12),
          ("06_myth1", s_myth1, 12), ("07_formula", s_formula, 12), ("08_wheel", s_wheel, 12), ("09_seed", s_seed, 12),
          ("10_lattice", s_lattice, 12), ("11_modern", s_modern, 12),
          ("12_seed_source", s_seed_source, 12), ("13_guess", s_guess, 12),
          ("14_myth2", s_myth2, 12), ("15_noise", s_noise, 12), ("16_jitter", s_jitter, 12), ("17_pool", s_pool, 12),
          ("18_debias", s_debias, 12),
          ("19_myth3", s_myth3, 12), ("20_predict", s_predict, 12), ("21_csprng", s_csprng, 12), ("22_use", s_use, 12),
          ("23_pipeline", s_pipeline, 12), ("24_scorecard", s_scorecard, 12), ("25_recap", s_recap, 12), ("26_end", s_end, 8)]

NARRATION = {
 "01_hook": "Pick a random number. Easy, right? But a computer is a machine that follows exact rules. Give it the same input, and it does exactly the same thing, every single time. So how can it ever pick a number that nobody could predict? The surprising answer is: most of the time, it doesn't. It fakes it. Very, very well.",
 "02_cover": "Today we're busting three common myths. One: the random numbers in your apps are truly random. Two: computers can't make true randomness at all. And three: any random number is good enough for a password. Along the way, we'll meet seeds, streaks, noise, and how your phone makes secret keys.",
 "03_want": "Step one: what do we even want? A good random number generator has three jobs. Every number should be equally likely. Each number should give no clue about the next one. And nobody, not even someone who knows exactly how it works, should be able to predict what comes out.",
 "04_streaks": "And here's the first surprise. Real randomness looks clumpy. Flip a fair coin twenty times, and there's about a seventy seven percent chance you'll get a run of four or more of the same side in a row. When people make up random-looking sequences, they tend to switch too often. Streaks are normal!",
 "05_rules": "So why is this hard for a computer? Because a processor is deterministic. The same program, with the same inputs, gives the same result, every time. That's exactly what you want from a calculator. But it means there are no dice inside. So where do the numbers come from?",
 "06_myth1": "Myth one. When a game shuffles the cards, or an app picks a random number, that number is truly random. It certainly feels random. You can't guess the next card. But let's open up a typical random function, and see what's actually inside.",
 "07_formula": "Most everyday random functions are pseudo-random number generators. Pseudo means fake. It's just a formula. Here's one of the oldest kinds, with tiny example numbers. Take the last number, multiply by five, add three, and keep the remainder after dividing by sixteen. Start at seven, and you get six. Then one. Then eight. Then eleven.",
 "08_wheel": "Keep going, and something gives it away. After sixteen numbers, you're back at seven, and the exact same loop starts again. Any generator with a fixed amount of memory must repeat eventually. Real generators just have far more possible states, so their loops are unimaginably long.",
 "09_seed": "That starting number is called the seed. Same seed, same sequence, every time. Change the seed, and you get a different sequence. And that's actually useful! Games use it to rebuild a whole world from one short code. Scientists use it to rerun a simulation exactly. And programmers use it to make a bug happen again.",
 "10_lattice": "But simple formulas can hide patterns. Plot each number against the next one, and this toy generator's points fall into neat lines. A real generator from the nineteen sixties, called RANDU, had the same kind of flaw in three dimensions. Every triple of its numbers landed on just fifteen flat planes.",
 "11_modern": "Modern generators mix their bits with shifts and exclusive-ors, and keep a much bigger state. One popular choice, the Mersenne Twister, only repeats after two to the power of nineteen thousand, nine hundred and thirty seven, minus one numbers. They pass tough statistical tests. But they're still a formula and a seed. So myth one: false. They're pseudo-random.",
 "12_seed_source": "Step three: seeds. So where does the seed come from? If you always use the same seed, you always get the same numbers. A simple trick is to use the clock, the current time, as the seed. Run the program a second later, and you get a different sequence.",
 "13_guess": "But for anything secret, that's a trap. If someone knows roughly when your program ran, they only have to try those times. A whole day is just eighty six thousand, four hundred seconds, and a computer can test them all in moments. Even counting milliseconds only gives tens of millions of guesses. That's still quick to try.",
 "14_myth2": "Myth two. Since a computer only follows rules, it can never make truly random numbers. It sounds logical. But a computer isn't only software. It's also physical hardware, and the physical world is full of noise.",
 "15_noise": "Here's one source. Every resistor has a tiny, jittery voltage across it, caused by the heat motion of its electrons. It's called thermal noise. Amplify it, compare it to a middle line, and you get a stream of ones and zeros that nobody can predict, because it comes from physics, not from a formula.",
 "16_jitter": "Another source is timing jitter. A free-running oscillator ticks at a slightly wobbly rate. Sample it with a separate, slower clock, and whether you catch it high or low is unpredictable. Many processors now have a hardware random generator built in, using physical noise like this, with its own instruction.",
 "17_pool": "Your operating system gathers randomness too. It measures the exact timing of events, like the disk, the network, and on many machines, your key presses and mouse movements. The tiny, unpredictable parts of those timings are stirred into an entropy pool, using a cryptographic hash. That pool then seeds a secure generator.",
 "18_debias": "Raw noise isn't perfect, though. It might give more ones than zeros. Here's a classic fix. Read the bits in pairs. Zero one becomes zero. One zero becomes one. Throw away zero zero and one one. If the bits are independent, the result is perfectly balanced. Real systems use stronger mixing, but the idea is the same. So myth two: false.",
 "19_myth3": "Myth three. Random is random, so any random function is fine for passwords and secret keys. This one matters, because it's a mistake real programs have made. Let's see why.",
 "20_predict": "An ordinary generator is built to look random, not to keep secrets. The Mersenne Twister, for example, can be completely rebuilt from six hundred and twenty four of its outputs. After that, an attacker can predict every number that comes next, including a password reset code made the same way.",
 "21_csprng": "For secrets, you need a cryptographically secure generator. It's seeded from the entropy pool, and built from a cipher or a hash. Even if you've seen millions of its outputs, you can't work out the next one. Steal its state, and you still can't work out the old ones. And it reseeds with fresh noise along the way.",
 "22_use": "So which should you use? For games, shuffles and simulations, a fast ordinary generator is perfect, and a seed lets you replay. For passwords, keys, login tokens, and anything secret, always ask for the operating system's secure random source. So myth three: false.",
 "23_pipeline": "Step six: let's put it all together. Your phone is making a secret key. Physical noise and event timings feed the entropy pool. A hash mixes them into a seed. A secure generator stretches that into as many random bits as needed. One hundred and twenty eight of them make a key with about three hundred and forty trillion trillion trillion possibilities.",
 "24_scorecard": "So, the scorecard. Myth one: false. Everyday random numbers come from a formula and a seed. Myth two: false. Hardware noise gives computers true randomness. Myth three: false. Secrets need a secure generator. And a bonus: real randomness has streaks.",
 "25_recap": "Let's recap! A computer follows rules, so most of its random numbers are pseudo-random: a formula, plus a seed. Same seed, same sequence. True randomness comes from physical noise, gathered into a pool. And for anything secret, use a secure generator, never just the clock and a simple formula.",
 "26_end": "Next episode: how does a wind turbine turn wind into electricity? Subscribe so you don't miss it!",
}
OUTPUT = "how_computers_make_random_numbers_ep51_narrated.mp4"

def render(name, fn, dur): S.render_to("ep51", name, fn, dur)

if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(S.preview("ep51", SCENES))
