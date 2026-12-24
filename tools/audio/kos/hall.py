"""癖の少ない響き: どの高さの音も同じ割合で残る（結末の曲と大鐘が使う）。

space.py の部屋は、250 Hz より下が約 10 dB 強く、300 Hz のあたりに穴がある。墓所や塔の重さには合うが、
低い声や鐘の旋律では、音ごとに大きさが 20 dB 近く変わる。ここは帯域を分けずに 1 本の雑音から作るので、穴ができない。
"""

from __future__ import annotations

from functools import lru_cache

import numpy as np
from scipy import fft

from . import core


@lru_cache(maxsize=4)
def impulse(name: str, seconds: float, bright: float, delay: float) -> np.ndarray:
    """seconds は 60 dB 消える秒、bright は終わりごろの明るさの上限 Hz。大きさは 100〜2000 Hz で 1 にそろえる。"""
    gen, n = core.rng("hall:" + name), core.samples(seconds * 1.15 + delay)
    t = np.arange(n) / core.SR
    since = np.maximum(t - delay, 0.0)
    raw = gen.standard_normal((n, 2))
    open_, dark = core.band(raw, 70, bright * 3.0, 1), core.band(raw, 70, bright, 1)
    fade = np.exp(-since / (0.12 * seconds))[:, None]  # 時間がたつほど暗くなる
    out = (open_ * fade + dark * (1 - fade)) * (np.exp(-6.908 * since / seconds) * (1 - np.exp(-since / 0.03)) * (t >= delay))[:, None]
    power, freq = (np.abs(np.fft.rfft(out, axis=0)) ** 2).mean(axis=1), np.fft.rfftfreq(n, 1 / core.SR)
    return out / np.sqrt(power[(freq > 100) & (freq < 2000)].mean())


def reverb(x: np.ndarray, name: str, seconds: float, wet_db: float, dry_db: float = 0.0, bright: float = 1800.0, delay: float = 0.04, loop: bool = False) -> np.ndarray:
    """長さは変えない。loop=True は、余韻を先頭へ回す（曲の長さが響きより長いこと）。"""
    x, ir = core.stereo(x), impulse(name, seconds, bright, delay)
    n = len(x)
    size = n if loop else fft.next_fast_len(n + len(ir), real=True)
    out = x * core.gain(dry_db)
    for side in (0, 1):
        out[:, side] += np.fft.irfft(np.fft.rfft(x[:, side], size) * np.fft.rfft(ir[:, side], size), size)[:n] * core.gain(wet_db)
    return out
