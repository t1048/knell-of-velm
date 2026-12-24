"""曲 shore（AUD-3）: 弔いの岸。琴の低い弦が 3 音をゆっくり置いて黙り、笛が別の歌を歌う。

    .venv/Scripts/python.exe tools/audio/music_shore.py

63・3/4・40 小節・114.2857 秒（1 拍 = 42,000 標本）。2 層:
shore = 探索（琴・笛・弦）、shore_fight = 近くに敵がいる時に足す（太鼓・弦の刻み・低いうなり。旋律なし）。
波と風は入れない（環境音が鳴る場所を空けておく）。笛の歌は、結末の曲で長調になって戻る（audio.md 2.3）。
"""

from __future__ import annotations

import inspect
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from kos import core, export, instruments as ins, players, score, space, tune  # noqa: E402

METER = score.Meter(63, 3, 40)
CALM_LUFS, FIGHT_LUFS = -28.0, -24.0  # 探索だけ、2 層を重ねた時
OUT = tune.ROOT / "docs/screenshots/aud3"
MARKS = {1: "琴の 3 音", 13: "休み", 17: "笛の歌", 29: "琴と笛", 35: "休み", 37: "琴だけ"}
AIR = space.Room(2.1, 1.8, 0.7, 0.040, 6)  # 崖に囲まれた浜。shore の部屋より余韻を長くする

SCORE = {
    "琴": """
 1 1   D2+D3   6  .62
 2 2   A3      2  .30
 2 3   D4      2  .37
 3 1   D2+D3   5  .40   # 曲は 6 秒かけて入るので、頭の D はほとんど聞こえない。ここで置き直す
 3 2.5 E4      2  .25
 5 1   F2+F3   6  .60
 6 1.5 C4      2  .33
 6 3   A3      2  .28
 7 2   G3      3  .22   # 1 番目より 1 音少なく、遅い
 9 1   Eb2+Eb3 6  .66
10 2   G3      2  .27
10 3   D4      4  .33   # 解けない長 7 度を残して、ここから 6 小節黙る
17 1   D2      3  .42
17 2   A2      2  .26
18 1   G2      3  .40
18 3   D3      2  .24
19 1   C3      3  .38
19 2.5 G3      2  .22
20 1   D2+A2   3  .42
20 3   F3      2  .26
21 1   F2      3  .42
21 2   C3      2  .26
22 1   A2      3  .40
22 3   E3      2  .24
23 1   D3      3  .36
24 1   A2+E3   3  .42
24 3   C4      2  .22
25 1   G2+D3   3  .50
25 2.5 B3      2  .30   # 6 度の B。ここだけ明るむ
26 1   C3+G3   3  .42
27 1   F2      3  .44
27 2   C3      2  .28
28 1   A2      3  .36
28 2.5 E3      2  .22
29 1   D2+D3   4  .56   # 同じ 3 音を、倍の速さで
29 3   A3      2  .27
30 2.5 D4      2  .24
31 1   F2+F3   4  .56
31 3   C4      2  .28
32 1.5 A3      2  .24
33 1   Eb2+Eb3 6  .62
34 1.5 G3      3  .24
37 1   G2+D3   4  .44
37 3   G3      2  .30
38 1.5 C4      3  .33
39 1   D4      2  .22
39 2.5 G3      3  .20
40 3   G2      2  .30   # 終わらせず、頭の D へ渡す
""",
    "笛": """
17 2   E4  1   .40
17 3   G4  1   .46 ~
18 1   A4  2   .56 ~
18 3   B4  1   .52 ~
19 1   A4  1.5 .52
19 2.5 G4  .5  .42 ~
19 3   E4  1   .42 ~
20 1   D4  2.3 .40 ~
21 2   G4  1   .46
21 3   A4  1   .50 ~
22 1   C5  2   .62 ~
22 3   B4  1   .54 ~
23 1   G4  1.5 .50
23 2.5 A4  .5  .46 ~
23 3   F4  1   .44 ~
24 1   E4  2.4 .42 ~
25 1   D5  2   .68      # いちばん高い所
25 3   C5  1   .58 ~
26 1   B4  1.5 .56 ~
26 2.5 A4  .5  .48 ~
26 3   G4  1   .46 ~
27 1   A4  1   .50
27 2   F4  2   .44 ~
28 1   E4  2.5 .38 ~    # 落ち着く D へは行かない
29 2   E4  .5  .34      # 2 回目は半分の長さで、言いさしになる
29 2.5 G4  .5  .40 ~
29 3   A4  2.5 .50 ~
31 1.5 A4  .5  .44
31 2   C5  1.5 .54 ~
32 1   A4  1   .46
32 2   G4  .5  .40 ~
32 2.5 F4  1.2 .40 ~
33 2   D4  4   .38      # E♭ の上の D。琴と一緒に消える
""",
    "チェロ": """
21 1   C3  6   .28
23 1   A2  6   .28 ~
25 1   B2  3   .36
26 1   C3  6   .34 ~
28 1   A2  2.5 .26 ~
29 1   A2  6   .26
31 1   A2  5   .28 ~
""",
    "低弦": """
21 1   F2  3   .26
22 1   E2  3   .28 ~
23 1   D2  3   .28 ~
24 1   A1  3   .28 ~
25 1   G1  3   .36
26 1   C2  3   .34 ~
27 1   F2  3   .32 ~
28 1   E2  2.5 .26 ~
29 1   D2  6   .26
31 1   D2  5   .26 ~
""",
}

