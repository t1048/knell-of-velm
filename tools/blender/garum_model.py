"""渡し守ガルムの形。街から岸へ死者を運んだ渡し守。舟を失い、折れた舳先を背負って立っている。

体 (Body)・頭の笠と布 (Cowl)・大櫂 (Oar) の 3 つのメッシュ。画像は 1 組。大櫂は骨 WeaponR に付いていて、水かきだけ別の面 (素材 oar_glow)。
体を起こした高さは笠の頂で約 2.65 m、背を丸めた構えで約 2.5 m。舳先の先はその上へ出る。大櫂は 4.5 m。
"""
from functools import partial
import numpy as np
from kov.mathx import norm, ortho, pchip, smoothstep, bump, noise2, fbm, UP, FRONT, LEFT
from kov.mesh import Loft, sheet, thick, tube, revolve, dome, mirror, grid_at, lin, lames, by_joints
from kov import body as B
from kov.materials import cloth, leather, metal, wood
from kov.rig import Build, Rig
from risen_folk_model import barnacle, crystal, wrap

thick = partial(thick, strip=.3)
K = 1.62                        # 主人公の体との大きさの比 (靴の寸法に使う)
BUILD = Build(thigh=.57, shin=.55, ankle=.13, foot=.175, toe=.105, hip_w=.150, pelvis=.165, spine=.20, chest=.22, upper=.30, neck=.085, head=.30,
              shoulder_w=.37, arm=.48, forearm=.45, hand=.154)
OAR_TIP, OAR_BUTT = 3.20, -1.30       # 右手の握りから、水かきの先と石突きまで (m)

# ---------------------------------------------------------------- 素材
EXTRA = {
    "coat": (cloth, dict(dark=(.012, .030, .036), light=(.046, .088, .096), wet_dark=.5, salt=.75, rough=1.0, weave=.012)),
    "coat_in": (cloth, dict(dark=(.010, .020, .024), light=(.030, .050, .056), wet_dark=.5, rough=1.0)),
    "trousers_g": (cloth, dict(dark=(.016, .026, .030), light=(.056, .078, .082), wet_dark=.5, salt=.6, rough=1.0)),
    "veil": (cloth, dict(dark=(.105, .130, .126), light=(.330, .372, .352), wet_dark=.30, salt=.4, rough=1.0)),
    "wraps": (cloth, dict(dark=(.075, .090, .086), light=(.225, .250, .232), wet_dark=.42, salt=.5, rough=1.0)),
    "hide": (leather, dict(dark=(.022, .028, .028), light=(.072, .088, .084), rough=.46, stitch=False)),
    "apron": (leather, dict(dark=(.024, .029, .028), light=(.080, .093, .086), rough=.50)),
    "boot_g": (leather, dict(dark=(.014, .018, .019), light=(.044, .056, .058), rough=.74, stitch=False)),
    "rope": (leather, dict(dark=(.066, .078, .072), light=(.215, .240, .216), stitch=False, wrap=.020, rough=.66)),
    "cord_g": (leather, dict(dark=(.070, .080, .072), light=(.225, .250, .222), stitch=False, wrap=.012, rough=.62)),
    "straw": (wood, dict(dark=(.034, .050, .048), light=(.142, .176, .160), rough=.88, crack=0, fine=1.6, moss=(.016, .040, .032))),
    "straw_old": (wood, dict(dark=(.016, .030, .032), light=(.064, .094, .090), rough=.84, crack=0, fine=1.6, moss=(.010, .030, .026))),
    "weed": (wood, dict(dark=(.006, .020, .016), light=(.026, .064, .050), rough=.55, crack=0, fine=.7)),
    "hat": (wood, dict(dark=(.062, .072, .066), light=(.235, .268, .250), rough=.88, crack=.3, fine=1.3, edge_salt=.30)),
    "hull": (wood, dict(dark=(.020, .033, .037), light=(.090, .118, .120), moss=(.012, .044, .038), salt=.75)),
    "hull_in": (wood, dict(dark=(.012, .020, .023), light=(.046, .062, .064), moss=(.012, .030, .026))),
    "timber": (wood, dict(dark=(.030, .042, .045), light=(.140, .168, .164), fine=.8, edge_salt=.35)),
    "oar_wood": (wood, dict(dark=(.040, .050, .050), light=(.180, .202, .192), fine=.8)),
    "oar_blade": (wood, dict(dark=(.040, .049, .048), light=(.165, .182, .172), moss=(.018, .044, .036), edge_salt=.72)),
    "iron_g": (metal, dict(base=(.074, .084, .090), bright=(.30, .32, .32), dark=(.024, .028, .032), verdigris=(.075, .115, .105), rough=.50, metalness=.80, groove=False, verd=.8)),
    "coin": (metal, dict(base=(.085, .120, .110), bright=(.27, .32, .29), dark=(.030, .044, .042), verdigris=(.090, .185, .160), rough=.48, metalness=.75, groove=False)),
}
MATERIALS = [*EXTRA, "drowned", "salt"]
GLOW = {"oar_glow": ["oar_blade"]}

# ---------------------------------------------------------------- 胴 (t = 高さ m)
TORSO = Loft([(z, z, rx, f, b, dy, e) for z, rx, f, b, dy, e in [
    (1.10, .240, .205, .205, 0, 2.2), (1.25, .252, .222, .212, 0, 2.2), (1.37, .264, .276, .202, 0, 2.2), (1.50, .272, .296, .204, 0, 2.2), (1.64, .284, .272, .220, 0, 2.2),
    (1.80, .300, .226, .242, 0, 2.3), (1.94, .318, .204, .254, 0, 2.3), (2.04, .285, .172, .232, .004, 2.2), (2.11, .200, .135, .180, .006, 2.0), (2.17, .125, .108, .122, .006, 2.0), (2.24, .098, .098, .098, 0, 2.0)]])


def soak(z0=2.1, z1=.40, lo=.12, hi=1.0):
    """上から下へ濡れが増える。浅瀬に立つので、膝から下はいつも濡れている。"""
    return lambda V: np.clip(lo + (hi - lo) * (z0 - V[:, 2]) / (z0 - z1), 0, 1)


def trunk(V):
    z = V[:, 2]
    W, rest = {}, np.ones(len(V))
    for n, j in (("Hips", 1.4335), ("Spine", 1.6335), ("Chest", 1.8535), ("UpperChest", None)):
        k = 0 if j is None else smoothstep(j - .08, j + .08, z)
        W[n], rest = rest * (1 - k), rest * k
    return W


