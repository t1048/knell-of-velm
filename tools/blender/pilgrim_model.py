"""無名の巡礼の形。11 歳のままの子ども (身長 1.40 m)。大人の旅の外套を縫い上げて着ていて、袖は指先が隠れる。
高い荷を背負い、遠くでは大人に見える。しゃんと立つ。

荷は 1 つずつ外せる: Pot = 鍋、Blanket = 毛布、Sail = 畳んだ帆布と背負子。減る順は 鍋 → 毛布 → 帆布。杖 (Staff) は体に混ぜる。
よく見ないと分からない違い (文にも台詞にも書かない): 裾と靴だけが乾いていない。外套の折り目に、払い残した塩が薄く残る。
15 年着ているのに、縫い上げが一度も下ろされていない。待機で、胸も肩も動かない (pilgrim_clips.py)。
"""
from functools import partial
import numpy as np
from kov.mathx import norm, ortho, pchip, smoothstep, bump, noise2, UP, FRONT, LEFT
from kov.mesh import Loft, join, sheet, thick, tube, revolve, dome, box, mirror, grid_at, lin, by_joints
from kov import body as B
from kov.materials import cloth, leather, metal, plain, wood
from kov.rig import Build, Rig
from risen_soldier_model import held

thick = partial(thick, strip=.3)
# 頭が大きく、肩が狭く、手足が短い (頭身 5.7)
BUILD = Build(thigh=.290, shin=.285, ankle=.078, foot=.098, toe=.060, hip_w=.066, pelvis=.075, spine=.088, chest=.098, upper=.122, neck=.052, head=.225,
              shoulder_w=.128, arm=.205, forearm=.185, hand=.066)
_R = Rig(BUILD)
HIP, NECK, HEAD = _R["Hips"].head[2], _R["Neck"].head[2], _R["Head"].head[2]     # 0.66、1.04、1.09
SCALE = 1.027                                               # できた形を、待機の姿勢で身長 1.40 m になるよう、骨格ごと拡大する倍率。この文書の寸法は拡大する前の値
STAFF_LOW, STAFF_TOP = -.80, .82                            # 杖の、握りから下の端・上の端まで


# ---------------------------------------------------------------- 素材
def weave(dark, light, **kw):
    return cloth, dict(dark=dark, light=light, **{**dict(rough=.96, wet_dark=.62, salt=.55, weave=.009), **kw})


EXTRA = {
    "pil_coat": weave((.058, .070, .072), (.190, .222, .222)),
    "pil_tuck": weave((.052, .063, .066), (.172, .200, .202), trim=(.34, .37, .36), salt=.7),
    "pil_lining": weave((.040, .046, .050), (.125, .139, .144), salt=0),
    "pil_wrap": weave((.108, .124, .126), (.320, .360, .358), wet_dark=.8, salt=.25),
    "pil_band": weave((.050, .058, .064), (.150, .168, .176), salt=0),
    "pil_mark": (plain, dict(color=(.46, .49, .47), rough=.95)),
    "pil_trousers": weave((.026, .030, .032), (.080, .090, .092), salt=.8),
    "pil_boot": (leather, dict(dark=(.024, .023, .021), light=(.088, .084, .076), rough=.50, stitch=False)),
    "pil_strap": (leather, dict(dark=(.040, .034, .027), light=(.140, .120, .095), rough=.6)),
    "pil_hair": (wood, dict(dark=(.007, .009, .011), light=(.060, .068, .074), rough=.62, crack=.4, fine=2.2)),
    "pil_shade": (leather, dict(dark=(.007, .009, .011), light=(.020, .025, .028), stitch=False, rough=.85)),
    "pil_sail": weave((.150, .154, .140), (.345, .352, .322), salt=.6, weave=.012),
    "pil_blanket": weave((.040, .047, .058), (.124, .142, .166), salt=.2, weave=.016),
    "pil_stripe": weave((.150, .152, .142), (.400, .405, .380), salt=.2, weave=.016),
    "pil_rope": (leather, dict(dark=(.085, .076, .058), light=(.270, .248, .200), stitch=False, wrap=.010, rough=.85)),
    "pil_frame": (wood, dict(dark=(.038, .034, .029), light=(.165, .150, .125), rough=.80, crack=.8)),
    "pil_staff": (wood, dict(dark=(.055, .050, .042), light=(.240, .222, .188), rough=.72, crack=.5, fine=1.4)),
    "pil_pot": (metal, dict(base=(.038, .041, .044), bright=(.24, .25, .25), dark=(.010, .011, .012), rust=(.060, .036, .024), rough=.52, metalness=.8, groove=False, verd=.6)),
}
MATERIALS = [*EXTRA, "void"]
FUSE = ["Head", "Staff"]
LOOKS = {"full": ("a", ["Pot", "Blanket", "Sail"]), "two": ("a", ["Blanket", "Sail"]), "one": ("a", ["Sail"]), "none": ("a", [])}


