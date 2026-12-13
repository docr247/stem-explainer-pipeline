"""Tech 101, episode 43 Short: your video gets blurry instead of stopping, on purpose. Style: blueprint, vertical."""
import math, sys
import style
from style import clamp, prog, mix
from ep43 import (dot, kin, player, picture, tank, spinner, ladder_grid, LADDER, KEY, NET, BUF,
                  BG, PANEL, LINE, TXT, DIM, AMBER, CYAN, GREEN, RED, BLUE, PURPLE)

V = style.get("blueprint", vertical=True)
W, H, FPS = V.W, V.H, V.FPS
VOICE, SPEED, LANG = V.VOICE, V.SPEED, V.LANG
CX = 500

def tl(t, dur): return t * 8.0 / max(dur, 1e-6)
def tx(d, x, y, s, size, col, k=1.0, w="Bold"): V.text(d, (x, y), s, size, col, w, "mm", k=k)

def s_hook(d, t, dur):
    V.headline(d, ["Internet slowed down.", "Video kept playing."], t, V.TXT, 250, 68)
    T = tl(t, dur)
    q, blk, qc = ("1080p", 0, GREEN) if T < 3.0 else ("480p", 22, BLUE)
    player(d, 90, 470, 820, 520, kin(T, 0.1), T, blk, q, qc, 0.3 + 0.03 * T, 0.55)
    sp = "20 Mbit/s" if T < 2.2 else "3 Mbit/s"
    V.box(d, (260, 1040, 740, 1130), PANEL, NET, 18, 4, kin(T, 0.6))
    tx(d, CX, 1085, "internet: " + sp, 44, NET, kin(T, 0.6))
    V.caption_v(d, "It got blurrier on purpose.", t, 1200)

def s_chunks(d, t, dur):
    V.headline(d, ["It's not one file"], t, CYAN, 250, 74)
    T = tl(t, dur)
    for i in range(10):
        kk = kin(T, 0.4 + i * 0.25)
        x = 90 + (i % 5) * 168; y = 450 + (i // 5) * 170
        d.rounded_rectangle([x, y, x + 150, y + 140], 12, fill=V.fade(mix(BG, CYAN, 0.35), kk), outline=V.fade(CYAN, kk), width=4)
        d.rectangle([x + 5, y + 5, x + 17, y + 135], fill=V.fade(KEY, kk))
        tx(d, x + 80, y + 70, str(i + 1), 48, TXT, kk)
    tx(d, CX, 880, "chunks of a few seconds", 50, AMBER, kin(T, 3.0))
    tx(d, CX, 950, "fetched one by one", 44, TXT, kin(T, 3.6), "SemiBold")
    V.caption_v(d, "Each one is a separate download.", t, 1180)

def s_ladder(d, t, dur):
    V.headline(d, ["Every chunk,", "several qualities"], t, GREEN, 250, 70)
    T = tl(t, dur)
    path = [3, 3, 2, 1, 1]
    ladder_grid(d, 290, 450, 110, 90, 5, kin(T, 0.2), T, path=path, dim_others=kin(T, 2.0), gap=10)
    pts = [(290 + c * 120 + 55, 450 + (4 - path[c]) * 100 + 45) for c in range(5)]
    V.line(d, style.grow(pts, kin(T, 2.0, 3.0)), TXT, 6, kin(T, 2.0))
    tx(d, CX, 1010, "the player picks one per chunk", 44, TXT, kin(T, 4.4), "SemiBold")
    V.caption_v(d, "Slower line? Lower rung.", t, 1180)

def s_tank(d, t, dur):
    V.headline(d, ["The spinning wheel", "= empty tank"], t, AMBER, 250, 70)
    T = tl(t, dur)
    k = kin(T, 0.2)
    lv = max(0.0, 0.8 - 0.16 * max(0, T - 1.5))
    tank(d, 330, 450, 340, 520, lv, k)
    tx(d, CX, 1010, "buffer", 48, BUF, k)
    if lv <= 0.01: spinner(d, CX, 780, 60, T, 1.0)
    V.caption_v(d, "Not just slow internet: the buffer ran dry.", t, 1150)

def s_cta(d, t, dur):
    T = tl(t, dur)
    k = kin(T, 0.3, 0.8)
    V.text(d, (CX, 600), "How streaming", 72, AMBER, "Bold", "mm", k=k)
    V.text(d, (CX, 700), "really works", 72, TXT, "Bold", "mm", k=k)
    k2 = kin(T, 1.4, 0.8)
    V.box(d, (150, 860, 850, 990), CYAN, CYAN, 65, 1, k2)
    if k2 > 0.5: V.text(d, (CX, 925), "Watch the full video", 52, BG, "Bold", "mm")
    V.arrow(d, (CX, 1160), (CX, 1040), CYAN, 8, kin(T, 2.2, 0.8))

SCENES = [("s1", s_hook, 5), ("s2", s_chunks, 7), ("s3", s_ladder, 7), ("s4", s_tank, 7), ("s5", s_cta, 4)]

NARRATION = {
 "s1": "Your internet just slowed right down, but the video kept playing. It went a little blurry, and that was on purpose.",
 "s2": "Because you're not downloading one big file. The video is cut into chunks a few seconds long, and your player fetches them one at a time.",
 "s3": "Every chunk is made at several qualities. Each time, your player measures your connection and picks one. Slower line, lower rung.",
 "s4": "So the spinning wheel doesn't simply mean slow internet. It means the buffer, the video stored ahead, ran completely dry.",
 "s5": "How it all works is in the full video.",
}
OUTPUT = "ep43_short_blurry_on_purpose_narrated.mp4"

def render(name, fn, dur): V.render_to("short43", name, fn, dur)

if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(V.preview("short43", SCENES))
