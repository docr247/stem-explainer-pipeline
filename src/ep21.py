"""Tech 101, episode 21: How does a chatbot actually predict the next word? Style: paper. Format: build-up."""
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
TOK = S.ACCENT        # tokens / text
PROB = S.HILITE       # probabilities and the chosen word
NUM = S.BLUE          # numbers, vectors, weights
ATT = S.EXTRA         # attention
OK, NO = S.GOOD, S.BAD
SOFT = (232, 224, 210)

# ---------------- timing helpers ----------------
BASE = 12.0
def tl(t, dur): return t * BASE / max(dur, 1e-6)
def kin(T, a, d=0.45): return prog(T, a, a + d)
def drop(T, a, dist=60): return (1 - pop(T, a, a + 0.6)) * dist
def popk(T, a, d=0.55): return pop(T, a, a + d)

# ---------------- drawing helpers ----------------
def token(d, x, y, s, col=None, k=1.0, size=40, st=None, h=None, txt=None, anchor="l"):
    """A cut-out token chip with its left edge (or centre, anchor='m') at x, vertical centre y. Returns its right edge."""
    st = st or S
    col = col or TOK
    f = st.font(size, "Bold")
    w = d.textlength(s, font=f) + size * 0.9
    h = h or size * 1.6
    if anchor == "m": x -= w / 2
    if k > 0.01:
        st.box(d, (x, y - h / 2, x + w, y + h / 2), col, None, int(size * 0.35), 0, k)
        st.text(d, (x + w / 2, y), s, size, txt or st.ON_ACCENT, "Bold", "mm", k=k)
    return x + w

def tok_w(d, s, size=40, st=None):
    st = st or S
    return d.textlength(s, font=st.font(size, "Bold")) + size * 0.9

def bubble(d, xy, col, k=1.0, side="left", st=None):
    """A chat bubble with a small tail at the bottom left or right."""
    st = st or S
    if k <= 0.01: return
    x0, y0, x1, y1 = xy
    tx = x0 + 40 if side == "left" else x1 - 40
    sgn = 1 if side == "left" else -1
    tail = [(tx, y1 - 10), (tx + sgn * 6, y1 + 34), (tx + sgn * 44, y1 - 10)]
    poly(d, tail, col, k, st=st)
    st.box(d, xy, col, None, 26, 0, k)

def wrap_px(d, words, size, maxw, w="SemiBold", st=None):
    st = st or S
    f = st.font(size, w)
    lines, cur = [], ""
    for wd in words:
        trial = (cur + " " + wd).strip()
        if d.textlength(trial, font=f) > maxw and cur:
            lines.append(cur); cur = wd
        else:
            cur = trial
    if cur: lines.append(cur)
    return lines

def bars(d, x0, y0, items, T, st0, w=520, rowh=78, size=34, lab_w=170, st=None, pick=None, gap=0.35):
    """Horizontal probability bars. items = [(label, fraction 0..1, colour)]."""
    st = st or S
    for i, (lab, fr, col) in enumerate(items):
        s = st0 + i * gap
        kk = kin(T, s)
        if kk <= 0.01: continue
        y = y0 + i * rowh
        st.text(d, (x0 + lab_w - 16, y), lab, size, st.TXT, "Bold", "rm", k=kk)
        st.box(d, (x0 + lab_w, y - rowh * 0.3, x0 + lab_w + w, y + rowh * 0.3), mix(st.PANEL, st.LINE, 0.07), None, 12, 0, kk, shadow=False)
        L = w * fr * prog(T, s, s + 0.9)
        c = col if pick is None or i == pick else mix(st.PANEL, col, 0.45)
        if L > 6: st.box(d, (x0 + lab_w, y - rowh * 0.3, x0 + lab_w + L, y + rowh * 0.3), c, None, 12, 0, kk, shadow=False)
        st.text(d, (x0 + lab_w + max(L, 0) + 14, y), f"{round(fr * 100)}%", size - 4, st.TXT, "Bold", "lm", k=kin(T, s + 0.7))

def vec(d, x, y, vals, k=1.0, cell=46, h=54, st=None, show=True, size=20):
    """A row of cells shaded by value: one token's list of numbers."""
    st = st or S
    if k <= 0.01: return x
    for i, v in enumerate(vals):
        c = mix(st.PANEL, NUM if v >= 0 else PROB, clamp(abs(v) / 1.5) * 0.85 + 0.1)
        st.box(d, (x + i * cell, y - h / 2, x + i * cell + cell - 6, y + h / 2), c, None, 8, 0, k, shadow=False)
        if show: st.text(d, (x + i * cell + (cell - 6) / 2, y), f"{v:+.1f}".replace("+", ""), size, st.TXT, "Bold", "mm", k=k)
    return x + len(vals) * cell

def dial(d, c, r, ang, col=None, k=1.0, st=None):
    """A knob: a disc with a pointer at angle ang (radians, 0 = up)."""
    st = st or S
    if k <= 0.01: return
    col = col or NUM
    st.circle(d, c, r, st.PANEL, None, k=k)
    st.circle(d, c, r, None, col, max(2, int(r / 7)), k=k)
    p = (c[0] + r * 0.72 * math.sin(ang), c[1] - r * 0.72 * math.cos(ang))
    st.line(d, [c, p], col, max(3, int(r / 5)), k)

def node(d, c, r, col, k=1.0, st=None, glow=0.0):
    st = st or S
    st.circle(d, c, r, mix(col, PROB, clamp(glow)), None, k=k)

def soft(scores, temp=1.0):
    a = np.array(scores, float) / temp
    e = np.exp(a - a.max())
    return list(e / e.sum())

def card(d, x, y, w, h, a, b, col, kk, asize=40, bsize=30):
    S.box(d, (x, y, x + w, y + h), S.PANEL, None, 22, 0, kk)
    S.box(d, (x, y, x + 22, y + h), col, None, 8, 0, kk, shadow=False)
    S.text(d, (x + 50, y + h * 0.36), a, asize, S.TXT, "Bold", "lm", k=kk)
    S.text(d, (x + 50, y + h * 0.72), b, bsize, S.DIM, "SemiBold", "lm", k=kk)

# ================= scenes =================
ANSWER = "Sunlight bounces off tiny molecules in the air, and blue light scatters more than red.".split()

def chat_window(d, T, x0, y0, x1, y1, k, n_words, st=None, size=34, qsize=36):
    st = st or S
    st.box(d, (x0, y0, x1, y1), st.PANEL, None, 30, 0, k)
    # user bubble (right)
    q = "Why is the sky blue?"
    qw = d.textlength(q, font=st.font(qsize, "Bold"))
    bubble(d, (x1 - 50 - qw - 60, y0 + 50, x1 - 50, y0 + 140), TOK, kin(T, 0.6) * k, side="right", st=st)
    st.text(d, (x1 - 50 - 30 - qw / 2, y0 + 95), q, qsize, st.ON_ACCENT, "Bold", "mm", k=kin(T, 0.6) * k)
    # assistant bubble (left), words appear one at a time
    if n_words > 0:
        lines = wrap_px(d, ANSWER[:n_words], size, x1 - x0 - 180, "SemiBold", st)
        full = wrap_px(d, ANSWER, size, x1 - x0 - 180, "SemiBold", st)
        bh = 60 + len(full) * (size + 14)
        by = y0 + 200
        bubble(d, (x0 + 50, by, x1 - 90, by + bh), mix(st.PANEL, SOFT, 0.9), k, side="left", st=st)
        for i, ln in enumerate(lines):
            st.text(d, (x0 + 85, by + 30 + i * (size + 14)), ln, size, st.TXT, "SemiBold", "la", k=k)
        if n_words < len(ANSWER) and lines:
            lw = d.textlength(lines[-1], font=st.font(size, "SemiBold"))
            cy = by + 30 + (len(lines) - 1) * (size + 14)
            st.box(d, (x0 + 92 + lw, cy + 4, x0 + 108 + lw, cy + size + 4), PROB, None, 4, 0, k, shadow=False)