def wrap(a):
    return (np.asarray(a, float) + 180) % 360 - 180


def damp(V):
    """裾の濡れ。膝の下だけが湿り、その上に薄い塩の線が出る。上は乾いている。"""
    return np.clip(.10 + 1.0 * smoothstep(.36, .15, V[:, 2]), 0, 1)


# ---------------------------------------------------------------- 外套 (体の線を出さない、大人の仕立ての直し)
COAT = Loft([(z, z, x, f, b, dy, e) for z, x, f, b, dy, e in [
    (.18, .262, .205, .225, .010, 2.2), (.40, .232, .178, .200, .008, 2.2), (.58, .204, .152, .172, .006, 2.2), (.70, .182, .134, .148, .004, 2.2), (.80, .176, .128, .140, .004, 2.2),
    (.90, .172, .118, .134, .004, 2.3), (.97, .158, .100, .120, .004, 2.3), (1.015, .118, .080, .096, .004, 2.1), (1.050, .074, .066, .072, .004, 2.0), (1.075, .064, .060, .064, .002, 2.0)]])
BELT = .700


def trunk(V):
    W, rest = {}, np.ones(len(V))
    for n, j in (("Hips", "Spine"), ("Spine", "Chest"), ("Chest", "UpperChest"), ("UpperChest", None)):
        k = 0 if j is None else smoothstep(_R[j].head[2] - .04, _R[j].head[2] + .04, V[:, 2])
        W[n], rest = rest * (1 - k), rest * k
    return W


