"""区域 A の暮らしと仕事の跡 (WLD-6): 桶・薪・網と綱と櫂・砂の吹きだまり・割れた石畳・小さな棺。parts_shore.py が読み込む。"""
import numpy as np

from kit import Mesh, front, rot, top
from shapes import PLANK_U, box_faces, clip, hoop, hull_box, lathe, put_faces, tube


def shade(p):
    return .55 + .45 * min(1, max(0, p[1]) / .35), max(.25, 1 - p[1] * 1.2), .32


def pail(m, at, r, h, turn=(0, 0, 0), water=True, n=9):
    """手桶。輪 2 本と、中の水 (無ければ底)。"""
    i0 = m.count
    lathe(m, [(r * .86, 0, .55), (r * .95, h * .5, 1), (r, h, 1, 1)], n, "plank", turns=.6, tag=.1)
    for y in (h * .22, h * .74):
        a = r * (.86 + .14 * y / h)
        lathe(m, [(a + .014, y - .022, .8, 1), (a + .018, y + .022, 1, 1)], n, "iron", turns=.6)
    deep = h * (.80 if water else .10)
    lathe(m, [(r, h, 1, 1), (r - .028, h, .9, 1), (r * .92 - .028, deep, .35, 1)], n, "plank", turns=.6, face=1, smooth=False)
    a = np.arange(n) * 2 * np.pi / n
    q = r * .92 - .027
    m.face([(q * np.sin(t), deep, q * np.cos(t)) for t in a], (0, 1, 0), "iron" if water else "plank", 0, uv=[(.31 + .04 * np.sin(t), .04 * np.cos(t)) for t in a],
           occ=.55 if water else .3, wet=1.0 if water else .5, salt=0)
    for s in (-1, 1):                                                   # 持ち手の耳
        put_faces(m, hull_box((.035, .16, .07)), (s * (r - .012), h + .05, 0), layers=("plank",) * 3)
    tube(m, [(-(r - .012), h + .09, 0), (0, h + .11, .02), (r - .012, h + .09, 0)], .013, 4, "plank", plank=3, smooth=False, caps=(False, False))
    m.move(at, turn, i0)


def tub_a(v):
    """a = 水を張った桶 2 つ、b = 大きなたらいと、転がった空の手桶。"""
    m = Mesh(3000 + v, shade)
    if v == 0:
        pail(m, (-.18, 0, .05), .25, .34)
        pail(m, (.36, 0, -.16), .20, .28, (0, 50, 0))
    else:
        n = 11
        lathe(m, [(.46, 0, .5), (.50, .18, 1), (.53, .34, 1, 1)], n, "plank", turns=.9, tag=.2)
        for y in (.07, .26):
            lathe(m, [(.475 + y * .15, y - .024, .8, 1), (.482 + y * .15, y + .024, 1, 1)], n, "iron", turns=.9)
        lathe(m, [(.53, .34, 1, 1), (.495, .34, .9, 1), (.470, .24, .4, 1)], n, "plank", turns=.9, face=1, smooth=False)
        a = np.arange(n) * 2 * np.pi / n
        m.face([(.471 * np.sin(t), .24, .471 * np.cos(t)) for t in a], (0, 1, 0), "iron", 0, uv=[(.5 + .1 * np.sin(t), .1 * np.cos(t)) for t in a], occ=.6, wet=1.0, salt=0)
        pail(m, (.86, .19, .30), .19, .27, (0, 25, 82), water=False)
    return m


def log(m, at, r, long, turn, k, sides=7):
    i0 = m.count
    tube(m, [(-long / 2, 0, 0), (long / 2, 0, 0)], (r, r * .92), sides, "plank", up=(0, 1, 0), plank=k, smooth=True, along=.3)
    m.move(at, turn, i0)