def strip(path, width, out, mat, crown=.006, name="strip"):
    """幅のある帯 1 枚 (藁、海藻、布の切れ端)。真ん中が少し盛り上がる。両面とも見える。"""
    path, out = np.asarray(path, float), np.asarray(out, float)
    w = np.broadcast_to(np.asarray(width, float), (len(path),))
    t = norm(np.gradient(path, axis=0))
    o = ortho(np.broadcast_to(out, path.shape), t)
    s = np.cross(t, o)
    P = np.stack([path - s * w[:, None] / 2, path + o * crown, path + s * w[:, None] / 2], 1)
    g = np.cross(P[1, 1] - P[0, 1], P[0, 2] - P[0, 0])
    p = sheet(P, mat, flip=False, name=name)
    if np.dot(np.cross(p.V[p.F[0][1]] - p.V[p.F[0][0]], p.V[p.F[0][2]] - p.V[p.F[0][0]]), o[0]) < 0:
        p.F, p.UV = [f[::-1] for f in p.F], [u[::-1] for u in p.UV]
    return p


def torso():
    ths = np.array(sorted(set(np.round(np.concatenate([lin(-180, 168, 26), [9, 13]]), 2))))
    ts = np.array([1.24, 1.32, 1.40, 1.46, 1.53, 1.60, 1.67, 1.74, 1.81, 1.88, 1.95, 2.02, 2.08, 2.13, 2.18, 2.23])
    a, z = np.meshgrid(ths, ts)
    lap = .016 * ((a > -70) & (a < 11)) * smoothstep(-70, -30, a)                       # 前の合わせ
    f = .021 * np.sin(z * 30 + 1.8 * np.sin(np.radians(a) + .4) + 2.0 * noise2(a / 60, z * 3, 5)) * (.35 + bump(z, 1.62, .14)) + .010 * fbm(a / 50 + 9, z * 4, 3)
    P = grid_at(TORSO, ths, ts, f + lap - .05 * smoothstep(1.33, 1.24, z))
    out = [sheet(P, "coat", True, flip=B._grid_flip(P), name="coat").weight(trunk).tint(wet=soak())]
    # 立てた襟
    H, V = np.meshgrid(lin(24, 336, 17), lin(0, 1, 4), indexing="xy")
    C = Loft([(0, 2.09, .175, .150, .165), (1, 2.27, .185, .165, .185)])
    out.append(thick(C.at(H, V + .10 * noise2(H / 30, 0, 3) * V, .012 * V), .012, "coat", inner="full", inner_mat="coat_in", ref=[0, 0, 2.2], name="collar").weight({"UpperChest": .6, "Neck": .4}).tint(wet=.2))
    # 腹を締める太い縄 3 巻きと、鉄の輪
    for z0, tilt, r in ((1.425, .020, .019), (1.385, -.012, .021), (1.345, .010, .019)):
        t = np.linspace(0, 360, 25)
        q = TORSO.at(t, z0 + tilt * np.sin(np.radians(t + 40)), .030)
        q[-1] = q[0]
        out.append(tube(q, r, "rope", 6, caps=False, up=UP, name="belt").weight({"Hips": .7, "Spine": .3}))
    c = TORSO.at(18, 1.385, .058)
    t = np.linspace(0, 2 * np.pi, 13)
    d = norm(c * [1, 1, 0])
    e = np.cross(UP, d)
    out.append(tube(c + np.sin(t)[:, None] * e * .058 + np.cos(t)[:, None] * UP * .058, .011, "iron_g", 6, caps=False, up=d, name="belt").weight({"Hips": .7, "Spine": .3}))
    return out


COLS = ["SkirtFL_", "SkirtL_", "SkirtBL_", "SkirtBR_", "SkirtR_", "SkirtFR_"]
COL_TH = [30, 90, 150, 210, 270, 330]


def skirts(rig):
    """外套の裾 (前が開く) と、革の前掛け。どちらも揺れる。"""
    top, low = 1.40, .50
    for n, th in zip(COLS, COL_TH):
        d = np.array([np.sin(np.radians(th)), -np.cos(np.radians(th)), 0])
        p0 = TORSO.at(th, top, .035)
        rig.add_chain(n, "Hips", [p0 + d * .21 * f**.8 + UP * ((low - top) * f) for f in (0, .5, 1)], z=d, stiff=6.0, damp=4.6, grav=12.5, r=.04, inertia=.18, limit=80 if n[5] == "F" else 66, fold=88 if n[5] == "F" else 44, lap=1, drape=n[5] == "F")      # 前は、膝をついたとき膝の先で折れて垂れる
    coat = B.panel(rig, "coat", 15, 345, TORSO, 1.42, .52, COLS, COL_TH, [0, .5, 1], .210, 11, 57, 14, amp=.036, off=.030, seed=5, th=.010, inner_mat="coat_in", wet=False, ragged=.36, inner="strip", name="coat_skirt", strip=.3)
    ap = B.panel(rig, "apron", -40, 40, TORSO, 1.41, .80, ["SkirtFR_", "SkirtFL_"], [-30, 30], [0, .5, 1], .055, 2, 11, 9, amp=.010, off=.020, seed=9, th=.010, wet=False, ragged=.07, inner="strip", name="apron", strip=.3)
    return [coat.tint(wet=soak(1.45, .55, .15)), ap.tint(wet=soak(1.4, .6, .2))]


# ---------------------------------------------------------------- 頭: 水袋のような革の覆い、濡れた布、笠
HAT_C, HAT_A = np.array([0, -.040, 2.625]), norm([.05, -.10, 1])


def hat_grid(r_at, drop, ths, rows, off=0.0, rim=.375):
    F = ortho(FRONT, HAT_A)
    S = np.cross(HAT_A, F) * (1 if np.dot(np.cross(HAT_A, F), LEFT) > 0 else -1)
    a, i = np.meshgrid(np.radians(ths), np.arange(rows))
    r, h = np.asarray(r_at)[:, None] * np.ones_like(a), -np.asarray(drop)[:, None] * np.ones_like(a)
    k = np.asarray(r_at)[:, None] / rim
    r = r * (1 - k**4 * (.20 * bump(wrap(ths), -52, 13) + .10 * bump(wrap(ths), 128, 16) + .05 * np.abs(noise2(np.asarray(ths) / 17, .3, 4)))[None])       # 欠けた縁
    h = h - k**2 * (.030 * noise2(np.cos(a) * 1.6, np.sin(a) * 1.6, 8) + .028 * np.cos(a)) + .006 * np.cos(a * 14) * k + off
    return HAT_C + HAT_A * h[..., None] + F * (np.cos(a) * r)[..., None] + S * (np.sin(a) * r)[..., None]


