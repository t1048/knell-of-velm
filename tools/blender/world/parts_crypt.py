"""棺 coffin・納骨の棚 shelf_4・書見台と祭壇 lectern (art.md 8 章 区域 C)。

人の手の丁寧さは、どの棺にも紋と名があり、どの包みも綱で結ばれ、どの穴の下にも名があることで見せる。
棺の頭は −Z、足は +Z (区域 A の small_coffin と同じ)。
"""
import numpy as np

from kit import Mesh, bell, rot, unit
from parts_salt import lean, lit, prism
from shapes import lathe, tube
from slabs import bridge, earclip, mark, ribbon_flat

INK = (.020, .026, .030, 1)


def put(m, pts, n, layer="ashlar", seed=(0, 0, 0), **k):
    """模様をワールドの位置から貼る面。"""
    pts, n = [np.asarray(p, float) for p in pts], unit(n)
    m.face(pts, n, layer, int(np.argmax(np.abs(n))) + 1, seed=seed, **k)


def band(m, A, B, inward=False, **k):
    """2 つの輪 (同じ点の数) の間の面。輪の中心から外を向く。"""
    c = np.mean([*A, *B], 0)
    for i in range(len(A)):
        j = (i + 1) % len(A)
        q = [A[i], A[j], B[j], B[i]]
        n = np.cross(q[1] - q[0], q[2] - q[0]) + np.cross(q[2] - q[0], q[3] - q[0])
        d = np.mean(q, 0) - c
        n = n if n @ (d * (1, .0, 1) if abs(unit(n)[1]) < .75 else (0, 1, 0)) > 0 else -n
        put(m, q, -n if inward else n, **k)


# --- 棺 ------------------------------------------------------------------------
HALF = [(-1.08, .27), (-.80, .43), (-.30, .48), (.30, .40), (.78, .27), (1.09, .09)]        # (z, 幅の半分)。頭が広く、足は舳先のように細い
RIM = .62                                                 # 縁の高さ。ふたの厚みを足して 0.80


def coffin_line(k=1.0, inset=0.0):
    side = [(max(w * k - inset, .03), z * (1 - .035 * (1 - k) * 4) - np.sign(z) * inset * (abs(z) > 1)) for z, w in HALF]
    return side + [(-x, z) for x, z in side[::-1]]


def level(line, y):
    y = np.broadcast_to(y, len(line))
    return [np.array([x, h, z]) for (x, z), h in zip(line, y)]


def coffin_shade(p):
    y = p[1]
    return .60 + .40 * min(1, max(0, y) / .30), max(.1, .6 - y), .30 + .45 * max(0, 1 - y / .30)


def coffin(v):
    """棺の身。中は空の溝で、床は高さ 0.16 m。中身は fill_* を同じ場所に置く。b は足もとから塩が育つ。"""
    m = Mesh(4400 + v, coffin_shade)
    foot, waist, lip0, lip1, top = level(coffin_line(.80), -.02), level(coffin_line(.93), .50), level(coffin_line(1.0), .53), level(coffin_line(1.0), RIM - .02), level(coffin_line(.975), RIM)
    band(m, foot, waist, occ=1.0)
    band(m, waist, lip0, occ=.55)
    band(m, lip0, lip1, wear=.35)
    band(m, lip1, top, wear=1.0)
    inn = coffin_line(.975, .085)
    I1, I0 = level(inn, RIM), level(inn, .16)
    for i in range(len(top)):
        j = (i + 1) % len(top)
        put(m, [top[i], top[j], I1[j], I1[i]], (0, 1, 0), wear=.5)
        c = np.array([0, 0, 0]) - (I1[i] + I1[j]) / 2
        n = np.cross(I1[j] - I1[i], (0, 1, 0))
        put(m, [I1[i], I1[j], I0[j], I0[i]], n if n @ (c[0], 0, c[2]) > 0 else -n, occ=[.8, .8, .22, .22], salt=.2)
    put(m, I0, (0, 1, 0), occ=.25, salt=.3)
    for z, w in ((-.62, .98), (.52, .74)):                       # 担ぐ棒を通した、2 本の枕石
        m.block((0, .04, z), (w, .14, .24), bevel=.03, jitter=.03)
    if v:
        for x, z, az, t, l, r in ((.24, .92, 40, 28, .52, .075), (.06, 1.10, 5, 40, .40, .065), (.36, .66, 70, 34, .38, .06), (-.14, 1.08, 330, 46, .30, .05), (.44, .42, 85, 40, .26, .045)):
            prism(m, (x, -.05, z), lean(az, t), l, r, 5, root=.5)
    return m


