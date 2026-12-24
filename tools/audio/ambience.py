"""環境音（audio.md 5 章）: 風と水の輪と、時々鳴る音。AUD-4 は岸（shore）と遠い鐘。

    .venv/Scripts/python.exe tools/audio/ambience.py            … 全部
    .venv/Scripts/python.exe tools/audio/ambience.py amb_rope   … 名指しした時々鳴る音だけ（作業中）

風 47 秒・水 61 秒。長さが違うので、重なり方が同じになるのは 47 分に 1 回。
時々鳴る音は、ゲームが 9〜110 秒おきに、主人公の 8〜20 m 先へばらばらに置く。輪の中には、耳に残る 1 回きりの音を入れない。
"""

from __future__ import annotations

import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from kos import bell, core, export, foley as fo, measure, players, sheet, space, tune  # noqa: E402
from kos.sheet import Recipe  # noqa: E402

OUT = tune.ROOT / "docs/screenshots/aud4"
BEDS = tune.ROOT / "assets/audio/ambience"
WIND, WATER = 47.0, 61.0


def tide(name: str, n: int, turns: tuple[int, ...]) -> np.ndarray:
    """0〜1 をゆっくり動く強さ。turns は 1 周で揺れる回数（整数なので、頭と尻がつながる）。"""
    gen, t = core.rng("tide:" + name), np.arange(n) / n
    x = sum(np.sin(2 * np.pi * (k * t + gen.random())) / (i + 1) ** 0.5 for i, k in enumerate(turns))
    return np.clip(0.5 + x / (2.2 * sum(1 / (i + 1) for i in range(len(turns))) ** 0.5), 0.0, 1.0)


def hiss(name: str, n: int, low: float, high: float, wide: float) -> np.ndarray:
    """輪になる雑音。wide 0 で左右が同じ、1 で別々。"""
    gen = core.rng("hiss:" + name)
    both, sides = gen.standard_normal((n, 1)), gen.standard_normal((n, 2))
    x = space.loop_band(both * (1 - wide) ** 0.5 + sides * wide ** 0.5, low, high)
    return x / np.sqrt((x ** 2).mean())


# ── 岸 ────────────────────────────────────────────
def shore_wind() -> np.ndarray:
    """海から当たる風。低い押しが続き、時々強まって、崖の縁で細く鳴る。"""
    n = core.samples(WIND)
    gust = tide("岸の突風", n, (3, 5, 8)) ** 1.6
    out = np.zeros((n, 2))
    for name, low, high, wide, db, floor, turns in (
            ("底", 70, 190, 0.35, 0.0, 0.45, (2, 7)), ("胴", 180, 420, 0.6, -3.0, 0.30, (3, 7, 11)),
            ("面", 400, 900, 0.8, -9.0, 0.16, (5, 9, 13)), ("先", 900, 2200, 0.95, -20.0, 0.06, (7, 11, 17))):
        level = floor + (1 - floor) * (0.65 * gust + 0.35 * tide("岸の" + name, n, turns))
        out += hiss("岸の風" + name, n, low, high, wide) * (level * core.gain(db))[:, None]
    # 崖の割れ目の鳴り: 高さが風の強さに付いて動く、幅の狭い雑音。はっきりした音程にはしない
    for side, center, turns in ((-0.6, 330.0, (4, 9)), (0.7, 470.0, (3, 10))):
        gen, move = core.rng(f"割れ目{center}"), tide(f"割れ目{center}", n, turns)
        phase = 2 * np.pi * np.cumsum(center * 2 ** ((gust - 0.5) * 0.5 + (move - 0.5) * 0.25)) / core.SR
        phase += 2 * np.pi * (np.ceil(phase[-1] / 2 / np.pi) - phase[-1] / 2 / np.pi) * np.arange(1, n + 1) / n  # 1 周で整数回にして継ぎ目を合わせる
        slow = [space.loop_band(gen.standard_normal(n), 1.0, 26.0) for _ in range(2)]
        thin = sum(a / a.std() * f(phase) for a, f in zip(slow, (np.sin, np.cos)))
        out += core.pan(thin * (gust * move) ** 1.5 * core.gain(-13.0), side)
    return out


WAVES = (  # 砕ける時刻 秒, 大きさ, 左右。6〜9 秒の間で、同じ間も同じ大きさも続けない
    (2.6, 0.80, -0.3), (9.3, 0.55, 0.4), (17.6, 0.88, 0.1), (24.0, 0.62, -0.5), (31.8, 0.86, 0.3),
    (40.5, 0.50, -0.1), (47.1, 0.84, -0.4), (54.4, 0.68, 0.5))


def shore_water() -> np.ndarray:
    """寄せて返す波と、沖の海鳴り、桟橋の下で水が杭をなめる音。"""
    n = core.samples(WATER)
    page = core.Canvas(WATER, loop=True)
    for i, (at, size, side) in enumerate(WAVES):
        wave, crest = players.surf(f"岸{i}", size, side)
        page.add(wave, at - crest + WATER)
    gen = core.rng("岸のなめる水")
    lap = 0.0
    for i in range(26):  # 杭に当たる小さな水。輪の中で目立たないよう、小さく数を多く
        lap += gen.uniform(1.4, 3.2)
        if lap > WATER:
            break
        piece = fo.unit(core.band(fo.drops(f"岸{i}", 0.9, 14, 260, 900, 0.4), None, 1500, 1))
        page.add(core.fade_edges(piece, 0.02, 0.3), lap, -48.0 + gen.uniform(-5, 2), float(gen.uniform(-0.8, 0.8)))
    far = players.swell_bed("岸の沖", WATER) * core.gain(3.0)
    return space.reverb(page.data + far, "shore", -12.0, loop=True)


