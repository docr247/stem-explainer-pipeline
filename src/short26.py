"""Tech 101, episode 26 Short: a damaged QR code still scans  (chalk style, 1080x1920)"""
import math, sys
import style
from style import clamp, ease, prog, mix
from ep4 import write, sketch_box, A, cross, tick, lerp
from ep20 import chalk, chalk_arrow
from ep26 import qr, finder, cw_row, QR, SCRATCH, N, CARD, INK

V = style.get("chalk", vertical=True)
W, H, FPS = V.W, V.H, V.FPS
VOICE, SPEED, LANG = V.VOICE, V.SPEED, V.LANG
CX = 500
HI, OK, FIND = V.HILITE, V.GOOD, V.ACCENT


def s_hook(d, t, dur):
    V.headline(d, ["This QR code", "is DAMAGED"], t, V.TXT, 260, 84)
    k = A(t, dur, 0.05, 0.2)
    cell = 26
    x, y = CX - 12.5 * cell, 470
    qr(d, x, y, cell, k, damage=SCRATCH if A(t, dur, 0.25, 0.35) > 0.5 else (), quiet=1.5, st=V)
    kr = A(t, dur, 0.55, 0.7)
    write(d, (CX, 1260), "...it still scans", 64, OK, kr, "Bold", "mm", st=V)
    tick(d, (CX + 290, 1255), 30, OK, A(t, dur, 0.7, 0.8), V)


def s_find(d, t, dur):
    V.headline(d, ["3 corner squares", "find it"], t, FIND, 270, 80)
    finder(d, CX, 720, 52, A(t, dur, 0.05, 0.2), st=V)
    kl = A(t, dur, 0.25, 0.4)
    chalk(d, [(CX - 260, 750), (CX + 260, 690)], HI, kl, 6, V)
    bx, u = 160, 108
    x = bx
    for i, wdt in enumerate([1, 1, 3, 1, 1]):
        kk = clamp(A(t, dur, 0.4, 0.6) * 5 - i)
        d.rectangle([x, 1030, x + wdt * u - 3, 1120], fill=V.fade(INK if i % 2 == 0 else CARD, kk))
        write(d, (x + wdt * u / 2, 1170), str(wdt), 50, HI, kk, "Bold", "mm", st=V)
        x += wdt * u
    V.caption_v(d, "1:1:3:1:1 at any angle, any size", t, 1260)


def s_bits(d, t, dur):
    V.headline(d, ["Every square", "is one bit"], t, V.TXT, 270, 84)
    s = 110
    bx, by = CX - 2 * s, 520
    k = A(t, dur, 0.05, 0.25)
    for r in range(4):
        for c in range(4):
            v = QR[10 + r][12 + c]
            d.rectangle([bx + c * s, by + r * s, bx + (c + 1) * s - 4, by + (r + 1) * s - 4], fill=V.fade(INK if v else CARD, k))
            write(d, (bx + c * s + s / 2, by + r * s + s / 2), str(v), 50, HI if v else mix(CARD, INK, 0.7), clamp(k * 1.5 - 0.5), "Bold", "mm", mono=True, st=V)
    write(d, (CX, 1060), "TECH 101", 64, FIND, A(t, dur, 0.4, 0.55), "Bold", "mm", mono=True, st=V)
    write(d, (CX, 1140), "= 16 data bytes", 48, V.TXT, A(t, dur, 0.5, 0.65), "Bold", "mm", st=V)
    V.caption_v(d, "Your text is packed into bytes.", t, 1260)


def s_spares(d, t, dur):
    V.headline(d, ["+ 28 SPARE", "bytes"], t, HI, 270, 84)
    k1 = A(t, dur, 0.05, 0.25)
    write(d, (110, 520), "data: 16", 40, V.TXT, k1, "Bold", "lm", st=V)
    for row in range(2):
        cw_row(d, 110, 560 + row * 90, 8, 90, 70, 16, V.TXT, k1, st=V)
    k2 = A(t, dur, 0.25, 0.5)
    write(d, (110, 790), "spares: 28", 40, HI, k2, "Bold", "lm", st=V)
    for row in range(4):
        cw_row(d, 110, 830 + row * 90, 7 if row == 3 else 7, 90, 70, 16, HI, k2, st=V)
    write(d, (CX, 1230), "Reed–Solomon", 48, FIND, A(t, dur, 0.5, 0.6), "Bold", "mm", st=V)
    V.caption_v(d, "Level H rebuilds about 30% of the bytes", t, 1300)


def s_cta(d, t, dur):
    k = A(t, dur, 0.04, 0.2)
    qr(d, CX - 12.5 * 11, 300, 11, k, quiet=1.5, st=V)
    write(d, (CX, 690), "How QR codes", 72, V.TXT, A(t, dur, 0.08, 0.24), "Bold", "mm", st=V)
    write(d, (CX, 790), "really work", 72, HI, A(t, dur, 0.14, 0.3), "Bold", "mm", st=V)
    k2 = A(t, dur, 0.3, 0.45)
    sketch_box(d, (150, 900, 850, 1030), V.ACCENT, k2, 60, 5, st=V)
    write(d, (CX, 965), "Watch the full video", 52, V.ACCENT, (k2 - 0.3) / 0.7, "Bold", "mm", st=V)
    bob = 12 * math.sin(t * 4)
    chalk_arrow(d, (CX, 1230 + bob), (CX, 1060 + bob), V.ACCENT, A(t, dur, 0.45, 0.6), 8, V)


SCENES = [("s1", s_hook, 6), ("s2", s_find, 9), ("s3", s_bits, 9), ("s4", s_spares, 9), ("s5", s_cta, 5)]

NARRATION = {
 "s1": "This QR code has a whole chunk worn away. And it still scans perfectly. Here's why.",
 "s2": "Three corner squares let your camera find it. A line through any of them reads one, one, three, one, one, at any angle.",
 "s3": "Every little square is one bit. Your text is packed into bytes: here, sixteen of them.",
 "s4": "Then twenty eight spare bytes are added, using Reed Solomon coding. At the highest level, they can rebuild about thirty percent of the code.",
 "s5": "How QR codes really work, step by step, in the full video.",
}
OUTPUT = "ep26_short_qr_still_scans_narrated.mp4"


def render(name, fn, dur): V.render_to("short26", name, fn, dur)


if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(V.preview("short26", SCENES))
