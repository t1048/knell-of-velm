"""小屋 hut_8 (art.md 8 章 区域 A)。石積みの低い壁に、伏せた舟をかぶせる。中へ入れる。+Z が戸口。

a = エダの小屋 (網の浮き玉・立て掛けた櫂)。b = トルクの空き小屋 (太い煙出し・繕った船底)。戸 hut_8_door は共通。
"""
import numpy as np

from kit import Mesh, Plane, bell, front, offset_line, rot, unit
from parts_build import board, strip, stud
from parts_coast import flank
from parts_stone import SKIRT, reveal, ring
from shapes import PLANK_U, box_faces, clip, hoop, hull_box, lathe, put_faces, tube
from slabs import Hull

W, D, H, T = 3.60, 2.70, 2.12, .46                                       # 壁の半分の幅・奥行、高さ、厚み
ROWS = [0, .52, 1.08, 1.60, H]
DOOR_X = .80                                                             # 戸口の中心
MOUTH_H = bell(.70, 1.36, 2.02, legs=2, dome=5, flare=.05)
DOOR_H = offset_line(MOUTH_H, -.022)
DOOR_H[0, 1] = DOOR_H[-1, 1] = 0.0
HINGE = -.62                                                             # 戸の軸 (戸口の中心から)
DOOR_Z = D - T / 2

ROOF = Hull(half=lambda t: .05 + 3.02 * max(0.0, 1 - abs(2 * t - 1) ** 3.4) ** .60,
            keel=lambda t: 1.05 * max(0.0, (t - .78) / .22) ** 2 + .70 * max(0.0, (.16 - t) / .16) ** 2,
            sheer=lambda t: 1.92 + .62 * max(0.0, (t - .86) / .14) ** 1.6 + .34 * max(0.0, (.14 - t) / .14) ** 1.6,
            z=lambda t, u: -4.60 + 9.20 * t + (.35 * u * t ** 8 - .15 * u * (1 - t) ** 8), full=.74, rise=1.55)
R_TS = [0, .06, .17, .32, .48, .64, .79, .90, .97, 1.0]
R_US = [0, .24, .44, .62, .82, 1.0]
TURN = rot(0, 90, 0) @ rot(0, 0, 180)                                     # 伏せて、舳先を +X へ
on_roof = lambda t, u, s, off=0.0: TURN @ ROOF.at(t, u, s, off) + np.array([0, H + 1.92, 0])


def hut_shade(p):
    y = p[1]
    return .60 + .40 * min(1, max(0, y) / .5) - (.22 if 1.85 < y < 2.2 and abs(p[2]) < 2.9 else 0), max(.2, 1 - y / 1.6), .30 + (.3 if .45 < y < .7 else 0) + .15 * min(1, max(0, y - 3) / 1)


def rubble_row(m, plane, x0, x1, joints, ya, yb, d, first):
    xs = [x0, *joints, x1]
    for i, (a, b) in enumerate(zip(xs, xs[1:])):
        la, lb = (m.rng.uniform(-.085, .085) if 0 < j < len(xs) - 1 else 0 for j in (i, i + 1))
        dy = m.rng.uniform(-.03, .03)
        m.stone(plane, [(a - la, ya), (b - lb, ya), (b + lb, yb + dy), (a + la, yb + dy)], d + m.rng.uniform(-.025, .035), d - .075, .048, skip=[0] if first else [], tilt=.012, vary=.8)


