"""三つの鐘の大扉 great_gate_6 (art.md 8 章 区域 A)。口 6 x 5 m、枠 8 x 6 x 1 m。+Z が拠点の側。

印は 3 つ: a = 岸 (舟と波、左下)、b = 街 (屋根と波、右下)、c = 墓所 (塩の結晶、上。合わせ目をまたぐ)。
それぞれの印から彫った溝が、真ん中の錠へ集まる。最後の c は、合わせ目の上を流れ下って扉を割る。
光る面は kit_marks の材質で分けてあり、1 つずつ灯せる。
"""
import numpy as np

from kit import Mesh, Plane, back, bell, cross2, front, offset_line, unit
from parts_bells import GLYPH
from parts_build import strip, stud, torus
from parts_coast import backing, flank
from parts_stone import COURSE, FACE, OPEN, PIT, SKIRT, UPPER, UPPER_FACE, cap, ends, reveal, ring, wall_shade
from shapes import lathe, radius_at
from slabs import ngon, ribbon_flat

E = .25                                                                  # 壁の部品より厚い分
LINE = bell(3.0, 3.2, 5.0, legs=3, dome=9, flare=.16)
LEAF = offset_line(LINE, -.030)
LEAF[0, 1] = LEAF[-1, 1] = .015
HINGE = 2.86
FACE_Z, PIT_Z = .30, .245                                                # 扉の表と目地
SEAM = .012
EMBLEM = {"a": (-1.44, 2.02), "b": (1.44, 2.02), "c": (0.0, 3.66)}
DISC, LOCK, LOCK_R = .80, (0.0, .98), .30
BOSS_Z = FACE_Z + .065


def gate_frame(_=0):
    m = Mesh(1300, wall_shade)
    ys, face, opened = COURSE + UPPER[1:], FACE + UPPER_FACE, OPEN + [True, True, False, False]
    for pl in (front(), back()):
        f = pl.n[2] > 0
        for k in range(len(ys) - 1):
            flank(m, pl, 4, LINE, ys[k] if k else SKIRT, ys[k + 1], face[k] + E, PIT + E, opened[k], lap=.62 if f else .30, bottom=k == 0)
        if f:                                                             # 太い鐘の輪郭: 石の輪 2 重の間に真鍮の帯
            ring(m, pl, offset_line(bell(3.0, 3.2, 5.0, legs=2, dome=11, flare=.16), .40), [.34, .28], .24 + E, PIT + E, inner=False, offsets=[0, .025, .008], bevel=.032, chips=(2, 9))
            strip(m, offset_line(LINE, .385), .075, .27 + E, 1, .035, layer="brass", ends_=False)
        ring(m, pl, LINE, [.36], .30 + E, .21 + E, inner=True, offsets=[0, .012], bevel=.034)
        backing(m, pl, 4, LINE, SKIRT, 3.2, PIT - .008 + E, 1)
        backing(m, pl, 4, LINE, 3.2, 5.95, PIT - .008 + E, 7)
    reveal(m, LINE, .29 + E)
    ends(m, -4, 4, 6.0, E)
    cap(m, [-4, 4], lambda x: 6.0, PIT + E)
    return m


