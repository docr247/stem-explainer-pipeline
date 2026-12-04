"""Tech 101, episode 29 Short: your internet crosses the ocean as light  (chalk style, 1080x1920)"""
import math, sys
import style
from style import clamp, mix
from ep4 import write, sketch_box, A, tick
from ep20 import chalk, chalk_arrow
from ep29 import glow, fibre, pulses, amp_tri, ocean, cable_path, along, LIGHT, CORE, CLAD, BITS

V = style.get("chalk", vertical=True)
W, H, FPS = V.W, V.H, V.FPS
VOICE, SPEED, LANG = V.VOICE, V.SPEED, V.LANG
CX = 500
HI, OK, BAD = V.HILITE, V.GOOD, V.BAD


def s_hook(d, t, dur):
    V.headline(d, ["Your internet", "is made of LIGHT"], t, V.TXT, 260, 80)
    k = A(t, dur, 0.05, 0.2)
    ocean(d, k, x0=70, x1=930, sea=560, bed=980, st=V, t=t)
    path = cable_path(x0=70, x1=930, sea=560, bed=980)
    chalk(d, path, V.TXT, A(t, dur, 0.15, 0.3), 6, V)
    if A(t, dur, 0.25, 0.3) > 0.5:
        for i in range(4):
            glow(d, along(path, ((t / dur) * 1.5 + i * 0.08) % 1), 13, LIGHT, 1, V)
    write(d, (CX, 1080), "a cable on the sea floor", 44, V.DIM, A(t, dur, 0.35, 0.5), "Regular", "mm", st=V)
    V.caption_v(d, "Glass threads about as thick as a hair", t, 1200)


def s_trap(d, t, dur):
    V.headline(d, ["Trapped by", "REFLECTION"], t, HI, 270, 84)
    k = A(t, dur, 0.05, 0.2)
    fibre(d, 70, 930, 760, k, core=70, clad=130, st=V)
    pts, x, up = [(70, 760)], 70, True
    while x < 930:
        x += 120
        pts.append((min(x, 930), 760 - 66 if up else 760 + 66)); up = not up
    chalk(d, pts, LIGHT, A(t, dur, 0.2, 0.55), 6, V)
    write(d, (CX, 960), "core ~9 µm across", 50, V.ACCENT, A(t, dur, 0.5, 0.62), "Bold", "mm", st=V)
    write(d, (CX, 1030), "(angles exaggerated)", 36, V.DIM, A(t, dur, 0.55, 0.65), "Regular", "mm", st=V)
    V.caption_v(d, "Light hitting the wall at a shallow angle can't escape", t, 1180)


def s_fade(d, t, dur):
    V.headline(d, ["It FADES", "as it goes"], t, BAD, 270, 84)
    k = A(t, dur, 0.05, 0.15)
    ox, oy, gw, gh = 140, 1000, 760, 480
    chalk_arrow(d, (ox, oy), (ox + gw + 20, oy), V.LINE, k, 4, V)
    chalk_arrow(d, (ox, oy), (ox, oy - gh - 20), V.LINE, k, 4, V)
    pts = [(ox + u / 100 * gw, oy - gh * 10 ** (-0.02 * u)) for u in range(0, 101, 2)]
    chalk(d, pts, LIGHT, A(t, dur, 0.15, 0.55), 6, V)
    write(d, (ox, oy + 50), "0 km", 36, V.DIM, k, "Regular", "mm", st=V)
    write(d, (ox + gw, oy + 50), "100 km", 36, V.DIM, k, "Regular", "mm", st=V)
    write(d, (ox + gw - 20, oy - 90), "~1% left", 50, HI, A(t, dur, 0.55, 0.65), "Bold", "rm", st=V)
    V.caption_v(d, "About 0.2 dB lost every km (typical)", t, 1200)


def s_boost(d, t, dur):
    V.headline(d, ["So it's BOOSTED", "as light"], t, OK, 270, 80)
    k = A(t, dur, 0.05, 0.2)
    y = 700
    chalk(d, [(80, y), (920, y)], V.TXT, k, 6, V)
    for i in range(4):
        amp_tri(d, 200 + i * 210, y, 26, clamp(k * 4 - i), st=V)
    for i in range(4):
        x = 110 + ((t * 170 + i * 210) % 800)
        glow(d, (x, y), 8 + 8 * (1 - ((x - 74) % 210) / 210), LIGHT, A(t, dur, 0.2, 0.3), V)
    sketch_box(d, (150, 820, 850, 1060), HI, A(t, dur, 0.35, 0.5), st=V)
    write(d, (CX, 890), "erbium-doped fibre", 48, HI, A(t, dur, 0.4, 0.55), "Bold", "mm", st=V)
    write(d, (CX, 970), "every 50–100 km", 46, V.TXT, A(t, dur, 0.48, 0.6), "Bold", "mm", st=V)
    V.caption_v(d, "The signal stays as light the whole way", t, 1200)


def s_cta(d, t, dur):
    k = A(t, dur, 0.04, 0.2)
    fibre(d, 120, 880, 440, k, core=26, clad=60, st=V)
    pulses(d, 120, 880, 440, BITS, t * 220, k, r=18, spacing=90, st=V)
    write(d, (CX, 650), "How fibre optics", 72, V.TXT, A(t, dur, 0.08, 0.24), "Bold", "mm", st=V)
    write(d, (CX, 750), "really work", 72, HI, A(t, dur, 0.14, 0.3), "Bold", "mm", st=V)
    k2 = A(t, dur, 0.3, 0.45)
    sketch_box(d, (150, 870, 850, 1000), V.ACCENT, k2, 60, 5, st=V)
    write(d, (CX, 935), "Watch the full video", 52, V.ACCENT, (k2 - 0.3) / 0.7, "Bold", "mm", st=V)
    bob = 12 * math.sin(t * 4)
    chalk_arrow(d, (CX, 1200 + bob), (CX, 1030 + bob), V.ACCENT, A(t, dur, 0.45, 0.6), 8, V)


SCENES = [("s1", s_hook, 7), ("s2", s_trap, 9), ("s3", s_fade, 9), ("s4", s_boost, 9), ("s5", s_cta, 5)]

NARRATION = {
 "s1": "This video probably crossed an ocean as flashes of light, inside glass threads about as thick as a hair, on the sea floor.",
 "s2": "The light travels in a core just nine micrometres wide. When it hits the wall at a shallow angle, it reflects straight back in. It's trapped.",
 "s3": "But even very pure glass scatters a little light. After a hundred kilometres, only about one percent is left.",
 "s4": "So every fifty to a hundred kilometres, an amplifier made of erbium-doped fibre boosts it, while it's still light. It never has to become electricity.",
 "s5": "Follow one bit across an ocean, in the full video.",
}
OUTPUT = "ep29_short_internet_made_of_light_narrated.mp4"


def render(name, fn, dur): V.render_to("short29", name, fn, dur)


if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(V.preview("short29", SCENES))
