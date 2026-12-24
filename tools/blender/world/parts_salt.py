"""塩の柱 salt_pillar と結晶の群れ salt_cluster (art.md 8 章 区域 C)、塩の部品で使い回す結晶の道具。

区域 C は環境光だけの部屋が多く、面の向きでは明るさが変わらない。塩の面は、向きごとの明るさを頂点色 R (遮蔽) に焼いておく (lit)。
塩の白: 結晶は層 crystal、塩になった布は salted (kit.gdshader が、暗い所でも白く描く)。salt の画像は角ばった粒の模様なので、大きな面に貼ると石積みに見える。足もとに溜まった塩と、棚からこぼれた塩だけに使う。
柱: 1 束の結晶は同じ向きに傾き、束ごとに傾く向きが変わる。だから、積み木を斜めに積み直したように見える。
"""
import numpy as np

from kit import Mesh, unit
from shapes import lathe

UP = np.array([0., 1, 0])


def lit(n, gain=1.0):
    """面の向きの明るさ。上を向く面と、手前の右を向く面が明るい。"""
    return float(np.clip((.66 + .34 * max(n[1], 0) - .26 * max(-n[1], 0) + .18 * n[0] + .13 * n[2]) * gain, .10, 1))


def lean(azimuth, tilt):
    """真上から tilt 度、azimuth 度 (0 = +Z、90 = +X) の向きへ倒した向き。"""
    a, t = np.radians([azimuth, tilt])
    return np.array([np.sin(t) * np.sin(a), np.cos(t), np.sin(t) * np.cos(a)])


def prism(m, base, way, long, r, sides=6, cap=.9, skew=.5, root=.45, taper=.92, flat=False, foot=False, gain=1.0, low=None):
    """角柱の結晶。base から way の向きへ long m。cap = 先の尖りの長さ (r の何倍か)、skew = 先の斜めさ。flat = 折れて先がない。
    root = 付け根の暗さ。foot = 裏も閉じる (破片)。low(y) = 高さごとの暗さ。面の数は sides * 3 (尖った時)。"""
    g = m.rng
    way, base = unit(way), np.asarray(base, float)
    e = unit(np.cross(way, (0, 0, 1) if abs(way[2]) < .9 else (1, 0, 0)))
    f = np.cross(way, e)
    a = g.uniform(0, 6.28) + (np.arange(sides) + g.uniform(-.16, .16, sides)) * 2 * np.pi / sides
    ring = [(e * np.cos(t) + f * np.sin(t)) * g.uniform(.90, 1.08) for t in a]
    cut = g.uniform(0, 6.28)
    cap = min(cap * r, long * .6)
    top = [long - cap * (1 + skew * np.cos(t - cut)) - (g.uniform(0, .5) * r if flat else 0) for t in a]
    R0 = [base + q * r * taper for q in ring]
    R1 = [base + q * r + way * h for q, h in zip(ring, top)]
    apex = base + way * long + (e * np.cos(cut) + f * np.sin(cut)) * r * -.35 * skew
    su, sv, wide = *g.uniform(0, 1, 2), 2 * np.pi * r / sides / 4
    dim = low or (lambda y: 1.0)

    def put(pts, n, uv, occ):
        o = lit(n, gain)
        m.face(pts, n, "crystal", 0, uv=uv, occ=[o * w * dim(p[1]) for p, w in zip(pts, occ)], wet=.1)
    for i in range(sides):
        j = (i + 1) % sides
        n = np.cross(R0[j] - R0[i], R1[i] - R0[i])
        n = unit(n if n @ (ring[i] + ring[j]) > 0 else -n)
        put([R0[i], R0[j], R1[j], R1[i]], n, [(su + i * wide, sv), (su + (i + 1) * wide, sv), (su + (i + 1) * wide, sv - top[j] / 4), (su + i * wide, sv - top[i] / 4)], [root, root, 1, 1])
        if not flat:
            n = np.cross(R1[j] - R1[i], apex - R1[i])
            n = unit(n if n @ (ring[i] + ring[j] + way) > 0 else -n)
            put([R1[i], R1[j], apex], n, [(su + i * wide, .2), (su + (i + 1) * wide, .2), (su + (i + .5) * wide, .2 + cap / 4)], [1.05, 1.05, 1.15])
    ends = ([(R1, way)] if flat else []) + ([(R0, -way)] if foot else [])
    for R, n in ends:
        put(R, n, [(.5 + q @ e * .25 * r, .5 + q @ f * .25 * r) for q in ring], [.9] * sides)


