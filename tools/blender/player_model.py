"""主人公「鳴らし手」の形。寸法と部品の並びだけを書く (共通の作り方は kov/)。"""
import numpy as np
from kov.mathx import norm, ortho, pchip, smoothstep, bump, noise2, fbm, UP, FRONT, LEFT
from kov.mesh import (Loft, join, sheet, thick, tube, revolve, dome, box, mirror, grid_at, lin, rimmed, lames)
from kov import body as B
from kov.rig import Rig

MATERIALS = ["brass", "brass_plain", "iron", "cloak", "cloak_back", "cowl", "indigo", "indigo_trim", "padded", "trousers", "leather", "glove", "cord", "void"]

# 胴の下地 (t = 高さ m)
TORSO = Loft([(z, z, rx, f, b, dy, e) for z, rx, f, b, dy, e in [
    (.84, .160, .112, .128, 0, 2.2), (.95, .162, .115, .125, 0, 2.2), (1.04, .142, .106, .104, 0, 2.2), (1.12, .138, .108, .098, 0, 2.2),
    (1.22, .160, .126, .114, 0, 2.3), (1.32, .176, .130, .124, 0, 2.3), (1.40, .160, .104, .110, 0, 2.2), (1.45, .100, .078, .086, 0, 2.0), (1.51, .066, .066, .070, 0, 2.0)]])


def spine_weights(V):
    z = V[:, 2]
    names = ["Hips", "Spine", "Chest", "UpperChest"]
    W, rest = {}, np.ones(len(V))
    for n, j in zip(names, [1.040, 1.150, 1.279, None]):
        if j is None:
            W[n] = rest
        else:
            k = smoothstep(j - .05, j + .05, z)
            W[n], rest = rest * (1 - k), rest * k
    return W


