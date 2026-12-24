"""灯持ちの形。街の夜回り: 頭巾から裾まで一続きの厚い衣の、三角の体。左腕を横へ伸ばして提灯を提げ、背に油の壺を負う。

塔の鐘が鳴ったら火を消す役が、鳴らないまま待っている。左手は提灯の握りに縄で縛られ、火を消す道具 (柄の先の小さな鐘形の蓋) は腰に下げたまま。
提灯は、灯鐘と取り違えないよう、上が広く下がすぼむ (鐘の逆の) 縦長の六角。骨 Lamp_1 (鎖の付け根から炎の真ん中まで) で揺れる。
光る所は 3 つの素材に分ける: lantern_skin (油紙の代わりの革)・lantern_flame (炎)・shell_ember (投げる玉の火)。

部品: Salt = 掲げた腕から垂れた塩と肩の塊、Lamps = 腰の後ろの消えた提灯 2 つ、Shell = 右手に持つ投げる玉 (ふだんは隠す)。
体を起こした高さは頭巾の先で 1.90 m、背を丸めた構えで約 1.75 m。
"""
from functools import partial
import numpy as np
from kov.mathx import norm, ortho, pchip, smoothstep, bump, noise2, fbm, UP, FRONT, LEFT
from kov.mesh import Loft, border_distance, grid_normals, join, sheet, thick, tube, revolve, dome, mirror, lin
from kov import body as B
from kov.materials import cloth, leather, metal, plain, wood
from kov.rig import Build, Rig
from risen_folk_model import crystal

thick = partial(thick, strip=.3)
BUILD = Build(thigh=.415, shin=.405, ankle=.09, foot=.12, toe=.07, hip_w=.088, pelvis=.10, spine=.12, chest=.135, upper=.165, neck=.08, head=.25,
              shoulder_w=.170, arm=.300, forearm=.275, hand=.088)
_R = Rig(BUILD)
J = {n: _R[n].head[2] for n in ("Hips", "Spine", "Chest", "UpperChest", "Neck", "Head")}      # .936 1.036 1.156 1.291 1.456 1.536
CHAIN, FLAME = .105, .235                                   # 握りの下の輪から提灯の蓋まで、蓋から炎の真ん中まで (m)
LAMP_LOW = .205                                             # 炎の真ん中から、提灯の底の先まで


# ---------------------------------------------------------------- 素材
def robe(dark, light, **kw):
    return cloth, dict(dark=dark, light=light, **{**dict(rough=1.0, wet_dark=.55, salt=.10, weave=.011), **kw})


def lamp_skin(g, edge, mid, core):
    """提灯に張った革。wear = 炎に近いほど 1。光る面はこの色に灯の色を掛けるので、骨の際と上の煤がそのまま暗く残る。"""
    n1, n2, n3 = g.noise(9, 4), g.noise(34, 3), g.noise(1.0, 3, coord=g.uv, stretch=(60, 9, 1))
    heat = (g.wear + (n1 - 0.5) * 0.45 + (n3 - 0.5) * 0.25).clamp()
    c = g.mix(g.mix(edge, mid, heat.step(0.05, 0.60)), core, heat.step(0.55, 1.10))
    c = g.mix(c, tuple(x * 0.35 for x in edge), (n2.step(0.62, 0.72) * 0.6 + (1.0 - g.ao).step(0.3, 0.9) * 0.4).clamp())
    g.finish(c, n2 * 0.3 + 0.45, n1 * 0.0, n2 * 0.0015 + n3 * 0.0008)


def wear_a():
    return {"lan_robe": robe((.007, .008, .009), (.031, .036, .038)), "lan_cowl": robe((.008, .010, .011), (.037, .042, .045)), "lan_patch": robe((.013, .015, .016), (.060, .064, .063), salt=.2)}


def wear_b():
    return {"lan_robe": robe((.028, .034, .036), (.120, .138, .142), salt=.40), "lan_cowl": robe((.034, .041, .043), (.150, .172, .176), salt=.40), "lan_patch": robe((.040, .046, .046), (.170, .184, .180), salt=.6)}


IRON = dict(base=(.030, .032, .034), bright=(.20, .20, .19), dark=(.008, .009, .010), rust=(.055, .034, .022), rough=.55, metalness=.75, groove=False, verd=.7)
EXTRA = {
    **wear_a(),
    "lan_shade": (plain, dict(color=(.004, .005, .006), rough=1.0)),
    "lan_abyss": (plain, dict(color=(.001, .001, .001), rough=1.0)),
    "lan_wrap": robe((.050, .058, .057), (.180, .200, .190), salt=.3, weave=.008),
    "lan_boot": (leather, dict(dark=(.012, .013, .013), light=(.048, .050, .048), rough=.6, stitch=False)),
    "lan_strap": (leather, dict(dark=(.026, .023, .019), light=(.095, .084, .068), rough=.55)),
    "lan_rope": (leather, dict(dark=(.045, .042, .034), light=(.165, .155, .125), stitch=False, wrap=.010, rough=.85)),
    "lan_iron": (metal, IRON),
    "lan_wood": (wood, dict(dark=(.030, .027, .023), light=(.130, .118, .098), rough=.75, crack=.6)),
    "lan_jar": (leather, dict(dark=(.018, .022, .023), light=(.075, .088, .088), stitch=False, rough=.30)),
    "lan_clay": (leather, dict(dark=(.036, .034, .031), light=(.120, .114, .104), stitch=False, rough=.75)),
    "lan_skin": (lamp_skin, dict(edge=(.080, .040, .020), mid=(.330, .190, .100), core=(.800, .580, .340))),
    "lan_dead": (leather, dict(dark=(.026, .027, .025), light=(.110, .112, .102), stitch=False, rough=.55)),
    "lan_flame": (plain, dict(color=(.80, .62, .42), rough=.9)),
    "lan_ember": (leather, dict(dark=(.140, .080, .045), light=(.520, .360, .220), stitch=False, wrap=.014, rough=.8)),
}
MATERIALS = [*EXTRA, "salt"]
COLORS = {"b": wear_b()}
VOID = {"hood_void": ["lan_abyss"]}
GLOW = {"lantern_skin": ["lan_skin"], "lantern_flame": ["lan_flame"], "shell_ember": ["lan_ember"]}
FUSE = ["Lantern", "Jar"]
LOOKS = {"street": ("a", []), "crypt": ("b", ["Salt", "Lamps"])}


