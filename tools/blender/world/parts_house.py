"""家の正面 house_8 (art.md 8 章 区域 B)。+Z が通り。1 階の表は z +0.70、2 階は z +0.88〜1.12 まで前へ出る。

a = 粉屋 (石臼の看板、閉じた店の口)。b = 籠売り (2 階の窓の奥に戸棚と食器)。
c = 荷主 (1 階は石、妻が通りを向き、荷を吊る梁)。d = 子どものいた家 (2 階の窓の奥に、椅子と舟の玩具)。
a・b は軒が通りを向く (上の辺は y 6.0)。c・d は妻が通りを向く (真ん中が y 7.05 まで上がる三角)。
"""
import numpy as np

from kit import Mesh, Plane, bell, front, side, unit
from parts_stone import SKIRT
from shapes import PLANK_U, hoop, lathe, tube
from slabs import mark, ngon, plate
from town import T15, bar, basket, beam, boards, frame, ledge, ring_hook, wall

W, G, U, F = 4.0, .70, 1.0, 3.0                                          # 半分の幅、1 階と 2 階の表、階の境 (U・F は KIND で家ごとに変える)
KIND = [(1.0, 3.0, 1.0), (1.12, 3.14, .84), (.88, 2.90, .92), (1.0, 3.26, .94)]      # 2 階の表、階の境、壁の明るさ。並べても 1 軒の長屋に見えない
TOP = 6.0


def house_shade(p):
    y = p[1]
    under = .42 if F - .55 < y < F and p[2] < U - .02 else 0                # せり出しの陰
    return .72 + .28 * min(1, max(0, y) / .7) - under - (.18 if y > 5.7 and p[2] < U + .02 else 0), max(.15, 1 - y / 2.6), .22 + (.30 if .55 < y < .72 else 0)


def at(line, x, y):
    return np.asarray(line) + (x, y)