def coat(rig):
    """上半身と裾。腰は縄で締め、余った丈を腰の上で折り返してかぶせる。裾の上に、縫い上げの折り山が 1 周回る。"""
    ths = np.arange(26) * 360 / 26
    ts = np.array([BELT - .02, BELT, .725, .76, .80, .85, .90, .94, .975, 1.0, 1.02, 1.045, 1.07])
    H, T = np.meshgrid(wrap(ths), ts)
    blouse = .026 * bump(T, .745, .035)                                                  # 縄の上へかぶさる布
    fold = .008 * B.pleat(H / 27 + .4 * noise2(H / 40, T * 5, 3), .8) * smoothstep(.98, .80, T) + .005 * noise2(H / 24, T * 11, 5)
    P = COAT.at(H, T, blouse + fold - .020 * bump(T, BELT, .018))
    P[..., 2] -= .022 * bump(T, .745, .03)
    out = [sheet(P, "pil_coat", True, flip=B._grid_flip(P), name="coat").weight(trunk).tint(wet=damp)]
    # 前の合わせ: 左を上にして、斜めに重ねる
    U, V = np.meshgrid(lin(0, 1, 5), lin(0, 1, 8))
    z = 1.050 - V * .300
    th = -14 + 34 * V + (U - .5) * 26
    P = COAT.at(th, z, .012 + .026 * bump(z, .745, .035) + .006 * (1 - U))
    P[..., 2] -= .020 * bump(z, .745, .03)
    out.append(thick(P, .005, "pil_coat", rim=.001, ref=[0, 0, .9], name="lapel").weight(trunk))
    for i, (y, k) in enumerate(((.955, 26), (.875, 21))):                                # 木の留め具。1 つは紐だけ残る
        p = COAT.at(k, y, .022)
        n = norm(p * [1, 1, 0])
        x = np.cross(UP, n)
        out.append(tube([p - x * .030, p, p + x * .030], .0030, "pil_rope", 4, up=n, name="toggle").weight(trunk))
        if i:
            out.append(tube([p - UP * .020 + n * .006, p + n * .008, p + UP * .020 + n * .006], [.0045, .0075, .0045], "pil_frame", 6, up=n, name="toggle").weight(trunk))
    # 裾
    ph = dict(stiff=9.0, damp=6.0, grav=9.0, r=.03, inertia=.16, limit=70, fold=45)
    for n, a in (("SkirtFL_", 38), ("SkirtFR_", -38), ("SkirtBL_", 140), ("SkirtBR_", -140)):
        pts = [COAT.at(a, z, -.004) for z in (BELT, .46, .20)]
        rig.add_chain(n, "Hips", pts, z=norm(pts[0] * [1, 1, 0]), **ph)
    v = np.array([0, .035, .10, .20, .32, .44, .55, .64, .655, .70, .715, .80, .90, 1.0])      # .655〜.715 が縫い上げの折り山
    ths = np.arange(36) * 10.0
    V, H = np.meshgrid(v, wrap(ths), indexing="ij")
    zz = BELT - .004 + (.175 - BELT) * V
    f = .022 * B.pleat(H / 32.7 + .45 * noise2(np.sin(np.radians(H)) * 2, np.cos(np.radians(H)) * 2 + V, 3), .8) * smoothstep(.05, .9, V) + .007 * noise2(H / 13, V * 5, 8) * V
    tuck = np.interp(v, [0, .64, .655, .70, .715, 1], [0, 0, -.004, .014, .004, .004])[:, None]
    P = COAT.at(H, zz, f + tuck - .018 * smoothstep(.10, 0, V))
    P[-1, :, 2] += .010 * noise2(ths / 19, .4, 6)
    c = np.array([-180, -142, -38, 38, 142, 180.])                                       # 4 列の骨で 1 周を分け合う
    names = ["SkirtBL_", "SkirtBR_", "SkirtFR_", "SkirtFL_", "SkirtBL_", "SkirtBR_"]
    W = {"Hips": 1 - smoothstep(0, .12, V)}
    mid = smoothstep(.36, .64, V)
    for i, n in enumerate(names):
        lo = np.ones_like(H) if i == 0 else np.clip((H - c[i - 1]) / (c[i] - c[i - 1]), 0, 1)
        hi = np.ones_like(H) if i == 5 else np.clip((c[i + 1] - H) / (c[i + 1] - c[i]), 0, 1)
        h = np.minimum(lo, hi)
        if i in (0, 5):
            h = h * .5 * bump(np.abs(H), 180, 30)
        for j, k in (("1", 1 - mid), ("2", mid)):
            W[n + j] = W.get(n + j, 0) + h * k * smoothstep(0, .12, V)
    s = sum(W.values())
    p = thick(P, .006, "pil_coat", True, inner_mat="pil_lining", flip=B._grid_flip(P), name="hem").weight(B.by_grid(P, {k: a / s for k, a in W.items()})).tint(wet=damp)
    nu, q = 36, 8 * 36
    p.mat = ["pil_tuck" if m == "pil_coat" and q <= i < q + 2 * nu else m for i, m in enumerate(p.mat)]        # 折り山は布の表が違い、縫い目が見える
    out.append(p)
    # 腰の縄 2 巻きと、前で垂れる端
    for z0, off, t in ((BELT + .006, -.002, .008), (BELT - .014, .000, -.007)):
        a = lin(0, 360, 19)
        path = COAT.at(a, z0 + t * np.sin(np.radians(a + 60)), off)
        path[-1] = path[0]
        out.append(tube(path, .0075, "pil_rope", 5, caps=False, up=UP, name="rope").weight({"Hips": .7, "Spine": .3}))
    for a, ln in ((14, .16), (20, .12)):
        path = [COAT.at(a, BELT, .008), COAT.at(a - 1, BELT - .05, .020), COAT.at(a + 1, BELT - ln, .026)]
        out.append(tube(path, [.0065, .0065, .0080], "pil_rope", 4, up=FRONT, name="rope").weight(lambda V: {"Hips": smoothstep(.60, .68, V[:, 2]), "SkirtFL_1": 1 - smoothstep(.60, .68, V[:, 2])}))
    return out


