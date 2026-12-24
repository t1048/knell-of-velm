"""共通の建物の部品: 床・壁・口・崩れた壁・ひびの壁 (art.md 8 章)。寸法と座標は kit.py の決まり。"""
import numpy as np

from kit import Mesh, Plane, back, bell, front, offset_line, side, top, unit

# --- 床 -------------------------------------------------------------------
GROOVE = -.030


def _floor_shade(p):
    return 1.0, .38, .28


def _floor_box(m, half):
    """目地の底と、床下 0.3 m までの側面。"""
    m.quad(top(), -half, half, -half, half, GROOVE - .004, "slab", occ=.25, salt=.1)
    for s in (1, -1):
        for pl in (side(s * half, s), front(half) if s > 0 else back(half)):
            m.quad(pl, -half, half, -.30, GROOVE, 0, "slab", occ=[.35, .35, .9, .9], salt=.6)


def floor_4(v):
    """敷石 10 枚 (うち 8 枚は隣へまたがる)。目地は格子の線を x・z = ±1 で直角に横切る。"""
    m = Mesh(100 + v, _floor_shade)
    c = [np.array([(-1.02, -.80), (.70, -1.18), (1.22, .84), (-.74, 1.10)]),
         np.array([(-.72, -1.24), (1.16, -.72), (.80, 1.20), (-1.24, .70)]),
         np.array([(-1.20, -1.08), (.84, -.70), (1.10, 1.22), (-.70, .78)])][v]
    split = [(.18, .46), (.55, .42), (.36, .62)][v]                  # 真ん中の石の割り方
    P, rim = top(), dict(rim=0.0, layer="slab", groove=GROOVE, bevel=.034)
    sg = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    for i, (sx, sz) in enumerate(sg):
        poly = [(2 * sx, 2 * sz), (1 * sx, 2 * sz), tuple(c[i]), (2 * sx, 1 * sz)]
        m.stone(P, poly, -.004, open_=(0, 3), seed=(2 * sx, 2 * sz), offsets=[0, 0, -.010, 0], chip={2: .09} if i == v else {}, **rim)
    for i in range(4):
        j = (i + 1) % 4
        a, b = np.array(sg[i], float), np.array(sg[j], float)
        mid = (a + b)                                                # 辺の中央 (±2, 0) か (0, ±2)
        ea, eb = mid + (a - b) / 2, mid + (b - a) / 2
        m.stone(P, [tuple(ea), tuple(eb), tuple(c[j]), tuple(c[i])], -.003, open_=(0,), seed=tuple(mid),
                offsets=[0, 0, -.006 * (i % 2), -.012 * ((i + v) % 2)], chip={2: .11} if i == (v + 2) % 4 else {}, **rim)
    k = v % 2                                                        # 真ん中は 2 枚
    a, b, d, e = c[k], c[(k + 1) % 4], c[(k + 2) % 4], c[(k + 3) % 4]
    p, q = a + (b - a) * (.5 + split[0] * .3), e + (d - e) * split[1]
    m.stone(P, [a, p, q, e], -.004, tilt=.006, chip={2: .12}, **{**rim, "rim": None})
    m.stone(P, [p, b, d, q], -.018, tilt=.005, chip={0: .08}, **{**rim, "rim": None})   # 1 枚だけ沈む
    _floor_box(m, 2)
    return m


def floor_2(v):
    """a = 敷く石、b = +Z の辺が段の先 (角を丸め、中央がすり減る)。"""
    m = Mesh(120 + v, _floor_shade)
    c = [(.16, -.12), (-.14, -.20)][v]
    P, rim = top(), dict(rim=0.0, layer="slab", groove=GROOVE, bevel=.034)
    if v == 0:
        for i, (sx, sz) in enumerate([(-1, -1), (1, -1), (1, 1), (-1, 1)]):
            m.stone(P, [(sx, sz), (0, sz), c, (sx, 0)], -.004, open_=(0, 3), seed=(sx, sz), offsets=[0, 0, -.004 * i, 0], chip={2: .10} if i == 1 else {}, **rim)
        _floor_box(m, 1)
        return m
    for sx in (-1, 1):
        m.stone(P, [(sx, -1), (0, -1), c, (sx, 0)], -.004, open_=(0, 3), seed=(sx, -1), offsets=[0, 0, -.006, 0], **rim)
        poly = [(sx, 0), c, (c[0] + .05, 1), (sx, 1)]
        m.stone(P, poly, -.004, open_=(3,), seed=(sx, 0), offsets=[0, -.004, -.018, 0], chip={2: .05} if sx > 0 else {},
                **{**rim, "groove": [GROOVE, GROOVE, -.045, -.045]})
    _floor_box(m, 1)
    return m


