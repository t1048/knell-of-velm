"""曲 oldren（AUD-7）: 沈王。大人が子どもを寝かせる歌が、優しいまま続けられなくなる。

    .venv/Scripts/python.exe tools/audio/music_oldren.py

100・4/4・52 小節・124.8 秒（1 拍 = 26,460 標本）。譜は score_oldren.py。3 層:
oldren = 土台（低い弦と、ゆりかごの揺れの刻み）、oldren_song = 子守歌（独奏の弦・笛・口を閉じた声）、
oldren_toll = 2 段階目（大鐘の胴のうなり・逆さの歌・声の群れ・手で押さえた太鼓）。
1 段階目は oldren + oldren_song、2 段階目は oldren + oldren_toll に、子守歌が -12 dB で残る。
大鐘を打つ音は入れない。衝撃波の効果音 oldren_toll だけが打つ（D-034）。うなりは A に置き、効果音の D を空ける。
"""

from __future__ import annotations

import inspect
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import soundfile as sf

sys.path.insert(0, str(Path(__file__).parent))
import score_oldren as sheet  # noqa: E402
from kos import core, export, field, players, score, space, tune  # noqa: E402

METER = sheet.METER
FIRST, SECOND = -20.0, -18.0  # 段階ごとの大きさ LUFS
ALONE = -23.5  # 土台だけ（段階の変わり目の 5 秒）
LAYERS = [[0, 0, -80], [0, -12, 0]]
PEAK = -4.0  # 段階ごとに重ねた山 dBFS
LEAD = 0.06  # 0.05 秒で入っても頭が削れないよう、小節の頭を遅らせる
OUT = tune.ROOT / "docs/screenshots/aud7"
AIR = space.Room(3.2, 2.6, 1.0, 0.045, 10)
# 空ける所（下、上、dB）: 沈王の「広い声」の D3、防げない合図、広い声の息
DIPS = ((125, 200, -4.0), (280, 720, -5.0), (1000, 2600, -3.0))

STRINGS = {  # 胴, 人数, 明るさ, 立ち上がり, 左右の中心, 広がり, 震え
    "低弦": ("bass", 4, 560, 0.7, 0.0, 0.30), "弦・中": ("viola", 5, 800, 1.6, 0.20, 0.55), "独奏": ("viola", 1, 1350, 0.40, -0.12, 0.0),
    "逆さの歌": ("cello", 5, 1500, 0.10, 0.10, 0.55, 10.0),
}
WETS = {"低弦": -15.0, "弦・中": -9.0, "独奏": -8.0, "逆さの歌": -13.0, "刻み": -14.0, "笛": -5.0, "声": -5.0, "声の群れ": -7.0, "声・下": -8.0,
        "歩み": -15.0, "細かい皮": -13.0, "うなり": -20.0}
SKINS = {"歩み": (62.0, 0.42, 0.14, 0.9, 0.0), "細かい皮": (116.0, 0.24, 0.20, 0.5, -0.28)}
GROUPS = {
    "oldren": {"低弦": -6.0, "弦・中": -7.0, "刻み": 3.0},
    "oldren_song": {"独奏": -1.0, "笛": -5.0, "声": 5.0},
    "oldren_toll": {"うなり": -2.0, "逆さの歌": -10.0, "声の群れ": 1.0, "声・下": 0.0, "歩み": 9.0, "細かい皮": 10.0},
}


def groan(page: core.Canvas) -> None:
    """大鐘の胴のうなり。打たずに揺れている鐘。毎小節、息のようにふくらんで引く。強さは曲の山に従う。

    高さは A1・A2・C3・A3（鐘の胴・基音・短 3 度・上の胴の並び）。効果音の大鐘が鳴らす D2・D3・F3 には置かない。
    """
    n = page.n
    t, gen = np.arange(n) / core.SR, core.rng("oldren:groan")
    bar = METER.beats * METER.beat
    turn = (t % bar) / bar
    swell = np.where(turn < 0.30, 0.5 - 0.5 * np.cos(np.pi * turn / 0.30), 0.5 + 0.5 * np.cos(np.pi * (turn - 0.30) / 0.70))  # 立ち上がり 0.72 秒。打った音にしない
    force = np.interp(t / bar, np.arange(METER.bars + 1) + 0.3, [*sheet.WAVES, sheet.WAVES[0]], period=METER.bars)
    for freq, db, depth in ((55.0, 0.0, 0.62), (110.0, -3.0, 0.72), (130.8, -13.0, 0.85), (220.0, -13.0, 0.88), (331.0, -23.0, 0.92)):
        for k, level in ((0.0, 1.0), (gen.uniform(0.35, 0.6), 0.4)):
            whole = round((freq + k) * n / core.SR) * core.SR / n  # 1 周で整数回。継ぎ目が切れない
            for side in (0, 1):
                wave = np.sin(2 * np.pi * whole * t + gen.uniform(0, 6.28) + side * 0.5 * (freq > 60))
                page.data[:, side] += wave * core.gain(db) * level * force * (1 - depth + depth * swell) * 0.25


