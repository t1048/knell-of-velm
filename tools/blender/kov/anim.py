"""クリップの計算: キー -> 姿勢 -> 揺れ骨の物理 -> Blender の Action。"""
import numpy as np
from .mathx import norm, pchip, rot_between, smoothstep, UP
from .pose import DEFAULTS, Solver, to_local

FPS = 30


class Clip:
    """channels: 指示の名前 -> [(時刻, 値), ...] か、時刻の配列を受けて値を返す関数。
    loop なら最後のコマ = 最初のコマ。speed は「その場で走る」クリップの移動速度 (風と台帳に使う)。
    events はゲームへ渡す時刻 (攻撃の判定など)。
    root の移動は、足を床に固定する計算と布の慣性にだけ使い、書き出すときに取り除く
    (体を進めるのはゲームのコード。architecture.md 12.2)。"""

    def __init__(self, name, length, channels, loop=False, speed=0.0, events=None, note=""):
        self.name, self.length, self.ch, self.loop, self.speed = name, length, channels, loop, speed
        self.events, self.note = events or {}, note

    @property
    def frames(self):
        return (int(round(self.length * FPS)) if self.loop else int(np.ceil(self.length * FPS - 1e-6))) + 1

    def sample(self, t):
        t = np.asarray(t, float)
        out = {}
        for k, dv in DEFAULTS.items():
            src = self.ch.get(k)
            if src is None:
                v = np.broadcast_to(np.asarray(dv, float), (len(t), len(dv)))
            elif callable(src):
                v = np.asarray(src(t), float).reshape(len(t), -1)
            else:
                ks = sorted(src, key=lambda a: a[0])
                v = pchip([a[0] for a in ks], np.array([np.atleast_1d(a[1]) for a in ks], float), t)
            out[k] = v
        return out


def cyclic(period, keys):
    """1 周期ぶんのキーを、つなぎ目なく繰り返す関数にする。"""
    ks = sorted(keys, key=lambda a: a[0])
    T = np.array([k[0] for k in ks], float)
    V = np.array([np.atleast_1d(k[1]) for k in ks], float)
    ts = np.concatenate([T + o * period for o in (-1, 0, 1)])
    vs = np.concatenate([V] * 3)
    return lambda t: pchip(ts, vs, np.mod(np.asarray(t, float), period))


# ---------------------------------------------------------------- 揺れ骨
CAPSULES = [("Hips", (0, 0, -.06), "Chest", (0, 0, .05), .150), ("Chest", (0, 0, 0), "UpperChest", (0, 0, .13), .150),
            ("LeftUpperLeg", (0, 0, 0), "LeftLowerLeg", (0, 0, 0), .098), ("RightUpperLeg", (0, 0, 0), "RightLowerLeg", (0, 0, 0), .098),
            ("LeftLowerLeg", (0, 0, 0), "LeftFoot", (0, 0, 0), .078), ("RightLowerLeg", (0, 0, 0), "RightFoot", (0, 0, 0), .078),
            ("LeftUpperArm", (0, 0, 0), "LeftLowerArm", (0, 0, 0), .075), ("RightUpperArm", (0, 0, 0), "RightLowerArm", (0, 0, 0), .075),
            ("LeftLowerArm", (0, 0, 0), "LeftHand", (0, 0, 0), .060), ("RightLowerArm", (0, 0, 0), "RightHand", (0, 0, 0), .060)]


