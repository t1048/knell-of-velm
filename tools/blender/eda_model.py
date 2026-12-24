"""岸守のエダの形。火のそばで網を編む老女: 深い頭巾、網目の肩掛け、膝の上の編みかけの網。生きている人なので、塩も貝も濡れもない。

いつも座っているので、裾・肩掛け・網は座った姿勢で形を作り、基準姿勢へ戻す (kov/posed.py)。
付け外しする部品: Net = 膝の網、Seat = 腰掛けと杖、Basket = 糸と浮きの籠。頭巾 (Hood) と手の道具 (Tools) は、焼いた後に体へ混ぜる。
"""
from functools import partial
import numpy as np
from kov.mathx import norm, ortho, pchip, smoothstep, bump, noise2, UP, FRONT, LEFT
from kov.mesh import Loft, join, sheet, thick, tube, revolve, dome, mirror, grid_at, lin
from kov import body as B
from kov.materials import cloth, leather, plain, wood
from kov.posed import Rings, at_bone, lattice, near, push, stand, unpose
from kov.rig import Build, Rig

thick = partial(thick, strip=.3)
BUILD = Build(thigh=.36, shin=.355, ankle=.085, foot=.115, toe=.07, hip_w=.085, pelvis=.09, spine=.10, chest=.115, upper=.14, neck=.07, head=.225,
              shoulder_w=.155, arm=.265, forearm=.235, hand=.084)
SEAT = .405                                     # 腰掛けの高さ
_HIP = Rig(BUILD)["Hips"].head[2]
# 座って手もとを見る。背は丸いが、つぶれてはいない。首はわずかに左へかしげる
STANCE = dict(hips=(0, .120, .502 - _HIP), hips_rot=(4, 0, 0), spine=(27, 3, -2), head=(26, 4, -7),
              footL=(.130, -.265, 0), footR=(-.125, -.305, 0), footL_rot=(0, 12, 0), footR_rot=(0, -9, 0), kneeL=(.16, -1, .3), kneeR=(-.13, -1, .3))
# 手は世界の値で書く (clips の to_chest が胸の値へ直す)。右手に網針、左手に目の大きさをそろえる板
HANDS = dict(handL=(.080, -.245, .675), shield=(.87, -.50, .02), elbowL=(.75, .35, -1), handR=(-.090, -.255, .690), blade=(.40, -.05, .90), elbowR=(-.75, .35, -1))


# ---------------------------------------------------------------- 素材
def knit(g, dark, light, pitch=.011, mesh=.046, rough=.95):
    """太い毛糸の編み地に、網の菱形の目を編み込んだ布。"""
    n1, n2 = g.noise(5, 4), g.noise(70, 3)
    pi = 3.14159
    col = g.math("ABSOLUTE", g.math("SINE", g.u * (pi / pitch)))
    row = g.math("ABSOLUTE", g.math("SINE", (g.v + col * (pitch * .6)) * (pi / pitch)))
    d1 = g.math("ABSOLUTE", g.math("SINE", (g.u + g.v) * (pi / mesh)))
    d2 = g.math("ABSOLUTE", g.math("SINE", (g.u - g.v) * (pi / mesh)))
    cord = g.math("MINIMUM", d1, d2).step(.30, .12)
    h = col * .4 + row * .6
    c = g.mix(dark, light, (h * .55 + cord * .55 + (n1 - .5) * .9 + (n2 - .5) * .4).step(.10, 1.05))
    c = g.mix(c, tuple(x * .3 for x in dark), (1.0 - g.ao).step(.3, .9) * .7)
    g.finish(c, (rough + (n2 - .5) * .1).clamp(), n1 * 0.0, h * .0016 + cord * .0045 + n2 * .0006)


def weave(dark, light, **kw):
    return cloth, dict(dark=dark, light=light, **{**dict(rough=.98, wet_dark=.8, weave=.009), **kw})


