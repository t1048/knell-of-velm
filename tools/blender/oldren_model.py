"""沈王オルドレンの形。胸まで潮に浸かった跡を残したまま、大鐘の下に立っている王。

黒に近い青緑の鎧に、灰がかった真鍮の縁。王冠は頭でなく肩に沈み、頭は弔い布で巻かれている。床まで届く幅の広いマント。
鎧・布・腕のどれにも、胸の高さ (TIDE) に潮の乾いた白い線が通る。右手は籠手、左手だけは籠手を外した素手 (外した籠手は左の腰にある)。
部品: Body (体・王冠・両手剣)、Shroud (1 段階目の弔い布。端が胸に垂れて、鐘の舌を隠す)、Bare (2 段階目の頭。濡れた髪と、光の計算をしない影)。
光る所: 胸に埋まった鐘の舌と、そこから走る割れ目 (素材 oldren_tongue)。
王冠・頭・剣は oldren_regalia.py。体を起こした高さは頭の頂で 2.86 m、待機で約 2.8 m。
"""
from functools import partial
import numpy as np
from kov.mathx import norm, ortho, pchip, smoothstep, bump, noise2, fbm, UP, FRONT, LEFT
from kov.mesh import Loft, join, sheet, thick, tube, dome, box, mirror, grid_at, lin, lames, by_joints
from kov import body as B
from kov.materials import cloth, leather
from kov.rig import Build, Rig
from risen_folk_model import crystal, wrap
from salt_lancer_model import seam_glow
import oldren_regalia as R

thick = partial(thick, strip=.3)
K = 1.55                                                     # 主人公の体との大きさの比 (籠手・靴など、寸法の決まった部品に掛ける)
BUILD = Build(thigh=.690, shin=.670, ankle=.150, foot=.190, toe=.110, hip_w=.155, pelvis=.160, spine=.190, chest=.215, upper=.280, neck=.110, head=.340,
              shoulder_w=.365, arm=.460, forearm=.430, hand=.140)
_R = Rig(BUILD)
J = {n: _R[n].head[2] for n in ("Hips", "Spine", "Chest", "UpperChest", "Neck", "Head")}      # 1.528 1.688 1.878 2.093 2.373 2.483
SWORD_TIP, SWORD_BUTT, GRIP2 = R.SWORD_TIP, R.SWORD_BUTT, -.30      # 右手の握りから、刃先・柄頭まで (m)、左手が握る所
HELD = [("WeaponR", "剣先", [(0, SWORD_TIP, 0)])]
TIDE = 1.97                                                  # 潮の線の高さ (胸)


# ---------------------------------------------------------------- 素材
def plate(g, base, bright, dark, salt=(.40, .46, .45), rough=.42, metalness=.55, line=1.0, groove=False, green=None):
    """潮に浸かった板金。wet が .5 を越える所から下が浸かった所で、その境に白い線が残る。くぼみに塩が吹く。"""
    g.lift = .30                                            # 屋内の環境光で、黒い鎧が沈みきらないように
    n1, n2, n3 = g.noise(5, 5), g.noise(40, 4), g.noise(150, 2)
    cav = 1.0 - g.ao
    c = g.mix(dark, base, (n1 * .8 + n2 * .45 - cav * .8).step(.28, .74))
    sunk = (g.wet + (n1 - .5) * .22).clamp()
    low = sunk.step(.50, .60)
    if green:
        c = g.mix(c, green, ((cav * 1.2 + (n1 - .5) * 1.6 + g.wet * .35).step(.40, .85) * n2.step(.34, .60)) * .75)
    if groove:
        ln = g.edge.step(.012, .014) * g.edge.step(.020, .018)
        c = g.mix(c, tuple(x * .3 for x in dark), ln * .8)
    worn = ((g.edge.step(.007, .001) * .8 + g.convex) * n2.step(.32, .58) + (g.wear - .5) * n1.step(.5, .75)).clamp()
    c = g.mix(c, bright, worn * (1.0 - low * .45) * .85)
    band = sunk.step(.49, .53) * sunk.step(.635, .545) * (n2 * .7 + g.noise(13, 4) * .7).step(.52, .82) * line
    bloom = low * (cav * 1.3 + (n2 - .5) * 1.1 + (n1 - .5) * .8).step(.60, 1.10) * .40 * line
    white = (band + bloom).clamp()
    c = g.mix(c, salt, white)
    c = g.mix(c, tuple(x * .3 for x in dark), cav.step(.45, 1.0) * .55)
    r = (rough + (n2 - .5) * .25 + (n3 - .5) * .12 + low * .08 + white * .4 - worn * .1).clamp()
    g.finish(c, r, (metalness - white * .5).clamp(), g.noise(14, 2) * .0030 + n3 * .0003 + white * n2 * .0014)


