"""曲 town（AUD-5）: 沈み街。大鐘の 3 音を逆から刻む。逆なので、欠けた 4 音目の席が、刻みの先頭の空きになる。

    .venv/Scripts/python.exe tools/audio/music_town.py

付点 4 分 = 56・6/8・56 小節・120.0 秒。拍は 8 分音符で数える（1 拍 = 15,750 標本）。2 層:
town = 探索（高い撥弦・手で止めた小鐘・低い弦）、town_fight = 戦い（太鼓・弦の刻み・低いうなり。旋律なし）。
刻みは「空き・A♭・B♭・G」の 4 つで 1 回り。6 つで 1 小節なので、空きの場所が小節の中をずれていく。
戦いの大太鼓は、その空きを打つ（4 つごと）。重ねると、欠けた席に太鼓が座る。
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from kos import bell, core, field, players, score, space, tune  # noqa: E402

METER = score.Meter(168, 6, 56)
AIR = space.Room(2.0, 1.7, 0.8, 0.022, 10)  # 石の壁と水面
WIRE = ("G2", "D3", "G3", "Ab3", "C4", "D4", "Eb4", "G4")  # 弾いていない弦

# ── 刻み: 2 小節で 1 行（8 分 12 個 = 3 回り）。大文字は 1 オクターブ上を重ねる。x は G に D を添える ──
OPEN = """
.abg.abg.abg  .abg.ab..abg  .abg.abx.abg  .abg.a.g.abg
.abG.abg.abx  .aBg.abG..bg  .AbG.aBg.AbG  .ABg.ABG.ABG
"""
# 17〜32 小節は、上下 6 つの音で始まり、4 回りごとに 1 音ずつ抜け落ちる（24 回り = 6 組）。最後は A♭ だけが残る
FALL = ("Bb5", "G4", "Ab5", "Bb4", "G5")
BACK = """
.abg.abx.abg  .abg.a.g.abG  ..bg..bx..bg  ..b...bg..b.
"""  # 最後の 4 小節は A♭ も抜け、空きが 2 つに広がったまま、頭の空きへ渡す
TONES = {"a": "Ab4", "b": "Bb4", "g": "G4"}
WEIGHT = {"a": 0.42, "b": 0.50, "g": 0.36}
SWELL = (0.78, 0.84, 0.92, 0.86, 0.94, 1.02, 1.10, 1.04)  # 2 小節ごと

SCORE = {
    "撥弦・低": """
 2 1 G3     5 .40    # 奇数の小節の 1 拍目は、いつも空けておく
 4 1 D3     5 .32
 4 5 G3     3 .22
 6 1 G2+D3  8 .44
 8 4 Eb3    5 .36
10 1 C3+G3  7 .42
12 1 D3     4 .32
12 4 Ab3    4 .34
14 1 G2+D3  8 .50
16 1 Eb3    3 .36
16 4 D3     3 .28
19 4 D4     3 .20
22 4 G3     4 .26
25 4 Eb3    5 .28
28 1 G3     4 .24
30 4 C4     4 .28    # 刻みが抜けた分だけ、低い弦が間を継ぐ
32 1 Ab3    4 .24
33 1 G2+D3  8 .46
35 5 G3     2 .22
36 4 D3     5 .32
37 1 C3     8 .42
39 1 Eb3    5 .28
40 2 G3     4 .26
41 1 C3+G3  9 .46
42 5 Eb3    3 .24
43 1 F2     8 .44
44 4 C3     5 .30
45 1 Eb3    6 .38
46 5 G3     3 .22
47 1 D3+A3  10 .42
48 3 D3     4 .24    # 途切れさせず、刻みの空きへ渡す
50 1 G2     7 .42
52 1 C3     5 .32
54 1 D3     7 .36
56 4 A2     3 .26
""",
    "小鐘": """
 8 2 D5  1 .20       # 遠くで 1 つだけ。後で歩き出す音の予告
