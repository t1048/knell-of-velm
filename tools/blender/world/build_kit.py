"""背景の部品を assets/world/<組>/<ID>.glb へ書き出し、当たりの表 assets/world/parts.json を作る。
  blender --background --python tools/blender/world/build_kit.py -- [--only wall_4,floor_4] [--group a_shore]
形は parts.py の一覧から。Blender は書き出しだけに使う (形の検査は check_kit.py。Blender なしで 1 秒)。
"""
import json
import os
import sys
import time

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import parts  # noqa: E402

ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
GROUP = lambda name: parts.GROUP.get(name, "common")
IMPORT = """[remap]

importer="scene"
importer_version=1
type="PackedScene"

[deps]

source_file="res://assets/world/{group}/{name}.glb"

[params]

meshes/ensure_tangents=true
meshes/generate_lods=false
meshes/create_shadow_meshes=true
meshes/light_baking=1
meshes/force_disable_compression=true
animation/import=false
_subresources={{
"materials": {{
{materials}
}}
}}
"""


def clear():
    for coll in (bpy.data.objects, bpy.data.meshes, bpy.data.materials):
        for x in list(coll):
            coll.remove(x)


def material(name):
    return bpy.data.materials.get(name) or bpy.data.materials.new(name)


def to_blender(v):
    """Godot (X, Y, Z) → Blender (X, −Z, Y)。glTF の書き出しで元に戻る。"""
    v = np.asarray(v)
    return np.stack([v[..., 0], -v[..., 2], v[..., 1]], -1)


def make(node, kit_mesh, mat, at, parent):
    P, N, UV, UV2, C, T = kit_mesh.arrays()
    me = bpy.data.meshes.new(node)
    me.from_pydata(to_blender(P).tolist(), [], T.tolist())
    loop = np.empty(len(me.loops), np.int32)
    me.loops.foreach_get("vertex_index", loop)
    for name, uv in (("UVMap", UV), ("Layer", UV2)):
        lay = me.uv_layers.new(name=name)
        lay.uv.foreach_set("vector", np.stack([uv[loop, 0], 1 - uv[loop, 1]], 1).astype(np.float32).ravel())
    col = me.color_attributes.new("Color", "FLOAT_COLOR", "POINT")
    col.data.foreach_set("color", C.astype(np.float32).ravel())
    me.color_attributes.active_color = col
    me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    me.normals_split_custom_set_from_vertices(to_blender(N).tolist())
    me.materials.append(material(mat))
    ob = bpy.data.objects.new(node, me)
    ob.location = to_blender(np.array(at, float)).tolist()
    bpy.context.scene.collection.objects.link(ob)
    if parent:
        ob.parent = bpy.data.objects[parent]
    return len(T)


def export(name):
    clear()
    tris, mats = {}, set()
    for node, m, mat, at, parent in parts.meshes(name):
        tris[node] = make(node, m, mat, at, parent)
        mats.add(mat)
    path = os.path.join(ROOT, "assets", "world", GROUP(name), name + ".glb")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", export_yup=True, export_apply=False, export_texcoords=True, export_normals=True,
                              export_tangents=False, export_materials="EXPORT", export_vertex_color="ACTIVE", export_all_vertex_colors=False,
                              export_animations=False, export_skins=False, export_morph=False, export_cameras=False, export_lights=False)
    lines = ",\n".join(f'"{x}": {{\n"use_external/enabled": true,\n"use_external/path": "res://assets/world/shared/{x}.tres"\n}}' for x in sorted(mats))
    imp = path + ".import"
    if not os.path.exists(imp):                        # 2 回目からは Godot が書いた設定 (uid) を残す
        with open(imp, "w", encoding="utf-8", newline="\n") as f:
            f.write(IMPORT.format(group=GROUP(name), name=name, materials=lines))
    print("GLB", name, sum(tris.values()), "三角形", os.path.getsize(path) // 1024, "KB")
    return tris


def table(names, tris):
    path = os.path.join(ROOT, "assets", "world", "parts.json")
    data = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}
    for name in names:
        _, n, cap, hit, salt, more = parts.PARTS[name]
        shapes = []
        for h in hit:
            h = {k: ([[round(float(x), 4) for x in p] for p in v] if k == "points" else [round(float(x), 4) for x in v] if k in ("size", "at") else v) for k, v in h.items()}
            shapes.append({**h, "layers": h.get("layers", [1])})
        row = dict(group=GROUP(name), scene=f"res://assets/world/{GROUP(name)}/{name}.glb", surface=parts.SURFACE.get(name, "stone"), salt_steps=salt,
                   meshes=list(tris[name]), triangles=tris[name], collision=shapes)
        row.update(parts.notes(name))
        data[name] = row
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("{\n" + ",\n".join(f'"{k}": ' + json.dumps(v, ensure_ascii=False) for k, v in sorted(data.items())) + "\n}\n")
    print("parts.json", len(data), "部品")


def main():
    t0 = time.time()
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    names = args[args.index("--only") + 1].split(",") if "--only" in args else list(parts.PARTS)
    if "--group" in args:
        names = [n for n in names if GROUP(n) == args[args.index("--group") + 1]]
    tris = {n: export(n) for n in names}
    table(names, tris)
    print("秒", round(time.time() - t0, 1))


main()
