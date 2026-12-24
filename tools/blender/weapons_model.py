"""武器と盾の形。原点 = 握りの中心。

Blender での向き: 刃先 +Z、切る側 -Y、盾の表 -Y、盾の上 +Z。
glb にすると刃先 +Y、切る側・盾の表 +Z になり、骨 WeaponR / WeaponL の軸とそのまま重なる。
"""
import numpy as np
from kov.mathx import norm, pchip, smoothstep, UP, FRONT, LEFT
from kov.mesh import join, sheet, thick, tube, revolve, dome, box, lin, grid_normals, Part
from kov.body import _grid_flip

Y = np.array([0, 1.0, 0])


def pure(g, white, deep, rough=0.30, metalness=0.12):
    """王の剣の刃。塩の白。錆も欠けも汚れも無く、奥まった所だけが少し沈む。"""
    n = g.noise(9, 3, stretch=(3, 3, 0.4))
    cav = 1.0 - g.ao
    c = g.mix(white, deep, ((n - 0.5) * 0.5 + cav * 0.9).step(0.10, 0.75))
    line = g.edge.step(0.0105, 0.0120) * g.edge.step(0.0150, 0.0135)      # 縁に沿う、まっすぐな彫り線 1 本
    c = g.mix(c, tuple(x * 0.45 for x in deep), line * 0.85)
    c = g.mix(c, (0.80, 0.85, 0.83), g.edge.step(0.0060, 0.0015) * 0.7)
    g.finish(c, (rough + (n - 0.5) * 0.10).clamp(), n * 0.0 + metalness, g.noise(50, 2, stretch=(3, 3, 0.15)) * 0.00006 - line * 0.0010)


def extra_materials(xs=1.0):
    from kov.materials import BRASS, cloth, leather, metal, wood
    return {
        "shield_face": (cloth, dict(dark=(0.012, 0.021, 0.064), light=(0.037, 0.059, 0.150), salt=0.0, rough=0.62, emblem=(0.36, 0.33, 0.25), emblem_at=((-.055 * xs, .035), .40), weave=.005)),
        "wood": (leather, dict(dark=(0.035, 0.022, 0.014), light=(0.115, 0.072, 0.040), stitch=False)),
        # 大鉈: 錆びて黒い身、よく研いだ刃、脂がしみて照る柄 (合わせ目に塩の白)
        "cleaver_body": (metal, dict(base=(0.105, 0.112, 0.118), bright=(0.34, 0.35, 0.34), dark=(0.034, 0.036, 0.040), rust=(0.105, 0.052, 0.026), rough=0.46, metalness=0.85, groove=False, verd=0.85, scratch=(1.5, 1.5, 0.4))),
        "honed": (metal, dict(base=(0.50, 0.52, 0.53), bright=(0.82, 0.83, 0.82), dark=(0.27, 0.28, 0.29), rough=0.20, metalness=0.97, groove=False, scratch=(3, 0.2, 3), scratch_h=0.00010)),
        "greased": (wood, dict(dark=(0.014, 0.009, 0.006), light=(0.062, 0.038, 0.021), rough=0.36, salt=0.7, crack=0.5)),
        # 長槍: 塩で白く枯れた柄、暗い鉄の穂。刃の縁だけが光る
        "bleached": (wood, dict(dark=(0.075, 0.070, 0.060), light=(0.235, 0.225, 0.195), rough=0.72, salt=0.5, crack=0.8)),
        "spearhead": (metal, dict(base=(0.27, 0.29, 0.30), bright=(0.74, 0.76, 0.75), dark=(0.085, 0.095, 0.10), rust=(0.12, 0.066, 0.036), rough=0.30, metalness=0.92, groove=False, verd=0.70, scratch=(3, 3, 0.15), scratch_h=0.00012)),
        # 王の剣: 塩の白の刃と、曇りの無い真鍮
        "salt_white": (pure, dict(white=(0.620, 0.675, 0.655), deep=(0.33, 0.39, 0.39))),
        "royal_brass": (metal, dict({k: v for k, v in BRASS.items() if k not in ("verdigris", "rust")}, groove=False)),
    }