EXTRA = {
    "eda_shawl": (knit, dict(dark=(.150, .134, .110), light=(.400, .372, .322))),
    "eda_scarf": (knit, dict(dark=(.075, .066, .056), light=(.215, .194, .166), pitch=.009, mesh=.5)),
    "eda_hood": weave((.105, .095, .080), (.300, .278, .240)),
    "eda_skirt": weave((.030, .027, .024), (.102, .092, .080)),
    "eda_blouse": weave((.080, .073, .062), (.235, .216, .186)),
    "eda_patch": weave((.055, .053, .050), (.168, .160, .146)),
    "eda_felt": weave((.040, .034, .028), (.125, .108, .090)),
    "eda_skin": (leather, dict(dark=(.150, .102, .076), light=(.360, .262, .204), stitch=False, rough=.70)),
    "eda_shade": (leather, dict(dark=(.024, .017, .013), light=(.068, .049, .038), stitch=False, rough=.85)),
    "eda_hair": (leather, dict(dark=(.170, .165, .155), light=(.400, .388, .360), stitch=False, wrap=.013, rough=.65)),
    "eda_cord": (leather, dict(dark=(.140, .118, .085), light=(.400, .350, .265), stitch=False, wrap=.008, rough=.85)),
    "eda_net": (plain, dict(color=(.330, .300, .240), rough=.95)),
    "eda_wood": (wood, dict(dark=(.050, .042, .033), light=(.205, .178, .142), rough=.78, crack=.7)),
    "eda_tool": (wood, dict(dark=(.090, .070, .048), light=(.330, .272, .196), rough=.48, crack=.2, fine=2.0)),
}
MATERIALS = [*EXTRA, "wicker"]
FUSE = ["Hood", "Tools"]
BAKE_POSE = lambda rig: stand(rig, STANCE, HANDS)                # 影は座った姿勢で焼く
LOOKS = {"home": ("a", ["Net", "Seat", "Basket"])}


def wrap(a):
    return (np.asarray(a, float) + 180) % 360 - 180


# ---------------------------------------------------------------- 裾 (座った姿勢の形)
SKIRT = Rings([(.100, .130, .090, .120, .680, .680, .680), (.090, .172, .150, .155, .590, .622, .610), (.070, .205, .240, .180, .548, .565, .530), (.050, .232, .325, .200, .518, .490, .450),
               (.050, .240, .358, .215, .440, .370, .360), (.050, .243, .352, .235, .250, .235, .280), (.050, .248, .345, .255, .060, .115, .205)], 2.7)
LEGS = {"Hips": .10, "Spine": .06, "LeftUpperLeg": .06, "RightUpperLeg": .06, "LeftLowerLeg": .05, "RightLowerLeg": .05}


def skirt_grid(H, T, off=0.0):
    P = SKIRT.at(H, T)
    front = np.cos(np.radians(H))
    low = smoothstep(2.6, 5.2, T)
    sag = -.060 * np.exp(-(P[..., 0] / .062)**2) * bump(T, 3.3, 1.3) * (front > 0)                     # 膝と膝のあいだのくぼみ
    fold = .017 * B.pleat(H / 25 + .5 * noise2(H / 40, T * .5, 3) + .1, .8) * low + .006 * B.pleat(H / 13 + .3, .8) * bump(T, .8, .8)
    return push(P, sag + fold + .004 * noise2(H / 17, T * 1.3, 8) + off, abs(H[0, -1] - H[0, 0]) > 330, [0, .03, .30])


def skirt(rig, G):
    w = near(rig, G, LEGS, 5)
    ts, th = np.array([0, .4, .9, 1.5, 2, 2.5, 2.95, 3.3, 3.65, 4.1, 4.7, 5.35, 6]), np.arange(44) * 360 / 44
    T, H = np.meshgrid(ts, th, indexing="ij")
    P = skirt_grid(H, T)
    P[-1, :, 2] += .010 * noise2(H[0] / 14, .3, 4)
    out = [unpose(rig, G, thick(P, .007, "eda_skirt", True, flip=B._grid_flip(P), name="skirt"), w)]
    for j0, i0, n, mat in ((-8, 8, 4, "eda_patch"), (3, 9, 3, "eda_blouse"), (15, 8, 4, "eda_patch")):         # 継ぎ当て。裾と同じ升目に載せ、襞に沿わせる
        Q = push(P, np.full(P.shape[:2], .0045), True, [0, .03, .30])[i0:i0 + 3][:, np.arange(j0, j0 + n + 1) % 44]
        Q[:, 0] += (Q[:, 1] - Q[:, 0]) * np.array([.35, .10, .22])[:, None]
        out.append(unpose(rig, G, thick(Q, .003, mat, ref=[0, .03, .3], name="patch"), w))
    return out