# --- 壁 -------------------------------------------------------------------
COURSE = [0, .75, 1.35, 1.90, 2.50, 3.0]            # 段の高さ。全部の壁で同じ
FACE = [.250, .206, .202, .198, .194]               # 段ごとの表の位置 (0.5 m の壁の半分)
OPEN = [False, True, False, True, False]            # 端の石が隣へまたがる段。またがる段には、途中に目地が 1 つ以上要る
PIT = .164                                          # 目地の底
INSET = .036
SKIRT = -.06                                        # 床との境を隠す分
UPPER = [3.0, 3.26, 4.20, 5.12, 6.0]                # wall_4h・arch_4 の 3 m より上 (1 段目は帯)
UPPER_FACE = [.246, .192, .188, .184]
UPPER_OPEN = [True, False, True, False]


def wall_shade(p):
    y = p[1]
    ledge = .55 if .70 < y < .80 else 0                    # 裾の石の上の段に、塩の白い線が残る
    return .78 + .22 * min(1, max(0, y) / .7), max(.15, 1 - y / 1.6), .24 + .12 * min(1, y / 3) + ledge


def courses(m, plane, x0, x1, joints, extra=0.0, ys=COURSE, face=FACE, opened=OPEN, tops=None, chips=(), base=0, seed0=0.0, pit=PIT, ends=(True, True)):
    """壁の片面。joints[k] = k 段目の途中の目地の x。extra = 壁の厚みの増し分 (半分)。tops = 上の辺の高さを返す関数。"""
    for k in range(len(ys) - 1):
        ya, yb, d, g = ys[k] if k or base else SKIRT, ys[k + 1], face[k] + extra, pit + extra
        xs = [x0] + sorted(joints[k]) + [x1]
        lean = [0] + [m.rng.uniform(-.035, .035) for _ in joints[k]] + [0]
        for i in range(len(xs) - 1):
            a, b = xs[i], xs[i + 1]
            last = k == len(ys) - 2 and tops
            poly = [(a - lean[i], ya), (b - lean[i + 1], ya), (b + lean[i + 1], tops(b) if last else yb), (a + lean[i], tops(a) if last else yb)]
            op, skip = [], []
            if k == 0 and not base:
                skip.append(0)
            if i == 0 and opened[k] and ends[0]:
                op.append(3)
            if i == len(xs) - 2 and opened[k] and ends[1]:
                op.append(1)
            yc = (ya + yb) / 2
            s = (x0 if 3 in op and 1 not in op else (x1 if 1 in op and 3 not in op else (a + b) / 2), yc)
            push = 0 if op else m.rng.uniform(-.016, .022)
            chip = {c: z for (kk, ii, c), z in dict(chips).items() if kk == k and ii == i}
            if 3 in op or 1 in op:                                    # またぐ辺の角の高さは固定。端の面取りは RIM
                m.stone(plane, poly, d, g, .034, open_=op, rim=d, skip=skip, seed=s, tilt=.005, chip=chip)
            else:
                m.stone(plane, poly, d + push, g, .034, skip=skip, seed=s, tilt=.008, chip=chip)


def core(m, x0, x1, y1, extra=0.0, sides=(1, -1)):
    """目地の底の面。石の間から向こうが透けないようにする。"""
    for s in sides:
        m.quad(front() if s > 0 else back(), x0, x1, SKIRT, y1, PIT - .008 + extra, occ=.22, salt=.2)


def ends(m, x0, x1, y1, extra=0.0, which=(0, 1)):
    """壁の端の面。段の出入りに合わせて 2 枚。面取りの奥に置く (境に置くと、縦の目地の溝の中に薄い板が見える)。"""
    for k in which:
        pl = side((x0 + INSET, x1 - INSET)[k], (-1, 1)[k])
        for a, b, d in ((SKIRT, .72, FACE[0]), (.72, y1, FACE[2] - .004)):
            m.quad(pl, -d - extra, d + extra, a, b, 0, occ=[.8, .8, 1, 1])


def cap(m, xs, tops, half=PIT):
    """壁の上の面。xs = 折れる所。"""
    P = top()
    for a, b in zip(xs, xs[1:]):
        pts = [(a, tops(a), -half), (b, tops(b), -half), (b, tops(b), half), (a, tops(a), half)]
        m.face(pts, unit((tops(a) - tops(b), b - a, 0)), "ashlar", 2, salt=.85, occ=.95)


