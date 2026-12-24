"""共通の建物の部品: 柱・丸天井・階段・胸壁・扉・碑文 (art.md 8 章)。寸法と座標は kit.py の決まり。"""
import numpy as np

from kit import Mesh, Plane, back, bell, front, offset_line, rot, side, top, unit
from parts_stone import COURSE, MOUTH_2, MOUTH_4, mouth_half, wall_shade


# --- 柱 -------------------------------------------------------------------
def pillar_6(v):
    """八角。台座は末広がり、柱頭は逆さの鐘。胴は石を 4 つ積んだ形で、中ほどが 4 cm 細い。"""
    m = Mesh(400 + v, wall_shade)
    joints = [[.62, 1.72, 2.95, 4.05, 5.08], [.62, 2.05, 3.05, 4.30, 5.08]][v]
    R = lambda y: .325 - .035 * np.sin(np.pi * np.clip((y - .62) / 4.46, 0, 1))
    prof = [(.425, -.06, .7), (.425, .20, 1), (.395, .235, .9), (.380, .44, .95), (.335, .60, .8)]
    tags = [0, 5, 0, 0]
    for k in range(4):
        a, b = joints[k], joints[k + 1]
        prof += [(R(a) - .022, a, .30), (R(a), a + .028, 1), (R(b), b - .028, 1)]
        tags += [0, 0, 9 * k - 14]
        tags[-2] = tags[-1]
    prof += [(R(5.08) - .02, 5.08, .30), (.345, 5.12, .95), (.350, 5.20, 1), (.318, 5.24, .75), (.335, 5.50, 1), (.410, 5.72, .95), (.425, 5.78, 1), (.425, 6.0, .85)]
    tags += [0, 3, 3, 3, 12, 12, 12, 12]
    if v == 1:                                        # 欠けた柱: 台座の 1 段を落として、胴の角に欠けを入れる
        prof[1] = (.425, .16, 1)
    m.rings(8, prof, tags=[t / 64 for t in tags], uv_turns=.75)
    a = np.pi / 8 + np.arange(8) * np.pi / 4
    m.face([(.425 * np.cos(t), 6.0, .425 * np.sin(t)) for t in a], (0, 1, 0), "ashlar", 2)
    return m


# --- 丸天井 -----------------------------------------------------------------
RISE = .70


def arc(t):
    """x・z = ±2 で 0、中央で RISE になる弧。"""
    return RISE * np.sqrt(np.clip(1 - (np.asarray(t, float) / 2) ** 2, 0, 1)) ** 1.15


