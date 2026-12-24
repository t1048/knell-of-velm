"""屋根の部品: roof_4・roof_ridge_4・chimney (art.md 8 章 区域 B)。

傾き 15 度。roof_4 の原点は、軒の高さ (z = +2 で y 0)。棟の側 (z = −2) で y 1.0718 (RISE) になる。
次の 1 枚は (0, RISE, −4)。瓦の面は、当たりの面 (STAND) の −9 cm から +6 cm に収める。
"""
import numpy as np

from kit import Mesh, unit
from shapes import lathe, tube
from slabs import plate
from town import T15, bar

RISE = 4 * T15
C15, S15 = np.cos(np.radians(15)), np.sin(np.radians(15))
N15 = np.array([0, C15, S15])
STAND = .085                                                             # 足が立つ面の、下地からの高さ
ROWS, DZ = 5, .8
ARC = np.radians([0, 60, 120, 180])


def on(x, z, h=0.0):
    """屋根の上の点。z は水平の位置、h は面に垂直な高さ。"""
    return np.array([x, (2 - z) * T15, z]) + N15 * h


def roof_shade(p):
    return 1.0, .45, .20


def cover(m, x, z0, z1, r0, r1, lift, turn=0.0, salt=None, tag=0, drop=0.0):
    """丸瓦 1 枚。z0 = 下の端。6 三角形と、下の端のふた 2。"""
    def arc(z, r, h):
        return [on(x + np.cos(a) * r + turn * (z - z1), z, np.sin(a) * r * .78 + h) for a in ARC]
    A, B = arc(z0, r0, lift), arc(z1, r1, 0.0)
    ns = [np.array([np.cos(a), np.sin(a) * C15, np.sin(a) * S15]) for a in np.radians([18, 62, 118, 162])]
    seed = (round(x * 4) / 4, 0, (z0 + z1) / 2)
    for k in range(3):
        o = [.42 if j in (0, 3) else 1.0 for j in (k, k + 1)]
        m.face([A[k], A[k + 1], B[k + 1], B[k]], [ns[k], ns[k + 1], ns[k + 1], ns[k]], "roof_tile", 2, seed=seed, occ=[o[0], o[1], o[1] * .62, o[0] * .62], salt=salt, wear=[.5, .5, 0, 0])
    m.face([A[0] - N15 * (lift + drop), A[1], A[2], A[3] - N15 * (lift + drop)], (0, -S15, C15), "roof_tile", 3, seed=(seed[0], seed[2], 0), occ=[.3, .8, .8, .3], salt=salt)


def pan(m, x0, x1, z0, z1, salt=None, occ=.62):
    """丸瓦の間の、平たい瓦。"""
    seed = (round((x0 + x1) * 2) / 4 if abs((x0 + x1) / 2) < 1.8 else np.sign(x0 + x1) * 2, 0, (z0 + z1) / 2)
    m.face([on(x0, z0, .024), on(x1, z0, .024), on(x1, z1, 0), on(x0, z1, 0)], N15, "roof_tile", 2, seed=seed, occ=[occ, occ, occ * .6, occ * .6], salt=salt)
    m.face([on(x0, z0, .024), on(x1, z0, .024), on(x1, z0, -.02), on(x0, z0, -.02)], (0, -S15, C15), "roof_tile", 3, seed=(seed[0], seed[2], 0), occ=.3, salt=salt)


# 形違いごとに: 抜けた丸瓦 {(列, 段)}、ずれた丸瓦 {(列, 段): (下へ, 横の傾き)}、抜けた平瓦 {(間, 段)}
KIND = [dict(gone={(5, 2)}, slip={(5, 3): (.16, .05), (2, 1): (.10, -.07)}, bare={(5, 1)}),
        dict(gone={(1, 1), (2, 1), (2, 2)}, slip={(6, 3): (.12, .06), (1, 2): (.20, -.05)}, bare={(1, 0), (2, 1)}),
        dict(gone={(3, 0), (6, 0)}, slip={(3, 1): (.14, .08), (7, 0): (.10, -.10)}, bare=set())]


