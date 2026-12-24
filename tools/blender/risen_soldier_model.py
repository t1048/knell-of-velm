"""潮起きの兵の形。持ち場で溺れた水門の番兵: 平たい鍔の兜と顔を覆う濡れた布、横板を重ねた胴、潮門の板を切った盾。
形の決まりは「四角と横線」。背筋は伸びているが、盾を構え続けた左半身に、四角い塩と貝が重く育っている。

体 (Body) に、付け外しする部品を重ねて輪郭を変える: Salt = 左肩の大きな塩 (番兵)、Guard = 板の前立て・外套・腰板 (近衛)。
兜 (Helm)・剣 (Sword)・盾 (Shield) は、影を焼くときだけ離し、glb では体と 1 つのメッシュになる (FUSE)。
"""
from functools import partial
import numpy as np
from kov.mathx import norm, ortho, pchip, smoothstep, bump, noise2, fbm, UP, FRONT, LEFT
from kov.mesh import Loft, join, sheet, thick, tube, revolve, dome, box, mirror, grid_at, lin, lames, by_joints
from kov import body as B
from kov.materials import cloth, leather, metal, wood
from kov.rig import Build, Rig
from risen_folk_model import crystal, wrap

thick = partial(thick, strip=.3)
BUILD = Build(shoulder_w=.186, arm=.292, forearm=.262, neck=.080, head=.265)


# ---------------------------------------------------------------- 素材
def dress(iron, quilt, tabard, veil, cape):
    """色ひと組。iron は (地, 擦れ, 影, 緑青)、布は (暗い色, 明るい色)。"""
    c = lambda pair, **kw: (cloth, dict(dark=pair[0], light=pair[1], **{**dict(wet_dark=.50, salt=.6, rough=1.0), **kw}))
    return {"sol_iron": (metal, dict(base=iron[0], bright=iron[1], dark=iron[2], verdigris=iron[3], rough=.50, metalness=.78, verd=1.05)),
            "sol_iron_plain": (metal, dict(base=iron[0], bright=iron[1], dark=iron[2], verdigris=iron[3], rough=.50, metalness=.78, verd=.9, groove=False)),
            "sol_quilt": c(quilt, quilt=.042, salt=.3), "sol_tabard": c(tabard, salt=.8), "sol_veil": c(veil, salt=.35), "sol_cape": c(cape, salt=.9)}


EXTRA = {
    **dress(((.050, .072, .069), (.30, .345, .335), (.015, .021, .022), (.078, .156, .133)), ((.026, .034, .037), (.080, .100, .105)), ((.070, .086, .088), (.225, .262, .262)),
            ((.026, .040, .042), (.090, .124, .126)), ((.030, .039, .043), (.092, .112, .118))),
    "sol_trousers": (cloth, dict(dark=(.015, .018, .020), light=(.044, .050, .053), wet_dark=.55, salt=.6, rough=1.0)),
    "sol_leather": (leather, dict(dark=(.018, .020, .020), light=(.062, .066, .062), rough=.45, stitch=False)),
    "sol_glove": (leather, dict(dark=(.020, .024, .025), light=(.072, .080, .078), rough=.50, stitch=False)),
    "sol_grip": (leather, dict(dark=(.024, .027, .026), light=(.085, .092, .086), stitch=False, wrap=.012, rough=.55)),
    "sol_wood": (wood, dict(dark=(.022, .027, .026), light=(.092, .104, .098), rough=.84, moss=(.018, .042, .032), salt=.7, edge_salt=.10)),
    "sol_mark": (wood, dict(dark=(.20, .22, .21), light=(.50, .54, .52), rough=.9)),
    "sol_blade": (metal, dict(base=(.120, .134, .136), bright=(.50, .53, .52), dark=(.040, .048, .050), verdigris=(.070, .115, .100), rough=.40, metalness=.9, groove=False, verd=.85, scratch=(3, 3, .15), scratch_h=.00012)),
}
COLORS = {                      # b: 近衛。鉄は黒く、布は色の抜けた白
    "b": dress(((.028, .035, .040), (.33, .36, .37), (.008, .011, .014), (.075, .120, .118)), ((.018, .023, .027), (.054, .066, .074)), ((.140, .160, .160), (.400, .445, .440)),
               ((.095, .112, .113), (.280, .320, .318)), ((.115, .132, .134), (.330, .375, .372))),
}
MATERIALS = [*EXTRA, "salt", "kelp", "void"]
FUSE = ["Helm", "Sword", "Shield"]
LOOKS = {"gate": ("a", ["Salt"]), "guard": ("b", ["Guard"])}



def chip(c, X, Y, Z, size, mat, name="", inset=.12, back=False):
    """裏の無い小さな板 (12 三角形。back=True で裏も張る)。Z が表。細かい物は kov.mesh.box (64 三角形) の代わりにこれを使う。"""
    sx, sy, sz = np.asarray(size, float) / 2
    q = np.array([(1, 1), (-1, 1), (-1, -1), (1, -1)], float) * [sx, sy]
    rows = [np.stack([a[0] * np.asarray(X) + a[1] * np.asarray(Y) + h * np.asarray(Z) for a in q * k]) for h, k in ((-sz, 1), (sz, 1 - inset), (sz, 0))]
    if back:
        rows = [np.repeat(rows[0].mean(0, keepdims=True), 4, 0)] + rows
    P = np.asarray(c, float) + np.array(rows)
    return sheet(P, mat, True, flip=B._grid_flip(P[back:back + 2]), name=name)


