"""Tech 101, episode 25 Short: a solar panel is a one-way slope for electrons. Style: blueprint, vertical."""
import math, sys
import style
from style import clamp, prog, mix, ease
from ep25 import (dot, ring, lerp, wavy, photon, electron, hole, ion, sun, bulb, cell_square, panel_grid, lattice, bond_slot, kin,
                  LIGHT, ELEC, HOLE, NCOL, PCOL, SI, CELL, BG, PANEL, LINE, TXT, DIM, AMBER, GREEN, CYAN)

V = style.get("blueprint", vertical=True)
W, H, FPS = V.W, V.H, V.FPS
VOICE, SPEED, LANG = V.VOICE, V.SPEED, V.LANG
CX = 500                                   # centre of the safe area (x 70..930)

def tl(t, dur): return t * 8.0 / max(dur, 1e-6)

def s_hook(d, t, dur):
    V.headline(d, ["No moving parts.", "No fuel."], t, V.TXT, 260, 80)
    T = tl(t, dur)
    k = kin(T, 0.3)
    sun(d, 230, 560, 60, k, T)
    panel_grid(d, 300, 700, 5, 6, 90, kin(T, 0.6))
    for i in range(4):
        u = clamp((T - 1.0 - i * 0.3) % 2.0 / 1.0)
        wavy(d, (290 + i * 10, 620 + i * 8), (420 + i * 120, 820 + (i % 2) * 160), LIGHT, kin(T, 0.6), u, 7, 26, 4)
    V.caption_v(d, "So how does sunlight become electricity?", t, 1330)

def s_free(d, t, dur):
    V.headline(d, ["Light knocks", "electrons loose"], t, LIGHT, 260, 80)
    T = tl(t, dur)
    x0, y0, sp = 200, 560, 200
    k = kin(T, 0.2)
    A, B = (1, 1), (2, 1)
    broken = T > 2.2
    lattice(d, x0, y0, 4, 3, sp, k, missing={((A, B), 0)} if broken else set(), r=44)
    hit = bond_slot(x0, y0, sp, A, B, 0)
    u = kin(T, 0.8, 1.4)
    if T < 2.4: wavy(d, (hit[0] - 160, 440), hit, LIGHT, 1.0, u, 9, 30, 5)
    if broken:
        ue = kin(T, 2.2, 2.0)
        p = lerp(hit, (hit[0] + 120, 1110), ue)
        electron(d, p[0], p[1], 1.0, 16)
        hole(d, hit[0], hit[1], 1.0, 16)
        V.text(d, (p[0], p[1] + 50), "free electron", 34, ELEC, "Bold", "mm", k=kin(T, 2.8))
        V.text(d, (hit[0] - 40, hit[1] - 60), "hole", 34, HOLE, "Bold", "mm", k=kin(T, 3.4))
    V.caption_v(d, "But alone, they just fall back. No current.", t, 1330)

def s_junction(d, t, dur):
    V.headline(d, ["Two kinds of silicon", "make a one-way slope"], t, AMBER, 260, 66)
    T = tl(t, dur)
    k = kin(T, 0.2)
    V.box(d, (90, 480, 490, 1160), mix(BG, PCOL, 0.12), PCOL, 14, 3, k)
    V.box(d, (510, 480, 910, 1160), mix(BG, NCOL, 0.12), NCOL, 14, 3, k)
    V.text(d, (290, 450), "p-type", 40, PCOL, "Bold", "mm", k=k)
    V.text(d, (710, 450), "n-type", 40, NCOL, "Bold", "mm", k=k)
    kf = kin(T, 1.0)
    for y in (600, 820, 1040):
        ion(d, 440, y, -1, PCOL, kf, 22); ion(d, 560, y, 1, NCOL, kf, 22)
        V.arrow(d, (600, y + 60), (400, y + 60), AMBER, 6, kf)
    for i in range(8):
        t0 = 1.6 + i * 0.6
        if T < t0: continue
        y = 560 + (i * 83) % 560
        u = clamp((T - t0) / 0.4)
        if u < 1:
            photon(d, 500, 380 + (y - 380) * u, 1.0, LIGHT, 12); continue
        v = kin(T, t0 + 0.4, 1.0)
        electron(d, 500 + 360 * v, y, 1.0, 14)
        hole(d, 500 - 360 * v, y, 1.0, 15)
    V.caption_v(d, "The junction's field sweeps electrons one way, holes the other.", t, 1230)

