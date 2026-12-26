"""Tech 101, episode 55 Short: a hard drive's head never touches the disk. Style: blueprint, vertical."""
import math, sys
import style
from style import clamp, prog, mix
from ep55 import (dot, ring, kin, check, cross, platter, arm, head_angle, media_strip, PATTERN,
                  BG, PANEL, LINE, TXT, DIM, AMBER, CYAN, GREEN, RED, METAL, HEAD, AIR, UP, DOWN)

V = style.get("blueprint", vertical=True)
W, H, FPS = V.W, V.H, V.FPS
VOICE, SPEED, LANG = V.VOICE, V.SPEED, V.LANG
CX = 500

def tl(t, dur): return t * 8.0 / max(dur, 1e-6)
def tx(d, x, y, s, size, col, k=1.0, w="Bold"): V.text(d, (x, y), s, size, col, w, "mm", k=k)

def s_hook(d, t, dur):
    V.headline(d, ["This head never", "touches the disk"], t, V.TXT, 250, 72)
    T = tl(t, dur)
    k = kin(T, 0.2)
    cx, cy, R = 420, 760, 300
    platter(d, cx, cy, R, k, t * 5.0)
    px, py, L = cx + R * 1.2, cy + R * 1.05, R * 1.3
    arm(d, px, py, L, head_angle(px, py, L, cx, cy, R * 0.6), k)
    V.caption_v(d, "It flies.", t, 1250)

def s_fly(d, t, dur):
    V.headline(d, ["It flies on", "moving air"], t, AIR, 250, 72)
    T = tl(t, dur)
    k = kin(T, 0.2)
    ys = 820
    d.rectangle([80, ys, 920, ys + 60], fill=V.fade(mix(PANEL, METAL, 0.6), k))
    for j in range(2):
        for i in range(6):
            xx = 80 + ((i * 150 + t * 320) % 780)
            if j == 1 and 300 < xx < 720: continue
            V.arrow(d, (xx, ys - 22 - j * 34), (xx + 50, ys - 22 - j * 34), mix(BG, AIR, 0.9 - j * 0.3), 3, k)
    d.polygon([(320, 600), (700, 650), (700, 770), (320, 750)], fill=V.fade(HEAD, k), outline=V.fade(TXT, k))
    tx(d, 510, 560, "the head's slider", 40, HEAD, k, "SemiBold")
    k2 = kin(T, 2.4)
    V.line(d, [(720, 772), (720, ys)], AMBER, 4, k2)
    tx(d, CX, 980, "gap: a few nanometres", 48, AMBER, k2)
    tx(d, CX, 1050, "not to scale", 30, DIM, k2, "Medium")
    V.caption_v(d, "Spinning air lifts it, like a tiny wing.", t, 1200)

def s_hair(d, t, dur):
    V.headline(d, ["Thousands of times", "thinner than a hair"], t, AMBER, 250, 68)
    T = tl(t, dur)
    k = kin(T, 0.2)
    # a hair's cross-section vs the gap (the gap is a hairline, and still exaggerated)
    V.circle(d, (CX, 720), 230, mix(PANEL, TXT, 0.25), TXT, 4, k, shadow=False)
    tx(d, CX, 720, "a hair", 52, TXT, k)
    tx(d, CX, 990, "≈ 50–100 micrometres", 40, DIM, k, "Medium")
    k2 = kin(T, 2.2)
    d.line([150, 1090, 850, 1090], fill=V.fade(AMBER, k2), width=2)
    tx(d, CX, 1140, "the gap: a few nanometres", 44, AMBER, k2)
    V.caption_v(d, "Even a speck of smoke is far bigger.", t, 1250)

def s_speed(d, t, dur):
    V.headline(d, ["At highway", "speed"], t, CYAN, 250, 76)
    T = tl(t, dur)
    k = kin(T, 0.2)
    cx, cy, R = CX, 700, 250
    platter(d, cx, cy, R, k, t * 7.0)
    a0 = math.degrees(t * 7.0) % 360
    d.arc([cx - R - 24, cy - R - 24, cx + R + 24, cy + R + 24], a0, a0 + 70, fill=V.fade(AMBER, kin(T, 1.0)), width=8)
    tx(d, CX, 1040, "7,200 rpm = 120 turns a second", 42, TXT, kin(T, 1.6), "SemiBold")
    tx(d, CX, 1110, "outer edge ≈ 130 km/h", 48, AMBER, kin(T, 2.6))
    V.caption_v(d, "Touching would be a head crash.", t, 1230)

def s_cta(d, t, dur):
    T = tl(t, dur)
    k = kin(T, 0.3, 0.8)
    V.text(d, (CX, 600), "How hard drives", 72, AMBER, "Bold", "mm", k=k)
    V.text(d, (CX, 700), "really work", 72, TXT, "Bold", "mm", k=k)
    k2 = kin(T, 1.4, 0.8)
    V.box(d, (150, 860, 850, 990), CYAN, CYAN, 65, 1, k2)
    if k2 > 0.5: V.text(d, (CX, 925), "Watch the full video", 52, BG, "Bold", "mm")
    V.arrow(d, (CX, 1160), (CX, 1040), CYAN, 8, kin(T, 2.2, 0.8))

SCENES = [("s1", s_hook, 5), ("s2", s_fly, 8), ("s3", s_hair, 7), ("s4", s_speed, 7), ("s5", s_cta, 4)]

NARRATION = {
 "s1": "The head inside a hard drive never touches the disk. It flies.",
 "s2": "The spinning disk drags air along, and the head's slider is shaped so that air lifts it, like a tiny wing. It rides just a few nanometres above the surface.",
 "s3": "That gap is thousands of times thinner than a human hair. Even a speck of smoke would be a boulder.",
 "s4": "And the disk spins at seven thousand two hundred r p m. Its outer edge moves at about a hundred and thirty kilometres an hour. A touch would be a head crash.",
 "s5": "Three hard drive myths, busted, in the full video.",
}
OUTPUT = "ep55_short_head_never_touches_narrated.mp4"

def render(name, fn, dur): V.render_to("short55", name, fn, dur)

if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(V.preview("short55", SCENES))
