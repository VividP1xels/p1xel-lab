"""Shadow BF: drawn as vector artwork (curved paths, rendered by Chromium) and
animated as a cut-out puppet, the way Flash-made FNF characters are.

Boyfriend's darker double, his own design: hunched and long-limbed, a big mop
of hair falling over hollow eyes that leak ink, a torn cap worn backwards, a
ripped shirt with a cracked circle, shredded baggy jeans, untied shoes, a bat.

Art is authored facing right (how he stands in the game). Frames are flipped
when packed, because Boyfriend-style sheets face left and the game mirrors them.
"""
import io
import math
import os
from multiprocessing import Pool

import numpy as np
from PIL import Image

W, H = 1160, 940
FEET_X, FEET_Y = 540, 880            # facing right
CX = W - FEET_X                      # on the (left-facing) sheet
FEET_MIRRORED_X = FEET_X             # once the game mirrors it back

INK = "#1b1030"
C = dict(  # colour: (lit, shadow)
    skin=("#cfc9ec", "#8379b8"), hair=("#7f8be0", "#4a4aa6"), cap=("#6d3558", "#40203f"),
    shirt=("#e6e3f4", "#9a91c6"), sleeve=("#54336a", "#331f4c"), jeans=("#6263ae", "#3b3780"),
    shoe=("#dcd8f0", "#8f87c0"), wood=("#a67a78", "#66475f"), void=("#0b0616", "#0b0616"),
)


def d2(a):
    """Unit vector for an angle: 0 = straight down, + = forward (right)."""
    r = math.radians(a)
    return math.sin(r), math.cos(r)


class Svg:
    def __init__(self):
        self.out, self.n = [], 0

    def part(self, path, col, x=0, y=0, a=0, sx=1, sy=1, inner="", lw=7, off=(11, -9)):
        """One piece of artwork: ink outline, shadow tone, lit tone pushed toward
        the light (upper right), then inner detail, all clipped to the shape."""
        self.n += 1
        i = self.n
        lit, sh = C[col]
        r = math.radians(-a)                       # light stays put when the part turns
        ox = (off[0] * math.cos(-r) - off[1] * math.sin(-r)) * (1 if sx > 0 else -1)
        oy = off[0] * math.sin(-r) + off[1] * math.cos(-r)
        self.out.append(
            f'<g transform="translate({x:.1f},{y:.1f}) rotate({-a:.2f}) scale({sx:.3f},{sy:.3f})">'
            f'<clipPath id="c{i}"><path d="{path}"/></clipPath>'
            f'<path d="{path}" fill="{INK}" stroke="{INK}" stroke-width="{lw * 2}" stroke-linejoin="round"/>'
            f'<g clip-path="url(#c{i})"><path d="{path}" fill="{sh}"/>'
            f'<path d="{path}" fill="{lit}" transform="translate({ox:.1f},{oy:.1f})"/>{inner}</g></g>')

    def raw(self, s):
        self.out.append(s)


def brush(p0, p1, p2, w, col=INK):
    """A tapered brush stroke: a sliver between two curves."""
    nx, ny = -(p2[1] - p0[1]), p2[0] - p0[0]
    n = math.hypot(nx, ny) or 1
    nx, ny = nx / n * w, ny / n * w
    return (f'<path d="M{p0[0]},{p0[1]} Q{p1[0] - nx:.1f},{p1[1] - ny:.1f} {p2[0]},{p2[1]} '
            f'Q{p1[0] + nx:.1f},{p1[1] + ny:.1f} {p0[0]},{p0[1]}Z" fill="{col}"/>')


def tone(path, col, o=1):
    return f'<path d="{path}" fill="{col}" opacity="{o}"/>'


# ---------------------------------------------------------------- artwork (local coordinates, facing right)
FACE = ("M-64,-74 C-70,-44 -56,-18 -26,-4 C6,{c0} 44,{c1} 74,{c2} C98,{c3} 112,-34 108,-56 "
        "C126,-58 134,-74 118,-86 C108,-94 108,-108 104,-130 L-52,-138Z")
