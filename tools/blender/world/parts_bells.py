"""灯鐘 rest_bell と、打ち直す鐘 toll_bell (art.md 8 章)。寸法と座標は kit.py の決まり。

灯鐘: 流木の肋材 2 本が、この国の紋 (鐘の輪郭と頂の輪) を描く。その中に、灯籠のように窓を切った小さな鐘を吊る。
      灯は火でなく、鐘の舌そのもの。眠っている間は塩が窓と口を塞ぐ (rest_bell_crust)。
三つの鐘: 三本足の鉄の枠と、釣り鐘を突く丸太。胴の印だけが A・B・C で違う。
"""
import numpy as np

from kit import Mesh, top, unit
from parts_light import sheet
from shapes import box_faces, hoop, lathe, put_faces, radius_at, ribbon, tube

def dais_shade(p):
    y, r = p[1], np.hypot(p[0], p[2])
    return .72 + .28 * min(1, max(0, y) / .16), max(.25, .9 - y), .40


def wedge_top(m, r0, r1, y, cuts, drop=.030, bevel=.022, **kw):
    """円い段の上の面。r0 = 0 なら扇、そうでなければ輪を cuts の角度 (度) で割る。"""
    a = np.radians(cuts)
    P = top(y)
    for i in range(len(a)):
        b0, b1 = a[i], a[(i + 1) % len(a)] + (2 * np.pi if i == len(a) - 1 else 0)
        t = np.linspace(b0, b1, max(2, int(round((b1 - b0) / .42)) + 1))
        outer = [(r1 * np.cos(x), r1 * np.sin(x)) for x in t]
        inner = [(r0 * np.cos(x), r0 * np.sin(x)) for x in (b1, b0)] if r0 > 0 else [(0.0, 0.0)]
        # 輪の側は凹むので、内側は 2 点の弦にする (底の面が下に見える)
        m.stone(P, outer + inner, m.rng.uniform(-.006, .004), -drop, bevel, layer="slab", tilt=.004, chip={0: .07} if i == 1 else {}, dark=.5, **kw)


# --- 灯鐘 -------------------------------------------------------------------
AXLE = 2.30                       # 鐘の回る軸の高さ
LIP = -1.08                       # 軸から見た口の高さ
BELL = [(.445, LIP, .9, 1), (.450, LIP + .035, 1, 1), (.418, LIP + .10, 1, 0), (.372, LIP + .20, .95, 1), (.382, LIP + .215, 1, 1), (.366, LIP + .25, .8, 1),
        (.336, LIP + .33, .95, 0), (.318, LIP + .40, .9, 1),       # この上が窓の帯
        (.300, LIP + .69, .9, 1), (.312, LIP + .705, 1, 1), (.298, LIP + .735, .8, 1), (.262, LIP + .80, 1, 0), (.185, LIP + .855, 1, 0), (.10, LIP + .875, .9, 0), (0, LIP + .88, .8, 0)]
WIN = 7                           # BELL の、窓のある帯
SIDES = 16
WINDOW = np.array([(-.84, .05), (.84, .05), (.76, .60), (.40, .95), (-.40, .95), (-.76, .60)])
IN = [(.425, LIP + .002, .9, 1), (.375, LIP + .12, .7, 0), (.300, LIP + .33, .55, 0), (.255, LIP + .66, .45, 0), (.16, LIP + .80, .4, 0), (0, LIP + .82, .4, 0)]


def metal_shade(p):
    return 1.0, .35, .12


def window_pt(i, u, v, lift=0.0):
    """窓の帯の、区画 i の中の点 (u = -1..1、v = 0..1)。"""
    (r0, y0, *_), (r1, y1, *_) = BELL[WIN], BELL[WIN + 1]
    a0, a1 = i * 2 * np.pi / SIDES, (i + 1) * 2 * np.pi / SIDES
    r, y = r0 + (r1 - r0) * v + lift, y0 + (y1 - y0) * v
    A, B = [np.array([r * np.sin(t), y, r * np.cos(t)]) for t in (a0, a1)]
    return A + (B - A) * (u + 1) / 2


def windows():
    return [i for i in range(SIDES) if i % 2 == 0]


