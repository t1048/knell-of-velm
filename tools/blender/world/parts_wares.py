"""暮らしの小物: stall_3・cloth_2・barrel (art.md 8 章 区域 B)。"""
import numpy as np

from kit import Mesh, unit
from shapes import PLANK_U, hoop, lathe, tube
from town import bar, basket

FOLD = 5                                                                 # 布の襞の数


def grid(m, P, layer, both=True, salt=None, occ=1.0, uv=None, normals=None):
    """格子 P[j][i] の面。両面。法線はなめらか。"""
    P = np.asarray(P, float)
    dv, du = np.gradient(P, axis=0), np.gradient(P, axis=1)
    N = np.cross(du, -dv)
    N /= np.maximum(np.linalg.norm(N, axis=2, keepdims=True), 1e-9)
    N = N if normals is None else normals
    J, I = P.shape[:2]
    S = np.broadcast_to(np.zeros((J, I)) + (.2 if salt is None else np.asarray(salt)), (J, I))
    O = np.broadcast_to(np.asarray(occ, float), (J, I))
    for s in (1, -1) if both else (1,):
        for j in range(J - 1):
            for i in range(I - 1):
                k = [(j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i)]
                m.face([P[a] for a in k], [N[a] * s for a in k], layer, 0, uv=[uv(*a) if uv else (P[a][0] / 4 + .13, -P[a][1] / 4) for a in k],
                       salt=[S[a] for a in k], occ=[O[a] * (1 if s > 0 else .8) for a in k])


# --- 布 ----------------------------------------------------------------------
def cloth_grid(v):
    r = np.random.default_rng(1900 + v)
    xs, ys = np.linspace(-1, 1, FOLD * 2 + 1), [2.92, 1.50, .98, .10]
    wide = [[.90, .95, .97, .99], [.92, .90, .86, .80], [.86, .87, .88, .88]][v]
    P = np.zeros((4, len(xs), 3))
    for j, y in enumerate(ys):
        deep = [.030, .055, .060, .070][j]
        for i, x in enumerate(xs):
            hem = 0.0
            if j == 3:                                                    # ほつれた裾
                hem = r.uniform(0, .20) if v != 1 else .06 + .45 * max(0, x + .15) + r.uniform(0, .10)
            top = -.045 * (i % 2) if j == 0 else 0
            P[j, i] = (x * wide[j] + r.uniform(-.012, .012) * (j > 0), y + hem + top, (deep if i % 2 else -deep) + (.05 * np.sin(x * 2.2) if j else 0))
    return P


def cloth_2(v):
    """吊った布。原点は、下の端の高さの真ん中 (上の棒が y 2.95)。a = 染め布、b = 破れた染め布、c = 割れた鐘の旗。"""
    m = Mesh(1910 + v, lambda p: (1.0, max(.1, 1 - p[1] / 1.6), .15))
    P = cloth_grid(v)
    salt = np.array([.10, .15, .92, .10])[:, None] * np.ones(P.shape[1])
    grid(m, P, "dye", salt=salt, occ=np.where(np.arange(P.shape[1]) % 2, 1.0, .62)[None])
    tube(m, [(-1.0, 2.95, 0), (1.0, 2.95 - .02 * v, 0)], .022, 3, "plank", up=(0, 1, 0), plank=4 + v, caps=(False, False))
    return m


def cloth_2_marks(v):
    """旗の紋。襞に沿わせて、布の 1〜2 段目の上に重ねる。両面。"""
    m = Mesh(1920)
    P = cloth_grid(2)
    cols, w = range(3, 9), .56
    y0, y1 = P[0, :, 1].min() - .30, P[1, 0, 1] + .02
    for s in (1, -1):
        for a, b in zip(cols, list(cols)[1:]):
            q, uv = [], []
            for i, y in ((a, y1), (b, y1), (b, y0), (a, y0)):
                t = (y - P[1, i, 1]) / (P[0, i, 1] - P[1, i, 1])
                p = P[1, i] + (P[0, i] - P[1, i]) * t
                q.append(p + (0, 0, .022 * s))
                u = np.clip(.5 + p[0] / (2 * w), .01, .99)
                uv.append(((1 + (u if s > 0 else 1 - u)) / 4, (.99 - .98 * (y - y1) / (y0 - y1)) / 4))
            m.face(q, (0, 0, s), "ashlar", 0, uv=uv)
    m.C = [np.array([.42, .47, .47, .95]) for _ in m.C]
    return m


