"""Tech 101, episode 21 Short: every word a chatbot writes is a guess. Style: paper, vertical."""
import math, sys
import numpy as np
import style
from style import clamp, prog, pop, grow, mix, ease
from ep5 import stamp
from ep15 import dashed, dot
from ep21 import (TOK, PROB, NUM, ATT, OK, NO, SOFT, kin, drop, popk, token, tok_w, bubble, wrap_px, bars, vec, dial)

V = style.get("paper", vertical=True)
W, H, FPS = V.W, V.H, V.FPS
VOICE, SPEED, LANG = V.VOICE, V.SPEED, V.LANG
CX = 500                                   # centre of the safe area (x 70..930)

def tl(t, dur): return t * 8.0 / max(dur, 1e-6)

ANS = "Sunlight bounces off tiny molecules in the air, and blue light scatters more than red.".split()

def s_hook(d, t, dur):
    V.headline(d, ["Every word is", "a guess"], t, V.TXT, 280, 88)
    T = tl(t, dur)
    k = kin(T, 0.3)
    q = "Why is the sky blue?"
    qw = d.textlength(q, font=V.font(44, "Bold"))
    bubble(d, (900 - qw - 60, 470, 900, 570), TOK, k, side="right", st=V)
    V.text(d, (900 - 30 - qw / 2, 520), q, 44, V.ON_ACCENT, "Bold", "mm", k=k)
    n = int(len(ANS) * prog(T, 1.0, 6.0))
    if n:
        full = wrap_px(d, ANS, 46, 700, "SemiBold", V)
        lines = wrap_px(d, ANS[:n], 46, 700, "SemiBold", V)
        bubble(d, (100, 640, 900, 680 + len(full) * 64), mix(V.PANEL, SOFT, 0.9), 1, side="left", st=V)
        for i, ln in enumerate(lines):
            V.text(d, (140, 670 + i * 64), ln, 46, V.TXT, "SemiBold", "la")
    if T > 6.2:
        stamp(d, (CX, 1160), "one piece at a time", PROB, 50, -5, kin(T, 6.2), popk(T, 6.2), st=V)
    V.caption_v(d, "A chatbot writes one piece at a time.", t, 1330)

EX = [("mat", 0.41, PROB), ("floor", 0.18, NUM), ("sofa", 0.12, NUM), ("bed", 0.09, NUM), ("roof", 0.06, NUM)]

def s_probs(d, t, dur):
    V.headline(d, ["It scores", "every option"], t, PROB, 280, 88)
    T = tl(t, dur)
    x = 90
    for i, wd in enumerate(["The", "cat", "sat", "on", "the"]):
        x = token(d, x, 520, wd, TOK, kin(T, 0.3 + i * 0.15), 44, st=V) + 12
    V.box(d, (x, 520 - 38, x + 110, 520 + 38), mix(V.PANEL, PROB, 0.25), None, 14, 0, kin(T, 1.0), shadow=False)
    V.text(d, (x + 55, 520), "?", 50, PROB, "Bold", "mm", k=kin(T, 1.0))
    bars(d, 90, 680, EX, T, 1.4, w=520, rowh=96, size=44, lab_w=170, st=V)
    V.text(d, (CX, 1190), "example numbers", 34, V.DIM, "SemiBold", "mm", k=kin(T, 2.0))
    V.caption_v(d, "Pick one, add it, repeat.", t, 1330)

def s_attn(d, t, dur):
    V.headline(d, ["Words become", "numbers"], t, NUM, 280, 88)
    T = tl(t, dur)
    token(d, 90, 500, "cat", TOK, kin(T, 0.3), 46, st=V)
    V.arrow(d, (250, 500), (310, 500), V.LINE, 6, kin(T, 0.6))
    n = int(8 * prog(T, 0.8, 2.0))
    if n: vec(d, 330, 500, [0.9, -0.4, 1.2, 0.1, -1.1, 0.6, 0.3, -0.7][:n], 1, cell=72, h=70, st=V, size=22)
    # "it" looks back at "cat"
    ka = kin(T, 3.0)
    words = ["the", "cat", "was", "tired", "so", "it"]
    pos, x, y = [], 90, 820
    for i, wd in enumerate(words):
        col = ATT if wd == "it" else (TOK if wd == "cat" and T > 4.6 else mix(V.PANEL, V.LINE, 0.25))
        x0 = x
        x = token(d, x, y, wd, col, ka, 44, st=V, txt=V.ON_ACCENT if col in (ATT, TOK) else V.TXT) + 12
        pos.append(((x0 + x - 12) / 2, y))
    g = prog(T, 3.8, 4.8)
    if g > 0:
        a, b = pos[5], pos[1]
        pts = [(a[0] + (b[0] - a[0]) * u, a[1] - 45 - 4 * u * (1 - u) * 150) for u in np.linspace(0, 1, 40)]
        V.line(d, grow(pts, g), ATT, 8, 1)
    V.text(d, (CX, 960), "attention: \"it\" looks back at \"cat\"", 38, ATT, "Bold", "mm", k=kin(T, 4.8))
    V.caption_v(d, "Attention links each word to the words that matter.", t, 1330)

