"""Tech 101, episode 48 Short: your airbag is full before you blink. Style: paper, vertical."""
import math, sys
import style
from style import clamp, prog, pop, mix
from ep5 import stamp
from ep48 import (cabin, timeline, plot, dv_curve, a_crash, a_pothole, a_brake, inflator, kin, popk, dot, THRESH,
                  CRASH, SENS, DECIDE, FIRE, GAS, SAFE)
from ep15 import dashed

V = style.get("paper", vertical=True)
W, H, FPS = V.W, V.H, V.FPS
VOICE, SPEED, LANG = V.VOICE, V.SPEED, V.LANG
CX = 500                                   # centre of the safe area (x 70..930)

def tl(t, dur): return t * 8.0 / max(dur, 1e-6)

def s_hook(d, t, dur):
    V.headline(d, ["Full before", "you blink"], t, V.TXT, 280, 92)
    T = tl(t, dur)
    k = kin(T, 0.3)
    cabin(d, 130, 560, 1.0, k, lean=0.35 * prog(T, 3.0, 4.5), bag=prog(T, 2.0, 2.6), tension=prog(T, 1.8, 2.1), st=V)
    if T > 2.6:
        stamp(d, (CX, 520), "ABOUT 50 ms", FIRE, 52, -5, kin(T, 2.6), popk(T, 2.6), st=V)
    V.caption_v(d, "Crash to full airbag: a few hundredths of a second.", t, 1180)

def s_decide(d, t, dur):
    V.headline(d, ["Crash, or", "pothole?"], t, V.TXT, 280, 92)
    T = tl(t, dur)
    k = kin(T, 0.3)
    x0, y0, x1, y1 = 130, 560, 870, 1040
    V.box(d, (x0 - 40, y0 - 50, x1 + 40, y1 + 40), V.PANEL, None, 26, 0, k)
    V.line(d, [(x0, y1), (x1, y1)], V.LINE, 4, k)
    V.text(d, (x0, y0 - 20), "speed lost (illustrative)", 28, V.DIM, "Bold", "la", k=k)
    yt = y1 - (y1 - y0) * THRESH / 8
    dashed(d, (x0, yt), (x1, yt), DECIDE, 5, k, 20, st=V)
    for fn, col, st in ((a_pothole, SENS, 0.8), (a_brake, SAFE, 1.6), (a_crash, CRASH, 2.6)):
        kk = kin(T, st)
        if kk <= 0.01: continue
        ts, dv = dv_curve(fn)
        m = max(2, int(len(ts) * prog(T, st, st + 1.6)))
        V.line(d, [(x0 + (x1 - x0) * ts[i] / 40, y1 - (y1 - y0) * min(dv[i], 8.4) / 8) for i in range(m)], col, 7, kk)
    for q, (a, col) in enumerate((("pothole", SENS), ("braking", SAFE), ("crash", CRASH))):
        V.pill(d, (220 + q * 280, 1110), a, 34, col, kin(T, 0.8 + q * 0.9))
    if T > 4.4:
        stamp(d, (620, 640), "FIRE!", DECIDE, 56, -6, kin(T, 4.4), popk(T, 4.4), st=V)
    V.caption_v(d, "It adds up speed lost. Over the line? Fire.", t, 1240)

def s_gas(d, t, dur):
    V.headline(d, ["A spark,", "then lots of gas"], t, V.TXT, 280, 86)
    T = tl(t, dur)
    k = kin(T, 0.3)
    inflator(d, (CX, 800), 1.25, k, burn=prog(T, 1.0, 4.0), t=t, st=V)
    V.caption_v(d, "An igniter lights the propellant. Gas fills the bag.", t, 1180)

def s_vent(d, t, dur):
    V.headline(d, ["Then it", "lets go"], t, V.TXT, 280, 92)
    T = tl(t, dur)
    k = kin(T, 0.3)
    cabin(d, 130, 560, 1.0, k, lean=0.55 * prog(T, 0.6, 3.0), bag=1.0, vent=prog(T, 2.0, 6.0), tension=1.0, st=V)
    if T > 2.0:
        stamp(d, (CX + 120, 1110), "VENTS: A CUSHION", GAS, 46, 4, kin(T, 2.0), popk(T, 2.0), st=V)
    V.caption_v(d, "Gas escapes through vents. A cushion, not a wall.", t, 1240)

def s_cta(d, t, dur):
    T = tl(t, dur)
    V.headline(d, ["One crash,", "millisecond by", "millisecond"], t, V.TXT, 330, 76)
    p = popk(T, 1.2)
    if p > 0.02:
        V.box(d, (CX - 330 * p, 900 - 70 * p, CX + 330 * p, 900 + 70 * p), V.HILITE, None, 70, 0, min(1, p * 1.5))
        V.text(d, (CX, 900), "Watch the full video", 54, V.ON_ACCENT, "Bold", "mm", k=kin(T, 1.6, 0.3))
    V.arrow(d, (CX, 1160), (CX, 1000), V.HILITE, 10, kin(T, 2.0))
    V.text(d, (CX, 1240), "how airbags really work", 46, V.DIM, "Bold", "mm", k=kin(T, 2.4))

SCENES = [("s1", s_hook, 6), ("s2", s_decide, 8), ("s3", s_gas, 8), ("s4", s_vent, 8), ("s5", s_cta, 4)]

NARRATION = {
 "s1": "In a crash, your airbag can be completely full in about fifty thousandths of a second. That's faster than you can blink. So how does it know when to go?",
 "s2": "Accelerometers feel the car slowing. The control unit adds up how much speed is lost. A pothole or hard braking stays below the line. A crash shoots over it, and a second sensor has to agree.",
 "s3": "Then a pulse of current lights an igniter. The propellant burns in a flash and makes a lot of gas, which bursts the bag out of the wheel.",
 "s4": "And here's the surprise. As you hit it, the gas escapes through vents, so the bag catches you gently. A cushion, not a wall.",
 "s5": "The whole crash, millisecond by millisecond, is in the full video.",
}
OUTPUT = "ep48_short_before_you_blink_narrated.mp4"

def render(name, fn, dur): V.render_to("short48", name, fn, dur)

if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(V.preview("short48", SCENES))
