"""環境音（audio.md 5 章）: 沈み街・墓所・大鐘楼・境の通路の風と水の輪と、行 AUD-5b の短い音。岸は ambience.py。

    .venv/Scripts/python.exe tools/audio/ambience_places.py               … 全部
    .venv/Scripts/python.exe tools/audio/ambience_places.py town_wind amb_drip … 名指しした輪と短い音だけ（作業中。データは書かない）
    .venv/Scripts/python.exe tools/audio/ambience_places.py --mix         … 試聴用（曲と環境音を重ねた 60 秒）だけ

場所の違いは、風の通り道で作る。街 = 路地の細い鳴り、墓所 = 動かない空気、鐘楼 = 高い所の太い風、通路 = 管の鳴り。
"""

from __future__ import annotations

import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

os.environ.setdefault("KOV_AUDIO_WORKERS", "3")  # ほかの人が Godot で重さを測る横で走らせる

import numpy as np  # noqa: E402
import soundfile as sf  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
from ambience import BEDS, WATER, WIND, hiss, tide  # noqa: E402
from kos import core, export, foley as fo, measure, players, sheet, space, tune  # noqa: E402
from sfx_town import RECIPES  # noqa: E402

OUT = tune.ROOT / "docs/screenshots/aud5b"
Layer = tuple[str, float, float, float, float, float, tuple[int, ...]]  # 名前, 下 Hz, 上 Hz, 左右の広さ, dB, 弱い時の強さ, 1 周の揺れの数


# ── 部品 ───────────────────────────────────────────
def blow(place: str, seconds: float, gust: np.ndarray, layers: tuple[Layer, ...], follow: float = 0.65) -> np.ndarray:
    """帯ごとの風を重ねる。follow は、突風にそろって動く割合。残りは帯ごとに勝手に揺れる。"""
    n = core.samples(seconds)
    out = np.zeros((n, 2))
    for name, low, high, wide, db, floor, turns in layers:
        level = floor + (1 - floor) * (follow * gust + (1 - follow) * tide(place + name, n, turns))
        out += hiss(place + "の風" + name, n, low, high, wide) * (level * core.gain(db))[:, None]
    return out


def around(phase: np.ndarray) -> np.ndarray:
    """1 周で整数回になるよう、高さをわずかに直す。継ぎ目が切れない。"""
    n = len(phase)
    return phase + 2 * np.pi * (np.round(phase[-1] / 2 / np.pi) - phase[-1] / 2 / np.pi) * np.arange(1, n + 1) / n


def howl(name: str, gust: np.ndarray, center: float, bend: float, width: float, side: float, db: float, turns: tuple[int, ...],
         power: float = 1.5) -> np.ndarray:
    """すき間や管の鳴り: 幅 width Hz ほどの狭い雑音。高さは風の強さに付いて bend オクターブ動く。澄んだ音程にはしない。"""
    n, gen = len(gust), core.rng("鳴り:" + name)
    move = tide("鳴り" + name, n, turns)
    phase = around(2 * np.pi * np.cumsum(center * 2 ** ((gust - 0.5) * bend + (move - 0.5) * bend * 0.5)) / core.SR)
    slow = [space.loop_band(gen.standard_normal(n), 0.8, width) for _ in range(2)]
    thin = sum(a / a.std() * f(phase) for a, f in zip(slow, (np.sin, np.cos)))
    return core.pan(thin * (0.15 + 0.85 * gust * move) ** power * core.gain(db), side)


