"""長い武器の太刀筋を、世界の向きで書く道具 (両手武器。左手は pose.py の poleL が柄に付ける)。

向きは (方位, 仰角) の度で書く。方位 0 = 体の正面、+ = 左、−90 = 右、±180 = 後ろ。仰角 0 = 水平、90 = 真上、−は下。
仰角は 90 を越えてよい (越えると、頭の上を通って反対側へ倒れる)。体と胸の向きの分は strike が直すので、体の動きを後から直しても太刀筋は変わらない。
"""
import hashlib
import os

import numpy as np

from . import pose
from .anim import Clip
from .clips import keyed
from .mathx import norm, pchip, rot, smoothstep, UP
from .shared import act


CACHE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "_tmp", "elbows")
CODE = "".join(open(f, encoding="utf8").read() for f in (__file__, pose.__file__))


def go(lunge):
    """root の移動。コードが体を進める量 (data の lunge) と同じ。返り値 (root のキーを作る関数, 進む量のベクトル)。
    1 つの技で何度も進むときは、[(始め, 終わり, 距離), ...] と並べる (イゼルの三連突進)。"""
    if not lunge:
        return (lambda t: np.zeros((len(t), 3))), np.zeros(3)
    if np.ndim(lunge) == 2:
        parts = [go(one) for one in lunge]
        return (lambda t: sum(r(t) for r, _ in parts)), sum(f for _, f in parts)
    a, b, dist = lunge
    f = np.array([0, -dist, 0.])
    return (lambda t: np.outer(np.interp(t, [a, b], [0, 1]), f)), f


def ray(az, el):
    a, e = np.radians(az), np.radians(el)
    return np.stack([np.sin(a) * np.cos(e), -np.cos(a) * np.cos(e), np.sin(e)], -1)


def angles(v):
    """向き -> (方位, 仰角)。"""
    x, y, z = norm(v)
    return float(np.degrees(np.arctan2(x, -y))), float(np.degrees(np.arcsin(z)))


def side(az, el, turn):
    """武器の面の向き。turn 0 = 方位が増える向き (右から左への薙ぎ)、90 = 仰角が増える向き、−90 = 振り下ろし。"""
    a, e, f = np.radians(az), np.radians(el), np.radians(turn)
    u = np.stack([np.cos(a), np.sin(a), 0 * a], -1)
    v = np.stack([-np.sin(a) * np.sin(e), np.cos(a) * np.sin(e), np.cos(e)], -1)
    return u * np.cos(f)[..., None] + v * np.sin(f)[..., None]


def _hush(ks, still, flat):
    """still の各時刻 a (判定の始まり) の前 0.145〜0.04 秒を、ほとんど止まった間にする。その分、振りかぶりは早く終わる。
    元の a−0.062 と a−0.050 の姿勢をキーとして打ち、その 2 つが a−0.145 と a−0.040 に来るように、前後のキーの時刻を直す。
    flat: キーが (秒, 値, 値) の形 (太刀筋) なら True、(秒, 値) なら False。"""
    if callable(ks) or ks is None:
        return ks
    ks = [(k[0], k[1:] if flat else k[1]) for k in ks]
    for a in still:
        full = [k for k in ks if k[1] is not None]
        for q in (a - .062, a - .050):
            near = [max((k for k in ks if k[0] <= q), key=lambda k: k[0], default=None), min((k for k in ks if k[0] >= q), key=lambda k: k[0], default=None)]
            if all(k is not None and k[1] is not None and abs(k[0] - q) > 1e-3 for k in near):
                ks.append((q, tuple(np.atleast_1d(pchip([k[0] for k in full], np.array([np.atleast_1d(k[1]) for k in full], float), q)))))
        ks.sort(key=lambda k: k[0])
        ks = [(float(np.interp(t, [a - .36, a - .062, a - .050, a], [a - .36, a - .145, a - .040, a])) if a - .36 < t < a else t, v) for t, v in ks]
    return [(t, *v) if flat else (t, v) for t, v in ks]