def keeper_sword():
    """鐘守の直剣。鍔は鐘の口、柄頭は小さな鐘。"""
    zs = np.array([.070, .10, .20, .32, .44, .56, .64, .74, .82, .865, .895, .915, .926])
    half = np.interp(zs, [.07, .82, .865, .895, .915, .926], [.0300, .0232, .0205, .0140, .0062, .0004])
    tk = np.interp(zs, [.07, .82, .926], [.0052, .0036, .0012])
    full = smoothstep(.68, .58, zs)
    rows = []
    for z, w, t, f in zip(zs, half, tk, full):
        q = [(0, w), (t * .72, w * .62), (t, w * .30), (t * (1 - .75 * f), 0), (t, -w * .30), (t * .72, -w * .62)]
        rows.append([(x, y, z) for x, y in q] + [(-x, -y, z) for x, y in q])
    P = np.array(rows)
    e = np.tile([0, .009, .02, .02, .02, .009], 2)[None] * np.ones((len(zs), 1))
    blade = sheet(P, "steel", True, flip=_grid_flip(P), edge=e).tint(wear=.6)
    # 柄
    g = lin(-.082, .058, 9)
    grip = tube(np.stack([0 * g, 0 * g, g], 1), np.interp(g, [-.082, -.03, .058], [.0128, .0152, .0136]), "grip", 10, .92, up=Y, caps=False)
    parts = [blade, grip]
    for z in (-.084, .056):
        parts.append(revolve([(-.004, .012), (-.004, .0170), (.004, .0170), (.004, .012)], [0, 0, z], "brass_plain", UP, sides=12, sx=1.0))
    # 鍔: 中央の小鐘と、刃のほうへ反る腕
    parts.append(revolve([(.058, .010), (.058, .021), (.063, .0225), (.070, .0190), (.082, .0165), (.090, .0150), (.092, .0)], [0, 0, 0], "brass_plain", UP, sides=14, sx=.86))
    a = lin(-1, 1, 17)
    path = np.stack([0 * a, a * .098, .066 + .020 * np.abs(a) ** 2.6], 1)
    parts.append(tube(path, np.interp(np.abs(a), [0, .5, .88, 1], [.0085, .0072, .0082, .0100]), "brass_plain", 8, .9, up=UP))
    for s in (1, -1):
        parts.append(dome([0, s * .099, .083], [0, s * .6, 1], .0105, .012, "brass_plain", 8, 3))
    # 柄頭の小鐘 (口が下)
    parts.append(revolve([(-.086, .009), (-.090, .0140), (-.098, .0170), (-.108, .0185), (-.110, .0200), (-.113, .0198), (-.122, .0235), (-.127, .0260), (-.130, .0255), (-.128, .020), (-.118, .013), (-.112, 0)],
                         [0, 0, 0], "brass_plain", UP, sides=16))
    parts.append(revolve([(-.140, 0), (-.138, .0055), (-.132, .0070), (-.126, .0050), (-.116, .002)], [0, 0, 0], "iron", UP, sides=8))
    return join(parts, "keeper_sword")


CLEAVER = dict(length=1.00, hole=(.775, .872))       # 握りから刃先まで (combat.md 8 章)、掛け穴の下端と上端


