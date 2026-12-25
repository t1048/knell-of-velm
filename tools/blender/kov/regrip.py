"""武器を動かさずに、右手の握りだけを解き直す (柄を斜めに握る体。rig.grip が GRIP_TILT でないとき、anim.build が呼ぶ)。

武器の位置と向き・肩は、解き終わったものをそのまま使う。選ぶのは 2 つ: 手が柄のまわりで回る角度と、肘が肩と手首を結ぶ線のまわりで回る角度。
手首の曲げ (小指の側・親指の側・手の平と甲) と前腕のひねりが人の手首の範囲に収まり、隣のコマと離れない組を、クリップ全体で選ぶ (動的計画法)。
曲げは、手から見た前腕の向きで測る (ひねりは前腕がするものとみなす)。measure が返す値も同じ。
"""
import numpy as np

from .mathx import norm, pchip

LIMIT = dict(ulnar=26.0, radial=14.0, flex=38.0, twist=70.0)     # ここから費用が増える角度 (度)。合格の上限は check_grip.py
HARD = dict(ulnar=45.0, radial=25.0, flex=60.0, twist=100.0)        # 合格の上限。手前の 8 度から、急に重くする
STEP = 1 / 20                                                       # 選ぶ間隔 (秒)。間は補う


def _rot(axis, a):
    """axis (n, 3) か (3,) のまわりに a (n,) 回す行列 (n, 3, 3)。"""
    axis = np.broadcast_to(axis, (len(a), 3))
    x, y, z = axis.T
    o = 0 * x
    K = np.stack([np.stack([o, -z, y], -1), np.stack([z, o, -x], -1), np.stack([-y, x, o], -1)], -2)
    return np.eye(3) + np.sin(a)[:, None, None] * K + (1 - np.cos(a))[:, None, None] * (K @ K)


def _unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


class Arm:
    """右腕の寸法と、1 コマの候補をまとめて解く計算。"""

    def __init__(self, rig):
        self.rig, h = rig, rig.hand["Right"]
        self.al, self.th, self.pa = h["along"], h["thumb"], h["palm"]
        self.ua, self.la, self.ha, self.w = (rig["RightUpperArm"], rig["RightLowerArm"], rig["RightHand"], rig["WeaponR"])
        self.grip0, self.wide = self.w.head - self.ha.head, .93 * rig.build.shoulder_w
        self.hinge0 = norm(np.cross(self.ua.dir, self.la.dir))
        self.low0 = np.stack([self.la.dir, self.hinge0, np.cross(self.la.dir, self.hinge0)])
        self.up0 = np.stack([self.ua.dir, self.hinge0, np.cross(self.ua.dir, self.hinge0)])

    def solve(self, g, turn, swing):
        """turn・swing は度の配列。返り値: 骨の回転と位置、手首の角度 (小指の側が +、手の平の側が +、ひねり)。"""
        W, C = g["WeaponR"][0] @ self.w.R, g["WeaponR"][1]
        ps, el0 = g["RightUpperArm"][1], g["RightLowerArm"][1]
        l1, l2 = self.ua.length, self.la.length
        Dh = _rot(W[:, 1], np.radians(turn)) @ (W @ self.w.R.T)
        v = C - Dh @ self.grip0 - ps
        d = np.linalg.norm(v, axis=1)
        u, dd = v / d[:, None], np.clip(d, abs(l1 - l2) + .02, (l1 + l2) * .998)
        x = (l1**2 - l2**2 + dd**2) / (2 * dd)
        p = _unit((el0 - ps) - u * (u @ (el0 - ps))[:, None])
        a = np.radians(swing)[:, None]
        p = p * np.cos(a) + np.cross(u, p) * np.sin(a)
        el = ps + u * x[:, None] + p * np.sqrt(np.maximum(l1**2 - x**2, 0))[:, None]
        wr = ps + u * dd[:, None]
        up, fore = (el - ps) / l1, _unit(wr - el)
        hinge = np.cross(up, fore)
        n = np.linalg.norm(hinge, axis=1, keepdims=True)
        hinge = np.where(n > .02, hinge / np.maximum(n, 1e-9), _unit(np.cross(up, -p)))
        both = lambda a, first: np.stack([a, _unit(hinge - a * np.sum(hinge * a, 1, keepdims=True)), np.cross(a, _unit(hinge - a * np.sum(hinge * a, 1, keepdims=True)))], 2) @ first
        Du, Dl = both(up, self.up0), both(fore, self.low0)
        q = np.swapaxes(Dl, 1, 2) @ (Dh @ self.hinge0)[:, :, None]
        q = q[..., 0]
        q = q - self.la.dir * (q @ self.la.dir)[:, None]
        tw = np.arctan2(np.cross(self.hinge0, q) @ self.la.dir, q @ self.hinge0)
        Dl = Dl @ _rot(self.la.dir, np.clip(tw, -2.6, 2.6) * .6)
        f = np.einsum("nji,nj->ni", Dh, fore)
        return dict(Du=Du, Dl=Dl, Dh=Dh, el=el, wr=wr, far=np.maximum(d - (l1 + l2) * .998, 0), **self.bend(f, np.degrees(tw)))

    def bend(self, f, tw):
        """f: 手から見た前腕の向き (基準の姿勢の座標)。"""
        ang = np.degrees(np.arccos(np.clip(f @ self.al, -1, 1)))
        s, p = f @ self.th, f @ self.pa
        n = np.maximum(np.hypot(s, p), 1e-9)
        return dict(ulnar=ang * s / n, flex=-ang * p / n, twist=tw)

    def cost(self, g, turn, swing, home):
        r = self.solve(g, turn, swing)
        D, pc = g["UpperChest"]
        q = (r["el"] - pc) @ D
        back = q[:, 1] - float(((g["RightLowerArm"][1] - pc) @ D)[1])           # 肘を、もとの姿勢より背中の側へ引くと、外套を突き抜ける
        deep = np.where(q[:, 2] < .25, np.maximum(0, 1 - np.hypot(q[:, 0] / self.wide, q[:, 1] / (self.wide * .8))), 0)
        over = lambda v, lim, soft: (np.maximum(0, v - lim) / soft)**2
        return (over(r["ulnar"], LIMIT["ulnar"], 5) + over(-r["ulnar"], LIMIT["radial"], 5) + over(abs(r["flex"]), LIMIT["flex"], 8) + over(abs(r["twist"]), LIMIT["twist"], 12)
                + sum(over(v, HARD[k] - 8, 2.5) for k, v in (("ulnar", r["ulnar"]), ("radial", -r["ulnar"]), ("flex", abs(r["flex"])), ("twist", abs(r["twist"]))))
                + (swing / 55)**2 + ((turn - home) / 60)**2 + 30 * deep**2 + over(back, .04, .05) + 4 * np.maximum(0, q[:, 2] - .30) + (r["far"] / .008)**2)