def torso():
    ts = lin(.84, 1.51, 12)
    P = grid_at(TORSO, np.arange(20) * 18.0, ts, .004 + .004 * np.sin(ts * 60)[:, None])
    under = sheet(P, "padded", True, flip=B._grid_flip(P)).weight(spine_weights)
    under.tint(wear=.3)
    out = [under]
    # 胸当て: 中央に稜線、下端は尖る
    ths = np.array([-104, -98, -84, -70, -56, -43, -31, -20, -11, -5, 0, 5, 11, 20, 31, 43, 56, 70, 84, 98, 104.])
    v = rimmed(0, 1, 9, .035)
    H, V = np.meshgrid(ths, v, indexing="xy")
    a = np.abs(H)
    top = np.interp(a, [0, 14, 34, 52, 74, 104], [1.385, 1.392, 1.425, 1.418, 1.315, 1.255])
    bot = 1.085 - .035 * bump(H, 0, 26)
    z = top + (bot - top) * V
    keel = .024 * np.exp(-(a / 13.0)) * smoothstep(1.42, 1.28, z)
    chest = .014 * bump(a, 42, 26) * bump(z, 1.29, .075)
    waist = .010 * smoothstep(1.13, 1.07, z)
    P = TORSO.at(H, z, .016 + keel + chest + waist)
    out.append(thick(P, .005, "brass", rim=.004, rim_w=.013, ref=[0, 0, 1.25], name="breast").weight(
        lambda q: {"Chest": smoothstep(1.33, 1.17, q[:, 2]) * .75, "UpperChest": 1 - smoothstep(1.33, 1.17, q[:, 2]) * .75}))
    # 背当て (外套の下)
    H, V = np.meshgrid(lin(112, 248, 13), lin(0, 1, 7), indexing="xy")
    P = TORSO.at(H, 1.40 + (1.09 - 1.40) * V, .014)
    out.append(thick(P, .005, "iron", rim=.003, ref=[0, 0, 1.25]).weight(spine_weights).density(.6))
    # 腰の重ね帯 (下ほど開く)
    for i, (zt, zb, r0, r1) in enumerate([(1.105, 1.045, .009, .026), (1.062, .992, .025, .038), (1.008, .928, .034, .056)]):
        ts = np.array([0, .15, .6, 1])
        z = zt + (zb - zt) * ts
        off = r0 + (r1 - r0) * ts**1.5
        a = np.abs((np.arange(24) * 15.0 + 180) % 360 - 180)
        back = 1 - .45 * bump(a, 180, 70)
        if i == 2:                                          # いちばん下の板の角は、背中側で外套を突き抜ける。開きを抑える
            back = np.minimum(back, 1 - .72 * smoothstep(95, 130, a))
        P = grid_at(TORSO, np.arange(24) * 15.0, z, off[:, None] * back)
        P[..., 2] -= .016 * bump((np.arange(24) * 15.0 + 180) % 360 - 180, 0, 24)[None]
        out.append(thick(P, .004, "iron", True, rim=.003, rim_w=.009, flip=B._grid_flip(P)).weight(
            [{"Spine": .75, "Hips": .25}, {"Spine": .3, "Hips": .7}, "Hips"][i]))
        for th in (62, -62) if i else ():
            p = TORSO.at(th, z[1], off[1] + .001)
            out.append(dome(p, ortho(p, UP), .006, .005, "brass_plain", 6, 2).weight([{"Spine": .75, "Hips": .25}, {"Spine": .3, "Hips": .7}, "Hips"][i]))
    # 腰帯と留め具、吊り下げ物
    P = grid_at(TORSO, np.arange(30) * 12.0, [1.075, 1.071, 1.035, 1.031], np.array([.030, .034, .037, .033])[:, None] * (1 - .35 * B.bump(np.arange(30) * 12.0, 180, 60)))
    P[..., 2] -= .010 * np.cos(np.arange(30) * 12.0 * B.DEG)[None]
    out.append(sheet(P, "leather", True, flip=B._grid_flip(P), edge=np.array([0, .004, .004, 0])[:, None] * np.ones(30)).weight({"Spine": .55, "Hips": .45}))
    c = TORSO.at(0, 1.043, .040)
    ring = np.array([c + [np.cos(a) * .030, 0, np.sin(a) * .026] for a in np.linspace(0, 2 * np.pi, 13)])
    out.append(tube(ring, .0055, "brass_plain", 6, caps=False, up=FRONT).weight({"Spine": .55, "Hips": .45}))
    out.append(box(c + [.008, -.004, 0], LEFT, UP, FRONT, (.05, .006, .006), "brass_plain").weight({"Spine": .55, "Hips": .45}))
    # 右の腰: 澄み水の瓶、左の腰: 革の小物入れ
    f = TORSO.at(-66, .955, .078)
    out.append(revolve([(-.062, 0), (-.060, .020), (-.050, .029), (-.015, .031), (.012, .024), (.026, .012), (.044, .011), (.047, .015), (.054, .015), (.056, 0)],
                       f, "brass_plain", UP + LEFT * -.12, sides=12).weight({"Hips": .7, "RightUpperLeg": .3}))
    out.append(tube([f + [.0, 0, .036], f + [.012, 0, .07], TORSO.at(-64, 1.05, .034)], .004, "cord", 5).weight("Hips"))
    f = TORSO.at(72, .955, .082)
    x = ortho(f, UP)
    out.append(box(f, np.cross(UP, x), UP, x, (.085, .095, .040), "leather", .28).weight({"Hips": .7, "LeftUpperLeg": .3}))
    out.append(box(f + x * .010 + UP * .022, np.cross(UP, x), UP, x, (.092, .058, .036), "leather", .28).weight({"Hips": .7, "LeftUpperLeg": .3}))
    out.append(dome(f + x * .027 + UP * .004, x, .008, .007, "brass_plain", 7, 2).weight({"Hips": .7, "LeftUpperLeg": .3}))
    return out


HW = 0.93   # 兜の横幅の倍率