# ---------------------------------------------------------------- 胴 (t = 高さ m)
TORSO = Loft([(z, z, rx, f, b, dy, e) for z, rx, f, b, dy, e in [
    (.84, .150, .108, .122, 0, 2.3), (.95, .152, .108, .118, 0, 2.3), (1.04, .134, .098, .100, 0, 2.3), (1.12, .134, .100, .098, 0, 2.4),
    (1.22, .154, .114, .112, 0, 2.6), (1.32, .170, .118, .122, 0, 2.7), (1.40, .156, .100, .110, 0, 2.4), (1.45, .098, .076, .084, 0, 2.0), (1.51, .064, .064, .068, 0, 2.0)]])
KNEE = .50


def trunk(V):
    W, rest = {}, np.ones(len(V))
    for n, j in (("Hips", 1.040), ("Spine", 1.150), ("Chest", 1.279), ("UpperChest", None)):
        k = 0 if j is None else smoothstep(j - .05, j + .05, V[:, 2])
        W[n], rest = rest * (1 - k), rest * k
    return W


def sheltered(V):
    """潮と錆の量。盾の陰だった胸と腹の前だけ、きれいに残る (盾が下がると、そこが見える)。"""
    a = np.degrees(np.arctan2(V[:, 0], -V[:, 1]))
    clean = smoothstep(62, 34, np.abs(a - 4)) * smoothstep(.62, .78, V[:, 2])
    return np.clip(.30 + .45 * smoothstep(-.10, .16, V[:, 0]) + .35 * smoothstep(1.1, .4, V[:, 2]) - .75 * clean, 0, 1)


def torso(rig):
    ths = np.arange(16) * 22.5
    z = np.array([.93, 1.00, 1.06, 1.28, 1.36, 1.405, 1.44, 1.50])
    P = grid_at(TORSO, ths, z, np.array([-.02, .004, .004, .003, .006, .006, .006, .004])[:, None])
    out = [sheet(P, "sol_quilt", True, flip=B._grid_flip(P), name="gambeson").weight(trunk).tint(wet=.35)]
    # 胴を巻く横板 4 枚。水門の板と同じ、横の線
    t, o = lames(4, .010, 2)
    zz = 1.318 + (1.030 - 1.318) * t
    ths = wrap(np.arange(18) * 20.0)
    dent = -.010 * bump(ths, -40, 22)[None] * bump(zz, 1.17, .05)[:, None]
    P = grid_at(TORSO, ths, zz, .015 + o[:, None] + dent + .004 * bump(np.abs(ths), 0, 30)[None])
    out.append(thick(P, .005, "sol_iron", True, rim=.003, rim_w=.010, flip=B._grid_flip(P), name="slats").weight(trunk).tint(wet=sheltered))
    # 胸と背の四角い板と、肩に渡る帯
    for a0, a1, top, n in ((-50, 50, 1.418, "breast"), (128, 232, 1.440, "back")):
        H, V = np.meshgrid(lin(a0, a1, 9), np.array([0, .10, .5, .9, 1]), indexing="xy")
        u = (H - (a0 + a1) / 2) / (a1 - a0) * 2
        zt = top - .012 * (1 - np.abs(u)) * (n == "breast")
        P = TORSO.at(H, zt + (1.292 - zt) * V, .024 + .008 * smoothstep(1.0, .2, np.abs(u)) + .012 * smoothstep(1.38, 1.44, zt + (1.292 - zt) * V))
        out.append(thick(P, .006, "sol_iron", rim=.004, rim_w=.012, ref=[0, 0, 1.3], name=n).weight({"Chest": .3, "UpperChest": .7}).tint(wet=sheltered))
    for s in (1, -1):
        path = np.array([TORSO.at(40 * s, 1.385, .043), TORSO.at(44 * s, 1.425, .043), [.108 * s, .004, 1.466], TORSO.at((180 - 40) * s, 1.432, .046), TORSO.at((180 - 40) * s, 1.385, .043)])
        out.append(tube(path, .0060, "sol_leather", 4, 4.6, up=norm((path - [0, 0, 1.32]) * [.2, 1, 1]), name="strap").weight({"UpperChest": 1}))
        for th in (42 * s, 180 - 42 * s):
            p = TORSO.at(th, 1.395, .034)
            out.append(dome(p, norm(p * [1, 1, 0]), .011, .008, "sol_iron_plain", 6, 2, name="rivet").weight("UpperChest"))
    # 腰帯: 幅の広い革と、四角い留め具
    P = grid_at(TORSO, np.arange(18) * 20.0, [1.046, 1.040, .992, .986], np.array([.024, .031, .034, .027])[:, None])
    out.append(sheet(P, "sol_leather", True, flip=B._grid_flip(P), name="belt").weight({"Spine": .3, "Hips": .7}))
    c = TORSO.at(4, 1.016, .038)
    out.append(box(c, LEFT, UP, FRONT, (.070, .058, .012), "sol_iron_plain", .3, name="buckle").weight({"Spine": .3, "Hips": .7}))
    return out


