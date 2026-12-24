"""主人公「鳴らし手」を組み立てて assets/characters/player/player.glb を書き出す。

blender --background --python tools/blender/build_player.py -- [--look] [--bake 2048] [--reuse] [--sheets]
  (引数なし)  形 -> 焼き込み -> 動き -> glb をすべて行う
  --look     形だけ作り、確認画像を出して終わる (約 30 秒)
  --bake N   焼く画像の大きさ (既定 2048)
  --reuse    前回の形と焼き込み (tools/blender/_tmp/player.blend) を使い、動きと書き出しだけやり直す
  --sheets [名前,...]  動きのコマ並びの画像も出す (名前を省くと全部)
  --close 名前@秒@横@縦@高さ@距離,...  拡大画像を <--close-name>.png に並べる
  --shots 名  確認画像を置くフォルダ docs/screenshots/<名>/ (既定 a0)
  --no-glb   glb を書き出さない (動きの下見)
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import bpy  # noqa: E402
import json  # noqa: E402
from mathutils import Matrix  # noqa: E402
from kov import anim, export, materials, mesh, pose, render  # noqa: E402
import player_clips  # noqa: E402
import player_model  # noqa: E402

OUT = os.path.join(ROOT, "assets", "characters", "player")
CACHE = os.path.join(HERE, "_tmp", "player.blend")
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def opt(name, default):
    return type(default)(ARGS[ARGS.index(name) + 1]) if name in ARGS else default


SHOTS = os.path.join(ROOT, "docs", "screenshots", opt("--shots", "a0"))


def look(tag, only=None):
    st = render.stage()
    render.contact([render.shot(st, az) for az in (0, 40, 90, 180)], 4, os.path.join(SHOTS, f"look_{tag}.png"))
    render.contact([render.shot(st, 20, 4, (0, -.02, 1.45), 1.9, (620, 620)), render.shot(st, -50, 12, (0, 0, 1.45), 1.9, (620, 620)),
                    render.shot(st, 30, 10, (.38, -.05, .95), 1.2, (620, 620)), render.shot(st, 25, 12, (0, 0, .3), 1.9, (620, 620))], 4,
                   os.path.join(SHOTS, f"look_{tag}_close.png"))


def hold_weapons(arm):
    """確認画像用に、書き出し済みの武器の glb を骨に付ける (glb には入れない)。"""
    fix = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))   # 武器の座標 -> 骨の座標
    out = []
    g = bpy.data.node_groups.get("glTF Material Output")
    if g:                                   # 読み込み側が同じ名前の別の形のグループを探して落ちるため、名前をずらす
        g.name = "occlusion_out"
    for name, bone in (("keeper_sword", "WeaponR"), ("keeper_shield", "WeaponL"), ("clear_vial", "WeaponR")):
        path = os.path.join(ROOT, "assets", "characters", "player" if name == "clear_vial" else "weapons", name + ".glb")
        if not os.path.exists(path):
            print("武器がまだ無い:", path)
            continue
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=path)
        e = bpy.data.objects.new("at_" + bone, None)
        bpy.context.scene.collection.objects.link(e)
        c = e.constraints.new("COPY_TRANSFORMS")
        c.target, c.subtarget = arm, bone
        for o in set(bpy.data.objects) - before - {e}:
            if o.type == "MESH":
                o.parent = e
                o.matrix_parent_inverse = Matrix()
                o.matrix_basis = fix
                if name == "clear_vial":
                    o["vial"] = True
                out.append(o)
    return out


def show_vial(clip=None, t=0.0):
    """手に持つ瓶は、drink の瓶を持っている間だけ見せる。"""
    a, b = clip.events.get("vial", (9, 9)) if clip else (9, 9)
    for o in bpy.data.objects:
        if o.get("vial"):
            o.hide_render = not a <= t <= b


def closeups(arm, clips, spec):
    """--close 名前@秒@横の角度@見下ろし@高さ@距離,... の拡大画像を並べる。"""
    st, shots = render.stage(), []
    by = {c.name: c for c in clips}
    for one in spec.split(","):
        name, t, az, el, z, d = one.split("@")
        c = by[name]
        arm.animation_data.action = bpy.data.actions[name]
        show_vial(c, float(t))
        bpy.context.scene.frame_set(int(round(float(t) * c.fps)))
        shots.append(render.shot(st, float(az), float(el), (0, -.15, float(z)), float(d), (640, 560), lens=60))
    render.contact(shots, 3, os.path.join(SHOTS, opt("--close-name", "close") + ".png"))


def sheets(arm, clips, only):
    """各クリップを 12 コマずつ、斜め前と横から並べる。"""
    sc = bpy.context.scene
    st = render.stage()
    for clip in clips:
        if only and clip.name not in only:
            continue
        arm.animation_data.action = bpy.data.actions[clip.name]
        n = 12
        last = clip.frames - 1
        shots = []
        for az, tgt in ((35, (0, 0, .92)), (90, (0, 0, .92))):
            for i in range(n):
                fr = int(round(last * i / (n if clip.loop else n - 1)))
                show_vial(clip, fr / clip.fps)
                sc.frame_set(fr)
                shots.append(render.shot(st, az, 7, tgt, 4.4, (300, 330), lens=62))
        render.contact(shots, 6, os.path.join(SHOTS, f"clip_{clip.name}.png"))


def hands(arm):
    """握りの拡大: 待機の右手・左手と、斬る瞬間の右手。"""
    sc = bpy.context.scene
    st = render.stage(floor=False)
    shots = []
    for clip, fr, bone, az, el in (("idle", 0, "WeaponR", -60, 10), ("idle", 0, "WeaponR", 30, 5), ("idle", 0, "WeaponR", -120, 20), ("idle", 0, "WeaponL", 200, 25), ("idle", 0, "WeaponL", 130, 5),
                                   ("sword_light_1", 7, "WeaponR", -60, 10), ("sword_light_1", 11, "WeaponR", -60, 25), ("sword_light_1", 14, "WeaponR", 0, 20), ("run_f", 0, "WeaponR", -80, 10), ("dodge_f", 9, "WeaponR", 0, 20)):
        arm.animation_data.action = bpy.data.actions[clip]
        sc.frame_set(fr)
        t = tuple(arm.pose.bones[bone].matrix.translation)
        shots.append(render.shot(st, az, el, t, 1.0, (420, 420), lens=60))
    render.contact(shots, 5, os.path.join(SHOTS, "grip.png"))


def model():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    rig, parts = player_model.build_parts()
    tris = {}
    for p in parts:
        tris[p.name or p.mat[0]] = tris.get(p.name or p.mat[0], 0) + p.tris()
    print("TRIS", sum(tris.values()), tris)
    mats = materials.make(player_model.MATERIALS)
    ob = mesh.assemble(parts, "Player", mats)
    mesh.pack_uv(ob, .003)
    arm = rig.to_armature("PlayerRig")
    ob.parent = arm
    ob.modifiers.new("Armature", "ARMATURE").object = arm
    print("bones", len(rig.bones), "dims", tuple(round(x, 3) for x in ob.dimensions))
    return rig, ob, arm


def main():
    t0 = time.time()

    def lap(s):
        print("LAP", s, round(time.time() - t0, 1), "s")
    if "--reuse" in ARGS and os.path.exists(CACHE):
        bpy.ops.wm.open_mainfile(filepath=CACHE)
        rig, _ = player_model.build_parts()
        ob, arm = bpy.data.objects["Player"], bpy.data.objects["PlayerRig"]
    else:
        rig, ob, arm = model()
        lap("形")
        if "--look" in ARGS:
            look(opt("--tag", "geo"))
            return
        materials.bake(ob, opt("--bake", 2048), 12, os.path.join(HERE, "_tmp", "bake"), "player")
        bpy.ops.wm.save_as_mainfile(filepath=CACHE)
        lap("焼き込み")
    # 動き
    bpy.context.scene.render.fps = anim.FPS
    clips = player_clips.build()
    if "--no-glb" in ARGS:                              # 下見は、画像を出すクリップだけ計算する
        want = [x.split("@")[0] for f in ("--sheets", "--close") if f in ARGS for x in ARGS[ARGS.index(f) + 1:][:1] for x in x.split(",")]
        clips = [c for c in clips if c.name in want] or clips
    solver, sway = pose.Solver(rig), anim.Sway(rig)
    info = {}
    for clip in clips:
        Gs, rep = anim.build(rig, clip, solver, sway)
        anim.write_action(arm, rig, clip, Gs)
        print("CLIP", anim.summary(rig, clip, Gs, rep))
        info[clip.name] = dict(length=clip.length, loop=clip.loop, **({"speed": clip.speed} if clip.speed else {}), **({"heading": clip.heading} if clip.heading else {}), **clip.events)
    arm.animation_data.action = bpy.data.actions[clips[0].name]
    lap("動き")
    if "--no-glb" not in ARGS:
        export.glb(os.path.join(OUT, "player.glb"), [arm, ob], animations=True)
        export.retime(os.path.join(OUT, "player.glb"), {c.name: c.length for c in clips})
        sway_list = [dict(root=c["bones"][0], end=c["bones"][-1], limit=c.get("limit", 70)) for c in rig.chains.values()]
        json.dump(dict(character="player", clips=info, sway=sway_list), open(os.path.join(OUT, "player_clips.json"), "w", encoding="utf8"), ensure_ascii=False, indent=2)
        lap("書き出し")
    if "--sheets" in ARGS:
        k = ARGS.index("--sheets")
        only = ARGS[k + 1].split(",") if k + 1 < len(ARGS) and not ARGS[k + 1].startswith("--") else None
        hold_weapons(arm)
        if only != ["hands"]:
            sheets(arm, clips, only)
        if only is None or "hands" in only:
            show_vial()
            hands(arm)
        lap("コマ並び")
    if "--close" in ARGS:
        if "--sheets" not in ARGS:
            hold_weapons(arm)
        closeups(arm, clips, opt("--close", ""))
        lap("拡大")


main()
