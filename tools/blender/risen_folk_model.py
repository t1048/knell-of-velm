"""潮起きの民の形。潮に沈んでいた町の人: 弔い布で覆われた顔、濡れて貼りついた服、長い腕と爪、左肩に育った塩。

体 (Body) に、付け外しできる部品 (Hood・Creel・Salt・Shawl・Skirt) を重ねて輪郭を変える。
体を起こした高さは 1.74 m、猫背の構えで約 1.5 m。
"""
from functools import partial
import numpy as np
from kov.mathx import norm, ortho, smoothstep, bump, noise2, fbm, UP, FRONT, LEFT
from kov.mesh import Loft, join, sheet, thick, tube, revolve, dome, mirror, grid_at, lin, by_joints
from kov import body as B
from kov.materials import cloth, dusty, leather
from kov.rig import Build, Rig

thick = partial(thick, strip=.3)

BUILD = Build(thigh=.41, shin=.40, ankle=.09, foot=.12, toe=.07, hip_w=.088, pelvis=.095, spine=.115, chest=.13, upper=.16, neck=.085, head=.23,
              shoulder_w=.165, arm=.31, forearm=.30, hand=.104)


# ---------------------------------------------------------------- 素材
def wear(shirt, vest, trousers, hood, shawl, skirt):
    """服の色ひと組。(暗い色, 明るい色) の 6 組。"""
    pale = dict(tone=(.560, .610, .595), rim=.6, up=1.0, cut=(.36, .70))       # 肩・頭・縁に乾いた塩。暗い所は暗いまま残す (bell_breaker_model.py の PALE と同じ考え)
    c = lambda pair, dust=.80, **kw: (dusty, dict(fn=cloth, dust=dust, **pale, dark=pair[0], light=pair[1], **{**dict(wet_dark=.55, salt=.55, rough=1.0), **kw}))
    return {"folk_shirt": c(shirt), "folk_vest": (dusty, dict(fn=leather, dust=.75, **pale, dark=vest[0], light=vest[1], rough=.42, stitch=False)), "folk_trousers": c(trousers, .65, salt=.7),
            "folk_hood": c(hood, .85, salt=.35), "folk_shawl": c(shawl, .80, salt=.45, weave=.014), "folk_skirt": c(skirt, .65, salt=.8)}


EXTRA = {
    **wear(((.027, .049, .063), (.084, .138, .165)), ((.016, .028, .031), (.048, .078, .078)), ((.014, .021, .033), (.040, .057, .078)),
           ((.020, .037, .051), (.062, .106, .134)), ((.024, .037, .055), (.076, .110, .152)), ((.014, .026, .040), (.044, .072, .100))),
    "folk_shroud": (cloth, dict(dark=(.095, .118, .112), light=(.560, .615, .580), wet_dark=.30, salt=.4, rough=1.0)),
    "folk_wrap": (cloth, dict(dark=(.060, .072, .068), light=(.330, .365, .340), wet_dark=.45, salt=.5)),
    "folk_boot": (leather, dict(dark=(.020, .022, .022), light=(.066, .070, .066), rough=.42, stitch=False)),
    "folk_rope": (leather, dict(dark=(.060, .068, .056), light=(.340, .365, .310), stitch=False, wrap=.012, rough=.6)),
}
COLORS = {
    "b": wear(((.030, .046, .036), (.098, .140, .106)), ((.015, .027, .041), (.044, .071, .098)), ((.024, .031, .028), (.064, .080, .070)),
              ((.018, .035, .028), (.056, .096, .074)), ((.034, .050, .041), (.104, .142, .114)), ((.022, .036, .031), (.066, .098, .082))),
    "c": wear(((.100, .114, .112), (.290, .322, .312)), ((.034, .042, .046), (.100, .118, .124)), ((.042, .050, .051), (.118, .138, .138)),
              ((.076, .088, .090), (.215, .242, .244)), ((.088, .101, .102), (.250, .280, .276)), ((.050, .060, .066), (.142, .168, .178))),
}
MATERIALS = [*EXTRA, "drowned", "nail", "salt", "kelp", "wicker"]
LOOKS = {"fisher": ("a", ["Hood", "Creel"]), "salted": ("b", ["Salt"]), "towns": ("c", ["Shawl", "Skirt"])}

