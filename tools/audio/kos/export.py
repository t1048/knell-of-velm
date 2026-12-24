"""書き出しと検査。OGG は soundfile で書く（ffmpeg は使わない）。

検査は、スキル godot-game-dev の check_audio.py をそのまま使う。OGG は soundfile で
WAV に戻してから渡すので、圧縮した後の割れ・継ぎ目・長さを見ている。
"""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal

from . import core

CHECKER = Path(os.environ.get("KOV_CHECK_AUDIO", str(
    Path.home() / ".claude/skills/godot-game-dev/scripts/check_audio.py")))
WORKERS = int(os.environ.get("KOV_AUDIO_WORKERS", "8"))  # 同時に走らせる数。ほかの人が Godot で重さを測っている間は 3 にする
BLOCK = 32768  # 長い OGG を 1 回で書くと libsndfile が落ちることがあるので、分けて書く


def loudness(x: np.ndarray) -> float:
    """聞こえる大きさ LUFS（ITU-R BS.1770 の重みと 2 段の足切り）。"""
    x = core.stereo(x)
    head = signal.lfilter(*_shelf(), x, axis=0)
    y = signal.lfilter(*_highpass(), head, axis=0)
    size, hop = core.samples(0.4), core.samples(0.1)
    if len(y) < size:
        y = np.concatenate([y, np.zeros((size - len(y), 2))])
    total = np.concatenate([[0.0], np.cumsum((y ** 2).sum(axis=1))])
    starts = np.arange(0, len(y) - size + 1, hop)
    power = (total[starts + size] - total[starts]) / size
    power = power[power > 10 ** ((-70 + 0.691) / 10)]
    if not len(power):
        return -120.0
    power = power[power > power.mean() * 0.1]
    return float(-0.691 + 10 * np.log10(power.mean()))


def _shelf():
    k = np.tan(np.pi * 1681.974 / core.SR)
    vh, q = 10 ** (3.99984 / 20), 0.70717
    vb = vh ** 0.49967
    a0 = 1 + k / q + k * k
    return ([(vh + vb * k / q + k * k) / a0, 2 * (k * k - vh) / a0, (vh - vb * k / q + k * k) / a0],
            [1.0, 2 * (k * k - 1) / a0, (1 - k / q + k * k) / a0])


def _highpass():
    k = np.tan(np.pi * 38.1355 / core.SR)
    q = 0.50033
    a0 = 1 + k / q + k * k
    return [1.0, -2.0, 1.0], [1.0, 2 * (k * k - 1) / a0, (1 - k / q + k * k) / a0]


def level_peak(x: np.ndarray, peak_db: float) -> np.ndarray:
    """いちばん大きい所を合わせる（効果音）。"""
    return x * core.gain(peak_db) / (np.abs(x).max() + 1e-12)


def level_loud(x: np.ndarray, lufs: float, peak_db: float = -2.0) -> np.ndarray:
    """聞こえる大きさを合わせる（曲と環境音）。山が peak_db を超える所だけ、なめらかに抑える。"""
    y = x * core.gain(lufs - loudness(x))
    return y * calm_peaks(y, peak_db)[:, None]


def calm_peaks(x: np.ndarray, peak_db: float) -> np.ndarray:
    """山が peak_db を超える所だけ、なめらかに下げる倍率（標本ごと）。重ねる層には、合計から作った同じ倍率を掛ける。"""
    top = core.gain(peak_db)
    if np.abs(x).max() <= top:
        return np.ones(len(x))
    size = core.samples(0.004)
    need = np.minimum(1.0, top / np.maximum(np.abs(x).max(axis=1), 1e-9))
    wrap = np.concatenate([need[-4 * size:], need, need[:4 * size]])  # ループの端でも途切れない
    low = -np.maximum.reduceat(-wrap, np.arange(0, len(wrap), size))
    low = np.minimum(np.minimum(np.roll(low, 1), low), np.roll(low, -1))
    smooth = np.interp(np.arange(len(wrap)), np.arange(len(low)) * size + size / 2, low)
    return np.minimum(smooth[4 * size:-4 * size], need)


def write_wav(path: Path, x: np.ndarray) -> Path:
    """効果音。16 ビット。音が消えていく所のざらつきを防ぐ小さな雑音を足す。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    gen = core.rng(path.stem)
    dither = (gen.random(x.shape) - gen.random(x.shape)) / 32768.0
    edge = core.fade_edges(np.ones(len(x)), 0.001, 0.02)
    y = x + dither * (edge if x.ndim == 1 else edge[:, None])
    sf.write(path, np.clip(y, -1, 1), core.SR, subtype="PCM_16")
    return path


def write_ogg(path: Path, x: np.ndarray, squeeze: float = 0.45) -> Path:
    """曲と環境音。squeeze は圧縮の強さ 0〜1（小さいほど音が良く、大きなファイル）。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    data = np.clip(core.stereo(x), -1, 1).astype(np.float32)
    with sf.SoundFile(path, "w", core.SR, 2, format="OGG", subtype="VORBIS", compression_level=squeeze) as f:
        for start in range(0, len(data), BLOCK):
            f.write(data[start:start + BLOCK])
    return path


def check(paths: list[Path], mode: str, *extra: str) -> tuple[bool, str]:
    """check_audio.py にかける。mode は bgm・ambient・sfx。WORKERS 組に分けて同時に走らせる。"""
    with tempfile.TemporaryDirectory(prefix="kov_audio_") as folder:
        targets = []
        for path in paths:
            target = path
            if path.suffix == ".ogg":
                x, rate = sf.read(path)
                target = Path(folder) / (path.stem + "_ogg.wav")
                sf.write(target, x, rate, subtype="PCM_16")
            targets.append(str(target))
        jobs = [(paths[i::WORKERS], subprocess.Popen([sys.executable, str(CHECKER), *targets[i::WORKERS], "--mode", mode, *extra],
                                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8"))
                for i in range(min(WORKERS, len(paths)))]
        good, found = True, {}
        for group, job in jobs:
            text = [x for x in job.communicate(timeout=120)[0].splitlines() if x.startswith("[")]
            good &= job.returncode == 0 and len(text) == len(group)  # 本数が合わなければ不合格
            for path, line in zip(group, text):
                found[path] = f"{path.name}: {line[:6]} {line.split('::', 1)[-1].strip()}"
        lines = [found.get(path, f"{path.name}: 出力なし") for path in paths]
    return good, "\n".join(lines)
