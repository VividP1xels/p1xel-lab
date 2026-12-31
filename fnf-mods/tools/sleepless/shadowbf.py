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
    skin=("#b9b1d8", "#5f5590"), hair=("#6871b8", "#2f2c69"), cap=("#582a48", "#2a132d"),
    shirt=("#cfcae2", "#706696"), sleeve=("#40284f", "#211331"), jeans=("#4c4d8c", "#25224f"),
    shoe=("#c6c0de", "#655b90"), wood=("#93696a", "#4c3248"), void=("#0b0616", "#0b0616"),
)
BLACK = "#0b0616"


def d2(a):
    """Unit vector for an angle: 0 = straight down, + = forward (right)."""
    r = math.radians(a)
    return math.sin(r), math.cos(r)


class Svg:
    def __init__(self):
        self.out, self.n = [], 0

    def part(self, path, col, x=0, y=0, a=0, sx=1, sy=1, inner="", lw=5, off=(15, -11)):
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
FACE = ("M-60,-84 C-62,-60 -56,-42 -42,-28 C-34,{c0} 0,{c1} 36,{c1} C72,{c1} 100,{c2} 107,-40 "
        "C124,-46 128,-62 115,-74 C105,-86 108,-108 104,-130 L-52,-138Z")
EAR = "M-56,-80 C-74,-108 -104,-126 -124,-126 C-116,-92 -96,-58 -54,-52Z"
CAP = ("M-88,-112 C-108,-172 -66,-232 8,-234 C58,-236 98,-212 108,-168 C92,-166 84,-160 76,-152 "
       "C30,-158 -34,-142 -88,-112Z")
BRIM = "M-66,-152 C-104,-160 -152,-146 -186,-108 C-172,-108 -166,-104 -160,-96 C-146,-102 -138,-100 -130,-92 C-112,-104 -90,-110 -70,-112Z"
NAPE = "M-44,-128 C-72,-112 -92,-88 -116,-50 C-100,-56 -90,-58 -82,-56 C-90,-38 -96,-24 -104,-8 C-80,-18 -62,-34 -50,-52 C-50,-40 -52,-30 -56,-18 C-38,-34 -30,-60 -28,-90Z"
MOP = ("M-60,-128 C-44,-176 6,-208 66,-204 C84,-216 106,-216 126,-206 C118,-203 113,-199 110,-194 "
       "C138,-191 162,-180 180,-158 C168,-162 158,-162 150,-158 C178,-142 198,-114 202,-80 C190,-98 177,-108 162,-114 "
       "C174,-90 172,-62 156,-28 C154,-58 146,-76 134,-88 C136,-68 128,-48 110,-32 C113,-56 109,-74 98,-86 "
       "C92,-64 78,-48 56,-38 C63,-60 62,-78 54,-92 C44,-72 28,-60 4,-54 C16,-72 18,-88 10,-102 "
       "C-4,-84 -24,-74 -50,-70 C-38,-86 -32,-98 -32,-108 C-46,-96 -60,-88 -80,-86 C-66,-100 -60,-114 -60,-128Z")
STRAY = "M20,-222 C24,-250 44,-268 74,-272 C60,-258 56,-246 58,-234 C74,-248 92,-252 112,-246 C92,-238 80,-226 74,-208Z"
SHIRT = ("M-52,-128 C-34,-142 -14,-146 0,-140 C14,-134 30,-138 42,-130 C62,-104 68,-54 62,-14 "
         "C64,4 70,16 80,30 L58,22 L54,48 L34,20 L20,44 L8,18 L-10,52 L-20,20 L-42,40 L-46,16 L-74,30 "
         "C-62,8 -64,-20 -66,-52 C-68,-84 -64,-108 -52,-128Z")
UPPER = "M-17,-10 C-4,-20 12,-18 18,-6 C24,20 20,48 16,76 L-15,76 C-22,50 -24,18 -17,-10Z"
SLEEVE = ("M-30,-8 C-26,-32 18,-36 28,-12 C34,4 36,22 42,40 L24,30 L20,52 L6,30 L-6,48 L-14,28 L-36,40 C-32,22 -34,8 -30,-8Z")
FORE = "M-15,-8 C-4,-18 10,-16 16,-6 C24,16 28,38 26,66 L14,56 L4,70 L-8,56 L-22,64 C-24,40 -22,14 -15,-8Z"
FIST = ("M-15,-10 L-23,2 C-31,8 -31,20 -24,27 C-26,36 -20,43 -10,43 C-4,49 6,49 11,44 C20,46 28,42 29,34 "
        "C37,30 38,20 32,15 C36,7 32,-1 24,-3 L15,-10Z")
