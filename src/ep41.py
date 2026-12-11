"""Tech 101, episode 41: How does a CPU cache keep a processor fed?  (chalk style, myth-buster)

Three myths, tested: 1 "main memory is fast enough to keep up" (false: plenty of bandwidth, but each new request
takes hundreds of clock ticks), 2 "a bigger cache is always better" (half true: more cache can help, but a bigger
memory is a slower memory, hence a ladder L1/L2/L3), 3 "same work, same speed" (false: access order matters;
row-by-row vs column-by-column over a big table, prefetching, pointer chasing).
Chapters: 1 the gap (latency vs bandwidth, ticks, DRAM vs SRAM, the memory wall), 2 the cache (hit/miss, temporal
and spatial locality, 64-byte lines, hit-rate maths), 3 the ladder (bigger = slower, L1/L2/L3, chip layout),
4 finding data (tag/set/offset, ways, eviction, write-back), 5 access order (row-major layout, rows vs columns,
prefetcher, linked lists), 6 many cores (coherence: invalidate other copies).

Numbers are typical ranges or labelled examples: 4 GHz clock (0.25 ns tick); main-memory latency roughly 50-100 ns
(80 ns example = 320 ticks); L1 tens of KB per core at about 4-5 ticks, L2 hundreds of KB to a few MB at about
10-20, L3 several to tens of MB at about 30-70; 64-byte lines (typical); the hit-rate averages and the 32 KB 8-way
example are computed at render time. The memory-wall chart is illustrative, not to scale.
No brands, logos or real products: generic sketches only.
"""
import math, sys
import style
from style import clamp, ease, prog, grow, mix
from ep4 import A, lerp, write, sketch_box, node, cross, tick
from ep20 import chalk, chalk_arrow
from ep14 import verdict, myth_card

S = style.get("chalk")
W, H, FPS = S.W, S.H, S.FPS
VOICE, SPEED, LANG = S.VOICE, S.SPEED, S.LANG

HI, OK, BAD = S.HILITE, S.GOOD, S.BAD
CORE = S.ACCENT                      # the processor core is always chalk-blue
L1C, L2C, L3C = S.GOOD, S.BLUE, S.EXTRA
RAMC = (250, 170, 90)                # main memory: warm orange chalk
DARK = mix(S.BG, (0, 0, 0), 0.18)

# worked examples (computed, not typed)
GHZ, RAM_NS = 4.0, 80.0
TICK_NS = 1 / GHZ                    # 0.25 ns
RAM_TICKS = int(RAM_NS * GHZ)        # 320
HIT, MISS = 4, 300                   # example hit time and miss penalty, in ticks
AVG95 = HIT + 0.05 * MISS            # 19
AVG99 = HIT + 0.01 * MISS            # 7
CACHE_KB, WAYS, LINE = 32, 8, 64
SETS = CACHE_KB * 1024 // LINE // WAYS   # 64
OFF_BITS = int(math.log2(LINE))          # 6
SET_BITS = int(math.log2(SETS))          # 6
PER_LINE = LINE // 4                     # 16 four-byte numbers per line


# ======================================================================= drawing helpers
def cpu_chip(d, cx, cy, s, k, label="CPU", st=S, col=None):
    """A generic chip seen from above: square package, pins on all sides, inner die."""
    if k <= 0.01: return
    col = col or CORE
    h = 120 * s
    for i in range(5):
        u = -h + (i + 0.5) * (2 * h) / 5
        for a, b in (((cx + u, cy - h), (cx + u, cy - h - 26 * s)), ((cx + u, cy + h), (cx + u, cy + h + 26 * s)),
                     ((cx - h, cy + u), (cx - h - 26 * s, cy + u)), ((cx + h, cy + u), (cx + h + 26 * s, cy + u))):
            chalk(d, [a, b], st.DIM, k, max(3, int(5 * s)), st)
    sketch_box(d, (cx - h, cy - h, cx + h, cy + h), col, k, int(16 * s), 5, fill=DARK, st=st)
    sketch_box(d, (cx - h * 0.55, cy - h * 0.55, cx + h * 0.55, cy + h * 0.55), st.LINE, k, int(8 * s), 3, st=st)
    if label: write(d, (cx, cy), label, int(42 * s), col, (k - 0.3) / 0.7, "Bold", "mm", st=st)


def ram_stick(d, x, y, w, h, k, st=S, label="RAM", col=None):
    """A generic memory module: long board, a row of chips, contacts along the bottom edge."""
    if k <= 0.01: return
    col = col or RAMC
    sketch_box(d, (x, y, x + w, y + h), col, k, 10, 5, fill=DARK, st=st)
    n = 6
    cw = (w - 40) / n
    for i in range(n):
        cx0 = x + 20 + i * cw
        sketch_box(d, (cx0 + 6, y + 16, cx0 + cw - 6, y + h * 0.62), st.LINE, (k - 0.2) / 0.8, 6, 3, st=st)
    for i in range(int(w / 16)):
        px = x + 12 + i * 16
        if px > x + w - 12: break
        chalk(d, [(px, y + h - 4), (px, y + h - 18)], HI, (k - 0.4) / 0.6, 3, st)
    if label: write(d, (x + w / 2, y - 34), label, 34, col, (k - 0.3) / 0.7, "Bold", "mm", st=st)


def packet(d, x, y, col, k, r=14, st=S):
    if k <= 0.01: return
    st.circle(d, (x, y), r, mix(st.BG, col, 0.7), col, 4, k)


def dotted(d, pts, col, k, gap=26, dash=14, width=4, st=S):
    """A dashed chalk path along a polyline (dashes appear as k grows)."""
    if k <= 0.01: return
    seg = grow(pts, clamp(k))
    L = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(seg[:-1], seg[1:]))
    total = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts[:-1], pts[1:]))
    pos = 0.0
    while pos < L:
        a = grow(pts, pos / total)[-1]
        b = grow(pts, min(L, pos + dash) / total)[-1]
        chalk(d, [a, b], col, 1.0, width, st)
        pos += gap


def code_box(d, xy, lines, k, col=None, size=30, st=S, hl=None):
    """A chalk panel holding a few lines of code (mono). hl = index of a line to highlight."""
    if k <= 0.01: return
    x0, y0, x1, y1 = xy
    sketch_box(d, xy, col or st.LINE, k, 16, 4, st=st)
    for i, ln in enumerate(lines):
        c = HI if hl == i else st.TXT
        write(d, (x0 + 30, y0 + 40 + i * (size + 16)), ln, size, c, (k - 0.25 - i * 0.08) / 0.5, "Regular", "lm", mono=True, st=st)


def cell_row(d, x, y, n, cw, ch, k, col, filled=None, st=S, fillcol=None, gap=0):
    """A row of n small boxes (bytes/numbers); filled = set of indices to shade."""
    if k <= 0.01: return
    for i in range(n):
        xx = x + i * (cw + gap)
        if filled and i in filled:
            d.rectangle((xx + 3, y + 3, xx + cw - 3, y + ch - 3), fill=st.fade(mix(st.BG, fillcol or col, 0.55), k))
        chalk(d, [(xx, y), (xx + cw, y), (xx + cw, y + ch), (xx, y + ch), (xx, y)], col, k, 3, st)


def stamp_small(d, c, txt, col, k, size=44, st=S):
    """A smaller verdict stamp for the scorecard."""
    verdict(d, c, txt, col, k, size, st)


# ======================================================================= hook + cover
def s_hook(d, t, dur):
    S.chrome(d, "", "", "Your processor can tick hundreds of times while it waits for one number from memory.", t, dur)
    k = A(t, dur, 0.0, 0.15)
    cpu_chip(d, 330, 470, 1.15, k)
    ram_stick(d, 1300, 560, 480, 150, A(t, dur, 0.05, 0.2), label="main memory")
    path = [(500, 470), (900, 470), (900, 630), (1290, 630)]
    dotted(d, path, S.DIM, A(t, dur, 0.12, 0.3))
    # a request travels out, the answer crawls back
    go = A(t, dur, 0.25, 0.45)
    back = A(t, dur, 0.5, 0.95)
    if 0.01 < go < 0.99: packet(d, *grow(path, go)[-1], CORE, 1.0)
    if back > 0.01: packet(d, *grow(list(reversed(path)), back)[-1], RAMC, 1.0)
    n = int(RAM_TICKS * clamp((t / dur - 0.25) / 0.7))
    kc = A(t, dur, 0.25, 0.3)
    sketch_box(d, (180, 250, 600, 330), HI, kc, 14, 4)
    write(d, (390, 290), f"waiting: {n} ticks", 40, HI, kc, "Bold", "mm")
    write(d, (1540, 360), "one number...", 40, S.TXT, A(t, dur, 0.3, 0.45), "Bold", "mm")
    write(d, (1540, 420), "hundreds of ticks", 40, BAD, A(t, dur, 0.55, 0.7), "Bold", "mm")
    S.pill(d, (1540, 790), "example: 4 GHz, 80 ns", 26, S.DIM, A(t, dur, 0.6, 0.72))