def helmet():
    """鐘形の兜。竜頭 (上の輪)、乳 (いぼ)、2 本の帯、閉じた面頬。"""
    c = np.array([0, .004, 0])
    prof = [(1.500, .156), (1.506, .163), (1.516, .164), (1.530, .152), (1.552, .1395), (1.556, .1435), (1.570, .1420), (1.574, .1360), (1.62, .1275),
            (1.66, .1225), (1.694, .1175), (1.698, .1215), (1.710, .1195), (1.714, .1140), (1.738, .1040), (1.758, .0880), (1.774, .0640), (1.784, .0340), (1.787, 0)]
    keys = [(i, h, r * HW, r * 1.03, r * 1.02, 0, 2.0) for i, (h, r) in enumerate(prof)]
    L = Loft(keys, c)
    zs = np.array([p[0] for p in prof])

    def ti(z):
        return np.interp(z, zs, np.arange(len(zs)))
    nu = 32
    P = grid_at(L, np.arange(nu) * 360 / nu, np.arange(len(prof)))
    th = (np.arange(nu) * 360 / nu + 180) % 360 - 180
    dark = (zs[:-1, None] > 1.53) & (zs[:-1, None] < 1.695) & (np.abs(th + 180 / nu)[None] < 52)
    a = sheet(P, "brass", True, flip=B._grid_flip(P), edge=np.where(zs < 1.55, np.abs(zs - 1.500), 1.0)[:, None] * np.ones(nu), cells=~dark)
    b = sheet(P * [1, 1, 1], "void", True, flip=B._grid_flip(P), cells=dark)
    inn = [(1.502, .155), (1.53, .142), (1.60, .115), (1.62, 0)]
    Q = grid_at(Loft([(i, h, r * HW, r * 1.03, r * 1.02) for i, (h, r) in enumerate(inn)], c), np.arange(nu) * 360 / nu, np.arange(4))
    out = [a, b, sheet(Q, "void", True, flip=not B._grid_flip(Q)).density(.2)]
    # 面頬: 目の細い横穴と、息の縦穴
    cols = np.array(sorted([0] + [s * x for s in (-1, 1) for x in (5, 10, 13, 17, 20, 24, 27, 33, 44, 55, 66)]), float)
    rows = np.array([1.722, 1.714, 1.696, 1.6735, 1.6585, 1.642, 1.622, 1.586, 1.570, 1.553, 1.530, 1.514])
    H, Z = np.meshgrid(cols, rows, indexing="xy")
    u = np.abs(H) / 66
    # 目の穴は外へ向かって少し下がる。下端の中央は尖る
    Zs = Z - .010 * np.abs(H) / 44 * bump(Z, 1.666, .03) - .022 * bump(H, 0, 16) * smoothstep(1.56, 1.515, Z) + .012 * smoothstep(.5, 1, u) * smoothstep(1.56, 1.515, Z)
    smooth = Loft([(z, z, r * HW, r * 1.03, r * 1.02) for z, r in [(1.49, .160), (1.53, .150), (1.57, .1385), (1.62, .1290), (1.66, .1240), (1.70, .1210), (1.73, .1130)]], c)
    prow = .030 * np.exp(-np.abs(H) / 15) * np.interp(Z, [1.51, 1.56, 1.62, 1.66, 1.70, 1.722], [.55, .95, 1.0, .72, .35, .10])
    brow = .007 * bump(Z, 1.690, .010) * smoothstep(66, 40, np.abs(H))
    under = .004 * bump(Z, 1.640, .010) * smoothstep(60, 40, np.abs(H))
    P = smooth.at(H, Zs, .010 + prow + brow + under)
    ci, cj = np.arange(len(rows) - 1), np.arange(len(cols) - 1)
    ca = np.abs((cols[:-1] + cols[1:]) / 2)
    ra = (rows[:-1] + rows[1:]) / 2
    eye = (ra[:, None] < 1.6735) & (ra[:, None] > 1.6585) & (ca[None] > 5) & (ca[None] < 44)
    slot = np.zeros_like(eye)
    for lo, hi, zb, zt in ((10, 13, 1.553, 1.622), (17, 20, 1.553, 1.622), (24, 27, 1.570, 1.622)):
        slot |= (ca[None] > lo) & (ca[None] < hi) & (ra[:, None] > zb) & (ra[:, None] < zt)
    out.append(thick(P, .006, "brass", rim=.003, rim_w=.008, ref=c + [0, 0, 1.62], holes=eye | slot, hole_mat="void", name="visor"))
    # 面頬の軸
    for s in (1, -1):
        p = smooth.at(70 * s, 1.690, .004)
        d = norm((p - c) * [1, 1, 0])
        out.append(revolve([(0, .020), (.006, .020), (.009, .016), (.010, .010), (.016, .008), (.018, 0)], p, "brass_plain", d, UP, 12))
    # 乳: 上の帯の上に並べる
    for i in range(12):
        t = i * 30 + 15
        p = L.at(t, ti(1.7285), -.001)
        out.append(dome(p, norm((p - c - [0, 0, 1.64]) * [1, 1, .9]), .0085, .010, "brass_plain", 7, 3))
    # 竜頭: 前後に渡る太い輪と、根元の座
    out.append(revolve([(1.776, .046), (1.785, .044), (1.792, .034), (1.794, .0)], c, "brass_plain", UP, sides=16))
    arc = np.linspace(-15, 195, 13) * B.DEG
    path = np.stack([np.zeros(13), .004 - np.cos(arc) * .030, 1.796 + np.sin(arc) * .026], 1)
    out.append(tube(path, np.interp(arc, [0, 1.57, 3.14], [.0085, .0105, .0085]), "brass_plain", 8, 1.25, up=LEFT))
    for s in (1, -1):
        out.append(dome([0, .004 + s * .036, 1.800], [0, s, .25], .008, .010, "brass_plain", 6, 2))
    h = join(out, "helmet").weight("Head").density(1.45)
    return [h]


