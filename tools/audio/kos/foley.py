"""物の音: 風切り・打・金属・水・布と革・塩と石・火。効果音の材料（audio.md 9.3）。

どれもモノラルで、いちばん大きい所を 1 にそろえて返す。重ねる大きさは Stack の db だけで決める。
正弦波をむき出しで鳴らさない。雑音か短い打撃で「鳴る物」を揺らし、当たり方のばらつきを必ず入れる。
同じ引数なら毎回同じ波形になる。違う音がほしければ name を変える。
"""

from __future__ import annotations

import numpy as np
from scipy import ndimage, signal

from . import core

Points = list[tuple[float, float]]

# 板の鳴り方（基音との比）。自由な縁の丸い板に近く、整数倍にならない
PLATE = (1.0, 1.73, 2.33, 2.91, 3.89, 4.11, 5.27, 6.30, 7.18, 8.61)


def unit(x: np.ndarray) -> np.ndarray:
    return x / (np.abs(x).max() + 1e-12)


def drive(x: np.ndarray, amount: float) -> np.ndarray:
    """やわらかい頭打ち。低い打に倍音を足し、小さなスピーカーでも重さを残す。"""
    return np.tanh(unit(x) * amount) / np.tanh(amount)


def press(x: np.ndarray, db: float) -> np.ndarray:
    """山だけを db 下げ、本体と余韻を相対的に持ち上げる（音は歪ませない）。"""
    top = np.abs(x).max() * core.gain(-db)
    force = np.abs(x) if x.ndim == 1 else np.abs(x).max(axis=1)
    size = core.samples(0.012)
    env = ndimage.maximum_filter1d(force, size * 2 + 1)  # 先読みするので、立ち上がりがつぶれない
    need = ndimage.uniform_filter1d(np.minimum(1.0, top / np.maximum(env, 1e-9)), size, mode="nearest")
    return x * (need if x.ndim == 1 else need[:, None])


class Stack:
    """効果音 1 本の置き場。層に役割（当たり・本体・余韻）を付けて重ねる。"""

    def __init__(self, seconds: float, stereo: bool = False):
        self.n = core.samples(seconds)
        self.data = np.zeros((self.n, 2) if stereo else self.n)
        self.layers: list[tuple[str, np.ndarray]] = []

    def add(self, part: str, x: np.ndarray, at: float = 0.0, db: float = 0.0) -> "Stack":
        if x.ndim == 2 and self.data.ndim == 1:
            x = x.mean(axis=1)
        elif x.ndim == 1 and self.data.ndim == 2:
            x = core.stereo(x)
        start = core.samples(at)
        x = unit(x) * core.gain(db)
        x = core.fade_edges(x, 0.0, min(0.05, len(x) / core.SR * 0.35))  # 層の終わりを壁のように切らない
        piece = x[:max(self.n - start, 0)]
        layer = np.zeros_like(self.data)
        layer[start:start + len(piece)] = piece
        self.data += layer
        self.layers.append((part, layer))
        return self

    def lay(self, part: str, x: np.ndarray, db: float = 0.0) -> "Stack":
        """輪の音の層。長さが同じで継ぎ目のつながった波形を、端を消さずに重ねる。"""
        layer = unit(x) * core.gain(db)
        self.data += layer
        self.layers.append((part, layer))
        return self


# ── 空気 ────────────────────────────────────────────
def whoosh(name: str, pitch: Points, force: Points, width: float = 0.45, rough: float = 0.5, edge: float = 0.0) -> np.ndarray:
    """風切り。pitch は中心の高さ（秒, Hz）、force は強さ（秒, 0〜1）の動き。

    width は帯の広さ（オクターブ）で、広いほど太く重い。rough は風のむら。
    edge は刃が空気を裂く細い鳴り（中心の 2.2 倍）の割合。
    """
    gen = core.rng("whoosh:" + name)
    seconds = max(pitch[-1][0], force[-1][0])
    n = core.samples(seconds)
    xs, ys = zip(*pitch)
    center = np.interp(core.time(seconds), xs, np.log2(ys))
    # 動く帯域: 細かく分けた帯を、中心からの遠さで重み付けして足す
    banks = np.arange(np.log2(90.0), np.log2(12000.0), 0.22)
    raw = gen.standard_normal(n + 2048)
    out = np.zeros(n)
    for b in banks:
        far = (b - center) / width
        weight = np.exp(-0.5 * np.where(far > 0, far * 0.8, far) ** 2)
        if edge:
            weight = weight + edge * np.exp(-0.5 * ((b - center - 1.14) / 0.10) ** 2)
        if weight.max() < 0.003:
            continue
        lane = core.band(raw, 2 ** (b - 0.14), 2 ** (b + 0.14), 1)[2048:]
        out += lane / (lane.std() + 1e-9) * weight * (1.0 + rough * core.drift(gen, n, 38.0))
    xs, ys = zip(*force)
    env = np.interp(core.time(seconds), xs, ys)
    env = signal.sosfiltfilt(signal.butter(1, 45.0, fs=core.SR, output="sos"), env)
    return unit(out * np.maximum(env, 0.0) ** 1.5)


