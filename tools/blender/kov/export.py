"""glb の書き出し。"""
import os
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
