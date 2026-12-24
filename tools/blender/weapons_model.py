"""武器と盾の形。原点 = 握りの中心。

Blender での向き: 刃先 +Z、切る側 -Y、盾の表 -Y、盾の上 +Z。
glb にすると刃先 +Y、切る側・盾の表 +Z になり、骨 WeaponR / WeaponL の軸とそのまま重なる。
"""
import numpy as np
from kov.mathx import norm, pchip, smoothstep, UP, FRONT, LEFT
from kov.mesh import join, sheet, thick, tube, revolve, dome, box, lin, Part
from kov.body import _grid_flip

Y = np.array([0, 1.0, 0])


def extra_materials(xs=1.0):
    from kov.materials import cloth, leather
    return {
        "shield_face": (cloth, dict(dark=(0.012, 0.021, 0.064), light=(0.037, 0.059, 0.150), salt=0.0, rough=0.62, emblem=(0.36, 0.33, 0.25), emblem_at=((-.055 * xs, .035), .40), weave=.005)),
        "wood": (leather, dict(dark=(0.035, 0.022, 0.014), light=(0.115, 0.072, 0.040), stitch=False)),
    }


def keeper_sword():
    """鐘守の直剣。鍔は鐘の口、柄頭は小さな鐘。"""
    zs = np.array([.070, .10, .20, .32, .44, .56, .64, .74, .82, .865, .895, .915, .926])
    half = np.interp(zs, [.07, .82, .865, .895, .915, .926], [.0300, .0232, .0205, .0140, .0062, .0004])
    tk = np.interp(zs, [.07, .82, .926], [.0052, .0036, .0012])
    full = smoothstep(.68, .58, zs)
    rows = []
    for z, w, t, f in zip(zs, half, tk, full):
        q = [(0, w), (t * .72, w * .62), (t, w * .30), (t * (1 - .75 * f), 0), (t, -w * .30), (t * .72, -w * .62)]
        rows.append([(x, y, z) for x, y in q] + [(-x, -y, z) for x, y in q])
    P = np.array(rows)
    e = np.tile([0, .009, .02, .02, .02, .009], 2)[None] * np.ones((len(zs), 1))
    blade = sheet(P, "steel", True, flip=_grid_flip(P), edge=e).tint(wear=.6)
    # 柄
    g = lin(-.082, .058, 9)
    grip = tube(np.stack([0 * g, 0 * g, g], 1), np.interp(g, [-.082, -.03, .058], [.0128, .0152, .0136]), "grip", 10, .92, up=Y, caps=False)
    parts = [blade, grip]
    for z in (-.084, .056):
        parts.append(revolve([(-.004, .012), (-.004, .0170), (.004, .0170), (.004, .012)], [0, 0, z], "brass_plain", UP, sides=12, sx=1.0))
    # 鍔: 中央の小鐘と、刃のほうへ反る腕
    parts.append(revolve([(.058, .010), (.058, .021), (.063, .0225), (.070, .0190), (.082, .0165), (.090, .0150), (.092, .0)], [0, 0, 0], "brass_plain", UP, sides=14, sx=.86))
    a = lin(-1, 1, 17)
    path = np.stack([0 * a, a * .098, .066 + .020 * np.abs(a) ** 2.6], 1)
    parts.append(tube(path, np.interp(np.abs(a), [0, .5, .88, 1], [.0085, .0072, .0082, .0100]), "brass_plain", 8, .9, up=UP))
    for s in (1, -1):
        parts.append(dome([0, s * .099, .083], [0, s * .6, 1], .0105, .012, "brass_plain", 8, 3))
    # 柄頭の小鐘 (口が下)
    parts.append(revolve([(-.086, .009), (-.090, .0140), (-.098, .0170), (-.108, .0185), (-.110, .0200), (-.113, .0198), (-.122, .0235), (-.127, .0260), (-.130, .0255), (-.128, .020), (-.118, .013), (-.112, 0)],
                         [0, 0, 0], "brass_plain", UP, sides=16))
    parts.append(revolve([(-.140, 0), (-.138, .0055), (-.132, .0070), (-.126, .0050), (-.116, .002)], [0, 0, 0], "iron", UP, sides=8))
    return join(parts, "keeper_sword")


