"""敵・ボス・NPC で共用する動きの土台: 体の癖 (Manner)、クリップの組み立て (act)、待機 (idle)、歩き・走り (gait)。
ひるみ・よろけ・致命を受ける・死亡は shared_hits.py。手本は risen_folk_clips.py。

腕の値は「胸から見て、上下は世界、前後左右は胸の左向きにだけ付いてくる」座標 (水平の胸の座標) で書く。
だから猫背でも前へ折れていても、(0, 0, -.6) は必ず真下になる。act が胸の座標へ直す。
"""
from dataclasses import dataclass, field, replace

import numpy as np

from .anim import Clip, cyclic
from .clips import add, keyed, locomotion
from .mathx import norm, ortho, pchip, rot, smoothstep, UP
from .pose import Solver, basis
from .rig import Rig

ARMS = ("handR", "blade", "elbowR", "handL", "shield", "elbowL")
# 素手で力なく垂らした腕の向き (親指は前、手の甲は外、肘は後ろ)
LIMP = dict(blade=(.25, -1, -.15), elbowR=(-.7, .7, 0), shield=(.85, -.55, .05), elbowL=(.7, .7, 0))


@dataclass
class Manner:
    """体格と癖。値を変えるだけで、同じ動きが別の敵の動きになる。長さの値は身長 1.8 m の体で書く (脚の長さに合わせて伸び縮みする)。"""
    rig: Rig                                # 体格。骨の長さは rig.build
    hunch: float = 12.0                     # 猫背。腰と背骨の前傾の合計 (度)
    crouch: float = .055                    # 膝の緩み。腰を落とす量 (m)
    skew: float = 0.0                       # 左右の崩れ (体のねじれと傾き)。1 = 潮起きの民
    head: tuple = (4, 0, 0)                 # 頭の向き (世界。前傾, 左向き, 左かしげ)
    step: tuple = (-.17, .10)               # 立ち姿の足の前後 (左, 右)。負が前
    width: float = .120                     # 立ち姿の足の左右
    toes: tuple = (10, -24)                 # 足先の向き (左, 右)
    hang: tuple = (0.0, 0.0)                # 腕の垂れ (右, 左)。1 = 力なく真下へ、0 = hold の構え
    hold: dict = field(default_factory=dict)    # 武器・盾の構え (水平の胸の座標)。素手で両腕を垂らすなら書かない
    limp: dict = field(default_factory=dict)    # 腕が垂れたときの武器・盾の向き。書かない分は LIMP
    tip: float = .93                        # 右手の武器の、握りから先までの長さ (m)。垂れたときに先が床へ入らないよう寝かせる
    upright: tuple = ()                     # 盾の上を向ける向き (胸の座標)。(0, 0, 1) なら、前腕が傾いても腕が垂れても、背の高い盾が縦のまま。書かなければ前腕に合わせて傾く
    slack: float = 1.0                      # upright の盾を、腕が垂れきったときにどれだけ縦に保つか。小さいほど手首が楽になり、盾が傾いて下がる。1 より小さくすると、床に置いた手では盾の表が lay を向く
    lay: tuple = (0, 0, 1)                  # 床に置いた盾の表の向き (世界)
    edge: tuple = ()                        # 盾の四隅 (骨 WeaponL の座標)。書くと、盾の縁が床へ入る所で、手を持ち上げる
    rest: dict = field(default_factory=dict)    # 倒れて床に投げ出す手の位置 {"heap": (右, 左), "fall": (右, 左)}。体の中心から見た世界の値 (身長 1.8 m)。書かなければ素手の置き方
    pole: float = 0.0                       # 両手武器: 左手が握る所。右手の握りから刃先の向きへ何 m (負 = 石突きの側)。0 なら片手
    butt: float = 0.0                       # 両手武器: 右手の握りから石突きまで (m)。0 でないと倒れない相手になる: 崩れでは武器を杖にして片膝で耐え、致命の後も立ち直る (鐘割り・ボス)
    loose: float = .25                      # 腕の遅れ。0 = 体に付いて動く、1 = 振り子のように遅れて揺れる
    drag: tuple = (0.0, 0.0)                # 足の引きずり (左, 右)。1 = 床を擦って運ぶ
    sway: float = 1.0                       # 待機と歩きの左右の揺れ
    breath: float = 1.0                     # 息の大きさ
    weight: float = 1.0                     # 重さ。大きいほど、ひるみが小さく、倒れるのが遅い

    def __post_init__(self):
        b = self.rig.build
        self.k = (b.thigh + b.shin + b.ankle) / .915          # 長さの倍率
        self.solver = Solver(self.rig)
        n = np.linalg.norm(self.rig["WeaponR"].head - self.rig["RightHand"].head)
        self.arm = b.arm + b.forearm + n                      # 肩から握りの中心まで
        h, s, k = self.hunch, self.skew, self.k
        self.stance = dict(
            hips=(.010 * s, (.0018 * h - .005) * k, -self.crouch * k), hips_rot=(.28 * h, 7 * s, 3 * s), spine=(.72 * h, -8 * s, -5 * s), head=self.head,
            footL=(self.width * k * .9, self.step[0] * k, 0), footR=(-self.width * k * 1.1, self.step[1] * k, 0), footL_rot=(0, self.toes[0], 0), footR_rot=(0, self.toes[1], 0),
            kneeL=(.10 + .004 * abs(self.toes[0]), -1, 0), kneeR=(-.10 - .008 * abs(self.toes[1]), -1, 0))
        if self.upright:
            self.stance["gripL"] = self.upright
        if self.pole:
            self.stance["poleL"] = (1, self.pole)
        self.limp = {**LIMP, **self.limp}

    def but(self, **kw):
        """一部の癖だけを変えた写し。"""
        return replace(self, **kw)

    def off(self, name, *d):
        """構えの値に d を足した値。"""
        return add(self.stance, name, *d)

    def dangle(self, side):
        """垂らした手の位置 (水平の胸の座標)。"""
        s = 1 if side == "L" else -1
        return np.array([s * (self.rig.build.shoulder_w + (.055 if side == "L" else .025)), (-.17 if side == "L" else -.245) * self.arm, -(.90 if side == "L" else .925) * self.arm])

    def arms(self, hang):
        """腕の指示 6 つの値。hang = (右, 左) の垂れ具合。"""
        out = {}
        for i, S in enumerate("RL"):
            for k in (("handR", "blade", "elbowR") if S == "R" else ("handL", "shield", "elbowL")):
                low = self.dangle(S) if k.startswith("hand") else norm(self.limp[k])
                up = self.hold.get(k)
                w = 1.0 if up is None else float(np.clip(hang[i], 0, 1))
                up = low if up is None else np.asarray(up, float) if k.startswith("hand") else norm(up)
                out[k] = low * w + up * (1 - w)
        return out