def rest_bell_bell():
    """鐘と横木と、綱を引く腕。原点 = 回る軸 (X の向き)。"""
    m = Mesh(700, metal_shade)
    win = windows()
    lathe(m, BELL, SIDES, "brass", skip=lambda i, k: k == WIN and i in win, turns=.75)
    lathe(m, IN, SIDES, "brass", inside=True, turns=.5, occ=.7)
    lathe(m, [(IN[0][0], LIP, .7, 1), (BELL[0][0], LIP, .9, 1)], SIDES, "brass", turns=.75)
    for i in win:
        t = (i + .5) * 2 * np.pi / SIDES
        out = np.array([np.sin(t), 0, np.cos(t)])
        hole = [window_pt(i, u, v) for u, v in WINDOW]
        deep = [window_pt(i, u * .97, v, -.026) for u, v in WINDOW]
        frame = [window_pt(i, u, v) for u, v in ((-1, 0), (1, 0), (1, .62), (1, 1), (-1, 1), (-1, .62))]
        uv = lambda p: (np.arctan2(p[0], p[2]) / (2 * np.pi) * .75, -p[1] / 4)
        for k in range(6):
            j = (k + 1) % 6
            q = [frame[k], frame[j], hole[j], hole[k]]
            m.face(q, [unit((p[0], 0, p[2])) for p in q], "brass", 0, uv=[uv(p) for p in q], wear=[0, 0, 1, 1], occ=.95)
            q = [hole[k], hole[j], deep[j], deep[k]]
            c = np.mean(hole, 0)
            m.face(q, c - (hole[k] + hole[j]) / 2, "brass", 0, uv=[(.1, .1), (.12, .1), (.12, .11), (.1, .11)], occ=[.9, .9, .4, .4])
        m.face(deep, out, "iron", 0, uv=[(.3, .3 + .01 * k) for k in range(6)], occ=.20)
    top_y = BELL[-1][1]
    for s in (-1, 1):                                    # 吊り輪
        hoop(m, (s * .055, top_y + .045, 0), (.055, .075), .020, 8, 4, "brass", axis=(1, 0, .25 * s))
    # 横木: 鐘を抱く太い木。両端は鉄の帯
    put_faces(m, box_faces((.62, .17, .19), .030, m.rng, .03), (0, .015, 0), layers=("plank", "plank", "plank"), shift=(.095 - .11, 0), tag=.1)
    for x in (-.20, .20):
        put_faces(m, box_faces((.055, .195, .215), .012, m.rng, .0), (x, .015, 0), layers=("iron",) * 3, tag=.12)
    # 腕: 横木から手前へ伸び、先の輪に綱が付く
    tube(m, [(0, .06, .05), (0, .17, .30), (0, .20, .52), (0, .17, .66)], [(.028, .030), (.024, .028), (.020, .024), (.018, .020)], "box", "iron", up=(0, 1, 0), tag=.05)
    hoop(m, (0, .12, .675), .042, .012, 8, 3, "iron", axis=(1, 0, 0))
    return m


ROPE_AT = (0, .085, .675)          # 軸から見た、綱の付け根


def rest_bell_rope():
    """引き綱。原点 = 付け根。下の端は胸の高さ。"""
    m = Mesh(701, lambda p: (1, .5, .25))
    path = [(0, 0, 0), (.006, -.28, .008), (-.004, -.62, .004), (.004, -.90, .008), (0, -1.02, .004)]
    tube(m, path, .017, 5, "rope", tag=.1, along=1.0)
    lathe(m, [(.012, -1.20, .7), (.050, -1.17, .9), (.030, -1.075, .8), (.046, -1.045, 1), (.040, -1.005, 1), (.014, -.975, .8)], 7, "rope", turns=.4, vscale=1.0, tag=.2)
    return m


CLAP = LIP + .035                  # 舌の玉の中心の高さ


def rest_bell_clapper():
    """舌。眠っている間は、くすんだ鉄の玉。原点 = 回る軸。"""
    m = Mesh(702, lambda p: (.8, .4, .3))
    tube(m, [(0, LIP + .80, 0), (0, CLAP + .08, 0)], .016, 5, "iron", caps=(False, False))
    lathe(m, [(0, CLAP - .115, .8), (.060, CLAP - .092, 1), (.088, CLAP - .035, 1), (.080, CLAP + .030, .9), (.045, CLAP + .085, .8), (.016, CLAP + .12, .7)], 8, "iron", turns=.25)
    return m


