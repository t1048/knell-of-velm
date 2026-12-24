"""沈王オルドレンの、王冠・弔い布の頭・布の下の頭・両手剣 (oldren_model.py が使う)。

王冠: 肩に沈んだ輪。大きな歯 4 本は細長い鐘の形で、4 本目 (体の左の前) だけ折れている。骨 Crown は胸に少し遅れて付いてくる。
弔い布: 巻いた帯は骨 Wrap1 (上)・Wrap2 (中)・Wrap3 (下)、下に張った布は Wrap0。骨の位置と拡大率を外から動かすと、ほどけて落ちる (クリップは位置と拡大率を持たない)。
両手剣: 拾える「王の剣」と同じ決まり (裾の開いた鐘の形の透かし、手元へ垂れる鍔、輪の柄頭)。欠け、透かしに塩が育ち、鍔の片腕と、輪の中の玉が無い。
"""
from functools import partial
import numpy as np
from kov.mathx import norm, ortho, pchip, smoothstep, bump, noise2, UP, FRONT, LEFT
from kov.mesh import Loft, join, sheet, thick, tube, revolve, dome, grid_at, grid_normals, lin
from kov import body as B
from risen_folk_model import crystal, wrap

thick = partial(thick, strip=.3)
Y = np.array([0, 1.0, 0])
SWORD_TIP, SWORD_BUTT = 1.72, -.575


def saltstone(g, deep, white, rough=.55):
    """肩と膝の塩。奥は青く沈み、稜が白い。"""
    n1, n2 = g.noise(12, 4), g.noise(80, 3)
    c = g.mix(deep, white, (g.ao * .55 + g.convex * .65 + (n1 - .5) * 1.0).step(.25, .95))
    c = g.mix(c, tuple(x * .35 for x in deep), (1.0 - g.ao).step(.45, 1.0) * .7)
    g.finish(c, (rough + (n2 - .5) * .4).clamp(), n1 * 0.0, n2 * .0010 + n1 * .0030)


# ---------------------------------------------------------------- 王冠
CROWN_C, CROWN_A = np.array([0, .010, 2.392]), norm([.055, -.125, 1])
_H = np.array([-.060, 0, .060, .110, .30, .46])
RING = Loft([(i, h, x, f, b, 0, 2.05) for i, (h, x, f, b) in enumerate(zip(_H, (.334, .340, .350, .376, .438, .470), (.292, .298, .306, .330, .388, .414), (.306, .312, .322, .346, .400, .428)))], CROWN_C, CROWN_A, FRONT, ortho(LEFT, CROWN_A))
at_h = lambda h: np.interp(h, _H, np.arange(6))
TINES = (-38, 142, -142, 38)                                 # 最後の 1 本が折れている


def dent(H, h):
    return .010 * noise2(np.asarray(H) / 28, np.asarray(h) * 6, 12) - .016 * bump(wrap(np.asarray(H) - 74), 0, 15) * bump(h, .07, .08)


def tine(deg, high, w0, broken=False):
    """細長い鐘の形の歯。真ん中に、剣と同じ透かし。"""
    v = np.array([0, .08, .18, .32, .46, .60, .74, .85, .93, 1.0])
    w = w0 * np.interp(v, [0, .08, .18, .32, .60, .74, .85, .93, 1], [1.0, .86, .72, .62, .55, .50, .40, .25, .05])
    u = np.array([-1, -.72, -.32, 0, .32, .72, 1.0])
    if broken:
        v, w = np.append(v[:4], .40), np.append(w[:4], w0 * .60)
    U, V = np.meshgrid(u, v)
    h = .095 + (high - .095) * V
    if broken:
        h[-1] += (high - .095) * np.array([.07, -.02, .05, -.06, .02, .10, .04])
    H = deg + U * np.degrees(w[:, None] / .375)
    P = RING.at(H, at_h(h), .004 + .012 * (1 - U**2) + dent(H, h))
    holes = np.zeros((len(v) - 1, 6), bool)
    holes[2:3 if broken else 6, 2:4] = True
    out = [thick(P, .013, "old_brass", inner="full", rim=.005, rim_w=.012, ref=CROWN_C + CROWN_A * .2, holes=holes, name="crown").density(1.2)]
    p = RING.at(deg, at_h(.048), .010 + dent(deg, .048))
    out.append(dome(p, p - CROWN_C - CROWN_A * .05, .026, .020, "old_brass_s", 9, 3, name="crown"))
    if not broken:
        t = RING.at(deg, at_h(high), .010)
        d = norm(RING.at(deg, at_h(high)) - RING.at(deg, at_h(high - .05)))
        out.append(revolve([(-.014, .006), (-.004, .013), (.006, .012), (.013, .020), (.027, .024), (.041, .018), (.049, .006), (.051, 0)], t, "old_brass_s", d, sides=8, name="crown"))
    return out