# ---------------------------------------------------------------- 胴・腕・足
def trunk(V):
    r = Rig(BUILD)
    W, rest = {}, np.ones(len(V))
    for n, j in (("Hips", "Spine"), ("Spine", "Chest"), ("Chest", "UpperChest"), ("UpperChest", None)):
        k = 0 if j is None else smoothstep(r[j].head[2] - .045, r[j].head[2] + .045, V[:, 2])
        W[n], rest = rest * (1 - k), rest * k
    return W


def torso():
    L = Loft([(z, z, x, f, b, .004, 2.2) for z, x, f, b in [(.84, .120, .090, .100), (.93, .118, .092, .098), (1.03, .128, .096, .106), (1.12, .140, .098, .118), (1.20, .130, .082, .110), (1.25, .085, .060, .075), (1.30, .056, .054, .056)]])
    ths, ts = np.arange(18) * 20.0, np.array([.86, .93, .98, 1.03, 1.08, 1.13, 1.18, 1.22, 1.255, 1.30])
    H, T = np.meshgrid(ths, ts)
    P = L.at(H, T, .005 * B.pleat(H / 24 + .4 * noise2(H / 40, T * 6, 2), .8))
    return [sheet(P, "eda_blouse", True, flip=B._grid_flip(P), name="blouse").weight(trunk)]


def arms(rig):
    fa, el = rig["LeftLowerArm"], rig["LeftLowerArm"].head
    s = B.sleeve(rig, "eda_blouse", r0=.051, r1=.036, puff=.012, start=-.030, sides=11, rows=17)
    L = Loft([(0, fa.length * .52, .043, .041, .041), (.12, fa.length * .56, .041, .039, .039), (.8, fa.length * .93, .034, .032, .032), (1, fa.length * .985, .036, .034, .034)], el, fa.dir, FRONT)     # 毛糸の手首の覆い
    P = grid_at(L, np.arange(11) * 360 / 11, [0, .12, .4, .65, .8, 1], .002 * np.sin(np.arange(6) * 2.2)[:, None])
    c = thick(P, .004, "eda_scarf", True, flip=B._grid_flip(P), name="cuff").weight("LeftLowerArm")
    left = [s, c, B.hand(rig, "eda_skin", finger_r=.0112), B.boot(rig, "eda_felt", "eda_wood", top=.17, width=.93, nu=10, rows=10, cap=True)]
    return left + [mirror(p) for p in left]


# ---------------------------------------------------------------- 肩掛け (座った姿勢の形)
SHAWL = Rings([(-.030, .072, .064, .078, .910, .950, .958), (-.012, .152, .110, .125, .880, .948, .940), (.015, .230, .172, .168, .826, .888, .868), (.040, .266, .212, .194, .784, .784, .770),
               (.060, .286, .236, .210, .752, .694, .660), (.075, .302, .250, .232, .728, .596, .495)], 2.15)
TOP = {"UpperChest": .10, "Chest": .09, "Spine": .06, "Neck": .03, "LeftUpperArm": .05, "RightUpperArm": .05, "LeftLowerArm": .015, "RightLowerArm": .015}


def shawl(rig, G):
    w = near(rig, G, TOP, 4)
    q, T = np.meshgrid(lin(0, 1, 37), np.array([0, .5, 1, 1.5, 2, 2.5, 3, 3.5, 4, 4.5, 5]), indexing="xy")
    gap = np.interp(T, [0, 1, 1.7, 2.5, 3.5, 5], [5, 4, 6, 13, 21, 29])
    H = gap + (360 - 2 * gap) * q
    P = SHAWL.at(H, T)
    f = .012 * B.pleat(q * 11 + .5 * noise2(q * 6, T * .6, 6), .8) * smoothstep(1.2, 4.5, T) + .006 * noise2(q * 9, T, 7) * smoothstep(.5, 2, T)
    P = push(P, f, False, [0, .03, .72])
    p = thick(P, .008, "eda_shawl", rim=.004, rim_w=.016, ref=[0, .03, .70], name="shawl")
    out = [unpose(rig, G, p, w)]
    # 房: 裾の点から下がる短い糸の束
    rs, tufts = np.random.RandomState(5), []
    for a in lin(0, 36, 50):
        i, k = int(min(a, 35.999)), a - int(min(a, 35.999))
        e, up = P[-1, i] * (1 - k) + P[-1, i + 1] * k, P[-2, i] * (1 - k) + P[-2, i + 1] * k
        d = norm(norm(e - up) * .45 - UP * .8 + rs.normal(size=3) * .10)
        ln = .050 * rs.uniform(.75, 1.2)
        tufts.append(tube([e - d * .006, e + d * .014, e + d * ln], [.0050, .0058, .0030], "eda_shawl", 3, up=norm(e - [0, .06, e[2]]), caps=False))
    out.append(unpose(rig, G, join(tufts, "fringe"), w))
    pin = SHAWL.at(1, 1.75, .012)                       # 前を留める、浮きを削った木の釦
    out.append(unpose(rig, G, dome(pin, norm([0, -1, .35]), .019, .010, "eda_tool", 8, 2, name="pin"), {"UpperChest": .8, "Neck": .2}))
    return out