def cowl():
    """首に巻いた厚い布。鎧の縁にかぶさり、前は垂れる。"""
    nu = 36
    th = (np.arange(nu) * 360 / nu + 180) % 360 - 180
    prof = [(1.470, .080, .082), (1.502, .098, .098), (1.508, .118, .112), (1.490, .142, .126), (1.455, .168, .140), (1.425, .190, .148), (1.398, .200, .154), (1.385, .196, .150), (1.395, .180, .140)]
    L = Loft([(i, z, rx, ry, ry * 1.06, .004, 2.15) for i, (z, rx, ry) in enumerate(prof)])
    t = np.interp(np.linspace(0, 8, 14), np.arange(9), np.arange(9))
    T, H = np.meshgrid(t, th, indexing="ij")
    a = np.abs(H)
    ang = np.radians(H)
    ph = T * .62 + .55 * np.cos(ang * 1 + .6) + .35 * noise2(np.cos(ang) * 1.5 + 9, np.sin(ang) * 1.5, 3)
    fold = .010 * B.pleat(ph, .8) * smoothstep(0, 2, T) + .006 * fbm(np.cos(ang) * 3 + 2, np.sin(ang) * 3 + T * .8, 8)
    P = L.at(H, T, fold)
    front = np.exp(-(a / 30) ** 2)
    k = smoothstep(1, 7, T)
    P[..., 2] -= front * (.055 * k + .012) + .010 * np.sin(ang * 5 + T) * k * .5
    P[..., 1] -= front * .020 * k
    p = sheet(P, "cowl", True, flip=B._grid_flip(P[2:6]), name="cowl")

    def w(V):
        k = smoothstep(1.46, 1.505, V[:, 2]) * .55
        s = np.clip((np.abs(V[:, 0]) - .09) / .10, 0, 1) * .55 * (1 - k)
        return {"Neck": k, "LeftShoulder": np.where(V[:, 0] > 0, s, 0), "RightShoulder": np.where(V[:, 0] <= 0, s, 0), "UpperChest": 1 - k - s}
    p.weight(w).tint(wet=.25)
    # 留め具: 右前の丸い鐘の紋
    out = [p]
    return out