CLAW = ("M-16,-8 C-26,6 -26,22 -20,32 C-26,48 -24,62 -16,74 C-12,60 -10,48 -6,40 C-6,56 -2,72 8,82 C10,66 8,50 8,40 "
        "C14,52 22,62 34,66 C32,50 26,38 22,28 C34,30 42,26 48,16 C36,16 26,8 18,-6 C8,-14 -8,-14 -16,-8Z")
# side view: thick sole that curls up at the toe; and a three-quarter view, toe turned out toward us
SHOE = ("M-30,-44 C-42,-22 -50,0 -45,16 C-52,22 -50,37 -38,38 L-8,36 C2,31 10,31 20,37 L52,37 "
        "C78,37 104,29 119,12 C128,-2 118,-17 100,-20 C80,-23 62,-24 46,-34 C38,-40 32,-48 26,-54Z")
SHOE3 = ("M-24,-52 C-30,-34 -46,-22 -66,-14 C-96,-4 -110,18 -99,36 C-88,51 -58,55 -32,49 C-8,45 20,40 34,28 "
         "C44,16 40,-2 36,-16 C32,-32 30,-42 28,-54Z")
BAT = ("M-7,-26 C-14,-30 -14,-40 0,-40 C14,-40 14,-30 7,-26 C9,40 10,90 17,140 C24,190 26,240 18,276 "
       "C12,292 -12,292 -18,276 C-26,240 -24,190 -17,140 C-10,90 -9,40 -7,-26Z")


