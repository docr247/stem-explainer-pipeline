"""Tech 101, episode 26: How does a QR code store information (and still work when it's scratched)?  (chalk style, deep-dive format)

Take one real code apart: a version 2, level H QR code holding the text "TECH 101".
1 the fixed patterns (finders and their 1:1:3:1:1 rhythm, quiet zone, modules and versions, timing,
alignment, format strips), 2 text to bits (modes, header, character pairs, terminator and filler bytes),
3 spare bytes (Reed-Solomon, the four levels, interleaving), 4 placing and masking (zigzag, why masks,
the eight masks), 5 the scan (finding, straightening, decoding) and 6 real life (logos, limits, it's just text).

The matrices below are the real code, generated with the `qrcode` library (version 2, level H, mask 1) and
checked with OpenCV's QR decoder, including the worn and logo variants shown on screen, which still
decode to "TECH 101". The 'too much damage' and 'finder covered' variants really do fail to decode.
"""
import math, sys, random
import style
from style import clamp, ease, prog, grow, mix
from ep4 import A, lerp, write, sketch_box, node, cross, tick, dots
from ep20 import chalk, chalk_arrow, wave, baseline

S = style.get("chalk")
W, H, FPS = S.W, S.H, S.FPS
VOICE, SPEED, LANG = S.VOICE, S.SPEED, S.LANG

HI = S.HILITE          # highlights
FIND = S.ACCENT        # finder patterns
TIME = S.GOOD          # timing patterns
ALIGN = S.EXTRA        # alignment pattern
FMT = S.BAD            # format information
OK = S.GOOD
CARD = (236, 234, 222)  # the printed code: dark modules on a light card
INK = (30, 40, 36)

# ======================================================================= the real code
N = 25
_F = ("1111111140000000011111111111111114000000001111111111111111400000000111111111111111140000000011111111"
      "1111111140000000011111111111111114000000001111111111111111400000000111111111111111122222222211111111"
      "1111111140000000011111111444444244000000004444444400000020000000000000000000000002000000000000000000"
      "0000000200000000000000000000000020000000000000000000000002000000000000000000000000200000000000000000"
      "0000000200000000000000000000000020000000003333300001111111150000000333330000111111114000000033333000"
      "0111111114000000033333000011111111400000003333300001111111140000000000000000111111114000000000000000"
      "0111111114000000000000000011111111400000000000000001111111140000000000000000")
_U = ("1111111000001011001111111100000101110000100100000110111010101100110010111011011101011111110101011101"
      "1011101011010010101011101100000101011000000100000111111110101010101011111110000000000110101100000000"
      "0010011111001011010111110111111001010000100011011011010111100101101000111101100110101111001110110100"
      "1100101110011101100101010000100001001101001000101100000111110001101111010100001010111101010001001001"
      "0010101100011110111110000000000001100001010001001011111110111110101010100101000001011111101100010000"
      "1011101001101101111110010101110100110001011100010010111010110000111001100001000001001110101000010001"
      "1111111000010010010110000")
FUNC = [[int(_F[r * N + c]) for c in range(N)] for r in range(N)]   # 0 data, 1 finder+separator, 2 timing, 3 alignment, 4 format, 5 dark module
RAW = [[int(_U[r * N + c]) for c in range(N)] for r in range(N)]   # before masking

