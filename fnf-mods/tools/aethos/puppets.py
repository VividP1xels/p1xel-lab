"""The puppet sprites. The sheets came without their XML, so every animation follows
the artist's own GIFs: same frames, same order, same positions. Nothing is redrawn,
reordered or added; frames are only cut from the bigger sheet and resized.
Positions are measured on the sheet itself, the pixels come from its enlarged copy (puppets_big.py)."""
import os

import numpy as np
from PIL import Image, ImageSequence
from scipy import ndimage

ART = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "aethos-private", "art")
PAD = 6
# front: which way the puppet faces (1 right, -1 left), so which foot is the front one.
# gifs: pose -> GIF. stills: sheet cut-outs, counted from the top of the sheet, for poses with no GIF.
# Jeffy's idle GIF is missing: its five frames are played like Marvin's idle, low to tall.
JERALD = dict(front=1, sheet=22, icon=21, scale=3.1, gifs={"left": 23, "down": 24, "up": 25, "right": 26},
              stills={"idle": [22, 21, 14, 7, 0]})
MARVIN = dict(front=-1, sheet=29, icon=27, scale=2.4, gifs={"idle": 28, "right": 30, "up": 31, "down": 32, "left": 33},
              stills={"missleft": [15], "missdown": [0], "missup": [7], "missright": [30]})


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


def cut_big(n):
    """The same cut-outs from the sheet's four times bigger copy."""
    al = np.array(Image.open(f"{ART}/{n}.webp").convert("RGBA"))[..., 3]
    a = np.array(Image.open(f"{ART}-big/{n}.png")).astype(np.float32)
    lab, _ = ndimage.label(al > 60, np.ones((3, 3)))
    size, out = np.bincount(lab.ravel()), []
    for i, (y, x) in enumerate(ndimage.find_objects(lab), 1):
        if size[i] >= 800:
            mine = ndimage.binary_dilation(lab[y, x] == i) & np.isin(lab[y, x], (0, i))
            f = a[y.start * 4:y.stop * 4, x.start * 4:x.stop * 4].copy()
            f[..., 3] *= mine.repeat(4, 0).repeat(4, 1)
            out.append(f)
    return out


def fit(f, like):
    """A big cut-out at the size of the frame it stands in for, with a little extra crispness."""
    h, w = like.shape[:2]
    pm = np.dstack([f[..., :3] * f[..., 3:] / 255, f[..., 3]])
    b = np.dstack([np.asarray(Image.fromarray(pm[..., i]).resize((w, h), Image.HAMMING)) for i in range(4)])
    al = b[..., 3:].clip(0, 255)
    c = b[..., :3] * 255 / np.maximum(al, 1)
    c = c + .5 * (c - ndimage.gaussian_filter(c, (1.2, 1.2, 0))) * (al > 250)
    return np.dstack([c, al]).clip(0, 255)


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


def small(f):
    im = Image.fromarray(f.astype(np.uint8), "RGBA")
    im = im.resize((max(1, round(im.width * 96 / im.height)), 96))
    c = Image.new("RGBA", (160, 96))
    c.paste(im, (80 - im.width // 2, 0))
    a = np.array(c).astype(float)
    a[..., :3] *= a[..., 3:] / 255
    return a, f.shape[1] / f.shape[0]


def follow(gif, sprites):
    """Reads a GIF: which sheet cut-out each frame is, and where its corner sits (in sheet pixels)."""
    ref, out = [small(f) for f in sprites], []
    for fr in ImageSequence.Iterator(Image.open(f"{ART}/{gif}.webp")):
        f = np.array(fr.convert("RGBA")).astype(np.float32)
        al = f[..., 3] > 60
        ys, xs = np.where(al.sum(1) > 1)[0], np.where(al.sum(0) > 1)[0]
        f = f[ys[0]:ys[-1] + 1, xs[0]:xs[-1] + 1]
        n, asp = small(f)
        j = int(np.argmin([np.abs(n - m).mean() + 30 * abs(asp - q) for m, q in ref]))
        k = sprites[j].shape[0] / f.shape[0]
        out.append((j, xs[0] * k, (ys[-1] + 1) * k))
    return out


def pose(seq, sprites, who):
    """Frames with the GIF's own offsets, slid as one block so the settled frame's front toe is (0, 0)."""
    k, front = who["scale"], who["front"]
    fs = [grow(sprites[j], k) for j, _, _ in seq]
    hold = max(0, len(fs) - 3)
    tip = [toe(f, front, .86 if front > 0 else .80) for f in fs]
    org = [(x * k, y * k - f.shape[0]) for f, (_, x, y) in zip(fs, seq)]           # each frame's corner on the GIF's canvas
    gx, gy = org[hold][0] + tip[hold][0], org[hold][1] + tip[hold][1]
    l = -70 if front > 0 else -12
    ref = window(fs[hold], *tip[hold], l, -45, 82, 55)
    pts = []
    for f, (ox, oy) in zip(fs, org):               # the GIFs are small, so settle the last few pixels on the shoe itself
        x, y = round(gx - ox), round(gy - oy)
        pts.append(min((np.abs(window(f, x + dx, y + dy, l, -45, 82, 55) - ref).mean() + .3 * (abs(dx) + abs(dy)), x + dx, y + dy)
                       for dx in range(-5, 6) for dy in range(-5, 6))[1:])
    return fs, pts


def build(who, png, xml, icon):
    """Writes the sheet and icon. Returns frame width and height and the spot between the feet."""
    sprites, sharp, fr, off = cut(who["sheet"]), cut_big(who["sheet"]), [], []
    seqs = {k: follow(g, sprites) for k, g in who["gifs"].items()}
    for k, ids in who["stills"].items():
        seqs[k] = [(j, 0, 0) for j in ids]
        if len(ids) > 1:                          # no GIF, so no offsets: stand them on the same front foot
            t = [toe(sprites[j], who["front"]) for j in ids]
            seqs[k] = [(j, -x, sprites[j].shape[0] - y) for j, (x, y) in zip(ids, t)]
    for k, seq in seqs.items():
        fs, pts = pose(seq, sprites, who)
        for i, (f, at, (j, _, _)) in enumerate(zip(fs, pts, seq)):
            fr.append((f"{k}{i:04d}", Image.fromarray(fit(sharp[j], f).astype(np.uint8), "RGBA")))
            off.append(at)
            if k == "idle":
                rest, spot = f, at
        print(k, "frames", [j for j, _, _ in seq])
    boxes = [(-x, -y, im.width - x, im.height - y) for (_, im), (x, y) in zip(fr, off)]        # (0, 0) is the front toe
    x0, y0, x1, y1 = (f(b[i] for b in boxes) for i, f in enumerate((min, min, max, max)))
    W, H = x1 - x0 + 2 * PAD, y1 - y0 + 2 * PAD
    x = y = rh = 0
    pos = []
    for (n, im), b in sorted(zip(fr, boxes), key=lambda t: t[1][1] - t[1][3]):
        w, h = b[2] - b[0], b[3] - b[1]
        if x + w > 4096:
            x, y, rh = 0, y + rh + 12, 0
        pos.append((n, im, b, x, y))
        x, rh = x + w + 12, max(rh, h)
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
