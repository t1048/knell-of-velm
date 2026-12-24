"""glb の書き出し。"""
import json
import os
import struct
import bpy


def glb(path, objects, animations=False):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    for o in bpy.context.view_layer.objects:
        o.select_set(o in objects)
    bpy.context.view_layer.objects.active = objects[0]
    for o in objects:                       # 模様用の UV は渡さない (ゲームは atlas だけ使う)
        if o.type == "MESH" and "metric" in o.data.uv_layers:
            o.data.uv_layers.remove(o.data.uv_layers["metric"])
        if o.type == "MESH":
            for k in ("edge", "wet", "wear"):
                if k in o.data.attributes:
                    o.data.attributes.remove(o.data.attributes[k])
    bpy.ops.export_scene.gltf(
        filepath=path, export_format="GLB", use_selection=True, export_yup=True, export_apply=False,
        export_texcoords=True, export_normals=True, export_tangents=True, export_materials="EXPORT", export_image_format="AUTO",
        export_vertex_color="NONE", export_attributes=False, export_skins=True, export_influence_nb=4, export_all_influences=False,
        export_def_bones=False, export_leaf_bone=False, export_rest_position_armature=True, export_morph=False,
        export_animations=animations, export_animation_mode="ACTIONS", export_force_sampling=True, export_frame_step=1,
        export_optimize_animation_size=True, export_anim_single_armature=True, export_reset_pose_bones=True, export_cameras=False, export_lights=False)
    print("GLB", path, round(os.path.getsize(path) / 1e6, 2), "MB")


def retime(path, lengths):
    """glb の各クリップの最後のキーを、決めた長さ (秒) に正確に合わせる。lengths: クリップ名 -> 秒。
    Blender は 30 fps の整数コマでしか書き出せないので、時刻の列だけを後から差し替える。"""
    raw = open(path, "rb").read()
    n = struct.unpack_from("<I", raw, 12)[0]
    doc, blob = json.loads(raw[20:20 + n]), bytearray(raw[28 + n:])
    acc, views = doc["accessors"], doc["bufferViews"]
    for an in doc["animations"]:
        end = max(acc[s["input"]]["max"][0] for s in an["samplers"])
        k, new = lengths[an["name"]] / end, {}
        if abs(k - 1) < 1e-6:
            continue
        for s in an["samplers"]:
            i = s["input"]
            if i not in new:
                a = acc[i]
                off = views[a["bufferView"]].get("byteOffset", 0) + a.get("byteOffset", 0)
                ts = [t * k for t in struct.unpack_from(f"<{a['count']}f", blob, off)]
                blob += b"\0" * (-len(blob) % 4)
                views.append(dict(buffer=0, byteOffset=len(blob), byteLength=4 * len(ts)))
                blob += struct.pack(f"<{len(ts)}f", *ts)
                acc.append(dict(bufferView=len(views) - 1, componentType=5126, count=len(ts), type="SCALAR", min=[ts[0]], max=[ts[-1]]))
                new[i] = len(acc) - 1
            s["input"] = new[i]
    for an in doc["animations"]:            # Godot は取り込むとき、名前の終わりの _loop を 1 つ外す。外した後に決めた名前になるようにする
        if an["name"].endswith("_loop"):
            an["name"] += "_loop"
    blob += b"\0" * (-len(blob) % 4)
    doc["buffers"][0]["byteLength"] = len(blob)
    js = json.dumps(doc, ensure_ascii=False, separators=(",", ":")).encode()
    js += b" " * (-len(js) % 4)
    with open(path, "wb") as f:
        f.write(struct.pack("<4sII", b"glTF", 2, 28 + len(js) + len(blob)) + struct.pack("<I4s", len(js), b"JSON") + js + struct.pack("<I4s", len(blob), b"BIN\0") + blob)
