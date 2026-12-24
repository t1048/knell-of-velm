"""墓標 2 種・杭・網の棚 (art.md 8 章 区域 A)。

この岸の墓には、鐘を下げる輪がある。鐘は王の命で割られ、今はどの輪も空。切れた綱だけが残る。
海の側 = +Z。墓標は、潮に土を掘られて海へ傾く。
"""
import numpy as np

from kit import Mesh, unit
from shapes import box_faces, clip, hoop, hull_box, lathe, put_faces, tube
from slabs import mark, ngon, plate, to_world


def grave_shade(p):
    y = p[1]
    return .62 + .38 * min(1, max(0, y) / .4), max(.2, 1 - y / 1.1), .26 + .42 * max(0, y / 1.5 - .55) + (.35 if y < .10 else 0)


def kerb(m, at, size, yaw, tag=.1):
    """墓の裾の石。半分埋まる。"""
    put_faces(m, box_faces(size, .04, m.rng, .10), at, (m.rng.uniform(-8, 8), yaw, m.rng.uniform(-7, 7)), floor=0.0, world=True)


def cord(m, path, r=.013, tag=.1):
    tube(m, path, r, 3, "rope", caps=(False, False), along=1.0, tag=tag, salt=.1)


# 輪郭は右下から反時計回り。土の中の辺は 0 番
SLABS = [
    # a: 肩の丸い鐘の形。左の肩が斜めに欠け、輪の穴に切れた綱が残る
    dict(line=[(-.41, -.12), (.42, -.12), (.385, .30), (.365, .78), (.315, 1.02), (.205, 1.20), (.05, 1.30), (-.075, 1.31), (-.17, 1.12), (-.265, 1.03), (-.375, .80), (-.385, .30)],
         hole=ngon(.055, 1.085, .068, 6, .3), broken=(7, 8, 9), thick=.17, turn=(7, 3, -2.5), at=(0, 0, 0)),
    # b: 幅広の石。胸の高さで折れ、輪のある上の半分は足元に落ちた
    dict(line=[(-.44, -.12), (.44, -.12), (.42, .40), (.385, .86), (.20, .74), (.02, .70), (-.16, .54), (-.415, .47)], hole=None, broken=(3, 4, 5, 6), thick=.20, turn=(5, -4, 3), at=(0, 0, -.06)),
    # c: 細く高い石。頂に、鐘を下げる大きな輪を彫り出してある。右の肩が欠ける
    dict(line=[(-.285, -.12), (.30, -.12), (.27, .55), (.26, .80), (.12, .93), (.115, 1.13), (.175, 1.24), (.16, 1.40), (.06, 1.49), (-.07, 1.49), (-.165, 1.40), (-.175, 1.24), (-.10, 1.12), (-.20, 1.03), (-.262, .80)],
         hole=ngon(-.002, 1.315, .092, 6, .2), broken=(3,), thick=.15, turn=(11, 2, 3.5), at=(0, 0, 0)),
]


def slab_at(v):
    """印を貼るための、板の上の点を返す関数 (形は捨てる)。"""
    q = SLABS[v]
    return plate(Mesh(0), q["line"], q["thick"], .02, None, q["at"], q["turn"], skip=(0,))


def grave_a(v):
    m = Mesh(1000 + v, grave_shade)
    q = SLABS[v]
    on = plate(m, q["line"], q["thick"], .026, q["hole"], q["at"], q["turn"], broken=q["broken"], skip=(0,))
    if v == 0:
        kerb(m, (-.12, .05, .20), (.62, .22, .20), 5)
        cord(m, [on(.04, 1.145, -.11), on(.045, 1.165, 0), on(.052, 1.13, .105), on(.075, .96, .118), on(.06, .80, .112)])
    elif v == 1:
        top = [(-.36, 0), (-.10, -.09), (.12, .06), (.34, .10), (.31, .32), (.17, .46), (-.12, .47), (-.31, .30)]
        plate(m, top, .19, .026, ngon(.03, .30, .07, 5, .3), (.16, .10, .43), (-74, 24, 0), broken=(0, 1, 2), low=lambda y: .8)
    else:
        kerb(m, (.10, .05, .17), (.52, .20, .20), -8)
    return m