def mantle(g, dark, light, thread, wet_dark=.62, bands=(), rough=1.0):
    """重い毛織りのマント。潮の線と、裾の近くに 3 本の波の帯 (大鐘の胴と同じ数)、縁に色の抜けた真鍮の糸。"""
    g.lift = .30
    n1, n2 = g.noise(3.5, 5), g.noise(60, 3)
    fib = g.noise(1.0, 3, coord=g.uv, stretch=(150, 20, 1)) * .5 + g.noise(1.0, 3, coord=g.uv, stretch=(20, 150, 1)) * .5
    c = g.mix(dark, light, (n1 * .85 + (fib - .5) * 1.0 + g.ao * .55 - .15).step(.30, .98))
    sunk = g.wet + (n1 - .5) * .42
    c = g.mix(c, tuple(x * wet_dark for x in dark), sunk.step(.50, .74) * .62)
    sep = g.node("ShaderNodeSeparateXYZ")
    g.put(sep.inputs[0], g.pos)
    z = type(g.pos)(g, sep.outputs[2])
    old = n2.step(.30, .54) * (n1 * .8 + .25)
    for z0 in bands:
        d = g.math("ABSOLUTE", z - z0 - g.math("SINE", g.u * 26.0) * .022)
        c = g.mix(c, thread, (d.step(.0125, .0085) * old).clamp())
    c = g.mix(c, thread, (g.edge.step(.022, .026) * g.edge.step(.050, .046) * old * .9).clamp())
    line = sunk.step(.52, .57) * sunk.step(.70, .59) * (n2 * .6 + g.noise(12, 4) * .7).step(.50, .84)
    c = g.mix(c, (.33, .39, .385), line * .85)
    foot = z + (g.noise(6, 3) - .5) * .5
    c = g.mix(c, (.21, .26, .26), foot.step(.30, .16) * foot.step(.02, .13) * (n2 * .6 + g.noise(18, 4) * .6).step(.50, .85) * .6)      # 裾にもう 1 本、床の水の線
    c = g.mix(c, tuple(x * .25 for x in dark), (1.0 - g.ao).step(.35, .95) * .75)
    g.finish(c, (rough + (fib - .5) * .1 - sunk.step(.5, .8) * .16).clamp(), n1 * 0.0, fib * .0018 + g.noise(20, 3) * .0030)


BRASS = dict(base=(.190, .160, .104), bright=(.44, .395, .295), dark=(.056, .050, .038), green=(.062, .118, .104), rough=.46, metalness=.50)
EXTRA = {
    "old_plate": (plate, dict(base=(.0190, .0390, .0470), bright=(.150, .210, .222), dark=(.0070, .0145, .0185))),
    "old_brass": (plate, dict(BRASS, groove=True)),
    "old_brass_s": (plate, BRASS),
    "old_mantle": (mantle, dict(dark=(.0145, .0305, .0370), light=(.0560, .0890, .0985), thread=(.225, .195, .130), bands=(.56, .66, .76))),
    "old_cape": (mantle, dict(dark=(.0190, .0360, .0420), light=(.0760, .1110, .1200), thread=(.225, .195, .130))),
    "old_coat": (cloth, dict(dark=(.0170, .0310, .0360), light=(.0640, .0930, .0990), salt=1.0, wet_dark=.5, rough=1.0, trim=(.150, .130, .086))),
    "old_under": (cloth, dict(dark=(.0090, .0170, .0210), light=(.0300, .0460, .0520), salt=.8, wet_dark=.55, rough=1.0)),
    "old_belt": (leather, dict(dark=(.016, .020, .021), light=(.052, .062, .062), rough=.62)),
    "old_boot": (leather, dict(dark=(.008, .012, .014), light=(.028, .038, .041), rough=.70, stitch=False)),
    "old_grip": (leather, dict(dark=(.020, .026, .030), light=(.075, .088, .092), stitch=False, wrap=.020, rough=.62)),
    "old_skin": (leather, dict(dark=(.090, .118, .114), light=(.225, .272, .258), stitch=False, rough=.58)),
    "old_shroud": (cloth, dict(dark=(.150, .176, .166), light=(.420, .460, .430), wet_dark=.40, salt=.4, rough=1.0)),
    "old_shroud_in": (cloth, dict(dark=(.070, .086, .082), light=(.200, .226, .214), wet_dark=.40, rough=1.0)),
    "old_hair": (leather, dict(dark=(.018, .025, .027), light=(.088, .106, .106), stitch=False, rough=.74)),
    "old_black": (leather, dict(dark=(.001, .001, .002), light=(.002, .002, .003), stitch=False)),
    "old_blade": (plate, dict(base=(.190, .222, .222), bright=(.600, .655, .635), dark=(.050, .066, .070), rough=.36, metalness=.42, line=.9)),
    "old_salt": (R.saltstone, dict(deep=(.200, .270, .285), white=(.640, .700, .685))),
    "old_tongue": (seam_glow, dict(edge=(.010, .020, .025), mid=(.085, .140, .155), core=(.420, .540, .560))),
}
MATERIALS = [*EXTRA]
GLOW = {"oldren_tongue": ["old_tongue"]}
VOID = {"oldren_void": ["old_black"]}
FUSE = ["Crown", "Sword"]
LOOKS = {"first": ("a", ["Shroud"]), "second": ("a", ["Bare"])}

# ---------------------------------------------------------------- 胴 (t = 高さ m)
TORSO = Loft([(z, z, x, f, b, dy, e) for z, x, f, b, dy, e in [
    (1.38, .248, .204, .208, 0, 2.2), (1.52, .256, .210, .210, 0, 2.2), (1.64, .234, .194, .194, 0, 2.2), (1.76, .264, .226, .196, 0, 2.2), (1.90, .326, .272, .216, 0, 2.3), (2.04, .350, .284, .232, 0, 2.3),
    (2.14, .350, .264, .238, 0, 2.3), (2.23, .310, .214, .222, 0, 2.2), (2.30, .235, .166, .190, 0, 2.1), (2.36, .150, .136, .146, .004, 2.0), (2.44, .116, .118, .120, .004, 2.0), (2.54, .106, .108, .110, 0, 2.0)]])


def soak(V):
    """潮に浸かった度合い。TIDE の高さで .6 (素材の側で、ここに白い線が出る)。"""
    return np.clip(.60 + (TIDE - V[:, 2]) / .62, 0, 1)


