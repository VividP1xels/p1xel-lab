"""The house: living room, bedroom, hallway. Drawn at 2x with thick outlines,
then darkened and lit for a VHS night look. Light sprites are separate so
the stage scripts can flicker them."""
import math
import os
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT = (18, 12, 22)
S = 2
W, H = 2800, 1600          # every room image; placed at (-750, -350) in the world
OX, OY = 750, 350          # world (0,0) inside the image
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"


class Room:
    def __init__(self):
        self.img = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 255))
        self.d = ImageDraw.Draw(self.img)

    def w(self, p):  # world -> supersampled image
        return ((p[0] + OX) * S, (p[1] + OY) * S)

    def poly(self, pts, fill, ow=5, world=True):
        pts = [self.w(p) if world else (p[0] * S, p[1] * S) for p in pts]
        self.d.polygon(pts, fill=fill, outline=OUT if ow else None, width=int(ow * S) if ow else 0)

    def rect(self, x0, y0, x1, y1, fill, ow=5):
        self.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], fill, ow)

    def ellipse(self, x0, y0, x1, y1, fill, ow=5):
        a, b = self.w((x0, y0)), self.w((x1, y1))
        self.d.ellipse([a, b], fill=fill, outline=OUT if ow else None, width=int(ow * S) if ow else 0)

    def line(self, pts, fill, wd):
        self.d.line([self.w(p) for p in pts], fill=fill, width=int(wd * S), joint="curve")

    def text(self, xy, s, size, fill):
        f = ImageFont.truetype(FONT, size * S)
        self.d.text(self.w(xy), s, font=f, fill=fill)

    def light(self, cx, cy, r, color, strength):
        lay = Image.new("RGBA", self.img.size, (0, 0, 0, 0))
        a, b = self.w((cx - r, cy - r)), self.w((cx + r, cy + r))
        ImageDraw.Draw(lay).ellipse([a, b], fill=color + (int(255 * strength),))
        lay = lay.filter(ImageFilter.GaussianBlur(r * S * 0.5))
        self.img.alpha_composite(lay)

    def finish(self, path, dark=0.55, tint=(30, 40, 70)):
        img = self.img.resize((W, H), Image.LANCZOS).convert("RGB")
        a = np.asarray(img).astype(np.float32)
        # night grade: darken, push shadows toward the tint, vignette, grain
        a = a * (1 - dark) + np.array(tint) * dark * 0.35
        yy, xx = np.mgrid[0:H, 0:W]
        v = 1 - 0.55 * (((xx - W * 0.55) / (W * 0.62)) ** 2 + ((yy - H * 0.5) / (H * 0.7)) ** 2)
        a *= np.clip(v, 0.25, 1)[..., None]
        Image.fromarray(a.clip(0, 255).astype(np.uint8)).save(path)


def glow_sprite(path, w, h, color, shape="ellipse", alpha=160):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    pad = min(w, h) * 0.22
    if shape == "ellipse":
        d.ellipse([pad, pad, w - pad, h - pad], fill=color + (alpha,))
    elif shape == "cone":
        d.polygon([(w / 2 - w * 0.08, 0), (w / 2 + w * 0.08, 0), (w - pad, h - pad), (pad, h - pad)], fill=color + (alpha,))
    elif shape == "beam":
        d.polygon([(w * 0.1, 0), (w * 0.45, 0), (w * 0.95, h - pad), (w * 0.45, h - pad)], fill=color + (alpha,))
    img = img.filter(ImageFilter.GaussianBlur(min(w, h) * 0.12))
    img.save(path)


