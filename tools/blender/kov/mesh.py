"""メッシュの部品。どの部品も「格子状の点」から作り、UV・重み・汚れの値を一緒に持つ。

よく使う順:
  Loft          断面を軸に沿って補間した曲面。体・腕・脚・鎧の下地。at(theta, t, offset) で点を取る
  sheet / tube  面を 1 枚張る / 筒を張る
  thick         格子に厚み・丸めた縁・穴を付ける (鎧の板、布、鐘)
  dome, box     鋲、留め具
  assemble      部品の並びを 1 つの Blender メッシュにする
"""
import numpy as np
from .mathx import norm, ortho, pchip, UP, FRONT, LEFT


class Part:
    def __init__(self, V, F, UV, mat, edge=None, name=""):
        self.V = np.asarray(V, float)
        self.F = F                    # 頂点番号の列
        self.UV = UV                  # 面ごとの (角の数, 2)。単位は m
        self.mat = mat if isinstance(mat, list) else [mat] * len(F)
        n = len(self.V)
        self.edge = np.full(n, 1.0) if edge is None else np.asarray(edge, float)  # 縁からの距離 (m)
        self.wet = np.zeros(n)        # 0..1 濡れ・潮の汚れ
        self.wear = np.full(n, 0.5)   # 0..1 擦れ
        self.W = {}
        self.dens = [1.0] * len(F)    # 面ごとの、焼く画像の細かさの倍率
        self.name = name

    def density(self, k):
        self.dens = [k] * len(self.F)
        return self

    # ---- 値を付ける (つなげて書ける) ----
    def weight(self, spec):
        """spec: 骨名 / {骨: 値か配列} / 点の配列を受けて dict を返す関数。"""
        if callable(spec):
            spec = spec(self.V)
        if isinstance(spec, str):
            spec = {spec: 1.0}
        n = len(self.V)
        W = {k: np.broadcast_to(np.asarray(v, float), (n,)).copy() for k, v in spec.items()}
        tot = np.maximum(sum(W.values()), 1e-9)
        self.W = {k: v / tot for k, v in W.items()}
        return self

    def tint(self, wet=None, wear=None):
        for key, val in (("wet", wet), ("wear", wear)):
            if val is not None:
                setattr(self, key, np.broadcast_to(np.asarray(val(self.V) if callable(val) else val, float),
                                                   (len(self.V),)).copy())
        return self

    def tris(self):
        return sum(len(f) - 2 for f in self.F)


def join(parts, name=""):
    V, F, UV, mat, edge, wet, wear, dens = [], [], [], [], [], [], [], []
    W, o, total = {}, 0, sum(len(p.V) for p in parts)
    for p in parts:
        V.append(p.V)
        F += [tuple(i + o for i in f) for f in p.F]
        UV += list(p.UV)
        mat += p.mat
        dens += p.dens
        edge.append(p.edge), wet.append(p.wet), wear.append(p.wear)
        for k, w in p.W.items():
            W.setdefault(k, np.zeros(total))[o:o + len(p.V)] = w
        o += len(p.V)
    r = Part(np.concatenate(V), F, UV, mat, np.concatenate(edge), name)
    r.wet, r.wear, r.W, r.dens = np.concatenate(wet), np.concatenate(wear), W, dens
    return r


