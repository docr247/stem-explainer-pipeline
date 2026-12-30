"""Tech 101, episode 59 Short: wireless charging isn't really wireless  (chalk style, 1080x1920)"""
import math, sys
import numpy as np
import style
from style import clamp, mix
from ep4 import write, sketch_box, A, cross
from ep20 import chalk, chalk_arrow, wave
from ep59 import (coil_side, coil_top, loops, phone_side, pad_side, phone_top, pad_top, bolt, coin, heat_wisps,
                  axis_field, F5, F20, F100, COPPER, FLD, CUR, HEAT)

V = style.get("chalk", vertical=True)
W, H, FPS = V.W, V.H, V.FPS
VOICE, SPEED, LANG = V.VOICE, V.SPEED, V.LANG
CX = 540
HI, OK, BAD = V.HILITE, V.GOOD, V.BAD


def s_hook(d, t, dur):
    V.headline(d, ["Wireless charging", "isn't really", "WIRELESS"], t, V.TXT, 250, 78)
    k = A(t, dur, 0.1, 0.35)
    lift = 120 * A(t, dur, 0.55, 0.75)
    pad_side(d, CX, 900, 700, 70, k, st=V)
    phone_side(d, CX - 300, 820 - lift, 600, 64, k, st=V)
    on = A(t, dur, 0.25, 0.35) * (1 - A(t, dur, 0.55, 0.62))
    bolt(d, (CX, 1080), 80, OK, on, st=V)
    cross(d, (CX, 1080), 50, BAD, A(t, dur, 0.65, 0.75), st=V)
    V.caption_v(d, "lift it a centimetre or two...", t, 1300)


def s_coils(d, t, dur):
    V.headline(d, ["It's two coils", "and a FLIPPING field"], t, V.TXT, 250, 70)
    k = A(t, dur, 0.1, 0.3)
    s_ = math.sin(t * 5)
    coil_side(d, CX, 600, 300, k, sign=0, st=V, r=12)
    write(d, (CX, 540), "coil in the phone", 40, COPPER, k, "Bold", "mm", st=V)
    coil_side(d, CX, 780, 300, k, sign=s_, st=V, r=12)
    write(d, (CX, 1050), "coil in the pad", 40, CUR, k, "Bold", "mm", st=V)
    loops(d, CX, 780, 300, A(t, dur, 0.2, 0.4), s_, n=3, squash=0.75, st=V)
    wave(d, 140, 1150, 800, 45, 8, -t * 5, CUR, A(t, dur, 0.4, 0.6), 5, V)
    write(d, (CX, 1250), "~100,000+ flips a second", 46, HI, A(t, dur, 0.5, 0.65), "Bold", "mm", st=V)
    V.caption_v(d, "a changing field makes a voltage", t, 1330)


def s_fade(d, t, dur):
    V.headline(d, ["The field fades", "FAST"], t, V.TXT, 250, 80)
    x0, y0, w, h = 160, 1060, 760, 560
    k = A(t, dur, 0.1, 0.3)
    chalk(d, [(x0, y0 - h), (x0, y0), (x0 + w, y0)], V.LINE, k, 5, V)
    pts = [(x0 + w * z / 100, y0 - h * axis_field(z)) for z in np.linspace(0, 100, 100)]
    chalk(d, pts, FLD, A(t, dur, 0.2, 0.5), 7, V)
    for i, (z, f, lab) in enumerate(((20, F20, "2 cm: about a third"), (100, F100, "10 cm: under 1%"))):
        kk = A(t, dur, 0.5 + i * 0.15, 0.6 + i * 0.15)
        px, py = x0 + w * z / 100, y0 - h * f
        V.circle(d, (px, py), 12, HI, None, 2, kk)
        write(d, (px + 26 if i == 0 else px, py - 40 if i == 0 else py - 60), lab, 42, HI, kk, "Bold", "lm" if i == 0 else "rm", st=V)
    write(d, (CX, 1120), "distance from the coil", 36, V.DIM, k, "Regular", "mm", st=V)
    write(d, (CX, 1175), "simple model, 4 cm coil", 30, V.DIM, A(t, dur, 0.6, 0.7), "Regular", "mm", st=V)
    V.caption_v(d, "it needs millimetres, not metres", t, 1330)


def s_heat(d, t, dur):
    V.headline(d, ["More of it", "turns to HEAT"], t, V.TXT, 250, 80)
    k = A(t, dur, 0.1, 0.3)
    pad_top(d, (CX, 760), 280, k, st=V)
    coil_top(d, (CX, 760), 200, 5, COPPER, k, 5, st=V)
    hot = A(t, dur, 0.3, 0.7)
    coin(d, (CX + 30, 740), 80, A(t, dur, 0.2, 0.35), hot, st=V)
    heat_wisps(d, CX - 60, CX + 120, 640, t, hot, n=3, st=V, hgt=90)
    write(d, (CX, 1110), "and it heats stray metal", 48, HEAT, A(t, dur, 0.4, 0.55), "Bold", "mm", st=V)
    write(d, (CX, 1180), "so pads check for it", 48, OK, A(t, dur, 0.6, 0.75), "Bold", "mm", st=V)
    V.caption_v(d, "heat, not wireless, ages batteries", t, 1300)


def s_cta(d, t, dur):
    coil_top(d, (CX - 150, 560), 120, 4, COPPER, A(t, dur, 0.04, 0.25), 5, st=V)
    coil_top(d, (CX + 150, 560), 120, 4, COPPER, A(t, dur, 0.08, 0.3), 5, st=V)
    write(d, (CX, 830), "How wireless charging", 62, V.TXT, A(t, dur, 0.08, 0.24), "Bold", "mm", st=V)
    write(d, (CX, 930), "really works", 72, HI, A(t, dur, 0.14, 0.3), "Bold", "mm", st=V)
    k2 = A(t, dur, 0.3, 0.45)
    sketch_box(d, (150, 1030, 930, 1160), V.ACCENT, k2, 60, 5, st=V)
    write(d, (CX, 1095), "Watch the full video", 52, V.ACCENT, (k2 - 0.3) / 0.7, "Bold", "mm", st=V)
    bob = 12 * math.sin(t * 4)
    chalk_arrow(d, (CX, 1400 + bob), (CX, 1210 + bob), V.ACCENT, A(t, dur, 0.45, 0.6), 8, V)


SCENES = [("s1", s_hook, 6), ("s2", s_coils, 10), ("s3", s_fade, 10), ("s4", s_heat, 10), ("s5", s_cta, 5)]

NARRATION = {
 "s1": "Wireless charging isn't really wireless. Lift your phone a centimetre or two off the pad, and it stops.",
 "s2": "Inside are two coils. The pad flips the current in its coil a hundred thousand times a second or more, and that changing magnetic field pushes a voltage around the coil in your phone.",
 "s3": "But the field fades fast. In a simple model, two centimetres away it's down to about a third, and at ten centimetres, under one percent. So the coils must almost touch.",
 "s4": "And more energy turns into heat than with a cable. It can even heat a stray coin, so pads check for metal. It's that heat, not the wireless part, that ages batteries.",
 "s5": "How wireless charging really works is in the full video.",
}
OUTPUT = "ep59_short_wireless_charging_narrated.mp4"


def render(name, fn, dur): V.render_to("short59", name, fn, dur)


if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(V.preview("short59", SCENES))