def skirts(rig):
    """腰の布 (揺れる)。前は膝までの四角い垂れ布、後ろは裂けた長い布。"""
    ph = dict(stiff=9.0, damp=5.0, grav=9.5, r=.03, inertia=.18)
    for n, th, low, fl in (("SkirtFL_", 19, .46, .055), ("SkirtFR_", -19, .46, .055), ("SkirtBL_", 142, .48, .040), ("SkirtBR_", -142, .48, .040)):
        d = np.array([np.sin(th * B.DEG), -np.cos(th * B.DEG), 0])
        p0 = TORSO.at(th, .990, .026)
        front = abs(th) < 90
        rig.add_chain(n, "Hips", [p0 + d * fl * f**.8 + UP * ((low - .990) * f) for f in (0, .5, 1)], z=d, limit=95 if front else 72, fold=60 if front else 40, lap=1, **ph)
    kw = dict(inner="strip", strip=.3, wet=False)
    wet = lambda V: np.clip(sheltered(V) + .45 * smoothstep(.80, .45, V[:, 2]), 0, 1)
    back = B.panel(rig, "sol_quilt", 40, 320, TORSO, 1.000, .560, ["SkirtBL_", "SkirtBR_"], [142, 218], [0, .6, 1.2], .050, 5, 17, 6, .010, off=.020, seed=8, ragged=.05, name="skirt", **kw)
    tail = B.panel(rig, "sol_tabard", 136, 218, TORSO, 1.010, .400, ["SkirtBL_", "SkirtBR_"], [142, 218], [0, .45, .9], .062, 2.5, 9, 8, .010, off=.044, seed=15, ragged=.05, name="tail", **kw)
    tab = B.panel(rig, "sol_tabard", -35, 35, TORSO, 1.010, .450, ["SkirtFR_", "SkirtFL_"], [-19, 19], [0, .5, 1], .060, 2, 11, 8, .008, off=.030, seed=4, ragged=.04, name="tabard", **kw)
    return [p.tint(wet=wet) for p in (back, tail, tab)]


def key(rig):
    """右の腰の後ろに鎖で下げた、水門を巻き上げる鉄の鍵。もう回す門がない。"""
    p0 = TORSO.at(-130, 1.000, .046)
    o = norm(p0 * [1, 1, 0])
    dn, x = norm(o * .20 - UP), norm(np.cross(UP, o))                          # 裾の開きに沿って下がる向き、腰に沿う横の向き
    n = np.cross(x, dn)
    rig.add_chain("Key_", "Hips", [p0, p0 + dn * .13, p0 + dn * .40], stiff=5.0, damp=3.0, grav=9.0, r=.03, inertia=.15, limit=60)
    a = np.linspace(0, 2 * np.pi, 7)
    ring = lambda d, r, w: tube(np.stack([p0 + dn * (d - np.sin(q) * r * 1.3) + x * np.cos(q) * r for q in a]), w, "sol_iron_plain", 4, caps=False, up=n, name="key")
    out = [ring(d, .020, .0050).weight("Key_1") for d in (.012, .056, .100)]
    c = p0 + dn * .150
    out += [ring(.150, .027, .0075), tube([c + dn * .034, c + dn * .13, c + dn * .225], [.0115, .0100, .0115], "sol_iron_plain", 6, name="key"),
            box(c + dn * .245, x, n, dn, (.038, .038, .050), "sol_iron_plain", .2, name="key"),
            chip(c + dn * .160 + x * .042, x, dn, n, (.080, .024, .016), "sol_iron_plain", "key", .1, True), chip(c + dn * .204 + x * .034, x, dn, n, (.064, .020, .016), "sol_iron_plain", "key", .1, True)]
    return out[:3] + [p.weight("Key_2") for p in out[3:]]


# ---------------------------------------------------------------- 頭
BRIM = 1.660


