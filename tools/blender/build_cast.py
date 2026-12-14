"""Builds the recurring cast in Blender and exports assets/3d/cast.glb.

Run:  python tools/blender/build_cast.py        (needs `pip install bpy`)

Every character is a hierarchy of named joints, so the web renderer can pose and animate it:
  <name>                       root (feet on the ground, facing the viewer)
    <name>_hips
      <name>_legL / _legR      hip joint      -> _shinL / _shinR (knee) -> shoe
      <name>_torso             waist
        <name>_head            neck  -> eyes (_eyeL/_eyeR), _browL/_browR, mouths (_m_smile/_m_open/_m_frown/_m_flat/_m_grin)
        <name>_armL / _armR    shoulder -> _foreL / _foreR (elbow) -> hand
Materials are named by role (skin, shirt, pants, hair, ...) and recoloured/toon-shaded in the browser.
"""
from __future__ import annotations

import math
import os
import sys
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "assets" / "3d" / "cast.glb"

CAST = {
    # the main character
    "dex":  dict(skin="#C98B62", shirt="#F28C38", pants="#2B3346", shoes="#F4F1EA", hair="#1E1A19", hairstyle="spiky",
                 extras=["headphones", "hood", "pocket", "strings"], role="Dex the engineer (main character)"),
    "maya": dict(skin="#E8B48F", shirt="#2FA79A", pants="#3A3F55", shoes="#2A2D38", hair="#3B2A22", hairstyle="bun",
                 extras=["glasses", "collar"], role="Maya, senior engineer and mentor"),
    "ben":  dict(skin="#D9A27A", shirt="#8DB4E8", pants="#262C3B", shoes="#3A2A22", hair="#4A4038", hairstyle="bald",
                 extras=["tie", "mustache", "glasses"], role="Ben, the boss / product manager"),
    "zoe":  dict(skin="#F2CBA4", shirt="#9B7BEA", pants="#2E3550", shoes="#F4F1EA", hair="#B5652F", hairstyle="ponytail",
                 extras=["pocket"], role="Zoe, junior dev / user / customer"),
    "vex":  dict(skin="#A8714F", shirt="#23262F", pants="#1A1C22", shoes="#111216", hair="#111216", hairstyle="hooded",
                 extras=["hoodup", "strings"], role="Vex, the hacker"),
}


def hex2rgba(h: str):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [x ** 2.2 for x in c] + [1.0]                      # sRGB -> linear


MATS: dict[str, bpy.types.Material] = {}


def mat(name: str, color: str):
    key = f"{name}:{color}"
    if key not in MATS:
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        bsdf = m.node_tree.nodes.get("Principled BSDF")
        bsdf.inputs["Base Color"].default_value = hex2rgba(color)
        bsdf.inputs["Roughness"].default_value = 0.85
        MATS[key] = m
    return MATS[key]


def finish(obj, material, subsurf=2, smooth=True):
    obj.data.materials.clear()
    obj.data.materials.append(material)
    if subsurf:
        mod = obj.modifiers.new("sub", "SUBSURF")
        mod.levels = subsurf
        mod.render_levels = subsurf
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=mod.name)
    if smooth:
        for p in obj.data.polygons:
            p.use_smooth = True
    return obj


def empty(name, loc, parent=None):
    e = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(e)
    e.location = loc
    if parent:
        e.parent = parent
        e.location = Vector(loc) - parent.matrix_world.translation
    bpy.context.view_layer.update()
    return e


def attach(obj, parent):
    """Parent keeping the object's world position."""
    mw = obj.matrix_world.copy()
    obj.parent = parent
    obj.matrix_world = mw
    bpy.context.view_layer.update()
    return obj


def sphere(name, loc, scale, material, seg=24, parent=None, sub=1):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, radius=1, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = scale
    bpy.ops.object.transform_apply(scale=True)
    finish(o, material, subsurf=sub)
    return attach(o, parent) if parent else o


def capsule(name, a, b, r, material, parent=None):
    """A rounded limb from point a to point b."""
    a, b = Vector(a), Vector(b)
    d = b - a
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=r, depth=d.length, location=(a + b) / 2)
    o = bpy.context.active_object
    o.name = name
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d.normalized())
    bpy.ops.object.transform_apply(rotation=True, scale=True)
    finish(o, material, subsurf=0)
    for z in (a, b):                                           # round caps
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=r, location=z)
        cap = bpy.context.active_object
        finish(cap, material, subsurf=0)
        cap.select_set(True)
        o.select_set(True)
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.join()
    return attach(o, parent) if parent else o