# --- 樽 ----------------------------------------------------------------------
def barrel(v):
    """a = 樽、b = ふたの割れた空の樽、c = 染め桶 (藍の液)。"""
    m = Mesh(1930 + v, lambda p: (.55 + .45 * min(1, max(0, p[1]) / .35), max(.3, 1 - p[1]), .28 + (.3 if p[1] > 1.0 else 0)))
    n = 10
    if v == 2:
        prof, hoops, top, deep = [(.41, 0, .6), (.435, .45, 1), (.45, .82, 1, 1)], (.14, .62), .82, .70
    else:
        prof, hoops, top, deep = [(.345, 0, .6), (.425, .30, 1), (.445, .54, 1), (.425, .78, 1), (.345, 1.08, 1, 1)], (.13, .54, .95), 1.08, 1.03 if v == 0 else .10
    lathe(m, prof, n, "plank", turns=.72, smooth=True, vscale=.25, tag=.1 * v)
    R = lambda y: float(np.interp(y, [p[1] for p in prof], [p[0] for p in prof]))
    for y in hoops:
        a, b = R(y - .035), R(y + .035)
        lathe(m, [(a + .018, y - .035, .8, 1), (b + .018, y + .035, 1, 1)], n, "iron", turns=.75, smooth=True)
    r = R(top)
    lathe(m, [(r, top, 1, 1), (r - .035, top, .9, 1), (min(r - .035, R(deep) - .035), deep, .30, 1)], n, "plank", turns=.72, face=1, smooth=False)
    a = np.arange(n) * 2 * np.pi / n
    q = R(deep) - .034
    disc = [(q * np.sin(t), deep, q * np.cos(t)) for t in a]
    if v == 2:                                                            # 藍の液
        m.face(disc, (0, 1, 0), "ink", 0, uv=[(p[0] / 4 + .2, p[2] / 4) for p in disc], occ=.85, wet=1.0, salt=0)
    else:
        m.face(disc, (0, 1, 0), "plank", 0, uv=[(.32 + p[0] * .05, p[2] / 4) for p in disc], occ=.75 if v == 0 else .12)
    if v == 1:                                                            # 割れて落ちかけたふた
        for i, (x0, x1, dy, tilt) in enumerate(((-.30, -.10, -.02, 6), (.12, .29, -.16, -28))):
            z = np.sqrt(max(.33 ** 2 - max(abs(x0), abs(x1)) ** 2, .01)) + .06
            k = PLANK_U[5 + i * 3]
            P = [(x0, top - .03 + dy, -z), (x1, top - .03 + dy - np.radians(tilt) * .15, -z), (x1, top - .05 + dy - np.radians(tilt) * .15, z), (x0, top - .05 + dy, z)]
            for s in (1, -1):
                m.face(P, (0, s, 0), "plank", 0, uv=[(k - .02, 0), (k + .02, 0), (k + .02, .15), (k - .02, .15)], occ=.9)
    return m


