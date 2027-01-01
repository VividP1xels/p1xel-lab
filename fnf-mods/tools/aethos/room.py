"""Renders the SML House living room in Blender (Cycles) for the stage.

Furniture: CC0 models from mint.gg/free-3d-models, downloaded into aethos-private/models.
Everything else (walls, floor, rug, window, door, pictures) is built here.
Run with a Python that has the bpy wheel:  python room.py <night|red> <percent> <samples> <out.png>
The picture is 2600x1500 stage pixels, left/top corner at (-660, -420), puppets' feet at y = 862.
"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

LOOK, PCT, SPP, OUT = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
MODELS = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "aethos-private", "models")
RED = LOOK == "red"
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
WALL, SIDE, TOP = 2.6, 4.25, 2.75
rng = np.random.default_rng(4)


# ------------------------------------------------------------------ materials
def mat(name, color=(.8, .8, .8), rough=.5, metal=0., emit=None, power=0.):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = power
    return m


class Nodes:
    """Short-hand for wiring shader nodes."""

    def __init__(self, m):
        self.t = m.node_tree
        self.b = self.t.nodes["Principled BSDF"]
        self.co = self.t.nodes.new("ShaderNodeTexCoord").outputs["Object"]

    def add(self, kind, ins=None, **attrs):
        n = self.t.nodes.new("ShaderNode" + kind)
        for k, v in attrs.items():
            setattr(n, k, v)
        for k, v in (ins or {}).items():
            if isinstance(v, bpy.types.NodeSocket):
                self.t.links.new(v, n.inputs[k])
            else:
                n.inputs[k].default_value = v
        return n

    def scaled(self, x, y, z):
        return self.add("Mapping", {"Vector": self.co, "Scale": (x, y, z)}).outputs[0]

    def noise(self, vec, scale, detail=6., rough=.6):
        return self.add("TexNoise", {"Vector": vec, "Scale": scale, "Detail": detail, "Roughness": rough}).outputs["Fac"]

    def ramp(self, fac, stops):
        n = self.add("ValToRGB", {"Fac": fac})
        e = n.color_ramp.elements
        while len(e) < len(stops):
            e.new(.5)
        for q, (p, c) in zip(e, stops):
            q.position, q.color = p, (*c, 1) if len(c) == 3 else c
        return n.outputs["Color"]

    def mix(self, fac, a, b, blend="MIX"):
        n = self.add("Mix", data_type="RGBA", blend_type=blend)
        for i, v in ((0, fac), (6, a), (7, b)):
            if isinstance(v, bpy.types.NodeSocket):
                self.t.links.new(v, n.inputs[i])
            else:
                n.inputs[i].default_value = v if i == 0 else (*v, 1)
        return n.outputs[2]

    def bump(self, height, strength, dist, normal=None):
        ins = {"Height": height, "Strength": strength, "Distance": dist}
        if normal:
            ins["Normal"] = normal
        return self.add("Bump", ins).outputs[0]

    def set(self, **kw):
        for k, v in kw.items():
            self.t.links.new(v, self.b.inputs[k.replace("_", " ")])


def plaster():
    m = mat("plaster", rough=.82)
    n = Nodes(m)
    n.co = n.add("NewGeometry").outputs["Position"]             # world space, so wall pieces match up
    big, fine = n.noise(n.co, 1.1, 8), n.noise(n.co, 95, 3)
    base = n.ramp(big, [(.3, (.36, .245, .145)), (.7, (.50, .355, .22))])
    z = n.add("SeparateXYZ", {"Vector": n.co}).outputs[2]
    grime = n.add("MapRange", {"Value": z, "From Min": 0., "From Max": 1.1, "To Min": .55, "To Max": 0.}).outputs[0]
    streak = n.noise(n.scaled(5, 5, .5), 2.2, 9, .7)
    dirt = n.add("Math", {0: grime, 1: streak}, operation="MULTIPLY").outputs[0]
    n.set(Base_Color=n.mix(dirt, base, (.10, .06, .035)), Normal=n.bump(fine, .35, .004, n.bump(big, .15, .02)))
    return m


def planks():
    m = mat("planks", rough=.4)
    n = Nodes(m)
    brick = n.add("TexBrick", {"Vector": n.co, "Scale": 1., "Brick Width": 1.5, "Row Height": .13, "Mortar Size": .0022, "Mortar Smooth": .3,
                               "Color1": (0, 0, 0, 1), "Color2": (1, 1, 1, 1), "Mortar": (.5, .5, .5, 1)}, offset=.37)
    tone = brick.outputs["Color"]
    shift = n.add("VectorMath", {0: n.co, 1: n.mix(1., tone, (7, 5, 3), "MULTIPLY")}, operation="ADD").outputs[0]
    grain = n.noise(n.add("Mapping", {"Vector": shift, "Scale": (1.2, 22, 1)}).outputs[0], 2.6, 10, .68)
    wood = n.ramp(grain, [(.28, (.075, .032, .014)), (.52, (.24, .11, .048)), (.75, (.42, .215, .10))])
    wood = n.mix(.45, wood, n.mix(tone, (.45, .4, .36), (1., .95, .9)), "MULTIPLY")
    gap = brick.outputs["Fac"]
    worn = n.noise(n.co, 1.7, 9, .7)
    rough = n.ramp(worn, [(.3, (.26, .26, .26)), (.7, (.55, .55, .55))])
    n.set(Base_Color=n.mix(gap, wood, (.012, .006, .004)), Roughness=rough, Normal=n.bump(gap, -.6, .004, n.bump(grain, .12, .003)))
    return m


def rug_mat():
    m = mat("rug", rough=.95)
    n = Nodes(m)
    p = n.add("SeparateXYZ", {"Vector": n.co})
    def band(o, half):                                         # distance to the edge, as rings
        a = n.add("Math", {0: p.outputs[o]}, operation="ABSOLUTE").outputs[0]
        return n.add("Math", {0: half, 1: a}, operation="SUBTRACT").outputs[0]
    edge = n.add("Math", {0: band(0, 1.75), 1: band(1, .95)}, operation="MINIMUM").outputs[0]
    ring = n.ramp(edge, [(0., (.05, .012, .012)), (.10, (.42, .30, .17)), (.13, (.16, .02, .02)), (.26, (.16, .02, .02)), (.28, (.42, .30, .17)), (.31, (.075, .018, .022))])
    for e in ring.node.color_ramp.elements:
        pass
    ring.node.color_ramp.interpolation = "CONSTANT"
    motif = n.add("TexVoronoi", {"Vector": n.co, "Scale": 5.2, "Randomness": 0.}, distance="MANHATTAN").outputs["Distance"]
    fig = n.ramp(motif, [(.0, (.38, .26, .14)), (.22, (.12, .02, .02)), (.30, (.27, .17, .09)), (.36, (.085, .02, .024))])
    inner = n.add("Math", {0: edge, 1: .31}, operation="GREATER_THAN").outputs[0]
    fuzz = n.noise(n.co, 260, 2)
    fade = n.noise(n.co, 2.4, 7)
    col = n.mix(n.add("Math", {0: fade, 1: .75}, operation="MULTIPLY").outputs[0], n.mix(inner, ring, fig), (.06, .035, .025))
    n.set(Base_Color=n.mix(.5, col, n.ramp(fuzz, [(.3, (.4, .4, .4)), (.7, (1, 1, 1))]), "MULTIPLY"), Normal=n.bump(fuzz, .9, .012))
    return m


def painted(name, c, rough=.45):
    m = mat(name, c, rough)
    n = Nodes(m)
    w = n.noise(n.co, 6, 9, .7)
    n.set(Base_Color=n.mix(n.ramp(w, [(.45, (0, 0, 0)), (.8, (.6, .6, .6))]), c, tuple(q * .45 for q in c)), Normal=n.bump(n.noise(n.co, 60, 3), .08, .003))
    return m


def leather(m):
    """Turns a sofa's own texture into worn red-brown leather, keeping its shading and seams."""
    n = Nodes(m)
    src = n.b.inputs["Base Color"].links[0].from_socket if n.b.inputs["Base Color"].links else None
    g = n.add("RGBToBW", {"Color": src}).outputs[0] if src else .7
    big = n.noise(n.co, 7, 9, .7)
    c = n.ramp(g, [(.05, (.028, .004, .003)), (.45, (.17, .024, .014)), (.85, (.36, .062, .034))])
    c = n.mix(n.ramp(big, [(.5, (0, 0, 0)), (.78, (.55, .55, .55))]), c, (.20, .075, .045))
    crease = n.add("TexVoronoi", {"Vector": n.co, "Scale": 95.}, feature="DISTANCE_TO_EDGE").outputs[0]
    nm = n.b.inputs["Normal"].links[0].from_socket if n.b.inputs["Normal"].links else None
    for k in ("Metallic", "Roughness"):
        for ln in list(n.b.inputs[k].links):
            n.t.links.remove(ln)
    n.b.inputs["Metallic"].default_value = 0
    n.set(Base_Color=c, Roughness=n.ramp(big, [(.3, (.30, .30, .30)), (.75, (.52, .52, .52))]), Normal=n.bump(crease, .22, .0015, n.bump(n.noise(n.co, 9, 5), .35, .012, nm)))


