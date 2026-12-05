"""Tech 101, episode 33: How does an SSD remember your files with the power off? (flash memory). Style: paper.
Format: build-up (one transistor -> a floating gate -> write/erase -> read and levels -> the chip -> the controller)."""
import math, sys
import numpy as np
from PIL import Image, ImageDraw
import style
from style import clamp, ease, prog, pop, grow, mix
from ep5 import stamp, tick_mark, cross_mark
from ep15 import dashed, dot, poly, panel
from ep24 import card

S = style.get("paper")
W, H, FPS = S.W, S.H, S.FPS
VOICE, SPEED, LANG = S.VOICE, S.SPEED, S.LANG

# one colour per idea, used the same way in every scene
SUB = (222, 206, 182)       # silicon underneath
NREG = (150, 196, 232)      # source / drain regions
OXIDE = (250, 228, 160)     # insulator
TRAP = S.HILITE             # the floating gate (the trap)
CG = (84, 88, 112)          # control gate / dark metal
ELEC = S.BLUE               # electrons
CHAN = S.ACCENT             # conducting channel / current
ONE, ZERO = S.ACCENT, S.HILITE
STALE = (200, 194, 184)     # stale page
FRESH = (230, 222, 206)     # erased (empty) page
PCB = (52, 126, 96)
DARK = CG
OK, BAD = S.GOOD, S.BAD

# ---------------- timing helpers ----------------
BASE = 12.0
def tl(t, dur): return t * BASE / max(dur, 1e-6)
def kin(T, a, d=0.45): return prog(T, a, a + d)
def drop(T, a, dist=60): return (1 - pop(T, a, a + 0.6)) * dist
def popk(T, a, d=0.55): return pop(T, a, a + d)
def step_title(n, name): return f"STEP {n} · {name}"

# ---------------- drawing helpers ----------------
def electron(d, xy, r, k=1.0, st=None, col=None):
    st = st or S
    if k <= 0.01: return
    st.circle(d, xy, r, col or ELEC, None, k=k, shadow=False)
    st.line(d, [(xy[0] - r * 0.5, xy[1]), (xy[0] + r * 0.5, xy[1])], st.ON_ACCENT, max(2, int(r * 0.28)), k)

def fg_slots(box, n):
    """n electron positions spread inside the floating-gate box (two rows)."""
    x0, y0, x1, y1 = box
    per = 6
    out = []
    for i in range(n):
        row, col = divmod(i, per)
        out.append((x0 + (x1 - x0) * (col + 0.5 + 0.5 * (row % 2)) / (per + 0.5), y0 + (y1 - y0) * (0.33 + 0.36 * row)))
    return out

def transistor(d, cx, top, w=720, k=1.0, fg=True, fg_k=1.0, ne=0, chan=0.0, flow=None, labels=True, st=None,
               cg_glow=0.0, sub_glow=0.0, ox_damage=0, lab_size=None):
    """Cross-section of a (floating-gate) transistor. Returns a dict of useful boxes."""
    st = st or S
    s = w / 720
    ls = lab_size or max(18, int(26 * s))
    gw = w * 0.5
    y = top
    cgb = (cx - gw / 2, y, cx + gw / 2, y + 74 * s)
    if fg:
        ipd = (cx - gw / 2, y + 74 * s, cx + gw / 2, y + 92 * s)
        fgb = (cx - gw / 2, y + 92 * s, cx + gw / 2, y + 156 * s)
        tox = (cx - gw / 2 - 6 * s, y + 156 * s, cx + gw / 2 + 6 * s, y + 174 * s)
        sub_top = y + 174 * s
    else:
        ipd = fgb = None
        tox = (cx - gw / 2 - 6 * s, y + 74 * s, cx + gw / 2 + 6 * s, y + 94 * s)
        sub_top = y + 94 * s
    subb = (cx - w / 2, sub_top, cx + w / 2, sub_top + 210 * s)
    if k <= 0.01: return dict(cg=cgb, fg=fgb, tox=tox, sub=subb, sub_top=sub_top)
    st.box(d, subb, mix(SUB, S.BAD, 0.25 * sub_glow), None, int(16 * s), 0, k)
    src = (cx - w / 2 + 24 * s, sub_top, cx - gw / 2 + 14 * s, sub_top + 84 * s)
    drn = (cx + gw / 2 - 14 * s, sub_top, cx + w / 2 - 24 * s, sub_top + 84 * s)
    st.box(d, src, NREG, None, int(18 * s), 0, k, shadow=False)
    st.box(d, drn, NREG, None, int(18 * s), 0, k, shadow=False)
    ch = (src[2], sub_top + 2 * s, drn[0], sub_top + 20 * s)
    if chan > 0.01:
        st.box(d, ch, mix(SUB, CHAN, chan), None, int(6 * s), 0, k, shadow=False)
    if flow is not None and chan > 0.5:
        for q in range(6):
            u = (flow * 0.6 + q / 6) % 1
            ex = src[0] + 30 * s + (drn[2] - src[0] - 60 * s) * u
            electron(d, (ex, sub_top + 11 * s), 9 * s, k * min(1, (chan - 0.5) * 2), st=st)
    st.box(d, tox, OXIDE, None, int(4 * s), 0, k, shadow=False)
    for q in range(ox_damage):
        rx = tox[0] + (tox[2] - tox[0]) * ((q * 0.618 + 0.1) % 1)
        dot(d, (rx, (tox[1] + tox[3]) / 2), max(2, 4 * s), (150, 110, 80), k, st=st)
    if fg:
        kf = k * fg_k
        if kf > 0.01:
            st.box(d, ipd, OXIDE, None, int(4 * s), 0, kf, shadow=False)
            st.box(d, fgb, TRAP, None, int(10 * s), 0, kf, shadow=False)
            for p in fg_slots(fgb, ne):
                electron(d, p, 11 * s, kf, st=st)
    st.box(d, cgb, mix(CG, S.BAD, 0.55 * cg_glow), None, int(12 * s), 0, k, shadow=False)
    if labels:
        st.text(d, ((cgb[0] + cgb[2]) / 2, (cgb[1] + cgb[3]) / 2), "control gate", ls, st.ON_ACCENT, "Bold", "mm", k=k)
        st.text(d, ((src[0] + src[2]) / 2, (src[1] + src[3]) / 2 + 6 * s), "source", ls, st.TXT, "Bold", "mm", k=k)
        st.text(d, ((drn[0] + drn[2]) / 2, (drn[1] + drn[3]) / 2 + 6 * s), "drain", ls, st.TXT, "Bold", "mm", k=k)
        st.text(d, (cx, subb[3] - 36 * s), "silicon", ls, mix(SUB, st.TXT, 0.6), "Bold", "mm", k=k)
        if fg and ne == 0 and fg_k > 0.5:
            st.text(d, ((fgb[0] + fgb[2]) / 2, (fgb[1] + fgb[3]) / 2), "floating gate", ls, st.ON_ACCENT, "Bold", "mm", k=k * fg_k)
    return dict(cg=cgb, fg=fgb, tox=tox, sub=subb, sub_top=sub_top, src=src, drn=drn, ch=ch)

def outline(d, xy, col, r=16, width=5, k=1.0, st=None):
    st = st or S
    if k <= 0.01: return
    d.rounded_rectangle(xy, r, outline=st.fade(col, k), width=width)

def ssd_board(d, cx, cy, w, k, st=None, glow=0.0):
    """A generic M.2-style SSD: green board, gold fingers, flash chips and a controller."""
    st = st or S
    if k <= 0.01: return
    h = w * 0.27
    x0, y0 = cx - w / 2, cy - h / 2
    st.box(d, (x0, y0, x0 + w, y0 + h), PCB, None, int(h * 0.08), 0, k)
    for q in range(9):
        fx = x0 - w * 0.035
        st.box(d, (fx, y0 + h * (0.12 + q * 0.085), x0 + 6, y0 + h * (0.12 + q * 0.085) + h * 0.05), (226, 184, 80), None, 2, 0, k, shadow=False)
    st.box(d, (x0 + w * 0.06, y0 + h * 0.2, x0 + w * 0.24, y0 + h * 0.8), (40, 44, 58), None, 8, 0, k, shadow=False)
    st.text(d, (x0 + w * 0.15, y0 + h * 0.5), "controller", max(14, int(w * 0.024)), (220, 220, 230), "Bold", "mm", k=k)
    for q in range(3):
        bx = x0 + w * (0.3 + q * 0.22)
        st.box(d, (bx, y0 + h * 0.14, bx + w * 0.19, y0 + h * 0.86), mix((40, 44, 58), CHAN, glow * 0.5), None, 8, 0, k, shadow=False)
        st.text(d, (bx + w * 0.095, y0 + h * 0.5), "flash", max(16, int(w * 0.03)), (220, 220, 230), "Bold", "mm", k=k)
    st.circle(d, (x0 + w - h * 0.12, cy), h * 0.06, S.BG, None, k=k, shadow=False)