def coffin_marks(v):
    """両脇の波。舟の喫水線のように、頭から足まで続く。身の横の面にぴったり沿わせる。"""
    m = Mesh(4410)
    foot, waist = coffin_line(.80), coffin_line(.93)

    def on(i, y):                                               # 角 i の縦の稜の、高さ y の点
        t = (y + .02) / .52
        return np.array([foot[i][0] + (waist[i][0] - foot[i][0]) * t, y, foot[i][1] + (waist[i][1] - foot[i][1]) * t])
    n = len(foot)
    for s in (0, 1):
        for i, j in ((1, 2), (2, 3), (3, 4)):
            i, j = (i, j) if s == 0 else (n - 1 - i, n - 1 - j)
            out = unit((np.sign(foot[i][0]), 0, 0))
            at = lambda x, y, z: on(i, y) + (on(j, y) - on(i, y)) * x + out * .005
            mark(m, 2, at, (.04, .96, .24, .40, 0), (.02, .28, .98, .72), back=s == 0)
    return m


LID = .18


def coffin_lid(v):
    """ふた。原点は下の面の真ん中 (棺の縁 y 0.62 に置く)。a = 欠けのないふた、b = 肩の所で斜めに割れ、足の側が 2 cm 下がる。"""
    m = Mesh(4420 + v, lambda p: (1, .3, .42))
    low, edge, top = coffin_line(1.03), coffin_line(1.03), coffin_line(.80)
    crack = lambda p: 0.0 if v == 0 or p[1] < .16 + .35 * p[0] else -.022
    f = lambda line, y: [np.array([x, y + (crack((x, z)) if y else 0), z]) for x, z in line]
    A, B, C = f(low, 0.0), f(edge, .07), f(top, LID)
    band(m, A, B, wear=.3)
    band(m, B, C, wear=.5)
    put(m, C, (0, 1, 0), wear=.15)
    put(m, A, (0, -1, 0), occ=.45)
    return m


def coffin_lid_marks(v):
    """頭に鐘の紋、胸に名、足へ波が 3 段。b は名が削られ、割れ目が走る。"""
    m = Mesh(4430)
    y = LID + .006
    at = lambda x, t, z: np.array([x, y - (.020 if v and t < -.16 - .35 * x else 0), -t])      # 板の上 = 足から頭へ
    mark(m, 0, at, (-.19, .19, .44, .86, 0), (.16, .02, .84, .92))
    mark(m, 15 if v else 6, at, (-.25, .25, .08, .40, 0), (.04, .12, .92, .66))
    for k, w in enumerate((.25, .20, .14)):
        if v and k == 0:                                     # 割れ目の通る所
            continue
        mark(m, 2, at, (-w, w, -.24 - .24 * k, -.06 - .24 * k, 0), (.02, .28, .98, .72))
    if v:
        i0 = m.count
        ribbon_flat(m, [(-.335, -.045), (-.17, -.09), (.04, -.17), (.20, -.21), (.305, -.275)], [.030, .022, .034, .024, .030], 0, INK)
        for i in range(i0, m.count):
            m.P[i] = np.array([m.P[i][0], y + .004, -m.P[i][1]])
            m.N[i] = np.array([0., 1, 0])
        m.T[:] = [t if np.cross(m.P[t[1]] - m.P[t[0]], m.P[t[2]] - m.P[t[0]])[1] > 0 else t[::-1] for t in m.T]
    return m


def sheet(m, xs, zs, fn, layer, occ, salt):
    """上を向く起伏のある面。fn(x, z) = 高さ。"""
    P = [[np.array([x, fn(x, z), z]) for x in row] for row, z in zip(xs, zs)]
    e = .02
    for j in range(len(P) - 1):
        for i in range(len(P[0]) - 1):
            q = [P[j][i], P[j][i + 1], P[j + 1][i + 1], P[j + 1][i]]
            ns = [(fn(p[0] - e, p[2]) - fn(p[0] + e, p[2]), 2 * e, fn(p[0], p[2] - e) - fn(p[0], p[2] + e)) for p in q]
            m.face(q, ns, layer, 0, uv=[(p[0] / 4, p[2] / 4) for p in q], occ=[occ(p) for p in q], salt=salt, wet=.1)