# ---------------------------------------------------------------- 頭巾
def braid(path, r, mat, name="braid"):
    """編んだ紐・髪。太さが一定の間隔でふくらむ。"""
    n = len(path)
    rr = np.interp(np.arange(n), [0, n * .75, n - 1], [1, .85, .55]) * r * (1 + .20 * np.cos(np.arange(n) * np.pi))
    return tube(path, rr, mat, 6, 1.25, up=FRONT, name=name)


def hood(rig):
    """深い頭巾。中は影で、顔の起伏がかすかに分かるだけ。左の頬の横から白い三つ編みが、両脇から編み紐の飾りが下がる。"""
    h = rig["Head"].head
    c = np.array([(0, -.158, .070), (0, -.146, .078), (0, -.080, .098), (0, -.010, .108), (0, .055, .106), (0, .104, .094), (0, .130, .082), (0, .137, .078)])
    rx = np.array([.080, .092, .105, .110, .101, .078, .046, 0])
    rz = np.array([.112, .124, .136, .138, .124, .096, .056, 0])
    tan = norm(np.gradient(c, axis=0))
    tan[0] = tan[1] = norm([0, 1, .22])
    a = np.arange(20) * 2 * np.pi / 20
    n = ortho(UP, tan)
    A, I = np.meshgrid(a, np.arange(8.0))
    k = 1 + .045 * np.sin(A * 4 + I * 1.3) * bump(I, 3.6, 1.8) + .04 * noise2(np.cos(A) * 2 + I * .7, np.sin(A) * 2, 4) * (I > 1)
    P = c[:, None] + n[:, None] * (np.cos(A) * rz[:, None] * k)[..., None] + LEFT * (np.sin(A) * rx[:, None] * k)[..., None]
    P[:2, :, 1] -= (.030 * np.clip(np.cos(a), 0, 1)**2)[None]                                        # 額の上のひさし
    P[:2, :, 0] *= (1 - .12 * np.clip(-np.cos(a), 0, 1))[None]
    out = [thick(P + h, .009, "eda_hood", True, rim=.004, rim_w=.018, flip=B._grid_flip(P), name="hood", inner="strip")]
    inn = P[:4][::-1] * [.90, 1, .93] + [0, .004, .004]                                                # 頭巾の内側
    out.append(sheet(inn + h, "eda_shade", True, flip=not B._grid_flip(inn), name="inside"))
    # 顔: 影の中の起伏だけ
    F = Loft([(i, z, x, f, .06, 0, 2.1) for i, (z, x, f) in enumerate([(-.030, .030, .050), (-.005, .052, .078), (.030, .066, .086), (.070, .074, .088), (.105, .076, .086), (.150, .066, .074), (.190, .030, .040)])], h, UP, FRONT)
    T, H = np.meshgrid(np.arange(7.0), lin(-100, 100, 13), indexing="ij")
    d = .022 * bump(H, 0, 11) * bump(T, 2.2, .7) + .010 * bump(H, 0, 9) * bump(T, 3.0, .6) - .010 * bump(np.abs(H), 26, 12) * bump(T, 3.3, .5) + .006 * bump(np.abs(H), 45, 18) * bump(T, 2.4, .7)
    out.append(sheet(F.at(H, T, d), "eda_shade", ref=h + [0, .05, .08], name="face"))
    out = [p.weight("Head") for p in out]
    # 首と顎の襟巻き
    S = Loft([(0, -.026, .062, .040, .072, 0), (.4, -.030, .080, .064, .082, 0), (1, -.022, .088, .102, .090, 0), (1.6, -.050, .092, .092, .094, 0), (2, -.066, .080, .074, .084, 0)], h + [0, .004, 0], UP, FRONT)
    H, T = np.meshgrid(np.arange(16) * 22.5, np.array([0, .4, .8, 1.2, 1.6, 2]))
    P = S.at(H, T, .006 * np.sin(T * 5 + np.radians(H) * 1.0))
    out.append(sheet(P, "eda_scarf", True, flip=B._grid_flip(P), name="scarf").weight(lambda V: (lambda k: {"Head": k, "Neck": 1 - k})(smoothstep(h[2] - .070, h[2] + .010, V[:, 2]))))
    ph = dict(stiff=12.0, damp=7.0, grav=9.0, r=.012, inertia=.2, limit=100, fold=55, follow=.6)
    p0 = h + [.058, -.112, -.046]
    pts = [p0, p0 + [.004, -.012, -.115], p0 + [.0, -.012, -.235]]
    rig.add_chain("Braid_", "Head", pts, **ph)

    def hang(name, pts):
        z0, z1 = pts[0][2], pts[1][2]

        def f(V):
            top, low = smoothstep(z0 - .012, z0 + .012, V[:, 2]), smoothstep(z1 + .02, z1 - .02, V[:, 2])
            return {"Head": top, name + "1": (1 - top) * (1 - low), name + "2": (1 - top) * low}
        return f
    t = lin(-.18, 2, 17)
    out.append(braid(np.stack([np.interp(t, [-.18, 0, 1, 2], [x, *[p[i] for p in pts]]) for i, x in enumerate(p0 + [-.016, .062, .006])], 1), .0110, "eda_hair").weight(hang("Braid_", pts)))
    out.append(tube([pts[2] + UP * .024, pts[2] + UP * .010], .0115, "eda_cord", 6, up=FRONT, name="tie").weight("Braid_2"))
    for s, n, ln in ((1, "CordL_", .150), (-1, "CordR_", .175)):
        p0 = h + [s * .093, -.120, .062]
        q = [p0, p0 - UP * ln * .5, p0 - UP * ln]
        rig.add_chain(n, "Head", q, **{**ph, "stiff": 20.0, "grav": 7.0})
        out.append(braid(np.stack([np.interp(lin(0, 2, 11), [0, 1, 2], [x[i] for x in q]) for i in range(3)], 1), .0060, "eda_cord", "cord").weight(hang(n, q)))
        out.append(join([dome(p0 + LEFT * s * .002, LEFT * s, .013, .008, "eda_tool", 7, 2), revolve([(-.014, .004), (-.008, .0125), (.006, .0125), (.012, .004)], q[2] + UP * .004, "eda_tool", sides=7),
                         tube([q[2] - UP * .008, q[2] - UP * .022, q[2] - UP * .046], [.004, .0085, .0100], "eda_cord", 5)], "bead"))
        out[-1].weight(lambda V, z=p0[2] - .03, n=n: {"Head": V[:, 2] > z, n + "2": V[:, 2] <= z})
    return out


