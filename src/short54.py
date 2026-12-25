"""Tech 101, episode 54 Short: space isn't cold enough for an infrared telescope. Style: paper, vertical."""
import math, sys
import numpy as np
import style
from style import clamp, prog, pop, mix
from ep5 import stamp, tick_mark, cross_mark
from ep15 import dashed, dot, poly
from ep54 import (sun, earth, moon, wavy, thermo, scope_side, galaxy, hexmirror, kin, popk,
                  HEAT, COLD, SUNC, SIG, ORBIT, GOLD, SHIELD, SKY, R10)

V = style.get("paper", vertical=True)
W, H, FPS = V.W, V.H, V.FPS
VOICE, SPEED, LANG = V.VOICE, V.SPEED, V.LANG
CX = 500                                   # centre of the safe area (x 70..930)

def tl(t, dur): return t * 8.0 / max(dur, 1e-6)

def s_hook(d, t, dur):
    V.headline(d, ["Space isn't", "cold enough", "for this telescope"], t, V.TXT, 250, 80)
    T = tl(t, dur)
    k = kin(T, 0.3)
    sun(d, (150, 1120), 60, k, t, st=V)
    scope_side(d, 450, 1040, 0.8, k, t, st=V)
    thermo(d, 840, 560, 200, prog(T, 1.4, 2.6) * 0.9, HEAT, kin(T, 1.2), st=V)
    V.text(d, (840, 860), "80 °C+", 46, HEAT, "Bold", "mm", k=kin(T, 2.4))
    V.text(d, (840, 530), "sunny side", 28, HEAT, "Bold", "mm", k=kin(T, 1.2))
    if T > 3.2:
        stamp(d, (CX, 1250), "SHADY SIDE: −233 °C", COLD, 46, -4, kin(T, 3.2), popk(T, 3.2), st=V)
    V.caption_v(d, "So why does it need a giant sunshade?", t, 1350)

def s_glow(d, t, dur):
    V.headline(d, ["Warm things", "glow in infrared"], t, V.TXT, 270, 80)
    T = tl(t, dur)
    k = kin(T, 0.3)
    for j, (lab, glow, st) in enumerate((("room temperature", 1.0, 0.4), ("40 kelvin", 0.0, 2.6))):
        kk = kin(T, st)
        if kk <= 0.01: continue
        x0 = 80 + j * 430
        V.box(d, (x0, 440, x0 + 410, 1010), SKY, None, 26, 0, kk)
        V.text(d, (x0 + 205, 480), lab, 32, (240, 240, 250), "Bold", "mm", k=kk)
        scope_side(d, x0 + 205, 930, 0.4, kk, t, glow=glow, bus=False, st=V)
        gx, gy = x0 + 300, 580
        if j == 0:
            for q in range(10):
                a = q / 10 * 2 * math.pi + t
                V.circle(d, (gx + 26 * math.cos(a), gy + 20 * math.sin(a)), 16, mix(HEAT, SKY, 0.45), None, k=kk * 0.8, shadow=False)
            galaxy(d, (gx, gy), 20, kk * 0.3, t, st=V)
            cross_mark(d, (x0 + 205, 1060), 60, V.BAD, kin(T, st + 1.2), st=V)
        else:
            galaxy(d, (gx, gy), 26, kk, t, st=V)
            tick_mark(d, (x0 + 205, 1060), 60, V.GOOD, kin(T, st + 1.2), st=V)
    V.pill(d, (CX, 1160), f"~{R10 / 1e12:.0f} trillion× less glow at 10 µm", 34, SUNC, kin(T, 4.6))
    V.caption_v(d, "A warm telescope blinds itself.", t, 1270)

def s_shield(d, t, dur):
    V.headline(d, ["Five thin layers", "of sunshield"], t, V.TXT, 270, 80)
    T = tl(t, dur)
    k = kin(T, 0.3)
    V.box(d, (80, 420, 920, 1080), V.PANEL, None, 26, 0, k)
    cx, cy = CX, 760
    for i in range(5):
        col = mix(mix(HEAT, SHIELD, 0.4), mix(COLD, SHIELD, 0.3), i / 4)
        xs = np.linspace(cx - 380, cx + 380, 30)
        V.line(d, [(x, cy + (2 - i) * 22 * (1 + 1.8 * ((x - cx) / 380) ** 2)) for x in xs], col, 8, kin(T, 0.6 + i * 0.3))
    for q in range(3):
        x = cx - 160 + q * 160
        wavy(d, (x - 40, 990), (x, cy + 52), SUNC, kin(T, 2.2), 8, 30, t * 6, 5, st=V, frac=prog(T, 2.2, 3.0))
    for side in (-1, 1):
        for i in range(3):
            ym = cy + (1.5 - i) * 22 * 2.6
            wavy(d, (cx + side * 280, ym), (cx + side * 400, ym), HEAT, kin(T, 3.2 + i * 0.3), 5, 20, t * 6, 4, st=V)
    V.pill(d, (cx, 480), "heat escapes out the sides", 32, HEAT, kin(T, 3.6))
    V.text(d, (cx, 610), "−233 °C up here", 44, COLD, "Bold", "mm", k=kin(T, 4.6))
    V.text(d, (cx, 1035), "80 °C+ down here", 44, HEAT, "Bold", "mm", k=kin(T, 4.2))
    V.caption_v(d, "Each layer is colder than the last.", t, 1200)