# ── 当たり ──────────────────────────────────────────
def knock(name: str, low: float, high: float, life: float = 0.006) -> np.ndarray:
    """当たった瞬間の「カッ」。帯域を絞った短い雑音が 1〜3 回、数ミリ秒の間に触れる。"""
    gen = core.rng("knock:" + name)
    seconds = life * 9 + 0.02
    out = np.zeros(core.samples(seconds))
    at, size = 0.0, 1.0
    for _ in range(int(gen.integers(1, 4))):
        start = core.samples(at)
        t = np.arange(len(out) - start) / core.SR
        out[start:] += gen.standard_normal(len(t)) * np.exp(-t / life) * size
        at += gen.uniform(0.0015, 0.006)
        size *= gen.uniform(0.3, 0.7)
    return unit(core.band(out, low, high))


def thump(name: str, freq: float, life: float = 0.12, drop: float = 1.7, body: float = 0.5, punch: float = 1.6) -> np.ndarray:
    """低い打。張った物が沈み、高さが freq × drop から freq へすぐ落ちる。body は中身の詰まった雑音の割合。"""
    gen = core.rng("thump:" + name)
    seconds = life * 5
    t = core.time(seconds)
    out = np.zeros(len(t))
    for ratio, level, last in ((1.0, 1.0, 1.0), (1.58, 0.45, 0.6), (2.24, 0.25, 0.4)):
        f = freq * ratio * gen.uniform(0.97, 1.03) * (1.0 + (drop - 1.0) * np.exp(-t / (0.022 + life * 0.10)))
        wave = np.sin(2 * np.pi * np.cumsum(f) / core.SR + gen.uniform(0, 0.8))
        # 尾を裸の正弦波で残さない: 早めに落とし、張りのむらで揺らす
        out += wave * level * np.exp(-(t / (life * last)) ** 1.45) * (1.0 + 0.45 * core.drift(gen, len(t), 55.0))
    mass = core.band(gen.standard_normal(len(t)), freq * 0.8, freq * 5.0, 1)
    out += unit(mass * np.exp(-t / (life * 0.6))) * body * 1.6
    return drive(out * (1.0 - np.exp(-t / 0.0012)), punch)


# ── 金属 ────────────────────────────────────────────
def clank(name: str, freq: float, life: float = 0.15, count: int = 6, hard: float = 0.6, seconds: float | None = None,
          ratios: tuple[float, ...] = PLATE) -> np.ndarray:
    """金属の板や棒の短い鳴り。count 本の響きを、短い打撃で揺らす。hard が大きいほど高い響きが強い。"""
    gen = core.rng("clank:" + name)
    n = core.samples(seconds or life * 1.3 + 0.03)
    hit = np.zeros(n)
    at, size = 0.0, 1.0
    for _ in range(int(gen.integers(2, 5))):  # 板どうしは 1 回で離れず、細かくはね返る
        m = core.samples(0.0022)
        start = core.samples(at)
        end = min(start + m, n)
        hit[start:end] += (gen.standard_normal(m) * np.hanning(m))[:end - start] * size
        at += gen.uniform(0.003, 0.011)
        size *= gen.uniform(0.25, 0.6)
    t = np.arange(n) / core.SR
    out = np.zeros(n)
    for i, ratio in enumerate(ratios[:count]):
        f = freq * ratio * gen.uniform(0.985, 1.015)
        if f > 15000:
            break
        last = life * (freq / f) ** 0.45 * gen.uniform(0.75, 1.2)
        # 近い高さの 2 本でざらついた鳴りにする（1 本だと電子音に聞こえる）
        ring = sum(np.sin(2 * np.pi * f * (1 + d) * t + gen.uniform(0, 6.28)) * a for d, a in ((0.0, 1.0), (gen.uniform(0.003, 0.011), 0.6)))
        mode = signal.fftconvolve(hit, ring * np.exp(-6.908 * t / last))[:n]
        out += unit(mode) * hard ** (i * 0.35) * gen.uniform(0.6, 1.0)
    return unit(out)


