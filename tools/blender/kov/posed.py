"""座る・寄りかかるなど、いつも同じ姿勢でいる人の布を、その姿勢のまま形にする部品 (手本は eda_model.py)。

基準姿勢 (立った A の形) で作った裾は、腿が 85 度曲がると破綻する。ここでは逆に、使う姿勢で形を作り、
重みを決めてから、骨の動きを逆にたどって基準姿勢の点へ戻す (unpose)。その姿勢では、作った形が誤差なしで出る。
  G = stand(rig, 構え, 世界の手の値)       その姿勢の骨の置き方
  P = Rings([...]).at(角度, 段)            その姿勢での布の点
  unpose(rig, G, 部品, near(rig, G, 骨))   重みを付けて基準姿勢へ戻す
"""
import numpy as np
from .mathx import norm, pchip
from .pose import DEFAULTS, Solver

ARM = ("handR", "blade", "elbowR", "handL", "shield", "elbowL")


def to_chest(solver, c, world):
    """世界の値で書いた手の位置 (handR・handL) と向き (blade・shield・gripL・edge・elbow*) を、胸から見た値に直して c へ足す。"""
    D, p = solver.solve(c, "torso")["UpperChest"]
    o = p + D @ (solver.chest0 - solver.b["UpperChest"].head)
    return {**c, **{k: D.T @ (np.asarray(v, float) - (o if k.startswith("hand") else 0)) for k, v in world.items()}}


def stand(rig, stance, world=None):
    """構え (と世界の値の手) を解いた、骨の置き方 {骨: (回転, 頭の位置)}。揺れ骨は親に付いたままの形。"""
    s = Solver(rig)
    c = {k: np.asarray(stance.get(k, v), float) for k, v in DEFAULTS.items()}
    G = s.solve(to_chest(s, c, world or {}))
    for ch in rig.chains.values():
        p = ch["parent"]
        for b in ch["bones"]:
            G[b] = (G[p][0], G[p][1] + G[p][0] @ (rig[b].head - rig[p].head))
            p = b
    return G


def at_bone(rig, G, bone, p):
    """基準姿勢の点 p が、その姿勢で来る所。"""
    D, o = G[bone]
    return o + (np.asarray(p, float) - rig[bone].head) @ D.T


def near(rig, G, names, power=4.0, soft=.02):
    """その姿勢の骨の線分までの近さで決める重み。names: {骨: 太さ (m)}。太さの分だけ近いとみなす。"""
    seg = []
    for n, r in names.items():
        a = G[n][1]
        seg.append((n, r, a, a + G[n][0] @ (rig[n].tail - rig[n].head)))

    def f(V):
        W = {}
        for n, r, a, b in seg:
            t = np.clip((V - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)
            d = np.linalg.norm(V - a - t[:, None] * (b - a), axis=1)
            W[n] = (np.maximum(d - r, 0) + soft)**-power
        return W
    return f


def unpose(rig, G, part, spec=None):
    """その姿勢で作った部品に重み (spec) を付け、基準姿勢の形へ戻す。glb は 1 点につき骨 4 本までなので、先に 4 本へ絞る。"""
    if spec is not None:
        part.weight(spec)
    names = list(part.W)
    W = np.stack([part.W[n] for n in names], 1)
    if W.shape[1] > 4:
        W = np.where(W >= np.sort(W, 1)[:, -4:-3], W, 0)
    W = np.where(W < .015, 0, W)
    W /= W.sum(1, keepdims=True)
    A = np.einsum("vb,bij->vij", W, np.stack([G[n][0] for n in names]))
    b = np.einsum("vb,bi->vi", W, np.stack([G[n][1] - G[n][0] @ rig[n].head for n in names]))
    part.V = np.linalg.solve(A, (part.V - b)[..., None])[..., 0]
    part.W = {n: W[:, i] for i, n in enumerate(names) if W[:, i].any()}
    return part


class Rings:
    """前・横・後ろで高さの違う輪を重ねた布。rows: [(中心の y, 横, 前, 後ろ, 前の高さ, 横の高さ, 後ろの高さ), ...]。段 t は 0, 1, 2…。角度は Loft と同じ (0 = 前、+90 = 左)。"""

    def __init__(self, rows, square=2.0):
        self.k, self.e = np.array(rows, float), 2.0 / square
        self.t = np.arange(len(rows), dtype=float)

    def at(self, theta, t, off=0.0):
        theta, t = np.broadcast_arrays(np.asarray(theta, float), np.asarray(t, float))
        q = pchip(self.t, self.k, t.ravel()).reshape(t.shape + (7,))
        s, c = np.sin(np.radians(theta)), np.cos(np.radians(theta))
        x = np.sign(s) * np.abs(s)**self.e * (q[..., 1] + off)
        y = q[..., 0] - np.sign(c) * np.abs(c)**self.e * (np.where(c >= 0, q[..., 2], q[..., 3]) + off)
        z = q[..., 5] + (q[..., 4] - q[..., 5]) * np.maximum(c, 0)**1.5 + (q[..., 6] - q[..., 5]) * np.maximum(-c, 0)**1.5
        return np.stack([x, y, z], -1)


def push(P, amount, closed=True, out=None):
    """格子の点を、面の外向きへ amount (m。格子と同じ形) だけ動かす。out は外向きを決める内側の点。"""
    from .mesh import _outward, grid_normals
    n = grid_normals(P, closed)
    return P + n * _outward(P, n, out) * np.asarray(amount)[..., None]


def lattice(P, r, mat, name="net", sides=3):
    """格子の点 P (行, 列) を通る菱形の網。1 目おきの点を斜めにつなぐ。線 1 本は三角柱 (sides * 2 三角形)。"""
    from .mesh import _outward, grid_normals, join, tube
    n = grid_normals(P)
    n = n * _outward(P, n, None)
    out = []
    for i in range(P.shape[0] - 1):
        for j in range(P.shape[1]):
            if (i + j) % 2:
                continue
            for k in (j - 1, j + 1):
                if 0 <= k < P.shape[1]:
                    out.append(tube(np.stack([P[i, j], P[i + 1, k]]), r, mat, sides, up=norm(n[i, j] + n[i + 1, k]), caps=False))
    return join(out, name)
