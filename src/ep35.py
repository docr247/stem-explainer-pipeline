"""Tech 101, episode 35: How does a website store your password without knowing it?  (chalk style, myth-buster)

Three myths, tested: 1 "the site keeps your password" (false on well-run sites: it keeps a hash),
2 "hashing is just encryption" (false: no key, no way back), 3 "hashed means a leak is harmless"
(false: attackers guess; salt and slow hashing raise the cost; strong unique passwords matter).
Chapters: 1 the problem (plain text), 2 hashing + myth 1, 3 myth 2 (encryption vs hashing),
4 myth 3 (guessing, lookup tables), 5 salt, 6 slow hashing, then what it means for you.

All hex shown on screen is real SHA-256 output, computed with hashlib at render time (truncated with "...").
Speeds are labelled as rough or example values: a graphics card can try billions of fast hashes per second;
0.1 s per guess is an example cost setting for a slow password hash.
No brands, logos or real people: generic sketches only.
"""
import math, sys, hashlib
import style
from style import clamp, ease, prog, grow, mix
from ep4 import A, lerp, write, sketch_box, node, cross, tick
from ep20 import chalk, chalk_arrow
from ep14 import verdict, myth_card
from ep32 import lock

S = style.get("chalk")
W, H, FPS = S.W, S.H, S.FPS
VOICE, SPEED, LANG = S.VOICE, S.SPEED, S.LANG

HI, OK, BAD = S.HILITE, S.GOOD, S.BAD
HASHC = S.ACCENT                     # hashes are always chalk-blue
SALTC = S.EXTRA                      # salt is always violet
DARK = mix(S.BG, (0, 0, 0), 0.18)


def sha(s, n=None):
    h = hashlib.sha256(s.encode()).hexdigest()
    return h if n is None else h[:n] + "..."


# ======================================================================= drawing helpers
def login_box(d, x, y, k, typed=1.0, user="asha", pw_len=8, st=S, w=520):
    """A generic sign-in form: username field, password dots, a button."""
    if k <= 0.01: return
    sketch_box(d, (x, y, x + w, y + 330), st.LINE, k, 18, 4, st=st)
    write(d, (x + 30, y + 50), "Sign in", 40, st.TXT, k, "Bold", "lm", st=st)
    sketch_box(d, (x + 30, y + 90, x + w - 30, y + 150), st.DIM, k, 10, 3, fill=DARK, st=st)
    write(d, (x + 50, y + 120), user, 30, st.TXT, (k - 0.3) / 0.7, "Regular", "lm", st=st)
    sketch_box(d, (x + 30, y + 170, x + w - 30, y + 230), st.DIM, k, 10, 3, fill=DARK, st=st)
    n = int(pw_len * clamp(typed))
    for i in range(n):
        cx = x + 62 + i * 34
        d.ellipse([cx - 9, y + 191, cx + 9, y + 209], fill=st.fade(st.TXT, k))
    sketch_box(d, (x + w / 2 - 90, y + 255, x + w / 2 + 90, y + 310), st.ACCENT, k, 24, 3, st=st)
    write(d, (x + w / 2, y + 282), "log in", 28, st.ACCENT, k, "Bold", "mm", st=st)


def server(d, cx, cy, k, st=S, s=1.0, label="the website's server"):
    """Three stacked server boxes with little lights."""
    if k <= 0.01: return
    for i in range(3):
        y0 = cy - 120 * s + i * 82 * s
        sketch_box(d, (cx - 120 * s, y0, cx + 120 * s, y0 + 70 * s), st.LINE, clamp(k * 3 - i), 10, 4, st=st)
        for j in range(3):
            d.ellipse([cx + 60 * s + j * 18 * s - 5, y0 + 35 * s - 5, cx + 60 * s + j * 18 * s + 5, y0 + 35 * s + 5],
                      fill=st.fade(st.GOOD if j == 0 else st.DIM, clamp(k * 3 - i)))
        chalk(d, [(cx - 95 * s, y0 + 35 * s), (cx + 20 * s, y0 + 35 * s)], st.DIM, clamp(k * 3 - i), 3, st)
    if label: write(d, (cx, cy + 150 * s), label, int(28 * s), st.DIM, k, "Regular", "mm", st=st)


def table(d, x, y, rows, k, head=("user", "stored"), widths=(220, 560), col2=None, size=28, rh=62, mono2=True, st=S):
    """A hand-drawn database table. rows = [(user, value), ...]."""
    if k <= 0.01: return
    w = sum(widths)
    n = len(rows) + 1
    sketch_box(d, (x, y, x + w, y + rh * n), st.LINE, k, 10, 4, st=st)
    chalk(d, [(x + widths[0], y), (x + widths[0], y + rh * n)], st.LINE, k, 3, st)
    for i in range(1, n):
        chalk(d, [(x, y + rh * i), (x + w, y + rh * i)], mix(st.BG, st.LINE, 0.55), k, 2, st)
    write(d, (x + 20, y + rh / 2), head[0], size, st.HILITE, k, "Bold", "lm", st=st)
    write(d, (x + widths[0] + 20, y + rh / 2), head[1], size, st.HILITE, k, "Bold", "lm", st=st)
    for i, (u, v) in enumerate(rows):
        kk = clamp(k * (len(rows) + 1) - i - 1)
        yy = y + rh * (i + 1.5)
        write(d, (x + 20, yy), u, size, st.TXT, kk, "Regular", "lm", st=st)
        write(d, (x + widths[0] + 20, yy), v, size - (2 if mono2 else 0), col2 or st.TXT, kk, "Bold", "lm", mono=mono2, st=st)


def blender(d, cx, cy, k, t=0.0, spin=0.0, st=S, s=1.0, col=None, label="hash function"):
    """The one-way blender: a jar on a base with spinning blades."""
    if k <= 0.01: return
    col = col or st.ACCENT
    jar = [(cx - 110 * s, cy - 150 * s), (cx + 110 * s, cy - 150 * s), (cx + 75 * s, cy + 90 * s), (cx - 75 * s, cy + 90 * s)]
    d.polygon(jar, fill=st.fade(DARK, k))
    chalk(d, jar + [jar[0]], col, k, 5, st)
    chalk(d, [(cx - 125 * s, cy - 160 * s), (cx + 125 * s, cy - 160 * s)], col, k, 7, st)
    sketch_box(d, (cx - 100 * s, cy + 90 * s, cx + 100 * s, cy + 170 * s), col, k, 12, 4, st=st)
    S.circle(d, (cx, cy + 130 * s), 14 * s, None, st.DIM, 3, k)
    a = t * 9 * spin
    for i in range(3):
        an = a + i * 2 * math.pi / 3
        chalk(d, [(cx, cy + 40 * s), (cx + 60 * s * math.cos(an), cy + 40 * s + 14 * s * math.sin(an))], st.TXT, k, 5, st)
    if label: write(d, (cx, cy - 200 * s), label, int(32 * s), col, k, "Bold", "mm", st=st)


