"""Custom sprite sheets for Shadow BF and Distorted BF.

Both start from the engine's Boyfriend poses, so the animation timing and the
FNF art style stay right, and keep only the animations an opponent needs.

Shadow BF is Boyfriend's darker twin, redrawn frame by frame. He's similar to
Boyfriend but clearly not him:
  - a little taller and lankier (12% taller, 3% narrower)
  - his clothes are ripped: holes and a torn hem in the shirt, a tear in the shorts
  - dark, washed-out colours (you can still make out his clothes), glowing eyes
    and a jagged grin
  - a little distorted: a slow warp, glitch tears and a colour fringe
  - a wooden bat in his fist where Boyfriend holds the mic, plus a "swing"
    animation: the knockout at the end of Can't Sleep
  - thin smoke and drips coming off him
Distorted BF keeps the grey / blood-red recolour (menus.double_sheet).

Each also gets a two-frame health icon (normal, losing).
"""
import math
import os
import re

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

import menus

ANIMS = ["BF idle dance", "BF NOTE UP0", "BF NOTE LEFT0", "BF NOTE RIGHT0", "BF NOTE DOWN0"]
PAD = 90          # room each side of a frame for the bat, smoke and warp
PAD_TOP = 170     # room above for the bat held up
VARIANTS = 3      # distortion variants per drawing (switch every few frames, so he keeps wobbling)
PAD_BOTTOM = 40   # room for drips below the feet
SX, SY = 0.97, 1.12   # Shadow BF is lankier: narrower and taller

# Codename's bf.xml offsets per animation (used to line up the swing frames)
POSE_OFFSET = {"BF idle dance": (-5, 0), "BF NOTE UP0": (-39, 27), "BF NOTE LEFT0": (6, -7),
               "BF NOTE RIGHT0": (-48, -6), "BF NOTE DOWN0": (-17, -50)}
# the animations as the character files list them: (name, sheet prefix, Codename offset x, y)
CNE_ANIMS = [("idle", "BF idle dance", -5, 0), ("singUP", "BF NOTE UP0", -39, 27),
             ("singLEFT", "BF NOTE LEFT0", 6, -7), ("singRIGHT", "BF NOTE RIGHT0", -48, -6),
             ("singDOWN", "BF NOTE DOWN0", -17, -50)]
# bat direction in each pose (degrees, screen space: 0 = right, -90 = up).
# Boyfriend faces left, so "forward" is to the left.
BAT_ANGLE = {"BF idle dance": -112, "BF NOTE UP0": -84, "BF NOTE LEFT0": -158,
             "BF NOTE RIGHT0": -146, "BF NOTE DOWN0": 168}
SWING = [("BF NOTE UP0", a) for a in (-100, -72, -45, -24, -12, -6, -4)] + \
        [("BF NOTE DOWN0", a) for a in (60, 120, 160, 172, 176, 178, 176)]
SWING_IMPACT_FRAME = 9      # the frame the bat lands on


def frames_from_engine():
    """[(name, full-frame RGBA float array)] for the five animations."""
    a = menus.load("images/characters/bf.png")
    xml = open(os.path.join(menus.EA, "images", "characters", "bf.xml"), encoding="utf-8-sig").read()
    out = []
    for st in re.finditer(r"<SubTexture[^>]*>", xml):
        g = dict(re.findall(r'(\w+)="([^"]*)"', st.group(0)))
        name = g["name"]
        if not any(name.startswith(p) for p in ANIMS):
            continue
        x, y, w, h = (int(g[k]) for k in ("x", "y", "width", "height"))
        fx, fy = -int(g.get("frameX", 0)), -int(g.get("frameY", 0))
        fw, fh = int(g.get("frameWidth", w)), int(g.get("frameHeight", h))
        full = np.zeros((fh, fw, 4), np.float32)
        full[fy:fy + h, fx:fx + w] = a[y:y + h, x:x + w]
        out.append((name, full))
        KEYS[name] = (x, y, w, h, fx, fy, fw, fh)
    return out


KEYS = {}   # frame name -> which drawing in Boyfriend's sheet it uses


def anim_of(name):
    return next(p for p in ANIMS if name.startswith(p))