def shell(m, v, low, high, gable, stone=False):
    """壁と、階の境の梁。low・high = 1 階・2 階の口の線。"""
    r = m.rng
    seed = (v * 1.25, .5)
    if stone:
        rows = [SKIRT, .66, 1.28, 1.86, 2.40, F - .02]
        door = low[0]
        for k, (a, b) in enumerate(zip(rows, rows[1:])):
            for s in (-1, 1):
                line = door[:len(door) // 2] if s < 0 else door[len(door) // 2:][::-1]
                half = lambda y: float(np.interp(y, line[:, 1], line[:, 0])) + s * .12 if y < line[-1, 1] else 0.0
                j = s * (2.55 + (.45 if k % 2 else -.25) + r.uniform(-.1, .1))
                in0, in1 = half(max(a, 0)), half(b)
                for x0, x1, y1 in ((j, j, None), (s * W, s * W, None)):
                    q = [(in0, a), (j, a), (j, b), (in1, b)] if x0 == j else [(j, a), (s * W, a), (s * W, b), (j, b)]
                    m.stone(front(), q, G + .03 + r.uniform(-.015, .02), G - .04, .04, skip=[0] if k == 0 else [], tilt=.01, vary=.8)
        m.quad(front(), -W, door[0, 0], SKIRT, F - .02, G - .05, occ=.25)
        m.quad(front(), door[-1, 0], W, SKIRT, F - .02, G - .05, occ=.25)
        m.quad(front(), door[0, 0], door[-1, 0], door[:, 1].max(), F - .02, G - .05, occ=.25)
    else:
        wall(m, G, -W, W, .50, F - .04, low, seed=seed)
        gaps = [(h[:, 0].min() - .16, h[:, 0].max() + .16) for h in low if h[0, 1] < .1]
        x = -W
        for a, b in gaps + [(W, W)]:
            n = max(1, round((a - x) / 1.45))
            e = np.linspace(x, a, n + 1) + np.append(np.append(0, r.uniform(-.14, .14, max(0, n - 1))), 0)
            for p, q in zip(e, e[1:]):
                h = .60 + r.uniform(-.05, .06)
                if q - p > .1:
                    m.stone(front(), [(p, SKIRT), (q, SKIRT), (q, h), (p, h)], G + .085, G - .02, .045, skip=[0], tilt=.012, vary=.8)
            x = b
    for s in (-1, 1):                                                     # 両脇
        P = side(s * (W - .012), s)
        m.quad(P, -1, G, SKIRT, F, 0, "ashlar" if stone else "plaster", seed=(0, 1 + v * .5))
        m.quad(P, -1, U, F, TOP - .02, 0, "plaster", seed=(0, 4 + v * .5))
    if stone:                                                             # 2 階は横板
        wall(m, U, -W, W, F + .02, TOP - .02, high, "plank", seed=(2, 4))
    else:
        wall(m, U, -W, W, F + .02, TOP - .02, high, seed=(v * 1.5 + 1, 4))
    for s in (-1, 1):                                                     # 隣の家との境の柱
        a, b = sorted((s * 3.985, s * 3.78))
        bar(m, [(a, U - .02), (a, U + .045), (a + .02, U + .065), (b - .02, U + .065), (b, U + .045), (b, U - .02)], F + .06, TOP - .10, 1, col=v * 2 + s + 1, caps=(False, False))
    peak = TOP + W * T15 - .02
    if gable:
        for q in ([(-W, TOP - .02), (W, TOP - .02), (0, peak)],):
            m.face([(x, y, U) for x, y in q], (0, 0, 1), "plaster" if v == 3 else "plank", 3, seed=(v * 1.5 + 1, 4, 0))
            m.face([(x, y, -1) for x, y in q], (0, 0, -1), "plaster", 3, occ=.6)
    m.quad(Plane((0, 0, -1), (1, 0, 0), (0, 1, 0), (0, 0, -1), 3), -W, W, SKIRT, TOP - .02, 0, "plaster", occ=.6)      # 裏 (月の光が家を抜けないように)
    if not gable:
        m.quad(Plane((0, TOP - .02, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0), 2), -W, W, -1, U, 0, "plank", occ=.5)
    # 階の境: 長い梁と、せり出しの底
    bar(m, beam(U - .14, U + .055, F - .16, F + .07), -W, W, col=v * 3 + 1)
    m.face([(-W, F - .10, G - .02), (W, F - .10, G - .02), (W, F - .10, U), (-W, F - .10, U)], (0, -1, 0), "plank", 0, uv=[(.1, 0), (.1, 2), (.19, 2), (.19, 0)], occ=.30)


def ribs(m, xs, col=0):
    """せり出しを受ける、舟の肋材のような曲がった腕。"""
    for i, x in enumerate(xs):
        tube(m, [(x, F - .74, G + .02), (x, F - .40, G + .10), (x, F - .13, U - .02)], [(.055, .06), (.055, .075), (.055, .06)], 4, "plank", up=(1, 0, 0), smooth=False, caps=(True, False), plank=col + i * 3)


def door(m, x, half, h, n, v, y=0.0, z=G, stone=True):
    """塞がった戸。鐘の輪郭の口、縦板、鉄の帯、引き輪。"""
    line = at(bell(half, h * .66, h, legs=1, dome=5, flare=.06), x, y)
    frame(m, line, .21, z, .075, .20, "ashlar" if stone else "plank")
    boards(m, line, z - .12, n, v * 2 + 1)
    for yy in (.42, h * .68):
        bar(m, [(z - .12, y + yy + .06), (z - .075, y + yy + .05), (z - .075, y + yy - .05), (z - .12, y + yy - .06)], x - half + .08, x + half - .10, layer="iron", caps=(False, False))
    if y == 0:                                                            # 敷居。床の端と戸の間を塞ぐ
        ledge(m, x - half - .12, x + half + .12, .055, z - .24, z + .14, .12)
    hoop(m, (x + half * .45, y + h * .46, z - .075), (.055, .065), .012, 6, 3, "iron", axis=(0, 0, 1))
    return line


def slatted(m, line, z, n, col, cross):
    """板で塞いだ窓。cross = 打ち付けた板 (中心の x・y、長さ、傾き 度)。"""
    boards(m, line, z - .10, n, col)
    for i, (x, y, l, a) in enumerate(cross):
        t = np.radians(a)
        u, w = np.array([np.cos(t), np.sin(t)]) * l / 2, np.array([-np.sin(t), np.cos(t)]) * .075
        c, k = np.array([line[:, 0].mean() + x, line[0, 1] + y]), PLANK_U[(col + i * 5 + 4) % 14]
        q, zz = [c - u - w, c + u - w, c + u + w, c - u + w], z + .062 + .03 * i
        m.face([(*p, zz) for p in q], (0, 0, 1), "plank", 0, uv=[(k - .018, 0), (k - .018, l / 4), (k + .018, l / 4), (k + .018, 0)], tag=.2, wear=.5)
        for p0, p1, nn in ((q[0], q[1], -w), (q[2], q[3], w), (q[1], q[2], u), (q[3], q[0], -u)):
            m.face([(*p0, zz), (*p1, zz), (*p1, z - .04), (*p0, z - .04)], (*unit(nn), 0), "plank", 0, uv=[(k, 0), (k, .1), (k + .01, .1), (k + .01, 0)], occ=[.8, .8, .35, .35])


def window(m, x, y, half, h, z, n, col, cross=(), stone=True, sill=True):
    line = at(bell(half, h * .55, h, legs=1, dome=5, flare=.05), x, y)
    frame(m, line, .15, z, .05, .16, "ashlar" if stone else "plank")
    if sill:
        ledge(m, x - half - .16, x + half + .16, y, z - .10, z + .15, layer="ashlar" if stone else "plank")
    if n:
        slatted(m, line, z, n, col, cross)
    return line


def room(m, line, z, deep=.95):
    """窓の奥の、暗い部屋。中の物は z から deep まで。うっすら見える明るさにする。"""
    a, b, lo, hi = line[:, 0].min() - .22, line[:, 0].max() + .22, line[0, 1] - .02, line[:, 1].max() + .06
    k = z - deep
    f = lambda q, n, o, lay="plaster": m.face(q, n, lay, int(np.argmax(np.abs(n))) + 1, seed=(a, lo, 0), occ=o, salt=.1, wet=.2)
    f([(a, lo, k), (b, lo, k), (b, hi, k), (a, hi, k)], (0, 0, 1), [.34, .34, .22, .22])
    f([(a, lo, z - .15), (b, lo, z - .15), (b, lo, k), (a, lo, k)], (0, 1, 0), [.55, .55, .3, .3], "plank")
    f([(a, hi, z - .15), (b, hi, z - .15), (b, hi, k), (a, hi, k)], (0, -1, 0), .12)
    for x, s in ((a, 1), (b, -1)):
        f([(x, lo, z - .15), (x, lo, k), (x, hi, k), (x, hi, z - .15)], (s, 0, 0), [.4, .28, .16, .2])
    return a, b, lo, hi, k


def shutter(m, x, y, w, h, z, s, open_, col):
    """開いたままの鎧戸。x = 軸、s = 開く向き。"""
    c, d = np.cos(np.radians(open_)), np.sin(np.radians(open_))
    e = lambda t: (x + s * t * c, z + t * d)
    for i in range(2):
        (xa, za), (xb, zb), u = e(w * i / 2 + .006), e(w * (i + 1) / 2 - .006), PLANK_U[(col + i * 4) % 14]
        q = [(xa, y, za), (xb, y, zb), (xb, y + h, zb), (xa, y + h, za)]
        for n in ((-s * d, 0, c), (s * d, 0, -c)):
            m.face(q, n, "plank", 0, uv=[(u - .02, .3), (u + .02, .3), (u + .02, .3 - h / 4), (u - .02, .3 - h / 4)], tag=i * .2)
    (xa, za), (xb, zb) = e(0), e(w)
    for yy in (y + h * .2, y + h * .78):
        m.face([(xa, yy - .04, za + .012), (xb, yy - .04, zb + .012), (xb, yy + .04, zb + .012), (xa, yy + .04, za + .012)], (-s * d, 0, c), "iron", 0, uv=[(0, 0), (.1, 0), (.1, .02), (0, .02)])


def plates(m, x0, x1, y, z, n, r):
    """戸棚に立て掛けた皿。"""
    for i in range(n):
        x, q = x0 + (x1 - x0) * (i + .5) / n + m.rng.uniform(-.02, .02), r * m.rng.uniform(.85, 1.1)
        P = ngon(x, y + q, q, 7, .3 * i)
        m.face([(px, py, z + .02 - (py - y) * .22) for px, py in P], (0, .2, 1), "plaster", 0, uv=(P - P.mean(0)) * .25 + (.3 + i * .1, .2), occ=.85, salt=.5, wet=0)


def pot(m, x, y, z, r, h, layer="plaster", sides=6):
    i0 = m.count
    lathe(m, [(r * .7, 0, .5), (r, h * .45, .75), (r * .62, h * .85, .6), (r * .72, h, .7)], sides, layer, turns=.25, tag=.1)
    m.move((x, y, z), (0, 0, 0), i0)


def cupboard(m, a, b, y, z, rows, h):
    """背の低い戸棚。棚板と側板。"""
    for x in (a, b):
        bar(m, [(x - .02, z), (x - .02, z + .24), (x + .02, z + .24), (x + .02, z)], y, y + h, 1, col=5, caps=(False, True), occ=.5)
    for i in range(rows + 1):
        yy = y + h * i / rows
        bar(m, [(z, yy), (z + .25, yy), (z + .25, yy - .035), (z, yy - .035)], a, b, col=7 + i, caps=(False, False), occ=.55)


def millstone(m, x, y, z):
    """石臼の看板。梁から鎖で下がる。"""
    i0 = m.count
    plate(m, ngon(0, 0, .36, 9), .11, .02, hole=ngon(0, 0, .075, 5), layer="ashlar", low=lambda y: 1.0)
    for k in range(4):                                                    # 目立ての溝
        a = k * np.pi / 2 + .4
        d, n = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)]) * .014
        for s in (1, -1):
            m.face([(*(d * .11 + n), s * .0575), (*(d * .11 - n), s * .0575), (*(d * .32 - n), s * .0575), (*(d * .32 + n), s * .0575)], (0, 0, s), "rock", 3, occ=.25)
    for i in range(i0, m.count):
        m.UV2[i] = (m.UV2[i][0], 0)
        m.UV[i] = np.array([m.P[i][0] / 4 + .4, -m.P[i][1] / 4 + m.P[i][2] / 4])
    m.move((x, y, z), (0, 90, 0), i0)
    tube(m, [(x, y + .30, z), (x, F - .02, z)], .016, 3, "iron", caps=(False, False))


