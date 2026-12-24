"""塩の槍兵の形。墓所の番: 起きた死者を外へ出さない役のまま、体が塩に置き換わって形だけ残った。
細く高い体を、角ばった塩の殻と黒い鉄の板が包む。殻の継ぎ目 (首・肩・肘・手首・腰・股・膝・足首) だけに、青く光る芯が見える (素材 lancer_seam)。
頭と肩の塩は、長い年月の潮風で後ろへ流れて育った。槍は 3.04 m。穂の根元に、起きた者を押し返す返しの角が 2 本ある。

体 (Body) に、付け外しする部品を重ねて輪郭を変える: Drift = 右の肩と背から流れる大きな塩 (墓所の番)、Honor = 縦の板の前立て・立ち襟・二股の白い外套・槍の細旗 (近衛。格上)。
兜 (Helm) と槍 (Lance) は、影を焼くときだけ離し、glb では体と 1 つのメッシュになる (FUSE)。
"""
from functools import partial
import numpy as np
from kov.mathx import norm, ortho, smoothstep, bump, noise2, UP, FRONT, LEFT
from kov.mesh import Loft, join, sheet, thick, tube, revolve, box, mirror, grid_at, lin, lames, by_joints
from kov import body as B
from kov.materials import cloth, leather, metal, wood
from kov.rig import Build, Rig
from risen_folk_model import crystal, wrap
from risen_soldier_model import chip, held

thick = partial(thick, strip=.3)
BUILD = Build(thigh=.455, shin=.445, ankle=.095, foot=.125, toe=.075, hip_w=.082, pelvis=.100, spine=.125, chest=.140, upper=.165, neck=.095, head=.250,
              shoulder_w=.165, arm=.315, forearm=.290, hand=.088)
_R = Rig(BUILD)
J = {n: _R[n].head[2] for n in ("Hips", "Spine", "Chest", "UpperChest", "Neck", "Head")}      # 1.014 1.114 1.239 1.379 1.544 1.639
LANCE_TIP, LANCE_BUTT, GRIP2 = 2.02, 1.02, .60             # 右の握りから穂先・石突き・左手の握りまで (m)。全長 3.04 m = 身長 1.90 の 1.6 倍
HELD = [("WeaponR", "穂先", [(0, LANCE_TIP, 0)]), ("WeaponR", "石突き", [(0, -LANCE_BUTT, 0)])]        # check_clips.py が床への刺さりを見る点


# ---------------------------------------------------------------- 素材
def crust(g, deep, white, stain, rough=.62):
    """体の殻になった塩。奥は青く沈み、角が白く、細いひびが走る。wet は床から吸い上げた水のしみ。"""
    n1, n2 = g.noise(8, 4), g.noise(70, 3)
    crack = g.math("ABSOLUTE", g.noise(10, 3) - 0.5).step(0.026, 0.004) * g.noise(5, 2).step(0.45, 0.58)
    c = g.mix(deep, white, (g.ao * 0.62 + g.convex * 0.50 + (n1 - 0.5) * 1.15 + (n2 - 0.5) * 0.25).step(0.22, 0.88))
    c = g.mix(c, stain, (g.wet + (n1 - 0.5) * 0.7).step(0.40, 1.0) * 0.72)
    c = g.mix(c, tuple(x * 0.25 for x in deep), (crack * 0.85 + (1.0 - g.ao).step(0.45, 1.0) * 0.6).clamp())
    g.finish(c, (rough + (n2 - 0.5) * 0.4 - g.wet * 0.15).clamp(), n1 * 0.0, n2 * 0.0012 + n1 * 0.0035 - crack * 0.0024)


def seam_glow(g, edge, mid, core):
    """目地の芯。wear = 真ん中ほど 1。光る面はこの色に光の色を掛けるので、暗い縁と筋がそのまま残り、消えたときは暗い青の氷に見える。"""
    n1 = g.noise(18, 4)
    vein = g.math("ABSOLUTE", g.noise(24, 2) - 0.5).step(0.12, 0.01)
    heat = (g.wear * 0.62 + vein * 0.42 + (n1 - 0.5) * 0.70 - 0.16).clamp()
    c = g.mix(g.mix(edge, mid, heat.step(0.16, 0.66)), core, heat.step(0.60, 1.05))
    g.finish(c, n1 * 0.3 + 0.30, n1 * 0.0, n1 * 0.0030 + vein * 0.0010)


def dress(iron, shroud, wrap_):
    """色ひと組。iron は (地, 擦れ, 影, 吹いた塩)、布は (暗い色, 明るい色)。"""
    m = dict(base=iron[0], bright=iron[1], dark=iron[2], verdigris=iron[3], rough=.55, metalness=.50)
    c = lambda p, **kw: (cloth, dict(dark=p[0], light=p[1], **{**dict(wet_dark=.55, salt=.8, rough=1.0, weave=.010), **kw}))
    return {"lnc_iron": (metal, dict(m, verd=iron[4])), "lnc_iron_plain": (metal, dict(m, verd=iron[4] * .9, groove=False)), "lnc_shroud": c(shroud), "lnc_wrap": c(wrap_, salt=.4)}


