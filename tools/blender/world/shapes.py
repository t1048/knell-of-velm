"""仕掛け・自然の部品に使う形の道具: 曲がった棒、鐘の胴、割れた石。座標と材質の決まりは kit.py。"""
import numpy as np

from kit import rot, unit

PLANK_U = [.0275, .095, .166, .240, .319, .391, .455, .526, .604, .679, .758, .834, .903, .970]     # layers.plank の板の中央


# --- 曲がった棒 (木の肋材・鉄の脚・綱・鎖の輪) -----------------------------------------
def section(sides, chamfer=.28):
    """断面の点 (半径 1)。sides = "box" なら角を落とした四角 (8 点)。"""
    if sides == "box":
        k = 1 - chamfer
        return np.array([(1, -k), (1, k), (k, 1), (-k, 1), (-1, k), (-1, -k), (-k, -1), (k, -1)], float)
    a = np.arange(sides) * 2 * np.pi / sides + np.pi / sides
    return np.stack([np.cos(a), np.sin(a)], 1)


def tube(m, path, size, sides=6, layer="iron", up=(0, 0, 1), closed=False, caps=(True, True), smooth=True, tag=0.0, occ=1.0, along=.25, plank=None, chamfer=.28, **kw):
    """path に沿う棒。size = 点ごとの (断面の横, 縦) の半分か半径。up = 断面の縦の向きの目安。
    plank = 板の番号 (木の模様を 1 枚の板の幅に収める)。"""
    P = np.asarray(path, float)
    n = len(P)
    size = np.asarray(size, float)
    size = np.broadcast_to(size if size.ndim == 2 else (size[:, None] if size.ndim == 1 and len(size) == n and n != 2 else size.reshape(1, -1)), (n, 2))
    occ = np.broadcast_to(occ, n)
    S = section(sides, chamfer)
    k = len(S)
    box = sides == "box"
    A, B = [], []
    for i in range(n):
        a = P[(i - 1) % n] if i or closed else P[i]
        b = P[(i + 1) % n] if i < n - 1 or closed else P[i]
        t = unit(b - a)
        w = unit(np.asarray(up, float) - t * (np.asarray(up, float) @ t))
        A.append(np.cross(w, t))
        B.append(w)
    ring = lambda i: [P[i] + A[i] * s[0] * size[i][0] + B[i] * s[1] * size[i][1] for s in S]
    edge = np.roll(S, -1, 0) - S
    fn = np.stack([edge[:, 1], -edge[:, 0]], 1)                      # 断面の辺の外向き
    fn *= np.sign((fn * (S + np.roll(S, -1, 0))).sum(1))[:, None]
    run = 0.0
    lap = np.concatenate([[0], np.cumsum(np.linalg.norm(edge * size.mean(0), axis=1))])
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        R0, R1, l = ring(i), ring(j), np.linalg.norm(P[j] - P[i])
        for q in range(k):
            r = (q + 1) % k
            if smooth and not box:
                ns = [A[i] * S[q][0] + B[i] * S[q][1], A[i] * S[r][0] + B[i] * S[r][1], A[j] * S[r][0] + B[j] * S[r][1], A[j] * S[q][0] + B[j] * S[q][1]]
            else:
                ns = [A[i] * fn[q][0] + B[i] * fn[q][1]] * 2 + [A[j] * fn[q][0] + B[j] * fn[q][1]] * 2
            if plank is None:
                u0, u1 = lap[q] * along, lap[q + 1] * along
            else:
                c = PLANK_U[(plank + (q // 2 if box else 0) * 3) % 14]
                u0, u1 = (c - .022, c + .022) if not box or q % 2 == 0 else (c - .024, c - .016)
            uv = [(u0, -run * along), (u1, -run * along), (u1, -(run + l) * along), (u0, -(run + l) * along)]
            corner = box and q % 2 == 1
            m.face([R0[q], R0[r], R1[r], R1[q]], ns, layer, 0, uv=uv, occ=[occ[i], occ[i], occ[j], occ[j]], tag=tag, wear=.75 if corner else 0, **kw)
        run += l
    if not closed:
        for i, s in ((0, -1), (n - 1, 1)):
            if caps[0 if i == 0 else 1]:
                t = unit(P[1] - P[0]) if i == 0 else unit(P[-1] - P[-2])
                m.face(ring(i), t * s, layer, 0, uv=[(.5 + x * .02, .5 + y * .02) for x, y in S], occ=occ[i], tag=tag, **kw)


def hoop(m, c, R, r, n, k, layer, axis=(0, 1, 0), **kw):
    """輪。axis = 輪の面に垂直な向き。R は (横, 縦) でもよい。"""
    ax = unit(axis)
    e = unit(np.cross(ax, (0, 0, 1) if abs(ax[2]) < .9 else (1, 0, 0)))
    f = np.cross(ax, e)
    R = np.broadcast_to(R, 2)
    a = np.arange(n) * 2 * np.pi / n
    tube(m, [np.asarray(c, float) + e * np.cos(t) * R[0] + f * np.sin(t) * R[1] for t in a], r, k, layer, up=ax, closed=True, **kw)


# --- 回した形 (鐘の胴) ------------------------------------------------------------
def lathe(m, prof, sides, layer, inside=False, turns=.5, phase=0.0, skip=None, bend=None, vscale=.25, smooth=True, occ=1.0, face=0, **kw):
    """prof = [(半径, 高さ, 遮蔽, 角か), ...]。角か = 1 なら、その点で陰影を分ける。
    skip(i, k) が真なら、その面を作らない。bend(角度, 半径, 高さ) -> 点 (欠けやへこみ)。inside = 内側を向く面。
    face = 1 なら、prof を外から内へたどる皿の、上を向く面 (書かなければ、胴の外側を自分で見分ける)。"""
    prof = [tuple(p) + (1.0, 0)[len(p) - 2:] for p in prof]
    a = phase + np.arange(sides + 1) * 2 * np.pi / sides
    pt = (lambda t, r, y: np.array([r * np.sin(t), y, r * np.cos(t)])) if bend is None else bend
    sg = -1 if inside else 1
    slope = []
    for (r0, y0, *_), (r1, y1, *_) in zip(prof, prof[1:]):
        d = unit((r1 - r0, y1 - y0))
        nn = np.array([d[1], -d[0]])                                 # 半径の向き、高さの向き
        slope.append(nn)
    run = [0.0]
    for p, q in zip(prof, prof[1:]):
        run.append(run[-1] + np.hypot(q[0] - p[0], q[1] - p[1]))
    flip = np.sign(sum(s[0] * np.hypot(q[0] - p[0], q[1] - p[1]) for s, p, q in zip(slope, prof, prof[1:])) or 1) if not face else face

    def normal(k, end):
        """帯 k の、下端 (end=0) か上端 (end=1) の傾き。"""
        i = k + end
        s = slope[k]
        if 0 < i < len(prof) - 1 and not prof[i][3]:
            s = unit(slope[i - 1] + slope[i])
        return s * flip * sg
    for k in range(len(prof) - 1):
        n0, n1 = normal(k, 0), normal(k, 1)
        for i in range(sides):
            if skip is not None and skip(i, k):
                continue
            (r0, y0, o0, _), (r1, y1, o1, _) = prof[k], prof[k + 1]
            A, B = a[i], a[i + 1]
            mid = (A + B) / 2
            N = lambda t, s: np.array([np.sin(t) * s[0], s[1], np.cos(t) * s[0]])
            pts, ns, uv, oc = [], [], [], []
            for t, r, y, s, o, v in ((A, r0, y0, n0, o0, run[k]), (B, r0, y0, n0, o0, run[k]), (B, r1, y1, n1, o1, run[k + 1]), (A, r1, y1, n1, o1, run[k + 1])):
                if r < 1e-6 and len(pts) and np.allclose(pts[-1], pt(t, r, y)):
                    continue
                pts.append(pt(t, r, y))
                ns.append(N(t if smooth else mid, s))
                uv.append((t / (2 * np.pi) * turns, -v * vscale if y0 <= y1 else v * vscale))
                oc.append(o * occ)
            m.face(pts, ns, layer, 0, uv=uv, occ=oc, **kw)


def radius_at(prof, y):
    """外側の線の、高さ y の半径 (高さは単調なこと)。"""
    P = sorted((p[1], p[0]) for p in prof)
    return float(np.interp(y, [p[0] for p in P], [p[1] for p in P]))


def ribbon(m, line, wide, prof, y0, lift=.006, uv=(.375, .625), color=(.5, .6, .58, .95), taper=False, turn=0.0):
    """鐘の胴に沿って貼る細い帯 (印・割れ目)。line = [(横 m, 高さ m), ...]。kit_marks の材質で使う。uv は抜けの無い場所。"""
    L = np.asarray(line, float)
    n = len(L)
    out = []
    for i in range(n):
        a = unit(L[i] - L[i - 1]) if i else unit(L[1] - L[0])
        b = unit(L[i + 1] - L[i]) if i < n - 1 else a
        t = unit(a + b)
        w = wide * ((1 - .8 * i / (n - 1)) if taper else 1) / max(np.sqrt((1 + a @ b) / 2), .6) / 2
        nn = np.array([-t[1], t[0]])
        for s in (1, -1):
            x, y = L[i] + nn * s * w
            r = radius_at(prof, y0 + y) + lift
            ang = x / max(r, .2) + turn
            out.append(np.array([r * np.sin(ang), y0 + y, r * np.cos(ang)]))
    i0 = m.count
    for i in range(n - 1):
        q = [out[2 * i], out[2 * i + 1], out[2 * i + 3], out[2 * i + 2]]
        c = np.mean(q, 0)
        m.face(q, (c[0], .15, c[2]), "ashlar", 0, uv=[uv] * 4)
    for i in range(i0, m.count):
        m.C[i] = np.array(color, float)


# --- 割れた石 --------------------------------------------------------------------
def box_faces(size, bevel, rng, jitter=.06):
    """面取りした箱の面の並び [(点の並び, 種類)]。種類: 0 = 平らな面、1 = 角。"""
    h = np.asarray(size, float) / 2
    sg = list(np.ndindex(2, 2, 2))
    corner = {s: (np.array(s) * 2 - 1) * h * (1 + rng.uniform(-jitter, jitter, 3)) for s in sg}
    cut = {s: min(bevel * rng.uniform(.6, 1.6), .6 * h.min()) for s in sg}

    def pt(s, ax):
        v = corner[s].copy()
        for k in range(3):
            if k != ax:
                v[k] -= np.sign(v[k]) * cut[s]
        return v
    F = []
    for ax in range(3):
        a, b = [k for k in range(3) if k != ax]
        for s in (0, 1):
            q = []
            for i, j in ((0, 0), (1, 0), (1, 1), (0, 1)):
                t = [0, 0, 0]
                t[ax], t[a], t[b] = s, i, j
                q.append(pt(tuple(t), ax))
            F.append((q, 0))
        for i, j in np.ndindex(2, 2):
            t0, t1 = [0, 0, 0], [0, 0, 0]
            t0[a] = t1[a] = i
            t0[b] = t1[b] = j
            t1[ax] = 1
            t0, t1 = tuple(t0), tuple(t1)
            F.append(([pt(t0, a), pt(t1, a), pt(t1, b), pt(t0, b)], 1))
    for s in sg:
        F.append(([pt(s, 0), pt(s, 1), pt(s, 2)], 1))
    return F


def clip(faces, n, d, kind=2):
    """平面 n·p <= d の側だけを残し、切り口に面を張る。"""
    n = unit(n)
    out, cap = [], []
    for q, k in faces:
        r = []
        for i in range(len(q)):
            a, b = np.asarray(q[i], float), np.asarray(q[(i + 1) % len(q)], float)
            da, db = a @ n - d, b @ n - d
            if da <= 1e-9:
                r.append(a)
            if (da < -1e-9 and db > 1e-9) or (da > 1e-9 and db < -1e-9):
                x = a + (b - a) * da / (da - db)
                r.append(x)
                cap.append(x)
        if len(r) >= 3:
            out.append((r, k))
    if len(cap) >= 3:
        e = unit(np.cross(n, (0, 1, 0) if abs(n[1]) < .9 else (1, 0, 0)))
        f = np.cross(n, e)
        c = np.mean(cap, 0)
        cap = sorted(cap, key=lambda p: np.arctan2((p - c) @ f, (p - c) @ e))
        keep = [p for i, p in enumerate(cap) if np.linalg.norm(p - cap[i - 1]) > 1e-3]
        if len(keep) >= 3:
            out.append((keep, kind))
    return out


def hull_box(size):
    h = np.asarray(size, float) / 2
    F = []
    for ax in range(3):
        a, b = [k for k in range(3) if k != ax]
        for s in (-1, 1):
            q = []
            for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                v = np.zeros(3)
                v[ax], v[a], v[b] = s * h[ax], i * h[a], j * h[b]
                q.append(v)
            F.append((q, 0))
    return F


def put_faces(m, faces, center, turn=(0, 0, 0), layers=("ashlar", "ashlar", "rock"), world=False, floor=None, tag=0.0, shift=(0, 0), wears=(0, .8, .15), occs=(1, .95, .92), low=.35, **kw):
    """面の並びを置く。world = 模様をワールドの位置から貼る (大きな岩。拡大しても模様が伸びない)。
    floor = この高さより下の、下を向く面は作らない。low = 地面に近い所の暗さ。"""
    r, c = rot(*turn), np.asarray(center, float)
    mid = np.mean([p for q, _ in faces for p in q], 0)
    for q, k in faces:
        q = [np.asarray(p, float) for p in q]
        g = np.mean(q, 0)
        n = sum((np.cross(q[i] - g, q[(i + 1) % len(q)] - g) for i in range(len(q))), np.zeros(3))
        if np.linalg.norm(n) < 1e-7:
            continue
        n = unit(n)
        n = n if n @ (g - mid) > 0 else -n
        P, N = [c + r @ p for p in q], r @ n
        if floor is not None and (N[1] < -.55 and min(p[1] for p in P) < floor + .06 or max(p[1] for p in P) < floor):
            continue
        ax = int(np.argmax(np.abs(n)))
        a, b = [i for i in range(3) if i != ax]
        occ = [occs[k] * (1 if floor is None else 1 - low * float(np.clip(1 - (p[1] - floor) / .35, 0, 1))) * (1 if N[1] > -.3 else .6) for p in P]
        if world:
            m.face(P, N, layers[k], int(np.argmax(np.abs(N))) + 1, seed=c, occ=occ, wear=wears[k], **kw)
        else:
            m.face(P, N, layers[k], 0, uv=[(p[a] / 4 + shift[0] + ax * .31, -p[b] / 4 + shift[1]) for p in q], occ=occ, wear=wears[k], tag=tag, **kw)