def wrap(a):
    return (np.asarray(a, float) + 180) % 360 - 180


def damp(V):
    a = np.arctan2(V[:, 0], -V[:, 1])
    return np.clip(.08 + .95 * smoothstep(.62, .10, V[:, 2] + .09 * noise2(np.sin(a) * 3.3 + 3, np.cos(a) * 3.3, 4)), 0, 1)


def trunk(V):
    W, rest = {}, np.ones(len(V))
    for n, j in (("Hips", "Spine"), ("Spine", "Chest"), ("Chest", "UpperChest"), ("UpperChest", None)):
        k = 0 if j is None else smoothstep(J[j] - .05, J[j] + .05, V[:, 2])
        W[n], rest = rest * (1 - k), rest * k
    return W


# ---------------------------------------------------------------- 衣 (胸から裾まで 1 枚)
ROBE = Loft([(z, z, x, f, b, dy, e) for z, x, f, b, dy, e in [
    (.04, .405, .345, .385, .012, 2.1), (.30, .365, .300, .345, .010, 2.1), (.60, .322, .252, .298, .008, 2.1), (.90, .280, .210, .248, .004, 2.1), (1.05, .258, .190, .226, .004, 2.2),
    (1.20, .230, .168, .204, .004, 2.3), (1.33, .200, .138, .172, .004, 2.3), (1.41, .165, .112, .145, .004, 2.2), (1.48, .100, .085, .100, .004, 2.0)]])
TOP, LOW = .95, .10                                         # 揺れ骨の付け根と先の高さ
COLS = {"SkirtFL_": 36, "SkirtFR_": -36, "SkirtBL_": 142, "SkirtBR_": -142}


def skirt_weights(H, Z):
    """1 周を 4 列の骨で分け合う重み。TOP より上は胴の骨。"""
    c = np.array([-180, -142, -36, 36, 142, 180.])
    names = ["SkirtBL_", "SkirtBR_", "SkirtFR_", "SkirtFL_", "SkirtBL_", "SkirtBR_"]
    k0, mid = smoothstep(TOP + .05, TOP - .10, Z), smoothstep(.62, .42, Z)
    flat = np.stack([0 * Z, 0 * Z, Z], -1).reshape(-1, 3)
    W = {n: w.reshape(Z.shape) * (1 - k0) for n, w in trunk(flat).items()}
    for i, n in enumerate(names):
        lo = np.ones_like(H) if i == 0 else np.clip((H - c[i - 1]) / (c[i] - c[i - 1]), 0, 1)
        hi = np.ones_like(H) if i == 5 else np.clip((c[i + 1] - H) / (c[i + 1] - c[i]), 0, 1)
        h = np.minimum(lo, hi) * (.5 * bump(np.abs(H), 180, 30) if i in (0, 5) else 1)
        for j, k in (("1", 1 - mid), ("2", mid)):
            W[n + j] = W.get(n + j, 0) + h * k * k0
    s = sum(W.values())
    return {k: v / s for k, v in W.items()}


def pleats(H, Z):
    """衣の襞の深さ。継ぎ当ても同じ値で衣に沿わせる。"""
    v, q = np.clip((1.10 - Z) / 1.05, 0, 1), np.radians(H)
    return B.pleat(H / 36 + .60 * noise2(np.sin(q) * 2, np.cos(q) * 2 + v, 3), .7) * (.008 + .044 * v**.8) + .009 * noise2(np.sin(q) * 5, np.cos(q) * 5 + Z * 6, 8)