# ---------------------------------------------------------------- 網と道具
def net(rig, G):
    """編みかけの網。左手 (目板) に掛かり、膝に積もり、床へ流れて畳まれている。"""
    rows, cols = 24, 13
    v, u = np.meshgrid(lin(0, 1, rows), lin(-1, 1, cols), indexing="ij")
    k = [0, .10, .20, .36, .50, .66, .80, .90, 1]
    y = np.interp(v, k, [-.262, -.252, -.225, -.250, -.316, -.334, -.352, -.420, -.530])
    z = np.interp(v, k, [.672, .625, .574, .543, .500, .300, .060, .016, .014])
    wide = np.interp(v, k, [.085, .092, .130, .175, .178, .168, .172, .200, .225])
    x = u * wide + np.interp(v, k, [0, 0, .01, .02, .03, .04, .06, .09, .13])
    fold = np.cos(u * 9 + 2 * noise2(u * 2, v * 3, 4))
    y = y - .016 * fold * smoothstep(.38, .6, v) + .012 * noise2(u * 3, v * 5, 2)
    z = z + .010 * fold * smoothstep(.55, .30, v) * smoothstep(.10, .22, v) + .018 * np.abs(fold) * smoothstep(.84, .95, v) - .046 * np.exp(-(x / .062)**2) * bump(v, .40, .13) - .030 * (1 - u**2) * bump(v, .07, .07)
    z = z - .035 * smoothstep(.75, 1, np.abs(u)) * bump(v, .40, .12)
    P = np.stack([x, y, np.maximum(z, .010)], -1)

    def w(V):
        d = ((V[:, None] - P.reshape(1, -1, 3))**2).sum(-1).argmin(1)
        vv = v.ravel()[d]
        hand, floor = smoothstep(.20, .03, vv), smoothstep(.60, .82, vv)
        leg = near(rig, G, {k: r for k, r in LEGS.items() if "Leg" in k}, 5)(V)
        s = sum(leg.values())
        return {**{n: a / s * (1 - hand) * (1 - floor) for n, a in leg.items()}, "LeftHand": hand, "Root": floor * (1 - hand)}
    out = [unpose(rig, G, lattice(P, .0030, "eda_net"), w)]
    lead = tube(P[0], .0042, "eda_cord", 4, caps=False, up=UP, name="headrope")
    out.append(unpose(rig, G, lead, w))
    a, b = at_bone(rig, G, "WeaponR", rig["WeaponR"].head + rig["WeaponR"].dir * .070), P[0, 3]          # 針の先から網の目へ渡る糸。両端だけを手に付けるので、手が離れてもまっすぐ伸びる
    yarn = tube([a, b], .0026, "eda_net", 3, up=FRONT, caps=False, name="yarn")
    ab = (b - a) / ((b - a) @ (b - a))
    out.append(unpose(rig, G, yarn, lambda V: (lambda k: {"WeaponR": 1 - k, "LeftHand": k})(np.clip((V - a) @ ab, 0, 1))))
    foot = tube(P[-1] + UP * .003, .0052, "eda_cord", 4, up=UP, name="headrope")
    out.append(unpose(rig, G, foot, "Root"))
    for j in (1, 5, 9, 12):                                                  # 流木を削った浮き
        d = norm(P[-1, min(j + 1, 12)] - P[-1, j - 1])
        out.append(unpose(rig, G, revolve([(-.030, .006), (-.024, .019), (0, .023), (.024, .019), (.030, .006)], P[-1, j] + UP * .012, "eda_tool", d, UP, 7, name="float"), "Root"))
    return out