EXTRA = {
    **dress(((.026, .030, .036), (.230, .250, .262), (.007, .009, .012), (.330, .370, .365), .72), ((.040, .048, .052), (.140, .162, .164)), ((.014, .017, .020), (.046, .054, .058))),
    "lnc_salt": (crust, dict(deep=(.150, .200, .215), white=(.600, .655, .635), stain=(.105, .130, .135))),
    "lnc_crystal": (crust, dict(deep=(.215, .290, .310), white=(.700, .755, .740), stain=(.300, .350, .350), rough=.40)),
    "lnc_seam": (seam_glow, dict(edge=(.005, .011, .019), mid=(.034, .105, .200), core=(.360, .600, .760))),
    "lnc_glove": (leather, dict(dark=(.012, .014, .016), light=(.046, .052, .056), stitch=False, rough=.55)),
    "lnc_strap": (leather, dict(dark=(.016, .018, .019), light=(.060, .066, .066), rough=.55, stitch=False)),
    "lnc_grip": (leather, dict(dark=(.014, .016, .018), light=(.054, .060, .062), stitch=False, wrap=.013, rough=.60)),
    "lnc_shaft": (wood, dict(dark=(.380, .420, .408), light=(.720, .775, .755), rough=.90, crack=.6, salt=.3, edge_salt=.2)),
    "lnc_tag": (wood, dict(dark=(.070, .076, .074), light=(.250, .270, .258), rough=.85, salt=.6, edge_salt=.3)),
}
COLORS = {"b": dress(((.013, .016, .020), (.330, .360, .375), (.003, .004, .006), (.240, .275, .275), .42), ((.215, .245, .242), (.560, .610, .595)), ((.018, .022, .027), (.060, .070, .078)))}
MATERIALS = [*EXTRA]
GLOW = {"lancer_seam": ["lnc_seam"]}
FUSE = ["Helm", "Lance"]
LOOKS = {"warden": ("a", ["Drift"]), "royal": ("b", ["Honor"])}


# ---------------------------------------------------------------- 殻と目地
def shell(P, mat, seed, jag=.012, ends=(1, 1), th=.007, name="shell"):
    """格子 P (行が軸に沿う筒) を、端のぎざぎざに割れた殻にする。ends は始めと終わりの割れの強さ。"""
    rs, P = np.random.RandomState(seed), P.copy()
    for row, nxt, k in ((0, 1, ends[0]), (-1, -2, ends[1])):
        P[row] += norm((P[row] - P[nxt]).mean(0)) * (jag * k * rs.uniform(-1, 1, P.shape[1]))[:, None]
    return thick(P, th, mat, True, flip=B._grid_flip(P), name=name)


def seam(P, name="seam", heat=None):
    """殻の継ぎ目に見える光る芯。端は殻の下に隠れる。"""
    n = P.shape[0]
    h = np.sin(np.pi * lin(.12, .88, n)) if heat is None else np.asarray(heat, float)
    s = sheet(P, "lnc_seam", True, flip=B._grid_flip(P), name=name).density(1.3)
    s.wear = np.repeat(h, P.shape[1])
    return s


def crack(P, N, w, name="crack"):
    """目地から殻の上へ走る短い割れ目 (細い帯)。P = 点の列、N = 外向き、w = 半分の幅の列。"""
    P, N = np.asarray(P, float), norm(N)
    s = np.cross(norm(np.gradient(P, axis=0)), N) * np.asarray(w, float)[:, None]
    G = np.stack([P - s, P + s], 1)
    f = np.cross(G[0, 1] - G[0, 0], G[1, 0] - G[0, 0])
    r = sheet(G, "lnc_seam", flip=bool(np.dot(f, N[0]) < 0), name=name).density(1.3)
    r.wear = np.repeat(np.linspace(1, .55, len(P)), 2)
    return r


# ---------------------------------------------------------------- 胴 (t = 高さ m)
TORSO = Loft([(z, z, rx, f, b, dy, e) for z, rx, f, b, dy, e in [
    (.88, .126, .096, .108, 0, 2.3), (.98, .130, .100, .110, 0, 2.3), (1.06, .120, .092, .098, 0, 2.3), (1.15, .098, .080, .082, 0, 2.2), (1.24, .116, .096, .094, 0, 2.4),
    (1.36, .146, .114, .112, 0, 2.5), (1.45, .142, .100, .106, 0, 2.4), (1.51, .098, .076, .084, 0, 2.1), (1.58, .056, .056, .060, 0, 2.0)]])


def trunk(V):
    W, rest = {}, np.ones(len(V))
    for n, j in (("Hips", "Spine"), ("Spine", "Chest"), ("Chest", "UpperChest"), ("UpperChest", None)):
        k = 0 if j is None else smoothstep(J[j] - .05, J[j] + .05, V[:, 2])
        W[n], rest = rest * (1 - k), rest * k
    return W


def damp(V):
    """床から吸い上げた水のしみ。膝から下だけ暗い。"""
    return np.clip(.10 + .95 * smoothstep(.62, .06, V[:, 2] + .08 * noise2(V[:, 0] * 14, V[:, 1] * 14, 4)), 0, 1)


