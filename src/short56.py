"""Tech 101, episode 56 Short: an MRI listens to the water inside you  (chalk style, 1080x1920)"""
import math, sys
import style
from style import clamp, mix
from ep4 import write, sketch_box, A
from ep20 import chalk, chalk_arrow, wave
from ep56 import (scanner_front, proton, precess, pulse_wave, field_lines, head_img, paste, coil_side,
                  MAG, RF, GR, PRO, B0, F0, RATIO, EXCESS_PPM)

V = style.get("chalk", vertical=True)
W, H, FPS = V.W, V.H, V.FPS
VOICE, SPEED, LANG = V.VOICE, V.SPEED, V.LANG
CX = 540
HI, OK, BAD = V.HILITE, V.GOOD, V.BAD


def s_hook(d, t, dur):
    V.headline(d, ["An MRI listens", "to the WATER", "inside you"], t, V.TXT, 250, 80)
    scanner_front(d, CX, 760, 0.95, A(t, dur, 0.1, 0.4), st=V)
    pulse_wave(d, 140, 1200, 800, 45, 8, A(t, dur, 0.4, 0.6), RF, t, st=V, env=False)
    V.caption_v(d, "no X-rays, no camera: radio", t, 1300)


def s_magnet(d, t, dur):
    V.headline(d, ["A magnet", f"{RATIO:,.0f}x Earth's"], t, MAG, 250, 80)
    field_lines(d, 120, 960, 470, 1150, 6, MAG, A(t, dur, 0.1, 0.3), st=V)
    k = A(t, dur, 0.25, 0.55)
    for i in range(12):
        c_, r_ = i % 4, i // 4
        down = i in (2, 7, 9)
        proton(d, (210 + c_ * 220, 580 + r_ * 200), 40, math.pi if down else 0.0, clamp(k * 12 - i), BAD if down else PRO, st=V, label=False)
    write(d, (CX, 1220), "your hydrogen lines up", 52, PRO, A(t, dur, 0.55, 0.7), "Bold", "mm", st=V)
    V.caption_v(d, f"a tiny majority: ~{EXCESS_PPM:.0f} in a million", t, 1320)


def s_pulse(d, t, dur):
    V.headline(d, [f"Wobbling {F0:.0f} million", "times a second"], t, PRO, 250, 72)
    k = A(t, dur, 0.1, 0.3)
    tilt = (math.pi / 2) * A(t, dur, 0.4, 0.65)
    precess(d, (CX, 960), 380, 0.35 + tilt * 0.78, t * 5, k, PRO, st=V, width=8)
    pulse_wave(d, 140, 520, 800, 50, 9, A(t, dur, 0.3, 0.5), RF, t, st=V)
    write(d, (CX, 440), "a radio pulse at that note", 46, RF, A(t, dur, 0.3, 0.45), "Bold", "mm", st=V)
    write(d, (CX, 1100), "tips them over...", 54, V.TXT, A(t, dur, 0.55, 0.68), "Bold", "mm", st=V)
    write(d, (CX, 1180), "and they signal back", 54, OK, A(t, dur, 0.7, 0.82), "Bold", "mm", st=V)
    V.caption_v(d, f"at {B0} tesla, about {F0:.0f} MHz", t, 1320)


def s_where(d, t, dur):
    V.headline(d, ["Slopes turn", "notes into PLACES"], t, GR, 250, 78)
    k = A(t, dur, 0.1, 0.3)
    chalk(d, [(120, 640), (960, 460)], GR, k, 8, V)
    for i in range(4):
        x = 200 + i * 220
        wave(d, x - 70, 720, 140, 22, 3 + i * 2, -t * 6, PRO, clamp(k * 4 - i), 4, V)
    write(d, (CX, 800), "low note -> high note", 44, PRO, A(t, dur, 0.3, 0.45), "Bold", "mm", st=V)
    paste(d, head_img("T1", 380), (CX - 190, 860), A(t, dur, 0.5, 0.7))
    V.caption_v(d, "then maths builds the image", t, 1330)


def s_cta(d, t, dur):
    scanner_front(d, CX, 520, 0.7, A(t, dur, 0.04, 0.25), st=V)
    write(d, (CX, 830), "How MRI scanners", 66, V.TXT, A(t, dur, 0.08, 0.24), "Bold", "mm", st=V)
    write(d, (CX, 930), "really work", 72, HI, A(t, dur, 0.14, 0.3), "Bold", "mm", st=V)
    k2 = A(t, dur, 0.3, 0.45)
    sketch_box(d, (150, 1030, 930, 1160), V.ACCENT, k2, 60, 5, st=V)
    write(d, (CX, 1095), "Watch the full video", 52, V.ACCENT, (k2 - 0.3) / 0.7, "Bold", "mm", st=V)
    bob = 12 * math.sin(t * 4)
    chalk_arrow(d, (CX, 1400 + bob), (CX, 1210 + bob), V.ACCENT, A(t, dur, 0.45, 0.6), 8, V)


SCENES = [("s1", s_hook, 6), ("s2", s_magnet, 9), ("s3", s_pulse, 11), ("s4", s_where, 10), ("s5", s_cta, 5)]

NARRATION = {
 "s1": "An MRI scanner has no X-rays and no camera. It listens, with radio, to the water inside you.",
 "s2": "The tube is a magnet about thirty thousand times stronger than Earth's field. It nudges the hydrogen nuclei in your body, and a tiny majority line up with it.",
 "s3": "They wobble about sixty-four million times a second. A radio pulse at exactly that rate tips them over, and as they spin, they send a faint radio signal back.",
 "s4": "Extra coils add a slope to the field, so every position sings a slightly different note. Then maths turns those notes into a picture.",
 "s5": "How MRI scanners really work is in the full video.",
}
OUTPUT = "ep56_short_mri_scanner_narrated.mp4"


def render(name, fn, dur): V.render_to("short56", name, fn, dur)


if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(V.preview("short56", SCENES))
