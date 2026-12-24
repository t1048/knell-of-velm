"""鐘割りの形。王に雇われ、街じゅうの小さな鐘を割った石工。最後に割った鐘を背負い、次の仕事を待って立っている。

輪郭は 3 つ: 頭の後ろに立つ割れ鐘 (前から見ると、鐘が頭に見える)、鐘の口より広い肩、床に頭を立てた縦の大槌。
体 (Body)・頭 (Cowl)・鐘 (Bell)・大槌 (Maul) は影を焼くときだけ離し、glb では 1 つのメッシュになる (FUSE)。
鐘の割れ目の内側だけが別の面 (素材 bell_crack)。防げない技の前に、ゲームが赤橙に光らせる。
"""
from functools import partial
import numpy as np
from kov.mathx import norm, ortho, pchip, smoothstep, bump, noise2, fbm, UP, FRONT, LEFT
from kov.mesh import Loft, sheet, thick, tube, revolve, dome, mirror, grid_at, lin, lames, by_joints
from kov import body as B
from kov.materials import cloth, leather, metal, salt, wood
from kov.rig import Build, Rig
from garum_model import strip
from risen_folk_model import crystal, wrap
from risen_soldier_model import chip, held

thick = partial(thick, strip=.3)
K = 1.62                        # 主人公の体との大きさの比 (靴の寸法に使う)
BUILD = Build(thigh=.56, shin=.54, ankle=.13, foot=.205, toe=.130, hip_w=.170, pelvis=.165, spine=.19, chest=.23, upper=.33, neck=.05, head=.28,
              shoulder_w=.45, arm=.50, forearm=.47, hand=.165)
MAUL_TIP, MAUL_BUTT = 1.43, -.53      # 右手の握りから、槌の頭の底と石突きまで (m)
MAUL_C = 1.250                        # 槌の頭の中心
HELD = [("WeaponR", "槌の頭", [(x, MAUL_C + y, z) for x in (-.13, .13) for y in (-.14, .16) for z in (-.38, .38)]), ("WeaponR", "石突き", [(0, MAUL_BUTT, 0)])]      # check_clips.py が床への刺さりを見る点


# ---------------------------------------------------------------- 素材
def dusty(g, fn, dust=.6, tone=(.36, .385, .375), up=.8, **kw):
    """どの素材にも、石の粉と乾いた塩を上からかぶせる。上を向いた所と、まだらな所が白い。"""
    done = g.finish

    def finish(c, r, m, h, *a):
        sep = g.node("ShaderNodeSeparateXYZ")
        g.t.links.new(g.node("ShaderNodeNewGeometry").outputs["Normal"], sep.inputs[0])
        z = type(c)(g, sep.outputs[2])
        n1, n2 = g.noise(7, 5), g.noise(55, 3)
        k = (z * up * .5 + (n1 - .5) * 1.5 + (n2 - .5) * .9 + g.ao * .25 - g.wet * .5).step(.18, .80) * dust
        done(g.mix(c, tone, k), (r + k * .25).clamp(), m * (1.0 - k), h + k * n2 * .0008, *a)
    g.finish = finish
    fn(g, **kw)


BRONZE = dict(base=(.080, .125, .108), bright=(.30, .36, .30), dark=(.026, .040, .038), verdigris=(.090, .190, .160), rough=.55, metalness=.62, groove=False, verd=1.0)
EXTRA = {
    "bb_skin": (dusty, dict(fn=leather, dust=.40, tone=(.20, .235, .24), up=.6, dark=(.014, .026, .033), light=(.040, .068, .082), rough=.62, stitch=False)),
    "bb_jerkin": (dusty, dict(fn=cloth, dust=.32, dark=(.012, .017, .021), light=(.044, .056, .063), wet_dark=.5, quilt=.075, rough=1.0)),
    "bb_skirt": (dusty, dict(fn=cloth, dust=.15, dark=(.012, .017, .021), light=(.044, .056, .063), wet_dark=.5, salt=.8, rough=1.0)),
    "bb_apron": (dusty, dict(fn=leather, dust=.34, dark=(.020, .022, .022), light=(.074, .076, .071), rough=.62)),
    "bb_pad": (dusty, dict(fn=cloth, dust=.70, dark=(.036, .043, .044), light=(.130, .142, .138), wet_dark=.5, weave=.016, rough=1.0)),
    "bb_mask": (dusty, dict(fn=cloth, dust=.35, dark=(.075, .088, .088), light=(.230, .255, .250), wet_dark=.4, salt=.3, rough=1.0)),
    "bb_hide": (dusty, dict(fn=leather, dust=.35, dark=(.018, .021, .022), light=(.060, .068, .068), rough=.55, stitch=False)),
    "bb_trousers": (cloth, dict(dark=(.016, .020, .023), light=(.050, .060, .065), wet_dark=.5, salt=.7, rough=1.0)),
    "bb_boot": (dusty, dict(fn=leather, dust=.22, dark=(.014, .016, .017), light=(.046, .052, .054), rough=.70, stitch=False)),
    "bb_rope": (dusty, dict(fn=leather, dust=.30, dark=(.066, .072, .066), light=(.215, .228, .206), stitch=False, wrap=.022, rough=.70)),
    "bb_cord": (leather, dict(dark=(.056, .062, .058), light=(.180, .196, .176), stitch=False, wrap=.013, rough=.66)),
    "bb_iron": (metal, dict(base=(.044, .051, .058), bright=(.30, .32, .33), dark=(.014, .017, .020), verdigris=(.090, .112, .112), rough=.50, metalness=.82, groove=False, verd=.7)),
    "bb_maul": (dusty, dict(fn=metal, dust=.35, up=.4, base=(.060, .068, .073), bright=(.36, .38, .38), dark=(.018, .022, .025), verdigris=(.080, .165, .140), rough=.52, metalness=.78, groove=False, verd=.95)),
    "bb_face": (metal, dict(base=(.085, .140, .122), bright=(.42, .46, .42), dark=(.030, .046, .044), verdigris=(.095, .215, .180), rough=.48, metalness=.6, groove=False, verd=1.25)),
    "bb_shaft": (wood, dict(dark=(.034, .036, .035), light=(.150, .152, .140), fine=.8, crack=.8)),
    "bb_bell": (metal, BRONZE),
    "bb_bell_in": (metal, dict(BRONZE, base=(.030, .046, .044), bright=(.10, .13, .12), dark=(.008, .012, .013), verdigris=(.036, .075, .066), rough=.7)),
    "bb_core": (leather, dict(dark=(.004, .006, .007), light=(.016, .022, .023), rough=.85, stitch=False)),
}
MATERIALS = [*EXTRA, "salt"]
GLOW = {"bell_crack": ["bb_core"]}
FUSE = ["Cowl", "Bell", "Maul"]

