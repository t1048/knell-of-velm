"""沈王オルドレンの動きの数値を、表にまとめて出す。Blender を起動しない (1 クリップ 数秒。クリップごとに分けて同時に走らせてよい)。
  <Blender 同梱の python> tools/blender/check_king.py [クリップ ...]
  <Blender 同梱の python> tools/blender/check_king.py range      段階ごとに、どの間合いで、どの技が届くか (0〜9 m、0.3 m 刻み。src/bosses/boss_brain.gd と同じ決め方)
  <Blender 同梱の python> tools/blender/check_king.py near [技 ...]   懐 (0.4〜2.0 m、0.2 m 刻み) に立つ相手に、判定ごとに当たるか
技: 判定の前に剣先が止まって見える時間 (体に対して 1.5 m/s 未満。跳び込みは踏み切りの前)、判定の間の剣先の高さ、いちばん高い所、前進、足が床に着く時刻、
    当たる間合い (体が相手の手前で止まる計算つき。src/enemies/states/attack.gd の KEEP。前進 3 m 以上か、events の dash がある技は bosses.json の charge_keep)。
ほか: 剣先の高さと床の下への深さ、足が着く時刻、頭の高さ、いちばん高い所。
"""
import json
import os
import sys

for k in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS"):
    os.environ.setdefault(k, "1")                       # 並べて走らせるので、1 本ずつは 1 スレッド
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.stdout.reconfigure(encoding="utf-8")
import numpy as np  # noqa: E402
from kov.clips import ROOT, times  # noqa: E402

REACH, KEEP, BODY = .92, .75, .32                       # boss_brain.gd の REACH_SHARE、attack.gd の KEEP、主人公の当たりの半径
KING = json.load(open(os.path.join(ROOT, "data", "bosses.json"), encoding="utf8"))["bosses"]["oldren"]
BOSS = KING["special"]
TM = times("oldren")


def ranges():
    for i, phase in enumerate(KING["phases"]):
        mv, bare, tight = {k: TM["moves"][k] for k in phase["moves"]}, [], []
        weight = {k: phase.get("weights", {}).get(k, v["weight_ai"]) for k, v in mv.items()}
        print(f"== {i + 1} 段階目 ==\n間合い m | 届く技 (重み 0 の技は括弧) | 待ち時間の無い技の数")
        for d in np.arange(0, 9.01, .3):
            on = [k for k, v in mv.items() if v["range"][0] <= d + 1e-6 and d <= v["range"][1] * REACH + 1e-6]
            free = [k for k in on if weight[k] > 0]
            n = sum(mv[k]["cooldown"] == 0 for k in free)
            bare += [] if free else [round(float(d), 1)]
            tight += [] if n else [round(float(d), 1)]
            print(f"{d:4.1f} | " + " ".join(k if k in free else f"({k})" for k in on) + f" | {n}")
        print("届く技が 1 つも無い間合い:", bare or "なし", " 待ち時間の無い技が無い間合い:", tight or "なし")


def advance(mv, t, d):
    """正面 d m の動かない相手へ、体が t 秒までに進む m (boss_attack.gd)。"""
    from oldren_second import rush
    parts = rush(mv) if "lunge" in mv else []
    keep = BOSS.get("charge_keep", KEEP) if len(parts) > 1 or (parts and parts[0][2] >= 3) else KEEP
    go = sum((c * np.clip((t - a) / (b - a), 0, 1) for a, b, c in parts), np.zeros_like(t))
    return np.minimum(go, max(d - keep, 0)) if go.max() > 0 else go


def hits(mv, line, t, on, r, d):
    """判定の間 on に、正面 d m に立って動かない相手 (高さ 0.3〜1.5 m の柱) へ当たるか。"""
    q = line[on] - np.stack([0 * t, advance(mv, t, d), 0 * t], 1)[on][:, None]
    w = np.stack([0 * q[..., 0], 0 * q[..., 1] - d, np.clip(q[..., 2], BODY, 1.7 - BODY)], -1)
    return bool((np.linalg.norm(q - w, axis=-1) < BODY + r).any())