# ------------------------------------------------------------------ geometry
def box(x0, x1, y0, y1, z0, z1, m, bevel=.004):
    bpy.ops.mesh.primitive_cube_add(size=1, location=((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
    o = bpy.context.object
    o.scale = (abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel:
        b = o.modifiers.new("b", "BEVEL")
        b.width, b.segments = bevel, 3
        bpy.ops.object.shade_smooth()
    o.data.materials.append(m)
    return o


def model(name, size, at, turn=0., axis=0):
    """Imports a GLB, scales it so its width (axis 0) or height (axis 2) is `size`, stands it at `at`."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(MODELS, name + ".glb"))
    new = [o for o in bpy.data.objects if o not in before]
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in new if o.type == "MESH" for c in o.bound_box]
    lo, hi = (Vector([f(p[k] for p in pts) for k in range(3)]) for f in (min, max))
    s = size / (hi - lo)[axis]
    e = bpy.data.objects.new(name, None)
    sc.collection.objects.link(e)
    inner = bpy.data.objects.new(name + " c", None)
    sc.collection.objects.link(inner)
    inner.parent = e
    inner.location = (-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z)
    for o in new:
        if o.parent is None:
            o.parent = inner
    e.scale, e.rotation_euler, e.location = (s,) * 3, (0, 0, math.radians(turn)), at
    return [o for o in new if o.type == "MESH"], (hi - lo) * s


def light(kind, at, color, power, size=.1, look=None, spread=None):
    d = bpy.data.lights.new(kind, kind)
    d.color, d.energy = color, power
    if kind == "AREA":
        d.size = size
        if spread:
            d.spread = math.radians(spread)
    else:
        d.shadow_soft_size = size
    o = bpy.data.objects.new(kind, d)
    o.location = at
    if look:
        o.rotation_euler = (Vector(look) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(o)
    return o


def group(name):
    """Names everything made since the last call, for the exported model."""
    for o in bpy.data.objects:
        if o.type == "MESH" and "part" not in o:
            o["part"] = name


white = painted("trim", (.62, .56, .46))
wall = plaster()
dark = mat("dark", (.004, .003, .003), .9)
brass = mat("brass", (.55, .33, .10), .28, 1.)

# shell; the door and window are real holes
DX, DW, DH = 2.62, .92, 2.08                                       # door middle, width, height
WX, WW, W0, W1 = -2.55, 1.35, .92, 2.2                             # window
for x0, x1, z0, z1 in ((-SIDE, WX - WW / 2, 0, TOP), (WX - WW / 2, WX + WW / 2, 0, W0), (WX - WW / 2, WX + WW / 2, W1, TOP), (WX + WW / 2, DX - DW / 2, 0, TOP),
                       (DX - DW / 2, DX + DW / 2, DH, TOP), (DX + DW / 2, SIDE, 0, TOP)):
    box(x0, x1, WALL, WALL + .14, z0, z1, wall, 0)
for s in (-1, 1):
    box(s * SIDE, s * (SIDE + .1), -7, WALL + .14, 0, TOP, wall, 0)
    box(s * SIDE, s * (SIDE - .018), -7, WALL, 0, .13, white)
    box(s * SIDE, s * (SIDE - .06), -7, WALL, TOP - .08, TOP, white)
group("Walls")
box(-SIDE, SIDE, -7, WALL + 2.6, -.1, 0, planks(), 0)
group("Floor")
box(-SIDE, SIDE, -7, WALL + .14, TOP, TOP + .1, painted("ceiling", (.46, .40, .32), .9), 0)
for a, b in ((-SIDE, DX - DW / 2 - .09), (DX + DW / 2 + .09, SIDE)):
    box(a, b, WALL - .018, WALL, 0, .13, white)
    box(a, b, WALL - .026, WALL, 0, .025, white)
box(-SIDE, SIDE, WALL - .045, WALL, TOP - .10, TOP, white, .012)
box(-SIDE, SIDE, WALL - .08, WALL, TOP - .04, TOP, white, .012)

group("Walls")

# door: frame, a hall behind it, and a six-panel door standing ajar
for x0, x1, z0, z1 in ((DX - DW / 2 - .09, DX - DW / 2, 0, DH + .09), (DX + DW / 2, DX + DW / 2 + .09, 0, DH + .09), (DX - DW / 2 - .12, DX + DW / 2 + .12, DH + .0901, DH + .20)):
    box(x0, x1, WALL - (.03 if z0 == 0 else .045), WALL + .16, z0, z1, white, .010)
box(DX - DW / 2, DX + DW / 2, WALL - .028, WALL + .16, DH, DH + .09, white, 0)
for x0, x1, y0, y1 in ((DX - 1, DX + 1.4, WALL + 2.4, WALL + 2.5), (DX - 1.1, DX - 1, WALL + .14, WALL + 2.5), (DX + 1.4, DX + 1.5, WALL + .14, WALL + 2.5)):
    box(x0, x1, y0, y1, 0, TOP, wall, 0)
box(DX - 1.1, DX + 1.5, WALL + .14, WALL + 2.5, TOP - .02, TOP, dark, 0)
hinge = bpy.data.objects.new("hinge", None)
sc.collection.objects.link(hinge)
parts = [box(0, DW - .01, -.02, .02, .01, DH - .01, white)]
for i in (0, 1):
    for z0, z1 in ((.18, .78), (.92, 1.52), (1.66, 1.93)):
        a = .11 + i * .38
        parts += [box(a, a + .31, -.026, .026, z0, z1, white, .012), box(a + .035, a + .275, -.034, .034, z0 + .035, z1 - .035, white, .016)]
bpy.ops.mesh.primitive_uv_sphere_add(radius=.032, location=(DW - .08, -.075, 1.0))
bpy.ops.object.shade_smooth()
parts.append(bpy.context.object)
parts[-1].data.materials.append(brass)
for o in parts:
    o.parent = hinge
hinge.location, hinge.rotation_euler = (DX - DW / 2, WALL + .12, 0), (0, 0, math.radians(52))

group("Door")

# window: frame, muntins, glass, night sky card, curtains
for x0, x1, z0, z1 in ((WX - WW / 2 - .07, WX - WW / 2 + .02, W0 - .05, W1 + .07), (WX + WW / 2 - .02, WX + WW / 2 + .07, W0 - .05, W1 + .07),
                       (WX - WW / 2 - .07, WX + WW / 2 + .07, W1 - .02, W1 + .07), (WX - WW / 2 - .12, WX + WW / 2 + .12, W0 - .05, W0)):
    box(x0, x1, WALL - (.09 if z1 == W0 else .03), WALL + .1, z0, z1, white, .008)
for q in (-1, 0, 1):
    box(WX + q * WW / 4 - .012, WX + q * WW / 4 + .012, WALL + .05, WALL + .08, W0, W1, white, .004)
for q in (1, 2, 3):
    z = W0 + (W1 - W0) * q / 4
    box(WX - WW / 2, WX + WW / 2, WALL + .05, WALL + .08, z - (.022 if q == 2 else .012), z + (.022 if q == 2 else .012), white, .004)
sky = mat("sky", (0, 0, 0), 1)
n = Nodes(sky)
cloud = n.noise(n.scaled(.5, .5, 1.2), 1.3, 8)
n.set(Emission_Color=n.ramp(cloud, [(.3, (.10, .004, .002) if RED else (.004, .008, .02)), (.75, (.9, .05, .02) if RED else (.05, .085, .16))]))
n.b.inputs["Emission Strength"].default_value = 1.3
box(WX - 4, WX + 3, WALL + 3, WALL + 3.05, -1, 5, sky, 0)
bark = mat("bark", (.006, .005, .005), .9)
for i in range(16):                                             # bare branches outside
    a, x, z = rng.uniform(-.9, .9), WX + rng.uniform(-.9, .7), rng.uniform(1.0, 2.3)
    bpy.ops.mesh.primitive_cone_add(radius1=rng.uniform(.006, .02) if i else .07, radius2=.002 if i else .03, depth=rng.uniform(.9, 2.2) if i else 4, location=(x, WALL + 1.6, z), rotation=(0, a + (0 if i % 2 else .9) if i else .12, 0))
    bpy.context.object.data.materials.append(bark)
m, _ = model("window-curtains", 2.02, (WX, WALL - .13, .22), 0, 0)
for o in m:
    for s in o.data.materials:
        n = Nodes(s)
        src = n.b.inputs["Base Color"].links[0].from_socket
        n.set(Base_Color=n.mix(.96, src, (.20, .055, .045), "MULTIPLY"))

cloth = mat("lining", (.05, .012, .010), .95)
for s in (-1, 1):
    box(WX + s * .36, WX + s * (WW / 2 + .06), WALL - .055, WALL - .045, 1.62, 2.24, cloth, 0)

group("Window")

# furniture
m, dim = model("beige-three-seat-sofa", 2.75, (0, WALL - .68, 0))
for o in m:
    for s in o.data.materials:
        leather(s)
group("Couch")
box(-1.65, 1.95, -.62 + .42, 1.28 + .42, 0, .012, mat("under", (.05, .02, .02), .95), .004).hide_render = True
bpy.ops.mesh.primitive_grid_add(x_subdivisions=160, y_subdivisions=90, size=1, location=(.05, .55, .016))
rug = bpy.context.object
rug.scale = (3.5, 1.9, 1)
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
tx = bpy.data.textures.new("r", "CLOUDS")
tx.noise_scale = .5
d = rug.modifiers.new("d", "DISPLACE")
d.texture, d.strength, d.mid_level = tx, .022, .4
sol = rug.modifiers.new("s", "SOLIDIFY")
sol.thickness = .012
rug.data.materials.append(rug_mat())
bpy.ops.object.shade_smooth()

group("Rug")
model("minimalist-side-table", .62, (1.80, WALL - .52, 0))
m, dim = model("bedside-table-lamp", .66, (1.80, WALL - .52, .62 * .5507 / .55), 0, 2)
for o in m:                                                     # the shade glows
    for s in o.data.materials:
        n = Nodes(s)
        z = n.add("SeparateXYZ", {"Vector": n.add("NewGeometry").outputs["Position"]}).outputs[2]
        g = n.add("MapRange", {"Value": z, "From Min": .62 + .335, "From Max": .62 + .36, "To Min": 0., "To Max": 1.}).outputs[0]
        fall = n.add("MapRange", {"Value": z, "From Min": .62 + .34, "From Max": .62 + .66, "To Min": 1.5, "To Max": .5}).outputs[0]
        n.b.inputs["Emission Color"].default_value = (1, .03, .012, 1) if RED else (1, .50, .19, 1)
        n.set(Emission_Strength=n.add("Math", {0: g, 1: fall}, operation="MULTIPLY").outputs[0])
LAMP = Vector((1.80, WALL - .52, .62 + .47))
model("modern-floor-lamp", 1.72, (-1.62, WALL - .38, 0), 0, 2)
model("modern-drawer-cabinet", 1.95, (-3.82, WALL - .30, 0), 0, 2)
model("leather-armchair", 1.15, (3.62, WALL - 1.0, 0), -38)
for i in range(11):                                             # books on the shelf unit
    h, c = rng.uniform(.17, .25), rng.uniform(.02, .16, 3) * (1, .6, .5)
    x = -4.16 + i * .043
    box(x, x + .036, WALL - .42, WALL - .24, 1.475, 1.475 + h, mat(f"b{i}", tuple(c), .7), .003)

group("Furniture")


# pictures: brown frames, dim old prints
def picture(x, z, w, h, kind, tilt=0.):
    W, H = 256, int(256 * h / w)
    yy, xx = np.mgrid[0:H, 0:W] / float(W)
    hz = .30 + .05 * np.sin(xx * 9 + kind) + .03 * np.sin(xx * 23 + 2 * kind)
    g = np.where(yy[..., None] < hz[..., None], np.array([.05, .045, .03]), np.array([.30, .24, .15]) * (.6 + yy[..., None]))
    if kind == 1:                                               # a house on a hill
        g[(np.abs(xx - .5) < .11) & (yy < .47) & (yy > .25)] = (.035, .025, .02)
        g[(np.abs(xx - .5) < .15 - (yy - .47)) & (yy >= .47) & (yy < .62)] = (.05, .02, .015)
        g[(np.abs(xx - .46) < .015) & (np.abs(yy - .40) < .022)] = (.8, .45, .12)
    g = np.clip(g + rng.normal(0, .012, g.shape), 0, 1)
    im = bpy.data.images.new(f"p{kind}", W, H)
    im.pixels = np.dstack([g, np.ones((H, W))]).astype(np.float32).ravel()
    pm = mat(f"print{kind}", rough=.25)
    n = Nodes(pm)
    n.set(Base_Color=n.add("TexImage", {"Vector": n.add("TexCoord").outputs["UV"]}, image=im).outputs[0])
    e = bpy.data.objects.new("pic", None)
    sc.collection.objects.link(e)
    bpy.ops.mesh.primitive_plane_add(size=1, rotation=(math.pi / 2, 0, 0), location=(0, -.012, 0))
    pl = bpy.context.object
    pl.scale = (w - .08, h - .08, 1)
    pl.data.materials.append(pm)
    fm = bpy.data.materials.get("frame") or mat("frame", (.075, .028, .014), .35)
    ps = [pl, box(-w / 2, w / 2, -.035, 0, h / 2 - .05, h / 2, fm, .010), box(-w / 2, w / 2, -.035, 0, -h / 2, -h / 2 + .05, fm, .010),
          box(-w / 2, -w / 2 + .05, -.035, 0, -h / 2, h / 2, fm, .010), box(w / 2 - .05, w / 2, -.035, 0, -h / 2, h / 2, fm, .010)]
    for o in ps:
        o.parent = e
    e.location, e.rotation_euler = (x, WALL - .005, z), (0, math.radians(tilt), 0)


picture(0, 1.72, 1.02, .70, 1, 2.2)
picture(-.92, 1.78, .46, .58, 2)
picture(.94, 1.66, .46, .58, 3, -7)
for x, z in ((1.33, .32), (-3.1, .32)):                         # outlets, and a switch by the door
    box(x - .036, x + .036, WALL - .008, WALL, z - .058, z + .058, white, .004)
box(1.98, 2.05, WALL - .008, WALL, 1.10, 1.22, white, .004)
box(2.005, 2.025, WALL - .018, WALL, 1.145, 1.175, white, .003)

group("Pictures")

# ------------------------------------------------------------------ light
WARM, MOON, BLOOD = (1, .55, .24), (.36, .52, 1), (1, .035, .015)
if not RED:
    light("POINT", LAMP, WARM, 34, .06)
    light("POINT", LAMP + Vector((0, 0, .16)), WARM, 10, .05)
    light("AREA", (WX + .4, WALL + 2.2, 3.1), MOON, 420, .9, (WX + .9, .2, 0), 60)
    light("AREA", (.3, -4.2, 2.6), (1, .70, .46), 105, 2.6, (.2, 1.2, .5))
    light("AREA", (-3.6, -2.5, 1.6), MOON, 16, 1.6, (-1, 1.5, .8))
    light("POINT", (DX + .5, WALL + 1.7, 1.9), (.5, .6, 1), 2.2, .3)
else:
    light("POINT", LAMP, BLOOD, 24, .06)
    light("AREA", (WX + .4, WALL + 2.2, 3.1), BLOOD, 900, .9, (WX + .9, .2, 0), 60)
    light("AREA", (.3, -4.2, 2.6), (1, .12, .08), 90, 2.6, (.2, 1.2, .5))
    light("POINT", (DX + .2, WALL + 1.3, 1.5), BLOOD, 60, .2)
w = bpy.data.worlds.new("w")
sc.world = w
w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (.02, .004, .004, 1) if RED else (.012, .010, .012, 1)

cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
sc.collection.objects.link(cam)
sc.camera = cam
cam.location, cam.rotation_euler = (0, -5.5, 1.35), (math.pi / 2, 0, 0)
cam.data.lens, cam.data.sensor_width, cam.data.shift_y = 36 * 2400 / 2600, 36, -57 / 2600
sc.render.engine = "CYCLES"
c = sc.cycles
c.samples, c.use_denoising, c.max_bounces, c.sample_clamp_indirect, c.caustics_reflective, c.caustics_refractive = SPP, True, 7, 4., False, False
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 2600, 1500, PCT
sc.view_settings.view_transform, sc.view_settings.look, sc.view_settings.exposure = "AgX", "AgX - Medium High Contrast", 1.25
sc.render.image_settings.file_format, sc.render.image_settings.color_mode = "PNG", "RGB"
sc.render.filepath = os.path.abspath(OUT)
if OUT.endswith(".png"):
    bpy.ops.render.render(write_still=True)
else:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import room_export
    room_export.run(os.path.abspath(OUT))
