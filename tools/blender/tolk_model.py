"""鋳掛けのトルクの形。鍋でも剣でも直す男: 太い腕と短い足の四角い体、のぞき窓が 1 本の手作りの鉄の面、焦げた革の長い前掛け、腰に小鐘が五つ。
生きている人なので、濡れも塩も付かない。煤と焦げと、手入れの跡だけがある。

付け外しする部品: Tongs = 左手のやっとこ、Anvil = 船の錨を切った金床。面 (Mask) と槌 (Hammer) は、焼いた後に体へ混ぜる。
"""
from functools import partial
import numpy as np
from kov.mathx import norm, ortho, pchip, smoothstep, bump, noise2, UP, FRONT, LEFT
from kov.mesh import Loft, join, sheet, thick, tube, revolve, dome, box, mirror, grid_at, lin, by_joints
from kov import body as B
from kov.materials import cloth, leather, metal, wood
from kov.rig import Build, Rig
from risen_soldier_model import chip, held

thick = partial(thick, strip=.3)
# 主人公より低く (面の頂で約 1.62 m)、足が短く、肩と腕と手が大きい
BUILD = Build(thigh=.330, shin=.312, ankle=.092, foot=.122, toe=.074, hip_w=.112, pelvis=.10, spine=.120, chest=.135, upper=.165, neck=.052, head=.255,
              shoulder_w=.222, arm=.288, forearm=.258, hand=.106)
_R = Rig(BUILD)
HIP, NECK = _R["Hips"].head[2], _R["Neck"].head[2]          
ANVIL = (.02, -.640, .700)                                  # 金床の上面の真ん中 (体の中心から見た x, y と、床からの高さ)


# ---------------------------------------------------------------- 素材
def patina(g, base, bright, dark, rust, rough=.55):
    """叩き出した鉄。槌の跡が並び、縁だけが手ずれで光る。"""
    n1, n2 = g.noise(6, 4), g.noise(44, 3)
    dent = g.noise(26, 1, .3)
    c = g.mix(dark, base, (n1 * .7 + dent * .5 - (1.0 - g.ao) * .8).step(.25, .75))
    c = g.mix(c, rust, ((n1 - .5) * 1.6 + (n2 - .5) * .9 + (1.0 - g.ao) * .9).step(.30, .75) * .55)
    worn = ((g.edge.step(.006, .001) * .8 + g.convex) * n2.step(.30, .55)).clamp()
    c = g.mix(c, bright, worn * .8)
    g.finish(c, (rough + (n2 - .5) * .25 - worn * .12).clamp(), (n1 * 0.0 + .78 - worn * 0.0).clamp(), dent * .0042 + n2 * .0003)


def scorched(g, dark, light, char=(.006, .005, .005), rough=.68):
    """火の粉で焦げた厚い革。点々と黒い穴の跡があり、手を拭く所が擦れて明るい。wet の値を煤の量として使う。"""
    n1, n2, n3 = g.noise(7, 5), g.noise(95, 3), g.noise(34, 2, .4)
    c = g.mix(dark, light, (n1 * .9 + n2 * .3 + (g.wear - .5) * .8 - (1.0 - g.ao) * .7).step(.35, .95))
    spark = n3.step(.665, .70)
    soot = (g.wet + (n1 - .5) * .9).step(.35, .95)
    c = g.mix(c, char, (soot * .82 + spark * .9).clamp())
    worn = (g.edge.step(.008, .001) * .8 + g.convex * .6) * n2.step(.35, .6)
    c = g.mix(c, tuple(x * 1.9 + .015 for x in light), worn.clamp() * .65)
    st = g.edge.step(.010, .0112) * g.edge.step(.0145, .0134) * g.wave(g.u + g.v, .014).step(.35, .55)
    c = g.mix(c, (.21, .18, .14), st * .75)
    g.finish(c, (rough + (n2 - .5) * .3 + soot * .15).clamp(), n1 * 0.0, n2 * .0009 + g.noise(20, 3) * .0030 - spark * .0016 + st * .0010)


