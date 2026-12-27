"""Shadow BF: an original character, drawn from scratch with render.py.

Boyfriend's darker double, but his own design: taller and lankier, a jagged
mop of dark hair under a torn backwards cap, a dirty grey shirt with a cracked
logo and a ripped hem, ripped shorts, beat-up sneakers, glowing slit eyes and a
jagged grin, and a wooden bat. Drawn as a puppet (hips, torso, head, two arms,
two legs, the bat) so every pose comes from the same rig.

He faces left on the sheet (like a Boyfriend sheet); in the game he's mirrored
to face the player. Frames use Boyfriend-style names ("BF idle dance0000",
"BF NOTE LEFT0000", ..., "BF swing0000") so the character files stay simple.
"""
import math

import numpy as np
from PIL import Image, ImageDraw

import render as R
from render import Canvas

W, H = 560, 700
FEET_Y = 650                 # where the soles touch the floor
CX = 290                     # horizontal middle of the stance

# Hit Single-style look: an almost monochrome purple / indigo palette, thick
# dark-purple ink, hard cel shading in deeper purple, eyes sunk in black shadow
SKIN = (204, 198, 236)
HAIR = (126, 128, 214)
CAP = (88, 46, 78)
CAP_FRONT = (122, 84, 116)
SHIRT = (222, 220, 236)
SHORTS = (100, 98, 176)
SHOE = (214, 210, 240)
SOLE = (168, 162, 210)
WOOD = (142, 104, 118)
VOID = (14, 8, 24)
GLOW = (250, 248, 255)        # the pinpoint pupils and the teeth
INK = (38, 22, 62)
LOGO = (132, 92, 176)
SLEEVE = (74, 54, 122)        # long dark sleeves under the T-shirt
PANTS = (98, 96, 178)         # baggy ripped jeans
SHADE = (0.55, 0.5, 0.8)      # cel shadow: multiply toward deep purple


class SketchCanvas(Canvas):
    """Thick dark-purple ink and hard purple cel shading. Shapes get the
    slightest wobble from frame to frame, so it feels hand-drawn."""

    def __init__(self, w, h, seed):
        super().__init__(w, h)
        rng = np.random.default_rng(seed)
        self.ph = rng.uniform(0, 2 * math.pi, 8)

    def wob(self, x, y):
        a = 0.7
        dx = a * (math.sin(x * 0.07 + self.ph[0]) * math.cos(y * 0.05 + self.ph[1]) + 0.5 * math.sin(y * 0.19 + self.ph[2]))
        dy = a * (math.cos(x * 0.06 + self.ph[1]) * math.sin(y * 0.07 + self.ph[3]) + 0.5 * math.cos(x * 0.17 + self.ph[0]))
        return (x + dx, y + dy)

    def mask(self, polys=(), circles=(), lines=()):
        polys = [[self.wob(x, y) for x, y in poly] for poly in polys]
        polys += [[self.wob(x, y) for x, y in R.ellipse_pts(cx, cy, r, r, n=28)] for cx, cy, r in circles]
        lines = [([self.wob(x, y) for x, y in pts], w) for pts, w in lines]
        return super().mask(polys=polys, lines=lines)

    def part(self, m, color, details=None, shade=12, light=0, outline=5.0, clip=None, **kw):
        old = R.OUTLINE
        R.OUTLINE = INK
        try:
            super().part(m, color, details=details, shade=max(shade, 10) * 1.7, light=0, outline=outline * 1.15,
                         shadow_mul=SHADE, light_add=(0, 0, 0), clip=clip)
        finally:
            R.OUTLINE = old


def polar(p, ang, length):
    a = math.radians(ang)
    return (p[0] + math.cos(a) * length, p[1] + math.sin(a) * length)


def lerp(a, b, t):
    return a + (b - a) * t


# ---------------------------------------------------------------- poses
# angles in degrees on screen (0 = right, 90 = down); he faces left
BASE = dict(
    bob=0.0,          # body drop (px)
    lean=0.0,         # torso tilt (deg, + leans back/right)
    head=0.0,         # head tilt
    head_dx=0.0, head_dy=0.0,
    crouch=0.0,       # knee bend 0..1
    stretch=1.0,      # body height scale
    arm_f=(115, 75),  # front arm: shoulder angle, elbow angle (absolute)
    arm_b=(80, 95),   # back arm
    bat=-58.0,        # bat direction
    mouth=0.0,        # 0 closed grin .. 1 wide open
    squint=0.0,
    smear=None,       # previous bat angle, for a motion smear
)


