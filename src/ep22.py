"""Tech 101, episode 22: How does a phone camera sensor turn light into a photo?
Style: blueprint. Format: deep-dive (step by step, from light in to a finished photo)."""
import math, sys, random
import numpy as np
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
LIGHT = AMBER       # photons, light rays
ELEC = CYAN         # electrons, charge
DIG = PURPLE        # digital numbers, processing
RC, GC, BC = (255, 96, 96), (90, 230, 140), (90, 150, 255)   # the red, green and blue filters
FILT = {"R": RC, "G": GC, "B": BC}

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
    """Draw a polyline up to fraction u of its length."""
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
    """A wiggly light ray from a to b, drawn up to fraction u."""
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

def electron(d, x, y, k=1.0, r=11):
    if k <= 0.01: return
    dot(d, x, y, r, ELEC, k)
    d.line([x - r * 0.5, y, x + r * 0.5, y], fill=F(BG, k), width=3)

def cross(d, x, y, r, col=RED, k=1.0, width=6):
    if k <= 0.01: return
    d.line([x - r, y - r, x + r, y + r], fill=F(col, k), width=width)
    d.line([x - r, y + r, x + r, y - r], fill=F(col, k), width=width)

def bayer(r, c):
    return ("R", "G")[c % 2] if r % 2 == 0 else ("G", "B")[c % 2]

def cell(d, x0, y0, w, h, letter, k=1.0, size=28, strong=0.7, outline=None):
    col = FILT[letter]
    d.rectangle([x0, y0, x0 + w, y0 + h], fill=F(mix(BG, col, strong), k), outline=F(outline or BG, k), width=3)
    if size: S.text(d, (x0 + w / 2, y0 + h / 2), letter, size, BG, "Bold", "mm", k=k)

def lens_shape(d, x, y0, y1, k=1.0, wdt=56):
    if k <= 0.01: return
    d.ellipse([x - wdt / 2, y0, x + wdt / 2, y1], fill=F(mix(BG, CYAN, 0.18), k), outline=F(CYAN, k), width=4)

# a simple invented scene (sky, sun, hills) used for the "photo" in several scenes
def scene_rgb(u, v):
    hill = 0.66 + 0.07 * math.sin(u * 6.0 + 0.6)
    if v > hill:
        return mix((60, 130, 70), (25, 70, 40), clamp((v - hill) / 0.3))
    if (u - 0.68) ** 2 + ((v - 0.40) * 1.3) ** 2 < 0.011:
        return (255, 226, 140)
    return mix((80, 130, 225), (250, 168, 96), clamp(v / 0.66))

def luma(c): return int(0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2])

def draw_photo(d, x0, y0, w, h, nx, ny, k=1.0, grey=False, noise=None, gap=0):
    cw, ch = w / nx, h / ny
    for j in range(ny):
        for i in range(nx):
            c = scene_rgb((i + 0.5) / nx, (j + 0.5) / ny)
            if grey:
                g = luma(c); c = (g, g, g)
            if noise is not None:
                c = tuple(int(clamp(v + noise[j % noise.shape[0], i % noise.shape[1]], 0, 255)) for v in c)
            d.rectangle([x0 + i * cw, y0 + j * ch, x0 + (i + 1) * cw - gap, y0 + (j + 1) * ch - gap], fill=F(c, k))

# deterministic randomness
_rng = random.Random(22)
PHOTONS = [(0.8 + i * 0.12, _rng.uniform(380, 1220), _rng.uniform(470, 650), (i % 4) != 3) for i in range(44)]
NP = np.random.default_rng(22)
NOISE_FRAMES = [NP.normal(0, 42, (8, 12)) for _ in range(4)]
NOISE_BRIGHT = [NP.normal(0, 2.0, (6, 10)) for _ in range(12)]
NOISE_DIM = [NP.normal(0, 20.0, (6, 10)) for _ in range(12)]

