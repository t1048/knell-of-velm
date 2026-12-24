"""桟橋 pier_4 と水道橋 aqueduct_8 (art.md 8 章 区域 A)。どちらも上を歩くので、歩く面はそろえる。"""
import numpy as np

from kit import RIM, Mesh, Plane, bell, back, front, offset_line, top, unit
from parts_stone import INSET, SKIRT, mouth_half, reveal, ring
from shapes import PLANK_U, lathe, put_faces, hull_box, tube


# --- 桟橋 ----------------------------------------------------------------------
def pier_shade(p):
    return 1.0 if p[1] > -.09 else .55, .75, .22 + (.25 if abs(p[0]) > 1.8 else 0)


# 板の幅 (−Z から)。負 = 抜けた板。合計 4.00 m。(割れた板の番号, 割れ目の x, 沈み)
PIER = [([.46, .40, .52, -.19, .47, .38, .55, .43, .60], (5, .35, .060)),
        ([.52, .44, .36, .58, .42, .50, -.18, .54, .46], (2, -.60, .055)),
        ([.42, .55, .48, .37, .50, .46, .40, .45, .37], (4, .95, .035))]
STUB = {0: (-2, -1.52), 1: (1.60, 2)}                                  # 抜けた所に残る切れ端


def pier_4(v):
    """x の向きに板 9 枚。上の面が y = 0。前後 (Z) にも左右 (X) にも、そのままつながる。"""
    m = Mesh(1200 + v, pier_shade)
    r = m.rng
    widths, (broken, crack, sag) = PIER[v]
    z = -2.0

    def plank(x0, x1, z0, z1, c, k, tip0=0.0, tip1=0.0, jag=0, drop=0.0):
        """板 1 枚。tip = 両端の高さ。jag = 折れた端 (-1 左、+1 右)。"""
        L = x1 - x0
        u = unit((L, tip1 - tip0, 0))
        P = Plane((x0, tip0 + drop, 0), u, (0, 0, 1), (-u[1], u[0], 0), 0)
        a, b, zm = 0, L, (z0 + z1) / 2
        poly = [(a, z0), (b, z0), (b, z1), (a, z1)]
        q = min(1, L / 1.2)
        if jag > 0:
            poly = [(a, z0), (b - .10 * q, z0), (b + .05 * q, zm - .04 * q), (b - .02 * q, zm + .05 * q), (b - .04 * q, z1), (a, z1)]
        if jag < 0:
            poly = [(a + .10 * q, z0), (b, z0), (b, z1), (a + .05 * q, z1), (a - .04 * q, zm + .05 * q), (a + .03 * q, zm - .04 * q)]
        uv = lambda p: (PLANK_U[c % 14] + (p[2] - zm) / (z1 - z0) * .046, p[0] / 4 + k)
        m.stone(P, poly, 0, -.052, .013, layer="plank", uv=uv, tag=((c * 11) % 24 - 12) / 30, tilt=.002, dark=.55, vary=.6)
        m.face([P.p(a, z0, -.052), P.p(b, z0, -.052), P.p(b, z1, -.052), P.p(a, z1, -.052)], (0, -1, 0), "plank", 0, uv=[uv((x, 0, zz)) for x, zz in ((x0, z0), (x1, z0), (x1, z1), (x0, z1))], occ=.5)
    for i, w in enumerate(widths):
        z0, z1 = z, z + abs(w)
        z = z1
        g = .006
        lo = 0 if i == 0 else g                                          # 境の辺はぴったり
        hi = 0 if i == len(widths) - 1 else g
        xa, xb = -2 + r.uniform(0, .055), 2 - r.uniform(0, .055)
        c, k = i * 5 + v * 3, i * .29 + v * .4
        if w < 0:
            a, b = STUB[v]
            plank(max(a, -1.96), min(b, 1.96), z0 + .02, z1 - .02, c, k, jag=1 if a < 0 else -1, drop=-.012)
        elif i == broken:
            plank(xa, crack - .03, z0 + lo, z1 - hi, c, k, 0, -sag, jag=1)
            plank(crack + .04, xb, z0 + lo, z1 - hi, c, k, -sag * .8, 0, jag=-1)
        else:
            h = r.uniform(-.007, .003)
            plank(xa, xb, z0 + lo, z1 - hi, c, k, h, h)
    for x in (-1.55, 0, 1.55):                                         # 下の桁
        tube(m, [(x, -.155, -2), (x, -.155, 2)], (.075, .10), 4, "plank", up=(0, 1, 0), plank=int(x * 3) % 14, smooth=False, caps=(False, False), occ=.6)
    return m


# --- 水道橋 ----------------------------------------------------------------------
MOUTH_A = bell(3.16, 5.3, 8.0, legs=2, dome=9, flare=.20)
YS = [0, 1.45, 2.75, 3.95, 5.05, 6.15, 7.30, 8.40]
DZ = [2.34, 2.25, 2.17, 2.10, 2.04, 2.00, 2.00]                          # 脚は下ほど厚い (Z の向き)
DECK = 9.0
SPLIT = [False, True, False, True, False, True, False]                    # 隣の径間へまたがる段