def _follow(t, X, pull=1.5, damp=.45):
    """目標 X に、ばねで付いていく点 (腕の振り子)。上下は遅れを小さくする。"""
    w = 2 * np.pi * np.array([pull, pull, pull * 2.2])
    x, v, out, sub = X[0].copy(), np.zeros(3), [X[0].copy()], 4
    for i in range(1, len(t)):
        h = (t[i] - t[i - 1]) / sub
        for s in range(sub):
            q = X[i - 1] + (X[i] - X[i - 1]) * (s + 1) / sub
            v = v + (w * w * (q - x) - 2 * damp * w * v) * h
            x = x + v * h
        out.append(x.copy())
    return np.array(out)


def _unturn(m, g, side, d, pole, most=70.0):
    """素手の親指 (右) か手の甲 (左) の向き d を、前腕から自然に決まる向きから most 度以内に収める。"""
    ua, la, w = m.rig[side + "UpperArm"], m.rig[side + "LowerArm"], m.rig["Weapon" + side[0]]
    ps, el, wr = (g[side + n][1] for n in ("UpperArm", "LowerArm", "Hand"))
    fore, hinge = norm(wr - el), np.cross(norm(el - ps), norm(wr - el))
    if np.linalg.norm(hinge) < .02:                        # 腕が伸び切ったとき (pose.py と同じ決め方)
        hinge = ortho(np.cross(norm(el - ps), -norm(pole)), fore)
    Dl = basis(fore, norm(hinge)) @ basis(la.dir, norm(np.cross(ua.dir, la.dir))).T
    n = ortho(Dl @ w.R[:, 1 if side == "Right" else 2], fore)
    along = float(np.dot(d, fore))
    p = d - fore * along
    a = np.arctan2(np.dot(np.cross(n, p), fore), np.dot(n, p))
    b = np.clip(a, -np.radians(most), np.radians(most))
    return fore * along + rot(fore, b) @ n * np.linalg.norm(p)


