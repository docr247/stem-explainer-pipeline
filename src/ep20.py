"""Tech 101, episode 20: How do noise-cancelling headphones actually erase sound?  (chalk style, deep-dive format)

Sound as pressure waves, blocking (passive) vs cancelling (active), anti-noise and superposition,
the microphones (feedforward, feedback, hybrid), the race against time (why lows cancel best),
and tricks and limits (transparency, wind, the 'pressure' feeling, decibels).
Numbers are typical or worked examples, labelled as such on screen.
"""
import math, sys
import style
from style import clamp, ease, prog, grow, mix
from ep4 import A, lerp, write, sketch_box, node, trace, cross, tick

S = style.get("chalk")
W, H, FPS = S.W, S.H, S.FPS
VOICE, SPEED, LANG = S.VOICE, S.SPEED, S.LANG

NOISE = S.BAD          # the unwanted sound: chalk pink
ANTI = S.ACCENT        # anti-noise: chalk blue
SUM = S.GOOD           # what reaches the ear: green
MUS = S.EXTRA          # your music: violet
HI = S.HILITE


# ======================================================================= helpers
def chalk(d, pts, col=None, k=1.0, width=5, st=S):
    if k <= 0.01: return
    st.line(d, grow([tuple(p) for p in pts], clamp(k)), col, width)


def chalk_arrow(d, a, b, col=None, k=1.0, width=5, st=S):
    if k <= 0.03: return
    st.arrow(d, a, lerp(a, b, clamp(k)), col, width)


def wave(d, x0, ym, w, amp, cycles, phase, col, k=1.0, width=5, st=S, f=None):
    """A sine wave from x0 to x0+w around ym. phase in radians; k reveals it left to right."""
    if k <= 0.01: return
    n = max(24, int(w / 8))
    pts = []
    for i in range(n + 1):
        u = i / n
        y = f(u) if f else math.sin(2 * math.pi * cycles * u + phase)
        pts.append((x0 + w * u, ym - amp * y))
    chalk(d, pts, col, k, width, st)


def baseline(d, x0, ym, w, k, st=S):
    for i in range(0, int(w), 40):
        chalk(d, [(x0 + i, ym), (x0 + i + 18, ym)], mix(st.BG, st.DIM, 0.6), k, 2, st)


def mic(d, c, k, col=None, st=S, s=1.0):
    """A small microphone capsule: rounded head with a grille and a short stem."""
    if k <= 0.01: return
    x, y = c
    col = col or st.TXT
    r = 18 * s
    st.circle(d, (x, y), r, st.PANEL, col, 4, k)
    for j in (-1, 0, 1):
        st.line(d, [(x - r * 0.6, y + j * r * 0.4), (x + r * 0.6, y + j * r * 0.4)], col, 2, k)
    st.line(d, [(x, y + r), (x, y + r + 16 * s)], col, 4, k)


def driver(d, cx, cy, h, k, st=S, facing=1, move=0.0):
    """A loudspeaker driver seen side-on: magnet block + cone opening towards `facing`."""
    if k <= 0.01: return
    m = 22
    d.rectangle([cx - facing * 40 - m, cy - 30, cx - facing * 40 + m, cy + 30], fill=st.fade(st.DIM, k))
    x1 = cx + facing * (40 + move)
    chalk(d, [(cx - facing * 18, cy - 26), (x1, cy - h / 2), (x1, cy + h / 2), (cx - facing * 18, cy + 26), (cx - facing * 18, cy - 26)], st.LINE, k, 4, st)


def ear(d, cx, cy, k, st=S, s=1.0):
    """A simple side view of an outer ear with the ear canal."""
    if k <= 0.01: return
    pts = []
    for i in range(31):
        a = math.radians(-100 + 200 * i / 30)
        rx, ry = 70 * s, 115 * s
        pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
    chalk(d, pts, st.LINE, k, 5, st)
    inner = []
    for i in range(21):
        a = math.radians(-80 + 160 * i / 20)
        inner.append((cx - 6 * s + 38 * s * math.cos(a), cy - 8 * s + 62 * s * math.sin(a)))
    chalk(d, inner, st.DIM, k, 4, st)
    chalk(d, [(cx - 10 * s, cy + 10 * s), (cx + 60 * s, cy + 16 * s)], st.DIM, k, 4, st)
    st.circle(d, (cx + 64 * s, cy + 16 * s), 8 * s, st.HILITE, None, 3, k)


def headphones(d, cx, cy, k, st=S, s=1.0, col=None):
    """Over-ear headphones from the front: headband arc and two cups."""
    if k <= 0.01: return
    col = col or st.LINE
    pts = [(cx + 150 * s * math.cos(math.radians(a)), cy - 20 * s + 160 * s * math.sin(math.radians(a))) for a in range(180, 361, 8)]
    chalk(d, pts, col, k, int(7 * s), st)
    for sx in (-1, 1):
        x = cx + sx * 150 * s
        sketch_box(d, (x - 38 * s, cy - 50 * s, x + 38 * s, cy + 90 * s), col, k, int(26 * s), int(5 * s), st=st)


CUP = (560, 300, 1060, 780)   # standard ear-cup cross-section box


def cup(d, k, st=S, labels=True, t=0.0):
    """Cross-section: outside world on the left, the ear cup in the middle, your ear on the right."""
    if k <= 0.01: return
    x0, y0, x1, y1 = CUP
    # shell: a 'C' open towards the ear
    chalk(d, [(x1, y0), (x0 + 60, y0), (x0, y0 + 60), (x0, y1 - 60), (x0 + 60, y1), (x1, y1)], st.LINE, k, 7, st)
    # cushions
    for yc in (y0, y1):
        sketch_box(d, (x1 - 10, yc - 34, x1 + 70, yc + 34), st.DIM, k, 30, 4, fill=mix(st.BG, st.DIM, 0.35), st=st)
    driver(d, 830, 540, 230, k, st, facing=1, move=4 * math.sin(t * 20))
    ear(d, 1250, 540, k, st)
    if labels:
        kl = clamp((k - 0.4) / 0.6)
        write(d, (830, 270 - 0), "ear cup", 30, st.DIM, kl, "Bold", "mm", st=st)
        write(d, (1250, 700), "your ear", 30, st.TXT, kl, "Bold", "mm", st=st)
        write(d, (865, 700), "speaker", 26, st.DIM, kl, "Regular", "mm", st=st)


MIC_OUT = (520, 420)
MIC_IN = (1010, 640)
CHIP = (620, 600, 760, 690)


def chipbox(d, k, st=S, label="chip"):
    x0, y0, x1, y1 = CHIP
    sketch_box(d, CHIP, HI, k, 10, 4, st=st)
    write(d, ((x0 + x1) / 2, (y0 + y1) / 2), label, 28, HI, (k - 0.3) / 0.7, "Bold", "mm", st=st)