def crown(rig):
    rig.add_rider("Crown", "UpperChest", CROWN_C, CROWN_C + CROWN_A * .2, z=FRONT, lag=.05, most=1.6)
    ths = np.arange(36) * 10.0
    H, h = np.meshgrid(ths, np.array([-.060, -.040, .010, .070, .098, .112]))
    P = RING.at(H, at_h(h), dent(H, h) + .006 * np.array([1.2, .4, 0, 0, .6, 1.4])[:, None])
    out = [thick(P, .017, "old_brass", True, inner="full", rim=.006, rim_w=.016, flip=B._grid_flip(P), name="crown")]
    for h0, r in ((-.034, .0105), (.082, .0095)):
        t = np.linspace(0, 360, 37)
        q = RING.at(t, at_h(np.full(37, h0)), .006 + dent(t, h0))
        q[-1] = q[0]
        out.append(tube(q, r, "old_brass_s", 5, 1.2, caps=False, up=CROWN_A, name="crown"))
    for i, d in enumerate(TINES):
        out += tine(d, .430 if abs(d) < 90 else .400, .078, broken=i == 3)
    for i, d in enumerate((0, 74, 92, 110, 180, 163, -163, -74, -92, -110, 19, -19)):       # 間の短い歯
        ln = (.135 if d in (0, 180, 92, -92) else .090) * (1 if i % 5 else .9)
        a, b, c = (RING.at(d, at_h(q), .006 + dent(d, .1)) for q in (.095, .095 + ln * .6, .095 + ln))
        if d in (74, 163):                                   # 曲がった 2 本
            c = c + np.cross(CROWN_A, norm(a - CROWN_C)) * .045 - CROWN_A * .03
        out.append(tube([a, b, c], [.0170, .0105, .0040], "old_brass_s", 6, up=norm(a - CROWN_C), name="crown"))
        out.append(dome(c - norm(c - b) * .006, norm(c - b), .0105, .0125, "old_brass_s", 6, 2, name="crown"))
    rs, salt = np.random.RandomState(3), []                  # 沈んだ左の側に、塩が輪をくわえ込む
    for i in range(46):
        d = 80 + rs.normal() * 30 if i < 34 else rs.uniform(-180, 180)
        p = RING.at(d, at_h(rs.uniform(-.055, .06 if i < 34 else -.02)), rs.uniform(-.004, .010))
        o = norm(p - CROWN_C)
        ln = (.024 + .070 * rs.rand()**2) * (1 if i < 34 else .6)
        salt.append(crystal(p, o * .7 + UP * .8 + rs.normal(size=3) * .22, ln, .008 + ln * .14, rs, "old_salt", 5, flat=rs.rand() < .1))
    out.append(join(salt, "crown_salt"))
    return [p.weight("Crown").tint(wet=.05) for p in out]


