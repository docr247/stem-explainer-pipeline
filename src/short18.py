"""Tech 101, episode 18 Short: satellites never stop falling. Style: paper, vertical."""
import math, sys
import numpy as np
import style
from style import clamp, prog, pop, grow, mix, ease
from ep5 import stamp
from ep15 import dashed, dot
from ep18 import (GRAV, VEL, SATC, LAND, AIRC, kin, drop, popk, earth, sat, mountain_cannon, path_px, dashed_circle)

V = style.get("paper", vertical=True)
W, H, FPS = V.W, V.H, V.FPS
VOICE, SPEED, LANG = V.VOICE, V.SPEED, V.LANG
CX = 500                                   # centre of the safe area (x 70..930)

def tl(t, dur): return t * 8.0 / max(dur, 1e-6)

def s_hook(d, t, dur):
    V.headline(d, ["Satellites never", "stop falling"], t, V.TXT, 280, 80)
    T = tl(t, dur)
    c = (CX, 760)
    earth(d, c, 180, kin(T, 0.3), st=V, air=10)
    dashed_circle(d, c, 300, mix(V.BG, V.LINE, 0.5), 3, kin(T, 0.6), st=V)
    a = -math.pi / 2 + max(0, T - 0.8) * 0.35
    p = (c[0] + 300 * math.cos(a), c[1] + 300 * math.sin(a))
    sat(d, p, 0.7, kin(T, 0.8), st=V, ang=a + math.pi / 2)
    if T > 1.6:
        V.arrow(d, p, (p[0] - 110 * math.cos(a), p[1] - 110 * math.sin(a)), GRAV, 8, kin(T, 1.6))
    if T > 4.0:
        stamp(d, (CX, 1170), "but they never land", V.HILITE, 50, -5, kin(T, 4.0), popk(T, 4.0), st=V)
    V.caption_v(d, "So why don't they hit the ground?", t, 1330)

def s_gravity(d, t, dur):
    V.headline(d, ["Gravity up there?", "About 90%"], t, GRAV, 280, 80)
    T = tl(t, dur)
    for i, (lab, frac, col, st) in enumerate((("on the ground", 1.0, V.LINE, 0.6), ("about 400 km up", 0.886, GRAV, 1.8))):
        kk = kin(T, st)
        y = 560 + i * 230
        V.text(d, (90, y), lab, 44, V.TXT, "Bold", "lm", k=kk)
        L = 820 * frac * prog(T, st, st + 1.2)
        V.box(d, (90, y + 50, 910, y + 140), mix(V.PANEL, V.LINE, 0.08), None, 20, 0, kk, shadow=False)
        if L > 10: V.box(d, (90, y + 50, 90 + L, y + 140), col, None, 20, 0, kk, shadow=False)
        V.text(d, (90 + L - 20, y + 95), "100%" if i == 0 else "~90%", 44, V.ON_ACCENT, "Bold", "rm", k=kin(T, st + 1.0))
    if T > 4.2:
        stamp(d, (CX, 1120), "they float because they fall", V.ACCENT, 42, -4, kin(T, 4.2), popk(T, 4.2), st=V)
    V.caption_v(d, "Astronauts float because they're falling.", t, 1330)

def s_cannon(d, t, dur):
    V.headline(d, ["Throw it sideways,", "fast enough..."], t, VEL, 280, 76)
    T = tl(t, dur)
    c, scale = (CX, 820), 250
    k = kin(T, 0.3)
    earth(d, c, 190, k, st=V)
    mountain_cannon(d, (c[0], c[1] - 192 - 52), 0.85, k, st=V)
    for i, (v, col, st) in enumerate(((0.6, V.DIM, 0.8), (0.82, V.EXTRA, 2.0), (1.0, V.GOOD, 3.4))):
        pts = path_px(v, c, scale, 0.77)
        g = prog(T, st, st + (1.0 if v < 1 else 2.4))
        if g <= 0: continue
        part = grow(pts, g)
        V.line(d, part, col, 7, 1)
        dot(d, part[-1], 12, col, 1, st=V)
    V.caption_v(d, "...and the ground curves away as fast as it falls.", t, 1330)