EAR = "M-56,-80 C-74,-108 -104,-126 -124,-126 C-116,-92 -96,-58 -54,-52Z"
CAP = ("M-88,-112 C-108,-172 -66,-232 8,-234 C58,-236 98,-212 108,-168 C92,-166 84,-160 76,-152 "
       "C30,-158 -34,-142 -88,-112Z")
BRIM = "M-66,-152 C-104,-160 -152,-146 -186,-108 C-172,-108 -166,-104 -160,-96 C-146,-102 -138,-100 -130,-92 C-112,-104 -90,-110 -70,-112Z"
NAPE = "M-44,-128 C-72,-112 -92,-88 -116,-50 C-100,-56 -90,-58 -82,-56 C-90,-38 -96,-24 -104,-8 C-80,-18 -62,-34 -50,-52 C-50,-40 -52,-30 -56,-18 C-38,-34 -30,-60 -28,-90Z"
MOP = ("M-46,-140 C-20,-182 44,-200 98,-190 C150,-182 196,-150 222,-92 C204,-108 188,-114 172,-112 "
       "C186,-88 188,-64 178,-34 C168,-64 152,-84 134,-92 C138,-72 134,-54 122,-34 C118,-62 108,-82 92,-92 "
       "C90,-74 82,-60 66,-46 C68,-72 60,-90 42,-100 C36,-82 24,-70 4,-62 C10,-84 4,-100 -10,-108 "
       "C-22,-90 -40,-80 -68,-74 C-58,-96 -58,-120 -46,-140Z")
STRAY = "M20,-222 C24,-250 44,-268 74,-272 C60,-258 56,-246 58,-234 C74,-248 92,-252 112,-246 C92,-238 80,-226 74,-208Z"
SHIRT = ("M-52,-128 C-34,-142 -14,-146 0,-140 C14,-134 30,-138 42,-130 C62,-104 68,-54 62,-14 "
         "C64,4 70,16 80,30 L58,22 L54,48 L34,20 L20,44 L8,18 L-10,52 L-20,20 L-42,40 L-46,16 L-74,30 "
         "C-62,8 -64,-20 -66,-52 C-68,-84 -64,-108 -52,-128Z")
UPPER = "M-17,-10 C-4,-20 12,-18 18,-6 C24,20 20,48 16,76 L-15,76 C-22,50 -24,18 -17,-10Z"
SLEEVE = ("M-30,-8 C-26,-32 18,-36 28,-12 C34,4 36,22 42,40 L24,30 L20,52 L6,30 L-6,48 L-14,28 L-36,40 C-32,22 -34,8 -30,-8Z")
FORE = "M-15,-8 C-4,-18 10,-16 16,-6 C24,16 28,38 26,66 L14,56 L4,70 L-8,56 L-22,64 C-24,40 -22,14 -15,-8Z"
FIST = ("M-18,-8 C-30,2 -34,20 -26,34 C-20,46 -4,50 10,48 C24,48 34,38 34,26 C38,14 32,0 20,-6 C8,-12 -8,-14 -18,-8Z")
CLAW = ("M-16,-8 C-26,6 -26,22 -20,32 C-26,48 -24,62 -16,74 C-12,60 -10,48 -6,40 C-6,56 -2,72 8,82 C10,66 8,50 8,40 "
        "C14,52 22,62 34,66 C32,50 26,38 22,28 C34,30 42,26 48,16 C36,16 26,8 18,-6 C8,-14 -8,-14 -16,-8Z")
SHOE = ("M-40,-34 C-46,-6 -50,16 -46,32 C-10,40 60,40 104,34 C116,14 106,-10 78,-16 C56,-20 40,-28 26,-42 C6,-34 -20,-32 -40,-34Z")
BAT = ("M-7,-26 C-14,-30 -14,-40 0,-40 C14,-40 14,-30 7,-26 C9,40 10,90 17,140 C24,190 26,240 18,276 "
       "C12,292 -12,292 -18,276 C-26,240 -24,190 -17,140 C-10,90 -9,40 -7,-26Z")


