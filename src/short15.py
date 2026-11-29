"""Tech 101, episode 15 Short: a brain implant counts spikes, not thoughts. Style: paper, vertical."""
import math, sys
import numpy as np
import style
from style import clamp, prog, pop, grow, mix, ease
from ep5 import stamp
from ep15 import (EEGC, ECOGC, IMPC, NEUC, PINK, kin, drop, popk, trace, dashed, dot, neuron, brain, cursor, target,
                  ext_spike, spike_band, rough, SPK_TIMES, rate_times, spikes_raster)

V = style.get("paper", vertical=True)
W, H, FPS = V.W, V.H, V.FPS
VOICE, SPEED, LANG = V.VOICE, V.SPEED, V.LANG
CX = 500                                   # centre of the safe area (x 70..930)

def tl(t, dur): return t * 8.0 / max(dur, 1e-6)

def s_hook(d, t, dur):
    V.headline(d, ["Brain implants", "don't read thoughts"], t, V.TXT, 280, 78)
    T = tl(t, dur)
    k = kin(T, 0.4)
    brain(d, 330, 700 + drop(T, 0.4), 0.85, k, st=V)
    ki = kin(T, 1.2)
    for i in range(6):
        x = 300 + i * 16
        V.line(d, [(x, 560), (x, 600)], IMPC, 4, ki)
    V.box(d, (290, 548, 392, 562), IMPC, None, 4, 0, ki, shadow=False)
    path = [(390, 555), (560, 470), (700, 600)]
    V.line(d, grow(path, prog(T, 1.4, 2.2)), V.DIM, 5)
    ks = kin(T, 1.8)
    V.box(d, (640, 600, 920, 820), V.PANEL, V.LINE, 18, 5, ks)
    tg = (860, 660)
    target(d, tg, 26, V.GOOD, ks, st=V)
    u = ease(prog(T, 2.6, 5.0))
    cursor(d, 690 + (tg[0] - 690) * u - 6, 770 + (tg[1] - 770) * u - 6, 0.7, V.TXT, ks, st=V)
    if T > 4.6:
        stamp(d, (CX, 1060), "they count spikes", V.HILITE, 52, -5, kin(T, 4.6), popk(T, 4.6), st=V)
    V.caption_v(d, "So how does a cursor move?", t, 1330)

def s_spike(d, t, dur):
    V.headline(d, ["Neurons talk", "in spikes"], t, NEUC, 280, 88)
    T = tl(t, dur)
    k = kin(T, 0.4)
    fire = max(0, 1 - ((t * 1.2) % 1.2) / 0.25) if T > 1.0 else 0
    neuron(d, 300, 640 + drop(T, 0.4), 0.7, NEUC, k, fire, st=V)
    rows = [("quiet", 3, 31, V.DIM), ("busy", 16, 32, V.HILITE)]
    head = prog(T, 2.0, 7.0)
    for i, (lab, n, seed, c) in enumerate(rows):
        a = 1.6 + i * 0.4
        kk = kin(T, a)
        y = 900 + i * 170
        V.box(d, (70, y - 65, 930, y + 65), V.PANEL, None, 22, 0, kk)
        V.text(d, (100, y), lab, 40, V.TXT, "Bold", "lm", k=kk)
        spikes_raster(d, rate_times(n, seed), 290, 880, y, 70, c if c != V.DIM else V.LINE, kk, head, 6, st=V)
    V.caption_v(d, "Busier neurons fire more often.", t, 1330)

def s_count(d, t, dur):
    V.headline(d, ["An implant", "counts them"], t, IMPC, 280, 88)
    T = tl(t, dur)
    k = kin(T, 0.4)
    V.box(d, (70, 470, 930, 820), V.PANEL, None, 24, 0, k)
    ym, amp = 630, 120
    trace(d, lambda u: spike_band(u), 100, 900, ym, amp, IMPC, k, prog(T, 0.6, 3.0), 3, st=V)
    dashed(d, (100, ym + 0.6 * amp), (900, ym + 0.6 * amp), V.BAD, 4, kin(T, 3.0), st=V)
    V.text(d, (110, 500), "threshold", 30, V.BAD, "Bold", "lm", k=kin(T, 3.0))
    head = prog(T, 3.4, 5.8)
    for s in SPK_TIMES:
        if s <= head: dot(d, (100 + 800 * s, ym + amp * 0.98), 12, V.BAD, 1, st=V)
    nb = 4
    for b in range(nb):
        a, c = b / nb, (b + 1) / nb
        n = sum(1 for s in SPK_TIMES if a <= s < c)
        kk = kin(T, 5.8 + b * 0.2)
        x0, x1 = 100 + 800 * a, 100 + 800 * c
        V.box(d, (x0 + 8, 880, x1 - 8, 1000), mix(V.PANEL, IMPC, 0.2 + 0.3 * n), None, 16, 0, kk)
        V.text(d, ((x0 + x1) / 2, 940), str(n), 60, V.TXT, "Bold", "mm", k=kk)
    V.text(d, (CX, 1060), "spikes per time bin", 36, V.DIM, "Bold", "mm", k=kin(T, 6.2))
    V.caption_v(d, "Cross the line? Count a spike.", t, 1330)

