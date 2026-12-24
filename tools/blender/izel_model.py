"""塩の聖女イゼルの形。墓所の歌い手の頭: 首元まで閉じた白い祭服の、細く長い縦の線。12 人の歌い手が塩の像になった後も、一人で三つまで歌っている。

左の半身が、裾から塩に置き換わっている: 祭服の細い襞が、塩の像 (statue_choir) と同じ太い 5 本の襞に変わり、腰・腕・肩・顔の布の左まで上っている。左の肩はその重さで下がる。
頭の後ろの冠は、13 本の塩の結晶が半円に開く。12 本が歌い手、折れた 1 本が本人。槍兵の塩 (風に流れた、ふぞろいな塊) と違い、向きも長さもそろう。
両手の塩の刃 (部品 Blades) は骨 BladeR・BladeL に付く。骨の拡大率で、手から伸ばす・しまう (0 = 無い、1 = 全部)。しまった手も、指まで作ってある。
布の先へ向かって、白から暗い青緑へ沈む。真鍮・暖色・光る所は無い。

体を起こした高さは頭の頂で 2.13 m、待機で 2.10 m。冠の先は 2.4 m 台。
"""
from functools import partial
import numpy as np
from kov.mathx import norm, ortho, pchip, rot, smoothstep, bump, noise2, fbm, UP, FRONT, LEFT
from kov.mesh import Loft, border_distance, join, sheet, thick, tube, dome, mirror, grid_at, lin
from kov import body as B
from kov.materials import leather
from kov.rig import Build, Rig
from risen_folk_model import crystal, wrap
from salt_lancer_model import crust, shell

thick = partial(thick, strip=.3)
BUILD = Build(thigh=.520, shin=.510, ankle=.095, foot=.125, toe=.070, hip_w=.084, pelvis=.105, spine=.135, chest=.155, upper=.180, neck=.115, head=.255,
              shoulder_w=.158, arm=.330, forearm=.305, hand=.090)
BLADE_TIP = 1.05                                            # 握りの中心から刃の先まで (m)
HELD = [("WeaponR", "右の刃の先", [(0, BLADE_TIP, 0)]), ("WeaponL", "左の刃の先", [(0, BLADE_TIP, 0)])]        # check_clips.py が床への刺さりを見る点


def make_rig():
    """この相手の骨格。左手も刃を握るので、WeaponL の +Y を右手と同じく柄の向きにする (盾の持ち方のままだと、刃が 18 度ずれる)。clips の側もこれを使う。"""
    r = Rig(BUILD)
    h = r.hand["Left"]
    r.add("WeaponL", "LeftHand", h["C"], h["C"] + h["handle"] * .12, -h["palm"], deform=False)
    return r


_R = make_rig()
J = {n: _R[n].head[2] for n in ("Hips", "Spine", "Chest", "UpperChest", "Neck", "Head")}      # 1.144 1.249 1.384 1.539 1.719 1.834


# ---------------------------------------------------------------- 素材
LIFT = .55                                                  # 遮蔽の下限。聖堂は環境光だけなので、焼いた遮蔽 (平均 0.52) のままだと、いちばん白いはずの人が、平らな塩の像より暗く写った


def pale(g, **kw):
    """槍兵と同じ塩の殻の、遮蔽を浅くした物。"""
    g.lift = LIFT
    crust(g, **kw)


def vestment(g, white, shade, deep, trim=None, rough=.96, salt=.6):
    """白い薄布。wet = 裾へ近いほど 1 で、青緑へ沈む。沈む境に、潮の乾いた線が残る。"""
    g.lift = LIFT
    n1, n2 = g.noise(4, 4), g.noise(60, 3)
    fib = g.noise(1.0, 3, coord=g.uv, stretch=(230, 12, 1))
    c = g.mix(shade, white, (g.ao * .55 + (fib - .5) * .55 + (n1 - .5) * .55 + .22).step(.18, .84))
    if trim:
        c = g.mix(c, trim, g.edge.step(.010, .012) * g.edge.step(.019, .017) * n2.step(.20, .42) * .55)
    sink = (g.wet + (n1 - .5) * .34 + (fib - .5) * .10).clamp()
    c = g.mix(c, deep, sink.step(.02, 1.02))
    line = sink.step(.60, .66) * sink.step(.80, .70)
    c = g.mix(c, tuple(x * .55 for x in white), (line * (n2 * .6 + g.noise(17, 4) * .6).step(.46, .80) * salt).clamp())
    c = g.mix(c, tuple(x * .22 for x in deep), (1.0 - g.ao).step(.50, 1.0) * .55)
    g.finish(c, (rough + (fib - .5) * .12 - sink * .10).clamp(), n1 * 0.0, fib * .0011 + g.noise(24, 3) * .0018)


def prism(g, deep, white, rough=.32):
    """澄んだ塩の結晶。面は冷たく、稜と先が白い。長い向きに、育った跡の細い筋が走る (殻の塩のようなひびは無い)。"""
    g.lift = LIFT
    n1, n2 = g.noise(9, 3), g.noise(70, 3)
    line = g.noise(1.0, 3, coord=g.uv, stretch=(150, 3, 1))
    c = g.mix(deep, white, (g.ao * .42 + g.convex * .75 + (n1 - .5) * .80 + (line - .5) * .55 + .10).step(.10, .92))
    c = g.mix(c, tuple(x * .45 for x in deep), (1.0 - g.ao).step(.45, 1.0) * .6)
    g.finish(c, (rough + (n2 - .5) * .35 + (line - .5) * .2).clamp(), n1 * 0.0, line * .0010 + n2 * .0004)


