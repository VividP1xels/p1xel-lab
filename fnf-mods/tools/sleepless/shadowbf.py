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

SKIN = (104, 98, 134)
HAIR = (30, 40, 60)
CAP = (96, 28, 44)
CAP_FRONT = (128, 120, 140)
SHIRT = (150, 144, 162)
SHORTS = (32, 36, 76)
SHOE = (84, 24, 38)
SOLE = (150, 146, 168)
WOOD = (122, 86, 62)
VOID = (12, 10, 20)
GLOW = (190, 226, 255)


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
    c = Canvas(W, H)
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

    # --- back to front
    # back leg + shoe
    c.part(limb_mask(leg_b, 30), SKIN, shade=7, light=0)
    shoe(foot_b, False, 1)
    # back arm
    c.part(limb_mask(arm_b, 28), SKIN, shade=7, light=2)
    c.part(limb_mask(arm_b[:2] + [polar(arm_b[0], p["arm_b"][0], 34)], 40)[None] if False else
           c.mask(lines=[([arm_b[0], polar(arm_b[0], p["arm_b"][0], 36)], 40)]), SHIRT, shade=8, light=2)
    c.part(c.mask(circles=[(arm_b[2][0], arm_b[2][1], 20)]), SKIN, shade=5, light=2)

    behind = -90 < bat_ang < 20          # pointing up/back: behind the body
    if p["smear"] is not None:
        a0 = p["smear"]
        for k in range(1, 5):
            bat_layer(a0 + (bat_ang - a0) * k / 5, 0.1 + 0.05 * k)
    if behind:
        bat_layer(bat_ang)

    # shorts (ripped) and front leg
    sx0, sx1 = hip[0] - 62, hip[0] + 62
    sy0, sy1 = hip[1] - 16, hip[1] + 82
    # two legs with a gap between them
    shorts_poly = jag([(sx0 + 6, sy0), (sx1 - 4, sy0), (sx1 + 10, sy1), (hip[0] + 12, sy1 + 2),
                       (hip[0] + 2, sy0 + 46), (hip[0] - 8, sy1 + 2), (sx0 - 12, sy1)], 2, seed)

    def shorts_detail(d, S):
        # a tear on one leg and a frayed cuff
        tx, ty = sx1 - 30, sy1 - 22
        d.polygon([((tx - 10) * S, (ty - 8) * S), ((tx + 4) * S, (ty - 14) * S), ((tx + 12) * S, (ty + 2) * S),
                   ((tx + 2) * S, (ty + 10) * S), ((tx - 8) * S, (ty + 6) * S)], fill=SKIN)
        for k in range(6):
            fx = sx0 + 4 + k * 9
            d.polygon([((fx) * S, (sy1 - 2) * S), ((fx + 4) * S, (sy1 + 7) * S), ((fx + 8) * S, (sy1 - 2) * S)], fill=SHORTS)
    c.part(limb_mask(leg_f, 31), SKIN, shade=7, light=2)
    shoe(foot_f, False, 2)
    c.part(c.mask(polys=[shorts_poly]), SHORTS, details=shorts_detail, shade=10, light=4)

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
    ctrl = [side(up(hip, 10), -60), side(up(hip, torso_len * 0.55), -66), side(up(hip, torso_len - 6), -62),
            side(up(hip, torso_len + 6), -36), side(up(hip, torso_len + 2), -12), side(up(hip, torso_len + 2), 12),
            side(up(hip, torso_len + 6), 34), side(up(hip, torso_len - 6), 58), side(up(hip, torso_len * 0.55), 60),
            side(up(hip, 10), 56)]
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
    # spikes out the back and top from under the cap
    for k, (ang, ln, wd) in enumerate(((-20, 150, 18), (-2, 158, 16), (16, 146, 15), (32, 128, 13), (-40, 136, 16),
                                       (48, 112, 12))):
        base = (hx + 40, hy - 30)
        tip = (hx + math.cos(math.radians(ang)) * ln, hy - 40 + math.sin(math.radians(ang)) * ln * 0.8)
        l = (base[0] + math.cos(math.radians(ang - 90)) * wd * 2.2, base[1] + math.sin(math.radians(ang - 90)) * wd * 2.2)
        r = (base[0] + math.cos(math.radians(ang + 90)) * wd * 2.2, base[1] + math.sin(math.radians(ang + 90)) * wd * 2.2)
        spikes.append([rotp(l), rotp(tip), rotp(r)])
    c.part(c.mask(polys=spikes), HAIR, shade=8, light=5)
    head_poly = [rotp(q) for q in R.spline([(hx - 92, hy - 10), (hx - 70, hy - 70), (hx + 10, hy - 88), (hx + 80, hy - 58),
                                            (hx + 92, hy + 10), (hx + 62, hy + 74), (hx - 10, hy + 92), (hx - 80, hy + 60)])]
    ear = [rotp(q) for q in [(hx + 70, hy - 4), (hx + 104, hy - 40), (hx + 96, hy + 14), (hx + 74, hy + 30)]]
    c.part(c.mask(polys=[ear]), SKIN, shade=6, light=3)

    def face(d, S):
        sq = p["squint"]
        mo = p["mouth"]
        # glowing slit eyes, uneven: the front one bigger
        e1 = [rotp(q) for q in [(hx - 64, hy - 10 + sq * 8), (hx - 28, hy - 26), (hx - 22, hy - 2), (hx - 56, hy + 6)]]
        e2 = [rotp(q) for q in [(hx + 4, hy - 24), (hx + 32, hy - 18 + sq * 6), (hx + 26, hy + 2), (hx + 2, hy - 4)]]
        for e in (e1, e2):
            d.polygon([(x * S, y * S) for x, y in e], fill=(10, 8, 16))
            inner = [((x + sum(q[0] for q in e) / 4) / 2, (y + sum(q[1] for q in e) / 4) / 2) for x, y in e]
            d.polygon([(x * S, y * S) for x, y in inner], fill=GLOW)
        # brows: hard angry slashes
        d.line([(rotp((hx - 70, hy - 34))[0] * S, rotp((hx - 70, hy - 34))[1] * S),
                (rotp((hx - 18, hy - 40))[0] * S, rotp((hx - 18, hy - 40))[1] * S)], fill=(12, 10, 18), width=int(7 * S))
        # the grin: jagged, glowing teeth; opens when he sings
        mx0, mx1, my = hx - 78, hx + 20, hy + 34
        top, bot = [], []
        for k in range(11):
            u = k / 10
            x = lerp(mx0, mx1, u)
            curve = math.sin(math.pi * u)
            yt = my + 8 * curve - 10 * (1 - curve) - mo * 6
            yb = yt + 10 + mo * 34 * curve
            top.append(rotp((x, yt)))
            bot.append(rotp((x, yb)))
        d.polygon([(x * S, y * S) for x, y in top + bot[::-1]], fill=(8, 6, 14))
        teeth_top = []
        for k in range(len(top) - 1):
            a0, a1 = top[k], top[k + 1]
            teeth_top += [a0, ((a0[0] + a1[0]) / 2, (a0[1] + a1[1]) / 2 + 9 + mo * 4)]
        teeth_top.append(top[-1])
        d.polygon([(x * S, y * S) for x, y in teeth_top + top[::-1]], fill=GLOW)
        if mo > 0.3:
            tb = []
            for k in range(len(bot) - 1):
                a0, a1 = bot[k], bot[k + 1]
                tb += [a0, ((a0[0] + a1[0]) / 2, (a0[1] + a1[1]) / 2 - 7)]
            tb.append(bot[-1])
            d.polygon([(x * S, y * S) for x, y in tb + bot[::-1]], fill=GLOW)
        # a crack running down from the eye
        d.line([(rotp(q)[0] * S, rotp(q)[1] * S) for q in [(hx - 40, hy + 6), (hx - 46, hy + 22), (hx - 38, hy + 30)]],
               fill=(40, 34, 60), width=int(3 * S))
    c.part(c.mask(polys=[head_poly]), SKIN, details=face, shade=14, light=5)
    # jagged bangs hanging down over the forehead and one eye
    bangs = [rotp(q) for q in [(hx - 96, hy - 44), (hx - 104, hy + 2), (hx - 82, hy - 24), (hx - 76, hy + 10),
                               (hx - 58, hy - 28), (hx - 44, hy - 2), (hx - 30, hy - 34), (hx - 6, hy - 18),
                               (hx + 6, hy - 46), (hx + 30, hy - 32), (hx + 34, hy - 60), (hx - 60, hy - 66)]]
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
    c.part(limb_mask(arm_f, 29), SKIN, shade=7, light=3)
    c.part(c.mask(lines=[([arm_f[0], polar(arm_f[0], p["arm_f"][0], 38)], 42)]), SHIRT, shade=8, light=3)
    fist = c.mask(circles=[(hand[0], hand[1], 23)])

    def knuckles(d, S):
        for k in range(3):
            q = (hand[0] - 8 + k * 8, hand[1] - 6)
            d.line([(q[0] * S, q[1] * S), ((q[0] + 2) * S, (q[1] + 8) * S)], fill=(70, 66, 96), width=int(3 * S))
    c.part(fist, SKIN, details=knuckles, shade=6, light=3)

    # the glow from the eyes and teeth bleeding out a little
    img = c.image()
    a = np.asarray(img).astype(np.float32)
    bright = (a[..., 2] > 225) & (a[..., 0] > 160) & (a[..., 3] > 200)
    from scipy import ndimage
    bloom = ndimage.gaussian_filter(bright.astype(np.float32), 6) * 0.8
    rgb = a[..., :3] + np.array(GLOW, np.float32) * bloom[..., None]
    al = np.maximum(a[..., 3], bloom * 200)
    return Image.fromarray(np.dstack([np.clip(rgb, 0, 255), np.clip(al, 0, 255)]).astype(np.uint8), "RGBA")


def distorted(img, seed):
    """A little distorted: slow warp, a glitch tear or two, red/blue fringe."""
    import shadowsprite
    arr = np.asarray(img).astype(np.float32) / 255
    out = shadowsprite.distort(arr, seed)
    return Image.fromarray((np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA")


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