# ------------------------------------------------------------------ living room
def living_room(folder):
    r = Room()
    rnd = random.Random(1)
    wall, wall2 = (58, 86, 78), (44, 66, 60)
    r.rect(-760, -360, 2060, 700, wall, 0)
    for x in range(-760, 2060, 90):  # wallpaper stripes with little diamonds
        r.rect(x, -360, x + 40, 560, wall2, 0)
        for y in range(-330, 560, 110):
            r.poly([(x + 20, y), (x + 34, y + 16), (x + 20, y + 32), (x + 6, y + 16)], (70, 102, 92), 0)
    r.rect(-760, 560, 2060, 700, (70, 48, 38), 4)          # wainscot
    for x in range(-760, 2060, 160):
        r.rect(x + 14, 578, x + 146, 684, (82, 58, 44), 3)
    r.rect(-760, 700, 2060, 1260, (78, 52, 36), 4)         # floor
    for k, y in enumerate([700, 730, 770, 820, 885, 965, 1060, 1170]):
        r.line([(-760, y), (2060, y)], (54, 36, 26), 4)
        for x in range(-760 + (k % 2) * 140, 2060, 280):
            r.line([(x, y), (x, y + 30 + k * 12)], (54, 36, 26), 3)
    r.ellipse(-300, 780, 1500, 1060, (96, 40, 46), 5)      # rug
    r.ellipse(-200, 810, 1400, 1030, (120, 58, 58), 0)
    r.ellipse(-60, 850, 1260, 990, (96, 40, 46), 0)
    # bookshelf
    r.rect(-640, 40, -300, 700, (66, 44, 32), 5)
    for y in (140, 280, 420, 560):
        r.rect(-630, y, -310, y + 14, (52, 34, 24), 3)
        x = -620
        while x < -330:
            bw = rnd.randint(18, 34)
            bh = rnd.randint(70, 110)
            r.rect(x, y - bh, x + bw, y, rnd.choice([(120, 50, 50), (60, 80, 110), (150, 130, 80), (70, 100, 70), (110, 90, 120)]), 2.5)
            x += bw + 2
    # picture frames (faces left blank)
    for fx, fy, fw, fh in [(-220, 60, 200, 150), (-180, 260, 130, 170)]:
        r.rect(fx, fy, fx + fw, fy + fh, (140, 110, 60), 5)
        r.rect(fx + 16, fy + 16, fx + fw - 16, fy + fh - 16, (150, 160, 170), 3)
        for k in range(2 if fw > 150 else 1):
            cx = fx + fw / 2 + (k - 0.5) * 50 * (fw > 150)
            r.ellipse(cx - 18, fy + 40, cx + 18, fy + 76, (200, 196, 190), 2.5)
            r.rect(cx - 26, fy + 80, cx + 26, fy + fh - 16, (110, 120, 140), 2.5)
    # wall clock at 11:02
    r.ellipse(470, 60, 610, 200, (220, 210, 190), 6)
    for k in range(12):
        a = k * math.pi / 6
        r.line([(540 + 56 * math.sin(a), 130 - 56 * math.cos(a)), (540 + 64 * math.sin(a), 130 - 64 * math.cos(a))], OUT, 3)
    r.line([(540, 130), (540 + 40 * math.sin(-0.5), 130 - 40 * math.cos(-0.5))], OUT, 6)   # 11
    r.line([(540, 130), (540 + 58 * math.sin(0.21), 130 - 58 * math.cos(0.21))], OUT, 4)   # :02
    # window with night and rain
    r.rect(880, 70, 1300, 470, (84, 60, 44), 6)
    r.rect(905, 95, 1275, 445, (24, 34, 66), 4)
    r.ellipse(1150, 130, 1230, 210, (220, 225, 200), 3)
    for _ in range(60):
        x, y = rnd.uniform(910, 1270), rnd.uniform(100, 420)
        r.line([(x, y), (x - 6, y + 22)], (120, 140, 180), 1.5)
    r.line([(1090, 95), (1090, 445)], (84, 60, 44), 10)
    r.line([(905, 270), (1275, 270)], (84, 60, 44), 10)
    for side in (-1, 1):  # curtains
        x0 = 860 if side < 0 else 1240
        r.poly([(x0, 50), (x0 + 80, 50), (x0 + 60 + side * 20, 520), (x0 - 10 + side * 10, 520)], (110, 48, 56), 5)
    # couch behind Boyfriend
    r.rect(760, 470, 1560, 650, (92, 70, 110), 6)
    r.rect(720, 560, 1600, 760, (80, 60, 96), 6)
    for cx in (900, 1160, 1420):
        r.rect(cx - 120, 500, cx + 120, 640, (104, 82, 124), 4)
    r.rect(700, 520, 780, 760, (92, 70, 110), 6)
    r.rect(1540, 520, 1620, 760, (92, 70, 110), 6)
    # floor lamp (dim)
    r.rect(1760, 260, 1774, 760, (40, 36, 34), 4)
    r.poly([(1700, 150), (1834, 150), (1870, 280), (1664, 280)], (190, 150, 100), 6)
    r.ellipse(1720, 740, 1814, 772, (40, 36, 34), 4)
    # door, far right
    r.rect(1880, 60, 2100, 700, (70, 50, 40), 6)
    r.ellipse(1900, 380, 1924, 404, (190, 160, 90), 3)
    r.light(1767, 260, 420, (255, 190, 120), 0.35)
    r.light(240, 320, 700, (90, 150, 220), 0.30)
    r.finish(os.path.join(folder, "room.png"), dark=0.32, tint=(20, 40, 60))
    glow_sprite(os.path.join(folder, "tvglow.png"), 1400, 1200, (120, 180, 255), alpha=110)
    glow_sprite(os.path.join(folder, "lampglow.png"), 900, 900, (255, 190, 120), alpha=90)