# ---------------------------------------------------------------- 胴 (t = 高さ m)
TORSO = Loft([(z, z, rx, f, b, dy, e) for z, rx, f, b, dy, e in [
    (1.10, .262, .228, .228, 0, 2.2), (1.25, .276, .250, .238, 0, 2.2), (1.38, .284, .292, .228, 0, 2.2), (1.52, .298, .306, .230, 0, 2.2), (1.66, .334, .294, .250, 0, 2.3),
    (1.82, .398, .282, .280, 0, 2.4), (1.97, .438, .262, .296, 0, 2.4), (2.07, .415, .228, .282, .010, 2.3), (2.15, .325, .180, .230, .014, 2.1), (2.21, .200, .142, .164, .010, 2.0), (2.27, .135, .126, .132, .006, 2.0)]])
JOINTS = (("Hips", 1.4135), ("Spine", 1.6035), ("Chest", 1.8335), ("UpperChest", None))


def trunk(V):
    W, rest = {}, np.ones(len(V))
    for n, j in JOINTS:
        k = 0 if j is None else smoothstep(j - .08, j + .08, V[:, 2])
        W[n], rest = rest * (1 - k), rest * k
    return W


def soak(z0=1.3, z1=.25, lo=0.0, hi=1.0):
    return lambda V: np.clip(lo + (hi - lo) * (z0 - V[:, 2]) / (z0 - z1), 0, 1)


def ring_on(at, z, off, tilt=0.0, n=25, span=None):
    """Loft を一周する (か、span の範囲の) 点の列。"""
    t = np.linspace(*(span or (0, 360)), n)
    q = at(t, z + tilt * np.sin(np.radians(t + 40)), off)
    if span is None:
        q[-1] = q[0]
    return q, t


def torso():
    ths, ts = lin(-180, 165, 24), np.array([1.22, 1.30, 1.38, 1.46, 1.54, 1.62, 1.70, 1.79, 1.88, 1.97, 2.05, 2.12, 2.18, 2.25])
    a, z = np.meshgrid(ths, ts)
    f = .020 * np.sin(z * 27 + 1.8 * np.sin(np.radians(a) + .4) + 2.0 * noise2(a / 60, z * 3, 5)) * (.3 + bump(z, 1.58, .13)) + .010 * fbm(a / 50 + 9, z * 4, 3)
    P = grid_at(TORSO, ths, ts, f - .05 * smoothstep(1.31, 1.22, z))
    out = [sheet(P, "bb_jerkin", True, flip=B._grid_flip(P), name="jerkin").weight(trunk)]
    # 前掛けの胸当て
    H, Z = np.meshgrid(lin(-1, 1, 9), np.array([1.36, 1.46, 1.58, 1.70, 1.82, 1.93, 1.98]))
    wid = np.interp(Z, [1.36, 1.70, 1.98], [46, 40, 27])
    out.append(thick(TORSO.at(H * wid, Z, .026 + .010 * noise2(H * 2, Z * 5, 4)), .012, "bb_apron", rim=.003, ref=[0, 0, 1.6], name="apron").weight(trunk))
    t = np.linspace(0, 2 * np.pi, 13)                          # 首に巻いた布 (担ぐ重さで詰め物が開いても、襟の中が見えない)
    out.append(tube(np.stack([np.sin(t) * .168, .012 - np.cos(t) * .160, 2.262 + .012 * np.cos(t)], 1), .058, "bb_jerkin", 6, 1.1, caps=False, up=UP, name="collar").weight({"UpperChest": .55, "Neck": .45}))
    # 広い革帯と、鉄の輪 2 本 (樽の箍のように腹を締める)
    H, Z = np.meshgrid(lin(-180, 165, 24), [1.335, 1.350, 1.440, 1.455])
    P = TORSO.at(H, Z, np.array([.026, .044, .044, .026])[:, None])
    out.append(sheet(P, "bb_hide", True, flip=B._grid_flip(P), name="belt").weight({"Hips": .75, "Spine": .25}))
    for z0, tilt in ((1.365, .010), (1.425, -.008)):
        q, t = ring_on(TORSO.at, z0, .050, tilt)
        out.append(tube(q, .010, "bb_iron", 4, 1.7, caps=False, up=norm(q * [1, 1, 0]), name="belt").weight({"Hips": .75, "Spine": .25}))
    return out


COLS = ["SkirtFL_", "SkirtL_", "SkirtBL_", "SkirtBR_", "SkirtR_", "SkirtFR_"]
COL_TH = [26, 88, 150, 210, 272, 334]


def skirts(rig):
    """胴着の裾 (短く、裂けている) と、膝の下まである革の前掛け。"""
    top = 1.40
    for n, th in zip(COLS, COL_TH):
        F, d = n[5] == "F", np.array([np.sin(np.radians(th)), -np.cos(np.radians(th)), 0])
        p0, low = TORSO.at(th, top, .035), .52 if F else .74
        rig.add_chain(n, "Hips", [p0 + d * (.12 if F else .17) * f**.8 + UP * ((low - top) * f) for f in (0, .5, 1)], z=d, stiff=6.5, damp=5.0, grav=12.5, r=.04, inertia=.18, limit=80 if F else 62, fold=88 if F else 44, lap=1, drape=F)
    sk = B.panel(rig, "bb_skirt", 30, 330, TORSO, 1.41, .76, COLS, COL_TH, [0, .5, 1], .17, 10, 35, 9, amp=.032, off=.030, seed=5, th=.010, wet=False, ragged=.24, inner="strip", name="skirt", strip=.3)
    ap = B.panel(rig, "bb_apron", -44, 44, TORSO, 1.40, .50, ["SkirtFR_", "SkirtFL_"], [-26, 26], [0, .5, 1], .12, 2.6, 13, 10, amp=.020, off=.052, seed=9, th=.012, wet=False, ragged=.08, inner="strip", name="apron", strip=.3)
    return [sk.tint(wet=soak(1.35, .6)), ap.tint(wet=soak(1.0, .3))]


