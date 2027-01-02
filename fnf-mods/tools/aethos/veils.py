#!/usr/bin/env python3
"""The "Veils" background: a cracked giant toy piano in front of ruins. Built and rendered with Blender (pip package bpy).

veils.py OUTDIR [width] [samples]  ->  color.png (see-through sky) and lines.png (object/normal codes for the ink lines); veils_paint.py finishes it.
"""
import math
import os
import random
import sys

import bpy
from mathutils import Euler, Matrix, Vector, noise

OUT, WIDTH, SAMPLES = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 1000, int(sys.argv[3]) if len(sys.argv) > 3 else 24
R = random.Random(13)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def material(name, color, rough=.6, grain=.5, glow=None, clear=0., haze=True, scale=3.):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    n.clear()
    out, b = n.new("ShaderNodeOutputMaterial"), n.new("ShaderNodeBsdfPrincipled")
    tc, tx, ramp = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeTexNoise"), n.new("ShaderNodeMix")
    tx.inputs["Scale"].default_value, tx.inputs["Detail"].default_value, tx.inputs["Roughness"].default_value = scale, 9, .72
    l.new(tc.outputs["Object"], tx.inputs["Vector"])
    ramp.data_type = "RGBA"
    dark = [c * (1 - grain) for c in color]
    ramp.inputs[6].default_value, ramp.inputs[7].default_value = (*dark, 1), (*[min(1, c * (1 + grain)) for c in color], 1)
    l.new(tx.outputs[0], ramp.inputs[0])
    l.new(ramp.outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rough
    bump = n.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = .35
    l.new(tx.outputs[0], bump.inputs["Height"])
    l.new(bump.outputs[0], b.inputs["Normal"])
    if glow:
        b.inputs["Emission Color"].default_value, b.inputs["Emission Strength"].default_value = (*glow[:3], 1), glow[3]
    last = b.outputs[0]
    if clear:                                                     # clear in the middle, solid at the edges, like glass
        lw, tr, mx = n.new("ShaderNodeLayerWeight"), n.new("ShaderNodeBsdfTransparent"), n.new("ShaderNodeMixShader")
        mr = n.new("ShaderNodeMapRange")
        lw.inputs[0].default_value = .35
        mr.inputs[3].default_value, mr.inputs[4].default_value = 1 - clear, 1
        l.new(lw.outputs["Facing"], mr.inputs[0])
        l.new(mr.outputs[0], mx.inputs[0]); l.new(tr.outputs[0], mx.inputs[1]); l.new(last, mx.inputs[2])
        last = mx.outputs[0]
    if haze:                                                      # far things melt into the pink light
        cam, mr, em, mx = n.new("ShaderNodeCameraData"), n.new("ShaderNodeMapRange"), n.new("ShaderNodeEmission"), n.new("ShaderNodeMixShader")
        for i, v in ((1, 27), (2, 80), (3, 0), (4, .85)):
            mr.inputs[i].default_value = v
        em.inputs[0].default_value, em.inputs[1].default_value = (.80, .025, .30, 1), .9
        l.new(cam.outputs["View Distance"], mr.inputs[0]); l.new(mr.outputs[0], mx.inputs[0]); l.new(last, mx.inputs[1]); l.new(em.outputs[0], mx.inputs[2])
        last = mx.outputs[0]
    l.new(last, out.inputs[0])
    return m


M = dict(
    stone=material("stone", (.20, .030, .055), .8, .75), stone2=material("stone2", (.34, .020, .035), .8, .75), stone3=material("stone3", (.11, .020, .07), .8, .7),
    white=material("white key", (.62, .20, .34), .32, .35, scale=1.3), black=material("black key", (.018, .003, .012), .5, .4),
    wood=material("wood", (.42, .022, .05), .45, .65, scale=1.1), trim=material("trim", (.10, .012, .05), .4, .5),
    crystal=material("crystal", (.30, .07, .75), .15, .6, (.30, .03, .85, .22), scale=.8), strap=material("strap", (.05, .010, .012), .5, .6),
    glass=material("glass", (.95, .25, .55), .08, .2, (1, .12, .45, .25), clear=.90), flesh=material("tendril", (.15, .008, .014), .33, .6),
    frame=material("frame", (.75, .25, .04), .35, .6, (1, .25, .03, .10)), canvas=material("canvas", (.07, .01, .04), .7, .8, (1, .05, .45, .30)),
    floor=material("floor", (.50, .03, .22), .42, .5, scale=.35), light=material("crack light", (1, .2, .5), .5, 0, (1, .10, .42, 2.6), haze=False),
    yellow=material("pencil", (.95, .42, .03), .4, .2, (1, .30, .02, .9)), pink=material("rubber", (.9, .2, .35), .6, .2, (.9, .1, .3, .3)),
    wooden=material("pencil tip", (.85, .5, .3), .6, .2, (.8, .35, .2, .3)))


def mesh(name, verts, faces, mat, smooth=False, bevel=0.):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.materials.append(M[mat] if isinstance(mat, str) else mat)
    me.update()
    o = bpy.data.objects.new(name, me)
    scene.collection.objects.link(o)
    if smooth:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    if bevel:
        b = o.modifiers.new("b", "BEVEL")
        b.width, b.segments, b.limit_method = bevel, 2, "ANGLE"
    return o


FACES = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]