def grave_a_marks(v):
    """彫り跡。鐘の印と読めない名。割れた石だけは、名が削られている。"""
    m = Mesh(1010)
    at, z = slab_at(v), SLABS[v]["thick"] / 2 + .004
    if v == 0:
        mark(m, 5, at, (-.25, .25, .30, .74, z), (.04, .14, .96, .82))
        mark(m, 2, at, (-.27, .27, .13, .25, z), (.02, .28, .98, .72))
    elif v == 1:
        mark(m, 15, at, (-.32, .30, .14, .52, z), (.05, .12, .95, .66))
    else:
        mark(m, 0, at, (-.19, .19, .46, .84, z), (.16, .02, .84, .92))
        mark(m, 6, at, (-.19, .19, .16, .42, z), (.04, .14, .92, .62))
    return m


# 伏せた鐘。口は土の中。肩の溝は、葬る夜に舟から引いた縄の跡
DOME = [(.500, -.12, .5, 0), (.470, .06, .6, 0), (.418, .36, 1, 0), (.378, .74, 1, 1), (.392, .765, 1, 1), (.372, .81, .9, 1), (.352, 1.05, 1, 1), (.318, 1.085, .45, 0), (.334, 1.13, .9, 1), (.292, 1.30, 1, 0), (.200, 1.425, 1, 0), (.0, 1.49, 1, 0)]


def grave_b(v):
    m = Mesh(1020 + v, grave_shade)
    r = m.rng
    jag = {}
    cut = [np.radians(215), np.radians(28)][v]

    def bend(t, rr, y):
        k = (round(t * 10 / (2 * np.pi)) % 10, round(y, 2))
        q = jag.setdefault(k, r.uniform(-1, 1))
        d = abs((t - cut + np.pi) % (2 * np.pi) - np.pi)
        if v == 1 and d < .75 and y > .60 and rr > .01:                # 肩が大きく割れ落ちた
            w = 1 - d / .95
            y2 = .60 + (y - .60) * (1 - .62 * w)
            rr = rr * (1 - .55 * w * min(1, (y - .60) / .35))
            y = y2
        rr = rr * (1 + .022 * q) if rr > .01 else 0
        return np.array([rr * np.sin(t), y, rr * np.cos(t)])
    lathe(m, DOME, 10, "ashlar", bend=bend, smooth=v == 0, phase=[0, cut - np.pi / 10 * 0][v])
    to_world(m, 0, 0, (0, .75, 0))
    if v == 0:
        i0, t0 = m.count, len(m.T)
        hoop(m, (0, 1.60, 0), (.118, .135), .040, 8, 4, "ashlar", axis=(.3, 0, 1))
        to_world(m, i0, t0, (0, 1.5, 0))
        a = np.radians(np.linspace(-20, 95, 4))                       # 溝に残った縄の切れ端
        cord(m, [(.345 * np.sin(x), 1.09, .345 * np.cos(x)) for x in a] + [(.40, .88, .02), (.415, .70, .05)], .018)
    else:
        a = np.radians((200, 160, 118, 80))                           # 輪は割れて、付け根だけ残る
        i0, t0 = m.count, len(m.T)
        tube(m, [(.12 * np.cos(x) - .02, 1.52 + .13 * np.sin(x), .02) for x in a], .040, 4, "ashlar")
        to_world(m, i0, t0, (0, 1.5, 0))
        for size, at, turn in (((.36, .24, .30), (.30, .09, .60), (14, 30, 22)), ((.20, .14, .16), (.02, .05, .70), (0, 70, 8))):
            F = clip(box_faces(size, .03, r, .12), (1, .5, .3), size[0] * .26)
            put_faces(m, F, at, turn, floor=0.0, world=True)
    m.move((0, 0, 0), [(5, 0, -4), (9, 0, 6)][v])
    return m


