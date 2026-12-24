"""区域 B の道具: 穴のあいた塗り壁、鐘の輪郭の枠、角材、板張り、籠。座標と材質の決まりは kit.py。"""
import numpy as np

from kit import Plane, offset_line, unit
from shapes import PLANK_U, hoop, lathe, tube

T15 = np.tan(np.radians(15))                                              # 屋根の傾き


def auto(m, pts, n, layer, seed=None, **kw):
    """面の向きにいちばん近い軸から、ワールドの位置で模様を貼る。"""
    n = np.asarray(n, float)
    m.face(pts, n, layer, int(np.argmax(np.abs(n))) + 1, seed=np.mean(pts, 0) if seed is None else np.asarray(seed, float), **kw)


def wall(m, z, x0, x1, y0, y1, holes=(), layer="plaster", seed=(0, 0), **kw):
    """+Z を向く壁。holes = 口の輪郭の線 (kit.bell と同じ並び) の並び。x が重ならないこと。角の三角も埋める。"""
    P = Plane((0, 0, z), (1, 0, 0), (0, 1, 0), (0, 0, 1), 3)
    quad = lambda a, b, c, d: m.quad(P, a, b, c, d, 0, layer, seed=seed, **kw) if b - a > 1e-6 and d - c > 1e-6 else None
    x = x0
    for h in sorted((np.asarray(h) for h in holes), key=lambda h: h[:, 0].min()):
        a, b, lo, hi = h[:, 0].min(), h[:, 0].max(), h[0, 1], h[:, 1].max()
        quad(x, a, y0, y1)
        quad(a, b, y0, lo)
        quad(a, b, hi, y1)
        half = len(h) // 2
        for corner, line in (((a, hi), h[:half]), ((b, hi), h[half:])):
            for p, q in zip(line, line[1:]):
                if abs(np.cross(np.append(p - corner, 0), np.append(q - corner, 0))[2]) > 1e-5:
                    m.face([(*corner, z), (*p, z), (*q, z)], (0, 0, 1), layer, 3, seed=(*seed, 0), **kw)
        x = b
    quad(x, x1, y0, y1)


def frame(m, line, wide, z, proud=.05, deep=.16, layer="ashlar", bevel=.022, foot=False):
    """口の縁。1 区間 = 1 個の石か木。表・外の面取り・内側。1 区間 6 三角形。"""
    out, rim = offset_line(line, wide), offset_line(line, wide - bevel)
    c = np.array([line[:, 0].mean(), line[0, 1] + (line[:, 1].max() - line[0, 1]) * .4])
    for i in range(len(line) - 1):
        a, b, oa, ob, ra, rb = line[i], line[i + 1], out[i], out[i + 1], rim[i], rim[i + 1]
        d = proud + (.012 if i % 2 else 0) + m.rng.uniform(-.004, .004)
        mid = (*((a + b + oa + ob) / 4), 0)
        inward = c - (a + b) / 2
        t = unit(b - a)
        nn = np.array([t[1], -t[0]])
        nn = nn if nn @ inward > 0 else -nn
        if layer == "plank":
            u, v0 = PLANK_U[(i * 5 + 2) % 14], i * .21
            l = np.linalg.norm(b - a) / 4
            uv = lambda w0, w1: [(u + w0, v0), (u + w0, v0 + l), (u + w1, v0 + l), (u + w1, v0)]
            put = lambda q, n, w0, w1, **k: m.face(q, n, layer, 0, uv=uv(w0, w1), **k)
        else:
            put = lambda q, n, w0, w1, **k: auto(m, q, n, layer, seed=mid, **k)
        put([(*a, z + d), (*b, z + d), (*rb, z + d), (*ra, z + d)], (0, 0, 1), -.02, .02)
        put([(*ra, z + d), (*rb, z + d), (*ob, z - .01), (*oa, z - .01)], (*(-nn * .8), .5), .015, .024, wear=[1, 1, 0, 0], occ=[1, 1, .5, .5])
        put([(*a, z + d), (*b, z + d), (*b, z - deep), (*a, z - deep)], (*nn, 0), -.024, 0, occ=[.85, .85, .30, .30])


def boards(m, line, z, n, col=0, gone=(), y0=None, back=.05, dark=.10):
    """口の奥を塞ぐ縦板。口の外へはみ出す分は、壁の裏に隠れる。gone = 抜けた板の番号。"""
    a, b, lo, hi = line[:, 0].min(), line[:, 0].max(), line[0, 1] if y0 is None else y0, line[:, 1].max()
    m.face([(a, lo, z - back), (b, lo, z - back), (b, hi, z - back), (a, hi, z - back)], (0, 0, 1), "plank", 0, uv=[(.03, 0), (.04, 0), (.04, .1), (.03, .1)], occ=dark, salt=0)
    e = np.linspace(a, b, n + 1) + np.append(np.append(0, m.rng.uniform(-.03, .03, n - 1)), 0)
    for i in range(n):
        if i in gone:
            continue
        p, q, u = e[i] + .009, e[i + 1] - .009, PLANK_U[(i * 3 + col) % 14]
        zz, lean, v = z + m.rng.uniform(-.012, .012), m.rng.uniform(-.012, .012), (i * 7 + col) * .37
        k = (hi - lo) / 4
        m.face([(p, lo, zz), (q, lo, zz), (q + lean, hi, zz), (p + lean, hi, zz)], (0, 0, 1), "plank", 0, uv=[(u - .022, v), (u + .022, v), (u + .022, v - k), (u - .022, v - k)],
               tag=((i * 11 + col) % 40 - 20) / 64, occ=[.75, .75, .55, .55])


