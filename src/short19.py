"""Tech 101, episode 19 Short: your browser doesn't know where websites are. Style: blueprint, vertical."""
import math, sys
import style
from style import clamp, prog, mix
from ep19 import (laptop, server, router, packet, padlock, dot, lerp, along, kin,
                  YOU, NET, DNSC, SRV, SEC, BG, PANEL, LINE, TXT, DIM, AMBER, GREEN, CYAN)

V = style.get("blueprint", vertical=True)
W, H, FPS = V.W, V.H, V.FPS
VOICE, SPEED, LANG = V.VOICE, V.SPEED, V.LANG
CX = 500                                   # centre of the safe area (x 70..930)

def tl(t, dur): return t * 8.0 / max(dur, 1e-6)

def s_hook(d, t, dur):
    V.headline(d, ["Your browser", "doesn't know where", "websites are"], t, V.TXT, 260, 74)
    T = tl(t, dur)
    url = "example.com"
    n = int(len(url) * clamp((T - 0.6) / 1.4))
    laptop(d, CX, 980, 1.5, kin(T, 0.4), url[:n], cursor=T < 2.2)
    kq = kin(T, 2.6)
    V.text(d, (CX, 1130), "where is that?", 60, AMBER, "Bold", "mm", k=kq)
    V.caption_v(d, "So the first step is asking for directions.", t, 1300)

def s_dns(d, t, dur):
    V.headline(d, ["Step 1:", "name → number"], t, DNSC, 260, 80)
    T = tl(t, dur)
    rows = [("example.com", YOU, 0.4), ("DNS resolver asks:", DNSC, 1.4), ("203.0.113.7", GREEN, 4.0)]
    k0 = kin(T, 0.4)
    V.box(d, (150, 440, 850, 560), PANEL, YOU, 18, 4, k0)
    V.text(d, (CX, 500), "example.com", 56, YOU, "Bold", "mm", mono=True, k=k0)
    V.arrow(d, (CX, 570), (CX, 640), DIM, 6, kin(T, 1.0))
    steps = [("root", "→ ask .com"), (".com", "→ ask example.com"), ("example.com", "→ here's the number")]
    for i, (a, b) in enumerate(steps):
        kk = kin(T, 1.4 + i * 0.8)
        y = 660 + i * 115
        V.box(d, (110, y, 890, y + 95), PANEL, DNSC if i < 2 else GREEN, 14, 3, kk)
        V.text(d, (140, y + 48), a, 40, DNSC if i < 2 else GREEN, "Bold", "lm", k=kk)
        V.text(d, (860, y + 48), b, 34, TXT, "Medium", "rm", k=kk)
    V.arrow(d, (CX, 1010), (CX, 1060), DIM, 6, kin(T, 3.8))
    k2 = kin(T, 4.0)
    V.box(d, (150, 1070, 850, 1190), PANEL, GREEN, 18, 4, k2)
    V.text(d, (CX, 1130), "203.0.113.7", 56, GREEN, "Bold", "mm", mono=True, k=k2)
    V.text(d, (CX, 1230), "(example address)", 30, DIM, "Medium", "mm", k=k2)
    V.caption_v(d, "DNS turns the name into an IP address.", t, 1300)

def s_hops(d, t, dur):
    V.headline(d, ["Step 2:", "pieces, hop by hop"], t, NET, 260, 80)
    T = tl(t, dur)
    k = kin(T, 0.3)
    pts = [(CX, 600), (300, 720), (700, 840), (300, 960), (700, 1080), (CX, 1190)]
    for a, b in zip(pts[:-1], pts[1:]):
        d.line([a, b], fill=V.fade(mix(BG, NET, 0.45), k), width=5)
    laptop(d, CX, 630, 0.6, k)
    for i, (x, y) in enumerate(pts[1:-1]):
        router(d, x, y, 50, NET, k, hot=1.0 if abs(along(pts, clamp((T - 1.0) / 5.0))[1] - y) < 40 else 0.0)
    server(d, CX, 1170, 0.7, SRV, k, units=2, blink=T)
    u = clamp((T - 1.0) / 5.0)
    if 0 < u < 1:
        x, y = along(pts, u)
        packet(d, x + 90, y, NET, 1.0, s=1.2)
    V.caption_v(d, "Data travels in packets. Each router only picks the next hop.", t, 1300)