def held(rig, bone, parts):
    """握りを原点にして作った物 (+Z = 先) を、基準姿勢の手の骨へ合わせる。"""
    b = rig[bone]
    b.deform = True
    for p in parts:
        p.V = b.head + p.V @ np.stack([b.R[:, 0], -b.R[:, 2], b.R[:, 1]])
        p.weight(bone)
    return parts


def tools(rig):
    """右手の網針 (糸を巻いた平たい木の針) と、左手の目板。"""
    prof = lambda zs, w, t, m, n: tube(np.stack([0 * zs, 0 * zs, zs], 1), t, m, 6, w, up=LEFT, name=n)
    z = np.array([-.075, -.066, -.02, .06, .105, .135])
    needle = [prof(z, 2.6, np.array([.0035, .0050, .0052, .0052, .0045, .0012]), "eda_tool", "needle"), prof(np.array([-.058, -.050, .070, .078]), 1.9, np.array([.0055, .0088, .0088, .0055]), "eda_cord", "thread")]
    z = np.array([-.055, -.050, .070, .075])
    return held(rig, "WeaponR", needle) + held(rig, "WeaponL", [prof(z, 5.5, np.array([.0025, .0036, .0036, .0025]), "eda_tool", "gauge")])


# ---------------------------------------------------------------- 腰掛け・杖・籠
def seat():
    """舟の腰板を丸く切った三本脚の腰掛けと、畳んだ布。右の脇に杖を立てかける。"""
    c = np.array([0, .105, 0.])
    out = [revolve([(SEAT - .058, 0), (SEAT - .056, .126), (SEAT - .048, .135), (SEAT - .026, .135), (SEAT - .020, .129), (SEAT - .020, 0)], c, "eda_wood", sides=16, name="stool")]
    a = np.arange(14) * 360 / 14
    P = grid_at(Loft([(i, z, x, x * .92, x * .92, 0, 3.0) for i, (z, x) in enumerate([(SEAT - .022, .108), (SEAT - .018, .134), (SEAT + .004, .136), (SEAT + .012, .118), (SEAT + .010, 0)])], c), a, np.arange(5), .003 * np.sin(np.arange(5) * 3)[:, None])
    out.append(sheet(P, "eda_patch", True, flip=B._grid_flip(P), name="cushion"))
    for t in (40, 160, 280):
        d = np.array([np.sin(t * B.DEG), -np.cos(t * B.DEG), 0])
        out.append(tube([c + d * .085 + UP * (SEAT - .05), c + d * .13 + UP * .19, c + d * .168 + UP * .004], [.019, .017, .015], "eda_wood", 6, up=d, name="leg"))
    a = lin(0, 360, 13)
    out.append(tube(c + np.stack([np.sin(a * B.DEG) * .128, -np.cos(a * B.DEG) * .128, 0 * a + .185], 1), .0055, "eda_cord", 4, caps=False, up=UP, name="lash"))
    p = np.array([(-.355, .200, .004), (-.340, .208, .20), (-.324, .214, .42), (-.306, .222, .62), (-.294, .226, .740), (-.284, .218, .785), (-.294, .190, .808), (-.318, .158, .798)])
    path = pchip(np.arange(8), p, lin(0, 7, 18))
    out.append(tube(path, np.interp(np.arange(18), [0, 9, 13, 17], [.0115, .0135, .0150, .0120]) * (1 + .07 * np.sin(np.arange(18) * 2.3)), "eda_tool", 7, up=FRONT, name="cane"))
    return [p.weight("Root") for p in out]


