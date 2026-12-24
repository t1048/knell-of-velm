"""塩の聖女イゼルの技の数値を、表にまとめて出す。Blender を起動しない (全部で約 30 秒)。
  <Blender 同梱の python> tools/blender/check_izel.py [技 ...]     技を分けて同時に走らせてよい
  <Blender 同梱の python> tools/blender/check_izel.py range        どの間合いで、どの技が届くか (0〜12 m、0.3 m 刻み。src/bosses/boss_brain.gd と同じ決め方)
技ごとに出る値: 判定の前に刃の先が止まって見える時間 (体に対して 1.5 m/s 未満)、判定の間の刃の先の高さ、前進、足が床に着く時刻。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.stdout.reconfigure(encoding="utf-8")
import numpy as np  # noqa: E402
from kov.clips import times  # noqa: E402

REACH = .92                             # boss_brain.gd の REACH_SHARE
TM = times("izel")


def ranges():
    mv = TM["moves"]
    print("間合い m | 届く技 (重み 0 と、体力 60% 以下の技は括弧)")
    bare = []
    for d in np.arange(0, 12.01, .3):
        on = [k for k, v in mv.items() if v["range"][0] <= d + 1e-6 and d <= v["range"][1] * REACH + 1e-6]
        free = [k for k in on if v_ai(mv[k]) and k != "dash_chain"]
        always = [k for k in free if mv[k]["cooldown"] == 0]
        bare += [d] if not free else []
        print(f"{d:4.1f} | " + " ".join(k if k in free else f"({k})" for k in on) + f" | 待ち時間なし {len(always)}")
    print("届く技が 1 つも無い間合い:", bare or "なし")


def v_ai(v):
    return v["weight_ai"] > 0


def moves(names):
    from izel_clips import MANNER as m, build
    tip = .0, 1.05, .0
    for clip in build(names):
        mv, n = TM["moves"][clip.name], int(clip.length * 120) + 1
        t = np.linspace(0, clip.length, n)
        c = clip.sample(t)
        P = {S: [] for S in "RL"}
        feet = {S: [] for S in "RL"}
        for i in range(n):
            g = m.solver.solve({k: v[i] for k, v in c.items()})
            for S, side in (("R", "Right"), ("L", "Left")):
                D, p = g["Weapon" + S]
                P[S].append(p + D @ m.rig["Weapon" + S].R @ tip - g["Root"][1])
                feet[S].append(g[side + "Toes"][1][2] - m.rig[side + "Toes"].head[2])
        P = {S: np.array(v) for S, v in P.items()}
        v = np.max([np.linalg.norm(np.gradient(p, t, axis=0), axis=1) for p in P.values()], axis=0)
        print(f"== {clip.name} == 前進 {clip.events.get('lunge', 'なし')}")
        for a, b in mv["active"]:
            slow = [x for x, y in zip(t, v) if a - .5 < x < a + .01 and y < 1.5]
            if slow:                                     # 判定にいちばん近い、続いた区間
                k = len(slow) - 1
                while k and slow[k] - slow[k - 1] < .02:
                    k -= 1
                still = f"{slow[k]:.2f}〜{slow[-1]:.2f} 秒 ({slow[-1] - slow[k]:.2f} 秒)"
            on = (t >= a - 1e-6) & (t <= max(b, a + .01))
            print(f"  判定 {a:.2f}-{b:.2f} | 止まる間 {still if slow else 'なし'} | 刃の先の高さ " + "  ".join(f"{S} {p[on, 2].max():.2f}→{p[on, 2].min():.2f}" for S, p in P.items()))
        for S, z in feet.items():
            z = np.array(z) < .004
            print(f"  足 {S} が着く:", " ".join(f"{t[i + 1]:.2f}" for i in np.flatnonzero(~z[:-1] & z[1:])))
        if clip.name == "salt_shards":
            for i, x in enumerate(clip.events["shards"]):
                S, j = "RL"[i % 2], int(np.abs(t - x).argmin())
                print(f"  塩片 {i + 1}: {x:.2f} 秒 {S} の刃の先 左 {P[S][j][0]:+.2f} 前 {-P[S][j][1]:+.2f} 高さ {P[S][j][2]:.2f}")
        if clip.name == "salt_spikes":
            for S in "RL":
                j = int(np.abs(t - mv["active"][0][0]).argmin())
                print(f"  刃を突いた所 {S}: 左 {P[S][j][0]:+.2f} 前 {-P[S][j][1]:+.2f}")


ranges() if sys.argv[1:] == ["range"] else moves(sys.argv[1:] or list(TM["moves"]))
