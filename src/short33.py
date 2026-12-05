"""Tech 101, episode 33 Short: your files are trapped electrons. Style: paper, vertical."""
import math, sys
import style
from style import clamp, prog, pop, mix
from ep5 import stamp, tick_mark
from ep33 import (transistor, electron, ssd_board, bump_curve, kin, drop, popk, ELEC, ONE, ZERO, OXIDE, TRAP, CHAN, BAD, OK)

V = style.get("paper", vertical=True)
W, H, FPS = V.W, V.H, V.FPS
VOICE, SPEED, LANG = V.VOICE, V.SPEED, V.LANG
CX = 500                                   # centre of the safe area (x 70..930)

def tl(t, dur): return t * 8.0 / max(dur, 1e-6)

def s_hook(d, t, dur):
    V.headline(d, ["Your files are", "trapped electrons"], t, V.TXT, 280, 76)
    T = tl(t, dur)
    k = kin(T, 0.3)
    ssd_board(d, CX, 560, 800, k, st=V)
    ne = int(12 * prog(T, 2.0, 5.0))
    transistor(d, CX, 760, 820, kin(T, 1.0), fg=True, ne=ne, st=V, lab_size=26)
    V.line(d, [(CX - 120, 670), (CX - 205, 760)], V.LINE, 3, kin(T, 1.0))
    V.line(d, [(CX + 120, 670), (CX + 205, 760)], V.LINE, 3, kin(T, 1.0))
    if T > 5.0:
        stamp(d, (CX, 1260), "power off: still there", OK, 44, -4, kin(T, 5.0), popk(T, 5.0), st=V)
    V.caption_v(d, "How does an SSD remember?", t, 1380)

def s_trap(d, t, dur):
    V.headline(d, ["A box with", "no door"], t, TRAP, 280, 90)
    T = tl(t, dur)
    k = kin(T, 0.3)
    b = transistor(d, CX, 560, 820, k, fg=True, ne=12, st=V, lab_size=26)
    fb = b["fg"]
    kl = kin(T, 1.6)
    V.pill(d, (CX, 500), "insulator all around", 34, mix(OXIDE, V.TXT, 0.6), kl)
    V.pill(d, (CX, 1060), "wired to nothing", 34, TRAP, kin(T, 2.6))
    V.caption_v(d, "Electrons can't get out. No power needed.", t, 1240)

def s_tunnel(d, t, dur):
    V.headline(d, ["About 20 volts", "pushes them in"], t, V.BAD, 280, 84)
    T = tl(t, dur)
    k = kin(T, 0.3)
    hv = prog(T, 0.8, 1.4)
    ne = int(12 * prog(T, 1.6, 6.5))
    b = transistor(d, CX, 600, 820, k, fg=True, ne=ne, chan=0.5 * hv, cg_glow=hv, st=V, lab_size=26)
    fb = b["fg"]
    if 1.6 < T < 6.7:
        for q in range(4):
            u = ((T - 1.6) * 0.9 + q / 4) % 1
            x = fb[0] + 60 + q * (fb[2] - fb[0] - 120) / 3
            y = b["sub_top"] + 10 - (b["sub_top"] + 10 - fb[3] + 20) * u
            electron(d, (x, y), 13, k, st=V)
    V.pill(d, (CX, 1100), "quantum tunnelling", 38, V.EXTRA, kin(T, 3.0))
    V.caption_v(d, "Straight through the insulator.", t, 1240)

def s_read(d, t, dur):
    V.headline(d, ["Does it switch on?", "1 or 0"], t, V.TXT, 280, 76)
    T = tl(t, dur)
    for q, (ne, lab, col) in enumerate(((0, "on: 1", ONE), (12, "off: 0", ZERO))):
        kk = kin(T, 0.4 + q * 1.4)
        rv = prog(T, 3.0, 3.6)
        transistor(d, CX, 480 + q * 420, 600, kk, fg=True, ne=ne, chan=rv if q == 0 else 0, flow=t if q == 0 else None, st=V, lab_size=22)
        V.pill(d, (CX + 330, 560 + q * 420), lab, 34, col, kin(T, 3.6 + q * 0.6), anchor="mm")
    V.caption_v(d, "Trapped charge moves the switch-on point.", t, 1260)

def s_cta(d, t, dur):
    T = tl(t, dur)
    V.headline(d, ["Switch, trap, write,", "read, chip, controller"], t, V.TXT, 330, 70)
    p = popk(T, 1.2)
    if p > 0.02:
        V.box(d, (CX - 330 * p, 900 - 70 * p, CX + 330 * p, 900 + 70 * p), V.HILITE, None, 70, 0, min(1, p * 1.5))
        V.text(d, (CX, 900), "Watch the full video", 54, V.ON_ACCENT, "Bold", "mm", k=kin(T, 1.6, 0.3))
    V.arrow(d, (CX, 1160), (CX, 1000), V.HILITE, 10, kin(T, 2.0))
    V.text(d, (CX, 1240), "6 layers, built up", 48, V.DIM, "Bold", "mm", k=kin(T, 2.4))

SCENES = [("s1", s_hook, 6), ("s2", s_trap, 8), ("s3", s_tunnel, 8), ("s4", s_read, 8), ("s5", s_cta, 4)]

NARRATION = {
 "s1": "Your files are electrons, trapped in tiny boxes. That's how an SSD remembers, even with the power off.",
 "s2": "Each memory cell has a floating gate, sealed in insulator and wired to nothing. Electrons put in there can't get out.",
 "s3": "So how do they get in? A high voltage, around twenty volts, pulls them straight through the insulator. That's quantum tunnelling.",
 "s4": "Trapped electrons make the cell harder to switch on. So switching on means a one, and staying off means a zero.",
 "s5": "All six layers are in the full video.",
}
OUTPUT = "ep33_short_ssd_trapped_electrons_narrated.mp4"

def render(name, fn, dur): V.render_to("short33", name, fn, dur)

if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(V.preview("short33", SCENES))