def aq_shade(p):
    y = p[1]
    drip = .55 * max(0, 1 - abs(y - 8.1) / .9) + (.35 if abs(p[0]) > 3.0 else 0) * min(1, max(0, y - 4) / 4)
    return .72 + .28 * min(1, max(0, y - 2.6) / 1.2), max(.2, 1 - y / 6), min(.95, .26 + drip)


def outline_half(o, y):
    """口の輪郭 o の、高さ y の半分の幅。頂より上は 0。"""
    left = o[o[:, 0] <= 1e-6]
    top_ = o[:, 1].max()
    if y >= top_:
        return 0.0
    if y > left[-1, 1]:
        return float(-left[-1, 0] * (top_ - y) / max(top_ - left[-1, 1], 1e-6))
    return float(np.interp(y, left[:, 1], -left[:, 0]))


def backing(m, plane, x1, line, y0, y1, d, steps=6, lap=.08):
    """目地の底の面。口の丸みに沿わせて、口の中へはみ出さない。"""
    o = offset_line(line, lap)
    ys = np.linspace(y0, y1, steps + 1)
    for a, b in zip(ys, ys[1:]):
        for s in (-1, 1):
            m.face([plane.p(s * outline_half(o, max(a, 0)), a, d), plane.p(s * x1, a, d), plane.p(s * x1, b, d), plane.p(s * outline_half(o, max(b, 0)), b, d)], plane.n, "ashlar", plane.mode, occ=.25)


def flank(m, plane, x1, line, ya, yb, d, pit, split, lap=.14, cx=0.0, bottom=False, sides=(-1, 1), bevel=.04):
    """口の両脇の石 1 段。口の丸みに沿って切る。cx = 口の中心の x。x1 = 端の x (左右で違うなら 2 つ)。"""
    o = offset_line(line, lap)
    peak = o[:, 1].max()
    half = lambda y: outline_half(o, y)
    ends_ = x1 if isinstance(x1, tuple) else (-x1, x1)
    for s in sides:
        x = ends_[0 if s < 0 else 1]
        n = 3 if half(yb) < half(ya) - .25 else 2
        if yb > peak:                                                  # 口の頂を含む段: 左右の石が頂で合わさる
            inner = [(cx + s * half(y), y) for y in np.linspace(ya, peak - .03, 4)] + [(cx, peak), (cx, yb)]
            roll = s * (np.cross(plane.u, plane.v) @ plane.n) < 0          # 扇形に割る起点を、端の上の角にする (凹みで裏返らない)
            poly = [(x, yb), (x, ya), *inner] if roll else [(x, ya), *inner, (x, yb)]
            m.stone(plane, poly, d, pit, bevel, open_=[0 if roll else len(poly) - 1] if split else [], rim=d, seed=(x, (ya + yb) / 2) if split else None, tilt=0, vary=0, skip=[k + roll for k in (1, 2, 3, 4)])
            continue
        inner = [(cx + s * half(y), y) for y in np.linspace(max(ya, 0) if not bottom else ya, yb, n)]
        poly = [(x, ya), *inner, (x, yb)]
        last = len(poly) - 1
        m.stone(plane, poly, d, pit, bevel, open_=[last] if split else [], rim=d, skip=[0] if bottom else [], seed=(x, (ya + yb) / 2) if split else None, tilt=0 if split else .010, vary=0 if split else .5)


def icicle(m, at, l, w, tag=0.0):
    i0 = m.count
    lathe(m, [(w, .03, .9, 1), (w * .62, -l * .40, 1), (0, -l, 1)], 5, "salt", turns=.25, smooth=False, tag=tag, phase=m.rng.uniform(0, 6))
    m.move(at, (m.rng.uniform(-3, 3), 0, m.rng.uniform(-3, 3)), i0)


def coping(m, x0, x1, z, s, cut=()):
    """胸壁の笠石。s = 外の向き。"""
    y = DECK + .94
    prof = [(-.19, y), (-.19, y + .11), (-.13, y + .16), (.13, y + .11), (.21, y + .05), (.21, y)]
    for (z0, y0), (z1, y1) in zip(prof, prof[1:]):
        n = np.array([0, z1 - z0, -(y1 - y0) * s])
        n = n if y0 != y1 or z1 > z0 else -n
        n = np.array([0, abs(z1 - z0), s * (1 if (z0 + z1) > 0 else -1) * abs(y1 - y0)])
        m.face([(x0, y0, z + s * z0), (x1, y0, z + s * z0), (x1, y1, z + s * z1), (x0, y1, z + s * z1)], n, "ashlar", 3 if abs(n[2]) > n[1] else 2, seed=((x0 + x1) / 2, y, z), salt=.5, wear=.3)
    for x, sg in ((x0, -1), (x1, 1)):
        if x in cut:
            m.face([(x, yy, z + s * zz) for zz, yy in prof], (sg, 0, 0), "ashlar", 1, seed=(x, y, z), salt=.9)


