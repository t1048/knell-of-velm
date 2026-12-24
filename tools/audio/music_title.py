"""曲 title（AUD-3）: 夜の桟橋。沖の大鐘が 3 つ鳴り、4 つ目は来ない。

    .venv/Scripts/python.exe tools/audio/music_title.py

50・4/4・24 小節・115.2 秒。波はこの曲の中に入れる（題の画面には環境音が無い）。
"""

from __future__ import annotations

import inspect
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from kos import bell, core, export, players, score, space, tune  # noqa: E402

METER = score.Meter(50, 4, 24)
LUFS = -22.0
OUT = tune.ROOT / "docs/screenshots/aud3"
MARKS = {1: "鐘の 3 音と海", 7: "来ない 4 つ目", 9: "低い弦と笛", 17: "弦だけ", 23: "ほぼ無音"}

SCORE = {
    # 頭の 2 拍は無音に近い。曲が入る 0.5 秒の間に、1 打目が削られないように 3 拍目で打つ
    "鐘": """
 1 3   D3  8   .90
 3 3   F3  8   .74
 5 3   Eb3 8   .82   # 7 小節 3 拍目で 4 つ目を待たせる。何も鳴らない
""",
    "低弦": """
 1 1   D2  8   .20   # 無音から。3 つ目の鐘の前に消えて、鐘を一人にする
 3 1   D2  7   .26 ~
 9 1   D2  8   .40
11 1   C2  8   .42 ~
13 1   Bb1 8   .44 ~ # 笛の E♭ より先に低い所へ来ておく。後からは鳴らさない
15 1   C2  6   .34 ~
17 1   D2  4   .42
18 1   Bb1 4   .46 ~
19 1   A1  4   .50 ~
20 1   D2  4   .44
21 1   C2  4   .42 ~
22 1   C2  6   .30 ~
""",
    "チェロ": """
 2 1   A2  8   .18
 9 1   A2  8   .34
11 1   G2  8   .34 ~
13 1   G2  8   .36
15 1   G2  6   .28 ~
17 1   A2  4   .36
18 1   G2  4   .38 ~
19 1   C3  4   .44 ~
20 1   A2  4   .38 ~
21 1   G2  4   .36 ~
22 1   G2  6.5 .26 ~
""",
    "ヴィオラ": """
 9 3   D3  2   .24
10 1   F3  4   .32 ~
11 1   D3  4   .28 ~
12 1   C3  4   .28 ~
13 1   D3  1   .28 ~
13 2   Eb3 7   .36 ~ # 笛の 3 音目と一緒に動く
15 1   C3  5   .26 ~
17 1   D3  4   .30
18 1   D3  4   .32 ~
19 1   F3  4   .38 ~
20 1   D3  4   .32 ~
21 1   C3  4   .30 ~
22 1   C3  5   .22 ~
""",
    "笛": """
11 2   D4  2.5 .40
12 2   F4  2.5 .46
13 2   Eb4 5   .52   # ここで止まる
""",
    "独奏": """
17 1   A3  2.5 .46
17 3.5 G3  .5  .38 ~
17 4   A3  1   .44 ~
18 1   Bb3 2   .54 ~ # ため息。D-F-E♭ と同じ動き（上 3・下 2）は、鐘と笛のほかで使わない
18 3   A3  1   .48 ~
18 4   G3  1   .42 ~
19 1   C4  2   .62   # いちばん高い所
19 3   A3  1.5 .50 ~
20 1   F3  1.5 .42
20 2.5 G3  .5  .42 ~
20 3   A3  2   .52 ~
21 1   G3  2   .46
21 3   F3  1   .40 ~
21 4   Eb3 1   .38 ~
22 1   D3  4   .36 ~ # C の上の D。終わった形にしない
""",
}
# 波: (小節, 拍, 大きさ, 岸のどちら側)。鐘が黙る 7・8 小節と、最後の 2 小節で大きい
WAVES = ((2, 2.0, 0.60, -0.4), (4, 3.4, 0.50, 0.3), (7, 1.6, 1.00, -0.2), (8, 3.0, 0.72, 0.4), (10, 4.2, 0.40, -0.3), (13, 1.0, 0.34, 0.2),
         (15, 3.6, 0.52, -0.4), (18, 2.4, 0.34, 0.4), (20, 4.4, 0.36, -0.2), (22, 3.7, 0.66, 0.3), (23, 3.8, 0.90, -0.3))
