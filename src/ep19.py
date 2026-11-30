"""Tech 101, episode 19: How does a web page actually reach you? (packets, routers and DNS)
Style: blueprint. Format: what-happens-if (follow one press of Enter through the whole system)."""
import math, sys
from PIL import Image, ImageDraw
import style
from style import clamp, ease, prog, mix

S = style.get("blueprint")
W, H, FPS = S.W, S.H, S.FPS
VOICE, SPEED, LANG = S.VOICE, S.SPEED, S.LANG
BG, PANEL, LINE, TXT, DIM = S.BG, S.PANEL, S.LINE, S.TXT, S.DIM
CYAN, AMBER, GREEN, RED, PURPLE, BLUE = S.ACCENT, S.HILITE, S.GOOD, S.BAD, S.EXTRA, S.BLUE
F = S.fade

# one colour per idea, used the same way in every scene
YOU = AMBER        # your laptop / browser
NET = CYAN         # routers, links, packets
DNSC = PURPLE      # name lookups
SRV = GREEN        # the web server
SEC = BLUE         # encryption

# ---------------- timing ----------------
BASE = 10.0
def tl(t, dur): return t * BASE / max(dur, 1e-6)          # scene clock: 0..10 whatever the real length
def kin(T, a, d=0.5): return prog(T, a, a + d)

# ---------------- drawing helpers ----------------
def dot(d, x, y, r, col, k=1.0):
    if k > 0.01: d.ellipse([x - r, y - r, x + r, y + r], fill=F(col, k))

def ring(d, x, y, r, col, k=1.0, width=4):
    if k > 0.01 and r > 1: d.ellipse([x - r, y - r, x + r, y + r], outline=F(col, k), width=width)

def dashed(d, a, b, col, k=1.0, width=3, on=14, off=10):
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    if L == 0 or k <= 0.01: return
    ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
    s = 0.0
    while s < L:
        e = min(L, s + on)
        d.line([a[0] + ux * s, a[1] + uy * s, a[0] + ux * e, a[1] + uy * e], fill=F(col, k), width=width)
        s += on + off

def lerp(a, b, u): return (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u)

def along(pts, u):
    """Point a fraction u (0..1) along a polyline."""
    u = clamp(u)
    seg = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts[:-1], pts[1:])]
    target = sum(seg) * u
    for (a, b), L in zip(zip(pts[:-1], pts[1:]), seg):
        if target <= L: return lerp(a, b, target / L if L else 0)
        target -= L
    return pts[-1]

def laptop(d, x, y, s=1.0, k=1.0, url="", cursor=False, col=YOU):
    """Generic laptop; (x, y) = bottom centre of the base."""
    if k <= 0.01: return
    w, h = 320 * s, 200 * s
    d.rounded_rectangle([x - w / 2, y - h - 14 * s, x + w / 2, y - 14 * s], int(12 * s), fill=F(PANEL, k), outline=F(col, k), width=4)
    d.polygon([(x - w / 2 - 30 * s, y), (x + w / 2 + 30 * s, y), (x + w / 2 + 8 * s, y - 14 * s), (x - w / 2 - 8 * s, y - 14 * s)],
              fill=F(mix(PANEL, col, 0.35), k))
    bx0, by0 = x - w / 2 + 18 * s, y - h + 6 * s
    d.rounded_rectangle([bx0, by0, x + w / 2 - 18 * s, by0 + 34 * s], int(10 * s), fill=F(BG, k), outline=F(LINE, k), width=2)
    if url:
        S.text(d, (bx0 + 14 * s, by0 + 17 * s), url + ("|" if cursor else ""), int(22 * s), TXT, "Medium", "lm", mono=True, k=k)
    for i in range(3):
        yy = by0 + 58 * s + i * 30 * s
        d.rounded_rectangle([bx0, yy, bx0 + (230 - 50 * i) * s, yy + 14 * s], int(6 * s), fill=F(mix(PANEL, DIM, 0.35), k))

def server(d, x, y, s=1.0, col=SRV, k=1.0, units=3, blink=0.0):
    """Rack server; (x, y) = top centre."""
    if k <= 0.01: return
    w, uh = 170 * s, 52 * s
    for i in range(units):
        y0 = y + i * (uh + 8 * s)
        d.rounded_rectangle([x - w / 2, y0, x + w / 2, y0 + uh], int(8 * s), fill=F(PANEL, k), outline=F(col, k), width=3)
        for j in range(4):
            d.line([x - w / 2 + 20 * s + j * 16 * s, y0 + 14 * s, x - w / 2 + 20 * s + j * 16 * s, y0 + uh - 14 * s],
                   fill=F(LINE, k), width=3)
        on = (int(blink * 6 + i * 2) % 3) != 0
        dot(d, x + w / 2 - 26 * s, y0 + uh / 2, 7 * s, col if on else mix(BG, col, 0.3), k)

def router(d, x, y, r=46, col=NET, k=1.0, label=None, lsize=26, hot=0.0):
    """Router node: a disc with four arrows (two in, two out)."""
    if k <= 0.01: return
    fill = mix(PANEL, col, 0.35 * clamp(hot))
    d.ellipse([x - r, y - r, x + r, y + r], fill=F(fill, k), outline=F(col, k), width=4)
    a = r * 0.62
    w = max(3, int(r / 12))
    S.arrow(d, (x - a, y - a * 0.35), (x - 6, y - a * 0.35), col, w, k)
    S.arrow(d, (x + a, y + a * 0.35), (x + 6, y + a * 0.35), col, w, k)
    S.arrow(d, (x - a * 0.35, y - 6), (x - a * 0.35, y - a), col, w, k)
    S.arrow(d, (x + a * 0.35, y + 6), (x + a * 0.35, y + a), col, w, k)
    if label: S.text(d, (x, y + r + 26), label, lsize, col, "Bold", "mm", k=k)

def packet(d, x, y, col=NET, k=1.0, label="", s=1.0):
    """An envelope-shaped packet centred on (x, y)."""
    if k <= 0.01: return
    w, h = 64 * s, 42 * s
    d.rectangle([x - w / 2, y - h / 2, x + w / 2, y + h / 2], fill=F(mix(BG, col, 0.35), k), outline=F(col, k), width=3)
    d.line([(x - w / 2, y - h / 2), (x, y + 2 * s), (x + w / 2, y - h / 2)], fill=F(col, k), width=3)
    if label: S.text(d, (x, y + h / 2 + 20 * s), label, int(24 * s), col, "Bold", "mm", mono=True, k=k)

def nameserver(d, x, y, label, sub, col=DNSC, k=1.0, w=420):
    S.box(d, (x - w / 2, y - 60, x + w / 2, y + 60), PANEL, col, 16, 3, k)
    S.text(d, (x, y - 18), label, 34, col, "Bold", "mm", k=k)
    S.text(d, (x, y + 24), sub, 24, TXT, "Medium", "mm", k=k)

def padlock(d, x, y, s=1.0, col=SEC, k=1.0, open_=0.0):
    if k <= 0.01: return
    w, h = 70 * s, 56 * s
    lift = 18 * s * clamp(open_)
    d.arc([x - 24 * s, y - h / 2 - 44 * s - lift, x + 24 * s, y - h / 2 + 8 * s - lift], 180, 360, fill=F(col, k), width=int(8 * s))
    d.line([x - 24 * s, y - h / 2 - 18 * s - lift, x - 24 * s, y - h / 2 - lift + 2], fill=F(col, k), width=int(8 * s))
    d.line([x + 24 * s, y - h / 2 - 18 * s - lift, x + 24 * s, y - h / 2 + 2], fill=F(col, k), width=int(8 * s))
    d.rounded_rectangle([x - w / 2, y - h / 2, x + w / 2, y + h / 2], int(8 * s), fill=F(col, k))
    dot(d, x, y - 4 * s, 7 * s, BG, k)
    d.line([x, y, x, y + 14 * s], fill=F(BG, k), width=int(5 * s))

def cross(d, x, y, r, col=RED, k=1.0, width=7):
    if k <= 0.01: return
    d.line([x - r, y - r, x + r, y + r], fill=F(col, k), width=width)
    d.line([x - r, y + r, x + r, y - r], fill=F(col, k), width=width)

