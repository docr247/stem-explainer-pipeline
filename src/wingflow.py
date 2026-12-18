"""Ideal (potential) flow round a Joukowski aerofoil with the Kutta condition, for Tech 101 ep 47.

Used so that the streamlines, the speeds and the "smoke puff race" drawn in the episode come from real physics,
not hand-drawn guesses. The model is inviscid: it can't show a stall (that scene is drawn by hand and labelled).

Geometry: circle centre MU, radius R = |1 - MU| in the zeta plane, mapped by z = zeta + 1/zeta (chord ~ 4 units,
leading edge near z = -2, sharp trailing edge at z = 2). The free stream has speed 1 and meets the chord at
angle ALPHA. `to_view` rotates the picture so that the air arrives horizontally and the wing is tilted nose-up.
"""
import math, cmath
from functools import lru_cache
import numpy as np


def params(alpha_deg=6.0, mu=complex(-0.09, 0.09)):
    a = math.radians(alpha_deg)
    R = abs(1 - mu)
    beta = math.asin(mu.imag / R)
    gamma = 4 * math.pi * R * math.sin(a + beta)       # Kutta condition: smooth flow off the trailing edge
    return a, mu, R, gamma


def _zeta(z, mu, R):
    """Inverse Joukowski map, picking the root outside the circle. Returns (zeta, outside?)."""
    s = cmath.sqrt(z * z - 4)
    z1, z2 = (z + s) / 2, (z - s) / 2
    a1, a2 = abs(z1 - mu), abs(z2 - mu)
    zz = z1 if a1 >= a2 else z2
    return zz, max(a1, a2) > R * 1.0005


def velocity(z, P):
    """Complex velocity u - i v at z (wing frame), free stream speed 1."""
    a, mu, R, g = P
    zeta, out = _zeta(z, mu, R)
    if not out: return 0j, False
    w = zeta - mu
    dW = cmath.exp(-1j * a) - R * R * cmath.exp(1j * a) / (w * w) + 1j * g / (2 * math.pi * w)
    dz = 1 - 1 / (zeta * zeta)
    if abs(dz) < 1e-6: return 0j, True
    return dW / dz, True


def rot(z, a): return z * cmath.exp(-1j * a)          # wing frame -> view frame (air arrives horizontally)
def unrot(z, a): return z * cmath.exp(1j * a)


def surface(P, n=160):
    """Aerofoil outline in the view frame, as a list of complex points (closed loop)."""
    a, mu, R, g = P
    pts = []
    for i in range(n + 1):
        th = 2 * math.pi * i / n
        ze = mu + R * cmath.exp(1j * th)
        pts.append(rot(ze + 1 / ze, a))
    return pts


@lru_cache(maxsize=None)
def trace(y0, alpha_deg=6.0, mu=(-0.09, 0.09), x0=-6.0, x1=6.0, dt=0.01, tmax=40.0):
    """Follow one fluid particle that starts at (x0, y0) in the VIEW frame. Returns tuple of (t, x, y)."""
    P = params(alpha_deg, complex(*mu))
    a = P[0]
    z = complex(x0, y0)
    out = [(0.0, z.real, z.imag)]
    t = 0.0

    def vel(zv):
        c, ok = velocity(unrot(zv, a), P)
        if not ok: return 0j
        v = c.conjugate()                              # u + i v in wing frame
        return v * cmath.exp(-1j * a)                  # rotate into view frame

    while t < tmax and z.real < x1:
        k1 = vel(z); k2 = vel(z + 0.5 * dt * k1); k3 = vel(z + 0.5 * dt * k2); k4 = vel(z + dt * k3)
        dz = dt * (k1 + 2 * k2 + 2 * k3 + k4) / 6
        if abs(dz) < 1e-9: break
        z += dz; t += dt
        out.append((t, z.real, z.imag))
    return tuple(out)


def at_time(path, t):
    """Position along a traced path at time t (clamped to the ends)."""
    if t <= path[0][0]: return path[0][1], path[0][2]
    if t >= path[-1][0]: return path[-1][1], path[-1][2]
    lo, hi = 0, len(path) - 1
    while hi - lo > 1:
        m = (lo + hi) // 2
        if path[m][0] <= t: lo = m
        else: hi = m
    (t0, xa, ya), (t1, xb, yb) = path[lo], path[hi]
    u = (t - t0) / (t1 - t0) if t1 > t0 else 0
    return xa + (xb - xa) * u, ya + (yb - ya) * u


def stagnation_y(alpha_deg=6.0, mu=(-0.09, 0.09)):
    """Starting height (view frame, x0=-6) of the streamline that hits the leading-edge stagnation point."""
    lo, hi = -1.5, 1.5
    for _ in range(40):
        m = (lo + hi) / 2
        p = trace(round(m, 6), alpha_deg, mu)
        # a particle that ends above the trailing edge went over the top
        went_over = any(abs(x - 0.0) < 0.05 and y > 0 for _, x, y in p)
        if went_over: hi = m
        else: lo = m
    return (lo + hi) / 2


@lru_cache(maxsize=None)
def cp_field(alpha_deg, nx, ny, xmin, xmax, ymin, ymax, mu=(-0.09, 0.09)):
    """Pressure coefficient Cp = 1 - (V/U)^2 on a grid in the view frame. NaN inside the wing."""
    P = params(alpha_deg, complex(*mu))
    a = P[0]
    xs = np.linspace(xmin, xmax, nx); ys = np.linspace(ymax, ymin, ny)
    out = np.full((ny, nx), np.nan)
    for j, y in enumerate(ys):
        for i, x in enumerate(xs):
            c, ok = velocity(unrot(complex(x, y), a), P)
            if ok: out[j, i] = 1 - abs(c) ** 2
    return out


def lift_coeff(alpha_deg=6.0, mu=(-0.09, 0.09)):
    """Ideal 2-D lift coefficient per unit chord (Kutta-Joukowski): CL = 2*Gamma / (U*chord)."""
    P = params(alpha_deg, complex(*mu))
    surf = surface(P)
    chord = max(p.real for p in surf) - min(p.real for p in surf)
    return 2 * P[3] / chord


if __name__ == "__main__":
    P = params()
    s = surface(P)
    print("chord", max(p.real for p in s) - min(p.real for p in s), "CL", round(lift_coeff(), 3))
    ys = stagnation_y()
    print("stagnation start y", round(ys, 4))
    up, dn = trace(round(ys + 0.03, 6)), trace(round(ys - 0.03, 6))
    te = rot(complex(2, 0), P[0])
    def t_at(path, x):
        for t, px, py in path:
            if px >= x: return t
    print("TE x", te.real, "top reaches TE at", t_at(up, te.real), "bottom at", t_at(dn, te.real))