def file_icon(d, x, y, s, col, k, st=None):
    st = st or S
    if k <= 0.01: return
    poly(d, [(x, y), (x + s * 0.7, y), (x + s, y + s * 0.3), (x + s, y + s * 1.25), (x, y + s * 1.25)], st.PANEL, k, st=st)
    poly(d, [(x + s * 0.7, y), (x + s, y + s * 0.3), (x + s * 0.7, y + s * 0.3)], mix(st.PANEL, st.LINE, 0.25), k, shadow=False, st=st)
    for q in range(3):
        st.line(d, [(x + s * 0.18, y + s * (0.55 + q * 0.2)), (x + s * 0.82, y + s * (0.55 + q * 0.2))], col, max(3, int(s * 0.06)), k)

def bump_curve(d, x0, x1, ybase, hgt, centres, sigma, cols, k, fill=True, st=None):
    """Bell-shaped distributions along a horizontal axis (threshold-voltage spread of many cells)."""
    st = st or S
    xs = np.linspace(x0, x1, 240)
    for c, col in zip(centres, cols):
        ys = hgt * np.exp(-0.5 * ((xs - c) / sigma) ** 2)
        pts = [(x, ybase - yy) for x, yy in zip(xs, ys) if yy > 0.6]
        if len(pts) < 3: continue
        if fill: poly(d, pts + [(pts[-1][0], ybase), (pts[0][0], ybase)], mix(st.PANEL, col, 0.55), k, shadow=False, st=st)
        st.line(d, pts, col, 4, k)
    st.line(d, [(x0, ybase), (x1, ybase)], st.LINE, 4, k)

