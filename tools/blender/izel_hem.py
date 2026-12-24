"""裾を床の上に寝かせる仕上げ (塩の聖女イゼル。沈王オルドレンのマントも、use() で相手を替えて lay を使う)。
揺れ骨の計算 (kov/anim.py の Sway) は骨の線だけを床の上に保つので、幅のある布は、膝をつく・低く沈む動きで角が床へ入る (最大 14 cm)。
ここでは、形のスクリプトが作った実際の頂点と重みで布の高さを測り、沈んだ所を、その骨の付け根のまわりに持ち上げる (lay)。後ろの裾がかかとの前へ抜ける (heels)、引き裾が祭服の中へ入る (over) のも直す。クリップの after として、布の計算の後に働く。
"""
from functools import lru_cache
from importlib import import_module

import numpy as np
from kov.mathx import UP, norm, rot, rot_between, smoothstep
from kov.pose import blend_rot

CLOTH = ("Skirt", "Train", "Drape")
LOW = .004                                              # 布のいちばん低い所を、床からこの高さに保つ (m)
MODEL = "izel_model"


def use(model, cloth):
    """ほかの相手で lay を使う。model = 形のスクリプトの名前、cloth = 床に寝かせる揺れ骨の名前の頭。"""
    global MODEL, CLOTH
    MODEL, CLOTH = model, cloth
    skin.cache_clear()


@lru_cache(1)
def skin():
    """(布の頂点, 骨の名前, 重み (頂点, 骨), いちばん重い骨の番号)。Blender は要らない。"""
    _, parts = import_module(MODEL).build_parts()
    parts = next(iter(parts.values())) if isinstance(parts, dict) else parts
    names = sorted({n for p in parts for n in p.W})
    V = np.concatenate([p.V for p in parts])
    W, i = np.zeros((len(V), len(names))), 0
    for p in parts:
        for n, w in p.W.items():
            W[i:i + len(p.V), names.index(n)] = w
        i += len(p.V)
    top = W.argmax(1)
    on = np.array([names[k].startswith(CLOTH) for k in top]) & (W.sum(1) > 0)
    W = W[on] / W[on].sum(1, keepdims=True)
    return V[on], names, W, top[on]


def _place(rig, g, V, names, W, at):
    out = np.zeros((len(at), 3))
    for k, n in enumerate(names):
        w = W[at, k]
        if w.any():
            D, p = g[n]
            out += w[:, None] * ((V[at] - rig[n].head) @ D.T + p)
    return out


def _turn(g, bones, i, v):
    """列の i 番目の骨から先を、その付け根のまわりに v (回転ベクトル) だけ回す。"""
    a = float(np.linalg.norm(v))
    if a < 1e-6:
        return
    R, o = rot(v / a, a), g[bones[i]][1]
    for b in bones[i:]:
        D, p = g[b]
        g[b] = (R @ D, o + R @ (p - o))


def lay(rig, Gs, t, loop=False, rounds=14):
    V, names, W, top = skin()
    chains = [c["bones"] for n, c in rig.chains.items() if n.startswith(CLOTH)]
    for back in range(3):                                # 直す → 時間の方向にならす、を 3 回。ならすと少し戻るため
        fix = {b: np.zeros((len(Gs), 3)) for c in chains for b in c}
        for f, g0 in enumerate(Gs):
            g = {n: g0[n] for n in g0}
            near = np.flatnonzero(_place(rig, g, V, names, W, np.arange(len(V)))[:, 2] < .10)
            if not len(near):
                continue
            for _ in range(rounds):
                P, done = _place(rig, g, V, names, W, near), True
                for c in chains:
                    ks = [names.index(b) for b in c]
                    mine = np.flatnonzero(np.isin(top[near], ks) & (P[:, 2] < LOW - .001))
                    if not len(mine):
                        continue
                    # 沈んだ頂点が全部上がるような、列の骨それぞれの小さな回転を、最小二乗で求める
                    w = W[near[mine]][:, ks]
                    share = np.cumsum(w[:, ::-1], 1)[:, ::-1]                  # その骨と、その先の骨の重みの合計
                    A = np.concatenate([share[:, i:i + 1] * np.cross(P[mine] - g[b][1], UP) for i, b in enumerate(c)], 1)
                    A, d = A / np.sqrt(len(mine)), (LOW - P[mine, 2]) / np.sqrt(len(mine))
                    v = np.linalg.solve(A.T @ A + 2e-3 * np.eye(A.shape[1]), A.T @ d).reshape(-1, 3)
                    v *= min(1, .15 / max(np.abs(v).max(), 1e-9))
                    for i, b in enumerate(c):
                        _turn(g, c, i, v[i])
                        fix[b][f] += v[i]
                    done = False
                if done:
                    break
        if max(np.abs(x).max() for x in fix.values()) < .002:
            break
        for c in chains:
            for i, b in enumerate(c):
                x = fix[b]
                if back < 2:
                    e = np.concatenate([x[-3:-1], x, x[1:3]]) if loop else np.pad(x, ((2, 2), (0, 0)), "edge")
                    x = sum(w * e[q:q + len(x)] for q, w in enumerate((.1, .2, .4, .2, .1)))
                    if not loop:
                        x[0], x[-1] = fix[b][0], fix[b][-1]
                for g, v in zip(Gs, x):
                    _turn(g, c, i, v)
    if loop:
        for c in chains:
            for b in c:
                Gs[-1][b] = Gs[0][b]


