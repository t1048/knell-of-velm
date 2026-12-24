"""残された暮らし: 円卓 round_table と寝台 bed_child (art.md 8 章 区域 D)。

円卓: まっすぐ一太刀で割れ、皿は縁へ滑り落ちた。背の高い椅子だけが起こされ、卓に背を向けて −X (小さな扉の側) を見ている。
      足もとに、大小 2 つの杯がそろえて置いてある。隣に倒れた椅子は、座が高い (子どもの椅子)。
寝台: 敷布はたたんで縛ったまま、枕はへこんでいない。へこんでいるのは、大人が腰かける縁だけ。靴は履く向きにそろえてある。
      玩具の鐘は、舌を糸で縛ってある。
"""
import numpy as np

from kit import Mesh, bell, rot, unit
from shapes import PLANK_U, box_faces, hoop, lathe, put_faces, tube
from slabs import plate, ribbon_flat
from town import bar


def shade(p):
    return .62 + .38 * min(1, max(0, p[1]) / .30), .30, .34 + .25 * max(0, 1 - p[1] / .25)


def settle(m, i0, at, turn):
    """倒した物を、いちばん低い点が床に着くように置く。"""
    m.move((0, 0, 0), turn, i0)
    m.move((at[0], at[1] - min(p[1] for p in m.P[i0:]), at[2]), (0, 0, 0), i0)


def wood(m, pts, n, col, axis=2, **k):
    """板の面。木目は axis の向き。pts は m。幅は板 1 枚に収める。"""
    P = np.asarray(pts, float)
    other = [i for i in range(3) if i != axis and np.ptp(P[:, i]) > 1e-6]
    o = max(other, key=lambda i: np.ptp(P[:, i]))
    wide, mid = max(np.ptp(P[:, o]), 1e-6), (P[:, o].min() + P[:, o].max()) / 2
    f = min(.046 / wide, .25)
    m.face(P, n, "plank", 0, uv=[(PLANK_U[col % 14] + (p[o] - mid) * f, p[axis] / 4 + col * .31) for p in P], tag=((col * 11) % 40 - 20) / 64, **k)


# --- 円卓 ----------------------------------------------------------------------
R, THICK = 1.46, .10


def half_top(m, seed, at, turn):
    """天板の半分。X 0 が割れ口、+X が丸い縁。上の面が y 0。"""
    i0, r = m.count, np.random.default_rng(seed)
    e = [0, .30, .60, .89, 1.18, R]
    arc = np.linspace(-np.pi / 2, np.pi / 2, 17)
    A = np.stack([R * np.cos(arc), R * np.sin(arc)], 1)
    for i in range(5):
        x0, x1 = e[i], e[i + 1]
        z0, z1 = (np.sqrt(max(R * R - x * x, 0)) for x in (x0, x1))
        mid = [tuple(p) for p in A if x0 + .02 < p[0] < x1 - .02]
        low, high = [p for p in mid if p[1] < 0], [p for p in mid if p[1] >= 0]
        g = .006 if i else 0
        poly = [(x0 + g, -z0)] + low + ([(x1, -z1)] if z1 > .01 else []) + ([(x1, z1)] if z1 > .01 else []) + high + [(x0 + g, z0)]
        line = [(x0, z0)] + [(x0 + r.uniform(-.018, .012), z) for z in np.linspace(z0 * .75, -z0 * .75, 6)] + [(x0, -z0)]      # 割れ口: ほぼまっすぐ。小さく裂けている
        side = [(x1, np.clip(z, -z1, z1)) for _, z in line]
        parts_ = [poly] if i else [[a, b, d, c] for a, b, c, d in zip(line, line[1:], side, side[1:])]
        for s in (1, -1):
            y = 0 if s > 0 else -THICK
            for piece in parts_:
                q = np.array([(x, y, z) for x, z in piece])
                c = PLANK_U[(seed + i * 3) % 14]
                m.face(q, (0, s, 0), "plank", 0, uv=[(c + (p[0] - (x0 + x1) / 2) * .155, p[2] / 4 + seed * .31 + i * .17) for p in q], occ=1 if s > 0 else .5, wear=.1, tag=((seed * 3 + i * 11) % 40 - 20) / 64)
        if i == 0:
            for a, b in zip(line, line[1:]):
                wood(m, [(a[0], 0, a[1]), (b[0], 0, b[1]), (b[0], -THICK, b[1]), (a[0], -THICK, a[1])], (-1, 0, 0), seed + 5, occ=[1, 1, .7, .7], wear=1)
    for a, b in zip(A, A[1:]):                               # 縁の鉄の帯
        n = (a + b) / 2
        o = 1.012
        q = [(*a * o, ), (*b * o, )]
        up, dn = .012, -THICK - .012
        P = lambda p, y: (p[0], y, p[1])
        uv = lambda i: [(i * .1, 0), (i * .1 + .1, 0), (i * .1 + .1, .03), (i * .1, .03)]
        k = int(np.argmin(np.abs(A[:, 1] - a[1])))
        m.face([P(q[0], up), P(q[1], up), P(q[1], dn), P(q[0], dn)], (n[0], 0, n[1]), "iron", 0, uv=uv(k), wear=[.6, .6, 0, 0])
        m.face([P(q[0], up), P(q[1], up), P(b * .965, up), P(a * .965, up)], (0, 1, 0), "iron", 0, uv=uv(k), wear=.3)
    for x in (.45, .95):                                      # 裏の桟
        z = np.sqrt(R * R - x * x) - .16
        bar(m, [(x - .06, -THICK), (x - .05, -THICK - .07), (x + .05, -THICK - .07), (x + .06, -THICK)], -z, z, 2, col=seed + 2, occ=.6)
    m.move((0, 0, 0), turn, i0)
    m.move(at, (0, 0, 0), i0)
    return lambda x, z, lift=.0: rot(*turn) @ np.array([x, lift, z]) + np.asarray(at, float)