def trunk(V):
    W, rest = {}, np.ones(len(V))
    for n, j in (("Hips", "Spine"), ("Spine", "Chest"), ("Chest", "UpperChest"), ("UpperChest", None)):
        k = 0 if j is None else smoothstep(J[j] - .075, J[j] + .075, V[:, 2])
        W[n], rest = rest * (1 - k), rest * k
    return W


def necked(V):
    W, k = trunk(V), .8 * smoothstep(J["Neck"] - .02, J["Neck"] + .08, V[:, 2])
    return {**{n: w * (1 - k) for n, w in W.items()}, "Neck": k}


def flat_ring(path, r, mat, up, name, sides=5, aspect=1.0):
    path = np.asarray(path, float).copy()
    path[-1] = path[0]
    return tube(path, r, mat, sides, aspect, caps=False, up=up, name=name)


# 胸の穴: 鐘の輪郭。中に鐘の舌が埋まっている
HOLE_Z = np.array([2.170, 2.150, 2.105, 2.040, 1.965, 1.900, 1.868])
HOLE_W = np.array([.016, .036, .050, .058, .072, .096, .104])
TOP0, BOT0 = 2.232, 1.632


def hole_deg(z, side):
    """穴の縁の角度 (度)。左右でふぞろいに割れている。"""
    w = np.interp(z, HOLE_Z[::-1], HOLE_W[::-1]) * (1 + .13 * noise2(np.asarray(z) * 21, side * 3.0, 5))
    return np.degrees(np.arcsin(w / .345))


def cuirass():
    """胸当て。口の開いた鐘の形で、下の縁が開く。真ん中が内から割れている。"""
    fr = np.array([.075, .19, .33, .48, .63, .78, .90])
    rows = np.concatenate([[TOP0, 2.205], HOLE_Z, [1.825, 1.770, 1.715, 1.672, 1.645, BOT0]])
    v = (TOP0 - rows) / (TOP0 - BOT0)
    H = []
    for z in rows:
        a, b = float(hole_deg(z, 1)), float(hole_deg(z, -1))
        left = np.concatenate([[.55 * a, a], a + (180 - a) * fr])
        right = np.concatenate([[.55 * b, b], b + (180 - b) * fr])
        H.append(np.concatenate([-right[::-1], [0], left, [180]]))
    H = np.array(H)
    A = np.abs(H)
    top = np.interp(A, [0, 24, 40, 66, 90, 118, 150, 180], [TOP0, TOP0, 2.236, 2.178, 2.090, 2.160, 2.250, 2.260])
    bot = np.interp(A, [0, 30, 90, 180], [BOT0 - .025, BOT0, BOT0 + .010, BOT0 + .015])
    Z = top + (bot - top) * v[:, None]
    near = np.maximum(A - np.maximum(hole_deg(rows, 1), hole_deg(rows, -1))[:, None], 0)
    inside = smoothstep(HOLE_Z[0] + .02, HOLE_Z[0] - .02, rows) * smoothstep(HOLE_Z[-1] - .03, HOLE_Z[-1] + .01, rows)
    burst = .026 * np.exp(-(near / 6.0)**2) * inside[:, None] * (1 + .5 * noise2(H / 9, Z * 18, 3))            # 内から押し開かれて、縁がめくれている
    pecs = .020 * bump(A, 48, 26) * bump(Z, 2.06, .10)
    flare = .046 * smoothstep(1.76, 1.632, Z)**1.6
    keel = .018 * np.exp(-A / 11) * smoothstep(1.86, 1.76, Z)
    off = .024 + burst + pecs + flare * (1 - .75 * bump(A, 180, 62)) + keel + .004 * noise2(H / 24, Z * 9, 8)
    P = TORSO.at(H, Z, off)
    r0, r1 = 2, 2 + len(HOLE_Z) - 1
    m = len(fr) + 2                                          # 真ん中の列の番号
    holes = np.zeros((len(rows) - 1, H.shape[1]), bool)
    holes[r0:r1, m - 2:m + 2] = True
    w = lambda V: (lambda k: {"Chest": .8 * (1 - k) + .15 * k, "UpperChest": .2 * (1 - k) + .85 * k})(smoothstep(1.80, 2.10, V[:, 2]))
    out = [thick(P, .013, "old_plate", True, rim=.007, rim_w=.020, flip=B._grid_flip(P), holes=holes, hole_mat="old_plate", name="cuirass").weight(w)]
    for row, r in ((0, .0105), (-1, .0135)):                 # 襟ぐりと裾の真鍮の縁
        q = np.concatenate([P[row], P[row][:1]])
        out.append(flat_ring(q + norm(q * [1, 1, 0]) * .003, r, "old_brass_s", UP, "cuirass", 5, 1.2).weight(w))
    # 胸の上の帯 2 本 (大鐘の帯と同じ形)
    for z0, h in ((1.748, .020),):
        t = np.concatenate([lin(18, 168, 13), lin(192, 342, 13)])
        a = wrap(t)
        q = TORSO.at(t, np.full(len(t), z0), .040)
        out.append(flat_ring(np.vstack([q, q[:1]]), .0085, "old_brass_s", UP, "cuirass", 5, 1.5).weight(w))
    # 穴の奥。壁は鐘の舌に近いほど光る
    U, V = np.meshgrid(lin(-1, 1, 9), lin(0, 1, 9))
    Zc = 2.185 + (1.850 - 2.185) * V
    a = np.where(U > 0, hole_deg(Zc, 1), hole_deg(Zc, -1)) * 1.18
    dep = -.072 * (1 - np.abs(U)**2.4) * np.sin(np.pi * np.clip(V, .03, .97))**.6 + .012
    Q = TORSO.at(U * a, Zc, dep)
    c = sheet(Q, "old_tongue", flip=bool(np.sum(np.cross(Q[4, 5] - Q[4, 4], Q[5, 4] - Q[4, 4]) * FRONT) < 0), name="hollow")
    c.wear = (np.clip(1 - np.abs(U) * .95, 0, 1) * .55 * np.sin(np.pi * np.clip(V, .05, .95))).ravel()
    out.append(c.weight(w))
    # 鐘の舌: 細い軸と、下の重い玉。塩をかぶっている
    y = lambda z: TORSO.at(0, z, 0)[1]
    prof = [(2.182, .012), (2.150, .0165), (2.080, .0185), (2.020, .0215), (1.985, .034), (1.958, .049), (1.930, .0545), (1.902, .047), (1.884, .029), (1.862, .021), (1.846, .013), (1.842, 0)]
    path = np.array([[0, y(z) - .004 - .012 * smoothstep(2.1, 1.93, z), z] for z, _ in prof])
    t = tube(path, [max(r, .001) for _, r in prof], "old_tongue", 10, up=FRONT, name="tongue").density(1.7)
    t.wear = np.full(len(t.V), .95)
    out.append(t.weight(w))
    # 胸当ての上を走る割れ目。舌と一緒に光る
    for pts in (((14, 2.045), (21, 2.075), (25, 2.062), (33, 2.110)), ((17, 1.955), (25, 1.935), (31, 1.945), (40, 1.905), (45, 1.915)), ((-15, 2.010), (-23, 2.030), (-28, 2.012), (-39, 2.036)),
                ((-19, 1.905), (-26, 1.860), (-25, 1.830), (-33, 1.790)), ((9, 1.872), (12, 1.835), (7, 1.805), (10, 1.772)), ((-5, 2.165), (-9, 2.190), (-7, 2.215))):
        s = np.arange(len(pts))
        q = np.array(pts, float)
        fine = lin(0, len(pts) - 1, 2 * len(pts) - 1)
        h, z = np.interp(fine, s, q[:, 0]), np.interp(fine, s, q[:, 1])
        ah = np.abs(h)
        o = .036 + .026 * np.exp(-(np.maximum(ah - 14, 0) / 6.0)**2) * (ah > 8) + .020 * bump(ah, 48, 26) * bump(z, 2.06, .10) + .010 * np.exp(-ah / 11) * smoothstep(1.86, 1.76, z)
        G = TORSO.at(h, z, o)
        k = np.interp(fine, [0, len(pts) - 1], [.0085, .0025])
        T = norm(np.gradient(G, axis=0))
        N = norm(G * [1, 1, 0])
        S = np.cross(T, N) * k[:, None]
        g_ = np.stack([G - S, G + S], 1)
        f = np.cross(g_[0, 1] - g_[0, 0], g_[1, 0] - g_[0, 0])
        p = sheet(g_, "old_tongue", flip=bool(np.dot(f, N[0]) < 0), name="crack").density(1.4)
        p.wear = np.repeat(np.interp(fine, [0, len(pts) - 1], [.55, .22]), 2)
        out.append(p.weight(w))
    rs, salt = np.random.RandomState(5), []                  # 割れた縁に育った塩
    for i in range(22):
        z, s = rs.uniform(1.875, 2.13), rs.choice([-1, 1])
        a = float(hole_deg(z, s)) + rs.uniform(.5, 4)
        p = TORSO.at(s * a, z, .046)
        ln = rs.uniform(.018, .050)
        salt.append(crystal(p, norm(p * [1, 1, 0]) + LEFT * s * .5 + UP * rs.uniform(-.3, .6), ln, .005 + ln * .11, rs, "old_salt", 5))
    out.append(join(salt, "chest_salt").weight(w))
    return [p.tint(wet=soak) if p.name not in ("hollow", "tongue", "crack") else p for p in out]