def s_cover(d, t, dur):
    S.chrome(d, "", "Three myths to test", "Memory is fast enough. Bigger cache is always better. Same work, same speed. True or false?", t, dur)
    myths = [("main memory is fast", "enough to keep up"), ("a bigger cache is", "always better"), ("same work means", "same speed")]
    for i, (a, b) in enumerate(myths):
        kk = A(t, dur, 0.08 + i * 0.2, 0.25 + i * 0.2)
        x = 130 + i * 570
        sketch_box(d, (x, 300, x + 520, 640), [CORE, L3C, HI][i], kk)
        write(d, (x + 40, 350), f"MYTH {i + 1}", 32, HI, (kk - 0.2) / 0.8, "Bold", "lm")
        write(d, (x + 260, 470), a, 38, S.TXT, (kk - 0.3) / 0.7, "Bold", "mm")
        write(d, (x + 260, 530), b, 38, S.TXT, (kk - 0.4) / 0.6, "Bold", "mm")
        write(d, (x + 260, 720), "true or false?", 30, S.DIM, A(t, dur, 0.75, 0.88), "Regular", "mm")


# ======================================================================= chapter 1: the gap (myth 1)
def s_m1_claim(d, t, dur):
    S.chrome(d, "STEP 1 · MYTH 1", "\"Memory is fast enough\"", "Memory moves tens of gigabytes a second. But that's bandwidth. What hurts is latency: the wait for each request.", t, dur)
    myth_card(d, (140, 260, 1000, 420), 1, "Main memory keeps up with the CPU", A(t, dur, 0.03, 0.18))
    # bandwidth: a wide pipe; latency: a long pipe
    kb = A(t, dur, 0.3, 0.45)
    write(d, (420, 500), "bandwidth", 40, OK, kb, "Bold", "mm")
    write(d, (420, 548), "how much flows per second", 28, S.DIM, kb, "Regular", "mm")
    sketch_box(d, (180, 590, 660, 790), OK, kb, 20, 5)
    for i in range(18):
        u = ((i / 18) + t * 0.35) % 1
        packet(d, 210 + 420 * u, 625 + (i % 5) * 36, OK, kb, r=10)
    kl = A(t, dur, 0.55, 0.7)
    write(d, (1290, 500), "latency", 40, BAD, kl, "Bold", "mm")
    write(d, (1290, 548), "how long ONE request takes", 28, S.DIM, kl, "Regular", "mm")
    sketch_box(d, (860, 660, 1720, 720), BAD, kl, 20, 5)
    u = (t * 0.12) % 1
    packet(d, 890 + 800 * u, 690, BAD, kl, r=14)
    write(d, (1290, 790), "this is the problem", 32, HI, A(t, dur, 0.78, 0.9), "Bold", "mm")


def s_ticks(d, t, dur):
    S.chrome(d, "STEP 1 · MYTH 1", "Count the ticks", f"At 4 GHz one tick is a quarter of a nanosecond. An example 80 ns memory trip is {RAM_TICKS} ticks.", t, dur)
    k = A(t, dur, 0.03, 0.18)
    write(d, (160, 300), "one clock tick at 4 GHz", 34, CORE, k, "Bold", "lm")
    chalk(d, [(160, 360), (176, 360), (176, 330), (180, 330), (180, 360), (196, 360)], CORE, k, 5)
    write(d, (230, 350), f"= {TICK_NS:.2f} ns", 34, CORE, k, "Bold", "lm")
    kr = A(t, dur, 0.25, 0.4)
    write(d, (160, 450), "one trip to main memory (example 80 ns)", 34, RAMC, kr, "Bold", "lm")
    # 320 ticks drawn as 8 rows of 40 small marks, filling in
    shown = int(RAM_TICKS * A(t, dur, 0.35, 0.8))
    for i in range(shown):
        r_, c_ = divmod(i, 40)
        x, y = 170 + c_ * 40, 510 + r_ * 38
        chalk(d, [(x, y + 26), (x, y), (x + 14, y), (x + 14, y + 26)], RAMC, 1.0, 3)
    kc = A(t, dur, 0.82, 0.92)
    S.pill(d, (1700, 450), f"{RAM_TICKS} ticks", 36, HI, kc)
    S.pill(d, (1700, 300), "typical: 50 to 100 ns", 24, S.DIM, A(t, dur, 0.3, 0.4))


def s_human(d, t, dur):
    S.chrome(d, "STEP 1 · MYTH 1", "If one tick took one second", f"Then the fastest cache answers in about {HIT} seconds. Main memory takes over five minutes. Every time.", t, dur)
    rows = [("one tick", "1 second", CORE, 1), ("fastest cache (L1)", f"about {HIT} seconds", L1C, HIT),
            ("main memory", f"{RAM_TICKS} s: over 5 minutes", RAMC, RAM_TICKS)]
    for i, (lab, val, col, v) in enumerate(rows):
        kk = A(t, dur, 0.06 + i * 0.22, 0.22 + i * 0.22)
        y = 340 + i * 150
        write(d, (560, y), lab, 38, col, kk, "Bold", "rm")
        L = 1100 * math.log10(1 + v) / math.log10(1 + RAM_TICKS)
        chalk(d, [(600, y), (600 + max(8, L) * clamp(kk), y)], col, 1.0 if kk > 0.01 else 0, 26)
        write(d, (600, y + 52), val, 30, col, (kk - 0.6) / 0.4, "Bold", "lm")
    # a little clock face that spins with time
    kc = A(t, dur, 0.55, 0.7)
    S.circle(d, (1680, 340), 70, None, S.TXT, 5, kc)
    a = -math.pi / 2 + t * 2.5
    chalk(d, [(1680, 340), (1680 + 55 * math.cos(a), 340 + 55 * math.sin(a))], HI, kc, 5)
    S.pill(d, (960, 820), "bars on a log scale", 24, S.DIM, A(t, dur, 0.8, 0.9))


def dram_cell(d, cx, cy, k, st=S, s=1.0):
    """1 transistor + 1 capacitor."""
    if k <= 0.01: return
    chalk(d, [(cx - 60 * s, cy - 60 * s), (cx + 60 * s, cy - 60 * s)], st.DIM, k, 4, st)          # word line
    chalk(d, [(cx - 80 * s, cy - 90 * s), (cx - 80 * s, cy + 90 * s)], st.DIM, k, 4, st)          # bit line
    sketch_box(d, (cx - 30 * s, cy - 30 * s, cx + 30 * s, cy + 10 * s), CORE, k, 6, 4, st=st)     # transistor
    chalk(d, [(cx, cy - 60 * s), (cx, cy - 30 * s)], st.DIM, k, 4, st)
    chalk(d, [(cx - 80 * s, cy - 10 * s), (cx - 30 * s, cy - 10 * s)], st.DIM, k, 4, st)
    chalk(d, [(cx + 30 * s, cy - 10 * s), (cx + 60 * s, cy - 10 * s), (cx + 60 * s, cy + 30 * s)], st.DIM, k, 4, st)
    chalk(d, [(cx + 30 * s, cy + 30 * s), (cx + 90 * s, cy + 30 * s)], RAMC, k, 6, st)             # capacitor plates
    chalk(d, [(cx + 30 * s, cy + 48 * s), (cx + 90 * s, cy + 48 * s)], RAMC, k, 6, st)