DOME = [(-1, 0), (-.92, .55), (-.70, .84), (-.36, .98), (.36, .98), (.70, .84), (.92, .55), (1, 0)]


def chair(m, i, wide=.46, deep=.44, seat=.45, back=1.02, arms=False, bar_at=.18):
    """椅子 1 脚。+Z が前。背は鐘の輪郭の板。"""
    x, z, col = wide / 2 - .03, deep / 2 - .03, i * 3
    for sx in (-1, 1):
        for sz in (-1, 1):
            tube(m, [(sx * (x + .02), 0, sz * (z + .02)), (sx * x, seat - .04, sz * z)], (.024, .024), 4, "plank", smooth=False, plank=col, caps=(True, False))
        tube(m, [(sx * x, bar_at, -z), (sx * x, bar_at, z)], (.014, .020), 4, "plank", up=(0, 1, 0), smooth=False, plank=col + 1, caps=(False, False))
    tube(m, [(-x, bar_at + .06, z), (x, bar_at + .06, z)], (.014, .020), 4, "plank", up=(0, 1, 0), smooth=False, plank=col + 1, caps=(False, False))
    h, b = wide / 2, .015
    bar(m, [(-deep / 2, seat), (deep / 2 - b, seat), (deep / 2, seat - b), (deep / 2 - .01, seat - .05), (-deep / 2, seat - .05)], -h, h, 0, col=col + 2, closed=True, wear=.5)
    zb, lean = -deep / 2 + .015, .07
    pts = [(u * h, seat + .06 + v * (back - seat - .06)) for u, v in DOME]
    at = lambda p, d: (p[0], p[1], zb + d - lean * (p[1] - seat))
    for s in (1, -1):
        m.face([at(p, .018 * s) for p in pts], (0, 0, s), "plank", 0, uv=[(PLANK_U[(col + 4) % 14] + p[0] * .25, -p[1] / 4) for p in pts], occ=1 if s > 0 else .85, tag=.1 * i)
    for p, q in zip(pts, pts[1:]):
        m.face([at(p, .018), at(q, .018), at(q, -.018), at(p, -.018)], (p[1] - q[1], q[0] - p[0], 0), "plank", 0, uv=[(.1, 0), (.1, .05), (.11, .05), (.11, 0)], wear=1)
    for sx in (-1, 1):
        tube(m, [(sx * (h - .05), seat - .02, zb), at((sx * (h - .05), seat + .10), 0)], (.022, .022), 4, "plank", smooth=False, plank=col, caps=(False, False))
        if arms:
            tube(m, [(sx * h, seat + .27, zb - .01), (sx * (h + .01), seat + .27, deep / 2 - .03)], (.030, .018), "box", "plank", up=(0, 1, 0), plank=col + 5)
            tube(m, [(sx * h, seat - .02, deep / 2 - .06), (sx * h, seat + .26, deep / 2 - .06)], (.020, .020), 4, "plank", smooth=False, plank=col, caps=(False, False))