def torso():
    ths = np.arange(24) * 15.0
    out = []
    for ts, off in ((np.array([1.40, 1.48, 1.56, 1.62, 1.67, 1.72]), 0), (np.array([2.02, 2.10, 2.17, 2.23, 2.28, 2.33, 2.38, 2.43, 2.49, 2.54]), 1)):
        a, z = np.meshgrid(ths, ts)
        f = .010 * np.sin(z * 44 + 2 * noise2(a / 60, z * 3, 5)) + (-.055 * smoothstep(2.20, 2.08, z) if off else 0)
        P = TORSO.at(a, z, f)
        out.append(sheet(P, "old_under", True, flip=B._grid_flip(P), name="under").weight(necked).tint(wet=soak))
    # 腰の重ね帯 3 段。下ほど鐘の口のように開く
    hip = [{"Spine": .75, "Hips": .25}, {"Spine": .3, "Hips": .7}, "Hips"]
    for i, (zt, zb, r0, r1) in enumerate(((1.672, 1.570, .012, .034), (1.596, 1.478, .030, .054), (1.500, 1.372, .046, .084))):
        ts = np.array([0, .12, .55, 1])
        a = np.abs(wrap(ths))
        P = grid_at(TORSO, ths, zt + (zb - zt) * ts, (r0 + (r1 - r0) * ts**1.6)[:, None] * (1 - .85 * bump(a, 180, 66))[None])
        P[..., 2] -= (.026 * bump(a, 0, 26) - .012 * bump(a, 90, 30))[None] * ts[:, None]
        out.append(thick(P, .009, "old_plate", True, rim=.004, rim_w=.014, flip=B._grid_flip(P), name="fauld").weight(hip[i]).tint(wet=soak))
        q = np.concatenate([P[-1], P[-1][:1]])
        out.append(flat_ring(q, .0085, "old_brass_s", UP, "fauld", 4, 1.3).weight(hip[i]).tint(wet=soak))
    # 帯と、大きな輪の留め具
    P = grid_at(TORSO, np.arange(30) * 12.0, [1.655, 1.650, 1.592, 1.587], np.array([.040, .050, .054, .046])[:, None] * (1 - .60 * bump(wrap(np.arange(30) * 12.0), 180, 70)))
    out.append(sheet(P, "old_belt", True, flip=B._grid_flip(P), edge=np.array([0, .005, .005, 0])[:, None] * np.ones(30), name="belt").weight(hip[0]).tint(wet=soak))
    c = TORSO.at(4, 1.620, .066)
    t = np.linspace(0, 2 * np.pi, 15)
    out.append(flat_ring(c + np.stack([np.cos(t) * .050, 0 * t, np.sin(t) * .050], 1), .0100, "old_brass_s", FRONT, "belt", 6).weight(hip[0]).tint(wet=.9))
    out.append(box(c + [.012, -.004, 0], LEFT, UP, FRONT, (.085, .011, .011), "old_brass_s", name="belt").weight(hip[0]).tint(wet=.9))
    return out