def head(rig):
    ths = np.arange(18) * 20.0
    ts = np.array([2.165, 2.195, 2.22, 2.25, 2.29, 2.34, 2.39, 2.44, 2.49, 2.53, 2.555, 2.565])
    L = Loft([(z, z, rx, f, b, dy, 2.1) for z, rx, f, b, dy in [
        (2.165, .150, .140, .150, 0), (2.22, .092, .094, .096, 0), (2.27, .124, .148, .122, .004), (2.33, .140, .168, .136, .006), (2.41, .140, .156, .142, .004), (2.48, .120, .128, .128, 0), (2.535, .070, .078, .080, 0), (2.565, 0, 0, 0, 0)]])
    a, z = np.meshgrid(ths, ts)
    d = .012 * np.cos(np.radians(a) * 9) * bump(z, 2.22, .06) + .012 * noise2(np.cos(np.radians(a)) * 2, np.sin(np.radians(a)) * 2 + z * 6, 3) * smoothstep(2.56, 2.5, z)
    P = L.at(a, z, d)
    bag = sheet(P, "hide", True, flip=B._grid_flip(P), name="hood").weight(lambda V: {"Head": smoothstep(2.19, 2.25, V[:, 2]), "Neck": 1 - smoothstep(2.19, 2.25, V[:, 2])}).tint(wet=.7)
    t = np.linspace(0, 2 * np.pi, 15)
    out = [bag, tube(np.stack([np.sin(t) * .108, -np.cos(t) * .110, 2.222 + .006 * np.cos(t)], 1), .013, "rope", 5, caps=False, up=UP, name="hood").weight("Head")]
    # 笠
    rr = [.0, .045, .11, .185, .26, .32, .362, .375]
    dd = [.0, .018, .062, .104, .146, .184, .216, .234]
    P = hat_grid(rr, dd, np.arange(30) * 12.0, 8)
    out.append(thick(P, .014, "hat", True, inner="full", inner_mat="hat", flip=B._grid_flip(P), name="hat").weight("Head").tint(wet=lambda V: .15 + .25 * smoothstep(.2, .4, np.hypot(V[:, 0], V[:, 1]))))
    for r0, d0, off in ((.140, .079, .007), (.275, .155, .007)):          # 笠を締める縄の輪
        q = hat_grid([r0], [d0], np.linspace(0, 360, 25), 1, off)[0]
        q[-1] = q[0]
        out.append(tube(q, .009, "cord_g", 5, caps=False, up=HAT_A, name="hat").weight("Head"))
    out.append(revolve([(-.02, .045), (.012, .040), (.030, .022), (.048, .026), (.062, .012), (.064, 0)], HAT_C, "cord_g", HAT_A, sides=8, name="hat").weight("Head"))
    # 笠の内側から垂れる濡れた布 (顔を隠し、息で膨らむ)
    rig.add_chain("Veil_", "Head", [(0, -.185, 2.44), (0, -.205, 2.23), (0, -.225, 1.92)], stiff=8.0, damp=6.5, grav=8.0, r=.03, inertia=.2, limit=80, fold=50, follow=.6)
    H, V = np.meshgrid(lin(-128, 118, 27), lin(0, 1, 11), indexing="xy")
    hem = .56 + .10 * noise2(H / 34, .4, 6) + .13 * noise2(H / 11, .4, 7) - .20 * smoothstep(35, 120, np.abs(H - 8))
    R = np.interp(V, [0, .22, .5, 1], [.200, .200, .205, .225]) + (.012 + .030 * V) * B.pleat(H / 34 + .5 * noise2(H / 50, V * 2, 2), .8) + .010 * noise2(H / 14, V * 3, 5)
    P = np.stack([np.sin(np.radians(H)) * R * .95, -np.cos(np.radians(H)) * R * 1.02 - .010, 2.485 - V * hem], -1)
    P[..., 1] += .016 * bump(H, 0, 26) * bump(P[..., 2], 2.335, .045)       # 息を吸った口もと
    v2 = (2.44 - P[..., 2]) / .52
    out.append(thick(P, .006, "veil", ref=[0, 0, 2.3], name="veil").weight(B.by_grid(P, B.cloth_weights([0.0], H, np.clip(v2, 0, 1), ["Veil_"], rig, [0, .40, 1], "Head", .20))).tint(wet=lambda q: np.clip((2.46 - q[:, 2]) / .42, 0, 1)))
    return out


# ---------------------------------------------------------------- 蓑
MINO = Loft([(i, z, x, f, b, dy, 2.05) for i, (z, x, f, b, dy) in enumerate([
    (2.310, .160, .160, .180, 0), (2.300, .270, .205, .235, 0), (2.255, .440, .250, .270, 0), (2.110, .630, .310, .295, 0), (1.900, .760, .350, .300, 0), (1.680, .830, .372, .300, 0)])])


def drape(V):
    """肩にかかる物の重み。外側ほど上腕に付いていく。"""
    x, z = np.abs(V[:, 0]), V[:, 2]
    s = .82 * smoothstep(.22, .50, x)
    n = .35 * smoothstep(2.26, 2.31, z) * (1 - s)
    c = smoothstep(1.92, 1.70, z) * .5 * (1 - s - n)
    return {"Neck": n, "Chest": c, "UpperChest": 1 - s - n - c, "LeftUpperArm": np.where(V[:, 0] > 0, s, 0), "RightUpperArm": np.where(V[:, 0] <= 0, s, 0)}


def mino():
    """藁と海藻を編んだ蓑。肩を大きく見せ、暗い体の上に灰白のかたまりを作る。"""
    Q, T = np.meshgrid(lin(0, 1, 29), np.array([0, .6, 1.2, 1.9, 2.6, 3.2]))
    gap = np.interp(T, [0, .8, 2, 3.2], [8, 14, 26, 36])
    H = gap + (360 - 2 * gap) * Q
    P = MINO.at(H, T, .012 * B.pleat(H / 26 + .3 * noise2(H / 40, T, 2), .8) * T / 4)
    P[-1, :, 2] -= .04 * noise2(H[-1] / 15, .2, 9)
    out = [thick(P, .014, "straw_old", ref=[0, 0, 2.0], name="mino").tint(wet=.75)]
    rs = np.random.RandomState(4)
    for t0, t1, n, off, w in ((2.0, 4.25, 56, .010, .092), (1.15, 3.35, 50, .032, .086), (.30, 2.25, 36, .050, .072)):
        for i in range(n):
            th = wrap((i + rs.uniform(-.3, .3)) * 360 / n)
            if 150 < abs(th) and t0 > 1.9 or abs(th) < np.interp(t1, [2.25, 4.25], [14, 34]):       # 舳先の下に隠れる所と、開いた前は省く
                continue
            end = t1 + rs.uniform(-.55, .40) + .45 * (th < 0)            # 左は短い (差し出す腕を見せる)
            s = lin(t0, end, 5)
            dth = th + rs.uniform(-9, 9) * (s - t0) / (t1 - t0)
            q = MINO.at(dth, np.minimum(s, 5), off + .030 * ((s - t0) / (t1 - t0))**2)
            q[:, 2] -= np.maximum(s - 5, 0) * .20
            o = norm((q[2] - [0, 0, q[2][2] - .35]) * [1, 1, .8])
            mat = rs.choice(["weed", "straw_old", "straw"], p=[.14, .34, .52])
            out.append(strip(q, w * rs.uniform(.65, 1.15) * np.array([.75, 1, 1.05, .8, .22]), o, mat, .010, "mino").tint(wet=np.clip((s - t0) / (t1 - t0) * .9, 0, 1).repeat(3)))
    return [p.weight(drape) for p in out]


