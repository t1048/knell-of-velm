"""水の詰まった喉: 潮起きの声の材料（audio.md 4.4）。

人の言葉に聞こえないための決まり: 口の形は 1 息に 1 回しか動かさない（閉じる・開くの一方向）。子音に当たる短い
破裂や擦れを入れない。喉は人より長く（共鳴が低く）、声は 1 回おきに弱く震えて、溺れた低いきしみが混じる。
どれもモノラルで、いちばん大きい所を 1 にそろえて返す。
"""

from __future__ import annotations

import numpy as np

from . import core
from .foley import Points, unit

# 喉の共鳴: (中心 Hz, 幅 Hz, 大きさ dB)。閉じた口から開いた口まで 3 段
MOUTHS = ([(230, 70, 0), (640, 130, -19), (1900, 260, -40)],
          [(330, 85, 0), (720, 140, -11), (2050, 280, -33)],
          [(480, 110, 0), (860, 160, -6), (2200, 300, -26)])


def _curve(points: Points, n: int) -> np.ndarray:
    xs, ys = zip(*points)
    return np.interp(np.arange(n) / core.SR, xs, ys)


def _shape(source: np.ndarray, mouth: np.ndarray, size: float) -> np.ndarray:
    """mouth 0（閉じる）〜1（開く）で、3 段の口を混ぜる。"""
    out = np.zeros(len(source))
    for i, parts in enumerate(MOUTHS):
        weight = np.clip(1.0 - np.abs(mouth * 2.0 - i), 0.0, 1.0)
        if weight.max() > 0:
            out += sum(core.resonate(source, f * size, w) * core.gain(g) for f, w, g in parts) * weight
    return out


def moan(name: str, pitch: Points, force: Points, mouth: Points, wet: float = 0.5, air: float = 0.3, rasp: float = 0.5,
         size: float = 0.92, top: float = 2600.0) -> np.ndarray:
    """喉の声。pitch は（秒, Hz）、force は（秒, 0〜1）、mouth は（秒, 0〜1）の動き。

    wet は喉の水（声が泡で途切れる）、air は漏れる息、rasp は 1 回おきに弱まる震えの割合。
    """
    gen = core.rng("moan:" + name)
    n = core.samples(max(pitch[-1][0], force[-1][0]))
    f = 2.0 ** _curve([(t, np.log2(v)) for t, v in pitch], n)
    f = f * 2.0 ** ((80.0 * core.drift(gen, n, 7.0) + 60.0 * core.drift(gen, n, 62.0)) / 1200.0)
    turn = np.cumsum(f) / core.SR
    limp = np.clip(rasp * (0.65 + 0.7 * core.drift(gen, n, 5.0)), 0.0, 0.95)
    voice = core.band(core.saw(f, gen.random()) * (1.0 - limp * (0.5 + 0.5 * np.sin(np.pi * turn))), 70, 620, 1)
    voice *= np.clip(1.0 + 0.55 * core.drift(gen, n, 95.0), 0.2, None)  # 1 回ごとの震えの大きさがそろわない
    breath = core.band(gen.standard_normal(n), 250, 3400, 1) * (0.7 + 0.3 * np.sin(2 * np.pi * turn))
    out = _shape(voice * 1.6 + breath * air, _curve(mouth, n), size)
    # 喉にたまった水が、声の通り道をふさいだり開けたりする
    gate = np.clip(1.0 - wet * (0.75 + 2.1 * core.drift(gen, n, 24.0)), 0.05, 1.5)
    bubbling = core.band(gate, None, 160.0, 1)
    env = np.clip(core.band(_curve(force, n), None, 40.0, 1), 0.0, None) ** 1.3
    return unit(core.band(out * bubbling * env, 85, top, 1))