def house_8(v):
    global U, F
    U, F, tone = KIND[v]
    m = Mesh(1600 + v, lambda p: (house_shade(p)[0] * tone, *house_shade(p)[1:]))
    [mill, weaver, shipper, child][v](m)
    return m


def mill(m):
    """a 粉屋。"""
    d = at(bell(.62, 1.44, 2.18, legs=1, dome=5, flare=.06), -2.55, 0)
    shop = at(bell(1.45, .86, 1.28, legs=1, dome=5, flare=.05), 1.35, .98)
    ups = [at(bell(.42, .66, 1.2, legs=1, dome=5, flare=.05), x, 3.92) for x in (-2.6, -.2, 2.5)]
    shell(m, 0, [d, shop], ups, False)
    door(m, -2.55, .62, 2.18, 4, 0)
    frame(m, shop, .20, G, .06, .20)
    slatted(m, shop, G, 8, 2, [(-.35, .30, 2.5, 3), (.45, .72, 1.9, -9)])
    bar(m, [(G, .98), (G + .52, .95), (G + .54, .90), (G + .50, .87), (G, .89)], -.25, 2.95, col=9)                      # 粉を量る台
    for x in (.35, 2.35):
        tube(m, [(x, .52, G + .06), (x, .88, G + .42)], .045, 4, "plank", up=(1, 0, 0), smooth=False, caps=(False, False), plank=6)
    for i, (x, c) in enumerate(((-2.6, [(0, .55, 1.1, 8)]), (-.2, []), (2.5, [(0, .42, 1.1, -12), (.02, .80, 1.0, 5)]))):
        window(m, x, 3.92, .42, 1.2, U, 3, i * 4 + 1, c)
    ribs(m, (-3.75, -1.45, 1.25, 3.75), 2)
    ring_hook(m, (-3.55, 5.45, U))
    millstone(m, -.95, 2.28, U - .16)
    bar(m, beam(U - .02, U + .07, 5.80, 5.99), -W, W, col=4)


