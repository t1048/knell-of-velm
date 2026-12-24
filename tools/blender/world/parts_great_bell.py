"""大鐘オルム great_bell (art.md 8 章 区域 D)。原点 = 口の高さの真ん中 (床から 9 m)。7 × 8 × 7 m。

下から見上げる物なので、形は口・舌・楔に使う。楔は裾を割って打ち込まれ、4 本とも先が舌を指す。
撞き座は 4 つ。その音を持つ鐘のある方角を向く: 南 (+Z) = 岸、東 (+X) = 街、西 (−X) = 墓所、北 (−Z) = 大鐘の紋。
"""
import numpy as np

from kit import Mesh, rot
from parts_bells import GLYPH
from shapes import box_faces, hoop, lathe, put_faces, radius_at, ribbon, tube
from slabs import mark, ribbon_flat

AXLE = 8.0                         # 鐘を吊る軸 (X の向き)
HINGE = 6.42                       # 舌を吊る軸
FLOOR = -9.0                       # 部屋の床
SIDES = 48                         # 楔の割れ目 (45 度) が、ちょうど角に来る数
CORDS = (.72, 1.30, 2.98, 3.50, 5.10, 5.62)              # 2 本で 1 組の縄目。間に波の帯
WAVES = ((.80, 1.22), (3.06, 3.42), (5.18, 5.54))
BODY = [(3.50, 0), (3.52, .09), (3.42, .30), (3.14, .72), (2.83, 1.30), (2.56, 2.10), (2.38, 2.98), (2.33, 3.50), (2.25, 4.40), (2.19, 5.10), (2.12, 5.62),
        (2.00, 6.10), (1.82, 6.48), (1.48, 6.80), (.98, 7.00), (0, 7.10)]
NOTCH = np.radians((45, 135, 225, 315))                   # 楔の割れ目の向き (+Z から +X へ)
CUT = .60                          # 割れ目の高さ
LOOSE = 3                          # 南西の 1 本だけ、抜けかけている


def body_line():
    out = []
    for r, y in BODY:
        if y in CORDS:
            out += [(radius_at(BODY, y - .065), y - .065, .72, 1), (r + .075, y, 1.0, 0), (radius_at(BODY, y + .065), y + .065, .72, 1)]
        else:
            out.append((r, y, .9 if y else .75, 1 if y in (0, .09, .30) else 0))
    return out


OUT = body_line()
IN = [(3.14, .02, .55, 1), (3.02, .34, .42, 0), (2.70, 1.00, .26, 0), (2.36, 2.20, .13, 0), (2.10, 3.90, .05, 0), (1.92, 5.50, .02, 0), (1.35, 6.30, 0, 0), (0, 6.50, 0, 0)]


def split(t, r, y):
    """裾の割れ目。角 1 つだけが、三角に持ち上がる。"""
    d = min(abs((t - c + np.pi) % (2 * np.pi) - np.pi) for c in NOTCH)
    if d < .02 and y < CUT and r > 1:
        r += (radius_at(BODY, CUT) - radius_at(BODY, y)) * (1 if r > 3.2 else .8)
        y = CUT + (0 if r > 3.0 else .02)
    return np.array([r * np.sin(t), y, r * np.cos(t)])


def bell_shade(p):
    r = np.hypot(p[0], p[2])
    low = max(0, 1 - p[1] / 1.5)
    return 1.0, .35, (.22 + .42 * low if r > 1 else .2)


def tilt_at(y):
    """胴の傾き (度)。面の上向きの分。"""
    return np.degrees(np.arctan((radius_at(BODY, y - .5) - radius_at(BODY, y + .5)) / 1.0))


SEAT_Y, SEAT_R = 2.12, .62
SEATS = ("a", "b", None, "c")                             # 0・90・180・270 度


def on_seat(m, k, i0):
    """撞き座の面の座標 (X 横、Y 上、Z 外) から、鐘の胴へ。"""
    a, r = np.pi / 2 * k, radius_at(BODY, SEAT_Y)
    m.move((r * np.sin(a), SEAT_Y, r * np.cos(a)), (-tilt_at(SEAT_Y), np.degrees(a), 0), i0)


def lower(m, d):
    m.move((0, -d, 0), (0, 0, 0), 0)
    return m