def walls(m, v):
    r = m.rng
    fr, bk = front(), Plane((0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, -1), 3)
    sides = [(Plane((0, 0, 0), (0, 0, 1), (0, 1, 0), (s, 0, 0), 1), W) for s in (-1, 1)]
    cut = lambda x0, x1, n, k: sorted(x0 + (x1 - x0) * (i + 1) / n + r.uniform(-.14, .14) + (.10 if k % 2 else -.10) for i in range(n - 1))
    for k in range(4):
        ya, yb = ROWS[k] if k else SKIRT, ROWS[k + 1]
        rubble_row(m, bk, -W, W, cut(-W, W, 6 + k % 2, k), ya, yb, D, k == 0)
        for pl, d in sides:
            rubble_row(m, pl, -D, D, cut(-D, D, 4 + (k + 1) % 2, k), ya, yb, d, k == 0)
        rubble_row(m, fr, -W, -1.05 + .2 * (k % 2), cut(-W, -.9, 2 + k % 2, k), ya, yb, D, k == 0)
        rubble_row(m, fr, 2.45 - .25 * (k % 2), W, [], ya, yb, D, k == 0)
        line = MOUTH_H + (DOOR_X, 0)
        flank_at(m, fr, (-1.05 + .2 * (k % 2), 2.45 - .25 * (k % 2)), ya, yb, k == 0)
    ring(m, fr, MOUTH_H + (DOOR_X, 0), [.24, .19, .22], D + .05, D - .03, inner=True, offsets=[0, .02, -.01], bevel=.034)
    i0 = m.count
    reveal(m, MOUTH_H, T / 2 + .02)
    m.move((DOOR_X, 0, DOOR_Z), (0, 0, 0), i0)
    # 目地の底 (外) と、内側の壁
    for pl, a, b, d in ((bk, -W, W, D), (sides[0][0], -D, D, W), (sides[1][0], -D, D, W)):
        m.quad(pl, a, b, SKIRT, H, d - .085, occ=.22)
    for a, b, y0 in ((-W, DOOR_X - .66, SKIRT), (DOOR_X + .66, W, SKIRT), (DOOR_X - .70, DOOR_X + .70, 2.0)):
        m.quad(fr, a, b, y0, H, D - .085, occ=.22)
        m.quad(Plane((0, 0, D - T), (1, 0, 0), (0, 1, 0), (0, 0, -1), 3), max(a, -W + T), min(b, W - T), y0, H, 0, occ=.62, seed=(a, 1))
    pls = [(Plane((0, 0, -D + T), (1, 0, 0), (0, 1, 0), (0, 0, 1), 3), W - T, 4)] + [(Plane((s * (W - T), 0, 0), (0, 0, 1), (0, 1, 0), (-s, 0, 0), 1), D - T, 3) for s in (-1, 1)]
    for pl, a, n in pls:                                                  # 内側は、大きめの石の 3 段
        m.quad(pl, -a - .06, a + .06, SKIRT, H, -.045, occ=.2)
        for k, (ya, yb) in enumerate(((SKIRT, .74), (.74, 1.45), (1.45, H))):
            rubble_row(m, pl, -a, a, cut(-a, a, n + k % 2, k), ya, yb, 0, k == 0)
    P = Plane((0, H, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0), 2)
    for a, b, c, d in ((-W, W, D - T, D), (-W, W, -D, -D + T), (-W, -W + T, -D + T, D - T), (W - T, W, -D + T, D - T)):
        m.quad(P, a, b, c, d, 0, occ=.6, salt=.7)


def flank_at(m, plane, xs, ya, yb, first):
    shifted = MOUTH_H
    flank(m, Plane(np.array([DOOR_X, 0, 0]), plane.u, plane.v, plane.n, plane.mode), (xs[0] - DOOR_X, xs[1] - DOOR_X), shifted, ya, yb, D, D - .075, False, lap=.10, bottom=first, bevel=.045)


