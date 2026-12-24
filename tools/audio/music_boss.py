"""曲 boss（AUD-4）: ガルムとイゼル。仕事をやめられない人との、悲しい力比べ。

    .venv/Scripts/python.exe tools/audio/music_boss.py            … 作って検査する（約 2 分）
    .venv/Scripts/python.exe tools/audio/music_boss.py --draft    … 作って大きさだけ測る（作業中）

126・4/4（3+3+2）・64 小節・121.9048 秒（1 拍 = 21,000 標本）。3 層:
boss = 土台（弦の刻み・独奏・中と小の太鼓）、boss_drum = 櫂を漕ぐ太鼓と水、boss_voice = 声。
ガルムは boss + boss_drum で始まり、体力半分から声が加わる。イゼルは boss + boss_voice。

3 音（C–E♭–D♭）は、4 小節 → 2 小節 → 1 小節 → 8 分音符 3 つ、と縮む。形の後の「待ち」が 4 音目の席で、
声の層は、その待ちを埋めて休みを奪う。4 音目の A♭ は、どの層にも 1 つも置かない。
木の打音ときしみは使わない（ガルムの予備動作の声と紛れる）。
"""

from __future__ import annotations

import inspect
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from kos import core, export, foley as fo, instruments as ins, players, score, space, tune  # noqa: E402
from score_boss import CHANT, CHOP, DRUMS, HIGH, METER, SCORE  # noqa: E402

BASE_LUFS, DRUM_LUFS, VOICE_LUFS = -21.5, -19.5, -20.0  # 土台だけ、土台 + 太鼓、土台 + 声
# 0 = ガルムの始まり、1 = 体力半分から、2 = イゼル。1 は音が増える分だけ下げ、合図の声が沈まないようにする
LAYERS = [[0, 0, -80], [-1, -1, -2], [0, -80, 0]]
PEAK = -4.0  # 3 層を重ねた時の山 dBFS。効果音が乗る余裕を残す
LEAD = 0.06  # 曲は 0.05 秒で入る。1 打目が削られないよう、小節の頭を 0.06 秒に置く（輪を回すだけ）
OUT = tune.ROOT / "docs/screenshots/aud4"
MARKS = {1: "漕ぎ出す", 9: "3 音 = 4 小節", 17: "2 小節", 25: "太鼓だけ", 33: "1 小節", 49: "4 小節と 1 小節", 57: "8 分 3 つ", 61: "ほどける"}
AIR = space.Room(1.9, 1.5, 0.6, 0.035, 8)

SHAPE = (0.74, 0.80, 0.86, 0.92, 0.90, 0.97, 0.66, 0.76, 0.92, 0.96, 1.00, 1.00, 0.98, 1.04, 1.08, 0.78)  # 4 小節ごとの強さ
FORCE = {"X": 0.95, "x": 0.64, "o": 0.38}
STROKE = {"R": 0.88, "r": 0.42, "1": 0.90, "2": 0.84, "3": 0.88, "n": 0.70}
FIGURE = {"1": "C", "2": "Eb", "3": "Db", "n": "Db"}
GAINS = {"独奏": -13.0, "弦": -13.0, "低弦": -15.0, "刻み": 0.0, "高い刻み": -6.0, "中太鼓": 1.0, "小太鼓": 4.0}
DRUM_GAINS = {"櫂": 0.0, "水": -15.0}
VOICE_GAINS = {"声・上": 0.0, "声・下": -3.0}


def grid(text: str) -> list[str]:
    """表から、小節ごとの 8 文字だけを取り出す。"""
    return [cell for cell in text.split() if len(cell) == 8]


def roots() -> list[str]:
    return [cell for cell in CHOP.split() if len(cell) < 8]


