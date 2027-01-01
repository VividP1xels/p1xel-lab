"""Turns the Blender room into plain models other apps can open (Prisma 3D and so on).

Blender's own materials don't travel, so each part gets its colours baked to a picture.
Called by room.py when its output is a folder.
"""
import base64
import json
import os
import struct

import bpy
import numpy as np

SIZE = {"Walls": 2048, "Floor": 2048, "Couch": 1024, "Rug": 1024, "Furniture": 2048, "Door": 1024, "Window": 1024, "Pictures": 1024}
KEEP = {"Couch": .6, "Furniture": .45, "Window": .5, "Rug": .2}     # lighter meshes for phones


def pixels(im):
    a = np.empty(im.size[0] * im.size[1] * 4, np.float32)
    im.pixels.foreach_get(a)
    return a.reshape(im.size[1], im.size[0], 4)


def select(obs):
    bpy.ops.object.select_all(action="DESELECT")
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]


def bake(obs, size, kind, passes, spp):
    im = bpy.data.images.new("bake", size, size, float_buffer=True)
    im.colorspace_settings.name = "Linear Rec.709"
    for m in {s.material for o in obs for s in o.material_slots if s.material}:
        n = m.node_tree.nodes.new("ShaderNodeTexImage")
        n.image = im
        m.node_tree.nodes.active = n
    select(obs)
    bpy.context.scene.cycles.samples = spp
    bpy.ops.object.bake(type=kind, pass_filter=passes, margin=6, use_clear=True) if passes else bpy.ops.object.bake(type=kind, margin=6, use_clear=True)
    a = pixels(im)[..., :3].copy()
    for m in {s.material for o in obs for s in o.material_slots if s.material}:
        for n in [n for n in m.node_tree.nodes if n.type == "TEX_IMAGE" and n.image == im]:
            m.node_tree.nodes.remove(n)
    bpy.data.images.remove(im)
    return a


def srgb(a):
    a = np.clip(a, 0, 1)
    return np.where(a < .0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - .055)


def save(a, path):
    from PIL import Image
    Image.fromarray((srgb(a)[::-1] * 255 + .5).astype(np.uint8)).save(path, quality=92)


def embed(glb, gltf):
    """A .glb as a single .gltf text file, for apps that only list .gltf."""
    b = open(glb, "rb").read()
    n = struct.unpack_from("<I", b, 12)[0]
    j = json.loads(b[20:20 + n])
    m = struct.unpack_from("<I", b, 20 + n)[0]
    j["buffers"][0]["uri"] = "data:application/octet-stream;base64," + base64.b64encode(b[28 + n:28 + n + m]).decode()
    j["buffers"][0]["byteLength"] = m
    json.dump(j, open(gltf, "w"))


def run(out):
    os.makedirs(out, exist_ok=True)
    for o in [o for o in bpy.data.objects if o.type == "MESH" and o.hide_render]:
        bpy.data.objects.remove(o)
    parts = {}
    for o in bpy.data.objects:
        if o.type == "MESH":
            parts.setdefault(o["part"], []).append(o)
    for name, obs in parts.items():
        for o in obs:
            if name in KEEP and len(o.data.polygons) > 1500:
                o.modifiers.new("d", "DECIMATE").ratio = KEEP[name]
            for m in o.data.materials:                            # metal has no flat colour to bake
                b = m.node_tree.nodes.get("Principled BSDF") or next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
                for ln in list(b.inputs["Metallic"].links):
                    m.node_tree.links.remove(ln)
                b.inputs["Metallic"].default_value = 0
        select(obs)
        bpy.ops.object.convert(target="MESH")
        for o in obs:
            o.data.uv_layers.new(name="atlas").active = True
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=.002)
        bpy.ops.uv.select_all(action="SELECT")
        bpy.ops.uv.average_islands_scale()
        bpy.ops.uv.pack_islands(margin=.003, rotate=True)
        bpy.ops.object.mode_set(mode="OBJECT")
    for name, obs in parts.items():
        n = SIZE[name]
        col = bake(obs, n, "DIFFUSE", {"COLOR"}, 4)
        glow = bake(obs, n, "EMIT", None, 1)
        save(np.maximum(col, np.clip(glow, 0, 1)), f"{out}/{name}.jpg")
        print("PART", name, len(obs), "objects", sum(len(p.vertices) - 2 for o in obs for p in o.data.polygons), "triangles", flush=True)
    joined = {}
    for name, obs in parts.items():
        for o in obs:
            for u in [u.name for u in o.data.uv_layers if u.name != "atlas"]:
                o.data.uv_layers.remove(o.data.uv_layers[u])
            o.data.uv_layers["atlas"].name = "UVMap"
            o.data.materials.clear()
        select(obs)
        bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM")
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        if len(obs) > 1:
            bpy.ops.object.join()
        j = bpy.context.view_layer.objects.active
        j.name = j.data.name = name
        j.data.materials.clear()
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Roughness"].default_value = .7
        t = m.node_tree.nodes.new("ShaderNodeTexImage")
        m.node_tree.links.new(t.outputs[0], b.inputs["Base Color"])
        j.data.materials.append(m)
        for p in j.data.polygons:
            p.material_index = 0
        bpy.ops.object.origin_set(type="ORIGIN_GEOMETRY", center="BOUNDS")
        joined[name] = (j, t)
    for name, (j, t) in joined.items():
        t.image = bpy.data.images.load(f"{out}/{name}.jpg")
    select([j for j, _ in joined.values()])
    f = f"{out}/SML-House"
    bpy.ops.export_scene.gltf(filepath=f + ".glb", export_format="GLB", use_selection=True, export_image_format="JPEG")
    bpy.ops.export_scene.fbx(filepath=f + ".fbx", use_selection=True, path_mode="COPY", embed_textures=True, object_types={"MESH"})
    bpy.ops.wm.obj_export(filepath=f + ".obj", export_selected_objects=True, path_mode="STRIP")
    embed(f + ".glb", f + ".gltf")
