"""大鉈の一振りを作る道具 hew (使うのは player_cleaver.py)。止まらない 1 つの流れと、手の中で回らない刃を作る。使い方は docs/design/animation-notes.md 18 章。"""
import hashlib
import inspect
import os
from types import SimpleNamespace

import numpy as np

from kov import polearm
from kov.anim import Clip
from kov.clips import keyed
from kov.mathx import body_rot, norm, ortho, pchip, rot, rot_between
from kov.polearm import angles, ray
from kov.pose import Solver
from kov.rig import Rig

_kit = []


def kit():
    """肘と手首を選ぶ計算 (polearm.elbows) に渡す、主人公の骨格。"""
    if not _kit:
        rig = Rig()
        _kit.append(SimpleNamespace(rig=rig, solver=Solver(rig)))
    return _kit[0]


def chest_of(c, i):
    return body_rot(*c["hips_rot"][i]) @ body_rot(*c["spine"][i])


def _soft(t, v, width):
    """キーの継ぎ目で速さが急に変わらないよう、時間の方向にならす。始めと終わりの値は変えない (端は点対称に折り返す)。"""
    dt = t[1] - t[0]
    n = min(int(np.ceil(width * 3 / dt)), len(t) - 1)
    w = np.exp(-.5 * (np.arange(-n, n + 1) * dt / width)**2)
    x = np.concatenate([2 * v[0] - v[n:0:-1], v, 2 * v[-1] - v[-2:-n - 2:-1]])
    return np.stack([np.convolve(x[:, k], w / w.sum(), "valid") for k in range(v.shape[1])], 1)


def _course(T, keys):
    """刃の向き。キーの向きを最短の弧でつなぎ、弧の上を進んだ量を時刻で補う (途中のキーで止まらない。書き方が頭の上で変わっても続く)。"""
    q = np.stack([ray(float(k[1]), float(k[2])) for k in keys])
    arc = np.arccos(np.clip(np.sum(q[:-1] * q[1:], 1), -1, 1))
    u = pchip([k[0] for k in keys], np.append(0, np.cumsum(np.maximum(arc, 1e-5))), T)
    i = np.clip(np.searchsorted(np.append(0, np.cumsum(np.maximum(arc, 1e-5))), u, side="right") - 1, 0, len(arc) - 1)
    f = (u - np.append(0, np.cumsum(np.maximum(arc, 1e-5)))[i]) / np.maximum(arc[i], 1e-5)
    w = np.maximum(np.sin(arc[i]), 1e-6)
    out = np.where((arc[i] < 1e-3)[:, None], q[i], (np.sin((1 - f) * arc[i]) / w)[:, None] * q[i] + (np.sin(f * arc[i]) / w)[:, None] * q[i + 1])
    return norm(out)


def _peel(keys):
    """床から離れる・着く所に、少しだけ浮いた点を足す。足が床に付いたまま横へ動いて滑って見えるのを防ぐ。"""
    out = [keys[0]]
    for (t0, p0), (t1, p1) in zip(keys, keys[1:]):
        p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
        if t1 - t0 >= .04 and np.linalg.norm((p1 - p0)[:2]) > .02:
            d = (t1 - t0) * .22
            out += [(t0 + d, p0 + (p1 - p0) * [.03, .03, 0] + [0, 0, .013])] * int(p0[2] < 1e-4) + [(t1 - d, p1 + (p0 - p1) * [.03, .03, 0] + [0, 0, .013])] * int(p1[2] < 1e-4)
        out.append((t1, p1))
    return out