def wave(points):
    """上の辺の高さ。points = [(x, 下がり m), ...]。端は 0。"""
    xs, ds = [p[0] for p in points], [p[1] for p in points]
    return lambda base: (lambda x: base - float(np.interp(x, xs, ds)))


W4 = [  # 表の目地, 裏の目地, 上の辺の下がり, 欠けた角
    dict(f=[[-.45], [-1.05, .95], [.25], [-.70, 1.15], [-.35]], b=[[], [.35], [-.4], [-1.0, .8], [-.35]], top=[(-2, 0), (-.35, .030), (2, 0)], chips={(3, 1, 1): .10}),
    dict(f=[[.70], [-.75, 1.20], [-.30], [-1.15, .60], [.55]], b=[[], [-.5], [.5], [-.7, 1.1], [.55]], top=[(-2, 0), (.55, .018), (2, 0)], chips={(1, 1, 2): .12}),
    dict(f=[[.10], [-1.20, .55], [.80], [-.40, .95], [-.75]], b=[[], [.2], [-.1], [-1.1, .5], [-.75]], top=[(-2, 0), (-.75, .036), (2, 0)], chips={(2, 1, 3): .12})]


def notch(m, x0, x1, base, top_y, j, extra=0.0):
    """上の段の石が 1 個抜けた所: 抜けた床と、両隣の石の横の面。"""
    h = PIT + extra
    P = top()
    m.face([P.p(j[0], -h, base), P.p(j[1], -h, base), P.p(j[1], h, base), P.p(j[0], h, base)], (0, 1, 0), "ashlar", 2, salt=.7, occ=[.7, .7, .7, .7])
    for x, s in ((j[0], 1), (j[1], -1)):
        m.quad(side(x, s), -h, h, base, top_y, 0, occ=[.6, .6, 1, 1], salt=.35)


def broken_top(m, x0, x1, ys, face, gap, extra=0.0):
    """上の段だけを、真ん中の石を抜いて作る。残りの石の、抜けた側の角は大きく欠ける。"""
    ya, yb = ys[-2], ys[-1]
    for pl in (front(), back()):
        for a, b, k in ((x0, gap[0], 2), (gap[1], x1, 3)):
            m.stone(pl, [(a, ya), (b, ya), (b, yb), (a, yb)], face[-1] + extra, PIT + extra, .034, chip={k: .16}, tilt=.006)
        for a, b in ((x0, gap[0]), (gap[1], x1)):
            m.quad(pl, a, b, ya - .1, yb - .05, PIT - .008 + extra, occ=.22)
    cap(m, [x0, gap[0]], lambda x: yb, PIT + extra)
    cap(m, [gap[1], x1], lambda x: yb, PIT + extra)
    notch(m, x0, x1, ya, yb, gap, extra)


def wall_4(v):
    if v == 3:                                       # d: 上の段の石が 1 個抜けた版。上が空の所だけに置く
        m, w = Mesh(203, wall_shade), W4[0]
        for pl, j in ((front(), [[.40], [-.95, 1.10], [-.15], [.85]]), (back(), [[], [.45], [.3], [-.9]])):
            courses(m, pl, -2, 2, j, ys=COURSE[:5], chips={(3, 1, 2): .15} if pl.n[2] > 0 else {})
        broken_top(m, -2, 2, COURSE, FACE, (-.72, .66))
        core(m, -2, 2, 2.46)
        ends(m, -2, 2, 3.0)
        return m
    m, w = Mesh(200 + v, wall_shade), W4[v]
    tops = wave(w["top"])(3.0)
    courses(m, front(), -2, 2, w["f"], tops=tops, chips=w["chips"])
    courses(m, back(), -2, 2, w["b"][:4] + [w["f"][4]], tops=tops)
    core(m, -2, 2, 2.95)
    ends(m, -2, 2, 3.0)
    cap(m, [-2, w["f"][4][0], 2], tops)
    return m


def wall_2(v):
    """端の石が出入りする。角と、4 m に合わない所に使う。"""
    m = Mesh(220 + v, wall_shade)
    f = [[[], [-.15], [], [.25], []], [[], [.30], [], [-.20], []]][v]
    b = [[[], [.25], [], [-.30], []], [[], [-.25], [], [.15], []]][v]
    tops = wave([(-1, 0), (0, .02), (1, 0)])(3.0)
    courses(m, front(), -1, 1, f, tops=tops, chips={(2, 0, 1 + v): .11, (4, 0, 2 + v): .13})
    courses(m, back(), -1, 1, b, tops=tops)
    core(m, -1, 1, 2.95)
    ends(m, -1, 1, 3.0)
    cap(m, [-1, 1], tops)
    return m