# ── 戦いの層: 1 小節 = 8 分 6 つ。X 強い、x 中、o 弱い、r 16 分 2 つ、. 休み。4 小節ごとに 1 行 ──
DRUMS = {
    "大太鼓": """
X.....  X..x..  X.....  X...x.
X.....  X..x..  X....o  x.X..x
X.....  X..x..  X.....  X.x.X.
X.....  ...x..  X.....  x..X.r
x.....  x.....  x.....  x...o.
X.....  X..o..  X.....  X...x.
X..x..  X.....  X..x..  x.X.X.
X.....  X..x..  X.....  X...x.
X.....  ......  X.....  ...x..
X.....  X..x..  X..x..  x.x.Xr
""",
    "中太鼓": """
......  ....o.  ...x..  ..o..r
...x.o  ....o.  ...x.o  .o.o.r
...x.o  ..o..o  ...x..  .r.r.x
..o..o  X....r  ..o..o  .ox..X
...o..  ...o..  ...o.o  ..o..r
...x..  ....oo  ...x.o  ..o..r
...x.o  ...x.o  ..x..o  .r.r.r
...x..  ....o.  ...x.o  ..o..r
......  x..o.r  ......  x.ro.r
...x.o  ..o..o  ..x.xr  .r.r.r
""",
    "枠": """
......  ......  ......  ......
......  ......  ......  ....oo
o.oo.o  .oo.oo  o.oo.o  .oo.o.
......  ......  ......  ......
......  ......  ......  ......
o..o.o  .oo..o  o..o.o  .oo.oo
o.oo.o  .oo.oo  o.oo.o  .oo.o.
......  ......  ......  ....oo
......  ......  ......  ......
o.oo.o  .oo.oo  o.oo.o  oooo.o
""",
}
# 弦の刻み: 形・根の音・隣の音。根は探索の和音に付いて動く。R 強い根、r 根、n 隣、d 根を 16 分で 2 つ
CELLS = {"a": "R.rr.r", "b": "R.rR.n", "c": "R.r.dr", "d": "RrnR.d", "e": "R.dRrn", "s": "R..r.."}
CHOP = """
a D2 C2   b D2 C2   a D2 C2   d D2 Eb2
a F2 E2   b F2 G2   a F2 E2   d F2 E2
a Eb2 D2  b Eb2 D2  a Eb2 D2  d Eb2 D2
s D2 C2   s D2 C2   b D2 C2   e D2 C2
a D2 C2   a G1 A1   a C2 D2   b D2 C2
a F2 E2   a A1 G1   a D2 C2   c A1 G1
a G1 A1   a C2 D2   a F2 E2   d A1 C2
a D2 C2   b D2 C2   a F2 E2   b F2 E2
s Eb2 D2  d Eb2 D2  s D2 C2   c D2 C2
a G1 A1   b G1 A1   c G1 A1   e G1 A1
"""
LOW = {
    "うなり": """
 1 1  D2  12 .34
 5 1  F1  12 .36 ~
 9 1  Eb2 12 .40 ~
13 1  D2  12 .44 ~
17 1  D2  12 .28
21 1  D2  12 .32 ~
25 1  D2  12 .38 ~
29 1  D2  12 .36
33 1  Eb2 6  .42 ~
35 1  D2  6  .40 ~
37 1  G1  11 .44 ~
""",
    "震え": """
 9 1  G3     12 .22
13 1  D3     12 .40    # 探索の層が黙る所。戦いだけの時の張りになる
15 1  A3     6  .34
33 1  G3     6  .28
35 1  D3     6  .34
37 1  D3     11 .36
39 1  G3     5  .40
""",
}
SHAPE = (0.80, 0.90, 1.00, 0.84, 0.74, 0.84, 1.00, 0.88, 0.80, 1.06)  # 4 小節ごとの強さ。寄せては返す
FORCE = {"X": 0.95, "x": 0.66, "o": 0.40}
GAINS = {"琴": 0.0, "笛": -9.0, "チェロ": -13.0, "低弦": -21.0}
FIGHT_GAINS = {"大太鼓": 4.0, "中太鼓": 2.0, "枠": -2.0, "刻み": 0.0, "うなり": -16.0, "震え": -12.0}
STRINGS = {  # 胴, 人数, 明るさ, 立ち上がり, 左右の中心と広がり, 震え
    "チェロ": ("cello", 3, 950, 1.3, 0.25, 0.25, 0.0), "低弦": ("bass", 2, 800, 1.3, 0.1, 0.15, 0.0),
    "うなり": ("bass", 4, 520, 2.4, 0.0, 0.35, 0.0), "震え": ("viola", 6, 1100, 3.0, 0.0, 0.6, 10.5),
}


