"""Tech 101, episode 32 Short: your phone sees your face in 3D  (chalk style, 1080x1920)"""
import math, sys
import style
from style import clamp, mix
from ep4 import write, sketch_box, A, tick, cross
from ep20 import chalk, chalk_arrow
from ep32 import face, face_dots, phone, lock, numbers_col, depth_col, dot, IR, SKIN, EMB

V = style.get("chalk", vertical=True)
W, H, FPS = V.W, V.H, V.FPS
VOICE, SPEED, LANG = V.VOICE, V.SPEED, V.LANG
CX = 500
HI, OK, BAD = V.HILITE, V.GOOD, V.BAD


def s_hook(d, t, dur):
    V.headline(d, ["Your phone sees", "your face in 3D"], t, V.TXT, 260, 80)
    k = A(t, dur, 0.05, 0.2)
    phone(d, 110, 520, 220, 380, k, st=V)
    lock(d, 220, 680, 1.2, OK if t / dur > 0.7 else HI, A(t, dur, 0.1, 0.2), open_=A(t, dur, 0.7, 0.8), st=V)
    face(d, 700, 720, 1.25, V.TXT, A(t, dur, 0.15, 0.3), st=V, fill=SKIN)
    face_dots(d, 700, 720, 1.25, A(t, dur, 0.35, 0.65), st=V, step=0.11)
    write(d, (CX, 1060), "invisible infrared dots", 46, IR, A(t, dur, 0.45, 0.6), "Bold", "mm", st=V)
    V.caption_v(d, "Not just a photo: a shape", t, 1200)


def s_depth(d, t, dur):
    V.headline(d, ["A photo is", "FLAT"], t, BAD, 270, 84)
    write(d, (280, 480), "real face", 44, OK, A(t, dur, 0.05, 0.15), "Bold", "mm", st=V)
    face(d, 280, 740, 1.4, V.DIM, A(t, dur, 0.05, 0.12), st=V, feat=False)
    face_dots(d, 280, 740, 1.4, A(t, dur, 0.1, 0.4), st=V, mode="depth", step=0.085, r=4.4)
    write(d, (740, 480), "photo", 44, BAD, A(t, dur, 0.4, 0.5), "Bold", "mm", st=V)
    face(d, 740, 740, 1.4, V.DIM, A(t, dur, 0.4, 0.48), st=V, feat=False)
    face_dots(d, 740, 740, 1.4, A(t, dur, 0.45, 0.7), st=V, mode="depth", flat=True, step=0.085, r=4.4)
    tick(d, (280, 1010), 30, OK, A(t, dur, 0.4, 0.48), st=V)
    cross(d, (740, 1010), 26, BAD, A(t, dur, 0.72, 0.8), st=V)
    V.caption_v(d, "Dots shift with distance, so it measures depth", t, 1180)


def s_numbers(d, t, dur):
    V.headline(d, ["Your face becomes", "NUMBERS"], t, HI, 270, 80)
    k = A(t, dur, 0.05, 0.2)
    sketch_box(d, (110, 500, 450, 900), V.ACCENT, k, st=V)
    face(d, 280, 700, 1.1, V.TXT, k, st=V, fill=SKIN)
    chalk_arrow(d, (470, 700), (590, 700), V.DIM, A(t, dur, 0.2, 0.3), 6, V)
    write(d, (535, 645), "network", 32, V.ACCENT, A(t, dur, 0.2, 0.3), "Bold", "mm", st=V)
    numbers_col(d, 770, 560, EMB, A(t, dur, 0.3, 0.6), st=V, size=40, gap=52)
    write(d, (CX, 1010), "not a photo of you", 52, OK, A(t, dur, 0.6, 0.72), "Bold", "mm", st=V)
    V.caption_v(d, "Kept encrypted in a secure part of the chip", t, 1180)


def s_match(d, t, dur):
    V.headline(d, ["Close enough?", "UNLOCK"], t, OK, 270, 84)
    k = A(t, dur, 0.05, 0.2)
    sketch_box(d, (90, 450, 910, 1050), V.LINE, k, st=V)
    T = (450, 720)
    dot(d, T, 18, HI, A(t, dur, 0.12, 0.2), V)
    write(d, (T[0], T[1] - 50), "template", 38, HI, A(t, dur, 0.12, 0.2), "Bold", "mm", st=V)
    V.circle(d, T, 170, None, mix(V.BG, HI, 0.7), 4, A(t, dur, 0.2, 0.35))
    kn = A(t, dur, 0.35, 0.45)
    dot(d, (520, 790), 15, OK, kn, V)
    chalk(d, [T, (520, 790)], OK, kn, 4, V)
    write(d, (560, 840), "you", 40, OK, kn, "Bold", "lm", st=V)
    ks = A(t, dur, 0.5, 0.6)
    dot(d, (790, 520), 15, BAD, ks, V)
    write(d, (790, 570), "stranger", 38, BAD, ks, "Bold", "mm", st=V)
    V.caption_v(d, "And its own infrared light works in the dark", t, 1180)


def s_cta(d, t, dur):
    k = A(t, dur, 0.04, 0.2)
    face(d, CX, 470, 1.2, V.TXT, k, st=V, fill=SKIN)
    face_dots(d, CX, 470, 1.2, k, st=V, step=0.11)
    write(d, (CX, 750), "How face unlock", 72, V.TXT, A(t, dur, 0.08, 0.24), "Bold", "mm", st=V)
    write(d, (CX, 850), "really works", 72, HI, A(t, dur, 0.14, 0.3), "Bold", "mm", st=V)
    k2 = A(t, dur, 0.3, 0.45)
    sketch_box(d, (150, 960, 850, 1090), V.ACCENT, k2, 60, 5, st=V)
    write(d, (CX, 1025), "Watch the full video", 52, V.ACCENT, (k2 - 0.3) / 0.7, "Bold", "mm", st=V)
    bob = 12 * math.sin(t * 4)
    chalk_arrow(d, (CX, 1290 + bob), (CX, 1120 + bob), V.ACCENT, A(t, dur, 0.45, 0.6), 8, V)


SCENES = [("s1", s_hook, 7), ("s2", s_depth, 9), ("s3", s_numbers, 9), ("s4", s_match, 9), ("s5", s_cta, 5)]

NARRATION = {
 "s1": "When you look at your phone, many of them don't just take a photo. They throw thousands of invisible infrared dots onto your face.",
 "s2": "The dots shift with distance, so the phone measures the shape of your face. A real face has a nose that sticks out. A printed photo is flat.",
 "s3": "Then a neural network turns your face into a list of numbers. That's what's stored, encrypted, in a secure part of the chip. Not a photo.",
 "s4": "If today's numbers land close enough to your template, it unlocks. And because it brings its own infrared light, it works in the dark.",
 "s5": "Three face unlock myths, tested, in the full video.",
}
OUTPUT = "ep32_short_face_in_3d_narrated.mp4"


def render(name, fn, dur): V.render_to("short32", name, fn, dur)


if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(V.preview("short32", SCENES))