14 5 C5  1 .22
24 4 G4  1 .20
33 1 G4  1 .50       # ここから歩く。片足を引きずるので、2 歩目の後が短い
33 4 Ab4 1 .38
34 1 C5  1 .54
34 4 Bb4 1 .40
34 6 Ab4 1 .28
35 1 G4  1 .46
35 4 D4  1 .36
36 1 Eb4 1 .42       # 立ち止まる
37 1 F4  1 .40
37 4 G4  1 .36
37 6 Ab4 1 .32
38 1 C5  1 .54
38 4 D5  1 .46
39 1 Bb4 1 .48
39 5 G4  1 .30       # 1 つ遅れる
40 4 Ab4 1 .36
41 1 D5  1 .58
41 4 C5  1 .42
41 6 D5  1 .34
42 1 Eb5 1 .62       # いちばん高い所
42 4 C5  1 .42
43 1 Ab4 1 .48
43 4 Bb4 1 .36
43 6 C5  1 .30
44 1 G4  1 .44
45 1 F4  1 .38
45 5 Eb4 1 .28
46 1 Ab4 1 .36
46 4 G4  1 .26
47 4 D4  1 .24       # 歩みが遅くなり、止まる
51 2 D5  1 .18
""",
    "チェロ": """
20 1 D3  17 .24
23 1 Bb2 18 .28 ~
26 1 Bb2 18 .26 ~
29 1 C3  22 .32 ~
43 1 C3  11 .22
47 1 A2  9  .24
53 1 A2  23 .30
""",
    "低弦": """
17 1 G2  18 .28
20 1 G2  18 .32 ~
23 1 Eb2 18 .36 ~
26 1 Eb2 18 .32 ~
29 1 F2  23 .38 ~
41 1 C2  12 .24
43 1 F2  11 .26 ~
47 1 D2  9  .24
53 1 D2  23 .34
""",
}

# ── 戦いの層: 2 小節で 1 行 ──
DRUMS = {
    "大太鼓": """
X.....x.....  X.....x...o.  X...x...x...  X...x...X..o
X.....x..x..  X.....X...x.  X...X...x...  X...X..oX.xr
X.....x.....  X.....x..x..  X...x...X...  X.....x...o.
X..o..X.....  X...X...X...  X...X...X..o  X...X.oxX.Xx
x...........  x.....o.....  x.....x.....  X.....x...o.
X.....x..x..  X...x...x...  X...x...X...  X.....X..xxr
X...X...X...  X...X...X.x.  X...x...X...  X..oX..xX.xX
""",
    "中太鼓": """
....o....o.o  ...o.o....oo  ..o...o..xo.  ..o...o..x.r
...oo....o.o  ...o.o...x.r  ..x...o..xo.  ..xo..x.o..r
....o....o.o  ...o.o....oo  ..o...x...or  ...oo....x.o
....oo...o.r  ..x...x...x.  ..xo..xo..xo  ..xr..x.o.xr
............  .........o.o  ....o....o..  ...o.o...x.o
....oo...o.r  ..o...o..xo.  ..x...x...xr  ...xoo..xo.r
..xo..x...xo  ..xo..xr..x.  ..x...xo..x.  ..xr..x.r.x.
""",
    "枠": """
