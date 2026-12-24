"""塩の像 statue_choir (art.md 8 章 区域 C)。両手を胸の前で組み、上を向く人。槍も光る所もない。

姿はイゼルの撃破の終わり (izel.glb の death の最後) と同じ。関節の位置はその実測:
  肩 (±0.155, 1.65, -0.07)、肘 (±0.345, 1.39, -0.01)、組んだ手 (0, 1.47, 0.21)、頭 (0, 1.90, -0.17)、顔は真上へ 34 度。
衣は布の織り目が残ったまま塩になった面 (層 salted)、顔と手は滑らかな面。
正面は +Z (人の glb と同じ)。イゼルを消して、同じ位置・同じ向きの d を出せば入れ替わる。
"""
import numpy as np

from kit import Mesh, rot, unit
from parts_salt import lean, lit, prism
from shapes import lathe, tube

SHOULDER, ELBOW, HAND, HEAD, TILT = (.155, 1.65, -.07), (.345, 1.39, -.01), (0, 1.47, .21), (0, 1.90, -.17), 34
FOLDS = 10                                                # 一周の襞。正面から 5 本見える
# 祭服の断面: (高さ, 横の半分, 縦の半分, 中心の z, 襞の深さ)
ROBE = [(-.02, .345, .335, -.03, .12), (.10, .322, .312, -.035, .16), (.35, .285, .275, -.04, .19), (.70, .245, .235, -.035, .19), (1.00, .205, .195, -.025, .16), (1.24, .170, .150, -.012, .09), (1.42, .180, .150, -.045, .05), (1.60, .19, .14, -.08, .02)]


def skin(m, P, closed=True, occ=None, out=None, inside=False, gain=1.0, layer="salted"):
    """格子 P[j][i] の面。法線はなめらか。表は、輪なら中心から外、開いた面なら out の向き。occ[j][i] = くぼみの暗さ。"""
    P = np.asarray(P, float)
    J, I = P.shape[:2]
    if closed:
        du = np.roll(P, -1, 1) - np.roll(P, 1, 1)
    else:
        du = np.gradient(P, axis=1)
    N = np.cross(du, np.gradient(P, axis=0))
    away = P - P.mean(1, keepdims=True) if out is None else np.asarray(out, float)
    N = N * (1 if (N * away).sum() > 0 else -1) * (-1 if inside else 1)
    N /= np.maximum(np.linalg.norm(N, axis=2, keepdims=True), 1e-9)
    O = np.ones((J, I)) if occ is None else np.broadcast_to(occ, (J, I))
    wide = np.linalg.norm(np.diff(P, axis=1), axis=2).mean() / 4
    v = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2).mean(1))]) / 4
    for j in range(J - 1):
        for i in range(I if closed else I - 1):
            k = [(j, i, i), (j, (i + 1) % I, i + 1), (j + 1, (i + 1) % I, i + 1), (j + 1, i, i)]
            m.face([P[a, b] for a, b, _ in k], [N[a, b] for a, b, _ in k], layer, 0, uv=[(c * wide, -v[a]) for a, _, c in k], occ=[O[a, b] * lit(N[a, b], gain) for a, b, _ in k], wet=.1)


def robe(m, sweep):
    """太い縦の襞。山 2 点と谷 1 点で 1 本。sweep = 裾の塩だまりの広がり。"""
    g = m.rng
    big = g.uniform(.75, 1.25, FOLDS)                      # 襞ごとの太さ
    edge = np.concatenate([[0], np.cumsum(big)]) / big.sum() * 2 * np.pi - big[0] / big.sum() * np.pi      # 0 番の襞が正面 (+Z)
    ang, high = [], []
    for k in range(FOLDS):
        w = edge[k + 1] - edge[k]
        ang += [edge[k], edge[k] + w * .20, edge[k] + w * .52, edge[k] + w * .82]
        high += [-1, .45, 1, .40]
    ang, high = np.array(ang), np.array(high)
    P, O = [], []
    for j, (y, a, b, z, d) in enumerate(ROBE):
        s = 1 + d * high + (sweep if j == 0 else 0)
        P.append(np.stack([a * s * np.sin(ang), np.full(len(ang), y) + (0 if j else 0), z + b * s * np.cos(ang)], 1))
        deep = min(1, d / .12)
        O.append((1.12 - deep * (.80 * (high < 0) + .22 * (np.abs(high) < .5))) * (.62 if j == 0 else 1))
    skin(m, P, occ=np.array(O))


