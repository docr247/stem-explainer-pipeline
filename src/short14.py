"""Tech 101, episode 14 Short: a prosthetic hand listens to muscles, not minds  (chalk style, 1080x1920)"""
import math, sys
import style
from style import clamp, ease, prog
from ep4 import write, sketch_box, A
from ep14 import chalk, chalk_arrow, plot, emg_vals, hand, electrode, head, cross_section, verdict

V = style.get("chalk", vertical=True)
W, H, FPS = V.W, V.H, V.FPS
VOICE, SPEED, LANG = V.VOICE, V.SPEED, V.LANG
CX = 500
SIG, MUS, NRV, HND = V.HILITE, V.BAD, V.ACCENT, V.GOOD


def s_hook(d, t, dur):
    V.headline(d, ["A bionic hand", "doesn't read", "your mind"], t, V.TXT, 270, 84)
    k = A(t, dur, 0.05, 0.15)
    head(d, 300, 760, 1.2, NRV, k, V)
    hand(d, 760, 800, 1.2, HND, k, 0.5 + 0.5 * math.sin(t * 2.5), V)
    write(d, (560, 720), "?", 150, SIG, A(t, dur, 0.3, 0.4), "Bold", "mm", st=V)
    verdict(d, (CX, 1130), "MYTH", V.BAD, A(t, dur, 0.45, 0.55), 80, V)
    V.caption_v(d, "So what is it listening to?", t, 1330)


def s_muscles(d, t, dur):
    V.headline(d, ["It listens", "to muscles"], t, MUS, 270, 92)
    k = A(t, dur, 0.04, 0.14)
    act = 0.5 + 0.5 * math.sin(t * 3)
    for (y0, y1) in ((640, 700), (760, 820)):
        d.ellipse([110, y0, 640, y1], fill=V.fade(style.mix(V.BG, MUS, 0.35 + 0.45 * act), k))
    hw = 100
    chalk(d, [(80, 730 - hw), (700, 730 - 80)], V.LINE, k, 5, V)
    chalk(d, [(80, 730 + hw), (700, 730 + 80)], V.LINE, k, 5, V)
    arc = [(700 + 40 * math.cos(a), 730 + 80 * math.sin(a)) for a in [-math.pi / 2 + i * math.pi / 12 for i in range(13)]]
    chalk(d, arc, V.LINE, k, 5, V)
    ke = A(t, dur, 0.2, 0.3)
    electrode(d, 420, 642, SIG, ke, 1.2, V)
    electrode(d, 420, 818, SIG, ke, 1.2, V)
    write(d, (420, 560), "electrodes on the skin", 38, SIG, ke, "Bold", "mm", st=V)
    plot(d, 110, 1050, 820, 90, emg_vals(260, seed=2), A(t, dur, 0.35, 0.65), SIG, 4, V)
    write(d, (CX, 1200), "EMG: just millivolts", 44, SIG, A(t, dur, 0.55, 0.65), "Bold", "mm", st=V)
    V.caption_v(d, "Forearm muscles still contract. Electrodes hear them.", t, 1330)


def s_envelope(d, t, dur):
    V.headline(d, ["Tiny, messy", "signal..."], t, SIG, 270, 88)
    n = 200
    raw = emg_vals(n, seed=11)
    rect = [abs(v) for v in raw]
    sm = [sum(rect[max(0, i - 12):i + 13]) / len(rect[max(0, i - 12):i + 13]) for i in range(n)]
    mx = max(sm); sm = [v / mx * 0.95 for v in sm]
    rows = [("1  amplify + filter", raw, 600, True), ("2  rectify", rect, 870, False), ("3  smooth", sm, 1140, False)]
    for i, (lab, v, y, mid) in enumerate(rows):
        kk = A(t, dur, 0.08 + i * 0.22, 0.24 + i * 0.22)
        write(d, (110, y - 130), lab, 42, V.TXT, kk, "Bold", "lm", st=V)
        base = y - 40 if mid else y
        chalk(d, [(110, base), (930, base)], V.DIM, kk, 2, V)
        plot(d, 110, base, 820, 80 if mid else 120, v, kk, SIG, 4 if i < 2 else 7, V)
    V.caption_v(d, "...becomes one smooth curve: the envelope.", t, 1330)


def s_two(d, t, dur):
    V.headline(d, ["One muscle closes,", "one opens"], t, HND, 270, 76)
    u = t / dur
    ph = 1 if u < 0.5 else 2
    cyc = clamp(((t % 2.5) / 2.5) * 2)
    k = A(t, dur, 0.04, 0.14)
    cross_section(d, 320, 700, 210, 170, k, 0.4 + 0.6 * (ph == 1), 0.4 + 0.6 * (ph == 2), V)
    write(d, (320, 480), "extensors", 36, MUS, k, "Bold", "mm", st=V)
    write(d, (320, 925), "flexors", 36, MUS, k, "Bold", "mm", st=V)
    electrode(d, 320, 525, SIG, k, 1.0, V)
    electrode(d, 320, 875, SIG, k, 1.0, V)
    close = ease(cyc) if ph == 1 else 1 - ease(cyc)
    hand(d, 730, 700, 1.1, HND, A(t, dur, 0.08, 0.18), close, V)
    write(d, (760, 940), "closes" if ph == 1 else "opens", 52, HND, A(t, dur, 0.15, 0.25), "Bold", "mm", st=V)
    write(d, (CX, 1130), "squeeze harder = faster", 46, SIG, A(t, dur, 0.55, 0.65), "Bold", "mm", st=V)
    V.caption_v(d, "Above a threshold, the motor runs.", t, 1330)


def s_cta(d, t, dur):
    k = A(t, dur, 0.04, 0.2)
    write(d, (CX, 560), "3 myths about", 80, V.TXT, k, "Bold", "mm", st=V)
    write(d, (CX, 660), "bionic hands,", 80, V.TXT, A(t, dur, 0.1, 0.26), "Bold", "mm", st=V)
    write(d, (CX, 760), "tested", 80, V.HILITE, A(t, dur, 0.18, 0.34), "Bold", "mm", st=V)
    k2 = A(t, dur, 0.3, 0.45)
    sketch_box(d, (150, 900, 850, 1030), V.ACCENT, k2, 60, 5, st=V)
    write(d, (CX, 965), "Watch the full video", 52, V.ACCENT, (k2 - 0.3) / 0.7, "Bold", "mm", st=V)
    bob = 12 * math.sin(t * 4)
    chalk_arrow(d, (CX, 1220 + bob), (CX, 1060 + bob), V.ACCENT, A(t, dur, 0.45, 0.6), 8, V)


SCENES = [("s1", s_hook, 6), ("s2", s_muscles, 9), ("s3", s_envelope, 9), ("s4", s_two, 9), ("s5", s_cta, 5)]

NARRATION = {
 "s1": "A myoelectric prosthetic hand doesn't read your mind. So what is it actually listening to?",
 "s2": "Muscles. When the wearer tries to close their missing hand, the forearm muscles still contract. Electrodes on the skin pick up their tiny electrical signals, just millivolts.",
 "s3": "The controller amplifies and filters that messy signal, flips the negative parts positive, and smooths it into one curve that rises with effort.",
 "s4": "Over one muscle group, that curve closes the hand. Over the opposite group, it opens it. And on many hands, the harder you squeeze, the faster it moves.",
 "s5": "Three myths about bionic hands, tested, in the full video.",
}
OUTPUT = "ep14_short_listens_to_muscles_narrated.mp4"


def render(name, fn, dur): V.render_to("short14", name, fn, dur)


if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(V.preview("short14", SCENES))
