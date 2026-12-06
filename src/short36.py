"""Tech 101, episode 36 Short: your speaker is a motor. Style: paper, vertical."""
import math, sys
import style
from style import clamp, prog, pop, mix
from ep5 import stamp
from ep36 import (speaker_cut, speaker_front, air_dots, dotx, plot, drum, kin, drop, popk,
                  COIL, MAGNET, AIR, PUSH, FIELD, SIG)

V = style.get("paper", vertical=True)
W, H, FPS = V.W, V.H, V.FPS
VOICE, SPEED, LANG = V.VOICE, V.SPEED, V.LANG
CX = 500                                   # centre of the safe area (x 70..930)

def tl(t, dur): return t * 8.0 / max(dur, 1e-6)

def s_hook(d, t, dur):
    V.headline(d, ["Your speaker", "is a motor"], t, V.TXT, 280, 92)
    T = tl(t, dur)
    k = kin(T, 0.3)
    a = prog(T, 1.2, 2.0)
    speaker_cut(d, CX + 40, 800, 210, k, st=V, dx=8 * a * math.sin(t * 12), cur=a * math.sin(t * 12))
    if T > 3.6:
        stamp(d, (CX, 1160), "it pushes air", V.HILITE, 50, -4, kin(T, 3.6), popk(T, 3.6), st=V)
    V.caption_v(d, "Coil + magnet + cone", t, 1330)

def s_force(d, t, dur):
    V.headline(d, ["Current + magnet", "= a push"], t, V.TXT, 280, 80)
    T = tl(t, dur)
    k = kin(T, 0.3)
    rev = T > 4.6
    V.box(d, (CX - 300, 460, CX + 300, 540), MAGNET, None, 14, 0, k)
    V.text(d, (CX, 500), "N", 48, V.ON_ACCENT, "Bold", "mm", k=k)
    V.box(d, (CX - 300, 960, CX + 300, 1040), (90, 120, 200), None, 14, 0, k)
    V.text(d, (CX, 1000), "S", 48, V.ON_ACCENT, "Bold", "mm", k=k)
    for i in range(6):
        x = CX - 250 + i * 100
        V.arrow(d, (x, 560), (x, 940), FIELD, 4, kin(T, 0.8))
    kc = kin(T, 1.6)
    dotx(d, (CX, 750), 60, COIL, kc, st=V, into=rev)
    kp = kin(T, 2.4)
    sg = -1 if rev else 1
    V.arrow(d, (CX + sg * 80, 750), (CX + sg * 330, 750), PUSH, 16, kp)
    V.pill(d, (CX + sg * 200, 860), "push", 36, PUSH, kp)
    V.caption_v(d, "Reverse the current: the push reverses.", t, 1240)

def s_cone(d, t, dur):
    V.headline(d, ["The cone", "squeezes the air"], t, V.TXT, 280, 84)
    T = tl(t, dur)
    k = kin(T, 0.3)
    ph = 2 * math.pi * 0.9 * t
    a = prog(T, 0.8, 1.6)
    speaker_cut(d, 230, 760, 120, k, st=V, dx=10 * math.sin(ph) * a)
    x0 = 320
    disp = lambda x: (12 * math.sin(ph - 2 * math.pi * (x - x0) / 260) * a) if x > x0 else 0
    air_dots(d, (x0, 560, 930, 960), disp, kin(T, 0.6), gap=24, r=5, st=V)
    V.pill(d, (CX + 120, 1040), "about 340 metres a second", 34, AIR, kin(T, 3.0))
    V.caption_v(d, "Faster = higher pitch. Further = louder.", t, 1200)

def s_sizes(d, t, dur):
    V.headline(d, ["Big cone: bass", "Small cone: treble"], t, V.TXT, 280, 76)
    T = tl(t, dur)
    k = kin(T, 0.3)
    V.box(d, (CX - 260, 440, CX + 260, 1140), (176, 128, 86), None, 26, 0, k)
    speaker_front(d, (CX, 570), 90, kin(T, 2.2), wob=math.sin(t * 40), st=V)
    speaker_front(d, (CX, 890), 210, k, wob=math.sin(t * 5), st=V)
    V.caption_v(d, "Heavy cones can't move fast enough for highs.", t, 1240)

def s_cta(d, t, dur):
    T = tl(t, dur)
    V.headline(d, ["Numbers, voltage, push,", "air, box, ear"], t, V.TXT, 330, 70)
    p = popk(T, 1.2)
    if p > 0.02:
        V.box(d, (CX - 330 * p, 900 - 70 * p, CX + 330 * p, 900 + 70 * p), V.HILITE, None, 70, 0, min(1, p * 1.5))
        V.text(d, (CX, 900), "Watch the full video", 54, V.ON_ACCENT, "Bold", "mm", k=kin(T, 1.6, 0.3))
    V.arrow(d, (CX, 1160), (CX, 1000), V.HILITE, 10, kin(T, 2.0))
    V.text(d, (CX, 1240), "one drum hit, followed", 48, V.DIM, "Bold", "mm", k=kin(T, 2.4))

SCENES = [("s1", s_hook, 6), ("s2", s_force, 8), ("s3", s_cone, 8), ("s4", s_sizes, 8), ("s5", s_cta, 4)]

NARRATION = {
 "s1": "Your speaker is secretly a motor. Just a coil of wire, a magnet, and a cone, pushing the air back and forth.",
 "s2": "Send a current through a wire in a magnetic field, and it gets pushed. Reverse the current, and the push reverses. The music's signal does exactly that.",
 "s3": "The coil drags the cone, and the cone squeezes and stretches the air. Faster moves make a higher pitch. Bigger moves are louder.",
 "s4": "Deep bass needs a big cone to move lots of air. But big cones are heavy, so highs get a small, light tweeter.",
 "s5": "The full journey, from your phone to your ear, is in the full video.",
}
OUTPUT = "ep36_short_speaker_is_a_motor_narrated.mp4"

def render(name, fn, dur): V.render_to("short36", name, fn, dur)

if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(V.preview("short36", SCENES))
