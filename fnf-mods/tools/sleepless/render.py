"""Small cartoon renderer: shapes become masks, masks get a thick outline,
a flat fill, painted details, a cel shadow and a rim light. Everything is
drawn at SS times the final size and scaled down for smooth edges."""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import distance_transform_edt

SS = 2
OUTLINE = (28, 16, 40)


def rot(pt, ang, origin):
    """Rotate pt around origin by ang degrees."""
    a = math.radians(ang)
    x, y = pt[0] - origin[0], pt[1] - origin[1]
    return (origin[0] + x * math.cos(a) - y * math.sin(a), origin[1] + x * math.sin(a) + y * math.cos(a))


def ellipse_pts(cx, cy, rx, ry, ang=0.0, n=48):
    pts = [(cx + rx * math.cos(t), cy + ry * math.sin(t)) for t in np.linspace(0, 2 * math.pi, n, endpoint=False)]
    return [rot(p, ang, (cx, cy)) for p in pts] if ang else pts


def spline(ctrl, closed=True, steps=10):
    """Catmull-Rom spline through control points."""
    pts = list(ctrl)
    n = len(pts)
    out = []
    rng = range(n) if closed else range(n - 1)
    for i in rng:
        p0 = pts[(i - 1) % n] if closed or i > 0 else pts[0]
        p1, p2 = pts[i], pts[(i + 1) % n]
        p3 = pts[(i + 2) % n] if closed or i + 2 < n else pts[-1]
        for s in range(steps):
            t = s / steps
            t2, t3 = t * t, t * t * t
            out.append(tuple(0.5 * ((2 * p1[k]) + (-p0[k] + p2[k]) * t + (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * t2
                                    + (-p0[k] + 3 * p1[k] - 3 * p2[k] + p3[k]) * t3) for k in (0, 1)))
    if not closed:
        out.append(pts[-1])
    return out


def scallop(pts, r, every=1):
    """Circles along a polygon edge, for fluffy fur outlines."""
    return [(x, y, r) for i, (x, y) in enumerate(pts) if i % every == 0]


class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.W, self.H = w * SS, h * SS
        self.rgb = np.zeros((self.H, self.W, 3), np.float32)
        self.a = np.zeros((self.H, self.W), np.float32)

    # ---- mask helpers (inputs in final-pixel units) ----
    def mask(self, polys=(), circles=(), lines=()):
        img = Image.new("L", (self.W, self.H), 0)
        d = ImageDraw.Draw(img)
        for poly in polys:
            d.polygon([(x * SS, y * SS) for x, y in poly], fill=255)
        for x, y, r in circles:
            d.ellipse([(x - r) * SS, (y - r) * SS, (x + r) * SS, (y + r) * SS], fill=255)
        for pts, wdt in lines:
            sp = [(x * SS, y * SS) for x, y in pts]
            d.line(sp, fill=255, width=int(wdt * SS), joint="curve")
            for x, y in sp[:: max(1, len(sp) - 1)]:
                rr = wdt * SS / 2
                d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=255)
        return np.asarray(img) > 127

    def layer(self):
        return Image.new("RGBA", (self.W, self.H), (0, 0, 0, 0))

    @staticmethod
    def shift(m, dy, dx):
        out = np.zeros_like(m)
        H, W = m.shape
        ys, yd = (slice(dy, H), slice(0, H - dy)) if dy >= 0 else (slice(0, H + dy), slice(-dy, H))
        xs, xd = (slice(dx, W), slice(0, W - dx)) if dx >= 0 else (slice(0, W + dx), slice(-dx, W))
        out[yd, xd] = m[ys, xs]
        return out

    def _over(self, rgb, alpha):
        a = alpha[..., None]
        self.rgb = rgb * a + self.rgb * (1 - a)
        self.a = alpha + self.a * (1 - alpha)

    def part(self, m, color, details=None, shade=12, light=5, outline=5.0,
             shadow_mul=(0.66, 0.62, 0.84), light_add=(46, 40, 60), clip=None):
        """Draw one cartoon part. m: bool mask. details: fn(ImageDraw, S) painting
        on a layer that is clipped to the part (S is the supersample factor)."""
        if clip is not None:
            m = m & clip
        if not m.any():
            return
        if outline > 0:
            ol = distance_transform_edt(~m) <= outline * SS
            self._over(np.broadcast_to(np.array(OUTLINE, np.float32), self.rgb.shape), ol.astype(np.float32))
        fill = np.empty(self.rgb.shape, np.float32)
        fill[:] = color
        if details:
            lay = self.layer()
            details(ImageDraw.Draw(lay), SS)
            la = np.asarray(lay).astype(np.float32)
            da = la[..., 3:4] / 255
            fill = la[..., :3] * da + fill * (1 - da)
        if shade:
            k = int(shade * SS)
            sh = m & ~self.shift(m, k, int(k * 0.8))
            fill[sh] *= np.array(shadow_mul, np.float32)
        if light:
            k = int(light * SS)
            li = m & ~self.shift(m, -k, -int(k * 0.8)) & ~(m & ~self.shift(m, k, int(k * 0.8)))
            fill[li] = np.minimum(255, fill[li] + np.array(light_add, np.float32))
        self._over(fill, m.astype(np.float32))

    def paint(self, layer_img):
        """Composite a free RGBA layer (already supersampled) on top."""
        la = np.asarray(layer_img).astype(np.float32)
        self._over(la[..., :3], la[..., 3] / 255)

    def glow(self, m, color, radius=8, strength=0.9):
        img = Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius * SS))
        a = np.asarray(img).astype(np.float32) / 255 * strength
        add = np.empty(self.rgb.shape, np.float32)
        add[:] = color
        self.rgb = np.minimum(255, self.rgb + add * a[..., None] * (1 - 0.0))
        self.a = np.maximum(self.a, np.minimum(1, a))

    def image(self):
        out = np.dstack([self.rgb, self.a * 255]).clip(0, 255).astype(np.uint8)
        img = Image.fromarray(out, "RGBA")
        # premultiply-safe downscale
        r, g, b, a = img.split()
        pm = Image.merge("RGBA", [Image.fromarray((np.asarray(c).astype(np.float32) * np.asarray(a) / 255).astype(np.uint8)) for c in (r, g, b)] + [a])
        pm = pm.resize((self.w, self.h), Image.LANCZOS)
        arr = np.asarray(pm).astype(np.float32)
        al = arr[..., 3:4]
        arr[..., :3] = np.where(al > 0, arr[..., :3] * 255 / np.maximum(al, 1), 0)
        return Image.fromarray(arr.clip(0, 255).astype(np.uint8), "RGBA")