W0, W1, DEEP = (.830, .868, .842), (.560, .620, .612), (.011, .036, .044)
TEAL = (.030, .080, .092)
EXTRA = {
    "izl_linen": (vestment, dict(white=W0, shade=W1, deep=DEEP)),
    "izl_edge": (vestment, dict(white=W0, shade=W1, deep=DEEP, trim=TEAL)),
    "izl_veil": (vestment, dict(white=(.850, .885, .862), shade=(.620, .680, .672), deep=(.016, .048, .057), rough=1.0)),
    "izl_wrap": (vestment, dict(white=(.660, .710, .690), shade=(.320, .375, .376), deep=DEEP, salt=.2)),
    "izl_mark": (vestment, dict(white=TEAL, shade=(.012, .034, .041), deep=DEEP, salt=0)),
    "izl_under": (vestment, dict(white=(.040, .082, .092), shade=(.012, .032, .039), deep=(.006, .018, .023), salt=.2)),
    "izl_cord": (leather, dict(dark=(.150, .190, .190), light=(.480, .530, .515), stitch=False, wrap=.010, rough=.9)),
    "izl_crust": (pale, dict(deep=(.360, .430, .438), white=(.820, .860, .840), stain=(.085, .140, .150), rough=.60)),
    "izl_crystal": (prism, dict(deep=(.440, .530, .545), white=(.880, .915, .900))),
}
MATERIALS = [*EXTRA]
LOOKS = {"saint": ("a", ["Blades"]), "bare": ("a", [])}


# ---------------------------------------------------------------- 重み
def trunk(V):
    W, rest = {}, np.ones(len(V))
    for n, j in (("Hips", "Spine"), ("Spine", "Chest"), ("Chest", "UpperChest"), ("UpperChest", None)):
        k = 0 if j is None else smoothstep(J[j] - .05, J[j] + .05, V[:, 2])
        W[n], rest = rest * (1 - k), rest * k
    return W


TOP, MID, LOW = 1.13, .60, .028                              # 裾の揺れ骨の節の高さ
COLS = {"SkirtFL_": 24, "SkirtL_": 86, "SkirtBL_": 150, "SkirtBR_": -150, "SkirtR_": -86, "SkirtFR_": -24}       # 前の 2 列は脚の真ん前に置く (外へ離すと、踏み出した脚が裾の間から抜ける)


def skirt_w(H, Z):
    """祭服の重み。TOP より下を、1 周 6 列の骨で分け合う。"""
    H, Z = np.broadcast_arrays(wrap(H), np.asarray(Z, float))
    k0, mid = smoothstep(TOP + .05, TOP - .11, Z), smoothstep(MID + .12, MID - .12, Z)
    W = {n: w.reshape(Z.shape) * (1 - k0) for n, w in trunk(np.stack([0 * Z, 0 * Z, Z], -1).reshape(-1, 3)).items()}
    names = sorted(COLS, key=COLS.get)
    a = np.array([COLS[n] for n in names], float)
    for i, n in enumerate(names):
        d = wrap(H - a[i])
        h = np.where(d >= 0, 1 - d / ((a[(i + 1) % 6] - a[i]) % 360), 1 + d / ((a[i] - a[i - 1]) % 360)).clip(0, 1)
        W[n + "1"], W[n + "2"] = h * k0 * (1 - mid), h * k0 * mid
    return W


def drape(V):
    """肩掛けの重み。肩の外側は上腕に付いて上がる (灯持ちの肩掛けと同じ考え方)。"""
    x, z = np.abs(V[:, 0]), V[:, 2]
    on = smoothstep(J["Neck"] + .06, J["Neck"] - .055, z)
    s = .84 * smoothstep(.05, .34, x) * on
    b = .60 * smoothstep(.02, .20, x) * (1 - s) * on
    n = .4 * smoothstep(J["Neck"] - .035, J["Neck"] + .025, z) * (1 - s - b)
    c = .40 * smoothstep(J["UpperChest"] + .06, J["UpperChest"] - .10, z) * (1 - s - b - n)
    L, R = V[:, 0] > 0, V[:, 0] <= 0
    return {"Neck": n, "Chest": c, "UpperChest": 1 - s - n - c - b, "LeftUpperArm": s * L, "RightUpperArm": s * R, "LeftShoulder": b * L, "RightShoulder": b * R}


def deep(V):
    """裾へ向かって沈む度合い。腰までは白いまま残す (暗い所で見える白い線の長さになる)。"""
    return np.clip((1.06 - V[:, 2] - .06 * noise2(V[:, 0] * 7, V[:, 1] * 7, 4)) / 1.0, 0, 1)**1.15


# ---------------------------------------------------------------- 祭服 (首から床まで 1 枚)
ROBE = Loft([(z, z, x, f, b, dy, e) for z, x, f, b, dy, e in [
    (.03, .305, .285, .300, 0, 2.1), (.30, .262, .236, .262, 0, 2.1), (.60, .228, .190, .226, 0, 2.1), (.90, .198, .162, .192, 0, 2.1), (1.10, .172, .140, .160, 0, 2.1), (1.22, .150, .120, .134, 0, 2.2),
    (1.33, .124, .100, .108, 0, 2.2), (1.44, .134, .112, .114, 0, 2.3), (1.56, .150, .118, .122, 0, 2.3), (1.64, .146, .106, .118, 0, 2.2), (1.70, .098, .080, .090, 0, 2.0), (1.75, .066, .066, .070, 0, 2.0)]])
SALTED = 106                                                # 塩に覆われた側の真ん中の角度 (左のやや後ろ)


def salted(H, half):
    return smoothstep(half + 14, half - 6, np.abs(wrap(np.asarray(H, float) - SALTED)))


def pleats(H, Z):
    """細い縦の襞 24 本。腰の紐で絞られ、裾へ深くなる。塩の下に隠れる所は浅い。"""
    v, q = np.clip((1.26 - Z) / 1.22, 0, 1), np.radians(H)
    a = np.where(Z > 1.32, .0045 * smoothstep(1.32, 1.42, Z), .0035 + .022 * v**.85) * (1 - .65 * salted(H, 55))
    return a * (B.pleat(H / 15 + .42 * noise2(np.sin(q) * 1.6, np.cos(q) * 1.6 + v * .7, 3), .75) + .5) + .012 * v * noise2(np.sin(q) * 1.8, np.cos(q) * 1.8 + 3, 8)