def head(s, x, y, a, mouth, blink=0.0, lag=0.0):
    """Head group. mouth 0 = grin, 1 = screaming."""
    m = mouth
    face = FACE.format(c0=8 + 44 * m, c1=12 + 62 * m, c2=-4 + 56 * m, c3=-16 + 36 * m)
    s.raw(f'<g transform="translate({x:.1f},{y:.1f}) rotate({-a:.2f})">')
    s.part(NAPE, "hair", a=lag * 0.6, inner=brush((-34, -110), (-62, -80), (-88, -40), 5))
    s.part(BRIM, "cap", a=0, inner=brush((-74, -130), (-120, -134), (-164, -108), 3) + tone("M-120,-150 L-104,-128 L-128,-124Z", INK))
    s.part(EAR, "skin", inner=tone("M-66,-78 C-82,-98 -100,-108 -110,-110 C-102,-88 -88,-70 -66,-66Z", "#5e5298"))
    # face: hollow eyes leaking ink, stretched grin
    ink = "#0b0616"
    f = tone("M-70,-140 L110,-140 L112,-100 C70,-84 0,-80 -64,-92Z", "#5e5298", 0.9)          # shadow of the hair
    f += tone("M-6,-100 C8,-116 46,-114 54,-94 C60,-72 50,-48 30,-46 C8,-44 -12,-72 -6,-100Z", ink)
    f += tone("M68,-100 C80,-112 104,-108 108,-94 C110,-74 102,-52 88,-52 C72,-52 62,-78 68,-100Z", ink)
    f += tone("M10,-54 C12,-36 8,-24 12,-8 C16,-22 18,-36 20,-52Z M34,-52 C36,-30 32,-14 36,6 C42,-14 42,-34 42,-54Z "
              "M84,-58 C86,-40 82,-30 86,-16 C92,-30 92,-44 94,-58Z", ink)
    if blink < 0.5:
        f += '<circle cx="34" cy="-76" r="6.5" fill="#fff"/><circle cx="92" cy="-78" r="5" fill="#fff"/>'
        f += '<circle cx="34" cy="-76" r="13" fill="none" stroke="#8b7fe0" stroke-width="2" opacity=".7"/>'
    f += brush((-44, -56), (-38, -40), (-24, -34), 3) + brush((112, -60), (106, -52), (110, -44), 3)
    jaw = 58 * m
    lipL, lipR = (-22, -44 - 4 * m), (106, -46)
    top = f"M{lipL[0]},{lipL[1]} C10,{-22 - 8 * m:.0f} 70,{-20 - 8 * m:.0f} {lipR[0]},{lipR[1]}"
    mouthp = f"{top} C108,{-18 + jaw * .7:.0f} 88,{2 + jaw:.0f} 48,{4 + jaw:.0f} C8,{4 + jaw:.0f} -18,{-14 + jaw * .7:.0f} {lipL[0]},{lipL[1]}Z"
    s.n += 1
    mid = s.n
    f += f'<clipPath id="m{mid}"><path d="{mouthp}"/></clipPath><g clip-path="url(#m{mid})"><path d="{mouthp}" fill="{ink}"/>'

    def bez(t, dy):
        q = 1 - t
        px = q ** 3 * lipL[0] + 3 * q * q * t * 10 + 3 * q * t * t * 70 + t ** 3 * lipR[0]
        py = q ** 3 * lipL[1] + 3 * q * q * t * (-22 - 8 * m) + 3 * q * t * t * (-20 - 8 * m) + t ** 3 * lipR[1]
        return px, py + dy

    def low(t):
        px, _ = bez(t, 0)
        return px, (4 + jaw) - (46 + jaw * .6) * abs(2 * t - 1) ** 2.6
    nt = 9
    for k in range(nt):
        t0, t1 = k / nt, (k + 1) / nt
        a0, a1, tm = bez(t0, -8), bez(t1, -8), (t0 + t1) / 2
        ln = (17 + 6 * math.sin(math.pi * tm)) * (1 + .35 * m) + (6 if k in (2, 6) else 0)
        e0, e1 = bez(t0 + .012, ln), bez(t1 - .012, ln - (3 if k % 2 else 0))
        f += (f'<path d="M{a0[0]:.1f},{a0[1]:.1f} L{a1[0]:.1f},{a1[1]:.1f} L{e1[0]:.1f},{e1[1]:.1f} '
              f'Q{(e0[0] + e1[0]) / 2:.1f},{max(e0[1], e1[1]) + 5:.1f} {e0[0]:.1f},{e0[1]:.1f}Z" fill="#f4f1ff" stroke="{ink}" stroke-width="2.6"/>')
        b0, b1 = low(t0), low(t1)
        lh = 15 * (1 + .2 * m)
        f += (f'<path d="M{b0[0] + 1:.1f},{b0[1] + 6:.1f} L{b1[0] - 1:.1f},{b1[1] + 6:.1f} L{b1[0] - 2:.1f},{b1[1] - lh:.1f} '
              f'Q{(b0[0] + b1[0]) / 2:.1f},{min(b0[1], b1[1]) - lh - 4:.1f} {b0[0] + 2:.1f},{b0[1] - lh:.1f}Z" fill="#cfc8ee" stroke="{ink}" stroke-width="2.6"/>')
    if m > .4:
        f += tone(f"M20,{jaw + 6:.0f} C24,{jaw - 26:.0f} 70,{jaw - 26:.0f} 78,{jaw + 6:.0f}Z", "#6d3558")
    f += "</g>" + f'<path d="{mouthp}" fill="none" stroke="{INK}" stroke-width="6" stroke-linejoin="round"/>'
    f += brush((-30, -56), (-28, -46), (-14, -38), 4)
    s.part(face, "skin", inner=f)
    s.part(STRAY, "hair", a=lag)
    s.part(CAP, "cap", inner=(
        tone("M20,-240 C60,-236 104,-212 112,-160 L70,-148 C74,-184 58,-214 20,-240Z", "#a7a0c8")
        + brush((18, -238), (66, -210), (72, -148), 4) + brush((-60, -200), (-84, -166), (-80, -120), 3)
        + tone("M-46,-206 L-22,-196 L-30,-184 L-14,-168 L-40,-172 L-54,-158 L-52,-182 L-68,-190Z", ink)
        + brush((-30, -150), (0, -172), (44, -168), 3)))
    s.part(MOP, "hair", a=lag * .5, off=(6, -13), inner=(
        brush((10, -178), (90, -178), (170, -112), 4) + brush((0, -166), (70, -160), (132, -92), 4)
        + brush((-10, -160), (34, -146), (64, -56), 3) + brush((-26, -150), (0, -134), (8, -70), 3)
        + brush((96, -178), (160, -160), (202, -112), 3, "#aab4f4") + brush((40, -180), (90, -168), (124, -120), 3, "#aab4f4")))
    s.raw("</g>")