def beats(text: str) -> list[tuple[float, str]]:
    """太鼓の表 → (拍, 印)。"""
    return [(METER.at(i + 1) + j * 0.5, mark) for i, bar in enumerate(text.split()) for j, mark in enumerate(bar) if mark != "."]


def chops() -> list[score.Note]:
    cells = CHOP.split()
    out = []
    for i in range(METER.bars):
        shape, root, near = cells[i * 3:i * 3 + 3]
        wave = SHAPE[i // 4] * (0.94 + 0.04 * (i % 4))
        for j, mark in enumerate(CELLS[shape]):
            at = METER.at(i + 1) + j * 0.5
            if mark == "d":
                out += [score.Note(at, root, 0.25, round(0.38 * wave, 2)), score.Note(at + 0.25, root, 0.25, round(0.52 * wave, 2))]
            elif mark != ".":
                out.append(score.Note(at, near if mark == "n" else root, 0.5, round({"R": 0.90, "r": 0.46, "n": 0.60}[mark] * wave, 2)))
    return out


def notes() -> tuple[dict[str, list[score.Note]], dict[str, list[score.Note]]]:
    calm = {name: score.read(text, METER) for name, text in SCORE.items()}
    return calm, {"刻み": chops(), **{name: score.read(text, METER) for name, text in LOW.items()}}


def render(part: str) -> np.ndarray:
    page = core.Canvas(METER.seconds, loop=True)
    if part in DRUMS:
        return drums(part, page)
    calm, fight = notes()
    line = (calm | fight)[part]
    if part == "琴":
        for i, (at, _long, freq, force, _s) in enumerate(score.seconds(line, METER, "shore:harp", loose=0.018, uneven=0.07)):
            page.add(players.harp(freq, 13.0 if freq < 120 else 9.0, force, f"shore{i}"), at, 0.0, -0.22 + 0.10 * np.log2(freq / 150))
        return space.reverb(page.data, AIR, -9.0, loop=True)
    if part == "刻み":
        for i, (at, long, freq, force, _s) in enumerate(score.seconds(line, METER, "shore:chop", loose=0.007, uneven=0.09)):
            page.add(players.stroke(freq, max(long, 0.3), force, f"shore{i}", "cello", 4, 1300), at)
            if force > 0.75:  # 強い音だけ 1 オクターブ上を重ねる。小さなスピーカーでも拍が分かる
                page.add(players.stroke(freq * 2, 0.34, force * 0.8, f"shore{i}up", "cello", 3, 1700), at, -7.0)
        return space.reverb(page.data, AIR, -13.0, loop=True)
    for group in score.breaths(line):
        events = score.seconds(group, METER, f"shore:{part}:{group[0].at}", loose=0.022)
        start = max(0.0, events[0][0] - 0.05)
        events = [(at - start, *rest) for at, *rest in events]
        if part == "笛":
            page.add(players.flute_line(events, "shore", air=0.15, attack=0.18, release=0.6), start, 0.0, 0.25)
        else:
            kind, count, bright, rise, center, width, shiver = STRINGS[part]
            page.add(players.bowed_line(events, f"shore:{part}", kind, count, bright, rise, 1.6, 6.0, width, center, tremble=shiver), start)
    return space.reverb(page.data, AIR, {"笛": -7.0}.get(part, -11.0), loop=True)


def drums(part: str, page: core.Canvas) -> np.ndarray:
    gen = core.rng("shore:" + part)
    for i, (beat, mark) in enumerate(beats(DRUMS[part])):
        hits = [(beat, 0.34), (beat + 0.25, 0.50)] if mark == "r" else [(beat, FORCE[mark])]
        for j, (at, force) in enumerate(hits):
            force *= gen.uniform(0.92, 1.07) * SHAPE[int(at // METER.beats) // 4]
            when = max(0.0, at * METER.beat + float(np.clip(gen.normal(0, 0.006), -0.012, 0.012)))
            if part == "大太鼓":  # 濡れた皮。低く、余韻は短め
                page.add(ins.drum(f"shore_big{i}{j}", 57 * gen.uniform(0.985, 1.015), 1.5, force, 0.28, 2.4), when, 0.0, -0.05)
            elif part == "中太鼓":
                page.add(ins.drum(f"shore_mid{i}{j}", 92 * gen.uniform(0.98, 1.02), 0.8, force, 0.32, 1.4), when, 0.0, 0.28)
            else:
                page.add(players.rim(f"shore{i}{j}", force), when, 0.0, -0.35)
    return space.reverb(page.data, AIR, -12.0, loop=True)


def recipe(part: str) -> str:
    """このパートの音を決める物の全部。変わった時だけ作り直す。"""
    own = {"刻み": (CELLS, CHOP)}.get(part) or SCORE.get(part) or LOW.get(part) or DRUMS.get(part)
    source = inspect.getsource(drums if part in DRUMS else render) + inspect.getsource(chops if part == "刻み" else beats)
    return part + repr((METER, own, STRINGS.get(part), FORCE, SHAPE, AIR)) + source


def main() -> int:
    started = time.time()
    calm_notes, fight_notes = notes()
    with ProcessPoolExecutor(4) as pool:
        parts = tune.play(pool, render, "shore", {part: recipe(part) for part in (*GAINS, *FIGHT_GAINS)})
        calm, fight = tune.blend(parts, GAINS), tune.blend(parts, FIGHT_GAINS)
        shares = [*tune.shares(pool, parts, GAINS, calm), "", *tune.shares(pool, parts, FIGHT_GAINS, fight), ""]
        calm = export.level_loud(tune.clear_cues(calm), CALM_LUFS)
        fight = tune.fit_layer(calm, tune.clear_cues(fight), FIGHT_LUFS)
        sounds = {"shore": calm, "shore_fight": fight, "shore_both": calm + fight}
        list(pool.map(export.write_ogg, [tune.MUSIC / "shore.ogg", tune.MUSIC / "shore_fight.ogg", OUT / "shore.ogg", OUT / "shore_both.ogg"],
                      [calm, fight, calm, calm + fight]))
        tune.save_row("shore", {"stems": ["shore", "shore_fight"], "layers": [[0, -80], [0, 0]], "rest": [8, 45, 6]})
        paths = [tune.MUSIC / "shore.ogg", tune.MUSIC / "shore_fight.ogg", OUT / "shore_both.ogg"]
        back = {name: tune.measured(path) for name, path in zip(sounds, paths)}
        back["shore_both"] = back["shore"] + back["shore_fight"]  # ゲームと同じく、圧縮した後の 2 本を足す
        figure = pool.submit(tune.roll, calm_notes | fight_notes, METER, back, OUT / "shore.png", MARKS)
        facts = [pool.submit(tune.describe, name, x) for name, x in back.items()]
        good, text = export.check(paths, "bgm")
        gap = len(back["shore"]) - len(back["shore_fight"])
        lines = ["# shore（tools/audio/music_shore.py が書く）", "", "## 探索の層", "", *tune.notation(calm_notes, METER), "## 戦いの層", "",
                 *tune.notation(fight_notes, METER), *(f"{name}\n\n```{text_}```\n" for name, text_ in DRUMS.items()),
                 "## 実測（圧縮した後）", "", tune.HEAD, *(f.result() for f in facts), "", f"- 2 層の標本の数の差 {gap}", ""]
        lines += [*shares, "```", text, "```", ""]
        figure.result()
    both = score.fourth_note(calm_notes | fight_notes, METER)
    lines.insert(2, f"- 2 層を重ねた時の 4 音目の規則: {'触れる所 0' if not both else '／'.join(both)}\n")
    (OUT / "shore.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(x for x in lines if x.startswith(("- ", "| shore")) or x.count("|") == 3 or "PASS" in x or "FAIL" in x))
    print(f"{time.time() - started:.1f} 秒、検査 {'合格' if good else '不合格'}")
    return 0 if good and not gap and not both else 1


if __name__ == "__main__":
    raise SystemExit(main())