# ---------------------------------------------------------------- 頭: 革の頭巾、目を塞ぐ鉄の帯、石粉よけの布
HEAD = Loft([(z, z, rx, f, b, dy, 2.15) for z, rx, f, b, dy in [
    (2.15, .165, .150, .165, 0), (2.215, .120, .118, .124, 0), (2.27, .130, .146, .128, .002), (2.34, .145, .164, .142, .004), (2.42, .148, .164, .150, .002), (2.49, .128, .142, .135, 0), (2.545, .078, .088, .088, 0), (2.568, 0, 0, 0, 0)]])


def head(rig):
    ths, ts = np.arange(16) * 22.5, np.array([2.15, 2.19, 2.22, 2.27, 2.32, 2.38, 2.44, 2.49, 2.53, 2.555, 2.568])
    a, z = np.meshgrid(ths, ts)
    P = HEAD.at(a, z, .010 * noise2(np.cos(np.radians(a)) * 2, np.sin(np.radians(a)) * 2 + z * 6, 3) * smoothstep(2.565, 2.5, z))
    nw = lambda V: {"Head": smoothstep(2.18, 2.25, V[:, 2]), "Neck": 1 - smoothstep(2.18, 2.25, V[:, 2])}
    out = [sheet(P, "bb_hide", True, flip=B._grid_flip(P), name="hood").weight(nw)]
    # 目の高さを一周する帯と、頭の上を越える帯。どちらも後から打った鋲で留めてある
    H, T = np.meshgrid(ths, [0, .12, .88, 1])
    lo, hi = 2.375 - .030 * bump(wrap(ths), 0, 45), 2.448 + .012 * bump(wrap(ths), 0, 45)
    P = HEAD.at(H, lo + (hi - lo) * T, np.array([.004, .022, .022, .004])[:, None])
    out.append(sheet(P, "bb_iron", True, flip=B._grid_flip(P), name="hood_band").weight("Head"))
    q = np.array([HEAD.at(0, h, .016) for h in (2.44, 2.49, 2.535)] + [np.array([0, 0, 2.584])] + [HEAD.at(180, h, .016) for h in (2.535, 2.49, 2.42)])
    out.append(tube(q, .011, "bb_iron", 4, 2.6, up=norm(q - [0, 0, 2.38]), name="hood_band").weight("Head"))
    for th in (-120, -62, -24, 24, 62, 120):
        p = HEAD.at(th, 2.410, .021)
        out.append(dome(p, p - [0, 0, 2.410], .012, .009, "bb_iron", 6, 2, name="hood_band").weight("Head"))
    # 石粉よけの布: 鉄の帯の下から、あごの前へ重く垂れる。息で口もとがへこむ
    p0 = np.array([0, -.175, 2.32])
    rig.add_chain("Mask_", "Head", [p0, p0 + [0, -.020, -.17], p0 + [0, -.035, -.40]], stiff=8.5, damp=7.0, grav=8.0, r=.03, inertia=.2, limit=80, fold=50, follow=.7)
    H, V = np.meshgrid(lin(-112, 112, 21), lin(0, 1, 9))
    ln = .36 + .17 * bump(H, 6, 40) + .05 * noise2(H / 13, .4, 7) + .07 * noise2(H / 6, .8, 3) - .10 * smoothstep(60, 112, np.abs(H))
    R = np.interp(V, [0, .2, .5, 1], [.168, .180, .192, .214]) + (.008 + .026 * V) * B.pleat(H / 32 + .4 * noise2(H / 50, V * 2, 2), .8) + .008 * noise2(H / 14, V * 3, 5)
    P = np.stack([np.sin(np.radians(H)) * R * .92, -np.cos(np.radians(H)) * R * 1.03, 2.392 - V * ln], -1)
    P[..., 1] += .020 * bump(H, 0, 24) * bump(P[..., 2], 2.285, .035)
    v2 = np.clip((2.32 - P[..., 2]) / .40, 0, 1)
    out.append(thick(P, .007, "bb_mask", ref=[0, 0, 2.3], name="mask").weight(B.by_grid(P, B.cloth_weights([0.0], H, v2, ["Mask_"], rig, [0, .42, 1], "Head", .20))).tint(wet=lambda q: .75 * bump(q[:, 2], 2.27, .09) * smoothstep(-.10, -.16, q[:, 1])))
    q = np.stack([.150 * np.cos(np.radians(t := lin(0, 180, 9))), .004 + .150 * np.sin(np.radians(t)), 2.335 + 0 * t], 1)
    out.append(tube(q, .024, "bb_mask", 5, .8, caps=False, up=UP, name="mask").weight("Head"))
    return out


# ---------------------------------------------------------------- 肩: 鐘を担ぐための詰め物と、鉄の箍
MANTLE = Loft([(i, z, x, f, b, dy, 2.25) for i, (z, x, f, b, dy) in enumerate([
    (2.300, .165, .165, .180, 0), (2.300, .290, .225, .250, 0), (2.275, .520, .285, .300, 0), (2.170, .760, .340, .320, 0), (1.980, .885, .370, .315, 0), (1.800, .905, .375, .300, 0)])])
ROPE_TH = (52, 128)                    # 担ぎ縄が肩を越える所 (前, 後ろ)


def drape(V):
    """肩にかかる物の重み。外側ほど上腕に付いていく。"""
    x, z = np.abs(V[:, 0]), V[:, 2]
    s = np.interp(V[:, 1], [-.10, .22], [.80, .42]) * smoothstep(.30, .66, x)      # 後ろは、腕を前へ上げても羽のように跳ねないよう、腕に付きにくくする
    sh = .55 * smoothstep(.16, .40, x) * (1 - s)
    n = .30 * smoothstep(2.27, 2.31, z) * (1 - s - sh)
    c = smoothstep(1.95, 1.75, z) * .5 * (1 - s - n - sh)
    side = lambda k: {"Left": np.where(V[:, 0] > 0, k, 0), "Right": np.where(V[:, 0] <= 0, k, 0)}
    return {"Neck": n, "Chest": c, "UpperChest": 1 - s - n - c - sh, **{k + "UpperArm": v for k, v in side(s).items()}, **{k + "Shoulder": v for k, v in side(sh).items()}}


def dent(th, t):
    """担ぎ縄の重さで、詰め物がへこむ量。左のほうが深い。"""
    a = np.abs(wrap(th))
    line = np.interp(a, [30, 52, 90, 128, 150], [2.55, 2.05, 1.72, 2.0, 2.4])
    return (.036 + .012 * (wrap(th) > 0)) * bump(t, line, .34) * smoothstep(20, 45, a) * smoothstep(165, 140, a)