def gown(rig):
    for n, a in COLS.items():
        front = abs(a) < 90
        pts = [ROBE.at(a, z, -.004) for z in (TOP, .52, LOW)]
        rig.add_chain(n, "Hips", pts, z=norm(pts[0] * [1, 1, 0]), stiff=7.5, damp=5.5, grav=11.0, r=.035, inertia=.17, limit=84 if front else 68, fold=80 if front else 44, lap=1, drape=front)
    z = np.array([1.36, 1.27, 1.16, 1.05, .95, .84, .72, .60, .48, .36, .25, .15, .06])
    ths = np.arange(44) * 360 / 44
    H, Z = np.meshgrid(wrap(ths), z)
    P = ROBE.at(H, Z, pleats(H, Z) + .006)
    tear = np.abs(noise2(ths / 17, .4, 6)) * .055 + .045 * bump(wrap(ths), -62, 9) + .060 * bump(wrap(ths), 118, 8)          # 裾の破れと焼け焦げ
    P[-1, :, 2] += tear
    P[-2, :, 2] += tear * .4
    out = [thick(P, .007, "lan_robe", True, inner_mat="lan_shade", flip=B._grid_flip(P), name="robe").weight(B.by_grid(P, skirt_weights(H, Z))).tint(wet=damp)]
    # 肩のふた: 腕を頭の上へ上げると肩掛けがめくれ、衣の上の口が見える。首の付け根まで布でふさぐ
    Hc, Zc = np.meshgrid(wrap(np.arange(18) * 20.0), np.array([1.355, 1.405, 1.445, 1.475]))
    Pc = ROBE.at(Hc, Zc, -.004)
    Pc[-1, :, :2] *= .45
    out.append(sheet(Pc, "lan_robe", True, flip=B._grid_flip(Pc), name="yoke").weight(B.by_grid(Pc, skirt_weights(Hc, Zc))))
    # 前の合わせ: 左を上にして、胸から裾まで斜めに重ねる
    U, Z2 = np.meshgrid(lin(0, 1, 4), np.array([1.30, 1.15, 1.0, .85, .70, .55, .40, .26, .13]), indexing="xy")
    H2 = -10 + 5 * (1.30 - Z2) + U * (26 - 6 * (1.30 - Z2))
    v2 = np.clip((1.05 - Z2) / 1.0, 0, 1)
    Q = ROBE.at(H2, Z2, .020 + .036 * v2 + .010 * (1 - U) + .010 * np.sin(Z2 * 9 + U * 2) * v2)
    Q[-1, :, 2] += .030 * np.abs(noise2(U[-1] * 3, .3, 5))
    out.append(thick(Q, .006, "lan_robe", inner_mat="lan_shade", rim=.002, ref=[0, 0, .7], name="lapel").weight(B.by_grid(Q, skirt_weights(H2, Z2))).tint(wet=damp))
    # 継ぎ当て 3 つ (火の粉の穴をふさいだ)
    for a, zc, w, h in ((58, .62, 12, .080), (-96, .42, 10, .070), (168, .50, 13, .095)):
        U, V = np.meshgrid(lin(-1, 1, 5), lin(-1, 1, 4))
        Hp, Zp = wrap(a + U * w * (1 + .08 * V)), zc + V * h + .008 * U
        q = ROBE.at(Hp, Zp, pleats(Hp, Zp) + .015)
        out.append(thick(q, .004, "lan_patch", ref=[0, 0, zc], name="patch").weight(B.by_grid(q, skirt_weights(Hp, Zp))).tint(wet=damp))
    return out


# ---------------------------------------------------------------- 頭巾と肩掛け (頭の先から肘まで 1 枚)
COWL = Loft([(i, z, x, f, b, dy, 2.05) for i, (z, x, f, b, dy) in enumerate([
    (1.900, .0, .0, .0, .100), (1.893, .024, .024, .030, .092), (1.862, .056, .066, .066, .062), (1.815, .092, .138, .098, .030), (1.755, .116, .176, .122, .010), (1.690, .126, .188, .134, 0), (1.620, .130, .182, .142, 0),
    (1.555, .138, .168, .152, 0), (1.495, .158, .162, .168, 0), (1.430, .208, .166, .192, 0), (1.360, .268, .180, .222, 0), (1.280, .324, .196, .246, 0), (1.195, .372, .212, .266, 0), (1.120, .408, .226, .282, 0)])])
GAP = np.array([0, 0, 0, 0, 25, 40, 43, 38, 24, 9, 4, 4, 9, 20.])


def drape(V):
    """頭・首・胸・上腕へ分ける重み。肩の外側は上腕に付いて上がる。"""
    x, z = np.abs(V[:, 0]), V[:, 2]
    k = smoothstep(J["Head"] - .045, J["Head"] + .035, z)
    s = .86 * smoothstep(.09, .36, x) * (1 - k) * smoothstep(1.52, 1.40, z)
    b = .60 * smoothstep(.04, .20, x) * (1 - k - s) * smoothstep(1.52, 1.40, z)            # 鎖骨の骨。幅を広く取り、上げた腕の後ろで布が折れ込まないようにする
    n = .4 * smoothstep(1.42, 1.48, z) * (1 - k - s - b)
    c = smoothstep(1.34, 1.18, z) * .45 * (1 - k - s - n - b)
    L, R = V[:, 0] > 0, V[:, 0] <= 0
    return {"Head": k, "Neck": n, "Chest": c, "UpperChest": 1 - k - s - n - c - b, "LeftUpperArm": s * L, "RightUpperArm": s * R, "LeftShoulder": b * L, "RightShoulder": b * R}


def fold(H, T):
    q = np.radians(H)
    return (.013 * B.pleat(H / 34 + .5 * noise2(np.sin(q) * 2.2, np.cos(q) * 2.2 + T * .2, 6), .8) * smoothstep(8, 13, T) + .005 * noise2(np.sin(q) * 4, np.cos(q) * 4 + T, 7) * (T > 1)
            + .009 * bump(T, 8.4, .5) * np.sin(q * 3 + 1) + .008 * bump(T, 7.4, .4) * np.sin(q * 2 + 2))


