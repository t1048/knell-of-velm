"""炉・金床・道具棚 forge_set (art.md 8 章 区域 B)。4 × 2.4 × 2 m。壁 (z −1) を背にして置く。+Z が客の側。

金床は、トルクの持ち物 (tools/blender/tolk_model.py の ANVIL・anvil) と同じ形・同じ高さ。トルクを STAND に立たせると、`work` の槌がそのまま当たる。
棚の小鐘は、注文帳 (story.md note_b1) の 5 人の手鐘と、直しかけの 1 つ。a = 工房 (B-b)。b = 移った先 (A-e。棚の鐘が 2 つだけ)。
"""
import numpy as np

from kit import Mesh, Plane, bell, front, side, top, unit
from shapes import clip, hoop, hull_box, lathe, put_faces, tube
from slabs import ngon
from town import bar, frame

FX, FZ = -1.22, .20                                                      # 炉の中心 x と、表の z
HW, FH = .74, 1.12                                                       # 炉の半分の幅、台の高さ
MOUTH = bell(.40, .34, .62, legs=1, dome=5, flare=.04) + (FX, .40)
ANVIL = np.array([.62, .70, .56])                                        # 打つ面の真ん中
STAND = ANVIL * (1, 0, 1) - (.02, 0, .64)                                # トルクの足もと (+Z を向く)
SHELF_X, SHELF_Y = (.10, 1.92), (.52, 1.10, 1.66)


def forge_shade(p):
    return .60 + .40 * min(1, max(0, p[1]) / .4), max(.1, .7 - p[1]), .12