# ---------------------------------------------------------------- 背負った舳先
HULL_O, HULL_A = np.array([-.235, .225, 1.14]), norm([.44, .10, 1])
HULL_X = ortho(LEFT, HULL_A)
HULL_N = ortho([0, 1, 0], HULL_A)
HULL_L = 1.95


def hull_at(sgn, a, v, off=0.0):
    """舳先の面の点。sgn: 左右 (+1 左)、a: 0 = 竜骨 .. 1 = 船べり、v: 0 = 折れ口 .. 1 = 舳先の先。"""
    sgn, a, v, off = np.broadcast_arrays(*(np.asarray(q, float) for q in (sgn, a, v, off)))
    b = pchip([0, .3, .55, .75, .90, 1], [.455, .500, .455, .300, .135, .020], v)
    gy = pchip([0, .35, .65, .85, 1], [.00, .03, .055, -.03, -.17], v)
    ky = pchip([0, .35, .60, .80, .92, 1], [.40, .415, .375, .245, .070, -.15], v)
    ph = a * np.pi / 2
    x = sgn * (b * np.sin(ph) ** .85 + off * np.sin(ph))
    y = gy + (ky - gy) * np.cos(ph) ** .85 + off * np.cos(ph)
    return HULL_O + HULL_X * x[..., None] + HULL_N * y[..., None] + HULL_A * (v * HULL_L)[..., None]


def prow(rig):
    """折れた舟の舳先。船底を後ろへ向けて背負い、先が左肩の上から頭の上へ反り出す。"""
    base, tip = hull_at(0, 1, .42), hull_at(0, 1, 1.0)
    rig.add_rider("Prow", "UpperChest", base, tip, z=HULL_N, lag=.11, most=5.0)
    t, o = lames(6, .028, 2)
    a = np.concatenate([1 - t, (1 - t)[-2::-1]])
    off = np.concatenate([o, o[-2::-1]])
    sg = np.concatenate([np.ones(len(t)), -np.ones(len(t) - 1)])
    vs = np.array([0, .07, .16, .28, .41, .54, .66, .77, .86, .93, .975, 1])
    A, V = np.meshgrid(a, vs)
    P = hull_at(sg[None], A, V, off[None] * np.interp(V, [0, .8, 1], [1, .8, .2]))
    rs = np.random.RandomState(8)
    plank = np.minimum((1 - a) * 6 * .9999, 5).astype(int) + 6 * (sg < 0)
    jag = rs.uniform(-.10, .16, 12)[plank] + rs.uniform(-.022, .022, len(a))
    jag[plank == 1] += .10
    jag[plank == 9] += .16
    P[0] += HULL_A * jag[:, None]
    P[1] += HULL_A * jag[:, None] * .45
    c = hull_at(0, 1, .5) + HULL_N * .1
    wet = lambda q: np.clip(.95 - (q - HULL_O) @ HULL_A / 2.1 + .25 * ((q - HULL_O) @ HULL_N - .25), 0, 1)
    out = [thick(P, .024, "hull", inner="full", inner_mat="hull_in", ref=c, name="hull").tint(wet=wet)]
    n_out = (len(vs) - 1) * (len(a) - 1)
    out[0].dens = [1.0 if i < n_out else .6 for i in range(len(out[0].F))]
    # 竜骨から舳先の柱へ続く太い材。先は内へ巻いて終わる
    loc = lambda x, y, z: HULL_O + HULL_X * x + HULL_N * y + HULL_A * z
    keel = [loc(.015, .425, -.36), loc(.004, .425, -.20)] + [hull_at(1, 0, v, .018) for v in (0, .2, .4, .56, .70, .81, .90, .965)] + [loc(0, y, HULL_L + z) for y, z in ((-.195, .11), (-.270, .27), (-.315, .43), (-.305, .56), (-.235, .635), (-.155, .605), (-.150, .535))]
    keel = np.array(keel)
    r = np.array([.012, .034, .040, .040, .040, .040, .042, .044, .046, .048, .050, .050, .048, .045, .041, .036, .026])
    tan = norm(np.gradient(keel, axis=0))
    out.append(tube(keel, r, "timber", 6, .82, up=np.cross(tan, HULL_X), name="stem").tint(wet=wet))
    for v0, tilt in ((.24, .03), (.57, -.03)):           # 舟を縛る縄が船底を一周する
        k = lin(-1, 1, 15)
        out.append(tube(hull_at(np.sign(k + 1e-6), np.abs(k), v0 + tilt * k, .040), .019, "rope", 6, caps=False, up=HULL_A, name="lash").tint(wet=.5))
    for d in (1, -1):                                   # 掛かったまま乾いた網
        for i in range(9):
            q = lin(0, 1, 9)
            x, y = -.92 + 1.25 * ((q * .55 + i / 8.0) if d > 0 else (i / 8.0 + .55 - q * .55)) - .25, .02 + .46 * q + .03 * np.sin(q * 5 + i)
            on = (x < .42 - .5 * np.maximum(y - .28, 0)) & (x > -.96)
            if on.sum() > 2:
                out.append(tube(hull_at(np.sign(x[on] + 1e-6), np.abs(x[on]), y[on], .036), .0055, "cord_g", 3, caps=False, up=HULL_N, name="net").tint(wet=.8))
    for s in (1, -1):                                   # 船べり
        q = hull_at(s, 1, np.array([.02 + .10 * (s < 0), .2, .36, .5, .63, .75, .85, .93, .98]), .006)
        out.append(tube(q, .024, "timber", 6, 1.15, up=HULL_N, name="rail").tint(wet=wet))
    for v0, a0, a1 in ((.13, -1.0, .92), (.33, -.96, .96), (.55, -.95, .95)):        # 肋材
        k = lin(a0, a1, 9)
        out.append(tube(hull_at(np.sign(k + 1e-6), np.abs(k), np.full(9, v0), -.036), .023, "timber", 5, 1.2, up=HULL_A, name="rib").tint(wet=.4))
    # 折れ口から突き出す板 3 枚 (1 枚は上の竜骨)。横から見ると背の下に棘のように出る
    for s, a0, ln, w, fl in ((-1, .42, .50, .058, .13), (1, .60, .34, .050, .10), (-1, .80, .22, .045, .05)):
        q0, q1 = hull_at(s, a0, .10, .010), hull_at(s, a0, .0, .012)
        n = norm(hull_at(s, a0, 0, .1) - hull_at(s, a0, 0, 0))
        q = np.array([q0, q1, q1 - HULL_A * ln * .55 + n * fl * .4, q1 - HULL_A * ln * .85 + n * fl * .85, q1 - HULL_A * ln + n * fl])
        out.append(tube(q, [.014, .014, .014, .012, .004], "timber", 5, np.float64(w / .014), up=n, name="plank").tint(wet=.9))
    # 鉄の帯 (舳先の柱) と、もやい綱の輪
    for i, w in ((9, .012), (11, .012)):
        d = tan[i]
        for j in (-1, 1):
            p = keel[i] + d * .035 * j
            t_ = np.linspace(0, 2 * np.pi, 9)
            u = np.cross(d, HULL_X)
            out.append(tube(p + np.cos(t_)[:, None] * u * r[i] * 1.12 + np.sin(t_)[:, None] * HULL_X * r[i] * .95, .009, "iron_g", 4, 2.2, caps=False, up=u, name="band"))
    # 船底の貝と塩
    for i in range(34):
        s, a0, v0 = rs.choice([-1, 1]), rs.beta(1.6, 1.6), rs.beta(1.3, 2.2) * .8 + .05
        p, q = hull_at(s, a0, v0, .008), hull_at(s, a0, v0, .10)
        out.append(barnacle(p, norm(q - p), rs.uniform(.012, .030), rs.uniform(.6, .9)))
    for i in range(12):
        s, v0 = rs.choice([-1, 1]), rs.uniform(.25, .9)
        p = hull_at(s, 1, v0, .02)
        out.append(crystal(p, HULL_N * -.3 + HULL_X * s * .6 + UP * .5 + rs.normal(size=3) * .3, rs.uniform(.04, .09), rs.uniform(.012, .020), rs))
    out = [p.weight("Prow") for p in out]
    # 柱の先から垂れる、切れたもやい綱 (揺れる)
    e = keel[13]
    rig.add_chain("Moor_", "Prow", [e, e - UP * .24, e - UP * .48, e - UP * .70], stiff=5.0, damp=3.2, grav=8.0, r=.02, inertia=.2, limit=100, fold=60, follow=.35)
    t_ = np.linspace(0, 2 * np.pi, 9)
    out.append(tube(e + np.stack([np.cos(t_) * .050, np.sin(t_) * .058, 0 * t_], 1), .014, "rope", 5, caps=False, up=UP, name="moor").weight("Prow"))
    zz = np.array([.03, -.06, -.16, -.27, -.38, -.50, -.60, -.68, -.73])
    q = e + np.stack([.050 + .010 * np.sin(zz * 14), .008 * np.cos(zz * 11), zz], 1)
    out.append(tube(q, np.array([.014, .014, .014, .014, .014, .014, .014, .020, .008]), "rope", 5, up=FRONT, name="moor").weight(by_joints([("Moor_1", e - UP * .24, -UP), ("Moor_2", e - UP * .48, -UP), ("Moor_3", None, None)], .06)))
    return out