def firewood(v):
    """a = 杭 2 本の間に積んだ薪、b = 割り台と散った薪。"""
    m = Mesh(3010 + v, shade)
    r = m.rng
    if v == 0:
        for s in (-1, 1):
            tube(m, [(0, -.05, s * .70), (.02 * s, .78, s * .74)], .035, 4, "plank", plank=5 + s, smooth=False)
        y, row = .075, 0
        for count in (9, 8, 9, 7, 5):
            for i in range(count):
                z = (i - (count - 1) / 2) * .150 + r.uniform(-.012, .012)
                log(m, (r.uniform(-.05, .05), y + r.uniform(-.01, .01), z), r.uniform(.062, .078), r.uniform(.44, .54), (0, r.uniform(-4, 4), 0), int(r.integers(14)), 5)
            y, row = y + .128, row + 1
    else:
        lathe(m, [(.29, 0, .5), (.25, .10, .9), (.24, .40, 1, 1)], 9, "plank", turns=.5, smooth=False)
        a = np.arange(9) * 2 * np.pi / 9
        m.face([(.24 * np.sin(t), .40, .24 * np.cos(t)) for t in a], (0, 1, 0), "plank", 0, uv=[(.31 + .02 * np.sin(t), .02 * np.cos(t)) for t in a], occ=.95)
        for x, z, t in ((.55, .20, 25), (.62, -.18, 80), (-.45, .42, -30), (-.20, -.52, 10), (.30, .60, 130), (-.62, -.10, 60)):
            log(m, (x, .06, z), r.uniform(.055, .072), r.uniform(.40, .50), (0, t, 0), int(r.integers(14)), 5)
        log(m, (.02, .47, .03), .068, .30, (0, 40, 78), 4, 5)
    return m


def gear(v):
    """a = 巻いた綱と浮き玉、b = 櫂 2 本と魚籠、c = 広げて干した網の山。"""
    m = Mesh(3020 + v, shade)
    r = m.rng
    if v == 0:
        for k, (R, y) in enumerate(((.34, .035), (.31, .10), (.335, .165), (.29, .225))):
            hoop(m, (r.uniform(-.02, .02), y, r.uniform(-.02, .02)), (R, R * .94), .036, 12, 5, "rope", along=1.0, occ=.8 + .05 * k)
        tube(m, [(.30, .22, .10), (.42, .10, .26), (.60, .03, .34), (.86, .03, .22), (1.02, .03, .36)], .032, 5, "rope", up=(0, 1, 0), along=1.0)
        for x, z in ((-.52, .22), (-.44, .44), (-.64, .42)):
            i0 = m.count
            lathe(m, [(0, -.10, .7), (.092, -.04, .9), (.095, .04, 1), (0, .10, 1)], 7, "plank", turns=.14, tag=x * .3)
            m.move((x, .09, z), (70, x * 400, 20), i0)
    elif v == 1:
        for z, t, k in ((-.10, 3, 2), (.14, -5, 9)):
            i0 = m.count
            tube(m, [(-1.35, .04, 0), (.70, .05, 0)], .030, 5, "plank", up=(0, 1, 0), plank=k, smooth=False)
            put_faces(m, box_faces((.80, .028, .17), .012, r, .02), (1.06, .05, 0), layers=("plank",) * 3)
            m.move((0, 0, z), (0, t, 0), i0)
        i0 = m.count
        lathe(m, [(.17, 0, .5), (.22, .16, .9), (.15, .34, 1, 1)], 9, "rope", turns=1.0, vscale=1.0)
        lathe(m, [(.15, .34, 1, 1), (.13, .34, .8, 1), (.18, .10, .15, 1)], 9, "rope", turns=1.0, face=1)
        hoop(m, (0, .35, 0), .145, .018, 9, 4, "plank")
        m.move((-.70, 0, .52), (0, 0, 0), i0)
    else:
        rim = [net_at(i / 24 * 2 * np.pi, 1.0) + (0, .012, 0) for i in range(24)]      # 縁の綱
        tube(m, rim, .016, 4, "rope", up=(0, 1, 0), closed=True, along=1.0)
        for i in range(1, 24, 3):
            i0 = m.count
            lathe(m, [(0, -.085, .7), (.078, -.03, .9), (.080, .03, 1), (0, .085, 1)], 6, "plank", turns=.12, tag=i * .03)
            m.move(rim[i] + (0, .06, 0), (60, i * 50, 10), i0)
    return m


