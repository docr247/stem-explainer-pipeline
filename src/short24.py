"""Tech 101, episode 24 Short: your bank card has no battery. Style: paper, vertical."""
import math, sys
import numpy as np
import style
from style import clamp, prog, pop, grow, mix
from ep5 import stamp, tick_mark, cross_mark
from ep15 import dot
from ep24 import (FIELD, POWER, DATA, MYTH, OK, SEC, CARD, COPPER, DARK, kin, drop, popk,
                  bank_card, terminal, field_bubble, wave, keyicon)

V = style.get("paper", vertical=True)
W, H, FPS = V.W, V.H, V.FPS
VOICE, SPEED, LANG = V.VOICE, V.SPEED, V.LANG
CX = 500                                   # centre of the safe area (x 70..930)

def tl(t, dur): return t * 8.0 / max(dur, 1e-6)

def s_hook(d, t, dur):
    V.headline(d, ["Your card has", "no battery"], t, V.TXT, 280, 88)
    T = tl(t, dur)
    bank_card(d, (CX, 720), 640, kin(T, 0.3), coil=prog(T, 1.2, 3.5), chip=1, st=V)
    if T > 3.8:
        cross_mark(d, (820, 520), 70, MYTH, kin(T, 3.8), st=V)
        V.text(d, (CX, 1010), "just a coil and a chip", 46, V.DIM, "Bold", "mm", k=kin(T, 4.0))
    if T > 5.0:
        stamp(d, (CX, 1170), "so how does it pay?", POWER, 50, -5, kin(T, 5.0), popk(T, 5.0), st=V)
    V.caption_v(d, "No battery. No plug. No button.", t, 1330)

def s_power(d, t, dur):
    V.headline(d, ["The reader", "powers it"], t, FIELD, 280, 88)
    T = tl(t, dur)
    pc = terminal(d, 330, 480, 340, kin(T, 0.3), st=V)
    if T > 1.2: field_bubble(d, pc, kin(T, 1.2), 4, 90, 50, t, st=V)
    u = prog(T, 1.6, 3.4)
    c = (CX + 330 * (1 - u), pc[1] - 40 * u)
    g = prog(T, 3.4, 4.2)
    bank_card(d, c, 300, kin(T, 0.8), coil=1, chip=1, glow=g * (0.75 + 0.25 * math.sin(t * 5)), st=V)
    if T > 4.4:
        V.text(d, (CX, 1220), "a changing magnetic field", 44, FIELD, "Bold", "mm", k=kin(T, 4.4))
        V.text(d, (CX, 1275), "wakes the chip up", 44, POWER, "Bold", "mm", k=kin(T, 4.8))
    V.caption_v(d, "Its field powers the card's coil.", t, 1360)

def s_talk(d, t, dur):
    V.headline(d, ["It answers", "with no radio"], t, DATA, 280, 88)
    T = tl(t, dur)
    k = kin(T, 0.3)
    V.box(d, (80, 470, 920, 820), V.PANEL, None, 30, 0, k)
    V.text(d, (120, 515), "the reader's field", 34, FIELD, "Bold", "lm", k=k)
    bits = [1, 0, 1, 1, 0, 1]
    def env(u): return 0.78 if bits[min(5, int(u * 6))] else 1.0
    wave(d, 120, 880, 660, lambda u: -110 * env(u) * math.sin(u * 2 * math.pi * 30), FIELD, 4, k, n=900, upto=prog(T, 0.8, 5.0), st=V)
    for i, b in enumerate(bits):
        kk = kin(T, 0.8 + 4.2 * (i + 0.8) / 6)
        if kk <= 0.01: continue
        xc = 120 + (i + 0.5) * 760 / 6
        V.box(d, (xc - 44, 870, xc + 44, 950), DATA if b else mix(V.PANEL, V.LINE, 0.15), None, 16, 0, kk, shadow=False)
        V.text(d, (xc, 910), str(b), 46, V.ON_ACCENT if b else V.TXT, "Bold", "mm", k=kk)
    V.text(d, (CX, 1030), "the card draws a bit more,", 42, V.TXT, "Bold", "mm", k=kin(T, 2.0))
    V.text(d, (CX, 1085), "then a bit less (exaggerated)", 42, V.TXT, "Bold", "mm", k=kin(T, 2.2))
    if T > 5.4:
        stamp(d, (CX, 1210), "load modulation", POWER, 48, -4, kin(T, 5.4), popk(T, 5.4), st=V)
    V.caption_v(d, "The reader feels those tiny changes.", t, 1340)

