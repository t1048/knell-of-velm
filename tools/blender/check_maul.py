"""鐘割りの技の数値確認 (Blender を起動せず、1 クリップ 数秒)。クリップごとに分けて同時に走らせてよい。
  <Blender 同梱の python> tools/blender/check_maul.py atk_slam [atk_toll ...]
出すもの: 0.1 秒ごとの槌の頭の中心の高さ・前後・左右・速さと、頭のいちばん低い角の高さ、左足の高さ。止まって見える間 (槌と左足がどちらも 0.5 m/s 未満の、判定の前の長さ)。
          atk_toll は、打つ瞬間の打つ面と鐘のすき間、打つ前に頭が動いた道のり、跳ね返り、鐘の揺れ。atk_stomp は、足・腰・頭巾の頂・槌の頭の高さと、腰の左右の移り。
          槌と鐘・体、前腕と鐘のいちばん近い所。手と前腕がコマの間に回る角度の最大 (大きいほど、手が裏返って見える)。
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
rig, PARTS = M.build_parts()
SHAFT = np.array([[0, y, 0] for y in np.linspace(M.MAUL_BUTT, .9, 50)])
X, Y, Z = np.meshgrid((-.13, 0, .13), np.linspace(-.14, .16, 5), np.linspace(-M.MAUL_FACE, M.MAUL_FACE, 9), indexing="ij")
HEAD = np.stack([X.ravel(), M.MAUL_C + Y.ravel(), Z.ravel()], 1)                      # 槌の頭の点
FACES = np.array([[x, M.MAUL_C + y, z] for x in (-.10, 0, .10) for y in (-.12, 0, .12) for z in (-M.MAUL_FACE, M.MAUL_FACE)])      # 両の打つ面
MAUL = np.concatenate([HEAD, SHAFT])
COWL = np.concatenate([np.reshape(p.V, (-1, 3)) for p in PARTS["Cowl"]])
CROWN = COWL[COWL[:, 2].argmax()] - rig["Head"].head      # 頭巾の頂 (頭の骨から)


def inbell(g, P):
    """点と鐘の外の面との距離 (− は中)。口より下は、口の縁からの距離。"""
    q = (P - g["Bell"][1]) @ g["Bell"][0] + rig["Bell"].head - M.BELL_O
    a = q @ M.BELL_A
    r = np.linalg.norm(q - np.outer(a, M.BELL_A), axis=1)
    h = np.clip(a / M.BELL_H, 0, 1)
    out, over = r - np.interp(h, M.BELL.t, M.BELL.k[:, 1]), np.abs(a - h * M.BELL_H)
    return np.where(over > 0, np.hypot(np.maximum(out, 0), over), out)


def gap(g, q):
    return float(inbell(g, at(g, q)).min())


def body(g):
    """体のおおよその形: (名前, 芯の点, 半径)。"""
    line = lambda p, q: p + (q - p) * np.linspace(0, 1, 8)[:, None]
    H, N, W = g["Head"], g["UpperChest"], g["Hips"]
    yield "頭", line(H[1], H[1] + H[0] @ [0, 0, .20]), .15
    yield "胴", line(W[1], N[1] + N[0] @ [0, 0, .15]), .24
    for S in ("Right", "Left"):
        yield S + "もも", line(g[S + "UpperLeg"][1], g[S + "LowerLeg"][1]), .11
        yield S + "すね", line(g[S + "LowerLeg"][1], g[S + "Foot"][1]), .09


at = lambda g, q: g["WeaponR"][1] + np.asarray(q, float) @ (g["WeaponR"][0] @ rig["WeaponR"].R).T
for clip in C.build(sys.argv[1:] or C.ATTACKS):
    Gs, rep = anim.build(rig, clip, pose.Solver(rig), anim.Sway(rig))
    t = np.arange(len(Gs)) / clip.fps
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
    a = mv["active"][0][0] if mv else 0
    f = int(round(a * clip.fps))
    span = lambda sec: max(1, int(round(sec * clip.fps)))
    if clip.name == "atk_toll":
        way = np.linalg.norm(np.diff(head[f - span(.25):f + 1], axis=0), axis=1).sum()
        off = np.linalg.norm(head[f:f + span(.45)] - head[f], axis=1)
        print(f"  打つ面と鐘のすき間 (− は食い込み) {a:.2f} 秒に {gap(Gs[f], FACES):+.3f} m。前後", " ".join(f"{t[k]:.2f}:{gap(Gs[k], FACES):+.2f}" for k in range(max(0, f - 5), min(len(t), f + 6))))
        print(f"  打つ前 0.25 秒に槌の頭が動いた道のり {way:.2f} m (直線 {np.linalg.norm(head[f] - head[f - span(.25)]):.2f} m)、打った後 0.45 秒に離れた距離 最大 {off.max():.2f} m (0.10 秒後 {off[span(.10)]:.2f} m)")
        tip = [np.degrees(np.arccos(np.clip((np.trace(g["UpperChest"][0].T @ g["Bell"][0]) - 1) / 2, -1, 1))) for g in Gs]
        print("  鐘が体から傾く角度", " ".join(f"{t[k]:.2f}:{tip[k]:.0f}" for k in range(f - 1, len(t), 2)))
    if clip.name == "atk_stomp":
        rest, hip = rig["LeftToes"].head[2], np.array([g["Hips"][1][2] for g in Gs])
        print(f"  左足: 上げた高さ 最大 {foot[:f, 2].max() - rest:.2f} m、{a:.2f} 秒の床からの高さ {foot[f, 2] - rest:+.3f} m")
        print(f"  腰: 踏む前 0.15 秒に落ちた量 {hip[f - span(.15)] - hip[f]:.2f} m。高さ", " ".join(f"{t[k]:.2f}:{hip[k]:.2f}" for k in range(0, len(t), 3)))
        crown = np.array([(g["Head"][1] + g["Head"][0] @ CROWN)[2] for g in Gs])
        k = slice(span(.25), f + 1)
        print(f"  頭巾の頂: 0.25〜{a:.2f} 秒に動く幅 {np.ptp(crown[k]):.2f} m。高さ", " ".join(f"{t[k]:.2f}:{crown[k]:.2f}" for k in range(0, len(t), 3)))
        print(f"  槌の頭の底: 上がる量 {low[:f].max() - low[0]:.2f} m、{a:.2f} 秒の高さ {low[f]:+.3f} m (前後のコマ {low[f - 1]:+.3f}・{low[f + 1]:+.3f})")
        print("  腰の左右 (右足は -0.36、左足は 踏む前 0.30 踏んだ後 0.31)", " ".join(f"{t[k]:.2f}:{g['Hips'][1][0]:+.2f}" for k, g in enumerate(Gs) if k % 3 == 0))
    hit = [(gap(g, MAUL), k) for k, g in enumerate(Gs)]
    arm = [(min(inbell(g, g[S + "LowerArm"][1] + (g[S + "Hand"][1] - g[S + "LowerArm"][1]) * np.linspace(0, 1, 6)[:, None]).min() - .06 for S in ("Right", "Left")), k) for k, g in enumerate(Gs)]
    own = [min((np.linalg.norm(at(g, MAUL)[:, None] - q[None], axis=-1).min() - r, n) for n, q, r in body(g)) + (k,) for k, g in enumerate(Gs)]
    print("  いちばん近い所 (m。− は食い込み)  槌と鐘 %+.3f (%.2f 秒)、前腕と鐘 %+.3f (%.2f 秒)、槌と体 %+.3f (%s、%.2f 秒)" % (min(hit)[0], t[min(hit)[1]], min(arm)[0], t[min(arm)[1]], min(own)[0], min(own)[1], t[min(own)[2]]))
    for S in ("Right", "Left"):
        for b in ("Hand", "LowerArm"):
            q = [_angle(x[S + b][0][None], y[S + b][0][None])[0, 0] for x, y in zip(Gs, Gs[1:])]
            i = int(np.argmax(q))
            print(f"  {S}{b} が 1 コマに回る角度 最大 {q[i]:.0f} 度 ({t[i]:.2f} 秒)", end="")
    print()