def dish(m, at, turn=(0, 0, 0), r=.13):
    i0 = m.count
    lathe(m, [(r, .030, 1, 1), (r * .55, .010, .7, 1), (0, .010, .8)], 9, "iron", turns=.25, face=1)
    lathe(m, [(r * .5, 0, .6), (r, .026, .9)], 9, "iron", turns=.25)
    m.move(at, turn, i0)


def cup(m, at, k=1.0, turn=(0, 0, 0)):
    i0 = m.count
    lathe(m, [(.036 * k, 0, .6, 1), (.030 * k, .012 * k, .8), (.013 * k, .035 * k, .8), (.014 * k, .060 * k, .9), (.040 * k, .085 * k, 1), (.046 * k, .150 * k, 1, 1)], 8, "iron", turns=.25, wear=.4)
    lathe(m, [(0, .080 * k, .1), (.038 * k, .092 * k, .2), (.044 * k, .150 * k, .7)], 8, "iron", inside=True, turns=.25)
    m.move(at, turn, i0)


KING = (-2.02, .30)                                          # 立った椅子


def round_table(_=0):
    m = Mesh(5200, shade)
    a = half_top(m, 3, (-.05, .80, 0), (0, 183, -29.5))
    b = half_top(m, 8, (.20, .64, .06), (0, -5, -22))
    # 鐘の形の脚。割れた天板が、両側から寄りかかる
    lathe(m, [(.50, 0, .6, 1), (.50, .07, .9, 1), (.40, .12, .8), (.27, .30, 1), (.21, .52, .9), (.25, .62, .6, 1)], 12, "plank", turns=.5, smooth=True)
    lathe(m, [(.235, .40, .8, 1), (.262, .415, 1, 1), (.250, .475, 1, 1), (.215, .49, .8, 1)], 12, "iron", turns=.5)
    i0 = m.count                                             # 王の椅子。卓に背を向けている
    chair(m, 0, .62, .54, .50, 1.52, True)
    hoop(m, (0, 1.30, -.245), (.085, .10), .016, 9, 3, "brass", axis=(0, 0, 1))
    m.move((KING[0], 0, KING[1]), (0, -88, 0), i0)
    P = lambda x, y, z: rot(0, -88, 0) @ np.array([x, y, z]) + (KING[0], 0, KING[1])
    cloth = [[P(x, y, z) for x in (.24, .31, .39)] for y, z in ((.52, -.16), (.79, -.155), (.80, .02), (.50, .035), (.36, .03))]
    cloth = [[P(.345 + d + .02 * np.sin(j * 2 + i), y + .010, z) for d, y in ((-.075, .60 + .03 * i), (-.055, .79), (.045, .79), (.070, .52 + .05 * (i % 2)))] for j, i in ((0, 0), (1, 1), (2, 2)) for z in (-.17 + .13 * i,)]
    for j in range(2):                                        # 肘掛けに掛けた、小さな肩掛け
        for i in range(3):
            q = [cloth[j][i], cloth[j][i + 1], cloth[j + 1][i + 1], cloth[j + 1][i]]
            n = np.cross(q[1] - q[0], q[3] - q[0])
            for s in (1, -1):
                m.face(q, n * s, "cloth", 0, uv=[(.1 + .03 * (j + v), .02 + .06 * (i + u)) for u, v in ((0, 0), (1, 0), (1, 1), (0, 1))], salt=.55, occ=.95)
    cup(m, P(.42, 0, .30), 1.25)                              # 足もとの杯 2 つ。大きいほうと、小さいほう
    cup(m, P(.29, 0, .36), .80)
    for i, (at, turn, kw) in enumerate((((-1.62, 0, -1.02), (4, 32, 88), dict(wide=.38, deep=.38, seat=.62, back=1.10, bar_at=.30)),     # 子どもの椅子
                                        ((-.62, 0, 1.92), (-93, 14, 0), {}), ((1.10, 0, 1.72), (0, -40, 94), {}),
                                        ((2.02, 0, .42), (76, 62, 0), {}), ((.72, 0, -1.90), (-91, 170, 6), {}))):
        i0 = m.count
        chair(m, i + 1, **kw)
        settle(m, i0, at, turn)
    i0 = m.count                                             # 子どもの椅子から落ちた、綴じた座布団
    put_faces(m, box_faces((.34, .09, .32), .035, m.rng, .05), (0, .045, 0), layers=("cloth",) * 3, low=0)
    settle(m, i0, (-2.18, 0, -.92), (0, 25, 5))
    # 皿: 天板を滑って、縁の外に溜まった
    dish(m, (-1.44, .0, .55), (0, 0, 0))
    dish(m, (-1.55, .022, .70), (9, 40, 4), .115)
    dish(m, (1.70, 0, -.40), (0, 0, 0))
    dish(m, (1.62, .10, -.10), (0, 0, -62))
    dish(m, a(1.05, -.62, .012), (0, 183, -29.5), .12)
    cup(m, (1.74, .045, -.80), 1.15, (0, 30, 90))
    # 敷いてあった布。片方の半分に残り、縁から垂れる
    G = []
    for j, z in enumerate((-.10, .28, .62, .98)):
        row = [b(x, z + .05 * np.sin(x * 4 + j), .014 + .012 * ((i + j) % 2)) for i, x in enumerate((.10, .50, .92, 1.10 if j == 3 else 1.30))]
        e = row[-1]
        row.append(np.array([e[0] + .12 + .04 * (j % 2), .012, e[2]]))
        G.append(row)
    G = np.array(G)
    for j in range(3):
        for i in range(4):
            q = [G[j][i], G[j][i + 1], G[j + 1][i + 1], G[j + 1][i]]
            n = np.cross(q[1] - q[0], q[3] - q[0])
            m.face(q, n if n[1] > 0 else -n, "cloth", 0, uv=[(.3 + (j + v) * .09, (i + u) * .10) for u, v in ((0, 0), (1, 0), (1, 1), (0, 1))], salt=.45, occ=[.8, 1, .8, 1] if (i + j) % 2 else [1, .8, 1, .8])
    return m