def roof_4(v):
    """c = 落ちる縁の版。軒先の 2 段が塩で白く、所々で瓦が欠ける。いちばん下の列にだけ置く。"""
    m = Mesh(1700 + v, roof_shade)
    k = KIND[v]
    white = lambda row: {0: .985, 1: .945}.get(row) if v == 2 else None
    for i in range(8):
        x = -1.75 + .5 * i
        for j in range(ROWS):
            if (i, j) in k["gone"]:
                continue
            s, t = k["slip"].get((i, j), (0, 0))
            z0 = 2 - DZ * j
            z0 = min(z0 + s, 2.05) if j else z0
            jit = m.rng.uniform(-.004, .010)
            cover(m, x, z0, z0 - DZ - (0 if j == ROWS - 1 else .03), .138, .116, .022 + jit, t, white(j), drop=.05 if j == 0 else 0)
    L = 4 / 3
    for i in range(9):
        x0, x1 = max(-2, -2 + .5 * i - .15), min(2, -2 + .5 * i + .15)
        for j in range(3):
            if (i, j) in k["bare"]:
                continue
            pan(m, x0, x1, 2 - L * j, 2 - L * (j + 1), .970 if v == 2 and j == 0 else None)
    for (i, j) in k["bare"]:                                                # 下地の板
        x = -2 + .5 * i
        for q in range(2):
            a, b = 2 - L * (j + q / 2) - .02, 2 - L * (j + (q + 1) / 2) + .02
            m.face([on(x - .30, a, -.020), on(x + .30, a, -.020), on(x + .30, b, -.020), on(x - .30, b, -.020)], N15, "plank", 0,
                   uv=[(.21 + .14 * q, 0), (.21 + .14 * q, .15), (.27 + .14 * q, .15), (.27 + .14 * q, 0)], occ=.45)
        m.face([on(x - .30, 2 - L * j, -.050), on(x + .30, 2 - L * j, -.050), on(x + .30, 2 - L * (j + 1), -.050), on(x - .30, 2 - L * (j + 1), -.050)], N15, "plank", 0, uv=[(0, 0), (.01, 0), (.01, .01), (0, .01)], occ=.06)
    # 瓦の間から向こうが透けないようにする面、下の面 (軒下と路地から見える)、軒先の板
    m.face([on(-2, 2, -.055), on(2, 2, -.055), on(2, -2, -.055), on(-2, -2, -.055)], N15, "plank", 0, uv=[(0, 0), (0, 1), (1, 1), (1, 0)], occ=.12, salt=0)
    m.face([on(-2, 2, -.15), on(2, 2, -.15), on(2, -2, -.15), on(-2, -2, -.15)], -N15, "plank", 0, uv=[(0, 0), (0, 1), (1, 1), (1, 0)], occ=.35)
    m.face([on(-2, 2, -.02), on(2, 2, -.02), on(2, 2, -.15), on(-2, 2, -.15)], (0, -S15, C15), "plank", 0, uv=[(.30, 0), (.30, 1), (.334, 1), (.334, 0)], occ=.7, salt=white(1))
    if v == 2:                                                             # 折れて突き出た垂木
        for x, l in ((-1.25, .10), (.25, .22), (1.75, .06)):
            tube(m, [on(x, 1.5, -.20), on(x, 2.02 + l, -.20)], .045, 4, "plank", up=N15, smooth=False, caps=(False, True), plank=3)
    return m