def rbox(name, loc, size, material, bevel=0.3, parent=None, sub=2):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    mod = o.modifiers.new("bev", "BEVEL")
    mod.width = min(size) * bevel
    mod.segments = 3
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.modifier_apply(modifier=mod.name)
    finish(o, material, subsurf=sub)
    return attach(o, parent) if parent else o


def arc(name, center, w, h, thick, material, parent, down=True, closed=False):
    """A mouth shape: an arc (smile/frown) or a closed shape (open mouth)."""
    bm = bmesh.new()
    n = 14
    pts = []
    for i in range(n + 1):
        t = math.pi * i / n
        x = -w / 2 + w * i / n
        z = (-1 if down else 1) * h * math.sin(t)
        pts.append(Vector((x, 0, z)))
    me = bpy.data.meshes.new(name)
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    if closed:
        verts = [bm.verts.new(p) for p in pts] + [bm.verts.new(Vector((w / 2 - w * i / n, 0, (1 if down else -1) * h * 0.25 * math.sin(math.pi * i / n)))) for i in range(1, n)]
        bm.faces.new(verts)
        bm.to_mesh(me)
        bm.free()
        o.location = center
        sol = o.modifiers.new("s", "SOLIDIFY")
        sol.thickness = thick
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.modifier_apply(modifier=sol.name)
        finish(o, material, subsurf=1)
    else:
        bm.free()
        curve = bpy.data.curves.new(name + "_c", "CURVE")
        curve.dimensions = "3D"
        sp = curve.splines.new("POLY")
        sp.points.add(len(pts) - 1)
        for p, q in zip(sp.points, pts):
            p.co = (q.x, q.y, q.z, 1)
        curve.bevel_depth = thick
        curve.bevel_resolution = 3
        curve.use_fill_caps = True
        co = bpy.data.objects.new(name, curve)
        bpy.context.collection.objects.link(co)
        co.location = center
        bpy.data.objects.remove(o)
        bpy.context.view_layer.objects.active = co
        co.select_set(True)
        bpy.ops.object.convert(target="MESH")
        o = bpy.context.active_object
        o.name = name
        finish(o, material, subsurf=0)
    return attach(o, parent)