............  ............  ............  ..........oo
o.oo.oo.o.oo  o..o.oo.oo.o  oo.ooo.ooo.o  oo.ooo.oo.oo
............  ............  .o.o.o.o.o.o  o..o.oo..o.o
o.oo.oo.o.oo  oo.ooo.ooo.o  oo.ooo.ooo.o  o..o..o.....
............  ............  ............  .........o.o
............  .o.o.o.o.o.o  o..o.oo..o.o  o.oo.oo.o.oo
oo.ooo.ooo.o  oo.ooo.oo.oo  .o.o.o.o.o.o  oo.ooo.ooooo
""",
}
SHAPES = {"k": "R.r.rrR.r.rn", "q": "R.rr.rR.nr.r", "h": "R.rnR.rrR.nr", "t": "R.rdR.rdR.dd", "s": "R...r.R...n."}
CHOP = """
k G2 Ab2   q G2 Ab2   h G2 Ab2   h G2 F2
k G2 Ab2   q G2 Ab2   h G2 Ab2   t G2 Ab2
k G2 Ab2   q G2 Ab2   h G2 Ab2   k Eb2 F2
q Eb2 D2   h Eb2 D2   h F2 G2    t F2 Eb2
s G2 Ab2   s G2 Ab2   k C2 Eb2   q C2 Eb2
k C2 Eb2   h F2 Eb2   q Eb2 F2   k D2 Eb2
h G2 Ab2   t G2 Ab2   h D2 Eb2   t D2 Eb2
"""
WAVES = (0.80, 0.84, 0.90, 0.94, 0.88, 0.92, 0.98, 1.04, 0.84, 0.86, 0.90, 0.88, 0.92, 0.98, 1.04, 1.10,
         0.66, 0.70, 0.78, 0.84, 0.88, 0.92, 0.94, 0.98, 1.02, 1.08, 0.96, 1.06)
LOW = {
    "うなり": """
 1 1 G1  24 .34
 5 1 G1  24 .38 ~
 9 1 G1  24 .42 ~
13 1 G1  22 .46 ~
17 1 G1  36 .34
23 1 Eb2 36 .40 ~
29 1 F1  22 .46 ~
33 1 G1  22 .28
37 1 C2  36 .34
43 1 F1  12 .38 ~
45 1 Eb2 12 .38 ~
47 1 D2  11 .40 ~
49 1 G1  24 .42
53 1 D2  22 .44 ~
""",
    "震え": """
 9 1 D4  24 .24