def _path(arm, gs, cands, home, ends):
    """cands: コマごとの候補 (n, m, 2)。ends: (始め, 終わり) に留める値か None。"""
    n, m = cands.shape[:2]
    cost = np.stack([arm.cost(g, c[:, 0], c[:, 1], home) for g, c in zip(gs, cands)])
    for i, e in ((0, ends[0]), (-1, ends[1])):
        if e is not None:
            cost[i] += np.sum(((cands[i] - e) / 1.5)**2, 1)
    best, back = cost[0], []
    for i in range(1, n):
        d = cands[i][:, None] - cands[i - 1][None]
        k = best[None] + (d[..., 0] / 20)**2 + (d[..., 1] / 22)**2
        back.append(k.argmin(1))
        best = k.min(1) + cost[i]
    j = [int(best.argmin())]
    for b in back[::-1]:
        j.append(int(b[j[-1]]))
    return cands[np.arange(n), j[::-1]]


def choose(arm, gs, home=0.0, ends=(None, None)):
    """コマの並び gs の、(柄のまわりの角度, 肘の角度)。粗い格子で選んでから、まわりを 3 回細かくする。"""
    B, A = np.meshgrid(np.arange(-105, 106, 15.), np.arange(-126, 127, 18.), indexing="ij")
    ab = _path(arm, gs, np.broadcast_to(np.stack([B.ravel(), A.ravel()], 1), (len(gs), B.size, 2)), home, ends)
    b, a = np.meshgrid(np.arange(-2, 3), np.arange(-2, 3), indexing="ij")
    near = np.stack([b.ravel(), a.ravel()], 1)
    for step in (6., 2.5, 1.):
        ab = _path(arm, gs, ab[:, None] + near[None] * step, home, ends)
    return ab


_stance = {}


def stance(rig, solver, arm):
    """構え (idle の 0 秒) の答え。ほとんどのクリップがここから始まり、ここへ戻る。(答え, 胸から見た武器の置き方)"""
    if id(rig) not in _stance:
        g = solver.solve({k: v[0] for k, v in rig.home().sample([0]).items()})
        _stance[id(rig)] = (choose(arm, [g] * 3)[1], _seat(g))
    return _stance[id(rig)]


def _seat(g):
    D, p = g["UpperChest"]
    return D.T @ g["WeaponR"][0], D.T @ (g["WeaponR"][1] - p)


def _same(a, b):
    return np.linalg.norm(a[1] - b[1]) < .012 and np.trace(a[0].T @ b[0]) > 1 + 2 * np.cos(np.radians(3))