# ---------------------------------------------------------------- 腰の布
def skirts(rig):
    """鎧の下の長い上着。前は膝の下まで。前と後ろに分かれ、脇は板金が見える。"""
    top, low = 1.50, .86
    for n, th in (("SkirtFL_", 30), ("SkirtBL_", 142), ("SkirtBR_", -142), ("SkirtFR_", -30)):
        d = np.array([np.sin(np.radians(th)), -np.cos(np.radians(th)), 0])
        p0, f = TORSO.at(th, top, .035), n[5] == "F"
        rig.add_chain(n, "Hips", [p0 + d * .12 * q**.8 + UP * ((low - top) * q) for q in ((0, .5, 1) if f else (0, 1))], z=d, stiff=5.5, damp=5.5, grav=12.0, r=.045, inertia=.16, limit=80 if f else 60, fold=88 if f else 44, lap=1, drape=f)
    sv = [0, .5, 1]
    kw = dict(wet=False, inner="strip", strip=.3)
    fr = B.panel(rig, "old_coat", -60, 60, TORSO, 1.50, .860, ["SkirtFR_", "SkirtFL_"], [-30, 30], sv, .115, 4, 27, 13, amp=.022, off=.030, seed=5, th=.010, ragged=.10, name="coat", **kw)
    bk = B.panel(rig, "old_coat", 104, 256, TORSO, 1.50, .760, ["SkirtBL_", "SkirtBR_"], [142, 218], [0, 1], .070, 5, 25, 11, amp=.022, off=.020, seed=8, th=.010, ragged=.14, name="coat", **kw)
    # 前に重なる細い垂れ (鐘の輪郭の裾)
    tab = B.panel(rig, "old_cape", -21, 21, TORSO, 1.47, .900, ["SkirtFR_", "SkirtFL_"], [-30, 30], sv, .146, 1.5, 11, 12, amp=.006, off=.066, seed=9, th=.010, ragged=.03, point=.05, name="coat", **kw)
    return [p.tint(wet=soak) for p in (fr, bk, tab)]


# ---------------------------------------------------------------- マント
CAPE = np.array([(.205, 2.375), (.285, 2.275), (.338, 2.05), (.372, 1.70), (.412, 1.30), (.466, .85), (.530, .42), (.586, .145), (.670, .036), (.900, .014)])
_L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(CAPE, axis=0), axis=1))])
CAPE_AT = np.array([.02, .17, .36, .62, .868, 1.0])          # 節の位置 (長さの割合)。最後の節だけ床に寝る。背中の節を細かくしないと、かがんだ背が布を突き抜ける
CAPE_COLS = np.array([-.82, -.28, .28, .82])


def cape_at(s, v, lift=0.0):
    """マントの面。s = 横 (-1..1)、v = 肩から先 (長さの割合)、lift = 外向きの足し分。両脇は腕の後ろを通る。"""
    s, v, lift = np.broadcast_arrays(np.asarray(s, float), np.asarray(v, float), np.asarray(lift, float))
    u = _L / _L[-1]
    q = pchip(u, CAPE, v.ravel()).reshape(v.shape + (2,))
    t = pchip(u, np.gradient(CAPE, _L, axis=0), v.ravel()).reshape(v.shape + (2,))
    n = norm(np.stack([-t[..., 1], t[..., 0]], -1))
    ph = np.radians(s * 96)
    half = np.interp(v, [0, .04, .12, .30, .60, .88, 1], [.24, .36, .46, .54, .65, .78, .86])
    edge = np.interp(v, [0, .05, .15, .5, .85, 1], [.075, .125, .190, .215, .215, .340])
    c = np.clip(np.cos(ph), 0, 1)**.8
    N = np.stack([np.sin(ph) * n[..., 0], np.cos(ph) * n[..., 0] + .10 * n[..., 0], n[..., 1]], -1)
    P = np.stack([half * np.sin(ph), edge + (q[..., 0] - edge) * c, q[..., 1] - .030 * np.abs(s)**3 * smoothstep(.3, 0, v)], -1)
    return P + N * lift[..., None]