# ---------------------------------------------------------------- 曲面
class Loft:
    """keys: [(t, 中心の軸上の位置, 横半径, 前半径, 後半径, [前後のずれ], [角ばり 2=楕円]), ...]
    axis/front/origin で向きを決める。theta=0 が front、+90 度が side (既定は体の左)。"""

    def __init__(self, keys, origin=(0, 0, 0), axis=UP, front=FRONT, side=None):
        ks = [tuple(k) + (0.0, 2.0)[len(k) - 5:] if len(k) < 7 else tuple(k) for k in keys]
        k = np.array(ks, float)
        self.t, self.k = k[:, 0], k[:, 1:]
        self.o = np.asarray(origin, float)
        self.A = norm(axis)
        self.F = ortho(front, self.A)
        self.S = np.cross(self.A, self.F) if side is None else ortho(side, self.A)
        if side is None and np.dot(self.S, LEFT) < 0 and abs(self.A[2]) > 0.5:
            self.S = -self.S

    def at(self, theta, t, off=0.0):
        """theta は度。theta と t は同じ形へ広げる。off は半径方向の足し分 (m)。"""
        theta, t = np.broadcast_arrays(np.asarray(theta, float), np.asarray(t, float))
        q = pchip(self.t, self.k, t.ravel()).reshape(t.shape + (6,))
        th = np.radians(theta)
        s, c = np.sin(th), np.cos(th)
        e = 2.0 / q[..., 5]
        x = np.sign(s) * np.abs(s) ** e * (q[..., 1] + off)
        y = np.sign(c) * np.abs(c) ** e * (np.where(c >= 0, q[..., 2], q[..., 3]) + off) + q[..., 4]
        return self.o + self.A * q[..., 0:1] + self.S * x[..., None] + self.F * y[..., None]


def lin(a, b, n):
    return np.linspace(a, b, n)


def rimmed(a, b, n, *extra):
    """a..b の等分に、縁の近くの線 (extra は a, b からの距離) を足した並び。"""
    s = np.sign(b - a)
    xs = list(np.linspace(a, b, n))
    for e in extra:
        xs += [a + s * e, b - s * e]
    xs = sorted(set(np.round(xs, 6)), reverse=s < 0)
    return np.array(xs)


def grid_at(loft, thetas, ts, off=0.0):
    """行 = ts、列 = thetas の点の格子。ts と off は (行, 列) に広がる形でもよい。"""
    th = np.asarray(thetas, float)[None, :]
    t = np.asarray(ts, float)
    t = t[:, None] if t.ndim == 1 else t
    th, t, o = np.broadcast_arrays(th, t, np.asarray(off, float))
    return loft.at(th, t, o)


def lames(n, step, rows=3, lip=0.0):
    """重なった板 n 枚に見える段。返り値 (0..1 の位置, 外への足し分)。上の板が下の板にかぶさる。"""
    t, o = [], []
    for i in range(n):
        for j in range(rows):
            f = j / (rows - 1)
            t.append((i + f * 0.985) / n)
            o.append(step * f + (lip if j == rows - 1 else 0.0))
        if i < n - 1:
            t.append((i + 0.99) / n)
            o.append(0.0)
    return np.array(t), np.array(o)


def _arc(P, axis, closed):
    d = np.linalg.norm(np.diff(P, axis=axis), axis=-1)
    d = d.mean(axis=1 - axis)
    s = np.concatenate([[0], np.cumsum(d)])
    if closed:
        s = np.append(s, s[-1] + np.linalg.norm(np.take(P, 0, axis) - np.take(P, -1, axis), axis=-1).mean())
    return s


def grid_normals(P, closed_u=False):
    if closed_u:
        du = np.roll(P, -1, 1) - np.roll(P, 1, 1)
    else:
        du = np.gradient(P, axis=1)
    dv = np.gradient(P, axis=0)
    n = np.cross(du, dv)
    bad = np.linalg.norm(n, axis=-1) < 1e-12
    n = norm(n)
    if bad.any():
        n[bad] = norm(n[~bad].mean(axis=0)) if (~bad).any() else UP
        for r in range(P.shape[0]):     # 極に集まった行は、隣の行の平均を使う
            if bad[r].all():
                n[r] = norm(n[r + 1 if r == 0 else r - 1].mean(axis=0))
    return n


def _outward(P, n, ref):
    c = P.reshape(-1, 3).mean(axis=0) if ref is None else np.asarray(ref, float)
    return 1.0 if np.sum(n * (P - c)) >= 0 else -1.0