def gown(rig):
    for n, a in COLS.items():
        f = n[5] == "F"
        pts = [ROBE.at(a, z, .004) for z in (TOP, MID, LOW)]
        rig.add_chain(n, "Hips", pts, z=norm(pts[0] * [1, 1, 0]), stiff=7.0, damp=9.0 if f else 5.5, grav=16.0 if f else 13.5, r=.035, inertia=.15, limit=50 if f else 38, fold=60 if f else 40, lap=1, floor=1)      # 前に drape は付けない: 膝の先で折ると、脚の当たりと取り合って裾が腰まで跳ねた
    z = np.array([1.74, 1.70, 1.64, 1.56, 1.48, 1.41, 1.355, 1.30, 1.23, 1.14, 1.04, .92, .80, .67, .54, .42, .30, .19, .11, .053])
    ths = np.arange(96) * 3.75
    H, Z = np.meshgrid(wrap(ths), z)
    P = ROBE.at(H, Z, pleats(H, Z))
    P[-1, :, 2] += np.abs(noise2(ths / 13, .4, 6)) * .022
    out = [thick(P, .005, "izl_edge", True, flip=B._grid_flip(P), name="gown").weight(B.by_grid(P, skirt_w(H, Z))).tint(wet=deep)]
    # 腰の紐 2 巻き。右の前に、結び目 12 の端が下がる (歌い手 12 人)
    for z0, off, tilt in ((1.338, .015, .006), (1.318, .016, -.005)):
        t = np.linspace(0, 360, 21)
        p = ROBE.at(t, z0 + tilt * np.sin(np.radians(t + 40)), off)
        p[-1] = p[0]
        out.append(tube(p, .0072, "izl_cord", 5, caps=False, up=UP, name="cord").weight({"Spine": .6, "Chest": .4}))
    p0 = ROBE.at(-36, 1.322, .030)
    o = norm(p0 * [1, 1, 0])
    ln = .62
    dn = norm(o * .20 - UP)
    rig.add_chain("Cord_", "Spine", [p0, p0 + dn * ln * .5, p0 + dn * ln], z=o, stiff=9.0 / (2.2 * ln), damp=4.0, grav=9.0, r=.030, inertia=.08, limit=42, fold=30, follow=.4)
    w = lambda V: (lambda k, m: {"Spine": 1 - k, "Cord_1": k * (1 - m), "Cord_2": k * m})(smoothstep(.0, .07, (p0 - V)[:, 2]), smoothstep(.24, .38, (p0 - V)[:, 2]))
    s = lin(0, ln, 14)
    knots = [dome(p0 + LEFT * 0, o, .022, .016, "izl_cord", 7, 2), tube(p0 + s[:, None] * dn, .0050, "izl_cord", 5, up=o)]
    for i in range(12):
        c = p0 + dn * (.075 + i * .044)
        knots.append(tube([c - dn * .010, c, c + dn * .010], [.0055, .0115, .0055], "izl_cord", 6, up=o))
    tail = p0 + dn * ln
    knots += [tube([tail - dn * .01, tail + dn * .05 + ortho([k, .4, 0], dn) * .010], [.0055, .0030], "izl_cord", 4, up=o) for k in (-1, .1, 1)]
    out.append(join(knots, "cord").weight(w))
    return out + stole()


def stole():
    """前に垂れる細い帯 2 本。先は鐘の裾の形に開く。横線は、歌った数。左右とも三つで、四つ目の所は空いている。"""
    out, hem = [], .50
    for s in (1, -1):
        U, V = np.meshgrid(lin(-1, 1, 7), lin(0, 1, 24))
        Z = 1.62 + (hem + (.05 if s > 0 else 0) - 1.62) * V
        half = .027 + .006 * V + .018 * smoothstep(.94, 1.0, V)
        mid = .034 + .030 * smoothstep(1.35, 1.0, Z) + .012 * V
        F = lambda x, off: np.stack([x, FRONT_Y(x, Z) - off, Z], -1)
        x = s * mid + U * half
        P = F(x, .014 + .020 * smoothstep(1.28, .60, Z) + .004 * np.cos(U * np.pi * .5))
        H = np.degrees(np.arctan2(x, -P[..., 1]))
        W = skirt_w(H, Z)
        out.append(thick(P, .005, "izl_edge", ref=[0, 0, 1.0], name="stole").weight(B.by_grid(P, W)).tint(wet=lambda V: .75 * deep(V)))
        for i in range(4):                                  # 四つ目 (いちばん下) は、糸を抜いた細い跡だけ
            r = 15 + i * 2
            f = .30 if i == 3 else 1.0
            Q = np.stack([P[r] * (1 - k) + P[r + 1] * k for k in (.5 - .28 * f, .5 + .28 * f)])[:, 1:-1] - [0, .0035, 0]
            Wq = {n: np.stack([v[r] * (1 - k) + v[r + 1] * k for k in (.3, .7)])[:, 1:-1] for n, v in W.items()}
            out.append(sheet(Q, "izl_mark", ref=[0, 0, 1.0], name="stole").weight(B.by_grid(Q, Wq)))
    return out


def FRONT_Y(x, Z):
    """祭服の正面の、横 x・高さ Z での y (襞の外)。"""
    x, Z = np.broadcast_arrays(np.asarray(x, float), np.asarray(Z, float))
    q = pchip(ROBE.t, ROBE.k, Z.ravel()).reshape(Z.shape + (6,))
    return -(q[..., 2] + .006 + .008 * smoothstep(1.2, .6, Z)) * np.sqrt(np.clip(1 - (x / q[..., 1])**2, .05, 1))


