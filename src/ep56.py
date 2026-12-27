"""Tech 101, episode 56: How does an MRI scanner see inside your body?  (chalk style, what-happens-if)

We follow one scan, from sliding into the tube to the finished image.
Chapters: 1 the magnet (superconducting coil, 1.5 T vs Earth's ~50 uT, liquid helium, always on, metal safety),
2 lining up (water and fat full of hydrogen; each nucleus a single spinning proton = tiny magnet; in the field a
tiny excess lines up, ~5 per million at 1.5 T and body temperature, computed; huge numbers per cubic mm; precession
at the Larmor frequency, 42.58 MHz per tesla -> ~64 MHz at 1.5 T), 3 the radio pulse (resonance, tipping the
magnetisation, the signal induced in a receiver coil, radio not X-rays), 4 where is it coming from (gradient coils,
slice selection, frequency encoding + Fourier transform, phase encoding repeated many times, the raw-data grid
and the 2D Fourier transform -- computed here from a drawn phantom; the knocking noise), 5 contrast (T1 regrowth,
T2 fading, fat vs fluid, weighting by timing, gadolinium contrast), 6 lying still (example timing, motion, safety).

Numbers are computed below. Example values are labelled on screen (the 10 mT/m gradient, 256 repeats, the 0.5 s
repeat time). The head images are simplified drawings, not real scans. No brands, logos, products or people.
"""
import math, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import style
from style import clamp, ease, prog, grow, mix
from ep4 import A, lerp, write, sketch_box, cross, tick
from ep20 import chalk, chalk_arrow, wave

S = style.get("chalk")
W, H, FPS = S.W, S.H, S.FPS
VOICE, SPEED, LANG = S.VOICE, S.SPEED, S.LANG

HI, OK, BAD = S.HILITE, S.GOOD, S.BAD
MAG = S.ACCENT                          # main field / magnet: chalk blue
RF = S.EXTRA                            # radio: lilac
GR = (240, 170, 100)                    # gradients: orange chalk
PRO = HI                                # protons: yellow

# ---- numbers (computed; shown on screen and quoted in the narration)
GAMMA_MHZ_T = 42.577                    # hydrogen nucleus: precession frequency per tesla
B0 = 1.5                                # common clinical field, tesla (3 T also common)
F0 = GAMMA_MHZ_T * B0                   # ~63.9 MHz
F3 = GAMMA_MHZ_T * 3.0                  # ~127.7 MHz
B_EARTH = 50e-6                         # Earth's field, roughly 25-65 microtesla
RATIO = B0 / B_EARTH                    # ~30,000
HBAR, KB, T_BODY = 1.0546e-34, 1.381e-23, 310.0
GAMMA_RAD = 2 * math.pi * GAMMA_MHZ_T * 1e6
EXCESS = GAMMA_RAD * HBAR * B0 / (2 * KB * T_BODY)       # fraction of extra aligned nuclei, ~4.9e-6
EXCESS_PPM = EXCESS * 1e6
assert 4.5 < EXCESS_PPM < 5.5
H_PER_MM3 = (1e-3 / 18.015) * 6.022e23 * 2              # 1 mm^3 of water = 1 mg -> ~6.7e19 hydrogen nuclei
EXTRA_PER_MM3 = H_PER_MM3 * EXCESS                      # ~3e14
G_EX = 10e-3                            # example gradient, tesla per metre
HZ_PER_MM = GAMMA_MHZ_T * 1e6 * G_EX * 1e-3             # ~426 Hz per mm
N_PE, TR = 256, 0.5                     # example: 256 repeats, 0.5 s apart
SEQ_S = N_PE * TR                       # 128 s
assert abs(F0 - 63.9) < 0.1 and abs(RATIO - 30000) < 1 and abs(HZ_PER_MM - 425.8) < 1


# ======================================================================= phantom + Fourier transform (computed once)
def _phantom(n=256, kind="T1"):
    """A simplified axial head drawing: fat under the scalp, dark skull, brain, fluid-filled ventricles."""
    val = {"T1": dict(fat=0.95, bone=0.05, brain=0.55, csf=0.12), "T2": dict(fat=0.55, bone=0.05, brain=0.42, csf=0.98)}[kind]
    im = Image.new("L", (n, n), 0)
    g = ImageDraw.Draw(im)
    c = n / 2
    def ell(rx, ry, v, dx=0, dy=0): g.ellipse([c - rx + dx, c - ry + dy, c + rx + dx, c + ry + dy], fill=int(v * 255))
    ell(0.40 * n, 0.46 * n, val["fat"]); ell(0.37 * n, 0.43 * n, val["bone"]); ell(0.345 * n, 0.405 * n, val["brain"])
    ell(0.05 * n, 0.12 * n, val["csf"], -0.05 * n, -0.02 * n); ell(0.05 * n, 0.12 * n, val["csf"], 0.05 * n, -0.02 * n)
    ell(0.02 * n, 0.03 * n, val["csf"], 0, 0.17 * n)
    a = np.asarray(im.filter(ImageFilter.GaussianBlur(1.0)), np.float32) / 255.0
    return a


_CACHE = {}


def head_img(kind, size, col=(238, 238, 230)):
    """Return an RGB image of the phantom tinted chalk-white (simplified drawing)."""
    key = ("head", kind, size)
    if key not in _CACHE:
        a = _phantom(256, kind)
        rgb = np.clip(np.array(S.BG, np.float32) * (1 - a[..., None]) + np.array(col, np.float32) * a[..., None], 0, 255)
        _CACHE[key] = Image.fromarray(rgb.astype("uint8")).resize((size, size), Image.BICUBIC)
    return _CACHE[key]


def kspace_img(size):
    """Log-magnitude of the 2D Fourier transform of the T1 phantom: what the raw MRI data grid looks like."""
    key = ("k", size)
    if key not in _CACHE:
        F = np.fft.fftshift(np.fft.fft2(_phantom(256, "T1")))
        m = np.log1p(np.abs(F)); m = (m - m.min()) / (m.max() - m.min())
        m = np.clip((m - 0.2) / 0.55, 0, 1) ** 1.1
        rgb = np.array(S.BG, np.float32) * (1 - m[..., None]) + np.array(MAG, np.float32) * m[..., None]
        _CACHE[key] = Image.fromarray(np.clip(rgb, 0, 255).astype("uint8")).resize((size, size), Image.BICUBIC)
    return _CACHE[key]


def paste(d, img, xy, k, rows=None):
    """Paste an image onto the frame, fading in with k; rows (0..1) reveals it top to bottom."""
    if k <= 0.01: return
    base = d._image
    x, y = int(xy[0]), int(xy[1])
    w, h = img.size
    region = base.crop((x, y, x + w, y + h))
    out = Image.blend(region, img, clamp(k))
    if rows is not None and rows < 1:
        hh = int(h * clamp(rows))
        if hh <= 0: return
        out = out.crop((0, 0, w, hh)); base.paste(out, (x, y)); return
    base.paste(out, (x, y))


# ======================================================================= helpers
def ring(d, c, r, col, k, width=5, st=S):
    if k <= 0.01: return
    n = max(24, int(r / 5))
    pts = [(c[0] + r * math.cos(-math.pi / 2 + 2 * math.pi * i / n), c[1] + r * math.sin(-math.pi / 2 + 2 * math.pi * i / n)) for i in range(n + 1)]
    chalk(d, pts, col, k, width, st)