def sheet(P, mat, closed_u=False, ref=None, flip=None, edge=None, cells=None, name=""):
    """格子に面を 1 枚張る。外向きは ref (内側の点) から決める。flip で直接指定もできる。
    cells: (行-1, 列) の真偽。False の升は張らない。"""
    P = np.asarray(P, float)
    nv, nu = P.shape[:2]
    sgn = _outward(P, grid_normals(P, closed_u), ref) if flip is None else (-1.0 if flip else 1.0)
    us, vs = _arc(P, 1, closed_u), _arc(P, 0, False)
    F, UV = [], []
    nc = nu if closed_u else nu - 1
    for i in range(nv - 1):
        for j in range(nc):
            if cells is not None and not cells[i, j]:
                continue
            j2 = (j + 1) % nu
            f = [i * nu + j, i * nu + j2, (i + 1) * nu + j2, (i + 1) * nu + j]
            uv = [(us[j], vs[i]), (us[j + 1], vs[i]), (us[j + 1], vs[i + 1]), (us[j], vs[i + 1])]
            if sgn < 0:
                f, uv = f[::-1], uv[::-1]
            F.append(tuple(f)), UV.append(uv)
    p = Part(P.reshape(-1, 3), F, UV, mat, None if edge is None else np.asarray(edge).ravel(), name)
    return _drop_degenerate(p)


def _drop_degenerate(p, eps=1e-6):
    """極に集まった四角を三角にする。"""
    F, UV, M = [], [], []
    for f, uv, m in zip(p.F, p.UV, p.mat):
        keep = [k for k in range(len(f))
                if np.linalg.norm(p.V[f[k]] - p.V[f[k - 1]]) > eps]
        if len(keep) >= 3:
            F.append(tuple(f[k] for k in keep)), UV.append([uv[k] for k in keep]), M.append(m)
    p.F, p.UV, p.mat, p.dens = F, UV, M, [1.0] * len(F)
    return p


def border_distance(P, closed_u=False):
    dv = np.concatenate([np.zeros((1, P.shape[1])), np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=-1), axis=0)])
    d = np.minimum(dv, dv[-1:] - dv)
    if not closed_u:
        du = np.concatenate([np.zeros((P.shape[0], 1)), np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=-1), axis=1)], axis=1)
        d = np.minimum(d, np.minimum(du, du[:, -1:] - du))
    return d


def thick(P, th, mat, closed_u=False, inner="strip", rim=0.0, rim_w=0.012, ref=None, flip=None, holes=None,
          inner_mat=None, hole_mat=None, name="", strip=1.0):
    """格子に厚み th を付ける。P は外側の面。
    inner: "strip" 縁の裏だけ (見えない裏を省く) / "full" 裏を全部 / "none"
    rim:   縁を外へ盛り上げる高さ。rim_w はその幅
    holes: (行-1, 列) の真偽。True の升をくり抜き、壁を付ける
    strip: 縁の裏の帯の幅 (隣の升の何割か)。升の大きい布では小さくする (帯が表へ突き抜けて、四角い影に見える)"""
    P = np.asarray(P, float).copy()
    nv, nu = P.shape[:2]
    n = grid_normals(P, closed_u)
    n *= _outward(P, n, ref) if flip is None else (-1.0 if flip else 1.0)
    d = border_distance(P, closed_u)
    if rim:
        P += n * (rim * np.clip(1.6 - d / rim_w * 1.6, 0, 1) ** 0.6)[..., None]
    cells = None if holes is None else ~holes
    out = [sheet(P, mat, closed_u, flip=_flip_for(P, n, closed_u), edge=d, cells=cells)]
    # 縁: 外側の端 -> 丸み -> 裏の端 -> 裏の帯
    def ring(pts, nn, tan, inward, closed):
        r = th * 0.5
        rows = [pts, pts + tan * r * 0.6 - nn * r, pts - nn * th]
        if inner == "strip":
            rows.append(pts - nn * (th * 1.02) + inward * strip)
        R = np.stack(rows)
        e = np.zeros(R.shape[:2])
        q = sheet(R, inner_mat or mat, closed, flip=False, edge=e)
        fn = np.cross(R[1, 1] - R[0, 0], R[0, 1] - R[1, 0])
        if np.dot(fn, tan[0] + nn[0] * 0.8) < 0:
            q.F = [f[::-1] for f in q.F]
            q.UV = [u[::-1] for u in q.UV]
        return q

    def tangents(edge_pts, next_pts, nn):
        return norm(ortho(edge_pts - next_pts, nn))
    if closed_u:
        for a, b in ((0, 1), (-1, -2)):
            if np.linalg.norm(np.ptp(P[a], axis=0)) > 1e-4:
                t = tangents(P[a], P[b], n[a])
                out.append(ring(P[a], n[a], t, (P[b] - P[a]), True))
    else:
        idx = [(0, j) for j in range(nu)] + [(i, nu - 1) for i in range(1, nv)] + \
              [(nv - 1, j) for j in range(nu - 2, -1, -1)] + [(i, 0) for i in range(nv - 2, 0, -1)]
        I = np.array([a for a, _ in idx])
        J = np.array([b for _, b in idx])
        I2, J2 = np.clip(I, 1, nv - 2), np.clip(J, 1, nu - 2)
        pts, nn = P[I, J], n[I, J]
        t = tangents(pts, P[I2, J2], nn)
        out.append(ring(pts, nn, t, P[I2, J2] - pts, True))
    if inner == "full":
        Q = P - n * th
        out.append(sheet(Q, inner_mat or mat, closed_u, flip=not _flip_for(P, n, closed_u), edge=d, cells=cells))
    if holes is not None:
        out.append(_hole_walls(P, n, holes, th, hole_mat or inner_mat or mat, closed_u))
    r = join(out, name)
    return r