# ---------------------------------------------------------------- 塩に置き換わった左の側
def hard_skirt():
    """祭服の左の裾から脇まで、塩に固まった所。塩の像と同じ、太い縦の襞 5 本。"""
    U, V = np.meshgrid(lin(-1, 1, 36), lin(0, 1, 26)**.95)
    u = U[0]
    hi = 1.03 + .47 * bump(u, .02, .34) + .10 * noise2(u * 5, .2, 3) + .035 * noise2(u * 17, .2, 4)
    lo = .056 + .020 * np.abs(noise2(u * 9, .5, 5))
    Z = lo + (hi - lo) * V
    half = np.interp(Z, [.04, .5, 1.0, 1.25, 1.6], [78, 68, 54, 40, 40]) * (1 + .10 * noise2(Z * 9, U * 2, 6) * (np.abs(U) > .8))
    H = SALTED + U * half
    v = np.clip((1.30 - Z) / 1.26, 0, 1)
    edge = smoothstep(0, .16, 1 - np.abs(U)) * smoothstep(0, .06, 1 - V)
    ridge = np.abs(np.sin(np.pi * (U * 2.5 + .5 + .10 * noise2(U * 3, Z * 2, 7))))**.62
    edge = edge * (1 - .75 * smoothstep(132, 156, H))                       # 引き裾の下になる所は薄くする
    off = .012 + .014 * v + edge * (.010 + .010 * v + ridge * (.010 + .042 * v**.8)) + .004 * noise2(U * 14, Z * 16, 9)
    P = ROBE.at(H, Z, off)
    W = skirt_w(H, Z)
    out = [thick(P, .012, "izl_crust", ref=[0, 0, .8], name="hard").weight(B.by_grid(P, W)).tint(wet=lambda V: .85 * smoothstep(.50, .03, V[:, 2]))]
    rs, grow = np.random.RandomState(4), []
    w = B.by_grid(P, W)
    for i in range(46):                                     # 上の縁と、襞の山から育つ小さな結晶
        top = i < 26
        a, b = (rs.randint(1, 35), 24 - rs.randint(0, 3)) if top else (rs.choice([3, 10, 17, 18, 25, 32]) + rs.randint(-1, 2), rs.randint(8, 22))
        p, o = P[b, a], norm(P[b, a] * [1, 1, 0])
        ln = (.030 + .075 * rs.rand()**1.6) * (1.0 if top else .7)
        grow.append(crystal(p - o * .006, o * .55 + UP * (.9 if top else .5) + rs.normal(size=3) * .16, ln, .006 + ln * .10, rs, "izl_crystal", 5))
    out.append(join(grow, "hard").weight(w))
    return out


# ---------------------------------------------------------------- 肩掛けと襟
MANTLE = Loft([(i, z, x, f, b, dy, 2.05) for i, (z, x, f, b, dy) in enumerate([
    (1.748, .070, .070, .076, 0), (1.734, .102, .086, .096, 0), (1.716, .152, .102, .116, 0), (1.692, .214, .122, .138, 0), (1.636, .270, .138, .155, 0), (1.565, .312, .150, .168, 0)])])


def mantle(rig):
    ths = np.arange(60) * 6.0
    out = []
    for low, off, mat, sd in ((5.0, 0, "izl_edge", 3), (3.6, .012, "izl_linen", 9)):              # 2 枚重ね
        T = np.concatenate([lin(0, 2, 4), lin(2.5, low - .35, 4), [low]])
        H, TT = np.meshgrid(wrap(ths), T)
        q = np.radians(H)
        f = .010 * smoothstep(1.2, 4.5, TT) * (B.pleat(H / 18 + .4 * noise2(np.sin(q) * 2, np.cos(q) * 2, sd), .8) + .5)
        P = MANTLE.at(H, TT, off * smoothstep(0, 1, TT) + f)
        P[-1, :, 2] += .012 * noise2(ths / 15, .4, sd) - .030 * bump(np.abs(wrap(ths)), 180, 40)
        out.append(thick(P, .005, mat, True, rim=.0015, flip=B._grid_flip(P), name="mantle").weight(drape).tint(wet=0))
    # 高い襟。首をすっかり閉じる
    C = Loft([(0, 1.715, .080, .076, .082), (1, 1.750, .068, .069, .073), (2, 1.795, .069, .073, .074), (3, 1.812, .073, .078, .078)])
    P = grid_at(C, np.arange(20) * 18.0, [0, .5, 1, 1.6, 2.3, 3])
    out.append(thick(P, .005, "izl_edge", True, rim=.0015, flip=B._grid_flip(P), name="collar").weight(lambda V: (lambda k: {"UpperChest": 1 - k, "Neck": k})(.75 * smoothstep(1.71, 1.78, V[:, 2]))).tint(wet=0))
    # 左の肩に載った塩
    U, V = np.meshgrid(lin(-1, 1, 15), lin(0, 1, 11))
    H = 82 + U * (48 + 6 * noise2(V * 6, U * 2, 3)) * (.80 + .20 * V)
    T = 1.25 + V * (3.75 + .45 * noise2(U * 4, .3, 6) + .25 * noise2(U * 11, .3, 7))
    e = smoothstep(0, .3, 1 - np.abs(U)) * smoothstep(0, .2, V) * smoothstep(0, .15, 1 - V)
    P = MANTLE.at(H, T, .024 + .020 * e + .008 * noise2(U * 7, V * 7, 8))
    out.append(thick(P, .011, "izl_crust", ref=[0, 0, 1.55], name="shoulder").weight(drape))
    rs, sp = np.random.RandomState(12), []
    for i, ln in enumerate((.205, .165, .150, .125, .110, .095, .085, .075, .060, .060, .050, .045, .040, .055)):       # 冠と同じく、まっすぐ上へ立つ細い結晶
        h, t = 84 + rs.normal() * 22, 2.45 + rs.normal() * .40
        p = MANTLE.at(h, t, .030)
        sp.append(crystal(p, UP * 1.0 + norm(p * [1, 1, 0]) * .22 + rs.normal(size=3) * .06, ln, .0075 + ln * .055, rs, "izl_crystal", 6))
    out.append(join(sp, "shoulder").weight(drape))
    return out


# ---------------------------------------------------------------- 頭
HEAD = Loft([(z, z, x, f, b, dy, 2.1) for z, x, f, b, dy in [
    (1.770, .060, .060, .066, 0), (1.810, .062, .070, .076, 0), (1.845, .070, .092, .092, 0), (1.890, .079, .101, .102, 0), (1.940, .085, .104, .110, 0), (1.990, .087, .102, .114, 0), (2.040, .080, .090, .106, 0),
    (2.082, .061, .066, .084, -.004), (2.112, .034, .036, .050, -.008), (2.126, .004, .004, .006, -.010)]])
nod = lambda V: (lambda k: {"Neck": 1 - k, "Head": k})(smoothstep(J["Head"] - .045, J["Head"] + .025, V[:, 2]))