def pose(**kw):
    p = dict(BASE)
    p.update(kw)
    return p


def mix(a, b, t):
    out = {}
    for k in a:
        va, vb = a[k], b[k]
        if isinstance(va, tuple):
            out[k] = tuple(lerp(x, y, t) for x, y in zip(va, vb))
        elif isinstance(va, (int, float)) and isinstance(vb, (int, float)):
            out[k] = lerp(va, vb, t)
        else:
            out[k] = vb if t > 0.5 else va
    return out


IDLE_A = pose(bob=0, arm_f=(118, 70), bat=-62)
IDLE_B = pose(bob=10, crouch=0.25, head=4, head_dy=4, arm_f=(122, 76), bat=-58, lean=2)
SING = {
    # sheet LEFT = forward: lunge forward, bat pointed ahead
    "LEFT": pose(lean=-10, head=-8, head_dx=-14, arm_f=(170, 175), arm_b=(60, 100), bat=-168, mouth=0.9, crouch=0.2, bob=6),
    # sheet RIGHT = back: rear back, bat cocked behind
    "RIGHT": pose(lean=12, head=10, head_dx=10, arm_f=(70, 20), arm_b=(100, 120), bat=-20, mouth=0.8, bob=2),
    "UP": pose(stretch=1.06, head=-12, head_dy=-12, arm_f=(-168, -112), arm_b=(70, 110), bat=-80, mouth=1.0, bob=-8),
    "DOWN": pose(stretch=0.9, crouch=0.9, head=14, head_dy=14, head_dx=-6, arm_f=(130, 150), arm_b=(95, 60),
                 bat=160, mouth=0.7, squint=0.6, bob=18),
}


def frame_list():
    """[(name, pose, seed)] for every frame."""
    out = []
    # idle: a slow menacing bob over 14 frames
    for i in range(14):
        t = 0.5 - 0.5 * math.cos(2 * math.pi * i / 14)
        out.append((f"BF idle dance{i:04d}", mix(IDLE_A, IDLE_B, t), i))
    # sing: hit hard, overshoot, settle (8 frames each)
    for d, target in SING.items():
        over = mix(IDLE_A, target, 1.18)
        steps = [over, target, mix(target, over, 0.4), target, target, mix(target, IDLE_A, 0.08),
                 mix(target, IDLE_A, 0.12), mix(target, IDLE_A, 0.15)]
        for i, pz in enumerate(steps):
            out.append((f"BF NOTE {d}0{i:03d}", pz, 100 + len(out)))
    # the swing: wind back over the shoulder, then the strike, then follow through
    windup = pose(lean=14, head=10, head_dx=12, arm_f=(-30, -4), arm_b=(100, 130), bat=-6, mouth=0.3, bob=2)
    strike = pose(lean=-16, head=-10, head_dx=-22, arm_f=(150, 160), arm_b=(40, 80), bat=168, mouth=1.0, crouch=0.5, bob=14)
    seq = [mix(IDLE_A, windup, t) for t in (0.2, 0.45, 0.7, 0.9, 1.0, 1.0, 1.02)]
    prev = seq[-1]["bat"]
    for t in (0.35, 0.75, 1.0, 1.0, 0.95, 0.9, 0.85):
        pz = mix(windup, strike, t) if t <= 1 else strike
        if t > 0.95 and pz is not strike:
            pz = mix(strike, IDLE_A, (1 - t) * 0.6)
        pz = dict(pz)
        pz["smear"] = prev
        prev = pz["bat"]
        seq.append(pz)
    for i, pz in enumerate(seq):
        out.append((f"BF swing{i:04d}", pz, 300 + i))
    return out


# ---------------------------------------------------------------- drawing
def jag(pts, amp, seed, every=1):
    """Roughen a polyline/polygon so edges look torn."""
    rng = np.random.default_rng(seed)
    out = []
    for i, (x, y) in enumerate(pts):
        if i % every == 0:
            out.append((x + rng.uniform(-amp, amp), y + rng.uniform(-amp, amp)))
        else:
            out.append((x, y))
    return out


