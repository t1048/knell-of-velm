"""クリップの計算: キー -> 姿勢 -> 揺れ骨の物理 -> Blender の Action。"""
import numpy as np
from . import regrip
from .mathx import norm, pchip, rot_between, smoothstep, UP
from .pose import DEFAULTS, Solver, blend_rot, to_local

FPS = 30


class Clip:
    """channels: 指示の名前 -> [(時刻, 値), ...] か、時刻の配列を受けて値を返す関数。
    loop なら最後のコマ = 最初のコマ。speed は「その場で走る」クリップの移動速度 (風と台帳に使う)。
    heading は進む向き (度。0 = 前、90 = 左、-90 = 右、180 = 後ろ)。wind は布が受ける風 (m/s)。無ければ speed から決める。
    drag は、体の移動から布が受ける引きずりの倍率 (短い跳びで裾が上がりすぎるときに下げる)。gust は、はためきの強さ。
    rate は 1 秒のキーの数。転がりのように 1 コマで体が大きく回るクリップは 60 にする (コマの間の布が乱れない)。
    lead は (前のクリップ, つなぐ時刻)。連撃の 2 段目以降で、布が前の技の流れたまま始まるようにする (姿勢は keyed の start で合わせる)。
    weight は布の重さの倍率。移動しないのに上体が大きく倒れるクリップで、裾が流れ続けるときに上げる。
    relax を False にすると、終わりの 1/4 で布を垂れた形へ戻さない (倒れたまま終わる death)。
    cling (0 か 1) を 1 にすると、上体が急に前へ倒れても外套が水平に舞わず、伏せた背では横へ滑らずに尻から垂れる。
    after(rig, Gs, t) は、布の計算の後に揺れ骨などを書き換える関数 (death の小鐘)。
    free は、位置もキーに書く骨の名前 (手から離れる杖など)。書かなければ、位置を持つのは Hips だけ。
    events はゲームへ渡す時刻 (攻撃の判定など)。
    root の移動は、足を床に固定する計算と布の慣性にだけ使い、書き出すときに取り除く
    (体を進めるのはゲームのコード。architecture.md 12.2)。"""

    def __init__(self, name, length, channels, loop=False, speed=0.0, events=None, note="", heading=0.0, wind=None, drag=1.0, gust=.9, rate=FPS, lead=None, weight=1.0, relax=True, after=None, cling=0.0, free=()):
        self.free = free
        self.lead, self.weight, self.relax, self.after, self.cling = lead, weight, relax, after, cling
        self.rate = rate
        self.name, self.length, self.ch, self.loop, self.speed = name, length, channels, loop, speed
        self.events, self.note, self.heading, self.drag, self.gust = events or {}, note, heading, drag, gust
        self.dir = np.array([np.sin(np.radians(heading)), -np.cos(np.radians(heading)), 0.0])
        self.wind = -self.dir * speed * .36 if wind is None else np.asarray(wind, float)

    @property
    def frames(self):
        return int(np.ceil(self.length * self.rate - 1e-6)) + 1

    @property
    def fps(self):
        """コマの間隔の逆数。長さが 1/30 秒で割り切れないクリップは、少し細かく刻んで長さを正確に合わせる。
        Blender の中では整数コマに置き、書き出しの最後に時刻を直す (export.retime)。"""
        return (self.frames - 1) / self.length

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
        self.vmax, self.vup = 4.0, .8                # cling のときの、布の速さの上限と、上向きの上限 (m/s)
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
        self.follow = get("follow", 0)              # 付け根の動きに、遅れずに付いていく割合 (短く軽い布が、落下や振り向きで板のように浮くのを防ぐ)
        self.behind = get("behind", 0)[..., 0] > 0                      # 親の骨から見て背中側に保つ
        # 前の腰布は、同じ側の太ももと膝当てより前に保つ (布の節が裾にしか無く、当たりの形だけでは膝が突き抜けるため)
        self.front = [(i, side) for i, c in enumerate(self.names) for side, tag in (("Left", "FL"), ("Right", "FR")) if c.startswith("Skirt" + tag)]
        self.lap = any(rig.chains[self.names[i]].get("lap") for i, _ in self.front)      # うずくまる体: 腿が腹に付くほど曲がっても、裾を腿の上に寝かせ、後ろへ押し出さない
        self.drape = [bool(rig.chains[c].get("drape")) for c in self.names]       # 腿より長い裾: 腿を上げたとき、膝の先で折れて垂れる (付けないと、腿の面のまま板のように突き出す)
        self.par = [rig.chains[c]["parent"] for c in self.names]
        for i, c in enumerate(self.names):
            bs = [rig[b] for b in rig.chains[c]["bones"]]
            self.rest[i, 0] = bs[0].head
            for j in range(self.n):
                self.rest[i, j + 1] = bs[j].tail if j < len(bs) else self.rest[i, j] + bs[-1].dir * .05
                self.mask[i, j] = j < len(bs)
        self.len = np.linalg.norm(np.diff(self.rest, axis=1), axis=-1)
        self.lying = (self.rest[..., 2] < .05) & np.array([bool(rig.chains[c].get("floor")) for c in self.names])[:, None]      # 床を引く裾: 床に寝ている節は、上体が傾いても床を目指す
        # 隣の列 (同じ布) とは離れすぎない・近づきすぎない
        cloth = [("Cloak" if c.startswith("Cloak") else rig.chains[c].get("pair")) for c in self.names]        # pair = 同じ布の列に付ける名前
        self.pairs = [(i, i + 1) for i in range(C - 1) if cloth[i] and cloth[i] == cloth[i + 1]]
        self.pd = [np.linalg.norm(self.rest[i] - self.rest[j], axis=-1) for i, j in self.pairs]
        rest_G = {n: (np.eye(3), b.head) for n, b in rig.bones.items()}
        A, B, R = self._caps(rest_G)
        d = self._dist(self.rest[:, 1:], A, B)[0]
        self.capr = np.minimum(R[None, None] + self.r[..., None], d - .002)     # 基準で触れている所は、その距離を保つ

        self.thigh_r = [np.minimum(.095 * rig.girth, self._over_thigh(rest_G, s, self.rest[i, 1:])[0] - .002) for i, s in self.front]

    def _over_thigh(self, G, side, x):
        """太ももの軸を通る面から、点 x がどれだけ前へ出ているか。返り値 (距離, 面の向き)。"""
        a, b = G[side + "UpperLeg"][1], G[side + "LowerLeg"][1]
        lat = G["Hips"][0][:, 0]
        n = norm(np.cross(b - a, lat))              # 太もも x 左右の軸 = 前向き
        if self.lap:
            back = G["Hips"][0][:, 1]
            n = norm(n - back * max(0.0, float(n @ back)))
        return (x - a) @ n, n

    def _caps(self, G):
        A = np.array([G[a][1] + G[a][0] @ np.array(o) for a, o, _, _, _ in CAPSULES])
        B = np.array([G[b][1] + G[b][0] @ np.array(o) for _, _, b, o, _ in CAPSULES])
        return A, B, np.array([c[4] for c in CAPSULES]) * self.rig.girth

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
        q = np.einsum("cij,ckj->cki", D, self.rest - H[:, None]) + P[:, None]
        for i, side in self.front if self.lap else ():      # 腿を上げた分だけ、裾の基準の形も腿に付いていく (付け根は腰のまま)
            D[i] = blend_rot(D[i], G[side + "UpperLeg"][0], .9 * self._flex(G, side))
            q[i, 1:] = q[i, 0] + (self.rest[i, 1:] - self.rest[i, 0]) @ D[i].T
            if self.drape[i]:
                k = self._flex(G, side)
                for j in range(1, self.n):
                    d = norm(q[i, j + 1] - q[i, j])
                    q[i, j + 1] = q[i, j] + norm(d * (1 - k) - UP * k + 1e-6) * self.len[i, j]
        if self.lying.any():
            q[..., 2] = np.where(self.lying, self.rest[..., 2], q[..., 2])
            drop = np.maximum(self.rest[:, 0, 2] - q[:, 0, 2], 0)[:, None] * .8 * (self.lying & self.behind[:, None])       # 体が沈んだ分だけ、引き裾の余りが後ろの床へ伸びる
            q += drop[..., None] * norm(D[:, :, 1] * [1, 1, 0])[:, None]
        return q, D

    def _flex(self, G, side):
        """腿を前へ上げている度合い (0..1)。lap の列だけで使う。"""
        return float(smoothstep(.35, .75, norm(G[side + "LowerLeg"][1] - G[side + "UpperLeg"][1]) @ -G["Hips"][0][:, 1])) if self.lap else 0.0

    def run(self, frames, wind=(0, 0, 0), loop=False, warm=1.0, fps=FPS, drag=1.0, gust=.9, lead=(), weight=1.0, relax=True, cling=0.0):
        """frames: G の並び。返り値は節点の位置 (コマ, 列, 節, 3)。"""
        n = len(frames)
        if loop:
            seq = list(frames[:-1]) * 3 + [frames[-1]]
        else:
            lead = list(lead)
            seq = [(lead or frames)[0]] * int(warm * fps) + lead + list(frames)
            warm = int(warm * fps) + len(lead)
        tg = [self.targets(g) for g in seq]
        caps = [self._caps(g)[:2] for g in seq]
        roots = [g["Root"][1] for g in seq]
        H = np.stack([self.rig[p].head for p in self.par])
        plane = [[self._over_thigh(g, s, np.zeros(3)) for _, s in self.front] for g in seq]     # (−面の位置, 面の向き)
        thigh = [[(g[s + "UpperLeg"][1], norm(g[s + "LowerLeg"][1] - g[s + "UpperLeg"][1]), np.linalg.norm(g[s + "LowerLeg"][1] - g[s + "UpperLeg"][1])) for _, s in self.front] for g in seq] if any(self.drape) else None
        hips = [(g["Hips"][1], g["Hips"][0]) for g in seq]
        # 腿を前へ上げている度合い (lap の列だけ)。このとき、裾は腿に載って前へ倒れる
        flex = [[self._flex(g, s) for _, s in self.front] for g in seq]
        ymin = (self.rest[..., 1] - H[:, None, 1]) * .45
        x = tg[0][0].copy()
        prev = x.copy()
        dt = 1 / fps / self.sub
        out = [x.copy()]
        W = np.asarray(wind, float)
        flap = float(np.linalg.norm(W)) * gust
        for f in range(1, len(seq)):
            for s in range(self.sub):
                k = (s + 1) / self.sub
                q = tg[f - 1][0] * (1 - k) + tg[f][0] * k
                D = tg[f - 1][1] * (1 - k) + tg[f][1] * k
                sh = (roots[f] - roots[f - 1]) / self.sub * (1 - drag * self.inertia[..., None])
                x, prev = x + sh, prev + sh
                if self.follow.any():
                    mv = (tg[f][0][:, :1] - tg[f - 1][0][:, :1] - (roots[f] - roots[f - 1])) / self.sub * self.follow[..., None]
                    x, prev = x + mv, prev + mv
                v = (x - prev) / dt
                if cling > 0:                                       # 体が急に回ったとき、布が跳ね上がる速さを抑える
                    slow = v * np.minimum(1, self.vmax / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-6))
                    slow[..., 2] = np.minimum(slow[..., 2], self.vup)
                    v = np.where(self.behind[:, None, None], slow, v)       # 腰布まで抑えると、立ち上がりで遅れて体を突き抜ける
                g = -UP - np.einsum("cij,j->ci", D, -UP)
                acc = self.stiff[..., None] * (q - x) * 2.2 + self.grav[..., None] * weight * g[:, None] + self.damp[..., None] * (W - v)
                if flap > 0:                                  # 布のはためき
                    tt = (f + k) / fps
                    ph = np.arange(len(self.names))[:, None] * 1.7 - np.arange(self.n + 1)[None] * 1.1
                    w0 = 2 * np.pi * 2 / ((n - 1) / fps)    # ループ 1 回で 2 回波打つ (つなぎ目が合う)
                    acc = acc + (np.sin(w0 * tt + ph) * flap)[..., None] * np.array([.5, .8, .5])
                new = x + v * dt + acc * dt * dt
                prev = x.copy()
                new[:, 0] = q[:, 0]
                A = caps[f - 1][0] * (1 - k) + caps[f][0] * k
                B = caps[f - 1][1] * (1 - k) + caps[f][1] * k
                roof = max(A[:, 2].max(), B[:, 2].max()) + .12 * float(smoothstep(.2, .7, hips[f][1][2, 2])) + (.27 * cling if hips[f][1][2, 1] > .5 else 0)        # 体のいちばん高い所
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
                    # 背中側の向き。前かがみの間は半分だけ水平へ寄せ、布が背中から離れて垂れられるようにする
                    flat = norm(D[:, :, 1] * [1, 1, 0])
                    w = .5 * smoothstep(-.1, .35, D[:, 2, 2])[:, None]
                    bk = norm(flat * w + D[:, :, 1] * (1 - w))
                    push = np.maximum(ymin - np.einsum("ckj,cj->ck", new - head[:, None], bk), 0) * self.behind[:, None]
                    # 伏せている度合い。このときは背中側へ押さず、尻から先を垂らす (体との当たりが布を支える)
                    lie = cling * (smoothstep(.75, .25, D[:, 2, 2]) * smoothstep(0, .4, D[:, 2, 1]))[:, None] * self.behind[:, None]
                    mv = (push * (1 - lie))[..., None] * bk[:, None]
                    new += mv
                    prev += mv * min(cling, 1)                      # 押した分を勢いにしない
                    # 腰より下は、尻より後ろに保つ
                    hp, hb = hips[f - 1][0] * (1 - k) + hips[f][0] * k, hips[f - 1][1] * (1 - k) + hips[f][1] * k
                    if hb[2, 2] > .3:
                        below = np.clip((.20 - (new[..., 2] - hp[2])) / .20, 0, 1)
                        push = np.maximum((.150 + .045 * min(cling, 1)) * below - (new - hp) @ norm(hb[:, 1]), 0) * self.behind[:, None] * (below > 0)
                        mv = (push * (1 - lie))[..., None] * norm(hb[:, 1])
                        new += mv
                        prev += mv * min(cling, 1)
                    if cling > 0:                                   # 尻より上は、腰の板の上に載せる
                        q2 = new - hp
                        over = smoothstep(-.26, -.12, q2 @ hb[:, 2]) * lie * np.minimum(np.arange(self.n + 1), 1)
                        mv = (np.maximum(.235 - q2 @ hb[:, 1], 0) * over)[..., None] * hb[:, 1]
                        new += mv
                        prev += mv
                    if cling > 0 and hb[2, 2] > .3:                 # 腰が急に回っても、後ろの腰布は外套より内側に保つ
                        q2 = (new - hp) @ norm(hb[:, 1])
                        mv = (np.maximum(q2 - np.maximum(self.rest[..., 1], .10), 0) * ~self.behind[:, None] * (np.arange(self.n + 1) > 0))[..., None] * norm(hb[:, 1])
                        new -= mv
                        prev -= mv
                    if cling > 0 and hb[2, 1] > .5:                 # 伏せているとき、腰布は外套の下に収める
                        q2 = (new - hp) @ hb[:, 1]
                        mv = (np.maximum(q2 - .11, 0) * ~self.behind[:, None] * (np.arange(self.n + 1) > 0))[..., None] * hb[:, 1]
                        new -= mv
                        prev -= mv
                    if cling > 0:                                   # 伏せた背に乗った外套は、布の摩擦で横へ滑らない。腰の左右の位置を保つ
                        lat = norm(hb[:, 0])
                        side = (new - hp) @ lat - self.rest[..., 0]
                        mv = ((side - np.clip(side, -.05, .05)) * lie * np.minimum(np.arange(self.n + 1) * .5, 1))[..., None] * lat
                        new -= mv
                        prev -= mv
                    stand = float(smoothstep(.2, .7, hb[2, 2]))         # 転がりの間は、前の腰布も後ろと同じ扱いにする
                    for m, ((i, _), r0, (d0, n0), (d1, n1)) in enumerate(zip(self.front, self.thigh_r, plane[f - 1], plane[f])):
                        nn = norm(n0 * (1 - k) + n1 * k)
                        mv = np.maximum(r0 - (new[i, 1:] @ nn + d0 * (1 - k) + d1 * k), 0)[:, None] * nn * stand
                        if self.drape[i]:                   # 膝より先では、腿の面で押さない (すねとの当たりは CAPSULES が見る)
                            a, u, ln = thigh[f][m]
                            mv = mv * smoothstep(ln + .16, ln + .02, (new[i, 1:] - a) @ u)[:, None]
                        new[i, 1:] += mv
                        prev[i, 1:] += mv                      # 押した分は勢いにしない (裾が跳ね上がるため)
                        lat = norm(hips[f - 1][1][:, 0] * (1 - k) + hips[f][1][:, 0] * k)       # 横へは大きく流れない
                        side = (new[i, 1:] - q[i, 1:]) @ lat
                        new[i, 1:] -= (side - np.clip(side, -.05, .05))[:, None] * lat * stand
                    for m, (i, _) in enumerate(self.front if self.lap else ()):
                        fx = flex[f - 1][m] * (1 - k) + flex[f][m] * k
                        if fx > 0:
                            mv = np.maximum((new[i, 1:] - new[i, 0]) @ hb[:, 1] + .02, 0)[:, None] * hb[:, 1] * fx * (np.arange(self.n) < 1 if self.drape[i] else np.ones(self.n))[:, None]
                            new[i, 1:] -= mv
                            prev[i, 1:] -= mv
                    tight = 1 - stand                                   # .309 = cos 72 度、.766 = cos 40 度
                    bend = np.where(self.behind, self.cone1 * stand + .5 * tight, np.maximum(self.cone1, tight * .766))   # 外套は体の上でたためるように 60 度まで
                    ref = norm(np.einsum("cij,cj->ci", D, self.rest[:, 1] - self.rest[:, 0]))
                    for j in range(self.n):
                        d = clamp_cone(norm(new[:, j + 1] - new[:, j]), ref, np.maximum(self.cone0, tight * .309) if j == 0 else bend)
                        new[:, j + 1] = new[:, j] + d * self.len[:, j:j + 1]
                        ref = d
                        # 裾は付け根より上へ行かない (体が逆さのときは、体に付いた形の高さまで許すが、体のいちばん高い所は越えない)
                        top = np.maximum(new[:, 0, 2], np.minimum(q[:, j + 1, 2], roof))
                        over = new[:, j + 1, 2] > top
                        if over.any():
                            new[over, j + 1, 2] = top[over]
                            new[over, j + 1] = new[over, j] + norm(new[over, j + 1] - new[over, j]) * self.len[over, j:j + 1]
                        under = new[:, j + 1, 2] < .02                  # 床の下へも行かない。残りの長さは床に寝かせる
                        if under.any():
                            h = np.clip((.02 - new[under, j, 2]) / self.len[under, j], -.999, .999)
                            fl = norm((new[under, j + 1] - new[under, j]) * [1, 1, 0] + [0, 1e-6, 0])
                            new[under, j + 1] = new[under, j] + (fl * np.sqrt(1 - h**2)[:, None] + UP * h[:, None]) * self.len[under, j:j + 1]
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
        if fps > FPS * 1.5:                                 # 速く回る動き: 拘束どうしの取り合いで出る 1 コマの震えを消す
            X = self.settle(X)
        if not relax:                                       # 倒れたまま終わる: 最後の 15% で布の動きを緩め、止める
            m = n - 1
            u = np.arange(n) / m
            s = np.clip((u - .85) / .15, 0, 1)
            f = np.where(u < .85, u, .85 + .15 * (s - s * s / 2)) * m
            i = np.minimum(f.astype(int), m - 1)
            w = (f - i)[:, None, None, None]
            return X[i] * (1 - w) + X[i + 1] * w
        # 終わりは待機へつながるので、最後の 1/4 で垂れた形へ落ち着かせる
        w = smoothstep(.72, 1.0, np.arange(n) / (n - 1))[:, None, None, None]
        return X * (1 - w) + np.stack([t[0] for t in tg[warm:]]) * w

    def settle(self, X, passes=8):
        """節の向き (世界) を時間の方向にならす。長さは保つ。向きが 1 コマで反対になる所は、上を回って返す。"""
        u = norm(np.diff(X, axis=2))
        for _ in range(passes):
            u[1:-1] = norm(u[:-2] + 2 * u[1:-1] + u[2:] + .10 * UP * (np.sum(u[:-2] * u[2:], -1, keepdims=True) < 0))
        u = u * self.len[None, ..., None]
        X = np.concatenate([X[:, :, :1], X[:, :, :1] + np.cumsum(u, axis=2)], axis=2)
        X[..., 2] = np.maximum(X[..., 2], .015)
        return X

    def apply(self, G, X):
        """節点の位置 X を骨の向きに直して G へ足す。"""
        for i, c in enumerate(self.names):
            D = G[self.par[i]][0]
            p = G[self.par[i]][1] + D @ (self.rest[i, 0] - self.rig[self.par[i]].head)
            for j, b in enumerate(self.rig.chains[c]["bones"]):
                bone = self.rig[b]
                to = X[i, j + 1] - X[i, j]
                if self.lying[i].any():                         # 床を引く裾は、向きをならした後も床の下へ行かない
                    u, z = norm(to), np.clip((.02 - p[2]) / self.len[i, j], -.999, .999)
                    if u[2] < z:
                        to = norm(u * [1, 1, 0] + [0, 1e-9, 0]) * np.sqrt(1 - z * z) + UP * z
                D = rot_between(D @ bone.dir, to) @ D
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
    t = np.arange(n) / clip.fps
    if clip.loop:
        t[-1] = 0.0
    c = clip.sample(t)
    Gs = [solver.solve({k: v[i] for k, v in c.items()}) for i in range(n)]
    ride(rig, clip, Gs)
    if sway is not None and sway.names:
        lead = []
        if clip.lead:
            before, at = clip.lead
            k = int(at * clip.fps)
            c = before.sample(np.append(at - np.arange(k, 0, -1) / clip.fps, at))
            gone = c["root"][-1].copy()
            for f in ("root", "footL", "footR"):
                c[f] = c[f] - gone
            report = dict(solver.report)
            lead = [solver.solve({f: v[i] for f, v in c.items()}) for i in range(k)]
            solver.report = report
        X = sway.run(Gs, wind=clip.wind, loop=clip.loop, fps=clip.fps, drag=clip.drag, gust=clip.gust, lead=lead, weight=clip.weight, relax=clip.relax, cling=clip.cling)
        for g, x in zip(Gs, X):
            sway.apply(g, x)
    if solver.regrip is not None:                   # 布の後に行う。布は少しの腕の違いで大きく変わるので、握りを直しても布は変えない
        regrip.fit(rig, clip, solver, Gs)
    if clip.after:
        clip.after(rig, Gs, t)
    return Gs, dict(solver.report)