def head(rig):
    # 頭と首を包む白い布
    ths = np.arange(30) * 12.0
    zs = np.array([1.765, 1.80, 1.835, 1.87, 1.91, 1.96, 2.01, 2.05, 2.075, 2.095, 2.112, 2.126])
    gather = .0065 * smoothstep(2.0, 2.05, zs)[:, None] * smoothstep(2.126, 2.105, zs)[:, None] * (np.abs(np.sin(np.radians(ths * 2.5 + 20)))**.6 * 2 - .9)[None]      # 頭の頂で寄せた襞
    P = grid_at(HEAD, ths, zs, .004 + gather)
    out = [sheet(P, "izl_linen", True, flip=B._grid_flip(P), name="coif").weight(nod)]
    # 顔の布: 額から胸の上まで。下の顔は、額と鼻筋の、わずかな起伏だけ
    U, V = np.meshgrid(lin(-1, 1, 29), lin(0, 1, 22))
    Z = 2.045 + (1.645 + .020 * noise2(U * 4, .3, 5) + .030 * np.abs(U)**2 - 2.045) * V
    H = U * 84 * (1 - .10 * smoothstep(1.86, 1.62, Z))
    relief = .009 * bump(H, 0, 9) * bump(Z, 1.925, .030) + .004 * bump(H, 0, 40) * bump(Z, 1.978, .014) - .006 * bump(np.abs(H), 25, 12) * bump(Z, 1.950, .018) - .004 * bump(H, 0, 14) * bump(Z, 1.884, .011)
    fall = smoothstep(1.90, 1.70, Z)
    fold = fall * (.0085 * (B.pleat(U * 4 + .3 * noise2(U * 2, V, 2), .8) + .3))
    P = HEAD.at(H, np.maximum(Z, 1.885), .013 + relief + fold)
    P[..., 2] = Z
    P[..., 1] -= .052 * fall
    P[..., 0] *= 1 - .10 * fall
    rig.add_chain("Veil_", "Head", [[0, -.108, 1.880], [0, -.165, 1.645]], z=FRONT, stiff=9.0 / (2.2 * .26), damp=4.5, grav=9.0, r=.012, inertia=.05, limit=24, follow=.6)
    hang = lambda V: (lambda k: {"Head": 1 - k, "Veil_1": k})(smoothstep(1.890, 1.800, V[:, 2]))
    out.append(thick(P, .003, "izl_veil", rim=.0012, ref=[0, 0, 1.85], name="veil").weight(hang).tint(wet=0))
    # 顔の布の左に広がった塩
    k = (U[0] > .16)
    Q = P[2:-1, k]
    n = norm(Q - [0, .03, 0] - np.stack([0 * Q[..., 0], 0 * Q[..., 0], Q[..., 2]], -1))
    a = lin(0, 1, Q.shape[1])
    Q = Q + n * (.007 + .005 * noise2(a[None] * 5, Q[..., 2] * 30, 3) + .006 * smoothstep(0, .4, a))[..., None]
    Q[:, 0, 0] += .016 * noise2(Q[:, 0, 2] * 26, .3, 4) + .010 * noise2(Q[:, 0, 2] * 70, .3, 5)
    Q[:, 1, 0] += .008 * noise2(Q[:, 1, 2] * 26, .3, 4)
    Q[-1, :, 2] += .060 * np.abs(noise2(a * 4, .4, 6))
    out.append(thick(Q, .007, "izl_crust", ref=[0, 0, 1.85], name="face_salt").weight(hang))
    # 後ろの布: 頭の後ろから肩の下まで
    U, V = np.meshgrid(lin(-1, 1, 25), lin(0, 1, 15))
    H = 180 + U * 106
    q = lambda *k: np.interp(V, [0, .22, .42, .56, .70, .85, 1], k)
    Z = q(2.085, 1.985, 1.880, 1.815, 1.752, 1.665, 1.545) + .030 * U**2 * V - .035 * bump(U, 0, .4) * smoothstep(.8, 1, V) + .012 * noise2(U * 5, .3, 8) * (V > .95)
    x, b = q(.070, .101, .102, .112, .166, .262, .304), q(.094, .128, .128, .128, .160, .206, .224)
    f = .009 * smoothstep(.35, .9, V) * (B.pleat(U * 4.5 + .3 * noise2(U * 3, V, 6), .8) + .4)
    h = np.radians(H)
    y = np.where(np.cos(h) < 0, -np.cos(h) * (b + f), -np.cos(h) * (.09 + f))
    P = np.stack([np.sin(h) * (x + f), y, Z], -1)

    def nape(V):
        k, c = smoothstep(J["Head"] - .06, J["Head"] + .04, V[:, 2]), smoothstep(J["Neck"] + .09, J["Neck"] + .02, V[:, 2])
        W = {n: v * (1 - k) * c for n, v in drape(V).items()}           # 肩から下は、下の肩掛けと同じ重み (違うと、腕を動かしたとき肩掛けが抜けて出る)
        W["Neck"] = W["Neck"] + (1 - k) * (1 - c)
        return {**W, "Head": k}
    out.append(thick(P, .004, "izl_veil", rim=.0012, ref=[0, 0, 1.85], name="veil").weight(nape).tint(wet=0))
    # 額の輪
    t = np.linspace(0, 360, 25)
    p = HEAD.at(t, 2.040 + .014 * np.cos(np.radians(t)), .017)
    p[-1] = p[0]
    out.append(tube(p, .0062 + .0014 * noise2(t / 20, .3, 3), "izl_crust", 5, 1.5, caps=False, up=norm(p * [1, 1, 0]), name="circlet").weight("Head"))
    rs, c = np.random.RandomState(17), []                    # 輪から立つ、小さな結晶の列。頭の頂を隠し、後ろの冠へつながる
    for h in np.arange(-100, 101, 9.0):
        q = HEAD.at(h, 2.040 + .014 * np.cos(np.radians(h)), .019)
        ln = (.026 + .020 * np.abs(np.sin(np.radians(h * 1.3 + 90))) + .016 * smoothstep(20, 90, h)) * rs.uniform(.75, 1.2)
        c.append(crystal(q, UP + norm(q * [1, 1, 0]) * .25 + rs.normal(size=3) * .05, ln, .0045 + ln * .055, rs, "izl_crystal", 5))
    out.append(join(c, "circlet").weight("Head"))
    return out


CROWN = np.array([0, .082, 1.965])                          # 冠の中心
FAN = lin(-98, 98, 13)                                      # 13 本の向き (度。0 = 真上、+ = 体の左)
BROKEN = 4                                                  # 折れた 1 本 (右の上)