# --- 寝台 ----------------------------------------------------------------------
BX, HALF = -.13, .47                                         # 寝台の中心の線と、幅の半分
TOP = .44                                                    # 敷き藁の布団の高さ


def end_board(m, z, high, spring):
    """頭と足の板。鐘の輪郭。"""
    line = bell(HALF, spring, high, 2, 7, .06)
    line = [(x, max(y, .015)) for x, y in line][::-1]           # 反時計回り
    plate(m, line, .055, .012, at=(BX, 0, z), layer="plank", low=lambda y: .65 + .35 * min(1, max(0, y) / .3))


def bed_child(_=0):
    m = Mesh(5300, shade)
    end_board(m, -.96, 1.0, .52)
    end_board(m, .96, .64, .34)
    for s in (-1, 1):
        x = BX + s * (HALF - .045)
        bar(m, [(x - .025, .22), (x - .025, .36), (x - .012, .37), (x + .012, .37), (x + .025, .36), (x + .025, .22)], -.94, .94, 2, col=4 + s, closed=True, wear=.8 if s > 0 else .3, caps=(False, False))
    x0, x1, z0, z1 = BX - HALF + .075, BX + HALF - .075, -.925, .925
    dent = lambda x, z: .125 * np.exp(-((x - x1) / .19) ** 2 - ((z + .20) / .21) ** 2)      # 大人が腰かけた跡
    xs, zs = [x0, x0 + .05, BX - .08, BX + .12, x1 - .10, x1 - .03, x1], [z0, z0 + .05, -.52, -.36, -.20, -.04, .14, z1 - .05, z1]
    f = lambda x, z: TOP - (.05 if x in (x0, x1) else 0) - (.05 if z in (z0, z1) else 0) - dent(x, z)
    H = np.array([[(x, f(x, z), z) for x in xs] for z in zs])
    uv = lambda p: (p[0] / 4 + .02, p[2] / 4 + .20)
    for j in range(len(zs) - 1):
        for i in range(len(xs) - 1):
            q = [H[j, i], H[j, i + 1], H[j + 1, i + 1], H[j + 1, i]]
            n = -np.cross(q[1] - q[0], q[3] - q[0])
            m.face(q, n, "cloth", 0, uv=[uv(p) for p in q], salt=.30, occ=[1 - 4.5 * dent(p[0], p[2]) for p in q])
    for i, s in ((0, -1), (-1, 1)):
        for j in range(len(zs) - 1):
            a, b = H[j, i], H[j + 1, i]
            m.face([a, b, (b[0], .255, b[2]), (a[0], .255, a[2])], (s, 0, 0), "cloth", 0, uv=[(a[1] / 4, a[2] / 4), (b[1] / 4, b[2] / 4), (.08, b[2] / 4), (.08, a[2] / 4)], salt=.3, occ=[.85, .85, .45, .45])
    px, pz = np.array([-1, -.88, -.45, .45, .88, 1]) * .27, np.array([-1, -.72, 0, .72, 1]) * .15                                    # 枕。へこんでいない
    puff = lambda x, z: TOP - .012 + .120 * (max(0, 1 - (x / .27) ** 4) * max(0, 1 - (z / .15) ** 2)) ** .55
    e = .012
    for j in range(4):
        for i in range(5):
            q = [(px[i + a], puff(px[i + a], pz[j + b]), pz[j + b]) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))]
            ns = [(np.clip(puff(x * .97 - e, z * .97) - puff(x * .97 + e, z * .97), -.05, .05), 2 * e, np.clip(puff(x * .97, z * .97 - e) - puff(x * .97, z * .97 + e), -.05, .05)) for x, _, z in q]
            m.face([(BX + x, y, -.745 + z) for x, y, z in q], ns, "cloth", 0, uv=[(.3 + x / 4, .6 + z / 4) for x, _, z in q], salt=.62, occ=[float(np.clip(.55 + 5 * (y - TOP), .55, 1)) for _, y, _ in q])
    for i, (w, d, t) in enumerate(((.54, .36, 0), (.52, .35, 2), (.50, .33, -2))):                                                  # たたんだ敷布
        put_faces(m, box_faces((w, .058, d), .022, m.rng, .03), (BX, TOP + .030 + .057 * i, .60), (0, t, 0), layers=("cloth",) * 3, shift=(.1 * i, .23 * i), low=0, salt=.50 + .08 * i)
    y0, y1 = TOP + .002, TOP + .172
    for x in (-.15, .15):                                       # 縛った紐。ほどいた事がない
        tube(m, [(BX + x, y0, .425), (BX + x, y1, .425), (BX + x, y1, .775), (BX + x, y0, .775)], .009, 3, "rope", up=(1, 0, 0), along=1.0, caps=(False, False), salt=.75)
    bedside(m)
    for s in (-1, 1):                                          # 小さな靴。降りてすぐ履ける向き
        i0 = m.count
        tube(m, [(-.085, .035, 0), (-.05, .042, 0), (.02, .034, .004 * s), (.075, .024, .008 * s), (.105, .018, .008 * s)], [(.026, .032), (.032, .040), (.031, .032), (.031, .023), (.016, .012)], 6, "rope", up=(0, 1, 0), along=.5, salt=.2, occ=.9)
        lathe(m, [(.030, .06, .8), (.034, .100, 1, 1), (.027, .100, .9, 1), (.022, .055, .1)], 7, "rope", turns=.25)
        m.move((0, 0, 0), (0, 0, 0), i0)
        m.move((.475, 0, .02 + s * .050), (0, 4 * s, 0), i0)
    return m


