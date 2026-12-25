"""人型で共通に使う部品: 手足の袖・手・靴・板金の当て物・垂れ布・外套。

すべて Rig から位置を取るので、体格 (Build) を変えればそのまま付いてくる。
左側を作り、mirror() で右側を作る。
"""
import numpy as np
from .rig import GRIP_TILT
from .mathx import norm, ortho, pchip, smoothstep, bump, noise2, fbm, UP, FRONT, LEFT
from .mesh import (Loft, Part, join, sheet, thick, tube, revolve, dome, box, mirror, grid_at, lin, rimmed, lames, by_joints)

DEG = np.pi / 180


def limb_grid(pts, keys, n, sides, front=FRONT, bend=0.05, disp=None):
    """折れ曲がる手足の筒の格子。pts は関節 (3 点)、keys は [(0..1 の位置, 横半径, 前半径, 後半径), ...]。
    disp(t, theta) は半径への足し分 (布の皺など)。"""
    pts = np.asarray(pts, float)
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
    fine = np.linspace(0, L[-1], 200)
    line = np.stack([np.interp(fine, L, pts[:, k]) for k in range(3)], 1)
    w = max(3, int(200 * bend / L[-1]))
    ker = np.hanning(2 * w + 1)
    pad = np.concatenate([line[:1] + (line[:1] - line[1:w + 1][::-1]), line, line[-1:] + (line[-1:] - line[-w - 1:-1][::-1])])
    line = np.stack([np.convolve(pad[:, k], ker / ker.sum(), "valid") for k in range(3)], 1)
    tan = norm(np.gradient(line, axis=0))
    t = np.asarray(n, float) if np.ndim(n) else np.linspace(0, 1, n)
    c = np.stack([np.interp(t, fine / L[-1], line[:, k]) for k in range(3)], 1)
    a = norm(np.stack([np.interp(t, fine / L[-1], tan[:, k]) for k in range(3)], 1))
    F = ortho(np.broadcast_to(np.asarray(front, float), a.shape), a)
    S = np.cross(a, F)
    S *= np.where(S[:, :1] < 0, -1, 1)
    k = np.array(keys, float)
    r = pchip(k[:, 0], k[:, 1:], t)
    th = np.arange(sides) * 2 * np.pi / sides
    T, H = np.meshgrid(t, th, indexing="ij")
    d = 0 if disp is None else disp(T, H)
    rs = r[:, :1] + d
    rf = np.where(np.cos(H) >= 0, r[:, 1:2], r[:, 2:3]) + d
    return c[:, None] + F[:, None] * (np.cos(H) * rf)[..., None] + S[:, None] * (np.sin(H) * rs)[..., None]


def wrinkles(amp, bands, seed=0, tight=9.0):
    """関節のまわりに寄る皺。bands: [(位置 0..1, 幅), ...]"""
    def f(t, th):
        a = sum(bump(t, c, w) for c, w in bands)
        ph = noise2(np.cos(th) * 1.3 + seed, np.sin(th) * 1.3 + t * 3, seed) * 2.2
        return amp * (0.25 + a) * (np.abs(np.sin(t * np.pi * tight + ph + np.sin(th) * 1.2)) ** 0.7 - 0.55)
    return f


