"""背景部品の形を作る道具 (numpy だけ。Blender が無くても動くので、検査が数秒で済む)。

座標は Godot と同じ: X = 横、Y = 上、Z = 手前 (部品の表は +Z)。単位 m。
石 1 個 = stone()。面を 1 つ張り、まわりを面取りして目地の底へ落とす。平らな石で 10 三角形。

継ぎ目を消す決まり (全部の床と壁で同じ):
- 2 m の格子の線の上では、石が隣の部品へまたがる (open の辺)。またぐ辺の高さ・面取りは、どの部品も RIM の値に固定する。
- 床の目地は、格子の線を奇数の m で直角に横切る。だからどの向き・どの床とも合う。
- 石の「種」の位置 (seed) を UV に入れる。kit.gdshader が、種のワールドの位置から石ごとの明るさと模様を決める。
"""
import numpy as np

LAYER = {n: i for i, n in enumerate(["ashlar", "slab", "rock", "sand", "plaster", "roof_tile", "plank", "iron", "brass", "salt", "cloth", "rope"])}
LAYER.update(dye=LAYER["cloth"] + .25, ink=LAYER["roof_tile"] + .25)      # 藍に染めた布と、藍の液。画像は元の層のまま、kit.gdshader が色を掛ける
LAYER.update(crystal=LAYER["plaster"] + .5, salted=LAYER["cloth"] + .5)      # 塩そのもの (結晶) と、塩になった布。区域の塩の量に関わらず、いつも白い
RIM = .028               # 格子をまたぐ辺の端の面取り


def unit(v):
    v = np.asarray(v, float)
    return v / max(np.linalg.norm(v), 1e-12)


def cross2(a, b):
    return a[0] * b[1] - a[1] * b[0]


class Plane:
    """平らな作業面。p(a, b, d) = 原点 + u a + v b + n d。mode は kit.gdshader の貼り方。"""

    def __init__(self, o, u, v, n, mode):
        self.o, self.u, self.v, self.n, self.mode = (np.asarray(x, float) for x in (o, u, v, n, mode))
        self.mode = int(mode)

    def p(self, a, b, d=0.0):
        return self.o + self.u * a + self.v * b + self.n * d


def front(z=0.0):
    return Plane((0, 0, z), (1, 0, 0), (0, 1, 0), (0, 0, 1), 3)


def back(z=0.0):
    return Plane((0, 0, -z), (1, 0, 0), (0, 1, 0), (0, 0, -1), 3)


def top(y=0.0):
    return Plane((0, y, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0), 2)


def side(x, sign=1):
    return Plane((x, 0, 0), (0, 0, 1), (0, 1, 0), (sign, 0, 0), 1)


