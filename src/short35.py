"""Tech 101, episode 35 Short: websites don't know your password  (chalk style, 1080x1920)"""
import math, sys
import style
from style import clamp, mix
from ep4 import write, sketch_box, A, tick, cross, node
from ep20 import chalk, chalk_arrow
from ep35 import sha, blender, login_box, HASHC, SALTC, DARK

V = style.get("chalk", vertical=True)
W, H, FPS = V.W, V.H, V.FPS
VOICE, SPEED, LANG = V.VOICE, V.SPEED, V.LANG
CX = 500
HI, OK, BAD = V.HILITE, V.GOOD, V.BAD


def s_hook(d, t, dur):
    V.headline(d, ["This website doesn't", "know your password"], t, V.TXT, 260, 70)
    login_box(d, 240, 470, A(t, dur, 0.05, 0.2), A(t, dur, 0.15, 0.4), st=V)
    kq = A(t, dur, 0.45, 0.6)
    sketch_box(d, (160, 880, 840, 1040), HI, kq, st=V)
    write(d, (CX, 960), "stored: not your password", 44, HI, (kq - 0.2) / 0.8, "Bold", "mm", st=V)
    V.caption_v(d, "So how does it check it?", t, 1200)


def s_blend(d, t, dur):
    V.headline(d, ["A one-way", "BLENDER"], t, HASHC, 270, 84)
    blender(d, CX, 750, A(t, dur, 0.05, 0.2), t, spin=A(t, dur, 0.3, 0.32), st=V, s=1.1, label=None)
    write(d, (CX, 480), "sunshine", 56, V.TXT, A(t, dur, 0.1, 0.25), "Bold", "mm", st=V)
    write(d, (CX, 1010), sha("sunshine", 14), 50, HASHC, A(t, dur, 0.4, 0.55), "Bold", "mm", mono=True, st=V)
    cross(d, (880, 760), 26, BAD, A(t, dur, 0.65, 0.75), st=V)
    write(d, (880, 830), "no way back", 34, BAD, A(t, dur, 0.65, 0.75), "Bold", "mm", st=V)
    V.caption_v(d, "It stores only the hash", t, 1200)


def s_check(d, t, dur):
    V.headline(d, ["Log in? Hash it", "and COMPARE"], t, OK, 270, 76)
    for i, (lab, y) in enumerate((("stored", 520), ("you typed", 720))):
        kk = A(t, dur, 0.08 + i * 0.2, 0.25 + i * 0.2)
        write(d, (110, y), lab, 40, V.DIM, kk, "Bold", "lm", st=V)
        write(d, (110, y + 70), sha("sunshine", 18), 46, HASHC, kk, "Bold", "lm", mono=True, st=V)
    kt = A(t, dur, 0.55, 0.68)
    sketch_box(d, (200, 930, 800, 1060), OK, kt, st=V)
    tick(d, (270, 995), 26, OK, kt, st=V)
    write(d, (530, 995), "match: you're in", 50, OK, (kt - 0.3) / 0.7, "Bold", "mm", st=V)
    V.caption_v(d, "Same input, same hash, every time", t, 1200)


def s_salt(d, t, dur):
    V.headline(d, ["Plus SALT", "and SLOW"], t, SALTC, 270, 84)
    rows = [("x7Qp2m", sha("x7Qp2msunshine", 10)), ("Lr8vT1", sha("Lr8vT1sunshine", 10))]
    for i, (s_, h) in enumerate(rows):
        kk = A(t, dur, 0.08 + i * 0.15, 0.22 + i * 0.15)
        y = 500 + i * 150
        write(d, (100, y), s_, 44, SALTC, kk, "Bold", "lm", mono=True, st=V)
        write(d, (100, y + 60), "+ sunshine", 36, V.DIM, kk, "Bold", "lm", st=V)
        chalk_arrow(d, (310, y + 62), (420, y + 62), V.DIM, kk, 5, V)
        write(d, (440, y + 60), h, 40, HASHC, kk, "Bold", "lm", mono=True, st=V)
    ks = A(t, dur, 0.5, 0.65)
    sketch_box(d, (120, 870, 880, 1060), HI, ks, st=V)
    write(d, (CX, 930), "each guess: deliberately slow", 40, HI, (ks - 0.2) / 0.8, "Bold", "mm", st=V)
    write(d, (CX, 1000), "(bcrypt, scrypt, Argon2)", 34, V.TXT, (ks - 0.4) / 0.6, "Regular", "mm", st=V)
    V.caption_v(d, "Common passwords still get guessed", t, 1200)


def s_cta(d, t, dur):
    k = A(t, dur, 0.04, 0.2)
    write(d, (CX, 420), sha("sunshine", 12), 56, HASHC, k, "Bold", "mm", mono=True, st=V)
    write(d, (CX, 640), "How websites store", 68, V.TXT, A(t, dur, 0.08, 0.24), "Bold", "mm", st=V)
    write(d, (CX, 740), "your password", 68, HI, A(t, dur, 0.14, 0.3), "Bold", "mm", st=V)
    k2 = A(t, dur, 0.3, 0.45)
    sketch_box(d, (150, 900, 850, 1030), V.ACCENT, k2, 60, 5, st=V)
    write(d, (CX, 965), "Watch the full video", 52, V.ACCENT, (k2 - 0.3) / 0.7, "Bold", "mm", st=V)
    bob = 12 * math.sin(t * 4)
    chalk_arrow(d, (CX, 1260 + bob), (CX, 1080 + bob), V.ACCENT, A(t, dur, 0.45, 0.6), 8, V)


SCENES = [("s1", s_hook, 7), ("s2", s_blend, 9), ("s3", s_check, 9), ("s4", s_salt, 10), ("s5", s_cta, 5)]

NARRATION = {
 "s1": "A well-run website doesn't keep your password. So how does it know when you type it right?",
 "s2": "It runs your password through a hash function, a kind of one-way blender. Out comes a jumble of characters, and there's no practical way back. That's all it stores.",
 "s3": "When you log in, it hashes what you typed in exactly the same way, and compares. Same input, same hash. A match, and you're in.",
 "s4": "Good sites also add a random salt for each user, and use a deliberately slow hash, so stolen hashes are much harder to crack. But common passwords still get guessed.",
 "s5": "Three password myths, tested, in the full video.",
}
OUTPUT = "ep35_short_password_hashing_narrated.mp4"


def render(name, fn, dur): V.render_to("short35", name, fn, dur)


if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(V.preview("short35", SCENES))
