"""Tech 101, episode 59: How does wireless charging power your phone through the case?  (chalk style, myth-buster)

Chapters: 1 the trick (current makes a field; a CHANGING field induces a voltage in a second coil (Faraday);
so the pad must drive AC, typically ~100-200 kHz; a transformer split in two), 2 myth 1 "it beams power through
the air" (field falls off fast: simple on-axis model of a 4 cm loop; ferrite sheets; a few mm, thin case OK;
verdict false: near-field), 3 inside the chain (adapter DC -> inverter -> coil + capacitor ... coil + capacitor ->
rectifier -> charging chip -> battery; resonance like a swing; ping and identify; the phone talks back by load
modulation), 4 myth 2 "just like a cable" (alignment: mutual inductance of two offset loops, simple model; ring
magnets; loss sources and an example 10 W budget; typical 5-15 W; verdict false), 5 safety (coin heats by eddy
currents; power accounting; checks before charging), 6 myth 3 "it ruins your battery" (the battery gets DC either
way; heat ages lithium-ion, losses sit next to the battery, phones slow down when warm; verdict mostly false).

Numbers are computed below (simple models, labelled on screen). Example values are labelled as examples.
No brands, logos or real products: generic phone and pad sketches only.
"""
import math, sys
import numpy as np
import style
from style import clamp, ease, prog, grow, mix
from ep4 import A, lerp, write, sketch_box, cross, tick
from ep20 import chalk, chalk_arrow, wave
from ep14 import verdict, myth_card

S = style.get("chalk")
W, H, FPS = S.W, S.H, S.FPS
VOICE, SPEED, LANG = S.VOICE, S.SPEED, S.LANG

HI, OK, BAD = S.HILITE, S.GOOD, S.BAD
FLD = S.ACCENT            # magnetic field: chalk blue
CUR = HI                  # current: yellow
HEAT = BAD                # heat: pink
COPPER = (226, 172, 112)
FERR = (150, 150, 160)
DARK = mix(S.BG, (0, 0, 0), 0.22)

# ---- numbers (computed; quoted in narration)
COIL_R_MM = 20.0          # example coil: 4 cm across


def axis_field(z_mm, a=COIL_R_MM):
    """On-axis field of a single circular loop, relative to its centre: (a^2/(a^2+z^2))^(3/2)."""
    return (a * a / (a * a + z_mm * z_mm)) ** 1.5


F5, F20, F100 = axis_field(5), axis_field(20), axis_field(100)
assert F5 > 0.9 and 0.3 < F20 < 0.4 and F100 < 0.01

_TH = np.linspace(0, 2 * np.pi, 360, endpoint=False)


def mutual(off_mm, gap_mm=5.0, a=COIL_R_MM):
    """Mutual inductance (arbitrary units) of two equal coaxial-plane loops, offset sideways (Neumann formula)."""
    d = 2 * np.pi / len(_TH)
    x1, y1 = a * np.cos(_TH), a * np.sin(_TH)
    x2, y2 = off_mm + a * np.cos(_TH), a * np.sin(_TH)
    dl = np.stack([-np.sin(_TH), np.cos(_TH)], 1) * a * d
    r = np.sqrt((x1[:, None] - x2[None]) ** 2 + (y1[:, None] - y2[None]) ** 2 + gap_mm ** 2)
    return float(((dl @ dl.T) / r).sum())


M0 = mutual(0)
C10, C20 = mutual(10) / M0, mutual(20) / M0
assert 0.6 < C10 < 0.7 and 0.25 < C20 < 0.33           # "about two thirds", "under a third"
OFFS = np.linspace(0, 30, 31)
COUP = [max(0.0, mutual(o) / M0) for o in OFFS]

P_IN, P_BATT_W, P_BATT_C = 10.0, 7.0, 9.0               # example budget (labelled as example)


# ======================================================================= drawing helpers
def coil_top(d, c, R, turns, col, k, width=5, st=S):
    """A flat spiral coil seen from above."""
    if k <= 0.01: return
    x, y = c
    n = 60 * turns
    r0 = R * 0.35
    pts = []
    for i in range(n + 1):
        u = i / n
        a = 2 * math.pi * turns * u
        r = r0 + (R - r0) * u
        pts.append((x + r * math.cos(a), y + r * math.sin(a)))
    chalk(d, pts, col, k, width, st)


def coil_side(d, cx, y, R, k, col=COPPER, n=4, sign=1, st=S, r=9):
    """A flat coil seen edge-on: wire cross-sections on each side; dot = current out, cross = current in."""
    if k <= 0.01: return
    for side in (-1, 1):
        for i in range(n):
            x = cx + side * (R * 0.4 + (R * 0.6) * i / max(1, n - 1))
            st.circle(d, (x, y), r, mix(st.BG, col, 0.5), col, 3, k)
            s = sign * side
            if abs(sign) > 0.05:
                if s > 0: st.circle(d, (x, y), 3, col, None, 1, k)
                else:
                    d.line([(x - 4, y - 4), (x + 4, y + 4)], fill=st.fade(col, k), width=2)
                    d.line([(x - 4, y + 4), (x + 4, y - 4)], fill=st.fade(col, k), width=2)


def loops(d, cx, cy, R, k, strength=1.0, col=FLD, n=4, st=S, squash=1.0, width=3):
    """Field lines of a flat coil (side view): loops round each side of the winding, through the middle."""
    kk = k * clamp(abs(strength))
    if kk <= 0.01: return
    c = mix(st.BG, col, 0.35 + 0.65 * clamp(abs(strength)))
    for side in (-1, 1):
        for i in range(n):
            rx = R * (0.22 + 0.2 * i)
            ry = rx * 1.3 * squash
            ex = cx + side * R * 0.7
            pts = [(ex + side * rx * math.cos(a) - side * 0, cy + ry * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 48)]
            st.line(d, pts, c, width, kk)
    # arrow showing direction through the middle
    if strength > 0.05: chalk_arrow(d, (cx, cy + R * 0.5), (cx, cy - R * 0.9), c, kk, 4, st)
    elif strength < -0.05: chalk_arrow(d, (cx, cy - R * 0.5), (cx, cy + R * 0.9), c, kk, 4, st)


def phone_side(d, x0, y0, w, h, k, st=S, col=None):
    sketch_box(d, (x0, y0, x0 + w, y0 + h), col or st.LINE, k, 14, 4, fill=mix(st.BG, (0, 0, 0), 0.15), st=st)


def pad_side(d, cx, y0, w, h, k, st=S):
    sketch_box(d, (cx - w / 2, y0, cx + w / 2, y0 + h), st.LINE, k, h / 2, 4, fill=mix(st.BG, st.LINE, 0.12), st=st)


def phone_top(d, c, w, h, k, st=S, screen=True):
    x, y = c
    sketch_box(d, (x - w / 2, y - h / 2, x + w / 2, y + h / 2), st.LINE, k, 34, 5, fill=DARK, st=st)
    if screen and k > 0.3:
        sketch_box(d, (x - w / 2 + 18, y - h / 2 + 40, x + w / 2 - 18, y + h / 2 - 40), mix(st.BG, st.LINE, 0.5), (k - 0.3) / 0.7, 18, 2,
                   fill=mix(st.BG, (0, 0, 0), 0.05), st=st)


def pad_top(d, c, r, k, st=S):
    st.circle(d, c, r, mix(st.BG, st.LINE, 0.12), st.LINE, 5, k)
    st.circle(d, c, r * 0.8, None, mix(st.BG, st.LINE, 0.35), 2, k)


