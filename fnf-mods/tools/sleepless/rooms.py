"""The house: living room, bedroom, hallway. Vector artwork rendered by
Chromium: inked objects with real perspective, layered light (moon, lamp, TV),
long shadows, haze and clutter. Glow sprites are separate so the stage scripts
can flicker them."""
import math
import os
import random

from PIL import Image, ImageDraw, ImageFilter

W, H = 2800, 1600          # every room image; placed at (-750, -350) in the world
OX, OY = 750, 350
INK = "#120a22"


def glow_sprite(path, w, h, color, shape="ellipse", alpha=160):
    img = Image.new("RGBA", (w, h), color + (0,))
    d = ImageDraw.Draw(img)
    pad = min(w, h) * 0.22
    if shape == "ellipse":
        d.ellipse([pad, pad, w - pad, h - pad], fill=color + (alpha,))
    elif shape == "cone":
        d.polygon([(w / 2 - w * 0.08, 0), (w / 2 + w * 0.08, 0), (w - pad, h - pad), (pad, h - pad)], fill=color + (alpha,))
    elif shape == "beam":
        d.polygon([(w * 0.1, 0), (w * 0.45, 0), (w * 0.95, h - pad), (w * 0.45, h - pad)], fill=color + (alpha,))
    img.filter(ImageFilter.GaussianBlur(min(w, h) * 0.12)).save(path)


class Art:
    def __init__(self, seed):
        self.o, self.r, self.n = [], random.Random(seed), 0

    def add(self, *s):
        self.o += s

    def p(self, d, fill, ink=6, extra=""):
        self.o.append(f'<path d="{d}" fill="{fill}" stroke="{INK}" stroke-width="{ink}" stroke-linejoin="round" {extra}/>')

    def poly(self, pts, fill, ink=6, extra=""):
        self.p("M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts) + "Z", fill, ink, extra)

    def box(self, x0, y0, x1, y1, fill, ink=6, wob=3, extra=""):
        w = lambda: self.r.uniform(-wob, wob)       # hand-drawn: no corner is quite square
        self.poly([(x0 + w(), y0 + w()), (x1 + w(), y0 + w()), (x1 + w(), y1 + w()), (x0 + w(), y1 + w())], fill, ink, extra)

    def tone(self, d, fill, o=1.0, f=""):
        self.o.append(f'<path d="{d}" fill="{fill}" opacity="{o}" {f}/>')

    def line(self, d, w=4, col=INK, o=1.0):
        self.o.append(f'<path d="{d}" fill="none" stroke="{col}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round" opacity="{o}"/>')

    def grad(self, a, b, vert=True):
        self.n += 1
        self.o.append(f'<linearGradient id="g{self.n}" x1="0" y1="0" x2="{0 if vert else 1}" y2="{1 if vert else 0}">'
                      f'<stop offset="0" stop-color="{a}"/><stop offset="1" stop-color="{b}"/></linearGradient>')
        return f"url(#g{self.n})"

    def glow(self, x, y, rx, ry, col, o):
        self.n += 1
        self.o.append(f'<radialGradient id="g{self.n}"><stop offset="0" stop-color="{col}" stop-opacity="{o}"/>'
                      f'<stop offset=".45" stop-color="{col}" stop-opacity="{o * .38:.3f}"/><stop offset="1" stop-color="{col}" stop-opacity="0"/></radialGradient>'
                      f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="url(#g{self.n})" style="mix-blend-mode:screen"/>')

    def stains(self, x0, y0, x1, y1, n, col, o):
        for _ in range(n):
            x, y, s = self.r.uniform(x0, x1), self.r.uniform(y0, y1), self.r.uniform(30, 130)
            pts = [(x + math.cos(k) * s * self.r.uniform(.5, 1.2), y + math.sin(k) * s * self.r.uniform(.4, 1)) for k in [i * .7 for i in range(9)]]
            self.o.append('<path d="M' + " L".join(f"{a:.0f},{b:.0f}" for a, b in pts) + f'Z" fill="{col}" opacity="{o}" filter="url(#b20)"/>')

    def crack(self, x, y, a, n=6, w=4, col=INK, o=.8):
        d = f"M{x:.0f},{y:.0f}"
        for k in range(n):
            a += self.r.uniform(-.7, .7)
            x, y = x + math.cos(a) * self.r.uniform(18, 46), y + math.sin(a) * self.r.uniform(18, 46)
            d += f" L{x:.0f},{y:.0f}"
            if n > 3 and self.r.random() < .4:
                self.crack(x, y, a + self.r.choice([-1, 1]), 3, w * .6, col, o)
        self.line(d, w, col, o)

    def save(self, folder, vign=(1290, 830), haze="#2a2460"):
        import shadowbf
        defs = "<defs>" + "".join(f'<filter id="b{k}" x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation="{k}"/></filter>' for k in (4, 10, 20, 45)) + (
            '<filter id="paper" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".012 .02" numOctaves="4" seed="4"/>'
            '<feColorMatrix values="0 0 0 0 .03  0 0 0 0 .01  0 0 0 0 .08  1.5 0 0 0 -.62"/></filter>'
            f'<radialGradient id="vg" gradientUnits="userSpaceOnUse" cx="{vign[0]}" cy="{vign[1]}" r="1620" gradientTransform="translate(0,{vign[1] * .28:.0f}) scale(1,.72)">'
            '<stop offset=".42" stop-color="#07030f" stop-opacity="0"/><stop offset="1" stop-color="#07030f" stop-opacity=".9"/></radialGradient></defs>')
        end = (f'</g><rect width="{W}" height="{H}" filter="url(#paper)" opacity=".26"/>'
               f'<rect y="1080" width="{W}" height="300" fill="{haze}" opacity=".22" filter="url(#b45)"/>'
               f'<rect width="{W}" height="{H}" fill="url(#vg)"/>')
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}">{defs}<rect width="{W}" height="{H}" fill="#0c0718"/>'
               f'<g transform="translate({OX},{OY})">' + "".join(self.o) + end + "</svg>")
        shadowbf.rasterize([svg], W, H)[0].convert("RGB").save(os.path.join(folder, "room.png"), optimize=True)