def sigh(name: str, force: Points, center: Points, wet: float = 0.5, size: float = 0.92) -> np.ndarray:
    """声にならない息。center（秒, Hz）は喉の狭さで、吸うと上がり、吐くと下がる。"""
    gen = core.rng("sigh:" + name)
    n = core.samples(max(force[-1][0], center[-1][0]))
    raw = gen.standard_normal(n)
    where = np.log2(_curve(center, n))
    out = np.zeros(n)
    for b in np.arange(np.log2(180.0), np.log2(4200.0), 0.3):  # 動く共鳴は、細い帯の重み付けで作る
        weight = np.exp(-0.5 * ((b - where) / 0.42) ** 2) + 0.35 * np.exp(-0.5 * ((b - where - 1.35) / 0.35) ** 2)
        out += core.resonate(raw, 2 ** b * size, 2 ** b * 0.22) * weight
    gate = np.clip(1.0 - wet * (0.5 + 1.5 * core.drift(gen, n, 26.0)), 0.05, 1.3)
    env = np.clip(core.band(_curve(force, n), None, 25.0, 1), 0.0, None) ** 1.4
    return unit(out * gate * env)


def gurgle(name: str, force: Points, rate: float = 28.0, low: float = 170.0, high: float = 720.0, climb: float = 5.0) -> np.ndarray:
    """喉や体の中を上がる泡。force が強い所ほど泡が多く大きい。"""
    gen = core.rng("gurgle:" + name)
    seconds = force[-1][0]
    n = core.samples(seconds)
    out = np.zeros(n + core.samples(0.3))
    at = 0.0
    while True:
        at += gen.exponential(1.0 / rate)
        if at >= seconds:
            break
        strength = float(np.interp(at, *zip(*force)))
        if gen.random() > strength:
            continue
        f = np.exp(gen.uniform(np.log(low), np.log(high)))
        life = gen.uniform(0.005, 0.014) * (400.0 / f) ** 0.5
        t = np.arange(core.samples(min(life * 7, 0.29))) / core.SR
        wave = np.sin(2 * np.pi * np.cumsum(f * (1.0 + climb * t)) / core.SR) * np.exp(-t / life) * (1 - np.exp(-t / 0.002))
        wave *= 1.0 + 0.9 * core.drift(gen, len(t), 240.0)  # 口笛のような澄んだ音にしない
        wave += core.resonate(gen.standard_normal(len(t)), f, f * 0.5) * np.exp(-t / life) * 0.5
        start = core.samples(at)
        out[start:start + len(t)] += wave * strength * min(gen.pareto(2.5) * 0.4 + 0.3, 1.0)
    return unit(core.band(out[:n], low * 0.6, high * 3.5, 1))


def sing(name: str, pitch: Points, force: Points, mouth: Points, mouths: tuple[list, list], rough: Points | None = None,
         air: float = 0.12, vibrato: float = 16.0, tilt: float = 1100.0, split: float = 0.55) -> np.ndarray:
    """1 人の歌う声。moan と違い、高さが揺れずに決まる。mouths は（閉じた口, 開いた口）の共鳴。

    rough（秒, 0〜1）は声の割れ: 1 回おきに弱まり、不ぞろいに途切れて、息のざらつきに変わる。
    split は 1 回おきに弱まる量。半分の高さの倍音が出るので、歌の 3 音では 0 にする（E♭ の下に B♭ が立ってしまう）。
    """
    gen = core.rng("sing:" + name)
    n = core.samples(max(pitch[-1][0], force[-1][0]))
    t = np.arange(n) / core.SR
    crack = _curve(rough, n) if rough else np.zeros(n)
    f = 2.0 ** _curve([(at, np.log2(v)) for at, v in pitch], n)
    shake = vibrato * np.clip((t - 0.30) / 0.6, 0.0, 1.0) * np.sin(2 * np.pi * np.cumsum(5.1 + 0.4 * core.drift(gen, n, 1.5)) / core.SR)
    f = f * 2.0 ** ((shake + 12.0 * core.drift(gen, n, 1.8) + (5.0 + 70.0 * crack) * core.drift(gen, n, 45.0)) / 1200.0)
    turn = np.cumsum(f) / core.SR
    press = np.clip(core.band(_curve(force, n), None, 40.0, 1), 0.0, None)
    voice = core.band(core.saw(f, gen.random()), None, tilt, 1) * (1.0 + 0.10 * core.drift(gen, n, 6.0) + 0.06 * core.drift(gen, n, 70.0))
    voice *= 1.0 - split * crack * (0.5 + 0.5 * np.sin(np.pi * turn))
    voice *= np.clip(1.0 - crack * (0.25 + 1.1 * core.drift(gen, n, 85.0)), 0.08, 1.5)
    wind = core.band(gen.standard_normal(n), 300, 6000, 1) * (0.75 + 0.25 * np.sin(2 * np.pi * turn))
    source = voice + wind * (air + 0.5 * crack)
    open_, out = _curve(mouth, n), np.zeros(n)
    for weight, parts in ((1.0 - open_, mouths[0]), (open_, mouths[1])):
        out += sum(core.resonate(source, f0, w) * core.gain(g) for f0, w, g in parts) * weight
    return unit(core.band(out * press ** 1.3, 70, 7000, 1))


