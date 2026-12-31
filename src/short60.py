"""Tech 101, episode 60 Short: the automatic door can't see you. Style: paper, vertical."""
import math, sys
import style
from style import clamp, prog, pop, mix
from ep5 import stamp, tick_mark, cross_mark
from ep15 import dashed, dot, poly
from ep60 import (person, door_front, door_side, cone, arcs, wave, kin, popk, FD24,
                  YOU, WAVE, ECHO, HEAT, SAFE, CTRL, BAD, DARK, GREY)

V = style.get("paper", vertical=True)
W, H, FPS = V.W, V.H, V.FPS
VOICE, SPEED, LANG = V.VOICE, V.SPEED, V.LANG
CX = 500                                   # centre of the safe area (x 70..930)

def tl(t, dur): return t * 8.0 / max(dur, 1e-6)

def s_hook(d, t, dur):
    V.headline(d, ["This door", "can't see you"], t, V.TXT, 260, 86)
    T = tl(t, dur)
    k = kin(T, 0.3)
    door_front(d, CX, 1120, 300, 520, prog(T, 1.6, 3.0), k, st=V)
    u = prog(T, 0.4, 3.4)
    person(d, (CX, 1120), 0.6 + 0.35 * u, kin(T, 0.4), st=V, phase=t * 7 if u < 1 else None)
    if T > 3.6:
        stamp(d, (CX, 1220), "SO HOW DOES IT KNOW?", V.HILITE, 44, -4, kin(T, 3.6), popk(T, 3.6), st=V)
    V.caption_v(d, "No camera. No idea you're a person.", t, 1330)

def s_radar(d, t, dur):
    V.headline(d, ["The box above", "is a tiny radar"], t, V.TXT, 260, 80)
    T = tl(t, dur)
    k = kin(T, 0.3)
    fl = 1120
    sp = door_side(d, 840, fl, k, st=V)
    V.line(d, [(80, fl), (920, fl)], DARK, 6, k)
    cone(d, sp, fl, 200, 790, WAVE, kin(T, 0.6), 0.85)
    px = 300 + 25 * T
    person(d, (px, fl), 0.9, k, st=V, phase=t * 6)
    ang = math.atan2(fl - 180 - sp[1], px - sp[0])
    arcs(d, sp, [((t * 200) + q * 100) % 460 + 30 for q in range(5)], ang - 0.35, ang + 0.35, WAVE, kin(T, 1.0), 5, st=V)
    ke = kin(T, 2.6)
    if ke > 0.01:
        c = (px + 30, fl - 180)
        back = math.atan2(sp[1] - c[1], sp[0] - c[0])
        arcs(d, c, [((t * 200) + q * 100) % 320 + 20 for q in range(3)], back - 0.3, back + 0.3, ECHO, ke, 4, st=V)
    V.pill(d, (CX, 520), "weak microwaves out", 34, WAVE, kin(T, 1.0))
    V.pill(d, (CX, 600), "your echo back", 34, ECHO, kin(T, 2.6))
    V.caption_v(d, "Walk towards it, and your echo comes back a little higher.", t, 1230)

def s_beat(d, t, dur):
    V.headline(d, ["A shift of", f"~{round(FD24)} Hz"], t, V.TXT, 260, 86)
    T = tl(t, dur)
    k = kin(T, 0.3)
    V.box(d, (80, 420, 920, 1130), V.PANEL, None, 26, 0, k)
    V.text(d, (120, 480), "sent", 34, WAVE, "Bold", "lm", k=kin(T, 0.4))
    wave(d, 120, 560, 760, 34, 18, WAVE, kin(T, 0.4), ph=t * 4, width=5, st=V)
    V.text(d, (120, 650), "echo", 34, ECHO, "Bold", "lm", k=kin(T, 1.0))
    wave(d, 120, 730, 760, 34, 20, ECHO, kin(T, 1.0), ph=t * 4, width=5, st=V)
    kb = kin(T, 2.2)
    V.text(d, (120, 830), "mixed: a slow beat", 34, HEAT, "Bold", "lm", k=kb)
    wave(d, 120, 950, 760, 80, 19, HEAT, kb, ph=t * 4, width=4, env=lambda u: abs(math.cos(math.pi * 1.0 * u)), st=V)
    V.pill(d, (CX, 1070), "out of 24 billion!", 36, BAD, kin(T, 3.4))
    V.caption_v(d, "Mix it with the original, and the beat gives you away.", t, 1230)

def s_still(d, t, dur):
    V.headline(d, ["Stand still and", "the radar loses you"], t, V.TXT, 260, 76)
    T = tl(t, dur)
    k = kin(T, 0.3)
    door_front(d, CX, 1060, 300, 440, 1.0, k, st=V)
    ks = kin(T, 2.4)
    for j in range(2):
        for i in range(6):
            x = CX - 260 + i * 104 + j * 0
            y = 1080 + j * 40
            hit = abs(x - CX) < 80
            dot(d, (x, y), 12, BAD if hit else SAFE, ks, st=V)
    person(d, (CX, 1060), 0.95, k, st=V)
    V.line(d, [(120, 1180), (880, 1180)], WAVE, 5, kin(T, 0.8))
    V.text(d, (120, 1150), "radar: flat", 30, WAVE, "Bold", "lm", k=kin(T, 0.8))
    if T > 3.6:
        stamp(d, (CX, 470), "INFRARED SPOTS: STAY OPEN", SAFE, 36, -4, kin(T, 3.6), popk(T, 3.6), st=V)
    V.caption_v(d, "So infrared sensors watch the doorway too.", t, 1240)

def s_cta(d, t, dur):
    T = tl(t, dur)
    V.headline(d, ["How automatic", "doors really work"], t, V.TXT, 330, 80)
    p = popk(T, 1.2)
    if p > 0.02:
        V.box(d, (CX - 330 * p, 900 - 70 * p, CX + 330 * p, 900 + 70 * p), V.HILITE, None, 70, 0, min(1, p * 1.5))
        V.text(d, (CX, 900), "Watch the full video", 54, V.ON_ACCENT, "Bold", "mm", k=kin(T, 1.6, 0.3))
    V.arrow(d, (CX, 1160), (CX, 1000), V.HILITE, 10, kin(T, 2.0))
    V.text(d, (CX, 1240), "follow one walk through the door", 38, V.DIM, "Bold", "mm", k=kin(T, 2.4))

SCENES = [("s1", s_hook, 5), ("s2", s_radar, 8), ("s3", s_beat, 8), ("s4", s_still, 8), ("s5", s_cta, 4)]

NARRATION = {
 "s1": "This automatic door can't see you. No camera, no idea you're a person. So how does it know you're coming?",
 "s2": "The box above it is a tiny radar. It sends out weak microwaves, and listens for the echo. Walk towards it, and your echo comes back slightly higher in frequency.",
 "s3": "The shift is tiny: a couple of hundred hertz, out of twenty four billion. But mix the echo with the original, and you get a slow beat the sensor can't miss.",
 "s4": "Stand perfectly still, though, and there's no shift, so the radar loses you. That's why infrared presence sensors watch the doorway too, and keep it open.",
 "s5": "Follow one walk through the door, in the full video.",
}
OUTPUT = "ep60_short_door_cant_see_you_narrated.mp4"

def render(name, fn, dur): V.render_to("short60", name, fn, dur)

if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(V.preview("short60", SCENES))