# --- 屋台 ---------------------------------------------------------------------
def canopy(m, front_, back_, sag, x0=-1.5, x1=1.5, slip=(0, 0), layer="dye"):
    """傾いた布の屋根と、前の垂れ。front_・back_ = (y, z)。slip = 左右の端の下がり。"""
    n = 6
    P = np.zeros((4, n + 1, 3))
    for i in range(n + 1):
        t = i / n
        drop = slip[0] * (1 - t) + slip[1] * t
        for j, u in enumerate((0, .5, 1.0)):
            y = back_[0] + (front_[0] - back_[0]) * u - drop * (.4 + .6 * u) - sag * np.sin(np.pi * t) * (.6 if j == 1 else .25) - (.05 if j == 1 else 0)
            P[j, i] = (x0 + (x1 - x0) * t, y, back_[1] + (front_[1] - back_[1]) * u)
        P[3, i] = P[2, i] + (0, -.17 - .09 * (i % 2) - m.rng.uniform(0, .05), .035)
    grid(m, P, layer, salt=np.array([.2, .35, .3, .8])[:, None], occ=np.array([.9, .8, 1, .8])[:, None], uv=lambda j, i: (i * .125, j * .11))


def table(m, y, tilt=0.0, x0=-1.45, x1=1.45, z0=-.55, z1=.62, n=4, col=0):
    """台の板。tilt = X の向きの傾き。"""
    e = np.linspace(z0, z1, n + 1)
    f = lambda x: y + tilt * x
    for i in range(n):
        a, b, u, w = e[i], e[i + 1], PLANK_U[(i * 4 + col) % 14], .02 * m.rng.uniform(-1, 1)
        q = [(x0 + w, f(x0), a), (x1 + w, f(x1), a), (x1 + w, f(x1), b), (x0 + w, f(x0), b)]
        uv = [(u - .022, i * .3), (u - .022, i * .3 + .72), (u + .022, i * .3 + .72), (u + .022, i * .3)]
        m.face(q, (0, 1, 0), "plank", 0, uv=uv, tag=i * .11, wear=.2)
        if i == n - 1:
            m.face([q[3], q[2], np.array(q[2]) - (0, .055, 0), np.array(q[3]) - (0, .055, 0)], (0, 0, 1), "plank", 0, uv=[(u, 0), (u, .72), (u + .012, .72), (u + .012, 0)], tag=.2, wear=[1, 1, 0, 0])
        for k, s in ((0, -1), (1, 1)):
            p, r = np.array(q[k]), np.array(q[3 - k])
            m.face([p, r, r - (0, .055, 0), p - (0, .055, 0)], (s, 0, 0), "plank", 0, uv=[(u - .02, 0), (u + .02, 0), (u + .02, .01), (u - .02, .01)], occ=.8)
    m.face([(x0, f(x0) - .055, z0), (x1, f(x1) - .055, z0), (x1, f(x1) - .055, z1), (x0, f(x0) - .055, z1)], (0, -1, 0), "plank", 0, uv=[(0, 0), (0, .7), (.25, .7), (.25, 0)], occ=.3)
    return f


def pole(m, a, b, w=.045, col=0):
    tube(m, [a, b], w, 4, "plank", up=(0, .1, 1), smooth=False, caps=(False, True), plank=col)