class Sway:
    """揺れ骨を、重さと空気の抵抗を持つ節点の列として動かす。直立で静止していれば基準の形のまま。"""

    def __init__(self, rig, sub=6):
        self.rig, self.sub = rig, sub
        self.names = list(rig.chains)
        self.n = max((len(c["bones"]) for c in rig.chains.values()), default=0)
        C = len(self.names)
        self.rest = np.zeros((C, self.n + 1, 3))
        self.mask = np.zeros((C, self.n), bool)
        get = lambda k, d: np.array([rig.chains[c].get(k, d) for c in self.names], float)[:, None]
        self.stiff, self.damp, self.grav, self.r = get("stiff", 6), get("damp", 3), get("grav", 9), get("r", .03)
        self.inertia = get("inertia", .25)          # root の移動 (ゲームのコードが進める分) を布がどれだけ受けるか
        self.cone0 = np.cos(np.radians(get("limit", 70)))[..., 0]       # 付け根の節が基準から振れてよい角度
        self.cone1 = np.cos(np.radians(get("fold", 42)))[..., 0]        # 節どうしの折れてよい角度
        self.behind = get("behind", 0)[..., 0] > 0                      # 親の骨から見て背中側に保つ
        self.par = [rig.chains[c]["parent"] for c in self.names]
        for i, c in enumerate(self.names):
            bs = [rig[b] for b in rig.chains[c]["bones"]]
            self.rest[i, 0] = bs[0].head
            for j in range(self.n):
                self.rest[i, j + 1] = bs[j].tail if j < len(bs) else self.rest[i, j] + bs[-1].dir * .05
                self.mask[i, j] = j < len(bs)
        self.len = np.linalg.norm(np.diff(self.rest, axis=1), axis=-1)
        # 隣の列 (同じ布) とは離れすぎない・近づきすぎない
        self.pairs = [(i, i + 1) for i in range(C - 1) if self.names[i].startswith("Cloak") and self.names[i + 1].startswith("Cloak")]
        self.pd = [np.linalg.norm(self.rest[i] - self.rest[j], axis=-1) for i, j in self.pairs]
        rest_G = {n: (np.eye(3), b.head) for n, b in rig.bones.items()}
        A, B, R = self._caps(rest_G)
        d = self._dist(self.rest[:, 1:], A, B)[0]
        self.capr = np.minimum(R[None, None] + self.r[..., None], d - .002)     # 基準で触れている所は、その距離を保つ

    def _caps(self, G):
        A = np.array([G[a][1] + G[a][0] @ np.array(o) for a, o, _, _, _ in CAPSULES])
        B = np.array([G[b][1] + G[b][0] @ np.array(o) for _, _, b, o, _ in CAPSULES])
        return A, B, np.array([c[4] for c in CAPSULES])

    @staticmethod
    def _dist(x, A, B):
        ab = B - A
        t = np.clip(((x[..., None, :] - A) * ab).sum(-1) / (ab * ab).sum(-1), 0, 1)
        v = x[..., None, :] - (A + t[..., None] * ab)
        return np.linalg.norm(v, axis=-1), v

    def targets(self, G):  # 基準の形のまま親に付いていったときの位置
        D = np.stack([G[p][0] for p in self.par])
        P = np.stack([G[p][1] for p in self.par])
        H = np.stack([self.rig[p].head for p in self.par])
        return np.einsum("cij,ckj->cki", D, self.rest - H[:, None]) + P[:, None], D

    def run(self, frames, wind=0.0, loop=False, warm=30):
        """frames: G の並び。返り値は節点の位置 (コマ, 列, 節, 3)。"""
        n = len(frames)
        if loop:
            seq = list(frames[:-1]) * 3 + [frames[-1]]
        else:
            seq = [frames[0]] * warm + list(frames)
        tg = [self.targets(g) for g in seq]
        caps = [self._caps(g)[:2] for g in seq]
        roots = [g["Root"][1] for g in seq]
        H = np.stack([self.rig[p].head for p in self.par])
        ymin = (self.rest[..., 1] - H[:, None, 1]) * .45
        x = tg[0][0].copy()
        prev = x.copy()
        dt = 1 / FPS / self.sub
        out = [x.copy()]
        W = np.array([0, wind, 0.0])
        for f in range(1, len(seq)):
            for s in range(self.sub):
                k = (s + 1) / self.sub
                q = tg[f - 1][0] * (1 - k) + tg[f][0] * k
                D = tg[f - 1][1] * (1 - k) + tg[f][1] * k
                sh = (roots[f] - roots[f - 1]) / self.sub * (1 - self.inertia[..., None])
                x, prev = x + sh, prev + sh
                v = (x - prev) / dt
                g = -UP - np.einsum("cij,j->ci", D, -UP)
                acc = self.stiff[..., None] * (q - x) * 2.2 + self.grav[..., None] * g[:, None] + self.damp[..., None] * (W - v)
                if wind:                                    # 布のはためき
                    tt = (f + k) / FPS
                    ph = np.arange(len(self.names))[:, None] * 1.7 - np.arange(self.n + 1)[None] * 1.1
                    w0 = 2 * np.pi * 2 / ((n - 1) / FPS)    # ループ 1 回で 2 回波打つ (つなぎ目が合う)
                    acc = acc + (np.sin(w0 * tt + ph) * wind * .9)[..., None] * np.array([.5, .8, .5])
                new = x + v * dt + acc * dt * dt
                prev = x
                new[:, 0] = q[:, 0]
                A = caps[f - 1][0] * (1 - k) + caps[f][0] * k
                B = caps[f - 1][1] * (1 - k) + caps[f][1] * k
                for _ in range(2):
                    for (i, j), d0 in zip(self.pairs, self.pd):
                        dv = new[j, 1:] - new[i, 1:]
                        d = np.linalg.norm(dv, axis=-1)
                        c = np.clip(d, d0[1:] * .72, d0[1:] * 1.12)
                        mv = dv * ((d - c) / np.maximum(d, 1e-6) * .5)[:, None]
                        new[i, 1:] += mv
                        new[j, 1:] -= mv
                    d, vec = self._dist(new[:, 1:], A, B)
                    pen = np.maximum(self.capr - d, 0)
                    new[:, 1:] += (vec / np.maximum(d, 1e-6)[..., None] * pen[..., None]).sum(-2)
                    new[..., 2] = np.maximum(new[..., 2], .02)
                    head = q[:, 0] - np.einsum("cij,cj->ci", D, self.rest[:, 0] - H)
                    loc = np.einsum("cji,ckj->cki", D, new - head[:, None])
                    push = np.maximum(ymin - loc[..., 1], 0) * self.behind[:, None]
                    new += push[..., None] * D[:, None, :, 1]
                    ref = norm(np.einsum("cij,cj->ci", D, self.rest[:, 1] - self.rest[:, 0]))
                    for j in range(self.n):
                        d = clamp_cone(norm(new[:, j + 1] - new[:, j]), ref, self.cone0 if j == 0 else self.cone1)
                        new[:, j + 1] = new[:, j] + d * self.len[:, j:j + 1]
                        ref = d
                        # 裾は付け根より上へ行かない (体が逆さのときは、体に付いた形の高さまで許す)
                        top = np.maximum(new[:, 0, 2], q[:, j + 1, 2])
                        over = new[:, j + 1, 2] > top
                        if over.any():
                            new[over, j + 1, 2] = top[over]
                            new[over, j + 1] = new[over, j] + norm(new[over, j + 1] - new[over, j]) * self.len[over, j:j + 1]
                            ref = norm(new[:, j + 1] - new[:, j])
                x = new
            out.append(x.copy())
        X = np.array(out)
        if loop:
            m = n - 1
            last, before = X[2 * m:3 * m + 1], X[m:2 * m + 1]
            w = smoothstep(.6, 1.0, np.arange(n) / m)[:, None, None, None]
            # 終わりを、1 周前の終わり = 今の周の始まり へ寄せる
            r = last * (1 - w) + before * w
            r[-1] = r[0]
            return r
        X = X[warm:]
        # 終わりは待機へつながるので、最後の 1/4 で垂れた形へ落ち着かせる
        w = smoothstep(.72, 1.0, np.arange(n) / (n - 1))[:, None, None, None]
        return X * (1 - w) + np.stack([t[0] for t in tg[warm:]]) * w

    def apply(self, G, X):
        """節点の位置 X を骨の向きに直して G へ足す。"""
        for i, c in enumerate(self.names):
            D = G[self.par[i]][0]
            p = G[self.par[i]][1] + D @ (self.rest[i, 0] - self.rig[self.par[i]].head)
            for j, b in enumerate(self.rig.chains[c]["bones"]):
                bone = self.rig[b]
                D = rot_between(D @ bone.dir, X[i, j + 1] - X[i, j]) @ D
                G[b] = (D, p)
                p = p + D @ (bone.tail - bone.head)


