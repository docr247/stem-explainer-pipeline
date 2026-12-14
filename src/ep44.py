"""Tech 101, episode 44: How does a cochlear implant let a deaf person hear?  (chalk style, what-happens-if)

Follow one spoken word, "hello", from the air to the brain of someone with a cochlear implant.
Chapters: 1 the normal ear (eardrum, three small bones, the cochlea as a coiled piano: high pitches near the base,
low near the tip; inner hair cells turn movement into nerve signals; when they're lost, louder doesn't help),
2 the parts (outside: microphone, sound processor, coil held on by a magnet; inside: receiver-stimulator,
electrode array), 3 the processor (split into frequency bands, keep each band's loudness envelope, pick the strongest
bands, squeeze loudness into a narrow electrical range), 4 through the skin (radio link carries power and data; no
battery inside), 5 into the cochlea (contacts along the cochlea, base = high; charge-balanced pulses that take turns;
current spread limits the number of truly separate channels), 6 to the brain (auditory nerve, switch-on and mapping,
learning, what it's good at and what's hard, who it helps).

Numbers are typical ranges or labelled examples: roughly 3.5 cm uncoiled length and about 2.5 turns; about 3,500
inner hair cells; about 30,000 auditory nerve fibres; about 12 to 22 electrode contacts depending on the design
(12 drawn, as an example); hundreds to a few thousand pulses per second per channel; switch-on a few weeks after
surgery. Band envelopes, the electrodogram and the loudness curve are illustrative.
No brands, logos or real products: generic sketches only.
"""
import math, sys
import style
from style import clamp, ease, prog, grow, mix
from ep4 import A, lerp, write, sketch_box, cross, tick
from ep20 import chalk, chalk_arrow, wave, mic

S = style.get("chalk")
W, H, FPS = S.W, S.H, S.FPS
VOICE, SPEED, LANG = S.VOICE, S.SPEED, S.LANG

HI, OK, BAD = S.HILITE, S.GOOD, S.BAD
SOUND = S.ACCENT                    # sound in the air: chalk blue
NERVE = (250, 170, 90)              # nerve signals: warm orange
DEV = S.EXTRA                       # the implant system: lilac
HIGHP, LOWP = (250, 140, 140), (126, 204, 240)   # high pitch = red-pink, low pitch = blue
DARK = mix(S.BG, (0, 0, 0), 0.18)
SKIN = (226, 196, 170)

N_DRAWN = 12                        # electrode contacts drawn (example; real designs have about 12 to 22)
BANDS = 8                           # bands drawn in the processor diagrams (illustrative)


def pitch_col(u):
    """u = 0 at the base (high pitch) .. 1 at the tip (low pitch)."""
    return mix(HIGHP, LOWP, clamp(u))


# ======================================================================= drawing helpers
def spiral_pts(cx, cy, r1, r0, turns=2.5, n=140, a0=math.pi, upto=1.0):
    """Cochlea seen from the side: an inward spiral from the base (outer, angle a0) to the tip (centre)."""
    out = []
    m = max(2, int(n * upto))
    for i in range(m + 1):
        u = i / n
        th = u * turns * 2 * math.pi
        r = r1 - (r1 - r0) * u
        out.append((cx + r * math.cos(a0 + th), cy + r * math.sin(a0 + th)))
    return out


def cochlea(d, cx, cy, r1, k, st=S, colour=False, width=None, r0=None, turns=2.5):
    """A coiled cochlea. colour=True paints the pitch map (base high, tip low)."""
    if k <= 0.01: return
    r0 = r0 if r0 is not None else r1 * 0.16
    width = width or max(10, int(r1 * 0.32))
    pts = spiral_pts(cx, cy, r1, r0, turns)
    shown = grow(pts, clamp(k))
    if colour:
        for i in range(len(shown) - 1):
            u = i / (len(pts) - 1)
            st.line(d, [shown[i], shown[i + 1]], mix(st.BG, pitch_col(u), 0.55), width)
    else:
        chalk(d, pts, mix(st.BG, st.LINE, 0.25), k, width, st)
    chalk(d, pts, st.LINE, k, 4, st)


def array_on_spiral(d, cx, cy, r1, k, st=S, ins=0.5, n=N_DRAWN, lead_from=None, r0=None, turns=2.5, glow=None, dot=9):
    """Electrode array threaded from the base along the spiral (ins = fraction of the spiral length)."""
    if k <= 0.01: return []
    r0 = r0 if r0 is not None else r1 * 0.16
    pts = spiral_pts(cx, cy, r1, r0, turns, upto=ins * clamp(k))
    if lead_from:
        chalk(d, [lead_from, pts[0]], DEV, 1.0, 6, st)
    chalk(d, pts, DEV, 1.0, 6, st)
    full = spiral_pts(cx, cy, r1, r0, turns, upto=ins)
    contacts = []
    for j in range(n):
        u = (j + 0.5) / n
        p = grow(full, u)[-1]
        contacts.append(p)
        if len(grow(full, u)) <= len(pts) + 1 and u <= clamp(k) + 1e-6:
            c = glow(j) if glow else st.TXT
            st.circle(d, p, dot, c, None, 3, 1.0)
    return contacts


def speech(u):
    """An invented "hello"-like waveform, u in 0..1 (two syllables)."""
    env = 0.25 * math.exp(-((u - 0.16) / 0.045) ** 2) + 0.95 * math.exp(-((u - 0.34) / 0.09) ** 2) \
        + 0.75 * math.exp(-((u - 0.68) / 0.12) ** 2)
    car = math.sin(2 * math.pi * 46 * u) + 0.55 * math.sin(2 * math.pi * 101 * u + 1.1) + 0.3 * math.sin(2 * math.pi * 173 * u + 0.4)
    return env * car / 1.85


# band 0 = lowest pitch .. BANDS-1 = highest. Envelopes of the invented "hello" (illustrative)
_SEGS = [  # centre, width, weights per band (low..high)
    (0.16, 0.045, [0.05, 0.05, 0.1, 0.15, 0.3, 0.55, 0.8, 0.7]),     # "h": breathy, high bands
    (0.34, 0.085, [0.55, 0.95, 0.8, 0.35, 0.6, 0.5, 0.25, 0.1]),     # "e"
    (0.52, 0.04, [0.7, 0.5, 0.2, 0.1, 0.1, 0.05, 0.03, 0.02]),       # "l"
    (0.70, 0.11, [0.85, 0.75, 0.45, 0.2, 0.1, 0.08, 0.05, 0.03]),    # "o"
]


def band_env(b, u):
    return min(1.0, sum(wts[b] * math.exp(-((u - c) / w) ** 2) for c, w, wts in _SEGS))


def sound_waves(d, x, y, t, k, col=None, n=3, r0=30, gap=34, st=S, spread=50):
    """Arcs moving to the right (sound travelling)."""
    if k <= 0.01: return
    col = col or SOUND
    for i in range(n):
        r = r0 + ((i * gap + t * 60) % (n * gap))
        a = math.radians(spread)
        pts = [(x + r * math.cos(v), y + r * math.sin(v)) for v in [-a + 2 * a * j / 12 for j in range(13)]]
        chalk(d, pts, col, k * (1 - 0.6 * (r - r0) / (n * gap)), 4, st)