def cape_fold(S, V, seed=11):
    """太い襞。上は浅く、下へ深くなる。"""
    a = np.interp(V, [0, .05, .2, .55, .84, .93, 1], [.006, .014, .034, .055, .050, .022, .012])
    warp = .60 * noise2(V * 1.6 + 5, S * 2.0, seed) * V + .50 * noise2(S * 2.6, 1.5, seed + 4)
    f = B.pleat((S * .5 + .5) * 7.0 + warp, .8) * (.80 + .45 * noise2(S * 5, V * 1.2, seed + 1)) + .30 * B.pleat((S * .5 + .5) * 16 + warp * 2.4, .8) * (1 - .4 * V)
    return a * (f + .85)


def cape(rig):
    for i, s in enumerate(CAPE_COLS):
        pts = cape_at(np.full(6, s), CAPE_AT, .010)
        pts[-1, 2] = .022
        rig.add_chain(f"Cloak{'ABCD'[i]}_", "UpperChest", pts, z=[np.sin(s * 1.67), np.cos(s * 1.67), .1], stiff=3.4, damp=5.2, grav=13.0, r=.150, inertia=.20, limit=56, fold=56, behind=1, floor=1)
    S, V = np.meshgrid(lin(-1, 1, 51), np.concatenate([lin(0, .84, 21), lin(.875, 1, 6)]))
    end = 1 - .040 * np.abs(noise2(S[0] * 6, .3, 5)) - .030 * np.abs(noise2(S[0] * 17, .3, 6)) - .035 * np.abs(S[0])**3
    end -= .075 * bump(S[0], -.52, .030) + .055 * bump(S[0], .33, .025) + .045 * bump(S[0], .80, .03)       # 裂け目
    V = V * end
    P = cape_at(S, V, cape_fold(S, V))
    P[..., 2] = np.maximum(P[..., 2], .010)
    W = B.cloth_weights(CAPE_COLS, S, V, [f"Cloak{c}_" for c in "ABCD"], rig, CAPE_AT, "UpperChest", .07)
    m = thick(P, .006, "old_mantle", rim=.0025, rim_w=.02, ref=[0, -.3, 1.2], name="cape").weight(B.by_grid(P, W)).tint(wet=soak).density(.72)
    # 肩に重ねた短い布。縁は鐘の裾の形の繰り返し
    S2, V2 = np.meshgrid(lin(-1, 1, 41), lin(0, 1, 7))
    vm = .165 * (1 - .22 * np.abs(S2)**3) - .020 * np.abs(np.sin(S2 * np.pi * 5.5))**6
    Q = cape_at(S2, V2 * vm, cape_fold(S2, V2 * vm) + .012 + .016 * V2)
    c = thick(Q, .007, "old_cape", rim=.002, ref=[0, -.3, 2.0], name="capelet").weight(B.by_grid(Q, B.cloth_weights(CAPE_COLS, S2, V2 * vm, [f"Cloak{c}_" for c in "ABCD"], rig, CAPE_AT, "UpperChest", .07))).tint(wet=.1)
    return [m, c]


# ---------------------------------------------------------------- 手足
def grown(part, small, big):
    """小さい体格で作った部品を K 倍して、同じ骨の付け根に合わせる (骨の向きは体格によらず同じ)。"""
    part.V = (part.V - small.head) * K + big.head
    return part


def arm_w(rig):
    sh, el, wr = (rig["Left" + n].head for n in ("UpperArm", "LowerArm", "Hand"))
    ax, la = rig["LeftUpperArm"].dir, rig["LeftLowerArm"].dir
    base = by_joints([("LeftUpperArm", el, norm(ax + la)), ("LeftLowerArm", wr, la), ("LeftHand", None, None)], .070)

    def w(V):
        W = base(V)
        k = smoothstep(-.08, .08, (V - sh) @ ax)
        W["LeftShoulder"], W["LeftUpperArm"] = (1 - k) * W["LeftUpperArm"], W["LeftUpperArm"] * k
        return W
    return w


def leg_w(rig):
    hip, ul, ll = rig["LeftUpperLeg"].head, rig["LeftUpperLeg"].dir, rig["LeftLowerLeg"]
    base = by_joints([("LeftUpperLeg", ll.head, norm(ul + ll.dir)), ("LeftLowerLeg", rig["LeftFoot"].head, ll.dir), ("LeftFoot", None, None)], .085)

    def w(V):
        W = base(V)
        k = smoothstep(-.08, .08, (V - hip) @ ul)
        W["Hips"], W["LeftUpperLeg"] = (1 - k) * W["LeftUpperLeg"], W["LeftUpperLeg"] * k
        return W
    return w


