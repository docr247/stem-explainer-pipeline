"""Tech 101, episode 47 Short: the popular explanation of wing lift is wrong  (chalk style, 1080x1920)"""
import math, sys
import numpy as np
import style
from style import clamp, mix, grow
from ep4 import write, sketch_box, A, cross
from ep20 import chalk, chalk_arrow
import wingflow as WF
from ep47 import (view, wing, streamlines, flow_dots, paste_pressure, surface_arrows, lift_arrow, spiral, stag,
                  ALPHA, MU, AIR, LIFT, DOWN, LOWC, HIGHC, WINGF)

V = style.get("chalk", vertical=True)
W, H, FPS = V.W, V.H, V.FPS
VOICE, SPEED, LANG = V.VOICE, V.SPEED, V.LANG
CX = 540
HI, OK, BAD = V.HILITE, V.GOOD, V.BAD


def s_hook(d, t, dur):
    V.headline(d, ["How wings lift:", "you were taught", "it WRONG"], t, V.TXT, 250, 74)
    v = view(CX, 820, 190)
    k = A(t, dur, 0.1, 0.3)
    wing(d, v, k, st=V)
    write(d, (CX, 1020), "\"the air must meet", 50, V.TXT, A(t, dur, 0.3, 0.45), "Bold", "mm", st=V)
    write(d, (CX, 1085), "up again at the back\"", 50, V.TXT, A(t, dur, 0.35, 0.5), "Bold", "mm", st=V)
    cross(d, (CX, 1220), 60, BAD, A(t, dur, 0.55, 0.75), st=V)


def s_race(d, t, dur):
    V.headline(d, ["The top air", "gets there FIRST"], t, HI, 260, 78)
    v = view(CX - 20, 800, 150)
    box = (40, 480, 1040, 1150)
    k = A(t, dur, 0.05, 0.2)
    wing(d, v, k, st=V)
    s0 = stag()
    offs = (-1.6, -1.2, -0.85, -0.55, -0.35, 0.35, 0.55, 0.85, 1.2, 1.6, 2.0)
    ys = [round(s0 + o, 4) for o in offs]
    paths = [WF.trace(y, ALPHA, MU, -3.4) for y in ys]
    tau = 5.0 * A(t, dur, 0.15, 0.85)
    pos = [v(*WF.at_time(p, tau)) for p in paths]
    for p, o in zip(pos, offs):
        col = HI if o > 0 else AIR
        if box[0] <= p[0] <= box[2]:
            V.circle(d, p, 13, mix(V.BG, col, 0.6), col, 3, k)
    write(d, (CX, 1220), "puffs released together", 44, V.DIM, A(t, dur, 0.1, 0.25), "Bold", "mm", st=V)
    V.pill(d, (CX, 1120), "computed: ideal-flow model", 26, V.DIM, A(t, dur, 0.6, 0.7))
    V.caption_v(d, "They never meet up again", t, 1330)


def s_down(d, t, dur):
    V.headline(d, ["A wing turns", "air DOWNWARD"], t, DOWN, 260, 80)
    v = view(CX - 60, 800, 150)
    box = (40, 480, 1040, 1150)
    k = A(t, dur, 0.05, 0.2)
    streamlines(d, v, k * 0.8, box, col=mix(V.BG, AIR, 0.6), width=3, st=V)
    flow_dots(d, v, t, A(t, dur, 0.2, 0.3), box, r=6, st=V)
    wing(d, v, k, st=V)
    chalk_arrow(d, v(2.1, -0.3), v(3.3, -0.75), DOWN, A(t, dur, 0.3, 0.45), 8, V)
    lift_arrow(d, v(-0.4, 0.3), 200 * A(t, dur, 0.45, 0.6), 1.0, st=V, label="UP", size=44)
    V.caption_v(d, "Push air down, air pushes the wing up", t, 1290)


def s_press(d, t, dur):
    V.headline(d, ["Low pressure on top,", "HIGH below"], t, LOWC, 260, 70)
    v = view(CX, 760, 200)
    box = (40, 460, 1040, 1060)
    paste_pressure(d, v, box, A(t, dur, 0.05, 0.25))
    wing(d, v, A(t, dur, 0.02, 0.15), st=V)
    surface_arrows(d, v, A(t, dur, 0.25, 0.45), scale=60, st=V)
    write(d, (CX, 1120), "tilt too far: the air", 48, BAD, A(t, dur, 0.55, 0.68), "Bold", "mm", st=V)
    write(d, (CX, 1185), "breaks away = STALL", 52, BAD, A(t, dur, 0.6, 0.74), "Bold", "mm", st=V)
    V.caption_v(d, "Faster air on top, too", t, 1330)


def s_cta(d, t, dur):
    k = A(t, dur, 0.04, 0.2)
    v = view(CX, 500, 180)
    wing(d, v, k, st=V)
    write(d, (CX, 730), "How wings really", 68, V.TXT, A(t, dur, 0.08, 0.24), "Bold", "mm", st=V)
    write(d, (CX, 830), "make lift", 72, HI, A(t, dur, 0.14, 0.3), "Bold", "mm", st=V)
    k2 = A(t, dur, 0.3, 0.45)
    sketch_box(d, (150, 940, 930, 1070), V.ACCENT, k2, 60, 5, st=V)
    write(d, (CX, 1005), "Watch the full video", 52, V.ACCENT, (k2 - 0.3) / 0.7, "Bold", "mm", st=V)
    bob = 12 * math.sin(t * 4)
    chalk_arrow(d, (CX, 1300 + bob), (CX, 1120 + bob), V.ACCENT, A(t, dur, 0.45, 0.6), 8, V)


SCENES = [("s1", s_hook, 7), ("s2", s_race, 9), ("s3", s_down, 9), ("s4", s_press, 9), ("s5", s_cta, 5)]

NARRATION = {
 "s1": "You were probably taught how wings make lift. The most popular explanation is wrong.",
 "s2": "It says the air over the top must meet the air underneath at the back. It doesn't. In wind tunnels, the top air gets there first.",
 "s3": "What a wing really does is turn air downward. Push air down, and the air pushes the wing up.",
 "s4": "That push shows up as pressure: lower above the wing, higher below. Tilt it too far, and the air breaks away. That's a stall.",
 "s5": "How wings really make lift is in the full video.",
}
OUTPUT = "ep47_short_wing_lift_narrated.mp4"


def render(name, fn, dur): V.render_to("short47", name, fn, dur)


if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(V.preview("short47", SCENES))
