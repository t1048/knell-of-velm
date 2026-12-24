"""水路の部品: canal_4・bridge_6・tide_gate_4 (art.md 8 章 区域 B)。"""
import numpy as np

from kit import Mesh, Plane, front, side, top, unit
from parts_bells import GLYPH
from parts_build import stud
from shapes import PLANK_U, hoop, lathe, radius_at, ribbon, tube
from slabs import mark, ngon, plate, ribbon_flat
from town import bar, beam

BED = -.60                                                               # 水路の底


def canal_shade(p):
    y = p[1]
    return 1.0 if y > -.05 else .92, 1.0 if y < -.02 else .55, .30 if y > -.05 else .12


def canal_4(v):
    """2 段の縁石。原点は岸の床の高さで、z = 0 が岸と水路の境。+Z が水。
    上の段は岸の床に 0.5 m かぶさり、下の段 (y −0.3) は水路の底に 0.5 m かぶさる。だから床の格子を切らない。b = つなぎ輪つき。"""
    m = Mesh(1800 + v, canal_shade)
    cuts = [([-.75, .95], [.30]), ([.55], [-1.05, .75])][v]
    for (z0, z1, y, base), js in (((-.5, 0, .016, BED / 2), cuts[0]), ((0, .5, BED / 2 + .034, BED), cuts[1])):
        xs = [-2, *js, 2]
        for i, (a, b) in enumerate(zip(xs, xs[1:])):
            op = ([3] if a == -2 else []) + ([1] if b == 2 else [])
            seed = (-2, (z0 + z1) / 2) if 3 in op else ((2, (z0 + z1) / 2) if 1 in op else None)
            back_ = z0 - (.06 if y < -.1 else 0)                                 # 上の段の下へ差し込む
            m.stone(top(), [(a, back_), (b, back_), (b, z1), (a, z1)], y, [y - .035, y - .035, y - .055, y - .035], .032, layer="slab", open_=op, rim=y, seed=seed,
                    skip=[0] if y < -.1 else [], tilt=.003, chip={2: .10} if i == v and b != 2 else {}, dark=.7)
            m.quad(front(z1), a + .004, b - .004, base - (.05 if base == BED else 0), y - .05, 0, "slab", occ=[.42, .42, .9, .9], seed=((a + b) / 2, y - .2), wet=1.0)
        for s in (-1, 1):                                                  # 端 (曲がり角で見える)
            m.quad(side(s * 1.996, s), z0, z1, y - .30, y - .03, 0, "slab", occ=.6, wet=1.0)
    if v:                                                                 # つなぎ輪
        i0 = m.count
        m.block((.55, -.13, .015), (.10, .09, .05), "iron", .012, jitter=.02, bottom=True)
        hoop(m, (.55, -.225, .058), (.115, .115), .015, 7, 3, "iron", axis=(.15, .25, 1))
    return m


def bell_post(m, x, z, yaw):
    """橋の親柱: 伏せた鐘。"""
    i0 = m.count
    lathe(m, [(.265, .0, .6), (.255, .09, 1, 1), (.190, .17, .75), (.170, .46, 1), (.105, .60, 1), (0, .64, 1)], 7, "ashlar", turns=.5, tag=.1 * yaw)
    m.move((x, 0, z), (0, 31 * yaw, 0), i0)


ARCH = lambda z: BED + .33 * np.sqrt(np.clip(1 - (z / 2.45) ** 2, 0, 1))      # 下の浅い弓なり


