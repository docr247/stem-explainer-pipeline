"""Tech 101, episode 52 Short: wind turbine blades are wings. Style: blueprint, vertical."""
import math, sys
import style
from style import clamp, prog, mix
from ep52 import (dot, kin, turbine_front, foil, wind_streaks, gear, power_of,
                  BG, PANEL, LINE, TXT, DIM, AMBER, CYAN, GREEN, RED, WIND, BLADE, LIFT, THRUST, POWER, GEAR, MAG)

V = style.get("blueprint", vertical=True)
W, H, FPS = V.W, V.H, V.FPS
VOICE, SPEED, LANG = V.VOICE, V.SPEED, V.LANG
CX = 500

def tl(t, dur): return t * 8.0 / max(dur, 1e-6)
def tx(d, x, y, s, size, col, k=1.0, w="Bold"): V.text(d, (x, y), s, size, col, w, "mm", k=k)

def s_hook(d, t, dur):
    V.headline(d, ["Wind turbine", "blades are", "wings"], t, V.TXT, 250, 76)
    T = tl(t, dur)
    k = kin(T, 0.2)
    wind_streaks(d, 80, 920, 560, 1150, T, WIND, 0.5 * k, 6, 0.9)
    turbine_front(d, CX, 760, 300, T * 0.5, k, ground=1220)
    V.caption_v(d, "Not sails. Wings.", t, 1300)

def s_lift(d, t, dur):
    V.headline(d, ["They're lifted,", "not pushed"], t, LIFT, 250, 72)
    T = tl(t, dur)
    k = kin(T, 0.2)
    wind_streaks(d, 90, 910, 0, 0, T, WIND, k, 4, 1.4, 70, rows=[560, 620, 820, 880])
    foil(d, CX, 740, 560, math.radians(-8), BLADE, k)
    V.arrow(d, (CX - 20, 710), (CX - 20, 500), LIFT, 10, kin(T, 1.6))
    tx(d, CX + 80, 520, "lift", 52, LIFT, kin(T, 1.6))
    tx(d, CX, 1010, "so the tips can race far", 42, TXT, kin(T, 3.0), "SemiBold")
    tx(d, CX, 1070, "faster than the wind", 42, AMBER, kin(T, 3.0), "SemiBold")
    V.caption_v(d, "Lift turns the rotor.", t, 1250)

def s_cube(d, t, dur):
    V.headline(d, ["Double the wind,", "8× the power"], t, AMBER, 250, 72)
    T = tl(t, dur)
    k = kin(T, 0.2)
    tx(d, CX, 470, "P = ½ ρ A v³", 64, AMBER, k, "Bold")
    base = 1150
    data = [("5 m/s", 1, 1.0), ("10 m/s", 8, 2.0), ("15 m/s", 27, 3.0)]
    for i, (lab, v, st) in enumerate(data):
        kk = kin(T, st, 0.8)
        x = 190 + i * 250
        h = 520 * v / 27 * kk
        d.rectangle([x, base - h, x + 160, base], fill=V.fade(mix(BG, AMBER, 0.75), kin(T, st)))
        tx(d, x + 80, base - h - 40, f"×{v}", 46, AMBER, kin(T, st + 0.4))
        tx(d, x + 80, base + 40, lab, 34, DIM, kin(T, st), "Medium")
    V.caption_v(d, "Power goes with speed cubed.", t, 1290)

def s_steer(d, t, dur):
    V.headline(d, ["Then it steers", "and speeds up"], t, CYAN, 250, 72)
    T = tl(t, dur)
    k = kin(T, 0.2)
    rows = [("yaw: face the wind", CYAN, 0.4), ("pitch: twist the blades", GREEN, 1.4), ("gearbox: ~15 → 1,500 rpm", GEAR, 2.4), ("generator: magnets → AC", MAG, 3.4)]
    for i, (s, c, st) in enumerate(rows):
        kk = kin(T, st)
        V.box(d, (110, 460 + i * 170, 890, 590 + i * 170), PANEL, c, 18, 4, kk)
        tx(d, CX, 525 + i * 170, s, 42, c, kk, "SemiBold")
    tx(d, CX, 1190, "example numbers; designs vary", 30, DIM, kin(T, 4.4), "Medium")
    V.caption_v(d, "Slow blades, fast generator.", t, 1270)

def s_cta(d, t, dur):
    T = tl(t, dur)
    k = kin(T, 0.3, 0.8)
    V.text(d, (CX, 600), "How wind", 72, AMBER, "Bold", "mm", k=k)
    V.text(d, (CX, 700), "turbines work", 72, TXT, "Bold", "mm", k=k)
    k2 = kin(T, 1.4, 0.8)
    V.box(d, (150, 860, 850, 990), CYAN, CYAN, 65, 1, k2)
    if k2 > 0.5: V.text(d, (CX, 925), "Watch the full video", 52, BG, "Bold", "mm")
    V.arrow(d, (CX, 1160), (CX, 1040), CYAN, 8, kin(T, 2.2, 0.8))

SCENES = [("s1", s_hook, 5), ("s2", s_lift, 7), ("s3", s_cube, 7), ("s4", s_steer, 7), ("s5", s_cta, 4)]

NARRATION = {
 "s1": "Wind turbine blades aren't sails. They're wings.",
 "s2": "Air flowing around each blade creates lift, just like on an aeroplane. That's why the tips can race along several times faster than the wind itself.",
 "s3": "And wind speed matters enormously. Power goes with the speed cubed, so double the wind, and you get eight times the power.",
 "s4": "The turbine turns to face the wind, twists its blades to catch or spill it, and a gearbox speeds up the slow rotor, so magnets and coils can make electricity.",
 "s5": "The whole journey, from gust to socket, is in the full video.",
}
OUTPUT = "ep52_short_blades_are_wings_narrated.mp4"

def render(name, fn, dur): V.render_to("short52", name, fn, dur)

if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(V.preview("short52", SCENES))