def box(c, size, mat, rot=(0, 0, 0), bevel=.03, rough=0.):
    m = Euler(rot).to_matrix()
    v = [Vector(c) + m @ Vector([(s + R.uniform(-rough, rough)) * d / 2 for s, d in zip((x, y, z), size)]) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
    return mesh("box", v, FACES, mat, bevel=bevel)


def tube(points, r0, r1, mat="flesh", sides=7):
    """A smooth, tapering tendril through the points."""
    cu = bpy.data.curves.new("t", "CURVE")
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution, cu.resolution_u, cu.use_fill_caps = "3D", 1, 5, 12, True
    sp = cu.splines.new("BEZIER")
    sp.bezier_points.add(len(points) - 1)
    for i, (b, p) in enumerate(zip(sp.bezier_points, points)):
        b.co, b.handle_left_type, b.handle_right_type = p, "AUTO", "AUTO"
        b.radius = r0 + (r1 - r0) * i / (len(points) - 1)
    o = bpy.data.objects.new("t", cu)
    cu.materials.append(M[mat])
    scene.collection.objects.link(o)


def spike(base, tip, r, curve, straps=(), mat="crystal", sides=6, steps=14):
    """A curved, cut crystal horn wrapped in dark straps."""
    base, tip, curve = Vector(base), Vector(tip), Vector(curve)
    def ring(t, grow=1.):
        p = base.lerp(tip, t) + curve * math.sin(t * math.pi) * .5
        q = base.lerp(tip, t + .01) + curve * math.sin((t + .01) * math.pi) * .5
        rot = Vector((0, 0, 1)).rotation_difference((q - p).normalized())
        rad = r * (1 - t) ** .8 * (1 + .12 * math.sin(t * 9)) * grow
        return [p + rot @ Vector((math.cos(a) * rad, math.sin(a) * rad, 0)) for a in (k * math.tau / sides + .3 for k in range(sides))]
    def skin(ts, m, grow=1.):
        v = [x for t in ts for x in ring(t, grow)]
        f = [(i * sides + k, i * sides + (k + 1) % sides, (i + 1) * sides + (k + 1) % sides, (i + 1) * sides + k) for i in range(len(ts) - 1) for k in range(sides)]
        f += [tuple(range(sides))[::-1], tuple((len(ts) - 1) * sides + k for k in range(sides))]
        mesh("spike", v, f, m)
    skin([i / steps * .995 for i in range(steps + 1)], mat)
    for t in straps:
        skin([t, t + .025, t + .05, t + .075], "strap", 1.10)


# ---- the stage: a giant toy piano, bent like a smile upside down
def bend(x, y, z):
    return Vector((x, y + .020 * x * x, z - .0135 * x * x))


def bent_box(x0, x1, y0, y1, z0, z1, mat, bevel=.03, n=1, top=0.):
    v, f = [], []
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n
        v += [bend(x, y0, z0), bend(x, y1, z0), bend(x, y1, z1), bend(x, y0 + top, z1)]
    for i in range(n):
        a, b = i * 4, i * 4 + 4
        f += [(a + k, b + k, b + (k + 1) % 4, a + (k + 1) % 4) for k in range(4)]
    f += [(3, 2, 1, 0), tuple(n * 4 + k for k in range(4))]
    return mesh("stage", v, f, mat, bevel=bevel)


KW, NK = 1.22, 17
for k in range(NK):                                               # white keys, a few pushed down or cracked loose
    x = (k - NK / 2) * KW
    dz = -.13 if k in (3, 12) else R.uniform(-.02, .02)
    bent_box(x + .025, x + KW - .025, -5.3 + (R.uniform(0, .25) if k in (1, 6, 14) else 0), -1.3, -.35, dz, "white", .045, 2)
    if (k + 2) % 7 not in (2, 6):                                 # black keys: two, then three
        bent_box(x + KW - .33, x + KW + .33, -3.9, -1.3, -.2, .2, "black", .05, 2, .16)
HALF = NK * KW / 2
bent_box(-HALF - .5, HALF + .5, -5.55, -1.0, -.75, -.36, "trim", .05, 60)
for s in (-1, 1):
    bent_box(s * (HALF + .28) - .28, s * (HALF + .28) + .28, -5.6, -.9, -.9, .32, "trim", .1, 3)
# the front board bulges out, then tucks under
prof = [(-5.50, -.70), (-5.78, -.95), (-5.92, -1.5), (-5.86, -2.1), (-5.55, -2.65), (-4.9, -3.05), (-3.6, -3.25), (-1.0, -3.1), (-1.0, -.7)]
N = 90
v = [bend((i / N * 2 - 1) * (HALF + .5), y, z * (1 - .32 * abs(i / N * 2 - 1) ** 3) - .22 * abs(i / N * 2 - 1) ** 3) for i in range(N + 1) for y, z in prof]
P = len(prof)
mesh("board", v, [(i * P + k, (i + 1) * P + k, (i + 1) * P + (k + 1) % P, i * P + (k + 1) % P) for i in range(N) for k in range(P)] + [tuple(range(P))[::-1], tuple(N * P + k for k in range(P))], "wood", bevel=.03)


def on_board(x, t, out=.03):
    """A point on the front board: t runs from its top edge (0) to its belly's end (1)."""
    a = t * 4
    i = min(3, int(a))
    (y0, z0), (y1, z1) = prof[i], prof[i + 1]
    y, z, e = y0 + (y1 - y0) * (a - i), z0 + (z1 - z0) * (a - i), abs(x / (HALF + .5)) ** 3
    return bend(x, y - out, z * (1 - .32 * e) - .22 * e)


def strip(mid, width, mat, out=.035):
    """A flat jagged shape along the board: mid = [(x, t)], width = list in t."""
    up, lo = [on_board(x, t - w, out) for (x, t), w in zip(mid, width)], [on_board(x, t + w, out) for (x, t), w in zip(mid, width)]
    n = len(mid)
    mesh("strip", up + lo, [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)], mat)