def s_eight(d, t, dur):
    V.headline(d, ["The 8 km", "coincidence"], t, V.HILITE, 280, 88)
    T = tl(t, dur)
    k = kin(T, 0.3)
    x0, x1 = 110, 890
    def gy(x): return 640 + 300 * ((x - x0) / (x1 - x0)) ** 2
    pts = [(x, gy(x)) for x in np.linspace(x0, x1, 60)]
    d.polygon(pts + [(x1, 1020), (x0, 1020)], fill=V.fade(LAND, k))
    dashed(d, (x0, 640), (x1, 640), V.LINE, 4, kin(T, 0.8), st=V)
    V.line(d, [(x0, 520), (x1, 520)], V.TXT, 4, kin(T, 1.2))
    V.text(d, (CX, 490), "8 km", 44, V.TXT, "Bold", "mm", k=kin(T, 1.2))
    V.line(d, [(x1 + 10, 640), (x1 + 24, 640), (x1 + 24, gy(x1)), (x1 + 10, gy(x1))], GRAV, 5, kin(T, 2.0))
    V.pill(d, (330, 830), "ground drops ~5 m", 32, GRAV, kin(T, 2.0))
    u = prog(T, 2.6, 5.4)
    if u > 0:
        bp = [(x, gy(x) - 70) for x in np.linspace(x0, x0 + (x1 - x0) * u, 50)]
        V.line(d, bp, VEL, 6, 1)
        V.circle(d, bp[-1], 22, VEL, None, k=1)
    V.text(d, (CX, 1080), "you fall ~5 m in 1 s", 44, V.TXT, "Bold", "mm", k=kin(T, 3.4))
    V.text(d, (CX, 1150), "(curve exaggerated)", 32, V.DIM, "SemiBold", "mm", k=kin(T, 3.4))
    V.caption_v(d, "At about 8 km/s, you keep missing.", t, 1330)

def s_cta(d, t, dur):
    T = tl(t, dur)
    V.headline(d, ["Not floating.", "Falling."], t, V.TXT, 520, 86)
    p = popk(T, 1.2)
    if p > 0.02:
        V.box(d, (CX - 330 * p, 900 - 70 * p, CX + 330 * p, 900 + 70 * p), V.HILITE, None, 70, 0, min(1, p * 1.5))
        V.text(d, (CX, 900), "Watch the full video", 54, V.ON_ACCENT, "Bold", "mm", k=kin(T, 1.6, 0.3))
    V.arrow(d, (CX, 1160), (CX, 1000), V.HILITE, 10, kin(T, 2.0))
    sat(d, (CX, 360), 0.9, kin(T, 0.4), st=V)

SCENES = [("s1", s_hook, 6), ("s2", s_gravity, 8), ("s3", s_cannon, 8), ("s4", s_eight, 8), ("s5", s_cta, 5)]

NARRATION = {
 "s1": "Every satellite above you is falling, right now. It falls toward Earth every second, and never lands. Here's why.",
 "s2": "Up where the space station flies, gravity is still about ninety percent as strong. Astronauts float because they're falling.",
 "s3": "The trick is speed. Throw something sideways fast enough, and the ground curves away beneath it as fast as it falls.",
 "s4": "You fall about five metres in a second, and Earth curves down about five metres every eight kilometres. So at about eight kilometres per second, you keep missing.",
 "s5": "Satellites aren't floating. They're falling. The three big myths are busted in the full video.",
}
OUTPUT = "ep18_short_satellites_never_stop_falling_narrated.mp4"

def render(name, fn, dur): V.render_to("short18", name, fn, dur)

if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(V.preview("short18", SCENES))
