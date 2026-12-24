"""小舟 boat_a と難破船 wreck_12 (art.md 8 章 区域 A)。舳先は +Z。

小舟は、街から岸へ死者を運んだ舟。舳先の輪には弔いの鐘を下げた。鐘はもう無い。
難破船は、左の舷に板が残り、右は骨だけが空へ突き出す。
"""
import numpy as np

from kit import Mesh, rot, unit
from shapes import box_faces, clip, hoop, hull_box, lathe, put_faces, tube
from slabs import Hull

ramp = lambda x: max(0.0, x)

BOAT = Hull(half=lambda t: .015 + .775 * max(0.0, 1 - abs(2.06 * t - 1.0) ** 2.5) ** .80,
            keel=lambda t: .05 + .50 * ramp((t - .74) / .26) ** 2.0 + .16 * ramp((.16 - t) / .16) ** 1.6,
            sheer=lambda t: .60 + .66 * ramp((t - .52) / .48) ** 2.2 + .20 * ramp((.32 - t) / .32) ** 2,
            z=lambda t, u: -2.10 + 4.20 * t + (.20 * u * t ** 6 - .10 * u * (1 - t) ** 6), full=.62, rise=1.75)
B_TS = [0, .10, .24, .40, .56, .71, .84, .94, 1.0]
B_US = [0, .30, .55, .78, 1.0]


def wood_shade(p):
    y = p[1]
    return .72 + .28 * min(1, ramp(y) / .35), max(.25, .95 - y * .8), .30 + (.30 if y < .16 else 0)


def stem(m, h, hook):
    """竜骨から舳先へ続く 1 本の木。先は高く反り、鐘を下げる鉄の輪が付く。"""
    ts = [0, .10, .30, .55, .75, .87, .95, 1.0]
    P = [h.at(t, 0, 1) + (0, -.045, 0) for t in ts]
    P += [h.at(1, .35, 1) * (0, 1, 1) + (0, 0, .03), h.at(1, 1, 1) * (0, 1, 1) + (0, .06, .05), h.at(1, 1, 1) * (0, 1, 1) + (0, .27, .02)]
    P[0] = P[0] + (0, .10, -.05)
    n = len(P)
    tube(m, P, np.stack([np.interp(np.arange(n), [0, 5, n - 1], [.030, .034, .028]), np.interp(np.arange(n), [0, 5, n - 1], [.055, .060, .038])], 1), 4, "plank", up=(0, .7, -.7), plank=4, smooth=False, tag=-.15)
    if hook:
        hoop(m, P[-1] + (0, -.02, .095), (.065, .065), .012, 6, 3, "iron", axis=(1, 0, .4))


def boat_a(v):
    """a = 起きた舟 (立てて砂に刺すと、岸の舟の墓標になる)、b = 伏せた舟。"""
    m = Mesh(1100 + v, wood_shade)
    h, r = BOAT, m.rng
    if v == 0:
        for s in (-1, 1):
            h.strakes(m, B_TS, B_US, s, th=.022, inner=.016, col=2 + s)
            rail = h.line(1, B_TS, s, .006)
            tube(m, [p + (0, .012, 0) for p in rail], (.030, .026), 4, "plank", up=(0, 1, 0), plank=9, smooth=False, caps=(False, False), tag=.1)
        for t in (.26, .46, .66, .82):                                # 肋材
            way = [h.at(t, u, -1, -.035) for u in (.97, .6, .25)] + [h.at(t, 0, 1) + (0, .030, 0)] + [h.at(t, u, 1, -.035) for u in (.25, .6, .97)]
            tube(m, way, (.028, .022), 4, "plank", up=(0, 0, 1), plank=11, smooth=False, caps=(False, False), occ=.75)
        for t, turn, drop in ((.33, (0, 0, 0), 0), (.72, (0, 3, 0), .04)):       # 腰掛け
            y = h.sheer(t) - .17 + drop
            put_faces(m, hull_box((h.half(t) * 1.78, .035, .22)), (0, y, h.z(t, 1)), turn, layers=("plank",) * 3, shift=(.10, .2))
        put_faces(m, hull_box((.74, .035, .20)), (.10, .27, .10), (0, 24, -24), layers=("plank",) * 3, shift=(.3, .1))      # 外れて落ちた 1 枚
        hoop(m, (.02, .36, 1.36), (.16, .125), .026, 7, 3, "rope", axis=(.1, 1, -.25))      # 舳先の綱
        stem(m, h, True)
        return m
    gone = lambda i, j: (i, j) in ((3, 1), (4, 1))
    for s in (-1, 1):
        h.strakes(m, B_TS, B_US, s, th=.024, inner=.016 if s > 0 else 0, gone=gone if s > 0 else None, col=5 + s, occ_in=.25, salt=[.35, .35, .5, .5])
        tube(m, [p + (0, .012, 0) for p in h.line(1, B_TS, s, .006)], (.030, .026), 4, "plank", up=(0, 1, 0), plank=9, smooth=False, caps=(False, False), tag=.1)
    for t in (.46, .56):
        tube(m, [h.at(t, u, 1, -.032) for u in (.9, .55, .25, .02)], (.028, .022), 4, "plank", up=(0, 0, 1), plank=11, smooth=False, caps=(False, False), occ=.5)
    stem(m, h, False)
    m.move((0, 0, 0), (0, 0, 180), 0)                                 # 伏せる。舳先は砂に埋まり、艫が少し浮く
    m.move((0, .70, .05), (-5.5, 0, 4), 0)
    P = np.array(m.P)                                                 # 竜骨に残った塩と、遮蔽は伏せた高さで付け直す
    for i, p in enumerate(P):
        c = m.C[i]
        k = min(1, ramp(p[1]) / .30)
        m.C[i] = np.array([c[0] / max(.72, 1e-3) * (.55 + .45 * k) if c[0] > .3 else c[0], max(.2, .9 - p[1]), .30 + .45 * ramp(p[1] - .45) / .3, c[3]]).clip(0, 1)
    return m