def draw(p, seed=0):
    c = SketchCanvas(W, H, seed)
    S = R.SS
    st = p["stretch"]
    bob = p["bob"]
    crouch = p["crouch"]

    # --- skeleton
    hip = (CX + 6, FEET_Y - 215 * st + bob + crouch * 40)
    torso_len = 128 * st
    lean = p["lean"]
    neck = polar(hip, -90 + lean, torso_len)
    shoulder_f = polar(neck, 180 + lean, 30)          # front shoulder (toward the left)
    shoulder_b = polar(neck, lean, 30)
    head_c = (neck[0] - 18 + p["head_dx"], neck[1] - 92 + p["head_dy"])
    foot_f = (CX - 62, FEET_Y)
    foot_b = (CX + 62, FEET_Y)

    def leg(hipx, foot, k):
        # two-segment leg; the knees go forward (left) when he crouches
        mid = ((hipx[0] + foot[0]) / 2 - (8 + 46 * crouch) * k, (hipx[1] + foot[1]) / 2 - 4)
        return [hipx, mid, (foot[0] + 6, foot[1] - 40)]

    leg_f = leg((hip[0] - 28, hip[1] + 24), foot_f, 1.0)
    leg_b = leg((hip[0] + 28, hip[1] + 24), foot_b, 0.7)

    def arm(sh, angs, l1=72, l2=64):
        elbow = polar(sh, angs[0], l1)
        hand = polar(elbow, angs[1], l2)
        return [sh, elbow, hand]

    arm_f = arm(shoulder_f, p["arm_f"])
    arm_b = arm(shoulder_b, p["arm_b"])
    hand = arm_f[2]
    bat_ang = p["bat"]

    # --- helpers
    def limb_mask(pts, w):
        return c.mask(lines=[(R.spline(pts, closed=False, steps=8), w)])

    def shoe(foot, flip, sd):
        x, y = foot
        # a chunky high-top sneaker, toe pointing left, scuffed and split
        upper = c.mask(polys=[R.spline([(x - 70, y - 16), (x - 56, y - 44), (x - 20, y - 52), (x + 18, y - 64),
                                        (x + 40, y - 56), (x + 44, y - 18), (x + 30, y - 10), (x - 62, y - 8)])])
        sole = c.mask(polys=[R.spline([(x - 76, y - 16), (x + 46, y - 18), (x + 50, y + 2), (x - 78, y + 4)])])

        def laces(d, S):
            for k in range(4):
                lx = x - 34 + k * 14
                d.line([((lx - 7) * S, (y - 48 + k * 2) * S), ((lx + 7) * S, (y - 34 + k * 2) * S)], fill=SOLE, width=int(5 * S))
            d.line([((x - 62) * S, (y - 22) * S), ((x - 46) * S, (y - 30) * S), ((x - 40) * S, (y - 22) * S)],
                   fill=VOID, width=int(4 * S))
            d.ellipse([(x + 16) * S, (y - 40) * S, (x + 30) * S, (y - 26) * S], outline=SOLE, width=int(3 * S))
        c.part(sole, SOLE, shade=5, light=0)
        c.part(upper, SHOE, details=laces, shade=10, light=5)

    def bat_layer(angle, alpha=1.0):
        L = 290
        ux, uy = math.cos(math.radians(angle)), math.sin(math.radians(angle))
        px, py = -uy, ux
        g = (hand[0] - ux * 18, hand[1] - uy * 18)
        prof = [(-0.04, 9), (-0.02, 11), (0.0, 7), (0.35, 8), (0.62, 14), (0.85, 17), (0.97, 15), (1.0, 10)]
        left = [(g[0] + ux * L * t + px * w, g[1] + uy * L * t + py * w) for t, w in prof]
        right = [(g[0] + ux * L * t - px * w, g[1] + uy * L * t - py * w) for t, w in prof]
        m = c.mask(polys=[left + right[::-1]])

        def grain(d, S):
            for t0, off in ((0.45, 3), (0.7, -5), (0.82, 4)):
                a0 = (g[0] + ux * L * t0 + px * off, g[1] + uy * L * t0 + py * off)
                a1 = (g[0] + ux * L * (t0 + 0.1) + px * off, g[1] + uy * L * (t0 + 0.1) + py * off)
                d.line([(a0[0] * S, a0[1] * S), (a1[0] * S, a1[1] * S)], fill=(84, 58, 42), width=int(2 * S))
            for t0, off in ((0.74, -6), (0.9, 6)):
                q = (g[0] + ux * L * t0 + px * off, g[1] + uy * L * t0 + py * off)
                d.ellipse([(q[0] - 3) * S, (q[1] - 3) * S, (q[0] + 3) * S, (q[1] + 3) * S], fill=(60, 40, 32))
            # grip tape
            for k in range(4):
                q = (g[0] + ux * L * (0.04 + k * 0.07), g[1] + uy * L * (0.04 + k * 0.07))
                d.line([((q[0] - px * 9) * S, (q[1] - py * 9) * S), ((q[0] + px * 9) * S, (q[1] + py * 9) * S)],
                       fill=(36, 30, 44), width=int(5 * S))
        if alpha >= 1:
            c.part(m, WOOD, details=grain, shade=6, light=4, outline=4.5)
        else:
            lay = c.layer()
            d = ImageDraw.Draw(lay)
            d.polygon([(x * S, y * S) for x, y in left + right[::-1]], fill=(170, 150, 140, int(255 * alpha)))
            c.paint(lay)

    def jeans_leg(pts, side_seed, bunch=1.0):
        """A baggy jeans leg along the leg's line: wide, a little wider at the
        knee, bunched and frayed at the bottom over the shoe, with rips."""
        line = R.spline(pts, closed=False, steps=10)
        left, right = [], []
        n = len(line)
        for i, (x, y) in enumerate(line):
            j = min(i + 1, n - 1)
            k0 = max(i - 1, 0)
            dx, dy = line[j][0] - line[k0][0], line[j][1] - line[k0][1]
            ln = math.hypot(dx, dy) or 1
            nx, ny = -dy / ln, dx / ln
            t = i / (n - 1)
            w = 27 + 6 * math.sin(math.pi * t) + 10 * max(0, t - 0.8) / 0.2 * bunch
            left.append((x + nx * w, y + ny * w))
            right.append((x - nx * w, y - ny * w))
        # frayed bottom edge
        hem = []
        a0, b0 = right[-1], left[-1]
        for k in range(7):
            u = k / 6
            hem.append((lerp(a0[0], b0[0], u), lerp(a0[1], b0[1], u) + (9 if k % 2 else 0)))
        poly = jag(left + hem[::-1][::-1] if False else left + hem[::-1], 1.5, side_seed) + right[::-1]
        poly = left + list(reversed(hem)) + right[::-1]
        knee = line[int(n * 0.5)]

        def rips(d, S):
            # a torn knee showing the dark underneath, and a couple of slashes
            pts_ = jag(R.ellipse_pts(knee[0] - 2, knee[1], 15, 10, n=12), 3.5, side_seed + 5)
            d.polygon([(x * S, y * S) for x, y in pts_], fill=VOID)
            for k in range(3):
                d.line([((knee[0] - 12) * S, (knee[1] - 6 + k * 6) * S), ((knee[0] + 12) * S, (knee[1] - 4 + k * 6) * S)],
                       fill=(196, 194, 232), width=int(2 * S))
            q = line[int(n * 0.25)]
            d.line([((q[0] - 10) * S, (q[1] - 4) * S), ((q[0] + 8) * S, (q[1] + 6) * S)], fill=INK, width=int(3 * S))
            q = line[int(n * 0.78)]
            d.line([((q[0] - 12) * S, q[1] * S), ((q[0] + 10) * S, (q[1] + 2) * S)], fill=(150, 148, 214), width=int(3 * S))
        return c.mask(polys=[poly]), rips

    # back leg: shoe, then the jeans over its top
    shoe(foot_b, False, 1)
    m, det = jeans_leg(leg_b, 11)
    c.part(m, PANTS, details=det, shade=12)
    # back arm: long dark sleeve, torn T-shirt sleeve, pale fist
    c.part(limb_mask(arm_b, 30), SLEEVE, shade=8)
    c.part(c.mask(lines=[([arm_b[0], polar(arm_b[0], p["arm_b"][0], 34)], 46)]), SHIRT, shade=10)
    c.part(c.mask(circles=[(arm_b[2][0], arm_b[2][1], 21)]), SKIN, shade=6)

    behind = -90 < bat_ang < 20          # pointing up/back: behind the body
    if p["smear"] is not None:
        a0 = p["smear"]
        for k in range(1, 5):
            bat_layer(a0 + (bat_ang - a0) * k / 5, 0.1 + 0.05 * k)
    if behind:
        bat_layer(bat_ang)

    # front leg, and the waist of the jeans joining the two legs
    shoe(foot_f, False, 2)
    m, det = jeans_leg(leg_f, 22)
    c.part(m, PANTS, details=det, shade=12)
    waist = [(hip[0] - 62, hip[1] - 18), (hip[0] + 62, hip[1] - 18), (hip[0] + 60, hip[1] + 40),
             (hip[0] + 4, hip[1] + 52), (hip[0] - 60, hip[1] + 44)]
    c.part(c.mask(polys=[waist]), PANTS, shade=12)

    # torso: the shirt, with a ripped hem and holes
    t_top = (neck[0], neck[1] + 4)
    shirt_pts = [polar(t_top, 180 + lean, 64), polar(t_top, lean, 60),
                 polar(polar(hip, lean, 56), -90 + lean, 4), polar(polar(hip, 180 + lean, 62), -90 + lean, 4)]
    hem = []
    a, b = shirt_pts[2], shirt_pts[3]
    teeth = 9
    for k in range(teeth + 1):
        u = k / teeth
        x, y = lerp(a[0], b[0], u), lerp(a[1], b[1], u)
        hem.append((x, y + (16 if k % 2 else 0) + (6 if k % 3 == 0 else 0)))
    # rounded shoulders, a slight taper to the waist, then the torn hem
    up = lambda q, d: polar(q, -90 + lean, d)
    side = lambda q, d: polar(q, lean, d)
    ctrl = [side(up(hip, -12), -70), side(up(hip, torso_len * 0.55), -72), side(up(hip, torso_len - 6), -68),
            side(up(hip, torso_len + 6), -38), side(up(hip, torso_len - 4), -14), side(up(hip, torso_len - 4), 14),
            side(up(hip, torso_len + 6), 36), side(up(hip, torso_len - 6), 64), side(up(hip, torso_len * 0.55), 68),
            side(up(hip, -12), 66)]
    shirt_poly = R.spline(ctrl, closed=False, steps=8) + hem[::-1][::-1] if False else R.spline(ctrl, closed=False, steps=8)
    a2, b2 = ctrl[-1], ctrl[0]
    for k in range(teeth + 1):
        u = k / teeth
        x, y = lerp(a2[0], b2[0], u), lerp(a2[1], b2[1], u)
        shirt_poly.append((x, y + (18 if k % 2 else 0) + (7 if k % 3 == 0 else 0)))

    def shirt_detail(d, S):
        cx, cy = polar(hip, -90 + lean, torso_len * 0.55)
        cx -= 8
        # the cracked circle logo
        d.ellipse([(cx - 20) * S, (cy - 20) * S, (cx + 20) * S, (cy + 20) * S], outline=(70, 32, 48), width=int(5 * S))
        d.line([((cx - 6) * S, (cy - 24) * S), ((cx + 2) * S, (cy - 4) * S), ((cx - 4) * S, (cy + 4) * S),
                ((cx + 5) * S, (cy + 24) * S)], fill=(70, 32, 48), width=int(4 * S))
        # holes showing the dark underneath, frayed edges
        for hx, hy, r in ((cx + 30, cy - 26, 11), (cx - 26, cy + 26, 9)):
            pts = jag(R.ellipse_pts(hx, hy, r * 1.2, r * 0.8, n=12), 3, int(hx))
            d.polygon([(x * S, y * S) for x, y in pts], fill=VOID)
            d.line([(x * S, y * S) for x, y in pts + pts[:1]], fill=(186, 180, 196), width=int(2 * S))
        # dirt
        d.line([((cx + 20) * S, (cy + 30) * S), ((cx + 34) * S, (cy + 40) * S)], fill=(118, 112, 132), width=int(6 * S))
    c.part(c.mask(polys=[shirt_poly]), SHIRT, details=shirt_detail, shade=14, light=4)
    # neck
    c.part(c.mask(polys=[[polar(neck, 180, 14), polar(neck, 0, 14), (neck[0] + 14, neck[1] + 16), (neck[0] - 14, neck[1] + 16)]]),
           SKIN, shade=0, light=0, outline=3)

    # --- head: hair spikes behind, head, cap, face
    hx, hy = head_c
    ht = p["head"]
    rotp = lambda q: R.rot(q, ht, (hx, hy + 40))
    spikes = []
    # a big messy mop sticking out the back and top from under the cap, in two layers
    hair_back = []
    for k, (ang, ln, wd) in enumerate(((-58, 140, 20), (-36, 168, 20), (-16, 182, 19), (4, 178, 18), (22, 164, 17),
                                       (40, 142, 15), (58, 118, 13), (74, 100, 12), (-80, 120, 18))):
        base = (hx + 26, hy - 26)
        tip = (base[0] + math.cos(math.radians(ang)) * ln, base[1] + math.sin(math.radians(ang)) * ln * 0.85)
        l = (base[0] + math.cos(math.radians(ang - 90)) * wd * 2.4, base[1] + math.sin(math.radians(ang - 90)) * wd * 2.4)
        r = (base[0] + math.cos(math.radians(ang + 90)) * wd * 2.4, base[1] + math.sin(math.radians(ang + 90)) * wd * 2.4)
        # a slight curl at the tip
        mid = ((l[0] + tip[0]) / 2 + 6, (l[1] + tip[1]) / 2 - 6)
        hair_back.append([rotp(l), rotp(mid), rotp(tip), rotp(r)])
    c.part(c.mask(polys=hair_back), HAIR, shade=10)
    for k, (ang, ln, wd) in enumerate(((-26, 120, 12), (10, 130, 11), (44, 104, 10))):
        base = (hx + 40, hy - 10)
        tip = (base[0] + math.cos(math.radians(ang)) * ln, base[1] + math.sin(math.radians(ang)) * ln * 0.85)
        l = (base[0] + math.cos(math.radians(ang - 90)) * wd * 2.2, base[1] + math.sin(math.radians(ang - 90)) * wd * 2.2)
        r = (base[0] + math.cos(math.radians(ang + 90)) * wd * 2.2, base[1] + math.sin(math.radians(ang + 90)) * wd * 2.2)
        spikes.append([rotp(l), rotp(tip), rotp(r)])
    c.part(c.mask(polys=spikes), (150, 152, 230), shade=8)
    head_poly = [rotp(q) for q in R.spline([(hx - 104, hy - 12), (hx - 80, hy - 78), (hx + 10, hy - 98), (hx + 90, hy - 64),
                                            (hx + 102, hy + 10), (hx + 70, hy + 80), (hx - 12, hy + 100), (hx - 92, hy + 66)])]
    # a long pointed ear sweeping back
    ear = [rotp(q) for q in [(hx + 74, hy - 8), (hx + 140, hy - 58), (hx + 104, hy + 4), (hx + 86, hy + 34)]]
    c.part(c.mask(polys=[ear]), SKIN, shade=6, light=3)

    def face(d, S):
        sq = p["squint"]
        mo = p["mouth"]
        P = lambda q: (rotp(q)[0] * S, rotp(q)[1] * S)
        # the eyes sink into black shadow under the cap, with a ragged lower edge
        band = [(hx - 100, hy - 44), (hx + 40, hy - 50), (hx + 40, hy + 2)]
        for k in range(12, -1, -1):
            u = k / 12
            band.append((lerp(hx - 100, hx + 40, u), hy + 6 + (12 if k % 2 else 0) + 10 * math.sin(u * math.pi) - sq * 8))
        d.polygon([P(c.wob(*q)) for q in band], fill=VOID)
        # tiny white pinpoints, one bigger than the other
        for ex, ey, r in ((hx - 50, hy - 10 + sq * 4, 4.2), (hx + 2, hy - 14 + sq * 3, 3.0)):
            d.ellipse([P((ex - r, ey - r))[0], P((ex - r, ey - r))[1], P((ex + r, ey + r))[0], P((ex + r, ey + r))[1]], fill=GLOW)
        # a huge grin full of teeth, stretched almost ear to ear; it opens when he sings
        mx0, mx1, my = hx - 92, hx + 44, hy + 32
        top, bot = [], []
        n = 17
        for k in range(n):
            u = k / (n - 1)
            x = lerp(mx0, mx1, u)
            curve = math.sin(math.pi * u)
            yt = my + 4 * curve - 16 * (1 - curve) ** 1.5 - mo * 4
            top.append(c.wob(x, yt))
            bot.append(c.wob(x, yt + 18 * curve + 6 + mo * 30 * curve))
        d.polygon([P(q) for q in top + bot[::-1]], fill=GLOW)
        gap = [(q[0], (q[1] + r[1]) / 2 + mo * 2) for q, r in zip(top, bot)]
        if mo > 0.15:
            # open: dark gap between the rows of teeth
            g_top = [(q[0], q[1] + 9 + mo * 3) for q in top]
            g_bot = [(r[0], r[1] - 9 - mo * 3) for r in bot]
            d.polygon([P(q) for q in g_top + g_bot[::-1]], fill=VOID)
        else:
            d.line([P(q) for q in gap], fill=INK, width=int(3 * S))
        # lines between the teeth
        for k in range(1, n - 1):
            q, r = top[k], bot[k]
            d.line([P(q), P(((q[0] + r[0]) / 2, (q[1] + r[1]) / 2 - (4 if mo > 0.15 else 0)))], fill=INK, width=int(2.4 * S))
            d.line([P(((q[0] + r[0]) / 2, (q[1] + r[1]) / 2 + (4 if mo > 0.15 else 0))), P(r)], fill=INK, width=int(2.4 * S))
        d.line([P(q) for q in top + bot[::-1] + top[:1]], fill=INK, width=int(4 * S))
        # cheek creases at the ends of the grin
        for q, dd in ((top[0], -1), (top[-1], 1)):
            d.line([P(q), P((q[0] + dd * 8, q[1] - 10))], fill=INK, width=int(3 * S))
    c.part(c.mask(polys=[head_poly]), SKIN, details=face, shade=14, light=5)
    # jagged bangs hanging down over the forehead and one eye
    bangs = [rotp(q) for q in [(hx - 108, hy - 50), (hx - 122, hy + 14), (hx - 92, hy - 22), (hx - 86, hy + 20),
                               (hx - 62, hy - 26), (hx - 52, hy + 8), (hx - 32, hy - 32), (hx - 12, hy - 6),
                               (hx - 2, hy - 44), (hx + 26, hy - 24), (hx + 40, hy - 62), (hx - 60, hy - 76)]]
    c.part(c.mask(polys=[bangs]), HAIR, shade=6, light=5)

    # the cap, backwards, torn brim sticking out behind
    cap_poly = [rotp(q) for q in R.spline([(hx - 80, hy - 40), (hx - 50, hy - 96), (hx + 20, hy - 112), (hx + 84, hy - 80),
                                           (hx + 96, hy - 36), (hx + 20, hy - 54), (hx - 40, hy - 46)])]
    brim = [rotp(q) for q in jag([(hx + 70, hy - 66), (hx + 150, hy - 60), (hx + 158, hy - 42), (hx + 90, hy - 34)], 4, seed + 7)]

    def cap_detail(d, S):
        # front panel, a seam and a rip
        panel = [rotp(q) for q in [(hx - 80, hy - 40), (hx - 52, hy - 94), (hx - 10, hy - 104), (hx - 22, hy - 48)]]
        d.polygon([(x * S, y * S) for x, y in panel], fill=CAP_FRONT)
        d.line([(rotp(q)[0] * S, rotp(q)[1] * S) for q in [(hx - 10, hy - 104), (hx - 22, hy - 48)]], fill=(50, 14, 24), width=int(4 * S))
        rip = [rotp(q) for q in jag([(hx + 30, hy - 92), (hx + 48, hy - 80), (hx + 40, hy - 64), (hx + 24, hy - 72)], 3, seed + 3)]
        d.polygon([(x * S, y * S) for x, y in rip], fill=VOID)
    c.part(c.mask(polys=[brim]), CAP, shade=6, light=3)
    c.part(c.mask(polys=[cap_poly]), CAP, details=cap_detail, shade=10, light=5)

    # front arm and the bat in his fist
    if not behind:
        bat_layer(bat_ang)
    c.part(limb_mask(arm_f, 31), SLEEVE, shade=8)
    sl_end = polar(arm_f[0], p["arm_f"][0], 38)
    c.part(c.mask(polys=[jag(R.ellipse_pts((arm_f[0][0] + sl_end[0]) / 2, (arm_f[0][1] + sl_end[1]) / 2, 30, 24,
                                            p["arm_f"][0], n=14), 4, seed + 9)]), SHIRT, shade=10)
    fist = c.mask(circles=[(hand[0], hand[1], 23)])

    def knuckles(d, S):
        for k in range(3):
            q = (hand[0] - 8 + k * 8, hand[1] - 6)
            d.line([(q[0] * S, q[1] * S), ((q[0] + 2) * S, (q[1] + 8) * S)], fill=(70, 66, 96), width=int(3 * S))
    c.part(fist, SKIN, details=knuckles, shade=6, light=3)

    return c.image()