def head(s, x, y, a, mouth, blink=0.0, lag=0.0):
    """Head group. mouth 0 = grin, 1 = screaming."""
    m = mouth
    face = FACE.format(c0=f"{6 + 42 * m:.0f}", c1=f"{27 + 62 * m:.0f}", c2=f"{8 + 40 * m:.0f}")
    s.raw(f'<g transform="translate({x:.1f},{y:.1f}) rotate({-a:.2f})">')
    s.part(NAPE, "hair", a=lag * 0.6, inner=brush((-34, -110), (-62, -80), (-88, -40), 5))
    s.part(BRIM, "cap", a=0, inner=brush((-74, -130), (-120, -134), (-164, -108), 3) + tone("M-120,-150 L-104,-128 L-128,-124Z", INK))
    s.part(EAR, "skin", inner=tone("M-66,-78 C-82,-98 -100,-108 -110,-110 C-102,-88 -88,-70 -66,-66Z", "#5e5298"))
    # face: everything under the hair drowns in black; the eyes are only two pinpricks in it
    ink = BLACK
    f = tone("M-70,-140 L-70,-60 C-50,-66 -44,-40 -50,-10 L-20,-6 C-34,-30 -30,-60 -10,-72Z", C["skin"][1])
    f += tone("M-60,-140 L116,-140 L118,-84 C112,-66 100,-58 88,-62 C76,-58 68,-64 62,-72 C56,-54 34,-50 18,-58 "
              "C2,-60 -4,-72 -14,-84 C-30,-82 -46,-90 -60,-92Z", ink)
    f += tone("M4,-66 C8,-46 4,-34 7,-14 C12,-30 13,-46 14,-62Z M26,-60 C31,-34 27,-18 32,10 C37,-14 37,-36 36,-60Z "
              "M88,-66 C91,-46 87,-34 91,-12 C97,-32 97,-46 97,-64Z", ink)
    f += brush((-50, -76), (-46, -58), (-34, -50), 3) + brush((-46, -30), (-40, -10), (-22, 6), 3)
    f += brush((118, -62), (108, -58), (108, -48), 3)
    jaw = 54 * m
    lipL, lipR = (-38, -56 - 4 * m), (107, -50)
    top = f"M{lipL[0]},{lipL[1]} C0,{-24 - 8 * m:.0f} 72,{-20 - 8 * m:.0f} {lipR[0]},{lipR[1]}"
    mouthp = f"{top} C108,{-18 + jaw * .7:.0f} 88,{2 + jaw:.0f} 42,{8 + jaw:.0f} C0,{6 + jaw:.0f} -30,{-18 + jaw * .7:.0f} {lipL[0]},{lipL[1]}Z"
    s.n += 1
    mid = s.n
    f += f'<clipPath id="m{mid}"><path d="{mouthp}"/></clipPath><g clip-path="url(#m{mid})"><path d="{mouthp}" fill="{ink}"/>'

    def bez(t, dy):
        q = 1 - t
        px = q ** 3 * lipL[0] + 3 * q * q * t * 0 + 3 * q * t * t * 72 + t ** 3 * lipR[0]
        py = q ** 3 * lipL[1] + 3 * q * q * t * (-24 - 8 * m) + 3 * q * t * t * (-20 - 8 * m) + t ** 3 * lipR[1]
        return px, py + dy

    def low(t):
        px, _ = bez(t, 0)
        return px, (7 + jaw) - (52 + jaw * .6) * abs(2 * t - 1) ** 2.6
    nt = 14
    for k in range(nt):
        t0, t1 = k / nt, (k + 1) / nt
        a0, a1, tm = bez(t0, -8), bez(t1, -8), (t0 + t1) / 2
        ln = (17 + 6 * math.sin(math.pi * tm)) * (1 + .35 * m) + (0, 3, 1, 8, 0, 2, 5, 0, 2, 0, 7, 1, 3, 0)[k]
        e0, e1 = bez(t0 + .012, ln), bez(t1 - .012, ln - (3 if k % 2 else 0))
        f += (f'<path d="M{a0[0]:.1f},{a0[1]:.1f} L{a1[0]:.1f},{a1[1]:.1f} L{e1[0]:.1f},{e1[1]:.1f} '
              f'Q{(e0[0] + e1[0]) / 2:.1f},{max(e0[1], e1[1]) + 5:.1f} {e0[0]:.1f},{e0[1]:.1f}Z" fill="#f4f1ff" stroke="{ink}" stroke-width="2"/>')
        b0, b1 = low(t0), low(t1)
        lh = 15 * (1 + .2 * m)
        f += (f'<path d="M{b0[0] + 1:.1f},{b0[1] + 6:.1f} L{b1[0] - 1:.1f},{b1[1] + 6:.1f} L{b1[0] - 2:.1f},{b1[1] - lh:.1f} '
              f'Q{(b0[0] + b1[0]) / 2:.1f},{min(b0[1], b1[1]) - lh - 4:.1f} {b0[0] + 2:.1f},{b0[1] - lh:.1f}Z" fill="#cfc8ee" stroke="{ink}" stroke-width="2.6"/>')
    if m > .4:
        f += tone(f"M20,{jaw + 6:.0f} C24,{jaw - 26:.0f} 70,{jaw - 26:.0f} 78,{jaw + 6:.0f}Z", "#6d3558")
    f += "</g>" + f'<path d="{mouthp}" fill="none" stroke="{INK}" stroke-width="6" stroke-linejoin="round"/>'
    f += brush((-50, -64), (-42, -56), (-28, -50), 4) + brush((-34, -44), (-30, -20), (-14, -2), 2.5)
    s.part(face, "skin", inner=f)
    s.part(STRAY, "hair", a=lag)
    s.part(CAP, "cap", inner=(
        tone("M20,-240 C60,-236 104,-212 112,-160 L70,-148 C74,-184 58,-214 20,-240Z", "#a7a0c8")
        + brush((18, -238), (66, -210), (72, -148), 4) + brush((-60, -200), (-84, -166), (-80, -120), 3)
        + tone("M-46,-206 L-22,-196 L-30,-184 L-14,-168 L-40,-172 L-54,-158 L-52,-182 L-68,-190Z", ink)
        + brush((-30, -150), (0, -172), (44, -168), 3)))
    s.part(MOP, "hair", a=lag * .5, off=(10, -20), inner=(
        tone("M-60,-128 C-30,-120 -10,-128 14,-150 C10,-124 22,-108 54,-92 C44,-72 28,-60 4,-54 C16,-72 18,-88 10,-102 C-4,-84 -24,-74 -50,-70 C-38,-86 -32,-98 -32,-108 C-46,-96 -60,-88 -80,-86Z", C["hair"][1])
        + tone("M60,-150 C84,-128 92,-104 98,-86 C92,-64 78,-48 56,-38 C66,-70 66,-110 60,-150Z M108,-158 C126,-134 132,-110 134,-88 C136,-68 128,-48 110,-32 C122,-74 118,-116 108,-158Z M140,-150 C156,-132 162,-120 162,-114 C174,-90 172,-62 156,-28 C164,-76 156,-112 140,-150Z", C["hair"][1])
        + brush((6, -186), (60, -176), (98, -90), 4) + brush((40, -194), (108, -180), (136, -92), 4) + brush((-20, -160), (20, -150), (52, -94), 4)
        + brush((80, -196), (140, -178), (164, -116), 4) + brush((-44, -140), (-20, -134), (8, -104), 3)
        + brush((60, -200), (120, -192), (172, -140), 2.5, "#97a0e2")))
    if blink < 0.5:                                        # the eyes burn through the hair
        s.raw(tone("M8,-88 C22,-92 44,-84 56,-70 C40,-58 20,-62 8,-88Z M76,-72 C86,-86 100,-92 112,-90 C110,-70 94,-60 76,-72Z", BLACK)
              + '<ellipse cx="35" cy="-75" rx="4.4" ry="5.4" fill="#fff"/><ellipse cx="96" cy="-78" rx="3.8" ry="4.8" fill="#fff"/>')
    s.raw("</g>")


