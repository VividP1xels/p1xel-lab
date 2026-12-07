"""The TV: an old CRT on a cabinet. Its screen shows a crude broadcast face."""
import math
import random

from PIL import Image

from render import Canvas, ellipse_pts, rot, spline

FW, FH = 480, 600
GROUND = 590

COL = {
    "case": (186, 168, 136), "trim": (92, 74, 60), "wood": (110, 72, 46), "wood2": (84, 54, 36),
    "knob": (60, 52, 46), "screen": (70, 104, 122), "face": (236, 246, 255),
}

IDLE = dict(dx=0, dy=0, tilt=0, sy=1.0, look=(0, 0), mouth="smile", ant=0, eyes="dot", hue=0)
POSES = {
    "idle": IDLE,
    "left": dict(IDLE, dx=-10, tilt=-7, look=(-1, 0), mouth="a", ant=-12),
    "down": dict(IDLE, dy=16, sy=0.92, look=(0, 1), mouth="o", ant=10),
    "up": dict(IDLE, dy=-18, sy=1.06, look=(0, -1), mouth="e", ant=-6),
    "right": dict(IDLE, dx=10, tilt=7, look=(1, 0), mouth="a", ant=12),
}


def lerp(a, b, t):
    out = {}
    for k, v in a.items():
        w = b[k]
        if isinstance(v, tuple):
            out[k] = tuple(x + (y - x) * t for x, y in zip(v, w))
        elif isinstance(v, str):
            out[k] = w
        else:
            out[k] = v + (w - v) * t
    return out


def rrect(cx, cy, w, h, r, n=6):
    pts = []
    for qx, qy, a0 in [(1, -1, -90), (1, 1, 0), (-1, 1, 90), (-1, -1, 180)]:
        ccx, ccy = cx + qx * (w / 2 - r), cy + qy * (h / 2 - r)
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            pts.append((ccx + r * math.cos(a), ccy + r * math.sin(a)))
    return pts