def keeper_shield(xs=1.0):
    """鐘の輪郭をした木の盾。xs は、握った手から見て指先のある側 (骨 WeaponL の +X なら 1)。"""
    cx = -.055 * xs
    zz = np.array([-.355, -.342, -.31, -.26, -.18, -.08, .02, .12, .20, .262, .306, .334, .346])
    ww = pchip([-.355, -.31, -.24, -.10, .10, .20, .27, .315, .340, .346], [.262, .268, .236, .206, .190, .172, .136, .090, .040, .022], zz)
    U = np.array([-1, -.96, -.80, -.55, -.28, 0, .28, .55, .80, .96, 1.])

    def surf(u, z, w, off=0.0):
        zc = z - .028 * (1 - u**2) * smoothstep(-.20, -.355, z)      # 下端は口のように弧を描く
        y = -(.082 + .058 * (1 - (u * w / .27) ** 2) + .018 * (1 - (z / .35) ** 2) + off)
        return np.stack([cx + u * w, y, zc], -1)
    UU, ZZ = np.meshgrid(U, zz, indexing="xy")
    WW = np.repeat(ww[:, None], len(U), 1)
    P = surf(UU, ZZ, WW)
    parts = [thick(P, .011, "shield_face", inner="full", inner_mat="wood", rim=0, ref=[cx, .3, 0]).tint(wear=.6)]
    # 縁金
    loop = [(i, 0) for i in range(len(zz))] + [(len(zz) - 1, j) for j in range(1, len(U))] + [(i, len(U) - 1) for i in range(len(zz) - 2, -1, -1)] + [(0, j) for j in range(len(U) - 2, 0, -1)]
    edge = np.array([P[i, j] for i, j in loop]) + [0, .0055, 0]
    edge = np.vstack([edge, edge[:1]])
    c = edge.mean(0)
    parts.append(tube(edge, .0098, "brass_plain", 7, 1.05, up=np.array([ortho_out(p, c) for p in edge]), caps=False))
    # 帯: 鐘の帯と同じ位置に 3 本
    for z0, h in ((.205, .022), (-.170, .020), (-.300, .030)):
        z = np.array([z0 - h / 2, z0 - h * .36, z0 + h * .36, z0 + h / 2])
        w = np.interp(z, zz, ww)
        u, Z = np.meshgrid(lin(-.985, .985, 11), z, indexing="xy")
        Q = surf(u, Z, np.repeat(w[:, None], 11, 1), .0045)
        parts.append(thick(Q, .006, "brass_plain", rim=.001, ref=[cx, .3, 0]))
        for uu in (-.86, -.43, 0, .43, .86):
            if z0 > 0 and uu == 0:
                pass
            p = surf(np.array(uu), np.array(z0), np.interp(z0, zz, ww), .0045)
            parts.append(dome(p, [uu * .4, -1, 0], .0072, .007, "brass_plain", 7, 2))
    # 裏: 握り棒と腕の帯
    b = np.array([[0, -.118, .078], [0, -.050, .076], [0, -.012, .066], [0, 0, .048], [0, 0, 0], [0, 0, -.048], [0, -.012, -.066], [0, -.050, -.076], [0, -.118, -.078]])
    parts.append(tube(b, [.0085, .0085, .0105, .0135, .0150, .0135, .0105, .0085, .0085], "grip", 9, up=LEFT))
    a = lin(-.15, 1.15, 11) * np.pi
    ax = -.175 * xs
    ring = np.stack([0 * a + ax, -.036 + .072 * np.sin(a), .064 * np.cos(a)], 1)
    ring[[0, -1], 1] = -.130
    parts.append(tube(ring, .0045, "leather", 6, 5.0, up=np.array([norm([0, np.sin(x), np.cos(x)]) for x in a])))
    return join(parts, "keeper_shield")


def ortho_out(p, c):
    return norm((p - c) * [1, 0, 1])


def clear_vial(side=-1.0):
    """澄み水の小瓶 (腰に下げている物と同じ形)。原点は剣と同じ握りの中心で、WeaponR の骨へそのまま付ける。
    剣を握った手の、指の腹の側に沿わせて持つ。口は刃先の側。"""
    prof = [(-.062, 0), (-.060, .020), (-.050, .029), (-.015, .031), (.012, .024), (.026, .012), (.044, .011), (.047, .015), (.054, .015), (.056, 0)]
    axis = norm([.10 * side, .12, 1])
    c = np.array([.062 * side, -.030, .012])
    return join([revolve(prof, c, "brass_plain", axis, sides=14),
                 tube([c + axis * .030 + [np.cos(a) * .014, np.sin(a) * .014, 0] for a in np.linspace(0, 2 * np.pi, 11)], .0028, "cord", 5, caps=False, up=UP)], "clear_vial")