def rest_bell_glow():
    """灯。窓の奥・胴の内側・舌を包む柔らかい光。頂点色 R = 強さ。原点 = 回る軸。"""
    m = Mesh(703)
    for i in windows():
        t = (i + .5) * 2 * np.pi / SIDES
        m.face([window_pt(i, u * .96, v, -.021) for u, v in WINDOW], (np.sin(t), 0, np.cos(t)), "brass", 0, uv=[(0, 0)] * 6, occ=[1.0, 1.0, .86, .66, .66, .86])
    inner = [(max(r - .006, 0), y, o) for (r, y, *_), o in zip(IN[1:], (.30, .62, .80, .85, .85))]
    lathe(m, inner, SIDES, "brass", inside=True)
    lathe(m, [(IN[0][0] - .004, LIP + .006, .05), inner[0]], SIDES, "brass", inside=True)
    lathe(m, [(0, CLAP - .128, 1.25), (.068, CLAP - .102, 1.25), (.098, CLAP - .038, 1.2), (.090, CLAP + .032, 1.1), (.052, CLAP + .092, 1.0), (.018, CLAP + .15, .9), (.018, LIP + .6, .8)], 10, "brass")
    m.C = [np.array([c[0], 0, 0, 1]) for c in m.C]
    return m


def rest_bell_halo():
    """にじみ。UV2.y = 1 は、いつもカメラを向く円 (UV = 中心からの -1..1、頂点色 G = 半径 m / 4)。0 は口からこぼれる光の筒 (頂点色 R = 強さ)。
    原点 = 回る軸。"""
    m = Mesh(704)
    lathe(m, [(.86, .40 - AXLE, 0), (.62, .86 - AXLE, .35), (.43, LIP, .9)], 14, "ashlar", vscale=0)
    m.C = [np.array([c[0], 0, 0, 1]) for c in m.C]
    m.UV2 = [(0, 0)] * m.count
    sheet(m, (0, CLAP + .15, 0), 1, 1.7)
    return m


def rib(m, s, z, seed):
    """流木の肋材 1 本。裾が開き、肩が丸く、頂で相手と交わる。鐘の輪郭そのもの。"""
    way = np.array([(.945, .20), (.895, .52), (.850, .95), (.835, 1.40), (.825, 1.80), (.775, 2.14), (.640, 2.42), (.420, 2.62), (.170, 2.745), (-.10, 2.80), (-.27, 2.795)])
    n = len(way)
    r = np.random.default_rng(seed)
    P = [(s * x + r.uniform(-.008, .008), y, z * (1 - .15 * k / n) + r.uniform(-.008, .008)) for k, (x, y) in enumerate(way)]
    w = np.interp(np.arange(n), [0, 3, 7, n - 1], [.115, .092, .078, .042])
    d = np.interp(np.arange(n), [0, 3, 7, n - 1], [.140, .120, .095, .048])
    occ = np.interp(np.arange(n), [0, 1, 2], [.55, .85, 1.0])
    tube(m, P, np.stack([w, d], 1), "box", "plank", up=(0, 0, 1), plank=seed % 14, tag=(seed % 7 - 3) / 20, occ=occ, chamfer=.34)
    return P