# ---------------------------------------------------------------- 胴 (t = 高さ m)
TORSO = Loft([(z, z, rx, f, b, dy, e) for z, rx, f, b, dy, e in [
    (.80, .148, .100, .118, 0, 2.2), (.92, .146, .100, .112, 0, 2.2), (1.01, .124, .086, .092, 0, 2.1), (1.10, .116, .076, .092, 0, 2.1), (1.20, .140, .096, .124, -.004, 2.2),
    (1.30, .156, .094, .152, -.010, 2.3), (1.38, .138, .074, .152, -.016, 2.2), (1.43, .092, .058, .116, -.014, 2.0), (1.48, .058, .054, .064, -.004, 2.0)]])


def wrap(a):
    return (np.asarray(a, float) + 180) % 360 - 180


def soak(z0=1.45, z1=.35, lo=.30, hi=1.0):
    """上から下へ濡れが増える (塩の白い線は、その途中に出る)。"""
    return lambda V: np.clip(lo + (hi - lo) * (z0 - V[:, 2]) / (z0 - z1), 0, 1)


def trunk(V):
    z = V[:, 2]
    W, rest = {}, np.ones(len(V))
    for n, j in (("Hips", 1.014), ("Spine", 1.129), ("Chest", 1.259), ("UpperChest", None)):
        k = 0 if j is None else smoothstep(j - .05, j + .05, z)
        W[n], rest = rest * (1 - k), rest * k
    return W


def torso():
    ths = np.arange(22) * 360 / 22
    ts = np.array([.90, .95, .98, 1.02, 1.06, 1.10, 1.14, 1.18, 1.22, 1.26, 1.30, 1.34, 1.375, 1.405, 1.435, 1.475])
    a, z = np.meshgrid(wrap(ths), ts)
    fold = .0075 * np.sin(z * 62 + 1.6 * np.sin(np.radians(a) + .5) + 2.2 * noise2(a / 60, z * 4, 5)) * (.4 + bump(z, 1.08, .09)) + .006 * fbm(a / 50 + 9, z * 6, 3)
    knob = .013 * bump(a, 180, 13) * (np.arange(len(ts)) % 2)[:, None] * smoothstep(1.0, 1.08, z) * smoothstep(1.46, 1.40, z)      # 濡れた服ごしの背骨
    rib = .006 * bump(np.abs(a), 80, 34) * np.sin(z * 2 * np.pi / .08) * bump(z, 1.22, .10)
    P = grid_at(TORSO, ths, ts, fold + knob + rib - .045 * smoothstep(.99, .92, z))      # 下端は裾とズボンの中へ絞る
    out = [sheet(P, "folk_shirt", True, flip=B._grid_flip(P), name="shirt").weight(trunk).tint(wet=soak())]
    # 胴着: 前を開け、左脇から裾へ破れている
    H, V = np.meshgrid(lin(38, 322, 19), np.array([0, .12, .3, .5, .7, .88, 1]), indexing="xy")
    top = np.interp(H, [38, 70, 110, 180, 250, 290, 322], [1.375, 1.405, 1.418, 1.435, 1.418, 1.405, 1.365])
    bot = np.interp(H, [38, 80, 110, 150, 200, 260, 322], [1.12, 1.19, 1.13, .965, .945, .960, .985]) + .045 * noise2(H / 13, .4, 8) + .02 * noise2(H / 5, .4, 9)
    z = top + (bot - top) * V
    P = TORSO.at(H, z, .015 + .042 * smoothstep(.55, 1, V) + .005 * noise2(H / 24, z * 9, 4) + .010 * bump(wrap(H), 180, 12) * smoothstep(.95, 1.1, z))
    out.append(thick(P, .006, "folk_vest", rim=.002, ref=[0, 0, 1.2], name="vest").weight(trunk).tint(wet=.4))
    # 腰の縄: 2 巻きと、前へ垂れる端
    for z0, off, tilt, seed in ((1.028, .016, .012, 0), (1.004, .017, -.010, 3)):
        t = np.linspace(0, 360, 19)
        path = TORSO.at(t, z0 + tilt * np.sin(np.radians(t + 40)), off)
        path[-1] = path[0]
        out.append(tube(path, .0085, "folk_rope", 5, caps=False, up=UP, name="rope").weight({"Hips": .7, "Spine": .3}))
    return out


