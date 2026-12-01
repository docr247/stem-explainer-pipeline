"""Tech 101, episode 20 Short: your headphones erase noise by adding sound  (chalk style, 1080x1920)"""
import math, sys
import style
from style import clamp, ease, prog, mix
from ep4 import write, sketch_box, A, cross, tick, lerp
from ep20 import chalk, chalk_arrow, wave, baseline, mic, driver, headphones

V = style.get("chalk", vertical=True)
W, H, FPS = V.W, V.H, V.FPS
VOICE, SPEED, LANG = V.VOICE, V.SPEED, V.LANG
CX = 500
NOISE, ANTI, SUM, HI = V.BAD, V.ACCENT, V.GOOD, V.HILITE


def s_hook(d, t, dur):
    V.headline(d, ["Your headphones", "fight noise", "with MORE sound"], t, V.TXT, 260, 80)
    k = A(t, dur, 0.1, 0.25)
    headphones(d, CX, 820, k, st=V, s=1.6)
    on = A(t, dur, 0.5, 0.7)
    wave(d, 130, 1150, 740, 60 * (1 - 0.85 * on), 4, -t * 6, NOISE if on < 0.5 else SUM, A(t, dur, 0.2, 0.3), 5, st=V)
    V.caption_v(d, "So how does adding sound make it quieter?", t, 1330)


def s_flip(d, t, dur):
    V.headline(d, ["Play the", "OPPOSITE wave"], t, ANTI, 270, 86)
    ph = -t * 5
    k1 = A(t, dur, 0.05, 0.2)
    write(d, (110, 560), "noise", 40, NOISE, k1, "Bold", "lm", st=V)
    wave(d, 110, 660, 820, 60, 2.5, ph, NOISE, k1, 5, st=V)
    k2 = A(t, dur, 0.25, 0.4)
    write(d, (110, 790), "anti-noise", 40, ANTI, k2, "Bold", "lm", st=V)
    wave(d, 110, 890, 820, 60, 2.5, ph + math.pi, ANTI, k2, 5, st=V)
    k3 = A(t, dur, 0.5, 0.6)
    c = A(t, dur, 0.55, 0.8)
    write(d, (110, 1020), "at your ear", 40, SUM, k3, "Bold", "lm", st=V)
    baseline(d, 110, 1120, 820, k3, st=V)
    wave(d, 110, 1120, 820, 60 * (1 - c), 2.5, ph, SUM, k3, 5, st=V)
    V.caption_v(d, "High where the noise is low. They cancel.", t, 1330)


def s_mics(d, t, dur):
    V.headline(d, ["Mics listen", "outside and in"], t, V.TXT, 270, 84)
    k = A(t, dur, 0.05, 0.2)
    # a simple ear cup, vertical layout
    chalk(d, [(800, 560), (330, 560), (260, 630), (260, 1100), (330, 1170), (800, 1170)], V.LINE, k, 7, V)
    driver(d, 520, 865, 260, k, V, facing=1, move=4 * math.sin(t * 20))
    km = A(t, dur, 0.2, 0.32)
    mic(d, (190, 740), km, HI, V, s=1.4)
    write(d, (190, 680), "outside", 36, HI, km, "Bold", "mm", st=V)
    ki = A(t, dur, 0.4, 0.52)
    mic(d, (720, 1030), ki, ANTI, V, s=1.4)
    write(d, (720, 1120), "inside", 36, ANTI, ki, "Bold", "mm", st=V)
    kc = A(t, dur, 0.6, 0.7)
    sketch_box(d, (320, 1010, 480, 1100), HI, kc, 10, 4, st=V)
    write(d, (400, 1055), "chip", 34, HI, kc, "Bold", "mm", st=V)
    V.caption_v(d, "One hears it coming. One checks the result.", t, 1330)


def s_lows(d, t, dur):
    V.headline(d, ["Best on", "LOW hums"], t, SUM, 270, 96)
    k1 = A(t, dur, 0.05, 0.2)
    write(d, (110, 580), "engine rumble", 44, SUM, k1, "Bold", "lm", st=V)
    wave(d, 110, 690, 820, 60, 1.2, -t * 2, SUM, k1, 5, st=V)
    tick(d, (900, 580), 26, SUM, k1, V)
    k2 = A(t, dur, 0.4, 0.55)
    write(d, (110, 860), "voices, clatter", 44, NOISE, k2, "Bold", "lm", st=V)
    f = lambda u: (math.sin(u * 55) * 0.5 + math.sin(u * 21 + 1) * 0.3) * (1.6 if 0.55 < u < 0.62 else 0.7)
    wave(d, 110, 980, 820, 60, 1, 0, NOISE, k2, 4, st=V, f=f)
    cross(d, (900, 860), 26, NOISE, k2, V)
    write(d, (CX, 1130), "long waves forgive tiny delays", 38, HI, A(t, dur, 0.65, 0.78), "Bold", "mm", st=V)
    V.caption_v(d, "The cushions block the rest.", t, 1330)


def s_cta(d, t, dur):
    k = A(t, dur, 0.04, 0.2)
    headphones(d, CX, 430, k, st=V, s=1.0)
    write(d, (CX, 660), "How noise", 76, V.TXT, A(t, dur, 0.08, 0.24), "Bold", "mm", st=V)
    write(d, (CX, 760), "cancelling", 76, V.TXT, A(t, dur, 0.14, 0.3), "Bold", "mm", st=V)
    write(d, (CX, 860), "really works", 76, HI, A(t, dur, 0.2, 0.36), "Bold", "mm", st=V)
    k2 = A(t, dur, 0.3, 0.45)
    sketch_box(d, (150, 960, 850, 1090), V.ACCENT, k2, 60, 5, st=V)
    write(d, (CX, 1025), "Watch the full video", 52, V.ACCENT, (k2 - 0.3) / 0.7, "Bold", "mm", st=V)
    bob = 12 * math.sin(t * 4)
    chalk_arrow(d, (CX, 1280 + bob), (CX, 1120 + bob), V.ACCENT, A(t, dur, 0.45, 0.6), 8, V)


SCENES = [("s1", s_hook, 6), ("s2", s_flip, 9), ("s3", s_mics, 9), ("s4", s_lows, 9), ("s5", s_cta, 5)]

NARRATION = {
 "s1": "Your noise-cancelling headphones fight noise by adding more sound. So how does that make it quieter?",
 "s2": "They play the opposite wave: high pressure exactly when the noise is low. Add the two together, and at your ear, they cancel.",
 "s3": "A mic on the outside hears the noise coming. A mic on the inside checks what's left. And a fast chip works out the anti-noise.",
 "s4": "It works best on steady, low hums, like engines, because long waves forgive tiny delays. The cushions block the rest.",
 "s5": "How noise cancelling really works, step by step, in the full video.",
}
OUTPUT = "ep20_short_noise_with_noise_narrated.mp4"


def render(name, fn, dur): V.render_to("short20", name, fn, dur)


if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(V.preview("short20", SCENES))