# ---------------------------------------------------------------- 弔い布の頭
SKULL = Loft([(z, z, x, f, b, dy, 2.1) for z, x, f, b, dy in [
    (2.420, .100, .100, .106, 0), (2.480, .098, .118, .118, 0), (2.550, .120, .152, .136, 0), (2.620, .134, .160, .156, 0), (2.700, .138, .156, .166, 0), (2.770, .126, .136, .156, 0), (2.820, .094, .098, .118, -.004), (2.850, .050, .052, .066, -.006), (2.862, .001, .001, .001, -.008)]])
WRAPS = ((2.500, .010, .012, .086, .006, 3), (2.545, -.010, -.018, .090, .012, 3), (2.600, .014, .016, .094, .008, 2), (2.655, -.012, .020, .096, .016, 2), (2.700, .018, -.016, .092, .011, 2), (2.748, -.006, .020, .086, .015, 1), (2.788, .012, -.010, .076, .010, 1), (2.828, .004, .006, .066, .006, 1))
NOD = np.radians(10)                                         # 待機では頭がうなだれる。その分だけ、垂れた物を後ろへ起こして作る (作った形のままだと、1 回きりのクリップの始めと終わりで前へ浮く)


def plumb(P):
    """王冠の縁を越えて下がる所を、縁の点のまわりに NOD だけ後ろへ起こす。"""
    P = np.array(P, float)
    d = P - [0, -.376, 2.478]
    a = NOD * smoothstep(2.478, 2.400, P[..., 2]) * (P[..., 1] < -.30)
    P[..., 1] = -.376 + d[..., 1] * np.cos(a) - d[..., 2] * np.sin(a)
    P[..., 2] = 2.478 + d[..., 1] * np.sin(a) + d[..., 2] * np.cos(a)
    return P


CHIN = plumb([(0, -.165, 2.565), (0, -.376, 2.478), (0, -.412, 1.700)])      # 垂れた端の骨。王冠の前の縁を越えて、胸へ下がる


def relief(H, z):
    """布ごしの顔: 眉と鼻筋、落ちた目、開きかけた口 (歌い出す前に息を吸った形)。"""
    a = np.abs(wrap(H))
    return .020 * bump(a, 0, 10) * bump(z, 2.625, .040) + .011 * bump(a, 0, 44) * bump(z, 2.698, .018) - .020 * bump(a, 27, 13) * bump(z, 2.652, .024) - .026 * bump(a, 0, 14) * bump(z, 2.551, .023)