def mantle():
    """粗布を何枚も重ねた肩当て。段ごとに縁がほつれ、いちばん上に石の粉が積もっている。"""
    out = []
    for i, (t0, t1, off, gap, seed) in enumerate(((1.9, 4.75, .000, 34, 3), (1.0, 3.55, .030, 26, 8), (.15, 2.35, .056, 18, 5))):
        Q, V = np.meshgrid(lin(0, 1, 27 - 2 * i), lin(0, 1, 7 - i))
        g = np.interp(V, [0, 1], [gap * .5, gap])
        H = g + (360 - 2 * g) * Q
        end = t1 + .16 * noise2(H / 13, .3, seed) + .25 * noise2(H / 45, .6, seed + 1) - .4 * bump(wrap(H), 180, 40)
        T = t0 + (end - t0) * V
        P = MANTLE.at(H, T, off + .020 * V * B.pleat(H / 21 + .5 * noise2(H / 30, T, seed), .8) + .012 * noise2(H / 17, T * 2, seed) - dent(H, T))
        out.append(thick(P, .020, "bb_pad", rim=.004, ref=[0, 0, 1.95], name="mantle"))
    # 肩を締める鉄の箍 (左右 1 本ずつ) と鋲
    for s in (1, -1):
        H, V = np.meshgrid(lin(40, 138, 11), [0, .1, .9, 1])
        T = 2.62 + .46 * V + .10 * np.cos(np.radians(H * 2))
        P = MANTLE.at(H * s, T, np.array([.012, .082, .082, .012])[:, None] - .075 * (smoothstep(56, 40, H) + smoothstep(122, 138, H)))
        out.append(sheet(P, "bb_iron", ref=[s * .45, 0, 1.75], name="hoop"))
        for th in (60, 89, 118):
            p = MANTLE.at(th * s, 2.85 + .10 * np.cos(np.radians(th * 2)), .083)
            out.append(dome(p, p - [0, 0, 1.95], .017, .012, "bb_iron", 6, 2, name="hoop"))
    rs = np.random.RandomState(2)                       # 肩と首の後ろに積もった、割った鐘と石のかけら
    for i in range(11):
        th, t = rs.choice([-1, 1]) * rs.uniform(60, 165), rs.uniform(.8, 2.3)
        p, q = MANTLE.at(th, t, .060), MANTLE.at(th, t, .16)
        n, r = norm(q - p + UP * .05), rs.uniform(.014, .034)
        x = ortho(rs.normal(size=3), n)
        out.append(chip(p + n * r * .3, x, np.cross(n, x), n, (r * 2, r * 1.4, r), "bb_bell" if i % 3 == 0 else "salt", "chips", .35))
    return [p.weight(drape) for p in out]


# ---------------------------------------------------------------- 背負った鐘
BELL_O, BELL_A = np.array([-.030, .705, 1.500]), norm([.11, .07, 1])      # 口の中心と、口から頭への向き。頭が少し左へ傾く
BELL_H, BELL_R = 1.09, .565
BELL = Loft([(h, h * BELL_H, r * BELL_R, r * BELL_R, r * BELL_R) for h, r in [
    (0, .985), (.03, 1.0), (.08, .955), (.18, .835), (.32, .735), (.50, .672), (.68, .640), (.80, .592), (.88, .500), (.94, .355), (.98, .185), (1.0, 0)]], BELL_O, BELL_A, FRONT)
CRACK_H = np.array([0, .055, .10, .17, .24, .32, .40, .49, .58, .67, .76, .84, .90, .95])
CRACK_TH = np.array([203, 199, 190, 197, 205, 193, 199, 187, 195, 186, 193, 184, 190, 186])
CRACK_W = np.array([.120, .088, .056, .050, .044, .040, .033, .030, .024, .020, .015, .011, .007, .003])        # 開きの半分 (m)


