"""歯車 gear_6 (art.md 8 章 区域 D)。歯 24 枚・腕 6 本・直径 6 m・厚み 0.6 m。1〜2 倍に拡大して使う。

a = 横置き。腕の間を鉄の板で塞いであり、上を歩ける (上の面 y 0.6)。b = 立てた物。腕の間が抜けていて、向こうが見える。
模様はどの面もワールドの位置から貼るので、拡大しても粗くならない。角の明るい線は面取り。
"""
import numpy as np

from kit import Mesh, unit

TEETH, R_TIP, R_ROOT, R_IN, HUB = 24, 3.0, 2.60, 2.12, .66
THICK, EDGE, SINK = .60, .035, .030                       # 厚み・面取り・板の沈み
PITCH = 2 * np.pi / TEETH
pol = lambda r, a: np.array([r * np.cos(a), r * np.sin(a)])


class Gear:
    def __init__(self, v):
        self.v = v
        self.m = Mesh(5100 + v, lambda p: (1.0, .35, .30))

    def at(self, q, w):
        """歯車の面の座標 (a, b) と厚みの向き w (0〜0.6)。"""
        return np.array([q[0], w, q[1]]) if self.v == 0 else np.array([q[0], q[1] + 3.0, w - THICK / 2])

    def face(self, pts, n, layer="iron", seed=(0, 0), **k):
        n = unit(self.at((n[0], n[1]), n[2]) - self.at((0, 0), 0))
        self.m.face([self.at(p[:2], p[2]) for p in pts], n, layer, int(np.argmax(np.abs(n))) + 1, seed=self.at(seed, 0), **k)

    def ring(self, r0, w0, r1, w1, n, layer, n2, turn=0.0, **k):
        """(r0, w0) から (r1, w1) への帯。n2 = (外向き, 厚みの向き) の法線。"""
        for i in range(n):
            a, b = turn + i * 2 * np.pi / n, turn + (i + 1) * 2 * np.pi / n
            c = pol(1, (a + b) / 2) * n2[0]
            q = [(*pol(r0, a), w0), (*pol(r0, b), w0), (*pol(r1, b), w1), (*pol(r1, a), w1)]
            self.face(q if r1 > 1e-6 else q[:3], (*c, n2[1]), layer, **k)


def outline(shrink=0.0):
    """歯車の輪郭。歯 1 枚 = 4 点。shrink = 面取りの分だけ内へ。"""
    out = []
    for i in range(TEETH):
        c = (i + .5) * PITCH
        half_r, half_t = .29 * PITCH - shrink / R_ROOT * .8, .185 * PITCH - shrink / R_TIP
        out += [pol(R_ROOT - shrink, c - half_r), pol(R_TIP - shrink, c - half_t), pol(R_TIP - shrink, c + half_t), pol(R_ROOT - shrink, c + half_r)]
    return out