def net_at(t, q):
    """広げて干した網の面。t = 角度、q = 中心からの割合。中ほどに襞が寄って浮く。"""
    e = float(ragged(np.array([t]), 5, ((2, .12), (3, .09), (5, .05)))[0])
    return np.array([1.05 * e * q * np.sin(t), .012 + .16 * (1 - q) ** .6 * (.55 + .45 * np.sin(t * 5 + q * 4)) * min(1, q * 5), .72 * e * q * np.cos(t)])


def gear_marks(v):
    """網の目。kit_marks の網の升。両面。"""
    m = Mesh(3060)
    n, k = 16, 3
    for j in range(k):
        q0, q1 = 1 - j / k, 1 - (j + 1) / k
        for i in range(n):
            a, b = i / n * 2 * np.pi, (i + 1) / n * 2 * np.pi
            q = [net_at(a, q0), net_at(b, q0), net_at(b, q1), net_at(a, q1)]
            q = q[:3] if j == k - 1 else q
            uv = [((2.5 + p[0] * .36) / 4, (2.5 + p[2] * .46) / 4) for p in q]
            for s in (1, -1):
                m.face(q, (0, s, 0), "rope", 0, uv=uv)
    m.C = [np.array([.115, .125, .110, 1]) for _ in m.C]
    return m


def ragged(a, seed, amounts=((3, .16), (5, .12), (9, .10), (14, .07))):
    """縁のでこぼこ。a = 角度の並び。"""
    r = np.random.default_rng(seed)
    return 1 + sum(k * np.sin(a * f + r.uniform(0, 6.28)) for f, k in amounts)


def sand_drift(v):
    """風で寄った砂。床の上に薄く乗る。当たりは無い (高さ 0.10 m まで)。a = 風の筋を引く薄い広がり、b = 壁ぎわ (−Z が壁)。"""
    m = Mesh(3030 + v, lambda p: (1, .35, .25))
    if v == 0:
        n, rings = 34, (1.0, .72, 0)
        a = np.arange(n) * 2 * np.pi / n
        rad = ragged(a, 7, ((2, .14), (3, .13), (5, .09), (9, .04))) * (1 + .28 * np.maximum(0, np.sin(a)) ** 3)          # +X へ筋が伸びる
        P = [[np.array([1.35 * rad[i] * q * np.sin(a[i]), [-.004, .034, .062][k], .72 * rad[i] * q * np.cos(a[i])]) for i in range(n)] for k, q in enumerate(rings)]
        for k in range(2):
            for i in range(n):
                j = (i + 1) % n
                q = [P[k][i], P[k][j], P[k + 1][j], P[k + 1][i]] if k < 1 else [P[k][i], P[k][j], P[k + 1][0]]
                m.face(q, (0, 1, 0), "sand", 2, seed=(0, 0, 0), occ=([.80, .80, 1, 1] if k == 0 else 1.0))
        return m
    n = 22
    x = np.linspace(-1.9, 1.9, n)
    long = .75 * np.maximum(.05, 1 - (np.abs(x) / 1.95) ** 2.2) * ragged(np.linspace(0, 6.28, n), 11, ((3, .14), (5, .10), (8, .05)))
    P = [[np.array([x[i], [.17, .10, .035, -.004][k] * min(1, long[i] / .55), long[i] * q]) for i in range(n)] for k, q in enumerate((0, .35, .72, 1.0))]
    for k in range(3):
        for i in range(n - 1):
            m.face([P[k][i], P[k][i + 1], P[k + 1][i + 1], P[k + 1][i]], (0, 1, .25), "sand", 2, seed=(0, 0, 0), occ=[1, 1, .85, .85] if k == 2 else 1.0)
    return m