def ear_section(d, x, y, s, k, st=S, t=0.0, labels=True, kc=None, colour=False, nerve_k=None):
    """Cross-section of the ear, left to right: outer ear, canal, eardrum, three small bones, cochlea, nerve."""
    if k <= 0.01: return
    kc = k if kc is None else kc
    # outer ear flap
    pin = [(x + 40 * s + 70 * s * math.cos(math.radians(a)), y + 130 * s * math.sin(math.radians(a))) for a in range(100, 261, 10)]
    chalk(d, pin, st.LINE, k, 6, st)
    # canal
    chalk(d, [(x + 40 * s, y - 34 * s), (x + 230 * s, y - 30 * s)], st.LINE, k, 5, st)
    chalk(d, [(x + 40 * s, y + 34 * s), (x + 230 * s, y + 30 * s)], st.LINE, k, 5, st)
    # eardrum
    ke = (k - 0.3) / 0.7
    chalk(d, [(x + 236 * s, y - 46 * s), (x + 248 * s, y), (x + 236 * s, y + 46 * s)], HI, ke, 6, st)
    # three small bones (a chain of blobs)
    kb = (k - 0.45) / 0.55
    for i, (bx, by, r) in enumerate(((272, -14, 15), (312, -24, 12), (350, -10, 10))):
        st.circle(d, (x + bx * s, y + by * s), r * s, mix(st.BG, st.LINE, 0.35), st.LINE, 3, kb)
    chalk(d, [(x + 252 * s, y), (x + 272 * s, y - 14 * s), (x + 312 * s, y - 24 * s), (x + 350 * s, y - 10 * s), (x + 372 * s, y)], st.LINE, kb, 3, st)
    # cochlea
    cochlea(d, x + 470 * s, y + 10 * s, 95 * s, (kc - 0.5) / 0.5, st, colour=colour)
    # nerve
    kn = (kc - 0.7) / 0.3 if nerve_k is None else nerve_k
    for j in (-10, 0, 10):
        chalk(d, [(x + 470 * s, y + (10 + j) * s), (x + 600 * s, y + (j * 2.2 - 20) * s), (x + 690 * s, y + (j * 3 - 50) * s)], NERVE, kn, 4, st)
    if labels:
        lk = (k - 0.6) / 0.4
        write(d, (x + 40 * s, y + 175 * s), "outer ear", int(26 * s), st.DIM, lk, "Bold", "mm", st=st)
        write(d, (x + 245 * s, y + 90 * s), "eardrum", int(26 * s), HI, lk, "Bold", "mm", st=st)
        write(d, (x + 312 * s, y - 70 * s), "3 tiny bones", int(26 * s), st.TXT, lk, "Bold", "mm", st=st)
        write(d, (x + 470 * s, y + 150 * s), "cochlea", int(30 * s), st.TXT, (kc - 0.6) / 0.4, "Bold", "mm", st=st)
        write(d, (x + 700 * s, y - 85 * s), "hearing nerve", int(26 * s), NERVE, (kn - 0.3) / 0.7, "Bold", "mm", st=st)


def hair_cell(d, x, y, k, st=S, bend=0.0, dead=False, fire=0.0, s=1.0):
    """One inner hair cell: a rounded body with a tuft of stiff 'hairs' on top; fire = nerve flash."""
    if k <= 0.01: return
    col = st.DIM if dead else OK
    if dead:
        sketch_box(d, (x - 22 * s, y - 20 * s, x + 22 * s, y + 40 * s), col, k, int(10 * s), 3, st=st)
        for j in (-1, 0, 1):
            chalk(d, [(x + j * 10 * s, y - 20 * s), (x + j * 10 * s + 16 * s, y - 26 * s)], col, k, 3, st)
        return
    sketch_box(d, (x - 22 * s, y - 40 * s, x + 22 * s, y + 40 * s), col, k, int(14 * s), 4,
               fill=mix(st.BG, OK, 0.18 + 0.4 * fire), st=st)
    for j in (-1, 0, 1):
        bx = x + j * 10 * s
        chalk(d, [(bx, y - 40 * s), (bx + bend * 18 * s, y - 72 * s - j * 6 * s)], col, k, 4, st)


def spikes(d, x0, y, w, t, k, col=None, rate=3.0, st=S, h=34, seed=0, on=True):
    """A nerve line with spikes scrolling to the right."""
    if k <= 0.01: return
    col = col or NERVE
    pts = [(x0, y)]
    if on:
        n = 6
        for i in range(n):
            u = ((i / n) + t * rate * 0.08 + seed * 0.13) % 1.0
            sx = x0 + 20 + u * (w - 60)
            pts += [(sx, y), (sx + 6, y - h), (sx + 12, y + h * 0.4), (sx + 18, y)]
        pts.sort(key=lambda p: p[0])
    pts.append((x0 + w, y))
    chalk(d, pts, col, k, 4, st)


def head_side(d, cx, cy, s, k, st=S, device=True, kd=None, inside=False):
    """A generic head seen from the side (facing left), with an implant system behind the ear."""
    if k <= 0.01: return
    pts = [(cx + 200 * s * math.cos(a), cy + 215 * s * math.sin(a)) for a in [math.radians(v) for v in range(185, 401, 8)]]
    chalk(d, pts, st.LINE, k, 6, st)
    face = [(cx - 199 * s, cy - 20 * s), (cx - 215 * s, cy + 30 * s), (cx - 245 * s, cy + 70 * s), (cx - 215 * s, cy + 90 * s),
            (cx - 220 * s, cy + 130 * s), (cx - 205 * s, cy + 160 * s), (cx - 180 * s, cy + 215 * s), (cx - 90 * s, cy + 240 * s),
            (cx - 40 * s, cy + 200 * s), (cx - 30 * s, cy + 320 * s)]
    chalk(d, face, st.LINE, k, 6, st)
    chalk(d, [(cx + 150 * s, cy + 140 * s), (cx + 110 * s, cy + 320 * s)], st.LINE, k, 6, st)
    # ear
    ex, ey = cx + 30 * s, cy + 40 * s
    e = [(ex + 34 * s * math.cos(math.radians(a)), ey + 58 * s * math.sin(math.radians(a))) for a in range(-110, 160, 15)]
    chalk(d, e, st.LINE, k, 5, st)
    if not device: return
    kd = k if kd is None else kd
    # sound processor hooked behind the ear
    bean = [(ex + 50 * s + 26 * s * math.cos(math.radians(a)), ey + 10 * s + 62 * s * math.sin(math.radians(a))) for a in range(0, 361, 20)]
    if kd > 0.01:
        d.polygon(bean, fill=st.fade(mix(st.BG, DEV, 0.45), kd))
    chalk(d, bean, DEV, kd, 4, st)
    # coil on the side of the head
    kc = (kd - 0.3) / 0.7
    st.circle(d, (ex + 120 * s, ey - 110 * s), 36 * s, mix(st.BG, DEV, 0.45), DEV, 4, kc)
    st.circle(d, (ex + 120 * s, ey - 110 * s), 12 * s, DEV, None, 3, kc)
    chalk(d, [(ex + 60 * s, ey - 46 * s), (ex + 80 * s, ey - 90 * s), (ex + 92 * s, ey - 100 * s)], DEV, kc, 3, st)
    if inside:
        ki = (kd - 0.5) / 0.5
        # implant under the skin (dashed outline) and its lead down to a small cochlea
        for j in range(10):
            a0, a1 = math.radians(j * 36), math.radians(j * 36 + 18)
            chalk(d, [(ex + 120 * s + 48 * s * math.cos(a0), ey - 110 * s + 48 * s * math.sin(a0)),
                      (ex + 120 * s + 48 * s * math.cos(a1), ey - 110 * s + 48 * s * math.sin(a1))], HI, ki, 3, st)
        cochlea(d, ex - 40 * s, ey + 10 * s, 26 * s, ki, st, width=int(8 * s))
        chalk(d, [(ex + 100 * s, ey - 80 * s), (ex + 20 * s, ey - 40 * s), (ex - 60 * s, ey + 10 * s)], HI, ki, 3, st)


def pulse_train(d, x0, y, w, period, offset, amp, col, k, pw=10, st=S, gain=None, width=4):
    """Biphasic pulses: up for pw, down for pw, zero net charge. gain(u) scales each pulse (0..1)."""
    if k <= 0.01: return
    pts = [(x0, y)]
    x = x0 + offset
    while x + 2 * pw < x0 + w * clamp(k):
        g = gain((x - x0) / w) if gain else 1.0
        a = amp * g
        if a > 2:
            pts += [(x, y), (x, y - a), (x + pw, y - a), (x + pw, y + a), (x + 2 * pw, y + a), (x + 2 * pw, y)]
        x += period
    pts.append((x0 + w * clamp(k), y))
    st.line(d, pts, col, width, 1.0)


