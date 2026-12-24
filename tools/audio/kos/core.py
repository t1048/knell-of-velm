"""音の合成の土台: 音名、乱数、包絡、帯域の加工、置く・回り込ませる。

信号は float64。モノラルは (n,)、ステレオは (n, 2)。Godot の既定に合わせて 44.1 kHz。
"""

from __future__ import annotations

import zlib

import numpy as np
from scipy import signal

SR = 44100
_STEPS = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def hz(note: str | float) -> float:
    """音名（例 "D3"、"Eb3"、"F#4"）を周波数にする。数はそのまま返す。"""
    if not isinstance(note, str):
        return float(note)
    step = _STEPS[note[0]]
    rest = note[1:]
    while rest[0] in "#b":
        step += 1 if rest[0] == "#" else -1
        rest = rest[1:]
    return 440.0 * 2.0 ** ((step + 12 * (int(rest) + 1) - 69) / 12.0)


def shift(freq: float, semitones: float) -> float:
    return freq * 2.0 ** (semitones / 12.0)


def rng(name: str) -> np.random.Generator:
    """名前で決まる乱数。作り直しても同じ波形になる。"""
    return np.random.default_rng(zlib.crc32(name.encode("utf-8")))


def samples(seconds: float) -> int:
    return int(round(seconds * SR))


def time(seconds: float) -> np.ndarray:
    return np.arange(samples(seconds)) / SR


def gain(db: float) -> float:
    return 10.0 ** (db / 20.0)


def to_db(value: float) -> float:
    return 20.0 * np.log10(max(float(value), 1e-9))


def curve(points: list[tuple[float, float]], seconds: float) -> np.ndarray:
    """[(秒, 値), ...] を直線でつないだ動き。音の大きさや音程の変化に使う。"""
    xs, ys = zip(*points)
    return np.interp(time(seconds), xs, ys)


def swell(seconds: float, attack: float, release: float) -> np.ndarray:
    """なめらかに立ち上がり、なめらかに消える包絡（弦・声・息）。"""
    n = samples(seconds)
    env = np.ones(n)
    a, r = min(samples(attack), n), min(samples(release), n)
    if a:
        env[:a] *= 0.5 - 0.5 * np.cos(np.pi * np.arange(a) / a)
    if r:
        env[n - r:] *= 0.5 + 0.5 * np.cos(np.pi * np.arange(1, r + 1) / r)
    return env


def drift(gen: np.random.Generator, n: int, rate: float) -> np.ndarray:
    """ゆっくり揺れる乱数（-1〜1 くらい）。rate は 1 秒あたりの変わる回数。"""
    count = max(4, int(n / SR * rate) + 4)
    knots = gen.standard_normal(count)
    return np.interp(np.linspace(0, count - 1, n), np.arange(count), knots) * 0.6


def band(x: np.ndarray, low: float | None, high: float | None, order: int = 2) -> np.ndarray:
    """帯域の加工。low だけなら低い音を、high だけなら高い音を落とす。"""
    top = SR * 0.49
    if low and high:
        sos = signal.butter(order, [low, min(high, top)], "bandpass", fs=SR, output="sos")
    elif low:
        sos = signal.butter(order, low, "highpass", fs=SR, output="sos")
    elif high:
        sos = signal.butter(order, min(high, top), "lowpass", fs=SR, output="sos")
    else:
        return x
    return signal.sosfilt(sos, x, axis=0)


def resonate(x: np.ndarray, freq: float, width: float) -> np.ndarray:
    """1 つの共鳴（中心で 1 倍）。width は幅 Hz。声の形・胴の響きに使う。"""
    b, a = signal.iirpeak(min(freq, SR * 0.45), max(freq / width, 0.3), fs=SR)
    return signal.lfilter(b, a, x, axis=0)


def noise(gen: np.random.Generator, seconds: float, low: float | None = None, high: float | None = None) -> np.ndarray:
    return band(gen.standard_normal(samples(seconds)), low, high)


def saw(freq: np.ndarray, phase: float = 0.0) -> np.ndarray:
    """折り返し雑音を抑えたのこぎり波（PolyBLEP）。freq は標本ごとの周波数。"""
    step = freq / SR
    p = (phase + np.cumsum(step)) % 1.0
    out = 2.0 * p - 1.0
    head = p < step
    t = p[head] / step[head]
    out[head] -= t + t - t * t - 1.0
    tail = p > 1.0 - step
    t = (p[tail] - 1.0) / step[tail]
    out[tail] -= t * t + t + t + 1.0
    return out


def pan(x: np.ndarray, position: float) -> np.ndarray:
    """モノラルを左右に置く。-1 が左、+1 が右。大きさは変わらない。"""
    angle = (position + 1.0) * np.pi / 4.0
    return np.stack([x * np.cos(angle), x * np.sin(angle)], axis=1) * np.sqrt(2.0) * 0.7071


def stereo(x: np.ndarray) -> np.ndarray:
    return x if x.ndim == 2 else np.stack([x, x], axis=1)


def fade_edges(x: np.ndarray, head: float = 0.001, tail: float = 0.02) -> np.ndarray:
    """端を 0 にして、鳴り始めと終わりの「プチ」を防ぐ。"""
    out = x.copy()
    h, t = samples(head), samples(tail)
    shape = (-1,) + (1,) * (x.ndim - 1)
    out[:h] *= np.linspace(0.0, 1.0, h).reshape(shape)
    out[-t:] *= np.linspace(1.0, 0.0, t).reshape(shape)
    return out


class Canvas:
    """パートごとの置き場。loop=True なら、終わりをはみ出した余韻が先頭へ回り込む。"""

    def __init__(self, seconds: float, loop: bool = False):
        self.n = samples(seconds)
        self.loop = loop
        self.data = np.zeros((self.n, 2))

    def add(self, x: np.ndarray, at: float, db: float = 0.0, position: float | None = None) -> None:
        x = pan(x, position) if x.ndim == 1 and position is not None else stereo(x)
        x = x * gain(db)
        start = samples(at)
        if self.loop:
            done = 0
            start %= self.n
            while done < len(x):
                size = min(self.n - start, len(x) - done)
                self.data[start:start + size] += x[done:done + size]
                done += size
                start = 0
        else:
            size = min(self.n - start, len(x))
            if size > 0:
                self.data[start:start + size] += x[:size]
