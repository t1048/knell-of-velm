"""遠景: 大鐘楼・鎖の塔 far_tower、沈み街・岸 far_town。材質は kit_far (大鐘楼・街・岸) と kit_far_near (鎖の塔)。当たりも影も無い。
石積みの段と目地は、形でなく材質が描く (kit_far_stone.gdshaderinc)。ここでは、面ごとに次の 4 つを渡す:
UV  = 面に沿った長さ m (横、高さ)。円い胴は、周りの長さ。段は全部の面で同じ高さにそろう。
UV2 = (画像の層、段の大きさ)。大きさ 1 = 周りの壁と同じ段 (0.5〜0.75 m)。負の数は石を積まない面で、画像を何倍に広げるか。
頂点色 R = 遮蔽 (口の中は暗い)、G = 奥の列ほど大きい霞、B = 塩の垂れ、A = 濡れの垂れ。単位 m。
"""
import numpy as np

from kit import LAYER, Mesh, bell, rot, unit
from parts_light import sheet
from shapes import hoop, lathe, tube

UP = np.array([0, 1.0, 0])
LAID = ("ashlar", "slab", "roof_tile")                  # 段に積む面。ほかの層は、画像だけを貼る


def mouth(w, h):
    """小さな窓の輪郭: 裾がわずかに開き、肩が丸い (この国の口の形)。左下から。"""
    return [(x * w / 2, y * h) for x, y in ((-1, 0), (1, 0), (.90, .60), (.70, .86), (.28, 1), (-.28, 1), (-.70, .86), (-.90, .60))]


class Far(Mesh):
    def __init__(self, seed):
        super().__init__(seed, lambda p: (1, 0, 0))
        self.haze = 0.0
        self.course = 1.0             # 段の大きさ
        self.drum = None              # (中心 x, z, 周りの長さを測る半径)。円い胴の間だけ入れる
        self.ledges = ()              # この高さの張り出しから、塩と濡れが下へ垂れる

    def face(self, pts, normals, layer, mode=0, uv=None, occ=1.0, course=None, **k):
        i0, s = self.count, course if course is not None else self.course if layer in LAID else -1.0
        k = {a: b for a, b in k.items() if a not in ("wear", "tag")}
        super().face(pts, normals, layer, 0, uv=[(0, 0)] * len(pts), occ=occ, **k)
        n = unit(np.mean(self.N[i0:], 0))
        flat = np.hypot(n[0], n[2])
        T = unit(np.cross(UP, n)) if flat > .05 else np.array([1.0, 0, 0])
        B = np.cross(n, T)
        mid = np.mean(self.P[i0:], 0)
        for i in range(i0, self.count):
            p = self.P[i]
            u, v = p @ T, p[1] if flat > .8 else p @ B
            if self.drum is not None and flat > .05:
                x, z, r = self.drum
                turn = lambda q: np.arctan2(q[0] - x, q[2] - z)          # +Z が 0。継ぎ目は、だれも見ない −Z に来る
                a, c = turn(p), turn(mid)
                u = (c + (a - c + np.pi) % (2 * np.pi) - np.pi) * r if np.hypot(p[0] - x, p[2] - z) > 1e-3 else c * r
            run = max((np.exp(-(y - p[1]) / 5.0) for y in self.ledges if p[1] <= y + .05), default=0.0)
            self.UV[i], self.UV2[i] = np.array([u, v]), (LAYER[layer], s)
            self.C[i] = np.array([self.C[i][0], self.haze, run, run])


def prism(m, c, half, h, turn=(0, 0, 0), taper=1.0, top_=True, occ=1.0, layer="ashlar", bottom=False, course=None):
    """下が c の、上へ細くなる角柱。"""
    R, c = rot(*turn), np.asarray(c, float)
    x, z = half
    lo = [c + R @ np.array(p, float) for p in ((-x, 0, z), (x, 0, z), (x, 0, -z), (-x, 0, -z))]
    hi = [c + R @ np.array((p[0] * taper, h, p[1] * taper)) for p in ((-x, z), (x, z), (x, -z), (-x, -z))]
    for i, n in enumerate(((0, 0, 1), (1, 0, 0), (0, 0, -1), (-1, 0, 0))):
        j = (i + 1) % 4
        m.face([lo[i], lo[j], hi[j], hi[i]], R @ np.array(n, float), layer, occ=occ, course=course)
    if top_:
        m.face(hi, R @ UP, layer, occ=occ, course=course)
    if bottom:
        m.face(lo, R @ -UP, layer, occ=occ * .5, course=course)