# a torn grin across the board, with light coming out
def grin(mat, grow, out):
    up, lo, n, q = [], [], 46, random.Random(5)
    for i in range(n + 1):
        f = i / n
        open_, mid = math.sin(f * math.pi) ** .6, .17 + .43 * math.sin(f * math.pi) ** .9
        a, b = (q.uniform(.55, 1.5) if i % 2 else q.uniform(-.1, .3)), (q.uniform(-.1, .3) if i % 2 else q.uniform(.55, 1.5))
        x = -7.6 + 15.2 * f + q.uniform(-.13, .13) * (0 < i < n)
        up.append(on_board(x, mid - (.145 * a * open_ + .006) - grow, out))
        lo.append(on_board(x, mid + (.145 * b * open_ + .006) + grow, out))
    mesh("grin", up + lo, [(i, i + 1, n + 2 + i, n + 1 + i) for i in range(n)], mat, True)
grin("strap", .030, .05)
grin("light", 0, .09)
for s in (-1, 1):                                                 # cracks running off it
    for x, t, dx, dt in ((7.5, .17, .5, -.03), (7.3, .2, .35, .09), (5.0, .30, .25, -.055), (2.2, .40, -.2, -.07), (5.6, .62, .3, .06), (3.2, .78, -.15, .04)):
        q = [(s * (x + dx * j + R.uniform(-.12, .12)), min(.97, max(.03, t + dt * j + R.uniform(-.02, .02)))) for j in range(5)]
        strip(q, [.020, .016, .012, .007, .002], "light" if t < .33 else "strap", .07)