def _soft(x, n):
    """時間の方向に、前後 n コマの山形の重みでならす。"""
    w = np.concatenate([np.arange(1, n + 2), np.arange(n, 0, -1)]).astype(float)
    return np.convolve(np.pad(x, n, "edge"), w / w.sum(), "valid")


def heels(rig, Gs, t):
    """後ろの裾 (SkirtBL_・SkirtBR_) を、同じ側のかかとより後ろに保つ。
    揺れ骨は節 (約 0.5 m おき) でしか脚に当たらないので、膝を深く曲げると裾が脚の前へ抜けて靴が見え、膝をつくと形が 2 つの間で跳ねる。"""
    n = max(1, int(round(.10 * (len(t) - 1) / t[-1])))
    for name, side in (("SkirtBL_", "Left"), ("SkirtBR_", "Right")):
        bones = rig.chains[name]["bones"]
        now, need = np.zeros(len(Gs)), np.zeros(len(Gs))
        backs = []
        for f, g in enumerate(Gs):
            bk = norm(g["Hips"][0][:, 1] * [1, 1, 0])
            tilt = lambda v: np.degrees(np.arctan2(v @ bk, -v[2]))
            o, tip = g[bones[0]][1], g[bones[-1]][1] + g[bones[-1]][0] @ (rig[bones[-1]].tail - rig[bones[-1]].head)
            D, p = g[side + "Foot"]
            heel = p + D @ np.array([0, .05, -.04]) + bk * .07
            now[f], need[f] = tilt(tip - o), np.clip(tilt(heel - o), 0, 62)
            backs.append(bk)
        now, need = _soft(now, n), _soft(need, n)
        w = _soft(smoothstep(-2, 8, need - now), n)
        for f, g in enumerate(Gs):
            if w[f] < .01:
                continue
            bk, a, p = backs[f], np.radians(need[f] + 3), g[bones[0]][1]
            yaw = rot(UP, np.arctan2(-bk[0], bk[1]))
            for b in bones:                              # 横への開きは元の形のまま、後ろへ傾ける
                d = yaw @ rig[b].dir
                lat = d - bk * (d @ bk) - UP * d[2]
                to = norm(lat + (bk * np.sin(a) - UP * np.cos(a)) * np.sqrt(max(0, 1 - lat @ lat)))
                D = blend_rot(g[b][0], rot_between(d, to) @ yaw, w[f])
                g[b] = (D, p)
                p = p + D @ (rig[b].tail - rig[b].head)


def over(rig, Gs, t, gap=.055):
    """引き裾を、祭服の後ろの裾の外側に保つ。後ろの裾の線 (腰 → 節 → 先) より内側に入った節を、後ろへ押し出す。"""
    n = max(1, int(round(.07 * (len(t) - 1) / t[-1])))
    tail = lambda g, b: g[b][1] + g[b][0] @ (rig[b].tail - rig[b].head)
    for c in (c["bones"] for k, c in rig.chains.items() if k.startswith("Train")):
        push = np.zeros((len(Gs), len(c)))
        for f, g in enumerate(Gs):
            bk = norm(g["Hips"][0][:, 1] * [1, 1, 0])
            lines = []
            for k in ("SkirtBL_", "SkirtBR_"):
                a, b = rig.chains[k]["bones"]
                q = np.array([tail(g, b), g[b][1], g[a][1]])
                lines.append((np.maximum.accumulate(q[:, 2] + [0, 1e-4, 2e-4]), q @ bk))
            for j, b in enumerate(c):
                x = tail(g, b)
                if x[2] < lines[0][0][-1]:
                    push[f, j] = max(0, max(np.interp(x[2], *q) for q in lines) + gap - x @ bk)
        push = np.stack([np.maximum(_soft(p, n), p) for p in push.T], 1)
        push = np.stack([_soft(p, 1) for p in push.T], 1)
        for f, g in enumerate(Gs):
            if push[f].max() < .002:
                continue
            bk, p = norm(g["Hips"][0][:, 1] * [1, 1, 0]), g[c[0]][1]
            goal = [tail(g, b) + bk * v for b, v in zip(c, push[f])]
            for b, x in zip(c, goal):
                was = tail(g, b) - g[b][1]
                D = rot_between(was, x - p) @ g[b][0]
                g[b] = (D, p)
                p = p + D @ (rig[b].tail - rig[b].head)


def tidy(clip):
    """クリップの after に、裾の仕上げ (かかとを隠す、床の上に寝かせる) を足す。"""
    first, loop = clip.after, clip.loop

    def after(rig, Gs, t):
        if first:
            first(rig, Gs, t)
        if not loop:
            heels(rig, Gs, t)
            over(rig, Gs, t)
        lay(rig, Gs, t, loop)
    clip.after = after
    return clip