def arm(m, s):
    """広い袖。肘から先は、垂れた袖が塩で固まり、板のように厚い。"""
    S, E, H = (np.array([s * q[0], q[1], q[2]]) for q in (SHOULDER, ELBOW, HAND))
    wrist = H + (s * .085, -.008, -.030)
    path = [S + (-s * .02, -.055, .01), (S + E) / 2 + (s * .025, .015, 0), E + (s * .004, 0, 0), (E + wrist) / 2 + (s * .01, -.012, .012), wrist]
    i0 = m.count
    tube(m, path, [(.070, .070), (.074, .080), (.076, .084), (.074, .084), (.060, .068)], 8, "salted", up=(0, 1, 0), caps=(False, True), occ=[.6, .9, 1, 1, .8], wet=.1)
    relight(m, i0)
    g = m.rng                                               # 垂れた袖: 上の縁は前腕に沿い、裾は 3 つに裂ける
    top = [E + (s * .015, -.02, -.05), (E + wrist) / 2 + (s * .02, -.03, .0), wrist + (s * .02, -.03, .0)]
    low = [(s * .285, .98, -.02), (s * .262, .86, .06), (s * .215, 1.04, .13)]
    ring = [np.array(q, float) for q in top]
    out = unit((s * .75, 0, .55))
    hem = [np.array(q) + (0, g.uniform(-.06, .06), 0) for q in low]
    row = lambda t, thick: [a + (b - a) * t + out * thick * w for a, b, w in zip(ring, hem, (.6, 1, .6))] + [a + (b - a) * t - out * thick * w for a, b, w in list(zip(ring, hem, (.6, 1, .6)))[::-1]]
    P = [row(1.0, .006), row(.55, .040), row(0, .050)]
    skin(m, P, occ=np.array([[.9], [.8], [.45]]))


def relight(m, i0, gain=1.0):
    for i in range(i0, m.count):
        m.C[i][0] = min(1, m.C[i][0] * lit(m.N[i], gain))


def hands(m):
    """組んだ両手。指は交互に重なり、上の 4 本が見える。"""
    H = np.array(HAND)
    i0 = m.count
    lathe(m, [(0, -.080, .4), (.072, -.056, .5), (.092, 0, .7), (.076, .052, .9), (0, .072, .9)], 8, "crystal", turns=.25, wet=.1)
    m.move(H + (0, 0, -.012), (0, 0, 0), i0)
    for k in range(4):                                      # 右から左、左から右へ、手の甲を越える指
        y = .046 - .030 * k
        for s in (-1, 1):
            q = [H + (s * .070, y + .006, .030), H + (s * .018, y - .004 * s, .080), H + (-s * .034, y - .013, .066)]
            tube(m, q, [(.0150, .0150), (.0150, .0145), (.0110, .0110)], 4, "crystal", up=(0, 1, 0), caps=(False, True), smooth=True, wet=.1, occ=[.55, 1, .9])
    for s in (-1, 1):                                       # 親指は上で並ぶ
        tube(m, [H + (s * .050, .050, .010), H + (s * .022, .072, .040), H + (s * .010, .078, .074)], [.017, .016, .011], 4, "crystal", up=(0, 1, 0), caps=(False, True), wet=.1)
    relight(m, i0)


