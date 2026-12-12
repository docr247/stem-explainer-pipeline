"""Tech 101, episode 42: How does a weather satellite see clouds at night? (infrared imaging and geostationary orbit).
Style: paper. Format: versus (visible light vs infrared, with a geostationary vs polar-orbit round)."""
import math, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import style
from style import clamp, ease, prog, pop, grow, mix
from ep5 import stamp, tick_mark, cross_mark
from ep15 import dashed, dot, poly, panel
from ep24 import card
from ep36 import waves_arcs

S = style.get("paper")
W, H, FPS = S.W, S.H, S.FPS
VOICE, SPEED, LANG = S.VOICE, S.SPEED, S.LANG

# one colour per idea, used the same way in every scene
VIS = S.HILITE          # visible light / sunlight
IR = S.BAD              # infrared / heat
WV = S.EXTRA            # water vapour channel
GEO = S.ACCENT          # geostationary orbit
POLAR = S.BLUE          # polar orbit
OK = S.GOOD
SPACE = (36, 42, 70)    # night sky panels
SAT = (96, 100, 124)    # satellite body
PANELC = (60, 92, 170)  # solar panels

# ---------------- timing helpers ----------------
BASE = 12.0
def tl(t, dur): return t * BASE / max(dur, 1e-6)
def kin(T, a, d=0.45): return prog(T, a, a + d)
def drop(T, a, dist=60): return (1 - pop(T, a, a + 0.6)) * dist
def popk(T, a, d=0.55): return pop(T, a, a + d)
def step_title(n, name): return f"STEP {n} · {name}"
def pastel(c, a=0.30, st=None): return mix((st or S).PANEL, c, a)

# ================= a made-up planet, drawn from data =================
# One invented weather scene (land, low cloud, high cloud, storm tops, a fog patch), turned into
# what each satellite channel would show. Nothing here is a real satellite image.
N = 480
_F = {}