def build(name: str, c: dict, x: float):
    skin, shirt, pants = mat("skin", c["skin"]), mat("shirt", c["shirt"]), mat("pants", c["pants"])
    shoes, hair = mat("shoes", c["shoes"]), mat("hair", c["hair"])
    white, ink, mouthm = mat("eyewhite", "#FFFFFF"), mat("ink", "#15161B"), mat("mouth", "#4A1E22")
    root = empty(name, (x, 0, 0))
    hips = empty(f"{name}_hips", (x, 0, 1.05), root)
    rbox(f"{name}_pelvis", (x, 0, 1.08), (0.78, 0.5, 0.36), pants, 0.35, hips)
    for side, sx in (("L", 1), ("R", -1)):
        leg = empty(f"{name}_leg{side}", (x + 0.2 * sx, 0, 1.0), hips)
        capsule(f"{name}_thigh{side}", (x + 0.2 * sx, 0, 1.0), (x + 0.2 * sx, 0, 0.56), 0.15, pants, leg)
        shin = empty(f"{name}_shin{side}", (x + 0.2 * sx, 0, 0.56), leg)
        capsule(f"{name}_calf{side}", (x + 0.2 * sx, 0, 0.56), (x + 0.2 * sx, 0, 0.16), 0.14, pants, shin)
        rbox(f"{name}_shoe{side}", (x + 0.2 * sx, -0.07, 0.08), (0.3, 0.46, 0.18), shoes, 0.45, shin)
    torso = empty(f"{name}_torso", (x, 0, 1.15), hips)
    rbox(f"{name}_chest", (x, 0, 1.56), (0.86, 0.56, 0.86), shirt, 0.42, torso)
    ex = c["extras"]
    if "hood" in ex:
        bpy.ops.mesh.primitive_torus_add(major_radius=0.24, minor_radius=0.1, location=(x, 0.14, 1.97))
        h = bpy.context.active_object; h.name = f"{name}_hood"; h.rotation_euler = (math.radians(70), 0, 0)
        bpy.ops.object.transform_apply(rotation=True); finish(h, shirt, 1); attach(h, torso)
    if "pocket" in ex:
        rbox(f"{name}_pocket", (x, -0.27, 1.36), (0.5, 0.06, 0.2), mat("shade", _shade(c["shirt"])), 0.4, torso, 1)
    if "strings" in ex:
        for sx in (-1, 1):
            capsule(f"{name}_string{sx}", (x + 0.08 * sx, -0.29, 1.86), (x + 0.09 * sx, -0.3, 1.62), 0.018, mat("string", "#F4F1EA"), torso)
    if "collar" in ex:
        for sx in (-1, 1):
            rbox(f"{name}_collar{sx}", (x + 0.1 * sx, -0.22, 1.93), (0.16, 0.08, 0.12), mat("collar", "#F4F1EA"), 0.4, torso, 1)
    if "tie" in ex:
        rbox(f"{name}_tie", (x, -0.29, 1.62), (0.1, 0.04, 0.42), mat("tie", "#B8323A"), 0.4, torso, 1)
        rbox(f"{name}_knot", (x, -0.29, 1.87), (0.12, 0.05, 0.09), mat("tie", "#B8323A"), 0.4, torso, 1)
    if "headphones" in ex:
        bpy.ops.mesh.primitive_torus_add(major_radius=0.3, minor_radius=0.04, location=(x, 0.0, 1.98))
        hp = bpy.context.active_object; hp.name = f"{name}_phones"; hp.rotation_euler = (math.radians(-20), 0, 0)
        bpy.ops.object.transform_apply(rotation=True); finish(hp, mat("phones", "#2E3445"), 1); attach(hp, torso)
        for sx in (-1, 1):
            rbox(f"{name}_cup{sx}", (x + 0.3 * sx, -0.08, 1.92), (0.1, 0.2, 0.24), mat("cups", "#45D6D0"), 0.45, torso, 1)
    for side, sx in (("L", 1), ("R", -1)):
        arm = empty(f"{name}_arm{side}", (x + 0.5 * sx, 0, 1.86), torso)
        capsule(f"{name}_upper{side}", (x + 0.5 * sx, 0, 1.86), (x + 0.55 * sx, 0, 1.46), 0.12, shirt, arm)
        fore = empty(f"{name}_fore{side}", (x + 0.55 * sx, 0, 1.46), arm)
        capsule(f"{name}_lower{side}", (x + 0.55 * sx, 0, 1.46), (x + 0.57 * sx, 0, 1.12), 0.11, shirt, fore)
        sphere(f"{name}_hand{side}", (x + 0.58 * sx, -0.02, 1.02), (0.13, 0.12, 0.14), skin, 16, fore)
    head = empty(f"{name}_head", (x, 0, 2.0), torso)
    sphere(f"{name}_neckm", (x, 0, 2.02), (0.16, 0.16, 0.14), skin, 16, head, 0)
    sphere(f"{name}_skull", (x, 0, 2.48), (0.54, 0.5, 0.56), skin, 32, head)
    for sx in (-1, 1):
        sphere(f"{name}_ear{sx}", (x + 0.53 * sx, 0.02, 2.48), (0.08, 0.06, 0.12), skin, 16, head)
    sphere(f"{name}_nose", (x, -0.53, 2.42), (0.085, 0.07, 0.07), mat("nose", _shade(c["skin"], 0.9)), 16, head)
    for side, sx in (("L", 1), ("R", -1)):
        eye = empty(f"{name}_eye{side}", (x + 0.19 * sx, -0.44, 2.55), head)
        sphere(f"{name}_white{side}", (x + 0.19 * sx, -0.45, 2.55), (0.11, 0.05, 0.13), white, 16, eye)
        sphere(f"{name}_pupil{side}", (x + 0.19 * sx, -0.49, 2.54), (0.055, 0.03, 0.065), ink, 16, eye)
        sphere(f"{name}_glint{side}", (x + 0.21 * sx, -0.515, 2.57), (0.017, 0.01, 0.017), white, 8, eye, 0)
        brow = empty(f"{name}_brow{side}", (x + 0.19 * sx, -0.45, 2.75), head)
        rbox(f"{name}_browm{side}", (x + 0.19 * sx, -0.47, 2.75), (0.18, 0.04, 0.045), hair, 0.45, brow, 1)
    # mouths (one visible at a time)
    arc(f"{name}_m_smile", (x, -0.52, 2.3), 0.2, 0.06, 0.018, ink, head, down=True)
    arc(f"{name}_m_frown", (x, -0.52, 2.24), 0.18, 0.05, 0.018, ink, head, down=False)
    arc(f"{name}_m_flat", (x, -0.53, 2.27), 0.14, 0.0001, 0.016, ink, head, down=True)
    arc(f"{name}_m_open", (x, -0.515, 2.29), 0.16, 0.1, 0.012, mouthm, head, down=True, closed=True)
    arc(f"{name}_m_grin", (x, -0.515, 2.3), 0.24, 0.11, 0.012, mouthm, head, down=True, closed=True)
    # hair
    hs = c["hairstyle"]
    if hs in ("spiky", "bun", "ponytail"):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=1, location=(x, 0.02, 2.5))
        cap = bpy.context.active_object; cap.name = f"{name}_hair"; cap.scale = (0.57, 0.53, 0.59)
        bpy.ops.object.transform_apply(scale=True)
        bm = bmesh.new(); bm.from_mesh(cap.data)
        kill = [v for v in bm.verts if v.co.z < 2.5 + (0.12 if True else 0) - max(0, -v.co.y - 0.1) * 1.4 or (v.co.y < -0.3 and v.co.z < 2.78)]
        bmesh.ops.delete(bm, geom=kill, context="VERTS"); bm.to_mesh(cap.data); bm.free()
        sol = cap.modifiers.new("s", "SOLIDIFY"); sol.thickness = 0.05
        bpy.context.view_layer.objects.active = cap; bpy.ops.object.modifier_apply(modifier=sol.name)
        finish(cap, hair, 1); attach(cap, head)
        if hs == "spiky":
            for i, (dx, dy, dz, rx) in enumerate([(-0.25, -0.25, 2.95, -40), (0, -0.3, 3.02, -45), (0.24, -0.24, 2.96, -40), (-0.12, -0.05, 3.08, -10), (0.14, 0.02, 3.06, 10)]):
                bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=0.17, radius2=0.0, depth=0.34, location=(x + dx, dy, dz))
                sp = bpy.context.active_object; sp.name = f"{name}_spike{i}"; sp.rotation_euler = (math.radians(rx), math.radians(dx * 60), 0)
                bpy.ops.object.transform_apply(rotation=True); finish(sp, hair, 1); attach(sp, head)
        if hs == "bun":
            sphere(f"{name}_bun", (x, 0.22, 3.05), (0.2, 0.2, 0.2), hair, 24, head)
        if hs == "ponytail":
            capsule(f"{name}_tail", (x, 0.5, 2.7), (x, 0.62, 2.2), 0.12, hair, head)
            sphere(f"{name}_tie", (x, 0.5, 2.72), (0.07, 0.07, 0.07), mat("band", "#45D6D0"), 12, head)
    if hs == "bald":
        for sx in (-1, 1):
            sphere(f"{name}_side{sx}", (x + 0.47 * sx, 0.12, 2.5), (0.1, 0.28, 0.17), hair, 16, head)
        sphere(f"{name}_shine", (x - 0.12, -0.2, 2.95), (0.12, 0.08, 0.04), mat("shine", "#FFFFFF"), 12, head, 0)
    if hs == "hooded":
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=1, location=(x, 0.06, 2.5))
        hd = bpy.context.active_object; hd.name = f"{name}_hoodup"; hd.scale = (0.66, 0.64, 0.7)
        bpy.ops.object.transform_apply(scale=True)
        bm = bmesh.new(); bm.from_mesh(hd.data)
        kill = [v for v in bm.verts if v.co.y < -0.25 and v.co.z < 2.95 and abs(v.co.x - x) < 0.5]
        bmesh.ops.delete(bm, geom=kill, context="VERTS"); bm.to_mesh(hd.data); bm.free()
        sol = hd.modifiers.new("s", "SOLIDIFY"); sol.thickness = 0.07
        bpy.context.view_layer.objects.active = hd; bpy.ops.object.modifier_apply(modifier=sol.name)
        finish(hd, shirt, 1); attach(hd, head)
    if "glasses" in ex:
        gm = mat("frames", "#15161B")
        for sx in (-1, 1):
            bpy.ops.mesh.primitive_torus_add(major_radius=0.15, minor_radius=0.022, location=(x + 0.19 * sx, -0.52, 2.55))
            g = bpy.context.active_object; g.name = f"{name}_lens{sx}"; g.rotation_euler = (math.radians(90), 0, 0)
            bpy.ops.object.transform_apply(rotation=True); finish(g, gm, 0); attach(g, head)
        capsule(f"{name}_bridge", (x - 0.05, -0.54, 2.56), (x + 0.05, -0.54, 2.56), 0.02, gm, head)
    if "mustache" in ex:
        for sx in (-1, 1):
            capsule(f"{name}_stache{sx}", (x, -0.55, 2.36), (x + 0.15 * sx, -0.52, 2.32), 0.045, hair, head)
    return root


def _shade(hex_color: str, k: float = 0.8) -> str:
    h = hex_color.lstrip("#")
    return "#" + "".join(f"{int(int(h[i:i + 2], 16) * k):02x}" for i in (0, 2, 4))


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for i, (name, c) in enumerate(CAST.items()):
        build(name, c, (i - 2) * 2.0)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=str(OUT), export_format="GLB", export_apply=True, export_yup=True,
                              export_animations=False, export_extras=False)
    print("wrote", OUT, os.path.getsize(OUT) // 1024, "KB")


if __name__ == "__main__":
    main()
