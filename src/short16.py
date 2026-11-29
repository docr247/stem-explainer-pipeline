import math, os, subprocess, sys
from PIL import Image, ImageDraw
from render import (clamp, ease, prog, mix, fade, text, box, arrow, chip,
                    BG, PANEL, LINE, TXT, DIM, CYAN, AMBER, GREEN, RED)
from short import headline, caption, W, H, FPS
from ep16 import earth, sat, phone, ring, dot, dashed, dist, PURPLE, BLUE

def s_hook(d, t, dur):
    headline(d, ["GPS satellites", "don't know", "where you are"], t, TXT, 280, 76)
    k = prog(t, 0.4, 0.9)
    earth(d, W // 2, 1560, 520, k)
    sats = [(220, 800), (540, 740), (860, 820)]
    for i, (x, y) in enumerate(sats):
        for j in range(3):
            r = (t * 110 + j * 90 + i * 40) % 230
            ring(d, x, y, r, mix(BG, CYAN, 0.6 * (1 - r / 230)), k, 3)
    for (x, y) in sats: sat(d, x, y, 1.2, CYAN, k)
    phone(d, W // 2, 1050, 1.4, k)
    d.rectangle([0, 1230, W, H], fill=BG)
    caption(d, "They only broadcast. Your phone does the maths.", t, 1270)

def s_shout(d, t, dur):
    headline(d, ["They just shout", "the time"], t, CYAN, 270, 84)
    k = prog(t, 0.3, 0.7)
    sat(d, W // 2, 560, 2.4, CYAN, k)
    for j in range(3):
        r = (t * 120 + j * 100) % 300
        d.arc([W // 2 - r, 560 - r, W // 2 + r, 560 + r], 50, 130, fill=fade(mix(BG, CYAN, 0.7 * (1 - r / 300)), k), width=5)
    rows = [("I'm satellite 12", CYAN), ("here's my orbit", GREEN), ("sent at 10:31:06.000", AMBER)]
    for i, (s, c) in enumerate(rows):
        kk = prog(t, 0.9 + i * 0.5, 1.3 + i * 0.5)
        y = 800 + i * 120
        box(d, (130, y, 950, y + 95), PANEL, c, 16, 3, kk)
        text(d, (W // 2, y + 48), s, 44, c, "Bold", "mm", k=kk)
    text(d, (W // 2, 1170), "(example)", 28, DIM, "Medium", "mm", k=prog(t, 2.0, 2.4))
    caption(d, "Atomic clocks on board keep that time extremely precise.", t, 1270)

def s_delay(d, t, dur):
    headline(d, ["Delay =", "distance"], t, AMBER, 270, 84)
    k = prog(t, 0.3, 0.7)
    sat(d, W // 2, 520, 1.6, CYAN, k)
    phone(d, W // 2, 940, 1.5, k)
    d.line([W // 2, 560, W // 2, 840], fill=fade(mix(BG, CYAN, 0.4), k), width=3)
    u = clamp((t - 0.6) / 2.2)
    dot(d, W // 2, 560 + 280 * u, 13, CYAN, k)
    text(d, (W // 2 + 90, 700), f"{67.4 * u:4.1f} ms", 52, CYAN, "Bold", "lm", mono=True, k=k)
    kk = prog(t, 2.8, 3.3)
    text(d, (W // 2, 1060), "0.067 s × speed of light", 46, TXT, "Bold", "mm", mono=True, k=kk)
    text(d, (W // 2, 1140), "≈ 20,000 km", 60, AMBER, "Bold", "mm", mono=True, k=kk)
    caption(d, "Travel time times the speed of light gives the distance.", t, 1270)

def s_four(d, t, dur):
    headline(d, ["Four satellites,", "one answer"], t, GREEN, 270, 84)
    k = prog(t, 0.3, 0.7)
    P = (W // 2, 1020)
    sats = [((380, 860), CYAN), ((560, 800), PURPLE), ((700, 880), GREEN)]
    for i, (s, c) in enumerate(sats):
        kk = prog(t, 0.6 + i * 0.6, 1.2 + i * 0.6)
        ring(d, s[0], s[1], dist(s, P) * kk, c, 1.0 if kk > 0 else 0, 4)
        sat(d, s[0], s[1], 1.0, c, k)
    kj = prog(t, 2.6, 3.1)
    dot(d, P[0], P[1], 18, AMBER, kj)
    text(d, (P[0], P[1] + 60), "you", 44, AMBER, "Bold", "mm", k=kj)
    kq = prog(t, 3.2, 3.7)
    box(d, (110, 1110, 970, 1200), PANEL, AMBER, 16, 3, kq)
    text(d, (W // 2, 1155), "a 4th fixes your phone's clock", 40, AMBER, "Bold", "mm", k=kq)
    caption(d, "Three distances find you. A fourth fixes the phone's clock.", t, 1270)

def s_cta(d, t, dur):
    k = prog(t, 0.2, 0.8)
    text(d, (W // 2, 640), "How GPS really", 80, TXT, "Bold", "mm", k=k)
    text(d, (W // 2, 740), "finds you", 80, TXT, "Bold", "mm", k=k)
    k2 = prog(t, 0.9, 1.5)
    box(d, (190, 880, 890, 1010), CYAN, CYAN, 65, 1, k2)
    if k2 > 0.5: text(d, (W // 2, 945), "Watch the full video", 52, BG, "Bold", "mm")
    arrow(d, (W // 2, 1180), (W // 2, 1060), CYAN, 8, prog(t, 1.4, 2.0))

SCENES = [("s1", s_hook, 6), ("s2", s_shout, 7), ("s3", s_delay, 7), ("s4", s_four, 7), ("s5", s_cta, 5)]

NARRATION = {
 "s1": "G P S satellites have no idea where you are. They only broadcast. Your phone does all the maths.",
 "s2": "Each satellite just shouts: who it is, where it is, and exactly when it sent the signal, timed by atomic clocks.",
 "s3": "Your phone measures how long the signal took. Sixty seven thousandths of a second, times the speed of light, is about twenty thousand kilometres.",
 "s4": "Three distances pin down where you are. A fourth satellite corrects your phone's cheap clock. That's why you need four.",
 "s5": "The whole story, including Einstein's part, is in the full video.",
}
OUTPUT = "ep16_short_gps_doesnt_know_narrated.mp4"

def frame(fn, t, dur):
    im = Image.new("RGB", (W, H), BG)
    fn(ImageDraw.Draw(im), t, dur)
    a = min(clamp(t / 0.25), clamp((dur - t) / 0.25))
    return im if a >= 1 else Image.blend(Image.new("RGB", (W, H), (0, 0, 0)), im, a)

def render(name, fn, dur):
    out, tmp = f"short16/{name}.mp4", f"short16/{name}.tmp.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                          "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "18",
                          "-preset", "veryfast", "-pix_fmt", "yuv420p", tmp], stdin=subprocess.PIPE)
    for i in range(int(round(dur * FPS))):
        p.stdin.write(frame(fn, i / FPS, dur).tobytes())
    p.stdin.close()
    if p.wait() == 0: os.replace(tmp, out)

os.makedirs("short16", exist_ok=True)
if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    sheet = Image.new("RGB", (W * 5, H))
    for i, (_, fn, dur) in enumerate(SCENES): sheet.paste(frame(fn, dur * 0.85, dur), (i * W, 0))
    sheet.resize((W * 5 // 2, H // 2)).save("short16/sheet.jpg", quality=85)
