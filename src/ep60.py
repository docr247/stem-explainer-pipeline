"""Tech 101, episode 60: How does a touch-free automatic door know you're coming?
(microwave Doppler motion sensors, passive infrared, presence sensors, safety beams, and the controller).
Style: paper. Format: what-happens-if (follow one walk through the door)."""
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
YOU = S.BLUE             # the person walking through
WAVE = S.ACCENT          # microwaves sent by the radar
ECHO = S.EXTRA           # the echo coming back
HEAT = S.HILITE          # infrared warmth / PIR
SAFE = S.GOOD            # presence and safety sensing
CTRL = (176, 96, 64)     # controller, motor, timer
BAD = S.BAD
DARK = (58, 58, 76)
GREY = (150, 152, 166)
GLASS = (206, 232, 236)
FIXG = (190, 218, 224)
SKIN = (226, 184, 146)

# ---------------- numbers (all computed here) ----------------
C_LIGHT = 3.0e8
F24, F10 = 24.125e9, 10.525e9          # typical door-radar bands (K band, X band)
LAM24 = C_LIGHT / F24                  # ~1.24 cm
V_WALK = 1.4                           # example walking speed, m/s
FD24 = 2 * V_WALK / LAM24              # Doppler shift of the echo
FD10 = 2 * V_WALK * F10 / C_LIGHT
assert round(LAM24 * 100, 1) == 1.2 and round(LAM24, 4) == 0.0124
assert round(FD24) == 225 and round(FD10) == 98
assert FD24 / F24 < 1e-8               # less than one part in a hundred million
SKIN_K = 273 + 33
PEAK_UM = 2898 / SKIN_K                # Wien's law, micrometres
assert 9.0 < PEAK_UM < 10.0

# ---------------- timing helpers ----------------
BASE = 12.0
def tl(t, dur): return t * BASE / max(dur, 1e-6)
def kin(T, a, d=0.45): return prog(T, a, a + d)
def drop(T, a, dist=60): return (1 - pop(T, a, a + 0.6)) * dist
def popk(T, a, d=0.55): return pop(T, a, a + d)
def step_title(n, name): return f"STEP {n} · {name}"

# ---------------- drawing helpers ----------------
def person(d, c, s, k, col=YOU, phase=None, st=None):
    """A generic cut-out walker. c = point between the feet on the floor."""
    st = st or S
    if k <= 0.01: return
    x, y = c
    sw = 0.0 if phase is None else math.sin(phase) * 0.38
    hip = (x, y - 120 * s)
    leg = mix(col, DARK, 0.35)
    for sg in (1, -1):
        a = sg * sw
        st.line(d, [hip, (x + math.sin(a) * 120 * s, y - (1 - math.cos(a)) * 120 * s)], leg, max(6, int(26 * s)), k)
    sh = (x, y - 228 * s)
    st.line(d, [sh, (sh[0] - math.sin(sw * 0.9) * 100 * s, sh[1] + math.cos(sw * 0.9) * 100 * s)], mix(col, DARK, 0.15), max(5, int(20 * s)), k)
    st.box(d, (x - 38 * s, y - 252 * s, x + 38 * s, y - 104 * s), col, None, int(30 * s), 0, k)
    st.line(d, [sh, (sh[0] + math.sin(sw * 0.9) * 100 * s, sh[1] + math.cos(sw * 0.9) * 100 * s)], mix(col, (255, 255, 255), 0.2), max(5, int(20 * s)), k)
    st.circle(d, (x, y - 292 * s), 36 * s, SKIN, None, k=k)

def door_front(d, cx, floor, w, h, openk, k, st=None, sensor=True):
    """Front view of a sliding door: two moving panels, two fixed side panels, header with sensor."""
    st = st or S
    if k <= 0.01: return
    top, half = floor - h, w / 2
    st.box(d, (cx - w, top, cx + w, floor), mix(st.BG, (196, 184, 160), 0.45), None, 0, 0, k, shadow=False)
    off = clamp(openk) * half * 0.92
    for sg in (-1, 1):
        x0 = cx + sg * off - (half if sg < 0 else 0)
        st.box(d, (x0 + 3, top + 6, x0 + half - 3, floor - 2), GLASS, GREY, 6, 4, k, shadow=False)
        hx = x0 + (half - 26 if sg < 0 else 26)
        st.line(d, [(hx, top + h * 0.42), (hx, top + h * 0.58)], GREY, 6, k)
    for sg in (-1, 1):
        xa = cx - w if sg < 0 else cx + half
        st.box(d, (xa, top, xa + half, floor), FIXG, GREY, 6, 4, k, shadow=False)
    st.box(d, (cx - w - 24, top - 80, cx + w + 24, top), DARK, None, 10, 0, k)
    if sensor:
        st.box(d, (cx - 60, top - 6, cx + 60, top + 26), DARK, None, 8, 0, k, shadow=False)
        st.box(d, (cx - 40, top + 4, cx + 40, top + 20), WAVE, None, 6, 0, k, shadow=False)
    st.line(d, [(cx - w - 80, floor), (cx + w + 80, floor)], DARK, 6, k)

def door_side(d, x, floor, k, openk=0.0, st=None):
    """Side view: the door (seen edge-on), header above, sensor on the outside face. Returns the sensor point."""
    st = st or S
    _dashed = lambda *a, **kw: dashed(*a, st=st, **kw)
    if k <= 0.01: return (x - 70, floor - 400)
    st.box(d, (x - 50, floor - 470, x + 50, floor - 400), DARK, None, 10, 0, k)
    gk = k * (1 - 0.8 * clamp(openk))
    st.box(d, (x - 8, floor - 400, x + 8, floor), GLASS, GREY, 4, 3, gk, shadow=False)
    if openk > 0.3:
        _dashed(d, (x, floor - 390), (x, floor), GREY, 3, k * clamp(openk), 14)
    st.box(d, (x - 92, floor - 430, x - 50, floor - 396), DARK, None, 6, 0, k, shadow=False)
    st.circle(d, (x - 71, floor - 396), 9, WAVE, None, k=k, shadow=False)
    return (x - 71, floor - 396)

def cone(d, apex, floor, x_near, x_far, col, k, a=0.8):
    poly(d, [apex, (x_near, floor), (x_far, floor)], mix(col, S.BG, a), k, shadow=False)

def arcs(d, c, rs, a0, a1, col, k, width=5, st=None):
    st = st or S
    for r in rs:
        if r <= 4: continue
        pts = [(c[0] + r * math.cos(a), c[1] + r * math.sin(a)) for a in np.linspace(a0, a1, 28)]
        st.line(d, pts, col, width, k)

def wave(d, x0, y, w, amp, cyc, col, k, ph=0.0, width=5, env=None, st=None):
    st = st or S
    if k <= 0.01: return
    pts = []
    for i in range(240):
        u = i / 239
        e = env(u) if env else 1.0
        pts.append((x0 + w * u, y - amp * e * math.sin(2 * math.pi * (cyc * u) - ph)))
    st.line(d, pts, col, width, k)

def numcircle(d, c, n, col, k, r=38):
    S.circle(d, c, r, col, None, k=k)
    S.text(d, c, str(n), int(r * 0.95), S.ON_ACCENT, "Bold", "mm", k=k)

def floor_line(d, x0, x1, y, k):
    S.line(d, [(x0, y), (x1, y)], DARK, 6, k)