def great_bell_bell():
    """鐘の胴・撞き座・吊り手・軸。原点 = 回る軸。"""
    m = Mesh(5000, bell_shade)
    lathe(m, OUT, SIDES, "brass", bend=split, turns=6)
    lathe(m, IN, SIDES, "brass", bend=split, inside=True, turns=5, salt=0, wet=.2)
    lathe(m, [(IN[0][0], IN[0][1], .55, 1), (3.30, -.03, .85, 0), (OUT[0][0], 0, .85, 1)], SIDES, "brass", bend=split, turns=6, salt=.62, face=1)
    for k in range(4):                                     # 撞き座: 縁の輪と、打たれて光る真ん中
        i0 = m.count
        lathe(m, [(SEAT_R + .03, -.12, .5), (SEAT_R, .07, 1, 1), (.545, .085, 1, 1), (.505, .03, .5, 1), (.45, .10, 1, 1), (0, .115, 1, 0)], 18, "brass", turns=1, salt=.15, wear=.55)
        m.move((0, 0, 0), (90, 0, 0), i0)
        on_seat(m, k, i0)
    lathe(m, [(.34, 6.95, .6, 1), (.30, 7.55, .8, 0), (.36, 7.70, 1, 1), (.30, 7.80, 1, 1)], 10, "brass", turns=.5)
    for a in np.radians((45, 135, 225, 315)):               # 吊り手
        d = np.array([np.sin(a), 0, np.cos(a)])
        tube(m, [d * r + (0, y, 0) for r, y in ((1.00, 6.92), (1.04, 7.30), (.84, 7.62), (.52, 7.80), (.18, 7.92))], [(.10, .13), (.10, .12), (.10, .12), (.10, .12), (.09, .10)], "box", "brass", up=d + (0, .01, 0), caps=(False, False))
    tube(m, [(-1.32, AXLE, 0), (1.32, AXLE, 0)], .125, 8, "iron", up=(0, 1, 0))
    put_faces(m, box_faces((.86, .42, .42), .05, m.rng, .02), (0, AXLE - .03, 0), layers=("iron",) * 3, tag=.1)
    r = m.rng
    for c in NOTCH:                                        # 割れ目から垂れた塩
        for da, long, w in ((-.115, .34, .055), (-.050, .62, .085), (.080, .44, .070)):
            a, up = c + da + r.uniform(-.006, .006), CUT * max(0, 1 - abs(da) / (2 * np.pi / SIDES))      # 割れ目の縁の高さ
            rr = r.uniform(3.28, 3.40) - up * .35
            i0 = m.count
            lathe(m, [(0, -long * r.uniform(.85, 1.15), 1), (w * .62, -long * .42, .95), (w * 1.5, .05, .8)], 4, "crystal", turns=.25, smooth=False, face=1)
            m.move((rr * np.sin(a), up + .03, rr * np.cos(a)), (0, r.uniform(0, 90), 0), i0)
    return lower(m, AXLE)


def great_bell_marks():
    """波の帯 3 本・撞き座の印・裾のひび。原点 = 鐘と同じ軸。"""
    m = Mesh(5001)
    for y0, y1 in WAVES:
        for i in range(SIDES):
            q, uv = [], []
            for u, v in ((0, 0), (1, 0), (1, 1), (0, 1)):
                t, y = (i + u) * 2 * np.pi / SIDES, y0 + (y1 - y0) * v
                rr = radius_at(OUT, y) + .012
                q.append((rr * np.sin(t), y, rr * np.cos(t)))
                uv.append(((2 + .06 + .88 * (u + i % 2) / 2) / 4, (.70 - .40 * v) / 4))
            c = np.mean(q, 0)
            m.face(q, (c[0], .3, c[2]), "ashlar", 0, uv=uv)
    for k in range(m.count):
        m.C[k] = np.array([.27, .35, .33, .9])
    for k, g in enumerate(SEATS):
        i0 = m.count
        if g:
            for line in GLYPH[g]:
                ribbon_flat(m, np.array(line) * 1.22, .046, .122, (.36, .45, .43, .95))
        else:
            mark(m, 0, lambda x, y, z: np.array([x, y, z]), (-.43, .43, -.45, .41, .122), color=(.36, .45, .43, .95))
        on_seat(m, k, i0)
    r = np.random.default_rng(8)
    for c in NOTCH:
        for s, top in ((1, 2.6), (-1, 1.32)):              # 割れ目から上へ。縄目を越える所は、山をなぞる
            ys = [y for y in (CUT - .02, .655, .72, .785, 1.0, 1.235, 1.30, 1.365, 1.70, 2.05, 2.6) if y <= top]
            x, line = 0.0, []
            for i, y in enumerate(ys):
                line.append((x, y))
                x += r.uniform(.03, .10) * (s if i % 3 else -s * .6) * (.4 if y < .8 or 1.2 < y < 1.4 else 1.3)
            ribbon(m, line, .060 if s > 0 else .040, OUT, 0, .012, taper=True, turn=c, color=(.60, .67, .65, .95))
    return lower(m, AXLE)