# ---------------------------------------------------------------- 袖・手・足
def limbs(rig):
    ua, la, ha = rig["LeftUpperArm"], rig["LeftLowerArm"], rig["LeftHand"]
    h = rig.hand["Left"]
    tip = ha.head + h["along"] * .150 * h["k"] / .75 + h["palm"] * .012                   # 袖口は、握った指の先を越える
    start = ua.head - ua.dir * .055
    base = B.arm_weights(rig)
    # 袖口の先は、手より遅れて揺れる
    drop = norm(h["along"] * .55 - UP * .85)
    c0 = ha.head + h["along"] * .030
    for S, s in (("L", 1), ("R", -1)):
        m = np.array([s, 1, 1])
        rig.add_chain(f"Cuff{S}_", ("Left" if s > 0 else "Right") + "Hand", [c0 * m, (c0 + drop * .10) * m], stiff=16.0, damp=8.0, grav=6.0, r=.012, inertia=.2, limit=60, follow=.7)

    def w(V):
        W = base(V)
        k = smoothstep(-.045, .045, (V - ua.head) @ ua.dir)
        W["LeftShoulder"], W["LeftUpperArm"] = (1 - k) * W["LeftUpperArm"], W["LeftUpperArm"] * k
        low = smoothstep(.02, .085, (V - ha.head) @ h["along"]) * smoothstep(.0, -.045, (V - ha.head) @ h["thumb"]) * .8       # 小指の側 (下) の垂れだけ
        a = W["LeftHand"]
        W["LeftHand"], W["CuffL_1"] = a * (1 - low), a * low
        return W
    keys = [(0, .030, .032, .034), (.07, .058, .060, .066), (.20, .072, .070, .074), (.42, .072, .070, .074), (.60, .072, .068, .074), (.76, .074, .068, .078), (.90, .070, .062, .074), (.97, .058, .048, .062), (1, .050, .038, .054)]
    P = B.limb_grid([start, la.head, ha.head, tip], keys, lin(0, 1, 17), 14, disp=lambda t, a: B.wrinkles(.011, [(.44, .10), (.80, .10), (.12, .08)], 4)(t, a))
    n0 = np.cross(h["along"], h["thumb"])                                                  # 袖口は平たくつぶれる
    for i, f in ((-3, .82), (-2, .62), (-1, .45)):
        o = (P[i] - P[i].mean(0)) @ n0
        P[i] -= n0 * (o * (1 - f))[:, None]
    P[-1] += drop * (.030 * np.clip((P[-1] - tip) @ -h["thumb"] / .05, 0, 1))[:, None]       # 下の側がたるんで長い
    slv = thick(P, .006, "pil_coat", True, inner_mat="pil_lining", flip=B._grid_flip(P), name="sleeve").weight(w).tint(wet=.12)
    m0 = P[-2].mean(0)
    cap = np.stack([m0 + (P[-2] - m0) * f - h["along"] * d for f, d in ((.93, .004), (.55, .010), (.20, .004), (0, .004))])      # 袖の奥は、たぐった布の影。手は見せない
    cap = sheet(cap, "pil_lining", True, flip=not B._grid_flip(P), name="cap").weight(w)
    # 肩の縫い上げ: 二の腕を回る折り山
    P2 = B.limb_grid([start, la.head, ha.head, tip], [(a, x + .010, y + .010, z + .010) for a, x, y, z in keys], [.215, .222, .262, .270], 14)
    P2[0] += (P2[0].mean(0) - P2[0]) * .14
    P2[-1] += (P2[-1].mean(0) - P2[-1]) * .14
    tuck = sheet(P2, "pil_tuck", True, flip=B._grid_flip(P2), name="tuck").weight(w)
    leg = [B.trousers(rig, "pil_trousers", r=.062, rows=9, sides=8).tint(wet=damp), B.boot(rig, "pil_boot", "pil_trousers", top=.215, width=1.06, nu=9, rows=10, cap=True).tint(wet=.8)]
    left = [slv, tuck, cap] + leg
    out = left + [mirror(p) for p in left]
    for p in out[len(left):]:
        if "CuffL_1" in p.W:
            p.W["CuffR_1"] = p.W.pop("CuffL_1")
    return out


