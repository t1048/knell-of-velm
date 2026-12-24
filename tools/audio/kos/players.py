"""曲の弾き手: 1 音ずつでなく「ひと息」を続けて弾く笛と弦、共に鳴る弦を持つ琴、短い弓、岸の波。

instruments.py の試作との違い:
- 笛と弦は、音から音へ高さと力がつながる。息の終わりと弓の返しが聞こえる。
- 弦は、胴の細かい共鳴を通す。ビブラートで音色もちらつき、のこぎり波のままに聞こえない。
- 琴は、弾く力で明るさが変わり、弾いていない弦もかすかに鳴る。
events は score.seconds() の (秒, 長さ, Hz, 強さ, つなぐ) の並び。返す音は 0 秒から始まる。
"""

from __future__ import annotations

from functools import lru_cache

import numpy as np
from scipy import interpolate, ndimage, signal

from . import bell, core, instruments as ins, space

Event = tuple[float, float, float, float, bool]
GRID = 64  # 高さと力の道は 64 標本ごとに計算して、間を直線でつなぐ（作る時間が 1/5 になる）
SIZES = {"small": 1.9, "viola": 1.45, "cello": 1.0, "bass": 0.62}  # 胴の共鳴の高さの比


@lru_cache(maxsize=8)
def _box(kind: str) -> np.ndarray:
    """胴の響き。低い 2 つの山と、上へ行くほど密な共鳴。"""
    gen, scale = core.rng("box:" + kind), SIZES.get(kind, 1.0)
    n = core.samples(0.16)
    t = np.arange(n) / core.SR
    freqs = np.concatenate([[98, 176, 215], np.exp(gen.uniform(np.log(260), np.log(5200), 46))]) * scale
    out = np.zeros(n)
    for f in freqs:
        life = 0.10 * (200 * scale / max(f, 90)) ** 0.55
        level = (1.0 if f < 260 * scale else 0.8) * (min(1.0, 900 * scale / f)) ** 0.7
        out += level * gen.choice([-1, 1]) * np.sin(2 * np.pi * f * t) * np.exp(-6.908 * t / life) * f / 1500
    out /= np.sqrt((out ** 2).sum())
    out[0] += 0.55
    return out


