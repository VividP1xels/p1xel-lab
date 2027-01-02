#!/usr/bin/env python3
"""Turns the two renders from veils.py into the finished painting: sky, ink lines, colours, grime and glow.

veils_paint.py DIR OUT.png
"""
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter as blur, map_coordinates, maximum_filter, zoom


def load16(path):
    import cv2
    a = cv2.imread(path, cv2.IMREAD_UNCHANGED).astype(np.float32) / 65535
    return a[..., [2, 1, 0, 3]] if a.shape[2] == 4 else a[..., ::-1]


d, out = sys.argv[1], sys.argv[2]
c = load16(d + "/color.png")
H, W = c.shape[:2]
k = W / 2000                                                      # sizes below are for a 2000 px wide picture
rng = np.random.default_rng(4)
y, x = np.mgrid[0:H, 0:W].astype(np.float32)
u, v = x / W - .5, y / H


def cloud(size, octaves=5):
    """Smooth random blotches, 0..1."""
    s = 0
    for o in range(octaves):
        n = max(2, int(W / size / k * 2 ** o))
        g = rng.random((max(2, int(n * H / W)) + 1, n + 1)).astype(np.float32)
        s = s + zoom(g, (H / g.shape[0], W / g.shape[1]), order=1)[:H, :W] / 2 ** o
    return (s - s.min()) / (s.max() - s.min())


# sky: white with pink light lying on the horizon
HZ = .447
g = np.exp(-np.abs(v - HZ) / .085)[..., None]
sky = np.array([1, .955, .975]) * (1 - g) + np.array([1, .50, .78]) * g
sky = sky - (np.array([.02, .16, .09]) * (cloud(700)[..., None] * np.clip(1.25 - v / HZ, 0, 1)[..., None]) * .8)
streak = np.exp(-((v - HZ + .015) / .006) ** 2) * np.exp(-np.abs(u) / .11)
bars = np.exp(-np.abs(v - HZ) / .05) * (.5 + .5 * np.sin(x / (5.2 * k) + 3 * np.sin(x / (37 * k)))) * np.exp(-(u / .16) ** 2) * .22
sky = sky - bars[..., None] * np.array([.05, .9, .45])
deep = np.clip((v - .62) / .12, 0, 1)[..., None]                  # nothing but dark under the stage
sky = sky * (1 - deep) + np.array([.10, .004, .05]) * (1.3 - v[..., None]) * deep
a = np.clip(c[..., 3:], 0, 1)
rgb = np.clip(c[..., :3] / np.maximum(a, 1e-3), 0, 1)

# colours: dark things fall to near black plum, mid tones to red, lit edges to hot pink and white
lum = (rgb @ np.array([.35, .45, .2], np.float32))
ramp_x = np.array([0, .03, .10, .22, .40, .62, .85, 1])
ramp = np.array([[6, 0, 10], [34, 2, 24], [104, 6, 38], [186, 14, 52], [244, 22, 128], [255, 84, 206], [255, 180, 240], [255, 246, 252]]) / 255
mapped = np.stack([np.interp(lum ** 1.15 * 1.0, ramp_x, ramp[:, i]) for i in range(3)], -1)
img = rgb ** 1.12 * .78 + mapped * .34

# the light is in the middle: the sides sink into the dark
shade = lambda q: np.stack([q, q ** 1.9, q ** 1.35], -1)          # shadows turn red and plum, never grey
img = img * shade(1 - .80 * np.clip((np.abs(u) - .17) / .33, 0, 1) ** .9 * np.clip(1.12 - .35 * v, 0, 1))

# grime: speckles, blotches and brush scratches, strongest on the dark stones
speck = blur(rng.random((H, W)).astype(np.float32), .8 * k)
speck = (speck - speck.mean()) / speck.std()
scr = blur(rng.random((H, W)).astype(np.float32), (.7 * k, 11 * k))
scr = (scr - scr.mean()) / scr.std()
img = np.clip(img, 0, 1) ** 1.16 * 1.08
gr = np.clip(1.15 - lum * 1.6, .2, 1)[..., None]
img = img * (1 + gr * (.13 * speck[..., None] + .05 * scr[..., None])) * (.72 + .56 * cloud(260)[..., None])