STAND = (.465, .46, -.70)                                     # 枕元の台の上


def bedside(m):
    """枕元の台と、玩具の鐘。灯鐘と同じ、鐘の輪郭の枠に吊るしてある。"""
    x, y, z = STAND
    put_faces(m, box_faces((.25, .035, .34), .010, m.rng, .01), (x, y - .0175, z), layers=("plank",) * 3, low=0, shift=(PLANK_U[4], 0))
    for sx in (-1, 1):
        for sz in (-1, 1):
            tube(m, [(x + sx * .100, 0, z + sz * .145), (x + sx * .085, y - .03, z + sz * .125)], .016, 4, "plank", smooth=False, plank=6, caps=(True, False))
    i0 = m.count
    put_faces(m, box_faces((.30, .028, .14), .008, m.rng, .01), (0, .014, 0), layers=("plank",) * 3, low=0, shift=(PLANK_U[8], .4))
    rib = bell(.125, .20, .40, 2, 7, .02)
    tube(m, [(px, py + .02, 0) for px, py in rib], (.013, .015), 4, "plank", up=(0, 0, 1), smooth=False, plank=9, caps=(False, False))
    hoop(m, (0, .445, 0), .026, .007, 8, 3, "brass", axis=(0, 0, 1))
    lip, top = .135, .325                                       # 鐘
    prof = [(.082, lip, .9, 1), (.082, lip + .012, 1, 1), (.068, lip + .040, .9), (.056, lip + .085, 1), (.052, lip + .130, 1), (.040, lip + .160, 1), (0, lip + .172, .9)]
    lathe(m, prof, 14, "brass", turns=.5, salt=.05, wear=.35)
    lathe(m, [(.074, lip + .001, .5, 1), (.050, lip + .07, .2), (.030, lip + .145, .05), (0, lip + .15, .05)], 14, "brass", inside=True, turns=.5, salt=0)
    lathe(m, [(.074, lip + .001, .7, 1), (.082, lip, .9, 1)], 14, "brass", turns=.5, face=-1)
    tube(m, [(0, lip + .168, 0), (0, .428, 0)], .008, 4, "rope", caps=(False, False))
    ball = lip - .022                                            # 舌
    lathe(m, [(0, ball - .030, .8), (.024, ball - .018, 1), (.030, ball, 1), (.022, ball + .020, .9), (.008, ball + .035, .7)], 8, "iron", turns=.25)
    t = dict(layer="rope", along=1.0, salt=1.0, up=(0, 1, .2), occ=1.0)                                  # 舌を縛った糸: 玉に 3 巻き、鐘を十字に回して、前で結ぶ
    for dy in (-.010, .002, .013):
        hoop(m, (0, ball + dy, 0), .034, .0055, 8, 3, "rope", along=1.0, salt=1.0)
    over = [(.028, ball), (.088, lip - .002), (.086, lip + .014), (.061, lip + .085), (.046, lip + .160), (.012, lip + .178)]
    for a in np.radians((0, 90)):
        d = np.array([np.sin(a), 0, np.cos(a)])
        line = [d * -r + (0, h, 0) for r, h in over] + [d * r + (0, h, 0) for r, h in over[::-1]]
        tube(m, line, .0052, 3, **{**t, "up": np.cross(d, (0, 1, 0)) + (0, .01, 0)}, caps=(False, False))
    for s in (-1, 1):
        hoop(m, (s * .034, lip + .074 - .012 * (s > 0), .066), (.012, .034), .005, 8, 3, "rope", axis=(-s * .50, .25, 1), along=1.0, salt=1.0)
        tube(m, [(0, lip + .085, .066), (s * .018, lip + .045, .076), (s * .022, lip + .010, .092)], .0048, 3, **{**t, "up": (1, 0, 0)}, caps=(False, False))
    m.move((x, y, z), (0, 52, 0), i0)


def bed_child_marks(_=0):
    """頭板に爪で引いた、鳥 2 羽と波。寝たまま手の届く高さ。"""
    m = Mesh(5310)
    z = -.96 + .0275 + .003
    c = (.44, .43, .38, .9)
    for x, y, k in ((-.11, .735, 1.15), (.11, .82, .75)):
        ribbon_flat(m, [(BX + x + u * k, y + v * k) for u, v in ((-.095, -.012), (-.066, .022), (-.034, .026), (0, -.012), (.034, .026), (.066, .022), (.095, -.012))], [.004, .008, .010, .010, .010, .008, .004], z, c)
    ribbon_flat(m, [(BX + u, .640 + .014 * np.sin(u * 42)) for u in np.linspace(-.20, .20, 11)], .008, z, c)
    return m
