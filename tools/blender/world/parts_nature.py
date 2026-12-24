"""瓦礫 rubble_2 と岩 rock_4。形違いは、輪郭そのものを変える (山・片寄り・散らばり / 台・立った板・低い 2 つ)。"""
import numpy as np

from kit import Mesh, rot, unit
from shapes import box_faces, clip, hull_box, lathe, put_faces


def ground_shade(p):
    y = max(0, p[1])
    return .62 + .38 * min(1, y / .30), max(.2, .95 - y * .9), .34 + .20 * min(1, y / .7)


def broken(m, size, bevel, cuts, jitter=.06):
    """切石のかけら。cuts = [(法線, 中心からの距離)] の所で割れ、割れ口は粗い岩肌になる。"""
    F = box_faces(size, bevel, m.rng, jitter)
    for n, d in cuts:
        F = clip(F, n, d)
    return F


def shard(m, r, n=4):
    """小さなかけら。12〜18 三角形。"""
    F = hull_box((r * 2, r * 1.3, r * 1.6))
    for _ in range(n):
        F = clip(F, unit(m.rng.normal(0, 1, 3)), r * m.rng.uniform(.55, .8), 0)
    return F


def heap(m, r, h, off=(0, 0), stretch=(1, 1), n=11):
    """石の下に溜まった細かい瓦礫。裾は地面へ消える。"""
    jag = {}

    def bend(t, rr, y):
        k = (round(t / (2 * np.pi) * n) % n, round(rr, 3))
        q = jag.setdefault(k, m.rng.uniform(-1, 1, 2)) if rr > .01 else (0, 0)
        f = rr * (1 + .20 * q[0])
        return np.array([off[0] + f * np.sin(t) * stretch[0], y + (.05 * h * 5 * q[1] if 0 < y < h * .98 else 0) * .5, off[1] + f * np.cos(t) * stretch[1]])
    lathe(m, [(r, -.05, .8), (r * .62, h * .55, .8), (0, h, .8)], n, "slab", bend=bend, turns=1.5, wet=.5, salt=.5)


def rubble_2(v):
    """切石のかけらの低い山。a = 真ん中が高い山、b = 片側から崩れた流れと柱の輪切り、c = 平たく散った石。"""
    m = Mesh(800 + v, ground_shade)
    r = m.rng
    # (大きさ, 位置, 向き, 割れ口 [(法線, 距離)])
    sets = [
        [((.92, .42, .50), (-.10, .24, .22), (6, 22, 9), [((1, .3, .2), .34)]),
         ((.70, .46, .46), (.42, .22, -.20), (-10, -38, 6), [((-1, .4, .1), .24)]),
         ((.62, .40, .52), (-.46, .19, -.34), (4, 74, -12), [((.4, .2, 1), .18)]),
         ((.78, .36, .44), (.06, .57, -.08), (12, -14, -24), [((1, -.2, .5), .26), ((-1, .8, 0), .34)]),
         ((.40, .30, .34), (.62, .13, .44), (0, 50, 14), [((.6, 1, 0), .13)])],
        [((1.05, .44, .50), (-.55, .30, -.10), (0, 12, 34), [((1, .5, 0), .42)]),
         ((.60, .42, .48), (-.62, .20, .52), (8, -32, -6), [((0, .6, 1), .20)]),
         ((.56, .36, .44), (.10, .17, .30), (-6, 64, 4), [((1, .2, -.4), .18)]),
         ((.46, .32, .40), (.40, .14, -.42), (4, 28, 18), [((-.5, 1, .2), .14)])],
        [((.80, .40, .50), (-.48, .12, .30), (3, 34, 4), [((1, .1, .4), .26)]),
         ((.64, .34, .46), (.44, .14, .38), (-14, -20, -3), [((.2, 1, .5), .15)]),
         ((.54, .42, .42), (.20, .15, -.50), (5, 80, 20), [((-1, .5, .3), .16)]),
         ((.42, .30, .36), (-.50, .11, -.48), (0, 10, -16), [((.3, 1, -1), .12)])],
    ][v]
    heap(m, [.98, 1.0, .92][v], [.20, .16, .09][v], [(0, 0), (-.18, 0), (0, 0)][v], [(1, .92), (.95, .95), (1, 1)][v])
    for i, (size, at, turn, cuts) in enumerate(sets):
        put_faces(m, broken(m, size, .045, cuts), at, turn, floor=0.0, tag=((i * 13 + v * 7) % 30 - 15) / 40, shift=(i * .27 % 1, i * .43 % 1))
    if v == 1:                                            # 柱の輪切り。割れて倒れている
        i0 = m.count
        lathe(m, [(.31, 0, .8, 1), (.335, .03, 1, 1), (.335, .40, 1, 1), (.30, .43, .9, 1)], 8, "ashlar", turns=.5, smooth=False, tag=.2)
        for y, s in ((0, -1), (.43, 1)):
            q = [(.31 * np.sin(t), y, .31 * np.cos(t)) for t in np.arange(8) * np.pi / 4]
            m.face(q, (0, s, 0), "rock" if s < 0 else "ashlar", 0, uv=[(a / 4, b / 4) for a, _, b in q], tag=.2)
        m.move((.62, .27, .02), (80, 30, 0), i0)
    pebbles = {0: 6, 1: 6, 2: 9}[v]
    for i in range(pebbles):
        a = i * 2 * np.pi / pebbles + r.uniform(-.3, .3)
        q = r.uniform(.09, .19)
        d = r.uniform(.62, .92)
        put_faces(m, shard(m, q, 2), (d * np.cos(a), q * .45, d * np.sin(a)), r.uniform(0, 360, 3), floor=-.01, tag=r.uniform(-.3, .3), shift=r.uniform(0, 1, 2), occs=(1, .9, .9))
    return m