BELL = dict(base=(.150, .112, .058), bright=(.32, .265, .165), dark=(.045, .034, .021), verdigris=(.070, .110, .092), rough=.45, verd=.55)
EXTRA = {
    "tolk_mask": (patina, dict(base=(.060, .062, .064), bright=(.34, .34, .33), dark=(.016, .017, .018), rust=(.070, .040, .026))),
    "tolk_iron": (patina, dict(base=(.044, .046, .049), bright=(.36, .36, .35), dark=(.012, .013, .014), rust=(.050, .030, .021), rough=.50)),
    "tolk_apron": (scorched, dict(dark=(.020, .0145, .0115), light=(.080, .060, .047))),
    "tolk_strap": (leather, dict(dark=(.026, .018, .013), light=(.090, .062, .043))),
    "tolk_shirt": (cloth, dict(dark=(.058, .052, .045), light=(.180, .165, .145), rough=.98, wet_dark=.35)),
    "tolk_trousers": (cloth, dict(dark=(.017, .016, .016), light=(.072, .067, .062), rough=.98, wet_dark=.6)),
    "tolk_boot": (leather, dict(dark=(.018, .014, .011), light=(.070, .054, .042), stitch=False, rough=.62)),
    "tolk_skin": (leather, dict(dark=(.098, .068, .052), light=(.262, .188, .146), stitch=False, rough=.60)),
    "tolk_wrap": (cloth, dict(dark=(.085, .076, .064), light=(.250, .228, .195), rough=.98, wet_dark=.4)),
    "tolk_beard": (wood, dict(dark=(.030, .027, .024), light=(.300, .280, .252), rough=.9, crack=1.0, fine=1.7)),
    "tolk_bell": (metal, BELL),
    "tolk_bell_b": (metal, dict(BELL, base=(.112, .092, .056), verdigris=(.082, .140, .118), verd=.95)),
    "tolk_solder": (metal, dict(base=(.230, .225, .210), bright=(.55, .54, .51), dark=(.080, .078, .074), rough=.42, groove=False)),
    "tolk_haft": (wood, dict(dark=(.055, .040, .028), light=(.215, .162, .112), rough=.55, crack=.3, fine=1.6)),
    "tolk_block": (wood, dict(dark=(.030, .026, .022), light=(.135, .118, .098), rough=.85)),
}
MATERIALS = [*EXTRA, "void"]
FUSE = ["Mask", "Hammer"]
LOOKS = {"forge": ("a", ["Tongs", "Anvil"]), "talk": ("a", [])}


def wrap(a):
    return (np.asarray(a, float) + 180) % 360 - 180


# ---------------------------------------------------------------- 胴 (樽のように厚い)
Z = lambda f: HIP + (NECK - HIP) * f                        # 腰の関節 (0) から首の付け根 (1) までの高さ
TORSO = Loft([(z, z, x, f, b, dy, e) for z, x, f, b, dy, e in [
    (Z(-.16), .172, .128, .140, 0, 2.4), (Z(.02), .174, .142, .136, 0, 2.4), (Z(.20), .170, .156, .126, 0, 2.4), (Z(.38), .176, .160, .132, 0, 2.4), (Z(.58), .192, .152, .148, 0, 2.5),
    (Z(.76), .214, .138, .160, .004, 2.7), (Z(.87), .190, .108, .144, .006, 2.4), (Z(.955), .130, .086, .108, .006, 2.2), (Z(1.05), .078, .074, .078, .004, 2.0)]])


def trunk(V):
    W, rest = {}, np.ones(len(V))
    for n, j in (("Hips", "Spine"), ("Spine", "Chest"), ("Chest", "UpperChest"), ("UpperChest", None)):
        k = 0 if j is None else smoothstep(_R[j].head[2] - .05, _R[j].head[2] + .05, V[:, 2])
        W[n], rest = rest * (1 - k), rest * k
    return W


def torso():
    ths = np.arange(22) * 360 / 22
    ts = np.array([Z(f) for f in (-.10, .0, .10, .18, .28, .38, .48, .58, .68, .77, .85, .92, .98, 1.04)])
    H, T = np.meshgrid(wrap(ths), ts)
    f = .010 * np.sin(T * 52 + 1.5 * np.sin(np.radians(H)) + 2 * noise2(H / 60, T * 4, 5)) * (.5 + bump(T, Z(.25), .10)) + .006 * noise2(H / 30, T * 9, 3)
    P = TORSO.at(H, T, f - .03 * smoothstep(Z(0), Z(-.1), T))
    out = [sheet(P, "tolk_shirt", True, flip=B._grid_flip(P), name="shirt").weight(trunk).tint(wet=lambda V: np.clip(.25 + .4 * (V[:, 1] < 0), 0, 1))]
    # 幅の広い腰帯と、道具を差す革の輪
    P = grid_at(TORSO, np.arange(20) * 18.0, [Z(.155), Z(.145), Z(.045), Z(.035)], np.array([.020, .030, .032, .022])[:, None])
    out.append(sheet(P, "tolk_strap", True, flip=B._grid_flip(P), name="belt").weight({"Hips": .75, "Spine": .25}))
    ts = np.array([Z(.12), Z(.04), Z(-.06), Z(-.16), Z(-.26), Z(-.32)])
    H, T = np.meshgrid(wrap(ths), ts)
    P = TORSO.at(H, T, np.array([.010, .012, .014, .016, .006, -.045])[:, None] + .006 * noise2(H / 30, T * 9, 6))
    leg = lambda V: (lambda k, l: {"Hips": 1 - k, "LeftUpperLeg": k * l, "RightUpperLeg": k * (1 - l)})(.55 * smoothstep(Z(-.02), Z(-.30), V[:, 2]), smoothstep(-.08, .08, V[:, 0]))
    out.append(sheet(P, "tolk_trousers", True, flip=B._grid_flip(P), name="seat").weight(leg).tint(wet=.4))
    return out


