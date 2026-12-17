"""Tech 101, episode 46 Short: what if every rope on your lift snapped? Style: blueprint, vertical."""
import math, sys
import style
from style import clamp, prog, mix
from ep46 import (dot, kin, rails, rig, car, governor, safety_gear, hspring, BG, PANEL, LINE, TXT, DIM,
                  AMBER, CYAN, GREEN, RED, CAR, GOV, SAFE, BRAKE, RAIL, ROPE)

V = style.get("blueprint", vertical=True)
W, H, FPS = V.W, V.H, V.FPS
VOICE, SPEED, LANG = V.VOICE, V.SPEED, V.LANG
CX = 500

def tl(t, dur): return t * 8.0 / max(dur, 1e-6)
def tx(d, x, y, s, size, col, k=1.0, w="Bold"): V.text(d, (x, y), s, size, col, w, "mm", k=k)

def s_hook(d, t, dur):
    V.headline(d, ["What if every rope", "on your lift snapped?"], t, V.TXT, 250, 66)
    T = tl(t, dur)
    k = kin(T, 0.1)
    snap = kin(T, 2.4, 0.3)
    fall = min(60, 30 * max(0.0, T - 2.4) ** 2) if snap > 0 else 0
    rails(d, 240, 600, 470, 1130, k)
    rig(d, 420, 660, 520, 800 + fall, 760, k, car_w=300, car_h=260, snap=snap, cw_h=220, show_motor=False)
    V.caption_v(d, "It would catch itself.", t, 1220)

def s_governor(d, t, dur):
    V.headline(d, ["It watches", "its own speed"], t, GOV, 250, 72)
    T = tl(t, dur)
    k = kin(T, 0.2)
    sp = clamp((T - 0.5) / 5.0)
    ang = 0.8 * T + 2.0 * sp * sp * T
    governor(d, CX, 720, 230, ang, sp, k, GOV, sp > 0.85)
    d.arc([CX - 238, 482, CX + 238, 958], 180, 360, fill=V.fade(GOV, k), width=6)
    for sg in (-1, 1): d.line([CX + sg * 238, 720, CX + sg * 238, 960], fill=V.fade(GOV, k), width=6)
    tx(d, CX, 1060, "too fast? weights fly out", 44, TXT, kin(T, 2.5), "SemiBold")
    V.caption_v(d, "The governor trips at a set speed.", t, 1200)

def s_wedges(d, t, dur):
    V.headline(d, ["Then wedges", "grab the rails"], t, SAFE, 250, 72)
    T = tl(t, dur)
    k = kin(T, 0.2)
    safety_gear(d, CX, 780, kin(T, 1.6, 2.0), k, 1.15, SAFE, 40, 560)
    tx(d, CX, 1130, "the harder it falls, the harder they bite", 34, TXT, kin(T, 3.6), "SemiBold")
    V.caption_v(d, "No electricity needed.", t, 1230)

def s_brake(d, t, dur):
    V.headline(d, ["Power cut?", "The brake goes ON"], t, BRAKE, 250, 72)
    T = tl(t, dur)
    k = kin(T, 0.2)
    off = kin(T, 2.6, 0.4)
    cx, cy, r = CX, 760, 140
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=V.fade(PANEL, k), outline=V.fade(TXT, k), width=6)
    dot(d, cx, cy, 20, TXT, k)
    gap = 40 * (1 - off)
    for sg in (-1, 1):
        xs = cx + sg * (r + 12 + gap)
        d.rounded_rectangle([min(xs, xs + sg * 40), cy - 110, max(xs, xs + sg * 40), cy + 110], 10, fill=V.fade(BRAKE, k))
        xe = cx + sg * 420
        d.rectangle([min(xe, xe + sg * 20), cy - 130, max(xe, xe + sg * 20), cy + 130], fill=V.fade(DIM, k))
        hspring(d, xs + sg * 40, xe, cy, 46, 5, TXT, k, 6)
    tx(d, CX, 1000, "springs push it on", 46, TXT, kin(T, 1.0), "SemiBold")
    tx(d, CX, 1065, "power only holds it off", 40, DIM, kin(T, 1.6), "Medium")
    V.caption_v(d, "Every layer fails safe.", t, 1200)

def s_cta(d, t, dur):
    T = tl(t, dur)
    k = kin(T, 0.3, 0.8)
    V.text(d, (CX, 600), "How lifts catch", 72, AMBER, "Bold", "mm", k=k)
    V.text(d, (CX, 700), "themselves", 72, TXT, "Bold", "mm", k=k)
    k2 = kin(T, 1.4, 0.8)
    V.box(d, (150, 860, 850, 990), CYAN, CYAN, 65, 1, k2)
    if k2 > 0.5: V.text(d, (CX, 925), "Watch the full video", 52, BG, "Bold", "mm")
    V.arrow(d, (CX, 1160), (CX, 1040), CYAN, 8, kin(T, 2.2, 0.8))

SCENES = [("s1", s_hook, 5), ("s2", s_governor, 7), ("s3", s_wedges, 7), ("s4", s_brake, 7), ("s5", s_cta, 4)]

NARRATION = {
 "s1": "What would happen if every rope holding your lift snapped at once? Almost certainly, it would catch itself.",
 "s2": "A wheel called the governor spins with the car. If the car goes too fast, weights inside fly outward and trip it.",
 "s3": "That pulls wedges up against the steel guide rails. The harder the car tries to fall, the harder they bite.",
 "s4": "And the motor brake is held off only by electricity. Cut the power, and springs clamp it shut.",
 "s5": "Every layer is in the full video.",
}
OUTPUT = "ep46_short_lift_catches_itself_narrated.mp4"

def render(name, fn, dur): V.render_to("short46", name, fn, dur)

if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(V.preview("short46", SCENES))
