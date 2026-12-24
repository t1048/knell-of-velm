"""部品の数値の検査 (Blender も Godot も使わない。数秒)。違反があれば終了コード 1。
  .venv/Scripts/python tools/blender/world/check_kit.py [部品 ...]
1. 三角形の数と上限、寸法  2. 隣り合わせたときの境の点の一致 (隙間 0)  3. 向きの裏返り
"""
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts  # noqa: E402


# 組んだ時に同時に見える数 {組み方: {メッシュの名前の終わり: 個数}}
_rest = dict(base=1, marks=1, bell=1, rope=1, clapper=1)
ASSEMBLED = {
    "rest_bell": {"眠り": {**_rest, "crust": 1}, "灯": {**_rest, "glow": 1, "halo": 1}},
    "toll_bell": {"a": dict(base=1, bell=1, crack=1, mark_a=1, striker=1)},
    "lift_6": {"乗り口 1": dict(deck=1, rail_2=11, jamb=1, gate=1, lever_base=1, lever=1)},
}


def build(name):
    return name, [(n, *m.arrays()) for n, m, mat, at, parent in parts.meshes(name)]


def rim(P, T, axis, value, tol=1e-5):
    """境の面 (axis = value) に乗る、表の辺の点の集まり。残りの 2 軸の座標で返す。"""
    keep = [k for k in range(3) if k != axis]
    on = np.abs(P[:, axis] - value) < tol
    return {tuple(np.round(p[keep], 4) + 0.0) for p in P[on]}


def edges_on(P, T, axis, value, tol=1e-5):
    """境の面に乗る三角形の辺。両側で同じなら、線がぴったり重なる。面そのものが境にある三角形は除く。"""
    on = np.abs(P[:, axis] - value) < tol
    keep = [k for k in range(3) if k != axis]
    out = set()
    for t in T:
        k = [i for i in t if on[i]]
        if len(k) == 2:
            a, b = (tuple(np.round(P[i][keep], 4) + 0.0) for i in k)
            if a != b:
                out.add((min(a, b), max(a, b)))
    return out


def main():
    sys.stdout.reconfigure(encoding="utf-8")            # 保存したログを grep しても「違反」が読めるように
    names = sys.argv[1:] or list(parts.PARTS)
    with ProcessPoolExecutor(6) as pool:
        got = dict(pool.map(build, names))
    bad = 0
    print(f"{'部品':22s} 三角形 (上限)   頂点   幅 x 高 x 奥")
    for name in names:
        cap = parts.PARTS[name][2]
        group = {}
        for n, P, N, UV, UV2, C, T in got[name]:
            area = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
            flip = int((np.einsum("ij,ij->i", area, N[T].mean(1)) < -1e-9).sum())
            thin = int((np.linalg.norm(area, axis=1) < 1e-9).sum())
            size = P.max(0) - P.min(0)
            if name in parts.M.NODES:                     # 仕掛けは全部のメッシュの合計、形違いは 1 つずつ
                key = n[:len(name) + 2] if parts.PARTS[name][1] > 1 else name
            else:
                key = n.replace("_marks", "") if "shard" not in n and "door" not in n else name + "+"
            group[key] = group.get(key, 0) + len(T)
            print(f"{n:22s} {len(T):5d}         {len(P):5d}   {size[0]:.2f} x {size[1]:.2f} x {size[2]:.2f}", f"裏返り {flip}" if flip else "", f"つぶれ {thin}" if thin else "", "" if np.isfinite(P).all() else "NaN")
            bad += flip + (not np.isfinite(P).all())
        total = {}
        for k, c in group.items():
            total[k] = c
        if name in ASSEMBLED:                             # 置いた時に同時に見える数
            tris = {n: len(T) for n, *_, T in got[name]}
            total = {k: sum(tris[f"{name}_{n}"] * c for n, c in q.items()) for k, q in ASSEMBLED[name].items()}
        worst = max(total.values()) if name != "wall_crack_2" else sum(total.values())
        ok = worst <= cap
        bad += not ok
        print(f"  -> {name}: {worst} / {cap}", "" if ok else "  上限を超えた")

    # 床: 4 つの辺の線を、内側を向く同じ座標へ直して比べる (どの向き・どの床とも合うか)
    def floor_edges(P, T, half):
        out = []
        for axis, s in ((0, 1), (0, -1), (2, 1), (2, -1)):
            e = {tuple(sorted(((round(a[1 if axis == 0 else 0], 4), round(a[0 if axis == 0 else 1], 4)) for a in pair))) for pair in edges_on(P, T, axis, s * half)}
            out.append({p for p in e if min(q[1] for q in p) > -.0301})
        return out
    ref = None
    for name, half in (("floor_4", 2), ("floor_2", 1)):
        for n, P, N, UV, UV2, C, T in got.get(name, []):
            nose = n == "floor_2_b"
            for i, e in enumerate(floor_edges(P, T, half)):
                if nose:                                  # +Z の辺は段の先。その角から 0.1 m は、続きの床が来ない
                    continue
                flip = {tuple(sorted((-round(a, 4) + 0.0, h) for a, h in pair)) for pair in e}
                shift = {tuple(sorted((((round(a + half, 4) + 1) % 2 - 1), h) for a, h in pair)) for pair in e}
                same = {(round(a, 3), h) for pair in shift for a, h in pair}
                if e != flip:
                    print("境が左右で違う", n, i, sorted(e ^ flip)[:3])
                    bad += 1
                same = {(abs(a), h) for a, h in same}
                ref = ref or same
                if {x for x in same if x[0] < .99} != {x for x in ref if x[0] < .99}:
                    print("ほかの床と境が違う", n, i, sorted(same ^ ref))
                    bad += 1
    # 壁: 左右の端の線を比べる。表と裏は同じ線でなければ、裏返して並べたときに合わない
    base = None
    for name, half in (("wall_4", 2), ("wall_2", 1), ("arch_2", 2), ("wall_broken_4", 2)):
        for n, P, N, UV, UV2, C, T in got.get(name, []):
            for s in (-1, 1):
                if name == "wall_broken_4" and s > 0:
                    continue
                pts = {(y, abs(z)) for y, z in rim(P, T, 0, s * half) if y > -.05}
                for y0, y1, k in ((.75, 1.35, 1), (1.9, 2.5, 3)):      # またがる段だけ
                    got_k = sorted({(y, z) for y, z in pts if y0 < y < y1 and z > .17 and abs(z - (.250, .206, 0, .198)[k]) < 1e-4})
                    base = base or {}
                    if k not in base:
                        base[k] = got_k
                    if got_k != base[k] or not got_k:
                        print("壁の境が違う", n, "左" if s < 0 else "右", k, got_k, base[k])
                        bad += 1
    print("違反", bad)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