# --- 難破船 ----------------------------------------------------------------------
SHIP = Hull(half=lambda t: .06 + 2.05 * max(0.0, 1 - abs(1.92 * t - .98) ** 2.7) ** .75,
            keel=lambda t: 1.55 * ramp((t - .76) / .24) ** 2.0 + .75 * ramp((.14 - t) / .14) ** 1.5,
            sheer=lambda t: 2.75 + 1.35 * ramp((t - .5) / .5) ** 2.0 + .85 * ramp((.4 - t) / .4) ** 1.8,
            z=lambda t, u: -5.7 + 11.2 * t + (.75 * u * t ** 7 - .35 * u * (1 - t) ** 7), full=.52, rise=1.75, tuck=.20)
W_TS = np.linspace(0, 1, 13)
W_US = [0, .20, .37, .52, .66, .79, .90, 1.0]
SHIP_AT, SHIP_TURN = (.35, -.42, 0), (-3.5, 0, 17)          # 左 (−X) へ傾き、舳先が上がる


def ship_shade(p):
    y = p[1]
    return .60 + .40 * min(1, ramp(y) / .8), max(.25, 1.1 - y * .4), .30 + (.40 if .5 < y < 1.1 else 0)


def rib(m, h, t, s, top, r=.118, off=-.10, plank=3, n=5, bottom=0.0):
    """肋骨 1 本。top = 折れた高さ (u)。先は細く、ぎざぎざに終わる。"""
    us = np.linspace(bottom, top, n)
    P = [h.at(t, u, s, off) for u in us]
    d = unit(P[-1] - P[-2])
    P[-1] = P[-1] + np.array([0, 0, m.rng.uniform(-.06, .06)])
    q = m.rng.random()                                                 # 折れ口: 裂けて細いか、鈍く残るか
    P.append(P[-1] + d * (.10 + .20 * q) + np.array([.03 * s, 0, m.rng.uniform(-.07, .07)]))
    w = np.append(np.linspace(r * 1.20, r * .90, n) * m.rng.uniform(.92, 1.08, n), r * (.72 - .50 * q))
    tube(m, P, np.stack([w, w * .85], 1), "box", "plank", up=(0, 0, 1), plank=plank, chamfer=.35, caps=(False, True), tag=(plank % 5 - 2) / 14,
         occ=np.interp(np.arange(n + 1), [0, 2], [.6, 1]))