def ride(rig, clip, Gs):
    """背負った物 (rig.riders) を、親の向きから少し遅らせる。"""
    n = len(Gs)
    for name, r in rig.riders.items():
        D = [g[r["parent"]][0] for g in Gs]
        S, k = D[0], 1 - np.exp(-1 / (clip.fps * r["lag"]))
        for i in (list(range(n - 1)) * 2 if clip.loop else []) + list(range(n)):
            S = blend_rot(S, D[i], k)
            far = np.degrees(np.arccos(np.clip((np.trace(S.T @ D[i]) - 1) / 2, -1, 1)))
            if far > r["most"]:
                S = blend_rot(S, D[i], 1 - r["most"] / far)
            Gs[i][name] = (S, Gs[i][name][1])
        if clip.loop:
            Gs[-1][name] = Gs[0][name]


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
        if n == "Hips" or n in clip.free:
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


# 持ち物の端の点 (武器の骨の座標)。主人公の直剣と盾
HELD = [("WeaponR", "剣先", [(0, .926, 0)]), ("WeaponL", "盾の縁", [(-.23, -.39, 0), (.23, -.39, 0), (0, .355, 0)])]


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
    low = {}
    for bone, name, pts in HELD:            # 持ち物が床へ刺さる深さ
        b = rig[bone]
        z = [min(float((g[bone][1] + g[bone][0] @ b.R @ np.array(q))[2]) for q in pts) for g in Gs]
        if min(z) < -.005:
            low[name] = f"{min(z) * 1000:.0f} mm (コマ {int(np.argmin(z))})"
    if low:
        out.append(f"  床より下 {low}")
    out.append("  " + ", ".join(f"{k} {v:.0f}" for k, v in rep.items() if v > .5))
    return "\n".join(out)


def slip(rig, clip, Gs):
    """足が床に着いている間の、床に対する滑り (m/s の最大)。その場で走るクリップは speed を足して測る。"""
    out = {}
    for s in ("Left", "Right"):
        p = np.array([g[s + "Toes"][1] for g in Gs])
        z = p[:, 2] - rig[s + "Toes"].head[2]
        v = np.diff(p[:, :2], axis=0) * clip.fps + clip.dir[:2] * clip.speed
        on = (z[1:] < .004) & (z[:-1] < .004)
        out[s] = (round(float(np.linalg.norm(v[on], axis=1).max()), 3) if on.any() else None, int(on.sum()))
    return out