def floor(a, y0, y1, vx, vy, col, dark, planks=46):
    a.add(f'<rect x="-760" y="{y0}" width="2830" height="{y1 - y0}" fill="{a.grad(dark, col)}"/>')
    edge = lambda x, y: vx + (x - vx) * (y - vy) / (y1 - vy)
    xs = [-2800 + k * (6800 / planks) for k in range(planks + 1)]
    for i, x in enumerate(xs[:-1]):
        if a.r.random() < .5:
            q = [(edge(x, y0), y0), (edge(xs[i + 1], y0), y0), (xs[i + 1], y1), (x, y1)]
            a.tone("M" + " L".join(f"{u:.0f},{v:.0f}" for u, v in q) + "Z", a.r.choice(["#000", "#8a7be0"]), a.r.uniform(.03, .11))
        a.line(f"M{edge(x, y0):.0f},{y0} L{x:.0f},{y1}", 4)
        for _ in range(3):
            t = a.r.random() ** 1.4
            y = y0 + (y1 - y0) * t
            a.line(f"M{edge(x, y):.0f},{y:.0f} L{edge(xs[i + 1], y):.0f},{y:.0f}", 2 + 3 * t)


def shadow(a, x, y, rx, ry, o=.6):
    a.add(f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="#06030e" opacity="{o}" filter="url(#b10)"/>')


def window(a, x0, y0, x1, y1, tree=True):
    """A tall window: moon, clouds, a dead tree, rain, broken pane."""
    a.box(x0 - 34, y0 - 34, x1 + 34, y1 + 30, "#3b2a55", 8)
    a.box(x0 - 60, y1 + 22, x1 + 60, y1 + 54, "#4c3768", 7)
    a.add(f'<clipPath id="w{x0}"><rect x="{x0}" y="{y0}" width="{x1 - x0}" height="{y1 - y0}"/></clipPath><g clip-path="url(#w{x0})">')
    a.add(f'<rect x="{x0}" y="{y0}" width="{x1 - x0}" height="{y1 - y0}" fill="{a.grad("#1a1c58", "#5a62c4")}"/>')
    mx, my = x0 + (x1 - x0) * .66, y0 + (y1 - y0) * .3
    a.glow(mx, my, 260, 260, "#c9d2ff", .9)
    a.add(f'<circle cx="{mx}" cy="{my}" r="56" fill="#eef0ff"/><circle cx="{mx - 16}" cy="{my + 10}" r="12" fill="#c3c8ee"/><circle cx="{mx + 20}" cy="{my - 16}" r="8" fill="#c3c8ee"/>')
    for k in range(5):
        yy = y0 + (y1 - y0) * (.3 + .13 * k)
        a.tone(f"M{x0 - 40},{yy + 40:.0f} C{x0 + 60},{yy - 20:.0f} {x0 + 140},{yy + 50:.0f} {x0 + 230},{yy:.0f} C{x1 - 40},{yy - 40:.0f} {x1},{yy + 30:.0f} {x1 + 50},{yy + 6:.0f} L{x1 + 50},{yy + 60:.0f} L{x0 - 40},{yy + 70:.0f}Z", "#23246c", .5)
    a.tone(f"M{x0 - 10},{y1} L{x0 - 10},{y1 - 70} L{x0 + 50},{y1 - 110} L{x0 + 100},{y1 - 70} L{x0 + 100},{y1 - 44} L{x1 + 10},{y1 - 60} L{x1 + 10},{y1}Z", "#0f0b2c")
    if tree:
        def br(x, y, ang, ln, w):
            if w < 1.5:
                return
            x2, y2 = x + math.cos(ang) * ln, y + math.sin(ang) * ln
            a.line(f"M{x:.0f},{y:.0f} Q{(x + x2) / 2 + a.r.uniform(-9, 9):.0f},{(y + y2) / 2:.0f} {x2:.0f},{y2:.0f}", w, "#0f0b2c")
            for _ in range(2 + (a.r.random() < .4)):
                br(x2, y2, ang + a.r.uniform(-.85, .85), ln * a.r.uniform(.62, .84), w * .62)
        br(x0 + (x1 - x0) * .24, y1, -1.45, 105, 20)
    for _ in range(80):
        x, y = a.r.uniform(x0, x1 + 40), a.r.uniform(y0, y1)
        a.line(f"M{x:.0f},{y:.0f} l-7,26", 1.6, "#cfd6ff", .4)
    a.add("</g>")
    cx, cy = (x0 + x1) / 2, y0 + (y1 - y0) * .5
    a.box(cx - 8, y0, cx + 8, y1, "#4c3768", 5, 1)
    a.box(x0, cy - 8, x1, cy + 8, "#4c3768", 5, 1)
    for k in range(5):
        a.crack(x0 + 50, y1 - 60, k * 1.25, 3, 2.5, "#dfe4ff", .8)


def curtain(a, x, y0, y1, w, side, col, dk):
    """Heavy torn curtain gathered to one side."""
    n = 6
    d = f"M{x},{y0} L{x + w},{y0} C{x + w + side * 14},{y0 + 200} {x + w - side * 20},{y1 - 200} {x + w + side * 16},{y1 - 30} "
    for k in range(n * 2, -1, -1):
        d += f"L{x + w * k / (n * 2):.0f},{y1 + (a.r.uniform(10, 46) if k % 2 else a.r.uniform(-40, -6)):.0f} "
    a.p(d + f"C{x - 14},{y1 - 200} {x + 10},{y0 + 200} {x},{y0}Z", col, 8)
    for k in range(1, n):
        u = x + w * k / n
        a.tone(f"M{u - 9},{y0 + 6} C{u - 16},{y0 + 220} {u + 8},{y1 - 180} {u - 6},{y1 - 34} L{u + 9},{y1 - 34} C{u + 18},{y1 - 180} {u + 2},{y0 + 220} {u + 5},{y0 + 6}Z", dk)


def frame(a, x, y, w, h, tilt, kind):
    a.add(f'<g transform="translate({x},{y}) rotate({tilt})">')
    a.tone(f"M12,16 h{w} v{h} h-{w}Z", "#07030f", .5)
    a.box(0, 0, w, h, "#8a6470", 7)
    a.box(15, 15, w - 15, h - 15, a.grad("#8f88c4", "#4b4488"), 5, 1)
    cx = w / 2
    if kind == "family":                                    # someone scratched the faces out
        for dx, s in ((-46, 1), (0, .74), (44, .94)):
            a.p(f"M{cx + dx - 26 * s},{h - 17} C{cx + dx - 28 * s},{h - 17 - 56 * s} {cx + dx + 28 * s},{h - 17 - 56 * s} {cx + dx + 26 * s},{h - 17}Z", "#2c2358", 4)
            a.add(f'<ellipse cx="{cx + dx}" cy="{h - 17 - 66 * s}" rx="{18 * s}" ry="{21 * s}" fill="#cfc9ec" stroke="{INK}" stroke-width="4"/>')
            z = "".join(f" l{26 if q % 2 else -26},{7}" for q in range(6))
            a.line(f"M{cx + dx + 13},{h - 17 - 90 * s:.0f}{z}", 5)
    else:
        a.p(f"M{cx - 48},{h - 17} C{cx - 52},{h - 80} {cx + 52},{h - 80} {cx + 48},{h - 17}Z", "#2c2358", 4)
        a.p(f"M{cx - 32},{h * .4} C{cx - 34},{h * .16} {cx + 34},{h * .16} {cx + 32},{h * .4} C{cx + 28},{h * .66} {cx - 28},{h * .66} {cx - 32},{h * .4}Z", "#cfc9ec", 4)
        a.tone(f"M{cx - 22},{h * .38} a10,12 0 1,0 .1,0Z M{cx + 14},{h * .38} a10,12 0 1,0 .1,0Z", "#0b0616")
        a.line(f"M{cx - 20},{h * .53} Q{cx},{h * .6} {cx + 20},{h * .52}", 4)
    a.line(f"M20,{h * .4} L{w * .4},18 M30,{h * .62} L{w * .6},18", 5, "#fff", .16)
    a.add("</g>")


# ------------------------------------------------------------------ living room
def living_room(folder):
    a = Art(1)
    a.add(f'<rect x="-760" y="-360" width="2830" height="960" fill="{a.grad("#241a48", "#4a3a7c")}"/>')
    for x in range(-760, 2070, 104):                        # damask wallpaper
        a.tone(f"M{x},-360 h52 v960 h-52Z", "#1a1038", .28)
        for y in range(-340, 600, 128):
            a.tone(f"M{x + 26},{y} C{x + 50},{y + 26} {x + 50},{y + 42} {x + 26},{y + 78} C{x + 2},{y + 42} {x + 2},{y + 26} {x + 26},{y}Z M{x + 26},{y + 84} l12,14 l-12,14 l-12,-14Z", "#7a68b8", .26)
    a.stains(-700, -300, 2000, 540, 26, "#0c0620", .35)
    for x, y, w, h in ((330, -190, 120, 190), (1530, -60, 90, 230), (640, 330, 70, 130)):   # peeling paper
        a.p(f"M{x},{y} L{x + w},{y - 14} L{x + w - 12},{y + h * .5} L{x + w * .7},{y + h} L{x + w * .45},{y + h * .72} L{x + w * .2},{y + h * .9} L{x + 8},{y + h * .4}Z", "#1c1236", 4)
        a.p(f"M{x + w},{y - 14} C{x + w + 40},{y + 30} {x + w + 20},{y + h * .4} {x + w - 12},{y + h * .5} C{x + w - 6},{y + 40} {x + w - 20},{y + 10} {x + w},{y - 14}Z", "#8274bc", 4)
    a.crack(700, -350, 1.3, 9, 5)
    a.crack(-240, 520, -1.2, 6, 4)
    a.add(f'<rect x="-760" y="-360" width="2830" height="70" fill="#2b1c44" stroke="{INK}" stroke-width="8"/>')
    a.box(-770, 520, 2080, 700, a.grad("#4a3058", "#2c1b3e"), 8)
    a.box(-770, 505, 2080, 534, "#6b4a72", 6)
    for x in range(-740, 2060, 186):
        a.box(x, 556, x + 150, 676, "#3a2549", 5)
        a.line(f"M{x + 12},666 L{x + 12},568 L{x + 138},568", 4, "#8a6496", .6)
    floor(a, 700, 1260, 640, 250, "#59406e", "#24163a")
    a.box(-770, 688, 2080, 712, "#2a1938", 6)
    # rug, worn and turned up at one corner
    a.p("M-330,1010 C-330,850 180,792 620,792 C1090,792 1580,846 1590,1000 L1600,1160 C1580,1196 1540,1210 1490,1212 L-250,1212 C-310,1180 -334,1100 -330,1010Z", "#5d2546", 8)
    a.line("M-262,1016 C-240,880 210,832 620,832 C1060,832 1480,876 1514,1010 L1524,1150", 12, "#b58aa8", .8)
    a.line("M-220,1030 C-190,908 230,862 620,862 C1040,862 1430,902 1466,1024", 5, "#b58aa8", .6)
    for k in range(-5, 6):
        x = 630 + k * 158
        a.tone(f"M{x},930 l46,46 l-46,46 l-46,-46Z", "#8f4a72", .8)
        a.tone(f"M{x},952 l24,24 l-24,24 l-24,-24Z", "#e0c3d8", .35)
    # bookshelf: crammed, books toppled, a gap
    shadow(a, -450, 716, 250, 26)
    a.box(-690, -150, -250, 712, "#3c2550", 9)
    a.box(-664, -124, -276, 690, "#150c28", 5)
    cols = ["#7b3a5a", "#4d4c98", "#8d7aa8", "#3f6a86", "#66407e", "#a68a94", "#2f2b66"]
    for y in (30, 190, 350, 510, 676):
        x = -656
        while x < -310:
            bw, bh = a.r.randint(20, 42), a.r.randint(84, 128)
            q = a.r.random()
            if q < .12:
                x += 34
                continue
            t = a.r.uniform(8, 17) if q > .82 else a.r.uniform(-1, 1)
            a.add(f'<g transform="rotate({t:.1f},{x},{y})">')
            a.box(x, y - bh, x + bw, y, a.r.choice(cols), 4, 1)
            a.line(f"M{x + 6},{y - bh + 16} H{x + bw - 6} M{x + 6},{y - bh + 24} H{x + bw - 6} M{x + 6},{y - 16} H{x + bw - 6}", 2.5, "#d8c8e8", .6)
            a.add("</g>")
            x += bw + (16 if t > 5 else 3)
        a.box(-672, y, -268, y + 18, "#5a3a68", 5)
    a.line("M-664,-124 Q-590,-110 -560,-30 M-664,-60 Q-620,-70 -600,-124 M-664,-90 Q-606,-96 -580,-80", 2, "#cfc9ec", .5)
    frame(a, -190, -110, 250, 180, -3, "family")
    frame(a, -150, 130, 160, 200, 5, "one")
    frame(a, 120, -190, 170, 210, -2, "one")
    # long-case clock, 11:02
    shadow(a, 545, 712, 120, 20)
    a.p("M450,-60 C470,-150 620,-150 640,-60 L640,690 L656,712 L434,712 L450,690Z", "#4a2c50", 9)
    a.add(f'<circle cx="545" cy="0" r="74" fill="#e2dcf2" stroke="{INK}" stroke-width="9"/>')
    for k in range(12):
        q = k * math.pi / 6
        a.line(f"M{545 + 54 * math.sin(q):.0f},{-54 * math.cos(q):.0f} L{545 + 64 * math.sin(q):.0f},{-64 * math.cos(q):.0f}", 6 if k % 3 == 0 else 3)
    a.line("M545,0 L528,-34", 9)
    a.line("M545,0 L558,-54", 6)
    a.box(484, 130, 606, 520, "#150c28", 7)
    a.line("M545,140 L572,390", 6, "#a68a94")
    a.add(f'<circle cx="575" cy="410" r="32" fill="#b99aa8" stroke="{INK}" stroke-width="6"/>')
    a.line("M500,150 L560,500", 12, "#fff", .08)
    # window with torn curtains
    window(a, 880, -130, 1290, 400)
    a.box(770, -204, 1400, -180, "#6b4a72", 6)
    curtain(a, 780, -190, 560, 130, 1, "#6d2c50", "#431a36")
    curtain(a, 1260, -190, 540, 130, -1, "#6d2c50", "#431a36")
    # couch: sagging, stuffing coming out, a blanket thrown over it
    shadow(a, 1200, 800, 480, 44, .75)
    a.p("M800,470 C860,420 1000,440 1180,436 C1380,440 1520,416 1590,470 L1610,700 L784,700Z", "#54408c", 9)
    for x in (990, 1190, 1395):
        a.line(f"M{x},452 C{x - 10},520 {x + 8},580 {x},640", 5)
    for x in (890, 1090, 1290, 1490):
        a.add(f'<circle cx="{x}" cy="530" r="9" fill="#2c1f58" stroke="{INK}" stroke-width="4"/>')
        a.line(f"M{x - 12},522 l-28,-18 M{x + 12},522 l28,-18 M{x},542 l2,30", 3)
    for x0, x1 in ((836, 1068), (1062, 1300), (1294, 1560)):
        a.p(f"M{x0},636 C{x0 + 30},604 {x1 - 30},604 {x1},636 L{x1 + 4},716 C{x1 - 40},736 {x0 + 40},736 {x0 - 4},716Z", "#6650a4", 8)
        a.line(f"M{x0 + 16},706 C{x0 + 70},716 {x1 - 70},716 {x1 - 16},704", 4, "#a48fe0", .6)
    a.box(806, 712, 1590, 780, "#3e2d6e", 8)
    for x in (716, 1556):
        a.p(f"M{x},560 C{x},500 {x + 128},500 {x + 128},560 L{x + 122},800 L{x + 8},800Z", "#5c4798", 9)
        a.add(f'<path d="M{x + 24},566 a40,34 0 1,1 80,0 a40,34 0 1,1 -80,0" fill="#7a64bc" stroke="{INK}" stroke-width="5"/>')
    a.p("M1350,430 C1420,410 1500,418 1540,440 L1560,610 L1530,730 L1500,690 L1470,740 L1430,690 L1396,730 L1372,620Z", "#8a3f66", 8)
    a.line("M1372,520 C1440,500 1500,520 1552,508 M1380,600 C1440,590 1500,606 1556,590 M1420,424 C1410,520 1440,610 1430,690 M1490,424 C1500,540 1480,620 1500,690", 5, "#c98cae", .6)
    a.p("M930,610 l30,-16 l18,22 l26,-14 l-4,30 l-40,14Z", "#e2dcf2", 4)
    # end table, dead plant, floor lamp
    shadow(a, 1790, 806, 130, 24)
    a.box(1690, 590, 1890, 626, "#6b4a72", 7)
    a.box(1712, 626, 1732, 806, "#4a2c50", 6)
    a.box(1850, 626, 1870, 806, "#4a2c50", 6)
    a.p("M1720,520 L1800,520 L1786,592 L1734,592Z", "#7b3a5a", 6)
    a.line("M1760,520 C1754,440 1716,420 1690,440 M1760,520 C1770,430 1800,400 1836,416 M1758,480 C1750,410 1762,380 1748,350 M1764,500 C1790,470 1820,474 1840,500", 7, "#2c2348")
    a.line("M1920,300 L1920,800", 14)
    a.line("M1920,300 L1920,800", 6, "#8a6470")
    a.p("M1856,300 L1984,300 L2030,440 L1810,440Z", a.grad("#ffdca8", "#c27a78"), 8)
    a.line("M1890,304 L1862,436 M1950,304 L1976,436", 4, INK, .5)
    a.add(f'<ellipse cx="1920" cy="806" rx="70" ry="16" fill="#4a2c50" stroke="{INK}" stroke-width="6"/>')
    # tapes, popcorn and a remote on the rug
    for x, y, t in ((1040, 1010, -14), (1100, 1050, 9), (930, 1086, 30), (-60, 1060, -8)):
        a.add(f'<g transform="translate({x},{y}) rotate({t})">')
        a.box(0, 0, 130, 62, "#1c1430", 5, 1)
        a.box(20, 12, 110, 44, "#cfc9ec", 3, 1)
        a.add(f'<circle cx="44" cy="28" r="9" fill="{INK}"/><circle cx="86" cy="28" r="9" fill="{INK}"/></g>')
    a.p("M1210,960 L1330,950 L1316,1070 L1230,1074Z", "#c9c2e8", 7)
    a.line("M1236,960 L1246,1070 M1270,956 L1272,1072 M1302,954 L1296,1070", 11, "#8f3a5c")
    for _ in range(26):
        x, y = a.r.uniform(1150, 1400), a.r.uniform(1050, 1110)
        a.add(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{a.r.uniform(6, 11):.0f}" fill="#efe6d8" stroke="{INK}" stroke-width="3"/>')
    # light: moon through the window, the lamp, the TV
    a.tone("M880,400 L1290,400 L1040,1230 L330,1230Z", "#8ea0ff", .17, 'filter="url(#b20)"')
    a.glow(1920, 420, 560, 560, "#ffb27a", .75)
    a.glow(380, 560, 900, 640, "#5b86ff", .55)
    a.save(folder)
    glow_sprite(os.path.join(folder, "tvglow.png"), 1400, 1200, (120, 160, 255), alpha=95)
    glow_sprite(os.path.join(folder, "lampglow.png"), 900, 900, (255, 180, 130), alpha=80)


# ------------------------------------------------------------------ bedroom
def bedroom(folder):
    a = Art(2)
    a.add(f'<rect x="-760" y="-360" width="2830" height="1080" fill="{a.grad("#17163f", "#38397c")}"/>')
    for x in range(-760, 2080, 78):
        a.line(f"M{x},-360 V700", 12, "#0f0c30", .3)
    for _ in range(70):                                     # glow-in-the-dark stars, half fallen off
        x, y, s = a.r.uniform(-720, 2030), a.r.uniform(-330, 380), a.r.uniform(6, 13)
        a.tone(f"M{x:.0f},{y - s:.0f} l{s * .3:.0f},{s * .7:.0f} l{s * .7:.0f},{s * .3:.0f} l-{s * .7:.0f},{s * .3:.0f} l-{s * .3:.0f},{s * .7:.0f} l-{s * .3:.0f},-{s * .7:.0f} l-{s * .7:.0f},-{s * .3:.0f} l{s * .7:.0f},-{s * .3:.0f}Z", "#b8c2ff", a.r.uniform(.15, .5))
    a.stains(-700, -300, 2000, 600, 22, "#080420", .45)
    a.crack(700, -300, 1.5, 9, 5)
    a.crack(-60, 200, 2.6, 7, 5)
    floor(a, 700, 1260, 330, 200, "#3d3a78", "#15123a")
    a.box(-770, 660, 2080, 712, "#2a2458", 7)
    # the doorway: a corridor that goes back much too far
    a.box(-34, -160, 674, 716, "#4a3262", 10)
    a.box(-6, -132, 646, 716, "#352148", 6)
    a.poly([(20, -106), (620, -106), (620, 716), (20, 716)], "#05020c", 7)
    x0, y0, x1, y1 = 20, -106, 620, 716
    for k in range(7):
        t = .24
        n = (x0 + (320 - x0) * t, y0 + (330 - y0) * t, x1 + (320 - x1) * t, y1 + (330 - y1) * t)
        c = ["#1d1646", "#191240", "#150f38", "#110b2e", "#0d0824", "#09051a", "#060312"][k]
        a.poly([(n[0], n[1]), (n[2], n[1]), (n[2], n[3]), (n[0], n[3])], c, 4)
        a.line(f"M{x0:.0f},{y0:.0f} L{n[0]:.0f},{n[1]:.0f} M{x1:.0f},{y0:.0f} L{n[2]:.0f},{n[1]:.0f} M{x0:.0f},{y1:.0f} L{n[0]:.0f},{n[3]:.0f} M{x1:.0f},{y1:.0f} L{n[2]:.0f},{n[3]:.0f}", 4)
        x0, y0, x1, y1 = n
    a.glow(320, 330, 130, 170, "#7d76ff", .5)
    for y, ln in ((250, 90), (282, 118), (316, 100), (350, 76)):       # claw marks on the frame
        a.line(f"M650,{y} q18,{ln * .4:.0f} 6,{ln}", 7)
    # the door itself, swung in toward us
    a.poly([(646, -132), (800, -190), (800, 790), (646, 716)], a.grad("#5c3d74", "#35214c"), 9)
    for u, v in ((.06, .44), (.52, .94)):
        q = lambda t, h: (646 + 154 * t, (-132 - 58 * t) + (848 + 132 * t) * h)
        a.poly([q(.2, u), q(.82, u), q(.82, v), q(.2, v)], "#432b58", 6)
    a.add(f'<circle cx="776" cy="330" r="16" fill="#c4a0a8" stroke="{INK}" stroke-width="6"/>')
    # window and curtains over the desk side
    window(a, 900, -170, 1190, 330)
    curtain(a, 830, -210, 430, 90, 1, "#3b3f96", "#242566")
    curtain(a, 1180, -210, 420, 90, -1, "#3b3f96", "#242566")
    # posters, one torn
    a.add('<g transform="translate(1340,-190) rotate(-4)">')
    a.p("M0,0 L220,0 L220,210 L188,240 L200,300 L0,300Z", "#8f3a5c", 7)
    a.add('<text x="18" y="70" font-family="DejaVu Sans" font-weight="900" font-size="62" fill="#f1dcea" transform="skewX(-10) translate(14,0)">LOUD</text>')
    a.p("M110,120 C60,120 50,190 86,212 L90,240 L132,240 L136,212 C172,190 160,120 110,120Z", "#f1dcea", 5)
    a.tone("M76,176 a14,16 0 1,0 .1,0Z M144,176 a14,16 0 1,0 .1,0Z", INK)
    a.add("</g>")
    a.add('<g transform="translate(1640,-130) rotate(3)">')
    a.box(0, 0, 200, 250, "#3f6a86", 7)
    a.tone("M20,210 L80,80 L120,150 L150,110 L184,210Z", "#16334a")
    a.add('<circle cx="144" cy="58" r="22" fill="#d8e6f4"/></g>')
    # nightstand: alarm clock 1:13, glass, lamp off
    shadow(a, 1060, 800, 150, 26, .7)
    a.box(940, 560, 1190, 596, "#6a4678", 7)
    a.box(956, 596, 1174, 800, "#4a2f60", 8)
    for y in (612, 704):
        a.box(976, y, 1154, y + 78, "#3a2350", 5)
        a.add(f'<circle cx="1065" cy="{y + 38}" r="9" fill="#c4a0a8" stroke="{INK}" stroke-width="4"/>')
    a.p("M968,470 L1120,470 L1130,560 L958,560Z", "#1c1430", 7)
    a.add('<rect x="976" y="484" width="138" height="60" fill="#2a0612"/><text x="984" y="535" font-family="DejaVu Sans Mono" font-weight="900" font-size="54" fill="#ff3d5a">1:13</text>')
    a.p("M1140,500 L1180,500 L1174,560 L1146,560Z", "#9fb4e8", 5, 'fill-opacity=".6"')
    # the bed: headboard, crumpled sheets, a blanket dragged to the floor
    shadow(a, 1640, 1000, 520, 60, .8)
    a.p("M1200,330 C1290,250 1440,300 1560,270 C1700,240 1860,280 1960,250 L2080,250 L2080,700 L1200,700Z", "#5a3a6c", 10)
    for x in (1300, 1440, 1580, 1720, 1860, 1990):
        a.line(f"M{x},330 V600", 7)
    a.p("M1190,600 C1400,560 1900,560 2090,600 L2090,960 L1200,960Z", "#cfc9ec", 9)
    a.p("M1236,560 C1250,490 1330,500 1400,494 C1480,488 1530,520 1520,580 C1516,626 1440,630 1370,632 C1290,636 1224,630 1236,560Z", "#e9e6f8", 8)
    a.line("M1290,530 C1330,560 1380,560 1420,540 M1330,600 C1370,580 1410,584 1440,600 M1262,580 l30,-8", 5, "#8f87c0")
    a.p("M1380,650 C1500,600 1640,640 1760,610 C1900,580 2000,610 2090,600 L2090,1010 C1980,1030 1900,1000 1800,1030 C1700,1056 1620,1020 1520,1050 C1440,1080 1330,1110 1250,1090 C1290,1050 1330,980 1340,900 C1350,820 1340,720 1380,650Z", "#46479c", 10)
    a.tone("M1420,700 C1390,800 1410,920 1330,1070 C1400,1070 1450,1040 1470,980 C1500,880 1450,790 1470,690Z M1660,660 C1630,780 1690,880 1640,1020 C1700,1024 1740,1000 1744,950 C1750,850 1700,760 1730,640Z M1900,620 C1880,760 1930,860 1890,1000 L1960,1010 C1980,880 1940,760 1960,610Z", "#2c2a70")
    a.line("M1400,670 C1520,640 1640,670 1760,640 C1880,616 1980,640 2080,630", 7, "#8d92ea", .7)
    a.line("M1560,680 C1540,780 1580,880 1550,1010 M1820,650 C1800,770 1850,880 1810,1000", 5)
    for x, y in ((1480, 780), (1600, 900), (1780, 760), (1850, 900), (2000, 780), (1990, 940), (1440, 980)):
        a.tone(f"M{x},{y - 22} l7,15 l16,7 l-16,7 l-7,15 l-7,-15 l-16,-7 l16,-7Z", "#aab2ff", .6)
    # two eyes under the bed
    a.tone("M1212,962 L1330,962 C1320,990 1300,1010 1280,1026 L1212,1010Z", "#04020a")
    a.add('<ellipse cx="1246" cy="988" rx="6" ry="8" fill="#fff"/><ellipse cx="1274" cy="986" rx="5" ry="7" fill="#fff"/>')
    # clutter: kicked-off shoes
    a.p("M-250,1010 C-250,960 -160,950 -140,990 L-70,1010 C-50,1030 -60,1050 -80,1050 L-250,1050Z", "#8f87c0", 7)
    a.p("M-330,1080 C-340,1030 -250,1020 -220,1060 L-150,1084 C-136,1104 -150,1120 -170,1120 L-330,1120Z", "#8f87c0", 7)
    # dresser on the left with a cracked mirror
    shadow(a, -470, 800, 270, 36, .8)
    a.box(-650, -140, -310, 380, "#5c3d74", 9)
    a.box(-622, -112, -338, 352, a.grad("#6f78cc", "#23225e"), 6)
    a.line("M-610,140 L-450,-100 M-580,240 L-380,-60", 18, "#fff", .1)
    for k in range(9):
        a.crack(-450, 60, k * .72, 4, 3, "#dfe4ff", .8)
    a.box(-710, 380, -230, 416, "#6a4678", 8)
    a.box(-694, 416, -246, 800, "#4a2f60", 9)
    for y in (434, 556, 678):
        o = 34 if y == 556 else 0
        a.box(-672 - o / 2, y + o / 3, -268 + o / 2, y + 100 + o / 2, "#3a2350", 6)
        for x in (-580, -360):
            a.add(f'<circle cx="{x}" cy="{y + 52 + o / 2}" r="11" fill="#c4a0a8" stroke="{INK}" stroke-width="5"/>')
    a.p("M-560,572 C-540,540 -460,560 -430,576 L-440,640 L-470,610 L-500,650 L-530,606Z", "#cfc9ec", 6)
    # light: moonlight across the floor with the window's bars, red clock
    for d in ("M880,760 L1010,760 L800,1240 L600,1240Z", "M1030,760 L1160,760 L1050,1240 L850,1240Z"):
        a.tone(d, "#a9b8ff", .26, 'filter="url(#b4)"')
    a.tone("M900,-170 L1190,-170 L1050,1240 L560,1240Z", "#8ea0ff", .12, 'filter="url(#b20)"')
    a.glow(1045, 515, 240, 200, "#ff2d50", .6)
    a.glow(1050, 60, 700, 560, "#7f8cff", .45)
    a.save(folder)
    glow_sprite(os.path.join(folder, "moonbeam.png"), 1200, 1100, (170, 190, 255), shape="beam", alpha=45)
    glow_sprite(os.path.join(folder, "doorglow.png"), 800, 900, (110, 90, 220), alpha=80)


# ------------------------------------------------------------------ hallway
def hallway(folder):
    a = Art(3)
    vx, vy = 640, 330                                       # vanishing point
    Lx, Rx, Ty, By = -1050, 2330, -900, 1420                # the corridor's mouth, off screen
    f = lambda d: 1 / (1 + 5.2 * d)                         # d: 0 near .. 1 the far end
    X = lambda x, d: vx + (x - vx) * f(d)
    Y = lambda y, d: vy + (y - vy) * f(d)
    lw = lambda d, h: (X(Lx, d), Y(Ty + (By - Ty) * h, d))
    rw = lambda d, h: (X(Rx, d), Y(Ty + (By - Ty) * h, d))
    fl = lambda d, u: (X(Lx + (Rx - Lx) * u, d), Y(By, d))
    ce = lambda d, u: (X(Lx + (Rx - Lx) * u, d), Y(Ty, d))
    q = lambda fn, d0, d1, h0, h1: [fn(d0, h0), fn(d1, h0), fn(d1, h1), fn(d0, h1)]
    far = 1.0
    a.poly([ce(0, 0), ce(0, 1), ce(far, 1), ce(far, 0)], a.grad("#120a26", "#2c1e4c"), 0)
    a.poly([lw(0, 0), lw(far, 0), lw(far, 1), lw(0, 1)], a.grad("#5a3e76", "#241640", False), 0)
    a.poly([rw(0, 0), rw(far, 0), rw(far, 1), rw(0, 1)], a.grad("#241640", "#523870", False), 0)
    a.poly([fl(0, 0), fl(0, 1), fl(far, 1), fl(far, 0)], a.grad("#1c1030", "#4c3460"), 0)
    ds = [k / 26 for k in range(27)]
    for i, (d0, d1) in enumerate(zip(ds, ds[1:])):          # wallpaper stripes, floorboards, ceiling beams
        for fn in (lw, rw):
            if i % 2:
                a.poly(q(fn, d0, d1, 0, .64), "#170d30", 0, 'opacity=".33"')
            for h in (.2, .34, .48):
                m = (d0 + d1) / 2
                p, t = fn(m, h), fn(m, h + .055)
                s = abs(fn(d1, h)[0] - fn(d0, h)[0]) * .24
                a.tone(f"M{p[0]:.1f},{p[1]:.1f} L{p[0] + s:.1f},{(p[1] + t[1]) / 2:.1f} L{t[0]:.1f},{t[1]:.1f} L{p[0] - s:.1f},{(p[1] + t[1]) / 2:.1f}Z", "#a486c8", .3)
        if i % 5 == 2:
            a.poly(q(lambda d, u: ce(d, u), d0, d1, 0, 1), "#3a2752", 5)
    for u in [k / 34 for k in range(35)]:
        p, t = fl(0, u), fl(far, u)
        a.line(f"M{p[0]:.0f},{p[1]:.0f} L{t[0]:.0f},{t[1]:.0f}", 3.5)
        for _ in range(3):
            d = a.r.random() ** 1.6
            p, t = fl(d, u), fl(d, u + 1 / 34)
            a.line(f"M{p[0]:.0f},{p[1]:.0f} L{t[0]:.0f},{t[1]:.0f}", 5 * f(d) + 1)
    # wainscot, rails, skirting
    for fn in (lw, rw):
        a.poly(q(fn, 0, far, .66, 1), "#331f48", 6, 'fill-opacity=".85"')
        for i in range(13):
            a.poly(q(fn, i / 13 + .012, i / 13 + .062, .71, .92), "#24143a", 4)
        a.poly(q(fn, 0, far, .635, .66), "#7a5488", 6)
        a.poly(q(fn, 0, far, .955, 1), "#4c3060", 6)
        a.poly(q(fn, 0, far, 0, .03), "#4c3060", 6)
    a.stains(-700, -300, 300, 700, 12, "#090418", .4)
    a.stains(1000, -300, 2000, 700, 12, "#090418", .4)
    # the long runner, ragged
    e0 = [fl(d, .33 + a.r.uniform(-.006, .006)) for d in ds]
    e1 = [fl(d, .67 + a.r.uniform(-.006, .006)) for d in reversed(ds)]
    a.poly(e0 + e1, a.grad("#3a1230", "#7c2a50"), 7)
    for u, w in ((.36, 9), (.64, 9), (.375, 3), (.625, 3)):
        p, t = fl(0, u), fl(far, u)
        a.poly([(p[0] - w, p[1]), (p[0] + w, p[1]), (t[0] + 1, t[1]), (t[0] - 1, t[1])], "#d0a0ba", 0, 'opacity=".7"')
    for i in range(12):
        d = i / 12 + .02
        m = [fl(d, .5), fl(d + .025, .57), fl(d + .055, .5), fl(d + .025, .43)]
        a.poly(m, "#b8648c", 3, 'opacity=".75"')
    # the far end: a door standing open on nothing, and somebody in it
    x0, y0 = ce(far, 0)
    x1, y1 = fl(far, 1)
    a.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], "#2c1c4a", 7)
    a.box(vx - 92, y1 - 250, vx + 92, y1, "#5c3d74", 7, 1)
    a.box(vx - 72, y1 - 230, vx + 72, y1, "#04020a", 5, 1)
    a.glow(vx, y1 - 90, 230, 240, "#8a5cff", .5)
    figure = (f"M{vx - 27},{y1} C{vx - 34},{y1 - 70} {vx - 32},{y1 - 100} {vx - 14},{y1 - 112} C{vx - 40},{y1 - 128} {vx - 34},{y1 - 172} {vx - 2},{y1 - 172} C{vx + 34},{y1 - 172} {vx + 38},{y1 - 128} {vx + 14},{y1 - 112} C{vx + 32},{y1 - 100} {vx + 32},{y1 - 70} {vx + 27},{y1}Z")
    eyes = (f'<circle cx="{vx - 10}" cy="{y1 - 143}" r="3.4" fill="#fff"/><circle cx="{vx + 11}" cy="{y1 - 143}" r="3.4" fill="#fff"/>')

    def door(fn, d0, d1, ajar=False):
        a.poly(q(fn, d0 - .012, d1 + .014, .3, 1), "#6d4a80", 8)
        a.poly(q(fn, d0, d1, .325, 1), "#04020a" if ajar else a.grad("#4e3266", "#301c46"), 7)
        k0 = d0 + (d1 - d0) * (.45 if ajar else 0)
        if ajar:
            a.poly(q(fn, k0, d1, .325, 1), "#4e3266", 7)
        for h0, h1 in ((.37, .57), (.63, .93)):
            w = d1 - k0
            a.poly(q(fn, k0 + w * .16, k0 + w * .84, h0, h1), "#38224e", 5)
        p = fn(k0 + (d1 - k0) * .09, .62)
        a.add(f'<circle cx="{p[0]:.0f}" cy="{p[1]:.0f}" r="{34 * f(d0):.0f}" fill="#c9a4a8" stroke="{INK}" stroke-width="5"/>')
    door(rw, .1, .17)
    door(rw, .3, .42, True)
    door(rw, .62, .8)
    door(lw, .5, .64)
    door(lw, .78, .94, True)
    # boards nailed across the near right door
    for h, k in ((.47, .05), (.62, -.05), (.76, .03)):
        a.poly([rw(.085, h), rw(.186, h + k), rw(.186, h + k + .05), rw(.085, h + .05)], "#8a6470", 7)
        for d in (.095, .176):
            p = rw(d, h + .025 + (k if d > .1 else 0))
            a.add(f'<circle cx="{p[0]:.0f}" cy="{p[1]:.0f}" r="5" fill="{INK}"/>')
    # the mirror on the left wall, shattered: the double came from here
    m0, m1 = .115, .3
    a.poly(q(lw, m0 - .016, m1 + .024, .27, .9), "#a07a88", 10)
    a.poly(q(lw, m0 - .006, m1 + .01, .295, .875), "#6d4a62", 5)
    a.poly(q(lw, m0, m1, .31, .86), a.grad("#8c96f0", "#241d5c"), 6)
    p, t = lw(.14, .84), lw(.21, .33)
    a.line(f"M{p[0]:.0f},{p[1]:.0f} L{t[0]:.0f},{t[1]:.0f}", 30, "#fff", .12)
    c = lw(.185, .56)
    a.poly([(c[0] + math.cos(k * .63) * a.r.uniform(26, 74), c[1] + math.sin(k * .63) * a.r.uniform(34, 96)) for k in range(10)], "#04020a", 5)
    for k in range(13):
        a.crack(c[0] + math.cos(k * .48) * 40, c[1] + math.sin(k * .48) * 52, k * .48, 5, 4, "#eef0ff", .85)
    for _ in range(22):                                     # shards on the floor below it
        x, y, s = a.r.uniform(-120, 420), a.r.uniform(880, 1120), a.r.uniform(10, 32)
        a.poly([(x, y), (x + s, y - s * .5), (x + s * 1.4, y + s * .3)], a.r.choice(["#aab4ff", "#6f78cc", "#eef0ff"]), 3)
    # crooked frames between the doors
    for fn, d0, d1, h0, h1 in ((lw, .36, .44, .36, .53), (lw, .68, .74, .38, .52), (rw, .2, .26, .34, .54), (rw, .47, .56, .36, .52)):
        a.poly([fn(d0, h0 + .012), fn(d1, h0 - .012), fn(d1, h1 - .012), fn(d0, h1 + .012)], "#a07a88", 6)
        w, h = (d1 - d0) * .14, (h1 - h0) * .13
        a.poly(q(fn, d0 + w, d1 - w, h0 + h, h1 - h), "#4b4488", 4)
        p = fn((d0 + d1) / 2, (h0 + h1) / 2)
        r = abs(fn(d1, h0)[0] - fn(d0, h0)[0]) * .2
        a.add(f'<ellipse cx="{p[0]:.0f}" cy="{p[1]:.0f}" rx="{r:.0f}" ry="{r * 1.8:.0f}" fill="#cfc9ec" stroke="{INK}" stroke-width="3"/>')
        a.tone(f"M{p[0] - r * .5:.0f},{p[1] - r * .4:.0f} h{r * .35:.0f} v{r * .8:.0f} h-{r * .35:.0f}Z M{p[0] + r * .2:.0f},{p[1] - r * .4:.0f} h{r * .35:.0f} v{r * .8:.0f} h-{r * .35:.0f}Z", INK)
    # hanging lamps down the corridor, only the first still lit
    for i, d in enumerate((.86, .58, .34)):
        s, (x, y) = f(d), ce(d, .5)
        a.line(f"M{x:.0f},{y:.0f} V{y + 260 * s:.0f}", 9 * s + 1)
        y += 260 * s
        a.p(f"M{x - 40 * s},{y} L{x + 40 * s},{y} L{x + 130 * s},{y + 110 * s} L{x - 130 * s},{y + 110 * s}Z", "#4c3060", 5)
        a.add(f'<ellipse cx="{x}" cy="{y + 112 * s}" rx="{70 * s}" ry="{30 * s}" fill="{"#ffe6b8" if i == 2 else "#1c1030"}" stroke="{INK}" stroke-width="4"/>')
        if i == 2:
            a.tone(f"M{x - 100 * s:.0f},{y + 120 * s:.0f} L{x + 100 * s:.0f},{y + 120 * s:.0f} L{x + 520},{1230} L{x - 520},{1230}Z", "#ffd9a0", .15, 'filter="url(#b20)"')
            a.glow(x, y + 130 * s, 420, 380, "#ffcf90", .75)
            a.glow(x, 960, 900, 260, "#ffb890", .35)
    a.tone(figure, "#04020a", .93)
    a.add(eyes)
    a.crack(1500, -340, 2.2, 9, 5)
    a.save(folder, vign=(1390, 860), haze="#3a1c50")
    glow_sprite(os.path.join(folder, "lamplight.png"), 1600, 1400, (255, 214, 160), shape="cone", alpha=55)


HALL_LAMP = (640, 10)          # where the hallway's one working lamp hangs
ROOMS = {"living-room": living_room, "bedroom": bedroom, "hallway": hallway}


def _build(job):
    name, folder = job
    os.makedirs(folder, exist_ok=True)
    ROOMS[name](folder)


def build(images_root):
    from multiprocessing import Pool
    with Pool(3) as pool:
        pool.map(_build, [(n, os.path.join(images_root, "stages", n)) for n in ROOMS])
    return {"hallway": HALL_LAMP}
