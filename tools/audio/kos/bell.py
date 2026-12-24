"""鐘: 不揃いな倍音・うなり・長い減衰を足し合わせる（この作品の中心の音色）。

本物の鐘に近い点:
- 倍音が整数倍でない。基音の 1 オクターブ下（ハム）、短 3 度（ティアス）を持つ。
- どの倍音も、わずかに高さの違う 2 つの組で、ゆっくりうなる（鋳物の歪み）。
- 高い倍音ほど早く消え、最後はハムだけが残る。
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from . import core

# 名前, 基音との比, 大きさ dB, 減衰の比（ハム = 1）
PARTIALS: list[tuple[str, float, float, float]] = [
    ("hum", 0.500, -5.0, 1.00),
    ("prime", 0.996, -4.0, 0.62),
    ("tierce", 1.189, -3.0, 0.55),
    ("quint", 1.506, -12.0, 0.34),
    ("nominal", 2.000, 0.0, 0.30),
    ("deciem", 2.514, -10.0, 0.20),
    ("undeciem", 2.662, -12.0, 0.18),
    ("duodeciem", 3.011, -4.0, 0.17),
    ("tredeciem", 3.360, -16.0, 0.13),
    ("octave2", 4.166, -6.0, 0.11),
    ("p11", 5.433, -9.0, 0.080),
    ("p12", 6.796, -12.0, 0.060),
    ("p13", 8.215, -15.0, 0.046),
    ("p14", 9.665, -18.0, 0.036),
    ("p15", 11.14, -21.0, 0.028),
    ("p16", 12.63, -24.0, 0.022),
]


@dataclass
class Bell:
    """1 つの鐘の性格。note は人が聞き取る高さ（打音）。"""

    name: str
    note: str | float
    ring: float  # ハムが 60 dB 下がるまでの秒
    beat: float = 0.6  # うなりの速さ Hz（基音の所）
    bright: float = 0.0  # ノミナルより上の倍音の持ち上げ dB/オクターブ（負で柔らかい）
    metal: float = -14.0  # 打った瞬間の金属音 dB
    thud: float = -18.0  # 打った瞬間の鈍い音 dB
    crack: float = 0.0  # 0 = 割れなし、1 = ひどく割れている
    rough: float = 0.004  # 倍音の比のばらつき（鋳造のむら）
    drone: tuple[float, float] | None = None  # (Hz, dB) どこを打っても鳴る胴の音
    levels: dict[str, float] = field(default_factory=dict)  # 倍音ごとの直し dB


def _partial(freq: float, amp: float, ring: float, beat: float, gen, n: int, rise: float) -> np.ndarray:
    """高さの違う 2 つの組。左右で強さを変え、うなりが左右に揺れるようにする。"""
    t = np.arange(n) / core.SR
    env = amp * np.exp(-6.908 * t / ring) * (1.0 - np.exp(-t / rise))
    p1 = gen.uniform(0, 2 * np.pi)
    a = np.sin(2 * np.pi * freq * t + p1)
    # 打った瞬間は 2 つがそろっていて、そこから離れていく。弱い方は 3〜5 割（うなりは 5〜9 dB）
    b = np.sin(2 * np.pi * (freq + beat * gen.choice([-1, 1])) * t + p1 + gen.uniform(-0.7, 0.7))
    weak = gen.uniform(0.28, 0.48, 2)
    left = (a + weak[0] * b) / (1 + weak[0])
    right = (a + weak[1] * b) / (1 + weak[1])
    return np.stack([left, right], axis=1) * env[:, None]


def ring(bell: Bell, seconds: float, force: float = 1.0, take: str = "") -> np.ndarray:
    """1 打。force（0.2〜1.2）は打つ強さで、弱いほど柔らかい。take を変えると別の打ち方になる。"""
    casting = core.rng("cast:" + bell.name)  # 鐘そのもの。何度打っても同じ
    hand = core.rng(f"hand:{bell.name}:{take}")  # 1 打ごとの違い
    base = core.hz(bell.note)
    n = core.samples(seconds)
    out = np.zeros((n, 2))
    for name, ratio, level, life in PARTIALS:
        freq = base * ratio * (1.0 + bell.rough * casting.uniform(-1, 1) * (0.3 if name in ("hum", "nominal") else 1.0))
        wobble = bell.beat * casting.uniform(0.6, 1.6) * max(1.0, ratio) ** 0.5
        if freq > core.SR * 0.45:
            continue
        octave = np.log2(max(ratio, 0.5) / 2.0)
        level += bell.bright * max(octave, 0.0) + bell.levels.get(name, 0.0)
        level += 7.0 * np.log2(max(force, 0.05)) * max(octave + 0.6, 0.0)
        level += hand.uniform(-1.2, 1.2)
        ring_s = bell.ring * life
        if bell.crack:
            ring_s *= 1.0 - 0.72 * bell.crack
            wobble += bell.crack * casting.uniform(6.0, 26.0) * max(1.0, ratio) ** 0.3
        # 低い倍音は、胴がゆれ始めるまで少し遅れてふくらむ
        rise = 0.0006 + 0.9 / freq * (6.0 if name == "hum" else 1.5)
        out += _partial(freq, core.gain(level), max(ring_s, 0.03), wobble, casting, n, rise)
    out += _strike(bell, base, n, force, hand)
    if bell.drone:
        freq, level = bell.drone
        out += _partial(freq, core.gain(level), bell.ring * 1.1, bell.beat * 0.55, casting, n, 0.05)
    if bell.crack:
        out += _buzz(out, bell.crack, hand)
    return out * force ** 0.7


def _strike(bell: Bell, base: float, n: int, force: float, gen) -> np.ndarray:
    """打った瞬間: 散らばった高い響き（0.02〜0.35 秒）と、撞木の鈍い音。"""
    m = min(n, core.samples(0.6))
    t = np.arange(m) / core.SR
    out = np.zeros((m, 2))
    top = min(9500.0, base * 34)
    low = min(base * 5, top * 0.4)
    for freq in np.exp(gen.uniform(np.log(low), np.log(top), 46)):
        life = 0.02 + 0.33 * gen.random() * (low / freq) ** 0.6
        wave = np.sin(2 * np.pi * freq * t + gen.uniform(0, 6.28)) * np.exp(-6.908 * t / life)
        out += core.pan(wave * (low / freq) ** 0.4, gen.uniform(-0.6, 0.6)) / 7.0
    out *= core.gain(bell.metal) * force ** 1.5
    thud = gen.standard_normal(m) * np.exp(-t / 0.012)
    thud = core.band(thud, 60, max(500.0, base * 3))
    thud /= np.abs(thud).max() + 1e-9
    out += core.stereo(thud) * core.gain(bell.thud)
    full = np.zeros((n, 2))
    full[:m] = out
    return full


def _buzz(x: np.ndarray, crack: float, gen) -> np.ndarray:
    """割れ目の両側が触れ合うびびり。鳴りが弱まるにつれて、少しずつ途切れて消える。"""
    peak = np.abs(x).max() + 1e-9
    force = np.abs(x).max(axis=1)
    hop = core.samples(0.004)
    steps = np.maximum.reduceat(force, np.arange(0, len(force), hop)) / peak
    env = np.interp(np.arange(len(x)), np.arange(len(steps)) * hop, np.convolve(steps, np.ones(5) / 5, "same"))
    y = x / peak / (env + 0.02)[:, None]  # 大きさをそろえてから、波の山だけを取り出す
    touch = np.maximum(y - 0.45, 0.0) - 0.6 * np.maximum(-y - 0.55, 0.0)
    chatter = np.maximum(0.0, 1.0 + 0.8 * core.drift(gen, len(x), 60.0))
    grit = core.band(touch * (chatter * (1.0 + 0.5 * gen.standard_normal(len(x))))[:, None], 1800, 9000)
    return grit * (env ** 1.8)[:, None] * peak * 0.9 * crack


# ── この作品の鐘（audio.md 1 章と 2 章） ─────────────────────────────
MOTIF = ("D3", "F3", "Eb3", "Bb2")  # 大鐘の 4 音


def great(note: str = "D3") -> Bell:
    """大鐘オルム。撞き座 4 つで 4 音が出て、胴の低い D はどこを打っても鳴る。"""
    return Bell("orm:" + note, note, ring=22.0, beat=0.42, bright=-0.5, metal=-9.0, thud=-2.0,
                rough=0.005, drone=(core.hz("D2"), -13.0), levels={"hum": -5.0, "prime": -1.5})


def chest() -> Bell:
    """主人公の胸の割れた小鐘。"""
    return Bell("chest", "D5", ring=3.4, beat=2.2, bright=-1.0, metal=-17.0, thud=-26.0, crack=0.55,
                rough=0.012, levels={"hum": -9.0, "quint": 3.0, "prime": -3.0, "tierce": -3.0})


def parry(note: str = "D4") -> Bell:
    """受け流しの鐘。すぐ鳴り、明るく、戦いの邪魔をせずに消える。"""
    return Bell("parry:" + note, note, ring=5.2, beat=1.3, bright=3.0, metal=3.0, thud=-8.0,
                rough=0.004, levels={"hum": -9.0, "prime": -4.0, "tierce": -4.0})