def hut_8(v):
    m = Mesh(1240 + v, hut_shade)
    r = m.rng
    walls(m, v)
    # 伏せた舟の屋根
    i0 = m.count
    hole = {(5, 2), (5, 3), (6, 2)} if v else set()
    for s in (-1, 1):
        ROOF.strakes(m, R_TS, R_US, s, th=.045, inner=.03, gone=(lambda i, j: (i, j) in hole) if s > 0 else None, col=3 + s + v * 4, occ_in=.42, salt=[.40, .40, .55, .55])
        tube(m, [p + (0, .01, 0) for p in ROOF.line(1, R_TS, s, .01)], (.060, .050), 4, "plank", up=(0, 1, 0), plank=9, smooth=False, caps=(False, False), tag=.1)
    ts = [0, .08, .3, .55, .78, .90, .97]
    P = [ROOF.at(t, 0, 1) + (0, -.07, 0) for t in ts] + [ROOF.at(1, u, 1) * (0, 1, 1) + (0, 0, .06) for u in (.35, .75, 1.0)] + [ROOF.at(1, 1, 1) * (0, 1, 1) + (0, .35, .10)]
    tube(m, P, (.085, .17), 4, "plank", up=(0, .7, -.7), plank=4, smooth=False, tag=-.15)
    for t in (.26, .52, .76):                                             # 中から見える肋材
        tube(m, [ROOF.at(t, u, -1, -.06) for u in (.95, .55, .2)] + [ROOF.at(t, 0, 1) + (0, .10, 0)] + [ROOF.at(t, u, 1, -.06) for u in (.2, .55, .95)], (.05, .045), 4, "plank", up=(0, 0, 1), plank=11, smooth=False, caps=(False, False), occ=.6)
    m.move((0, H + 1.92, 0), (0, 0, 180), i0)                             # 先に伏せて、
    for i in range(i0, m.count):                                         # 次に 90 度回す
        q, n = m.P[i] - np.array([0, H + 1.92, 0]), m.N[i]
        m.P[i], m.N[i] = rot(0, 90, 0) @ q + np.array([0, H + 1.92, 0]), rot(0, 90, 0) @ n
    for i in range(i0, m.count):                                         # 色は伏せた後の高さで付ける
        o, _, s_, w = m.C[i]
        a, b, c = hut_shade(m.P[i])
        m.C[i] = np.array([o * max(a, .8), b, max(s_, c), w]).clip(0, 1)
    tip = on_roof(1, 1, 1) * (1, 1, 0) + (.12, -.30, 0)
    hoop(m, tip + (.02, -.10, 0), (.085, .085), .015, 7, 3, "iron", axis=(.2, 0, 1))       # 舳先の輪。鐘はもう無い
    # 屋根を押さえる綱と、重しの石
    for k, t in enumerate((.20, .41, .82) if v == 0 else (.26, .74)):
        way = [on_roof(t, u, -1, .045) for u in (1, .82, .5, .2)] + [on_roof(t, 0, 1) + (0, .19, 0)] + [on_roof(t, u, 1, .045) for u in (.2, .5, .82, 1)]
        ends_ = []
        for p, s in ((way[0], 1 if way[0][2] > 0 else -1), (way[-1], 1 if way[-1][2] > 0 else -1)):
            l = .42 + .16 * r.random()
            ends_.append(p + (0, -l, .10 * s))
        tube(m, [ends_[0], *way, ends_[1]], .024, 3, "rope", up=(1, 0, 0), caps=(False, False), along=1.0, tag=.1)
        for p in ends_:
            F = hull_box((.30, .24, .24))
            for _ in range(3):
                F = clip(F, unit(r.normal(0, 1, 3)), .125, 1)
            put_faces(m, F, p + (0, -.06, 0), (0, 40 * k, 8), world=True)
    chimney(m, v)
    if v == 0:
        eda(m)
    else:
        for u0, z0, a, l in ((.50, .02, 4, 2.1), (.66, .03, -5, 1.8), (.57, .07, -38, 1.5)):      # 船底の穴を塞いだ板
            c = on_roof(.75, u0, 1, .075 + z0)
            n = unit(on_roof(.75, u0, 1, .3) - on_roof(.75, u0, 1, 0))
            t1 = unit(on_roof(.84, u0, 1) - on_roof(.66, u0, 1))
            t2 = np.cross(n, t1)
            b = np.radians(a)
            u, w = t1 * np.cos(b) + t2 * np.sin(b), t2 * np.cos(b) - t1 * np.sin(b)
            slat(m, c, u, w, n, l, .26, .045, int(a) % 14)
    return m


