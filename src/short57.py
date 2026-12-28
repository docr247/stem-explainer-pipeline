"""Tech 101, episode 57 Short: the padlock doesn't mean the site is safe. Style: paper, vertical."""
import math, sys
import numpy as np
import style
from style import clamp, prog, pop, mix
from ep5 import stamp, tick_mark, cross_mark
from ep15 import dashed, dot, poly
from ep57 import (padlock, laptop, server, eye, key_icon, browser_bar, cert_card, blob, kin, popk,
                  YOU, SITE, SECRET, SPY, CERTC, MYTH, DARK,
                  PAINT_Y, PAINT_R, PAINT_B, PAINT_O, PAINT_G, PAINT_BR)

V = style.get("paper", vertical=True)
W, H, FPS = V.W, V.H, V.FPS
VOICE, SPEED, LANG = V.VOICE, V.SPEED, V.LANG
CX = 500                                   # centre of the safe area (x 70..930)

def tl(t, dur): return t * 8.0 / max(dur, 1e-6)

def s_hook(d, t, dur):
    V.headline(d, ["The padlock", "doesn't mean", "the site is safe"], t, V.TXT, 250, 80)
    T = tl(t, dur)
    k = kin(T, 0.3)
    padlock(d, (CX, 720), 4.0 * (0.7 + 0.3 * popk(T, 0.3)), DARK, k, st=V)
    if T > 2.4:
        stamp(d, (CX, 1130), "SO WHAT DOES IT MEAN?", V.HILITE, 44, -4, kin(T, 2.4), popk(T, 2.4), st=V)
    V.caption_v(d, "Here's what it really proves.", t, 1300)

def s_lookalike(d, t, dur):
    V.headline(d, ["Scam sites", "get padlocks too"], t, V.TXT, 270, 80)
    T = tl(t, dur)
    k = kin(T, 0.3)
    V.text(d, (90, 470), "real", 32, V.GOOD, "Bold", "lm", k=k)
    browser_bar(d, 80, 500, 920, "mybank.example", k, size=40, st=V)
    kb = kin(T, 1.4)
    V.text(d, (90, 680), "look-alike (invented)", 32, MYTH, "Bold", "lm", k=kb)
    browser_bar(d, 80, 710, 920, "mybank-login.example", kb, size=40, st=V)
    tick_mark(d, (170, 900), 60, V.GOOD, kin(T, 2.6), st=V)
    V.text(d, (230, 900), "encrypted", 40, V.TXT, "Bold", "lm", k=kin(T, 2.6))
    tick_mark(d, (170, 990), 60, V.GOOD, kin(T, 3.2), st=V)
    V.text(d, (230, 990), "name proven", 40, V.TXT, "Bold", "lm", k=kin(T, 3.2))
    cross_mark(d, (170, 1080), 50, MYTH, kin(T, 3.8), st=V)
    V.text(d, (230, 1080), "site is honest", 40, V.TXT, "Bold", "lm", k=kin(T, 3.8))
    V.caption_v(d, "It proves the name. You check it's the right one.", t, 1210)

def s_paint(d, t, dur):
    V.headline(d, ["A secret made", "in public"], t, V.TXT, 270, 80)
    T = tl(t, dur)
    k = kin(T, 0.3)
    V.box(d, (80, 420, 920, 1120), V.PANEL, None, 26, 0, k)
    V.text(d, (260, 470), "YOU", 34, YOU, "Bold", "mm", k=k)
    V.text(d, (740, 470), "WEBSITE", 34, SITE, "Bold", "mm", k=k)
    blob(d, (CX, 560), 40, PAINT_Y, kin(T, 0.5), st=V, label="public yellow", lsize=28)
    blob(d, (200, 680), 34, PAINT_Y, kin(T, 1.0), st=V)
    blob(d, (310, 680), 34, PAINT_R, kin(T, 1.0), st=V, label="secret", lsize=24, lcol=PAINT_R)
    blob(d, (690, 680), 34, PAINT_Y, kin(T, 1.0), st=V)
    blob(d, (800, 680), 34, PAINT_B, kin(T, 1.0), st=V, label="secret", lsize=24, lcol=PAINT_B)
    blob(d, (260, 840), 42, PAINT_O, kin(T, 2.0), st=V)
    blob(d, (740, 840), 42, PAINT_G, kin(T, 2.0), st=V)
    V.arrow(d, (330, 820), (660, 820), PAINT_O, 6, kin(T, 2.6))
    V.arrow(d, (660, 870), (330, 870), PAINT_G, 6, kin(T, 2.6))
    blob(d, (260, 1010), 48, PAINT_BR, kin(T, 3.6), st=V)
    blob(d, (740, 1010), 48, PAINT_BR, kin(T, 3.6), st=V)
    if T > 4.2:
        stamp(d, (CX, 1010), "SAME!", SECRET, 40, -4, kin(T, 4.2), popk(T, 4.2), st=V)
    V.caption_v(d, "Both get the same brown. It's never sent.", t, 1210)

def s_cert(d, t, dur):
    V.headline(d, ["And a signed", "ID card"], t, V.TXT, 270, 80)
    T = tl(t, dur)
    k = kin(T, 0.3)
    cert_card(d, (110, 430, 890, 900), k, [("name", "example.com"), ("key", "public key"), ("until", "expiry date")],
              size=34, st=V, seal_k=kin(T, 1.6))
    eye(d, (220, 1030), 0.9, kin(T, 2.6), st=V)
    V.text(d, (300, 1030), "an impostor can't sign", 38, MYTH, "Bold", "lm", k=kin(T, 2.6))
    V.caption_v(d, "It proves the server really owns that name.", t, 1210)

def s_cta(d, t, dur):
    T = tl(t, dur)
    V.headline(d, ["How HTTPS", "really works"], t, V.TXT, 330, 80)
    p = popk(T, 1.2)
    if p > 0.02:
        V.box(d, (CX - 330 * p, 900 - 70 * p, CX + 330 * p, 900 + 70 * p), V.HILITE, None, 70, 0, min(1, p * 1.5))
        V.text(d, (CX, 900), "Watch the full video", 54, V.ON_ACCENT, "Bold", "mm", k=kin(T, 1.6, 0.3))
    V.arrow(d, (CX, 1160), (CX, 1000), V.HILITE, 10, kin(T, 2.0))
    V.text(d, (CX, 1240), "three padlock myths, busted", 40, V.DIM, "Bold", "mm", k=kin(T, 2.4))

SCENES = [("s1", s_hook, 5), ("s2", s_lookalike, 8), ("s3", s_paint, 8), ("s4", s_cert, 8), ("s5", s_cta, 4)]

NARRATION = {
 "s1": "That padlock in your browser doesn't mean the website is safe. Here's what it really proves.",
 "s2": "Scam sites can get a padlock too. It means your connection is encrypted, and the server proved its name. It doesn't mean the people behind it are honest. So check the name.",
 "s3": "The clever part: your browser and the site agree a secret key in public. Like mixing paint, each adds a secret colour, and both end up with the same mix, without ever sending it.",
 "s4": "And a signed certificate proves the server really owns that name. An impostor can copy it, but can't sign with the private key.",
 "s5": "Three padlock myths, busted, in the full video.",
}
OUTPUT = "ep57_short_padlock_not_safe_narrated.mp4"

def render(name, fn, dur): V.render_to("short57", name, fn, dur)

if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(V.preview("short57", SCENES))