def s_connect(d, t, dur):
    V.headline(d, ["Step 3:", "handshake, then lock"], t, SEC, 260, 76)
    T = tl(t, dur)
    k = kin(T, 0.3)
    LX, RX = 200, 800
    V.text(d, (LX, 490), "you", 40, YOU, "Bold", "mm", k=k)
    V.text(d, (RX, 490), "server", 40, SRV, "Bold", "mm", k=k)
    d.line([LX, 525, LX, 1020], fill=V.fade(YOU, k), width=5)
    d.line([RX, 525, RX, 1020], fill=V.fade(SRV, k), width=5)
    msgs = [("SYN", True, 570, YOU), ("SYN-ACK", False, 700, SRV), ("ACK", True, 830, YOU)]
    for i, (lab, right, y, c) in enumerate(msgs):
        u = kin(T, 0.8 + i * 1.0, 0.7)
        a, b = ((LX, y), (RX, y + 80)) if right else ((RX, y), (LX, y + 80))
        if u > 0:
            V.arrow(d, a, lerp(a, b, u), c, 6, 1.0)
            V.text(d, (CX, y + 4), lab, 40, c, "Bold", "mm", mono=True, k=kin(T, 1.0 + i * 1.0))
    kl = kin(T, 4.0)
    padlock(d, CX, 1050, 1.6, SEC, kl, open_=1 - kin(T, 4.6))
    V.text(d, (CX, 1150), "encrypted (TLS)", 46, SEC, "Bold", "mm", k=kl)
    V.text(d, (CX, 1225), "then: GET the page", 46, GREEN, "Bold", "mm", k=kin(T, 5.4))
    V.caption_v(d, "TCP connects, TLS encrypts, then the page is requested.", t, 1300)

def s_cta(d, t, dur):
    T = tl(t, dur)
    k = kin(T, 0.3, 0.8)
    V.text(d, (CX, 600), "What happens", 80, TXT, "Bold", "mm", k=k)
    V.text(d, (CX, 700), "after you press", 80, TXT, "Bold", "mm", k=k)
    V.text(d, (CX, 800), "Enter", 80, AMBER, "Bold", "mm", k=k)
    k2 = kin(T, 1.4, 0.8)
    V.box(d, (150, 920, 850, 1050), CYAN, CYAN, 65, 1, k2)
    if k2 > 0.5: V.text(d, (CX, 985), "Watch the full video", 52, BG, "Bold", "mm")
    V.arrow(d, (CX, 1220), (CX, 1100), CYAN, 8, kin(T, 2.2, 0.8))

SCENES = [("s1", s_hook, 5), ("s2", s_dns, 7), ("s3", s_hops, 7), ("s4", s_connect, 7), ("s5", s_cta, 4)]

NARRATION = {
 "s1": "When you type a web address, your browser has no idea where that website is. So first, it asks for directions.",
 "s2": "A D N S resolver asks around: the root servers, then the dot com servers, then the site's own server, which replies with a number, the I P address.",
 "s3": "Your data is cut into packets. Each router on the way only decides the next hop, ten or twenty times, until the packets reach the server.",
 "s4": "Then a quick handshake sets up the connection, T L S encrypts it, and only then does your browser ask for the page.",
 "s5": "The whole journey, step by step, is in the full video.",
}
OUTPUT = "ep19_short_browser_doesnt_know_narrated.mp4"

def render(name, fn, dur): V.render_to("short19", name, fn, dur)

if __name__ == "__main__" and sys.argv[1:] == ["preview"]:
    print(V.preview("short19", SCENES))