def scrape(name: str, seconds: float, low: float = 2200.0, high: float = 5200.0, rise: float = 1.25, grip: float = 0.6) -> np.ndarray:
    """刃が擦れる音。押しつける力が不規則に変わり、鳴りの高さが rise 倍へ動く。"""
    gen = core.rng("scrape:" + name)
    n = core.samples(seconds)
    push = np.clip(0.6 + grip * core.drift(gen, n, 70.0), 0.0, None) * np.clip(0.8 + grip * core.drift(gen, n, 420.0), 0.0, None)
    raw = gen.standard_normal(n) * push
    blend = np.linspace(0, 1, n)
    out = core.band(raw, low * 0.6, high * 1.4, 1) * 0.35
    for f in np.exp(gen.uniform(np.log(low), np.log(high), 7)):
        out += core.resonate(raw, f, f * 0.035) * (1 - blend) * 2.2 + core.resonate(raw, min(f * rise, 14000), f * 0.035) * blend * 2.2
    return unit(out * core.swell(seconds, seconds * 0.12, seconds * 0.6) * np.exp(-3.5 * blend))


# ── 水 ─────────────────────────────────────────────
def drops(name: str, seconds: float, count: int = 12, low: float = 500.0, high: float = 2400.0, early: float = 0.35) -> np.ndarray:
    """水滴と泡。水に閉じこめられた空気が、縮みながら高く鳴って消える。early が小さいほど始めに集まる。"""
    gen = core.rng("drops:" + name)
    n = core.samples(seconds)
    out = np.zeros(n)
    for _ in range(count):
        start = core.samples(min(gen.exponential(seconds * early), seconds * 0.92))
        f = np.exp(gen.uniform(np.log(low), np.log(high)))
        life = gen.uniform(0.006, 0.020) * (900.0 / f) ** 0.4
        t = np.arange(min(core.samples(life * 7), n - start)) / core.SR
        if len(t) < 8:
            continue
        climb = f * (1.0 + gen.uniform(3.0, 14.0) * t)
        # 後から落ちる滴ほど小さい（1 粒だけ飛び出させない）
        size = min(gen.pareto(2.2) * 0.35 + 0.2, 1.0) * np.exp(-(start / core.SR) / (seconds * 0.5))
        out[start:start + len(t)] += np.sin(2 * np.pi * np.cumsum(climb) / core.SR) * np.exp(-t / life) * (1 - np.exp(-t / 0.0008)) * size
        tick = min(len(t), core.samples(0.004))  # 水面に触れた瞬間の、ごく短いはぜ
        out[start:start + tick] += gen.standard_normal(tick) * np.hanning(tick) * 0.12 * size
    return unit(core.band(out, low * 0.5, None, 1))


def splash(name: str, seconds: float, low: float = 900.0, high: float = 3200.0, life: float = 0.05, wet: float = 0.5) -> np.ndarray:
    """水の破裂。細かい粒に割れた飛沫と、少し遅れる泡。"""
    gen = core.rng("splash:" + name)
    n = core.samples(seconds)
    t = np.arange(n) / core.SR
    grains = np.clip(core.drift(gen, n, 260.0) * 1.5 + 0.35, 0.0, None)
    env = (1.0 - np.exp(-t / 0.003)) * (np.exp(-t / life) + 0.12 * np.exp(-t / (life * 3.5)))
    spray = unit(core.band(gen.standard_normal(n), low, high, 1) * grains * env)
    bubbles = drops(name + ":泡", seconds, int(10 + 60 * seconds), low * 0.45, high * 0.7, 0.16)
    return unit(spray + bubbles * wet)


# ── 布と革 ───────────────────────────────────────────
def cloth(name: str, seconds: float, wet: float = 0.0, flaps: int = 2, low: float = 250.0, high: float = 3800.0) -> np.ndarray:
    """布のはためきと擦れ。wet 0〜1 で水を吸い、重く低くなって張りつく。"""
    gen = core.rng("cloth:" + name)
    n = core.samples(seconds)
    t = np.arange(n) / core.SR
    env = np.zeros(n)
    for i in range(flaps):
        at = seconds * (0.04 + 0.62 * i / max(flaps, 1)) + gen.uniform(0, 0.02)
        rise, fall = gen.uniform(0.008, 0.02) * (1 - 0.5 * wet), gen.uniform(0.03, 0.07)
        env += np.where(t < at, np.exp((t - at) / rise), np.exp(-(t - at) / fall)) * gen.uniform(0.5, 1.0)
    weave = np.clip(0.7 + 0.7 * core.drift(gen, n, 190.0), 0.0, None)
    top = high * (1.0 - 0.62 * wet)
    out = core.band(gen.standard_normal(n), low * (1.0 - 0.35 * wet), top, 1) * env * weave
    if wet:
        stick = np.clip(core.drift(gen, n, 480.0) - 0.45, 0.0, None)  # 濡れた面がはがれる細かい音
        out += core.band(gen.standard_normal(n) * stick, 700, 2600, 1) * env * 2.2 * wet
    return unit(out)