for k in range(-7, 8):                                            # round toy buttons along the top, some dead
    c, lit = on_board(k * 1.13, .10, .02), k in (-6, 1, 5)
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=.17, depth=.12, location=c, rotation=(math.radians(62), 0, math.atan(.04 * k * 1.13)))
    bpy.context.object.data.materials.append(M["light" if lit else "trim"])

# ---- crystal horns growing around the stage
for s in (-1, 1):
    o = 0 if s < 0 else .5
    spike((s * 8.3, 1.2, -2.2), (s * (5.4 - o), 1.5, 7.6 - o * 2.2), 1.35, (s * 4.4, 0, 0), (.24, .44, .62))
    spike((s * 10.2, -1.0, -2.4), (s * 11.3, -1.5, 3.4 + o), .95, (s * -2.2, 0, 0), (.35,))
    spike((s * 6.3, 2.2, -2.4), (s * 5.2, 2.0, 2.4 + o), .65, (s * 1.7, 0, 0), (.4,))
    spike((s * 11.0, -2.5, -2.6), (s * 14.2, -3.2, 1.3), .62, (0, 0, -1.2), (.3,))
    for i in range(7):
        x, y = s * R.uniform(4.0, 9), R.uniform(8, 26)
        h = R.uniform(1.2, 3.4)
        spike((x, y, -3.3), (x + R.uniform(-1.2, 1.2), y, -3 + h), h * .17, (R.uniform(-.8, .8), 0, 0), (.3,) if i % 2 else ())

# ---- the ruins: heaps of broken house blocks with crooked picture frames
mesh("floor", [(-90, -4, -3.3), (90, -4, -3.3), (90, 120, -3.3), (-90, 120, -3.3)], [(0, 1, 2, 3)], "floor")
def picture(c, w, h, rot):
    m = Matrix.Translation(c) @ Euler(rot).to_matrix().to_4x4()
    for dx, dz, a, b in ((0, h / 2, w + .36, .36), (0, -h / 2, w + .36, .36), (-w / 2, 0, .36, h), (w / 2, 0, .36, h)):
        box(m @ Vector((dx, 0, dz)), (a, .34, b), "frame", rot, .06)
    box(m @ Vector((0, .05, 0)), (w, .1, h), "canvas", rot, 0)


for s in (-1, 1):
    for layer in range(5):
        y = 7 + layer * 5
        inner = 5.2 + layer * .25
        x = inner
        while x < 27:
            w = R.uniform(1.7, 3.3)
            top = 1.2 + 4.3 * min(1, (x - inner) / 7) + R.uniform(-.9, 1.1) + layer * .55
            z = -3.3
            while z < top:
                h = R.uniform(1.1, 2.3)
                lean = .10 + .05 * (z + 3)
                box((s * (x + w / 2) + R.uniform(-.25, .25), y + R.uniform(-.8, .8), z + h / 2), (w * 1.02, R.uniform(1.8, 3), h * 1.02), R.choice(("stone", "stone", "stone2", "stone3")),
                    (R.uniform(-.09, .09), R.uniform(-lean, lean), R.uniform(-.3, .3)), .07, .09)
                z += h * .94
            x += w * .93
    # a broken tower that curls over the gap
    for i in range(9):
        a = i / 8
        box((s * (8.6 - 3.0 * a ** 2.2), 16, .6 + i * 1.18 - 1.1 * a ** 3), (3.0 - 1.1 * a, 2.6 - .8 * a, 1.45), ("stone2", "stone", "stone3")[i % 3], (0, -s * .95 * a ** 1.6, R.uniform(-.12, .12)), .08, .07)
    picture((s * 9.3, 3.0, 4.2), 2.0, 2.7, (-.10, s * .24, s * .30))
    picture((s * 13.4, 2.6, 2.6), 2.7, 2.0, (-.12, -s * .32, s * .35))
    picture((s * 6.9, 4.0, 1.5), 1.6, 2.1, (-.05, s * -.16, s * .2))
    picture((s * 11.9, 2.0, .2), 2.2, 1.6, (-.25, s * .5, s * .3))
