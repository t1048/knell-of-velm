"""探索の曲（静かな層 + 戦いの層）の共通の作り: 1 文字 = 1 刻みの表、太鼓、弦、仕上げ。music_town.py と music_crypt.py が使う。

曲の側は Song を 1 つ作り、finish(song, render) を呼ぶ。render(パート名) → ループした (n, 2) の音。
表の文字: X 強い、x 中、o 弱い、r 半分の長さで 2 つ、. 休み。刻みは R 強い根、r 根、n 隣の音、d 根を半分の長さで 2 つ。
"""

from __future__ import annotations

import time
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from . import core, export, instruments as ins, players, score, space, tune

FORCE = {"X": 0.95, "x": 0.66, "o": 0.40}
STROKE = {"R": 0.90, "r": 0.46, "n": 0.60}
Skin = tuple[float, float, float, float, float]  # 高さ Hz、余韻、皮の音、秒、左右


@dataclass(frozen=True)
class Song:
    name: str
    meter: score.Meter
    calm: dict[str, list[score.Note]]  # 静かな層の音符（パート名 → 音符）
    fight: dict[str, list[score.Note]]
    drums: dict[str, str]  # 太鼓の表
    gains: dict[str, float]
    fight_gains: dict[str, float]
    lufs: tuple[float, float]  # 静かな層だけ、2 層を重ねた時
    marks: dict[int, str]
    recipe: Callable[[str], str]  # パートの音を決める物の全部
    out: Path
    dips: tuple[tuple[float, float, float], ...] = field(default=())  # 戦いの層でへこませる所（下、上、dB）
    unpitched: tuple[str, ...] = ()  # 高さの無いパート（息・1 打の太鼓）


def cells(text: str, width: int) -> list[str]:
    """表から、1 行分（width 文字）のまとまりだけを取り出す。"""
    return [x for x in text.split() if len(x) == width]


def marks(text: str, width: int, step: float) -> list[tuple[float, str, int]]:
    """太鼓の表 → (拍, 印, 何行目)。step は 1 文字の拍。"""
    return [((i * width + j) * step, mark, i) for i, row in enumerate(cells(text, width)) for j, mark in enumerate(row) if mark != "."]


