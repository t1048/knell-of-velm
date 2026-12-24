"""昇降機 lift_6 (床・柵・門・梃子) と鎖 chain_4。区域ごとに乗り口の場所が違うので、柵は 2 m と 1 m に分ける。"""
import numpy as np

from kit import Mesh, Plane, top
from shapes import PLANK_U, box_faces, hoop, lathe, put_faces, tube
from parts_bells import link

HALF = 2.99                        # 床の半分。壁との隙間 1 cm
RAIL = 2.93                        # 柵の中心線


def wood_shade(p):
    return 1.0, .55, .22


def lift_deck():
    """厚い板の床と、四隅の鉄柱。上の面が y = 0。柱の頭の輪に chain_4 を掛ける。"""
    m = Mesh(900, wood_shade)
    P, r = Plane((0, 0, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0), 0), m.rng       # 0 = 板の模様を板に固定する
    rows = np.linspace(-HALF + .14, HALF - .14, 14)
    for i, (a, b) in enumerate(zip(rows, rows[1:])):
        cuts = [[-HALF + .14, .62, HALF - .14], [-HALF + .14, -.95, HALF - .14], [-HALF + .14, 1.45, HALF - .14]][i % 3]
        for j, (x0, x1) in enumerate(zip(cuts, cuts[1:])):
            c = PLANK_U[(i * 5 + j * 3) % 14]
            uv = lambda p, c=c, a=a, b=b, k=i * .31 + j * .5: (c + (p[1] - (a + b) / 2) / (b - a) * .046, p[0] / 4 + k)
            m.stone(P, [(x0, a), (x1, a), (x1, b), (x0, b)], r.uniform(-.010, 0), -.035, .012, layer="plank", uv=uv, tag=((i * 7 + j * 11) % 24 - 12) / 32, tilt=.003, dark=.45,
                    chip={2: .10} if (i, j) in ((4, 1), (9, 0)) else {}, skip=(0,) if i % 2 else ())
    m.quad(top(), -HALF + .1, HALF - .1, -HALF + .1, HALF - .1, -.036, "iron", occ=.25)
    for k in range(4):                                    # 縁の鉄の枠
        c, s = [(1, 0), (0, 1), (-1, 0), (0, -1)][k]
        e = HALF - .07
        a, b = np.array([c * e - s * e, -.145, s * e + c * e]), np.array([c * e + s * e, -.145, s * e - c * e])
        tube(m, [a, b], (.075, .155), "box", "iron", up=(0, 1, 0), caps=(False, False), tag=k * .05, chamfer=.16)
    m.quad(Plane((0, -.27, 0), (1, 0, 0), (0, 0, 1), (0, -1, 0), 2), -HALF + .1, HALF - .1, -HALF + .1, HALF - .1, 0, "plank", occ=.6)
    for x in (-1.5, 1.5):                                 # 床下の梁
        tube(m, [(x, -.36, -HALF + .1), (x, -.36, HALF - .1)], (.10, .10), "box", "iron", up=(0, 1, 0), caps=(False, False), occ=.7)
    a = np.arange(17) * 2 * np.pi / 16                    # 真ん中の真鍮の輪: 乗る場所の目印
    for i in range(16):
        q = [(R * np.cos(t), .004, R * np.sin(t)) for R, t in ((1.02, a[i]), (1.02, a[i + 1]), (1.13, a[i + 1]), (1.13, a[i]))]
        m.face(q, (0, 1, 0), "brass", 0, uv=[(i * .1, 0), (i * .1 + .1, 0), (i * .1 + .1, .03), (i * .1, .03)], occ=.95, salt=.3)
    for sx in (-1, 1):
        for sz in (-1, 1):
            x, z = sx * RAIL, sz * RAIL
            tube(m, [(x, 0, z), (x, 1.22, z)], .062, "box", "iron", up=(0, 0, 1), caps=(False, False), tag=.1 * sx, chamfer=.3)
            i0 = m.count
            lathe(m, [(.105, 0, .7, 1), (.085, .06, 1), (.070, .13, 1), (0, .18, 1)], 7, "brass", turns=.25)      # 柱の頭は小さな鐘
            hoop(m, (0, .235, 0), .062, .018, 5, 3, "iron", axis=(sx, 0, -sz))
            m.move((x, 1.20, z), (0, 0, 0), i0)
    return m