def hem(rig):
    """服の裾 (揺れる)。前後に分かれ、脇が裂けている。"""
    ph = dict(stiff=9.0, damp=5.5, grav=10.0, r=.025, inertia=.18, fold=42)
    for n, th in (("SkirtFL_", 26), ("SkirtFR_", -26), ("SkirtBL_", 146), ("SkirtBR_", -146)):
        d = np.array([np.sin(th * B.DEG), -np.cos(th * B.DEG), 0])
        p0, low, fl = TORSO.at(th, .985, .026), (.52 if abs(th) < 90 else .46), (.050 if abs(th) < 90 else .035)
        rig.add_chain(n, "Hips", [p0 + d * fl * f**.8 + UP * ((low - .985) * f) for f in (0, .5, 1)], z=d, limit=95 if abs(th) < 90 else 72, lap=1, **ph)
    kw = dict(amp=.010, inner="strip", wet=False, strip=.3)
    f = B.panel(rig, "folk_shirt", -76, 60, TORSO, .995, .60, ["SkirtFR_", "SkirtFL_"], [-26, 26], [0, .5, 1], .050, 3, 11, 7, off=.020, seed=5, ragged=.10, name="hem", **kw)
    b = B.panel(rig, "folk_shirt", 72, 276, TORSO, .995, .52, ["SkirtBL_", "SkirtBR_"], [146, 214], [0, .5, 1], .045, 4, 13, 7, off=.028, seed=12, ragged=.14, name="hem", **kw)
    ends = [tube([TORSO.at(th, 1.02, .030), TORSO.at(th - 2, .93, .064), TORSO.at(th + 2, .84, .080), TORSO.at(th - 1, z, .086)], .0075, "folk_rope", 4, up=FRONT, name="rope").weight(
        lambda V: {"Hips": smoothstep(.90, 1.0, V[:, 2]), "SkirtFL_1": 1 - smoothstep(.90, 1.0, V[:, 2])}) for th, z in ((22, .74), (30, .80))]
    return [f.tint(wet=soak()), b.tint(wet=soak())] + ends


# ---------------------------------------------------------------- 頭
def head(rig):
    """弔い布で包まれた頭。目のくぼみと、息を吸ったまま布が張り付いた口だけが分かる。"""
    side = np.array([7, 14, 21, 30, 42, 58, 80, 105, 130, 155])
    ths = np.concatenate([-side[::-1], [0], side, [180]]).astype(float)
    ts = np.array([1.462, 1.480, 1.496, 1.510, 1.530, 1.549, 1.563, 1.577, 1.594, 1.612, 1.630, 1.643, 1.658, 1.680, 1.705, 1.724, 1.735, 1.739])
    L = Loft([(z, z, rx, f, b, dy, 2.1) for z, rx, f, b, dy in [
        (1.460, .092, .090, .092, 0), (1.496, .058, .060, .062, .002), (1.525, .064, .086, .066, .004), (1.560, .069, .100, .080, .006), (1.600, .076, .102, .096, .006),
        (1.645, .080, .100, .104, .004), (1.690, .072, .086, .096, 0), (1.715, .054, .064, .074, 0), (1.732, .028, .034, .040, 0), (1.739, 0, 0, 0, 0)]])
    a, z = np.meshgrid(ths, ts)
    eye = bump(np.abs(a), 21, 10) * bump(z + .0007 * (np.abs(a) - 14), 1.638, .013)
    mouth = bump(a, 0, 12) * bump(z, 1.564, .021)
    d = -.017 * eye - .028 * mouth + .013 * bump(a, 0, 8) * bump(z, 1.606, .020) + .006 * bump(z + .0008 * np.abs(a), 1.672, .010) * bump(a, 0, 36) - .007 * bump(np.abs(a), 42, 15) * bump(z, 1.585, .03)
    d = d + .0065 * np.cos(np.radians(a) * 11) * bump(z, 1.497, .034) + .004 * np.sin(z * 90 + 3 * noise2(a / 40, z * 5, 2)) * smoothstep(50, 100, np.abs(a)) * smoothstep(1.735, 1.70, z)
    P = L.at(a, z, d * smoothstep(1.740, 1.72, z))
    p = sheet(P, "folk_shroud", True, flip=B._grid_flip(P), name="shroud")
    p.wet = np.clip(.16 + .95 * eye + 1.0 * mouth + .55 * smoothstep(1.56, 1.47, z), 0, 1).ravel()

    def w(V):
        k = smoothstep(1.462, 1.500, V[:, 2])
        return {"Head": k, "Neck": 1 - k}
    out = [p.weight(w)]
    t = np.linspace(0, 2 * np.pi, 15)
    out.append(tube(np.stack([np.sin(t) * .064, -np.cos(t) * .064, 1.496 + .004 * np.cos(t)], 1), .0065, "folk_rope", 5, caps=False, up=UP, name="tie").weight("Head"))
    # 結び目から前へ垂れる布の端 (揺れる)
    rig.add_chain("Veil_", "Head", [(0, -.070, 1.492), (0, -.098, 1.400), (0, -.106, 1.300)], stiff=15.0, damp=8.0, grav=5.5, r=.02, inertia=.2, limit=100, fold=55, follow=.7)
    U, V = np.meshgrid(lin(-1, 1, 4), lin(0, 1, 8), indexing="xy")
    x = U * (.026 + .012 * smoothstep(0, .3, V) - .020 * V) - .012 + .012 * np.sin(V * 5)
    y = -np.interp(V, [0, .5, 1], [.070, .100, .108]) - .012 * np.cos(U * 7 + V * 1.5) * (.4 + V)
    zz = 1.494 - V * (.225 + .055 * noise2(U * 2.4, .3, 5))
    P = np.stack([x, y, zz], -1)
    out.append(thick(P, .004, "folk_shroud", ref=[0, .1, 1.4], name="veil").weight(B.by_grid(P, B.cloth_weights([0.0], x, V, ["Veil_"], rig, [0, .5, 1], "Head", .08))).tint(wet=lambda q: np.clip((1.53 - q[:, 2]) / .14, 0, 1)))
    return out