def ray(p, d, side, ln, w, th, cut=None, bend=0.0):
    """平たい六角の結晶 1 本。cut は折れた所の割合。"""
    n = np.cross(d, side)
    s = np.array([0, .06, .30, .31, .62, .84, 1.0])          # 角柱のまま伸び、先だけが斜めに尖る (だんだん細くすると、羽根飾りに見えた)
    k = np.array([.70, .92, 1.0, .88, .90, .68, .0])
    if cut:
        s, k = np.array([0, .07, cut * .6, cut, cut * .97]), np.array([.55, .86, 1.0, .95, .0])
    a = np.array([(1, 0), (.40, 1), (-.40, 1), (-1, 0), (-.40, -1), (.40, -1)])
    P = np.stack([p + d * ln * q + side * bend * ln * q * q + a[:, :1] * side * w * v + a[:, 1:] * n * th * min(1, v * 1.15) for q, v in zip(s, k)])
    if cut:                                                 # 斜めに割れた口
        P[3] += d * (np.array([.05, .02, -.03, -.05, -.02, .03]) * 1.1)[:, None]
    else:
        P[-1] += side * w * .45
        P[-2] += d * (a[:, :1] * -.45 * w)
    return sheet(P, "izl_crystal", True, flip=B._grid_flip(P[:-1]), name="crown").density(1.3)


def crown():
    """頭の後ろに半円に開く 13 本。真ん中が高く、鐘の肩のように両端へ下がる。左の 4 本は、育ちすぎて太い。"""
    rs, out = np.random.RandomState(21), []
    back = np.array([0, 1.0, 0])

    def at(deg, r, y=0.0):
        a = np.radians(deg)
        d = norm(LEFT * np.sin(a) + UP * np.cos(a) + back * .16)
        return CROWN + (LEFT * np.sin(a) + UP * np.cos(a)) * r + back * (y + .16 * r), d, LEFT * np.cos(a) - UP * np.sin(a)
    for i, f in enumerate(FAN):
        p, d, t = at(f, .106)
        grown = smoothstep(20, 80, f)
        ln = (.235 + .175 * np.cos(np.radians(f * .82))**2) * (1.0 if i % 2 == 0 else .84) * (1 + .10 * grown)
        out.append(ray(p, d, t, ln, .0185 + .007 * grown, .0100 + .005 * grown, cut=.40 if i == BROKEN else None, bend=.03 * grown))
    for i in range(12):                                     # 間の短い列
        f = (FAN[i] + FAN[i + 1]) / 2
        p, d, t = at(f, .104, .016)
        out.append(ray(p, d, t, .165 + .075 * np.cos(np.radians(f * .8))**2, .0125, .0080))
    a = lin(-108, 108, 25)                                  # 根元の輪
    out.append(tube(np.stack([at(q, .112)[0] for q in a]), .0165 + .0045 * noise2(a / 13, .3, 5) + .006 * smoothstep(20, 90, a), "izl_crust", 7, .8, up=FRONT, name="crown"))
    seeds = []
    for i in range(54):
        f = rs.uniform(-104, 104) if i < 30 else rs.uniform(25, 112)
        p, d, t = at(f, .112 + rs.uniform(-.008, .014), rs.uniform(-.014, .016))
        ln = rs.uniform(.022, .050) * (1.5 if i >= 30 else 1)
        seeds.append(crystal(p, d + back * rs.uniform(-.7, .5) + t * rs.normal() * .30, ln, .0045 + ln * .085, rs, "izl_crystal", 5))
    # 左のこめかみから、塩が顔の布へ下りる
    for i in range(12):
        p = HEAD.at(rs.uniform(56, 100), rs.uniform(1.86, 2.03), .020)
        ln = rs.uniform(.025, .060)
        seeds.append(crystal(p, norm(p - [0, 0, p[2]]) + UP * .8 + back * .4 + rs.normal(size=3) * .15, ln, .005 + ln * .09, rs, "izl_crystal", 5))
    return [p.weight("Head") for p in out + [join(seeds, "crown")]]


# ---------------------------------------------------------------- 引き裾 (肩から床へ。薄く長い)
SPINE_Y = np.array([(.135, 1.655), (.184, 1.54), (.198, 1.36), (.232, 1.10), (.296, .82), (.370, .54), (.446, .28), (.514, .110), (.596, .034), (.730, .012), (1.00, .012)])
_L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(SPINE_Y, axis=0), axis=1))])
TRAIN_AT = np.array([0.0, .33, .60, .79, 1.0])              # 節の位置 (長さの割合)


def train_at(s, v, lift=0.0):
    """引き裾の面。s = 横 (-1..1)、v = 肩から先まで (長さの割合)。lift は面の外向き (背では後ろ、床では上) への足し分。"""
    s, v = np.broadcast_arrays(np.asarray(s, float), np.asarray(v, float))
    q = pchip(_L / _L[-1], SPINE_Y, v.ravel()).reshape(v.shape + (2,))
    t = pchip(_L / _L[-1], np.gradient(SPINE_Y, _L, axis=0), v.ravel()).reshape(v.shape + (2,))
    n = norm(np.stack([-t[..., 1], t[..., 0]], -1))         # 背では +y、床では +z
    half = np.interp(v, [0, .06, .30, .60, .80, 1], [.105, .150, .190, .255, .320, .370])
    y = q[..., 0] + n[..., 0] * lift - .055 * s**2 * smoothstep(.85, .45, v) - .10 * s**2 * smoothstep(.80, 1, v)
    return np.stack([half * s, y, q[..., 1] + n[..., 1] * lift], -1)