MASKS = [lambda i, j: (i + j) % 2 == 0, lambda i, j: i % 2 == 0, lambda i, j: j % 3 == 0,
         lambda i, j: (i + j) % 3 == 0, lambda i, j: (i // 2 + j // 3) % 2 == 0,
         lambda i, j: (i * j) % 2 + (i * j) % 3 == 0, lambda i, j: ((i * j) % 2 + (i * j) % 3) % 2 == 0,
         lambda i, j: ((i + j) % 2 + (i * j) % 3) % 2 == 0]


def masked(m, k):
    """Apply mask k to the data area (format strips are left as stored in the real mask-1 code)."""
    return [[m[r][c] ^ (1 if FUNC[r][c] == 0 and MASKS[k](r, c) else 0) for c in range(N)] for r in range(N)]


QR = masked(RAW, 1)   # the printed code


def zigzag():
    order, col, up = [], N - 1, True
    while col > 0:
        if col == 6: col -= 1
        for r in (range(N - 1, -1, -1) if up else range(N)):
            for c in (col, col - 1):
                if FUNC[r][c] == 0: order.append((r, c))
        up, col = not up, col - 2
    return order


ORDER = zigzag()      # 359 data modules = 44 codewords x 8 bits + 7 remainder bits
CW_OF = {rc: i // 8 for i, rc in enumerate(ORDER)}
SCRATCH = {(r, c) for r in range(9, 17) for c in range(9, 16)}            # decodes
LOGO = {(r, c) for r in range(9, 16) for c in range(9, 16)}               # decodes
TOO_MUCH = {(r, c) for r in range(9, 25) for c in range(9, 16) if FUNC[r][c] == 0}   # 112 data modules, 18 codewords hit: does NOT decode

ALNUM = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ $%*+-./:"
CODEWORDS = [32, 69, 39, 69, 185, 84, 0, 128, 236, 17, 236, 17, 236, 17, 236, 17]


# ======================================================================= drawing helpers
def qr(d, x, y, cell, k=1.0, m=None, quiet=1.0, reveal=1.0, damage=(), dim=None, tint=None, card=True, st=S):
    """Draw the code with its top-left module at (x, y). reveal = fraction of rows drawn (top-down).
    dim = set of function types to fade (e.g. {0} fades the data area); tint = {(r, c): colour}."""
    if k <= 0.01: return
    m = m or QR
    q = quiet * cell
    if card:
        d.rectangle([x - q, y - q, x + N * cell + q, y + N * cell + q], fill=st.fade(CARD, k))
    rows = int(math.ceil(N * clamp(reveal)))
    for r in range(rows):
        for c in range(N):
            if (r, c) in damage: continue
            col = None
            if tint and (r, c) in tint: col = tint[(r, c)] if m[r][c] else mix(CARD, tint[(r, c)], 0.35)
            elif m[r][c]: col = INK
            if col is None: continue
            if dim and FUNC[r][c] in dim: col = mix(CARD, col, 0.22)
            d.rectangle([x + c * cell, y + r * cell, x + (c + 1) * cell - 1, y + (r + 1) * cell - 1], fill=st.fade(col, k))
    for (r, c) in damage:   # worn patch: card colour with a scuffed edge
        d.rectangle([x + c * cell, y + r * cell, x + (c + 1) * cell - 1, y + (r + 1) * cell - 1], fill=st.fade(mix(CARD, (200, 196, 180), 0.5), k))


def mod_box(d, x, y, cell, r0, c0, r1, c1, col, k, width=5, pad=4):
    """Chalk outline round modules r0..r1, c0..c1 (inclusive)."""
    if k <= 0.01: return
    S.line(d, [(x + c0 * cell - pad, y + r0 * cell - pad), (x + (c1 + 1) * cell + pad, y + r0 * cell - pad),
               (x + (c1 + 1) * cell + pad, y + (r1 + 1) * cell + pad), (x + c0 * cell - pad, y + (r1 + 1) * cell + pad)],
           col, width, k, closed=True)


def tints(kind, col):
    return {(r, c): col for r in range(N) for c in range(N) if FUNC[r][c] == kind}


def phone(d, cx, cy, w, h, k, st=S):
    """A generic phone outline (no brand)."""
    if k <= 0.01: return
    sketch_box(d, (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2), st.LINE, k, 34, 6, fill=mix(st.BG, (0, 0, 0), 0.25), st=st)
    chalk(d, [(cx - 30, cy - h / 2 + 26), (cx + 30, cy - h / 2 + 26)], st.DIM, k, 5, st)


def corners(d, x0, y0, x1, y1, col, k, L=40, width=6, st=S):
    """Viewfinder corner brackets."""
    for (x, y, sx, sy) in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
        chalk(d, [(x + sx * L, y), (x, y), (x, y + sy * L)], col, k, width, st)


def finder(d, cx, cy, s, k, col=INK, st=S, card=True):
    """One finder pattern, 7 modules of size s, centred at (cx, cy)."""
    if k <= 0.01: return
    h = 3.5 * s
    if card: d.rectangle([cx - h - s, cy - h - s, cx + h + s, cy + h + s], fill=st.fade(CARD, k))
    d.rectangle([cx - h, cy - h, cx + h, cy + h], fill=st.fade(col, k))
    d.rectangle([cx - h + s, cy - h + s, cx + h - s, cy + h - s], fill=st.fade(CARD, k))
    d.rectangle([cx - 1.5 * s, cy - 1.5 * s, cx + 1.5 * s, cy + 1.5 * s], fill=st.fade(col, k))


def bitstr(d, x, y, bits, size, col, k, gap=0, st=S):
    write(d, (x, y), bits, size, col, k, "Bold", "lm", mono=True, st=st)


def tilted(pts_fn, cx, cy, ang, sx=1.0, sy=1.0):
    ca, sa = math.cos(ang), math.sin(ang)
    return lambda u, v: (cx + (u * sx) * ca - (v * sy) * sa, cy + (u * sx) * sa + (v * sy) * ca)


# ======================================================================= hook + cover
def s_hook(d, t, dur):
    S.chrome(d, "", "", "A QR code with a chunk worn away still scans. Let's find out why.", t, dur)
    k = A(t, dur, 0.0, 0.12)
    cell = 22
    x, y = 200, 260
    dmg = set(SCRATCH) if A(t, dur, 0.18, 0.26) > 0.5 else set()
    qr(d, x, y, cell, k, damage=dmg, quiet=1.5)
    ks = A(t, dur, 0.36, 0.48)
    corners(d, x - 50, y - 50, x + N * cell + 50, y + N * cell + 50, FIND, ks)
    if 0.01 < ks < 1:
        yy = y + N * cell * ks
        chalk(d, [(x - 40, yy), (x + N * cell + 40, yy)], FIND, 1, 4)
    kr = A(t, dur, 0.5, 0.6)
    write(d, (1340, 330), "worn away...", 60, S.BAD, A(t, dur, 0.2, 0.3), "Bold", "mm")
    sketch_box(d, (1080, 430, 1620, 590), OK, kr)
    write(d, (1350, 510), "TECH 101", 76, OK, (kr - 0.3) / 0.7, "Bold", "mm", mono=True)
    tick(d, (1700, 505), 34, OK, A(t, dur, 0.6, 0.66))
    write(d, (1350, 680), "...still reads perfectly", 48, S.TXT, A(t, dur, 0.64, 0.74), "Bold", "mm")
    S.pill(d, (1350, 790), "decoded on the phone: no internet needed", 26, S.DIM, A(t, dur, 0.76, 0.84))


def s_cover(d, t, dur):
    S.chrome(d, "", "Taking one QR code apart", "The patterns. Text to bits. Spare bytes. Place and mask. The scan. Real life.", t, dur)
    steps = [("1", "the patterns"), ("2", "text to bits"), ("3", "spare bytes"),
             ("4", "place and mask"), ("5", "the scan"), ("6", "real life")]
    k0 = A(t, dur, 0.0, 0.25)
    write(d, (W // 2, 290), "QR = Quick Response · Japan, 1994 · first used to track car parts", 34, S.DIM, k0, "Regular", "mm")
    for i, (n, s) in enumerate(steps):
        kk = A(t, dur, 0.25 + i * 0.1, 0.35 + i * 0.1)
        col, row = i % 3, i // 3
        x, y = 170 + col * 540, 360 + row * 250
        sketch_box(d, (x, y, x + 480, y + 200), HI if i == 2 else S.LINE, kk)
        write(d, (x + 40, y + 70), n, 64, HI, kk, "Bold", "lm")
        write(d, (x + 110, y + 100), s, 40, S.TXT, (kk - 0.3) / 0.7, "Bold", "lm")


# ======================================================================= chapter 1: the patterns
QX, QY, QC = 170, 290, 21   # standard placement of the code on the left


def s_squares(d, t, dur):
    S.chrome(d, "STEP 1 · THE PATTERNS", "Three squares in the corners", "Finder patterns: a dark square, in a light ring, in a dark ring. The fourth corner has none, on purpose.", t, dur)
    k = A(t, dur, 0.0, 0.1)
    kf = A(t, dur, 0.15, 0.3)
    qr(d, QX, QY, QC, k, dim={0, 2, 3, 4, 5} if kf > 0.5 else None)
    for (r0, c0) in ((0, 0), (0, 18), (18, 0)):
        mod_box(d, QX, QY, QC, r0, c0, r0 + 6, c0 + 6, FIND, kf, 6, 8)
    ke = A(t, dur, 0.6, 0.7)
    S.circle(d, (QX + 21.5 * QC, QY + 21.5 * QC), 4.6 * QC, None, HI, 5, ke)
    write(d, (QX + 21.5 * QC, QY + 21.5 * QC), "?", 80, HI, ke, "Bold", "mm")
    finder(d, 1240, 540, 34, A(t, dur, 0.3, 0.42))
    labels = [(380, "dark square", "3 x 3"), (520, "light ring", "1 wide"), (660, "dark ring", "1 wide")]
    for i, (yy, a, b) in enumerate(labels):
        kk = A(t, dur, 0.4 + i * 0.07, 0.48 + i * 0.07)
        target = (1240, 540) if i == 0 else ((1240 + 3 * 34 - 17, 540 - 40) if i == 1 else (1240 + 3.5 * 34 - 17, 540 + 60))
        chalk_arrow(d, (1600, yy), (target[0] + 30, target[1]), S.LINE, kk, 4)
        write(d, (1620, yy - 18), a, 34, FIND, kk, "Bold", "lm")
        write(d, (1620, yy + 22), b, 28, S.DIM, kk, "Regular", "lm")


def s_ratio(d, t, dur):
    S.chrome(d, "STEP 1 · THE PATTERNS", "The 1 : 1 : 3 : 1 : 1 rhythm", "Any line through the middle crosses dark, light, dark, light, dark in widths 1, 1, 3, 1, 1, at any angle and any size.", t, dur)
    k = A(t, dur, 0.0, 0.1)
    cx, cy, s = 520, 540, 46
    finder(d, cx, cy, s, k)
    # rotating scan line through the centre
    ang = [0.0, math.pi / 2, 0.5, -0.3][min(3, int(A(t, dur, 0.2, 0.9) * 4))] if t / dur > 0.2 else 0.0
    kl = A(t, dur, 0.12, 0.2)
    L = 3.5 * s / max(abs(math.cos(ang)), abs(math.sin(ang)))
    a = (cx - (L + 40) * math.cos(ang), cy - (L + 40) * math.sin(ang))
    b = (cx + (L + 40) * math.cos(ang), cy + (L + 40) * math.sin(ang))
    chalk(d, [a, b], HI, kl, 5)
    # the bar read along the line (always 1:1:3:1:1)
    kb = A(t, dur, 0.22, 0.34)
    bx, by, u = 980, 470, 110
    widths = [1, 1, 3, 1, 1]
    x = bx
    for i, wdt in enumerate(widths):
        col = INK if i % 2 == 0 else CARD
        kk = clamp(kb * 5 - i)
        d.rectangle([x, by, x + wdt * u - 2, by + 110], fill=S.fade(col, kk))
        write(d, (x + wdt * u / 2, by + 160), str(wdt), 50, HI, kk, "Bold", "mm")
        x += wdt * u
    write(d, (bx + 3.5 * u, by - 50), "what the scan line crosses", 32, S.TXT, kb, "Bold", "mm")
    kc = A(t, dur, 0.45, 0.6)
    write(d, (bx + 3.5 * u, 760), "same rhythm: across, down,", 34, S.DIM, kc, "Regular", "mm")
    write(d, (bx + 3.5 * u, 805), "at an angle, big or small", 34, S.DIM, (kc - 0.2) / 0.8, "Regular", "mm")


def s_quiet(d, t, dur):
    S.chrome(d, "STEP 1 · THE PATTERNS", "A blank border, and a missing corner", "A quiet zone 4 modules wide keeps the code apart from nearby print. The empty corner shows which way round it is.", t, dur)
    k = A(t, dur, 0.0, 0.1)
    cell = 15
    x, y = 260, 400
    # busy printed surroundings
    rnd = random.Random(5)
    kq = A(t, dur, 0.05, 0.2)
    d.rectangle([x - 9 * cell, y - 5 * cell, x + 34 * cell, y + 30 * cell], fill=S.fade(mix(CARD, INK, 0.08), k))
    for i in range(70):
        px, py = rnd.uniform(x - 8 * cell, x + 31 * cell), rnd.uniform(y - 4.6 * cell, y + 29.3 * cell)
        if x - 4 * cell - 10 < px < x + 29 * cell + 10 and y - 4 * cell - 10 < py < y + 29 * cell + 10: continue
        d.rectangle([px, py, px + rnd.uniform(20, 60), py + 8], fill=S.fade(mix(CARD, INK, 0.5), k))
    qr(d, x, y, cell, k, quiet=4)
    kz = A(t, dur, 0.15, 0.3)
    S.line(d, [(x - 4 * cell, y - 4 * cell), (x + 29 * cell, y - 4 * cell), (x + 29 * cell, y + 29 * cell), (x - 4 * cell, y + 29 * cell)], HI, 5, kz, closed=True)
    write(d, (x + 12.5 * cell, y - 5 * cell - 30), "quiet zone: 4 modules", 32, HI, kz, "Bold", "mm")
    # rotated copies: the empty corner always tells which way is up
    ko = A(t, dur, 0.5, 0.62)
    for i, rot in enumerate((1, 2)):
        kk = A(t, dur, 0.5 + i * 0.12, 0.6 + i * 0.12)
        m = QR
        for _ in range(rot): m = [list(rr) for rr in zip(*m[::-1])]
        ox, oy, cc = 1060 + i * 400, 400, 12
        d.rectangle([ox - cc, oy - cc, ox + 26 * cc, oy + 26 * cc], fill=S.fade(CARD, kk))
        for r in range(N):
            for c in range(N):
                if m[r][c]: d.rectangle([ox + c * cc, oy + r * cc, ox + (c + 1) * cc - 1, oy + (r + 1) * cc - 1], fill=S.fade(INK, kk))
        # the corner with no finder
        er, ec = {1: (18, 0), 2: (0, 0)}[rot]
        S.circle(d, (ox + (ec + 3.5) * cc, oy + (er + 3.5) * cc), 4.5 * cc, None, HI, 4, kk)
        write(d, (ox + 12.5 * cc, oy + 26 * cc + 50), ["turned", "upside down"][i], 32, S.TXT, kk, "Bold", "mm")
    write(d, (1460, 840), "the empty corner gives it away", 34, HI, A(t, dur, 0.75, 0.85), "Bold", "mm")


def s_grid(d, t, dur):
    S.chrome(d, "STEP 1 · THE PATTERNS", "Modules and versions", "Each module is one bit: dark = 1, light = 0. Version 1 is 21 x 21, and each version adds 4, up to 177 x 177.", t, dur)
    k = A(t, dur, 0.0, 0.1)
    # zoom: a few modules with bits
    kz = A(t, dur, 0.05, 0.25)
    bx, by, s = 160, 330, 84
    for r in range(4):
        for c in range(4):
            v = QR[10 + r][12 + c]
            d.rectangle([bx + c * s, by + r * s, bx + (c + 1) * s - 3, by + (r + 1) * s - 3], fill=S.fade(INK if v else CARD, kz))
            write(d, (bx + c * s + s / 2, by + r * s + s / 2), str(v), 40, HI if v else mix(CARD, INK, 0.7), clamp(kz * 1.5 - 0.5), "Bold", "mm", mono=True)
    write(d, (bx + 2 * s, by + 4 * s + 50), "one module = one bit", 34, S.TXT, kz, "Bold", "mm")
    # versions
    vers = [(1, 21), (2, 25), (3, 29), (40, 177)]
    x = 700
    for i, (v, n) in enumerate(vers):
        kk = A(t, dur, 0.3 + i * 0.12, 0.42 + i * 0.12)
        side = {21: 150, 25: 178, 29: 206, 177: 330}[n]
        y0 = 720 - side
        d.rectangle([x, y0, x + side, 720], fill=S.fade(CARD, kk))
        step = side / n
        if n < 100:
            for j in range(n + 1):
                d.line([x + j * step, y0, x + j * step, 720], fill=S.fade(mix(CARD, INK, 0.25), kk), width=1)
                d.line([x, y0 + j * step, x + side, y0 + j * step], fill=S.fade(mix(CARD, INK, 0.25), kk), width=1)
        else:
            for j in range(0, n + 1, 4):
                d.line([x + j * step, y0, x + j * step, 720], fill=S.fade(mix(CARD, INK, 0.18), kk), width=1)
                d.line([x, y0 + j * step, x + side, y0 + j * step], fill=S.fade(mix(CARD, INK, 0.18), kk), width=1)
        for (fr, fc) in ((0, 0), (0, n - 7), (n - 7, 0)):
            d.rectangle([x + fc * step, y0 + fr * step, x + (fc + 7) * step, y0 + (fr + 7) * step], fill=S.fade(INK, kk))
            d.rectangle([x + (fc + 1) * step, y0 + (fr + 1) * step, x + (fc + 6) * step, y0 + (fr + 6) * step], fill=S.fade(CARD, kk))
            d.rectangle([x + (fc + 2) * step, y0 + (fr + 2) * step, x + (fc + 5) * step, y0 + (fr + 5) * step], fill=S.fade(INK, kk))
        col = HI if v == 2 else S.TXT
        write(d, (x + side / 2, 770), f"version {v}", 32, col, kk, "Bold", "mm")
        write(d, (x + side / 2, 815), f"{n} x {n}", 30, S.DIM, kk, "Regular", "mm")
        if v == 3:
            write(d, (x + side + 55, 640), "...", 50, S.DIM, kk, "Bold", "mm")
            x += 110
        x += side + 50
    S.pill(d, (1070, 300), "ours: version 2", 30, HI, A(t, dur, 0.42, 0.5))


def s_timing(d, t, dur):
    S.chrome(d, "STEP 1 · THE PATTERNS", "A ruler, and a tilt-fixer", "Timing patterns mark where every row and column sits. The alignment pattern helps fix curves and tilt.", t, dur)
    k = A(t, dur, 0.0, 0.1)
    kt = A(t, dur, 0.12, 0.3)
    ka = A(t, dur, 0.5, 0.62)
    tint = {}
    if kt > 0.3: tint.update(tints(2, TIME))
    if ka > 0.3: tint.update(tints(3, ALIGN))
    qr(d, QX, QY, QC, k, dim={0, 4, 5} if kt > 0.3 else None, tint=tint)
    mod_box(d, QX, QY, QC, 6, 8, 6, 16, TIME, kt, 4, 6)
    mod_box(d, QX, QY, QC, 8, 6, 16, 6, TIME, kt, 4, 6)
    mod_box(d, QX, QY, QC, 16, 16, 20, 20, ALIGN, ka, 5, 6)
    kk = A(t, dur, 0.25, 0.4)
    sketch_box(d, (900, 300, 1780, 520), TIME, kk)
    write(d, (940, 350), "timing patterns", 40, TIME, kk, "Bold", "lm")
    write(d, (940, 410), "dark, light, dark, light...", 32, S.TXT, (kk - 0.2) / 0.8, "Regular", "lm")
    write(d, (940, 460), "a ruler for rows and columns", 32, S.TXT, (kk - 0.35) / 0.65, "Regular", "lm")
    for i in range(9):
        d.rectangle([1480 + i * 30, 352, 1480 + i * 30 + 28, 380], fill=S.fade(INK if i % 2 == 0 else CARD, kk))
    kb = A(t, dur, 0.55, 0.7)
    sketch_box(d, (900, 580, 1780, 820), ALIGN, kb)
    write(d, (940, 630), "alignment pattern", 40, ALIGN, kb, "Bold", "lm")
    write(d, (940, 690), "5 x 5, from version 2 up", 32, S.TXT, (kb - 0.2) / 0.8, "Regular", "lm")
    write(d, (940, 740), "corrects curves and tilt", 32, S.TXT, (kb - 0.35) / 0.65, "Regular", "lm")
    s = 22
    ax, ay = 1600, 650
    d.rectangle([ax, ay, ax + 5 * s, ay + 5 * s], fill=S.fade(INK, kb))
    d.rectangle([ax + s, ay + s, ax + 4 * s, ay + 4 * s], fill=S.fade(CARD, kb))
    d.rectangle([ax + 2 * s, ay + 2 * s, ax + 3 * s, ay + 3 * s], fill=S.fade(INK, kb))


def s_format(d, t, dur):
    S.chrome(d, "STEP 1 · THE PATTERNS", "Two strips of settings", "The format information: 15 bits giving the error-correction level and the mask, stored twice. The rest is data.", t, dur)
    k = A(t, dur, 0.0, 0.1)
    kf = A(t, dur, 0.12, 0.3)
    kd = A(t, dur, 0.7, 0.82)
    tint = tints(4, FMT) if kf > 0.3 else {}
    if kd > 0.3: tint = {(r, c): HI for r in range(N) for c in range(N) if FUNC[r][c] == 0}
    qr(d, QX, QY, QC, k, dim={0, 1, 2, 3, 5} if 0.3 < kf and kd <= 0.3 else None, tint=tint)
    for box in ((8, 0, 8, 8), (0, 8, 7, 8), (8, 17, 8, 24), (18, 8, 24, 8)):
        mod_box(d, QX, QY, QC, *box, FMT, kf * (1 - kd), 4, 5)
    kk = A(t, dur, 0.3, 0.45)
    sketch_box(d, (900, 300, 1780, 640), FMT, kk)
    write(d, (940, 350), "format information: 15 bits", 40, FMT, kk, "Bold", "lm")
    rows = [("2 bits", "error-correction level"), ("3 bits", "which mask"), ("10 bits", "its own error correction")]
    for i, (a, b) in enumerate(rows):
        kr = A(t, dur, 0.38 + i * 0.07, 0.46 + i * 0.07)
        write(d, (950, 425 + i * 60), a, 34, HI, kr, "Bold", "lm")
        write(d, (1120, 425 + i * 60), b, 34, S.TXT, kr, "Regular", "lm")
    write(d, (940, 605), "stored twice", 34, FMT, A(t, dur, 0.6, 0.68), "Bold", "lm")
    kb = A(t, dur, 0.72, 0.84)
    sketch_box(d, (900, 690, 1780, 830), HI, kb)
    write(d, (1340, 735), "everything else: 359 modules", 36, HI, kb, "Bold", "mm")
    write(d, (1340, 785), "for the data and the spare bytes", 32, S.TXT, (kb - 0.3) / 0.7, "Regular", "mm")


# ======================================================================= chapter 2: text to bits
def s_modes(d, t, dur):
    S.chrome(d, "STEP 2 · TEXT TO BITS", "Four ways to pack characters", "Numeric: 3 digits in 10 bits. Alphanumeric: 2 characters in 11 bits. Byte: 8 bits each. Kanji: 13 bits each.", t, dur)
    rows = [("numeric", "0-9", "3 digits in 10 bits", "0001"),
            ("alphanumeric", "0-9  A-Z  space  $ % * + - . / :", "2 characters in 11 bits", "0010"),
            ("byte", "any byte (most web links)", "1 character: 8 bits", "0100"),
            ("kanji", "Japanese characters", "1 character: 13 bits", "1000")]
    for i, (name, chars, rate, ind) in enumerate(rows):
        kk = A(t, dur, 0.05 + i * 0.16, 0.18 + i * 0.16)
        y = 270 + i * 150
        sketch_box(d, (140, y, 1780, y + 125), HI if i == 1 else S.LINE, kk)
        write(d, (180, y + 45), name, 42, HI if i == 1 else S.TXT, kk, "Bold", "lm")
        write(d, (180, y + 92), chars, 28, S.DIM, (kk - 0.2) / 0.8, "Regular", "lm")
        write(d, (1000, y + 62), rate, 38, S.TXT, (kk - 0.3) / 0.7, "Bold", "lm")
        write(d, (1610, y + 62), ind, 34, S.ACCENT, (kk - 0.4) / 0.6, "Bold", "lm", mono=True)
    write(d, (1660, 252), "mode", 26, S.ACCENT, A(t, dur, 0.1, 0.2), "Regular", "mm")


def s_header(d, t, dur):
    S.chrome(d, "STEP 2 · TEXT TO BITS", "Our message: TECH 101", "8 characters, all alphanumeric. The stream starts with a mode (0010) and a count (8, in 9 bits).", t, dur)
    k = A(t, dur, 0.02, 0.15)
    msg = "TECH 101"
    for i, ch in enumerate(msg):
        kk = A(t, dur, 0.02 + i * 0.03, 0.08 + i * 0.03)
        x = 360 + i * 150
        sketch_box(d, (x, 290, x + 125, 420), S.LINE, kk)
        write(d, (x + 62, 355), "␣" if ch == " " else ch, 70, S.TXT, kk, "Bold", "mm", mono=True)
    write(d, (W // 2, 460), "space counts as a character", 28, S.DIM, A(t, dur, 0.25, 0.32), "Regular", "mm")
    k1 = A(t, dur, 0.35, 0.48)
    sketch_box(d, (360, 540, 860, 760), S.ACCENT, k1)
    write(d, (610, 590), "mode", 36, S.ACCENT, k1, "Bold", "mm")
    write(d, (610, 665), "0010", 64, S.TXT, (k1 - 0.3) / 0.7, "Bold", "mm", mono=True)
    write(d, (610, 725), "= alphanumeric", 28, S.DIM, (k1 - 0.5) / 0.5, "Regular", "mm")
    k2 = A(t, dur, 0.5, 0.63)
    sketch_box(d, (920, 540, 1560, 760), HI, k2)
    write(d, (1240, 590), "character count", 36, HI, k2, "Bold", "mm")
    write(d, (1240, 665), "000001000", 64, S.TXT, (k2 - 0.3) / 0.7, "Bold", "mm", mono=True)
    write(d, (1240, 725), "= 8, in 9 bits", 28, S.DIM, (k2 - 0.5) / 0.5, "Regular", "mm")
    chalk_arrow(d, (1580, 650), (1720, 650), S.LINE, A(t, dur, 0.68, 0.76), 5)
    write(d, (1760, 650), "...", 60, S.TXT, A(t, dur, 0.74, 0.8), "Bold", "mm")


def s_pairs(d, t, dur):
    S.chrome(d, "STEP 2 · TEXT TO BITS", "Two characters, one number", "T = 29, E = 14.  29 x 45 + 14 = 1319, which fits in 11 bits. Four pairs make 44 bits.", t, dur)
    k = A(t, dur, 0.02, 0.15)
    write(d, (360, 330), "T", 90, S.TXT, k, "Bold", "mm", mono=True)
    write(d, (520, 330), "E", 90, S.TXT, k, "Bold", "mm", mono=True)
    kv = A(t, dur, 0.12, 0.24)
    write(d, (360, 420), "29", 50, HI, kv, "Bold", "mm")
    write(d, (520, 420), "14", 50, HI, kv, "Bold", "mm")
    write(d, (440, 490), "(its place in the 45-character list)", 24, S.DIM, kv, "Regular", "mm")
    km = A(t, dur, 0.26, 0.38)
    write(d, (760, 380), "29 x 45 + 14 = 1319", 56, S.TXT, km, "Bold", "lm")
    kb = A(t, dur, 0.4, 0.52)
    write(d, (760, 470), "= 10100100111", 56, S.ACCENT, kb, "Bold", "lm", mono=True)
    write(d, (1170, 530), "11 bits", 30, S.DIM, kb, "Regular", "mm")
    pairs = [("TE", 29 * 45 + 14), ("CH", 12 * 45 + 17), ("␣1", 36 * 45 + 1), ("01", 0 * 45 + 1)]
    for i, (p, v) in enumerate(pairs):
        kk = A(t, dur, 0.55 + i * 0.08, 0.63 + i * 0.08)
        x = 170 + i * 410
        sketch_box(d, (x, 600, x + 380, 790), HI if i == 0 else S.LINE, kk)
        write(d, (x + 190, 645), f"{p}  →  {v}", 38, S.TXT, kk, "Bold", "mm", mono=True)
        write(d, (x + 190, 735), format(v, "011b"), 38, S.ACCENT, (kk - 0.3) / 0.7, "Bold", "mm", mono=True)


def s_pad(d, t, dur):
    S.chrome(d, "STEP 2 · TEXT TO BITS", "Chopped into bytes, then topped up", "57 bits, an end marker, then 8-bit codewords. Spare room is filled with the bytes 236 and 17, repeating.", t, dur)
    k = A(t, dur, 0.02, 0.14)
    parts = [("0010", S.ACCENT, 4), ("000001000", HI, 9), ("44 data bits", S.TXT, 44), ("0000", S.DIM, 4), ("000", S.DIM, 3)]
    x = 160
    labels = ["mode", "count", "the characters", "end", "fill byte"]
    for i, (s, col, n) in enumerate(parts):
        kk = A(t, dur, 0.02 + i * 0.08, 0.1 + i * 0.08)
        w = max(n * 18, S.textlen(d, s, 32, "Bold", n < 40) + 40)
        sketch_box(d, (x, 300, x + w, 400), col, kk)
        write(d, (x + w / 2, 350), s, 32 if n < 40 else 34, col, kk, "Bold", "mm", mono=n < 40)
        write(d, (x + w / 2, 440), labels[i], 26, S.DIM, kk, "Regular", "mm")
        x += w + 16
    write(d, (x + 60, 350), "= 64 bits", 34, S.TXT, A(t, dur, 0.42, 0.48), "Bold", "lm")
    # sixteen data codewords
    write(d, (160, 520), "16 data codewords (8 bits each):", 34, S.TXT, A(t, dur, 0.45, 0.52), "Bold", "lm")
    for i, v in enumerate(CODEWORDS):
        kk = A(t, dur, 0.5 + i * 0.025, 0.56 + i * 0.025)
        x = 160 + (i % 8) * 205
        y = 570 + (i // 8) * 120
        col = S.TXT if i < 8 else HI
        sketch_box(d, (x, y, x + 180, y + 95), col, kk)
        write(d, (x + 90, y + 48), str(v), 44, col, kk, "Bold", "mm", mono=True)
    S.pill(d, (1560, 520), "filler: 236, 17, 236, 17...", 26, HI, A(t, dur, 0.85, 0.92))


# ======================================================================= chapter 3: spare bytes
def cw_row(d, x, y, n, w, h, gap, col, k, label_from=None, st=S, broken=()):
    for i in range(n):
        kk = clamp(k * n - i * 0.6) if k < 1 else 1
        bx = x + i * (w + gap)
        sketch_box(d, (bx, y, bx + w, y + h), col, kk, 8, 3, st=st)
        if i in broken: cross(d, (bx + w / 2, y + h / 2), w * 0.3, S.BAD, kk, st)


def s_ecidea(d, t, dur):
    S.chrome(d, "STEP 3 · SPARE BYTES", "16 data bytes, 28 spares", "Reed–Solomon coding works out 28 extra codewords from the 16 data codewords: 44 in total.", t, dur)
    k1 = A(t, dur, 0.05, 0.25)
    write(d, (160, 340), "data: 16", 40, S.TXT, k1, "Bold", "lm")
    cw_row(d, 160, 380, 16, 80, 80, 14, S.TXT, k1)
    k2 = A(t, dur, 0.3, 0.6)
    write(d, (160, 540), "spare (error correction): 28", 40, HI, k2, "Bold", "lm")
    cw_row(d, 160, 580, 14, 80, 80, 14, HI, k2)
    cw_row(d, 160, 680, 14, 80, 80, 14, HI, k2)
    kb = A(t, dur, 0.4, 0.55)
    sketch_box(d, (1560, 560, 1800, 780), S.LINE, kb)
    write(d, (1680, 620), "Reed–", 38, S.TXT, kb, "Bold", "mm")
    write(d, (1680, 670), "Solomon", 38, S.TXT, kb, "Bold", "mm")
    chalk_arrow(d, (1680, 480), (1680, 552), S.LINE, kb, 4)
    write(d, (W // 2, 840), "44 codewords: well over half are spares", 38, HI, A(t, dur, 0.7, 0.82), "Bold", "mm")


def s_rs(d, t, dur):
    S.chrome(d, "STEP 3 · SPARE BYTES", "Why spares can repair damage", "Two points fix a line. Send four points on it: one damaged point won't fit, so it can be found and fixed.", t, dur)
    k = A(t, dur, 0.02, 0.12)
    ox, oy = 200, 820
    chalk_arrow(d, (ox, oy), (ox + 820, oy), S.DIM, k, 4)
    chalk_arrow(d, (ox, oy), (ox, 300), S.DIM, k, 4)
    f = lambda x: oy - 80 - 0.55 * (x - ox)
    pts = [ox + 120, ox + 300, ox + 480, ox + 660]
    kp = A(t, dur, 0.1, 0.25)
    for i, px in enumerate(pts[:2]):
        S.circle(d, (px, f(px)), 16, S.TXT, None, 4, kp)
    kl = A(t, dur, 0.22, 0.34)
    chalk(d, [(ox + 40, f(ox + 40)), (ox + 760, f(ox + 760))], S.ACCENT, kl, 4)
    k2 = A(t, dur, 0.34, 0.44)
    for px in pts[2:]:
        S.circle(d, (px, f(px)), 16, HI, None, 4, k2)
    kd = A(t, dur, 0.5, 0.58)
    kfix = A(t, dur, 0.72, 0.82)
    bad = pts[2]
    by = f(bad) - 140 * kd * (1 - kfix)
    if kd > 0.01:
        d.ellipse([bad - 18, f(bad) - 18, bad + 18, f(bad) + 18], fill=S.fade(S.BG, kd * (1 - kfix)))
        S.circle(d, (bad, by), 16, S.BAD if kfix < 0.5 else HI, None, 4, 1)
        if kfix < 0.9: write(d, (bad + 40, by - 20), "damaged!", 32, S.BAD, kd * (1 - kfix), "Bold", "lm")
    tick(d, (bad + 60, f(bad) - 50), 22, OK, A(t, dur, 0.8, 0.86))
    rows = [("2 points", "the message"), ("+ 2 more", "the spares"), ("1 off the line", "found and fixed")]
    for i, (a, b) in enumerate(rows):
        kk = A(t, dur, [0.15, 0.4, 0.65][i], [0.25, 0.5, 0.75][i])
        write(d, (1160, 380 + i * 130), a, 40, [S.TXT, HI, S.BAD][i], kk, "Bold", "lm")
        write(d, (1160, 430 + i * 130), b, 32, S.DIM, kk, "Regular", "lm")
    S.pill(d, (1440, 800), "Reed–Solomon: curves and bytes, same idea", 26, S.ACCENT, A(t, dur, 0.86, 0.94))


def s_levels(d, t, dur):
    S.chrome(d, "STEP 3 · SPARE BYTES", "Four levels of protection", "L, M, Q and H can restore roughly 7, 15, 25 and 30% of the codewords. More spares means less room for data.", t, dur)
    lv = [("L", 7), ("M", 15), ("Q", 25), ("H", 30)]
    base = 790
    for i, (n, p) in enumerate(lv):
        kk = A(t, dur, 0.05 + i * 0.12, 0.17 + i * 0.12)
        x = 230 + i * 300
        hgt = p * 14 * kk
        col = HI if n == "H" else S.ACCENT
        sketch_box(d, (x, base - max(8, hgt), x + 170, base), col, kk, 10, 4, fill=mix(S.BG, col, 0.25))
        write(d, (x + 85, base + 50), n, 56, col, kk, "Bold", "mm")
        write(d, (x + 85, base - hgt - 40), f"~{p}%", 40, S.TXT, kk, "Bold", "mm")
    chalk(d, [(200, base), (1380, base)], S.LINE, A(t, dur, 0.02, 0.12), 4)
    kv = A(t, dur, 0.6, 0.72)
    sketch_box(d, (1300, 300, 1800, 560), S.LINE, kv)
    write(d, (1550, 345), "version 1 holds", 32, S.TXT, kv, "Bold", "mm")
    write(d, (1550, 400), "level L: 17 bytes", 32, S.ACCENT, (kv - 0.2) / 0.8, "Bold", "mm")
    write(d, (1550, 450), "level H: 7 bytes", 32, HI, (kv - 0.35) / 0.65, "Bold", "mm")
    write(d, (1550, 510), "same size, less room", 28, S.DIM, (kv - 0.5) / 0.5, "Regular", "mm")
    S.pill(d, (1550, 640), "ours: level H", 30, HI, A(t, dur, 0.8, 0.88))


def s_interleave(d, t, dur):
    S.chrome(d, "STEP 3 · SPARE BYTES", "Shuffle the blocks", "Bigger codes split codewords into blocks and interleave them, so one scratch hits a little of each block.", t, dur)
    cols = [S.ACCENT, HI, S.EXTRA]
    names = ["block A", "block B", "block C"]
    k1 = A(t, dur, 0.04, 0.25)
    for b in range(3):
        y = 290 + b * 90
        write(d, (160, y + 35), names[b], 32, cols[b], k1, "Bold", "lm")
        for i in range(6):
            kk = clamp(k1 * 8 - i - b)
            sketch_box(d, (340 + i * 80, y, 340 + i * 80 + 66, y + 66), cols[b], kk, 8, 3)
    k2 = A(t, dur, 0.3, 0.55)
    chalk_arrow(d, (930, 380), (1040, 380), S.TXT, k2, 6)
    write(d, (160, 640), "as stored:", 32, S.TXT, k2, "Bold", "lm")
    for i in range(18):
        kk = clamp(k2 * 18 - i * 0.8)
        x = 340 + i * 76
        sketch_box(d, (x, 610, x + 64, 674), cols[i % 3], kk, 8, 3)
    ks = A(t, dur, 0.62, 0.72)
    if ks > 0.01:
        sx0 = 340 + 6 * 76 - 10
        S.line(d, [(sx0, 590), (sx0 + 3 * 76 + 6, 700)], S.BAD, 10, ks)
        for i in range(6, 9):
            cross(d, (340 + i * 76 + 32, 642), 16, S.BAD, ks)
    kr = A(t, dur, 0.75, 0.88)
    write(d, (W // 2, 790), "3 damaged codewords = just 1 in each block: easy to fix", 38, OK, kr, "Bold", "mm")
    S.pill(d, (1500, 320), "our small code: just one block", 26, S.DIM, A(t, dur, 0.15, 0.25))


# ======================================================================= chapter 4: place and mask
def s_zigzag(d, t, dur):
    S.chrome(d, "STEP 4 · PLACE AND MASK", "Snaking up from the corner", "Bits start bottom right and snake up and down in columns two modules wide, around the fixed patterns.", t, dur)
    k = A(t, dur, 0.0, 0.08)
    cell = 22
    x, y = 170, 285
    kz = A(t, dur, 0.1, 0.85)
    n = int(len(ORDER) * kz)
    pal = [S.ACCENT, HI, S.GOOD, S.EXTRA, S.BAD, S.BLUE]
    tint = {}
    for i, rc in enumerate(ORDER[:n]):
        tint[rc] = pal[(i // 8) % len(pal)]
    m = [[RAW[r][c] if FUNC[r][c] else (RAW[r][c] if (r, c) in tint else 0) for c in range(N)] for r in range(N)]
    qr(d, x, y, cell, k, m=m, tint=tint, dim={1, 2, 3, 4, 5})
    if n > 1:
        pts = [(x + c * cell + cell / 2, y + r * cell + cell / 2) for (r, c) in ORDER[:min(n, 120)]]
        S.line(d, pts, S.TXT, 2, 0.8)
    ki = A(t, dur, 0.2, 0.32)
    sketch_box(d, (930, 300, 1780, 560), S.LINE, ki)
    write(d, (970, 350), "start: bottom-right corner", 34, S.TXT, ki, "Bold", "lm")
    write(d, (970, 410), "up a 2-wide column, then down", 34, S.TXT, (ki - 0.15) / 0.85, "Bold", "lm")
    write(d, (970, 470), "skip the fixed patterns", 34, S.TXT, (ki - 0.3) / 0.7, "Bold", "lm")
    write(d, (970, 520), "(shown before masking)", 26, S.DIM, (ki - 0.4) / 0.6, "Regular", "lm")
    kc = A(t, dur, 0.5, 0.6)
    sketch_box(d, (930, 620, 1780, 800), HI, kc)
    write(d, (1355, 675), "each colour patch = 1 codeword", 34, HI, kc, "Bold", "mm")
    write(d, (1355, 735), "8 bits · 44 codewords in all", 30, S.TXT, (kc - 0.3) / 0.7, "Regular", "mm")


def s_whymask(d, t, dur):
    S.chrome(d, "STEP 4 · PLACE AND MASK", "Raw bits can confuse a scanner", "Big blobs, long stripes or fake finder shapes make reading harder. Repeating filler bytes make it worse.", t, dur)
    k = A(t, dur, 0.0, 0.1)
    cell = 22
    qr(d, QX, QY, cell, k, m=RAW)
    write(d, (QX + 12.5 * cell, QY + N * cell + 50), "unmasked", 32, S.DIM, k, "Bold", "mm")
    probs = [("big solid blobs", "hard to count modules"), ("long stripes", "hard to keep track"),
             ("finder lookalikes", "false alarms"), ("too dark or too light", "harder to threshold")]
    for i, (a, b) in enumerate(probs):
        kk = A(t, dur, 0.15 + i * 0.15, 0.27 + i * 0.15)
        y = 300 + i * 125
        sketch_box(d, (900, y, 1780, y + 105), S.BAD, kk)
        cross(d, (950, y + 52), 18, S.BAD, kk)
        write(d, (1000, y + 35), a, 36, S.TXT, (kk - 0.2) / 0.8, "Bold", "lm")
        write(d, (1000, y + 78), b, 28, S.DIM, (kk - 0.3) / 0.7, "Regular", "lm")


def s_mask(d, t, dur):
    S.chrome(d, "STEP 4 · PLACE AND MASK", "Flip by pattern", "A mask is a simple repeating pattern. Where it's dark, the data module flips. Ours: every other row.", t, dur)
    cell = 14
    y = 360
    k1 = A(t, dur, 0.04, 0.16)
    x1, x2, x3 = 160, 700, 1280
    qr(d, x1, y, cell, k1, m=RAW, quiet=0.7)
    write(d, (x1 + 12.5 * cell, y - 50), "raw data", 32, S.TXT, k1, "Bold", "mm")
    k2 = A(t, dur, 0.2, 0.32)
    mk = [[1 if FUNC[r][c] == 0 and MASKS[1](r, c) else 0 for c in range(N)] for r in range(N)]
    if k2 > 0.01:
        d.rectangle([x2 - 10, y - 10, x2 + N * cell + 10, y + N * cell + 10], fill=S.fade(CARD, k2))
        for r in range(N):
            for c in range(N):
                if mk[r][c]: d.rectangle([x2 + c * cell, y + r * cell, x2 + (c + 1) * cell - 1, y + (r + 1) * cell - 1], fill=S.fade(mix(CARD, S.EXTRA, 0.8), k2))
                elif FUNC[r][c]: d.rectangle([x2 + c * cell, y + r * cell, x2 + (c + 1) * cell - 1, y + (r + 1) * cell - 1], fill=S.fade(mix(CARD, INK, 0.12), k2))
    write(d, (x2 + 12.5 * cell, y - 50), "mask 1: even rows", 32, S.EXTRA, k2, "Bold", "mm")
    write(d, (x1 + 25 * cell + 75, y + 12.5 * cell), "XOR", 36, HI, k2, "Bold", "mm")
    k3 = A(t, dur, 0.4, 0.52)
    qr(d, x3, y, cell, k3, quiet=0.7)
    write(d, (x3 + 12.5 * cell, y - 50), "printed code", 32, OK, k3, "Bold", "mm")
    write(d, (x2 + 25 * cell + 70, y + 12.5 * cell), "=", 60, HI, k3, "Bold", "mm")
    k4 = A(t, dur, 0.6, 0.72)
    sketch_box(d, (360, 780, 1560, 860), S.LINE, k4)
    write(d, (960, 820), "data 1 + mask 1 = 0     data 0 + mask 1 = 1     mask 0: no change", 30, S.TXT, k4, "Bold", "mm")
    S.pill(d, (x3 + 12.5 * cell, 740), "fixed patterns never masked", 24, S.DIM, A(t, dur, 0.5, 0.58))


def s_pick(d, t, dur):
    S.chrome(d, "STEP 4 · PLACE AND MASK", "Eight masks, lowest penalty wins", "The encoder tries all 8, adds penalty points for blobs, stripes and lookalikes, and keeps the best. Its number goes in the format strip.", t, dur)
    cell = 7
    for i in range(8):
        kk = A(t, dur, 0.04 + i * 0.05, 0.12 + i * 0.05)
        col, row = i % 4, i // 4
        x, y = 200 + col * 330, 300 + row * 290
        m = masked(RAW, i)
        qr(d, x, y, cell, kk, m=m, quiet=1.2)
        write(d, (x + 12.5 * cell, y + N * cell + 40), f"mask {i}", 28, HI if i == 1 else S.DIM, kk, "Bold", "mm")
    kb = A(t, dur, 0.5, 0.6)
    S.line(d, [(200 + 330 - 24, 300 - 24), (200 + 330 + 25 * cell + 24, 300 - 24), (200 + 330 + 25 * cell + 24, 300 + 25 * cell + 24), (200 + 330 - 24, 300 + 25 * cell + 24)], HI, 6, kb, closed=True)
    kk = A(t, dur, 0.6, 0.72)
    sketch_box(d, (1540, 330, 1820, 560), HI, kk)
    write(d, (1680, 380), "lowest", 34, HI, kk, "Bold", "mm")
    write(d, (1680, 425), "penalty", 34, HI, kk, "Bold", "mm")
    write(d, (1680, 490), "mask 1", 40, S.TXT, kk, "Bold", "mm")
    k2 = A(t, dur, 0.75, 0.86)
    sketch_box(d, (1540, 610, 1820, 820), FMT, k2)
    write(d, (1680, 660), "written in", 30, S.TXT, k2, "Bold", "mm")
    write(d, (1680, 700), "the format", 30, S.TXT, k2, "Bold", "mm")
    write(d, (1680, 740), "strip, so it", 30, S.TXT, k2, "Bold", "mm")
    write(d, (1680, 780), "can be undone", 30, FMT, k2, "Bold", "mm")


# ======================================================================= chapter 5: the scan
def warped_qr(d, quad, k, damage=(), st=S):
    """Draw the code mapped onto a quadrilateral (tl, tr, br, bl) with a quiet border."""
    if k <= 0.01: return
    tl, tr, br, bl = quad
    def P(u, v):
        top = lerp(tl, tr, u); bot = lerp(bl, br, u)
        return lerp(top, bot, v)
    q = 1.5 / (N + 3)
    def M(r, c):  # module grid coords -> unit square inside quiet zone
        return (1.5 + c) / (N + 3), (1.5 + r) / (N + 3)
    d.polygon([P(0, 0), P(1, 0), P(1, 1), P(0, 1)], fill=st.fade(CARD, k))
    for r in range(N):
        for c in range(N):
            if QR[r][c] and (r, c) not in damage:
                u0, v0 = M(r, c); u1, v1 = M(r + 1, c + 1)
                d.polygon([P(u0, v0), P(u1, v0), P(u1, v1), P(u0, v1)], fill=st.fade(INK, k))
    return P, M


QUAD = [(330, 360), (800, 320), (850, 800), (290, 760)]


def s_find(d, t, dur):
    S.chrome(d, "STEP 5 · THE SCAN", "Hunting for the rhythm", "The software scans rows of pixels for the 1:1:3:1:1 rhythm. Found across and down? That's a finder.", t, dur)
    k = A(t, dur, 0.0, 0.1)
    d.rectangle([160, 260, 1000, 880], fill=S.fade(mix(S.BG, (0, 0, 0), 0.25), k))
    rnd = random.Random(9)
    for i in range(18):
        x0, y0 = rnd.uniform(170, 940), rnd.uniform(270, 840)
        d.rectangle([x0, y0, x0 + rnd.uniform(30, 90), y0 + rnd.uniform(10, 40)], fill=S.fade(mix(S.BG, S.DIM, 0.3), k))
    res = warped_qr(d, QUAD, k)
    ks = A(t, dur, 0.15, 0.55)
    yy = 270 + 600 * ks
    if 0.01 < ks < 1:
        d.line([(160, yy), (1000, yy)], fill=S.fade(HI, 1), width=3)
    if res:
        P, M = res
        for i, (r0, c0) in enumerate(((0, 0), (0, 18), (18, 0))):
            kk = A(t, dur, 0.25 + i * 0.12, 0.33 + i * 0.12)
            cu, cv = M(r0 + 3.5, c0 + 3.5)
            cx, cy = P(cu, cv)
            S.circle(d, (cx, cy), 58, None, FIND, 6, kk)
    corners(d, 180, 280, 980, 860, S.TXT, A(t, dur, 0.05, 0.15), 50, 5)
    steps = [("scan pixel rows", S.TXT), ("spot 1:1:3:1:1", HI), ("check it down too", HI), ("3 finders: position + turn", FIND)]
    for i, (s, col) in enumerate(steps):
        kk = A(t, dur, 0.2 + i * 0.15, 0.3 + i * 0.15)
        sketch_box(d, (1100, 300 + i * 130, 1780, 400 + i * 130), col, kk)
        write(d, (1140, 350 + i * 130), f"{i + 1}  {s}", 36, col, (kk - 0.2) / 0.8, "Bold", "lm")


def s_warp(d, t, dur):
    S.chrome(d, "STEP 5 · THE SCAN", "Straighten, then sample", "The finders and alignment pattern give the tilt, so the image is flattened. The timing patterns locate each module.", t, dur)
    k = A(t, dur, 0.0, 0.1)
    u = A(t, dur, 0.2, 0.5)
    flat = [(300, 330), (830, 330), (830, 860), (300, 860)]
    quad = [lerp(a, b, u) for a, b in zip(QUAD, flat)]
    res = warped_qr(d, quad, k)
    write(d, (565, 290 - 0 * u), "tilted" if u < 0.5 else "flattened", 34, HI, k, "Bold", "mm")
    kg = A(t, dur, 0.55, 0.7)
    if res and kg > 0.01:
        P, M = res
        for j in range(N):
            cu, cv = M(j + 0.5, j + 0.5)
            x, _ = P(cu, 0.5); _, y = P(0.5, cv)
            S.circle(d, (x, P(0.5, M(6.5, 0)[1])[1]), 4, TIME, None, 2, kg, shadow=False)
            S.circle(d, (P(M(0, 6.5)[0], 0.5)[0], y), 4, TIME, None, 2, kg, shadow=False)
    ks = A(t, dur, 0.7, 0.85)
    if res and ks > 0.01:
        P, M = res
        n = int(N * N * ks)
        for i in range(n):
            r, c = divmod(i, N)
            cu, cv = M(r + 0.5, c + 0.5)
            x, y = P(cu, cv)
            d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=S.fade(HI, 1))
    items = [("find the tilt", "from the finders + alignment"), ("flatten the image", "a perspective correction"),
             ("find every centre", "using the timing patterns"), ("sample: dark or light?", "1 or 0 for each module")]
    for i, (a, b) in enumerate(items):
        kk = A(t, dur, 0.12 + i * 0.18, 0.22 + i * 0.18)
        y = 300 + i * 135
        sketch_box(d, (1000, y, 1780, y + 115), S.LINE, kk)
        write(d, (1040, y + 40), a, 36, S.TXT, kk, "Bold", "lm")
        write(d, (1040, y + 85), b, 28, S.DIM, (kk - 0.2) / 0.8, "Regular", "lm")


def s_decode(d, t, dur):
    S.chrome(d, "STEP 5 · THE SCAN", "The recipe, run backwards", "Read the format strip. Undo the mask. Read the zigzag. Fix damaged codewords. Decode the text.", t, dur)
    steps = [("format strip", "level H, mask 1", FMT), ("undo the mask", "flip the same modules", S.EXTRA),
             ("read the zigzag", "44 codewords", S.ACCENT), ("Reed–Solomon", "find + fix damage", HI),
             ("decode", "mode, count, pairs", OK)]
    for i, (a, b, col) in enumerate(steps):
        kk = A(t, dur, 0.04 + i * 0.13, 0.14 + i * 0.13)
        x = 120 + i * 345
        sketch_box(d, (x, 380, x + 300, 580), col, kk)
        write(d, (x + 150, 450), a, 32, col, kk, "Bold", "mm")
        write(d, (x + 150, 515), b, 26, S.TXT, (kk - 0.3) / 0.7, "Regular", "mm")
        if i < 4: chalk_arrow(d, (x + 304, 480), (x + 341, 480), S.LINE, kk, 4)
    kr = A(t, dur, 0.72, 0.84)
    sketch_box(d, (660, 660, 1260, 800), OK, kr)
    write(d, (960, 730), "TECH 101", 72, OK, (kr - 0.2) / 0.8, "Bold", "mm", mono=True)
    tick(d, (1320, 725), 30, OK, A(t, dur, 0.84, 0.9))
    write(d, (960, 300), "all in a fraction of a second", 34, S.DIM, A(t, dur, 0.86, 0.94), "Regular", "mm")


# ======================================================================= chapter 6: real life
def s_logo(d, t, dur):
    S.chrome(d, "STEP 6 · REAL LIFE", "The logo in the middle", "A logo simply covers modules, and error correction rebuilds them. It uses up part of the damage budget.", t, dur)
    k = A(t, dur, 0.0, 0.1)
    kl = A(t, dur, 0.15, 0.28)
    cell = 20
    x, y = 200, 300
    qr(d, x, y, cell, k, damage=LOGO if kl > 0.5 else ())
    if kl > 0.01:
        cx, cy = x + 12.5 * cell, y + 12.5 * cell
        pts = []
        for i in range(10):
            r = 62 if i % 2 == 0 else 26
            a = -math.pi / 2 + i * math.pi / 5
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        d.polygon(pts, fill=S.fade(HI, kl))
    tick(d, (x + 25 * cell + 60, y + 60), 30, OK, A(t, dur, 0.35, 0.42))
    write(d, (x + 12.5 * cell, y + N * cell + 50), "still decodes: TECH 101", 32, OK, A(t, dur, 0.35, 0.45), "Bold", "mm")
    # damage budget bar
    kb = A(t, dur, 0.5, 0.62)
    write(d, (980, 360), "damage budget (level H)", 36, S.TXT, kb, "Bold", "lm")
    sketch_box(d, (980, 400, 1760, 480), S.LINE, kb, 12, 4)
    used = 0.45 * A(t, dur, 0.6, 0.72)
    if used > 0.01: d.rounded_rectangle([986, 406, 986 + 768 * used, 474], 10, fill=S.fade(mix(S.BG, HI, 0.7), kb))
    write(d, (986 + 768 * 0.22, 520), "used by the logo", 28, HI, A(t, dur, 0.66, 0.74), "Bold", "mm")
    write(d, (986 + 768 * 0.72, 520), "left for scratches", 28, S.DIM, A(t, dur, 0.7, 0.78), "Bold", "mm")
    kq = A(t, dur, 0.8, 0.9)
    sketch_box(d, (980, 620, 1760, 780), S.LINE, kq)
    write(d, (1370, 670), "logo codes usually pick", 32, S.TXT, kq, "Bold", "mm")
    write(d, (1370, 725), "level Q or H", 40, HI, (kq - 0.3) / 0.7, "Bold", "mm")


def s_toomuch(d, t, dur):
    S.chrome(d, "STEP 6 · REAL LIFE", "Where it gives up", "28 spares can fix at most 14 damaged codewords. And no spare can replace a missing finder pattern.", t, dur)
    k = A(t, dur, 0.0, 0.1)
    cell = 16
    x1, x2, y = 160, 720, 330
    kd = A(t, dur, 0.15, 0.25)
    qr(d, x1, y, cell, k, damage=TOO_MUCH if kd > 0.5 else ())
    write(d, (x1 + 12.5 * cell, y - 50), "112 modules gone", 32, S.BAD, kd, "Bold", "mm")
    cross(d, (x1 + 12.5 * cell, y + N * cell + 60), 24, S.BAD, A(t, dur, 0.3, 0.38))
    kf = A(t, dur, 0.55, 0.65)
    fin = {(r, c) for r in range(0, 7) for c in range(18, 25)}
    qr(d, x2, y, cell, A(t, dur, 0.5, 0.6), damage=fin if kf > 0.5 else ())
    write(d, (x2 + 12.5 * cell, y - 50), "a finder covered", 32, S.BAD, kf, "Bold", "mm")
    cross(d, (x2 + 12.5 * cell, y + N * cell + 60), 24, S.BAD, A(t, dur, 0.7, 0.78))
    kb = A(t, dur, 0.2, 0.35)
    sketch_box(d, (1240, 300, 1790, 560), S.LINE, kb)
    write(d, (1280, 350), "28 spare codewords", 34, S.TXT, kb, "Bold", "lm")
    write(d, (1280, 410), "fix up to 14 unknown", 32, S.TXT, (kb - 0.2) / 0.8, "Regular", "lm")
    write(d, (1280, 455), "damaged codewords", 32, S.TXT, (kb - 0.3) / 0.7, "Regular", "lm")
    write(d, (1280, 515), "here: 18 hit", 34, S.BAD, A(t, dur, 0.35, 0.45), "Bold", "lm")
    kc = A(t, dur, 0.75, 0.85)
    sketch_box(d, (1240, 620, 1790, 800), HI, kc)
    write(d, (1515, 675), "spares fix bytes,", 34, HI, kc, "Bold", "mm")
    write(d, (1515, 735), "not missing landmarks", 34, HI, (kc - 0.3) / 0.7, "Bold", "mm")


def s_capacity(d, t, dur):
    S.chrome(d, "STEP 6 · REAL LIFE", "How much fits?", "The largest code, version 40 at level L: up to 7,089 digits, 4,296 alphanumeric characters, or 2,953 bytes.", t, dur)
    k = A(t, dur, 0.02, 0.14)
    rows = [("7,089", "digits", "numeric"), ("4,296", "characters", "alphanumeric"), ("2,953", "bytes", "byte mode")]
    for i, (n, u, m) in enumerate(rows):
        kk = A(t, dur, 0.1 + i * 0.12, 0.2 + i * 0.12)
        y = 300 + i * 150
        sketch_box(d, (160, y, 1000, y + 125), S.LINE, kk)
        write(d, (200, y + 62), n, 64, HI, kk, "Bold", "lm")
        write(d, (480, y + 45), u, 38, S.TXT, kk, "Bold", "lm")
        write(d, (480, y + 92), m, 28, S.DIM, kk, "Regular", "lm")
    write(d, (580, 790), "version 40 · level L · 177 x 177", 30, S.DIM, A(t, dur, 0.45, 0.55), "Regular", "mm")
    kb = A(t, dur, 0.6, 0.72)
    sketch_box(d, (1100, 330, 1780, 700), S.ACCENT, kb)
    write(d, (1440, 400), "most codes are small", 36, S.ACCENT, kb, "Bold", "mm")
    write(d, (1440, 470), "short text = few modules", 32, S.TXT, (kb - 0.2) / 0.8, "Regular", "mm")
    write(d, (1440, 525), "fewer, bigger modules =", 32, S.TXT, (kb - 0.3) / 0.7, "Regular", "mm")
    write(d, (1440, 575), "easier to scan from", 32, S.TXT, (kb - 0.4) / 0.6, "Regular", "mm")
    write(d, (1440, 625), "further away", 32, S.TXT, (kb - 0.5) / 0.5, "Regular", "mm")


def s_text(d, t, dur):
    S.chrome(d, "STEP 6 · REAL LIFE", "It's only text", "The code just holds text. Your phone decides what to do with it. Printed codes don't expire: links do. Check before you tap.", t, dur)
    k = A(t, dur, 0.02, 0.12)
    qr(d, 180, 360, 12, k, quiet=1.5)
    chalk_arrow(d, (520, 510), (640, 510), S.LINE, A(t, dur, 0.1, 0.2), 5)
    sketch_box(d, (660, 440, 1060, 580), S.LINE, A(t, dur, 0.15, 0.25))
    write(d, (860, 510), "just text", 42, S.TXT, A(t, dur, 0.18, 0.28), "Bold", "mm")
    outs = [("a web link: open it?", S.ACCENT), ("Wi-Fi details: join?", HI), ("a contact: save it?", OK)]
    for i, (s, col) in enumerate(outs):
        kk = A(t, dur, 0.28 + i * 0.08, 0.36 + i * 0.08)
        chalk_arrow(d, (1064, 510), (1160, 340 + i * 130), col, kk, 4)
        write(d, (1180, 340 + i * 130), s, 36, col, kk, "Bold", "lm")
    kx = A(t, dur, 0.6, 0.7)
    sketch_box(d, (180, 680, 900, 830), S.LINE, kx)
    write(d, (540, 730), "a printed code never expires", 32, S.TXT, kx, "Bold", "mm")
    write(d, (540, 785), "the link it holds might", 30, S.DIM, (kx - 0.3) / 0.7, "Regular", "mm")
    kc = A(t, dur, 0.75, 0.85)
    sketch_box(d, (1000, 680, 1780, 830), S.BAD, kc)
    write(d, (1390, 730), "check the link preview", 34, S.BAD, kc, "Bold", "mm")
    write(d, (1390, 785), "before you tap", 30, S.TXT, (kc - 0.3) / 0.7, "Regular", "mm")


# ======================================================================= recap + end
def s_recap(d, t, dur):
    S.chrome(d, "RECAP", "Inside one QR code", "Finders, timing and format. Text to bytes. Reed–Solomon spares. Zigzag and mask. Then the scan runs it all backwards.", t, dur)
    rows = [("1", "finders, timing, format strips"), ("2", "text to mode, count, bytes"),
            ("3", "spare bytes repair damage"), ("4", "zigzag placement + a mask"),
            ("5", "find, flatten, sample, decode"), ("6", "just text: check the link")]
    for i, (n, s) in enumerate(rows):
        kk = A(t, dur, 0.05 + i * 0.12, 0.15 + i * 0.12)
        col, row = i % 2, i // 2
        x, y = 140 + col * 830, 280 + row * 175
        sketch_box(d, (x, y, x + 800, y + 145), HI if i == 2 else S.LINE, kk)
        write(d, (x + 40, y + 72), n, 56, HI, kk, "Bold", "lm")
        write(d, (x + 100, y + 72), s, 32, S.TXT, (kk - 0.3) / 0.7, "Bold", "lm")


def s_end(d, t, dur):
    k = A(t, dur, 0.02, 0.14)
    write(d, (W // 2, 270), "NEXT EPISODE", 40, S.ACCENT, k, "Bold", "mm")
    write(d, (W // 2, 390), "How is a computer chip", 88, S.TXT, A(t, dur, 0.08, 0.3), "Bold", "mm")
    write(d, (W // 2, 490), "actually made?", 88, S.TXT, A(t, dur, 0.18, 0.4), "Bold", "mm")
    ke = A(t, dur, 0.4, 0.55)
    S.circle(d, (820, 690), 90, None, S.LINE, 5, ke)
    for i in range(-2, 3):
        for j in range(-2, 3):
            if i * i + j * j <= 5:
                d.rectangle([820 + i * 30 - 12, 690 + j * 30 - 12, 820 + i * 30 + 12, 690 + j * 30 + 12], fill=S.fade(mix(S.BG, HI, 0.6), ke))
    chalk_arrow(d, (950, 690), (1050, 690), S.LINE, A(t, dur, 0.5, 0.6), 5)
    S.chip(d, 1080, 640, 200, 100, "chip", None, S.ACCENT, A(t, dur, 0.55, 0.68))
    write(d, (W // 2, 900), "Subscribe so you don't miss it", 40, S.DIM, A(t, dur, 0.6, 0.75), "Regular", "mm")


# ======================================================================= scenes + narration
SCENES = [
    ("01_hook", s_hook, 14), ("02_cover", s_cover, 14),
    ("03_squares", s_squares, 16), ("04_ratio", s_ratio, 16), ("05_quiet", s_quiet, 16),
    ("06_grid", s_grid, 16), ("07_timing", s_timing, 16), ("08_format", s_format, 16),
    ("09_modes", s_modes, 16), ("10_header", s_header, 16), ("11_pairs", s_pairs, 16), ("12_pad", s_pad, 16),
    ("13_ecidea", s_ecidea, 16), ("14_rs", s_rs, 16), ("15_levels", s_levels, 16), ("16_interleave", s_interleave, 16),
    ("17_zigzag", s_zigzag, 16), ("18_whymask", s_whymask, 16), ("19_mask", s_mask, 16), ("20_pick", s_pick, 16),
    ("21_find", s_find, 16), ("22_warp", s_warp, 16), ("23_decode", s_decode, 16),
    ("24_logo", s_logo, 16), ("25_toomuch", s_toomuch, 16), ("26_text", s_text, 16),
    ("27_recap", s_recap, 16), ("28_end", s_end, 8),
]

NARRATION = {
 "01_hook": "This QR code has a whole chunk worn away. Point a phone at it anyway, and it still reads perfectly. And the decoding happens right there on the phone, with no internet needed. So how does a pattern of black and white squares store information, and survive damage like this? Let's take one apart.",
 "02_cover": "Q R stands for quick response. It was invented in Japan in nineteen ninety four, to track car parts in factories. Here's the plan: the fixed patterns, how text becomes bits, the spare bytes that repair damage, how the bits are placed and masked, the scan, and some real-life questions.",
 "03_squares": "Step one: the patterns. Look at any QR code, and you'll spot three big squares in the corners. These are finder patterns. Each one is a dark three by three square, inside a light ring, inside a dark ring. They're there so a camera can find the code. And notice: the fourth corner doesn't have one. That's on purpose.",
 "04_ratio": "Now, here's the clever bit. Draw a line straight through the middle of a finder pattern, and you cross dark, light, dark, light, dark, in widths of one, one, three, one, one. That rhythm stays the same whether the line runs across, down, or at an angle, and however big the code is. So a scanner simply hunts for that rhythm.",
 "05_quiet": "Two more details help. Around the whole code is a blank border, called the quiet zone, four modules wide, so the patterns don't merge into whatever's printed nearby. And because only three corners have finders, the empty corner tells the scanner which way round the code is, even if it's sideways or upside down.",
 "06_grid": "Each little square is a module, and each module is one bit: dark means one, light means zero. Version one is twenty one modules across. Each version adds four more, up to version forty, at one hundred and seventy seven. Ours is version two: twenty five by twenty five.",
 "07_timing": "Between the finders run two dotted lines of alternating dark and light modules. These are the timing patterns. They work like a ruler, showing exactly where each row and column sits. And from version two upwards, there's at least one smaller square, the alignment pattern. It helps the scanner cope with a code that's curved, or seen at an angle.",
 "08_format": "Next to the finders sit short strips called the format information. Fifteen bits, saying how much error correction the code uses, and which mask was applied. They're so important that they're stored twice, with their own error correction. Everything else, three hundred and fifty nine modules in our code, holds the data, and the spare bytes.",
 "09_modes": "Step two: text to bits. There are four main ways to pack characters. Numeric mode puts three digits in ten bits. Alphanumeric covers digits, capital letters, space and a few symbols, two characters per eleven bits. Byte mode uses eight bits per character, and that's what most web links use. And there's a kanji mode too.",
 "10_header": "Our message is TECH, space, one oh one. Eight characters, all in the alphanumeric set. So the bit stream starts with a four-bit mode indicator, zero zero one zero, meaning alphanumeric. Then comes the character count, eight, written in nine bits. Now the scanner knows how to read what follows, and when to stop.",
 "11_pairs": "Then the characters go in pairs. Each character has a value from its place in the list. T is twenty nine, and E is fourteen. Multiply the first by forty five, and add the second. That's one thousand three hundred and nineteen, which fits in eleven bits. C H, space one, and zero one follow the same way. Four pairs, forty four bits.",
 "12_pad": "That's fifty seven bits. Four zeros mark the end, and three more finish the last byte. Then the stream is chopped into eight-bit codewords. Our code has room for sixteen, but the message filled only eight. The rest get filler bytes: two hundred and thirty six, and seventeen, taking turns.",
 "13_ecidea": "Step three: the spare bytes. This is the secret to surviving scratches. From our sixteen data codewords, the encoder calculates twenty eight extra codewords, using a method called Reed Solomon coding. That's forty four codewords in total, and well over half of them are spares.",
 "14_rs": "So how can spare bytes repair damage? Here's a simple picture. Two points are enough to fix a straight line. But send four points on that line, and if one gets damaged, it won't fit the line through the other three. So you can spot it, and put it back. Reed Solomon uses the same kind of idea, with curves and bytes instead of lines and points.",
 "15_levels": "There are four error correction levels. L restores roughly seven percent of the codewords, M about fifteen, Q about twenty five, and H about thirty. More spares means less room for data: a version one code holds seventeen bytes at level L, but only seven at level H. Ours uses H.",
 "16_interleave": "Our small code keeps its codewords in one block. Bigger codes split them into several blocks, each with its own spares, then interleave them, one codeword from each block in turn. So a scratch damages a little of several blocks, and a little damage in each block is easy to fix.",
 "17_zigzag": "Step four: placing the bits. They start in the bottom right corner, and snake upwards in a column two modules wide. At the top, they turn, and snake back down the next column. They weave around the fixed patterns as they go. Each coloured patch here is one codeword: eight bits. Forty four of them fill the code.",
 "18_whymask": "But the raw result can be hard for a scanner to read. There might be big solid blobs, long stripes, or shapes that look like a finder pattern by accident. Too much dark or light in one area causes trouble too. And those repeating filler bytes can make patterns worse. So before the code is printed, one more step: a mask.",
 "19_mask": "A mask is a simple repeating pattern, like a checkerboard, or every other row. Wherever the mask is dark, the data module is flipped: dark becomes light, and light becomes dark. Where the mask is light, nothing changes. The fixed patterns are never masked. Our code uses mask one: flip every module on the even-numbered rows.",
 "20_pick": "There are eight masks to choose from. The encoder tries all eight, and gives each result penalty points, for blobs, stripes, finder lookalikes, and an uneven balance of dark and light. The lowest score wins. Its number goes into the format strip, so the scanner can flip the same modules back. Flip twice, and you're back to the original.",
 "21_find": "Step five: the scan. Your phone's camera sees a picture full of other things. The software looks along rows of pixels for that one, one, three, one, one rhythm. Where it finds the rhythm across, and also down through the same spot, it has found a finder. Three of them tell it where the code is, and which way round it's turned.",
 "22_warp": "The code is usually tilted, or seen at an angle. Using the finders and the alignment pattern, the software works out the distortion, and flattens the image into a square. The timing patterns then show where the centre of every module sits. And it samples each one: dark or light, one or zero.",
 "23_decode": "Then it runs the recipe backwards. Read the format strip for the level and the mask. Flip the masked modules back. Read the zigzag, giving forty four codewords. Let Reed Solomon fix any damage. Then decode the mode, the count, and the pairs. Tech, one oh one. All in a fraction of a second.",
 "24_logo": "Step six: real life. Codes with a logo in the middle work the same way. The logo just covers some modules, and error correction rebuilds them. That's why logo codes usually use level Q or H. But the logo eats into the damage budget, leaving less for real scratches.",
 "25_toomuch": "There are limits, though. Twenty eight spares can fix at most fourteen damaged codewords, when their positions are unknown. Here the damage hits eighteen, so the code won't read. And covering a finder is worse: spares repair data, but they can't replace a missing landmark.",
 "26_text": "Finally, a QR code can't do anything by itself. It just holds text, and your phone decides what to do with it: open a link, join a Wi-Fi network, or save a contact. A printed code never expires, but its link can stop working. And anyone can print a code, so check the link preview before you tap.",
 "27_recap": "Right, let's recap. Finders, timing patterns and format strips are the landmarks. Text becomes a mode, a count, and packed bytes. Reed Solomon adds spares that repair damage. The bits zigzag into place, and a mask evens them out. And the scanner runs the whole recipe backwards.",
 "28_end": "Next episode: how is a computer chip actually made? Thanks for watching, and subscribe, so you don't miss it.",
}
OUTPUT = "how_qr_codes_work_ep26_narrated.mp4"


def render(name, fn, dur): S.render_to("ep26", name, fn, dur)


if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(S.preview("ep26", SCENES))