def bubbles(name: str, seconds: float, rate: float, low: float, high: float, life: float, flow: np.ndarray | None = None) -> np.ndarray:
    """流れの中の泡。1 粒ごとに高さ・大きさ・左右・時刻がばらばらで、輪になる。flow 0〜1 は、時刻ごとの多さ。"""
    gen, page = core.rng("泡:" + name), core.Canvas(seconds, loop=True)
    for at in np.sort(gen.random(int(rate * seconds))) * seconds:
        if flow is not None and gen.random() > flow[min(core.samples(at), page.n - 1)]:
            continue
        f = np.exp(gen.uniform(np.log(low), np.log(high)))
        last = life * gen.uniform(0.6, 1.5) * (500.0 / f) ** 0.4
        t = core.time(last * 7)
        wave = np.sin(2 * np.pi * np.cumsum(f * (1 + gen.uniform(2, 9) * t)) / core.SR) * np.exp(-t / last) * (1 - np.exp(-t / 0.002))
        page.add(wave, at, core.to_db(min(gen.pareto(2.6) * 0.35 + 0.2, 1.0)), float(gen.uniform(-0.85, 0.85)))
    return level(page.data)


def level(x: np.ndarray, db: float = 0.0) -> np.ndarray:
    """層どうしの釣り合いを dB で決められるよう、平均の強さをそろえる。"""
    return x / (np.sqrt((x ** 2).mean()) + 1e-12) * core.gain(db)


def scattered(name: str, seconds: float, least: float, most: float) -> list[tuple[float, float, float]]:
    """(時刻, 大きさ dB, 左右)。間も大きさもそろえず、周期を作らない。"""
    gen, at, out = core.rng("ばらまき:" + name), 0.4, []
    while at < seconds - least * 0.5:
        out.append((at, float(gen.uniform(-9, 0)), float(gen.uniform(-0.8, 0.8))))
        at += float(gen.uniform(least, most))
    return out


# ── 沈み街 ──────────────────────────────────────────
def town_wind() -> np.ndarray:
    """路地を抜ける細い風。壁と壁の間で鳴り、角を曲がって左右へ動く。"""
    n = core.samples(WIND)
    gust = tide("街の突風", n, (2, 3, 5, 9, 13)) ** 1.5
    out = blow("街", WIND, gust, (("底", 130, 300, 0.3, -9.0, 0.35, (3, 8)), ("胴", 300, 700, 0.6, 0.0, 0.25, (3, 7, 10)),
                                  ("面", 650, 1500, 0.8, -6.0, 0.14, (5, 9, 13)), ("先", 1500, 2600, 0.95, -20.0, 0.06, (6, 11, 17))))
    for name, center, side, db, turns in (("路地1", 430.0, -0.6, -9.0, (3, 8)), ("路地2", 610.0, 0.65, -11.0, (4, 9)), ("路地3", 905.0, 0.1, -17.0, (5, 7))):
        out += howl(name, gust, center, 0.45, 30.0, side, db, turns)
    return space.reverb(out, "town", -10.0, loop=True)


def town_water() -> np.ndarray:
    """水路の流れと、石の縁に当たるさざ波。"""
    n = core.samples(WATER)
    flow = 0.55 + 0.45 * tide("水路", n, (3, 7, 12))
    out = sum(hiss(f"水路{low}", n, low, high, wide) * (flow ** k * core.gain(db))[:, None]
              for low, high, wide, db, k in ((160, 420, 0.4, 0.0, 0.6), (400, 1000, 0.7, -5.0, 1.0), (950, 2300, 0.9, -15.0, 1.4)))
    out = level(out) + level(bubbles("水路", WATER, 26, 240, 850, 0.016, flow), -5.0)
    page = core.Canvas(WATER, loop=True)
    for i, (at, db, side) in enumerate(scattered("さざ波", WATER, 0.7, 2.9)):
        push = core.band(core.rng(f"さざ波{i}").standard_normal(core.samples(0.8)), 220, 1100, 1) * core.swell(0.8, 0.22, 0.5)
        page.add(core.band(fo.unit(push) + 0.8 * fo.drops(f"さざ波{i}", 0.8, 12, 260, 900, 0.45), None, 1100, 2), at, db, side)
    return space.reverb(out + level(page.data, -5.0), "town", -8.0, loop=True)