def half_at(y):
    left = LEAF[:len(LEAF) // 2]
    return float(np.interp(y, left[:, 1], -left[:, 0])) if y < left[-1, 1] else float(-left[-1, 0] * max(0, (4.985 - y) / max(4.985 - left[-1, 1], 1e-6)))


def side_poly(poly, s):
    """輪郭を、合わせ目 (x = SEAM) で切って片側だけ残す。"""
    out, n = [], len(poly)
    d = lambda p: p[0] * s - SEAM
    for i in range(n):
        a, b = np.asarray(poly[i], float), np.asarray(poly[(i + 1) % n], float)
        if d(a) >= 0:
            out.append(tuple(a))
        if (d(a) < 0) != (d(b) < 0):
            out.append(tuple(a + (b - a) * d(a) / (d(a) - d(b))))
    return out


def side_line(line, s):
    """折れ線を、合わせ目で切って片側の線だけ返す。"""
    out, run = [], []
    for a, b in zip(line, line[1:]):
        a, b = np.asarray(a, float), np.asarray(b, float)
        da, db = a[0] * s - SEAM, b[0] * s - SEAM
        if da < 0 and db < 0:
            if len(run) > 1:
                out.append(run)
            run = []
            continue
        x = a + (b - a) * da / (da - db) if (da < 0) != (db < 0) else None
        if not run:
            run = [a if da >= 0 else x]
        run.append(b if db >= 0 else x)
        if db < 0:
            out.append(run)
            run = []
    return out + ([run] if len(run) > 1 else [])


# 浮き彫りの鐘 (半径, 高さ)。中心は紋の真ん中
RELIEF = [(.400, -.44, .9, 1), (.405, -.40, 1, 1), (.375, -.33, 1), (.335, -.25, .9, 1), (.350, -.235, 1, 1), (.335, -.21, .85, 1), (.300, -.02, 1), (.280, .16, 1), (.235, .30, 1), (.140, .385, 1), (0, .41, .9)]
RELIEF = [(p[0] * 1.17, p[1] * 1.17, *p[2:]) for p in RELIEF]
FLAT = .42                                                               # 奥行をつぶす割合


def relief(m, key, s):
    cx, cy = EMBLEM[key]
    n = 16

    def skip(i, k):
        t = (i + .5) * 2 * np.pi / n
        return np.cos(t) < 0 or (key == "c" and np.sin(t) * s < 0)
    lathe(m, RELIEF, n, "brass", skip=skip, turns=.8, bend=lambda t, r, y: np.array([cx + r * np.sin(t), cy + y, BOSS_Z - .01 + FLAT * r * np.cos(t)]))
    arc = (0, 360) if key != "c" else ((0, 180) if s > 0 else (180, 360))
    torus(m, (cx, cy + .635, BOSS_Z + .015), .085, .024, 10 if key != "c" else 5, 4, "brass", arc_=arc)
    q = [(cx + .07 * np.cos(a), cy - .585 + .07 * np.sin(a)) for a in np.arange(8) * np.pi / 4]        # 舌
    q = side_poly(q, s) if key == "c" else q
    m.stone(front(), q, BOSS_Z + .05, BOSS_Z - .005, .012, layer="brass", tilt=0, vary=.1, uv=lambda p: (p[0] / 4, p[1] / 4))


def great_gate_leaf(s):
    """片方の扉。s = -1 左、+1 右。原点 = 回る軸 (x = ±HINGE)。−Z の奥へ開く。"""
    m = Mesh(1310 + s, wall_shade)
    rows = [.015, 1.15, 2.25, 3.25, 4.20, 4.985]
    for pl in (front(), back()):
        f = pl.n[2] > 0
        for k, (ya, yb) in enumerate(zip(rows, rows[1:])):
            j = [1.55, 1.0, 1.75, .95, 0][k] if f else [1.2, 1.7, .9, 0, 0][k]
            cuts = [SEAM, j, None] if j else [SEAM, None]
            for a, b in zip(cuts, cuts[1:]):
                if b is None:
                    edge = [(half_at(y), y) for y in np.linspace(ya, yb, 4 if yb > 3.3 else 2)]
                    edge = [e for i, e in enumerate(edge) if e[0] > a + .02 or i == 0]
                    poly = [(a, ya), *edge] + ([(a, yb)] if edge[-1][0] > a + .05 else [])
                else:
                    poly = [(a, ya), (b, ya), (b, yb), (a, yb)]
                poly = [(x * s, y) for x, y in poly]
                m.stone(pl, poly, FACE_Z + m.rng.uniform(-.006, .008), PIT_Z, .030, tilt=.004, chip={2: .09} if (k, f) in ((1, True), (3, True)) else {}, dark=.4)
    m.quad(Plane((SEAM * s, 0, 0), (0, 0, 1), (0, 1, 0), (-s, 0, 0), 1), -PIT_Z, PIT_Z, .015, 4.97, 0, occ=.35)          # 合わせ目の面
    edge = [p for p in LEAF if p[0] * s > SEAM]
    for a, b in zip(edge, edge[1:]):
        t = unit(b - a)
        nn = np.array([t[1], -t[0]])
        nn = nn if nn[0] * s > 0 or nn[1] > .5 else -nn
        m.face([(*a, PIT_Z), (*b, PIT_Z), (*b, -PIT_Z), (*a, -PIT_Z)], (*nn, 0), "ashlar", 0, uv=[(a[1] / 4, 0), (b[1] / 4, 0), (b[1] / 4, .12), (a[1] / 4, .12)], occ=.5)
    # 紋の台と、浮き彫りの鐘
    for key in ("a" if s < 0 else "b", "c"):
        c = ngon(*EMBLEM[key], DISC, 16, np.pi / 16)
        m.stone(front(), side_poly(c, s) if key == "c" else c, BOSS_Z, FACE_Z - .03, .035, tilt=0, vary=.15, dark=.5, salt=.15)
        relief(m, key, s)
    m.stone(front(), side_poly(ngon(*LOCK, LOCK_R, 12, np.pi / 12), s), BOSS_Z + .03, FACE_Z - .03, .035, layer="brass", tilt=0, vary=.1, dark=.5, uv=lambda p: (p[0] / 4 + .09, p[1] / 4))
    # 軸の金具: 開く物だと分かる、大きな蝶番
    for y in (.62, 3.02):
        x1 = half_at(y) - .04
        strip(m, np.array([(x1 * s, y), ((x1 - .62) * s, y), ((x1 - .80) * s, y + .10)]), .20, FACE_Z, s if False else 1, .030, layer="brass")
        for d in (.14, .40):
            stud(m, (x1 - d) * s, y, FACE_Z + .028, 1, .045, .035, layer="iron")
        i0 = m.count
        lathe(m, [(0, -.24, .8), (.085, -.22, .9, 1), (.085, .22, 1, 1), (0, .24, 1)], 8, "brass", turns=.25)
        m.move((HINGE * s, y, FACE_Z - .02), (0, 0, 0), i0)
    m.P = [p - np.array([HINGE * s, 0, 0]) for p in m.P]
    return m


def surf(key, x, y):
    """浮き彫りの鐘の表面の点。"""
    cx, cy = EMBLEM[key]
    r = radius_at(RELIEF, y)
    return np.array([cx + x, cy + y, BOSS_Z - .01 + FLAT * np.sqrt(max(r * r - x * x, 0)) + .009])


def gate_mark(key, s):
    """印 1 つ: 鐘の紋の線・台の縁の輪・錠へ向かう溝。c は左右の扉に半分ずつ。"""
    m = Mesh(1320)
    cx, cy = EMBLEM[key]
    half = key == "c"
    for line in GLYPH[key]:
        L = np.asarray(line, float) * (.94, .94) + (0, .02)
        fine = [L[0]]
        for a, b in zip(L, L[1:]):                                          # 丸みに沿うように細かく割る
            n = max(1, int(np.linalg.norm(b - a) / .09))
            fine += [a + (b - a) * (i + 1) / n for i in range(n)]
        for part in (side_line(fine, s) if half else [fine]):
            i0 = m.count
            ribbon_flat(m, part, .036, 0)
            for i in range(i0, m.count):
                m.P[i] = surf(key, *m.P[i][:2])
    a = np.linspace(0, 2 * np.pi, 33) - np.pi / 2
    rim = [(cx + (DISC - .075) * np.cos(t), cy + (DISC - .075) * np.sin(t)) for t in a]
    for part in (side_line(rim, s) if half else [rim]):
        ribbon_flat(m, part, .042, BOSS_Z + .006)
    z = FACE_Z + .014
    if half:                                                               # 合わせ目の両側を下りる
        ribbon_flat(m, [(.075 * s, cy - DISC - .01), (.075 * s, LOCK[1] + LOCK_R + .02)], .060, z)
    else:                                                                  # 台の下から錠へ、水のように曲がる
        way = [(1.02, 1.32), (.98, 1.16), (.86, 1.03), (.70, .98), (LOCK_R + .02, .98)]
        ribbon_flat(m, [(x * s, y) for x, y in way], .070, z)
    m.P = [p - np.array([HINGE * s, 0, 0]) for p in m.P]
    return m


def gate_seam(s):
    """錠と合わせ目。三つそろったときに灯す。"""
    m = Mesh(1330)
    ring_ = [(LOCK[0] + (LOCK_R - .085) * np.cos(t), LOCK[1] + (LOCK_R - .085) * np.sin(t)) for t in np.linspace(0, 2 * np.pi, 25) - np.pi / 2]
    for part in side_line(ring_, s):
        ribbon_flat(m, part, .040, BOSS_Z + .036)
    ribbon_flat(m, [(.075 * s, LOCK[1] - LOCK_R - .02), (.075 * s, .03)], .060, FACE_Z + .014)
    ribbon_flat(m, [(.075 * s, 4.93), (.075 * s, EMBLEM["c"][1] + DISC + .01)], .060, FACE_Z + .014)
    m.P = [p - np.array([HINGE * s, 0, 0]) for p in m.P]
    return m