# ---------------------------------------------------------------- 頭
def head(rig):
    """大人用の頭巾が、目の上までかぶさっている。折り返しに波の紋。口もとは布で巻き、目の所は影だけ。両脇から、結っていない髪が胸へこぼれる。"""
    h = rig["Head"].head
    L = Loft([(i, z, x, f, b, dy, 2.1) for i, (z, x, f, b, dy) in enumerate([
        (-.050, .056, .054, .062, .004), (-.010, .064, .074, .074, .002), (.030, .077, .092, .088, 0), (.066, .086, .096, .100, 0), (.100, .088, .088, .104, 0), (.150, .084, .084, .100, 0), (.200, .050, .050, .060, 0)])], h, UP, FRONT)
    H, T = np.meshgrid(np.arange(18) * 20.0, np.array([0, .5, 1, 1.5, 2, 2.4, 2.8, 3.1, 3.3, 4, 5, 6]))
    lay = (.0080 * (((T * 1.3 + wrap(H) / 240) % 1)**.7) + .010 * bump(wrap(H), 0, 15) * bump(T, 2.6, .6)) * (T < 3.2)       # 斜めに巻き重ねた段と、鼻の高さ
    P = L.at(wrap(H), T, lay + .004 * (T < 3.2))
    P[..., 2] += (.013 * np.sin(np.radians(H + 25)) - .010 * bump(wrap(H), 0, 60)) * bump(T, 3.1, .8)                  # 上の縁は、ずり落ちて斜め
    p = sheet(P, "pil_wrap", True, flip=B._grid_flip(P), name="wrap")
    p.mat = ["pil_shade" if T.ravel()[list(f)].mean() > 3.15 else m for f, m in zip(p.F, p.mat)]
    nk = lambda V: (lambda k: {"Head": k, "Neck": 1 - k})(smoothstep(h[2] - .045, h[2] + .010, V[:, 2]))
    out = [p.weight(nk).tint(wet=.1)]
    # 頭巾: 深く、柔らかく、後ろへたるむ
    c = np.array([(0, -.124, .092), (0, -.114, .098), (0, -.060, .116), (0, .000, .124), (0, .052, .116), (.004, .092, .090), (.008, .112, .048), (.010, .116, .004), (.010, .110, -.030)])
    rx, rz = np.array([.090, .099, .113, .119, .111, .088, .058, .032, .010]), np.array([.096, .110, .134, .146, .138, .110, .066, .034, .008])
    tan = norm(np.gradient(c, axis=0))
    tan[0] = tan[1] = norm([0, 1, .10])
    a = np.arange(22) * 2 * np.pi / 22
    n = ortho(UP, tan)
    A, I = np.meshgrid(a, np.arange(9.0))
    k = 1 + (.050 * np.sin(A * 3 + I * 1.7 + .6) + .055 * noise2(np.cos(A) * 2 + I * .8, np.sin(A) * 2, 9)) * smoothstep(.5, 2.5, I)
    P = c[:, None] + n[:, None] * (np.cos(A) * rz[:, None] * k)[..., None] + LEFT * (np.sin(A) * rx[:, None] * k)[..., None]
    P[:2, :, 1] -= (.026 * np.clip(np.cos(a), 0, 1)**2)[None]                                        # 目の上へ出るひさし
    P[:2, :, 2] -= (.012 * np.clip(np.cos(a), 0, 1)**2)[None]
    P[:3, :, 0] *= (1 - np.array([.26, .22, .10])[:, None] * np.clip(-np.cos(a), 0, 1)[None])               # 顎の下で合わさる
    P[:2, :, 0] *= .93
    P = P + h
    out.append(thick(P, .006, "pil_coat", True, rim=.002, flip=B._grid_flip(P), name="hood"))
    inn = (P[:4][::-1] - h) * [.93, 1, .95] + [0, .003, .004]
    out.append(sheet(inn + h, "pil_shade", True, flip=not B._grid_flip(inn), name="inside"))
    # 折り返し。前を向くので、額の紋が正面から読める
    wide = .013 + .033 * np.clip(np.cos(a), 0, 1)**1.5
    rad = norm((P[0] - P[0].mean(0)) * [1, 0, 1])
    R = np.stack([P[0] + rad * (wide * f)[:, None] + FRONT * d + np.array([0, .012 * f * f, 0]) for f, d in ((-.02, .002), (.10, .009), (.55, .010), (.95, .006), (1.0, -.004))])
    out.append(sheet(R, "pil_band", True, flip=bool(np.sum(np.cross(R[1, 1] - R[1, 0], R[2, 0] - R[1, 0]) @ FRONT) < 0), name="band"))
    arc = [19, 20, 21, 0, 1, 2, 3]
    lo, hi = R[1][arc], R[3][arc]
    if lo[0, 0] > lo[-1, 0]:
        lo, hi = lo[::-1], hi[::-1]
    for f, w in ((.84, .040), (.52, .031), (.20, .021)):
        q, m = lin(-w, w, 11), lo * (1 - f) + hi * f
        out.append(tube(np.stack([q, np.interp(q, m[:, 0], m[:, 1]) - .0035, np.interp(q, m[:, 0], m[:, 2]) + .0026 * np.sin(q / .040 * 9.4)], 1), .0022, "pil_mark", 3, 1.4, up=FRONT, name="mark"))
    out[1:] = [q.weight("Head").tint(wet=.12) for q in out[1:]]
    # 髪: 結っていない、まっすぐな黒い髪。左が長い
    for s, nme, ln in ((1, "HairL_", .235), (-1, "HairR_", .185)):
        p0 = h + [s * .070, -.098, .030]
        q = [p0, p0 + [s * .012, -.034, -ln * .48], p0 + [s * .016, -.030, -ln]]
        rig.add_chain(nme, "Head", q, stiff=15.0, damp=8.0, grav=6.5, r=.012, inertia=.2, limit=70, fold=50, follow=.7)
        for j, (dx, w, l) in enumerate(((0, .0130, 1), (-.016, .0095, .82), (.013, .0080, .70))):
            t = lin(-.25, 2 * l, 9)
            path = np.stack([np.interp(t, [-.25, 0, 1, 2], [v0, *[v[i] for v in q]]) for i, v0 in enumerate(p0 + [-s * .004, .030, .020])], 1) + np.array([s * dx, .004 * j, 0]) + LEFT * (.003 * np.sin(t * 4 + j))[:, None]
            f = lambda V, z0=p0[2], z1=q[1][2], n=nme: (lambda a, b: {"Head": 1 - a, n + "1": a * (1 - b), n + "2": a * b})(smoothstep(z0 + .010, z0 - .030, V[:, 2]), smoothstep(z1 + .025, z1 - .025, V[:, 2]))
            out.append(tube(path, np.interp(np.arange(9), [0, 3, 6, 8], [.8, 1, .75, .10]) * w, "pil_hair", 5, 1.5, up=FRONT, caps=False, name="hair").weight(f))
    # 首もとの襟巻き
    S = Loft([(0, .016, .074, .080, .084, 0), (1, -.008, .100, .110, .106, 0), (2, -.044, .120, .120, .118, 0), (3, -.078, .112, .100, .112, 0)], h + [0, .004, 0], UP, FRONT)
    H, T = np.meshgrid(np.arange(16) * 22.5, np.array([0, .45, .9, 1.4, 1.9, 2.4, 3]))
    P = S.at(H, T, .010 * np.sin(T * 4.2 + np.radians(H) * 1.0 + 1.5 * noise2(H / 70, T, 4)) + .006 * noise2(H / 25, T * 2, 8))
    P[..., 2] += .016 * np.sin(np.radians(H) + .8)[...] * (T < 2.5)
    out.append(sheet(P, "pil_wrap", True, flip=B._grid_flip(P), name="muffler").weight(lambda V: (lambda k: {"Neck": k * .7, "UpperChest": 1 - k * .7})(smoothstep(h[2] - .075, h[2] + .01, V[:, 2]))))
    # 巻き終わりの端 (揺れる)。左の肩の前へ
    p0 = h + [.060, -.084, -.030]
    q = [p0, p0 + [.010, -.022, -.090], p0 + [.012, -.022, -.185]]
    rig.add_chain("Veil_", "Neck", q, stiff=14.0, damp=8.0, grav=6.0, r=.015, inertia=.2, limit=90, fold=55, follow=.7)
    U, V = np.meshgrid(lin(-1, 1, 5), lin(0, 1, 7))
    P = np.stack([np.interp(V, [0, .5, 1], [x[0] for x in q]) + U * (.024 + .010 * V), np.interp(V, [0, .5, 1], [x[1] for x in q]) - .006 * np.cos(U * 6 + V * 2), np.interp(V, [0, .5, 1], [x[2] for x in q]) + .012 * (1 - V) + .010 * U * V], -1)
    out.append(thick(P, .004, "pil_wrap", ref=[0, .1, h[2]], name="tail").weight(B.by_grid(P, B.cloth_weights([0.0], U * 0, V, ["Veil_"], rig, [0, .5, 1], "Neck", .10))))
    return out