def tick(d, x, y, r, col=GREEN, k=1.0, width=7):
    if k <= 0.01: return
    d.line([(x - r, y), (x - r * 0.3, y + r * 0.7), (x + r, y - r * 0.7)], fill=F(col, k), width=width, joint="curve")

def file_icon(d, x, y, label, col, k=1.0, s=1.0):
    """A page icon with a folded corner, centred on (x, y)."""
    if k <= 0.01: return
    w, h, f = 70 * s, 90 * s, 18 * s
    pts = [(x - w / 2, y - h / 2), (x + w / 2 - f, y - h / 2), (x + w / 2, y - h / 2 + f), (x + w / 2, y + h / 2), (x - w / 2, y + h / 2)]
    d.polygon(pts, fill=F(PANEL, k), outline=F(col, k))
    d.line(pts + [pts[0]], fill=F(col, k), width=3)
    S.text(d, (x, y + 6 * s), label, int(22 * s), col, "Bold", "mm", mono=True, k=k)

# A small "internet": routers between your home (left) and the server (right)
MESH = {"A": (560, 430), "B": (560, 700), "C": (860, 330), "D": (860, 560), "E": (860, 790),
        "F": (1160, 420), "G": (1160, 690), "H": (1420, 540)}
EDGES = [("A", "C"), ("A", "D"), ("B", "D"), ("B", "E"), ("C", "D"), ("D", "E"), ("C", "F"), ("D", "F"), ("D", "G"),
         ("E", "G"), ("F", "G"), ("F", "H"), ("G", "H")]
HOME, FAR = (300, 565), (1660, 565)

def mesh(d, k, hot=(), dead=(), r=40):
    for a, b in EDGES:
        col = mix(BG, NET, 0.45)
        if a in dead or b in dead: col = mix(BG, RED, 0.3)
        d.line([MESH[a], MESH[b]], fill=F(col, k), width=4)
    for n in ("A", "B"): d.line([HOME, MESH[n]], fill=F(mix(BG, NET, 0.45), k), width=4)
    d.line([MESH["H"], FAR], fill=F(mix(BG, NET, 0.45), k), width=4)
    for n, (x, y) in MESH.items():
        router(d, x, y, r, RED if n in dead else NET, k, hot=1.0 if n in hot else 0.0)

def route_pts(names): return [HOME] + [MESH[n] for n in names] + [FAR]