def cleaver():
    """大鉈。塩漬け蔵の道具。身は先へ向かって鐘の口のように開き、先に鐘形の掛け穴がある。背は錆びて厚く、刃だけがよく研いである。"""
    z0, z1 = CLEAVER["hole"]
    hz = z0 + (z1 - z0) * np.array([0, .07, .20, .45, .70, .88, 1])
    hw = np.array([.0370, .0345, .0265, .0220, .0190, .0125, .0050])      # 鐘の輪郭の半幅 (口が握りの側)
    zs = np.concatenate([[.098, .125, .155, .20, .26, .34, .44, .54, .63, .70, .745], hz, [.905, .940, .972, 1.0]])
    back = pchip([.098, .16, .30, .60, .85, 1.0], [.021, .031, .039, .045, .050, .061], zs)                       # 背の側 (+Y)
    edge = pchip([.098, .125, .18, .25, .40, .65, .85, .94, 1.0], [-.021, -.026, -.060, -.092, -.112, -.126, -.140, -.156, -.178], zs)
    bev = edge + np.interp(zs, [.098, .14, .24, 1.0], [.004, .012, .034, .040])
    t = pchip([.098, .30, .70, 1.0], [.0090, .0085, .0070, .0062], zs)
    c = back + (bev - back) * .50
    w = np.minimum(.022, (back - bev) * .20)
    k = np.array([int(np.argmin(np.abs(hz - z))) if z0 - 1e-6 <= z <= z1 + 1e-6 else -1 for z in zs])
    w = np.where(k >= 0, hw[np.maximum(k, 0)], w)
    ding = .0022 * np.sin(zs * 71) * np.sin(zs * 29 + 1)                    # 背は叩かれて、少し波打つ
    ys = np.stack([back + ding, back - .010, c + w, c, c - w, bev + (c - w - bev) * .35, bev], 1)
    tip = lambda y: smoothstep(.88, 1.0, zs)[:, None] * .050 * np.clip((y + .178) / .239, 0, 1) ** 1.25      # 先の線は刃の角がいちばん遠い
    Z = zs[:, None] - tip(ys)
    X = t[:, None] * np.array([.72, 1, 1, 1, 1, 1, .94])
    rows = np.flatnonzero(k >= 0)
    cells = np.ones((len(zs) - 1, 6), bool)
    cells[rows[0]:rows[-1], 2:4] = False
    parts, side = [], {}
    yb = np.stack([bev, (bev * .45 + edge * .55), edge], 1)
    for s in (1, -1):
        P = side[s] = np.stack([X * s, ys, Z], -1)
        parts.append(sheet(P, "cleaver_body", ref=[0, -.03, .6], cells=cells).tint(wet=.55, wear=.5))
        Q = np.stack([np.stack([t * .94 * s, t * .42 * s, t * 0], 1), yb, zs[:, None] - tip(yb)], -1)
        parts.append(sheet(Q, "honed", ref=[0, -.03, .6]).tint(wear=.85).density(1.2))
        side[s, "tip"] = np.concatenate([P[-1], Q[-1, 1:]])
    flat = lambda a, b, ref: sheet(np.stack([a, (a + b) / 2, b]), "cleaver_body", ref=ref).tint(wet=.6, wear=.6)
    parts.append(flat(side[1][:, 0], side[-1][:, 0], [0, -.05, .55]))        # 背
    parts.append(flat(side[1, "tip"], side[-1, "tip"], [0, -.05, .5]))       # 先
    a, b = rows[0], rows[-1]                                                # 掛け穴の内側
    loop = [(i, 2) for i in range(a, b + 1)] + [(b, 3)] + [(i, 4) for i in range(b, a - 1, -1)] + [(a, 3)]
    W = np.stack([[side[s][i, j] for i, j in loop] for s in (1, -1)])
    n, mid = grid_normals(W, True), W.reshape(-1, 3).mean(0)
    parts.append(sheet(W, "cleaver_body", True, flip=bool(np.sum(n * (W - mid)) > 0)).tint(wear=.9))
    # 柄: 端が前へ反って広がる木。脂で黒く照り、金具の際に塩が吹く
    g = np.array([-.172, -.166, -.150, -.128, -.105, -.080, -.045, 0, .040, .066, .078])
    path = np.stack([0 * g, np.interp(g, [-.172, -.128, -.09, 0], [-.017, -.006, -.001, 0]), g], 1)
    grip = tube(path, [.0120, .0195, .0210, .0178, .0152, .0146, .0156, .0160, .0150, .0156, .0165], "greased", 12, 1.28, up=Y)
    grip.wet = smoothstep(-.05, .105, grip.V[:, 2]) * .85
    parts.append(grip.tint(wear=.7).density(1.5))
    parts.append(box([0, 0, .088], Y, UP, LEFT, (.050, .044, .034), "iron", .22))
    parts.append(box([0, .004, .124], Y, UP, LEFT, (.030, .050, .0235), "iron", .25))
    for z in (.088, .134, -.140):
        for s in (1, -1):
            parts.append(dome([s * (.0165 if z == .088 else .0112 if z > 0 else .0142), -.008 if z < 0 else 0, z], [s, 0, 0], .0068, .0052, "iron", 8, 2))
    rs = np.random.RandomState(13)                                          # 蔵の塩: 金具と身の角にたまった粒
    for i in range(12):
        s = 1 if i % 2 else -1
        parts.append(dome([s * rs.uniform(.008, .012), rs.uniform(-.026, .022), rs.uniform(.106, .152)], [s, rs.uniform(-.5, .5), .5], rs.uniform(.0025, .0050), rs.uniform(.002, .004), "salt", 6, 2))
    return join(parts, "cleaver")


