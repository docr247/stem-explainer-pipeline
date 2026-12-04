"""Tech 101, episode 30 Short: your robot vacuum draws a map. Style: paper, vertical."""
import math, sys
import numpy as np
import style
from style import clamp, prog, pop, grow, mix
from ep5 import stamp
from ep15 import dot
from ep30 import (View, draw_grid, robot, rays, scan_dots, pose_at, cast, GRIDS, SCANS, GH, GW, ANGS, NA, LASER, UNK, FREE,
                  OCC, WALL, EST, OK, kin, drop, popk, draw_room, MATCH_POSE, MATCH_R, MATCH_OFF, BODY)

V = style.get("paper", vertical=True)
W, H, FPS = V.W, V.H, V.FPS
VOICE, SPEED, LANG = V.VOICE, V.SPEED, V.LANG
CX = 500                                   # centre of the safe area (x 70..930)

def tl(t, dur): return t * 8.0 / max(dur, 1e-6)
MV = View(110, 560, 130)                   # 6 m x 4 m home -> x 110..890, y 560..1080

def s_hook(d, t, dur):
    V.headline(d, ["Your robot vacuum", "draws a map"], t, V.TXT, 280, 78)
    T = tl(t, dur)
    k = kin(T, 0.3)
    u = prog(T, 0.5, 7.5)
    (x, y, h), i = pose_at(u)
    draw_grid(d, MV, GRIDS[i], k, st=V)
    rays(d, MV, x, y, SCANS[i], k, every=6, st=V)
    robot(d, MV.p(x, y), 0.19 * MV.sc, h, k, st=V, spin=t * 9)
    if T > 4.0:
        stamp(d, (CX, 1200), "on its first run", V.HILITE, 46, -4, kin(T, 4.0), popk(T, 4.0), st=V)
    V.caption_v(d, "So how does it see?", t, 1330)

SEE = (2.9, 2.0)
SEE_R = cast(*SEE, ANGS)

def s_lidar(d, t, dur):
    V.headline(d, ["A laser spins", "on top"], t, LASER, 280, 88)
    T = tl(t, dur)
    k = kin(T, 0.3)
    draw_room(d, MV, k, st=V)
    x, y = SEE
    rev = max(0.0, (T - 0.8) / 3.0)
    scan_dots(d, MV, x, y, SEE_R, k, upto=min(NA, int(NA * rev)), rad=5, st=V)
    qa = int(NA * (rev % 1)) % NA
    if T > 0.8:
        V.line(d, [MV.p(x, y), MV.p(x + math.cos(ANGS[qa]) * SEE_R[qa], y + math.sin(ANGS[qa]) * SEE_R[qa])], LASER, 4, k)
    robot(d, MV.p(x, y), 0.19 * MV.sc, -math.pi / 2, k, st=V, spin=ANGS[qa])
    V.pill(d, (CX, 1190), "hundreds of distances per turn", 34, LASER, kin(T, 4.0))
    V.caption_v(d, "Distances, all the way around.", t, 1330)

def s_grid(d, t, dur):
    V.headline(d, ["Free or", "occupied?"], t, V.TXT, 280, 92)
    T = tl(t, dur)
    k = kin(T, 0.3)
    u = prog(T, 0.6, 7.0)
    (x, y, h), i = pose_at(u)
    draw_grid(d, MV, GRIDS[i], k, lines=True, st=V)
    robot(d, MV.p(x, y), 0.19 * MV.sc, h, k, st=V)
    for q, (s, col) in enumerate((("free", FREE), ("occupied", OCC), ("unknown", UNK))):
        kk = kin(T, 1.0 + q * 0.6)
        bx = 130 + q * 270
        V.box(d, (bx, 1150, bx + 56, 1206), col, mix(UNK, WALL, 0.3), 8, 3, kk)
        V.text(d, (bx + 70, 1178), s, 34, V.TXT, "Bold", "lm", k=kk)
    V.caption_v(d, "The floor becomes a grid.", t, 1330)

def s_match(d, t, dur):
    V.headline(d, ["Guess, then", "correct"], t, OK, 280, 92)
    T = tl(t, dur)
    k = kin(T, 0.3)
    draw_grid(d, MV, GRIDS[-1], k, st=V)
    a = 1 - prog(T, 2.2, 6.0)
    x0, y0, _ = MATCH_POSE
    px, py, ph = x0 + MATCH_OFF[0] * a, y0 + MATCH_OFF[1] * a, MATCH_OFF[2] * a
    for q in range(0, NA, 2):
        r = MATCH_R[q]
        if r > 7.99: continue
        rx, ry = math.cos(ANGS[q]) * r, math.sin(ANGS[q]) * r
        dot(d, MV.p(px + rx * math.cos(ph) - ry * math.sin(ph), py + rx * math.sin(ph) + ry * math.cos(ph)), 5, LASER, kin(T, 0.8), st=V)
    robot(d, MV.p(px, py), 0.19 * MV.sc, -math.pi / 2 + ph, k, st=V, body=mix(BODY, EST, 0.5 * a))
    if T > 6.2:
        stamp(d, (CX, 1190), "it fits: found it!", OK, 46, -4, kin(T, 6.2), popk(T, 6.2), st=V)
    V.caption_v(d, "Line the scan up with the map.", t, 1330)

def s_cta(d, t, dur):
    T = tl(t, dur)
    V.headline(d, ["Feel, count, see,", "map, locate, plan"], t, V.TXT, 330, 80)
    p = popk(T, 1.2)
    if p > 0.02:
        V.box(d, (CX - 330 * p, 900 - 70 * p, CX + 330 * p, 900 + 70 * p), V.HILITE, None, 70, 0, min(1, p * 1.5))
        V.text(d, (CX, 900), "Watch the full video", 54, V.ON_ACCENT, "Bold", "mm", k=kin(T, 1.6, 0.3))
    V.arrow(d, (CX, 1160), (CX, 1000), V.HILITE, 10, kin(T, 2.0))
    V.text(d, (CX, 1240), "6 steps, start to finish", 48, V.DIM, "Bold", "mm", k=kin(T, 2.4))

SCENES = [("s1", s_hook, 6), ("s2", s_lidar, 8), ("s3", s_grid, 8), ("s4", s_match, 8), ("s5", s_cta, 4)]

NARRATION = {
 "s1": "Your robot vacuum draws a map of your home, on its very first run. So how does it see?",
 "s2": "That bump on top is a lidar. A laser spins around, measuring hundreds of distances every turn.",
 "s3": "Those readings fill a grid. Every square becomes free floor, or something solid.",
 "s4": "Counting wheel turns gives a first guess of where it is. Then it lines up its scan with the map, to correct that guess.",
 "s5": "All six steps are in the full video.",
}
OUTPUT = "ep30_short_robot_vacuum_map_narrated.mp4"

def render(name, fn, dur): V.render_to("short30", name, fn, dur)

if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(V.preview("short30", SCENES))
