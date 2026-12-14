"""Tech 101, episode 44 Short: a cochlear implant doesn't make sound louder  (chalk style, 1080x1920)"""
import math, sys
import style
from style import clamp, mix, grow
from ep4 import write, sketch_box, A
from ep20 import chalk, chalk_arrow, wave
from ep44 import (cochlea, array_on_spiral, head_side, hair_cell, pulse_train, spikes, sound_waves, speech, band_env,
                  pitch_col, DEV, NERVE, SOUND, HIGHP, LOWP, BANDS)

V = style.get("chalk", vertical=True)
W, H, FPS = V.W, V.H, V.FPS
VOICE, SPEED, LANG = V.VOICE, V.SPEED, V.LANG
CX = 500
HI, OK, BAD = V.HILITE, V.GOOD, V.BAD


def s_hook(d, t, dur):
    V.headline(d, ["It doesn't make", "sound LOUDER"], t, V.TXT, 260, 76)
    k = A(t, dur, 0.05, 0.25)
    head_side(d, 560, 760, 1.2, k, st=V, kd=A(t, dur, 0.2, 0.45))
    write(d, (200, 560), "\"hello\"", 60, SOUND, A(t, dur, 0.1, 0.25), "Bold", "mm", st=V)
    write(d, (CX, 1230), "it makes", 50, V.DIM, A(t, dur, 0.5, 0.6), "Bold", "mm", st=V)
    write(d, (CX, 1300), "electric pulses", 62, HI, A(t, dur, 0.55, 0.7), "Bold", "mm", st=V)
    pulse_train(d, 230, 1420, 540, 46, (t * 120) % 46, 30, DEV, A(t, dur, 0.6, 0.75), 9, st=V)


def s_bands(d, t, dur):
    V.headline(d, ["Sound is split", "into PITCH BANDS"], t, HI, 270, 74)
    k = A(t, dur, 0.05, 0.25)
    n = 200
    pts = [(110 + 780 * i / n, 560 - 90 * speech(i / n)) for i in range(n + 1)]
    chalk(d, pts, SOUND, k, 3, V)
    for b in range(BANDS):
        y = 720 + (BANDS - 1 - b) * 72
        col = pitch_col(1 - b / (BANDS - 1))
        kk = A(t, dur, 0.25 + b * 0.03, 0.5 + b * 0.03)
        e = [(110 + 780 * i / 60, y - 50 * band_env(b, i / 60)) for i in range(61)]
        chalk(d, [(110, y), (890, y)], mix(V.BG, V.DIM, 0.5), kk, 2, V)
        chalk(d, e, col, kk, 5, V)
    write(d, (940, 720 - 20), "high", 34, HIGHP, A(t, dur, 0.4, 0.5), "Bold", "mm", st=V)
    write(d, (940, 720 + 7 * 72 - 20), "low", 34, LOWP, A(t, dur, 0.4, 0.5), "Bold", "mm", st=V)
    V.caption_v(d, "One band per electrode", t, 1330)


def s_skin(d, t, dur):
    V.headline(d, ["Through the skin", "by RADIO"], t, SOUND, 270, 80)
    k = A(t, dur, 0.05, 0.2)
    d.rectangle((70, 760, 1010, 830), fill=V.fade(mix(V.BG, (226, 196, 170), 0.35), k))
    write(d, (990, 795), "skin", 34, (226, 196, 170), k, "Bold", "rm", st=V)
    sketch_box(d, (300, 620, 700, 740), DEV, k, 34, 5, fill=mix(V.BG, DEV, 0.3), st=V)
    write(d, (CX, 680), "coil", 44, V.TXT, k, "Bold", "mm", st=V)
    ki = A(t, dur, 0.2, 0.35)
    sketch_box(d, (280, 850, 720, 970), HI, ki, 34, 5, fill=mix(V.BG, HI, 0.2), st=V)
    write(d, (CX, 910), "implant", 44, V.TXT, ki, "Bold", "mm", st=V)
    kr = A(t, dur, 0.3, 0.45)
    for i in range(3):
        yy = 750 + ((i * 30 + t * 50) % 90)
        chalk(d, [(380, yy), (440, yy + 4), (560, yy + 4), (620, yy)], SOUND, kr, 4, V)
    write(d, (CX, 1060), "power + data", 60, HI, A(t, dur, 0.45, 0.6), "Bold", "mm", st=V)
    write(d, (CX, 1150), "no battery inside", 50, OK, A(t, dur, 0.6, 0.75), "Bold", "mm", st=V)
    V.caption_v(d, "Magnets hold the coil on", t, 1330)


def s_array(d, t, dur):
    V.headline(d, ["Contacts along", "the COCHLEA"], t, DEV, 270, 80)
    k = A(t, dur, 0.05, 0.2)
    cochlea(d, CX, 760, 250, k, V, colour=True)
    ka = A(t, dur, 0.2, 0.55)
    array_on_spiral(d, CX, 760, 250, ka, V, ins=0.5, lead_from=(110, 560),
                    glow=lambda j: pitch_col((j + 0.5) / 12 * 0.5), dot=11)
    write(d, (CX, 1090), "entrance = high notes", 46, HIGHP, A(t, dur, 0.5, 0.62), "Bold", "mm", st=V)
    write(d, (CX, 1160), "deeper = low notes", 46, LOWP, A(t, dur, 0.6, 0.72), "Bold", "mm", st=V)
    V.caption_v(d, "The brain learns the rest", t, 1290)


def s_cta(d, t, dur):
    k = A(t, dur, 0.04, 0.2)
    cochlea(d, CX, 480, 150, k, V, colour=True)
    write(d, (CX, 730), "How cochlear implants", 64, V.TXT, A(t, dur, 0.08, 0.24), "Bold", "mm", st=V)
    write(d, (CX, 830), "really work", 68, HI, A(t, dur, 0.14, 0.3), "Bold", "mm", st=V)
    k2 = A(t, dur, 0.3, 0.45)
    sketch_box(d, (150, 940, 850, 1070), V.ACCENT, k2, 60, 5, st=V)
    write(d, (CX, 1005), "Watch the full video", 52, V.ACCENT, (k2 - 0.3) / 0.7, "Bold", "mm", st=V)
    bob = 12 * math.sin(t * 4)
    chalk_arrow(d, (CX, 1300 + bob), (CX, 1120 + bob), V.ACCENT, A(t, dur, 0.45, 0.6), 8, V)


SCENES = [("s1", s_hook, 7), ("s2", s_bands, 9), ("s3", s_skin, 9), ("s4", s_array, 9), ("s5", s_cta, 5)]

NARRATION = {
 "s1": "A cochlear implant doesn't make sound louder. It turns sound into tiny electric pulses for the hearing nerve.",
 "s2": "A processor behind the ear splits the sound into pitch bands, and keeps how loud each band is, moment by moment.",
 "s3": "A coil sends that, and the power, through the skin by radio. The implant inside has no battery.",
 "s4": "Then contacts along the cochlea fire pulses. Near the entrance for high notes, deeper for low ones. The brain learns the rest.",
 "s5": "How cochlear implants really work is in the full video.",
}
OUTPUT = "ep44_short_cochlear_implant_narrated.mp4"


def render(name, fn, dur): V.render_to("short44", name, fn, dur)


if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(V.preview("short44", SCENES))