# ---------------------------------------------------------------- 前掛け
APRON = Loft([(z, z, x, f, b, 0, 2.5) for z, x, f, b in [(.20, .235, .215, .20), (.45, .225, .205, .19), (Z(-.10), .205, .180, .168), (Z(.10), .200, .178, .158), (Z(.38), .200, .180, .150), (Z(.62), .205, .166, .160), (Z(.84), .185, .128, .150)]])


def apron(rig):
    """胸から脛までの、1 枚の革の前掛け。腰から下は左右 2 列の揺れ骨で動き、腿の上に載る。真ん中に、歩けるように割れ目がある。"""
    ph = dict(stiff=11.0, damp=7.5, grav=11.0, r=.03, inertia=.15, limit=95, fold=70, lap=1)
    top = Z(.02)
    for n, th in (("SkirtFL_", 27), ("SkirtFR_", -27)):
        d = np.array([np.sin(th * B.DEG), -np.cos(th * B.DEG), 0])
        p0 = APRON.at(th, top, .004)
        rig.add_chain(n, "Hips", [p0, APRON.at(th, .515, .012), APRON.at(th, .225, .018)], z=d, **ph)
    rows = np.array([Z(.86), Z(.80), Z(.70), Z(.58), Z(.44), Z(.30), Z(.17), Z(.06), Z(-.05), .66, .58, .50, .42, .34, .27, .225])
    wide = np.interp(rows, [.225, .55, Z(.02), Z(.22), Z(.50), Z(.86)], [66, 70, 74, 68, 46, 33])
    U, R = np.meshgrid(lin(-1, 1, 19), rows)
    H = U * wide[:, None]
    low = smoothstep(Z(0), .30, R)
    f = .012 + .013 * np.cos(U * 7.5 + .6 * noise2(U * 2, R * 3, 4)) * low + .006 * noise2(U * 4, R * 9, 2) + .012 * bump(R, Z(.30), .10) * (1 - U**2)
    f = f - .012 * np.exp(-(U / .09)**2) * smoothstep(.62, .40, R)                       # 割れ目へ落ちる折り
    P = APRON.at(H, R, f)
    P[-1, :, 2] += .012 * noise2(U[-1] * 6, .3, 5) + .030 * bump(U[-1], .72, .16) + .02 * np.abs(U[-1])**3
    v = (top - R) / (top - .225)
    W = B.cloth_weights([-.36, .36], U, np.clip(v, 0, 1), ["SkirtFR_", "SkirtFL_"], rig, [0, (top - .515) / (top - .225), 1], "Hips", .10)
    up = trunk(P.reshape(-1, 3))
    k = (R > top).astype(float)
    W = {n: W.get(n, 0) * (1 - k) + (up[n].reshape(R.shape) * k if n in up else 0) for n in {**W, **up}}
    soot = lambda V: np.clip(.10 + .55 * smoothstep(.62, .22, V[:, 2]) + .35 * bump(V[:, 2], Z(.62), .10), 0, 1)
    a = thick(P, .008, "tolk_apron", rim=.003, rim_w=.012, ref=[0, .05, .8], name="apron").weight(B.by_grid(P, W)).tint(wet=soot, wear=lambda V: .5 + .6 * bump(V[:, 2], Z(-.02), .10))
    out = [a]
    # 胸の物入れ (当て革) と、そこから覗く鏨と石筆
    H, R = np.meshgrid(lin(-15, 19, 7), np.array([Z(.62), Z(.60), Z(.50), Z(.37), Z(.35)]))
    out.append(thick(APRON.at(H, R, .028 + .006 * (R < Z(.55))), .005, "tolk_strap", rim=.002, ref=[0, .05, .9], name="pocket").weight(trunk))
    for th, h, r, m in ((-8, .050, .0062, "tolk_iron"), (0, .036, .0075, "tolk_haft"), (9, .058, .0055, "tolk_iron")):
        p = APRON.at(th, Z(.57), .026)
        out.append(tube([p, p + UP * h * .8 + FRONT * .004, p + UP * h + FRONT * .005], [r, r, r * 1.25], m, 5, up=FRONT, name="chisel").weight({"Chest": .5, "UpperChest": .5}))
    # 首に掛ける紐と、背で結ぶ紐
    for s in (1, -1):
        e = APRON.at(29 * s, Z(.835), .020)
        pts = np.array([e, TORSO.at(38 * s, Z(.905), .020), [.100 * s, .012, Z(.985)], [.070 * s, .092, Z(.975)], [0, .108, Z(.955)]])
        out.append(tube(pchip(np.arange(5), pts, lin(0, 4, 10)), .0055, "tolk_strap", 4, 3.4, up=norm(pchip(np.arange(5), np.array([[.2 * s, -1, .5], [.3 * s, -.4, 1], [.4 * s, .1, 1], [.3 * s, .8, .6], [0, 1, .4]]), lin(0, 4, 10))), caps=False, name="strap").weight(trunk))
        q = np.array([APRON.at(66 * s, Z(.21), .016), TORSO.at(100 * s, Z(.21), .016), TORSO.at(140 * s, Z(.22), .018), TORSO.at(178 * s, Z(.225), .022)])
        out.append(tube(q, .0045, "tolk_strap", 4, 3.0, up=norm(q * [1, 1, 0]), caps=False, name="strap").weight(trunk))
    k = TORSO.at(180, Z(.225), .030)
    out.append(join([box(k, LEFT, UP, [0, 1, 0], (.034, .026, .020), "tolk_strap", .3)] + [tube([k, k + [s * .030, .012, -.045], k + [s * .024, .010, -.115]], [.0045, .0045, .0035], "tolk_strap", 4, 2.6, up=[0, 1, 0]) for s in (1, -1)], "knot").weight({"Spine": .8, "Hips": .2}))
    return out


