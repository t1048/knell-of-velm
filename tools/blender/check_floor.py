"""床へのめり込みを、実際のメッシュで測る (骨の目安の球では、鎧の厚みが分からないため)。
  blender --background --python tools/blender/check_floor.py              形を作り直した後に 1 回だけ。重みを _tmp/player_skin.npz へ書き出す (約 5 秒)
  <Blender 同梱の python> tools/blender/check_floor.py [クリップ名 ...]    測る (既定 knockdown death。クリップごとに分けて同時に走らせてよい)
部位 (いちばん重みの大きい骨) ごとに、床より下へ出た最大の深さと時刻、終わりのコマの床からの高さを出す。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np  # noqa: E402

SKIN = os.path.join(HERE, "_tmp", "player_skin.npz")


def dump():
    import bpy
    bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, "_tmp", "player.blend"))
    ob = bpy.data.objects["Player"]
    n = len(ob.data.vertices)
    co = np.empty(n * 3)
    ob.data.vertices.foreach_get("co", co)
    W = np.zeros((n, len(ob.vertex_groups)), np.float32)
    for v in ob.data.vertices:
        for g in v.groups:
            W[v.index, g.group] = g.weight
    np.savez_compressed(SKIN, co=co.reshape(-1, 3), W=W / np.maximum(W.sum(1, keepdims=True), 1e-9), names=[g.name for g in ob.vertex_groups])
    print("saved", SKIN, n)


def main(names):
    sys.stdout.reconfigure(encoding="utf-8")
    from kov import anim, pose
    import player_clips
    import player_model
    d = np.load(SKIN)
    co, W, groups = d["co"], d["W"], [str(x) for x in d["names"]]
    use = [np.nonzero(W[:, k])[0] for k in range(len(groups))]
    main_bone = W.argmax(1)
    rig, _ = player_model.build_parts()
    solver, sway = pose.Solver(rig), anim.Sway(rig)
    for clip in player_clips.build():
        if clip.name not in names:
            continue
        Gs, _ = anim.build(rig, clip, solver, sway)
        Z = np.zeros((len(Gs), len(co)))
        for i, g in enumerate(Gs):
            for k, b in enumerate(groups):
                D, p = g[b]
                u = use[k]
                Z[i, u] += W[u, k] * ((co[u] - rig[b].head) @ D[2] + p[2])
        print("FLOOR", clip.name)
        for k, b in enumerate(groups):
            z = Z[:, main_bone == k]
            if z.size and (z.min() < -.004 or z[-1].min() < .03):
                i = int(z.min(1).argmin())
                print(f"  {b}: 最も深い {z.min() * 1000:.0f} mm ({i / clip.fps:.2f} 秒), 終わりの高さ {z[-1].min() * 1000:.0f} mm")


if "bpy" in sys.modules or os.path.basename(sys.executable).lower().startswith("blender"):
    dump()
else:
    main(sys.argv[1:] or ["knockdown", "death"])
