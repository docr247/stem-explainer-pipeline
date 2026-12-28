"""Tech 101, episode 57: How does the padlock in your browser keep you safe?
(HTTPS, public-key signatures, certificates, and agreeing a secret key with a stranger).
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
YOU = S.BLUE             # your browser / laptop
SITE = S.ACCENT          # the website's server
SECRET = S.GOOD          # the shared secret key
SPY = (176, 96, 64)      # an eavesdropper on the path
CERTC = S.EXTRA          # certificates, authorities, signatures
MYTH = S.BAD
DARK = (58, 58, 76)
GREY = (150, 152, 166)
PAINT_Y, PAINT_R, PAINT_B = (238, 196, 52), (214, 64, 56), (52, 104, 206)
PAINT_O, PAINT_G, PAINT_BR = (236, 136, 44), (84, 160, 84), (128, 88, 58)

# ---------------- timing helpers ----------------
BASE = 12.0
def tl(t, dur): return t * BASE / max(dur, 1e-6)
def kin(T, a, d=0.45): return prog(T, a, a + d)
def drop(T, a, dist=60): return (1 - pop(T, a, a + 0.6)) * dist
def popk(T, a, d=0.55): return pop(T, a, a + d)
def step_title(n, name): return f"STEP {n} · {name}"

# ---------------- toy key exchange (all computed here) ----------------
P, G = 23, 5          # public numbers
A_SEC, B_SEC = 3, 7   # your secret, the site's secret
A_PUB, B_PUB = pow(G, A_SEC, P), pow(G, B_SEC, P)
SHARED = pow(B_PUB, A_SEC, P)
assert (A_PUB, B_PUB, SHARED) == (10, 17, 14) and pow(A_PUB, B_SEC, P) == SHARED
assert G ** A_SEC == 125 and G ** B_SEC == 78125 and B_PUB ** A_SEC == 4913 and A_PUB ** B_SEC == 10 ** 7
DIGITS_255 = round(255 * math.log10(2))          # a 255-bit number has ~77 decimal digits
assert DIGITS_255 == 77

# ---------------- drawing helpers ----------------
def padlock(d, c, s, col, k, open_=0.0, st=None, hole=True):
    st = st or S
    if k <= 0.01: return
    x, y = c
    lift = 26 * s * clamp(open_)
    arc = [(x + 26 * s * math.cos(a), y - 14 * s - lift + 30 * s * math.sin(a)) for a in np.linspace(math.pi, 2 * math.pi, 24)]
    sh = [(x - 26 * s, y + 4 * s - lift)] + arc + [(x + 26 * s, y + 4 * s - (0 if open_ < 0.5 else lift))]
    st.line(d, sh, DARK, max(4, int(11 * s)), k)
    st.box(d, (x - 40 * s, y - 4 * s, x + 40 * s, y + 56 * s), col, None, int(12 * s), 0, k)
    if hole:
        st.circle(d, (x, y + 20 * s), 8 * s, st.PANEL, None, k=k, shadow=False)
        st.box(d, (x - 3.5 * s, y + 22 * s, x + 3.5 * s, y + 40 * s), st.PANEL, None, 2, 0, k, shadow=False)

def laptop(d, c, s, k, col=YOU, st=None, label=None):
    st = st or S
    if k <= 0.01: return
    x, y = c
    st.box(d, (x - 80 * s, y - 100 * s, x + 80 * s, y), DARK, None, int(10 * s), 0, k)
    st.box(d, (x - 68 * s, y - 88 * s, x + 68 * s, y - 12 * s), col, None, int(6 * s), 0, k, shadow=False)
    poly(d, [(x - 100 * s, y + 4 * s), (x + 100 * s, y + 4 * s), (x + 118 * s, y + 24 * s), (x - 118 * s, y + 24 * s)], GREY, k, st=st)
    if label: st.text(d, (x, y + 56 * s), label, max(20, int(30 * s)), col, "Bold", "mm", k=k)

def server(d, c, s, k, col=SITE, st=None, label=None):
    st = st or S
    if k <= 0.01: return
    x, y = c
    for q in range(3):
        yy = y - 90 * s + q * 62 * s
        st.box(d, (x - 70 * s, yy, x + 70 * s, yy + 52 * s), col, None, int(10 * s), 0, k)
        st.circle(d, (x + 46 * s, yy + 26 * s), 7 * s, st.PANEL, None, k=k, shadow=False)
        st.line(d, [(x - 50 * s, yy + 26 * s), (x + 10 * s, yy + 26 * s)], st.PANEL, max(2, int(5 * s)), k)
    if label: st.text(d, (x, y + 130 * s), label, max(20, int(30 * s)), col, "Bold", "mm", k=k)

def eye(d, c, s, k, col=SPY, st=None):
    st = st or S
    if k <= 0.01: return
    x, y = c
    top = [(x + 50 * s * math.cos(a), y - 30 * s * math.sin(a)) for a in np.linspace(0, math.pi, 16)]
    bot = [(x + 50 * s * math.cos(a), y + 30 * s * math.sin(a)) for a in np.linspace(math.pi, 2 * math.pi, 16)]
    poly(d, top + bot, st.PANEL, k, st=st)
    st.line(d, top + bot, col, max(3, int(5 * s)), k, closed=True)
    st.circle(d, (x, y), 17 * s, col, None, k=k, shadow=False)
    st.circle(d, (x, y), 7 * s, DARK, None, k=k, shadow=False)

def key_icon(d, c, s, col, k, st=None):
    st = st or S
    if k <= 0.01: return
    x, y = c
    st.line(d, [(x + 10 * s, y), (x + 80 * s, y)], col, max(5, int(12 * s)), k)
    st.line(d, [(x + 62 * s, y), (x + 62 * s, y + 20 * s)], col, max(5, int(10 * s)), k)
    st.line(d, [(x + 78 * s, y), (x + 78 * s, y + 26 * s)], col, max(5, int(10 * s)), k)
    st.circle(d, (x, y), 24 * s, col, None, k=k)
    st.circle(d, (x, y), 9 * s, st.PANEL, None, k=k, shadow=False)

def browser_bar(d, x0, y0, x1, url, k, lock=True, lockcol=None, size=40, st=None, h=92):
    st = st or S
    if k <= 0.01: return
    st.box(d, (x0, y0, x1, y0 + h), st.PANEL, DARK, h // 2, 3, k)
    if lock: padlock(d, (x0 + 50, y0 + h / 2 - 12), 0.55 * h / 92, lockcol or DARK, k, st=st)
    st.text(d, (x0 + (90 if lock else 40), y0 + h / 2), url, size, st.TXT, "SemiBold", "lm", k=k)

def cert_card(d, xy, k, rows, seal=CERTC, title="CERTIFICATE", size=30, st=None, seal_k=None):
    st = st or S
    if k <= 0.01: return
    x0, y0, x1, y1 = xy
    st.box(d, xy, (252, 248, 236), CERTC, 18, 4, k)
    st.text(d, ((x0 + x1) / 2, y0 + 44), title, int(size * 1.15), CERTC, "Bold", "mm", k=k)
    st.line(d, [(x0 + 30, y0 + 78), (x1 - 30, y0 + 78)], mix(CERTC, st.PANEL, 0.5), 3, k)
    for i, (a, b) in enumerate(rows):
        yy = y0 + 118 + i * (size * 1.9)
        st.text(d, (x0 + 34, yy), a, size - 4, st.DIM, "Bold", "lm", k=k)
        st.text(d, (x0 + 34 + size * 5.0, yy), b, size, st.TXT, "Bold", "lm", k=k)
    sk = k if seal_k is None else seal_k
    if sk > 0.01:
        sc = (x1 - 70, y1 - 70)
        for q in range(14):
            a = q / 14 * 2 * math.pi
            st.circle(d, (sc[0] + 44 * math.cos(a), sc[1] + 44 * math.sin(a)), 12, seal, None, k=sk, shadow=False)
        st.circle(d, sc, 44, seal, None, k=sk, shadow=False)
        tick_mark(d, sc, 40, st.ON_ACCENT, sk, st=st)

def blob(d, c, r, col, k, st=None, label=None, lsize=28, lcol=None):
    st = st or S
    if k <= 0.01: return
    st.circle(d, c, r, col, None, k=k)
    st.circle(d, (c[0] - r * 0.3, c[1] - r * 0.3), r * 0.25, mix(col, (255, 255, 255), 0.35), None, k=k, shadow=False)
    if label: st.text(d, (c[0], c[1] + r + 30), label, lsize, lcol or st.TXT, "Bold", "mm", k=k)

def numcircle(d, c, n, col, k, r=38):
    S.circle(d, c, r, col, None, k=k)
    S.text(d, c, str(n), int(r * 0.95), S.ON_ACCENT, "Bold", "mm", k=k)

def packet(d, c, k, col=S.PANEL, txt="password: ••••", size=24, st=None, sealed=False):
    st = st or S
    if k <= 0.01: return
    x, y = c
    w = st.textlen(d, txt, size, "Bold") + 40
    st.box(d, (x - w / 2, y - 30, x + w / 2, y + 30), col, DARK, 10, 3, k)
    st.text(d, (x, y), txt, size, st.TXT if not sealed else st.ON_ACCENT, "Bold", "mm", k=k)

def myth_card(d, t, dur, n, quote, icon):
    T = tl(t, dur)
    k = kin(T, 0.3)
    oy = drop(T, 0.3, 70)
    S.box(d, (260, 260 + oy, 1660, 820 + oy), S.PANEL, None, 30, 0, k)
    S.pill(d, (380, 320 + oy), f"MYTH {n}", 34, MYTH, k, anchor="lm")
    for i, ln in enumerate(quote):
        S.text(d, (380, 410 + i * 88 + oy), ln, 66, S.TXT, "Bold", "la", k=kin(T, 0.8 + i * 0.3))
    S.text(d, (380, 760 + oy), "“common belief”", 30, S.DIM, "SemiBold", "lm", k=kin(T, 1.4))
    icon(d, T, (1420, 560 + oy), kin(T, 1.6), t)
    if T > 7.0:
        stamp(d, (1390, 300), "TRUE OR FALSE?", S.HILITE, 46, -6, kin(T, 7.0), popk(T, 7.0))

def verdict(d, T, at, txt="FALSE", c=(960, 840), size=44, ang=-4, col=MYTH):
    if T > at: stamp(d, c, txt, col, size, ang, kin(T, at), popk(T, at))

# ================= scenes =================
def s_hook(d, t, dur):
    S.chrome(d, "", "What does the padlock really mean?", "Most people think it means 'this site is safe'. Not quite. It means your browser agreed a secret with a stranger, in public.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.2)
    browser_bar(d, 160, 300, 1100, "https://www.example.com", k, lockcol=DARK, size=44)
    kz = kin(T, 1.2)
    if kz > 0.01:
        padlock(d, (420, 600), 2.6 * (0.6 + 0.4 * popk(T, 1.2)), DARK, kz)
        S.text(d, (640, 640), "?", 160, S.HILITE, "Bold", "mm", k=kin(T, 2.2))
    if T > 3.2:
        stamp(d, (560, 830), "“SAFE SITE”?", MYTH, 40, -4, kin(T, 3.2), popk(T, 3.2))
    kr = kin(T, 4.6)
    laptop(d, (1310, 560), 0.9, kr, label="you")
    server(d, (1680, 560), 0.9, kin(T, 5.0), label="a stranger")
    if T > 5.6:
        for q in range(3):
            u = ((t * 0.5) + q / 3) % 1
            dot(d, (1420 + 150 * u, 520), 9, SECRET, kin(T, 5.6))
    if kin(T, 6.2) > 0.01:
        key_icon(d, (1440, 380), 1.0, SECRET, kin(T, 6.2))
        key_icon(d, (1630, 380), 1.0, SECRET, kin(T, 6.6))
    S.pill(d, (1500, 780), "same secret, never sent", 30, SECRET, kin(T, 7.4))

def s_cover(d, t, dur):
    S.chrome(d, "", "Three myths to bust", "Three common beliefs about that padlock. True or false? Plus certificates, signatures and the handshake.", t, dur)
    T = tl(t, dur)
    items = [("MYTH 1", "The padlock means the website is safe"),
             ("MYTH 2", "To share a secret key, you have to send it"),
             ("MYTH 3", "HTTPS hides everything you do online")]
    for i, (a, b) in enumerate(items):
        st = 0.5 + i * 1.6
        kk = kin(T, st)
        if kk <= 0.01: continue
        y = 280 + i * 170 + drop(T, st, 40)
        S.box(d, (200, y, 1720, y + 140), S.PANEL, None, 26, 0, kk)
        S.pill(d, (250, y + 70), a, 30, MYTH, kk, anchor="lm")
        S.text(d, (490, y + 70), b, 44, S.TXT, "Bold", "lm", k=kk)
        S.text(d, (1650, y + 70), "?", 70, S.HILITE, "Bold", "mm", k=kin(T, st + 0.5))
    for q, (s, col) in enumerate((("certificates", CERTC), ("signatures", CERTC), ("key exchange", SECRET), ("the handshake", SITE))):
        S.pill(d, (480 + q * 320, 815), s, 30, col, kin(T, 6.0 + q * 0.4))

# ---------- STEP 1 · THE PROBLEM ----------
HOPS = [(260, "you", YOU), (590, "Wi-Fi router", GREY), (920, "internet provider", GREY), (1250, "other networks", GREY), (1620, "website", SITE)]

def s_postcard(d, t, dur):
    S.chrome(d, step_title(1, "THE PROBLEM"), "Your data hops through many hands", "Router, provider, other networks... Plain HTTP travels like a postcard: anyone on the way could read it.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    yl = 470
    S.line(d, [(HOPS[0][0], yl), (HOPS[-1][0], yl)], S.LINE, 5, kin(T, 0.6))
    for q, (x, lab, col) in enumerate(HOPS):
        kk = kin(T, 0.4 + q * 0.35)
        if q == 0: laptop(d, (x, yl + 40), 0.8, kk)
        elif q == len(HOPS) - 1: server(d, (x, yl + 30), 0.75, kk)
        else:
            S.circle(d, (x, yl), 50, col, None, k=kk)
            S.circle(d, (x, yl), 22, S.PANEL, None, k=kk, shadow=False)
        S.text(d, (x, yl + 130), lab, 28, col if col != GREY else S.DIM, "Bold", "mm", k=kk)
    # the postcard travelling along the line
    kp = kin(T, 2.4)
    if kp > 0.01:
        u = ((t * 0.12) % 1)
        x = HOPS[0][0] + (HOPS[-1][0] - HOPS[0][0]) * u
        packet(d, (x, yl - 90), kp, txt="password: hunter2", size=26)
    # eyes over the middle hops
    for q in (1, 2, 3):
        eye(d, (HOPS[q][0], yl - 210), 0.9, kin(T, 4.0 + q * 0.6))
    S.pill(d, (700, 720), "plain HTTP: anyone on the path can read it", 30, SPY, kin(T, 6.2))
    if T > 7.6:
        stamp(d, (1500, 770), "OR CHANGE IT", MYTH, 38, -4, kin(T, 7.6), popk(T, 7.6))

def s_jobs(d, t, dur):
    S.chrome(d, step_title(1, "THE PROBLEM"), "Three jobs for HTTPS", "Privacy: only you and the site can read it. Integrity: changes get spotted. Authentication: it's the real site.", t, dur)
    T = tl(t, dur)
    items = [("Privacy", "scramble it: only you and the site can read it", SECRET),
             ("Integrity", "spot any change made on the way", S.HILITE),
             ("Authentication", "prove it's really the site you asked for", CERTC)]
    for q, (a, b, col) in enumerate(items):
        st = 0.5 + q * 2.4
        kk = kin(T, st)
        if kk <= 0.01: continue
        x = 140 + q * 570
        y = 260 + drop(T, st, 40)
        S.box(d, (x, y, x + 530, y + 580), S.PANEL, None, 28, 0, kk)
        S.box(d, (x, y, x + 530, y + 22), col, None, 10, 0, kk, shadow=False)
        S.text(d, (x + 265, y + 90), a, 50, S.TXT, "Bold", "mm", k=kk)
        for i, ln in enumerate(style.wrap(b, 24)):
            S.text(d, (x + 265, y + 150 + i * 38), ln, 28, S.DIM, "SemiBold", "mm", k=kk)
        cx, cy = x + 265, y + 400
        if q == 0:
            packet(d, (cx, cy - 40), kk, SECRET, "x7#Qk!9@pZ", 30, sealed=True)
            padlock(d, (cx, cy + 40), 1.0, SECRET, kin(T, st + 1.0))
        elif q == 1:
            packet(d, (cx, cy - 30), kk, txt="pay £10", size=32)
            S.arrow(d, (cx, cy + 10), (cx, cy + 70), S.DIM, 5, kin(T, st + 0.8))
            packet(d, (cx, cy + 110), kin(T, st + 1.0), txt="pay £1000", size=32)
            cross_mark(d, (cx + 160, cy + 110), 50, MYTH, kin(T, st + 1.4))
        else:
            server(d, (cx - 90, cy + 30), 0.7, kk)
            cert_card(d, (cx + 10, cy - 90, cx + 230, cy + 120), kin(T, st + 1.0), [], title="ID", size=26)
    S.pill(d, (960, 865), "", 1, S.PANEL, 0)

# ---------- STEP 2 · MYTH 1 ----------
def icon_lock(d, T, c, k, t):
    padlock(d, (c[0], c[1] - 40), 2.6, S.GOOD, k)
    S.text(d, (c[0], c[1] + 180), "= safe?", 44, S.TXT, "Bold", "mm", k=k)

def s_myth1(d, t, dur):
    S.chrome(d, step_title(2, "MYTH 1"), "", "", t, dur)
    myth_card(d, t, dur, 1, ["The padlock means", "the website", "is safe"], icon_lock)

def s_means(d, t, dur):
    S.chrome(d, step_title(2, "MYTH 1"), "What the padlock does mean", "Two things: the connection is encrypted, and the server proved it has a valid certificate for that exact name. That's all.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    S.box(d, (110, 250, 940, 860), S.PANEL, None, 26, 0, k)
    S.text(d, (525, 300), "IT DOES MEAN", 36, S.GOOD, "Bold", "mm", k=k)
    yes = [("Encrypted connection", "nobody on the path can read it"), ("Name proven", "valid certificate for this exact address")]
    for q, (a, b) in enumerate(yes):
        st = 0.8 + q * 1.6
        kk = kin(T, st)
        if kk <= 0.01: continue
        y = 380 + q * 200
        tick_mark(d, (190, y + 30), 60, S.GOOD, kk)
        S.text(d, (250, y + 10), a, 40, S.TXT, "Bold", "lm", k=kk)
        S.text(d, (250, y + 62), b, 28, S.DIM, "SemiBold", "lm", k=kk)
    kn = kin(T, 4.2)
    S.box(d, (980, 250, 1810, 860), S.PANEL, None, 26, 0, kn)
    S.text(d, (1395, 300), "IT DOESN'T MEAN", 36, MYTH, "Bold", "mm", k=kn)
    no = ["the people running it are honest", "it isn't a scam", "it will look after your data"]
    for q, a in enumerate(no):
        st = 4.6 + q * 0.9
        kk = kin(T, st)
        if kk <= 0.01: continue
        y = 400 + q * 130
        cross_mark(d, (1060, y), 46, MYTH, kk)
        S.text(d, (1110, y), a, 34, S.TXT, "Bold", "lm", k=kk)
    S.pill(d, (1395, 790), "some browsers now show a plainer icon", 26, S.DIM, kin(T, 8.0))
    verdict(d, T, 7.2, "FALSE", (700, 790), 46, -5)

def s_lookalike(d, t, dur):
    S.chrome(d, step_title(2, "MYTH 1"), "A scam site can have a padlock too", "Anyone can get a certificate for a name they control. The padlock proves the name. You check it's the right one.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    S.text(d, (160, 300), "the real one", 30, S.GOOD, "Bold", "lm", k=k)
    browser_bar(d, 160, 330, 1240, "https://mybank.example", k, lockcol=DARK, size=42)
    kb = kin(T, 1.8)
    S.text(d, (160, 510), "a look-alike (invented example)", 30, MYTH, "Bold", "lm", k=kb)
    browser_bar(d, 160, 540, 1240, "https://mybank-secure-login.example", kb, lockcol=DARK, size=42)
    if T > 3.4:
        tick_mark(d, (1310, 376), 50, S.GOOD, kin(T, 3.4))
        tick_mark(d, (1310, 586), 50, S.GOOD, kin(T, 3.4))
        S.text(d, (1360, 376), "padlock", 30, S.DIM, "Bold", "lm", k=kin(T, 3.4))
        S.text(d, (1360, 586), "padlock too!", 30, MYTH, "Bold", "lm", k=kin(T, 3.4))
    # highlight the extra part of the name
    kh = kin(T, 5.2)
    if kh > 0.01:
        x0 = 160 + 90 + S.textlen(d, "https://mybank", 42, "SemiBold")
        x1 = 160 + 90 + S.textlen(d, "https://mybank-secure-login", 42, "SemiBold")
        S.line(d, [(x0, 615), (x1, 615)], MYTH, 7, kh)
        S.pill(d, ((x0 + x1) / 2, 680), "a different name", 28, MYTH, kh)
    items = [("The padlock proves", "you're securely connected to that name"), ("You check", "that it's the name you meant")]
    for q, (a, b) in enumerate(items):
        st = 6.4 + q * 1.2
        kk = kin(T, st)
        if kk <= 0.01: continue
        card(d, 160 + q * 830, 735 + drop(T, st, 20), 790, 118, a, b, (CERTC, S.HILITE)[q], kk, 34, 26)

# ---------- STEP 3 · CERTIFICATES ----------
def s_cert(d, t, dur):
    S.chrome(d, step_title(3, "CERTIFICATES"), "A digital ID card for a website", "It holds the site's name, its public key, an expiry date and who issued it, all stamped with the issuer's digital signature.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    rows = [("name", "www.example.com"), ("public key", "a long number"), ("valid until", "an expiry date"), ("issued by", "an authority")]
    vis = int(clamp((T - 0.8) / 4.0) * 4.999)
    cert_card(d, (200, 260, 1060, 840), k, rows[:vis] if T < 5.0 else rows, size=34, seal_k=kin(T, 5.4))
    labels = [("Name", "the web address it's for", SITE), ("Public key", "shared openly with everyone", SECRET),
              ("Expiry", "certificates must be renewed", S.HILITE), ("Signature", "the issuer's tamper-proof stamp", CERTC)]
    for q, (a, b, col) in enumerate(labels):
        st = 1.0 + q * 1.4
        kk = kin(T, st)
        if kk <= 0.01: continue
        card(d, 1130, 270 + q * 145 + drop(T, st, 30), 680, 125, a, b, col, kk, 36, 26)

def s_sign(d, t, dur):
    S.chrome(d, step_title(3, "CERTIFICATES"), "How a digital signature works", "Only the secret private key can make the signature. The matching public key can check it, but never make one.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    panel(d, (110, 250, 900, 860), "THE AUTHORITY'S KEY PAIR", CERTC, k, 28)
    key_icon(d, (220, 400), 1.6, MYTH, kin(T, 0.8))
    S.text(d, (420, 380), "private key", 40, S.TXT, "Bold", "lm", k=kin(T, 0.8))
    S.text(d, (420, 430), "secret · makes signatures", 28, S.DIM, "SemiBold", "lm", k=kin(T, 0.8))
    key_icon(d, (220, 600), 1.6, SECRET, kin(T, 2.0))
    S.text(d, (420, 580), "public key", 40, S.TXT, "Bold", "lm", k=kin(T, 2.0))
    S.text(d, (420, 630), "shared · only checks them", 28, S.DIM, "SemiBold", "lm", k=kin(T, 2.0))
    S.pill(d, (505, 780), "a matched pair, made together", 28, CERTC, kin(T, 3.0))
    # right: check passes, then a tampered copy fails
    kc = kin(T, 4.0)
    S.box(d, (960, 250, 1810, 860), S.PANEL, None, 26, 0, kc)
    S.text(d, (1385, 300), "CHECKING WITH THE PUBLIC KEY", 28, S.DIM, "Bold", "mm", k=kc)
    tamper = T > 6.8
    name = "www.examp1e.com" if tamper else "www.example.com"
    packet(d, (1240, 430), kc, txt=name, size=34)
    S.circle(d, (1590, 430), 50, CERTC, None, k=kc)
    tick_mark(d, (1590, 430), 44, S.ON_ACCENT, kc)
    S.text(d, (1590, 510), "signature", 26, CERTC, "Bold", "mm", k=kc)
    if not tamper:
        S.pill(d, (1385, 640), "matches: genuine", 36, S.GOOD, kin(T, 5.2))
    else:
        S.line(d, [(1240 + 70, 465), (1240 + 100, 465)], MYTH, 6, kin(T, 6.8))
        S.pill(d, (1385, 640), "one letter changed: check fails", 36, MYTH, kin(T, 7.0))
        cross_mark(d, (1385, 760), 70, MYTH, kin(T, 7.4))

def s_chain(d, t, dur):
    S.chrome(d, step_title(3, "CERTIFICATES"), "Who checks the checker? A chain of trust", "Your device trusts a built-in list of roots. Root signs intermediate, intermediate signs the site.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    tiers = [("ROOT AUTHORITY", "in your device's trusted list", CERTC), ("INTERMEDIATE", "signed by the root", CERTC),
             ("www.example.com", "signed by the intermediate", SITE)]
    for q, (a, b, col) in enumerate(tiers):
        st = 0.6 + q * 1.8
        kk = kin(T, st)
        if kk <= 0.01: continue
        y = 260 + q * 200 + drop(T, st, 30)
        S.box(d, (160, y, 900, y + 150), (252, 248, 236), col, 20, 4, kk)
        S.text(d, (200, y + 52), a, 40, col, "Bold", "lm", k=kk)
        S.text(d, (200, y + 108), b, 28, S.DIM, "SemiBold", "lm", k=kk)
        S.circle(d, (840, y + 75), 34, col, None, k=kk, shadow=False)
        tick_mark(d, (840, y + 75), 30, S.ON_ACCENT, kk)
        if q > 0:
            S.arrow(d, (530, y - 10), (530, y - 48), CERTC, 6, kin(T, st + 0.4))
    S.pill(d, (530, 860 - 20), "your browser follows the chain back up", 26, CERTC, kin(T, 6.2))
    kb = kin(T, 4.6)
    S.box(d, (980, 260, 1810, 760), S.PANEL, None, 26, 0, kb)
    S.text(d, (1395, 310), "YOUR BROWSER CHECKS", 32, S.DIM, "Bold", "mm", k=kb)
    checks = ["each signature is genuine", "chain ends at a trusted root", "name matches the address", "not expired"]
    for q, a in enumerate(checks):
        st = 5.0 + q * 0.8
        kk = kin(T, st)
        if kk <= 0.01: continue
        y = 400 + q * 90
        tick_mark(d, (1060, y), 44, S.GOOD, kk)
        S.text(d, (1110, y), a, 34, S.TXT, "Bold", "lm", k=kk)

def s_proof(d, t, dur):
    S.chrome(d, step_title(3, "CERTIFICATES"), "Copying the certificate isn't enough", "Certificates are public. So the server must sign fresh data with its private key. An impostor can't, and the browser warns you.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    laptop(d, (240, 560), 1.0, k, label="you")
    server(d, (1660, 560), 1.0, k, label="real site")
    # impostor in the middle
    ki = kin(T, 1.6)
    if ki > 0.01:
        S.box(d, (820, 380, 1100, 700), mix(SPY, S.PANEL, 0.75), SPY, 24, 4, ki)
        eye(d, (960, 470), 1.1, ki)
        S.text(d, (960, 600), "impostor", 32, SPY, "Bold", "mm", k=ki)
        S.text(d, (960, 645), "in the middle", 26, SPY, "Bold", "mm", k=ki)
    S.line(d, [(380, 560), (810, 560)], S.LINE, 4, kin(T, 1.0))
    S.line(d, [(1110, 560), (1540, 560)], S.LINE, 4, kin(T, 1.0))
    kc = kin(T, 2.8)
    cert_card(d, (480, 260, 740, 470), kc, [], title="copy", size=26)
    S.pill(d, (610, 500), "has the certificate", 26, SPY, kc)
    kp = kin(T, 4.2)
    if kp > 0.01:
        key_icon(d, (560, 650), 1.1, MYTH, kp)
        cross_mark(d, (600, 650), 110, MYTH, kin(T, 4.6))
        S.pill(d, (610, 760), "no private key: can't sign", 26, MYTH, kin(T, 4.6))
    kw = kin(T, 6.2)
    if kw > 0.01:
        S.box(d, (1180, 250, 1810, 400), mix(MYTH, S.PANEL, 0.82), MYTH, 22, 4, kw)
        S.text(d, (1495, 300), "Your connection", 38, MYTH, "Bold", "mm", k=kw)
        S.text(d, (1495, 350), "is not private", 38, MYTH, "Bold", "mm", k=kw)
    S.pill(d, (1660, 790), "real site signs with its private key", 26, S.GOOD, kin(T, 7.6))

# ---------- STEP 4 · MYTH 2 ----------
def icon_send(d, T, c, k, t):
    key_icon(d, (c[0] - 120, c[1] - 60), 1.8, SECRET, k)
    S.arrow(d, (c[0] - 120, c[1] + 40), (c[0] + 120, c[1] + 40), S.TXT, 7, k)
    eye(d, (c[0], c[1] + 150), 1.2, k)

def s_myth2(d, t, dur):
    S.chrome(d, step_title(4, "MYTH 2"), "", "", t, dur)
    myth_card(d, t, dur, 2, ["To share a secret", "key, you have", "to send it"], icon_send)

def s_samekey(d, t, dur):
    S.chrome(d, step_title(4, "MYTH 2"), "The fast way needs one shared key", "Fast scrambling uses one secret key on both sides: lock and unlock with the same key. But you've never met this website.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    laptop(d, (300, 520), 1.1, k, label="you")
    server(d, (1620, 520), 1.1, k, label="website")
    key_icon(d, (260, 330), 1.2, SECRET, kin(T, 1.0))
    key_icon(d, (1580, 330), 1.2, SECRET, kin(T, 1.4))
    S.pill(d, (960, 330), "same key on both ends", 30, SECRET, kin(T, 1.8))
    kl = kin(T, 2.6)
    if kl > 0.01:
        S.line(d, [(440, 520), (1480, 520)], S.LINE, 4, kl)
        packet(d, (960, 470), kl, SECRET, "x7#Qk!9@pZ", 30, sealed=True)
        S.text(d, (960, 560), "lock with it · unlock with the same key", 28, S.DIM, "Bold", "mm", k=kl)
    kq = kin(T, 5.0)
    if kq > 0.01:
        S.box(d, (560, 640, 1420, 860), S.PANEL, None, 24, 0, kq)
        S.text(d, (990, 690), "But how do you share the key", 36, S.TXT, "Bold", "mm", k=kq)
        S.text(d, (990, 740), "with a site you've never met?", 36, S.TXT, "Bold", "mm", k=kq)
        u = clamp((T - 6.2) / 2.0)
        if u > 0:
            key_icon(d, (640 + 420 * u, 805), 0.8, SECRET, kq)
            eye(d, (1230, 805), 0.6, kin(T, 7.0))
            S.text(d, (1280, 805), "copied!", 28, SPY, "Bold", "lm", k=kin(T, 7.6))

def s_paint(d, t, dur):
    S.chrome(d, step_title(4, "MYTH 2"), "False! Mix a secret like paint", "Same public colour. Each adds a secret colour and sends the mix. Each adds its secret again. Both get the same brown.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    xl, xr, xm = 330, 1590, 960
    S.text(d, (xl, 280), "YOU", 36, YOU, "Bold", "mm", k=k)
    S.text(d, (xr, 280), "WEBSITE", 36, SITE, "Bold", "mm", k=k)
    S.text(d, (xm, 280), "IN PUBLIC (seen by all)", 30, SPY, "Bold", "mm", k=k)
    S.line(d, [(640, 300), (640, 860)], mix(S.PANEL, DARK, 0.25), 3, k)
    S.line(d, [(1280, 300), (1280, 860)], mix(S.PANEL, DARK, 0.25), 3, k)
    # row 1: shared public colour
    blob(d, (xm, 380), 44, PAINT_Y, kin(T, 0.6), label="public: yellow", lsize=26)
    blob(d, (xl - 70, 400), 34, PAINT_Y, kin(T, 1.0))
    blob(d, (xr - 70, 400), 34, PAINT_Y, kin(T, 1.0))
    # secrets
    blob(d, (xl + 70, 400), 34, PAINT_R, kin(T, 1.6), label="secret red", lsize=24, lcol=PAINT_R)
    blob(d, (xr + 70, 400), 34, PAINT_B, kin(T, 1.6), label="secret blue", lsize=24, lcol=PAINT_B)
    # row 2: mixes, sent across
    blob(d, (xl, 580), 44, PAINT_O, kin(T, 2.8), label="orange", lsize=26)
    blob(d, (xr, 580), 44, PAINT_G, kin(T, 2.8), label="green", lsize=26)
    u = prog(T, 3.6, 5.0)
    if u > 0:
        blob(d, (xl + (xr - 200 - xl) * u + 100, 570), 30, PAINT_O, kin(T, 3.6))
        blob(d, (xr - (xr - 200 - xl) * u - 100, 620), 30, PAINT_G, kin(T, 3.6))
    S.text(d, (xm, 680), "eavesdropper sees: yellow, orange, green", 26, SPY, "Bold", "mm", k=kin(T, 5.0))
    # row 3: add own secret again -> same brown
    kb = kin(T, 6.0)
    blob(d, (xl, 780), 50, PAINT_BR, kb, )
    blob(d, (xr, 780), 50, PAINT_BR, kb)
    S.text(d, (xl + 130, 780), "+ red", 26, PAINT_R, "Bold", "lm", k=kb)
    S.text(d, (xr - 130, 780), "+ blue", 26, PAINT_B, "Bold", "rm", k=kb)
    if T > 7.0:
        stamp(d, (xm, 790), "SAME BROWN!", SECRET, 40, -4, kin(T, 7.0), popk(T, 7.0))

def s_numbers(d, t, dur):
    S.chrome(d, step_title(4, "MYTH 2"), "Computers do it with numbers", f"Public: {G} and {P}. You pick {A_SEC}, send {A_PUB}. The site picks {B_SEC}, sends {B_PUB}. Both work out {SHARED}. Toy-sized example.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    S.pill(d, (960, 290), f"public: {G} and {P}   (\"remainder\" = what's left after dividing by {P})", 28, SPY, k)
    def col_(x, who, colr, sec, step1, pub, step2, shared, base):
        kk = kin(T, base)
        if kk <= 0.01: return
        S.box(d, (x, 340, x + 640, 860), S.PANEL, None, 26, 0, kk)
        S.text(d, (x + 320, 385), who, 36, colr, "Bold", "mm", k=kk)
        rows = [(f"secret pick: {sec}", MYTH, base + 0.4), (step1, S.TXT, base + 1.0), (f"send: {pub}", SPY, base + 1.6),
                (step2, S.TXT, base + 4.2), (f"shared secret: {shared}", SECRET, base + 5.0)]
        for i, (s_, c_, st) in enumerate(rows):
            kr = kin(T, st)
            if kr <= 0.01: continue
            y = 460 + i * 86
            if i == 4:
                S.box(d, (x + 60, y - 34, x + 580, y + 34), SECRET, None, 30, 0, kr)
                S.text(d, (x + 320, y), s_, 36, S.ON_ACCENT, "Bold", "mm", k=kr)
            else:
                S.text(d, (x + 320, y), s_, 34, c_, "SemiBold" if i in (1, 3) else "Bold", "mm", k=kr)
    col_(130, "YOU", YOU, A_SEC, f"{G}³ = {G ** A_SEC} · remainder {A_PUB}", A_PUB,
         f"{B_PUB}³ = {B_PUB ** A_SEC:,} · remainder {SHARED}", SHARED, 0.6)
    col_(1150, "WEBSITE", SITE, B_SEC, f"{G}⁷ = {G ** B_SEC:,} · remainder {B_PUB}", B_PUB,
         f"{A_PUB}⁷ = {A_PUB ** B_SEC:,} · remainder {SHARED}", SHARED, 2.4)
    kx = kin(T, 3.6)
    if kx > 0.01:
        S.arrow(d, (790, 640), (1130, 640), YOU, 6, kx)
        S.arrow(d, (1130, 700), (790, 700), SITE, 6, kx)
        S.text(d, (960, 610), str(A_PUB), 34, YOU, "Bold", "mm", k=kx)
        S.text(d, (960, 740), str(B_PUB), 34, SITE, "Bold", "mm", k=kx)
        eye(d, (960, 460), 0.9, kx)
        S.text(d, (960, 530), f"sees {G}, {P}, {A_PUB}, {B_PUB}", 24, SPY, "Bold", "mm", k=kx)
    if T > 8.2:
        stamp(d, (960, 830), f"{SHARED} NEVER SENT", SECRET, 36, -4, kin(T, 8.2), popk(T, 8.2))

def s_oneway(d, t, dur):
    S.chrome(d, step_title(4, "MYTH 2"), "Easy forwards, hopeless backwards", f"Undoing it means guessing. With {P}, that's instant. Real keys use ~{DIGITS_255}-digit numbers, with no known shortcut. Fresh every time.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    panel(d, (110, 250, 940, 860), "ONE-WAY STREET", S.DIM, k, 28)
    S.text(d, (330, 420), f"secret {A_SEC}", 44, MYTH, "Bold", "mm", k=kin(T, 0.6))
    S.text(d, (730, 420), f"sent {A_PUB}", 44, SPY, "Bold", "mm", k=kin(T, 0.6))
    S.arrow(d, (430, 400), (630, 400), S.GOOD, 8, kin(T, 1.2))
    S.text(d, (530, 360), "easy", 30, S.GOOD, "Bold", "mm", k=kin(T, 1.2))
    kb = kin(T, 2.4)
    S.arrow(d, (630, 470), (430, 470), MYTH, 8, kb)
    S.text(d, (530, 515), "guess and check", 30, MYTH, "Bold", "mm", k=kb)
    kt = kin(T, 3.4)
    if kt > 0.01:
        n = min(P - 1, int(1 + (T - 3.4) * 6))
        for i in range(1, n + 1):
            x, y = 180 + ((i - 1) % 11) * 62, 610 + ((i - 1) // 11) * 70
            hit = pow(G, i, P) == A_PUB
            S.box(d, (x - 26, y - 26, x + 26, y + 26), S.GOOD if hit else mix(S.PANEL, DARK, 0.12), None, 10, 0, kt, shadow=False)
            S.text(d, (x, y), str(i), 24, S.ON_ACCENT if hit else S.DIM, "Bold", "mm", k=kt)
        S.text(d, (525, 790), f"toy size: only {P - 1} to try", 28, S.DIM, "Bold", "mm", k=kt)
    kr = kin(T, 5.6)
    S.box(d, (980, 250, 1810, 860), S.PANEL, None, 26, 0, kr)
    S.text(d, (1395, 300), "REAL CONNECTIONS", 32, S.DIM, "Bold", "mm", k=kr)
    big = "4813 0927 5516 3302 8841 7759 0263 4418 9007 3365 2190 8846 5533 1179 6024 7381 9950 4422 8061 7"
    assert len(big.replace(" ", "")) == DIGITS_255
    for i, ln in enumerate(style.wrap(big, 25)):
        S.text(d, (1395, 380 + i * 48), ln, 36, S.TXT, "Bold", "mm", mono=True, k=kin(T, 6.0 + i * 0.2))
    S.text(d, (1395, 610), f"~{DIGITS_255} digits (a made-up example)", 26, S.DIM, "SemiBold", "mm", k=kin(T, 6.4))
    S.pill(d, (1395, 690), "no known shortcut", 32, S.GOOD, kin(T, 7.2))
    S.pill(d, (1395, 780), "a fresh secret for every connection", 30, SECRET, kin(T, 8.0))
    verdict(d, T, 8.8, "FALSE", (700, 300), 40, 5)

# ---------- STEP 5 · THE HANDSHAKE ----------
def s_handshake(d, t, dur):
    S.chrome(d, step_title(5, "THE HANDSHAKE"), "Putting it together: the TLS handshake", "Hello + your key half. Reply: its key half, certificate, signature. Both work out the secret. One round trip.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    xl, xr = 300, 1620
    laptop(d, (xl, 380), 0.9, k)
    server(d, (xr, 370), 0.85, k)
    S.text(d, (xl, 470), "your browser", 30, YOU, "Bold", "mm", k=k)
    S.text(d, (xr, 470), "website", 30, SITE, "Bold", "mm", k=k)
    for x in (xl, xr):
        dashed(d, (x, 500), (x, 860), S.DIM, 3, k, 16)
    msgs = [(1, "Hello! + my half of the key exchange", YOU, 540, 1.0),
            (-1, "my half + certificate + signature", SITE, 650, 3.0)]
    for dirn, txt, col, y, st in msgs:
        kk = kin(T, st)
        if kk <= 0.01: continue
        u = prog(T, st, st + 1.2)
        a, b = ((xl + 20, y), (xl + 20 + (xr - xl - 40) * u, y + 30)) if dirn > 0 else ((xr - 20, y), (xr - 20 - (xr - xl - 40) * u, y + 30))
        S.arrow(d, a, b, col, 6, kk)
        S.text(d, (960, y - 22), txt, 32, col, "Bold", "mm", k=kin(T, st + 0.6))
    kb = kin(T, 5.2)
    if kb > 0.01:
        key_icon(d, (xl - 30, 760), 1.0, SECRET, kb)
        key_icon(d, (xr - 30, 760), 1.0, SECRET, kb)
        S.text(d, (xl + 80, 820), "checks cert + signature", 24, S.DIM, "Bold", "mm", k=kb)
        S.text(d, (960, 770), "both work out the same secret", 32, SECRET, "Bold", "mm", k=kb)
    S.pill(d, (960, 290), "modern TLS: one round trip", 30, SITE, kin(T, 7.0))
    S.pill(d, (1620, 290), "", 1, S.PANEL, 0)

def s_sealed(d, t, dur):
    S.chrome(d, step_title(5, "THE HANDSHAKE"), "Then: fast, sealed messages", "Keys from the shared secret drive a fast cipher. Each chunk is scrambled and sealed with a tag. Change one bit: rejected.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    laptop(d, (260, 560), 1.0, k)
    server(d, (1660, 550), 1.0, k)
    S.line(d, [(400, 560), (1520, 560)], S.LINE, 4, k)
    # stream of sealed chunks
    for q in range(4):
        u = ((t * 0.18) + q / 4) % 1
        x = 440 + 1040 * u
        S.box(d, (x - 70, 510, x + 50, 560), SECRET, None, 10, 0, kin(T, 0.8), shadow=False)
        S.text(d, (x - 10, 535), "#%Q", 22, S.ON_ACCENT, "Bold", "mm", k=kin(T, 0.8))
        S.box(d, (x + 50, 510, x + 74, 560), S.HILITE, None, 6, 0, kin(T, 1.6), shadow=False)
    S.pill(d, (960, 450), "scrambled chunk + tag", 28, SECRET, kin(T, 1.6))
    # tampered chunk rejected
    kt = kin(T, 4.2)
    if kt > 0.01:
        eye(d, (960, 700), 0.9, kt)
        S.box(d, (1100, 670, 1260, 730), mix(MYTH, S.PANEL, 0.3), None, 10, 0, kin(T, 5.0), shadow=False)
        S.box(d, (1260, 670, 1290, 730), S.HILITE, None, 6, 0, kin(T, 5.0), shadow=False)
        S.text(d, (1180, 700), "1 bit off", 24, S.ON_ACCENT, "Bold", "mm", k=kin(T, 5.0))
        cross_mark(d, (1350, 700), 50, MYTH, kin(T, 6.0))
        S.text(d, (1400, 700), "tag doesn't match: thrown away", 26, MYTH, "Bold", "lm", k=kin(T, 6.0))
    items = [("Fast cipher", "for every chunk of data", SECRET), ("Tamper-proof tag", "like a seal on each one", S.HILITE)]
    for q, (a, b, col) in enumerate(items):
        st = 2.4 + q * 1.0
        kk = kin(T, st)
        if kk <= 0.01: continue
        card(d, 160 + q * 830, 270 + drop(T, st, 20), 780, 120, a, b, col, kk, 36, 26)

# ---------- STEP 6 · MYTH 3 ----------
def icon_cloak(d, T, c, k, t):
    laptop(d, (c[0], c[1] - 20), 1.3, k)
    for q in range(3):
        S.circle(d, (c[0] - 70 + q * 70, c[1] + 140), 22, DARK, None, k=k, shadow=False)
    S.text(d, (c[0], c[1] + 200), "invisible?", 36, S.TXT, "Bold", "mm", k=k)

def s_myth3(d, t, dur):
    S.chrome(d, step_title(6, "MYTH 3"), "", "", t, dur)
    myth_card(d, t, dur, 3, ["HTTPS hides", "everything you", "do online"], icon_cloak)

def s_seen(d, t, dur):
    S.chrome(d, step_title(6, "MYTH 3"), "Hidden: what's inside. Visible: where it goes", "Pages, typing, passwords and the rest of the address: hidden. The site name, IP addresses, timing and amount: usually visible.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    # the address, split in two
    S.box(d, (160, 260, 1760, 360), S.PANEL, DARK, 50, 3, k)
    pre = "https://www.example.com"
    post = "/account/settings?id=42"
    S.text(d, (220, 310), pre, 44, S.TXT, "SemiBold", "lm", k=k)
    xp = 220 + S.textlen(d, pre, 44, "SemiBold")
    kh = kin(T, 1.4)
    if kh > 0.01:
        S.box(d, (xp + 4, 282, xp + S.textlen(d, post, 44, "SemiBold") + 8, 340), SECRET, None, 12, 0, kh, shadow=False)
    S.text(d, (xp + 6, 310), post, 44, S.ON_ACCENT if kh > 0.5 else S.TXT, "SemiBold", "lm", k=k)
    S.line(d, [(220, 352), (xp, 352)], SPY, 6, kin(T, 4.6))
    kl = kin(T, 1.8)
    S.box(d, (160, 400, 940, 860), S.PANEL, None, 26, 0, kl)
    S.text(d, (550, 445), "HIDDEN BY HTTPS", 34, SECRET, "Bold", "mm", k=kl)
    hid = ["the pages you see", "what you type", "passwords and cookies", "the address after the site name"]
    for q, a in enumerate(hid):
        kk = kin(T, 2.2 + q * 0.5)
        if kk <= 0.01: continue
        padlock(d, (220, 520 + q * 82), 0.55, SECRET, kk)
        S.text(d, (270, 534 + q * 82), a, 32, S.TXT, "Bold", "lm", k=kk)
    kr = kin(T, 4.4)
    S.box(d, (980, 400, 1760, 860), S.PANEL, None, 26, 0, kr)
    S.text(d, (1370, 445), "USUALLY STILL VISIBLE", 34, SPY, "Bold", "mm", k=kr)
    vis = ["which site: www.example.com", "IP addresses", "when you connect", "roughly how much data"]
    for q, a in enumerate(vis):
        kk = kin(T, 4.8 + q * 0.5)
        if kk <= 0.01: continue
        eye(d, (1040, 532 + q * 82), 0.42, kk)
        S.text(d, (1090, 534 + q * 82), a, 32, S.TXT, "Bold", "lm", k=kk)
    verdict(d, T, 7.4, "FALSE", (1660, 700), 40, -5)

def s_endpoint(d, t, dur):
    S.chrome(d, step_title(6, "MYTH 3"), "It protects the trip, not the destination", "The website decrypts everything you send. That's the point. Whether it looks after your data is about who you trust.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    laptop(d, (260, 560), 1.0, k, label="you")
    server(d, (1640, 550), 1.0, k, label="website")
    kt = kin(T, 0.8)
    if kt > 0.01:
        S.box(d, (420, 450, 1480, 670), mix(SECRET, S.PANEL, 0.85), SECRET, 110, 5, kt, shadow=False)
        S.text(d, (950, 490), "ENCRYPTED TUNNEL", 30, SECRET, "Bold", "mm", k=kt)
        u = ((t * 0.2) % 1)
        packet(d, (520 + 840 * u, 580), kt, SECRET, "#%Qx!7@k", 26, sealed=True)
        eye(d, (950, 760), 0.8, kin(T, 1.6))
        S.text(d, (1030, 760), "on the path: can't read it", 26, SPY, "Bold", "lm", k=kin(T, 1.6))
    kd = kin(T, 3.4)
    if kd > 0.01:
        packet(d, (1640, 330), kd, txt="password: hunter2", size=26)
        S.arrow(d, (1640, 430), (1640, 370), S.TXT, 5, kd)
        S.pill(d, (1640, 260), "decrypted at the site", 28, SITE, kd)
    S.pill(d, (500, 330), "HTTPS guards the journey", 30, SECRET, kin(T, 5.0))
    if T > 6.6:
        stamp(d, (480, 790), "TRUST THE RIGHT SITE", S.HILITE, 34, -4, kin(T, 6.6), popk(T, 6.6))

# ---------- WRAP-UP ----------
def s_scorecard(d, t, dur):
    S.chrome(d, "SCORECARD", "Three myths, three verdicts", "Myth 1: false, it proves the name, not honesty. Myth 2: false, key exchange. Myth 3: false, which site you visit usually shows.", t, dur)
    T = tl(t, dur)
    rows = [("MYTH 1", "The padlock means the site is safe", "encrypted + name proven, not 'honest'", CERTC),
            ("MYTH 2", "To share a key, you have to send it", "key exchange: a secret never sent", SECRET),
            ("MYTH 3", "HTTPS hides everything you do", "contents hidden, the site name usually not", SPY)]
    for i, (a, b, c_, col) in enumerate(rows):
        st = 0.5 + i * 1.8
        kk = kin(T, st)
        if kk <= 0.01: continue
        y = 270 + i * 170 + drop(T, st, 30)
        S.box(d, (140, y, 1780, y + 144), S.PANEL, None, 24, 0, kk)
        S.pill(d, (190, y + 72), a, 28, MYTH, kk, anchor="lm")
        S.text(d, (410, y + 50), b, 38, S.TXT, "Bold", "lm", k=kk)
        S.text(d, (410, y + 104), c_, 28, col, "Bold", "lm", k=kk)
        if T > st + 0.8: stamp(d, (1620, y + 72), "FALSE", MYTH, 36, -6, kin(T, st + 0.8), popk(T, st + 0.8))

def s_recap(d, t, dur):
    S.chrome(d, "RECAP", "How the padlock keeps you safe", "Certificates prove the name. Key exchange makes a secret in public. A fast cipher seals every message. You check the name.", t, dur)
    T = tl(t, dur)
    cards = [("1", "Many hands", "data crosses many networks", SPY), ("2", "Three jobs", "privacy, integrity, identity", SITE),
             ("3", "Certificate", "signed proof of the name", CERTC), ("4", "Key exchange", "a shared secret, never sent", SECRET),
             ("5", "Sealed data", "fast cipher + tamper tags", S.HILITE), ("6", "Your job", "check it's the right name", YOU)]
    for q, (n, a, b, c) in enumerate(cards):
        st = 0.4 + q * 1.1
        kk = kin(T, st)
        if kk <= 0.01: continue
        col, row = q % 3, q // 3
        x, y = 150 + col * 550, 270 + row * 270 + drop(T, st, 50)
        S.box(d, (x, y, x + 510, y + 230), S.PANEL, None, 24, 0, kk)
        numcircle(d, (x + 70, y + 70), n, c, kk, 40)
        S.text(d, (x + 125, y + 70), a, 42, S.TXT, "Bold", "lm", k=kk)
        S.text(d, (x + 40, y + 165), b, 30, S.DIM, "SemiBold", "lm", k=kk)

def drone(d, c, s, k, t, st=None):
    st = st or S
    if k <= 0.01: return
    x, y = c
    for sx in (-1, 1):
        st.line(d, [(x, y), (x + sx * 170 * s, y - 40 * s)], DARK, max(5, int(14 * s)), k)
        px, py = x + sx * 170 * s, y - 40 * s
        st.line(d, [(px, py), (px, py - 30 * s)], DARK, max(4, int(10 * s)), k)
        w = 110 * s * abs(math.cos(t * 9 + sx))
        st.box(d, (px - w - 4, py - 42 * s, px + w + 4, py - 30 * s), GREY, None, 6, 0, k, shadow=False)
    st.box(d, (x - 70 * s, y - 30 * s, x + 70 * s, y + 30 * s), SITE, None, int(18 * s), 0, k)
    st.circle(d, (x, y + 44 * s), 18 * s, DARK, None, k=k)

def s_end(d, t, dur):
    T = tl(t, dur)
    k = kin(T, 0.3, 0.6)
    S.pill(d, (W // 2, 230 + drop(T, 0.3, 30)), "NEXT EPISODE", 30, S.ACCENT, k)
    S.text(d, (W // 2, 330), "How does a drone hover", 56, S.TXT, "Bold", "mm", k=kin(T, 0.8, 0.6))
    S.text(d, (W // 2, 400), "and stay steady in the wind?", 44, S.DIM, "Bold", "mm", k=kin(T, 0.8, 0.6))
    drone(d, (W // 2, 660 + 14 * math.sin(t * 2)), 1.3, kin(T, 1.8), t)
    S.text(d, (W // 2, 960), "Subscribe so you don't miss it", 40, S.TXT, "SemiBold", "mm", k=kin(T, 3.0))

SCENES = [("01_hook", s_hook, 12), ("02_cover", s_cover, 12),
          ("03_postcard", s_postcard, 12), ("04_jobs", s_jobs, 12),
          ("05_myth1", s_myth1, 10), ("06_means", s_means, 12), ("07_lookalike", s_lookalike, 12),
          ("08_cert", s_cert, 12), ("09_sign", s_sign, 12), ("10_chain", s_chain, 12), ("11_proof", s_proof, 12),
          ("12_myth2", s_myth2, 10), ("13_samekey", s_samekey, 12), ("14_paint", s_paint, 12), ("15_numbers", s_numbers, 12),
          ("16_oneway", s_oneway, 12),
          ("17_handshake", s_handshake, 12), ("18_sealed", s_sealed, 12),
          ("19_myth3", s_myth3, 10), ("20_seen", s_seen, 12), ("21_endpoint", s_endpoint, 12),
          ("22_scorecard", s_scorecard, 12), ("23_recap", s_recap, 12), ("24_end", s_end, 8)]

NARRATION = {
 "01_hook": "See that little padlock next to a web address? Most people think it means the site is safe. It doesn't, quite. What it really means is this: your browser just agreed a secret key with a computer it has never met, out in the open, in a fraction of a second. So how does that work?",
 "02_cover": "We'll test three common beliefs. Myth one: the padlock means the website is safe. Myth two: to share a secret key, you have to send it, so someone could grab it. Myth three: H T T P S hides everything you do online. True or false? Along the way: certificates, signatures, and the handshake.",
 "03_postcard": "Step one: the problem. When you load a page, your data hops through your Wi-Fi router, your internet provider, and several other networks before it reaches the website. With plain H T T P, it travels like a postcard. Anyone along the way could read it, or even change it.",
 "04_jobs": "So H T T P S has three jobs. Privacy: scramble the data, so only you and the site can read it. Integrity: spot any change made along the way. And authentication: prove you're really talking to the site you asked for, and not an impostor in the middle.",
 "05_myth1": "Step two. Myth one: the padlock means the website is safe. It sounds reasonable. Lots of us were taught to look for the padlock before typing a password. So, true or false?",
 "06_means": "False. The padlock means two things. First, the connection is encrypted. Second, the server proved it has a valid certificate for exactly that web address. That's all. It says nothing about whether the people running the site are honest. Some browsers have even swapped the padlock for a plainer icon, because so many people read it as safe.",
 "07_lookalike": "Here's why that matters. Anyone can get a certificate for a name they control, often for free, in minutes. So a scam site with a look-alike name can show a padlock too. The padlock proves you're connected securely to that name. It's up to you to check that it's the right name.",
 "08_cert": "Step three: certificates. A certificate is like a digital I D card for a website. It holds the site's name, its public key, an expiry date, and the name of the authority that issued it. And it's stamped with that authority's digital signature.",
 "09_sign": "So how does a signature work? The authority has a matched pair of keys. The private key is kept secret, and it's the only thing that can make the signature. The public key is shared with everyone. It can check a signature, but it can never make one. Change a single letter, and the check fails.",
 "10_chain": "But who checks the checker? Your device comes with a built-in list of trusted root authorities. A root signs an intermediate certificate, and the intermediate signs the website's certificate. Your browser follows that chain back to a root it already trusts. It also checks that the name matches, and that it hasn't expired.",
 "11_proof": "There's one more trick. A certificate is public, so anyone could copy it. So during the connection, the server has to sign fresh data with its own private key. An impostor in the middle can copy the certificate, but it doesn't have the private key. It can't make that signature, and your browser shows a warning.",
 "12_myth2": "Step four. Myth two: to share a secret key, you have to send it. And if you send it across the internet, someone could grab it on the way, so encrypting with it would be pointless. True or false?",
 "13_samekey": "First, why do we need a shared key at all? The fast way to scramble data uses one secret key that both sides hold. Lock with it, and unlock with the same key. But you've never met this website. Send the key in the open, and an eavesdropper simply copies it.",
 "14_paint": "False! Here's the trick, with paint. Both sides start with the same public colour: yellow. You secretly add red, and send your orange mix. The site secretly adds blue, and sends its green mix. Then each side adds its own secret colour to the mix it received. Both end up with the same brown. The eavesdropper only saw yellow, orange and green, and you can't unmix paint.",
 "15_numbers": "Computers do the same thing with numbers. Everyone can see five and twenty three. You secretly pick three. Five cubed is one hundred and twenty five. Divide by twenty three, and keep the remainder: ten. You send ten. The site secretly picks seven, and sends seventeen. Now you work out seventeen cubed, and keep the remainder: fourteen. The site works out ten to the power seven: also fourteen. Same secret. Never sent.",
 "16_oneway": "So why can't the eavesdropper do the same? Going forwards is easy. Going backwards, from ten to your secret three, means guess and check. With twenty three, that's instant. But real connections use a cleverer version of this maths, with numbers around seventy seven digits long, and there's no known shortcut. And it's a fresh secret for every connection.",
 "17_handshake": "Step five: the handshake. Here's how it all fits together in modern T L S, the protocol behind H T T P S. Your browser says hello, and sends its half of the key exchange. The server replies with its half, its certificate, and a signature proving it holds the private key. Your browser checks them, and both sides work out the same secret. All in one round trip.",
 "18_sealed": "From then on, both sides switch to a fast cipher, using keys made from that shared secret. Every chunk of data is scrambled, and sealed with a tag, like a tamper-proof sticker. If anyone changes even one bit along the way, the tag won't match, and the chunk is thrown away.",
 "19_myth3": "Step six. Myth three: H T T P S hides everything you do online. Your passwords, your pages, even which websites you visit. Nobody on the network can see any of it. True or false?",
 "20_seen": "False. H T T P S hides what's inside: the pages, what you type, your passwords and cookies, and the rest of the address after the site name. But the site name itself is usually still visible to your network, along with I P addresses, the times you connect, and roughly how much data moves.",
 "21_endpoint": "And remember: H T T P S protects the journey, not the destination. The website at the other end decrypts everything you send. That's the whole point. So the padlock can't tell you whether the site will look after your data. That part is about trusting who you're talking to.",
 "22_scorecard": "So, the scorecard. Myth one: false. The padlock means encrypted, and the name was proven, not that the site is honest. Myth two: false. Key exchange makes a shared secret that's never sent. Myth three: false. The contents are hidden, but which site you visit usually isn't.",
 "23_recap": "Let's recap! Your data crosses many networks, so H T T P S scrambles it, checks it, and proves who's on the other end. Certificates and signatures prove the name. Key exchange makes a shared secret in public. And a fast cipher seals every message. Just check the name before you trust it.",
 "24_end": "Next episode: how does a drone hover and stay steady in the wind? Subscribe so you don't miss it!",
}
OUTPUT = "how_https_padlock_works_ep57_narrated.mp4"

def render(name, fn, dur): S.render_to("ep57", name, fn, dur)

if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(S.preview("ep57", SCENES))