def s_learn(d, t, dur):
    V.headline(d, ["It learned", "by guessing"], t, OK, 280, 88)
    T = tl(t, dur)
    x = 90
    for i, wd in enumerate(["The", "cat", "sat", "on", "the"]):
        x = token(d, x, 500, wd, TOK, kin(T, 0.3 + i * 0.1), 44, st=V) + 12
    flip = prog(T, 2.2, 2.6)
    V.box(d, (x, 462, x + 150, 538), mix(V.LINE, PROB, flip), None, 14, 0, kin(T, 0.8))
    V.text(d, (x + 75, 500), "mat" if flip > 0.5 else "?", 44, V.ON_ACCENT, "Bold", "mm", k=kin(T, 0.8))
    for i, (lab, col) in enumerate((("guess", NUM), ("check", PROB), ("nudge", OK))):
        kk = kin(T, 1.0 + i * 0.6)
        token(d, 210 + i * 290, 660, lab, col, kk, 44, st=V, anchor="m")
    rng = np.random.default_rng(5)
    for i in range(3):
        for j in range(6):
            a = rng.uniform(-2, 2) + 0.3 * math.sin(t * 2 + i + j) * (T > 3.4)
            dial(d, (140 + j * 145, 820 + i * 120), 44, a, NUM, kin(T, 2.8 + (i * 6 + j) * 0.04), st=V)
    if T > 4.6:
        stamp(d, (CX, 1180), "billions of dials", PROB, 50, -4, kin(T, 4.6), popk(T, 4.6), st=V)
    V.caption_v(d, "Guess, check, nudge. Over huge amounts of text.", t, 1330)

def s_cta(d, t, dur):
    T = tl(t, dur)
    V.headline(d, ["Not magic.", "Prediction."], t, V.TXT, 520, 86)
    p = popk(T, 1.2)
    if p > 0.02:
        V.box(d, (CX - 330 * p, 900 - 70 * p, CX + 330 * p, 900 + 70 * p), V.HILITE, None, 70, 0, min(1, p * 1.5))
        V.text(d, (CX, 900), "Watch the full video", 54, V.ON_ACCENT, "Bold", "mm", k=kin(T, 1.6, 0.3))
    V.arrow(d, (CX, 1160), (CX, 1000), V.HILITE, 10, kin(T, 2.0))
    bubble(d, (CX - 150, 300, CX + 150, 400), TOK, kin(T, 0.4), side="left", st=V)
    V.text(d, (CX, 350), "...?", 54, V.ON_ACCENT, "Bold", "mm", k=kin(T, 0.4))

SCENES = [("s1", s_hook, 6), ("s2", s_probs, 7), ("s3", s_attn, 8), ("s4", s_learn, 8), ("s5", s_cta, 5)]

NARRATION = {
 "s1": "Every word a chatbot writes is a guess. It writes one small piece at a time.",
 "s2": "For each piece, it scores every option. Mat, forty-one percent. Floor, eighteen. Then it picks one, adds it, and repeats.",
 "s3": "Inside, words become lists of numbers. And a trick called attention links each word to the earlier words that matter.",
 "s4": "It learned by guessing. Hide the next word, guess, check, and nudge billions of dials. Over and over, on huge amounts of text.",
 "s5": "Not magic. Prediction. The whole thing, built step by step, is in the full video.",
}
OUTPUT = "ep21_short_every_word_is_a_guess_narrated.mp4"

def render(name, fn, dur): V.render_to("short21", name, fn, dur)

if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(V.preview("short21", SCENES))
