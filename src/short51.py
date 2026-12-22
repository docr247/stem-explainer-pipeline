"""Tech 101, episode 51 Short: your computer fakes random numbers. Style: paper, vertical."""
import math, sys
import numpy as np
import style
from style import clamp, prog, pop, mix
from ep5 import stamp, tick_mark, cross_mark
from ep15 import dashed, dot
from ep51 import (die, cpu, lock, number_tile, bit_cell, noise_trace, clockface, lcg, SEQ, kin, popk,
                  MYTH, PRNG, SEEDC, NOISE, SECURE, POOL)

V = style.get("paper", vertical=True)
W, H, FPS = V.W, V.H, V.FPS
VOICE, SPEED, LANG = V.VOICE, V.SPEED, V.LANG
CX = 500                                   # centre of the safe area (x 70..930)

def tl(t, dur): return t * 8.0 / max(dur, 1e-6)

def s_hook(d, t, dur):
    V.headline(d, ["Your computer", "fakes random", "numbers"], t, V.TXT, 270, 84)
    T = tl(t, dur)
    k = kin(T, 0.3)
    rolling = T < 2.5
    for q, cx in enumerate((330, 670)):
        face = 1 + int((t * 9 + q * 3) % 6) if rolling else (6, 3)[q]
        die(d, (cx, 700 - (25 * abs(math.sin(t * 6 + q)) if rolling else 0)), 220, face, kin(T, 0.4 + q * 0.3), st=V)
    cpu(d, (CX, 1000), 230, kin(T, 2.0), "CPU", st=V)
    if T > 3.2:
        stamp(d, (CX, 1160), "NO DICE INSIDE", MYTH, 50, -5, kin(T, 3.2), popk(T, 3.2), st=V)
    V.caption_v(d, "It follows exact rules. So how does it pick?", t, 1280)

def s_formula(d, t, dur):
    V.headline(d, ["Step 1:", "a formula + a seed"], t, V.TXT, 270, 80)
    T = tl(t, dur)
    k = kin(T, 0.3)
    V.box(d, (90, 420, 910, 560), V.PANEL, None, 26, 0, k)
    V.text(d, (CX, 490), "×5, +3, remainder ÷16", 52, PRNG, "Bold", "mm", k=k)
    for row, (lab, st) in enumerate((("seed 7", 0.8), ("seed 7 again", 3.0))):
        kk = kin(T, st)
        if kk <= 0.01: continue
        y = 680 + row * 230
        V.pill(d, (CX, y - 70), lab, 34, SEEDC, kk)
        for i in range(6):
            number_tile(d, (140 + i * 144, y + 20), 110, SEQ[i + 1], kin(T, st + 0.2 + i * 0.15, 0.3), PRNG, st=V, size=48)
    if T > 5.0:
        stamp(d, (CX, 1160), "SAME SEED, SAME NUMBERS", MYTH, 42, -4, kin(T, 5.0), popk(T, 5.0), st=V)
    V.caption_v(d, "Pseudo-random: it only looks random.", t, 1280)

def s_noise(d, t, dur):
    V.headline(d, ["Real randomness?", "Listen to physics"], t, V.TXT, 270, 76)
    T = tl(t, dur)
    k = kin(T, 0.3)
    V.box(d, (90, 420, 910, 760), V.PANEL, None, 26, 0, k)
    V.text(d, (130, 460), "thermal noise in a resistor", 30, V.DIM, "Bold", "la", k=k)
    off = noise_trace(d, (130, 520, 870, 730), k, t, NOISE, 30, 5, thresh=True, st=V)
    from ep51 import NV
    kb = kin(T, 2.2)
    for i in range(12):
        idx = (int(i * 160 / 12) + 4 + (off or 0)) % len(NV)
        bit_cell(d, 110 + i * 66, 820, "1" if NV[idx] > 0 else "0", 58, kin(T, 2.2 + i * 0.08, 0.3), NOISE, st=V)
    V.text(d, (CX, 940), "above the line = 1, below = 0", 34, V.DIM, "Bold", "mm", k=kb)
    V.pill(d, (CX, 1050), "plus the timing of events", 36, POOL, kin(T, 4.0))
    V.caption_v(d, "Physics, not a formula. Nobody can predict it.", t, 1240)

def s_secure(d, t, dur):
    V.headline(d, ["For passwords:", "go secure"], t, V.TXT, 270, 84)
    T = tl(t, dur)
    k = kin(T, 0.3)
    clockface(d, (250, 600), 130, k, (t * 6) % 60, st=V)
    cross_mark(d, (250, 600), 150, MYTH, kin(T, 1.6), st=V)
    V.pill(d, (250, 790), "clock as seed", 32, MYTH, k)
    lock(d, (720, 600), 230, kin(T, 2.2), SECURE, st=V)
    V.pill(d, (720, 790), "secure generator", 32, SECURE, kin(T, 2.2))
    for q, (s, col) in enumerate((("noise", NOISE), ("pool", POOL), ("secure", SECURE))):
        kk = kin(T, 3.4 + q * 0.5)
        V.pill(d, (210 + q * 290, 960), s, 40, col, kk)
        if q < 2: V.arrow(d, (290 + q * 290 + 40, 960), (370 + q * 290 - 10, 960), V.TXT, 6, kin(T, 3.6 + q * 0.5))
    V.caption_v(d, "Nobody can guess the next number.", t, 1240)

def s_cta(d, t, dur):
    T = tl(t, dur)
    V.headline(d, ["Three myths", "about random,", "busted"], t, V.TXT, 330, 76)
    p = popk(T, 1.2)
    if p > 0.02:
        V.box(d, (CX - 330 * p, 900 - 70 * p, CX + 330 * p, 900 + 70 * p), V.HILITE, None, 70, 0, min(1, p * 1.5))
        V.text(d, (CX, 900), "Watch the full video", 54, V.ON_ACCENT, "Bold", "mm", k=kin(T, 1.6, 0.3))
    V.arrow(d, (CX, 1160), (CX, 1000), V.HILITE, 10, kin(T, 2.0))
    V.text(d, (CX, 1240), "how randomness really works", 44, V.DIM, "Bold", "mm", k=kin(T, 2.4))

SCENES = [("s1", s_hook, 6), ("s2", s_formula, 8), ("s3", s_noise, 8), ("s4", s_secure, 8), ("s5", s_cta, 4)]

NARRATION = {
 "s1": "Your computer can't roll dice. It follows exact rules. So most of the random numbers it gives you are fake. Here's how it does it.",
 "s2": "It uses a formula. Take the last number, multiply, add, and keep the remainder. The starting number is the seed. Same seed, same sequence, every single time.",
 "s3": "For real randomness, it listens to physics: tiny thermal noise in its circuits, and the exact timing of events, turned into ones and zeros.",
 "s4": "And for passwords, never seed with the clock. Your system mixes that noise into a secure generator, so nobody can predict the next number.",
 "s5": "Three myths about random numbers, busted, in the full video.",
}
OUTPUT = "ep51_short_fake_random_narrated.mp4"

def render(name, fn, dur): V.render_to("short51", name, fn, dur)

if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(V.preview("short51", SCENES))