def half_at(z):
    zs, ws = zip(*HALF)
    return float(np.interp(z, zs, ws)) * .975 - .080


def fill_salt():
    """平らな塩。だれも寝た跡がない。"""
    m = Mesh(4440)
    m.face(level(coffin_line(.975, .080), .44), (0, 1, 0), "crystal", 0, uv=[(x / 4, z / 4) for x, z in coffin_line(.975, .080)], occ=.80, wet=.1)
    return m


def body(z):
    """包まれた人の、中心の線の高さ。頭・肩・腰・つま先。"""
    return float(np.interp(z, [-.98, -.86, -.70, -.55, -.38, 0, .40, .80, .90, 1.0], [.02, .20, .17, .20, .24, .19, .14, .13, .19, .02]))


def fill_wrap():
    """布でくるみ、綱で 3 か所を結んだ人。まわりは塩で埋めてある。"""
    m = Mesh(4441)
    zs = [-1.0, -.86, -.70, -.50, .10, .80, .99]
    wide = lambda z: float(np.interp(z, [-1, -.86, -.70, -.52, 0, .8, 1.0], [.05, .115, .10, .25, .20, .11, .06]))
    xs = [[-half_at(z), -wide(z), -wide(z) * .5, wide(z) * .5, wide(z), half_at(z)] for z in zs]
    top = lambda x, z: .30 + body(z) * max(0, 1 - (abs(x) / wide(z)) ** 2.4) ** .6 if abs(x) < wide(z) else .30
    for c0, c1, layer, salt in ((0, 1, "crystal", .5), (1, 4, "cloth", .66), (4, 5, "crystal", .5)):
        sheet(m, [r[c0:c1 + 1] for r in xs], zs, top, layer, lambda p: float(np.clip(.42 + 2.6 * (p[1] - .30), .42, 1)), salt)
    for z in (-.70, -.20, .45):
        w = wide(z) * .94
        tube(m, [(x * w, top(x * w, z) + .010, z) for x in (-1, -.5, .5, 1)], .017, 3, "rope", caps=(False, False), along=1.0, salt=.2)
    return m


def fill_left():
    """起き上がった跡。塩に人の形のくぼみが残り、ほどけた布が縁に掛かる。"""
    m = Mesh(4442)
    zs = [-1.0, -.86, -.66, -.48, -.10, .35, .75, 1.0]
    wide = lambda z: float(np.interp(z, [-1, -.86, -.70, -.50, 0, .8, 1.0], [.05, .13, .13, .27, .22, .13, .05]))
    low = lambda x, z: .40 - (.6 * body(z) + .06) * max(0, 1 - (abs(x) / wide(z)) ** 2.2) if abs(x) < wide(z) else .40
    xs = [[-half_at(z), -wide(z), -wide(z) * .5, wide(z) * .5, wide(z), half_at(z)] for z in zs]
    sheet(m, xs, zs, low, "crystal", lambda p: float(np.clip(.85 - 2.2 * (.40 - p[1]), .36, .85)), .5)
    P = [[np.array([x, y + .035 * ((i + j) % 2), z + .13 * i + .03 * (j % 2)]) for i in range(4)] for j, (x, y, z) in enumerate(((.10, .42, -.42), (.30, .50, -.40), (.47, .665, -.36), (.56, .50, -.34), (.55, .26, -.30)))]
    for j in range(4):                                         # 縁から外へ垂れた布
        for i in range(3):
            q = [P[j][i], P[j][i + 1], P[j + 1][i + 1], P[j + 1][i]]
            n = np.cross(q[1] - q[0], q[2] - q[0])
            n = n if n @ (.5, 1, 0) > 0 else -n
            m.face(q, n, "cloth", 0, uv=[(p[2] / 4, (p[0] - p[1]) / 4) for p in q], occ=[.75, 1, 1, .75] if i % 2 else [1, .75, .75, 1], salt=.62)
    return m


# --- 納骨の棚 -------------------------------------------------------------------
ROWS = [.12, 1.03, 1.94, 2.85]                              # 段の境。3 つの形で同じ (並べたとき、段の線が通る)
COLS = [[-2, -1.03, -.02, 1.01, 2], [-2, -.97, .03, .98, 2], [-2, -1.00, -.04, .96, 2]]
FACE, DEEP = .38, -.30                                    # 表の面と、穴の奥
# 上の段から。w = 布の包み、s = 塩で埋まる、. = 空。どれも 4 つずつ
HOLD = [["w.sw", ".ws.", "ss.w"], ["s.w.", "ws.w", ".wss"], [".ws.", "s.sw", "w.ws"]]


