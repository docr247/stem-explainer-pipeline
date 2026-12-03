"""Tech 101, episode 27 Short: your chip was printed with light. Style: paper, vertical."""
import math, sys
import numpy as np
import style
from style import clamp, prog, pop, grow, mix
from ep5 import stamp, tick_mark, cross_mark
from ep15 import dot, poly
from ep27 import (SI, SI_D, QUARTZ, HOT, LIGHT, RESIST, OXIDE, COPPER, NDOPE, GATE, OK, DARK, kin, drop, popk,
                  wafer, ingot_v, rock, beam, chip_pkg)

V = style.get("paper", vertical=True)
W, H, FPS = V.W, V.H, V.FPS
VOICE, SPEED, LANG = V.VOICE, V.SPEED, V.LANG
CX = 500                                   # centre of the safe area (x 70..930)

def tl(t, dur): return t * 8.0 / max(dur, 1e-6)

def s_hook(d, t, dur):
    V.headline(d, ["Your chip was", "printed with light"], t, V.TXT, 280, 82)
    T = tl(t, dur)
    k = kin(T, 0.3)
    lit = int(t * 3)
    wafer(d, (CX, 760), 330, k, dies=prog(T, 0.4, 2.6), n=10, st=V,
          colf=lambda i, j, idx: mix(SI_D, LIGHT, 0.6) if (idx * 7 + lit) % 19 == 0 else None)
    if T > 3.6:
        rock(d, (230, 1180), 70, QUARTZ, kin(T, 3.6), seed=3, st=V)
        V.arrow(d, (330, 1180), (430, 1180), V.LINE, 6, kin(T, 3.9))
        stamp(d, (680, 1180), "it started as rock", HOT, 44, -4, kin(T, 4.2), popk(T, 4.2), st=V)
    V.caption_v(d, "It started out as quartz rock.", t, 1330)

def s_crystal(d, t, dur):
    V.headline(d, ["Pure silicon,", "one crystal"], t, SI, 280, 88)
    T = tl(t, dur)
    k = kin(T, 0.3)
    surf = 1100
    V.box(d, (230, 1010, 770, 1230), mix(QUARTZ, V.LINE, 0.15), None, 60, 0, k)
    V.box(d, (260, surf, 740, 1200), mix(HOT, (250, 200, 80), 0.3 + 0.15 * math.sin(t * 3)), None, 40, 0, k, shadow=False)
    u = prog(T, 0.8, 6.0)
    top = surf - 40 - 520 * u
    V.box(d, (CX - 10, 450, CX + 10, top), V.LINE, None, 4, 0, k, shadow=False)
    ingot_v(d, CX, top, surf + 4, 60 + 160 * prog(T, 1.2, 3.0), k, phase=t * 0.35, st=V)
    V.pill(d, (CX, 1275), "99.9999999% pure", 40, HOT, kin(T, 3.0))
    V.caption_v(d, "Grown from the melt, then sliced.", t, 1360)

def s_print(d, t, dur):
    V.headline(d, ["Light prints", "each layer"], t, LIGHT, 280, 88)
    T = tl(t, dur)
    k = kin(T, 0.3)
    on = kin(T, 1.0)
    V.box(d, (CX - 160, 440, CX + 160, 510), DARK, None, 16, 0, k)
    V.text(d, (CX, 475), "UV light", 34, (250, 250, 255), "Bold", "mm", k=k)
    beam(d, (CX - 150, CX + 150, 510), (CX - 220, CX + 220, 590), LIGHT, 0.35, on, st=V)
    V.box(d, (CX - 260, 590, CX + 260, 622), mix(V.PANEL, OXIDE, 0.25), None, 6, 0, k, shadow=False)
    for j in range(6):
        V.box(d, (CX - 240 + j * 84, 590, CX - 196 + j * 84, 622), DARK, None, 2, 0, k, shadow=False)
    V.text(d, (CX + 280, 606), "mask", 34, V.TXT, "Bold", "lm", k=k)
    beam(d, (CX - 220, CX + 220, 622), (CX - 180, CX + 180, 690), LIGHT, 0.3, on, st=V)
    for j in range(3):
        y = 710 + j * 56
        pts = [(CX + (200 - j * 20) * math.cos(a), y + 24 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 60)]
        poly(d, pts, mix(OXIDE, (255, 255, 255), 0.4), k, shadow=False, st=V)
    V.text(d, (CX + 230, 766), "lenses", 34, V.TXT, "Bold", "lm", k=k)
    beam(d, (CX - 130, CX + 130, 860), (CX - 50, CX + 50, 990), LIGHT, 0.45, on, st=V)
    pts = [(CX + 320 * math.cos(a), 1010 + 36 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 80)]
    poly(d, pts, SI, k, st=V)
    V.text(d, (CX, 1090), "wafer", 36, V.TXT, "Bold", "mm", k=k)
    if T > 4.4:
        stamp(d, (CX, 1200), "repeat, dozens of times", HOT, 44, -4, kin(T, 4.4), popk(T, 4.4), st=V)
    V.caption_v(d, "Mask, light, lenses, etch. Repeat.", t, 1340)