def shroud(rig):
    hd = rig["Head"].head
    for i, z in enumerate((2.62, 2.755, 2.645, 2.525)):
        rig.add_rider(f"Wrap{i}", "Head", [0, 0, z], [0, 0, z + .06], z=FRONT, lag=.04 if i else .01, most=1.4 if i else .3)
    ths = np.arange(26) * 360 / 26
    H, Z = np.meshgrid(ths, np.array([2.425, 2.47, 2.505, 2.530, 2.553, 2.576, 2.605, 2.635, 2.660, 2.694, 2.73, 2.77, 2.81, 2.838, 2.856, 2.862]))
    P = SKULL.at(H, Z, relief(H, Z) + .003 * noise2(H / 12, Z * 40, 3))
    low = lambda V: (lambda k: {"Neck": 1 - k, "Wrap0": k})(smoothstep(2.44, 2.50, V[:, 2]))
    out = [sheet(P, "old_shroud_in", True, flip=B._grid_flip(P), name="mask").weight(low)]
    vv, bulge = np.array([-1, -.86, 0, .86, 1.0]), np.array([-.004, .0055, .0085, .0055, -.004])
    for n, (z0, tf, tl, w, off, bone) in enumerate(WRAPS):   # 斜めに巻いた帯
        H, V = np.meshgrid(ths, vv)
        q = np.radians(H)
        frill = .010 * noise2(H / 17, V * 0 + n, 7)
        Z = z0 + tf * np.cos(q) + tl * np.sin(q) + V * (w / 2 + frill * np.sign(V))
        o = off + bulge[:, None] + .75 * relief(H, Z) + .0045 * np.sin(V * 9 + 3 * noise2(H / 40, .3, n)) * (np.abs(V) < .9)
        P = SKULL.at(H, np.minimum(Z, 2.858), o)
        out.append(sheet(P, "old_shroud", True, flip=B._grid_flip(P), edge=np.array([0, .004, .03, .004, 0])[:, None] * np.ones(26), name="wrap").weight(f"Wrap{bone}").density(1.35))
    # 顎を縛る縦の帯 (弔いの結び方)。頭の頂の左で結ぶ
    a = np.arange(26) * 2 * np.pi / 26
    rad = np.stack([np.sin(a), 0 * a, np.cos(a)], 1)
    rows = []
    for v, b in zip(vv, bulge):
        p = np.array([0, -.010, 2.655]) + rad * [.154, 1, .209] + rad * [b, 0, b] + Y * (v * .036 + .012 * np.sin(a * 2))[:, None]
        rows.append(p)
    P = np.stack(rows)
    out.append(sheet(P, "old_shroud", True, flip=B._grid_flip(P), edge=np.array([0, .004, .03, .004, 0])[:, None] * np.ones(26), name="wrap").weight("Wrap1").density(1.35))
    k = np.array([.075, -.010, 2.862])
    t = np.linspace(0, 2 * np.pi, 9)
    out.append(tube(k + np.stack([np.cos(t) * .016, np.sin(t) * .022, .006 * np.sin(t * 2)], 1), .013, "old_shroud", 6, caps=False, up=UP, name="wrap").weight("Wrap1"))
    # 垂れた端 2 枚
    rig.add_chain("Veil_", "Head", CHIN, z=FRONT, stiff=3.4, damp=3.6, grav=9.5, r=.105, inertia=.12, limit=34, fold=100, follow=.5)
    for x0, wd, end, sd, y in ((.018, .150, 1.0, 2, 0), (-.062, .092, .74, 6, -.012)):
        L = np.array([(-.150, 2.572), (-.250, 2.520), (-.345, 2.496), (-.394, 2.440), (-.400, 2.300), (-.414, 2.080), (-.412, 1.880), (-.405, 1.690)])
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(L, axis=0), axis=1))]) / 1.13
        U, V = np.meshgrid(lin(-1, 1, 8), lin(0, 1, 17))
        q = pchip(s / s[-1], L, (V * end).ravel()).reshape(V.shape + (2,))
        gather = .42 + .58 * smoothstep(0, .30, V * end)
        x = x0 * smoothstep(0, .35, V) + U * wd / 2 * gather + .018 * np.sin(V * 5 + sd) * V
        f = (.006 + .015 * V) * B.pleat(U * 1.6 + .5 * noise2(U * 2, V * 2, sd), .8)
        z = q[..., 1] - .055 * noise2(U * 2.6, .4, sd) * smoothstep(.85, 1, V)
        P = plumb(np.stack([x, q[..., 0] - f - .012 + y, z], -1))
        W1, W2 = smoothstep(.0, .12, V * end), smoothstep(.17, .32, V * end)
        out.append(thick(P, .005, "old_shroud", rim=.0015, ref=[0, 0, 2.1], name="end").weight(B.by_grid(P, {"Wrap3": 1 - W1, "Veil_1": W1 * (1 - W2), "Veil_2": W1 * W2})).density(1.2))
    from oldren_model import TIDE
    return [p.tint(wet=lambda V: np.clip(.60 + (TIDE - V[:, 2]) / .5, 0, 1)) for p in out]