def creak(name: str, seconds: float, rate: float = 90.0, bodies: tuple[float, ...] = (420.0, 980.0, 1900.0), jitter: float = 0.35,
          bend: float = 1.0, sharp: float = 0.12) -> np.ndarray:
    """引っ掛かって滑る擦れ（革・木・綱・大きな物のうなり）。rate は 1 秒の引っ掛かりの数。"""
    gen = core.rng("creak:" + name)
    n = core.samples(seconds)
    raw = np.zeros(n)
    at = 0.0
    while at < seconds:
        i = core.samples(at)
        if i < n:
            raw[i] += gen.uniform(0.4, 1.0)
        now = rate * bend ** (at / seconds)
        at += max(1.0 + jitter * gen.standard_normal(), 0.25) / now
    raw = signal.lfilter([1.0], [1.0, -0.55], raw) + 0.02 * gen.standard_normal(n) * np.abs(core.drift(gen, n, rate))
    out = sum(core.resonate(raw, f * gen.uniform(0.94, 1.06), f * sharp) * (bodies[0] / f) ** 0.4 for f in bodies)
    return unit(out)


# ── 塩と石 ───────────────────────────────────────────
def crumble(name: str, seconds: float, count: int = 60, low: float = 2000.0, high: float = 7000.0, early: float = 0.18,
            weight: float = 1.0) -> np.ndarray:
    """砕けた粒。1 粒ずつ、高さ・長さ・大きさ・時刻がばらばらの短いはぜ。weight を上げると粒が大きく長い。"""
    gen = core.rng("crumble:" + name)
    n = core.samples(seconds)
    out = np.zeros(n)
    for _ in range(count):
        start = core.samples(min(gen.exponential(seconds * early), seconds * 0.95))
        f = np.exp(gen.uniform(np.log(low), np.log(high)))
        life = gen.uniform(0.0008, 0.0045) * weight
        m = min(core.samples(life * 7 + 0.001), n - start)
        if m < 8:
            continue
        t = np.arange(m) / core.SR
        grain = np.sin(2 * np.pi * f * t + gen.uniform(0, 6.28)) * 0.35 + gen.standard_normal(m) * 0.7
        fade = np.exp(-(start / core.SR) / (seconds * 0.45))  # 後から落ちる粒ほど小さい
        out[start:start + m] += grain * np.exp(-t / life) * min(gen.pareto(1.8) * 0.4 + 0.15, 1.1) * fade
    return unit(core.band(out, low * 0.6, min(high * 1.5, 16000), 1))


def snap(name: str, freq: float = 900.0, seconds: float = 0.16, splits: int = 9) -> np.ndarray:
    """殻や板が割れる音。ひびが走る間の細かい裂けが詰まってきて、最後に大きく割れる。"""
    gen = core.rng("snap:" + name)
    n = core.samples(seconds)
    hit = np.zeros(n)
    main = 0.012 + gen.uniform(0, 0.006)
    times = main - main * np.sort(gen.random(splits)) ** 0.6
    for at, size in [*((x, gen.uniform(0.08, 0.35)) for x in times), (main, 1.0), (main + gen.uniform(0.008, 0.02), 0.4)]:
        m = core.samples(0.0016)
        i = core.samples(at)
        hit[i:i + m] += gen.standard_normal(m) * np.hanning(m) * size
    out = core.band(hit, 1200, None, 1) * 0.5
    for ratio in (1.0, 1.61, 2.47, 3.72, 5.4):  # 乾いた板。金属より早く止まる
        f = min(freq * ratio * gen.uniform(0.93, 1.07), 14000)
        out += core.resonate(hit, f, max(f * 0.09, 60.0)) * 2.4 / ratio ** 0.3
    return unit(out)


# ── 火 ─────────────────────────────────────────────
def fire(name: str, seconds: float, roar: float = 1.0, crackle: float = 0.5) -> np.ndarray:
    """炎のうねりと、はぜる火の粉。"""
    gen = core.rng("fire:" + name)
    n = core.samples(seconds)
    lick = np.clip(0.55 + 0.6 * core.drift(gen, n, 11.0) + 0.25 * core.drift(gen, n, 34.0), 0.05, None)
    raw = gen.standard_normal(n)
    low = unit(core.band(raw, 90, 620, 1) * lick)
    air = unit(core.band(raw, 700, 3800, 1) * lick ** 2)
    sparks = crumble(name + ":火の粉", seconds, int(26 * seconds) + 3, 1400, 5200, 0.8, 1.6)
    return unit(low * roar + air * 0.30 * roar + sparks * crackle)
