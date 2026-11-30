"""Tech 101, episode 17 Short: your battery doesn't store electricity  (chalk style, 1080x1920)"""
import math, sys
import style
from style import clamp, ease, prog, mix
from ep4 import write, sketch_box, A, cross, tick, lerp
from ep17 import chalk, chalk_arrow, li, el, graphite, oxide, slots, cylinder, along

V = style.get("chalk", vertical=True)
W, H, FPS = V.W, V.H, V.FPS
VOICE, SPEED, LANG = V.VOICE, V.SPEED, V.LANG
CX = 500
ION, ELE, CAT, ANO = V.HILITE, V.ACCENT, V.EXTRA, V.DIM

# a vertical-friendly cell: graphite on the left, oxide on the right
CELL = (110, 620, 930, 1080)
AN = (146, 620, 470, 1080)
CA = (570, 620, 894, 1080)


def vcell(d, k, sep=True):
    x0, y0, x1, y1 = CELL
    d.rectangle([146, y0, 894, y1], fill=V.fade(mix(V.BG, ELE, 0.12), k))
    d.rectangle([110, y0, 146, y1], fill=V.fade(mix(V.BAD, V.HILITE, 0.45), k))
    d.rectangle([894, y0, 930, y1], fill=V.fade(V.LINE, k))
    graphite(d, AN, k, st=V)
    oxide(d, CA, k, st=V)
    if sep:
        for i in range(10):
            ya = y0 + (y1 - y0) * i / 10
            chalk(d, [(520, ya + 4), (520, ya + (y1 - y0) / 20)], V.TXT, k, 4, V)
    chalk(d, [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)], V.LINE, k, 4, V)
    write(d, (308, 1130), "graphite", 40, V.TXT, k, "Bold", "mm", st=V)
    write(d, (732, 1130), "metal oxide", 40, CAT, k, "Bold", "mm", st=V)


def vions(d, f, k):
    a_, c_ = slots(AN, 5, 3), slots(CA, 5, 3)
    n = len(a_)
    for i in range(n):
        u = ease(clamp((f - i / n * 0.75) / 0.25))
        p = lerp(a_[i], c_[(i * 5) % n], u)
        if 0 < u < 1: p = (p[0], p[1] + 20 * math.sin(u * 9 + i))
        li(d, p, k, r=16, st=V)


WIRE = [(128, 620), (128, 520), (440, 520), (500, 520), (560, 520), (912, 520), (912, 620)]


def wire(d, k, t, flow, kind="bulb", rev=False):
    chalk(d, WIRE[:3], V.LINE, k, 5, V)
    chalk(d, WIRE[4:], V.LINE, k, 5, V)
    if kind == "bulb":
        on = flow
        V.circle(d, (CX, 512), 40, mix(V.BG, ION, 0.8 * on) if on > 0.01 else V.PANEL, V.LINE, 4, k)
        if on > 0.01:
            for i in range(8):
                a = i * math.pi / 4
                chalk(d, [(CX + 56 * math.cos(a), 512 + 56 * math.sin(a)), (CX + 74 * math.cos(a), 512 + 74 * math.sin(a))], ION, on, 4, V)
    else:
        sketch_box(d, (CX - 70, 472, CX + 70, 552), V.LINE, k, 12, 4, st=V)
        chalk(d, [(CX - 12, 488), (CX - 22, 516), (CX + 8, 514), (CX - 2, 538)], ION, k, 5, V)
    if flow > 0.01:
        path = WIRE[::-1] if rev else WIRE
        for i in range(6):
            p = along(path, (t * 0.25 + i / 6) % 1.0)
            if abs(p[0] - CX) > 80: el(d, p, flow, r=10, st=V)


def s_hook(d, t, dur):
    V.headline(d, ["Your battery", "doesn't store", "electricity"], t, V.TXT, 260, 86)
    k = A(t, dur, 0.1, 0.2)
    sketch_box(d, (330, 620, 670, 1060), V.LINE, k, st=V)
    d.rectangle([340, 1050 - 300 * k, 660, 1050], fill=V.fade(mix(V.BG, ELE, 0.55), k))
    write(d, (CX, 1130), "a tank of charge?", 46, V.TXT, k, "Bold", "mm", st=V)
    cross(d, (CX, 840), 150, V.BAD, A(t, dur, 0.4, 0.55), V)
    V.caption_v(d, "So what's really in there?", t, 1330)