def blob(d, cx, cy, rx, ry, col, k, st=S, alpha=0.35):
    if k <= 0.01: return
    d.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=st.fade(mix(st.BG, col, alpha), k))


# ======================================================================= hook + cover
def s_hook(d, t, dur):
    S.chrome(d, "", "", "A cochlear implant doesn't make sound louder. It turns sound into electric pulses for the hearing nerve.", t, dur)
    k = A(t, dur, 0.0, 0.18)
    head_side(d, 1280, 420, 1.15, k, kd=A(t, dur, 0.2, 0.4), inside=False)
    # someone says hello: the word drifts towards the head
    kw = A(t, dur, 0.05, 0.2)
    write(d, (330, 380), "\"hello\"", 76, SOUND, kw, "Bold", "mm")
    sound_waves(d, 520, 440, t, kw, n=4, r0=40, gap=50)
    kn = A(t, dur, 0.5, 0.7)
    write(d, (400, 600), "no sound made louder", 40, BAD, kn, "Bold", "mm")
    write(d, (400, 670), "just tiny electric pulses", 40, HI, A(t, dur, 0.62, 0.8), "Bold", "mm")
    # pulses flicker on the coil
    if A(t, dur, 0.6, 0.62) > 0.5:
        pulse_train(d, 260, 760, 300, 40, (t * 120) % 40, 26, DEV, 1.0, 8)


def s_cover(d, t, dur):
    S.chrome(d, "", "Follow one word", "We'll follow one word, \"hello\", from the air to the brain. Six stops on the way.", t, dur)
    stops = [("1", "the ear", "and what breaks"), ("2", "the parts", "outside and in"), ("3", "the processor", "sound to bands"),
             ("4", "the skin", "power by radio"), ("5", "the cochlea", "a row of contacts"), ("6", "the brain", "learning to hear")]
    for i, (n, a, b) in enumerate(stops):
        kk = A(t, dur, 0.06 + i * 0.11, 0.2 + i * 0.11)
        col, row = i % 3, i // 3
        x, y = 150 + col * 560, 280 + row * 280
        sketch_box(d, (x, y, x + 500, y + 230), [SOUND, DEV, HI, DEV, NERVE, OK][i], kk)
        write(d, (x + 50, y + 70), n, 60, HI, (kk - 0.2) / 0.8, "Bold", "mm")
        write(d, (x + 100, y + 80), a, 44, S.TXT, (kk - 0.3) / 0.7, "Bold", "lm")
        write(d, (x + 100, y + 150), b, 32, S.DIM, (kk - 0.45) / 0.55, "Regular", "lm")
        if i < 5 and col < 2:
            chalk_arrow(d, (x + 505, y + 115), (x + 555, y + 115), S.DIM, (kk - 0.6) / 0.4, 4)


# ======================================================================= chapter 1: the normal ear
def s_normal(d, t, dur):
    S.chrome(d, "STEP 1 · THE EAR", "How hearing normally works", "Sound shakes the eardrum. Three tiny bones pass it on to the cochlea: a fluid-filled spiral, like a snail shell.", t, dur)
    k = A(t, dur, 0.03, 0.35)
    ear_section(d, 300, 560, 1.45, k, t=t, kc=A(t, dur, 0.3, 0.65))
    sound_waves(d, 150, 560, t, A(t, dur, 0.05, 0.2), n=3, r0=20, gap=36)
    # a little vibration marker travelling through the chain
    u = A(t, dur, 0.35, 0.75)
    if 0.01 < u < 0.99:
        path = [(300, 560), (300 + 248 * 1.45, 560), (300 + 372 * 1.45, 560), (300 + 470 * 1.45 - 138, 575)]
        S.circle(d, grow(path, u)[-1], 14, HI, None, 3, 1.0)
    S.pill(d, (1500, 330), "a sketch, not to scale", 24, S.DIM, A(t, dur, 0.75, 0.85))


def s_piano(d, t, dur):
    S.chrome(d, "STEP 1 · THE EAR", "A piano, rolled up", "Unrolled, the cochlea is a few centimetres long. High pitches shake it near the entrance, low pitches near the tip.", t, dur)
    k = A(t, dur, 0.03, 0.22)
    cochlea(d, 330, 520, 170, k, colour=True)
    write(d, (330, 760), "coiled: about 2.5 turns", 28, S.DIM, (k - 0.6) / 0.4, "Regular", "mm")
    # unrolled strip: tapering, pitch-coloured
    ku = A(t, dur, 0.25, 0.5)
    x0, x1, ym = 640, 1780, 470
    n = 60
    for i in range(int(n * ku)):
        u0, u1 = i / n, (i + 1) / n
        h0 = 28 + 34 * u0
        d.polygon([(x0 + (x1 - x0) * u0, ym - h0), (x0 + (x1 - x0) * u1, ym - h0), (x0 + (x1 - x0) * u1, ym + h0), (x0 + (x1 - x0) * u0, ym + h0)],
                  fill=S.fade(mix(S.BG, pitch_col(u0), 0.55), 1.0))
    chalk(d, [(x0, ym - 28), (x1, ym - 62)], S.LINE, ku, 4)
    chalk(d, [(x0, ym + 28), (x1, ym + 62)], S.LINE, ku, 4)
    write(d, (x0, ym - 110), "entrance (base)", 30, HIGHP, ku, "Bold", "lm")
    write(d, (x1, ym - 110), "tip", 30, LOWP, ku, "Bold", "rm")
    write(d, ((x0 + x1) / 2, ym - 110), "unrolled: roughly 3.5 cm", 28, S.DIM, (ku - 0.6) / 0.4, "Regular", "mm")
    # three tones, each peaking at its own place
    tones = [("high note", 0.1, 22), ("middle", 0.5, 9), ("low note", 0.88, 4)]
    for i, (lab, pos, cyc) in enumerate(tones):
        kk = A(t, dur, 0.5 + i * 0.13, 0.62 + i * 0.13)
        if kk <= 0.01: continue
        px = x0 + (x1 - x0) * pos
        wave(d, px - 90, 690, 180, 26, cyc * 0.5, t * 6, pitch_col(pos), kk, 4)
        write(d, (px, 750), lab, 30, pitch_col(pos), kk, "Bold", "mm")
        chalk_arrow(d, (px, 650), (px, ym + 50), pitch_col(pos), kk, 4)
        S.circle(d, (px, ym), 16 + 4 * math.sin(t * 10), HI, None, 3, kk)


def s_haircells(d, t, dur):
    S.chrome(d, "STEP 1 · THE EAR", "Hair cells: the real microphones", "About 3,500 inner hair cells line each cochlea. When they bend, they set off signals in the hearing nerve.", t, dur)
    k = A(t, dur, 0.03, 0.2)
    chalk(d, [(160, 560), (1100, 560)], S.LINE, k, 6)
    write(d, (630, 790), "the membrane (white line) vibrates", 26, S.DIM, k, "Regular", "mm")
    bend = math.sin(t * 7) * A(t, dur, 0.25, 0.35)
    for i in range(8):
        x = 220 + i * 115
        hair_cell(d, x, 500, (k - i * 0.04) / 0.7, bend=bend, fire=max(0, bend))
        chalk(d, [(x, 540), (x, 680), (x + 40, 720), (1180, 720 + (i - 3.5) * 6)], NERVE, A(t, dur, 0.35, 0.55), 3)
    write(d, (630, 330), "bend", 34, HI, A(t, dur, 0.25, 0.35), "Bold", "mm")
    chalk_arrow(d, (560, 360), (700, 360), HI, A(t, dur, 0.25, 0.35), 4)
    spikes(d, 1200, 720, 520, t, A(t, dur, 0.5, 0.65))
    write(d, (1460, 640), "nerve signals", 34, NERVE, A(t, dur, 0.5, 0.65), "Bold", "mm")
    S.pill(d, (1460, 400), "about 3,500 inner hair cells", 28, OK, A(t, dur, 0.65, 0.78))
    S.pill(d, (1460, 480), "they don't grow back", 28, BAD, A(t, dur, 0.78, 0.9))