def helm(rig):
    """平たい鍔の兜と、その下から顔を覆って胸へ垂れる濡れた布。顔の代わりに、布を押さえる帯が横に 1 本通る。"""
    hz = rig["Head"].head[2]
    ths = wrap(np.arange(20) * 18.0)
    # 鉢: 低く、上が平ら
    prof = [(BRIM - .012, .108, .122), (BRIM + .012, .108, .122), (BRIM + .020, .112, .126), (BRIM + .036, .112, .126), (BRIM + .042, .107, .121), (BRIM + .074, .103, .116), (BRIM + .094, .088, .100), (BRIM + .101, .050, .057), (BRIM + .102, 0, 0)]
    L = Loft([(i, z, x, y, y, .006, 2.5) for i, (z, x, y) in enumerate(prof)])
    P = grid_at(L, ths, np.arange(len(prof)), -.012 * bump(ths, 132, 30)[None] * bump(np.arange(len(prof)), 5.5, 1.4)[:, None])
    out = [sheet(P, "sol_iron", True, flip=B._grid_flip(P), name="crown", edge=np.tile(np.array([.05, .05, .012, .012, .05, .05, .05, .05, .05])[:, None], (1, 20)))]
    # 鍔: 横に長い。左の前が欠け、右の後ろが曲がっている
    th = wrap(np.arange(24) * 15.0)
    q = np.array([0, .30, .72, 1.0])
    H, Q = np.meshgrid(th, q, indexing="xy")
    chip = 1 - .30 * bump(H, 58, 9) - .12 * bump(H, 74, 7)
    s, c = np.sin(np.radians(H)), np.cos(np.radians(H))
    e = 2 / 2.5
    x = np.sign(s) * np.abs(s)**e * (.106 + (.270 * chip - .106) * Q)
    y = -np.sign(c) * np.abs(c)**e * (.120 + (.186 * chip - .120) * Q) + .006
    z = BRIM + .004 - .026 * Q**1.6 - .020 * bump(H, -140, 30) * Q**2 + .004 * noise2(H / 30, Q * 2, 3) * Q
    P = np.stack([x, y, z], -1)
    out.append(thick(P, .007, "sol_iron", True, inner="full", rim=.004, rim_w=.014, flip=bool(np.sum(np.cross(P[1, 1] - P[1, 0], P[2, 0] - P[1, 0]) * UP) < 0), name="brim"))
    for i in range(6):
        a = 30 + 60 * i
        p = L.at(a, 2.5, .001)
        out.append(dome(p, norm((p - [0, .006, BRIM]) * [1, 1, 0]), .0085, .007, "sol_iron_plain", 5, 2, name="rivet"))
    out = [p.weight("Head").tint(wet=lambda V: np.clip(.35 + 2.2 * V[:, 0], 0, 1)) for p in out]
    # 顔と首を覆う布。鍔の内側から、鎖骨まで。口と鼻のあたりだけ、わずかに貼りつく
    prof = [(BRIM + .004, .100, .112, .112), (1.640, .098, .113, .110), (1.624, .093, .110, .105), (1.612, .090, .107, .101), (1.592, .088, .107, .098), (1.580, .090, .112, .096), (1.540, .078, .112, .082), (1.500, .070, .080, .078), (1.462, .118, .108, .112), (1.415, .190, .142, .150)]
    ths = wrap(np.arange(18) * 20.0)
    L = Loft([(i, z, x, f, b, .004, 2.15) for i, (z, x, f, b) in enumerate(prof)])
    T, H = np.meshgrid(np.arange(len(prof)), ths, indexing="ij")
    fold = .0080 * np.cos(np.radians(H) * 7 + 1.2 * noise2(H / 60, T * .5, 5)) * smoothstep(4, 8, T) + .003 * np.sin(T * 2.1 + H / 25)
    face = .008 * bump(H, 0, 13) * bump(T, 2.3, 1.0) - .016 * bump(H, 0, 15) * bump(T, 5.4, .55) + .006 * bump(H, 0, 40) * bump(T, 6.2, .5)
    P = L.at(H, T, fold + face)
    P[-1, :, 2] -= .020 * noise2(ths / 25, .4, 8) + .012
    nk = lambda V: (lambda k, d: {"Head": k, "Neck": (1 - k) * (1 - d), "UpperChest": (1 - k) * d})(smoothstep(hz - .020, hz + .055, V[:, 2]), smoothstep(1.500, 1.430, V[:, 2]))
    out.append(thick(P, .005, "sol_veil", True, flip=B._grid_flip(P), name="shroud").weight(nk).tint(wet=lambda V: np.clip(.25 + smoothstep(1.60, 1.42, V[:, 2]) * .7, 0, 1)))
    P = L.at(np.tile(ths, (4, 1)), np.tile(np.array([2.70, 2.90, 4.20, 4.40])[:, None], (1, 18)), np.array([.002, .009, .009, .002])[:, None])      # 布を押さえる横の帯
    out.append(sheet(P, "sol_tabard", True, flip=B._grid_flip(P), name="band").weight("Head"))
    # 前へ垂れる布の端 (揺れる)
    rig.add_chain("Veil_", "Neck", [(0, -.108, 1.500), (0, -.158, 1.385), (0, -.168, 1.265)], stiff=15.0, damp=8.0, grav=5.5, r=.02, inertia=.2, limit=100, fold=55, follow=.7)
    U, V = np.meshgrid(lin(-1, 1, 6), lin(0, 1, 7), indexing="xy")
    x = U * (.066 + .020 * V)
    y = -np.interp(V, [0, .4, .7, 1], [.104, .152, .168, .172]) + .030 * U**2 * (1 - .5 * V) - .007 * np.cos(U * 8 + V)
    z = 1.532 - V * (.262 + .030 * noise2(U * 2.4, .3, 5) - .05 * bump(U, .9, .25))
    P = np.stack([x, y, z], -1)
    out.append(thick(P, .004, "sol_veil", ref=[0, .1, 1.4], name="veil").weight(B.by_grid(P, B.cloth_weights([0.0], x, V, ["Veil_"], rig, [0, .5, 1], "Neck", .10))).tint(wet=lambda V: np.clip((1.50 - V[:, 2]) / .22, 0, 1)))
    return out


# ---------------------------------------------------------------- 手足
def sode(rig, k=1.0, n=3):
    """左の肩: 縦に吊った四角い横板 n 枚 (丸い肩当てにしない)。"""
    ua = rig["LeftUpperArm"]
    ax = norm(ua.dir + np.array([-.06, 0, -.95]))
    out_d = ortho(LEFT + UP * .25, ax)
    c = ua.head + UP * .034
    L = Loft([(0, -.030 * k, .084 * k, .070 * k, .03, 0, 3.4), (.15, -.018 * k, .102 * k, .088 * k, .03, 0, 3.8), (1, .190 * k, .112 * k, .100 * k, .03, 0, 4.0)], c, ax, out_d, FRONT)
    t, o = lames(n, .010, 2)
    P = grid_at(L, np.array([-84, -54, -40, 0, 40, 54, 84.]), t, o[:, None])
    top = c - ax * .035 * k
    out = [thick(P, .006, "sol_iron", rim=.004, rim_w=.011, ref=c, name="sode").weight({"LeftShoulder": .40, "LeftUpperArm": .60})]
    out.append(tube([top - out_d * .055 + UP * .012, top + out_d * .030 + UP * .016, L.at(0, .22, .014)], .0055, "sol_leather", 4, 4.0, up=norm(UP + out_d), name="strap").weight({"LeftShoulder": .7, "LeftUpperArm": .3}))
    return out