def _path(events: list[Event], n: int, gen, glide: float, late: float) -> tuple[np.ndarray, np.ndarray]:
    """(半音の道, 音の始まりの秒)。つなぐ音は前の高さから滑り、離れた音は初めからその高さ。"""
    coarse = n // GRID + 2
    pitch = np.zeros(coarse)
    starts = [max(0.0, e[0] + (0.0 if i == 0 else float(gen.normal(0, late)))) for i, e in enumerate(events)]
    for i, e in enumerate(events):
        pitch[core.samples(starts[i]) // GRID:] = 12 * np.log2(e[2])
    pitch[:core.samples(starts[0]) // GRID] = 12 * np.log2(events[0][2])
    pitch = ndimage.gaussian_filter1d(pitch, glide * core.SR / GRID, mode="nearest")
    return np.interp(np.arange(n), np.arange(coarse) * GRID, pitch), np.array(starts)


def _force(events: list[Event], starts: np.ndarray, n: int, gen, attack: float, release: float, dip: float) -> np.ndarray:
    """力の道。息・弓の始まりはふくらみ、次の音で少し沈み、最後は細って消える。"""
    knots = [(0.0, 0.0), (max(starts[0], 1e-3), 0.0)]
    for i, (_at, long, _f, force, slur) in enumerate(events):
        start = starts[i]
        end = starts[i + 1] if i + 1 < len(events) else start + long
        long = end - start
        if i and not slur:
            knots.append((start, events[i - 1][3] * dip))
        elif i:
            knots.append((start, (events[i - 1][3] + force) * 0.5 * (0.5 + 0.5 * dip) ** 0.5))
        top = min(attack if i == 0 else min(attack, 0.22), long * 0.55)
        knots.append((start + top, force * gen.uniform(0.88, 1.0)))
        if long > top + 0.8:
            knots.append((start + top + (long - top) * gen.uniform(0.35, 0.5), force * gen.uniform(1.0, 1.1)))
        last = i + 1 == len(events)
        knots.append((end - min(release if last else 0.12, long * 0.35), force * (0.78 if last else 0.9)))
        if last:
            knots.append((end + release * 0.5, 0.0))
    xs, ys = [], []
    for x, y in knots:
        if not xs or x > xs[-1] + 0.004:
            xs.append(x)
            ys.append(y)
    grid = np.arange(n // GRID + 2) * GRID
    curve = np.maximum(np.nan_to_num(interpolate.PchipInterpolator(xs, ys, extrapolate=False)(grid / core.SR)), 0.0)
    return np.interp(np.arange(n), grid, curve)


def _hits(starts: np.ndarray, n: int, life: float, levels: list[float] | None = None) -> np.ndarray:
    """音の始まりごとに立ち上がり、life 秒で消える山。"""
    out, shape = np.zeros(n), np.exp(-np.arange(core.samples(life * 8)) / core.SR / life)
    for i, start in enumerate(starts):
        at = core.samples(start)
        piece = shape[:max(0, n - at)]
        out[at:at + len(piece)] += piece * (levels[i] if levels else 1.0)
    return out


def _tremble(starts: np.ndarray, n: int, gen, rate: float, depth: float) -> np.ndarray:
    """ビブラート（-1〜1 × 深さ）。音ごとに遅れて始まり、深くなる。"""
    t = np.arange(n) / core.SR
    since = t - starts[np.searchsorted(starts, t, "right").clip(1) - 1]
    onset = np.clip((since - gen.uniform(0.35, 0.6)) / 1.1, 0.0, 1.0) ** 1.3
    speed = rate * (1.0 + 0.09 * core.drift(gen, n, 0.9))
    return depth * onset * (1 + 0.35 * core.drift(gen, n, 0.7)) * np.sin(2 * np.pi * np.cumsum(speed) / core.SR + gen.uniform(0, 6.28))


def bowed_line(events: list[Event], name: str, kind: str = "cello", players: int = 5, bright: float = 1500.0, attack: float = 1.2,
               release: float = 1.4, vibrato: float = 9.0, width: float = 0.5, center: float = 0.0, late: float = 0.03, tremble: float = 0.0) -> np.ndarray:
    """弓の弦が弾く、ひと息。bright を下げると、指板の上を弾く遠い音になる。tremble（Hz）で細かく震わせる。"""
    n = core.samples(events[-1][0] + events[-1][1] + release + 0.4)
    out = np.zeros((n, 2))
    for i in range(players):
        gen = core.rng(f"line:{name}:{i}:{events[0][0]:.3f}")
        glide = 0.024 if players > 1 else 0.028
        pitch, starts = _path(events, n, gen, glide, late if players > 1 else 0.008)
        force = _force(events, starts, n, gen, attack * gen.uniform(0.75, 1.3), release, 0.55)
        cents = gen.normal(0, 4.0 if players > 1 else 0.5) + 4.0 * core.drift(gen, n, 1.3) + 1.6 * core.drift(gen, n, 28.0)
        cents = cents + _tremble(starts, n, gen, gen.uniform(4.5, 5.6), vibrato * gen.uniform(0.7, 1.2))
        freq = 2.0 ** ((pitch + cents / 100.0) / 12.0)
        press = force * (1.0 + 0.10 * core.drift(gen, n, 2.5) + 0.05 * core.drift(gen, n, 11.0))
        if tremble:  # 一人ずつ速さが違うので、群れでは粒がそろわずざわめきになる
            speed = tremble * gen.uniform(0.88, 1.12) * (1 + 0.08 * core.drift(gen, n, 2.0))
            press = press * (0.35 + 0.65 * np.abs(np.sin(np.pi * np.cumsum(speed) / core.SR + gen.uniform(0, 3))))
        raw = core.saw(freq, gen.random())
        dark, open_ = core.band(raw, None, bright * 0.32, 1), core.band(core.band(raw, None, bright, 1), None, bright * 2.6, 1)
        w = np.clip(press * 1.25, 0.0, 1.0)
        hair = core.band(gen.standard_normal(n), 700, 4200, 1) * (0.35 + 0.65 * np.abs(raw))  # 弓の毛。弦が滑る瞬間に強い
        bite = _hits(starts, n, 0.09)
        x = (dark * (1 - w) + open_ * w) * press + hair * press ** 0.8 * (0.022 + 0.03 * np.minimum(bite, 1.0))
        x = signal.fftconvolve(x, _box(kind))[:n]
        spot = center + (0.0 if players == 1 else width * (2 * i / (players - 1) - 1))
        out += core.pan(core.band(x, 28, 7000, 1), spot)
    return core.fade_edges(out / np.sqrt(players), 0.002, 0.05)


def flute_line(events: list[Event], name: str, air: float = 0.15, attack: float = 0.16, release: float = 0.55, vibrato: float = 13.0) -> np.ndarray:
    """木の笛が吹く、ひと息（モノラル）。低い音ほど息が混じり、強いほど上の倍音が増える。"""
    n = core.samples(events[-1][0] + events[-1][1] + release + 0.3)
    gen = core.rng(f"flute:{name}:{events[0][0]:.3f}")
    t = np.arange(n) / core.SR
    pitch, starts = _path(events, n, gen, 0.016, 0.012)
    force = _force(events, starts, n, gen, attack, release, 0.42)
    shake = _tremble(starts, n, gen, 4.5, 1.0)
    cents = vibrato * shake + 5.0 * core.drift(gen, n, 1.2) + 1.5 * core.drift(gen, n, 20.0)
    since = np.maximum(t - starts[0], 0.0)
    cents += -38.0 * np.exp(-since / 0.07) + 22.0 * (np.minimum(force / (force.max() + 1e-9), 1.0) - 0.8)  # 弱いと高さが下がる
    freq = 2.0 ** ((pitch + cents / 100.0) / 12.0)
    phase = 2 * np.pi * np.cumsum(freq) / core.SR
    blow = np.clip(force * (1.0 + 0.16 * shake + 0.08 * core.drift(gen, n, 4.0)), 0, None)
    low = np.clip((core.hz("A4") - freq) / core.hz("D4"), 0.0, 0.6)  # 低い音の、うつろな 2 倍音
    tone = np.zeros(n)
    for k, level, grow in ((1, 1.0, 1.0), (2, 0.30, 1.5), (3, 0.17, 1.9), (4, 0.07, 2.4), (5, 0.045, 2.7), (6, 0.02, 3.0), (7, 0.012, 3.2)):
        level = level * (1.0 + (low * 1.1 if k == 2 else 0.0)) * 10 ** (core.drift(gen, n, 2.5) * 1.6 / 20)
        tone += level * blow ** grow * np.sin(k * phase + gen.uniform(0, 6.28))
    hiss = np.zeros(n)  # 管で鳴る息。音の高さに付いて動く、幅の狭い雑音
    for k, level in ((1, 1.0), (2, 0.5), (3, 0.28), (5, 0.10)):
        for quad in (0.0, np.pi / 2):
            slow = core.band(gen.standard_normal(n), None, 24.0 + 12 * k, 2)
            hiss += level * slow / (slow.std() + 1e-9) * np.sin(k * phase + quad) * 0.18
    open_air = core.band(gen.standard_normal(n), 900, 3000, 1) * 0.10
    chiff = _hits(starts, n, 0.03, [1.0 if j == 0 or not e[4] else 0.15 for j, e in enumerate(events)]) * core.band(gen.standard_normal(n), 700, 3400, 1) * 0.16 * force.max()
    x = tone * 0.6 + (hiss + open_air) * air * blow ** 0.75 + chiff * np.minimum(1.0, force * 6 + 0.3)
    return core.fade_edges(x, 0.004, 0.05)


def _string(freq: float, n: int, gen, ring: float, force: float, place: float, off: float) -> np.ndarray:
    """1 本の弦。指が離れる形（決まった倍音）に、少しだけ乱れを混ぜて弾く。"""
    period = core.SR / (freq * 2 ** (off / 1200))
    size = int(period) + 1
    kick = np.zeros(size + 600)
    kick[8] = 1.0
    kick[:size] += gen.standard_normal(size) * 0.045
    kick = core.band(core.band(kick, None, 500 + 4200 * force ** 1.4, 1), None, 1500 + 6000 * force, 1)
    comb, gap = kick.copy(), max(1, int(period * place))
    comb[gap:] -= kick[:-gap] * 0.92
    x = np.zeros(n)
    x[:min(n, len(comb))] = comb[:n]
    damp = 10 ** (-3.0 * period / core.SR / ring)
    whole, frac = int(period - 0.5), (period - 0.5) % 1.0
    a = np.zeros(whole + 3)
    a[0] = 1.0
    for k, w in ((0, 1 - frac), (1, frac)):
        a[whole + k] -= damp * w * 0.5
        a[whole + k + 1] -= damp * w * 0.5
    return signal.lfilter([1.0], a, x)


SYMPATHY = ("D2", "A2", "D3", "F3", "G3", "A3", "D4", "E4")  # 弾いていない弦（岸の琴は D ドリアに合わせてある）


def harp(freq: float, seconds: float, force: float, name: str, ring: float = 13.0, box: str = "viola",
         strings: tuple[str, ...] = SYMPATHY) -> np.ndarray:
    """腕に抱える琴の 1 音（モノラル）。低い弦ほど長く鳴る。force で明るさも変わる。box は胴、strings は弾いていない弦。"""
    gen = core.rng(f"harp:{name}:{freq:.1f}")
    n = core.samples(seconds)
    ring *= (core.hz("D3") / freq) ** 0.35
    place = gen.uniform(0.21, 0.33)
    # 弦は縦と横に揺れ、消える速さが違う。先に縦が消えて、細い余韻が残る
    x = _string(freq, n, gen, ring * 0.45, force, place, gen.normal(0, 0.8)) + 0.45 * _string(freq, n, gen, ring, force * 0.8, place, gen.normal(0.6, 0.8))
    x /= np.abs(x[:core.samples(0.5)]).max() + 1e-9
    finger = core.band(gen.standard_normal(n), 120, 900, 1) * np.exp(-np.arange(n) / core.SR / 0.012) * 0.10
    wood = signal.fftconvolve(x + finger, _box(box))[:n]
    y = 0.45 * x + 0.6 * wood
    others = np.zeros(n)
    for note in strings:
        f = core.hz(note)
        if abs(12 * np.log2(f / freq)) > 0.5:
            others += core.resonate(y, f, 0.9)
    y = y + 0.22 * core.band(others, 60, 2500, 1)
    return core.fade_edges(y / (np.abs(y).max() + 1e-9) * force, 0.0008, 0.4)


def stroke(freq: float, seconds: float, force: float, name: str, kind: str = "cello", players: int = 4, bright: float = 1500.0) -> np.ndarray:
    """短い弓の 1 打（刻み）。弦に食いつき、すぐ離れて胴だけが残る。"""
    n = core.samples(seconds + 0.25)
    t = np.arange(n) / core.SR
    out = np.zeros((n, 2))
    for i in range(players):
        gen = core.rng(f"stroke:{name}:{freq:.1f}:{i}")
        at = abs(gen.normal(0, 0.007))
        since = np.maximum(t - at, 0.0)
        env = (t >= at) * (1 - np.exp(-since / 0.012)) * np.exp(-since / (seconds * gen.uniform(0.38, 0.52)))
        cents = gen.normal(0, 5) + 14 * force * np.exp(-since / 0.03) + 3 * core.drift(gen, n, 20.0)
        raw = core.saw(freq * 2 ** (cents / 1200), gen.random())
        x = core.band(raw, None, bright * (0.45 + force) * gen.uniform(0.85, 1.15), 1) * env
        x += core.band(gen.standard_normal(n), 500, 3000, 1) * env * np.exp(-since / 0.03) * 0.16 * force
        out += core.pan(signal.fftconvolve(x, _box(kind))[:n], -0.3 + 0.6 * i / max(players - 1, 1))
    return core.fade_edges(core.band(out, 32, 5000, 1) / np.sqrt(players) * force, 0.001, 0.06)


def surf(name: str, size: float = 1.0, side: float = 0.0) -> tuple[np.ndarray, float]:
    """岸へ寄せる波 1 つ（約 11 秒）と、砕ける時刻。遠い海の胴鳴り → 砕ける → 石の間を引く。"""
    gen = core.rng("surf:" + name)
    crest, seconds = 3.4 + gen.uniform(-0.4, 0.5), 11.0
    n = core.samples(seconds)
    t = np.arange(n) / core.SR
    out = np.zeros((n, 2))

    def shape(rise: float, peak: float, fall: float) -> np.ndarray:
        x = t - peak
        return np.where(x < 0, np.exp(-(x / rise) ** 2), np.exp(-np.maximum(x, 0) / fall))
    layers = ((60, 260, 1.3, crest - 0.3, 1.1, -6.0), (220, 700, 0.75, crest, 1.0, -7.0), (600, 1700, 0.38, crest + 0.12, 1.25, -9.0),
              (1400, 3600, 0.45, crest + 0.7, 1.7, -15.0), (2600, 6500, 0.7, crest + 2.0, 1.6, -23.0))
    for low, high, rise, peak, fall, db in layers:
        lump = 1.0 + 0.35 * core.drift(gen, n, 3.0) + 0.2 * core.drift(gen, n, 14.0)
        env = shape(rise * gen.uniform(0.85, 1.2), peak + gen.normal(0, 0.12), fall * gen.uniform(0.85, 1.2)) * np.maximum(lump, 0.1)
        wide = np.stack([core.noise(gen, seconds, low, high), core.noise(gen, seconds, low, high)], axis=1)
        both = core.noise(gen, seconds, low, high)[:, None]
        move = np.clip(side + 0.35 * (t - crest) / 4.0, -0.8, 0.8)  # 砕けた所が岸に沿って動く
        tilt = np.stack([1 - 0.6 * np.maximum(move, 0), 1 - 0.6 * np.maximum(-move, 0)], axis=1)
        mixed = (0.75 * wide + 0.6 * both) * env[:, None] * tilt
        out += mixed / (np.sqrt((core.noise(gen, 1.0, low, high) ** 2).mean()) + 1e-9) * core.gain(db)
    return core.fade_edges(out * core.swell(seconds, 1.5, 3.0)[:, None] * 0.12 * size, 0.01, 0.2), crest


def swell_bed(name: str, seconds: float) -> np.ndarray:
    """波の間を埋める、沖のかすかな海鳴り。seconds でちょうど 1 回りし、継ぎ目が切れない。"""
    n = core.samples(seconds)
    gen, t = core.rng("bed:" + name), np.arange(n) / n
    out = np.zeros((n, 2))
    for low, high, turns, db in ((70, 240, 9, -36.0), (240, 800, 13, -44.0), (800, 2600, 17, -53.0)):
        swell = 0.75 + 0.25 * np.sin(2 * np.pi * (turns * t + gen.random())) * np.sin(2 * np.pi * (2 * t + gen.random()))
        x = space.loop_band(gen.standard_normal((n, 2)), low, high)
        out += x / np.sqrt((x ** 2).mean()) * swell[:, None] * core.gain(db)
    return out


def rim(name: str, force: float) -> np.ndarray:
    """太鼓の木の枠をばちで打つ、乾いた短い音。"""
    gen, n = core.rng("rim:" + name), core.samples(0.22)
    t = np.arange(n) / core.SR
    out = sum(level * np.sin(2 * np.pi * f * gen.uniform(0.98, 1.02) * t + gen.uniform(0, 1)) * np.exp(-6.908 * t / life)
              for f, level, life in ((410, 1.0, 0.11), (965, 0.6 + 0.3 * force, 0.07), (1630, 0.35 * force, 0.045), (2410, 0.2 * force, 0.03)))
    tap = core.band(gen.standard_normal(n), 500, 2800, 1) * np.exp(-t / 0.004) * 0.5
    return core.fade_edges((out * 0.6 + tap) * force, 0.0004, 0.04)


def hum_line(events: list[Event], name: str, count: int = 1, open_: float = 0.0, air: float = 0.05, leave: float = 0.0,
             attack: float = 1.0, release: float = 1.6, center: float = 0.0, width: float = 0.3) -> np.ndarray:
    """口を閉じた声の、ひと息。open_ 0〜1 で口が少し開く。leave 秒かけて、終わりは声が抜けて息だけになる。"""
    n = core.samples(events[-1][0] + events[-1][1] + release + 0.4)
    t, out = np.arange(n) / core.SR, np.zeros((n, 2))
    end = events[-1][0] + events[-1][1]
    voiced = np.clip((end - 0.3 * leave - t) / (0.7 * leave), 0.0, 1.0) if leave else np.ones(n)
    for i in range(count):
        gen = core.rng(f"hum:{name}:{i}:{events[0][0]:.3f}")
        pitch, starts = _path(events, n, gen, 0.075, 0.06 if count > 1 else 0.01)
        force = _force(events, starts, n, gen, attack * gen.uniform(0.8, 1.25), release, 0.62)
        cents = gen.normal(0, 7.0 if count > 1 else 1.0) + 7.0 * core.drift(gen, n, 1.4) + 3.0 * core.drift(gen, n, 9.0)
        cents = cents + _tremble(starts, n, gen, gen.uniform(4.5, 5.4), 13.0) - 45.0 * (1 - voiced)  # 息が尽きると下がる
        press = force * (1.0 + 0.10 * core.drift(gen, n, 3.0))
        raw = core.saw(2.0 ** ((pitch + cents / 100.0) / 12.0), gen.random())
        chest = core.band(raw, None, 420, 1)
        chest = chest * (1 - 0.5 * press) + core.band(raw, None, 900, 1) * 0.5 * press
        size = gen.uniform(0.94, 1.07)
        tone = ins._mouth(chest, "m", size) * (1 - open_) + ins._mouth(chest, "u", size) * open_ + 0.20 * core.band(chest, 90, 420, 1)
        wind = gen.standard_normal(n)
        wind = sum(core.resonate(wind, f * size, w) * g for f, w, g in ((420, 260, 1.0), (1050, 420, 0.55), (2100, 700, 0.30)))
        wind *= 1.0 + 0.25 * core.drift(gen, n, 6.0)
        x = tone * press * voiced ** 1.4 + wind * press ** 0.7 * (air + 0.20 * (1 - voiced) * voiced ** 0.2 + 0.10 * (1 - voiced))
        out += core.pan(core.band(x, 60, 5000, 1), center + (0.0 if count == 1 else width * (2 * i / (count - 1) - 1)))
    return core.fade_edges(out / np.sqrt(count), 0.004, 0.08)


def exhale(seconds: float, force: float, name: str) -> np.ndarray:
    """声にならない、長い吐く息（モノラル）。口がだんだん閉じ、音が暗くなる。"""
    gen, n = core.rng("exhale:" + name), core.samples(seconds)
    t, raw = np.arange(n) / seconds / core.SR, gen.standard_normal(core.samples(seconds))
    wide = sum(core.resonate(raw, f, w) * g for f, w, g in ((620, 300, 1.0), (1350, 480, 0.7), (2400, 800, 0.35)))
    shut = sum(core.resonate(raw, f, w) * g for f, w, g in ((330, 200, 1.1), (900, 380, 0.4)))
    env = np.minimum(t / 0.22, 1.0) ** 1.5 * (1 - t) ** 1.6 * (1 + 0.22 * core.drift(gen, n, 5.0))
    return core.fade_edges((wide * (1 - t) + shut * t) * env * force * 0.5, 0.01, 0.1)


def rubbed(freq: float, seconds: float, force: float, name: str) -> np.ndarray:
    """鐘の縁を木の棒でこすり続けた音。ゆっくり鳴り出し、こする手が回るたびに揺れ、離すと長く残る。"""
    gen, rest = core.rng(f"rub:{name}:{freq:.1f}"), 5.0
    n = core.samples(seconds + rest)
    t = np.arange(n) / core.SR
    grow = np.where(t < seconds, 1 - np.exp(-(t / (0.32 * seconds)) ** 1.6), 0.0)
    grow = np.where(t < seconds, grow, (1 - np.exp(-(1 / 0.32) ** 1.6)) * np.exp(-6.908 * (t - seconds) / 7.0))
    turn = 2 * np.pi * np.cumsum(gen.uniform(0.62, 0.85) * (1 + 0.15 * core.drift(gen, n, 0.5))) / core.SR
    hand = np.where(t < seconds, 1.0, np.exp(-(t - seconds) / 0.05))
    out = np.zeros((n, 2))
    for ratio, db, swing in ((1.0, 0.0, 0.16), (2.0, -17.0, 0.35), (2.662, -25.0, 0.4), (3.0, -27.0, 0.5), (5.43, -36.0, 0.6)):
        beat, first = gen.uniform(0.25, 0.6) * ratio ** 0.4, gen.uniform(0, 6.28)
        for side in (0, 1):
            wave = np.sin(2 * np.pi * freq * ratio * t + first) + 0.36 * np.sin(2 * np.pi * (freq * ratio + beat) * t + first + side * 1.3)
            out[:, side] += wave * core.gain(db) * grow ** (ratio ** 0.5) * (1 + swing * np.sin(turn + side * 1.6))
    grit = core.band(gen.standard_normal(n), 900, 2800, 1) * (0.6 + 0.4 * np.sin(turn + 0.8)) * hand * np.minimum(t / 0.6, 1.0)
    return core.fade_edges((out * 0.5 + core.stereo(grit) * 0.012) * force, 0.02, 1.2)


def stopped(cast: bell.Bell, force: float, take: str, hold: float = 0.10) -> np.ndarray:
    """手のひらで止めた小鐘の 1 打。hold 秒だけ鳴り、手が触れて、低い胴だけがわずかに残る。"""
    x = bell.ring(cast, 1.6, force, take)
    since = np.maximum(np.arange(len(x)) / core.SR - hold, 0.0)[:, None]
    body = core.band(x, None, core.hz(cast.note) * 1.5, 1)
    return core.fade_edges((x - body) * np.exp(-since / 0.045) + body * np.exp(-since / 0.17), 0.0005, 0.3)