for i in range(60):                                               # rubble, on the floor and floating
    x, y = R.choice((-1, 1)) * R.uniform(1.8, 9), R.uniform(5, 30)
    e = R.uniform(.1, .42)
    box((x, y, -3.2 + e / 3 if i % 3 else R.uniform(-1, 8)), (e, e, e * R.uniform(.5, 1.6)), R.choice(("stone2", "crystal", "stone")), [R.uniform(0, 3) for _ in range(3)], .02, .25)

# ---- the middle: a floating crystal with a snapped pencil inside, hung in tendrils
C = Vector((0, 7.5, 3.1))
prof2 = [(0, 3.3), (1.15, 1.55), (1.3, -.9), (0, -2.9)]
v = [C + Vector((0, 0, 3.3))] + [C + Vector((math.cos(a) * r, math.sin(a) * r, z)) for r, z in prof2[1:3] for a in (k * math.tau / 6 + .25 for k in range(6))] + [C + Vector((0, 0, -2.9))]
mesh("glass", v, [(0, 1 + k, 1 + (k + 1) % 6) for k in range(6)] + [(1 + k, 7 + k, 7 + (k + 1) % 6, 1 + (k + 1) % 6) for k in range(6)] + [(13, 7 + (k + 1) % 6, 7 + k) for k in range(6)], "glass")
def pencil(c, rot, length, parts):
    m = Matrix.Translation(c) @ Euler(rot).to_matrix().to_4x4()
    for z, r0, r1, h, mat in parts:
        bpy.ops.mesh.primitive_cone_add(vertices=6 if mat == "yellow" else 18, radius1=r0, radius2=r1, depth=h, location=(0, 0, 0))
        o = bpy.context.object
        o.data.materials.append(M[mat])
        o.matrix_world = m @ Matrix.Translation((0, 0, z))
pencil(C + Vector((.16, 0, .95)), (0, .30, 0), 2, [(0, .27, .27, 1.5, "yellow"), (.84, .28, .28, .22, "trim"), (1.06, .26, .22, .28, "pink"), (-.80, .05, .27, .18, "wooden")])
pencil(C + Vector((-.20, 0, -.85)), (0, -.22, 0), 2, [(.2, .27, .27, 1.2, "yellow"), (-.66, .06, .27, .55, "wooden"), (-1.0, .0, .06, .16, "strap"), (.88, .27, .04, .18, "wooden")])

# ---- tendrils holding everything
def sag(a, b, drop, wob, n=6):
    a, b = Vector(a), Vector(b)
    return [a.lerp(b, i / n) + Vector((R.uniform(-wob, wob), R.uniform(-wob, wob) * .4, -drop * math.sin(i / n * math.pi) + R.uniform(-wob, wob))) * (0 < i < n) for i in range(n + 1)]