def weaver(m):
    """b 籠売り。2 階に戸棚と食器。"""
    d = at(bell(.62, 1.44, 2.18, legs=1, dome=5, flare=.06), 2.55, 0)
    lows = [at(bell(.52, .63, 1.15, legs=1, dome=5, flare=.05), x, 1.02) for x in (-2.75, -.55)]
    wide = at(bell(1.0, .86, 1.42, legs=1, dome=5, flare=.05), -1.5, 3.72)
    small = at(bell(.42, .66, 1.2, legs=1, dome=5, flare=.05), 2.35, 3.92)
    shell(m, 1, [*lows, d], [wide, small], False)
    door(m, 2.55, .62, 2.18, 4, 1)
    window(m, -2.75, 1.02, .52, 1.15, G, 3, 5, [(0, .45, 1.35, -7)])
    window(m, -.55, 1.02, .52, 1.15, G, 4, 8, [(0, .70, 1.3, 10)])
    window(m, 2.35, 3.92, .42, 1.2, U, 3, 3, [(0, .5, 1.1, -6)])
    window(m, -1.5, 3.72, 1.0, 1.42, U, 0, 0)
    a, b, lo, hi, k = room(m, wide, U)
    cupboard(m, a + .25, b - .55, lo, k + .02, 3, 1.18)
    plates(m, a + .32, b - .65, lo + .40, k + .07, 5, .13)
    plates(m, a + .32, a + 1.05, lo + .80, k + .07, 3, .12)
    pot(m, b - .85, lo + .79, k + .14, .10, .22)
    pot(m, -.86, 3.74, U - .30, .13, .27)                                 # 窓辺の壺
    for x, s in ((-2.50, -1), (-.50, 1)):
        shutter(m, x, 3.76, .62, 1.10, U + .03, s, 24 if s < 0 else 62, 3 + s)
    ribs(m, (-3.75, -1.65, 1.15, 3.75), 5)
    for i, (x, r) in enumerate(((.25, .20), (.72, .25), (1.22, .18))):         # 軒下の籠
        basket(m, (x, 5.06 - .04 * i, U + .26), r, r * 1.05, (0, 0, 100 + 30 * i), 6, i * .1)
    tube(m, [(-.05, 5.42, U + .02), (.7, 5.30, U + .24), (1.55, 5.44, U + .02)], .014, 3, "rope", caps=(False, False), along=1)
    ring_hook(m, (3.55, 5.45, U))
    bar(m, beam(U - .02, U + .07, 5.80, 5.99), -W, W, col=8)