def shaft(m, c, levels, layer="ashlar"):
    """四角い塔。levels = [(高さ, 半分の幅, 遮蔽), ...] を下から。幅を急に変えると、張り出しの帯になる。"""
    c = np.asarray(c, float)
    for (y0, r0, o0), (y1, r1, o1) in zip(levels, levels[1:]):
        n = unit((y1 - y0, r0 - r1)) if abs(y1 - y0) > 1e-6 else np.array([0, np.sign(r0 - r1)])
        for k in range(4):
            R = rot(0, 90 * k, 0)
            m.face([c + R @ np.array(p, float) for p in ((-r0, y0, r0), (r0, y0, r0), (r1, y1, r1), (-r1, y1, r1))],
                   R @ np.array([0, n[1], n[0]]), layer, occ=[o0, o0, o1, o1])


def window(m, at, out, w, h, lift=.10, sill=.35, deep=.10, course=None):
    """鐘の輪郭の窓: 暗い口と、下の台・上のひさし。at = 下の端の真ん中、out = 外の向き (水平)。"""
    out = unit((out[0], 0, out[2]))
    side, at = np.cross(UP, out), np.asarray(at, float)
    line = mouth(w, h)
    m.face([at + out * lift + side * x + UP * y for x, y in line], out, "ashlar", occ=[deep if y < h * .7 else deep * .4 for _, y in line], course=-1)
    turn = (0, np.degrees(np.arctan2(out[0], out[2])), 0)
    prism(m, at - UP * sill, (w * .72, lift + sill * .8), sill, turn, course=course)
    prism(m, at + UP * (h + .02), (w * .62, lift + sill * .6), sill * .8, turn, course=course)


def gable(m, c, w, d, wall, roof, yaw=0.0, lean=0.0, layer="plaster", tiles="roof_tile", holes=True):
    """切妻の家。棟は X の向き。窓は、遠景の表 (+Z) を向く面だけに付ける。"""
    R, c = rot(0, yaw, lean), np.asarray(c, float)
    P = lambda x, y, z: c + R @ np.array([x, y, z], float)
    x, z, e = w / 2, d / 2, .5
    stone = .5 if layer == "ashlar" else -2.2
    F = lambda q, n, l, s, occ=1.0: m.face([P(*p) for p in q], R @ np.array(n, float), l, course=s, occ=occ)
    for s in (1, -1):
        F([(-x, -6, s * z), (x, -6, s * z), (x, wall, s * z), (-x, wall, s * z)], (0, 0, s), layer, stone, [1, 1, .5, .5])     # 軒の下は暗い
        F([(s * x, -6, z), (s * x, -6, -z), (s * x, wall, -z), (s * x, wall + roof, 0), (s * x, wall, z)], (s, 0, 0), layer, stone, [1, 1, .75, .55, .75])
        F([(-x - e, wall - .4, s * (z + e)), (x + e, wall - .4, s * (z + e)), (x + e, wall + roof + .2, 0), (-x - e, wall + roof + .2, 0)], (0, z, s * roof), tiles, .3 if tiles == "roof_tile" else -2)
        F([(-x - e, wall - .75, s * (z + e)), (x + e, wall - .75, s * (z + e)), (x + e, wall - .4, s * (z + e)), (-x - e, wall - .4, s * (z + e))], (0, 0, s), "plank", -1, .45)
    if not holes:
        return
    on_gable = abs(yaw) > 45                                          # 妻が表を向く家は、妻の面に 2 段
    r = m.rng
    wide, face = (d, x) if on_gable else (w, z)
    n = max(2, int(wide / 2.6))
    for row, y in enumerate([wall - 2.1] + ([wall + .4] if on_gable else [])):
        for k in range(n if row == 0 else 1):
            if r.random() < .22:
                continue
            a = (k + .5) / n * wide - wide / 2 if row == 0 else 0.0
            hw, hh = r.uniform(.38, .55), r.uniform(1.0, 1.35)
            q = [(a + u, y + v) for u, v in mouth(hw * 2, hh)]
            sg = -1 if yaw > 0 else 1                                 # 90 度回した家の表は、部品の −X の面
            F([(sg * (face + .06), v, u) if on_gable else (u, v, face + .06) for u, v in q], (sg, 0, 0) if on_gable else (0, 0, 1), "ashlar", -1, .10)