def rest_bell_base():
    """台・肋材・軸受け・頂の輪・ひざまずく石。動かない部分の全部。"""
    m = Mesh(710, dais_shade)
    # 台: 円い石 2 段。上の段の中央は、光を受ける浅い皿
    lathe(m, [(1.00, -.06, .5), (1.00, .155, 1, 1), (.972, .185, 1, 1), (.80, .170, .45, 1)], 16, "slab", turns=1.5, smooth=False)
    lathe(m, [(.835, .150, .35), (.830, .345, 1, 1), (.800, .378, 1, 1), (.70, .345, .5, 1)], 16, "slab", turns=1.25, smooth=False)
    wedge_top(m, .40, .805, .380, [8, 66, 128, 176, 239, 301], salt=.35, wet=.4)
    lathe(m, [(.505, .372, .5), (.490, .402, 1, 1), (.405, .404, 1, 1), (.375, .380, .8), (.22, .340, .7), (0, .328, .75)], 16, "slab", turns=.75, wet=1.0, salt=.10, face=1)
    # 肋材と、根元を挟む石
    for s, z, k in ((-1, .075, 3), (1, -.075, 8)):
        rib(m, s, z, k)
        put_faces(m, box_faces((.36, .34, .50), .05, m.rng, .07), (s * .925, .30, z * .6), (0, 6 * s, 3 * s), floor=.15, tag=.2 * s)
        for y in (.60, .72):                              # 鉄の帯
            hoop(m, (s * .888, y, z * .97), (.118, .150) if y < .7 else (.114, .146), .018, 6, 3, "iron", axis=(-s * .1, 1, 0))
    # 頂: 縄で縛り、真鍮の輪を立てる (紋の頂の輪)
    for x, a in ((-.05, .30), (.0, -.25), (.05, .1)):
        hoop(m, (x, 2.775, 0), (.165, .115), .022, 6, 4, "rope", axis=(1, a * .4, a))
    hoop(m, (0, 3.000, 0), .115, .024, 12, 5, "brass", axis=(0, 0, 1))
    tube(m, [(0, 2.80, 0), (0, 2.895, 0)], .030, 6, "brass")
    # 軸: 肋材から肋材へ渡した鉄の棒と、受け
    tube(m, [(-.78, AXLE, .06), (-.30, AXLE, 0)], .026, 6, "iron", up=(0, 1, 0))
    tube(m, [(.30, AXLE, 0), (.78, AXLE, -.06)], .026, 6, "iron", up=(0, 1, 0))
    for s in (-1, 1):
        put_faces(m, box_faces((.075, .16, .15), .018, m.rng, .02), (s * .655, AXLE + .01, -s * .045), layers=("iron",) * 3, tag=.1)
    # 巡礼が結んだ小さな鐘
    for x, y, z, l, k in ((-.56, 2.44, .0, .34, 2), (-.70, 2.26, .02, .62, 1), (.58, 2.42, -.10, .50, 0), (.69, 2.24, -.12, .22, 2)):
        z += .10
        tube(m, [(x, y, z), (x + .004, y - l, z)], .006, 3, "rope", caps=(False, False), along=1.0)
        w = .056 + .010 * (k % 3)
        lathe(m, [(w, y - l - w * 1.9, .6), (w * .72, y - l - w * 1.2, 1), (w * .60, y - l - w * .5, 1), (0, y - l, .9)], 6, "brass", turns=.25, tag=k / 12 - .2)
    # ひざまずく石: 膝で擦り減った低い石。印は rest_bell_marks
    P = top()
    pad = [(-.50, 1.13), (.47, 1.10), (.54, 1.46), (.40, 1.80), (-.43, 1.83), (-.55, 1.50)]
    m.stone(P, pad, .040, -.02, .030, layer="ashlar", tilt=.002, groove_salt=1.0, chip={1: .06}, salt=.05)
    return m