def angles(rig, clip, solver, Gs):
    """クリップの全コマの (柄のまわりの角度, 肘の角度)。"""
    arm, n = Arm(rig), len(Gs)
    ab0, seat = stance(rig, solver, arm)
    t = np.arange(n) / clip.fps
    T = np.linspace(0, t[-1], max(3, int(np.ceil(t[-1] / STEP)) + 1))
    at = lambda x: Gs[min(n - 1, int(round(x * clip.fps)))]
    gs = [at(x) for x in T]
    if clip.loop:
        ab = choose(arm, gs[:-1] * 3, ab0[0])[len(gs) - 1:2 * len(gs) - 1]
        ab[-1] = ab[0]
        T3, ab3 = np.concatenate([T[:-1] - t[-1], T, T[1:] + t[-1]]), np.concatenate([ab[:-1], ab, ab[1:]])
    else:
        first = ab0 if _same(_seat(gs[0]), seat) else None
        if clip.lead:                               # 連撃の続き: 前の技を切った所の答えから始める
            before, cut = clip.lead
            c = before.sample(np.arange(before.frames) / before.fps)
            G = [solver.solve({k: v[i] for k, v in c.items()}, "arms") for i in range(before.frames)]
            q = angles(rig, before, solver, G)
            first = np.array([np.interp(cut, np.arange(len(q)) / before.fps, q[:, i]) for i in (0, 1)])
        ab = choose(arm, gs, ab0[0], (first, ab0 if _same(_seat(gs[-1]), seat) else None))
        T3, ab3 = T, ab
    ab3 = ab3.copy()
    ab3[1:-1] = (ab3[:-2] + 2 * ab3[1:-1] + ab3[2:]) / 4
    return pchip(T3, ab3, t)


def fit(rig, clip, solver, Gs):
    """Gs の右腕と右手 (指も) を書き換える。武器の骨は変えない。"""
    report = dict(solver.report)
    ab = angles(rig, clip, solver, Gs)
    solver.report = {k: v for k, v in report.items() if not k.startswith("wristR")}
    arm = Arm(rig)
    c = clip.sample(np.arange(len(Gs)) / clip.fps)
    fingers = [b for b in rig.bones if b.startswith("Right") and any(f in b for f in ("Index", "Middle", "Thumb"))]
    for i, g in enumerate(Gs):
        r = arm.solve(g, ab[i:i + 1, 0], ab[i:i + 1, 1])
        for k, name in (("ulnar", "小指の側"), ("radial", "親指の側"), ("flex", "掌と甲"), ("twist", "ひねり")):
            solver.note(f"wristR_{name}(度)", float(-r["ulnar"][0] if k == "radial" else abs(r[k][0]) if k != "ulnar" else r[k][0]))
        solver.note("armR_伸び切り(mm)", float(r["far"][0]) * 1000)
        Dw, wr = r["Dh"][0], r["wr"][0]
        g["RightUpperArm"], g["RightLowerArm"], g["RightHand"] = (r["Du"][0], g["RightUpperArm"][1]), (r["Dl"][0], r["el"][0]), (Dw, wr)
        for b in fingers:
            g[b] = (Dw, wr + Dw @ (rig[b].head - rig["RightHand"].head))
        u = float(c["openR"][i][0])
        if u > 0:
            for b, prev, ax, ang in solver.fingers["Right"]:
                p = g[b][1] if prev is None else g[prev][1] + g[prev][0] @ (rig[b].head - rig[prev].head)
                g[b] = (Dw @ _rot(ax / np.linalg.norm(ax), np.array([ang * u]))[0], p)


def measure(rig, g):
    """解き終わった姿勢の手首の角度 (check_grip.py)。返り値 (小指の側 +, 手の平の側 +, ひねり)。"""
    arm = Arm(rig)
    f = g["RightHand"][0].T @ norm(g["RightHand"][1] - g["RightLowerArm"][1])
    el = norm(np.cross(g["RightLowerArm"][1] - g["RightUpperArm"][1], g["RightHand"][1] - g["RightLowerArm"][1]))
    fore = norm(g["RightHand"][1] - g["RightLowerArm"][1])
    D = np.stack([fore, el, np.cross(fore, el)], 1) @ arm.low0
    q = D.T @ g["RightHand"][0] @ arm.hinge0
    q = q - arm.la.dir * (q @ arm.la.dir)
    r = arm.bend(f[None], np.degrees([np.arctan2(np.cross(arm.hinge0, q) @ arm.la.dir, q @ arm.hinge0)]))
    return float(r["ulnar"][0]), float(r["flex"][0]), float(r["twist"][0])