SPEAR = dict(length=1.75, butt=.38)                   # 握りから穂先まで (combat.md 8 章)、握りから石突きまで (膝をつくと、石突きがちょうど床に着く)


def long_spear():
    """長槍。墓所の番の槍。塩で白く枯れた柄の先に、口を手元へ向けた鐘があり、その上から細長い穂が伸びる。石突きは小さな鉄の釣鐘のおもり。"""
    zs = np.array([1.300, 1.320, 1.350, 1.395, 1.440, 1.500, 1.560, 1.620, 1.670, 1.710, 1.735, 1.750])
    half = pchip([1.300, 1.320, 1.350, 1.395, 1.440, 1.560, 1.670, 1.735, 1.750], [.0110, .0125, .0230, .0350, .0385, .0315, .0190, .0062, .0004], zs)
    tk = pchip([1.30, 1.36, 1.44, 1.62, 1.75], [.0120, .0110, .0095, .0062, .0010], zs)
    rows = []
    for z, w, t in zip(zs, half, tk):                   # 菱形の断面に、中央の峰
        q = [(0, w), (t * .34, w * .58), (t * .72, w * .16), (t, 0), (t * .72, -w * .16), (t * .34, -w * .58)]
        rows.append([(x, y, z) for x, y in q] + [(-x, -y, z) for x, y in q])
    P = np.array(rows)
    e = np.tile([0, .010, .02, .02, .02, .010], 2)[None] * np.ones((len(zs), 1))
    parts = [sheet(P, "spearhead", True, flip=_grid_flip(P), edge=e).tint(wear=.7)]
    # 鐘: 口が手元の側。穂を受ける筒を兼ねる
    parts.append(revolve([(1.128, .0150), (1.112, .0470), (1.118, .0540), (1.131, .0520), (1.156, .0415), (1.195, .0330), (1.232, .0295), (1.256, .0235), (1.268, .0160), (1.300, .0150), (1.326, .0128), (1.332, .0060)],
                         [0, 0, 0], "brass_plain", UP, sides=16, sx=.86).tint(wet=.5, wear=.55).density(1.5))
    parts.append(revolve([(1.166, .0375), (1.168, .0422), (1.178, .0408), (1.180, .0345)], [0, 0, 0], "brass_plain", UP, sides=16, sx=.86))
    # 柄: わずかに曲がった 1 本の木。握りだけ革を巻く
    g = np.concatenate([np.linspace(-.325, -.105, 5), np.linspace(.105, 1.150, 14)])
    calm = lambda z: smoothstep(.10, .5, z) * smoothstep(1.15, .8, z)
    bow = lambda z: np.stack([.0030 * np.sin(z * 4.1) * calm(z), .0040 * np.sin(z * 3.1) * calm(z), z], 1)
    for a, b in ((0, 5), (5, 19)):
        z = g[a:b]
        shaft = tube(bow(z), np.interp(z, [-.325, -.1, .1, 1.15], [.0150, .0148, .0152, .0136]), "bleached", 10, 1.0, up=Y, caps=False)
        shaft.wet = smoothstep(.75, 1.12, shaft.V[:, 2]) * .8 + smoothstep(-.2, -.32, shaft.V[:, 2]) * .6
        parts.append(shaft.tint(wear=.5).density(1.3))
    h = lin(-.112, .112, 11)
    parts.append(tube(np.stack([0 * h, 0 * h, h], 1), np.interp(h, [-.112, 0, .112], [.0160, .0168, .0160]), "grip", 10, 1.0, up=Y, caps=False).density(1.3))
    for z, r in ((-.112, .0185), (.112, .0185), (.62, .0165), (.645, .0165), (1.078, .0172), (1.100, .0178)):       # 柄を締める綱と金具
        parts.append(revolve([(z - .010, r * .72), (z - .009, r), (z + .009, r), (z + .010, r * .72)], [0, 0, 0], "iron" if abs(z) < .2 else "cord", UP, sides=10))
    # 石突き: 小さな鐘形のおもり
    parts.append(revolve([(-.300, .0150), (-.304, .0185), (-.322, .0205), (-.346, .0230), (-.358, .0275), (-.364, .0270), (-.366, .0150), (-.372, .0110), (-.380, .0)], [0, 0, 0], "iron", UP, sides=14).tint(wear=.7))
    rs = np.random.RandomState(14)                      # 墓所の塩: 鐘の肩と、穂の付け根に育った粒
    for i in range(16):
        a, up = rs.uniform(0, 2 * np.pi), i % 4 == 0
        z, r = (rs.uniform(1.300, 1.322), .0135) if up else (rs.uniform(1.124, 1.154), 0)
        r = r if up else float(np.interp(z, [1.118, 1.131, 1.156], [.0535, .0518, .0413]))
        k = rs.uniform(.0040, .0085)
        n = np.array([np.cos(a), np.sin(a), .5])
        parts.append(dome([np.cos(a) * r * .86, np.sin(a) * r, z], n, k, k * rs.uniform(.7, 1.3), "salt", 5, 2))
    return join(parts, "long_spear")