def key(d, cx, cy, s, col, k, st=S):
    if k <= 0.01: return
    S.circle(d, (cx - 50 * s, cy), 26 * s, None, col, max(3, int(5 * s)), k)
    chalk(d, [(cx - 24 * s, cy), (cx + 60 * s, cy)], col, k, max(3, int(6 * s)), st)
    chalk(d, [(cx + 40 * s, cy), (cx + 40 * s, cy + 22 * s)], col, k, max(3, int(5 * s)), st)
    chalk(d, [(cx + 58 * s, cy), (cx + 58 * s, cy + 16 * s)], col, k, max(3, int(5 * s)), st)


def boxlock(d, cx, cy, s, col, k, open_=0.0, st=S):
    """A locked chest (encryption)."""
    if k <= 0.01: return
    sketch_box(d, (cx - 110 * s, cy - 40 * s, cx + 110 * s, cy + 90 * s), col, k, 10, 5, st=st)
    lid = -0.5 * ease(open_)
    ca, sa = math.cos(lid), math.sin(lid)
    px, py = cx - 110 * s, cy - 40 * s
    pts = [(0, 0), (220 * s, 0), (220 * s, -50 * s), (0, -50 * s), (0, 0)]
    chalk(d, [(px + x * ca - y * sa, py + x * sa + y * ca) for x, y in pts], col, k, 5, st)
    lock(d, cx, cy + 5 * s, 0.7 * s, HI, k, open_=open_, st=st)


def stopwatch(d, cx, cy, r, frac, col, k, st=S):
    if k <= 0.01: return
    S.circle(d, (cx, cy), r, None, col, 5, k)
    chalk(d, [(cx - 14, cy - r - 18), (cx + 14, cy - r - 18)], col, k, 6, st)
    chalk(d, [(cx, cy - r), (cx, cy - r - 18)], col, k, 5, st)
    a = -math.pi / 2 + 2 * math.pi * frac
    chalk(d, [(cx, cy), (cx + r * 0.75 * math.cos(a), cy + r * 0.75 * math.sin(a))], col, k, 5, st)


# ======================================================================= hook + cover
def s_hook(d, t, dur):
    S.chrome(d, "", "", "The site checks your password every time you log in, yet it doesn't keep a copy of it.", t, dur)
    k = A(t, dur, 0.0, 0.14)
    login_box(d, 150, 330, k, A(t, dur, 0.1, 0.35))
    ka = A(t, dur, 0.35, 0.47)
    chalk_arrow(d, (700, 500), (1030, 500), S.DIM, ka, 6)
    server(d, 1250, 470, A(t, dur, 0.3, 0.45))
    kq = A(t, dur, 0.5, 0.62)
    sketch_box(d, (1420, 300, 1800, 420), HI, kq)
    write(d, (1610, 340), "your password?", 32, S.TXT, (kq - 0.2) / 0.8, "Bold", "mm")
    write(d, (1610, 385), "not stored here", 32, HI, (kq - 0.4) / 0.6, "Bold", "mm")
    kt = A(t, dur, 0.66, 0.78)
    tick(d, (1250, 790), 34, OK, kt)
    write(d, (1320, 790), "logged in", 40, OK, kt, "Bold", "lm")