def melody(x: np.ndarray, low: float = 95.0, high: float = 330.0) -> dict[str, float]:
    """声の高さの動きを実測する: 始めと終わり、最低と最高、向きが変わった回数（2 半音以上の動きだけ数える）。

    喉の共鳴に引かれて倍の高さを拾わないよう、時刻ごとの候補を、急に跳ばない 1 本の線でつないで選ぶ。
    """
    y = core.band(core.stereo(x).mean(axis=1), 70, 1000)
    size, hop = core.samples(0.040), core.samples(0.01)
    lags = np.arange(int(core.SR / high), int(core.SR / low) + 1)
    semis = 12 * np.log2(core.SR / lags)
    grid = np.arange(semis.min(), semis.max(), 0.25)
    loud = np.abs(y).max() * 0.05
    rows = []
    for i in range(0, len(y) - 2 * size, hop):
        a = y[i:i + size]
        if np.sqrt((a ** 2).mean()) < loud:
            continue
        cross = np.correlate(y[i:i + size + lags[-1]], a, "valid")[lags]
        power = np.concatenate([[0.0], np.cumsum(y[i:i + size + lags[-1]] ** 2)])
        score = cross / np.sqrt((a ** 2).sum() * (power[lags + size] - power[lags]) + 1e-12)
        rows.append(np.interp(grid, semis[::-1], score[::-1]))
    if len(rows) < 5:
        return {"voiced_ms": 0.0}
    jump = np.abs(grid[:, None] - grid[None, :]) * 0.10
    best, back = rows[0].copy(), []
    for row in rows[1:]:
        reach = best[None, :] - jump
        back.append(reach.argmax(axis=1))
        best = reach.max(axis=1) + row
    path = [int(best.argmax())]
    for step in reversed(back):
        path.append(int(step[path[-1]]))
    path = path[::-1]
    line = np.array([grid[k] for k, row in zip(path, rows) if row[k] > 0.60])
    if len(line) < 8:
        return {"voiced_ms": len(line) * 10.0}
    line = np.array([np.median(line[max(0, i - 2):i + 3]) for i in range(len(line))])
    turns, way, top, bottom = 0, 0, line[0], line[0]
    for s in line:
        top, bottom = max(top, s), min(bottom, s)
        if way <= 0 and s - bottom >= 2:
            turns, way, top = turns + (way < 0), 1, s
        elif way >= 0 and top - s >= 2:
            turns, way, bottom = turns + (way > 0), -1, s
    to_hz = lambda s: float(2 ** (s / 12))
    return {"voiced_ms": len(line) * 10.0, "start": to_hz(line[0]), "end": to_hz(line[-1]), "low": to_hz(line.min()),
            "high": to_hz(line.max()), "turns": turns}