# ---------------------------------------------------------------- 手足
def limbs(rig):
    rig.open_hands()
    sh, el, wr = (rig["Left" + n].head for n in ("UpperArm", "LowerArm", "Hand"))
    ax = rig["LeftUpperArm"].dir
    base, leg_base, hip = B.arm_weights(rig), B.leg_weights(rig), rig["LeftUpperLeg"].head

    def arm_w(V):
        W = base(V)
        k = smoothstep(-.05, .05, (V - sh) @ ax)
        W["LeftShoulder"], W["LeftUpperArm"] = (1 - k) * W["LeftUpperArm"], W["LeftUpperArm"] * k
        return W

    def leg_w(V):
        W = leg_base(V)
        k = smoothstep(-.05, .05, (V - hip) @ rig["LeftUpperLeg"].dir)
        W["Hips"], W["LeftUpperLeg"] = (1 - k) * W["LeftUpperLeg"], W["LeftUpperLeg"] * k
        return W
    pa, pl = [sh - ax * .075, el, wr], [hip + UP * .05, rig["LeftLowerLeg"].head, rig["LeftFoot"].head]
    skin = B.limb_grid(pa, [(0, .040, .040, .040), (.35, .034, .034, .034), (.47, .029, .029, .030), (.545, .036, .033, .038), (.62, .034, .032, .033), (.80, .028, .026, .026), (.94, .021, .019, .019), (1, .024, .020, .020)], [.28, .40, .48, .545, .61, .72, .85, .95, 1.0], 8, bend=.03)
    shin = B.limb_grid(pl, [(0, .05, .05, .05), (.5, .050, .050, .050), (.56, .045, .046, .046), (.70, .038, .036, .050), (.88, .030, .031, .034), (1, .033, .035, .036)], lin(.52, 1, 6), 8)

    def arm(end, cuff, hem_, seed):
        keys = [(0, .004, .004, .004), (.045, .046, .046, .046), (.12, .060, .058, .060), (.42, .047, .046, .048), (.55, .045, .043, .046), (max(end, .60), cuff, cuff, cuff * 1.15)]
        return B.ragged_tube(pa, keys, np.concatenate([[0, .045], lin(.11, end, 10)]), 9, "folk_shirt", arm_w, hem_, seed, B.wrinkles(.008, [(.30, .1), (.5, .08)], seed), name="sleeve").tint(wet=lambda V: np.clip(.35 + (1.35 - V[:, 2]) * 1.6, 0, 1))

    def leg(end, seed):
        keys = [(0, .060, .062, .058), (.12, .062, .066, .062), (.3, .062, .066, .066), (.48, .058, .060, .060), (.60, .056, .055, .062), (end, .064, .062, .074)]
        return B.ragged_tube(pl, keys, lin(0, end, 12), 10, "folk_trousers", leg_w, .085, seed, B.wrinkles(.009, [(.44, .10), (.62, .10), (.1, .1)], seed), name="trousers").tint(wet=soak(1.0, .20, .35))
    hand = B.claw_hand(rig, "drowned", "nail")
    left = [arm(.50, .054, .05, 2), sheet(skin, "drowned", True, flip=B._grid_flip(skin), name="arm").weight(arm_w), hand,
            leg(.74, 3), sheet(shin, "drowned", True, flip=B._grid_flip(shin), name="shin").weight(leg_w), B.boot(rig, "folk_boot", "folk_boot", top=.245, width=.95, nu=8, rows=9)]
    right = [mirror(p) for p in (arm(.90, .058, .06, 7), sheet(skin[2:], "drowned", True, flip=B._grid_flip(skin), name="arm").weight(arm_w), hand,
                                 leg(.83, 8), sheet(shin, "drowned", True, flip=B._grid_flip(shin), name="shin").weight(leg_w), B.boot(rig, "folk_wrap", "folk_wrap", top=.235, width=.92, nu=8, rows=9))]
    # 右足に巻いた布の帯 (筒の上を斜めに回る)
    an, kn = rig["RightFoot"].head, rig["RightLowerLeg"].head
    for i, (h, tilt) in enumerate(((.050, .016), (.088, -.018), (.128, .014), (.018, -.030))):
        t = np.linspace(0, 2 * np.pi, 11)
        z = an[2] + h
        c = an + (kn - an) * h / (kn - an)[2]
        rr = np.interp(z, [.10, .13, .22, .25], [.046, .045, .053, .061]) + .006
        ring = np.stack([c[0] + np.sin(t) * rr, c[1] - np.cos(t) * rr * (1.05 + .30 * (i == 3)), z + tilt * np.cos(t + .6 * i)], 1)
        right.append(tube(ring, .0045, "folk_wrap", 4, 2.6, caps=False, up=np.stack([np.sin(t), -np.cos(t), 0 * t], 1), name="band").weight(by_joints([("RightFoot", an, UP), ("RightLowerLeg", None, None)], .045)).tint(wet=.55))
    # 右の袖口から垂れる裂けた布 (揺れる)
    rw = rig["RightHand"].head
    p0 = rw - rig["RightLowerArm"].dir * .045 + np.array([0, .035, -.02])
    rig.add_chain("RagR_", "RightLowerArm", [p0, p0 - UP * .11, p0 - UP * .22], stiff=14.0, damp=8.0, grav=5.5, r=.015, inertia=.2, limit=120, fold=60, follow=.6)
    path = np.array([p0 + UP * .03, p0 - UP * .03, p0 + [.006, .004, -.09], p0 + [-.004, .002, -.15], p0 + [.004, 0, -.22]])
    rag = tube(path, [.010, .010, .009, .008, .004], "folk_shirt", 4, 3.2, up=FRONT, name="rag").weight(by_joints([("RightLowerArm", p0, -UP), ("RagR_1", p0 - UP * .11, -UP), ("RagR_2", None, None)], .03)).tint(wet=.9)
    return left + right + [rag]


