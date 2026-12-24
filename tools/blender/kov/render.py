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


def grid(cells, cols, path, cell=(1.9, 2.05), px=(300, 324), el=7, up=.86, clay=False):
    """1 回の描画で、たくさんの姿勢を並べる (下見用。shot を並べるより約 5 倍速い)。
    cells: [(横の角度, [(メッシュ, 置き方の行列), ...]), ...]。真横から見た正投影なので、床からの高さをそのまま読める。
    clay=True は素材の代わりに 1 色ずつで塗る (形だけを見る。シェーダーの準備を待たない)。"""
    from mathutils import Matrix
    cam, lights = stage(floor=False)
    sc, made = bpy.context.scene, []
    rows = (len(cells) + cols - 1) // cols
    e = np.radians(el)
    m = bpy.data.materials.new("floor")
    if m.node_tree is None:
        m.use_nodes = True
    next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = (.06, .07, .078, 1)
    tile = bpy.data.meshes.new("tile")
    w, h = cell[0] * .485, .9 * cell[1] / 2.05
    tile.from_pydata([(-w, -h, 0), (w, -h, 0), (w, h, 0), (-w, h, 0)], [], [(0, 1, 2, 3)])
    tile.materials.append(m)
    hide = [o for o in sc.objects if o.type == "MESH" and not o.hide_render]
    for o in hide:
        o.hide_render = True
    for i, (az, obs) in enumerate(cells):
        r, c = divmod(i, cols)
        at = Matrix.Translation(((c - (cols - 1) / 2) * cell[0], 0, (rows - 1 - r) * cell[1] / np.cos(e)))
        for me, mat in [(tile, Matrix())] + [(me, Matrix.Rotation(-np.radians(az), 4, "Z") @ mat) for me, mat in obs]:
            o = bpy.data.objects.new("cell", me)
            o.matrix_world = at @ mat
            o.visible_shadow = me is not tile               # 上の段の床の影を、下の段へ落とさない
            sc.collection.objects.link(o)
            made.append(o)
    for l in lights.children:                       # 灯りは、列ごとの向きの差が出ないよう太陽に替える
        l.hide_render = True
    for rot_, energy, color in (((50, 0, -38), 3.2, (1, .94, .85)), ((62, 0, 60), 1.1, (.6, .78, 1)), ((-55, 0, 25), 2.6, (.62, .85, 1))):
        d = bpy.data.lights.new("sun", "SUN")
        d.energy, d.color = energy, color
        o = bpy.data.objects.new("sun", d)
        o.rotation_euler = np.radians(rot_)
        sc.collection.objects.link(o)
        made.append(o)
    mid = (rows - 1) * cell[1] / np.cos(e) / 2 + up
    cam.data.type, cam.data.ortho_scale, cam.data.clip_end = "ORTHO", max(cols * cell[0], rows * cell[1]), 200
    cam.location = (0, -40 * np.cos(e), mid + 40 * np.sin(e))
    cam.rotation_euler = (np.pi / 2 - e, 0, 0)
    sc.render.resolution_x, sc.render.resolution_y = cols * px[0], rows * px[1]
    sc.render.image_settings.file_format = "PNG"
    os.makedirs(os.path.dirname(path), exist_ok=True)
    sc.render.filepath = path
    if clay:
        sc.render.engine = "BLENDER_WORKBENCH"
        sh = sc.display.shading
        sh.light, sh.color_type, sh.show_cavity, sh.show_shadows, sh.cavity_type = "STUDIO", "MATERIAL", True, True, "BOTH"
    bpy.ops.render.render(write_still=True)
    sc.render.engine = "BLENDER_EEVEE"
    print("saved", path)
    for o in made:
        bpy.data.objects.remove(o)
    for o in hide:
        o.hide_render = False
    cam.data.type = "PERSP"