def head(m, tilt, melt):
    """頭巾をかぶった頭。顔は塩で溶けて平ら。目も口もない。melt = 顔から胸へ垂れた塩の本数。"""
    i0, c = m.count, np.array(HEAD)
    # 頭の形 (頭の向きの座標。+Z が顔): 顔の側を平らに切る
    def bend(t, r, y):
        z = r * 1.12 * np.cos(t)
        face = .092 - .10 * max(0, -y - .02)
        return np.array([r * np.sin(t) * (1 + .04 * np.cos(2 * t)), y, min(z, face) if y < .10 else z * .94])
    lathe(m, [(.085, -.19, .4), (.104, -.12, .7), (.116, -.03, .95), (.112, .05, 1), (.092, .115, 1), (.052, .155, 1), (0, .168, 1)], 12, "crystal", bend=bend, turns=.4, wet=.1)
    # 頭巾の縁: 顔のまわりの太い線。上と横だけ
    a = np.radians(np.linspace(-128, 128, 10))
    tube(m, [(.112 * np.sin(x), -.012 + .135 * np.cos(x), .066 - .035 * abs(np.sin(x)) ** 3) for x in a], [(.034, .028)] * 10, 5, "crystal", up=(0, 0, 1), caps=(True, True), wet=.1)
    # 鼻筋だけの、わずかな起伏
    m.face([(-.020, .055, .094), (.020, .055, .094), (.026, -.045, .094), (0, -.055, .114)], [(-.5, .2, 1), (.5, .2, 1), (.5, -.1, 1), (0, -.4, 1)], "crystal", 0, uv=[(.1, .1), (.11, .1), (.11, .13), (.1, .13)], wet=.1)
    R = rot(-tilt, 0, 0)
    for i in range(i0, m.count):
        m.P[i], m.N[i] = c + R @ np.asarray(m.P[i], float), R @ np.asarray(m.N[i], float)
    relight(m, i0)
    n = 9                                                   # 頭巾の垂れ: 首の横と後ろから、肩の覆いへ下りる
    t = np.radians(np.linspace(62, 298, n))
    ring = lambda a, b, y, z, turn: np.array([(R @ np.array([a * np.sin(x), y, b * np.cos(x)]) + c if turn else np.array([a * np.sin(x), y + .012 * np.cos(4 * x), z + b * np.cos(x)])) for x in t])
    skin(m, [ring(.205, .150, 1.625, -.115, False), ring(.150, .130, 1.735, -.140, False), ring(.120, .124, -.055, 0, True), ring(.119, .118, .055, 0, True)], closed=False, occ=np.array([[.8], [1.05], [1], [1]]), out=(0, 0, -1))
    for k in range(melt):                                   # 顔から胸へ、溶けて流れた塩
        x = (k - (melt - 1) / 2) * .042
        prism(m, c + R @ np.array([x, -.055 - .02 * (k % 2), .080]), (x * .8, -1, .50 + .05 * (k % 2)), .34 + .08 * ((k * 2) % 3), .030, 5, cap=3.0, root=.9, skew=.2)


def mantle(m, low):
    """肩の覆い。首から肩へ、裾は胸の下でゆるく波打つ。"""
    n = 20
    t = np.arange(n) * 2 * np.pi / n
    rows = [(1.430, .375, .205, -.070), (1.530, .345, .195, -.075), (1.635, .270, .165, -.085), (1.715, .160, .125, -.105), (1.79, .108, .108, -.130)]
    P, O = [], []
    for j, (y, a, b, z) in enumerate(rows):
        wave = (.028 * np.cos(5 * t) if j == 0 else 0) - (low * np.maximum(0, np.cos(t)) ** 2 if j == 0 else 0)
        P.append(np.stack([a * np.sin(t), y + wave + 0 * t, z + b * np.cos(t)], 1))
        O.append(np.full(n, [.80, 1, 1, .85, .45][j]))
    skin(m, P, occ=np.array(O))
    lip = [P[0] * (.90, 1, .90) + (0, .01, -.008), P[0]]      # 裾の裏
    skin(m, lip, occ=.35, inside=True)


def train(m):
    """d だけ: イゼルの引き裾が、床へ流れて固まった塩の板。"""
    P, O = [], []
    for y, w, z in ((.015, .36, -1.00), (.05, .34, -.78), (.16, .30, -.60), (.42, .265, -.48), (.85, .235, -.36), (1.45, .20, -.25)):
        x = np.linspace(-1, 1, 9)
        fold = .028 * np.cos(x * np.pi * 3)
        P.append(np.stack([x * w, y + (fold * .6 + .02 if y < .1 else 0 * x), z - fold * (y > .1)], 1))
        O.append(.82 + 7 * fold.clip(-.03, .02))
    skin(m, P, closed=False, occ=np.array(O).clip(.4, 1), out=(0, .3, -1))
    P2 = np.array(P) + (0, -.012, .012)
    skin(m, P2, closed=False, occ=.35, out=(0, -.3, 1))