def verge(m, col):
    """妻の縁の板と、頂の輪。"""
    y = lambda x: TOP + (W - abs(x)) * T15 - .13
    for s in (-1, 1):
        tube(m, [(s * W, y(W), U + .05), (0, y(0), U + .05)], (.045, .12), 4, "plank", up=(0, 1, 0), smooth=False, caps=(True, False), plank=col + s)


def shipper(m):
    """c 荷主。1 階は石。荷を吊る梁と、2 階の荷の口。"""
    d = at(bell(1.12, 1.62, 2.45, legs=1, dome=5, flare=.08), 0, 0)
    load = at(bell(.80, 1.35, 2.15, legs=1, dome=5, flare=.05), 0, F + .10)
    ups = [at(bell(.40, .60, 1.1, legs=1, dome=5, flare=.05), x, 4.0) for x in (-2.7, 2.7)]
    shell(m, 2, [d], [ups[0], load, ups[1]], True, stone=True)
    door(m, 0, 1.12, 2.45, 6, 2)
    bar(m, beam(G - .06, G + .06, 1.12, 1.30, .02), -1.16, 1.16, col=11)      # 閂
    door(m, 0, .80, 2.15, 4, 3, F + .10, U, False)
    window(m, -2.7, 4.0, .40, 1.1, U, 3, 2, [(0, .5, 1.05, 12)], False)
    window(m, 2.7, 4.0, .40, 1.1, U, 3, 9, [(0, .4, 1.05, -4)], False)
    for x in (-1.55, 1.55):                                                 # 柱
        bar(m, [(x - .10, U), (x - .09, U + .05), (x + .09, U + .05), (x + .10, U)], F + .07, TOP + (W - 1.55) * T15 - .1, 1, col=3, caps=(False, False))
    bar(m, beam(U - .02, U + .06, 5.72, 5.92), -W, W, col=6)
    tube(m, [(0, 6.30, U - .1), (0, 6.36, U + 1.15)], (.085, .105), 4, "plank", up=(0, 1, 0), smooth=False, caps=(False, True), plank=8)
    tube(m, [(0, 5.66, U + .04), (0, 6.26, U + .72)], .05, 4, "plank", up=(1, 0, 0), smooth=False, caps=(False, False), plank=4)
    i0 = m.count
    lathe(m, [(0, -.045, 1, 1), (.15, -.045, .8, 1), (.12, 0, .4), (.15, .045, .8, 1), (0, .045, 1)], 8, "iron", turns=.25, smooth=False)      # 滑車
    m.move((0, 6.06, U + .98), (0, 0, 90), i0)
    tube(m, [(0, 6.05, U + 1.11), (.02, 4.45, U + 1.11)], .020, 3, "rope", caps=(False, False), along=1)
    tube(m, [(.02, 4.47, U + 1.11), (.02, 4.30, U + 1.11), (.07, 4.20, U + 1.11), (.14, 4.24, U + 1.11), (.15, 4.33, U + 1.11)], .018, 4, "iron", up=(0, 0, 1))
    ring_hook(m, (-1.55, 2.62, G + .03), .40)
    ribs(m, (-3.75, -2.55, 2.55, 3.75), 7)
    verge(m, 5)