def shelf_shade(p):
    return 1.0, .30, .28 + .40 * max(0, 1 - p[1] / .8)


def shelf_4(v):
    """3 段 4 列の深い棚。口は鐘の輪郭。+Z が表、原点は床の真ん中 (奥行き 0.8 m)。"""
    m = Mesh(4500 + v, shelf_shade)
    g = m.rng
    for r in range(3):
        for c in range(4):
            x0, x1, y0, y1 = COLS[v][c], COLS[v][c + 1], ROWS[r], ROWS[r + 1]
            cx, jut = (x0 + x1) / 2, g.uniform(-.018, .012)       # 石ごとの出入り
            seed, b = (cx, (y0 + y1) / 2, FACE), .022
            hole = bell((x1 - x0) / 2 - .135, .36, .66 + g.uniform(-.015, .015), 1, 5, .035) + (cx, y0 + .145)
            box = np.array([(x0 + b, y0 + b), (x1 - b, y0 + b), (x1 - b, y1 - b), (x0 + b, y1 - b)])
            ring = bridge(box, hole)
            z = FACE + jut
            for t in earclip(ring):
                put(m, [(*ring[i], z) for i in t], (0, 0, 1), seed=seed)
            out = np.array([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])
            for i in range(4):
                j = (i + 1) % 4
                e = unit(box[j] - box[i])
                put(m, [(*box[i], z), (*box[j], z), (*out[j], z - .045), (*out[i], z - .045)], (e[1] * .7, -e[0] * .7, .7), seed=seed, occ=[1, 1, .3, .3], wear=[1, 1, 0, 0])
            mid = hole.mean(0)
            for i in range(len(hole)):                            # 穴の内側。奥ほど暗い
                p, q = hole[i], hole[(i + 1) % len(hole)]
                put(m, [(*p, z), (*q, z), (*q, DEEP), (*p, DEEP)], (*(mid - (p + q) / 2), 0), seed=seed, occ=[.85, .85, .16, .16], wear=[.9, .9, 0, 0], salt=[.6, .6, .1, .1] if i == len(hole) - 1 else .15)
            kind = HOLD[2 - r][v][c]
            put(m, [(*p, DEEP) for p in hole], (0, 0, 1), seed=seed, occ=.13, salt=.1)
            if kind == "w":
                bundle_bones(m, cx, y0 + .145, (x1 - x0) / 2 - .16)
            elif kind == "s":
                spill(m, hole, z, y0 + .145, cx)
    for y0, y1, z in ((-.02, ROWS[0], .40), (ROWS[3], 3.0, .40)):      # 台と笠
        put(m, [(-2, y0, z), (2, y0, z), (2, y1 - .03, z), (-2, y1 - .03, z)], (0, 0, 1), seed=(0, y0, z), wear=.1)
        put(m, [(-2, y1 - .03, z), (2, y1 - .03, z), (2, y1, z - .05), (-2, y1, z - .05)], (0, .7, .7), seed=(0, y0, z), wear=.9)
    put(m, [(-2, ROWS[3], .40), (2, ROWS[3], .40), (2, ROWS[3], .32), (-2, ROWS[3], .32)], (0, -1, 0), occ=.35)
    put(m, [(-2, 3.0, .35), (2, 3.0, .35), (2, 3.0, -.4), (-2, 3.0, -.4)], (0, 1, 0), seed=(0, 3, 0))
    for s in (-1, 1):
        put(m, [(s * 1.995, -.02, .36), (s * 1.995, -.02, -.4), (s * 1.995, 3.0, -.4), (s * 1.995, 3.0, .36)], (s, 0, 0), seed=(s * 2, 1.5, 0))
    return m