# --- 杭 ------------------------------------------------------------------------
def post_shade(p):
    y = p[1]
    return .55 + .45 * min(1, max(0, y) / .5), 1.0 if y < 1.25 else max(.25, 1.6 - y * .6), .85 if 1.18 < y < 1.42 else (.12 if y < 1.2 else .35)


def post_3(v):
    """上が斜めに切れた丸太。水際から下は貝が付いて太く、黒い。綱が 2 巻き。"""
    m = Mesh(1040 + v, post_shade)
    r = m.rng
    n, jag = 8, {}
    top_y = [2.86, 2.62][v]
    lean = [np.radians(40), np.radians(250)][v]

    def bend(t, rr, y):
        k = round(t * n / (2 * np.pi)) % n
        if y > 2.3:
            y = y + .17 * np.cos(t - lean) + (.05 * jag.setdefault(k, r.uniform(-1, 1)) if v else 0)
        return np.array([rr * np.sin(t) + .035 * (y / 3) ** 2, y, rr * np.cos(t)])
    shell = lambda t, rr, y: bend(t, rr * (1 + (.16 * jag.setdefault((round(t * 9), round(y, 2)), r.uniform(-.6, 1)) if y < 1.2 else 0)), y)
    lathe(m, [(.205, -.25, .4), (.200, .55, .8), (.192, 1.16, .8, 1), (.168, 1.24, 1), (.158, top_y, 1, 1)], n, "plank", bend=shell, turns=.30, smooth=False)
    cap = [bend(t, .158, top_y) for t in np.arange(n) * 2 * np.pi / n]
    m.face(cap, (0, 1, 0), "plank", 0, uv=[(.31 + .02 * np.cos(i * .8), .02 * np.sin(i * .8)) for i in range(n)], occ=.85, salt=.7)
    y = [2.02, 1.72][v]
    lathe(m, [(.155, y - .075, .4, 1), (.205, y - .035, 1, 0), (.168, y, .4, 1), (.207, y + .035, 1, 0), (.155, y + .078, .5, 1)], n, "rope", turns=1.2, tag=.1, vscale=1.0, bend=lambda t, rr, yy: np.array([rr * np.sin(t) + .012, yy + .05 * np.sin(t + v * 2), rr * np.cos(t)]))
    a = [.7, 3.6][v]
    d = np.array([np.sin(a), 0, np.cos(a)])
    cord(m, [d * .19 + (0, y, 0), d * .235 + (0, y - .20, 0), d * .21 + (0, y - .55, 0), d * .225 + (0, y - .82, 0)], .022)
    return m