# ── 塩の墓所 ─────────────────────────────────────────
def crypt_wind() -> np.ndarray:
    """動かない空気。部屋の大きさで決まる低い 3 つの鳴りが、息より遅く入れ替わる。"""
    n = core.samples(WIND)
    still = tide("墓所の空気", n, (1, 2, 5))
    out = blow("墓所", WIND, still, (("底", 45, 80, 0.35, 0.0, 0.5, (2, 3)), ("胴", 75, 120, 0.5, -2.0, 0.4, (1, 4)),
                                     ("奥", 120, 260, 0.8, -17.0, 0.3, (2, 5))), 0.4)
    for name, center, side, db, turns in (("墓所1", 53.0, -0.2, -3.0, (1, 3)), ("墓所2", 79.0, 0.3, -5.0, (2, 3)), ("墓所3", 107.0, -0.4, -8.0, (1, 4))):
        out += howl(name, still, center, 0.03, 3.0, side, db, turns, 1.0)
    return out


def crypt_water() -> np.ndarray:
    """壁の向こうの地下水。流れは低くこもり、ときどき泡が上がる。"""
    n = core.samples(WATER)
    flow = tide("地下水", n, (2, 5, 9))
    out = level(hiss("地下水", n, 140, 480, 0.6) * (0.35 + 0.65 * flow)[:, None])
    out += level(bubbles("地下水", WATER, 5, 210, 620, 0.022, 0.2 + 0.8 * flow), -4.0)
    return space.loop_band(space.reverb(out, "crypt", 2.0, -6.0, loop=True), 90, 800)


# ── 大鐘楼 ──────────────────────────────────────────
def great_hum(gust: np.ndarray) -> np.ndarray:
    """頭上の大鐘が、風に撫でられて胴だけ鳴る。D2 と、そのオクターブ上だけ。ほかの音は入れない（D-014）。"""
    n = len(gust)
    t, out = np.arange(n) / n, np.zeros((n, 2))
    late = np.roll(space.loop_band(gust, 0.001, 0.25), core.samples(1.4))  # 重い胴は、風より遅れて鳴る
    late = np.clip((late - late.min()) / (late.max() - late.min()), 0, 1) ** 1.8
    for ratio, db in ((1.0, 0.0), (2.0, -9.0)):
        turns = round(core.hz("D2") * ratio * WIND)
        for side in (0, 1):  # 鋳物の歪みで、わずかに違う 2 つの高さがうなる
            out[:, side] += (np.sin(2 * np.pi * turns * t) + 0.4 * np.sin(2 * np.pi * (turns + 11 * ratio) * t + side * 1.2)) * core.gain(db) * late
    return out


def tower_wind() -> np.ndarray:
    """高い所の風。太く押し、石の窓で低くうなる。"""
    n = core.samples(WIND)
    gust = tide("塔の突風", n, (2, 3, 5, 8, 13)) ** 1.4
    out = blow("塔", WIND, gust, (("底", 60, 130, 0.3, 0.0, 0.40, (2, 7)), ("胴", 120, 260, 0.55, 0.0, 0.28, (3, 8, 11)),
                                  ("面", 240, 420, 0.8, -4.0, 0.18, (5, 9, 13)), ("先", 420, 1100, 0.95, -17.0, 0.08, (7, 12))))
    for name, center, side, db, turns in (("塔窓1", 172.0, -0.65, -6.0, (3, 7)), ("塔窓2", 251.0, 0.6, -8.0, (4, 9))):
        out += howl(name, gust, center, 0.35, 16.0, side, db, turns)
    return space.reverb(level(out), "tower", -9.0, loop=True) + level(great_hum(gust), -11.0)


def tower_water() -> np.ndarray:
    """はるか下の海鳴り。砕ける音は届かず、うねりの重さだけが上がってくる。"""
    n = core.samples(WATER)
    out = level(players.swell_bed("塔の海", WATER))
    for i, (low, high, turns) in enumerate(((50, 130, (4, 6, 9, 11)), (110, 300, (3, 7, 10, 13)))):
        out += level(hiss(f"塔の海{i}", n, low, high, 0.6) * (0.2 + 0.8 * tide(f"塔の海{i}", n, turns) ** 1.5)[:, None], -2.0 - 4 * i)
    return space.loop_band(space.reverb(out, "tower", -4.0, loop=True), 45, 600)


