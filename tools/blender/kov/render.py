"""確認用の画像: 4 方向の並び、拡大、動きのコマ並び。"""
import os
import tempfile
import bpy
import numpy as np
from mathutils import Vector

TMP = os.path.join(tempfile.gettempdir(), "kov_shot.png")


STAGE = []


def stage(floor=True):
    """床・灯り・カメラを置く。前に置いた分は片付ける (灯りが重なると明るすぎる)。"""
    sc = bpy.context.scene
    for o in STAGE:
        bpy.data.objects.remove(o)
    before = set(sc.collection.objects)
    sc.render.engine = "BLENDER_EEVEE"
    sc.eevee.taa_render_samples = 6
    sc.view_settings.view_transform = "AgX"
    sc.render.film_transparent = False
    w = bpy.data.worlds.new("w")
    sc.world = w
    if w.node_tree is None:
        w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value = (0.20, 0.27, 0.32, 1)
    bg.inputs[1].default_value = 0.75

    def light(kind, loc, energy, color, size=2.0):
        d = bpy.data.lights.new("l", kind)
        d.energy, d.color = energy, color
        if kind == "AREA":
            d.size = size
        o = bpy.data.objects.new("l", d)
        o.location = loc
        o.rotation_euler = (Vector((0, 0, 1.0)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        sc.collection.objects.link(o)
        return o
    rigp = bpy.data.objects.new("lights", None)
    sc.collection.objects.link(rigp)
    for l in (light("AREA", (-2.2, -2.6, 3.2), 260, (1.0, .93, .82)), light("AREA", (2.8, -1.4, 1.6), 70, (.6, .78, 1.0), 3),
              light("AREA", (1.6, 2.6, 2.8), 240, (.62, .85, 1.0)), light("AREA", (-2.4, 2.0, 1.4), 70, (.6, .8, .9))):
        l.parent = rigp
    if floor:
        me = bpy.data.meshes.new("floor")
        me.from_pydata([(-9, -9, 0), (9, -9, 0), (9, 9, 0), (-9, 9, 0)], [], [(0, 1, 2, 3)])
        m = bpy.data.materials.new("floor")
        if m.node_tree is None:
            m.use_nodes = True
        for n in m.node_tree.nodes:
            if n.type == "BSDF_PRINCIPLED":
                n.inputs["Base Color"].default_value = (.055, .065, .072, 1)
                n.inputs["Roughness"].default_value = .7
        me.materials.append(m)
        o = bpy.data.objects.new("floor", me)
        sc.collection.objects.link(o)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.lens = 70
    sc.collection.objects.link(cam)
    sc.camera = cam
    STAGE[:] = [o for o in sc.collection.objects if o not in before]
    return cam, rigp


def shot(st, az, el=6, target=(0, 0, .92), dist=4.6, size=(420, 760), turn_lights=True, lens=70):
    """az: 0=正面、90=キャラクターの左、180=後ろ。返り値は (高さ, 幅, 3)。"""
    cam, lights = st
    a, e = np.radians(az), np.radians(el)
    t = np.asarray(target, float)
    p = t + dist * np.array([np.sin(a) * np.cos(e), -np.cos(a) * np.cos(e), np.sin(e)])
    cam.location = p
    cam.data.lens = lens
    cam.rotation_euler = (Vector(t) - Vector(p)).to_track_quat("-Z", "Y").to_euler()
    lights.location = (t[0], t[1], 0)
    lights.rotation_euler = (0, 0, a if turn_lights else 0)
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = size
    sc.render.image_settings.file_format = "PNG"
    sc.render.filepath = TMP
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(TMP)
    im.colorspace_settings.name = "Non-Color"
    a = np.empty(len(im.pixels), dtype=np.float32)
    im.pixels.foreach_get(a)
    a = a.reshape(size[1], size[0], 4)[::-1, :, :3].copy()
    bpy.data.images.remove(im)
    return a


def contact(shots, cols, path, gap=4):
    h, w = shots[0].shape[:2]
    rows = (len(shots) + cols - 1) // cols
    A = np.full((rows * (h + gap) - gap, cols * (w + gap) - gap, 3), .02, np.float32)
    for i, s in enumerate(shots):
        r, c = divmod(i, cols)
        A[r * (h + gap):r * (h + gap) + h, c * (w + gap):c * (w + gap) + w] = s
    im = bpy.data.images.new("sheet", A.shape[1], A.shape[0], alpha=False)
    im.colorspace_settings.name = "Non-Color"
    out = np.ones((*A.shape[:2], 4), np.float32)
    out[..., :3] = A[::-1]
    im.pixels.foreach_set(out.ravel())
    os.makedirs(os.path.dirname(path), exist_ok=True)
    im.filepath_raw = path
    im.file_format = "PNG"
    im.save()
    bpy.data.images.remove(im)
    print("saved", path)