# ---------------------------------------------------------------- 塩・貝・海藻
def crystal(p, d, ln, r, rs, mat="salt", sides=5, flat=False):
    """結晶 1 本 (約 15 三角形)。flat は先の平らな、塩の升目の形。"""
    d = norm(d)
    x = ortho(rs.normal(size=3), d)
    y = np.cross(d, x)
    a = np.arange(sides) * 2 * np.pi / sides
    ring = (np.cos(a)[:, None] * x + np.sin(a)[:, None] * y) * (r * rs.uniform(.85, 1.15, (sides, 1)))
    p = np.asarray(p, float)
    tip = p + d * ln + (x * rs.uniform(-.4, .4) + y * rs.uniform(-.4, .4)) * r
    shelf = d * ln if flat else d * ln * rs.uniform(.60, .74)
    P = np.stack([p - d * ln * .15 + ring, p + shelf + ring * .88, np.repeat(tip[None], sides, 0)])
    return sheet(P, mat, True, flip=B._grid_flip(P), name="salt")


def barnacle(p, d, r, h=.8):
    return revolve([(-.004, r), (r * h, r * .62), (r * h, r * .40), (r * h * .3, .001)], p, "salt", d, ortho([.3, -.8, .5], d), 6, name="shell")


def cluster(where, center, spread, n, size, seed, aim, mat="salt", cubes=.35):
    """where(u, v) は面の点と外向き (u, v は -1..1)。真ん中ほど長い結晶を n 本。aim は育つ向き。"""
    rs, out = np.random.RandomState(seed), []
    for i in range(n):
        u, v = rs.normal(size=2) * .5
        p, d = where(center[0] + np.clip(u, -1, 1) * spread[0], center[1] + np.clip(v, -1, 1) * spread[1])
        k = np.exp(-(u * u + v * v) * 1.6)
        ln = size * (.28 + .85 * k) * rs.uniform(.75, 1.2)
        cube = rs.rand() < cubes
        out.append(crystal(p, d * .55 + np.asarray(aim) * .8 + rs.normal(size=3) * .28, ln * (.45 if cube else 1), min(ln * (.24 if cube else .13), .024) + .005, rs, mat, 4 if cube else 5, cube))
    return out


