"""鐘割りの技の数値確認 (Blender を起動せず、1 クリップ 数秒)。クリップごとに分けて同時に走らせてよい。
  <Blender 同梱の python> tools/blender/check_maul.py atk_slam [atk_toll ...]
出すもの: 0.1 秒ごとの槌の頭の中心の高さ・前後・左右・速さと、頭のいちばん低い角の高さ、左足の高さ。止まって見える間 (槌と左足がどちらも 0.5 m/s 未満の、判定の前の長さ)。
          atk_toll は、柄と背の鐘の面との距離がいちばん近い時刻。手と前腕がコマの間に回る角度の最大 (大きいほど、手が裏返って見える)。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.stdout.reconfigure(encoding="utf-8")
for k in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS"):
    os.environ.setdefault(k, "1")                       # クリップごとに並べて走らせるので、1 本ずつは 1 スレッド
import numpy as np  # noqa: E402
import bell_breaker_clips as C  # noqa: E402
import bell_breaker_model as M  # noqa: E402
from bell_breaker_hold import _angle  # noqa: E402
from kov import anim, pose  # noqa: E402
from kov.clips import times  # noqa: E402

anim.HELD[:] = M.HELD
rig, _ = M.build_parts()
TH, H = np.meshgrid(np.arange(0, 360, 5), np.linspace(.3, .99, 40))
BELL = M.BELL.at(TH, H, 0).reshape(-1, 3) - rig["Bell"].head
SHAFT = np.array([[0, y, 0] for y in np.linspace(M.MAUL_BUTT, .9, 50)])
for clip in C.build(sys.argv[1:] or C.ATTACKS):
    Gs, rep = anim.build(rig, clip, pose.Solver(rig), anim.Sway(rig))
    t = np.arange(len(Gs)) / clip.fps
    at = lambda g, q: g["WeaponR"][1] + np.asarray(q, float) @ (g["WeaponR"][0] @ rig["WeaponR"].R).T
    head = np.array([at(g, (0, M.MAUL_C, 0)) for g in Gs])
    low = np.array([at(g, M.HELD[0][2])[:, 2].min() for g in Gs])
    foot = np.array([g["LeftToes"][1] for g in Gs])
    v, w = (np.linalg.norm(np.gradient(x, axis=0), axis=1) * clip.fps for x in (head, foot))
    print(f"== {clip.name} ==")
    print(anim.summary(rig, clip, Gs, rep))
    k = max(1, int(round(.1 * clip.fps)))
    for n, x in (("秒", t), ("高さ", head[:, 2]), ("前", -head[:, 1]), ("左", head[:, 0]), ("速さ", v), ("低い角", low), ("左足", foot[:, 2])):
        print(f"  {n:4s}", " ".join(f"{q:5.2f}" for q in x[::k]))
    mv = times("bell_breaker")["moves"].get(clip.name)
    if mv:
        a = mv["active"][0][0]
        run = best = end = 0
        for i in np.nonzero(t < a)[0]:
            run = run + 1 if t[i] > .2 and max(v[i], w[i]) < .5 else 0
            if run > best:
                best, end = run, i
        print(f"  止まって見える間 {max(0, best - 1) / clip.fps:.2f} 秒 ({t[end] - max(0, best - 1) / clip.fps:.2f}〜{t[end]:.2f})、判定 {mv['active']}")
    if clip.name == "atk_toll":
        d = [np.linalg.norm(at(g, SHAFT)[:, None] - (g["Bell"][1] + BELL @ g["Bell"][0].T)[None], axis=-1).min() for g in Gs]
        i = int(np.argmin(d))
        print(f"  柄の軸と鐘の面 (柄の半径 0.03): 最も近い {d[i]:.3f} m ({t[i]:.2f} 秒)。前後", " ".join(f"{t[j]:.2f}:{d[j]:.2f}" for j in range(max(0, i - 4), min(len(d), i + 5))))
    for S in ("Right", "Left"):
        for b in ("Hand", "LowerArm"):
            q = [_angle(x[b and S + b][0][None], y[S + b][0][None])[0, 0] for x, y in zip(Gs, Gs[1:])]
            i = int(np.argmax(q))
            print(f"  {S}{b} が 1 コマに回る角度 最大 {q[i]:.0f} 度 ({t[i]:.2f} 秒)", end="")
    print()