def s_code(d, t, dur):
    V.headline(d, ["A new code", "every tap"], t, SEC, 280, 88)
    T = tl(t, dur)
    k = kin(T, 0.3)
    V.box(d, (340, 470, 660, 720), (232, 186, 84), None, 30, 0, k)
    keyicon(d, (CX, 560), 110, V.PANEL, k, st=V)
    V.text(d, (CX, 665), "secret key", 36, V.PANEL, "Bold", "mm", k=k)
    for i, (s, st) in enumerate((("amount", 0.6), ("random no.", 1.0), ("counter", 1.4))):
        kk = kin(T, st)
        y = 760 + 0 * i
        x = 200 + i * 300
        V.pill(d, (x, 790), s, 30, DATA if i != 1 else FIELD, kk)
    V.arrow(d, (CX, 850), (CX, 920), V.LINE, 6, kin(T, 2.0))
    ko = kin(T, 2.4)
    V.box(d, (110, 940, 890, 1060), SEC, None, 24, 0, ko)
    V.text(d, (CX, 1000), "8F2A 61C0 93BE", 54, V.ON_ACCENT, "Bold", "mm", k=ko, mono=True)
    V.text(d, (CX, 1100), "example code", 30, V.DIM, "SemiBold", "mm", k=ko)
    if T > 4.6:
        cross_mark(d, (230, 1200), 56, MYTH, kin(T, 4.6), st=V)
        V.text(d, (300, 1200), "replayed? declined", 46, MYTH, "Bold", "lm", k=kin(T, 4.8))
    V.caption_v(d, "A recorded tap can't pay again.", t, 1330)

def s_cta(d, t, dur):
    T = tl(t, dur)
    V.headline(d, ["Tap. Beep.", "Paid."], t, V.TXT, 330, 96)
    p = popk(T, 1.2)
    if p > 0.02:
        V.box(d, (CX - 330 * p, 900 - 70 * p, CX + 330 * p, 900 + 70 * p), V.HILITE, None, 70, 0, min(1, p * 1.5))
        V.text(d, (CX, 900), "Watch the full video", 54, V.ON_ACCENT, "Bold", "mm", k=kin(T, 1.6, 0.3))
    V.arrow(d, (CX, 1160), (CX, 1000), V.HILITE, 10, kin(T, 2.0))
    V.text(d, (CX, 1240), "3 myths, busted", 48, V.DIM, "Bold", "mm", k=kin(T, 2.4))

SCENES = [("s1", s_hook, 6), ("s2", s_power, 8), ("s3", s_talk, 8), ("s4", s_code, 8), ("s5", s_cta, 4)]

NARRATION = {
 "s1": "Your bank card has no battery. Inside, there's just a coil of wire and a tiny chip. So how does it pay?",
 "s2": "The terminal hides a coil that makes a rapidly changing magnetic field. Hold your card close, and its coil picks up enough energy to wake the chip.",
 "s3": "To answer, the card doesn't transmit. It switches a tiny load on and off, and the reader feels those changes in its own field.",
 "s4": "And every tap makes a brand new one-time code from a secret key, so a recorded tap can't be replayed to pay again.",
 "s5": "Three tap-to-pay myths, busted, in the full video.",
}
OUTPUT = "ep24_short_your_card_has_no_battery_narrated.mp4"

def render(name, fn, dur): V.render_to("short24", name, fn, dur)

if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(V.preview("short24", SCENES))