def render(part: str) -> np.ndarray:
    page = core.Canvas(METER.seconds, loop=True)
    if part == "うなり":
        groan(page)
    elif part in sheet.DRUMS:
        field.play_drum(page, "oldren", part, field.marks(sheet.DRUMS[part], 8, 0.5), METER, 0.5, sheet.WAVES, SKINS[part])
    elif part == "刻み":
        field.play_chops(page, "oldren", sheet.EVERY[part], METER, 900)
    else:
        voice = {
            "笛": lambda events, name: players.flute_line(events, name, air=0.24, attack=0.28, release=0.8),
            "声": lambda events, name: players.hum_line(events, name, 1, 0.25, 0.08, 0.8, attack=0.5),
            "声の群れ": lambda events, name: players.hum_line(events, name, 8, 0.85, 0.06, attack=0.5, release=1.0, width=0.75),
            "声・下": lambda events, name: players.hum_line(events, name, 5, 0.6, 0.05, attack=0.7, release=1.0, width=0.5),
        }.get(part) or field.strings(*STRINGS[part])
        field.lines(page, "oldren", part, sheet.EVERY[part], METER, voice, loose=0.012 if part == "逆さの歌" else 0.022)
    return field.wet(page, AIR, WETS[part])


def recipe(part: str) -> str:
    own = sheet.EVERY.get(part) or sheet.DRUMS.get(part)
    source = inspect.getsource(groan if part == "うなり" else render)
    return repr((part, METER, own, sheet.WAVES if part not in sheet.EVERY or part == "刻み" else 0, STRINGS.get(part), SKINS.get(part), WETS[part], AIR)) + source


def turn_over(back: dict[str, np.ndarray]) -> np.ndarray:
    """試聴用: 切り替わりの 30 秒。1 段階目 8 秒 → 土台だけ 5 秒（楔の音）→ 大鐘と一緒に 2 段階目。ゲームと同じ秒で音量を動かす。"""
    size, begin = core.samples(30.0), core.samples(60.0)
    t = np.arange(size) / core.SR
    level = {"oldren": np.ones(size), "oldren_song": np.interp(t, [8.0, 8.5, 13.0, 13.05], [1, 0, 0, core.gain(-12)]), "oldren_toll": np.interp(t, [13.0, 13.05], [0, 1])}
    out = sum(back[name][begin:begin + size] * level[name][:, None] for name in back)
    out *= np.interp(t, [13.0, 13.05, 14.2, 15.2], [1, core.gain(-5), core.gain(-5), 1])[:, None]
    for name, at in (("oldren_phase", 8.0), ("oldren_toll", 13.0)):
        x = core.stereo(sf.read(tune.ROOT / f"assets/audio/sfx/{name}.wav")[0])
        start = core.samples(at)
        x = x[:size - start]
        out[start:start + len(x)] += x * core.gain(-3.0)
    out *= np.interp(t, [0, 0.05, 28.5, 30.0], [0, 1, 1, 0])[:, None]
    return out * export.calm_peaks(out, -1.5)[:, None]