def back(th, z):
    p = TORSO.at(th, z, .012)
    return p, norm((p - np.array([0, .02, z])) * [1, 1, .2])


def crust(rig):
    """体に付いている分: 左肩の塩の薄い殻、貝、右肩と背の海藻。"""
    sh = rig["LeftUpperArm"].head
    w = {"UpperChest": .45, "LeftShoulder": .55}
    lumps = [dome(p, d, r, r * .5, "salt", 6, 2, name="salt") for p, d, r in (
        (sh + [-.020, .030, .038], [.3, .5, 1], .036), (sh + [-.075, .060, .030], [0, .7, 1], .044), (sh + [.018, .012, .022], [.8, .2, 1], .030), (back(140, 1.33)[0], back(140, 1.33)[1], .042))]
    out = [join(lumps + cluster(back, (140, 1.35), (32, .07), 9, .065, 3, [.2, .6, .6]), "salt").weight(w)]
    shells = [(back(t, z)[0], back(t, z)[1], r) for t, z, r in ((118, 1.27, .017), (133, 1.235, .013), (150, 1.27, .015), (108, 1.22, .011), (160, 1.21, .012), (165, 1.33, .014))]
    out.append(join([barnacle(*s) for s in shells], "shell").weight(trunk))
    for pts, r, wt in (([back(228, 1.10)[0], back(222, 1.20)[0], back(226, 1.32)[0], (-.095, .030, 1.432), (-.088, -.055, 1.395), TORSO.at(-34, 1.28, .026), TORSO.at(-30, 1.17, .030), TORSO.at(-36, 1.06, .040)], .0040, trunk),
                       ([(.034, .040, 1.706), (.050, -.012, 1.706), (.066, -.068, 1.676), (.064, -.098, 1.620), (.056, -.106, 1.550), (.060, -.112, 1.480), (.052, -.116, 1.415)], .0032, {"Head": 1})):
        path = B.pchip(np.arange(len(pts)), np.array(pts, float), lin(0, len(pts) - 1, 10))
        path[2:, 0] += .009 * np.sin(np.arange(8) * 1.9)
        up = norm(path - np.array([0, .01, 0]) * 1 - path * [0, 0, 1])
        out.append(tube(path, r * np.interp(np.arange(10), [0, 2, 7, 9], [.7, 1.2, 1.1, .4]), "kelp", 4, 4.6, up=up, name="kelp").weight(wt))
    return out


def salt_growth(rig):
    """部品 Salt: 左肩から背、首の横まで育った大きな塩。猫背で上を向くよう、基準姿勢では後ろへ傾けて生やす。"""
    sh, up = rig["LeftUpperArm"].head, norm([.30, .75, .80])
    spine = {"UpperChest": .62, "LeftShoulder": .38}

    def top(u, v):
        return sh + np.array([-.055 + u, .045 + v, .035 - .3 * abs(u)]), norm([u * 5, v * 3 + .3, 1])
    lumps = [dome(p, d, r, r * .75, "salt", 6, 2, name="salt") for p, d, r in ((sh + [-.055, .055, .025], [.1, .7, 1], .068), (back(150, 1.36)[0], [.2, 1, .5], .062), (back(172, 1.30)[0], [0, 1, .3], .060), (sh + [.030, .020, .010], [1, .3, .8], .045))]
    a = join(lumps + cluster(top, (0, 0), (.080, .080), 18, .200, 21, up, cubes=.12) + cluster(back, (158, 1.34), (32, .10), 15, .140, 5, [.1, .9, .5], cubes=.25), "salt").weight(spine)
    ax = rig["LeftUpperArm"].dir

    def arm(u, v):
        d = norm(ortho(UP, ax) * np.cos(v) + np.cross(ax, ortho(UP, ax)) * np.sin(v))
        return sh + ax * u + d * .045, d
    b = join(cluster(arm, (.10, 0), (.07, .9), 6, .080, 8, [.4, .2, .6]), "salt").weight("LeftUpperArm")

    def temple(u, v):
        d = norm([1, .35 + u, .5 + v])
        return np.array([0, .005, 1.640]) + d * [.080, .100, .085], d
    c = join(cluster(temple, (.2, .1), (.9, .7), 8, .085, 13, [.5, .5, .7]), "salt").weight("Head")
    return [a, b, c]