def crest(m, x0, x1, r0, r1, lift, salt, y=0.0):
    """棟の大きな丸瓦 1 枚。x0 の側が上に重なる。"""
    a = np.radians([-14, 32, 68, 112, 148, 194])
    P = lambda x, r, h: [np.array([x, y + np.sin(t) * r * .86 + h, np.cos(t) * r]) for t in a]
    A, B = P(x0, r0, lift), P(x1, r1, 0)
    ns = [np.array([0, np.sin(t), np.cos(t)]) for t in a]
    s = (round((x0 + x1) * 2) / 4, 0, 0)
    d = np.sign(x0 - x1)
    for k in range(5):
        o = [.45 if j in (0, 5) else 1 for j in (k, k + 1)]
        m.face([A[k], A[k + 1], B[k + 1], B[k]], [ns[k], ns[k + 1], ns[k + 1], ns[k]], "roof_tile", 2, seed=s, occ=[o[0], o[1], o[1] * .6, o[0] * .6], salt=salt, wear=[.6, .6, 0, 0])
    m.face(A, (d, 0, 0), "roof_tile", 1, seed=(0, .5, s[0]), occ=[.3, .7, .9, .9, .7, .3], salt=salt)


def bed(m, a, b, salt, put=lambda x, y, z: (x, y, z)):
    """棟の瓦を受ける漆喰の土手。屋根の面へなじませる。"""
    for s in (-1, 1):
        q = [(a, .085, s * .20), (b, .085, s * .20), (b, -.075, s * .40), (a, -.075, s * .40)]
        m.face([put(*p) for p in q], unit(np.array(put(0, .8, s * .6)) - np.array(put(0, 0, 0))), "plaster", 2, seed=(np.sign(a) * 2, 0, 0), occ=[.32, .32, .55, .55], salt=salt)


def roof_ridge_4(v):
    """a = 続く棟。b = 端 (+X) に波の飾りが付く棟。c = 屋根の横の縁に沿って下る棟 (落ちる縁の印)。
    a・b の原点は棟の線 (roof_4 の y + RISE)。c は roof_4 と同じ原点で、x を 2 m ずらして置く。"""
    m = Mesh(1720 + v, roof_shade)
    if v < 2:
        n = 6
        e = np.linspace(-2, 2, n + 1)
        white = None if v == 0 else .80
        for i in range(n):
            crest(m, e[i + 1], e[i], .235, .205, .022, white if i > 2 or v == 0 else .5)
        bed(m, -2, 2, .35 if v == 0 else .7)
        if v:
            wave(m)
        return m
    i0 = m.count
    n = 6
    e = np.linspace(-2, 2, n + 1)
    for i in range(n):                                                    # X に沿って作り、Z へ向けて傾ける
        crest(m, e[i + 1], e[i], .200, .172, .020, 1.0 if i % 3 else .95)
    for s in (-1, 1):
        m.face([(-2, .06, s * .17), (2, .06, s * .17), (2, -.02, s * .26), (-2, -.02, s * .26)], (0, .8, s * .6), "plaster", 2, seed=(0, 0, 0), occ=[.45, .45, .75, .75], salt=1.0)
        m.face([(-2, -.02, s * .26), (2, -.02, s * .26), (2, -.24, s * .26), (-2, -.24, s * .26)], (0, 0, s), "plank", 0, uv=[(.30, 0), (.30, 1), (.35, 1), (.35, 0)], occ=.7, salt=.7)
    for i in range(i0, m.count):
        x, y, z = m.P[i]
        m.P[i] = np.array([z, 0, 0]) + on(0, x, y)                          # +X が軒 (z = +2)
        a, b, c = m.N[i]
        m.N[i] = np.array([c, b * C15 - a * S15, b * S15 + a * C15])
        if m.UV2[i][1] == 1:                                               # 端のふたの投影の向き
            m.UV2[i] = (m.UV2[i][0], 3)
            m.UV[i] = np.array([m.UV[i][0], m.UV[i][1]])
        elif m.UV2[i][1] == 2:
            m.UV[i] = np.array([0, m.UV[i][0]])
    fix_winding(m)
    return m


def fix_winding(m):
    """向きを変えた後、法線と合わない三角形を裏返す。"""
    for k, t in enumerate(m.T):
        a, b, c = (m.P[i] for i in t)
        if np.cross(b - a, c - a) @ (m.N[t[0]] + m.N[t[1]] + m.N[t[2]]) < 0:
            m.T[k] = (t[0], t[2], t[1])