# ── 境の通路 ─────────────────────────────────────────
def passage_wind() -> np.ndarray:
    """管の中の風。遠い口から吹き込み、通路の長さで決まる鳴りが息をする。"""
    n = core.samples(WIND)
    gust = tide("通路の風", n, (2, 3, 5, 9, 14)) ** 1.3
    out = blow("通路", WIND, gust, (("底", 90, 190, 0.2, 0.0, 0.35, (2, 7)), ("胴", 180, 350, 0.45, -3.0, 0.22, (4, 9)), ("先", 350, 900, 0.8, -18.0, 0.10, (5, 11))))
    for name, center, side, db, turns in (("管1", 102.0, 0.0, -3.0, (2, 5)), ("管2", 207.0, -0.25, -6.0, (3, 7)), ("管3", 316.0, 0.3, -11.0, (4, 7))):
        out += howl(name, gust, center, 0.12, 9.0, side, db, turns, 1.2)
    return space.reverb(out, "crypt", -8.0, loop=True)


def passage_water() -> np.ndarray:
    """壁を伝う水と、低い所のしたたり。目立つ 1 滴は amb_drip に任せ、ここでは小さく数を多くする。"""
    n = core.samples(WATER)
    seep = 0.35 + 0.65 * tide("したたり", n, (3, 8, 13))
    out = level(bubbles("したたり", WATER, 8, 420, 1400, 0.011, seep))
    out += level(hiss("したたり", n, 350, 1300, 0.8) * seep[:, None], -7.0)
    page = core.Canvas(WATER, loop=True)
    for i, (at, db, side) in enumerate(scattered("滴", WATER, 0.5, 2.3)):
        page.add(core.band(fo.drops(f"通路{i}", 0.35, 3, 380, 1000, 0.3), None, 1800, 1), at, db, side)
    return space.reverb(out + level(page.data, -4.0), "crypt", -3.0, loop=True)


BED = {"town_wind": (town_wind, -35.0), "town_water": (town_water, -33.0), "crypt_wind": (crypt_wind, -38.0), "crypt_water": (crypt_water, -42.0),
       "tower_wind": (tower_wind, -34.0), "tower_water": (tower_water, -40.0), "passage_wind": (passage_wind, -37.0), "passage_water": (passage_water, -38.0)}
SHOTS = {"town": [["amb_shutter", 12, 25], ["amb_drip", 3, 8], ["amb_creak_wood", 15, 30]],
         "crypt": [["amb_drip", 4, 11], ["amb_salt", 10, 25], ["amb_moan", 40, 80]],
         "tower": [["amb_gear", 14, 30], ["amb_creak_iron", 10, 22], ["amb_moan", 60, 100]],
         "passage": [["amb_drip", 3, 7]]}