def bundle_bones(m, x, y, half):
    """布でくるんで綱で結んだ、骨の包み。結び目が手前を向く物と、横に寝かせた物。"""
    g, i0 = m.rng, m.count
    side = g.random() < .5
    if side:
        fat, deep, turn, z = g.uniform(.17, .21), g.uniform(.19, .22), rot(0, 90 + g.uniform(-7, 7), 0), .12
        prof = [(.10, half * .97, .9), (.72, half * .72, 1), (1.0, half * .16, 1, 1), (.88, half * .04, .40, 1), (.70, half * -.74, 1), (0, half * -.96, .8)]
    else:
        fat, deep, turn, z = half * g.uniform(.80, .95), g.uniform(.19, .25), rot(0, g.uniform(-12, 12), 0), .02
        prof = [(.34, .33, 1, 1), (.13, .26, .35, 1), (.62, .19, .95), (1.0, .02, 1), (.92, -.36, .30)]
    lathe(m, prof, 6, "cloth", turns=.6, phase=g.uniform(0, .9), salt=.68, wet=.1, face=-1)
    R = rot(90, 0, 0)
    for i in range(i0, m.count):                                # 軸を寝かせ、つぶす
        p, n = R @ np.asarray(m.P[i], float), R @ np.asarray(m.N[i], float)
        n = turn @ unit((n[0] / fat, n[1] / deep, n[2]))
        m.P[i], m.N[i] = turn @ np.array([p[0] * fat, p[1] * deep, p[2]]) + (x, y + deep * .94, z), n
        m.C[i][0] = min(1, m.C[i][0] * (.30 + 1.05 * lit(n)))


def spill(m, hole, z, y, x):
    """穴を埋めた塩。奥が高く、手前へ流れて、名の彫られた縁の上へこぼれる。埋まり方は穴ごとに変わる。"""
    g = m.rng
    full = y + g.uniform(.34, .66)                               # 奥の塩の高さ
    a, b = [], []
    for p in hole:
        up = p[1] > y + .02
        h = min(p[1], full + g.uniform(-.05, .05))
        a.append(np.array([p[0], h, (-.20 if h < p[1] - .01 else -.02) if up else z + .035]) - (0, 0 if up else g.uniform(.05, .11), 0))
        b.append(np.array([x + (p[0] - x) * g.uniform(.45, .62), y + (max(0, h - y)) * g.uniform(.42, .60) if up else y + .05, .16 if up else z + .07]) + (0, 0, g.uniform(-.05, .05)))
    apex = np.array([x + g.uniform(-.08, .08), y + (full - y) * .42, .28])
    n = len(hole)
    for i in range(n):
        j = (i + 1) % n
        for q, o in (([a[i], a[j], b[j], b[i]], [.62, .62, 1, 1]), ([b[i], b[j], apex], [1, 1, 1])):
            k = np.cross(q[1] - q[0], q[2] - q[0])
            k = unit(k if k @ (0, .6, 1) > 0 else -k)
            m.face(q, k, "salt", 0, uv=[(p[0] / 4, -p[1] / 4) for p in q], occ=[w * (.25 + 1.0 * lit(k)) for w in o], salt=.5, wet=.1)


def shelf_4_marks(v):
    """穴の下の名。塩で埋まった穴の名は、隠れて見えない。"""
    m = Mesh(4510)
    at = lambda x, y, z: np.array([x, y, z])
    for r in range(3):
        for c in range(4):
            if HOLD[2 - r][v][c] == "s":
                continue
            cx = (COLS[v][c] + COLS[v][c + 1]) / 2
            line = (r * 5 + c * 3 + v) % 4 / 4 * .66                    # 碑文の画像の 1 行だけを使う
            mark(m, 5 + (r + c + v) % 2, at, (cx - .22, cx + .22, ROWS[r] + .045, ROWS[r] + .125, FACE + .016), (.06, .16 + line, .92, .16 + line + .15))
    return m


# --- 書見台と祭壇 ----------------------------------------------------------------
TILT, DESK = 24, (0, 1.10, .02)                             # 台板の傾き (手前の +Z が低い) と、真ん中


def slab(m, center, size, turn=(0, 0, 0), layer="ashlar", bevel=.025, **k):
    """面取りした板。模様は板に固定する。"""
    m.block(center, size, layer, bevel=bevel, turn=turn, jitter=.012, bottom=True, tag=0, **k)