def limbs(rig):
    la, ll = rig["LeftLowerArm"], rig["LeftLowerLeg"]
    wet = lambda V: np.clip(.25 + smoothstep(.95, .15, V[:, 2]) * .85, 0, 1)

    def plates(bone, keys, front, span, n, w, name):
        L = Loft(keys, bone.head, bone.dir, front, LEFT if name == "greave" else None)
        t, o = lames(n, .007, 2)
        P = grid_at(L, lin(-span, span, 7), t, o[:, None] + .004)
        return thick(P, .005, "sol_iron", rim=.003, rim_w=.009, ref=(bone.head + bone.tail) / 2, name=name).weight(w)
    fa = la.length
    vam = plates(la, [(0, fa * .22, .053, .050, .050, 0, 2.6), (1, fa * .96, .040, .038, .038, 0, 2.6)], ortho([.7, .5, .5], la.dir), 128, 3, "LeftLowerArm", "vambrace")
    gre = plates(ll, [(0, .045, .064, .070, .070, 0, 2.6), (.4, .15, .062, .062, .076, 0, 2.6), (1, ll.length - .055, .052, .056, .056, 0, 2.6)], FRONT, 112, 4, "LeftLowerLeg", "greave")
    # 手の甲の四角い板
    h = rig.hand["Left"]
    k = h["k"]
    back = chip(h["wrist"] + (h["along"] * .050 - h["palm"] * .0195) * k, h["thumb"], h["along"], -h["palm"], (.080 * k, .070 * k, .012), "sol_iron_plain", "handplate", .25).weight("LeftHand")
    common = [B.sleeve(rig, "sol_quilt", r0=.062, r1=.036, sides=10, rows=13).tint(wet=.4), B.hand(rig, "sol_glove", detail=0), vam, gre, back,
              B.trousers(rig, "sol_trousers", r=.082, rows=13, sides=10).tint(wet=wet), B.boot(rig, "sol_leather", "sol_leather", top=.26, width=1.06, nu=8, rows=9)]
    left, right = common + sode(rig, 1.08), [mirror(p) for p in common + sode(rig)]
    return [p.tint(wet=.85) if p.name in ("sode", "vambrace", "greave") else p for p in left] + right


# ---------------------------------------------------------------- 塩と貝
def barnacle(p, d, r, h=.70):
    """貝 1 個 (15 三角形)。口の奥は暗い。"""
    q = revolve([(-.004, r), (r * h, r * .52), (r * h * .35, .001)], p, "salt", d, ortho([.3, -.8, .5], d), 5, name="shell")
    q.mat = ["void" if max(f) >= 10 else "salt" for f in q.F]          # 奥の 1 周の面だけ
    return q


def colony(where, spots, seed):
    """貝の群れ。spots: [(u, v, 広がり, 個数, いちばん大きい貝の半径), ...]。大きい貝のまわりに小さい貝が寄る。"""
    rs, out = np.random.RandomState(seed), []
    for u, v, w, n, r in spots:
        for i in range(n):
            g = rs.uniform(0, 2 * np.pi)
            a = w * (i / n)**.6
            p, d = where(u + a * np.cos(g), v + a * np.sin(g))
            out.append(barnacle(p, norm(d + rs.normal(size=3) * .16), r * (1 - .62 * (i / n)) * rs.uniform(.85, 1.15)))
    return out


def cubes(where, center, spread, n, size, seed, aim):
    """where(u, v) の面に、四角い塩の升目を n 個。真ん中ほど大きい。先の尖った民の塩と違い、角の立った塊になる。"""
    rs, out = np.random.RandomState(seed), []
    for _ in range(n):
        u, v = np.clip(rs.normal(size=2) * .55, -1, 1)
        p, d = where(center[0] + u * spread[0], center[1] + v * spread[1])
        g = np.exp(-(u * u + v * v) * 1.4)
        s = size * (.35 + .75 * g) * rs.uniform(.75, 1.2)
        out.append(crystal(p, d * .6 + np.asarray(aim) * .7 + rs.normal(size=3) * .20, s, s * .50, rs, "salt", 4, True))
    return out


def back(th, z):
    p = TORSO.at(th, z, .026)
    return p, norm((p - np.array([0, .02, z])) * [1, 1, .2])