def mound(m, r, h, sides=9, off=(0, 0), layer="salt", y0=-.03):
    """足もとに溜まった塩。裾は床へ消える。"""
    j = {}

    def bend(t, rr, y):
        q = j.setdefault((round(t / 6.2832 * sides) % sides, round(rr, 3)), m.rng.uniform(-1, 1, 2))
        k = rr * (1 + .22 * q[0]) if rr > .01 else 0
        return np.array([off[0] + k * np.sin(t), y + (.25 * h * q[1] if y > 0 and rr > .01 else 0), off[1] + k * np.cos(t)])
    lathe(m, [(r, y0, .62), (r * .62, h * .6, .80), (0, h, .75)], sides, layer, bend=bend, turns=r * 1.5, smooth=False, salt=.6, wet=.1)


# --- 塩の柱 --------------------------------------------------------------------
STUMP = 11                                                # 根元の結晶の数。折れる前と後で、床の上の位置がそろう


def pillar_foot(m, broken):
    """根元。折れた後は 0.3 m より低い切り株だけが残る。結晶の生える所は同じ。"""
    keep, m.rng = m.rng, np.random.default_rng(4100)
    g = np.random.default_rng(4101)
    for k in range(STUMP):
        az = k * 360 / STUMP + g.uniform(-12, 12)
        far, r, long, tilt = g.uniform(.30, .44), g.uniform(.13, .20), g.uniform(.55, 1.05), g.uniform(22, 44)
        d = lean(az, 90)
        if broken:                                          # 縁の低い切り株。先はどれも 0.28 m より下
            prism(m, d * far * 1.05 + (0, -.10, 0), lean(az, tilt * .8), g.uniform(.26, .36) / np.cos(np.radians(tilt * .8)), r * 1.1, 5, flat=True, skew=.35, cap=.4, root=.6)
        else:
            prism(m, d * far * .75 + (0, -.12, 0), lean(az, tilt), long, r, 5, root=.55)
    mound(m, .80, .05 if broken else .16, 11)
    m.rng = keep


def bundle(m, y, az, tilt, long, r, count, spread, gain=1.0, center=(0, 0), sides=5):
    """同じ向きに傾いた結晶の束。真ん中の 1 本が太い。"""
    g, way = m.rng, lean(az, tilt)
    c = np.array([center[0], y, center[1]]) - way * long * .5
    prism(m, c, way, long * 1.05, r * 1.25, 6, root=.55, gain=gain)
    for k in range(count):
        a = az + k * 360 / count + g.uniform(-14, 14)
        side = lean(a, 90) * spread * g.uniform(.80, 1.12)
        prism(m, c + side + UP * g.uniform(-.22, .22) * long, unit(way + lean(a, 90) * g.uniform(-.02, .07)), long * g.uniform(.72, 1.0), r * g.uniform(.75, 1.12), sides, root=.38, gain=gain)


def crown_fan(m, y, count, tilt, long, r, base=.12):
    """天井へ枝分かれする結晶。先は天井の中へ入る。"""
    g = m.rng
    for k in range(count):
        az = k * 360 / count + g.uniform(-14, 14)
        t = g.uniform(*tilt)
        prism(m, lean(az, 90) * base + (0, y + g.uniform(-.25, .2), 0), lean(az, t), long / np.cos(np.radians(t)) * g.uniform(.86, 1.05), r * g.uniform(.8, 1.2), 5, root=.42, gain=.92)


def core(m, prof, sides=6):
    j = {}

    def bend(t, r, y):
        q = j.setdefault((round(t / 6.2832 * sides) % sides, round(y, 2)), m.rng.uniform(-1, 1))
        return np.array([r * (1 + .12 * q) * np.sin(t), y, r * (1 + .12 * q) * np.cos(t)])
    lathe(m, [(r, y, .16) for r, y in prof], sides, "crystal", bend=bend, turns=.75, smooth=False, wet=.1)


def stone_shaft(m):
    """塩に飲まれた、元の石の柱。共通の柱 (pillar_6) と同じ太さの八角で、頂は逆さの鐘。"""
    s = lambda p: (1.0, .25, .35 + .5 * max(0, 1 - p[1] / 1.4))
    keep, m.shade = m.shade, s
    m.rings(8, [(.52, -.05, .5), (.50, .34, .9), (.40, .42, .55), (.375, .50, .8), (.36, 3.0, 1.0), (.37, 5.10, .9), (.42, 5.16, .6), (.40, 5.26, .8), (.52, 5.62, .8), (.66, 5.90, .9), (.66, 6.0, .7)], "ashlar")
    m.shade = keep