GAINS = {"鐘": -3.0, "低弦": -16.0, "チェロ": -10.0, "ヴィオラ": -8.0, "笛": -5.0, "独奏": -7.0, "波": 7.0}
STRINGS = {  # 胴, 人数, 明るさ, ビブラート, 左右の中心と広がり
    "低弦": ("bass", 4, 900, 5.0, 0.15, 0.30), "チェロ": ("cello", 5, 1100, 7.0, 0.25, 0.35),
    "ヴィオラ": ("viola", 5, 1300, 8.0, -0.25, 0.35), "独奏": ("cello", 1, 1900, 15.0, -0.08, 0.0),
}


def notes() -> dict[str, list[score.Note]]:
    return {name: score.read(text, METER) for name, text in SCORE.items()}


def render(part: str) -> np.ndarray:
    page = core.Canvas(METER.seconds, loop=True)
    if part == "波":
        for i, (bar, beat, size, side) in enumerate(WAVES):
            x, crest = players.surf(f"title{i}", size, side)
            page.add(x, METER.at(bar, beat) * METER.beat - crest)
        return page.data + players.swell_bed("title", METER.seconds)
    line = notes()[part]
    if part == "鐘":
        for at, _long, freq, force, _slur in score.seconds(line, METER, "title:bell", loose=0.0, uneven=0.0):
            name = min(bell.MOTIF, key=lambda n: abs(core.hz(n) - freq))
            x = bell.ring(bell.great(name), 24.0, force, take=f"title{at:.0f}")
            page.add(core.band(core.fade_edges(x, 0.002, 4.0), None, 1500, 1), at, position=None)  # 沖の霧が高い音を吸う
        return space.reverb(page.data, "tower", -3.0, dry_db=-2.5, loop=True)
    for group in score.breaths(line):
        events = score.seconds(group, METER, f"title:{part}:{group[0].at}", loose=0.02)
        start = max(0.0, events[0][0] - 0.05)
        events = [(at - start, *rest) for at, *rest in events]
        if part == "笛":
            page.add(players.flute_line(events, "title", air=0.17, attack=0.28, release=0.9), start, 0.0, 0.22)
        else:
            kind, count, bright, shake, center, width = STRINGS[part]
            rise = 4.2 if group[0].at < 8 else (0.30 if part == "独奏" else 1.8)
            page.add(players.bowed_line(events, f"title:{part}", kind, count, bright, rise, 2.6, shake, width, center), start)
    return space.reverb(page.data, "crypt", {"笛": -5.0, "独奏": -8.0}.get(part, -9.0), loop=True)


def recipe(part: str) -> str:
    """このパートの音を決める物の全部。変わった時だけ作り直す。"""
    return part + repr((METER, SCORE.get(part), STRINGS.get(part), WAVES if part == "波" else None)) + inspect.getsource(render)


def main() -> int:
    started = time.time()
    written = notes()
    with ProcessPoolExecutor(4) as pool:
        parts = tune.play(pool, render, "title", {part: recipe(part) for part in GAINS})
        raw = tune.blend(parts, GAINS)
        shares = tune.shares(pool, parts, GAINS, raw)
        mix = export.level_loud(tune.clear_cues(raw), LUFS)
        path = export.write_ogg(tune.MUSIC / "title.ogg", mix)
        export.write_ogg(OUT / "title.ogg", mix)
        tune.save_row("title", {"stems": ["title"], "layers": [[0]]})
        back = tune.measured(path)
        figure = pool.submit(tune.roll, written, METER, {"title": back}, OUT / "title.png", MARKS)
        facts = pool.submit(tune.describe, "title.ogg", back)
        good, text = export.check([path], "bgm")
        lines = ["# title（tools/audio/music_title.py が書く）", "", *tune.notation(written, METER), tune.HEAD, facts.result(), "",
                 *shares, "", "```", text, "```", ""]
        figure.result()
    (OUT / "title.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(x for x in lines if x.count("|") < 7 or "ogg" in x))
    print(f"{time.time() - started:.1f} 秒、検査 {'合格' if good else '不合格'}")
    return 0 if good and not score.fourth_note(written, METER) else 1


if __name__ == "__main__":
    raise SystemExit(main())