def scanner_front(d, cx, cy, s, k, st=S, layers=False, kl=0.0, table=True):
    """Front view of a generic scanner: a big housing with a round tunnel, and the patient table."""
    if k <= 0.01: return
    R, r = 300 * s, 140 * s
    d.rounded_rectangle([cx - R - 30 * s, cy - R, cx + R + 30 * s, cy + R + 20 * s], int(70 * s), fill=st.fade(st.PANEL, k))
    chalk(d, st._rr_points((cx - R - 30 * s, cy - R, cx + R + 30 * s, cy + R + 20 * s), 70 * s) +
          [st._rr_points((cx - R - 30 * s, cy - R, cx + R + 30 * s, cy + R + 20 * s), 70 * s)[0]], st.LINE, k, 5, st)
    if layers and kl > 0.01:
        for i, (rr, col) in enumerate(((R - 30 * s, MAG), (R - 75 * s, GR), (r + 28 * s, RF))):
            ring(d, (cx, cy), rr, col, clamp(kl * 3 - i), 7 if i == 0 else 5, st)
    st.circle(d, (cx, cy), r, mix(st.BG, (0, 0, 0), 0.25), st.LINE, 5, k)
    if table:
        chalk(d, [(cx - r * 0.9, cy + r * 0.55), (cx + r * 0.9, cy + r * 0.55)], st.DIM, k, 6, st)
        chalk(d, [(cx - 60 * s, cy + R + 20 * s), (cx - 60 * s, cy + R + 70 * s)], st.DIM, k, 5, st)
        chalk(d, [(cx + 60 * s, cy + R + 20 * s), (cx + 60 * s, cy + R + 70 * s)], st.DIM, k, 5, st)


def coil_side(d, x0, x1, cy, rad, turns, col, k, width=5, st=S):
    """A solenoid seen from the side: loops drawn as narrow ellipses."""
    if k <= 0.01: return
    for i in range(turns):
        kk = clamp(k * turns - i)
        x = x0 + (x1 - x0) * (i + 0.5) / turns
        pts = [(x + 14 * math.cos(2 * math.pi * j / 24), cy + rad * math.sin(2 * math.pi * j / 24)) for j in range(25)]
        chalk(d, pts, col, kk, width, st)


def proton(d, c, r, ang, k, col=PRO, st=S, arrow=True, spin=0.0, label=True):
    """A hydrogen nucleus: a ball with '+' and a magnet arrow at angle ang (0 = straight up, radians)."""
    if k <= 0.01: return
    x, y = c
    st.circle(d, c, r, mix(st.BG, col, 0.35), col, 4, k)
    if label: write(d, c, "+", int(r * 1.2), col, k, "Bold", "mm", st=st)
    if arrow:
        L = r * 2.1
        a = (x - L * math.sin(ang) * 0.75, y + L * math.cos(ang) * 0.75)
        b = (x + L * math.sin(ang), y - L * math.cos(ang))
        st.arrow(d, a, b, st.TXT, 4, k)
    if spin:
        pts = [(x + r * 1.35 * math.cos(u), y - r * 0.4 * math.sin(u) - r * 0.2) for u in np.linspace(0.3 + spin, 2.6 + spin, 12)]
        chalk(d, pts, st.DIM, k, 3, st)


def precess(d, c, L, tilt, phase, k, col=PRO, st=S, cone=True, width=6):
    """A magnetisation arrow tilted by `tilt` from vertical, sweeping round at `phase`; cone drawn as an ellipse."""
    if k <= 0.01: return
    x, y = c
    rr = L * math.sin(tilt)
    top = y - L * math.cos(tilt)
    if cone and rr > 4:
        pts = [(x + rr * math.cos(u), top + rr * 0.28 * math.sin(u)) for u in np.linspace(0, 2 * math.pi, 40)]
        chalk(d, pts, st.DIM, k, 3, st)
    tip = (x + rr * math.cos(phase), top + rr * 0.28 * math.sin(phase))
    st.arrow(d, c, tip, col, width, k)
    return tip


def field_lines(d, x0, x1, y0, y1, n, col, k, st=S, up=True):
    for i in range(n):
        x = x0 + (x1 - x0) * (i + 0.5) / n
        a, b = ((x, y1), (x, y0)) if up else ((x, y0), (x, y1))
        chalk_arrow(d, a, b, mix(st.BG, col, 0.55), clamp(k * 1.5 - i * 0.05), 3, st)


def pulse_wave(d, x0, ym, w, amp, cycles, k, col, t=0.0, st=S, env=True, width=4):
    """A burst of radio wave with a smooth envelope."""
    f = (lambda u: math.sin(2 * math.pi * cycles * u - t * 8) * (math.sin(math.pi * u) ** 2 if env else 1))
    wave(d, x0, ym, w, amp, cycles, 0, col, k, width, st, f=f)


def fid(u, decay=4.0, cyc=14, t=0.0):
    return math.exp(-decay * u) * math.sin(2 * math.pi * cyc * u - t * 6)


def big_num(d, c, s, size, col, k, sub=None, st=S):
    write(d, c, s, size, col, k, "Bold", "mm", st=st)
    if sub: write(d, (c[0], c[1] + size * 0.8), sub, int(size * 0.4), st.DIM, (k - 0.3) / 0.7, "Regular", "mm", st=st)


# ======================================================================= hook + cover
def s_hook(d, t, dur):
    S.chrome(d, "", "", "No X-rays and no camera. An MRI scanner builds a picture of your insides by listening to the water in your body.", t, dur)
    k = A(t, dur, 0.02, 0.25)
    scanner_front(d, 520, 520, 0.95, k)
    # a radio wave coming out of the tunnel to an ear-like "listening" coil
    kw = A(t, dur, 0.3, 0.55)
    pulse_wave(d, 870, 520, 420, 50, 7, kw, RF, t, env=False)
    kh = A(t, dur, 0.5, 0.75)
    paste(d, head_img("T1", 330), (1340, 330), kh)
    write(d, (1505, 290), "a slice of your head", 34, S.DIM, kh, "Bold", "mm")
    write(d, (1505, 700), "(simplified drawing)", 26, S.DIM, A(t, dur, 0.65, 0.8), "Regular", "mm")


def s_cover(d, t, dur):
    S.chrome(d, "", "Follow one scan", "We'll follow one scan from start to finish: the magnet, the line-up, the radio pulse, finding where, contrast, and why you lie still.", t, dur)
    steps = [("1", "a giant magnet", MAG), ("2", "your hydrogen lines up", PRO), ("3", "a radio pulse, an echo", RF),
             ("4", "where did it come from?", GR), ("5", "why tissues look different", OK), ("6", "why you lie still", S.TXT)]
    for i, (n, s_, col) in enumerate(steps):
        kk = A(t, dur, 0.05 + i * 0.12, 0.17 + i * 0.12)
        c_, r_ = i % 2, i // 2
        x, y = 160 + c_ * 820, 270 + r_ * 175
        sketch_box(d, (x, y, x + 780, y + 140), col, kk)
        write(d, (x + 45, y + 70), n, 60, col, kk, "Bold", "lm")
        write(d, (x + 110, y + 70), s_, 40, S.TXT, (kk - 0.3) / 0.7, "Bold", "lm")


# ======================================================================= step 1: the magnet
def s_magnet(d, t, dur):
    S.chrome(d, "STEP 1 · THE MAGNET", "The tube is a giant magnet", f"A common scanner field is {B0} tesla: about {RATIO:,.0f} times stronger than Earth's magnetic field.", t, dur)
    k = A(t, dur, 0.02, 0.2)
    scanner_front(d, 480, 540, 0.85, k, layers=True, kl=A(t, dur, 0.15, 0.4))
    kl = A(t, dur, 0.3, 0.45)
    write(d, (480, 850), "coils of wire all the way round", 30, MAG, kl, "Bold", "mm")
    kb = A(t, dur, 0.45, 0.6)
    sketch_box(d, (1000, 280, 1780, 560), MAG, kb)
    big_num(d, (1390, 380), f"{B0} T", 96, MAG, kb, "a common scanner (3 T is common too)")
    kc = A(t, dur, 0.6, 0.75)
    sketch_box(d, (1000, 600, 1780, 820), S.LINE, kc)
    write(d, (1390, 660), "Earth's field: about 0.00005 T", 36, S.TXT, kc, "Bold", "mm")
    write(d, (1390, 740), f"scanner: about {RATIO:,.0f} times stronger", 40, HI, A(t, dur, 0.72, 0.85), "Bold", "mm")


