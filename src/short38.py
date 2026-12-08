"""Tech 101, episode 38 Short: rockets don't push against the air  (chalk style, 1080x1920)"""
import math, sys
import style
from style import clamp, mix
from ep4 import write, sketch_box, A, tick, cross
from ep20 import chalk, chalk_arrow
from ep38 import rocket, dots_box, flow_dots, nozzle_walls, FIRE, FUEL, OXI, DARK, rot

V = style.get("chalk", vertical=True)
W, H, FPS = V.W, V.H, V.FPS
VOICE, SPEED, LANG = V.VOICE, V.SPEED, V.LANG
CX = 500
HI, OK, BAD = V.HILITE, V.GOOD, V.BAD


def s_hook(d, t, dur):
    V.headline(d, ["Rockets don't push", "against the air"], t, V.TXT, 260, 70)
    k = A(t, dur, 0.05, 0.25)
    for i in range(18):
        x, y = (i * 263) % 820 + 90, (i * 157) % 620 + 420
        V.circle(d, (x, y), 3, V.DIM, None, k=k)
    rocket(d, CX, 760, 0.9, k, ang=math.radians(30), flame=A(t, dur, 0.15, 0.3), t=t, st=V)
    kq = A(t, dur, 0.5, 0.65)
    write(d, (CX, 1130), "no air in space...", 50, HI, kq, "Bold", "mm", st=V)
    V.caption_v(d, "So what do they push on?", t, 1230)


def s_throw(d, t, dur):
    V.headline(d, ["They THROW", "gas backwards"], t, FIRE, 270, 84)
    k = A(t, dur, 0.05, 0.2)
    rocket(d, 640, 700, 0.8, k, ang=math.radians(90), flame=A(t, dur, 0.15, 0.3), t=t, st=V)
    kg = A(t, dur, 0.2, 0.35)
    for i in range(12):
        u = ((i / 12) + t * 0.5) % 1
        x = 420 - 330 * u
        y = 700 + ((i * 0.618) % 1 - 0.5) * 70 * (0.4 + u)
        V.circle(d, (x, y), 7, FIRE, None, k=kg * (1 - u * 0.6))
    kf = A(t, dur, 0.4, 0.55)
    chalk_arrow(d, (620, 930), (880, 930), OK, kf, 9, V)
    write(d, (750, 990), "rocket: forward", 38, OK, kf, "Bold", "mm", st=V)
    chalk_arrow(d, (380, 930), (120, 930), FIRE, A(t, dur, 0.5, 0.65), 9, V)
    write(d, (250, 990), "gas: back", 38, FIRE, A(t, dur, 0.5, 0.65), "Bold", "mm", st=V)
    V.caption_v(d, "Push gas back, get pushed forward", t, 1200)


def s_nozzle(d, t, dur):
    V.headline(d, ["The nozzle makes", "it SUPERSONIC"], t, HI, 270, 74)
    k = A(t, dur, 0.05, 0.2)
    # nozzle scaled down to fit: draw in a local frame
    up, lo, half, xs = nozzle_walls(0, 0)
    sc, ox, oy = 0.62, 120, 760
    T = lambda pts: [(ox + x * sc, oy + y * sc) for x, y in pts]
    chalk(d, T(up), V.LINE, k, 6, V)
    chalk(d, T(lo), V.LINE, k, 6, V)
    chalk(d, T([(0, -140), (0, 140)]), V.LINE, k, 6, V)
    hh = lambda x: half((x - ox) / sc) * sc
    flow_dots(d, t, hh, ox + 8, ox + 1140 * sc + 60, oy, A(t, dur, 0.15, 0.3), FIRE, n=26, accel=2.4, speed=0.22, r=6, st=V)
    kl = A(t, dur, 0.35, 0.5)
    write(d, (ox + 640 * sc, oy - 120), "throat", 36, HI, kl, "Bold", "mm", st=V)
    write(d, (ox + 640 * sc, oy + 120), "speed of sound", 30, HI, kl, "Bold", "mm", st=V)
    write(d, (CX, 1010), "2 to 4.5 km/s out the back", 44, OK, A(t, dur, 0.55, 0.7), "Bold", "mm", st=V)
    V.caption_v(d, "Heat and pressure become speed", t, 1200)


def s_space(d, t, dur):
    V.headline(d, ["And they work", "BETTER in space"], t, OK, 270, 80)
    for i, (lab, air) in enumerate((("sea level", True), ("vacuum", False))):
        kk = A(t, dur, 0.05 + i * 0.25, 0.25 + i * 0.25)
        cx = 280 + i * 440
        write(d, (cx, 470), lab, 42, HI if air else OK, kk, "Bold", "mm", st=V)
        rocket(d, cx, 680, 0.55, kk, flame=0.8 * kk, t=t, st=V)
        if air:
            for j in range(22):
                x = cx - 170 + ((j * 0.618) % 1) * 340
                y = 540 + ((j * 0.7548 + 0.3) % 1) * 400
                if abs(x - cx) < 70: continue
                V.circle(d, (x, y), 5, V.DIM, None, k=kk * 0.8)
        L = 130 if air else 210
        chalk_arrow(d, (cx + 150, 760), (cx + 150, 760 - L), OK, (kk - 0.3) / 0.7, 8, V)
    V.caption_v(d, "Air pushes back on the exhaust", t, 1200)


def s_cta(d, t, dur):
    k = A(t, dur, 0.04, 0.2)
    rocket(d, CX, 480, 0.6, k, flame=0.7, t=t, st=V)
    write(d, (CX, 720), "How rocket engines", 68, V.TXT, A(t, dur, 0.08, 0.24), "Bold", "mm", st=V)
    write(d, (CX, 820), "really work", 68, HI, A(t, dur, 0.14, 0.3), "Bold", "mm", st=V)
    k2 = A(t, dur, 0.3, 0.45)
    sketch_box(d, (150, 940, 850, 1070), V.ACCENT, k2, 60, 5, st=V)
    write(d, (CX, 1005), "Watch the full video", 52, V.ACCENT, (k2 - 0.3) / 0.7, "Bold", "mm", st=V)
    bob = 12 * math.sin(t * 4)
    chalk_arrow(d, (CX, 1300 + bob), (CX, 1120 + bob), V.ACCENT, A(t, dur, 0.45, 0.6), 8, V)


SCENES = [("s1", s_hook, 7), ("s2", s_throw, 9), ("s3", s_nozzle, 9), ("s4", s_space, 9), ("s5", s_cta, 5)]

NARRATION = {
 "s1": "Out in space, there's no air at all. So what does a rocket actually push against?",
 "s2": "Nothing. It throws hot gas backwards, very fast, and the gas pushes the rocket forwards, just as hard. That's Newton's third law.",
 "s3": "The nozzle squeezes the gas to the speed of sound, then widens, so it speeds up even more. It leaves at several kilometres a second.",
 "s4": "And here's the twist. Down here, the air presses back on the exhaust. In space, it doesn't. So the same engine pushes harder in a vacuum.",
 "s5": "The full story of how rocket engines work is in the full video.",
}
OUTPUT = "ep38_short_rocket_engines_narrated.mp4"


def render(name, fn, dur): V.render_to("short38", name, fn, dur)


if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(V.preview("short38", SCENES))