# ---------------------------------------------------------------- 腕と足
def limbs(rig):
    ua, la, h = rig["LeftUpperArm"], rig["LeftLowerArm"], rig["LeftHand"].head
    sh, el = ua.head, la.head
    base = B.arm_weights(rig)

    def w(V):
        W = base(V)
        k = smoothstep(-.06, .06, (V - sh) @ ua.dir)
        W["LeftShoulder"], W["LeftUpperArm"] = (1 - k) * W["LeftUpperArm"], W["LeftUpperArm"] * k
        return W
    path = [sh - ua.dir * .070, el, h]
    mid = (ua.length + .070) / (ua.length + .070 + la.length)
    # 素肌の太い腕。力こぶと、手首へ細くなる前腕
    keys = [(.20, .070, .070, .068), (.34, .073, .080, .068), (.46, .062, .066, .060), (mid, .056, .054, .058), (mid + .09, .067, .064, .061), (mid + .18, .064, .060, .057), (.90, .044, .040, .039), (1, .038, .033, .032)]
    P = B.limb_grid(path, keys, [.24, .32, .40, .48, mid - .02, mid + .04, mid + .10, mid + .17, mid + .25, .92, 1], 11, bend=.03)
    arm = sheet(P, "tolk_skin", True, flip=B._grid_flip(P), name="arm").weight(w)
    # 肘の上までまくり上げた袖
    keys = [(0, .0, .0, .0), (.022, .036, .040, .042), (.06, .062, .066, .070), (.15, .080, .083, .088), (.30, .083, .086, .082), (.385, .082, .085, .080), (.40, .090, .093, .088), (.44, .092, .095, .090), (.475, .088, .091, .086), (.48, .074, .077, .072)]
    P = B.limb_grid(path, keys, [0, .022, .06, .11, .17, .24, .31, .385, .40, .435, .47, .485], 12, disp=lambda t, a: B.wrinkles(.009, [(.32, .08), (.08, .08)], 3)(t, a) * smoothstep(.40, .34, t))
    slv = sheet(P, "tolk_shirt", True, flip=B._grid_flip(P), name="sleeve").weight(w).tint(wet=.3)
    hand = B.hand(rig, "tolk_skin", finger_r=.0124, detail=0)
    # 膝でたるみ、長靴へ押し込んだズボン
    hp, legw = rig["LeftUpperLeg"].head, B.leg_weights(rig)

    def lw(V):
        W = legw(V)
        k = smoothstep(-.06, .06, (V - hp) @ rig["LeftUpperLeg"].dir)
        W["Hips"], W["LeftUpperLeg"] = (1 - k) * W["LeftUpperLeg"], W["LeftUpperLeg"] * k
        return W
    keys = [(0, .112, .112, .124), (.16, .114, .114, .126), (.40, .104, .106, .108), (.54, .098, .100, .098), (.66, .094, .088, .104), (.74, .090, .084, .100), (.80, .062, .058, .066), (.86, .050, .050, .054)]
    P = B.limb_grid([hp + UP * .05, rig["LeftLowerLeg"].head, rig["LeftFoot"].head], keys, [0, .08, .17, .26, .34, .42, .49, .55, .61, .67, .72, .76, .80, .85], 12, disp=B.wrinkles(.014, [(.52, .10), (.70, .06), (.12, .1)], 5, 11))
    leg = [sheet(P, "tolk_trousers", True, flip=B._grid_flip(P), name="trousers").weight(lw).tint(wet=.4), B.boot(rig, "tolk_boot", "tolk_trousers", top=.235, width=1.34, nu=10, rows=10, cap=True)]
    left, right = [arm, slv, hand] + leg, [mirror(p) for p in [arm, slv, hand] + leg]
    # 左の前腕: 火傷よけの巻き布。右の手首: 革の当て
    wr = [(0, la.length * .30, .071, .068, .065), (.5, la.length * .62, .061, .057, .054), (1, la.length * .93, .044, .040, .039)]
    L = Loft(wr, el, la.dir, FRONT)
    t = lin(0, 1, 11)
    P = grid_at(L, np.arange(11) * 360 / 11, t, (.0035 + .0035 * (np.arange(11) % 2))[:, None])
    P += la.dir * (.010 * np.sin(np.arange(11) * 2 * np.pi / 11 + 1))[None, :, None]
    left.append(thick(P, .003, "tolk_wrap", True, flip=B._grid_flip(P), name="wrap").weight("LeftLowerArm").tint(wet=.35))
    P = grid_at(Loft([(0, la.length * .66, .054, .050, .048), (1, la.length * .95, .043, .039, .038)], el, la.dir, FRONT), np.arange(11) * 360 / 11, [0, .1, .9, 1], np.array([.003, .008, .008, .003])[:, None])
    right.append(mirror(sheet(P, "tolk_strap", True, flip=B._grid_flip(P), name="bracer").weight("LeftLowerArm")))
    return left + right