def post_3_marks(v):
    """水際から垂れる海藻。"""
    m = Mesh(1050)
    for k, a0, w, y1, h in (((11, .4, 1.15, 1.22, .85), (14, 3.1, 1.1, 1.14, .70)), ((13, 1.7, 1.15, 1.20, .80), (11, 4.6, 1.05, 1.10, .62)))[v]:
        for i in (0, 1):
            q = []
            for u, y in ((i, y1 - h), (i + 1, y1 - h), (i + 1, y1), (i, y1)):
                a = a0 + (u - 1) * w / 2
                q.append(np.array([.222 * np.sin(a), y, .222 * np.cos(a)]))
            c = np.mean(q, 0)
            m.face(q, (c[0], 0, c[2]), "ashlar", 0, uv=[((k % 4 + u / 2 * .96 + .02) / 4, (k // 4 + t) / 4) for u, t in ((i, .98), (i + 1, .98), (i + 1, .02), (i, .02))])
    m.C = [np.array([.085, .135, .095, 1]) for _ in m.C]
    return m


# --- 網の棚 ----------------------------------------------------------------------
def net_shade(p):
    return .7 + .3 * min(1, max(0, p[1]) / .5), max(.2, 1 - p[1]), .30


COLS = 4                          # 1 つの山の横の割り


def net_line(v):
    """網の裾の線: 3 つの山。b は右の 1 枚が編みかけで、途中で終わる。"""
    n = COLS * 3 + 1
    xs, ys = np.linspace(-1.22, 1.22, n), []
    for i in range(n):
        k = (i % COLS) / COLS
        low = ([.60, .46, .72] if v == 0 else [.50, .66, 1.42])[min(2, i // COLS)]
        ys.append(1.60 - (1.60 - low) * np.sin(np.pi * k) ** .5 if i % COLS else (1.62 if i in (0, n - 1) else 1.40))
    return xs, np.array(ys)


def net_rack(v):
    m = Mesh(1060 + v, net_shade)
    for s in (-1, 1):
        x = s * 1.34
        for d in (-1, 1):                                             # 上で組んだ斜めの柱
            tube(m, [(x + .05 * d, -.10, .46 * d), (x + .02 * d, 1.2, .16 * d), (x - .03 * d, 2.42 + .05 * d * s, -.13 * d)], (.060, .060), 4, "plank", up=(1, 0, 0), plank=3 + d * 2 + s, smooth=False, caps=(False, False))
        hoop(m, (x, 2.17, 0), (.105, .105), .026, 5, 3, "rope", axis=(1, 0, .3 * s))
    tube(m, [(-1.62, 2.21, 0), (-.3, 2.17, .01), (1.60, 2.22, 0)], [(.050, .050), (.046, .046), (.040, .040)], 4, "plank", up=(0, 0, 1), plank=6, smooth=False)
    xs, ys = net_line(v)
    way = [(-1.24, 2.17, .05), (-.95, 2.19, .06), (-.62, 2.09, .09), (-.25, 2.17, .06), (.12, 2.08, .09), (.50, 2.18, .06), (.86, 2.11, .08), (1.24, 2.18, .05)]
    tube(m, way, [(.040, .050), (.075, .090), (.055, .125), (.085, .085), (.055, .130), (.080, .090), (.060, .110), (.040, .050)], 4, "rope", up=(0, 1, 0), along=1.0, tag=-.2, smooth=False, occ=.75)      # 棒に寄せた網の束
    end = len(xs) if v == 0 else COLS * 2 + 1
    cord(m, [(x, y - .02, .20) for x, y in zip(xs[:end], ys[:end])], .016)
    for i in ((1, 3, 5, 7, 10) if v == 0 else (1, 2, 3, 5, 7)):         # 浮き玉
        i0 = m.count
        lathe(m, [(0, -.085, .7), (.078, -.035, .9), (.080, .035, 1), (0, .085, 1)], 5, "plank", turns=.12, tag=(i % 3) * .1)
        m.move((xs[i], ys[i] - .05, .22), (20 * i, 0, 60 + 35 * i), i0)
    if v == 1:                                                        # 編みかけの糸と、下がった網針
        for x, l in ((.72, .42), (.93, .55), (1.12, .34)):
            cord(m, [(x, 1.52, .17), (x + .01, 1.52 - l, .18)], .008)
        put_faces(m, hull_box((.05, .22, .014)), (.94, .88, .18), (0, 20, 8), layers=("plank",) * 3)
    return m


def net_rack_marks(v):
    """網。表と裏の両方の面を持つ。"""
    m = Mesh(1070)
    xs, ys = net_line(v)

    def pt(k, f):
        y = 2.16 + (ys[k] - 2.16) * f
        return np.array([xs[k] + .03 * np.sin(k * 2 + f * 2), y, .08 + .13 * np.sin(np.pi * f * .75) + .055 * np.cos(k * 1.7) * f])
    for a in range(COLS * 3):
        for j in range(2):
            q = [pt(a, (j + 1) / 2), pt(a + 1, (j + 1) / 2), pt(a + 1, j / 2), pt(a, j / 2)]
            uv = [((2 + (a % COLS + u) / COLS * .98 + .01) / 4, (2 + (j + w) / 2 * .98 + .01) / 4) for u, w in ((0, 1), (1, 1), (1, 0), (0, 0))]
            n = np.cross(q[1] - q[0], q[3] - q[0])
            for s in (1, -1):
                m.face(q, n * s, "rope", 0, uv=uv)
    m.C = [np.array([.115, .125, .110, 1]) for _ in m.C]
    return m
