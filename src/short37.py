"""Tech 101, episode 37 Short: a heat pump doesn't make heat, it moves it. Style: blueprint, vertical."""
import math, sys
import style
from style import clamp, prog, mix, ease
from ep37 import (dot, kin, squiggle, outdoor_unit, snow, house, radiator, flask, thermo, compressor, bolt, fridge, bar, stamp,
                  COLD, COOL, HOT, WARM, ELEC, HEAT, FALSE_C, TRUE_C, BG, PANEL, LINE, TXT, DIM, AMBER, CYAN)

V = style.get("blueprint", vertical=True)
W, H, FPS = V.W, V.H, V.FPS
VOICE, SPEED, LANG = V.VOICE, V.SPEED, V.LANG
CX = 500                                   # centre of the safe area (x 70..930)

def tl(t, dur): return t * 8.0 / max(dur, 1e-6)

def s_hook(d, t, dur):
    V.headline(d, ["Heat from", "freezing air?"], t, V.TXT, 250, 78)
    T = tl(t, dur)
    k = kin(T, 0.6)
    snow(d, T, k, 80, 430, 520, 1000, 28)
    outdoor_unit(d, 110, 700, 330, 240, k, T, frost=0.8)
    V.text(d, (275, 560), "−5 °C", 60, COLD, "Bold", "mm", k=k)
    house(d, 590, 640, 910, 1000, k, glow=0.7 * kin(T, 1.6, 1.5))
    radiator(d, 660, 880, 180, 80, k, warm=kin(T, 1.6, 1.5), fins=5)
    V.text(d, (750, 760), "21 °C", 60, WARM, "Bold", "mm", k=kin(T, 1.8))
    squiggle(d, (450, 800), (680, 830), T, kin(T, 1.2), HEAT, 2, 12, 90)
    V.caption_v(d, "A heat pump pulls heat out of cold air.", t, 1200)

def s_moves(d, t, dur):
    V.headline(d, ["It moves heat,", "it doesn't make it"], t, AMBER, 250, 66)
    T = tl(t, dur)
    k = kin(T, 0.3)
    V.text(d, (CX, 480), "electric heater", 44, TXT, "Bold", "mm", k=k)
    bar(d, 300, 560, 540, 0.25, ELEC, k, "in", 50, "1")
    bar(d, 300, 630, 540, 0.25, HEAT, kin(T, 0.8), "out", 50, "1")
    k2 = kin(T, 2.0)
    V.text(d, (CX, 780), "heat pump", 44, TXT, "Bold", "mm", k=k2)
    bar(d, 300, 860, 540, 0.25, ELEC, k2, "in", 50, "1")
    bar(d, 300, 930, 540, 0.75 * kin(T, 2.6, 1.5), HEAT, kin(T, 2.6), "out", 50, "about 3" if T > 4.0 else None)
    V.pill(d, (CX, 1050), "typical example", 28, DIM, kin(T, 3.0))
    V.caption_v(d, "One unit of electricity, about three units of heat.", t, 1170)

def s_trick(d, t, dur):
    V.headline(d, ["The trick:", "boil it, squeeze it"], t, CYAN, 250, 66)
    T = tl(t, dur)
    k = kin(T, 0.3)
    flask(d, 280, 760, k, T, boil=k, col=COLD, r=110, neck=100, plume=50)
    V.text(d, (280, 960), "boils cold outside", 36, COLD, "Bold", "mm", k=k)
    k2 = kin(T, 2.2)
    compressor(d, 730, 730, 110, k2, T, HOT)
    bolt(d, 730, 560, 34, ELEC, k2)
    V.text(d, (730, 960), "squeezed: hot inside", 36, HOT, "Bold", "mm", k=k2)
    V.caption_v(d, "The refrigerant boils cold, then gets squeezed hot.", t, 1100)

def s_fridge(d, t, dur):
    V.headline(d, ["Your fridge", "is one too"], t, V.GOOD, 250, 78)
    T = tl(t, dur)
    k = kin(T, 0.3)
    fridge(d, 520, 500, k, T)
    V.text(d, (660, 590), "4 °C", 44, COLD, "Bold", "mm", k=k)
    squiggle(d, (460, 760), (150, 760), T, kin(T, 1.0), HEAT, 2, 12, 90)
    V.text(d, (260, 650), "warm coil", 40, HOT, "Bold", "mm", k=kin(T, 1.0))
    V.text(d, (CX, 1060), "run it backwards: air con", 42, COOL, "Bold", "mm", k=kin(T, 3.0))
    V.caption_v(d, "And it still works below freezing.", t, 1180)

def s_cta(d, t, dur):
    T = tl(t, dur)
    k = kin(T, 0.3, 0.8)
    V.text(d, (CX, 600), "How heat pumps", 72, AMBER, "Bold", "mm", k=k)
    V.text(d, (CX, 700), "really work", 72, TXT, "Bold", "mm", k=k)
    k2 = kin(T, 1.4, 0.8)
    V.box(d, (150, 860, 850, 990), CYAN, CYAN, 65, 1, k2)
    if k2 > 0.5: V.text(d, (CX, 925), "Watch the full video", 52, BG, "Bold", "mm")
    V.arrow(d, (CX, 1160), (CX, 1040), CYAN, 8, kin(T, 2.2, 0.8))

SCENES = [("s1", s_hook, 5), ("s2", s_moves, 7), ("s3", s_trick, 7), ("s4", s_fridge, 7), ("s5", s_cta, 4)]

NARRATION = {
 "s1": "It's minus five outside, and this box is pulling heat out of the freezing air, to warm a house.",
 "s2": "An electric heater turns one unit of electricity into one unit of heat. A heat pump moves heat instead, so on a typical day it delivers around three.",
 "s3": "Its refrigerant boils at a very low temperature, soaking up heat outside. Then a compressor squeezes it hot, and it gives that heat to your home.",
 "s4": "Your fridge does the same thing, in reverse. Run a heat pump backwards and it's an air conditioner. And yes, it still works below freezing.",
 "s5": "Three heat pump myths, tested, in the full video.",
}
OUTPUT = "ep37_short_heat_from_freezing_air_narrated.mp4"

def render(name, fn, dur): V.render_to("short37", name, fn, dur)

if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(V.preview("short37", SCENES))