def _knees(m, ch, t, c, low=.070):
    """膝が床へ入る所では、膝を外へ逃がして床の上に載せる。つま先を上げた足は、かかとが床に着く高さまで浮かせる。"""
    for S, side in (("L", "Left"), ("R", "Right")):
        pit = np.radians(np.minimum(c[f"foot{S}_rot"][:, 0], 0))
        if pit.min() < -.01 and not callable(ch["foot" + S]):
            c["foot" + S][:, 2] = np.maximum(c["foot" + S][:, 2], -.17 * m.k * np.sin(pit))
            ch["foot" + S] = list(zip(t, c["foot" + S]))
        out, fixed = [], False
        for i in range(len(t)):
            pole, r = norm(c["knee" + S][i]), low * m.k
            g = m.solver.solve({k: v[i] for k, v in c.items()}, "legs")
            hp, kn, an = (g[side + n][1] for n in ("UpperLeg", "LowerLeg", "Foot"))
            if kn[2] < r:
                u = norm(an - hp)
                mid = hp + u * np.dot(kn - hp, u)
                p = kn - mid
                turns = np.radians(np.arange(0, 181, 3))
                best = next((a for b in turns for a in (b, -b) if (mid + rot(u, a) @ p)[2] >= r), None)
                if best is None:                             # どう回しても届かないなら、いちばん高い向き
                    best = max(np.concatenate([turns, -turns]), key=lambda a: (rot(u, a) @ p)[2])
                yaw = rot(UP, np.radians(c[f"foot{S}_rot"][i][1]) * .6)
                pole, fixed = yaw.T @ g["Hips"][0].T @ norm(rot(u, best) @ p), True
            out.append(pole)
        if fixed:
            ch["knee" + S] = list(zip(t, out))