def train(rig):
    for i, s in enumerate((-.66, 0, .66)):
        pts = train_at(np.full(5, s), TRAIN_AT, .010)
        pts[-2:, 2] = .022
        rig.add_chain(f"Train{'ABC'[i]}_", "UpperChest", pts, z=[0, 1, .2], stiff=4.2, damp=5.0, grav=11.5, r=.085, inertia=.24, limit=54, fold=84, behind=1, pair="train", floor=1)
    S, V = np.meshgrid(lin(-1, 1, 37), lin(0, 1, 36))
    end = 1 - .070 * np.abs(noise2(S[0] * 6, .3, 5)) - .050 * np.abs(noise2(S[0] * 15, .3, 6)) - .05 * S[0]**2
    V = V * end
    a = np.interp(V, [0, .1, .4, .72, .86, 1], [.004, .012, .022, .030, .020, .012])
    f = a * (B.pleat(S * 3.5 + .5 * noise2(S * 2.4, V * 2.2, 4) + .5 * V * S, .8) + 1.2) * .62 + .010 * smoothstep(.78, .95, V) * (noise2(S * 4, V * 16, 7) + 1) * .5
    P = train_at(S, V, f)
    P[..., 2] = np.maximum(P[..., 2], .008)
    t = thick(P, .003, "izl_edge", rim=.0012, ref=[0, -.3, .9], name="train")
    t.weight(B.by_grid(P, B.cloth_weights([-.66, 0, .66], S, V, ["TrainA_", "TrainB_", "TrainC_"], rig, TRAIN_AT, "UpperChest", .07)))
    return [t.tint(wet=lambda V: np.clip((1.10 - V[:, 2] - .07 * noise2(V[:, 0] * 6, V[:, 1] * 6, 9)) / 1.02, 0, 1)**1.1)]


# ---------------------------------------------------------------- 腕・手・足
def limbs(rig):
    ua, la, ha = rig["LeftUpperArm"], rig["LeftLowerArm"], rig["LeftHand"]
    base = B.arm_weights(rig)

    def arm_w(V):
        W = base(V)
        k = smoothstep(-.05, .05, (V - ua.head) @ ua.dir)
        W["LeftShoulder"], W["LeftUpperArm"] = (1 - k) * W["LeftUpperArm"], W["LeftUpperArm"] * k
        return W
    pts = [ua.head - ua.dir * .03, la.head, ha.head]
    under = ortho(-UP, norm(ha.head - ua.head))
    sleeve = B.sleeve(rig, "izl_linen", r0=.046, r1=.034, puff=.010, seed=3, start=-.012, sides=11, rows=18).tint(wet=0)
    # 前腕の巻き布 (右)
    fore = B.limb_grid(pts, [(0, .05, .05, .05), (.56, .046, .045, .048), (.72, .040, .038, .042), (.90, .034, .031, .033), (1, .031, .027, .028)], lin(.60, 1.0, 15), 10, disp=lambda t, h: .0035 * np.sign(np.sin(t * 70 + h)))
    bind = sheet(fore, "izl_wrap", True, flip=B._grid_flip(fore), name="wrap").weight(arm_w).tint(wet=0)
    # 肘と前腕に巻いた薄布の、垂れた端。腕を横へ広げると、下へ流れる 3 本の線になる
    c = la.head + la.dir * .03 + under * .036
    fwd = ortho(la.dir * [1, 1, 0], UP)
    ln = .58
    rig.add_chain("DrapeL_", "LeftLowerArm", [c, c - UP * ln], z=fwd, stiff=9.0 / (2.2 * ln), damp=4.2, grav=9.0, r=.02, inertia=.20, limit=150)
    rig.add_chain("DrapeR_", "RightLowerArm", [c * [-1, 1, 1], (c - UP * ln) * [-1, 1, 1]], z=fwd * [-1, 1, 1], stiff=9.0 / (2.2 * ln), damp=4.2, grav=9.0, r=.02, inertia=.20, limit=150)
    wing = []
    for d, long, w0, sd in ((-.035, .60, .017, 2), (.045, .74, .023, 5), (.115, .46, .015, 8)):
        q = la.head + (la.dir * d if d > 0 else ua.dir * d) + under * .034
        U, V = np.meshgrid(lin(-1, 1, 5), lin(0, 1, 12))
        width = w0 * (1 + .45 * V) * (1 - .55 * smoothstep(.84, 1, V))
        z = long * V * (1 + .05 * U * np.sin(sd)) + .05 * noise2(U * 3, .4, sd) * smoothstep(.8, 1, V)
        wave_ = (.004 + .016 * V) * np.sin(U * 2.4 + V * 5 + sd)
        P = q + (U * width)[..., None] * norm(la.dir * [1, 1, 0] + LEFT * .2) + wave_[..., None] * np.cross(UP, norm(la.dir * [1, 1, 0] + LEFT * .2)) - UP * z[..., None]
        k = smoothstep(.0, .16, z)
        at_top = {n: float(v[0]) for n, v in arm_w(q[None]).items()}
        W = {n: v * (1 - k) for n, v in at_top.items()}
        W["DrapeL_1"] = k
        wing.append(thick(P, .003, "izl_veil", rim=.001, ref=q + LEFT * .5, name="drape").weight(B.by_grid(P, W)).tint(wet=lambda V: .60 * np.clip((1.30 - V[:, 2]) / .6, 0, 1)))
        t = lin(0, 2 * np.pi, 9)                             # 巻いた輪
        ax = la.dir if d > 0 else ua.dir
        x = ortho(under, ax)
        wing.append(tube(q - under * .034 + np.outer(np.cos(t), x) * .050 + np.outer(np.sin(t), np.cross(ax, x)) * .050 + np.outer(np.cos(t + sd), ax) * .012, .0055, "izl_veil", 4, 2.2, caps=False, up=ax, name="drape").weight(arm_w))
    wing = join(wing, "drape")
    leg = [B.trousers(rig, "izl_linen", r=.062, rows=8, sides=8), B.boot(rig, "izl_under", "izl_under", top=.26, width=.92, nu=8, rows=9)]
    leg[0].tint(wet=deep)                                    # 走りと突進で腿が衣の間から覗いても目立たないよう、衣と同じ染めにする
    leg[1].tint(wet=.4)
    right = [mirror(p) for p in [sleeve, bind, B.hand(rig, "izl_wrap").tint(wet=0), wing, *leg]]
    for p in right:                                          # mirror が入れ替えるのは Left・Right で始まる名前だけ
        if "DrapeL_1" in p.W:
            p.W["DrapeR_1"] = p.W.pop("DrapeL_1")
    # 左腕は、肘の布だけを残して塩の殻
    keys = [(0, .070, .070, .072), (.30, .066, .064, .068), (.44, .064, .062, .064), (.60, .056, .054, .058), (.74, .050, .048, .052), (.90, .045, .042, .044), (1, .041, .037, .038)]
    rough = lambda t, h: .005 * noise2(h * 2.2, t * 22, 4) + .003 * noise2(h * 5, t * 50, 5)
    hard = [shell(B.limb_grid(pts, keys, np.array(t), 10, disp=rough), "izl_crust", sd, .013, (1, 1), .008, name="arm_salt").weight(arm_w) for t, sd in (([.10, .17, .26, .35, .425], 5), ([.585, .64, .71, .79, .87, .955], 6))]
    rs = np.random.RandomState(31)
    grow = []
    out_l = ortho(LEFT * .8 + [0, .5, .3], la.dir)
    for i in range(15):
        t = rs.uniform(.04, .72)
        o = norm(out_l + np.cross(la.dir, out_l) * rs.normal() * .55)
        lnk = rs.uniform(.030, .085) * (1.2 - t)
        grow.append(crystal(la.head + la.dir * la.length * t + o * .046, o * .55 - la.dir * .85 + rs.normal(size=3) * .10, lnk, .006 + lnk * .08, rs, "izl_crystal", 5))
    grow = join(grow, "arm_salt").weight(arm_w)
    left = [sleeve, *hard, grow, B.hand(rig, "izl_crust"), wing, *leg]
    return left + right + knuckles(rig)