def belt(m, plane, x0, x1, extra):
    """3 m の高さの波形の帯。下の縁が波打つ。"""
    n = 3 * int(round(x1 - x0)) // 2
    xs = np.linspace(x0, x1, n + 1)
    low = [3.0 + (.075 if i % 2 else 0) for i in range(n + 1)]              # n は偶数。端はどの壁とも同じ高さ
    d, g = UPPER_FACE[0] + extra, PIT + extra
    for i in range(n):
        a, b = xs[i], xs[i + 1]
        lo, hi = [(a, low[i]), (b, low[i + 1])], 3.20
        pts = [plane.p(*lo[0], d), plane.p(*lo[1], d), plane.p(b, hi, d), plane.p(a, hi, d)]
        m.face(pts, plane.n, "ashlar", 3, seed=(0, 3.125, 0), occ=[.85, .85, 1, 1], salt=.5)
        pts = [plane.p(*lo[0], d), plane.p(*lo[1], d), plane.p(b, low[i + 1] - .02, g), plane.p(a, low[i] - .02, g)]
        m.face(pts, plane.n * .3 + np.array([0, -1, 0]), "ashlar", 3, seed=(0, 3.125, 0), occ=[.7, .7, .3, .3])
    pts = [plane.p(x0, 3.20, d), plane.p(x1, 3.20, d), plane.p(x1, 3.26, g), plane.p(x0, 3.26, g)]
    m.face(pts, plane.n * .5 + np.array([0, .9, 0]), "ashlar", 3, seed=(0, 3.125, 0), occ=[1, 1, .6, .6], salt=.9, wear=[.6, .6, 0, 0])


def wall_4h(v):
    m, e = Mesh(240 + v, wall_shade), .05
    broken = v == 2                                  # c: 上の段の石が 1 個抜けた版。上が空の所だけに置く
    v = v % 2
    thin = lambda rows: [r[:1] for r in rows] if broken else rows
    w = [dict(f=[[], [-.85, 1.05], [.35], [-.55, 1.20], [-.20]], b=[[], [.40], [-.45], [.70], []], u=[[-1.10, .75], [.40], [-.75]], ub=[[.30], [], [-.75]]),
         dict(f=[[], [-1.15, .65], [-.40], [-.90, .85], [.45]], b=[[], [-.35], [.50], [-.60], []], u=[[-.60, 1.15], [-.35], [.60]], ub=[[-.45], [], [.60]])][v]
    tops = wave([(-2, 0), (w["u"][2][0], .035), (2, 0)])(6.0)
    for pl, j, u in ((front(), thin(w["f"]), w["u"]), (back(), w["b"], w["ub"])):
        courses(m, pl, -2, 2, j, extra=e, chips={(1, 1, 2): .12, (3, 1, 0): .10} if pl.n[2] > 0 else {})
        belt(m, pl, -2, 2, e)
        # 上の 3 段: またがない・またがる・またがない の順で、下と目地がそろわない
        k = 4 if broken else 5
        courses(m, pl, -2, 2, u, extra=e, ys=UPPER[1:k], face=UPPER_FACE[1:], opened=[True, False, False], tops=None if broken else tops, base=1)
    core(m, -2, 2, 5.08 if broken else 5.95, e)
    ends(m, -2, 2, 6.0, e)
    if broken:
        broken_top(m, -2, 2, UPPER, UPPER_FACE, (-.35, 1.05), e)
        return m
    cap(m, [-2, w["u"][2][0], 2], tops, PIT + e)
    return m


# --- 口のある壁 --------------------------------------------------------------
def ring(m, plane, line, wide, depth, pit, inner=True, offsets=None, layer="ashlar", bevel=.026, chips=()):
    """口の縁の石。line の 1 区間 = 1 個。wide = 石ごとの外への長さ。"""
    n = len(line) - 1
    for i in range(n):
        o = offset_line(line, wide[i % len(wide)])
        poly = [line[i], line[i + 1], o[i + 1], o[i]]
        d = depth + (0 if offsets is None else offsets[i % len(offsets)])
        skip = [] if inner else [0]
        if i == 0:
            skip = skip + [3]                                            # 床に接する辺
        if i == n - 1:
            skip = skip + [1]
        m.stone(plane, poly, d, [d - .012 if inner else d, d - .012 if inner else d, pit, pit], bevel, layer=layer, skip=skip, tilt=.004, chip={2: .07} if i in chips else {}, dark=.45)


