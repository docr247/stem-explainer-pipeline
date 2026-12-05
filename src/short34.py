"""Tech 101, episode 34 Short: radiation vs light, the two ways a smoke alarm senses smoke. Style: blueprint, vertical."""
import math, sys
import style
from style import clamp, prog, mix, ease
from ep34 import (dot, ring, kin, alarm, plates, source, alpha_tracks, ion_cloud, photo_chamber, led_pd, bar, flame, bin_, sofa,
                  smoke_plume, ION, PHOTO, ALPHA, POS, NEG, SMOKE, ALERT, BG, PANEL, LINE, TXT, DIM, AMBER, CYAN)

V = style.get("blueprint", vertical=True)
W, H, FPS = V.W, V.H, V.FPS
VOICE, SPEED, LANG = V.VOICE, V.SPEED, V.LANG
CX = 500                                   # centre of the safe area (x 70..930)

def tl(t, dur): return t * 8.0 / max(dur, 1e-6)

def s_hook(d, t, dur):
    V.headline(d, ["Some smoke alarms", "use radiation.", "Others use light."], t, V.TXT, 250, 66)
    T = tl(t, dur)
    k = kin(T, 0.6)
    d.line([90, 620, 910, 620], fill=V.fade(LINE, k), width=5)
    alarm(d, 290, 620, 120, k, ION, T=T)
    alarm(d, 710, 620, 120, k, PHOTO, T=T)
    V.text(d, (290, 750), "ionisation", 42, ION, "Bold", "mm", k=kin(T, 1.4))
    V.text(d, (710, 750), "photoelectric", 42, PHOTO, "Bold", "mm", k=kin(T, 1.8))
    smoke_plume(d, CX, 1120, T, kin(T, 2.0), 26, 300, 160, (10, 22), 3, vy=0.8)
    V.caption_v(d, "Same job. Opposite physics.", t, 1260)

def s_ion(d, t, dur):
    V.headline(d, ["Radiation makes", "a tiny current"], t, ION, 250, 66)
    T = tl(t, dur)
    k = kin(T, 0.2)
    x0, y0, x1, y1 = 180, 460, 820, 960
    sm = kin(T, 3.6, 2.5)
    plates(d, x0, y0, x1, y1, k)
    source(d, CX, y1 - 44, k)
    alpha_tracks(d, CX, y1 - 44, T, k, 7, 170)
    ion_cloud(d, x0 + 20, y0 + 40, x1 - 20, y1 - 50, T, k, 44, 3, sm)
    for j in range(10):
        kk = k * clamp(sm * 10 - j)
        x, y = x0 + 80 + (j * 137) % 480, y0 + 90 + (j * 89) % 300
        dot(d, x + 10 * math.sin(T + j), y, 20, SMOKE, kk)
    V.text(d, (CX, 1030), "smoke steals the charges", 44, SMOKE, "Bold", "mm", k=kin(T, 3.8))
    V.caption_v(d, "Smoke in: the current drops. Alarm!", t, 1130)

def s_photo(d, t, dur):
    V.headline(d, ["Light that misses", "the sensor"], t, PHOTO, 250, 66)
    T = tl(t, dur)
    k = kin(T, 0.2)
    sm = kin(T, 3.0, 3.0)
    photo_chamber(d, CX, 720, 260, k)
    led_pd(d, CX, 720, 260, k, beam=1.0, T=T, smoke=sm, pd_level=sm)
    V.text(d, (CX, 1080), "smoke scatters light in", 44, PHOTO, "Bold", "mm", k=kin(T, 3.4))
    V.caption_v(d, "Clean air: dark. Smoke: light hits the sensor.", t, 1160)

def s_race(d, t, dur):
    V.headline(d, ["Each wins a", "different fire"], t, AMBER, 250, 70)
    T = tl(t, dur)
    k = kin(T, 0.2)
    bin_(d, 270, 840, k)
    flame(d, 270, 698, 0.5, T, k)
    V.text(d, (270, 900), "flaming", 40, TXT, "Bold", "mm", k=k)
    V.text(d, (270, 950), "ionisation", 40, ION, "Bold", "mm", k=kin(T, 1.6))
    V.text(d, (270, 995), "often a bit sooner", 32, DIM, "Bold", "mm", k=kin(T, 1.6))
    kk = kin(T, 0.6)
    d.ellipse([650, 780, 810, 840], fill=V.fade((120, 40, 20), kk))
    smoke_plume(d, 730, 780, T, kk, 18, 180, 70, (10, 20), 6, vy=0.6)
    V.text(d, (730, 900), "smouldering", 40, TXT, "Bold", "mm", k=k)
    V.text(d, (730, 950), "photoelectric", 40, PHOTO, "Bold", "mm", k=kin(T, 2.6))
    V.text(d, (730, 995), "often much sooner", 32, DIM, "Bold", "mm", k=kin(T, 2.6))
    V.text(d, (CX, 1090), "test it · never disable it", 42, V.GOOD, "Bold", "mm", k=kin(T, 4.0))
    V.caption_v(d, "Many fire services suggest photoelectric, or both.", t, 1180)

def s_cta(d, t, dur):
    T = tl(t, dur)
    k = kin(T, 0.3, 0.8)
    V.text(d, (CX, 600), "How smoke alarms", 72, PHOTO, "Bold", "mm", k=k)
    V.text(d, (CX, 700), "really work", 72, TXT, "Bold", "mm", k=k)
    k2 = kin(T, 1.4, 0.8)
    V.box(d, (150, 860, 850, 990), CYAN, CYAN, 65, 1, k2)
    if k2 > 0.5: V.text(d, (CX, 925), "Watch the full video", 52, BG, "Bold", "mm")
    V.arrow(d, (CX, 1160), (CX, 1040), CYAN, 8, kin(T, 2.2, 0.8))

SCENES = [("s1", s_hook, 5), ("s2", s_ion, 7), ("s3", s_photo, 7), ("s4", s_race, 7), ("s5", s_cta, 4)]

NARRATION = {
 "s1": "Some smoke alarms use a tiny radioactive source. Others use light. Here's how each one spots smoke.",
 "s2": "In an ionisation alarm, alpha particles turn air into charged pairs, so a tiny current flows between two plates. Smoke soaks up those charges, the current drops, and the alarm sounds.",
 "s3": "A photoelectric alarm shines an LED past a light sensor, in a dark chamber. Smoke scatters the light onto the sensor.",
 "s4": "Ionisation is often a bit quicker on flaming fires. Photoelectric is often much quicker on smouldering ones. So many fire services suggest photoelectric, or both.",
 "s5": "The whole head to head is in the full video.",
}
OUTPUT = "ep34_short_radiation_vs_light_narrated.mp4"

def render(name, fn, dur): V.render_to("short34", name, fn, dur)

if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(V.preview("short34", SCENES))