def wave(m):
    """棟の端の、小さな波。巻いた波頭が外 (+X) を向く。"""
    c = [(-.40, -.08), (.12, -.08), (.06, .14), (.09, .30), (.17, .40), (.28, .41), (.37, .34), (.42, .24), (.46, .30), (.44, .42), (.34, .52), (.18, .54), (.02, .46), (-.12, .30), (-.25, .10)]
    i0 = m.count
    plate(m, c, .15, .022, layer="roof_tile", low=lambda y: 1.0)
    for i in range(i0, m.count):
        o, w, s, a = m.C[i]
        m.C[i] = np.array([o, w, .97, a])
    m.move((1.86, .10, 0), (0, 0, 0), i0)


# --- 煙突 -------------------------------------------------------------------
def chimney(v):
    """a = 笠石と、鐘の形の煙出し 2 つ。b = 笠石が割れて傾き、太い煙出し 1 つ。底は、15 度の屋根へ沈む分だけ下へ延ばす。"""
    m = Mesh(1740 + v, lambda p: (.62 + .38 * min(1, max(0, p[1] + .1) / .5), max(.2, .8 - p[1] / 2), .30 + (.35 if .1 < p[1] < .35 else 0)))
    k = .20
    def ring(y, h):
        c = h * k
        return [np.array(p) for p in ((h, y, -h + c), (h, y, h - c), (h - c, y, h), (-h + c, y, h), (-h, y, h - c), (-h, y, -h + c), (-h + c, y, -h), (h - c, y, -h))]
    prof = [(-.40, .60), (.95, .575), (1.98, .50)]
    occ = [.8, 1.0, .55]                                                   # 上は煤で暗い
    for a, (p, q) in enumerate(zip(prof, prof[1:])):
        A, B = ring(*p), ring(*q)
        for i in range(8):
            j = (i + 1) % 8
            n = np.cross(A[j] - A[i], B[i] - A[i])
            n = n if n @ ((A[i] + A[j]) * (1, 0, 1)) > 0 else -n
            ax = int(np.argmax(np.abs(n))) + 1
            m.face([A[i], A[j], B[j], B[i]], n, "plaster", ax, seed=(v * .75, .5, v * .75), occ=[occ[a], occ[a], occ[a + 1], occ[a + 1]], wear=.5 if i % 2 else 0)
    # 鉄の帯
    for (y0, h0), (y1, h1), o in (((1.24, .565), (1.25, .592), .6), ((1.25, .592), (1.37, .584), 1), ((1.37, .584), (1.38, .55), 1)):
        A, B = ring(y0, h0), ring(y1, h1)
        for i in range(8):
            j = (i + 1) % 8
            n = np.cross(A[j] - A[i], B[i] - A[i])
            n = n if n @ ((A[i] + A[j]) * (1, 0, 1) + (0, 4 * (o == 1 and y0 > 1.3), 0)) > 0 else -n
            m.face([A[i], A[j], B[j], B[i]], n, "iron", 0, uv=[(i * .12, 0), (i * .12 + .12, 0), (i * .12 + .12, .03), (i * .12, .03)], occ=o)
    if v == 0:
        m.block((0, 2.07, 0), (1.24, .20, 1.24), bevel=.045, jitter=.012, bottom=True)
        pots = ((-.24, .02, .17, .36), (.25, -.04, .15, .30))
    else:
        m.block((-.13, 2.07, .02), (.98, .19, 1.22), bevel=.05, jitter=.03, bottom=True, turn=(0, 2, 4))
        m.block((.50, 1.98, .10), (.30, .16, .62), bevel=.05, jitter=.10, bottom=True, turn=(8, 14, -17))
        pots = ((-.12, 0, .26, .42),)
    for x, z, r, h in pots:                                                 # 鐘の輪郭の煙出し
        i0 = m.count
        lathe(m, [(r, -.03, .5), (r * .80, h * .35, .9), (r * .72, h * .72, 1), (r * .50, h, .9, 1), (r * .36, h, .3), (0, h - .10, .02)], 7, "roof_tile", turns=.25, tag=.1)
        m.move((x, 2.17, z), (0, 0, 0), i0)
    return m