def fbm(shape, seed, scale, octaves=4):
    rng = np.random.default_rng(seed)
    h, w = shape
    total = np.zeros(shape, np.float32)
    amp, norm = 1.0, 0.0
    for o in range(octaves):
        s = max(2, int(scale / (2 ** o)))
        small = rng.random((h // s + 3, w // s + 3)).astype(np.float32)
        big = ndimage.zoom(small, s, order=3)[:h, :w]
        total += big * amp
        norm += amp
        amp *= 0.5
    t = total / norm
    return (t - t.min()) / (t.max() - t.min() + 1e-9)


def pad(full):
    h, w = full.shape[:2]
    out = np.zeros((h + PAD_TOP + PAD_BOTTOM, w + 2 * PAD, 4), np.float32)
    out[PAD_TOP:PAD_TOP + h, PAD:PAD + w] = full
    return out


def head_region(shape, fh):
    r = np.zeros(shape, bool)
    r[PAD_TOP + int(fh * 0.12):PAD_TOP + int(fh * 0.5)] = True
    return r


# ---------------------------------------------------------------- finding things in Boyfriend's art
def mic_mask(a):
    """Boyfriend's microphone: navy and dark-grey grid (not his bright blue
    shorts or hair), filled in and grown to take its ink outline, minus his hand.
    Returns (mask, grip point)."""
    c = a[..., :3] * 255
    r, g, b = c[..., 0], c[..., 1], c[..., 2]
    al = a[..., 3]
    navy = (r > 35) & (r < 95) & (g > 45) & (g < 105) & (b > 95) & (b < 160) & (b - r > 30) & (al > 0.9)
    grid = (r > 25) & (r < 80) & (g > 25) & (g < 85) & (b > 40) & (b < 110) & (b >= r) & (al > 0.9)
    m = ndimage.binary_closing(navy | grid, iterations=3)
    lab, n = ndimage.label(m)
    if n == 0:
        return np.zeros_like(m), None
    # the component holding the most navy is the mic
    navy_count = ndimage.sum(navy, lab, range(1, n + 1))
    i = int(np.argmax(navy_count))
    if navy_count[i] < 150:
        return np.zeros_like(m), None
    keep = lab == i + 1
    filled = ndimage.binary_fill_holes(ndimage.binary_closing(keep, iterations=6))
    rgb = a[..., :3]
    skin = (rgb[..., 0] > 0.85) & (rgb[..., 1] > 0.55) & (rgb[..., 2] > 0.4) & (rgb[..., 0] - rgb[..., 2] > 0.12)
    L = rgb @ np.array([0.3, 0.59, 0.11], np.float32)
    outline = ndimage.binary_dilation(filled, iterations=12) & (L < 0.3) & ~ndimage.binary_dilation(skin, iterations=2)
    mic = (filled | outline) & ~skin
    cy, cx = ndimage.center_of_mass(filled)
    return mic, (cx, cy)


def shirt_mask(a):
    rgb, al, L, sat = menus.channels(a)
    m = (L > 0.75) & (sat < 0.3) & (al > 0.9)
    lab, n = ndimage.label(m)
    if n == 0:
        return m
    sz = ndimage.sum(m, lab, range(1, n + 1))
    return lab == int(np.argmax(sz)) + 1


def shorts_mask(a):
    c = a[..., :3]
    r, g, b = c[..., 0], c[..., 1], c[..., 2]
    m = (b > 0.55) & (b - r > 0.3) & (b - g > 0.05) & (a[..., 3] > 0.9)
    lower = np.zeros_like(m)
    lower[int(a.shape[0] * 0.55):] = True
    m &= lower
    lab, n = ndimage.label(m)
    if n == 0:
        return m
    sz = ndimage.sum(m, lab, range(1, n + 1))
    keep = np.zeros(n + 1, bool)
    for i in np.argsort(sz)[::-1][:2]:
        keep[i + 1] = sz[i] > 60
    return keep[lab]


def keep_eyes(eyes):
    """Only the two biggest blobs (the real eyes), not specks."""
    lab, n = ndimage.label(eyes > 0.3)
    if n == 0:
        return eyes
    sizes = ndimage.sum(eyes > 0.3, lab, range(1, n + 1))
    big = np.argsort(sizes)[::-1][:2]
    keep = np.zeros(n + 1, bool)
    for i in big:
        if sizes[i] >= 0.3 * sizes[big[0]]:
            keep[i + 1] = True
    return eyes * ndimage.binary_dilation(keep[lab], iterations=3)


def grin_params(eyes_mask, fh):
    """(cx, cy, span) of a grin under a believable pair of eyes, or None."""
    lab, n = ndimage.label(eyes_mask > 0.3)
    if n < 2:
        return None
    cents = ndimage.center_of_mass(eyes_mask > 0.3, lab, range(1, n + 1))
    sizes = ndimage.sum(eyes_mask > 0.3, lab, range(1, n + 1))
    order = np.argsort(sizes)[::-1][:2]
    (y1, x1), (y2, x2) = cents[order[0]], cents[order[1]]
    s1, s2 = sizes[order[0]], sizes[order[1]]
    span = abs(x2 - x1)
    if not (18 <= span <= 90) or abs(y1 - y2) > span * 0.5 or min(s1, s2) < 0.35 * max(s1, s2):
        return None
    if max(y1, y2) > PAD_TOP + fh * 0.4 or max(y1, y2) + span * 1.3 > PAD_TOP + fh * 0.6:
        return None
    return ((x1 + x2) / 2 - span * 0.25, max(y1, y2) + span * 0.95, span)


def anchor(alpha):
    rows = np.where(alpha.max(1) > 0.5)[0]
    if len(rows) == 0:
        return (0.0, 0.0)
    top = rows[0]
    xs = np.where((alpha[top:top + 60] > 0.5).any(0))[0]
    return (float(xs.mean()) if len(xs) else 0.0, float(top))


def fill_from_neighbours(names, values, anchors):
    """For frames where something couldn't be found, borrow it from the nearest
    frame of the same animation, moved with the head."""
    out = []
    for i, name in enumerate(names):
        v = values[i]
        if v is None:
            best = None
            for j, n2 in enumerate(names):
                if anim_of(n2) == anim_of(name) and values[j] is not None and (best is None or abs(j - i) < abs(best - i)):
                    best = j
            if best is not None:
                dx, dy = anchors[i][0] - anchors[best][0], anchors[i][1] - anchors[best][1]
                b = values[best]
                v = (b[0] + dx, b[1] + dy) + tuple(b[2:])
        out.append(v)
    return out


# ---------------------------------------------------------------- drawing
def draw_grin(shape, params, alpha):
    if params is None:
        return np.zeros(shape, np.float32)
    cx, cy, span = params
    half = span * 0.9
    im = Image.new("L", (shape[1], shape[0]), 0)
    d = ImageDraw.Draw(im)
    teeth = 9
    top, bot = [], []
    for i in range(teeth + 1):
        u = i / teeth
        x = cx - half + 2 * half * u
        curve = (1 - (2 * u - 1) ** 2)
        y = cy - 0.18 * span + curve * 0.32 * span
        top.append((x, y - (5 if i % 2 else 0)))
        bot.append((x, y + curve * 0.28 * span + (6 if i % 2 == 0 else 0)))
    d.polygon(top + bot[::-1], fill=255)
    return (np.asarray(im).astype(np.float32) / 255) * (alpha > 0.5)


def jagged_blob(d, cx, cy, r, seed, fill):
    rng = np.random.default_rng(seed)
    pts = []
    k = 14
    for i in range(k):
        t = 2 * math.pi * i / k
        rr = r * (0.55 + 0.6 * rng.random()) * (1.25 if i % 2 else 0.8)
        pts.append((cx + math.cos(t) * rr * 1.2, cy + math.sin(t) * rr * 0.8))
    d.polygon(pts, fill=fill)


def rips(shape, shirt, shorts, anim):
    """Torn holes and hems, placed relative to each piece of clothing so they
    stay put on the clothes as Boyfriend moves."""
    im = Image.new("L", (shape[1], shape[0]), 0)
    d = ImageDraw.Draw(im)
    seed = ANIMS.index(anim)
    for mask, holes in ((shirt, [(0.3, 0.55, 0.13), (0.72, 0.32, 0.09)]),
                        (shorts, [(0.55, 0.45, 0.16)])):
        ys, xs = np.where(mask)
        if len(xs) < 80:
            continue
        x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
        w, h = x1 - x0, y1 - y0
        for k, (u, v, s) in enumerate(holes):
            jagged_blob(d, x0 + u * w, y0 + v * h, s * w, seed * 10 + k, 255)
        # a torn, zig-zag bottom edge
        teeth = max(3, int(w / 14))
        pts = [(x0, y1 + 2)]
        for i in range(teeth + 1):
            x = x0 + w * i / teeth
            pts.append((x, y1 - (h * 0.16 if i % 2 else h * 0.03)))
        pts.append((x1, y1 + 2))
        d.polygon(pts, fill=255)
    m = np.asarray(im).astype(np.float32) / 255
    return m * (shirt | shorts)


def draw_bat(shape, grip, angle, fh, alpha_scale=1.0):
    """RGBA float layer with a wooden bat whose handle sits at grip."""
    H, W = shape
    L = fh * 0.62
    ang = math.radians(angle)
    ux, uy = math.cos(ang), math.sin(ang)
    px, py = -uy, ux
    gx, gy = grip

    def outline(scale):
        pts_l, pts_r = [], []
        for t, wdt in ((-0.08, 6), (-0.05, 9), (0.0, 5.5), (0.35, 6.5), (0.62, 11), (0.85, 13.5), (0.97, 12), (1.0, 8)):
            x, y = gx + ux * L * t, gy + uy * L * t
            pts_l.append((x + px * wdt * scale, y + py * wdt * scale))
            pts_r.append((x - px * wdt * scale, y - py * wdt * scale))
        return pts_l + pts_r[::-1]

    ss = 2
    big = Image.new("RGBA", (W * ss, H * ss), (0, 0, 0, 0))
    d = ImageDraw.Draw(big)
    scale_pts = lambda pts: [(x * ss, y * ss) for x, y in pts]
    d.polygon(scale_pts(outline(1.0 + 3.5 / 9)), fill=(0, 0, 0, 255))              # ink outline
    d.polygon(scale_pts(outline(1.0)), fill=(78, 56, 52, 255))                       # dark wood
    # light along one side, a few dents, tape on the handle
    hl = []
    for t in (0.1, 0.4, 0.65, 0.88):
        x, y = gx + ux * L * t, gy + uy * L * t
        hl.append(((x + px * 3) * ss, (y + py * 3) * ss))
    d.line(hl, fill=(120, 96, 92, 255), width=3 * ss)
    for t, off in ((0.72, -4), (0.8, 5), (0.9, -2)):
        x, y = gx + ux * L * t + px * off, gy + uy * L * t + py * off
        d.ellipse(((x - 2) * ss, (y - 2) * ss, (x + 2) * ss, (y + 2) * ss), fill=(40, 26, 26, 255))
    d.line([((gx + ux * L * 0.02) * ss, (gy + uy * L * 0.02) * ss),
            ((gx + ux * L * 0.3) * ss, (gy + uy * L * 0.3) * ss)], fill=(30, 22, 30, 255), width=2 * ss)
    img = big.resize((W, H), Image.LANCZOS)
    a = np.asarray(img).astype(np.float32) / 255
    a[..., 3] *= alpha_scale
    return a


def recolour(a):
    """Dark and washed out, a cold violet cast; Boyfriend's black ink stays black."""
    rgb, al, L, sat = menus.channels(a)
    grey = rgb * 0.4 + L[..., None] * 0.6
    return np.clip(grey * 0.5 * np.array([0.82, 0.8, 1.15]), 0, 1)


def distort(arr, idx):
    """Slow warp, glitch tears and a red/blue fringe."""
    H, W = arr.shape[:2]
    pre = arr.copy()
    pre[..., :3] *= pre[..., 3:4]
    rng = np.random.default_rng(500 + idx)
    y = np.arange(H)
    dx = 2.5 * np.sin(2 * np.pi * y / 37 + idx * 0.9) + 1.2 * np.sin(2 * np.pi * y / 11 + idx * 2.1)
    for _ in range(rng.integers(1, 3)):
        y0 = rng.integers(int(PAD_TOP * SY), H - PAD_BOTTOM)
        dx[y0:y0 + rng.integers(5, 14)] += rng.choice([-1, 1]) * rng.uniform(5, 10)
    cols = np.arange(W)[None, :]

    def shift(ch, extra):
        src = np.clip(np.round(cols - dx[:, None] - extra).astype(int), 0, W - 1)
        return np.take_along_axis(ch, src, axis=1)

    out = np.empty_like(pre)
    out[..., 3] = shift(pre[..., 3], 0)
    out[..., 1] = shift(pre[..., 1], 0)
    out[..., 0] = shift(pre[..., 0], 2.5)
    out[..., 2] = shift(pre[..., 2], -2.5)
    out[..., 3] = np.maximum(out[..., 3], np.maximum(shift(pre[..., 3], 2.5), shift(pre[..., 3], -2.5)) * 0.6)
    a = np.maximum(out[..., 3:4], 1e-6)
    out[..., :3] = np.clip(out[..., :3] / a, 0, 1)
    return out


def shadow_body(full, idx, grin, rip_anim):
    """Shadow BF without his bat: recoloured, ripped, eyes and grin, smoke."""
    fh = full.shape[0]
    a = pad(full)
    region = head_region(a.shape[:2], fh)
    eyes = keep_eyes(menus.eye_mask(a, region))
    mic, _ = mic_mask(a)
    shirt, shorts = shirt_mask(a), shorts_mask(a)
    torn = rips(a.shape[:2], shirt, shorts, rip_anim)

    rgb = recolour(a)
    al = a[..., 3].copy()
    al[mic] = 0                                         # the bat goes where the mic was
    # where the mic was in front of his body, fill it in from the body around it;
    # where it stuck out past him, leave it see-through
    rest = al > 0.5
    disk = np.hypot(*np.mgrid[-15:16, -15:16]) <= 15
    inside = mic & (ndimage.binary_fill_holes(rest) | ndimage.binary_closing(rest, structure=disk, iterations=3))
    if inside.any():
        src_ok = rest & ((a[..., :3] @ np.array([0.3, 0.59, 0.11], np.float32)) > 0.25)   # skip the black ink
        _, (iy, ix) = ndimage.distance_transform_edt(~src_ok, return_indices=True)
        rgb[inside] = rgb[iy[inside], ix[inside]]
        al[inside] = 1.0
    no_smoke = ndimage.binary_dilation(mic, iterations=4)
    void = np.array([0.03, 0.025, 0.06])
    fray = ndimage.binary_dilation(torn > 0.5, iterations=2) & ~(torn > 0.5) & (shirt | shorts)
    rgb = rgb * (1 - torn[..., None]) + void * torn[..., None]
    rgb[fray] = rgb[fray] * 0.5 + 0.28
    H, W = al.shape

    # thin smoke off the head and shoulders, drips off the bottom
    body = al > 0.5
    dist = ndimage.distance_transform_edt(~body)
    smoke_n = np.roll(fbm((H, W), 7, 30), -((idx * 3) % H), axis=0)
    rows = np.linspace(1.2, 0.3, H)[:, None]
    smoke = np.clip(np.exp(-dist / 20) * np.clip(smoke_n * 1.6 - 0.45, 0, 1) * rows, 0, 0.45) * ~body * ~no_smoke
    lengths = np.clip(fbm((1, W), 5, 18, 2)[0] ** 3 * 100 - 20, 0, 45)
    lengths *= np.random.default_rng(42).random(W) > 0.4
    drip = np.zeros_like(al)
    src = body.astype(np.float32)
    for k in range(1, 46):
        sh = np.roll(src, k, axis=0)
        sh[:k] = 0
        drip = np.maximum(drip, sh * (np.clip(1 - k / np.maximum(lengths, 1e-3), 0, 1) * (lengths > k))[None, :])
    drip *= ~body & ~no_smoke
    dark = np.array([0.035, 0.03, 0.06])
    out_a = np.maximum.reduce([al, smoke, drip * 0.9])
    wb = np.clip(al / np.maximum(out_a, 1e-6), 0, 1)[..., None]
    rgb = rgb * wb + dark * (1 - wb)
    rgb[::3] *= 0.9                                     # faint scanlines

    # glowing eyes and grin
    mouth = draw_grin((H, W), grin, al)
    glow_src = np.maximum(eyes, mouth * 0.85)
    bloom = ndimage.gaussian_filter(glow_src, 6)
    glow = np.array([0.72, 0.84, 1.0])
    rgb = rgb * (1 - glow_src[..., None]) + glow * glow_src[..., None]
    rgb = np.clip(rgb + glow * bloom[..., None] * 0.8, 0, 1)
    out_a = np.clip(np.maximum(out_a, bloom * 0.6), 0, 1)
    return np.dstack([rgb, out_a])


def over(top, bottom):
    ta, ba = top[..., 3:4], bottom[..., 3:4]
    oa = ta + ba * (1 - ta)
    rgb = (top[..., :3] * ta + bottom[..., :3] * ba * (1 - ta)) / np.maximum(oa, 1e-6)
    return np.dstack([rgb, oa[..., 0]])


def finish(arr, idx):
    """Taller and narrower, then the distortion."""
    img = Image.fromarray((np.clip(arr, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA")
    img = img.resize((round(img.width * SX), round(img.height * SY)), Image.LANCZOS)
    return distort(np.asarray(img).astype(np.float32) / 255, idx)


def shadow_frame(job):
    name, full, idx, grin, grip = job
    anim = anim_of(name)
    body = shadow_body(full, idx, grin, anim)
    if grip is not None:
        bat = draw_bat(body.shape[:2], grip[:2], BAT_ANGLE[anim], full.shape[0])
        body = over(body, bat)                      # bat behind: his fist wraps the handle
    return name, finish(body, idx)


def swing_frame(job):
    """One frame of the knockout swing, drawn on the idle frame's canvas."""
    i, pose_name, angle, pose_full, idle_shape, grin, grip, smear_from = job
    anim = anim_of(pose_name)
    body = shadow_body(pose_full, 900 + i, grin, anim)
    # line the pose up with the idle pose, using Codename's offsets
    ox, oy = POSE_OFFSET["BF idle dance"]
    px, py = POSE_OFFSET[anim]
    dx, dy = int(ox - px), int(oy - py)
    H, W = idle_shape[0] + PAD_TOP + PAD_BOTTOM, idle_shape[1] + 2 * PAD
    canvas = np.zeros((H, W, 4), np.float32)
    h, w = body.shape[:2]
    y0, x0 = max(0, dy), max(0, dx)
    sy0, sx0 = max(0, -dy), max(0, -dx)
    hh, ww = min(h - sy0, H - y0), min(w - sx0, W - x0)
    canvas[y0:y0 + hh, x0:x0 + ww] = body[sy0:sy0 + hh, sx0:sx0 + ww]
    g = (grip[0] + dx, grip[1] + dy)
    layers = []
    if smear_from is not None:
        # motion smear: faint copies of the bat between the last angle and this one
        for k in range(1, 5):
            a = smear_from + (angle - smear_from) * k / 5
            layers.append(draw_bat((H, W), g, a, idle_shape[0], 0.12 + 0.05 * k))
    layers.append(draw_bat((H, W), g, angle, idle_shape[0]))
    for layer in layers:
        canvas = over(canvas, layer)
    return f"BF swing{i:04d}", finish(canvas, 900 + i)


def double_frame(job):
    name, full, idx = job
    a = pad(full)
    return name, menus.double_sheet(a, head_region(a.shape[:2], full.shape[0]))


def to_img(arr):
    return Image.fromarray((np.clip(arr, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA")


def _features(job):
    name, full = job
    a = pad(full)
    eyes = keep_eyes(menus.eye_mask(a, head_region(a.shape[:2], full.shape[0])))
    _, grip = mic_mask(a)
    return grin_params(eyes, full.shape[0]), grip, anchor(a[..., 3])


def icon(frame, losing_fx):
    """300x150 health icon: [normal | losing], cut from the idle pose's head."""
    a = np.asarray(frame)[..., 3]
    rows = np.where(a.max(1) > 128)[0]
    cols = np.where(a.max(0) > 128)[0]
    top, left, right = rows[0], cols[0], cols[-1]
    w = right - left
    head = frame.crop((left, top, right, top + int(w * 0.95)))
    head.thumbnail((150, 150), Image.LANCZOS)
    tile = Image.new("RGBA", (150, 150))
    tile.alpha_composite(head, ((150 - head.width) // 2, (150 - head.height) // 2))
    out = Image.new("RGBA", (300, 150))
    out.alpha_composite(tile, (0, 0))
    out.alpha_composite(losing_fx(tile), (150, 0))
    return out


def tear(tile):
    a = np.asarray(tile).copy()
    rng = np.random.default_rng(3)
    for y in range(0, 150, 6):
        if rng.random() < 0.45:
            a[y:y + 6] = np.roll(a[y:y + 6], int(rng.integers(-14, 15)), axis=1)
    return Image.fromarray(a, "RGBA")


def build(out_images, pack, shadow_too=False):
    """Write characters/bf-double.* (and, with shadow_too, the old recoloured
    bf-shadow.*) plus icons into out_images (a mod's images/ folder). Shadow BF
    is now drawn from scratch in shadowbf.py. pack is build.pack."""
    from multiprocessing import Pool
    frames = frames_from_engine()
    names = [n for n, _ in frames]
    with Pool() as pool:
        shadow = []
        if shadow_too:
            feats = pool.map(_features, frames)
            grins = fill_from_neighbours(names, [f[0] for f in feats], [f[2] for f in feats])
            grips = fill_from_neighbours(names, [f[1] for f in feats], [f[2] for f in feats])

            # Boyfriend's sheet repeats the same drawing across many frames: draw each
            # once per distortion variant, and let repeated frames share it
            pos_in_anim, uniq, frame_job = {}, {}, []
            for i, (n, full) in enumerate(frames):
                k = pos_in_anim.get(anim_of(n), 0)
                pos_in_anim[anim_of(n)] = k + 1
                key = (KEYS[n], (k // 4) % VARIANTS)
                if key not in uniq:
                    uniq[key] = (n, full, len(uniq), grins[i], grips[i])
                frame_job.append(key)
            keys = list(uniq)
            drawn = dict(zip(keys, [to_img(arr) for _, arr in pool.map(shadow_frame, [uniq[k] for k in keys])]))
            shadow = [(n, drawn[frame_job[i]]) for i, (n, _) in enumerate(frames)]
            # the swing, built from the "up" pose (wind-up) and the "down" pose (strike)
            first = {}
            for i, n in enumerate(names):
                first.setdefault(anim_of(n), i)
            idle_shape = frames[first["BF idle dance"]][1].shape[:2]
            sjobs, prev = [], None
            for i, (pose, ang) in enumerate(SWING):
                k = first[pose]
                smear = prev if (prev is not None and i >= 7) else None
                sjobs.append((i, pose, ang, frames[k][1], idle_shape, grins[k], grips[k], smear))
                prev = ang
            shadow += [(n, to_img(arr)) for n, arr in pool.map(swing_frame, sjobs)]

        dkeys, djobs = {}, []
        for i, (n, f) in enumerate(frames):
            if KEYS[n] not in dkeys:
                dkeys[KEYS[n]] = len(djobs)
                djobs.append((n, f, i))
        dimgs = [to_img(arr) for _, arr in pool.map(double_frame, djobs)]
        double = [(n, dimgs[dkeys[KEYS[n]]]) for n, _ in frames]

    os.makedirs(os.path.join(out_images, "characters"), exist_ok=True)
    os.makedirs(os.path.join(out_images, "icons"), exist_ok=True)
    results = {}
    for name, rendered in ((("bf-shadow", shadow), ("bf-double", double)) if shadow_too else (("bf-double", double),)):
        sheet, xml = pack(rendered, name)
        sheet.save(os.path.join(out_images, "characters", f"{name}.png"), optimize=True)
        with open(os.path.join(out_images, "characters", f"{name}.xml"), "w", encoding="utf-8") as f:
            f.write(xml)
        idle = next(im for n, im in rendered if n.startswith("BF idle dance"))
        icon(idle, tear).save(os.path.join(out_images, "icons", f"{name}.png"))
        results[name] = (sheet.size, len(rendered))
    return results