def s_why(d, t, dur):
    S.chrome(d, "STEP 1 · MYTH 1", "Why is memory slow?", "Main memory stores each bit as a tiny charge. A request leaves the chip, opens a row, and senses that charge.", t, dur)
    k = A(t, dur, 0.03, 0.2)
    sketch_box(d, (130, 260, 900, 800), RAMC, k, 20, 4)
    write(d, (515, 310), "DRAM: main memory", 36, RAMC, k, "Bold", "mm")
    dram_cell(d, 420, 470, A(t, dur, 0.1, 0.3), s=1.2)
    write(d, (515, 620), "1 transistor + 1 capacitor per bit", 28, S.TXT, A(t, dur, 0.25, 0.35), "Bold", "mm")
    write(d, (515, 670), "cheap and dense: billions of bits", 28, OK, A(t, dur, 0.3, 0.4), "Bold", "mm")
    write(d, (515, 730), "but off-chip, and slower to read", 28, BAD, A(t, dur, 0.35, 0.45), "Bold", "mm")
    ks = A(t, dur, 0.55, 0.72)
    sketch_box(d, (1020, 260, 1790, 800), L1C, ks, 20, 4)
    write(d, (1405, 310), "SRAM: cache", 36, L1C, ks, "Bold", "mm")
    for i in range(6):
        x = 1170 + (i % 3) * 160
        y = 400 + (i // 3) * 120
        sketch_box(d, (x, y, x + 110, y + 70), CORE, (ks - 0.1 * i / 6) / 0.9, 8, 4)
    write(d, (1405, 620), "about 6 transistors per bit", 28, S.TXT, A(t, dur, 0.68, 0.78), "Bold", "mm")
    write(d, (1405, 670), "very fast, right on the chip", 28, OK, A(t, dur, 0.72, 0.82), "Bold", "mm")
    write(d, (1405, 730), "but big and costly per bit", 28, BAD, A(t, dur, 0.76, 0.86), "Bold", "mm")


def s_wall(d, t, dur):
    S.chrome(d, "STEP 1 · MYTH 1", "The memory wall", "For decades, processors sped up far faster than memory delays shrank. The gap kept growing.", t, dur)
    k = A(t, dur, 0.03, 0.18)
    x0, y0, x1, y1 = 300, 280, 1500, 780
    chalk(d, [(x0, y0), (x0, y1), (x1, y1)], S.LINE, k, 5)
    write(d, (x1, y1 + 40), "years", 30, S.DIM, k, "Regular", "rm")
    write(d, (x0 - 20, y0), "speed", 30, S.DIM, k, "Regular", "rm")
    write(d, (x0 - 20, y0 + 40), "(log)", 26, S.DIM, k, "Regular", "rm")
    n = 40
    cpu = [(x0 + (x1 - x0) * i / n, y1 - 20 - 440 * (1 - math.exp(-3.2 * i / n)) / (1 - math.exp(-3.2))) for i in range(n + 1)]
    mem = [(x0 + (x1 - x0) * i / n, y1 - 20 - 70 * i / n) for i in range(n + 1)]
    kc = A(t, dur, 0.15, 0.5)
    km = A(t, dur, 0.3, 0.6)
    if kc > 0.99 and km > 0.99:
        kg = A(t, dur, 0.6, 0.75)
        poly = cpu + list(reversed(mem))
        d.polygon(poly, fill=S.fade(mix(S.BG, BAD, 0.22), kg))
        write(d, (1100, 560), "the gap", 44, BAD, kg, "Bold", "mm")
    chalk(d, cpu, CORE, kc, 7)
    chalk(d, mem, RAMC, km, 7)
    write(d, (x1 + 30, cpu[-1][1]), "processors", 34, CORE, (kc - 0.8) / 0.2, "Bold", "lm")
    write(d, (x1 + 30, mem[-1][1] - 20), "memory", 34, RAMC, (km - 0.8) / 0.2, "Bold", "lm")
    write(d, (x1 + 30, mem[-1][1] + 20), "(delay barely shrank)", 24, S.DIM, (km - 0.8) / 0.2, "Regular", "lm")
    S.pill(d, (900, 830), "illustrative, not to scale", 24, S.DIM, A(t, dur, 0.7, 0.8))


def s_m1_verdict(d, t, dur):
    S.chrome(d, "STEP 1 · MYTH 1", "Is memory fast enough?", "No. It moves plenty of data, but every new request costs hundreds of ticks. The processor needs help.", t, dur)
    verdict(d, (W // 2, 340), "FALSE", BAD, A(t, dur, 0.04, 0.16), 100)
    k = A(t, dur, 0.3, 0.45)
    sketch_box(d, (260, 500, 900, 700), OK, k)
    write(d, (580, 560), "bandwidth: lots", 40, OK, (k - 0.2) / 0.8, "Bold", "mm")
    write(d, (580, 630), "tens of GB per second", 30, S.DIM, (k - 0.4) / 0.6, "Regular", "mm")
    k2 = A(t, dur, 0.45, 0.6)
    sketch_box(d, (1020, 500, 1660, 700), BAD, k2)
    write(d, (1340, 560), "latency: long", 40, BAD, (k2 - 0.2) / 0.8, "Bold", "mm")
    write(d, (1340, 630), "hundreds of ticks per trip", 30, S.DIM, (k2 - 0.4) / 0.6, "Regular", "mm")


# ======================================================================= chapter 2: the cache
def s_desk(d, t, dur):
    S.chrome(d, "STEP 2 · THE CACHE", "A desk in a library", "The shelves hold everything, but they're far away. Keep the books you're using on your desk.", t, dur)
    k = A(t, dur, 0.03, 0.2)
    # shelves on the right
    for r in range(4):
        y = 300 + r * 120
        chalk(d, [(1220, y + 100), (1760, y + 100)], RAMC, k, 6)
        for j in range(14):
            bx = 1236 + j * 37
            hh = 70 + (j * 37 % 23)
            d.rectangle((bx, y + 100 - hh, bx + 26, y + 98), fill=S.fade(mix(S.BG, [CORE, L3C, HI, L1C][(j + r) % 4], 0.45), k))
    write(d, (1490, 270), "shelves = main memory", 32, RAMC, k, "Bold", "mm")
    # desk on the left with a few books
    kd = A(t, dur, 0.3, 0.45)
    chalk(d, [(180, 600), (720, 600)], L1C, kd, 8)
    chalk(d, [(220, 600), (220, 760)], L1C, kd, 6)
    chalk(d, [(680, 600), (680, 760)], L1C, kd, 6)
    for j, col in enumerate((CORE, HI, L3C)):
        d.rectangle((300 + j * 90, 540 - j * 10, 370 + j * 90, 596), fill=S.fade(mix(S.BG, col, 0.5), kd))
    write(d, (450, 810), "desk = cache", 34, L1C, kd, "Bold", "mm")
    kw = A(t, dur, 0.45, 0.65)
    dotted(d, [(760, 540), (1180, 540)], S.DIM, kw)
    write(d, (970, 490), "a long walk", 30, BAD, kw, "Bold", "mm")
    S.pill(d, (450, 330), "small, close, fast", 30, OK, A(t, dur, 0.68, 0.8))


def s_hitmiss(d, t, dur):
    S.chrome(d, "STEP 2 · THE CACHE", "Hit or miss", "The core checks the cache first. A hit takes a few ticks. A miss goes to memory, and a copy is kept.", t, dur)
    k = A(t, dur, 0.02, 0.15)
    cpu_chip(d, 230, 520, 0.8, k, "core")
    sketch_box(d, (520, 400, 900, 640), L1C, k, 16, 5)
    write(d, (710, 370), "cache", 34, L1C, k, "Bold", "mm")
    ram_stick(d, 1320, 470, 440, 130, k, label="main memory")
    held = ["A", "B", "C"]
    kx = A(t, dur, 0.55, 0.85)
    if kx > 0.6: held = held + ["X"]
    for i, s_ in enumerate(held):
        sketch_box(d, (550 + (i % 2) * 175, 430 + (i // 2) * 105, 700 + (i % 2) * 175, 510 + (i // 2) * 105),
                   HI if s_ == "X" else S.LINE, 1.0 if s_ != "X" else (kx - 0.6) / 0.4, 10, 3)
        write(d, (625 + (i % 2) * 175, 470 + (i // 2) * 105), s_, 34, HI if s_ == "X" else S.TXT, k, "Bold", "mm")
    # hit: ask for B
    kh = A(t, dur, 0.12, 0.35)
    chalk_arrow(d, (340, 470), (520, 470), CORE, kh, 5)
    write(d, (430, 300), "need B?", 30, CORE, kh, "Bold", "mm")
    write(d, (430, 340), "HIT: a few ticks", 30, OK, A(t, dur, 0.3, 0.4), "Bold", "mm")
    # miss: ask for X, goes to memory and back
    km = A(t, dur, 0.45, 0.58)
    chalk_arrow(d, (340, 580), (520, 580), CORE, km, 5)
    write(d, (430, 720), "need X?", 30, CORE, km, "Bold", "mm")
    write(d, (430, 760), "MISS: go to memory", 30, BAD, A(t, dur, 0.5, 0.6), "Bold", "mm")
    path = [(900, 600), (1110, 600), (1110, 540), (1310, 540)]
    dotted(d, path, BAD, A(t, dur, 0.55, 0.65))
    kb = A(t, dur, 0.62, 0.85)
    if 0.01 < kb < 0.99: packet(d, *grow(list(reversed(path)), kb)[-1], HI, 1.0)
    S.pill(d, (710, 820), "keep a copy for next time", 28, HI, A(t, dur, 0.85, 0.93))


def s_temporal(d, t, dur):
    S.chrome(d, "STEP 2 · THE CACHE", "Used once, used again soon", "Programs reuse the same data over and over: loop counters, running totals, the loop's own code.", t, dur)
    k = A(t, dur, 0.03, 0.2)
    code_box(d, (160, 290, 960, 600), ["total = 0", "for i in 0 .. 999:", "    total = total + a[i]", "print(total)"], k,
             hl=2 if A(t, dur, 0.3, 0.32) > 0.5 else None, size=34)
    kc = A(t, dur, 0.35, 0.5)
    # counters ticking: 'total' and 'i' read 1000 times
    n = int(1000 * A(t, dur, 0.35, 0.85))
    sketch_box(d, (1100, 290, 1760, 600), L1C, kc)
    write(d, (1430, 340), "kept in the cache:", 32, L1C, kc, "Bold", "mm")
    write(d, (1150, 420), "total", 34, HI, kc, "Bold", "lm", mono=True)
    write(d, (1150, 480), "i", 34, HI, kc, "Bold", "lm", mono=True)
    write(d, (1150, 540), "the loop's code", 34, HI, kc, "Bold", "lm")
    write(d, (1720, 450), f"used {n}x", 32, S.TXT, kc, "Bold", "rm")
    S.pill(d, (960, 730), "temporal locality: reused in time", 32, HI, A(t, dur, 0.75, 0.86))


def s_lines(d, t, dur):
    S.chrome(d, "STEP 2 · THE CACHE", "It grabs the neighbours too", f"Ask for one 4-byte number and the cache fetches a whole {LINE}-byte line: {PER_LINE} numbers at once.", t, dur)
    k = A(t, dur, 0.03, 0.18)
    write(d, (160, 290), "memory, as a long row of numbers", 30, S.DIM, k, "Regular", "lm")
    cw = 52
    cell_row(d, 160, 330, 32, cw, 60, k, S.LINE)
    kk = A(t, dur, 0.2, 0.3)
    cell_row(d, 160 + 3 * cw, 330, 1, cw, 60, kk, HI, filled={0}, fillcol=HI)
    write(d, (160 + 3.5 * cw, 430), "you asked for this one", 28, HI, kk, "Bold", "mm")
    kl = A(t, dur, 0.35, 0.55)
    if kl > 0.01:
        d.rectangle((160, 322, 160 + PER_LINE * cw, 398), outline=S.fade(L1C, kl), width=6)
        write(d, (160 + PER_LINE * cw / 2, 500), f"one cache line = {LINE} bytes = {PER_LINE} numbers", 32, L1C, kl, "Bold", "mm")
    kc = A(t, dur, 0.55, 0.75)
    chalk_arrow(d, (160 + PER_LINE * cw / 2, 540), (160 + PER_LINE * cw / 2, 620), L1C, kc, 5)
    cell_row(d, 160, 640, PER_LINE, cw, 60, kc, L1C, filled=set(range(PER_LINE)), fillcol=L1C)
    write(d, (160 + PER_LINE * cw + 40, 670), "in the cache now", 32, L1C, kc, "Bold", "lm")
    write(d, (160, 760), "the next 15 reads are hits", 32, OK, A(t, dur, 0.75, 0.85), "Bold", "lm")
    S.pill(d, (1500, 790), "spatial locality", 30, HI, A(t, dur, 0.8, 0.9))
    S.pill(d, (1600, 290), f"{LINE} bytes is typical", 24, S.DIM, A(t, dur, 0.5, 0.6))


def s_hitrate(d, t, dur):
    S.chrome(d, "STEP 2 · THE CACHE", "Every percent counts", f"Example: {HIT} ticks per hit, {MISS} per miss. At 95% hits the average is about {AVG95:.0f} ticks. At 99%, about {AVG99:.0f}.", t, dur)
    k = A(t, dur, 0.03, 0.2)
    sketch_box(d, (160, 270, 1760, 390), HI, k)
    write(d, (960, 330), "average  =  hit time  +  miss rate  ×  miss penalty", 44, S.TXT, (k - 0.2) / 0.8, "Bold", "mm")
    for i, (pct, avg, col) in enumerate(((95, AVG95, BAD), (99, AVG99, OK))):
        kk = A(t, dur, 0.3 + i * 0.25, 0.45 + i * 0.25)
        y = 500 + i * 150
        write(d, (180, y), f"{pct}% hits:", 38, col, kk, "Bold", "lm")
        write(d, (440, y), f"{HIT} + {(100 - pct) / 100:.2f} × {MISS}", 38, S.TXT, kk, "Bold", "lm", mono=False)
        write(d, (840, y), f"= about {avg:.0f} ticks", 38, col, (kk - 0.3) / 0.7, "Bold", "lm")
        L = 700 * avg / AVG95
        chalk(d, [(1200, y), (1200 + L * 0.7 * clamp((kk - 0.4) / 0.6), y)], col, 1.0 if kk > 0.4 else 0, 26)
    S.pill(d, (960, 800), "example numbers", 26, S.DIM, A(t, dur, 0.8, 0.9))


# ======================================================================= chapter 3: the ladder (myth 2)
def s_m2_claim(d, t, dur):
    S.chrome(d, "STEP 3 · MYTH 2", "\"Just make it huge\"", "A bigger memory is a slower memory: longer wires, more cells to choose between. Every hit would slow down.", t, dur)
    myth_card(d, (140, 260, 1000, 420), 2, "A bigger cache is always better", A(t, dur, 0.03, 0.18))
    for i, (sz, lab) in enumerate(((120, "small"), (300, "huge"))):
        kk = A(t, dur, 0.3 + i * 0.25, 0.45 + i * 0.25)
        cx = 520 + i * 760
        y0 = 500
        sketch_box(d, (cx - sz / 2, y0, cx + sz / 2, y0 + sz * 0.9), L1C if i == 0 else L3C, kk, 10, 4)
        for j in range(int(sz / 30)):
            chalk(d, [(cx - sz / 2 + 10, y0 + 15 + j * 25), (cx + sz / 2 - 10, y0 + 15 + j * 25)], S.DIM, kk * 0.8, 2)
        # signal path from the corner to the far side
        chalk_arrow(d, (cx - sz / 2 - 80, y0 + 20), (cx + sz / 2 - 10, y0 + sz * 0.9 - 15), HI, (kk - 0.4) / 0.6, 5)
        write(d, (cx + sz / 2 + 30, y0 + 40), lab, 36, S.TXT, kk, "Bold", "lm")
        write(d, (cx + sz / 2 + 30, y0 + 90), ["short trip", "long trip"][i], 30, [OK, BAD][i], (kk - 0.5) / 0.5, "Bold", "lm")


def s_ladder(d, t, dur):
    S.chrome(d, "STEP 3 · MYTH 2", "A ladder of caches", "Small and fast at the top, bigger and slower below. Each level catches most of what the one above misses.", t, dur)
    rows = [("L1", "tens of KB per core", "about 4 to 5 ticks", L1C, 260),
            ("L2", "hundreds of KB to a few MB", "about 10 to 20 ticks", L2C, 520),
            ("L3", "several to tens of MB, shared", "about 30 to 70 ticks", L3C, 820),
            ("main memory", "many GB", "hundreds of ticks", RAMC, 1160)]
    for i, (lab, size, lat, col, w) in enumerate(rows):
        kk = A(t, dur, 0.05 + i * 0.18, 0.2 + i * 0.18)
        y = 270 + i * 135
        x0 = 700 - w / 2
        sketch_box(d, (x0, y, x0 + w, y + 110), col, kk, 14, 5)
        write(d, (700, y + 55), lab, 38, col, (kk - 0.2) / 0.8, "Bold", "mm")
        write(d, (1320, y + 35), size, 30, S.TXT, (kk - 0.4) / 0.6, "Bold", "lm")
        write(d, (1320, y + 80), lat, 30, col, (kk - 0.5) / 0.5, "Bold", "lm")
    ka = A(t, dur, 0.85, 0.95)
    chalk_arrow(d, (110, 300), (110, 760), S.DIM, ka, 5)
    write(d, (140, 520), "bigger,", 28, S.DIM, ka, "Regular", "lm")
    write(d, (140, 560), "slower", 28, S.DIM, ka, "Regular", "lm")
    S.pill(d, (1580, 830), "typical desktop ranges", 24, S.DIM, A(t, dur, 0.75, 0.85))


def s_die(d, t, dur):
    S.chrome(d, "STEP 3 · MYTH 2", "Where they live on the chip", "Each core has its own L1 and L2. L1 is split: one for instructions, one for data. L3 is shared by all.", t, dur)
    k = A(t, dur, 0.03, 0.2)
    sketch_box(d, (160, 260, 1440, 840), S.LINE, k, 24, 6, fill=DARK)
    write(d, (1660, 300), "a typical chip (sketch)", 26, S.DIM, k, "Regular", "mm")
    for i in range(4):
        kk = A(t, dur, 0.1 + i * 0.08, 0.25 + i * 0.08)
        x = 200 + i * 310
        sketch_box(d, (x, 300, x + 280, 420), CORE, kk, 12, 4)
        write(d, (x + 140, 360), f"core {i + 1}", 32, CORE, kk, "Bold", "mm")
        sketch_box(d, (x, 430, x + 135, 500), L1C, (kk - 0.2) / 0.8, 10, 3)
        write(d, (x + 67, 465), "L1 i", 26, L1C, (kk - 0.3) / 0.7, "Bold", "mm")
        sketch_box(d, (x + 145, 430, x + 280, 500), L1C, (kk - 0.2) / 0.8, 10, 3)
        write(d, (x + 212, 465), "L1 d", 26, L1C, (kk - 0.3) / 0.7, "Bold", "mm")
        sketch_box(d, (x, 510, x + 280, 580), L2C, (kk - 0.3) / 0.7, 10, 3)
        write(d, (x + 140, 545), "L2", 28, L2C, (kk - 0.4) / 0.6, "Bold", "mm")
    k3 = A(t, dur, 0.5, 0.65)
    sketch_box(d, (200, 610, 1400, 720), L3C, k3, 14, 5)
    write(d, (800, 665), "L3: shared by every core", 34, L3C, k3, "Bold", "mm")
    km = A(t, dur, 0.65, 0.78)
    sketch_box(d, (560, 740, 1040, 820), S.DIM, km, 10, 3)
    write(d, (800, 780), "memory controller", 28, S.TXT, km, "Bold", "mm")
    chalk_arrow(d, (1040, 780), (1500, 780), RAMC, A(t, dur, 0.75, 0.85), 5)
    ram_stick(d, 1510, 700, 300, 110, A(t, dur, 0.78, 0.9), label="")
    write(d, (1660, 670), "main memory", 30, RAMC, A(t, dur, 0.8, 0.9), "Bold", "mm")
    write(d, (1660, 400), "instructions", 28, L1C, A(t, dur, 0.4, 0.5), "Bold", "mm")
    write(d, (1660, 440), "and data read", 28, L1C, A(t, dur, 0.4, 0.5), "Bold", "mm")
    write(d, (1660, 480), "at the same time", 28, L1C, A(t, dur, 0.4, 0.5), "Bold", "mm")


def s_m2_verdict(d, t, dur):
    S.chrome(d, "STEP 3 · MYTH 2", "Is bigger always better?", "Half true. More cache can help, especially with big data. But bigger is slower, so caches come in layers.", t, dur)
    verdict(d, (W // 2, 340), "HALF TRUE", HI, A(t, dur, 0.04, 0.16), 100)
    k = A(t, dur, 0.3, 0.45)
    sketch_box(d, (260, 500, 900, 700), OK, k)
    write(d, (580, 560), "more cache can help", 38, OK, (k - 0.2) / 0.8, "Bold", "mm")
    write(d, (580, 630), "if your data fits in it", 30, S.DIM, (k - 0.4) / 0.6, "Regular", "mm")
    k2 = A(t, dur, 0.45, 0.6)
    sketch_box(d, (1020, 500, 1660, 700), BAD, k2)
    write(d, (1340, 560), "but bigger is slower", 38, BAD, (k2 - 0.2) / 0.8, "Bold", "mm")
    write(d, (1340, 630), "so: a ladder of levels", 30, S.DIM, (k2 - 0.4) / 0.6, "Regular", "mm")


# ======================================================================= chapter 4: finding data
def addr_bar(d, x, y, k, st=S, hl=None):
    """A 32-bit address split into tag | set | offset (example widths)."""
    if k <= 0.01: return
    tag_bits = 32 - SET_BITS - OFF_BITS
    parts = [("tag", tag_bits, HI), ("set", SET_BITS, L2C), ("offset", OFF_BITS, L1C)]
    bw = 40
    xx = x
    for name, n, col in parts:
        w = n * bw
        sketch_box(d, (xx, y, xx + w - 6, y + 90), col, k, 10, 5, st=st)
        write(d, (xx + w / 2, y + 45), name, 34, col, (k - 0.3) / 0.7, "Bold", "mm", st=st)
        write(d, (xx + w / 2, y + 120), f"{n} bits", 26, S.DIM, (k - 0.4) / 0.6, "Regular", "mm", st=st)
        xx += w
    return xx


def s_address(d, t, dur):
    S.chrome(d, "STEP 4 · FINDING DATA", "Split the address", f"The lowest {OFF_BITS} bits pick a byte in the line. The next bits pick a set. The rest, the tag, says which memory it is.", t, dur)
    k = A(t, dur, 0.03, 0.2)
    write(d, (180, 300), "a 32-bit address (example)", 32, S.DIM, k, "Regular", "lm")
    x_end = addr_bar(d, 180, 340, k)
    roles = [("which piece of memory?", HI, 0.35), ("which set to look in?", L2C, 0.5), ("which byte in the line?", L1C, 0.65)]
    for i, (s_, col, a) in enumerate(roles):
        kk = A(t, dur, a, a + 0.12)
        write(d, (260, 560 + i * 70), "• " + s_, 36, col, kk, "Bold", "lm")
    S.pill(d, (1420, 770), f"{LINE}-byte lines: 2^{OFF_BITS} = {LINE}", 26, S.DIM, A(t, dur, 0.75, 0.85))


def s_ways(d, t, dur):
    S.chrome(d, "STEP 4 · FINDING DATA", "Look in one set, compare at once", f"Example: {CACHE_KB} KB, {WAYS} ways, {LINE}-byte lines = {SETS} sets. The set's {WAYS} tags are all checked at the same time.", t, dur)
    k = A(t, dur, 0.03, 0.18)
    # sets as rows, ways as columns
    x0, y0, cw, ch = 520, 270, 140, 46
    nrows = 9
    hit_row = 4
    for r in range(nrows):
        kr = (k - r * 0.03) / 0.7
        lab = f"set {r}" if r < nrows - 1 else f"... set {SETS - 1}"
        write(d, (x0 - 20, y0 + r * (ch + 10) + ch / 2), lab, 24, L2C if r == hit_row else S.DIM, kr, "Bold", "rm")
        for c in range(WAYS):
            col = S.LINE
            xx, yy = x0 + c * (cw + 8), y0 + r * (ch + 10)
            if r == hit_row and A(t, dur, 0.3, 0.4) > 0.5:
                col = L2C
            sketch_box(d, (xx, yy, xx + cw, yy + ch), col, kr, 6, 3)
    write(d, (x0 + WAYS * (cw + 8) + 16, y0 + ch / 2), f"<- {WAYS} ways ->", 28, S.DIM, k, "Bold", "lm")
    # set bits point at a row
    kp = A(t, dur, 0.25, 0.38)
    yrow = y0 + hit_row * (ch + 10) + ch / 2
    write(d, (230, 640), "set bits", 32, L2C, kp, "Bold", "mm")
    chalk_arrow(d, (230, 610), (370, yrow), L2C, kp, 5)
    # compare tags: all at once
    kc = A(t, dur, 0.45, 0.6)
    for c in range(WAYS):
        xx = x0 + c * (cw + 8) + cw / 2
        chalk(d, [(xx, yrow + ch / 2 + 6), (xx, yrow + ch / 2 + 20)], HI, kc, 3)
    match = 5
    km = A(t, dur, 0.62, 0.72)
    if km > 0.01:
        xx, yy = x0 + match * (cw + 8), y0 + hit_row * (ch + 10)
        d.rounded_rectangle((xx + 4, yy + 4, xx + cw - 4, yy + ch - 4), 6, fill=S.fade(mix(S.BG, OK, 0.6), km))
        write(d, (xx + cw / 2, yy + ch / 2), "match", 24, S.TXT, km, "Bold", "mm")
    write(d, (230, 720), "tag match", 32, OK, km, "Bold", "mm")
    write(d, (230, 765), "= HIT", 36, OK, km, "Bold", "mm")
    S.pill(d, (1150, 830), "no searching the whole cache", 28, HI, A(t, dur, 0.78, 0.88))


def s_evict(d, t, dur):
    S.chrome(d, "STEP 4 · FINDING DATA", "Full? Something has to go", "Evict the line unused for longest, or a good guess at it. If it was changed, write it back first.", t, dur)
    k = A(t, dur, 0.03, 0.18)
    x0, y, cw, ch = 300, 400, 150, 90
    ages = [2, 6, 1, 3, 7, 0, 5, 4]
    victim = ages.index(max(ages))
    out = A(t, dur, 0.45, 0.65)
    newin = A(t, dur, 0.65, 0.82)
    write(d, (x0 - 20, y + ch / 2), "one set:", 30, S.DIM, k, "Bold", "rm")
    for c in range(WAYS):
        xx = x0 + c * (cw + 10)
        yy = y
        col = S.LINE
        if c == victim:
            col = BAD if A(t, dur, 0.25, 0.35) > 0.5 else S.LINE
            yy = y + 260 * out
        sketch_box(d, (xx, yy, xx + cw, yy + ch), col, k, 8, 4)
        lab = f"used {ages[c]} ago" if ages[c] else "just used"
        write(d, (xx + cw / 2, yy + ch / 2), lab, 22, col if c == victim else S.TXT, (k - 0.3) / 0.7, "Bold", "mm")
        if c == victim and out > 0.01:
            write(d, (xx + cw / 2, yy + ch + 40), "changed: write back", 26, RAMC, out, "Bold", "mm")
    if newin > 0.01:
        xx = x0 + victim * (cw + 10)
        yy = y - 220 * (1 - newin)
        sketch_box(d, (xx, yy, xx + cw, yy + ch), OK, newin, 8, 4)
        write(d, (xx + cw / 2, yy + ch / 2), "new line", 24, OK, newin, "Bold", "mm")
    write(d, (x0 + victim * (cw + 10) + cw / 2, 300), "longest unused", 28, BAD, A(t, dur, 0.25, 0.35), "Bold", "mm")
    S.pill(d, (500, 820), "least recently used (or close)", 26, S.DIM, A(t, dur, 0.8, 0.9))


# ======================================================================= chapter 5: access order (myth 3)
def s_m3_claim(d, t, dur):
    S.chrome(d, "STEP 5 · MYTH 3", "\"Same work, same speed\"", "Two loops add up every number in the same big table. One walks along the rows, one walks down the columns.", t, dur)
    myth_card(d, (140, 260, 1000, 420), 3, "Same work means same speed", A(t, dur, 0.03, 0.18))
    code_box(d, (140, 470, 900, 690), ["for r in rows:", "    for c in cols:", "        sum += t[r][c]"], A(t, dur, 0.25, 0.42), OK, 32)
    write(d, (520, 730), "A: along the rows", 34, OK, A(t, dur, 0.35, 0.45), "Bold", "mm")
    code_box(d, (1020, 470, 1780, 690), ["for c in cols:", "    for r in rows:", "        sum += t[r][c]"], A(t, dur, 0.45, 0.62), BAD, 32)
    write(d, (1400, 730), "B: down the columns", 34, BAD, A(t, dur, 0.55, 0.65), "Bold", "mm")
    write(d, (1400, 330), "same additions,", 34, HI, A(t, dur, 0.7, 0.8), "Bold", "mm")
    write(d, (1400, 380), "same answer", 34, HI, A(t, dur, 0.72, 0.82), "Bold", "mm")


def s_layout(d, t, dur):
    S.chrome(d, "STEP 5 · MYTH 3", "Memory isn't a grid", "It's one long line of addresses. In C, a table is stored row after row, so row neighbours share cache lines.", t, dur)
    k = A(t, dur, 0.03, 0.2)
    rows_c = [CORE, HI, L3C, OK]
    gx, gy, cs = 220, 290, 60
    for r in range(4):
        for c in range(6):
            kk = (k - (r * 6 + c) * 0.01)
            d.rectangle((gx + c * cs + 3, gy + r * cs + 3, gx + (c + 1) * cs - 3, gy + (r + 1) * cs - 3), fill=S.fade(mix(S.BG, rows_c[r], 0.45), kk))
            chalk(d, [(gx + c * cs, gy + r * cs), (gx + (c + 1) * cs, gy + r * cs), (gx + (c + 1) * cs, gy + (r + 1) * cs), (gx + c * cs, gy + (r + 1) * cs), (gx + c * cs, gy + r * cs)], S.LINE, kk, 2)
    write(d, (gx + 3 * cs, gy - 30), "the table, as we picture it", 26, S.DIM, k, "Regular", "mm")
    # unrolled strip
    ks = A(t, dur, 0.3, 0.6)
    sx, sy, sw = 180, 640, 64
    for i in range(24):
        kk = (ks - i * 0.025) / 0.4
        r = i // 6
        if kk > 0.01:
            d.rectangle((sx + i * sw + 3, sy + 3, sx + (i + 1) * sw - 3, sy + 67), fill=S.fade(mix(S.BG, rows_c[r], 0.45), clamp(kk)))
            chalk(d, [(sx + i * sw, sy), (sx + (i + 1) * sw, sy), (sx + (i + 1) * sw, sy + 70), (sx + i * sw, sy + 70), (sx + i * sw, sy)], S.LINE, kk, 2)
    write(d, (sx, sy - 40), "the same table in memory: row 0, then row 1, then row 2...", 28, S.TXT, ks, "Bold", "lm")
    chalk_arrow(d, (gx + 6 * cs + 40, gy + 2 * cs), (900, 600), S.DIM, A(t, dur, 0.25, 0.4), 4)
    kc = A(t, dur, 0.65, 0.8)
    write(d, (1500, 330), "along a row:", 32, OK, kc, "Bold", "mm")
    write(d, (1500, 380), "side by side", 32, OK, kc, "Bold", "mm")
    write(d, (1500, 460), "down a column:", 32, BAD, A(t, dur, 0.75, 0.88), "Bold", "mm")
    write(d, (1500, 510), "a whole row apart", 32, BAD, A(t, dur, 0.75, 0.88), "Bold", "mm")
    S.pill(d, (960, 800), "row-major order: C and C++ (and NumPy by default)", 24, S.DIM, A(t, dur, 0.85, 0.93))


def walk_grid(d, gx, gy, cs, n, order, step, col, k, st=S):
    """An n x n grid; cells visited so far (by row or column order) are shaded; lines of 4 cells outlined."""
    if k <= 0.01: return 0
    misses = 0
    seen_lines = set()
    for idx in range(min(step, n * n)):
        r, c = (idx // n, idx % n) if order == "row" else (idx % n, idx // n)
        line_id = (r, c // 4)
        new = line_id not in seen_lines if order == "row" else True
        if new: misses += 1; seen_lines.add(line_id)
        d.rectangle((gx + c * cs + 3, gy + r * cs + 3, gx + (c + 1) * cs - 3, gy + (r + 1) * cs - 3),
                    fill=st.fade(mix(st.BG, BAD if new else OK, 0.55), k))
    for r in range(n):
        for c in range(n):
            d.rectangle((gx + c * cs, gy + r * cs, gx + (c + 1) * cs, gy + (r + 1) * cs), outline=st.fade(st.DIM, k * 0.6), width=1)
        for q in range(n // 4):
            chalk(d, [(gx + q * 4 * cs, gy + r * cs), (gx + (q + 1) * 4 * cs, gy + r * cs), (gx + (q + 1) * 4 * cs, gy + (r + 1) * cs),
                      (gx + q * 4 * cs, gy + (r + 1) * cs), (gx + q * 4 * cs, gy + r * cs)], st.LINE, k, 3, st)
    return misses


def s_walk(d, t, dur):
    S.chrome(d, "STEP 5 · MYTH 3", "Count the misses", f"Along a row, one miss brings in {PER_LINE} numbers you'll use next. Down a big table's columns, almost every read can miss.", t, dur)
    n, cs = 8, 52
    k = A(t, dur, 0.03, 0.18)
    step = int(n * n * A(t, dur, 0.2, 0.75))
    write(d, (420, 270), "A: along the rows", 36, OK, k, "Bold", "mm")
    m1 = walk_grid(d, 212, 310, cs, n, "row", step, OK, k)
    write(d, (1500, 270), "B: down the columns", 36, BAD, k, "Bold", "mm")
    m2 = walk_grid(d, 1292, 310, cs, n, "col", step, BAD, k)
    write(d, (420, 770), f"misses: {m1}", 40, OK, k, "Bold", "mm")
    write(d, (1500, 770), f"misses: {m2}", 40, BAD, k, "Bold", "mm")
    kk = A(t, dur, 0.3, 0.4)
    write(d, (960, 420), "outlined:", 28, S.DIM, kk, "Regular", "mm")
    write(d, (960, 460), "one cache line", 28, S.DIM, kk, "Regular", "mm")
    write(d, (960, 520), "(4 numbers here,", 26, S.DIM, kk, "Regular", "mm")
    write(d, (960, 556), f"{PER_LINE} in real life)", 26, S.DIM, kk, "Regular", "mm")
    S.pill(d, (960, 680), "big table: lines evicted", 24, S.DIM, A(t, dur, 0.6, 0.7))
    S.pill(d, (960, 730), "before B comes back", 24, S.DIM, A(t, dur, 0.6, 0.7))


def s_prefetch(d, t, dur):
    S.chrome(d, "STEP 5 · MYTH 3", "The prefetcher", "Hardware watches the pattern of misses. Spot a steady stride, and it fetches lines before they're asked for.", t, dur)
    k = A(t, dur, 0.03, 0.18)
    cw = 92
    x0, y = 160, 470
    for i in range(17):
        sketch_box(d, (x0 + i * cw, y, x0 + i * cw + cw - 10, y + 90), S.LINE, (k - i * 0.02) / 0.6, 8, 3)
    write(d, (x0, y - 50), "cache lines in memory", 28, S.DIM, k, "Regular", "lm")
    pos = A(t, dur, 0.15, 0.85) * 12
    cur = int(pos)
    for i in range(cur + 1):
        if i % 2 == 0:
            sketch_box(d, (x0 + i * cw, y, x0 + i * cw + cw - 10, y + 90), BAD if i < 4 else OK, 1.0, 8, 4)
    chalk_arrow(d, (x0 + cur * cw + cw / 2 - 5, y + 160), (x0 + cur * cw + cw / 2 - 5, y + 100), CORE, k, 5)
    write(d, (x0 + cur * cw + cw / 2 - 5, y + 185), "you", 28, CORE, k, "Bold", "mm")
    kp = A(t, dur, 0.35, 0.5)
    if kp > 0.01:
        for j in (2, 4):
            i = (cur // 2) * 2 + j
            if i < 17:
                xx = x0 + i * cw
                d.rounded_rectangle((xx + 6, y + 6, xx + cw - 16, y + 84), 6, fill=S.fade(mix(S.BG, HI, 0.5), kp))
        write(d, (1300, 340), "fetched early by the prefetcher", 32, HI, kp, "Bold", "mm")
    write(d, (400, 740), "first reads: misses", 32, BAD, A(t, dur, 0.2, 0.3), "Bold", "mm")
    write(d, (1300, 740), "pattern spotted: hits", 32, OK, A(t, dur, 0.5, 0.6), "Bold", "mm")
    S.pill(d, (960, 820), "here: every other line (a stride of 2)", 26, S.DIM, A(t, dur, 0.7, 0.8))


def s_chase(d, t, dur):
    S.chrome(d, "STEP 5 · MYTH 3", "Chasing pointers", "In a linked list, each item holds the address of the next. You can't know where to go until it arrives.", t, dur)
    k = A(t, dur, 0.03, 0.18)
    pts = [(260, 380), (1300, 700), (700, 300), (1600, 420), (460, 680), (1050, 520)]
    for i, (x, y) in enumerate(pts):
        kk = A(t, dur, 0.08 + i * 0.1, 0.18 + i * 0.1)
        sketch_box(d, (x - 90, y - 45, x + 90, y + 45), RAMC, kk, 10, 4)
        write(d, (x - 40, y), f"{i + 1}", 32, S.TXT, kk, "Bold", "mm")
        chalk(d, [(x + 10, y - 45), (x + 10, y + 45)], S.DIM, kk, 3)
        chalk_arrow(d, (x + 30, y), (x + 75, y), HI, kk, 4)
        if i + 1 < len(pts):
            nx, ny = pts[i + 1]
            chalk_arrow(d, (x + 90, y), (nx - 90 if nx > x else nx + 90, ny), HI, A(t, dur, 0.15 + i * 0.1, 0.24 + i * 0.1), 4)
    kw = A(t, dur, 0.7, 0.82)
    write(d, (W // 2, 810), "each step can be a full trip to memory", 36, BAD, kw, "Bold", "mm")
    S.pill(d, (1600, 820), "arrays: easy to prefetch", 26, OK, A(t, dur, 0.82, 0.92))


def s_m3_verdict(d, t, dur):
    S.chrome(d, "STEP 5 · MYTH 3", "Same work, same speed?", "False. On a big table, loop B can be several times slower than loop A, doing exactly the same additions.", t, dur)
    verdict(d, (W // 2, 340), "FALSE", BAD, A(t, dur, 0.04, 0.16), 100)
    for i, (lab, frac, col) in enumerate((("A: rows", 0.22, OK), ("B: columns", 1.0, BAD))):
        kk = A(t, dur, 0.3 + i * 0.2, 0.5 + i * 0.2)
        y = 530 + i * 120
        write(d, (520, y), lab, 40, col, kk, "Bold", "rm")
        chalk(d, [(560, y), (560 + 1000 * frac * clamp(kk), y)], col, 1.0 if kk > 0.01 else 0, 30)
    write(d, (1580, 530), "time", 30, S.DIM, A(t, dur, 0.4, 0.5), "Regular", "rm")
    S.pill(d, (960, 800), "illustrative: the real gap depends on the machine and table size", 24, S.DIM, A(t, dur, 0.75, 0.85))


# ======================================================================= chapter 6: many cores
def s_coherence(d, t, dur):
    S.chrome(d, "STEP 6 · MANY CORES", "Two copies, one truth", "If two cores hold the same line and one writes to it, the other copy is invalidated. No one reads stale data.", t, dur)
    k = A(t, dur, 0.03, 0.18)
    for i, x in enumerate((420, 1500)):
        cpu_chip(d, x, 380, 0.55, k, f"core {i + 1}")
        sketch_box(d, (x - 170, 520, x + 170, 640), L1C, k, 12, 4)
        write(d, (x, 495), "its own cache", 26, L1C, k, "Bold", "mm")
    kw = A(t, dur, 0.3, 0.42)
    inv = A(t, dur, 0.5, 0.62)
    write(d, (420, 580), "x = 7" if kw < 0.5 else "x = 9", 36, HI if kw >= 0.5 else S.TXT, k, "Bold", "mm", mono=True)
    write(d, (1500, 580), "x = 7", 36, S.DIM if inv > 0.5 else S.TXT, k, "Bold", "mm", mono=True)
    if inv > 0.01:
        cross(d, (1500, 580), 70, BAD, inv)
    write(d, (420, 700), "writes x = 9", 32, HI, kw, "Bold", "mm")
    chalk_arrow(d, (620, 580), (1300, 580), BAD, A(t, dur, 0.42, 0.52), 5)
    write(d, (960, 540), "\"invalidate your copy\"", 30, BAD, A(t, dur, 0.42, 0.52), "Bold", "mm")
    write(d, (1500, 700), "next read: fetch fresh", 32, OK, A(t, dur, 0.65, 0.76), "Bold", "mm")
    S.pill(d, (960, 810), "a cache coherence protocol (for example MESI)", 26, S.DIM, A(t, dur, 0.78, 0.88))


# ======================================================================= scorecard, recap, end
def s_score(d, t, dur):
    S.chrome(d, "", "Scorecard", "Memory fast enough? False. Bigger cache always better? Half true. Same work, same speed? False.", t, dur)
    rows = [("main memory is fast enough", "FALSE", BAD), ("a bigger cache is always better", "HALF TRUE", HI), ("same work means same speed", "FALSE", BAD)]
    for i, (s_, v, col) in enumerate(rows):
        kk = A(t, dur, 0.06 + i * 0.25, 0.2 + i * 0.25)
        y = 330 + i * 160
        sketch_box(d, (160, y - 60, 1760, y + 60), S.LINE, kk)
        write(d, (200, y), f"MYTH {i + 1}", 30, HI, kk, "Bold", "lm")
        write(d, (380, y), s_, 40, S.TXT, (kk - 0.2) / 0.8, "Bold", "lm")
        verdict(d, (1500, y), v, col, A(t, dur, 0.16 + i * 0.25, 0.26 + i * 0.25), 44)


def s_recap(d, t, dur):
    S.chrome(d, "RECAP", "How a cache feeds a processor", "Memory is far away. Keep recent data close, in lines. Stack fast levels on slow ones. And mind the order.", t, dur)
    rows = [("1", "main memory: hundreds of ticks away"), ("2", "cache keeps recent data close"),
            ("3", f"fetches {LINE}-byte lines: neighbours free"), ("4", "a ladder: L1, L2, L3, memory"),
            ("5", "address bits find data instantly"), ("6", "access order can change speed a lot")]
    for i, (n, s_) in enumerate(rows):
        kk = A(t, dur, 0.05 + i * 0.12, 0.15 + i * 0.12)
        col, row = i % 2, i // 2
        x, y = 140 + col * 830, 270 + row * 165
        sketch_box(d, (x, y, x + 800, y + 140), S.LINE, kk)
        write(d, (x + 40, y + 70), n, 56, HI, kk, "Bold", "lm")
        write(d, (x + 100, y + 70), s_, 32, S.TXT, (kk - 0.3) / 0.7, "Bold", "lm")


def s_end(d, t, dur):
    k = A(t, dur, 0.02, 0.14)
    write(d, (W // 2, 250), "NEXT EPISODE", 40, S.ACCENT, k, "Bold", "mm")
    write(d, (W // 2, 370), "How does a weather satellite", 80, S.TXT, A(t, dur, 0.08, 0.3), "Bold", "mm")
    write(d, (W // 2, 465), "see clouds at night?", 80, S.TXT, A(t, dur, 0.18, 0.4), "Bold", "mm")
    ke = A(t, dur, 0.4, 0.55)
    # a sketched planet with a satellite and a cloud
    pts = [(W / 2 + 120 * math.cos(a), 700 + 120 * math.sin(a)) for a in [i * 2 * math.pi / 40 for i in range(41)]]
    chalk(d, pts, OK, ke, 5)
    sketch_box(d, (1180, 560, 1260, 610), S.ACCENT, ke, 8, 4)
    chalk(d, [(1140, 585), (1180, 585)], S.ACCENT, ke, 4)
    chalk(d, [(1260, 585), (1300, 585)], S.ACCENT, ke, 4)
    for cx, cy, r in ((910, 660, 26), (945, 645, 32), (985, 662, 24)):
        S.circle(d, (cx, cy), r, None, S.TXT, 4, ke)
    write(d, (W // 2, 880), "Subscribe so you don't miss it", 40, S.DIM, A(t, dur, 0.6, 0.75), "Regular", "mm")


# ======================================================================= scenes + narration
SCENES = [
    ("01_hook", s_hook, 12), ("02_cover", s_cover, 12),
    ("03_m1_claim", s_m1_claim, 14), ("04_ticks", s_ticks, 14), ("05_human", s_human, 14), ("06_why", s_why, 16),
    ("07_wall", s_wall, 14), ("08_m1_verdict", s_m1_verdict, 12),
    ("09_desk", s_desk, 14), ("10_hitmiss", s_hitmiss, 16), ("11_temporal", s_temporal, 14), ("12_lines", s_lines, 16),
    ("13_hitrate", s_hitrate, 16),
    ("14_m2_claim", s_m2_claim, 14), ("15_ladder", s_ladder, 18), ("16_die", s_die, 16), ("17_m2_verdict", s_m2_verdict, 12),
    ("18_address", s_address, 14), ("19_ways", s_ways, 16), ("20_evict", s_evict, 14),
    ("21_m3_claim", s_m3_claim, 14), ("22_layout", s_layout, 14), ("23_walk", s_walk, 16), ("24_prefetch", s_prefetch, 14),
    ("25_chase", s_chase, 14), ("26_m3_verdict", s_m3_verdict, 12),
    ("27_coherence", s_coherence, 14),
    ("28_score", s_score, 10), ("29_recap", s_recap, 14), ("30_end", s_end, 8),
]

NARRATION = {
 "01_hook": "Your processor can tick hundreds of times while it waits for just one number to arrive from main memory. Hundreds. So how does it ever get anything done? The answer is a tiny, fast memory most people never think about: the cache.",
 "02_cover": "Right. Let's test three things people often believe. One: main memory is fast enough to keep up with the processor. Two: a bigger cache is always better. And three: if two programs do the same work, they take the same time. True, or false?",
 "03_m1_claim": "Myth one sounds reasonable. Modern memory can move tens of gigabytes every second. But that's bandwidth: how much flows once it's going. The real problem is latency: how long one single request takes, from asking, to getting the answer.",
 "04_ticks": f"At four gigahertz, one clock tick lasts a quarter of a nanosecond. A trip to main memory typically takes somewhere around fifty to a hundred nanoseconds. Take eighty as an example. That's {RAM_TICKS} ticks of waiting, for one number.",
 "05_human": "Let's make that human. If one clock tick took one second, reading from the processor's fastest cache would take about four seconds. But fetching from main memory would take over five minutes. Every single time.",
 "06_why": "So why is memory so slow? Main memory is DRAM. Each bit is a tiny capacitor and one transistor, which packs billions of bits in cheaply. But a request has to leave the processor chip, open a row of cells, and sense tiny charges. The cache uses SRAM instead: about six transistors per bit. Much faster, but far bigger and costlier per bit.",
 "07_wall": "And the gap grew. For decades, processors got faster far more quickly than memory delays shrank. Engineers call it the memory wall. Without a trick, a modern processor would spend most of its time just waiting.",
 "08_m1_verdict": "So, myth one: is main memory fast enough to keep up? False. It moves plenty of data, but every new request costs hundreds of ticks. The processor needs something much closer.",
 "09_desk": "Step two: the cache. Think of a library. The shelves hold everything, but walking to them takes ages. So you keep the books you're using on your desk. A cache is that desk: a small, fast memory, built right onto the processor chip.",
 "10_hitmiss": "Every time the core needs data, it checks the cache first. If the data is there, that's a hit, and it arrives in a few ticks. If not, it's a miss. The request goes out to main memory, and when the data comes back, a copy is kept in the cache, for next time.",
 "11_temporal": "Why does keeping copies work so well? Because programs are predictable. They reuse the same data again and again: a loop counter, a running total, the loop's own instructions. Use something once, and you'll probably use it again soon. That's called temporal locality.",
 "12_lines": f"And programs use neighbours. So the cache never fetches just the one number you asked for. It fetches a whole block, called a cache line, typically {LINE} bytes. Read one four-byte number, and the next fifteen come along for free. That's spatial locality.",
 "13_hitrate": f"And the hit rate matters enormously. Here's an example: {HIT} ticks for a hit, {MISS} for a miss. With ninety-five percent hits, the average access takes about {AVG95:.0f} ticks. Push that to ninety-nine percent, and the average drops to about {AVG99:.0f}. Every percent counts.",
 "14_m2_claim": "Myth two. If caches are so good, why not make one huge cache? Here's the catch: a bigger memory is a slower memory. Signals travel along longer wires, and there are more cells to choose between. A huge cache would make every single hit slower.",
 "15_ladder": "So processors use a ladder of caches. Level one is tiny, tens of kilobytes per core, and answers in about four or five ticks. Level two is bigger, hundreds of kilobytes to a few megabytes, at roughly ten to twenty. Level three is several to tens of megabytes, at about thirty to seventy. Then, main memory.",
 "16_die": "On a typical chip, each core has its own level one and level two. Level one is usually split in two: one part for instructions, one for data, so both can be read at once. Level three is shared by all the cores, and behind it sits the memory controller.",
 "17_m2_verdict": "So, myth two: is a bigger cache always better? Half true. More cache can help, especially when your data only just fits. But bigger is slower. That's why caches come in layers.",
 "18_address": "Step four: how does a cache find anything so fast? It splits the address into three parts. The lowest six bits pick a byte inside the sixty-four-byte line. The next bits pick a set: a small group of slots. And the rest, the tag, says which piece of memory it is.",
 "19_ways": f"Here's an example: a {CACHE_KB} kilobyte cache with {WAYS} ways has {SETS} sets. The set bits point straight at one set, and all {WAYS} tags in it are compared at the same time. A match is a hit. No searching through the whole cache.",
 "20_evict": "When a new line arrives and its set is full, something has to go. Usually the cache evicts the line that's gone unused the longest, or a good guess at it. And if that line was changed, it's written back to the next level first.",
 "21_m3_claim": "Myth three: if two programs do the same work, they take the same time. Here are two loops. Both add up every number in the same big table. Same numbers, same additions, same answer. Loop A goes along the rows. Loop B goes down the columns.",
 "22_layout": "But memory isn't a grid. It's one long line of addresses. In C, a table is stored row after row. So numbers along a row sit side by side, sharing cache lines. Numbers down a column are a whole row apart.",
 "23_walk": "Now count the misses. Along a row, each miss brings in a whole line of numbers you're about to use. Down the columns, every step lands in a different line. And in a big table, those lines get evicted before you come back for their neighbours. Almost every read can miss.",
 "24_prefetch": "Processors fight back with a prefetcher. It watches the pattern of misses. When it spots a steady stride, it starts fetching lines before they're even asked for. Simple, regular patterns get a lot of help.",
 "25_chase": "But some patterns can't be predicted. In a linked list, each item holds the address of the next one, scattered around memory. The processor can't know where to go next until the current item arrives. So every step can be a full trip to memory.",
 "26_m3_verdict": "So, myth three: same work, same speed? False. On a big table, loop B can be several times slower than loop A, while doing exactly the same additions. The order you touch memory really matters.",
 "27_coherence": "One last twist. Each core has its own private caches. So what if two cores hold copies of the same line, and one of them changes it? A coherence protocol keeps them honest. Before a core writes, the other copies are invalidated, so nobody reads stale data.",
 "28_score": "Here's the scorecard. Main memory is fast enough? False. A bigger cache is always better? Half true. Same work, same speed? False.",
 "29_recap": "Right, let's recap. Main memory is hundreds of ticks away. A cache keeps recent data close, and fetches whole lines, so neighbours come free. Small, fast caches sit on top of bigger, slower ones. Address bits find data instantly. And the order you access memory can change the speed a lot.",
 "30_end": "Next episode: how does a weather satellite see clouds at night? Thanks for watching, and subscribe, so you don't miss it.",
}
OUTPUT = "cpu_cache_ep41_narrated.mp4"


def render(name, fn, dur): S.render_to("ep41", name, fn, dur)


if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(S.preview("ep41", SCENES))
