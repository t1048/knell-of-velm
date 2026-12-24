"""両手に 1 本ずつ持つ刃の太刀筋を書く道具 (塩の聖女イゼル)。kov/polearm.py の strike は右手の武器 1 本だけなので、左の刃の太刀筋を足した。

向きは (秒, 方位, 仰角) の並び。方位 0 = 正面、+ = 左、−90 = 右、±180 = 後ろ。仰角 90 = 真上、−は下。
  world=True   方位は体の向きによらない (技)。体のねじれを後から直しても、太刀筋は動かない
  world=False  方位は胸の向きから数える (崩れ・致命・登場・撃破。体ごと振り向いても、腕が付いてくる)
手の位置 (hands の handR・handL・elbowR・elbowL) は、いつも水平の胸の座標 (kov/shared.py の先頭)。
"""
import numpy as np
from kov.clips import keyed
from kov.anim import Clip
from kov.mathx import UP, body_rot, norm, pchip, rot
from kov.polearm import _hush, angles, elbows, go, ray
from kov.shared import act


def home(m, side, world):
    """構えの刃の向き (方位, 仰角)。"""
    yaw = m.stance["hips_rot"][1] + m.stance["spine"][1]
    if side == "R":
        az, el = angles(norm(m.hold["blade"]))
        return (az + yaw if world else az), el
    az, el = angles(body_rot(*m.stance["hips_rot"]) @ body_rot(*m.stance["spine"]) @ norm(m.upright))
    return (az if world else az - yaw), el


def sweep(m, name, L, body, right, left, hands=None, lunge=None, still=(), world=True, ends=(True, True), dig=False, wrists="RL", grain=20, **kw):
    """刃 2 本を振るクリップ。
    right・left: 刃の向き。先頭と末尾に構えの向きを自動で足す (ends で切れる)。
    still: 判定の始まりの時刻。その直前の約 0.1 秒を、止まって見える間にする (kov/polearm.py の _hush)。足と root は変えない。
    lunge: 前進。何度も進むなら [(始め, 終わり, 距離), ...]。dig: 刃を床へ突く技だけ True (ほかは、刃の先を床の上に保つ)。"""
    root, _ = go(lunge)
    if still:
        body = {k: v if k.startswith("foot") else _hush(v, still, False) for k, v in body.items()}
        right, left = _hush(right, still, True), _hush(left, still, True)
        hands = {k: _hush(v, still, False) for k, v in (hands or {}).items()}
    body = dict(body, root=root)
    turn = Clip("turn", L, keyed(m.stance, L, body))

    def course(side, ks):
        ks = [tuple(k) for k in ks]
        h = home(m, side, world)
        if ends[0] and ks[0][0] > 0:
            ks.insert(0, (0, *h))
        if ends[1] and ks[-1][0] < L:
            ks.append((L, *h))
        T, A = [k[0] for k in ks], np.array([k[1:] for k in ks], float)

        def at(t):
            t = np.asarray(t, float)
            v = ray(*pchip(T, A, t).T)
            if not world:
                return v
            c = turn.sample(t)
            return np.stack([rot(UP, np.radians(-a)) @ q for a, q in zip(c["hips_rot"][:, 1] + c["spine"][:, 1], v)])
        return at
    R, Lf = course("R", right), course("L", left)
    n = int(np.ceil(L * 60)) + 1
    t = np.linspace(0, L, n)
    V = Lf(t)
    use = m.but(tip=.78) if dig else m                       # 突く技では、右の刃の先が床の下 0.25 m まで入ってよい
    make = lambda V: act(use, name, L, body, {**(hands or {}), "blade": R, "gripL": list(zip(t, V))}, **{"loose": 0, "weight": 1.5, **kw})
    clip = make(V)
    for _ in range(0 if dig else 2):                         # 右の刃は act が床の上に保つ。左も同じにする
        c, low = clip.sample(t), np.zeros(n)
        for i in range(n):
            g = m.solver.solve({k: v[i] for k, v in c.items()}, "arms")
            D, p = g["WeaponL"]
            y = D @ m.rig["WeaponL"].R[:, 1]
            z = np.clip((.035 - p[2] + g["Root"][1][2]) / m.tip, -1, .9)
            low[i] = max(0, z - y[2]) if z > -.999 else 0
        if low.max() < .004:
            break
        low = np.convolve(np.pad(low, 2, "edge"), (.1, .2, .4, .2, .1), "valid").clip(low)
        z = np.clip(V[:, 2] + low, -1, .95)
        flat = V * [1, 1, 0] + [0, -1e-6, 0]
        V = flat / np.linalg.norm(flat, axis=1, keepdims=True) * np.sqrt(1 - z**2)[:, None] + np.outer(z, UP)
        clip = make(V)
    m.solver.report = {}
    f = np.linspace(0, L, clip.frames)
    for S in wrists:
        elbows(m, clip, f, S, grain)
    return clip