def s_wire(d, t, dur):
    V.headline(d, ["Add a wire:", "current flows"], t, GREEN, 260, 80)
    T = tl(t, dur)
    k = kin(T, 0.2)
    loop = [(260, 640), (260, 470), (740, 470), (740, 640), (740, 1000), (260, 1000), (260, 820)]
    d.line(loop, fill=V.fade(TXT, k), width=6)
    V.box(d, (150, 640, 370, 820), CELL, NCOL, 10, 3, k)
    V.text(d, (260, 730), "cell", 34, TXT, "Bold", "mm", k=k)
    bulb(d, 740, 700, kin(T, 1.0, 0.8), k)
    segs = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(loop[:-1], loop[1:])]
    L = sum(segs)
    for i in range(12):
        s = ((T * 0.15 + i / 12) % 1.0) * L
        for (a, b), sl in zip(zip(loop[:-1], loop[1:]), segs):
            if s <= sl:
                p = lerp(a, b, s / sl)
                if not (640 < p[1] < 820 and p[0] in (260, 740)): electron(d, p[0], p[1], kin(T, 1.0), 12)
                break
            s -= sl
    V.text(d, (CX, 1110), "≈ 0.5 V per cell", 48, GREEN, "Bold", "mm", k=kin(T, 2.6))
    V.text(d, (CX, 1180), "60 cells in series ≈ 30 V", 44, TXT, "Bold", "mm", k=kin(T, 3.4))
    V.caption_v(d, "Light keeps the pump going.", t, 1300)

def s_cta(d, t, dur):
    T = tl(t, dur)
    k = kin(T, 0.3, 0.8)
    V.text(d, (CX, 600), "How a solar", 80, TXT, "Bold", "mm", k=k)
    V.text(d, (CX, 700), "panel really", 80, TXT, "Bold", "mm", k=k)
    V.text(d, (CX, 800), "works", 80, AMBER, "Bold", "mm", k=k)
    k2 = kin(T, 1.4, 0.8)
    V.box(d, (150, 920, 850, 1050), CYAN, CYAN, 65, 1, k2)
    if k2 > 0.5: V.text(d, (CX, 985), "Watch the full video", 52, BG, "Bold", "mm")
    V.arrow(d, (CX, 1220), (CX, 1100), CYAN, 8, kin(T, 2.2, 0.8))

SCENES = [("s1", s_hook, 5), ("s2", s_free, 7), ("s3", s_junction, 7), ("s4", s_wire, 7), ("s5", s_cta, 4)]

NARRATION = {
 "s1": "A solar panel has no moving parts and no fuel. So how does sunlight turn into electricity?",
 "s2": "Light hits the silicon and knocks electrons loose, leaving holes behind. But on their own, those electrons just wander, and fall back in. No current.",
 "s3": "So the cell joins two kinds of silicon. Where they meet, a built-in electric field sweeps electrons one way, and holes the other.",
 "s4": "Connect a wire, and the electrons flow round through your lamp. About half a volt per cell. Sixty cells in a row give about thirty volts.",
 "s5": "From one atom to your socket, it's all in the full video.",
}
OUTPUT = "ep25_short_solar_panel_one_way_slope_narrated.mp4"

def render(name, fn, dur): V.render_to("short25", name, fn, dur)

if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(V.preview("short25", SCENES))