def bare(rig):
    """布の下の頭。濡れた長い髪が顔の両脇へ落ち、間は影だけ。前の 4 筋は王冠の縁を越えて下がり、揺れる (弔い布の端と骨を分けるのは、布だけを落とせるように)。"""
    from garum_model import strip
    rig.add_chain("Lock_", "Head", [CHIN[0], CHIN[1], plumb([(0, -.412, 2.04)])[0]], z=FRONT, stiff=7.0, damp=3.6, grav=9.5, r=.105, inertia=.12, limit=34, fold=100, follow=.5)
    ths = np.arange(18) * 20.0
    H, Z = np.meshgrid(ths, np.array([2.42, 2.48, 2.55, 2.62, 2.70, 2.76, 2.80, 2.828]))
    P = SKULL.at(H, Z, -.016)
    out = [sheet(P, "old_black", True, flip=B._grid_flip(P), name="shade").weight(lambda V: (lambda k: {"Neck": 1 - k, "Head": k})(smoothstep(2.44, 2.50, V[:, 2]))).density(.2)]
    H, V = np.meshgrid(np.arange(32) * 11.25, np.array([0, .22, .44, .64, .80, .91, .97, 1]))
    A = np.abs(wrap(H))
    low = np.interp(A, [0, 24, 46, 70, 180], [2.752, 2.735, 2.60, 2.47, 2.44]) + .020 * noise2(H / 9, .5, 3)         # 顔の前だけ開き、横と後ろは首まで
    Z = low + (2.858 - low) * V
    P = SKULL.at(H, np.minimum(Z, 2.858), -.004 + .007 * np.sin(np.radians(H * 13)) * smoothstep(2.857, 2.80, Z))
    out.append(sheet(P, "old_hair", True, flip=B._grid_flip(P), name="hair").weight(lambda V: (lambda k: {"Neck": 1 - k, "Head": k})(smoothstep(2.36, 2.52, V[:, 2]))).density(1.3))
    rs = np.random.RandomState(12)
    hang = lambda V: (lambda k: {"Neck": 1 - k, "Head": k})(smoothstep(2.36, 2.52, V[:, 2]))
    for h0, end, w0, dr in ((-24, 2.50, .030, 5), (-13, 2.575, .022, -5), (17, 2.53, .026, 4), (27, 2.47, .032, -4), (4, 2.655, .016, 3)):      # 顔の前に垂れる筋。影の縁を細く、ふぞろいにする
        z = lin(2.825, end, 6)
        p = SKULL.at(h0 + dr * np.sin(lin(0, 3, 6)), z, .008 + .012 * lin(0, 1, 6))
        out.append(strip(p, w0 * np.array([.7, 1.1, 1.2, 1.0, .75, .12]), norm(p * [1, 1, 0] + UP * .02), "old_hair", .007, "hair").weight(hang).density(1.2))
    for layer, n in ((0, 15), (1, 15)):
        for i in range(n):
            h = (i + .5) / n * 296 + 32 + rs.normal() * 4        # 正面は上の筋だけ
            a = wrap(h)
            z = np.array([2.835, 2.79, 2.72, 2.63, 2.54, 2.45, 2.37 - .05 * rs.rand()])
            part = np.interp(z, [2.54, 2.79], [1.0, .82])        # 顔の際の筋は、上で真ん中へ寄る
            p = SKULL.at(a * part + rs.normal() * 3, np.maximum(z, 2.60), .004 + .010 * layer + .010 * np.array([0, .3, .8, 1.2, 1.5, 1.7, 1.9]))
            p[:, 2] = z
            w = np.array([.030, .046, .054, .052, .044, .032, .008]) * rs.uniform(.8, 1.2)
            out.append(strip(p, w, norm(p * [1, 1, 0] + UP * .02), "old_hair", .010, "hair").weight(hang).density(1.2))
    for x, end, w in ((-.118, 1.98, .034), (-.150, 2.12, .030), (.112, 2.05, .034), (.148, 2.16, .028)):
        s = np.sign(x)
        p = np.array([(.62 * x, -.118, 2.80), (.86 * x, -.150, 2.71), (.98 * x, -.190, 2.60), (x, -.262, 2.525), (x, -.350, 2.498), (x, -.398, 2.430), (x, -.402, 2.30), (x - s * .006, -.412, 2.18), (x - s * .010, -.412, end)])
        p[-2:, 2] = [(2.30 + end) / 2, end]
        p[5:, 0] += .010 * np.sin(np.arange(4) * 2.1 + x * 40)     # 濡れて、少しうねる
        p = plumb(p)
        o = np.array([(s * .3, -1, .3)] * 3 + [(0, -.6, 1)] * 2 + [(0, -1, .2)] * 4)
        q = np.clip(p[:, 2], 0, 9)
        W1 = np.array([0, 0, .1, .6, 1, 1, 1, 1, 1.]).repeat(3)
        W2 = np.array([0, 0, 0, 0, .25, .8, 1, 1, 1.]).repeat(3)
        out.append(strip(p, w * np.array([.8, 1, 1.1, 1.1, 1.0, .85, .70, .50, .12]), o, "old_hair", .009, "hair").weight({"Head": 1 - W1, "Lock_1": W1 * (1 - W2), "Lock_2": W1 * W2}).density(1.2))
    return [p.tint(wet=.6) for p in out]