def straps():
    """舳先を体に縛る縄。両肩から胸で交わり、腰の後ろへ回る。右の縄は古く、2 本に裂けている。"""
    def rope(pts, r, n=22, split=0.0):
        pts = np.array([np.asarray(p, float) for p in pts])
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
        q = pchip(s, pts, lin(0, s[-1], n))
        up = norm((q - [0, .02, 0]) * [1, 1, 0] + UP * .8 * bump(q[:, 2:], 2.16, .10))

        def w(V):
            W = trunk(V)
            k = np.zeros(len(V))
            for e in (pts[0], pts[-1]):
                k = np.maximum(k, smoothstep(.16, .03, np.linalg.norm(V - e, axis=1)))
            return {**{a: b * (1 - k) for a, b in W.items()}, "Prow": k}
        side = np.cross(norm(np.gradient(q, axis=0)), up)
        rows = [q] if not split else [q + side * split, q - side * split]
        return [tube(x, r, "rope", 6, up=up, name="strap").weight(w) for x in rows]
    m = lambda th, t, off=.052: MINO.at(th, t, off)
    T = lambda th, z, off=.045: TORSO.at(th, z, off)
    a = rope([hull_at(1, 1, .56, .03), m(142, 1.9, .05), m(104, 1.35, .065), m(62, 1.75, .07), m(38, 2.4, .060), T(15, 1.96, .055), T(-3, 1.86, .040), T(-22, 1.75, .034), T(-42, 1.62, .030), T(-70, 1.50), T(-105, 1.44), hull_at(-1, 1, .20, .03)], .021)
    b = rope([hull_at(-1, 1, .52, .03), m(-142, 1.9, .05), m(-104, 1.35, .065), m(-62, 1.75, .07), m(-38, 2.4, .060), T(-15, 1.96, .075), T(3, 1.86, .072), T(22, 1.75, .045), T(42, 1.62, .030), T(70, 1.50), T(105, 1.44), hull_at(1, 1, .16, .03)], .015, split=.017)
    k = T(0, 1.86, .085)
    knot = [tube(k + np.stack([np.cos(t) * .052, -.012 * np.sin(t * 2), np.sin(t) * .034], 1) @ np.array([[1, 0, 0], [0, 1, 0], [0, -.3, 1]]), .019, "rope", 5, caps=False, up=FRONT, name="strap").weight("UpperChest") for t in (np.linspace(0, 2 * np.pi, 11),)]
    return a + b + knot