def bridge_6(_=0):
    """平らな 1 枚橋。長さは Z (−3〜3)。幅 4 m の水路を渡り、両岸に 1 m ずつかぶさる。上の面は y 0。"""
    m = Mesh(1820, lambda p: (1.0, .9 if p[1] < -.1 else .45, .30 if p[1] > -.1 else .15))
    rows = [(-3, -1.72, .25), (-1.72, -.55, -.35), (-.55, .62, .42), (.62, 1.80, -.22), (1.80, 3, .30)]
    for i, (a, b, j) in enumerate(rows):
        for x0, x1 in ((-1.78, j), (j, 1.78)):
            poly = [(x0, a), (x1, a), (x1, b), (x0, b)]
            m.stone(top(), poly, .014, -.018, .034, layer="slab", tilt=.005, skip=[3] if x0 < -1.7 else [1], chip={1: .12} if i == 2 and x1 == j else {}, dark=.6)
    for s in (-1, 1):
        for a, b in ((-3, -1.1), (-1.1, 1.3), (1.3, 3)):                    # 縁の長い石。少しだけ高い
            m.stone(top(), [(s * 1.72, a), (s * 2, a), (s * 2, b), (s * 1.72, b)], .045, [.045 - .035] * 4, .030, layer="ashlar", tilt=.004, dark=.7, salt=.75)
        zs = [-3, -2.0, -.95, .95, 2.0, 3]
        P = side(s * 1.985, s)
        for a, b in zip(zs, zs[1:]):                                       # 横から見える、弓なりの石
            lean = lambda z: z * 1.05 if abs(z) < 2.9 else z
            q = [(a, ARCH(a) if abs(a) < 2.9 else BED - .05), (b, ARCH(b) if abs(b) < 2.9 else BED - .05), (lean(b), .012), (lean(a), .012)]
            m.stone(P, q, 0, -.040, .024, skip=[2], tilt=.006, dark=.45)
        m.quad(side(s * 1.94, s), -3, 3, -.35, 0, 0, occ=.25)
    for a, b in zip(np.linspace(-2.45, 2.45, 5), np.linspace(-2.45, 2.45, 5)[1:]):
        m.face([(-1.96, ARCH(a), a), (1.96, ARCH(a), a), (1.96, ARCH(b), b), (-1.96, ARCH(b), b)], (0, -1, 0), "ashlar", 2, seed=(0, 0, round(a)), occ=.4, wet=1)
    for s in (-1, 1):
        for t in (-1, 1):
            bell_post(m, s * 1.70, t * 2.70, s + 2 * t)
        m.quad(Plane((0, 0, s * 3), (1, 0, 0), (0, 1, 0), (0, 0, s), 3), -2, 2, -.12, .012, -.01, "slab", occ=.7)
    return m


# --- 潮門・水門 ---------------------------------------------------------------
HALF, HIGH, LIFT = 1.95, 4.50, 3.10                                       # 門の半分の幅、高さ、開けるときに上げる高さ
EYE = 2.86                                                               # 鐘の印の中心
BELL = [(.40, 0), (.41, .06), (.33, .13), (.275, .40), (.235, .60), (.13, .73), (0, .77)]
AXLE = (0, 7.05, .40)


def gate_shade(p):
    return .80 + .20 * min(1, max(0, p[1]) / .5), max(.25, 1.1 - p[1] / 2.6), .28 + (.45 if 1.86 < p[1] < 2.06 else 0)


