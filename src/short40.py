"""Tech 101, episode 40 Short: the induction hob stays cool, the pan heats itself. Style: blueprint, vertical."""
import math, sys
import style
from style import clamp, prog, mix
from ep40 import (dot, ring, kin, pan, glass, coil_side, field, eddies, rise, magnet, halfpan_egg, card,
                  COPPER, FIELD, EDDY, HOT, GLASS, METAL, BG, PANEL, LINE, TXT, DIM, AMBER, CYAN, GREEN, RED)

V = style.get("blueprint", vertical=True)
W, H, FPS = V.W, V.H, V.FPS
VOICE, SPEED, LANG = V.VOICE, V.SPEED, V.LANG
CX = 500

def tl(t, dur): return t * 8.0 / max(dur, 1e-6)
def tx(d, x, y, s, size, col, k=1.0): V.text(d, (x, y), s, size, col, "Bold", "mm", k=k)

def s_hook(d, t, dur):
    V.headline(d, ["Same hob. Same egg.", "Only half cooks."], t, V.TXT, 250, 72)
    T = tl(t, dur)
    halfpan_egg(d, 545, 730, kin(T, 0.1), kin(T, 1.5, 2.5), T, 0.88)
    tx(d, 270, 1060, "on metal", 48, HOT, kin(T, 2.5)); tx(d, 730, 1060, "on glass", 48, GLASS, kin(T, 3.5))
    V.caption_v(d, "Cut a pan in half and crack an egg.", t, 1180)

def s_field(d, t, dur):
    V.headline(d, ["No flame,", "just a magnetic field"], t, CYAN, 250, 70)
    T = tl(t, dur)
    k = kin(T, 0.2)
    amp = math.sin(T * 3)
    glass(d, 90, 910, 700, k, 0, 34)
    coil_side(d, CX, 830, 620, k, amp, 7, 20)
    field(d, CX, 800, 620, kin(T, 1.2), amp, 3, T, 1.6)
    tx(d, CX, 520, "passes through the glass", 46, GLASS, kin(T, 3.6))
    V.caption_v(d, "It flips tens of thousands of times a second.", t, 1130)

def s_swirl(d, t, dur):
    V.headline(d, ["The pan", "heats itself"], t, AMBER, 250, 78)
    T = tl(t, dur)
    k = kin(T, 0.2)
    h = kin(T, 2.5, 3)
    dot(d, CX, 720, 270, mix(mix(BG, METAL, 0.35), HOT, 0.5 * h), k); ring(d, CX, 720, 270, METAL, k, 7)
    eddies(d, CX, 720, 225, T, kin(T, 0.8), EDDY, 4)
    tx(d, CX, 1060, "eddy currents", 52, EDDY, kin(T, 1.6))
    V.caption_v(d, "Swirling currents meet resistance: heat.", t, 1170)

def s_test(d, t, dur):
    V.headline(d, ["Will your pan work?", "Try a magnet"], t, GREEN, 250, 70)
    T = tl(t, dur)
    k = kin(T, 0.2)
    magnet(d, CX, 560 + 60 * kin(T, 0.6, 1), 110, k)
    d.rounded_rectangle([200, 716, 800, 756], 8, fill=V.fade(METAL, k))
    for i, (a, b, c) in enumerate((("Iron, magnetic steel", "sticks", GREEN), ("Copper or aluminium", "falls off", RED))):
        kk = kin(T, 2.0 + i * 2.2); y = 840 + i * 130
        V.box(d, (90, y, 910, y + 104), PANEL, c, 18, 4, kk)
        V.text(d, (125, y + 52), a, 42, TXT, "Bold", "lm", k=kk); V.text(d, (880, y + 52), b, 42, c, "Bold", "rm", k=kk)
    V.caption_v(d, "If it sticks, the pan should heat up.", t, 1180)

def s_cta(d, t, dur):
    T = tl(t, dur)
    k = kin(T, 0.3, 0.8)
    V.text(d, (CX, 600), "How induction hobs", 72, AMBER, "Bold", "mm", k=k)
    V.text(d, (CX, 700), "really work", 72, TXT, "Bold", "mm", k=k)
    k2 = kin(T, 1.4, 0.8)
    V.box(d, (150, 860, 850, 990), CYAN, CYAN, 65, 1, k2)
    if k2 > 0.5: V.text(d, (CX, 925), "Watch the full video", 52, BG, "Bold", "mm")
    V.arrow(d, (CX, 1160), (CX, 1040), CYAN, 8, kin(T, 2.2, 0.8))

SCENES = [("s1", s_hook, 5), ("s2", s_field, 7), ("s3", s_swirl, 7), ("s4", s_test, 7), ("s5", s_cta, 4)]

NARRATION = {
 "s1": "Cut a frying pan in half, put it on an induction hob, and crack an egg across the edge. Only the side on the metal cooks.",
 "s2": "That's because the hob isn't making heat for the pan. A coil under the glass makes a magnetic field that flips tens of thousands of times a second, and it goes straight through the glass.",
 "s3": "In the metal, that field stirs up swirling electric currents. The metal resists them, and gets hot. Glass doesn't conduct, so it doesn't heat itself.",
 "s4": "Want to know if your pan will work? Try a fridge magnet. It sticks to cast iron and magnetic steel. Copper and aluminium won't.",
 "s5": "So why does copper fail? It's in the full video.",
}
OUTPUT = "ep40_short_half_pan_egg_narrated.mp4"

def render(name, fn, dur): V.render_to("short40", name, fn, dur)

if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(V.preview("short40", SCENES))