class Mesh:
    """1 つの面にまとめる三角形の集まり。shade(p) -> (遮蔽, 濡れ, 塩) を部品ごとに渡す。"""

    def __init__(self, seed=0, shade=None):
        self.rng = np.random.default_rng(seed)
        self.shade = shade or (lambda p: (1.0, .5, .5))
        self.P, self.N, self.UV, self.UV2, self.C, self.T = [], [], [], [], [], []
        self.count = 0
        self.moves = []

    def seed_uv(self, s, mode):
        s = np.round(np.asarray(s, float) * 4) / 4
        return {1: (s[2], s[1]), 2: (s[0], s[2]), 3: (s[0], s[1])}[mode]

    def face(self, pts, normals, layer, mode, seed=None, uv=None, occ=1.0, wear=0.0, salt=None, wet=None, tag=0):
        """凸の多角形 1 つ。表の向きは normals から決める。"""
        pts, n = np.asarray(pts, float), len(pts)
        normals = np.broadcast_to(np.asarray(normals, float), (n, 3)).copy()
        normals /= np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-9)
        c = pts.mean(0)
        area = sum((np.cross(pts[i] - c, pts[(i + 1) % n] - c) for i in range(n)), np.zeros(3))
        order = list(range(n)) if area @ normals.mean(0) >= 0 else list(range(n))[::-1]
        if n == 4:                                     # ねじれた四角は、裏返らないほうの対角線で割る
            def worst(o):
                return min(np.cross(pts[o[k]] - pts[o[0]], pts[o[k + 1]] - pts[o[0]]) @ (normals[o[0]] + normals[o[k]] + normals[o[k + 1]]) for k in (1, 2))
            turned = order[1:] + order[:1]
            order = turned if worst(turned) > worst(order) + 1e-9 else order
        uvs = np.asarray(uv, float) if uv is not None else np.tile(self.seed_uv(c if seed is None else seed, mode), (n, 1))
        occ, wear = np.broadcast_to(occ, n), np.broadcast_to(wear, n)
        base = np.array([self.shade(p) for p in pts], float)
        col = np.stack([base[:, 0] * occ, base[:, 1] if wet is None else np.broadcast_to(wet, n), base[:, 2] if salt is None else np.broadcast_to(salt, n), wear], 1)
        i0 = self.count
        self.P += list(pts)
        self.N += list(normals)
        self.UV += list(uvs)
        self.UV2 += [(LAYER[layer], mode + (tag if mode == 0 else 0))] * n
        self.C += list(np.clip(col, 0, 1))
        self.count += n
        self.T += [(i0 + order[0], i0 + order[k], i0 + order[k + 1]) for k in range(1, n - 1)]

    def stone(self, plane, poly, depth, groove, bevel=.03, layer="ashlar", open_=(), rim=None, seed=None, tilt=.006, vary=.5,
              chip=(), skip=(), occ=1.0, dark=.28, salt=None, wet=None, groove_salt=None, uv=None, tag=0, offsets=None):
        """面取りした石。poly = 目地の線の上の角 (a, b)。depth = 表の高さ、groove = 目地の底の高さ。
        open_: 隣の部品へ続く辺の番号 (辺 i = 角 i と i+1)。面取りをせず、端の値を固定する。
        skip:  見えないので作らない面取りの辺。chip: 大きく欠けた角 {角: 大きさ} か番号の並び。offsets: 角ごとの高さの差。
        """
        q, n = np.asarray(poly, float), len(poly)
        rim = depth if rim is None else rim
        chip = dict(chip) if isinstance(chip, dict) else {c: .10 for c in chip}
        c2 = q.mean(0)
        seed3 = plane.p(*c2) if seed is None else plane.p(*seed)
        fuv = (lambda pts: None) if uv is None else (lambda pts: [uv(p) for p in pts])
        ccw = sum(cross2(q[i] - c2, q[(i + 1) % n] - c2) for i in range(n)) > 0
        inward = []
        for i in range(n):
            e = q[(i + 1) % n] - q[i]
            m = np.array([-e[1], e[0]]) if ccw else np.array([e[1], -e[0]])
            inward.append(unit(m))
        inner, height, ends = [], [], []           # 角 i の内側の点 (欠けた角は 2 点)
        for i in range(n):
            prev, here = (i - 1) % n, i
            po, ho = prev in open_, here in open_
            jag = lambda: bevel * self.rng.uniform(1 - vary, 1 + vary * 1.6)
            h = depth + self.rng.uniform(-tilt, tilt) + (0 if offsets is None else offsets[i])
            if po and ho:
                pts, h = [q[i]], rim
            elif po or ho:
                along = unit(q[prev] - q[i]) if po else unit(q[(i + 1) % n] - q[i])
                pts, h = [q[i] + along * RIM], rim
            else:
                a, b = jag(), jag()
                A = np.stack([inward[prev], inward[here]])
                if abs(np.linalg.det(A)) < .15:
                    pts = [q[i] + (inward[prev] * a + inward[here] * b) / 2]
                else:
                    pts = [q[i] + np.linalg.solve(A, [a, b])]
                if i in chip:
                    k, base = chip[i], pts[0]
                    pts = [base + unit(q[prev] - q[i]) * k * self.rng.uniform(.8, 1.3), base + unit(q[(i + 1) % n] - q[i]) * k * self.rng.uniform(.7, 1.4)]
            ends.append((len(inner), len(inner) + len(pts) - 1))
            inner += pts
            height += [h] * len(pts)
        gr = np.broadcast_to(np.asarray(groove, float), n)
        I = [plane.p(*a, h) for a, h in zip(inner, height)]
        O = [plane.p(*a, g) for a, g in zip(q, gr)]
        fn = np.zeros(3)
        ci = np.mean(I, 0)
        for k in range(len(I)):
            fn += np.cross(I[k] - ci, I[(k + 1) % len(I)] - ci)
        fn = unit(fn if fn @ plane.n > 0 else -fn)
        kw = dict(layer=layer, mode=plane.mode, seed=seed3, salt=salt, wet=wet, tag=tag)
        self.face(I, fn, occ=occ, uv=fuv(I), **kw)
        for i in range(n):
            if i in open_ or i in skip:
                continue
            j = (i + 1) % n
            a, b = ends[i][1], ends[j][0]
            out = -(plane.u * inward[i][0] + plane.v * inward[i][1])
            en = unit(out * .85 + plane.n * .55)
            pts = [I[a], I[b], O[j], O[i]]
            k2 = dict(kw)
            if plane.mode:                               # 急な面取りは、その面の向きへ投影する (模様が引き伸ばされない)
                g = np.abs(np.cross(I[b] - I[a], O[i] - I[a]))
                k = int(np.argmax(g))
                if g[k] > 1.35 * g[plane.mode - 1]:
                    k2["mode"] = k + 1
            if groove_salt is not None:
                k2["salt"] = [groove_salt * .6, groove_salt * .6, groove_salt, groove_salt]
            self.face(pts, [fn, fn, en, en], occ=[occ, occ, occ * dark, occ * dark], wear=[1, 1, 0, 0], uv=fuv(pts), **k2)
        for i in range(n):
            if ends[i][0] != ends[i][1]:
                pts = [I[ends[i][0]], I[ends[i][1]], O[i]]
                out = unit(-(plane.u * (inward[i] + inward[i - 1])[0] + plane.v * (inward[i] + inward[i - 1])[1]) * .7 + plane.n * .7)
                self.face(pts, [out, out, out], occ=[occ, occ, occ * dark], wear=[.35, .35, 0], uv=fuv(pts), **kw)
        return I

    def quad(self, plane, a0, a1, b0, b1, d, layer="ashlar", occ=1.0, seed=None, **kw):
        """平らな四角。occ は 4 つの角 (a0b0, a1b0, a1b1, a0b1) の順でもよい。"""
        self.face([plane.p(a0, b0, d), plane.p(a1, b0, d), plane.p(a1, b1, d), plane.p(a0, b1, d)], plane.n, layer, plane.mode, occ=occ,
                  seed=None if seed is None else plane.p(*seed), **kw)

    def block(self, center, size, layer="ashlar", bevel=.05, turn=(0, 0, 0), jitter=.06, bottom=False, tag=None, uv_scale=.25, **kw):
        """落ちた石・木の梁など、向きの決まらない面取りした箱。底を省くと 30、全部で 44 三角形。模様は箱に固定する。"""
        r, half = rot(*turn), np.asarray(size, float) / 2
        tag = self.rng.integers(-25, 26) / 64 if tag is None else tag
        shift = self.rng.uniform(0, 1, 2)
        sg = [np.array(s) for s in np.ndindex(2, 2, 2)]
        corner = {tuple(s): (s * 2 - 1) * half * (1 + self.rng.uniform(-jitter, jitter, 3)) for s in sg}
        cut = {tuple(s): min(bevel * self.rng.uniform(.6, 1.7), .62 * half.min()) for s in sg}
        c = np.asarray(center, float)

        def pt(s, ax):                              # 角 s の、軸 ax の面の上の点
            v = corner[tuple(s)].copy()
            for k in range(3):
                if k != ax:
                    v[k] -= np.sign(v[k]) * cut[tuple(s)]
            return v

        def uv(p, ax):
            a, b = [k for k in range(3) if k != ax]
            return p[[a, b]] * uv_scale * np.array([1, -1]) + shift

        def put(pts, ax, ns, occ, wear):
            self.face([c + r @ p for p in pts], [r @ np.asarray(m, float) for m in ns], layer, 0, uv=[uv(p, ax) for p in pts], occ=occ, wear=wear, tag=tag, **kw)
        E = np.eye(3)
        for ax in range(3):
            for s in (0, 1):
                if ax == 1 and s == 0 and not bottom:
                    continue
                a, b = [k for k in range(3) if k != ax]
                pts = []
                for i, j in ((0, 0), (1, 0), (1, 1), (0, 1)):
                    q = np.zeros(3, int)
                    q[ax], q[a], q[b] = s, i, j
                    pts.append(pt(q, ax))
                put(pts, ax, [E[ax] * (2 * s - 1)] * 4, 1.0, 0.0)
        for ax in range(3):                         # 稜 (軸 ax に沿う)
            a, b = [k for k in range(3) if k != ax]
            for i, j in np.ndindex(2, 2):
                q0, q1 = np.zeros(3, int), np.zeros(3, int)
                q0[a] = q1[a] = i
                q0[b] = q1[b] = j
                q1[ax] = 1
                if not bottom and ((a == 1 and i == 0) or (b == 1 and j == 0)):
                    continue
                na, nb = E[a] * (2 * i - 1), E[b] * (2 * j - 1)
                put([pt(q0, a), pt(q1, a), pt(q1, b), pt(q0, b)], a, [na, na, nb, nb], .92, .8)
        for s in sg:
            if s[1] == 0 and not bottom:
                continue
            put([pt(s, 0), pt(s, 1), pt(s, 2)], 0, [E[k] * (2 * s[k] - 1) for k in range(3)], .92, .8)

    def rings(self, sides, profile, layer="ashlar", phase=None, uv_turns=None, center=(0, 0, 0), smooth=False, tags=None):
        """縦の軸のまわりに回した形。profile = [(半径, 高さ, 遮蔽), ...] を下から。面は角ばらせる (smooth=False)。"""
        phase = np.pi / sides if phase is None else phase
        a = phase + np.arange(sides + 1) * 2 * np.pi / sides
        girth = max(p[0] for p in profile) * 2 * np.pi
        turns = uv_turns or max(1, round(girth / 4 * 4)) / 4
        v = 0.0
        c = np.asarray(center, float)
        for k in range(len(profile) - 1):
            (r0, y0, o0), (r1, y1, o1) = profile[k][:3], profile[k + 1][:3]
            dv = np.hypot(r1 - r0, y1 - y0)
            tag = 0 if tags is None else tags[k]
            for i in range(sides):
                p = [c + (r0 * np.cos(a[i]), y0, r0 * np.sin(a[i])), c + (r0 * np.cos(a[i + 1]), y0, r0 * np.sin(a[i + 1])),
                     c + (r1 * np.cos(a[i + 1]), y1, r1 * np.sin(a[i + 1])), c + (r1 * np.cos(a[i]), y1, r1 * np.sin(a[i]))]
                am = (a[i] + a[i + 1]) / 2
                slope = np.array([y1 - y0, r0 - r1]) / max(dv, 1e-9)
                nf = lambda t: np.array([np.cos(t) * slope[0], slope[1], np.sin(t) * slope[0]])
                ns = [nf(a[i]), nf(a[i + 1]), nf(a[i + 1]), nf(a[i])] if smooth else [nf(am)] * 4
                u0, u1 = i / sides * turns, (i + 1) / sides * turns
                uv = [(u0, -(v + 0) / 4), (u1, -(v + 0) / 4), (u1, -(v + dv) / 4), (u0, -(v + dv) / 4)]
                self.face(p, ns, layer, 0, uv=uv, occ=[o0, o0, o1, o1], tag=tag, wear=[0, 0, 0, 0] if len(profile[k]) < 4 else profile[k][3])
            v += dv

    def move(self, offset=(0, 0, 0), turn=(0, 0, 0), since=0):
        """since 番目より後の点を動かす (投影の貼り方の面には使わない)。"""
        r = rot(*turn)
        for i in range(since, self.count):
            self.P[i] = r @ self.P[i] + np.asarray(offset, float)
            self.N[i] = r @ self.N[i]

    def arrays(self):
        """同じ点をまとめて返す: 位置, 法線, UV, UV2, 色, 三角形。"""
        A = np.hstack([np.array(x, float).reshape(self.count, -1) for x in (self.P, self.N, self.UV, self.UV2, self.C)])
        A[:, :3] = np.round(A[:, :3], 6)
        keys, inv = np.unique(np.round(A, 5), axis=0, return_inverse=True)
        first = np.full(len(keys), -1)
        for i, k in enumerate(inv.ravel()):
            if first[k] < 0:
                first[k] = i
        B, T = A[first], inv.ravel()[np.array(self.T)]
        keep = [len({tuple(B[i, :3]) for i in t}) == 3 for t in T]
        return B[:, :3], B[:, 3:6], B[:, 6:8], B[:, 8:10], B[:, 10:14], T[keep]