def salt_pillar(v):
    """塩の柱。a = 太い 1 本、b = 細い 1 本が寄り添って根もとと上でつながる、c = 石の柱が片側から塩に飲まれている。原点は床、天井 6 m。"""
    m = Mesh(4110 + v)
    g = m.rng
    if v < 2:
        pillar_foot(m, False)
        core(m, [(.34, 0), (.28, 1.8), (.24, 3.6), (.26, 5.0), (.46, 6.0)])
        slope = [(.85, 200, 13, 1.75, .250, 5, .33), (1.90, 320, 17, 1.65, .235, 5, .31), (2.90, 85, 19, 1.55, .220, 5, .29), (3.80, 230, 17, 1.50, .205, 5, .28), (4.65, 20, 14, 1.40, .200, 5, .28)] if v == 0 else \
                [(.90, 60, 11, 1.85, .220, 5, .29), (2.10, 190, 20, 1.85, .205, 5, .27), (3.30, 330, 18, 1.75, .190, 5, .26), (4.45, 120, 14, 1.60, .185, 5, .26)]
        for y, az, tilt, long, r, count, spread in slope:
            bundle(m, y, az, tilt, long, r, count, spread)
        if v == 1:                                          # 寄り添う細い柱
            for y, az, long, r, x in ((.65, 80, 1.5, .13, .56), (1.80, 300, 1.5, .12, .54), (2.85, 255, 1.4, .11, .42)):
                bundle(m, y, az, 9, long, r, 2, .11, .92, (x, .16), 5)
        crown_fan(m, 5.10, 7, (32, 50), 1.05, .19, .16)       # 外へ開く
        crown_fan(m, 4.90, [4, 3][v], (8, 20), 1.25, .22, .16)
    else:
        stone_shaft(m)
        for k in range(24):                                 # −X の側から巻き上がる結晶。上へ行くほど細くまばら
            y = [.0, .15, .35, .6, .9, 1.25][k % 6] + [0, .95, 1.75, 2.45][k // 6]
            az = 270 + g.uniform(-95, 95) * (1 - .10 * (k // 6))
            prism(m, lean(az, 90) * .24 + (0, y - .1, 0), lean(az + g.uniform(-25, 25), g.uniform(14, 30)), g.uniform(.6, 1.15) * (1 - .10 * (k // 6)), g.uniform(.11, .19) * (1 - .10 * (k // 6)), 5, root=.5)
        for k in range(8):                                  # 天井から柱頭へ下りてくる塩
            az = 270 + g.uniform(-100, 100)
            prism(m, lean(az, 90) * g.uniform(.30, .58) + (0, 6.1, 0), lean(az, 180 - g.uniform(3, 14)), g.uniform(.5, 1.25), g.uniform(.09, .15), 5, root=.6, cap=2.2)
        mound(m, .92, .20, 11, (-.16, 0))
    return m


def pillar_broken():
    """折れた後の根元。高さ 0.3 m まで。縁へ向けて低くなる。"""
    m = Mesh(4120)
    pillar_foot(m, True)
    g = m.rng
    for k in range(6):
        prism(m, lean(k * 60, 90) * (.13 if k else 0) + (0, -.08, 0), lean(g.uniform(0, 360), 8), g.uniform(.33, .38), .15, 5, flat=True, skew=.3, cap=.4, root=.7)
    return m


def pillar_hang():
    """天井 9 m の部屋で、柱の上へ継ぐ塩。y 5.2〜9.0。柱の枝を包み、上へ広がって天井に着く。柱が折れても、つららとして残る。"""
    m = Mesh(4130)
    g = m.rng
    core(m, [(.20, 5.75), (.40, 6.3), (.32, 7.4), (.80, 9.05)])
    for y, n, r, long, wide, out in ((6.60, 6, .23, 1.35, .42, 5), (7.80, 4, .24, 1.6, .28, 7), (9.10, 5, .27, 1.65, .72, 17)):      # 下を向いた束
        for k in range(n):
            az = k * 360 / n + g.uniform(-15, 15)
            way = lean(az, 180 - g.uniform(0, out)) if y < 9 else lean(az + 180, 180 - g.uniform(8, out + 10))
            prism(m, lean(az, 90) * wide * g.uniform(.8, 1.1) + (0, y, 0), way, long * g.uniform(.62, 1.0), r * g.uniform(.75, 1.15), 5, root=.62, cap=1.9, gain=1.08)
    return m


# 破片 8: (太さ, 長さ, 柱の中での高さ・向き・傾き, 床で止まる場所 (距離, 向き), 寝かせる向き, 面の数)
SHARDS = [(.27, 1.25, 1.10, 20, 12, 1.55, 25, 70, 6), (.24, 1.05, 2.00, 150, 16, 1.90, 118, 200, 6), (.25, .85, 2.90, 270, 14, 1.35, 205, 310, 6), (.20, .95, 3.80, 60, 18, 2.35, 290, 20, 5),
          (.19, .62, .75, 215, 25, 1.25, 330, 150, 5), (.17, .55, 1.60, 320, 30, 2.05, 68, 100, 5), (.15, .42, 2.45, 95, 22, 1.70, 160, 260, 5), (.14, .32, 3.35, 190, 35, 2.45, 238, 45, 5)]


def pillar_shard(i):
    """破片。原点は真ん中、長さは Y。両端が折れている。"""
    r, long, *_, sides = SHARDS[i]
    m = Mesh(4140 + i)
    prism(m, (0, -long / 2, 0), UP, long, r, sides, flat=i % 3 != 1, foot=True, skew=.6, cap=.8, root=.95, taper=[.86, 1.02, .92, .80, 1.0, .84, .95, .88][i])
    return m


def shard_places():
    """[(柱の中の位置, 向き), (床で止まる位置, 向き)]。向きは Godot の rotation_degrees (Y → X → Z)。"""
    out = []
    for r, long, y, az, tilt, far, where, yaw, sides in SHARDS:
        p, q = lean(az, 90) * .16 + (0, y, 0), lean(where, 90) * far
        rest = r * np.cos(np.pi / sides) * .93                # 平らな面が床に着く高さ。少し沈める
        out.append(((p, (tilt, az, 0)), (q + (0, rest, 0), (90, yaw, 0))))
    return out


# --- 結晶の群れ -----------------------------------------------------------------
# (向き, 傾き, 長さ, 太さ, 根もとの場所 x, z)。先頭がいちばん長い 1 本で、25 度傾く
CLUSTERS = [
    # a: 真ん中から開く
    [(70, 25, 1.30, .15, -.12, .02), (250, 14, .95, .14, -.16, -.10), (160, 30, .85, .12, .02, -.20), (340, 33, .78, .12, -.06, .20), (30, 46, .66, .10, .14, .22), (110, 50, .62, .11, .22, -.06),
     (210, 48, .58, .10, -.20, -.24), (285, 52, .60, .10, -.30, .06), (5, 12, .60, .11, .10, .06), (185, 62, .42, .08, .02, -.34), (60, 66, .40, .08, .34, .20)],
    # b: 壁ぎわ。みな +Z へ傾き、奥 (−Z) が高い
    [(12, 25, 1.22, .16, .06, -.30), (350, 16, 1.12, .13, -.24, -.36), (30, 20, .90, .13, .32, -.34), (345, 38, .80, .12, -.10, -.12), (20, 44, .70, .11, .20, -.06), (320, 40, .66, .11, -.44, -.22),
     (50, 42, .62, .10, .52, -.20), (0, 58, .52, .10, .02, .10), (335, 60, .42, .08, -.34, .06), (28, 64, .40, .08, .38, .10)],
    # c: 低く広い。いちばん長い 1 本は折れて、横に寝ている
    [(135, 25, .74, .17, -.16, .10), (300, 28, .62, .13, -.34, .16), (35, 34, .58, .13, .08, .26), (200, 40, .52, .12, -.14, -.22), (90, 52, .50, .11, .22, .02), (250, 58, .46, .10, -.42, -.10),
     (340, 56, .44, .10, -.14, .40), (165, 60, .40, .09, .16, -.32), (60, 64, .36, .08, .42, .26)],
]


def salt_cluster(v):
    """六角の結晶の群れ。高さ 1.2 m まで。原点は床。"""
    m = Mesh(4200 + v)
    g = m.rng
    for i, (az, tilt, long, r, x, z) in enumerate(CLUSTERS[v]):
        prism(m, (x, -.06, z), lean(az, tilt), long, r, 6, root=.40, flat=v == 2 and i == 0, skew=.55, cap=1.15, low=lambda y: .72 + .28 * min(1, max(0, y) / .35))
    if v == 2:                                              # 折れて落ちた先
        prism(m, (.10, .115, -.10), lean(118, 87), .64, .135, 6, root=.95, foot=True, low=lambda y: .75 + .25 * min(1, max(0, y) / .2))
    for k in range(9):                                      # 床から出たばかりの芽
        az = k * 40 + g.uniform(-15, 15)
        d = g.uniform(.44, .66)
        prism(m, lean(az, 90) * d + ((0, -.03, -.08) if v == 1 else (0, -.03, 0)), lean(az, g.uniform(10, 50)), g.uniform(.14, .27), g.uniform(.04, .065), 5, root=.6)
    mound(m, [.52, .56, .60][v], [.10, .12, .09][v], 9, [(0, 0), (.02, -.14), (0, 0)][v])
    return m