def s_cold(d, t, dur):
    S.chrome(d, "STEP 1 · THE MAGNET", "Super cold, and always on", "The coil is superconducting, chilled by liquid helium to about -269 °C. Current flows with no resistance, so the field never switches off.", t, dur)
    k = A(t, dur, 0.03, 0.25)
    # a loop of wire with current going round and round
    cx, cy, R = 520, 490, 200
    ring(d, (cx, cy), R, MAG, k, 12)
    ring(d, (cx, cy), R + 40, mix(S.BG, MAG, 0.4), A(t, dur, 0.2, 0.35), 4)
    ka = A(t, dur, 0.2, 0.3)
    if ka > 0.01:
        for i in range(6):
            a = t * 1.6 + i * math.pi / 3
            p = (cx + R * math.cos(a), cy + R * math.sin(a))
            q = (cx + R * math.cos(a + 0.25), cy + R * math.sin(a + 0.25))
            S.arrow(d, p, q, HI, 5, ka)
    write(d, (cx, cy - 20), "current", 40, HI, ka, "Bold", "mm")
    write(d, (cx, cy + 30), "keeps flowing", 34, S.TXT, ka, "Bold", "mm")
    write(d, (cx, cy + 290), "liquid helium: about -269 °C", 32, MAG, A(t, dur, 0.3, 0.45), "Bold", "mm")
    rows = [("superconducting wire", "zero resistance when this cold", MAG),
            ("no power needed to keep it going", "the field stays on, day and night", HI),
            ("so: no loose metal near the room", "steel objects get pulled in hard", BAD)]
    for i, (a_, b_, col) in enumerate(rows):
        kk = A(t, dur, 0.4 + i * 0.15, 0.52 + i * 0.15)
        y = 290 + i * 180
        sketch_box(d, (920, y, 1800, y + 150), col, kk)
        write(d, (960, y + 50), a_, 38, col, kk, "Bold", "lm")
        write(d, (960, y + 105), b_, 30, S.TXT, (kk - 0.3) / 0.7, "Regular", "lm")


# ======================================================================= step 2: lining up
def s_water(d, t, dur):
    S.chrome(d, "STEP 2 · LINING UP", "You're full of hydrogen", "Your body is mostly water and fat, and both are packed with hydrogen. The nucleus of a hydrogen atom is just one proton.", t, dur)
    k = A(t, dur, 0.03, 0.22)
    # water molecule
    O = (470, 520)
    S.circle(d, O, 110, mix(S.BG, BAD, 0.35), BAD, 5, k)
    write(d, O, "O", 90, S.TXT, k, "Bold", "mm")
    kh = A(t, dur, 0.15, 0.35)
    for ang in (-52, 52):
        a = math.radians(90 + ang)
        c = (O[0] + 175 * math.cos(a) * -1 if False else O[0] + 175 * math.sin(math.radians(ang)), O[1] + 175 * math.cos(math.radians(ang)))
        chalk(d, [lerp(O, c, 0.62), lerp(O, c, 0.72)], S.LINE, kh, 6)
        S.circle(d, c, 62, mix(S.BG, PRO, 0.35), PRO, 5, kh)
        write(d, c, "H", 60, S.TXT, kh, "Bold", "mm")
    write(d, (470, 300), "water: H2O", 44, S.TXT, A(t, dur, 0.1, 0.25), "Bold", "mm")
    write(d, (470, 820), "two hydrogen atoms in every molecule", 30, S.DIM, A(t, dur, 0.25, 0.4), "Regular", "mm")
    # zoom into a hydrogen nucleus
    kz = A(t, dur, 0.45, 0.65)
    chalk_arrow(d, (800, 520), (1000, 520), S.DIM, kz, 4)
    proton(d, (1200, 500), 110, 0, kz, arrow=False)
    write(d, (1200, 680), "the nucleus: a single proton", 38, PRO, A(t, dur, 0.6, 0.75), "Bold", "mm")
    write(d, (1200, 740), "this is what MRI listens to", 32, S.TXT, A(t, dur, 0.7, 0.85), "Regular", "mm")
    S.pill(d, (1560, 300), "the N in NMR: nucleus, not radioactivity", 22, S.DIM, A(t, dur, 0.82, 0.92))


def s_spin(d, t, dur):
    S.chrome(d, "STEP 2 · LINING UP", "Each proton is a tiny magnet", "A proton spins, and that makes it a tiny magnet. Normally, all those little magnets point every which way.", t, dur)
    k = A(t, dur, 0.03, 0.2)
    proton(d, (420, 520), 120, 0.0, k, spin=t * 2)
    write(d, (420, 330), "N", 40, MAG, k, "Bold", "mm")
    write(d, (420, 760), "spinning charge = tiny magnet", 32, S.DIM, A(t, dur, 0.15, 0.3), "Bold", "mm")
    kr = A(t, dur, 0.35, 0.6)
    rng = np.random.default_rng(5)
    angs = rng.uniform(0, 2 * math.pi, 20)
    for i in range(20):
        c_, r_ = i % 5, i // 5
        p = (920 + c_ * 190, 330 + r_ * 135)
        proton(d, p, 30, angs[i] + 0.3 * math.sin(t * 0.8 + i), clamp(kr * 20 - i), label=False)
    write(d, (1300, 870), "no field: random, so they cancel out", 34, S.TXT, A(t, dur, 0.65, 0.8), "Bold", "mm")


def s_align(d, t, dur):
    S.chrome(d, "STEP 2 · LINING UP", "A tiny majority lines up", f"In the scanner, slightly more point with the field than against it: only about {EXCESS_PPM:.0f} in a million. But that's enough.", t, dur)
    k = A(t, dur, 0.02, 0.18)
    field_lines(d, 140, 860, 280, 840, 6, MAG, k)
    write(d, (500, 255), "the magnet's field", 30, MAG, k, "Bold", "mm")
    kp = A(t, dur, 0.15, 0.4)
    for i in range(20):
        c_, r_ = i % 5, i // 5
        p = (220 + c_ * 140, 360 + r_ * 125)
        down = i in (3, 8, 11, 14, 17, 19, 6, 12, 1)
        proton(d, p, 26, math.pi if down else 0.0, clamp(kp * 20 - i), BAD if down else PRO, label=False)
    write(d, (500, 870), "with the field: just slightly more", 30, S.TXT, A(t, dur, 0.4, 0.5), "Bold", "mm")
    kn = A(t, dur, 0.5, 0.65)
    sketch_box(d, (980, 280, 1780, 520), HI, kn)
    big_num(d, (1380, 370), f"about {EXCESS_PPM:.0f} in a million", 60, HI, kn, f"extra ones, at {B0} T and body temperature")
    kv = A(t, dur, 0.65, 0.8)
    sketch_box(d, (980, 570, 1780, 830), OK, kv)
    write(d, (1380, 625), "1 cubic millimetre of water:", 32, S.TXT, kv, "Bold", "mm")
    write(d, (1380, 690), f"about {H_PER_MM3 / 1e18:.0f} billion billion hydrogen nuclei", 34, S.TXT, kv, "Bold", "mm")
    write(d, (1380, 770), f"so ~{EXTRA_PER_MM3 / 1e12:.0f} trillion extra, all pulling together", 34, OK, A(t, dur, 0.75, 0.88), "Bold", "mm")