def act(m, name, L, body, arms=None, hang=None, loose=None, reach=None, floor=.095, loop=False, start=None, **kw):
    """クリップを 1 つ組み立てる。
    body: keyed と同じ (腰・背骨・頭・足。値は絶対値。構えに足すなら m.off)。loop のときは、時刻の配列を受ける関数。
    arms: 腕の指示 -> [(秒, 値), ...] か関数 (水平の胸の座標)。値が None の所と、書かない指示は、hang で決まる腕。
          gripL (盾の上の向き。長さ 0..1 が縦を守る割合) も書ける。Manner.upright のある相手だけ。
    hang: [(秒, 右, 左), ...] 腕の垂れの時間変化。無ければ m.hang。loose: 数か [(秒, 値), ...]。
    reach: {"R": ([(秒, 0..1), ...], [(秒, 位置), ...]), ...} 手を世界の位置 (root から見て) へ置く。床に突いた手、傷を押さえる手。
    start: (体の指示の辞書)。構えでなく、その姿勢から始める (伏せからの起き上がり)。"""
    ch = {**{k: [(0, v)] for k, v in m.stance.items()}, **body} if loop else keyed(m.stance, L, body, start={**m.stance, **start} if start else None)
    n = (Clip(name, L, {}).frames - 1) * (2 if L < 2 else 1) + 1
    t = np.linspace(0, L, n)
    if hang is None:
        hg = np.tile(np.asarray(m.hang, float), (n, 1))
    else:
        hg = pchip([a[0] for a in hang], [a[1:] for a in hang], t)
    base = {k: np.array([v[k] for v in [m.arms(h) for h in hg]]) for k in ARMS}
    goal = {}
    for k in ARMS:
        a = (arms or {}).get(k)
        if a is None:
            goal[k] = base[k]
        elif callable(a):
            goal[k] = np.asarray(a(t), float)
        else:                                               # None の所は、その時刻の垂れた腕へ戻る
            T = [x for x, _ in a]
            w = pchip(T, [0. if v is None else 1. for _, v in a], t) if len(T) > 1 else np.full(n, 0. if a[0][1] is None else 1.)
            near = [v if v is not None else min((x for x in a if x[1] is not None), key=lambda x: abs(x[0] - q))[1] for q, v in a]
            near = near if k.startswith("hand") else [norm(v) for v in near]
            goal[k] = base[k] * (1 - w)[:, None] + pchip(T, near, t) * w[:, None]
    c = Clip(name, L, ch).sample(t)
    G = [m.solver.solve({k: v[i] for k, v in c.items()}, "torso") for i in range(n)]
    D = [g["UpperChest"][0] for g in G]
    chest = np.array([g["UpperChest"][1] + g["UpperChest"][0] @ (m.solver.chest0 - m.rig["UpperChest"].head) - g["Root"][1] for g in G])
    yaw = [rot(UP, np.radians(a)) for a in c["hips_rot"][:, 1] + c["spine"][:, 1]]
    lo = m.loose if loose is None else loose
    lo = np.full(n, float(lo)) if np.ndim(lo) == 0 else pchip(*zip(*lo), t)
    low = {}
    for S in "RL":
        X = chest + np.array([Y @ v for Y, v in zip(yaw, goal["hand" + S])])
        if lo.max() > 0:
            if loop:
                F = _follow(np.concatenate([t[:-1] + L * i for i in range(4)] + [[4 * L]]), np.concatenate([X[:-1]] * 4 + [X[:1]]))[-n:]
                F[0] = F[-1]
            else:
                F = _follow(t, X)
            X = X * (1 - lo)[:, None] + F * lo[:, None]
        if reach and S in reach:
            w, p = reach[S]
            w = pchip(*zip(*w), t)[:, None]
            X = X * (1 - w) + (np.tile(np.asarray(p[0][1], float), (n, 1)) if len(p) == 1 else pchip([a for a, _ in p], [b for _, b in p], t)) * w
        joint = m.rig[("Right" if S == "R" else "Left") + "UpperArm"].head - m.solver.chest0
        for i in range(n):                                  # 腕の長さの中に収める
            v = X[i] - chest[i] - D[i] @ joint
            far = np.linalg.norm(v)
            X[i] -= v * max(0, 1 - .985 * m.arm / far)
        X[:, 2] = np.maximum(X[:, 2], floor)                # 手は床の下へ行かない
        low[S] = X[:, 2].copy()
        ch["hand" + S] = list(zip(t, np.array([d.T @ (x - q) for d, x, q in zip(D, X, chest)])))
    for k in ARMS:
        if not k.startswith("hand"):
            ch[k] = list(zip(t, np.array([d.T @ (Y @ v) for d, Y, v in zip(D, yaw, goal[k])])))
    E = np.tile(np.asarray(m.hold.get("edge", (0, 0, 0)), float), (n, 1))       # 刃の向き (水平の胸の座標)。書かなければ前腕から自然に決まる
    if arms and arms.get("edge") is not None:
        E = pchip([a for a, _ in arms["edge"]], [b for _, b in arms["edge"]], t) if len(arms["edge"]) > 1 else np.tile(np.asarray(arms["edge"][0][1], float), (n, 1))
    E = np.array([d.T @ (Y @ e) for d, Y, e in zip(D, yaw, E)])
    ch["edge"] = list(zip(t, E))
    G0, hand0 = None, np.array([v for _, v in ch["handL"]])
    if m.upright and (m.slack < 1 or (arms or {}).get("gripL")):                # 縦に持つ盾が、腕と一緒に傾く
        home = yaw[0].T @ D[0] @ norm(m.upright) if start is None else UP
        ks = (arms or {}).get("gripL") or [(0, None)]
        G0 = pchip([a for a, _ in ks], [home if v is None else v for _, v in ks], t) if len(ks) > 1 else np.tile(home if ks[0][1] is None else np.asarray(ks[0][1], float), (n, 1))
        G0 = np.array([d.T @ (Y @ v) for d, Y, v in zip(D, yaw, G0)]) * (1 - np.clip(hg[:, 1:2], 0, 1) * (1 - m.slack))
        ch["gripL"] = list(zip(t, G0))
    up = np.zeros(n)                                        # 盾の縁が床へ入る分だけ、手を持ち上げる高さ
    for f in range(5 if m.edge else 2):                     # 手の向き: ひねりすぎを戻し、床に着いた手は平らに置く
        c = Clip(name, L, ch).sample(t)
        new, lay = {k: [] for k in ("blade", "shield", "edge")}, []
        for i in range(n):
            g = m.solver.solve({k: v[i] for k, v in c.items()}, "arms")
            for S, side, k, h in (("R", "Right", "blade", "blade"), ("L", "Left", "shield", "shield")):
                d = D[i] @ c[k][i]
                if h not in m.hold:
                    d = _unturn(m, g, side, d, D[i] @ c["elbow" + S][i])
                elif S == "R":
                    d, z = norm(d), (.03 - g["WeaponR"][1][2] + g["Root"][1][2]) / m.tip
                    if d[2] < z and z > -1:
                        d = norm(d * [1, 1, 0]) * np.sqrt(1 - min(z, .9)**2) + UP * z
                w = float(1 - smoothstep(.17, .28, low[S][i])) if S == "L" and m.edge else float(1 - smoothstep(.115, .22, g["Weapon" + S][1][2] - g["Root"][1][2]))
                fore = norm((g[side + "Hand"][1] - g[side + "LowerArm"][1]) * [1, 1, 0] + [0, -1e-4, 0])
                flat = norm(m.lay) if S == "L" else np.cross(UP, fore) if h not in m.hold else norm(d * [1, 1, 0])
                new[k].append(D[i].T @ (norm(d) * (1 - w) + flat * w))
                if S == "L":
                    lay.append(1 - w)
                if S == "R":
                    new["edge"].append(D[i].T @ fore * w + E[i] * (1 - w))
        for k, v in new.items():
            ch[k] = list(zip(t, v))
        if G0 is not None:                                  # 床に置いた盾は、縦に保たない
            ch["gripL"] = list(zip(t, G0 * np.array(lay)[:, None]))
        if m.edge:
            c = Clip(name, L, ch).sample(t)
            for i in range(n):
                g = m.solver.solve({k: v[i] for k, v in c.items()}, "arms")
                Dl, p = g["WeaponL"]
                z = p[2] + min(float((Dl @ m.rig["WeaponL"].R @ np.asarray(q, float))[2]) for q in m.edge) - g["Root"][1][2]
                up[i] = max(0.0, up[i] + .006 - z)
            more = np.convolve(np.pad(up, 2, "edge"), (.1, .2, .4, .2, .1), "valid")
            ch["handL"] = list(zip(t, np.array([d.T @ (UP * max(a, b)) for d, a, b in zip(D, up, more)]) + hand0))
    _knees(m, ch, t, Clip(name, L, ch).sample(t))
    return Clip(name, L, ch, loop=loop, **{**dict(wind=(0, 0, 0)), **kw})