def main() -> int:
    started = time.time()
    sheet.verify()
    bad = score.fourth_note(sheet.EVERY, METER)
    with ProcessPoolExecutor(min(3, export.WORKERS)) as pool:
        parts = tune.play(pool, render, "oldren", {part: recipe(part) for gains in GROUPS.values() for part in gains})
        print(f"パート {time.time() - started:.0f} 秒", flush=True)
        raw, balance = {}, []
        for name, gains in GROUPS.items():
            x = tune.blend(parts, gains)
            balance += [f"{name}:", "", *tune.shares(pool, parts, gains, x), ""]
            for low, high, db in DIPS:
                x = tune.dip(x, low, high, db)
            raw[name] = np.roll(tune.clear_cues(x), core.samples(LEAD), axis=0)
        base = export.level_loud(raw["oldren"], ALONE)
        song = tune.fit_layer(base, raw["oldren_song"], FIRST)
        toll = tune.fit_layer(base + song * core.gain(LAYERS[1][1]), raw["oldren_toll"], SECOND)
        del raw
        stems = {"oldren": base, "oldren_song": song, "oldren_toll": toll}
        hold = np.minimum(*(export.calm_peaks(sum(x * core.gain(db) for x, db in zip(stems.values(), row) if db > -60), PEAK) for row in LAYERS))[:, None]
        paths = [tune.MUSIC / f"{name}.ogg" for name in stems]
        for path, x in zip(paths, stems.values()):
            export.write_ogg(path, x * hold)
        del base, song, toll, stems, hold
        tune.save_row("oldren", {"stems": list(GROUPS), "layers": LAYERS})
        back = {name: tune.measured(path).astype(np.float32) for name, path in zip(GROUPS, paths)}
        sizes = [len(x) for x in back.values()]
        heard = {"1 段階目": OUT / "oldren_1.ogg", "2 段階目": OUT / "oldren_2.ogg"}
        mixes = {name: sum(x * np.float32(core.gain(db)) for x, db in zip(back.values(), row) if db > -60) for name, row in zip(heard, LAYERS)}
        tops = {name: float(np.abs(x).max()) for name, x in mixes.items()}
        loud = {name: export.loudness(x) for name, x in mixes.items()}
        for name, path in heard.items():
            export.write_ogg(path, mixes[name])
        change = turn_over(back)
        export.write_ogg(OUT / "oldren_change.ogg", change)
        figure = pool.submit(tune.roll, sheet.EVERY, METER, mixes, OUT / "oldren.png", sheet.MARKS)
        facts = [*pool.map(tune.describe_file, back, paths), *(tune.describe(name, x) for name, x in mixes.items())]
        del back, mixes
        figure.result()
    checks = [export.check([path], "bgm") for path in (*paths, *heard.values())]  # 1 本 700 MB 使うので 1 本ずつ
    gap, off = max(sizes) - min(sizes), sizes[0] - round(METER.seconds * core.SR)
    good = all(ok for ok, _ in checks) and not gap and not off and not bad and max(tops.values()) < core.gain(-1.0) and \
        all(abs(x - goal) <= 1.0 for x, goal in zip(loud.values(), (FIRST, SECOND)))
    text = ["# oldren（tools/audio/music_oldren.py が書く）", "", f"- 3 層を重ねた時の 4 音目の規則: {'触れる所 0' if not bad else '**不合格** ' + '／'.join(bad)}",
            f"- 3 層の標本の数の差 {gap}、設計の長さ {METER.seconds:.4f} 秒との差 {off} 標本",
            "- 重ねた時: " + "、".join(f"{name} {loud[name]:.1f} LUFS・山 {core.to_db(tops[name]):.1f} dBFS" for name in tops) + f"（目標 {FIRST}・{SECOND}）",
            f"- 切り替わりの試聴 30 秒の山 {core.to_db(float(np.abs(change).max())):.1f} dBFS", "",
            *tune.notation(sheet.EVERY, METER), *(f"{name}\n\n```{table}```\n" for name, table in (sheet.DRUMS | {"刻み": sheet.CHOP}).items()),
            "## 実測（圧縮した後）", "", tune.HEAD, *facts, "", *balance, "```", *(line for _ok, line in checks), "```", ""]
    (OUT / "oldren.md").write_text("\n".join(text), encoding="utf-8")
    print("\n".join(x for x in text if x.startswith(("- ", "| oldren", "| 1 段", "| 2 段")) or x.count("|") == 3 or "PASS" in x or "FAIL" in x))
    print(f"{time.time() - started:.1f} 秒、検査 {'合格' if good else '不合格'}")
    return 0 if good else 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
