"""Tech 101, episode 39 Short: your call jumps between towers. Style: paper, vertical."""
import math, sys
import style
from style import clamp, prog, pop, mix
from ep5 import stamp, tick_mark
from ep15 import dashed
from ep39 import mast, phone, car, building, kin, drop, popk, OLD, NEW, THIRD, PHONE, OK, BAD, ROAD

V = style.get("paper", vertical=True)
W, H, FPS = V.W, V.H, V.FPS
VOICE, SPEED, LANG = V.VOICE, V.SPEED, V.LANG
CX = 500                                   # centre of the safe area (x 70..930)

def tl(t, dur): return t * 8.0 / max(dur, 1e-6)

def s_hook(d, t, dur):
    V.headline(d, ["Your call jumps", "between towers"], t, V.TXT, 280, 88)
    T = tl(t, dur)
    k = kin(T, 0.3)
    V.box(d, (70, 1060, 930, 1110), mix(V.PANEL, ROAD, 0.55), None, 8, 0, k)
    tops = [mast(d, 230, 1000, 360, k, st=V), mast(d, 770, 1000, 360, kin(T, 0.6), st=V)]
    u = clamp((T - 1.0) / 6.0)
    cx = 120 + 760 * u
    roof = car(d, cx, 1085, 62, kin(T, 0.8), st=V)
    s = 0 if cx < 560 else 1
    V.line(d, [roof, tops[s]], (OLD, NEW)[s], 7, kin(T, 1.0))
    if cx > 560 and cx < 760:
        stamp(d, (CX, 520), "HANDOVER!", NEW, 50, -5, 1.0, popk((cx - 560) / 50, 0), st=V)
    V.caption_v(d, "Mid-sentence. You never hear it.", t, 1240)

def s_nearest(d, t, dur):
    V.headline(d, ["Not the", "nearest tower"], t, V.TXT, 280, 88)
    T = tl(t, dur)
    k = kin(T, 0.3)
    V.box(d, (70, 1094, 930, 1106), mix(V.PANEL, ROAD, 0.6), None, 4, 0, k, shadow=False)
    near = mast(d, 170, 1100, 380, k, st=V)
    far = mast(d, 830, 1100, 420, k, st=V)
    building(d, (250, 640, 400, 1100), k, st=V)
    pc = (560, 960)
    phone(d, pc, 130, k, st=V)
    kl = kin(T, 1.6)
    dashed(d, (pc[0] - 20, pc[1] - 60), near, BAD, 6, kl, 18, st=V)
    V.line(d, [(pc[0] + 20, pc[1] - 60), far], OK, 7, kin(T, 2.6))
    V.pill(d, (690, 640), "best signal wins", 34, OK, kin(T, 3.2))
    V.caption_v(d, "A building can block the closest mast.", t, 1240)

def s_decide(d, t, dur):
    V.headline(d, ["On a call,", "the network decides"], t, V.TXT, 280, 80)
    T = tl(t, dur)
    k = kin(T, 0.3)
    top = mast(d, 230, 1080, 480, k, st=V)
    phone(d, (720, 850), 220, kin(T, 0.5), bars=3, call=True, t=t, st=V)
    ka = kin(T, 1.4)
    V.arrow(d, (590, 820), (320, 720), PHONE, 8, ka)
    V.pill(d, (520, 660), "report: B is stronger", 30, PHONE, ka)
    kb = kin(T, 3.4)
    V.arrow(d, (320, 900), (590, 960), OLD, 8, kb)
    V.pill(d, (540, 1040), "go to cell B", 34, OLD, kb)
    V.caption_v(d, "Your phone reports. The network gives the order.", t, 1200)

def s_gap(d, t, dur):
    V.headline(d, ["The switch takes", "milliseconds"], t, V.TXT, 280, 80)
    T = tl(t, dur)
    k = kin(T, 0.3)
    up = prog(T, 0.8, 4.0)
    x0, x1 = 90, 910
    xe = x0 + (x1 - x0) * up
    gx0, gx1 = 496, 504
    V.box(d, (x0, 620, min(xe, gx0), 720), OLD, None, 18, 0, k, shadow=False)
    if xe > gx1: V.box(d, (gx1, 620, xe, 720), NEW, None, 18, 0, k, shadow=False)
    V.text(d, (x0 + 24, 670), "old cell", 36, V.ON_ACCENT, "Bold", "lm", k=k)
    if xe > 700: V.text(d, (x1 - 24, 670), "new cell", 36, V.ON_ACCENT, "Bold", "rm", k=k)
    V.pill(d, (CX, 560), "2 seconds of a call, to scale", 28, V.DIM, kin(T, 0.6))
    kz = kin(T, 4.2)
    V.arrow(d, (CX, 830), (CX, 735), BAD, 8, kz)
    V.pill(d, (CX, 880), "the gap: tens of milliseconds", 34, BAD, kz)
    V.pill(d, (CX, 970), "waiting data is forwarded", 32, OK, kin(T, 5.6))
    V.caption_v(d, "Far too short to hear.", t, 1200)

def s_cta(d, t, dur):
    T = tl(t, dur)
    V.headline(d, ["3 myths about", "cell towers, busted"], t, V.TXT, 330, 70)
    p = popk(T, 1.2)
    if p > 0.02:
        V.box(d, (CX - 330 * p, 900 - 70 * p, CX + 330 * p, 900 + 70 * p), V.HILITE, None, 70, 0, min(1, p * 1.5))
        V.text(d, (CX, 900), "Watch the full video", 54, V.ON_ACCENT, "Bold", "mm", k=kin(T, 1.6, 0.3))
    V.arrow(d, (CX, 1160), (CX, 1000), V.HILITE, 10, kin(T, 2.0))
    V.text(d, (CX, 1240), "how handover really works", 46, V.DIM, "Bold", "mm", k=kin(T, 2.4))

SCENES = [("s1", s_hook, 6), ("s2", s_nearest, 8), ("s3", s_decide, 8), ("s4", s_gap, 8), ("s5", s_cta, 4)]

NARRATION = {
 "s1": "On a call in a moving car, your phone can jump from one cell tower to the next, mid-sentence. And you never hear it.",
 "s2": "Myth: it always uses the nearest tower. Nope. A building can block the closest mast. Your phone measures the signals, and the best one wins.",
 "s3": "And on a call, your phone doesn't decide. It sends reports, like: cell B is stronger. The network gives the order to move.",
 "s4": "The switch itself typically leaves a gap of just tens of milliseconds, and waiting data is forwarded. Far too short to hear.",
 "s5": "Three myths about cell towers, busted, in the full video.",
}
OUTPUT = "ep39_short_call_jumps_towers_narrated.mp4"

def render(name, fn, dur): V.render_to("short39", name, fn, dur)

if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(V.preview("short39", SCENES))