def clamp_cone(d, ref, cosmax):
    """向き d を、ref から決めた角度より離れないようにする。"""
    c = np.sum(d * ref, -1)
    o = d - ref * c[:, None]
    o = o / np.maximum(np.linalg.norm(o, axis=-1, keepdims=True), 1e-9)
    lim = ref * cosmax[:, None] + o * np.sqrt(np.maximum(1 - cosmax**2, 0))[:, None]
    return np.where((c < cosmax)[:, None], lim, d)


# ---------------------------------------------------------------- Blender の Action へ
def build(rig, clip, solver=None, sway=None):
    """クリップを解いて、コマごとの {骨: (移動, 四元数)} と G を返す。"""
    solver = solver or Solver(rig)
    solver.report = {}
    n = clip.frames
    t = np.arange(n) / FPS
    if clip.loop:
        t[-1] = 0.0
    c = clip.sample(t)
    Gs = [solver.solve({k: v[i] for k, v in c.items()}) for i in range(n)]
    if sway is not None and sway.names:
        X = sway.run(Gs, wind=clip.speed * .36, loop=clip.loop)
        for g, x in zip(Gs, X):
            sway.apply(g, x)
    return Gs, dict(solver.report)


def in_place(Gs):
    """root の移動を取り除く。"""
    return [{n: (D, p - g["Root"][1]) for n, (D, p) in g.items()} for g in Gs]