def basket():
    """左の足もとの籠。糸玉と浮き、布に包んだパン。"""
    c = np.array([.390, -.230, 0.])
    L = Loft([(i, z, x, x * .86, x * .86, 0, 2.3) for i, (z, x) in enumerate([(.003, 0), (.004, .098), (.045, .120), (.100, .134), (.128, .136), (.128, .124), (.085, .112)])], c)
    P = grid_at(L, np.arange(16) * 22.5, np.arange(7))
    out = [sheet(P, "wicker", True, flip=B._grid_flip(P[:5]), name="basket")]
    out.append(tube(grid_at(L, lin(0, 360, 17), [4])[0] + UP * .002, .0085, "eda_cord", 5, caps=False, up=UP, name="rim"))
    a = lin(0, np.pi, 11)
    out.append(tube(c + np.stack([np.cos(a) * .136, 0 * a - .01, .120 + np.sin(a) * .150], 1), .0080, "eda_wood", 5, up=FRONT, name="grip"))
    ball = lambda p, r, m, k=1.0: revolve([(-r * k, 0), (-r * .75 * k, r * .66), (0, r), (r * .75 * k, r * .66), (r * k, 0)], c + p, m, norm([.3, .2, 1]), sides=9, name="ball")
    out += [ball([-.048, -.030, .112], .052, "eda_scarf"), ball([.052, -.044, .108], .044, "eda_net"), ball([-.010, .054, .100], .040, "eda_cord")]
    H, T = np.meshgrid(np.arange(12) * 30.0, np.arange(5.0))
    M = Loft([(0, .085, .060, .046, .046), (1, .118, .066, .052, .052), (2, .146, .050, .040, .040), (3, .160, .022, .018, .018), (4, .186, .034, .026, .026)], c + [.055, .040, 0])
    P = M.at(H, T, .004 * np.cos(np.radians(H) * 4) * (T > 1.5))
    out.append(thick(P, .003, "eda_patch", True, flip=B._grid_flip(P), name="bread"))
    return [p.weight("Root") for p in out]


def build_parts():
    rig = Rig(BUILD)
    rig["Root"].deform = True
    head = hood(rig)
    G = stand(rig, STANCE, HANDS)
    return rig, {"Body": torso() + arms(rig) + skirt(rig, G) + shawl(rig, G), "Hood": head, "Tools": tools(rig), "Net": net(rig, G), "Seat": seat(), "Basket": basket()}
