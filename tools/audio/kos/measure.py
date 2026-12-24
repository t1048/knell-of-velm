"""作った音を数値と図で確かめる: 倍音の高さ、減衰、うなり、音色の明るさ、周波数の図。"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from scipy import signal

from . import core


def peaks(x: np.ndarray, start: float, seconds: float, floor_db: float = -45.0) -> list[tuple[float, float]]:
    """(周波数, いちばん強い倍音からの dB) の並び。"""
    mono = core.stereo(x).mean(axis=1)[core.samples(start):core.samples(start + seconds)]
    size = 1 << int(np.ceil(np.log2(len(mono) * 4)))
    spec = 20 * np.log10(np.abs(np.fft.rfft(mono * np.hanning(len(mono)), size)) + 1e-12)
    spec -= spec.max()
    gap = max(1, int(9.0 * size / core.SR))
    found, _ = signal.find_peaks(spec, height=floor_db, distance=gap, prominence=6.0)
    return [(float(i * core.SR / size), float(spec[i])) for i in found]


def _envelope(x: np.ndarray, freq: float) -> np.ndarray:
    width = max(6.0, freq * 0.035)
    sos = signal.butter(3, [max(freq - width, 10), freq + width], "bandpass", fs=core.SR, output="sos")
    return np.abs(signal.hilbert(signal.sosfiltfilt(sos, core.stereo(x)[:, 0])))


def ring_time(x: np.ndarray, freq: float) -> float:
    """その倍音が 60 dB 下がるまでの秒（傾きから計算）。"""
    env = _envelope(x, freq)
    hop = core.samples(0.05)
    level = 20 * np.log10(np.array([np.sqrt((env[i:i + hop] ** 2).mean()) for i in range(0, len(env) - hop, hop)]) + 1e-12)
    top = int(level.argmax())
    below = np.nonzero(level[top:] < level[top] - 35)[0]
    end = top + (int(below[0]) if len(below) else len(level) - top - 2)
    if end - top < 3:
        return 0.05 * 60 / 35 * max(end - top, 1)
    slope = np.polyfit(np.arange(top, end) * 0.05, level[top:end], 1)[0]
    return float(-60.0 / min(slope, -1e-3))


def beat_rate(x: np.ndarray, freq: float, seconds: float) -> tuple[float, float]:
    """うなりの速さ Hz と深さ dB。減衰の傾きを引いてから測る。"""
    env = _envelope(x, freq)[core.samples(0.15):core.samples(seconds)]
    level = 20 * np.log10(signal.decimate(env, 49, ftype="fir")[20:-20] + 1e-9)
    rate = core.SR / 49
    level = signal.detrend(level)
    size = len(level) * 8
    spec = np.abs(np.fft.rfft(level * np.hanning(len(level)), size))
    axis = np.fft.rfftfreq(size, 1 / rate)
    ok = (axis > 1.2 / seconds) & (axis < 40)
    depth = np.percentile(level, 97) - np.percentile(level, 3)
    return float(axis[ok][spec[ok].argmax()]), float(depth)


def centroid(x: np.ndarray, start: float, seconds: float) -> float:
    mono = core.stereo(x).mean(axis=1)[core.samples(start):core.samples(start + seconds)]
    spec = np.abs(np.fft.rfft(mono * np.hanning(len(mono))))
    return float((spec * np.fft.rfftfreq(len(mono), 1 / core.SR)).sum() / (spec.sum() + 1e-12))


def picture(items: list[tuple[str, np.ndarray, float]], path: Path) -> None:
    """周波数の図（横 = 時間、縦 = 高さ、明るさ = 強さ）と波形。items は (題, 音, 上限 Hz)。"""
    import matplotlib
    matplotlib.use("Agg")
    from matplotlib import pyplot as plt
    fig, axes = plt.subplots(2, len(items), figsize=(6.2 * len(items), 7.2), squeeze=False, height_ratios=[4, 1])
    for col, (title, x, top) in enumerate(items):
        mono = core.stereo(x).mean(axis=1)
        size = 8192 if top < 4000 else 4096
        f, t, s = signal.stft(mono, core.SR, nperseg=size, noverlap=size * 3 // 4)
        level = 20 * np.log10(np.abs(s) + 1e-9)
        keep = f <= top
        axes[0, col].pcolormesh(t, f[keep], level[keep], vmin=level.max() - 80, vmax=level.max(), cmap="magma", shading="auto")
        axes[0, col].set_title(title)
        axes[0, col].set_ylabel("Hz")
        axes[1, col].plot(np.arange(len(mono))[::20] / core.SR, mono[::20], lw=0.4)
        axes[1, col].set_xlim(0, len(mono) / core.SR)
        axes[1, col].set_xlabel("s")
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=80)
    plt.close(fig)