def wreck_12(v):
    m = Mesh(1120 + v, lambda p: (1, .5, .3))
    h, r = SHIP, m.rng
    # a: 船体の全部。b: 折れた後ろ半分。骨だけで、低く埋もれる
    if v == 0:
        holes = {(i, 0) for i in range(12)} | {(4, 3), (5, 3), (4, 4), (8, 2), (9, 2), (0, 5), (0, 6), (1, 6), (2, 6), (6, 6), (7, 6), (7, 5), (3, 5), (10, 1), (10, 4), (11, 4), (11, 5)}
        low = {(i, j) for i in range(12) for j in range(7) if j > 1 + (i in (2, 3, 7, 8, 9)) - (i in (0, 5, 11)) or i in (4, 5) or (i, j) in ((8, 1), (0, 0))}
        h.strakes(m, W_TS, W_US, -1, th=.055, inner=.04, gone=lambda i, j: (i, j) in holes, col=1, occ_in=.7)
        h.strakes(m, W_TS, W_US, 1, th=.055, inner=.04, gone=lambda i, j: (i, j) in low, col=6, occ_in=.7)
        for i, t in enumerate(np.linspace(.09, .93, 11)):
            rib(m, h, t, -1, [.99, 1.06, .97, 1.10, 1.02, 1.08, .94, 1.12, 1.03, 1.07, 1.0][i], plank=i * 3, n=4, bottom=.10)
            rib(m, h, t, 1, [.70, 1.10, 1.02, .58, 1.14, 1.08, .44, 1.12, 1.16, .92, 1.05][i], plank=i * 3 + 5, n=5)
        ts = np.linspace(.0, 1, 10)
        far = .27
    else:
        gone = {(i, j) for i in range(12) for j in range(7) if i > 6 or j > 2 + (i in (1, 2)) or (i, j) in ((4, 1), (4, 2), (6, 2), (0, 0))}
        for s, c in ((-1, 1), (1, 6)):
            h.strakes(m, W_TS, W_US, s, th=.055, inner=.04, gone=lambda i, j, s=s: (i, j) in gone or (s > 0 and j > 1), col=c, occ_in=.7)
        for i, t in enumerate(np.linspace(.06, .62, 9)):
            rib(m, h, t, -1, [.95, 1.08, .70, 1.12, 1.05, .50, 1.10, .86, .62][i], plank=i * 3, n=5)
            rib(m, h, t, 1, [1.02, .60, 1.10, 1.06, .42, 1.08, .74, 1.02, .50][i], plank=i * 3 + 5, n=5)
        ts = np.linspace(.0, .70, 8)
        far = .0
    # 竜骨と、上に重ねた内竜骨。船首材・船尾材
    P = [h.at(t, 0, 1) + (0, -.10, 0) for t in ts]
    if v == 0:
        P += [h.at(1, u, 1) * (0, 1, 1) + (0, 0, .10) for u in (.45, .75, 1.0)] + [h.at(1, 1, 1) * (0, 1, 1) + (0, .75, -.02)]
    else:
        P[-1] = P[-1] + (0, .12, 0)
    n = len(P)
    tube(m, P, np.stack([np.linspace(.13, .11, n), np.linspace(.21, .15, n)], 1), "box", "plank", up=(0, .7, -.7), plank=4, tag=-.15, chamfer=.25)
    tube(m, [h.at(t, 0, 1) + (0, .17, 0) for t in ts[1:-2]], (.13, .10), 4, "plank", up=(0, 1, 0), plank=8, smooth=False, tag=-.05)
    tube(m, [h.at(0, u, 1) * (0, 1, 1) + (0, 0, -.08) for u in (0, .5, 1.0)] + [h.at(0, 1, 1) * (0, 1, 1) + (0, .45, -.18)], (.11, .16), "box", "plank", up=(0, .3, 1), plank=6, chamfer=.25)
    # 舷の縁の木 (左だけ残る)
    if v == 0:
        for a, b in ((.10, .52), (.62, 1.0)):
            tube(m, [h.at(t, 1, -1, -.01) + (0, .03, 0) for t in np.linspace(a, b, 5)], (.085, .065), 4, "plank", up=(0, 1, 0), plank=9, smooth=False, tag=.1)
        tube(m, [h.at(t, 1, 1, -.01) + (0, .02, 0) for t in (.72, .82, .92, 1.0)], (.080, .060), 4, "plank", up=(0, 1, 0), plank=9, smooth=False, tag=.1)
        for t, k in ((.24, 1.0), (.80, 1.0), (.90, 1.0)):                # 甲板の梁
            y = h.sheer(t) * .80 + h.keel(t) * .2
            w = h.half(t) * .93
            tube(m, [(-w, y, h.z(t, 1)), (0, y + .10, h.z(t, 1)), (w * k, y, h.z(t, 1))], (.075, .085), 4, "plank", up=(0, 1, 0), plank=11, smooth=False)
        for i in range(4):                                             # 舳先に残った甲板
            t = .81 + i * .034
            w = h.half(t) * (.86, .80, .90, .60)[i]
            y = h.sheer(t) * .80 + h.keel(t) * .2 + .15
            put_faces(m, hull_box((w * 1.8, .05, .30)), (-w * (0, .1, 0, .3)[i], y, h.z(t, 1)), (0, 0, (0, 1, -1, 5)[i]), layers=("plank",) * 3, shift=(.095 + .07 * i, .1 * i))
    m.move(SHIP_AT if v == 0 else (-.25, -.62, 2.0), SHIP_TURN if v == 0 else (3, 0, -11), 0)
    # 帆柱: 根元は船の中に残り、折れた先は右の舷へ寄り掛かる
    if v == 0:
        mast(m)
    else:
        for (x, z), l, a in (((1.9, 3.1), 2.6, 72), ((-1.4, 4.6), 1.9, -40), ((-2.3, 1.2), 1.5, 15)):      # 砂に散った板
            put_faces(m, clip(box_faces((.30, .07, l), .012, r, .06), (.4, 0, 1), l * .44), (x, .05, z), (r.uniform(-4, 4), a, r.uniform(-9, 9)), layers=("plank",) * 3, floor=-.05, shift=(.16, .2))
    for i in range(m.count):                                           # 色は傾けた後の高さで付ける
        o, _, s_, w = m.C[i]
        a, b, c = ship_shade(m.P[i])
        m.C[i] = np.array([o * a, b, c, w]).clip(0, 1)
    return m