def child(m):
    """d 子どものいた家。2 階の右の窓に、小さな椅子と舟の玩具。"""
    d = at(bell(.62, 1.44, 2.18, legs=1, dome=5, flare=.06), -.9, 0)
    lows = [at(bell(.46, .60, 1.1, legs=1, dome=5, flare=.05), -3.0, 1.04), at(bell(.92, .72, 1.2, legs=1, dome=5, flare=.05), 1.75, 1.0)]
    ups = [at(bell(.46, .66, 1.2, legs=1, dome=5, flare=.05), -2.1, 3.90), at(bell(.85, .84, 1.42, legs=1, dome=5, flare=.05), 1.55, 3.62)]
    shell(m, 3, [lows[0], d, lows[1]], ups, True)
    door(m, -.9, .62, 2.18, 4, 4)
    window(m, -3.0, 1.04, .46, 1.1, G, 3, 1, [(0, .55, 1.2, 6)])
    window(m, 1.75, 1.0, .92, 1.2, G, 6, 6, [(-.1, .34, 2.1, -4), (.1, .78, 1.9, 7)])
    window(m, -2.1, 3.90, .46, 1.2, U, 3, 7, [(0, .5, 1.2, -10)], False)
    window(m, 1.55, 3.62, .85, 1.42, U, 0, 0, stone=False)
    a, b, lo, hi, k = room(m, ups[1], U)
    toys(m, a, b, lo, hi, k)
    shutter(m, .70, 3.66, .60, 1.10, U + .03, -1, 38, 9)
    for s, x0, x1 in ((-1, -3.8, -3.0), (1, 3.8, 2.75)):                    # 壁の、曲がった筋交い
        tube(m, [(x0, 3.12, U + .01), ((x0 * .72 + x1 * .28), 4.2, U + .01), (x1, 5.72, U + .01)], (.075, .045), 4, "plank", up=(0, 0, 1), smooth=False, caps=(False, False), plank=4 + s)
    bar(m, beam(U - .02, U + .06, 5.72, 5.92), -W, W, col=2)
    ribs(m, (-3.75, -1.75, .1, 3.75), 9)
    ring_hook(m, (0, 6.72, U + .03), .36, .13)
    verge(m, 8)