def _noise(scale, seed):
    rng = np.random.default_rng(seed)
    m = max(3, N // scale)
    a = Image.fromarray((rng.random((m, m)) * 255).astype("uint8")).resize((N, N), Image.BICUBIC)
    a = np.asarray(a.filter(ImageFilter.GaussianBlur(max(1, scale / 4))), np.float32)
    return (a - a.min()) / (a.max() - a.min() + 1e-6)

def _blob(cx, cy, r):
    yy, xx = np.mgrid[0:N, 0:N] / N
    return np.exp(-(((xx - cx) ** 2 + (yy - cy) ** 2) / (r * r)))

def fields():
    if _F: return _F
    land = 0.7 * _noise(120, 1) + 0.3 * _noise(40, 2)
    land = land > np.quantile(land, 0.62)
    lo = 0.68 * _noise(70, 3) + 0.32 * _noise(18, 4)
    hi = 0.7 * _noise(110, 5) + 0.3 * _noise(22, 6)
    wv = 0.55 * _noise(110, 7) + 0.45 * _noise(30, 8)
    a_lo = np.clip((lo - np.quantile(lo, 0.48)) / 0.12, 0, 1)
    a_hi = np.clip((hi - np.quantile(hi, 0.68)) / 0.10, 0, 1)
    core = np.clip(_blob(0.34, 0.42, 0.07) + _blob(0.66, 0.62, 0.06), 0, 1) * np.clip(_noise(16, 9) * 1.6, 0, 1)
    a_hi = np.maximum(a_hi, np.clip(core * 1.5, 0, 1))
    land = land | (_blob(0.70, 0.30, 0.16) > 0.3)                      # make sure the fog sits over land
    fog = np.clip((_blob(0.70, 0.30, 0.09) * (0.6 + 0.4 * _noise(20, 10)) - 0.2) * 2.4, 0, 1) * (1 - a_hi)
    _F.update(land=land, a_lo=a_lo, a_hi=a_hi, core=core, fog=fog, wv=wv)
    return _F

def _shift(a, dx):
    return np.roll(a, int(dx), axis=1) if dx else a

def scene_rgb(kind, sun=1.0, drift=0, fogtrick=False):
    """kind: 'vis' (reflected sunlight), 'ir' (heat, cold = white), 'irc' (IR with colour for the coldest tops),
    'wv' (water vapour), 'fog' (3.9 minus 10.8 micrometre difference). sun: 0..1, the lit fraction from the right."""
    F = fields()
    land, fog = F["land"], F["fog"]
    a_lo, a_hi, core = _shift(F["a_lo"], drift * 0.6), _shift(F["a_hi"], drift), _shift(F["core"], drift)
    xx = np.mgrid[0:N, 0:N][1] / N
    if kind == "vis":
        base = np.where(land[..., None], np.array([118, 140, 86], np.float32), np.array([34, 70, 120], np.float32))
        alb = np.clip(0.80 * a_lo + 0.95 * a_hi + 0.80 * fog, 0, 1)[..., None]
        img = base * (1 - alb) + np.array([246, 246, 244], np.float32) * alb
        light = np.clip((xx - (1 - sun)) / 0.08 + 0.5, 0, 1) if sun < 1 else np.ones_like(xx)
        img = img * (0.04 + 0.96 * light[..., None])
    elif kind in ("ir", "irc"):
        Ts = np.where(land, 10.0, 17.0)                         # night-time surface temperatures, deg C
        T = Ts.copy()
        T = T * (1 - fog) + (Ts - 1.0) * fog                       # fog top: barely colder than the ground
        T = T * (1 - a_lo) + (17 - 6.5 * 1.8) * a_lo               # low cloud tops near 1.8 km
        Th = 17 - 6.5 * (9.5 + 3.5 * core)                         # high tops, 9.5 to 13 km
        T = T * (1 - a_hi) + Th * a_hi
        g = np.clip((30 - T) / 105, 0, 1)
        img = np.repeat((22 + 233 * g)[..., None], 3, axis=2)
        if kind == "irc":
            u = np.clip((-45 - T) / 30, 0, 1)[..., None]           # colder than -45 C gets colour
            ramp = np.array([250, 196, 40], np.float32) * (1 - u) + np.array([210, 40, 60], np.float32) * u
            img = np.where(u > 0, ramp, img)
        F["_T"] = T
    elif kind == "wv":
        moist = np.clip(0.7 * F["wv"] + 0.5 * a_hi, 0, 1)
        g = np.clip((moist - 0.25) / 0.6, 0, 1)
        img = np.array([28, 22, 46], np.float32) * (1 - g[..., None]) + np.array([236, 232, 250], np.float32) * g[..., None]
    else:  # fog product
        g = np.clip(fog * 1.1, 0, 1)
        img = np.repeat((30 + 50 * a_hi + 20 * a_lo)[..., None], 3, axis=2) * (1 - g[..., None]) + \
              np.array([250, 232, 120], np.float32) * g[..., None]
    return np.clip(img, 0, 255).astype("uint8")

_IC = {}
def earth(kind, size, disc=True, sun=1.0, drift=0, crop=None):
    key = (kind, size, disc, round(sun, 2), int(drift), crop)
    if key in _IC: return _IC[key]
    a = scene_rgb(kind, sun, drift)
    if crop: a = a[crop[1]:crop[3], crop[0]:crop[2]]
    im = Image.fromarray(a).resize((size, size) if crop is None or disc else (size, int(size * a.shape[0] / a.shape[1])), Image.BICUBIC)
    im = im.convert("RGBA")
    if disc:
        yy, xx = np.mgrid[0:size, 0:size]
        r = np.hypot(xx - size / 2 + 0.5, yy - size / 2 + 0.5) / (size / 2)
        arr = np.asarray(im, np.float32)
        arr[..., :3] *= (1 - 0.45 * np.clip(r, 0, 1) ** 6)[..., None]          # darker towards the edge
        arr[..., 3] = np.clip((1 - r) * size / 2, 0, 1) * 255
        im = Image.fromarray(arr.astype("uint8"), "RGBA")
    if len(_IC) > 400: _IC.clear()
    _IC[key] = im
    return im

def paste(d, im, xy, k=1.0):
    if k <= 0.01: return
    if k < 1:
        im = im.copy(); im.putalpha(im.getchannel("A").point(lambda a: int(a * clamp(k))))
    d._image.paste(im, (int(xy[0]), int(xy[1])), im)

def disc(d, kind, c, r, k=1.0, sun=1.0, drift=0, shadow=True, st=None):
    st = st or S
    if k <= 0.01: return
    if shadow: st.shadow(d, (c[0] - r, c[1] - r, c[0] + r, c[1] + r), k=k, ellipse=True)
    paste(d, earth(kind, int(2 * r), True, sun, drift), (c[0] - r, c[1] - r), k)

def square(d, kind, xy, k=1.0, sun=1.0, drift=0, crop=(60, 60, 420, 420), st=None):
    st = st or S
    if k <= 0.01: return
    x0, y0, x1, y1 = xy
    st.shadow(d, xy, 14, k)
    im = earth(kind, int(x1 - x0), False, sun, drift, crop).resize((int(x1 - x0), int(y1 - y0)), Image.BICUBIC)
    paste(d, im, (x0, y0), k)

# ---------------- drawing helpers ----------------
def satellite(d, c, s, k, ang=0.0, st=None, glow=None):
    """A generic weather satellite: body, two solar panels, an imager aperture facing down (towards Earth)."""
    st = st or S
    if k <= 0.01: return
    x, y = c
    for sg in (-1, 1):
        st.line(d, [(x + sg * s * 0.32, y), (x + sg * s * 0.55, y)], st.LINE, max(2, int(s * 0.04)), k)
        x0 = x + sg * s * 0.55
        x1 = x + sg * s * 1.35
        st.box(d, (min(x0, x1), y - s * 0.22, max(x0, x1), y + s * 0.22), PANELC, None, int(s * 0.04), 0, k)
        for q in range(1, 4):
            xx = x0 + (x1 - x0) * q / 4
            st.line(d, [(xx, y - s * 0.20), (xx, y + s * 0.20)], mix(PANELC, st.PANEL, 0.45), max(1, int(s * 0.02)), k)
    st.box(d, (x - s * 0.32, y - s * 0.38, x + s * 0.32, y + s * 0.34), SAT, None, int(s * 0.08), 0, k)
    st.box(d, (x - s * 0.22, y - s * 0.26, x + s * 0.22, y + s * 0.02), mix(SAT, st.PANEL, 0.35), None, int(s * 0.05), 0, k, shadow=False)
    st.box(d, (x - s * 0.14, y + s * 0.30, x + s * 0.14, y + s * 0.48), (52, 54, 70), None, int(s * 0.05), 0, k, shadow=False)
    if glow: st.circle(d, (x, y + s * 0.40), s * 0.06, glow, None, k=k, shadow=False)

def stars(d, xy, k, n=40, seed=3, st=None):
    st = st or S
    if k <= 0.01: return
    rng = np.random.default_rng(seed)
    x0, y0, x1, y1 = xy
    for _ in range(n):
        x, y = x0 + rng.random() * (x1 - x0), y0 + rng.random() * (y1 - y0)
        dot(d, (x, y), 1.5 + rng.random() * 2.5, mix(SPACE, (255, 255, 255), 0.4 + 0.5 * rng.random()), k, st=st)

def space_panel(d, xy, k, title=None, st=None):
    st = st or S
    st.box(d, xy, SPACE, None, 26, 0, k)
    stars(d, (xy[0] + 20, xy[1] + 20, xy[2] - 20, xy[3] - 20), k, int((xy[2] - xy[0]) * (xy[3] - xy[1]) / 9000), st=st)
    if title: st.text(d, (xy[0] + 28, xy[1] + 38), title, 28, (220, 224, 240), "Bold", "lm", k=k)

def ray(d, a, b, col, k, t=0.0, width=5, n=5, st=None):
    """Light travelling from a to b: a faint line with moving dashes."""
    st = st or S
    if k <= 0.01: return
    st.line(d, [a, b], mix(st.PANEL, col, 0.35), max(2, width - 2), k)
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    for q in range(n):
        u = (t * 0.5 + q / n) % 1
        p0 = (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u)
        u1 = min(1, u + 40 / max(L, 1))
        p1 = (a[0] + (b[0] - a[0]) * u1, a[1] + (b[1] - a[1]) * u1)
        st.line(d, [p0, p1], col, width + 2, k)

def wiggle(d, a, b, col, k, t=0.0, amp=10, waves=6, width=5, st=None):
    """A wavy arrow: light or heat on its way."""
    st = st or S
    if k <= 0.01: return
    L = math.hypot(b[0] - a[0], b[1] - a[1]); ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
    pts = []
    for i in range(60):
        u = i / 59
        w = amp * math.sin(u * waves * 2 * math.pi - t * 8)
        pts.append((a[0] + (b[0] - a[0]) * u * 0.92 - uy * w, a[1] + (b[1] - a[1]) * u * 0.92 + ux * w))
    st.line(d, pts, col, width, k)
    st.arrow(d, pts[-1], b, col, width, k)

def thermo(d, x, y0, y1, frac, col, k, st=None):
    st = st or S
    if k <= 0.01: return
    st.box(d, (x - 18, y0, x + 18, y1), st.PANEL, mix(st.PANEL, st.LINE, 0.5), 18, 3, k)
    st.circle(d, (x, y1 + 18), 30, col, None, k=k)
    yy = y1 - (y1 - y0 - 20) * clamp(frac)
    st.box(d, (x - 9, yy, x + 9, y1 + 4), col, None, 9, 0, k, shadow=False)

def legend_bar(d, xy, left, right, labels, k, cols=((22, 22, 22), (255, 255, 255)), st=None):
    st = st or S
    if k <= 0.01: return
    x0, y0, x1, y1 = xy
    for i in range(int(x1 - x0)):
        st_c = mix(cols[0], cols[1], i / (x1 - x0))
        d.line([(x0 + i, y0), (x0 + i, y1)], fill=st.fade(st_c, k))
    st.text(d, (x0, y1 + 26), left, 26, st.DIM, "Bold", "lm", k=k)
    st.text(d, (x1, y1 + 26), right, 26, st.DIM, "Bold", "rm", k=k)

def planck(lam_um, T):
    lam = lam_um * 1e-6
    return 1 / (lam ** 5 * (math.exp(min(700, 0.014388 / (lam * T))) - 1))

def verdict_row(d, x, y, w, label, a_ok, b_ok, kk, a_txt=None, b_txt=None):
    S.box(d, (x, y, x + w, y + 92), S.PANEL, None, 20, 0, kk)
    S.text(d, (x + 34, y + 46), label, 38, S.TXT, "Bold", "lm", k=kk)
    for j, (okv, txt) in enumerate(((a_ok, a_txt), (b_ok, b_txt))):
        cx = x + w - 420 + j * 240
        if txt: S.pill(d, (cx, y + 46), txt, 26, S.HILITE, kk)
        elif okv: tick_mark(d, (cx, y + 46), 44, OK, kk)
        else: cross_mark(d, (cx, y + 46), 36, IR, kk)

# ================= scenes =================
def s_hook(d, t, dur):
    S.chrome(d, "", "Midnight, and still cloud pictures", "No sunlight on the clouds. Yet the pictures keep coming, every few minutes. How?", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.2)
    space_panel(d, (110, 250, 1810, 860), k)
    sun = 1 - 0.75 * prog(T, 1.0, 5.0)
    disc(d, "vis", (520, 560), 260, kin(T, 0.4), sun=sun, shadow=False)
    S.pill(d, (520, 880 - 50), "what your eyes would see", 26, VIS, kin(T, 1.0))
    satellite(d, (960, 330), 70, kin(T, 0.8))
    ki = kin(T, 5.6)
    disc(d, "ir", (1400, 560), 260 * max(0.05, popk(T, 5.6)), ki, shadow=False)
    S.pill(d, (1400, 880 - 50), "what the satellite sends", 26, IR, kin(T, 6.2))
    if T > 6.6:
        stamp(d, (960, 640), "SAME NIGHT", IR, 40, -6, kin(T, 6.6), popk(T, 6.6))
    S.pill(d, (960, 880 - 50), "an invented scene", 22, S.DIM, kin(T, 7.4))

def s_cover(d, t, dur):
    S.chrome(d, "", "Visible light vs infrared", "Two ways to see the weather from space. Let's put them head to head, in five rounds.", t, dur)
    T = tl(t, dur)
    for j, (name, sub, col, kind) in enumerate((("VISIBLE", "reflected sunlight", VIS, "vis"), ("INFRARED", "heat that glows", IR, "ir"))):
        st = 0.4 + j * 1.0
        kk = kin(T, st)
        x0 = 110 + j * 1010
        S.box(d, (x0, 250 + drop(T, st, 40), x0 + 690, 860), S.PANEL, None, 30, 0, kk)
        disc(d, kind, (x0 + 345, 470), 160 * max(0.05, popk(T, st + 0.2)), kk)
        S.text(d, (x0 + 345, 700), name, 60, col, "Bold", "mm", k=kk)
        S.text(d, (x0 + 345, 770), sub, 34, S.DIM, "SemiBold", "mm", k=kk)
    S.circle(d, (960, 555), 70 * max(0.01, popk(T, 2.4)), S.TXT, None, k=kin(T, 2.4))
    S.text(d, (960, 555), "VS", 56, S.PANEL, "Bold", "mm", k=kin(T, 2.4))
    rounds = ["the orbit", "the light", "visible", "infrared", "in the camera"]
    for q, r in enumerate(rounds):
        S.pill(d, (960, 655 + q * 46), f"{q + 1}. {r}", 24, S.DIM, kin(T, 3.4 + q * 0.6))

# ---------- STEP 1: THE ORBIT ----------
def s_geo(d, t, dur):
    S.chrome(d, step_title(1, "THE ORBIT"), "Parked over one spot", "About 35,800 km up, over the equator, one orbit takes one day. So it hangs over the same spot.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    space_panel(d, (110, 250, 1100, 860), k, "ABOVE THE NORTH POLE (not to scale)")
    c = (605, 575)
    ang = -t * 0.9
    # Earth seen from above the pole, with a marker that turns with it
    S.circle(d, c, 110, (40, 84, 140), None, k=k)
    S.circle(d, c, 60, (118, 140, 86), None, k=k, shadow=False)
    R = 240
    S.line(d, [(c[0] + R * math.cos(a), c[1] + R * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 90)],
           mix(SPACE, GEO, 0.7), 3, k, closed=True)
    mk = (c[0] + 110 * math.cos(ang), c[1] + 110 * math.sin(ang))
    sp = (c[0] + R * math.cos(ang), c[1] + R * math.sin(ang))
    dashed(d, mk, sp, GEO, 4, kin(T, 2.0), 14)
    S.circle(d, mk, 14, VIS, None, k=kin(T, 1.4), shadow=False)
    satellite(d, sp, 34, kin(T, 1.0))
    items = [("About 35,800 km up", "roughly 3 Earth widths away", GEO), ("One orbit = one day", "it turns with the Earth", VIS),
             ("Over the equator", "so it stays above one spot", OK)]
    for q, (a, b, col) in enumerate(items):
        st = 3.0 + q * 2.0
        kk = kin(T, st)
        if kk <= 0.01: continue
        card(d, 1150, 270 + q * 190 + drop(T, st, 30), 660, 160, a, b, col, kk, 42, 30)

def s_view(d, t, dur):
    S.chrome(d, step_title(1, "THE ORBIT"), "A whole disc of Earth", "From that height it sees a full disc, about 40% of the planet. The edges are seen at a slant.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    space_panel(d, (110, 250, 1810, 860), k)
    disc(d, "vis", (520, 560), 270, k, shadow=False)
    # rays from the satellite to the edge of the disc
    sp = (1400, 560)
    satellite(d, sp, 60, k)
    kr = kin(T, 1.6)
    for yy in (290, 830):
        S.line(d, [(sp[0] - 60, sp[1]), (520, yy)], mix(SPACE, GEO, 0.8), 3, kr)
    S.pill(d, (1000, 400), "about 40% of the surface", 30, GEO, kin(T, 3.0))
    S.pill(d, (1000, 720), "near the poles: seen at a slant", 28, VIS, kin(T, 5.0))
    S.pill(d, (1400, 690), "35,800 km", 26, S.DIM, kin(T, 2.0))
    if T > 6.6:
        stamp(d, (520, 300), "BLURRY EDGES", IR, 32, -5, kin(T, 6.6), popk(T, 6.6))

def s_polar(d, t, dur):
    S.chrome(d, step_title(1, "THE ORBIT"), "High and steady vs low and sharp", "Polar-orbiting satellites fly much lower, pole to pole. Sharper pictures, but each spot only a few times a day.", t, dur)
    T = tl(t, dur)
    for j, (title, col) in enumerate((("GEOSTATIONARY", GEO), ("POLAR ORBIT", POLAR))):
        st = 0.3 + j * 3.6
        kk = kin(T, st)
        x0 = 110 + j * 870
        space_panel(d, (x0, 250, x0 + 830, 860), kk, title)
        c = (x0 + 300, 560)
        S.circle(d, c, 150, (40, 84, 140), None, k=kk, shadow=False)
        S.circle(d, (c[0] - 30, c[1] + 10), 80, (118, 140, 86), None, k=kk, shadow=False)
        if j == 0:
            sp = (x0 + 640, 700)
            S.line(d, [sp, (c[0] + 20, c[1] - 150)], mix(SPACE, GEO, 0.7), 3, kk)
            S.line(d, [sp, (c[0] + 60, c[1] + 140)], mix(SPACE, GEO, 0.7), 3, kk)
            satellite(d, sp, 40, kk)
            lines = [("about 35,800 km", GEO), ("same view, all day", OK), ("full disc: every 10-15 min", VIS)]
        else:
            R = 195
            S.line(d, [(c[0] + R * 0.35 * math.cos(a), c[1] + R * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 80)],
                   mix(SPACE, POLAR, 0.8), 3, kk, closed=True)
            a = t * 1.4 + 1.0
            p = (c[0] + R * 0.35 * math.cos(a), c[1] + R * math.sin(a))
            satellite(d, p, 26, kk)
            lines = [("often about 800 km", POLAR), ("sharper detail", OK), ("each spot: a few passes a day", VIS)]
        for q, (s_, cc) in enumerate(lines):
            S.pill(d, (x0 + 630, 350 + q * 75), s_, 24, cc, kin(T, st + 1.0 + q * 0.6))
    S.pill(d, (W // 2, 838), "typical figures", 22, S.DIM, kin(T, 8.0))

# ---------- STEP 2: TWO KINDS OF LIGHT ----------
def s_spectrum(d, t, dur):
    S.chrome(d, step_title(2, "THE LIGHT"), "The Sun glows short, the Earth glows long", "The Sun's light peaks in the visible. Earth, at everyday temperatures, glows mostly near 10 micrometres: infrared.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    panel(d, (110, 250, 1810, 860), "", S.DIM, k)
    x0, x1, y0, y1 = 220, 1740, 320, 760
    lo, hi = math.log10(0.2), math.log10(50)
    X = lambda lam: x0 + (math.log10(lam) - lo) / (hi - lo) * (x1 - x0)
    # visible band
    kv = kin(T, 1.0)
    for i, c in enumerate([(130, 60, 200), (40, 90, 230), (40, 170, 90), (240, 210, 40), (240, 120, 30), (220, 40, 40)]):
        xa = X(0.4 + i * 0.05); xb = X(0.45 + i * 0.05)
        S.box(d, (xa, y0, xb + 1, y1), mix(S.PANEL, c, 0.35), None, 0, 0, kv, shadow=False)
    S.text(d, ((X(0.4) + X(0.7)) / 2, y0 - 20), "visible", 26, S.DIM, "Bold", "mm", k=kv)
    S.line(d, [(x0, y1), (x1, y1)], S.LINE, 4, k)
    for lam in (0.3, 1, 3, 10, 30):
        S.line(d, [(X(lam), y1), (X(lam), y1 + 12)], S.LINE, 3, k)
        S.text(d, (X(lam), y1 + 36), f"{lam:g}", 26, S.DIM, "Bold", "mm", k=k)
    S.text(d, (x1, y1 + 76), "wavelength, micrometres (log scale)", 26, S.DIM, "Bold", "rm", k=k)
    for (Tk, col, st, lab) in ((5800, VIS, 1.6, "the Sun, about 5,500 °C"), (288, IR, 4.4, "the Earth, about 15 °C")):
        lams = [10 ** (lo + (hi - lo) * i / 300) for i in range(301)]
        pk = max(planck(l, Tk) for l in lams)
        up = prog(T, st, st + 2.2)
        pts = [(X(l), y1 - (y1 - y0 - 20) * planck(l, Tk) / pk) for l in lams[:int(300 * up) + 1]]
        if len(pts) > 1: S.line(d, pts, col, 7, kin(T, st))
        lp = 0.5 if Tk > 1000 else 10.0
        S.pill(d, (X(lp), y0 + 30), lab, 26, col, kin(T, st + 2.0))
    S.pill(d, (1150, 285), "each curve scaled to its own peak", 22, S.DIM, kin(T, 7.0))

def s_glow(d, t, dur):
    S.chrome(d, step_title(2, "THE LIGHT"), "Everything warm is glowing", "Ground, sea and clouds all give off infrared, day and night. No sunlight needed. Colder things glow less.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    space_panel(d, (110, 250, 1810, 860), k, "NIGHT")
    S.box(d, (110, 720, 1810, 860), (52, 70, 60), None, 26, 0, k, shadow=False)
    S.box(d, (110, 720, 900, 860), (34, 58, 96), None, 26, 0, k, shadow=False)
    S.text(d, (500, 800), "sea  +17 °C", 34, (220, 230, 240), "Bold", "mm", k=k)
    S.text(d, (1360, 800), "land  +10 °C", 34, (220, 230, 240), "Bold", "mm", k=k)
    # a cloud high up
    kc = kin(T, 1.4)
    cx, cy = 1050, 420
    for (dx, dy, r) in ((-120, 20, 70), (-40, -20, 95), (60, 0, 85), (150, 25, 60)):
        S.circle(d, (cx + dx, cy + dy), r, (236, 238, 246), None, k=kc, shadow=False)
    S.box(d, (cx - 190, cy + 20, cx + 210, cy + 85), (236, 238, 246), None, 30, 0, kc, shadow=False)
    S.pill(d, (cx, 550), "cloud top  -50 °C", 28, S.BLUE, kin(T, 2.0))
    # arrows of infrared going up: thick from warm things, thin from the cold cloud top
    for q, (x, wdt) in enumerate(((300, 9), (650, 9), (1500, 8), (1700, 8))):
        wiggle(d, (x, 710), (x, 470), IR, kin(T, 3.0 + q * 0.3), t + q, 9, 5, wdt)
    wiggle(d, (cx, cy - 110), (cx, 300), IR, kin(T, 4.6), t, 5, 3, 3)
    S.pill(d, (1460, 330), "warm: glows more", 26, IR, kin(T, 5.4))
    S.pill(d, (640, 330), "cold: glows less", 26, S.BLUE, kin(T, 6.2))

def s_window(d, t, dur):
    S.chrome(d, step_title(2, "THE LIGHT"), "A window in the air", "Around 10 to 12 micrometres, clear air lets heat straight through. Near 6 to 7, water vapour soaks it up.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    panel(d, (110, 250, 1810, 860), "HOW MUCH GETS THROUGH CLEAR AIR (simplified)", S.DIM, k, 28)
    x0, x1, y0, y1 = 220, 1740, 340, 740
    X = lambda lam: x0 + (lam - 3) / (15 - 3) * (x1 - x0)
    def trans(lam):
        v = 0.75
        v -= 0.72 * math.exp(-((lam - 6.5) / 0.9) ** 2)        # water vapour band
        v -= 0.35 * math.exp(-((lam - 4.3) / 0.15) ** 2)       # carbon dioxide
        v -= 0.25 * math.exp(-((lam - 9.6) / 0.25) ** 2)       # ozone
        v += 0.15 * math.exp(-((lam - 11) / 1.6) ** 2)
        v -= 0.6 * clamp((lam - 13.2) / 1.2)                   # carbon dioxide again
        return clamp(v, 0.02, 0.95)
    S.line(d, [(x0, y1), (x1, y1)], S.LINE, 4, k)
    S.line(d, [(x0, y0), (x0, y1)], S.LINE, 4, k)
    S.text(d, (x0 - 14, y0 + 10), "all", 24, S.DIM, "Bold", "rm", k=k)
    S.text(d, (x0 - 14, y1 - 10), "none", 24, S.DIM, "Bold", "rm", k=k)
    for lam in (4, 6, 8, 10, 12, 14):
        S.text(d, (X(lam), y1 + 32), str(lam), 26, S.DIM, "Bold", "mm", k=k)
    S.text(d, (x1, y1 + 70), "wavelength, micrometres", 24, S.DIM, "Bold", "rm", k=k)
    kw = kin(T, 4.2)
    S.box(d, (X(10.3), y0 - 10, X(12.3), y1), mix(S.PANEL, IR, 0.18), None, 10, 0, kw, shadow=False)
    kv = kin(T, 6.4)
    S.box(d, (X(5.9), y0 - 10, X(7.4), y1), mix(S.PANEL, WV, 0.18), None, 10, 0, kv, shadow=False)
    up = prog(T, 0.8, 3.6)
    pts = [(X(3 + 12 * i / 300), y1 - (y1 - y0) * trans(3 + 12 * i / 300)) for i in range(int(300 * up) + 1)]
    if len(pts) > 1: S.line(d, pts, S.TXT, 6, k)
    S.pill(d, ((X(10.3) + X(12.3)) / 2, y0 + 60), "the window: about 10.8", 26, IR, kw)
    S.pill(d, ((X(5.9) + X(7.4)) / 2, y0 + 60), "water vapour", 26, WV, kv)

# ---------- STEP 3: VISIBLE ----------
def s_vis(d, t, dur):
    S.chrome(d, step_title(3, "VISIBLE"), "Visible: a photo with sunlight", "The visible channel measures sunlight bouncing back. Thick cloud is bright, sea is dark, land in between.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    space_panel(d, (110, 250, 930, 860), k)
    S.circle(d, (220, 350), 50, VIS, None, k=kin(T, 0.6), shadow=False)
    satellite(d, (800, 340), 50, kin(T, 0.6))
    S.box(d, (150, 720, 890, 840), (34, 70, 120), None, 18, 0, k, shadow=False)
    for (dx, r) in ((-60, 50), (0, 70), (70, 55)):
        S.circle(d, (520 + dx, 690), r, (240, 240, 244), None, k=kin(T, 0.8), shadow=False)
    ray(d, (250, 390), (500, 650), VIS, kin(T, 1.2), t)
    ray(d, (540, 640), (780, 380), VIS, kin(T, 2.2), t)
    square(d, "vis", (980, 250, 1590, 860), kin(T, 3.0))
    items = [("thick cloud", "bright", (240, 240, 244)), ("land", "medium", (118, 140, 86)), ("sea", "dark", (34, 70, 120))]
    for q, (a, b, col) in enumerate(items):
        st = 4.6 + q * 1.2
        kk = kin(T, st)
        y = 300 + q * 170
        S.box(d, (1630, y, 1810, y + 140), S.PANEL, None, 18, 0, kk)
        S.box(d, (1650, y + 20, 1700, y + 70), col, (120, 120, 130), 8, 2, kk, shadow=False)
        S.text(d, (1650, y + 108), a, 26, S.TXT, "Bold", "lm", k=kk)
        S.text(d, (1714, y + 46), b, 26, S.DIM, "Bold", "lm", k=kk)

def s_vis_good(d, t, dur):
    S.chrome(d, step_title(3, "VISIBLE"), "Visible's strength: sharp detail", "Visible pixels are often about half a kilometre across. Infrared ones, about two. Texture shows up beautifully.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    crop = (330, 300, 450, 420)
    for j, (lab, px, col) in enumerate((("visible: about 0.5 km pixels", 1, VIS), ("infrared: about 2 km pixels", 4, IR))):
        st = 0.4 + j * 2.6
        kk = kin(T, st)
        x0 = 150 + j * 860
        im = earth("vis" if j == 0 else "ir", 120, False, 1.0, 0, crop)
        small = im.resize((120 // px, 120 // px), Image.BOX).resize((600, 600), Image.NEAREST if px > 1 else Image.BICUBIC)
        S.shadow(d, (x0, 260, x0 + 600, 860), 14, kk)
        paste(d, small, (x0, 260), kk)
        S.pill(d, (x0 + 300, 820), lab, 26, col, kin(T, st + 0.8))
    S.text(d, (W // 2 + 20, 560), "vs", 48, S.DIM, "Bold", "mm", k=kin(T, 2.4))
    S.pill(d, (W // 2 + 10, 280), "typical figures", 22, S.DIM, kin(T, 6.0))

def s_vis_fail(d, t, dur):
    S.chrome(d, step_title(3, "VISIBLE"), "Visible's weakness: night", "As night sweeps across the disc, the visible picture simply goes black. No sunlight, nothing to reflect.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    space_panel(d, (110, 250, 1810, 860), k)
    sun = 1 - 0.95 * prog(T, 1.0, 7.0)
    disc(d, "vis", (700, 560), 270, k, sun=sun, shadow=False)
    S.pill(d, (700, 320 - 40), "evening, then night", 26, VIS, kin(T, 0.8))
    items = [("Night side", "black in visible", IR), ("Dawn and dusk", "long shadows, half lit", VIS), ("Fix", "use the heat instead", OK)]
    for q, (a, b, col) in enumerate(items):
        st = 3.0 + q * 2.0
        kk = kin(T, st)
        if kk <= 0.01: continue
        card(d, 1120, 290 + q * 180 + drop(T, st, 30), 640, 150, a, b, col, kk, 40, 28)

# ---------- STEP 4: INFRARED ----------
def s_lapse(d, t, dur):
    S.chrome(d, step_title(4, "INFRARED"), "Higher means colder", "In the lower atmosphere, air cools by about 6.5 °C per kilometre, on average. So cloud tops get colder with height.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    panel(d, (110, 250, 1810, 860), "", S.DIM, k)
    x0, x1, y0, y1 = 360, 1300, 300, 800
    Y = lambda km: y1 - (y1 - y0) * km / 13
    X = lambda c: x0 + (c - (-75)) / (25 - (-75)) * (x1 - x0)
    S.line(d, [(x0, y0), (x0, y1), (x1, y1)], S.LINE, 4, k)
    for km in (0, 4, 8, 12):
        S.text(d, (x0 - 16, Y(km)), f"{km} km", 26, S.DIM, "Bold", "rm", k=k)
    for c in (-60, -30, 0, 20):
        S.text(d, (X(c), y1 + 30), f"{c} °C", 26, S.DIM, "Bold", "mm", k=k)
    up = prog(T, 0.8, 3.4)
    pts = [(X(15 - 6.5 * km), Y(km)) for km in np.linspace(0, 12 * up, 40)]
    if len(pts) > 1: S.line(d, pts, IR, 7, k)
    S.pill(d, (X(-20) + 120, Y(6)), "about -6.5 °C per km", 26, IR, kin(T, 3.0))
    clouds = [(1.5, "low cloud  about +5 °C", 4.2), (5.0, "mid cloud  about -18 °C", 5.4), (10.0, "high cloud  about -50 °C", 6.6)]
    for km, lab, st in clouds:
        kk = kin(T, st)
        cx = X(15 - 6.5 * km)
        for (dx, r) in ((-30, 22), (0, 30), (30, 22)):
            S.circle(d, (cx + dx, Y(km)), r, (236, 238, 246), (170, 174, 190), 2, k=kk)
        S.pill(d, (1560, Y(km)), lab, 26, S.BLUE, kk)
    S.pill(d, (1560, 820), "average atmosphere; real days vary", 22, S.DIM, kin(T, 7.6))

def s_pixels(d, t, dur):
    S.chrome(d, step_title(4, "INFRARED"), "Every pixel is a thermometer", "The infrared channel measures how much heat arrives, and turns each pixel into a temperature.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    fields()
    if "_T" not in _F: scene_rgb("ir")
    Tm = _F["_T"]
    x0, y0, n, cs = 180, 270, 8, 72
    i0, j0 = 140, 150
    for i in range(n):
        for j in range(n):
            st = 0.6 + (i + j) * 0.12
            kk = kin(T, st, 0.3)
            v = float(Tm[j0 + j * 6, i0 + i * 6])
            g = clamp((30 - v) / 105)
            col = mix((22, 22, 22), (255, 255, 255), g)
            S.box(d, (x0 + i * cs, y0 + j * cs, x0 + i * cs + cs - 4, y0 + j * cs + cs - 4), col, None, 6, 0, kk, shadow=False)
            if T > 3.0:
                S.text(d, (x0 + i * cs + cs / 2 - 2, y0 + j * cs + cs / 2 - 2), f"{round(v) + 0:d}", 22,
                       (20, 20, 30) if g > 0.5 else (240, 240, 240), "Bold", "mm", k=kin(T, 3.0 + (i + j) * 0.05, 0.3))
    S.pill(d, (x0 + n * cs / 2, y0 + n * cs + 30), "°C, example values", 24, S.DIM, kin(T, 3.4))
    items = [("Measures heat arriving", "at around 10.8 micrometres", IR), ("Converted to a temperature", "called brightness temperature", S.HILITE),
             ("Day or night", "the same, no sunlight needed", OK)]
    for q, (a, b, col) in enumerate(items):
        st = 4.4 + q * 1.8
        kk = kin(T, st)
        if kk <= 0.01: continue
        card(d, 1000, 270 + q * 190 + drop(T, st, 30), 810, 160, a, b, col, kk, 42, 30)

def s_invert(d, t, dur):
    S.chrome(d, step_title(4, "INFRARED"), "Cold is painted white", "Infrared pictures are usually shown with cold as white, so clouds look like clouds. The coldest tops get colours.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    space_panel(d, (110, 250, 1810, 860), k)
    disc(d, "ir", (500, 540), 230, kin(T, 0.6), shadow=False)
    legend_bar(d, (290, 790, 710, 808), "warm  +30 °C", "-75 °C  cold", None, kin(T, 1.4))
    kc = kin(T, 4.0)
    disc(d, "irc", (1260, 540), 230 * max(0.05, popk(T, 4.0)), kc, shadow=False)
    legend_bar(d, (1050, 790, 1470, 808), "warm", "coldest tops", None, kc, cols=((40, 40, 40), (250, 196, 40)))
    if T > 6.2:
        stamp(d, (1560, 330), "STORM TOPS", IR, 34, -6, kin(T, 6.2), popk(T, 6.2))
    S.pill(d, (1660, 650), "example: below -45 °C", 24, S.HILITE, kin(T, 6.8))

def s_ir_fail(d, t, dur):
    S.chrome(d, step_title(4, "INFRARED"), "Infrared's weakness: low fog", "Fog at night is about as warm as the ground below, so it almost vanishes. Forecasters compare two channels.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    crop = (250, 40, 450, 240)
    panels = [("10.8 µm alone", "ir", IR, 0.4), ("3.9 µm minus 10.8 µm", "fog", S.HILITE, 4.0)]
    for j, (lab, kind, col, st) in enumerate(panels):
        kk = kin(T, st)
        x0 = 150 + j * 560
        square(d, kind, (x0, 270, x0 + 500, 770), kk, crop=crop)
        S.pill(d, (x0 + 250, 820), lab, 26, col, kin(T, st + 0.6))
    S.pill(d, (400, 520), "fog here?", 28, S.DIM, kin(T, 1.6))
    if T > 5.4:
        stamp(d, (960, 470), "FOG!", S.HILITE, 40, -6, kin(T, 5.4), popk(T, 5.4))
    items = [("Fog: nearly ground temperature", "hard to see in one channel", IR),
             ("At 3.9 µm, droplets glow less", "so the difference shows it", S.HILITE)]
    for q, (a, b, col) in enumerate(items):
        st = 6.0 + q * 1.8
        kk = kin(T, st)
        if kk <= 0.01: continue
        card(d, 1280, 300 + q * 230 + drop(T, st, 30), 530, 190, a, b, col, kk, 30, 26)

# ---------- STEP 5: WATER VAPOUR ----------
def s_wv(d, t, dur):
    S.chrome(d, step_title(5, "WATER VAPOUR"), "Seeing invisible moisture", "Near 6 to 7 micrometres, water vapour absorbs and glows. So this channel maps moisture high up, even with no cloud.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    space_panel(d, (110, 250, 1810, 860), k)
    disc(d, "wv", (520, 555), 270, kin(T, 0.6), drift=int(t * 3) % N, shadow=False)
    legend_bar(d, (310, 800, 730, 814), "dry", "moist", None, kin(T, 1.6), cols=((28, 22, 46), (236, 232, 250)))
    items = [("Moist upper air", "shows bright", WV), ("Dry, sinking air", "shows dark", S.DIM),
             ("Watch it move", "jet streams, swirls, storms", OK)]
    for q, (a, b, col) in enumerate(items):
        st = 2.6 + q * 2.0
        kk = kin(T, st)
        if kk <= 0.01: continue
        card(d, 1000, 290 + q * 180 + drop(T, st, 30), 760, 150, a, b, col, kk, 40, 28)

# ---------- STEP 6: INSIDE THE CAMERA ----------
def s_scan(d, t, dur):
    S.chrome(d, step_title(6, "THE CAMERA"), "Built up one strip at a time", "A moving mirror sweeps the view across rows of detectors, strip by strip, until the whole picture is built.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    space_panel(d, (110, 250, 1810, 860), k)
    # the imager, drawn as a cut-away
    S.box(d, (170, 330, 760, 780), (70, 74, 96), None, 24, 0, k)
    S.text(d, (465, 370), "IMAGER (simplified)", 26, (220, 224, 240), "Bold", "mm", k=k)
    ang = math.sin(t * 1.2) * 0.25
    mc = (330, 560)
    L = 90
    S.line(d, [(mc[0] - L * math.cos(math.pi / 4 + ang), mc[1] - L * math.sin(math.pi / 4 + ang)),
               (mc[0] + L * math.cos(math.pi / 4 + ang), mc[1] + L * math.sin(math.pi / 4 + ang))], (210, 220, 240), 12, kin(T, 0.8))
    S.pill(d, (330, 700), "scan mirror", 24, GEO, kin(T, 1.0))
    S.box(d, (560, 480, 620, 640), (52, 54, 70), None, 8, 0, kin(T, 1.4), shadow=False)
    for q in range(6):
        S.box(d, (570, 492 + q * 24, 610, 508 + q * 24), IR if q > 2 else VIS, None, 3, 0, kin(T, 1.4), shadow=False)
    S.pill(d, (590, 700), "detector rows", 24, IR, kin(T, 1.6))
    ray(d, (mc[0] + 20, mc[1]), (560, 560), IR, kin(T, 1.4), t, 4, 3)
    # the picture building strip by strip
    up = prog(T, 2.2, 9.0)
    x0, y0, s = 1000, 280, 560
    full = earth("ir", s, True)
    hh = int(s * up)
    if hh > 2:
        paste(d, full.crop((0, 0, s, hh)), (x0, y0), kin(T, 2.2))
        S.line(d, [(x0, y0 + hh), (x0 + s, y0 + hh)], S.HILITE, 4, kin(T, 2.2) * (1 - prog(T, 9.0, 9.6)))
    ray(d, (1000 + s / 2 - 260, y0 + hh), (760, 560), mix(SPACE, IR, 0.8), kin(T, 2.2) * (1 - prog(T, 9.0, 9.6)), t, 3, 3)

def s_cold(d, t, dur):
    S.chrome(d, step_title(6, "THE CAMERA"), "A heat camera must be cold", "Infrared detectors are chilled far below freezing, and keep checking themselves against a known warm target and cold space.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    panel(d, (110, 250, 1810, 860), "", S.DIM, k)
    S.box(d, (200, 330, 760, 800), (70, 74, 96), None, 24, 0, k)
    S.box(d, (380, 470, 580, 650), (52, 54, 70), None, 12, 0, k, shadow=False)
    for q in range(5):
        S.box(d, (410, 495 + q * 30, 550, 512 + q * 30), IR, None, 3, 0, k, shadow=False)
    S.text(d, (480, 690), "detectors", 26, (220, 224, 240), "Bold", "mm", k=k)
    thermo(d, 680, 400, 700, 0.12 + 0.05 * math.sin(t * 2), S.BLUE, kin(T, 1.2))
    S.pill(d, (480, 380), "cooler", 24, S.BLUE, kin(T, 1.6))
    items = [("Chilled far below freezing", "so its own warmth doesn't swamp the signal", S.BLUE),
             ("Looks at a warm target", "a known temperature, built in", IR),
             ("And at cold, empty space", "two known points to calibrate", OK)]
    for q, (a, b, col) in enumerate(items):
        st = 3.0 + q * 2.0
        kk = kin(T, st)
        if kk <= 0.01: continue
        card(d, 820, 280 + q * 190 + drop(T, st, 30), 960, 160, a, b, col, kk, 42, 28)

def clock(d, c, r, frac, col, k, st=None):
    st = st or S
    if k <= 0.01: return
    st.circle(d, c, r, st.PANEL, mix(st.PANEL, st.LINE, 0.5), 5, k=k)
    pts = [c] + [(c[0] + (r - 10) * math.cos(-math.pi / 2 + 2 * math.pi * frac * i / 40),
                  c[1] + (r - 10) * math.sin(-math.pi / 2 + 2 * math.pi * frac * i / 40)) for i in range(41)]
    if frac > 0.01: poly(d, pts, mix(st.PANEL, col, 0.5), k, shadow=False, st=st)
    a = -math.pi / 2 + 2 * math.pi * frac
    st.line(d, [c, (c[0] + (r - 14) * math.cos(a), c[1] + (r - 14) * math.sin(a))], st.TXT, 6, k)

def s_cadence(d, t, dur):
    S.chrome(d, step_title(6, "THE CAMERA"), "A fresh picture, every few minutes", "Modern imagers scan the full disc about every 10 to 15 minutes, and small areas as often as every minute or so.", t, dur)
    T = tl(t, dur)
    for j, (lab, sub, col, per) in enumerate((("FULL DISC", "about every 10-15 min", GEO, 1.0), ("SMALL AREA", "as often as about 1 min", IR, 0.12))):
        st = 0.4 + j * 2.4
        kk = kin(T, st)
        x0 = 110 + j * 570
        S.box(d, (x0, 250, x0 + 530, 860), S.PANEL, None, 28, 0, kk)
        S.text(d, (x0 + 265, 300), lab, 34, col, "Bold", "mm", k=kk)
        clock(d, (x0 + 265, 500), 130, (t / (6 * per)) % 1, col, kk)
        S.text(d, (x0 + 265, 700), sub, 30, S.DIM, "SemiBold", "mm", k=kk)
    k3 = kin(T, 5.2)
    S.box(d, (1250, 250, 1810, 860), S.PANEL, None, 28, 0, k3)
    S.text(d, (1530, 300), "TO THE GROUND", 34, OK, "Bold", "mm", k=k3)
    satellite(d, (1530, 420), 46, k3)
    # dish on the ground
    S.box(d, (1500, 760, 1560, 800), SAT, None, 6, 0, k3)
    poly(d, [(1450, 700), (1610, 700), (1580, 750), (1480, 750)], (210, 214, 226), k3)
    ray(d, (1530, 470), (1530, 690), OK, k3, t, 5, 4)
    S.pill(d, (1530, 830 - 6), "typical figures", 22, S.DIM, kin(T, 7.0))

# ---------- STEP 7: PIXELS TO FORECAST ----------
def s_loop(d, t, dur):
    S.chrome(d, step_title(7, "TO A FORECAST"), "Frames become a movie, and winds", "Play the pictures in order and the clouds move. Tracking them gives the wind speed at their height.", t, dur)
    T = tl(t, dur)
    crop = (100, 100, 380, 380)
    for q in range(4):
        st = 0.4 + q * 0.7
        kk = kin(T, st)
        x0 = 130 + q * 430
        square(d, "ir", (x0, 270 + drop(T, st, 30), x0 + 380, 650 + drop(T, st, 30)), kk, drift=q * 8, crop=crop)
        S.pill(d, (x0 + 190, 690), f"+{q * 10} min", 26, S.DIM, kin(T, st + 0.3))
    kb = kin(T, 4.0)
    for q in range(3):
        x0 = 130 + q * 430
        S.arrow(d, (x0 + 400, 460), (x0 + 422, 460), S.DIM, 4, kb)
    ka = kin(T, 5.6)
    for q, (x, y) in enumerate(((330, 780), (760, 800), (1190, 780), (1600, 800))):
        S.arrow(d, (x - 60, y), (x + 60, y - 10), GEO, 6, ka)
    S.pill(d, (W // 2, 850), "wind arrows from tracked clouds (illustrative)", 24, GEO, kin(T, 6.4))

def s_blend(d, t, dur):
    S.chrome(d, step_title(7, "TO A FORECAST"), "The pretty night picture", "Many apps blend visible by day with infrared by night. Some add a fixed map underneath: that colour wasn't seen tonight.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    space_panel(d, (110, 250, 1810, 860), k)
    c, r = (620, 555), 270
    disc(d, "vis", c, r, k, sun=0.5, shadow=False)
    # night half: IR clouds over a dim fixed map
    if T > 1.6:
        kk = kin(T, 1.6, 1.0)
        base = earth("vis", 2 * r, True, 1.0).copy()
        arr = np.asarray(base, np.float32)
        ir = np.asarray(earth("ir", 2 * r, True), np.float32)
        g = np.clip((ir[..., 0] - 110) / 120, 0, 1)[..., None]
        mapc = arr[..., :3] * 0.35
        out = mapc * (1 - g) + np.array([226, 232, 244]) * g
        alpha = arr[..., 3] * (np.arange(2 * r)[None, :] < r)
        im = Image.fromarray(np.dstack([out, alpha]).astype("uint8"), "RGBA")
        paste(d, im, (c[0] - r, c[1] - r), kk)
        S.line(d, [(c[0], c[1] - r), (c[0], c[1] + r)], S.HILITE, 3, kk)
    S.pill(d, (c[0] + 150, 300), "day: visible", 26, VIS, kin(T, 1.0))
    S.pill(d, (c[0] - 150, 300), "night: infrared", 26, IR, kin(T, 2.2))
    items = [("Day side", "real reflected sunlight", VIS), ("Night clouds", "from infrared", IR),
             ("Night land colour", "often a stored map", S.DIM)]
    for q, (a, b, col) in enumerate(items):
        st = 3.6 + q * 1.8
        kk = kin(T, st)
        if kk <= 0.01: continue
        card(d, 1080, 290 + q * 180 + drop(T, st, 30), 680, 150, a, b, col, kk, 40, 28)

def s_score(d, t, dur):
    S.chrome(d, "SCORECARD", "Visible vs infrared", "Visible wins on detail. Infrared wins at night, and on cloud height. Fog needs two channels.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    x, w = 160, 1600
    S.text(d, (x + w - 420, 285), "VISIBLE", 32, VIS, "Bold", "mm", k=k)
    S.text(d, (x + w - 180, 285), "INFRARED", 32, IR, "Bold", "mm", k=k)
    rows = [("Works at night", False, True, None, None), ("Sharpest detail", True, False, None, "coarser"),
            ("Tells cloud height", False, True, None, None), ("Thick vs thin cloud (by day)", True, False, None, "partly"),
            ("Low fog at night", False, False, None, "two channels")]
    for q, (lab, a, b, at, bt) in enumerate(rows):
        st = 0.8 + q * 1.4
        kk = kin(T, st)
        if kk <= 0.01: continue
        verdict_row(d, x, 330 + q * 106 + drop(T, st, 20), w, lab, a, b, kk, at, bt)

def s_recap(d, t, dur):
    S.chrome(d, "RECAP", "How it sees clouds at night", "Park high. Everything glows. Cold tops show white. Two channels for fog. Scan, chill, repeat.", t, dur)
    T = tl(t, dur)
    cards = [("1", "Park high", "35,800 km, one spot", GEO), ("2", "Everything glows", "infrared, day and night", IR),
             ("3", "Colder = higher", "cloud tops show white", S.BLUE), ("4", "Visible by day", "for the sharp detail", VIS),
             ("5", "Extra channels", "fog and water vapour", WV), ("6", "Scan and chill", "a new picture every few min", OK)]
    for q, (n, a, b, c) in enumerate(cards):
        st = 0.4 + q * 1.1
        k = kin(T, st)
        if k <= 0.01: continue
        col, row = q % 3, q // 3
        x, y = 150 + col * 550, 270 + row * 270 + drop(T, st, 50)
        S.box(d, (x, y, x + 510, y + 230), S.PANEL, None, 24, 0, k)
        S.circle(d, (x + 70, y + 70), 40 * max(0.01, popk(T, st + 0.1)), c, None, k=k)
        S.text(d, (x + 70, y + 70), n, 38, S.ON_ACCENT, "Bold", "mm", k=k)
        S.text(d, (x + 125, y + 70), a, 42, S.TXT, "Bold", "lm", k=k)
        S.text(d, (x + 40, y + 165), b, 30, S.DIM, "SemiBold", "lm", k=k)

def s_end(d, t, dur):
    T = tl(t, dur)
    k = kin(T, 0.3, 0.6)
    S.pill(d, (W // 2, 230 + drop(T, 0.3, 30)), "NEXT EPISODE", 30, S.ACCENT, k)
    S.text(d, (W // 2, 330), "How does video streaming keep playing", 56, S.TXT, "Bold", "mm", k=kin(T, 0.8, 0.6))
    S.text(d, (W // 2, 400), "when your internet slows down?", 44, S.DIM, "Bold", "mm", k=kin(T, 0.8, 0.6))
    kb = kin(T, 1.8)
    # a generic player: screen, a progress bar and a buffer bar
    S.box(d, (610, 470, 1310, 850), (52, 54, 70), None, 26, 0, kb)
    poly(d, [(910, 580), (910, 720), (1030, 650)], S.PANEL, kb, shadow=False)
    S.box(d, (650, 800, 1270, 814), (90, 94, 112), None, 6, 0, kb, shadow=False)
    S.box(d, (650, 800, 650 + 620 * (0.55 + 0.1 * math.sin(t)), 814), (150, 154, 170), None, 6, 0, kb, shadow=False)
    S.box(d, (650, 800, 650 + 620 * 0.4, 814), S.HILITE, None, 6, 0, kb, shadow=False)
    S.text(d, (W // 2, 930), "Subscribe so you don't miss it", 40, S.TXT, "SemiBold", "mm", k=kin(T, 3.0))

SCENES = [("01_hook", s_hook, 12), ("02_cover", s_cover, 12),
          ("03_geo", s_geo, 12), ("04_view", s_view, 12), ("05_polar", s_polar, 12),
          ("06_spectrum", s_spectrum, 12), ("07_glow", s_glow, 12), ("08_window", s_window, 12),
          ("09_vis", s_vis, 12), ("10_vis_good", s_vis_good, 12), ("11_vis_fail", s_vis_fail, 12),
          ("12_lapse", s_lapse, 12), ("13_pixels", s_pixels, 12), ("14_invert", s_invert, 12), ("15_ir_fail", s_ir_fail, 12),
          ("16_wv", s_wv, 12),
          ("17_scan", s_scan, 12), ("18_cold", s_cold, 12), ("19_cadence", s_cadence, 12),
          ("20_loop", s_loop, 12), ("21_blend", s_blend, 12),
          ("22_score", s_score, 12), ("23_recap", s_recap, 12), ("24_end", s_end, 8)]

NARRATION = {
 "01_hook": "It's midnight. There's no sunlight falling on the clouds at all. And yet, weather satellites keep sending back pictures of them, every few minutes, all night long. So how do you photograph a cloud in the dark? The answer is: you don't look for light. You look for heat.",
 "02_cover": "There are two main ways to see the weather from space. Visible light, which is reflected sunlight, just like a photo. And infrared, which is heat that everything gives off. Let's put them head to head. We'll look at the orbit, the light itself, each channel's strengths and weaknesses, and what happens inside the camera.",
 "03_geo": "Step one: the orbit. Many weather satellites sit in a geostationary orbit, about thirty five thousand, eight hundred kilometres above the equator. At that height, one trip around the Earth takes one day, exactly as long as the Earth takes to turn. So the satellite seems to hang over the same spot, all the time.",
 "04_view": "From that far away, the satellite sees a whole disc of the Earth at once. That's about forty percent of the planet's surface. The catch is the edges. Near the poles, and at the sides of the disc, it's looking at a steep slant, so the detail gets stretched and blurry. That's why several countries keep satellites spaced around the equator.",
 "05_polar": "There's a second team. Polar-orbiting satellites fly much lower, often around eight hundred kilometres up, passing close to both poles on every orbit. Being closer, they see sharper detail, and they cover the poles well. But each spot on the ground only gets a few passes a day. Geostationary satellites watch the same view constantly.",
 "06_spectrum": "Step two: the light. Hot things glow at short wavelengths, and cooler things glow at longer ones. The Sun's light peaks in the visible range, the colours our eyes can see. But the Earth, at around fifteen degrees Celsius, glows too. Its glow peaks near ten micrometres, deep in the infrared, about twenty times longer than visible light.",
 "07_glow": "Here's the key idea. Everything that's warm is giving off infrared all the time. The sea, the land, and the clouds. Day and night. No sunlight needed. And the warmer something is, the more it glows. So a cold cloud top, high in the sky, gives off much less infrared than the warm ground beneath it.",
 "08_window": "But can that heat reach space? Most of it, yes, at the right wavelengths. Around ten to twelve micrometres, clear air is mostly transparent. This is called an atmospheric window. Weather satellites have a channel right inside it, near ten point eight micrometres. Around six to seven micrometres, though, water vapour soaks up the heat. We'll come back to that.",
 "09_vis": "Step three: the visible channel. It works like a camera. Sunlight hits the clouds and the ground, and some of it bounces back up to the satellite. Thick clouds reflect a lot, so they look bright. The sea reflects very little, so it looks dark. And land sits somewhere in between.",
 "10_vis_good": "Visible's big strength is detail. On modern satellites, a visible pixel is often about half a kilometre across, while an infrared pixel is often around two kilometres. So the visible picture shows the texture of the clouds beautifully: the bumpy tops of growing storms, thin streaks, and small puffy clouds that infrared might blur together.",
 "11_vis_fail": "But visible has one big weakness. As evening sweeps across the disc, the picture simply fades to black. No sunlight means nothing to reflect. At dawn and dusk, the light is low and the shadows are long. So for half of every day, the visible channel is almost useless. To see at night, you need the heat.",
 "12_lapse": "Step four: infrared. In the lower part of the atmosphere, the air gets colder as you go up, by about six and a half degrees Celsius per kilometre, on average. So a low cloud at one or two kilometres might be a few degrees above freezing. And a high cloud at ten kilometres can be around minus fifty. Real days vary, but the pattern holds.",
 "13_pixels": "The infrared channel measures how much heat arrives from each spot. And from that, it works out a temperature for every pixel, called the brightness temperature. Warm sea shows up as about seventeen degrees. A high cloud top, maybe minus fifty or colder. It works exactly the same, day or night.",
 "14_invert": "Now, a raw heat picture would show warm things bright and cold clouds dark. So infrared pictures are usually flipped: cold is painted white, and warm is dark. That makes clouds look like clouds. Forecasters often add colours to the very coldest tops, below about minus forty five, because those mark the tallest, strongest storms.",
 "15_ir_fail": "Infrared has a weakness too: low fog at night. The top of a fog bank is almost the same temperature as the ground below it, so in a single infrared channel it nearly vanishes. The trick is a second channel, at three point nine micrometres. Fog droplets glow less at that wavelength, so subtracting one channel from the other makes the fog stand out.",
 "16_wv": "Step five: water vapour. Remember the wavelengths where water vapour soaks up heat? Satellites use those too, around six to seven micrometres. In this channel, the satellite sees the glow of the moisture itself, high in the atmosphere, even where there are no clouds at all. Moist air shows up bright, and dry sinking air shows up dark. Forecasters watch it to follow jet streams and developing storms.",
 "17_scan": "Step six: inside the camera. The imager doesn't take one snapshot. A moving mirror sweeps the view across rows of detectors, one strip at a time. Strip by strip, the whole picture is built up. Different detectors handle different wavelengths, so one sweep collects visible, infrared and water vapour channels together.",
 "18_cold": "There's a twist. An infrared camera is a heat detector, so its own warmth would drown out the signal. So the infrared detectors are chilled far below freezing. And to stay accurate, the imager regularly looks at a built-in target at a known temperature, and at cold, empty space. Two known points, so every pixel's temperature can be trusted.",
 "19_cadence": "How often do we get a new picture? Modern geostationary imagers scan the whole disc about every ten to fifteen minutes. And they can scan smaller areas, like a region with severe storms, as often as about once a minute. The data streams down to dishes on the ground, where it's processed into images within minutes.",
 "20_loop": "Step seven: from pixels to a forecast. Play the pictures in order, and the clouds start to move. That's the satellite loop you see on the weather news. Computers track the clouds from frame to frame, and turn that motion into wind measurements, at the height of each cloud. Those winds feed straight into forecast models.",
 "21_blend": "One last thing. Many apps show a lovely full-colour Earth, day and night. Often, that's a blend: visible pictures on the day side, and infrared clouds on the night side. And some add a stored map of the land and sea underneath the night clouds. That colour wasn't seen tonight. The clouds were.",
 "22_score": "The scorecard. Working at night? Infrared wins. Sharpest detail? Visible wins. Telling how high a cloud is? Infrared, from its temperature. Telling thick cloud from thin, by day? Visible does that well. And low fog at night? Neither one alone. That needs two infrared channels together.",
 "23_recap": "Let's recap! Park a satellite thirty five thousand, eight hundred kilometres up, so it hangs over one spot. Everything warm glows in infrared, day and night. Colder means higher, so cloud tops show up white. Visible adds sharp detail by day. Extra channels catch fog and water vapour. And a chilled, scanning camera sends a fresh picture every few minutes.",
 "24_end": "Next episode: how does video streaming keep playing when your internet slows down? Subscribe so you don't miss it!",
}
OUTPUT = "how_weather_satellites_see_at_night_ep42_narrated.mp4"

def render(name, fn, dur): S.render_to("ep42", name, fn, dur)

if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(S.preview("ep42", SCENES))
