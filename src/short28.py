"""Tech 101, episode 28 Short: your phone feels gravity (accelerometer vs gyroscope). Style: blueprint, vertical."""
import math, sys
import style
from style import clamp, prog, mix, ease
from ep28 import (dot, ring, lerp, rot, phone, spring, mass, readout, zaxis, kin,
                  ACC, GYRO, GRAV, FUSED, XC, YC, ZC, MASS, SPRING, PHONE, BG, PANEL, LINE, TXT, DIM, AMBER, GREEN, CYAN, RED)

V = style.get("blueprint", vertical=True)
W, H, FPS = V.W, V.H, V.FPS
VOICE, SPEED, LANG = V.VOICE, V.SPEED, V.LANG
CX = 500                                   # centre of the safe area (x 70..930)

def tl(t, dur): return t * 8.0 / max(dur, 1e-6)

def s_hook(d, t, dur):
    V.headline(d, ["Your phone is lying still.", "It says it's going UP."], t, V.TXT, 250, 62)
    T = tl(t, dur)
    k = kin(T, 0.3)
    d.line([150, 900, 850, 900], fill=V.fade(LINE, k), width=8)
    d.rounded_rectangle([330, 864, 670, 896], 10, fill=V.fade(PHONE, k), outline=V.fade(DIM, k), width=3)
    ku = kin(T, 1.2)
    V.arrow(d, (CX, 840), (CX, 520), GRAV, 10, ku)
    V.text(d, (CX + 40, 600), "+9.8 m/s²", 52, GRAV, "Bold", "lm", mono=True, k=ku)
    V.caption_v(d, "That's how it knows which way is up.", t, 1100)

def s_spring(d, t, dur):
    V.headline(d, ["A tiny weight", "on silicon springs"], t, ACC, 250, 76)
    T = tl(t, dur)
    k = kin(T, 0.2)
    bx0, bx1, by0, by1 = 330, 670, 430, 1060
    V.box(d, (bx0, by0, bx1, by1), PANEL, LINE, 14, 4, k)
    sag = 80 * kin(T, 1.2, 1.5)
    cy = (by0 + by1) / 2 + sag
    spring(d, (CX, by0 + 4), (CX, cy - 70), 7, 26, SPRING, k, 6)
    spring(d, (CX + 0, cy + 70), (CX, by1 - 4), 4, 26, SPRING, k, 6)
    mass(d, CX - 90, cy - 70, CX + 90, cy + 70, k, "")
    V.arrow(d, (800, 560), (800, 820), GRAV, 8, kin(T, 0.8))
    V.text(d, (800, 870), "gravity", 36, GRAV, "Bold", "mm", k=kin(T, 0.8))
    V.text(d, (CX, 1130), "same squash as", 44, TXT, "Bold", "mm", k=kin(T, 3.0))
    V.text(d, (CX, 1190), "accelerating upward", 44, AMBER, "Bold", "mm", k=kin(T, 3.0))
    V.caption_v(d, "Gravity squashes the spring, so it reads 1 g up.", t, 1290)

def s_tilt(d, t, dur):
    V.headline(d, ["Tilt it, and gravity", "shifts between axes"], t, YC, 250, 66)
    T = tl(t, dur)
    k = kin(T, 0.2)
    ang = math.radians(90) * (0.5 - 0.5 * math.cos(clamp((T - 0.8) / 6.0) * 2 * math.pi * 0.75))
    cx, cy = 400, 720
    phone(d, cx, cy, 200, 380, ang, k, arrow_up=False)
    ex = rot([(230, 0)], cx, cy, ang)[0]; ey = rot([(0, -230)], cx, cy, ang)[0]
    V.arrow(d, (cx, cy), ex, XC, 6, k); V.arrow(d, (cx, cy), ey, YC, 6, k)
    V.arrow(d, (820, 900), (820, 560), GRAV, 8, k)
    V.text(d, (820, 520), "1 g", 40, GRAV, "Bold", "mm", k=k)
    gx, gy = math.sin(ang), math.cos(ang)
    for i, (lab, v, col) in enumerate((("X", gx, XC), ("Y", gy, YC))):
        y = 1040 + i * 80
        V.text(d, (110, y), lab, 44, col, "Bold", "lm", k=k)
        d.rectangle([170, y - 24, 170 + 560, y + 24], outline=V.fade(LINE, k), width=2)
        d.rectangle([170, y - 24, 170 + 560 * v, y + 24], fill=V.fade(mix(BG, col, 0.8), k))
        V.text(d, (760, y), f"{9.8 * v:4.1f}", 38, TXT, "Bold", "lm", mono=True, k=k)
    V.caption_v(d, "That's how your screen knows when to rotate.", t, 1260)

