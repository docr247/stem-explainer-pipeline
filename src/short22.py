"""Tech 101, episode 22 Short: your phone camera is colour-blind. Style: blueprint, vertical."""
import math, sys
import style
from style import clamp, prog, mix
from ep22 import (dot, ring, lerp, wavy, photon, electron, cell, bayer, draw_photo, scene_rgb, luma, kin,
                  LIGHT, ELEC, RC, GC, BC, BG, PANEL, LINE, TXT, DIM, AMBER, GREEN, CYAN)

V = style.get("blueprint", vertical=True)
W, H, FPS = V.W, V.H, V.FPS
VOICE, SPEED, LANG = V.VOICE, V.SPEED, V.LANG
CX = 500                                   # centre of the safe area (x 70..930)

def tl(t, dur): return t * 8.0 / max(dur, 1e-6)

def s_hook(d, t, dur):
    V.headline(d, ["Your phone camera", "can't see colour"], t, V.TXT, 260, 76)
    T = tl(t, dur)
    nx, ny, cs = 6, 6, 120
    x0, y0 = CX - nx * cs / 2, 480
    for j in range(ny):
        for i in range(nx):
            kk = kin(T, 0.4 + (i + j) * 0.08, 0.4)
            g = luma(scene_rgb((i + 0.5) / nx, (j + 0.5) / ny))
            d.rectangle([x0 + i * cs, y0 + j * cs, x0 + (i + 1) * cs - 6, y0 + (j + 1) * cs - 6], fill=V.fade((g, g, g), kk))
    V.text(d, (CX, 1240), "every pixel: just an amount of light", 34, DIM, "Bold", "mm", k=kin(T, 2.4))
    V.caption_v(d, "So where do the colours come from?", t, 1330)

def s_count(d, t, dur):
    V.headline(d, ["Pixels count", "electrons"], t, ELEC, 260, 80)
    T = tl(t, dur)
    k = kin(T, 0.3)
    V.box(d, (170, 760, 830, 1160), PANEL, ELEC, 18, 4, k)
    V.text(d, (CX, 800), "one pixel", 34, ELEC, "Bold", "mm", k=k)
    n = 0
    for i in range(14):
        t0 = 0.6 + i * 0.35
        if T < t0: continue
        x = 240 + (i * 151) % 520
        u = clamp((T - t0) / 0.5)
        if u < 1:
            photon(d, x, 440 + (900 - 440) * u, 1.0, LIGHT, 12)
        else:
            n += 1
            electron(d, 230 + ((n - 1) % 7) * 90, 1100 - ((n - 1) // 7) * 60, 1.0, 16)
    V.text(d, (CX, 950), f"electrons: {n}", 54, ELEC, "Bold", "mm", mono=True, k=kin(T, 0.8))
    V.caption_v(d, "Light frees electrons. More light, more electrons. No colour.", t, 1250)

def s_mosaic(d, t, dur):
    V.headline(d, ["A mosaic of", "colour filters"], t, GC, 260, 80)
    T = tl(t, dur)
    x0, y0, cs = 140, 470, 120
    for r in range(6):
        for c in range(6):
            cell(d, x0 + c * cs, y0 + r * cs, cs, cs, bayer(r, c), kin(T, 0.4 + (r + c) * 0.08, 0.3), 40)
    kh = kin(T, 3.0)
    if kh > 0: d.rectangle([x0 - 3, y0 - 3, x0 + 2 * cs + 3, y0 + 2 * cs + 3], outline=V.fade(AMBER, kh), width=8)
    V.text(d, (CX, 1240), "1 red · 2 green · 1 blue", 46, AMBER, "Bold", "mm", k=kh)
    V.caption_v(d, "Each pixel sees only red, green or blue.", t, 1320)

def s_fill(d, t, dur):
    V.headline(d, ["Then software", "fills in the gaps"], t, AMBER, 260, 78)
    T = tl(t, dur)
    k = kin(T, 0.3)
    x0, y0, cs = 200, 450, 75
    for r in range(4):
        for c in range(8):
            cell(d, x0 + (c % 8) * cs, y0 + r * cs, cs, cs, bayer(r, c), k * (1 - kin(T, 2.4)), 0, 0.75)
    kp = kin(T, 2.4)
    if kp > 0: draw_photo(d, x0, y0, 8 * cs, 4 * cs, 32, 16, kp)
    V.text(d, (CX, 1010), "missing colours estimated", 44, TXT, "Bold", "mm", k=kin(T, 1.2))
    V.text(d, (CX, 1070), "from the neighbours", 44, TXT, "Bold", "mm", k=kin(T, 1.2))
    V.text(d, (CX, 1170), "+ noise cleaned up", 44, GREEN, "Bold", "mm", k=kin(T, 4.0))
    V.caption_v(d, "That's how colour-blind pixels make a colour photo.", t, 1290)

def s_cta(d, t, dur):
    T = tl(t, dur)
    k = kin(T, 0.3, 0.8)
    V.text(d, (CX, 600), "How your phone", 80, TXT, "Bold", "mm", k=k)
    V.text(d, (CX, 700), "camera makes", 80, TXT, "Bold", "mm", k=k)
    V.text(d, (CX, 800), "a photo", 80, AMBER, "Bold", "mm", k=k)
    k2 = kin(T, 1.4, 0.8)
    V.box(d, (150, 920, 850, 1050), CYAN, CYAN, 65, 1, k2)
    if k2 > 0.5: V.text(d, (CX, 985), "Watch the full video", 52, BG, "Bold", "mm")
    V.arrow(d, (CX, 1220), (CX, 1100), CYAN, 8, kin(T, 2.2, 0.8))

SCENES = [("s1", s_hook, 5), ("s2", s_count, 7), ("s3", s_mosaic, 7), ("s4", s_fill, 7), ("s5", s_cta, 4)]

NARRATION = {
 "s1": "Your phone's camera sensor has millions of pixels, and not one of them can see colour. So where do the colours come from?",
 "s2": "Each pixel only counts light. Photons knock electrons loose, and the pixel collects them. More light, more electrons. But red light and blue light look exactly the same.",
 "s3": "So every pixel gets a tiny colour filter: red, green or blue, in a repeating pattern with two greens for every red and blue.",
 "s4": "Each pixel measures one colour, and software estimates the other two from its neighbours. Clean up the noise, and you've got a photo.",
 "s5": "Every step, from light to photo, is in the full video.",
}
OUTPUT = "ep22_short_camera_cant_see_colour_narrated.mp4"

def render(name, fn, dur): V.render_to("short22", name, fn, dur)

if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(V.preview("short22", SCENES))