# ---------------------------------------------------------------- 面と頭
def mask(rig):
    """鍋の底を叩き出して作った面。のぞき窓は横に 1 本だけ。下から、ひげが前掛けへ垂れる。頭は煤けた布で包む。"""
    h = rig["Head"].head
    F = Loft([(i, z, x, f, b, .004, 2.7) for i, (z, x, f, b) in enumerate([(-.012, .070, .098, .05), (.010, .088, .116, .06), (.060, .102, .128, .06), (.120, .108, .132, .06), (.180, .106, .130, .06), (.228, .092, .114, .05), (.250, .074, .092, .05)])], h, UP, FRONT)
    ths = np.array([-104, -92, -74, -58, -44, -30, -14, 0, 14, 30, 44, 58, 74, 92, 104.])
    ts = np.array([0, .35, 1, 1.9, 2.72, 3.06, 3.7, 4.4, 5.2, 6])
    H, T = np.meshgrid(ths, ts)
    ridge = .010 * bump(H, 0, 9) * smoothstep(5.6, 3.4, T) + .007 * bump(T, 3.42, .22) * (np.abs(H) < 80)
    P = F.at(H, T, .004 + ridge)
    holes = np.zeros((len(ts) - 1, len(ths) - 1), bool)
    holes[4, 2:12] = True
    ref = h + [0, .03, .12]
    out = [thick(P, .007, "tolk_mask", rim=.004, rim_w=.012, ref=ref, holes=holes, name="mask")]
    void = F.at(*np.meshgrid(lin(-84, 84, 9), np.array([2.3, 3.5])), -.012)
    out.append(sheet(void, "void", ref=ref, name="void"))
    # 継いだ板と鋲: 左の頬に 1 枚、継ぎ当て
    a, b = np.meshgrid(lin(36, 78, 5), lin(.75, 2.35, 4))
    out.append(thick(F.at(a + 4 * (b - 1.5), b, .009), .004, "tolk_iron", rim=.002, ref=ref, name="mend"))
    for th, t, r in ((38, .95, .0062), (70, .85, .0062), (76, 2.15, .0062), (46, 2.2, .0062), (-88, .8, .0075), (-88, 4.4, .0075), (88, 4.4, .0075), (-60, 5.3, .0075), (60, 5.3, .0075), (-22, 5.4, .0075), (22, 5.4, .0075)):
        p = F.at(th, t, .011 if 36 < th < 80 and t < 3 else .005)
        out.append(dome(p, norm((p - ref) * [1, 1, .4]), r, r * .8, "tolk_iron", 5, 2, name="rivet"))
    # 頭を包む布と、面を留める革帯
    S = Loft([(i, z, x, f, b, .008, 2.1) for i, (z, x, f, b) in enumerate([(-.040, .076, .066, .078), (.0, .086, .070, .094), (.060, .098, .084, .110), (.130, .102, .096, .114), (.195, .094, .094, .104), (.240, .068, .070, .076), (.258, .032, .034, .036), (.262, 0, 0, 0)])], h, UP, FRONT)
    H, T = np.meshgrid(wrap(np.arange(18) * 20.0), np.array([0, .6, 1.3, 2, 2.7, 3.4, 4.1, 4.8, 5.4, 6, 7]))
    P = S.at(H, T, .005 * np.sin(T * 4 + np.radians(H) * 2) * (T < 5))
    out.append(sheet(P, "tolk_wrap", True, flip=B._grid_flip(P), name="kerchief").tint(wet=.45))
    for t0 in (2.0, 4.15):
        P = S.at(*np.meshgrid(lin(84, 276, 13), np.array([t0, t0 + .06, t0 + .30, t0 + .36])), np.array([.003, .010, .010, .003])[:, None])
        out.append(sheet(P, "tolk_strap", ref=h + [0, 0, .1], name="strap"))
    k = S.at(180, 1.1, .012)
    out.append(join([dome(k, [0, 1, .1], .024, .018, "tolk_wrap", 7, 2)] + [tube([k, k + [s * .022, .022, -.040], k + [s * .034, .016, -.105]], [.008, .012, .009], "tolk_wrap", 4, 2.2, up=[0, 1, .2]) for s in (1, -1)], "tails"))
    out = [p.weight("Head") for p in out]
    # ひげ: 面の下から出て、胸の前で 1 つに括る (揺れる)
    z0 = h + [0, -.074, -.004]
    q = [z0, z0 + [0, -.034, -.085], z0 + [0, -.036, -.180]]
    rig.add_chain("Beard_", "Head", q, stiff=16.0, damp=8.0, grav=7.0, r=.02, inertia=.2, limit=80, fold=45, follow=.7)
    U, V = np.meshgrid(np.arange(12) * 30.0, lin(0, 1, 9))
    hw = np.interp(V, [0, .18, .45, .66, .74, .84, 1], [.066, .074, .058, .034, .026, .030, .008])
    hd = np.interp(V, [0, .18, .45, .66, .74, .84, 1], [.026, .034, .036, .026, .021, .024, .006])
    lock = 1 + .13 * np.cos(np.radians(U) * 6 + V * 3)
    cy, cz = np.interp(V, [0, .47, 1], [p[1] for p in q]), np.interp(V, [0, .47, 1], [p[2] + .02 for p in q])
    P = np.stack([np.sin(np.radians(U)) * hw * lock, cy - np.cos(np.radians(U)) * hd * lock, cz - .02 * V], -1)
    bw = lambda V: (lambda a, b: {"Head": 1 - a, "Beard_1": a * (1 - b), "Beard_2": a * b})(smoothstep(z0[2] + .005, z0[2] - .045, V[:, 2]), smoothstep(q[1][2] + .03, q[1][2] - .03, V[:, 2]))
    out.append(sheet(P, "tolk_beard", True, flip=B._grid_flip(P), name="beard").weight(bw))
    out.append(tube([q[2] + [0, .002, .068], q[2] + [0, .002, .054]], .030, "tolk_strap", 8, .9, up=FRONT, caps=False, name="tie").weight("Beard_2"))
    return out