MAST = np.array([(-1.55, .70, -1.9), (.60, 2.75, -.95), (2.35, 4.75, .05)])     # 倒れた帆柱の 根元・途中・先


def mast(m):
    foot = np.array([-.10, .10, -2.35])
    up = unit(np.array([-.30, 1, .02]))
    i0 = m.count
    tube(m, [foot, foot + up * 1.1, foot + up * 1.75], [(.20, .20), (.185, .185), (.165, .165)], 7, "plank", up=(0, 0, 1), plank=2)
    for k in range(5):                                                  # 裂けた折れ口
        a = k * 1.26 + .4
        e = np.array([np.cos(a), 0, np.sin(a)])
        p = foot + up * 1.62 + e * .12
        q = p + up * m.rng.uniform(.30, .62) + e * .03
        t = np.cross(e, up) * .075
        m.face([p - t, p + t, q], e, "plank", 0, uv=[(.09, .1), (.12, .1), (.105, .2)])
        m.face([p - t, p + t, q], -e, "plank", 0, uv=[(.09, .1), (.12, .1), (.105, .2)], occ=.6)
    A, B, C = MAST
    d = unit(C - A)
    tube(m, [A, B, C, C + d * .30], [(.185, .185), (.155, .155), (.12, .12), (.03, .03)], 7, "plank", up=(0, 0, 1), plank=2, tag=.08)
    for q, w in ((.10, .20), (.50, .175), (.86, .150)):                     # 鉄の帯
        c = A + (C - A) * q
        tube(m, [c - d * .06, c + d * .06], (w, w), 7, "iron", up=(0, 0, 1), caps=(True, True), smooth=False)
    e = unit(np.cross(d, (0, 1, 0)))                                      # 帆桁: 片側が折れて垂れる
    Y = A + (C - A) * .80
    tube(m, [Y - e * 1.25 + (0, -.25, 0), Y, Y + e * .55], [(.045, .045), (.07, .07), (.055, .055)], 5, "plank", up=(0, 1, 0), plank=7)
    tube(m, [Y + e * .52, Y + e * .66 + (0, -.55, 0), Y + e * .62 + (0, -1.0, 0)], [(.052, .052), (.045, .045), (.02, .02)], 5, "plank", up=(0, 0, 1), plank=7)
    # 垂れた帆の切れ端 (裏表)。潮で裂けている
    top = [Y - e * (1.15 - .30 * k) + (0, -.23 + .055 * k, 0) for k in range(5)]
    drop = [.95, 1.45, .70, 1.20, .45]
    for k in range(4):
        a, b = top[k], top[k + 1]
        c, f = b + (.05, -drop[k + 1], .10), a + (.02, -drop[k], .06)
        n = np.cross(b - a, f - a)
        for s in (1, -1):
            m.face([a, b, c, f], n * s, "cloth", 0, uv=[(.1 + .08 * k, .1), (.18 + .08 * k, .1), (.18 + .08 * k, .1 + drop[k + 1] / 4), (.1 + .08 * k, .1 + drop[k] / 4)], occ=[.7, .7, 1, 1])
    # 綱: 帆柱の先から舳先と舷へ
    bow = rot(*SHIP_TURN) @ (SHIP.at(1, 1, 1) * (0, 1, 1) + (0, .55, 0)) + SHIP_AT
    side_ = rot(*SHIP_TURN) @ SHIP.at(.40, 1, -1) + SHIP_AT
    for a, b, sag in ((C, bow, .55), (A + (C - A) * .82, side_, .30)):
        q = [a + (b - a) * t + np.array([0, -sag * 4 * t * (1 - t), 0]) for t in np.linspace(0, 1, 7)]
        tube(m, q, .022, 3, "rope", caps=(False, False), along=1.0)
    tube(m, [C, C + (.05, -.7, .05), C + (.0, -1.5, .10), C + (.06, -2.2, .08)], .020, 3, "rope", along=1.0)
    hoop(m, C + (.06, -2.29, .08), (.09, .09), .018, 6, 3, "iron", axis=(1, 0, .3))        # 船の鐘を吊った輪。空
    return i0


def points(part, v, pick):
    """当たりの凸形に使う、形の点。pick(P) = 使う点の選び方。"""
    P = np.array((boat_a if part == "boat_a" else wreck_12)(v).P)
    return P[pick(P)]