def aqueduct_8(v):
    """1 径間。原点 = 地面、床の上の面 = y 9.0。a = 両側に胸壁、b = +Z の胸壁が x −3〜3 で落ちた版 (下へ飛び降りる所)。"""
    m = Mesh(1220 + v, aq_shade)
    line, r = MOUTH_A, m.rng
    for pl in (front(), back()):
        for k in range(len(YS) - 1):
            flank(m, pl, 4, line, YS[k] if k else SKIRT, YS[k + 1], DZ[k], DZ[k] - .07, SPLIT[k], bottom=k == 0)
        ring(m, pl, line, [.40, .32], 2.09, 2.00, inner=True, offsets=[0, .02, -.008], bevel=.035, chips=(3, 9))
        backing(m, pl, 4, line, SKIRT, 5.3, 1.96, 2)                       # 目地の底
        backing(m, pl, 4, line, 5.3, 8.40, 1.92, 6)
        for y0, y1, d0, d1, o, ny in ((8.40, 8.47, 1.96, 2.15, .6, -1), (8.47, 8.60, 2.15, 2.17, 1, 0), (8.60, 8.68, 2.17, 2.02, 1, 1)):       # 水路の縁の帯
            m.face([pl.p(-4, y0, d0), pl.p(4, y0, d0), pl.p(4, y1, d1), pl.p(-4, y1, d1)], pl.n + np.array([0, ny * 1.4, 0]), "ashlar", 2 if ny else 3, seed=(0, 8.5, 0), occ=o, salt=.6 if ny > 0 else None)
    reveal(m, line, 2.05)
    # 床: 真ん中に、水の流れた浅い溝の跡 (深さ 2 cm)
    P = top(DECK)
    for z0, z1, js, d, kw in ((-1.72, -.30, (-1.6, 1.2), 0, {}), (-.30, .30, (-.4, 2.1), -.020, dict(wet=1.0, salt=.75)), (.30, 1.72, (-2.2, .9), 0, {})):
        xs = [-4, *js, 4]
        for i, (a, b) in enumerate(zip(xs, xs[1:])):
            op = ([3] if i == 0 else []) + ([1] if i == len(xs) - 2 else [])
            m.stone(P, [(a, z0), (b, z0), (b, z1), (a, z1)], d + (0 if op else r.uniform(-.006, .002)), -.045, .025, layer="slab", open_=op, rim=d, seed=(a if 3 in op else b, (z0 + z1) / 2) if op else None, tilt=0 if op else .003, vary=0 if op else .5, dark=.5, **kw)
    # 胸壁
    for s, pl, inn in ((1, front(), Plane((0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, -1), 3)), (-1, back(), Plane((0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1), 3))):
        gap = v == 1 and s > 0
        spans = [(-4, -3.02), (3.02, 4)] if gap else [(-4, -1.9), (-1.9, .9), (.9, 4)]
        for i, (a, b) in enumerate(spans):
            op = ([3] if a == -4 else []) + ([1] if b == 4 else [])
            k = s * (.22 if gap else 0)
            for q, d, y0 in ((pl, 2.0, 8.66), (inn, -1.70, DECK - .03)):
                poly = [(a, y0), (b, y0), (b, DECK + .95), (a, DECK + .95)]
                if gap:                                                  # 斜めに折れた端
                    poly[2 if a == -4 else 3] = ((b - .16) if a == -4 else (a + .16), DECK + .95)
                m.stone(q, poly, d, d - .06, .03, open_=op, rim=d, skip=[0, 2], seed=(a if a == -4 else b, 9.25) if op else None, tilt=0 if op else .008, vary=0 if op else .5)
            m.quad(pl, a, b, 8.6, DECK + .94, 1.93, occ=.3)
            if gap:
                x, sg = (b, 1) if a == -4 else (a, -1)
                m.face([(x - .02 * sg, 8.7, 1.72), (x - .02 * sg, 8.7, 1.98), (x - .16 * sg, DECK + .95, 1.98), (x - .16 * sg, DECK + .95, 1.72)], (sg, .2, 0), "rock", 1, salt=.95)
        if gap:
            coping(m, -4, -3.22, 1.85, s, (-3.22,))
            coping(m, 3.22, 4, 1.85, s, (3.22,))
            for a, b in ((-3.0, -.9), (-.9, 1.3), (1.3, 3.0)):              # 落ちる縁: 塩で白い、床と同じ高さの石
                m.stone(P, [(a, 1.72), (b, 1.72), (b, 2.02), (a, 2.02)], .0, -.05, .03, layer="slab", tilt=.0, salt=1.0, groove_salt=1.0)
            m.quad(front(), -3.05, 3.05, 8.66, DECK - .045, 2.0, salt=.95)
        else:
            coping(m, -4, .4, s * 1.85, s)
            coping(m, .4, 4, s * 1.85, s)
        for x, l, w in ((-3.62, .95, .085), (-3.28, .50, .06), (3.72, .75, .075), (3.40, 1.15, .09)):      # 継ぎ目の塩のつらら
            icicle(m, (x + r.uniform(-.08, .08), 8.43, s * 2.07), l * r.uniform(.8, 1.15), w, x / 20)
    return m