def _flip_for(P, n, closed_u):
    return bool(np.sum(grid_normals(P, closed_u) * n) < 0)


def _hole_walls(P, n, holes, depth, mat, closed_u):
    nv, nu = P.shape[:2]
    V, F, UV = [], [], []
    nc = holes.shape[1]
    for i in range(nv - 1):
        for j in range(nc):
            if not holes[i, j]:
                continue
            j2 = (j + 1) % nu
            c = (P[i, j] + P[i + 1, j2]) / 2
            for a, b, di, dj in (((i, j), (i, j2), -1, 0), ((i + 1, j), (i + 1, j2), 1, 0),
                                 ((i, j), (i + 1, j), 0, -1), ((i, j2), (i + 1, j2), 0, 1)):
                ii, jj = i + di, (j + dj) % nc if closed_u else j + dj
                if 0 <= ii < nv - 1 and 0 <= jj < nc and holes[ii, jj]:
                    continue
                q = [P[a], P[b], P[b] - n[b] * depth, P[a] - n[a] * depth]
                nf = np.cross(q[1] - q[0], q[2] - q[0])
                if np.dot(nf, c - q[0]) < 0:
                    q = q[::-1]
                o = len(V)
                V += q
                F.append((o, o + 1, o + 2, o + 3))
                w = np.linalg.norm(P[b] - P[a])
                UV.append([(0, 0), (w, 0), (w, depth), (0, depth)])
    return Part(V, F, UV, mat, np.zeros(len(V)))


def tube(path, r, mat, sides=8, aspect=1.0, up=None, caps=True, taper=None, name=""):
    """折れ線 path に沿う管。r は数か点ごとの配列。aspect は幅方向の倍率。up は断面の厚み方向。"""
    path = np.asarray(path, float)
    n = len(path)
    r = np.broadcast_to(np.asarray(r, float), (n,))
    tan = norm(np.gradient(path, axis=0))
    u = ortho(UP if up is None else up, tan[0]) if up is None or np.ndim(up) == 1 else None
    rings = []
    for i in range(n):
        u = ortho(u if u is not None and np.ndim(up) != 2 else np.asarray(up)[i], tan[i])
        w = np.cross(tan[i], u)
        a = np.linspace(0, 2 * np.pi, sides, endpoint=False) + np.pi / sides
        rings.append(path[i] + r[i] * (np.cos(a)[:, None] * u + aspect * np.sin(a)[:, None] * w))
    P = np.stack(rings)
    if caps:
        for end, e in ((0, -1), (-1, 1)):
            c = np.repeat((path[end] + tan[end] * e * r[end] * 0.45)[None, None], sides, 1)
            m = path[end] + (P[end] - path[end]) * 0.62 + tan[end] * e * r[end] * 0.38
            P = np.concatenate([c, m[None], P] if end == 0 else [P, m[None], c])
    return sheet(P, mat, True, flip=_tube_flip(P), name=name)