def leg(s, hip, foot, tilt=0.0, turned=False, k_out=1):
    """Ripped jeans from hip to shoe (knee by two-bone IK). tilt > 0 lifts the
    heel, < 0 lifts the toe; turned shows the shoe three-quarter on."""
    th = math.radians(tilt)
    px, qx, qy = (72, -72, -36) if tilt >= 0 else (-36, 36, -36)
    ox = foot[0] + px + qx * math.cos(th) - qy * math.sin(th)
    oy = foot[1] + qx * math.sin(th) + qy * math.cos(th)
    s.raw(f'<ellipse cx="{foot[0] + (-30 if turned else 34 + max(-60, min(34, tilt * 1.6)))}" cy="{foot[1] + 4}" rx="{98 - min(40, abs(tilt)):.0f}" ry="13" fill="#05020c" opacity=".5"/>')
    if turned:
        s.part(SHOE3, "shoe", ox, oy - 8, 0, inner=(
            tone("M-120,14 C-100,42 -50,42 -20,34 C10,28 30,20 50,8 L50,60 L-120,60Z", "#3b3266")
            + brush((-104, 16), (-60, 44), (40, 14), 3) + tone("M-120,20 C-100,-2 -76,-8 -56,-8 C-44,4 -46,22 -58,34 C-84,38 -108,32 -120,20Z", "#e4e0f4")
            + brush((-60, -12), (-40, 6), (-60, 36), 3) + "".join(brush((-46 + q * 16, -20 - q * 8), (-30 + q * 16, -4 - q * 8), (-8 + q * 12, -8 - q * 8), 4) for q in range(4))
            + tone("M10,-60 C24,-30 26,0 10,26 L50,20 L50,-60Z", C["shoe"][1]) + brush((-34, 40), (-32, 46), (-32, 56), 2) + brush((-4, 34), (-2, 40), (0, 50), 2)))
    else:
        s.part(SHOE, "shoe", ox, oy, -tilt, inner=(
            tone("M-60,16 C-20,24 60,24 128,2 L130,50 L-60,50Z", "#3b3266") + brush((-50, 15), (30, 28), (122, 3), 3)
            + tone("M78,-34 C64,-14 68,6 80,15 L130,2 L130,-34Z", "#e4e0f4") + brush((82, -24), (62, -4), (82, 17), 3)
            + tone("M-60,-50 L-14,-50 C-24,-20 -22,0 -14,17 L-60,17Z", C["shoe"][1])
            + "".join(brush((14 + q * 13, -42 + q * 8), (30 + q * 11, -34 + q * 7), (48 + q * 9, -36 + q * 6), 4) for q in range(4))))
    ax, ay = ox + 26 * math.sin(th), oy - 26 * math.cos(th)
    l1, l2 = 116, 112
    dx, dy = ax - hip[0], ay - hip[1]
    d = min(math.hypot(dx, dy), l1 + l2 - 1)
    base = math.atan2(dx, dy)
    k = math.acos(max(-1, min(1, (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d)))) * k_out
    kx, ky = hip[0] + math.sin(base + k) * l1, hip[1] + math.cos(base + k) * l1
    t1, t2 = math.atan2(kx - hip[0], ky - hip[1]), math.atan2(ax - kx, ay - ky)
    n1, n2 = (math.cos(t1), -math.sin(t1)), (math.cos(t2), -math.sin(t2))
    nk = ((n1[0] + n2[0]) / 2, (n1[1] + n2[1]) / 2)
    P = lambda p, n, w, v=0, t=0: (p[0] + n[0] * w + math.sin(t) * v, p[1] + n[1] * w + math.cos(t) * v)
    f = lambda q: f"{q[0]:.1f},{q[1]:.1f}"
    a, h = (kx, ky), (ax, ay)
    path = f"M{f(P(hip, n1, 40, -16, t1))} C{f(P(hip, n1, 50, 40, t1))} {f(P(a, nk, 40, -30, t1))} {f(P(a, nk, 38))} "
    path += f"C{f(P(a, nk, 34, 30, t2))} {f(P(h, n2, 30, -44, t2))} {f(P(h, n2, 42, 2, t2))} "
    for i, (w, v) in enumerate(((38, 14), (28, 8), (18, 19), (6, 10), (-6, 22), (-14, 11), (-26, 20), (-32, 8), (-42, 12))):
        path += f"L{f(P(h, n2, w, v, t2))} "
    path += f"C{f(P(h, n2, -34, -34, t2))} {f(P(a, nk, -36, 36, t2))} {f(P(a, nk, -34))} "
    path += f"C{f(P(a, nk, -38, -34, t1))} {f(P(hip, n1, -44, 40, t1))} {f(P(hip, n1, -40, -16, t1))}Z"
    q = lambda w, v: P(a, nk, w, v, (t1 + t2) / 2)
    inn = tone("M" + " L".join(f(q(w, v)) for w, v in ((-20, -20), (-4, -12), (14, -22), (32, -8), (24, 6), (34, 18), (10, 14), (-6, 24), (-14, 10), (-30, 8))) + "Z",
               C["skin"][1])
    for v in (-8, 2, 11):
        inn += brush(q(-22, v), q(4, v + 5), q(28, v - 2), 1.6, "#e6e3f4")
    # solid shadow down the back of the leg
    inn += tone(f"M{f(P(hip, n1, -60, -20, t1))} L{f(P(hip, n1, -16, -10, t1))} L{f(q(-14, -26))} L{f(q(-22, 30))} L{f(P(h, n2, -14, 0, t2))} L{f(P(h, n2, -60, 30, t2))} L{f(q(-60, 0))}Z", C["jeans"][1], .85)
    r = lambda p, n, t: (lambda w, v: P(p, n, w, v, t))
    k1, k2 = r(hip, n1, t1), r(h, n2, t2)
    inn += brush(k1(40, 20), k1(14, 34), k1(-14, 28), 4) + brush(k1(36, 40), k1(18, 50), k1(-2, 50), 3)
    inn += brush(k2(-44, -30), k2(-14, -16), k2(20, -26), 5) + brush(k2(44, -14), k2(16, -2), k2(-14, -8), 4)
    inn += brush(k2(-40, -6), k2(-8, 6), k2(38, -4), 4) + brush(k2(36, -30), k2(10, -36), k2(-20, -30), 4)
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
        s.part(FIST, "skin", *wr, a2, inner="".join(brush((36, 8 + q * 12), (16, 10 + q * 11), (-2, 6 + q * 10), 3.4) for q in range(3))
               + tone("M-34,-12 L-10,-12 C-18,8 -16,28 -8,50 L-34,50Z", C["skin"][1]) + brush((-26, 26), (-12, 18), (2, 22), 3))
    else:
        s.part(CLAW, "skin", *wr, a2, inner=brush((-8, 40), (-8, 28), (-4, 20), 2.5) + brush((8, 40), (8, 28), (10, 18), 2.5))
    s.part(SLEEVE, "shirt", *sh, a1 * .9, inner=brush((-24, 0), (-8, 14), (-10, 34), 3) + brush((14, -16), (20, 4), (22, 30), 3))