def knuckles(rig):
    """手に残る塩。刃をしまっても、手の甲と親指の付け根に、刃の芽が見える。"""
    h, rs, out = rig.hand["Left"], np.random.RandomState(8), []
    al, th, pa, w, k = h["along"], h["thumb"], h["palm"], h["wrist"], h["k"]
    for side, n, size in (("Left", 16, 1.0), ("Right", 9, .62)):
        c = []
        for i in range(n):
            p = w + (al * rs.uniform(.010, .080) + th * rs.uniform(-.034, .038) - pa * .017) * k
            ln = rs.uniform(.012, .034) * size
            c.append(crystal(p, -pa * .7 + th * .9 + al * .1 + rs.normal(size=3) * .2, ln, .0035 + ln * .09, rs, "izl_crystal", 5))
        q = join(c, "hand_salt").weight("LeftHand")
        out.append(q if side == "Left" else mirror(q))
    return out


# ---------------------------------------------------------------- 塩の刃 (原点 = 握り、+Z = 先、-Y = 切る側)
def blade(broken):
    """長い片刃の結晶。右は欠けの無い一枚、左は育ちすぎて枝分かれし、刃こぼれがある (長さは同じ)。"""
    rs = np.random.RandomState(61 if broken else 60)
    z = np.array([.040, .075, .130, .215, .225, .33, .43, .44, .55, .65, .66, .76, .86, .94, 1.005, BLADE_TIP])
    e = np.interp(z, [.04, .13, .35, .80, 1.0, BLADE_TIP], [.016, .040, .050, .040, .020, .0005])
    b = np.interp(z, [.04, .13, .80, 1.0, BLADE_TIP], [.012, .017, .013, .005, .0003])
    t = np.interp(z, [.04, .12, .80, 1.0, BLADE_TIP], [.012, .0125, .0095, .005, .0003])
    e = e * (1 + np.where(np.isin(z, [.225, .44, .66]), -.14, 0))                    # 育ちの段
    if broken:
        e = e * np.array([1, 1, 1.05, 1.18, .72, 1.10, .86, 1.22, .80, 1.12, .70, 1.05, .88, 1.10, 1, 1])
    lean = (.005 if broken else .003) * np.sin(z * 4.2)
    P = np.array([[(0, -ee + y, q), (tt, -ee * .30 + y, q), (tt * .85, bb * .55 + y, q), (0, bb + y, q), (-tt * .85, bb * .55 + y, q), (-tt, -ee * .30 + y, q)] for q, ee, bb, tt, y in zip(z, e, b, t, lean)])
    P = np.concatenate([np.repeat(P[:1].mean(1, keepdims=True), 6, 1), P])
    out = [sheet(P, "izl_crystal", True, flip=B._grid_flip(P[1:-1]), name="blade").density(1.35)]
    g = np.array([-.100, -.070, -.050, .050, .070])          # 握りの中の結晶と、小指の側の短い先
    out.append(tube(np.stack([0 * g, 0 * g, g], 1), [.0012, .014, .0142, .0142, .016], "izl_crystal", 6, up=[0, 1, 0], caps=False, name="blade"))
    grow = []
    for i, ln in enumerate((.30, .22, .17, .13, .11, .09, .08) + ((.36, .24, .19) if broken else ())):       # 根元の、刃に沿う細い結晶
        a = rs.uniform(0, 2 * np.pi)
        o = np.array([np.cos(a) * .7, np.sin(a), 0])
        grow.append(crystal(o * .013 + UP * rs.uniform(.060, .085), UP + o * (.03 + .035 / ln * .25) + rs.normal(size=3) * .02, ln, .0062 + ln * .010, rs, "izl_crystal", 6))
    if broken:
        for q, s, ln in ((.30, -1, .17), (.52, 1, .10), (.68, -1, .11)):
            grow.append(crystal([0, s * .018, q], [rs.normal() * .06, s * .26, 1], ln, .0055 + ln * .045, rs, "izl_crystal", 5))
    return out + [join(grow, "blade")]


def blades(rig):
    """両手の刃。右手の形で置き、左は鏡に映す。骨 BladeR・BladeL は、握りの中心から刃の先を向く (+Y)。"""
    b, h = rig["WeaponR"], rig["WeaponL"]
    rig.add("BladeR", "WeaponR", b.head, b.tail, rig.hand["Right"]["along"])
    rig.add("BladeL", "WeaponL", h.head, h.tail, rig.hand["Left"]["along"])
    out = []
    for broken, bone in ((False, "BladeR"), (True, "BladeL")):
        for p in blade(broken):
            p.V = b.head + p.V @ np.stack([b.R[:, 0], -b.R[:, 2], b.R[:, 1]])
            p = mirror(p) if broken else p
            out.append(p.weight(bone))
    return out


def build_parts():
    rig = make_rig()
    rig.girth = 1.0
    body = gown(rig) + train(rig) + hard_skirt() + mantle(rig) + head(rig) + limbs(rig)
    return rig, {"Body": body, "Crown": crown(), "Blades": blades(rig)}


FUSE = ["Crown"]
