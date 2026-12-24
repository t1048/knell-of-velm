"""時々鳴る環境の音 6 ID と、沈み街の物の音 3 ID（audio.md 5.2・4.3、行 AUD-5b）。書き出しは ambience_places.py が行う。

時々鳴る音は Ambience のバスで鳴り、部屋の響き（Room）を通らない。だから響きをファイルの中に入れる。
街の物の音は Room を通るので、乾いたまま渡す。どれも、敵の気配や合図より丸く、遠くに聞こえるようにする。
"""

from __future__ import annotations

import numpy as np

from ambience import outside
from kos import bell, core, foley as fo, instruments as ins, tune
from kos.sheet import Recipe
from sfx_body import plank


def soft(x: np.ndarray, top: float) -> np.ndarray:
    return core.band(x, None, top, 1)


# ── 時々鳴る音 ─────────────────────────────────────────
def shutter(take: int, sec: float) -> fo.Stack:
    """外れかけた雨戸が風に押され、壁に 2 回当たる。2 回目は弱い。"""
    k, gap, back = ((1.0, 0.33, -6), (0.86, 0.41, -4), (1.13, 0.26, -8))[take]
    s = fo.Stack(sec)
    for i, (at, db) in enumerate(((0.05, 0), (0.05 + gap, back))):
        hit = fo.Stack(0.45)
        hit.add("板", plank(f"雨戸{take}{i}", 1.25 * k, 0.050), 0.0, 0)
        hit.add("枠", fo.thump(f"雨戸{take}{i}", 128 * k, 0.04, 1.4, 1.0, 1.5), 0.0, -10)
        hit.add("板", plank(f"雨戸端{take}{i}", 1.75 * k, 0.03), 0.021 + 0.008 * take, -8)
        hit.add("金具", soft(fo.clank(f"雨戸{take}{i}", 640 * k, 0.09, 4, 0.3), 1800), 0.012, -19)
        s.add("当たり", outside(soft(hit.data, 2300), "town", -8.0), at, db)
    hinge = soft(fo.creak(f"雨戸{take}", gap, 26 * k, (260 * k, 540 * k, 900 * k), 0.4, 0.6, 0.14), 1300) * core.swell(gap, 0.08, 0.12)
    s.add("蝶番", hinge, 0.09, -17)
    return s


def drip(take: int, sec: float) -> fo.Stack:
    """水滴が 1 つ落ちる。水に閉じこめられた空気が縮みながら鳴る。2 つ目の小さな泡が、間をずらして付く。"""
    f, climb, life, second = ((620, 7, 0.026, 0.0), (830, 9, 0.021, 0.062), (490, 5, 0.032, 0.047), (1010, 8, 0.017, 0.0), (710, 11, 0.023, 0.085))[take]
    gen = core.rng(f"滴{take}")
    s = fo.Stack(sec)
    t = core.time(0.20)

    def bubble(freq: float, last: float) -> np.ndarray:
        shake = 1 + 0.012 * core.drift(gen, len(t), 90.0)  # 水面の揺れ。まっすぐ上がると電子音になる
        turn = 2 * np.pi * np.cumsum(freq * (1 + climb * t) * shake) / core.SR
        x = np.sin(turn) + 0.22 * np.sin(1.52 * turn + 0.7) + 0.35 * fo.unit(core.resonate(gen.standard_normal(len(t)), freq * 1.1, freq * 0.4))
        return x * np.exp(-t / last) * (1 - np.exp(-t / 0.0016))
    drop = fo.Stack(0.30)
    drop.add("泡", bubble(f, life), 0.004, 0)
    drop.add("触れる", soft(fo.knock(f"滴{take}", 500, 2200, 0.0025), 2400), 0.0, -15)
    if second:
        drop.add("泡", bubble(f * gen.uniform(1.25, 1.5), life * 0.7), second, -9)
    s.add("滴と返り", outside(soft(drop.data, 2800), "crypt", -7.0), 0.01, 0)
    return s