# ---------------------------------------------------------------- 腕と脚
def limbs(rig):
    sh, el, wr = (rig["Left" + n].head for n in ("UpperArm", "LowerArm", "Hand"))
    ax = rig["LeftUpperArm"].dir
    hip = rig["LeftUpperLeg"].head
    base = by_joints([("LeftUpperArm", el, norm(ax + rig["LeftLowerArm"].dir)), ("LeftLowerArm", wr, rig["LeftLowerArm"].dir), ("LeftHand", None, None)], .075)
    leg_base = by_joints([("LeftUpperLeg", rig["LeftLowerLeg"].head, norm(rig["LeftUpperLeg"].dir + rig["LeftLowerLeg"].dir)), ("LeftLowerLeg", rig["LeftFoot"].head, rig["LeftLowerLeg"].dir), ("LeftFoot", None, None)], .085)

    def arm_w(V):
        W = base(V)
        k = smoothstep(-.08, .08, (V - sh) @ ax)
        W["LeftShoulder"], W["LeftUpperArm"] = (1 - k) * W["LeftUpperArm"], W["LeftUpperArm"] * k
        return W

    def leg_w(V):
        W = leg_base(V)
        k = smoothstep(-.08, .08, (V - hip) @ rig["LeftUpperLeg"].dir)
        W["Hips"], W["LeftUpperLeg"] = (1 - k) * W["LeftUpperLeg"], W["LeftUpperLeg"] * k
        return W
    pa, pl = [sh - ax * .12, el, wr], [hip + UP * .07, rig["LeftLowerLeg"].head, rig["LeftFoot"].head]
    skin = B.limb_grid(pa, [(0, .05, .05, .05), (.45, .058, .058, .058), (.57, .064, .060, .066), (.66, .072, .064, .068), (.78, .062, .056, .058), (.92, .046, .042, .043), (1, .046, .040, .040)], [.46, .53, .59, .65, .72, .80, .88, .95, 1.0], 10, bend=.05,
                       disp=lambda t, h: .004 * np.sin(h * 3 + t * 5) * smoothstep(.6, .8, t))

    def arm(end, cuff, hem, seed, rows):
        keys = [(0, .02, .02, .02), (.05, .085, .085, .085), (.12, .118, .112, .118), (.30, .112, .104, .110), (.48, .094, .090, .096), (.57, .090, .084, .096), (max(end, .62), cuff, cuff, cuff * 1.2)]
        return B.ragged_tube(pa, keys, np.concatenate([[0, .05], lin(.11, end, rows)]), 14, "coat", arm_w, hem, seed, B.wrinkles(.014, [(.42, .14), (.58, .08), (.2, .1)], seed, 7), th=.010, name="sleeve").tint(wet=lambda V: np.clip((1.95 - V[:, 2]) * 1.3, 0, 1))
    hand = B.hand(rig, "drowned", .0125)
    la = rig["LeftLowerArm"]

    def bands(items, mat, r, asp, side_r):
        """前腕に斜めに巻いた布や縄。items: [(肘からの割合, 傾き), ...]"""
        out = []
        F = ortho(FRONT, la.dir)
        S = np.cross(la.dir, F)
        for f, tilt in items:
            t = np.linspace(0, 2 * np.pi, 13)
            rr = np.interp(f, [0, .25, .5, .85, 1.0], [.066, .073, .063, .047, .046]) + side_r
            q = la.head + la.dir * (la.length * f + tilt * np.cos(t + f * 9))[:, None] + F * (np.cos(t) * rr)[:, None] + S * (np.sin(t) * rr)[:, None]
            out.append(tube(q, r, mat, 5, asp, caps=False, up=norm(q - la.head - la.dir * ((q - la.head) @ la.dir)[:, None]), name="wraps").weight(arm_w).tint(wet=.45))
        return out
    # 左: 袖が肘の先で破れ、前腕は素肌 (手を差し出す腕)。手首に、客の数を結んだ縄
    left = [arm(.72, .098, .10, 2, 11), sheet(skin, "drowned", True, flip=B._grid_flip(skin), name="arm").weight(arm_w), hand] + bands([(.86, .010), (.93, -.008)], "cord_g", .008, 1.0, .006)
    # 右: 袖は肘まで。前腕に帆布を巻いて縄で締めてある (櫂を支える腕)
    wrapg = B.limb_grid(pa, [(.5, .070, .066, .072), (.57, .073, .069, .075), (.66, .080, .072, .076), (.78, .070, .064, .066), (.92, .055, .051, .052), (1, .053, .047, .047)], [.56, .60, .65, .70, .76, .82, .88, .94, .985], 11, bend=.05,
                        disp=lambda t, h: .006 * np.sin(t * 95 + 1.2 * np.sin(h)))
    right = [arm(.60, .104, .07, 7, 9), sheet(skin[:3], "drowned", True, flip=B._grid_flip(skin), name="arm").weight(arm_w), hand,
             thick(wrapg, .008, "wraps", True, flip=B._grid_flip(wrapg), name="wraps").weight(arm_w).tint(wet=.35)] + bands([(.16, .012), (.22, .010), (.60, -.014), (.90, .006), (.96, -.004)], "cord_g", .009, 1.0, .017)
    # 脚と、膝までの長靴
    tr = B.limb_grid(pl, [(0, .145, .145, .150), (.15, .158, .160, .160), (.35, .152, .154, .156), (.48, .142, .142, .140), (.56, .146, .140, .152), (.62, .120, .116, .126), (.70, .09, .09, .10)], lin(0, .70, 13), 12, disp=B.wrinkles(.022, [(.46, .10), (.58, .08), (.1, .1)], 3))
    trs = sheet(tr, "trousers_g", True, flip=B._grid_flip(tr), name="trousers").weight(leg_w).tint(wet=soak(1.3, .4, .3))
    mini = Rig(Build(**{k: getattr(BUILD, k) / K for k in BUILD.__dataclass_fields__}))
    bt = B.boot(mini, "boot_g", "boot_g", top=.33, width=1.26, nu=12, rows=11)
    o0, o1 = mini["LeftFoot"].head, rig["LeftFoot"].head
    bt.V = (bt.V - o0) * K + o1 + [0, 0, o0[2] * K - o1[2]]
    bt.tint(wet=.9)
    kn, an = rig["LeftLowerLeg"].head, rig["LeftFoot"].head
    straps_ = []
    for h, tilt, rr in ((.35, .02, .116), (.17, -.02, .093)):
        c = an + (kn - an) * h / (kn - an)[2]
        t = np.linspace(0, 2 * np.pi, 13)
        q = np.stack([c[0] + np.sin(t) * rr, c[1] + .006 - np.cos(t) * rr * 1.10, c[2] + tilt * np.cos(t)], 1)
        straps_.append(tube(q, .010, "rope", 5, 1.5, caps=False, up=np.stack([np.sin(t), -np.cos(t), 0 * t], 1), name="boot").weight(leg_w).tint(wet=.8))
    legs = [trs, bt] + straps_
    rag = tatter(rig, "Rag_", "LeftLowerArm", el + la.dir * .10 + [.02, .075, -.03], .34)
    return left + legs + [mirror(p) for p in right + legs] + rag


def tatter(rig, name, parent, p0, ln):
    """袖口から垂れる裂けた布 (揺れる)。"""
    rig.add_chain(name, parent, [p0, p0 - UP * ln * .5, p0 - UP * ln], stiff=10.0, damp=6.0, grav=7.0, r=.02, inertia=.2, limit=120, fold=60, follow=.5)
    zz = np.array([.06, -.02, -.12, -.20, -.28, -.36]) * ln / .34
    q = p0 + np.stack([.008 * np.sin(zz * 20), .006 * np.cos(zz * 17), zz], 1)
    w = by_joints([(parent, p0, -UP), (name + "1", p0 - UP * ln * .5, -UP), (name + "2", None, None)], .05)
    return [strip(q + [.0, d, 0], np.array([.085, .080, .070, .062, .045, .010]) * k, [1, .3, 0], "coat", .012, "rag").weight(w).tint(wet=.9) for d, k in ((0, 1), (.035, .7))]