def noise_in(d, t, k, x_from=140, x_to=500, y=420, st=S, amp=40):
    """Noise arriving from the outside world as wavefront arcs moving right."""
    if k <= 0.01: return
    for i in range(4):
        u = (t * 0.35 + i / 4) % 1.0
        x = x_from + (x_to - x_from) * u
        pts = [(x + 30 * math.cos(math.radians(a)), y + amp * 1.6 * math.sin(math.radians(a))) for a in range(-60, 61, 10)]
        chalk(d, pts, mix(st.BG, NOISE, 1 - 0.6 * u), k, 4, st)


# ======================================================================= chapter 0
def s_hook(d, t, dur):
    S.chrome(d, "", "", "Noise-cancelling headphones make the world quieter by adding more sound, not less.", t, dur)
    k = A(t, dur, 0.0, 0.12)
    # the roar on the left
    write(d, (420, 300), "the roar of a cabin", 36, NOISE, k, "Bold", "mm")
    on = A(t, dur, 0.45, 0.6)
    amp = 70 * (1 - 0.85 * on)
    wave(d, 140, 520, 560, 70, 4, -t * 6, NOISE, k, 5)
    headphones(d, 1220, 520, A(t, dur, 0.1, 0.22), s=1.1)
    # ANC switch
    ks = A(t, dur, 0.28, 0.36)
    sketch_box(d, (1120, 720, 1320, 790), S.LINE, ks, 34)
    knob_x = 1155 + 130 * on
    S.circle(d, (knob_x, 755), 26, mix(S.BG, SUM, 0.3 + 0.7 * on), S.LINE, 4, ks)
    write(d, (1430, 755), "ANC", 40, SUM if on > 0.5 else S.DIM, ks, "Bold", "mm")
    # what you hear inside, shrinking once ANC is on
    write(d, (1220, 300), "what you hear", 36, S.TXT, A(t, dur, 0.2, 0.3), "Bold", "mm")
    wave(d, 1080, 520, 280, amp * 0.6, 2, -t * 6, SUM if on > 0.5 else NOISE, A(t, dur, 0.22, 0.32), 4)
    write(d, (W // 2, 160 + 0), "Silence, made of sound?", 60, HI, A(t, dur, 0.62, 0.74), "Bold", "mm")


def s_cover(d, t, dur):
    S.chrome(d, "", "Here's the plan", "Sound as pressure. Blocking versus cancelling. Anti-noise. The microphones. A race against time. Tricks and limits.", t, dur)
    steps = [("1", "sound is pressure"), ("2", "block or cancel?"), ("3", "anti-noise"),
             ("4", "the microphones"), ("5", "a race against time"), ("6", "tricks and limits")]
    for i, (n, s) in enumerate(steps):
        kk = A(t, dur, 0.05 + i * 0.1, 0.15 + i * 0.1)
        col, row = i % 3, i // 3
        x, y = 170 + col * 540, 290 + row * 260
        sketch_box(d, (x, y, x + 480, y + 200), ANTI if i == 2 else S.LINE, kk)
        write(d, (x + 40, y + 70), n, 64, HI, kk, "Bold", "lm")
        write(d, (x + 110, y + 100), s, 40, S.TXT, (kk - 0.3) / 0.7, "Bold", "lm")


# ======================================================================= chapter 1: sound is pressure
def s_pressure(d, t, dur):
    S.chrome(d, "STEP 1 · SOUND IS PRESSURE", "Air, pushed and pulled", "A speaker cone pushes and pulls the air. Squeezed and stretched regions travel outwards: that's sound.", t, dur)
    k = A(t, dur, 0.0, 0.12)
    # speaker on the left
    mv = 10 * math.sin(t * 2 * math.pi * 0.8)
    driver(d, 230, 450, 200, k, facing=1, move=mv)
    # air molecules: columns of dots displaced by a travelling wave
    ka = A(t, dur, 0.1, 0.25)
    if ka > 0.01:
        for i in range(34):
            x_rest = 330 + i * 40
            for j in range(7):
                y = 345 + j * 34
                dx = 14 * math.sin(2 * math.pi * (0.8 * t - (x_rest - 330) / 520))
                r = 5
                d.ellipse([x_rest + dx - r, y - r, x_rest + dx + r, y + r], fill=S.fade(S.TXT, ka * 0.85))
    # pressure graph underneath, matching the wave
    kp = A(t, dur, 0.35, 0.5)
    baseline(d, 330, 700, 1360, kp)
    wave(d, 330, 700, 1360, 70, 1360 / 520, 0, ANTI, kp, 5,
         f=lambda u: -math.cos(2 * math.pi * (0.8 * t - u * 1360 / 520)))
    write(d, (300, 640), "high", 26, ANTI, kp, "Regular", "rm")
    write(d, (300, 760), "low", 26, ANTI, kp, "Regular", "rm")
    write(d, (1700, 300), "air pressure", 30, ANTI, A(t, dur, 0.45, 0.55), "Bold", "rm")
    S.pill(d, (1580, 820), "the air only wobbles; the wave travels", 24, S.DIM, A(t, dur, 0.62, 0.7))


def s_freq(d, t, dur):
    S.chrome(d, "STEP 1 · SOUND IS PRESSURE", "Low and high", "Low sounds have long waves. At 100 Hz, one wave is about 3.4 m long. At 1,000 Hz, about 34 cm.", t, dur)
    k = A(t, dur, 0.02, 0.14)
    write(d, (200, 330), "low hum", 38, S.TXT, k, "Bold", "lm")
    write(d, (200, 375), "example: 100 Hz", 28, S.DIM, k, "Regular", "lm")
    wave(d, 520, 360, 1240, 60, 1, -t * 2, ANTI, A(t, dur, 0.05, 0.25), 5)
    kh = A(t, dur, 0.28, 0.4)
    write(d, (200, 560), "higher tone", 38, S.TXT, kh, "Bold", "lm")
    write(d, (200, 605), "example: 1,000 Hz", 28, S.DIM, kh, "Regular", "lm")
    wave(d, 520, 590, 1240, 60, 10, -t * 20, HI, A(t, dur, 0.3, 0.5), 4)
    kf = A(t, dur, 0.55, 0.68)
    sketch_box(d, (520, 690, 1760, 800), S.LINE, kf)
    write(d, (1140, 745), "wavelength  =  speed of sound (≈ 343 m/s)  ÷  frequency", 34, S.TXT, (kf - 0.2) / 0.8, "Bold", "mm")
    write(d, (200, 415), "≈ 3.4 m per wave", 28, ANTI, A(t, dur, 0.2, 0.3), "Bold", "lm")
    write(d, (200, 650), "≈ 34 cm per wave", 28, HI, A(t, dur, 0.45, 0.55), "Bold", "lm")
    S.pill(d, (1600, 270), "hearing: ~20 Hz to ~20 kHz", 22, S.DIM, A(t, dur, 0.72, 0.8))


# ======================================================================= chapter 2: block or cancel
def s_passive(d, t, dur):
    S.chrome(d, "STEP 2 · BLOCK OR CANCEL?", "Blocking: the cushions", "A good seal and a solid cup block high sounds well. But deep, low rumbles pass through much more easily.", t, dur)
    k = A(t, dur, 0.0, 0.12)
    x0, y0, x1, y1 = 760, 300, 1160, 780
    chalk(d, [(x0, y0), (x0, y1)], S.LINE, k, 14)
    write(d, (x0, y1 + 36), "cup + cushion", 28, S.DIM, k, "Regular", "mm")
    # high tone: big outside, almost nothing inside
    kh = A(t, dur, 0.15, 0.3)
    write(d, (160, 330), "high tones", 32, HI, kh, "Bold", "lm")
    wave(d, 160, 420, 560, 60, 8, -t * 16, HI, kh, 4)
    wave(d, 800, 420, 420, 6, 6, -t * 16, HI, A(t, dur, 0.3, 0.4), 3)
    tick(d, (1300, 420), 24, SUM, A(t, dur, 0.36, 0.44))
    write(d, (1350, 420), "mostly blocked", 30, SUM, A(t, dur, 0.38, 0.46), "Bold", "lm")
    # low rumble: much of it still gets through
    kl = A(t, dur, 0.5, 0.62)
    write(d, (160, 570), "low rumble", 32, NOISE, kl, "Bold", "lm")
    wave(d, 160, 660, 560, 70, 1.5, -t * 3, NOISE, kl, 5)
    wave(d, 800, 660, 420, 45, 1.1, -t * 3, NOISE, A(t, dur, 0.62, 0.72), 5)
    cross(d, (1300, 660), 24, NOISE, A(t, dur, 0.68, 0.76))
    write(d, (1350, 660), "leaks through", 30, NOISE, A(t, dur, 0.7, 0.78), "Bold", "lm")
    S.pill(d, (1500, 300), "illustration", 22, S.DIM, A(t, dur, 0.2, 0.26))


def s_spectrum(d, t, dur):
    S.chrome(d, "STEP 2 · BLOCK OR CANCEL?", "A perfect partnership", "Passive blocking is strongest for high sounds. Active cancelling is strongest for low ones. Together they cover more.", t, dur)
    k = A(t, dur, 0.02, 0.12)
    x0, y0, w, h = 260, 300, 1100, 430
    chalk(d, [(x0, y0), (x0, y0 + h), (x0 + w, y0 + h)], S.DIM, k, 3)
    write(d, (x0 + 12, y0 - 10), "how much quieter", 26, S.DIM, k, "Regular", "lb")
    write(d, (x0 + w, y0 + h + 80), "pitch (log scale)", 26, S.DIM, k, "Regular", "rm")
    for u, lab in ((0.0, "20 Hz"), (0.33, "200 Hz"), (0.66, "2 kHz"), (1.0, "20 kHz")):
        write(d, (x0 + w * u, y0 + h + 40), lab, 24, S.DIM, k, "Regular", "mm")
    passive = lambda u: 0.08 + 0.75 / (1 + math.exp(-(u - 0.55) * 9))
    active = lambda u: 0.72 * math.exp(-((u - 0.2) / 0.22) ** 2) if u > 0.2 else 0.72 * math.exp(-((u - 0.2) / 0.3) ** 2)
    trace(d, x0, y0, w, h, passive, A(t, dur, 0.15, 0.4), HI, 6)
    trace(d, x0, y0, w, h, active, A(t, dur, 0.42, 0.62), ANTI, 6)
    write(d, (x0 + w * 0.86, y0 + h - passive(0.86) * h - 34), "passive", 32, HI, A(t, dur, 0.35, 0.42), "Bold", "mm")
    write(d, (x0 + w * 0.2, y0 + h - active(0.2) * h - 34), "active", 32, ANTI, A(t, dur, 0.55, 0.62), "Bold", "mm")
    kk = A(t, dur, 0.68, 0.78)
    sketch_box(d, (1440, 360, 1820, 660), SUM, kk)
    write(d, (1630, 420), "together:", 34, SUM, kk, "Bold", "mm")
    write(d, (1630, 480), "quieter across", 30, S.TXT, (kk - 0.2) / 0.8, "Regular", "mm")
    write(d, (1630, 520), "more of the", 30, S.TXT, (kk - 0.3) / 0.7, "Regular", "mm")
    write(d, (1630, 560), "range", 30, S.TXT, (kk - 0.4) / 0.6, "Regular", "mm")
    S.pill(d, (x0 + w - 150, y0 + 10), "shape only, illustration", 22, S.DIM, A(t, dur, 0.3, 0.36))


# ======================================================================= chapter 3: anti-noise
def s_flip(d, t, dur):
    S.chrome(d, "STEP 3 · ANTI-NOISE", "Add the opposite", "Make a wave that's high exactly when the noise is low. Add them together, and the pressure changes cancel.", t, dur)
    x0, w = 420, 1300
    ph = -t * 4
    k1 = A(t, dur, 0.02, 0.18)
    write(d, (360, 340), "noise", 34, NOISE, k1, "Bold", "rm")
    baseline(d, x0, 340, w, k1)
    wave(d, x0, 340, w, 60, 3, ph, NOISE, k1, 5)
    k2 = A(t, dur, 0.22, 0.4)
    write(d, (360, 510), "anti-noise", 34, ANTI, k2, "Bold", "rm")
    baseline(d, x0, 510, w, k2)
    wave(d, x0, 510, w, 60, 3, ph + math.pi, ANTI, k2, 5)
    write(d, (W // 2, 425), "+", 50, S.TXT, k2, "Bold", "mm")
    k3 = A(t, dur, 0.48, 0.62)
    c = A(t, dur, 0.55, 0.8)
    write(d, (360, 700), "at your ear", 34, SUM, k3, "Bold", "rm")
    write(d, (W // 2, 600), "=", 50, S.TXT, k3, "Bold", "mm")
    wave(d, x0, 700, w, 60 * (1 - c), 3, ph, SUM, k3, 5)
    S.pill(d, (1600, 790), "the waves simply add", 24, S.DIM, A(t, dur, 0.78, 0.86))


def s_phase(d, t, dur):
    S.chrome(d, "STEP 3 · ANTI-NOISE", "Timing is everything", "In step, two waves add up and get louder. Half a wave apart, they cancel. Anything in between: partly.", t, dur)
    x0, w = 360, 1000
    # the shift sweeps from 0 to 180 degrees, holds, sweeps back a little
    u = t / dur
    if u < 0.15: sh = 0.0
    elif u < 0.65: sh = math.pi * ease((u - 0.15) / 0.5)
    else: sh = math.pi
    k = A(t, dur, 0.02, 0.12)
    wave(d, x0, 340, w, 55, 2.5, -t * 3, NOISE, k, 5)
    wave(d, x0, 500, w, 55, 2.5, -t * 3 + sh, ANTI, k, 5)
    total = 2 * math.cos(sh / 2)
    baseline(d, x0, 690, w, k)
    wave(d, x0, 690, w, 55 * abs(total) / 2 * 1.6, 2.5, -t * 3 + sh / 2, SUM, k, 5)
    write(d, (x0 - 30, 340), "wave 1", 30, NOISE, k, "Bold", "rm")
    write(d, (x0 - 30, 500), "wave 2", 30, ANTI, k, "Bold", "rm")
    write(d, (x0 - 30, 690), "sum", 30, SUM, k, "Bold", "rm")
    # a dial showing the shift
    cx, cy, r = 1620, 480, 120
    S.circle(d, (cx, cy), r, None, S.LINE, 4, k)
    S.arrow(d, (cx, cy), (cx + r * 0.85 * math.cos(-math.pi / 2 + sh), cy + r * 0.85 * math.sin(-math.pi / 2 + sh)), HI, 5)
    write(d, (cx, cy + r + 44), f"shift: {int(round(math.degrees(sh)))}°", 34, HI, k, "Bold", "mm")
    lab = "in step: louder" if sh < 0.3 else ("opposite: cancels" if sh > 2.9 else "partly cancels")
    write(d, (cx, cy - r - 40), lab, 32, SUM if sh > 2.9 else (NOISE if sh < 0.3 else S.TXT), k, "Bold", "mm")


def s_where(d, t, dur):
    S.chrome(d, "STEP 3 · ANTI-NOISE", "Only in one small spot", "Cancelling works where the two waves meet in step: right at your ear. That's why it lives inside headphones.", t, dur)
    k = A(t, dur, 0.02, 0.14)
    # a room seen from above: noise source, and a small quiet zone at the ear
    sketch_box(d, (160, 290, 1160, 790), S.LINE, k)
    sx, sy = 300, 540
    S.circle(d, (sx, sy), 30, NOISE, S.LINE, 4, k)
    write(d, (sx, sy + 70), "noise", 28, NOISE, k, "Bold", "mm")
    for i in range(5):
        rr = ((t * 90 + i * 90) % 440) + 40
        pts = [(sx + rr * math.cos(math.radians(a)), sy + rr * math.sin(math.radians(a))) for a in range(-30, 31, 5)]
        chalk(d, pts, mix(S.BG, NOISE, max(0.15, 1 - rr / 500)), k, 3)
    kz = A(t, dur, 0.3, 0.45)
    zx, zy = 900, 540
    d.ellipse([zx - 70, zy - 70, zx + 70, zy + 70], fill=S.fade(mix(S.BG, SUM, 0.3), kz))
    S.circle(d, (zx, zy), 70, None, SUM, 4, kz)
    write(d, (zx, zy), "quiet", 30, SUM, kz, "Bold", "mm")
    write(d, (zx, zy - 110), "your ear", 28, S.TXT, kz, "Bold", "mm")
    kk = A(t, dur, 0.55, 0.65)
    sketch_box(d, (1260, 330, 1800, 740), ANTI, kk)
    write(d, (1530, 390), "move away and", 32, S.TXT, kk, "Bold", "mm")
    write(d, (1530, 435), "the timing is wrong", 32, S.TXT, (kk - 0.1) / 0.9, "Bold", "mm")
    write(d, (1530, 520), "so the speaker sits", 30, S.DIM, (kk - 0.3) / 0.7, "Regular", "mm")
    write(d, (1530, 560), "a few centimetres", 30, S.DIM, (kk - 0.4) / 0.6, "Regular", "mm")
    write(d, (1530, 600), "from your eardrum", 30, S.DIM, (kk - 0.5) / 0.5, "Regular", "mm")
    S.pill(d, (660, 830 - 40), "picture, not to scale", 22, S.DIM, A(t, dur, 0.4, 0.46))


# ======================================================================= chapter 4: the microphones
def s_cup(d, t, dur):
    S.chrome(d, "STEP 4 · THE MICROPHONES", "Inside an ear cup", "A speaker, a chip, and tiny microphones: one listening outside, one listening inside, near your ear.", t, dur)
    k = A(t, dur, 0.02, 0.2)
    cup(d, k, t=t)
    km = A(t, dur, 0.3, 0.4)
    mic(d, MIC_OUT, km, HI)
    write(d, (MIC_OUT[0] - 30, MIC_OUT[1] - 40), "outside mic", 28, HI, km, "Bold", "rm")
    ki = A(t, dur, 0.45, 0.55)
    mic(d, MIC_IN, ki, ANTI)
    write(d, (MIC_IN[0] - 10, MIC_IN[1] + 66), "inside mic", 28, ANTI, ki, "Bold", "mm")
    kc = A(t, dur, 0.6, 0.7)
    chipbox(d, kc)
    S.pill(d, (1600, 330), "simplified cross-section", 22, S.DIM, A(t, dur, 0.2, 0.26))


def s_ff(d, t, dur):
    S.chrome(d, "STEP 4 · THE MICROPHONES", "Feedforward: hear it coming", "The outside mic hears the noise before it reaches your ear. The chip predicts what will leak in and plays the opposite.", t, dur)
    k = A(t, dur, 0.0, 0.08)
    cup(d, k, labels=False, t=t)
    mic(d, MIC_OUT, k, HI)
    chipbox(d, k)
    noise_in(d, t, A(t, dur, 0.08, 0.18), 120, 480, 420)
    kp = A(t, dur, 0.25, 0.4)
    chalk_arrow(d, (MIC_OUT[0] + 10, MIC_OUT[1] + 40), (640, 596), HI, kp, 4)
    chalk_arrow(d, (760, 640), (800, 600), HI, A(t, dur, 0.4, 0.5), 4)
    # anti-noise leaving the speaker towards the ear
    ka = A(t, dur, 0.5, 0.6)
    wave(d, 880, 540, 300, 30, 2, -t * 6 + math.pi, ANTI, ka, 4)
    write(d, (1030, 470), "anti-noise", 28, ANTI, ka, "Bold", "mm")
    kk = A(t, dur, 0.65, 0.75)
    sketch_box(d, (1420, 340, 1830, 620), S.LINE, kk)
    write(d, (1625, 390), "good: it's early", 30, SUM, kk, "Bold", "mm")
    write(d, (1625, 470), "but it can't check", 28, NOISE, (kk - 0.3) / 0.7, "Bold", "mm")
    write(d, (1625, 510), "whether it worked", 28, NOISE, (kk - 0.4) / 0.6, "Bold", "mm")
    write(d, (1625, 570), "an open loop", 26, S.DIM, (kk - 0.5) / 0.5, "Regular", "mm")


def s_fb(d, t, dur):
    S.chrome(d, "STEP 4 · THE MICROPHONES", "Feedback: check the result", "The inside mic hears what's left over, right next to your ear. The chip keeps adjusting to push that leftover towards zero.", t, dur)
    k = A(t, dur, 0.0, 0.08)
    cup(d, k, labels=False, t=t)
    mic(d, MIC_IN, k, ANTI)
    chipbox(d, k)
    # the loop: inside mic -> chip -> speaker -> air -> inside mic
    kl = A(t, dur, 0.15, 0.5)
    loop = [(MIC_IN[0], MIC_IN[1] + 40), (MIC_IN[0], 740), (690, 740), (690, 694)]
    chalk(d, loop, ANTI, kl, 4)
    chalk_arrow(d, (760, 620), (800, 580), ANTI, A(t, dur, 0.45, 0.52), 4)
    chalk_arrow(d, (880, 600), (MIC_IN[0] - 26, MIC_IN[1] - 12), ANTI, A(t, dur, 0.5, 0.58), 4)
    # residual meter shrinking
    kr = A(t, dur, 0.55, 0.65)
    lvl = 1 - 0.85 * A(t, dur, 0.6, 0.9)
    write(d, (1600, 330), "leftover noise", 30, S.TXT, kr, "Bold", "mm")
    sketch_box(d, (1540, 370, 1660, 760), S.LINE, kr, 12)
    d.rectangle([1552, 750 - 370 * lvl, 1648, 750], fill=S.fade(mix(S.BG, NOISE, 0.7), kr))
    write(d, (1600, 800), "pushed down", 28, SUM, A(t, dur, 0.75, 0.82), "Bold", "mm")


def s_hybrid(d, t, dur):
    S.chrome(d, "STEP 4 · THE MICROPHONES", "Hybrid, plus your music", "Many headphones use both mics. And the chip knows your music, so it doesn't try to cancel that too.", t, dur)
    k = A(t, dur, 0.02, 0.12)
    node(d, (200, 300, 620, 440), "outside mic", HI, k, "early warning", 36)
    node(d, (200, 480, 620, 620), "inside mic", ANTI, A(t, dur, 0.08, 0.18), "the result", 36)
    node(d, (200, 660, 620, 800), "your music", MUS, A(t, dur, 0.4, 0.5), "known exactly", 36)
    kc = A(t, dur, 0.2, 0.3)
    S.chip(d, 860, 470, 320, 170, "DSP", "signal processor", HI, kc)
    chalk_arrow(d, (620, 370), (860, 520), HI, A(t, dur, 0.24, 0.32), 4)
    chalk_arrow(d, (620, 550), (860, 555), ANTI, A(t, dur, 0.28, 0.36), 4)
    chalk_arrow(d, (620, 730), (860, 600), MUS, A(t, dur, 0.5, 0.58), 4)
    kd = A(t, dur, 0.35, 0.45)
    driver(d, 1440, 555, 180, kd, facing=1, move=3 * math.sin(t * 18))
    chalk_arrow(d, (1180, 555), (1370, 555), S.TXT, kd, 4)
    write(d, (1500, 400), "speaker plays:", 30, S.TXT, kd, "Bold", "mm")
    write(d, (1650, 520), "music", 30, MUS, A(t, dur, 0.55, 0.62), "Bold", "lm")
    write(d, (1650, 590), "+ anti-noise", 30, ANTI, A(t, dur, 0.45, 0.52), "Bold", "lm")
    S.pill(d, (1100, 800), "the music is subtracted from what the inside mic hears", 24, MUS, A(t, dur, 0.68, 0.76))


# ======================================================================= chapter 5: a race against time
def s_chain(d, t, dur):
    S.chrome(d, "STEP 5 · A RACE AGAINST TIME", "Every step takes time", "Mic, converter, maths, converter, speaker. The whole chain has to be fast, because the noise isn't waiting.", t, dur)
    stages = [("mic", HI), ("ADC", S.TXT), ("filter maths", HI), ("DAC", S.TXT), ("speaker", ANTI)]
    for i, (s, c) in enumerate(stages):
        kk = A(t, dur, 0.04 + i * 0.08, 0.12 + i * 0.08)
        x = 150 + i * 340
        node(d, (x, 330, x + 280, 450), s, c, kk, None, 36)
        if i < 4: chalk_arrow(d, (x + 284, 390), (x + 336, 390), S.LINE, A(t, dur, 0.1 + i * 0.08, 0.16 + i * 0.08), 4)
    write(d, (W // 2, 500), "each box adds a little delay", 30, S.DIM, A(t, dur, 0.45, 0.52), "Regular", "mm")
    # the race: noise travelling past the cup vs the electronics
    kr = A(t, dur, 0.55, 0.65)
    write(d, (300, 610), "sound in air", 30, NOISE, kr, "Bold", "lm")
    write(d, (300, 660), "≈ 343 m/s", 30, NOISE, kr, "Regular", "lm")
    write(d, (300, 720), "≈ 1 cm in about 30 µs", 34, HI, A(t, dur, 0.64, 0.72), "Bold", "lm")
    kk = A(t, dur, 0.72, 0.82)
    sketch_box(d, (1060, 590, 1780, 780), ANTI, kk)
    write(d, (1420, 645), "so ANC chips are built", 30, S.TXT, kk, "Bold", "mm")
    write(d, (1420, 690), "for very low delay", 30, S.TXT, (kk - 0.2) / 0.8, "Bold", "mm")
    write(d, (1420, 740), "(µs = millionths of a second)", 24, S.DIM, (kk - 0.4) / 0.6, "Regular", "mm")


def s_phaseerr(d, t, dur):
    S.chrome(d, "STEP 5 · A RACE AGAINST TIME", "Same delay, different pitch", "A 0.1 ms delay is a tiny slip for a 100 Hz hum, but a big slip for a 1,000 Hz tone. Ideal maths, example delay.", t, dur)
    panels = [(160, "100 Hz hum", 3.6, "≈ 24 dB quieter", SUM), (1000, "1,000 Hz tone", 36.0, "only ≈ 4 dB quieter", NOISE)]
    for j, (x0, lab, deg, res, col) in enumerate(panels):
        kk = A(t, dur, 0.04 + j * 0.35, 0.14 + j * 0.35)
        sketch_box(d, (x0, 290, x0 + 760, 790), col, kk)
        write(d, (x0 + 380, 330), lab, 36, S.TXT, kk, "Bold", "mm")
        write(d, (x0 + 380, 375), f"0.1 ms late = {deg:g}° of a cycle", 28, HI, (kk - 0.2) / 0.8, "Bold", "mm")
        ph = math.radians(deg)
        kw = A(t, dur, 0.1 + j * 0.35, 0.28 + j * 0.35)
        wave(d, x0 + 60, 490, 640, 50, 1.5, -t * 2, NOISE, kw, 4)
        wave(d, x0 + 60, 490, 640, 50, 1.5, -t * 2 + math.pi - ph, ANTI, kw, 4)
        resid = 2 * math.sin(ph / 2)
        baseline(d, x0 + 60, 650, 640, kw)
        wave(d, x0 + 60, 650, 640, 50 * resid, 1.5, -t * 2 + math.pi / 2, col, A(t, dur, 0.22 + j * 0.35, 0.32 + j * 0.35), 5)
        write(d, (x0 + 40, 600), "left over:", 26, S.DIM, kw, "Regular", "lm")
        write(d, (x0 + 380, 745), res, 34, col, A(t, dur, 0.28 + j * 0.35, 0.36 + j * 0.35), "Bold", "mm")


def s_lows(d, t, dur):
    S.chrome(d, "STEP 5 · A RACE AGAINST TIME", "Best at steady, low sounds", "Engines, fans and rumble cancel well. Voices, clatter and sudden bangs are much harder, so the cushions do that job.", t, dur)
    good = ["engine and cabin rumble", "air conditioning hum", "train and road roar"]
    hard = ["voices nearby", "keyboard clatter", "a sudden bang"]
    k1 = A(t, dur, 0.04, 0.14)
    sketch_box(d, (160, 290, 900, 760), SUM, k1)
    write(d, (530, 340), "cancels well", 40, SUM, k1, "Bold", "mm")
    wave(d, 220, 420, 620, 34, 2, -t * 3, SUM, k1, 4)
    for i, s in enumerate(good):
        kk = A(t, dur, 0.12 + i * 0.08, 0.2 + i * 0.08)
        tick(d, (230, 530 + i * 75), 20, SUM, kk)
        write(d, (270, 530 + i * 75), s, 34, S.TXT, kk, "Bold", "lm")
    k2 = A(t, dur, 0.45, 0.55)
    sketch_box(d, (1020, 290, 1760, 760), NOISE, k2)
    write(d, (1390, 340), "much harder", 40, NOISE, k2, "Bold", "mm")
    f = lambda u: (math.sin(u * 60) * 0.5 + math.sin(u * 23 + 1) * 0.3) * (1.6 if 0.55 < u < 0.62 else 0.6)
    wave(d, 1080, 420, 620, 34, 1, 0, NOISE, k2, 3, f=f)
    for i, s in enumerate(hard):
        kk = A(t, dur, 0.52 + i * 0.08, 0.6 + i * 0.08)
        cross(d, (1090, 530 + i * 75), 18, NOISE, kk)
        write(d, (1130, 530 + i * 75), s, 34, S.TXT, kk, "Bold", "lm")
    S.pill(d, (W // 2, 820 - 20), "steady + low = predictable + forgiving of delay", 24, HI, A(t, dur, 0.82, 0.9))


def s_adapt(d, t, dur):
    S.chrome(d, "STEP 5 · A RACE AGAINST TIME", "It depends on the fit", "Glasses, hair or a loose seal change the sound path. Many designs measure that path and keep tuning their filters.", t, dur)
    k = A(t, dur, 0.02, 0.14)
    # a sealed cup vs a leaky one
    for j, (x0, lab, leak) in enumerate(((180, "good seal", False), (720, "leaky seal", True))):
        kk = A(t, dur, 0.04 + j * 0.2, 0.14 + j * 0.2)
        cx = x0 + 220
        chalk(d, [(cx + 120, 330), (cx - 80, 330), (cx - 140, 390), (cx - 140, 690), (cx - 80, 750), (cx + 120, 750)], S.LINE, kk, 6)
        y_top = 330 + (25 if leak else 0)
        sketch_box(d, (cx + 110, y_top - 30, cx + 170, y_top + 30), S.DIM, kk, 26, 4, fill=mix(S.BG, S.DIM, 0.35))
        sketch_box(d, (cx + 110, 720, cx + 170, 780), S.DIM, kk, 26, 4, fill=mix(S.BG, S.DIM, 0.35))
        chalk(d, [(cx + 200, 300), (cx + 200, 780)], S.TXT, kk, 5)
        write(d, (cx + 20, 810), lab, 30, SUM if not leak else NOISE, kk, "Bold", "mm")
        if leak:
            for i in range(3):
                u = (t * 0.5 + i / 3) % 1
                pts = [(cx + 40 + 200 * u + 14 * math.cos(math.radians(a)), 300 + 14 * math.sin(math.radians(a)) + 50 * u) for a in range(-90, 91, 15)]
                chalk(d, pts, NOISE, kk, 3)
            write(d, (cx + 280, 300), "gap", 28, NOISE, kk, "Bold", "lm")
    kd = A(t, dur, 0.55, 0.65)
    sketch_box(d, (1340, 340, 1820, 720), ANTI, kd)
    write(d, (1580, 390), "adaptive filter", 34, ANTI, kd, "Bold", "mm")
    for i in range(3):
        xx = 1430 + i * 150
        chalk(d, [(xx, 470), (xx, 640)], S.LINE, kd, 4)
        pos = 555 + 55 * math.sin(t * (1.3 + 0.4 * i) + i)
        d.rectangle([xx - 22, pos - 12, xx + 22, pos + 12], fill=S.fade(HI, kd))
    write(d, (1580, 680), "always re-tuning", 26, S.DIM, kd, "Regular", "mm")


# ======================================================================= chapter 6: tricks and limits
def s_transp(d, t, dur):
    S.chrome(d, "STEP 6 · TRICKS AND LIMITS", "Transparency mode", "The same outside mics can let sound in on purpose: play it through the speaker, so you hear announcements and voices.", t, dur)
    k = A(t, dur, 0.02, 0.14)
    cup(d, k, labels=False, t=t)
    mic(d, MIC_OUT, k, HI)
    chipbox(d, k)
    write(d, (250, 330), "\"Next stop…\"", 34, S.TXT, A(t, dur, 0.1, 0.2), "Bold", "mm")
    noise_in(d, t, A(t, dur, 0.12, 0.2), 120, 480, 420, amp=30)
    kp = A(t, dur, 0.3, 0.45)
    chalk_arrow(d, (MIC_OUT[0] + 10, MIC_OUT[1] + 40), (640, 596), HI, kp, 4)
    chalk_arrow(d, (760, 640), (800, 600), HI, A(t, dur, 0.42, 0.5), 4)
    wave(d, 880, 540, 300, 30, 3, -t * 8, HI, A(t, dur, 0.5, 0.6), 4)
    write(d, (1030, 470), "outside sound, let in", 26, HI, A(t, dur, 0.52, 0.6), "Bold", "mm")
    S.pill(d, (1600, 760), "same hardware, different maths", 24, SUM, A(t, dur, 0.7, 0.78))


def s_wind(d, t, dur):
    S.chrome(d, "STEP 6 · TRICKS AND LIMITS", "Why wind is a problem", "Wind swirling over the outside mic makes a rumble the mic hears but your ear mostly doesn't. Cancelling it can add noise.", t, dur)
    k = A(t, dur, 0.02, 0.14)
    mx, my = 560, 520
    mic(d, (mx, my), k, HI, s=2.2)
    write(d, (mx, my + 190), "outside mic", 30, HI, k, "Bold", "mm")
    # swirling wind lines
    for i in range(5):
        y = 360 + i * 70
        ph = t * 3 + i
        pts = [(160 + x, y + 14 * math.sin(x / 40 + ph)) for x in range(0, 760, 20)]
        chalk(d, pts, mix(S.BG, S.TXT, 0.55), A(t, dur, 0.08 + i * 0.03, 0.2 + i * 0.03), 3)
    for i in range(3):
        a = t * 4 + i * 2.1
        cx, cy = mx + 70 * math.cos(a), my - 20 + 50 * math.sin(a)
        S.circle(d, (cx, cy), 22, None, S.DIM, 3, A(t, dur, 0.2, 0.3))
    kk = A(t, dur, 0.4, 0.5)
    write(d, (1340, 330), "what the mic hears", 30, S.TXT, kk, "Bold", "mm")
    f = lambda u: 0.7 * math.sin(u * 7 + t * 3) * (0.6 + 0.4 * math.sin(u * 19 + t * 5))
    wave(d, 1020, 420, 640, 60, 1, 0, NOISE, kk, 4, f=f)
    k2 = A(t, dur, 0.55, 0.65)
    sketch_box(d, (1020, 540, 1720, 780), ANTI, k2)
    write(d, (1370, 595), "so many headphones", 30, S.TXT, k2, "Bold", "mm")
    write(d, (1370, 640), "turn down the outside mic", 30, S.TXT, (k2 - 0.2) / 0.8, "Bold", "mm")
    write(d, (1370, 685), "or switch to a wind mode", 30, S.TXT, (k2 - 0.3) / 0.7, "Bold", "mm")
    write(d, (1370, 740), "(varies by model)", 24, S.DIM, (k2 - 0.5) / 0.5, "Regular", "mm")


def s_db(d, t, dur):
    S.chrome(d, "STEP 6 · TRICKS AND LIMITS", "How much quieter?", "Every 10 dB less is a tenth of the sound power. So 20 dB less is one hundredth. It's never perfect silence.", t, dur)
    k = A(t, dur, 0.02, 0.12)
    rows = [("0 dB less", 1.0), ("10 dB less", 0.1), ("20 dB less", 0.01), ("30 dB less", 0.001)]
    for i, (lab, p) in enumerate(rows):
        kk = A(t, dur, 0.06 + i * 0.1, 0.14 + i * 0.1)
        y = 330 + i * 110
        write(d, (450, y), lab, 38, S.TXT, kk, "Bold", "rm")
        wbar = max(6, 900 * p)
        d.rectangle([490, y - 26, 490 + wbar * clamp(kk), y + 26], fill=S.fade(mix(S.BG, NOISE, 0.75), kk))
        frac = "all of it" if p == 1 else f"1/{int(round(1 / p)):,} of the power"
        write(d, (510 + wbar if p < 1 else 1420, y), frac, 30, HI, (kk - 0.4) / 0.6, "Bold", "lm")
    kk = A(t, dur, 0.55, 0.65)
    sketch_box(d, (1280, 560, 1800, 780), S.LINE, kk)
    write(d, (1540, 610), "some people feel", 30, S.TXT, kk, "Bold", "mm")
    write(d, (1540, 655), "a slight 'pressure'", 30, S.TXT, (kk - 0.1) / 0.9, "Bold", "mm")
    write(d, (1540, 710), "the air pressure isn't changed", 24, S.DIM, (kk - 0.3) / 0.7, "Regular", "mm")
    write(d, (1540, 745), "it's how quiet lows feel", 24, S.DIM, (kk - 0.4) / 0.6, "Regular", "mm")


# ======================================================================= recap + end
def s_recap(d, t, dur):
    S.chrome(d, "RECAP", "Silence, made of sound", "Pressure waves. Block the highs. Add the opposite. Mics outside and in. Beat the clock on the lows. Wind and fit matter.", t, dur)
    rows = [("1", "sound = tiny pressure waves"), ("2", "cushions block the high sounds"),
            ("3", "anti-noise: the opposite wave"), ("4", "outside mic + inside mic + chip"),
            ("5", "delay matters: lows cancel best"), ("6", "fit, wind and transparency")]
    for i, (n, s) in enumerate(rows):
        kk = A(t, dur, 0.05 + i * 0.12, 0.15 + i * 0.12)
        col, row = i % 2, i // 2
        x, y = 140 + col * 830, 280 + row * 175
        sketch_box(d, (x, y, x + 800, y + 145), ANTI if i == 2 else S.LINE, kk)
        write(d, (x + 40, y + 72), n, 56, HI, kk, "Bold", "lm")
        write(d, (x + 100, y + 72), s, 32, S.TXT, (kk - 0.3) / 0.7, "Bold", "lm")


def s_end(d, t, dur):
    k = A(t, dur, 0.02, 0.14)
    write(d, (W // 2, 270), "NEXT EPISODE", 40, S.ACCENT, k, "Bold", "mm")
    write(d, (W // 2, 390), "How does a chatbot", 88, S.TXT, A(t, dur, 0.08, 0.3), "Bold", "mm")
    write(d, (W // 2, 490), "pick the next word?", 88, S.TXT, A(t, dur, 0.18, 0.4), "Bold", "mm")
    words = ["The", "cat", "sat", "on", "the", "…"]
    ke = A(t, dur, 0.4, 0.55)
    n = int(1 + 5 * A(t, dur, 0.45, 0.8))
    x = 620
    for i, wd in enumerate(words[:n]):
        c = HI if i == n - 1 and n == len(words) else S.TXT
        write(d, (x, 660), wd, 52, c, ke, "Bold", "lm")
        x += S.textlen(d, wd + " ", 52, "Bold")
    write(d, (W // 2, 900), "Subscribe so you don't miss it", 40, S.DIM, A(t, dur, 0.55, 0.7), "Regular", "mm")


# ======================================================================= scenes + narration
SCENES = [
    ("01_hook", s_hook, 14), ("02_cover", s_cover, 14),
    ("03_pressure", s_pressure, 16), ("04_freq", s_freq, 16),
    ("05_passive", s_passive, 16), ("06_spectrum", s_spectrum, 16),
    ("07_flip", s_flip, 16), ("08_phase", s_phase, 16), ("09_where", s_where, 16),
    ("10_cup", s_cup, 16), ("11_ff", s_ff, 16), ("12_fb", s_fb, 16), ("13_hybrid", s_hybrid, 16),
    ("14_chain", s_chain, 16), ("15_phaseerr", s_phaseerr, 16), ("16_lows", s_lows, 16), ("17_adapt", s_adapt, 16),
    ("18_transp", s_transp, 16), ("19_wind", s_wind, 16), ("20_db", s_db, 16),
    ("21_recap", s_recap, 16), ("22_end", s_end, 8),
]

NARRATION = {
 "01_hook": "Here's something strange. You're on a plane, surrounded by the low roar of the engines. You flick a switch on your headphones, and the roar almost disappears. But the headphones didn't make less sound. They made more. They played a second sound, carefully chosen to cancel the first. So how does adding sound make things quieter?",
 "02_cover": "Right. Here's the plan. First, what sound actually is. Then, the two ways to keep it out: blocking and cancelling. Then the key idea, anti-noise. After that, the microphones that make it work. Then a race against time, which explains what cancels well and what doesn't. And finally, some clever tricks, and the limits.",
 "03_pressure": "Step one: sound is pressure. A speaker cone pushes the air, then pulls it back. Each push squeezes the air molecules a little closer together. Each pull spreads them out. Those squeezed and stretched regions travel outwards. The air itself only wobbles back and forth. What travels is the wave: tiny rises and falls in air pressure. Your eardrum feels those, and you hear sound.",
 "04_freq": "How fast the pressure wobbles sets the pitch. That's the frequency, in hertz: wobbles per second. We hear from roughly twenty hertz up to around twenty thousand. Low sounds have long waves. Sound travels at about three hundred and forty three metres per second, so at a hundred hertz, one wave is about three point four metres long. At a thousand hertz, it's about thirty-four centimetres. Keep that in mind.",
 "05_passive": "Step two: block or cancel? The simplest way to keep noise out is to block it. A solid ear cup and a soft cushion that seals around your ear work very well on high sounds, like chatter and hiss. But deep, low rumbles get through much more easily. To block those well, you'd need something heavy and thick, which nobody wants on their head.",
 "06_spectrum": "So the two methods are a perfect partnership. Passive blocking, the cushions and the cup, is strongest for high sounds. Active cancelling, the electronics we're about to meet, is strongest for low sounds. Put them together, and you get quiet across much more of the range. This curve is only a sketch of the shape, but that teamwork is the whole design idea.",
 "07_flip": "Step three: anti-noise. Here's the clever bit. Sound waves simply add together. So imagine a second wave that is the exact opposite of the noise: high pressure exactly when the noise is low, and low exactly when the noise is high. Add the two, and at every moment the rises and falls cancel out. What's left at your ear is close to flat. That's destructive interference.",
 "08_phase": "But the timing has to be right. If two identical waves line up in step, they add together, and you get something louder. Slide one along by half a wave, and they cancel. Anywhere in between, they cancel only partly. So anti-noise isn't just a flipped copy. It has to arrive at exactly the right moment, and at the right strength.",
 "09_where": "And that cancelling only works in one small spot: wherever the two waves meet perfectly in step. Move away, and the timing is wrong, so the waves no longer match. That's why noise cancelling lives inside headphones and earbuds. The speaker sits just a few centimetres from your eardrum, so the quiet zone can be exactly where you need it.",
 "10_cup": "Step four: the microphones. Let's look inside one ear cup. There's the speaker, of course, which plays your music. There's a tiny microphone on the outside, listening to the world. Often there's a second microphone on the inside, close to your ear. And there's a chip that does the maths, many thousands of times a second.",
 "11_ff": "The outside microphone gives an early warning. It hears the noise a moment before that noise leaks through the cup to your ear. The chip predicts how the noise will sound once it gets inside, flips it, and plays that anti-noise through the speaker. This is called feedforward. Its weakness: it never hears the result, so it can't tell whether it worked.",
 "12_fb": "That's the inside microphone's job. It sits right next to your ear and hears whatever is left over: noise plus anti-noise. The chip uses that leftover to adjust, pushing it closer to zero, again and again. This is called feedback, because the result feeds back into the next correction. It's the same idea engineers use to control motors and robots.",
 "13_hybrid": "Many headphones use both microphones. That's called hybrid noise cancelling: an early warning from outside, and a check from inside. But there's a catch. The inside mic also hears your music. So the chip, which knows exactly what music it is playing, subtracts it before working out the leftover noise. Otherwise it would try to cancel your song.",
 "14_chain": "Step five: a race against time. Every step in the chain takes a little time. The microphone, the analogue-to-digital converter, the filter maths, the digital-to-analogue converter, and the speaker. Meanwhile, the noise is still travelling. Sound moves about one centimetre in roughly thirty microseconds. So noise-cancelling chips are designed for very low delay.",
 "15_phaseerr": "Here's why that matters so much. Say the anti-noise arrives one tenth of a millisecond late. For a hundred hertz hum, that's only three point six degrees of a cycle, so in ideal maths the hum drops by about twenty-four decibels. For a thousand hertz tone, the same delay is thirty-six degrees, and the noise drops by only about four decibels. Same delay. Very different result.",
 "16_lows": "That's why noise cancelling is best at steady, low sounds. Engine rumble, air conditioning hum, the roar of a train. They're predictable, and their long waves forgive small timing errors. Voices, clatter and sudden bangs are much harder: they're higher, and they change all the time. Luckily, those are exactly the sounds the cushions block well.",
 "17_adapt": "There's one more problem: everyone's head is different. Glasses, hair, or a loose fit change the seal, and that changes how sound travels from the speaker to your ear. Many designs measure that path and keep tuning their filters while you wear them. These are called adaptive filters. Think of a mixing desk whose sliders keep moving themselves.",
 "18_transp": "Step six: tricks and limits. The same outside microphones can do the opposite job. In transparency mode, instead of cancelling the outside sound, the chip plays it through the speaker on purpose, so you can hear a train announcement or a friend's voice without taking the headphones off. Same hardware. Different maths.",
 "19_wind": "Wind is a real problem. When wind swirls over the outside microphone, it makes a loud rumble right at the mic. But much of that isn't a sound wave heading for your ear. So if the headphones try to cancel it, they can actually add noise. That's why many models turn down the outside mic, or offer a wind mode.",
 "20_db": "So how much quieter does it get? We measure that in decibels. Every ten decibels less means a tenth of the sound power. Twenty decibels less is one hundredth. It's never perfect silence. And some people notice a slight feeling of pressure in their ears. The headphones aren't changing the air pressure: it's just how strongly reduced low sound can feel.",
 "21_recap": "Right, let's recap. Sound is tiny waves of air pressure. Cushions block the high sounds. For the low ones, the headphones add anti-noise: the opposite wave. An outside mic gives early warning, an inside mic checks the result, and a fast chip does the maths. Delay matters, so lows cancel best. And fit, wind and transparency make it all a bit more clever.",
 "22_end": "Next episode: how does a chatbot actually pick the next word? Thanks for watching, and subscribe, so you don't miss it.",
}
OUTPUT = "how_noise_cancelling_works_ep20_narrated.mp4"


def render(name, fn, dur): S.render_to("ep20", name, fn, dur)


if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(S.preview("ep20", SCENES))