def s_aid(d, t, dur):
    S.chrome(d, "STEP 1 · THE EAR", "Why louder doesn't help", "A hearing aid makes sound louder for the hair cells that are left. If most are gone, an implant skips them.", t, dur)
    k = A(t, dur, 0.03, 0.2)
    # left: hearing aid -> louder sound -> dead hair cells -> nothing
    sketch_box(d, (120, 260, 900, 820), S.LINE, k)
    write(d, (510, 310), "hearing aid", 38, SOUND, k, "Bold", "mm")
    write(d, (510, 360), "louder sound", 30, S.DIM, k, "Regular", "mm")
    ka = A(t, dur, 0.15, 0.35)
    sound_waves(d, 200, 520, t, ka, n=4, r0=20, gap=40, spread=40)
    write(d, (260, 430), "LOUDER", 34, SOUND, ka, "Bold", "mm")
    for i in range(4):
        hair_cell(d, 480 + i * 95, 560, ka, dead=(i != 2))
    chalk(d, [(430, 620), (860, 620)], S.LINE, ka, 4)
    write(d, (650, 720), "few hair cells left:", 30, BAD, A(t, dur, 0.35, 0.45), "Bold", "mm")
    write(d, (650, 765), "little gets through", 30, BAD, A(t, dur, 0.38, 0.48), "Bold", "mm")
    # right: implant skips the hair cells
    kb = A(t, dur, 0.5, 0.65)
    sketch_box(d, (1020, 260, 1800, 820), DEV, kb)
    write(d, (1410, 310), "cochlear implant", 38, DEV, kb, "Bold", "mm")
    write(d, (1410, 360), "skips the hair cells", 30, S.DIM, kb, "Regular", "mm")
    for i in range(4):
        hair_cell(d, 1110 + i * 95, 560, kb, dead=True)
    chalk(d, [(1060, 620), (1490, 620)], S.LINE, kb, 4)
    kc = A(t, dur, 0.62, 0.8)
    chalk(d, [(1090, 680), (1600, 680)], DEV, kc, 7)
    for j in range(4):
        S.circle(d, (1150 + j * 110, 680), 9, HI, None, 3, kc)
    chalk_arrow(d, (1600, 680), (1700, 600), DEV, kc, 5)
    write(d, (1700, 560), "nerve", 32, NERVE, (kc - 0.5) / 0.5, "Bold", "mm")
    spikes(d, 1560, 760, 220, t, (kc - 0.6) / 0.4, h=20)


# ======================================================================= chapter 2: the parts
def s_parts(d, t, dur):
    S.chrome(d, "STEP 2 · THE PARTS", "Outside and inside", "Outside: a microphone and sound processor, and a coil held on by a magnet. Inside: a receiver and an electrode array.", t, dur)
    k = A(t, dur, 0.02, 0.2)
    head_side(d, 640, 500, 1.0, k, kd=A(t, dur, 0.15, 0.4), inside=A(t, dur, 0.5, 0.52) > 0.5)
    rows_out = [("microphone", "picks up the sound"), ("sound processor", "behind the ear"), ("coil + magnet", "sits on the skin")]
    rows_in = [("receiver-stimulator", "under the skin"), ("electrode array", "inside the cochlea")]
    write(d, (1150, 290), "OUTSIDE", 34, DEV, A(t, dur, 0.15, 0.25), "Bold", "lm")
    for i, (a, b) in enumerate(rows_out):
        kk = A(t, dur, 0.18 + i * 0.09, 0.28 + i * 0.09)
        y = 350 + i * 85
        write(d, (1150, y), "• " + a, 34, S.TXT, kk, "Bold", "lm")
        write(d, (1520, y), b, 28, S.DIM, kk, "Regular", "lm")
    write(d, (1150, 640), "INSIDE", 34, HI, A(t, dur, 0.5, 0.6), "Bold", "lm")
    for i, (a, b) in enumerate(rows_in):
        kk = A(t, dur, 0.55 + i * 0.1, 0.65 + i * 0.1)
        y = 700 + i * 80
        write(d, (1150, y), "• " + a, 34, S.TXT, kk, "Bold", "lm")
        write(d, (1520, y), b, 28, S.DIM, kk, "Regular", "lm")
    S.pill(d, (420, 820), "generic sketch: designs vary", 24, S.DIM, A(t, dur, 0.8, 0.9))


# ======================================================================= chapter 3: the processor
def s_split(d, t, dur):
    S.chrome(d, "STEP 3 · THE PROCESSOR", "Split \"hello\" into bands", "The processor splits the sound into frequency bands, from low to high. One band for each electrode.", t, dur)
    k = A(t, dur, 0.03, 0.25)
    mic(d, (170, 520), k, SOUND, s=1.6)
    # waveform
    sketch_box(d, (240, 400, 760, 640), SOUND, k, 14, 4)
    write(d, (500, 370), "\"hello\" (invented example)", 26, S.DIM, k, "Regular", "mm")
    n = 260
    pts = [(260 + 480 * i / n, 520 - 95 * speech(i / n)) for i in range(n + 1)]
    chalk(d, pts, SOUND, A(t, dur, 0.1, 0.35), 3)
    # fan out into bands
    kf = A(t, dur, 0.35, 0.6)
    for b in range(BANDS):
        y = 300 + (BANDS - 1 - b) * 70
        u = 1 - b / (BANDS - 1)
        col = pitch_col(u)
        chalk_arrow(d, (770, 520), (960, y + 25), mix(S.BG, col, 0.8), (kf - b * 0.03) / 0.7, 3)
        sketch_box(d, (970, y, 1240, y + 52), col, (kf - b * 0.04) / 0.7, 10, 3)
        lo = int(250 * (2 ** (b * 4.0 / (BANDS - 1))))
        write(d, (1105, y + 26), f"band {b + 1}", 26, col, (kf - b * 0.04) / 0.7, "Bold", "mm")
        kw = A(t, dur, 0.55, 0.85)
        wave(d, 1280, y + 26, 300, 18, 2 + b * 1.6, t * (3 + b), col, (kw - b * 0.02) / 0.8, 3)
    write(d, (1630, 300), "high", 30, HIGHP, kf, "Bold", "lm")
    write(d, (1630, 300 + (BANDS - 1) * 70 + 26), "low", 30, LOWP, kf, "Bold", "lm")
    S.pill(d, (500, 760), "8 bands shown; real ones: about 12 to 22", 24, S.DIM, A(t, dur, 0.75, 0.85))


