"""主人公「鳴らし手」を組み立てて assets/characters/player/player.glb を書き出す。

blender --background --python tools/blender/build_player.py -- [--look] [--bake 2048] [--reuse] [--sheets]
  (引数なし)  形 -> 焼き込み -> 動き -> glb をすべて行う
  --look     形だけ作り、確認画像を出して終わる (約 30 秒)
  --bake N   焼く画像の大きさ (既定 2048)
  --reuse    前回の形と焼き込み (_tmp_player.blend) を使い、動きと書き出しだけやり直す
  --sheets   動きのコマ並びの画像も出す
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import bpy  # noqa: E402
from kov import materials, mesh, render  # noqa: E402
import player_model  # noqa: E402

SHOTS = os.path.join(ROOT, "docs", "screenshots", "a0")
OUT = os.path.join(ROOT, "assets", "characters", "player")
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def opt(name, default):
    return type(default)(ARGS[ARGS.index(name) + 1]) if name in ARGS else default


def look(tag, only=None):
    st = render.stage()
    render.contact([render.shot(st, az) for az in (0, 40, 90, 180)], 4, os.path.join(SHOTS, f"look_{tag}.png"))
    render.contact([render.shot(st, 20, 4, (0, -.02, 1.45), 1.9, (620, 620)), render.shot(st, -50, 12, (0, 0, 1.45), 1.9, (620, 620)),
                    render.shot(st, 30, 10, (.38, -.05, .95), 1.2, (620, 620)), render.shot(st, 25, 12, (0, 0, .3), 1.9, (620, 620))], 4,
                   os.path.join(SHOTS, f"look_{tag}_close.png"))


def main():
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    rig, parts = player_model.build_parts()
    tris = {}
    for p in parts:
        tris[p.name or p.mat[0]] = tris.get(p.name or p.mat[0], 0) + p.tris()
    print("TRIS", sum(tris.values()), tris)
    mats = materials.make(player_model.MATERIALS)
    ob = mesh.assemble(parts, "Player", mats)
    mesh.pack_uv(ob)
    arm = rig.to_armature("PlayerRig")
    ob.parent = arm
    ob.modifiers.new("Armature", "ARMATURE").object = arm
    print("MESH", round(time.time() - t0, 1), "s", "bones", len(rig.bones), "dims", tuple(round(x, 3) for x in ob.dimensions))
    if "--look" in ARGS:
        look(opt("--tag", "geo"))
        return
    raise SystemExit("not yet")


main()
