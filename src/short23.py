"""Tech 101, episode 23 Short: your microwave shakes water molecules  (chalk style, 1080x1920)"""
import math, sys
import style
from style import clamp, ease, prog, mix
from ep4 import write, sketch_box, A, cross, tick, lerp
from ep20 import chalk, chalk_arrow, wave, baseline
from ep23 import oven, mug, magnetron, spokes, h2o, food_xs, door_mesh

V = style.get("chalk", vertical=True)
W, H, FPS = V.W, V.H, V.FPS
VOICE, SPEED, LANG = V.VOICE, V.SPEED, V.LANG
CX = 500
WAVE, HEAT, HI, OK = V.ACCENT, V.BAD, V.HILITE, V.GOOD


def s_hook(d, t, dur):
    V.headline(d, ["Your microwave", "SHAKES", "your food"], t, V.TXT, 260, 84)
    k = A(t, dur, 0.1, 0.25)
    win = oven(d, (120, 640, 880, 1080), k, t, A(t, dur, 0.3, 0.4), st=V, display="0:30")
    mug(d, (win[0] + win[2]) / 2, win[3] - 40, k, A(t, dur, 0.5, 0.7), t, st=V, s=0.8)
    V.caption_v(d, "So what's really going on in there?", t, 1200)


def s_mag(d, t, dur):
    V.headline(d, ["A magnetron", "makes 12 cm waves"], t, WAVE, 270, 80)
    k = A(t, dur, 0.05, 0.2)
    magnetron(d, k, t, c=(CX, 760), R=210, glow=A(t, dur, 0.3, 0.5), st=V)
    spokes(d, t, A(t, dur, 0.15, 0.3), c=(CX, 760), R=210, st=V)
    wave(d, 110, 1100, 820, 50, 2, -t * 5, WAVE, A(t, dur, 0.45, 0.6), 5, st=V)
    write(d, (CX, 1200), "2.45 GHz", 56, HI, A(t, dur, 0.55, 0.65), "Bold", "mm", st=V)
    V.caption_v(d, "Electrons swirl past cavities that ring.", t, 1300)


def s_flip(d, t, dur):
    V.headline(d, ["Water molecules", "FLIP back and forth"], t, HEAT, 270, 76)
    k = A(t, dur, 0.05, 0.2)
    lag = math.sin(t * 2.2 - 0.5)
    for r in range(4):
        for c in range(4):
            ang = (-math.pi / 2) * (1 if lag >= 0 else -1) * min(1, abs(lag) * 2) + 0.4 * math.sin(r * 3 + c * 5) + 0.15 * math.sin(t * 7 + r + c)
            h2o(d, (200 + c * 200, 560 + r * 160), ang, 1.0, k, V)
    write(d, (CX, 1240), "about 4.9 billion flips a second", 40, HI, A(t, dur, 0.5, 0.62), "Bold", "mm", st=V)
    V.caption_v(d, "The jostling turns into heat.", t, 1330)


def s_depth(d, t, dur):
    V.headline(d, ["Outside first,", "then inwards"], t, V.TXT, 270, 84)
    k = A(t, dur, 0.05, 0.2)
    food_xs(d, (190, 560, 810, 1100), k, A(t, dur, 0.15, 0.45), A(t, dur, 0.55, 0.95), V)
    for (a, b) in (((100, 830), (180, 830)), ((900, 830), (820, 830))):
        chalk_arrow(d, a, b, WAVE, A(t, dur, 0.1, 0.2), 6, V)
    write(d, (CX, 1190), "not inside out!", 48, HEAT, A(t, dur, 0.6, 0.7), "Bold", "mm", st=V)
    V.caption_v(d, "That's why you stir and let it stand.", t, 1300)


def s_cta(d, t, dur):
    k = A(t, dur, 0.04, 0.2)
    oven(d, (250, 300, 750, 590), k, t, 0.5, st=V)
    write(d, (CX, 690), "How a microwave", 72, V.TXT, A(t, dur, 0.08, 0.24), "Bold", "mm", st=V)
    write(d, (CX, 790), "really heats", 72, V.TXT, A(t, dur, 0.14, 0.3), "Bold", "mm", st=V)
    write(d, (CX, 890), "your food", 72, HI, A(t, dur, 0.2, 0.36), "Bold", "mm", st=V)
    k2 = A(t, dur, 0.3, 0.45)
    sketch_box(d, (150, 980, 850, 1110), V.ACCENT, k2, 60, 5, st=V)
    write(d, (CX, 1045), "Watch the full video", 52, V.ACCENT, (k2 - 0.3) / 0.7, "Bold", "mm", st=V)
    bob = 12 * math.sin(t * 4)
    chalk_arrow(d, (CX, 1300 + bob), (CX, 1140 + bob), V.ACCENT, A(t, dur, 0.45, 0.6), 8, V)


SCENES = [("s1", s_hook, 6), ("s2", s_mag, 9), ("s3", s_flip, 9), ("s4", s_depth, 9), ("s5", s_cta, 5)]

NARRATION = {
 "s1": "Your microwave doesn't heat food with fire. It shakes it. So what's really going on in there?",
 "s2": "A magnetron sends electrons swirling past cavities that ring, like blowing across a bottle. Out come waves about twelve centimetres long.",
 "s3": "Those waves flip water molecules back and forth, about four point nine billion times a second. All that jostling turns into heat.",
 "s4": "The outer layer heats first, and the heat creeps inwards. It doesn't cook from the inside out. That's why you stir, and let it stand.",
 "s5": "How a microwave really heats your food, step by step, in the full video.",
}
OUTPUT = "ep23_short_microwave_shakes_narrated.mp4"


def render(name, fn, dur): V.render_to("short23", name, fn, dur)


if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(V.preview("short23", SCENES))