# ---------------------------------------------------------------- 腰の小物: 舟賃
def belongings(rig):
    """穴の開いた銭を通した紐 (数えた舟賃)、口の開いた空の財布、右腰に巻いた綱、海藻。"""
    p0 = TORSO.at(52, 1.37, .100)
    out_d = norm(p0 * [1, 1, 0])
    rig.add_chain("Fare_", "Hips", [p0, p0 - UP * .20, p0 - UP * .40], stiff=7.0, damp=4.0, grav=9.0, r=.03, inertia=.2, limit=90, fold=50, follow=.3)
    w = by_joints([("Fare_1", p0 - UP * .20, -UP), ("Fare_2", None, None)], .05)
    out, rs = [tube([p0 + UP * .03, p0 - UP * .10, p0 - UP * .22, p0 - UP * .34, p0 - UP * .45], .006, "cord_g", 4, up=out_d, name="fare").weight(w)], np.random.RandomState(3)
    for i in range(12):
        z = -.06 - .0285 * i - (.02 if i > 7 else 0)
        ax_ = norm(UP + rs.normal(size=3) * .22)
        r = rs.uniform(.028, .034)
        out.append(revolve([(-.0055, .006), (-.0055, r), (.0055, r), (.0055, .006)], p0 + UP * z, "coin", ax_, sides=9, name="fare").weight(w))
    # 財布: 口が開いて、何も入っていない
    c = TORSO.at(80, 1.25, .150)
    d = norm(c * [1, 1, 0])
    L = Loft([(0, -.125, 0, 0, 0), (1, -.115, .050, .036, .036), (2, -.05, .074, .052, .050), (3, .015, .056, .036, .036), (4, .045, .040, .026, .026), (5, .085, .062, .046, .044)], c, norm([0, 0, 1]), d)
    P = grid_at(L, np.arange(12) * 30.0, [0, 1, 1.6, 2.2, 3, 4, 5])
    out.append(thick(P, .006, "hide", True, inner="full", flip=B._grid_flip(P), name="purse").weight({"Hips": 1}).tint(wet=.5))
    # 綱の束
    c = TORSO.at(-74, 1.22, .165)
    d = norm(c * [1, 1, 0])
    e = np.cross(UP, d)
    for i in range(4):
        t = np.linspace(0, 2 * np.pi, 15) + i
        q = c + d * (.018 * i - .02) + e * (np.sin(t) * (.105 + .006 * i))[:, None] + UP * (np.cos(t) * (.165 - .010 * i) - .02 * (i % 2))[:, None]
        out.append(tube(q, .015, "rope", 5, caps=False, up=d, name="coil").weight({"Hips": .8, "SkirtR_1": .2}))
    for th, ln, z0 in ((-28, .42, 1.40), (64, .34, 1.38), (-120, .5, 1.42), (118, .46, 1.40)):
        q0 = TORSO.at(th, z0, .062)
        n = norm(q0 * [1, 1, 0])
        ch = "Skirt" + ("F" if abs(th) < 60 else "" if abs(th) < 110 else "B") + ("L_" if th > 0 else "R_")
        zz = lin(0, 1, 6)
        q = q0 + n * (.15 * zz**.8)[:, None] - UP * (ln * zz)[:, None] + np.cross(UP, n) * (.02 * np.sin(zz * 7))[:, None]
        out.append(strip(q, np.array([.03, .05, .055, .05, .04, .01]), n, "weed", .010, "weed").weight(by_joints([("Hips", q0 - UP * .08, -UP), (ch + "1", TORSO.at(th, .92, .1), -UP), (ch + "2", None, None)], .08)))
    return out


# ---------------------------------------------------------------- 大櫂
def blade_ring(z, off=0.0):
    """水かきの断面 (12 点)。y が幅、x が厚み。-Y の角は、底石を突いて丸くすり減っている。"""
    w = np.interp(z, [1.84, 1.95, 2.08, 2.28, 2.55, 2.85, 3.06, 3.14, 3.20], [.033, .046, .090, .168, .212, .232, .234, .216, .172])
    f = w * np.interp(z, [2.6, 2.9, 3.06, 3.14, 3.20], [1, .97, .90, .74, .46]) - .012 * bump(z, 2.47, .05) - .016 * bump(z, 2.78, .03)      # すり減った側の幅
    b = w * np.interp(z, [2.9, 3.14, 3.20], [1, .96, .80]) - .014 * bump(z, 2.93, .035)
    tk = np.interp(z, [1.84, 2.1, 2.5, 3.2], [.034, .032, .024, .015])
    rib = np.interp(z, [1.84, 2.1, 2.75, 2.95], [0, .010, .008, 0])
    q = [(0, -f), (tk * .55, -f * .93), (tk * .85, -f * .45), (tk + rib, 0), (tk * .85, b * .45), (tk * .55, b * .93), (0, b)]
    q = q + [(-x, y) for x, y in q[-2:0:-1]]
    q = np.array(q, float)
    n = norm(np.stack([q[:, 0] * 6 + 1e-6, q[:, 1]], 1))
    q = q + n * off
    return np.stack([q[:, 0], q[:, 1], np.full(12, z)], 1)