def salt(take: int, sec: float) -> fo.Stack:
    """塩の壁が 1 か所割れ、粒が床へ落ちて静まる。きしませない（きしみは槍兵の気配）。"""
    freq, fall, count = ((620, 0.10, 26), (480, 0.16, 34), (790, 0.07, 18), (550, 0.20, 24))[take]
    s = fo.Stack(sec)
    crack = fo.Stack(0.3)
    crack.add("割れ", soft(fo.snap(f"塩壁{take}", freq, 0.16, 5), 2600), 0.0, 0)
    crack.add("塊", fo.thump(f"塩壁{take}", 170, 0.03, 1.3, 1.0, 1.2), 0.012, -8)
    s.add("割れと返り", outside(crack.data, "crypt", -6.0), 0.01, 0)
    grains = soft(fo.crumble(f"塩壁{take}", 0.50, count, 900, 3600, 0.30, 1.8), 4200)
    s.add("粒", outside(grains, "crypt", -7.0), fall, -10)
    return s


def moan(take: int, sec: float) -> fo.Stack:
    """遠い声 2 人の「u」。同じ高さのあたりで、少しだけ下がる。音程の段も子音も作らないので、歌にも言葉にもならない。"""
    low, apart, fall, late = ((151.0, 1.07, 0.5, 0.35), (133.0, 1.09, 0.7, 0.20), (168.0, 0.94, 0.4, 0.50))[take]
    s = fo.Stack(sec)
    both = np.zeros((core.samples(2.9), 2))
    for i, (freq, at, size, side) in enumerate(((low, 0.0, 1.08, -0.3), (low * apart, late, 0.97, 0.35))):
        gen, long = core.rng(f"遠い声{take}{i}"), 2.3 - 0.25 * i
        n = core.samples(long)
        t = np.arange(n) / n
        cents = -100 * fall * t ** 1.4 + 11 * core.drift(gen, n, 1.6) + 5 * core.drift(gen, n, 7.0)
        source = soft(core.saw(freq * 2 ** (cents / 1200), gen.random()), 480) * (1 + 0.12 * core.drift(gen, n, 6.0))
        source = source + core.band(gen.standard_normal(n), 250, 1400, 1) * 0.10  # 漏れる息
        x = ins._mouth(source, "u", size) * core.swell(long, 0.85, 1.15)
        start = core.samples(at)
        both[start:start + n] += core.pan(x, side)[:len(both) - start]
    s.add("声", outside(soft(both, 900), "tower", 2.0), 0.0, 0)
    return s


def gear(take: int, sec: float) -> fo.Stack:
    """大きな歯車が 1 つだけ噛む。歯が乗り上げ、落ち、軸が長くきしんで止まる。"""
    k, drop, rate = ((1.0, 0.17, 13), (0.9, 0.23, 10), (1.1, 0.14, 16))[take]
    s = fo.Stack(sec)
    tooth = fo.Stack(0.9)
    tooth.add("乗り上げ", plank(f"歯{take}", 0.42 * k, 0.06), 0.0, -7)
    tooth.add("落ちる", fo.thump(f"歯{take}", 58 * k, 0.12, 1.5, 0.9, 2.2), drop, 0)
    tooth.add("落ちる", plank(f"歯落ち{take}", 0.36 * k, 0.08), drop, -4)
    tooth.add("鉄の軸", soft(fo.clank(f"歯{take}", 205 * k, 0.45, 5, 0.3), 1100), drop + 0.004, -13)
    s.add("歯", outside(tooth.data, "tower", -6.0), 0.02, 0)
    long = 1.45
    axle = soft(fo.creak(f"軸{take}", long, rate, (96 * k, 188 * k, 330 * k, 540 * k), 0.28, 0.45, 0.15), 800) * core.swell(long, 0.25, 0.7)
    s.add("軸", outside(axle, "tower", -8.0), drop + 0.12, -8)
    return s


def creak_iron(take: int, sec: float) -> fo.Stack:
    """太い鎖が風で揺れ、輪が 1 つずつ乗り換わる。"""
    k, rate, links = ((1.0, 17, (0.22, 0.61, 1.02)), (0.84, 13, (0.35, 0.92)), (1.14, 21, (0.15, 0.43, 0.88, 1.13)))[take]
    gen = core.rng(f"鎖{take}")
    s = fo.Stack(sec)
    x = soft(fo.creak(f"鎖{take}", 1.25, rate, (172 * k, 395 * k, 810 * k), 0.32, 1.35 if take != 1 else 0.7, 0.07), 1200)
    s.add("擦れ", outside(x * core.swell(1.25, 0.30, 0.45), "tower", -8.0), 0.02, 0)
    for i, at in enumerate(links):
        ring = soft(fo.clank(f"鎖{take}{i}", 265 * k * gen.uniform(0.92, 1.1), 0.30, 6, 0.4), 1700)
        s.add("輪", outside(ring, "tower", -8.0), at, -4 + gen.uniform(-5, 0))
    return s