# ---------------------------------------------------------------- 荷 (骨 Pack に付く)
BACK = .160                                                 # 背負子の面の y


def straps():
    """背負子の肩の紐。帆布と一緒に外れる。"""
    out = []
    for s in (1, -1):
        pts = np.array([[.085 * s, .150, .985], [.090 * s, .060, 1.052], [.094 * s, -.040, 1.030], COAT.at(42 * s, .92, .014), COAT.at(66 * s, .82, .018), COAT.at(110 * s, .765, .030)])
        up = np.array([[0, .7, .7], [0, .1, 1], [0, -.6, .8], [.5 * s, -1, .2], [1 * s, -.6, .1], [1 * s, .3, 0]])
        out.append(tube(pchip(np.arange(6), pts, lin(0, 5, 12)), .0050, "pil_strap", 4, 4.0, up=norm(pchip(np.arange(6), up, lin(0, 5, 12))), caps=False, name="strap").weight(trunk))
    return out


def sail():
    """部品 Sail: 背負子と、縦に畳んで縛った帆布。頭より 0.4 m 高い。最後まで残る荷。"""
    out = []
    for s in (1, -1):
        out.append(tube([[.105 * s, BACK, .600], [.108 * s, BACK, .95], [.100 * s, BACK + .008, 1.30], [.096 * s, BACK + .014, 1.47]], [.0115, .0125, .0115, .0100], "pil_frame", 6, up=FRONT, name="frame"))
    for z, w in ((.640, .122), (.860, .122), (1.080, .120), (1.400, .112)):
        out.append(tube([[-w, BACK - .006, z], [0, BACK - .006, z + .004], [w, BACK - .006, z]], .0100, "pil_frame", 5, up=UP, name="frame"))
        for s in (1, -1):
            out.append(tube([[(w - .018) * s, BACK - .020, z - .014], [(w - .018) * s, BACK + .014, z], [(w - .018) * s, BACK - .020, z + .014]], .0050, "pil_rope", 4, up=LEFT, name="lash"))
    # 帆布: 折り畳んだ層が、横と上に見える
    ks = [(1.075, .0, .0, .0), (1.080, .100, .050, .062), (1.14, .148, .060, .096), (1.235, .112, .050, .076), (1.33, .154, .064, .106), (1.44, .150, .066, .104), (1.545, .114, .052, .078), (1.63, .150, .060, .098), (1.715, .128, .052, .080), (1.755, .092, .036, .056), (1.765, 0, 0, 0)]
    L = Loft([(i, z, x, f, b, 0, 2.6) for i, (z, x, f, b) in enumerate(ks)], [0, BACK + .068, 0], UP, FRONT)
    a, t = np.arange(24) * 15.0, np.array([0, 1, 1.5, 2, 2.5, 3, 3.5, 4, 4.5, 5, 5.5, 6, 6.5, 7, 7.5, 8, 9, 10])
    H, T = np.meshgrid(a, t)
    side = smoothstep(.3, .9, np.abs(np.sin(np.radians(H))))
    P = L.at(H, T, (.011 * np.cos(np.radians(H) * 8 + .6 * noise2(H / 40, T, 4)) * side + .010 * B.pleat(H / 33 + .5 * noise2(H / 50, T * .8, 2), .8) * (1 - side) + .008 * noise2(H / 26, T * 1.2, 9)) * ((T > .5) & (T < 9.5)))
    P[..., 0] += .020 * smoothstep(1.2, 1.8, P[..., 2])                                     # 上がわずかに傾く。人が手で積んだ荷
    out.append(sheet(P, "pil_sail", True, flip=B._grid_flip(P), name="sail").tint(wet=.2))
    # 帆桁と、縮帆の短い綱の列。畳んだ布が帆だと分かる
    x0 = .150
    out.append(tube([[x0, BACK + .050, 1.10], [x0 + .012, BACK + .058, 1.45], [x0 + .030, BACK + .066, 1.86]], [.0130, .0145, .0105], "pil_frame", 7, up=FRONT, name="yard"))
    for i, z in enumerate((1.15, 1.27, 1.42, 1.52, 1.68)):
        for a in (150, 205):
            p = L.at(a, np.interp(z, [k[0] for k in ks], np.arange(len(ks))), .004) + [.020 * float(smoothstep(1.2, 1.8, z)), 0, 0]
            o = norm((p - [0, BACK + .068, z]) * [1, 1, 0])
            out.append(tube([p - o * .004, p + o * .012, p + o * .010 - UP * .030, p + o * .006 - UP * (.050 + .012 * (i % 3))], [.0042, .0048, .0040, .0030], "pil_rope", 3, up=LEFT, caps=False, name="reef"))
    for t0, d in ((3.05, 0), (6.05, 1)):
        q = lin(0, 360, 17)
        path = L.at(q, t0 + 0 * q, .006)
        path[:, 0] += .020 * smoothstep(1.2, 1.8, path[:, 2])
        path[-1] = path[0]
        out.append(tube(path, .0065, "pil_rope", 5, caps=False, up=UP, name="lash"))
        k = path[8] + [0, .010, 0]
        out.append(join([dome(k, [0, 1, 0], .013, .010, "pil_rope", 6, 2), tube([k, k + [.018, .012, -.030], k + [.014, .008, -.075]], .0045, "pil_rope", 4, up=[0, 1, 0])], "knot"))
    return [p.weight("Pack") for p in out]