def reveal(m, line, dz, layer="ashlar", occ=.8, tags=True, inset=0.0):
    """口の内側の面 (通り抜けるときに横に見える)。"""
    c = np.array([0, line[:, 1].max() * .45])
    run = 0.0
    for i in range(len(line) - 1):
        a, b = line[i], line[i + 1]
        t = unit(b - a)
        nn = np.array([t[1], -t[0]])
        if nn @ (c - (a + b) / 2) < 0:
            nn = -nn
        a, b = a + nn * inset, b + nn * inset
        l = np.linalg.norm(b - a)
        pts = [(a[0], a[1], dz), (b[0], b[1], dz), (b[0], b[1], -dz), (a[0], a[1], -dz)]
        uv = [(run / 4, dz / 4), ((run + l) / 4, dz / 4), ((run + l) / 4, -dz / 4), (run / 4, -dz / 4)]
        o = [occ * (.6 + .4 * min(1, p[1] / .6)) for p in pts]
        m.face(pts, (nn[0], nn[1], 0), layer, 0, uv=np.array(uv) + (i * .37 % 1, i * .61 % 1), occ=o, tag=((i * 17) % 51 - 25) / 64 if tags else 0, wet=max(.1, .9 - a[1] / 2))
        run += l


def mouth_half(line, y):
    """高さ y での口の半分の幅。"""
    left = line[line[:, 0] <= 1e-6]
    return float(np.interp(y, left[:, 1], -left[:, 0]))


def flanks(m, plane, x1, line, ys, face, opened, extra, pit, under, base=0, lap=.10):
    """口の両脇の石。内側の端は縁の石の下に隠れる。"""
    for k in range(len(ys) - 1):
        ya, yb = ys[k] if k or base else SKIRT, ys[k + 1]
        if ya >= under:
            continue
        a0, a1 = mouth_half(line, max(ya, 0)) + lap, mouth_half(line, min(yb, line[:, 1].max() - .02)) + lap
        for s in (-1, 1):
            poly = [(s * x1, ya), (s * a0, ya), (s * a1, yb), (s * x1, yb)]
            op, skip = ([3] if opened[k] else []), [1] + ([0] if k == 0 and not base else [])
            m.stone(plane, poly, face[k] + extra, pit + extra, .034, open_=op, rim=face[k] + extra, skip=skip, seed=(s * x1, (ya + yb) / 2) if op else None,
                    tilt=0 if op else .006, vary=.0 if op else .5)


MOUTH_2 = bell(1.0, 1.75, 2.6)
MOUTH_4 = bell(2.0, 2.95, 4.5, flare=.18)
BRASS_CLEAN = (.466, .478)                          # 層 brass の画像で、緑青が上から下まで通らない列 (u)


def boss(m, plane, a, b, r, d, g, layer="ashlar", n=6):
    """小さな輪の飾り: 六角の盛り上がり。"""
    t = np.arange(n) * 2 * np.pi / n + np.pi / n
    m.stone(plane, [(a + r * np.cos(x), b + r * np.sin(x)) for x in t], d, g, r * .28, layer=layer, tilt=0, vary=.1, dark=.6)


def arch_2(v):
    m = Mesh(260 + v, wall_shade)
    line = MOUTH_2
    wide = [[.36, .25], [.26, .34, .29]][v]
    for pl in (front(), back()):
        f = pl.n[2] > 0
        flanks(m, pl, 2, line, COURSE[:5], FACE, OPEN, 0, PIT, 2.5)
        m.stone(pl, [(-2, 2.465), (2, 2.465), (2, 3.0), (-2, 3.0)], FACE[4], PIT, .034, skip=[0], tilt=.004)     # 口の上は 1 本の長い石
        ring(m, pl, line, wide, .262, .182, inner=f, offsets=[0, .014, -.006], chips=(4,) if f else ())
        for s in (-1, 1):
            m.quad(pl, .98 if s > 0 else -2, 2 if s > 0 else -.98, SKIRT, 2.62, PIT - .008, occ=.22)
    boss(m, front(), 0, 2.79, .10, .305, .24)
    reveal(m, line, .250)
    ends(m, -2, 2, 3.0)
    cap(m, [-2, 2], lambda x: 3.0)
    return m