# ---------------------------------------------------------------- 腰の小鐘と道具
def bells(rig):
    """預かった小鐘が五つ。大きさも割れ方も違い、どれも直してある (白い継ぎ目)。右の腰の輪から、別々に揺れる。"""
    out = []
    spec = [(-96, .040, 0, "tolk_bell"), (-76, .034, .026, "tolk_bell_b"), (-114, .036, .034, "tolk_bell_b"), (-131, .032, .004, "tolk_bell"), (-147, .037, .030, "tolk_bell")]
    for i, (th, r, drop, mat) in enumerate(spec):
        p = TORSO.at(th, Z(.06), .042)
        d = norm(p * [1, 1, 0])
        k = p - UP * (.045 + drop) + d * .020
        rig.add_chain(f"Bell{i + 1}_", "Hips", [p, k - UP * r * 2.4], z=d, stiff=5.0, damp=2.2, grav=9.0, r=.018, inertia=.15, limit=50)
        b = [tube([p + UP * .012, p - UP * .010 + d * .008, k + UP * .012], .0034, "tolk_strap", 4, 2.0, up=d, name="thong")]
        b.append(revolve([(.010, 0), (.008, r * .34), (-.004, r * .52), (-r * .8, r * .66), (-r * 1.7, r * .86), (-r * 2.2, r * 1.08), (-r * 2.2, r * .92), (-r * 1.4, r * .6)], k, mat, UP, d, 10, name="bell"))
        b.append(dome(k - UP * r * 2.15, -UP, r * .26, r * .22, "tolk_iron", 5, 2, name="clapper"))
        a = np.linspace(0, 1, 5)
        side = np.cross(UP, d)
        rr = np.interp(a, [0, .35, 1], [.60, .72, 1.02]) * r
        crack = np.stack([k + d * np.cos(o) * q + side * np.sin(o) * q - UP * (r * .3 + a_ * r * 1.8) for a_, q, o in zip(a, rr, .5 * np.sin(np.arange(5) * 2.1 + i) + .4 * (i % 3 - 1))])
        b.append(tube(crack, r * .085, "tolk_solder", 4, 1.7, up=d, name="mend"))
        out.append(join(b, "bell").weight(f"Bell{i + 1}_1"))
    # 左の腰: 鑢と鋏、巻いた針金
    for th, ln, r, m in ((66, .19, .0085, "tolk_iron"), (78, .15, .0075, "tolk_iron")):
        p = TORSO.at(th, Z(.12), .040)
        d = norm(p * [1, 1, 0])
        out.append(tube([p + UP * .085, p + UP * .075, p + UP * .015, p + UP * .010, p - UP * ln * .6 + d * .012, p - UP * ln + d * .012], [.010, .0135, .0125, r, r, r * .5], m, 6, 1.4, up=d, name="file").weight({"Hips": .9, "LeftUpperLeg": .1}))
        out.append(tube([p + UP * .090, p + UP * .078, p + UP * .018], [.009, .0145, .0130], "tolk_haft", 6, 1.2, up=d, name="handle").weight({"Hips": .9, "LeftUpperLeg": .1}))
    p = TORSO.at(108, Z(.0), .046)
    d = norm(p * [1, 1, 0])
    x = np.cross(UP, d)
    a = lin(0, 2 * np.pi, 13)
    out.append(join([tube(np.stack([p + d * (.004 * k) + x * np.cos(q) * (.044 - .004 * k) + UP * (np.sin(q) * (.044 - .004 * k) - .010 * k) for q in a]), .0042, "tolk_solder", 4, caps=False, up=d) for k in range(3)], "wire").weight("Hips"))
    return out