def lining(P, depth, closed=False, ref=None):
    """布の裏地。縁では表に接し、内側では depth だけ離す (thick の inner="full" の 7 mm だと、斜めの升で裏が表へ突き抜け、黒い菱形が出た)。"""
    n = grid_normals(P, closed)
    n *= np.sign(np.sum(n * (P - (P.mean(axis=1, keepdims=True) if ref is None else ref))))
    Q = P - n * np.minimum(.009 + .45 * border_distance(P, closed), depth)[..., None]
    p = sheet(Q, "lan_shade", closed, flip=False, name="lining")
    f = p.F[len(p.F) // 2]
    if np.cross(p.V[f[1]] - p.V[f[0]], p.V[f[2]] - p.V[f[0]]) @ n.reshape(-1, 3)[f[0]] > 0:         # 面は内側を向く
        p.F, p.UV = [a[::-1] for a in p.F], [u[::-1] for u in p.UV]
    return p.density(.4)


def cowl_grid():
    q, T = np.meshgrid(np.linspace(0, 1, 25), np.arange(14.0))
    q = .5 + (q - .5) * (1 - .10 * (1 - np.abs(q * 2 - 1)))
    H = GAP[:, None] + (360 - 2 * GAP[:, None]) * q
    P = COWL.at(wrap(H), T, fold(wrap(H), T))
    tear = .070 * np.abs(noise2(q[0] * 9, .3, 4)) + .035 * bump(q[0], .5, .16)
    P[-1, :, 2] -= tear - .02
    P[-2, :, 2] -= tear * .3
    return P, H


CP, CH = None, None


def on_cowl(a, t, off=0.0):
    """肩掛けの、実際の面の上の点・外向き・重み (a は角度、t は COWL の段)。襞の粗い面に帯や塩を沿わせる。"""
    a, t = np.broadcast_arrays(np.atleast_1d(np.asarray(a, float)), np.atleast_1d(np.asarray(t, float)))
    n = grid_normals(CP)
    n *= np.sign(np.sum(n * (CP - [0, 0, 1.40])))
    w = drape(CP.reshape(-1, 3))
    data, out = np.concatenate([CP, n, np.stack([w[k] for k in w], -1).reshape(*CP.shape[:2], -1)], -1), []
    for x, y in zip(a % 360, t):
        i = int(np.clip(np.floor(y), 0, len(CP) - 2))
        f, rows = y - i, []
        for k in (i, i + 1):
            j = int(np.clip(np.searchsorted(CH[k], x) - 1, 0, CH.shape[1] - 2))
            g = np.clip((x - CH[k, j]) / (CH[k, j + 1] - CH[k, j]), 0, 1)
            rows.append(data[k, j] * (1 - g) + data[k, j + 1] * g)
        out.append(rows[0] * (1 - f) + rows[1] * f)
    out = np.array(out)
    p, d = out[:, :3], norm(out[:, 3:6])
    return p + d * off, d, {k: out[:, 6 + i] for i, k in enumerate(w)}


def cowl():
    global CP, CH
    CP, CH = cowl_grid()
    P = CP
    out = [thick(P, .007, "lan_cowl", rim=.004, rim_w=.018, inner_mat="lan_shade", ref=[0, 0, 1.45], name="cowl").weight(drape).tint(wet=.12)]
    k = lining(P[3:], .022, ref=[0, 0, 1.40])
    k.mat = ["lan_abyss" if k.V[list(f)][:, 2].mean() > 1.40 else m for f, m in zip(k.F, k.mat)]            # 頭巾の内側は闇、肩掛けの裏は暗い布
    out.append(k.weight(drape))
    # 頭巾の奥: 顔の代わりの、光を返さない闇。首もとまでふさぐ
    out.append(revolve([(-.170, .085), (-.10, .085), (-.05, .092), (.02, .104), (.09, .104), (.14, .080), (.170, .040), (.178, 0)], [0, .018, 1.610], "lan_abyss", UP, sides=10, name="dark").weight(lambda V: (lambda k: {"Head": k, "Neck": 1 - k})(smoothstep(J["Head"] - .05, J["Head"] + .03, V[:, 2]))))
    # 背の壺を吊る 2 本の帯。肩を越えて胸の前で結ぶ
    for s in (1, -1):
        keys = [(170, 12.0), (152, 10.8), (128, 9.75), (96, 9.35), (62, 9.6), (40, 10.5), (26, 11.5), (17, 12.5)]
        a, t = (pchip(np.arange(8), np.array([k[i] for k in keys], float), lin(0, 7, 19)) for i in (0, 1))
        p, d, w = on_cowl(a * s, t, .010)          # 重みも布から取る。帯の点で計算し直すと、腕を上げたとき布とずれて沈む
        out.append(tube(p, .0048, "lan_strap", 4, 4.4, up=d, caps=False, name="strap").weight(B.by_grid(p, w)))
    a = lin(-25, 25, 7)
    p = COWL.at(a, 11.3 + 0 * a, .026)
    out.append(tube(p, .0060, "lan_rope", 5, caps=False, up=FRONT, name="tie").weight(drape))
    k = COWL.at(-3, 11.3, .026)
    out.append(join([dome(k, FRONT, .016, .013, "lan_rope", 6, 2), tube([k, k + [.014, -.010, -.050], k + [.010, -.006, -.120]], [.0055, .0055, .0070], "lan_rope", 4, up=FRONT),
                     tube([k, k + [-.016, -.010, -.040], k + [-.022, -.004, -.090]], [.0055, .0055, .0070], "lan_rope", 4, up=FRONT)], "tie").weight(drape))
    return out


# ---------------------------------------------------------------- 腕・手・足
def limbs(rig):
    ua, la, ha = rig["LeftUpperArm"], rig["LeftLowerArm"], rig["LeftHand"]
    base = B.arm_weights(rig)

    def arm_w(V):
        W = base(V)
        k = smoothstep(-.05, .05, (V - ua.head) @ ua.dir)
        W["LeftShoulder"], W["LeftUpperArm"] = (1 - k) * W["LeftUpperArm"], W["LeftUpperArm"] * k
        return W
    under = ortho(-UP, ua.dir)                                                            # 腕を横へ伸ばすと下になる向き
    pts = [ua.head - ua.dir * .03, la.head, ha.head]

    def sleeve(end, wide, hang, seed):
        """広い袖。口は前腕の途中で切れ、下の側が長く垂れる。"""
        keys = [(0, .040, .040, .040), (.18, .044, .044, .046), (.36, .056, .056, .060), (.50, .078, .072, .080), (max(end, .7), wide, wide * .86, wide)]
        P = B.limb_grid(pts, keys, np.concatenate([lin(.20, end - .06, 7), [end]]), 14, disp=B.wrinkles(.010, [(.50, .12), (.30, .10)], seed))
        for i, f in ((-1, 1.0), (-2, .72), (-3, .38), (-4, .14)):
            o = P[i] - P[i].mean(0)
            low = np.clip(o @ under / wide, 0, 1)**1.4
            P[i] += under * (hang * f * low)[:, None]
        P[-1] += la.dir * (.020 * noise2(np.arange(14) * 1.3, .5, seed))[:, None]
        return thick(P, .006, "lan_robe", True, inner_mat="lan_shade", rim=.002, flip=B._grid_flip(P), name="sleeve").weight(arm_w).tint(wet=.12), lining(P[4:], .016, True).weight(arm_w)
    fore = B.limb_grid([ua.head, la.head, ha.head], [(0, .04, .04, .04), (.52, .043, .041, .046), (.66, .043, .040, .045), (.85, .034, .031, .033), (1, .029, .025, .026)], lin(.50, 1.0, 9), 9,
                       disp=lambda t, h: .0035 * np.sign(np.sin(t * 62 + h)))                 # 巻き布の段
    arm = sheet(fore, "lan_wrap", True, flip=B._grid_flip(fore), name="forearm").weight(arm_w).tint(wet=.25)
    leg = [B.trousers(rig, "lan_boot", r=.074, rows=8, sides=8), B.boot(rig, "lan_boot", "lan_boot", top=.26, width=1.0, nu=8, rows=9)]
    hand = B.hand(rig, "lan_wrap", detail=0)
    left = [*sleeve(.80, .094, .115, 2), arm, hand] + leg
    right = [mirror(p) for p in [*sleeve(.86, .078, .055, 5), arm, hand] + leg]
    # 左手を提灯の握りに縛り付けた縄
    h = rig.hand["Left"]
    for off, tilt in ((.018, .30), (-.012, -.45)):
        a = lin(0, 2 * np.pi, 11)
        c, al, pa = h["C"] - h["palm"] * .010 + h["thumb"] * off, h["along"], h["palm"]
        ring = c + np.outer(np.cos(a), al) * .047 + np.outer(np.sin(a), pa) * .037 + np.outer(np.cos(a) * tilt, h["thumb"]) * .030
        left.append(tube(ring, .0042, "lan_rope", 4, caps=False, up=h["thumb"], name="bind").weight("LeftHand"))
    return left + right


# ---------------------------------------------------------------- 提灯
def cage(top, skin="lan_skin", flame=True, detail=1):
    """提灯の本体。top は蓋の頂 (吊る輪)。上が広く下がすぼむ六角の籠で、鐘の逆の形。外側の 1 面の革が裂けて、中の炎が見える。"""
    out, z0 = [], -.070                                                                   # 革の上の縁
    six = np.arange(6) * 60.0 + 30
    ring = lambda r, z, a=six: top + np.stack([np.sin(np.radians(a)) * r, -np.cos(np.radians(a)) * r, 0 * a + z], -1)
    zz, rr = np.array([0, .25, .5, .75, 1]), np.array([.104, .100, .092, .080, .064])
    H = .270
    out.append(revolve([(0, .010), (-.012, .016), (-.024, .034), (-.030, .060), (-.050, .122), (-.057, .126), (-.062, .118), (-.060, .070)], top, "lan_iron", UP, sides=12 if detail else 8, name="lid"))
    if detail:                                                                            # 煙の抜ける短い筒と、切れ込み
        for a in np.arange(5) * 72.0:
            p = ring(.066, -.0335, np.array([a]))[0]
            o = norm((p - top) * [1, 1, 0])
            out.append(tube([p - o * .014 + UP * .010, p + o * .020 - UP * .008], .0050, "lan_shade", 4, 2.0, up=UP, name="vent"))
    n = 12
    a = np.arange(n) * 30.0
    A, T = np.meshgrid(a, zz)
    R = pchip(zz, rr, T.ravel()).reshape(T.shape) * np.where(np.arange(n) % 2 == 1, 1, .866 * (1 - .10 * np.sin(np.pi * T)))        # 角は骨、面の真ん中は内へたるむ
    P = top + np.stack([np.sin(np.radians(A)) * R, -np.cos(np.radians(A)) * R, z0 - H * T], -1)
    torn = np.zeros((4, n), bool)
    if flame:
        torn[0:3, 3] = torn[0:2, 2] = True                                                 # 体の外を向く面の裂け目
        torn[2, 8] = True
    out.append(sheet(P, skin, True, flip=B._grid_flip(P), cells=~torn, name="skin").tint(wet=0))
    if flame:                                                                             # 裂けた所の向こうに、反対の面の裏が見える
        Q = P - norm((P - top) * [1, 1, 0]) * .005
        out.append(sheet(Q, skin, True, flip=not B._grid_flip(P), cells=~torn, name="skin"))
        for p in out[-2:]:
            p.tint(wear=lambda V: np.clip(1.15 * bump(V[:, 2] - top[2], -.225, .115) - .30 * (np.abs(np.sin(np.radians(3) * np.degrees(np.arctan2(V[:, 0] - top[0], -(V[:, 1] - top[1]))))) < .5), 0, 1))
    for b in six:                                                                         # 籠の骨
        p = np.stack([ring(r + .003, z0 - H * t, np.array([b]))[0] for t, r in ((-.04, .104), (.5, .092), (1.03, .064))])
        out.append(tube(p, .0050 if detail else .0055, "lan_iron", 4, caps=False, up=norm(p[0] - top) * [1, 1, 0], name="cage"))
    for t, r, w in ((0, .107, .0062), (.5, .094, .0040), (1, .067, .0062))[:3 if detail else 1]:
        a = np.append(six, six[0] + 360)
        out.append(tube(ring(r, z0 - H * t, a), w, "lan_iron", 4, 1.4, caps=False, up=UP, name="cage"))
    # 油の受け皿と、下の尖り
    out.append(revolve([(z0 - H + .004, .058), (z0 - H - .004, .072), (z0 - H - .016, .066), (z0 - H - .030, .036), (z0 - H - .040, .016), (z0 - H - .058, .013), (z0 - H - .088, 0)], top, "lan_iron", UP, sides=10 if detail else 7, name="pan"))
    if flame:                                                                             # 炎: ねじれた 3 枚の舌
        c = top - UP * (FLAME + .055)
        for i, (r, h, tw) in enumerate(((.030, .150, .6), (.022, .110, 2.6), (.020, .095, 4.5))):
            t = lin(0, 1, 7)
            off = .018 if i else .0
            path = c + np.stack([np.cos(tw) * off + .012 * np.sin(t * 4 + tw), np.sin(tw) * off + .010 * np.cos(t * 5 + tw), h * t], 1)
            out.append(tube(path, r * np.interp(t, [0, .15, .35, .7, 1], [.35, .85, 1, .50, .04]), "lan_flame", 6, up=FRONT, caps=False, name="flame"))
    return out


def lantern(rig):
    """左手の握り棒・三つ股の金具・鎖・提灯。提灯は基準姿勢で真下に吊るす (揺れの計算が、垂れた形を基準にするため)。"""
    w = rig["WeaponL"]
    w.deform = True
    X, Y, Z = w.R.T                                                                       # Y = 親指の側、Z = 手の甲の側 (構えでは上)
    c, g = w.head, lin(-.082, .082, 7)
    out = [tube(c + g[:, None] * Y, [.0130, .0150, .0142, .0136, .0142, .0150, .0130], "lan_wood", 7, up=Z, name="grip")]
    ringc = c - Z * .076
    for s in (1, -1):
        out.append(tube([c + Y * .066 * s + Z * .012, c + Y * .071 * s - Z * .012, c + Y * .045 * s - Z * .052, ringc + Z * .006], .0052, "lan_iron", 5, up=X, name="yoke"))
        out.append(revolve([(-.009, .0165), (-.007, .0190), (.007, .0190), (.009, .0165)], c + Y * .066 * s, "lan_iron", Y, X, 8, name="yoke"))
    for p in out:
        p.weight("WeaponL")
    p0 = ringc - Z * .004
    p1 = p0 - UP * CHAIN
    # stiff は「重さ ÷ (2.2 × 長さ)」。この値のときだけ、手がどう傾いても真下に垂れる (骨を 2 本に分けると、短い鎖が逆へ傾いた)
    rig.add_chain("Lamp_", "LeftHand", [p0, p1 - UP * FLAME], stiff=9.8 / (2.2 * (CHAIN + FLAME)), damp=.9, grav=9.8, r=.0, inertia=.25, limit=175, fold=60)
    t = lin(0, 2 * np.pi, 9)
    links = []
    for i in range(4):                                                                    # 向きを 90 度ずつ変えた鎖の輪
        q, d = p0 - UP * (.010 + i * .026), (LEFT if i % 2 else FRONT)
        links.append(tube(q + np.outer(np.cos(t), UP) * .0185 + np.outer(np.sin(t), d) * .0100, .0036, "lan_iron", 4, caps=False, up=np.cross(UP, d), name="chain"))
    out += [p.weight("Lamp_1") for p in links]
    out += [p.weight("Lamp_1") for p in cage(p1)]
    return out


# ---------------------------------------------------------------- 背の油壺・腰の物
def jar(rig):
    c = np.array([0, .345, 1.185])
    rig.add_rider("Jar", "UpperChest", c - UP * .15, c + UP * .15, lag=.10, most=5.0)
    ax = norm([0, .10, 1])
    prof = [(-.185, 0), (-.183, .070), (-.165, .098), (-.09, .138), (.0, .150), (.07, .138), (.115, .104), (.135, .070), (.150, .064), (.158, .076), (.170, .078)]
    out = [revolve(prof, c, "lan_jar", ax, FRONT, 14, name="jar").tint(wet=lambda V: smoothstep(1.05, 1.32, V[:, 2]))]
    # 口をふさぐ油布と、縛った縄
    L = Loft([(i, h, r, r, r) for i, (h, r) in enumerate([(.196, 0), (.194, .040), (.182, .078), (.166, .088), (.150, .076), (.128, .100)])], c, ax, FRONT)
    H, T = np.meshgrid(np.arange(14) * 360 / 14, np.arange(6.0))
    P = L.at(H, T, .010 * np.cos(np.radians(H) * 5 + .6) * (T > 3) + .004 * noise2(H / 30, T, 3))
    P[-1, :, 2] -= .016 * np.abs(noise2(H[-1] / 25, .3, 8))
    out.append(sheet(P, "lan_patch", True, flip=B._grid_flip(P), name="cover").tint(wet=.7))
    ring = lambda r, h, n=15: c + ax * h + np.outer(np.sin(lin(0, 2 * np.pi, n)), LEFT) * r + np.outer(np.cos(lin(0, 2 * np.pi, n)), np.cross(ax, LEFT)) * r
    out.append(tube(ring(.080, .150), .0060, "lan_rope", 4, caps=False, up=ax, name="net"))
    out += [tube(ring(r, h), .0052, "lan_rope", 4, caps=False, up=ax, name="net") for r, h in ((.146, .055), (.142, -.085))]
    for i in range(6):                                                                    # 斜めに渡る網
        a = np.radians(i * 60 + np.array([0, 14, 30, 44, 60]))
        r, h = np.array([.084, .128, .152, .147, .090]), np.array([.145, .092, .0, -.075, -.172])
        p = c + np.outer(h, ax) + np.outer(np.sin(a) * r, LEFT) + np.outer(np.cos(a) * r, np.cross(ax, LEFT))
        out.append(tube(p, .0048, "lan_rope", 4, caps=False, up=norm(p - c), name="net"))
    return [p.weight("Jar") for p in out]


def shell(low=False):
    """投げる玉 1 つ (原点 = 玉の中心、+Z = 首)。油を詰めた素焼きの小壺を、火の付いた油布で巻いてある。"""
    n = 7 if low else 10
    out = [revolve([(-.050, 0), (-.047, .022), (-.030, .043), (-.004, .051), (.022, .045), (.040, .026), (.050, .017), (.064, .018), (.068, .021), (.072, .016), (.072, 0)], [0, 0, 0], "lan_clay", UP, sides=n, name="shell")]
    if low:
        out.append(tube(np.stack([np.sin(lin(0, 2 * np.pi, 8)) * .022, np.cos(lin(0, 2 * np.pi, 8)) * .022, 0 * lin(0, 1, 8) + .054], 1), .0045, "lan_rope", 4, caps=False, up=UP, name="shell"))
        return out
    for i, tilt in enumerate((.35, -.55, .95)):                                          # 斜めに巻いた油布の帯。ここが燃える
        a = lin(0, 2 * np.pi, 17)
        q = np.stack([np.cos(a), np.sin(a) * np.cos(tilt), np.sin(a) * np.sin(tilt)], 1)
        r = np.interp(np.degrees(np.arccos(q[:, 2])), [30, 55, 75, 95, 125, 150, 180], [.056, .051, .049, .051, .053, .051, .048]) + .0025 + .0012 * i
        out.append(tube(q * r[:, None], .0034, "lan_ember", 4, 3.4, caps=False, up=q, name="ember"))
    out.append(tube([[0, 0, .070], [.004, 0, .086], [-.003, .004, .100]], [.011, .010, .003], "lan_ember", 5, up=FRONT, caps=False, name="ember"))
    return out


def waist(rig):
    """腰の右前に提げた投げる玉 3 つと、左前の火消しの蓋。どちらも肩掛けの下から縄で下がる。"""
    out = []
    for a, z, tilt in ((-46, .900, .25), (-62, .845, -.35), (-40, .800, .1)):
        o = norm(ROBE.at(a, z) * [1, 1, 0])
        p = ROBE.at(a, z, .062)
        ax = norm(UP + np.cross(UP, o) * tilt)
        X = ortho(o, ax)
        R = np.stack([np.cross(X, ax), X, ax], 1)
        for q in shell(True):
            q.V = p + q.V @ R.T
            out.append(q.weight("SkirtFR_1"))
        top = ROBE.at(-50, 1.10, .030)
        out.append(tube([top, top * .3 + (p + ax * .06) * .7 + o * .006, p + ax * .055], .0042, "lan_rope", 4, up=o, caps=False, name="cord").weight(lambda V: (lambda k: {"Hips": k, "SkirtFR_1": 1 - k})(smoothstep(.95, 1.04, V[:, 2]))))
    # 火消し: 長い柄の先に、鐘の形の小さな蓋
    a = 40
    o = norm(ROBE.at(a, .8) * [1, 1, 0])
    top, low = ROBE.at(a, 1.00, .024), ROBE.at(a + 3, .560, .050)
    d = norm(low - top)
    one = [tube([top, (top + low) / 2 + o * .004, low], [.0070, .0062, .0066], "lan_iron", 6, up=o, name="snuffer"),
           revolve([(-.020, .006), (-.012, .013), (.004, .017), (.030, .024), (.052, .034), (.066, .044), (.070, .042), (.060, .030), (.030, .012)], low, "lan_iron", d, o, 10, name="snuffer")]
    t = lin(0, 2 * np.pi, 9)
    one.append(tube(top - d * .012 + np.outer(np.cos(t), d) * .018 + np.outer(np.sin(t), np.cross(d, o)) * .013, .0036, "lan_iron", 4, caps=False, up=o, name="snuffer"))
    out += [p.weight("SkirtFL_1") for p in one]
    tie = ROBE.at(a - 2, 1.14, .018)
    out.append(tube([tie, top - d * .020 + o * .004, top - d * .014], .0042, "lan_rope", 4, up=o, caps=False, name="cord").weight(lambda V: (lambda k: {"Hips": k, "SkirtFL_1": 1 - k})(smoothstep(1.03, 1.10, V[:, 2]))))
    return out


# ---------------------------------------------------------------- 付け外しする部品
def salt_growth(rig):
    """部品 Salt: 下ろさない左腕から垂れた、つららのような塩と、肩の塊。"""
    rs = np.random.RandomState(11)
    ua, la = rig["LeftUpperArm"], rig["LeftLowerArm"]
    out = []
    for bone, t0, t1, n, r0 in ((ua, .50, .98, 7, .080), (la, .02, .30, 5, .092)):
        dn = ortho(-UP, bone.dir)
        side = np.cross(bone.dir, dn)
        for i in range(n):
            t = t0 + (t1 - t0) * (i + rs.uniform(.2, .8)) / n
            ln = (.060 + .130 * np.sin(np.pi * (.15 + .8 * rs.rand()))) * (.75 if bone is la and t > .3 else 1)
            hang = .100 * smoothstep(.1, .65, t) if bone is la else .0
            p = bone.head + bone.dir * bone.length * t + dn * (r0 + hang - .018) + side * rs.uniform(-.030, .030)
            out.append(crystal(p, dn + rs.normal(size=3) * .05, ln, .010 + ln * .060, rs).weight(bone.name))
    lumps = []
    for a, t, r in ((96, 9.2, .060), (122, 9.9, .066), (74, 10.2, .048), (106, 10.6, .062), (140, 9.0, .044)):
        p, o = (x[0] for x in on_cowl(a, t, .002)[:2])
        lumps.append(dome(p, o, r, r * .7, "salt", 6, 2, name="salt"))
    for i in range(16):
        a, t = 108 + rs.normal() * 20, 9.9 + rs.normal() * .55
        p = on_cowl(a, t, .032)[0][0]
        ln = .16 * np.exp(-((a - 108) / 26)**2) * rs.uniform(.6, 1.2) + .035
        lumps.append(crystal(p, norm(p * [1, 1, 0]) * .4 + [.1, .25, .9] + rs.normal(size=3) * .22, ln, .008 + ln * .062, rs))
    out.append(join(lumps, "salt").weight(drape))
    return out


def dead_lamps(rig):
    """部品 Lamps: もう起きない仲間の、火の消えた提灯 2 つ。腰の後ろに提げる。"""
    out = []
    for a, z, bone, spin in ((118, .860, "SkirtBL_1", .5), (-124, .930, "SkirtBR_1", 1.4)):
        o = norm(ROBE.at(a, z) * [1, 1, 0])
        top = ROBE.at(a, z, .100)
        for q in cage(np.zeros(3), "lan_dead", False, 0):
            q.V = q.V * .80
            c, s = np.cos(spin), np.sin(spin)
            out.append(type(q).weight(q, bone))
            q.V = top + q.V @ np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]])
        root = ROBE.at(a, 1.16, .020)
        out.append(tube([root, root * .4 + top * .6 + o * .02 + UP * .02, top + UP * .004], .0050, "lan_rope", 4, up=o, caps=False, name="cord").weight(lambda V, b=bone: (lambda k: {"Hips": k, b: 1 - k})(smoothstep(.98, 1.08, V[:, 2]))))
    return out


def held_shell(rig):
    """部品 Shell: 右手に持つ玉。首に付けた縄の輪を握り、玉は親指の側に出る。"""
    b = rig["WeaponR"]
    b.deform = True
    X, Y, Z = b.R.T
    out = shell()
    for p in out:
        p.V = p.V @ np.stack([X, -Z, -Y]) + b.head + Y * .118                              # 首が手の側を向く
    g = lin(-.050, .055, 5)
    out.append(tube(b.head + g[:, None] * Y, [.010, .0125, .0120, .0125, .0140], "lan_rope", 6, up=Z, name="shell"))
    return [p.weight("WeaponR") for p in out]


def build_parts():
    rig = Rig(BUILD)
    rig.girth = 1.05
    body = gown(rig) + cowl() + limbs(rig) + waist(rig)
    return rig, {"Body": body, "Lantern": lantern(rig), "Jar": jar(rig), "Salt": salt_growth(rig), "Lamps": dead_lamps(rig), "Shell": held_shell(rig)}
