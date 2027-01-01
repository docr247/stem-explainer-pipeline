"""Tech 101, episode 61 Short: inside your computer, 1 + 1 = 10. Style: blueprint, vertical."""
import math, sys
import style
from style import clamp, prog, mix
from ep61 import (dot, ring, kin, bit, lamp, half_adder, bits, ripple,
                  BG, PANEL, LINE, TXT, DIM, AMBER, CYAN, GREEN, RED, ONE, OFF, SUM, CARRY, GATE)

V = style.get("blueprint", vertical=True)
W, H, FPS = V.W, V.H, V.FPS
VOICE, SPEED, LANG = V.VOICE, V.SPEED, V.LANG
CX = 500

def tl(t, dur): return t * 8.0 / max(dur, 1e-6)
def tx(d, x, y, s, size, col, k=1.0, w="Bold", mono=False): V.text(d, (x, y), s, size, col, w, "mm", mono, k)

def s_hook(d, t, dur):
    V.headline(d, ["Inside your computer,", "1 + 1 = 10"], t, V.TXT, 250, 72)
    T = tl(t, dur)
    k = kin(T, 0.6)
    tx(d, CX, 640, "1", 150, ONE, k, "Bold", True)
    tx(d, CX, 800, "+ 1", 150, ONE, kin(T, 1.0), "Bold", True)
    d.line([300, 900, 700, 900], fill=V.fade(TXT, kin(T, 1.4)), width=6)
    tx(d, CX, 1010, "10", 160, SUM, kin(T, 1.8), "Bold", True)
    V.caption_v(d, "And that's not a mistake.", t, 1250)

def s_binary(d, t, dur):
    V.headline(d, ["It only has", "switches"], t, ONE, 250, 76)
    T = tl(t, dur)
    k = kin(T, 0.2)
    n = int(clamp((T - 0.6) / 5.5) * 15.999)
    for i, v in enumerate(bits(n)):
        x = 200 + i * 200
        lamp(d, x, 640, v, k, 50)
        tx(d, x, 740, str([8, 4, 2, 1][i]), 44, AMBER, k)
        tx(d, x, 540, str(v), 56, ONE if v else DIM, k, "Bold", True)
    V.box(d, (280, 830, 720, 1060), PANEL, ONE, 20, 4, k)
    tx(d, CX, 880, "decimal value", 34, DIM, k, "Medium")
    tx(d, CX, 985, str(n), 120, TXT, k, "Black", True)
    V.caption_v(d, "Each column is worth double: 1, 2, 4, 8.", t, 1230)

def s_gates(d, t, dur):
    V.headline(d, ["Two gates add", "one column"], t, GATE, 250, 76)
    T = tl(t, dur)
    k = kin(T, 0.2)
    ph = 3 if T > 5.0 else min(3, int(T / 1.3))
    a, b = (ph >> 1) & 1, ph & 1
    x0, y0 = 250, 700
    sp, cp = half_adder(d, x0, y0, a, b, k, 1.0)
    bit(d, x0 - 50, y0 - 40, a, k, 44); tx(d, x0 - 120, y0 - 40, "A", 40, TXT, k)
    bit(d, x0 - 50, y0 + 40, b, k, 44); tx(d, x0 - 120, y0 + 40, "B", 40, TXT, k)
    bit(d, sp[0] + 40, sp[1], a ^ b, k, 50, SUM if a ^ b else DIM)
    bit(d, cp[0] + 40, cp[1], a & b, k, 50, CARRY if a & b else DIM)
    tx(d, sp[0] + 40, sp[1] - 75, "sum", 34, SUM, k)
    tx(d, cp[0] + 40, cp[1] + 75, "carry", 34, CARRY, k)
    tx(d, CX, 990, f"{a} + {b} = {a & b}{a ^ b}", 76, AMBER, k, "Bold", True)
    V.caption_v(d, "XOR makes the sum. AND makes the carry.", t, 1230)

def s_chain(d, t, dur):
    V.headline(d, ["Chain them:", "7 + 6"], t, CARRY, 250, 76)
    T = tl(t, dur)
    k = kin(T, 0.2)
    sums, cins, cout = ripple(7, 6)
    xs = [260 + i * 160 for i in range(4)]
    for col in range(4):
        i = 3 - col
        x = xs[col]
        kc = kin(T, 0.8 + i * 1.1)
        if i > 0 and cins[i]: tx(d, x, 520, "1", 54, CARRY, kin(T, 0.8 + (i - 1) * 1.1 + 0.5), "Bold", True)
        tx(d, x, 620, str(bits(7)[col]), 90, ONE, k, "Bold", True)
        tx(d, x, 740, str(bits(6)[col]), 90, ONE, k, "Bold", True)
        tx(d, x, 900, str(sums[col]), 90, SUM, kc, "Bold", True)
    tx(d, 140, 740, "+", 90, ONE, k, "Bold", True)
    d.line([120, 815, 830, 815], fill=V.fade(TXT, k), width=6)
    tx(d, CX, 1060, "1101 = 13", 80, SUM, kin(T, 5.4))
    V.caption_v(d, "One adder per bit. Carries ripple left.", t, 1230)

def s_cta(d, t, dur):
    T = tl(t, dur)
    k = kin(T, 0.3, 0.8)
    V.text(d, (CX, 600), "How computers", 72, AMBER, "Bold", "mm", k=k)
    V.text(d, (CX, 700), "really add", 72, TXT, "Bold", "mm", k=k)
    k2 = kin(T, 1.4, 0.8)
    V.box(d, (150, 860, 850, 990), CYAN, CYAN, 65, 1, k2)
    if k2 > 0.5: V.text(d, (CX, 925), "Watch the full video", 52, BG, "Bold", "mm")
    V.arrow(d, (CX, 1160), (CX, 1040), CYAN, 8, kin(T, 2.2, 0.8))

SCENES = [("s1", s_hook, 5), ("s2", s_binary, 8), ("s3", s_gates, 8), ("s4", s_chain, 8), ("s5", s_cta, 4)]

NARRATION = {
 "s1": "Inside your computer, one plus one equals one zero. And that's not a mistake.",
 "s2": "A computer has no digits, only switches, on or off. So it counts in binary, where each column is worth double the one before: one, two, four, eight.",
 "s3": "And just two logic gates add one column. XOR gives the sum digit. AND gives the carry. One plus one: sum zero, carry one.",
 "s4": "Put one adder on every bit, and let the carries ripple to the left. Seven plus six becomes one one zero one. Thirteen.",
 "s5": "Three myths about computer maths, busted, in the full video.",
}
OUTPUT = "ep61_short_one_plus_one_narrated.mp4"

def render(name, fn, dur): V.render_to("short61", name, fn, dur)

if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(V.preview("short61", SCENES))