# ── 書き出しと検査 ───────────────────────────────────────
def repeats(x: np.ndarray) -> tuple[float, float]:
    """強さの揺れの繰り返し: いちばん似る間隔（1〜20 秒）と似方（1 で完全な繰り返し）。"""
    hop = core.samples(0.05)
    env = np.log(np.sqrt((x[:len(x) // hop * hop].mean(axis=1).reshape(-1, hop) ** 2).mean(axis=1)) + 1e-9)
    env -= env.mean()
    same = np.fft.irfft(np.abs(np.fft.rfft(env)) ** 2, len(env))
    same /= same[0]
    first = int(np.argmax(same < 0.1)) if (same < 0.1).any() else 20  # 0 秒のすぐそばの、当たり前の似方は飛ばす
    lags = np.arange(max(first, 20), 400)
    best = lags[same[lags].argmax()]
    return best * 0.05, float(same[best])


def make_bed(name: str) -> tuple[str, str]:
    build, lufs = BED[name]
    path = BEDS / f"{name}.ogg"
    export.write_ogg(path, export.level_loud(tune.clear_cues(build()), lufs, -6.0))
    back = tune.measured(path)
    measure.picture([(name, back, 3000.0)], OUT / f"{name}.png")
    gap, same = repeats(back)
    loud = export.loudness(back)
    note = f"| {name} | {loud:.1f}（目標 {lufs:.0f}、{'合格' if abs(loud - lufs) <= 1 else '**外れ**'}） | {gap:.1f} 秒・{same:.2f} |"
    return tune.describe(name, back), note


def beds(names: list[str], save: bool) -> bool:
    with ProcessPoolExecutor(export.WORKERS) as pool:
        facts, notes = zip(*pool.map(make_bed, names))
    good, text = export.check([BEDS / f"{name}.ogg" for name in names], "ambient", "--min-peak-db", "-40")
    good &= not any("外れ" in x for x in notes)
    lines = ["# 環境音の輪（tools/audio/ambience_places.py が書く）", "", tune.HEAD, *facts, "",
             "| 音 | 大きさ LUFS | いちばん似る間隔・似方（1 で完全な繰り返し） |", "|---|---|---|", *notes, "", "```", text, "```", ""]
    print("\n".join(lines))
    if save:
        (OUT / "beds.md").write_text("\n".join(lines), encoding="utf-8", newline="\n")
        for place, shots in SHOTS.items():
            row = {"wind": f"{place}_wind", "water": f"{place}_water"} | ({"far_bell": True} if place == "town" else {})
            tune.save_row(place, row | {"shots": shots}, "ambience")
    return good


def mix(place: str) -> None:
    """試聴用: 探索の曲（静かな層）+ 風と水 + 時々鳴る音を、ゲームと同じ間隔で 60 秒。置く距離で小さくなる分も引く。"""
    n, gen = core.samples(60.0), core.rng("試聴:" + place)
    out = sum(tune.measured(path)[:n] if len(tune.measured(path)) >= n else np.resize(tune.measured(path), (n, 2))
              for path in (tune.MUSIC / f"{place}.ogg", BEDS / f"{place}_wind.ogg", BEDS / f"{place}_water.ogg"))
    page, log = core.Canvas(60.0), []
    for name, least, most in SHOTS[place]:
        at = gen.uniform(least, most) if name != "amb_moan" else 30.0  # 40〜80 秒おきなので、60 秒の中に必ず 1 回入れる
        while at < 57.0:
            files = sorted(sheet.SFX.glob(f"{name}_?.wav"))
            pick, reach = files[int(gen.integers(len(files)))], 40.0 if name == "amb_moan" else 7.0
            db = min(0.0, core.to_db(reach / gen.uniform(8, 20)))
            page.add(sf.read(pick)[0], at, db, float(gen.uniform(-0.8, 0.8)))
            log.append(f"{at:.1f} 秒 {pick.stem}（{db:.0f} dB）")
            at += gen.uniform(least, most)
    export.write_wav(OUT / f"{place}_60s.wav", core.fade_edges(out + page.data, 0.5, 1.5))
    print(f"{place}_60s.wav: " + "、".join(sorted(log, key=lambda x: float(x.split()[0]))))


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    only = [x for x in sys.argv[1:] if x != "--mix"]
    names = [x for x in BED if not only or x in only]
    small = [x for x in only if x in RECIPES]
    good = True
    if "--mix" not in sys.argv:
        good = beds(names, not only) if names else True
        if small or not only:
            pictures = {k: sheet.rows("AUD-5b")[k].files() for k in RECIPES}
            good &= sheet.run("AUD-5b", RECIPES, OUT, list(RECIPES), pictures, small) == 0
    if not only:
        for place in ("town", "crypt"):
            mix(place)
    return 0 if good else 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
