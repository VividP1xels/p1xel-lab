"""The puppet sprites: cuts the artist's frames out of the two sheets, which came
without their XML, and rebuilds the animations. No frame is redrawn or altered beyond
resizing and cleaning the cut-out edge."""
import os

import numpy as np
from PIL import Image
from scipy import ndimage

ART = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "aethos-private", "art")
PAD = 6
# Sprite numbers count the cut-outs in each sheet from the top. The first number of each
# list is the pose the move starts from; the rest are put in order by likeness.
JERALD = dict(sheet=22, icon=21, scale=3.1, poses={
    "idle": [34, 35, 36, 30, 29, 20, 19, 24], "left": [31, 5, 8, 13, 27, 28, 32, 33], "down": [0, 7, 14, 21, 22],
    "up": [18, 1, 2, 4, 9, 10, 11, 16], "right": [15, 3, 6, 12, 17, 23, 25, 26]})
MARVIN = dict(sheet=29, icon=27, scale=2.4, poses={
    "idle": [32, 33, 34, 35, 36, 37], "left": [18, 1, 8, 17, 23, 24, 27, 28], "down": [31, 9, 16, 25, 38, 39, 40, 41],
    "up": [6, 2, 4, 5, 10, 11, 13, 14], "right": [26, 3, 12, 19, 20, 21, 22, 29],
    "missleft": [15], "missdown": [0], "missup": [7], "missright": [30]})


def cut(n):
    a = np.array(Image.open(f"{ART}/{n}.webp").convert("RGBA")).astype(np.float32)
    lab, _ = ndimage.label(a[..., 3] > 60, np.ones((3, 3)))
    size, out = np.bincount(lab.ravel()), []
    solid = a[..., 3] > 235
    near = ndimage.distance_transform_edt(~solid, return_distances=False, return_indices=True)
    rgb = a[..., :3][near[0], near[1]]                    # edge pixels take the colour just inside, so no white rim
    alpha = np.clip((a[..., 3] - 90) / 150, 0, 1)
    for i, (y, x) in enumerate(ndimage.find_objects(lab), 1):
        if size[i] >= 800:
            out.append(np.dstack([rgb[y, x], 255 * alpha[y, x] * (lab[y, x] == i)]))
    return out


def feet(f):
    xs = np.where(f[int(len(f) * .9):, :, 3].max(0) > 100)[0]
    return (xs[0] + xs[-1]) / 2


def canvas(f, x, w=420, h=230):
    """f standing on the bottom edge, its left side at x."""
    c = np.zeros((h, w, 4), np.float32)
    c[h - f.shape[0]:, x:x + f.shape[1]] = f
    return c


def gap(a, b, top=0):
    return np.abs(a[top:, :, 3] - b[top:, :, 3]).mean() + np.abs(a[top:, :, :3] * a[top:, :, 3:] / 255 - b[top:, :, :3] * b[top:, :, 3:] / 255).mean()


def order(fr):
    """Shortest walk from the first frame through the others."""
    fr, out = list(fr), []
    out.append(fr.pop(0))
    while fr:
        out.append(fr.pop(int(np.argmin([gap(out[-1], f) for f in fr]))))
    return out


def anim(fs):
    ref = canvas(fs[-1], round(210 - feet(fs[-1])))
    placed = []
    for f in fs:                                          # planted feet stay planted
        base = round(210 - feet(f))
        c = [canvas(f, x) for x in range(max(0, base - 45), min(420 - f.shape[1], base + 45) + 1)]
        placed.append(c[int(np.argmin([gap(k, ref, 175) for k in c]))])
    return order(placed)


def grow(c, k):
    pm = c.copy()
    pm[..., :3] *= pm[..., 3:] / 255
    size = (round(c.shape[1] * k), round(c.shape[0] * k))
    b = np.dstack([np.asarray(Image.fromarray(pm[..., i]).resize(size, Image.BICUBIC)) for i in range(4)])
    b[..., :3] = b[..., :3] * 255 / np.maximum(b[..., 3:], 1)
    return Image.fromarray(b.clip(0, 255).astype(np.uint8), "RGBA")


def build(who, png, xml, icon):
    """Writes the sheet and icon. Returns frame width and height and the spot between the feet."""
    sprites = cut(who["sheet"])
    fr = [(f"{k}{i:04d}", grow(c, who["scale"])) for k, ids in who["poses"].items() for i, c in enumerate(anim([sprites[j] for j in ids]))]
    boxes = [im.getbbox() for _, im in fr]
    x0, y0, x1, y1 = (f(b[i] for b in boxes) for i, f in enumerate((min, min, max, max)))
    W, H = x1 - x0 + 2 * PAD, y1 - y0 + 2 * PAD
    x = y = rh = 0
    pos = []
    for (n, im), b in sorted(zip(fr, boxes), key=lambda t: t[1][1] - t[1][3]):
        w, h = b[2] - b[0], b[3] - b[1]
        if x + w > 4096:
            x, y, rh = 0, y + rh + 2, 0
        pos.append((n, im.crop(b), b, x, y))
        x, rh = x + w + 2, max(rh, h)
    S = Image.new("RGBA", (4096, y + rh))
    X = ['<?xml version="1.0" encoding="utf-8"?>', f'<TextureAtlas imagePath="{os.path.basename(png)}">']
    for n, im, b, x, y in sorted(pos, key=lambda t: t[0]):
        S.paste(im, (x, y))
        X.append(f'\t<SubTexture name="{n}" x="{x}" y="{y}" width="{im.width}" height="{im.height}" frameX="{x0 - PAD - b[0]}" frameY="{y0 - PAD - b[1]}" frameWidth="{W}" frameHeight="{H}"/>')
    S.save(png, optimize=True)
    with open(xml, "w") as f:
        f.write("\n".join(X + ["</TextureAtlas>"]))
    src = Image.open(f"{ART}/{who['icon']}.webp").convert("RGBA")
    ic = Image.new("RGBA", (300, 150))
    for i in (0, 1):
        h = src.crop((i * src.width // 2, 0, (i + 1) * src.width // 2, src.height))
        h = h.crop(h.getbbox()).resize((round(h.crop(h.getbbox()).width * 144 / src.height), round(h.crop(h.getbbox()).height * 144 / src.height)), Image.LANCZOS)
        ic.alpha_composite(h.crop((0, 0, min(150, h.width), min(150, h.height))), (i * 150 + max(0, (150 - h.width) // 2), max(0, (150 - h.height) // 2)))
    ic.save(icon)
    return W, H, round(210 * who["scale"]) - x0 + PAD, y1 - y0 + PAD
