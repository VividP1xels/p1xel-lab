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
# front: which way the puppet faces (1 right, -1 left), so which foot is the front one.
JERALD = dict(front=1, sheet=22, icon=21, scale=3.1, poses={
    "idle": [34, 35, 36, 30, 29, 20, 19, 24], "left": [31, 5, 8, 13, 27, 28, 32, 33], "down": [0, 7, 14, 21, 22],
    "up": [18, 1, 2, 4, 9, 10, 11, 16], "right": [15, 3, 6, 12, 17, 23, 25, 26]})
MARVIN = dict(front=-1, sheet=29, icon=27, scale=2.4, poses={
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


def grow(f, k):
    pm = f.copy()
    pm[..., :3] *= pm[..., 3:] / 255
    size = (round(f.shape[1] * k), round(f.shape[0] * k))
    b = np.dstack([np.asarray(Image.fromarray(pm[..., i]).resize(size, Image.BICUBIC)) for i in range(4)])
    b[..., :3] = b[..., :3] * 255 / np.maximum(b[..., 3:], 1)
    return b.clip(0, 255)


def toe(f, front, low_part=.86):
    """Tip of the front shoe and the floor under it."""
    al = f[..., 3] > 128
    low = np.where(al[int(len(f) * low_part):].any(0))[0]
    x = low[-1] if front > 0 else low[0]
    n = round(len(f) * .10)
    cols = al[:, max(0, x - n):x + 1] if front > 0 else al[:, x:x + n]
    return x, np.where(cols.any(1))[0][-1]


def window(f, x, y, l, t, w, h):
    """The w by h piece of f whose corner is (l, t) away from the point (x, y)."""
    out = np.zeros((h, w, 4), np.float32)
    x0, y0 = x + l, y + t
    a, b, c, d = max(0, x0), max(0, y0), min(f.shape[1], x0 + w), min(f.shape[0], y0 + h)
    if c > a and d > b:
        out[b - y0:d - y0, a - x0:c - x0] = f[b:d, a:c]
    out[..., :3] *= out[..., 3:] / 255
    return out


def pin(fs, front):
    """Finds the same spot on the front shoe in every frame, so that foot never slides."""
    pts = [toe(f, front, .86 if front > 0 else .80) for f in fs]        # Marvin lifts his front foot
    rx, ry = pts[-1]
    l = -70 if front > 0 else -12
    ref = window(fs[-1], rx, ry, l, -45, 82, 55)
    out = []
    for f, (x, y) in zip(fs, pts):
        out.append(min(((np.abs(window(f, x + dx, y + dy, l, -45, 82, 55) - ref).mean() + .15 * (abs(dx) + abs(dy)), x + dx, y + dy)
                        for dx in range(-7, 8) for dy in range(-7, 8)))[1:])
    return out


def order(fs, pts):
    """Start pose, then the big swing, then settling: steps get smaller towards the end."""
    v = [window(f, x, y, -640, -680, 1280, 720)[::4, ::4] for f, (x, y) in zip(fs, pts)]
    gap = np.array([[np.abs(a - b).mean() for b in v] for a in v])

    def walk(i, left):
        path = [i]
        while left:
            path.append(min(left, key=lambda j: gap[path[-1]][j]))
            left = left - {path[-1]}
        return path
    rest = set(range(1, len(fs)))
    if len(rest) < 2:
        return list(range(len(fs)))
    best = min((walk(i, rest - {i}) for i in rest), key=lambda w: sum(gap[a][b] for a, b in zip(w, w[1:])))
    steps = [gap[a][b] for a, b in zip(best, best[1:])]
    half = len(steps) // 2
    if sum(steps[:half]) < sum(steps[-half:] if half else []):
        best.reverse()
    return [0] + best


def build(who, png, xml, icon):
    """Writes the sheet and icon. Returns frame width and height and the spot between the feet."""
    sprites, fr, off = cut(who["sheet"]), [], []
    for k, ids in who["poses"].items():
        fs = [grow(sprites[j], who["scale"]) for j in ids]
        pts = pin(fs, who["front"])
        for i, j in enumerate(order(fs, pts)):
            fr.append((f"{k}{i:04d}", Image.fromarray(fs[j].astype(np.uint8), "RGBA")))
            off.append(pts[j])
            if k == "idle":
                rest, spot = fs[j], pts[j]
    boxes = [(-x, -y, im.width - x, im.height - y) for (_, im), (x, y) in zip(fr, off)]        # (0, 0) is the front toe
    x0, y0, x1, y1 = (f(b[i] for b in boxes) for i, f in enumerate((min, min, max, max)))
    W, H = x1 - x0 + 2 * PAD, y1 - y0 + 2 * PAD
    x = y = rh = 0
    pos = []
    for (n, im), b in sorted(zip(fr, boxes), key=lambda t: t[1][1] - t[1][3]):
        w, h = b[2] - b[0], b[3] - b[1]
        if x + w > 4096:
            x, y, rh = 0, y + rh + 2, 0
        pos.append((n, im, b, x, y))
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
    xs = np.where(rest[int(len(rest) * .9):, :, 3].max(0) > 100)[0]
    return tuple(int(v) for v in (W, H, (xs[0] + xs[-1]) // 2 - spot[0] - x0 + PAD, len(rest) - spot[1] - y0 + PAD))
