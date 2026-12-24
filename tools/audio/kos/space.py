"""残響: 部屋ごとの響きを作って畳み込む。曲と環境音のループでは、余韻が先頭へ回り込む。"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy import signal

from . import core


@dataclass(frozen=True)
class Room:
    low: float  # 250 Hz より下の残響の秒（60 dB）
    mid: float  # 250〜2500 Hz
    high: float  # 2500 Hz より上
    delay: float  # 最初の反射までの秒
    early: int = 10  # はっきりした初期反射の数


ROOMS: dict[str, Room] = {
    "shore": Room(1.4, 1.1, 0.5, 0.045, 5),  # 屋外。崖からの返りだけ
    "town": Room(1.8, 1.5, 0.9, 0.022, 12),  # 石の壁と水面
    "crypt": Room(3.4, 3.0, 1.3, 0.030, 14),  # 塩の壁の墓所
    "tower": Room(5.6, 4.6, 1.9, 0.055, 12),  # 大鐘楼
    "small": Room(0.5, 0.4, 0.25, 0.006, 8),  # 小屋・昇降機
}


def impulse(room: str | Room, name: str = "") -> np.ndarray:
    """響きの形。エネルギーを 1 にそろえてあるので、どの部屋でも同じ割合で混ぜられる。"""
    spec = ROOMS[room] if isinstance(room, str) else room
    gen = core.rng(f"room:{room}:{name}")
    n = core.samples(max(spec.low, spec.mid, spec.high) * 1.1 + spec.delay)
    t = np.arange(n) / core.SR
    out = np.zeros((n, 2))
    raw = gen.standard_normal((n, 2))
    for lo, hi, life, level in ((None, 250, spec.low, 1.3), (250, 2500, spec.mid, 1.0), (2500, 9000, spec.high, 0.55)):
        out += core.band(raw, lo, hi) * (np.exp(-6.908 * t / life) * level)[:, None]
    out *= (1.0 - np.exp(-t / (0.35 * spec.delay + 0.004)))[:, None]
    for _ in range(spec.early):
        at = int(gen.uniform(0.35, 3.0) * spec.delay * core.SR)
        out[at] += gen.uniform(-1, 1, 2) * 6.0 * (0.35 * spec.delay * core.SR / max(at, 1)) ** 0.5
    return out / np.sqrt((out ** 2).sum() / 2)


def reverb(x: np.ndarray, room: str | Room, wet_db: float, dry_db: float = 0.0, loop: bool = False) -> np.ndarray:
    """loop=True は長さを変えず、余韻を先頭へ回す。False は余韻の分だけ長くなる。"""
    x = core.stereo(x)
    ir = impulse(room)
    if loop:
        n = len(x)
        folded = np.zeros((n, 2))
        for start in range(0, len(ir), n):
            piece = ir[start:start + n]
            folded[:len(piece)] += piece
        out = x * core.gain(dry_db)
        for side in (0, 1):  # 片側ずつ。長い曲で、同時に使うメモリを半分にする
            out[:, side] += np.fft.irfft(np.fft.rfft(x[:, side]) * np.fft.rfft(folded[:, side]), n) * core.gain(wet_db)
        return out
    wet = signal.fftconvolve(x, ir, axes=0)
    wet *= core.gain(wet_db)
    wet[:len(x)] += x * core.gain(dry_db)
    return wet


def loop_band(x: np.ndarray, low: float, high: float) -> np.ndarray:
    """ループの継ぎ目が切れない帯域の加工（環境音の風と水）。端はなめらかに落とす。"""
    freq = np.fft.rfftfreq(len(x), 1 / core.SR)
    shape = 1.0 / np.sqrt(1.0 + (low / np.maximum(freq, 1e-3)) ** 4) / np.sqrt(1.0 + (freq / high) ** 4)
    return np.fft.irfft(np.fft.rfft(x, axis=0) * (shape if x.ndim == 1 else shape[:, None]), len(x), axis=0)