def vault_4(v):
    """4 枚の曲面が対角で合わさる浅い天井。境には半分の幅の帯があり、隣の区画と合わせて 1 本の梁に見える。"""
    m = Mesh(420 + v, lambda p: (.55 + .45 * min(1, max(0, p[1]) / .5), .5, .35))
    ts = np.array([-2, -1.55, -.85, 0, .85, 1.55, 2])
    for ax in (0, 1):                                # ax=0: x の端へ向く 2 枚 (高さは z で決まる)
        for s in (-1, 1):
            for i in range(6):
                a, b = ts[i], ts[i + 1]
                ha, hb = arc(a), arc(b)
                q = [(s * 2, ha, a), (s * 2, hb, b), (s * abs(b), hb, b), (s * abs(a), ha, a)]
                q = q if ax == 0 else [(z, y, x) for x, y, z in q]
                if i in (0, 5):                      # 端は細い三角になる
                    q = [p for k, p in enumerate(q) if not (abs(abs((a, b)[(0, 1, 1, 0)[k]]) - 2) < 1e-9 and k in (2, 3))]
                n = np.array([0, -(b - a), hb - ha])
                n = n if ax == 0 else n[[2, 1, 0]]
                m.face(q, n, "ashlar", 2, seed=((s * 1.5, 0, i * .5 + v) if ax == 0 else (i * .5 + v, 0, s * 1.5)), occ=.9)
    w = .125                                          # 対角の肋
    for k in range(4):
        d = np.array([(1, 1), (1, -1), (-1, -1), (-1, 1)][k], float)
        across = np.array([-d[1], d[0]]) / np.sqrt(2)
        t = [1.90, 1.40, .75, .12]
        for a, b in zip(t, t[1:]):
            pa, pb = [np.array([d[0] * q, arc(q), d[1] * q]) for q in (a, b)]
            down, c3 = np.array([0, -.15, 0]), np.array([across[0], 0, across[1]]) * w
            n = unit(np.cross(pb - pa, c3))
            n = n if n[1] < 0 else -n
            tag = (int(a * 9) + k * 7 - 20) / 64
            l = np.linalg.norm(pb - pa)
            u0 = a * .35
            m.face([pa + down - c3, pb + down - c3, pb + down + c3, pa + down + c3], n, "ashlar", 0, uv=[(u0, 0), (u0 + l / 4, 0), (u0 + l / 4, .06), (u0, .06)], tag=tag)
            for s in (-1, 1):
                m.face([pa + down + c3 * s, pb + down + c3 * s, pb + c3 * s * 1.25 + (0, .05, 0), pa + c3 * s * 1.25 + (0, .05, 0)], c3 * s + (0, -.02, 0), "ashlar", 0,
                       uv=[(u0, .1), (u0 + l / 4, .1), (u0 + l / 4, .15), (u0, .15)], tag=tag, occ=[1, 1, .5, .5])
    e = np.array([-2, -1.3, 0, 1.3, 2])               # 境の帯 (半分)
    for ax in (0, 1):
        for s in (-1, 1):
            for a, b in zip(e, e[1:]):
                y = lambda q: arc(q) - .13
                pts = [(s * 2, y(a), a), (s * 2, y(b), b), (s * 1.80, y(b), b), (s * 1.80, y(a), a)]
                up = [(s * 1.80, y(a), a), (s * 1.80, y(b), b), (s * 1.76, arc(b) + .06, b), (s * 1.76, arc(a) + .06, a)]
                n = np.array([0, -(b - a), y(b) - y(a)])
                n2 = np.array([-s, -.1, 0])
                if ax:
                    pts, up, n, n2 = [p[::-1] for p in pts], [p[::-1] for p in up], n[::-1], n2[::-1]
                sd = (s * 2, 0, (a + b) / 2) if ax == 0 else ((a + b) / 2, 0, s * 2)
                m.face(pts, n, "ashlar", 2, seed=sd)
                m.face(up, n2, "ashlar", 1 if ax == 0 else 3, occ=[1, 1, .5, .5])
    n = 8                                            # 中央の輪の飾り
    ang = np.arange(n + 1) * 2 * np.pi / n + np.pi / 8
    for (r0, y0), (r1, y1) in zip([(.40, RISE - .06), (.34, RISE - .24), (.20, RISE - .24)], [(.34, RISE - .24), (.20, RISE - .24), (.17, RISE - .08)]):
        for i in range(n):
            p = [(r * np.cos(t), y, r * np.sin(t)) for r, y, t in ((r0, y0, ang[i]), (r0, y0, ang[i + 1]), (r1, y1, ang[i + 1]), (r1, y1, ang[i]))]
            am = (ang[i] + ang[i + 1]) / 2
            nn = np.array([(y0 - y1) * np.cos(am), -(r0 - r1), (y0 - y1) * np.sin(am)])
            m.face(p, nn, "ashlar", 0, uv=[(i / 16, 0), (i / 16 + 1 / 16, 0), (i / 16 + 1 / 16, .05), (i / 16, .05)], tag=.3, occ=.9 if r1 > .18 else .5)
    m.face([(.17 * np.cos(t), RISE - .08, .17 * np.sin(t)) for t in ang[:-1]], (0, -1, 0), "ashlar", 2, occ=.35)
    m.quad(top(1.0), -2, 2, -2, 2, 0)                # 上の面 (月の光が天井を抜けないようにする)
    return m