def timer_bar(d, x0, y0, w, h, level, k, col=CTRL, label=None):
    S.box(d, (x0, y0, x0 + w, y0 + h), mix(S.PANEL, DARK, 0.1), None, h // 2, 0, k, shadow=False)
    if level > 0.01:
        S.box(d, (x0, y0, x0 + max(h, w * clamp(level)), y0 + h), col, None, h // 2, 0, k, shadow=False)
    if label: S.text(d, (x0, y0 - 30), label, 28, S.DIM, "Bold", "lm", k=k)

def verdict(d, T, at, txt, c, size=40, ang=-4, col=BAD):
    if T > at: stamp(d, c, txt, col, size, ang, kin(T, at), popk(T, at))

# ================= scenes =================
def s_hook(d, t, dur):
    S.chrome(d, "", "How does the door know you're coming?", "It slides open before you touch it. But it has no camera, and no idea you're a person.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.2)
    u = prog(T, 0.6, 6.0)
    px = 260 + (1150 - 260) * u
    door_front(d, 1150, 830, 500, 470, prog(T, 3.2, 4.8), k)
    if 3.0 < T < 6.0:
        arcs(d, (1150, 380), [((t * 160) + q * 60) % 240 + 20 for q in range(4)], math.radians(100), math.radians(150), WAVE, kin(T, 3.0), 4)
    person(d, (px, 830), 1.0, kin(T, 0.4), phase=t * 7 if u < 1 else None)
    if T > 6.4:
        stamp(d, (420, 360), "NO CAMERA", BAD, 42, -6, kin(T, 6.4), popk(T, 6.4))
    S.pill(d, (420, 470), "it can't tell you're a person", 30, DARK, kin(T, 7.4))

def s_cover(d, t, dur):
    S.chrome(d, "", "Follow one walk through the door", "Noticed four metres out. The door opens. Kept safe in the doorway. Closed gently once you've gone.", t, dur)
    T = tl(t, dur)
    items = [("4 m out", "a sensor notices you", WAVE), ("closer", "the controller opens it", CTRL),
             ("in the doorway", "it won't close on you", SAFE), ("gone", "it shuts, gently", DARK)]
    S.line(d, [(220, 330), (1700, 330)], S.LINE, 5, kin(T, 0.3))
    u = prog(T, 0.6, 9.5)
    person(d, (220 + 1480 * u, 330 - 8), 0.42, kin(T, 0.4), phase=t * 8)
    for q, (a, b, col) in enumerate(items):
        st = 1.0 + q * 1.8
        kk = kin(T, st)
        if kk <= 0.01: continue
        x = 140 + q * 420
        y = 400 + drop(T, st, 40)
        S.box(d, (x, y, x + 380, y + 420), S.PANEL, None, 26, 0, kk)
        numcircle(d, (x + 190, y + 80), q + 1, col, kk, 42)
        S.text(d, (x + 190, y + 180), a, 44, S.TXT, "Bold", "mm", k=kk)
        for i, ln in enumerate(style.wrap(b, 18)):
            S.text(d, (x + 190, y + 250 + i * 44), ln, 32, S.DIM, "SemiBold", "mm", k=kk)
        S.box(d, (x + 60, y + 370, x + 320, y + 386), col, None, 8, 0, kk, shadow=False)

# ---------- STEP 1 · THE DOOR ----------
def s_parts(d, t, dur):
    S.chrome(d, step_title(1, "THE DOOR"), "What's hiding in the box above", "The header holds a motor, a toothed belt, carriages on a track and a controller. The sensor looks down from it.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    S.box(d, (200, 260, 1720, 520), mix(S.PANEL, DARK, 0.06), DARK, 20, 4, k)
    S.line(d, [(260, 340), (1660, 340)], GREY, 8, kin(T, 0.6))              # track
    km = kin(T, 1.0)
    S.box(d, (250, 380, 350, 470), CTRL, None, 12, 0, km)                  # motor
    S.circle(d, (380, 425), 30, DARK, None, k=km)
    S.circle(d, (1590, 425), 30, DARK, None, k=km)
    kb = kin(T, 2.0)
    S.line(d, [(380, 395), (1590, 395)], DARK, 5, kb)                      # belt
    S.line(d, [(380, 455), (1590, 455)], DARK, 5, kb)
    for i in range(0, 60):
        x = 400 + i * 20
        if x < 1570: S.line(d, [(x, 395), (x, 402)], DARK, 3, kb)
    kc = kin(T, 3.0)
    open_ = 0.5 + 0.5 * math.sin(t * 0.9) if T > 6.5 else 0.0
    for sg in (-1, 1):
        cx = 960 + sg * (190 + open_ * 260)
        S.box(d, (cx - 80, 352, cx + 80, 382), GREY, None, 8, 0, kc, shadow=False)
        for wx in (cx - 50, cx + 50): S.circle(d, (wx, 344), 12, DARK, None, k=kc, shadow=False)
        S.line(d, [(cx, 382), (cx, 400 if sg < 0 else 455)], DARK, 4, kc)
        S.box(d, (cx - 180, 520, cx + 180, 860), GLASS, GREY, 6, 4, kc, shadow=False)
    S.chip(d, 1020, 410, 200, 80, "", None, CTRL, kin(T, 4.0), pins=False)
    S.text(d, (1120, 450), "controller", 30, S.ON_ACCENT, "Bold", "mm", k=kin(T, 4.0))
    ks = kin(T, 5.0)
    S.box(d, (900, 520, 1020, 556), DARK, None, 8, 0, ks, shadow=False)
    S.box(d, (920, 530, 1000, 546), WAVE, None, 6, 0, ks, shadow=False)
    labels = [((300, 300), "motor", CTRL, 1.2), ((700, 425), "toothed belt", DARK, 2.2), ((1450, 300), "track + carriages", DARK, 3.2),
              ((1120, 610), "controller board", CTRL, 4.2), ((960, 610), "sensor", WAVE, 5.2)]
    for (x, y), s, col, st in labels:
        if st == 4.2: continue
        S.pill(d, (x, y), s, 28, col, kin(T, st))
    S.pill(d, (1500, 820), "panels hang from the track", 28, DARK, kin(T, 6.5))

def s_sensors(d, t, dur):
    S.chrome(d, step_title(1, "THE DOOR"), "Two questions, two kinds of sensor", "Activation: is anyone coming? Presence: is anyone standing in the doorway right now? Both are needed.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    fl = 830
    sp = door_side(d, 1500, fl, k)
    floor_line(d, 120, 1820, fl, k)
    ka = kin(T, 1.2)
    cone(d, sp, fl, 700, 1440, WAVE, ka, 0.78)
    kp = kin(T, 4.0)
    if kp > 0.01:
        poly(d, [(1430, sp[1] + 4), (1330, fl), (1680, fl), (1580, sp[1] + 4)], mix(SAFE, S.BG, 0.8), kp, shadow=False)
        for q in range(7):
            dot(d, (1350 + q * 50, fl - 10), 9, SAFE, kp)
    person(d, (900, fl), 1.0, k, phase=t * 6)
    card(d, 140, 250, 760, 120, "Activation", "is anyone coming?", WAVE, kin(T, 1.6), 40, 30)
    card(d, 140, 390, 760, 120, "Presence", "is anyone here, right now?", SAFE, kin(T, 4.4), 40, 30)
    S.pill(d, (1070, 880 - 40), "looks out ahead", 28, WAVE, kin(T, 2.4))
    S.pill(d, (1505, 880 - 40), "watches the doorway", 28, SAFE, kin(T, 4.8))

# ---------- STEP 2 · NOTICING YOU ----------
def s_radar(d, t, dur):
    S.chrome(d, step_title(2, "NOTICING YOU"), "A tiny radar above the door", "It sends very weak microwaves, typically around 10 or 24 GHz, and listens for echoes: floor, walls, and you.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    fl = 830
    sp = door_side(d, 1560, fl, k)
    floor_line(d, 120, 1820, fl, k)
    cone(d, sp, fl, 600, 1500, WAVE, kin(T, 0.8), 0.85)
    px = 620 + 30 * T
    person(d, (px, fl), 1.0, k, phase=t * 6)
    ang = math.atan2(fl - 200 - sp[1], px - sp[0])
    ks = kin(T, 1.4)
    if ks > 0.01:
        rs = [((t * 220) + q * 110) % 660 + 30 for q in range(6)]
        arcs(d, sp, rs, ang - 0.35, ang + 0.35, WAVE, ks, 5)
    ke = kin(T, 3.6)
    if ke > 0.01:
        c = (px + 30, fl - 200)
        back = math.atan2(sp[1] - c[1], sp[0] - c[0])
        rs = [((t * 220) + q * 110) % 440 + 20 for q in range(4)]
        arcs(d, c, rs, back - 0.3, back + 0.3, ECHO, ke, 4)
        S.pill(d, (px + 40, fl - 410), "echo", 28, ECHO, ke)
    S.pill(d, (1200, 280), "very weak microwaves", 30, WAVE, kin(T, 1.8))
    S.pill(d, (1200, 350), "typically ~10 or ~24 GHz", 28, WAVE, kin(T, 2.6))
    S.pill(d, (420, 300), "you, about 4 m out (example)", 28, YOU, kin(T, 5.0))
    dashed(d, (px + 60, fl + 30), (1550, fl + 30), DARK, 3, kin(T, 5.0), 16)

def s_doppler(d, t, dur):
    S.chrome(d, step_title(2, "NOTICING YOU"), "Move, and your echo gets squashed", "Standing still: same frequency back. Walking towards it: each crest has less far to go, so the echo is a little higher.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    rows = [("sent by the sensor", WAVE, 10, 0.4, None), ("echo: you stand still", ECHO, 10, 2.0, "same frequency"),
            ("echo: you walk towards it", HEAT, 13, 4.0, "a little higher")]
    for q, (lab, col, cyc, st, tag) in enumerate(rows):
        kk = kin(T, st)
        if kk <= 0.01: continue
        y = 300 + q * 190
        S.box(d, (110, y - 30, 1810, y + 140), S.PANEL, None, 24, 0, kk)
        S.text(d, (150, y + 10), lab, 34, col, "Bold", "lm", k=kk)
        wave(d, 150, y + 82, 1200, 40, cyc, col, kk, ph=t * 6, width=6)
        if tag: S.pill(d, (1590, y + 56), tag, 30, col, kin(T, st + 0.6))
    S.pill(d, (1590, 870 - 40), "", 1, S.PANEL, 0)
    if T > 6.6:
        stamp(d, (1500, 240), "SQUASH HUGELY EXAGGERATED", BAD, 30, -4, kin(T, 6.6), popk(T, 6.6))
    S.pill(d, (700, 870 - 20), "the Doppler effect, like a passing siren", 28, DARK, kin(T, 7.6))

def s_numbers(d, t, dur):
    S.chrome(d, step_title(2, "NOTICING YOU"), "How tiny is the shift?", f"At 24 GHz the waves are ~1.2 cm long. Walking at 1.4 m/s shifts your echo by ~{round(FD24)} Hz, out of 24 billion.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    panel(d, (110, 250, 1060, 860), "WORKED EXAMPLE", CTRL, k, 30)
    lines = [("wavelength", f"300 million ÷ 24.1 billion ~ {LAM24 * 100:.1f} cm", 0.8, S.TXT),
             ("walking speed", f"{V_WALK} m/s (example)", 2.0, YOU),
             ("shift", "2 × speed ÷ wavelength", 3.2, S.TXT),
             ("", f"2 × {V_WALK} ÷ {LAM24:.4f} ~ {round(FD24)} Hz", 4.4, HEAT)]
    for i, (a, b, st, col) in enumerate(lines):
        kk = kin(T, st)
        if kk <= 0.01: continue
        y = 360 + i * 110
        if a: S.text(d, (160, y), a, 30, S.DIM, "Bold", "lm", k=kk)
        S.text(d, (430, y), b, 38, col, "Bold", "lm", k=kk)
    S.pill(d, (585, 800), "why 2×? the gap shrinks both ways: out and back", 26, DARK, kin(T, 5.4))
    kr = kin(T, 6.0)
    S.box(d, (1110, 250, 1810, 860), S.PANEL, None, 26, 0, kr)
    S.text(d, (1460, 300), "OUT OF", 32, S.DIM, "Bold", "mm", k=kr)
    S.text(d, (1460, 380), f"{round(FD24)} Hz", 80, HEAT, "Bold", "mm", k=kr)
    S.text(d, (1460, 460), "in 24,125,000,000 Hz", 36, S.TXT, "Bold", "mm", k=kr)
    S.pill(d, (1460, 560), "less than 1 part in 100 million", 30, BAD, kin(T, 7.0))
    S.text(d, (1460, 670), f"older 10.5 GHz sensors: ~ {round(FD10)} Hz", 30, S.DIM, "Bold", "mm", k=kin(T, 8.0))
    S.text(d, (1460, 740), "and it still catches it", 34, S.TXT, "Bold", "mm", k=kin(T, 8.8))

def s_mixer(d, t, dur):
    S.chrome(d, step_title(2, "NOTICING YOU"), "Mix echo and original: a slow beat", "The two almost match, so they drift in and out of step. That beat IS the shift. Big enough beat: trigger.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    panel(d, (110, 250, 1250, 860), "", WAVE, k)
    S.text(d, (150, 300), "sent", 28, WAVE, "Bold", "lm", k=kin(T, 0.6))
    wave(d, 260, 300, 940, 26, 40, WAVE, kin(T, 0.6), ph=t * 4, width=4)
    S.text(d, (150, 400), "echo", 28, ECHO, "Bold", "lm", k=kin(T, 1.4))
    wave(d, 260, 400, 940, 26, 43, ECHO, kin(T, 1.4), ph=t * 4, width=4)
    km = kin(T, 2.8)
    if km > 0.01:
        S.text(d, (150, 540), "mixed", 28, DARK, "Bold", "lm", k=km)
        wave(d, 260, 540, 940, 60, 41.5, DARK, km, ph=t * 4, width=3, env=lambda u: abs(math.cos(math.pi * 1.5 * u)))
        S.pill(d, (730, 470), "in step · out of step · in step", 26, DARK, km)
    kb = kin(T, 4.6)
    if kb > 0.01:
        S.text(d, (150, 720), "beat", 28, HEAT, "Bold", "lm", k=kb)
        dashed(d, (260, 720 - 60), (1200, 720 - 60), BAD, 3, kb, 14)
        dashed(d, (260, 720 + 60), (1200, 720 + 60), BAD, 3, kb, 14)
        grow_u = prog(T, 4.6, 7.0)
        pts = []
        for i in range(int(200 * grow_u) + 2):
            u = i / 200
            amp = 20 if u < 0.35 else 85
            pts.append((260 + 940 * u, 720 - amp * math.sin(2 * math.pi * 6 * u)))
        S.line(d, pts, HEAT, 6, kb)
        S.text(d, (1210, 640), "threshold", 24, BAD, "Bold", "rm", k=kb)
    kr = kin(T, 6.0)
    S.box(d, (1290, 250, 1810, 860), S.PANEL, None, 26, 0, kr)
    S.text(d, (1550, 310), "LIKE TWO GUITAR", 30, S.DIM, "Bold", "mm", k=kr)
    S.text(d, (1550, 350), "STRINGS OUT OF TUNE", 30, S.DIM, "Bold", "mm", k=kr)
    S.text(d, (1550, 470), f"~ {round(FD24)}", 90, HEAT, "Bold", "mm", k=kin(T, 6.6))
    S.text(d, (1550, 550), "wobbles a second", 32, S.TXT, "Bold", "mm", k=kin(T, 6.6))
    S.text(d, (1550, 590), "(example)", 26, S.DIM, "SemiBold", "mm", k=kin(T, 6.6))
    if T > 8.0:
        stamp(d, (1550, 720), "TRIGGER!", SAFE, 50, -5, kin(T, 8.0), popk(T, 8.0))

def s_direction(d, t, dur):
    S.chrome(d, step_title(2, "NOTICING YOU"), "Coming, going... or standing still?", "Two outputs a quarter-wave apart show direction. Approach: open. Walk away: ignore. Stand still: no shift at all.", t, dur)
    T = tl(t, dur)
    cases = [("COMING TOWARDS", 1, SAFE, "open!", 0.4), ("WALKING AWAY", -1, CTRL, "ignore", 3.0), ("STANDING STILL", 0, BAD, "", 5.6)]
    for q, (title, dirn, col, verdict_, st) in enumerate(cases):
        kk = kin(T, st)
        if kk <= 0.01: continue
        x = 110 + q * 580
        y = 250 + drop(T, st, 40)
        S.box(d, (x, y, x + 540, y + 610), S.PANEL, None, 26, 0, kk)
        S.text(d, (x + 270, y + 46), title, 34, col, "Bold", "mm", k=kk)
        person(d, (x + 200, y + 330), 0.75, kk, phase=(t * 6 if dirn else None))
        if dirn:
            a, b = ((x + 290, y + 200), (x + 450, y + 200)) if dirn > 0 else ((x + 450, y + 200), (x + 290, y + 200))
            S.arrow(d, a, b, col, 7, kk)
            S.text(d, (x + 370, y + 160), "door", 26, S.DIM, "Bold", "mm", k=kk)
        ph = t * 5 * (dirn if dirn else 0)
        if dirn:
            wave(d, x + 40, y + 420, 460, 30, 3, WAVE, kk, ph=ph, width=5)
            wave(d, x + 40, y + 500, 460, 30, 3, ECHO, kk, ph=ph - dirn * math.pi / 2, width=5)
            S.text(d, (x + 270, y + 565), "A leads B" if dirn > 0 else "B leads A", 28, S.DIM, "Bold", "mm", k=kk)
        else:
            S.line(d, [(x + 40, y + 420), (x + 500, y + 420)], WAVE, 5, kk)
            S.line(d, [(x + 40, y + 500), (x + 500, y + 500)], ECHO, 5, kk)
            S.text(d, (x + 270, y + 565), "no shift, no beat", 28, S.DIM, "Bold", "mm", k=kk)
        if verdict_: S.pill(d, (x + 420, y + 320), verdict_, 30, col, kin(T, st + 1.2))
    if T > 7.4:
        stamp(d, (1500, 560), "INVISIBLE!", BAD, 48, -6, kin(T, 7.4), popk(T, 7.4))

# ---------- STEP 3 · OR FEELING YOUR WARMTH ----------
def s_glow(d, t, dur):
    S.chrome(d, step_title(3, "FEELING YOUR WARMTH"), "Another way: you glow in infrared", f"Skin is ~33 °C, so you glow most at ~9–10 µm: invisible infrared. A PIR sensor sends nothing. It just watches.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    kg = kin(T, 1.0)
    for i in range(6, 0, -1):
        r = 40 + i * 24 + 5 * math.sin(t * 2 + i)
        S.circle(d, (480, 640), r, mix(S.BG, HEAT, 0.08 * (7 - i) * kg), None, k=kg, shadow=False)
    person(d, (480, 850), 1.05, k, col=mix(HEAT, BAD, 0.3))
    S.pill(d, (480, 300), "you, in infrared", 30, HEAT, kin(T, 1.6))
    kr = kin(T, 2.6)
    S.box(d, (900, 250, 1810, 860), S.PANEL, None, 26, 0, kr)
    S.text(d, (1355, 300), "WAVELENGTH (µm)", 30, S.DIM, "Bold", "mm", k=kr)
    # a simple linear scale 0..14 um
    x0, x1, yb = 960, 1750, 520
    def xu(um): return x0 + (x1 - x0) * um / 14
    S.line(d, [(x0, yb), (x1, yb)], DARK, 5, kr)
    for um in (0, 2, 4, 6, 8, 10, 12, 14):
        S.line(d, [(xu(um), yb - 10), (xu(um), yb + 10)], DARK, 3, kr)
        S.text(d, (xu(um), yb + 36), str(um), 26, S.DIM, "Bold", "mm", k=kr)
    kv = kin(T, 3.4)
    S.box(d, (xu(0.4), yb - 50, xu(0.7) + 6, yb - 14), (120, 170, 90), None, 4, 0, kv, shadow=False)
    S.text(d, (xu(0.5), yb - 80), "light you see", 26, S.DIM, "Bold", "lm", k=kv)
    kp = kin(T, 4.6)
    if kp > 0.01:
        xs = np.linspace(1, 14, 80)
        pk = PEAK_UM
        ys = [math.exp(-((math.log(x) - math.log(pk)) / 0.42) ** 2) for x in xs]
        pts = [(xu(x), yb - 18 - 120 * y) for x, y in zip(xs, ys)]
        S.line(d, pts, HEAT, 6, kp)
        S.pill(d, (xu(pk), yb - 170), f"your glow peaks ~ {pk:.1f}", 28, HEAT, kp)
    items = [("Skin ~ 33 °C", "warm things glow in infrared", HEAT, 5.8),
             ("Passive", "the sensor sends nothing out", SAFE, 7.0)]
    for q, (a, b, col, st) in enumerate(items):
        card(d, 950, 590 + q * 140 + drop(T, st, 20), 810, 130, a, b, col, kin(T, st), 38, 28)

def pir_zone(ang):
    a0, n, wdt = -22.0, 10, 4.4
    i = math.floor((math.degrees(ang) - a0) / wdt)
    return i if 0 <= i < n else None

PIR_C = (240, 560)
def pir_path(u): return (820, 290 + 540 * u)

def s_pir(d, t, dur):
    S.chrome(d, step_title(3, "FEELING YOUR WARMTH"), "A crystal that only notices change", "A ribbed lens splits the view into zones. Cross from zone to zone, and the crystal makes pulses. Slow changes cancel out.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    kz = kin(T, 1.0)
    for i in range(10):
        if i % 2: continue
        a0 = math.radians(-22 + i * 4.4); a1 = a0 + math.radians(4.4)
        R = 700
        poly(d, [PIR_C, (PIR_C[0] + R * math.cos(a0), PIR_C[1] + R * math.sin(a0)),
                 (PIR_C[0] + R * math.cos(a1), PIR_C[1] + R * math.sin(a1))], mix(HEAT, S.BG, 0.8), kz, shadow=False)
    S.box(d, (110, 500, 250, 620), DARK, None, 18, 0, k)
    for q in range(5):
        S.line(d, [(250, 512 + q * 24), (262, 512 + q * 24)], GREY, 4, k)
    S.text(d, (180, 660), "PIR", 30, DARK, "Bold", "mm", k=k)
    S.text(d, (180, 700), "ribbed lens", 24, S.DIM, "Bold", "mm", k=kin(T, 1.4))
    # the walker, seen from above, crossing the zones
    u = prog(T, 2.0, 9.0)
    px, py = pir_path(u)
    S.circle(d, (px, py), 44, YOU, None, k=kin(T, 2.0))
    S.circle(d, (px, py), 26, SKIN, None, k=kin(T, 2.0), shadow=False)
    S.text(d, (520, 270), "you, seen from above", 26, YOU, "Bold", "mm", k=kin(T, 2.0))
    # pulse trace on the right
    kr = kin(T, 1.6)
    S.box(d, (1260, 250, 1810, 860), S.PANEL, None, 26, 0, kr)
    S.text(d, (1535, 296), "CRYSTAL OUTPUT", 30, S.DIM, "Bold", "mm", k=kr)
    x0, x1, yc = 1300, 1770, 470
    S.line(d, [(x0, yc), (x1, yc)], GREY, 3, kr)
    # crossing times along the path
    cross, last = [], None
    for i in range(401):
        uu = i / 400
        x, y = pir_path(uu)
        z = pir_zone(math.atan2(y - PIR_C[1], x - PIR_C[0]))
        on = z is not None and z % 2 == 0
        if last is not None and on != last: cross.append((uu, 1 if on else -1))
        last = on
    pts = []
    for i in range(int(300 * u) + 1):
        uu = i / 300
        v = sum(sgn * ((uu - c) / 0.018) * math.exp(-((uu - c) / 0.018) ** 2) for c, sgn in cross)
        pts.append((x0 + (x1 - x0) * uu, yc - 120 * v))
    if len(pts) > 1: S.line(d, pts, HEAT, 5, kr)
    items = [("Pyroelectric", "a voltage only when it warms or cools", HEAT, 4.0), ("Two elements, opposite", "a warming room cancels out", SAFE, 6.0)]
    for q, (a, b, col, st) in enumerate(items):
        kk = kin(T, st)
        if kk <= 0.01: continue
        y = 620 + q * 115
        S.box(d, (1290, y, 1780, y + 100), mix(S.PANEL, col, 0.12), None, 18, 0, kk, shadow=False)
        S.text(d, (1310, y + 34), a, 30, S.TXT, "Bold", "lm", k=kk)
        S.text(d, (1310, y + 72), b, 24, S.DIM, "SemiBold", "lm", k=kk)

def s_versus(d, t, dur):
    S.chrome(d, step_title(3, "FEELING YOUR WARMTH"), "Radar vs PIR", "Radar: best at things coming straight at it. PIR: best at things crossing its zones. Same blind spot: standing still.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    S.box(d, (110, 250, 1810, 340), S.PANEL, None, 22, 0, k)
    S.text(d, (300, 295), "", 30, S.DIM, "Bold", "mm", k=k)
    S.text(d, (900, 295), "MICROWAVE RADAR", 36, WAVE, "Bold", "mm", k=k)
    S.text(d, (1500, 295), "PASSIVE INFRARED", 36, HEAT, "Bold", "mm", k=k)
    rows = [("senses", "movement (echo shift)", "warm things moving"),
            ("best at", "coming straight at it", "crossing its zones"),
            ("weaker at", "slow creeping", "walking straight at it"),
            ("fooled by", "rain, swaying plants", "sudden heat changes"),
            ("blind to", "someone standing still", "someone standing still")]
    for q, (a, b, c_) in enumerate(rows):
        st = 1.0 + q * 1.3
        kk = kin(T, st)
        if kk <= 0.01: continue
        y = 360 + q * 100
        last = q == len(rows) - 1
        S.box(d, (110, y, 1810, y + 86), mix(S.PANEL, BAD, 0.12) if last else S.PANEL, None, 18, 0, kk)
        S.text(d, (150, y + 43), a, 30, S.DIM, "Bold", "lm", k=kk)
        S.text(d, (900, y + 43), b, 34, S.TXT, "Bold", "mm", k=kk)
        S.text(d, (1500, y + 43), c_, 34, S.TXT, "Bold", "mm", k=kk)
    if T > 8.0:
        stamp(d, (440, 803), "SAME BLIND SPOT", BAD, 26, 4, kin(T, 8.0), popk(T, 8.0))

# ---------- STEP 4 · THE DECISION ----------
def s_controller(d, t, dur):
    S.chrome(d, step_title(4, "THE DECISION"), "Sensor says 'someone's coming'", "The controller runs the motor, the belt pulls the panels apart, and an encoder counts turns to track the door.", t, dur)
    T = tl(t, dur)
    blocks = [("sensor", WAVE), ("controller", CTRL), ("motor", CTRL), ("belt", DARK), ("door", GREY)]
    for q, (a, col) in enumerate(blocks):
        st = 0.4 + q * 0.8
        kk = kin(T, st)
        if kk <= 0.01: continue
        x = 140 + q * 340
        S.box(d, (x, 260, x + 280, 370), col, None, 22, 0, kk)
        S.text(d, (x + 140, 315), a, 38, S.ON_ACCENT, "Bold", "mm", k=kk)
        if q: S.arrow(d, (x - 52, 315), (x - 8, 315), DARK, 6, kk)
    # speed profile
    kp = kin(T, 4.2)
    panel(d, (110, 420, 1100, 860), "DOOR SPEED AS IT OPENS (typical shape)", CTRL, kp, 26)
    gx0, gx1, gy0, gy1 = 170, 1050, 820, 520
    S.line(d, [(gx0, gy0), (gx1, gy0)], DARK, 4, kp)
    S.line(d, [(gx0, gy0), (gx0, gy1 - 20)], DARK, 4, kp)
    S.text(d, (gx1, gy0 + 22), "fully open", 24, S.DIM, "Bold", "rm", k=kp)
    prof = [(0, 0), (0.15, 1), (0.72, 1), (0.85, 0.22), (1.0, 0.22), (1.0, 0)]
    pts = [(gx0 + (gx1 - gx0) * a, gy0 - (gy0 - gy1) * b) for a, b in prof]
    S.line(d, grow(pts, prog(T, 4.6, 6.6)), CTRL, 7, kp)
    S.pill(d, (gx0 + (gx1 - gx0) * 0.44, gy1 - 6), "fast", 26, CTRL, kin(T, 5.4))
    S.pill(d, (gx0 + (gx1 - gx0) * 0.92, gy0 - 120), "slow at the end", 24, CTRL, kin(T, 6.6))
    # encoder
    ke = kin(T, 7.0)
    S.box(d, (1150, 420, 1810, 860), S.PANEL, None, 26, 0, ke)
    S.text(d, (1480, 465), "ENCODER ON THE MOTOR", 28, S.DIM, "Bold", "mm", k=ke)
    cx, cy = 1340, 650
    S.circle(d, (cx, cy), 110, DARK, None, k=ke)
    rot = t * 3
    for q in range(16):
        a = rot + q * 2 * math.pi / 16
        S.box(d, (cx + 82 * math.cos(a) - 9, cy + 82 * math.sin(a) - 9, cx + 82 * math.cos(a) + 9, cy + 82 * math.sin(a) + 9), S.PANEL, None, 3, 0, ke, shadow=False)
    S.circle(d, (cx, cy), 26, GREY, None, k=ke, shadow=False)
    n = int(clamp((T - 7.0) / 4.0) * 1840)
    S.text(d, (1640, 620), f"{n:,}", 60, CTRL, "Bold", "mm", k=ke)
    S.text(d, (1640, 690), "counts so far", 26, S.DIM, "Bold", "mm", k=ke)

def s_holdopen(d, t, dur):
    S.chrome(d, step_title(4, "THE DECISION"), "Then it waits: the hold-open timer", "Typically a few seconds, set by the installer. Every time a sensor still sees someone, the countdown starts again.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    trig = [1.0, 2.4, 3.2, 4.6, 5.4]
    HOLD = 2.4
    door_front(d, 960, 640, 260, 330, 1.0 if T < 7.8 + 0.4 else 1 - prog(T, 8.2, 9.6), k)
    for q, tt in enumerate(trig):
        u = (T - tt + 1.4) / 2.8
        if 0 < u < 1:
            person(d, (560 + 800 * u, 640), 0.7, k, col=[YOU, ECHO, SAFE, YOU, HEAT][q], phase=t * 7)
    last = max([tt for tt in trig if tt <= T], default=None)
    level = 0.0 if last is None else clamp(1 - (T - last) / HOLD)
    timer_bar(d, 360, 740, 1200, 46, level, kin(T, 0.6), label="hold-open timer")
    for tt in trig:
        if T > tt:
            x = 360 + 1200 * (tt / 9.0)
            S.pill(d, (x, 830), "seen!", 24, WAVE, kin(T, tt, 0.3))
    if T > 7.9:
        stamp(d, (1560, 400), "TIME'S UP: CLOSE", CTRL, 36, -5, kin(T, 7.9), popk(T, 7.9))

# ---------- STEP 5 · STANDING IN THE DOORWAY ----------
def s_still(d, t, dur):
    S.chrome(d, step_title(5, "IN THE DOORWAY"), "You stop in the doorway...", "You're not moving, so the radar sees nothing. The timer runs out. With only that sensor, the door would close on you.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    closing = prog(T, 6.6, 8.2) * 0.25
    door_front(d, 620, 850, 360, 480, 1.0 - closing, k)
    person(d, (620, 850), 1.0, k)
    S.pill(d, (620, 300), "checking your phone", 26, YOU, kin(T, 1.0))
    if T > 6.6:
        for sg in (-1, 1):
            S.arrow(d, (620 + sg * 330, 470), (620 + sg * 230, 470), BAD, 8, kin(T, 6.6))
    kr = kin(T, 2.0)
    S.box(d, (1120, 250, 1810, 860), S.PANEL, None, 26, 0, kr)
    S.text(d, (1160, 300), "radar beat", 30, WAVE, "Bold", "lm", k=kr)
    S.line(d, [(1160, 380), (1770, 380)], HEAT, 6, kr)
    S.pill(d, (1465, 440), "flat: no movement", 28, WAVE, kin(T, 2.8))
    timer_bar(d, 1160, 560, 610, 44, clamp(1 - (T - 3.4) / 3.0) if T > 3.4 else 1.0, kin(T, 3.4), label="hold-open timer")
    if T > 6.8:
        stamp(d, (1465, 720), "CLOSING ON YOU?!", BAD, 40, -5, kin(T, 6.8), popk(T, 6.8))
    S.pill(d, (1465, 820), "so it isn't the only sensor", 26, SAFE, kin(T, 8.4))

def s_presence(d, t, dur):
    S.chrome(d, step_title(5, "IN THE DOORWAY"), "Presence sensors look for what's there", "Invisible infrared spots on the floor. It learns the empty floor; if the reflections change, someone's there: stay open.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    S.box(d, (560, 250, 1040, 310), DARK, None, 12, 0, k)
    sx, sy = 800, 316
    S.box(d, (750, 306, 850, 330), HEAT, None, 6, 0, k, shadow=False)
    poly(d, [(260, 860), (1340, 860), (1160, 600), (440, 600)], mix(S.PANEL, DARK, 0.05), k, shadow=False)
    ks = kin(T, 1.2)
    learned = T > 3.2
    occupied = T > 5.2
    px = 800
    if occupied:
        pk = kin(T, 5.2)
    spots = []
    for j in range(4):
        y = 630 + j * 70
        half = 330 + 70 * j
        for i in range(7):
            x = 800 - half + i * (2 * half / 6)
            spots.append((x, y))
    for (x, y) in spots:
        hit = occupied and abs(x - px) < 110 and y > 690
        if ks > 0.01 and (int(t * 3 + x) % 5 == 0 or hit):
            S.line(d, [(sx, sy + 14), (x, y)], mix(HEAT, S.BG, 0.6), 2, ks)
        col = BAD if hit else (SAFE if learned else HEAT)
        S.circle(d, (x, y), 13 + 2 * (y - 630) / 70, col, None, k=ks, shadow=False)
    if occupied:
        person(d, (px, 810), 0.95, kin(T, 5.2))
    S.pill(d, (800, 560), "invisible infrared spots", 26, HEAT, kin(T, 1.6))
    items = [("Shines spots", "infrared, aimed at the floor", HEAT, 1.8), ("Learns the empty floor", "what 'nobody here' looks like", SAFE, 3.4),
             ("Reflections change", "someone's there: stay open", BAD, 5.8)]
    for q, (a, b, col, st) in enumerate(items):
        card(d, 1380, 300 + q * 170 + drop(T, st, 20), 430, 150, a, b, col, kin(T, st), 32, 24)
    S.pill(d, (300, 300), "one common kind", 26, DARK, kin(T, 0.8))

def s_beam(d, t, dur):
    S.chrome(d, step_title(5, "IN THE DOORWAY"), "A safety beam across the opening", "Infrared light on one side, a receiver on the other. Beam gets through: clear. Beam broken: the door won't close.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    cx, fl, w = 720, 850, 380
    door_front(d, cx, fl, w, 480, 1.0, k)
    yb = 680
    xl, xr = cx - w + 30, cx + w - 30
    S.box(d, (xl - 24, yb - 30, xl + 6, yb + 30), DARK, None, 6, 0, k, shadow=False)
    S.box(d, (xr - 6, yb - 30, xr + 24, yb + 30), DARK, None, 6, 0, k, shadow=False)
    u = prog(T, 3.4, 6.0)
    px = cx - w - 140 + (w + 140) * u
    broken = px > xl + 20 and T > 3.4
    end = (px - 40) if broken else xr
    kb = kin(T, 1.0)
    if kb > 0.01:
        segs = int((end - xl) / 30)
        for i in range(0, segs, 2):
            S.line(d, [(xl + i * 30, yb), (xl + min(end - xl, (i + 1) * 30), yb)], HEAT, 6, kb)
    S.circle(d, (xr + 9, yb - 50), 16, BAD if broken else SAFE, None, k=kb, shadow=False)
    S.text(d, (xr + 9, yb - 90), "receiver", 24, S.DIM, "Bold", "mm", k=kb)
    S.text(d, (xl - 9, yb - 90), "emitter", 24, S.DIM, "Bold", "mm", k=kb)
    person(d, (px, fl), 1.0, kin(T, 3.4), phase=t * 6 if u < 1 else None)
    items = [("Beam gets through", "the way is clear", SAFE, 1.8), ("Beam broken", "the door won't close", BAD, 5.0),
             ("Required by rules", "in many countries: doors push hard", DARK, 7.0)]
    for q, (a, b, col, st) in enumerate(items):
        card(d, 1240, 260 + q * 170 + drop(T, st, 20), 570, 150, a, b, col, kin(T, st), 36, 26)
    S.pill(d, (cx, yb + 60), "invisible to you", 24, HEAT, kin(T, 1.6))

def s_obstacle(d, t, dur):
    S.chrome(d, step_title(5, "IN THE DOORWAY"), "Last line of defence: the motor itself", "Blocked while closing? The motor slows and draws more current: stop and reverse. Power cut? Battery, or push open.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    panel(d, (110, 250, 1100, 860), "MOTOR CURRENT WHILE CLOSING (sketch)", CTRL, k, 26)
    gx0, gx1, gy0, gy1 = 170, 1050, 800, 360
    S.line(d, [(gx0, gy0), (gx1, gy0)], DARK, 4, k)
    S.line(d, [(gx0, gy0), (gx0, gy1)], DARK, 4, k)
    S.text(d, (gx1, gy0 + 24), "time", 24, S.DIM, "Bold", "rm", k=k)
    thr = gy0 - 300
    dashed(d, (gx0, thr), (gx1, thr), BAD, 3, kin(T, 1.0), 14)
    S.text(d, (gx1 - 10, thr - 24), "limit", 24, BAD, "Bold", "rm", k=kin(T, 1.0))
    def cur(u):
        if u < 0.55: return 0.35 + 0.03 * math.sin(u * 40)
        if u < 0.68: return 0.35 + (u - 0.55) / 0.13 * 0.45
        return max(0.1, 0.8 - (u - 0.68) * 4)
    gu = prog(T, 1.4, 6.0)
    pts = [(gx0 + (gx1 - gx0) * (i / 200), gy0 - 380 * cur(i / 200)) for i in range(int(200 * gu) + 1)]
    if len(pts) > 1: S.line(d, pts, CTRL, 6, k)
    if T > 4.6:
        stamp(d, (gx0 + (gx1 - gx0) * 0.66, thr - 70), "STOP + REVERSE", BAD, 32, -4, kin(T, 4.6), popk(T, 4.6))
    # mini door with a bag in the gap
    kd = kin(T, 1.0)
    S.box(d, (1150, 250, 1810, 600), S.PANEL, None, 26, 0, kd)
    gap = 40 + (60 if T < 3.0 else (60 - 20 * prog(T, 3.0, 4.2) + 60 * prog(T, 5.0, 6.4)))
    S.box(d, (1200, 300, 1480 - gap / 2, 560), GLASS, GREY, 6, 4, kd, shadow=False)
    S.box(d, (1480 + gap / 2, 300, 1760, 560), GLASS, GREY, 6, 4, kd, shadow=False)
    S.box(d, (1450, 440, 1510, 560), HEAT, None, 10, 0, kd)
    S.text(d, (1480, 420), "bag", 24, S.DIM, "Bold", "mm", k=kd)
    if T > 5.0:
        S.arrow(d, (1420, 340), (1300, 340), SAFE, 6, kin(T, 5.0))
        S.arrow(d, (1540, 340), (1660, 340), SAFE, 6, kin(T, 5.0))
    kp = kin(T, 7.0)
    S.box(d, (1150, 630, 1810, 860), S.PANEL, None, 26, 0, kp)
    S.text(d, (1480, 675), "POWER CUT? (depends on the model)", 26, S.DIM, "Bold", "mm", k=kp)
    S.pill(d, (1480, 745), "battery keeps it working", 28, SAFE, kin(T, 7.4))
    S.pill(d, (1480, 815), "or panels push open by hand", 28, SAFE, kin(T, 8.0))

# ---------- STEP 6 · CLOSING ----------
def s_close(d, t, dur):
    S.chrome(d, step_title(6, "CLOSING"), "You walk on. Everything says 'clear'", "Radar: moving away, ignored. Spots: clear. Beam: unbroken. Timer: run out. It closes: fast, then slow for the last bit.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    openk = 1.0 - (0.8 * prog(T, 7.0, 8.4) + 0.2 * prog(T, 8.4, 10.6))
    door_front(d, 1360, 850, 360, 480, openk, k)
    u = prog(T, 0.3, 3.0)
    person(d, (1360 + 560 * u, 850), 1.0, k * (1 - prog(T, 2.6, 3.0)), phase=t * 7)
    checks = [("Radar", "you're moving away: ignored", WAVE), ("Presence spots", "clear", SAFE), ("Safety beam", "unbroken", HEAT), ("Timer", "run out", CTRL)]
    for q, (a, b, col) in enumerate(checks):
        st = 1.4 + q * 1.3
        kk = kin(T, st)
        if kk <= 0.01: continue
        y = 270 + q * 140
        S.box(d, (110, y, 900, y + 120), S.PANEL, None, 22, 0, kk)
        tick_mark(d, (175, y + 60), 56, S.GOOD, kk)
        S.text(d, (240, y + 42), a, 36, col, "Bold", "lm", k=kk)
        S.text(d, (240, y + 88), b, 28, S.DIM, "SemiBold", "lm", k=kk)
    S.pill(d, (1360, 300), "fast, then slow for the last few cm", 26, CTRL, kin(T, 7.2))

# ---------- WRAP-UP ----------
def s_replay(d, t, dur):
    S.chrome(d, "REPLAY", "Your walk, from start to finish", "Echo shifts. Beat triggers. Motor opens. Presence and beam guard you. You leave, timer runs out, it closes.", t, dur)
    T = tl(t, dur)
    stages = [("4 m out", f"echo shifts ~{round(FD24)} Hz", WAVE), ("trigger", "beat beats the threshold", HEAT),
              ("opens", "motor, belt, encoder", CTRL), ("doorway", "presence + safety beam", SAFE), ("gone", "timer runs out: close", DARK)]
    S.line(d, [(220, 420), (1700, 420)], S.LINE, 6, kin(T, 0.3))
    u = prog(T, 0.6, 9.0)
    person(d, (220 + 1480 * u, 414), 0.5, kin(T, 0.4), phase=t * 8)
    for q, (a, b, col) in enumerate(stages):
        x = 220 + q * 370
        st = 0.6 + q * 1.7
        kk = kin(T, st)
        S.circle(d, (x, 420), 22, col, None, k=kin(T, 0.4), shadow=False)
        if kk <= 0.01: continue
        y = 500 + drop(T, st, 30)
        S.box(d, (x - 165, y, x + 165, y + 260), S.PANEL, None, 22, 0, kk)
        S.box(d, (x - 165, y, x + 165, y + 18), col, None, 8, 0, kk, shadow=False)
        S.text(d, (x, y + 80), a, 38, S.TXT, "Bold", "mm", k=kk)
        for i, ln in enumerate(style.wrap(b, 16)):
            S.text(d, (x, y + 150 + i * 40), ln, 28, S.DIM, "SemiBold", "mm", k=kk)
    S.pill(d, (960, 300), "all in a few seconds", 30, YOU, kin(T, 9.0))

def s_recap(d, t, dur):
    S.chrome(d, "RECAP", "How an automatic door knows you're coming", "It can't see you. It hears your moving echo or feels your warmth. Timer, presence sensors and motor keep you safe.", t, dur)
    T = tl(t, dur)
    cards = [("1", "Radar", "your moving echo shifts", WAVE), ("2", "Beat", "mix it: a slow wobble", HEAT),
             ("3", "PIR", "your warmth crossing zones", HEAT), ("4", "Controller", "motor, belt, encoder, timer", CTRL),
             ("5", "Presence", "spots + beam see you standing", SAFE), ("6", "Motor sense", "blocked? stop and reverse", BAD)]
    for q, (n, a, b, c) in enumerate(cards):
        st = 0.4 + q * 1.1
        kk = kin(T, st)
        if kk <= 0.01: continue
        col, row = q % 3, q // 3
        x, y = 150 + col * 550, 270 + row * 270 + drop(T, st, 50)
        S.box(d, (x, y, x + 510, y + 230), S.PANEL, None, 24, 0, kk)
        numcircle(d, (x + 70, y + 70), n, c, kk, 40)
        S.text(d, (x + 125, y + 70), a, 42, S.TXT, "Bold", "mm" if False else "lm", k=kk)
        S.text(d, (x + 40, y + 165), b, 30, S.DIM, "SemiBold", "lm", k=kk)

def adder_icon(d, c, s, k, st=None):
    st = st or S
    if k <= 0.01: return
    x, y = c
    for q, b in enumerate("11"):
        st.box(d, (x - 300 * s, y - 120 * s + q * 140 * s, x - 190 * s, y - 20 * s + q * 140 * s), WAVE, None, int(16 * s), 0, k)
        st.text(d, (x - 245 * s, y - 70 * s + q * 140 * s), b, int(60 * s), st.ON_ACCENT, "Bold", "mm", k=k)
        st.line(d, [(x - 190 * s, y - 70 * s + q * 140 * s), (x - 110 * s, y - 70 * s + q * 140 * s)], DARK, max(4, int(8 * s)), k)
    st.box(d, (x - 110 * s, y - 140 * s, x + 110 * s, y + 140 * s), CTRL, None, int(24 * s), 0, k)
    st.text(d, (x, y), "+", int(110 * s), st.ON_ACCENT, "Bold", "mm", k=k)
    st.line(d, [(x + 110 * s, y), (x + 190 * s, y)], DARK, max(4, int(8 * s)), k)
    st.box(d, (x + 190 * s, y - 55 * s, x + 340 * s, y + 55 * s), SAFE, None, int(16 * s), 0, k)
    st.text(d, (x + 265 * s, y), "10", int(60 * s), st.ON_ACCENT, "Bold", "mm", k=k)

def s_end(d, t, dur):
    T = tl(t, dur)
    k = kin(T, 0.3, 0.6)
    S.pill(d, (W // 2, 230 + drop(T, 0.3, 30)), "NEXT EPISODE", 30, S.ACCENT, k)
    S.text(d, (W // 2, 330), "How does a computer", 56, S.TXT, "Bold", "mm", k=kin(T, 0.8, 0.6))
    S.text(d, (W // 2, 400), "add two numbers?", 56, S.TXT, "Bold", "mm", k=kin(T, 0.8, 0.6))
    adder_icon(d, (W // 2, 660 + 8 * math.sin(t * 2)), 1.0, kin(T, 1.8))
    S.text(d, (W // 2, 960), "Subscribe so you don't miss it", 40, S.TXT, "SemiBold", "mm", k=kin(T, 3.0))

SCENES = [("01_hook", s_hook, 12), ("02_cover", s_cover, 12),
          ("03_parts", s_parts, 12), ("04_sensors", s_sensors, 12),
          ("05_radar", s_radar, 12), ("06_doppler", s_doppler, 12), ("07_numbers", s_numbers, 12),
          ("08_mixer", s_mixer, 12), ("09_direction", s_direction, 12),
          ("10_glow", s_glow, 12), ("11_pir", s_pir, 12), ("12_versus", s_versus, 12),
          ("13_controller", s_controller, 12), ("14_holdopen", s_holdopen, 12),
          ("15_still", s_still, 12), ("16_presence", s_presence, 12), ("17_beam", s_beam, 12), ("18_obstacle", s_obstacle, 12),
          ("19_close", s_close, 12), ("20_replay", s_replay, 12), ("21_recap", s_recap, 12), ("22_end", s_end, 8)]

NARRATION = {
 "01_hook": "Walk towards an automatic door, and it slides open before you touch it. It looks like it saw you coming. But here's the thing: most automatic doors can't see you at all. There's no camera, and it has no idea you're a person. So how does it know you're coming? Let's follow one walk through the door, moment by moment.",
 "02_cover": "Here's the plan. About four metres out, a sensor notices you moving. A moment later, the controller decides to open. In the doorway, a second set of sensors makes sure the door never closes on you. And once you've gone, it shuts itself, gently. Let's take it one moment at a time.",
 "03_parts": "Step one: meet the door. Above the glass is a box called the header. Inside, there's an electric motor, a toothed belt, and carriages with little wheels that hang the door panels from a track. A small controller board runs the whole thing. And mounted on the header, looking down at the floor in front, is the sensor.",
 "04_sensors": "Most sliding doors ask two different questions. An activation sensor looks out ahead, and asks: is anyone coming? And presence sensors watch the doorway itself, and ask: is anyone standing here, right now? They sound similar, but they're very different jobs, and in a minute you'll see why the door needs both.",
 "05_radar": "Step two: noticing you. You're about four metres out, walking into the activation zone. Many door sensors are tiny radars. They send out a steady beam of very weak microwaves, typically around ten or twenty four gigahertz, and they listen for the echo bouncing back off everything in front of them: the floor, the walls, and you.",
 "06_doppler": "Here's the clever bit. If you're standing still, your echo comes back at exactly the same frequency it was sent. But if you're walking towards the sensor, each wave crest has a little less distance to travel than the one before. So the echo comes back slightly squashed: a tiny bit higher in frequency. That's the Doppler effect, the same thing that changes the pitch of a passing siren.",
 "07_numbers": "So how tiny is that shift? At twenty four gigahertz, each wave is about one point two centimetres long. Walking at an everyday one point four metres per second, your echo shifts by about two hundred and twenty five hertz. The factor of two is there because the path shrinks both ways, out and back. That's two hundred and twenty five, out of twenty four billion. Less than one part in a hundred million, and the sensor still catches it.",
 "08_mixer": "How does it measure something that small? It doesn't measure the echo directly. Instead, it mixes the echo with a copy of what it's sending. The two almost match, so they drift in and out of step, making a slow beat, like two guitar strings that are slightly out of tune. That beat is the Doppler shift itself: about two hundred and twenty five wobbles a second. If the beat is big enough, that's a trigger.",
 "09_direction": "Better still, many sensors can tell which way you're going. They make two mixer outputs, a quarter of a wave apart. Coming towards the door, one leads the other. Walking away, the order flips. So the door can open for people approaching, and ignore people who are leaving. But if you stand perfectly still, there's no shift at all, and no beat. To this sensor, you've simply vanished.",
 "10_glow": "Step three. Some doors, and lots of motion-sensing lights, use a different trick: passive infrared, or P I R. You glow. Not in light we can see, but in infrared. Your skin is around thirty three degrees, and something that warm gives off most of its glow at a wavelength of about nine or ten micrometres. A P I R sensor sends nothing out at all. It just watches for that glow.",
 "11_pir": "Inside is a pyroelectric crystal, which only makes a voltage when its temperature changes. In front of it, a ribbed plastic lens splits the view into many zones. As you walk from one zone into the next, your warmth flicks on and off the crystal, and out come pulses. Two elements, wired in opposite directions, cancel out slow changes, like the whole room warming up. So only movement counts.",
 "12_versus": "So which is better? Microwave radar is best at things coming straight towards it, but can be fooled by rain or swaying plants. P I R is best at things crossing its zones, and weaker at someone walking straight at it, and sudden heat changes can fool it. But notice the bottom row. Both of them have the same blind spot: someone who is standing still.",
 "13_controller": "Step four: the decision. The sensor's output is really just a switch that says: someone's coming. The controller takes it from there. It powers the motor, and the belt pulls the two panels apart. An encoder on the motor counts its turns, so the controller always knows exactly where the door is. It opens quickly, then slows down near the end, so the panels don't bang.",
 "14_holdopen": "Then it waits. A hold-open timer starts counting down, typically a few seconds, set by whoever installed the door. Every time a sensor still sees someone, the countdown starts again. That's why the door stays open while a whole crowd streams through, and only closes once things go quiet.",
 "15_still": "Step five. Now, you stop right in the doorway to check your phone. Remember the radar's blind spot? You're not moving, so the motion sensor sees nothing. The timer runs out. If that were the only sensor, the door would start closing, right onto you. And that's exactly why it isn't the only sensor.",
 "16_presence": "Presence sensors look for things that are there, not just things that move. One common kind shines invisible infrared light down onto the floor around the doorway, in a pattern of spots, and measures what bounces back. It learns what the empty floor looks like. If something changes the reflections, like a person standing still, it reports presence, and the door stays open.",
 "17_beam": "Many doors add a safety beam across the opening too: an infrared light on one side, aimed at a receiver on the other. While the beam gets through, the way is clear. Break it, and the controller won't close the door. Safety rules in many countries require protection like this, because a closing door can push surprisingly hard.",
 "18_obstacle": "And there's a last line of defence: the motor itself. If the closing door meets something it didn't expect, like a bag, the motor slows down and draws more current. The controller notices, stops, and reverses. And if the power fails? It depends on the model. A battery can keep the door working, or the panels can be pushed open by hand, so people aren't trapped.",
 "19_close": "Step six. You put your phone away, and walk on. The radar sees you moving away, and ignores you. The presence spots are clear. The beam is unbroken. The timer runs out, with nobody around. So the controller closes the doors: quickly at first, then slowly for the last few centimetres.",
 "20_replay": "Let's replay your walk. Four metres out, your moving echo comes back shifted by a couple of hundred hertz. Mixed with the original, that makes a beat big enough to trigger. The motor opens the door. In the doorway, presence sensors and a safety beam watch over you. You leave, the timer runs out, and the door closes. All in a few seconds.",
 "21_recap": "Let's recap! An automatic door can't see you. A radar hears your echo shift as you move, or a P I R sensor feels your warmth crossing its zones. The controller drives the motor and starts a timer. And presence sensors, a safety beam, and the motor itself make sure it never closes on you. Clever, and careful.",
 "22_end": "Next episode: how does a computer add two numbers? We'll build it up from simple logic gates. Subscribe so you don't miss it!",
}
OUTPUT = "how_automatic_doors_work_ep60_narrated.mp4"

def render(name, fn, dur): S.render_to("ep60", name, fn, dur)

if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(S.preview("ep60", SCENES))