def arch_4(v):
    m, e = Mesh(280 + v, wall_shade), .15
    line = MOUTH_4
    o1 = bell(2.0 + .33, 2.95, 4.5 + .33, legs=2, dome=7, flare=.18)       # 外の輪は石の割りを変えて、目地をそろえない
    ys = COURSE + UPPER[1:]
    face, opened = FACE + UPPER_FACE, OPEN + [True, True, False, False]
    for pl in (front(), back()):
        f = pl.n[2] > 0
        flanks(m, pl, 3, line, COURSE, FACE, OPEN, e, PIT, 9, lap=.40)
        belt_side(m, pl, line, e)
        flanks(m, pl, 3, line, UPPER[1:3], UPPER_FACE[1:], [True], e, PIT, 9, base=1, lap=.36)
        for ya, yb, js, op, d in ((4.20, 5.12, [[-.9, 1.1], [-1.2, .7]][v] if f else [], False, UPPER_FACE[2]), (5.12, 6.0, [.35 - .8 * v] if f else [], False, UPPER_FACE[3])):
            xs = [-3] + js + [3]
            for a, b in zip(xs, xs[1:]):
                m.stone(pl, [(a, ya), (b, ya), (b, yb), (a, yb)], d + e + m.rng.uniform(-.01, .012), PIT + e, .036, tilt=.006, skip=[0] if ya < 5 else [], chip={2: .14} if f and a == -3 else {})
        ring(m, pl, o1, [[.36, .27], [.30, .38, .26]][v], .225 + e, PIT + e, inner=False, offsets=[0, .02, .008], bevel=.03)
        ring(m, pl, line, [.34], .285 + e, .21 + e, inner=True, offsets=[0, .008], bevel=.024)
        for s in (-1, 1):
            m.quad(pl, 1.98 if s > 0 else -3, 3 if s > 0 else -1.98, SKIRT, 4.3, PIT - .008 + e, occ=.22)
    boss(m, front(), 0, 4.86, .20, .30 + e, .20 + e)
    reveal(m, line, .273 + e)
    # 内側の真鍮の帯: 口の内側を細く 1 周する。幅 5 cm、石から 2 cm 浮く。
    # 模様は、緑青の筋が通らない列 BRASS_CLEAN を、口に沿って途切れずに貼る (区間ごとに貼ると、緑のまだらが汚れに見える)。明るさは石の日陰にそろえる
    band, run = offset_line(line, -.020), 0.0
    for i in range(len(band) - 1):
        a, b = band[i], band[i + 1]
        t = unit(b - a)
        nn = np.array([t[1], -t[0]])
        z, u0, u1 = .025, *BRASS_CLEAN
        v0, v1 = run / 4, (run + np.linalg.norm(b - a)) / 4
        run += np.linalg.norm(b - a)
        m.face([(*a, z), (*b, z), (*b, -z), (*a, -z)], (*nn, 0), "brass", 0, uv=[(u0, v0), (u0, v1), (u1, v1), (u1, v0)], occ=.42)
        for s in (1, -1):
            m.face([(*a, s * z), (*b, s * z), (*line[i + 1], s * (z + .006)), (*line[i], s * (z + .006))], (nn[0] * .3, nn[1] * .3, s), "brass", 0,
                   uv=[(u0, v0), (u0, v1), (u1, v1), (u1, v0)], occ=.15)
    ends(m, -3, 3, 6.0, e)
    cap(m, [-3, 3], lambda x: 6.0, PIT + e)
    return m


def belt_side(m, plane, line, e):
    """口の両脇に続く、3 m の高さの帯。"""
    for s in (-1, 1):
        a, b = 3 * s, s * (mouth_half(line, 3.0) + .40)
        d, g = UPPER_FACE[0] + e, PIT + e
        for y0, y1, d0, d1, o0, o1, ny in ((3.0, 3.20, d, d, .85, 1, 0), (3.20, 3.26, d, g, 1, .6, 1)):
            m.face([plane.p(a, y0, d0), plane.p(b, y0, d0), plane.p(b, y1, d1), plane.p(a, y1, d1)], plane.n + np.array([0, ny * 1.5, 0]), "ashlar", 3, seed=(0, 3.125, 0), occ=[o0, o0, o1, o1], salt=.6)