def bolt(d, c, s, col, k, st=S):
    if k <= 0.01: return
    x, y = c
    pts = [(x + 0.15 * s, y - s), (x - 0.35 * s, y + 0.1 * s), (x + 0.05 * s, y + 0.1 * s), (x - 0.15 * s, y + s),
           (x + 0.35 * s, y - 0.1 * s), (x - 0.05 * s, y - 0.1 * s)]
    d.polygon(pts, fill=st.fade(mix(st.BG, col, 0.7), k))
    chalk(d, pts + [pts[0]], col, k, 4, st)


def battery(d, c, w, h, level, k, col=OK, st=S):
    if k <= 0.01: return
    x, y = c
    sketch_box(d, (x - w / 2, y - h / 2, x + w / 2, y + h / 2), st.LINE, k, 10, 4, fill=DARK, st=st)
    d.rectangle((x + w / 2, y - h / 6, x + w / 2 + 12, y + h / 6), fill=st.fade(st.LINE, k))
    fw = (w - 20) * clamp(level)
    if fw > 2: d.rectangle((x - w / 2 + 10, y - h / 2 + 10, x - w / 2 + 10 + fw, y + h / 2 - 10), fill=st.fade(mix(st.BG, col, 0.8), k))


def heat_wisps(d, x0, x1, y, t, k, col=HEAT, n=4, st=S, hgt=60):
    if k <= 0.01: return
    for i in range(n):
        x = x0 + (x1 - x0) * (i + 0.5) / n
        ph = t * 2.5 + i * 1.3
        pts = [(x + 10 * math.sin(ph + j * 0.9), y - j * hgt / 6) for j in range(7)]
        chalk(d, pts, col, k * (0.6 + 0.4 * math.sin(ph)), 4, st)


def graph_axes(d, x0, y0, w, h, k, xl, yl, st=S):
    chalk(d, [(x0, y0 - h), (x0, y0), (x0 + w, y0)], st.LINE, k, 4, st)
    write(d, (x0 + w / 2, y0 + 50), xl, 26, st.DIM, k, "Regular", "mm", st=st)
    write(d, (x0 - 20, y0 - h - 30), yl, 26, st.DIM, k, "Regular", "lm", st=st)


def coin(d, c, r, k, hot=0.0, st=S):
    col = mix(COPPER, HEAT, clamp(hot))
    st.circle(d, c, r, mix(st.BG, col, 0.6), col, 4, k)
    st.circle(d, c, r * 0.7, None, col, 2, k)


