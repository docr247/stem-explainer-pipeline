"""Tech 101, episode 62 Short: your pacemaker listens before it beats  (chalk style, 1080x1920)"""
import math, sys
import numpy as np
import style
from style import clamp, mix
from ep4 import write, sketch_box, A, cross, tick
from ep20 import chalk, chalk_arrow
from ep62 import (heart, conduction, lead, generator, ecg_strip, timer_bar, hp, LEAD, SA, AV,
                  DEV, ELEC, MUSC, TMR, LRI_MS, LOWER, E_PULSE)

V = style.get("chalk", vertical=True)
W, H, FPS = V.W, V.H, V.FPS
VOICE, SPEED, LANG = V.VOICE, V.SPEED, V.LANG
CX = 540
HI, OK, BAD = V.HILITE, V.GOOD, V.BAD


def s_hook(d, t, dur):
    V.headline(d, ["Your pacemaker", "LISTENS", "before it beats"], t, V.TXT, 250, 80)
    k = A(t, dur, 0.1, 0.35)
    c, s = (CX, 920), 240
    heart(d, c, s, k, st=V)
    lead(d, c, s, k, st=V)
    ph = (t * 1.2) % 1
    write(d, (CX, 1220), "listening...", 54, OK, A(t, dur, 0.4, 0.55) * (0.6 + 0.4 * math.sin(t * 5)), "Bold", "mm", st=V)
    V.caption_v(d, "most of the time, it sends nothing", t, 1330)


def s_clock(d, t, dur):
    V.headline(d, ["Your heart has", "its OWN clock"], t, V.TXT, 250, 80)
    c, s = (CX, 800), 270
    k = A(t, dur, 0.1, 0.3)
    u = (t / dur * 1.8) % 1.0 if t / dur > 0.2 else 0.0
    at = clamp(u / 0.25) * (1 - clamp((u - 0.5) / 0.2))
    ve = clamp((u - 0.6) / 0.1) * (1 - clamp((u - 0.9) / 0.1))
    heart(d, c, s, k, atria=at, vent=ve, beat=ve * 0.8, st=V)
    conduction(d, c, s, 1 if u > 0 else 0.5, clamp(u / 0.25), clamp((u - 0.22) / 0.05), clamp((u - 0.45) / 0.15),
               clamp((u - 0.58) / 0.12), beat=ve * 0.8, st=V)
    write(d, (CX, 1160), "S A node fires, the wave spreads", 40, HI, A(t, dur, 0.3, 0.45), "Bold", "mm", st=V)
    write(d, (CX, 1220), "sometimes a beat goes missing", 40, BAD, A(t, dur, 0.55, 0.7), "Bold", "mm", st=V)
    V.caption_v(d, "a slow clock, or a blocked wave", t, 1330)


def s_timer(d, t, dur):
    V.headline(d, ["A 1-second", "COUNTDOWN"], t, V.TXT, 250, 80)
    u = t / dur
    st_t = 1.5 * clamp((u - 0.15) / 0.65)
    paced = st_t >= 1.0
    k = A(t, dur, 0.1, 0.25)
    timer_bar(d, 110, 520, 860, min(1.0, st_t), k, st=V, col=TMR if not paced else HI)
    write(d, (CX, 600), f"{min(st_t, 1.0) * 1000:.0f} ms", 64, HI if paced else OK, k, "Bold", "mm", st=V)
    write(d, (CX, 700), "every beat it hears resets it" if not paced else "no beat? time's up: PULSE", 44,
          OK if not paced else DEV, k, "Bold", "mm", st=V)
    ecg_strip(d, 110, 1050, 860, 220, [(-0.16, "n"), (1.0, "v")], 1.8, k * clamp((st_t + 0.35) / 1.8), t0=-0.35,
              col=OK, st=V, width=5)
    write(d, (CX, 1150), f"example: lower rate {LOWER} / min", 38, V.DIM, A(t, dur, 0.5, 0.6), "Regular", "mm", st=V)
    V.caption_v(d, "it steps in only when needed", t, 1330)


def s_power(d, t, dur):
    V.headline(d, ["Tiny pulses,", "for YEARS"], t, V.TXT, 250, 80)
    k = A(t, dur, 0.1, 0.3)
    generator(d, (CX, 700), 360, 330, k, st=V, label=False)
    write(d, (CX, 740), "battery + circuits", 38, V.DIM, k, "Regular", "mm", st=V)
    write(d, (CX, 960), f"~{E_PULSE * 1e6:.0f} µJ a pulse", 64, HI, A(t, dur, 0.3, 0.45), "Bold", "mm", st=V)
    write(d, (CX, 1040), "(simple model, example)", 34, V.DIM, A(t, dur, 0.35, 0.5), "Regular", "mm", st=V)
    write(d, (CX, 1150), "typically ~5 to 15 years", 52, OK, A(t, dur, 0.55, 0.7), "Bold", "mm", st=V)
    V.caption_v(d, "not a jolt: that's a different device", t, 1330)


def s_cta(d, t, dur):
    c, s = (CX, 600), 200
    heart(d, c, s, A(t, dur, 0.04, 0.25), st=V)
    lead(d, c, s, A(t, dur, 0.1, 0.3), st=V)
    write(d, (CX, 880), "How pacemakers", 66, V.TXT, A(t, dur, 0.08, 0.24), "Bold", "mm", st=V)
    write(d, (CX, 980), "really work", 76, HI, A(t, dur, 0.14, 0.3), "Bold", "mm", st=V)
    k2 = A(t, dur, 0.3, 0.45)
    sketch_box(d, (150, 1070, 930, 1200), V.ACCENT, k2, 60, 5, st=V)
    write(d, (CX, 1135), "Watch the full video", 52, V.ACCENT, (k2 - 0.3) / 0.7, "Bold", "mm", st=V)
    bob = 12 * math.sin(t * 4)
    chalk_arrow(d, (CX, 1430 + bob), (CX, 1250 + bob), V.ACCENT, A(t, dur, 0.45, 0.6), 8, V)


SCENES = [("s1", s_hook, 6), ("s2", s_clock, 10), ("s3", s_timer, 11), ("s4", s_power, 10), ("s5", s_cta, 5)]

NARRATION = {
 "s1": "Your pacemaker listens before it beats. Most of the time, it sends nothing at all.",
 "s2": "Your heart has its own clock, a patch of cells that fires every beat. But sometimes the clock slows, or the wave gets blocked, and a beat goes missing.",
 "s3": "So the pacemaker runs a countdown. Say one second. Every beat it hears resets it. But if no beat comes before time's up, it sends one tiny pulse, and the heart beats.",
 "s4": "Those pulses are tiny, just microjoules, not a jolt. That's why the battery typically lasts around five to fifteen years.",
 "s5": "How pacemakers really work is in the full video.",
}
OUTPUT = "ep62_short_pacemaker_narrated.mp4"


def render(name, fn, dur): V.render_to("short62", name, fn, dur)


if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(V.preview("short62", SCENES))