def draw_tv(P, seed=0, size=(FW, FH), stand=True, ox=0, oy=0, scale=1.0, nosignal=False):
    cv = Canvas(*size)
    rnd = random.Random(seed)
    base = (240 + P["dx"] * 0.3, 418)          # where the set sits on the cabinet

    def G(p):
        """body transform: squash from the base, then tilt, then move."""
        x, y = p
        y = base[1] + (y - base[1]) * P["sy"]
        x, y = rot((x, y), P["tilt"], base)
        return (ox + (x + P["dx"]) * scale, oy + (y + P["dy"] * (1 if y < base[1] else 0)) * scale)

    def S(p):  # static parts (cabinet)
        return (ox + p[0] * scale, oy + p[1] * scale)

    if stand:
        cab = [S(p) for p in rrect(240, 500, 360, 160, 10)]

        def cdet(d, s):
            for y in (448, 500, 552):
                a, b = S((80, y)), S((400, y))
                d.line([(a[0] * s, a[1] * s), (b[0] * s, b[1] * s)], fill=COL["wood2"] + (255,), width=int(3 * s))
            for kx in (160, 320):
                c = S((kx, 474))
                d.ellipse([(c[0] - 7) * s, (c[1] - 7) * s, (c[0] + 7) * s, (c[1] + 7) * s], fill=(200, 170, 90, 255))
        cv.part(cv.mask(polys=[cab]), COL["wood"], cdet, shade=16, light=5, outline=5)
        legs = [[S((90, 578)), S((110, 578)), S((104, GROUND)), S((94, GROUND))], [S((370, 578)), S((390, 578)), S((386, GROUND)), S((376, GROUND))]]
        cv.part(cv.mask(polys=legs), COL["wood2"], shade=2, light=0, outline=4)

    # antennas
    a = P["ant"]
    for tip in [(150 + a, 40), (360 + a * 1.4, 70)]:
        stem = [G((250, 150)), G(tip)]
        cv.part(cv.mask(lines=[(stem, 6 * scale)]), (170, 170, 180), shade=0, light=0, outline=3.5 * scale)
        cv.part(cv.mask(circles=[(*G(tip), 11 * scale)]), (200, 200, 210), shade=3, light=2, outline=3.5 * scale)
    cv.part(cv.mask(polys=[[G(p) for p in rrect(250, 156, 90, 34, 14)]]), COL["trim"], shade=4, light=2, outline=4 * scale)

    # body
    body = [G(p) for p in rrect(240, 290, 400, 260, 40)]

    def bdet(d, s):
        for k in range(6):  # speaker grille
            y = 230 + k * 18
            p0, p1 = G((372, y)), G((420, y))
            d.line([(p0[0] * s, p0[1] * s), (p1[0] * s, p1[1] * s)], fill=COL["trim"] + (255,), width=int(4 * s * scale))
    cv.part(cv.mask(polys=[body]), COL["case"], bdet, shade=24, light=8, outline=6 * scale)
    for ky in (180, 200 + 160):
        pass
    for k, ky in enumerate((176, 346)):
        c = G((396, ky))
        cv.part(cv.mask(circles=[(*c, 15 * scale)]), COL["knob"], shade=4, light=3, outline=4 * scale)

    # screen
    scr_c = (196, 290)
    scr = [G(p) for p in rrect(scr_c[0], scr_c[1], 290, 212, 34)]
    screen_col = (120, 30, 40) if P["hue"] else COL["screen"]
    sm = cv.mask(polys=[scr])
    cv.glow(sm, (90, 150, 190) if not P["hue"] else (200, 40, 50), radius=18 * scale, strength=0.6)

    def sdet(d, s):
        # scanlines and snow
        for y in range(150, 430, 6):
            p0, p1 = G((40, y)), G((360, y))
            d.line([(p0[0] * s, p0[1] * s), (p1[0] * s, p1[1] * s)], fill=(0, 0, 0, 40), width=int(2 * s * scale))
        for _ in range(900 if nosignal else 240):
            x, y = G((rnd.uniform(50, 345), rnd.uniform(185, 395)))
            v = rnd.randint(120, 255)
            r = rnd.choice([1, 1.5, 2]) * scale
            d.ellipse([(x - r) * s, (y - r) * s, (x + r) * s, (y + r) * s], fill=(v, v, v, rnd.randint(60, 200)))
        # a rolling bright band
        yb = 190 + (seed * 37) % 200
        band = [G((40, yb)), G((360, yb)), G((360, yb + 14)), G((40, yb + 14))]
        d.polygon([(x * s, y * s) for x, y in band], fill=(255, 255, 255, 36))
        if nosignal:
            return
        lx, ly = P["look"]
        fc = (scr_c[0] + lx * 30, scr_c[1] + ly * 18)
        white = COL["face"] + (255,)
        # eyes
        for ex in (-52, 52):
            e = G((fc[0] + ex, fc[1] - 34))
            if P["eyes"] == "x":
                for sgn in (-1, 1):
                    a0, a1 = G((fc[0] + ex - 14, fc[1] - 48)), G((fc[0] + ex + 14, fc[1] - 20))
                    if sgn > 0:
                        a0, a1 = G((fc[0] + ex + 14, fc[1] - 48)), G((fc[0] + ex - 14, fc[1] - 20))
                    d.line([(a0[0] * s, a0[1] * s), (a1[0] * s, a1[1] * s)], fill=white, width=int(7 * s * scale))
            else:
                r = 15 * scale
                d.ellipse([(e[0] - r) * s, (e[1] - r * 1.3) * s, (e[0] + r) * s, (e[1] + r * 1.3) * s], fill=white)
        # mouth
        shapes = {
            "smile": [(-64, 18), (-30, 46), (30, 46), (64, 18), (30, 34), (-30, 34)],
            "sad": [(-56, 48), (-24, 26), (24, 26), (56, 48), (24, 36), (-24, 36)],
            "a": [(-60, 14), (60, 14), (40, 62), (0, 74), (-40, 62)],
            "o": [(-26, 10), (26, 10), (32, 46), (0, 70), (-32, 46)],
            "e": [(-74, 14), (74, 14), (60, 48), (0, 56), (-60, 48)],
        }
        pts = spline([G((fc[0] + x, fc[1] + y)) for x, y in shapes[P["mouth"]]], steps=5)
        d.polygon([(x * s, y * s) for x, y in pts], fill=white)
    cv.part(sm, screen_col, sdet, shade=0, light=0, outline=6 * scale)
    # glass reflection
    gl = [G(p) for p in [(70, 196), (150, 192), (96, 260), (64, 262)]]
    lay = cv.layer()
    from PIL import ImageDraw
    ImageDraw.Draw(lay).polygon([(x * 2, y * 2) for x, y in gl], fill=(255, 255, 255, 50))
    cv.paint(lay)
    return cv.image()


def frame_list():
    frames = []
    for i in range(8):
        b = [6, 4, 2, 1, 0, 0, 0, 0][i]
        frames.append(("idle", i, dict(IDLE, dy=b, sy=1 - b * 0.006, ant=(-1) ** i * 3), i))
    for name in ("left", "down", "up", "right"):
        for i, t in enumerate([1.2, 1.07, 1.0, 1.0]):
            p = lerp(IDLE, POSES[name], t)
            p["ant"] += (-1) ** i * 2
            frames.append((name, i, p, 20 + i + len(frames)))
    return frames


def icons():
    """150x150 x2: normal and losing (no signal)."""
    out = Image.new("RGBA", (300, 150), (0, 0, 0, 0))
    for k, (mouth, eyes, ns) in enumerate([("smile", "dot", False), ("sad", "x", False)]):
        im = draw_tv(dict(IDLE, mouth=mouth, eyes=eyes), seed=5 + k, size=(150, 150), stand=False, ox=-30, oy=-44, scale=0.44, nosignal=ns)
        out.paste(im, (k * 150, 0))
    return out