def leg(s, hip, foot, bend, near):
    """Baggy jeans from hip to shoe (knee by two-bone IK), shredded at knee and hem."""
    ax, ay = foot[0] - 6, foot[1] - 58
    l1, l2 = 92, 92
    dx, dy = ax - hip[0], ay - hip[1]
    d = min(math.hypot(dx, dy), l1 + l2 - 1)
    base = math.atan2(dx, dy)
    k = math.acos(max(-1, min(1, (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d)))) * bend
    kx, ky = hip[0] + math.sin(base + k) * l1, hip[1] + math.cos(base + k) * l1
    s.part(SHOE, "shoe", foot[0], foot[1] - 36, 0, inner=(
        tone("M-60,18 C0,28 60,26 120,16 L120,50 L-60,50Z", "#6a5fa6") + brush((-50, 18), (30, 30), (112, 16), 3)
        + tone("M70,-30 C60,-10 66,8 74,18 L120,18 L120,-30Z", "#f4f1ff") + brush((74, -18), (62, 0), (74, 20), 3)
        + "".join(f'<path d="M{8 + q * 13},{-34 + q * 6} l22,-7" stroke="{INK}" stroke-width="5"/>' for q in range(4))))
    s.raw(f'<path d="M{foot[0] + 26},{foot[1] - 60} q34,-2 40,28 q4,18 24,24" fill="none" stroke="{INK}" stroke-width="10" stroke-linecap="round"/>'
          f'<path d="M{foot[0] + 26},{foot[1] - 60} q34,-2 40,28 q4,18 24,24" fill="none" stroke="#dcd8f0" stroke-width="4" stroke-linecap="round"/>')
    t1, t2 = math.atan2(kx - hip[0], ky - hip[1]), math.atan2(ax - kx, ay - ky)
    n1, n2 = (math.cos(t1), -math.sin(t1)), (math.cos(t2), -math.sin(t2))
    nk = ((n1[0] + n2[0]) / 2, (n1[1] + n2[1]) / 2)
    P = lambda p, n, w, v=0, t=0: (p[0] + n[0] * w + math.sin(t) * v, p[1] + n[1] * w + math.cos(t) * v)
    f = lambda q: f"{q[0]:.1f},{q[1]:.1f}"
    a, h = (kx, ky), (ax, ay)
    path = f"M{f(P(hip, n1, 40, -16, t1))} C{f(P(hip, n1, 50, 40, t1))} {f(P(a, nk, 40, -30, t1))} {f(P(a, nk, 38))} "
    path += f"C{f(P(a, nk, 34, 30, t2))} {f(P(h, n2, 40, -40, t2))} {f(P(h, n2, 54, 14, t2))} "
    for i, (w, v) in enumerate(((40, 2), (30, 26), (16, 4), (2, 22), (-10, 2), (-26, 28), (-34, 6), (-52, 18))):
        path += f"L{f(P(h, n2, w, v, t2))} "
    path += f"C{f(P(h, n2, -40, -36, t2))} {f(P(a, nk, -36, 36, t2))} {f(P(a, nk, -34))} "
    path += f"C{f(P(a, nk, -38, -34, t1))} {f(P(hip, n1, -44, 40, t1))} {f(P(hip, n1, -40, -16, t1))}Z"
    q = lambda w, v: P(a, nk, w, v, (t1 + t2) / 2)
    inn = tone("M" + " L".join(f(q(w, v)) for w, v in ((-20, -20), (-4, -12), (14, -22), (32, -8), (24, 6), (34, 18), (10, 14), (-6, 24), (-14, 10), (-30, 8))) + "Z",
               C["skin"][1])
    for v in (-8, 2, 11):
        inn += brush(q(-22, v), q(4, v + 5), q(28, v - 2), 1.6, "#e6e3f4")
    r = lambda p, n, t: (lambda w, v: P(p, n, w, v, t))
    k1, k2 = r(hip, n1, t1), r(h, n2, t2)
    inn += brush(k1(40, 20), k1(14, 34), k1(-14, 28), 4) + brush(k1(36, 40), k1(18, 50), k1(-2, 50), 3)
    inn += brush(k2(-44, -30), k2(-14, -16), k2(20, -26), 5) + brush(k2(44, -14), k2(16, -2), k2(-14, -8), 4)
    inn += brush(k2(-36, -52), k2(-14, -44), k2(6, -50), 3) + brush(k1(-20, 0), q(-22, -40), q(-28, -26), 2.5)
    s.part(path, "jeans", inner=inn, off=(12, -6))