def crust(rig):
    """体に付いている分。左の背から腰、左脚の外に、貝と塩。右半身と胸の前には無い。"""
    out = [join(cubes(back, (132, 1.34), (26, .07), 9, .062, 3, [.3, .5, .6]) + [barnacle(*back(t, z), r) for t, z, r in (
        (100, 1.24, .020), (118, 1.20, .024), (134, 1.17, .017), (108, 1.12, .018), (150, 1.23, .020), (126, 1.09, .015), (92, 1.16, .015), (160, 1.13, .014))], "salt").weight(trunk)]
    ll, ul = rig["LeftLowerLeg"], rig["LeftUpperLeg"]

    def shin(a, d):
        ax = np.array([np.sin(a * B.DEG), -np.cos(a * B.DEG), 0])
        return ll.head + ll.dir * d + ax * .072, ax
    out.append(join([barnacle(*shin(a, d), r) for a, d, r in ((70, .09, .020), (95, .14, .024), (58, .17, .016), (84, .21, .018), (110, .24, .020), (66, .27, .015), (92, .31, .017))]
                    + cubes(shin, (92, .33), (34, .05), 6, .044, 17, [.5, 0, .5]), "salt").weight("LeftLowerLeg"))
    ua = rig["LeftUpperArm"]
    ax, o = ua.dir, ortho(LEFT + UP * .4, ua.dir)

    def arm(u, v):
        d = norm(o * np.cos(v) + np.cross(ax, o) * np.sin(v))
        return ua.head + UP * .03 + ax * u + d * (.092 + .10 * u), d
    out.append(join(cubes(arm, (.02, .1), (.05, .7), 8, .066, 23, [.4, .2, .8]) + [barnacle(*arm(u, v), r) for u, v, r in ((.10, -.4, .019), (.13, .1, .022), (.09, .5, .016), (.16, .45, .017), (.15, -.25, .014))], "salt")
               .weight({"LeftShoulder": .40, "LeftUpperArm": .60}))
    pts = np.array([[.225, .05, 1.47], [.15, .118, 1.452], back(150, 1.34)[0], back(140, 1.20)[0], back(146, 1.06)[0], back(140, 1.02)[0] + [0, .006, 0]])
    path = pchip(np.arange(6), pts, lin(0, 5, 11))
    out.append(tube(path, .0042 * np.interp(np.arange(11), [0, 2, 8, 10], [.7, 1.2, 1.1, .4]), "kelp", 4, 4.6, up=norm((path - [0, .01, 0]) * [1, 1, .1]), name="kelp").weight(trunk))
    return out


def salt_growth(rig):
    """部品 Salt: 左肩に積もった四角い塩の山。盾を下ろさないまま育った重さで、輪郭の左だけが高い。"""
    sh = rig["LeftShoulder"].tail
    w = {"UpperChest": .50, "LeftShoulder": .50}

    def top(u, v):
        return sh + np.array([-.030 + u, .045 + v, .040 - 1.6 * u * u]), norm([u * 5, v * 3 + .1, 1])
    lumps = [box(sh + p, norm([1, a, 0]), norm([-a, 1, .1]), norm([.05, -.1, 1]), s, "salt", .10, name="salt") for p, a, s in (
        ([-.010, .050, .040], .3, (.150, .160, .085)), ([-.050, .090, .064], -.2, (.100, .095, .100)), ([.050, .030, .050], .7, (.085, .095, .070)))]
    a = join(lumps + cubes(top, (0, 0), (.075, .085), 18, .112, 21, [.25, .25, .8]) + cubes(back, (146, 1.36), (22, .06), 9, .095, 5, [.2, .8, .5]), "salt").weight(w)
    b = join([barnacle(*top(u, v), r) for u, v, r in ((.07, -.07, .024), (.10, .02, .020), (.02, -.09, .022), (-.05, -.08, .018), (.09, .09, .021))], "shell").weight(w)

    def hip(t, z):
        p = TORSO.at(t, z, .060)
        return p, norm(p * [1, 1, 0])
    c = join(cubes(hip, (98, .965), (26, .045), 9, .080, 31, [.5, .1, .5]), "salt").weight({"Hips": .8, "LeftUpperLeg": .2})
    return [a, b, c]


# ---------------------------------------------------------------- 近衛
def guard(rig):
    """部品 Guard: 兜の上に立つ四角い板、肩から垂れるまっすぐな外套、腰の左右の横板。城の前に立つ者の姿。"""
    out = []
    # 前立て: 門の板を並べた冠。高さはふぞろいで、左端は折れている
    for i, h in enumerate((.105, .150, .185, .160, .060)):
        x = (i - 2) * -.060
        c = np.array([x, -.085 + 2.2 * x * x, BRIM + .046 + h / 2])
        out.append(chip(c, norm([1, 4.4 * x, 0]), norm([.55 * x, -.10, 1]), norm([4.4 * x, -1, 0]), (.048, h, .014), "sol_iron_plain", "crest", .10, True).weight("Head"))
    H, V = np.meshgrid(lin(-74, 74, 7), np.array([0, .2, .8, 1]), indexing="xy")
    L = Loft([(0, BRIM + .050, .125, .100, .10), (1, BRIM + .078, .130, .104, .10)])
    out.append(thick(L.at(H, V), .006, "sol_iron", rim=.002, ref=[0, 0, BRIM], name="crest").weight("Head"))
    # 襟: 首の後ろに立つ四角い板
    H, V = np.meshgrid(lin(98, 262, 9), np.array([0, .5, 1]), indexing="xy")
    L = Loft([(0, 1.425, .165, .11, .138, 0, 3.2), (1, 1.545, .150, .11, .140, .014, 3.2)])
    P = L.at(H, V)
    out.append(thick(P, .006, "sol_iron", inner="full", rim=.004, rim_w=.012, ref=[0, 0, 1.48], name="collar").weight({"UpperChest": .85, "Neck": .15}))
    # 外套: 襞の少ない、旗のような布。腰から下は、裾の骨で揺れる
    U, V = np.meshgrid(lin(-1, 1, 12), lin(0, 1, 9), indexing="xy")
    z = 1.440 + (.235 - 1.440) * V + .030 * np.abs(noise2(U * 6, .3, 4)) * smoothstep(.8, 1, V) + .10 * smoothstep(.62, .80, U) * smoothstep(.85, 1, V)
    wide = np.interp(V, [0, .08, .4, 1], [.150, .205, .235, .275])
    y = np.interp(V, [0, .08, .3, .45, 1], [.150, .186, .192, .196, .262]) - .050 * U**2 * (1 - .4 * V) + .012 * B.pleat((U + 1) * 2.6 + .3 * noise2(U * 2, V, 3), .9) * smoothstep(.05, .5, V)
    P = np.stack([U * wide, y, z], -1)
    k = smoothstep(1.02, .84, z)
    mid = smoothstep(.70, .42, z)
    l = np.clip(U * .9 + .5, 0, 1)
    W = {n: v.reshape(z.shape) * (1 - k) for n, v in trunk(P.reshape(-1, 3)).items()}
    for s, side in ((l, "L"), (1 - l, "R")):
        W[f"SkirtB{side}_1"], W[f"SkirtB{side}_2"] = k * s * (1 - mid), k * s * mid
    out.append(thick(P, .006, "sol_cape", inner="full", ref=[0, -.2, .9], name="cape").weight(B.by_grid(P, W)).tint(wet=lambda V: np.clip((1.05 - V[:, 2]) / .85, 0, 1)))
    # 腰の左右の横板
    for s, side in ((1, "Left"), (-1, "Right")):
        t, o = lames(3, .009, 2)
        P = grid_at(TORSO, 90 * s + lin(-34, 34, 5), 1.005 + (.755 - 1.005) * t, .040 + .040 * t[:, None] + o[:, None])
        P[..., 2] = (1.005 + (.755 - 1.005) * t)[:, None]
        out.append(thick(P, .006, "sol_iron", rim=.004, rim_w=.011, ref=[0, 0, .9], name="tasset").weight(
            lambda V, side=side: (lambda k: {"Hips": 1 - k, side + "UpperLeg": k})(.62 * smoothstep(1.0, .78, V[:, 2]))))
    return out