def s_wobble(d, t, dur):
    S.chrome(d, "STEP 2 · LINING UP", "They wobble at a set rate", f"Like a tilted spinning top, they wobble around the field. For hydrogen at {B0} tesla, that's about {F0:.0f} million times a second.", t, dur)
    k = A(t, dur, 0.03, 0.22)
    field_lines(d, 200, 700, 260, 840, 4, MAG, k)
    precess(d, (450, 760), 420, 0.42, t * 5, k, PRO)
    write(d, (450, 850), "precession: a steady wobble", 32, S.DIM, A(t, dur, 0.2, 0.35), "Bold", "mm")
    kf = A(t, dur, 0.35, 0.5)
    sketch_box(d, (900, 280, 1780, 500), PRO, kf)
    write(d, (1340, 340), "hydrogen: 42.58 MHz per tesla", 40, S.TXT, kf, "Bold", "mm")
    write(d, (1340, 430), "stronger field = faster wobble", 34, S.DIM, (kf - 0.3) / 0.7, "Regular", "mm")
    rows = [(f"{B0} T", f"about {F0:.0f} MHz"), ("3 T", f"about {F3:.0f} MHz")]
    for i, (a_, b_) in enumerate(rows):
        kk = A(t, dur, 0.5 + i * 0.12, 0.62 + i * 0.12)
        y = 570 + i * 110
        write(d, (1000, y), a_, 48, MAG, kk, "Bold", "lm")
        chalk_arrow(d, (1130, y), (1290, y), S.DIM, kk, 4)
        write(d, (1320, y), b_, 48, HI, kk, "Bold", "lm")
    write(d, (1340, 800), "a radio frequency!", 40, RF, A(t, dur, 0.75, 0.88), "Bold", "mm")


# ======================================================================= step 3: the radio pulse
def s_pulse(d, t, dur):
    S.chrome(d, "STEP 3 · THE RADIO PULSE", "A pulse at exactly the right note", f"A radio coil sends a short pulse at {F0:.0f} MHz. Only nuclei wobbling at that rate soak it up, like pushing a swing in time.", t, dur)
    k = A(t, dur, 0.02, 0.18)
    coil_side(d, 160, 720, 520, 170, 6, RF, k)
    write(d, (440, 290), "radio coil", 32, RF, k, "Bold", "mm")
    kw = A(t, dur, 0.15, 0.4)
    pulse_wave(d, 170, 520, 540, 70, 9, kw, RF, t)
    write(d, (440, 760), f"short pulse at {F0:.0f} MHz", 32, S.TXT, kw, "Bold", "mm")
    # resonance: the arrow tips over
    tilt = (math.pi / 2) * A(t, dur, 0.4, 0.7)
    kt = A(t, dur, 0.35, 0.45)
    field_lines(d, 1000, 1700, 270, 840, 5, MAG, kt * 0.7)
    precess(d, (1350, 720), 330, tilt, t * 5, kt, PRO)
    write(d, (1350, 830), "resonance: the magnetisation tips over", 32, HI, A(t, dur, 0.55, 0.7), "Bold", "mm")
    S.pill(d, (1350, 290), "tipped 90°, sideways", 24, PRO, A(t, dur, 0.72, 0.85))


def s_echo(d, t, dur):
    S.chrome(d, "STEP 3 · THE RADIO PULSE", "Then it sends a signal back", "When the pulse stops, the tipped magnetisation keeps spinning. A spinning magnet near a coil makes a voltage: that's the signal.", t, dur)
    k = A(t, dur, 0.02, 0.2)
    precess(d, (430, 600), 270, math.pi / 2, t * 6, k, PRO, cone=True)
    write(d, (430, 760), "still spinning, sideways", 30, S.DIM, k, "Bold", "mm")
    kc = A(t, dur, 0.2, 0.35)
    coil_side(d, 720, 900, 600, 110, 3, RF, kc)
    write(d, (810, 440), "receiver coil", 30, RF, kc, "Bold", "mm")
    for i in range(3):
        a = t * 6 + i * 2.1
        chalk(d, [(560 + i * 40, 600 - 60 * math.sin(a)), (640 + i * 40, 600 - 60 * math.sin(a + 0.5))], mix(S.BG, PRO, 0.5), kc, 3)
    ks = A(t, dur, 0.35, 0.65)
    sketch_box(d, (1000, 330, 1780, 720), S.LINE, A(t, dur, 0.3, 0.4))
    chalk(d, [(1040, 525), (1740, 525)], S.DIM, A(t, dur, 0.3, 0.4), 2)
    from ep53 import plot
    plot(d, 1040, 525, 700, 150, lambda u: fid(u, 3.0, 16, 0), OK, ks, 4, n=500)
    write(d, (1390, 370), "the signal in the coil", 32, OK, A(t, dur, 0.35, 0.45), "Bold", "mm")
    write(d, (1390, 690), "time", 26, S.DIM, A(t, dur, 0.35, 0.45), "Regular", "mm")
    write(d, (1390, 800), "fades away in a fraction of a second", 32, S.TXT, A(t, dur, 0.68, 0.8), "Bold", "mm")
    S.pill(d, (1560, 270), "Faraday: changing magnet -> voltage", 22, HI, A(t, dur, 0.8, 0.9))