def arm(s, sh, a1, a2, hand, near, bat=None, bat_front=True, smear=None):
    ux, uy = d2(a1)
    el = (sh[0] + ux * 70, sh[1] + uy * 70)
    vx, vy = d2(a2)
    wr = (el[0] + vx * 62, el[1] + vy * 62)
    g = (wr[0] + vx * 20, wr[1] + vy * 20)
    s.part(UPPER, "sleeve", *sh, a1, inner=brush((-18, 50), (0, 60), (18, 48), 3) + brush((-18, 34), (-4, 42), (10, 38), 2.5))
    if bat is not None:
        if smear is not None:
            r0, r1 = 120, 296
            p = lambda ang, r: (g[0] + d2(ang)[0] * r, g[1] + d2(ang)[1] * r)
            n = 12
            n = 24
            at = lambda i: smear + (bat - smear) * i / n
            arc = [p(at(i), r1) for i in range(n + 1)] + [p(at(i), r1 - (r1 - r0) * (i / n) ** 1.3) for i in range(n, -1, -1)]
            s.raw('<path d="M' + " L".join(f"{x:.1f},{y:.1f}" for x, y in arc) + 'Z" fill="#d9d2ff" opacity=".55"/>')
        s.part(BAT, "wood", *g, bat, off=(6, -4), inner=(
            brush((-6, 120), (-12, 190), (-6, 262), 3) + brush((6, 150), (12, 200), (6, 240), 2)
            + "".join(f'<path d="M-14,{v} L14,{v + 9}" stroke="{INK}" stroke-width="6"/>' for v in range(-18, 60, 15))
            + tone("M-30,236 C-14,226 -4,246 8,232 C18,240 30,230 34,240 L34,300 L-30,300Z", "#3a1b38")
            + tone("M-10,238 L-4,214 L2,238Z M12,236 L15,222 L20,238Z", "#3a1b38")))
    s.part(FORE, "sleeve", *el, a2, inner=brush((-16, 6), (-2, 16), (16, 6), 3) + brush((-14, 20), (0, 28), (12, 24), 2.5))
    if hand == "fist":
        s.part(FIST, "skin", *wr, a2, inner="".join(brush((26, 6 + q * 11), (12, 8 + q * 11), (0, 5 + q * 11), 2.6) for q in range(4))
               + brush((-24, 8), (-10, 0), (6, 2), 3))
    else:
        s.part(CLAW, "skin", *wr, a2, inner=brush((-8, 40), (-8, 28), (-4, 20), 2.5) + brush((8, 40), (8, 28), (10, 18), 2.5))
    s.part(SLEEVE, "shirt", *sh, a1 * .9, inner=brush((-24, 0), (-8, 14), (-10, 34), 3) + brush((14, -16), (20, 4), (22, 30), 3))