ROYAL = dict(length=1.10, slit=(.165, .610))           # 握りから刃先まで (combat.md 8 章)、刃の中の透かしの下端と上端


def royal_sword():
    """王の剣。欠けも錆も無い塩の白の刃。中央に、裾の開いた細長い鐘の形の透かしが通り、音叉のようによく鳴る。鍔は手元へ垂れる鐘の口の縁、柄頭は輪。"""
    z0, z1 = ROYAL["slit"]
    hz = z0 + (z1 - z0) * np.array([0, .03, .08, .16, .30, .50, .72, .90, .97, 1])
    hw = np.array([.0205, .0190, .0150, .0125, .0112, .0104, .0096, .0084, .0060, .0024])
    zs = np.concatenate([[.088, .105, .135], hz, [.66, .74, .82, .90, .96, 1.01, 1.05, 1.08, 1.095, 1.10]])
    W = pchip([.088, .135, .30, .60, .82, .93, 1.01, 1.06, 1.09, 1.10], [.0365, .0395, .0415, .0425, .0400, .0350, .0245, .0140, .0050, .0004], zs)
    t = pchip([.088, .40, .85, 1.05, 1.10], [.0062, .0056, .0046, .0032, .0008], zs)
    k = np.array([int(np.argmin(np.abs(hz - z))) if z0 - 1e-6 <= z <= z1 + 1e-6 else -1 for z in zs])
    h = np.where(k >= 0, hw[np.maximum(k, 0)], np.minimum(.010, W * .30))
    bev = np.maximum(W * .62, h + (W - h) * .30)
    ys = np.stack([W, bev, h, 0 * W, -h, -bev, -W], 1)
    X = t[:, None] * np.array([0, .80, 1, 1, 1, .80, 0])
    rows = np.flatnonzero(k >= 0)
    cells = np.ones((len(zs) - 1, 6), bool)
    cells[rows[0]:rows[-1], 2:4] = False
    e = np.array([0, .009, .02, .02, .02, .009, 0])[None] * np.ones((len(zs), 1))
    parts, side = [], {}
    for s in (1, -1):
        P = side[s] = np.stack([X * s, ys, np.repeat(zs[:, None], 7, 1)], -1)
        parts.append(sheet(P, "salt_white", ref=[0, 0, .6], cells=cells, edge=e).density(1.2))
    a, b = rows[0], rows[-1]
    loop = [(i, 2) for i in range(a, b + 1)] + [(b, 3)] + [(i, 4) for i in range(b, a - 1, -1)] + [(a, 3)]
    Q = np.stack([[side[s][i, j] for i, j in loop] for s in (1, -1)])
    n, mid = grid_normals(Q, True), Q.reshape(-1, 3).mean(0)
    parts.append(sheet(Q, "salt_white", True, flip=bool(np.sum(n * (Q - mid)) > 0)))
    # 柄
    g = lin(-.118, .058, 11)
    parts.append(tube(np.stack([0 * g, 0 * g, g], 1), np.interp(g, [-.118, -.03, .058], [.0130, .0158, .0142]), "grip", 12, .92, up=Y, caps=False))
    for z in (-.120, -.056, .056):
        parts.append(revolve([(z - .005, .012), (z - .005, .0182), (z + .005, .0182), (z + .005, .012)], [0, 0, 0], "royal_brass", UP, sides=14))
    # 鍔: 中央の鐘の肩から、口の縁が手元へ向かって垂れて広がる
    parts.append(revolve([(.056, .012), (.054, .0250), (.060, .0275), (.070, .0235), (.088, .0195), (.100, .0165), (.106, .0100), (.108, .0)], [0, 0, 0], "royal_brass", UP, sides=16, sx=.80))
    a = lin(-1, 1, 21)
    q = np.abs(a)
    path = np.stack([0 * a, a * .132, .082 + .010 * np.sin(np.minimum(q / .5, 1) * np.pi) - .064 * q ** 2.4], 1)
    parts.append(tube(path, np.interp(q, [0, .4, .8, 1], [.0120, .0095, .0100, .0135]), "royal_brass", 10, .72, up=UP))
    for s in (1, -1):
        parts.append(dome([0, s * .133, .016], [0, s * .55, -1], .0142, .010, "royal_brass", 10, 3))
    # 柄頭: 指の通る輪と、中の小さな玉
    c = np.linspace(0, 2 * np.pi, 21)
    ring = np.stack([0 * c, np.sin(c) * .0300, -.158 - np.cos(c) * .0300], 1)
    parts.append(tube(ring, .0066, "royal_brass", 8, 1.0, up=np.stack([0 * c, np.sin(c), -np.cos(c)], 1), caps=False))
    parts.append(revolve([(-.176, 0), (-.174, .0070), (-.166, .0088), (-.156, .0068), (-.146, .0034), (-.128, .0030)], [0, 0, 0], "royal_brass", UP, sides=10))
    return join(parts, "royal_sword")