13 1 Eb4 22 .32 ~
23 1 G3  36 .26
29 1 Ab3 22 .38 ~     # 探索の刻みが 1 音になる所を、張りつめたまま支える
37 1 G3  24 .22
41 1 Ab3 22 .30 ~
49 1 D4  24 .32
53 1 A3  22 .36
""",
}
STRINGS = {
    "チェロ": ("cello", 3, 900, 1.4, 0.25, 0.25), "低弦": ("bass", 3, 760, 1.4, 0.05, 0.2),
    "うなり": ("bass", 4, 480, 2.4, 0.0, 0.35), "震え": ("viola", 6, 1050, 3.0, 0.0, 0.6, 11.0),
}
SKINS = {"大太鼓": (50.0, 0.95, 0.32, 1.6, -0.05), "中太鼓": (98.0, 0.6, 0.34, 1.1, 0.28), "枠": None}
GAINS = {"撥弦・高": 2.5, "撥弦・低": 0.0, "小鐘": -4.5, "チェロ": -13.0, "低弦": -20.0}
FIGHT_GAINS = {"大太鼓": 4.0, "中太鼓": 3.0, "枠": 0.0, "刻み": 0.0, "うなり": -18.0, "震え": -13.0}


def ticks() -> list[score.Note]:
    """高い撥弦の刻み。"""
    out: list[score.Note] = []

    def put(at: float, key: str, force: float, octave_up: bool, low: bool = True) -> None:
        note = TONES[key]
        if low:
            out.append(score.Note(at, note, 1, round(force, 3)))
        if octave_up:
            out.append(score.Note(at, note[:-1] + "5", 1, round(force * 0.62, 3)))

    for first, table, waves in ((0, OPEN, SWELL), (48 * 6, BACK, (0.84, 0.92, 0.80, 0.66))):
        for i, row in enumerate(field.cells(table, 12)):
            for j, mark in enumerate(row):
                if mark == ".":
                    continue
                key = "g" if mark == "x" else mark.lower()
                force = WEIGHT[key] * waves[i] * (1.12 if j in (3, 6, 9) else 1.0)
                put(first + i * 12 + j, key, force, mark.isupper())
                if mark == "x":
                    out.append(score.Note(first + i * 12 + j, "D4", 2, round(force * 0.7, 3)))
    for turn in range(24):
        gone = FALL[:turn // 4]
        leaving = FALL[turn // 4] if turn // 4 < len(FALL) else ""
        for j, key in enumerate("abg"):
            at, wave = 16 * 6 + turn * 4 + j + 1, 0.98 - 0.012 * turn + 0.07 * np.sin(turn * 1.9)
            for note, force in ((TONES[key], WEIGHT[key]), (TONES[key][:-1] + "5", WEIGHT[key] * 0.62)):
                if note not in gone:
                    fade = 1 - 0.18 * (turn % 4) if note == leaving else 1.0  # 抜ける音は、4 回かけて弱くなる
                    out.append(score.Note(at, note, 1, round(force * wave * fade, 3)))
    return sorted(out, key=lambda n: (n.at, n.midi))


CALM = {"撥弦・高": ticks(), **{name: score.read(text, METER) for name, text in SCORE.items()}}
FIGHT = {"刻み": field.chops(CHOP, SHAPES, 1.0, WAVES), **{name: score.read(text, METER) for name, text in LOW.items()}}


def render(part: str) -> np.ndarray:
    page = core.Canvas(METER.seconds, loop=True)
    if part in DRUMS:
        field.play_drum(page, "town", part, field.marks(DRUMS[part], 12, 1.0), METER, 1.0, WAVES, SKINS[part])
        return field.wet(page, AIR, -13.0)
    line = (CALM | FIGHT)[part]
    if part == "刻み":
        field.play_chops(page, "town", line, METER, 1250)
        return field.wet(page, AIR, -14.0)
    if part.startswith("撥弦"):
        high = part == "撥弦・高"  # 針金を張った小さな琴。高い弦は短く、低い弦は長く残る
        for i, (at, _long, freq, force, _s) in enumerate(score.seconds(line, METER, "town:" + part, loose=0.011 if high else 0.018, uneven=0.10)):
            x = players.harp(freq, 4.5 if high else 9.0, force, f"town{part}{i}", 6.0 if high else 11.0, "small" if high else "viola", WIRE)
            page.add(x, at, 0.0, (0.28 if i % 2 else 0.12) if high else -0.25)
        return field.wet(page, AIR, -8.0)
    if part == "小鐘":
        for i, (at, _long, freq, force, _s) in enumerate(score.seconds(line, METER, "town:bell", loose=0.016, uneven=0.08)):
            note = line[i].pitch
            cast = bell.Bell("town:" + note, note, ring=2.4, beat=1.7, bright=-2.0, metal=-17.0, thud=-12.0, rough=0.008,
                             levels={"hum": -4.0, "tierce": -9.0, "quint": 3.0, "nominal": -5.0})
            page.add(players.stopped(cast, force, f"town{i}", 0.07 + 0.10 * force), at, 0.0, 0.0)
        return field.wet(page, AIR, -6.0)
    field.lines(page, "town", part, line, METER, field.strings(*STRINGS[part]))
    return field.wet(page, AIR, -11.0)


def recipe(part: str) -> str:
    code = Path(__file__).read_text(encoding="utf-8")
    return repr((part, METER, (CALM | FIGHT).get(part), DRUMS.get(part), WAVES, STRINGS.get(part), SKINS.get(part), AIR, WIRE)) + \
        code[code.index("def render"):code.index("def recipe")]


SONG = field.Song("town", METER, CALM, FIGHT, DRUMS, GAINS, FIGHT_GAINS, (-28.0, -24.0),
                  {1: "逆行の刻み", 17: "1 音ずつ抜ける", 33: "小鐘が歩く", 49: "刻みが戻る"}, recipe, tune.ROOT / "docs/screenshots/aud5")

if __name__ == "__main__":
    raise SystemExit(field.finish(SONG, render))