def torso(rig):
    ths = np.arange(14) * 360 / 14
    rust = lambda V: np.clip(.25 + .5 * smoothstep(1.45, 1.1, V[:, 2]) + .3 * noise2(V[:, 0] * 9, V[:, 2] * 9, 3), 0, 1)
    out = [shell(grid_at(TORSO, ths, [1.150, 1.200, 1.300, 1.400, 1.470, 1.530, 1.585]), "lnc_salt", 3, .010, (1, 0), name="chest").weight(trunk),
           shell(grid_at(TORSO, ths, [1.112, 1.080, 1.000, .945]), "lnc_salt", 5, .010, (1, 0), name="pelvis").weight(trunk)]
    q = np.array([1.085, 1.105, 1.122, 1.142, 1.162, 1.185])
    out.append(seam(grid_at(TORSO, ths, q, -.007 + .005 * noise2(ths[None] / 30, q[:, None] * 30, 2)), "waist").weight(trunk))
    for a, z0, ln in ((-38, 1.112, -.085), (152, 1.112, -.075)):                    # 腰の目地から下へ走るひび
        z = lin(z0, z0 + ln, 5)
        th = a + 4 * np.sin(np.arange(5) * 2.1)
        P = TORSO.at(th, z, .0035)
        out.append(crack(P, P * [1, 1, 0], [.010, .008, .007, .004, .0005]).weight(trunk))
    # 鉄の胴: 縦に長い。正面に 1 本の稜、下の縁は前後が尖って垂れる
    ths = wrap(np.arange(20) * 18.0)
    t, o = lames(3, .009, 2)
    drop = (.030 * bump(ths, 0, 40) + .020 * bump(np.abs(ths), 180, 44))[None]
    zz = 1.352 + (1.176 - 1.352) * t[:, None] - drop * t[:, None]
    P = grid_at(TORSO, ths, zz, .015 + o[:, None] + .009 * bump(ths, 0, 16)[None])
    out.append(thick(P, .006, "lnc_iron", True, rim=.003, rim_w=.010, flip=B._grid_flip(P), name="fauld").weight(trunk).tint(wet=rust))
    for a0, a1, top, n in ((-54, 54, 1.492, "breast"), (126, 234, 1.512, "back")):
        H, V = np.meshgrid(lin(a0, a1, 9), np.array([0, .12, .45, .8, 1]), indexing="xy")
        u = (H - (a0 + a1) / 2) / (a1 - a0) * 2
        zt = top - .050 * np.abs(u)**1.6
        zb = 1.322 - .040 * (1 - np.abs(u))
        P = TORSO.at(H, zt + (zb - zt) * V, .026 + .012 * bump(u, 0, .16) + .008 * (1 - V) * (np.abs(u) < .9))
        out.append(thick(P, .006, "lnc_iron", rim=.004, rim_w=.012, ref=[0, 0, 1.4], name=n).weight({"Chest": .3, "UpperChest": .7}).tint(wet=rust))
    for s in (1, -1):                                                               # 肩に渡る帯
        path = np.array([TORSO.at(38 * s, 1.440, .036), TORSO.at(44 * s, 1.480, .034), [.098 * s, .004, 1.530], TORSO.at((180 - 44) * s, 1.485, .036), TORSO.at((180 - 40) * s, 1.440, .038)])
        out.append(tube(path, .0058, "lnc_strap", 4, 4.4, up=norm((path - [0, 0, 1.38]) * [.3, 1, 1]), name="strap").weight("UpperChest"))
    # 喉当て: 上へすぼむ筒。その上に首の目地が見える
    G = Loft([(0, 1.482, .128, .104, .112, 0, 2.3), (1, 1.520, .098, .086, .094), (2, 1.552, .072, .072, .078), (3, 1.580, .068, .070, .076)])
    P = grid_at(G, ths[::2], [0, .15, 1, 2, 2.8, 3])
    out.append(thick(P, .005, "lnc_iron", True, rim=.003, rim_w=.010, flip=B._grid_flip(P), name="gorget").weight(
        lambda V: (lambda k: {"UpperChest": 1 - k, "Neck": k})(.6 * smoothstep(1.52, 1.58, V[:, 2]))).tint(wet=.4))
    hz = J["Head"]
    P = grid_at(Loft([(0, 1.555, .052, .054, .058), (1, 1.660, .050, .056, .056)]), np.arange(9) * 40.0, lin(0, 1, 5))
    out.append(seam(P, "neck").weight(lambda V: (lambda k: {"Neck": 1 - k, "Head": k})(smoothstep(hz - .045, hz + .015, V[:, 2]))))
    # 腰帯
    P = grid_at(TORSO, np.arange(16) * 22.5, [1.082, 1.076, 1.036, 1.030], np.array([.014, .023, .025, .016])[:, None])
    out.append(sheet(P, "lnc_strap", True, flip=B._grid_flip(P), name="belt").weight({"Spine": .25, "Hips": .75}))
    out.append(box(TORSO.at(0, 1.056, .030), LEFT, UP, FRONT, (.040, .074, .014), "lnc_iron_plain", .3, name="buckle").weight({"Spine": .25, "Hips": .75}))
    P = grid_at(TORSO, np.arange(12) * 30.0, [1.05, .98, .905], np.array([.006, .010, .004])[:, None])
    return out + [sheet(P, "lnc_wrap", True, flip=B._grid_flip(P), name="wrap").weight("Hips")]


def skirts(rig):
    """腰の布 (揺れる)。前と後ろの細長い布だけで、横は開いて脚が見える。縦の線を足す。"""
    ph = dict(stiff=9.0, damp=5.5, grav=9.5, r=.03, inertia=.18)
    for n, th, low, fl in (("SkirtFL_", 17, .40, .050), ("SkirtFR_", -17, .40, .050), ("SkirtBL_", 154, .30, .060), ("SkirtBR_", -154, .30, .060)):
        d = np.array([np.sin(th * B.DEG), -np.cos(th * B.DEG), 0])
        p0, front = TORSO.at(th, 1.050, .022), abs(th) < 90
        rig.add_chain(n, "Hips", [p0 + d * fl * f**.8 + UP * ((low - 1.050) * f) for f in (0, .5, 1)], z=d, limit=95 if front else 72, fold=72 if front else 42, lap=1, drape=front, **ph)
    kw = dict(inner="strip", wet=False)
    wet = lambda V: np.clip(.15 + .95 * smoothstep(.95, .35, V[:, 2]), 0, 1)
    tab = B.panel(rig, "lnc_shroud", -30, 30, TORSO, 1.062, .400, ["SkirtFR_", "SkirtFL_"], [-17, 17], [0, .5, 1], .054, 2.5, 9, 10, .009, off=.024, seed=4, ragged=.07, name="tabard", **kw)
    tail = B.panel(rig, "lnc_shroud", 132, 228, TORSO, 1.062, .310, ["SkirtBL_", "SkirtBR_"], [154, 206], [0, .5, 1], .064, 3.5, 13, 10, .012, off=.024, seed=9, ragged=.10, name="tail", **kw)
    return [p.tint(wet=wet) for p in (tab, tail)]


def plaque(c, X, Y, Z, w, h, th, mat, name):
    """足元が細い舟形の板 (24 三角形)。棺のふたの形。"""
    o = np.array([(-.32, .5), (.32, .5), (.5, .22), (.24, -.5), (-.24, -.5), (-.5, .22)]) * [w, h]
    P = np.asarray(c, float) + np.array([[a[0] * k * np.asarray(X) + a[1] * k * np.asarray(Y) + z * th * np.asarray(Z) for a in o] for k, z in ((0, -.5), (1, -.5), (.9, .5), (0, .5))])
    return sheet(P, mat, True, flip=B._grid_flip(P[1:3]), name=name)