def _tube_flip(P):
    n = grid_normals(P, True)
    c = P.mean(axis=1, keepdims=True)
    return bool(np.sum(n * (P - c)) < 0)


def revolve(prof, origin, mat, axis=UP, front=FRONT, sides=16, sx=1.0, name=""):
    """輪郭 [(軸上の位置, 半径), ...] を回した立体。sx は横の倍率。"""
    prof = np.asarray(prof, float)
    L = Loft([(i, h, r * sx, r, r) for i, (h, r) in enumerate(prof)], origin, axis, front)
    P = grid_at(L, np.arange(sides) * 360 / sides, np.arange(len(prof)))
    return sheet(P, mat, True, flip=_tube_flip(P), name=name)


def dome(center, normal, r, h, mat, sides=8, rings=3, name=""):
    """鋲・いぼ。根元は開いたまま (面に埋める)。"""
    a = np.linspace(0, np.pi / 2, rings + 1)
    return revolve([(np.sin(x) * h, np.cos(x) * r) for x in a], center, mat, normal,
                   [0.3, -0.8, 0.5] if abs(norm(normal)[1]) < 0.9 else UP, sides, name=name)


def box(center, X, Y, Z, size, mat, bevel=0.15, name=""):
    """面取りした箱。X, Y, Z は軸、size は各軸の長さ。"""
    sx, sy, sz = np.asarray(size, float) / 2
    b = bevel * min(sx, sy, sz) * 2
    zs = [(-sz, b), (-sz + b, 0), (sz - b, 0), (sz, b)]
    rows = []
    for z, ins in zs:
        x, y = sx - ins, sy - ins
        c = b * 0.8
        rows.append([(x, y - c, z), (x - c, y, z), (-x + c, y, z), (-x, y - c, z),
                     (-x, -y + c, z), (-x + c, -y, z), (x - c, -y, z), (x, -y + c, z)])
    rows = [[(0, 0, -sz)] * 8] + rows + [[(0, 0, sz)] * 8]
    q = np.array(rows, float)
    P = np.asarray(center, float) + q[..., 0:1] * norm(X) + q[..., 1:2] * norm(Y) + q[..., 2:3] * norm(Z)
    return sheet(P, mat, True, flip=_tube_flip(P), name=name)


def mirror(part, swap=True):
    """x を反転した複製。骨の Left/Right も入れ替える。"""
    r = Part(part.V * [-1, 1, 1], [f[::-1] for f in part.F], [u[::-1] for u in part.UV], list(part.mat), part.edge.copy(), part.name)
    r.wet, r.wear, r.dens = part.wet.copy(), part.wear.copy(), list(part.dens)

    def nm(k):
        if not swap:
            return k
        if k.startswith("Left"):
            return "Right" + k[4:]
        if k.startswith("Right"):
            return "Left" + k[5:]
        return k
    r.W = {nm(k): v.copy() for k, v in part.W.items()}
    return r


# ---------------------------------------------------------------- 重み
def by_joints(chain, width):
    """骨の列に沿ってなめらかに切り替える重み。
    chain: [(骨名, 次の骨との境の点, 進む向き), ..., (最後の骨名, None, None)]。width は境のなじませ幅 (m)。"""
    def f(V):
        W = {}
        rest = np.ones(len(V))
        for name, joint, d in chain:
            if joint is None:
                W[name] = W.get(name, 0) + rest
                break
            s = (V - np.asarray(joint)) @ norm(d) / width
            k = np.clip(s * 0.5 + 0.5, 0, 1)
            k = k * k * (3 - 2 * k)
            W[name] = W.get(name, 0) + rest * (1 - k)
            rest = rest * k
        return W
    return f