def rest_bell_marks():
    """ひざまずく石の、鐘の印と波。"""
    m = Mesh(711)
    for k, x0, x1, z0, z1, a, b in ((0, -.20, .20, 1.20, 1.60, 0, 1), (2, -.40, 0, 1.63, 1.71, .435, .565), (2, 0, .40, 1.63, 1.71, .435, .565)):
        m.face([(x0, .0435, z0), (x1, .0435, z0), (x1, .0435, z1), (x0, .0435, z1)], (0, 1, 0), "slab", 0,
               uv=[((k % 4 + u) / 4, (k // 4 + v) / 4) for u, v in ((0, a), (1, a), (1, b), (0, b))])
    m.C = [np.array([.62, .68, .66, .95]) for _ in m.C]
    return m


def crystal(m, at, long, r, lean, sides=5, base=True, tag=0.0, **kw):
    """塩の結晶 1 本。先は斜めに切れる。lean = (x, z) への傾き (度)。"""
    i0 = m.count
    k = m.rng.uniform(.55, .75)
    j = m.rng.uniform(.8, 1.15, 3)
    lathe(m, [(r * .9, 0, .55), (r * j[0], long * .30, .9, 1), (r * .82 * j[1], long * k, 1, 1), (0, long, 1)], sides, "salt", turns=.25, smooth=False, tag=tag, phase=m.rng.uniform(0, 6), **kw)
    m.move(at, (lean[1], m.rng.uniform(0, 360), -lean[0]), i0)


def rest_bell_crust():
    """眠りの塩。窓と口を塞ぎ、鐘と台をつないで止める。初めて打つと砕けて消える。原点 = 床の中心。"""
    m = Mesh(712, lambda p: (1, .1, 1))
    r = m.rng
    for i in windows():                                   # 窓を塞ぐ塩の栓
        c = np.mean([window_pt(i, u, v, .030) for u, v in WINDOW], 0) + r.uniform(-.008, .008, 3)
        w = [window_pt(i, u * r.uniform(1.05, 1.4), v * 1.12 - .06, .004) for u, v in WINDOW]
        for k in range(6):
            n = np.cross(w[(k + 1) % 6] - w[k], c - w[k])
            m.face([w[k], w[(k + 1) % 6], c], n if n @ (c[0], 0, c[2]) > 0 else -n, "salt", 0, uv=[(w[k][0], w[k][1]), (w[k][0] + .1, w[k][1]), (c[0], c[1])], occ=[.8, .8, 1], tag=i / 40)
    cap_ = {}

    def snow(t, rr, y):                                   # 肩に積もった塩
        k = round(t / (2 * np.pi) * 16) % 16
        q = cap_.setdefault(k, r.uniform(-.09, .03))
        y = y + (q if rr > .30 else 0)
        rr = radius_at(BELL, y) + (.004 if rr > .30 else .016) if rr > .01 else 0
        return np.array([rr * np.sin(t), y, rr * np.cos(t)])
    lathe(m, [(.31, LIP + .70, .9, 1), (.29, LIP + .755, 1), (.185, LIP + .86, 1), (0, LIP + .90, 1)], 16, "salt", bend=snow, turns=1)
    jag = {}

    def skin(t, rr, y):
        k = (round(t / (2 * np.pi) * 14) % 14, round(y, 3))
        q = jag.setdefault(k, r.uniform(-1, 1, 2))
        f = 0 if rr < .01 else 1
        return np.array([(rr + q[0] * .030 * f) * np.sin(t), y + q[1] * .040 * f, (rr + q[0] * .030 * f) * np.cos(t)])
    lathe(m, [(0, LIP - .20, .6), (.20, LIP - .15, .7, 1), (.40, LIP - .07, .9, 1), (.485, LIP + .02, 1, 1), (.462, LIP + .10, 1, 1), (.40, LIP + .165, .9)], 14, "salt", bend=skin, smooth=False, turns=1)
    for i in range(m.count):
        m.P[i] = m.P[i] + np.array([0, AXLE, 0])
    for a, rr, l, w in ((.3, .38, .62, .050), (1.25, .33, .74, .060), (2.2, .41, .46, .042), (3.1, .36, .80, .066), (4.05, .40, .56, .046), (5.2, .34, .70, .058)):
        i0 = m.count                                      # 口から垂れる塩の氷柱
        lathe(m, [(w, 0, 1, 1), (w * .75, l * .35, 1), (w * .40, l * .75, 1), (0, l, 1)], 5, "salt", turns=.25, smooth=False, tag=a / 20)
        m.move((rr * np.sin(a), AXLE + LIP - .02, rr * np.cos(a)), (180 + r.uniform(-3, 3), 0, r.uniform(-3, 3)), i0)
    for a, rr, l, w, t in ((.9, .30, .34, .075, 16), (1.5, .16, .22, .055, -20), (3.3, .22, .40, .085, 10), (4.5, .34, .26, .06, 22), (5.6, .26, .30, .07, 14), (2.5, .60, .16, .05, 25)):
        crystal(m, (rr * np.sin(a), .33, rr * np.cos(a)), l, w, (np.sin(a) * t, np.cos(a) * t), tag=a / 20 - .1)
    return m


# --- 三つの鐘 -----------------------------------------------------------------
T_AXLE = 3.22
T_LIP = -2.02
TOLL = [(.895, T_LIP, .85, 1), (.905, T_LIP + .07, 1, 1), (.850, T_LIP + .18, 1, 0), (.775, T_LIP + .34, .95, 1), (.795, T_LIP + .365, 1, 1), (.770, T_LIP + .41, .8, 1),
        (.695, T_LIP + .66, 1, 0), (.655, T_LIP + .92, 1, 0), (.632, T_LIP + 1.18, .95, 1), (.654, T_LIP + 1.205, 1, 1), (.628, T_LIP + 1.25, .8, 1), (.600, T_LIP + 1.38, 1, 0),
        (.535, T_LIP + 1.53, 1, 0), (.410, T_LIP + 1.65, 1, 0), (.22, T_LIP + 1.71, .95, 0), (0, T_LIP + 1.72, .8, 0)]
T_IN = [(.850, T_LIP + .01, .8, 1), (.75, T_LIP + .28, .5), (.62, T_LIP + .75, .3), (.55, T_LIP + 1.35, .2), (.30, T_LIP + 1.55, .15), (0, T_LIP + 1.58, .15)]
CHIP = np.radians(38)              # 裾が欠けた向き (+Z から +X へ)


def toll_bend(t, r, y):
    """裾の欠け。CHIP の近くだけ、口が斜めに上がる。"""
    d = abs((t - CHIP + np.pi) % (2 * np.pi) - np.pi)
    k = max(0.0, 1 - d / .42)
    if k > 0:
        cut = T_LIP + .34 * k ** .8
        if y < cut and r > .1:
            r = r + (radius_at(TOLL, cut) - radius_at(TOLL, y)) * (1 if r > .8 else .8)
            y = cut
    return np.array([r * np.sin(t), y, r * np.cos(t)])


def toll_bell_bell():
    """割れた大きな鐘。原点 = 回る軸 (X の向き)。"""
    m = Mesh(720, lambda p: (1.0, .5, .28 + .3 * max(0, 1 - (p[1] - T_LIP) / .5)))
    ph = CHIP
    lathe(m, TOLL, 28, "brass", bend=toll_bend, turns=1.5, phase=ph, occ=.80)
    lathe(m, T_IN, 28, "brass", bend=toll_bend, inside=True, turns=1, phase=ph, occ=.8)
    lathe(m, [(T_IN[0][0], T_LIP, .7, 1), (TOLL[0][0], T_LIP, .9, 1)], 28, "brass", bend=toll_bend, turns=1.5, phase=ph)
    y = TOLL[-1][1]
    for s in (-1, 1):
        hoop(m, (s * .13, y + .08, 0), (.10, .13), .038, 8, 5, "brass", axis=(1, 0, .3 * s))
    put_faces(m, box_faces((.95, .24, .26), .035, m.rng, .02), (0, .02, 0), layers=("iron",) * 3, tag=.1)
    tube(m, [(-.62, 0, 0), (.62, 0, 0)], .055, 8, "iron", up=(0, 1, 0))
    r = m.rng                                             # 欠けから噴く塩
    for da, y0, l, w, t in ((-.22, .22, .30, .070, 40), (-.02, .33, .42, .095, 62), (.20, .24, .34, .080, 48), (.08, .16, .26, .070, 95), (-.12, .12, .30, .075, 110), (.32, .10, .20, .055, 85)):
        a = CHIP + da
        rr = .80
        i0 = m.count
        lathe(m, [(w * .9, -.05, .6), (w, l * .35, .95, 1), (w * .7, l * .68, 1, 1), (0, l, 1)], 5, "salt", turns=.25, smooth=False, tag=da)
        m.move((0, 0, 0), (0, r.uniform(0, 360), 0), i0)
        m.move((rr * np.sin(a), T_LIP + y0, rr * np.cos(a)), (t, np.degrees(a), 0), i0)
    return m


def leg_line(k):
    """三本足の 1 本。裾が開き肩が丸い、鐘の輪郭。"""
    a = np.radians((58, 180, 302)[k])
    way = [(1.37, .22), (1.29, .70), (1.215, 1.30), (1.150, 1.95), (1.04, 2.60), (.83, 3.12), (.50, 3.50), (.13, 3.70)]
    return [np.array([r * np.sin(a), y, r * np.cos(a)]) for r, y in way], a


BOOM = (0, 3.56, 1.86)             # 突く丸太を吊る軸


def toll_bell_base():
    """円い台 2 段・三本足の鉄の枠・丸太を吊る腕。"""
    m = Mesh(721, dais_shade)
    lathe(m, [(1.50, -.06, .5), (1.50, .262, 1, 1), (1.465, .300, 1, 1), (1.14, .278, .4, 1)], 24, "slab", turns=2.25, smooth=False)
    wedge_top(m, 1.12, 1.470, .300, [4, 47, 88, 131, 170, 212, 251, 296, 330], salt=.5)
    lathe(m, [(1.17, .26, .35), (1.165, .562, 1, 1), (1.13, .600, 1, 1), (.98, .570, .5, 1)], 22, "slab", turns=1.75, smooth=False)
    wedge_top(m, 0, 1.135, .600, [20, 74, 118, 183, 236, 304], salt=.55)
    for k in range(3):
        P, a = leg_line(k)
        d = np.array([np.sin(a), 0, np.cos(a)])
        n = len(P)
        w = np.interp(np.arange(n), [0, n - 1], [.070, .046])
        tube(m, P, np.stack([w, w * 1.15], 1), "box", "iron", up=(np.cos(a), 0, -np.sin(a)), tag=.04 * k, chamfer=.30, occ=np.interp(np.arange(n), [0, 1], [.6, 1]))
        put_faces(m, box_faces((.34, .16, .30), .035, m.rng, .03), P[0] + (0, .10, 0), (0, np.degrees(a), 0), layers=("iron",) * 3, floor=.29, tag=.1)
    hoop(m, (0, 3.12, 0), .845, .030, 18, 5, "iron", tag=.1)          # 三本を結ぶ輪
    lathe(m, [(.16, 3.60, .7), (.20, 3.66, 1, 1), (.20, 3.80, 1, 1), (.10, 3.86, 1)], 8, "iron", smooth=False)
    hoop(m, (0, 3.965, 0), .105, .026, 10, 5, "iron", axis=(0, 0, 1))
    # 鐘の軸受け: 輪から下がる 2 本の腕
    for s in (-1, 1):
        x = .57
        tube(m, [(s * x, T_AXLE - .10, 0), (s * x, 3.42, 0), (s * .16, 3.72, 0)], .038, "box", "iron", up=(0, 0, 1))
        hoop(m, (s * x, T_AXLE, 0), .072, .022, 8, 4, "iron", axis=(1, 0, 0))
    # 丸太を吊る腕。先が少し上を向く
    tube(m, [(0, 3.73, .10), (0, 3.76, .90), (0, 3.70, 1.60), (0, 3.66, 2.12)], [(.060, .075), (.055, .070), (.045, .058), (.036, .045)], "box", "iron", up=(0, 1, 0))
    for s in (-1, 1):
        P, a = leg_line(0 if s > 0 else 2)
        tube(m, [P[5], (s * .10, 3.68, 1.30)], .026, 5, "iron")
    tube(m, [(-.20, BOOM[1], BOOM[2]), (.20, BOOM[1], BOOM[2])], .024, 6, "iron", up=(0, 1, 0))
    for s in (-1, 1):
        tube(m, [(s * .06, BOOM[1], BOOM[2]), (s * .02, 3.70, BOOM[2])], .020, 4, "iron")
    # 台のまわりに吹き寄せた塩
    for a, rr, l, w, t in ((.62, 1.02, .34, .10, 28), (.85, 1.10, .22, .08, 35), (.45, 1.13, .18, .07, 15), (2.6, 1.30, .20, .07, 25), (4.4, 1.34, .26, .09, 20), (4.55, 1.40, .15, .06, 30)):
        crystal(m, (rr * np.sin(a), .57 if rr < 1.14 else .28, rr * np.cos(a)), l, w, (np.sin(a) * t, np.cos(a) * t), tag=a / 20)
    return m


LOG_Y = 1.44                       # 丸太の高さ (床から)


def link(m, c, long, wide, r, turn, layer="iron", tag=0.0, n=6, k=3):
    """鎖の輪 1 つ。長い向きは Y。"""
    a = np.radians(turn)
    e = np.array([np.cos(a), 0, np.sin(a)])
    way = [(0, .5), (.5, .27), (.5, -.27), (0, -.5), (-.5, -.27), (-.5, .27)] if n == 6 else [(np.sin(t) * .5, np.cos(t) * .5) for t in np.arange(n) * 2 * np.pi / n]
    tube(m, [np.asarray(c, float) + e * x * wide + np.array([0, y * long, 0]) for x, y in way], r, k, layer, up=np.cross(e, (0, 1, 0)), closed=True, tag=tag)


def toll_bell_striker():
    """鐘を突く丸太と鎖。原点 = 吊る軸 (X の向き)。前 (−Z) へ 15 度振ると鐘に当たる。"""
    m = Mesh(722, lambda p: (1, .4, .3))
    y = LOG_Y - BOOM[1]
    z0, z1 = -.50, .62
    lathe(m, [(.088, 0, .8, 1), (.120, .03, 1, 1), (.126, .30, 1), (.120, .75, 1), (.112, 1.09, 1, 1), (.082, 1.12, .8, 1)], 9, "plank", turns=.32)
    m.face([(.088 * np.sin(t), 0, .088 * np.cos(t)) for t in np.arange(9) * 2 * np.pi / 9], (0, -1, 0), "plank", 0, uv=[(.31, .01 * k) for k in range(9)])
    m.face([(.082 * np.sin(t), 1.12, .082 * np.cos(t)) for t in np.arange(9) * 2 * np.pi / 9], (0, 1, 0), "plank", 0, uv=[(.31, .01 * k) for k in range(9)])
    for q in (.10, .36, .86, 1.03):
        w = .018 if q in (.10, 1.03) else .012
        lathe(m, [(.118, q - .035, .6, 1), (.128 + w * .6, q - .030, 1, 1), (.128 + w * .6, q + .030, 1, 1), (.114, q + .035, .6, 1)], 9, "iron", turns=.5)
    m.move((0, y, z0), (90, 0, 0), 0)
    for zz in (-.14, .36):                                # 鎖 2 本 (軸から斜めに開く)
        a, b = np.array([0, -.02, zz * .10]), np.array([0, y + .13, zz])
        n = 11
        for i in range(n):
            i0 = m.count
            link(m, (0, 0, 0), .245, .085, .013, 90 * (i % 2) + 20, tag=.1)
            c = a + (b - a) * (i + .5) / n
            m.move(c, (np.degrees(np.arctan2(-(b - a)[2], -(b - a)[1])), 0, 0), i0)
    tube(m, [(0, y - .02, z1 - .02), (.01, y - .16, z1 + .06), (0, y - .34, z1 + .05)], .016, 5, "rope", along=1.0)
    return m


GLYPH = {
    # 紋の線 (横 m, 高さ m)。a = 波と舟 (岸)、b = 屋根と波 (街)、c = 塩の結晶 (墓所)
    "a": [[(-.27, .14), (-.17, .03), (0, -.01), (.17, .03), (.27, .14)], [(-.05, .02), (.10, .33)],
          *[[(x, y + .032 * np.sin(x * 21 + p)) for x in np.linspace(-.30, .30, 9)] for y, p in ((-.12, 0), (-.23, 1.2))]],
    "b": [[(-.30, .02), (-.17, .20), (-.04, .02)], [(.00, .10), (.14, .31), (.29, .10)], [(-.22, .02), (-.22, -.08)], [(.22, .10), (.22, -.08)], [(-.02, .03), (-.02, -.08)],
          [(x, -.18 + .032 * np.sin(x * 21)) for x in np.linspace(-.30, .30, 9)]],
    "c": [[(0, -.26), (.085, -.06), (.055, .20), (0, .33), (-.055, .20), (-.085, -.06), (0, -.26)], [(.08, -.20), (.20, -.04), (.26, .16), (.12, .02)],
          [(-.08, -.20), (-.20, -.04), (-.26, .16), (-.12, .02)], [(0, .30), (0, -.10)]],
}


def toll_bell_mark(v):
    """胴の印。前と後ろ。打ち直すと光る (kit_marks.tres の glow)。原点 = 鐘と同じ軸。"""
    m = Mesh(730)
    for turn in (0, np.pi):
        for line in GLYPH[v]:
            ribbon(m, np.array(line) * .86, .030, TOLL, T_LIP + .92, turn=turn)
    return m


def toll_bell_crack():
    """割れ目と、裾の波の帯。印と一緒に光る。原点 = 鐘と同じ軸。"""
    m = Mesh(731)
    r = np.random.default_rng(5)
    pts, x, y = [], 0.0, .30
    while y < 1.36:
        pts.append((x, y))
        x += r.uniform(.03, .085) * (1 if len(pts) % 2 else -1) * 1.0
        y += r.uniform(.07, .13)
    ribbon(m, pts, .050, TOLL, T_LIP, .007, taper=True, turn=CHIP, color=(.10, .13, .14, 1))
    for i, d in ((3, 1), (6, -1)):
        a = np.array(pts[i])
        ribbon(m, [a, a + (.07 * d, .07), a + (.10 * d, .17)], .026, TOLL, T_LIP, .007, taper=True, turn=CHIP, color=(.10, .13, .14, 1))
    n = 28                                                # 胴の分割と同じ数にする (違うと、面の中へ沈んで欠ける)。波の帯 (印 2 番を胴に巻く)
    for i in range(n):
        q, uv = [], []
        for u, v in ((0, 0), (1, 0), (1, 1), (0, 1)):
            t = (i + u) * 2 * np.pi / n + CHIP
            y = T_LIP + .455 + .13 * v
            rr = radius_at(TOLL, y) + .007
            q.append((rr * np.sin(t), y, rr * np.cos(t)))
            uv.append(((2 + .06 + .88 * (u + i % 2) / 2) / 4, (.565 - .13 * v) / 4))
        c = np.mean(q, 0)
        d = abs((np.arctan2(c[0], c[2]) - CHIP + np.pi) % (2 * np.pi) - np.pi)
        if d < .2:
            continue
        m.face(q, (c[0], .2, c[2]), "ashlar", 0, uv=uv)
        for k in range(m.count - 4, m.count):
            m.C[k] = np.array([.42, .52, .50, .9])
    return m