# ---------------------------------------------------------------- 手の道具 (原点 = 握り、+Z = 先、-Y = 打つ側)
def hammer():
    """使い込んだ片手槌。打つ面は四角、反対は楔形。柄は握る所だけ黒く光る。"""
    z = np.array([-.115, -.105, -.03, .05, .16, .262])
    out = [tube(np.stack([0 * z, 0 * z, z], 1), np.array([.0125, .0165, .0150, .0142, .0125, .0130]), "tolk_haft", 7, .85, up=LEFT, name="haft").tint(wet=lambda V: np.clip(1 - np.abs(V[:, 2]) / .08, 0, 1))]
    X, Y = np.array([1., 0, 0]), np.array([0, 1., 0])
    out.append(box([0, -.052, .235], X, UP, Y, (.062, .064, .088), "tolk_iron", .22, name="head"))
    out.append(box([0, 0, .235], X, UP, Y, (.048, .050, .050), "tolk_iron", .2, name="head"))
    P = np.array([[(x, y, .235 + dz * k) for x, dz in ((.024 * w, .024), (-.024 * w, .024), (-.024 * w, -.024), (.024 * w, -.024))] for y, k, w in ((.018, 1, 1), (.055, .85, 1.12), (.088, .16, 1.2), (.090, 0, 0))])
    out.append(sheet(P, "tolk_iron", True, flip=B._grid_flip(P), name="head"))
    out.append(box([0, 0, .268], X, Y, UP, (.012, .026, .012), "tolk_solder", .2, name="wedge"))
    return out