def tags(rig):
    """左の腰に下げた、舟形の小さな名札 4 枚。番をしている棺の名。"""
    p0 = TORSO.at(116, 1.044, .036)
    o = norm(p0 * [1, 1, 0])
    dn, x = norm(o * .24 - UP), norm(np.cross(UP, o))
    n = np.cross(x, dn)
    rig.add_chain("Tags_", "Hips", [p0, p0 + dn * .11, p0 + dn * .30], stiff=5.5, damp=3.2, grav=9.0, r=.03, inertia=.15, limit=60)
    a = np.linspace(0, 2 * np.pi, 7)
    out = [tube(np.stack([p0 + dn * (.018 - np.sin(q) * .024) + x * np.cos(q) * .020 for q in a]), .0045, "lnc_iron_plain", 4, caps=False, up=n, name="tags").weight("Tags_1")]
    out.append(tube([p0 + dn * .036, p0 + dn * .13], .0040, "lnc_strap", 4, 2.0, up=n, name="tags").weight("Tags_1"))
    for i, (d, s, k) in enumerate(((.150, -.006, 1.0), (.190, .014, .92), (.226, -.012, 1.05), (.268, .008, .86))):
        r = norm(dn * -1 + x * (.16 - .11 * i))
        out.append(plaque(p0 + dn * d + x * s + n * .010 * (i % 2), norm(np.cross(r, n)), r, n, .046 * k, .098 * k, .010, "lnc_tag", "tags").weight("Tags_2").tint(wet=.4))
    return out


# ---------------------------------------------------------------- 手足 (左を作り、右へ写す)
ARM_KEYS = [(0, .052, .052, .054), (.18, .050, .050, .052), (.42, .042, .043, .044), (.535, .038, .038, .040), (.63, .042, .042, .043), (.76, .039, .038, .040), (.93, .031, .029, .030), (1, .030, .028, .029)]
LEG_KEYS = [(0, .076, .078, .084), (.12, .074, .078, .084), (.32, .064, .068, .070), (.47, .053, .054, .054), (.522, .049, .050, .048), (.58, .049, .050, .056), (.70, .049, .046, .066), (.86, .038, .038, .046), (1, .034, .035, .038)]


def limb(pts, keys, w):
    """手足 1 本の道具。返り値 (殻を作る関数, 目地を作る関数, ひびを作る関数)。t は付け根から先まで 0..1。"""
    def hard(t, seed, jag=.011, ends=(1, 1)):
        return shell(B.limb_grid(pts, keys, np.asarray(t, float), 7), "lnc_salt", seed, jag, ends, .006).weight(w).tint(wet=damp)

    def glow(a, b, off=-.0055, n=5):
        return seam(B.limb_grid(pts, keys, lin(a, b, n), 7, disp=lambda t, h: off + 0 * t)).weight(w)

    def split(a, b, deg, wide=.0075):
        t = lin(a, b, 5)
        k = np.round((deg + 5 * np.sin(np.arange(5) * 2.3)) / 5).astype(int) % 72
        P, Q = (B.limb_grid(pts, keys, t, 72, disp=lambda t, h, d=d: d + 0 * t)[np.arange(5), k] for d in (.0035, .0135))
        return crack(P, Q - P, wide * np.array([1, .8, .75, .45, .06])).weight(w)
    return hard, glow, split


def arm(rig, seed=0):
    ua, la, ha = rig["LeftUpperArm"], rig["LeftLowerArm"], rig["LeftHand"]
    base = B.arm_weights(rig)

    def w(V):
        W = base(V)
        k = smoothstep(-.05, .05, (V - ua.head) @ ua.dir)
        W["LeftShoulder"], W["LeftUpperArm"] = (1 - k) * W["LeftUpperArm"], W["LeftUpperArm"] * k
        return W
    hard, glow, split = limb([ua.head - ua.dir * .03, la.head, ha.head], ARM_KEYS, w)
    out = [hard([.165, .22, .33, .43, .495], 11 + seed), hard([.578, .62, .71, .82, .895], 12 + seed), glow(-0.0, .215, -.002), glow(.465, .610), glow(.870, 1.0, -.002),
           split(.485, .37, 200), split(.590, .70, 150), split(.18, .29, 20)]
    # 前腕の外の細い板。肘の側が尖る
    L = Loft([(0, la.length * .12, .050, .052, .050, 0, 2.3), (.3, la.length * .28, .050, .052, .050, 0, 2.3), (1, la.length * .84, .038, .038, .037, 0, 2.3)], la.head, la.dir, ortho([.75, .45, .45], la.dir))
    u = lin(-1, 1, 7)
    T = np.array([0, .12, .5, .9, 1])[:, None] * (1 - .30 * np.abs(u)) + .30 * np.abs(u)
    out.append(thick(L.at(np.broadcast_to(u * 98, T.shape), T, .004 + .007 * bump(u, 0, .2)[None] + .010 * (T < .1)), .005, "lnc_iron", rim=.003, rim_w=.009, ref=(la.head + la.tail) / 2, name="vambrace").weight("LeftLowerArm").tint(wet=.6))
    h = rig.hand["Left"]
    k = h["k"]
    out.append(chip(h["wrist"] + (h["along"] * .052 - h["palm"] * .0195) * k, h["thumb"], h["along"], -h["palm"], (.074 * k, .066 * k, .012), "lnc_iron_plain", "handplate", .25).weight("LeftHand"))
    out.append(B.hand(rig, "lnc_glove", detail=0))
    # 肩: 細く、下へ尖った 2 枚重ね。前後の端と胸の板の間から、目地が見える
    ax = norm(ua.dir + np.array([-.10, 0, -.60]))
    od = ortho(LEFT + UP * .30, ax)
    c = ua.head + UP * .020
    u = lin(-1, 1, 9)
    for i, (a0, a1, r0, r1, sp) in enumerate(((-.052, .078, .030, .078, 82), (.052, .165, .070, .070, 62))):
        L = Loft([(0, a0, r0, r0 * .95, .03), (.30, a0 + .3 * (a1 - a0), (r0 + r1) * .56, (r0 + r1) * .52, .03), (1, a1, r1, r1 * .92, .03)], c, ax, od, FRONT)
        T = np.array([0, .15, .45, .8, 1])[:, None] * (1 - .26 * np.abs(u)**1.4)
        out.append(thick(L.at(np.broadcast_to(u * sp, T.shape), T, .010 - .004 * i + .009 * bump(u, 0, .18)[None]), .006, "lnc_iron", rim=.004, rim_w=.011, ref=c + ax * .04, name="spaulder").weight(
            {"LeftShoulder": .45 - .25 * i, "LeftUpperArm": .55 + .25 * i}).tint(wet=.5))
    return out