def s_hook(d, t, dur):
    S.chrome(d, "", "Every word is a guess", "A chatbot writes one small piece at a time, and each piece is a guess about what comes next.", t, dur)
    T = tl(t, dur)
    n = int(len(ANSWER) * prog(T, 1.4, 8.0))
    chat_window(d, T, 130, 240, 1010, 800, kin(T, 0.2), n)
    for i, (big, small, col) in enumerate((("One piece", "at a time, left to right", TOK),
                                           ("A guess", "every single time", PROB),
                                           ("Tens of thousands", "of options to choose from", NUM))):
        st = 3.4 + i * 1.3
        kk = kin(T, st)
        if kk <= 0.01: continue
        y = 250 + i * 180 + drop(T, st, 40)
        S.box(d, (1080, y, 1790, y + 150), S.PANEL, None, 24, 0, kk)
        S.text(d, (1120, y + 52), big, 54, col, "Bold", "lm", k=kk)
        S.text(d, (1120, y + 112), small, 30, S.DIM, "SemiBold", "lm", k=kk)
    if T > 8.8:
        stamp(d, (1560, 240), "HOW?", PROB, 52, 6, kin(T, 8.8), popk(T, 8.8))

STEPS = [("STEP 1", "One guess at a time", TOK), ("STEP 2", "Counting words", S.DIM), ("STEP 3", "Words as numbers", NUM),
         ("STEP 4", "A network of dials", S.LINE), ("STEP 5", "Attention", ATT), ("STEP 6", "Learning from text", OK),
         ("STEP 7", "Becoming a chatbot", PROB)]

def s_cover(d, t, dur):
    S.chrome(d, "", "We'll build one, layer by layer", "Seven steps: start with a single guess, then add one idea at a time until we have a chatbot.", t, dur)
    T = tl(t, dur)
    hi = int(t / 1.1) % 7 if T > 7.5 else -1
    for i, (tag, txt, c) in enumerate(STEPS):
        st = 0.5 + i * 0.85
        kk = kin(T, st, 0.35)
        if kk <= 0.01: continue
        y = 790 - i * 82 - drop(T, st, 80) * -1
        y = 790 - i * 82 - (1 - pop(T, st, st + 0.6)) * 80
        x0, x1 = 470 + i * 14, 1450 - i * 14
        S.box(d, (x0, y, x1, y + 72), S.PANEL, c if i == hi else None, 20, 5, kk)
        S.box(d, (x0 + 14, y + 12, x0 + 184, y + 60), c, None, 16, 0, kk, shadow=False)
        S.text(d, (x0 + 99, y + 36), tag, 28, S.ON_ACCENT, "Bold", "mm", k=kk)
        S.text(d, (x0 + 210, y + 36), txt, 40, S.TXT, "Bold", "lm", k=kk)
    S.text(d, (300, 830), "start here", 30, S.DIM, "Bold", "mm", k=kin(T, 0.8))
    S.arrow(d, (370, 830), (450, 830), S.DIM, 5, kin(T, 0.8))
    if T > 6.8:
        S.text(d, (1665, 334), "a chatbot!", 34, PROB, "Bold", "mm", k=kin(T, 6.8))
        S.arrow(d, (1560, 334), (1390, 334), PROB, 5, kin(T, 6.8))

# ---------- STEP 1 ----------
SENT = ["The", "cat", "sat", "on", "the"]

def sentence(d, x, y, words, T, st0, k=1.0, size=44, col=None, gap=0.25):
    for i, wd in enumerate(words):
        kk = kin(T, st0 + i * gap) * k
        x = token(d, x, y, wd, col or TOK, kk, size) + 14
    return x

