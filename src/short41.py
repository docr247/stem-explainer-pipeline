"""Tech 101, episode 41 Short: your CPU waits hundreds of ticks for memory  (chalk style, 1080x1920)"""
import math, sys
import style
from style import clamp, mix, grow
from ep4 import write, sketch_box, A, tick, cross
from ep20 import chalk, chalk_arrow
from ep41 import (cpu_chip, ram_stick, packet, dotted, cell_row, walk_grid, CORE, L1C, L2C, L3C, RAMC,
                  RAM_TICKS, LINE, PER_LINE)

V = style.get("chalk", vertical=True)
W, H, FPS = V.W, V.H, V.FPS
VOICE, SPEED, LANG = V.VOICE, V.SPEED, V.LANG
CX = 500
HI, OK, BAD = V.HILITE, V.GOOD, V.BAD


def s_hook(d, t, dur):
    V.headline(d, ["Your CPU waits", "for memory"], t, V.TXT, 260, 76)
    k = A(t, dur, 0.05, 0.2)
    cpu_chip(d, 280, 640, 0.9, k, st=V)
    ram_stick(d, 520, 980, 400, 130, k, st=V, label="main memory")
    path = [(400, 640), (860, 640), (860, 960)]
    dotted(d, path, V.DIM, A(t, dur, 0.1, 0.25), st=V)
    back = A(t, dur, 0.3, 0.95)
    if back > 0.01: packet(d, *grow(list(reversed(path)), back)[-1], RAMC, 1.0, st=V)
    n = int(RAM_TICKS * A(t, dur, 0.3, 0.95))
    write(d, (CX, 1220), f"{n} ticks...", 64, HI, A(t, dur, 0.25, 0.3), "Bold", "mm", st=V)
    V.caption_v(d, "For ONE number", t, 1330)


def s_cache(d, t, dur):
    V.headline(d, ["So it keeps a", "tiny CACHE"], t, L1C, 270, 80)
    k = A(t, dur, 0.05, 0.2)
    cpu_chip(d, 230, 700, 0.75, k, "core", st=V)
    sketch_box(d, (430, 600, 870, 800), L1C, k, 16, 5, st=V)
    write(d, (650, 570), "cache", 40, L1C, k, "Bold", "mm", st=V)
    for i, s_ in enumerate("ABCD"):
        x = 460 + (i % 2) * 210
        y = 625 + (i // 2) * 90
        sketch_box(d, (x, y, x + 180, y + 70), V.LINE, k, 10, 3, st=V)
        write(d, (x + 90, y + 35), s_, 34, V.TXT, k, "Bold", "mm", st=V)
    kh = A(t, dur, 0.3, 0.45)
    write(d, (CX, 920), "hit: a few ticks", 54, OK, kh, "Bold", "mm", st=V)
    write(d, (CX, 1010), "miss: hundreds", 54, BAD, A(t, dur, 0.5, 0.65), "Bold", "mm", st=V)
    V.caption_v(d, "Recent data, kept close", t, 1200)


def s_lines(d, t, dur):
    V.headline(d, ["It grabs", f"{LINE} BYTES at once"], t, HI, 270, 78)
    k = A(t, dur, 0.05, 0.2)
    cw = 52
    x0 = CX - 8 * cw
    cell_row(d, x0, 560, PER_LINE, cw, 60, k, V.LINE, st=V)
    kk = A(t, dur, 0.15, 0.25)
    cell_row(d, x0 + 2 * cw, 560, 1, cw, 60, kk, HI, filled={0}, fillcol=HI, st=V)
    write(d, (x0 + 2.5 * cw, 670), "you asked for 1", 38, HI, kk, "Bold", "lm", st=V)
    kl = A(t, dur, 0.35, 0.55)
    chalk_arrow(d, (CX, 720), (CX, 820), L1C, kl, 7, V)
    cell_row(d, x0, 840, PER_LINE, cw, 60, kl, L1C, filled=set(range(PER_LINE)), fillcol=L1C, st=V)
    write(d, (CX, 980), f"you get {PER_LINE} numbers", 52, L1C, kl, "Bold", "mm", st=V)
    write(d, (CX, 1060), "neighbours come free", 46, OK, A(t, dur, 0.6, 0.75), "Bold", "mm", st=V)
    V.caption_v(d, "One cache line", t, 1220)


def s_order(d, t, dur):
    V.headline(d, ["Same work,", "NOT same speed"], t, BAD, 270, 80)
    k = A(t, dur, 0.05, 0.2)
    n, cs = 8, 46
    step = int(n * n * A(t, dur, 0.2, 0.85))
    write(d, (270, 480), "along rows", 42, OK, k, "Bold", "mm", st=V)
    m1 = walk_grid(d, 86, 520, cs, n, "row", step, OK, k, st=V)
    write(d, (750, 480), "down columns", 42, BAD, k, "Bold", "mm", st=V)
    m2 = walk_grid(d, 566, 520, cs, n, "col", step, BAD, k, st=V)
    write(d, (270, 940), f"misses: {m1}", 48, OK, k, "Bold", "mm", st=V)
    write(d, (750, 940), f"misses: {m2}", 48, BAD, k, "Bold", "mm", st=V)
    V.caption_v(d, "Order changes the speed", t, 1200)


def s_cta(d, t, dur):
    k = A(t, dur, 0.04, 0.2)
    cpu_chip(d, CX, 480, 0.9, k, st=V)
    write(d, (CX, 730), "How CPU cache", 68, V.TXT, A(t, dur, 0.08, 0.24), "Bold", "mm", st=V)
    write(d, (CX, 830), "really works", 68, HI, A(t, dur, 0.14, 0.3), "Bold", "mm", st=V)
    k2 = A(t, dur, 0.3, 0.45)
    sketch_box(d, (150, 940, 850, 1070), V.ACCENT, k2, 60, 5, st=V)
    write(d, (CX, 1005), "Watch the full video", 52, V.ACCENT, (k2 - 0.3) / 0.7, "Bold", "mm", st=V)
    bob = 12 * math.sin(t * 4)
    chalk_arrow(d, (CX, 1300 + bob), (CX, 1120 + bob), V.ACCENT, A(t, dur, 0.45, 0.6), 8, V)


SCENES = [("s1", s_hook, 7), ("s2", s_cache, 9), ("s3", s_lines, 9), ("s4", s_order, 9), ("s5", s_cta, 5)]

NARRATION = {
 "s1": "Your processor can tick hundreds of times while it waits for one single number from main memory.",
 "s2": "So it keeps a tiny, fast memory right next to it: the cache. A hit takes a few ticks. A miss costs hundreds.",
 "s3": "And it never fetches just one number. It grabs a whole sixty-four-byte line, so the neighbours come along for free.",
 "s4": "That's why the same loop can be several times slower, just by walking a big table down the columns instead of along the rows.",
 "s5": "How CPU cache really works is in the full video.",
}
OUTPUT = "ep41_short_cpu_cache_narrated.mp4"


def render(name, fn, dur): V.render_to("short41", name, fn, dur)


if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(V.preview("short41", SCENES))