def s_gyro(d, t, dur):
    V.headline(d, ["But turning flat?", "Enter the gyroscope"], t, GYRO, 250, 70)
    T = tl(t, dur)
    k = kin(T, 0.2)
    cx, cy = CX, 700
    ph = T * 7.0
    rate = kin(T, 2.0, 1.5)
    V.box(d, (cx - 330, cy - 230, cx + 330, cy + 230), PANEL, LINE, 14, 3, k)
    trail = [(cx + 200 * math.sin(ph - i * 0.05), cy - 130 * rate * math.cos(ph - i * 0.05)) for i in range(120)]
    d.line(trail, fill=V.fade(mix(BG, AMBER, 0.5), k), width=4)
    x, y = 200 * math.sin(ph), -130 * rate * math.cos(ph)
    mass(d, cx + x - 55, cy + y - 55, cx + x + 55, cy + y + 55, k, "")
    V.text(d, (CX, 990), "a vibrating mass", 44, TXT, "Bold", "mm", k=k)
    V.text(d, (CX, 1050), "turn it: Coriolis pushes sideways", 38, AMBER, "Bold", "mm", k=kin(T, 2.2))
    V.caption_v(d, "It measures how fast you turn.", t, 1200)

def s_cta(d, t, dur):
    T = tl(t, dur)
    k = kin(T, 0.3, 0.8)
    V.text(d, (CX, 600), "Accelerometer", 80, ACC, "Bold", "mm", k=k)
    V.text(d, (CX, 700), "vs", 64, TXT, "Bold", "mm", k=k)
    V.text(d, (CX, 800), "Gyroscope", 80, GYRO, "Bold", "mm", k=k)
    k2 = kin(T, 1.4, 0.8)
    V.box(d, (150, 920, 850, 1050), CYAN, CYAN, 65, 1, k2)
    if k2 > 0.5: V.text(d, (CX, 985), "Watch the full video", 52, BG, "Bold", "mm")
    V.arrow(d, (CX, 1220), (CX, 1100), CYAN, 8, kin(T, 2.2, 0.8))

SCENES = [("s1", s_hook, 5), ("s2", s_spring, 7), ("s3", s_tilt, 7), ("s4", s_gyro, 7), ("s5", s_cta, 4)]

NARRATION = {
 "s1": "Your phone is lying still on a desk, but its accelerometer says it's accelerating upward. And that's how it knows which way is up.",
 "s2": "Inside is a tiny silicon weight on springs. Gravity pulls it down and squashes the spring, exactly like accelerating upward would. So it reads one g, pointing up.",
 "s3": "Tilt the phone, and that reading shifts between the axes. That's how your screen knows when to rotate.",
 "s4": "But it can't see you turning flat. So there's a gyroscope too: a vibrating mass that feels the Coriolis effect, and measures how fast you turn.",
 "s5": "Accelerometer versus gyroscope: the full showdown is in the full video.",
}
OUTPUT = "ep28_short_phone_feels_gravity_narrated.mp4"

def render(name, fn, dur): V.render_to("short28", name, fn, dur)

if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(V.preview("short28", SCENES))