def chest_bell(rig):
    """胸の割れた小鐘。前から左へ稲妻形に裂け、裏が見える。"""
    top = np.array([0, -.196, 1.325])
    rig.add_chain("ChestBell", "UpperChest", [top, top - UP * .10], stiff=14.0, damp=3.0, grav=9.0, r=.02, inertia=.15, limit=50)
    prof = [(0, .008), (-.004, .020), (-.014, .0295), (-.030, .0335), (-.050, .0360), (-.054, .0380), (-.059, .0380), (-.063, .0375), (-.078, .0440), (-.088, .0520), (-.092, .0525)]
    nu = 20
    L = Loft([(i, h, r, r, r) for i, (h, r) in enumerate(prof)], top + [0, 0, -.014])
    P = grid_at(L, np.arange(nu) * 360 / nu, np.arange(len(prof)))
    holes = np.zeros((len(prof) - 1, nu), bool)
    for r, (j, w) in enumerate([(None, 0), (None, 0), (None, 0), (1, 1), (0, 2), (0, 1), (0, 1), (0, 1), (nu - 1, 2), (nu - 1, 2)]):
        if j is not None:
            holes[r, [(j + q) % nu for q in range(w)]] = True
    # 裂け目の縁をずらして、ぎざぎざにする
    rs = np.random.RandomState(4)
    for r in range(3, len(prof)):
        for j in (nu - 1, 0, 1, 2, 3):
            a = rs.uniform(-4.5, 4.5)
            P[r, j] = L.at(j * 360 / nu + a, r)
    bell = thick(P, .0035, "brass", True, inner="full", inner_mat="void", rim=0, flip=B._grid_flip(P), holes=holes)
    parts = [bell]
    ring = np.array([top + [np.cos(a) * .011, 0, np.sin(a) * .011 - .004] for a in np.linspace(0, 2 * np.pi, 11)])
    parts.append(tube(ring, .0035, "brass_plain", 6, caps=False, up=FRONT))
    parts.append(revolve([(-.105, 0), (-.103, .008), (-.096, .011), (-.088, .008), (-.080, .003), (-.03, .003)], top, "iron", UP, sides=8))
    b = join(parts, "chest_bell").weight("ChestBell1").density(1.8)
    out = [b]
    for s in (1, -1):
        path = pchip([0, .35, .7, 1], [[.135 * s, -.075, 1.425], [.100 * s, -.150, 1.375], [.045 * s, -.188, 1.338], [.004 * s, -.198, 1.326]], lin(0, 1, 10))
        out.append(tube(path, .0065, "cord", 7, up=FRONT).weight("UpperChest"))
    return out


