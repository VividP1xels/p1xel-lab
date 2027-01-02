#!/usr/bin/env python3
"""Mixes two backgrounds: the piano, horns and crystal of the first stand in front of the houses and sky of the second.

mix_backgrounds.py PIANO.png HOUSES.png STATIC.png OUT.png LAYERDIR   (the sky is made from the plain static picture STATIC; LAYERDIR gets sky, land and front as separate pictures)
     PIANO and HOUSES are the pictures enlarged to twice their size (enlarge.py); the outlines below are traced on the 2000x1191 piano picture
"""
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw

A = np.array(Image.open(sys.argv[1]).convert("RGB")).astype(np.float32) / 255
B = np.array(Image.open(sys.argv[2]).convert("RGB")).astype(np.float32) / 255
K = 2                                                             # how much bigger the pictures are than the traced ones
H, W = A.shape[0] // K, A.shape[1] // K
LAYER_W, SKY = 3200, (2360, 1405)                                 # sizes of the separate pictures
SCALE, OX, OY = 1.06, 389, 72                                     # how big the houses are and where they stand
Y, X = (np.mgrid[0:H * K, 0:W * K].astype(np.float32) + .5) / K - .5


def area(*polys, holes=()):
    m = Image.new("L", (W * 4, H * 4))
    d = ImageDraw.Draw(m)
    for ps, f in ((polys, 255), (holes, 0)):
        for p in ps:
            d.polygon([(x * 4 + 2, y * 4 + 2) for x, y in p], fill=f)
    return np.asarray(m.resize((W * K, H * K), Image.BOX)).astype(np.float32) / 255


HORN_L = [(564, 131), (557, 147), (530, 197), (512, 235), (502, 280), (492, 325), (484, 370), (481, 402), (495, 395), (520, 374), (537, 357), (525, 385), (515, 410), (507, 438), (490, 444), (482, 452), (484, 490),
          (495, 532), (512, 536), (517, 570), (521, 600), (530, 593), (542, 608), (562, 625), (566, 637), (600, 664), (625, 660), (655, 681), (672, 686)]
PIANO = [(700, 680), (755, 672), (805, 664), (850, 658), (902, 656), (1000, 653), (1060, 654), (1115, 656), (1185, 664)]
SMALL = [(1195, 661), (1184, 600), (1187, 575), (1195, 559), (1205, 580), (1211, 595), (1222, 589), (1245, 550), (1276, 514), (1275, 605), (1269, 640), (1262, 668)]
HORN_R = [(1280, 654), (1310, 611), (1332, 579), (1325, 567), (1326, 552), (1350, 530), (1345, 520), (1365, 501), (1380, 465), (1392, 420), (1399, 390), (1397, 345), (1390, 305), (1384, 269), (1395, 282), (1417, 312)]
front = area(HORN_L + PIANO + SMALL + HORN_R + [(1424, 322), (1437, 298), (1430, 272), (1452, 262), (1475, 240), (1476, 0), (W, 0), (W, H), (0, H), (0, 0), (418, 0), (424, 205), (470, 211), (486, 199), (522, 161)])
solid = area(HORN_L + [(300, 686), (330, 480), (352, 400), (395, 300), (441, 243), (466, 221), (488, 204), (524, 163)])
CRYSTAL = [(959.5, 247), (1042, 374), (1070, 497), (1035, 558), (1042, 579), (1036, 590), (980, 645), (975, 662), (914, 662), (942, 597), (944, 556), (934, 551), (935, 532), (927, 528), (916, 482), (907, 472), (910, 470), (902, 390)]
crystal = area(CRYSTAL, holes=([(951, 562), (962, 558), (1000, 579), (954, 622), (945, 595)], [(940, 607), (948, 630), (951, 655), (926, 655)]))

# the white sky behind the outer ruins becomes see-through; the ruins' soft edges stay soft
white = A.min(-1)
see = np.clip((1 - white) * 1.35, 0, 1)
zone = np.where((X < 478) & (Y < 300) | (X > 1428) & (Y < 292), 1., 0.)
zone = np.maximum(zone, ((X > 1540) & (Y < 320)) * 1.)
alpha = front * np.where(zone > 0, np.maximum(see, solid), 1)
alpha = np.maximum(alpha, crystal)[..., None]
clean = np.where((zone > 0)[..., None], np.clip((A - (1 - see[..., None])) / np.maximum(see[..., None], .05), 0, 1), A)
clean[..., 1] = np.where(zone > 0, np.minimum(clean[..., 1], clean[..., 0] * .45), clean[..., 1])
clean[..., 2] = np.where(zone > 0, np.minimum(clean[..., 2], clean[..., 0] * .9), clean[..., 2])
clean = np.where(solid[..., None] > .5, A, clean)