def oar():
    """大櫂。原点 = 右手の握り、+Z = 水かき。y が幅、x が厚み。面で水を押す道具なので、振る側は面 (x)。骨に付けるとき held_oar が回す。"""
    Y = np.array([0, 1.0, 0])
    zz = np.array([-1.27, -1.20, -1.05, -.95, -.90, -.86, -.45, -.40, -.30, -.18, -.14, .14, .18, .30, .42, .50, .56, .66, .72, .80, 1.0, 1.25, 1.5, 1.75, 1.90, 2.0])
    r = np.interp(zz, [-1.27, -1.05, -.90, -.86, -.45, -.40, -.18, -.14, .14, .18, .42, .52, .60, .70, .80, 1.4, 2.0],
                  [.031, .034, .034, .024, .024, .034, .034, .024, .024, .034, .036, .031, .0265, .031, .036, .037, .033])
    path = np.stack([.004 * np.sin(zz * 1.7), .010 * np.sin(zz * 1.1 + .4) * smoothstep(.2, .8, np.abs(zz)), zz], 1)
    path[(zz > .5) & (zz < .72), 1] += .005                # 舟べりに当たって片側だけすり減った所
    out = [tube(path, r, "oar_wood", 9, up=Y, caps=False, name="shaft").tint(wear=.7)]
    for z0, z1 in ((-.875, -.435), (-.155, .155)):           # 握りの綱の巻き
        g = lin(z0, z1, 7)
        out.append(tube(np.stack([0 * g, 0 * g, g], 1), np.interp(g, [z0, (z0 + z1) / 2, z1], [.0290, .0270, .0290]), "cord_g", 10, up=Y, name="grip").tint(wear=.8))
        for z in (z0, z1):
            t = np.linspace(0, 2 * np.pi, 11)
            out.append(tube(np.stack([np.cos(t) * .032, np.sin(t) * .032, z + 0 * t], 1), .008, "rope", 5, caps=False, up=UP, name="grip"))
    sl = [(-.075, .030), (-.075, .0415), (-.060, .044), (.060, .044), (.075, .0415), (.075, .030)]
    out.append(revolve([(h * .8, q) for h, q in sl], [0, 0, .86], "hide", UP, sides=10, name="collar"))          # 櫂受けの革
    out.append(revolve([(-1.315, 0), (-1.312, .022), (-1.300, .036), (-1.235, .039), (-1.205, .040), (-1.200, .030)], [0, 0, 0], "iron_g", UP, sides=10, name="butt"))
    for z, h in ((1.30, .7), (1.80, .9)):
        out.append(revolve([(q * h, s * .98) for q, s in sl], [path[-6, 0], 0, z], "iron_g", UP, sides=10, name="band"))
    # 水かき
    rows = np.array([1.84, 1.93, 2.02, 2.12, 2.22, 2.34, 2.42, 2.47, 2.52, 2.66, 2.75, 2.78, 2.82, 2.90, 2.93, 2.97, 3.05, 3.12, 3.17, 3.20])
    P = np.stack([blade_ring(z) for z in rows])
    P[-1] = P[-1] * [.35, .97, 1] + [0, 0, .006]
    e = np.abs(np.stack([blade_ring(z)[:, 1] for z in rows]))
    edge = np.clip(np.minimum(np.interp(rows, rows, e.max(1))[:, None] - e, (3.21 - rows)[:, None]), 0, 1)
    out.append(sheet(P, "oar_blade", True, flip=B._grid_flip(P), edge=edge, name="blade").tint(wet=lambda V: smoothstep(1.9, 2.9, V[:, 2]) * .8))
    cap = np.stack([P[-1], np.repeat(P[-1].mean(0)[None], 12, 0)])
    out.append(sheet(cap, "oar_blade", True, flip=False, name="blade").tint(wet=.8))
    # 鉄の補強: 割れを止める帯 2 本、先の沓金 (すり減った角には、もう無い)
    for z0, h in ((2.13, .060), (2.60, .055)):
        q = np.stack([blade_ring(z, o) for z, o in ((z0, .001), (z0, .007), (z0 + h, .007), (z0 + h, .001))])
        out.append(sheet(q, "iron_g", True, flip=B._grid_flip(q), edge=np.zeros(q.shape[:2]), name="band"))
        for y in (-.62, -.2, .2, .62):
            w = blade_ring(z0 + h / 2)
            p = np.array([np.interp(abs(y), [0, .45, .93], [.036, .026, .018]), w[:, 1].max() * y, z0 + h / 2])
            out += [dome(p * [s, 1, 1], [s, 0, 0], .011, .009, "iron_g", 6, 2, name="band") for s in (1, -1)]
    shoe = np.stack([blade_ring(z, o) for z, o in ((3.02, .001), (3.03, .007), (3.10, .007), (3.15, .007), (3.205, .006))])
    out.append(sheet(np.concatenate([shoe[:, 3:10]], 1), "iron_g", flip=False, name="shoe"))
    q = shoe[-1, 3:10]
    out.append(sheet(np.stack([q, q * [.0, 1, 1] + [0, 0, .008]]), "iron_g", flip=False, name="shoe"))
    for i in (-2, -1):                                       # 面の向きをそろえる
        n = np.cross(out[i].V[out[i].F[0][1]] - out[i].V[out[i].F[0][0]], out[i].V[out[i].F[0][2]] - out[i].V[out[i].F[0][0]])
        want = np.array([1, 0, 0]) if i == -2 else UP
        if np.dot(n, want) < 0:
            out[i].F, out[i].UV = [f[::-1] for f in out[i].F], [u[::-1] for u in out[i].UV]
    # 割れ目を留めたかすがい、貝、塩
    for z, tl in ((2.36, .2), (2.47, -.15), (2.82, .1)):
        for s in (1, -1):
            c = np.array([.031 * s, .062, z])
            out.append(tube([c + [-.012 * s, -.042, 0], c + [.004 * s, -.038, 0], c + [.004 * s, .038, tl * .07], c + [-.014 * s, .042, tl * .07]], .006, "iron_g", 4, up=UP, name="staple"))
    rs = np.random.RandomState(6)
    for i in range(16):
        z, s = 1.98 + 1.0 * rs.beta(1.1, 2.2), rs.choice([1, -1])
        w = blade_ring(z)
        y = w[:, 1].max() * rs.uniform(.25, .95)
        out.append(barnacle([np.interp(y / w[:, 1].max(), [0, .45, .93], [.036, .026, .016]) * s, y, z], [s, .2, 0], rs.uniform(.010, .022)))
    return out


def held_oar(rig):
    """大櫂を、基準姿勢の右手の骨に合わせる。首に、ほどけた綱の端が垂れる (揺れる)。"""
    b = rig["WeaponR"]
    b.deform = True
    put = lambda V: b.head + V @ np.stack([-b.R[:, 2], -b.R[:, 0], b.R[:, 1]])       # 水かきの面 (模型の x) が、骨の切る側 +Z を向く
    parts = oar()
    for p in parts:
        p.V = put(p.V)
        p.weight("WeaponR")
    c = put(np.array([[0, 0, 1.68]]))[0]
    t = np.linspace(0, 2 * np.pi, 11)
    for z in (1.64, 1.68, 1.72):
        parts.append(tube(put(np.stack([np.cos(t) * .042, np.sin(t) * .042, z + .006 * np.sin(t)], 1)), .012, "rope", 5, caps=False, up=b.R[:, 1], name="tail").weight("WeaponR"))
    rig.add_chain("Tail_", "WeaponR", [c, c - UP * .22, c - UP * .44], stiff=2.4, damp=3.0, grav=9.0, r=.0, inertia=.2, limit=178, fold=70)
    zz = np.array([0, -.08, -.18, -.28, -.38, -.46])
    q = c + np.stack([.044 + .008 * np.sin(zz * 15), .006 * np.cos(zz * 12), zz], 1)
    parts.append(tube(q, [.012, .012, .012, .012, .016, .006], "rope", 5, up=FRONT, name="tail").weight(by_joints([("Tail_1", c - UP * .22, -UP), ("Tail_2", None, None)], .06)))
    return parts


def build_parts():
    rig = Rig(BUILD)
    rig.girth = 1.55
    body = torso() + skirts(rig) + mino() + prow(rig) + straps() + limbs(rig) + belongings(rig)
    return rig, {"Body": body, "Cowl": head(rig), "Oar": held_oar(rig)}      # Cowl を分けるのは、顔の布の影を胸へ焼き込まないため (焼く間は 4 m 離れる)