def hew(name, s, L, keys, path, ev, lead=None, start=None, wind=(.04, -.05), back=(.10, .0), near=0, sag=0, show=0, **kw):
    """大鉈の一振り。keys と path は swing と同じ。違うのは次の 3 つ。
    (1) 体・手・刃の向きを、時間の方向にならす。キーごとに止まらず、1 つの流れになる。
    (2) 刃の面は世界の向きで決める: 振りかぶりで 1 回だけ向きを変え、判定の間は刃筋どおり、戻りでゆっくり返す。
        面を返す速さは刃先の速さに比例させるので、刃が止まっている間は回らない。
        wind: 面を変える間 (始めの秒, 判定の始まりから何秒)。back: 返す間 (cancel_attack から何秒, 終わりから何秒)。
        sag: 振り抜いた後、刃の重さで縁が垂れる角度 (返すときに戻る)。次の技へつなぐ面の向きを、先に少し進めておける。
        show: 担いでいる間だけ、広い面を後ろのカメラへ見せる角度。振り出しで刃筋へ戻す。
        near: 面を変える角度は、これにいちばん近い回り方を選ぶ (0 なら近回り)。
    (3) 握りは固い。手と刃の間の回り (turnR と roll で打ち消し合う) と肘を、手首のひねりが小さくなるようにクリップ全体で選ぶ。"""
    ch = keyed(s, L, keys, start=start)
    ch["footL"], ch["footR"] = _peel(ch["footL"]), _peel(ch["footR"])
    a, b = ev["active"]
    T = np.linspace(0, L, int(round(L * 240)) + 1)
    raw = Clip(name, L, dict(ch)).sample(T)
    for k in ("hips", "hips_rot", "spine", "head", "handR", "elbowR", "shrugR", "handL", "elbowL", "shield"):
        v = _soft(T, raw[k], .022)
        ch[k] = lambda t, v=v: np.stack([np.interp(t, T, v[:, i]) for i in range(v.shape[1])], 1)
    body = Clip(name, L, dict(ch))
    c, m = body.sample(T), kit()
    chest = np.stack([chest_of(c, i) for i in range(len(T))])
    first, last = start if start is not None else s, s
    keys_ = [(0, *angles(chest[0] @ norm(first["blade"]))), *path]
    end = angles(chest[-1] @ norm(last["blade"]))
    keys_.append((L, end[0] + 360 * round((keys_[-1][1] - end[0]) / 360), end[1]))
    y = norm(_soft(T, _course(T, keys_), .014))
    ch["blade"] = lambda t: np.stack([np.interp(t, T, np.einsum("nji,nj->ni", chest, y)[:, i]) for i in range(3)], 1)

    one = lambda i: {k: v[0] for k, v in Clip(name, L, ch).sample([T[i]]).items()}
    g0 = m.solver.solve({k: np.atleast_1d(np.asarray(v, float)) for k, v in {**one(0), **{k: first[k] for k in ("elbowR", "edge", "turnR", "roll") if k in first}}.items()}, "arms")
    g1 = m.solver.solve(one(-1), "arms")
    z0, z1 = ((g["WeaponR"][0] @ m.rig["WeaponR"].R)[:, 2] for g in (g0, g1))
    hold = np.array([_grip(m, c, chest, i) for i in range(len(T))])                 # 握りの位置 (世界)
    tip = np.gradient(hold + y * .7, T, axis=0)
    # 刃を振っても面が回らない基準 (平行移動) から測った、面の角度
    base = np.zeros_like(y)
    base[0] = ortho(z0, y[0])
    for i in range(1, len(T)):
        base[i] = ortho(rot_between(y[i - 1], y[i]) @ base[i - 1], y[i])
    side = np.cross(y, base)
    turn = lambda z, i: np.degrees(np.arctan2(np.sum(side[i] * z, -1), np.sum(base[i] * z, -1)))
    cut = (T >= a - .02) & (T <= b + .02)
    fair = np.degrees(np.unwrap(np.radians(turn(ortho(tip[cut], y[cut]), cut))))
    fair -= 360 * round((fair[0] - near) / 360)
    fair = np.interp(T, T[cut], fair)                                                 # 振る前と後は、端の角度のまま
    run = np.append(0, np.cumsum(np.linalg.norm(np.diff(y, axis=0), axis=1)))         # 刃が向きを変えた量

    def share(t0, t1):
        r0, r1 = np.interp([t0, t1], T, run)
        x = np.clip((run - r0) / max(r1 - r0, 1e-6), 0, 1)
        return x * x * (3 - 2 * x) * .5 + x * .5
    far = turn(z1, -1)
    far += 360 * round((fair[-1] - far) / 360)
    keep = ev["keep"]
    up, down = share(wind[0], a + wind[1]), share(keep + back[0], L - back[1])
    hang = sag * share(b + .04, keep + .02) + show * up * (1 - share(a - .06, a + .02))
    psi = _soft(T, ((fair * up + hang) * (1 - down) + far * down)[:, None], .012)[:, 0]
    z = base * np.cos(np.radians(psi))[:, None] + side * np.sin(np.radians(psi))[:, None]
    edge = np.einsum("nji,nj->ni", chest, z)
    ch["edge"] = lambda t: norm(np.stack([np.interp(t, T, edge[:, i]) for i in range(3)], 1))
    ch["turnR"] = ch["roll"] = [(0, (0.,))]
    clip = Clip(name, L, ch, events={k: v for k, v in ev.items() if k != "keep"}, lead=lead, rate=60, **kw)
    clip.plan = dict(raise_=float(fair[0]), back=float(far - fair[-1]))
    _wrist(m, clip, float(np.atleast_1d(first.get("turnR", 0))[0]))
    return clip