def s_cover(d, t, dur):
    S.chrome(d, "", "Three myths, tested", "Myth 1: the site keeps your password. Myth 2: hashing is just encryption. Myth 3: a leak of hashes is harmless.", t, dur)
    myths = [("1", "The site keeps", "your password"), ("2", "Hashing is just", "encryption"), ("3", "A leak of hashes", "is harmless")]
    for i, (n, a, b) in enumerate(myths):
        kk = A(t, dur, 0.08 + i * 0.14, 0.2 + i * 0.14)
        x = 140 + i * 560
        sketch_box(d, (x, 290, x + 520, 560), S.LINE, kk)
        write(d, (x + 30, 340), f"MYTH {n}", 34, HI, kk, "Bold", "lm")
        write(d, (x + 30, 420), a, 42, S.TXT, (kk - 0.3) / 0.7, "Bold", "lm")
        write(d, (x + 30, 480), b, 42, S.TXT, (kk - 0.4) / 0.6, "Bold", "lm")
        write(d, (x + 470, 340), "?", 60, HI, (kk - 0.6) / 0.4, "Bold", "mm")
    steps = ["hash", "salt", "slow down"]
    kp = A(t, dur, 0.6, 0.72)
    for i, s_ in enumerate(steps):
        kk = clamp(kp * 3 - i)
        x = 350 + i * 450
        node(d, (x, 640, x + 320, 760), s_, HASHC if i == 0 else (SALTC if i == 1 else HI), kk)
        if i < 2: chalk_arrow(d, (x + 330, 700), (x + 440, 700), S.DIM, kk, 4)
    write(d, (W // 2, 800), "the three tricks behind it", 30, S.DIM, kp, "Regular", "mm")


# ======================================================================= chapter 1: the problem
def s_plain(d, t, dur):
    S.chrome(d, "STEP 1 · THE PROBLEM", "The obvious way: just keep it", "Store passwords as they are, and one stolen copy of the database gives away every single one.", t, dur)
    k = A(t, dur, 0.02, 0.2)
    table(d, 140, 300, [("asha", "sunshine"), ("ben", "dragon"), ("chen", "qwerty123"), ("dev", "k9#Fv2!")], k,
          head=("user", "password"), widths=(220, 380), mono2=False, col2=BAD)
    write(d, (440, 640), "plain text: readable", 30, BAD, A(t, dur, 0.2, 0.3), "Bold", "mm")
    kc = A(t, dur, 0.35, 0.5)
    chalk_arrow(d, (780, 450), (1060, 450), BAD, kc, 6)
    write(d, (920, 410), "stolen copy", 30, BAD, kc, "Bold", "mm")
    kt = A(t, dur, 0.45, 0.6)
    sketch_box(d, (1080, 300, 1780, 620), BAD, kt, fill=DARK)
    write(d, (1430, 350), "the attacker's laptop", 32, BAD, kt, "Bold", "mm")
    for i, s_ in enumerate(("asha : sunshine", "ben : dragon", "chen : qwerty123", "dev : k9#Fv2!")):
        write(d, (1140, 420 + i * 48), s_, 28, S.TXT, clamp(kt * 5 - 1 - i), "Bold", "lm", mono=True)
    kr = A(t, dur, 0.68, 0.8)
    sketch_box(d, (1080, 680, 1780, 830), HI, kr)
    write(d, (1430, 730), "and people reuse passwords...", 30, S.TXT, kr, "Bold", "mm")
    write(d, (1430, 785), "email, bank, shopping too", 30, HI, (kr - 0.3) / 0.7, "Bold", "mm")


def s_m1_claim(d, t, dur):
    S.chrome(d, "STEP 1 · MYTH 1", "\"To check it, it must keep it\"", "It sounds logical: to know you typed the right password, the site must have the right one to compare with.", t, dur)
    myth_card(d, (140, 280, 980, 460), 1, "The site keeps your password", A(t, dur, 0.04, 0.2))
    k = A(t, dur, 0.25, 0.4)
    sketch_box(d, (200, 560, 700, 700), S.LINE, k)
    write(d, (450, 630), "what you type", 36, S.TXT, (k - 0.3) / 0.7, "Bold", "mm")
    sketch_box(d, (1100, 560, 1600, 700), S.LINE, A(t, dur, 0.35, 0.5))
    write(d, (1350, 630), "what's stored", 36, S.TXT, A(t, dur, 0.4, 0.55), "Bold", "mm")
    km = A(t, dur, 0.55, 0.66)
    write(d, (900, 630), "= ?", 70, HI, km, "Bold", "mm")
    write(d, (W // 2, 800), "but what if the stored thing isn't the password at all?", 34, HI, A(t, dur, 0.72, 0.85), "Bold", "mm")


# ======================================================================= chapter 2: hashing
def s_blender(d, t, dur):
    S.chrome(d, "STEP 2 · HASHING", "A one-way blender", "A hash function mixes any input into a fixed-size fingerprint. Easy one way, no practical way back.", t, dur)
    k = A(t, dur, 0.02, 0.15)
    blender(d, W // 2, 560, k, t, spin=A(t, dur, 0.3, 0.32))
    ki = A(t, dur, 0.15, 0.3)
    write(d, (330, 520), "sunshine", 56, S.TXT, ki, "Bold", "mm")
    write(d, (330, 590), "any length in", 28, S.DIM, ki, "Regular", "mm")
    chalk_arrow(d, (480, 540), (790, 540), S.TXT, A(t, dur, 0.25, 0.36), 6)
    ko = A(t, dur, 0.45, 0.6)
    chalk_arrow(d, (1130, 540), (1310, 540), HASHC, ko, 6)
    write(d, (1560, 520), sha("sunshine", 10), 36, HASHC, ko, "Bold", "mm", mono=True)
    write(d, (1560, 590), "fixed size out", 28, S.DIM, ko, "Regular", "mm")
    kb = A(t, dur, 0.68, 0.8)
    chalk_arrow(d, (1350, 690), (1130, 690), BAD, kb, 5)
    cross(d, (1240, 740), 22, BAD, kb)
    write(d, (1560, 690), "no way back", 34, BAD, kb, "Bold", "mm")
    S.pill(d, (330, 770), "like fruit into a smoothie", 26, S.DIM, A(t, dur, 0.8, 0.9))


def s_sha(d, t, dur):
    S.chrome(d, "STEP 2 · HASHING", "Change one letter...", "SHA-256 gives 64 hex characters. Change one capital letter and the whole fingerprint changes.", t, dur)
    a, b = sha("sunshine"), sha("Sunshine")
    for i, (word, h, col) in enumerate((("sunshine", a, HASHC), ("Sunshine", b, HI))):
        kk = A(t, dur, 0.06 + i * 0.3, 0.3 + i * 0.3)
        y = 330 + i * 240
        write(d, (140, y), word, 48, S.TXT, kk, "Bold", "lm")
        if i == 1: chalk(d, [(140, y + 34), (172, y + 34)], HI, kk, 5)
        chalk_arrow(d, (420, y), (500, y), S.DIM, kk, 4)
        write(d, (520, y - 30), h[:32], 38, col, (kk - 0.2) / 0.8, "Bold", "lm", mono=True)
        write(d, (520, y + 30), h[32:], 38, col, (kk - 0.4) / 0.6, "Bold", "lm", mono=True)
    kp = A(t, dur, 0.7, 0.8)
    S.pill(d, (700, 800), "real SHA-256 output", 26, S.DIM, kp)
    S.pill(d, (1300, 800), "64 hex characters = 256 bits", 26, HASHC, A(t, dur, 0.78, 0.88))


def s_props(d, t, dur):
    S.chrome(d, "STEP 2 · HASHING", "Four promises", "Same input, same hash, every time. Fixed size. Can't be run backwards. And two inputs with one hash is impractical to find.", t, dur)
    items = [("same in, same out", "every time, on any computer", OK),
             ("fixed size", "a word or a whole book: 64 hex", HASHC),
             ("one-way", "no practical way back", HI),
             ("no two alike", "finding two with one hash: impractical", SALTC)]
    for i, (a, b, col) in enumerate(items):
        kk = A(t, dur, 0.05 + i * 0.16, 0.18 + i * 0.16)
        x, y = 140 + (i % 2) * 830, 290 + (i // 2) * 290
        sketch_box(d, (x, y, x + 800, y + 240), col, kk)
        write(d, (x + 40, y + 70), f"{i + 1}. {a}", 42, col, (kk - 0.2) / 0.8, "Bold", "lm")
        write(d, (x + 40, y + 150), b, 32, S.TXT, (kk - 0.4) / 0.6, "Regular", "lm")


def s_login(d, t, dur):
    S.chrome(d, "STEP 2 · HASHING", "How the check really works", "Sign up: store only the hash. Log in: hash what you typed, and compare the two hashes.", t, dur)
    k1 = A(t, dur, 0.04, 0.3)
    write(d, (140, 300), "SIGN UP", 36, HI, k1, "Bold", "lm")
    write(d, (140, 370), "sunshine", 38, S.TXT, k1, "Bold", "lm")
    chalk_arrow(d, (340, 370), (470, 370), S.DIM, k1, 4)
    node(d, (480, 330, 680, 410), "hash", HASHC, k1)
    chalk_arrow(d, (690, 370), (820, 370), S.DIM, k1, 4)
    write(d, (830, 370), sha("sunshine", 10), 32, HASHC, k1, "Bold", "lm", mono=True)
    chalk_arrow(d, (1100, 370), (1230, 370), S.DIM, k1, 4)
    table(d, 1240, 300, [("asha", sha("sunshine", 10))], A(t, dur, 0.2, 0.35), widths=(150, 380), size=26, rh=60)
    k2 = A(t, dur, 0.4, 0.62)
    write(d, (140, 540), "LOG IN", 36, HI, k2, "Bold", "lm")
    write(d, (140, 610), "sunshine", 38, S.TXT, k2, "Bold", "lm")
    chalk_arrow(d, (340, 610), (470, 610), S.DIM, k2, 4)
    node(d, (480, 570, 680, 650), "hash", HASHC, k2)
    chalk_arrow(d, (690, 610), (820, 610), S.DIM, k2, 4)
    write(d, (830, 610), sha("sunshine", 10), 32, HASHC, k2, "Bold", "lm", mono=True)
    kc = A(t, dur, 0.62, 0.74)
    chalk(d, [(1430, 430), (1430, 590), (1110, 610)], HI, kc, 4)
    write(d, (1460, 520), "same?", 34, HI, kc, "Bold", "lm")
    kt = A(t, dur, 0.74, 0.86)
    sketch_box(d, (700, 720, 1220, 840), OK, kt)
    tick(d, (770, 780), 24, OK, kt)
    write(d, (820, 780), "match: you're in", 38, OK, (kt - 0.3) / 0.7, "Bold", "lm")


def s_m1_verdict(d, t, dur):
    S.chrome(d, "STEP 2 · MYTH 1", "Does the site keep your password?", "Well-run sites keep only the hash. Your password passes through briefly when you log in, then is thrown away.", t, dur)
    verdict(d, (W // 2, 330), "FALSE*", OK, A(t, dur, 0.04, 0.16), 100)
    write(d, (W // 2, 430), "*on well-run sites", 32, S.DIM, A(t, dur, 0.14, 0.22), "Regular", "mm")
    k = A(t, dur, 0.3, 0.45)
    login_box(d, 160, 490, k, 1.0, w=440)
    chalk_arrow(d, (620, 650), (820, 650), S.DIM, A(t, dur, 0.4, 0.5), 5)
    write(d, (720, 610), "HTTPS", 26, S.DIM, A(t, dur, 0.4, 0.5), "Bold", "mm")
    kb = A(t, dur, 0.48, 0.62)
    sketch_box(d, (840, 500, 1760, 820), S.LINE, kb)
    write(d, (880, 550), "on the server, in a moment:", 30, S.DIM, kb, "Bold", "lm")
    steps = [("1", "receive the password", S.TXT), ("2", "hash it, compare", HASHC), ("3", "forget it, never save it", OK)]
    for i, (n, s_, col) in enumerate(steps):
        kk = A(t, dur, 0.58 + i * 0.09, 0.66 + i * 0.09)
        write(d, (900, 620 + i * 62), f"{n}  {s_}", 34, col, kk, "Bold", "lm")


# ======================================================================= chapter 3: myth 2
def s_m2_claim(d, t, dur):
    S.chrome(d, "STEP 3 · MYTH 2", "\"Hashing is just encryption\"", "Both turn readable text into gibberish, so people often mix them up. But they do very different jobs.", t, dur)
    myth_card(d, (140, 280, 980, 460), 2, "Hashing is just encryption", A(t, dur, 0.04, 0.2))
    k = A(t, dur, 0.3, 0.45)
    write(d, (300, 620), "sunshine", 46, S.TXT, k, "Bold", "mm")
    chalk_arrow(d, (460, 600), (700, 540), S.DIM, k, 4)
    chalk_arrow(d, (460, 640), (700, 720), S.DIM, k, 4)
    ke = A(t, dur, 0.4, 0.55)
    write(d, (720, 540), "encrypted:  Qm9iX2xp...", 34, HI, ke, "Bold", "lm", mono=True)
    write(d, (720, 720), "hashed:  " + sha("sunshine", 12), 34, HASHC, A(t, dur, 0.5, 0.65), "Bold", "lm", mono=True)
    S.pill(d, (1640, 540), "example", 22, S.DIM, ke)
    write(d, (1250, 830), "both look like gibberish... same thing?", 34, HI, A(t, dur, 0.72, 0.84), "Bold", "mm")


def s_encrypt(d, t, dur):
    S.chrome(d, "STEP 3 · MYTH 2", "Encryption: a locked box", "Encryption is built to be undone. Anyone with the key gets the original back, which is exactly the point.", t, dur)
    k = A(t, dur, 0.04, 0.18)
    write(d, (260, 520), "sunshine", 46, S.TXT, k, "Bold", "mm")
    chalk_arrow(d, (400, 520), (560, 520), S.DIM, A(t, dur, 0.12, 0.22), 5)
    op = A(t, dur, 0.55, 0.7)
    boxlock(d, 790, 560, 1.3, HI, A(t, dur, 0.15, 0.3), open_=op)
    key(d, 790, 760, 1.2, HI, A(t, dur, 0.3, 0.42))
    write(d, (790, 830), "the key", 30, HI, A(t, dur, 0.3, 0.42), "Bold", "mm")
    chalk_arrow(d, (1020, 520), (1180, 520), S.DIM, op, 5)
    write(d, (1340, 520), "sunshine", 46, OK, op, "Bold", "mm")
    write(d, (1340, 580), "back again", 30, OK, op, "Regular", "mm")
    kw = A(t, dur, 0.75, 0.86)
    sketch_box(d, (1180, 680, 1780, 830), BAD, kw)
    write(d, (1480, 730), "steal the key, read", 32, S.TXT, kw, "Bold", "mm")
    write(d, (1480, 785), "every password at once", 32, BAD, (kw - 0.3) / 0.7, "Bold", "mm")


def s_hash_vs(d, t, dur):
    S.chrome(d, "STEP 3 · MYTH 2", "Hashing: no key at all", "There's no key and no \"unhash\" button. A whole book still gives just 64 hex characters, so detail is thrown away.", t, dur)
    k = A(t, dur, 0.04, 0.18)
    sketch_box(d, (140, 290, 900, 840), HI, k)
    write(d, (520, 340), "encryption", 40, HI, k, "Bold", "mm")
    rows_e = ["two-way: lock and unlock", "needs a secret key", "for messages and files", "output grows with input"]
    for i, s_ in enumerate(rows_e):
        write(d, (190, 430 + i * 95), "· " + s_, 34, S.TXT, A(t, dur, 0.1 + i * 0.06, 0.18 + i * 0.06), "Regular", "lm")
    k2 = A(t, dur, 0.4, 0.52)
    sketch_box(d, (1020, 290, 1780, 840), HASHC, k2)
    write(d, (1400, 340), "hashing", 40, HASHC, k2, "Bold", "mm")
    rows_h = ["one-way only", "no key", "for checking, not reading", "always the same size"]
    for i, s_ in enumerate(rows_h):
        write(d, (1070, 430 + i * 95), "· " + s_, 34, S.TXT, A(t, dur, 0.48 + i * 0.07, 0.56 + i * 0.07), "Regular", "lm")
    write(d, (960, 560), "vs", 44, S.DIM, A(t, dur, 0.38, 0.45), "Bold", "mm")


def s_m2_verdict(d, t, dur):
    S.chrome(d, "STEP 3 · MYTH 2", "Is hashing just encryption?", "A handy clue: if a site can email you your old password, it can read it. Good sites send a reset link instead.", t, dur)
    verdict(d, (W // 2, 330), "FALSE", BAD, A(t, dur, 0.04, 0.16), 100)
    k = A(t, dur, 0.3, 0.45)
    sketch_box(d, (160, 470, 900, 840), BAD, k)
    write(d, (530, 520), "\"Forgot password?\"", 36, S.TXT, k, "Bold", "mm")
    write(d, (530, 600), "Your password is:", 32, S.DIM, (k - 0.2) / 0.8, "Regular", "mm")
    write(d, (530, 660), "sunshine", 44, BAD, (k - 0.3) / 0.7, "Bold", "mm")
    write(d, (530, 760), "warning sign", 34, BAD, A(t, dur, 0.45, 0.55), "Bold", "mm")
    cross(d, (830, 520), 20, BAD, A(t, dur, 0.45, 0.55))
    k2 = A(t, dur, 0.58, 0.72)
    sketch_box(d, (1020, 470, 1760, 840), OK, k2)
    write(d, (1390, 520), "\"Forgot password?\"", 36, S.TXT, k2, "Bold", "mm")
    write(d, (1390, 600), "Here's a link to", 32, S.DIM, (k2 - 0.2) / 0.8, "Regular", "mm")
    write(d, (1390, 660), "set a new one", 44, OK, (k2 - 0.3) / 0.7, "Bold", "mm")
    write(d, (1390, 760), "the good sign", 34, OK, A(t, dur, 0.72, 0.82), "Bold", "mm")
    tick(d, (1690, 520), 20, OK, A(t, dur, 0.72, 0.82))


# ======================================================================= chapter 4: myth 3
def s_m3_claim(d, t, dur):
    S.chrome(d, "STEP 4 · MYTH 3", "\"Hashed, so a leak is harmless\"", "If a hash can't be run backwards, a stolen list of hashes should be useless. Right?", t, dur)
    myth_card(d, (140, 280, 1060, 460), 3, "A leak of hashes is harmless", A(t, dur, 0.04, 0.2))
    k = A(t, dur, 0.3, 0.5)
    table(d, 300, 540, [("asha", sha("sunshine", 16)), ("ben", sha("dragon", 16))], k, widths=(180, 500), col2=HASHC, size=28, rh=62)
    kc = A(t, dur, 0.5, 0.62)
    chalk_arrow(d, (1000, 630), (1200, 630), BAD, kc, 6)
    write(d, (1100, 590), "stolen", 30, BAD, kc, "Bold", "mm")
    write(d, (1460, 630), "now what?", 52, HI, A(t, dur, 0.62, 0.74), "Bold", "mm")


def s_guess(d, t, dur):
    S.chrome(d, "STEP 4 · MYTH 3", "Don't reverse it. Guess it.", "Attackers hash likely passwords themselves and look for a match. Same input always gives the same hash.", t, dur)
    k = A(t, dur, 0.02, 0.15)
    sketch_box(d, (130, 290, 520, 840), S.LINE, k)
    write(d, (325, 330), "guess list", 34, HI, k, "Bold", "mm")
    guesses = ["123456", "password", "qwerty", "dragon", "letmein", "sunshine"]
    u = A(t, dur, 0.15, 0.75)
    cur = min(len(guesses) - 1, int(u * len(guesses)))
    for i, g in enumerate(guesses):
        col = HI if i == cur and u < 0.999 else (OK if g in ("dragon", "sunshine") and i <= cur else S.TXT)
        write(d, (180, 400 + i * 70), g, 34, col, clamp(k * 2 - 0.5), "Bold", "lm", mono=True)
    g = guesses[cur]
    ka = A(t, dur, 0.15, 0.25)
    chalk_arrow(d, (540, 560), (640, 560), S.DIM, ka, 5)
    node(d, (650, 520, 830, 600), "hash", HASHC, ka)
    chalk_arrow(d, (840, 560), (940, 560), S.DIM, ka, 5)
    write(d, (960, 560), sha(g, 12), 32, HASHC, ka, "Bold", "lm", mono=True)
    table(d, 1000, 680, [("asha", sha("sunshine", 12)), ("ben", sha("dragon", 12))], A(t, dur, 0.1, 0.25),
          widths=(150, 420), col2=HASHC, size=26, rh=58)
    write(d, (1285, 645), "stolen hashes", 28, BAD, ka, "Bold", "mm")
    if g in ("dragon", "sunshine"):
        kk = 1.0
        write(d, (1285, 400), f"match: {'ben' if g == 'dragon' else 'asha'} = {g}", 36, BAD, kk, "Bold", "mm")
    found = [x for x in guesses[:cur + 1] if x in ("dragon", "sunshine")]
    write(d, (1285, 470), f"cracked: {len(found)} of 2", 30, S.DIM, ka, "Regular", "mm")


def s_table(d, t, dur):
    S.chrome(d, "STEP 4 · MYTH 3", "Do the work once, look up forever", "Hash a giant list of common passwords once, keep the results, and every stolen hash becomes a quick lookup.", t, dur)
    k = A(t, dur, 0.04, 0.3)
    rows = [(sha(p, 12), p) for p in ("123456", "dragon", "password", "qwerty123", "sunshine")]
    table(d, 140, 300, rows, k, head=("hash", "password"), widths=(400, 280), mono2=False, size=28, rh=62, col2=HI)
    write(d, (480, 720), "a lookup table, made in advance", 30, S.DIM, A(t, dur, 0.3, 0.4), "Regular", "mm")
    kq = A(t, dur, 0.42, 0.55)
    write(d, (1350, 340), "stolen hash:", 32, S.DIM, kq, "Bold", "mm")
    write(d, (1350, 400), sha("sunshine", 12), 38, HASHC, kq, "Bold", "mm", mono=True)
    chalk_arrow(d, (1130, 430), (840, 610), HI, A(t, dur, 0.55, 0.66), 4)
    write(d, (1350, 500), "= sunshine, instantly", 38, BAD, A(t, dur, 0.64, 0.74), "Bold", "mm")
    S.pill(d, (1350, 620), "rainbow tables: a compact version", 24, S.DIM, A(t, dur, 0.74, 0.82))
    S.pill(d, (1350, 700), "huge lists of real leaked passwords exist", 24, BAD, A(t, dur, 0.8, 0.88))


def s_twins(d, t, dur):
    S.chrome(d, "STEP 4 · MYTH 3", "Twins give it away", "Without anything extra, two people with the same password get the same hash. Crack one, and you've cracked them all.", t, dur)
    k = A(t, dur, 0.04, 0.3)
    rows = [("asha", sha("sunshine", 16)), ("ben", sha("dragon", 16)), ("eli", sha("sunshine", 16)), ("fay", sha("sunshine", 16))]
    table(d, 200, 300, rows, k, widths=(180, 520), col2=HASHC, size=30, rh=70)
    kh = A(t, dur, 0.35, 0.5)
    for i in (0, 2, 3):
        y = 300 + 70 * (i + 1.5)
        chalk(d, [(370, y + 26), (880, y + 26)], HI, kh, 4)
    kb = A(t, dur, 0.5, 0.65)
    sketch_box(d, (1050, 340, 1760, 620), HI, kb)
    write(d, (1405, 400), "3 identical hashes:", 36, S.TXT, kb, "Bold", "mm")
    write(d, (1405, 465), "probably a common", 34, HI, (kb - 0.2) / 0.8, "Bold", "mm")
    write(d, (1405, 520), "password", 34, HI, (kb - 0.3) / 0.7, "Bold", "mm")
    write(d, (1405, 720), "one guess unlocks all three", 36, BAD, A(t, dur, 0.7, 0.82), "Bold", "mm")


# ======================================================================= chapter 5: salt
def s_salt(d, t, dur):
    S.chrome(d, "STEP 5 · ADD SALT", "A pinch of salt", "Each user gets a random salt. The site hashes salt + password, and stores the salt right next to the hash.", t, dur)
    k = A(t, dur, 0.04, 0.18)
    write(d, (220, 400), "x7Qp2m", 46, SALTC, k, "Bold", "mm", mono=True)
    write(d, (220, 460), "random salt", 28, SALTC, k, "Regular", "mm")
    write(d, (500, 400), "+", 56, S.DIM, k, "Bold", "mm")
    write(d, (760, 400), "sunshine", 46, S.TXT, A(t, dur, 0.1, 0.22), "Bold", "mm")
    write(d, (760, 460), "password", 28, S.DIM, A(t, dur, 0.1, 0.22), "Regular", "mm")
    ka = A(t, dur, 0.25, 0.38)
    chalk_arrow(d, (960, 410), (1080, 410), S.DIM, ka, 5)
    node(d, (1090, 370, 1270, 450), "hash", HASHC, ka)
    chalk_arrow(d, (1280, 410), (1400, 410), S.DIM, ka, 5)
    write(d, (1420, 410), sha("x7Qp2msunshine", 12), 32, HASHC, ka, "Bold", "lm", mono=True)
    kt = A(t, dur, 0.45, 0.65)
    w0, w1, w2 = 170, 230, 480
    x, y, rh = 300, 570, 66
    sketch_box(d, (x, y, x + w0 + w1 + w2, y + rh * 2), S.LINE, kt, 10, 4)
    chalk(d, [(x + w0, y), (x + w0, y + rh * 2)], S.LINE, kt, 3)
    chalk(d, [(x + w0 + w1, y), (x + w0 + w1, y + rh * 2)], S.LINE, kt, 3)
    chalk(d, [(x, y + rh), (x + w0 + w1 + w2, y + rh)], mix(S.BG, S.LINE, 0.55), kt, 2)
    write(d, (x + 20, y + rh / 2), "user", 28, HI, kt, "Bold", "lm")
    write(d, (x + w0 + 20, y + rh / 2), "salt", 28, SALTC, kt, "Bold", "lm")
    write(d, (x + w0 + w1 + 20, y + rh / 2), "hash", 28, HASHC, kt, "Bold", "lm")
    kr = A(t, dur, 0.6, 0.7)
    write(d, (x + 20, y + rh * 1.5), "asha", 28, S.TXT, kr, "Regular", "lm")
    write(d, (x + w0 + 20, y + rh * 1.5), "x7Qp2m", 26, SALTC, kr, "Bold", "lm", mono=True)
    write(d, (x + w0 + w1 + 20, y + rh * 1.5), sha("x7Qp2msunshine", 16), 26, HASHC, kr, "Bold", "lm", mono=True)
    S.pill(d, (1530, 640), "the salt isn't secret", 28, SALTC, A(t, dur, 0.74, 0.84))
    S.pill(d, (1530, 740), "illustration: SHA-256", 22, S.DIM, A(t, dur, 0.8, 0.88))


def s_salt_effect(d, t, dur):
    S.chrome(d, "STEP 5 · ADD SALT", "Same password, different hashes", "With different salts, matching passwords no longer match, and tables made in advance become useless.", t, dur)
    k = A(t, dur, 0.04, 0.3)
    rows = [("asha", "x7Qp2m", sha("x7Qp2msunshine", 14)), ("eli", "Lr8vT1", sha("Lr8vT1sunshine", 14))]
    for i, (u, s_, h) in enumerate(rows):
        kk = clamp(k * 2 - i)
        y = 330 + i * 130
        write(d, (160, y), u, 36, S.TXT, kk, "Bold", "lm")
        write(d, (300, y), s_, 34, SALTC, kk, "Bold", "lm", mono=True)
        write(d, (470, y), "+ sunshine", 34, S.DIM, kk, "Bold", "lm")
        chalk_arrow(d, (720, y), (820, y), S.DIM, kk, 4)
        write(d, (840, y), h, 34, HASHC, kk, "Bold", "lm", mono=True)
    write(d, (1530, 395), "≠", 80, OK, A(t, dur, 0.32, 0.42), "Bold", "mm")
    items = [("twins hidden", "no more matching rows", OK), ("lookup tables useless", "they'd need one per salt", OK),
             ("one user at a time", "every guess, redone per user", HI)]
    for i, (a, b, col) in enumerate(items):
        kk = A(t, dur, 0.45 + i * 0.13, 0.55 + i * 0.13)
        x = 140 + i * 560
        sketch_box(d, (x, 620, x + 520, 830), col, kk)
        write(d, (x + 260, 690), a, 36, col, (kk - 0.2) / 0.8, "Bold", "mm")
        write(d, (x + 260, 760), b, 28, S.TXT, (kk - 0.4) / 0.6, "Regular", "mm")


# ======================================================================= chapter 6: slow it down
def s_fast(d, t, dur):
    S.chrome(d, "STEP 6 · SLOW IT DOWN", "Too fast for its own good", "General hashes like SHA-256 are built for speed. A graphics card can try billions of guesses a second.", t, dur)
    k = A(t, dur, 0.04, 0.18)
    sketch_box(d, (160, 330, 760, 640), S.LINE, k)
    for i in range(4):
        S.circle(d, (290 + i * 115, 485), 44, None, S.DIM, 4, k)
        an = t * 12 + i
        chalk(d, [(290 + i * 115, 485), (290 + i * 115 + 40 * math.cos(an), 485 + 40 * math.sin(an))], S.DIM, k, 4)
    write(d, (460, 690), "a graphics card", 32, S.TXT, k, "Bold", "mm")
    ka = A(t, dur, 0.25, 0.4)
    chalk_arrow(d, (790, 485), (980, 485), S.DIM, ka, 6)
    sketch_box(d, (1000, 330, 1760, 640), BAD, ka)
    write(d, (1380, 420), "billions", 80, BAD, (ka - 0.2) / 0.8, "Bold", "mm")
    write(d, (1380, 520), "of SHA-256 guesses per second", 32, S.TXT, (ka - 0.4) / 0.6, "Bold", "mm")
    S.pill(d, (1380, 600), "rough order of magnitude", 22, S.DIM, (ka - 0.5) / 0.5)
    write(d, (W // 2, 790), "great for checking files... bad for storing passwords", 36, HI, A(t, dur, 0.6, 0.72), "Bold", "mm")


def s_slow(d, t, dur):
    S.chrome(d, "STEP 6 · SLOW IT DOWN", "Hash on purpose, slowly", "Password hashes like bcrypt, scrypt and Argon2 are deliberately slow, with a cost setting. Some also need lots of memory.", t, dur)
    k = A(t, dur, 0.04, 0.2)
    names = [("bcrypt", HASHC), ("scrypt", SALTC), ("Argon2", HI)]
    for i, (n, col) in enumerate(names):
        kk = clamp(k * 3 - i)
        node(d, (160, 300 + i * 150, 560, 410 + i * 150), n, col, kk, size=44)
    kd = A(t, dur, 0.25, 0.45)
    sketch_box(d, (700, 300, 1760, 560), S.LINE, kd)
    write(d, (740, 350), "cost setting", 36, HI, kd, "Bold", "lm")
    for i in range(12):
        kk = clamp(kd * 12 - i)
        x = 760 + i * 80
        chalk(d, [(x, 470), (x, 470 - 14 - i * 5)], HI, kk, 10)
    write(d, (1700, 510), "slower", 28, S.DIM, kd, "Regular", "rm")
    km = A(t, dur, 0.55, 0.72)
    sketch_box(d, (700, 620, 1760, 840), SALTC, km)
    for i in range(6):
        for j in range(2):
            sketch_box(d, (740 + i * 110, 660 + j * 80, 830 + i * 110, 720 + j * 80), SALTC, clamp(km * 3 - 1 - i * 0.2), 6, 3)
    write(d, (1500, 700), "memory-hard:", 32, SALTC, km, "Bold", "mm")
    write(d, (1500, 760), "graphics cards", 30, S.TXT, (km - 0.3) / 0.7, "Regular", "mm")
    write(d, (1500, 800), "lose their edge", 30, S.TXT, (km - 0.4) / 0.6, "Regular", "mm")


def s_math(d, t, dur):
    S.chrome(d, "STEP 6 · SLOW IT DOWN", "Slow for you, slower for them", "A tenth of a second is nothing when you log in. For a billion guesses, it's about three years of computer time.", t, dur)
    k1 = A(t, dur, 0.04, 0.3)
    sketch_box(d, (140, 290, 900, 840), OK, k1)
    write(d, (520, 340), "you, logging in", 40, OK, k1, "Bold", "mm")
    stopwatch(d, 520, 530, 110, A(t, dur, 0.15, 0.3) * 0.1, OK, k1)
    write(d, (520, 700), "1 guess × 0.1 s", 38, S.TXT, A(t, dur, 0.2, 0.3), "Bold", "mm", mono=True)
    write(d, (520, 770), "you won't notice", 34, OK, A(t, dur, 0.25, 0.35), "Bold", "mm")
    k2 = A(t, dur, 0.4, 0.6)
    sketch_box(d, (1020, 290, 1780, 840), BAD, k2)
    write(d, (1400, 340), "an attacker, guessing", 40, BAD, k2, "Bold", "mm")
    stopwatch(d, 1400, 530, 110, A(t, dur, 0.45, 0.85) * 6, BAD, k2)
    write(d, (1400, 700), "10⁹ guesses × 0.1 s", 38, S.TXT, A(t, dur, 0.55, 0.65), "Bold", "mm", mono=True)
    write(d, (1400, 770), "≈ 3 years, per user", 38, BAD, A(t, dur, 0.65, 0.75), "Bold", "mm")
    S.pill(d, (1500, 150), "example numbers, one processor", 24, S.DIM, A(t, dur, 0.78, 0.86))


def s_m3_verdict(d, t, dur):
    S.chrome(d, "STEP 6 · MYTH 3", "Is a leak of hashes harmless?", "Weak, common passwords still get guessed. Salt and slow hashing buy time; a long, unique password does the rest.", t, dur)
    verdict(d, (W // 2, 330), "FALSE", BAD, A(t, dur, 0.04, 0.16), 100)
    rows = [("\"sunshine\"", "on a common list: found early, even when salted and slowed", BAD, cross),
            ("long, random, unique", "not on any list: guessing could take lifetimes", OK, tick)]
    for i, (a, b, col, mark) in enumerate(rows):
        kk = A(t, dur, 0.3 + i * 0.2, 0.42 + i * 0.2)
        y = 520 + i * 150
        sketch_box(d, (160, y - 60, 1760, y + 60), col, kk)
        write(d, (200, y), a, 38, col, kk, "Bold", "lm")
        write(d, (660, y), b, 32, S.TXT, (kk - 0.3) / 0.7, "Regular", "lm")
        mark(d, (1700, y), 22, col, (kk - 0.5) / 0.5)


def s_you(d, t, dur):
    S.chrome(d, "WHAT IT MEANS FOR YOU", "Your part of the deal", "Use a long, different password for every site, let a password manager remember them, and turn on two-step login.", t, dur)
    items = [("long + unique", "a different one for every site", HI),
             ("password manager", "remembers them all for you", HASHC),
             ("two-step login", "a stolen password isn't enough", OK)]
    for i, (a, b, col) in enumerate(items):
        kk = A(t, dur, 0.05 + i * 0.2, 0.2 + i * 0.2)
        x = 140 + i * 560
        sketch_box(d, (x, 300, x + 520, 720), col, kk)
        write(d, (x + 260, 380), a, 42, col, (kk - 0.2) / 0.8, "Bold", "mm")
        write(d, (x + 260, 470), b, 28, S.TXT, (kk - 0.4) / 0.6, "Regular", "mm")
        if i == 0:
            write(d, (x + 260, 600), "violet-anchor-pebble-tundra", 26, S.DIM, (kk - 0.5) / 0.5, "Bold", "mm", mono=True)
        elif i == 1:
            lock(d, x + 260, 570, 1.2, col, (kk - 0.5) / 0.5)
        else:
            sketch_box(d, (x + 100, 560, x + 420, 650), col, (kk - 0.5) / 0.5, 12, 3)
            write(d, (x + 260, 605), "4 8 1 2 0 7", 30, col, (kk - 0.6) / 0.4, "Bold", "mm", mono=True)
    write(d, (W // 2, 800), "and if a site says it was breached: change that password", 32, HI, A(t, dur, 0.75, 0.86), "Bold", "mm")


# ======================================================================= recap + end
def s_recap(d, t, dur):
    S.chrome(d, "RECAP", "How a site checks a password it doesn't keep", "Store a hash, not the password. Salt each one. Make the hash slow. And pick a long, unique password.", t, dur)
    rows = [("1", "plain text: one leak exposes all"), ("2", "store a one-way hash instead"),
            ("3", "hashing isn't encryption: no key"), ("4", "attackers guess common passwords"),
            ("5", "a random salt per user"), ("6", "a deliberately slow hash")]
    verd = [None, "FALSE*", "FALSE", "FALSE", None, None]
    for i, (n, s_) in enumerate(rows):
        kk = A(t, dur, 0.05 + i * 0.12, 0.15 + i * 0.12)
        col, row = i % 2, i // 2
        x, y = 140 + col * 830, 280 + row * 175
        sketch_box(d, (x, y, x + 800, y + 145), HI if verd[i] else S.LINE, kk)
        write(d, (x + 40, y + 60), n, 56, HI, kk, "Bold", "lm")
        write(d, (x + 100, y + 60), s_, 32, S.TXT, (kk - 0.3) / 0.7, "Bold", "lm")
        if verd[i]: write(d, (x + 100, y + 112), f"myth {i}: " + verd[i], 26, HI, (kk - 0.5) / 0.5, "Bold", "lm")


def s_end(d, t, dur):
    k = A(t, dur, 0.02, 0.14)
    write(d, (W // 2, 270), "NEXT EPISODE", 40, S.ACCENT, k, "Bold", "mm")
    write(d, (W // 2, 390), "How does a speaker turn", 88, S.TXT, A(t, dur, 0.08, 0.3), "Bold", "mm")
    write(d, (W // 2, 490), "electricity into sound?", 88, S.TXT, A(t, dur, 0.18, 0.4), "Bold", "mm")
    ke = A(t, dur, 0.4, 0.55)
    cone = [(860, 620), (1000, 660), (1000, 780), (860, 820)]
    chalk(d, cone + [cone[0]], S.ACCENT, ke, 5)
    sketch_box(d, (820, 680, 860, 760), S.ACCENT, ke, 6, 4)
    for i in range(3):
        r = 60 + i * 45
        chalk(d, [(1020 + r * math.cos(a), 720 + r * math.sin(a)) for a in [(-0.6 + j * 0.06) for j in range(21)]], S.ACCENT, clamp(ke * 3 - i), 4)
    write(d, (W // 2, 900), "Subscribe so you don't miss it", 40, S.DIM, A(t, dur, 0.6, 0.75), "Regular", "mm")


# ======================================================================= scenes + narration
SCENES = [
    ("01_hook", s_hook, 14), ("02_cover", s_cover, 14),
    ("03_plain", s_plain, 16), ("04_m1_claim", s_m1_claim, 14),
    ("05_blender", s_blender, 16), ("06_sha", s_sha, 16), ("07_props", s_props, 16), ("08_login", s_login, 16),
    ("09_m1_verdict", s_m1_verdict, 16),
    ("10_m2_claim", s_m2_claim, 14), ("11_encrypt", s_encrypt, 16), ("12_hash_vs", s_hash_vs, 16), ("13_m2_verdict", s_m2_verdict, 16),
    ("14_m3_claim", s_m3_claim, 12), ("15_guess", s_guess, 16), ("16_table", s_table, 16), ("17_twins", s_twins, 16),
    ("18_salt", s_salt, 16), ("19_salt_effect", s_salt_effect, 16),
    ("20_fast", s_fast, 16), ("21_slow", s_slow, 16), ("22_math", s_math, 16), ("23_m3_verdict", s_m3_verdict, 16),
    ("24_you", s_you, 16), ("25_recap", s_recap, 16), ("26_end", s_end, 8),
]

NARRATION = {
 "01_hook": "Every time you log in, a website checks that your password is right. And yet a well-run website doesn't keep a copy of your password at all. So how can it check something it doesn't have? Let's find out.",
 "02_cover": "Let's test three common beliefs. Myth one: the site keeps your password. Myth two: hashing is just a fancy word for encryption. Myth three: if the passwords were hashed, a leak is harmless. On the way, we'll meet the three tricks that make it work: hashing, salting, and slowing things down.",
 "03_plain": "Step one: the problem. The obvious way to check a password is to store it, exactly as typed, and compare. But databases do get stolen. With plain text, one stolen copy gives away every password at once. And because many people reuse passwords, the damage spreads to their email, their bank, and their shopping accounts too.",
 "04_m1_claim": "Which brings us to myth one. Surely, to check that you typed the right password, the site has to keep the right one, to compare with? It sounds logical. But what if the thing it stores isn't your password at all?",
 "05_blender": "Step two: hashing. A hash function is like a one-way blender. Put in anything, a short word or a whole book, and it mixes it into a fixed-size jumble of characters, called a hash. Making a hash is quick. But there's no practical way to turn the hash back into the input. Just as you can't unblend a smoothie back into fruit.",
 "06_sha": "Here's a real one, called S H A two five six. The word sunshine, in lower case, gives these sixty-four hexadecimal characters. That's two hundred and fifty-six bits. Now change just the first letter to a capital S. The result is completely different. There's no partial match, and no clue that the two inputs were nearly the same.",
 "07_props": "So a good hash function makes four promises. The same input always gives the same hash, on any computer. The output is always the same size. You can't practically run it backwards. And finding two different inputs with the same hash is impractical. Those four promises are all a website needs.",
 "08_login": "Here's how it works. When you sign up, the site hashes your password, and stores only the hash. When you log in, it hashes whatever you just typed, in exactly the same way, and compares the two hashes. If they match, you typed the right password. The site never needed to keep the password itself.",
 "09_m1_verdict": "So, the verdict on myth one: false, on well-run sites. To be precise, your password does reach the server when you log in, protected on the way by H T T P S. The server hashes it, compares, and then forgets it. What it keeps is the hash.",
 "10_m2_claim": "Step three: myth two. Hashing is just encryption. It's an easy mix-up. Both take readable text, and turn it into something that looks like gibberish. But they're built for completely different jobs.",
 "11_encrypt": "Encryption is like a locked box. You lock the message in with a key, and anyone who has the key can unlock it, and get the original back. That's the whole point. It's how your messages and files stay private. But if a site encrypted its passwords, anyone who stole the key could read every one of them.",
 "12_hash_vs": "Hashing has no key at all. There's no unhash button. And it throws information away: a whole book and a single word both come out as sixty-four hex characters, so the hash can't hold everything that went in. It's made for checking things, not for reading them back.",
 "13_m2_verdict": "Verdict: false. And here's a handy clue. If you click forgot password, and a site emails you your old password, it's storing it in a form it can read. That's a warning sign. A well-run site sends you a link to set a new one instead, because it genuinely can't tell you the old one.",
 "14_m3_claim": "Step four: myth three. If hashes can't be run backwards, then a stolen list of hashes should be useless. Attackers just get a pile of gibberish. Right? Well, not quite.",
 "15_guess": "Attackers don't reverse the hash. They guess. They take a list of likely passwords, hash each one the same way the site did, and look for a match. Remember the first promise: the same input always gives the same hash. So when they try dragon, and sunshine, those hashes match the stolen ones. Two accounts, cracked.",
 "16_table": "It gets worse. An attacker can hash a giant list of common passwords once, in advance, and save the results in a table. After that, cracking a stolen hash is just a quick lookup. Rainbow tables are a clever, compact version of this idea. And huge lists of real passwords from earlier leaks are easy to find.",
 "17_twins": "There's another leak, too. With plain hashing, two people with the same password get exactly the same hash. Here, three accounts share one hash. That's a strong hint it's a common password. And one correct guess unlocks all three accounts at once.",
 "18_salt": "Step five: add salt. When you sign up, the site makes a random string just for you, called a salt. It hashes the salt and your password together, and stores the salt right next to the hash. The salt isn't a secret. Its job is simply to make every user's hash different.",
 "19_salt_effect": "Now, two people who both chose sunshine get completely different hashes, because their salts are different. Matching rows disappear. Tables made in advance become useless, because they'd need a separate table for every possible salt. And the attacker has to redo every guess for each user, one at a time.",
 "20_fast": "Step six: slow it down. General-purpose hashes, like S H A two five six, are designed to be fast. That's great for checking files. But it helps attackers too. A single graphics card can try billions of these hashes every second. Even with salt, a common password falls quickly.",
 "21_slow": "So passwords should use special hash functions, like bcrypt, scrypt, or Argon2, which are deliberately slow. Each has a cost setting that sites can turn up as computers get faster. Scrypt and Argon2 can also be made to need lots of memory, which takes away much of a graphics card's advantage.",
 "22_math": "Here's why slow is fine. Suppose, as an example, each check takes a tenth of a second. When you log in, you'll never notice. But an attacker making a billion guesses at that rate, on one processor, needs about a hundred million seconds. That's roughly three years. For one user.",
 "23_m3_verdict": "So, the verdict on myth three: false. A leak of hashes is never harmless. A weak, common password like sunshine is near the top of every guess list, so it can still be found, even when salted and slowed down. But a long, random, unique password isn't on any list, and guessing it could take lifetimes.",
 "24_you": "So here's your part of the deal. Use a long password that's different for every site. Let a password manager remember them for you. And turn on two-step login, so a stolen password alone isn't enough. If a site tells you it was breached, change that password straight away.",
 "25_recap": "Right, let's recap. Plain text means one leak exposes everyone. So sites store a one-way hash, and compare hashes at login. Hashing isn't encryption: there's no key to steal. Attackers guess instead, so each user gets a random salt, and the hash is made deliberately slow. Your job: a long, unique password.",
 "26_end": "Next episode: how does a speaker turn electricity into sound? Thanks for watching, and subscribe, so you don't miss it.",
}
OUTPUT = "password_hashing_ep35_narrated.mp4"


def render(name, fn, dur): S.render_to("ep35", name, fn, dur)


if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(S.preview("ep35", SCENES))