# ---------------------------------------------------------------- poses
BASE = dict(hx=0.0, hy=0.0, lean=14.0, ha=-10.0, hdx=0.0, hdy=0.0, a1=-24.0, a2=140.0, bat=-140.0,
            b1=16.0, b2=34.0, ff=70.0, fb=-74.0, m=0.0, sq=1.0, lag=0.0, smear=None)


def pose(**k):
    p = dict(BASE)
    p.update(k)
    return p


def mix(a, b, t):
    return {k: (a[k] + (b[k] - a[k]) * t) if isinstance(a[k], (int, float)) and isinstance(b[k], (int, float)) else (b[k] if t > .5 else a[k]) for k in a}


FWD = pose(lean=28, ha=8, hx=26, hy=18, a1=34, a2=84, bat=98, b1=-60, b2=-34, m=1, ff=104, fb=-100)
BACK = pose(lean=-14, ha=12, hx=-24, hy=6, a1=-86, a2=-128, bat=-196, b1=66, b2=112, m=.85, ff=84, fb=-66)
UP = pose(lean=-8, ha=24, hy=-10, a1=-118, a2=-160, bat=-172, b1=48, b2=130, m=1, ff=62, fb=-62, sq=1.05)
DOWN = pose(lean=36, ha=-14, hx=0, hy=58, a1=22, a2=50, bat=66, b1=64, b2=96, m=.7, ff=100, fb=-104, sq=.96)
WIND = pose(lean=-22, ha=8, hx=-34, hy=10, a1=-100, a2=-150, bat=-118, b1=60, b2=96, m=.25, ff=92, fb=-60)
HIT = pose(lean=36, ha=4, hx=52, hy=30, a1=22, a2=80, bat=-272, b1=-70, b2=-50, m=1, ff=128, fb=-104)