def clips(names, near=False):
    from oldren_clips import HITBOX, MANNER as m, build
    for clip in build(names):
        mv, n = TM["moves"].get(clip.name), int(clip.length * 120) + 1
        shape = (mv or {}).get("hitbox")
        bone, z0, z1, r = HITBOX[shape or "sword"]
        t = np.linspace(0, clip.length, n)
        c, tip, line, feet, top = clip.sample(t), [], [], {"L": [], "R": []}, []
        for i in range(n):
            g = m.solver.solve({k: v[i] for k, v in c.items()})
            if hasattr(clip, "held"):                       # 逆手の技は、手から見た剣と、本当の剣の向きが違う (oldren_second.py の flip)
                clip.held(g, t[i])
            D, p = g[bone]
            y, o = D @ m.rig[bone].R[:, 1], g["Root"][1]
            tip.append(p + y * z1 - o)
            line.append(p - o + np.outer(np.linspace(z0, z1, 16), y))
            top.append(g["Head"][1][2] + .34)
            for S, side in (("L", "Left"), ("R", "Right")):
                feet[S].append(g[side + "Toes"][1][2] - m.rig[side + "Toes"].head[2])
        tip, line = np.array(tip), np.array(line)
        spans = [(a, b, (t >= a - 1e-6) & (t <= b + 1e-6)) for a, b in mv["active"]] if mv and shape else []
        if near:
            print(f"{clip.name} ({shape} {z0:.2f}〜{z1:.2f} m) | " + " | ".join(f"{d:.1f} m " + "".join("○" if hits(mv, line, t, on, r, d) else "−" for _, _, on in spans) for d in np.arange(.4, 2.01, .2)))
            continue
        v = np.linalg.norm(np.gradient(tip, t, axis=0), axis=1)
        print(f"== {clip.name} == 前進 {mv.get('lunge', 'なし') if mv else 'なし'} | 頭の頂 {min(top):.2f}〜{max(top):.2f} m | 剣先のいちばん高い所 {tip[:, 2].max():.2f} m、低い所 {tip[:, 2].min():.2f} m")
        for S, z in feet.items():
            z = np.array(z) < .004
            print(f"  足 {S} が着く:", " ".join(f"{t[i + 1]:.2f}" for i in np.flatnonzero(~z[:-1] & z[1:])))
        if mv and not shape:
            a = mv["active"][0][0]
            print(f"  出す時刻 {a:.2f} (当たりの形は無い)")
        for a, b, on in spans:
            end = min(a, mv["lunge"][0] + .02) if clip.name == "king_leap" else a
            slow = [x for x, y in zip(t, v) if end - .9 < x < end + .01 and y < 1.5]
            k = len(slow) - 1
            while k > 0 and slow[k] - slow[k - 1] < .02:
                k -= 1
            hit = [d for d in np.arange(.4, 11, .05) if hits(mv, line, t, on, r, d)]
            gap = [round(float(p), 2) for p, q in zip(hit, hit[1:]) if q - p > .06]
            print(f"  判定 {a:.2f}-{b:.2f} | 止まる間 " + (f"{slow[k]:.2f}〜{slow[-1]:.2f} 秒 ({slow[-1] - slow[k]:.2f} 秒)" if slow else "なし") + f" | 剣先の高さ {tip[on][0, 2]:.2f}→{tip[on][len(tip[on]) // 2, 2]:.2f}→{tip[on][-1, 2]:.2f}"
                  f" | 当たる間合い {min(hit, default=0):.2f}〜{max(hit, default=0):.2f} m (使う距離 {mv['range']})" + (f" 切れ目 {gap}" if gap else ""))


ARGS = sys.argv[1:]
if ARGS == ["range"]:
    ranges()
else:
    near = ARGS[:1] == ["near"]
    clips(ARGS[near:] or [k for k, v in TM["moves"].items() if "hitbox" in v or not near], near)
