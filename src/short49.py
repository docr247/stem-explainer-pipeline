"""Tech 101, episode 49 Short: your phone has no picture of your finger. Style: blueprint, vertical."""
import math, sys
import style
from style import clamp, prog, mix
import fingerprint as fp
from ep49 import (dot, ring, kin, lock, check, cross, finger_xsec, valleyness, minutiae_px, ending_diagram, split_diagram,
                  BG, PANEL, LINE, TXT, DIM, AMBER, CYAN, GREEN, RED, RIDGE, MINU, CHARGE, SECURE, PLATE, BLUE)

V = style.get("blueprint", vertical=True)
W, H, FPS = V.W, V.H, V.FPS
VOICE, SPEED, LANG = V.VOICE, V.SPEED, V.LANG
CX = 500

def tl(t, dur): return t * 8.0 / max(dur, 1e-6)
def tx(d, x, y, s, size, col, k=1.0, w="Bold"): V.text(d, (x, y), s, size, col, w, "mm", k=k)

def s_hook(d, t, dur):
    V.headline(d, ["Your phone has", "no picture of", "your finger"], t, V.TXT, 250, 70)
    T = tl(t, dur)
    k = kin(T, 0.2)
    w = 380
    x0, y0 = CX - w / 2, 520
    fp.paste(d, fp.image("whorl", w, RIDGE), x0, y0, k * (1 - 0.7 * kin(T, 3.0, 1.5)))
    for i, (x, y, a, s) in enumerate(minutiae_px(w)):
        dot(d, x0 + x, y0 + y, 11, MINU, kin(T, 3.0 + i * 0.1, 0.3))
    V.caption_v(d, "So what does it keep?", t, 1250)

def s_ridges(d, t, dur):
    V.headline(d, ["It feels ridges", "and valleys"], t, RIDGE, 250, 72)
    T = tl(t, dur)
    k = kin(T, 0.2)
    xa, xb, base, per, phs = 90, 910, 780, 160, 0.4
    finger_xsec(d, xa, xb, 480, base, 70, per, k, phs)
    d.rectangle([xa, base + 2, xb, base + 20], fill=V.fade(mix(BG, LINE, 0.8), k))
    pw = per / 3
    ch = kin(T, 2.0, 1.2)
    for i in range(int((xb - xa) / pw)):
        px = xa + (i + 0.5) * pw
        c = 22 / (70 * valleyness(px, xa, per, phs) + 22)
        d.rectangle([px - pw * 0.36, base + 30, px + pw * 0.36, base + 58], fill=V.fade(mix(PLATE, CHARGE, ch * clamp((c - 0.2) / 0.8)), k))
    tx(d, CX, 940, "tiny metal plates sense charge", 42, CHARGE, kin(T, 2.6), "SemiBold")
    tx(d, CX, 1005, "ridge close = more capacitance", 36, DIM, kin(T, 3.4), "Medium")
    V.caption_v(d, "Charge, not light, in many phones.", t, 1200)

def s_points(d, t, dur):
    V.headline(d, ["Then it finds", "tiny details"], t, MINU, 250, 72)
    T = tl(t, dur)
    k = kin(T, 0.2)
    V.box(d, (110, 450, 890, 740), PANEL, RIDGE, 18, 4, k)
    ending_diagram(d, 500, 595, k, RIDGE, 1.3)
    ring(d, 513, 595, 42, MINU, kin(T, 1.0), 6)
    tx(d, 500, 790, "where a ridge ends", 40, MINU, k, "SemiBold")
    k2 = kin(T, 2.6)
    V.box(d, (110, 850, 890, 1100), PANEL, RIDGE, 18, 4, k2)
    split_diagram(d, 500, 975, k2, RIDGE, 1.2)
    ring(d, 486, 975, 42, MINU, kin(T, 3.2), 6)
    tx(d, 500, 1150, "where a ridge splits", 40, MINU, k2, "SemiBold")
    V.caption_v(d, "Each point, and which way it runs.", t, 1260)

def s_locked(d, t, dur):
    V.headline(d, ["Only the points", "are kept, locked"], t, SECURE, 250, 72)
    T = tl(t, dur)
    k = kin(T, 0.2)
    V.box(d, (180, 470, 820, 1000), mix(BG, SECURE, 0.12), SECURE, 24, 6, k)
    lock(d, 720, 560, 40, SECURE, k)
    for (x, y, a, s) in minutiae_px(300):
        X, Y = 350 + x, 520 + y * 0.95
        dot(d, X, Y, 9, MINU, kin(T, 0.8))
        d.line([X, Y, X + 26 * math.cos(a), Y + 26 * math.sin(a)], fill=V.fade(MINU, kin(T, 1.2)), width=4)
    tx(d, CX, 1060, "encrypted template", 44, TXT, kin(T, 1.6), "SemiBold")
    tx(d, CX, 1125, "apps only get: yes or no", 40, GREEN, kin(T, 3.0), "SemiBold")
    V.caption_v(d, "No picture of your finger.", t, 1230)

def s_cta(d, t, dur):
    T = tl(t, dur)
    k = kin(T, 0.3, 0.8)
    V.text(d, (CX, 600), "How fingerprint", 72, AMBER, "Bold", "mm", k=k)
    V.text(d, (CX, 700), "sensors work", 72, TXT, "Bold", "mm", k=k)
    k2 = kin(T, 1.4, 0.8)
    V.box(d, (150, 860, 850, 990), CYAN, CYAN, 65, 1, k2)
    if k2 > 0.5: V.text(d, (CX, 925), "Watch the full video", 52, BG, "Bold", "mm")
    V.arrow(d, (CX, 1160), (CX, 1040), CYAN, 8, kin(T, 2.2, 0.8))

SCENES = [("s1", s_hook, 5), ("s2", s_ridges, 7), ("s3", s_points, 7), ("s4", s_locked, 7), ("s5", s_cta, 4)]

NARRATION = {
 "s1": "Your phone doesn't keep a picture of your fingerprint. So what does it keep?",
 "s2": "First, the sensor feels your ridges and valleys. In many phones, it uses electric charge, not light. Ridges sit closer to tiny metal plates than valleys do.",
 "s3": "Then software finds the tiny details: where ridges end, and where they split. It records each point, and which way it runs.",
 "s4": "That list of points is your template. It's encrypted and locked away. Apps only ever get a yes, or a no.",
 "s5": "All three kinds of sensor are in the full video.",
}
OUTPUT = "ep49_short_no_picture_of_your_finger_narrated.mp4"

def render(name, fn, dur): V.render_to("short49", name, fn, dur)

if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(V.preview("short49", SCENES))