def chops(high: bool) -> list[score.Note]:
    out = []
    for i, (cell, root) in enumerate(zip(grid(HIGH if high else CHOP), roots(), strict=True)):
        for j, mark in enumerate(cell):
            if mark == ".":
                continue
            octave = 4 if high else 3 if mark in FIGURE else 1 if root in ("G", "Bb") else 2
            force = STROKE[mark] * SHAPE[i // 4] * (0.95 + 0.03 * (i % 4))
            out.append(score.Note(METER.at(i + 1) + j * 0.5, FIGURE.get(mark, root) + str(octave), 0.5, round(force, 2)))
    return out


def notes() -> dict[str, dict[str, list[score.Note]]]:
    base = {name: score.read(text, METER) for name, text in SCORE.items()} | {"刻み": chops(False), "高い刻み": chops(True)}
    return {"boss": base, "boss_drum": {}, "boss_voice": {name: score.read(text, METER) for name, text in CHANT.items()}}


STRINGS = {  # 胴, 人数, 明るさ, 立ち上がり, 左右の中心と広がり
    "独奏": ("cello", 1, 1500, 0.30, -0.15, 0.0), "弦": ("viola", 5, 950, 1.0, 0.15, 0.55), "低弦": ("bass", 4, 620, 0.5, 0.0, 0.30),
}


def render(part: str) -> np.ndarray:
    page = core.Canvas(METER.seconds, loop=True)
    if part in DRUMS or part == "水":
        return drums(part, page)
    if part.endswith("刻み"):
        high = part == "高い刻み"
        for i, (at, long, freq, force, _s) in enumerate(score.seconds(chops(high), METER, "boss:" + part, loose=0.006, uneven=0.09)):
            kind, count, bright = ("viola", 4, 1500) if high else ("cello", 5, 1200)
            page.add(players.stroke(freq, max(long, 0.26), force, f"boss{part}{i}", kind, count, bright), at)
            if not high and freq < 90 and force > 0.6:  # 低い根は 1 オクターブ上を重ね、小さなスピーカーでも拍を残す
                page.add(players.stroke(freq * 2, 0.26, force * 0.8, f"boss{i}up", "cello", 3, 1300), at, -6.0)
        return space.reverb(page.data, AIR, -15.0, loop=True)
    if part in CHANT:
        for i, (at, long, freq, force, _s) in enumerate(score.seconds(notes()["boss_voice"][part], METER, "boss:" + part, loose=0.02)):
            short = long < 1.2
            tone = ins.voices(freq, long + (0.35 if short else 0.8), f"boss{part}{i}", "o" if short else "u", None if short else "o", 9,
                              0.10 if short else 0.45, 0.35 if short else 0.9, 0.06)
            page.add(tone * force, at)
        return space.reverb(page.data, AIR, -5.0, loop=True)
    kind, count, bright, rise, center, width = STRINGS[part]
    for group in score.breaths(notes()["boss"][part]):
        events = score.seconds(group, METER, f"boss:{part}:{group[0].at}", loose=0.022 if part == "独奏" else 0.012)
        start = max(0.0, events[0][0] - 0.05)
        events = [(at - start, *rest) for at, *rest in events]
        page.add(players.bowed_line(events, f"boss:{part}", kind, count, bright, rise, 0.7, 13.0 if part == "独奏" else 6.0, width, center), start)
    return space.reverb(page.data, AIR, {"独奏": -8.0}.get(part, -13.0), loop=True)


def drums(part: str, page: core.Canvas) -> np.ndarray:
    gen = core.rng("boss:" + part)
    for i, bar in enumerate(grid(DRUMS["櫂" if part == "水" else part])):
        for j, mark in enumerate(bar):
            if mark == ".":
                continue
            for k, (late, force) in enumerate([(0.0, 0.34), (0.25, 0.46)] if mark == "r" else [(0.0, FORCE[mark])]):
                force *= gen.uniform(0.92, 1.07) * SHAPE[i // 4]
                when = (METER.at(i + 1) + j * 0.5 + late) * METER.beat + float(np.clip(gen.normal(0, 0.005), -0.010, 0.010))
                when = max(when, 0.0)
                name = f"boss_{part}{i}{j}{k}"
                if part == "中太鼓":
                    page.add(ins.drum(name, 94 * gen.uniform(0.97, 1.03), 0.42, force, 0.26, 1.0), when, 0.0, 0.22)
                elif part == "小太鼓":  # 濡れた小さな皮。乾いた木の音にしない
                    page.add(ins.drum(name, 158 * gen.uniform(0.97, 1.03), 0.22, force, 0.30, 0.45), when, 0.0, -0.30)
                elif part == "櫂":  # 引く手は、4 小節の後ろほどわずかに遅れる（疲れ）
                    page.add(ins.drum(name, 51 * gen.uniform(0.985, 1.015), 1.1, force, 0.16, 1.8), when + 0.004 * (i % 4), 0.0, 0.0)
                elif mark in "Xx" and j < 6:  # 板に押された水。低く、打の後ろに付くだけ
                    push = fo.whoosh(name, [(0, 130), (0.16, 300), (0.62, 150)], [(0, 0.0), (0.10, 1.0), (0.30, 0.5), (0.62, 0.0)], 0.6, 1.3)
                    page.add(push * force, when + 0.03, 0.0, float(gen.uniform(-0.45, 0.45)))
    return space.reverb(page.data, AIR, {"櫂": -14.0, "小太鼓": -10.0}.get(part, -12.0), loop=True)


def recipe(part: str) -> str:
    own = {"刻み": CHOP, "高い刻み": (HIGH, CHOP), "水": DRUMS["櫂"]}.get(part) or SCORE.get(part) or DRUMS.get(part) or CHANT.get(part)
    source = inspect.getsource(drums if part in DRUMS or part == "水" else render) + inspect.getsource(chops if part.endswith("刻み") else grid)
    return part + repr((METER, own, STRINGS.get(part), FORCE, STROKE, SHAPE, AIR)) + source


def main(draft: bool) -> int:
    started = time.time()
    written = notes()
    everything = {name: line for group in written.values() for name, line in group.items()}
    with ProcessPoolExecutor(4) as pool:
        parts = tune.play(pool, render, "boss", {part: recipe(part) for part in (*GAINS, *DRUM_GAINS, *VOICE_GAINS)})
        raw = {name: tune.blend(parts, gains) for name, gains in (("boss", GAINS), ("boss_drum", DRUM_GAINS), ("boss_voice", VOICE_GAINS))}
        lines_of = [x for name, gains in (("boss", GAINS), ("boss_drum", DRUM_GAINS), ("boss_voice", VOICE_GAINS))
                    for x in (f"{name}:", "", *tune.shares(pool, parts, gains, raw[name]), "")]
        clean = {name: np.roll(tune.dip(tune.clear_cues(x), 210, 700, -4.0), core.samples(LEAD), axis=0) for name, x in raw.items()}
        base = export.level_loud(clean["boss"], BASE_LUFS)
        stems = {"boss": base, "boss_drum": tune.fit_layer(base, clean["boss_drum"], DRUM_LUFS),
                 "boss_voice": tune.fit_layer(base, clean["boss_voice"], VOICE_LUFS)}
        hold = export.calm_peaks(sum(stems.values()), PEAK)[:, None]  # 3 層を重ねた山で決め、どの層にも同じだけ掛ける
        stems = {name: x * hold for name, x in stems.items()}
        paths = [tune.MUSIC / f"{name}.ogg" for name in stems]
        list(pool.map(export.write_ogg, paths, stems.values()))
        tune.save_row("boss", {"stems": list(stems), "layers": LAYERS, "by_boss": {"izel": 2}})
        raw, clean, base = {}, {}, None  # この PC は空きが 2 GB を切ることがある。使い終えた大きな配列から手放す
        back = {name: tune.measured(path).astype(np.float32) for name, path in zip(stems, paths)}
        stems = {}
        sizes = sorted({len(x) for x in back.values()})
        heard = {"ガルム（土台 + 櫂）": OUT / "boss_garum.ogg", "ガルム後半（3 層）": OUT / "boss_garum_half.ogg", "イゼル（土台 + 声）": OUT / "boss_izel.ogg"}
        mixes = {name: sum(x * np.float32(core.gain(db)) for x, db in zip(back.values(), row) if db > -60) for name, row in zip(heard, LAYERS)}
        tops = {name: float(np.abs(x).max()) for name, x in mixes.items()}
        list(pool.map(export.write_ogg, heard.values(), mixes.values()))
        names, files = [*back, *heard], [*paths, *heard.values()]
        if draft:  # 作業中の聴き比べと実測だけ。正式な検査と図は、引数なしの実行で行う
            print("\n".join([*lines_of, tune.HEAD, *pool.map(tune.describe_file, names, files), f"{time.time() - started:.1f} 秒"]))
            return 0
        half = {"3 層": mixes["ガルム後半（3 層）"], "土台": back["boss"]}
        figure = pool.submit(tune.roll, everything, METER, half, OUT / "boss.png", MARKS)
        back, mixes, half = {}, {}, {}
        facts = list(pool.map(tune.describe_file, names, files))
        lines = ["# boss（tools/audio/music_boss.py が書く）", "", *tune.notation(everything, METER),
                 *(f"{name}\n\n```{text_}```\n" for name, text_ in (DRUMS | {"刻み": CHOP, "高い刻み": HIGH}).items()),
                 "## 実測（圧縮した後）", "", tune.HEAD, *facts, "",
                 f"- 3 層の標本の数 {sizes}、差 {sizes[-1] - sizes[0]}",
                 "- 重ねた時の山: " + "、".join(f"{name} {core.to_db(top):.1f} dBFS" for name, top in tops.items()), "", *lines_of]
        figure.result()
    good, text = export.check(paths, "bgm")  # 1 本で 700 MB ほど使うので、ほかの仕事が終わってから
    good &= max(tops.values()) < core.gain(-1.0)
    lines += ["```", text, "```", ""]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "boss.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(x for x in lines if x.startswith(("- ", "| boss", "| ガルム", "| イゼル")) or x.count("|") == 3 or "PASS" in x or "FAIL" in x))
    bad = score.fourth_note(everything, METER)
    print(f"{time.time() - started:.1f} 秒、検査 {'合格' if good else '不合格'}")
    return 0 if good and len(sizes) == 1 and not bad else 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main("--draft" in sys.argv))