def _grip(m, c, chest, i):
    """右手の握りの位置 (世界)。"""
    b = m.rig.bones
    D, p = body_rot(*c["hips_rot"][i]), c["root"][i] + b["Hips"].head + c["hips"][i]
    prev = "Hips"
    for n, k in (("Spine", .30), ("Chest", .35), ("UpperChest", .35)):
        p = p + D @ (b[n].head - b[prev].head)
        D, prev = D @ body_rot(*(c["spine"][i] * k)), n
    return p + D @ (m.solver.chest0 - b["UpperChest"].head + c["handR"][i])


def _wrist(m, clip, turn0, grain=15):
    """肘の向きと、手が柄のまわりで回る角度を選ぶ (polearm.elbows と同じ考え方)。刃の面は動かさないので、手が回った分だけ roll を戻す。
    始めと終わりは、つなぐ相手の姿勢 (指示した肘、回り turn0 と 0) に固定する。"""
    A, B = (x.ravel().astype(float) for x in np.meshgrid(np.arange(-120, 121, 30), np.arange(-75, 76, 15), indexing="ij"))
    T = np.linspace(0, clip.length, int(np.ceil(clip.length * grain)) + 1)
    c = clip.sample(T)
    key = hashlib.sha1((polearm.CODE + inspect.getsource(_wrist) + repr((turn0, m.rig.build))).encode())
    for k in sorted(c):
        key.update(k.encode() + np.round(c[k], 6).tobytes())
    file = os.path.join(polearm.CACHE, "hew_" + key.hexdigest() + ".npy")
    if os.path.exists(file):
        ab = np.load(file)
    else:
        cost, wide = np.zeros((len(T), len(A))), .93 * m.rig.build.shoulder_w
        for i in range(len(T)):
            v = {k: x[i] for k, x in c.items()}
            g, u = polearm._axis(m, v, "Right")
            D, pc = g["UpperChest"]
            mid = pc + D @ (m.solver.chest0 - m.rig["UpperChest"].head)
            for j in range(len(A)):
                out, m.solver.report = dict(g), {}
                m.solver._arm({**v, "elbowR": rot(u, np.radians(A[j])) @ norm(v["elbowR"]), "turnR": (B[j],), "roll": (-B[j],)}, out, "Right", -1, D, pc, mid)
                r, q = m.solver.report, D.T @ (out["RightLowerArm"][1] - pc)
                deep = max(0.0, 1 - np.hypot(q[0] / wide, q[1] / (wide * .8))) if q[2] < .25 else 0
                cost[i, j] = (max(0, r["wristR_ひねり(度)"] - 45) / 18)**2 + (max(0, r["wristR_ひねり(度)"] - 80) / 5)**2 + (max(0, r["wristR_曲げ(度)"] - 80) / 5)**2 + (max(0, r["wristR_曲げ(度)"] - 50) / 12)**2 + (A[j] / 80)**2 + (B[j] / 60)**2 + 30 * deep**2 + 4 * max(0.0, q[2] - .30)
        m.solver.report = {}
        for i, b0 in ((0, turn0), (-1, 0.0)):
            cost[i] += ((A / 5)**2 + ((B - b0) / 5)**2)
        move = ((A[:, None] - A[None]) / 35.0)**2 + ((B[:, None] - B[None]) / 22.0)**2
        best, back = cost[0].copy(), []
        for i in range(1, len(T)):
            k = best[None] + move
            back.append(k.argmin(1))
            best = k.min(1) + cost[i]
        j = [int(best.argmin())]
        for x in back[::-1]:
            j.append(int(x[j[-1]]))
        ab = np.stack([A, B], 1)[j[::-1]]
        ab[0], ab[-1] = (0, turn0), (0, 0)
        ab = _soft(T, ab, .045)
        os.makedirs(polearm.CACHE, exist_ok=True)
        np.save(f"{file[:-4]}_{os.getpid()}.npy", ab)
        os.replace(f"{file[:-4]}_{os.getpid()}.npy", file)
    t = np.linspace(0, clip.length, clip.frames)
    ab, c = pchip(T, ab, t), clip.sample(t)
    poles = [rot(polearm._axis(m, {k: x[i] for k, x in c.items()}, "Right")[1], np.radians(ab[i, 0])) @ norm(c["elbowR"][i]) for i in range(len(t))]
    clip.ch["elbowR"], clip.ch["turnR"], clip.ch["roll"] = list(zip(t, poles)), list(zip(t, ab[:, 1:])), list(zip(t, -ab[:, 1:]))