def leg(rig, seed=0):
    ul, ll, ft = rig["LeftUpperLeg"], rig["LeftLowerLeg"], rig["LeftFoot"]
    base = B.leg_weights(rig)

    def w(V):
        W = base(V)
        k = smoothstep(-.05, .05, (V - ul.head) @ ul.dir)
        W["Hips"], W["LeftUpperLeg"] = (1 - k) * W["LeftUpperLeg"], W["LeftUpperLeg"] * k
        return W
    hard, glow, split = limb([ul.head + UP * .03, ll.head, ft.head], LEG_KEYS, w)
    out = [hard([.088, .15, .28, .40, .484], 21 + seed, .013), hard([.562, .60, .68, .78, .87, .918], 22 + seed, .013), glow(.020, .125, -.003), glow(.455, .592), glow(.895, 1.0, -.003, 4),
           split(.475, .36, 25, .009), split(.468, .39, 185, .009), split(.575, .69, 200, .009)]
    # 腿当て: 前と外だけの、下へ尖った板 2 枚。股と膝の目地は隠さない
    L = Loft([(0, .070, .078, .084, .084, 0, 2.3), (.5, .190, .068, .072, .074, 0, 2.3), (1, .350, .058, .060, .060, 0, 2.3)], ul.head, ul.dir, norm(FRONT + LEFT * .55), None)
    u = lin(-1, 1, 7)
    t, o = lames(2, .009, 3)
    T = t[:, None] * (1 - .22 * np.abs(u)**1.5)
    out.append(thick(L.at(np.broadcast_to(u * 80, T.shape), T, .010 + o[:, None] + .008 * bump(u, 0, .2)[None]), .005, "lnc_iron", rim=.003, rim_w=.010, ref=(ul.head + ul.tail) / 2, name="cuisse").weight("LeftUpperLeg").tint(wet=.4))
    # すね当て: 前だけの細長い板。膝の側が尖って立つ
    L = Loft([(0, .040, .058, .056, .060, 0, 2.3), (.25, .10, .056, .054, .068, 0, 2.3), (1, ll.length - .075, .043, .044, .050, 0, 2.3)], ll.head, ll.dir, FRONT, LEFT)
    u = lin(-1, 1, 9)
    T = np.array([0, .08, .35, .7, .95, 1])[:, None] * (1 - .16 * np.abs(u)) + .16 * np.abs(u)
    out.append(thick(L.at(np.broadcast_to(u * 88, T.shape), T, .005 + .010 * bump(u, 0, .16)[None] + .010 * smoothstep(.12, 0, T)), .005, "lnc_iron", rim=.003, rim_w=.010, ref=(ll.head + ll.tail) / 2, name="greave").weight("LeftLowerLeg").tint(wet=damp))
    # 足: 鉄の細い靴。足首の目地が見えるよう、筒は無い
    tip = rig["LeftToes"].tail
    heel = np.array([ft.head[0], ft.head[1] + .056, 0])
    ax = norm((tip - ft.head) * [1, 1, 0])
    s = (np.dot(tip - heel, ax) + .024) / .268
    ks = [(0, 0, .014, .022, .022, .040, 2.5), (1, .012, .030, .048, .036, .040, 2.5), (2, .050, .037, .068, .038, .040, 2.5), (3, .10, .037, .054, .036, .038, 2.5), (4, .15, .041, .036, .034, .036, 2.5),
          (5, .20, .043, .024, .030, .032, 2.5), (6, .245, .028, .013, .022, .026, 2.5), (7, .268, .006, .003, .006, .022, 2.5)]
    P = grid_at(Loft([(t, h * s, *q) for t, h, *q in ks], heel, ax, UP, LEFT), np.arange(8) * 45 + 22.5, np.array([0, .6, 1.4, 2.2, 3, 4, 5, 6, 7]))
    P = np.concatenate([np.repeat(P[:1].mean(1, keepdims=True), 8, 1), P])
    P[..., 2] = np.maximum(P[..., 2], .003)
    out.append(sheet(P, "lnc_iron_plain", True, flip=B._grid_flip(P), name="foot").weight(by_joints([("LeftFoot", rig["LeftToes"].head, ax), ("LeftToes", None, None)], .03)).tint(wet=.9))
    return out


# ---------------------------------------------------------------- 頭
FACE = Loft([(z, z, x, f, b, dy, 2.3) for z, x, f, b, dy in [(1.626, .040, .062, .050, .004), (1.648, .058, .088, .066, .004), (1.690, .068, .096, .084, .004), (1.750, .076, .102, .100, 0), (1.810, .078, .102, .106, -.004),
                                                             (1.855, .068, .084, .104, -.014), (1.900, .048, .050, .084, -.034), (1.945, .020, .018, .040, -.062)]])
SWEEP = norm([-.22, .86, .34])                             # 頭の塩が流れて育った向き (後ろ・わずかに右と上)