def s_switch(d, t, dur):
    V.headline(d, ["Billions of", "tiny switches"], t, NDOPE, 280, 88)
    T = tl(t, dur)
    k = kin(T, 0.3)
    layers = [(10, 22, 1020), (8, 30, 960), (6, 40, 890), (4, 54, 800), (3, 66, 690)]
    nl = int(prog(T, 1.6, 5.0) * len(layers) + 0.999)
    V.box(d, (90, 1100, 910, 1170), mix(SI, (232, 224, 210), 0.35), None, 10, 0, k)
    for j in range(13):
        gx = 110 + j * 62
        V.box(d, (gx, 1060, gx + 26, 1100), GATE, None, 4, 0, k, shadow=False)
    for li, (n, h, y) in enumerate(layers[:nl]):
        kk = kin(T, 1.6 + li * 0.7)
        pitch = 820 / n
        for j in range(n):
            wx = 90 + j * pitch + pitch * 0.18
            V.box(d, (wx, y - h / 2, wx + pitch * 0.64, y + h / 2), COPPER, None, max(2, int(h / 5)), 0, kk, shadow=False)
    V.text(d, (CX, 560), "copper wiring above", 46, COPPER, "Bold", "mm", k=kin(T, 2.0))
    V.text(d, (CX, 1220), "transistors below", 46, NDOPE, "Bold", "mm", k=k)
    V.caption_v(d, "Joined by 10+ layers of copper.", t, 1340)

def s_cta(d, t, dur):
    T = tl(t, dur)
    V.headline(d, ["From rock", "to chip"], t, V.TXT, 330, 96)
    p = popk(T, 1.2)
    if p > 0.02:
        V.box(d, (CX - 330 * p, 900 - 70 * p, CX + 330 * p, 900 + 70 * p), V.HILITE, None, 70, 0, min(1, p * 1.5))
        V.text(d, (CX, 900), "Watch the full video", 54, V.ON_ACCENT, "Bold", "mm", k=kin(T, 1.6, 0.3))
    V.arrow(d, (CX, 1160), (CX, 1000), V.HILITE, 10, kin(T, 2.0))
    V.text(d, (CX, 1240), "7 steps, start to finish", 48, V.DIM, "Bold", "mm", k=kin(T, 2.4))

SCENES = [("s1", s_hook, 6), ("s2", s_crystal, 8), ("s3", s_print, 8), ("s4", s_switch, 8), ("s5", s_cta, 4)]

NARRATION = {
 "s1": "The chip in your phone was printed with light. And it started out as quartz rock.",
 "s2": "First, the silicon is purified to nine nines. Then it's grown into one giant crystal, and sliced into thin wafers.",
 "s3": "Next, light shines through a mask, and lenses shrink the pattern onto the wafer. Etch it, add a layer, and repeat, dozens of times.",
 "s4": "That builds billions of tiny transistor switches, wired together by more than ten layers of copper.",
 "s5": "The whole journey, from rock to chip, is in the full video.",
}
OUTPUT = "ep27_short_chip_printed_with_light_narrated.mp4"

def render(name, fn, dur): V.render_to("short27", name, fn, dur)

if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(V.preview("short27", SCENES))