# --- 階段 -------------------------------------------------------------------
def stair_line(z):
    """段の先を結ぶ線の高さ。"""
    return min(3.0, .3 + (3 - z) / 2)


def stairs(v, half):
    m = Mesh(440 + v + int(half * 10), lambda p: (1.0, max(.2, 1 - p[1] / 2), .30))
    w = half - .20                                   # 縁石の内側
    r = m.rng
    chipped = r.integers(3, 7)
    for k in range(10):
        y0, y1, z1 = .3 * k, .3 * (k + 1), 3 - .6 * k
        z0 = z1 - .6
        if half > 1:
            js = [r.uniform(-.85, -.45), r.uniform(.45, .85)] if k % 4 == 1 else [r.uniform(-.60, .60) if k % 2 else r.uniform(-.3, .3)]
        else:
            js = [r.uniform(-.25, .25)] if k % 2 else []
        xs = [-w] + js + [w]
        for i, (a, b) in enumerate(zip(xs, xs[1:])):
            worn = [-.022 if abs(x) < .6 else 0 for x in (a, b)]
            big = half > 1 and k == chipped and i == 0
            drop = .035
            m.stone(top(y1), [(a, z0 - .04), (b, z0 - .04), (b, z1), (a, z1)], 0, [0, 0, -drop, -drop], .042, layer="slab", open_=(0,), rim=0,
                    skip=[3] if i == 0 else ([1] if i == len(xs) - 2 else []), seed=((a + b) / 2 + k * .25, z0 + .3), tilt=.003, offsets=[0, 0, worn[1], worn[0]],
                    chip={2: .20} if big else ({3: .07} if half == 1 and (k + v) % 4 == 1 else {}), dark=.75)
            pl = front(z1)                           # 蹴上げ
            m.face([pl.p(a, y0 - .03), pl.p(b, y0 - .03), pl.p(b, y1 - drop), pl.p(a, y1 - drop)], (0, 0, 1), "slab", 3, occ=[.38, .38, .9, .9], seed=((a + b) / 2, y0 + .15 + k * .25, 0))
    for s in (-1, 1):                                # 縁石: 段の線に沿う 4 個の長い石
        xo, xi = s * half, s * w
        zs = [3.0, 1.55, .15, -1.2, -2.4, -3.0]
        ht = lambda z: stair_line(z) + .20 - (.12 if z < -2.9 else 0)
        for i, (a, b) in enumerate(zip(zs, zs[1:])):
            d = .006 * (i % 2)
            ya, yb = ht(a) - d, ht(b) - d
            c = .03
            n = np.array([0, a - b, yb - ya])
            sd = (xo, ya, (a + b) / 2)
            lay = dict(layer="ashlar", seed=sd)
            m.face([(xo - s * c, ya, a - .012), (xi + s * c, ya, a - .012), (xi + s * c, yb, b + .012), (xo - s * c, yb, b + .012)], n, mode=2, salt=.6, **lay)
            for x, x2, sg in ((xo, xo - s * c, s), (xi, xi + s * c, -s)):
                m.face([(x2, ya, a - .012), (x2, yb, b + .012), (x, yb - .04, b), (x, ya - .04, a)], n + np.array([sg * 2, 0, 0]), mode=2, wear=[1, 1, 0, 0], **lay)
                low = .36 if x == xo else .62             # 内側は、段の奥の角まで下ろす
                pts = [(x, ya - .04, a), (x, yb - .04, b), (x, yb - low, b), (x, ya - low, a)]
                m.face(pts, (sg, 0, 0), mode=1, occ=[1, 1, .6, .6], **{**lay, "seed": (0, 1 + i * .5, sd[2])})
        pl = side(xo - s * .012, s)                    # 外の側面: 縁石の下に、壁と同じ高さの段で石を積む
        zf = lambda y: float(np.clip(3 - 2 * (y - .16), -2.95, 3.0))
        for k in range(5):
            ya, yb = COURSE[k] if k else -.06, COURSE[k + 1]
            m.stone(pl, [(-3.0, ya), (zf(max(ya, 0)), ya), (zf(yb), yb), (-3.0, yb)], 0, -.035, .030, skip=[0] if k == 0 else [], tilt=.004)
        m.face([(xo - s * .055, -.06, -3), (xo - s * .055, -.06, 3), (xo - s * .055, .30, 3), (xo - s * .055, 3.05, -2.5), (xo - s * .055, 3.05, -3)], (s, 0, 0), "ashlar", 1, occ=.25)
        m.face([(xo, -.06, 3), (xi, -.06, 3), (xi, ht(3) - .04, 3), (xo, ht(3) - .04, 3)], (0, 0, 1), "ashlar", 3, occ=[.6, .6, 1, 1])
        m.face([(xo, ht(3) - .04, 3), (xi, ht(3) - .04, 3), (xi + s * .03, ht(3), 2.988), (xo - s * .03, ht(3), 2.988)], (0, .7, .7), "ashlar", 3, wear=.8)
        m.face([(xo, 2.9, -3), (xi, 2.9, -3), (xi, ht(-3) - .04, -3), (xo, ht(-3) - .04, -3)], (0, 0, -1), "ashlar", 3)
        m.face([(xo, ht(-3) - .04, -3), (xi, ht(-3) - .04, -3), (xi + s * .03, ht(-3), -2.988), (xo - s * .03, ht(-3), -2.988)], (0, .7, -.7), "ashlar", 3)
    m.quad(back(3), -half, half, -.06, 2.97, 0)
    return m