# ---------------- chapter 0 ----------------
def s_hook(d, t, dur):
    T = tl(t, dur)
    k = kin(T, 0.2)
    # a generic phone, seen from the back
    S.box(d, (200, 290, 500, 850), PANEL, LINE, 40, 4, k)
    S.box(d, (230, 320, 370, 470), (14, 20, 40), LINE, 26, 3, k)
    for (cx, cy) in ((300, 360), (300, 430)):
        ring(d, cx, cy, 26, CYAN, k, 4); dot(d, cx, cy, 12, (30, 50, 90), k)
    kz = kin(T, 1.0)
    if kz > 0:
        d.line([(326, 360), (720, 300)], fill=F(mix(BG, CYAN, 0.5), kz), width=2)
        d.line([(326, 360), (720, 740)], fill=F(mix(BG, CYAN, 0.5), kz), width=2)
    # the sensor: grey pixels with brightness numbers
    nx, ny, cs = 8, 6, 72
    x0, y0 = 720, 300
    for j in range(ny):
        for i in range(nx):
            kk = kin(T, 1.2 + (i + j) * 0.08, 0.4)
            c = scene_rgb((i + 0.5) / nx, (j + 0.5) / ny)
            g = luma(c)
            d.rectangle([x0 + i * cs, y0 + j * cs, x0 + (i + 1) * cs - 4, y0 + (j + 1) * cs - 4], fill=F((g, g, g), kk))
            if T > 2.6:
                S.text(d, (x0 + i * cs + cs / 2 - 2, y0 + j * cs + cs / 2 - 2), str(g), 20, (0, 0, 0) if g > 120 else (230, 230, 230), "Bold", "mm", mono=True, k=kin(T, 2.6))
    S.text(d, (x0 + nx * cs / 2, y0 + ny * cs + 34), "what each pixel measures: just an amount of light", 26, DIM, "Medium", "mm", k=kin(T, 2.6))
    kp = kin(T, 5.0)
    S.arrow(d, (1320, 515), (1430, 515), AMBER, 6, kp)
    S.text(d, (1375, 470), "?", 48, AMBER, "Bold", "mm", k=kp)
    if kp > 0:
        draw_photo(d, 1450, 340, 320, 350, 32, 35, kp)
        S.text(d, (1610, 734), "the photo you get", 26, TXT, "Bold", "mm", k=kp)
    S.text(d, (W // 2, 205), "Millions of pixels. Not one of them sees colour.", 50, TXT, "Bold", "mm", k=kin(T, 3.6))
    S.chrome(d, "", "", "Your phone's camera sensor has millions of pixels, and none of them can see colour. So how do you get a photo?", t, dur)

def s_cover(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "", "Here's what we'll cover", "Six steps, from light in to a finished photo: focusing, collecting, colour, reading out, noise, and processing.", t, dur)
    items = [("1", "Light in", "the lens and the pixel grid", CYAN), ("2", "Photons to electrons", "how a pixel measures light", AMBER),
             ("3", "Colour", "a mosaic of tiny filters", GREEN), ("4", "Reading out", "from charge to numbers", BLUE),
             ("5", "Fighting noise", "binning and burst photos", RED), ("6", "Making the photo", "the image signal processor", PURPLE)]
    for i, (num, a, b, c) in enumerate(items):
        kk = kin(T, 0.6 + i * 0.7)
        col, row = i % 2, i // 2
        x, y = 200 + col * 800, 270 + row * 175
        S.box(d, (x, y, x + 720, y + 135), PANEL, c, 16, 3, kk)
        dot(d, x + 61, y + 67, 35, c, kk)
        S.text(d, (x + 61, y + 67), num, 38, BG, "Bold", "mm", k=kk)
        S.text(d, (x + 130, y + 48), a, 40, TXT, "Bold", "lm", k=kk)
        S.text(d, (x + 130, y + 96), b, 28, DIM, "Medium", "lm", k=kk)

# ---------------- chapter 1: light in ----------------
def s_lens(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 1 · LIGHT IN", "A lens brings light back together", "Light from each point of the scene spreads out. The lens bends it back to one point on the sensor: a focused image.", t, dur)
    k = kin(T, 0.2)
    AX = 560
    for xx in range(300, 1460, 28):
        d.line([xx, AX, xx + 14, AX], fill=F(LINE, k), width=2)
    S.arrow(d, (400, AX), (400, 360), LIGHT, 8, k)
    S.text(d, (400, AX + 40), "a point in the scene", 26, LIGHT, "Bold", "mm", k=k)
    lens_shape(d, 900, 340, 780, kin(T, 0.6))
    S.text(d, (900, 815), "lens", 28, CYAN, "Bold", "mm", k=kin(T, 0.6))
    ks = kin(T, 0.9)
    d.rectangle([1392, 330, 1414, 800], fill=F(mix(BG, PURPLE, 0.6), ks))
    S.text(d, (1403, 835), "sensor", 28, PURPLE, "Bold", "mm", k=ks)
    rays = [[(400, 360), (900, 360), (1400, 760)],
            [(400, 360), (900, 560), (1400, 760)],
            [(400, 360), (900, 760), (1400, 760)]]
    for i, pts in enumerate(rays):
        partial(d, pts, kin(T, 1.4 + i * 0.5, 2.0), mix(BG, LIGHT, 0.85), 1.0, 3)
    ki = kin(T, 4.4)
    if ki > 0:
        S.arrow(d, (1403, AX), (1403, 760), LIGHT, 8, ki)
        dot(d, 1403, 760, 12, LIGHT, ki)
    S.text(d, (1450, 650), "the image lands", 26, TXT, "Medium", "lm", k=kin(T, 5.0))
    S.text(d, (1450, 690), "upside down: the camera", 26, TXT, "Medium", "lm", k=kin(T, 5.0))
    S.text(d, (1450, 730), "reads it the other way round", 26, TXT, "Medium", "lm", k=kin(T, 5.0))
    S.pill(d, (900, 285), "drawn as one simple lens; a phone uses a stack of several", 22, DIM, kin(T, 6.0))

def s_pixels(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 1 · LIGHT IN", "Zoom in: a grid of pixels", "The sensor is a grid of millions of light-measuring pixels. In a phone, each is typically around a micrometre across.", t, dur)
    k = kin(T, 0.2)
    # the chip
    S.box(d, (180, 330, 700, 720), (14, 20, 40), LINE, 12, 3, k)
    d.rectangle([230, 380, 650, 670], fill=F(mix(BG, PURPLE, 0.25), k), outline=F(PURPLE, k), width=3)
    for x in range(230, 651, 14): d.line([x, 380, x, 670], fill=F(mix(BG, PURPLE, 0.45), k), width=1)
    for y in range(380, 671, 14): d.line([230, y, 650, y], fill=F(mix(BG, PURPLE, 0.45), k), width=1)
    kz = kin(T, 1.4)
    d.rectangle([470, 420, 540, 470], outline=F(AMBER, kz), width=3)
    if kz > 0:
        d.line([(540, 420), (960, 300)], fill=F(mix(BG, AMBER, 0.6), kz), width=2)
        d.line([(540, 470), (960, 720)], fill=F(mix(BG, AMBER, 0.6), kz), width=2)
    # zoomed pixels
    for j in range(4):
        for i in range(6):
            kk = kin(T, 1.8 + (i + j) * 0.1, 0.4)
            x0, y0 = 980 + i * 125, 300 + j * 105
            S.box(d, (x0, y0, x0 + 115, y0 + 95), PANEL, LINE, 8, 2, kk)
            d.rectangle([x0 + 22, y0 + 18, x0 + 93, y0 + 77], fill=F(mix(BG, ELEC, 0.25), kk), outline=F(ELEC, kk), width=2)
    S.text(d, (1355, 755), "each square: one pixel, measuring light", 28, ELEC, "Bold", "mm", k=kin(T, 2.8))
    kc = kin(T, 3.8)
    S.text(d, (440, 765), "12 megapixels =", 32, TXT, "Bold", "mm", k=kc)
    S.text(d, (440, 810), "4,000 × 3,000 pixels", 32, AMBER, "Bold", "mm", mono=True, k=kc)
    S.pill(d, (440, 285), "example sensor", 22, DIM, kc)
    S.text(d, (1355, 810), "phone pixel: around 1 micrometre (typical)", 28, TXT, "Medium", "mm", k=kin(T, 5.0))

def dome(d, cx, base, half, hgt, k):
    d.chord([cx - half, base - hgt, cx + half, base + hgt], 180, 360, fill=F(mix(BG, CYAN, 0.25), k), outline=F(CYAN, k), width=3)

def s_microlens(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 1 · LIGHT IN", "Every pixel wears a tiny lens", "A microlens on each pixel funnels light onto the photodiode, the part that actually measures it. A colour filter sits between.", t, dur)
    letters = ["G", "R", "G", "R"]
    for i in range(4):
        kk = kin(T, 0.3 + i * 0.2)
        x0 = 280 + i * 300
        cx = x0 + 150
        dome(d, cx, 460, 145, 80, kk)
        d.rectangle([x0 + 4, 460, x0 + 296, 505], fill=F(mix(BG, FILT[letters[i]], 0.6), kk))
        d.rectangle([x0 + 4, 505, x0 + 296, 720], fill=F(PANEL, kk), outline=F(LINE, kk), width=2)
        d.rectangle([x0 + 70, 560, x0 + 230, 690], fill=F(mix(BG, ELEC, 0.25), kk), outline=F(ELEC, kk), width=3)
    # rays into pixel 2
    cx = 280 + 300 + 150
    for j, off in enumerate((-110, -55, 0, 55, 110)):
        top = (cx + off, 250)
        hit = (cx + off, 460 - 80 * math.sqrt(max(0, 1 - (off / 145) ** 2)))
        end = (cx + off * 0.25, 640)
        partial(d, [top, hit, end], kin(T, 1.6 + j * 0.15, 1.6), LIGHT, 1.0, 3)
    kl = kin(T, 3.6)
    S.text(d, (1500, 410), "microlens", 30, CYAN, "Bold", "lm", k=kl)
    S.text(d, (1500, 483), "colour filter", 30, GC, "Bold", "lm", k=kin(T, 4.2))
    S.text(d, (1500, 600), "photodiode", 30, ELEC, "Bold", "lm", k=kin(T, 4.8))
    S.text(d, (1500, 640), "(in the silicon)", 24, DIM, "Medium", "lm", k=kin(T, 4.8))
    S.text(d, (880, 770), "cross-section of four pixels (not to scale)", 26, DIM, "Medium", "mm", k=kin(T, 5.6))

def s_bsi(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 1 · LIGHT IN", "Wiring out of the way", "Older sensors had wiring above the photodiode. Modern phone sensors are flipped, so light comes in from the back.", t, dur)
    for ci, (cx, title, back, st) in enumerate(((560, "front-side illuminated (older)", False, 0.3), (1360, "back-side illuminated (modern)", True, 3.6))):
        k = kin(T, st)
        S.text(d, (cx, 262), title, 30, TXT, "Bold", "mm", k=k)
        dome(d, cx, 380, 170, 70, k)
        d.rectangle([cx - 170, 380, cx + 170, 420], fill=F(mix(BG, GC, 0.6), k))
        pd_y = (420, 580) if back else (560, 720)
        wr_y = (580, 720) if back else (420, 560)
        d.rectangle([cx - 170, pd_y[0], cx + 170, pd_y[1]], fill=F(PANEL, k), outline=F(LINE, k), width=2)
        d.rectangle([cx - 110, pd_y[0] + 20, cx + 110, pd_y[1] - 20], fill=F(mix(BG, ELEC, 0.25), k), outline=F(ELEC, k), width=3)
        d.rectangle([cx - 170, wr_y[0], cx + 170, wr_y[1]], fill=F(mix(BG, LINE, 0.4), k))
        bars = [(-170, -80, 0), (80, 170, 0), (-170, -60, 1), (60, 170, 1), (-170, -40, 2), (40, 170, 2)]
        for (a, b, row) in bars:
            yy = wr_y[0] + 25 + row * 40
            d.rectangle([cx + a, yy, cx + b, yy + 18], fill=F(mix(BG, AMBER, 0.6), k))
        S.text(d, (cx + 190, (wr_y[0] + wr_y[1]) / 2), "wiring", 24, AMBER, "Bold", "lm", k=k)
        S.text(d, (cx + 190, (pd_y[0] + pd_y[1]) / 2), "photodiode", 24, ELEC, "Bold", "lm", k=k)
        for j, off in enumerate((-135, -70, 0, 70, 135)):
            u = kin(T, st + 0.8 + j * 0.1, 1.4)
            top = (cx + off, 300)
            if not back and abs(off) > 100:
                stop = (cx + off * 0.9, 455)
                partial(d, [top, stop], u, LIGHT, 1.0, 3)
                cross(d, stop[0], stop[1] + 6, 14, RED, kin(T, st + 2.0), 5)
            else:
                partial(d, [top, (cx + off, 400), (cx + off * 0.5, pd_y[0] + 80)], u, LIGHT, 1.0, 3)
        ok = kin(T, st + 2.4)
        S.text(d, (cx, 780), "wiring blocks some light" if not back else "more light reaches the photodiode", 28, RED if not back else GREEN, "Bold", "mm", k=ok)

# ---------------- chapter 2: photons to electrons ----------------
def s_photodiode(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 2 · PHOTONS TO ELECTRONS", "Light knocks electrons loose", "A photon hitting the silicon can free an electron. The pixel collects those electrons for as long as the exposure lasts.", t, dur)
    k = kin(T, 0.2)
    S.box(d, (320, 420, 1280, 790), PANEL, ELEC, 14, 3, k)
    S.text(d, (340, 395), "silicon photodiode (one pixel)", 26, ELEC, "Bold", "lm", k=k)
    d.rectangle([420, 700, 1180, 775], fill=F(mix(BG, ELEC, 0.18), k), outline=F(mix(BG, ELEC, 0.6), k), width=2)
    S.text(d, (1170, 688), "collected charge", 22, DIM, "Bold", "rd", k=k)
    nph = nel = 0
    stack = 0
    for i, (t0, x, depth, conv) in enumerate(PHOTONS):
        if T < t0: continue
        nph += 1
        uf = clamp((T - t0) / 0.5)
        if uf < 1:
            photon(d, x, 250 + (depth - 250) * uf, 1.0)
            continue
        if not conv:
            # passes without freeing an electron: fades out
            fade = 1 - clamp((T - t0 - 0.5) / 0.4)
            photon(d, x, depth, fade * 0.6)
            continue
        nel += 1
        ud = clamp((T - t0 - 0.5) / 0.6)
        slot = stack; stack += 1
        tx = 440 + (slot % 24) * 30 + 15
        ty = 760 - (slot // 24) * 26
        ex, ey = lerp((x, depth), (tx, ty), ease(ud))
        if ud < 0.3: ring(d, x, depth, 14 + 40 * ud, LIGHT, 1 - ud / 0.3, 3)
        electron(d, ex, ey, 1.0, 10)
    kc = kin(T, 1.0)
    S.text(d, (1360, 470), "photons in", 30, LIGHT, "Bold", "lm", k=kc)
    S.text(d, (1360, 520), f"{nph}", 52, LIGHT, "Bold", "lm", mono=True, k=kc)
    S.text(d, (1360, 610), "electrons collected", 30, ELEC, "Bold", "lm", k=kc)
    S.text(d, (1360, 660), f"{nel}", 52, ELEC, "Bold", "lm", mono=True, k=kc)
    S.text(d, (1360, 740), "(not every photon frees one)", 24, DIM, "Medium", "lm", k=kin(T, 5.0))

def s_well(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 2 · PHOTONS TO ELECTRONS", "Each pixel is a bucket in the rain", "Bright spots fill their buckets fast. But a bucket can only hold so much: once it's full, extra light is lost.", t, dur)
    fills = [0.12, 0.3, 0.55, 0.8, 1.0, 1.0]
    rates = [0.5, 1.2, 2.2, 3.2, 5.0, 7.0]
    labels = ["dark", "", "", "", "bright", "very bright"]
    for i, f in enumerate(fills):
        k = kin(T, 0.2 + i * 0.1)
        cx = 300 + i * 264
        x0, x1, y0, y1 = cx - 85, cx + 85, 430, 700
        lvl = min(f, clamp((T - 0.8) / 5.5) * rates[i] / 4.0)
        wy = y1 - (y1 - y0) * lvl
        if wy < y1 - 5: d.rectangle([x0 + 4, wy, x1 - 4, y1 - 4], fill=F(mix(BG, ELEC, 0.45), k))
        d.line([(x0, y0), (x0, y1), (x1, y1), (x1, y0)], fill=F(TXT, k), width=5)
        if labels[i]: S.text(d, (cx, 285), labels[i], 26, DIM, "Bold", "mm", k=k)
        # rain drops
        n = int(rates[i] * 2)
        for j in range(n):
            ph = ((T * 1.3 + j / n + i * 0.37) % 1.0)
            yy = 320 + (wy - 320) * ph
            if T > 0.8 and yy < wy - 8: dot(d, cx - 50 + (j * 37) % 100, yy, 6, LIGHT, k)
        if lvl >= 0.999:
            for j in range(3):
                ph = ((T * 1.5 + j / 3) % 1.0)
                dot(d, x1 + 12 + 20 * ph, y0 + 10 + 200 * ph * ph, 6, ELEC, 1 - ph)
                dot(d, x0 - 12 - 20 * ph, y0 + 10 + 200 * ph * ph, 6, ELEC, 1 - ph)
            S.text(d, (cx, 470), "FULL", 30, RED, "Bold", "mm", k=1.0)
        g = int(255 * clamp(lvl))
        d.rectangle([x0, 730, x1, 790], fill=F((g, g, g), k), outline=F(LINE, k), width=2)
    S.text(d, (100, 760), "pixel:", 26, DIM, "Bold", "lm", k=kin(T, 1.0))
    kw = kin(T, 6.2)
    S.text(d, (1360, 830), "full = pure white: a blown-out highlight", 28, RED, "Bold", "mm", k=kw)
    S.pill(d, (520, 840), "small phone pixel: thousands of electrons (typical)", 22, DIM, kin(T, 4.0))

def stopwatch(d, cx, cy, r, ang, k):
    ring(d, cx, cy, r, AMBER, k, 5)
    d.rectangle([cx - 12, cy - r - 22, cx + 12, cy - r - 6], fill=F(AMBER, k))
    d.line([cx, cy, cx + r * 0.75 * math.sin(ang), cy - r * 0.75 * math.cos(ang)], fill=F(TXT, k), width=5)
    dot(d, cx, cy, 6, TXT, k)

def s_exposure(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 2 · PHOTONS TO ELECTRONS", "Three ways to set the exposure", "Exposure time sets how long pixels collect. The aperture is fixed on most phones. Gain (ISO) amplifies, noise included.", t, dur)
    cards = [("exposure time", ["how long the pixels", "collect light", "longer: brighter, but", "movement blurs"], AMBER, 0.3),
             ("aperture", ["the size of the", "opening for light", "fixed on most", "phone cameras"], CYAN, 2.2),
             ("gain (ISO)", ["amplifies the signal", "after collecting", "but it amplifies", "the noise too"], PURPLE, 4.2)]
    for i, (title, lines, c, st) in enumerate(cards):
        k = kin(T, st)
        x0 = 160 + i * 560
        cx = x0 + 240
        S.box(d, (x0, 270, x0 + 480, 800), PANEL, c, 16, 3, k)
        S.text(d, (cx, 315), title, 38, c, "Bold", "mm", k=k)
        if i == 0:
            stopwatch(d, cx, 450, 80, T * 1.2, k)
        elif i == 1:
            ring(d, cx, 450, 90, CYAN, k, 5)
            dot(d, cx, 450, 46, mix(BG, LIGHT, 0.6), k)
            for a in range(6):
                ang = a * math.pi / 3
                d.line([cx + 50 * math.cos(ang), 450 + 50 * math.sin(ang), cx + 88 * math.cos(ang + 0.5), 450 + 88 * math.sin(ang + 0.5)], fill=F(CYAN, k), width=4)
        else:
            d.polygon([(cx - 70, 380), (cx - 70, 520), (cx + 80, 450)], fill=F(mix(BG, PURPLE, 0.3), k), outline=F(PURPLE, k))
            d.line([(cx - 70, 380), (cx - 70, 520), (cx + 80, 450), (cx - 70, 380)], fill=F(PURPLE, k), width=4)
            S.text(d, (cx - 30, 450), "×", 40, TXT, "Bold", "mm", k=k)
            d.line([cx - 130, 450, cx - 70, 450], fill=F(TXT, k), width=3)
            d.line([cx + 80, 450, cx + 140, 450], fill=F(TXT, k), width=5)
        for j, ln in enumerate(lines):
            S.text(d, (cx, 600 + j * 45 + (20 if j >= 2 else 0)), ln, 28, TXT if j < 2 else c, "Medium" if j < 2 else "Bold", "mm", k=kin(T, st + 0.5 + (0.6 if j >= 2 else 0)))

# ---------------- chapter 3: colour ----------------
def s_colorblind(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 3 · COLOUR", "A pixel can't tell colours apart", "Red, green or blue: any of them can free an electron, just the same. The pixel only knows how many it collected.", t, dur)
    srcs = [(560, "red light", RC), (960, "green light", GC), (1360, "blue light", BC)]
    px = (760, 560, 1160, 760)
    k = kin(T, 0.2)
    S.box(d, px, PANEL, ELEC, 14, 3, k)
    S.text(d, (960, 595), "one pixel", 26, ELEC, "Bold", "mm", k=k)
    count = 0
    for i, (x, lab, c) in enumerate(srcs):
        st = 0.8 + i * 1.3
        S.text(d, (x, 280), lab, 30, c, "Bold", "mm", k=kin(T, st - 0.3))
        a, b = (x, 320), (960 + (i - 1) * 90, 560)
        u = kin(T, st, 0.9)
        if u > 0 and T < st + 1.2:
            wavy(d, a, b, c, 1.0, u, 9, 30, 4)
        if T >= st + 0.9:
            count += 1
            ue = kin(T, st + 0.9, 0.6)
            electron(d, 960 + (i - 1) * 90, 600 + 70 * ue, 1.0, 14)
    S.text(d, (960, 720), f"electrons: {count}", 34, ELEC, "Bold", "mm", mono=True, k=kin(T, 1.6))
    kq = kin(T, 5.6)
    S.text(d, (1200, 620), "which colours?", 30, AMBER, "Bold", "lm", k=kq)
    S.text(d, (1200, 665), "no idea", 30, RED, "Bold", "lm", k=kq)
    S.text(d, (W // 2, 820), "a bare sensor sees the world in black and white", 30, TXT, "Bold", "mm", k=kin(T, 6.4))

def s_bayer(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 3 · COLOUR", "A mosaic of colour filters", "Each pixel gets one filter: red, green or blue. The common Bayer pattern repeats a 2×2 tile with two greens.", t, dur)
    x0, y0, cs = 200, 290, 70
    for r in range(7):
        for c in range(8):
            kk = kin(T, 0.4 + (r + c) * 0.08, 0.3)
            cell(d, x0 + c * cs, y0 + r * cs, cs, cs, bayer(r, c), kk, 26)
    kh = kin(T, 2.4)
    if kh > 0:
        d.rectangle([x0 + 2 * cs - 3, y0 + 2 * cs - 3, x0 + 4 * cs + 3, y0 + 4 * cs + 3], outline=F(AMBER, kh), width=6)
        d.line([(x0 + 4 * cs + 3, y0 + 2 * cs), (980, 300)], fill=F(mix(BG, AMBER, 0.6), kh), width=2)
        d.line([(x0 + 4 * cs + 3, y0 + 4 * cs), (980, 600)], fill=F(mix(BG, AMBER, 0.6), kh), width=2)
    kt = kin(T, 2.8)
    for r in range(2):
        for c in range(2):
            cell(d, 980 + c * 150, 300 + r * 150, 150, 150, bayer(r, c), kt, 64)
    rows = [("1 red", RC), ("2 green", GC), ("1 blue", BC)]
    for i, (s, c) in enumerate(rows):
        S.text(d, (1360, 345 + i * 100), s, 44, c, "Bold", "lm", k=kin(T, 3.4 + i * 0.4))
    S.text(d, (980, 690), "why extra green?", 32, AMBER, "Bold", "lm", k=kin(T, 5.2))
    S.text(d, (980, 740), "our eyes are most sensitive to green", 30, TXT, "Medium", "lm", k=kin(T, 5.6))

def s_demosaic(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 3 · COLOUR", "Filling in the missing colours", "Each pixel measured one colour. The other two are estimated from its neighbours: this is called demosaicing.", t, dur)
    x0, y0, cs = 220, 290, 100
    vals = {(1, 2): 120, (3, 2): 124, (2, 1): 118, (2, 3): 122, (1, 1): 60, (1, 3): 64, (3, 1): 58, (3, 3): 62, (2, 2): 180}
    kg, kb = kin(T, 2.0), kin(T, 4.0)
    for r in range(5):
        for c in range(5):
            L = bayer(r, c)
            hot = (r, c) == (2, 2) or ((r, c) in vals and ((L == "G" and kg > 0) or (L == "B" and kb > 0)))
            cell(d, x0 + c * cs, y0 + r * cs, cs, cs, L, kin(T, 0.2 + (r + c) * 0.05), 0, 0.85 if hot else 0.3)
            if (r, c) in vals:
                kv = kin(T, 0.8) if (r, c) == (2, 2) else (kg if L == "G" else kb)
                S.text(d, (x0 + c * cs + cs / 2, y0 + r * cs + cs / 2), str(vals[(r, c)]), 30, BG, "Bold", "mm", mono=True, k=kv)
    kc = kin(T, 0.8)
    if kc > 0: d.rectangle([x0 + 2 * cs - 4, y0 + 2 * cs - 4, x0 + 3 * cs + 4, y0 + 3 * cs + 4], outline=F(AMBER, kc), width=6)
    tx = 820
    S.text(d, (tx, 330), "this pixel measured:  red = 180", 32, RC, "Bold", "lm", k=kc)
    S.text(d, (tx, 420), "green ≈ average of 4 greens", 32, GC, "Bold", "lm", k=kg)
    S.text(d, (tx, 465), "(120 + 124 + 118 + 122) ÷ 4 = 121", 28, TXT, "Medium", "lm", mono=True, k=kin(T, 2.6))
    S.text(d, (tx, 555), "blue ≈ average of 4 blues", 32, BC, "Bold", "lm", k=kb)
    S.text(d, (tx, 600), "(60 + 64 + 58 + 62) ÷ 4 = 61", 28, TXT, "Medium", "lm", mono=True, k=kin(T, 4.6))
    kr = kin(T, 5.6)
    S.box(d, (tx, 660, tx + 110, 760), (180, 121, 61), AMBER, 10, 3, kr)
    S.text(d, (tx + 140, 690), "full colour: (180, 121, 61)", 30, TXT, "Bold", "lm", mono=True, k=kr)
    S.text(d, (tx + 140, 735), "real phones use smarter, edge-aware methods", 24, DIM, "Medium", "lm", k=kin(T, 6.4))
    S.pill(d, (1660, 330), "example values", 22, DIM, kc)

# ---------------- chapter 4: reading out ----------------
def s_readout(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 4 · READING OUT", "One row at a time", "Each pixel turns its charge into a voltage. Rows are read in turn, and a converter on each column turns it into a number.", t, dur)
    k = kin(T, 0.2)
    x0, y0, cw, ch, nc, nr = 380, 280, 110, 80, 8, 5
    row = int(clamp((T - 1.2) / 5.5) * nr - 1e-6) if T > 1.2 else -1
    for i in range(nc):
        d.line([x0 + i * cw + cw / 2, y0, x0 + i * cw + cw / 2, 740], fill=F(mix(BG, ELEC, 0.4), k), width=3)
    for r in range(nr):
        for c in range(nc):
            hot = r == row
            S.box(d, (x0 + c * cw + 6, y0 + r * ch + 6, x0 + (c + 1) * cw - 6, y0 + (r + 1) * ch - 6),
                  mix(PANEL, ELEC, 0.4) if hot else PANEL, ELEC if hot else LINE, 8, 2, k)
            tx, ty = x0 + c * cw + cw / 2, y0 + r * ch + ch / 2
            d.polygon([(tx - 12, ty - 14), (tx - 12, ty + 14), (tx + 14, ty)], fill=F(AMBER if hot else mix(BG, AMBER, 0.4), k))
    if row >= 0:
        y = y0 + row * ch + ch / 2
        S.arrow(d, (180, y), (x0 - 10, y), AMBER, 6, 1.0)
        S.text(d, (180, y - 34), "row select", 24, AMBER, "Bold", "lm")
    for c in range(nc):
        S.box(d, (x0 + c * cw + 12, 740, x0 + (c + 1) * cw - 12, 800), PANEL, DIG, 8, 3, kin(T, 0.8))
        S.text(d, (x0 + c * cw + cw / 2, 770), "ADC", 22, DIG, "Bold", "mm", k=kin(T, 0.8))
        if row >= 0:
            v = 300 + ((row * 7 + c * 13) * 97) % 3600
            S.text(d, (x0 + c * cw + cw / 2, 835), str(v), 24, TXT, "Bold", "mm", mono=True)
    notes = [("each pixel:", "charge → voltage", AMBER, 1.4), ("one row at a time", "onto the column lines", ELEC, 2.8), ("each column:", "voltage → number", DIG, 4.2)]
    for i, (a, b, c, st) in enumerate(notes):
        kk = kin(T, st)
        S.text(d, (1300, 320 + i * 150), a, 30, c, "Bold", "lm", k=kk)
        S.text(d, (1300, 365 + i * 150), b, 30, TXT, "Medium", "lm", k=kk)
    S.text(d, (1300, 800), "(ADC = analogue-to-", 22, DIM, "Medium", "lm", k=kin(T, 4.2))
    S.text(d, (1300, 830), "digital converter)", 22, DIM, "Medium", "lm", k=kin(T, 4.2))

def s_rolling(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 4 · READING OUT", "The top is captured before the bottom", "Rows are exposed and read in turn, so fast-moving things can come out slanted. This is the rolling shutter effect.", t, dur)
    k = kin(T, 0.2)
    P1 = (200, 310, 760, 790)
    P2 = (1060, 310, 1620, 790)
    S.box(d, P1, (14, 20, 40), LINE, 12, 3, k)
    S.box(d, P2, (14, 20, 40), LINE, 12, 3, k)
    S.text(d, ((P1[0] + P1[2]) / 2, 280), "the real object, moving fast", 28, TXT, "Bold", "mm", k=k)
    S.text(d, ((P2[0] + P2[2]) / 2, 280), "what the sensor records", 28, TXT, "Bold", "mm", k=k)
    t0, t1 = 1.0, 7.0
    def bx(tt): return 260 + 380 * clamp((tt - t0) / (t1 - t0))
    x = bx(T)
    if k > 0: d.rectangle([x, P1[1] + 30, x + 60, P1[3] - 30], fill=F(AMBER, k))
    S.arrow(d, (x + 80, 550), (x + 140, 550), AMBER, 5, k * (1.0 if T < t1 else 0.0))
    scan = clamp((T - t0) / (t1 - t0))
    ys, ye = P2[1] + 30, P2[3] - 30
    yy = ys
    while yy < ys + (ye - ys) * scan:
        tt = t0 + (yy - ys) / (ye - ys) * (t1 - t0)
        xx = bx(tt) + (P2[0] - P1[0])
        d.rectangle([xx, yy, xx + 60, yy + 8], fill=AMBER)
        yy += 8
    if 0 < scan < 1:
        sy = ys + (ye - ys) * scan
        d.line([P2[0] + 6, sy, P2[2] - 6, sy], fill=CYAN, width=4)
        S.text(d, (P2[2] + 20, sy), "reading", 24, CYAN, "Bold", "lm")
    S.text(d, (W // 2, 840), "first rows early ··· last rows a little later", 28, DIM, "Medium", "mm", k=kin(T, 7.2))

def s_adc(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 4 · READING OUT", "Raw data: one number per pixel", "Out comes one number per pixel, often 10 to 12 bits. And the numbers are linear: twice the light, twice the number.", t, dur)
    k = kin(T, 0.2)
    lvl = kin(T, 0.6, 1.6) * 0.59
    S.box(d, (220, 320, 320, 760), PANEL, ELEC, 10, 3, k)
    if lvl > 0: d.rectangle([226, 754 - 428 * lvl, 314, 754], fill=F(mix(BG, ELEC, 0.6), k))
    S.text(d, (270, 795), "pixel voltage", 26, ELEC, "Bold", "mm", k=k)
    S.arrow(d, (340, 540), (500, 540), DIM, 5, kin(T, 2.0))
    ka = kin(T, 2.2)
    S.box(d, (520, 470, 760, 610), PANEL, DIG, 14, 3, ka)
    S.text(d, (640, 540), "converter", 32, DIG, "Bold", "mm", k=ka)
    S.arrow(d, (780, 540), (860, 540), DIM, 5, kin(T, 2.8))
    kn = kin(T, 3.0)
    S.box(d, (880, 480, 1120, 600), PANEL, AMBER, 14, 3, kn)
    S.text(d, (1000, 540), str(int(2431 * kn)), 56, AMBER, "Bold", "mm", mono=True, k=kn)
    S.text(d, (1000, 650), "12-bit: 0 to 4,095", 26, TXT, "Medium", "mm", k=kn)
    S.pill(d, (1000, 420), "example value", 22, DIM, kn)
    # linear graph
    kg = kin(T, 4.2)
    gx0, gy0, gx1, gy1 = 1260, 760, 1760, 330
    d.line([gx0, gy1, gx0, gy0, gx1, gy0], fill=F(LINE, kg), width=3)
    S.text(d, (gx0, gy1 - 30), "number", 24, DIM, "Bold", "lm", k=kg)
    S.text(d, (gx1, gy0 + 30), "light →", 24, DIM, "Bold", "rm", k=kg)
    u = kin(T, 4.6, 1.2)
    if u > 0: d.line([gx0, gy0, gx0 + (gx1 - gx0) * u, gy0 - (gy0 - gy1) * u], fill=F(AMBER, 1.0), width=5)
    kp = kin(T, 6.0)
    for f in (0.3, 0.6):
        px, py = gx0 + (gx1 - gx0) * f, gy0 - (gy0 - gy1) * f
        dot(d, px, py, 10, GREEN, kp)
        S.text(d, (px + 20, py + 26), f"{'×1' if f == 0.3 else '×2'}", 26, GREEN, "Bold", "lm", k=kp)
    S.text(d, (gx0, 830), "linear: twice the light, twice the number", 26, GREEN, "Bold", "lm", k=kp)

# ---------------- chapter 5: noise ----------------
def noisy_panel(d, x0, y0, nx, ny, cs, base, noise, k):
    for j in range(ny):
        for i in range(nx):
            g = int(clamp(base + noise[j, i], 0, 255))
            d.rectangle([x0 + i * cs, y0 + j * cs, x0 + (i + 1) * cs - 3, y0 + (j + 1) * cs - 3], fill=F((g, g, g), k))

def s_noise(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 5 · FIGHTING NOISE", "Light arrives at random", "Photons land at random. The fewer a pixel catches, the bigger the variation compared with the signal.", t, dur)
    fr = int(T * 3) % 12
    kl = kin(T, 0.4)
    S.text(d, (530, 290), "bright: ~10,000 photons per pixel", 28, TXT, "Bold", "mm", k=kl)
    noisy_panel(d, 200, 330, 10, 6, 66, 200, NOISE_BRIGHT[fr], kl)
    S.text(d, (530, 750), "varies by ~100: about 1%", 30, GREEN, "Bold", "mm", k=kin(T, 1.6))
    kr = kin(T, 2.8)
    S.text(d, (1390, 290), "dim: ~100 photons per pixel", 28, TXT, "Bold", "mm", k=kr)
    noisy_panel(d, 1060, 330, 10, 6, 66, 200, NOISE_DIM[fr], kr)
    S.text(d, (1390, 750), "varies by ~10: about 10%", 30, RED, "Bold", "mm", k=kin(T, 4.0))
    S.pill(d, (960, 820), "typical variation ≈ square root of the count · dim panel brightened to match", 22, DIM, kin(T, 5.4))

def s_binning(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 5 · FIGHTING NOISE", "In the dark, team up", "Many phone sensors group four same-colour pixels. In dim light, each group is added up and used as one bigger pixel.", t, dur)
    x0, y0, cs = 200, 320, 60
    for r in range(8):
        for c in range(8):
            cell(d, x0 + c * cs, y0 + r * cs, cs, cs, bayer(r // 2, c // 2), kin(T, 0.3 + (r + c) * 0.04, 0.3), 0, 0.6)
    kg = kin(T, 2.0)
    if kg > 0:
        for r in range(4):
            for c in range(4):
                d.rectangle([x0 + c * 2 * cs, y0 + r * 2 * cs, x0 + (c + 1) * 2 * cs, y0 + (r + 1) * 2 * cs], outline=F(TXT, kg), width=4)
    S.text(d, (x0 + 4 * cs, 285), "48 MP: every pixel separate", 28, TXT, "Bold", "mm", k=kin(T, 0.3))
    ka = kin(T, 3.2)
    S.arrow(d, (720, 560), (1060, 560), AMBER, 7, ka)
    S.text(d, (890, 510), "dim light:", 28, AMBER, "Bold", "mm", k=ka)
    S.text(d, (890, 615), "add each group of 4", 28, AMBER, "Bold", "mm", k=ka)
    x1, cs2 = 1100, 120
    for r in range(4):
        for c in range(4):
            cell(d, x1 + c * cs2, y0 + r * cs2, cs2, cs2, bayer(r, c), kin(T, 3.8 + (r + c) * 0.05, 0.3), 36, 0.75)
    S.text(d, (x1 + 2 * cs2, 285), "12 MP: each group as one pixel", 28, TXT, "Bold", "mm", k=kin(T, 3.8))
    S.text(d, (x1 + 2 * cs2, 830), "4× the light per pixel: less noise", 28, GREEN, "Bold", "mm", k=kin(T, 5.4))
    S.pill(d, (x0 + 4 * cs, 830), "example resolutions", 22, DIM, kin(T, 4.4))

def s_stack(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 5 · FIGHTING NOISE", "Take several photos, keep one", "Phones often capture a quick burst, line the frames up and merge them. Averaging 4 frames roughly halves random noise.", t, dur)
    for i in range(4):
        kk = kin(T, 0.3 + i * 0.5)
        ox = 0 if T > 3.0 else (i - 1.5) * 8 * (1 - kin(T, 2.4, 0.6))
        x0, y0 = 200 + i * 36 + ox, 320 + i * 36
        S.box(d, (x0 - 4, y0 - 4, x0 + 364, y0 + 244), PANEL, LINE, 6, 2, kk)
        draw_photo(d, x0, y0, 360, 240, 12, 8, kk, noise=NOISE_FRAMES[i])
    S.text(d, (470, 720), "a quick burst of frames", 28, TXT, "Bold", "mm", k=kin(T, 1.0))
    ka = kin(T, 2.6)
    S.arrow(d, (760, 520), (1000, 520), AMBER, 7, ka)
    S.text(d, (880, 470), "align + average", 28, AMBER, "Bold", "mm", k=ka)
    kr = kin(T, 3.6)
    avg = sum(NOISE_FRAMES) / 4.0
    S.box(d, (1076, 336, 1564, 664), PANEL, GREEN, 8, 3, kr)
    draw_photo(d, 1080, 340, 480, 320, 12, 8, kr, noise=avg)
    S.text(d, (1320, 720), "merged: noise roughly halved", 28, GREEN, "Bold", "mm", k=kr)
    S.text(d, (W // 2, 820), "frames at different exposures can be merged too: HDR and night modes", 28, TXT, "Medium", "mm", k=kin(T, 5.6))

# ---------------- chapter 6: making the photo ----------------
def s_isp(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 6 · MAKING THE PHOTO", "The image signal processor", "A dedicated part of the phone's chip turns raw numbers into a photo: a pipeline of steps, for millions of pixels.", t, dur)
    items = [("raw numbers", DIG), ("black level", DIM), ("fill in colours", GC), ("white balance", AMBER),
             ("reduce noise", RED), ("tone curve", CYAN), ("sharpen", BLUE), ("compress", PURPLE)]
    pos = []
    for i in range(8):
        if i < 4: x, y = 170 + i * 400, 320
        else: x, y = 170 + (7 - i) * 400, 560
        pos.append((x, y))
    for i, ((lab, c), (x, y)) in enumerate(zip(items, pos)):
        kk = kin(T, 0.4 + i * 0.6)
        S.box(d, (x, y, x + 340, y + 120), PANEL, c, 14, 3, kk)
        S.text(d, (x + 170, y + 60), lab, 32, c if c != DIM else TXT, "Bold", "mm", k=kk)
        if i < 7:
            ka = kin(T, 0.8 + i * 0.6)
            nx, ny = pos[i + 1]
            if i < 3: S.arrow(d, (x + 345, y + 60), (nx - 5, ny + 60), DIM, 4, ka)
            elif i == 3: S.arrow(d, (x + 170, y + 125), (nx + 170, ny - 5), DIM, 4, ka)
            else: S.arrow(d, (x - 5, y + 60), (nx + 345, ny + 60), DIM, 4, ka)
    S.pill(d, (960, 760), "a typical order; the details vary from phone to phone", 22, DIM, kin(T, 5.6))

def s_wb(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 6 · MAKING THE PHOTO", "White balance", "Under warm indoor light, white paper gives a strong red signal and a weak blue one. Gains on each colour fix it.", t, dur)
    k = kin(T, 0.2)
    S.box(d, (180, 330, 460, 610), (226, 176, 116), LINE, 10, 3, k)
    S.text(d, (320, 650), "raw: looks orange", 28, AMBER, "Bold", "mm", k=k)
    before, gains = [200, 160, 100], [0.8, 1.0, 1.6]
    cols, labs = [RC, GC, BC], ["R", "G", "B"]
    base = 700
    for i in range(3):
        kk = kin(T, 1.0 + i * 0.3)
        x = 560 + i * 100
        h = before[i] * 1.5 * kk
        d.rectangle([x, base - h, x + 70, base], fill=F(cols[i], kk))
        S.text(d, (x + 35, base - h - 24), str(before[i]), 26, TXT, "Bold", "mm", mono=True, k=kk)
        S.text(d, (x + 35, base + 30), labs[i], 28, cols[i], "Bold", "mm", k=kk)
    ka = kin(T, 2.8)
    S.arrow(d, (880, 520), (1010, 520), AMBER, 6, ka)
    S.text(d, (945, 470), "× gains", 28, AMBER, "Bold", "mm", k=ka)
    for i in range(3):
        kk = kin(T, 3.4 + i * 0.4)
        x = 1040 + i * 100
        v = before[i] * gains[i]
        h = v * 1.5 * kk
        d.rectangle([x, base - h, x + 70, base], fill=F(cols[i], kk))
        S.text(d, (x + 35, base - h - 24), str(int(v)), 26, TXT, "Bold", "mm", mono=True, k=kk)
        S.text(d, (x + 35, base + 30), f"×{gains[i]}", 26, cols[i], "Bold", "mm", k=kk)
    kf = kin(T, 5.2)
    S.box(d, (1440, 330, 1720, 610), (212, 212, 212), LINE, 10, 3, kf)
    S.text(d, (1580, 650), "balanced: neutral", 28, GREEN, "Bold", "mm", k=kf)
    S.pill(d, (960, 810), "example values", 22, DIM, kin(T, 1.6))

def s_tone(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 6 · MAKING THE PHOTO", "Bending the tones", "Raw numbers are linear, but we notice changes in dark tones far more. A tone curve lifts the shadows and eases the highlights.", t, dur)
    k = kin(T, 0.2)
    gx0, gy0, gx1, gy1 = 220, 780, 760, 300
    d.line([gx0, gy1, gx0, gy0, gx1, gy0], fill=F(LINE, k), width=3)
    S.text(d, (gx0, gy1 - 28), "output brightness", 24, DIM, "Bold", "lm", k=k)
    S.text(d, (gx1, gy0 + 30), "raw value →", 24, DIM, "Bold", "rm", k=k)
    for x in range(gx0, gx1, 24):
        u = (x - gx0) / (gx1 - gx0)
        d.line([x, gy0 - (gy0 - gy1) * u, x + 12, gy0 - (gy0 - gy1) * min(1, u + 12 / (gx1 - gx0))], fill=F(DIM, k), width=3)
    uc = kin(T, 1.2, 1.6)
    pts = []
    for i in range(0, 101):
        u = i / 100
        if u > uc: break
        v = u ** (1 / 2.2)
        pts.append((gx0 + (gx1 - gx0) * u, gy0 - (gy0 - gy1) * v))
    if len(pts) > 1: d.line(pts, fill=AMBER, width=6, joint="curve")
    S.text(d, (420, 380), "tone curve", 28, AMBER, "Bold", "mm", k=kin(T, 2.6))
    S.text(d, (640, 620), "straight line", 24, DIM, "Bold", "mm", k=kin(T, 2.6))
    def strip(y, fn, kk, lab, col):
        if kk <= 0: return
        for x in range(1000, 1760, 4):
            u = (x - 1000) / 760
            g = int(255 * fn(u))
            d.rectangle([x, y, x + 4, y + 80], fill=F((g, g, g), kk))
        d.rectangle([1000, y, 1760, y + 80], outline=F(LINE, kk), width=2)
        S.text(d, (1000, y - 28), lab, 26, col, "Bold", "lm", k=kk)
    strip(360, lambda u: u ** 2.2, kin(T, 3.2), "raw shown as-is: too dark", RED)
    strip(540, lambda u: u, kin(T, 4.2), "after the tone curve", GREEN)
    S.text(d, (1000, 700), "modern phones also adjust each area separately,", 26, TXT, "Medium", "lm", k=kin(T, 5.6))
    S.text(d, (1000, 740), "so a bright window and a dim room both look right", 26, TXT, "Medium", "lm", k=kin(T, 5.6))

def s_jpeg(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "STEP 6 · MAKING THE PHOTO", "Squeeze it into a file", "Uncompressed, a 12 megapixel photo is about 36 MB. JPEG keeps what our eyes notice and shrinks it to a few MB.", t, dur)
    rows = [("4,000 × 3,000 pixels", TXT), ("× 3 colours × 1 byte each", TXT), ("= 36,000,000 bytes ≈ 36 MB", AMBER)]
    for i, (s, c) in enumerate(rows):
        S.text(d, (200, 330 + i * 70), s, 38, c, "Bold", "lm", mono=True, k=kin(T, 0.4 + i * 0.8))
    S.pill(d, (300, 265), "example", 22, DIM, kin(T, 0.4))
    kb = kin(T, 3.0)
    w1 = 900 * kin(T, 3.0, 0.8)
    if kb > 0: d.rounded_rectangle([200, 600, 200 + max(w1, 8), 660], 10, fill=F(mix(BG, AMBER, 0.7), kb))
    S.text(d, (1120, 630), "uncompressed", 28, AMBER, "Bold", "lm", k=kb)
    kj = kin(T, 4.4)
    if kj > 0: d.rounded_rectangle([200, 700, 200 + 900 * 3 / 36, 760], 10, fill=F(mix(BG, GREEN, 0.8), kj))
    S.text(d, (300 + 30, 730), "JPEG: a few MB (typical)", 28, GREEN, "Bold", "lm", k=kj)
    kp = kin(T, 5.4)
    if kp > 0:
        draw_photo(d, 1260, 300, 480, 240, 48, 24, kp)
        for x in range(1260, 1741, 80): d.line([x, 300, x, 540], fill=F(BG, kp), width=2)
        for y in range(300, 541, 80): d.line([1260, y, 1740, y], fill=F(BG, kp), width=2)
        d.rectangle([1420, 380, 1500, 460], outline=F(AMBER, kp), width=5)
    S.text(d, (1500, 575), "works on 8 × 8 pixel blocks", 26, TXT, "Bold", "mm", k=kp)

def s_recap(d, t, dur):
    T = tl(t, dur)
    S.chrome(d, "RECAP", "From light to a photo", "Focus the light. Turn photons into electrons. Filter for colour. Read out numbers. Fight the noise. Process the photo.", t, dur)
    stg = [("Focus", CYAN), ("Collect", AMBER), ("Colour", GREEN), ("Read out", BLUE), ("Denoise", RED), ("Process", PURPLE)]
    x0, x1, y = 220, 1700, 380
    d.line([x0, y, x0 + (x1 - x0) * kin(T, 0.3, 5.0), y], fill=LINE, width=6)
    for i, (nm, c) in enumerate(stg):
        kk = kin(T, 0.6 + i * 0.8)
        x = x0 + i * (x1 - x0) / 5
        dot(d, x, y, 24, c, kk)
        S.text(d, (x, y - 62), nm, 36, c, "Bold", "mm", k=kk)
    S.text(d, (W // 2, 570), "millions of pixels, each just counting light", 40, TXT, "Bold", "mm", k=kin(T, 5.6))
    S.text(d, (W // 2, 650), "usually turned into a photo in under a second", 40, AMBER, "Bold", "mm", k=kin(T, 6.4))

def s_end(d, t, dur):
    T = tl(t, dur)
    k = kin(T, 0.3, 1.0)
    S.text(d, (W // 2, 400), "NEXT EPISODE", 34, CYAN, "Bold", "mm", k=k)
    S.text(d, (W // 2, 500), "How does a microwave oven", 72, TXT, "Bold", "mm", k=k)
    S.text(d, (W // 2, 590), "actually heat your food?", 72, TXT, "Bold", "mm", k=k)
    S.text(d, (W // 2, 740), "Subscribe so you don't miss it", 36, DIM, "Medium", "mm", k=kin(T, 2.0, 1.0))

SCENES = [("01_hook", s_hook, 8), ("02_cover", s_cover, 8),
          ("03_lens", s_lens, 8), ("04_pixels", s_pixels, 8), ("05_microlens", s_microlens, 8), ("06_bsi", s_bsi, 8),
          ("07_photodiode", s_photodiode, 8), ("08_well", s_well, 8), ("09_exposure", s_exposure, 8),
          ("10_colorblind", s_colorblind, 8), ("11_bayer", s_bayer, 8), ("12_demosaic", s_demosaic, 8),
          ("13_readout", s_readout, 8), ("14_rolling", s_rolling, 8), ("15_adc", s_adc, 8),
          ("16_noise", s_noise, 8), ("17_binning", s_binning, 8), ("18_stack", s_stack, 8),
          ("19_isp", s_isp, 8), ("20_wb", s_wb, 8), ("21_tone", s_tone, 8), ("22_jpeg", s_jpeg, 8),
          ("23_recap", s_recap, 8), ("24_end", s_end, 6)]

NARRATION = {
 "01_hook": "Here's something strange about the camera in your phone. Its sensor is no bigger than a fingernail, and it has millions of pixels. But not one of those pixels can see colour. Each one only measures how much light lands on it. So how does that become a sharp, colourful photo, in a fraction of a second? Let's go through it, step by step.",
 "02_cover": "Here's the plan. First, how the lens gets light onto the sensor. Then, how each pixel turns light into electric charge. Then, the clever trick that gives us colour. Then, how millions of pixels are read out as numbers. Then, how phones fight noise. And finally, how all those numbers become the photo you see.",
 "03_lens": "Step one: light in. Light from every point in the scene spreads out in all directions. The lens bends that light, so everything from one point comes back together at one point on the sensor. That's a focused image. It actually lands upside down, but the camera simply reads it out the other way round. And a phone's lens is really a stack of several small lenses, which a tiny motor nudges back and forth to focus.",
 "04_pixels": "Zoom in on the sensor, and it's a grid of pixels. A twelve megapixel sensor, for example, has four thousand columns and three thousand rows. In a phone, each pixel is tiny: typically around one micrometre across, many times thinner than a human hair. And each one has a simple job: measure how much light lands on it during the photo.",
 "05_microlens": "But not all of a pixel's surface can catch light. So each pixel wears its own tiny lens, called a microlens. It gathers light from the whole pixel and funnels it down onto the light-sensitive part. Under the microlens sits a colour filter, which we'll come back to. And under that, in the silicon, is the part that does the real work: the photodiode.",
 "06_bsi": "There's one more trick. Each pixel also needs wiring, to control it and read it out. In older designs, that wiring sat on top, between the light and the photodiode, and blocked some of the light. Modern phone sensors are built the other way round. The chip is flipped, so light comes in from the back, and the wiring is underneath, out of the way. That's called back-side illumination.",
 "07_photodiode": "Step two: photons to electrons. Light arrives as tiny packets of energy called photons. When a photon hits the silicon in the photodiode, it can knock an electron loose. Not every photon does, but many do. The pixel holds on to those freed electrons, and keeps collecting them for as long as the exposure lasts. More light means more photons, and more electrons.",
 "08_well": "Think of each pixel as a bucket in the rain. Bright parts of the scene fill their buckets quickly. Dark parts barely get a few drops. But a bucket can only hold so much. A small phone pixel typically holds thousands of electrons. Once it's full, any extra light is simply lost, and that part of the photo comes out as pure white. That's a blown-out highlight.",
 "09_exposure": "So the camera has to choose the exposure. It can change the exposure time: how long the pixels collect light. Longer is brighter, but anything moving gets blurred. Most phone cameras have a fixed aperture, so the size of the opening usually stays the same. And it can change the gain, often called I S O, which amplifies the signal. But that amplifies the noise too.",
 "10_colorblind": "Step three: colour. Here's the catch. A photodiode can't tell colours apart. A red photon, a green photon, or a blue photon can each free an electron, and an electron is just an electron. The pixel only knows how many it collected, not what colour the light was. On its own, the sensor would see the world in black and white.",
 "11_bayer": "The fix is a mosaic of tiny colour filters, one over each pixel. Each filter lets through mostly red, mostly green, or mostly blue light. The most common layout is called the Bayer pattern. It repeats a two by two tile: one red, one blue, and two green. Why twice as much green? Because our eyes are most sensitive to green, and it carries most of the detail we notice.",
 "12_demosaic": "That means every pixel measures just one colour, and is missing the other two. So the camera fills them in. For this red pixel, it estimates green from the four green neighbours around it, and blue from the four blue ones on the diagonals. This is called demosaicing. Real phones use much smarter methods, that follow edges, so fine detail stays sharp.",
 "13_readout": "Step four: reading out. After the exposure, each pixel turns its collected charge into a small voltage, using its own tiny amplifier. Then the sensor reads one row at a time. A whole row is connected to the column wires at once. At the bottom of each column, an analogue to digital converter turns that voltage into a number. Then on to the next row, thousands of rows, very fast.",
 "14_rolling": "Working row by row has a side effect. In most phone sensors, each row's exposure also starts and ends in turn, so the top of the picture is captured a little earlier than the bottom. Usually you'd never notice. But something moving very fast, like a spinning fan blade, can come out slanted or bent. That's called the rolling shutter effect.",
 "15_adc": "What comes out is raw data: one number per pixel, often with ten or twelve bits. With twelve bits, that's a value from zero to four thousand and ninety five. And these numbers are linear. Twice as much light gives roughly twice the number. But that's not how our eyes judge brightness, so a raw image, shown as it is, looks dark and flat. There's still work to do.",
 "16_noise": "Step five: fighting noise. Light doesn't arrive in a smooth stream. Photons land at random, like raindrops. If a pixel expects ten thousand photons, the count typically varies by about a hundred, around one percent. If it expects only a hundred, it varies by about ten: that's ten percent. That's why dim photos look grainy, and why tiny pixels, which catch less light, struggle in the dark.",
 "17_binning": "One fix is to team up. Many high resolution phone sensors arrange their colour filters in groups of four same-colour pixels. In bright light, the camera can use every pixel separately, for detail. In dim light, it adds up each group of four, and treats it as one bigger pixel. A forty eight megapixel sensor becomes a twelve megapixel one, with four times the light per pixel, and less noise.",
 "18_stack": "Phones have another trick: they often don't take just one picture. When you press the button, the camera may capture a quick burst of frames. Software lines them up and merges them. Random noise partly cancels out: averaging four frames roughly halves it. Frames taken at different exposures can be merged too, keeping detail in both bright skies and dark shadows. That's the idea behind night modes and H D R.",
 "19_isp": "Step six: making the photo. Now a dedicated part of the phone's chip, the image signal processor, takes over. It subtracts the sensor's black level. It fills in the missing colours. It balances the colours, reduces noise, adjusts the tones, and sharpens the edges. Then it compresses the result into a file. The exact steps and their order vary between phones.",
 "20_wb": "Take white balance. Indoor light bulbs are often warmer, more orange, than daylight. So a white sheet of paper indoors gives a strong red signal and a weak blue one. The camera estimates the colour of the light. Then it multiplies each colour channel by its own gain, until things that should be white or grey come out neutral again.",
 "21_tone": "Next, the tones. Remember, the raw numbers are linear. But we notice small changes in dark tones far more than in bright ones. So a tone curve lifts the shadows and gently squeezes the highlights together. Modern phones go further, adjusting different areas of the picture separately, so a bright window and a dim room can both look right in the same photo.",
 "22_jpeg": "Finally, compression. A twelve megapixel photo, with three colours at one byte each, is about thirty six megabytes uncompressed. Formats like J PEG shrink that to a few megabytes. J PEG works on small blocks of eight by eight pixels. It keeps the patterns our eyes notice most, and throws away fine detail that we mostly don't.",
 "23_recap": "Let's recap. The lens focused the light. Each pixel turned photons into electrons. A mosaic of colour filters gave every pixel one colour, and the other two were filled in. The sensor read out the charge, row by row, as numbers. Binning and burst merging fought the noise. And the image signal processor turned it all into a photo. Usually, in under a second.",
 "24_end": "Next episode: how does a microwave oven actually heat your food? Subscribe so you don't miss it.",
}
OUTPUT = "how_a_phone_camera_makes_a_photo_ep22_narrated.mp4"

def render(name, fn, dur): S.render_to("ep22", name, fn, dur)

if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(S.preview("ep22", SCENES))
