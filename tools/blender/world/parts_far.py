"""遠景の影: 大鐘楼・鎖の塔 far_tower、沈み街・岸 far_town。材質は kit_far (霧を受けず、裾が自分の霞に溶ける)。
頂点色 R = 明るさ (口の中は暗い)、G = 奥の列ほど大きい霞。単位 m。当たりも影も無い。
"""
import numpy as np

from kit import Mesh, bell, rot, unit
from parts_light import sheet
from shapes import hoop, lathe, tube


class Far(Mesh):
    def __init__(self, seed):
        super().__init__(seed, lambda p: (1, 0, 0))
        self.haze = 0.0

    def face(self, *a, **k):
        i0 = self.count
        super().face(*a, **k)
        for i in range(i0, self.count):
            self.C[i] = np.array([self.C[i][0], self.haze, 0, 1.0])


def prism(m, c, half, h, turn=(0, 0, 0), taper=1.0, top_=True, occ=1.0):
    """下が c の、上へ細くなる角柱。"""
    R, c = rot(*turn), np.asarray(c, float)
    x, z = half
    lo = [c + R @ np.array(p, float) for p in ((-x, 0, z), (x, 0, z), (x, 0, -z), (-x, 0, -z))]
    hi = [c + R @ np.array((p[0] * taper, h, p[1] * taper)) for p in ((-x, z), (x, z), (x, -z), (-x, -z))]
    for i, n in enumerate(((0, 0, 1), (1, 0, 0), (0, 0, -1), (-1, 0, 0))):
        j = (i + 1) % 4
        m.face([lo[i], lo[j], hi[j], hi[i]], R @ np.array(n, float), "ashlar", 0, uv=[(0, 0)] * 4, occ=occ)
    if top_:
        m.face(hi, R @ np.array([0, 1.0, 0]), "ashlar", 0, uv=[(0, 0)] * 4, occ=occ)


def gable(m, c, w, d, wall, roof, yaw=0.0, lean=0.0):
    """切妻の家。棟は X の向き。"""
    R, c = rot(0, yaw, lean), np.asarray(c, float)
    P = lambda x, y, z: c + R @ np.array([x, y, z], float)
    x, z, e = w / 2, d / 2, .5
    F = lambda q, n: m.face([P(*p) for p in q], R @ np.array(n, float), "ashlar", 0, uv=[(0, 0)] * len(q))
    for s in (1, -1):
        F([(-x, -6, s * z), (x, -6, s * z), (x, wall, s * z), (-x, wall, s * z)], (0, 0, s))
        F([(s * x, -6, z), (s * x, -6, -z), (s * x, wall, -z), (s * x, wall + roof, 0), (s * x, wall, z)], (s, 0, 0))
        F([(-x - e, wall - .4, s * (z + e)), (x + e, wall - .4, s * (z + e)), (x + e, wall + roof + .2, 0), (-x - e, wall + roof + .2, 0)], (0, z, s * roof))


def far_tower(v):
    return great_tower() if v == 0 else chain_tower()