def frame_list():
    out = []
    lo = pose(hy=16, lean=20, ha=-15, a1=-18, a2=136, bat=-134, b1=20, b2=42, sq=.975)
    for i in range(14):                                   # drops on the beat, creeps back up
        t = (i // 2) / 6.5                                # on twos, like hand animation
        k = math.sin(math.pi * min(1, t * 2.6) / 2) if t < .385 else (1 + math.cos(math.pi * (t - .385) / .615)) / 2
        p = mix(BASE, lo, k)
        p["lag"] = 9 * math.sin(2 * math.pi * t) * (1 - t)
        out.append((f"BF idle dance{i:04d}", p, i))
    for name, tgt in (("LEFT", FWD), ("RIGHT", BACK), ("UP", UP), ("DOWN", DOWN)):
        for i, k in enumerate((.78, 1.14, 1.05, 1.0, 1.0, 1.0, 1.0, 1.0)):
            p = mix(BASE, tgt, k)
            p["m"] = min(1.05, max(0, p["m"]))
            p["lag"] = (-16, 12, 6, 0, 0, 0, 0, 0)[i]
            out.append((f"BF NOTE {name}0{i:03d}", p, 40 + len(out)))
    seq = [mix(BASE, WIND, t) for t in (.25, .6, .9, 1.04, 1.0, 1.0, 1.0, 1.08)]
    seq += [mix(WIND, HIT, t) for t in (.45, 1.06, 1.02, 1.0, 1.0, 1.0)]
    for i, p in enumerate(seq):
        if i in (8, 9, 10):
            p["smear"] = p["bat"] + (0, 0, 0, 0, 0, 0, 0, 0, 75, 105, 40)[i]
        out.append((f"BF swing{i:04d}", p, 300 + i))
    return out


def draw_svg(p):
    s = Svg()
    hip = (FEET_X + p["hx"], FEET_Y - 212 + p["hy"])
    lean = math.radians(p["lean"])
    T = lambda x, y: (hip[0] + x * math.cos(lean) - y * math.sin(lean), hip[1] + x * math.sin(lean) + y * math.cos(lean))
    neck = T(10, -140 * p["sq"])
    arm(s, T(40, -108 * p["sq"]), p["b1"], p["b2"], "claw", False)
    leg(s, (hip[0] + 22, hip[1] + 6), (FEET_X + p["ff"], FEET_Y - 12), 1, False)
    leg(s, (hip[0] - 22, hip[1] + 6), (FEET_X + p["fb"], FEET_Y), 1, True)
    s.part("M-24,-20 L26,-20 L26,34 L-22,36Z", "skin", *neck, -p["lean"])
    s.part(SHIRT, "shirt", *hip, -p["lean"], 1, p["sq"], inner=(
        tone("M-20,-150 C-6,-126 24,-124 34,-146Z", C["skin"][1])
        + brush((-26, -142), (6, -108), (40, -142), 6)
        + '<path d="M2,-80 a30,31 0 1,1 .1,0" fill="none" stroke="#6d3a86" stroke-width="7" stroke-dasharray="60 7 38 9"/>'
        + '<path d="M6,-86 l-9,20 l12,8 l-14,20 l8,6 l-8,16" fill="none" stroke="#6d3a86" stroke-width="5"/>'
        + tone("M-50,-46 L-34,-58 L-26,-44 L-8,-46 L-22,-34 L-28,-18 L-38,-32Z", C["sleeve"][1])
        + tone("M34,-34 L52,-46 L64,-30 L48,-24 L42,-10Z", C["sleeve"][1])
        + brush((-50, -112), (-34, -84), (-46, -50), 4) + brush((-20, -30), (-8, -8), (-14, 22), 4)
        + brush((52, -104), (40, -70), (50, -44), 4) + brush((14, -40), (30, -14), (24, 18), 4) + brush((-56, -8), (-40, 0), (-34, 18), 3)))
    head(s, neck[0], neck[1] + 4, -p["lean"] * .35 + p["ha"] + p["lean"] * .0, p["m"], lag=p["lag"])
    arm(s, T(-34, -108 * p["sq"]), p["a1"], p["a2"], "fist", True, bat=p["bat"], smear=p["smear"])
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">' + "".join(s.out) + "</svg>")


def rasterize(svgs, w, h, scale=1):
    """Render SVG strings with Chromium; returns RGBA images."""
    from playwright.sync_api import sync_playwright
    out = []
    with sync_playwright() as pw:
        exe = "/opt/pw-browsers/chromium"
        b = pw.chromium.launch(**({"executable_path": exe} if os.path.isfile(exe) or os.path.islink(exe) else {}))
        pg = b.new_page(viewport={"width": w, "height": h}, device_scale_factor=scale)
        for svg in svgs:
            pg.set_content(f'<body style="margin:0;background:transparent">{svg}</body>')
            out.append(Image.open(io.BytesIO(pg.screenshot(omit_background=True))).convert("RGBA"))
        b.close()
    return out


def distorted(img, seed):
    """Now and then a torn row, so he never looks quite stable."""
    rng = np.random.default_rng(700 + seed)
    if rng.random() > .3:
        return img
    a = np.asarray(img).copy()
    for _ in range(int(rng.integers(1, 3))):
        y, h = int(rng.integers(120, H - 160)), int(rng.integers(5, 14))
        a[y:y + h] = np.roll(a[y:y + h], int(rng.choice([-1, 1]) * rng.integers(8, 20)), axis=1)
    return Image.fromarray(a, "RGBA")


def render(frames):
    """Draw each distinct pose once; repeated poses share one image, so the
    packer stores them once and the sheet fits a phone's 4096 px limit."""
    svgs = [draw_svg(p) for _, p, _ in frames]
    first = {}
    for i, v in enumerate(svgs):
        first.setdefault(v, i)
    keys = list(first)
    n = max(1, min(4, os.cpu_count() or 1))
    with Pool(n) as pool:
        parts = pool.starmap(rasterize, [(keys[k::n], W, H) for k in range(n)])
    imgs = {keys[k::n][j]: distorted(im, frames[first[keys[k::n][j]]][2]) for k in range(n) for j, im in enumerate(parts[k])}
    return [(f[0], imgs[v]) for f, v in zip(frames, svgs)]


def icon():
    """300x150 health icon: [normal | losing]."""
    out = Image.new("RGBA", (300, 150))
    svgs = []
    for m in (0.0, 1.0):
        s = Svg()
        head(s, 205, 300 - 30 * m, 0, m)
        svgs.append('<svg xmlns="http://www.w3.org/2000/svg" width="450" height="400">' + "".join(s.out) + "</svg>")
    for i, im in enumerate(rasterize(svgs, 450, 400)):
        im = im.crop(im.getbbox())
        im.thumbnail((146, 146), Image.LANCZOS)
        out.alpha_composite(im, (i * 150 + (150 - im.width) // 2, (150 - im.height) // 2))
    return out


def build(out_images, pack):
    drawn, flipped = render(frame_list()), {}
    for _, im in drawn:
        if id(im) not in flipped:
            flipped[id(im)] = im.transpose(Image.FLIP_LEFT_RIGHT)
    frames = [(n, flipped[id(im)]) for n, im in drawn]
    sheet, xml = pack(frames, "bf-shadow")
    os.makedirs(os.path.join(out_images, "characters"), exist_ok=True)
    os.makedirs(os.path.join(out_images, "icons"), exist_ok=True)
    sheet.save(os.path.join(out_images, "characters", "bf-shadow.png"), optimize=True)
    with open(os.path.join(out_images, "characters", "bf-shadow.xml"), "w", encoding="utf-8") as f:
        f.write(xml)
    icon().save(os.path.join(out_images, "icons", "bf-shadow.png"))
    return sheet.size, len(frames)