# ---------------------------------------------------------------- 剣と盾 (原点 = 握り、+Z = 刃先・盾の上、-Y = 切る側・盾の表)
SWORD_TIP = .84
SHIELD = dict(top=.450, low=-.590, half=.295, shift=.120)
_XS = float(np.sign(Rig(BUILD)["WeaponL"].R[:, 0] @ Rig(BUILD).hand["Left"]["along"]))      # 骨 WeaponL の x で、指先のある側 (体の内側)
EDGE = [((-SHIELD["shift"] + sx * SHIELD["half"]) * _XS, y, .125) for sx in (-1, 1) for y in (SHIELD["low"], SHIELD["top"] - (.2 if sx < 0 else 0))]     # 盾の四隅 (骨の座標。外の下・上、内の下・上)
BOARD = (min(e[0] for e in EDGE), max(e[0] for e in EDGE), SHIELD["low"], SHIELD["top"], .125)     # 盾の板の広がり (骨の座標)。check_clips.py が、剣や頭が貫いていないかを見る
HELD = [("WeaponR", "剣先", [(0, SWORD_TIP, 0)]), ("WeaponL", "盾の縁", EDGE)]                # check_clips.py が床への刺さりを見る点


def sword():
    """片刃で幅の広い、先を四角く落とした剣。刃は欠けている。"""
    zs = np.array([.070, .13, .21, .30, .36, .43, .52, .57, .66, .74, .80, .825])
    nick = np.array([0, 0, 0, .007, 0, 0, .010, 0, .004, 0, 0, .004])
    w = np.interp(zs, [.07, .60, .825], [.030, .036, .038])
    tk = np.interp(zs, [.07, .825], [.0060, .0042])
    ring = lambda z, w, t, n: [(0, -w + n), (t * .8, -w * .45), (t, 0), (t, w * .62), (-t, w * .62), (-t, 0), (-t * .8, -w * .45)]
    P = np.array([[(x, y, z - (.018 * (y / .035) if z > .79 else 0)) for x, y in ring(z, a, t, n)] for z, a, t, n in zip(zs, w, tk, nick)])
    P = np.concatenate([P, np.repeat(P[-1:].mean(1, keepdims=True), 7, 1)])
    e = np.tile([0, .02, .03, .012, .012, .03, .02], (len(P), 1)).astype(float)
    out = [sheet(P, "sol_blade", True, flip=B._grid_flip(P[:-1]), edge=e, name="blade").tint(wear=.65, wet=lambda V: smoothstep(.45, .05, V[:, 2]))]
    g = lin(-.080, .058, 6)
    out.append(tube(np.stack([0 * g, 0 * g, g], 1), np.interp(g, [-.08, -.02, .058], [.0135, .0155, .0140]), "sol_grip", 8, .95, up=[0, 1, 0], caps=False, name="grip"))
    X, Y = np.array([1., 0, 0]), np.array([0, 1., 0])
    out += [box([0, -.004, .066], X, Y, UP, (.034, .185, .024), "sol_iron_plain", .22, name="hilt"), box([0, 0, -.094], X, Y, UP, (.032, .046, .034), "sol_iron_plain", .25, name="hilt")]
    out += [barnacle([s * .005, y, z], [s, 0, 0], r) for s, y, z, r in ((1, .010, .105, .012), (1, -.006, .150, .009), (-1, .004, .125, .013), (1, .014, .185, .008), (-1, .012, .170, .009))]
    return out