def great_tower():
    """大鐘楼。塔そのものが、この国の紋 (鐘の輪郭・大きな口・頂の輪) になっている。輪は欠け、塔は 2 度傾く。"""
    m = Far(970)
    cut = {}

    def rough(t, r, y):                                  # 石の欠け: 縁の高さを少し乱す
        k = (round(t, 3), round(y, 1))
        q = cut.setdefault(k, m.rng.uniform(-1, 1))
        return np.array([r * np.sin(t), y + (q * .5 if 1 < y < 137 else 0), r * np.cos(t)])
    lathe(m, [(29.5, -8, 1), (27.0, 5, 1), (22.5, 15, 1), (18.6, 29, 1), (16.2, 46, 1, 1), (17.6, 48, 1, 1), (17.6, 50.5, 1, 1), (15.6, 52, .8, 1), (14.4, 70, 1), (13.7, 90, 1, 1),
              (16.4, 93, 1, 1), (16.4, 96, 1, 1), (14.6, 97, .8, 1)], 12, "ashlar", bend=rough, smooth=False, phase=np.pi / 12)
    # 控え壁: 裾から胴へ寄りかかる 6 枚。南東の 1 枚は途中で折れている
    for i, a in enumerate(np.radians([0, 52, 112, 180, 243, 306])):
        top_ = 27 if i == 1 else 58 + 6 * (i % 2)
        out, inn = 33.5, 14.5
        d, w = np.array([np.sin(a), 0, np.cos(a)]), np.array([np.cos(a), 0, -np.sin(a)]) * 1.9
        way = [(out, -8), (out - 1.6, 14), (out - 6.0, top_ * .50), (np.interp(top_, [27, 70], [23.5, 17.5]), top_ - (9 if i != 1 else 2)), (inn, top_ + (0 if i != 1 else -6)), (inn, -8)]
        for s in (1, -1):
            m.face([d * r + (0, y, 0) + w * s for r, y in way[:3] + way[-1:]], w * s, "ashlar", 0, uv=[(0, 0)] * 4)
            m.face([d * r + (0, y, 0) + w * s for r, y in way[2:]], w * s, "ashlar", 0, uv=[(0, 0)] * 4)
        for (r0, y0), (r1, y1) in zip(way[:4], way[1:5]):
            m.face([d * r0 + (0, y0, 0) - w, d * r0 + (0, y0, 0) + w, d * r1 + (0, y1, 0) + w, d * r1 + (0, y1, 0) - w], d * (y1 - y0) + np.array([0, r0 - r1, 0]), "ashlar", 0, uv=[(0, 0)] * 4)
    # 鐘の間: 四方に鐘の輪郭の口。向こうの空が抜ける
    hw, y0, y1, th = 14.2, 97.0, 122.0, 2.6
    line = bell(11.4, 10.0, 22.5, legs=3, dome=5, flare=1.8)
    n = len(line)
    for k in range(4):
        R = rot(0, 90 * k, 0)
        for z, s in ((hw, 1), (hw - th, -1)):
            half = hw if s > 0 else hw - th
            Q = lambda x, y: R @ np.array([x, y0 + y, z])
            for i in range(n // 2 - 1):
                for sg in (-1, 1):
                    a, b = line[i], line[i + 1]
                    m.face([Q(sg * half, a[1]), Q(sg * -abs(a[0]) * -1, a[1]), Q(sg * abs(b[0]), b[1]), Q(sg * half, b[1])], R @ np.array([0, 0, s]), "ashlar", 0, uv=[(0, 0)] * 4, occ=1 if s > 0 else .55)
            c = line[n // 2 - 1]
            m.face([Q(-half, c[1]), Q(half, c[1]), Q(half, y1 - y0), Q(-half, y1 - y0)], R @ np.array([0, 0, s]), "ashlar", 0, uv=[(0, 0)] * 4, occ=1 if s > 0 else .55)
        for a, b in zip(line, line[1:]):
            nn = np.array([(a[1] - b[1]), (b[0] - a[0]), 0]) * -1
            m.face([R @ np.array([a[0], y0 + a[1], hw]), R @ np.array([b[0], y0 + b[1], hw]), R @ np.array([b[0], y0 + b[1], hw - th]), R @ np.array([a[0], y0 + a[1], hw - th])], R @ nn, "ashlar", 0, uv=[(0, 0)] * 4, occ=.7)
    # 中に吊った大鐘
    lathe(m, [(6.6, 100.2, .5, 1), (6.7, 101.2, .55, 1), (5.4, 104, .5), (4.7, 108, .5), (4.3, 111, .5), (2.8, 113.4, .5), (0, 114, .5)], 10, "ashlar")
    tube(m, [(-12, 115.6, 0), (12, 115.6, 0)], 1.0, 4, "ashlar", caps=(False, False), occ=.45)
    tube(m, [(0, 113, 0), (0, 116, 0)], .8, 4, "ashlar", caps=(False, False), occ=.45)
    # 屋根: 肩の丸い鐘
    lathe(m, [(14.0, 118.6, .5, 1), (22.8, 118.2, .8, 1), (23.2, 120.6, 1, 1), (19.6, 124.5, 1), (17.0, 131.0, .95, 1), (17.8, 132.0, 1, 1), (16.2, 133.4, .9, 1), (15.0, 139.5, 1), (12.4, 144.2, 1), (7.4, 147.6, 1), (3.0, 148.8, 1, 1), (3.0, 151.4, 1, 1), (0, 151.8, 1)], 12, "ashlar", smooth=False, phase=np.pi / 12)
    a = np.radians(np.linspace(-172, 92, 10))             # 欠けた輪
    tube(m, [(6.6 * np.sin(t), 157.6 - 6.6 * np.cos(t + np.pi), 0) for t in a], np.array([(1.6, 1.8)] * 9 + [(1.0, 1.1)]), 6, "ashlar", smooth=False)
    # 脇の小塔 (西) と、折れた空中の橋 (東)
    c = np.array([-21.5, 0, 5.0])
    lathe(m, [(5.6, -8, 1), (4.7, 20, 1), (4.2, 58, 1, 1), (5.4, 60, 1, 1), (5.4, 64, 1, 1), (4.6, 65, 1), (3.6, 70, 1), (1.6, 73, 1), (0, 73.6, 1)], 8, "ashlar", smooth=False, bend=lambda t, r, y: c + (r * np.sin(t), y, r * np.cos(t)))
    prism(m, (-16, 47, 4.0), (5.0, 1.6), 4.0)
    for x, y, w, h in ((19.5, 36.0, 5.0, 5.0), (27.5, 34.6, 3.4, 6.4), (32.4, 33.4, 1.6, 7.0)):
        prism(m, (x, y, -2), (w, 2.0), 41 - y, taper=.98)
    prism(m, (29.5, -8, -2), (2.6, 2.6), 43, taper=.75)
    for i in range(m.count):                              # 胴を詰めて、頭を大きく見せる (高さは約 150 m)
        y = m.P[i][1]
        m.P[i][1] = y * .87 if 0 < y < 97 else (y - 12.6 if y >= 97 else y)
    m.move((0, 0, 0), (.6, 0, -2.0))
    return m


def chain_tower():
    """鎖の塔。細い角柱の頭に巻き上げの車。太い鎖が、斜めに地面へ張る。"""
    m = Far(971)
    prism(m, (0, -4, 0), (4.4, 4.4), 14, taper=.90)
    prism(m, (0, 10, 0), (3.5, 3.5), 21, taper=.88)
    for x, z, h in ((-2.5, 2.5, 7), (2.5, 2.5, 7), (2.5, -2.5, 5.2), (-2.5, -2.5, 7)):
        prism(m, (x, 31, z), (.75, .75), h, taper=.9)
    prism(m, (0, 30.4, 0), (4.2, 4.2), 1.4)
    prism(m, (-.4, 37.6, 2.4), (4.6, .55), 1.1, (0, 0, 3))
    prism(m, (.2, 37.2, -2.4), (4.0, .55), 1.1, (0, 0, -4))
    hoop(m, (0, 36.2, 0), 3.1, .42, 14, 4, "ashlar", axis=(0, 0, 1), smooth=False)
    for a in np.radians((10, 70, 130)):
        d = np.array([np.cos(a), np.sin(a), 0]) * 3.0
        tube(m, [np.array([0, 36.2, 0]) - d, np.array([0, 36.2, 0]) + d], .20, 3, "ashlar", caps=(False, False), smooth=False)
    for (x, z), sag, r in (((-29, 6), 5.0, .34), ((25, 14), 4.2, .34), ((21, -20), 3.4, .30), ((-14, -24), 3.0, .30)):
        a, b = np.array([np.sign(x) * 2.6, 36.4, 0]), np.array([x, -3, z], float)
        t = np.linspace(0, 1, 9)
        P = [a + (b - a) * q - np.array([0, sag * 4 * q * (1 - q), 0]) for q in t]
        for k in range(8):                                # 輪の並びに見えるよう、太さを 1 つおきに変える
            q = [P[k] + (P[k + 1] - P[k]) * f for f in (0, .25, .5, .75, 1)]
            tube(m, q, [(r, r * .45), (r * .45, r), (r, r * .45), (r * .45, r), (r, r * .45)], 3, "ashlar", caps=(False, False), smooth=False)
    prism(m, (0, 22, 3.3), (1.0, .4), 4.4, occ=.4)
    prism(m, (3.3, 14, 0), (.4, 1.0), 4.0, occ=.4)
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
            gable(m, (x + w / 2, up, z + r.uniform(-2, 2)), d if turned else w, w if turned else d, r.uniform(3.4, 6), r.uniform(3.0, 5.2), 90 if turned else r.uniform(-6, 6), r.uniform(-2.5, 2.5) if row == 0 else 0)
            if r.random() < .55:
                prism(m, (x + w * r.uniform(.2, .8), up + 5, z - 1), (.75, .75), r.uniform(4.5, 7), (0, 0, r.uniform(-5, 5)))
            x += w + r.uniform(-1.0, 2.2)
    m.haze = .30                                          # 街の鐘楼: 尖らず、肩の丸い頭
    prism(m, (24, 0, -6), (3.4, 3.4), 23, taper=.88)
    c = np.array([24, 0, -6])
    lathe(m, [(4.6, 22.6, 1, 1), (4.6, 24, 1, 1), (3.8, 24.4, 1), (3.3, 27, 1), (1.8, 29, 1), (0, 29.6, 1)], 8, "ashlar", smooth=False, bend=lambda t, q, y: c + (q * np.sin(t), y, q * np.cos(t)))
    m.haze = .15
    prism(m, (-31, -3, 6), (1.6, 1.6), 20, (0, 0, 7), taper=.75)                         # 傾いた煙突
    return m


LIGHT_AT = (-6.0, 15.2, 8.0)


def shore():
    """岸。崖の上に小屋と水道橋。灯鐘の灯は別のメッシュ (far_town_b_light)。"""
    m = Far(981)
    r = m.rng
    xs = np.linspace(-60, 60, 25)
    way = np.interp(xs, [-60, -48, -34, -22, -12, 14, 24, 38, 50, 60], [-3, 3, 5, 10, 13, 13, 11, 15, 6, -3])
    jag = way + r.uniform(-.9, .9, 25) * (np.abs(xs - 0) > 14)
    foot = 16 + 3 * np.sin(xs * .13) + r.uniform(-.5, .5, 25)
    for i in range(24):
        a, b = xs[i], xs[i + 1]
        lo = [(a, -8, foot[i] + 4), (b, -8, foot[i + 1] + 4)]
        mid = [(a, jag[i] * .55, foot[i]), (b, jag[i + 1] * .55, foot[i + 1])]
        hi = [(a, jag[i], foot[i] - 3.5), (b, jag[i + 1], foot[i + 1] - 3.5)]
        bk = [(a, jag[i] + .8, -18), (b, jag[i + 1] + .8, -18)]
        for p, q in ((lo, mid), (mid, hi), (hi, bk)):
            q_ = [np.array(k, float) for k in (p[0], p[1], q[1], q[0])]
            nn = np.cross(q_[1] - q_[0], q_[3] - q_[0])
            m.face(q_, nn, "ashlar", 0, uv=[(0, 0)] * 4)
    gable(m, (-16, 13.2, 4), 8, 6, 2.6, 3.0, 12)
    gable(m, (33, 12.0, 3), 8, 6, 2.6, 2.6, -20)
    m.haze = .25                                          # 水道橋: 口が並ぶ帯
    for k in range(6):
        x = -14 + k * 8.0
        prism(m, (x, 10, -12), (1.4, 1.6), 12, taper=.9)
        if k < 5:
            for i, (h0, h1) in enumerate(((3.4, 1.8), (1.8, 1.4), (1.4, 1.8), (1.8, 3.4))):
                a, b = x + 1.0 + i * 1.5, x + 1.0 + (i + 1) * 1.5
                m.face([(a, 25 - h0, -10.6), (b, 25 - h1, -10.6), (b, 25, -10.6), (a, 25, -10.6)], (0, 0, 1), "ashlar", 0, uv=[(0, 0)] * 4)
    prism(m, (6, 24.4, -12), (22, 1.8), 1.8, taper=.99)
    m.haze = .08
    for x, y, a in ((-47, -2, 24), (-41, -2, 17)):        # 難破船の骨と帆柱
        tube(m, [(x, y, 19), (x + 5 * np.sin(np.radians(a)), y + 15 * np.cos(np.radians(a)), 19)], .35, 4, "ashlar", smooth=False)
    for k in range(6):
        tube(m, [(-50 + k * 2.3, -3, 20), (-51 + k * 2.4, 2.0, 21.5), (-50.2 + k * 2.4, 5.6 - .4 * k, 20.6)], .32, 3, "ashlar", smooth=False, caps=(False, False))
    return m


def shore_light():
    """岸の灯鐘の灯。遠景の中の、ただ 1 つの暖色。kit_halo.tres の面。"""
    m = Mesh(982)
    sheet(m, LIGHT_AT, 1, .95)
    sheet(m, LIGHT_AT, 1, 3.6, strength=.45)
    return m