def distorted(img, seed):
    """A little distorted: a slight warp and, now and then, a torn row."""
    arr = np.asarray(img).astype(np.float32)
    Hh, Ww = arr.shape[:2]
    rng = np.random.default_rng(700 + seed)
    y = np.arange(Hh)
    dx = 1.4 * np.sin(2 * np.pi * y / 53 + seed * 0.7)
    if rng.random() < 0.45:
        y0 = int(rng.integers(40, Hh - 120))
        dx[y0:y0 + int(rng.integers(4, 12))] += rng.choice([-1, 1]) * rng.uniform(6, 12)
    cols = np.arange(Ww)[None, :]
    src = np.clip(np.round(cols - dx[:, None]).astype(int), 0, Ww - 1)
    out = np.take_along_axis(arr, src[..., None].repeat(4, axis=2), axis=1)
    return Image.fromarray(out.astype(np.uint8), "RGBA")


def render_frame(job):
    name, p, seed = job
    return name, distorted(draw(p, seed), seed)


def build(out_images, pack):
    """Draw every frame, pack bf-shadow.png/xml and the health icon."""
    import os
    from multiprocessing import Pool
    with Pool() as pool:
        frames = pool.map(render_frame, frame_list())
    sheet, xml = pack(frames, "bf-shadow")
    os.makedirs(os.path.join(out_images, "characters"), exist_ok=True)
    os.makedirs(os.path.join(out_images, "icons"), exist_ok=True)
    sheet.save(os.path.join(out_images, "characters", "bf-shadow.png"), optimize=True)
    with open(os.path.join(out_images, "characters", "bf-shadow.xml"), "w", encoding="utf-8") as f:
        f.write(xml)
    icon(dict(frames)["BF idle dance0000"]).save(os.path.join(out_images, "icons", "bf-shadow.png"))
    return sheet.size, len(frames)


# where his feet are once the sheet is mirrored to face the player
FEET_MIRRORED_X = W - CX


def icon(frame):
    """300x150 health icon: [normal | losing]."""
    a = np.asarray(frame)[..., 3]
    rows = np.where(a.max(1) > 128)[0]
    top = rows[0]
    head = frame.crop((CX - 190, max(0, top), CX + 150, max(0, top) + 300))
    head.thumbnail((150, 150), Image.LANCZOS)
    tile = Image.new("RGBA", (150, 150))
    tile.alpha_composite(head, ((150 - head.width) // 2, (150 - head.height) // 2))
    lose = np.asarray(tile).copy()
    rng = np.random.default_rng(3)
    for y in range(0, 150, 6):
        if rng.random() < 0.45:
            lose[y:y + 6] = np.roll(lose[y:y + 6], int(rng.integers(-14, 15)), axis=1)
    out = Image.new("RGBA", (300, 150))
    out.alpha_composite(tile, (0, 0))
    out.alpha_composite(Image.fromarray(lose, "RGBA"), (150, 0))
    return out