def slab_rock(m, at, size, yaw, dip, sides=7, rim=.16, flat=None, cuts=()):
    """層になった岩の板 1 枚。dip = (傾く向き, 度)。まわりを sides 枚の面で割り、上の縁を欠く。cuts = 形を決める面 [(向き 度, 距離, 傾き)]。
    flat = この高さで水平に切る。"""
    h, r = np.asarray(size, float) / 2, m.rng
    F = hull_box(h * (2.4, 2, 2.4))
    ring = []
    for k in range(sides):
        a = 2 * np.pi * (k + r.uniform(-.28, .28)) / sides + .3
        n = np.array([np.cos(a), r.uniform(-.28 if size[0] > 1.6 else .05, .34), np.sin(a)])      # 小さい岩は下を細くしない (浮いて見える)
        ring.append((n, np.hypot(n[0] * h[0], n[2] * h[2]) * r.uniform(.80, 1.04)))
    ring += [(np.array([np.cos(np.radians(a)), lean, np.sin(np.radians(a))]), q) for a, q, lean in cuts]
    for n, q in ring:
        F = clip(F, n, q / np.linalg.norm(n), 0)
    for n, q in ring:                                     # 欠けた縁。幅を大きく変えて、同じ面取りに見せない
        e = unit((n[0], 0, n[2])) + np.array([0, r.uniform(.7, 1.5), 0])
        P = np.array([p for f, _ in F for p in f])
        F = clip(F, e, float((P @ unit(e)).max()) - rim * r.uniform(.35, 1.3), 1)
    R = rot(0, dip[0], 0) @ rot(dip[1], 0, 0) @ rot(0, yaw - dip[0], 0)
    c = np.asarray(at, float)
    F = [([c + R @ p for p in q], k) for q, k in F]
    if flat is not None:
        F = clip(F, (0, 1, 0), flat, 0)
    put_faces(m, F, (0, 0, 0), layers=("rock", "rock", "rock"), world=True, floor=-.28, wears=(0, .7, 0), occs=(1, 1, 1), low=.5)
    return [p for q, _ in F for p in q]