def chops(table: str, shapes: dict[str, str], step: float, waves: tuple[float, ...]) -> list[score.Note]:
    """「形 根 隣」の並び → 弦の刻み。waves は行ごとの強さ。"""
    words, out = table.split(), []
    width = len(next(iter(shapes.values())))
    for i in range(len(words) // 3):
        shape, root, near = words[i * 3:i * 3 + 3]
        for j, mark in enumerate(shapes[shape]):
            at = (i * width + j) * step
            if mark == "d":
                out += [score.Note(at, root, step / 2, round(0.36 * waves[i], 3)), score.Note(at + step / 2, root, step / 2, round(0.50 * waves[i], 3))]
            elif mark != ".":
                out.append(score.Note(at, near if mark == "n" else root, step, round(STROKE[mark] * waves[i], 3)))
    return out


def play_drum(page: core.Canvas, song: str, part: str, hits: list[tuple[float, str, int]], meter: score.Meter, step: float,
              waves: tuple[float, ...], skin: Skin | None) -> None:
    """skin が None なら、太鼓の木の枠を打つ。"""
    gen = core.rng(f"{song}:{part}")
    for i, (beat, mark, row) in enumerate(hits):
        for j, (late, force) in enumerate([(0.0, 0.34), (step / 2, 0.50)] if mark == "r" else [(0.0, FORCE[mark])]):
            force *= gen.uniform(0.91, 1.07) * waves[row]
            when = max(0.0, (beat + late) * meter.beat + float(np.clip(gen.normal(0, 0.006), -0.012, 0.012)))
            if skin is None:
                page.add(players.rim(f"{song}{i}{j}", force), when, 0.0, -0.35)
            else:
                freq, ring, slap, seconds, side = skin
                page.add(ins.drum(f"{song}_{part}{i}{j}", freq * gen.uniform(0.982, 1.018), ring, force, slap, seconds), when, 0.0, side)


def play_chops(page: core.Canvas, song: str, notes: list[score.Note], meter: score.Meter, bright: float, up_db: float = -7.0) -> None:
    for i, (at, long, freq, force, _s) in enumerate(score.seconds(notes, meter, song + ":chop", loose=0.007, uneven=0.09)):
        page.add(players.stroke(freq, max(long, 0.28), force, f"{song}{i}", "cello", 4, bright), at)
        if force > 0.72 or (freq < 70 and force > 0.5):  # 小さなスピーカーでも拍が分かるように、1 オクターブ上を重ねる
            page.add(players.stroke(freq * 2, 0.32, force * 0.8, f"{song}{i}up", "cello", 3, bright * 1.3), at, up_db)


def lines(page: core.Canvas, song: str, part: str, notes: list[score.Note], meter: score.Meter,
          voice: Callable[[list[players.Event], str], np.ndarray], loose: float = 0.022) -> None:
    """ひと息ずつ弾く（歌う）パート。voice(events, 名前) が 1 息分の音を作る。"""
    for group in score.breaths(notes):
        events = score.seconds(group, meter, f"{song}:{part}:{group[0].at}", loose=loose)
        start = max(0.0, events[0][0] - 0.05)
        page.add(voice([(at - start, *rest) for at, *rest in events], f"{song}:{part}"), start)


def finish(song: Song, render: Callable[[str], np.ndarray]) -> int:
    """全パートを作り、2 層に混ぜ、OGG・music.json・検査・記録・図まで。返り値は終了コード。"""
    started, name = time.time(), song.name
    field_code = Path(__file__).read_text(encoding="utf-8").split("def finish")[0]
    files = {name: tune.MUSIC / f"{name}.ogg", f"{name}_fight": tune.MUSIC / f"{name}_fight.ogg", f"{name}_both": song.out / f"{name}_both.ogg"}
    with ProcessPoolExecutor(min(3, export.WORKERS)) as pool, ThreadPoolExecutor(4) as threads:  # 3 = 隣の作業と合わせてメモリが足りる数
        parts = tune.play(pool, render, name, {p: field_code + song.recipe(p) for p in (*song.gains, *song.fight_gains)})
        print(f"パート {time.time() - started:.0f} 秒", flush=True)
        calm, fight = tune.blend(parts, song.gains), tune.blend(parts, song.fight_gains)
        shares = [*tune.shares(pool, parts, song.gains, calm), "", *tune.shares(pool, parts, song.fight_gains, fight), ""]
        for low, high, db in song.dips:
            fight = tune.dip(fight, low, high, db)
        calm = export.level_loud(tune.clear_cues(calm), song.lufs[0])
        fight = tune.fit_layer(calm, tune.clear_cues(fight), song.lufs[1])
        hold = export.calm_peaks(calm + fight, -2.0)[:, None]  # 重ねた時に割れないよう、合計の山で決めた同じ倍率を両方に掛ける
        calm, fight = calm * hold, fight * hold
        list(threads.map(export.write_ogg, [*files.values(), song.out / f"{name}.ogg"], (calm, fight, calm + fight, calm)))
        del calm, fight
        tune.save_row(name, {"stems": [name, f"{name}_fight"], "layers": [[0, -80], [0, 0]], "rest": [8, 45, 6]})
        print(f"混ぜて書く {time.time() - started:.0f} 秒", flush=True)
        # 検査は 1 本 700 MB 使うので 1 本ずつ。その間に、別のプロセスで図と実測を作る
        figure = pool.submit(_picture, song.calm | song.fight, song.meter, files, song.out / f"{name}.png", song.marks)
        facts = [pool.submit(_fact, key, files) for key in files]
        checks = [export.check([path], "bgm") for path in files.values()]
        facts = [job.result() for job in facts]
        figure.result()
    sizes, loud = [int(x.split("|")[2]) for x in facts[:2]], [facts[i].split("|")[4] for i in (0, 2)]
    gap, off = sizes[0] - sizes[1], sizes[0] - round(song.meter.seconds * core.SR)
    loud = [float(x) for x in loud]
    bad = score.fourth_note({k: v for k, v in (song.calm | song.fight).items() if k not in song.unpitched}, song.meter)
    good = all(ok for ok, _ in checks) and not gap and not off and not bad and all(abs(a - b) <= 1.0 for a, b in zip(loud, song.lufs))
    text = [f"# {name}（tools/audio/music_{name}.py が書く）", "", f"- 2 層を重ねた時の 4 音目の規則: {'触れる所 0' if not bad else '**不合格** ' + '／'.join(bad)}",
            f"- 2 層の標本の数の差 {gap}、設計の長さ {song.meter.seconds:.4f} 秒との差 {off} 標本", f"- 大きさ: 静か {loud[0]:.1f}、重ねて {loud[1]:.1f} LUFS（目標 {song.lufs}）", "",
            "## 静かな層", "", *tune.notation(song.calm, song.meter), "## 戦いの層", "", *tune.notation(song.fight, song.meter),
            *(f"{key}\n\n```{table}```\n" for key, table in song.drums.items()), "## 実測（圧縮した後）", "", tune.HEAD, *facts, "", *shares,
            "```", *(line for _ok, line in checks), "```", ""]
    (song.out / f"{name}.md").write_text("\n".join(text), encoding="utf-8")
    print("\n".join(x for x in text if x.startswith(("- ", f"| {name}")) or x.count("|") == 3 or "PASS" in x or "FAIL" in x))
    print(f"{time.time() - started:.1f} 秒、検査 {'合格' if good else '不合格'}")
    return 0 if good else 1


def _both(name: str, files: dict[str, Path]) -> np.ndarray:
    """圧縮した後の音。*_both は、ゲームと同じく、圧縮した後の 2 本を足す。"""
    if not name.endswith("_both"):
        return tune.measured(files[name])
    return sum(tune.measured(path) for key, path in files.items() if key != name)


def _fact(name: str, files: dict[str, Path]) -> str:
    return tune.describe(name, _both(name, files))


def _picture(notes: dict[str, list[score.Note]], meter: score.Meter, files: dict[str, Path], path: Path, titles: dict[int, str]) -> None:
    tune.roll(notes, meter, {name: _both(name, files) for name in files}, path, titles)


def strings(kind: str, count: int, bright: float, rise: float, center: float, width: float, tremble: float = 0.0) -> Callable:
    """lines() に渡す、弓の弦の弾き方。"""
    return lambda events, name: players.bowed_line(events, name, kind, count, bright, rise, 1.6, 6.0, width, center, tremble=tremble)


def wet(page: core.Canvas, room: space.Room, db: float) -> np.ndarray:
    return space.reverb(page.data, room, db, loop=True)