def far_tower(v):
    return great_tower() if v == 0 else chain_tower()


def great_tower():
    """大鐘楼。塔そのものが、この国の紋 (鐘の輪郭・大きな口・頂の輪) になっている。輪は欠け、塔は 2 度傾く。"""
    m = Far(970)
    cut = {}

    def rough(t, r, y):                                  # 石の欠け: 縁の高さを少し乱す
        k = (round(t % (2 * np.pi), 3), round(y, 1))
        q = cut.setdefault(k, m.rng.uniform(-1, 1) ** 3)
        return np.array([r * np.sin(t), y + (q * .9 if 1 < y < 137 else 0), r * np.cos(t)])
    N = 24
    m.course, m.drum, m.ledges = 1.0, (0, 0, 17.0), (31.0, 47.0, 71.0, 92.0)
    prof = [(29.5, -8, 1), (27.0, 5, 1), (22.5, 15, 1), (18.9, 29, 1), (18.6, 30.4, .6, 1), (19.6, 31, 1, 1), (19.5, 32.2, 1, 1), (18.0, 33, .9, 1), (16.2, 46, .55, 1),
            (17.6, 48, 1, 1), (17.6, 50.5, 1, 1), (15.6, 52, .8, 1), (14.5, 70, .7, 1), (15.2, 71, 1, 1), (15.2, 72, 1, 1), (14.4, 72.6, .9, 1), (13.7, 90, .5, 1),
            (16.4, 93, 1, 1), (16.4, 96, 1, 1), (14.6, 97, .8, 1)]
    lathe(m, prof, N, "ashlar", bend=rough)
    m.drum = None
    radius = lambda y: float(np.interp(y, [p[1] for p in prof], [p[0] for p in prof]))
    # 窓: 中の階段に沿って、らせんに上る。向きは +Z (岸と街) から左右へ
    for k in range(26):
        a, y = np.radians(-150 + k * 34), 34.5 + k * 2.08
        if min(abs(y + 4.6 - q) for q in (31, 48, 71, 92)) < 2.6 or 46 < y < 52.5 or 69.5 < y < 73:
            continue
        out = np.array([np.sin(a), 0, np.cos(a)])
        window(m, out * (radius(y + 2) - .10) + UP * y, out, 1.7, 4.2, .30, .55)
    # 鐘の間の下をめぐる小さな口の列と、床を支える持ち送り
    for k in range(20):
        a = 2 * np.pi * (k + .5) / 20
        out = np.array([np.sin(a), 0, np.cos(a)])
        s = np.cross(UP, out)
        r = radius(84) + .12
        m.face([out * r + s * x + UP * (81.6 + y) for x, y in mouth(1.7, 3.9)], out, "ashlar", occ=.12, course=-1)
        prism(m, out * 14.4 + UP * 88.6, (.55, 1.3), 3.4, (0, np.degrees(a), 0), top_=False, occ=.75)
    # 足場の跡: 南東の面に突き出た梁と、残った板。大きさが分かる
    for y, a0 in ((56.0, 18), (61.5, 24), (67.0, 14)):
        for k in range(4):
            a = np.radians(a0 + k * 9)
            out = np.array([np.sin(a), 0, np.cos(a)])
            r = radius(y)
            tube(m, [out * (r - .5) + UP * y, out * (r + (2.6 if k != 2 else 1.2)) + UP * (y - .1)], .22, 3, "plank", caps=(False, True), smooth=False, occ=.6)
        if y != 61.5:
            a, b = np.radians((a0 - 2, a0 + 20))
            q = [np.array([np.sin(t) * g, y + .3, np.cos(t) * g]) for t, g in ((a, radius(y) + .3), (a, radius(y) + 2.2), (b, radius(y) + 2.2), (b, radius(y) + .3))]
            m.face(q, UP, "plank", course=-1, occ=.8)
            m.face(q, -UP, "plank", course=-1, occ=.35)
    # 胴の石が落ちた所 (南西)。中の暗がりが見える
    for a, y, w, h in ((-34, 59.5, 2.6, 4.4), (-26, 57.6, 1.5, 2.2), (41, 38.5, 2.2, 3.0)):
        t = np.radians(a)
        out, s = np.array([np.sin(t), 0, np.cos(t)]), np.array([np.cos(t), 0, -np.sin(t)])
        edge = [(-1, -.5), (-.45, -.62), (-.4, -1), (.3, -1), (.36, -.55), (.9, -.5), (1, .2), (.5, .3), (.42, .85), (-.3, 1), (-.4, .5), (-.95, .4)]
        ring = [out * (radius(y + v * h / 2) + .14) + s * u * w + UP * (y + v * h / 2) for u, v in edge]
        for p, q in zip(ring, ring[1:] + ring[:1]):       # 凹んだ形なので、真ん中から割る
            m.face([out * (radius(y) + .14) + UP * y, p, q], out, "ashlar", occ=[.05, .22, .22], course=-1)
    # 控え壁: 裾から胴へ寄りかかる 6 枚。南東の 1 枚は途中で折れている
    m.ledges = ()
    for i, a in enumerate(np.radians([0, 52, 112, 180, 243, 306])):
        top_ = 27 if i == 1 else 58 + 6 * (i % 2)
        out, inn = 33.5, 14.0
        d, w = np.array([np.sin(a), 0, np.cos(a)]), np.array([np.cos(a), 0, -np.sin(a)]) * 1.9
        way = [(out, -8), (out - 1.6, 14), (out - 6.0, top_ * .50), (np.interp(top_, [27, 70], [23.5, 17.5]), top_ - (9 if i != 1 else 2)), (inn, top_ + (0 if i != 1 else -6)), (inn, -8)]
        for s in (1, -1):
            m.face([d * r + (0, y, 0) + w * s for r, y in way[:3] + way[-1:]], w * s, "ashlar", occ=[1, 1, 1, .6])
            m.face([d * r + (0, y, 0) + w * s for r, y in way[2:]], w * s, "ashlar", occ=[1, 1, .6, .6])
        for (r0, y0), (r1, y1) in zip(way[:4], way[1:5]):
            m.face([d * r0 + (0, y0, 0) - w, d * r0 + (0, y0, 0) + w, d * r1 + (0, y1, 0) + w, d * r1 + (0, y1, 0) - w], d * (y1 - y0) + np.array([0, r0 - r1, 0]), "ashlar")
    # 鐘の間: 四方に鐘の輪郭の口。向こうの空が抜ける
    hw, y0, y1, th = 14.2, 97.0, 122.0, 2.6
    line = bell(11.4, 10.0, 22.5, legs=3, dome=5, flare=1.8)
    n = len(line)
    m.ledges = (118.0,)
    for k in range(4):
        R = rot(0, 90 * k, 0)
        for z, s in ((hw, 1), (hw - th, -1)):
            half = hw if s > 0 else hw - th
            Q = lambda x, y: R @ np.array([x, y0 + y, z])
            for i in range(n // 2 - 1):
                for sg in (-1, 1):
                    a, b = line[i], line[i + 1]
                    m.face([Q(sg * half, a[1]), Q(sg * abs(a[0]), a[1]), Q(sg * abs(b[0]), b[1]), Q(sg * half, b[1])], R @ np.array([0, 0, s]), "ashlar", occ=1 if s > 0 else .55)
            c = line[n // 2 - 1]
            m.face([Q(-half, c[1]), Q(half, c[1]), Q(half, y1 - y0), Q(-half, y1 - y0)], R @ np.array([0, 0, s]), "ashlar", occ=1 if s > 0 else .55)
        for a, b in zip(line, line[1:]):
            nn = np.array([(a[1] - b[1]), (b[0] - a[0]), 0]) * -1
            m.face([R @ np.array([a[0], y0 + a[1], hw]), R @ np.array([b[0], y0 + b[1], hw]), R @ np.array([b[0], y0 + b[1], hw - th]), R @ np.array([a[0], y0 + a[1], hw - th])], R @ nn, "ashlar", occ=[.7, .7, .4, .4])
        rim = [np.array([x * 1.05, y0 + y * 1.02, hw + .25]) for x, y in line[1:-1]]        # 口の縁の石
        for a, b in zip(rim, rim[1:]):
            q = [a, b, b + unit((b[0] * .6, b[1] - y0 - 9, 0)) * 1.3, a + unit((a[0] * .6, a[1] - y0 - 9, 0)) * 1.3]
            m.face([R @ p for p in q], R @ np.array([0, 0, 1.0]), "slab", course=-3)
    m.ledges = ()
    # 中に吊った大鐘
    lathe(m, [(6.6, 100.2, .5, 1), (6.7, 101.2, .75, 1), (5.4, 104, .7), (4.7, 108, .6), (4.3, 111, .5), (2.8, 113.4, .4), (0, 114, .4)], 14, "brass")
    tube(m, [(-12, 115.6, 0), (12, 115.6, 0)], 1.0, 4, "plank", caps=(False, False), occ=.45)
    tube(m, [(0, 113, 0), (0, 116, 0)], .8, 4, "iron", caps=(False, False), occ=.45)
    # 屋根: 肩の丸い鐘。瓦の段と 8 本の棟
    m.course, m.drum = 1.3, (0, 0, 15.0)
    dome = [(14.0, 118.6, .4, 1), (22.8, 118.2, .7, 1), (23.2, 120.6, 1, 1), (19.6, 124.5, 1), (17.0, 131.0, .75, 1), (17.8, 132.0, 1, 1), (16.2, 133.4, .9, 1), (15.0, 139.5, 1), (12.4, 144.2, 1), (7.4, 147.6, 1),
            (3.0, 148.8, .8, 1), (3.0, 151.4, 1, 1), (0, 151.8, 1)]
    lathe(m, dome[:3], N, "ashlar")
    lathe(m, dome[2:5], N, "roof_tile")
    lathe(m, dome[4:7], N, "ashlar")
    lathe(m, dome[6:11], N, "roof_tile")
    lathe(m, dome[10:], 10, "brass")
    m.drum = None
    for k in range(8):
        a = np.radians(22.5 + 45 * k)
        for part in (dome[2:5], dome[6:11]):
            tube(m, [(r * np.sin(a), y + .1, r * np.cos(a)) for r, y, *_ in part], .55, 3, "iron", up=(np.cos(a), 0, -np.sin(a)), caps=(False, False), smooth=False)
    a = np.radians(np.linspace(-172, 92, 15))             # 欠けた輪
    tube(m, [(6.6 * np.sin(t), 157.6 - 6.6 * np.cos(t + np.pi), 0) for t in a], np.array([(1.6, 1.8)] * 14 + [(1.0, 1.1)]), 6, "brass")
    # 脇の小塔 (西) と、折れた空中の橋 (東)
    c = np.array([-21.5, 0, 5.0])
    m.course, m.drum, m.ledges = 1.0, (c[0], c[2], 5.0), (59.0,)
    lathe(m, [(5.6, -8, 1), (4.7, 20, 1), (4.2, 58, .6, 1), (5.4, 60, 1, 1), (5.4, 64, 1, 1)], 14, "ashlar", bend=lambda t, r, y: c + (r * np.sin(t), y, r * np.cos(t)))
    lathe(m, [(5.4, 64, 1, 1), (4.6, 65, 1), (3.6, 70, 1), (1.6, 73, 1), (0, 73.6, 1)], 14, "roof_tile", bend=lambda t, r, y: c + (r * np.sin(t), y, r * np.cos(t)))
    m.drum, m.ledges = None, ()
    for y, a in ((24, -20), (34, 40), (44, -60), (52, 10)):
        t = np.radians(a)
        out = np.array([np.sin(t), 0, np.cos(t)])
        window(m, c + out * (np.interp(y, [20, 58], [4.7, 4.2]) - .08) + UP * y, out, 1.0, 2.6, .2, .35)
    prism(m, (-16, 47, 4.0), (5.0, 1.6), 4.0, bottom=True)
    for x, y, w, h in ((19.5, 36.0, 5.0, 5.0), (27.5, 34.6, 3.4, 6.4), (32.4, 33.4, 1.6, 7.0)):
        prism(m, (x, y, -2), (w, 2.0), 41 - y, taper=.98, bottom=True)
    prism(m, (29.5, -8, -2), (2.6, 2.6), 43, taper=.75)
    for i in range(m.count):                              # 胴を詰めて、頭を大きく見せる (高さは約 150 m)
        y = m.P[i][1]
        m.P[i][1] = y * .87 if 0 < y < 97 else (y - 12.6 if y >= 97 else y)
    m.move((0, 0, 0), (.6, 0, -2.0))
    return m


def chain_tower():
    """鎖の塔。細い角柱の頭に巻き上げの車。太い鎖が、斜めに地面へ張る。岸の網小屋のすぐ裏に立つので、段は周りの壁と同じ高さにする。"""
    m = Far(971)
    m.ledges = (10.0, 21.4, 30.0)
    body = [(-4, 4.55, 1), (3, 4.35, 1), (9.5, 4.05, .6), (10, 4.30, 1), (10.6, 4.30, 1), (10.9, 3.62, .7), (15, 3.55, 1), (21, 3.36, .6), (21.4, 3.62, 1), (22, 3.62, 1), (22.25, 3.34, .7), (26, 3.24, 1),
            (29.2, 3.15, .55), (30.0, 4.15, 1), (31.4, 4.15, 1), (31.4, 2.6, .8)]
    shaft(m, (0, 0, 0), body)
    half = lambda y: float(np.interp(y, [p[0] for p in body], [p[1] for p in body]))
    m.ledges = ()
    out_ = [rot(0, 90 * k, 0) @ np.array([0, 0, 1.0]) for k in range(4)]
    for k, out in enumerate(out_):
        s = np.cross(UP, out)
        for x in np.linspace(-3.4, 3.4, 6):                              # 頭の張り出しを受ける持ち送り
            prism(m, out * 3.42 + s * x + UP * 28.7, (.24, .36), 1.1, (0, 90 * k, 0), top_=False, occ=.6)
        for row, y in enumerate((5.6, 8.35, 13.6, 16.6, 19.6, 24.1, 27.1)):      # 足場の穴。3 m ごとに 3 つ
            for x in (-2.3, 0.1, 2.4):
                if m.rng.random() < .15 or (k in (0, 1) and abs(x) < 1 and row in (3, 4, 5)):
                    continue
                r = half(y) + .025
                m.face([out * r + s * (x + a) + UP * (y + b) for a, b in ((-.13, 0), (.13, 0), (.13, .28), (-.13, .28))], out, "ashlar", occ=.05, course=-1)
        for x, y, w, h in (((0, 22.9, 1.5, 3.2), (-1.7, 12.2, .55, 1.9), (1.5, 17.0, .55, 1.9)) if k == 0 else ((0, 13.8, 1.3, 2.8), (-1.6, 23.6, .55, 1.9)) if k == 1 else ((.9, 13.0, .55, 1.9), (-.9, 24.0, .55, 1.9))):
            window(m, out * (half(y + h / 2) + .02) + s * x + UP * y, out, w, h, .05, .22, .06)
    # 頭: 欠けた 4 本の柱と、2 本の梁。柱の間に巻き上げの車
    for x, z, h in ((-2.5, 2.5, 7), (2.5, 2.5, 7), (2.5, -2.5, 5.2), (-2.5, -2.5, 7)):
        prism(m, (x, 31.4, z), (.80, .80), h - .4, taper=.92)
        prism(m, (x, 31.4, z), (1.0, 1.0), .55)
        if h > 6:
            prism(m, (x, 30.8 + h, z), (.92, .92), .45, bottom=True)
        else:                                                           # 折れた柱の先
            prism(m, (x + .12, 31 + h, z - .1), (.45, .5), .7, (6, 20, -8), taper=.6)
    for at, long, tilt in (((-.4, 38.2, 2.4), 4.6, 3), ((.2, 37.9, -2.4), 4.0, -4)):
        prism(m, at, (long, .5), 1.0, (0, 0, tilt), layer="plank", bottom=True)
        for x in (-2.2, 2.3):
            prism(m, np.array(at) + (x, .02 + np.sin(np.radians(tilt)) * x - .06, 0), (.16, .58), 1.18, (0, 0, tilt), layer="iron", bottom=True)
    hoop(m, (0, 36.2, 0), 3.1, (.30, .40), 20, "box", "iron", axis=(0, 0, 1))
    hoop(m, (0, 36.2, 0), .62, .5, 8, 4, "iron", axis=(0, 0, 1))
    for a in np.radians((10, 55, 100, 145)):
        d = np.array([np.cos(a), np.sin(a), 0]) * 3.0
        tube(m, [np.array([0, 36.2, 0]) - d, np.array([0, 36.2, 0]) + d], .17, 4, "plank", caps=(False, False), smooth=False)
    tube(m, [(0, 36.2, -3.0), (0, 36.2, 3.0)], .24, 6, "iron")
    for (x, z), sag, r in (((-29, 6), 5.0, .34), ((25, 14), 4.2, .34), ((21, -20), 3.4, .30), ((-14, -24), 3.0, .30)):
        a, b = np.array([np.sign(x) * 2.6, 36.4, 0]), np.array([x, -3, z], float)
        t = np.linspace(0, 1, 9)
        P = [a + (b - a) * q - np.array([0, sag * 4 * q * (1 - q), 0]) for q in t]
        for k in range(8):                                # 輪の並びに見えるよう、太さを 1 つおきに変える
            q = [P[k] + (P[k + 1] - P[k]) * f for f in (0, .25, .5, .75, 1)]
            tube(m, q, [(r, r * .45), (r * .45, r), (r, r * .45), (r * .45, r), (r, r * .45)], 4, "iron", caps=(False, False), smooth=False)
    return m


def far_town(v):
    return town() if v == 0 else shore()


def town():
    """沈み街。切妻の屋根が 3 列に重なり、右へ高くなる。前の列は軒まで水に沈む。"""
    m = Far(980)
    r = m.rng
    for row, (z, base, haze, n) in enumerate(((14, -2.6, 0, 12), (0, 1.2, .22, 13), (-15, 5.4, .45, 11))):
        m.haze = haze
        x = -58 + 3 * row
        for i in range(n):
            w, d = r.uniform(6.5, 11), r.uniform(6, 9)
            up = base + 4.5 * max(0, (x + 10) / 60) + r.uniform(-1.4, 1.4)
            turned = r.random() < .45                     # 妻がこちらを向く家
            gable(m, (x + w / 2, up, z + r.uniform(-2, 2)), d if turned else w, w if turned else d, r.uniform(3.4, 6), r.uniform(3.0, 5.2), 90 if turned else r.uniform(-6, 6), r.uniform(-2.5, 2.5) if row == 0 else 0,
                  "ashlar" if r.random() < .3 else "plaster")
            if r.random() < .55:
                at, h, lean = np.array((x + w * r.uniform(.2, .8), up + 5, z - 1)), r.uniform(4.5, 7), r.uniform(-5, 5)
                prism(m, at, (.75, .75), h, (0, 0, lean), course=.6)
                prism(m, at + rot(0, 0, lean) @ np.array([0, h - .7, 0]), (.95, .95), .35, (0, 0, lean), bottom=True, course=.6)
            x += w + r.uniform(-1.0, 2.2)
    m.haze = .30                                          # 街の鐘楼: 尖らず、肩の丸い頭
    c = np.array([24, 0, -6])
    m.ledges = (22.0,)
    prism(m, c, (3.4, 3.4), 23, taper=.88)
    m.drum, m.ledges = (c[0], c[2], 4.0), ()
    at = lambda t, q, y: c + (q * np.sin(t), y, q * np.cos(t))
    lathe(m, [(3.0, 22.4, .5, 1), (4.6, 22.6, 1, 1), (4.6, 24, 1, 1)], 14, "ashlar", bend=at)
    lathe(m, [(4.6, 24, 1, 1), (3.8, 24.4, 1), (3.3, 27, 1), (1.8, 29, 1), (0, 29.6, 1)], 14, "roof_tile", bend=at)
    m.drum = None
    for x, y, w, h in ((0, 15.8, 2.6, 4.6), (-1.2, 9.4, .8, 1.9), (1.1, 12.2, .8, 1.9)):
        window(m, c + (x, y, 3.4 * (1 - .12 * y / 23) + .02), (0, 0, 1.0), w, h, .10, .3)
    m.haze = .15
    prism(m, (-31, -3, 6), (1.6, 1.6), 20, (0, 0, 7), taper=.75, course=.8)              # 傾いた煙突
    return m


LIGHT_AT = (-6.0, 15.2, 8.0)


def shore():
    """岸。崖の上に小屋と水道橋。灯鐘の灯は別のメッシュ (far_town_b_light)。"""
    m = Far(981)
    r = m.rng
    n = 49
    xs = np.linspace(-60, 60, n)
    way = np.interp(xs, [-60, -48, -34, -22, -12, 14, 24, 38, 50, 60], [-3, 3, 5, 10, 13, 13, 11, 15, 6, -3])
    jag = way + r.uniform(-1.0, .8, n) * np.where(np.abs(xs) > 14, 1, .25)
    foot = 16 + 3 * np.sin(xs * .13) + r.uniform(-.5, .5, n)
    # 崖: 段ごとに前後へ乱し、岩棚を付ける。[高さの割合, 奥行き, 乱れ]
    rows = [(-8, 5.0, .6), (.12, 2.6, 1.3), (.30, .2, 1.4), (.38, .9, 1.0), (.62, -1.6, 1.4), (.70, -1.0, 1.0), (1.0, -3.5, .8)]
    grid = []
    for q, z, wild in rows:
        y = np.full(n, -8.0) if q < 0 else jag * q + (r.uniform(-.5, .5, n) if q < 1 else 0)
        grid.append(np.stack([xs + r.uniform(-.7, .7, n) * (q < 1), y, foot + z + r.uniform(-wild, wild, n)], 1))
    for z, up, wild in ((4.0, .9, .9), (-5.0, 1.3, 1.1), (-18.0, .8, .4)):            # 崖の上の面。平らな板に見えないよう、起伏を付ける
        near = np.abs(xs - 1) < 15                                                   # 水道橋と小屋の下は、足もとが浮かないように均す
        grid.append(np.stack([xs + r.uniform(-.6, .6, n), jag + up + r.uniform(-wild, wild, n) * np.where(near, .3, 1), z + r.uniform(-1.2, 1.2, n)], 1))
    for k, (lo, hi) in enumerate(zip(grid, grid[1:])):
        o0, o1 = ((.8, .55), (.55, .9), (.9, 1), (.6, .9), (.9, 1), (.65, 1), (1, .9), (.9, 1), (1, .9))[k]
        for i in range(n - 1):
            for tri, occ in (((lo[i], lo[i + 1], hi[i + 1]), (o0, o0, o1)), ((lo[i], hi[i + 1], hi[i]), (o0, o1, o1))):
                nn = np.cross(tri[1] - tri[0], tri[2] - tri[0])
                m.face(tri, nn, "rock", occ=occ, course=-2.6)
    gable(m, (-16, 13.2, 4), 8, 6, 2.6, 3.0, 12, layer="ashlar", tiles="plank")
    gable(m, (33, 12.0, 3), 8, 6, 2.6, 2.6, -20, layer="ashlar", tiles="plank")
    m.haze = .25                                          # 水道橋: 口が並ぶ帯
    for k in range(6):
        x = -14 + k * 8.0
        prism(m, (x, 10, -12), (1.4, 1.6), 14.6, taper=.88)
        if k < 5:
            arch = [(np.interp(t, [0, 1], [1.0, 7.0]), 25 - 1.3 - 2.3 * (1 - np.sqrt(max(0, 1 - (2 * t - 1) ** 2)))) for t in np.linspace(0, 1, 9)]
            for (xa, ya), (xb, yb) in zip(arch, arch[1:]):
                for z, s in ((-10.6, 1), (-13.4, -1)):
                    m.face([(x + xa, ya, z), (x + xb, yb, z), (x + xb, 25, z), (x + xa, 25, z)], (0, 0, s), "ashlar")
                m.face([(x + xa, ya, -10.6), (x + xb, yb, -10.6), (x + xb, yb, -13.4), (x + xa, ya, -13.4)], (xa + xb - 8, -6, 0), "ashlar", occ=.5)
    prism(m, (6, 24.4, -12), (22, 1.8), 1.8, taper=.99, bottom=True)
    m.haze = .08
    for x, y, a in ((-47, -2, 24), (-41, -2, 17)):        # 難破船の骨と帆柱
        tube(m, [(x, y, 21), (x + 5 * np.sin(np.radians(a)), y + 15 * np.cos(np.radians(a)), 21)], .35, 5, "plank", course=-1)
    for k in range(6):
        tube(m, [(-50 + k * 2.3, -3, 22), (-51 + k * 2.4, 2.0, 23.5), (-50.2 + k * 2.4, 5.6 - .4 * k, 22.6)], .32, 4, "plank", smooth=False, caps=(False, False), course=-1)
    return m


def shore_light():
    """岸の灯鐘の灯。遠景の中の、ただ 1 つの暖色。kit_halo.tres の面。"""
    m = Mesh(982)
    sheet(m, LIGHT_AT, 1, .95)
    sheet(m, LIGHT_AT, 1, 3.6, strength=.45)
    return m