gap = area([(950, 1052), (1042, 1052), (1032, H), (966, H)]) * np.clip((white - .30) / .5, 0, 1)   # the white void between the arms is sky too
alpha = alpha * (1 - gap[..., None])

# the second picture, in place
M = np.float32([[SCALE, 0, OX * K], [0, SCALE, OY * K]])
back = cv2.warpAffine(B, M, (W * K, H * K), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT_101)
LINE = [(0, 288), (65, 288), (130, 270), (158, 283), (235, 279), (270, 277), (276, 300), (290, 283), (392, 283), (412, 322), (437, 325), (495, 385), (560, 395), (600, 402), (650, 385), (636, 350), (712, 328), (735, 333), (790, 312), (875, 304),
        (993, 330), (975, 352), (999, 360)]
land = area([(x * SCALE + OX, y * SCALE + OY) for x, y in LINE] + [(W, 440), (W, H), (0, H), (0, 377)])[..., None]

land = land * (Y < 1000)[..., None]

# one light for both: the pink glow of the first picture sits on the horizon behind the houses and tints them
u = (X - 985) / W


def make_sky(w, h):
    """The plain static picture dot for dot (never stretched, so it stays sharp), in overlapping tiles."""
    st = cv2.cvtColor(cv2.imread(sys.argv[3]), cv2.COLOR_BGR2GRAY).astype(np.float32)[6:-6, 6:-6] / 255
    st = np.clip((st - st.mean()) * 1.10 + st.mean(), 0, 1)
    th, tw = st.shape
    full, pick = np.zeros((h, w), np.float32), np.random.default_rng(7)
    for j, y0 in enumerate(range(0, h, th - 40)):
        for i, x0 in enumerate(range(0, w, tw - 40)):
            t = (st[:, ::-1] if (i + j) % 2 else st)[:h - y0, :w - x0]
            m = np.minimum(np.clip((np.arange(t.shape[1]) + 1) / 40, 0, 1)[None] if x0 else 1, np.clip((np.arange(t.shape[0]) + 1) / 40, 0, 1)[:, None] if y0 else 1)
            full[y0:y0 + t.shape[0], x0:x0 + t.shape[1]] = np.where(pick.random(t.shape) < m, t, full[y0:y0 + t.shape[0], x0:x0 + t.shape[1]])
    y, x = np.mgrid[0:h, 0:w].astype(np.float32) * W / w
    glow = (np.exp(-np.abs(y - 470) / H / .17) * np.exp(-((x - 985) / W / .30) ** 2))[..., None]
    c = np.clip(full[..., None] * 1.25 - .03, 0, 1) * np.array([1.0, .48, .78]) * (.62 + .50 * np.clip(y / 420, 0, 1))[..., None]
    return 1 - (1 - np.clip(c, 0, 1)) * (1 - glow * np.array([.95, .34, .74]))


r, g, b = back[..., 0], back[..., 1], back[..., 2]
ground = np.stack([r * 1.24, g * .74, b * .80 + r * .20], -1)
ground = np.clip(ground, 0, 1) ** 1.22 * 1.06
near = np.clip((Y - 560) / 110, 0, 1)[..., None] * np.exp(-(u / .16) ** 2)[..., None]
ground = ground * (1 + .55 * near * np.array([1, .2, 1.1]))       # the piano's own glow on the dirt right behind it
small = (LAYER_W, round(LAYER_W * SKY[1] / SKY[0]))
save = lambda a, f: Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype("uint8")).save(f)
sky = make_sky(*SKY)
save(sky, sys.argv[5] + "/sky.png")
out = cv2.resize(sky, small, interpolation=cv2.INTER_NEAREST)
for name, c, m in (("land", ground, land), ("front", clean, alpha)):
    q = cv2.resize(np.dstack([np.clip(c, 0, 1) * m, m]).astype(np.float32), small, interpolation=cv2.INTER_AREA)      # colours weighed by how solid they are: no dark rims
    for size, much in ((1.2, .45), (5, .25)):                     # crisper lines, then a little more depth in the brushwork
        q[..., :3] = np.clip(q[..., :3] + much * (q[..., :3] - cv2.GaussianBlur(q[..., :3], (0, 0), size)) * (q[..., 3:] > .98), 0, 1)
    out = out * (1 - q[..., 3:]) + q[..., :3]
    save(np.dstack([q[..., :3] / np.maximum(q[..., 3:], 1e-4) * (q[..., 3:] > .004), q[..., 3]]), f"{sys.argv[5]}/{name}.png")
save(out, sys.argv[4])
