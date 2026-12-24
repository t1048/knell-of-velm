"""光と霧の部品: 霧の壁 fog_gate、響き溜まりと拾い物の光 echo_pool。材質は kit_fog と kit_echo。

kit_halo.gdshader の貼り方 (UV2.y): 0 = そのままの面 (頂点色 R = 強さ)、1 = カメラを向く円 (G = 半径 / 4)、
2 = 床の波紋 (UV = -1..1、R = 輪の数 / 8)、3 = 縦の光の筋 (G = 幅の半分、B = 高さ / 4、R = 位相)。
"""
import numpy as np

from kit import Mesh, offset_line
from parts_stone import MOUTH_4


def fog_gate(v):
    """薄い幕 2 枚 (前後 0.1 m)。a = arch_4 の口に合う鐘の輪郭、b = 4 x 4.5 m の四角 (広い口に並べる)。UV = m。頂点色 R = 幕の番号。"""
    m = Mesh(950 + v)
    if v == 0:
        line = offset_line(MOUTH_4, .03)
        line[0, 1] = line[-1, 1] = -.02
        n = len(line)
        rows = [(line[i], line[n - 1 - i]) for i in range(n // 2)]
        if n % 2:
            rows.append((line[n // 2], line[n // 2]))
    else:
        rows = [(np.array([-2, y]), np.array([2, y])) for y in (-.02, 4.5)]
    for k, z in enumerate((.05, -.05)):
        for (a, b), (c, d) in zip(rows, rows[1:]):
            q = [a, b, d, c] if np.linalg.norm(d - c) > 1e-6 else [a, b, c]
            m.face([(*p, z) for p in q], (0, 0, 1), "ashlar", 0, uv=[tuple(p) for p in q])
            for i in range(m.count - len(q), m.count):
                m.C[i] = np.array([k, 0, 0, 1.0])
    return m


def sheet(m, at, mode, half, high=None, strength=1.0):
    """カメラを向く面。形は本当の大きさで置き、中心はシェーダーが UV (-1..1) と頂点色から戻す (範囲の外と判定されて消えない)。
    mode 1 = 円 (half = 半径)、3 = 縦の筋 (half = 幅の半分、high = 高さ。at は下の端)。"""
    x, y, z = at
    lo, hi = (y - half, y + half) if mode == 1 else (y, y + high)
    m.face([(x - half, lo, z), (x + half, lo, z), (x + half, hi, z), (x - half, hi, z)], (0, 0, 1), "ashlar", 0, uv=[(-1, -1), (1, -1), (1, 1), (-1, 1)])
    for k in range(m.count - 4, m.count):
        m.C[k] = np.array([strength, half / 4, 0 if high is None else high / 4, 1.0])
        m.UV2[k] = (0, mode)


def _ripple(m, r, rings):
    n = 12
    i0 = m.count
    for i in range(n):
        a, b = i * 2 * np.pi / n, (i + 1) * 2 * np.pi / n
        f = 1 / np.cos(np.pi / n)
        q = [(0, .035, 0), (r * f * np.cos(a), .035, r * f * np.sin(a)), (r * f * np.cos(b), .035, r * f * np.sin(b))]
        m.face(q, (0, 1, 0), "ashlar", 0, uv=[(p[0] / r, p[2] / r) for p in q])
    for k in range(i0, m.count):
        m.C[k] = np.array([rings / 8, 0, 0, 1.0])
        m.UV2[k] = (0, 2)


def echo_pool(v):
    """a = 響き溜まり: 広い波紋 3 重と、立ちのぼる筋 4 本 (遠くから縦に長い)。b = 拾い物: 小さな輪 1 つの上に浮く、鐘の形の粒 (遠くから 1 つの点)。"""
    m = Mesh(960 + v)
    if v == 0:
        _ripple(m, .62, 3)
        for k, (x, z, w, h) in enumerate(((-.13, .06, .085, .95), (.12, .10, .070, .70), (.05, -.14, .095, 1.20), (-.04, .02, .060, .52))):
            sheet(m, (x, .02, z), 3, w, h, k / 4)
        sheet(m, (0, .30, 0), 1, .62, strength=.75)
        return m
    _ripple(m, .26, 1)
    sheet(m, (0, .34, 0), 1, .46, strength=.95)
    i0 = m.count
    prof = [(.0, -.085), (.070, -.070), (.050, .0), (.036, .050), (0, .085)]                # 浮く粒: 小さな鐘
    for k in range(4):
        for i in range(5):
            a, b = i * 2 * np.pi / 5, (i + 1) * 2 * np.pi / 5
            (r0, y0), (r1, y1) = prof[k], prof[k + 1]
            q = [(r0 * np.sin(a), y0, r0 * np.cos(a)), (r0 * np.sin(b), y0, r0 * np.cos(b)), (r1 * np.sin(b), y1, r1 * np.cos(b)), (r1 * np.sin(a), y1, r1 * np.cos(a))]
            q = [p for j, p in enumerate(q) if not (j in (1,) and r0 == 0) and not (j == 3 and r1 == 0)]
            n = np.array([np.sin((a + b) / 2), .3 if k > 1 else -.6, np.cos((a + b) / 2)])
            m.face([(p[0], p[1] + .34, p[2]) for p in q], n, "ashlar", 0, uv=[(0, 0)] * len(q))
            for j in range(m.count - len(q), m.count):
                m.C[j] = np.array([.62 + .38 * ((i * 2) % 5) / 4, 0, 0, 1.0])
    return m