def write_action(arm, rig, clip, Gs):
    import bpy
    Gs = in_place(Gs)
    act = bpy.data.actions.new(clip.name)
    act.use_fake_user = True
    if arm.animation_data is None:
        arm.animation_data_create()
    arm.animation_data.action = act
    L = [to_local(rig, g) for g in Gs]
    fr = np.arange(len(Gs), dtype=np.float32)
    for n, b in rig.bones.items():
        q = np.array([l[n][1] for l in L])
        for i in range(1, len(q)):
            if np.dot(q[i], q[i - 1]) < 0:
                q[i] = -q[i]
        data = [("rotation_quaternion", q)]
        if n == "Hips":
            data.append(("location", np.array([l[n][0] for l in L])))
        for path, v in data:
            for k in range(v.shape[1]):
                fc = act.fcurve_ensure_for_datablock(arm, f'pose.bones["{n}"].{path}', index=k)
                fc.keyframe_points.add(len(fr))
                co = np.empty(len(fr) * 2, dtype=np.float32)
                co[0::2], co[1::2] = fr, v[:, k]
                fc.keyframe_points.foreach_set("co", co)
                fc.keyframe_points.foreach_set("interpolation", [1] * len(fr))   # 直線
                fc.update()
    act.use_frame_range = True
    act.frame_start, act.frame_end = 0, len(Gs) - 1
    act.use_cyclic = clip.loop
    return act


def summary(rig, clip, Gs, rep):
    """1 クリップの数値の要約 (目安: 手首の曲げ 62 度以下・ひねり 100 度以下、滑り 0.05 m/s 以下、伸び切り 0)。"""
    y = [float(g["Hips"][1][1] - g["Root"][1][1]) for g in Gs]
    out = [f"{clip.name}: {clip.frames} コマ, 滑り L/R {slip(rig, clip, Gs)}, 腰の前後 {min(y):.3f}..{max(y):.3f}"]
    up = {}
    for name, ch in rig.chains.items():     # 揺れ骨の先が付け根より上に出た最大 (直立のコマだけ)
        a, b = ch["bones"][0], ch["bones"][-1]
        d = [float((g[b][1] + g[b][0] @ (rig[b].tail - rig[b].head))[2] - g[a][1][2]) for g in Gs if b in g and g[ch["parent"]][0][2, 2] > .5]
        if d and max(d) > .01:
            up[name] = round(max(d), 3)
    if up:
        out.append(f"  付け根より上に出た揺れ骨 {up}")
    out.append("  " + ", ".join(f"{k} {v:.0f}" for k, v in rep.items() if v > .5))
    return "\n".join(out)


def slip(rig, clip, Gs):
    """足が床に着いている間の、床に対する滑り (m/s の最大)。その場で走るクリップは speed を足して測る。"""
    out = {}
    for s in ("Left", "Right"):
        p = np.array([g[s + "Toes"][1] for g in Gs])
        z = p[:, 2] - rig[s + "Toes"].head[2]
        v = np.diff(p[:, :2], axis=0) * FPS
        v[:, 1] -= clip.speed
        on = (z[1:] < .004) & (z[:-1] < .004)
        out[s] = (round(float(np.linalg.norm(v[on], axis=1).max()), 3) if on.any() else None, int(on.sum()))
    return out