def idle(m, L, name="idle"):
    """立って待つ。重心が左右へゆっくり流れ、頭と腕が遅れて付いてくる。
    周の 1 倍と 2 倍の波だけで作り、目立つ一瞬の動きを入れない (群れで始まりをずらせば、同じ動きに見えない)。"""
    w, s, b, k = 2 * np.pi / L, m.sway, m.breath, m.k

    def wave(key, a1, a2=(0, 0, 0), lag=0.0):
        base = np.asarray(m.stance[key], float)
        return lambda t: base + np.outer(np.sin(w * np.asarray(t) - lag), a1) + np.outer(np.sin(2 * w * np.asarray(t) - 2 * lag + .9), a2)
    return act(m, name, L, dict(
        hips=wave("hips", (.010 * s * k, .003 * s * k, -.004 * b * k), (.002 * s * k, 0, -.002 * b * k)),
        hips_rot=wave("hips_rot", (.5 * b, 1.2 * s, .75 * s), (0, .3 * s, 0), .3),
        spine=wave("spine", (-2.0 * b, -.9 * s, -.9 * s), (-.9 * b, 0, .3 * s), .15),
        head=wave("head", (1.3 * b, 1.6 * s, .6 * s), (.5 * b, .5 * s, .4 * s), .95),
        shrugR=lambda t: np.outer(np.sin(w * t - .25), (2.0 * b, 0)), shrugL=lambda t: np.outer(np.sin(w * t - .4), (2.0 * b, 0)),
    ), loop=True, loose=min(1, m.loose * 1.4))