def strike(m, name, L, body, path, face=None, hands=None, world=None, lunge=None, still=(), **kw):
    """武器を振るクリップ。
    path: 武器の向き [(秒, 方位, 仰角), ...]。仰角で頭の上を越えた後は書き方が変わるので、その時刻で区切って [[...], [...]] と並べてよい。
          先頭と末尾に構えの向きを自動で足す (kw の ends=(False, True) などで切れる)。
    face: 面の向き [(秒, side の turn, 効き 0..1), ...]。柄を手の中で回して面を向ける (feather)。効き 0 なら前腕から自然に決まる。
    still: 判定の始まりの時刻の並び。その直前の約 0.1 秒を「止まって見える間」にする (避ける合図)。足と root は変えない。
    wrists (kw): 手首と肘を自動で逃がす手。既定は両手 "RL"。盾の向きを自分で決めるときは "R"。grain (kw): 1 秒に何回選ぶか。軽く速い剣は 30。
    hands: act の arms と同じ (水平の胸の座標)。world: {"handR": [...]} 胸の中心から見て、体の向きによらない座標 (突き)。"""
    root, _ = go(lunge)
    if still:
        body = {k: v if k.startswith("foot") else _hush(v, still, False) for k, v in body.items()}
        path = [_hush(s, still, True) for s in (path if isinstance(path[0], list) else [path])]
        hands, world = ({k: _hush(v, still, False) for k, v in (d or {}).items()} for d in (hands, world))
    ends, wrists, grain = kw.pop("ends", (True, True)), kw.pop("wrists", "RL"), kw.pop("grain", 12)
    body = dict(body, root=root)
    ch = keyed(m.stance, L, {k: v for k, v in body.items()}, start={**m.stance, **kw["start"]} if kw.get("start") else None)
    turn = Clip("turn", L, ch)
    segs = [list(s) for s in (path if isinstance(path[0], list) else [path])]
    yaw0 = m.stance["hips_rot"][1] + m.stance["spine"][1]
    home = (lambda a: (a[0] + yaw0, a[1]))(angles(m.hold["blade"]))
    if ends[0] and segs[0][0][0] > 0:
        segs[0].insert(0, (0, *home))
    if ends[1] and segs[-1][-1][0] < L:
        segs[-1].append((L, *home))

    def yaw(t):
        c = turn.sample(t)
        return c["hips_rot"][:, 1] + c["spine"][:, 1]

    def course(t):
        out = np.zeros((len(t), 2))
        for i, s in enumerate(segs):
            on = t >= s[0][0] - 1e-9 if i else np.ones(len(t), bool)
            out[on] = pchip([k[0] for k in s], [k[1:] for k in s], t[on]) if on.any() else 0
        return out

    def local(v, y):
        return np.stack([rot(UP, np.radians(a)).T @ q for a, q in zip(y, v)])
    arms = dict(hands or {})
    arms["blade"] = lambda t: local(ray(*course(t).T), yaw(t))
    for k, ks in (world or {}).items():
        def fn(t, k=k, ks=ks):
            T = [a for a, _ in ks]
            near = [v if v is not None else rot(UP, np.radians(yaw0)) @ np.asarray(m.hold[k], float) for _, v in ks]
            return local(pchip(T, near, t), yaw(t))
        arms[k] = fn
    clip = act(m, name, L, body, arms, **{"loose": 0, "weight": 1.5, **kw})
    t = np.linspace(0, L, clip.frames)
    for S in wrists:
        elbows(m, clip, t, S, grain)
    if face:
        feather(m, clip, t, face)
    return clip


def elbows(m, clip, t, S, grain=12):
    """手首のひねりと曲げが小さく、肘が胴に入らないように、肘の向きと、手が柄のまわりで回る角度 (turnR・turnL) を選ぶ。
    隣のコマと離れない組を、クリップ全体で選ぶ (動的計画法)。指示した肘の向きに近いほど良いとするので、無理のない所では変わらない。
    選んだ結果は、体格・全部の指示・コードの中身を鍵にして _tmp/elbows/ に控える (何か 1 つでも変われば計算し直す)。"""
    sv, side, s = m.solver, "Right" if S == "R" else "Left", -1 if S == "R" else 1
    A, B = np.meshgrid(np.arange(-120, 121, 30), np.arange(-120, 121, 40), indexing="ij")
    A, B = A.ravel().astype(float), B.ravel().astype(float)
    T = np.linspace(0, clip.length, max(2, int(np.ceil(clip.length * grain)) + 1))       # 1/grain 秒ごとに選び、間は補う
    c = clip.sample(T)
    key = hashlib.sha1((CODE + S + repr(m.rig.build)).encode())
    for k in sorted(c):
        key.update(k.encode() + np.round(c[k], 6).tobytes())
    path = os.path.join(CACHE, key.hexdigest() + ".npy")
    ab = np.load(path) if os.path.exists(path) else _choose(m, c, S, side, s, A, B)
    if not os.path.exists(path):
        os.makedirs(CACHE, exist_ok=True)
        tmp = f"{path[:-4]}_{os.getpid()}.npy"
        np.save(tmp, ab)
        try:
            os.replace(tmp, path)
        except PermissionError:                     # 並行して走る別のクリップが、同じ中身を先に書いている (連撃は前の技も計算する)
            os.remove(tmp)
    ab, c, poles = pchip(T, ab, t), clip.sample(t), []
    for i in range(len(t)):
        v = {k: x[i] for k, x in c.items()}
        poles.append(rot(_axis(m, v, side)[1], np.radians(ab[i, 0])) @ norm(v["elbow" + S]))
    clip.ch["elbow" + S], clip.ch["turn" + S] = list(zip(t, poles)), list(zip(t, ab[:, 1:]))