def s_orbit(d, t, dur):
    V.headline(d, ["Then hide", "1.5 million km out"], t, V.TXT, 270, 80)
    T = tl(t, dur)
    k = kin(T, 0.3)
    V.box(d, (80, 420, 920, 1080), SKY, None, 26, 0, k)
    V.text(d, (900, 455), "not to scale", 24, (200, 205, 225), "Bold", "rm", k=k)
    ys = 650
    sun(d, (170, ys), 60, k, t, st=V)
    V.line(d, [(240, ys), (880, ys)], (90, 96, 130), 3, k)
    ec = (520, ys)
    earth(d, ec, 34, kin(T, 0.6), st=V)
    V.circle(d, ec, 90, None, (110, 116, 150), 3, k=kin(T, 0.8))
    moon(d, (ec[0] + 90 * math.cos(t * 0.6), ys + 90 * math.sin(t * 0.6)), 12, kin(T, 0.8), st=V)
    lp = (800, ys)
    kl = kin(T, 1.6)
    for i in range(5):
        V.line(d, [(lp[0] - 16 + i * 6, ys - 70), (lp[0] - 16 + i * 6, ys + 70)], mix(mix(HEAT, SHIELD, 0.5), mix(COLD, SHIELD, 0.4), i / 4), 4, kl)
    V.line(d, [(lp[0] + 26, ys - 40), (lp[0] + 60, ys - 40)], GOLD, 8, kl)
    V.text(d, (lp[0], ys + 110), "L2", 44, ORBIT, "Bold", "mm", k=kl)
    V.pill(d, (CX, 820), "Sun, Earth, Moon: all on one side", 32, V.GOOD, kin(T, 2.6))
    V.pill(d, (CX, 910), "radiators glow heat to the dark", 32, HEAT, kin(T, 3.6))
    V.pill(d, (CX, 1000), "a cryocooler: below 7 K", 32, COLD, kin(T, 4.6))
    V.caption_v(d, "One shield blocks all three.", t, 1200)

def s_cta(d, t, dur):
    T = tl(t, dur)
    V.headline(d, ["How space", "telescopes", "stay cold"], t, V.TXT, 330, 80)
    p = popk(T, 1.2)
    if p > 0.02:
        V.box(d, (CX - 330 * p, 900 - 70 * p, CX + 330 * p, 900 + 70 * p), V.HILITE, None, 70, 0, min(1, p * 1.5))
        V.text(d, (CX, 900), "Watch the full video", 54, V.ON_ACCENT, "Bold", "mm", k=kin(T, 1.6, 0.3))
    V.arrow(d, (CX, 1160), (CX, 1000), V.HILITE, 10, kin(T, 2.0))
    V.text(d, (CX, 1240), "shield, orbit, radiators, coolers", 40, V.DIM, "Bold", "mm", k=kin(T, 2.4))

SCENES = [("s1", s_hook, 6), ("s2", s_glow, 8), ("s3", s_shield, 8), ("s4", s_orbit, 8), ("s5", s_cta, 4)]

NARRATION = {
 "s1": "This telescope is in space, but space isn't cold enough for it. Its sunny side tops eighty degrees Celsius. Its shady side sits at minus two hundred and thirty three. Here's why.",
 "s2": "Warm things glow in infrared. So a telescope at room temperature would glow brightest right where it's trying to look, and blind itself. Cool it to forty kelvin, and that glow almost vanishes.",
 "s3": "So it hides behind a sunshield: five thin, shiny layers with gaps between them. Heat escapes out of the sides, so each layer is colder than the last.",
 "s4": "Then it goes one and a half million kilometres out, where the Sun, Earth and Moon are all on one side. Radiators glow leftover heat into space, and a cryocooler chills the coldest camera.",
 "s5": "The full story of how it stays cold is in the full video.",
}
OUTPUT = "ep54_short_space_not_cold_enough_narrated.mp4"

def render(name, fn, dur): V.render_to("short54", name, fn, dur)

if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(V.preview("short54", SCENES))
