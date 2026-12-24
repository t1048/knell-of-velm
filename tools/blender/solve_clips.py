"""クリップの計算を Blender の外で行い、結果をファイルに書く。kov/build.py が、クリップごとに分けて並行に呼ぶ (手で呼ぶ必要はない)。
  python tools/blender/solve_clips.py <ID> <出力先> クリップ名,クリップ名,...
"""
import os
import pickle
import sys
from importlib import import_module

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.stdout.reconfigure(encoding="utf-8")
from kov import anim, pose  # noqa: E402

ID, OUT, names = sys.argv[1], sys.argv[2], sys.argv[3].split(",")
rig, _ = import_module(ID + "_model").build_parts()
solver, sway = pose.Solver(rig), anim.Sway(rig)
for clip in import_module(ID + "_clips").build(names):
    Gs, rep = anim.build(rig, clip, solver, sway)
    clip.ch = clip.after = clip.lead = clip.held = None         # 関数は渡せない。書き出しには要らない
    with open(os.path.join(OUT, clip.name + ".pkl"), "wb") as f:
        pickle.dump((clip, Gs, rep), f)