def paving_gap(v):
    """割れて沈み、持ち上がった石畳。床の上に重ねる。当たりは無い (高さ 0.07 m まで)。割れた石が縁を隠す。"""
    m = Mesh(3040 + v * 3, lambda p: (1, .55, .35))
    r = m.rng
    n = 18
    a = np.arange(n) * 2 * np.pi / n
    rad = ragged(a, 21 + v, ((2, .20), (4, .14), (7, .10))) * [.72, .92][v]
    edge = [np.array([rad[i] * np.sin(a[i]), .004, rad[i] * .82 * np.cos(a[i])]) for i in range(n)]
    for i in range(n):                                                 # 抜けた所に溜まった砂
        m.face([(0, .012, 0), edge[i], edge[(i + 1) % n]], (0, 1, 0), "sand", 2, seed=(0, 0, 0), occ=[.72, .50, .50], wet=.7)
    count = [9, 11][v]
    for i in range(count):
        t = i / count * 2 * np.pi + r.uniform(-.16, .16)
        k = int(round(t / (2 * np.pi) * n)) % n
        s = r.uniform(.30, .50) * [1, 1.1][v]
        reach = r.uniform(.86, 1.04) if i % 4 else r.uniform(.30, .50)       # 4 個に 1 個は内側へ落ちている
        at = (edge[k][0] * reach, r.uniform(-.012, .012), edge[k][2] * reach)
        q = r.uniform(0, 180)
        F = clip(box_faces((s, .07, s * r.uniform(.6, .95)), .012, r, .16), (np.cos(q), 0, np.sin(q)), s * r.uniform(.12, .32))
        F = clip(F, (np.cos(q + 2), 0, np.sin(q + 2)), s * r.uniform(.24, .40))
        put_faces(m, F, at, (r.uniform(-4, 4), r.uniform(0, 180), r.uniform(-4, 4)), layers=("slab", "slab", "rock"), floor=0.0, low=.2)
    return m


def small_coffin(v):
    """子どもの棺。長さ 1.26 m、頭は −Z。ふたは釘を打たず、+Z の足もとへずれ落ちている。中は空。"""
    m = Mesh(3050, lambda p: (.6 + .4 * min(1, max(0, p[1]) / .3), .35, .75 if p[1] < .16 else .30))
    out = np.array([(-.17, -.63), (.17, -.63), (.25, -.28), (.16, .63), (-.16, .63), (-.25, -.28)])
    inn = out * (.86, .95)
    k = len(out)
    c = lambda q, y: (q[0], y, q[1])
    for i in range(k):
        a, b, p, q = out[i], out[(i + 1) % k], inn[i], inn[(i + 1) % k]
        d = np.array([b[1] - a[1], 0, a[0] - b[0]])
        d = d if d @ np.array([a[0] + b[0], 0, a[1] + b[1]]) > 0 else -d
        l, u = np.linalg.norm(b - a) / 4, PLANK_U[(i * 5) % 14]
        for y0, y1, s in ((-.02, .17, 0), (.175, .35, 4)):               # 板 2 段
            w = PLANK_U[(i * 5 + s) % 14]
            m.face([c(a, y0), c(b, y0), c(b, y1), c(a, y1)], d, "plank", 0, uv=[(w - .02, 0), (w - .02, l), (w + .02, l), (w + .02, 0)], tag=i * .1)
        m.face([c(a, .35), c(b, .35), c(q, .35), c(p, .35)], (0, 1, 0), "plank", 0, uv=[(u - .005, 0), (u - .005, l), (u + .005, l), (u + .005, 0)], wear=.7)
        m.face([c(p, .35), c(q, .35), c(q, .05), c(p, .05)], -d, "plank", 0, uv=[(u - .02, 0), (u - .02, l), (u + .02, l), (u + .02, 0)], occ=[.8, .8, .2, .2])
    m.face([c(p, .05) for p in inn], (0, 1, 0), "cloth", 0, uv=[(p[0] / 2, p[1] / 2) for p in inn], occ=.35, salt=.5)
    i0 = m.count                                                       # ふた
    P = out * 1.05
    for y, s in ((.035, 1), (0, -1)):
        m.face([c(p, y) for p in P], (0, s, 0), "plank", 0, uv=[(.32 + p[0] * .16, p[1] / 4) for p in P], occ=1 if s > 0 else .5)
    for i in range(k):
        a, b = P[i], P[(i + 1) % k]
        d = np.array([b[1] - a[1], 0, a[0] - b[0]])
        d = d if d @ np.array([a[0] + b[0], 0, a[1] + b[1]]) > 0 else -d
        m.face([c(a, 0), c(b, 0), c(b, .035), c(a, .035)], d, "plank", 0, uv=[(.3, 0), (.3, .2), (.31, .2), (.31, 0)], wear=.6)
    m.move((.20, .175, .86), (15, 24, 0), i0)
    return m