def slat(m, c, u, w, n, long, wide, th, col):
    """向きを 3 つの軸で決める板 1 枚。"""
    c0 = PLANK_U[col % 14]
    for ax, d, e, f, g, h in ((n, th / 2, u, w, long / 2, wide / 2), (-n, th / 2, u, w, long / 2, wide / 2), (u, long / 2, w, n, wide / 2, th / 2), (-u, long / 2, w, n, wide / 2, th / 2), (w, wide / 2, u, n, long / 2, th / 2), (-w, wide / 2, u, n, long / 2, th / 2)):
        q = [c + ax * d + e * i * g + f * j * h for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        uv = [(c0 + (p - c) @ w / wide * .045, (p - c) @ u / 4 + col * .3) for p in q]
        m.face(q, ax, "plank", 0, uv=uv, tag=.15)


def chimney(m, v):
    """曲がった煙出し。小屋に人がいる印。"""
    x, z = (-2.1, -.75) if v == 0 else (-1.9, -.4)
    y = 3.55
    if v == 0:
        way, w = [(x, y - .3, z), (x, y + .45, z), (x - .10, y + .75, z), (x - .34, y + .95, z), (x - .40, y + 1.25, z)], .12
    else:
        way, w = [(x, y - .3, z), (x + .02, y + .7, z), (x + .14, y + 1.15, z), (x + .12, y + 1.75, z)], .19
    tube(m, way, (w, w), 7, "iron", up=(0, 0, 1), caps=(False, False), smooth=True, tag=.1)
    lathe_at(m, [(w + .13, -.06, .7, 1), (w + .02, .16, 1, 1)], (x, y + .10, z), 7)                # 付け根の受け
    p = np.array(way[-1])
    lathe_at(m, [(w + .11, .10, .9, 1), (w * .5, .24, 1), (0, .28, 1)], p, 7)                     # 鐘の形の笠
    lathe_at(m, [(0, .19, .3), (w + .10, .10, .3, 1)], p, 7)
    for k in range(3):
        a = k * 2.1
        tube(m, [p + (w * np.cos(a), -.05, w * np.sin(a)), p + ((w + .05) * np.cos(a), .13, (w + .05) * np.sin(a))], .012, 3, "iron", caps=(False, False))


def lathe_at(m, prof, at, sides):
    i0 = m.count
    lathe(m, prof, sides, "iron", turns=.25, smooth=False)
    m.move(at, (0, 0, 0), i0)


def eda(m):
    """軒の浮き玉と、壁に立て掛けた櫂。"""
    way = [(-3.05, 2.02, 2.98), (-2.55, 1.66, 3.00), (-2.0, 1.55, 3.01), (-1.45, 1.68, 3.00), (-1.0, 2.02, 2.98)]
    tube(m, way, .014, 3, "rope", caps=(False, False), along=1.0)
    for k, (t, w) in enumerate(((.8, .10), (1.5, .085), (2.2, .11), (3.1, .09))):
        i = int(t)
        p = np.array(way[i]) + (np.array(way[i + 1]) - way[i]) * (t - i)
        i0 = m.count
        lathe(m, [(0, -w, .7), (w * .92, -w * .4, .9), (w * .95, w * .4, 1), (0, w, 1)], 6, "plank", turns=.12, tag=k * .08)
        m.move(p + (0, -w - .01, .02), (10 * k, 0, 20), i0)
    a, b = np.array([2.75, .0, 3.42]), np.array([3.05, 2.34, 2.86])
    d = unit(b - a)
    tube(m, [a + d * .75, b + d * .35], [(.028, .028), (.024, .024)], 5, "plank", up=(0, 0, 1), plank=11)
    n = unit(np.cross(d, (1, 0, 0)))
    slat(m, a + d * .42, d, np.cross(n, d), n, .84, .19, .028, 5)


def hut_8_door(_=0):
    """戸。原点 = 回る軸 (組んだときの (DOOR_X + HINGE, 0, DOOR_Z))。内へ開く。"""
    m = Mesh(1250, lambda p: (.72 + .28 * min(1, max(0, p[1]) / .4), max(.2, 1 - p[1]), .30 + (.3 if .4 < p[1] < .7 else 0)))
    e = [-.66, -.28, .05, .34, .66]
    for i in range(4):
        board(m, DOOR_H, e[i], e[i + 1], 0, .034, i * 3 + 2, seam=.010)
    for s in (1, -1):
        for y in (.38, 1.50):
            strip(m, np.array([(-.60, y), (.57, y + .015)]), .13, s * .033, s, .022, layer="plank")
            for x in (-.45, -.10, .20, .48):
                stud(m, x, y, s * .055, s, .016, .012)
        hoop(m, (.42, .98, s * .060), (.030, .075), .012, 6, 3, "rope", axis=(0, 0, 1))
    m.P = [p - np.array([HINGE, 0, 0]) for p in m.P]
    return m
