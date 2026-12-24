"""部品の数値の検査 (Blender も Godot も使わない。数秒)。違反があれば終了コード 1。
  .venv/Scripts/python tools/blender/world/check_kit.py [部品 ...]
1. 三角形の数と上限、寸法  2. 隣り合わせたときの境の点の一致 (隙間 0)  3. 向きの裏返り  4. 桟橋・水道橋・屋根・水路・橋の歩く面の隙間と段
"""
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from scipy.ndimage import distance_transform_edt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts  # noqa: E402


# 組んだ時に同時に見える数 {組み方: {メッシュの名前の終わり: 個数}}
_rest = dict(base=1, marks=1, bell=1, rope=1, clapper=1)
ASSEMBLED = {
    "rest_bell": {"眠り": {**_rest, "crust": 1}, "灯": {**_rest, "glow": 1, "halo": 1}},
    "toll_bell": {"a": dict(base=1, bell=1, crack=1, mark_a=1, striker=1)},
    "lift_6": {"乗り口 1": dict(deck=1, rail_2=11, jamb=1, gate=1, lever_base=1, lever=1)},
    "tide_gate_4": {"印 a": dict(frame=1, wheel=1, door=1, mark_a=1)},
    "forge_set": {"工房": dict(a=1, ember=1), "移った先": dict(b=1, ember=1)},
    "salt_pillar": {"a と継ぎ": dict(a=1, hang=1), "b と継ぎ": dict(b=1, hang=1), "c": dict(c=1), "折れた後": {"broken": 1, "hang": 1, **{f"shard_{i}": 1 for i in range(8)}}},
    "coffin": {f"{k} {f}": {k: 1, k + "_marks": 1, "lid_" + k: 1, f"lid_{k}_marks": 1, "fill_" + f: 1} for k, f in (("a", "salt"), ("a", "wrap"), ("a", "left"), ("b", "salt"))},
    "lectern": {"書見台と本": dict(a=1, a_marks=1, book=1, book_marks=1), "祭壇": dict(b=1, b_marks=1)},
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


def walk_heights(P, T, xs, zs, low=-.12, high=.40):
    """上を向く面の高さを、縦の線 (x, z) ごとに調べる。面が無ければ NaN。"""
    out = np.full((len(xs), len(zs)), np.nan)
    A, B, C = (P[T[:, k]] for k in range(3))
    n = np.cross(B - A, C - A)
    for a, b, c in zip(*(v[(n[:, 1] > 1e-9) & (np.maximum(np.maximum(A[:, 1], B[:, 1]), C[:, 1]) > low) & (np.minimum(np.minimum(A[:, 1], B[:, 1]), C[:, 1]) < high)] for v in (A, B, C))):
        lo, hi = np.minimum(np.minimum(a, b), c), np.maximum(np.maximum(a, b), c)
        i, j = np.where((xs >= lo[0]) & (xs <= hi[0]))[0], np.where((zs >= lo[2]) & (zs <= hi[2]))[0]
        if not len(i) or not len(j):
            continue
        X, Z = np.meshgrid(xs[i], zs[j], indexing="ij")
        d = (b[2] - c[2]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[2] - c[2])
        if abs(d) < 1e-12:
            continue
        u = ((b[2] - c[2]) * (X - c[0]) + (c[0] - b[0]) * (Z - c[2])) / d
        v = ((c[2] - a[2]) * (X - c[0]) + (a[0] - c[0]) * (Z - c[2])) / d
        inside = (u >= -1e-9) & (v >= -1e-9) & (u + v <= 1 + 1e-9)
        y = u * a[1] + v * b[1] + (1 - u - v) * c[1]
        cell = out[np.ix_(i, j)]
        out[np.ix_(i, j)] = np.where(inside, np.fmax(cell, y), cell)
    return out


def walk_check(name, meshes, floor, wide, long, along, deep=.085, high=.02):
    """歩く面。隙間 (穴に収まるいちばん大きな円の直径) 0.20 m 以下、当たりの面 (y = floor) との差 -deep〜+high m。
    along = つなぐ軸 (0 = X、2 = Z)。形違いのどの 2 枚の並びでも、境をまたいで調べる。wide・long = 横と、つなぐ向きの半分。"""
    step = .02
    across, run = np.arange(-wide + .09, wide - .08, step), np.arange(-long + step / 2, long, step)
    H = {n: walk_heights(P - (0, floor, 0), T, *((across, run) if along == 2 else (run, across))) for n, P, *_, T in meshes}
    H = {n: h if along == 2 else h.T for n, h in H.items()}
    worst, top, sink = 0.0, -9.0, 9.0
    for a in H.values():
        for b in H.values():
            line = np.concatenate([a, b], 1)
            solid = np.isfinite(line) & (np.nan_to_num(line, nan=-9) > -deep)
            top, sink = max(top, np.nanmax(line)), min(sink, line[solid].min())
            worst = max(worst, (2 * distance_transform_edt(~solid).max() - 1) * step)
    fine = worst <= .201 and top <= high
    print(f"歩く面 {name}: いちばん広い隙間 {worst:.2f} m、高さ {sink:+.3f}〜{top:+.3f} m", "" if fine else "  基準の外")
    return int(not fine)


def town_check(got):
    """区域 B の歩く面 (KIT-3)。屋根は 15 度の当たりの面からの高さ、水路と橋は当たりの箱からの高さで調べる。"""
    import parts_roof as R
    bad = 0
    if "roof_4" in got:                                       # 傾きを引いて平らにし、縦 (Z)・横 (X) につなぐ
        flat = [(n, P - np.stack([0 * P[:, 0], (2 - P[:, 2]) * R.T15 + R.STAND / R.C15, 0 * P[:, 0]], 1), *rest, T) for n, P, *rest, T in got["roof_4"]]
        bad += walk_check("roof_4 (上へつなぐ)", flat, 0, 2, 2, 2, .125, .060) + walk_check("roof_4 (横へつなぐ)", flat, 0, 2, 2, 0, .125, .060)
        for n, P, *_, T in flat:                              # 境の高さ: 上の端は次の 1 枚の下の端の下に隠れるか、同じ
            lo, hi = P[np.abs(P[:, 0] + 2) < 1e-5], P[np.abs(P[:, 0] - 2) < 1e-5]
            a, b = ({(round(y, 4), round(z, 4)) for _, y, z in Q} for Q in (lo, hi))
            if a != b:
                print("屋根の左右の境が違う", n, sorted(a ^ b)[:4])
                bad += 1
    if "canal_4" in got:
        for n, P, N, UV, UV2, C, T in got["canal_4"]:
            T = T[UV2[T[:, 0], 0] != 7]                        # つなぎ輪 (鉄) は歩く面でない
            for z0, z1, y in ((-.5, 0, 0), (0, .5, -.3)):
                h = walk_heights(P - (0, y, 0), T, np.arange(-1.98, 2, .02), np.arange(z0 + .03, z1 - .05, .02), -.12, .1)
                hole, top, low = int(np.isnan(h).sum()), np.nanmax(h), np.nanmin(h)
                ok = hole == 0 and top <= .04 and low >= -.085
                print(f"歩く面 {n} 段 y {y:+.1f}: 高さ {low:+.3f}〜{top:+.3f} m、穴 {hole}", "" if ok else "  基準の外")
                bad += not ok
    if "bridge_6" in got:
        for n, P, *_, T in got["bridge_6"]:
            h = walk_heights(P, T, np.arange(-1.95, 1.96, .02), np.arange(-2.95, 2.96, .02), -.12, .1)
            X, Z = np.meshgrid(np.arange(-1.95, 1.96, .02), np.arange(-2.95, 2.96, .02), indexing="ij")
            h[np.hypot(abs(X) - 1.70, abs(Z) - 2.70) < .28] = 0      # 親柱の所を除く
            hole, top, low = int(np.isnan(h).sum()), np.nanmax(h), np.nanmin(h)
            ok = hole == 0 and top <= .06 and low >= -.085
            print(f"歩く面 {n}: 高さ {low:+.3f}〜{top:+.3f} m、穴 {hole}", "" if ok else "  基準の外")
            bad += not ok
    return bad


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
            if name in parts.NODES:                     # 仕掛けは全部のメッシュの合計、形違いは 1 つずつ
                key = n[:len(name) + 2] if parts.PARTS[name][1] > 1 else name
            else:
                key = n.replace("_marks", "") if "shard" not in n and "door" not in n else name + "+"
            group[key] = group.get(key, 0) + len(T)
            flips = np.where(np.einsum("ij,ij->i", area, N[T].mean(1)) < -1e-9)[0] if flip else ()
            for t in flips:
                print("  裏返り", n, np.round(P[T[t]], 3).tolist())
            print(f"{n:22s} {len(T):5d}         {len(P):5d}   {size[0]:.2f} x {size[1]:.2f} x {size[2]:.2f}", f"裏返り {flip}" if flip else "", f"つぶれ {thin}" if thin else "", "" if np.isfinite(P).all() else "NaN")
            bad += flip + (not np.isfinite(P).all())
        total = {}
        for k, c in group.items():
            total[k] = c
        if name in ASSEMBLED:                             # 置いた時に同時に見える数
            tris = {n: len(T) for n, *_, T in got[name]}
            total = {k: sum(tris[f"{name}_{n}"] * c for n, c in q.items()) for k, q in ASSEMBLED[name].items()}
        if name in ("salt_pillar", "coffin", "lectern"):
            print("  組んだ数", total)
        worst = max(total.values()) if name != "wall_crack_2" else sum(total.values())
        ok = worst <= cap
        bad += not ok
        print(f"  -> {name}: {worst} / {cap}", "" if ok else "  上限を超えた")

    if "pier_4" in got:
        bad += walk_check("pier_4 (奥へつなぐ)", got["pier_4"], 0, 2, 2, 2) + walk_check("pier_4 (横へつなぐ)", got["pier_4"], 0, 2, 2, 0)
    if "aqueduct_8" in got:
        bad += walk_check("aqueduct_8", got["aqueduct_8"], 9.0, 1.65, 4, 0)
    bad += town_check(got)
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