# ── 沈み街の物 ─────────────────────────────────────────
def forge(take: int, sec: float) -> fo.Stack:
    """トルクの槌。大きく 1 打、0.30 秒後に金床で軽く跳ねる（動き work の 0.60 秒と 0.90 秒）。"""
    k = (1.0, 0.975, 1.02)[take]
    s = fo.Stack(sec)
    for i, (at, db, life) in enumerate(((0.0, 0, 0.42), (0.30, -9, 0.34))):
        ring = fo.clank(f"金床{take}{i}", 1900 * k, life, 4, 0.35, 0.65, (1.0, 1.632, 0.41, 2.31))
        s.add("金床", soft(ring, 4200), at, db)
        s.add("打", fo.thump(f"槌{take}{i}", 150 * k, 0.045, 1.3, 1.0, 1.8), at, db - 2)
        s.add("打", fo.knock(f"槌{take}{i}", 380, 1900, 0.004), at, db - 5)
    return s


def clock(take: int, sec: float) -> fo.Stack:
    """木の歯車が 1 歯進む。c は歯がしぶって、少し遅れて落ちる。間の伸び縮みは、置く側が作る。"""
    k, slip = ((1.0, 0.030), (0.84, 0.036), (0.92, 0.088))[take]
    s = fo.Stack(sec)
    s.add("爪", fo.knock(f"時計{take}", 600 * k, 2100 * k, 0.0022), 0.0, -7)
    s.add("歯", plank(f"時計{take}", 2.1 * k, 0.016), slip, 0)
    s.add("箱", fo.thump(f"時計{take}", 215 * k, 0.022, 1.2, 0.6, 1.1), slip, -5)
    if take == 2:
        s.add("しぶり", soft(fo.creak("時計", 0.08, 95, (480, 930), 0.3, 0.8, 0.14), 1500), 0.006, -13)
    return s


def shrine(take: int, sec: float) -> fo.Stack:
    """軒の小鐘が風で触れ合う。打たずに触れるだけなので、金属の頭が無く、ふくらんで鳴る。

    受け流しの鐘（D4〜F4 で頭が鋭い）と、合図の 3〜5 kHz を避けるため、上の倍音を引く。
    """
    touches = ((("D6", 0.02, 0.6), ("A6", 0.37, 0.35)), (("F6", 0.02, 0.5), ("D6", 0.52, 0.45), ("F6", 0.93, 0.25)),
               (("A6", 0.02, 0.4), ("F6", 0.16, 0.5)), (("D6", 0.02, 0.35), ("F6", 0.29, 0.55), ("A6", 0.74, 0.3)))[take]
    s = fo.Stack(sec)
    for i, (note, at, force) in enumerate(touches):
        cast = bell.Bell("shrine:" + note, note, ring=3.0, beat=0.9, bright=-9.0, metal=-60.0, thud=-60.0, rough=0.002,
                         levels={"hum": -4.0, "prime": 2.0, "tierce": -5.0, "nominal": -13.0 if note == "A6" else -9.0, "duodeciem": -12.0})
        x = bell.ring(cast, sec - at, 0.5, f"{take}{i}")
        x = tune.dip(x, 3000, 5000, -8.0) * (1 - np.exp(-np.arange(len(x)) / core.SR / 0.006))[:, None]
        s.add("小鐘", x, at, 20 * np.log10(force / 0.6))
    s.add("風", core.band(core.rng(f"軒{take}").standard_normal(core.samples(1.4)), 350, 1100, 1) * core.swell(1.4, 0.5, 0.8), 0.0, -27)
    return s


RECIPES = {
    "amb_shutter": Recipe(shutter, 0.25), "amb_drip": Recipe(drip, 0.30, press=1.0), "amb_salt": Recipe(salt, 0.30, press=8.0),
    "amb_moan": Recipe(moan, 1.0, pitch=0.02, press=1.0), "amb_gear": Recipe(gear, 0.6), "amb_creak_iron": Recipe(creak_iron, 0.5),
    "forge_hammer": Recipe(forge, 0.25, pitch=0.02), "clock_tick": Recipe(clock, 0.08, pitch=0.02), "shrine_bells": Recipe(shrine, 0.6, pitch=0.0, press=1.0)}