for s in (-1, 1):
    tube(sag((s * .42, 7.2, 1.05), (s * 2.9, 4.8, -3.3), -.6, .22), .15, .30)
    tube(sag((s * .9, 7.1, 2.2), (s * 7.2, 3.2, 3.3), 1.3, .18), .06, .17)
    for a, b, d, r in (((6.9, 1.2, 3.6), (17.5, -1.5, -.6), 1.3, .17), ((7.6, 1.0, 1.2), (17, -3, -2.6), .9, .20), ((7.3, 1.1, 4.6), (18, 2, 6.2), 2.2, .12), ((10.4, -1.2, .5), (16, -4.5, -4.2), .5, .17),
                       ((9.6, -2.6, -2.0), (14.5, -6.0, -3.4), .5, .28), ((7.0, -4.6, -3.0), (11.5, -7.2, -5.4), .1, .26), ((3.6, -4.9, -3.1), (4.6, -5.6, -7.5), .0, .30)):
        p = sag((s * a[0], a[1], a[2]), (s * b[0], b[1], b[2]), d, .28)
        tube(p, r, r * 1.5)
        for q in (2, 3, 4):                                       # thin branches
            e = p[q] + Vector((s * R.uniform(.4, 2.6), R.uniform(-1, .5), R.uniform(-3.0, -1.0)))
            tube(sag(p[q], e, .15, .15, 4), r * .55, r * .12)