def bar(m, prof, a0, a1, axis=0, layer="plank", col=0, caps=(True, True), closed=False, occ=1.0, seed=None, wear=.3, **kw):
    """断面 prof を、軸 (0 = X、1 = Y、2 = Z) に沿って伸ばした棒。prof は、X なら (z, y)、Y なら (x, z)、Z なら (x, y) の並び。
    closed = False なら、終わりと始めの間 (見えない裏) は作らない。"""
    Q = np.asarray(prof, float)
    c, n = Q.mean(0), len(Q)
    put = {0: lambda q, a: (a, q[1], q[0]), 1: lambda q, a: (q[0], a, q[1]), 2: lambda q, a: (q[0], q[1], a)}[axis]
    l, run, u = abs(a1 - a0) / 4, 0.0, PLANK_U[col % 14]
    for i in range(n if closed else n - 1):
        p, q = Q[i], Q[(i + 1) % n]
        e = unit(q - p)
        nn = np.array([e[1], -e[0]])
        nn = nn if nn @ ((p + q) / 2 - c) > 0 else -nn
        pts = [put(p, a0), put(p, a1), put(q, a1), put(q, a0)]
        N = np.array(put(nn, 0), float)
        if layer in ("plank", "iron", "brass"):
            w = min(np.linalg.norm(q - p) / 4, .044) if layer == "plank" else np.linalg.norm(q - p) / 4
            u0 = u - w / 2 if layer == "plank" else run
            m.face(pts, N, layer, 0, uv=[(u0, col * .31), (u0, col * .31 + l), (u0 + w, col * .31 + l), (u0 + w, col * .31)], occ=occ, wear=wear, tag=((col * 7) % 40 - 20) / 64, **kw)
            run += w
        else:
            auto(m, pts, N, layer, seed=put(c, (a0 + a1) / 2) if seed is None else seed, occ=occ, wear=wear, **kw)
    for a, s, on in ((a0, -np.sign(a1 - a0), caps[0]), (a1, np.sign(a1 - a0), caps[1])):
        if on:
            m.face([put(q, a) for q in Q], put((0, 0), s), layer, 0 if layer in ("plank", "iron", "brass") else axis + 1,
                   uv=[(u + (q[0] - c[0]) * .1, (q[1] - c[1]) * .1) for q in Q] if layer in ("plank", "iron", "brass") else None, seed=put(c, a) if seed is None else seed, occ=.8 * np.min(occ), **kw)


def beam(z0, z1, y0, y1, b=.025):
    """表が +Z を向く、面を取った角材の断面 (bar の prof)。上・表・下。"""
    return [(z0, y1), (z1 - b, y1), (z1, y1 - b), (z1, y0 + b), (z1 - b, y0), (z0, y0)]


def ledge(m, x0, x1, y, z0, z1, th=.09, layer="ashlar", **kw):
    """窓の下の台。水が切れるように、前へ少し下がる。14 三角形。"""
    bar(m, [(z0, y + .02), (z1 - .02, y), (z1, y - .025), (z1 - .01, y - th), (z0, y - th)], x0, x1, 0, layer, **kw)


def basket(m, at, r=.26, h=.24, turn=(0, 0, 0), sides=8, tag=0.0):
    """空の籠。口が広く、縁に巻いた綱。"""
    i0 = m.count
    lathe(m, [(0, 0, .5), (r * .66, 0, .5, 1), (r * .92, h * .55, .85), (r, h, 1)], sides, "rope", turns=1.0, vscale=1.0, tag=tag)
    lathe(m, [(0, .03, .30), (r * .62, .03, .30, 1), (r * .95, h, .8)], sides, "rope", inside=True, turns=1.0, vscale=1.0, tag=tag, face=1)
    hoop(m, (0, h, 0), r * .985, .020, sides, 3, "rope", tag=tag + .1)
    m.move(at, turn, i0)


def ring_hook(m, at, out=.42, drop=.12):
    """鐘を吊る金具: 壁から出る腕と、空の輪 (鐘はもう無い)。at = 壁の付け根、+Z へ出る。"""
    x, y, z = at
    tube(m, [(x, y, z), (x, y + .015, z + out)], (.018, .024), 4, "iron", up=(0, 1, 0), smooth=False, caps=(False, True))
    tube(m, [(x, y - .30, z), (x, y - .02, z + out * .72)], .014, 3, "iron", up=(1, 0, 0), smooth=False, caps=(False, False))
    hoop(m, (x, y - drop, z + out - .04), (.085, .105), .013, 7, 3, "iron", axis=(1, 0, 0))