# ---------------------------------------------------------------- Blender へ
def assemble(parts, name, materials, smooth_deg=48.0):
    """部品を 1 つのオブジェクトにする。materials: 名前 -> bpy の Material (並び順がスロット順)。"""
    import bpy
    m = join(parts, name)
    me = bpy.data.meshes.new(name)
    me.from_pydata(m.V.tolist(), [], [tuple(int(i) for i in f) for f in m.F])
    names = [k for k in materials if k in set(m.mat)]
    for k in names:
        me.materials.append(materials[k])
    me.polygons.foreach_set("material_index", np.array([names.index(k) for k in m.mat], dtype=np.int32))
    metric = me.uv_layers.new(name="metric")
    uv = np.concatenate([np.asarray(u, float) for u in m.UV]).astype(np.float32)
    metric.data.foreach_set("uv", uv.ravel())
    atlas = me.uv_layers.new(name="atlas")
    k = np.concatenate([np.full(len(f), d) for f, d in zip(m.F, m.dens)])
    atlas.data.foreach_set("uv", (uv * k[:, None]).astype(np.float32).ravel())
    for key, val in (("edge", m.edge), ("wet", m.wet), ("wear", m.wear)):
        at = me.attributes.new(key, "FLOAT", "POINT")
        at.data.foreach_set("value", val.astype(np.float32))
    me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), dtype=bool))
    me.set_sharp_from_angle(angle=np.radians(smooth_deg))
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    for bone, w in m.W.items():
        g = ob.vertex_groups.new(name=bone)
        for i in np.nonzero(w > 0.004)[0]:
            g.add([int(i)], float(w[i]), "REPLACE")
    missing = np.zeros(len(m.V)) if not m.W else sum(m.W.values())
    if m.W and (missing < 0.5).any():
        raise RuntimeError(f"{name}: 重みのない頂点が {int((missing < 0.5).sum())} 個ある")
    return ob


def split(ob, sizes, names, shifts):
    """assemble で 1 つにしたメッシュを、頂点の数 sizes の順に分ける。shifts はそれぞれを動かす量。UV・重み・素材は保つ。"""
    import bmesh
    import bpy
    out, start, whole = [], 0, ob.data
    for n, size, d in zip(names, sizes, shifts):
        o = ob if n == names[0] else ob.copy()
        o.data = whole.copy()
        o.name = n
        if o != ob:
            bpy.context.scene.collection.objects.link(o)
        out.append((o, start, start + size, d))
        start += size
    for o, a, b, d in out:
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bm.verts.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not a <= v.index < b], context="VERTS")
        bmesh.ops.translate(bm, vec=d, verts=bm.verts)
        bm.to_mesh(o.data)
        bm.free()
        o.data.update()
        used = {g.group for v in o.data.vertices for g in v.groups}
        for g in [g for g in o.vertex_groups if g.index not in used][::-1]:
            o.vertex_groups.remove(g)
    bpy.data.meshes.remove(whole)
    for o, *_ in out:
        o.data.name = o.name
    return [o for o, *_ in out]


def fuse(ob, others):
    """others を ob に混ぜて 1 つのメッシュにする。重みは骨の名前で合わさる。"""
    import bpy
    for o in bpy.context.view_layer.objects:
        o.select_set(o == ob or o in others)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.join()


def palette(name, materials, arm, at):
    """色違いの素材を glb に載せるための、素材 1 つにつき三角形 1 枚の小さなメッシュ。体の中に隠れ、ゲームは素材を受け取ったら消す。"""
    import bpy
    me = bpy.data.meshes.new(name)
    V = [np.asarray(at) + [i * .004 + x, 0, z] for i in range(len(materials)) for x, z in ((0, 0), (.003, 0), (0, .003))]
    me.from_pydata([tuple(map(float, v)) for v in V], [], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(materials))])
    me.uv_layers.new(name="atlas")
    for i, m in enumerate(materials):
        me.materials.append(m)
        me.polygons[i].material_index = i
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.parent = arm
    return ob


def pack_uv(ob, margin=0.004):
    """atlas (m 単位 x 細かさ) を 0..1 に詰める。部品どうしの大きさの比は保たれる。"""
    import bpy
    me = ob.data
    at = me.uv_layers["atlas"]
    me.uv_layers.active = at
    at.active_render = True
    bpy.context.view_layer.objects.active = ob
    for o in bpy.context.view_layer.objects:
        o.select_set(o == ob)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(rotate=True, rotate_method="CARDINAL", scale=True, margin_method="FRACTION", margin=margin, shape_method="AABB")
    bpy.ops.object.mode_set(mode="OBJECT")
