"""弦（弓・撥）、声、息、太鼓。どれも「鳴らす力 → 胴や口の共鳴」の順に作る。"""

from __future__ import annotations

import numpy as np
from scipy import signal

from . import core

# 口の形: (中心 Hz, 幅 Hz, 大きさ dB)。低い声の群れ用
VOWELS: dict[str, list[tuple[float, float, float]]] = {
    "u": [(310, 60, 0), (800, 90, -16), (2250, 140, -34), (2900, 180, -38)],
    "o": [(430, 70, 0), (820, 90, -9), (2400, 140, -28), (2900, 180, -32)],
    "a": [(650, 90, 0), (1080, 110, -6), (2500, 160, -22), (2950, 200, -26)],
    "m": [(250, 50, 0), (1100, 160, -28), (2100, 200, -40)],  # 口を閉じた声
}
BODY = [(105, 28, 2.0), (190, 45, 3.0), (290, 70, 1.5), (460, 110, 1.0), (980, 260, 0.8), (2300, 700, 0.5)]
MEMBRANE = [(1.0, 1.0, 1.0), (1.594, 0.62, 0.62), (2.136, 0.45, 0.48), (2.296, 0.32, 0.42), (2.653, 0.28, 0.36),
            (2.918, 0.22, 0.30), (3.156, 0.18, 0.27), (3.600, 0.14, 0.22)]


def _pitch(freq: float, n: int, gen, vibrato: float, depth: float, wander: float) -> np.ndarray:
    """人の手の音程: 遅れて始まるビブラートと、ゆっくりしたふらつき（どちらもセント）。"""
    t = np.arange(n) / core.SR
    rate = vibrato * (1.0 + 0.06 * core.drift(gen, n, 1.0))
    onset = np.clip((t - 0.25) / 0.7, 0.0, 1.0)
    cents = depth * onset * np.sin(2 * np.pi * np.cumsum(rate) / core.SR + gen.uniform(0, 6.28))
    return freq * 2.0 ** ((cents + wander * core.drift(gen, n, 1.7)) / 1200.0)


def bowed(note, seconds: float, name: str, players: int = 5, attack: float = 0.35, release: float = 0.6,
          bright: float = 2200.0, tremolo: float = 0.0) -> np.ndarray:
    """弓の弦の群れ。bright を下げると遠く暗い。tremolo（Hz）で刻みになる。"""
    freq = core.hz(note)
    n = core.samples(seconds)
    out = np.zeros((n, 2))
    t = np.arange(n) / core.SR
    for i in range(players):
        gen = core.rng(f"bow:{name}:{freq:.2f}:{i}")
        f = _pitch(freq * 2 ** (gen.normal(0, 5.5) / 1200), n, gen, gen.uniform(4.6, 5.7), gen.uniform(5, 13), 5.0)
        pressure = 1.0 + 0.16 * core.drift(gen, n, 3.0)
        x = core.saw(f, gen.random()) * pressure
        hair = core.band(gen.standard_normal(n), 900, 6500, 1) * 0.055 * pressure  # 弓の毛の擦れ
        x = core.band(x + hair, 30, bright * gen.uniform(0.85, 1.2), 1)
        x *= core.swell(seconds, attack * gen.uniform(0.7, 1.4), release)
        if tremolo:
            x *= 0.55 + 0.45 * np.abs(np.sin(np.pi * tremolo * gen.uniform(0.94, 1.06) * t + gen.uniform(0, 3)))
        place = 0.0 if players == 1 else -0.55 + 1.1 * i / (players - 1)
        out += core.pan(x, place)
    out = sum(core.resonate(out, f, w) * a for f, w, a in BODY) * 0.5 + out * 0.28
    return core.band(out, None, 7500) / np.sqrt(players)


def plucked(note, seconds: float, name: str, ring: float = 3.5, soft: float = 0.5, place: float = 0.17) -> np.ndarray:
    """撥いた弦（弦の往復を計算する）。soft 0〜1 は指の柔らかさ、place は弾く場所。"""
    freq = core.hz(note)
    gen = core.rng(f"pluck:{name}:{freq:.2f}")
    n = core.samples(seconds)
    period = core.SR / freq
    burst = gen.standard_normal(int(period) + 1)
    burst = core.band(np.concatenate([burst, np.zeros(400)]), None, 9000 * (1 - soft) + 900, 1)
    gap = max(1, int(period * place))
    comb = burst.copy()
    comb[gap:] -= burst[:-gap] * 0.9
    x = np.zeros(n)
    x[:len(comb)] = comb[:n]
    # 1 往復ごとに少し弱く、少し丸くなる。0.5 標本の遅れ（丸め）を引いて音程を合わせる
    damp = 10 ** (-3.0 * period / core.SR / ring)
    delay = period - 0.5
    whole = int(delay)
    frac = delay - whole
    a = np.zeros(whole + 3)
    a[0] = 1.0
    for k, w in ((0, 1 - frac), (1, frac)):
        a[whole + k] -= damp * w * 0.5
        a[whole + k + 1] -= damp * w * 0.5
    y = signal.lfilter([1.0], a, x)
    y = y * 0.5 + sum(core.resonate(y, f, w) * g for f, w, g in BODY) * 0.35
    return core.fade_edges(y / (np.abs(y).max() + 1e-9), 0.0005, 0.05)