# --- 舌 ------------------------------------------------------------------------
TONGUE = [(0, -.66), (.13, -.64), (.20, -.54), (.16, -.38), (.24, -.24), (.54, -.04), (.70, .22), (.72, .42), (.60, .70), (.36, .92), (.17, 1.10), (.12, 1.40)]


def great_bell_clapper():
    """舌。原点 = 吊る軸 (X の向き)。鐘の子。"""
    m = Mesh(5002, lambda p: (1.0, .3, .30 + .48 * max(0, 1 - (p[1] + .6) / 1.5)))
    lathe(m, [(r, y, 1.0 if y < .8 else .8) for r, y in TONGUE], 16, "iron", turns=1)
    lathe(m, [(.715, .30, .7, 1), (.755, .34, 1, 1), (.750, .46, 1, 1), (.705, .50, .7, 1)], 16, "brass", turns=1)      # 当たる所に巻いた輪
    tube(m, [(0, 1.35, 0), (0, 3.6, 0), (0, HINGE - .14, 0)], [(.12, .12), (.10, .10), (.09, .09)], 7, "iron", occ=(.8, .35, .1), caps=(False, False))
    hoop(m, (0, HINGE, 0), .17, .06, 8, 4, "iron", axis=(1, 0, 0), occ=.1)
    return lower(m, HINGE)


def great_bell_clapper_glow():
    """舌の青白い光。足し算で重ねる (kit_echo)。頂点色 R = 強さ。舌の子で、原点も同じ。"""
    m = Mesh(5003)
    lathe(m, [(r + .02, y, s) for (r, y), s in zip(TONGUE, (1, 1, .9, .55, .45, .40, .60, 1, .50, .35, .25, .15))] + [(.12, 3.6, 0)], 14, "iron")
    m.C = [np.array([c[0], 0, 0, 1]) for c in m.C]
    m.UV2 = [(0, 0)] * m.count
    return lower(m, HINGE)


# --- 楔 ------------------------------------------------------------------------
# (先の下がり 度, 横の振れ 度, 頭の飛び出し m)
WEDGE = [(3, 3, .40), (-5, -4, .46), (6, 2, .36), (13, -5, .92)]


def wedge_place(k):
    """(真ん中の位置, 外への向き, 回転)。楔は、自分の座標では +X が頭。"""
    c = NOTCH[k]
    dip, yaw, out = WEDGE[k]
    d = np.array([np.sin(c), 0, np.cos(c)])
    turn = rot(0, np.degrees(c) - 90 + yaw, 0) @ rot(0, 0, dip)      # 先 (−X) が下がる
    edge = d * 3.36 + (0, .30, 0)                              # 裾を通る所
    return edge + turn @ np.array([out - 1.05, 0, 0]), d, turn