# the torn grin: white hot in the middle, hot pink at the edges
m = ((np.abs(rgb - np.array([1, .556, 1], np.float32)).max(-1) < .06) & (v > .70)).astype(np.float32)
core = np.clip((blur(m, 9 * k) - .45) * 2.4, 0, 1)[..., None]
m = blur(m, .8 * k)[..., None]
img = img * (1 - m) + m * (np.array([1, .09, .42]) * (1 - core) + np.array([1, .80, .94]) * core)

# ink lines
L = load16(d + "/lines.png")
L = L[..., :3] * L[..., 3:]
e = np.zeros(L.shape[:2], np.float32)
for ax in (0, 1):
    q = np.abs(np.diff(L, axis=ax, append=np.take(L, [-1], ax)))
    e = np.maximum(e, np.maximum((q[..., 0] > .0015) * 1., np.clip((q[..., 1:].max(-1) - .10) * 5, 0, .85)))
S = L.shape[1] / 2000
e = maximum_filter(e, footprint=np.hypot(*np.mgrid[-4:5, -4:5]) <= 1.25 * S)
e = np.asarray(Image.fromarray((e * 255).astype("uint8")).resize((W, H), Image.BOX)).astype(np.float32) / 255
e *= np.clip(.55 + .8 * cloud(120, 3), 0, 1)                      # the pen presses harder in some places
img = img * (1 - .90 * e[..., None] * np.clip(1.25 - lum * .9, .25, 1)[..., None]) + e[..., None] * np.array([.035, 0, .03])

pic = sky * (1 - a) + img * a
pic = pic + (blur(m, (16 * k, 16 * k, 0)) * .55 + blur(m, (55 * k, 55 * k, 0)) * .8) * np.array([1, .05, .34]) * (1 - m)
# light spilling round the edges against the sky, then bloom
spill = blur((1 - a[..., 0]).astype(np.float32), 26 * k) * a[..., 0]
pic = pic + spill[..., None] * np.array([.55, .03, .34]) * .6
hot = np.clip(pic - .86, 0, 1) * (.35 + .65 * a)
pic = pic + sum(blur(hot, (s * k, s * k, 0)) * g for s, g in ((7, .45), (28, .35), (90, .30)))
pic = pic + streak[..., None] * np.array([.9, .35, .8]) * .8 * (.35 + .65 * (1 - a))

# floating dust, blurred dark edges, vignette only where it's dark already
for _ in range(190):
    px, py, r = rng.random() * W, rng.random() ** .7 * H, rng.uniform(.8, 3.4) * k
    x0, x1, y0, y1 = int(max(0, px - 12 * k)), int(min(W, px + 12 * k)), int(max(0, py - 12 * k)), int(min(H, py + 12 * k))
    pic[y0:y1, x0:x1] += (np.exp(-((x[y0:y1, x0:x1] - px) ** 2 + (y[y0:y1, x0:x1] - py) ** 2) / (2 * r * r)) * rng.uniform(.15, .6))[..., None] * np.array([1, .35, .75])
side = np.clip((np.abs(u) - .36) / .14, 0, 1)[..., None] ** 1.5
soft = blur(pic, (1.5 * k, 9 * k, 0))
pic = pic * (1 - side) + soft * side
dark = 1 - .62 * np.clip((np.hypot(u * 1.25, (v - .5) * 1.0) - .36) / .36, 0, 1) ** 1.3 * np.clip(a[..., 0] + v - .1, 0, 1)
pic = pic * shade(dark)
split = 1.1 * k                                                   # a hair of colour split at the sides
pic[..., 0] = map_coordinates(pic[..., 0], [y, x + u * 2 * split], order=1, mode="nearest")
pic[..., 2] = map_coordinates(pic[..., 2], [y, x - u * 2 * split], order=1, mode="nearest")
Image.fromarray((np.clip(pic, 0, 1) * 255 + rng.random((H, W, 1)) * .8).clip(0, 255).astype("uint8")).save(out)