def helm(rig):
    """細く高い鉄の兜。開いた顔の所は、のっぺりした塩の面で塞がっている (目も口も無い。正面に稜が 1 本)。"""
    ths = wrap(np.arange(12) * 30.0)
    z = np.array([1.626, 1.648, 1.690, 1.750, 1.810, 1.850])
    keel = (.012 * bump(ths, 0, 32)[None] + .003) * np.array([.2, .8, 1, 1, .8, .5])[:, None]
    P = grid_at(FACE, ths, z, keel)
    P = np.concatenate([np.repeat(P[:1].mean(1, keepdims=True), 12, 1) + UP * .010, P])
    out = [sheet(P, "lnc_salt", True, flip=B._grid_flip(P), name="face")]
    # 鉢: 眉の上から頂まで。頂は後ろへ引かれる
    ths = wrap(np.arange(10) * 36.0)
    zz = np.array([1.786, 1.796, 1.828, 1.836, 1.872, 1.910, 1.945])
    P = grid_at(FACE, ths, zz, (np.array([.012, .021, .021, .012, .011, .010, .008])[:, None] + .010 * bump(ths, 0, 20)[None]))
    P[0] -= UP * (.024 * bump(ths, 0, 24))[:, None]
    P = np.concatenate([P, np.repeat(P[-1:].mean(1, keepdims=True), 10, 1) + UP * .014])
    out.append(sheet(P, "lnc_iron", True, flip=B._grid_flip(P), name="cap", edge=np.repeat(np.array([0, .006, .006, .03, .05, .05, .05, .05]), 10)))
    # 頬と首の後ろ: 前だけが開いた 1 枚。後ろの裾は首へ流れて広がる
    H, V = np.meshgrid(lin(52, 308, 13), np.array([0, .10, .45, .85, 1]), indexing="xy")
    back = smoothstep(80, 150, np.minimum(H, 360 - H))
    zb = 1.668 - .040 * back
    zz = 1.806 + (zb - 1.806) * V
    out.append(thick(FACE.at(H, zz, .012 + .024 * back * V**2), .006, "lnc_iron", inner="full", inner_mat="lnc_iron_plain", rim=.003, rim_w=.010, ref=[0, 0, 1.74], name="cheek"))
    # 頭から後ろへ流れる塩。真ん中がいちばん長い
    rs, spikes = np.random.RandomState(8), []
    for th, zc, ln, r in ((186, 1.880, .360, .044), (200, 1.835, .255, .036), (160, 1.862, .215, .034), (216, 1.880, .150, .032), (172, 1.815, .200, .038), (146, 1.880, .120, .028), (190, 1.920, .190, .030),
                          (206, 1.780, .110, .034), (150, 1.800, .085, .030), (232, 1.840, .080, .028), (180, 1.750, .095, .034), (134, 1.840, .070, .026), (222, 1.800, .070, .030)):
        p = FACE.at(th, zc, .002)
        n = norm((p - [0, .02, 1.80]) * [1, .6, .8])
        spikes.append(crystal(p, SWEEP + n * .38 + rs.normal(size=3) * .12, ln, r, rs, "lnc_crystal", 5))
    return [p.weight("Head") for p in out + [join(spikes, "crest")]]


# ---------------------------------------------------------------- 流れて育った塩
def blown(rig, spots, side, seed, aim, w, name="salt"):
    """肩の上から後ろへ流れる結晶。spots = [(横, 前後, 高さ, 長さ, 太さ), ...] 肩の先から見た位置。"""
    rs, c = np.random.RandomState(seed), rig["LeftShoulder"].tail * [side, 1, 1]
    return join([crystal(c + np.array([x * side, y, z]), np.asarray(aim) * [side, 1, 1] + norm([x * side, y * .5, z + .01]) * .32 + rs.normal(size=3) * .15, ln, r, rs, "lnc_crystal", 5) for x, y, z, ln, r in spots], name).weight(w)


def growth(rig):
    """体に付いている塩: 両肩 (右が大きい)、肘の後ろ、ふくらはぎ。"""
    R = {"RightShoulder": .55, "RightUpperArm": .15, "UpperChest": .30}
    out = [blown(rig, [(.010, .030, .050, .235, .040), (-.035, .050, .056, .130, .036), (.040, .050, .030, .170, .034), (.055, .020, .018, .085, .030), (-.010, .072, .036, .105, .034), (.018, -.005, .062, .075, .030), (.050, .064, .0, .070, .030)],
                 -1, 31, [.30, .90, .16], R),
           blown(rig, [(.005, .035, .050, .150, .034), (-.030, .055, .050, .085, .030), (.040, .045, .028, .095, .030), (.015, .000, .060, .060, .026)], 1, 32, [.20, .92, .14], {k.replace("Right", "Left"): v for k, v in R.items()})]
    rs = np.random.RandomState(33)
    for S, s, k in (("Left", 1, .8), ("Right", -1, 1.1)):
        la, ll = rig[S + "LowerArm"], rig[S + "LowerLeg"]
        bk = ortho([.2 * s, 1, .1], la.dir)
        out.append(join([crystal(la.head + la.dir * d + bk * .032, bk * .8 - la.dir * .75 + rs.normal(size=3) * .1, ln * k, .015, rs, "lnc_crystal", 4) for d, ln in ((.075, .100), (.105, .075), (.060, .060))], "salt").weight(S + "LowerArm"))
        out.append(join([crystal(ll.head + ll.dir * d + np.array([x * s, .058, 0]), [.1 * s, .9, .35] + rs.normal(size=3) * .1, ln * k, .017, rs, "lnc_crystal", 4) for d, x, ln in ((.115, .010, .100), (.150, .030, .080), (.155, -.012, .070), (.190, .012, .055))], "salt").weight(S + "LowerLeg"))
    return out


def back(th, z, off=.034):
    p = TORSO.at(th, z, off)
    return p, norm(p * [1, 1, 0])