def s_envelope(d, t, dur):
    S.chrome(d, "STEP 3 · THE PROCESSOR", "Keep the loudness, drop the wiggles", "In each band it keeps only how loud that band is, moment by moment: its envelope. The fine wiggles are thrown away.", t, dur)
    k = A(t, dur, 0.03, 0.2)
    x0, w = 220, 620
    ym = 520
    # one band: fast wiggle with its envelope traced over the top
    sketch_box(d, (160, 300, 900, 760), HI, k, 14, 4)
    write(d, (530, 340), "one band, close up", 28, S.DIM, k, "Regular", "mm")
    b = 5
    n = 300
    kw = A(t, dur, 0.1, 0.35)
    pts = [(x0 + w * i / n, ym - 150 * band_env(b, i / n) * math.sin(2 * math.pi * 38 * i / n)) for i in range(n + 1)]
    chalk(d, pts, mix(S.BG, S.TXT, 0.6), kw, 2)
    ke = A(t, dur, 0.35, 0.6)
    env = [(x0 + w * i / 80, ym - 150 * band_env(b, i / 80)) for i in range(81)]
    chalk(d, env, HI, ke, 7)
    write(d, (530, 720), "envelope = how loud, over time", 30, HI, (ke - 0.5) / 0.5, "Bold", "mm")
    # all bands as envelopes
    ka = A(t, dur, 0.55, 0.85)
    write(d, (1400, 290), "every band's envelope", 30, S.TXT, ka, "Bold", "mm")
    for b in range(BANDS):
        y = 380 + (BANDS - 1 - b) * 62
        col = pitch_col(1 - b / (BANDS - 1))
        e = [(1060 + 680 * i / 60, y - 46 * band_env(b, i / 60)) for i in range(61)]
        chalk(d, [(1060, y), (1740, y)], mix(S.BG, S.DIM, 0.5), ka, 2)
        chalk(d, e, col, (ka - b * 0.03) / 0.8, 4)
    write(d, (1060, 860 - 20), "\"h\"   \"e\"     \"l\"     \"o\"", 28, S.DIM, (ka - 0.6) / 0.4, "Bold", "lm")
    S.pill(d, (1600, 260), "illustrative", 22, S.DIM, ka)


def s_pick(d, t, dur):
    S.chrome(d, "STEP 3 · THE PROCESSOR", "A map of pulses", "Each column is a moment, each row an electrode. Some designs stimulate only the strongest few bands at each moment.", t, dur)
    k = A(t, dur, 0.03, 0.25)
    cols, rows = 30, BANDS
    x0, y0, cw, ch = 300, 280, 42, 58
    sketch_box(d, (x0 - 6, y0 - 6, x0 + cols * cw + 6, y0 + rows * ch + 6), S.LINE, k, 8, 3)
    picked = A(t, dur, 0.55, 0.65) > 0.5
    shown = int(cols * A(t, dur, 0.08, 0.5))
    for c in range(cols):
        u = (c + 0.5) / cols
        vals = [band_env(b, u) for b in range(rows)]
        top = sorted(range(rows), key=lambda b: -vals[b])[:4]
        for b in range(rows):
            y = y0 + (rows - 1 - b) * ch
            x = x0 + c * cw
            v = vals[b]
            if picked and b not in top: v *= 0.08
            if c < shown:
                d.rectangle((x + 3, y + 3, x + cw - 3, y + ch - 3), fill=S.fade(mix(S.BG, pitch_col(1 - b / (rows - 1)), 0.1 + 0.85 * v), 1.0))
    write(d, (x0 - 20, y0 + 20), "high", 26, HIGHP, k, "Bold", "rm")
    write(d, (x0 - 20, y0 + rows * ch - 20), "low", 26, LOWP, k, "Bold", "rm")
    write(d, (x0 + cols * cw / 2, y0 + rows * ch + 40), "time", 28, S.DIM, k, "Regular", "mm")
    kp = A(t, dur, 0.6, 0.75)
    sketch_box(d, (1630, 330, 1840, 640), HI, kp, 14, 4)
    write(d, (1735, 390), "keep", 30, HI, kp, "Bold", "mm")
    write(d, (1735, 440), "the top 4", 30, HI, kp, "Bold", "mm")
    write(d, (1735, 500), "of 8 each", 30, HI, kp, "Bold", "mm")
    write(d, (1735, 550), "moment", 30, HI, kp, "Bold", "mm")
    S.pill(d, (1735, 720), "example", 24, S.DIM, kp)


def s_squeeze(d, t, dur):
    S.chrome(d, "STEP 3 · THE PROCESSOR", "Squeeze the loudness", "Sound spans a huge range of loudness. Electric current has a narrow one, from just heard to too loud. So it's squeezed.", t, dur)
    k = A(t, dur, 0.03, 0.2)
    # left bar: sound loudness (tall), right bar: current (short); curve maps between them
    sketch_box(d, (260, 270, 360, 830), SOUND, k, 12, 4)
    write(d, (310, 250), "sound", 32, SOUND, k, "Bold", "mm")
    for i, lab in enumerate(("whisper", "talking", "shouting")):
        y = 790 - i * 230
        write(d, (240, y), lab, 26, S.DIM, (k - 0.4) / 0.6, "Regular", "rm")
        chalk(d, [(260, y), (280, y)], S.DIM, k, 3)
    kc = A(t, dur, 0.4, 0.55)
    sketch_box(d, (1460, 470, 1560, 650), NERVE, kc, 12, 4)
    write(d, (1510, 440), "current", 32, NERVE, kc, "Bold", "mm")
    write(d, (1590, 640), "just heard", 26, S.DIM, kc, "Regular", "lm")
    write(d, (1590, 480), "loud but comfy", 26, S.DIM, kc, "Regular", "lm")
    # mapping lines
    km = A(t, dur, 0.5, 0.8)
    for i in range(9):
        u = i / 8
        ys = 820 - 540 * u
        yc = 640 - 160 * (math.log1p(9 * u) / math.log(10))
        chalk(d, [(370, ys), (900, ys + (yc - ys) * 0.3), (1450, yc)], mix(S.BG, HI, 0.5 + 0.5 * u), (km - u * 0.2) / 0.8, 3)
    write(d, (900, 330), "big range in", 34, S.TXT, (km - 0.3) / 0.7, "Bold", "mm")
    write(d, (900, 380), "small range out", 34, HI, (km - 0.4) / 0.6, "Bold", "mm")
    S.pill(d, (900, 830), "illustrative, not to scale", 24, S.DIM, A(t, dur, 0.82, 0.9))


# ======================================================================= chapter 4: through the skin
def s_skin(d, t, dur):
    S.chrome(d, "STEP 4 · THROUGH THE SKIN", "No wires through the skin", "The outside coil sends power and data by radio through the skin. Magnets hold it in place. There's no battery inside.", t, dur)
    k = A(t, dur, 0.03, 0.2)
    # layers: outside / skin / bone
    d.rectangle((120, 520, 1800, 580), fill=S.fade(mix(S.BG, SKIN, 0.35), k))
    write(d, (1790, 550), "skin", 30, SKIN, k, "Bold", "rm")
    d.rectangle((120, 720, 1800, 800), fill=S.fade(mix(S.BG, S.LINE, 0.18), k))
    write(d, (1790, 760), "skull bone", 28, S.DIM, k, "Regular", "rm")
    write(d, (240, 340), "OUTSIDE", 30, DEV, k, "Bold", "mm")
    write(d, (240, 650), "INSIDE", 30, HI, k, "Bold", "mm")
    # outside coil + magnet
    kc = A(t, dur, 0.12, 0.3)
    sketch_box(d, (620, 400, 1000, 500), DEV, kc, 30, 5, fill=mix(S.BG, DEV, 0.3))
    write(d, (810, 450), "coil", 34, S.TXT, kc, "Bold", "mm")
    d.rectangle((775, 380, 845, 400), fill=S.fade(BAD, kc))
    # inside receiver + magnet
    ki = A(t, dur, 0.25, 0.42)
    sketch_box(d, (600, 600, 1020, 700), HI, ki, 30, 5, fill=mix(S.BG, HI, 0.2))
    write(d, (810, 650), "receiver", 34, S.TXT, ki, "Bold", "mm")
    d.rectangle((775, 700, 845, 716), fill=S.fade(BAD, ki))
    write(d, (1060, 670), "magnets hold it on", 28, BAD, A(t, dur, 0.4, 0.5), "Bold", "lm")
    # radio waves crossing
    kr = A(t, dur, 0.45, 0.6)
    for i in range(3):
        yy = 510 + ((i * 30 + t * 50) % 90)
        chalk(d, [(700, yy), (760, yy + 4), (860, yy + 4), (920, yy)], SOUND, kr, 3)
    write(d, (1290, 410), "radio link:", 32, SOUND, kr, "Bold", "lm")
    write(d, (1290, 470), "power  +  data", 36, HI, A(t, dur, 0.55, 0.7), "Bold", "lm")
    S.pill(d, (420, 840), "no battery inside", 30, OK, A(t, dur, 0.72, 0.85))


