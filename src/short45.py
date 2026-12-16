"""Tech 101, episode 45 Short: your smart speaker listens for one word. Style: paper, vertical."""
import math, sys
import style
from style import clamp, prog, pop, mix
from ep5 import stamp
from ep45 import (speaker, ring_buffer, score_plot, cloud, trace, speech, kin, popk, dot,
                  SOUND, WAKE, LOCAL, CLOUDC, NET, RING)

V = style.get("paper", vertical=True)
W, H, FPS = V.W, V.H, V.FPS
VOICE, SPEED, LANG = V.VOICE, V.SPEED, V.LANG
CX = 500                                   # centre of the safe area (x 70..930)

def tl(t, dur): return t * 8.0 / max(dur, 1e-6)

def s_hook(d, t, dur):
    V.headline(d, ["Is it always", "listening?"], t, V.TXT, 280, 90)
    T = tl(t, dur)
    k = kin(T, 0.3)
    trace(d, (90, 520, 910, 640), lambda u: speech((u + t * 0.25) % 1, seed=2), SOUND, k, width=5, st=V)
    speaker(d, (CX, 930), 380, k, st=V)
    if T > 3.6:
        stamp(d, (CX, 680), "YES. FOR ONE WORD.", WAKE, 52, -5, kin(T, 3.6), popk(T, 3.6), st=V)
    V.caption_v(d, "Mics always on. Listening for one word.", t, 1240)

def s_buffer(d, t, dur):
    V.headline(d, ["Only the last", "few seconds"], t, V.TXT, 280, 84)
    T = tl(t, dur)
    k = kin(T, 0.3)
    ring_buffer(d, (CX, 820), 330, 20, t * 4.0, k, st=V, lsize=44)
    V.caption_v(d, "New sound writes over the old. Nothing sent.", t, 1240)

def s_score(d, t, dur):
    V.headline(d, ["A tiny AI scores", "every moment"], t, V.TXT, 280, 80)
    T = tl(t, dur)
    k = kin(T, 0.3)
    cross = score_plot(d, (130, 520, 870, 1080), T, 0.8, k, st=V, lab=False, width=7)
    V.pill(d, (250, 520 + 560 * 0.3 - 45), "threshold", 30, WAKE, k)
    if cross:
        stamp(d, (cross[0] - 60, cross[1] - 70), "WAKE!", WAKE, 52, -6, 1.0, 1.0, st=V)
    V.caption_v(d, "On the device. Over the line? Wake up.", t, 1240)

def s_cloud(d, t, dur):
    V.headline(d, ["Only then:", "the cloud"], t, V.TXT, 280, 90)
    T = tl(t, dur)
    k = kin(T, 0.3)
    on = prog(T, 0.8, 1.3)
    speaker(d, (300, 1000), 300, k, ring=on, st=V)
    kc = kin(T, 1.6)
    cloud(d, (680, 620), 170, CLOUDC, kc, st=V, label="CLOUD", lsize=50)
    V.arrow(d, (380, 820), (600, 700), CLOUDC, 9, kc)
    for q in range(4):
        u = (t * 0.7 + q / 4) % 1
        dot(d, (380 + 220 * u, 820 - 120 * u), 12, SOUND, kc * (1 - u), st=V)
    if T > 4.2:
        stamp(d, (700, 1080), "light on", RING, 44, 5, kin(T, 4.2), popk(T, 4.2), st=V)
    V.caption_v(d, "Light on. Your request goes up.", t, 1240)

def s_cta(d, t, dur):
    T = tl(t, dur)
    V.headline(d, ["3 smart speaker", "myths, busted"], t, V.TXT, 330, 76)
    p = popk(T, 1.2)
    if p > 0.02:
        V.box(d, (CX - 330 * p, 900 - 70 * p, CX + 330 * p, 900 + 70 * p), V.HILITE, None, 70, 0, min(1, p * 1.5))
        V.text(d, (CX, 900), "Watch the full video", 54, V.ON_ACCENT, "Bold", "mm", k=kin(T, 1.6, 0.3))
    V.arrow(d, (CX, 1160), (CX, 1000), V.HILITE, 10, kin(T, 2.0))
    V.text(d, (CX, 1240), "how wake words work", 46, V.DIM, "Bold", "mm", k=kin(T, 2.4))

SCENES = [("s1", s_hook, 6), ("s2", s_buffer, 8), ("s3", s_score, 8), ("s4", s_cloud, 8), ("s5", s_cta, 4)]

NARRATION = {
 "s1": "Is your smart speaker always listening? Honestly, yes. But only for one word, and it decides that all by itself.",
 "s2": "Its microphones feed a rolling buffer, just the last few seconds. New sound keeps writing over the old. Nothing is kept, and nothing is sent.",
 "s3": "A tiny neural network on the device scores every moment. How much does this sound like the wake word? Most of the time: not at all.",
 "s4": "Only when the score crosses a line does the light come on, and your request goes to the cloud. That's also why the odd false alarm happens.",
 "s5": "Three myths about smart speakers, busted, in the full video.",
}
OUTPUT = "ep45_short_one_word_narrated.mp4"

def render(name, fn, dur): V.render_to("short45", name, fn, dur)

if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(V.preview("short45", SCENES))