# ------------------------------------------------------------------ bedroom
def bedroom(folder):
    r = Room()
    rnd = random.Random(2)
    r.rect(-760, -360, 2060, 700, (34, 40, 72), 0)
    for x in range(-760, 2060, 120):
        for y in range(-340, 700, 120):
            r.ellipse(x + 50, y + 50, x + 62, y + 62, (42, 50, 86), 0)
    r.rect(-760, 690, 2060, 712, (24, 26, 44), 3)
    r.rect(-760, 712, 2060, 1260, (52, 46, 70), 4)          # carpet
    for _ in range(900):
        x, y = rnd.uniform(-760, 2060), rnd.uniform(712, 1260)
        r.line([(x, y), (x + 3, y + 5)], (60, 54, 80), 2)
    # open doorway behind the shadow, a long dark hall inside
    r.rect(20, -40, 620, 712, (44, 34, 30), 8)
    r.rect(50, -10, 590, 712, (6, 6, 10), 4)
    r.poly([(50, -10), (590, -10), (420, 160), (220, 160)], (10, 10, 16), 0)
    r.rect(250, 170, 390, 420, (26, 28, 40), 3)              # far end of the hall, faintly lit
    r.poly([(590, -10), (700, 60), (700, 700), (590, 712)], (66, 50, 42), 6)   # door swung open
    r.ellipse(668, 380, 684, 396, (170, 150, 90), 3)
    # window and moon
    r.rect(760, 60, 1100, 430, (40, 34, 50), 6)
    r.rect(780, 80, 1080, 410, (18, 26, 54), 4)
    r.ellipse(940, 110, 1030, 200, (230, 232, 210), 3)
    r.line([(930, 80), (930, 410)], (40, 34, 50), 9)
    r.line([(780, 245), (1080, 245)], (40, 34, 50), 9)
    # poster
    r.rect(1240, 60, 1440, 330, (190, 70, 90), 5)
    r.text((1262, 90), "LIVE", 46, (255, 230, 120))
    r.ellipse(1290, 180, 1390, 280, (40, 30, 50), 4)
    # bed
    r.rect(1150, 380, 1200, 830, (90, 60, 44), 6)               # headboard post
    r.rect(1150, 380, 1950, 520, (104, 70, 50), 6)              # headboard
    r.rect(1170, 520, 1960, 760, (220, 220, 230), 6)            # mattress
    r.poly([(1300, 540), (1980, 520), (2000, 820), (1280, 840)], (70, 90, 150), 6)   # blanket
    for k in range(5):
        r.line([(1330 + k * 120, 560), (1300 + k * 130, 820)], (56, 74, 128), 4)
    r.ellipse(1190, 470, 1420, 600, (238, 238, 246), 6)          # pillow
    # nightstand + alarm clock at 1:13
    r.rect(980, 560, 1140, 800, (90, 60, 44), 6)
    r.rect(996, 640, 1124, 700, (80, 52, 38), 3)
    r.rect(1000, 488, 1120, 560, (30, 26, 30), 5)
    r.text((1010, 498), "1:13", 40, (255, 50, 50))
    r.light(1060, 524, 120, (255, 40, 40), 0.35)
    r.light(930, 250, 520, (140, 160, 230), 0.22)
    r.finish(os.path.join(folder, "room.png"), dark=0.4, tint=(20, 26, 60))
    glow_sprite(os.path.join(folder, "moonbeam.png"), 1200, 1100, (170, 190, 255), shape="beam", alpha=60)
    glow_sprite(os.path.join(folder, "doorglow.png"), 800, 900, (90, 100, 150), alpha=70)