def stair_2(v):
    return stairs(v, 1.0)


def stair_4(v):
    return stairs(v + 5, 2.0)


# --- 胸壁 -------------------------------------------------------------------
def parapet_2(v):
    """a・b = 続く胸壁、c = 落ちる縁の版 (手すりが折れて鉄の芯が出る)。外は +Z。"""
    white = .95 if v == 2 else .55
    m = Mesh(460 + v, lambda p: (.65 + .35 * min(1, max(0, p[1]) / .4), max(.2, .9 - p[1]), white if p[1] > .8 or v == 2 else .4))
    hz, sill, head = .11, .20, .90
    cells = [-.75, -.25, .25, .75]
    alive = {0: [0, 1, 2, 3], 1: [0, 1, 2, 3], 2: [0]}[v]
    for s, pl in ((1, front(.0)), (-1, back(.0))):    # 台
        m.quad(pl, -1, 1, SK, sill - .03, hz + .035, seed=(0, 0))
        m.face([pl.p(-1, sill - .03, hz + .035), pl.p(1, sill - .03, hz + .035), pl.p(1, sill, hz), pl.p(-1, sill, hz)], pl.n + np.array([0, 1, 0]), "ashlar", 3, seed=(0, 0, 0), wear=.7, salt=.8)
    m.quad(top(sill), -1, 1, -hz, hz, 0, salt=.9, occ=.8)
    for i in alive:
        c = cells[i]
        w = np.array([(-.155, sill), (-.125, .60), (-.075, .79), (.075, .79), (.125, .60), (.155, sill)]) + (c, 0)
        for pl in (front(), back()):
            L, R = c - .25, c + .25
            F = lambda pts, o=1.0: m.face([pl.p(x, y, hz) for x, y in pts], pl.n, "ashlar", 3, seed=(round(L * 4) / 4, .5, 0), occ=o)
            F([(L, sill), w[0], w[1], (L, .60)], [.7, .7, 1, 1])
            F([(L, .60), w[1], w[2], (L, head)])
            F([(L, head), w[2], w[3], (R, head)])
            F([(R, .60), w[4], w[3], (R, head)])
            F([(R, sill), w[5], w[4], (R, .60)], [.7, .7, 1, 1])
        for a, b in zip(w, w[1:]):
            t = unit(b - a)
            m.face([(*a, hz), (*b, hz), (*b, -hz), (*a, -hz)], (t[1], -t[0], 0), "ashlar", 0, uv=[(a[1] / 4 + i * .2, 0), (b[1] / 4 + .02 + i * .2, 0), (b[1] / 4 + .02 + i * .2, .055), (a[1] / 4 + i * .2, .055)], occ=.7, tag=.2)
    # 笠石: 外 (+Z) へ低く傾く
    spans = {0: [(-1, .12), (.12, 1)], 1: [(-1, -.30), (-.30, 1)], 2: [(-1, -.52)]}[v]
    for a, b in spans:
        prof = [(-.15, head), (-.15, 1.07), (-.12, 1.10), (.13, 1.05), (.165, 1.01), (.165, head)]
        g0, g1 = (0 if a == -1 else .012), (0 if b == 1 else .012)
        sd = (-1, 1) if a == -1 else (1, 1)
        for k in range(5):
            (z0, y0), (z1, y1) = prof[k], prof[k + 1]
            n = np.array([0, z1 - z0, -(y1 - y0)])
            mode = 3 if abs(n[2]) > abs(n[1]) else 2
            m.face([(a + g0, y0, z0), (b - g1, y0, z0), (b - g1, y1, z1), (a + g0, y1, z1)], n, "ashlar", mode, seed=(sd[0], .75, .75), wear=.5 if k in (1, 3) else 0)
        m.quad(Plane((0, head, 0), (1, 0, 0), (0, 0, 1), (0, -1, 0), 2), a, b, -.15, .165, 0, occ=.5)
        for x, sg, show in ((a, -1, a == -1), (b, 1, b == 1 or v == 2)):
            if show:
                m.face([(x - sg * (g1 if sg > 0 else g0), y, z) for z, y in prof], (sg, 0, 0), "ashlar", 1)
    if v < 2:
        for x, s in ((-1, -1), (1, 1)):
            m.quad(side(x, s), -hz, hz, sill, head, 0)
            m.quad(side(x, s), -hz - .035, hz + .035, SK, sill, 0)
        return m
    m.quad(side(-1, -1), -hz, hz, SK, head, 0)
    m.quad(side(1, 1), -hz - .035, hz + .035, SK, sill, 0)
    m.quad(side(-.5, 1), -hz, hz, sill, head, 0, occ=[.6, .6, 1, 1], salt=1.0)
    for x, h, lean in ((-.28, .62, 6), (.24, .48, -14), (.74, .36, 22)):       # 折れた小柱と鉄の芯
        i0 = m.count
        m.block((0, h * .28, 0), (.20, h * .56, .19), bevel=.03, jitter=.10)
        m.rings(4, [(.014, h * .5, .8), (.012, h + .10, 1)], "iron")
        m.move((x, sill - .02, 0), (lean * .4, 0, lean), i0)
    return m