def crown(m, tilt):
    """d だけ: 頭の後ろに半円に開く 13 本。右 (−X) の上の 1 本が折れている。"""
    R, c = rot(-tilt, 0, 0), np.array(HEAD)
    for k in range(13):
        a = np.radians(-104 + 208 * k / 12)
        way = R @ unit((np.sin(a), np.cos(a), -.42))
        short = k == 5
        prism(m, c + R @ np.array([.085 * np.sin(a), .05 + .085 * np.cos(a), -.055]), way, .10 if short else (.33 if k % 2 else .39), .017 + .004 * (k > 8), 4, cap=2.6 if not short else .5, flat=short, root=.8, taper=1.1, skew=.2)


def feet_salt(m, count, r, high, side=None):
    """裾から育つ結晶。side = 片側だけに寄せる向き (度)。"""
    g = m.rng
    for k in range(count):
        az = k * 360 / count + g.uniform(-14, 14) if side is None else side + g.uniform(-75, 75)
        prism(m, lean(az, 90) * r * g.uniform(.86, 1.08) + (0, -.04, -.03), lean(az, g.uniform(8, 38)), high * g.uniform(.45, 1.0), g.uniform(.030, .058), 5, root=.5)


def statue_choir(v):
    """a = 裾に低い結晶、b = 左の肩と脇から塩が育った、c = 背中を大きな結晶が支える、d = 13 人目 (冠と引き裾)。"""
    m = Mesh(4300 + v)
    g = m.rng
    tilt = [TILT, TILT - 5, TILT + 4, TILT][v]
    robe(m, [.05, .10, .08, .05][v])
    mantle(m, [.05, .02, .07, .05][v])
    for s in (-1, 1):
        arm(m, s)
    hands(m)
    head(m, tilt, [3, 2, 4, 3][v])
    if v == 0:
        feet_salt(m, 9, .33, .24)
    elif v == 1:
        feet_salt(m, 7, .33, .42, 80)
        for x, y, z, az, t, l, r in ((.20, 1.60, -.12, 70, 22, .34, .045), (.25, 1.55, -.05, 95, 38, .25, .040), (.15, 1.66, -.17, 110, 12, .27, .036), (.24, 1.50, -.15, 130, 48, .24, .036), (.22, 1.02, -.06, 85, 52, .22, .040), (.25, .72, -.08, 75, 40, .30, .046), (.25, .50, .02, 60, 34, .28, .042)):
            prism(m, (x, y, z), lean(az, t), l, r, 5, root=.55)
    elif v == 2:
        for x, z, az, t, l, r in ((.02, -.34, 180, 5, 1.42, .13), (-.18, -.32, 215, 9, 1.05, .11), (.21, -.30, 150, 10, .82, .11), (-.30, -.20, 250, 16, .56, .08), (.10, -.46, 175, 20, .62, .09), (-.12, -.46, 195, 24, .48, .08)):
            prism(m, (x, -.05, z), lean(az, t), l, r, 6, root=.5)
        feet_salt(m, 5, .36, .24, 180)
    else:
        crown(m, tilt)
        train(m)
        feet_salt(m, 7, .36, .30, 85)
        for x, y, z, az, t, l, r in ((.20, 1.60, -.12, 70, 14, .30, .034), (.24, 1.56, -.05, 95, 26, .22, .030), (.15, 1.66, -.17, 110, 8, .24, .028)):      # イゼルと同じ、左の肩の結晶
            prism(m, (x, y, z), lean(az, t), l, r, 5, root=.55)
    k = [1.0, .955, 1.03, 1.0][v]                             # 背の高さをそろえない
    for i in range(m.count):
        m.P[i] = np.asarray(m.P[i], float) * k
    return m