def s_vote(d, t, dur):
    V.headline(d, ["Then the", "neurons vote"], t, V.HILITE, 280, 88)
    T = tl(t, dur)
    cx, cy = CX, 800
    k = kin(T, 0.3)
    V.box(d, (70, 470, 930, 1140), V.PANEL, None, 26, 0, k)
    theta = math.radians(35)
    n = 12
    sx = sy = 0.0
    for i in range(n):
        pd = 2 * math.pi * i / n + 0.2
        w = math.cos(theta - pd) + 0.25 * math.sin(i * 2.3 + 1)
        sx += w * math.cos(pd); sy += w * math.sin(pd)
        g = prog(T, 1.6, 3.0)
        ln = 220 * (1 + (abs(w) - 1) * g) * 0.95
        a = pd if w > 0 or g < 0.5 else pd + math.pi
        if g >= 0.5 and w < 0: ln *= 0.8
        V.arrow(d, (cx, cy), (cx + ln * math.cos(a), cy - ln * math.sin(a)), NEUC if w > 0 else V.DIM, 5, kin(T, 0.5 + i * 0.06))
    ang = math.atan2(sy, sx)
    ls = 300 * prog(T, 3.6, 4.6)
    if ls > 5: V.arrow(d, (cx, cy), (cx + ls * math.cos(ang), cy - ls * math.sin(ang)), V.HILITE, 14, 1)
    dot(d, (cx, cy), 14, V.TXT, k, st=V)
    V.text(d, (CX, 1200), "each votes for its favourite direction", 34, V.DIM, "Bold", "mm", k=kin(T, 1.0))
    V.caption_v(d, "The sum is where you meant to move.", t, 1330)

def s_cta(d, t, dur):
    T = tl(t, dur)
    V.headline(d, ["Not mind reading.", "Pattern reading."], t, V.TXT, 560, 76)
    p = popk(T, 1.2)
    if p > 0.02:
        V.box(d, (CX - 330 * p, 900 - 70 * p, CX + 330 * p, 900 + 70 * p), V.HILITE, None, 70, 0, min(1, p * 1.5))
        V.text(d, (CX, 900), "Watch the full video", 54, V.ON_ACCENT, "Bold", "mm", k=kin(T, 1.6, 0.3))
    V.arrow(d, (CX, 1160), (CX, 1000), V.HILITE, 10, kin(T, 2.0))
    for i, c in enumerate((NEUC, EEGC, IMPC)):
        V.circle(d, (CX - 120 + i * 120, 760), 22 * max(0.01, popk(T, 0.8 + i * 0.2)), c, None, k=kin(T, 0.8))

SCENES = [("s1", s_hook, 6), ("s2", s_spike, 8), ("s3", s_count, 8), ("s4", s_vote, 8), ("s5", s_cta, 5)]

NARRATION = {
 "s1": "A brain implant can move a cursor on a screen. But it isn't reading thoughts. It's counting spikes. Here's how.",
 "s2": "Your neurons talk in spikes: tiny voltage blips, about a millisecond long. The busier a neuron is, the more often it fires.",
 "s3": "Needle electrodes listen in. Every time the signal crosses a threshold, that's a spike. Count them, many times a second.",
 "s4": "Many movement neurons have a favourite direction. Let each one vote, weighted by its firing. The sum points where you meant to move.",
 "s5": "Not mind reading, but pattern reading. The whole story is in the full video.",
}
OUTPUT = "ep15_short_counts_spikes_not_thoughts_narrated.mp4"

def render(name, fn, dur): V.render_to("short15", name, fn, dur)

if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(V.preview("short15", SCENES))
