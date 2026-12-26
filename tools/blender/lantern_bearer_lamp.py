"""灯持ちの提灯: 左手の道筋を世界の位置で決め、床へ入らないように置く道具と、灯の位置の計算。lantern_bearer_clips・lantern_bearer_attacks・check_lamp.py が使う。
ループする動きの揺れは kov/anim.py の Sway、1 回きりの動きの揺れは swing が計算する (どちらも骨 Lamp_1 の振り子)。
"""
import numpy as np
from kov import anim, pose
from kov.clips import pin
from kov.mathx import norm, rot, rot_between, smoothstep, UP
from lantern_bearer_model import CHAIN, FLAME, LAMP_LOW

LOW = CHAIN + FLAME + LAMP_LOW                              # 握りの下の輪から、提灯の底の先まで (m)
STAND = LOW + .092                                          # 提灯の底が床に着く、左手 (握り) の高さ
EDGE = [(CHAIN + .02, .115), (CHAIN + FLAME + .10, .075), (LOW, .012)]      # 輪からの距離と太さ: 傘の縁、底の縁、底の先


def carry(m, clip, path, shield=None, elbow=None, weight=None):
    """共通の動き (kov/shared_hits.py) の左手を、提灯を守る道筋に差し替える。値は体の中心から見た世界の位置。"""
    L = clip.length
    pin(m.solver, clip.ch, L, weight or [(0, 1), (L, 1)], handL=path, shield=shield or [(0, (0, 0, 1)), (L, (0, 0, 1))], elbowL=elbow or [(0, (.6, .5, -.6)), (L, (.6, .5, -.6))])
    clip.ch.pop("gripL", None)
    if not clip.loop:
        clip.after = swing()
    return clip


def low(p, u):
    """提灯のいちばん低い所の高さ。p = 輪の位置、u = 垂れる向き。"""
    return min(p[2] + u[2] * s - r * np.sqrt(max(0, 1 - u[2]**2)) for s, r in EDGE)


REST = norm([.0, .0, -1])                                   # 待機の始まりで、提灯が垂れる向き


def swing(air=2.2, most=80.0, home=(.70, .98), first=None):
    """1 回きりのクリップの提灯を、手の輪から下がる振り子として動かす関数 (Clip の after に渡す)。
    共通の揺れ骨は、終わりを「手に付いた形」へ戻すので、傾けて握る提灯は斜めのまま止まる。ここでは待機と同じ真下の向きへ収め、床にも入れない。
    air: 空気の抵抗 (1/秒)。大きいほど早く止まる。技ごとに選ぶ。most: 真下から振れてよい角度 (度)。
    home: 真下へ収め始める・収め終わる時刻 (長さに対する割合)。first: (前のクリップ, 秒)。その時刻の揺れの続きから始める。"""
    def after(rig, Gs, t):
        bone = rig["Lamp_1"]
        hand, own = rig["LeftHand"], CHAIN + FLAME
        P = [g["LeftHand"][1] + g["LeftHand"][0] @ (bone.head - hand.head) for g in Gs]
        sub, v = 24, np.zeros(3)
        x = P[0] + REST * own
        if first:
            u, v = hang_at(rig, *first)
            x = P[0] + u * own
        side, U = np.array([.8, -.6, 0]), []
        for i in range(len(Gs)):
            for k in range(sub if i else 0):
                dt = (t[i] - t[i - 1]) / sub
                q = P[i - 1] + (P[i] - P[i - 1]) * (k + 1) / sub
                touch = low(q, norm(x - q)) < .004                      # 底が床に触れている間は、摩擦で揺れない
                new = x + (v + np.array([0, 0, -9.8]) * dt) * dt
                u = norm(new - q)
                flat = u * [1, 1, 0]
                side = norm(flat) if np.linalg.norm(flat) > .08 else side
                if u[2] > -np.cos(np.radians(most)):                    # 手より上へは回らない (腕と頭巾に当たるため)
                    u = side * np.sin(np.radians(most)) - UP * np.cos(np.radians(most))
                u = lift(q, u, side)
                new = q + u * own
                v = (new - x) / dt * (1 - min(.9, (16 if touch else air) * dt))
                x = new
            U.append(norm(x - P[i]))
        w = smoothstep(*home, t / t[-1])
        for i, g in enumerate(Gs):
            u = lift(P[i], norm(U[i] * (1 - w[i]) + REST * w[i]), side)
            D = g["LeftHand"][0]
            g["Lamp_1"] = (rot_between(D @ bone.dir, u) @ D, P[i])
    return after


def hang_at(rig, clip, at):
    """clip の at 秒の、提灯の (垂れる向き, 炎の速さ)。"""
    Gs = anim.build(rig, clip, pose.Solver(rig))[0]
    i, bone = int(round(at * clip.fps)), rig["Lamp_1"]
    (D, p), q = Gs[i]["Lamp_1"], [flame(rig, g) for g in Gs[i - 1:i + 1]]
    return D @ bone.dir, (q[1] - q[0]) * clip.fps


def lift(p, u, side):
    """提灯が床へ入るときは、底が床に触れる角度まで side の側へ倒した向きを返す。"""
    if low(p, u) >= .002:
        return u
    axis = np.cross(u, side)
    axis = norm(axis) if np.linalg.norm(axis) > 1e-4 else norm(np.cross(-UP, side))
    for a in np.radians(np.arange(1, 121)):
        if low(p, rot(axis, a) @ u) >= .002:
            break
    return rot(axis, a) @ u


def flame(rig, g):
    """炎の真ん中 (世界)。"""
    D, p = g["Lamp_1"]
    return p + D @ rig["Lamp_1"].dir * (CHAIN + FLAME)