def great_bell_wedge(k):
    """鉄の楔 1 本。長さ 2.1 m。原点 = 真ん中。頭は打たれてつぶれている。"""
    m = Mesh(5010 + k, lambda p: (1.0, .5, .52 + .22 * max(0, -p[0])))      # 先ほど塩が付く。金属は暗い所で真っ黒になるので、塩で形を見せる
    _, _, turn = wedge_place(k)
    j = m.rng.uniform(.94, 1.06, 6)
    path = [(-1.05, 0, 0), (-.60, 0, 0), (.30, 0, 0), (.80, 0, 0), (.92, .01, 0), (1.05, .012, 0)]
    size = [(.040, .028), (.110, .080), (.190, .152), (.222, .178), (.290 * j[0], .232 * j[1]), (.250 * j[2], .200 * j[3])]
    tube(m, path, size, "box", "iron", up=(0, 1, 0), along=.5, tag=.05 * k, occ=(.95, .95, .8, 1, 1, 1))
    m.N = [turn @ n for n in m.N]
    m.P = [turn @ p for p in m.P]
    if k == LOOSE:                                         # だれかが結んだ綱。途中で切れている
        t = turn @ np.array([.66, 0, 0])
        for dx in (0, .055):
            i0 = m.count
            hoop(m, (0, 0, 0), (.262, .222), .028, 8, 3, "rope", axis=(1, 0, 0), along=1.0, tag=.1)
            m.P[i0:] = [turn @ (p + (.62 + dx, 0, 0)) for p in m.P[i0:]]
            m.N[i0:] = [turn @ n for n in m.N[i0:]]
        tube(m, [t + (0, -.20, .03), t + (.05, -.52, .05), t + (-.02, -.95, .02), t + (.04, -1.42, .05)], (.028, .026, .024, .018), 4, "rope", along=1.0)
        for x, z in ((.05, .02), (-.05, .04), (.01, -.06)):       # ほつれた先
            tube(m, [t + (.04, -1.38, .05), t + (.04 + x, -1.62, .05 + z)], (.012, .003), 3, "rope", along=1.0, caps=(False, False))
    return m


# --- 梁と綱 ---------------------------------------------------------------------
def great_bell_beam():
    """鐘を吊る 2 本の梁・軸受け・天井からの鉄の帯。揺れない。原点は鐘と同じ (口の高さ)。"""
    m = Mesh(5020, lambda p: (.75, .3, .25))
    z = 1.06                                              # 鐘を 9 度振っても、吊り手が梁に触れない間 (docs/screenshots/kit5/scripts/clear.py)
    for s in (-1, 1):
        put_faces(m, box_faces((9.2, .62, .46), .05, m.rng, .01), (0, AXLE + .02, s * z), layers=("plank",) * 3, tag=.1 * s, low=0)
        put_faces(m, box_faces((.34, .30, 2.5), .04, m.rng, .02), (s * 1.12, AXLE - .27, 0), layers=("iron",) * 3)      # 軸受け
        put_faces(m, box_faces((.26, .34, .56), .04, m.rng, .02), (s * 1.12, AXLE + .02, 0), layers=("iron",) * 3)
        put_faces(m, box_faces((.42, .16, 2.8), .03, m.rng, .02), (s * 3.5, AXLE - .38, 0), layers=("iron",) * 3)
        for x in (-3.5, 3.5):
            tube(m, [(x, AXLE - .40, s * z), (x, 9.5, s * z)], (.15, .29), 4, "iron", up=(0, 0, 1), smooth=False, caps=(True, False))
    return m


ROPE_TOP = -.60


def great_bell_rope():
    """綱。舌の先から、床の 0.95 m 上まで。両手の当たる 2 か所 (床から 1.73・1.56 m) が、手の形にすり減っている。原点 = 上の端。"""
    m = Mesh(5021, lambda p: (1.0, .3, .25))
    f = lambda h: FLOOR + h
    path = [(ROPE_TOP, .030), (-2.6, .028), (-4.8, .025), (f(2.5), .021), (f(1.86), .0195), (f(1.79), .0135), (f(1.67), .0135), (f(1.645), .0180), (f(1.62), .0135), (f(1.50), .0135), (f(1.43), .0195), (f(1.12), .020)]
    worn = [1 if r < .014 else 0 for _, r in path]
    tube(m, [(0, y, 0) for y, _ in path], [r for _, r in path], 5, "rope", up=(0, 0, 1), along=1.6, caps=(False, False), occ=[1.0 if w else .82 for w in worn])
    lathe(m, [(.008, f(.99), .8), (.040, f(1.02), 1), (.046, f(1.08), 1), (.018, f(1.15), .8)], 6, "rope", turns=.25, vscale=1.0)      # 結び目
    for x, z in ((.016, .01), (-.02, .012), (.002, -.02)):
        tube(m, [(0, f(1.01), 0), (x, f(.93), z)], (.012, .004), 3, "rope", along=1.0, caps=(False, False))
    for i, p in enumerate(m.P):
        if any(abs(p[1] - f(h)) < .066 for h in (1.73, 1.56)):
            m.C[i][3] = 1.0
    return lower(m, ROPE_TOP)
