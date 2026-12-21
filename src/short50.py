"""Tech 101, episode 50 Short: your watch counts to 32,768 every second  (chalk style, 1080x1920)"""
import math, sys
import numpy as np
import style
from style import clamp, mix
from ep4 import write, sketch_box, A
from ep20 import chalk, chalk_arrow, wave
from ep50 import fork, watch, square, motor, rotor_angle, tick_sec, arc, QZ, SIG, METAL, QFILL, F

V = style.get("chalk", vertical=True)
W, H, FPS = V.W, V.H, V.FPS
VOICE, SPEED, LANG = V.VOICE, V.SPEED, V.LANG
CX = 540
HI, OK, BAD = V.HILITE, V.GOOD, V.BAD


def s_hook(d, t, dur):
    V.headline(d, ["Your watch counts", "to 32,768", "every second"], t, V.TXT, 250, 76)
    watch(d, (CX, 800), 260, A(t, dur, 0.1, 0.3), sec=tick_sec(t, 0.3 * dur), st=V)
    V.caption_v(d, "and it counts every one", t, 1200)


def s_fork(d, t, dur):
    V.headline(d, ["A tiny quartz", "TUNING FORK"], t, QZ, 260, 80)
    k = A(t, dur, 0.05, 0.25)
    fork(d, CX, 760, 2.0, k, bend=math.sin(t * 9), st=V)
    for sg in (-1, 1):
        for j in range(3):
            arc(d, (CX + sg * 150, 520), 40 + j * 30, 90 - sg * 90 - 35, 90 - sg * 90 + 35, QZ,
                A(t, dur, 0.3, 0.4) * (0.5 + 0.5 * math.sin(t * 9 + j)), 4, st=V)
    write(d, (CX, 1110), "bend it: voltage", 52, HI, A(t, dur, 0.35, 0.5), "Bold", "mm", st=V)
    write(d, (CX, 1180), "voltage: it bends", 52, HI, A(t, dur, 0.45, 0.6), "Bold", "mm", st=V)
    V.caption_v(d, "32,768 vibrations a second", t, 1300)


def s_halve(d, t, dur):
    V.headline(d, ["Halve it", "15 TIMES"], t, HI, 260, 90)
    vals = [F // 2 ** i for i in range(16)]
    show = [0, 1, 2, 3, 12, 13, 14, 15]
    for j, i in enumerate(show):
        kk = A(t, dur, 0.1 + j * 0.08, 0.18 + j * 0.08)
        y = 520 + j * 90 + (70 if j >= 4 else 0)
        last = i == 15
        write(d, (CX, y), f"{vals[i]:,}" + (" per second" if last else ""), 60 if last else 52,
              HI if last else V.TXT, kk, "Bold", "mm", st=V)
    write(d, (CX, 870), "...", 60, V.DIM, A(t, dur, 0.4, 0.45), "Bold", "mm", st=V)
    V.caption_v(d, "One flip-flop halves it each time", t, 1350)


def s_tick(d, t, dur):
    V.headline(d, ["Then a tiny motor", "steps ONCE a second"], t, OK, 260, 70)
    st = 0.3 * dur
    tt = t - st
    cur = 1 if (tt > 0 and (tt % 1) < 0.25 and int(tt) % 2 == 0) else (-1 if (tt > 0 and (tt % 1) < 0.25) else 0)
    motor(d, CX, 650, 1.5, A(t, dur, 0.05, 0.2), rotor_angle(t, st) + math.pi / 2, cur, st=V)
    V.caption_v(d, "Gears move the second hand", t, 1250)


def s_cta(d, t, dur):
    k = A(t, dur, 0.04, 0.2)
    fork(d, CX, 450, 1.2, k, bend=math.sin(t * 9), st=V)
    write(d, (CX, 730), "How quartz watches", 66, V.TXT, A(t, dur, 0.08, 0.24), "Bold", "mm", st=V)
    write(d, (CX, 830), "really keep time", 72, HI, A(t, dur, 0.14, 0.3), "Bold", "mm", st=V)
    k2 = A(t, dur, 0.3, 0.45)
    sketch_box(d, (150, 940, 930, 1070), V.ACCENT, k2, 60, 5, st=V)
    write(d, (CX, 1005), "Watch the full video", 52, V.ACCENT, (k2 - 0.3) / 0.7, "Bold", "mm", st=V)
    bob = 12 * math.sin(t * 4)
    chalk_arrow(d, (CX, 1300 + bob), (CX, 1120 + bob), V.ACCENT, A(t, dur, 0.45, 0.6), 8, V)


SCENES = [("s1", s_hook, 7), ("s2", s_fork, 9), ("s3", s_halve, 9), ("s4", s_tick, 9), ("s5", s_cta, 5)]

NARRATION = {
 "s1": "Your watch counts to thirty-two thousand, seven hundred and sixty-eight, every single second.",
 "s2": "Inside is a tiny tuning fork made of quartz. Bend quartz, and it makes a voltage. Apply a voltage, and it bends. So a circuit keeps it vibrating, thirty-two thousand, seven hundred and sixty-eight times a second.",
 "s3": "Then the chip halves that number, fifteen times over. Out comes exactly one pulse per second.",
 "s4": "Each pulse kicks a tiny motor half a turn, and gears step the second hand. Tick.",
 "s5": "How quartz watches really keep time is in the full video.",
}
OUTPUT = "ep50_short_quartz_watch_narrated.mp4"


def render(name, fn, dur): V.render_to("short50", name, fn, dur)


if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(V.preview("short50", SCENES))