# ---------------------------------------------------------------- poses
BASE = dict(hx=0.0, hy=0.0, lean=14.0, ha=-10.0, hdx=0.0, hdy=0.0, a1=-24.0, a2=140.0, bat=-140.0,
            b1=16.0, b2=34.0, ff=70.0, fb=-74.0, m=0.0, sq=1.06, lag=0.0, smear=None,
            ft=0.0, nt=0.0, turned=True, k=-.45)


def pose(**k):
    p = dict(BASE)
    p.update(k)
    return p


def mix(a, b, t):
    return {k: (a[k] + (b[k] - a[k]) * t) if isinstance(a[k], (int, float)) and isinstance(b[k], (int, float)) else (b[k] if t > .5 else a[k]) for k in a}


FWD = pose(lean=28, ha=8, hx=26, hy=18, a1=34, a2=84, bat=98, b1=-60, b2=-34, m=1, ff=118, fb=-122, nt=34, turned=False, k=1, ft=0)
BACK = pose(lean=-14, ha=12, hx=-24, hy=6, a1=-86, a2=-128, bat=-196, b1=66, b2=112, m=.85, ff=96, fb=-66, ft=-20)
UP = pose(lean=-8, ha=24, hy=-10, a1=-118, a2=-160, bat=-172, b1=48, b2=130, m=1, ff=62, fb=-62, sq=1.12)
DOWN = pose(lean=36, ha=-14, hx=0, hy=78, a1=22, a2=50, bat=66, b1=64, b2=96, m=.7, ff=112, fb=-128, sq=1.0, nt=46, turned=False, k=1)
WIND = pose(lean=-22, ha=8, hx=-34, hy=10, a1=-100, a2=-150, bat=-118, b1=60, b2=96, m=.25, ff=100, fb=-60, ft=-26)
HIT = pose(lean=36, ha=4, hx=52, hy=30, a1=22, a2=80, bat=-272, b1=-70, b2=-50, m=1, ff=140, fb=-134, nt=42, turned=False, k=1)