# --- 崩れた壁 ---------------------------------------------------------------
def wall_broken_4(v):
    """左 (−X) は壁へ、右 (+X) は高さ 1.35 m でつながる。石が 1 段ずつ階段状に残る。"""
    m = Mesh(300 + v, wall_shade)
    end = [[2, 2, 1.05, .30, -.65], [2, 2, .55, -.35, -.95], [2, 2, 1.30, -.60, -.85]][v]     # 段ごとの右端
    j = [[[-.4], [.45], [-.75], [], []], [[.5], [-.6], [-.35], [], []], [[-.1], [.8], [-.2], [], []]][v]
    tilt = [[0, 0, .22, -.10, .16], [0, 0, .12, .24, -.08], [0, 0, -.09, .18, .26]][v]
    for pl in (front(), back()):
        f = pl.n[2] > 0
        for k in range(5):
            ya, yb = COURSE[k] if k else SKIRT, COURSE[k + 1]
            xs = [-2] + (j[k] if f or k in (1, 2) else []) + [end[k]]
            for i in range(len(xs) - 1):
                a, b = xs[i], xs[i + 1]
                op = ([3] if i == 0 and OPEN[k] else []) + ([1] if b == 2 and OPEN[k] else [])
                broken = b == end[k] and b < 2
                poly = [(a, ya), (b, ya), (b - (tilt[k] if broken else 0), yb - (.05 if broken else 0)), (a, yb)]
                s = (-2 if 3 in op else (2 if 1 in op else (a + b) / 2), (ya + yb) / 2)
                if len(op) == 2:
                    s = (0, .25)
                m.stone(pl, poly, FACE[k], PIT, .036, open_=op, rim=FACE[k], skip=[0] if k == 0 else [], seed=s, tilt=.006, chip={2: .20} if broken else {}, vary=.8)
        m.quad(pl, -2, 2, SKIRT, 1.33, PIT - .008, occ=.22)
        for k in (2, 3, 4):                                                   # 段ごとの目地の底。上の段の下まで重ねる
            m.quad(pl, -2, min(end[k], end[k] - tilt[k]) - .06, COURSE[k] - .12, COURSE[k + 1] - .07, PIT - .008, occ=.22)
    for k in range(1, 5):                                                       # 段ごとに残った上の面と、折れた端
        x1, x0 = end[k], end[k + 1] if k < 4 else -2
        y = COURSE[k + 1]
        dip = .05 if x1 < 2 else 0
        m.face([(x0 - .12, y, -PIT), (x1 - tilt[k], y - dip, -PIT), (x1 - tilt[k], y - dip, PIT), (x0 - .12, y, PIT)], (0, 1, 0), "ashlar", 2, salt=.45, occ=[.55, 1, 1, .55])
        if x1 < 2:
            m.face([(x1, COURSE[k], -PIT), (x1 - tilt[k], y - dip, -PIT), (x1 - tilt[k], y - dip, PIT), (x1, COURSE[k], PIT)], (1, .1, 0), "ashlar", 1, occ=[.6, 1, 1, .6], salt=.4)
    ends(m, -2, 2, 3.0, which=(0,))
    pl = side(2 - INSET, 1)
    m.quad(pl, -FACE[0], FACE[0], SKIRT, .72, 0)
    m.quad(pl, -FACE[2] + .004, FACE[2] - .004, .72, 1.34, 0)
    spots = [[(1.30, .52, .50, .34, .42, 20), (.55, .60, .34, .26, .30, -35), (1.62, -.55, .55, .30, .40, 60)],
             [(1.05, .58, .56, .36, .40, -15), (1.70, .50, .32, .24, .34, 40), (.95, -.60, .50, .34, .38, 10)],
             [(1.55, .56, .46, .40, .44, 35), (.70, -.56, .58, .30, .40, -20), (1.50, -.58, .30, .24, .26, 70)]][v]
    for k in (1, 2):                                                             # 段の上に残った割れ石
        y, w = COURSE[k + 1], [.42, .26][k - 1]
        x = end[k + 1] + w * .75
        m.block((x, y + w * .20, m.rng.uniform(-.03, .03)), (w, w * .55, .27), bevel=.05, turn=(m.rng.uniform(-6, 6), m.rng.uniform(-30, 30), m.rng.uniform(-14, 14)), jitter=.14)
    for x, z, w, h, d, t in spots:
        m.block((x, h / 2 - .05, z), (w, h, d), bevel=.045, turn=(m.rng.uniform(-9, 9), t, m.rng.uniform(-12, 12)), jitter=.10)
    return m


