"""補間・回転・雑音などの小さな数学部品 (numpy だけに依存)。

座標は Blender (Z が上、キャラクターの前は -Y、キャラクターの左は +X)。
"""
import numpy as np

UP = np.array([0.0, 0.0, 1.0])
FRONT = np.array([0.0, -1.0, 0.0])
LEFT = np.array([1.0, 0.0, 0.0])


def norm(v):
    v = np.asarray(v, float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def ortho(v, axis):
    """axis に直交する成分を正規化して返す。"""
    axis = norm(axis)
    v = np.asarray(v, float)
    return norm(v - axis * np.sum(v * axis, axis=-1, keepdims=True))


def smoothstep(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def bump(x, center, width):
    return np.exp(-((np.asarray(x, float) - center) / width) ** 2)


def pchip(ts, vs, x):
    """行き過ぎの出ない 3 次補間。vs は (n,) か (n, k)。範囲外は端の値。"""
    ts = np.asarray(ts, float)
    vs = np.asarray(vs, float)
    flat = vs.ndim == 1
    if flat:
        vs = vs[:, None]
    xq = np.atleast_1d(np.asarray(x, float))
    shape = xq.shape
    xq = np.clip(xq.ravel(), ts[0], ts[-1])
    if len(ts) == 1:
        out = np.repeat(vs, len(xq), axis=0)
    else:
        h = np.diff(ts)[:, None]
        d = np.diff(vs, axis=0) / h
        m = np.zeros_like(vs)
        if len(ts) > 2:
            same = d[:-1] * d[1:] > 0
            w1, w2 = 2 * h[1:] + h[:-1], h[1:] + 2 * h[:-1]
            with np.errstate(divide="ignore", invalid="ignore"):
                hm = (w1 + w2) / (w1 / d[:-1] + w2 / d[1:])
            m[1:-1] = np.where(same, hm, 0.0)
        m[0], m[-1] = d[0], d[-1]
        i = np.clip(np.searchsorted(ts, xq, side="right") - 1, 0, len(ts) - 2)
        hh = h[i]
        t = ((xq - ts[i]) / hh[:, 0])[:, None]
        out = ((2 * t**3 - 3 * t**2 + 1) * vs[i] + (t**3 - 2 * t**2 + t) * hh * m[i]
               + (-2 * t**3 + 3 * t**2) * vs[i + 1] + (t**3 - t**2) * hh * m[i + 1])
    out = out.reshape(shape + (vs.shape[1],))
    if flat:
        out = out[..., 0]
    return out[0] if np.ndim(x) == 0 else out


# ---- 回転 (3x3 行列) ----
def rot(axis, ang):
    a = norm(axis)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + np.sin(ang) * K + (1 - np.cos(ang)) * (K @ K)


def body_rot(pitch=0.0, yaw=0.0, lean=0.0):
    """体の軸での回転 (度)。pitch + = 前へ倒す、yaw + = 左を向く、lean + = 左へ傾く。"""
    p, y, l = np.radians([pitch, yaw, lean])
    return rot(UP, y) @ rot(LEFT, p) @ rot([0, 1, 0], l)


def rot_between(a, b):
    """a を b へ最短で回す行列。"""
    a, b = norm(a), norm(b)
    c = float(np.dot(a, b))
    if c > 1 - 1e-10:
        return np.eye(3)
    if c < -1 + 1e-8:
        return rot(ortho([1, 0, 0] if abs(a[0]) < 0.9 else [0, 1, 0], a), np.pi)
    return rot(np.cross(a, b), np.arccos(np.clip(c, -1, 1)))


def frame(y, z):
    """Y 軸を y、Z 軸を z 寄りにした直交行列 (列が X, Y, Z)。骨の軸と同じ並び。"""
    y = norm(y)
    z = ortho(z, y)
    return np.stack([np.cross(y, z), y, z], axis=1)


def mat_to_quat(m):
    """3x3 -> (w, x, y, z)。"""
    w2 = [1 + m[0, 0] + m[1, 1] + m[2, 2], 1 + m[0, 0] - m[1, 1] - m[2, 2],
          1 - m[0, 0] + m[1, 1] - m[2, 2], 1 - m[0, 0] - m[1, 1] + m[2, 2]]
    i = int(np.argmax(w2))
    s = 2 * np.sqrt(max(w2[i], 1e-12))
    if i == 0:
        q = [s / 4, (m[2, 1] - m[1, 2]) / s, (m[0, 2] - m[2, 0]) / s, (m[1, 0] - m[0, 1]) / s]
    elif i == 1:
        q = [(m[2, 1] - m[1, 2]) / s, s / 4, (m[0, 1] + m[1, 0]) / s, (m[0, 2] + m[2, 0]) / s]
    elif i == 2:
        q = [(m[0, 2] - m[2, 0]) / s, (m[0, 1] + m[1, 0]) / s, s / 4, (m[1, 2] + m[2, 1]) / s]
    else:
        q = [(m[1, 0] - m[0, 1]) / s, (m[0, 2] + m[2, 0]) / s, (m[1, 2] + m[2, 1]) / s, s / 4]
    return np.array(q)


# ---- 雑音 ----
_P = np.random.RandomState(7).rand(4096)


def _hash(ix, iy, seed):
    return _P[(ix * 73 + iy * 1931 + seed * 389) & 4095]


def noise2(x, y, seed=0):
    """なめらかな値雑音 (-1..1)。"""
    x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float))
    ix, iy = np.floor(x).astype(int), np.floor(y).astype(int)
    fx, fy = x - ix, y - iy
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a = _hash(ix, iy, seed) * (1 - fx) + _hash(ix + 1, iy, seed) * fx
    b = _hash(ix, iy + 1, seed) * (1 - fx) + _hash(ix + 1, iy + 1, seed) * fx
    return (a * (1 - fy) + b * fy) * 2 - 1


def fbm(x, y, seed=0, octaves=3):
    return sum(noise2(np.asarray(x) * 2**o, np.asarray(y) * 2**o, seed + o) / 2**o for o in range(octaves))