def stall_3(v):
    """a = 籠売り (片脚が折れて台が傾き、空の籠が 3 つ)、b = 粉と秤の店、c = つぶれて布が落ちた店。"""
    m = Mesh(1950 + v, lambda p: (.62 + .38 * min(1, max(0, p[1]) / .4), max(.15, 1 - p[1] / 1.4), .28))
    corner = [(s * 1.40, z) for z in (-.85, .80) for s in (-1, 1)]
    if v == 0:
        f = table(m, .84, .085)
        for (x, z), h in zip(corner, (2.30, 2.34, 1.98, 1.93)):
            pole(m, (x, 0, z), (x + .02, h, z), col=int(h * 10))
        for x, z, h in ((1.25, .48, None), (1.25, -.45, None), (-1.2, -.45, None)):
            pole(m, (x, 0, z), (x, f(x) - .05, z), .05, 7)
        pole(m, (-1.2, .42, .48), (-1.2, f(-1.2) - .05, .48), .05, 7)              # 折れて残った脚と、床の切れ端
        pole(m, (-1.55, .05, .98), (-1.02, .06, 1.10), .05, 7)
        canopy(m, (1.93, .90), (2.32, -.90), .12)
        basket(m, (.55, f(.55), .05), .30, .26, (0, 20, 0), 8, .1)
        basket(m, (-.35, f(-.35) + .03, .15), .23, .22, (0, 0, -4.8), 8, .2)
        basket(m, (-1.05, .24, 1.02), .27, .26, (70, 30, 0), 8, 0)                   # 転げ落ちた籠
    elif v == 1:
        f = table(m, .92, 0, col=3)
        for (x, z), h in zip(corner, (2.36, 2.30, 1.96, 1.98)):
            pole(m, (x, 0, z), (x, h, z), col=int(h * 9))
        for x in (-1.2, 1.2):
            for z in (-.45, .48):
                pole(m, (x, 0, z), (x, .87, z), .05, 4)
        table(m, .36, 0, -1.2, 1.2, -.45, .42, 2, 6)
        canopy(m, (1.94, .92), (2.34, -.90), .09)
        for x, z, s, a in ((-.85, -.05, 1.0, 10), (.95, .02, .86, 70)):               # 粉袋の形のまま固まった粉。袋はもう無い
            i0 = m.count
            lathe(m, [(.16, 0, .5), (.21, .10, .9), (.19, .26, 1), (.06, .36, .7, 1), (.10, .42, 1), (0, .40, .6)], 7, "salt", turns=.25, tag=a / 200)
            for i in range(i0, m.count):
                m.C[i] = np.array([m.C[i][0] * .8, .1, .3, 0])
            m.move((x, f(x), z), (0, a, 4), i0)
            for i in range(i0, m.count):
                m.P[i][1] = f(x) + (m.P[i][1] - f(x)) * s
        c = np.array([.05, f(0), .15])                                            # 天秤。片方の皿が下がったまま
        pole(m, c, c + (0, .52, 0), .018, 2)
        i0 = m.count
        lathe(m, [(.12, 0, .8, 1), (.09, .04, 1, 1), (0, .05, 1)], 6, "iron", turns=.25, smooth=False)
        m.move(c, (0, 0, 0), i0)
        L, R = c + (-.34, .40, 0), c + (.34, .56, 0)
        tube(m, [L, c + (0, .50, 0), R], (.012, .018), 4, "iron", up=(0, 1, 0), smooth=False)
        for p in (L, R):
            for k in range(3):
                t = k * 2.1
                tube(m, [p, p + (.11 * np.cos(t), -.26, .11 * np.sin(t))], .005, 3, "rope", caps=(False, False))
            i0 = m.count
            lathe(m, [(0, -.03, .8), (.12, 0, 1, 1), (0, -.018, .6)], 8, "iron", turns=.25)
            m.move(p + (0, -.26, 0), (0, 0, 0), i0)
        basket(m, (.30, .36, -.02), .24, .20, (0, 0, 0), 8)
        basket(m, (-.55, .36, .02), .20, .24, (0, 15, 0), 8, .2)
    else:
        f = table(m, .46, -.29, -1.35, 1.38, col=6)                                 # 右の脚が 2 本とも折れた
        for (x, z), h in zip(corner, (2.30, 1.10, 1.92, .72)):
            pole(m, (x, 0, z), (x + (.05 if x < 0 else -.16), h, z + (0 if x < 0 else .10)), col=int(h * 10))
        for z in (-.45, .48):
            pole(m, (-1.2, 0, z), (-1.2, f(-1.2) - .05, z), .05, 7)
        canopy(m, (1.88, .90), (2.28, -.90), .14, slip=(0, 1.36))
        pole(m, (.45, .05, 1.12), (1.62, .10, .92), .045, 3)
        basket(m, (.95, .27, 1.02), .26, .25, (12, 0, 168), 8, .1)                     # 伏せた籠
        basket(m, (-.75, f(-.75), .05), .25, .22, (0, 0, -16.2), 8, .2)
        basket(m, (.02, .15, 1.00), .24, .24, (74, -40, 0), 8, 0)
    return m