# ---------------------------------------------------------------- 付け外しする服と道具
def drape(V, z_head=(1.47, 1.54), arm=.80):
    """頭から肩へかかる布の重み。肩の外側は上腕に付いていく。"""
    x, z = np.abs(V[:, 0]), V[:, 2]
    k = smoothstep(*z_head, z)
    s = arm * smoothstep(.09, .24, x) * (1 - k) * smoothstep(1.47, 1.40, z)
    n = .4 * smoothstep(1.40, 1.46, z) * (1 - k - s)
    c = smoothstep(1.32, 1.20, z) * .5 * (1 - k - s - n)
    return {"Head": k, "Neck": n, "Chest": c, "UpperChest": 1 - k - s - n - c, "LeftUpperArm": np.where(V[:, 0] > 0, s, 0), "RightUpperArm": np.where(V[:, 0] <= 0, s, 0)}


def hood():
    """部品 Hood: 先の垂れた漁師の頭巾と、肩を覆う短い掛け布。"""
    c = np.array([(0, -.098, 1.606), (0, -.090, 1.610), (0, -.030, 1.622), (0, .050, 1.630), (0, .122, 1.618), (.010, .190, 1.572), (.026, .236, 1.498), (.044, .254, 1.410), (.050, .250, 1.315)])
    rx = np.array([.088, .097, .107, .106, .080, .046, .031, .022, .006])
    rz = np.array([.120, .130, .140, .132, .092, .048, .027, .019, .006])
    tan = norm(np.gradient(c, axis=0))
    tan[0] = tan[1] = norm([0, 1, .10])
    a = np.arange(16) * 2 * np.pi / 16
    n = ortho(UP, tan)
    A, I = np.meshgrid(a, np.arange(9))
    k = 1 + .05 * np.sin(A * 3 + I * 1.1) * (I > 1) + .06 * noise2(np.cos(A) * 2 + I * .7, np.sin(A) * 2, 4)
    P = c[:, None] + n[:, None] * (np.cos(A) * rz[:, None] * k)[..., None] + LEFT * (np.sin(A) * rx[:, None] * k)[..., None]
    P[:2, :, 1] -= (.020 * np.clip(np.cos(a), 0, 1))[None]           # 額の上のひさし
    h = thick(P, .006, "folk_hood", True, rim=.003, flip=B._grid_flip(P), name="hood").weight("Head")
    L = Loft([(i, z, x, f, b, -.004, 2.1) for i, (z, x, f, b) in enumerate([(1.512, .078, .084, .086), (1.480, .100, .098, .104), (1.440, .172, .112, .160), (1.388, .250, .128, .196), (1.318, .326, .142, .212)])])
    ths = np.arange(20) * 18.0
    H, T = np.meshgrid(wrap(ths), np.arange(5.0))
    P = L.at(H, T, .010 * B.pleat(H / 40 + .4 * noise2(H / 50, T, 3), .8) * (T / 4) + .004)
    P[-1, :, 2] -= .035 * noise2(ths / 23, .2, 9) + .018
    cape = thick(P, .005, "folk_hood", True, flip=B._grid_flip(P), name="capelet").weight(drape)
    return [h.tint(wet=.35), cape.tint(wet=lambda V: np.clip((1.52 - V[:, 2]) / .26, 0, 1))]