# ------------------------------------------------------------------ hallway
def hallway(folder):
    r = Room()
    rnd = random.Random(3)
    vp = (640, 380)
    back = (460, 170, 820, 590)              # far end opening (world)
    TL, TR, BL, BR = (-750, -350), (2050, -350), (-750, 1250), (2050, 1250)
    bl, br, tl, tr = (back[0], back[3]), (back[2], back[3]), (back[0], back[1]), (back[2], back[1])
    f = lambda d: (1 - 1 / (1 + 3 * d)) / 0.75     # perspective depth
    lerp = lambda a, b, t: (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)

    def lw(d, h):  # left wall point
        return lerp(lerp(TL, tl, f(d)), lerp(BL, bl, f(d)), h)

    def rw(d, h):
        return lerp(lerp(TR, tr, f(d)), lerp(BR, br, f(d)), h)

    r.poly([TL, TR, tr, tl], (52, 48, 46), 0)                 # ceiling
    r.poly([TL, tl, bl, BL], (96, 84, 66), 0)                 # left wall
    r.poly([TR, tr, br, BR], (88, 76, 60), 0)                 # right wall
    r.poly([BL, bl, br, BR], (60, 44, 36), 0)                 # floor
    for d in np.linspace(0.05, 0.95, 9):                      # floorboards across
        r.line([lerp(BL, bl, f(d)), lerp(BR, br, f(d))], (46, 34, 28), 3)
    r.poly([lerp(BL, BR, 0.33), lerp(bl, br, 0.33), lerp(bl, br, 0.67), lerp(BL, BR, 0.67)], (90, 30, 36), 4)   # runner
    for d in (0.0, 1.0):
        pass
    for e in [(TL, tl), (TR, tr), (BL, bl), (BR, br)]:
        r.line(list(e), OUT, 5)
    r.rect(*back, (8, 8, 12), 5)                              # the dark end
    r.rect(590, 330, 690, 590, (20, 18, 22), 3)               # a door at the end, ajar
    # wainscot line on both walls
    r.line([lw(0, 0.62), lw(1, 0.62)], (70, 58, 46), 6)
    r.line([rw(0, 0.62), rw(1, 0.62)], (64, 52, 42), 6)
    # doors on the right wall
    for d0, d1 in [(0.12, 0.3), (0.5, 0.62)]:
        r.poly([rw(d0, 0.18), rw(d1, 0.18), rw(d1, 1.0), rw(d0, 1.0)], (74, 52, 40), 5)
        knob = rw(d0 + (d1 - d0) * 0.8, 0.62)
        r.ellipse(knob[0] - 8, knob[1] - 8, knob[0] + 8, knob[1] + 8, (180, 150, 90), 2)
    # frames on the left wall, far
    for d0, d1 in [(0.55, 0.66), (0.72, 0.8)]:
        r.poly([lw(d0, 0.28), lw(d1, 0.28), lw(d1, 0.5), lw(d0, 0.5)], (140, 110, 60), 4)
    # the big mirror on the left wall, close to the camera (behind the double)
    m0, m1, h0, h1 = 0.24, 0.56, 0.1, 0.8
    r.poly([lw(m0 - 0.02, h0 - 0.03), lw(m1 + 0.02, h0 - 0.03), lw(m1 + 0.02, h1 + 0.03), lw(m0 - 0.02, h1 + 0.03)], (120, 96, 52), 7)
    r.poly([lw(m0, h0), lw(m1, h0), lw(m1, h1), lw(m0, h1)], (70, 86, 100), 4)
    c = lw((m0 + m1) / 2, 0.42)
    for _ in range(9):  # crack from the center
        a = rnd.uniform(0, 2 * math.pi)
        pts = [c]
        for k in range(1, 4):
            pts.append((c[0] + math.cos(a + rnd.uniform(-0.3, 0.3)) * k * 60, c[1] + math.sin(a + rnd.uniform(-0.3, 0.3)) * k * 70))
        r.line(pts, (210, 220, 230), 2.5)
    # ceiling lamp
    lamp = lerp(lerp(TL, TR, 0.5), lerp(tl, tr, 0.5), f(0.18))
    r.line([(lamp[0], -350), lamp], OUT, 5)
    r.poly([(lamp[0] - 70, lamp[1]), (lamp[0] + 70, lamp[1]), (lamp[0] + 40, lamp[1] + 40), (lamp[0] - 40, lamp[1] + 40)], (200, 190, 150), 5)
    r.light(lamp[0], lamp[1] + 200, 600, (255, 230, 170), 0.25)
    r.finish(os.path.join(folder, "room.png"), dark=0.38, tint=(30, 24, 30))
    glow_sprite(os.path.join(folder, "lamplight.png"), 1600, 1400, (255, 228, 170), shape="cone", alpha=70)
    return lamp


def build(images_root):
    out = {}
    for name, fn in [("living-room", living_room), ("bedroom", bedroom), ("hallway", hallway)]:
        folder = os.path.join(images_root, "stages", name)
        os.makedirs(folder, exist_ok=True)
        out[name] = fn(folder)
    return out