def toys(m, a, b, lo, hi, k):
    """小さな椅子、舟の玩具、壁に掛かった小さな上着。"""
    x, z = a + .62, k + .34
    bar(m, [(z - .14, lo + .30), (z + .15, lo + .30), (z + .15, lo + .265), (z - .14, lo + .265)], x - .15, x + .15, col=3, occ=.62)
    for dx in (-.13, .13):
        for dz, h in ((-.12, .66), (.12, .27)):
            tube(m, [(x + dx, lo, z + dz), (x + dx, lo + h, z + dz)], .018, 4, "plank", up=(0, 0, 1), smooth=False, caps=(False, True), plank=2, occ=.62)
    for y in (.46, .60):
        bar(m, [(z - .135, lo + y + .035), (z - .105, lo + y + .035), (z - .105, lo + y - .035), (z - .135, lo + y - .035)], x - .13, x + .13, col=5, caps=(False, False), occ=.62)
    c = np.array([b - .72, lo + .10, k + .74])                                # 窓辺の舟
    q = lambda t, s, y: c + (t, y, s)
    for s in (-1, 1):
        m.face([q(-.20, 0, 0), q(.14, 0, 0), q(.02, s * .085, .10), q(-.24, s * .045, .12)], (0, -.4, s), "plank", 0, uv=[(.1, 0), (.1, .1), (.12, .06), (.12, 0)], occ=.85)
        m.face([q(.14, 0, 0), q(.30, 0, .15), q(.02, s * .085, .10)], (.3, -.4, s), "plank", 0, uv=[(.1, .1), (.12, .14), (.12, .06)], occ=.85)
    m.face([q(.30, 0, .15), q(.02, .085, .10), q(-.24, .045, .12), q(-.24, -.045, .12), q(.02, -.085, .10)], (0, 1, 0), "plank", 0, uv=[(.25, .1), (.26, .05), (.26, 0), (.24, 0), (.24, .05)], occ=.6)
    tube(m, [q(0, 0, .06), q(0, 0, .50)], .011, 3, "plank", caps=(False, True), plank=5)
    for s in (-1, 1):
        m.face([q(.015, .0, .16), q(.22, .02, .19), q(.015, 0, .47)], (0, 0, s), "cloth", 0, uv=[(0, 0), (.05, 0), (0, .08)], occ=.95, salt=.8)
    x, y, z = b - .48, lo + 1.02, k + .03                                    # 小さな上着
    P = [(-.09, 0), (.09, 0), (.25, -.13), (.20, -.21), (.10, -.15), (.13, -.46), (-.13, -.46), (-.10, -.15), (-.20, -.21), (-.25, -.13)]
    for t in ((0, 1, 4, 7), (1, 2, 3, 4), (0, 7, 8, 9), (7, 4, 5, 6)):
        m.face([(x + P[i][0], y + P[i][1], z + .02 * (i % 3)) for i in t], (0, 0, 1), "dye", 0, uv=[(P[i][0] / 4 + .3, -P[i][1] / 4) for i in t], occ=.7, salt=.2)
    tube(m, [(x - .30, y + .02, z), (x + .30, y + .02, z)], .012, 3, "plank", plank=2, occ=.6)


def house_8_marks(v):
    """塩の垂れと海藻。1 階の窓の下と、石の裾。"""
    global U, F
    U, F, _ = KIND[v]
    m = Mesh(1620 + v)
    white, weed = (.50, .55, .54, .60), (.045, .060, .050, .95)
    put = lambda k, x, y, w, h, z, c: mark(m, k, lambda a, b, d: np.array([a, b, d]), (x - w / 2, x + w / 2, y - h, y, z), color=c)
    base = [(-3.6, .58, .7, .45), (.4, .60, .9, .5), (3.2, .56, .8, .42)]
    for i, (x, y, w, h) in enumerate(base):
        put(11 + (i + v) % 2, x + .3 * v, y, w, h, G + (.10 if v != 2 else .07), weed)
    sills = [[(.7, .86), (2.1, .86)], [(-2.6, .92), (-.4, .92)], [], [(-3.1, .94), (1.4, .90), (2.2, .90)]][v]      # 海が届いた 1 階の窓だけ
    for i, (x, y) in enumerate(sills):
        put(13 + (i + v) % 2, x, y, .62, .26, G + .094, white)
    if v == 3:                                                          # 妻の、板で塞いだ小窓
        put(8, 0, 6.52, .62, .52, U + .006, (.085, .080, .070, 1))
    return m