def voices(note, seconds: float, name: str, vowel: str = "o", to: str | None = None, count: int = 8,
           attack: float = 0.9, release: float = 1.2, air: float = 0.05) -> np.ndarray:
    """低い声の群れ（言葉はない）。to を入れると、口の形がゆっくり変わる。"""
    freq = core.hz(note)
    n = core.samples(seconds)
    out = np.zeros((n, 2))
    blend = np.linspace(0, 1, n) ** 1.5
    for i in range(count):
        gen = core.rng(f"voice:{name}:{freq:.2f}:{i}")
        f = _pitch(freq * 2 ** (gen.normal(0, 9) / 1200), n, gen, gen.uniform(4.4, 5.8), gen.uniform(8, 22), 9.0)
        source = core.band(core.saw(f, gen.random()), None, 700 * gen.uniform(0.85, 1.2), 1)
        source += core.band(gen.standard_normal(n), 500, 5000, 1) * air
        size = gen.uniform(0.93, 1.08)  # 口の大きさの違い
        x = _mouth(source, vowel, size)
        if to:
            x = x * (1 - blend) + _mouth(source, to, size) * blend
        x *= core.swell(seconds, attack * gen.uniform(0.6, 1.5), release * gen.uniform(0.7, 1.0))
        out += core.pan(x, -0.75 + 1.5 * i / max(count - 1, 1))
    return out / np.sqrt(count) * 2.0


def _mouth(source: np.ndarray, vowel: str, size: float) -> np.ndarray:
    return sum(core.resonate(source, f * size, w * 1.3) * core.gain(g) for f, w, g in VOWELS[vowel])


def breath(note, seconds: float, name: str, attack: float = 0.12, release: float = 0.35, air: float = 0.35,
           scoop: float = -45.0) -> np.ndarray:
    """木の笛ふうの音。息の雑音が管に共鳴し、下からすくい上げて鳴り始める（scoop はセント）。"""
    freq = core.hz(note)
    gen = core.rng(f"breath:{name}:{freq:.2f}")
    n = core.samples(seconds)
    t = np.arange(n) / core.SR
    f = _pitch(freq, n, gen, 4.7, 14.0, 6.0) * 2.0 ** (scoop * np.exp(-t / 0.06) / 1200.0)
    # 息は吹き始めてからふくらみ、終わりへ向けて細る。ビブラートは音量も揺らす
    arc = 0.55 + 0.45 * np.sin(np.pi * np.clip(t / seconds, 0, 1) ** 0.75)
    force = core.swell(seconds, attack, release) * arc * (1.0 + 0.20 * core.drift(gen, n, 5.0))
    phase = 2 * np.pi * np.cumsum(f) / core.SR
    tone = sum(a * np.sin(k * phase + p) * force ** (0.8 + 0.5 * k)
               for k, a, p in ((1, 1.0, 0), (2, 0.20, 0.4), (3, 0.13, 1.1), (4, 0.035, 2.0), (5, 0.02, 0.7)))
    raw = gen.standard_normal(n)
    hiss = sum(core.resonate(raw, min(freq * k, 9000), freq * 0.10 + 25) * a for k, a in ((1, 1.0), (2, 0.8), (3, 0.6), (5, 0.3)))
    hiss = hiss * 0.9 + core.band(raw, 1500, 7000, 1) * 0.05
    chiff = np.exp(-t / 0.045) * core.band(raw, freq * 1.5, min(freq * 7, 9000), 1) * 0.12
    return tone * 0.6 + hiss * air * force ** 0.7 + chiff


def drum(name: str, freq: float = 62.0, ring: float = 1.6, force: float = 1.0, skin: float = 0.35, seconds: float = 2.2) -> np.ndarray:
    """皮の太鼓。打った瞬間だけ皮が張って音程が上がり、すぐ落ちる。"""
    gen = core.rng("drum:" + name)
    n = core.samples(seconds)
    t = np.arange(n) / core.SR
    bend = 1.0 + 0.10 * force * np.exp(-t / 0.035)
    out = np.zeros(n)
    for ratio, level, life in MEMBRANE:
        f = freq * ratio * gen.uniform(0.985, 1.015)
        wave = np.sin(2 * np.pi * np.cumsum(f * bend) / core.SR + gen.uniform(0, 0.6))
        out += wave * level * force ** (0.6 * ratio) * np.exp(-6.908 * t / (ring * life))
    slap = core.band(gen.standard_normal(n), 180, 2600, 1) * np.exp(-t / 0.014) * skin * force
    shell = core.resonate(gen.standard_normal(n) * np.exp(-t / 0.03), freq * 4.3, freq * 0.8) * 0.5
    return core.fade_edges((out * 0.5 + slap + shell) * force, 0.0005, 0.08)