def cloths(rig):
    out = list(B.cloak(rig, "cloak_back", "cloak", capelet=("cowl", .235, .012, 21)))
    ph = dict(stiff=10.0, damp=5.0, grav=9.0, r=.03, inertia=.18, limit=72, fold=40)
    cols = [("SkirtFL_", 20, "a"), ("SkirtL_", 78, "b"), ("SkirtBL_", 142, "b"), ("SkirtBR_", -142, "b"), ("SkirtR_", -78, "b"), ("SkirtFR_", -20, "a")]
    hem = {"a": .43, "b": .53}
    for n, th, k in cols:
        d = np.array([np.sin(th * B.DEG), -np.cos(th * B.DEG), 0])
        p0 = TORSO.at(th, .955, .030 if abs(th) < 90 else .012)
        fl = .055 if k == "a" else .07 if abs(th) < 90 else .035
        pts = [p0 + d * fl * f**.8 + UP * ((hem[k] - .955) * f) for f in (0, .5, 1)]
        rig.add_chain(n, "Hips", pts, z=d, **{**ph, **(dict(limit=95, fold=60) if k == "a" else {})})   # 前の 2 列は、上げた太ももに乗るので大きく振れてよい
    sv = [0, .5, 1]
    out.append(B.panel(rig, "indigo_trim", -33, 33, TORSO, .965, .43, ["SkirtFR_", "SkirtFL_"], [-20, 20], sv, .055, 2.5, 17, 11, .010, off=.030, point=.05).density(1.25))
    for s, n in ((1, "L"), (-1, "R")):
        a = B.panel(rig, "indigo", *sorted((44 * s, 112 * s)), TORSO, .965, .55, [f"Skirt{n}_"], [78 * s], sv, .07, 3.5, 13, 8, .014, off=.026, seed=6 + s, point=.0)
        b = B.panel(rig, "indigo", *sorted((104 * s, 186 * s)), TORSO, .965, .52, [f"SkirtB{n}_"], [142 * s], sv, .035, 3, 9, 6, .008, off=.012, seed=9 + s).density(.6)
        out += [a, b]
    return out


def limbs(rig):
    ax, kn = rig["LeftUpperArm"], rig["LeftLowerLeg"]
    la = rig["LeftLowerArm"]
    elbow = norm(ax.dir - la.dir) * 1.0
    left = [
        B.sleeve(rig, "indigo"),
        B.hand(rig, "glove").density(1.2),
        B.gauntlet(rig, "brass"),
        B.cop(la.head - ortho([.25, 1, .25], norm(ax.dir + la.dir)) * .015, norm(ax.dir + la.dir), ortho([.25, 1, .25], norm(ax.dir + la.dir)), FRONT, .056, .120, "brass", 64, .024, .006).weight(
            {"LeftUpperArm": .5, "LeftLowerArm": .5}),
        B.trousers(rig, "trousers"),
        B.boot(rig, "leather", "void", "iron", width=1.12),
        B.greave(rig, "brass"),
        B.cop(kn.head, norm(rig["LeftUpperLeg"].dir + kn.dir), FRONT, LEFT, .064, .135, "brass", 84, .026, .010).weight({"LeftUpperLeg": .45, "LeftLowerLeg": .55}),
        B.pauldron(rig, "brass", 1.16, lift=.012),
    ]
    for d in (.10, .30):
        P = B.limb_grid([kn.head + kn.dir * (d - .01), kn.head + kn.dir * (d + .008), kn.head + kn.dir * (d + .026)],
                        [(0, .067 - d * .05, .064 - d * .05, .080 - d * .07), (1, .067 - d * .05, .064 - d * .05, .080 - d * .07)], 4, 14, bend=.005)
        back = [j % 14 for j in range(4, 11)]               # すね当ての後ろだけに見せる革帯
        left.append(sheet(P[:, back], "leather", ref=kn.head + kn.dir * d).weight("LeftLowerLeg"))
    right = [mirror(p) for p in left[:-3]] + [mirror(p) for p in left[-2:]]
    right[1] = mirror(B.hand(Rig(grip={"Left": GRIP}), "glove").density(1.2))        # 剣を持つ手。盾の手と違い、柄が手の平を斜めに通る
    return left + right + [mirror(B.pauldron(rig, "brass", 1.04, n=2, flare=.012, lift=.008))]


GRIP = 36.0         # 右手の柄の傾き (度)。大きいほど、刃が前腕の延長に近くても手首が折れない (animation.md 14.1)


def home():
    import player_clips
    return player_clips.build(["idle"])[0]


def build_parts():
    rig = Rig(grip={"Right": GRIP})
    rig.home = home
    parts = torso() + helmet() + cowl() + chest_bell(rig) + cloths(rig) + limbs(rig)
    return rig, parts