def s_stim(d, t, dur):
    S.chrome(d, "STEP 4 · THROUGH THE SKIN", "The receiver-stimulator", "Inside, a sealed chip decodes the instructions and drives a precise current on each electrode, one after another.", t, dur)
    k = A(t, dur, 0.03, 0.2)
    sketch_box(d, (160, 330, 640, 760), HI, k, 24, 5, fill=DARK)
    write(d, (400, 380), "sealed implant", 30, HI, k, "Bold", "mm")
    S.circle(d, (400, 520), 80, None, DEV, 4, k)
    write(d, (400, 520), "coil", 28, DEV, k, "Bold", "mm")
    sketch_box(d, (290, 640, 510, 720), S.LINE, (k - 0.3) / 0.7, 10, 3)
    write(d, (400, 680), "chip", 28, S.TXT, (k - 0.3) / 0.7, "Bold", "mm")
    kd = A(t, dur, 0.22, 0.4)
    write(d, (900, 330), "decode:", 32, S.TXT, kd, "Bold", "lm")
    write(d, (1060, 330), "\"electrode 7, this strong, now\"", 30, HI, kd, "Bold", "lm", mono=True)
    # lead out to 6 contacts, each with its own pulse line
    for j in range(6):
        y = 440 + j * 62
        kk = A(t, dur, 0.4 + j * 0.04, 0.52 + j * 0.04)
        chalk(d, [(640, 690), (760, y), (880, y)], DEV, kk, 3)
        S.circle(d, (900, y), 10, HI, None, 3, kk)
        write(d, (940, y), f"{j + 1}", 26, S.DIM, kk, "Bold", "lm")
        pulse_train(d, 990, y, 800, 132, 18 + j * 22, 20, pitch_col(j / 5), kk, 7)
    S.pill(d, (1390, 830), "each contact takes its turn", 26, OK, A(t, dur, 0.8, 0.9))


# ======================================================================= chapter 5: into the cochlea
def s_array(d, t, dur):
    S.chrome(d, "STEP 5 · INTO THE COCHLEA", "A row of contacts along the spiral", "The array is slid into the cochlea. Contacts near the entrance give high pitches, deeper ones give lower pitches.", t, dur)
    k = A(t, dur, 0.03, 0.2)
    cx, cy, r1 = 560, 540, 260
    cochlea(d, cx, cy, r1, k, colour=True)
    ka = A(t, dur, 0.25, 0.65)
    contacts = array_on_spiral(d, cx, cy, r1, ka, ins=0.5, lead_from=(150, 360),
                               glow=lambda j: pitch_col((j + 0.5) / N_DRAWN * 0.5), dot=11)
    write(d, (230, 330), "from the receiver", 26, DEV, ka, "Bold", "mm")
    kl = A(t, dur, 0.6, 0.75)
    if contacts:
        p0, pn = contacts[0], contacts[-1]
        chalk_arrow(d, (p0[0] - 120, p0[1] + 150), (p0[0] - 10, p0[1] + 20), HIGHP, kl, 4)
        write(d, (p0[0] - 120, p0[1] + 185), "entrance: high", 30, HIGHP, kl, "Bold", "mm")
    write(d, (1150, 330), "contact 1, near the entrance", 32, HIGHP, kl, "Bold", "lm")
    write(d, (1150, 380), "-> high-pitched sounds", 30, S.TXT, kl, "Bold", "lm")
    k2 = A(t, dur, 0.72, 0.85)
    write(d, (1150, 480), "deeper contacts", 32, LOWP, k2, "Bold", "lm")
    write(d, (1150, 530), "-> lower-pitched sounds", 30, S.TXT, k2, "Bold", "lm")
    write(d, (1150, 630), "the tip is often out of reach", 28, S.DIM, A(t, dur, 0.82, 0.92), "Bold", "lm")
    S.pill(d, (1400, 760), "12 drawn; designs have about 12 to 22", 24, S.DIM, A(t, dur, 0.8, 0.9))


def s_pulses(d, t, dur):
    S.chrome(d, "STEP 5 · INTO THE COCHLEA", "Pulses that take turns", "Each pulse pushes, then pulls, so no charge builds up. And the contacts take turns, so their fields don't blur together.", t, dur)
    k = A(t, dur, 0.03, 0.2)
    # one pulse, close up
    sketch_box(d, (140, 280, 720, 780), S.LINE, k, 14, 4)
    write(d, (430, 310), "one pulse, close up", 28, S.DIM, k, "Regular", "mm")
    kp = A(t, dur, 0.1, 0.35)
    ym = 540
    chalk(d, [(190, ym), (330, ym), (330, ym - 120), (430, ym - 120), (430, ym + 120), (530, ym + 120), (530, ym), (670, ym)], NERVE, kp, 6)
    if kp > 0.9:
        d.rectangle((334, ym - 116, 426, ym - 4), fill=S.fade(mix(S.BG, OK, 0.35), 1))
        d.rectangle((434, ym + 4, 526, ym + 116), fill=S.fade(mix(S.BG, BAD, 0.35), 1))
    write(d, (380, ym - 155), "push", 30, OK, A(t, dur, 0.3, 0.4), "Bold", "mm")
    write(d, (480, ym + 155), "pull", 30, BAD, A(t, dur, 0.32, 0.42), "Bold", "mm")
    write(d, (430, 745), "equal areas: no net charge", 26, HI, A(t, dur, 0.38, 0.48), "Bold", "mm")
    # interleaved timeline
    ki = A(t, dur, 0.45, 0.6)
    write(d, (1290, 300), "the contacts take turns", 32, S.TXT, ki, "Bold", "mm")
    for j in range(6):
        y = 380 + j * 72
        write(d, (860, y), f"{j + 1}", 26, S.DIM, ki, "Bold", "rm")
        g = (lambda jj: (lambda u: 0.35 + 0.65 * abs(math.sin(3 * u + jj))))(j)
        pulse_train(d, 880, y, 860, 120, 10 + j * 20, 22, pitch_col(j / 5), A(t, dur, 0.5 + j * 0.03, 0.85), 6, gain=g)
    S.pill(d, (1310, 830), "hundreds to a few thousand pulses a second, per contact", 24, S.DIM, A(t, dur, 0.82, 0.92))


def s_spread(d, t, dur):
    S.chrome(d, "STEP 5 · INTO THE COCHLEA", "The catch: current spreads", "Each contact excites a patch of nerve, and the patches overlap. So 20 contacts don't give 20 truly separate pitches.", t, dur)
    k = A(t, dur, 0.03, 0.2)
    # a straight row of nerve fibres
    for i in range(40):
        x = 200 + i * 38
        chalk(d, [(x, 470), (x, 760)], mix(S.BG, NERVE, 0.55), k, 3)
    write(d, (960, 800), "hearing-nerve fibres along the cochlea (unrolled)", 26, S.DIM, k, "Regular", "mm")
    ka = A(t, dur, 0.15, 0.3)
    chalk(d, [(160, 420), (1760, 420)], DEV, ka, 6)
    # ideal: narrow; real: wide overlapping blobs
    kb = A(t, dur, 0.35, 0.55)
    for j in range(8):
        x = 260 + j * 200
        S.circle(d, (x, 420), 11, HI, None, 3, ka)
        blob(d, x, 560, 150, 150, pitch_col(j / 7), kb, alpha=0.22)
    kc = A(t, dur, 0.55, 0.7)
    for j in range(8):
        x = 260 + j * 200
        S.circle(d, (x, 560), 120, None, pitch_col(j / 7), 3, kc)
    write(d, (960, 300), "neighbouring patches overlap", 36, BAD, kc, "Bold", "mm")
    S.pill(d, (960, 360), "studies suggest about 8 truly separate channels for many users", 24, S.DIM, A(t, dur, 0.75, 0.88))