def gear_6(v):
    g = Gear(v)
    O, I = outline(), outline(EDGE)
    n = len(O)
    seg = lambda i: pol(2.4, (i // 4 // 4 + .5) * np.pi / 3)     # 縁は 6 つの鋳物。1 つずつ明るさが違う
    for side in (1, 0):                                        # 上 (手前) の面と、下 (裏) の面
        w, s = (THICK, 1) if side else (0, -1)
        soft = side or v == 1                                  # 横置きの下の面は、角を落とさない
        ring = I if soft else O
        for i in range(TEETH):
            a, b, c, d = ring[i * 4:i * 4 + 4]
            nxt = ring[(i * 4 + 4) % n]
            p, q = pol(R_IN, i * PITCH), pol(R_IN, (i + 1) * PITCH)
            k = dict(seed=seg(i * 4), occ=1.0 if side or v else .7)
            f = lambda *z: [(*x, w) for x in z]
            g.face(f(a, b, c, d), (0, 0, s), **k)
            g.face(f(p, a, d, q), (0, 0, s), **{**k, "occ": [.8, 1, 1, .8]})
            g.face(f(q, d, nxt), (0, 0, s), **{**k, "occ": [.8, .9, .9]})
        if soft:
            for i in range(n):
                j = (i + 1) % n
                e = O[j] - O[i]
                out = unit(np.array([e[1], -e[0]]))
                g.face([(*I[i], w), (*I[j], w), (*O[j], w - s * EDGE), (*O[i], w - s * EDGE)], (*(out * .7), s * .7), seed=seg(i), wear=1.0)
    lo = EDGE if v else 0
    for i in range(n):                                         # 歯の横
        j = (i + 1) % n
        e = O[j] - O[i]
        dark = .55 if i % 4 == 3 else 1.0
        oc = [1 if k % 4 in (1, 2) else .6 for k in (i, j, j, i)]
        g.face([(*O[i], lo), (*O[j], lo), (*O[j], THICK - EDGE), (*O[i], THICK - EDGE)], (e[1], -e[0], 0), seed=seg(i), occ=np.array(oc) * dark if dark < 1 else oc)
    for i in range(1, TEETH, 2):                                # 1 つおきに、歯の間に詰まった塩
        c = (i + 1) * PITCH
        u = g.m.rng.uniform                                     # 量は歯ごとに違う。上は歯より低く、外へ崩れる
        top, r = THICK - u(.05, .22), R_TIP - u(.16, .30)
        a, b, d, e = pol(R_ROOT - .01, c - .205 * PITCH), pol(R_ROOT - .01, c + .205 * PITCH), pol(r, c + .24 * PITCH), pol(r + u(-.05, .05), c - .24 * PITCH)
        hd, he = u(.10, .24), u(.10, .24)
        g.face([(*a, top), (*b, top), (*d, hd), (*e, he)], (*pol(1, c), .8), "salt", occ=[.55, .55, .85, .85])
        for p, q, h, s in ((a, e, he, -1), (b, d, hd, 1)):       # 脇の三角
            t = pol(1, c + np.pi / 2) * s
            g.face([(*p, top), (*q, h), (*q, .0 if v == 0 else .03)], (*t, .3), "salt", occ=.6)
        g.face([(*e, 0), (*d, 0), (*d, hd), (*e, he)], (*pol(1, c), 0), "salt", occ=[.6, .6, .85, .85])
        if v:
            g.face([(*a, 0.02), (*b, 0.02), (*d, 0.0), (*e, 0.0)], (0, 0, -1), "salt", occ=.7)
    arms(g, v)
    hub(g, v)
    return g.m


def arms(g, v):
    P = SINK if v == 0 else .10                                 # 腕の上の面から、板 (か裏) までの深さ
    for k in range(6):
        a = k * np.pi / 3
        u, t = pol(1, a), pol(1, a + np.pi / 2)
        q = lambda r, x, w: (*(u * r + t * x), w)
        r0, r1, h0, h1 = HUB - .04, R_IN * np.cos(PITCH / 2) + .03, .30, .20
        for s, w, on in ((1, THICK, True), (-1, 0, True)):
            top, low, b = w, w - s * (P + .02 if v == 0 else .07), .05 if v == 0 else .07
            occ = 1.0 if s > 0 or v else .7
            g.face([q(r0, -h0, top), q(r1, -h1, top), q(r1, h1, top), q(r0, h0, top)], (0, 0, s), seed=u, occ=occ)
            for x in (-1, 1):
                g.face([q(r0, x * h0, top), q(r1, x * h1, top), q(r1, x * (h1 + b), low), q(r0, x * (h0 + b), low)], (*(t * x * .7), s * .7), seed=u, wear=[1, 1, .3, .3], occ=occ)
        if v:
            for x in (-1, 1):
                g.face([q(r0, x * (h0 + .07), .07), q(r1, x * (h1 + .07), .07), q(r1, x * (h1 + .07), THICK - .07), q(r0, x * (h0 + .07), THICK - .07)], (*(t * x), 0), seed=u, occ=.75)
    if v == 0:                                                 # 縁の継ぎ目に当てた板 (上の面 +1.5 cm。つまずかない)
        for k in range(6):
            a = (k + .5) * np.pi / 3
            u, t = pol(1, a), pol(1, a + np.pi / 2)
            q = lambda r, x, w: (*(u * r + t * x), w)
            hi, lo = THICK + .015, THICK - .005
            top = [(R_IN + .10, -.20), (R_ROOT - .10, -.20), (R_ROOT - .10, .20), (R_IN + .10, .20)]
            low = [(R_IN + .07, -.23), (R_ROOT - .07, -.23), (R_ROOT - .07, .23), (R_IN + .07, .23)]
            g.face([q(*p, hi) for p in top], (0, 0, 1), seed=u * 1.7)
            for i, (n0, n1) in enumerate(((0, -1), (1, 0), (0, 1), (-1, 0))):
                j = (i + 1) % 4
                g.face([q(*top[i], hi), q(*top[j], hi), q(*low[j], lo), q(*low[i], lo)], (*(u * n0 + t * n1), 1), seed=u * 1.7, wear=[1, 1, .4, .4])
        # 腕の間の板 (上と下)
        for s, w in ((1, THICK - SINK), (-1, SINK)):
            occ = [.9, .9, .62, .62] if s > 0 else .5
            for i in range(TEETH):
                a, b = i * PITCH, (i + 1) * PITCH
                g.face([(*pol(HUB - .02, a), w), (*pol(HUB - .02, b), w), (*pol(R_IN, b), w), (*pol(R_IN, a), w)], (0, 0, s), seed=pol(1.4, (i // 4 + .5) * np.pi / 3), occ=occ)
            g.ring(R_IN, w, R_IN, w + s * SINK, TEETH, "iron", (-1, 0), occ=.8, wear=.6)
    else:
        g.ring(R_IN, 0, R_IN, THICK, TEETH, "iron", (-1, 0), occ=.62)


def hub(g, v):
    """軸のまわり。真鍮の輪が 1 本。横置きは、つまずかない高さ (上の面 +2 cm) まで。"""
    n = 20 if v == 0 else 15
    for s, w, rise in ((1, THICK, .012 if v == 0 else .10), (-1, 0, .0 if v == 0 else .10)):
        k = 1 if s > 0 or v else .7
        if s < 0 and v == 0:                                    # 下の面は簡単に
            g.ring(HUB, SINK, HUB, -.05, 12, "iron", (1, 0), occ=.6)
            g.ring(.28, -.05, HUB, -.05, 12, "iron", (0, -1), occ=.6)
            g.ring(.28, -.05, 0, -.05, 12, "brass", (0, -1), occ=.5)
            continue
        y = lambda d: w + s * d
        g.ring(HUB, y(-SINK if v == 0 else -.10), HUB, y(rise - .02), n, "iron", (1, 0), occ=.8 * k)
        g.ring(HUB, y(rise - .02), HUB - .03, y(rise), n, "iron", (.7, s * .7), wear=1, occ=k)
        g.ring(HUB - .03, y(rise), .52, y(rise), n, "iron", (0, s), occ=k)
        g.ring(.52, y(rise), .50, y(rise + .012), n, "brass", (.7, s * .7), wear=1, occ=k)
        g.ring(.50, y(rise + .012), .33, y(rise + .012), n, "brass", (0, s), wear=.4, occ=k)
        if v == 0:
            g.ring(.33, y(rise + .012), .31, y(rise - .025), n, "iron", (-.8, s * .5), occ=.35)
            g.ring(.31, y(rise - .025), 0, y(rise - .025), n, "iron", (0, s), seed=(.3, .3), occ=.8)
        else:                                                  # 軸の先が出る
            g.ring(.34, y(rise + .012), .31, y(rise + .15), 7, "iron", (1, 0), occ=.9)
            g.ring(.31, y(rise + .15), 0, y(rise + .15), 7, "iron", (0, s), seed=(.3, .3), wear=.5)
