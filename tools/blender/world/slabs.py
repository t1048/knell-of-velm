"""区域 A の部品に使う形の道具: 輪郭を持つ板石、船体、平らな帯。座標と材質の決まりは kit.py。"""
import numpy as np

from kit import cross2, rot, unit
from shapes import PLANK_U


# --- 輪郭を持つ板 (墓標) -----------------------------------------------------------
def earclip(pts):
    """凹みのある輪郭 (反時計回り) を三角形に分ける。番号の組を返す。"""
    P, idx, out = np.asarray(pts, float), list(range(len(pts))), []
    guard = 0
    while len(idx) > 3 and guard < 400:
        guard += 1
        best = None
        for k in range(len(idx)):
            i, j, l = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]
            a, b, c = P[i], P[j], P[l]
            if cross2(b - a, c - b) <= 1e-10:
                continue
            inside = False
            for q in idx:
                if q in (i, j, l) or min(np.linalg.norm(P[q] - x) for x in (a, b, c)) < 1e-9:
                    continue
                if cross2(b - a, P[q] - a) > 0 and cross2(c - b, P[q] - b) > 0 and cross2(a - c, P[q] - c) > 0:
                    inside = True
                    break
            if inside:
                continue
            e = [np.linalg.norm(x - y) for x, y in ((a, b), (b, c), (c, a))]
            score = cross2(b - a, c - b) / max(max(e) ** 2, 1e-9)          # 細い三角形を後に回す
            if best is None or score > best[0]:
                best = (score, k, (i, j, l))
        if best is None:
            break
        out.append(best[2])
        idx.pop(best[1])
    return out + [tuple(idx)]


def bridge(outer, hole):
    """穴の輪郭を、いちばん近い角どうしの切れ目で外の輪郭へつなぐ。"""
    O, H = [np.asarray(p, float) for p in outer], [np.asarray(p, float) for p in hole]
    area = sum(cross2(H[i], H[(i + 1) % len(H)]) for i in range(len(H)))
    H = H[::-1] if area > 0 else H                                    # 穴は時計回り
    i, j = min(((i, j) for i in range(len(O)) for j in range(len(H))), key=lambda t: np.linalg.norm(O[t[0]] - H[t[1]]))
    return O[:i + 1] + H[j:] + H[:j + 1] + O[i:]


def inset(poly, d):
    """閉じた輪郭 (反時計回り) を内へ縮める。d は辺ごとでもよい。"""
    P, n = np.asarray(poly, float), len(poly)
    d = np.broadcast_to(d, n)
    out = []
    for i in range(n):
        a, b = unit(P[i] - P[i - 1]), unit(P[(i + 1) % n] - P[i])
        A = np.array([[-a[1], a[0]], [-b[1], b[0]]])
        out.append(P[i] + (np.linalg.solve(A, [d[i - 1], d[i]]) if abs(np.linalg.det(A)) > .12 else (A[0] * d[i - 1] + A[1] * d[i]) / 2))
    return np.array(out)


def plate(m, outline, thick, bevel=.03, hole=None, at=(0, 0, 0), turn=(0, 0, 0), layer="ashlar", broken=(), skip=(), low=None):
    """輪郭 (x, y)・厚み thick の板石。前が +Z。broken = 割れ口の辺の番号 (辺 i = 角 i と i+1。粗い岩肌になる)。skip = 作らない辺 (土の中)。
    模様はワールドの位置から貼る。同じ形でも、置く場所と向きで模様・明るさが変わる。low(y) = 地面に近い所の暗さ。"""
    P, n = np.asarray(outline, float), len(outline)
    R, c = rot(*turn), np.asarray(at, float)
    h = thick / 2
    b = np.array([bevel * (.45 if i in broken else m.rng.uniform(.7, 1.4)) for i in range(n)])
    I = inset(P, b)
    seed = c + R @ np.array([P[:, 0].mean(), P[:, 1].mean(), 0])
    low = low or (lambda y: .55 + .45 * min(1, max(0, y) / .35))

    def put(pts, nn, lay=layer, wear=0.0, occ=1.0):
        q, N = [c + R @ np.asarray(p, float) for p in pts], R @ unit(nn)
        m.face(q, N, lay, int(np.argmax(np.abs(N))) + 1, seed=seed, wear=wear, occ=[low(p[1]) * occ for p in q])
    ring = list(I) if hole is None else bridge(I, hole)
    for s in (1, -1):
        for t in earclip(ring):
            put([(*ring[i], s * h) for i in t], (0, 0, s))
        for i in range(n):
            j = (i + 1) % n
            if i in skip:
                continue
            e = unit(P[j] - P[i])
            put([(*I[i], s * h), (*I[j], s * h), (*P[j], s * (h - b[i])), (*P[i], s * (h - b[i]))], (e[1] * .7, -e[0] * .7, s * .7), "rock" if i in broken else layer, .85)
    for i in range(n):
        if i in skip:
            continue
        j = (i + 1) % n
        e, w = unit(P[j] - P[i]), h - b[i]
        put([(*P[i], w), (*P[j], w), (*P[j], -w), (*P[i], -w)], (e[1], -e[0], 0), "rock" if i in broken else layer, .1)
    if hole is not None:
        H = np.asarray(hole, float)
        mid = H.mean(0)
        for i in range(len(H)):
            a, d = H[i], H[(i + 1) % len(H)]
            o = mid - (a + d) / 2
            put([(*a, h), (*d, h), (*d, -h), (*a, -h)], (*o, 0), occ=.45)
    return lambda x, y, z=0.0: c + R @ np.array([x, y, z])