def rot(x=0, y=0, z=0):
    """度。Y → X → Z の順 (Godot の rotation_degrees と同じ)。"""
    x, y, z = np.radians([x, y, z])
    cx, sx, cy, sy, cz, sz = np.cos(x), np.sin(x), np.cos(y), np.sin(y), np.cos(z), np.sin(z)
    Rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    Rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return Ry @ Rx @ Rz


def bell(half, spring, height, legs=3, dome=7, flare=.10):
    """鐘の輪郭 (この国の口の形)。左下から右下までの点。half = 床の高さの半分の幅、spring = 肩が始まる高さ。
    裾が flare だけ開き、肩が丸い。石 1 個 = 1 区間。dome は奇数 (頂に要の石が 1 個来て、尖って見えない)。"""
    waist = half - flare
    left = []
    for k in range(legs):
        t = k / legs
        left.append((-(waist + flare * (1 - t) ** 2.2), spring * t))
    up = 1 / np.sin(np.pi / 2 * (dome // 2) / (dome / 2))        # 要の石の下の面が height に来る
    for k in range(dome // 2 + 1):
        a = np.pi / 2 * k / (dome / 2)
        left.append((-waist * np.cos(a), spring + (height - spring) * np.sin(a) * up))
    return np.array(left + [(-x, y) for x, y in left[::-1]])


def offset_line(line, d):
    """折れ線を外 (進む向きの左) へ d ずらす。d は点ごとでもよい。"""
    line = np.asarray(line, float)
    d = np.broadcast_to(d, len(line))
    out = []
    for i in range(len(line)):
        a = unit(line[i] - line[i - 1]) if i else unit(line[1] - line[0])
        b = unit(line[i + 1] - line[i]) if i < len(line) - 1 else a
        t = unit(a + b)
        m = np.array([-t[1], t[0]])
        out.append(line[i] + m * d[i] / max(np.sqrt((1 + a @ b) / 2), .5))
    return np.array(out)