def tongs(xs):
    """左手のやっとこ。握りは 2 本の柄、先は前を向く。骨 WeaponL は +Z = 親指の側なので、そのまま前へ伸びる。"""
    out = []
    for s in (1, -1):
        out.append(tube([[s * .012, .004, -.115], [s * .0125, 0, -.02], [s * .0115, 0, .07], [s * .004, 0, .130], [-s * .013, 0, .185], [-s * .014, 0, .235], [-s * .004, 0, .268]], [.0062, .0070, .0068, .0078, .0072, .0068, .0055], "tolk_iron", 5, 1.25, up=[0, 1, 0], name="tongs"))
    out.append(dome([0, -.006, .137], [0, -1, 0], .0100, .0075, "tolk_iron", 6, 2, name="pivot"))
    return out


# ---------------------------------------------------------------- 金床
def anvil():
    """船の錨を切って作った金床。幹の切り口が打つ面、曲がった爪が角 (つの)。下は、鉄の輪をはめた丸太。"""
    x0, y0, top = ANVIL
    c = np.array([x0, y0, 0.])
    a = np.arange(14) * 360 / 14
    L = Loft([(i, z, r, r, r, 0, 2.2) for i, (z, r) in enumerate([(0, .158), (.02, .164), (.26, .150), (.50, .146), (.525, .138), (.528, 0)])], c, UP, FRONT)
    P = grid_at(L, a, np.arange(6), .006 * noise2(a / 40, .5, 3)[None])
    out = [sheet(P, "tolk_block", True, flip=B._grid_flip(P), name="block").tint(wet=.35)]
    for z in (.10, .43):
        P = grid_at(L, a, np.array([z / .262 + 1, z / .262 + 1, z / .262 + 1.14, z / .262 + 1.14]) if z < .3 else np.array([2.70, 2.70, 2.86, 2.86]), (np.array([.002, .009, .009, .002]))[:, None] + .006 * noise2(a / 40, .5, 3)[None])
        out.append(sheet(P, "tolk_iron", True, flip=B._grid_flip(P), name="hoop"))
    X, Y = LEFT, np.array([0, 1., 0])
    out.append(box(c + [0, 0, .545], X, Y, UP, (.200, .160, .050), "tolk_iron", .2, name="foot"))
    out.append(box(c + [0, 0, .600], X, Y, UP, (.150, .110, .090), "tolk_iron", .2, name="waist"))
    out.append(box(c + [.010, 0, top - .034], X, Y, UP, (.290, .112, .068), "tolk_iron", .16, name="face").tint(wear=.9))
    pts = c + np.array([[-.125, 0, top - .036], [-.190, 0, top - .030], [-.262, 0, top - .010], [-.318, 0, top + .032], [-.345, 0, top + .078]])      # 爪。先へ反り上がる
    path = pchip(np.arange(5), pts, lin(0, 4, 9))
    out.append(tube(path, np.interp(np.arange(9), [0, 3, 5, 6.5, 8], [.040, .034, .030, .022, .004]), "tolk_iron", 8, 1.35, up=UP, name="fluke"))
    out.append(tube(np.stack([c + [.128 + .0 * q, np.cos(q) * .036, top - .040 + np.sin(q) * .036] + np.array([.028, 0, 0]) for q in lin(0, 2 * np.pi, 11)]), .0085, "tolk_iron", 5, caps=False, up=LEFT, name="shackle"))
    return [p.weight("Root") for p in out]


def build_parts():
    rig = Rig(BUILD)
    rig["Root"].deform = True
    side = float(np.sign(rig["WeaponL"].R[:, 0] @ rig.hand["Left"]["along"]))
    ap = apron(rig)
    return rig, {"Body": torso() + ap + limbs(rig) + bells(rig), "Mask": mask(rig), "Hammer": held(rig, "WeaponR", hammer()), "Tongs": held(rig, "WeaponL", tongs(side)), "Anvil": anvil()}