BED = {"shore_wind": (shore_wind, -33.0), "shore_water": (shore_water, -32.0)}


# ── 時々鳴る音 ─────────────────────────────────────────
def outside(x: np.ndarray, room: str, wet: float) -> np.ndarray:
    return space.reverb(x, room, wet).mean(axis=1)


def far_bell(take: int, sec: float) -> fo.Stack:
    """打ち直した鐘が、水の向こうで鳴る。a・b・c = D・F・E♭。大鐘だけの胴の音（D2）は入れない。"""
    note = ("D3", "F3", "Eb3")[take]
    cast = replace(bell.great(note), name="toll:" + note, ring=15.0, drone=None, metal=-24.0, thud=-14.0, bright=-3.0)
    x = core.band(bell.ring(cast, sec, 0.55, "far"), None, 1200, 2)  # 高い音は遠さで消える
    wet = space.reverb(x, space.Room(4.2, 3.2, 0.8, 0.09, 6), 1.0, -3.0).mean(axis=1)
    s = fo.Stack(sec)
    s.add("鐘", wet[:core.samples(sec)], 0.0, 0)
    return s


def creak_wood(take: int, sec: float) -> fo.Stack:
    """つながれた舟が揺れ、板がゆっくりねじれる。"""
    rate, bend, k, back = ((21, 1.5, 1.0, 0.95), (15, 0.7, 0.86, 0.0), (28, 1.25, 1.12, 0.80), (18, 1.9, 0.94, 1.05))[take]
    s = fo.Stack(sec)
    bodies = (118 * k, 236 * k, 385 * k)
    long = 0.85 if back else 1.35
    x = core.band(fo.creak(f"舟{take}", long, rate, bodies, 0.30, bend, 0.16), None, 750, 2) * core.swell(long, 0.25, 0.45)
    s.add("板", outside(x, "shore", -9.0), 0.03, 0)
    if back:  # 揺れ戻し
        y = core.band(fo.creak(f"舟戻り{take}", 0.5, rate * 0.7, bodies, 0.35, 0.7, 0.16), None, 750, 2) * core.swell(0.5, 0.10, 0.35)
        s.add("戻り", outside(y, "shore", -9.0), back, -7)
    s.add("水", core.band(fo.drops(f"舟{take}", 1.0, 9, 240, 700, 0.5), None, 1100, 1), 0.35, -17)
    return s


def rope(take: int, sec: float) -> fo.Stack:
    """もやい綱が張って、金具が 1 回触れる。"""
    k, rate, ting = ((1.0, 46, 0.62), (0.84, 36, 0.78), (1.15, 58, 0.70))[take]
    s = fo.Stack(sec)
    x = core.band(fo.creak(f"綱{take}", 0.7, rate, (340 * k, 760 * k, 1500 * k), 0.4, 1.8, 0.20), None, 2400, 1) * core.swell(0.7, 0.18, 0.35)
    fibres = core.band(core.rng(f"綱{take}").standard_normal(core.samples(0.7)), 500, 2200, 1) * core.swell(0.7, 0.3, 0.35)
    s.add("綱", outside(x, "shore", -10.0), 0.02, 0)
    s.add("繊維", fibres, 0.02, -19)
    s.add("金具", outside(fo.clank(f"綱{take}", 720 * k, 0.16, 5, 0.35), "shore", -9.0), ting, -11)
    return s


SHOTS = {"amb_far_bell": Recipe(far_bell, tail=3.5, pitch=0.0, press=1.0), "amb_creak_wood": Recipe(creak_wood, 0.2), "amb_rope": Recipe(rope, 0.15)}
PICTURES = {"far_bell": ["amb_far_bell_a", "amb_far_bell_b", "amb_far_bell_c"],
            "shots": ["amb_creak_wood_a", "amb_creak_wood_b", "amb_creak_wood_c", "amb_creak_wood_d", "amb_rope_a", "amb_rope_b", "amb_rope_c"]}


def make_bed(name: str) -> None:
    build, lufs = BED[name]
    export.write_ogg(BEDS / f"{name}.ogg", export.level_loud(tune.clear_cues(build()), lufs, -6.0))


def beds() -> bool:
    """風と水を作り直す。40 秒ほどかかる。"""
    with ProcessPoolExecutor(4) as pool:
        list(pool.map(make_bed, BED))
        paths = [BEDS / f"{name}.ogg" for name in BED]
        back = {name: tune.measured(path) for name, path in zip(BED, paths)}
        facts = list(pool.map(tune.describe, back, back.values()))
        good, text = export.check(paths, "ambient", "--min-peak-db", "-40")
        pool.submit(measure.picture, [(name, x, 9000.0) for name, x in back.items()], OUT / "beds.png").result()
    level = {name: export.loudness(x) for name, x in back.items()}
    good &= all(abs(level[name] - goal) <= 1.0 for name, (_b, goal) in BED.items())
    tune.save_row("shore", {"wind": "shore_wind", "water": "shore_water", "far_bell": True,
                            "shots": [["amb_creak_wood", 9, 20], ["amb_rope", 15, 30]]}, "ambience")
    lines = ["# 環境音の輪（tools/audio/ambience.py が書く）", "", tune.HEAD, *facts, "", "```", text, "```", ""]
    (OUT / "beds.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))
    return good


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    OUT.mkdir(parents=True, exist_ok=True)
    only = sys.argv[1:]
    good = only != [] or beds()
    raise SystemExit(sheet.run("AUD-4", SHOTS, OUT, list(SHOTS), PICTURES, only) or (0 if good else 1))