def rock_shade(p):
    y = max(0, p[1])
    return .70 + .30 * min(1, y / .8), max(.15, 1 - y / 2.2), .30 + .25 * min(1, y / 2.8)


ROCKS = [
    # a: 台の岩。20 度に傾いた板が重なり、上は平ら。手前 (+Z) の下がえぐれる
    dict(dip=(35, 20), flat=2.95, slabs=[
        ((.10, .05, -.35), (4.0, 1.10, 3.1), 10, 7), ((-.18, .74, -.20), (3.9, .85, 3.4), 28, 8), ((.22, 1.24, -.05), (3.6, .66, 3.4), 60, 7),
        ((-.05, 1.72, -.25), (3.8, .82, 3.2), 4, 8), ((.10, 2.22, -.15), (3.4, .74, 3.3), 75, 7), ((-.10, 2.62, -.15), (3.1, .74, 2.7), 40, 7),
        ((1.45, .15, 1.30), (1.3, .70, 1.1), 62, 5), ((-1.45, .12, 1.25), (1.1, .60, 1.0), 15, 5), ((1.60, .60, -1.10), (1.2, .7, 1.3), 30, 5)]),
    # b: 立った岩。急な層 (68 度) がひれのように並び、高さの違う先が尖る
    dict(dip=(-20, 68), flat=None, slabs=[
        ((-.05, 1.10, .10), (2.3, .62, 4.4), -20, 6, [(62, 1.55, 0), (128, 1.40, 0)]), ((.30, .75, .72), (2.2, .50, 3.6), -14, 6, [(70, 1.30, 0), (140, 1.0, 0)]),
        ((-.40, .85, -.50), (2.7, .60, 3.6), -28, 6, [(40, 1.30, 0), (110, 1.35, 0)]), ((-.85, .45, -1.05), (2.0, .55, 2.6), -24, 6, [(60, .95, 0)]),
        ((.65, .30, 1.35), (1.9, .50, 2.2), -10, 6, [(120, .80, 0)]), ((1.25, .15, -.45), (1.4, .80, 1.6), 25, 6), ((-1.45, .10, .55), (1.2, .70, 1.3), 70, 5)]),
    # c: 低い岩 2 つ。間に人の通れない割れ目
    dict(dip=(110, 13), flat=1.80, slabs=[
        ((-.95, .12, -.05), (2.2, .90, 3.4), 8, 8), ((-1.00, .72, -.15), (2.1, .55, 3.0), 30, 7), ((-.92, 1.18, -.30), (1.8, .55, 2.3), 12, 7),
        ((1.05, .10, .30), (1.9, .85, 2.8), -14, 7), ((1.08, .62, .40), (1.7, .50, 2.2), -34, 7), ((1.05, .98, .30), (1.2, .40, 1.5), 10, 6),
        ((.95, .06, -1.45), (1.4, .75, 1.1), 40, 6), ((-.05, .02, 1.60), (1.0, .55, .9), 70, 5), ((-.15, .0, -.75), (.9, .60, 1.1), 20, 5)]),
]


def rock_4(v, points=False):
    m = Mesh(820 + v, rock_shade)
    q = ROCKS[v]
    P = []
    for at, size, yaw, sides, *cuts in q["slabs"]:
        P += slab_rock(m, at, size, yaw, q["dip"], sides, flat=q["flat"], cuts=cuts[0] if cuts else ())
    return np.array(P) if points else m


def rock_hull(v):
    """岩を包む凸形。24 方向の、いちばん遠い点。"""
    P = rock_4(v, True)
    P = P[P[:, 1] > -.35]
    dirs = [(np.cos(a), y, np.sin(a)) for y, n in ((-.25, 8), (.35, 8), (1.3, 6)) for a in np.arange(n) * 2 * np.pi / n + (.2 if y > 0 else 0)] + [(0, 1, 0), (.1, -1, 0)]
    got = {tuple(np.round(P[int(np.argmax(P @ unit(d)))], 3)) for d in dirs}
    return [list(map(float, p)) for p in sorted(got)]