# ---------------- chapter 0 ----------------
def s_hook(d, t, dur):
    T = tl(t, dur)
    url = "example.com"
    n = int(len(url) * clamp((T - 0.3) / 1.6))
    kk = kin(T, 2.0)
    S.box(d, (150, 760, 410, 830), PANEL, YOU, 12, 3, kk)
    S.text(d, (280, 795), "Enter ⏎", 34, YOU, "Bold", "mm", k=kk)
    km = kin(T, 2.6, 0.8)
    mesh(d, km, r=34)
    server(d, FAR[0], 470, 0.75, SRV, km, blink=T)
    S.text(d, (FAR[0], 700), "web server", 28, SRV, "Bold", "mm", k=km)
    d.rectangle([90, 470, 430, 720], fill=BG)
    laptop(d, HOME[0] - 20, 690, 0.9, kin(T, 0.1), url[:n], cursor=T < 2.4)
    for i, names in enumerate((("A", "C", "F", "H"), ("B", "E", "G", "H"), ("A", "D", "G", "H"))):
        u = (T - 3.4 - i * 0.5) / 2.2
        if 0 < u < 1:
            x, y = along(route_pts(names), u)
            packet(d, x, y, NET, 1.0, s=0.7)
    kq = kin(T, 6.0)
    S.text(d, (W // 2, 230), "Under a second. Dozens of machines.", 50, TXT, "Bold", "mm", k=kq)
    S.chrome(d, "", "", "You type a web address and press Enter. Before the page appears, your request crosses a chain of machines. Let's follow it.", t, dur)

def s_cover(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "", "Here's what we'll cover", "We'll follow one press of Enter: the name, the packets, the route, the connection, the request, and the page.", t, dur)
    items = [("1", "The name", "turning example.com into a number", DNSC), ("2", "Packets", "chopping data into envelopes", NET),
             ("3", "The route", "router to router across the world", BLUE), ("4", "The connection", "a handshake, then encryption", SEC),
             ("5", "The request", "asking the server for the page", SRV), ("6", "The page", "from bytes to pixels", YOU)]
    for i, (num, a, b, c) in enumerate(items):
        kk = kin(T, 0.6 + i * 0.7)
        col, row = i % 2, i // 2
        x, y = 200 + col * 800, 270 + row * 175
        S.box(d, (x, y, x + 720, y + 135), PANEL, c, 16, 3, kk)
        dot(d, x + 61, y + 67, 35, c, kk)
        S.text(d, (x + 61, y + 67), num, 38, BG, "Bold", "mm", k=kk)
        S.text(d, (x + 130, y + 48), a, 40, TXT, "Bold", "lm", k=kk)
        S.text(d, (x + 130, y + 96), b, 28, DIM, "Medium", "lm", k=kk)

# ---------------- chapter 1: the name ----------------
def s_names(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 1 · THE NAME", "Computers route by number", "Names are for people. The network delivers to IP addresses, so first the name has to become a number.", t, dur)
    k = kin(T, 0.3)
    S.box(d, (160, 300, 700, 420), PANEL, YOU, 16, 3, k)
    S.text(d, (430, 360), "example.com", 52, YOU, "Bold", "mm", mono=True, k=k)
    S.text(d, (430, 455), "a name: easy for people", 28, DIM, "Medium", "mm", k=k)
    ka = kin(T, 1.4)
    S.arrow(d, (730, 360), (1010, 360), DNSC, 6, ka)
    S.text(d, (870, 320), "look it up", 30, DNSC, "Bold", "mm", k=ka)
    kb = kin(T, 2.2)
    S.box(d, (1040, 300, 1760, 420), PANEL, NET, 16, 3, kb)
    S.text(d, (1400, 360), "203.0.113.7", 52, NET, "Bold", "mm", mono=True, k=kb)
    S.text(d, (1400, 455), "an address: what routers use", 28, DIM, "Medium", "mm", k=kb)
    S.pill(d, (1400, 520), "example address", 24, DIM, kin(T, 2.8))
    kc = kin(T, 4.0)
    S.box(d, (160, 620, 920, 800), PANEL, LINE, 16, 3, kc)
    S.text(d, (200, 665), "IP version 4", 32, NET, "Bold", "lm", k=kc)
    S.text(d, (200, 715), "four numbers, each 0 to 255", 28, TXT, "Medium", "lm", k=kc)
    S.text(d, (200, 760), "about 4.3 billion addresses", 28, TXT, "Medium", "lm", k=kc)
    kd = kin(T, 5.2)
    S.box(d, (1000, 620, 1760, 800), PANEL, LINE, 16, 3, kd)
    S.text(d, (1040, 665), "IP version 6", 32, PURPLE, "Bold", "lm", k=kd)
    S.text(d, (1040, 715), "much longer addresses, in hex", 28, TXT, "Medium", "lm", k=kd)
    S.text(d, (1040, 760), "2001:db8::7", 28, TXT, "Medium", "lm", mono=True, k=kd)

def s_cache(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 1 · THE NAME", "First, check what you already know", "The browser and the operating system each keep a short memory of recent lookups. If the answer is there, no question is needed.", t, dur)
    laptop(d, 300, 700, 0.85, kin(T, 0.2), "example.com")
    rows = [("browser's memory", "visited recently?", 1.0), ("operating system's memory", "any app asked recently?", 2.6),
            ("ask a resolver", "a DNS server on the network", 4.2)]
    for i, (a, b, st) in enumerate(rows):
        kk = kin(T, st)
        y = 290 + i * 170
        col = DNSC if i == 2 else LINE
        S.box(d, (720, y, 1480, y + 130), PANEL, col, 16, 3, kk)
        S.text(d, (760, y + 45), a, 36, TXT if i < 2 else DNSC, "Bold", "lm", k=kk)
        S.text(d, (760, y + 92), b, 28, DIM, "Medium", "lm", k=kk)
        if i < 2:
            cross(d, 1560, y + 65, 26, RED, kin(T, st + 0.9))
            S.text(d, (1610, y + 65), "not found", 28, RED, "Bold", "lm", k=kin(T, st + 0.9))
        if i > 0: S.arrow(d, (1100, y - 38), (1100, y - 4), DIM, 4, kk)
    S.arrow(d, (480, 560), (700, 360), DIM, 5, kin(T, 0.8))
    S.text(d, (1100, 820), "(this time, nothing is remembered)", 26, DIM, "Medium", "mm", k=kin(T, 5.6))

def s_dns(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 1 · THE NAME", "The resolver asks around", "The resolver asks a root server, then a dot com server, then example.com's own name server, which gives the answer.", t, dur)
    k = kin(T, 0.2)
    RX, RY = 640, 560
    laptop(d, 210, 680, 0.6, k, "example.com")
    S.box(d, (RX - 170, RY - 70, RX + 170, RY + 70), PANEL, DNSC, 16, 4, k)
    S.text(d, (RX, RY - 20), "resolver", 36, DNSC, "Bold", "mm", k=k)
    S.text(d, (RX, RY + 26), "does the legwork", 24, TXT, "Medium", "mm", k=k)
    S.arrow(d, (330, 560), (RX - 180, RY - 10), YOU, 5, kin(T, 0.5))
    NS = [(1400, 300, "root server", "knows who runs .com"), (1400, 535, ".com server", "knows who runs example.com"),
          (1400, 770, "example.com's server", "knows the address")]
    for i, (x, y, a, b) in enumerate(NS):
        nameserver(d, x, y, a, b, DNSC if i < 2 else GREEN, kin(T, 0.8 + i * 0.3), 460)
    replies = ["ask the .com servers", "ask example.com's server", "203.0.113.7"]
    for i, (x, y, _, _) in enumerate(NS):
        st = 1.6 + i * 1.6
        a = (RX + 175, RY - 18 + i * 18)
        b = (x - 235, y - 16)
        ka = kin(T, st, 0.6)
        if ka > 0:
            S.arrow(d, a, lerp(a, b, ka), DIM, 4, 1.0)
            S.text(d, (lerp(a, b, 0.5)[0] - 10, lerp(a, b, 0.5)[1] - 26), f"{i + 1}", 26, DIM, "Bold", "mm", k=ka)
        kr = kin(T, st + 0.8, 0.6)
        if kr > 0:
            b2, a2 = (x - 235, y + 16), (RX + 175, RY + 2 + i * 18)
            col = GREEN if i == 2 else DNSC
            S.arrow(d, b2, lerp(b2, a2, kr), col, 4, 1.0)
            S.pill(d, (1400, y + 88), "reply: " + replies[i], 22, col, kin(T, st + 1.2))
    kf = kin(T, 7.0)
    S.arrow(d, (RX - 180, RY + 40), (340, 640), GREEN, 5, kf)
    S.text(d, (300, 780), "203.0.113.7", 32, GREEN, "Bold", "mm", mono=True, k=kf)

def s_ttl(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 1 · THE NAME", "Remember it, for a while", "Every answer comes with a time to live. Until it runs out, the answer is reused, so most lookups never leave your network.", t, dur)
    k = kin(T, 0.3)
    S.box(d, (220, 300, 1100, 470), PANEL, GREEN, 16, 3, k)
    S.text(d, (260, 350), "example.com", 40, TXT, "Bold", "lm", mono=True, k=k)
    S.text(d, (260, 420), "→ 203.0.113.7", 40, GREEN, "Bold", "lm", mono=True, k=k)
    left = max(0, 3600 - int(max(0, T - 1.0) * 37))
    kt = kin(T, 1.0)
    S.box(d, (1180, 300, 1700, 470), PANEL, AMBER, 16, 3, kt)
    S.text(d, (1440, 345), "time to live", 30, AMBER, "Bold", "mm", k=kt)
    S.text(d, (1440, 415), f"{left:,} s", 50, AMBER, "Bold", "mm", mono=True, k=kt)
    S.pill(d, (1440, 520), "example value", 24, DIM, kin(T, 1.4))
    kk = kin(T, 3.0)
    S.text(d, (220, 620), "next visit, before it expires:", 34, TXT, "Bold", "lm", k=kk)
    S.text(d, (220, 680), "answered from memory, almost instantly", 34, GREEN, "Bold", "lm", k=kin(T, 3.6))
    kj = kin(T, 5.0)
    S.text(d, (220, 770), "after it expires: ask again, in case the address changed", 30, DIM, "Medium", "lm", k=kj)

# ---------------- chapter 2: packets ----------------
def s_packets(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 2 · PACKETS", "Data travels in small pieces", "Everything sent on the internet is cut into packets. On a typical network, each one carries at most about 1,500 bytes.", t, dur)
    k = kin(T, 0.3)
    x0, x1, y = 220, 1700, 380
    split = kin(T, 1.6, 1.4)
    n = 8
    seg = (x1 - x0) / n
    for i in range(n):
        gap = 26 * split
        a = x0 + i * seg + gap / 2
        b = x0 + (i + 1) * seg - gap / 2
        yy = y + (i % 2) * 0 + 140 * kin(T, 3.4 + i * 0.12, 0.5)
        S.box(d, (a, yy - 40, b, yy + 40), mix(BG, NET, 0.25), NET, 8, 3, k)
        if split > 0.5:
            S.text(d, ((a + b) / 2, yy), f"#{i + 1}", 32, TXT, "Bold", "mm", mono=True, k=kin(T, 2.6))
    S.text(d, (x0, 300), "one web page: many thousands of bytes", 30, DIM, "Bold", "lm", k=k)
    kk = kin(T, 4.8)
    S.text(d, (W // 2, 640), "numbered, so they can be put back in order", 34, GREEN, "Bold", "mm", k=kk)
    kj = kin(T, 5.8)
    S.text(d, (W // 2, 720), "lost one? resend just that piece", 34, AMBER, "Bold", "mm", k=kj)
    S.text(d, (W // 2, 790), "(sizes not to scale)", 24, DIM, "Medium", "mm", k=kj)

def s_layers(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 2 · PACKETS", "Envelopes inside envelopes", "Each layer adds a label: the hop to your router, IP addresses, TCP numbering, encryption, then the request.", t, dur)
    layers = [("Wi-Fi or Ethernet frame", "to: your home router, the next hop only", DIM),
              ("IP packet", "from 192.0.2.10  to 203.0.113.7", NET),
              ("TCP segment", "port 443 · piece number 1", BLUE),
              ("TLS record", "encrypted: unreadable on the way", SEC),
              ("HTTP request", "GET /  Host: example.com", SRV)]
    x0, y0, x1, y1 = 200, 260, 1720, 850
    for i, (a, b, c) in enumerate(layers):
        kk = kin(T, 0.4 + i * 1.1)
        pad = i * 56
        S.box(d, (x0 + pad * 1.6, y0 + pad, x1 - pad * 1.6, y1 - pad * 0.0 - 30 - i * 30), mix(BG, PANEL, 0.6 + 0.08 * i), c, 14, 3, kk)
        S.text(d, (x0 + pad * 1.6 + 28, y0 + pad + 26), a, 30, c, "Bold", "lm", k=kk)
        S.text(d, (x1 - pad * 1.6 - 28, y0 + pad + 26), b, 24, TXT, "Medium", "rm", mono=True, k=kk)
    S.pill(d, (W // 2, 700), "example addresses", 24, DIM, kin(T, 6.2))

# ---------------- chapter 3: the route ----------------
def s_nat(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 3 · THE ROUTE", "Leaving home: one shared address", "At home, devices get private addresses. Your router swaps in its one public address on the way out, and remembers who asked.", t, dur)
    k = kin(T, 0.2)
    devs = [("laptop", "192.168.1.10", 330), ("phone", "192.168.1.11", 520), ("TV", "192.168.1.12", 710)]
    for i, (a, ip, y) in enumerate(devs):
        kk = kin(T, 0.3 + i * 0.3)
        S.box(d, (150, y - 60, 560, y + 60), PANEL, YOU if i == 0 else LINE, 14, 3, kk)
        S.text(d, (180, y - 20), a, 30, YOU if i == 0 else TXT, "Bold", "lm", k=kk)
        S.text(d, (180, y + 24), ip, 28, DIM, "Medium", "lm", mono=True, k=kk)
        d.line([560, y, 760, 520], fill=F(LINE, kk), width=3)
    router(d, 860, 520, 90, NET, kin(T, 1.0))
    S.text(d, (860, 650), "home router", 30, NET, "Bold", "mm", k=kin(T, 1.0))
    kp = kin(T, 2.0)
    S.arrow(d, (960, 520), (1300, 520), NET, 6, kp)
    S.box(d, (1320, 440, 1780, 600), PANEL, NET, 14, 3, kp)
    S.text(d, (1550, 485), "public address", 30, NET, "Bold", "mm", k=kp)
    S.text(d, (1550, 545), "198.51.100.23", 36, TXT, "Bold", "mm", mono=True, k=kp)
    # the packet's "from" label being rewritten
    u = clamp((T - 3.0) / 2.6)
    if 0 < u < 1:
        x = 560 + 740 * u
        y = 330 + (520 - 330) * min(1, u * 2.2)
        packet(d, x, y - 4, NET, 1.0, s=0.9)
        S.text(d, (x, y - 60), "from 192.168.1.10" if x < 860 else "from 198.51.100.23", 24, YOU if x < 860 else NET, "Bold", "mm", mono=True)
    kt = kin(T, 5.4)
    S.box(d, (1000, 700, 1780, 840), PANEL, AMBER, 14, 3, kt)
    S.text(d, (1040, 740), "router's table", 28, AMBER, "Bold", "lm", k=kt)
    S.text(d, (1040, 795), "outgoing port 50123 → laptop", 28, TXT, "Medium", "lm", mono=True, k=kt)
    S.pill(d, (1550, 640), "example addresses", 22, DIM, kin(T, 2.4))

def s_router(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 3 · THE ROUTE", "Every router asks one question", "Where does this go next? It looks up the destination in its table, and the most specific matching entry picks the exit.", t, dur)
    k = kin(T, 0.2)
    cx, cy = 520, 560
    router(d, cx, cy, 110, NET, k, hot=kin(T, 2.0))
    ports = [(1, (cx, cy - 250)), (2, (cx + 280, cy)), (3, (cx, cy + 250))]
    for p, (x, y) in ports:
        d.line([(cx, cy), (x, y)], fill=F(mix(BG, NET, 0.4), k), width=4)
        S.box(d, (x - 50, y - 30, x + 50, y + 30), PANEL, LINE, 10, 3, k)
        S.text(d, (x, y), f"exit {p}", 24, TXT, "Bold", "mm", k=k)
    u = clamp((T - 0.8) / 1.2)
    packet(d, 120 + (cx - 230 - 120) * u, cy, NET, kin(T, 0.6), "to 203.0.113.7", 1.0)
    rows = [("203.0.113.0/24", "exit 3", True), ("203.0.0.0/16", "exit 2", False), ("everything else", "exit 1 (upstream)", False)]
    S.text(d, (1000, 290), "forwarding table", 32, AMBER, "Bold", "lm", k=kin(T, 1.6))
    for i, (a, b, best) in enumerate(rows):
        kk = kin(T, 1.8 + i * 0.4)
        y = 340 + i * 110
        hot = best and T > 4.0
        S.box(d, (1000, y, 1780, y + 90), mix(PANEL, GREEN, 0.18) if hot else PANEL, GREEN if hot else LINE, 12, 3, kk)
        S.text(d, (1030, y + 45), a, 30, TXT, "Bold", "lm", mono=True, k=kk)
        S.text(d, (1750, y + 45), b, 28, GREEN if hot else DIM, "Bold", "rm", k=kk)
    S.text(d, (1000, 700), "two entries match; the longer prefix is more specific", 26, DIM, "Medium", "lm", k=kin(T, 4.4))
    kx = kin(T, 5.2)
    u2 = clamp((T - 5.2) / 1.4)
    if u2 > 0:
        packet(d, cx + 70, cy + 120 + 50 * u2, GREEN, 1.0, s=0.9)
    S.pill(d, (1390, 790), "example table", 22, DIM, kx)

def s_hops(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 3 · THE ROUTE", "Hop by hop, with a countdown", "Each router knows only the next step, and lowers the hop limit by one. At zero the packet is dropped, so it can't loop forever.", t, dur)
    k = kin(T, 0.2)
    xs = [260 + i * 280 for i in range(6)]
    y = 480
    laptop(d, 120, y + 90, 0.42, k)
    for i, x in enumerate(xs[:-1]):
        router(d, x + 120, y, 48, NET, k, f"hop {i + 1}", 26)
    server(d, xs[-1] + 120, y - 90, 0.7, SRV, k, blink=T)
    pts = [(150, y)] + [(x + 120, y) for x in xs[:-1]] + [(xs[-1] + 120, y)]
    for a, b in zip(pts[:-1], pts[1:]):
        d.line([(a[0] + 50, a[1]), (b[0] - 50, b[1])], fill=F(mix(BG, NET, 0.4), k), width=4)
    u = clamp((T - 1.0) / 5.5)
    px, py = along(pts, u)
    hops = int(clamp((px - 160) / (xs[-1] - 140)) * 5 + 0.0001) if px < xs[-1] + 120 else 5
    hops = sum(1 for x in xs[:-1] if px > x + 120 + 10)
    packet(d, px, py - 150, NET, kin(T, 0.8), s=1.0)
    S.text(d, (px, py - 205), f"hop limit {64 - hops}", 28, AMBER, "Bold", "mm", mono=True, k=kin(T, 0.8))
    kk = kin(T, 6.6)
    S.box(d, (260, 680, 1660, 800), PANEL, AMBER, 14, 3, kk)
    S.text(d, (960, 720), "the sender sets a starting value (64 is common)", 30, TXT, "Medium", "mm", k=kk)
    S.text(d, (960, 765), "each router subtracts 1 · at 0 the packet is discarded", 30, AMBER, "Bold", "mm", k=kk)

def s_paths(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 3 · THE ROUTE", "No single fixed path", "Routers keep sharing what they can reach. If a link or router fails, traffic is sent around it, usually within moments.", t, dur)
    dead = ("D",) if T > 4.0 else ()
    k = kin(T, 0.2)
    mesh(d, k, dead=dead)
    laptop(d, HOME[0] - 60, HOME[1] + 70, 0.5, k)
    server(d, FAR[0] + 30, HOME[1] - 90, 0.6, SRV, k, blink=T)
    if T < 4.0:
        u = ((T - 0.8) % 1.6) / 1.6
        x, y = along(route_pts(("A", "D", "G", "H")), u)
        packet(d, x, y, NET, kin(T, 0.8), s=0.7)
        S.text(d, (W // 2, 250), "usual route through the middle", 30, NET, "Bold", "mm", k=kin(T, 1.0))
    else:
        cross(d, MESH["D"][0], MESH["D"][1], 40, RED, kin(T, 4.0))
        S.text(d, (MESH["D"][0] + 60, MESH["D"][1] - 50), "fails", 30, RED, "Bold", "lm", k=kin(T, 4.0))
        if T > 5.2:
            u = ((T - 5.2) % 1.8) / 1.8
            x, y = along(route_pts(("A", "C", "F", "H")), u)
            packet(d, x, y, GREEN, 1.0, s=0.7)
            S.text(d, (W // 2, 250), "traffic flows around it", 30, GREEN, "Bold", "mm", k=kin(T, 5.2))

def s_fibre(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 3 · THE ROUTE", "Light in glass", "Long links are optical fibre. Light in glass covers about 200,000 km per second: about 5 ms per 1,000 km.", t, dur)
    k = kin(T, 0.2)
    # a fibre: core and cladding with a zig-zag ray
    x0, x1, yc = 160, 1760, 360
    d.rounded_rectangle([x0, yc - 70, x1, yc + 70], 70, fill=F(mix(BG, BLUE, 0.15), k), outline=F(BLUE, k), width=3)
    d.rectangle([x0 + 40, yc - 32, x1 - 40, yc + 32], fill=F(mix(BG, CYAN, 0.18), k))
    S.text(d, (x0 + 20, yc - 100), "glass fibre (core + cladding)", 26, BLUE, "Bold", "lm", k=k)
    u = clamp((T - 0.8) / 3.0)
    pts = []
    n = 14
    for i in range(n + 1):
        pts.append((x0 + 40 + (x1 - x0 - 80) * i / n, yc + (28 if i % 2 else -28)))
    part = pts[:max(2, int(len(pts) * u) + 1)]
    if u > 0:
        d.line(part, fill=F(AMBER, k), width=4)
        dot(d, part[-1][0], part[-1][1], 9, AMBER, k)
    S.text(d, (x1, yc + 110), "light bounces along the core", 26, AMBER, "Bold", "rm", k=kin(T, 2.0))
    rows = [("100 km", 0.5, "0.5 ms"), ("1,000 km", 5, "5 ms"), ("10,000 km", 50, "50 ms")]
    for i, (a, v, lab) in enumerate(rows):
        kk = kin(T, 4.0 + i * 0.7)
        y = 560 + i * 90
        S.text(d, (420, y), a, 34, TXT, "Bold", "rm", mono=True, k=kk)
        wbar = 20 + 1000 * (v / 50) * kk
        d.rounded_rectangle([450, y - 24, 450 + wbar, y + 24], 10, fill=F(mix(BG, CYAN, 0.7), kk))
        S.text(d, (470 + wbar, y), lab, 32, CYAN, "Bold", "lm", mono=True, k=kk)
    S.text(d, (1780, 830), "(one way, fibre only; routers add a little more)", 24, DIM, "Medium", "rm", k=kin(T, 6.2))

# ---------------- chapter 4: the connection ----------------
LX, RX2 = 300, 1300
def ladder(d, k, top=270, bot=840, lab_l="your laptop", lab_r="web server"):
    S.text(d, (LX, top), lab_l, 32, YOU, "Bold", "mm", k=k)
    S.text(d, (RX2, top), lab_r, 32, SRV, "Bold", "mm", k=k)
    d.line([LX, top + 30, LX, bot], fill=F(YOU, k), width=4)
    d.line([RX2, top + 30, RX2, bot], fill=F(SRV, k), width=4)
    S.text(d, (LX - 40, bot - 10), "time ↓", 24, DIM, "Bold", "rm", k=k)

def msg(d, T, st, y0, y1, right, label, col, k=1.0, lab_side=0):
    a = (LX, y0) if right else (RX2, y0)
    b = (RX2, y1) if right else (LX, y1)
    u = kin(T, st, 0.7)
    if u <= 0: return
    S.arrow(d, a, lerp(a, b, u), col, 5, k)
    m = lerp(a, b, 0.5)
    S.text(d, (m[0], m[1] - 30 + lab_side), label, 30, col, "Bold", "mm", mono=True, k=kin(T, st + 0.3))

def s_handshake(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 4 · THE CONNECTION", "A three-way handshake", "TCP starts with a handshake: a SYN, a SYN-ACK back, then an ACK. Now both sides agree where their numbering starts.", t, dur)
    k = kin(T, 0.2)
    ladder(d, k)
    msg(d, T, 1.0, 340, 440, True, "SYN", YOU)
    msg(d, T, 2.6, 480, 580, False, "SYN-ACK", SRV)
    msg(d, T, 4.2, 620, 720, True, "ACK", YOU)
    notes = [(390, "let's talk; my numbers start here", YOU, 1.6), (530, "got it; mine start here", SRV, 3.2), (670, "got yours too", YOU, 4.8)]
    for y, s, c, st in notes:
        S.text(d, (RX2 + 40, y), s, 26, c, "Medium", "lm", k=kin(T, st))
    kk = kin(T, 5.8)
    S.box(d, (LX + 60, 770, RX2 - 60, 840), PANEL, GREEN, 14, 3, kk)
    S.text(d, ((LX + RX2) / 2, 805), "connected: one round trip spent", 30, GREEN, "Bold", "mm", k=kk)

def s_reliable(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 4 · THE CONNECTION", "Numbered, checked, resent", "The receiver acknowledges what arrives. A piece that goes missing is sent again, and pieces are put back in order.", t, dur)
    k = kin(T, 0.2)
    S.text(d, (220, 300), "sent", 32, SRV, "Bold", "lm", k=k)
    S.text(d, (220, 640), "received", 32, YOU, "Bold", "lm", k=k)
    for i in range(6):
        x = 440 + i * 200
        kk = kin(T, 0.4 + i * 0.25)
        S.box(d, (x - 70, 270, x + 70, 340), mix(BG, NET, 0.25), NET, 8, 3, kk)
        S.text(d, (x, 305), f"#{i + 1}", 30, TXT, "Bold", "mm", mono=True, k=kk)
        if i == 3:
            u = kin(T, 1.4 + i * 0.3, 0.8)
            y = 340 + 120 * u
            if u > 0: dashed(d, (x, 345), (x, y), RED, 1.0, 3)
            cross(d, x, 480, 28, RED, kin(T, 2.6))
            S.text(d, (x + 40, 480), "lost", 28, RED, "Bold", "lm", k=kin(T, 2.6))
        else:
            u = kin(T, 1.4 + i * 0.3, 0.8)
            if u > 0: S.arrow(d, (x, 345), (x, 345 + 230 * u), DIM, 4, 1.0)
            if u >= 1:
                S.box(d, (x - 70, 610, x + 70, 680), mix(BG, GREEN, 0.25), GREEN, 8, 3, 1.0)
                S.text(d, (x, 645), f"#{i + 1}", 30, TXT, "Bold", "mm", mono=True)
    ka = kin(T, 4.0)
    S.box(d, (220, 730, 1000, 830), PANEL, AMBER, 14, 3, ka)
    S.text(d, (610, 780), "ACK: \"I have everything up to #3\"", 30, AMBER, "Bold", "mm", k=ka)
    kr = kin(T, 5.4)
    x = 440 + 3 * 200
    if kr > 0:
        S.box(d, (x - 70, 610, x + 70, 680), mix(BG, GREEN, 0.25), GREEN, 8, 3, kr)
        S.text(d, (x, 645), "#4", 30, TXT, "Bold", "mm", mono=True, k=kr)
        S.box(d, (1080, 730, 1700, 830), PANEL, GREEN, 14, 3, kr)
        S.text(d, (1390, 780), "#4 sent again: all in order", 30, GREEN, "Bold", "mm", k=kr)

def s_tls(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 4 · THE CONNECTION", "Then a secret handshake", "With HTTPS, the server proves who it is with a certificate, both sides agree on keys, and everything is encrypted.", t, dur)
    k = kin(T, 0.2)
    laptop(d, 330, 640, 0.75, k, "https://example.com")
    server(d, 1600, 360, 0.85, SRV, k, blink=T)
    kc = kin(T, 1.2)
    cx, cy = 960, 380
    S.box(d, (cx - 230, cy - 110, cx + 230, cy + 110), PANEL, AMBER, 14, 3, kc)
    S.text(d, (cx, cy - 66), "certificate", 32, AMBER, "Bold", "mm", k=kc)
    S.text(d, (cx, cy - 16), "name: example.com", 26, TXT, "Medium", "mm", mono=True, k=kc)
    S.text(d, (cx, cy + 26), "public key", 26, TXT, "Medium", "mm", mono=True, k=kc)
    S.text(d, (cx, cy + 68), "signed by a trusted authority", 24, DIM, "Medium", "mm", k=kc)
    S.arrow(d, (1500, 400), (cx + 240, cy), AMBER, 5, kc)
    kv = kin(T, 3.0)
    S.arrow(d, (cx - 240, cy + 40), (480, 500), AMBER, 5, kv)
    tick(d, 140, 420, 26, GREEN, kin(T, 3.6))
    S.text(d, (180, 420), "signature checks out", 28, GREEN, "Bold", "lm", k=kin(T, 3.6))
    kk = kin(T, 4.6)
    padlock(d, cx, 640, 1.2, SEC, kk, open_=1 - kin(T, 5.2))
    S.text(d, (cx, 730), "shared secret keys agreed", 30, SEC, "Bold", "mm", k=kk)
    ke = kin(T, 6.0)
    S.box(d, (1240, 610, 1780, 760), PANEL, RED, 14, 3, ke)
    S.text(d, (1510, 650), "anyone listening sees:", 26, RED, "Bold", "mm", k=ke)
    S.text(d, (1510, 705), "9f 3a c1 7e 02 d8 ...", 30, DIM, "Medium", "mm", mono=True, k=ke)

def s_quic(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 4 · THE CONNECTION", "Round trips are the real cost", "TCP plus modern TLS takes two round trips before the request. Newer HTTP 3, built on QUIC, combines them into one.", t, dur)
    cols = [(500, "TCP + TLS 1.3", [("TCP handshake", NET), ("TLS handshake", SEC), ("request → page", SRV)], 0.4),
            (1420, "QUIC (HTTP 3)", [("connect + encrypt", SEC), ("request → page", SRV)], 3.4)]
    for cx, title, steps, st in cols:
        kk = kin(T, st)
        S.text(d, (cx, 290), title, 36, TXT, "Bold", "mm", k=kk)
        for i, (lab, c) in enumerate(steps):
            ki = kin(T, st + 0.5 + i * 0.6)
            y = 350 + i * 130
            S.box(d, (cx - 320, y, cx + 320, y + 105), PANEL, c, 14, 3, ki)
            S.text(d, (cx - 290, y + 52), f"round trip {i + 1}", 26, DIM, "Bold", "lm", k=ki)
            S.text(d, (cx + 290, y + 52), lab, 30, c, "Bold", "rm", k=ki)
    kk = kin(T, 6.2)
    S.text(d, (W // 2, 790), "across an ocean, one round trip can be around a tenth of a second", 30, AMBER, "Bold", "mm", k=kk)
    S.text(d, (W // 2, 836), "(simplified; repeat visits can be faster still)", 24, DIM, "Medium", "mm", k=kk)

# ---------------- chapter 5: the request ----------------
def code_box(d, x0, y0, x1, lines, col, k, size=34, title=None):
    h = 60 + len(lines) * (size + 18)
    S.box(d, (x0, y0, x1, y0 + h), (8, 12, 24), col, 14, 3, k)
    if title: S.text(d, (x0 + 24, y0 - 26), title, 26, col, "Bold", "lm", k=k)
    for i, (s, c) in enumerate(lines):
        S.text(d, (x0 + 34, y0 + 30 + i * (size + 18)), s, size, c, "Medium", "la", mono=True, k=k)

def s_request(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 5 · THE REQUEST", "Finally, the actual question", "Inside the encrypted connection, the browser sends an HTTP request: which page, which site, what content it accepts.", t, dur)
    lines = [("GET / HTTP/1.1", GREEN), ("Host: example.com", TXT), ("Accept: text/html", TXT), ("Accept-Language: en", TXT)]
    n = int(len(lines) * kin(T, 0.6, 3.0) + 0.999)
    code_box(d, 200, 300, 1100, lines[:n], SRV, kin(T, 0.3), 36, "the request (simplified)")
    notes = [(330, "GET", "fetch something", GREEN), (420, "/", "the main page of the site", AMBER), (510, "Host", "one server can host many sites", CYAN)]
    for i, (y, a, b, c) in enumerate(notes):
        kk = kin(T, 3.6 + i * 0.7)
        S.text(d, (1180, y + 20), a, 34, c, "Bold", "lm", mono=True, k=kk)
        S.text(d, (1180, y + 64), b, 28, TXT, "Medium", "lm", k=kk)
    S.text(d, (200, 680), "HTTP 2 and 3 pack the same request into a compact binary form", 28, DIM, "Medium", "lm", k=kin(T, 6.0))

def s_response(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 5 · THE REQUEST", "The server answers", "The reply starts with a status code: 200 means OK. Then come headers, and then the page itself, written in HTML.", t, dur)
    lines = [("HTTP/1.1 200 OK", GREEN), ("Content-Type: text/html", TXT), ("", TXT), ("<!doctype html>", AMBER), ("<h1>Example</h1> ...", AMBER)]
    n = int(len(lines) * kin(T, 0.6, 2.6) + 0.999)
    code_box(d, 160, 300, 1000, lines[:n], SRV, kin(T, 0.3), 34, "the response (simplified)")
    codes = [("200", "OK, here it is", GREEN), ("301", "moved: look over there", CYAN), ("404", "not found", AMBER), ("500", "the server had a problem", RED)]
    for i, (a, b, c) in enumerate(codes):
        kk = kin(T, 3.4 + i * 0.6)
        y = 300 + i * 120
        S.box(d, (1100, y, 1780, y + 95), PANEL, c, 14, 3, kk)
        S.text(d, (1140, y + 48), a, 40, c, "Bold", "lm", mono=True, k=kk)
        S.text(d, (1260, y + 48), b, 30, TXT, "Medium", "lm", k=kk)

def s_behind(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 5 · THE REQUEST", "One address, many machines", "A busy site can hide many servers behind one address. A load balancer shares out requests; servers may query databases.", t, dur)
    k = kin(T, 0.2)
    S.box(d, (160, 470, 460, 610), PANEL, NET, 14, 3, k)
    S.text(d, (310, 515), "203.0.113.7", 30, NET, "Bold", "mm", mono=True, k=k)
    S.text(d, (310, 565), "the address you got", 24, DIM, "Medium", "mm", k=k)
    kb = kin(T, 1.2)
    S.arrow(d, (470, 540), (600, 540), DIM, 5, kb)
    S.box(d, (610, 450, 900, 630), PANEL, AMBER, 14, 3, kb)
    S.text(d, (755, 515), "load", 32, AMBER, "Bold", "mm", k=kb)
    S.text(d, (755, 560), "balancer", 32, AMBER, "Bold", "mm", k=kb)
    for i in range(4):
        kk = kin(T, 2.0 + i * 0.4)
        y = 270 + i * 150
        S.line(d, [(900, 540), (1080, y + 60)], mix(BG, AMBER, 0.6), 3, kk)
        server(d, 1180, y + 5, 0.55, SRV, kk, units=2, blink=T + i)
    hot = int(T * 1.5) % 4
    if T > 3.6:
        y = 270 + hot * 150
        dot(d, 1040, y + 58 + (540 - y - 58) * 0, 10, AMBER, 1.0)
    kd = kin(T, 4.4)
    for i in range(2):
        x, y = 1600, 380 + i * 220
        d.ellipse([x - 90, y - 26, x + 90, y + 26], fill=F(PANEL, kd), outline=F(PURPLE, kd), width=3)
        d.rectangle([x - 90, y, x + 90, y + 90], fill=F(PANEL, kd))
        d.line([x - 90, y, x - 90, y + 90], fill=F(PURPLE, kd), width=3)
        d.line([x + 90, y, x + 90, y + 90], fill=F(PURPLE, kd), width=3)
        d.arc([x - 90, y + 64, x + 90, y + 116], 0, 180, fill=F(PURPLE, kd), width=3)
        d.ellipse([x - 90, y - 26, x + 90, y + 26], fill=F(PANEL, kd), outline=F(PURPLE, kd), width=3)
    S.text(d, (1600, 750), "databases", 28, PURPLE, "Bold", "mm", k=kd)
    S.text(d, (310, 680), "(a typical layout; sites differ)", 24, DIM, "Medium", "mm", k=kin(T, 5.6))

def s_cdn(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 5 · THE REQUEST", "Copies close to you", "Big sites use content delivery networks: copies of their files in many cities, so your request travels less far.", t, dur)
    k = kin(T, 0.2)
    # a flat, generic "world": a wide rounded panel with scattered city dots
    S.box(d, (160, 270, 1760, 820), (14, 22, 44), LINE, 30, 2, k)
    origin = (1500, 380)
    you = (520, 640)
    edges = [(380, 420), (640, 360), (900, 520), (1180, 700), (700, 760), (1350, 500), (1600, 700)]
    server(d, origin[0], origin[1] - 70, 0.55, SRV, k, units=2, blink=T)
    S.text(d, (origin[0], origin[1] + 80), "origin server", 26, SRV, "Bold", "mm", k=k)
    for i, (x, y) in enumerate(edges):
        kk = kin(T, 1.2 + i * 0.25)
        S.box(d, (x - 34, y - 24, x + 34, y + 24), PANEL, CYAN, 8, 3, kk)
        dashed(d, origin, (x, y), mix(BG, CYAN, 0.5), kk * 0.6, 2)
    laptop(d, you[0], you[1] + 60, 0.35, k)
    S.text(d, (you[0], you[1] + 100), "you", 28, YOU, "Bold", "mm", k=k)
    kf = kin(T, 3.6)
    dashed(d, (you[0] + 40, you[1] - 40), (origin[0] - 90, origin[1]), RED, kf, 3)
    S.text(d, (1040, 410), "far away: slower", 28, RED, "Bold", "mm", k=kf)
    kn = kin(T, 5.0)
    S.arrow(d, (you[0] - 10, you[1] - 50), (400, 450), GREEN, 6, kn)
    S.text(d, (250, 520), "nearby copy", 28, GREEN, "Bold", "lm", k=kn)
    S.text(d, (250, 560), "much quicker", 28, GREEN, "Bold", "lm", k=kn)
    S.text(d, (1740, 790), "(not a real map)", 24, DIM, "Medium", "rm", k=kin(T, 5.6))

# ---------------- chapter 6: the page ----------------
def s_more(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 6 · THE PAGE", "One page, many files", "The HTML points to more files: styles, scripts, images, fonts. A typical page needs dozens, fetched in parallel.", t, dur)
    k = kin(T, 0.2)
    file_icon(d, 300, 520, "HTML", AMBER, k, 1.6)
    files = [("CSS", CYAN), ("JS", PURPLE), ("IMG", GREEN), ("IMG", GREEN), ("FONT", BLUE), ("JS", PURPLE)]
    for i, (lab, c) in enumerate(files):
        kk = kin(T, 1.0 + i * 0.35)
        y = 300 + i * 95
        S.arrow(d, (370, 520), (520, y), mix(BG, c, 0.8), 3, kk)
        file_icon(d, 570, y, lab, c, kk, 0.8)
    # a "waterfall": bars starting at different times, overlapping (parallel)
    x0, y0 = 800, 300
    S.text(d, (x0, y0 - 30), "time →", 26, DIM, "Bold", "lm", k=kin(T, 2.8))
    bars = [(0, 3.0, AMBER), (2.6, 2.0, CYAN), (2.7, 2.6, PURPLE), (2.8, 3.4, GREEN), (3.0, 3.0, GREEN), (3.2, 1.8, BLUE), (3.3, 2.2, PURPLE)]
    for i, (s0, L, c) in enumerate(bars):
        kk = kin(T, 2.8 + i * 0.3)
        y = y0 + 15 + i * 70
        a = x0 + s0 * 130
        b = a + L * 130 * kin(T, 3.0 + i * 0.3, 1.2)
        if kk > 0: d.rounded_rectangle([a, y, max(a + 6, b), y + 40], 8, fill=F(mix(BG, c, 0.75), kk))
    S.text(d, (1780, 830), "(illustration)", 24, DIM, "Medium", "rm", k=kin(T, 6.0))

def s_render(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 6 · THE PAGE", "From text to pixels", "The browser builds a tree from the HTML, applies the styles, works out where every box goes, and paints the pixels.", t, dur)
    stages = [("parse", "HTML → tree", AMBER), ("style", "which rules apply", CYAN), ("layout", "size and position", PURPLE), ("paint", "pixels on screen", GREEN)]
    for i, (a, b, c) in enumerate(stages):
        kk = kin(T, 0.4 + i * 1.4)
        x = 170 + i * 420
        S.box(d, (x, 270, x + 360, 370), PANEL, c, 14, 3, kk)
        S.text(d, (x + 180, 305), a, 36, c, "Bold", "mm", k=kk)
        S.text(d, (x + 180, 345), b, 24, TXT, "Medium", "mm", k=kk)
        if i < 3: S.arrow(d, (x + 365, 320), (x + 415, 320), DIM, 4, kin(T, 1.4 + i * 1.4))
    # 1: a small tree
    kt = kin(T, 1.0)
    nodes = {"html": (350, 470), "head": (260, 570), "body": (440, 570), "h1": (380, 670), "p": (500, 670)}
    for a, b in (("html", "head"), ("html", "body"), ("body", "h1"), ("body", "p")):
        d.line([nodes[a], nodes[b]], fill=F(LINE, kt), width=3)
    for n, (x, y) in nodes.items():
        S.box(d, (x - 50, y - 24, x + 50, y + 24), PANEL, AMBER, 8, 2, kt)
        S.text(d, (x, y), n, 24, TXT, "Bold", "mm", mono=True, k=kt)
    # 2: a style rule
    ks = kin(T, 2.4)
    code_box(d, 620, 450, 1000, [("h1 {", CYAN), (" color: amber;", TXT), (" size: 48px; }", TXT)], CYAN, ks, 26)
    # 3+4: a mini page
    kl = kin(T, 3.8)
    px0, py0 = 1100, 430
    S.box(d, (px0, py0, px0 + 640, py0 + 400), (240, 242, 248) if T > 5.8 else PANEL, PURPLE, 10, 3, kl)
    if kl > 0:
        if T < 5.8:
            for (a, b, c2, e) in ((40, 30, 600, 90), (40, 120, 600, 240), (40, 270, 300, 370), (340, 270, 600, 370)):
                d.rectangle([px0 + a, py0 + b, px0 + c2, py0 + e], outline=F(PURPLE, kl), width=3)
        else:
            kp = kin(T, 5.8)
            S.text(d, (px0 + 40, py0 + 60), "Example", 48, AMBER, "Bold", "lm", k=kp)
            for j in range(4):
                d.rounded_rectangle([px0 + 40, py0 + 130 + j * 30, px0 + 600 - j * 60, py0 + 144 + j * 30], 6, fill=mix((240, 242, 248), (90, 96, 120), kp))
            d.rectangle([px0 + 40, py0 + 270, px0 + 300, py0 + 370], fill=mix((240, 242, 248), (90, 150, 255), kp))
            d.rectangle([px0 + 340, py0 + 270, px0 + 600, py0 + 370], fill=mix((240, 242, 248), (90, 230, 140), kp))

def s_recap(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "RECAP", "What happened after Enter", "Look up the name. Cut the data into packets. Route them hop by hop. Connect and encrypt. Ask for the page. Then build it.", t, dur)
    stg = [("Name", DNSC), ("Packets", NET), ("Route", BLUE), ("Connect", SEC), ("Request", SRV), ("Page", YOU)]
    x0, x1, y = 220, 1700, 360
    d.line([x0, y, x0 + (x1 - x0) * kin(T, 0.3, 5.0), y], fill=LINE, width=6)
    for i, (nm, c) in enumerate(stg):
        kk = kin(T, 0.6 + i * 0.8)
        x = x0 + i * (x1 - x0) / 5
        dot(d, x, y, 24, c, kk)
        S.text(d, (x, y - 62), nm, 36, c, "Bold", "mm", k=kk)
    kk = kin(T, 5.6)
    S.text(d, (W // 2, 560), "dozens of machines · often more than one continent", 40, TXT, "Bold", "mm", k=kk)
    S.text(d, (W // 2, 640), "usually in well under a second", 40, AMBER, "Bold", "mm", k=kin(T, 6.4))

def s_end(d, t, dur):
    T = tl(t, dur)
    k = kin(T, 0.3, 1.0)
    S.text(d, (W // 2, 400), "NEXT EPISODE", 34, CYAN, "Bold", "mm", k=k)
    S.text(d, (W // 2, 500), "How do noise-cancelling headphones", 72, TXT, "Bold", "mm", k=k)
    S.text(d, (W // 2, 590), "actually erase sound?", 72, TXT, "Bold", "mm", k=k)
    S.text(d, (W // 2, 740), "Subscribe so you don't miss it", 36, DIM, "Medium", "mm", k=kin(T, 2.0, 1.0))

SCENES = [("01_hook", s_hook, 8), ("02_cover", s_cover, 8),
          ("03_names", s_names, 8), ("04_cache", s_cache, 8), ("05_dns", s_dns, 8), ("06_ttl", s_ttl, 8),
          ("07_packets", s_packets, 8), ("08_layers", s_layers, 8),
          ("09_nat", s_nat, 8), ("10_router", s_router, 8), ("11_hops", s_hops, 8), ("12_paths", s_paths, 8), ("13_fibre", s_fibre, 8),
          ("14_handshake", s_handshake, 8), ("15_reliable", s_reliable, 8), ("16_tls", s_tls, 8), ("17_quic", s_quic, 8),
          ("18_request", s_request, 8), ("19_response", s_response, 8), ("20_behind", s_behind, 8), ("21_cdn", s_cdn, 8),
          ("22_more", s_more, 8), ("23_render", s_render, 8),
          ("24_recap", s_recap, 8), ("25_end", s_end, 6)]

NARRATION = {
 "01_hook": "You type a web address, and press Enter. Less than a second later, the page is there. But in that moment, your request has passed through a whole chain of machines, maybe on another continent. And at the start, your computer doesn't even know where the website is. Let's follow that one press of Enter, all the way.",
 "02_cover": "Here's the plan. First, how a name becomes a number. Then, how data is cut into packets. Then, how those packets find their way, router by router. Then the connection, and the encryption that keeps it private. Then the request itself. And finally, how your browser turns the reply into a page.",
 "03_names": "Step one: the name. Names like example dot com are for people. The network delivers data to numbers, called I P addresses. The classic version, I P version four, is four numbers from zero to two hundred and fifty five, which allows about four point three billion addresses. The newer version six uses much longer addresses. Either way, the name has to become a number first.",
 "04_cache": "So the browser asks: do I already know this one? It keeps a short memory of names it has looked up recently. If not, it asks the operating system, which keeps its own memory for every app. Only if both draw a blank does the question go out to the network, to a resolver: a D N S server, often run by your internet provider, or a public one.",
 "05_dns": "D N S stands for the domain name system, and the resolver does the legwork. It asks a root server: who handles dot com? The root points it to the dot com servers. It asks them: who handles example dot com? They point it to that site's own name server. And that server finally answers with the address. The resolver passes it back to your computer.",
 "06_ttl": "That sounds like a lot of asking, but it rarely happens in full. Every answer comes with a time to live, a number of seconds it may be reused for. The resolver and your computer both remember it until then. So the next visit is answered from memory, almost instantly. When it expires, they ask again, in case the address has changed.",
 "07_packets": "Step two: packets. Your computer now has an address. But it doesn't send a web page as one long stream. Everything on the internet is cut into small pieces called packets. On a typical network, each one carries at most about fifteen hundred bytes. They're numbered, so they can be put back in order, and if one gets lost, only that piece needs sending again.",
 "08_layers": "Each packet is like envelopes inside envelopes. On the outside, a Wi-Fi or Ethernet frame, just for the hop to your router. Inside that, the I P packet, with the from and to addresses. Inside that, T C P, with a port number and a piece number. Inside that, encrypted data. And deep inside, the actual web request.",
 "09_nat": "Step three: the route. First, the packet leaves your home. Your laptop, phone and TV each have private addresses that only mean something inside your house. Your home router has one public address, shared by all of them. As each packet goes out, the router swaps in its public address, and notes who asked, so it can send the reply to the right device.",
 "10_router": "From there, every router on the way asks one question: where does this go next? It looks up the destination address in its forwarding table. Often, more than one entry matches. The most specific one wins, the entry with the longest matching prefix. Here, that's exit three. The router doesn't plan the whole route. It just picks the next step, very fast.",
 "11_hops": "So the packet hops from router to router, often ten or twenty times. Each packet also carries a hop limit, set by the sender. Sixty four is a common starting value. Every router subtracts one. If it ever reaches zero, the packet is thrown away. That way, a packet caught in a loop can't circle the internet forever.",
 "12_paths": "And there's no single fixed path. Routers constantly share information with their neighbours about what they can reach. So if a link is cut, or a router fails, they work out a new route and send traffic around the problem, usually within moments. That's a big part of why the internet keeps working, even when pieces of it break.",
 "13_fibre": "The long links are mostly optical fibre: pulses of light, guided along thin strands of glass. Light in glass is slower than in a vacuum, about two hundred thousand kilometres per second. So every thousand kilometres of fibre adds about five thousandths of a second, one way. Ten thousand kilometres: about fifty. Distance really matters, and each router adds a little more.",
 "14_handshake": "Step four: the connection. Before sending the request, your computer sets up a T C P connection with the server, using a three-way handshake. It sends a SYN: let's talk, my numbers start here. The server replies with a SYN-ACK: got it, and mine start here. Your computer answers with an ACK. That costs one full round trip.",
 "15_reliable": "From then on, T C P keeps things reliable. Every piece is numbered, and the receiver keeps acknowledging what it has. If piece four goes missing, the receiver keeps saying: I have everything up to three. The sender notices, and sends piece four again. Pieces that arrive out of order are put back in order, before the browser ever sees them.",
 "16_tls": "Next comes the secret handshake: T L S, the security behind the S in H T T P S. The server sends a certificate, which says, I am example dot com, and here is my public key. It's signed by an authority your browser already trusts, so the browser can check it. Then both sides agree on fresh secret keys. From now on, anyone listening in sees only scrambled bytes.",
 "17_quic": "All this setup costs round trips, and round trips are slow over long distances. With T C P and the latest T L S, it's two round trips before the request can go. The newer H T T P version three runs on a protocol called QUIC, which combines the connection and the encryption into one. Across an ocean, one round trip can be around a tenth of a second, so it adds up.",
 "18_request": "Step five: the request. At last, inside the encrypted connection, the browser asks its question. Get. Slash, meaning the main page. Host: example dot com, because one server can host many different sites. And a few more lines, saying what kinds of content and languages it accepts. Newer versions of H T T P send the same request in a compact binary form.",
 "19_response": "The server answers. The reply starts with a status code. Two hundred means OK, here it is. Three hundred and one means it has moved. Four oh four means not found. And five hundred means something went wrong on the server. After the status come some headers, and then the page itself, written in H T M L.",
 "20_behind": "And the server may not be one machine at all. A busy site can put many servers behind one address. A load balancer receives each request and hands it to a server that isn't too busy. That server might fetch information from databases, and build the page on the spot. The details differ from site to site, but you never see any of it.",
 "21_cdn": "Big sites also use content delivery networks. They keep copies of their files on servers in many cities around the world. Remember, distance costs time. So instead of your request crossing an ocean to the original server, it's often answered by a copy much closer to you. That's a big reason popular sites feel fast, wherever you are.",
 "22_more": "Step six: the page. The H T M L is only the start. It points to other files: style sheets, scripts, images and fonts. A typical page needs dozens of them. The browser requests many at once, reusing the same connections, and they arrive overlapping in time. It can start showing the page before everything has arrived.",
 "23_render": "Then the browser builds the page. It reads the H T M L into a tree of elements. It works out which style rules apply to each one. It calculates the size and position of every box, which is called layout. And finally, it paints the pixels onto your screen. Scripts can change the page later, and parts of this run again.",
 "24_recap": "Let's recap. The name became a number, with the help of D N S. The data was cut into packets. They hopped from router to router, across fibre. A handshake set up the connection, and T L S encrypted it. The browser asked for the page, and the server answered. And then the browser built it. All of that, usually in well under a second.",
 "25_end": "Next episode: how do noise-cancelling headphones actually erase sound? Subscribe so you don't miss it.",
}
OUTPUT = "how_a_web_page_reaches_you_ep19_narrated.mp4"

def render(name, fn, dur): S.render_to("ep19", name, fn, dur)

if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(S.preview("ep19", SCENES))