def _choose(m, c, S, side, s, A, B):
    """elbows の計算の本体。返り値 (コマ, [肘を回す角度, 手を柄のまわりに回す角度])。"""
    sv, T = m.solver, c["hips"]
    cost, wide = np.zeros((len(T), len(A))), .93 * m.rig.build.shoulder_w
    for i in range(len(T)):
        v = {k: a[i] for k, a in c.items()}
        g, u = _axis(m, v, side)
        D, pc = g["UpperChest"]
        chest = pc + D @ (sv.chest0 - m.rig["UpperChest"].head)
        for a in np.unique(A):
            pole = rot(u, np.radians(a)) @ norm(v["elbow" + S])
            for j in np.flatnonzero(A == a):
                sv.report, out = {}, dict(g)
                sv._arm({**v, "elbow" + S: pole, "turn" + S: (B[j],)}, out, side, s, D, pc, chest)
                tw, bend = sv.report[f"wrist{S}_ひねり(度)"], sv.report[f"wrist{S}_曲げ(度)"]
                q = D.T @ (out[side + "LowerArm"][1] - pc)
                deep = max(0.0, 1 - np.hypot(q[0] / wide, q[1] / (wide * .8))) if q[2] < .25 else 0
                cost[i, j] = (max(0, tw - 50) / 22)**2 + (max(0, bend - 50) / 12)**2 + (a / 80)**2 + (B[j] / 80)**2 + 30 * deep**2 + 4 * max(0.0, q[2] - .30)
    sv.report = {}
    move = (((A[:, None] - A[None]) / 45.0)**2 + ((B[:, None] - B[None]) / 45.0)**2)
    best, back = cost[0].copy(), []
    for i in range(1, len(T)):
        k = best[None] + move
        back.append(k.argmin(1))
        best = k.min(1) + cost[i]
    j = [int(best.argmin())]
    for b in back[::-1]:
        j.append(int(b[j[-1]]))
    ab = np.stack([A, B], 1)[j[::-1]]
    ab[1:-1] = (ab[:-2] + 2 * ab[1:-1] + ab[2:]) / 4             # 30 度刻みの段をならす
    return ab


def _axis(m, v, side):
    """(解いた姿勢, 胸から見た肩から手首への向き)。"""
    g = m.solver.solve(v, "arms")
    return g, g["UpperChest"][0].T @ norm(g[side + "Hand"][1] - g[side + "UpperArm"][1])


def feather(m, clip, t, face):
    """武器の面を、振る向きへ向ける。柄を手の中で回す (roll) ので、手首はひねらない。面は裏表が同じとみなし、近いほうへ回す。"""
    c, f = clip.sample(t), pchip([a[0] for a in face], [a[1:] for a in face], t)
    ang = []
    for i in range(len(t)):
        g = m.solver.solve({k: a[i] for k, a in c.items()}, "arms")
        R = g["WeaponR"][0] @ m.rig["WeaponR"].R
        az, el = angles(R[:, 1])
        z = side(np.array(az), np.array(el), np.array(f[i, 0]))
        ang.append(np.degrees(np.arctan2(np.dot(np.cross(R[:, 2], z), R[:, 1]), np.dot(R[:, 2], z))))
    m.solver.report = {}
    ang = np.unwrap(np.array(ang), period=180)
    k = int(np.argmax(f[:, 1] > .05))
    ang -= 180 * np.round(ang[k] / 180)
    clip.ch["roll"] = list(zip(t, ang * np.clip(f[:, 1], 0, 1)))
