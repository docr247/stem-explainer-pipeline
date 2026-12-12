"""Tech 101, episode 42 Short: satellites see clouds in the dark. Style: paper, vertical."""
import math, sys
import style
from style import clamp, prog, pop, mix
from ep5 import stamp
from ep42 import (disc, satellite, wiggle, legend_bar, square, space_panel, kin, drop, popk,
                  VIS, IR, GEO, OK, SPACE)

V = style.get("paper", vertical=True)
W, H, FPS = V.W, V.H, V.FPS
VOICE, SPEED, LANG = V.VOICE, V.SPEED, V.LANG
CX = 500                                   # centre of the safe area (x 70..930)

def tl(t, dur): return t * 8.0 / max(dur, 1e-6)

def s_hook(d, t, dur):
    V.headline(d, ["How do you see", "clouds at night?"], t, V.TXT, 280, 84)
    T = tl(t, dur)
    k = kin(T, 0.3)
    space_panel(d, (70, 470, 930, 1170), k, st=V)
    sun = 1 - 0.8 * prog(T, 0.6, 3.4)
    if T < 4.0:
        disc(d, "vis", (CX, 840), 290, k, sun=sun, shadow=False, st=V)
    else:
        disc(d, "ir", (CX, 840), 290 * max(0.05, popk(T, 4.0)), kin(T, 4.0), shadow=False, st=V)
        stamp(d, (CX, 540), "SEE THE HEAT", IR, 46, -5, kin(T, 4.4), popk(T, 4.4), st=V)
    V.caption_v(d, "No sunlight. Still pictures.", t, 1240)

def s_glow(d, t, dur):
    V.headline(d, ["Everything warm", "glows infrared"], t, V.TXT, 280, 84)
    T = tl(t, dur)
    k = kin(T, 0.3)
    space_panel(d, (70, 470, 930, 1170), k, st=V)
    V.box(d, (70, 1030, 930, 1170), (34, 58, 96), None, 26, 0, k, shadow=False)
    V.text(d, (CX, 1100), "sea  +17 °C", 44, (220, 230, 240), "Bold", "mm", k=k)
    for x in (190, 360, 640, 810):
        wiggle(d, (x, 1020), (x, 820), IR, kin(T, 1.0), t + x, 9, 4, 8, st=V)
    kc = kin(T, 2.4)
    for (dx, dy, r) in ((-110, 20, 60), (-30, -20, 85), (70, 0, 75), (150, 25, 50)):
        V.circle(d, (CX + dx, 640 + dy), r, (236, 238, 246), None, k=kc, shadow=False)
    V.pill(d, (CX, 760), "cloud top  -50 °C", 36, V.BLUE, kin(T, 3.0))
    wiggle(d, (CX, 545), (CX, 490), IR, kin(T, 3.6), t, 4, 2, 3, st=V)
    V.caption_v(d, "Cold cloud tops glow less than the warm sea.", t, 1240)

def s_white(d, t, dur):
    V.headline(d, ["Cold gets", "painted white"], t, V.TXT, 280, 84)
    T = tl(t, dur)
    k = kin(T, 0.3)
    space_panel(d, (70, 470, 930, 1170), k, st=V)
    disc(d, "ir" if T < 4.0 else "irc", (CX, 800), 270, k, shadow=False, st=V)
    legend_bar(d, (150, 1100, 850, 1120), "warm", "cold", None, kin(T, 1.4), st=V)
    if T > 4.4:
        stamp(d, (CX, 560), "STORM TOPS", IR, 44, -5, kin(T, 4.4), popk(T, 4.4), st=V)
    V.caption_v(d, "Higher cloud is colder, so it shows whiter.", t, 1240)

def s_fog(d, t, dur):
    V.headline(d, ["Low fog almost", "disappears"], t, V.TXT, 280, 84)
    T = tl(t, dur)
    crop = (250, 40, 450, 240)
    square(d, "ir", (110, 470, 480, 840), kin(T, 0.3), crop=crop, st=V)
    V.pill(d, (295, 890), "one channel", 30, IR, kin(T, 0.8))
    square(d, "fog", (520, 470, 890, 840), kin(T, 2.6), crop=crop, st=V)
    V.pill(d, (705, 890), "two compared", 30, V.HILITE, kin(T, 3.0))
    if T > 3.6:
        stamp(d, (680, 650), "FOG!", V.HILITE, 46, -6, kin(T, 3.6), popk(T, 3.6), st=V)
    V.pill(d, (CX, 1000), "3.9 µm minus 10.8 µm", 34, V.DIM, kin(T, 4.4))
    V.caption_v(d, "Fog matches the ground. Two channels catch it.", t, 1150)

def s_cta(d, t, dur):
    T = tl(t, dur)
    V.headline(d, ["Visible vs infrared,", "head to head"], t, V.TXT, 330, 70)
    p = popk(T, 1.2)
    if p > 0.02:
        V.box(d, (CX - 330 * p, 900 - 70 * p, CX + 330 * p, 900 + 70 * p), V.HILITE, None, 70, 0, min(1, p * 1.5))
        V.text(d, (CX, 900), "Watch the full video", 54, V.ON_ACCENT, "Bold", "mm", k=kin(T, 1.6, 0.3))
    V.arrow(d, (CX, 1160), (CX, 1000), V.HILITE, 10, kin(T, 2.0))
    V.text(d, (CX, 1240), "how weather satellites work", 46, V.DIM, "Bold", "mm", k=kin(T, 2.4))

SCENES = [("s1", s_hook, 6), ("s2", s_glow, 8), ("s3", s_white, 8), ("s4", s_fog, 8), ("s5", s_cta, 4)]

NARRATION = {
 "s1": "At midnight there's no sunlight on the clouds. So how do weather satellites still photograph them? They see heat.",
 "s2": "Everything warm gives off infrared, day and night. And a cloud top high in the sky is cold, so it glows much less than the warm sea below.",
 "s3": "Each pixel becomes a temperature. Cold is painted white, so the highest, coldest clouds stand out, like the tops of big storms.",
 "s4": "The tricky one is low fog. It's about as warm as the ground, so it nearly vanishes. Comparing two infrared channels makes it pop out.",
 "s5": "Visible versus infrared, head to head, in the full video.",
}
OUTPUT = "ep42_short_clouds_in_the_dark_narrated.mp4"

def render(name, fn, dur): V.render_to("short42", name, fn, dur)

if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(V.preview("short42", SCENES))