# ======================================================================= chapter 6: to the brain
def s_brain(d, t, dur):
    S.chrome(d, "STEP 6 · TO THE BRAIN", "The nerve does the rest", "The pulses make nerve fibres fire. Those signals travel up through the brainstem to the hearing areas of the brain.", t, dur)
    k = A(t, dur, 0.03, 0.2)
    sc = 1.1 / 1.25
    T = lambda x, y: (760 + (x - 760) * sc, 510 + (y - 470) * sc)
    head_side(d, 760, 510, 1.1, k, device=False)
    kb = A(t, dur, 0.15, 0.3)
    br = [T(740 + 175 * math.cos(a), 400 + 120 * math.sin(a)) for a in [math.pi + i / 30 * math.pi for i in range(31)]]
    br += [T(915, 450), T(880, 500), T(700, 520), T(600, 470), T(565, 400)]
    chalk(d, br, S.DIM, kb, 4)
    cx, cy = T(790, 520)
    cochlea(d, cx, cy, 22, kb, width=8)
    path = [(cx + 10, cy), T(860, 520), T(880, 470), T(820, 420), T(720, 420)]
    kp = A(t, dur, 0.3, 0.6)
    chalk(d, path, NERVE, kp, 5)
    write(d, (1100, 600), "hearing nerve", 30, NERVE, kp, "Bold", "lm")
    write(d, (1100, 650), "about 30,000 fibres", 26, S.DIM, kp, "Regular", "lm")
    write(d, (1100, 510), "brainstem", 30, NERVE, A(t, dur, 0.45, 0.55), "Bold", "lm")
    kh = A(t, dur, 0.6, 0.75)
    hx, hy = T(720, 420)
    blob(d, hx, hy, 62, 36, HI, kh * (0.7 + 0.3 * math.sin(t * 6)), alpha=0.5)
    write(d, (1100, 400), "hearing areas: \"hello\"", 32, HI, kh, "Bold", "lm")
    for i in range(2):
        u = (t * 0.6 + i * 0.5) % 1.0
        if kp > 0.99:
            S.circle(d, grow(path, u)[-1], 10, NERVE, None, 3, 1.0)


def s_switchon(d, t, dur):
    S.chrome(d, "STEP 6 · TO THE BRAIN", "Switch-on and tuning", "Weeks after surgery it's switched on, and each electrode is set: the softest current heard, the loudest comfortable.", t, dur)
    k = A(t, dur, 0.03, 0.2)
    # a generic laptop with a bar chart of levels per electrode
    sketch_box(d, (180, 280, 1100, 760), S.LINE, k, 16, 5, fill=DARK)
    chalk(d, [(120, 790), (1160, 790)], S.LINE, k, 6)
    write(d, (640, 320), "fitting software (generic)", 26, S.DIM, k, "Regular", "mm")
    for j in range(N_DRAWN):
        x = 240 + j * 70
        kk = A(t, dur, 0.15 + j * 0.03, 0.3 + j * 0.03)
        lo = 640 - (40 + 25 * math.sin(j * 1.3 + 0.5) + j * 4)
        hi = lo - (120 + 30 * math.cos(j * 0.9))
        chalk(d, [(x, 700), (x, 360)], mix(S.BG, S.DIM, 0.5), kk, 2)
        chalk(d, [(x - 22, lo), (x + 22, lo)], OK, kk, 6)
        chalk(d, [(x - 22, hi), (x + 22, hi)], HI, kk, 6)
        if kk > 0.5:
            d.rectangle((x - 16, hi + 4, x + 16, lo - 4), fill=S.fade(mix(S.BG, pitch_col(j / 11), 0.35), 1))
        write(d, (x, 730), f"{j + 1}", 22, S.DIM, kk, "Bold", "mm")
    write(d, (1200, 380), "softest current", 32, OK, A(t, dur, 0.5, 0.6), "Bold", "lm")
    write(d, (1200, 425), "they can hear", 32, OK, A(t, dur, 0.5, 0.6), "Bold", "lm")
    write(d, (1200, 520), "loudest that's", 32, HI, A(t, dur, 0.6, 0.7), "Bold", "lm")
    write(d, (1200, 565), "still comfortable", 32, HI, A(t, dur, 0.6, 0.7), "Bold", "lm")
    S.pill(d, (1440, 690), "re-tuned at follow-up visits", 26, S.DIM, A(t, dur, 0.78, 0.88))


def s_learn(d, t, dur):
    S.chrome(d, "STEP 6 · TO THE BRAIN", "The brain learns to hear again", "At first, voices can sound robotic or beepy. Over weeks and months the brain adapts. Results vary a lot between people.", t, dur)
    k = A(t, dur, 0.03, 0.2)
    x0, y0, x1, y1 = 260, 300, 1100, 760
    chalk(d, [(x0, y0), (x0, y1), (x1, y1)], S.LINE, k, 5)
    write(d, (x1, y1 + 40), "weeks and months after switch-on", 28, S.DIM, k, "Regular", "rm")
    write(d, (x0 - 20, y0 + 20), "understanding", 28, S.DIM, k, "Regular", "rm")
    write(d, (x0 - 20, y0 + 60), "speech", 28, S.DIM, k, "Regular", "rm")
    kc = A(t, dur, 0.15, 0.6)
    pts = [(x0 + (x1 - x0) * i / 40, y1 - 20 - 380 * (1 - math.exp(-3.5 * i / 40))) for i in range(41)]
    chalk(d, pts, OK, kc, 7)
    write(d, (x0 + 120, y1 - 80), "\"robotic\"", 30, BAD, A(t, dur, 0.2, 0.3), "Bold", "lm")
    write(d, (x1 - 300, y0 + 20), "clearer", 30, OK, A(t, dur, 0.5, 0.6), "Bold", "lm")
    S.pill(d, (640, 262), "illustrative: results vary a lot", 24, S.DIM, A(t, dur, 0.55, 0.65))
    rows = [("speech in a quiet room", "often good", OK), ("speech in a noisy place", "harder", HI), ("music and pitch", "hardest", BAD)]
    for i, (a, b, col) in enumerate(rows):
        kk = A(t, dur, 0.6 + i * 0.1, 0.72 + i * 0.1)
        y = 360 + i * 140
        sketch_box(d, (1220, y - 50, 1800, y + 50), col, kk, 14, 4)
        write(d, (1250, y - 12), a, 30, S.TXT, kk, "Bold", "lm")
        write(d, (1250, y + 28), b, 26, col, kk, "Bold", "lm")


def s_who(d, t, dur):
    S.chrome(d, "STEP 6 · TO THE BRAIN", "Who it helps", "It's for severe to profound hearing loss when hearing aids aren't enough, and it needs a working hearing nerve.", t, dur)
    rows = [("severe to profound loss", "hearing aids not enough", OK),
            ("needs a working nerve", "if not: a brainstem implant may be an option", HI),
            ("children and adults", "young children often do best early", SOUND),
            ("a personal choice", "many Deaf people use sign language instead", DEV)]
    for i, (a, b, col) in enumerate(rows):
        kk = A(t, dur, 0.05 + i * 0.2, 0.2 + i * 0.2)
        col_, row = i % 2, i // 2
        x, y = 140 + col_ * 830, 280 + row * 280
        sketch_box(d, (x, y, x + 800, y + 230), col, kk)
        write(d, (x + 40, y + 80), a, 40, col, (kk - 0.2) / 0.8, "Bold", "lm")
        write(d, (x + 40, y + 150), b, 30, S.TXT, (kk - 0.4) / 0.6, "Regular", "lm")