def frame_list():
    out = []
    lo = pose(hy=16, lean=20, ha=-15, a1=-18, a2=136, bat=-134, b1=20, b2=42, sq=1.03)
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
    hip = (FEET_X + p["hx"], FEET_Y - 252 + p["hy"])
    lean = math.radians(p["lean"])
    T = lambda x, y: (hip[0] + x * math.cos(lean) - y * math.sin(lean), hip[1] + x * math.sin(lean) + y * math.cos(lean))
    neck = T(10, -140 * p["sq"])
    arm(s, T(40, -108 * p["sq"]), p["b1"], p["b2"], "claw", False)
    leg(s, (hip[0] + 22, hip[1] + 6), (FEET_X + p["ff"], FEET_Y - 16), p["ft"])
    leg(s, (hip[0] - 22, hip[1] + 6), (FEET_X + p["fb"], FEET_Y), p["nt"], p["turned"] > .5, p["k"])
    s.part("M-24,-20 L26,-20 L26,34 L-22,36Z", "skin", *neck, -p["lean"])
    s.part(SHIRT, "shirt", *hip, -p["lean"], 1, p["sq"], inner=(
        tone("M-20,-150 C-6,-126 24,-124 34,-146Z", C["skin"][1])
        + brush((-26, -142), (6, -108), (40, -142), 6)
        + '<path d="M-2,-86 a25,27 0 1,1 -.1,0" fill="none" stroke="#6d3a86" stroke-width="7" stroke-dasharray="70 8 40 9"/>'
        + '<path d="M4,-94 l-10,24 l12,6 l-12,20 l6,24" fill="none" stroke="#6d3a86" stroke-width="5"/>'
        + tone("M-50,-46 L-34,-58 L-26,-44 L-8,-46 L-22,-34 L-28,-18 L-38,-32Z", C["sleeve"][1])
        + tone("M34,-34 L52,-46 L64,-30 L48,-24 L42,-10Z", C["sleeve"][1])
        + brush((-50, -112), (-34, -84), (-46, -50), 4) + brush((-20, -30), (-8, -8), (-14, 22), 4)
        + brush((52, -104), (40, -70), (50, -44), 4) + brush((14, -40), (30, -14), (24, 18), 4) + brush((-56, -8), (-40, 0), (-34, 18), 3)))
    head(s, neck[0], neck[1] + 4, -p["lean"] * .35 + p["ha"] + p["lean"] * .0, p["m"], lag=p["lag"])
    arm(s, T(-34, -108 * p["sq"]), p["a1"], p["a2"], "fist", True, bat=p["bat"], smear=p["smear"])
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">' + "".join(s.out) + "</svg>")


def contour(img, px=3):
    """A heavier line round the whole silhouette than inside it."""
    from scipy.ndimage import distance_transform_edt
    a = np.asarray(img).astype(np.float32)
    ring = np.clip(px + .5 - distance_transform_edt(a[..., 3] < 200), 0, 1)
    base = Image.fromarray(np.dstack([np.full(ring.shape, v, np.uint8) for v in (11, 6, 22)] + [(ring * 255).astype(np.uint8)]), "RGBA")
    return Image.alpha_composite(base, img)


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
    imgs = {keys[k::n][j]: distorted(contour(im), frames[first[keys[k::n][j]]][2]) for k in range(n) for j, im in enumerate(parts[k])}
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