# ---------------------------------------------------------------- 両手剣 (原点 = 右の握り、+Z = 刃先、-Y = 切る側)
CHIPS = {1: ((.42, .013), (.86, .017), (1.245, .030), (1.52, .012)), -1: ((.63, .018), (1.085, .026), (1.37, .015))}


def sword():
    z0, z1 = .245, .940
    hz = z0 + (z1 - z0) * np.array([0, .03, .08, .16, .30, .50, .72, .90, .97, 1])
    hw = np.array([.0325, .0300, .0240, .0200, .0178, .0164, .0150, .0130, .0095, .0038])
    zs = np.concatenate([[.135, .165, .205], hz, [1.0, 1.16, 1.31, 1.44, 1.58, 1.64, 1.685, 1.708, SWORD_TIP]] + [[c - .020, c, c + .020] for s in CHIPS.values() for c, _ in s])
    zs = np.unique(np.round(zs, 4))
    W = pchip([.135, .205, .45, .95, 1.30, 1.50, 1.62, 1.685, 1.72], [.0580, .0640, .0680, .0710, .0680, .0590, .0450, .0290, .0130], zs)      # 先は、床に突き続けて丸くすり減っている
    t = pchip([.135, .60, 1.30, 1.62, 1.72], [.0115, .0100, .0080, .0058, .0030], zs)
    side_w = {}
    for s, cs in CHIPS.items():
        side_w[s] = W * (1 + .010 * noise2(zs * 23, s, 4)) - sum(d * np.interp(np.abs(zs - c), [0, .0201], [1, 0]) for c, d in cs)
    cut = (zs >= z0 - 1e-6) & (zs <= z1 + 1e-6)
    h = np.where(cut, np.interp(zs, hz, hw), np.minimum(.016, W * .30))
    bev = {s: np.maximum(np.minimum(W * .66, w - .010), h + (w - h) * .28) for s, w in side_w.items()}
    ys = np.stack([side_w[1], bev[1], h, 0 * W, -h, -bev[-1], -side_w[-1]], 1)
    X = t[:, None] * np.array([.05, .82, 1, 1, 1, .82, .05])
    rows = np.flatnonzero(cut)
    cells = np.ones((len(zs) - 1, 6), bool)
    cells[rows[0]:rows[-1], 2:4] = False
    e = np.array([0, .013, .03, .03, .03, .013, 0])[None] * np.ones((len(zs), 1))
    parts, side = [], {}
    wet = lambda V: np.clip(.62 - (V[:, 2] - 1.16) * .35, 0, 1) * 0 + smoothstep(.90, 1.62, V[:, 2])
    for s in (1, -1):
        P = side[s] = np.stack([X * s, ys, np.repeat(zs[:, None], 7, 1)], -1)
        parts.append(sheet(P, "old_blade", ref=[0, 0, .9], cells=cells, edge=e).tint(wet=wet, wear=.62).density(1.25))
    a, b = rows[0], rows[-1]
    loop = [(i, 2) for i in range(a, b + 1)] + [(b, 3)] + [(i, 4) for i in range(b, a - 1, -1)] + [(a, 3)]
    Q = np.stack([[side[s][i, j] for i, j in loop] for s in (1, -1)])
    n, mid = grid_normals(Q, True), Q.reshape(-1, 3).mean(0)
    parts.append(sheet(Q, "old_blade", True, flip=bool(np.sum(n * (Q - mid)) > 0)))
    tip = np.stack([side[1][-1], side[-1][-1]])
    parts.append(sheet(tip, "old_blade", ref=[0, 0, 1.0]))
    # 柄
    g = lin(-.475, .100, 17)
    parts.append(tube(np.stack([0 * g, 0 * g, g], 1), np.interp(g, [-.475, -.40, -.30, -.19, 0, .10], [.0210, .0238, .0248, .0222, .0246, .0225]), "old_grip", 10, .94, up=Y, caps=False))
    for z, r in ((-.480, .0300), (-.190, .0268), (.096, .0290)):
        parts.append(revolve([(z - .009, .018), (z - .009, r), (z + .009, r), (z + .009, .018)], [0, 0, 0], "old_brass_s", UP, sides=11))
    # 鍔: 中央の鐘の肩から、口の縁が手元へ垂れる。+Y の腕は途中で折れている
    parts.append(revolve([(.094, .020), (.090, .0420), (.100, .0455), (.116, .0390), (.144, .0325), (.164, .0270), (.174, .0165), (.177, .0)], [0, 0, 0], "old_brass_s", UP, sides=14, sx=.78))
    a = lin(-1, .56, 18)
    q = np.abs(a)
    path = np.stack([0 * a, a * .215, .134 + .016 * np.sin(np.minimum(q / .5, 1) * np.pi) - .104 * q**2.4], 1)
    r = np.interp(q, [0, .4, .8, 1], [.0195, .0155, .0165, .0220])
    r[-1] = .009
    parts.append(tube(path, r, "old_brass_s", 9, .74, up=UP))
    parts.append(dome([0, -.216, .027], [0, -.55, -1], .0230, .0165, "old_brass_s", 9, 3))
    # 柄頭: 輪だけ。中の玉は落ちて、下がっていた針金が残る
    c = np.linspace(0, 2 * np.pi, 19)
    ring = np.stack([0 * c, np.sin(c) * .0440, -.531 - np.cos(c) * .0440], 1)
    parts.append(tube(ring, .0105, "old_brass_s", 7, 1.0, up=np.stack([0 * c, np.sin(c), -np.cos(c)], 1), caps=False))
    parts.append(tube([[0, 0, -.492], [0, .003, -.510], [0, -.004, -.522]], [.0042, .0036, .0020], "old_brass_s", 5, up=Y))
    rs, salt = np.random.RandomState(15), []                 # 透かしの根元と、鍔の折れ口の塩
    for i in range(20):
        s = 1 if i % 2 else -1
        if i < 14:
            z = z0 + .004 + .22 * rs.rand()**2
            p, d = [rs.uniform(-.006, .006), s * np.interp(z, hz, hw), z], [rs.normal() * .7, -s * .7, .8]
        else:
            p, d = path[-1] + rs.normal(size=3) * .006, [rs.normal() * .5, 1, rs.normal() * .5]
        ln = rs.uniform(.014, .036)
        salt.append(crystal(p, d, ln, .0045 + ln * .13, rs, "old_salt", 5))
    parts.append(join(salt, "sword_salt"))
    for p in parts:
        p.name = p.name or "sword"
    return parts


def held(rig):
    b = rig["WeaponR"]
    b.deform = True
    out = sword()
    for p in out:
        p.V = b.head + p.V @ np.stack([b.R[:, 0], -b.R[:, 2], b.R[:, 1]])
        p.weight("WeaponR")
    return out