def keeper_shield(xs=1.0):
    """鐘の輪郭をした木の盾。xs は、握った手から見て指先のある側 (骨 WeaponL の +X なら 1)。"""
    cx = -.055 * xs
    zz = np.array([-.355, -.342, -.31, -.26, -.18, -.08, .02, .12, .20, .262, .306, .334, .346])
    ww = pchip([-.355, -.31, -.24, -.10, .10, .20, .27, .315, .340, .346], [.262, .268, .236, .206, .190, .172, .136, .090, .040, .022], zz)
    U = np.array([-1, -.96, -.80, -.55, -.28, 0, .28, .55, .80, .96, 1.])

    def surf(u, z, w, off=0.0):
        zc = z - .028 * (1 - u**2) * smoothstep(-.20, -.355, z)      # 下端は口のように弧を描く
        y = -(.082 + .058 * (1 - (u * w / .27) ** 2) + .018 * (1 - (z / .35) ** 2) + off)
        return np.stack([cx + u * w, y, zc], -1)
    UU, ZZ = np.meshgrid(U, zz, indexing="xy")
    WW = np.repeat(ww[:, None], len(U), 1)
    P = surf(UU, ZZ, WW)
    parts = [thick(P, .011, "shield_face", inner="full", inner_mat="wood", rim=0, ref=[cx, .3, 0]).tint(wear=.6)]
    # 縁金
    loop = [(i, 0) for i in range(len(zz))] + [(len(zz) - 1, j) for j in range(1, len(U))] + [(i, len(U) - 1) for i in range(len(zz) - 2, -1, -1)] + [(0, j) for j in range(len(U) - 2, 0, -1)]
    edge = np.array([P[i, j] for i, j in loop]) + [0, .0055, 0]
    edge = np.vstack([edge, edge[:1]])
    c = edge.mean(0)
    parts.append(tube(edge, .0098, "brass_plain", 7, 1.05, up=np.array([ortho_out(p, c) for p in edge]), caps=False))
    # 帯: 鐘の帯と同じ位置に 3 本
    for z0, h in ((.205, .022), (-.170, .020), (-.300, .030)):
        z = np.array([z0 - h / 2, z0 - h * .36, z0 + h * .36, z0 + h / 2])
        w = np.interp(z, zz, ww)
        u, Z = np.meshgrid(lin(-.985, .985, 11), z, indexing="xy")
        Q = surf(u, Z, np.repeat(w[:, None], 11, 1), .0045)
        parts.append(thick(Q, .006, "brass_plain", rim=.001, ref=[cx, .3, 0]))
        for uu in (-.86, -.43, 0, .43, .86):
            if z0 > 0 and uu == 0:
                pass
            p = surf(np.array(uu), np.array(z0), np.interp(z0, zz, ww), .0045)
            parts.append(dome(p, [uu * .4, -1, 0], .0072, .007, "brass_plain", 7, 2))
    # 裏: 握り棒と腕の帯
    b = np.array([[0, -.118, .078], [0, -.050, .076], [0, -.012, .066], [0, 0, .048], [0, 0, 0], [0, 0, -.048], [0, -.012, -.066], [0, -.050, -.076], [0, -.118, -.078]])
    parts.append(tube(b, [.0085, .0085, .0105, .0135, .0150, .0135, .0105, .0085, .0085], "grip", 9, up=LEFT))
    a = lin(-.15, 1.15, 11) * np.pi
    ax = -.175 * xs
    ring = np.stack([0 * a + ax, -.036 + .072 * np.sin(a), .064 * np.cos(a)], 1)
    ring[[0, -1], 1] = -.130
    parts.append(tube(ring, .0045, "leather", 6, 5.0, up=np.array([norm([0, np.sin(x), np.cos(x)]) for x in a])))
    return join(parts, "keeper_shield")


def ortho_out(p, c):
    return norm((p - c) * [1, 0, 1])


def clear_vial(side=-1.0):
    """澄み水の小瓶 (腰に下げている物と同じ形)。原点は剣と同じ握りの中心で、WeaponR の骨へそのまま付ける。
    剣を握った手の、指の腹の側に沿わせて持つ。口は刃先の側。"""
    prof = [(-.062, 0), (-.060, .020), (-.050, .029), (-.015, .031), (.012, .024), (.026, .012), (.044, .011), (.047, .015), (.054, .015), (.056, 0)]
    axis = norm([.10 * side, .12, 1])
    c = np.array([.062 * side, -.030, .012])
    return join([revolve(prof, c, "brass_plain", axis, sides=14),
                 tube([c + axis * .030 + [np.cos(a) * .014, np.sin(a) * .014, 0] for a in np.linspace(0, 2 * np.pi, 11)], .0028, "cord", 5, caps=False, up=UP)], "clear_vial")