def shoulder(rig):
    """肩当て。丸い鐘の肩と、下へ重なる板 3 枚。縁は真鍮。王冠の輪の下から出る。"""
    ua, k = rig["LeftUpperArm"], 1.52
    ax = norm(ua.dir + np.array([.10, 0, -.22]))
    up = ortho(UP + LEFT * .25, ax)
    c = ua.head + UP * .010
    ths = np.array([-122, -110, -78, -48, -20, 0, 20, 48, 78, 110, 122.])
    main = Loft([(0, -.070 * k, .020 * k, .018 * k, .01), (.35, -.058 * k, .052 * k, .046 * k, .02), (1, -.030 * k, .081 * k, .073 * k, .05), (1.8, .010 * k, .096 * k, .087 * k, .05), (2.6, .050 * k, .099 * k, .091 * k, .05), (3, .068 * k, .103 * k, .095 * k, .05)], c, ax, up, FRONT)
    a, b = {"LeftShoulder": .42, "LeftUpperArm": .58}, []
    b.append(thick(grid_at(main, ths, [0, .2, .5, 1, 1.5, 2.1, 2.7, 3]), .010, "old_plate", rim=.005, rim_w=.016, ref=c + ax * .02, name="pauldron").weight(a))
    b.append(tube(grid_at(main, ths, [3], .003)[0], .0080, "old_brass_s", 5, 1.2, up=norm(grid_at(main, ths, [3])[0] - c - ax * .1), name="pauldron").weight(a))
    for i in range(3):
        a0, r, fl = (.044 + i * .038) * k, .090 - i * .0045, .020 * k if i == 2 else .005
        L = Loft([(0, a0, r * k, (r - .008) * k, .05), (.6, a0 + .034 * k, (r + .002) * k, (r - .006) * k, .05), (1, a0 + .056 * k, (r + .002) * k + fl, (r - .006) * k + fl, .05)], c, ax, up, FRONT)
        s = lin(-(110 - i * 8), 110 - i * 8, 10)
        w = {"LeftShoulder": .22 - .07 * i, "LeftUpperArm": .78 + .07 * i}
        b.append(thick(grid_at(L, s, [0, .5, .85, 1]), .008, "old_plate", rim=.004, rim_w=.013, ref=c + ax * a0, name="pauldron").weight(w))
        q = grid_at(L, s, [1], .002)[0]
        b.append(tube(q, .0072, "old_brass_s", 4, 1.2, up=norm(q - c - ax * a0), name="pauldron").weight(w))
    for t in (-84, 84):
        p = main.at(t, 2.4, .002)
        b.append(dome(p, p - (c + ax * .07), .015, .011, "old_brass_s", 7, 2, name="pauldron").weight(a))
    return b, main, a


def limbs(rig):
    mini = Rig(Build(**{k: getattr(BUILD, k) / K for k in BUILD.__dataclass_fields__}))
    aw, lw = arm_w(rig), leg_w(rig)
    ua, la, ha, ul, ll, ft = (rig["Left" + n] for n in ("UpperArm", "LowerArm", "Hand", "UpperLeg", "LowerLeg", "Foot"))
    pa, pl = [ua.head - ua.dir * .10, la.head, ha.head], [ul.head + UP * .07, ll.head, ft.head]
    wet_arm = lambda V: np.clip(.60 + (TIDE - .04 - V[:, 2]) / .62, 0, 1)

    def sleeve(end, cuff, seed, hem):
        keys = [(0, .03, .03, .03), (.05, .080, .080, .080), (.13, .112, .106, .112), (.32, .106, .100, .106), (.50, .092, .088, .096), (.58, .088, .082, .090), (max(end, .66), cuff, cuff * .96, cuff)]
        return B.ragged_tube(pa, keys, np.concatenate([[0, .05], lin(.12, end, 12)]), 13, "old_coat", aw, hem, seed, B.wrinkles(.013, [(.42, .14), (.58, .08), (.2, .1)], seed, 8), th=.009, name="sleeve").tint(wet=wet_arm)
    # 右: 籠手と肘当て。左: 袖を肘までたくし上げた素手
    elbow = ortho([.25, 1, .25], norm(ua.dir + la.dir))
    glove = grown(B.gauntlet(mini, "old_plate"), mini["LeftHand"], ha).tint(wet=wet_arm)
    cop = B.cop(la.head - elbow * .022, norm(ua.dir + la.dir), elbow, FRONT, .090, .185, "old_plate", 66, .034, .008, th=.008).weight({"LeftUpperArm": .5, "LeftLowerArm": .5}).tint(wet=wet_arm)
    ring = B.limb_grid([la.head + la.dir * .02, la.head + la.dir * .15, la.head + la.dir * .17], [(0, .082, .078, .080), (1, .080, .076, .078)], 4, 12, bend=.01)
    right = [sleeve(.90, .066, 7, .0), glove, cop, B.hand(rig, "old_boot", detail=0)]
    skin = B.limb_grid(pa, [(.45, .068, .066, .068), (.56, .072, .068, .072), (.64, .076, .070, .073), (.76, .066, .060, .062), (.90, .050, .045, .046), (1, .047, .041, .041)], [.50, .57, .63, .70, .78, .86, .93, 1.0], 12, bend=.05,
                       disp=lambda t, h: .0035 * np.sin(h * 3 + t * 5) * smoothstep(.6, .8, t))
    roll = []
    for d, r, sd in ((.045, .0165, 1), (.010, .0150, 4)):     # たくし上げた袖の重なり
        t = np.linspace(0, 2 * np.pi, 15)
        x = ortho(FRONT, la.dir)
        rr = .086 + .006 * np.sin(t * 3 + sd)
        q = la.head + la.dir * (d + .012 * np.sin(t + sd))[:, None] + np.cos(t)[:, None] * x * rr[:, None] + np.sin(t)[:, None] * np.cross(la.dir, x) * rr[:, None]
        roll.append(flat_ring(q, r, "old_coat", la.dir, "sleeve", 6, 1.3).weight(aw).tint(wet=.75))
    left = [sleeve(.58, .090, 2, .0), *roll, sheet(skin, "old_skin", True, flip=B._grid_flip(skin), name="arm").weight(aw).tint(wet=.4).density(1.2), B.hand(rig, "old_skin").density(1.5)]
    # 脚
    tr = B.limb_grid(pl, [(0, .150, .150, .155), (.18, .158, .158, .160), (.38, .146, .146, .150), (.50, .124, .122, .126), (.60, .112, .104, .122), (.80, .080, .080, .092), (1, .066, .070, .074)], lin(0, 1, 13), 12, disp=B.wrinkles(.014, [(.46, .10), (.60, .08)], 3))
    legs = [sheet(tr, "old_under", True, flip=B._grid_flip(tr), name="trousers").weight(lw).tint(wet=1.0)]
    legs.append(grown(B.boot(mini, "old_boot", "old_boot", "old_plate", top=.33, width=1.16, nu=9, rows=9), mini["LeftFoot"], ft))
    legs[-1].V[:, 2] -= legs[-1].V[:, 2].min()
    legs.append(grown(B.greave(mini, "old_plate"), mini["LeftLowerLeg"], ll))
    legs.append(B.cop(ll.head, norm(ul.dir + ll.dir), FRONT, LEFT, .104, .215, "old_plate", 84, .040, .014, th=.008).weight({"LeftUpperLeg": .45, "LeftLowerLeg": .55}))
    L = Loft([(0, .16, .172, .172, .172), (1, .34, .164, .160, .168), (2, .52, .142, .138, .145), (3, .60, .136, .134, .138)], ul.head, ul.dir, FRONT, LEFT)       # 腿当て
    T, H = np.meshgrid([0, .2, 1, 2, 2.8, 3], lin(-112, 112, 13), indexing="ij")
    legs.append(thick(L.at(H, T, .010 + .012 * bump(H, 0, 16) + .010 * smoothstep(.4, 0, T)), .008, "old_plate", rim=.004, rim_w=.014, ref=ul.head + ul.dir * .35, name="cuisse").weight(lw))
    P = TORSO.at(*np.meshgrid(lin(62, 103, 6), np.array([1.415, 1.39, 1.28, 1.16, 1.075, 1.05])), np.array([.044, .052, .078, .094, .104, .112])[:, None])        # 腰の脇に下がる板
    P[-2:, :, 2] -= (.030 * np.cos(lin(-1.4, 1.4, 6)))[None]
    legs.append(thick(P, .009, "old_plate", rim=.005, rim_w=.016, ref=[.1, 0, 1.2], name="tasset").weight(lambda V: (lambda k: {"Hips": 1 - .6 * k, "LeftUpperLeg": .6 * k})(smoothstep(1.42, 1.15, V[:, 2]))))
    q = P[-1]
    legs.append(tube(q, .0085, "old_brass_s", 5, 1.2, up=norm(q * [1, 1, 0]), name="tasset").weight({"Hips": .4, "LeftUpperLeg": .6}))
    for p in legs[1:]:
        p.tint(wet=1.0)
    pads, main, at = shoulder(rig)
    pads = [p.tint(wet=0) for p in pads]
    return left + legs + pads + [mirror(p) for p in right + legs + pads] + growth(rig, main, at)