def by_grid(P, W):
    """格子 P の各点に決めた重み W (名前 -> 同じ形の配列) を、最寄りの点から写す。"""
    Q = P.reshape(-1, 3)
    W = {k: np.asarray(v, float).reshape(-1) for k, v in W.items()}

    def f(V):
        idx = np.concatenate([np.argmin(((c[:, None] - Q[None]) ** 2).sum(-1), axis=1) for c in np.array_split(V, max(1, len(V) // 400))])
        return {k: v[idx] for k, v in W.items()}
    return f


# ---------------------------------------------------------------- 腕と手
def arm_weights(rig, side="Left"):
    ua, la, ha = (rig[side + n] for n in ("UpperArm", "LowerArm", "Hand"))
    return by_joints([(side + "UpperArm", la.head, norm(ua.dir + la.dir)), (side + "LowerArm", ha.head, la.dir), (side + "Hand", None, None)], 0.045)


def leg_weights(rig, side="Left"):
    ul, ll, ft = (rig[side + n] for n in ("UpperLeg", "LowerLeg", "Foot"))
    return by_joints([(side + "UpperLeg", ll.head, norm(ul.dir + ll.dir)), (side + "LowerLeg", ft.head, ll.dir), (side + "Foot", None, None)], 0.055)


def sleeve(rig, mat, r0=0.064, r1=0.033, puff=0.010, seed=1, start=-0.06, sides=12, rows=22):
    """上腕から手首までの袖 (左)。"""
    a, b, c = rig["LeftUpperArm"].head, rig["LeftLowerArm"].head, rig["LeftHand"].head
    a = a + rig["LeftUpperArm"].dir * start
    m = (r0 + r1) / 2
    keys = [(0, r0, r0, r0), (0.25, r0 + puff * 0.4, r0, r0), (0.46, m + puff, m + puff * 0.6, m + puff), (0.56, m * .98, m * .98, m), (.62, m * .93, m * .9, m * .92),
            (0.68, .035, .034, .034), (1, r1 * 0.9, r1 * 0.82, r1 * 0.82)]
    P = limb_grid([a, b, c], keys, rows, sides, disp=lambda t, h: wrinkles(0.007, [(0.42, 0.13), (0.55, 0.05), (0.15, 0.08)], seed)(t, h) * smoothstep(.67, .60, t))
    sh = rig["LeftUpperArm"].head
    base = arm_weights(rig)

    def w(V):
        W = base(V)
        k = smoothstep(-0.05, 0.05, (V - sh) @ rig["LeftUpperArm"].dir)
        W["LeftShoulder"] = (1 - k) * W["LeftUpperArm"]
        W["LeftUpperArm"] = W["LeftUpperArm"] * k
        return W
    return sheet(P, mat, True, ref=None, flip=_grid_flip(P), name="sleeve").weight(w)


def _grid_flip(P):
    from .mesh import _tube_flip
    return _tube_flip(P)


def hand(rig, mat, finger_r=0.0117, detail=1):
    """柄を握った左手。指の骨の角度 0 が握り。detail=0 は通常敵用 (約 960 → 約 440 三角形)。"""
    h = rig.hand["Left"]
    k, al, th, pa, w0 = h["k"], h["along"], h["thumb"], h["palm"], h["wrist"]
    keys = [(0, -0.012, .026, .021, .020), (1, 0.012, .028, .021, .021), (2, 0.040, .038, .021, .018), (3, 0.066, .0435, .020, .0125),
            (4, 0.084, .0435, .016, .008), (5, 0.094, .040, .009, .005), (6, 0.097, .034, .003, .002)]
    keys = [tuple([t] + [x * k for x in r]) for t, *r in keys]
    slant = h["tilt"] != GRIP_TILT              # 斜めの柄は、小指の側で手の平の付け根を通る。その分、手の平を薄くする
    if slant:
        keys = [x[:4] + (x[4] * f,) for x, f in zip(keys, (1, .92, .72, .72, .9, 1, 1))]
    L = Loft([x + (0.0, 2.6) for x in keys], w0, al, -pa, th)
    P = grid_at(L, np.arange(10) * 36.0, np.arange(7))
    P = np.concatenate([P, np.repeat(P[-1:].mean(axis=1, keepdims=True), 10, 1)])
    wr = rig["LeftHand"].head
    parts = [sheet(P, mat, True, flip=_grid_flip(P)).weight(by_joints([("LeftLowerArm", wr, al), ("LeftHand", None, None)], 0.02))]
    degs = np.array([126, 100, 70, 38, 4, -38, -74, -108, -134] if detail else [126, 92, 38, -20, -74, -134])
    for i, off in enumerate((0.0325, 0.0110, -0.0105, -0.0310)):
        path = np.array([rig.finger_point("Left", d, off) for d in degs])
        size = (1.0, 1.05, 1.0, 0.88)[i]
        rr = finger_r * k * size * pchip([-136, -110, -38, 0, 38, 70, 104, 128], [.80, .92, 1.0, .95, 1.06, .98, 1.12, 1.0], degs)
        C = h["C"] + h["handle"] * off * k
        up = norm(path - C)
        p = tube(path, rr, mat, 6 if detail else 5, 1.0, up=up, caps=bool(detail))
        f = "Index" if i == 0 else "Middle"

        def wf(V, C=C, f=f):
            d = np.degrees(np.arctan2(-(V - C) @ pa, (V - C) @ al * (np.cos(np.radians(h["tilt"])) if slant else 1)))
            d = np.where(d < -160, d + 360, d)
            a, b, c = smoothstep(116, 92, d), smoothstep(48, 28, d), smoothstep(-28, -48, d)
            return {"LeftHand": 1 - a, f"Left{f}Proximal": a * (1 - b), f"Left{f}Intermediate": a * b * (1 - c), f"Left{f}Distal": a * b * c}
        parts.append(p.weight(wf))
    tp = np.array(rig.thumb_path("Left"))
    base = w0 + (al * 0.006 + th * 0.012 + pa * 0.004) * k
    ctrl = np.vstack([base, tp])
    s = np.linspace(0, 1, 9 if detail else 6)
    path = pchip(np.linspace(0, 1, 5), ctrl, s)
    rr = finger_r * k * np.interp(s, [0, .3, .6, .8, 1], [1.5, 1.45, 1.12, 1.15, .92])
    j0, j1 = rig["LeftThumbProximal"], rig["LeftThumbDistal"]
    parts.append(tube(path, rr, mat, 8 if detail else 6, up=al).weight(by_joints(
        [("LeftHand", j0.head, j0.dir), ("LeftThumbProximal", j1.head, norm(j0.dir + j1.dir)), ("LeftThumbDistal", None, None)], 0.014)))
    return join(parts, "hand")


def claw_hand(rig, mat, nail, r=0.0098, nail_len=0.034):
    """指を開いた、骨ばった左手 (約 500 三角形)。先に rig.open_hands() を呼ぶ。nail は長い爪の素材。"""
    h = rig.hand["Left"]
    k, al, th, pa, w0 = h["k"], h["along"], h["thumb"], h["palm"], h["wrist"]
    keys = [(0, -0.012, .021, .018, .017), (1, 0.014, .024, .018, .018), (2, 0.044, .036, .017, .014), (3, 0.072, .042, .015, .010), (4, 0.092, .041, .011, .007), (5, 0.100, .034, .004, .003)]
    L = Loft([tuple([t] + [x * k for x in q]) + (0.0, 2.6) for t, *q in keys], w0, al, -pa, th)
    P = grid_at(L, np.arange(8) * 45.0, np.arange(6))
    P = np.concatenate([P, np.repeat(P[-1:].mean(axis=1, keepdims=True), 8, 1)])
    parts = [sheet(P, mat, True, flip=_grid_flip(P)).weight(by_joints([("LeftLowerArm", rig["LeftHand"].head, al), ("LeftHand", None, None)], 0.02))]
    for i, pts in enumerate(h["open"]):
        thumb = i == 4
        f = "Thumb" if thumb else "Index" if i == 0 else "Middle"
        n = len(pts)
        s = np.arange(2 * n - 1) / 2                # 節と、節の中ほど
        path = np.stack([np.interp(s, np.arange(n), pts[:, c]) for c in range(3)], 1)
        path[0] -= norm(pts[1] - pts[0]) * .012 * k
        rr = r * k * np.where(s % 1 == 0, 1.12, .80) * np.interp(s, [0, n - 1], [1.35 if thumb else 1.1, .82])
        d = norm(pts[1:] - pts[:-1])
        chain = [("LeftHand", pts[0], d[0])] + [(f"Left{f}{seg}", pts[j + 1], norm(d[j] + d[min(j + 1, n - 2)])) for j, seg in enumerate(("Proximal", "Distal") if thumb else ("Proximal", "Intermediate", "Distal"))]
        chain[-1] = (chain[-1][0], None, None)
        side = al if thumb else th
        parts.append(tube(path, rr, mat, 5, up=side, caps=False).weight(by_joints(chain, .012)))
        e, q = d[-1], pts[-1]
        ln = nail_len * k * (.8 if thumb or i == 3 else 1)
        c = norm(e + pa * .55)
        parts.append(tube([q - e * .010 * k, q + e * .004 * k, q + (e * .5 + c * .2) * ln, q + (e * .55 + c * .6) * ln], np.array([.95, .88, .55, .06]) * r * k, nail, 4, 1.15, up=side, caps=False).weight(chain[-1][0]))
    return join(parts, "claw_hand")


def ragged_tube(pts, keys, rows, sides, mat, weights, hem=.05, seed=1, disp=None, th=.004, name="ragged"):
    """裾や袖口が破れた筒。pts・keys・disp は limb_grid と同じ。rows は 0..1 の位置の並びで、最後の値で切れる。hem は破れの深さ (m)。"""
    P = limb_grid(pts, keys, rows, sides, disp=disp)
    a = np.arange(sides) * 2 * np.pi / sides
    n = (.75 * noise2(np.cos(a) * 2.3 + seed, np.sin(a) * 2.3, seed) + .5 * noise2(np.arange(sides) * 1.7, .5, seed + 1))[:, None]
    d = norm((P[-1] - P[-2]).mean(axis=0))
    P[-1] += d * hem * n
    P[-2] += d * hem * n * .35
    return thick(P, th, mat, True, flip=_grid_flip(P), name=name, strip=.3).weight(weights)


def gauntlet(rig, mat, cuff=0.062, length=0.17, th=0.004):
    """前腕の板金 + 手の甲の重ね板 (左)。"""
    h = rig.hand["Left"]
    k, al, tb, pa, w0 = h["k"], h["along"], h["thumb"], h["palm"], h["wrist"]
    la = rig["LeftLowerArm"]
    L = Loft([(0, -length, cuff, cuff * .92, cuff * .92), (1, -length * .86, cuff * .84, cuff * .80, cuff * .80), (2, -length * .5, .046, .043, .043),
              (3, -length * .15, .037, .034, .033), (4, 0.0, .0365, .033, .031), (5, 0.022, .046, .038, .035)], w0, al, -pa, tb)
    P = grid_at(L, np.arange(16) * 22.5, [0, .3, .7, 1.3, 2, 3, 4, 4.5, 5])
    ridge = bump((np.arange(16) * 22.5 + 180) % 360 - 180, 0, 28) * 0.006
    P += -pa * (ridge * np.interp(np.arange(9), [0, 2, 6, 8], [0, 1, 1, 0])[:, None])[..., None]
    a = thick(P, th, mat, True, rim=0.003, rim_w=0.012, ref=w0 - al * length / 2, flip=_grid_flip(P)).weight(
        by_joints([("LeftLowerArm", w0 + al * .004, al), ("LeftHand", None, None)], 0.02))
    # 手の甲: 3 枚の重ね板
    M = Loft([(0, .012, .036, .030, .02), (.4, .040, .044, .0295, .02), (.75, .066, .048, .0275, .02), (1, .088, .047, .022, .02)], w0, al, -pa, tb)
    t, o = lames(3, 0.0038, 3)
    ths = lin(-78, 78, 9)
    P = grid_at(M, ths, t, o[:, None] - 0.001)
    b = thick(P, 0.003, mat, ref=w0 + pa * .1).weight("LeftHand")
    knob = [dome(P[-3, j] - 0.0, -pa, .0065, .006, mat, 6, 2).weight("LeftHand") for j in (2, 4, 6)]
    return join([a, b] + knob, "gauntlet")


def cop(center, axis, front, side, r, h, mat, span=88, bulge=0.030, point=0.0, th=0.004, name="cop"):
    """肘・膝の当て金。axis 方向に高さ h、front へ膨らむ。"""
    L = Loft([(0, -h * .5, r, r, r), (1, h * .5, r * .97, r * .97, r)], center, axis, front, side)
    ts, ths = lin(0, 1, 7), lin(-span, span, 11)
    T, H = np.meshgrid(ts, ths, indexing="ij")
    dom = np.sin(np.pi * T) ** 0.7 * np.cos(H * DEG * 90 / span * .92) ** 0.75 * bulge + point * bump(H, 0, 16) * np.sin(np.pi * T)
    narrow = 0.5 + (T - 0.5) * (1 - 0.35 * (np.abs(H) / span) ** 2)
    P = L.at(H, narrow, dom)
    return thick(P, th, mat, rim=0.0025, rim_w=0.010, ref=center - norm(front) * r, name=name)


# ---------------------------------------------------------------- 脚と靴
def trousers(rig, mat, r=0.086, seed=3, rows=20, sides=12):
    a, b, c = rig["LeftUpperLeg"].head, rig["LeftLowerLeg"].head, rig["LeftFoot"].head
    a = a + UP * 0.05
    keys = [(0, r, r, r * 1.12), (.12, r, r, r * 1.15), (.3, r * .92, r * .95, r * .98), (.45, r * .82, r * .80, r * .86), (.54, r * .70, r * .72, r * .70),
            (.7, r * .66, r * .60, r * .80), (.88, .046, .046, .052), (1, .042, .044, .046)]
    P = limb_grid([a, b, c], keys, rows, sides, disp=wrinkles(0.009, [(.44, .10), (.64, .08), (.1, .1)], seed))
    base = leg_weights(rig)
    hp = rig["LeftUpperLeg"].head

    def w(V):
        W = base(V)
        k = smoothstep(-0.05, 0.05, (V - hp) @ rig["LeftUpperLeg"].dir)
        W["Hips"], W["LeftUpperLeg"] = (1 - k) * W["LeftUpperLeg"], W["LeftUpperLeg"] * k
        return W
    return sheet(P, mat, True, flip=_grid_flip(P), name="trousers").weight(w)


def boot(rig, mat, sole_mat, plate_mat=None, top=0.34, width=1.0, nu=12, rows=12, cap=False):
    """左の靴。plate_mat を渡すと甲に重ね板を付ける。nu・rows は面の細かさ (通常敵は 8 と 9)。
    cap=True で靴底の前後をふさぐ (近くで話す相手。ふさがないと、つま先の下に小さな穴が見える)。"""
    an, ball = rig["LeftFoot"].head, rig["LeftToes"].head
    tip = rig["LeftToes"].tail
    heel = np.array([an[0], an[1] + 0.058, 0.0])
    ax = norm((tip - an) * [1, 1, 0])
    Ln = np.dot(tip - heel, ax) + 0.012
    W = width
    # (t, 前後の位置, 横, 上, 下, 中心の高さ, 角ばり)
    ks = [(0, 0.0, .016, .022, .022, .040), (1, .010, .030, .045, .036, .040), (2, .045, .037, .062, .038, .040), (3, .10, .038, .060, .036, .038),
          (4, .15, .043, .043, .034, .036), (5, .195, .049, .028, .031, .033), (6, .235, .045, .019, .027, .029), (7, .258, .030, .011, .018, .024), (8, .268, .012, .003, .006, .022)]
    s = Ln / 0.268
    L = Loft([(t, h * s, x * W, f, b, c, 2.7) for t, h, x, f, b, c in ks], heel, ax, UP, LEFT)
    P = grid_at(L, np.arange(nu) * 360 / nu, lin(0, 8, rows))
    P = np.concatenate([np.repeat(P[:1].mean(1, keepdims=True), nu, 1), P, np.repeat(P[-1:].mean(1, keepdims=True), nu, 1)])
    P[..., 2] = np.maximum(P[..., 2], 0.004)
    foot_w = by_joints([("LeftFoot", ball, ax), ("LeftToes", None, None)], 0.03)
    parts = [sheet(P, mat, True, flip=_grid_flip(P)).weight(foot_w)]
    # 靴底
    SL = grid_at(Loft([(t, h * s, x * W + .004, .004, .012, .012, 3.2) for t, h, x, f, b, c in ks], heel - ax * .002, ax, UP, LEFT), np.arange(min(10, nu)) * 360 / min(10, nu), lin(0, 8, 8))
    if cap:
        SL = np.concatenate([np.repeat(SL[:1].mean(1, keepdims=True), SL.shape[1], 1), SL, np.repeat(SL[-1:].mean(1, keepdims=True), SL.shape[1], 1)])
    parts.append(sheet(SL, sole_mat, True, flip=_grid_flip(SL)).weight(foot_w))
    # 筒
    sh = Loft([(0, .045, .040, .052, .050), (1, .085, .042, .050, .050), (2, .13, .041, .040, .050), (3, .22, .049, .044, .064), (4, top, .058, .050, .070)],
              [an[0], an[1] - 0.004, 0], UP, FRONT)
    kn = rig["LeftLowerLeg"].head
    zz = lin(0, 4, min(8, rows - 3))
    P = grid_at(sh, np.arange(nu) * 360 / nu, zz, (0.0035 * np.sin(zz * 9 + 1))[:, None])
    shift = (kn - an) / (kn - an)[2]
    P += (shift * (P[..., 2:3] - an[2])) * [1, 1, 0]
    parts.append(thick(P, .006, mat, True, rim=.003, flip=_grid_flip(P)).weight(
        by_joints([("LeftFoot", an, UP), ("LeftLowerLeg", None, None)], 0.045)))
    if plate_mat:
        t, o = lames(4, .0055, 2)
        tt = 3.3 + t * 4.2
        P = grid_at(L, lin(-82, 82, 9), tt, o[:, None] + .004)
        parts.append(thick(P, .003, plate_mat, ref=heel + ax * .15).weight(foot_w))
    return join(parts, "boot")


def greave(rig, mat, top=0.055, bottom=0.37, th=0.004, keel=0.010, flare=0.012):
    """すね当て (左)。top/bottom は膝からの距離。"""
    ll = rig["LeftLowerLeg"]
    L = Loft([(0, top, .066, .064, .070), (1, top + .05, .066, .062, .078), (2, top + .13, .063, .057, .076), (3, bottom - .06, .049, .049, .058), (4, bottom, .053, .058, .058)],
             ll.head, ll.dir, FRONT, LEFT)
    ts, ths = rimmed(0, 4, 7, .15), np.array([-138, -128, -100, -72, -44, -20, -8, 0, 8, 20, 44, 72, 100, 128, 138.])
    T, H = np.meshgrid(ts, ths, indexing="ij")
    T2 = T - bump(H, 0, 40) * 0.55 * smoothstep(1.2, 0, T)      # 正面は膝へ尖る
    off = .006 + keel * bump(H, 0, 13) + flare * smoothstep(.5, 0, T) + flare * .5 * smoothstep(3.6, 4, T)
    return thick(L.at(H, T2, off), th, mat, rim=.003, rim_w=.010, ref=(ll.head + ll.tail) / 2, name="greave").weight("LeftLowerLeg")


def pauldron(rig, mat, size=1.0, n=3, th=0.005, lift=0.0, flare=0.020, name="pauldron"):
    """左の肩当て。丸い主板と、下へ重なる板 n 枚。最後の板は鐘の口のように開く。"""
    ua = rig["LeftUpperArm"]
    ax = norm(ua.dir + np.array([0.10, 0, -0.22]))
    up = ortho(UP + LEFT * .25, ax)
    k = size
    c = ua.head + UP * (0.012 + lift)
    main = Loft([(0, -.078 * k, .012 * k, .012 * k, .01), (.35, -.066 * k, .050 * k, .044 * k, .02), (1, -.036 * k, .082 * k, .073 * k, .05), (1.8, .008 * k, .097 * k, .087 * k, .05),
                 (2.6, .050 * k, .099 * k, .090 * k, .05), (3, .066 * k, .101 * k, .092 * k, .05)], c, ax, up, FRONT)
    ths = np.array([-118, -108, -84, -60, -38, -18, -7, 0, 7, 18, 38, 60, 84, 108, 118.])
    ts = np.array([0, .2, .5, 1, 1.5, 2.1, 2.7, 3])
    ridge = .007 * k * bump(ths, 0, 11)[None] * smoothstep(.2, 1.2, ts)[:, None]
    parts = [thick(grid_at(main, ths, ts, ridge), th, mat, rim=.004, rim_w=.012, ref=c + ax * .02, name=name).weight({"LeftShoulder": .42, "LeftUpperArm": .58})]
    for i in range(n):
        a0 = .040 * k + i * .036 * k
        fl = flare if i == n - 1 else .004
        r = .088 - i * .004
        L = Loft([(0, a0, r * k, (r - .008) * k, .05), (.6, a0 + .034 * k, (r + .002) * k, (r - .006) * k, .05), (1, a0 + .054 * k, (r + .002) * k + fl, (r - .006) * k + fl, .05)], c, ax, up, FRONT)
        s = 108 - i * 9
        parts.append(thick(grid_at(L, lin(-s, s, 13), [0, .5, .85, 1]), th * .8, mat, rim=.003 if i < n - 1 else .005, rim_w=.010,
                           ref=c + ax * a0, name=name).weight({"LeftShoulder": .22 - .07 * i, "LeftUpperArm": .78 + .07 * i}))
    for a in (-80, 80):
        p = main.at(a, 2.75, .001)
        parts.append(dome(p, p - (c + ax * .05), .008, .006, mat, 7, 2).weight({"LeftShoulder": .42, "LeftUpperArm": .58}))
    return join(parts, name)


# ---------------------------------------------------------------- 布
def pleat(x, sharp=0.75):
    """谷が細く山が丸い襞 (-1..1)。x は 1 で 1 襞。"""
    return np.abs(np.sin(np.pi * x)) ** sharp * 2 - 1.2


def cloth_weights(col_pos, x, v, chains, rig, seg_v, top, top_until=0.06):
    """布の重み。col_pos: 骨の列の横位置 (昇順)、chains: 列の名前、x/v: 格子の横と縦、seg_v: 節の縦位置。top: 付け根の骨。"""
    W = {}
    c = np.asarray(col_pos, float)
    X = np.clip(x, c[0], c[-1])
    keep = 1 - smoothstep(0, top_until, v)
    W[top] = keep
    for i, ch in enumerate(chains):
        lo = np.ones_like(X) if i == 0 else np.clip((X - c[i - 1]) / (c[i] - c[i - 1]), 0, 1)
        hi = np.ones_like(X) if i == len(c) - 1 else np.clip((c[i + 1] - X) / (c[i + 1] - c[i]), 0, 1)
        h = np.minimum(lo, hi)
        rest = np.ones_like(X)
        bones = rig.chains[ch]["bones"]
        for j, b in enumerate(bones):
            if j < len(bones) - 1:
                w = (seg_v[j + 1] - seg_v[j]) * 0.45
                k = smoothstep(seg_v[j + 1] - w, seg_v[j + 1] + w, v)
            else:
                k = np.zeros_like(X)
            W[b] = W.get(b, 0) + h * rest * (1 - k) * (1 - keep)
            rest = rest * k
    return W


def cloak(rig, mat, inner_mat, top_z=1.425, hem_z=0.27, width=0.40, depth=0.25, pleats=6.5, cols=5, segs=3, nu=49, nv=19,
          th=0.006, ragged=0.08, seed=11, parent="UpperChest", name="Cloak", phys=None, capelet=None):
    """背中の外套。骨の列 CloakA_, CloakB_.. を足し、重みまで付けて返す。"""
    def surf(s, v, fold=1.0):
        ph = s * 98 * DEG
        w = np.interp(v, [0, .08, .2, .45, 1], [0, .30, .46, .68, 1.0])
        x = (.160 + (width - .160) * w) * np.sin(ph * (1 - .10 * v))
        back = np.interp(v, [0, .06, .18, .5, 1], [.105, .150, .172, .185, .185 + depth * .32])
        edge = np.interp(v, [0, .05, .16, .5, 1], [.000, .030, .075, .080, .060])
        y = edge + (back - edge) * np.clip(np.cos(ph), 0, 1) ** .8
        zt = top_z + .018 * np.cos(ph) - .020 * np.abs(s) ** 3
        hem = hem_z + ragged * (fbm(s * 5 + 3, 0.3, seed) * .6 + .45 * np.abs(noise2(s * 17, .7, seed + 2))) + .05 * np.abs(s) ** 2
        z = zt + (hem - zt) * v
        p = np.stack([x, y, z], -1)
        if fold:
            warp = .55 * noise2(v * 1.5 + 5, s * 2.2, seed) * v + .55 * noise2(s * 3.0, 1.5, seed + 4)
            amp = np.interp(v, [0, .1, .4, 1], [.005, .012, .028, .050])
            f = pleat((s * .5 + .5) * pleats + warp) * (.75 + .5 * noise2(s * 6, v * 1.2, seed + 1))
            f = f + .32 * pleat((s * .5 + .5) * pleats * 2.3 + warp * 2.6) * (1 - .4 * v)
            n = np.stack([np.sin(ph) * 1.0, np.cos(ph) * 1.0 + .15, np.zeros_like(ph)], -1)
            p = p + norm(n) * (amp * (f + .55) * fold)[..., None]     # 体へ食い込まないよう外へ寄せる
        return p
    sv = np.linspace(0.03, 1.0, segs + 1)
    cs = np.linspace(-.82, .82, cols)
    chains = []
    for i, c in enumerate(cs):
        pts = [surf(np.array(c), np.array(v), 0) for v in sv]
        ch = f"{name}{'ABCDEFG'[i]}_"
        rig.add_chain(ch, parent, pts, z=np.array([np.sin(c * 1.7), np.cos(c * 1.7), 0]), **(phys or dict(stiff=8.0, damp=5.0, grav=14.0, r=.035, inertia=.22, limit=68, fold=36, behind=1)))
        chains.append(ch)
    S, V = np.meshgrid(np.linspace(-1, 1, nu), np.linspace(0, 1, nv) ** .92, indexing="xy")
    P = surf(S, V)
    p = thick(P, th, mat, inner="full", inner_mat=inner_mat, rim=.0015, rim_w=.02, ref=[0, -.1, .8], name="cloak")
    W = cloth_weights(cs, S, V, chains, rig, sv, parent, .10)
    p.weight(by_grid(P, W))
    p.tint(wet=lambda q: np.clip((1.02 - q[:, 2]) / .85, 0, 1))
    n_out = (nu - 1) * (nv - 1)
    p.dens = [1.0 if i < n_out else .5 for i in range(len(p.F))]
    if not capelet:
        return p
    # 肩の重ね布: 外套と同じ面の上に浮かせ、同じ重みで動かす (めり込まない)
    cm, depth_v, lift, cseed = capelet
    S2, V2 = np.meshgrid(np.linspace(-1, 1, 41), np.linspace(0, 1, 10), indexing="xy")
    vmax = depth_v * (1 + .22 * fbm(S2 * 4, .2, cseed) + .16 * np.abs(noise2(S2 * 15, .7, cseed)) - .30 * np.abs(S2) ** 3)
    Q = surf(S2, V2 * vmax)
    nn = norm(np.stack([np.sin(S2 * 98 * DEG), np.cos(S2 * 98 * DEG) + .15, 0 * S2], -1))
    Q = Q + nn * (lift * (.4 + V2) + .014 * V2 * (pleat(S2 * 5.5 + .5 * noise2(S2 * 3, V2, cseed)) + .9))[..., None]
    c = thick(Q, th * .8, cm, inner="full", ref=[0, -.1, 1.2], name="capelet")
    return p, c.weight(by_grid(Q, cloth_weights(cs, S2, V2 * vmax, chains, rig, sv, parent, .10))).tint(wet=.3)


def panel(rig, mat, th0, th1, base, top_z, hem_z, chains, col_th, seg_v, flare=0.05, pleats=3, nu=13, nv=13, amp=.012, parent="Hips",
          seed=5, off=.0, point=0.0, th=.005, inner_mat=None, wet=True, ragged=0.0, inner="full", name="", strip=1.0):
    """腰から垂れる布 1 枚。base は腰の Loft (t = z)。角度 th0..th1 (度) の範囲。ragged は裾の破れの深さ (m)、inner="strip" は裏を省く。"""
    ths = np.linspace(th0, th1, nu)
    H, V = np.meshgrid(ths, np.linspace(0, 1, nv), indexing="xy")
    q = (H - th0) / (th1 - th0)
    hem = hem_z + .018 * noise2(q * 6, .5, seed) - point * (1 - np.abs(q * 2 - 1))
    if ragged:
        hem = hem + ragged * (.8 * np.abs(noise2(q * 7.3, .3, seed + 3)) + .7 * noise2(q * 2.6, .8, seed + 4))
    z = top_z + (hem - top_z) * V
    ref = base.at(H, np.full_like(H, top_z), off)
    outd = norm((ref - np.array([0, ref[..., 1].mean() * 0, 0])) * [1, 1, 0])
    f = pleat(q * pleats + .25 * noise2(q * 3, V * 1.5, seed) + .1) * amp * (.25 + V * 1.0)
    P = ref * [1, 1, 0] + outd * (flare * V ** .8 + f)[..., None]
    P[..., 2] = z
    p = thick(P, th, mat, inner=inner, inner_mat=inner_mat or mat, rim=.001, ref=[0, 0, hem_z], name=name, strip=strip)
    p.weight(by_grid(P, cloth_weights(col_th, H, V, chains, rig, seg_v, parent, .12)))
    if wet:
        p.tint(wet=lambda q: np.clip((.80 - q[:, 2]) / .5, 0, 1))
    return p