# --- ひびの壁 ---------------------------------------------------------------
def _shards():
    """arch_2 の口をふさぐ壁を、下の中央から放射状に 10 個へ割る。返り値 = 多角形の並び。"""
    out = offset_line(MOUTH_2, .035)
    out[0, 1] = out[-1, 1] = 0
    c = np.array([.06, .10])
    ang = np.radians([180, 141, 106, 74, 36, 0])
    r = [.62, .98, 1.34, 1.18, .92, .60]

    def hit(a):
        d = np.array([np.cos(a), np.sin(a)])
        best = None
        for i in range(len(out) - 1):
            p, e = out[i], out[i + 1] - out[i]
            M = np.stack([d, -e], 1)
            if abs(np.linalg.det(M)) < 1e-9:
                continue
            t, s = np.linalg.solve(M, p - c)
            if t > 0 and -1e-9 <= s <= 1 + 1e-9:
                best = (c + d * t, i + s) if best is None or t > np.linalg.norm(best[0] - c) else best
        return best
    far = [(out[0], 0.0)] + [hit(a) for a in ang[1:-1]] + [(out[-1], len(out) - 1.0)]
    mid = [c + r[i] * np.array([np.cos(a), np.sin(a)]) for i, a in enumerate(ang)]
    mid[0], mid[-1] = np.array([mid[0][0], 0]), np.array([mid[-1][0], 0])
    c = np.array([c[0], 0.0])
    polys = []
    for i in range(5):
        polys.append([c, mid[i], mid[i + 1]])
        (p, sp), (q, sq) = far[i], far[i + 1]
        rim = [out[k] for k in range(int(np.floor(sp)) + 1, int(np.ceil(sq))) if sp + .15 < k < sq - .15 and min(np.linalg.norm(out[k] - p), np.linalg.norm(out[k] - q)) > .22]
        polys.append([mid[i], p, *rim, q, mid[i + 1]])
    return [np.array(p) for p in polys]


SHARD_Z = .155


def _crack_shade(p):
    return .75 + .25 * min(1, max(0, p[1]) / .6), max(.15, .9 - p[1] / 1.6), .45


def wall_crack_2(v):
    m = Mesh(320, _crack_shade)
    for i, poly in enumerate(_shards()):
        flat = [k for k in range(len(poly)) if poly[k][1] < 1e-6 and poly[(k + 1) % len(poly)][1] < 1e-6]
        for pl in (front(), back()):
            m.stone(pl, poly, SHARD_Z + (.012 if i % 3 == 0 else 0), SHARD_Z - .045, .020, skip=flat, tilt=.010, groove_salt=1.0, dark=.85, vary=.7)
    line = offset_line(MOUTH_2, .035)
    for pl in (front(), back()):                              # ひびの奥は塩
        pts = [pl.p(x, max(y, 0), SHARD_Z - .052) for x, y in line]
        for i in range(len(pts) // 2 - 1):                    # 裾が開いた輪郭は凸でないので、横の帯に分ける
            m.face([pts[i], pts[i + 1], pts[-2 - i], pts[-1 - i]], pl.n, "salt", 3, occ=.9, salt=1.0)
    return m


def crack_shard(i):
    """壊れた後の破片 i。原点は破片の中心。返り値 = (Mesh, 組んだときの中心の位置)。"""
    poly = _shards()[i]
    c = poly.mean(0)
    m = Mesh(340 + i, lambda p: (1, .3, .6))
    q = poly - c
    for s in (1, -1):
        pl = Plane((0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, s), 0)
        uv = lambda p: ((p[0] + c[0]) / 4 + i * .13, -(p[1] + c[1]) / 4)
        m.stone(pl, q, SHARD_Z, SHARD_Z - .03, .022, uv=uv, tag=(i * 5 - 24) / 64, skip=range(len(q)) if s < 0 else (), tilt=0 if s < 0 else .008, dark=.8)
    n = len(q)
    for k in range(n):
        a, b = q[k], q[(k + 1) % n]
        e = unit(b - a)
        nn = np.array([e[1], -e[0]])
        nn = nn if nn @ ((a + b) / 2) > 0 else -nn
        l = np.linalg.norm(b - a) / 4
        z0, z1 = -SHARD_Z, SHARD_Z - .03
        m.face([(*a, z0), (*b, z0), (*b, z1), (*a, z1)], (*nn, 0), "salt" if k % 2 else "ashlar", 0, uv=[(0, 0), (l, 0), (l, .07), (0, .07)], tag=.1, salt=.9)
    return m, np.array([c[0], c[1], 0])