def lift_rail(long):
    """柵。原点 = 柵の真ん中の床。+Z が外。long = 2 か 1。"""
    m = Mesh(910 + int(long), wood_shade)
    h = long / 2
    tube(m, [(-h, 1.06, 0), (h, 1.06, 0)], (.045, .040), "box", "plank", up=(0, 0, 1), caps=(False, False), plank=3)
    tube(m, [(-h, .16, 0), (h, .16, 0)], (.030, .016), 4, "iron", up=(0, 0, 1), caps=(False, False), smooth=False)
    n = int(round(long / .4))
    for i in range(n):
        x = -h + (i + .5) * long / n
        tube(m, [(x, 0, 0), (x, 1.03, 0)], .019, 4, "iron", caps=(False, False), smooth=False)
    return m


def lift_jamb():
    """乗り口の両脇の柱。門はこの間を上下する。原点 = 乗り口の真ん中の床。"""
    m = Mesh(920, wood_shade)
    for s in (-1, 1):
        tube(m, [(s * .955, 0, 0), (s * .955, 1.24, 0)], (.045, .055), "box", "iron", up=(0, 0, 1), caps=(False, True), chamfer=.3)
    return m


def lift_gate():
    """門の戸。開くときは、床の隙間へ真下に 1.14 m 沈む (人に当たらない)。原点 = 閉じた時の、乗り口の真ん中の床。"""
    m = Mesh(921, wood_shade)
    for y, r in ((1.02, .032), (.12, .024)):
        tube(m, [(-.90, y, 0), (.90, y, 0)], (r, .020), 4, "iron", up=(0, 0, 1), smooth=False)
    for i in range(5):
        x = -.72 + i * .36
        tube(m, [(x, .06, 0), (x, 1.02, 0)], .017, 4, "iron", caps=(False, False), smooth=False)
    b = [(-.42, .22), (-.33, .46), (-.29, .66), (-.17, .84), (0, .90), (.17, .84), (.29, .66), (.33, .46), (.42, .22)]     # 鐘の輪郭の帯: 乗り口だと分かる印
    for z in (.022, -.022):
        s = np.sign(z)
        for p, q in zip(b, b[1:]):
            p, q = np.array(p), np.array(q)
            t = (q - p) / np.linalg.norm(q - p)
            w = np.array([-t[1], t[0]]) * .026
            m.face([(*(p - w), z), (*(q - w), z), (*(q + w), z), (*(p + w), z)], (0, 0, s), "brass", 0, uv=[(p[0], p[1]), (q[0], q[1]), (q[0], q[1] + .01), (p[0], p[1] + .01)])
    return m


LEVER_AXLE = .30


def lift_lever_base():
    """梃子の台。原点 = 床。"""
    m = Mesh(930, wood_shade)
    for s in (-1, 1):
        put_faces(m, box_faces((.10, .44, .52), .025, m.rng, .02), (s * .105, .20, 0), layers=("iron",) * 3, floor=0.0, tag=.1 * s)
    put_faces(m, box_faces((.46, .10, .72), .025, m.rng, .02), (0, .04, 0), layers=("iron",) * 3, floor=0.0)
    tube(m, [(-.19, LEVER_AXLE, 0), (.19, LEVER_AXLE, 0)], .035, 6, "brass", up=(0, 1, 0))
    return m


def lift_lever():
    """梃子。長さ 1.2 m、握りに真鍮の輪。原点 = 回る軸 (X の向き)。±28 度。"""
    m = Mesh(931, wood_shade)
    tube(m, [(0, -.10, 0), (0, .45, 0), (0, .98, 0)], [(.030, .042), (.024, .032), (.018, .022)], "box", "iron", up=(0, 0, 1))
    hoop(m, (0, 1.075, 0), .090, .017, 10, 4, "brass", axis=(0, 0, 1))
    return m


def chain_4(_=0):
    """長円の輪 14 個で 4 m。原点 = 下の端。上下にそのままつながる。"""
    m = Mesh(940, lambda p: (1, .5, .25))
    pitch = 4 / 14
    for i in range(14):
        link(m, (0, (i + .5) * pitch, 0), pitch + .085, .17, .025, 90 * (i % 2) + 8, tag=(i * 5 % 14 - 7) / 40)
    return m