def s_parked(d, t, dur):
    V.headline(d, ["It stores", "LITHIUM"], t, ION, 270, 96)
    k = A(t, dur, 0.04, 0.16)
    vcell(d, k)
    vions(d, 0.0, A(t, dur, 0.2, 0.3))
    write(d, (308, 560), "parked here:", 40, ION, A(t, dur, 0.3, 0.4), "Bold", "mm", st=V)
    write(d, (308, 600), "high energy", 34, V.DIM, A(t, dur, 0.34, 0.44), "Regular", "mm", st=V)
    V.caption_v(d, "Charged = lithium packed into the graphite.", t, 1330)


def s_fall(d, t, dur):
    V.headline(d, ["Ions inside,", "electrons outside"], t, V.TXT, 270, 80)
    k = A(t, dur, 0.02, 0.12)
    vcell(d, k)
    on = A(t, dur, 0.12, 0.2)
    wire(d, k, t, on, "bulb")
    vions(d, A(t, dur, 0.15, 0.9), k)
    V.caption_v(d, "Electrons can't cross inside, so they power your phone.", t, 1330)


def s_charge(d, t, dur):
    V.headline(d, ["Charging pushes", "it back uphill"], t, ELE, 270, 80)
    k = A(t, dur, 0.02, 0.12)
    vcell(d, k)
    on = A(t, dur, 0.1, 0.18)
    wire(d, k, t, on, "charger", rev=True)
    vions(d, 1 - A(t, dur, 0.15, 0.9), k)
    V.caption_v(d, "Steady current first, then it slows near full.", t, 1330)


def s_cta(d, t, dur):
    k = A(t, dur, 0.04, 0.2)
    cylinder(d, 440, 330, 120, 200, k, None, 0.4 + 0.5 * (0.5 + 0.5 * math.sin(t * 2)), V)
    write(d, (CX, 640), "How lithium-ion", 76, V.TXT, A(t, dur, 0.08, 0.24), "Bold", "mm", st=V)
    write(d, (CX, 740), "batteries", 76, V.TXT, A(t, dur, 0.14, 0.3), "Bold", "mm", st=V)
    write(d, (CX, 840), "really work", 76, V.HILITE, A(t, dur, 0.2, 0.36), "Bold", "mm", st=V)
    k2 = A(t, dur, 0.3, 0.45)
    sketch_box(d, (150, 960, 850, 1090), V.ACCENT, k2, 60, 5, st=V)
    write(d, (CX, 1025), "Watch the full video", 52, V.ACCENT, (k2 - 0.3) / 0.7, "Bold", "mm", st=V)
    bob = 12 * math.sin(t * 4)
    chalk_arrow(d, (CX, 1280 + bob), (CX, 1120 + bob), V.ACCENT, A(t, dur, 0.45, 0.6), 8, V)


SCENES = [("s1", s_hook, 6), ("s2", s_parked, 9), ("s3", s_fall, 10), ("s4", s_charge, 9), ("s5", s_cta, 5)]

NARRATION = {
 "s1": "Your phone battery doesn't store electricity, like water in a tank. So what's really in there?",
 "s2": "Lithium. When it's charged, lithium is packed in between layers of graphite, a high-energy place to be.",
 "s3": "Use your phone, and the lithium falls back to the other side. The ions cross inside the cell, but electrons aren't allowed through, so they take the long way: through your phone.",
 "s4": "Charging pushes the lithium back uphill. A steady current first, then the charger holds the voltage and slows down near full.",
 "s5": "How lithium-ion batteries really work, step by step, in the full video.",
}
OUTPUT = "ep17_short_battery_stores_lithium_narrated.mp4"


def render(name, fn, dur): V.render_to("short17", name, fn, dur)


if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(V.preview("short17", SCENES))