# ---- the veils: torn see-through curtains
def veil_material():
    m = bpy.data.materials.new("veil")
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    n.clear()
    out, tr, em, df, ad, mx = (n.new(x) for x in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfTransparent", "ShaderNodeEmission", "ShaderNodeBsdfTranslucent", "ShaderNodeAddShader", "ShaderNodeMixShader"))
    em.inputs[0].default_value, em.inputs[1].default_value, df.inputs[0].default_value = (.80, .03, .34, 1), .16, (.62, .05, .25, 1)
    at = n.new("ShaderNodeVertexColor")
    at.layer_name = "a"
    l.new(em.outputs[0], ad.inputs[0]); l.new(df.outputs[0], ad.inputs[1]); l.new(at.outputs[0], mx.inputs[0]); l.new(tr.outputs[0], mx.inputs[1]); l.new(ad.outputs[0], mx.inputs[2]); l.new(mx.outputs[0], out.inputs[0])
    return m


VEIL = veil_material()
def veil(top0, top1, length, swing, seed, folds=6, nu=150, nv=110):
    a, b, v, col = Vector(top0), Vector(top1), [], []
    for j in range(nv + 1):
        for i in range(nu + 1):
            u, t = i / nu, j / nv
            fold = math.sin(u * folds * math.tau + 2 * noise.noise((u * 3, t * 1.5, seed))) * (.22 + .25 * t)
            swell = noise.noise((u * 1.7, t * 1.6, seed + 9)) * 1.1 * t
            v.append(a.lerp(b, u) + Vector((swing * t ** 1.6 + swell * .5 + fold * .25, fold + swell, -length * t - .8 * math.sin(u * math.pi))))
            rag = noise.noise((u * 7, seed, 0)) * .16 + noise.noise((u * 26, seed, 3)) * .10 + .80
            hole = noise.fractal((u * 5, t * 7, seed * 3), 1, 2, 4)
            edge = min(1, max(0, (rag - t) * 26))
            col.append(0 if hole > .62 - .35 * t else edge * (.24 + .60 * (.5 + .5 * math.sin(u * folds * math.tau + 2 * noise.noise((u * 3, t * 1.5, seed)) + 1.1)) ** 2))
    o = mesh("veil", v, [(j * (nu + 1) + i, j * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i) for j in range(nv) for i in range(nu)], VEIL, True)
    layer = o.data.color_attributes.new("a", "FLOAT_COLOR", "POINT")
    layer.data.foreach_set("color", [q for c in col for q in (c, c, c, 1)])
    o["veil"] = 1


veil((-20, 1.0, 15), (-7.4, 2.6, 13.6), 11.5, -3.4, 1.0)
veil((7.8, 2.6, 13.8), (20, 1.0, 15), 10.2, 3.4, 5.0)
veil((-9.5, 20.0, 19), (-3.4, 22, 19.5), 10.5, -2.4, 8.0, 4)
veil((3.9, 22.0, 19.5), (9.8, 20, 19), 9.0, 2.6, 12.0, 4)

# ---- light: a huge glow behind, a little red from the front
def area(loc, target, size, power, color):
    d = bpy.data.lights.new("l", "AREA")
    d.size, d.energy, d.color = size, power, color
    o = bpy.data.objects.new("l", d)
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    o.visible_camera = False
    scene.collection.objects.link(o)


area((0, 95, 26), (0, 0, -1), 46, 118000, (1, .22, .62))
area((0, 12, 13), (0, -3, 0), 6, 1100, (1, .20, .58))
for s in (-1, 1):                                                 # from the gap onto the inner sides of the ruins
    area((0, 9, 5), (s * 9, 7, 2), 4, 1500, (1, .08, .55))
    area((s * 2, 14, 9), (s * 9, 14, 3), 4, 1700, (1, .12, .70))
area((-15, -12, 6), (-4, 0, -1), 6, 620, (1, .05, .06))
area((15, -12, 6), (4, 0, -1), 6, 620, (1, .05, .06))
area((0, -13, -2), (0, -4, -2), 6, 260, (1, .05, .22))
area((0, 2, -2.6), (0, 6, 0), 8, 500, (.5, .05, 1))
w = bpy.data.worlds.new("w")
scene.world = w
w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value, w.node_tree.nodes["Background"].inputs[1].default_value = (.35, .03, .22, 1), .22

cam = bpy.data.cameras.new("c")
cam.lens, cam.sensor_width = 27, 36
co = bpy.data.objects.new("c", cam)
co.location = (0, -21, 3.7)
co.rotation_euler = (math.radians(87.2), 0, 0)
scene.collection.objects.link(co)
scene.camera = co

r = scene.render
r.engine, r.film_transparent = "CYCLES", True
r.resolution_x, r.resolution_y = WIDTH, round(WIDTH * 1191 / 2000)
cy = scene.cycles
cy.samples, cy.use_denoising, cy.max_bounces, cy.transparent_max_bounces, cy.diffuse_bounces = SAMPLES, True, 4, 12, 2
cy.sample_clamp_indirect = 3
r.image_settings.file_format, r.image_settings.color_mode, r.image_settings.color_depth = "PNG", "RGBA", "16"
scene.view_settings.view_transform = "Standard"
r.filepath = os.path.join(OUT, "color.png")
bpy.ops.render.render(write_still=True)

# second picture: what each pixel belongs to and which way it faces, so the ink lines can be found
ink = bpy.data.materials.new("ink")
ink.use_nodes = True
n, l = ink.node_tree.nodes, ink.node_tree.links
n.clear()
oi, ge, sx, cb, em, out = (n.new(x) for x in ("ShaderNodeObjectInfo", "ShaderNodeNewGeometry", "ShaderNodeSeparateXYZ", "ShaderNodeCombineXYZ", "ShaderNodeEmission", "ShaderNodeOutputMaterial"))
l.new(ge.outputs["Normal"], sx.inputs[0])
for i, src in enumerate((oi.outputs["Random"], sx.outputs[0], sx.outputs[2])):
    if i:
        q = n.new("ShaderNodeMath")
        q.operation = "MULTIPLY_ADD"
        q.inputs[1].default_value = q.inputs[2].default_value = .5
        l.new(src, q.inputs[0])
        src = q.outputs[0]
    l.new(src, cb.inputs[i])
l.new(cb.outputs[0], em.inputs[0]); l.new(em.outputs[0], out.inputs[0])
for o in scene.objects:
    if o.get("veil"):
        o.hide_render = True
    elif o.type == "CURVE":
        pass
    for m in o.modifiers:
        m.show_render = False
bpy.context.view_layer.material_override = ink
cy.samples, cy.use_denoising, cy.pixel_filter_type = 1, False, "BOX"
cy.filter_width = .01
r.resolution_x, r.resolution_y = r.resolution_x * 2, r.resolution_y * 2
scene.view_settings.view_transform = "Raw"
r.filepath = os.path.join(OUT, "lines.png")
bpy.ops.render.render(write_still=True)