def face(P, mat, toward, name):
    """片面の板。toward の側を表にする。"""
    p = sheet(P, mat, flip=False, name=name)
    f = p.F[len(p.F) // 2]
    if np.dot(np.cross(p.V[f[1]] - p.V[f[0]], p.V[f[2]] - p.V[f[0]]), toward) < 0:
        p.F, p.UV = [f[::-1] for f in p.F], [u[::-1] for u in p.UV]
    return p


def bell(rig):
    top = BELL_O + BELL_A * BELL_H
    rig.add_rider("Bell", "UpperChest", BELL_O + BELL_A * BELL_H * .55, top, z=ortho(FRONT, BELL_A), lag=.12, most=4.0)
    rad = lambda h: pchip(BELL.t, BELL.k[:, 1:2], np.atleast_1d(h))[:, 0]
    deg = lambda w, h: np.degrees(w / np.maximum(rad(h), .05))
    hs = np.concatenate([CRACK_H, [.985, 1.0]])
    c, w = np.interp(hs, CRACK_H, CRACK_TH), np.interp(hs, [*CRACK_H, .985], [*CRACK_W, .0])
    half = np.minimum(deg(w, hs), 30)
    Q, _ = np.meshgrid(lin(0, 1, 29), hs)
    H = (c + half)[:, None] + (360 - 2 * half)[:, None] * Q
    nick = -.030 * bump(wrap(H - 95), 0, 9) - .022 * bump(wrap(H + 50), 0, 7) - .018 * bump(wrap(H - 150), 0, 6)        # 口の欠け
    T = hs[:, None] - nick * (hs[:, None] < .01)
    P = BELL.at(H, np.clip(T, 0, 1), .004 * noise2(H / 25, T * 6, 4))
    shell = thick(P, .034, "bb_bell", inner="full", inner_mat="bb_bell_in", flip=False if np.sum(np.cross(P[4, 9] - P[4, 8], P[5, 8] - P[4, 8]) * (P[4, 8] - BELL_O - BELL_A * .3)) > 0 else True, name="bell")
    shell.dens = [.45 if m == "bb_bell_in" else 1.0 for m in shell.mat]
    out = [shell]
    # 割れ目の内側: 奥の面と、両側の壁
    hk = hs[2:-2]
    ck, hw = c[2:-2], half[2:-2]
    back = BELL.at(180, .4, 1.0) - BELL.at(180, .4, 0)
    P = np.stack([BELL.at(ck + s * (hw + deg(.030, hk)), hk, -.040 - .012 * (abs(s) < .5)) for s in lin(-1, 1, 5)], 1)
    out.append(face(P, "bb_core", back, "core"))
    for s in (1, -1):
        P = np.stack([BELL.at(c[:-2] + s * (half[:-2] - deg(.0015, hs[:-2])), hs[:-2], o) for o in (-.003, -.042)], 1)
        side = BELL.at(195 - s * 40, .3) - BELL.at(195 + s * 40, .3)
        out.append(face(P, "bb_core", side, "core"))
    H, V = np.meshgrid(np.arange(12) * 30.0, [1.0, .5, 0.0])                  # 口の奥をふさぐ暗い面 (背中が中へ見えない)
    c0 = BELL_O + BELL_A * BELL_H * .26
    q = c0 + (BELL.at(H, .26, -.030) - c0) * V[..., None]
    out.append(sheet(q, "bb_bell_in", True, ref=c0 + BELL_A, name="bell").density(.4))
    # 枝の割れ目。頭を越えて前へ走る 1 本が、正面からも見える
    for pts, w0 in (([(.955, 185), (.935, 110), (.905, 40), (.865, 2), (.80, 20), (.74, -8), (.66, 8), (.56, -4)], .046), ([(.90, 50), (.84, 66), (.77, 56), (.68, 76), (.58, 66)], .030), ([(.88, 14), (.845, -20), (.79, -32), (.72, -24), (.64, -44)], .034),
                    ([(.40, 200), (.44, 222), (.40, 238), (.47, 256)], .017), ([(.58, 194), (.63, 172), (.60, 158), (.68, 140)], .016), ([(.17, 196), (.20, 174), (.15, 160)], .018), ([(.24, 206), (.21, 226), (.26, 240)], .014)):
        s = lin(0, len(pts) - 1, 3 * len(pts) - 2)
        hq, tq = (np.interp(s, np.arange(len(pts)), [q[i] for q in pts]) for i in (0, 1))
        q = BELL.at(tq + 2.0 * np.sin(s * 9), hq, .009)
        n = norm(BELL.at(tq, hq, .1) - BELL.at(tq, hq, 0))
        t = norm(np.gradient(q, axis=0))
        side = np.cross(t, n) * (w0 * np.interp(s / s[-1], [0, .22, .5, 1], [.30 if pts[0][0] > .95 else 1, 1, .85, .12]) * (1 + .35 * np.sin(s * 11)))[:, None]
        out.append(face(np.stack([q - side - n * .003, q + n * .002, q + side - n * .003], 1), "bb_core", n[1], "core"))
    # 帯 (割れ目で切れている) と、頭の輪
    for h, r in ((.045, .016), (.125, .012), (.665, .012), (.705, .016)):
        a = np.interp(h, hs, half) + 1.0
        q = BELL.at(np.linspace(np.interp(h, hs, c) + a, np.interp(h, hs, c) + 360 - a, 25), h, .004)
        out.append(tube(q, r, "bb_bell", 4, up=BELL_A, name="bands"))
    X, Y = ortho(LEFT, BELL_A), ortho(FRONT, BELL_A)
    out.append(revolve([(-.030, .115), (.012, .100), (.030, .060), (.050, .052), (.058, 0)], top, "bb_bell", BELL_A, sides=10, name="crown"))
    for a in (20, 110, 200, 290):
        d = X * np.cos(np.radians(a)) + Y * np.sin(np.radians(a))
        v = lin(0, 4, 8)
        q = top + np.outer(pchip(np.arange(5), np.array([.095, .125, .105, .055, .0])[:, None], v)[:, 0], d) + np.outer(pchip(np.arange(5), np.array([-.020, .055, .120, .150, .140])[:, None], v)[:, 0], BELL_A)
        out.append(tube(q, .023, "bb_bell", 5, 1.2, up=np.cross(d, BELL_A), name="crown"))
    # 縛り縄 2 巻き。割れ目が開かないように締めてある
    for h, tilt, r in ((.30, .03, .023), (.345, .022, .021), (.585, -.03, .021)):
        t = np.linspace(0, 360, 22)
        q = BELL.at(t, h + tilt * np.sin(np.radians(t)), r * .8)
        q[-1] = q[0]
        out.append(tube(q, r, "bb_rope", 5, caps=False, up=norm(q - BELL_O - np.outer((q - BELL_O) @ BELL_A, BELL_A)), name="lash"))
    rs = np.random.RandomState(9)
    for i in range(14):                                 # 口の縁と左の肩に育った塩
        th, h = (rs.uniform(95, 160), rs.uniform(.02, .10)) if i < 9 else (rs.uniform(60, 120), rs.uniform(.80, .90))
        p, q = BELL.at(th, h, .002), BELL.at(th, h, .1)
        out.append(crystal(p, norm(q - p) + rs.normal(size=3) * .3, rs.uniform(.03, .08), rs.uniform(.010, .018), rs))
    out = [p.weight("Bell") for p in out]
    # 鐘の舌: 縄で吊り直してあり、口の下へ垂れて揺れる
    p0 = BELL_O + BELL_A * BELL_H * .30
    J = [p0, p0 - UP * .28, p0 - UP * .56]
    rig.add_chain("Tongue_", "Bell", J, stiff=4.0, damp=2.2, grav=8.8, r=.0, inertia=.2, limit=40, fold=30)
    w = by_joints([("Tongue_1", J[1], -UP), ("Tongue_2", None, None)], .05)
    out.append(tube([p0 + UP * .05, p0 - UP * .16, p0 - UP * .30], .014, "bb_rope", 5, up=FRONT, name="tongue").weight(w))
    out.append(revolve([(.03, 0), (.028, .020), (.0, .022), (-.16, .026), (-.22, .046), (-.27, .060), (-.31, .052), (-.335, .022), (-.36, .018), (-.365, 0)], p0 - UP * .27, "bb_iron", UP, sides=9, name="tongue").weight(w))
    # ほどけた縄の端
    for n, th, h, ln in (("LashL_", 118, .30, .52), ("LashR_", 236, .33, .40)):
        p, q = BELL.at(th, h, .030), BELL.at(th, h, .13)
        o = norm((q - p) * [1, 1, 0])
        p = p + o * .02
        rig.add_chain(n, "Bell", [p, p - UP * ln * .5 + o * .02, p - UP * ln + o * .04], stiff=5.0, damp=3.4, grav=8.0, r=.02, inertia=.2, limit=100, fold=60, follow=.35)
        zz = np.array([.03, -.08, -.22, -.38, -.55, -.72, -.88, -.97, -1.04]) * ln
        v = p - UP * 0 + np.stack([o * (.025 * np.sin(z * 9) - z * .08) + UP * z for z in zz])
        out.append(tube(v, np.array([.018, .018, .017, .017, .017, .017, .026, .020, .006]), "bb_rope", 5, up=o, name="lash").weight(by_joints([(n + "1", p - UP * ln * .5, -UP), (n + "2", None, None)], .06)))
    return out


def straps():
    """鐘を担ぐ縄。肩の詰め物に食い込み、胸の鉄の輪に集まって、わきの下から鐘へ戻る。"""
    ends = lambda pts: (pts[0], pts[-1])

    def rope(pts, r, n=19):
        pts = np.array([np.asarray(p, float) for p in pts])
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
        q = pchip(s, pts, lin(0, s[-1], n))
        up = norm(q * [1, 1, 0] + UP * .8 * smoothstep(2.05, 2.2, q[:, 2:]))

        def w(V):
            A, D = trunk(V), drape(V)
            k = smoothstep(1.98, 2.12, V[:, 2]) * smoothstep(.12, .3, np.abs(V[:, 0]))                                 # 肩に載っている所は、詰め物と一緒に動く
            b = np.zeros(len(V))
            for e in ends(pts):
                b = np.maximum(b, smoothstep(.20, .05, np.linalg.norm(V - e, axis=1)))
            W = {n: (A.get(n, 0) * (1 - k) + D.get(n, 0) * k) * (1 - b) for n in {*A, *D}}
            return {**W, "Bell": b}
        return tube(q, r, "bb_rope", 4, up=up, name="strap").weight(w)
    out, knot = [], TORSO.at(0, 1.80, .070)
    for s in (1, -1):
        m = lambda th, t, off: MANTLE.at(th * s, t, off)
        for d, r in ((0, .024), (.26, .019)):          # 2 本ずつ
            out.append(rope([BELL.at(s * (112 - 46 * d), .585, .045), m(134, 1.9 + d, .084), m(90, 1.72 + d, .066), m(52, 2.05 + d, .078), m(33, 2.55 + d, .080), TORSO.at(s * 17, 1.96 - .02 * d, .070), knot + [s * .050, 0, .030 - .06 * d]], r))
        out.append(rope([knot + [s * .045, 0, -.035], TORSO.at(s * 26, 1.70, .050), TORSO.at(s * 55, 1.62, .034), TORSO.at(s * 90, 1.60, .030), TORSO.at(s * 118, 1.61, .045), BELL.at(s * 84, .30, .040)], .022, 13))
        for th, h in ((112, .585), (100, .585), (84, .315)):         # 結び目
            p, n = BELL.at(s * th, h, .040), norm(BELL.at(s * th, h, .1) - BELL.at(s * th, h, 0))
            t = np.linspace(0, 2 * np.pi, 7)
            out.append(tube(p + np.outer(np.cos(t) * .034, BELL_A) + np.outer(np.sin(t) * .026, np.cross(BELL_A, n)), .017, "bb_rope", 4, caps=False, up=n, name="strap").weight("Bell"))
    t = np.linspace(0, 2 * np.pi, 15)
    out.append(tube(knot + np.stack([np.cos(t) * .066, -.006 + 0 * t, np.sin(t) * .066], 1), .014, "bb_iron", 6, caps=False, up=FRONT, name="strap").weight({"UpperChest": .4, "Chest": .6}))
    return out


# ---------------------------------------------------------------- 腕と脚
def limbs(rig):
    sh, el, wr = (rig["Left" + n].head for n in ("UpperArm", "LowerArm", "Hand"))
    ax, la = rig["LeftUpperArm"].dir, rig["LeftLowerArm"]
    hip, kn, an = rig["LeftUpperLeg"].head, rig["LeftLowerLeg"].head, rig["LeftFoot"].head
    base = by_joints([("LeftUpperArm", el, norm(ax + la.dir)), ("LeftLowerArm", wr, la.dir), ("LeftHand", None, None)], .080)
    leg_base = by_joints([("LeftUpperLeg", kn, norm(rig["LeftUpperLeg"].dir + rig["LeftLowerLeg"].dir)), ("LeftLowerLeg", an, rig["LeftLowerLeg"].dir), ("LeftFoot", None, None)], .085)

    def arm_w(V):
        W = base(V)
        k = smoothstep(-.09, .09, (V - sh) @ ax)
        W["LeftShoulder"], W["LeftUpperArm"] = (1 - k) * W["LeftUpperArm"], W["LeftUpperArm"] * k
        return W

    def leg_w(V):
        W = leg_base(V)
        k = smoothstep(-.09, .09, (V - hip) @ rig["LeftUpperLeg"].dir)
        W["Hips"], W["LeftUpperLeg"] = (1 - k) * W["LeftUpperLeg"], W["LeftUpperLeg"] * k
        return W
    pa, pl = [sh - ax * .12, el, wr], [hip + UP * .07, kn, an]
    KEYS = [(0, .07, .07, .07), (.10, .128, .122, .128), (.24, .136, .130, .140), (.38, .118, .112, .122), (.50, .100, .096, .106), (.57, .106, .098, .112), (.66, .118, .102, .110), (.76, .104, .092, .098), (.90, .076, .068, .070), (1, .066, .057, .058)]
    muscle = lambda t, h: .008 * np.sin(h * 2 + 1.1) * bump(t, .27, .12) + .007 * np.cos(h * 3 + .6) * bump(t, .68, .10) + .003 * np.sin(h * 5 + t * 30)
    skin = B.limb_grid(pa, KEYS, [0, .07, .14, .21, .29, .37, .44, .50, .56, .62, .69, .76, .83, .90, .96, 1.0], 12, bend=.06, disp=muscle)
    arm = sheet(skin, "bb_skin", True, flip=B._grid_flip(skin), name="arm").weight(arm_w)
    hand = B.hand(rig, "bb_skin", .0128)

    def round_arm(f, off, tilt=0.0, n=12):
        """腕を一周する点の列。f は肩から手首までの割合 (KEYS と同じ)。"""
        t = np.linspace(0, 2 * np.pi, n)
        L = [np.linalg.norm(np.subtract(b, a)) for a, b in zip(pa, pa[1:])]
        d = f * sum(L)
        c, a = (pa[0] + ax * d, ax) if d < L[0] else (el + la.dir * (d - L[0]), la.dir)
        k = np.array(KEYS)
        r = pchip(k[:, 0], k[:, 1:], np.array([f]))[0]
        F = ortho(FRONT, a)
        S = np.cross(a, F)
        q = c + F * (np.cos(t) * (np.where(np.cos(t) > 0, r[1], r[2]) + off))[:, None] + S * (np.sin(t) * (r[0] + off))[:, None] + a * (tilt * np.cos(t + f * 9))[:, None]
        return q, norm(q - c - a * ((q - c) @ a)[:, None])

    def hoop(f, wide, off=.006, tilt=.0):
        q, up = round_arm(f, off, tilt)
        return tube(q, .009, "bb_iron", 4, wide / .009, caps=False, up=up, name="arm_hoop").weight(arm_w)

    def winds(fs, mat, r, asp, off, tilt=.012):
        out = []
        for i, f in enumerate(fs):
            q, up = round_arm(f, off, tilt * (-1)**i)
            out.append(tube(q, r, mat, 4, asp, caps=False, up=up, name="arm_wrap").weight(arm_w))
        return out
    # 左: 前腕に粗布を巻いてある。右: 槌を振る腕。革の籠手を鉄の箍 3 本で締めてある
    left = [arm, hand, hoop(.335, .026)] + winds((.70, .755, .81, .865, .915), "bb_pad", .013, 2.3, .004)
    G = B.limb_grid(pa, [(t, x + .012, f + .012, b + .012) for t, x, f, b in KEYS], [.63, .68, .74, .82, .90, .955], 12, bend=.06, disp=lambda t, h: .004 * np.sin(t * 60 + 1.3 * np.sin(h)))
    right = [arm, hand, hoop(.335, .026), thick(G, .010, "bb_hide", True, rim=.003, flip=B._grid_flip(G), name="bracer").weight(arm_w)] + [hoop(f, .019, .020) for f in (.67, .78, .90)]
    # 脚
    tr = B.limb_grid(pl, [(0, .165, .165, .172), (.15, .180, .180, .182), (.35, .168, .170, .172), (.48, .152, .152, .150), (.56, .152, .148, .160), (.62, .128, .124, .134), (.72, .10, .10, .11)], lin(0, .72, 12), 12, disp=B.wrinkles(.024, [(.46, .10), (.58, .08), (.1, .1)], 3))
    trs = sheet(tr, "bb_trousers", True, flip=B._grid_flip(tr), name="trousers").weight(leg_w).tint(wet=soak(1.2, .4, .1))
    mini = Rig(Build(**{k: getattr(BUILD, k) / K for k in BUILD.__dataclass_fields__}))
    bt = B.boot(mini, "bb_boot", "bb_boot", top=.33, width=1.72, nu=9, rows=8, cap=True)
    o0 = mini["LeftFoot"].head
    bt.V = (bt.V - o0) * K + an + [0, 0, o0[2] * K - an[2]]
    legs = [trs, bt.tint(wet=.8)]
    # すねに巻いた詰め物と、鉄の箍
    sh_ = Loft([(0, 0, .125, .128, .136), (.5, .14, .140, .136, .160), (1, .34, .134, .132, .144)], an + (kn - an) * .13, kn - an, FRONT, LEFT)
    P = grid_at(sh_, np.arange(10) * 36.0, [0, .25, .5, .75, 1], .006 * np.sin(np.arange(5) * 2.2)[:, None])
    legs.append(thick(P, .016, "bb_pad", True, flip=B._grid_flip(P), name="shin").weight(leg_w).tint(wet=soak(.9, .2, .3)))
    for t0 in (.22, .78):
        q, _ = ring_on(lambda th, t, off: sh_.at(th, t, off), t0, .008, 0, 13)
        c = an + (kn - an) * (.13 + t0 * .58)
        legs.append(tube(q, .009, "bb_iron", 4, 2.2, caps=False, up=norm((q - c) * [1, 1, 0]), name="shin").weight(leg_w))
    q = rig["LeftToes"].head                               # つま先の鉄
    c = np.array([q[0], q[1] + .015, .0])
    H, T = np.meshgrid(lin(-78, 78, 9), [0, .1, .9, 1])
    P = np.stack([c[0] + np.sin(np.radians(H)) * (.136 + .008 * T), c[1] - .13 + .13 * T, .024 + np.cos(np.radians(H)) * (.050 + .030 * T)], -1)
    P += np.array([0, .010, .010, 0])[:, None, None] * norm(np.stack([np.sin(np.radians(H)), 0 * H, np.cos(np.radians(H))], -1))
    legs.append(sheet(P, "bb_iron", ref=c, name="toe").weight("LeftFoot"))
    return left + legs + [mirror(p) for p in right + legs]


# ---------------------------------------------------------------- 腰の物: 割った数
def clapper(p, k, w):
    """小さな鐘の舌 1 本。"""
    return [revolve([(0, .010), (-.075, .011), (-.110, .024), (-.135, .028), (-.155, .018), (-.170, 0)], p, "bb_iron", UP, sides=5, name="tally").weight(w)] if k == 0 else \
           [revolve([(0, .008), (-.05, .010), (-.078, .021), (-.098, .022), (-.115, 0)], p, "bb_bell", UP, sides=5, name="tally").weight(w)]


def belongings(rig):
    """割った鐘から抜いた舌を、数えるように縄へ結んで下げている。反対の腰に、のみと楔。"""
    p0 = TORSO.at(66, 1.40, .085)
    d = norm(p0 * [1, 1, 0])
    e = np.cross(UP, d)
    J = [p0, p0 - UP * .24 + d * .03, p0 - UP * .50 + d * .05]
    rig.add_chain("Tally_", "Hips", J, stiff=7.0, damp=4.4, grav=9.0, r=.03, inertia=.2, limit=90, fold=50, follow=.3)
    w = by_joints([("Tally_1", J[1], -UP), ("Tally_2", None, None)], .06)
    out = [tube([p0 + UP * .03, *J[1:2], J[2] - UP * .02], .012, "bb_cord", 5, up=d, name="tally").weight(w)]
    for i in range(6):
        z = -.06 - .068 * i
        out += clapper(p0 + UP * z + d * (.03 - z * .1) + e * (.034 * (-1)**i), i % 2, w)
    for i, (th, ln, r) in enumerate(((-52, .34, .015), (-60, .29, .013), (-69, .38, .018))):        # のみ 3 本
        p = TORSO.at(th, 1.40, .066)
        q = np.array([p + UP * .10, p + UP * .085, p, p - UP * ln * .8, p - UP * ln])
        out.append(tube(q, [r * 1.5, r * 1.6, r, r, r * .5], "bb_iron", 6, up=norm(p * [1, 1, 0]), name="chisel").weight({"Hips": .8, "SkirtR_1": .2}))
    P = TORSO.at(*np.meshgrid(lin(-76, -46, 5), [1.30, 1.355]), np.array([.088, .092])[:, None])
    out.append(thick(P, .010, "bb_hide", ref=[0, 0, 1.3], name="chisel").weight({"Hips": .8, "SkirtR_1": .2}))
    return out


# ---------------------------------------------------------------- 大槌
def maul():
    """原点 = 右手の握り、+Z = 槌の頭、打つ面 = -Y と +Y。頭は石を割る角ばった鉄で、両の面に鐘の緑青がこびりついている。"""
    zz = np.array([-.50, -.46, -.40, -.30, -.24, -.16, -.12, .0, .12, .16, .30, .50, .70, .90, 1.02, 1.12])
    r = np.interp(zz, [-.50, -.47, -.44, -.26, -.12, .12, .20, .60, 1.12], [.036, .034, .0296, .0296, .0290, .0290, .036, .038, .042])
    path = np.stack([.005 * np.sin(zz * 2.1), .007 * np.sin(zz * 1.3 + .4) * smoothstep(.2, .7, np.abs(zz)), zz], 1)
    Y = np.array([0, 1., 0])
    out = [tube(path, r, "bb_shaft", 9, up=Y, caps=False, name="shaft").tint(wear=.7)]
    for z0, z1 in ((-.46, -.24), (-.14, .14)):                    # 握りの革巻き
        g = lin(z0, z1, 6)
        out.append(tube(np.stack([0 * g, 0 * g, g], 1), .0305, "bb_cord", 9, up=Y, name="grip").tint(wear=.8))
    out.append(revolve([(-.53, 0), (-.528, .030), (-.518, .046), (-.475, .049), (-.46, .036)], [0, 0, 0], "bb_iron", UP, sides=10, name="butt"))
    for i in range(3):                                            # 割れた柄を締める縄
        t = np.linspace(0, 2 * np.pi, 11)
        out.append(tube(np.stack([np.cos(t) * .043, np.sin(t) * .043, .62 + .028 * i + .006 * np.sin(t)], 1), .013, "bb_rope", 5, caps=False, up=UP, name="lash"))
    # 頭: 四角い断面。打つたびに縁がめくれて広がった
    L = Loft([(i, y, hx, hz, hz, 0, 5.0) for i, (y, hx, hz) in enumerate([
        (-.405, .128, .134), (-.395, .150, .158), (-.365, .164, .172), (-.325, .158, .166), (-.285, .142, .150), (-.12, .138, .146), (0, .150, .160), (.12, .138, .146), (.285, .142, .150), (.325, .156, .164), (.365, .160, .168), (.395, .146, .154), (.405, .124, .130)])],
        [0, 0, MAUL_C], Y, UP, LEFT)
    ths = np.array([0, 24, 38, 45, 52, 66, 90, 114, 128, 135, 142, 156, 180, 204, 218, 225, 232, 246, 270, 294, 308, 315, 322, 336.])
    T = np.arange(13)
    H, TT = np.meshgrid(ths, T)
    P = L.at(H, TT, .010 * noise2(H / 24, TT * 1.7, 6) - .016 * bump(H, 45, 14) * bump(TT, 2, 1.2) - .020 * bump(H, 218, 12) * bump(TT, 10, 1.1))
    out.append(sheet(P[1:-1], "bb_maul", True, flip=B._grid_flip(P), name="head"))
    for i, j, s in ((0, 1, -1), (-1, -2, 1)):                      # 打つ面
        c = P[i].mean(0)
        rows = np.stack([P[j], P[i], c + (P[i] - c) * .55 + Y * s * .004, np.repeat((c - Y * s * .004)[None], len(ths), 0)])
        out.append(sheet(rows, "bb_face", True, flip=None, ref=[0, 0, MAUL_C], name="head"))
    for y in (-.205, .205):                                       # 鉄の帯
        a = np.interp(y, [-.285, -.12, .12, .285], [4, 5, 7, 8])
        q = np.stack([L.at(ths, a, 0) * [1, 0, 1] + Y * (y + d) + (L.at(ths, a, o) - L.at(ths, a, 0)) for d, o in ((-.034, .002), (-.030, .016), (.030, .016), (.034, .002))])
        out.append(sheet(q, "bb_iron", True, flip=B._grid_flip(q), name="band"))
        for th in (0, 90, 180, 270):
            p = L.at(th, a, .015) * [1, 0, 1] + Y * y
            out.append(dome(p, p - [0, y, MAUL_C], .018, .012, "bb_iron", 6, 2, name="band"))
    out.append(revolve([(-.02, .060), (.0, .066), (.018, .060), (.022, .044), (.026, .0)], [0, 0, MAUL_C + .155], "bb_shaft", UP, sides=8, name="wedge"))      # 柄の先と楔
    out.append(chip([0, 0, MAUL_C + .184], [1, 0, 0], [0, 1, 0], [0, 0, 1], (.016, .085, .014), "bb_iron", "wedge"))
    for s in (1, -1):                                             # 頭から柄へ下りる鉄の帯
        q = np.array([[s * .052, 0, MAUL_C - .140], [s * .048, 0, MAUL_C - .24], [s * .045, 0, MAUL_C - .40], [s * .036, 0, MAUL_C - .43]])
        out.append(tube(q, .008, "bb_iron", 4, 3.2, up=np.array([1., 0, 0]), name="band"))
    rs = np.random.RandomState(12)                                # 面と帯に食い込んだ鐘のかけら
    for i in range(12):
        s, x, z = rs.choice([-1, 1]), rs.uniform(-.11, .11), rs.uniform(-.11, .11)
        out.append(crystal([x, s * .392, MAUL_C + z], [x * 2, s, z * 2], rs.uniform(.030, .060), rs.uniform(.014, .026), rs, "bb_face", 4))
    return out


def build_parts():
    rig = Rig(BUILD)
    rig.girth = 1.62
    body = torso() + skirts(rig) + mantle() + limbs(rig) + belongings(rig)
    b = bell(rig)
    return rig, {"Body": body + straps(), "Cowl": head(rig), "Bell": b, "Maul": held(rig, "WeaponR", maul())}