def ngon(cx, cy, r, n, phase=0.0, squash=1.0):
    a = phase + np.arange(n) * 2 * np.pi / n
    return np.stack([cx + r * np.cos(a), cy + r * squash * np.sin(a)], 1)


def to_world(m, i0, t0, seed):
    """i0・t0 より後の面を、ワールドの位置から貼る模様に直す (回して作った石。置く場所ごとに模様が変わる)。"""
    done = set()
    for t in m.T[t0:]:
        n = np.cross(m.P[t[1]] - m.P[t[0]], m.P[t[2]] - m.P[t[0]])
        if np.linalg.norm(n) < 1e-10:
            continue
        k = int(np.argmax(np.abs(n))) + 1
        for v in t:
            if v not in done and v >= i0:
                done.add(v)
                m.UV2[v] = (m.UV2[v][0], k)
                m.UV[v] = np.array(m.seed_uv(np.asarray(seed, float), k))


def mark(m, k, at, half, box=(0, 0, 1, 1), color=(.020, .026, .030, 1), back=False):
    """印の画像 k 番を 1 枚貼る。at(x, y, z) = 板の上の点を返す関数。half = (x0, x1, y0, y1, z)。"""
    x0, x1, y0, y1, z = half
    q = [at(x0, y0, z), at(x1, y0, z), at(x1, y1, z), at(x0, y1, z)]
    n = np.cross(q[1] - q[0], q[3] - q[0]) * (-1 if back else 1)
    u0, v0, u1, v1 = box
    u0, u1 = (u1, u0) if back else (u0, u1)
    i0 = m.count
    m.face(q, n, "ashlar", 0, uv=[((k % 4 + u) / 4, (k // 4 + v) / 4) for u, v in ((u0, v1), (u1, v1), (u1, v0), (u0, v0))])
    for i in range(i0, m.count):
        m.C[i] = np.array(color, float)


def ribbon_flat(m, line, wide, z, color=(.022, .030, .034, 1), uv=(.375, .625), normal=(0, 0, 1)):
    """XY の面の上の、細い帯 (扉の溝・印の線)。kit_marks の材質で使う。uv は抜けの無い場所。wide は点ごとでもよい。"""
    L = np.asarray(line, float)
    n = len(L)
    wide = np.broadcast_to(wide, n)
    shut = np.allclose(L[0], L[-1]) and n > 3
    out = []
    for i in range(n):
        a = unit(L[i] - L[i - 1]) if i else unit(L[-1] - L[-2] if shut else L[1] - L[0])
        b = unit(L[i + 1] - L[i]) if i < n - 1 else (unit(L[1] - L[0]) if shut else a)
        t = unit(a + b)
        w = wide[i] / 2 / max(np.sqrt((1 + a @ b) / 2), .6)
        out.append((L[i] + np.array([-t[1], t[0]]) * w, L[i] - np.array([-t[1], t[0]]) * w))
    i0 = m.count
    for (a, b), (c, d) in zip(out, out[1:]):
        m.face([(*a, z), (*b, z), (*d, z), (*c, z)], normal, "ashlar", 0, uv=[uv] * 4)
    for i in range(i0, m.count):
        m.C[i] = np.array(color, float)


# --- 船体 ----------------------------------------------------------------------
class Hull:
    """船の形。t = 0 (艫) 〜 1 (舳先)、u = 0 (竜骨) 〜 1 (舷)、s = +1 / -1 (右 +X / 左 -X)。
    half(t) = 舷の半分の幅、keel(t)・sheer(t) = 竜骨と舷の高さ、z(t, u) = 前後の位置。tuck = 舷の上を内へすぼめる割合。"""

    def __init__(self, half, keel, sheer, z, full=.70, rise=1.7, tuck=0.0):
        self.half, self.keel, self.sheer, self.z, self.full, self.rise, self.tuck = half, keel, sheer, z, full, rise, tuck

    def at(self, t, u, s, off=0.0):
        """off = 外へずらす量。"""
        h, k, y1 = self.half(t), self.keel(t), self.sheer(t)
        f = lambda v: np.array([s * h * v ** self.full * (1 - self.tuck * max(0, v - .55) ** 1.6 / .28), k + (y1 - k) * v ** self.rise])
        p = f(u)
        if off:
            e = f(min(1.2, u + .02)) - f(max(1e-4, u - .02))
            n = unit(np.array([e[1], -e[0]]) * s)
            p = p + n * off
        return np.array([p[0], p[1], self.z(t, u)])

    def normal(self, t, u, s):
        t, u = min(max(t, .02), .98), min(max(u, .03), .97)
        n = unit(np.cross(self.at(t + .015, u, s) - self.at(t - .015, u, s), self.at(t, u + .02, s) - self.at(t, u - .02, s)))
        return n if n[0] * s > 0 or (abs(n[0]) < .05 and n[1] < 0) else -n

    def strakes(self, m, ts, us, s, th=.024, inner=.020, gone=None, layer="plank", occ_in=.55, col=0, ends=True, salt=None):
        """板の段。1 段ごとに、下の縁が外へ重なる。gone(i, j) が真の所 (区間 i・段 j) は板がない。inner = 0 なら内側を作らない。"""
        gone = gone or (lambda i, j: False)
        run = [0.0]
        for a, b in zip(ts, ts[1:]):
            run.append(run[-1] + np.linalg.norm(self.at(b, .7, s) - self.at(a, .7, s)))
        for j in range(len(us) - 1):
            u0, u1 = us[j], us[j + 1]
            c = PLANK_U[(j * 3 + col) % 14]
            tag = ((j * 11 + col * 5) % 20 - 10) / 40
            for i in range(len(ts) - 1):
                if gone(i, j):
                    continue
                ta, tb = ts[i], ts[i + 1]
                uv = [(c - .022, -run[i] / 4), (c - .022, -run[i + 1] / 4), (c + .022, -run[i + 1] / 4), (c + .022, -run[i] / 4)]
                uv = [(x, y + j * .37) for x, y in uv]
                q = [self.at(ta, u0, s, th), self.at(tb, u0, s, th), self.at(tb, u1, s, .004), self.at(ta, u1, s, .004)]
                mid, core = np.mean(q, 0), (self.at((ta + tb) / 2, 1, s) + self.at((ta + tb) / 2, 1, -s)) / 2
                n = np.cross(q[1] - q[0], q[3] - q[0])
                n = n if n @ (mid - core) > 0 else -n
                ns = [self.normal(t, (u0 + u1) / 2, s) for t in (ta, tb, tb, ta)]       # 曲げた板: 長さの向きはなめらか、段ごとには分ける
                ns = [x if x @ n > 0 else n for x in ns]
                m.face(q, ns, layer, 0, uv=uv, tag=tag, wear=[.5, .5, 0, 0], salt=salt)
                if j or s > 0:                           # 重なりの段
                    lap = [self.at(ta, u0, s, 0.0 if j else -.02), self.at(tb, u0, s, 0.0 if j else -.02), q[1], q[0]]
                    d = self.at(ta, max(0, u0 - .05), s) - self.at(ta, u0 + .05, s)
                    m.face(lap, d, layer, 0, uv=[(c, y) for _, y in uv], occ=.35, tag=tag)
                if inner:
                    q = [self.at(ta, u0, s, -inner), self.at(tb, u0, s, -inner), self.at(tb, u1, s, -inner), self.at(ta, u1, s, -inner)]
                    m.face(q, [-x for x in ns], layer, 0, uv=uv, tag=tag - .1, occ=[occ_in * (.6 + .4 * u0)] * 2 + [occ_in * (.6 + .4 * u1)] * 2)
                if ends:                                 # 折れた板の端
                    for k, tt, d in ((i - 1, ta, -1), (i + 1, tb, 1)):
                        if 0 <= k < len(ts) - 1 and gone(k, j):
                            q = [self.at(tt, u0, s, th), self.at(tt, u1, s, .004), self.at(tt, u1, s, -max(inner, .01)), self.at(tt, u0, s, -max(inner, .01))]
                            m.face(q, self.at(min(1, tt + .02), .5, s) * d - self.at(max(0, tt - .02), .5, s) * d, layer, 0, uv=[(c, .1), (c + .02, .1), (c + .02, .11), (c, .11)], occ=.8)

    def line(self, u, ts, s, off=0.0):
        return [self.at(t, u, s, off) for t in ts]