def s_guess(d, t, dur):
    S.chrome(d, "STEP 1 · ONE GUESS AT A TIME", "Predict what comes next", "Given some text, a language model has one job: guess what comes next. Like phone autocomplete, but far better.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    panel(d, (180, 250, 1740, 500), "", S.DIM, k)
    x = sentence(d, 240, 375, SENT, T, 0.5, size=52)
    kb = kin(T, 1.9)
    pulse = 0.6 + 0.4 * math.sin(t * 5)
    S.box(d, (x, 375 - 42, x + 200, 375 + 42), mix(S.PANEL, PROB, 0.15 + 0.2 * pulse), None, 16, 0, kb, shadow=False)
    dashed(d, (x, 375 + 42), (x + 200, 375 + 42), PROB, 5, kb)
    S.text(d, (x + 100, 375), "?", 60, PROB, "Bold", "mm", k=kb)
    # an autocomplete strip
    ks = kin(T, 3.4)
    S.box(d, (420, 580, 1500, 690), mix(S.PANEL, SOFT, 0.7), None, 26, 0, ks)
    for i, wd in enumerate(("mat", "floor", "sofa")):
        kk = kin(T, 3.8 + i * 0.4)
        cx = 600 + i * 360
        S.text(d, (cx, 635), wd, 46, S.TXT if i else PROB, "Bold", "mm", k=kk)
        if i: S.line(d, [(cx - 180, 600), (cx - 180, 670)], mix(S.PANEL, S.LINE, 0.3), 3, ks)
    S.pill(d, (960, 750), "like the suggestions above a phone keyboard", 26, S.LINE, kin(T, 4.8))
    if T > 7.2:
        stamp(d, (1500, 820), "same job, far bigger brain", PROB, 36, -4, kin(T, 7.2), popk(T, 7.2))

EX = [("mat", 0.41, PROB), ("floor", 0.18, NUM), ("sofa", 0.12, NUM), ("bed", 0.09, NUM), ("roof", 0.06, NUM), ("moon", 0.005, NUM)]

def s_probs(d, t, dur):
    S.chrome(d, "STEP 1 · ONE GUESS AT A TIME", "A score for every option", "It doesn't pick one word. It gives every possible next piece a probability, and they all add up to 100%.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    panel(d, (130, 250, 760, 850), "THE TEXT SO FAR", S.DIM, k, 26)
    for i, wd in enumerate(SENT):
        token(d, 200, 335 + i * 80, wd, TOK, kin(T, 0.5 + i * 0.15), 40)
    S.box(d, (200, 335 + 5 * 80 - 34, 380, 335 + 5 * 80 + 34), mix(S.PANEL, PROB, 0.2), None, 14, 0, kin(T, 1.4), shadow=False)
    S.text(d, (290, 335 + 5 * 80), "?", 46, PROB, "Bold", "mm", k=kin(T, 1.4))
    S.arrow(d, (640, 560), (800, 560), S.LINE, 7, kin(T, 1.8))
    kp = kin(T, 2.0)
    panel(d, (830, 250, 1790, 850), "CHANCE OF EACH NEXT WORD", PROB, kp, 26)
    bars(d, 860, 350, EX, T, 2.4, w=620, rowh=74, size=34, lab_w=150)
    S.text(d, (1310, 800), "+ tens of thousands more, most almost zero", 26, S.DIM, "SemiBold", "mm", k=kin(T, 5.6))
    S.pill(d, (1640, 300), "example numbers", 22, S.LINE, kin(T, 3.0))
    if T > 7.4:
        stamp(d, (450, 812), "ALL ADD UP TO 100%", PROB, 34, -4, kin(T, 7.4), popk(T, 7.4))

def s_loop(d, t, dur):
    S.chrome(d, "STEP 1 · ONE GUESS AT A TIME", "Pick one, add it, repeat", "Pick a piece, stick it on the end, and feed the longer text back in. A whole reply is just this loop, many times.", t, dur)
    T = tl(t, dur)
    c, R = (520, 560), 220
    k = kin(T, 0.3)
    steps = [("predict", -math.pi / 2, NUM), ("pick one", math.pi / 6, PROB), ("add it", 5 * math.pi / 6, TOK)]
    S.circle(d, c, R, None, mix(S.BG, S.LINE, 0.35), 5, k=k)
    # moving marker around the loop
    a = -math.pi / 2 + max(0, T - 2.0) * 1.4
    if T > 2.0: dot(d, (c[0] + R * math.cos(a), c[1] + R * math.sin(a)), 14, S.LINE, 1)
    for i, (lab, ang, col) in enumerate(steps):
        kk = kin(T, 0.6 + i * 0.4)
        p = (c[0] + R * math.cos(ang), c[1] + R * math.sin(ang))
        w = tok_w(d, lab, 38) + 20
        S.box(d, (p[0] - w / 2, p[1] - 42, p[0] + w / 2, p[1] + 42), col, None, 24, 0, kk)
        S.text(d, p, lab, 38, S.ON_ACCENT, "Bold", "mm", k=kk)
    # growing text on the right
    words = ["The", "cat", "sat", "on", "the", "mat", "and", "fell", "asleep", "."]
    n = 5 + int(prog(T, 2.4, 9.0) * 5)
    kp = kin(T, 1.0)
    panel(d, (900, 260, 1790, 820), "THE TEXT GROWS", TOK, kp, 26)
    x, y = 940, 370
    for i, wd in enumerate(words[:n]):
        wdt = tok_w(d, wd, 40)
        if x + wdt > 1760: x, y = 940, y + 88
        col = PROB if i == n - 1 and i >= 5 else TOK
        x = token(d, x, y, wd, col, kp * (1 if i < 5 else popk(T, 2.4 + (i - 4) * 1.32 - 1.32 + 0.0)), 40) + 12
    S.text(d, (1345, 770), f"loop run {max(0, n - 5)} time{'s' if n - 5 != 1 else ''}", 32, S.DIM, "Bold", "mm", k=kin(T, 2.6))
    if T > 9.4:
        stamp(d, (520, 860 - 40), "ONE PIECE AT A TIME", PROB, 36, -4, kin(T, 9.4), popk(T, 9.4))

# ---------- STEP 2 ----------
CORPUS = "the cat sat on the mat . the dog sat on the rug . the cat ate the fish .".split()

def s_count(d, t, dur):
    S.chrome(d, "STEP 2 · COUNTING WORDS", "The simplest guesser: counting", "Read some text and count which word follows each word. Here: what comes after \"the\"?", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    panel(d, (130, 250, 1000, 830), "SOME TEXT TO LEARN FROM", S.DIM, k, 26)
    x, y = 170, 360
    hl = int(prog(T, 2.0, 7.0) * 6.99)
    seen = -1
    follow = []
    for i, wd in enumerate(CORPUS):
        if wd == "the": seen += 1
        wdt = tok_w(d, wd, 40)
        if x + wdt > 970: x, y = 170, y + 92
        is_the = wd == "the" and seen <= hl and T > 2.0
        is_next = i > 0 and CORPUS[i - 1] == "the" and T > 2.0 and sum(1 for w_ in CORPUS[:i - 1] if w_ == "the") <= hl
        col = TOK if is_the else (PROB if is_next else mix(S.PANEL, S.LINE, 0.25))
        txt = S.ON_ACCENT if (is_the or is_next) else S.TXT
        x = token(d, x, y, wd, col, kin(T, 0.6 + i * 0.03), 40, txt=txt) + 12
    # tally
    kt = kin(T, 1.6)
    panel(d, (1060, 250, 1790, 830), "AFTER \"THE\" COMES...", PROB, kt, 26)
    counts = {}
    for i in range(1, len(CORPUS)):
        if CORPUS[i - 1] == "the" and sum(1 for w_ in CORPUS[:i - 1] if w_ == "the") <= hl and T > 2.0:
            counts[CORPUS[i]] = counts.get(CORPUS[i], 0) + 1
    for j, wd in enumerate(("cat", "mat", "dog", "rug", "fish")):
        yy = 350 + j * 82
        S.text(d, (1110, yy), wd, 40, S.TXT, "Bold", "lm", k=kt)
        n = counts.get(wd, 0)
        for m in range(n):
            S.box(d, (1290 + m * 44, yy - 26, 1320 + m * 44, yy + 26), PROB, None, 6, 0, kt, shadow=False)
        if n: S.text(d, (1290 + n * 44 + 20, yy), str(n), 34, S.TXT, "Bold", "lm", k=kt)
    if T > 8.0:
        stamp(d, (1425, 790), "cat: 2 out of 6, about 33%", PROB, 32, -3, kin(T, 8.0), popk(T, 8.0))

def s_table(d, t, dur):
    S.chrome(d, "STEP 2 · COUNTING WORDS", "Counts become chances", "Do it for every word, turn counts into percentages, and you have a tiny language model.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    rows = ["the", "cat", "dog", "sat", "on"]
    cols = ["cat", "dog", "mat", "rug", "fish", "sat", "ate", "on", "the"]
    cnt = {("the", "cat"): 2, ("the", "dog"): 1, ("the", "mat"): 1, ("the", "rug"): 1, ("the", "fish"): 1,
           ("cat", "sat"): 1, ("cat", "ate"): 1, ("dog", "sat"): 1, ("sat", "on"): 2, ("on", "the"): 2}
    x0, y0, cw, rh = 330, 330, 112, 84
    S.box(d, (130, 250, 1380, 830), S.PANEL, None, 24, 0, k)
    S.text(d, (170, 290), "word", 26, S.DIM, "Bold", "lm", k=k)
    S.text(d, (x0 + cw * 2.5, 285), "the next word", 26, S.DIM, "Bold", "mm", k=k)
    for j, c in enumerate(cols):
        S.text(d, (x0 + cw * j + cw / 2, 340), c, 30, S.TXT, "Bold", "mm", k=k)
    for i, r in enumerate(rows):
        kk = kin(T, 0.8 + i * 0.5)
        y = y0 + 60 + i * rh
        token(d, 170, y + rh / 2 - 6, r, TOK, kk, 34)
        for j, c in enumerate(cols):
            n = cnt.get((r, c), 0)
            tot = sum(v for (a, _), v in cnt.items() if a == r)
            pct = prog(T, 4.5, 5.5)
            fill = mix(S.PANEL, PROB, 0.12 + 0.75 * (n / tot)) if n else mix(S.PANEL, S.LINE, 0.05)
            S.box(d, (x0 + cw * j + 6, y + 6, x0 + cw * (j + 1) - 6, y + rh - 12), fill, None, 10, 0, kk, shadow=False)
            if n:
                s = f"{round(100 * n / tot)}%" if pct > 0.5 else str(n)
                S.text(d, (x0 + cw * j + cw / 2, y + rh / 2 - 3), s, 30 if pct > 0.5 else 34, S.TXT, "Bold", "mm", k=kk)
    S.pill(d, (x0 + cw * 6.6, 288), "counts first... then percentages", 24, S.LINE, kin(T, 4.5))
    kc = kin(T, 6.4)
    card(d, 1430, 270, 360, 200, "A language", "model! (a tiny one)", OK, kc, 40, 30)
    kd = kin(T, 7.6)
    card(d, 1430, 520, 360, 260, "An old idea", "Shannon, 1948", S.DIM, kd, 40, 30)
    S.text(d, (1480, 730), "word-pair statistics", 26, S.DIM, "SemiBold", "lm", k=kd)

def s_memory(d, t, dur):
    S.chrome(d, "STEP 2 · COUNTING WORDS", "Problem: a goldfish memory", "Counting only sees the last word or two. The real clue is often much further back, and longer patterns explode.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    panel(d, (120, 250, 1120, 830), "", S.DIM, k)
    words = ["I", "grew", "up", "in", "France", ",", "so", "I", "speak", "fluent"]
    x, y = 170, 340
    for i, wd in enumerate(words):
        wdt = tok_w(d, wd, 40)
        if x + wdt > 1090: x, y = 170, y + 92
        col = PROB if (wd == "France" and T > 5.2) else (TOK if wd == "fluent" else mix(S.PANEL, S.LINE, 0.25))
        txt = S.ON_ACCENT if wd in ("fluent",) or (wd == "France" and T > 5.2) else S.TXT
        x = token(d, x, y, wd, col, kin(T, 0.5 + i * 0.08), 40, txt=txt) + 12
    S.box(d, (x, y - 34, x + 120, y + 34), mix(S.PANEL, PROB, 0.2), None, 14, 0, kin(T, 1.4), shadow=False)
    S.text(d, (x + 60, y), "?", 44, PROB, "Bold", "mm", k=kin(T, 1.4))
    S.pill(d, (620, 560), "a word counter only sees: \"fluent\"", 28, TOK, kin(T, 2.2))
    for i, (wd, col) in enumerate((("English?", S.DIM), ("Spanish?", S.DIM), ("French!", OK))):
        kk = kin(T, 3.0 + i * 0.7)
        token(d, 260 + i * 290, 680, wd, col, kk, 38)
    S.pill(d, (620, 790), "the clue, \"France\", is six words back", 26, PROB, kin(T, 5.2))
    kr = kin(T, 6.2)
    panel(d, (1170, 250, 1800, 830), "LOOK FURTHER BACK?", NO, kr, 26)
    rows = [("1 word back", "50,000 rows"), ("2 words back", "2.5 billion rows"), ("3 words back", "125 trillion rows")]
    for i, (a, b) in enumerate(rows):
        kk = kin(T, 6.6 + i * 0.8)
        y = 360 + i * 130
        S.text(d, (1210, y), a, 34, S.TXT, "Bold", "lm", k=kk)
        S.text(d, (1210, y + 48), b, 34, NO if i == 2 else NUM, "Bold", "lm", k=kk)
    S.text(d, (1485, 760), "with a 50,000-word vocabulary", 24, S.DIM, "SemiBold", "mm", k=kin(T, 7.0))
    S.text(d, (1485, 795), "(example), mostly empty", 24, S.DIM, "SemiBold", "mm", k=kin(T, 7.0))

# ---------- STEP 3 ----------
TOKS = [("Chat", 9312), ("bots", 1468), (" are", 389), (" un", 555), ("believ", 3245), ("ably", 2873), (" useful", 4465), ("!", 0)]

def s_tokens(d, t, dur):
    S.chrome(d, "STEP 3 · WORDS AS NUMBERS", "First, chop text into tokens", "Text is split into tokens: whole words, pieces of words, or punctuation. Each token has an ID number.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    S.box(d, (360, 250, 1560, 360), S.PANEL, None, 24, 0, k)
    S.text(d, (960, 305), "Chatbots are unbelievably useful!", 54, S.TXT, "Bold", "mm", k=k)
    S.arrow(d, (960, 380), (960, 450), S.LINE, 6, kin(T, 1.4))
    widths = [tok_w(d, s.strip() or s, 42) for s, _ in TOKS]
    total = sum(widths) + 22 * (len(TOKS) - 1)
    x = 960 - total / 2
    cols = [TOK, NUM, OK, ATT, PROB, NO, TOK, NUM]
    for i, (s, idn) in enumerate(TOKS):
        st = 1.8 + i * 0.35
        kk = kin(T, st)
        y = 530 + drop(T, st, 40)
        xr = token(d, x, y, s.strip(), cols[i], kk, 42)
        S.text(d, ((x + xr) / 2, 620), str(idn), 30, S.TXT, "Bold", "mm", k=kin(T, 5.0 + i * 0.15), mono=True)
        x = xr + 22
    S.text(d, (960, 670), "token ID numbers", 26, S.DIM, "SemiBold", "mm", k=kin(T, 5.0))
    S.pill(d, (960, 450 - 20 + 0), "", 1, S.PANEL, 0)
    S.pill(d, (500, 770), "example split and IDs: every model has its own", 24, S.LINE, kin(T, 6.0))
    S.pill(d, (1380, 770), "rule of thumb: a token is about 3/4 of an English word", 24, NUM, kin(T, 7.4))

def s_vectors(d, t, dur):
    S.chrome(d, "STEP 3 · WORDS AS NUMBERS", "Each token becomes a list of numbers", "Each token ID is swapped for a long list of numbers: hundreds or even thousands of them.", t, dur)
    T = tl(t, dur)
    rows = [("cat", [0.9, -0.4, 1.2, 0.1, -1.1, 0.6, 0.3, -0.7, 1.4, -0.2, 0.5, -0.9, 0.2]),
            ("kitten", [0.8, -0.5, 1.1, 0.3, -1.0, 0.7, 0.2, -0.6, 1.2, -0.1, 0.6, -0.8, 0.1]),
            ("pizza", [-0.6, 1.3, -0.2, -1.2, 0.4, -0.3, 1.0, 0.9, -0.8, 1.1, -0.4, 0.3, -1.3])]
    for i, (wd, vals) in enumerate(rows):
        st = 0.6 + i * 2.0
        kk = kin(T, st)
        y = 340 + i * 170 + drop(T, st, 30)
        token(d, 130, y, wd, TOK, kk, 44)
        S.arrow(d, (360, y), (430, y), S.LINE, 6, kin(T, st + 0.4))
        n = int(len(vals) * prog(T, st + 0.6, st + 1.6))
        if n: xr = vec(d, 450, y, vals[:n], 1, cell=92, h=74, size=26)
        if n == len(vals): S.text(d, (450 + 13 * 92 + 10, y), "...", 44, S.DIM, "Bold", "lm", k=kk)
    S.pill(d, (650, 830), "example values; a real list is far longer", 24, S.LINE, kin(T, 6.6))
    if T > 7.4:
        stamp(d, (1450, 830), "cat and kitten look alike!", PROB, 34, -3, kin(T, 7.4), popk(T, 7.4))

def s_map(d, t, dur):
    S.chrome(d, "STEP 3 · WORDS AS NUMBERS", "Similar meanings sit close together", "Those numbers are learned. Words used in similar ways end up near each other, like a map of meaning.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    S.box(d, (150, 245, 1250, 865), S.PANEL, None, 24, 0, k)
    for gx in range(1, 6):
        S.line(d, [(150 + gx * 183, 260), (150 + gx * 183, 830)], mix(S.PANEL, S.LINE, 0.08), 2, k)
    for gy in range(1, 4):
        S.line(d, [(165, 245 + gy * 150), (1235, 245 + gy * 150)], mix(S.PANEL, S.LINE, 0.08), 2, k)
    groups = [("animals", TOK, (390, 405), ["cat", "kitten", "dog", "puppy"]),
              ("food", PROB, (1000, 405), ["pizza", "bread", "apple"]),
              ("cities", NUM, (430, 672), ["Paris", "London", "Tokyo"]),
              ("moving", OK, (980, 672), ["run", "walk", "jump"])]
    offs = [(-90, -50), (60, -10), (-40, 60), (100, 70)]
    for gi, (name, col, c, words) in enumerate(groups):
        st = 1.0 + gi * 1.3
        kk = kin(T, st)
        if kk <= 0.01: continue
        S.circle(d, c, 140, mix(S.PANEL, col, 0.12), None, k=kk, shadow=False)
        for j, wd in enumerate(words):
            ox, oy = offs[j]
            p = (c[0] + ox * 0.95, c[1] + oy * 0.95)
            dot(d, p, 10, col, kin(T, st + j * 0.2))
            S.text(d, (p[0] + 18, p[1]), wd, 32, S.TXT, "Bold", "lm", k=kin(T, st + j * 0.2))
        S.text(d, (c[0], c[1] - 112), name, 26, col, "Bold", "mm", k=kk)
    S.pill(d, (700, 838), "a flat sketch of a space with hundreds of directions", 22, S.LINE, kin(T, 6.4))
    cards = [("Learned", "not typed in by anyone", NUM, 6.8), ("Meaning = place", "near means used alike", OK, 8.0)]
    for i, (a, b, col, st) in enumerate(cards):
        kk = kin(T, st)
        if kk <= 0.01: continue
        card(d, 1300, 280 + i * 230 + drop(T, st, 30), 490, 190, a, b, col, kk, 40, 28)

# ---------- STEP 4 ----------
def s_neuron(d, t, dur):
    S.chrome(d, "STEP 4 · A NETWORK OF DIALS", "One artificial neuron", "Multiply each input by a weight, add them up, then a simple bend: keep it if positive, else zero.", t, dur)
    T = tl(t, dur)
    ins = [0.5, -1.0, 2.0, 0.3]
    ws = [0.8, -0.2, 0.4, 1.0]
    c = (1000, 545)
    k = kin(T, 0.3)
    for i, (x, w) in enumerate(zip(ins, ws)):
        y = 310 + i * 150
        kk = kin(T, 0.5 + i * 0.3)
        S.box(d, (170, y - 45, 330, y + 45), NUM, None, 18, 0, kk)
        S.text(d, (250, y), f"{x:g}", 40, S.ON_ACCENT, "Bold", "mm", k=kk)
        kw = kin(T, 2.0 + i * 0.3)
        S.line(d, [(330, y), (c[0] - 90, c[1] + (y - 545) * 0.25)], mix(S.BG, S.LINE, 0.6), 3 + int(abs(w) * 6), kw)
        mx, my = 560, y + (c[1] + (y - 545) * 0.25 - y) * 0.35
        dial(d, (mx, my), 40, w * 1.4, NUM, kw)
        S.text(d, (mx + 55, my - 28), f"× {w:g}", 32, NUM, "Bold", "lm", k=kw)
    S.text(d, (250, 860 - 10), "inputs", 28, S.DIM, "Bold", "mm", k=kin(T, 0.6))
    S.text(d, (600, 860 - 10), "weights (dials)", 28, NUM, "Bold", "mm", k=kin(T, 2.0))
    kn = kin(T, 3.6)
    node(d, c, 90, PROB, kn, glow=0)
    S.text(d, c, "add", 40, S.ON_ACCENT, "Bold", "mm", k=kn)
    S.arrow(d, (1100, 545), (1250, 545), S.LINE, 7, kin(T, 4.4))
    # the maths, worked
    km = kin(T, 4.8)
    S.box(d, (1270, 300, 1800, 790), S.PANEL, None, 24, 0, km)
    lines = ["0.5×0.8 = 0.4", "−1×−0.2 = 0.2", "2×0.4 = 0.8", "0.3×1 = 0.3"]
    for i, ln in enumerate(lines):
        S.text(d, (1310, 360 + i * 62), ln, 34, S.TXT, "SemiBold", "lm", k=kin(T, 5.0 + i * 0.4), mono=True)
    S.line(d, [(1310, 610), (1760, 610)], S.LINE, 3, kin(T, 6.8))
    S.text(d, (1310, 655), "sum = 1.7", 40, PROB, "Bold", "lm", k=kin(T, 6.8), mono=True)
    S.text(d, (1310, 730), "positive: keep 1.7", 32, OK, "Bold", "lm", k=kin(T, 7.6))
    S.pill(d, (1535, 830 - 20), "example numbers", 22, S.LINE, kin(T, 5.0))

def s_layers(d, t, dur):
    S.chrome(d, "STEP 4 · A NETWORK OF DIALS", "Layers in, a score for every token out", "Thousands of neurons per layer, many layers deep. At the end: one score per token, turned into probabilities.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    xs = [210, 470, 730, 990]
    ns = [6, 7, 7, 6]
    pos = []
    for li, (x, n) in enumerate(zip(xs, ns)):
        pos.append([(x, 330 + j * (480 / (n - 1))) for j in range(n)])
    for li in range(3):
        kk = kin(T, 1.0 + li * 0.8)
        for a in pos[li]:
            for b in pos[li + 1]:
                S.line(d, [a, b], mix(S.BG, S.LINE, 0.28), 2, kk)
    wave = max(0, T - 3.4) * 1.3
    for li, col in enumerate(pos):
        kk = kin(T, 0.5 + li * 0.8)
        for j, p in enumerate(col):
            g = clamp(1 - abs(wave - li) * 1.4) if T > 3.4 else 0
            node(d, p, 24, NUM if li < 3 else PROB, kk, glow=g * 0.8)
    S.text(d, (210, 860 - 15), "token's numbers", 26, S.DIM, "Bold", "mm", k=kin(T, 0.6))
    S.text(d, (600, 860 - 15), "hidden layers", 26, S.DIM, "Bold", "mm", k=kin(T, 1.4))
    S.text(d, (990, 860 - 15), "scores", 26, PROB, "Bold", "mm", k=kin(T, 2.8))
    S.arrow(d, (1030, 570), (1100, 570), S.LINE, 6, kin(T, 5.0))
    S.box(d, (1110, 515, 1260, 625), mix(S.PANEL, SOFT, 0.6), None, 18, 0, kin(T, 5.2))
    S.text(d, (1185, 555), "soft", 30, S.TXT, "Bold", "mm", k=kin(T, 5.2))
    S.text(d, (1185, 590), "max", 30, S.TXT, "Bold", "mm", k=kin(T, 5.2))
    kp = kin(T, 5.8)
    panel(d, (1300, 260, 1800, 840), "PROBABILITIES", PROB, kp, 24)
    bars(d, 1310, 360, EX[:5], T, 6.0, w=260, rowh=78, size=30, lab_w=110)
    S.text(d, (1550, 790), "add up to 100%", 26, S.DIM, "Bold", "mm", k=kin(T, 8.0))
    S.pill(d, (600, 290 - 30), "very simplified", 22, S.LINE, kin(T, 2.0))

def s_dials(d, t, dur):
    S.chrome(d, "STEP 4 · A NETWORK OF DIALS", "The weights are dials: billions of them", "Every connection has a weight. Large models have billions of them, and nobody sets a single one by hand.", t, dur)
    T = tl(t, dur)
    rng = np.random.default_rng(3)
    angs = rng.uniform(-2.4, 2.4, (6, 14))
    ph = rng.uniform(0, 6.28, (6, 14))
    for i in range(6):
        for j in range(14):
            st = 0.3 + (i * 14 + j) * 0.03
            kk = kin(T, st, 0.3)
            a = angs[i, j] + 0.25 * math.sin(t * 1.5 + ph[i, j]) * (T > 6)
            dial(d, (190 + j * 110, 300 + i * 96), 36, a, NUM if (i + j) % 3 else ATT, kk)
    kc = kin(T, 4.4)
    if kc > 0.01:
        S.box(d, (560, 410, 1360, 690), S.PANEL, None, 30, 0, kc)
        S.text(d, (960, 490), "billions", 96, NUM, "Bold", "mm", k=kc)
        S.text(d, (960, 590), "of dials in a large model", 40, S.TXT, "Bold", "mm", k=kc)
        S.text(d, (960, 645), "(called parameters)", 30, S.DIM, "SemiBold", "mm", k=kc)
    if T > 7.6:
        stamp(d, (1470, 830 - 10), "nobody turns them by hand", PROB, 34, -4, kin(T, 7.6), popk(T, 7.6))

# ---------- STEP 5 ----------
S1 = ["The", "cat", "didn't", "cross", "the", "road", "because", "it", "was", "too", "tired"]
S2 = ["The", "cat", "didn't", "cross", "the", "road", "because", "it", "was", "too", "busy"]

def row_tokens(d, x, y, words, T, st0, size=38, hl=None, k=1.0):
    pos = []
    for i, wd in enumerate(words):
        col = (hl or {}).get(i, mix(S.PANEL, S.LINE, 0.25))
        txt = S.ON_ACCENT if hl and i in hl else S.TXT
        x0 = x
        x = token(d, x, y, wd, col, kin(T, st0 + i * 0.06) * k, size, txt=txt) + 10
        pos.append(((x0 + x - 10) / 2, y))
    return pos

def s_it(d, t, dur):
    S.chrome(d, "STEP 5 · ATTENTION", "What does \"it\" mean?", "Change one word at the end, and \"it\" means something different. The model has to look back and connect words.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    for r, (words, last, target, col, st) in enumerate(((S1, "tired", 1, OK, 0.4), (S2, "busy", 5, NUM, 4.4))):
        y = 400 + r * 250
        kk = kin(T, st)
        panel(d, (120, y - 110, 1800, y + 110), "", S.DIM, kk)
        hl = {7: ATT}
        if T > st + 1.2: hl[10] = col
        if T > st + 2.4: hl[target] = col
        pos = row_tokens(d, 170, y + 10, words, T, st, 40, hl, kk)
        if T > st + 2.4:
            a, b = pos[7], pos[target]
            g = prog(T, st + 2.4, st + 3.4)
            mid = ((a[0] + b[0]) / 2, y - 95)
            pts = [(a[0] + (b[0] - a[0]) * u, a[1] - 40 - 4 * u * (1 - u) * 50) for u in np.linspace(0, 1, 40)]
            S.line(d, grow(pts, g), ATT, 6, 1)
            S.text(d, (b[0], y + 70), "\"it\" = " + ("the cat" if target == 1 else "the road"), 28, col, "Bold", "mm", k=kin(T, st + 3.2))
    if T > 8.6:
        stamp(d, (960, 832), "MEANING DEPENDS ON CONTEXT", PROB, 34, -3, kin(T, 8.6), popk(T, 8.6))

ATTW = [0.04, 0.60, 0.04, 0.06, 0.03, 0.16, 0.07, 0.0, 0.0, 0.0, 0.0]

def s_attention(d, t, dur):
    S.chrome(d, "STEP 5 · ATTENTION", "Attention: each word looks back", "Each token scores how relevant every earlier token is, then blends in information from the ones that matter.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    S.box(d, (120, 250, 1800, 850), S.PANEL, None, 24, 0, k)
    pos = row_tokens(d, 170, 640, S1, T, 0.4, 40, {7: ATT}, 1)
    a = pos[7]
    for i, p in enumerate(pos):
        if i >= 7: continue   # attention only looks back at earlier tokens
        w = ATTW[i]
        st = 1.6 + abs(i - 7) * 0.2
        g = prog(T, st, st + 0.9)
        if g <= 0: continue
        hgt = 80 + 26 * abs(i - 7)
        pts = [(a[0] + (p[0] - a[0]) * u, a[1] - 44 - 4 * u * (1 - u) * hgt) for u in np.linspace(0, 1, 40)]
        S.line(d, grow(pts, g), mix(S.PANEL, ATT, 0.25 + 0.75 * clamp(w / 0.6)), 2 + int(w * 34), 1)
        if w >= 0.1:
            S.text(d, (p[0], p[1] + 62), f"{round(w * 100)}%", 30, ATT, "Bold", "mm", k=kin(T, st + 0.8))
    S.text(d, (a[0], a[1] + 62), "looking", 26, ATT, "Bold", "mm", k=kin(T, 1.2))
    S.pill(d, (1580, 300), "illustrative weights", 22, S.LINE, kin(T, 2.0))
    # it's numbers get a blend of cat's numbers
    kb = kin(T, 6.0)
    S.text(d, (170, 760), "\"it\" before:", 30, S.TXT, "Bold", "lm", k=kb)
    vec(d, 380, 760, [0.2, -0.3, 0.1, 0.4, -0.2, 0.1, 0.3, -0.1], kb, cell=50, h=48, show=False)
    kc = kin(T, 7.4)
    S.arrow(d, (800, 760), (870, 760), S.LINE, 6, kc)
    S.text(d, (900, 760), "after:", 30, S.TXT, "Bold", "lm", k=kc)
    vec(d, 1000, 760, [0.8, -0.4, 1.0, 0.3, -0.9, 0.5, 0.3, -0.6], kc, cell=50, h=48, show=False)
    S.text(d, (1430, 760), "now \"cat-flavoured\"", 30, ATT, "Bold", "lm", k=kin(T, 8.2))

def s_stack(d, t, dur):
    S.chrome(d, "STEP 5 · ATTENTION", "Stack it up: a transformer", "Attention, then a network layer, repeated dozens of times. This design, the transformer, was published in 2017.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    cx = 700
    n = 5
    for i in range(n):
        st = 0.6 + i * 0.6
        kk = kin(T, st)
        y = 760 - i * 100 - (1 - pop(T, st, st + 0.6)) * 60
        S.box(d, (cx - 300, y - 40, cx - 10, y + 40), ATT, None, 18, 0, kk)
        S.text(d, (cx - 155, y), "attention", 34, S.ON_ACCENT, "Bold", "mm", k=kk)
        S.box(d, (cx + 10, y - 40, cx + 300, y + 40), NUM, None, 18, 0, kk)
        S.text(d, (cx + 155, y), "network", 34, S.ON_ACCENT, "Bold", "mm", k=kk)
    for j in range(3): dot(d, (cx, 282 + j * 13), 4, S.DIM, kin(T, 3.6))
    S.pill(d, (cx + 420, 560), "× dozens", 34, S.LINE, kin(T, 3.8))
    # data flowing up
    if T > 4.4:
        for j in range(3):
            u = (t * 0.4 + j / 3) % 1
            y = 830 - u * 560
            S.circle(d, (cx - 340, y), 12, PROB, None, k=kin(T, 4.4), shadow=False)
            S.circle(d, (cx + 340, y), 12, PROB, None, k=kin(T, 4.4), shadow=False)
    S.text(d, (cx, 850 - 10), "tokens' numbers go in at the bottom", 26, S.DIM, "Bold", "mm", k=kin(T, 1.0))
    token(d, cx, 245, "scores for the next token", PROB, kin(T, 5.0), 30, anchor="m")
    cards = [("Each layer refines", "the meaning of every token", ATT, 5.8), ("Looks at all of it", "the whole text so far", NUM, 7.0),
             ("Transformer", "published in 2017", OK, 8.2)]
    for i, (a, b, col, st) in enumerate(cards):
        kk = kin(T, st)
        if kk <= 0.01: continue
        card(d, 1260, 270 + i * 190 + drop(T, st, 30), 540, 165, a, b, col, kk, 38, 28)

# ---------- STEP 6 ----------
def s_hide(d, t, dur):
    S.chrome(d, "STEP 6 · LEARNING FROM TEXT", "Hide the next word, then guess", "Training uses real text. Cover up the next token, let the model guess, then reveal the answer.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    panel(d, (130, 250, 1790, 470), "A SENTENCE FROM THE TRAINING TEXT", S.DIM, k, 24)
    x = sentence(d, 190, 390, SENT, T, 0.6, size=48)
    flip = prog(T, 7.4, 8.0)
    kb = kin(T, 1.6)
    S.box(d, (x, 390 - 40, x + 190, 390 + 40), mix(S.LINE, PROB, flip), None, 16, 0, kb)
    S.text(d, (x + 95, 390), "mat" if flip > 0.5 else "hidden", 38 if flip > 0.5 else 30, S.ON_ACCENT, "Bold", "mm", k=kb)
    kg = kin(T, 2.8)
    panel(d, (130, 520, 1100, 850), "AN UNTRAINED MODEL GUESSES", NUM, kg, 24)
    guess = [("banana", 0.31, NUM), ("the", 0.22, NUM), ("floor", 0.12, NUM), ("mat", 0.02, PROB)]
    bars(d, 160, 610, guess, T, 3.2, w=520, rowh=62, size=30, lab_w=160)
    if T > 8.2:
        cross_mark(d, (1000, 610), 50, NO, kin(T, 8.2))
        S.text(d, (1230, 640), "mat only got 2%", 40, NO, "Bold", "lm", k=kin(T, 8.4))
        S.text(d, (1230, 700), "a bad guess", 32, S.DIM, "SemiBold", "lm", k=kin(T, 8.6))
    S.pill(d, (1450, 560), "example numbers", 22, S.LINE, kin(T, 3.4))

def s_nudge(d, t, dur):
    S.chrome(d, "STEP 6 · LEARNING FROM TEXT", "Wrong? Nudge every dial a little", "Measure how wrong it was, then work backwards and nudge every dial so \"mat\" gets a bit more likely next time.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    # layers with a backward-flowing error
    xs = [260, 520, 780, 1040]
    for li, x in enumerate(xs):
        for j in range(5):
            p = (x, 330 + j * 110)
            if li < 3:
                for jj in range(5):
                    S.line(d, [p, (xs[li + 1], 330 + jj * 110)], mix(S.BG, S.LINE, 0.22), 2, k)
    back = max(0, T - 2.0) * 1.1
    for li, x in enumerate(xs):
        g = clamp(1 - abs((3 - li) - back) * 1.3) if T > 2.0 else 0
        for j in range(5):
            node(d, (x, 330 + j * 110), 24, NUM if li < 3 else PROB, k)
            if g > 0.05: S.circle(d, (x, 330 + j * 110), 34, None, NO, 5, k=g)
    if T > 2.0:
        S.arrow(d, (1100, 850), (220, 850), NO, 6, kin(T, 2.0))
        S.text(d, (660, 816), "the error flows backwards", 28, NO, "Bold", "mm", k=kin(T, 2.4))
    # small dials turning
    for j in range(3):
        a = -0.8 + 0.6 * prog(T, 5.0 + j * 0.3, 6.5 + j * 0.3)
        dial(d, (390 + j * 260, 270), 30, a, NUM, kin(T, 4.6))
    S.pill(d, (650, 222 + 0), "", 1, S.PANEL, 0)
    # before / after bars
    kp = kin(T, 6.6)
    panel(d, (1200, 260, 1800, 840), "CHANCE OF \"MAT\"", PROB, kp, 24)
    for i, (lab, fr, col, st) in enumerate((("before", 0.02, mix(S.PANEL, PROB, 0.5), 7.0), ("after", 0.035, PROB, 8.0))):
        kk = kin(T, st)
        y = 420 + i * 170
        S.text(d, (1240, y), lab, 34, S.TXT, "Bold", "lm", k=kk)
        S.box(d, (1240, y + 30, 1760, y + 100), mix(S.PANEL, S.LINE, 0.07), None, 14, 0, kk, shadow=False)
        L = 520 * fr * 6 * prog(T, st, st + 0.8)
        if L > 4: S.box(d, (1240, y + 30, 1240 + L, y + 100), col, None, 14, 0, kk, shadow=False)
        S.text(d, (1240 + L + 16, y + 65), f"{fr * 100:.1f}%".replace(".0%", "%"), 32, S.TXT, "Bold", "lm", k=kk)
    S.text(d, (1500, 790), "a tiny step each time", 28, S.DIM, "Bold", "mm", k=kin(T, 8.8))

def s_scale(d, t, dur):
    S.chrome(d, "STEP 6 · LEARNING FROM TEXT", "Now repeat... an enormous number of times", "Guess, check, nudge, over huge amounts of text. Grammar, facts and style are picked up along the way.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    # a stack of pages growing
    n = int(2 + prog(T, 0.5, 6.0) * 14)
    for i in range(n):
        x, y = 260 + (i % 4) * 8, 800 - i * 30
        S.box(d, (x, y - 24, x + 320, y), mix(S.PANEL, SOFT, 0.5 + 0.5 * (i % 2)), mix(S.PANEL, S.LINE, 0.3), 6, 2, 1)
    S.text(d, (420, 300 - 10), "huge amounts of text", 30, S.DIM, "Bold", "mm", k=kin(T, 0.8))
    # loop arrows
    c, r = (880, 560), 150
    kl = kin(T, 1.2)
    for i, (lab, col) in enumerate((("guess", NUM), ("check", PROB), ("nudge", OK))):
        a = -math.pi / 2 + i * 2 * math.pi / 3 + max(0, T - 1.5) * 0.9
        p = (c[0] + r * math.cos(a), c[1] + r * math.sin(a))
        token(d, p[0], p[1], lab, col, kl, 32, anchor="m")
    S.circle(d, c, r, None, mix(S.BG, S.LINE, 0.3), 4, k=kl)
    cards = [("Grammar", "how sentences fit together", TOK, 4.6), ("Facts", "lots of them, not all reliable", PROB, 6.0),
             ("Styles", "poems, code, emails, recipes", ATT, 7.4)]
    for i, (a, b, col, st) in enumerate(cards):
        kk = kin(T, st)
        if kk <= 0.01: continue
        card(d, 1170, 260 + i * 190 + drop(T, st, 30), 620, 165, a, b, col, kk, 40, 28)
    if T > 8.8:
        stamp(d, (880, 820 - 10), "all from guessing the next token", PROB, 32, -3, kin(T, 8.8), popk(T, 8.8))

# ---------- STEP 7 ----------
SC = [2.0, 1.2, 0.8, 0.5, 0.1]
LAB = ["mat", "floor", "sofa", "bed", "roof"]

def s_temp(d, t, dur):
    S.chrome(d, "STEP 7 · BECOMING A CHATBOT", "Picking a word: the temperature dial", "It usually doesn't just take the top word: it rolls weighted dice. Temperature sets how adventurous that roll is.", t, dur)
    T = tl(t, dur)
    for i, (name, temp, col) in enumerate((("LOW", 0.4, NUM), ("MEDIUM", 1.0, OK), ("HIGH", 2.0, NO))):
        st = 0.6 + i * 2.2
        kk = kin(T, st)
        if kk <= 0.01: continue
        x0 = 130 + i * 565
        panel(d, (x0, 250, x0 + 530, 790), "", S.DIM, kk)
        dial(d, (x0 + 80, 330), 40, -2.0 + (i * 2.0), col, kk)
        S.text(d, (x0 + 140, 316), name, 36, col, "Bold", "lm", k=kk)
        S.text(d, (x0 + 140, 356), "temperature", 26, S.DIM, "SemiBold", "lm", k=kk)
        ps = soft(SC, temp)
        bars(d, x0 + 10, 450, [(LAB[j], ps[j], col) for j in range(5)], T, st + 0.4, w=290, rowh=66, size=28, lab_w=110, gap=0.15)
    S.text(d, (395, 830), "safe and predictable", 28, NUM, "Bold", "mm", k=kin(T, 1.6))
    S.text(d, (960, 830), "a balance", 28, OK, "Bold", "mm", k=kin(T, 3.8))
    S.text(d, (1525, 830), "varied, can go off the rails", 28, NO, "Bold", "mm", k=kin(T, 6.0))
    S.pill(d, (1640, 222), "example numbers", 22, S.LINE, kin(T, 1.0))

def s_chat(d, t, dur):
    S.chrome(d, "STEP 7 · BECOMING A CHATBOT", "From text predictor to assistant", "A raw model just continues text. Training on example chats and people's ratings turns it into an assistant.", t, dur)
    T = tl(t, dur)
    ka = kin(T, 0.4)
    panel(d, (130, 250, 930, 780), "RAW MODEL: JUST CONTINUES", S.DIM, ka, 24)
    q = "What's the capital of France?"
    S.box(d, (170, 320, 890, 400), mix(S.PANEL, SOFT, 0.8), None, 18, 0, ka, shadow=False)
    S.text(d, (200, 360), q, 34, S.TXT, "Bold", "lm", k=ka)
    for i, ln in enumerate(["What's the capital of Spain?", "What's the capital of Italy?", "Quiz answers on page 12..."]):
        kk = kin(T, 1.4 + i * 0.7)
        S.text(d, (200, 460 + i * 70), ln, 34, NO, "SemiBold", "lm", k=kk)
    S.pill(d, (530, 730), "plausible text, not a helpful answer", 24, S.LINE, kin(T, 3.6))
    kb = kin(T, 4.6)
    panel(d, (990, 250, 1790, 780), "AFTER CHAT TRAINING", OK, kb, 24)
    roles = [("User:", "What's the capital of France?", TOK), ("Assistant:", "Paris.", PROB)]
    for i, (r, s, col) in enumerate(roles):
        kk = kin(T, 5.0 + i * 1.0)
        y = 360 + i * 120
        S.text(d, (1030, y), r, 34, col, "Bold", "lm", k=kk)
        S.text(d, (1230, y), s, 34, S.TXT, "SemiBold", "lm", k=kk)
    S.text(d, (1030, 600), "the chat is still one long text;", 28, S.DIM, "SemiBold", "lm", k=kin(T, 6.8))
    S.text(d, (1030, 640), "the model predicts the assistant's part", 28, S.DIM, "SemiBold", "lm", k=kin(T, 6.8))
    for i, (s, col) in enumerate((("example chats", TOK), ("people's ratings", PROB))):
        token(d, 1060 + i * 330, 720, s, col, kin(T, 7.8 + i * 0.5), 28)
    if T > 9.0:
        stamp(d, (960, 828), "SAME NEXT-TOKEN ENGINE", PROB, 34, -3, kin(T, 9.0), popk(T, 9.0))

def s_limits(d, t, dur):
    S.chrome(d, "STEP 7 · BECOMING A CHATBOT", "What that means for you", "It sees a limited window of text, it can sound sure and still be wrong, and its knowledge stops at its training date.", t, dur)
    T = tl(t, dur)
    items = [("A limited window", "it can only see so many tokens at once", NUM),
             ("Plausible, not checked", "it can be confidently wrong: verify key facts", NO),
             ("Frozen knowledge", "learned up to a cutoff, unless given tools like search", ATT)]
    for i, (a, b, col) in enumerate(items):
        st = 0.5 + i * 2.2
        kk = kin(T, st)
        if kk <= 0.01: continue
        y = 260 + i * 195 + drop(T, st, 40)
        S.box(d, (200, y, 1720, y + 170), S.PANEL, None, 26, 0, kk)
        S.circle(d, (300, y + 85), 52, col, None, k=kk)
        S.text(d, (300, y + 85), str(i + 1), 50, S.ON_ACCENT, "Bold", "mm", k=kk)
        S.text(d, (390, y + 60), a, 48, S.TXT, "Bold", "lm", k=kk)
        S.text(d, (390, y + 122), b, 32, S.DIM, "SemiBold", "lm", k=kk)
    if T > 8.6:
        stamp(d, (1520, 270), "a great tool, not an oracle", PROB, 32, 4, kin(T, 8.6), popk(T, 8.6))

def s_recap(d, t, dur):
    S.chrome(d, "RECAP", "Every word is a guess", "Guess one token at a time. Tokens become numbers. Attention links words. Learn by guess, check, nudge. Then chat training.", t, dur)
    T = tl(t, dur)
    cards = [("1", "One token at a time", "predict, pick, add, repeat", TOK), ("2", "Counting is too short", "the clue is often far back", S.DIM),
             ("3", "Tokens become numbers", "similar meanings sit close", NUM), ("4", "Attention links words", "dozens of stacked layers", ATT),
             ("5", "Guess, check, nudge", "billions of dials, tuned on text", OK), ("6", "Chat training", "plus a temperature dial", PROB)]
    for i, (n, a, b, c) in enumerate(cards):
        st = 0.4 + i * 1.1
        k = kin(T, st)
        if k <= 0.01: continue
        col, row = i % 3, i // 3
        x, y = 150 + col * 550, 270 + row * 270 + drop(T, st, 50)
        S.box(d, (x, y, x + 510, y + 230), S.PANEL, None, 24, 0, k)
        S.circle(d, (x + 70, y + 70), 40 * max(0.01, popk(T, st + 0.1)), c, None, k=k)
        S.text(d, (x + 70, y + 70), n, 38, S.ON_ACCENT, "Bold", "mm", k=k)
        S.text(d, (x + 125, y + 70), a, 32, S.TXT, "Bold", "lm", k=k)
        S.text(d, (x + 40, y + 165), b, 28, S.DIM, "SemiBold", "lm", k=k)

def s_end(d, t, dur):
    T = tl(t, dur)
    k = kin(T, 0.3, 0.6)
    S.pill(d, (W // 2, 230 + drop(T, 0.3, 30)), "NEXT EPISODE", 30, S.ACCENT, k)
    S.text(d, (W // 2, 330), "How does a phone camera turn light into a photo?", 66, S.TXT, "Bold", "mm", k=kin(T, 0.8, 0.6))
    ke = kin(T, 1.8)
    # a generic sensor: a grid of colour-filtered pixels with light arriving
    x0, y0, n, c = 760, 450, 8, 50
    bay = [[(214, 72, 64), (64, 170, 84)], [(64, 170, 84), (64, 110, 214)]]
    S.box(d, (x0 - 20, y0 - 20, x0 + n * c + 20, y0 + n * (c - 10) + 20), S.LINE, None, 16, 0, ke)
    for i in range(n):
        for j in range(n):
            col = bay[i % 2][j % 2]
            S.box(d, (x0 + j * c + 3, y0 + i * (c - 10) + 3, x0 + (j + 1) * c - 3, y0 + (i + 1) * (c - 10) - 3), col, None, 4, 0, ke, shadow=False)
    if T > 3.0:
        for j in range(4):
            u = (t * 0.5 + j / 4) % 1
            sx = 520 + j * 60
            p0, p1 = (sx, 420), (x0 + 60 + j * 90, y0 + 100)
            p = (p0[0] + (p1[0] - p0[0]) * u, p0[1] + (p1[1] - p0[1]) * u)
            S.line(d, [p0, p], mix(S.BG, PROB, 0.8), 5, kin(T, 3.0))
    S.text(d, (W // 2, 900), "Subscribe so you don't miss it", 40, S.TXT, "SemiBold", "mm", k=kin(T, 3.4))

SCENES = [("01_hook", s_hook, 12), ("02_cover", s_cover, 12),
          ("03_guess", s_guess, 12), ("04_probs", s_probs, 12), ("05_loop", s_loop, 12),
          ("06_count", s_count, 12), ("07_table", s_table, 12), ("08_memory", s_memory, 12),
          ("09_tokens", s_tokens, 12), ("10_vectors", s_vectors, 12), ("11_map", s_map, 12),
          ("12_neuron", s_neuron, 12), ("13_layers", s_layers, 12), ("14_dials", s_dials, 12),
          ("15_it", s_it, 12), ("16_attention", s_attention, 12), ("17_stack", s_stack, 12),
          ("18_hide", s_hide, 12), ("19_nudge", s_nudge, 12), ("20_scale", s_scale, 12),
          ("21_temp", s_temp, 12), ("22_chat", s_chat, 12), ("23_limits", s_limits, 12),
          ("24_recap", s_recap, 12), ("25_end", s_end, 8)]

NARRATION = {
 "01_hook": "You ask a chatbot a question, and the answer flows out, word by word. It feels like it's thinking. But here's what's really going on: every single piece of that answer is a guess. A very good guess about what comes next. So how does a machine get so good at guessing?",
 "02_cover": "We're going to build one, layer by layer. We'll start with a single guess. Then we'll try simple counting, and see why it fails. We'll turn words into numbers, wire up a network of dials, add a clever trick called attention, teach it from text, and finally, turn it into a chatbot.",
 "03_guess": "Step one: a single guess. At its heart, a language model has exactly one job. You give it some text, like, the cat sat on the, and it predicts what comes next. It's a lot like the word suggestions above your phone's keyboard. Same basic job, but a far bigger brain.",
 "04_probs": "And here's the key detail. It doesn't just pick one word. It gives every possible next piece a probability. Mat might get forty-one percent. Floor, eighteen. Sofa, twelve. Tens of thousands of other options get almost nothing. And all of those chances add up to a hundred percent.",
 "05_loop": "Then it picks one, sticks it on the end, and feeds the longer text back in, to predict the next piece. Predict, pick, add. Predict, pick, add. That's the whole trick! A long, thoughtful answer is just this little loop, run over and over, one piece at a time.",
 "06_count": "Step two: how could we make those guesses? The simplest way is counting. Take some text, and for every word, count which word comes next. Here, the word the is followed by cat twice, and by mat, dog, rug and fish once each. So after the, cat has a two in six chance.",
 "07_table": "Do that for every word, and you get a table of counts. Divide each count by its row total, and you've got percentages. Congratulations: that's a tiny language model! People have played with this idea for a long time. Claude Shannon generated text from word-pair statistics back in 1948.",
 "08_memory": "But counting has a goldfish memory. Try this: I grew up in France, so I speak fluent... A word counter only sees fluent. The real clue, France, is six words back. And if you try to count longer patterns, the table explodes. With a fifty thousand word vocabulary, three words back needs over a hundred trillion rows.",
 "09_tokens": "Step three: words as numbers. Real models don't even use whole words. They chop text into tokens: whole words, pieces of words, or punctuation. Unbelievably might become un, believ, and ably. Each token has an I D number. As a rough rule, a token is about three quarters of an English word.",
 "10_vectors": "Then each token I D is swapped for a long list of numbers, called an embedding. In real models, it's hundreds, or even thousands of numbers per token. And look: the lists for cat and kitten come out very similar, while pizza looks completely different. Why would that be?",
 "11_map": "Because those numbers aren't typed in by anyone. They're learned. Words that get used in similar ways end up with similar numbers. If you could squash that space flat, you'd see neighbourhoods: animals over here, food over there, cities, and action words. Meaning becomes a place.",
 "12_neuron": "Step four: a network of dials. The basic building block is an artificial neuron, and it's simple. Take some input numbers. Multiply each one by a weight. Add them all up. Then apply a simple bend: here, keep the result if it's positive, otherwise make it zero. That's it. Multiply, add, bend.",
 "13_layers": "Now wire up thousands of these neurons in a layer, and stack many layers. A token's numbers flow in on the left, get mixed and transformed layer after layer, and at the very end, there's one score for every token in the vocabulary. A step called softmax turns those scores into probabilities that add up to a hundred percent.",
 "14_dials": "Every one of those weights is like a dial. Turn it a little, and the output changes a little. Large models have billions of these dials, called parameters. And here's the amazing part: nobody sets a single one of them by hand. We'll see how they get set in a moment.",
 "15_it": "Step five: attention. Look at these two sentences. The cat didn't cross the road because it was too tired. Here, it means the cat. Now change one word. Because it was too busy. Suddenly, it means the road! To guess well, the model has to connect words that are far apart.",
 "16_attention": "That's what attention does. Each token looks back at every earlier token and scores how relevant it is. Here, it pays most attention to cat. Then it blends in information from the tokens that matter. So after attention, the numbers for it carry a bit of cat inside them. This is a simplified picture, but that's the core idea.",
 "17_stack": "A model stacks these blocks: attention, then a network layer, then attention again, dozens of times. Each layer refines what every token means, using the whole text so far. This design is called the transformer, and it was published by a team of researchers in 2017. It's the T in G P T.",
 "18_hide": "Step six: learning. So how do those billions of dials get set? With a simple game. Take a real sentence from the training text. Hide the next token. Let the model guess. At the start, its dials are random, so it guesses nonsense, like banana. The right answer, mat, gets just two percent.",
 "19_nudge": "So we measure how wrong it was. Then a method called backpropagation works backwards through every layer, and figures out which way to turn each dial to make mat a bit more likely. Every dial gets nudged, just a tiny bit. The next time, mat gets a slightly higher score.",
 "20_scale": "Now repeat that. Guess, check, nudge. Over a huge amount of text, far more than any person could read in many lifetimes. And something remarkable happens. Just to get better at guessing, the model picks up grammar, lots of facts, and different styles of writing, from poems to computer code.",
 "21_temp": "Step seven: becoming a chatbot. First, how does it pick a word? Usually not just the top one. It rolls weighted dice. A setting called temperature changes the odds. Low temperature sharpens them, so it plays it safe. High temperature flattens them, so it gets more varied, and can go off the rails.",
 "22_chat": "But a raw model just continues text. Ask it the capital of France, and it might reply with more quiz questions, because that's what often follows in its training text! So it gets extra training on example conversations, and on people's ratings of good answers. A chat is still one long text. The model just predicts the assistant's part.",
 "23_limits": "And that tells you how to use it well. It can only see a limited window of text at once. It produces plausible text, so it can sound confident and still be wrong: check facts that matter. And its knowledge stops at its training cutoff, unless it's given tools like search.",
 "24_recap": "Let's recap! A chatbot writes one token at a time: predict, pick, add, repeat. Counting alone is too short-sighted. Tokens become lists of numbers, where similar meanings sit close together. Attention links words across the text, in dozens of stacked layers. Billions of dials are tuned by guess, check, nudge. And chat training turns it into an assistant.",
 "25_end": "Next episode: how does a phone camera turn light into a photo? Subscribe so you don't miss it!",
}
OUTPUT = "how_chatbots_predict_the_next_word_ep21_narrated.mp4"

def render(name, fn, dur): S.render_to("ep21", name, fn, dur)

if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(S.preview("ep21", SCENES))
