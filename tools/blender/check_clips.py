"""動きの数値確認。Blender を起動せず数秒で終わる。numpy の入った Python (Blender 同梱のもの) で動かす。
  "D:/Program Files/Blender Foundation/Blender 5.3/5.3/python/bin/python.exe" tools/blender/check_clips.py [クリップ名 ...] [--wrist] [--character=player]
--wrist: 右手首の曲げ・ひねりをコマごとに出す (ひねりが 100 度を超える所は、手が裏返っている)
"""
import os
import sys
from importlib import import_module

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.stdout.reconfigure(encoding="utf-8")
import numpy as np  # noqa: E402
from kov import anim, pose  # noqa: E402

ID = next((a.split("=")[1] for a in sys.argv if a.startswith("--character=")), "player")
if ID != "player":
    anim.HELD.clear()           # 剣と盾の端の点検は主人公だけ
rig, _ = import_module(ID + "_model").build_parts()
sway = anim.Sway(rig)
names = [a for a in sys.argv[1:] if not a.startswith("--")]
make = import_module(ID + "_clips").build
for clip in make(names) if names and make.__code__.co_argcount else make():
    if names and clip.name not in names:
        continue
    s = pose.Solver(rig)
    Gs, rep = anim.build(rig, clip, s, sway)
    print(anim.summary(rig, clip, Gs, rep))
    if "--wrist" in sys.argv:
        t = np.arange(clip.frames) / clip.fps
        c = clip.sample(t)
        rows = {k: [] for k in ("wristR_曲げ(度)", "wristR_ひねり(度)", "wristL_曲げ(度)", "wristL_ひねり(度)", "剣の向きの補正(度)")}
        for i in range(clip.frames):
            s.report = {}
            s.solve({k: v[i] for k, v in c.items()})
            for k in rows:
                rows[k].append(s.report.get(k, 0))
        for k, v in rows.items():
            print("   ", k, " ".join(f"{x:.0f}" for x in (v if clip.frames < 40 else v[::3])))