def shield(xs):
    """潮門の板を切った盾。上は平ら、外側の上の角が折れ、内側の板に水位の目盛りが残る。xs は指先のある側 (骨 WeaponL の +X なら 1)。"""
    top, low, half = SHIELD["top"], SHIELD["low"], SHIELD["half"]
    face = lambda x: -(.112 + .022 * (1 - (x / half)**2))
    rs, out = np.random.RandomState(3), []
    cut = np.array([-1, -.60, -.21, .20, .58, 1.]) * half                       # 板 5 枚の境 (負が外側)
    for i in range(5):
        a, b = cut[i] + .002, cut[i + 1] - .002
        x, z = np.meshgrid(lin(a, b, 3), np.array([0, .25, .5, .75, .95, 1]), indexing="xy")
        t0 = {0: top - .235, 1: top - .070}.get(i, top + rs.uniform(-.006, .006))
        tops = t0 + (np.array([-.050, .045, .015]) if i == 0 else np.array([-.055, .018, .050]) if i == 1 else np.zeros(3))
        lows = low + rs.uniform(-.014, .014) + rs.uniform(-.010, .010, 3)
        zz = lows + (tops - lows) * z
        off = rs.uniform(-.003, .004)
        P = np.stack([x * xs, face(x) - off - .003 * (np.arange(3) == 1), zz], -1)
        out.append(thick(P, .030, "sol_wood", inner="full", rim=0, ref=[0, .5, 0], name="plank").tint(wet=lambda V: np.clip(.18 + .95 * smoothstep(.12, -.42, V[:, 2]), 0, 1), wear=.6))
    # 横の鉄帯 2 本と、上端に残った笠木の鉄
    for z0, h, a, b in ((.205, .030, -.985, .985), (-.330, .034, -.985, .985), (top - .012, .020, -.16, 1.01)):
        x, z = np.meshgrid(lin(a, b, 7) * half, z0 + np.array([-h, -h * .8, h * .8, h]), indexing="xy")
        P = np.stack([x * xs, face(x) - .008, z], -1)
        out.append(thick(P, .007, "sol_iron", rim=.002, ref=[0, .5, 0], name="bar").tint(wet=.7))
        for u in lin(a * .88, b * .88, 4):
            out.append(dome([u * half * xs, face(u * half) - .008, z0], [0, -1, 0], .012, .010, "sol_iron_plain", 5, 2, name="rivet"))
    # 吊り上げの輪
    t = np.linspace(0, 2 * np.pi, 11)
    out.append(tube(np.stack([np.sin(t) * .046, face(0) - .022 - .006 * np.cos(t), .148 + np.cos(t) * .046], 1), .0080, "sol_iron_plain", 5, caps=False, up=FRONT, name="ring"))
    out.append(box([0, face(0) - .018, .200], LEFT, FRONT, UP, (.040, .030, .030), "sol_iron_plain", .25, name="ring"))
    # 水位の目盛り: 内側の板に、長い線と短い線
    for i, z in enumerate(np.arange(-.20, .16, .058)):
        ln = .070 if i % 3 == 0 else .038
        x = half * .955 - ln / 2
        out.append(chip([x * xs, face(x) - .003, z], LEFT, UP, FRONT, (ln, .014, .008), "sol_mark", "mark"))
    # 貝: 下の外側に群れる。遠くでは白い点になる
    at = lambda u, v: (np.array([np.clip(u, -.94, .94) * half * xs, face(np.clip(u, -.94, .94) * half) + .001 - .012 * (abs(v + .330) < .036), max(v, low + .025)]), np.array([0, -1., 0]))
    out += colony(lambda u, v: at(u, v), [(-.62, -.44, .26, 13, .034), (-.10, -.52, .20, 8, .028), (-.72, -.19, .15, 7, .030), (.45, -.47, .16, 5, .024), (-.30, -.24, .12, 4, .022), (-.80, .08, .08, 3, .020)], 5)
    edge = lambda u, v: (np.array([-half * xs, face(half) + .012 + u, v]), np.array([-xs, -.35, 0.]))
    out += cubes(edge, (0, -.34), (.010, .14), 9, .055, 12, [-.4 * xs, -.3, .5])
    for p in out:
        p.V = p.V + [-SHIELD["shift"] * xs, 0, 0]
    # 裏: 縦の握りと、腕を通す帯
    b = np.array([[0, -.090, .095], [0, -.030, .088], [0, -.004, .066], [0, 0, .045], [0, 0, -.045], [0, -.004, -.066], [0, -.030, -.088], [0, -.090, -.095]])
    out.append(tube(b, [.010, .010, .012, .0150, .0150, .012, .010, .010], "sol_grip", 6, up=LEFT, name="handle"))
    a = lin(-.12, 1.12, 8) * np.pi
    ring = np.stack([0 * a - .185 * xs, -.040 + .068 * np.sin(a), .060 * np.cos(a)], 1)
    ring[[0, -1], 1] = -.095
    out.append(tube(ring, .0050, "sol_leather", 4, 5.5, up=np.array([norm([0, np.sin(x), np.cos(x)]) for x in a]), name="handle"))
    return out


def held(rig, bone, parts):
    """握りを原点にして作った物を、基準姿勢の手の骨へ合わせる。"""
    b = rig[bone]
    b.deform = True
    for p in parts:
        p.V = b.head + p.V @ np.stack([b.R[:, 0], -b.R[:, 2], b.R[:, 1]])
        p.weight(bone)
    return parts


def build_parts():
    rig = Rig(BUILD)
    side = float(np.sign(rig["WeaponL"].R[:, 0] @ rig.hand["Left"]["along"]))
    body = torso(rig) + skirts(rig) + key(rig) + limbs(rig) + crust(rig)
    return rig, {"Body": body, "Helm": helm(rig), "Sword": held(rig, "WeaponR", sword()), "Shield": held(rig, "WeaponL", shield(side)), "Salt": salt_growth(rig), "Guard": guard(rig)}