def creel():
    """部品 Creel: 右の腰の後ろに提げた魚籠と、左肩へ渡る紐。"""
    c, ax = np.array([-.158, .150, .905]), norm([-.10, .16, 1])
    out_dir = norm([-.62, .78, 0])
    L = Loft([(i, h, x, d, d * .8, 0, 2.5) for i, (h, x, d) in enumerate([(-.118, .0, .0), (-.115, .072, .048), (-.070, .096, .068), (-.010, .100, .072), (.040, .086, .060), (.066, .070, .048), (.074, .076, .053), (.084, .076, .053), (.096, .050, .034), (.102, 0, 0)])], c, ax, out_dir)
    P = grid_at(L, np.arange(12) * 30.0, np.arange(10))
    b = sheet(P, "wicker", True, flip=B._grid_flip(P), name="creel").weight({"Hips": .85, "Spine": .15}).tint(wet=.6)
    rim = grid_at(L, np.linspace(0, 360, 13), [6.5], .004)[0]
    parts = [b, tube(rim, .006, "folk_rope", 4, caps=False, up=ax, name="creel").weight({"Hips": .85, "Spine": .15})]
    pts = [c + ax * .075 + [-.03, -.03, 0], TORSO.at(-112, 1.10, .036), TORSO.at(-140, 1.20, .036), TORSO.at(-172, 1.30, .040), TORSO.at(150, 1.385, .036), (.098, .012, 1.442), TORSO.at(40, 1.37, .032), TORSO.at(12, 1.27, .030), TORSO.at(-28, 1.17, .032), TORSO.at(-64, 1.07, .036), c + ax * .075 + [-.02, -.09, .02]]
    path = B.pchip(np.arange(len(pts)), np.array([np.asarray(p, float) for p in pts]), lin(0, len(pts) - 1, 18))
    up = norm((path - np.array([0, .01, 0])) * [1, 1, 0] + UP * .6 * bump(path[:, 2:], 1.44, .04))
    parts.append(tube(path, .0045, "folk_boot", 4, 3.6, up=up, name="strap").weight(trunk))
    for i, (x, l) in enumerate(((-.022, .125), (.024, .095))):      # 籠からはみ出した海藻
        q = L.at(60 + 50 * i, 7, .006)
        parts.append(tube([q + UP * .01, q + out_dir * .022 - UP * .02, q + out_dir * .026 - UP * l * .6, q + out_dir * .016 - UP * l], [.003, .004, .004, .001], "kelp", 4, 4.0, up=out_dir, name="kelp").weight("Hips"))
    return parts


def shawl():
    """部品 Shawl: 頭からかぶった大きな肩掛け。前で合わせ、丸く広い輪郭になる。"""
    prof = [(1.758, 0, 0, 0), (1.752, .036, .042, .046), (1.728, .070, .086, .088), (1.682, .094, .118, .116), (1.622, .103, .120, .124), (1.552, .105, .114, .122), (1.490, .118, .108, .128), (1.436, .182, .118, .170), (1.378, .284, .144, .212), (1.290, .380, .164, .232), (1.185, .452, .176, .240)]
    L = Loft([(i, z, x, f, b, .002, 2.05) for i, (z, x, f, b) in enumerate(prof)])
    gap = np.array([0, 0, 0, 30, 45, 44, 32, 15, 7, 12, 30.])
    q, T = np.meshgrid(np.linspace(0, 1, 21), np.arange(11.0))
    H = gap[:, None] + (360 - 2 * gap[:, None]) * q
    f = .012 * B.pleat(q * 9 + .5 * noise2(q * 5, T * .5, 6), .8) * smoothstep(4, 10, T) + .006 * noise2(q * 9, T, 7) * (T > 1) + .012 * bump(T, 3, 1.0) * (np.abs(wrap(H)) < 50)
    P = L.at(H, T, f)
    P[-1, :, 2] -= .060 * np.abs(noise2(q[0] * 11, .3, 4)) + .07 * bump(q[0], .5, .18)
    P[-2, :, 2] -= .03 * bump(q[0], .5, .18)
    p = thick(P, .006, "folk_shawl", rim=.002, ref=[0, 0, 1.4], name="shawl").weight(drape).tint(wet=lambda V: np.clip((1.62 - V[:, 2]) / .50, 0, 1))
    pin = L.at(3, 7.2, .012)
    return [p, join([barnacle(pin, [0, -1, .2], .020, .6)], "shell").weight({"UpperChest": .7, "Neck": .3})]


def skirt(rig):
    """部品 Skirt: 町の女の長い裾。服の裾と同じ骨で揺れる。"""
    kw = dict(amp=.014, inner="strip", wet=False, ragged=.13, name="skirt", strip=.3)
    sv = [0, .325, .65]
    f = B.panel(rig, "folk_skirt", -84, 74, TORSO, 1.005, .420, ["SkirtFR_", "SkirtFL_"], [-26, 26], [0, .40, .80], .090, 4, 13, 10, off=.032, seed=21, **kw)
    b = B.panel(rig, "folk_skirt", 66, 284, TORSO, 1.005, .230, ["SkirtBL_", "SkirtBR_"], [146, 214], sv, .100, 5, 15, 10, off=.042, seed=33, **kw)
    return [f.tint(wet=soak(1.0, .30, .30)), b.tint(wet=soak(1.0, .30, .30))]


def build_parts():
    rig = Rig(BUILD)
    body = torso() + head(rig) + hem(rig) + limbs(rig) + crust(rig)
    return rig, {"Body": body, "Hood": hood(), "Creel": creel(), "Salt": salt_growth(rig), "Shawl": shawl(), "Skirt": skirt(rig)}
