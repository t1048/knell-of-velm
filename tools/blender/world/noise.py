"""端がつながる模様の部品 (numpy だけ)。どれも N x N の格子で、上下左右が切れ目なくつながる。"""
import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates
from scipy.spatial import cKDTree

N = 1024                 # 1 層の画素。4 m = 1024 px
M = 4.0                  # 1 枚が受け持つ長さ m


def grid(n=N):
    """画素の中心の座標 (0..1)。"""
    a = (np.arange(n) + .5) / n
    return np.meshgrid(a, a)


def spectrum(seed, slope=1.8, low=1.0, high=1e9, stretch=(1.0, 1.0), n=N):
    """波の強さを周波数で決めた雑音。平均 0・標準偏差 1。low/high は 1 枚の中の波の数の範囲。stretch は (横, 縦)。1 より小さい向きへ長く伸びる。"""
    rng = np.random.default_rng(seed)
    f = np.fft.fft2(rng.standard_normal((n, n)))
    k = np.fft.fftfreq(n, 1 / n)
    kx, ky = np.meshgrid(k / stretch[0], k / stretch[1])
    r = np.hypot(kx, ky)
    r[0, 0] = 1
    gain = r ** -slope * (r >= low) * np.exp(-(r / high) ** 4)
    gain[0, 0] = 0
    out = np.fft.ifft2(f * gain).real
    return (out - out.mean()) / out.std()


def blur(a, px):
    return gaussian_filter(a, px, mode="wrap")


def warp(a, dx, dy):
    """画素の単位でずらして読む。"""
    n = a.shape[0]
    y, x = np.mgrid[0:n, 0:n]
    return map_coordinates(a, [y + dy, x + dx], order=1, mode="grid-wrap")


def step(a, lo, hi):
    t = np.clip((a - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def cells(seed, count, bend=0.0, n=N, stretch=(1.0, 1.0)):
    """点の集まりから、(いちばん近い点の番号, 近い点との境までの距離 (0..1 の単位), 点への差 x, y)。bend は境の曲がり。"""
    rng = np.random.default_rng(seed)
    p = rng.random((count, 2))
    box = np.array(stretch, float)
    x, y = grid(n)
    if bend:
        x = x + bend * spectrum(seed + 71, 2.3, 2, 40, n=n)
        y = y + bend * spectrum(seed + 72, 2.3, 2, 40, n=n)
    q = np.stack([x.ravel() % 1, y.ravel() % 1], 1) * box
    q = np.minimum(q, box * (1 - 1e-12))
    d, i = cKDTree(p * box, boxsize=box).query(q, k=2, workers=2)
    a, b = p[i[:, 0]] * box, p[i[:, 1]] * box
    wrap = lambda v: v - box * np.round(v / box)
    da, db = wrap(q - a), wrap(q - b)
    ab = db - da
    edge = np.abs(np.einsum("ij,ij->i", (da + db) / 2, ab)) / np.maximum(np.hypot(ab[:, 0], ab[:, 1]), 1e-9)
    s = (n, n)
    return i[:, 0].reshape(s), edge.reshape(s), da[:, 0].reshape(s), da[:, 1].reshape(s)


def pick(seed, ids, lo=0.0, hi=1.0):
    """番号ごとに決まった乱数。"""
    return np.random.default_rng(seed).uniform(lo, hi, int(ids.max()) + 1)[ids]


def normal(h, length=M):
    """高さ (m) から法線の画像 (0..1)。緑は画像の上が +。"""
    s = h.shape[0] / length / 2
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * s
    gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * s
    z = 1 / np.sqrt(1 + gx * gx + gy * gy)
    return np.stack([-gx * z * .5 + .5, gy * z * .5 + .5, z * .5 + .5], -1)


def cavity(h, px=6, gain=60.0):
    """まわりより低い所ほど暗い値 (0..1)。"""
    return np.clip(1 + (h - blur(h, px)) * gain, 0.25, 1.25)


def srgb(hex_or_lin):
    c = np.array([int(hex_or_lin[i:i + 2], 16) for i in (1, 3, 5)]) / 255
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def encode(lin):
    lin = np.clip(lin, 0, 1)
    return np.where(lin <= .0031308, lin * 12.92, 1.055 * lin ** (1 / 2.4) - .055)


def mix(a, b, t):
    return a + (b - a) * (t[..., None] if np.ndim(a) and np.ndim(t) == 2 else t)