def drift(rig):
    """部品 Drift: 右の肩から背へ流れる大きな塩。何年も同じ向きに立っていた番の、風下の側だけが育った。"""
    rs = np.random.RandomState(41)
    spots = [(rs.uniform(-.060, .055), rs.uniform(.02, .10), rs.uniform(.030, .075), 0, 0) for _ in range(16)]
    spots = [(x, y, z, [.46, .34, .16, .30, .12, .22, .10, .26, .09, .14, .18, .08, .12, .07, .10, .07][i] * rs.uniform(.9, 1.1), [.056, .050, .046, .044, .042, .040, .038, .036, .036, .034, .034, .032, .032, .030, .030, .028][i]) for i, (x, y, z, _, _) in enumerate(spots)]
    out = [blown(rig, spots, -1, 42, [.38, .88, .16], {"RightShoulder": .45, "UpperChest": .55})]
    mass = []
    for i in range(15):                                    # 右の肩甲骨のまわり。真ん中ほど大きい
        u, v = rs.normal(size=2) * .5
        g = np.exp(-(u * u + v * v) * 1.3)
        p, n = back(206 + 26 * u, 1.420 + .085 * v, .026)
        mass.append(crystal(p, norm([-.25, .85, .05]) + n * .35 + rs.normal(size=3) * .18, (.060 + .170 * g) * rs.uniform(.7, 1.2), .022 + .018 * g, rs, "lnc_crystal", 5))
    out.append(join(mass, "salt").weight(trunk))
    hip = []
    for i in range(9):
        p, n = back(-108 + rs.uniform(-20, 20), 1.040 + rs.uniform(-.045, .040), .022)
        hip.append(crystal(p, n * .8 + np.array([-.1, .7, .15]) + rs.normal(size=3) * .15, .110 * rs.uniform(.55, 1.1), .018, rs, "lnc_crystal", 5))
    out.append(join(hip, "salt").weight({"Hips": .85, "RightUpperLeg": .15}))
    ll = rig["RightUpperLeg"]
    out.append(join([crystal(ll.head + ll.dir * d + np.array([x, -.040, 0]), [x * 6, -.5, .55] + rs.normal(size=3) * .12, ln, .018, rs, "lnc_crystal", 5) for d, x, ln in ((.33, -.045, .085), (.37, -.030, .070), (.36, -.058, .060), (.29, -.052, .060))], "salt").weight("RightUpperLeg"))
    return out


# ---------------------------------------------------------------- 近衛
def honor(rig, put):
    """部品 Honor: 兜の真ん中に縦に並ぶ細い板 (門の板の冠と同じ作りを、縦の線にしたもの)、割れた立ち襟、二股に裂けた白い外套、槍の細旗。"""
    out = []
    a = np.array([0, .15, .17, .34, .36, .55, .57, .78, .80, 1.0])        # 眉の上から首の後ろまで。段は、門の板の冠と同じ作り
    root = np.stack([0 * a, np.interp(a, [0, .35, .7, 1], [-.108, -.030, .070, .122]), np.interp(a, [0, .35, .7, 1], [1.812, 1.900, 1.915, 1.800])], 1)
    high = np.array([.075, .110, .150, .165, .205, .210, .235, .225, .190, .130])
    d = norm(np.stack([0 * a, np.interp(a, [0, .5, 1], [.10, .62, 1.0]), np.interp(a, [0, .5, 1], [1.0, .90, .42])], 1))
    for s in (1, -1):
        P = np.stack([root + d * high[:, None] * v + LEFT * s * w for v, w in ((0, .012), (.80, .009), (1, .0))], 1)
        out.append(sheet(P, "lnc_iron", ref=[-s, 0, 1.95], edge=np.repeat([[.05, .02, 0]], 10, 0), name="comb").weight("Head"))
    for s in (1, -1):                                      # 立ち襟: 首の左右に 1 枚ずつ、後ろが割れる
        H, V = np.meshgrid(lin(72, 168, 7), np.array([0, .5, .9, 1]), indexing="xy")
        L = Loft([(0, 1.500, .132, .10, .112, 0, 2.4), (1, 1.660, .142, .11, .150, 0, 2.4)])
        P = L.at(H * s, V * (.55 + .45 * smoothstep(72, 120, H)))
        out.append(thick(P, .006, "lnc_iron", inner="full", rim=.004, rim_w=.012, ref=[0, 0, 1.58], name="collar").weight({"UpperChest": .9, "Neck": .1}))
    # 外套: 細く長い。真ん中が腰まで裂けて、2 本の縦の帯になる
    U, V = np.meshgrid(lin(-1, 1, 13), lin(0, 1, 11), indexing="xy")
    z = 1.500 + (.150 + .62 * bump(U, 0, .16) + .06 * np.abs(noise2(U * 5, .3, 4)) - 1.500) * V
    wide = np.interp(V, [0, .06, .35, 1], [.105, .158, .178, .235])
    y = np.interp(V, [0, .06, .25, .45, 1], [.128, .166, .184, .212, .305]) - .022 * U**2 * (1 - .4 * V) + .012 * B.pleat((U + 1) * 2.5 + .3 * noise2(U * 2, V, 3), .9) * smoothstep(.05, .5, V)
    P = np.stack([U * wide, y, z], -1)
    k, mid, l = smoothstep(1.08, .88, z), smoothstep(.78, .48, z), smoothstep(-.35, .35, U)
    W = {n: v.reshape(z.shape) * (1 - k) for n, v in trunk(P.reshape(-1, 3)).items()}
    for s, S in ((l, "L"), (1 - l, "R")):
        W[f"SkirtB{S}_1"], W[f"SkirtB{S}_2"] = k * s * (1 - mid), k * s * mid
    out.append(thick(P, .014, "lnc_shroud", inner="full", ref=[0, -.2, .9], name="cape").weight(B.by_grid(P, W)).tint(wet=lambda V: np.clip((.70 - V[:, 2]) / .8, 0, 1)))
    # 槍の細旗: 返しの角のすぐ下に結んだ白い布。どの向きに構えても、真下へ垂れる
    c, ln = put(np.array([[0, 0, 1.235]]))[0], .54
    ax = norm(put(np.array([[0, 0, 1.]]))[0] - put(np.array([[0, 0, 0.]]))[0])
    rig.add_chain("Pennon_", "WeaponR", [c, c - UP * ln], stiff=9.0 / (2.2 * ln), damp=2.2, grav=9.0, r=.0, inertia=.2, limit=178)      # 骨 1 本と、この stiff で、どの向きでも真下へ垂れる
    v = lin(0, 1, 7)
    row = np.stack([c + ax * u - UP * 0 for u in (-.050, 0, .050)])
    P = np.stack([(row - c) * (1 - .62 * q) + c - UP * (ln * q + np.array([.030, -.050, .030]) * smoothstep(.8, 1, q))[:, None] + LEFT * .012 * np.sin(q * 7) for q in v])
    out.append(thick(P, .004, "lnc_shroud", inner="full", ref=c + LEFT, name="pennon").weight(lambda V: (lambda k: {"WeaponR": 1 - k, "Pennon_1": k})(smoothstep(.0, .09, (c - V)[:, 2]))).tint(wet=.1))
    t = np.linspace(0, 2 * np.pi, 7)
    out.append(revolve([(1.180, .026), (1.184, .033), (1.286, .033), (1.290, .026)], [0, 0, 0], "lnc_strap", UP, sides=7, name="pennon"))
    out[-1].V = put(out[-1].V)
    out[-1].weight("WeaponR")
    return out