SK = -.06


# --- 扉 -------------------------------------------------------------------
def _wood_shade(p):
    return .72 + .28 * min(1, max(0, p[1]) / .5), max(.15, 1 - p[1] / 1.3), max(.1, .75 - abs(p[1] - .75) * 1.2)


def board(m, line, a, b, z, half, col, seam=.009):
    """縦板 1 枚。line = 扉の輪郭。上の端は輪郭に合わせて切る。"""
    ytop = lambda x: float(np.interp(abs(x), -line[:len(line) // 2 + 1, 0][::-1], line[:len(line) // 2 + 1, 1][::-1]))
    a, b = a + seam, b - seam
    up = [(a, ytop(a)), ((a + b) / 2, ytop((a + b) / 2)), (b, ytop(b))]
    poly = [(b, .02), *up[::-1], (a, .02)]
    u0 = PLANK_U[col % len(PLANK_U)]
    uv = lambda p: (u0 + (p[0] - (a + b) / 2) / (b - a) * .040, -p[1] / 4 + col * .37)
    for s in (1, -1):
        pl = Plane((0, 0, z), (1, 0, 0), (0, 1, 0), (0, 0, s), 0)
        m.stone(pl, poly, half, half - .014, .012, layer="plank", uv=uv, tag=((col * 11) % 40 - 20) / 64, tilt=.0025, skip=(len(poly) - 1,), dark=.8, vary=.7)
    n = len(poly)
    for i in range(n - 1):
        p, q = np.array(poly[i]), np.array(poly[i + 1])
        t = unit(q - p)
        nn = np.array([t[1], -t[0]])
        c = np.array([(a + b) / 2, 1.0])
        nn = nn if nn @ ((p + q) / 2 - c) > 0 else -nn
        h = half - .014
        m.face([(*p, z + h), (*q, z + h), (*q, z - h), (*p, z - h)], (*nn, 0), "plank", 0, uv=[(u0, -p[1] / 4), (u0, -q[1] / 4), (u0 + .02, -q[1] / 4), (u0 + .02, -p[1] / 4)], occ=.45)


PLANK_U = [.0275, .095, .166, .240, .319, .391, .455, .526, .604, .679, .758, .834, .903, .970]     # layers.plank の板の中央 (0..1)


def strip(m, line, w, z, s, th=.014, layer="iron", ends_=True):
    """折れ線に沿う帯。z = 裏の位置、s = 表の向き (+1 / -1)。"""
    L, R = offset_line(line, w / 2), offset_line(line, -w / 2)
    run = 0
    for i in range(len(line) - 1):
        l = np.linalg.norm(line[i + 1] - line[i])
        u0, u1 = run / 4, (run + l) / 4
        c = .008
        f = [(*(L[i] + (R[i] - L[i]) * c / w), z + s * th), (*(L[i + 1] + (R[i + 1] - L[i + 1]) * c / w), z + s * th),
             (*(R[i + 1] + (L[i + 1] - R[i + 1]) * c / w), z + s * th), (*(R[i] + (L[i] - R[i]) * c / w), z + s * th)]
        m.face(f, (0, 0, s), layer, 0, uv=[(u0, 0), (u1, 0), (u1, w / 4), (u0, w / 4)], tag=.1)
        for e, (p, q) in ((L, (f[0], f[1])), (R, (f[3], f[2]))):
            nn = unit(e[i] + e[i + 1] - line[i] - line[i + 1])
            m.face([p, q, (*e[i + 1], z), (*e[i], z)], (*nn * .8, s * .5), layer, 0, uv=[(u0, 0), (u1, 0), (u1, .01), (u0, .01)], tag=.1, occ=[1, 1, .5, .5], wear=[1, 1, 0, 0])
        run += l
    if ends_:
        for i, d in ((0, -1), (-1, 1)):
            t = unit(line[1] - line[0]) if i == 0 else unit(line[-1] - line[-2])
            m.face([(*L[i], z), (*R[i], z), (*R[i], z + s * th), (*L[i], z + s * th)], (*(t * d), 0), layer, 0, uv=[(0, 0), (.02, 0), (.02, .01), (0, .01)], tag=.1)


def stud(m, x, y, z, s, r=.022, h=.016, layer="iron"):
    """四角錐の鋲。"""
    c = [(x - r, y, z), (x, y - r, z), (x + r, y, z), (x, y + r, z)]
    for i in range(4):
        a, b = np.array(c[i]), np.array(c[(i + 1) % 4])
        o = unit((a + b) / 2 - (x, y, z))
        m.face([a, b, (x, y, z + s * h)], o * .7 + np.array([0, 0, s * .7]), layer, 0, uv=[(.5, .5), (.51, .5), (.5, .51)], occ=[.6, .6, 1], wear=[0, 0, 1])


def torus(m, c, R, r, n, k, layer, tilt=0.0, arc_=(0, 360)):
    """輪 (扉の引き輪)。XY の面の中にある。"""
    A = np.radians(np.linspace(*arc_, n + 1)) - np.pi / 2
    B = np.arange(k + 1) * 2 * np.pi / k
    q = rot(tilt, 0, 0)
    f = lambda a, b: np.array(c) + q @ np.array([(R + r * np.cos(b)) * np.cos(a), (R + r * np.cos(b)) * np.sin(a) + R, r * np.sin(b)]) - np.array([0, R, 0])
    nf = lambda a, b: q @ np.array([np.cos(b) * np.cos(a), np.cos(b) * np.sin(a), np.sin(b)])
    for i in range(n):
        for j in range(k):
            m.face([f(A[i], B[j]), f(A[i + 1], B[j]), f(A[i + 1], B[j + 1]), f(A[i], B[j + 1])], [nf(A[i], B[j]), nf(A[i + 1], B[j]), nf(A[i + 1], B[j + 1]), nf(A[i], B[j + 1])],
                   layer, 0, uv=[(i * .05, j * .02), (i * .05 + .05, j * .02), (i * .05 + .05, j * .02 + .02), (i * .05, j * .02 + .02)])


DOOR_2 = offset_line(MOUTH_2, -.020)
DOOR_4 = offset_line(MOUTH_4, -.030)
for _d in (DOOR_2, DOOR_4):
    _d[0, 1] = _d[-1, 1] = 0.0
HINGE_2, HINGE_4 = -.93, 1.86          # 回る軸の x。door_4 は左右で ±


def door_2(_=0):
    """縦板 5 枚。+Z が閂の側。原点 = 回る軸 (組んだときの x = HINGE_2)。閂は別のメッシュ。"""
    m = Mesh(500, _wood_shade)
    e = [-.975, -.60, -.19, .21, .58, .975]
    for i in range(5):
        board(m, DOOR_2, e[i], e[i + 1], 0, .046, i * 2 + 1)
    for s in (1, -1):
        for y in (.42, 1.72):
            w = mouth_half(DOOR_2, y) - .03
            strip(m, np.array([(-w, y), (w if s < 0 else w - .05, y)]), .13, s * .044, s)
            for x in (-.78, -.40, .01, .40, .78):
                stud(m, x, y, s * .058, s)
    for x in (-.52, .52):                              # 閂を受ける金具 (両側にあり、裏には閂がない)
        for s in (1, -1):
            m.block((x, 1.09, s * .085), (.075, .26, .085), "iron", .012, jitter=.02, bottom=True, tag=.1)
    m.P = [p - np.array([HINGE_2, 0, 0]) for p in m.P]
    return m


def door_2_bar():
    """閂。原点は door_2 と同じ軸。開けるときは +X へ 0.45 m 滑らせるか、外す。"""
    m = Mesh(510, _wood_shade)
    m.block((-HINGE_2 + .02, 1.09, .135), (1.62, .115, .085), "plank", .016, jitter=.03, bottom=True, uv_scale=.12)
    return m


def door_4(sign):
    """両開きの片方。sign = -1 左、+1 右。鉄の帯は、左右が合わさると 1 つの鐘の輪郭になる。原点 = 回る軸。"""
    m = Mesh(520 + sign, _wood_shade)
    e = np.array([.004, .39, .82, 1.20, 1.60, 1.955])
    for i in range(5):
        a, b = sorted((e[i] * sign, e[i + 1] * sign))
        board(m, DOOR_4, a, b, 0, .095, i * 2 + (4 if sign > 0 else 1), seam=.010)
    b = bell(1.42, 2.25, 3.55, legs=2, dome=5, flare=.34)[5:]
    half_bell = np.array([(0.03, b[0][1])] + [tuple(p) for p in b]) + (0, .42)
    for s in (1, -1):
        strip(m, half_bell * (sign, 1), .15, s * .092, s, .020)
        strip(m, np.array([(.03 * sign, .50), (1.86 * sign, .50)]), .17, s * .092, s, .020)
        for x in (.30, .80, 1.25, 1.75):
            stud(m, x * sign, .50, s * .110, s, .034, .024)
        for p in half_bell[1:4]:
            stud(m, p[0] * sign, p[1], s * .110, s, .034, .024)
        stud(m, .40 * sign, 1.66, s * .092, s, .10, .075)
        torus(m, (.40 * sign, 1.45, s * .135), .22, .024, 9, 4, "iron", tilt=-4 * s)
    m.P = [p - np.array([HINGE_4 * sign, 0, 0]) for p in m.P]
    return m


# --- 碑文 -------------------------------------------------------------------
def read_slab(v):
    """床から 6 cm 浮く、角の丸い石板。床より暗い石で、縁は塩で白い (遠くからでも床と見分けがつく)。
    読めない彫り跡は印 (read_slab_marks) を重ねる。"""
    m = Mesh(540 + v, lambda p: (.62, .5, .10))
    rim = dict(layer="ashlar", groove_salt=1.0, dark=1.5)
    hx, hz, c = .60, .40, .11
    out = [(-hx + c, -hz), (hx - c, -hz), (hx, -hz + c), (hx, hz - c), (hx - c, hz), (-hx + c, hz), (-hx, hz - c), (-hx, -hz + c)]
    P = top()
    if v == 0:
        m.stone(P, out, .034, -.035, .020, tilt=0, vary=.3, **rim)
        m.stone(P, [(x * .93, z * .90) for x, z in out], .060, .033, .018, tilt=.0, vary=.3, **rim)
        return m
    cut = [(.10, -hz), (-.02, -.05), (.07, hz)]          # 割れた版: 右が少し沈む
    left = [out[0], cut[0], cut[1], cut[2], out[5], out[6], out[7]]
    right = [cut[0], out[1], out[2], out[3], out[4], cut[2], cut[1]]
    m.stone(P, left, .060, -.035, .030, tilt=.0, vary=.5, chip={1: .06}, **rim)
    m.stone(P, right, .046, -.035, .030, tilt=.002, vary=.5, chip={2: .07}, **rim)
    return m


def read_slab_marks(v):
    """彫り跡と、縁の波の線。kit_marks.tres の面。UV は印の画像の場所。"""
    m = Mesh(545, lambda p: (1, 1, 1))
    q = lambda k, x0, x1, z0, z1, y, crop=(0, 1): m.face([(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], (0, 1, 0), "slab", 0,
                                                          uv=[((k % 4 + a) / 4, (k // 4 + b) / 4) for a, b in ((0, crop[0]), (1, crop[0]), (1, crop[1]), (0, crop[1]))])
    if v == 0:
        q(5, -.42, .42, -.26, .24, .0625)
        q(2, -.50, 0, .24, .33, .0625, (.28, .72))
        q(2, 0, .50, .24, .33, .0625, (.28, .72))
        q(2, -.50, 0, -.34, -.25, .0625, (.28, .72))
        q(2, 0, .50, -.34, -.25, .0625, (.28, .72))
    else:
        q(6, -.52, -.04, -.27, .27, .0625)
        q(15, .12, .52, -.24, .26, .0495)
    m.C = [np.array([.66, .72, .70, .95]) for _ in m.C]           # 彫り跡に塩が詰まって白い
    return m


def crack_marks():
    """wall_crack_2 の表に重ねる、白いひびの細い枝。"""
    m = Mesh(546)
    for pl, k in ((front(.170), 3), (back(.170), 4)):
        m.face([pl.p(-.86, 0), pl.p(.86, 0), pl.p(.86, 1.9), pl.p(-.86, 1.9)], pl.n, "salt", 3,
               uv=[((k % 4 + a) / 4, (k // 4 + b) / 4) for a, b in ((0.01, .99), (.99, .99), (.99, .01), (.01, .01))])
    m.UV2 = [(0, 0)] * m.count
    m.C = [np.array([.72, .78, .76, .95]) for _ in m.C]
    return m