def growth(rig, main, at):
    """肩と膝に育った塩。左の肩は、王冠の輪が沈んだ側で、厚い。"""
    rs, out = np.random.RandomState(9), []
    for side, n, size in ((1, 40, 1.0), (-1, 20, .72)):
        c = []
        for i in range(n):
            h, t = 6 * side + rs.normal() * 27, np.clip(1.15 + rs.normal() * .45, .4, 2.6)      # 王冠の輪との境に、固まって育つ
            p, q = main.at(h, t, -.012), main.at(h, t, .10)
            e = np.exp(-(h / 34)**2)
            ln = (.026 + .105 * rs.rand()**2.0 * e) * size
            c.append(crystal(p, norm(q - p) * .8 + UP * .8 + rs.normal(size=3) * .22, ln, .009 + ln * .15, rs, "old_salt", 6 if ln > .06 else 5, flat=rs.rand() < .10))
        p = join(c, "shoulder_salt").weight(at)
        out.append(p if side > 0 else mirror(p))
    kn = rig["LeftLowerLeg"].head
    for side, n in ((1, 15), (-1, 19)):
        c = []
        for i in range(n):
            a, z = np.radians(rs.normal() * 34), rs.normal() * .055
            p = kn + np.array([np.sin(a) * .118, -np.cos(a) * (.128 - .25 * abs(z)), z])
            ln = .018 + .060 * rs.rand()**1.8
            c.append(crystal(p, [np.sin(a), -np.cos(a), .5 + rs.normal() * .3], ln, .008 + ln * .15, rs, "old_salt", 5, flat=rs.rand() < .12))
        p = join(c, "knee_salt").weight({"LeftUpperLeg": .45, "LeftLowerLeg": .55})
        out.append(p if side > 0 else mirror(p))
    return out


def off_glove(rig):
    """外した左の籠手。帯に指の側から挟んである。"""
    mini = Rig(Build(**{k: getattr(BUILD, k) / K for k in BUILD.__dataclass_fields__}))
    p = B.gauntlet(mini, "old_plate")
    h = mini["LeftHand"]
    c = TORSO.at(80, 1.490, .165)
    d = norm(c * [1, 1, 0])
    al = mini.hand["Left"]["along"]
    ba = -mini.hand["Left"]["palm"]                          # 手の甲
    F0 = np.stack([al, ortho(ba, al), np.cross(al, ortho(ba, al))], 1)
    to = norm(UP + d * .10)
    F1 = np.stack([to, ortho(d, to), np.cross(to, ortho(d, to))], 1)
    p.V = (p.V - h.head) @ (F1 @ F0.T).T * K * .96 + c
    p.name = "off_glove"
    return [p.weight({"Hips": .8, "LeftUpperLeg": .2}).tint(wet=1.0)]


def build_parts():
    rig = Rig(BUILD)
    rig.girth = 1.55
    body = torso() + cuirass() + skirts(rig) + cape(rig) + limbs(rig) + off_glove(rig)
    crown = R.crown(rig)
    shroud, bare = R.shroud(rig), R.bare(rig)
    return rig, {"Body": body, "Crown": crown, "Sword": R.held(rig), "Shroud": shroud, "Bare": bare}