# ======================================================================= recap, end
def s_recap(d, t, dur):
    S.chrome(d, "RECAP", "How a cochlear implant works", "Bands, loudness, pulses, a radio link through the skin, contacts along the cochlea. Then the brain learns.", t, dur)
    rows = [("1", "hair cells lost: louder can't help"), ("2", "microphone + processor outside"),
            ("3", "sound split into pitch bands"), ("4", "power and data by radio"),
            ("5", "contacts: entrance high, deep low"), ("6", "nerve fires, the brain learns")]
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
    write(d, (W // 2, 370), "How does a smart speaker", 80, S.TXT, A(t, dur, 0.08, 0.3), "Bold", "mm")
    write(d, (W // 2, 465), "hear its wake word?", 80, S.TXT, A(t, dur, 0.18, 0.4), "Bold", "mm")
    ke = A(t, dur, 0.4, 0.55)
    # a generic cylinder speaker with a ring of light
    sketch_box(d, (W / 2 - 80, 590, W / 2 + 80, 820), S.LINE, ke, 40, 5)
    chalk(d, [(W / 2 - 60, 615), (W / 2 + 60, 615)], S.ACCENT, ke, 6)
    for i in range(5):
        y = 660 + i * 30
        chalk(d, [(W / 2 - 50, y), (W / 2 + 50, y)], S.DIM, ke, 2)
    sound_waves(d, W / 2 + 120, 700, t, ke, n=3, r0=20, gap=30)
    write(d, (W // 2, 900), "Subscribe so you don't miss it", 40, S.DIM, A(t, dur, 0.6, 0.75), "Regular", "mm")


# ======================================================================= scenes + narration
SCENES = [
    ("01_hook", s_hook, 12), ("02_cover", s_cover, 12),
    ("03_normal", s_normal, 16), ("04_piano", s_piano, 16), ("05_haircells", s_haircells, 15), ("06_aid", s_aid, 15),
    ("07_parts", s_parts, 16),
    ("08_split", s_split, 16), ("09_envelope", s_envelope, 15), ("10_pick", s_pick, 14), ("11_squeeze", s_squeeze, 14),
    ("12_skin", s_skin, 16), ("13_stim", s_stim, 14),
    ("14_array", s_array, 16), ("15_pulses", s_pulses, 16), ("16_spread", s_spread, 15),
    ("17_brain", s_brain, 15), ("18_switchon", s_switchon, 15), ("19_learn", s_learn, 15), ("20_who", s_who, 16),
    ("21_recap", s_recap, 14), ("22_end", s_end, 8),
]

NARRATION = {
 "01_hook": "Someone says hello. The person they're talking to is deaf, and they hear it. But nothing in their ear made that sound louder. Instead, a small device turned it into tiny pulses of electric current, delivered straight to the hearing nerve. This is a cochlear implant.",
 "02_cover": "Right. Let's follow that one word, hello, all the way from the air to the brain. Six stops: the ear, and what goes wrong. The parts. The sound processor. The trip through the skin. The cochlea. And finally, the brain.",
 "03_normal": "First, normal hearing. Sound is a pressure wave in the air. It shakes your eardrum, and three tiny bones pass that shaking on to the cochlea, a fluid-filled spiral about the size of a pea, shaped like a snail shell. That's where sound becomes nerve signals.",
 "04_piano": "Now, here's the clever bit. Unrolled, the cochlea is only a few centimetres long, and it works like a piano laid out by pitch. High-pitched sounds make it vibrate most near the entrance. Low-pitched sounds travel further, towards the tip. So every pitch has its own place.",
 "05_haircells": "Along that spiral sit the inner hair cells, about three and a half thousand in each ear. Each has a tiny tuft on top. When the membrane vibrates, the tufts bend, and the cell sets off signals in the hearing nerve. In humans, once these cells are lost, they don't grow back.",
 "06_aid": "That's why louder doesn't always help. A hearing aid amplifies sound for the hair cells that are still working. But if most of them are gone, there's nothing left to hear the louder sound. A cochlear implant takes a different route. It skips the hair cells entirely, and stimulates the nerve itself.",
 "07_parts": "So what's in the system? Outside, there's a microphone and a sound processor, usually worn behind the ear, and a round coil on the side of the head, held on by a magnet. Inside, under the skin, sits a receiver-stimulator, with a thin electrode array running from it into the cochlea.",
 "08_split": "Step three: the sound processor. The microphone picks up our hello as one wobbly signal. The processor splits it into frequency bands, from low to high, a bit like a graphic equaliser. Each band is given to one electrode in the cochlea. Here we've drawn eight. Real implants have about twelve to twenty-two.",
 "09_envelope": "In each band, the processor keeps just one thing: how loud that band is, moment by moment. That's called the envelope. The fast, fine wiggles of the sound wave are thrown away. Look across all the bands, and you can see the shape of the word: the breathy h, up high, then the vowels, lower down.",
 "10_pick": "Put that together and you get a map. Each row is an electrode, each column a moment in time, and brighter means a stronger pulse. Many processors go one step further: at each moment, they stimulate only the strongest few bands, and skip the rest.",
 "11_squeeze": "Then, loudness. Our hearing copes with an enormous range, from a whisper to a shout. But with electric current, the gap between barely heard and uncomfortably loud is much narrower. So the processor squeezes that huge range of loudness down into the small electrical one, for every electrode.",
 "12_skin": "Step four: getting through the skin, without any wires. The coil outside sends a radio signal to a matching coil in the implant, held together by magnets on both sides. That one link carries the instructions and the power. A standard implant has no battery of its own. It runs on energy sent from outside.",
 "13_stim": "Inside, a sealed receiver-stimulator decodes the stream. Each instruction says, in effect: this electrode, this strong, now. Its electronics then drive a precisely controlled current through each contact in turn, many times a second.",
 "14_array": "Step five: the cochlea. During surgery, the thin electrode array is slid into the spiral, usually around one turn or more. Remember the piano? Contacts near the entrance stimulate nerve fibres that normally carry high pitches. Deeper ones give lower pitches. The very tip is often out of reach.",
 "15_pulses": "Each pulse pushes current one way, then pulls it back the other, with exactly the same amount of charge. So nothing builds up in the tissue. And the contacts usually take turns, rather than firing together, so their electric fields don't blur into each other. Each contact can fire hundreds to a few thousand times a second.",
 "16_spread": "But here's the catch. Current spreads out through the fluid, so each contact excites a whole patch of nerve, and neighbouring patches overlap. That's why twenty contacts don't give twenty truly separate pitches. Studies suggest many users get the benefit of around eight separate channels. Which is still enough to understand speech.",
 "17_brain": "Step six: the brain. The pulses make the nerve fibres fire, and those signals travel along the hearing nerve, about thirty thousand fibres, up through the brainstem, to the hearing areas of the brain. And that's where the pattern finally becomes a word: hello.",
 "18_switchon": "But it doesn't work perfectly on day one. A few weeks after surgery, the system is switched on. An audiologist sets two levels for every electrode: the softest current the person can hear, and the loudest that's still comfortable. These settings get fine-tuned over follow-up visits.",
 "19_learn": "At first, voices can sound robotic, or like beeps. Over the following weeks and months, the brain learns to make sense of the new signals. For many people, speech in a quiet room becomes quite clear. Noisy places are harder, and music is hardest of all, because fine pitch is lost. Results vary a lot between people.",
 "20_who": "So who is it for? People with severe to profound hearing loss, when hearing aids don't help enough. It needs a working hearing nerve. If the nerve itself is missing, a brainstem implant may be an option. Young children often do best when implanted early. And it's a personal choice: many Deaf people use sign language instead.",
 "21_recap": "Right, let's recap. When hair cells are lost, louder can't help. A processor splits sound into pitch bands, keeps each band's loudness, and squeezes it into a small electrical range. Power and data cross the skin by radio. Contacts along the cochlea stimulate the nerve, high pitches near the entrance. And the brain learns to hear.",
 "22_end": "Next episode: how does a smart speaker hear its wake word? Thanks for watching, and subscribe, so you don't miss it.",
}
OUTPUT = "cochlear_implant_ep44_narrated.mp4"


def render(name, fn, dur): S.render_to("ep44", name, fn, dur)


if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(S.preview("ep44", SCENES))