def furnace(m):
    r = m.rng
    rows = [-.06, .40, .78, FH]
    half = lambda y: float(np.interp(y, MOUTH[:len(MOUTH) // 2, 1], (FX - MOUTH[:len(MOUTH) // 2, 0]))) if .40 <= y < 1.0 else 0
    for k, (a, b) in enumerate(zip(rows, rows[1:])):
        for s in (-1, 1):
            i0, i1 = (half(a) + .10 if k else 0), (half(b - .02) + .10 if k else .0)
            if k == 0:
                i0 = i1 = .06 * s
            m.stone(front(), [(FX + s * i0, a), (FX + s * HW, a), (FX + s * HW, b), (FX + s * i1, b)], FZ + r.uniform(-.01, .015), FZ - .05, .035, skip=[0] if k == 0 else [], tilt=.01, vary=.8)
            j = -.38 + (.18 if k % 2 else -.10) + r.uniform(-.05, .05)
            for z0, z1 in ((-1, j), (j, FZ)):
                m.stone(side(FX + s * HW, s), [(z0, a), (z1, a), (z1, b), (z0, b)], r.uniform(-.01, .012), -.05, .035, skip=[0] if k == 0 else [], tilt=.01, vary=.8)
    for s in (-1, 1):
        m.quad(side(FX + s * (HW - .055), s), -1, FZ - .04, -.06, FH - .02, 0, occ=.2)
    for x0, x1, y0, y1 in ((FX - HW, MOUTH[0, 0], .3, FH - .03), (MOUTH[-1, 0], FX + HW, .3, FH - .03), (FX - .5, FX + .5, 1.0, FH - .03), (FX - HW, FX + HW, -.06, .42)):
        m.quad(front(), x0, x1, y0, y1, FZ - .055, occ=.2)
    frame(m, MOUTH, .15, FZ, .05, .42)
    bar(m, [(FZ - .40, .415), (FZ + .17, .400), (FZ + .19, .375), (FZ + .17, .31), (FZ - .02, .31)], MOUTH[0, 0] - .12, MOUTH[-1, 0] + .12, 0, "ashlar")      # 口の前の台
    # 炉の中: 煤けた奥と、消し炭
    a, b, k = MOUTH[0, 0] - .10, MOUTH[-1, 0] + .10, -.62
    for q, n, o in (([(a, .38, k), (b, .38, k), (b, 1.05, k), (a, 1.05, k)], (0, 0, 1), .06), ([(a, .40, k), (b, .40, k), (b, .40, FZ - .3), (a, .40, FZ - .3)], (0, 1, 0), .10),
                    ([(a, .38, k), (a, .38, FZ - .3), (a, 1.05, FZ - .3), (a, 1.05, k)], (1, 0, 0), .06), ([(b, .38, k), (b, .38, FZ - .3), (b, 1.05, FZ - .3), (b, 1.05, k)], (-1, 0, 0), .06),
                    ([(a, 1.03, k), (b, 1.03, k), (b, 1.03, FZ - .3), (a, 1.03, FZ - .3)], (0, -1, 0), .04)):
        m.face(q, n, "rock", int(np.argmax(np.abs(n))) + 1, seed=(0, 0, 0), occ=o, salt=0)
    for c, s, t in COALS:
        F = hull_box((s, s * .8, s))
        for _ in range(2):
            F = clip(F, unit(r.normal(0, 1, 3)), s * .42, 1)
        put_faces(m, F, c, t, layers=("rock", "rock", "rock"), floor=.40, occs=(.22, .30, .2), low=0, salt=0)
    # 台の上の面と、煙を集める覆い
    P = top(FH)
    for x0, x1 in ((FX - HW, FX + .08), (FX + .08, FX + HW)):
        m.stone(P, [(x0 - .03, -1), (x1 + .03 * (x1 > FX + .1), -1), (x1 + .03 * (x1 > FX + .1), FZ + .05), (x0 - .03, FZ + .05)], .05, [0, -.03, -.03, -.03], .03, skip=[0], tilt=.004)
    lo, hi = [(-.62, -1), (-.62, -.06), (.62, -.06), (.62, -1)], [(-.30, -1), (-.30, -.52), (.30, -.52), (.30, -1)]
    lift = lambda q, y: [(FX + x, y, z) for x, z in q]
    A, B, C = lift(lo, FH + .05), lift(lo, FH + .20), lift(hi, 1.98)
    D = lift(hi, 2.42)
    for lowr, up, lay, o in ((A, B, "iron", (.7, 1)), (B, C, "plaster", (1, .85)), (C, D, "plaster", (.85, .55))):
        for i in range(3):
            n = np.cross(np.subtract(lowr[i + 1], lowr[i]), np.subtract(up[i], lowr[i]))
            n = n if n @ (np.mean([lowr[i], lowr[i + 1]], 0) - (FX, 0, -.9)) * 1.0 > 0 else -n
            m.face([lowr[i], lowr[i + 1], up[i + 1], up[i]], n, lay, int(np.argmax(np.abs(n))) + 1 if lay == "plaster" else 0, seed=(FX, 1.5, 0),
                   uv=None if lay == "plaster" else [(i * .3, 0), (i * .3 + .3, 0), (i * .3 + .3, .04), (i * .3, .04)], occ=[o[0], o[0], o[1], o[1]])
    tube(m, [(FX - .66, FH + .20, -1), (FX - .65, FH + .20, -.03), (FX + .65, FH + .20, -.03), (FX + .66, FH + .20, -1)], .028, 4, "iron", up=(0, 1, 0), smooth=False, caps=(False, False))
    m.quad(top(2.42), FX - .30, FX + .30, -1, -.52, 0, "rock", occ=.05)
    bellows(m)


rng = np.random.default_rng(77)
COALS = [((FX + x, .40 + y, z), s, tuple(rng.uniform(-40, 40, 3))) for x, y, z, s in
         ((-.24, .04, -.12, .17), (-.05, .06, -.05, .19), (.17, .05, -.11, .18), (.02, .13, -.26, .20), (-.20, .11, -.32, .19), (.24, .11, -.33, .18), (.05, .03, .06, .11))]


def bellows(m):
    """ふいご。炉の右の壁ぎわで、綱を引くと畳む。"""
    x0, x1, z0, z1 = -.42, -.02, -.98, -.34
    y = .55
    for k, (ya, yb) in enumerate(((y, y + .04), (y + .32, y + .36))):
        bar(m, [(z0, yb), (z1 + .02, yb - (.10 if k else 0)), (z1 + .02, ya - (.10 if k else 0)), (z0, ya)], x0, x1, col=4 + k, closed=True)
    ys = [y + .04, y + .10, y + .16, y + .22, y + .32]
    for a, (p, q) in enumerate(zip(ys, ys[1:])):                              # 革の襞
        d0, d1 = (.0, -.05) if a % 2 == 0 else (-.05, .0)
        k = lambda yy: (yy - y) / .32 * .10
        for qd, n in (([(x0 - 0, p - k(p), z1 + d0), (x1, p - k(p), z1 + d0), (x1, q - k(q), z1 + d1), (x0, q - k(q), z1 + d1)], (0, d1 - d0 and np.sign(d0 - d1) * .7, 1)),
                      ([(x1 + d0, p, z0), (x1 + d0, p - k(p), z1 + d0), (x1 + d1, q - k(q), z1 + d1), (x1 + d1, q, z0)], (1, np.sign(d0 - d1) * .7, 0))):
            m.face(qd, n, "cloth", 0, uv=[(0, a * .1), (.1, a * .1), (.1, a * .1 + .02), (0, a * .1 + .02)], occ=[.75, .75, .45, .45] if a % 2 == 0 else [.45, .45, .75, .75])
    for x in (x0 + .05, x1 - .05):
        tube(m, [(x, 0, z1 - .10), (x, y, z1 - .10)], .03, 4, "plank", up=(0, 0, 1), smooth=False, caps=(False, False), plank=6)
    tube(m, [(x0 + .2, y + .30, z1), (x0 + .2, y + .9, z1 + .02)], .012, 3, "rope", caps=(False, False), along=1)
    tube(m, [(x0, y + .12, z0 + .22), (FX + HW - .03, .52, z0 + .30)], [(.06, .06), (.035, .035)], 6, "iron", up=(0, 1, 0), caps=(False, False))


def anvil(m):
    """船の錨を切った金床。幹の切り口が打つ面、反った爪が角 (−X)、切り口に鎖の輪 (+X)。"""
    x, y, z = ANVIL
    i0 = m.count
    lathe(m, [(.158, 0, .5), (.164, .03, .9), (.150, .26, 1), (.146, .50, 1, 1), (.0, .525, .7)], 12, "plank", turns=.4, tag=.2)
    for h in (.10, .43):
        lathe(m, [(.156, h - .025, .7, 1), (.170, h - .02, 1, 1), (.166, h + .02, 1, 1), (.150, h + .025, .7, 1)], 12, "iron", turns=.25)
    m.move((x, 0, z), (0, 0, 0), i0)
    for c, s in (((0, .545, 0), (.200, .050, .160)), ((0, .600, 0), (.150, .090, .110)), ((.010, y - .034, 0), (.290, .068, .112))):
        m.block((x + c[0], c[1], z), s, "iron", .012, jitter=.0, bottom=True, tag=.1)
    tube(m, [(x + a, y + b, z) for a, b in ((-.125, -.036), (-.190, -.030), (-.262, -.010), (-.318, .032), (-.345, .078))], [(.036, .044), (.034, .042), (.030, .038), (.022, .030), (.004, .006)], 8, "iron", up=(0, 0, 1), caps=(False, True))
    hoop(m, (x + .156, y - .040, z), (.036, .036), .009, 8, 4, "iron", axis=(1, 0, 0))


HAND = [(.115, 0), (.118, .02), (.092, .045), (.075, .13), (.060, .18), (.030, .205), (0, .212)]


def hand_bell(m, x, y, z, k, turn=(0, 0, 0), handle=True, mend=None, cut=False):
    """直した手鐘。継ぎ目が白い。mend = 継ぎ目の向き (度)。"""
    i0 = m.count
    prof = [(r * k, h * k, 1 if i else .6, i in (1, 2)) for i, (r, h) in enumerate(HAND)]
    n = 9
    lathe(m, prof, n, "brass", turns=.3, tag=m.rng.uniform(-.3, .3), skip=(lambda i, j: i in (0, 1) and j < 3) if cut else None)
    lathe(m, [(.112 * k, .004, .3), (.07 * k, .13 * k, .1), (0, .17 * k, .05)], n, "brass", inside=True, turns=.3, skip=(lambda i, j: i in (0, 1) and j < 1) if cut else None)
    if handle:
        tube(m, [(0, .20 * k, 0), (0, .25 * k, 0), (0, .36 * k, 0)], [(.014 * k, .014 * k), (.024 * k, .024 * k), (.018 * k, .018 * k)], 5, "plank", up=(0, 0, 1), caps=(False, True), plank=int(k * 30) % 14)
    if mend is not None:
        a = np.radians(mend)
        way = [(a + .05, .03), (a - .05, .08), (a + .06, .13), (a, .17)]
        P = [(np.interp(h, [q[1] for q in HAND], [q[0] for q in HAND]) * k + .001, h * k, t) for t, h in way]
        tube(m, [(r * np.sin(t), h, r * np.cos(t)) for r, h, t in P], .007 * k, 3, "salt", up=(0, 0, 1), caps=(False, False), salt=1.0)
    m.move((x, y, z), turn, i0)


def tag_(m, x, y, z, turn):
    """持ち主の札。"""
    c, s = np.cos(np.radians(turn)), np.sin(np.radians(turn))
    q = [(x + a * c, y + b, z + a * s) for a, b in ((-.035, 0), (.035, 0), (.035, .075), (-.035, .075))]
    for k in (1, -1):
        m.face(q, (-s * k, .1, c * k), "plank", 0, uv=[(.31, 0), (.33, 0), (.33, .02), (.31, .02)], salt=.7)


def shelf(m, v):
    """舟の腰板で作った棚と、道具掛け。"""
    a, b = SHELF_X
    for i, x in enumerate((a, b)):
        bar(m, [(x - .03, -.98), (x - .03, -.60), (x - .015, -.58), (x + .015, -.58), (x + .03, -.60), (x + .03, -.98)], 0, 2.05 - .10 * i, 1, col=2 + i * 5, caps=(False, True))
    for i, y in enumerate(SHELF_Y):
        tilt = (.0, .012, -.016)[i]
        bar(m, [(-.98, y), (-.57, y), (-.55, y - .02), (-.55, y - .05), (-.98, y - .05)], a + .03, b - .03, col=8 + i, caps=(False, False))
    m.quad(Plane((0, 0, -.985), (1, 0, 0), (0, 1, 0), (0, 0, 1), 3), a, b, .30, 1.80, 0, "plank", occ=.35)
    z = -.76
    y1, y2, y0 = SHELF_Y[1], SHELF_Y[2], SHELF_Y[0]
    if v == 0:                                                              # 粉屋・夜回り・籠売り・水門の兵・染物屋。左から並ぶ。まだ来ない
        for i, (x, k, t, mend, h) in enumerate(((.32, .95, 12, 20, True), (.62, 1.18, -8, None, True), (.93, .82, 5, None, True), (1.24, 1.30, -14, -25, True), (1.60, 1.02, 9, 12, True))):
            hand_bell(m, x, y1, z + .02 * (i % 2), k, (0, t, 0), h, mend)
            tag_(m, x + .11, y1 + .004, z + .17, 14 * (i - 2))
        hand_bell(m, .52, y0 + .10, z, 1.45, (0, 20, 104), False, None, True)      # 直しかけの 1 つ。胴が切れている
    else:
        hand_bell(m, .48, y1, z, 1.05, (0, 12, 0), True, 15)
        hand_bell(m, 1.30, y1 + .09, z, 1.35, (0, -30, 100), False, None, True)
        tag_(m, .60, y1 + .004, z + .15, -10)
    # 上の段: 鋳型と壺。下の段: 先を斜めに打った鉄の楔 (城の注文の、打ち損じ)
    for x, r, h in ((.36, .10, .20), (.62, .075, .15)) + (((1.55, .12, .16),) if v == 0 else ()):
        i0 = m.count
        lathe(m, [(r * .7, 0, .6), (r, h * .5, .9), (r * .8, h, 1, 1), (r * .6, h, .7, 1), (r * .5, h * .4, .15)], 7, "iron" if r > .11 else "plaster", turns=.25, tag=.2)
        m.move((x, y2, z), (0, 0, 0), i0)
    if v == 0:
        x, y = 1.35, y0 + .055
        P = [(-.42, -.05), (.30, -.05), (.44, .05), (-.42, .05)]
        for s, q in ((1, P), (-1, P)):
            m.face([(x + u, y + s * .05, z + w) for u, w in q], (0, s, 0), "iron", 0, uv=[(u / 4, w / 4) for u, w in q], wear=.6)
        for (u0, w0), (u1, w1) in zip(P, P[1:] + P[:1]):
            m.face([(x + u0, y - .05, z + w0), (x + u1, y - .05, z + w1), (x + u1, y + .05, z + w1), (x + u0, y + .05, z + w0)], (w1 - w0, 0, u0 - u1), "iron", 0, uv=[(0, 0), (.1, 0), (.1, .03), (0, .03)])
    # 棚の横木に掛けた、やっとこと槌
    yy = SHELF_Y[0] + .43
    for i, x in enumerate((.95, 1.12, 1.45, 1.72) if v == 0 else (1.05, 1.60)):
        zz = -.53
        top_y = SHELF_Y[2] - .10
        if i % 2 == 0:
            for s in (-1, 1):
                tube(m, [(x + s * .012, top_y, zz), (x + s * .035, top_y - .20, zz), (x - s * .018, top_y - .30, zz), (x + s * .012, top_y - .40, zz)], .010, 4, "iron", up=(0, 0, 1), smooth=False)
        else:
            tube(m, [(x, top_y - .36, zz), (x, top_y, zz)], .014, 5, "plank", up=(0, 0, 1), plank=4)
            m.block((x, top_y - .02, zz), (.17, .065, .065), "iron", .012, jitter=.02, bottom=True)


def forge_set(v):
    m = Mesh(2000 + v, forge_shade)
    furnace(m)
    shelf(m, v)
    anvil(m)
    return m


def forge_ember():
    """熾火。消し炭の間からのぞく面と、炭の角。火を入れる時だけ見せる (材質 kit_glow を複製して、色を #FF8A3A に)。"""
    m = Mesh(2010)
    P = np.array([[(FX + x, .43 + .13 * np.exp(-((x * 2.6) ** 2)) * (1 - j * .22) + .02 * ((i + j) % 2), -.50 + .15 * j) for i, x in enumerate(np.linspace(-.36, .36, 6))] for j in range(4)])
    for j in range(3):
        for i in range(5):
            m.face([P[j + 1, i], P[j + 1, i + 1], P[j, i + 1], P[j, i]], (0, 1, .3), "rock", 0, uv=[(0, 0)] * 4)
    glow = {tuple(np.round(p, 4)): r for p, r in zip(P.reshape(-1, 3), np.random.default_rng(4).uniform(.25, 1.0, P.size // 3))}      # 点ごとにむらを付ける (平らな板に見えない)
    m.C = [np.array([(.95 - 1.7 * abs(p[0] - FX) - .5 * max(0, p[2] + .10)) * glow[tuple(np.round(p, 4))], 0, 0, 1]).clip(.06, 1) for p in m.P]
    return m
