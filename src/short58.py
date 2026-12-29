"""Tech 101, episode 58 Short: a drone holding still in the wind is leaning into it. Style: blueprint, vertical."""
import math, sys
import style
from style import clamp, prog, mix
from ep58 import (dot, kin, side_drone, top_drone, wind_arrows, LEAN,
                  BG, PANEL, LINE, TXT, DIM, AMBER, CYAN, GREEN, RED, CW, CCW, THRUST, WIND, GYRO)

V = style.get("blueprint", vertical=True)
W, H, FPS = V.W, V.H, V.FPS
VOICE, SPEED, LANG = V.VOICE, V.SPEED, V.LANG
CX = 500

def tl(t, dur): return t * 8.0 / max(dur, 1e-6)
def tx(d, x, y, s, size, col, k=1.0, w="Bold"): V.text(d, (x, y), s, size, col, w, "mm", k=k)

def s_hook(d, t, dur):
    V.headline(d, ["This drone is", "leaning on purpose"], t, V.TXT, 250, 72)
    T = tl(t, dur)
    k = kin(T, 0.2)
    side_drone(d, 600, 760, -LEAN, k, t, L=200, thrust=(0.9, 0.9), scale=1.0)
    wind_arrows(d, 80, 620, 260, 900, t, kin(T, 0.6), n=3, length=60, rows=4)
    tx(d, 170, 580, "wind", 40, WIND, kin(T, 0.6))
    V.caption_v(d, "Holding still means leaning.", t, 1230)

def s_props(d, t, dur):
    V.headline(d, ["Four props,", "two each way"], t, CYAN, 250, 74)
    T = tl(t, dur)
    k = kin(T, 0.2)
    top_drone(d, CX, 760, 200, k, t)
    tx(d, CX, 1080, "clockwise + anticlockwise", 42, TXT, kin(T, 2.0), "SemiBold")
    tx(d, CX, 1140, "the twists cancel", 46, AMBER, kin(T, 3.0))
    V.caption_v(d, "Change speeds to tilt or turn.", t, 1250)

def s_catch(d, t, dur):
    V.headline(d, ["It catches itself", "hundreds of", "times a second"], t, GYRO, 250, 66)
    T = tl(t, dur)
    k = kin(T, 0.2)
    g = kin(T, 0.8, 0.6) * (1 - kin(T, 3.0, 2.0))
    side_drone(d, 560, 800, 16 * g, k, t, L=200, thrust=(1 + 0.4 * g, 1 - 0.4 * g))
    wind_arrows(d, 80, 680, 260, 900, t, kin(T, 0.4) * (1 - kin(T, 2.6, 1.0)), n=3, length=60, rows=3)
    tx(d, CX, 1040, "gyro feels the tip", 44, GYRO, kin(T, 1.6), "SemiBold")
    tx(d, CX, 1105, "low side speeds up", 44, THRUST, kin(T, 2.6), "SemiBold")
    V.caption_v(d, "A gust tips it. The loop fixes it.", t, 1220)

def s_lean(d, t, dur):
    V.headline(d, ["Level isn't", "the same as still"], t, AMBER, 250, 74)
    T = tl(t, dur)
    k = kin(T, 0.2)
    u = kin(T, 1.6, 1.4)
    side_drone(d, 610, 760, -LEAN * u, k, t, L=200)
    a = math.radians(-LEAN * u)
    base = (610, 700); tip = (610 + 260 * math.sin(a), 700 - 260 * math.cos(a))
    V.arrow(d, base, tip, THRUST, 7, kin(T, 2.4))
    wind_arrows(d, 80, 640, 260, 900, t, kin(T, 0.4), n=3, length=60, rows=4)
    tx(d, CX, 1060, "it leans into the wind", 46, TXT, kin(T, 3.0), "SemiBold")
    tx(d, CX, 1125, f"example: ≈ {LEAN:.0f}° for a 2 N push", 38, AMBER, kin(T, 3.8), "SemiBold")
    V.caption_v(d, "Part of its thrust pushes back.", t, 1230)

def s_cta(d, t, dur):
    T = tl(t, dur)
    k = kin(T, 0.3, 0.8)
    V.text(d, (CX, 600), "How drones", 72, AMBER, "Bold", "mm", k=k)
    V.text(d, (CX, 700), "really hover", 72, TXT, "Bold", "mm", k=k)
    k2 = kin(T, 1.4, 0.8)
    V.box(d, (150, 860, 850, 990), CYAN, CYAN, 65, 1, k2)
    if k2 > 0.5: V.text(d, (CX, 925), "Watch the full video", 52, BG, "Bold", "mm")
    V.arrow(d, (CX, 1160), (CX, 1040), CYAN, 8, kin(T, 2.2, 0.8))

SCENES = [("s1", s_hook, 5), ("s2", s_props, 8), ("s3", s_catch, 8), ("s4", s_lean, 8), ("s5", s_cta, 4)]

NARRATION = {
 "s1": "A drone holding still in the wind isn't level. It's leaning, on purpose.",
 "s2": "It has four propellers. Two spin clockwise, and two spin anticlockwise, so their twists cancel. To tilt or turn, it just changes their speeds.",
 "s3": "When a gust tips it, a gyroscope feels the rotation, and the control loop speeds up the low side. It does this hundreds of times a second.",
 "s4": "But level isn't the same as still. In a steady wind, it has to lean into it, so part of its thrust pushes back against the wind.",
 "s5": "Follow one gust through a drone, in the full video.",
}
OUTPUT = "ep58_short_drone_leans_narrated.mp4"

def render(name, fn, dur): V.render_to("short58", name, fn, dur)

if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(V.preview("short58", SCENES))