def blanket():
    """部品 Blanket: 帆布の下に横向きに縛った、巻いた毛布。端に渦が見える。"""
    c, r = np.array([0, BACK + .088, .985]), .080
    ks = [(-.196, 0), (-.192, r * .55), (-.196, r * .60), (-.186, r * .97), (-.10, r * 1.03), (-.085, r * .92), (-.07, r * 1.02), (.0, r * 1.04), (.07, r * 1.02), (.085, r * .92), (.10, r * 1.03), (.186, r * .97), (.196, r * .60), (.192, r * .55), (.196, 0)]
    L = Loft([(i, x, a, a, a) for i, (x, a) in enumerate(ks)], c, LEFT, UP)
    P = grid_at(L, np.arange(16) * 22.5, np.arange(15), .0)
    P[..., 2] -= .010 * np.cos((P[..., 0]) / .196 * 1.4)
    p = sheet(P, "pil_blanket", True, flip=B._grid_flip(P), name="blanket")
    p.mat = ["pil_stripe" if i // 16 in (3, 10) else m for i, m in enumerate(p.mat)] if len(p.F) == 14 * 16 else p.mat
    out = [p]
    U, V = np.meshgrid(lin(-.180, .180, 8), lin(0, 1, 4))                                 # 巻き終わりの端
    a = np.radians(200 + 50 * V)
    out.append(thick(np.stack([U, c[1] - np.sin(a) * (r + .010), c[2] - .008 * np.cos(U / .196 * 1.4) + np.cos(a) * (r + .010)], -1), .006, "pil_blanket", ref=c, name="blanket"))
    for x in (-.085, .085):
        q = lin(0, 2 * np.pi, 13)
        out.append(tube(np.stack([0 * q + x, c[1] + np.sin(q) * (r + .004), c[2] - .008 + np.cos(q) * (r + .004)], 1), .0060, "pil_rope", 4, caps=False, up=LEFT, name="lash"))
    return [p.weight("Pack") for p in out]


def pot(rig):
    """部品 Pot: いちばん下に、口を後ろへ向けて吊った鍋。底は一度も焦げていない。歩くと揺れる。"""
    c = np.array([.0, BACK + .070, .800])
    ax = norm([0, 1, -.16])                                                                   # 底が後ろを向く
    rig.add_chain("Pot_", "Pack", [c + [0, -.030, .100], c + [0, .0, -.060]], stiff=9.0, damp=4.0, grav=9.0, r=.03, inertia=.12, limit=16)
    prof = [(-.052, .098), (-.056, .106), (-.050, .110), (-.044, .103), (.010, .112), (.050, .104), (.078, .080), (.088, .040), (.089, 0)]
    out = [revolve(prof, c, "pil_pot", ax, UP, 18, name="pot")]
    out.append(revolve([(-.054, .100), (-.020, .098), (.030, .092), (.040, 0)], c, "pil_pot", ax, UP, 12, name="pot"))
    a = lin(-1.25, 1.25, 11)
    x, y = LEFT, ortho(UP, ax)
    out.append(tube(c - ax * .046 + np.sin(a)[:, None] * .116 * x + (np.cos(a)[:, None] * .128 + .0) * y, .0050, "pil_pot", 5, up=ax, name="grip"))
    out += [dome(c - ax * .046 + s * .108 * x + .036 * y, s * x, .013, .012, "pil_pot", 6, 2, name="ear") for s in (1, -1)]
    k = c - ax * .046 + y * .128
    out.append(join([tube([k + [0, -.030, .030], k + [0, .010, .006], k + [0, -.004, -.012], k + [0, -.030, .014]], .0055, "pil_rope", 4, up=LEFT)], "lash"))
    return [p.weight("Pot_1") for p in out]


def staff():
    """細い長い杖。流木のまっすぐな所を選んだもの。上が二股で、握る所に布を巻いてある。"""
    z = lin(STAFF_LOW, STAFF_TOP, 15)
    x = .009 * np.sin(z * 4.3 + .6) * smoothstep(.04, .30, np.abs(z))
    y = .007 * np.sin(z * 3.1) * smoothstep(.04, .30, np.abs(z))
    r = np.interp(z, [STAFF_LOW, -.3, 0, .5, STAFF_TOP], [.0100, .0125, .0125, .0120, .0105]) * (1 + .06 * np.sin(z * 31))
    out = [tube(np.stack([x, y, z], 1), r, "pil_staff", 7, up=LEFT, name="staff").tint(wet=lambda V: smoothstep(-.45, -.78, V[:, 2]))]
    e = np.array([x[-1], y[-1], STAFF_TOP])
    out.append(tube([e - UP * .040, e + [.020, .004, .018], e + [.034, .006, .070]], [.0085, .0085, .0045], "pil_staff", 6, up=FRONT, name="staff"))
    out.append(tube([e - UP * .020, e + [-.010, 0, .030], e + [-.013, -.002, .062]], [.0100, .0090, .0062], "pil_staff", 6, up=FRONT, name="staff"))
    g = lin(-.075, .085, 9)
    out.append(tube(np.stack([0 * g, 0 * g, g], 1), .0150 + .0012 * (np.arange(9) % 2), "pil_wrap", 7, up=LEFT, name="grip"))
    return out


def build_parts():
    rig = Rig(BUILD)
    rig.girth = .72
    rig.add_rider("Pack", "UpperChest", [0, BACK, .80], [0, BACK, 1.10], lag=.10, most=4.0)
    body = coat(rig) + limbs(rig)
    parts = {"Body": body, "Head": head(rig), "Staff": held(rig, "WeaponR", staff()), "Sail": straps() + sail(), "Blanket": blanket(), "Pot": pot(rig)}
    rig.scale(SCALE, [p for ps in parts.values() for p in ps])
    return rig, parts