# ================= scenes =================
def s_hook(d, t, dur):
    S.chrome(d, "", "Unplugged for a year", "Unplug a laptop for a year, and your files are still there. Its working memory forgot everything in moments.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.2)
    ssd_board(d, 520, 430, 720, k)
    off = prog(T, 1.6, 2.2)
    S.pill(d, (520, 300), "power: off" if off > 0.5 else "power: on", 30, BAD if off > 0.5 else OK, k)
    days = int(365 * prog(T, 2.2, 6.5))
    kd = kin(T, 2.2)
    S.text(d, (520, 600), f"day {max(1, days)}", 54, S.TXT, "Bold", "mm", k=kd)
    for q in range(4):
        kk = kin(T, 6.6 + q * 0.25)
        file_icon(d, 250 + q * 150, 680, 64, S.ACCENT, kk)
        tick_mark(d, (322 + q * 150, 690), 40, OK, kin(T, 7.0 + q * 0.25))
    items = [("RAM: forgets in moments", "the computer's working memory", BAD),
             ("SSD: remembers for years", "no power needed", OK),
             ("The trick", "electrons, locked in a tiny box", TRAP)]
    for q, (a, b, col) in enumerate(items):
        st = 2.6 + q * 1.5
        kk = kin(T, st)
        if kk <= 0.01: continue
        card(d, 1030, 280 + q * 170 + drop(T, st, 40), 780, 145, a, b, col, kk, 44, 30)
    if T > 8.4:
        stamp(d, (1420, 830), "HOW?", S.HILITE, 52, 6, kin(T, 8.4), popk(T, 8.4))

ROUTE = [("1", "Switch", "one transistor", CHAN), ("2", "Trap", "a floating gate", TRAP),
         ("3", "Write", "push electrons in, pull them out", ELEC), ("4", "Read", "and squeeze in more bits", S.EXTRA),
         ("5", "Chip", "strings, pages, blocks, layers", CG), ("6", "Controller", "the brain that hides the quirks", OK)]

def s_route(d, t, dur):
    S.chrome(d, "", "Built up in six layers", "A switch, a trap, writing, reading, the chip, and the controller.", t, dur)
    T = tl(t, dur)
    hi = int(t / 1.2) % 6 if T > 5.6 else -1
    for q, (n, a, b, c) in enumerate(ROUTE):
        st = 0.4 + q * 0.8
        kk = kin(T, st, 0.35)
        if kk <= 0.01: continue
        y = 250 + q * 100 + drop(T, st, 30)
        S.box(d, (620, y, 1760, y + 86), S.PANEL, c if q == hi else None, 22, 5, kk)
        S.circle(d, (675, y + 43), 28, c, None, k=kk, shadow=False)
        S.text(d, (675, y + 43), n, 32, S.ON_ACCENT, "Bold", "mm", k=kk)
        S.text(d, (730, y + 43), a, 44, S.TXT, "Bold", "lm", k=kk)
        S.text(d, (1010, y + 43), b, 34, S.DIM, "SemiBold", "lm", k=kk)
        # build-up tower on the left, one block per layer, bottom first
        by = 790 - q * 92 + drop(T, st, 80)
        S.box(d, (170, by, 520, by + 80), c, None, 16, 0, kk)
        S.text(d, (345, by + 40), a, 36, S.ON_ACCENT, "Bold", "mm", k=kk)

# ---------- STEP 1: SWITCH ----------
def s_ram(d, t, dur):
    S.chrome(d, step_title(1, "SWITCH"), "Why RAM forgets", "Working memory keeps each bit as charge in a tiny, leaky bucket. It must be topped up constantly. Power off: gone.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    panel(d, (110, 260, 900, 860), "ONE RAM CELL", S.DIM, k, 28)
    # switch + capacitor
    S.line(d, [(200, 420), (380, 420)], S.LINE, 6, k)
    S.box(d, (380, 380, 470, 460), CG, None, 12, 0, k)
    S.text(d, (425, 420), "switch", 22, S.ON_ACCENT, "Bold", "mm", k=k)
    S.line(d, [(470, 420), (560, 420), (560, 500)], S.LINE, 6, k)
    S.text(d, (200, 380), "bit line", 26, S.DIM, "Bold", "lm", k=k)
    bx0, bx1, by0, by1 = 470, 650, 520, 800
    S.line(d, [(bx0, by0), (bx0, by1), (bx1, by1), (bx1, by0)], S.LINE, 6, k)
    # level: leaks, refreshed, then power off
    off = T > 8.0
    if not off:
        ph = (max(0, T - 1.0) % 2.0) / 2.0
        lvl = 1 - 0.55 * ph if T > 1.0 else 1
    else:
        lvl = 0.45 * (1 - prog(T, 8.0, 9.2))
    top = by1 - (by1 - by0 - 10) * lvl
    if lvl > 0.02: S.box(d, (bx0 + 6, top, bx1 - 6, by1 - 6), mix(S.PANEL, ELEC, 0.55), None, 8, 0, k, shadow=False)
    for q in range(int(10 * lvl)):
        electron(d, (bx0 + 30 + (q % 4) * 40, by1 - 30 - (q // 4) * 40), 13, k)
    # leaking drips
    if T > 1.0 and not off:
        u = (T * 1.3) % 1
        electron(d, (bx1 + 30 + 60 * u, by1 - 40 + 50 * u), 10, k * (1 - u))
    S.text(d, (560, 830), "a tiny capacitor", 26, S.DIM, "Bold", "mm", k=k)
    if T > 1.0 and not off and ((T - 1.0) % 2.0) < 0.35:
        S.pill(d, (760, 600), "top up!", 30, OK, k)
    if off:
        S.pill(d, (760, 600), "power off", 30, BAD, k)
    items = [("Charge in a bucket", "full = 1, empty = 0", ELEC), ("It leaks", "so it's refreshed many times a second", S.HILITE),
             ("Power off", "the charge drains away", BAD)]
    for q, (a, b, col) in enumerate(items):
        st = 1.4 + q * 2.6
        kk = kin(T, st)
        if kk <= 0.01: continue
        card(d, 960, 290 + q * 175 + drop(T, st, 30), 850, 145, a, b, col, kk, 44, 30)

def s_switch(d, t, dur):
    S.chrome(d, step_title(1, "SWITCH"), "A transistor is a switch", "Put a positive voltage on the gate, and it pulls electrons into a thin channel. Current flows: the switch is on.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    vg = prog(T, 3.0, 5.0)
    chan = clamp((vg - 0.5) * 2.5)
    b = transistor(d, 620, 330, 820, k, fg=False, chan=chan, flow=t)
    cg = b["cg"]
    S.line(d, [((cg[0] + cg[2]) / 2, cg[1]), ((cg[0] + cg[2]) / 2, 280)], S.LINE, 5, k)
    S.text(d, ((cg[0] + cg[2]) / 2 + 20, 290), "gate", 30, S.TXT, "Bold", "lm", k=k)
    ox = b["tox"]
    S.pill(d, (ox[2] + 170, ox[1] - 40), "insulator", 24, mix(OXIDE, S.TXT, 0.55), kin(T, 1.4))
    S.line(d, [(ox[2] + 60, ox[1] - 20), (ox[2] - 8, (ox[1] + ox[3]) / 2)], mix(OXIDE, S.TXT, 0.55), 4, kin(T, 1.4))
    kp = kin(T, 2.0)
    panel(d, (1160, 270, 1800, 860), "GATE VOLTAGE", S.DIM, kp, 28)
    S.box(d, (1220, 340, 1740, 380), FRESH, None, 18, 0, kp, shadow=False)
    S.box(d, (1220, 340, 1220 + 520 * max(0.03, vg), 380), mix(CG, S.BAD, 0.4), None, 18, 0, kp, shadow=False)
    S.text(d, (1220, 420), "0 V", 28, S.DIM, "Bold", "lm", k=kp)
    S.text(d, (1740, 420), "positive", 28, S.DIM, "Bold", "rm", k=kp)
    on = chan > 0.5
    S.circle(d, (1480, 610), 120, mix(S.PANEL, S.HILITE, 0.9 if on else 0.08), (200, 190, 170), 4, k=kp)
    S.text(d, (1480, 610), "ON" if on else "OFF", 64, S.ON_ACCENT if on else S.DIM, "Bold", "mm", k=kp)
    S.text(d, (1480, 800), "current flows" if on else "no current", 34, CHAN if on else S.DIM, "Bold", "mm", k=kp)

def s_threshold(d, t, dur):
    S.chrome(d, step_title(1, "SWITCH"), "The threshold voltage", "Below a certain gate voltage, almost nothing flows. Above it, the switch turns on. That point is the threshold.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    x0, x1, yb, yt = 200, 1100, 800, 320
    S.line(d, [(x0, yt - 20), (x0, yb), (x1, yb)], S.LINE, 5, k)
    S.arrow(d, (x1 - 10, yb), (x1 + 30, yb), S.LINE, 5, k)
    S.text(d, ((x0 + x1) / 2, yb + 40), "gate voltage", 32, S.DIM, "Bold", "mm", k=k)
    S.text(d, (x0 - 20, yt - 30), "current", 32, S.DIM, "Bold", "lm", k=k)
    vt = 560
    xs = np.linspace(x0, x1, 120)
    def curve(x): return yb - 6 if x < vt else yb - 6 - min(440, (x - vt) * 1.25)
    pts = [(x, curve(x)) for x in xs]
    u = prog(T, 1.0, 5.0)
    g = grow(pts, u)
    if len(g) > 1: S.line(d, g, CHAN, 8, k)
    if u > 0: dot(d, g[-1], 14, CHAN, k)
    kv = kin(T, 5.2)
    dashed(d, (vt, yt), (vt, yb), S.HILITE, 5, kv)
    S.pill(d, (vt, yt - 10), "threshold", 30, S.HILITE, kv)
    S.text(d, ((x0 + vt) / 2, yb - 60), "OFF", 44, S.DIM, "Bold", "mm", k=kv)
    S.text(d, ((vt + x1) / 2 + 80, yb - 60), "ON", 44, CHAN, "Bold", "mm", k=kv)
    items = [("Below the threshold", "the switch stays off", S.DIM), ("Above it", "the switch turns on", CHAN),
             ("Keep an eye on this", "it's about to move", TRAP)]
    for q, (a, b, col) in enumerate(items):
        st = 2.0 + q * 2.4
        kk = kin(T, st)
        if kk <= 0.01: continue
        card(d, 1220, 290 + q * 175 + drop(T, st, 30), 600, 145, a, b, col, kk, 40, 28)

# ---------- STEP 2: TRAP ----------
def s_fg(d, t, dur):
    S.chrome(d, step_title(2, "TRAP"), "Add a floating gate", "Flash adds a second gate, buried in insulator and wired to nothing. Electrons put in there have nowhere to go.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    fgk = popk(T, 1.4)
    ne = int(12 * prog(T, 5.0, 7.0))
    b = transistor(d, 600, 300, 840, k, fg=True, fg_k=fgk, ne=ne)
    fb = b["fg"]
    kl = kin(T, 2.4)
    S.line(d, [(fb[0] - 10, (fb[1] + fb[3]) / 2), (fb[0] - 90, (fb[1] + fb[3]) / 2)], TRAP, 5, kl)
    S.text(d, (fb[0] - 100, (fb[1] + fb[3]) / 2), "floating gate", 30, TRAP, "Bold", "rm", k=kl)
    S.line(d, [(fb[2] + 8, b["tox"][1] + 8), (fb[2] + 110, fb[1] - 40)], mix(OXIDE, S.TXT, 0.55), 4, kl)
    S.line(d, [(fb[2] - 20, fb[1] - 8), (fb[2] + 110, fb[1] - 40)], mix(OXIDE, S.TXT, 0.55), 4, kl)
    S.text(d, (fb[2] + 120, fb[1] - 40), "insulator", 30, mix(OXIDE, S.TXT, 0.7), "Bold", "lm", k=kl)
    items = [("A trap", "an island of conductor", TRAP), ("Sealed in", "insulator above and below", mix(OXIDE, S.TXT, 0.5)),
             ("Electrons stay put", "with the power off", ELEC)]
    for q, (a, b2, col) in enumerate(items):
        st = 3.0 + q * 2.0
        kk = kin(T, st)
        if kk <= 0.01: continue
        card(d, 1180, 290 + q * 175 + drop(T, st, 30), 640, 145, a, b2, col, kk, 42, 28)

def s_shift(d, t, dur):
    S.chrome(d, step_title(2, "TRAP"), "Trapped charge moves the threshold", "Trapped electrons push back against the control gate, so it needs a higher voltage to switch on.", t, dur)
    T = tl(t, dur)
    for q, (ne, name, bit, col) in enumerate(((0, "empty trap", "1", ONE), (12, "electrons trapped", "0", ZERO))):
        st = 0.3 + q * 2.4
        kk = kin(T, st)
        cx = 500 + q * 920
        rv = prog(T, 5.0, 6.0)
        chan = rv if q == 0 else 0
        transistor(d, cx, 290, 620, kk, fg=True, ne=ne, chan=chan, flow=t if q == 0 else None, labels=True, lab_size=22)
        S.text(d, (cx, 262), name, 34, S.TXT, "Bold", "mm", k=kk)
        # threshold scale
        ax0, ax1, ay = cx - 300, cx + 300, 760
        S.line(d, [(ax0, ay), (ax1, ay)], S.LINE, 4, kk)
        S.text(d, (ax0, ay + 30), "threshold", 24, S.DIM, "Bold", "lm", k=kk)
        vt = ax0 + (170 if q == 0 else 470)
        S.circle(d, (vt, ay), 16, col, None, k=kk)
        kr = kin(T, 5.0)
        rx = ax0 + 320
        dashed(d, (rx, ay - 50), (rx, ay + 20), S.TXT, 4, kr)
        S.text(d, (rx + 10, ay - 60), "same gate voltage", 22, S.TXT, "Bold", "mm", k=kr)
        ko = kin(T, 6.4 + q * 0.8)
        S.pill(d, (cx, 830), ("switches on: reads 1" if q == 0 else "stays off: reads 0"), 30, col, ko)

def s_retention(d, t, dur):
    S.chrome(d, step_title(2, "TRAP"), "How long does it last?", "The insulator is only nanometres thick, but electrons leak through very slowly. Heat and wear speed it up.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    # energy well: electrons sitting behind tall walls
    panel(d, (110, 260, 900, 860), "THE TRAP, AS A WELL", S.DIM, k, 28)
    S.box(d, (230, 360, 320, 780), OXIDE, None, 10, 0, k, shadow=False)
    S.box(d, (690, 360, 780, 780), OXIDE, None, 10, 0, k, shadow=False)
    S.box(d, (320, 700, 690, 780), TRAP, None, 10, 0, k, shadow=False)
    S.text(d, (275, 820), "insulator", 24, S.DIM, "Bold", "mm", k=k)
    S.text(d, (735, 820), "insulator", 24, S.DIM, "Bold", "mm", k=k)
    for q in range(10):
        jx = 360 + (q % 5) * 70 + 8 * math.sin(t * 3 + q)
        jy = 660 - (q // 5) * 40 + 6 * math.cos(t * 2.4 + q * 1.7)
        electron(d, (jx, jy), 15, k)
    # one rare escape
    ue = prog(T, 6.0, 8.0)
    if ue > 0:
        electron(d, (690 + 150 * ue, 660 - 40 * math.sin(ue * math.pi)), 15, k * (1 - prog(T, 9.0, 9.6)))
        S.text(d, (830, 560), "rare", 28, BAD, "Bold", "mm", k=kin(T, 6.4))
    items = [("A few nanometres", "of insulator on each side", mix(OXIDE, S.TXT, 0.5)),
             ("Leaks very slowly", "specs often promise at least a year", ELEC),
             ("Fresh drive, cool room", "usually far longer", OK)]
    for q, (a, b, col) in enumerate(items):
        st = 1.6 + q * 2.4
        kk = kin(T, st)
        if kk <= 0.01: continue
        card(d, 960, 290 + q * 175 + drop(T, st, 30), 850, 145, a, b, col, kk, 42, 28)

# ---------- STEP 3: WRITE ----------
def s_program(d, t, dur):
    S.chrome(d, step_title(3, "WRITE"), "Programming: tunnel in", "A high voltage on the control gate pulls electrons up from the silicon, straight through the insulator, into the trap.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    hv = prog(T, 1.4, 2.0)
    ne = int(12 * prog(T, 2.4, 8.4))
    b = transistor(d, 600, 330, 840, k, fg=True, ne=ne, chan=0.5 * hv, cg_glow=hv)
    fb, tox = b["fg"], b["tox"]
    if 2.4 < T < 8.6:
        for q in range(4):
            u = ((T - 2.4) * 0.9 + q / 4) % 1
            x = fb[0] + 60 + q * (fb[2] - fb[0] - 120) / 3
            y = b["sub_top"] + 10 - (b["sub_top"] + 10 - fb[3] + 20) * u
            electron(d, (x, y), 12, k * (1 - u * 0.3))
    cg = b["cg"]
    S.pill(d, ((cg[0] + cg[2]) / 2, cg[1] - 40), "+ high voltage", 30, S.BAD, kin(T, 1.4))
    items = [("High voltage on top", "typically 15 to 20 volts", S.BAD), ("Electrons tunnel", "through the insulator, not over it", ELEC),
             ("A quantum effect", "possible only because it's so thin", S.EXTRA)]
    for q, (a, b2, col) in enumerate(items):
        st = 2.0 + q * 2.4
        kk = kin(T, st)
        if kk <= 0.01: continue
        card(d, 1180, 290 + q * 175 + drop(T, st, 30), 640, 145, a, b2, col, kk, 40, 28)

def s_erase(d, t, dur):
    S.chrome(d, step_title(3, "WRITE"), "Erasing: tunnel out", "Flip it around: a high voltage on the silicon underneath pulls the electrons back out. That's done to a whole block at once.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    hv = prog(T, 1.4, 2.0)
    ne = 12 - int(12 * prog(T, 2.4, 7.4))
    b = transistor(d, 600, 330, 840, k, fg=True, ne=ne, sub_glow=hv)
    fb = b["fg"]
    if 2.4 < T < 7.6:
        for q in range(4):
            u = ((T - 2.4) * 0.9 + q / 4) % 1
            x = fb[0] + 60 + q * (fb[2] - fb[0] - 120) / 3
            y = fb[3] - 20 + (b["sub_top"] + 40 - fb[3] + 20) * u
            electron(d, (x, y), 12, k * (1 - u * 0.4))
    sb = b["sub"]
    S.pill(d, ((sb[0] + sb[2]) / 2, sb[3] + 40), "+ high voltage", 30, S.BAD, kin(T, 1.4))
    items = [("High voltage below", "on the silicon", S.BAD), ("Electrons tunnel out", "the trap is empty again: 1", ONE),
             ("A whole block at once", "said to be where 'flash' got its name", S.HILITE)]
    for q, (a, b2, col) in enumerate(items):
        st = 2.0 + q * 2.4
        kk = kin(T, st)
        if kk <= 0.01: continue
        card(d, 1180, 290 + q * 175 + drop(T, st, 30), 640, 145, a, b2, col, kk, 40, 28)

def s_wear(d, t, dur):
    S.chrome(d, step_title(3, "WRITE"), "Every trip wears it out", "Each program and erase damages the insulator a little. After enough cycles, a cell can't hold its charge reliably.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    u = prog(T, 1.0, 8.0)
    ne = 12 if int(T * 1.6) % 2 == 0 else 0
    transistor(d, 560, 330, 760, k, fg=True, ne=ne if T < 8.0 else 12, ox_damage=int(26 * u))
    kp = kin(T, 0.8)
    panel(d, (1080, 270, 1800, 520), "PROGRAM / ERASE CYCLES", S.DIM, kp, 26)
    cyc = int(3000 * u)
    S.text(d, (1440, 380), f"{cyc:,}", 72, S.TXT, "Bold", "mm", k=kp)
    S.box(d, (1130, 450, 1750, 480), FRESH, None, 14, 0, kp, shadow=False)
    S.box(d, (1130, 450, 1130 + 620 * max(0.02, u), 480), mix(OK, BAD, u), None, 14, 0, kp, shadow=False)
    S.pill(d, (1440, 560), "example drive", 24, S.LINE, kp)
    items = [("Typical rating", "about a thousand to a few thousand", S.HILITE), ("The fix", "spread writes across every cell", OK)]
    for q, (a, b, col) in enumerate(items):
        st = 4.0 + q * 2.6
        kk = kin(T, st)
        if kk <= 0.01: continue
        card(d, 1080, 620 + q * 130 + drop(T, st, 30) - 20, 720, 115, a, b, col, kk, 36, 26)
    S.text(d, (560, 820), "damage builds up in the insulator", 30, S.DIM, "Bold", "mm", k=kin(T, 2.0))

# ---------- STEP 4: READ ----------
def s_read(d, t, dur):
    S.chrome(d, step_title(4, "READ"), "Reading: a yes or no question", "Apply a read voltage between the two thresholds. If current flows, it's a 1. If not, it's a 0.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    which = 0 if (T % 6) < 3 else 1
    if T < 3.5: which = 0
    rv = prog(T, 1.2, 1.8)
    ne = 0 if which == 0 else 12
    chan = rv if which == 0 else 0
    transistor(d, 470, 320, 660, k, fg=True, ne=ne, chan=chan, flow=t, lab_size=22)
    S.pill(d, (470, 280), "read voltage", 28, S.TXT, kin(T, 1.2))
    on = which == 0 and rv > 0.5
    S.pill(d, (470, 820), "current flows: 1" if on else "no current: 0", 34, ONE if on else ZERO, kin(T, 1.8))
    # threshold histogram
    kp = kin(T, 2.2)
    panel(d, (920, 270, 1800, 800), "MANY CELLS", S.DIM, kp, 28)
    bump_curve(d, 980, 1740, 680, 260, [1180, 1540], 60, [ONE, ZERO], kp)
    S.text(d, (1180, 720), "1", 40, ONE, "Bold", "mm", k=kp)
    S.text(d, (1540, 720), "0", 40, ZERO, "Bold", "mm", k=kp)
    S.text(d, (1360, 760), "threshold voltage", 26, S.DIM, "Bold", "mm", k=kp)
    kr = kin(T, 4.0)
    dashed(d, (1360, 360), (1360, 690), S.TXT, 5, kr)
    S.pill(d, (1360, 340), "read here", 26, S.TXT, kr)

LVL_COLS = [S.ACCENT, S.BLUE, S.EXTRA, S.HILITE, S.BAD, S.GOOD, (200, 120, 160), (120, 120, 140)]

def s_levels(d, t, dur):
    S.chrome(d, step_title(4, "READ"), "More than one bit per cell", "Don't just ask full or empty: ask how full. Four levels store 2 bits, eight store 3, sixteen store 4.", t, dur)
    T = tl(t, dur)
    rows = [("SLC", "1 bit", 2), ("MLC", "2 bits", 4), ("TLC", "3 bits", 8), ("QLC", "4 bits", 16)]
    for q, (name, bits, n) in enumerate(rows):
        st = 0.5 + q * 2.0
        kk = kin(T, st)
        if kk <= 0.01: continue
        y = 260 + q * 150 + drop(T, st, 20)
        S.box(d, (110, y, 1810, y + 135), S.PANEL, None, 20, 0, kk)
        S.text(d, (150, y + 50), name, 46, S.TXT, "Bold", "lm", k=kk)
        S.text(d, (150, y + 100), bits, 28, S.DIM, "Bold", "lm", k=kk)
        S.text(d, (330, y + 68), f"{n} levels", 32, S.TXT, "SemiBold", "lm", k=kk)
        x0, x1 = 560, 1760
        cs = [x0 + 40 + (x1 - x0 - 80) * (i + 0.5) / n for i in range(n)]
        sig = (x1 - x0) / n * 0.17
        bump_curve(d, x0, x1, y + 118, 92, cs, sig, [LVL_COLS[i % 8] for i in range(n)], kk)

def s_tradeoff(d, t, dur):
    S.chrome(d, step_title(4, "READ"), "More bits, more trade-offs", "More bits per cell is cheaper, but the levels crowd together. Writes are slower, errors more likely, wear faster.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    panel(d, (110, 260, 860, 860), "SAME CELLS, MORE DATA", S.DIM, k, 26)
    for q, (name, n) in enumerate((("SLC", 1), ("MLC", 2), ("TLC", 3), ("QLC", 4))):
        kk = kin(T, 0.6 + q * 0.4)
        x = 180 + q * 170
        hgt = 110 * n
        S.box(d, (x, 780 - hgt, x + 110, 780), mix(S.PANEL, CHAN, 0.3 + 0.17 * n), None, 12, 0, kk)
        S.text(d, (x + 55, 815), name, 30, S.TXT, "Bold", "mm", k=kk)
        S.text(d, (x + 55, 760 - hgt), f"{n}x", 30, S.TXT, "Bold", "mm", k=kk)
    items = [("Cheaper per gigabyte", "more data from the same silicon", OK), ("Levels close together", "slower, careful writes; more errors", BAD),
             ("Wears out sooner", "fewer program / erase cycles", BAD), ("A clever fix: SLC cache", "write fast, 1 bit per cell, pack later", S.ACCENT)]
    for q, (a, b, col) in enumerate(items):
        st = 1.8 + q * 2.0
        kk = kin(T, st)
        if kk <= 0.01: continue
        card(d, 920, 270 + q * 145 + drop(T, st, 30), 890, 125, a, b, col, kk, 38, 27)

# ---------- STEP 5: CHIP ----------
def s_string(d, t, dur):
    S.chrome(d, step_title(5, "CHIP"), "Cells in a string", "Flash cells are chained in series. To read one, every other cell is switched fully on, so only the chosen cell decides.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    n = 8
    x0, x1, yc = 300, 1620, 520
    S.line(d, [(160, yc), (1760, yc)], S.LINE, 6, k)
    S.box(d, (100, yc - 40, 220, yc + 40), S.ACCENT, None, 12, 0, k)
    S.text(d, (160, yc), "bit line", 22, S.ON_ACCENT, "Bold", "mm", k=k)
    S.box(d, (1700, yc - 40, 1820, yc + 40), CG, None, 12, 0, k)
    S.text(d, (1760, yc), "ground", 22, S.ON_ACCENT, "Bold", "mm", k=k)
    target = 4
    pv = prog(T, 3.0, 4.0)
    for q in range(n):
        cx = x0 + (x1 - x0) * (q + 0.5) / n
        kk = kin(T, 0.5 + q * 0.15)
        charged = q in (1, 2, 6)
        S.box(d, (cx - 58, yc - 150, cx + 58, yc - 100), CG, None, 10, 0, kk, shadow=False)
        S.box(d, (cx - 58, yc - 92, cx + 58, yc - 40), TRAP, None, 10, 0, kk, shadow=False)
        if charged:
            for e in range(3): electron(d, (cx - 32 + e * 32, yc - 66), 10, kk)
        on = (q != target and pv > 0.5) or (q == target and T > 5.4 and not charged)
        S.box(d, (cx - 62, yc - 16, cx + 62, yc + 16), mix(SUB, CHAN, 0.9 if on else 0.0), None, 8, 0, kk, shadow=False)
        S.text(d, (cx, yc - 180), f"WL{q}", 24, S.DIM, "Bold", "mm", k=kk)
        if q == target:
            outline(d, (cx - 74, yc - 200, cx + 74, yc + 30), S.HILITE, 18, 5, kin(T, 2.0))
            S.pill(d, (cx, yc + 90), "read voltage", 24, S.HILITE, kin(T, 4.6))
    S.pill(d, (900, yc + 180), "all the others: pass voltage, fully on", 28, CHAN, kin(T, 3.0))
    if T > 6.2:
        S.arrow(d, (1500, yc + 60), (400, yc + 60), CHAN, 6, kin(T, 6.2))
        S.text(d, (950, yc + 240), "current flows only if the chosen cell is on", 34, S.TXT, "Bold", "mm", k=kin(T, 6.6))
    S.text(d, (950, 830), "In series, like the inputs of a NAND logic gate: that's why it's called NAND flash", 30, S.DIM, "Bold", "mm", k=kin(T, 8.0))

def s_pages(d, t, dur):
    S.chrome(d, step_title(5, "CHIP"), "Pages and blocks", "Writing happens a page at a time. Erasing happens a whole block at a time. And a written page can't simply be overwritten.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    cols, rows = 16, 10
    gx, gy, cw, chh = 140, 270, 50, 52
    written = int(prog(T, 1.6, 5.0) * 6)
    erase = prog(T, 9.0, 9.8)
    for r in range(rows):
        for c in range(cols):
            col = FRESH
            if r < written: col = mix(S.PANEL, ELEC, 0.5 + 0.35 * ((r * 7 + c * 3) % 5 == 0))
            col = mix(col, FRESH, erase)
            S.box(d, (gx + c * cw + 3, gy + r * chh + 3, gx + (c + 1) * cw - 3, gy + (r + 1) * chh - 3), col, None, 6, 0, k, shadow=False)
    kp = kin(T, 1.4)
    pr = min(rows - 1, max(0, written - 1))
    outline(d, (gx - 6, gy + pr * chh - 2, gx + cols * cw + 6, gy + (pr + 1) * chh + 2), ELEC, 10, 5, kp * (1 - erase))
    S.text(d, (gx + cols * cw + 30, gy + pr * chh + chh / 2), "a page", 34, ELEC, "Bold", "lm", k=kp * (1 - erase))
    kb = kin(T, 7.6)
    outline(d, (gx - 18, gy - 16, gx + cols * cw + 18, gy + rows * chh + 16), S.BAD, 20, 6, kb)
    S.text(d, (gx + cols * cw / 2, gy + rows * chh + 50), "a block: erased all at once", 34, S.BAD, "Bold", "mm", k=kb)
    # try to overwrite page 2
    if 5.4 < T < 9.0:
        ko = kin(T, 5.4)
        outline(d, (gx - 6, gy + 2 * chh - 2, gx + cols * cw + 6, gy + 3 * chh + 2), S.HILITE, 10, 5, ko)
        cross_mark(d, (gx + cols * cw + 70, gy + 2.5 * chh), 50, S.BAD, ko)
    items = [("Write: one page", "typically kilobytes", ELEC), ("Overwrite?", "no: a page must be erased first", S.HILITE),
             ("Erase: one block", "hundreds of pages, megabytes", S.BAD)]
    for q, (a, b, col) in enumerate(items):
        st = 2.0 + q * 2.8
        kk = kin(T, st)
        if kk <= 0.01: continue
        card(d, 1180, 290 + q * 175 + drop(T, st, 30), 640, 145, a, b, col, kk, 40, 28)

def s_3d(d, t, dur):
    S.chrome(d, step_title(5, "CHIP"), "Stack it up: 3D flash", "Modern chips stand the strings on end and stack cells in layers, a hundred or more high, like a tower block.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    n = 1 + int(11 * prog(T, 0.8, 5.0))
    ox, oy = 210, 800
    wv, dv, th = 560, 220, 30
    def slab(y, col, kk):
        p = [(ox, y), (ox + wv, y), (ox + wv + dv, y - dv * 0.5), (ox + dv, y - dv * 0.5)]
        poly(d, p, col, kk, shadow=False)
        poly(d, [(ox, y), (ox + wv, y), (ox + wv, y + th), (ox, y + th)], mix(col, (60, 60, 80), 0.25), kk, shadow=False)
        poly(d, [(ox + wv, y), (ox + wv + dv, y - dv * 0.5), (ox + wv + dv, y - dv * 0.5 + th), (ox + wv, y + th)], mix(col, (60, 60, 80), 0.4), kk, shadow=False)
    for q in range(n):
        y = oy - q * 42
        slab(y, CG if q % 2 == 0 else OXIDE, k)
    kp = kin(T, 5.4)
    if kp > 0.01:
        top = oy - (n - 1) * 42
        for i in range(3):
            for j in range(4):
                px = ox + 90 + j * 130 + i * dv * 0.32
                py = top - dv * 0.16 - i * dv * 0.16
                S.box(d, (px - 14, py, px + 14, oy + th), mix(CHAN, S.PANEL, 0.2), None, 8, 0, kp, shadow=False)
                d.ellipse([px - 16, py - 8, px + 16, py + 8], fill=S.fade(CHAN, kp))
    S.text(d, (ox + wv / 2 + 60, oy + 70), f"layers: {n}" if n < 12 else "layers: 100+", 36, S.TXT, "Bold", "mm", k=k)
    items = [("Layers of cells", "word lines, stacked up", CG), ("Strings through them", "vertical channels, like lift shafts", CHAN),
             ("Most trap charge in", "an insulating layer: same idea", TRAP)]
    for q, (a, b, col) in enumerate(items):
        st = 2.0 + q * 2.4
        kk = kin(T, st)
        if kk <= 0.01: continue
        card(d, 1120, 290 + q * 175 + drop(T, st, 30), 700, 145, a, b, col, kk, 40, 28)

# ---------- STEP 6: CONTROLLER ----------
def s_ftl(d, t, dur):
    S.chrome(d, step_title(6, "CONTROLLER"), "The controller keeps a map", "To change data, the controller writes a fresh page elsewhere, updates its map, and marks the old page stale.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    panel(d, (110, 260, 600, 860), "YOUR FILE", S.DIM, k, 28)
    for q in range(4):
        y = 330 + q * 120
        hl = q == 2 and T > 2.0
        S.box(d, (160, y, 550, y + 90), mix(S.PANEL, S.HILITE, 0.35) if hl else FRESH, None, 14, 0, k, shadow=False)
        S.text(d, (190, y + 45), f"part {q + 1}", 34, S.TXT, "Bold", "lm", k=k)
        S.text(d, (520, y + 45), "edited!" if hl and T > 2.0 else "", 26, S.HILITE, "Bold", "rm", k=kin(T, 2.0))
    panel(d, (1180, 260, 1800, 860), "FLASH PAGES", S.DIM, k, 28)
    slots = [(1230 + (i % 4) * 140, 330 + (i // 4) * 105) for i in range(20)]
    home = [3, 8, 13, 17]
    moved = T > 4.6
    newslot = 6
    for i, (x, y) in enumerate(slots):
        col = FRESH
        if i in home: col = mix(S.PANEL, ELEC, 0.55)
        if moved and i == home[2]: col = STALE
        if moved and i == newslot: col = mix(S.PANEL, S.HILITE, 0.75 * kin(T, 4.6))
        S.box(d, (x, y, x + 120, y + 85), col, None, 10, 0, k, shadow=False)
        if moved and i == home[2]:
            S.text(d, (x + 60, y + 42), "stale", 24, S.DIM, "Bold", "mm", k=k)
    # map arrows
    S.box(d, (690, 400, 1090, 720), S.PANEL, None, 22, 0, kin(T, 1.0))
    S.text(d, (890, 440), "the map", 32, OK, "Bold", "mm", k=kin(T, 1.0))
    for q in range(4):
        y0 = 375 + q * 120
        tgt = home[q] if not (moved and q == 2) else newslot
        x1, y1 = slots[tgt][0], slots[tgt][1] + 42
        col = S.HILITE if (moved and q == 2) else mix(S.PANEL, ELEC, 0.7)
        S.text(d, (890, 500 + q * 52), f"part {q + 1} -> page {tgt}", 26, col if q == 2 and moved else S.TXT, "Bold", "mm", k=kin(T, 1.4))
        S.line(d, [(550, y0), (690, 380 + q * 40 + 120)], mix(S.PANEL, S.LINE, 0.3), 3, kin(T, 1.4))
        S.arrow(d, (1090, 500 + q * 52), (x1, y1), col, 4, kin(T, 1.4))
    if T > 7.0:
        stamp(d, (890, 790), "no erase needed (yet)", OK, 32, 4, kin(T, 7.0), popk(T, 7.0))

def s_gc(d, t, dur):
    S.chrome(d, step_title(6, "CONTROLLER"), "Garbage collection and TRIM", "When a block is mostly stale, the controller copies its good pages to a new block, then erases the old one.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    valid = [1, 4, 6]
    def block(x, title, kk):
        panel(d, (x, 270, x + 420, 780), title, S.DIM, kk, 28)
    block(140, "OLD BLOCK", k)
    block(720, "NEW BLOCK", kin(T, 1.2))
    cp = prog(T, 2.0, 5.0)
    er = prog(T, 6.0, 6.8)
    for i in range(8):
        y = 330 + i * 54
        if i in valid: col = mix(S.PANEL, ELEC, 0.55)
        else: col = STALE
        col = mix(col, FRESH, er)
        S.box(d, (180, y, 520, y + 44), col, None, 8, 0, k, shadow=False)
        if er < 0.5:
            S.text(d, (350, y + 22), "good" if i in valid else "stale", 22, S.TXT if i in valid else S.DIM, "Bold", "mm", k=k)
    for j, i in enumerate(valid):
        u = clamp(cp * 3 - j)
        y0, y1 = 330 + i * 54, 330 + j * 54
        if u > 0:
            x = 180 + (760 - 180) * u; y = y0 + (y1 - y0) * u
            S.box(d, (x, y, x + 340, y + 44), mix(S.PANEL, ELEC, 0.55), None, 8, 0, kin(T, 2.0), shadow=False)
    for j in range(3, 8):
        S.box(d, (760, 330 + j * 54, 1100, 374 + j * 54), FRESH, None, 8, 0, kin(T, 1.2), shadow=False)
    if T > 6.0:
        stamp(d, (330, 820), "erased: ready to reuse", OK, 30, -3, kin(T, 6.0), popk(T, 6.0))
    kt = kin(T, 7.4)
    panel(d, (1220, 270, 1800, 780), "TRIM", S.ACCENT, kt, 30)
    S.text(d, (1250, 360), "When you delete a file,", 30, S.TXT, "Bold", "lm", k=kt)
    S.text(d, (1250, 405), "the computer tells the", 30, S.TXT, "Bold", "lm", k=kt)
    S.text(d, (1250, 450), "drive which pages are", 30, S.TXT, "Bold", "lm", k=kt)
    S.text(d, (1250, 495), "no longer needed.", 30, S.TXT, "Bold", "lm", k=kt)
    S.text(d, (1250, 580), "Less copying, faster", 30, OK, "Bold", "lm", k=kin(T, 8.4))
    S.text(d, (1250, 625), "writes, less wear.", 30, OK, "Bold", "lm", k=kin(T, 8.4))

def s_wearlevel(d, t, dur):
    S.chrome(d, step_title(6, "CONTROLLER"), "Wear levelling", "The controller spreads writes evenly over every block, and keeps spare blocks in reserve to swap in for worn ones.", t, dur)
    T = tl(t, dur)
    rng = np.random.default_rng(3)
    nb = 14
    for q, (title, hot) in enumerate((("WITHOUT", True), ("WITH WEAR LEVELLING", False))):
        st = 0.4 + q * 3.4
        kk = kin(T, st)
        x0 = 120 + q * 860
        panel(d, (x0, 270, x0 + 820, 780), title, BAD if hot else OK, kk, 28)
        u = prog(T, st + 0.4, st + 3.0)
        for b in range(nb):
            if hot: hgt = (380 if b in (2, 3) else 30 + 20 * rng.random()) * u
            else: hgt = (150 + 20 * rng.random()) * u
            x = x0 + 40 + b * 54
            col = BAD if hgt > 300 else (S.HILITE if hgt > 200 else mix(S.PANEL, OK, 0.7))
            S.box(d, (x, 740 - max(4, hgt), x + 40, 740), col, None, 6, 0, kk, shadow=False)
        S.text(d, (x0 + 410, 815), "erase count per block", 28, S.DIM, "Bold", "mm", k=kk)
        if hot and u > 0.95:
            S.pill(d, (x0 + 520, 360), "worn out early!", 28, BAD, kk)
        if not hot and u > 0.95:
            S.pill(d, (x0 + 520, 360), "even wear", 28, OK, kk)

def s_ecc(d, t, dur):
    S.chrome(d, step_title(6, "CONTROLLER"), "Error correction", "Every page stores extra check bits. The controller uses them to find and fix flipped bits before you ever see them.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    bits = "1011001110100101"
    flips = {3, 11}
    fixed = T > 6.2
    x0, y0, bw = 160, 340, 72
    S.text(d, (x0, y0 - 40), "data", 30, S.DIM, "Bold", "lm", k=k)
    for i, b in enumerate(bits):
        bad = i in flips and T > 2.4 and not fixed
        v = str(1 - int(b)) if bad else b
        col = mix(S.PANEL, BAD, 0.7) if bad else (mix(S.PANEL, OK, 0.5) if fixed and i in flips else FRESH)
        S.box(d, (x0 + i * bw, y0, x0 + i * bw + bw - 8, y0 + 80), col, None, 10, 0, kin(T, 0.3 + i * 0.04), shadow=False)
        S.text(d, (x0 + i * bw + (bw - 8) / 2, y0 + 40), v, 40, S.TXT, "Bold", "mm", k=kin(T, 0.3 + i * 0.04), mono=True)
    kc = kin(T, 1.4)
    S.text(d, (x0, y0 + 140), "check bits", 30, S.DIM, "Bold", "lm", k=kc)
    for i in range(8):
        S.box(d, (x0 + i * bw, y0 + 180, x0 + i * bw + bw - 8, y0 + 260), mix(S.PANEL, S.EXTRA, 0.45), None, 10, 0, kc, shadow=False)
    if 2.4 < T <= 6.2:
        S.pill(d, (1640, y0 + 40), "2 bits flipped", 28, BAD, kin(T, 2.4))
    if fixed:
        S.pill(d, (1640, y0 + 40), "corrected", 28, OK, kin(T, 6.2))
        tick_mark(d, (1640, y0 + 220), 70, OK, kin(T, 6.4))
    items = [("Strong codes", "such as L D P C in modern drives", S.EXTRA), ("Read retry", "nudge the read voltage and try again", S.ACCENT),
             ("Bad blocks", "retired and replaced with spares", S.HILITE)]
    for q, (a, b, col) in enumerate(items):
        st = 3.4 + q * 1.6
        kk = kin(T, st)
        if kk <= 0.01: continue
        card(d, 140 + q * 560, 690 + drop(T, st, 30), 530, 140, a, b, col, kk, 36, 25)

def s_power(d, t, dur):
    S.chrome(d, "THE ANSWER", "So, with the power off...", "No power is needed to hold electrons in an insulated trap. But it isn't forever, so keep backups.", t, dur)
    T = tl(t, dur)
    k = kin(T, 0.3)
    ssd_board(d, 520, 360, 760, k)
    S.pill(d, (520, 245), "power: off", 30, BAD, k)
    # zoom into a cell
    kz = kin(T, 1.6)
    S.line(d, [(640, 450), (395, 520)], S.LINE, 3, kz)
    S.line(d, [(780, 450), (645, 520)], S.LINE, 3, kz)
    transistor(d, 520, 520, 500, kz, fg=True, ne=12, labels=False)
    S.text(d, (520, 835), "electrons still trapped", 30, ELEC, "Bold", "mm", k=kin(T, 2.2))
    items = [("The map is saved to flash", "the controller's own notes", OK), ("Nothing needs power", "the insulator does the work", ELEC),
             ("Not forever", "heat and wear slowly leak it", BAD), ("So", "keep a backup of what matters", S.HILITE)]
    for q, (a, b, col) in enumerate(items):
        st = 2.6 + q * 1.8
        kk = kin(T, st)
        if kk <= 0.01: continue
        card(d, 1040, 270 + q * 145 + drop(T, st, 30), 780, 125, a, b, col, kk, 38, 27)

def s_recap(d, t, dur):
    S.chrome(d, "RECAP", "How an SSD remembers", "Switch. Trap. Write. Read. Chip. Controller.", t, dur)
    T = tl(t, dur)
    cards = [("1", "Switch", "a transistor, with a threshold", CHAN), ("2", "Trap", "a floating gate in insulator", TRAP),
             ("3", "Write", "tunnel in, tunnel out", ELEC), ("4", "Read", "levels: 1 to 4 bits per cell", S.EXTRA),
             ("5", "Chip", "strings, pages, blocks, layers", CG), ("6", "Controller", "map, cleanup, wear, errors", OK)]
    for q, (n, a, b, c) in enumerate(cards):
        st = 0.4 + q * 1.1
        k = kin(T, st)
        if k <= 0.01: continue
        col, row = q % 3, q // 3
        x, y = 150 + col * 550, 270 + row * 270 + drop(T, st, 50)
        S.box(d, (x, y, x + 510, y + 230), S.PANEL, None, 24, 0, k)
        S.circle(d, (x + 70, y + 70), 40 * max(0.01, popk(T, st + 0.1)), c, None, k=k)
        S.text(d, (x + 70, y + 70), n, 38, S.ON_ACCENT, "Bold", "mm", k=k)
        S.text(d, (x + 125, y + 70), a, 42, S.TXT, "Bold", "lm", k=k)
        S.text(d, (x + 40, y + 165), b, 30, S.DIM, "SemiBold", "lm", k=k)

def smoke_alarm(d, c, r, k, st=None, puff=0.0):
    st = st or S
    st.circle(d, c, r, (242, 240, 236), (200, 196, 190), 4, k=k)
    st.circle(d, c, r * 0.62, (230, 228, 222), None, k=k, shadow=False)
    for q in range(12):
        a = q * math.pi / 6
        st.line(d, [(c[0] + r * 0.7 * math.cos(a), c[1] + r * 0.7 * math.sin(a)), (c[0] + r * 0.9 * math.cos(a), c[1] + r * 0.9 * math.sin(a))],
                (190, 186, 180), max(3, int(r * 0.04)), k)
    st.circle(d, (c[0] + r * 0.3, c[1] - r * 0.3), r * 0.06, S.BAD, None, k=k, shadow=False)
    for q in range(4):
        u = (puff + q * 0.25) % 1
        st.circle(d, (c[0] - r * 1.3 + q * r * 0.25, c[1] + r * 1.1 - u * r * 0.9), r * (0.12 + 0.1 * u), mix(st.BG, (150, 150, 160), 0.6 * (1 - u)), None, k=k, shadow=False)

def s_end(d, t, dur):
    T = tl(t, dur)
    k = kin(T, 0.3, 0.6)
    S.pill(d, (W // 2, 230 + drop(T, 0.3, 30)), "NEXT EPISODE", 30, S.ACCENT, k)
    S.text(d, (W // 2, 330), "How does a smoke alarm actually detect smoke?", 56, S.TXT, "Bold", "mm", k=kin(T, 0.8, 0.6))
    S.text(d, (W // 2, 400), "Ionisation vs photoelectric", 40, S.DIM, "Bold", "mm", k=kin(T, 0.8, 0.6))
    smoke_alarm(d, (960, 640), 170, kin(T, 1.8), puff=t * 0.4)
    S.text(d, (W // 2, 900), "Subscribe so you don't miss it", 40, S.TXT, "SemiBold", "mm", k=kin(T, 3.0))

SCENES = [("01_hook", s_hook, 12), ("02_route", s_route, 12),
          ("03_ram", s_ram, 12), ("04_switch", s_switch, 12), ("05_threshold", s_threshold, 12),
          ("06_fg", s_fg, 12), ("07_shift", s_shift, 12), ("08_retention", s_retention, 12),
          ("09_program", s_program, 12), ("10_erase", s_erase, 12), ("11_wear", s_wear, 12),
          ("12_read", s_read, 12), ("13_levels", s_levels, 12), ("14_tradeoff", s_tradeoff, 12),
          ("15_string", s_string, 12), ("16_pages", s_pages, 12), ("17_3d", s_3d, 12),
          ("18_ftl", s_ftl, 12), ("19_gc", s_gc, 12), ("20_wearlevel", s_wearlevel, 12), ("21_ecc", s_ecc, 12),
          ("22_power", s_power, 12), ("23_recap", s_recap, 12), ("24_end", s_end, 8)]

NARRATION = {
 "01_hook": "Unplug a laptop and leave it in a drawer for a year. Switch it back on, and your files are all still there. But its working memory, the RAM, forgot everything within moments of losing power. So what's the difference? The answer is electrons, locked inside a tiny box. Let's build it up, piece by piece.",
 "02_route": "Here's the plan. We'll start with a single transistor, a simple switch. Then we'll add a trap for electrons. We'll see how to push electrons in, and pull them out again, and how to read them back, even several bits per cell. Then we'll build the chip, and meet the controller that keeps it all working.",
 "03_ram": "Step one: the switch. First, why does RAM forget? Each bit in your computer's main memory is stored as a little charge on a tiny capacitor, like water in a bucket. Full is a one, empty is a zero. But the bucket leaks, so the memory has to top it up many times a second. Cut the power, and the charge simply drains away.",
 "04_switch": "Flash memory starts with something every chip is full of: a transistor. Think of it as a switch with no moving parts. There's a source, a drain, and a gate sitting on a thin layer of insulator. Put a positive voltage on the gate, and it pulls electrons into a thin channel just under the surface. Now current can flow. The switch is on.",
 "05_threshold": "Here's the important part. Below a certain gate voltage, almost no current flows. Above it, the transistor switches on. That turning point is called the threshold voltage. In an ordinary transistor, it's fixed by how the transistor was made. But what if we could move it, and have it stay moved? Keep an eye on the threshold.",
 "06_fg": "Step two: the trap. Flash memory adds a second gate, called the floating gate, between the control gate and the channel. It's a little island of conductor, completely wrapped in insulator, and wired to nothing at all. So any electrons we manage to put in there have nowhere to go. They stay put, even with the power off.",
 "07_shift": "Why does that matter? Electrons are negative. Trapped on the floating gate, they push back against the control gate's pull, so the control gate now needs a higher voltage to switch the transistor on. The threshold has moved! Apply the same voltage to both cells, and the empty one switches on, while the charged one stays off. That's our one and zero.",
 "08_retention": "So how long do they stay? The insulator around the trap is only a few nanometres thick, but it's a very good barrier. Electrons do sneak out, but very, very slowly. Drive specifications often promise to keep data for at least a year without power, even on a worn-out drive. A fresh drive in a cool room usually does far better. Heat and wear speed up the leak.",
 "09_program": "Step three: writing. But wait. If the trap is sealed, how do electrons get in? We put a high voltage on the control gate, typically somewhere around fifteen to twenty volts. That strong field pulls electrons up from the silicon and straight through the insulator. They don't climb over it. They tunnel through it, a quantum effect that only works because the layer is so thin.",
 "10_erase": "To erase, we flip it around. A high voltage goes on the silicon underneath, and the electrons tunnel back out of the trap, leaving it empty again, a one. Erasing is done to a big group of cells all at once. That's said to be where the name flash came from: a whole section wiped in a flash, like a camera.",
 "11_wear": "There's a catch. Every trip through the insulator damages it a tiny bit, and that damage builds up. After enough program and erase cycles, a cell can't hold its charge reliably. Common drives today are typically rated for somewhere around a thousand to a few thousand cycles per cell. That sounds low, so the drive spreads its writes around. More on that soon.",
 "12_read": "Step four: reading. Reading is a yes or no question. We apply a read voltage that sits between the two thresholds, and check whether current flows. If it does, the trap is empty, a one. If it doesn't, it's charged, a zero. Across millions of cells, the thresholds spread out a little, into two humps, and the read voltage sits in the gap between them.",
 "13_levels": "But why stop at full or empty? If we control exactly how many electrons go in, we can ask how full the trap is. Four levels store two bits per cell. That's M L C. Eight levels store three bits, T L C. And sixteen levels store four bits, Q L C. Same cell, more data. Can you spot the problem with sixteen?",
 "14_tradeoff": "Right: the levels crowd together. More bits per cell means cheaper storage per gigabyte. But writing has to be slower and more careful, errors are more likely, and cells wear out sooner. So many drives use a clever trick: an S L C cache. New data is written fast, one bit per cell, then packed more tightly later, when the drive is idle.",
 "15_string": "Step five: the chip. Flash cells are chained together in series, in strings, a bit like links in a chain. To read one cell, every other cell in the string gets a pass voltage that switches it fully on, whatever it stores. So current only flows if the chosen cell is on. Cells in series act like the inputs of a NAND logic gate, and that's why it's called NAND flash.",
 "16_pages": "The cells are organised in a grid. One row of cells forms a page, typically several kilobytes. Writing happens a page at a time. Many pages form a block, and erasing happens a whole block at a time. And here's the big quirk: you can't just overwrite a written page. It has to be erased first, along with its entire block.",
 "17_3d": "To fit more cells in, modern chips build upwards. The strings stand on end, like lift shafts, running through layers of cells stacked over a hundred high, like a tower block. Most of these 3D chips trap their electrons in a thin insulating layer, called a charge trap, instead of a conducting floating gate. But the idea is exactly the same.",
 "18_ftl": "Step six: the controller. Every SSD has a small processor that hides all these quirks. When you edit part of a file, it doesn't erase anything. It writes the new version to a fresh, empty page, updates its map of where each piece of data really lives, and marks the old page as stale. Your computer never notices.",
 "19_gc": "Of course, stale pages pile up. So in the background, the controller does garbage collection. It picks a block that's mostly stale, copies the few good pages into a fresh block, and erases the old one, ready for reuse. And with TRIM, your computer tells the drive which data you've deleted, so it doesn't waste time copying it.",
 "20_wearlevel": "Remember that cells wear out? If the same blocks were written over and over, they'd fail early while others sat unused. So the controller does wear levelling. It spreads writes evenly over every block, and keeps some spare blocks hidden in reserve, ready to swap in when a block wears out.",
 "21_ecc": "And because tiny charges aren't perfect, some bits do flip. So every page also stores extra check bits. The controller uses them to find and fix errors before you ever see them. Modern drives use powerful codes, such as L D P C. If a page is hard to read, the controller can nudge the read voltage and try again, and blocks that go bad are retired.",
 "22_power": "So, back to our question. When you switch off, the controller saves its map to the flash, too. And then, nothing needs any power at all. The electrons just sit in their insulated traps, holding your files. Just remember, it isn't forever. Heat and wear slowly let the charge leak, so for anything precious, keep a backup.",
 "23_recap": "Let's recap! A transistor is a switch with a threshold. A floating gate traps electrons, which shifts that threshold. A high voltage tunnels them in and out. Reading checks the threshold, sometimes at several levels. Cells form strings, pages, blocks, and stacked layers. And the controller handles the map, cleanup, wear, and errors.",
 "24_end": "Next episode: how does a smoke alarm actually detect smoke? Ionisation, or photoelectric? Subscribe so you don't miss it!",
}
OUTPUT = "how_an_ssd_remembers_ep33_narrated.mp4"

def render(name, fn, dur): S.render_to("ep33", name, fn, dur)

if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(S.preview("ep33", SCENES))