def s_not_xray(d, t, dur):
    S.chrome(d, "STEP 3 · THE RADIO PULSE", "Radio waves, not X-rays", "X-rays and CT shine radiation through you. MRI uses a magnet and radio waves: no ionising radiation.", t, dur)
    cols = [("X-ray and CT", ["send X-rays through you", "shadows of what blocks them", "ionising radiation"], BAD),
            ("MRI", ["magnet + radio waves", "listens to hydrogen nuclei", "no ionising radiation"], OK)]
    for i, (title, rows, col) in enumerate(cols):
        kk = A(t, dur, 0.05 + i * 0.32, 0.2 + i * 0.32)
        x = 140 + i * 840
        sketch_box(d, (x, 260, x + 800, 760), col, kk)
        write(d, (x + 400, 320), title, 46, col, kk, "Bold", "mm")
        for j, s_ in enumerate(rows):
            kj = A(t, dur, 0.12 + i * 0.32 + j * 0.06, 0.2 + i * 0.32 + j * 0.06)
            write(d, (x + 400, 440 + j * 100), s_, 36, S.TXT, kj, "Bold", "mm")
        (tick if i else cross)(d, (x + 400, 700), 26, col, A(t, dur, 0.22 + i * 0.32, 0.3 + i * 0.32))
    write(d, (W // 2, 820), "each kind of scan is good at different things", 30, S.DIM, A(t, dur, 0.8, 0.9), "Regular", "mm")


# ======================================================================= step 4: where is it coming from?
def s_where(d, t, dur):
    S.chrome(d, "STEP 4 · WHERE?", "One note from everywhere", "Every hydrogen nucleus sings the same note, so the coil hears one signal from your whole body. Where did it come from?", t, dur)
    k = A(t, dur, 0.03, 0.25)
    # a body outline (generic) with many protons all giving the same frequency
    body = [(300, 300), (420, 300), (440, 420), (520, 440), (520, 800), (200, 800), (200, 440), (280, 420), (300, 300)]
    S.circle(d, (360, 250), 60, None, S.LINE, 5, k)
    chalk(d, body, S.LINE, k, 5)
    rng = np.random.default_rng(2)
    kp = A(t, dur, 0.2, 0.4)
    for i in range(16):
        p = (230 + rng.uniform(0, 260), 460 + rng.uniform(0, 310))
        S.circle(d, p, 9, PRO, None, 2, clamp(kp * 16 - i))
    kn = A(t, dur, 0.35, 0.55)
    for i, y in enumerate((380, 520, 660)):
        pulse_wave(d, 640, y, 420, 32, 8, clamp(kn * 3 - i), PRO, t, env=False, width=3)
        write(d, (1150, y), f"{F0:.0f} MHz", 34, PRO, clamp(kn * 3 - i), "Bold", "lm")
    kq = A(t, dur, 0.65, 0.8)
    write(d, (1500, 520), "?", 220, HI, kq, "Bold", "mm")
    write(d, (900, 820), "all the same note: no way to tell where", 34, S.TXT, A(t, dur, 0.6, 0.75), "Bold", "mm")


def s_gradient(d, t, dur):
    S.chrome(d, "STEP 4 · WHERE?", "Gradient coils add a slope", f"Extra coils make the field slightly stronger on one side. Example: 10 millitesla per metre shifts the note about {HZ_PER_MM:.0f} Hz per millimetre.", t, dur)
    k = A(t, dur, 0.03, 0.2)
    x0, x1, yb = 180, 1100, 760
    chalk(d, [(x0, yb), (x1, yb)], S.LINE, k, 4)
    write(d, ((x0 + x1) / 2, yb + 50), "position across the body", 30, S.DIM, k, "Regular", "mm")
    kg = A(t, dur, 0.15, 0.4)
    ys = lambda u: 560 - 260 * u
    chalk(d, [(x0, 560), (x0 + (x1 - x0), 560)], MAG, A(t, dur, 0.1, 0.25), 4)
    write(d, (x1, 590), "main field alone: flat", 28, MAG, A(t, dur, 0.1, 0.25), "Bold", "rm")
    chalk(d, [(x0, ys(0)), (x1, ys(1))], GR, kg, 7)
    write(d, (x0 + 10, 330), "+ gradient: a slope", 30, GR, kg, "Bold", "lm")
    kn = A(t, dur, 0.4, 0.65)
    for i in range(5):
        u = (i + 0.5) / 5
        x = x0 + (x1 - x0) * u
        kk = clamp(kn * 5 - i)
        S.circle(d, (x, yb - 30), 12, PRO, None, 2, kk)
        cyc = 3 + i * 1.5
        wave(d, x - 70, 685, 140, 20, cyc, -t * 6, PRO, kk, 3)
    write(d, (640, 635), "low note  ->  high note", 34, PRO, A(t, dur, 0.6, 0.72), "Bold", "mm")
    kb = A(t, dur, 0.68, 0.82)
    sketch_box(d, (1220, 330, 1800, 720), HI, kb)
    write(d, (1510, 390), "example slope:", 32, S.DIM, kb, "Regular", "mm")
    write(d, (1510, 460), "10 mT per metre", 44, GR, kb, "Bold", "mm")
    write(d, (1510, 560), f"~{HZ_PER_MM:.0f} Hz higher", 44, HI, A(t, dur, 0.74, 0.86), "Bold", "mm")
    write(d, (1510, 630), "per millimetre", 34, S.TXT, A(t, dur, 0.74, 0.86), "Bold", "mm")
    write(d, (1510, 780), "note now = position", 36, OK, A(t, dur, 0.82, 0.92), "Bold", "mm")


def s_slice(d, t, dur):
    S.chrome(d, "STEP 4 · WHERE?", "First, pick one slice", "Switch on a slope along the body during the pulse. Only one thin slice wobbles at the pulse's note, so only that slice is tipped.", t, dur)
    k = A(t, dur, 0.03, 0.2)
    # side view of a lying body: a long rounded shape
    S.box(d, (200, 470, 1500, 650), mix(S.BG, S.LINE, 0.12), S.LINE, 80, 5, k)
    S.circle(d, (1590, 560), 85, mix(S.BG, S.LINE, 0.12), S.LINE, 5, k)
    write(d, (850, 700), "lying in the tunnel (side view)", 28, S.DIM, k, "Regular", "mm")
    kg = A(t, dur, 0.15, 0.35)
    chalk_arrow(d, (220, 400), (1650, 400), GR, kg, 6)
    write(d, (230, 360), "field slightly weaker", 28, GR, kg, "Bold", "lm")
    write(d, (1650, 360), "slightly stronger", 28, GR, kg, "Bold", "rm")
    ks = A(t, dur, 0.4, 0.55)
    sx = 1590
    if ks > 0.01:
        d.rectangle([sx - 14, 440, sx + 14, 780], fill=S.fade(mix(S.BG, HI, 0.45), ks))
    chalk(d, [(sx - 14, 440), (sx - 14, 780)], HI, ks, 4); chalk(d, [(sx + 14, 440), (sx + 14, 780)], HI, ks, 4)
    write(d, (sx, 850), "only this slice matches", 32, HI, A(t, dur, 0.5, 0.65), "Bold", "mm")
    kp = A(t, dur, 0.6, 0.75)
    write(d, (650, 790), "move the note: move the slice", 34, S.TXT, kp, "Bold", "mm")
    write(d, (650, 845), "and tilt it any way you like", 30, S.DIM, A(t, dur, 0.75, 0.88), "Regular", "mm")


def s_freq(d, t, dur):
    S.chrome(d, "STEP 4 · WHERE?", "Across: each column, a different note", "While listening, a slope across the slice gives each column its own note. A Fourier transform splits the chord back into its notes.", t, dur)
    k = A(t, dur, 0.03, 0.2)
    # a slice with 6 columns, each a different note
    x0, y0, cw, ch = 160, 300, 90, 420
    for i in range(6):
        kk = clamp(k * 6 - i)
        sketch_box(d, (x0 + i * cw, y0, x0 + (i + 1) * cw - 10, y0 + ch), mix(S.LINE, GR, i / 5), kk, 8, 3)
    chalk_arrow(d, (x0, y0 + ch + 40), (x0 + 6 * cw, y0 + ch + 40), GR, A(t, dur, 0.1, 0.25), 5)
    write(d, (x0 + 3 * cw, y0 + ch + 85), "low note -> high note", 28, GR, A(t, dur, 0.1, 0.25), "Bold", "mm")
    # the combined chord
    kc = A(t, dur, 0.25, 0.5)
    amps = [0.2, 0.9, 0.6, 0.6, 0.9, 0.2]
    chord = lambda u: sum(a * math.sin(2 * math.pi * (6 + 3 * i) * u) for i, a in enumerate(amps)) / 2.4
    write(d, (1060, 280), "what the coil hears: one chord", 30, S.TXT, kc, "Bold", "mm")
    from ep53 import plot
    plot(d, 780, 395, 560, 55, chord, OK, kc, 3, n=600)
    kf = A(t, dur, 0.5, 0.62)
    sketch_box(d, (860, 480, 1260, 555), HI, kf)
    write(d, (1060, 517), "Fourier transform", 32, HI, kf, "Bold", "mm")
    kb = A(t, dur, 0.6, 0.8)
    for i, a in enumerate(amps):
        kk = clamp(kb * 6 - i)
        x = 800 + i * 95
        d.rectangle([x, 760 - 160 * a, x + 60, 760], fill=S.fade(mix(S.BG, OK, 0.6), kk))
        chalk(d, [(x, 760), (x, 760 - 160 * a), (x + 60, 760 - 160 * a), (x + 60, 760)], OK, kk, 3)
    write(d, (1085, 800), "bar height = signal from each column", 28, S.TXT, A(t, dur, 0.78, 0.9), "Bold", "mm")


def s_phase(d, t, dur):
    S.chrome(d, "STEP 4 · WHERE?", "Up and down: a twist, repeated", f"For the other direction, a short slope before listening gives each row a different twist. Repeat with different twists: for example {N_PE} times.", t, dur)
    k = A(t, dur, 0.03, 0.2)
    rows = 5
    for r in range(rows):
        y = 310 + r * 95
        kk = clamp(k * rows - r)
        write(d, (180, y), f"row {r + 1}", 30, S.DIM, kk, "Bold", "lm")
        for c in range(5):
            tw = A(t, dur, 0.2, 0.5) * (r - 2) * 0.9
            p = (380 + c * 120, y)
            S.arrow(d, (p[0] - 35 * math.cos(tw), p[1] + 35 * math.sin(tw)), (p[0] + 35 * math.cos(tw), p[1] - 35 * math.sin(tw)), PRO, 4, kk)
    write(d, (620, 780), "each row twisted by a different amount", 30, PRO, A(t, dur, 0.35, 0.5), "Bold", "mm")
    kr = A(t, dur, 0.5, 0.65)
    sketch_box(d, (1060, 300, 1790, 760), GR, kr)
    write(d, (1425, 360), "one twist pattern per repeat", 32, S.TXT, kr, "Bold", "mm")
    for i in range(6):
        kk = A(t, dur, 0.55 + i * 0.04, 0.6 + i * 0.04)
        write(d, (1140, 430 + i * 50), f"repeat {i + 1}" if i < 5 else "...", 28, GR, kk, "Bold", "lm")
        if i < 5:
            for j in range(6):
                a = (i - 2) * 0.6 * j
                x = 1330 + j * 70
                chalk(d, [(x, 430 + i * 50), (x + 22 * math.cos(a), 430 + i * 50 - 16 * math.sin(a))], GR, kk, 3)
    write(d, (1425, 720), f"example: {N_PE} repeats", 34, HI, A(t, dur, 0.8, 0.9), "Bold", "mm")


def s_kspace(d, t, dur):
    S.chrome(d, "STEP 4 · WHERE?", "From raw data to a picture", "The echoes fill a grid of raw data that looks nothing like you. A 2D Fourier transform turns it into the image.", t, dur)
    kg = A(t, dur, 0.03, 0.4)
    write(d, (450, 260), "raw data grid", 34, MAG, A(t, dur, 0.02, 0.15), "Bold", "mm")
    paste(d, kspace_img(400), (250, 300), clamp(kg * 2), rows=kg)
    chalk(d, [(250, 300), (650, 300), (650, 700), (250, 700), (250, 300)], S.LINE, A(t, dur, 0.02, 0.15), 3)
    write(d, (450, 740), "one row per repeat", 28, S.DIM, A(t, dur, 0.3, 0.45), "Regular", "mm")
    kf = A(t, dur, 0.45, 0.58)
    chalk_arrow(d, (720, 500), (1100, 500), HI, kf, 6)
    write(d, (910, 450), "2D Fourier", 34, HI, kf, "Bold", "mm")
    write(d, (910, 555), "transform", 34, HI, kf, "Bold", "mm")
    ki = A(t, dur, 0.58, 0.75)
    write(d, (1370, 260), "the image", 34, OK, ki, "Bold", "mm")
    paste(d, head_img("T1", 400), (1170, 300), ki)
    write(d, (1370, 740), "(computed here from a drawing)", 26, S.DIM, A(t, dur, 0.7, 0.85), "Regular", "mm")
    write(d, (W // 2, 820), "centre of the grid: overall brightness · edges: fine detail", 28, S.TXT, A(t, dur, 0.82, 0.92), "Bold", "mm")


def s_noise(d, t, dur):
    S.chrome(d, "STEP 4 · WHERE?", "Why it's so loud", "The gradient coils switch on and off fast, inside a huge field. The forces make them shake and knock: often over 100 decibels.", t, dur)
    k = A(t, dur, 0.03, 0.2)
    scanner_front(d, 480, 540, 0.8, k, layers=True, kl=k)
    shake = 4 * math.sin(t * 40) * A(t, dur, 0.25, 0.3)
    ring(d, (480 + shake, 540), 300 * 0.8 - 75 * 0.8, GR, A(t, dur, 0.2, 0.3), 9)
    kb = A(t, dur, 0.25, 0.35)
    flick = 0.5 + 0.5 * math.sin(t * 18)
    for i, (x, y) in enumerate(((880, 340), (920, 540), (880, 740))):
        S.text(d, (x, y), "KNOCK", 44, HI, "Bold", "lm", k=kb * (0.4 + 0.6 * (flick if i % 2 else 1 - flick)))
    rows = [("current in a wire, in a strong field", "feels a force", S.TXT), ("switched thousands of times a second", "the coils vibrate", GR),
            ("often over 100 dB", "earplugs or headphones", HI)]
    for i, (a_, b_, col) in enumerate(rows):
        kk = A(t, dur, 0.4 + i * 0.15, 0.52 + i * 0.15)
        y = 290 + i * 180
        sketch_box(d, (1180, y, 1800, y + 150), col, kk)
        write(d, (1490, y + 50), a_, 30, S.TXT, kk, "Bold", "mm")
        write(d, (1490, y + 105), b_, 36, col, (kk - 0.3) / 0.7, "Bold", "mm")


# ======================================================================= step 5: contrast
def s_relax(d, t, dur):
    S.chrome(d, "STEP 5 · CONTRAST", "Two clocks: regrow and fade", "After the pulse, the magnetisation slowly regrows along the field (T1), and the sideways signal fades (T2).", t, dur)
    from ep53 import plot
    for i, (title, f, col, lab) in enumerate((("T1: regrowing", lambda u: 1 - math.exp(-4 * u), MAG, "back along the field"),
                                              ("T2: fading", lambda u: math.exp(-5 * u), OK, "the signal dies away"))):
        kk = A(t, dur, 0.05 + i * 0.35, 0.18 + i * 0.35)
        x = 150 + i * 840
        sketch_box(d, (x, 260, x + 780, 780), col, kk)
        write(d, (x + 390, 310), title, 44, col, kk, "Bold", "mm")
        chalk(d, [(x + 70, 700), (x + 720, 700)], S.LINE, kk, 3)
        chalk(d, [(x + 70, 700), (x + 70, 380)], S.LINE, kk, 3)
        write(d, (x + 720, 735), "time", 26, S.DIM, kk, "Regular", "rm")
        plot(d, x + 70, 700, 640, 300, f, col, A(t, dur, 0.12 + i * 0.35, 0.35 + i * 0.35), 5, n=200)
        write(d, (x + 390, 750), lab, 30, S.TXT, A(t, dur, 0.25 + i * 0.35, 0.35 + i * 0.35), "Bold", "mm")
    write(d, (W // 2, 830), "each tissue has its own T1 and T2", 34, HI, A(t, dur, 0.8, 0.9), "Bold", "mm")


def s_tissues(d, t, dur):
    S.chrome(d, "STEP 5 · CONTRAST", "Fat and fluid behave differently", "Fat regrows quickly, so it's bright on a T1-weighted image. Watery fluid keeps its signal long, so it's bright on a T2-weighted image.", t, dur)
    for i, (kind, title, note) in enumerate((("T1", "T1-weighted", "fat bright, fluid dark"), ("T2", "T2-weighted", "fluid bright"))):
        kk = A(t, dur, 0.05 + i * 0.35, 0.2 + i * 0.35)
        x = 260 + i * 820
        write(d, (x + 200, 270), title, 46, HI, kk, "Bold", "mm")
        paste(d, head_img(kind, 400), (x, 310), kk)
        write(d, (x + 200, 750), note, 34, S.TXT, A(t, dur, 0.15 + i * 0.35, 0.3 + i * 0.35), "Bold", "mm")
    kl = A(t, dur, 0.75, 0.85)
    chalk_arrow(d, (1000, 400), (1150, 470), S.DIM, kl, 3)
    write(d, (990, 380), "fluid-filled spaces", 26, S.DIM, kl, "Bold", "rm")
    S.pill(d, (W // 2, 820), "simplified drawings, not real scans", 22, S.DIM, A(t, dur, 0.82, 0.92))


def s_timing(d, t, dur):
    S.chrome(d, "STEP 5 · CONTRAST", "Choose the timing, choose the look", "How often you repeat the pulse, and how long you wait to listen, decide which tissues look bright. Contrast agents shorten T1 where they go.", t, dur)
    k = A(t, dur, 0.03, 0.2)
    # a pulse-timing diagram: pulse, wait, listen, repeat
    y = 420
    chalk(d, [(150, y), (1750, y)], S.LINE, k, 3)
    for j, x in enumerate((220, 1100)):
        kk = A(t, dur, 0.08 + j * 0.25, 0.18 + j * 0.25)
        d.rectangle([x, y - 110, x + 40, y], fill=S.fade(mix(S.BG, RF, 0.6), kk))
        write(d, (x + 20, y - 140), "pulse", 28, RF, kk, "Bold", "mm")
        from ep53 import plot
        plot(d, x + 260, y - 50, 360, 45, lambda u: fid(u, 2.5, 10), OK, kk, 3, n=250)
        write(d, (x + 440, y - 140), "listen", 28, OK, kk, "Bold", "mm")
    ke = A(t, dur, 0.15, 0.3)
    chalk_arrow(d, (240, y + 60), (480, y + 60), HI, ke, 4)
    write(d, (360, y + 105), "echo time", 30, HI, ke, "Bold", "mm")
    kr = A(t, dur, 0.4, 0.55)
    chalk_arrow(d, (240, y + 170), (1120, y + 170), MAG, kr, 4)
    write(d, (680, y + 215), "repeat time", 30, MAG, kr, "Bold", "mm")
    kc = A(t, dur, 0.6, 0.75)
    sketch_box(d, (1250, 520, 1790, 780), OK, kc)
    write(d, (1520, 570), "contrast agent", 36, OK, kc, "Bold", "mm")
    write(d, (1520, 630), "(gadolinium-based)", 28, S.DIM, kc, "Regular", "mm")
    write(d, (1520, 700), "shortens T1 where it goes:", 28, S.TXT, A(t, dur, 0.68, 0.8), "Bold", "mm")
    write(d, (1520, 745), "those areas light up", 28, HI, A(t, dur, 0.7, 0.82), "Bold", "mm")


# ======================================================================= step 6: lying still
def s_still(d, t, dur):
    S.chrome(d, "STEP 6 · LYING STILL", "Why it takes minutes", f"Example: {N_PE} repeats, half a second apart, is about {SEQ_S / 60:.0f} minutes for one set of images. Move during that, and the image blurs.", t, dur)
    k = A(t, dur, 0.03, 0.2)
    sketch_box(d, (160, 280, 1000, 600), HI, k)
    write(d, (580, 340), "example sequence", 32, S.DIM, k, "Regular", "mm")
    write(d, (580, 420), f"{N_PE} repeats × {TR} s", 52, S.TXT, A(t, dur, 0.1, 0.25), "Bold", "mm")
    write(d, (580, 520), f"= {SEQ_S:.0f} s, about {SEQ_S / 60:.0f} minutes", 48, HI, A(t, dur, 0.25, 0.4), "Bold", "mm")
    write(d, (580, 680), "a full exam: several sequences,", 32, S.TXT, A(t, dur, 0.4, 0.55), "Bold", "mm")
    write(d, (580, 730), "often 20 to 60 minutes in all", 32, S.TXT, A(t, dur, 0.45, 0.6), "Bold", "mm")
    kb = A(t, dur, 0.55, 0.7)
    img = head_img("T1", 320)
    if kb > 0.01:
        blur = img.filter(ImageFilter.BoxBlur(0))
        # motion: ghost copies shifted up and down
        arr = np.asarray(img, np.float32)
        ghost = (arr * 0.55 + np.roll(arr, 14, axis=0) * 0.25 + np.roll(arr, -14, axis=0) * 0.2)
        paste(d, Image.fromarray(ghost.astype("uint8")), (1260, 300), kb)
    write(d, (1420, 270), "moved during the scan:", 30, BAD, kb, "Bold", "mm")
    write(d, (1420, 660), "blurred and ghosted", 34, BAD, A(t, dur, 0.65, 0.8), "Bold", "mm")


def s_safety(d, t, dur):
    S.chrome(d, "STEP 6 · LYING STILL", "The safety checks", "Before you go in, staff check for metal and implants, because the field is always on. The radio pulses are limited so you only warm slightly.", t, dur)
    rows = [("metal check", "loose steel can be pulled into the magnet", BAD),
            ("implants and devices", "some are safe, some need special settings, some can't go in", HI),
            ("radio warming", "pulses are limited, so the body only warms slightly", RF),
            ("ear protection", "for the knocking of the gradient coils", GR)]
    for i, (a_, b_, col) in enumerate(rows):
        kk = A(t, dur, 0.05 + i * 0.2, 0.18 + i * 0.2)
        y = 270 + i * 140
        sketch_box(d, (180, y, 1740, y + 120), col, kk)
        write(d, (230, y + 60), a_, 40, col, kk, "Bold", "lm")
        write(d, (700, y + 60), b_, 32, S.TXT, (kk - 0.3) / 0.7, "Bold", "lm")


# ======================================================================= recap, end
def s_recap(d, t, dur):
    S.chrome(d, "RECAP", "How MRI sees inside you", "A huge magnet lines up your hydrogen. A radio pulse tips it, it sends a signal back, slopes encode where, and timing sets the contrast.", t, dur)
    rows = [("1", "a superconducting magnet, always on"), ("2", "a tiny majority of protons line up"),
            ("3", "they wobble at a radio frequency"), ("4", "a radio pulse tips them, they signal back"),
            ("5", "gradient slopes turn notes into places"), ("6", "T1 and T2 timing sets the contrast")]
    for i, (n, s_) in enumerate(rows):
        kk = A(t, dur, 0.05 + i * 0.12, 0.15 + i * 0.12)
        col, row = i % 2, i // 2
        x, y = 140 + col * 830, 270 + row * 165
        sketch_box(d, (x, y, x + 800, y + 140), S.LINE, kk)
        write(d, (x + 40, y + 70), n, 56, HI, kk, "Bold", "lm")
        write(d, (x + 100, y + 70), s_, 32, S.TXT, (kk - 0.3) / 0.7, "Bold", "lm")


def s_end(d, t, dur):
    k = A(t, dur, 0.02, 0.14)
    write(d, (W // 2, 250), "NEXT EPISODE", 40, S.ACCENT, k, "Bold", "mm")
    write(d, (W // 2, 370), "How does the padlock in your", 76, S.TXT, A(t, dur, 0.08, 0.3), "Bold", "mm")
    write(d, (W // 2, 465), "browser keep you safe?", 76, S.TXT, A(t, dur, 0.18, 0.4), "Bold", "mm")
    ke = A(t, dur, 0.4, 0.55)
    cx, cy = W // 2, 700
    S.box(d, (cx - 110, cy - 40, cx + 110, cy + 130), mix(S.BG, HI, 0.25), HI, 20, 5, ke)
    pts = [(cx - 70 + 140 * (0.5 - 0.5 * math.cos(u)), cy - 40 - 110 * math.sin(u)) for u in np.linspace(0, math.pi, 20)]
    chalk(d, pts, HI, ke, 10)
    S.circle(d, (cx, cy + 40), 18, S.BG, None, 2, ke)
    write(d, (W // 2, 900), "Subscribe so you don't miss it", 40, S.DIM, A(t, dur, 0.6, 0.75), "Regular", "mm")


# ======================================================================= scenes + narration
SCENES = [
    ("01_hook", s_hook, 12), ("02_cover", s_cover, 12),
    ("03_magnet", s_magnet, 16), ("04_cold", s_cold, 16),
    ("05_water", s_water, 15), ("06_spin", s_spin, 13), ("07_align", s_align, 17), ("08_wobble", s_wobble, 16),
    ("09_pulse", s_pulse, 16), ("10_echo", s_echo, 16), ("11_not_xray", s_not_xray, 15),
    ("12_where", s_where, 13), ("13_gradient", s_gradient, 17), ("14_slice", s_slice, 15), ("15_freq", s_freq, 17),
    ("16_phase", s_phase, 16), ("17_kspace", s_kspace, 15), ("18_noise", s_noise, 14),
    ("19_relax", s_relax, 15), ("20_tissues", s_tissues, 15), ("21_timing", s_timing, 16),
    ("22_still", s_still, 15), ("23_safety", s_safety, 15),
    ("24_recap", s_recap, 15), ("25_end", s_end, 8),
]

NARRATION = {
 "01_hook": "There's no X-ray inside an MRI scanner, and no camera either. Yet it can show a slice through your brain, your knee or your heart, in fine detail. It does it by listening, with radio, to the water in your body. Let's follow one scan, from start to finish.",
 "02_cover": "Here's the journey. First, the giant magnet. Then, how the hydrogen inside you lines up. Then a radio pulse, and the signal that comes back. Then the clever part: working out where each bit of signal came from. Then why different tissues look different. And finally, why you have to lie so still.",
 "03_magnet": f"Right. Step one: the magnet. That big tube is mostly coils of wire, wound all the way round you. A common hospital scanner has a field of one point five tesla, and three tesla scanners are common too. Earth's own magnetic field is around fifty millionths of a tesla. So the scanner is about thirty thousand times stronger.",
 "04_cold": "To make a field that strong, the coil is made of superconducting wire, chilled by liquid helium to about minus two hundred and sixty-nine degrees Celsius. At that temperature, the wire has zero resistance. Once the current is started, it just keeps flowing, with no power needed to keep it going. So the magnet is always on, day and night. That's why loose steel objects are kept well away.",
 "05_water": "Step two: lining up. Your body is mostly water, plus fat, and both are packed with hydrogen atoms. Every water molecule has two of them. And the nucleus of a hydrogen atom is the simplest there is: a single proton. That proton is what MRI listens to. The M R stands for magnetic resonance. The original name, N M R, has an N for nuclear, but it means the nucleus, not radioactivity.",
 "06_spin": "A proton has a property called spin, and it makes each one behave like a tiny bar magnet. In everyday life, the billions of tiny magnets in your body point in random directions. So they cancel out, and there's no overall magnetism at all.",
 "07_align": f"Now, slide into the scanner. The strong field nudges the protons, and slightly more of them point with the field than against it. How many more? At one point five tesla and body temperature, only about five in a million. That sounds hopeless. But one cubic millimetre of water holds about sixty-seven billion billion hydrogen nuclei. Five in a million of those is still hundreds of trillions, all pulling the same way.",
 "08_wobble": f"And here's the clever bit. They don't just sit there. Like a tilted spinning top, they wobble around the direction of the field. This is called precession, and its rate is fixed. For hydrogen, it's forty-two point five eight megahertz per tesla. So at one point five tesla, they wobble about sixty-four million times a second. At three tesla, about a hundred and twenty-eight million. That's a radio frequency.",
 "09_pulse": "Step three: the radio pulse. A radio coil around you sends a short burst of radio waves at exactly sixty-four megahertz. Because it matches the wobble, the protons soak up the energy, like a swing pushed in time with its motion. This is resonance. A carefully sized pulse tips their combined magnetisation over by ninety degrees, so it now points sideways.",
 "10_echo": "When the pulse stops, that sideways magnetisation keeps spinning around, sixty-four million times a second. A spinning magnet near a coil of wire makes a changing voltage in the coil. That's Faraday's law, the same idea as a generator. So the receiver coil picks up a faint radio signal coming back out of your body. It fades away in a fraction of a second.",
 "11_not_xray": "This is the big difference from an X-ray or a CT scan. Those send X-rays through you, and record the shadows. X-rays are ionising radiation. MRI uses a magnet and radio waves, which don't carry enough energy to break chemical bonds. Each kind of scan has its strengths, but MRI is especially good at showing soft tissue.",
 "12_where": "Step four, and the real puzzle. In a uniform field, every hydrogen nucleus in the scanner sings the same note, at the same frequency. So the coil hears one signal, from your whole body at once. How can we possibly tell where each bit of it came from?",
 "13_gradient": f"The answer is gradient coils. They add a small extra field that changes steadily across the body: a slope. Now the field is slightly stronger on one side, so nuclei there wobble slightly faster. For example, a slope of ten millitesla per metre shifts the note by about four hundred and twenty-six hertz for every millimetre. Suddenly, the note tells you the position.",
 "14_slice": "First, we pick one slice. Switch on a slope along the body while the radio pulse is sent. Only one thin slice of you wobbles at exactly the pulse's frequency, so only that slice gets tipped. Change the frequency, and you move the slice. Change which coils make the slope, and you can cut the slice at any angle.",
 "15_freq": "Next, positions across the slice. While we listen, switch on a slope from left to right. Now each column of the slice sings its own note, low on one side and high on the other. The coil hears them all at once, as one chord. A Fourier transform, a piece of maths that splits a sound into its notes, tells us how loud each note was, so how much signal came from each column.",
 "16_phase": f"That leaves the up and down direction. Just before listening, a short slope from top to bottom gives each row a different twist, called a phase shift. One measurement can't untangle that. So the whole thing is repeated many times, each time with a different twist. For example, two hundred and fifty-six times.",
 "17_kspace": "All those measurements fill a grid of raw data. It looks nothing like you. The middle of the grid holds the overall brightness, and the edges hold the fine detail. Then a two-dimensional Fourier transform turns the grid into the picture. What you see on screen was computed here, from a simple drawing of a head.",
 "18_noise": "And this is why an MRI is so loud. The gradient coils are switched on and off very quickly, inside that huge magnetic field. A current in a wire, in a magnetic field, feels a force. So the coils flex and knock with every switch, and the noise is often over a hundred decibels. That's why you get earplugs or headphones.",
 "19_relax": "Step five: contrast. After the pulse, two clocks start. The magnetisation slowly regrows back along the field. Its time constant is called T1. Meanwhile, the sideways signal fades, as the nuclei drift out of step with each other. That time constant is called T2. And each tissue has its own T1 and T2.",
 "20_tissues": "Fat regrows quickly, with a short T1, so it shows up bright on a T1-weighted image, while watery fluid stays dark. But watery fluid keeps its sideways signal for a long time, with a long T2, so on a T2-weighted image, fluid shines bright. Same head, same scanner, two very different pictures.",
 "21_timing": "The operator chooses the look by choosing the timing: how long to wait after the pulse before listening, called the echo time, and how often to repeat the pulse, called the repeat time. And sometimes a contrast agent is injected. The common ones are based on gadolinium, and they shorten T1 wherever they go, so those areas light up.",
 "22_still": f"Step six: lying still. Remember those repeats? Say two hundred and fifty-six of them, half a second apart. That's about two minutes for one set of images. A full exam has several sets, and often takes twenty minutes to an hour. If you move during a set, the twists no longer line up, and the image blurs and gets ghostly copies.",
 "23_safety": "And before you go in, there are safety checks. Because the magnet is always on, staff check for metal, and for implants and devices. Some are safe, some need special settings, and some can't go in at all. The radio pulses are limited, so your body only warms slightly. And ear protection deals with the knocking.",
 "24_recap": "Right, let's recap. A superconducting magnet, always on, lines up a tiny majority of your hydrogen nuclei. They wobble at a radio frequency set by the field. A radio pulse tips them over, and they send a faint signal back. Gradient slopes turn notes into positions, a Fourier transform builds the image, and the timing decides which tissues shine.",
 "25_end": "Next episode: how does the padlock in your browser keep you safe? Thanks for watching, and subscribe, so you don't miss it.",
}
OUTPUT = "mri_scanner_ep56_narrated.mp4"


def render(name, fn, dur): S.render_to("ep56", name, fn, dur)


if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(S.preview("ep56", SCENES))