def tide_gate_door():
    """上がる門。縦の鉄格子、下は板。真ん中に大きな鐘。原点は閉じた時の床。"""
    m = Mesh(1840, gate_shade)
    xs = np.linspace(-1.80, 1.80, 10)
    for i, x in enumerate(xs):
        tube(m, [(x, .06, 0), (x, HIGH - .02, 0)], .036, 4, "iron", up=(0, 0, 1), smooth=False, caps=(False, True), tag=i * .06)
    for y, h, d in ((.30, .10, .115), (1.86, .11, .125), (3.72, .075, .075), (4.42, .075, .075)):
        for s in (1, -1):
            bar(m, [(s * .03, y + h), (s * (d - .015), y + h), (s * d, y + h - .015), (s * d, y - h + .015), (s * (d - .015), y - h), (s * .03, y - h)], -HALF, HALF, layer="iron", occ=1, wear=.6)
        for x in xs[::3] if h > .08 else ():
            for s in (1, -1):
                stud(m, x, y, s * d, s, .034, .024)
    e = np.linspace(-HALF, HALF, 11) + np.append(np.append(0, m.rng.uniform(-.05, .05, 9)), 0)
    for i in range(10):                                                    # 板。上の端がそろわない
        a, b, c, h = e[i] + .009, e[i + 1] - .009, PLANK_U[(i * 3 + 2) % 14], 1.93 + m.rng.uniform(-.10, .20) * (i % 2)
        for s in (1, -1):
            z = s * (.082 + m.rng.uniform(-.006, .006))
            m.face([(a, .02, z), (b, .02, z), (b, h, z), (a, h, z)], (0, 0, s), "plank", 0, uv=[(c - .022, i * .4), (c + .022, i * .4), (c + .022, i * .4 - h / 4), (c - .022, i * .4 - h / 4)], tag=((i * 9) % 30 - 15) / 64)
        m.face([(a, h, .08), (b, h, .08), (b, h, -.08), (a, h, -.08)], (0, 1, 0), "plank", 0, uv=[(c, 0), (c + .02, 0), (c + .02, .04), (c, .04)], salt=1.0)
    m.face([(-HALF, .02, .08), (HALF, .02, .08), (HALF, .02, -.08), (-HALF, .02, -.08)], (0, -1, 0), "plank", 0, uv=[(0, 0), (0, 1), (.03, 1), (.03, 0)], occ=.5)
    # 印の台: 丸い鉄の板と、真鍮の鐘 (半分だけ浮き出る)
    i0 = m.count
    plate(m, ngon(0, EYE, .74, 14, .22), .15, .020, layer="iron", low=lambda y: 1.0)
    for i in range(i0, m.count):
        m.UV2[i], m.UV[i] = (m.UV2[i][0], 0), m.P[i][:2] / 4
    for s in (1, -1):
        i0 = m.count
        prof = [(r, y, 1 if k else .6, k in (1, 2)) for k, (r, y) in enumerate(BELL)]
        lathe(m, prof, 16, "brass", turns=.5, phase=np.pi / 2, skip=lambda i, k: i < 8)
        for i in range(i0, m.count):
            m.P[i] = m.P[i] * (1, 1, .42) + (0, EYE - .42, .072)
            n = m.N[i] / (1, 1, .42)
            m.N[i] = n / np.linalg.norm(n)
            if s < 0:
                m.P[i], m.N[i] = m.P[i] * (-1, 1, -1), m.N[i] * (-1, 1, -1)
        hoop(m, (0, EYE + .43, s * .10), (.075, .085), .017, 7, 4, "brass", axis=(0, 0, 1))
        hoop(m, (0, EYE - .43, s * .12), (.045, .05), .03, 5, 3, "iron", axis=(0, 0, 1))
    return m


def tide_gate_mark(v):
    """光る印: 台の輪と、鐘の胴の紋 (a = 舟と波、b = 屋根と波)。両面。"""
    m = Mesh(1850)
    for s in (1, -1):
        i0 = m.count
        a = np.linspace(0, 2 * np.pi, 25)
        ribbon_flat(m, np.stack([.655 * np.cos(a), EYE + .655 * np.sin(a)], 1), .034, .082)
        for line in GLYPH[v]:                                              # 平たくした鐘の胴に沿わせる
            L = np.array(line) * .74
            out = []
            for k, p in enumerate(L):
                a0, b0 = L[max(k - 1, 0)], L[min(k + 1, len(L) - 1)]
                t = unit(b0 - a0)
                for w in (.015, -.015):
                    x, y = p + np.array([-t[1], t[0]]) * w
                    r = radius_at(BELL, .32 + y)
                    out.append((x, EYE - .10 + y, .072 + .42 * np.sqrt(max(r * r - x * x, 0)) + .012))
            j0 = m.count
            for k in range(len(L) - 1):
                m.face([out[2 * k], out[2 * k + 1], out[2 * k + 3], out[2 * k + 2]], (0, 0, 1), "ashlar", 0, uv=[(.375, .625)] * 4)
            for i in range(j0, m.count):
                m.C[i] = np.array([.05, .07, .07, 1.0])
        if s < 0:
            for i in range(i0, m.count):
                m.P[i], m.N[i] = m.P[i] * (-1, 1, -1), m.N[i] * (-1, 1, -1)
    return m


