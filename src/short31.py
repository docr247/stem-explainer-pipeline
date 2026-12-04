"""Tech 101, episode 31 Short: your electric car charges when you brake (EV motor + regen). Style: blueprint, vertical."""
import math, sys
import style
from style import clamp, prog, mix, ease
from ep31 import (dot, ring, polar, flow, car, battery, stator, field_angle, rotor_pm, vec, sine_plot, kin,
                  DRIVE, REGEN, FIELD, PA, PB, PC, STEEL, BG, PANEL, LINE, TXT, DIM, AMBER, CYAN, RED)

V = style.get("blueprint", vertical=True)
W, H, FPS = V.W, V.H, V.FPS
VOICE, SPEED, LANG = V.VOICE, V.SPEED, V.LANG
CX = 500                                   # centre of the safe area (x 70..930)

def tl(t, dur): return t * 8.0 / max(dur, 1e-6)

def s_hook(d, t, dur):
    V.headline(d, ["Lift your foot,", "and your car", "charges itself."], t, V.TXT, 250, 70)
    T = tl(t, dur)
    k = kin(T, 0.6)
    car(d, CX, 860, 1.25, k, wheel_ang=T * 2.0)
    d.line([80, 862, 920, 862], fill=V.fade(LINE, k), width=4)
    kb = kin(T, 1.6)
    battery(d, 300, 960, 700, 1050, kb, 0.55 + 0.1 * kin(T, 2.0, 5.0), REGEN, False)
    flow(d, [(CX, 900), (CX, 955)], REGEN, T * 0.6, kb, 3, 8, 5)
    V.text(d, (CX, 1110), "wheels → motor → battery", 44, REGEN, "Bold", "mm", k=kin(T, 2.4))
    V.caption_v(d, "Same motor. Both directions.", t, 1260)

def s_inverter(d, t, dur):
    V.headline(d, ["Six switches turn DC", "into three waves"], t, DRIVE, 250, 64)
    T = tl(t, dur)
    k = kin(T, 0.2)
    battery(d, 120, 470, 400, 560, k, 0.7)
    V.text(d, (260, 430), "DC", 44, DRIVE, "Bold", "mm", k=k)
    V.arrow(d, (410, 515), (560, 515), DRIVE, 6, k)
    V.box(d, (570, 440, 900, 590), PANEL, AMBER, 14, 4, k)
    V.text(d, (735, 515), "inverter", 40, TXT, "Bold", "mm", k=k)
    for i, col in enumerate((PA, PB, PC)):
        kk = kin(T, 1.2 + i * 0.5)
        sine_plot(d, 120, 700 + i * 130, 780, 100, lambda s, i=i: math.sin(2 * math.pi * (2 * s + T * 0.3) - i * 2 * math.pi / 3), 0, 1, col, kk, 6)
        V.text(d, (90, 750 + i * 130), "ABC"[i], 40, col, "Bold", "mm", k=kk)
    V.caption_v(d, "Switching thousands of times a second.", t, 1180)

def s_spin(d, t, dur):
    V.headline(d, ["The field spins.", "The magnets follow."], t, FIELD, 250, 66)
    T = tl(t, dur)
    k = kin(T, 0.2)
    theta = T * 1.1 + 0.3
    fa, cur = field_angle(theta)
    stator(d, CX, 740, 300, k, cur, show_labels=True)
    rotor_pm(d, CX, 740, 165, fa - math.radians(70), k)
    vec(d, CX, 740, 180, fa, FIELD, k, 10)
    V.text(d, (CX, 1130), "full torque from standstill", 46, DRIVE, "Bold", "mm", k=kin(T, 3.0))
    V.caption_v(d, "Faster waves, faster motor. Reverse? Swap two wires.", t, 1220)

def s_regen(d, t, dur):
    V.headline(d, ["Lift off: the motor", "becomes a generator"], t, REGEN, 250, 64)
    T = tl(t, dur)
    k = kin(T, 0.2)
    ang = T * 1.2
    stator(d, CX, 640, 230, k, (0.15, 0.15, 0.15), show_labels=False)
    rotor_pm(d, CX, 640, 128, ang, k)
    kf = kin(T, 1.6)
    flow(d, [(CX, 890), (CX, 990)], REGEN, T * 0.6, kf, 3, 9, 6)
    battery(d, 300, 1000, 700, 1090, kf, 0.6 + 0.1 * kin(T, 2.0, 5.0), REGEN, False)
    V.caption_v(d, "Its magnetic drag slows the car and charges the battery.", t, 1150)

def s_cta(d, t, dur):
    T = tl(t, dur)
    k = kin(T, 0.3, 0.8)
    V.text(d, (CX, 600), "How EV motors", 76, DRIVE, "Bold", "mm", k=k)
    V.text(d, (CX, 700), "really work", 76, TXT, "Bold", "mm", k=k)
    k2 = kin(T, 1.4, 0.8)
    V.box(d, (150, 860, 850, 990), CYAN, CYAN, 65, 1, k2)
    if k2 > 0.5: V.text(d, (CX, 925), "Watch the full video", 52, BG, "Bold", "mm")
    V.arrow(d, (CX, 1160), (CX, 1040), CYAN, 8, kin(T, 2.2, 0.8))

SCENES = [("s1", s_hook, 5), ("s2", s_inverter, 7), ("s3", s_spin, 7), ("s4", s_regen, 7), ("s5", s_cta, 4)]

NARRATION = {
 "s1": "Lift your foot off the pedal of an electric car, and it starts charging its own battery. Here's how one motor does both jobs.",
 "s2": "The battery gives direct current. An inverter, six switches flicking thousands of times a second, turns it into three alternating currents.",
 "s3": "Those currents make a magnetic field that spins, and the rotor's magnets follow it, with full torque from a standstill. To reverse, just swap two of the waves.",
 "s4": "Now lift off. The wheels spin the motor, so it becomes a generator. The inverter sends that current back into the battery, and the magnetic drag slows the car.",
 "s5": "Pedal to wheels and back again: it's all in the full video.",
}
OUTPUT = "ep31_short_ev_charges_when_you_brake_narrated.mp4"

def render(name, fn, dur): V.render_to("short31", name, fn, dur)

if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(V.preview("short31", SCENES))