def lectern(v):
    """a = 書見台 (細くくびれた脚)、b = 祭壇 (箱の脚)。読む人・祈る人は +Z の側に立つ。"""
    m = Mesh(4600 + v, lambda p: (.62 + .38 * min(1, max(0, p[1]) / .3), .3, .26 + .4 * max(0, 1 - p[1] / .5)))
    if v == 0:
        m.rings(8, [(.36, -.02, .7), (.36, .10, .9), (.30, .15, .9), (.17, .22, .7), (.095, .52, 1.0), (.085, .66, 1.0), (.12, .84, .9), (.21, 1.0, .5)], "ashlar")
        m.rings(8, [(.105, .60, .8), (.125, .615, 1), (.125, .655, 1), (.10, .67, .8)], "brass")
        slab(m, DESK, (1.02, .08, .62), (TILT, 0, 0))
        R = rot(TILT, 0, 0)
        slab(m, np.array(DESK) + R @ np.array([0, .062, .285]), (.94, .05, .035), (TILT, 0, 0), "brass", .010)      # 本を受ける縁
        return m
    for s in (-1, 1):                                          # 箱の脚
        slab(m, (s * .50, .52, 0), (.26, 1.04, .62), bevel=.03)
    slab(m, (0, .055, 0), (1.40, .15, .80), bevel=.035)
    slab(m, (0, .56, -.02), (.80, .94, .46), bevel=.02)          # 波を彫った正面の板
    slab(m, (0, 1.125, 0), (1.44, .15, .82), bevel=.035)
    slab(m, (0, 1.018, 0), (1.32, .055, .72), layer="brass", bevel=.012)
    return m


def lectern_marks(v):
    m = Mesh(4610)
    if v == 0:                                               # 脚の付け根に、鐘の紋
        mark(m, 2, lambda x, y, z: np.array([x, y, z]), (-.13, .13, .02, .09, .335), (.02, .28, .98, .72))
        return m
    z = .222
    for k, (y, w) in enumerate(((.24, .40), (.42, .40), (.60, .40))):      # 波 3 本ずつ 3 段。上へ行くほど静まる
        for s in (-1, 1):
            mark(m, 2, lambda x, y, z: np.array([x, y, z]), (min(0, s * .37), max(0, s * .37), y - .085, y + .085 - .03 * k, z), (.02, .28, .98, .72))
    mark(m, 0, lambda x, y, z: np.array([x, y, z]), (-.12, .12, .70, .97, z), (.16, .02, .84, .92))
    return m


def book():
    """書見台に開いた本。塩で固まり、頁が閉じない。"""
    m = Mesh(4620)
    R, c = rot(TILT, 0, 0), np.array(DESK) + rot(TILT, 0, 0) @ np.array([0, .042, .02])
    f = lambda x, y, z: c + R @ np.array([x, y, z])
    xs = [-.31, -.20, -.07, 0, .07, .20, .31]
    ys = [.030, .055, .062, .022, .058, .050, .026]
    for i in range(6):
        q = [f(xs[i], ys[i], -.20), f(xs[i + 1], ys[i + 1], -.20), f(xs[i + 1], ys[i + 1], .20), f(xs[i], ys[i], .20)]
        dark = lambda k: .55 if k == 3 else 1.0
        n = R @ unit((ys[i] - ys[i + 1], xs[i + 1] - xs[i], 0))
        m.face(q, n, "salted", 0, uv=[(p[0] / 4, p[2] / 4) for p in q], occ=[dark(i), dark(i + 1), dark(i + 1), dark(i)], wet=.1)
        for z in (-.20, .20):                                    # 頁の束の小口
            q = [f(xs[i], 0, z), f(xs[i + 1], 0, z), f(xs[i + 1], ys[i + 1], z), f(xs[i], ys[i], z)]
            m.face(q, R @ np.array([0, 0, np.sign(z)]), "plaster", 0, uv=[(p[0] / 4, p[1] / 4) for p in q], occ=.6, salt=.6)
    for s in (0, 6):
        q = [f(xs[s], 0, -.20), f(xs[s], 0, .20), f(xs[s], ys[s], .20), f(xs[s], ys[s], -.20)]
        m.face(q, R @ np.array([np.sign(xs[s]), 0, 0]), "plaster", 0, uv=[(p[2] / 4, p[1] / 4) for p in q], occ=.6, salt=.6)
    slab(m, c + R @ np.array([0, .004, 0]), (.68, .016, .45), (TILT, 0, 0), "cloth", .004)      # 表紙
    return m


def book_marks():
    m = Mesh(4630)
    R, c = rot(TILT, 0, 0), np.array(DESK) + rot(TILT, 0, 0) @ np.array([0, .042, .02])
    for k, (x0, x1, y0, y1) in enumerate(((-.20, -.07, .055, .062), (.07, .20, .058, .050))):
        at = lambda x, t, z: c + R @ np.array([x, y0 + (y1 - y0) * (x - x0) / (x1 - x0) + .003, -t])
        mark(m, 5 + k, at, (x0, x1, -.16, .16, 0), (.04, .14, .92, .84))
    return m