def tide_gate_frame():
    """壁の上に立つ巻き上げの枠。高さ 6 m の壁 (arch_4) の上に載る。門は、壁の中を通って、この枠の間へ上がる。"""
    m = Mesh(1860, lambda p: (1.0, .3, .35 if p[1] > 6.4 else .6))
    y0, y1 = 5.97, 7.88
    for s in (-1, 1):
        x = s * 2.14
        bar(m, [(x - .12, .10), (x - .10, .12), (x + .10, .12), (x + .12, .10), (x + .12, -.10), (x + .10, -.12), (x - .10, -.12), (x - .12, -.10)], y0, y1, 1, col=3 + s, caps=(False, True), closed=True)
        tube(m, [(x, y0, .36), (x, 7.0, .14)], .065, 4, "plank", up=(1, 0, 0), smooth=False, caps=(False, False), plank=6)
        tube(m, [(x, y0, -.36), (x, 7.0, -.14)], .065, 4, "plank", up=(1, 0, 0), smooth=False, caps=(False, False), plank=9)
        bar(m, [(.10, AXLE[1] + .09), (.50, AXLE[1] + .09), (.50, AXLE[1] - .09), (.10, AXLE[1] - .15)], x - .05, x + .05, 0, "iron")      # 軸受け
        for k in range(4):                                                 # 門を吊る鎖。壁の溝へ入る
            c = (s * 1.25, 6.78 - .215 * k, .255)
            hoop(m, c, (.066, .130) if k % 2 else (.130, .066), .023, 5, 3, "iron", axis=(0, 0, 1) if k % 2 else (1, 0, 0))
    bar(m, [(-.13, 7.70), (-.11, 7.98), (.11, 7.98), (.13, 7.96), (.13, 7.72), (.11, 7.70)], -2.42, 2.42, 0, col=8, closed=True)
    return m


def tide_gate_wheel():
    """鎖車と、鎖を巻く胴。原点 = 軸。X 軸で回る。"""
    m = Mesh(1870, lambda p: (1.0, .3, .30))
    turn = lambda P: [(p[1], p[0], p[2]) for p in P]                        # Y の軸で作り、X の軸へ倒す
    i0 = m.count
    lathe(m, [(.055, -2.20, 1), (.055, 2.20, 1)], 6, "iron", turns=.25)
    for y in (-1.25, 1.25):
        lathe(m, [(.055, y - .17, .5, 1), (.18, y - .17, 1, 1), (.125, y - .12, .7, 1), (.125, y + .12, .7, 1), (.18, y + .17, 1, 1), (.055, y + .17, .5, 1)], 7, "iron", turns=.5, smooth=False)
    R = .46
    lathe(m, [(R - .08, -.07, .7, 1), (R, -.07, 1, 1), (R - .035, 0, .6, 1), (R, .07, 1, 1), (R - .08, .07, .7, 1), (R - .08, -.07, .5, 1)], 12, "iron", turns=.75, smooth=False)
    lathe(m, [(.055, -.09, .6, 1), (.12, -.09, 1, 1), (.12, .09, 1, 1), (.055, .09, .6, 1)], 8, "iron", turns=.25, smooth=False)
    m.move((0, 0, 0), (0, 0, 90), i0)
    for k in range(6):
        a = k * np.pi / 3
        d = np.array([0, np.cos(a), np.sin(a)])
        tube(m, [d * .11, d * (R - .06)], (.026, .038), 4, "iron", up=(1, 0, 0), smooth=False, caps=(False, False))
        tube(m, [d * (R - .02), d * (R + .13)], .022, 4, "iron", up=(1, 0, 0), smooth=False, caps=(False, True))                 # 握り
    return m