# ======================================================================= hook + cover
def s_hook(d, t, dur):
    S.chrome(d, "", "", "Put your phone on a pad and it charges, with no cable. Lift it a centimetre or two, and it stops. Why?", t, dur)
    k = A(t, dur, 0.02, 0.18)
    lift = 90 * A(t, dur, 0.55, 0.7)
    pad_side(d, 620, 640, 560, 60, k)
    phone_side(d, 390, 560 - lift, 460, 60, A(t, dur, 0.08, 0.22))
    on = A(t, dur, 0.2, 0.3) * (1 - A(t, dur, 0.55, 0.62))
    pulse = 0.5 + 0.5 * math.sin(t * 6)
    loops(d, 620, 630, 120, on, 0.4 + 0.6 * pulse, n=2, squash=0.5)
    bolt(d, (1300, 470), 90, OK, on)
    write(d, (1300, 610), "charging", 40, OK, on, "Bold", "mm")
    koff = A(t, dur, 0.62, 0.72)
    if koff > 0.01:
        cross(d, (1300, 470), 50, BAD, koff)
        write(d, (1300, 610), "stopped", 40, BAD, koff, "Bold", "mm")
        chalk_arrow(d, (920, 600), (920, 470), HI, koff, 4)
        write(d, (950, 520), "a centimetre or two", 30, HI, koff, "Bold", "lm")
    write(d, (W // 2, 300), "no plug, no cable...", 60, S.TXT, A(t, dur, 0.1, 0.25), "Bold", "mm")


def s_cover(d, t, dur):
    S.chrome(d, "", "Three myths to test", "Does it beam power through the air? Is it just as good as a cable? Does it ruin your battery?", t, dur)
    myths = ["it beams power through the air", "it's as good as a cable", "it ruins your battery"]
    for i, s_ in enumerate(myths):
        kk = A(t, dur, 0.06 + i * 0.18, 0.22 + i * 0.18)
        myth_card(d, (160, 260 + i * 165, 1160, 400 + i * 165), i + 1, s_, kk)
    kq = A(t, dur, 0.65, 0.8)
    sketch_box(d, (1260, 290, 1780, 760), HI, kq)
    write(d, (1520, 340), "behind it all:", 34, S.TXT, kq, "Bold", "mm")
    coil_top(d, (1400, 520), 80, 4, COPPER, A(t, dur, 0.7, 0.82), 4)
    coil_top(d, (1640, 520), 80, 4, COPPER, A(t, dur, 0.72, 0.84), 4)
    write(d, (1520, 680), "two coils", 44, HI, A(t, dur, 0.8, 0.9), "Bold", "mm")


# ======================================================================= step 1: the trick
def s_field(d, t, dur):
    S.chrome(d, "STEP 1 · THE TRICK", "A current makes a field", "A current through a coil makes a magnetic field: up through the middle, round the outside. Reverse it, the field flips.", t, dur)
    k = A(t, dur, 0.03, 0.2)
    coil_top(d, (420, 560), 230, 5, COPPER, k, 6)
    write(d, (420, 840), "a flat coil, from above", 28, S.DIM, k, "Regular", "mm")
    flip = A(t, dur, 0.6, 0.7)
    sgn = 1 - 2 * flip
    kc = A(t, dur, 0.15, 0.3)
    write(d, (1240, 280), "side view", 30, S.DIM, kc, "Bold", "mm")
    coil_side(d, 1240, 580, 260, kc, sign=sgn)
    loops(d, 1240, 580, 260, A(t, dur, 0.25, 0.45), sgn, n=3)
    lab = "current one way" if flip < 0.5 else "current reversed"
    write(d, (1240, 860), lab, 32, CUR, kc, "Bold", "mm")
    write(d, (1620, 330), "field up" if flip < 0.5 else "field down", 30, FLD, A(t, dur, 0.4, 0.5), "Bold", "mm")


def s_induce(d, t, dur):
    S.chrome(d, "STEP 1 · THE TRICK", "A changing field makes a voltage", "A second coil in the field gets a voltage only while the field is changing. That's Faraday's law of induction.", t, dur)
    k = A(t, dur, 0.03, 0.2)
    cx = 640
    st_ = A(t, dur, 0.1, 0.45)
    ch = A(t, dur, 0.5, 0.6)
    strength = 1.0 if ch < 0.01 else math.sin(t * 4)
    coil_side(d, cx, 720, 220, k, sign=strength)
    write(d, (cx, 790), "coil 1 (driven)", 28, CUR, k, "Bold", "mm")
    coil_side(d, cx, 560, 220, A(t, dur, 0.08, 0.25), sign=0)
    write(d, (cx, 500), "coil 2", 28, COPPER, A(t, dur, 0.08, 0.25), "Bold", "mm")
    loops(d, cx, 720, 220, st_, strength, n=3, squash=0.8)
    # meter on coil 2
    km = A(t, dur, 0.2, 0.35)
    sketch_box(d, (1180, 300, 1760, 820), S.LINE, km)
    write(d, (1470, 350), "voltage in coil 2", 32, S.TXT, km, "Bold", "mm")
    S.circle(d, (1470, 560), 140, DARK, S.LINE, 4, km)
    v = 0.0 if ch < 0.01 else math.cos(t * 4)
    ang = math.radians(-90 + 60 * v)
    chalk(d, [(1470, 600), (1470 + 120 * math.cos(ang), 600 + 120 * math.sin(ang))], OK, km, 5)
    write(d, (1470, 740), "steady field: zero" if ch < 0.01 else "changing field: a voltage!", 30,
          S.DIM if ch < 0.01 else OK, km, "Bold", "mm")
    write(d, (1470, 790), "Faraday, 1830s", 26, HI, A(t, dur, 0.7, 0.8), "Regular", "mm")


def s_ac(d, t, dur):
    S.chrome(d, "STEP 1 · THE TRICK", "So the pad drives AC", "Steady DC would do nothing. The pad flips its current back and forth, typically around 100,000 to 200,000 times a second.", t, dur)
    k = A(t, dur, 0.03, 0.2)
    x0, w = 200, 1000
    write(d, (x0, 300), "DC: steady", 32, S.DIM, k, "Bold", "lm")
    chalk(d, [(x0, 400), (x0 + w, 400)], S.DIM, k, 5)
    write(d, (x0 + w + 30, 400), "no change: nothing", 28, BAD, k, "Bold", "lm")
    ka = A(t, dur, 0.25, 0.45)
    write(d, (x0, 520), "AC: flipping", 32, CUR, ka, "Bold", "lm")
    wave(d, x0, 640, w, 70, 8, -t * 4, CUR, ka, 5)
    write(d, (x0 + w + 30, 640), "always changing:", 28, OK, ka, "Bold", "lm")
    write(d, (x0 + w + 30, 680), "power crosses the gap", 28, OK, ka, "Bold", "lm")
    kr = A(t, dur, 0.55, 0.7)
    sketch_box(d, (360, 760, 1560, 850), HI, kr)
    write(d, (960, 805), "typical pads: about 100 to 200 kHz", 38, HI, kr, "Bold", "mm")


def s_transformer(d, t, dur):
    S.chrome(d, "STEP 1 · THE TRICK", "A transformer, split in two", "A transformer is two coils sharing one field on an iron core. A wireless charger is a transformer cut in half.", t, dur)
    k = A(t, dur, 0.03, 0.25)
    # transformer: square core with two windings
    cx, cy = 480, 560
    sketch_box(d, (cx - 220, cy - 220, cx + 220, cy + 220), FERR, k, 20, 6, fill=mix(S.BG, FERR, 0.25))
    d.rectangle((cx - 120, cy - 120, cx + 120, cy + 120), fill=S.fade(S.BG, k))
    chalk(d, [(cx - 120, cy - 120), (cx + 120, cy - 120), (cx + 120, cy + 120), (cx - 120, cy + 120), (cx - 120, cy - 120)], FERR, k, 4)
    kw = A(t, dur, 0.15, 0.35)
    for side, col in ((-1, CUR), (1, COPPER)):
        x = cx + side * 170
        for j in range(6):
            yy = cy - 90 + j * 36
            chalk(d, [(x - 62, yy), (x + 62, yy + 14)], col, clamp(kw * 6 - j), 6)
    write(d, (cx, 830), "transformer: one shared core", 30, S.DIM, k, "Regular", "mm")
    # split version
    ks = A(t, dur, 0.45, 0.65)
    gx = 1360
    write(d, (gx, 280), "wireless charger", 34, HI, ks, "Bold", "mm")
    phone_side(d, gx - 260, 430, 520, 70, ks)
    coil_side(d, gx, 520, 200, ks, sign=0)
    sketch_box(d, (gx - 210, 540, gx + 210, 556), FERR, ks, 4, 2, fill=mix(S.BG, FERR, 0.4))
    sketch_box(d, (gx - 210, 640, gx + 210, 656), FERR, ks, 4, 2, fill=mix(S.BG, FERR, 0.4))
    coil_side(d, gx, 626, 200, ks, sign=math.sin(t * 4))
    pad_side(d, gx, 660, 600, 70, ks)
    write(d, (gx + 330, 575), "gap", 30, HI, A(t, dur, 0.6, 0.7), "Bold", "lm")
    chalk(d, [(gx + 310, 535), (gx + 310, 615)], HI, A(t, dur, 0.6, 0.7), 3)
    write(d, (gx - 340, 465), "phone", 28, S.DIM, ks, "Bold", "rm")
    write(d, (gx - 340, 695), "pad", 28, S.DIM, ks, "Bold", "rm")
    write(d, (gx, 800), "half in the pad, half in the phone", 30, S.TXT, A(t, dur, 0.7, 0.8), "Bold", "mm")


# ======================================================================= step 2: myth 1, through the air
def s_m1_claim(d, t, dur):
    S.chrome(d, "STEP 2 · MYTH 1", "Power through the air?", "Myth 1: wireless charging sends power through the air, like Wi-Fi sends data. So why not from across the room?", t, dur)
    k = A(t, dur, 0.05, 0.25)
    myth_card(d, (360, 280, 1560, 420), 1, "it beams power through the air", k)
    kr = A(t, dur, 0.35, 0.55)
    # a router-ish box with waves, and a phone far away
    sketch_box(d, (300, 620, 520, 740), S.LINE, kr, 14, 4, fill=DARK)
    for j in range(3):
        r = 60 + j * 50
        pts = [(410 + r * math.cos(a), 620 + r * math.sin(a)) for a in np.linspace(-2.4, -0.74, 12)]
        chalk(d, pts, FLD, kr, 3)
    chalk_arrow(d, (620, 680), (1240, 680), HI, A(t, dur, 0.5, 0.7), 4)
    write(d, (930, 640), "across the room?", 34, HI, A(t, dur, 0.55, 0.7), "Bold", "mm")
    phone_top(d, (1400, 690), 120, 220, A(t, dur, 0.6, 0.75))
    write(d, (1560, 690), "?", 90, HI, A(t, dur, 0.75, 0.85), "Bold", "mm")


def s_m1_falloff(d, t, dur):
    S.chrome(d, "STEP 2 · MYTH 1", "The field fades fast", f"Simple model, 4 cm coil: about {F5 * 100:.0f}% of the field at 5 mm, about a third at 2 cm, under 1% at 10 cm.", t, dur)
    k = A(t, dur, 0.03, 0.2)
    x0, y0, w, h = 260, 800, 1000, 500
    graph_axes(d, x0, y0, w, h, k, "distance above the coil (mm)", "field strength (relative)")
    for zz in (0, 25, 50, 75, 100):
        write(d, (x0 + w * zz / 100, y0 + 18), str(zz), 22, S.DIM, k, "Regular", "mm")
    write(d, (x0 - 14, y0 - h), "100%", 22, S.DIM, k, "Regular", "rm")
    kc = A(t, dur, 0.15, 0.55)
    pts = [(x0 + w * z / 100, y0 - h * axis_field(z)) for z in np.linspace(0, 100, 120)]
    chalk(d, pts, FLD, kc, 6)
    marks = [(5, F5, "5 mm"), (20, F20, "2 cm"), (100, F100, "10 cm")]
    for i, (z, f, lab) in enumerate(marks):
        kk = A(t, dur, 0.45 + i * 0.12, 0.55 + i * 0.12)
        px, py = x0 + w * z / 100, y0 - h * f
        S.circle(d, (px, py), 10, HI, None, 2, kk)
        txt = f"{lab}: {f * 100:.0f}%" if f >= 0.01 else f"{lab}: under 1%"
        write(d, (px + 24, py - 34 if i < 2 else py - 40), txt, 30, HI, kk, "Bold", "lm" if i < 2 else "rm")
    S.pill(d, (1580, 400), "simple model:", 24, S.DIM, A(t, dur, 0.7, 0.8))
    write(d, (1580, 455), "field on the axis", 24, S.DIM, A(t, dur, 0.72, 0.82), "Regular", "mm")
    write(d, (1580, 490), "of one 4 cm loop", 24, S.DIM, A(t, dur, 0.74, 0.84), "Regular", "mm")


def s_m1_ferrite(d, t, dur):
    S.chrome(d, "STEP 2 · MYTH 1", "Keeping the field close", "A ferrite sheet behind each coil steers the field to the other coil and shields what's behind. Gap: a few millimetres.", t, dur)
    k = A(t, dur, 0.03, 0.22)
    cx = 760
    phone_side(d, cx - 380, 300, 760, 90, k)
    write(d, (cx, 345), "battery + electronics", 28, S.DIM, k, "Regular", "mm")
    kf = A(t, dur, 0.2, 0.4)
    sketch_box(d, (cx - 300, 405, cx + 300, 425), FERR, kf, 4, 2, fill=mix(S.BG, FERR, 0.45))
    coil_side(d, cx, 445, 280, k, sign=0)
    write(d, (cx + 320, 415), "ferrite sheet", 28, FERR, kf, "Bold", "lm")
    coil_side(d, cx, 600, 280, k, sign=math.sin(t * 4))
    sketch_box(d, (cx - 300, 620, cx + 300, 640), FERR, kf, 4, 2, fill=mix(S.BG, FERR, 0.45))
    write(d, (cx + 320, 630), "ferrite sheet", 28, FERR, kf, "Bold", "lm")
    pad_side(d, cx, 655, 820, 80, k)
    kl = A(t, dur, 0.3, 0.5)
    pulse = 0.5 + 0.5 * math.sin(t * 4)
    for side in (-1, 1):
        for i in range(3):
            xa = cx + side * (70 + i * 60)
            pts = [(cx + side * 30, 600), (xa, 610), (xa, 520), (cx + side * 30, 445)]
            pts = [(cx + side * 40, 600)] + [(cx + side * (40 + (70 + i * 60) * math.sin(a)), 522 - 78 * math.cos(a)) for a in np.linspace(0, math.pi, 14)]
            chalk(d, pts, mix(S.BG, FLD, 0.4 + 0.6 * pulse), kl, 3)
    kg = A(t, dur, 0.55, 0.7)
    sketch_box(d, (1300, 470, 1800, 580), HI, kg)
    write(d, (1550, 525), "gap: a few mm", 38, HI, kg, "Bold", "mm")
    write(d, (1550, 640), "thin case: usually fine", 30, OK, A(t, dur, 0.65, 0.75), "Bold", "mm")
    write(d, (1550, 690), "thick case or metal: trouble", 30, BAD, A(t, dur, 0.72, 0.82), "Bold", "mm")
    S.pill(d, (1550, 790), "sketch, not to scale", 22, S.DIM, A(t, dur, 0.8, 0.9))


def s_m1_verdict(d, t, dur):
    S.chrome(d, "MYTH 1", "It beams power through the air?", "False. It's a near-field link: the coils must be almost touching. Longer-range ideas exist, but waste far more power.", t, dur)
    verdict(d, (W // 2, 330), "FALSE", BAD, A(t, dur, 0.04, 0.16), 100)
    k = A(t, dur, 0.25, 0.4)
    sketch_box(d, (200, 480, 900, 840), OK, k)
    write(d, (550, 530), "near field", 40, OK, k, "Bold", "mm")
    coil_side(d, 550, 660, 200, k, sign=0)
    coil_side(d, 550, 720, 200, k, sign=1)
    write(d, (550, 790), "coils almost touching", 30, S.TXT, A(t, dur, 0.35, 0.45), "Bold", "mm")
    k2 = A(t, dur, 0.5, 0.65)
    sketch_box(d, (1020, 480, 1720, 840), S.LINE, k2)
    write(d, (1370, 530), "across a room?", 36, S.TXT, k2, "Bold", "mm")
    write(d, (1370, 620), "the field spreads out,", 32, S.DIM, A(t, dur, 0.58, 0.68), "Regular", "mm")
    write(d, (1370, 670), "most of it never", 32, S.DIM, A(t, dur, 0.62, 0.72), "Regular", "mm")
    write(d, (1370, 720), "reaches the phone", 32, S.DIM, A(t, dur, 0.66, 0.76), "Regular", "mm")


# ======================================================================= step 3: inside the chain
CHAIN = [("adapter", "DC from the wall", S.LINE), ("inverter", "DC -> AC switches", CUR), ("pad coil", "+ capacitor", COPPER),
         ("phone coil", "+ capacitor", COPPER), ("rectifier", "AC -> DC", OK), ("charging chip", "-> battery", OK)]


def s_chain(d, t, dur):
    S.chrome(d, "STEP 3 · INSIDE THE CHAIN", "From the wall to the battery", "Adapter gives DC. An inverter chops it into AC for the coil. In the phone, a rectifier turns it back into DC for the battery.", t, dur)
    xs = [180 + i * 300 for i in range(6)]
    for i, (a, b, col) in enumerate(CHAIN):
        kk = A(t, dur, 0.04 + i * 0.1, 0.16 + i * 0.1)
        x = xs[i]
        y = 420
        sketch_box(d, (x - 130, y - 80, x + 130, y + 80), col, kk)
        write(d, (x, y - 18), a, 32, col if col != S.LINE else S.TXT, kk, "Bold", "mm")
        write(d, (x, y + 28), b, 24, S.DIM, (kk - 0.3) / 0.7, "Regular", "mm")
        if i < 5:
            if i == 2:
                write(d, (x + 150, y - 110), "gap", 26, HI, kk, "Bold", "mm")
                for j in range(3):
                    chalk(d, [(x + 135 + j * 12, y - 30), (x + 135 + j * 12, y + 30)], FLD, A(t, dur, 0.3, 0.4), 3)
            else:
                chalk_arrow(d, (x + 132, y), (x + 168, y), S.DIM, A(t, dur, 0.1 + i * 0.1, 0.18 + i * 0.1), 4)
    kp = A(t, dur, 0.3, 0.45)
    write(d, (xs[1], 620), "pad", 36, S.TXT, kp, "Bold", "mm")
    chalk(d, [(xs[0] - 130, 580), (xs[2] + 130, 580)], S.DIM, kp, 3)
    write(d, (xs[4], 620), "phone", 36, S.TXT, kp, "Bold", "mm")
    chalk(d, [(xs[3] - 130, 580), (xs[5] + 130, 580)], S.DIM, kp, 3)
    kw = A(t, dur, 0.55, 0.75)
    chalk(d, [(180, 760), (480, 760)], S.LINE, kw, 5)
    write(d, (330, 720), "DC", 28, S.DIM, kw, "Bold", "mm")
    wave(d, 600, 760, 700, 40, 6, -t * 5, CUR, kw, 4)
    write(d, (950, 700), "AC, across the gap", 28, CUR, kw, "Bold", "mm")
    chalk(d, [(1440, 760), (1740, 760)], OK, kw, 5)
    write(d, (1590, 720), "DC again", 28, OK, kw, "Bold", "mm")


def s_resonance(d, t, dur):
    S.chrome(d, "STEP 3 · INSIDE THE CHAIN", "Coils tuned like a swing", "Each coil is paired with a capacitor so it resonates at the operating frequency. Pushes in time build a big swing.", t, dur)
    k = A(t, dur, 0.03, 0.2)
    # swing
    px, py, L = 480, 300, 380
    chalk(d, [(px - 200, py), (px + 200, py)], S.LINE, k, 8)
    amp = 0.15 + 0.35 * A(t, dur, 0.15, 0.6)
    ang = amp * math.sin(t * 2.4)
    bx, by = px + L * math.sin(ang), py + L * math.cos(ang)
    chalk(d, [(px - 40, py), (bx - 40, by)], S.LINE, k, 4)
    chalk(d, [(px + 40, py), (bx + 40, by)], S.LINE, k, 4)
    chalk(d, [(bx - 70, by), (bx + 70, by)], COPPER, k, 10)
    if math.sin(t * 2.4) > 0.9:
        chalk_arrow(d, (bx - 190, by - 10), (bx - 90, by - 10), HI, k, 5)
    write(d, (px, 790), "small pushes, in time", 32, HI, A(t, dur, 0.2, 0.35), "Bold", "mm")
    write(d, (px, 835), "= a big swing", 32, HI, A(t, dur, 0.25, 0.4), "Bold", "mm")
    # LC circuit
    kc = A(t, dur, 0.4, 0.6)
    cx, cy = 1350, 540
    sketch_box(d, (1000, 300, 1760, 760), S.LINE, kc)
    for j in range(5):
        S.circle(d, (cx - 160 + j * 40, cy - 80), 22, None, COPPER, 4, kc)
    write(d, (cx - 80, cy - 150), "coil", 30, COPPER, kc, "Bold", "mm")
    chalk(d, [(cx + 120, cy - 80), (cx + 200, cy - 80), (cx + 200, cy - 20)], S.LINE, kc, 4)
    chalk(d, [(cx + 160, cy - 20), (cx + 240, cy - 20)], HI, kc, 6)
    chalk(d, [(cx + 160, cy + 5), (cx + 240, cy + 5)], HI, kc, 6)
    write(d, (cx + 270, cy - 8), "capacitor", 28, HI, kc, "Bold", "lm")
    chalk(d, [(cx + 200, cy + 5), (cx + 200, cy + 80), (cx - 220, cy + 80), (cx - 220, cy - 80), (cx - 180, cy - 80)], S.LINE, kc, 4)
    write(d, (1380, 690), "tuned to the pad's frequency", 30, S.TXT, A(t, dur, 0.6, 0.75), "Bold", "mm")
    write(d, (1380, 850), "both sides tuned: more power gets across", 30, OK, A(t, dur, 0.75, 0.88), "Bold", "mm")


def s_ping(d, t, dur):
    S.chrome(d, "STEP 3 · INSIDE THE CHAIN", "Is anyone there?", "The pad sends a short ping every so often and listens. A phone answers and identifies itself. Only then does power flow.", t, dur)
    k = A(t, dur, 0.03, 0.2)
    pad_top(d, (520, 580), 230, k)
    coil_top(d, (520, 580), 160, 5, COPPER, k, 4)
    ph = (t / dur * 6) % 1
    if A(t, dur, 0.1, 0.12) >= 1 and t / dur < 0.45 and ph < 0.4:
        for j in range(2):
            S.circle(d, (520, 580), 180 + ph * 200 + j * 40, None, FLD, 3, 1 - ph / 0.4)
    write(d, (520, 870), "ping... ping...", 32, FLD, A(t, dur, 0.1, 0.25), "Bold", "mm")
    kp = A(t, dur, 0.45, 0.6)
    if kp > 0.01:
        phone_top(d, (520, 580 - 200 * (1 - ease(kp))), 230, 420, kp)
    kr = A(t, dur, 0.55, 0.7)
    sketch_box(d, (950, 330, 1780, 470), OK, kr)
    write(d, (1365, 400), "phone: \"I'm a phone, here I am\"", 34, OK, kr, "Bold", "mm")
    ks = A(t, dur, 0.68, 0.8)
    sketch_box(d, (950, 520, 1780, 660), HI, ks)
    write(d, (1365, 590), "pad: start sending power", 34, HI, ks, "Bold", "mm")
    write(d, (1365, 740), "lift the phone off: the pad goes quiet", 30, S.DIM, A(t, dur, 0.8, 0.9), "Regular", "mm")


def s_talk(d, t, dur):
    S.chrome(d, "STEP 3 · INSIDE THE CHAIN", "The phone talks back", "The phone switches a small load on and off. The pad feels the tiny changes in its own coil and reads them as messages.", t, dur)
    k = A(t, dur, 0.03, 0.2)
    msgs = ["more power", "less power", "I'm full"]
    for i, m in enumerate(msgs):
        kk = A(t, dur, 0.08 + i * 0.08, 0.16 + i * 0.08)
        S.pill(d, (300 + i * 330, 300), m, 30, OK, kk)
    x0, w = 200, 1100
    kw = A(t, dur, 0.25, 0.5)
    write(d, (x0, 410), "phone's load:", 28, S.DIM, kw, "Bold", "lm")
    bits = [0, 1, 0, 1, 1, 0, 0, 1, 0, 1]
    n = 400
    pts = []
    for i in range(n + 1):
        u = i / n
        b = bits[min(len(bits) - 1, int(u * len(bits)))]
        pts.append((x0 + w * u, 500 - 50 * b))
    chalk(d, pts, OK, kw, 4)
    kc = A(t, dur, 0.45, 0.7)
    write(d, (x0, 600), "current in the pad's coil:", 28, S.DIM, kc, "Bold", "lm")
    pts = []
    for i in range(n + 1):
        u = i / n
        b = bits[min(len(bits) - 1, int(u * len(bits)))]
        env = 50 + 28 * b
        pts.append((x0 + w * u, 750 - env * math.sin(2 * math.pi * 40 * u)))
    chalk(d, pts, CUR, kc, 3)
    write(d, (x0 + w + 40, 700), "tiny bumps", 30, HI, A(t, dur, 0.65, 0.75), "Bold", "lm")
    write(d, (x0 + w + 40, 745), "= data", 30, HI, A(t, dur, 0.68, 0.78), "Bold", "lm")
    S.pill(d, (1600, 430), "sketch, bumps exaggerated", 22, S.DIM, A(t, dur, 0.8, 0.9))


# ======================================================================= step 4: myth 2, as good as a cable
def s_m2_claim(d, t, dur):
    S.chrome(d, "STEP 4 · MYTH 2", "Just like a cable?", "Myth 2: wireless charging is just like a cable, only tidier. Same power, same efficiency. Let's test it.", t, dur)
    k = A(t, dur, 0.05, 0.25)
    myth_card(d, (360, 280, 1560, 420), 2, "it's as good as a cable", k)
    kc = A(t, dur, 0.35, 0.55)
    phone_top(d, (650, 650), 140, 250, kc)
    chalk(d, [(650, 775), (650, 820), (420, 840), (300, 840)], S.LINE, kc, 7)
    write(d, (650, 880), "cable", 30, S.DIM, kc, "Bold", "mm")
    write(d, (960, 650), "=", 90, HI, A(t, dur, 0.5, 0.6), "Bold", "mm")
    write(d, (960, 740), "?", 60, HI, A(t, dur, 0.55, 0.65), "Bold", "mm")
    kp = A(t, dur, 0.55, 0.75)
    pad_top(d, (1270, 700), 140, kp)
    phone_top(d, (1270, 650), 140, 250, kp)
    write(d, (1270, 880), "pad", 30, S.DIM, kp, "Bold", "mm")


def s_m2_align(d, t, dur):
    S.chrome(d, "STEP 4 · MYTH 2", "Where you put it matters", f"Simple model, two 4 cm coils 5 mm apart: a 1 cm offset cuts the coupling to about {C10 * 100:.0f}%, 2 cm to about {C20 * 100:.0f}%.", t, dur)
    k = A(t, dur, 0.03, 0.2)
    # top view: two coils sliding apart
    off = 120 * A(t, dur, 0.15, 0.45)
    coil_top(d, (440, 560), 170, 4, COPPER, k, 4)
    S.circle(d, (440 + off, 560), 170, None, OK, 5, k)
    write(d, (440, 330), "pad coil + phone coil", 30, S.DIM, k, "Bold", "mm")
    write(d, (440, 810), "slide sideways", 30, HI, A(t, dur, 0.15, 0.3), "Bold", "mm")
    chalk_arrow(d, (360, 770), (560, 770), HI, A(t, dur, 0.15, 0.3), 4)
    x0, y0, w, h = 900, 740, 760, 420
    kg = A(t, dur, 0.3, 0.45)
    graph_axes(d, x0, y0, w, h, kg, "sideways offset (mm)", "coupling (relative)")
    for o in (0, 10, 20, 30):
        write(d, (x0 + w * o / 30, y0 + 18), str(o), 22, S.DIM, kg, "Regular", "mm")
    pts = [(x0 + w * o / 30, y0 - h * c) for o, c in zip(OFFS, COUP)]
    chalk(d, pts, OK, A(t, dur, 0.4, 0.65), 6)
    for i, (o, c) in enumerate(((10, C10), (20, C20))):
        kk = A(t, dur, 0.6 + i * 0.1, 0.7 + i * 0.1)
        px, py = x0 + w * o / 30, y0 - h * c
        S.circle(d, (px, py), 10, HI, None, 2, kk)
        write(d, (px + 22, py - 30), f"{o // 10} cm: ~{c * 100:.0f}%", 30, HI, kk, "Bold", "lm")
    S.pill(d, (1280, 290), "simple model: two single loops", 22, S.DIM, A(t, dur, 0.75, 0.85))
    write(d, (1280, 870), "some phones and pads use ring magnets to snap into line", 28, S.TXT, A(t, dur, 0.82, 0.92), "Bold", "mm")


def s_m2_loss(d, t, dur):
    S.chrome(d, "STEP 4 · MYTH 2", "Where the energy goes", "Coils, nearby metal, ferrite and electronics all waste a little. Example: 10 W sent, about 7 W reaches the battery.", t, dur)
    items = [("coil copper", "current heats both coils"), ("nearby metal", "stray eddy currents"),
             ("ferrite", "a little loss each cycle"), ("electronics", "inverter, rectifier, chip")]
    for i, (a, b) in enumerate(items):
        kk = A(t, dur, 0.04 + i * 0.1, 0.16 + i * 0.1)
        y = 280 + i * 140
        sketch_box(d, (140, y, 780, y + 115), HEAT, kk)
        write(d, (180, y + 40), a, 32, HEAT, kk, "Bold", "lm")
        write(d, (180, y + 82), b, 26, S.DIM, (kk - 0.3) / 0.7, "Regular", "lm")
        heat_wisps(d, 620, 760, y + 95, t + i, (kk - 0.4) / 0.6, n=2, hgt=50)
    # example budget bars
    kb = A(t, dur, 0.45, 0.6)
    x0, wmax = 960, 760
    write(d, (x0, 290), "example budget, 10 W sent", 30, HI, kb, "Bold", "lm")
    for row, (lab, got, y) in enumerate((("wireless pad", P_BATT_W, 400), ("cable", P_BATT_C, 600))):
        kk = A(t, dur, 0.5 + row * 0.15, 0.65 + row * 0.15)
        write(d, (x0, y - 40), lab, 30, S.TXT, kk, "Bold", "lm")
        gw = wmax * got / P_IN * kk
        lw = wmax * (P_IN - got) / P_IN * kk
        if kk > 0.01:
            d.rectangle((x0, y, x0 + gw, y + 60), fill=S.fade(mix(S.BG, OK, 0.75), kk))
            d.rectangle((x0 + gw, y, x0 + gw + lw, y + 60), fill=S.fade(mix(S.BG, HEAT, 0.75), kk))
        write(d, (x0 + 20, y + 30), f"{got:.0f} W to battery", 28, S.BG, kk, "Bold", "lm")
        write(d, (x0 + wmax + 10, y + 110), f"{P_IN - got:.0f} W heat", 28, HEAT, kk, "Bold", "rm")
    S.pill(d, (1340, 830), "example values; real chargers vary", 22, S.DIM, A(t, dur, 0.8, 0.9))


def s_m2_verdict(d, t, dur):
    S.chrome(d, "MYTH 2", "Just as good as a cable?", "False. It's convenient, but usually wastes more energy, depends on alignment, and is often slower: typically 5 to 15 W.", t, dur)
    verdict(d, (W // 2, 330), "FALSE", BAD, A(t, dur, 0.04, 0.16), 100)
    rows = [("more energy lost as heat", HEAT), ("works best when lined up", HI), ("phones: typically about 5 to 15 W", S.TXT)]
    for i, (s_, col) in enumerate(rows):
        kk = A(t, dur, 0.25 + i * 0.15, 0.4 + i * 0.15)
        sketch_box(d, (420, 470 + i * 125, 1500, 570 + i * 125), col, kk)
        write(d, (960, 520 + i * 125), s_, 38, col, kk, "Bold", "mm")
    write(d, (960, 870), "some go higher", 26, S.DIM, A(t, dur, 0.75, 0.85), "Regular", "mm")


# ======================================================================= step 5: safety
def s_fod(d, t, dur):
    S.chrome(d, "STEP 5 · SAFETY", "A coin on the pad", "A stray coin or key in the field gets swirling eddy currents, which heat it, just like a pan on an induction hob.", t, dur)
    k = A(t, dur, 0.03, 0.2)
    pad_top(d, (520, 580), 250, k)
    coil_top(d, (520, 580), 180, 5, COPPER, k, 4)
    kc = A(t, dur, 0.2, 0.35)
    hot = A(t, dur, 0.4, 0.8)
    coin(d, (560, 560), 70, kc, hot)
    ke = A(t, dur, 0.35, 0.5)
    rot = t * 3
    for j in range(2):
        r = 30 + j * 18
        pts = [(560 + r * math.cos(a + rot), 560 + r * math.sin(a + rot)) for a in np.linspace(0, 1.6 * math.pi, 16)]
        chalk(d, pts, HI, ke, 3)
    heat_wisps(d, 500, 620, 470, t, hot, n=3, hgt=80)
    write(d, (520, 870), "the coin heats up", 32, HEAT, A(t, dur, 0.55, 0.7), "Bold", "mm")
    kr = A(t, dur, 0.5, 0.65)
    sketch_box(d, (1050, 330, 1780, 760), S.LINE, kr)
    write(d, (1415, 390), "same idea as", 34, S.TXT, kr, "Bold", "mm")
    write(d, (1415, 440), "an induction hob", 34, S.TXT, kr, "Bold", "mm")
    chalk(d, [(1250, 600), (1580, 600)], S.LINE, kr, 6)
    chalk(d, [(1240, 540), (1590, 540), (1570, 600), (1260, 600), (1240, 540)], S.LINE, kr, 5)
    heat_wisps(d, 1300, 1530, 520, t, kr, n=4, hgt=60)
    write(d, (1415, 690), "metal in a changing field heats", 28, S.DIM, A(t, dur, 0.7, 0.8), "Regular", "mm")


def s_fod_check(d, t, dur):
    S.chrome(d, "STEP 5 · SAFETY", "Checking the power books", "The phone reports what it receives. The pad knows what it sends. If too much goes missing, the pad cuts the power.", t, dur)
    k = A(t, dur, 0.03, 0.2)
    sketch_box(d, (160, 280, 860, 560), CUR, k)
    write(d, (510, 330), "pad: I'm sending", 34, CUR, k, "Bold", "mm")
    write(d, (510, 440), "8.0 W", 80, CUR, A(t, dur, 0.1, 0.2), "Bold", "mm", mono=True)
    k2 = A(t, dur, 0.2, 0.35)
    sketch_box(d, (1060, 280, 1760, 560), OK, k2)
    write(d, (1410, 330), "phone: I'm getting", 34, OK, k2, "Bold", "mm")
    coin_in = A(t, dur, 0.5, 0.55) >= 1
    write(d, (1410, 440), "5.0 W" if coin_in else "7.6 W", 80, BAD if coin_in else OK, k2, "Bold", "mm", mono=True)
    kd = A(t, dur, 0.35, 0.5)
    write(d, (W // 2, 620), "missing: 3.0 W  -> too much!" if coin_in else "missing: 0.4 W  -> normal losses", 40,
          BAD if coin_in else S.TXT, kd, "Bold", "mm")
    if coin_in:
        coin(d, (W // 2, 720), 40, 1.0, A(t, dur, 0.55, 0.7))
        ks = A(t, dur, 0.65, 0.78)
        sketch_box(d, (640, 790, 1280, 860), BAD, ks)
        write(d, (960, 825), "pad stops the power", 36, BAD, ks, "Bold", "mm")
    S.pill(d, (1560, 680), "example numbers", 22, S.DIM, A(t, dur, 0.8, 0.9))
    write(d, (400, 700), "pads can also test", 26, S.DIM, A(t, dur, 0.82, 0.9), "Regular", "mm")
    write(d, (400, 735), "their coil before starting", 26, S.DIM, A(t, dur, 0.84, 0.92), "Regular", "mm")


# ======================================================================= step 6: myth 3, the battery
def s_m3_claim(d, t, dur):
    S.chrome(d, "STEP 6 · MYTH 3", "Does it ruin your battery?", "Myth 3: wireless charging ruins your battery. But the battery gets the same steady DC from a charging chip either way.", t, dur)
    k = A(t, dur, 0.05, 0.25)
    myth_card(d, (360, 260, 1560, 400), 3, "it ruins your battery", k)
    kb = A(t, dur, 0.35, 0.55)
    for i, (lab, x) in enumerate((("from a cable", 560), ("from a pad", 1360))):
        kk = A(t, dur, 0.35 + i * 0.1, 0.5 + i * 0.1)
        write(d, (x, 480), lab, 32, S.DIM, kk, "Bold", "mm")
        sketch_box(d, (x - 170, 520, x + 170, 610), OK, kk)
        write(d, (x, 565), "charging chip", 30, OK, kk, "Bold", "mm")
        chalk_arrow(d, (x, 615), (x, 680), OK, kk, 4)
        battery(d, (x - 6, 750), 220, 100, 0.3 + 0.4 * A(t, dur, 0.55, 0.9), kk)
    write(d, (960, 640), "same DC", 36, HI, A(t, dur, 0.6, 0.72), "Bold", "mm")


def s_m3_heat(d, t, dur):
    S.chrome(d, "STEP 6 · MYTH 3", "It's the heat", "Lithium-ion batteries age faster when kept hot, especially full. Wireless losses sit right next to the battery.", t, dur)
    k = A(t, dur, 0.03, 0.2)
    cx = 600
    phone_side(d, cx - 360, 420, 720, 110, k)
    battery(d, (cx - 6, 475), 400, 70, 0.8, k)
    coil_side(d, cx, 560, 260, k, sign=0)
    pad_side(d, cx, 600, 780, 80, k)
    hot = A(t, dur, 0.2, 0.5)
    heat_wisps(d, cx - 300, cx + 300, 410, t, hot, n=6, hgt=90)
    write(d, (cx, 760), "the losses are right here", 32, HEAT, A(t, dur, 0.35, 0.5), "Bold", "mm")
    kr = A(t, dur, 0.5, 0.65)
    sketch_box(d, (1150, 290, 1780, 820), S.LINE, kr)
    rows = [("hot + full", "ages a battery faster", HEAT), ("so phones watch", "their temperature", S.TXT),
            ("too warm?", "charging slows down", HI), ("harder if covered", "thick case, pillow", S.DIM)]
    for i, (a, b, col) in enumerate(rows):
        kk = A(t, dur, 0.55 + i * 0.08, 0.65 + i * 0.08)
        write(d, (1190, 350 + i * 120), a, 32, col, kk, "Bold", "lm")
        write(d, (1190, 392 + i * 120), b, 28, S.DIM, kk, "Regular", "lm")


def s_m3_verdict(d, t, dur):
    S.chrome(d, "MYTH 3", "It ruins your battery?", "Mostly false: heat is the enemy, not the wireless. Line it up, take off thick cases, and don't cover the phone.", t, dur)
    verdict(d, (W // 2, 330), "MOSTLY FALSE", BAD, A(t, dur, 0.04, 0.16), 90)
    tips = [("line it up", HI), ("thick case off", OK), ("don't cover it", FLD)]
    for i, (s_, col) in enumerate(tips):
        kk = A(t, dur, 0.3 + i * 0.15, 0.45 + i * 0.15)
        x = 200 + i * 540
        sketch_box(d, (x, 520, x + 480, 720), col, kk)
        tick(d, (x + 70, 620), 22, col, kk)
        write(d, (x + 120, 620), s_, 40, col, kk, "Bold", "lm")
    write(d, (W // 2, 800), "and let the phone's temperature control do its job", 30, S.DIM, A(t, dur, 0.78, 0.88), "Regular", "mm")


# ======================================================================= scorecard, recap, end
def s_score(d, t, dur):
    S.chrome(d, "", "Scorecard", "Beams power through the air? False. As good as a cable? False. Ruins your battery? Mostly false: watch the heat.", t, dur)
    rows = [("it beams power through the air", "FALSE"), ("it's as good as a cable", "FALSE"), ("it ruins your battery", "MOSTLY FALSE")]
    for i, (s_, v_) in enumerate(rows):
        kk = A(t, dur, 0.06 + i * 0.25, 0.2 + i * 0.25)
        y = 330 + i * 160
        sketch_box(d, (160, y - 60, 1760, y + 60), S.LINE, kk)
        write(d, (200, y), f"MYTH {i + 1}", 30, HI, kk, "Bold", "lm")
        write(d, (380, y), s_, 40, S.TXT, (kk - 0.2) / 0.8, "Bold", "lm")
        verdict(d, (1500, y), v_, BAD, A(t, dur, 0.16 + i * 0.25, 0.26 + i * 0.25), 40)


def s_recap(d, t, dur):
    S.chrome(d, "RECAP", "How wireless charging works", "AC in one coil, a changing field, a voltage in the other. Close, lined up, tuned, talking, and watching for metal and heat.", t, dur)
    rows = [("1", "AC in the pad's coil"), ("2", "changing field: voltage in the phone"),
            ("3", "only works a few mm apart"), ("4", "tuned coils, a ping, and messages back"),
            ("5", "alignment and losses matter"), ("6", "checks for metal; heat is the enemy")]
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
    write(d, (W // 2, 370), "How does an automatic door", 76, S.TXT, A(t, dur, 0.08, 0.3), "Bold", "mm")
    write(d, (W // 2, 465), "know you're coming?", 76, S.TXT, A(t, dur, 0.18, 0.4), "Bold", "mm")
    ke = A(t, dur, 0.4, 0.55)
    # generic sliding doors with a sensor above
    sketch_box(d, (W / 2 - 260, 580, W / 2 + 260, 860), S.LINE, ke, 8, 5, fill=DARK)
    op = 60 * (0.5 + 0.5 * math.sin(t * 2))
    chalk(d, [(W / 2 - op, 590), (W / 2 - op, 850)], S.LINE, ke, 5)
    chalk(d, [(W / 2 + op, 590), (W / 2 + op, 850)], S.LINE, ke, 5)
    sketch_box(d, (W / 2 - 50, 550, W / 2 + 50, 575), HI, ke, 6, 3)
    for j in range(3):
        pts = [(W / 2 + (40 + j * 35) * math.cos(a), 575 + (40 + j * 35) * math.sin(a)) for a in np.linspace(0.5, 2.64, 10)]
        chalk(d, pts, FLD, ke, 3)
    write(d, (W // 2, 935), "Subscribe so you don't miss it", 40, S.DIM, A(t, dur, 0.6, 0.75), "Regular", "mm")


# ======================================================================= scenes + narration
SCENES = [
    ("01_hook", s_hook, 12), ("02_cover", s_cover, 12),
    ("03_field", s_field, 14), ("04_induce", s_induce, 16), ("05_ac", s_ac, 15), ("06_transformer", s_transformer, 15),
    ("07_m1_claim", s_m1_claim, 12), ("08_m1_falloff", s_m1_falloff, 16), ("09_m1_ferrite", s_m1_ferrite, 16), ("10_m1_verdict", s_m1_verdict, 14),
    ("11_chain", s_chain, 16), ("12_resonance", s_resonance, 16), ("13_ping", s_ping, 14), ("14_talk", s_talk, 15),
    ("15_m2_claim", s_m2_claim, 11), ("16_m2_align", s_m2_align, 17), ("17_m2_loss", s_m2_loss, 17), ("18_m2_verdict", s_m2_verdict, 14),
    ("19_fod", s_fod, 14), ("20_fod_check", s_fod_check, 15),
    ("21_m3_claim", s_m3_claim, 14), ("22_m3_heat", s_m3_heat, 16), ("23_m3_verdict", s_m3_verdict, 14),
    ("24_score", s_score, 12), ("25_recap", s_recap, 15), ("26_end", s_end, 8),
]

NARRATION = {
 "01_hook": "Put your phone down on a charging pad, and it starts charging. No plug, no cable. It feels as if power is flying through the air. But lift the phone just a centimetre or two, and it stops. So what's really going on in that tiny gap?",
 "02_cover": "We'll test three myths. One: wireless charging beams power through the air, like Wi-Fi. Two: it's just as good as a cable, only tidier. Three: wireless charging ruins your battery. And along the way, we'll meet the idea behind it all: two coils of wire, and a magnetic field that never sits still.",
 "03_field": "Right. Start with one flat coil of copper wire. Push a current through it, and it makes a magnetic field, looping up through the middle and back round the outside. Reverse the current, and the field flips over too. That's an electromagnet.",
 "04_induce": "Now put a second coil just above it, so the field passes through it too. Here's the clever bit. A steady field does nothing to the second coil. But a changing field pushes a voltage around it. That's Faraday's law of induction, discovered in the eighteen-thirties. So the field has to keep changing.",
 "05_ac": "That's why a charging pad can't just feed its coil with steady D C. Instead, it flips the current back and forth, typically somewhere around a hundred thousand to two hundred thousand times a second. Every flip reverses the field, and the phone's coil gets a fresh push. Power crosses the gap, with no wire at all.",
 "06_transformer": "If that sounds familiar, it should. It's exactly how a transformer works: two coils sharing one magnetic field. A normal transformer wraps both coils round one iron core. A wireless charger is a transformer cut in half, with one half in the pad, the other half in the phone, and a small gap in between.",
 "07_m1_claim": "Myth one. Wireless charging sends power through the air, the way Wi-Fi sends data. So surely, one day soon, your phone will charge from across the room. But watch what happens to the field as the coils move apart.",
 "08_m1_falloff": "The field from a flat coil spreads out and weakens very quickly with distance. In a simple model of a coil four centimetres across, the field along its axis is still over ninety percent at five millimetres. At two centimetres, it's about a third. At ten centimetres, it's under one percent.",
 "09_m1_ferrite": "So chargers are built to keep the field tight. Behind each coil sits a thin sheet of ferrite, a magnetic ceramic. It gives the field an easy path, steers it towards the other coil, and shields the battery and electronics behind it. Even so, the gap is only a few millimetres: enough for a thin case, but not a thick one, and metal gets in the way.",
 "10_m1_verdict": "So, myth one: false. A phone charging pad doesn't beam power across the room. It's a near-field link: the two coils need to be almost touching. Longer-range wireless power ideas do exist, but over a distance the field spreads out, and most of the energy never reaches the phone.",
 "11_chain": "Step three: let's follow the power. From the wall, an adapter gives the pad steady D C. Inside the pad, an inverter, a set of fast transistor switches, chops it into A C for the coil. In the phone, a rectifier turns the coil's A C back into D C, and a charging chip feeds it carefully into the battery.",
 "12_resonance": "Each coil is also paired with a capacitor, so together they resonate at the operating frequency, a bit like a swing. Push a swing in time with its natural rhythm, and small pushes build a big swing. Tuning both sides to the pad's frequency lets more current flow for the same drive, so more power gets across.",
 "13_ping": "A pad doesn't blast out power all the time. Every so often, it sends a short ping, and listens. If a phone is there, it answers, and identifies itself. Only then does the pad start sending real power. Lift the phone away, and the pad notices, and goes quiet again.",
 "14_talk": "And the phone keeps talking. It sends little messages: more power please, less power, I'm full. How, with no data wire? It switches a small load on and off, which tugs on the field. The pad feels those tiny changes in its own coil, and reads them as data. The power link doubles as a data link.",
 "15_m2_claim": "Myth two. Wireless charging is just like using a cable, only tidier. Same power, same efficiency. Let's test it, starting with where you put the phone.",
 "16_m2_align": "Slide the phone sideways, and less of the pad's field passes through the phone's coil. In a simple model of two coils, four centimetres across and five millimetres apart, an offset of one centimetre cuts the coupling to about two thirds. Two centimetres, to under a third. That's why some phones and pads use a ring of magnets to snap the coils into line.",
 "17_m2_loss": "And there are extra losses along the way. Current heats the copper in both coils. The field can warm any nearby metal, and the ferrite loses a little on every cycle. The inverter, rectifier and charging chip waste some too. As an example, out of ten watts sent, perhaps seven reach the battery, and three become heat. A cable charger, in the same example, might lose about one.",
 "18_m2_verdict": "So, myth two: false. Wireless charging is convenient, but it usually wastes more energy than a cable, and how well it works depends on lining it up. It's often a bit slower too: for phones, typically somewhere around five to fifteen watts, although some go higher.",
 "19_fod": "Step five: safety. Drop a coin or a key onto the pad, and the changing field drives swirling eddy currents inside the metal, which heat it up. It's the same idea an induction hob uses to heat a pan. So a pad has to notice stray metal, before it gets hot.",
 "20_fod_check": "One way is to check the power books. The phone keeps reporting how much power it's receiving. The pad knows how much it's sending. A little always goes missing as normal losses. But if too much goes missing, something else must be soaking it up, so the pad cuts the power. Pads can also test their coil before charging starts.",
 "21_m3_claim": "Myth three. Wireless charging ruins your battery. You'll hear this one a lot. But the battery doesn't know how the power arrived. Either way, it gets the same steady D C, from the same kind of charging chip. So where does the worry come from?",
 "22_m3_heat": "From heat. Lithium-ion batteries age faster when they're kept hot, especially when they're full. And wireless charging puts its losses right next to the battery. So phones watch their temperature, and slow charging down when they get too warm. A thick case, or a pillow on top, makes that harder.",
 "23_m3_verdict": "So, myth three: mostly false. Wireless charging doesn't harm a battery by itself. Heat does. So line the phone up properly, take off a thick case, don't cover it up, and let the phone's own temperature control do its job.",
 "24_score": "Scorecard. Wireless charging beams power through the air? False: the coils need to be almost touching. It's as good as a cable? False: it loses more as heat, and alignment matters. It ruins your battery? Mostly false: watch the heat.",
 "25_recap": "Right, let's recap. The pad drives A C through a coil, making a changing magnetic field. That field pushes a voltage around a coil in the phone. It only works over a few millimetres, with tuned coils, a ping to start, and messages back. Alignment and losses matter. And the pad watches for stray metal, while the phone watches the heat.",
 "26_end": "Next episode: how does an automatic door know you're coming? Thanks for watching, and subscribe, so you don't miss it.",
}
OUTPUT = "wireless_charging_ep59_narrated.mp4"


def render(name, fn, dur): S.render_to("ep59", name, fn, dur)


if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(S.preview("ep59", SCENES))