def gait(m, L, speed, name="walk_f", heading=0.0, run=False, lean=None, hip_yaw=0.0, chest_yaw=0.0, arms=None, swing=None, head=None, **over):
    """歩く・走る (その場)。接地中の足は speed で後ろへ流れるので滑らない。左足は周の 0%、右足は 50% で着く (足音の時刻もここ)。
    m.drag の足は、つま先を床に擦って運び、着いた後に膝が抜けて体が落ちる。反対の足に乗ったときに体を投げ出して運ぶ。
    lean: 構えに足す前傾 (度)。arms・swing: 腕の位置と、前後の振り (m)。over: locomotion へそのまま渡す値 (両足に効く)。"""
    k, (dl, dr) = m.k, m.drag
    S = .29 if run else .53
    lean = (13 if run else 3) if lean is None else lean
    drop = (m.crouch + (.050 if run else .035)) * k
    travel = speed * L * S
    st = dict(m.stance, handR=(0, 0, 0), handL=(0, 0, 0), blade=(0, -1, 0), shield=(0, -1, 0), elbowR=(0, 1, 0), elbowL=(0, 1, 0))

    def feet(d, toe):
        kw = dict(stance_ratio=S, reach=travel * (.47 if run else .52), width=.075 * k, drop=drop, foot_yaw=abs(toe),
                  lift=((.13 if run else .055) * (1 - d) + (.036 if run else .016) * d) * k, kick=((.30 if run else .13) * (1 - d) + .020 * d) * k, toe_off=(50 - 8 * d), land=(-12 if run else -15) * (1 - d) + 10 * d)
        return locomotion(st, L, speed, heading=heading, hip_yaw=hip_yaw, chest_yaw=chest_yaw, **{**kw, **over}).ch
    a, b = feet(dl, m.toes[0]), feet(dr, m.toes[1])
    w, limp = 2 * np.pi / L, dr - dl                          # limp > 0 なら右足を引きずる
    bad = abs(limp)
    sg = 1 if limp >= 0 else -1
    mid = S * L * .5
    cos = lambda n, at: (lambda t: np.cos(n * w * (np.asarray(t) - at)))
    good = mid if limp >= 0 else mid + L / 2                  # 良いほうの足に乗る時刻
    side, go = np.array([np.cos(np.radians(heading)), np.sin(np.radians(heading)), 0]), np.array([np.sin(np.radians(heading)), -np.cos(np.radians(heading)), 0])
    amp = m.sway * (.55 if run else 1)
    bob = (.026 if run else -.016) * k
    hr, sp, hd = (np.asarray(m.stance[n], float) for n in ("hips_rot", "spine", "head"))
    hd = hd if head is None else np.asarray(head, float)
    tw = (10 if run else 6) * (-1 if abs(heading) > 120 else 1)
    c1, on, two, fall = cos(1, 0), cos(1, mid), cos(2, mid + .02), cos(1, good + L * .30)
    body = dict(
        footL=a["footL"], footL_rot=a["footL_rot"], footR=b["footR"], footR_rot=b["footR_rot"], kneeL=a["kneeL"], kneeR=b["kneeR"],
        hips=lambda t: np.outer(.020 * amp * k * on(t - .02 * L), side) + np.outer(-(m.stance["hips"][1] * .35) + .018 * bad * k * fall(t), go) + np.outer(-drop - bob * two(t) + .016 * bad * k * cos(1, good)(t), UP),
        hips_rot=lambda t: hr * (1, .4, .4) + np.stack([lean * .4 + (1.5 if run else .8) * two(t) + 4.5 * bad * fall(t), hip_yaw - tw * c1(t), 2.6 * amp * on(t) + 2.5 * limp * cos(1, mid + .04 * L)(t)], 1),
        spine=lambda t: sp * (1, .4, .4) + np.stack([lean * .6 - 1.5 * two(t - .03 * L) + 8.5 * bad * fall(t - .05 * L), chest_yaw - hip_yaw + 2.0 * tw * c1(t - .03 * L), -3.4 * amp * on(t - .04 * L) + 3.0 * limp * on(t - .05 * L)], 1),
        head=lambda t: hd + np.stack([1.2 * two(t - .07 * L) + 6.0 * bad * fall(t - .13 * L), 2.0 * c1(t - .06 * L), 2.4 * m.sway * on(t - .14 * L) + 3 * limp * on(t - .16 * L)], 1),
    )
    ar = m.arms(m.hang)
    ar.update({n: np.asarray(v, float) if n.startswith("hand") else norm(v) for n, v in (arms or {}).items()})
    sw = np.asarray(swing if swing is not None else ((.10, .07) if run else (.055, .045)), float) * m.arm / .63
    c0 = cos(1, .04 * L)
    al = {n: (lambda t, v=v: np.tile(v, (len(t), 1))) for n, v in ar.items() if not n.startswith("hand")}
    for S_, s_, q in (("R", 1, sw[0]), ("L", -1, sw[1])):     # 腕は反対の足と一緒に前へ出る
        al["hand" + S_] = lambda t, v=ar["hand" + S_], s_=s_, q=q: v + np.outer(-q * s_ * c0(t), (0, 1, 0)) + np.outer(.25 * q * s_ * c0(t), UP)
    return act(m, name, L, body, al, loop=True, speed=speed, heading=heading, wind=-go * speed * (.30 if run else .22),
               note=f"接地 {S:.2f}、歩幅 {speed * L / 2:.2f} m")
