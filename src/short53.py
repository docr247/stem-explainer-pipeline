"""Tech 101, episode 53 Short: your cable cancels noise with subtraction  (chalk style, 1080x1920)"""
import math, sys
import style
from style import clamp, mix
from ep4 import write, sketch_box, A
from ep20 import chalk, chalk_arrow
from ep53 import twisted, straight_pair, plot, bit, noise, zap, receiver, CA, CB, NZ, DF, VA, VB, VN, DIFF0, DIFF1

V = style.get("chalk", vertical=True)
W, H, FPS = V.W, V.H, V.FPS
VOICE, SPEED, LANG = V.VOICE, V.SPEED, V.LANG
CX = 540
HI, OK, BAD = V.HILITE, V.GOOD, V.BAD
sg = lambda u: 1 if bit(u) else -1


def s_hook(d, t, dur):
    V.headline(d, ["Your cable cancels", "noise with", "SUBTRACTION"], t, V.TXT, 250, 76)
    twisted(d, 90, 990, 760, 40, 6, A(t, dur, 0.1, 0.4), width=10, phase=-t * 3, st=V)
    flick = 0.5 + 0.5 * math.sin(t * 13)
    for x in (250, 540, 830):
        zap(d, (x + 40, 560), (x, 690), NZ, A(t, dur, 0.4, 0.55) * flick, 5, st=V)
    V.caption_v(d, "here's the trick inside every fast cable", t, 1200)


def s_pair(d, t, dur):
    V.headline(d, ["Two wires,", "OPPOSITE copies"], t, CA, 260, 80)
    k = A(t, dur, 0.1, 0.35)
    write(d, (110, 620), "A", 56, CA, k, "Bold", "mm", st=V)
    plot(d, 170, 620, 760, 70, sg, CA, k, 6, st=V, n=400)
    kb = A(t, dur, 0.3, 0.55)
    write(d, (110, 900), "B", 56, CB, kb, "Bold", "mm", st=V)
    plot(d, 170, 900, 760, 70, lambda u: -sg(u), CB, kb, 6, st=V, n=400)
    write(d, (CX, 1080), "the receiver only", 52, DF, A(t, dur, 0.55, 0.7), "Bold", "mm", st=V)
    write(d, (CX, 1150), "looks at A - B", 52, DF, A(t, dur, 0.6, 0.75), "Bold", "mm", st=V)
    V.caption_v(d, "one goes up, the other goes down", t, 1330)


def s_subtract(d, t, dur):
    V.headline(d, ["Noise hits", "BOTH wires"], t, NZ, 250, 84)
    rows = [(f"A = +{VA:.1f} V", CA, 0.1), (f"B = {VB:.1f} V", CB, 0.16), (f"noise: +{VN:.1f} V on both", NZ, 0.3),
            (f"A = {VA + VN:.1f} V", CA, 0.4), (f"B = {VB + VN:.1f} V", CB, 0.46)]
    for i, (s_, col, a) in enumerate(rows):
        write(d, (CX, 520 + i * 100 + (40 if i >= 2 else 0)), s_, 62, col, A(t, dur, a, a + 0.08), "Bold", "mm", st=V)
    k = A(t, dur, 0.6, 0.72)
    sketch_box(d, (150, 1070, 930, 1230), DF, k, 30, 5, st=V)
    write(d, (CX, 1150), f"A - B = {DIFF1:.1f} V", 70, DF, (k - 0.2) / 0.8, "Bold", "mm", st=V)
    write(d, (CX, 1300), "same as before: noise gone", 46, HI, A(t, dur, 0.75, 0.85), "Bold", "mm", st=V)
    V.caption_v(d, "example values", t, 1420)


def s_twist(d, t, dur):
    V.headline(d, ["The TWISTS make", "sure it's equal"], t, OK, 260, 74)
    k = A(t, dur, 0.1, 0.4)
    chalk(d, [(90, 560), (990, 560)], NZ, k, 9, V)
    write(d, (CX, 510), "noisy wire nearby", 40, NZ, k, "Bold", "mm", st=V)
    for j in range(7):
        chalk_arrow(d, (150 + j * 130, 580), (150 + j * 130, 680), mix(V.BG, NZ, 0.7), k, 4, V)
    twisted(d, 90, 990, 760, 55, 5, A(t, dur, 0.2, 0.5), width=10, phase=-t * 2, st=V)
    write(d, (CX, 930), "the wires keep", 56, V.TXT, A(t, dur, 0.5, 0.62), "Bold", "mm", st=V)
    write(d, (CX, 1000), "swapping places", 56, V.TXT, A(t, dur, 0.55, 0.67), "Bold", "mm", st=V)
    write(d, (CX, 1100), "so both get the same noise", 46, OK, A(t, dur, 0.65, 0.78), "Bold", "mm", st=V)
    V.caption_v(d, "USB and Ethernet both use pairs", t, 1300)


def s_cta(d, t, dur):
    k = A(t, dur, 0.04, 0.25)
    twisted(d, 140, 940, 470, 40, 4, k, width=10, phase=-t * 3, st=V)
    write(d, (CX, 730), "How fast cables", 66, V.TXT, A(t, dur, 0.08, 0.24), "Bold", "mm", st=V)
    write(d, (CX, 830), "really beat noise", 72, HI, A(t, dur, 0.14, 0.3), "Bold", "mm", st=V)
    k2 = A(t, dur, 0.3, 0.45)
    sketch_box(d, (150, 940, 930, 1070), V.ACCENT, k2, 60, 5, st=V)
    write(d, (CX, 1005), "Watch the full video", 52, V.ACCENT, (k2 - 0.3) / 0.7, "Bold", "mm", st=V)
    bob = 12 * math.sin(t * 4)
    chalk_arrow(d, (CX, 1300 + bob), (CX, 1120 + bob), V.ACCENT, A(t, dur, 0.45, 0.6), 8, V)


SCENES = [("s1", s_hook, 6), ("s2", s_pair, 9), ("s3", s_subtract, 11), ("s4", s_twist, 9), ("s5", s_cta, 5)]

NARRATION = {
 "s1": "Your U S B and network cables fight noise with a simple trick: subtraction.",
 "s2": "Fast data travels on a pair of wires. One carries the signal, the other an upside-down copy. And the receiver only looks at the difference.",
 "s3": "Say A is plus zero point two volts, and B is minus zero point two. Noise adds half a volt to both. Now they're zero point seven and zero point three. Subtract: still zero point four. The noise is gone.",
 "s4": "And the twists in the cable? They keep the wires swapping places, so both pick up the same noise.",
 "s5": "How fast cables really beat noise is in the full video.",
}
OUTPUT = "ep53_short_fast_data_cables_narrated.mp4"


def render(name, fn, dur): V.render_to("short53", name, fn, dur)


if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(V.preview("short53", SCENES))