# ---------------------------------------------------------------- 槍 (原点 = 右の握り、+Z = 穂先、±Y = 刃の幅)
def lance():
    """墓所の番の大槍。塩で太った白い柄、鉄の袋と後ろへ反る 2 本の角 (起きた者を押し返す)、塩の結晶が育って欠けた長い穂。
    主人公の長槍 (2.13 m、鐘のふくらみと木の葉の穂) とは、長さ・返しの角・ぎざぎざの穂で分かれる。"""
    rs = np.random.RandomState(51)
    zs = np.concatenate([lin(-.90, -.13, 5), [-.115, .115], lin(.20, .48, 3), [.488, .712], lin(.76, 1.33, 6)])
    grip = ((np.abs(zs) < .12) | (np.abs(zs - .60) < .115))
    r = np.where(grip, .0158, .0262 + .0022 * noise2(zs * 9, .5, 4))
    sh = tube(np.stack([.0035 * np.sin(zs * 3.3), .0035 * np.sin(zs * 2.3 + 1), zs], 1) * [1, 1, 1] * np.where(grip, 0, 1)[:, None] + np.stack([0 * zs, 0 * zs, zs * grip], 1), r, "lnc_shaft", 7, up=[0, 1, 0], caps=False, name="shaft")
    out = [sh.tint(wet=lambda V: .15 + .7 * smoothstep(-.5, -.9, V[:, 2])).density(1.2)]
    for c in (0, .60):
        z = c + lin(-.108, .108, 5)
        out.append(tube(np.stack([0 * z, 0 * z, z], 1), [.0162, .0168, .0168, .0168, .0162], "lnc_grip", 8, up=[0, 1, 0], caps=False, name="grip"))
        for e in (-.116, .116):
            out.append(revolve([(c + e - .010, .0150), (c + e - .008, .0285), (c + e + .008, .0285), (c + e + .010, .0150)], [0, 0, 0], "lnc_iron_plain", UP, sides=7, name="band"))
    # 石突き: 角ばった鉄の杭
    out.append(revolve([(-.880, .024), (-.884, .033), (-.910, .036), (-.940, .027), (-1.020, .0)], [0, 0, 0], "lnc_iron_plain", UP, sides=6, name="butt"))
    # 袋と、後ろへ反る角
    out.append(revolve([(1.322, .026), (1.328, .034), (1.360, .034), (1.410, .030), (1.470, .022), (1.500, .012)], [0, 0, 0], "lnc_iron", UP, sides=8, name="socket"))
    for s in (1, -1):
        path = np.array([[0, .016, 1.372], [0, .066, 1.392], [0, .108, 1.372], [0, .130, 1.320], [0, .134, 1.262]]) * [1, s, 1]
        out.append(tube(path, [.0165, .0140, .0125, .0095, .0015], "lnc_iron_plain", 5, 1.0, up=LEFT, name="lug"))
    # 穂: 結晶の刃。縁は左右ふぞろいに欠ける
    zz = np.array([1.430, 1.470, 1.530, 1.590, 1.650, 1.712, 1.775, 1.840, 1.905, 1.965, 2.020])
    w = np.interp(zz, [1.43, 1.50, 1.60, 1.80, 1.95, 2.02], [.030, .060, .058, .042, .020, .0004])
    nick = np.array([[0, .006, -.004, .010, -.003, .012, 0, .008, -.002, .002, 0], [0, -.004, .010, 0, .011, -.003, .008, -.002, .006, 0, 0]])
    t = np.interp(zz, [1.43, 1.55, 1.9, 2.02], [.020, .021, .013, .0004])
    P = np.array([[(0, a - na, z), (tk, a * .34, z), (tk * .92, -a * .30, z), (0, -a + nb, z), (-tk, -a * .34, z), (-tk * .92, a * .30, z)] for z, a, tk, na, nb in zip(zz, w, t, *nick)])
    out.append(sheet(P, "lnc_crystal", True, flip=B._grid_flip(P[:-1]), name="point").density(1.3))
    # 袋と柄に吹いた結晶。手元の側へ寝る
    grow = []
    for i in range(22):
        a, z = rs.uniform(0, 2 * np.pi), (rs.uniform(1.38, 1.52) if i < 15 else rs.uniform(.86, 1.28))
        o = np.array([np.cos(a), np.sin(a), 0])
        grow.append(crystal(o * .018 + UP * z, o * .55 - UP * .85 + rs.normal(size=3) * .1, rs.uniform(.050, .110) if i < 15 else rs.uniform(.030, .055), rs.uniform(.011, .018), rs, "lnc_crystal", 4))
    out.append(join(grow, "point"))
    return out


def build_parts():
    rig = Rig(BUILD)
    sides = [p for i in range(1) for p in arm(rig) + leg(rig)] + [mirror(p) for p in arm(rig, 50) + leg(rig, 50)]
    body = torso(rig) + skirts(rig) + tags(rig) + sides + growth(rig)
    b = rig["WeaponR"]
    put = lambda V: b.head + np.asarray(V, float) @ np.stack([b.R[:, 0], -b.R[:, 2], b.R[:, 1]])
    return rig, {"Body": body, "Helm": helm(rig), "Lance": held(rig, "WeaponR", lance()), "Drift": drift(rig), "Honor": honor(rig, put)}
