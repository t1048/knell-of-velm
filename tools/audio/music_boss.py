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

METER = score.Meter(126, 4, 64)
BASE_LUFS, DRUM_LUFS, VOICE_LUFS = -21.5, -19.5, -20.0  # 土台だけ、土台 + 太鼓、土台 + 声
PEAK = -4.0  # 3 層を重ねた時の山 dBFS。効果音が乗る余裕を残す
LEAD = 0.06  # 曲は 0.05 秒で入る。1 打目が削られないよう、小節の頭を 0.06 秒に置く（輪を回すだけ）
OUT = tune.ROOT / "docs/screenshots/aud4"
MARKS = {1: "漕ぎ出す", 9: "3 音 = 4 小節", 17: "2 小節", 25: "太鼓だけ", 33: "1 小節", 49: "4 小節と 1 小節", 57: "8 分 3 つ", 61: "ほどける"}
AIR = space.Room(1.9, 1.5, 0.6, 0.035, 8)

SCORE = {
    "独奏": """
10 3   G3   2   .42
11 1   F3   3   .50 ~
11 4   Eb3  1   .42 ~
12 1   C3   5   .44 ~   # 刻みが黙る小節。息だけが残る
14 1   G3   3   .50
14 4   Bb3  1   .52 ~
15 1   G3   2   .54 ~
15 3   F3   2   .46 ~
16 1   G3   3.5 .40 ~
17 1   C4   3   .58     # 上がろうとして、同じ所へ戻る
17 4   Db4  1   .60 ~
18 1   C4   2   .56 ~
18 3   Bb3  2   .50 ~
19 1   G3   6   .48 ~
21 1   C4   3   .62     # もう 1 度。1 音だけ高く届いて、もっと落ちる
21 4   Eb4  1   .66 ~
22 1   F4   3   .70 ~
22 4   Eb4  1   .60 ~
23 1   C4   2   .58 ~
23 3   Bb3  2   .52 ~
24 1   G3   4   .44 ~
29 3   Db4  2   .40     # 言いさし
30 1   C4   5   .36 ~
49 1   G4   3   .70
49 4   F4   1   .64 ~
50 1   Eb4  4   .62 ~
51 1   F4   2   .64
51 3   Db4  2   .58 ~
52 1   C4   4   .52 ~
53 1   G4   3   .74
53 4   Bb4  1   .76 ~
54 1   G4   2   .72 ~
54 3   F4   2   .62 ~
55 1   Eb4  2   .60 ~
55 3   F4   1   .60 ~
55 4   Eb4  1   .56 ~
56 1   Db4  4   .54 ~
57 1   Eb4  3   .64
57 4   Db4  1   .58 ~
58 1   C4   4   .54 ~
59 1   Db4  3   .54
59 4   C4   1   .48 ~
60 1   Bb3  2   .44 ~
60 3   G3   5   .38 ~   # 太鼓だけになっても、弓を離せない
""",
    "弦": """
33 1   C4   7.6 .40
35 1   Eb4  4   .44
36 1   Db4  3.8 .42 ~
37 1   C4   7.6 .44
39 1   Bb3  4   .42
40 1   Db4  3.8 .46 ~
41 1   F4   8   .54
43 1   Eb4  7.8 .52 ~
45 1   Db4  8   .54
47 1   C4   4   .50 ~
48 1   Bb3  4   .52 ~
""",
    "低弦": """
 1 1   C2  15.6 .40
 5 1   C2  12   .44
 8 1   Db2  3.8 .46 ~
 9 1   C2   4   .54
10 1   Eb2  4   .54 ~
11 1   Db2  5   .56 ~   # 12 小節目は 1 拍だけ残して黙る
13 1   C2   4   .56
14 1   Eb2  4   .56 ~
15 1   Db2  5   .58 ~
17 1   C2   7.8 .50
19 1   Bb1  7.8 .50
21 1   F2   7.8 .54
23 1   Db2  7.8 .56
25 1   C2  15.6 .30
29 1   G1  15.6 .36
33 1   C2   8   .50
35 1   Eb2  4   .52 ~
36 1   Db2  4   .52 ~
37 1   C2   8   .52
39 1   Bb1  4   .52 ~
40 1   Db2  4   .54 ~
41 1   F2   8   .56
43 1   Eb2  8   .56 ~
45 1   Db2  8   .58 ~
47 1   C2   4   .56 ~
48 1   Bb1  4   .56 ~
49 1   C2   4   .60
50 1   Eb2  4   .60 ~
51 1   Db2  4   .60 ~
52 1   C2   4   .58 ~
53 1   C2   4   .62
54 1   Eb2  4   .62 ~
55 1   Db2  4   .62 ~
56 1   Bb1  4   .60 ~
57 1   F2   4   .64
58 1   Eb2  4   .64 ~
59 1   Db2  8   .64 ~
61 1   C2  11   .42
64 1   Db2  4   .44 ~   # 半音上で終わり、頭の C へ落ちる
""",
}

# ── 弦の刻み: 1 小節 = 8 分 8 つ。R 強い根、r 弱い根、1 2 3 = C E♭ D♭、n = 裏の D♭、. 休み。行 = 4 小節、後ろは根の音 ──
CHOP = """
R..r..r. R..r..r. R..r..r. R..r..rn  C C C C
R.rr..r. R..r..r. R.rr..r. R..r.nr.  C C C Db
R.rR..r. R.rR..r. R.rR..R. r.......  C Eb Db C
R.rR..r. R.rR..r. R.rR..R. r.....rr  C Eb Db C
1.r1..2. 2.r3.... 1.r1..2. 2.r3....  C C Bb Bb
1.r1..2. 2.r3...r 1.r1..2. 2.r3..rr  F F Db Db
r....... r....... r....... r.....r.  C C C C
r..r.... r....... r..r.... r..r.rrr  G G G G
1.r2.r3. 1.r2.r3. 1.r2.r3. 1.r2.r3n  C C Eb Db
1.r2.r3. 1.r2.r3. 1.r2.r3. 1.r2.r3n  C C Bb Db
1.r2.r3. 1.r2.r3. 1.r2.r3. 1.r2.r3n  F F Eb Eb
1.r2.r3. 1.r2.r3n 1.r2.r3. 1rr2rr3r  Db Db C Bb
R.rR.rR. R.rR.rR. R.rR.rR. R.r...r.  C Eb Db C
R.rR.rR. R.rR.rR. R.rR.rR. R.rR.rRr  C Eb Db Bb
R.rR.rRr R.rR.rRr R.rR.rRr RrrRrrRr  F Eb Db Db
R..r..r. R..r.... R....... n.......  C C C C
"""
# 1 オクターブ上の刻み（33 小節目から）。後の 1 音ほど近づき、最後は 8 分音符 3 つで自分の尾を踏む
HIGH = """
........ ........ ........ ........
........ ........ ........ ........
........ ........ ........ ........
........ ........ ........ ........
........ ........ ........ ........
........ ........ ........ ........
........ ........ ........ ........
........ ........ ........ ........
1..2..3. 1..2..3. 1..2..3. 1..2..3.
1..2..3. 1..2..3. 1..2..3. 1.12..3n
1..2..3. 1.12..3. 1..2..3. 1.12..3n
1.12.23. 1.12.23. 1.12.23. 1.12.233
1..2..3. 1..2..3. 1..2..3. 1..2..3.
1.12..3. 1.12..3. 1.12.23. 1.12.233
12312312 12312312 12312312 12312312
1..2..3. 1..2.... 1....... ........
"""

# ── 太鼓: X 強い、x 中、o 弱い、r 16 分 2 つ、. 休み ──
DRUMS = {
    "中太鼓": """
X..x..x. X..x..o. X..x..x. X..x..xo
X..x..x. X.ox..o. X..x..x. X..x.ox.
X..x..x. X..x..x. X..x..x. o.......
X..x..x. X..x..x. X..x..xo o.....ox
X..x..x. X..x.... X..x..x. X..x..o.
X..x..x. X..x..oo X.ox..x. X..x..xr
x..o..x. x..o..o. x..o..x. x..o.oo.
x..o..x. x..o..oo x..x..x. x.ox.oxr
X..x..x. X..x..x. X.ox..x. X..x..xo
X..x..x. X.ox..x. X..x..x. X.ox.oxr
X..x..x. X.ox..x. X..x..xo X.ox..xr
X.ox..x. X.ox..xo X.ox.ox. XoxXoxXr
X..X..x. X..X..x. X..X..x. X..x..xo
X..X..x. X.oX..x. X..X..xo X.oX.oxr
X.oX.oX. X.oX.oXo X.oX.oX. XoxXoxXr
X..x..x. X..x.... X....... o.....o.
""",
    "小太鼓": """
........ ....o... ........ ....o..o
..o..o.. ..o.o... ..o..o.. ..o.o..o
.oo..o.. .oo..o.. .oo.oo.o ........
.oo..o.. .oo..o.. .oo.oo.o ......oo
.oo.oo.o .oo.o... .oo.oo.o .oo.o...
.oo.oo.o .oo.oo.. .oo.oo.o .oo.oo.r
........ ........ ........ .......o
........ ....o... ..o..o.. .oo.oooo
.oo.oo.o .oo.oo.o .oo.oo.o .oo.oo.r
.oo.oo.o .oo.oo.o .oo.oo.o .oo.oo.r
.oo.oo.o .oo.oo.r .oo.oo.o .oo.oo.r
.oooooor .oo.oo.r .oooooor oooooorr
.oo.oo.o .oo.oo.o .oo.oo.o .oo.oo.r
.oo.oo.r .oo.oo.o .oooooor .oo.oorr
.oooooor .oooooor .oooooor oooooorr
.oo.oo.. ....o... ........ ........
""",
    # 櫂を漕ぐ拍。1 つ目で引き、2 つ目で押し切り、3 つ目で水から上がる。引く回数が 2 小節に 1 回 → 毎小節 → 3 回に増える
    "櫂": """
X.....o. ...x.... X.....o. ...x..o.
X.....o. ...x..o. X..x..o. ...x..x.
X..x..o. X..x..o. X..x..x. X.......
X..x..o. X..x..o. X..x..x. X.....o.
X..x..o. X..x..o. X..x..o. X..x..o.
X..x..o. X..x..x. X..x..o. X..x..xo
X....... x..o.... X....... x..o..o.
X..o.... x..o.... X..x..o. X..x..xx
X..x..x. X..x..o. X..x..x. X..x..xo
X..x..x. X..x..o. X..x..x. X..x.ox.
X..x..x. X..x..xo X..x..x. X..x.oxo
X..x..x. X..x..xo X..x.ox. X.xX.xXo
X..X..x. X..X..x. X..X..x. X.....o.
X..X..x. X..X..x. X..X..xo X..X.xX.
X..X..X. X..X..X. X..X..Xo X.xX.xXx
X..x..o. X....... X....... x.....o.
""",
}

# ── 声（言葉なし）。土台が待つ小節を埋める ──
CHANT = {
    "声・上": """
 1 1   C4  15   .34
 5 1   C4  11   .40
 7 4   Db4  5.4 .44
12 1   C4  1.5  .56     # 刻みが黙る 1 小節に、3 音を全部押し込む
12 2.5 Eb4 1.5  .60
12 4   Db4 1.4  .54
13 1   C4   7   .42
16 1   C4  1.5  .58
16 2.5 Eb4 1.5  .62
16 4   Db4 1.4  .56
18 3   C4  1.5  .52     # 2 小節の形の、半小節の待ち。次の頭へかぶさる
18 4.5 Eb4 1.5  .56
19 2   Db4 5    .48
20 3   C4  1.5  .54
20 4.5 Eb4 1.5  .58
21 2   Db4 5    .50
22 3   C4  1.5  .56
22 4.5 Eb4 1.5  .60
23 2   Db4 5    .52
24 3   C4  1.5  .58
24 4.5 Eb4 1.5  .60
25 1   G4   6   .58     # 聖歌。太鼓の上に声だけ
26 3   F4   6   .54
28 1   Eb4  4   .50
29 1   F4   7.6 .54
31 1   Db4  8   .52
33 1   C4   3   .56
33 4   Eb4  3   .60
34 3   Db4  2.2 .54
35 1   C4   3   .56
35 4   Eb4  3   .60
36 3   Db4  2.2 .54
37 1   C4   3   .58
37 4   Eb4  3   .62
38 3   Db4  2.2 .56
39 1   C4   3   .58
39 4   Eb4  3   .62
40 3   Db4  2.2 .58
41 1   F4   6   .62
42 3   G4   2.2 .64
43 1   Bb4  6   .68
44 3   G4   2.2 .62
45 1   F4   6   .62
46 3   Eb4  2.2 .58
47 1   Db4  8   .58
49 1   C5   1.5 .64
49 2.5 Eb5  1.5 .68
49 4   Db5  1.4 .60
51 1   C5   1.5 .64
51 2.5 Eb5  1.5 .68
51 4   Db5  5   .60
53 1   C5   1.5 .66
53 2.5 Eb5  1.5 .70
53 4   Db5  1.4 .62
55 1   C5   1.5 .66
55 2.5 Eb5  1.5 .70
55 4   Db5  5   .62
57 1   C5   1.5 .68
57 2.5 Eb5  1.5 .72
57 4   Db5  1.4 .64
58 1   C5   1.5 .68
58 2.5 Eb5  1.5 .72
58 4   Db5  1.4 .64
59 1   C5   1.5 .68
59 2.5 Eb5  1.5 .72
59 4   Db5  5   .64
61 1   C5   6   .50
62 3   Bb4  4   .44
63 3   G4   3   .40
64 2   Db4  3.2 .40
""",
    "声・下": """
 5 1   G3  11   .36
 7 4   F3   5.4 .38
12 1   G3   4   .44
13 1   G3   7   .40
16 1   G3   4   .46
18 3   G3   3   .42
19 2   F3   5   .42
20 3   G3   3   .44
21 2   F3   5   .44
22 3   G3   3   .46
23 2   F3   5   .46
25 1   C4   6   .48
26 3   Bb3  6   .46
28 1   G3   4   .42
29 1   Bb3  4   .46
30 1   G3   4   .42
31 1   F3   8   .46
33 1   G3   8   .46
35 1   Bb3  8   .46
37 1   G3   8   .48
39 1   F3   8   .48
41 1   C4   6   .52
42 3   Bb3  2.2 .52
43 1   Eb4  6   .54
44 3   Bb3  2.2 .52
45 1   Bb3  6   .52
46 3   G3   2.2 .50
47 1   F3   8   .50
50 1   C4   1.5 .54     # 上の声の 1 小節後を、同じ 3 音が追う
50 2.5 Eb4  1.5 .58
50 4   Db4  1.4 .52
52 1   C4   1.5 .54
52 2.5 Eb4  1.5 .58
52 4   Db4  1.4 .52
54 1   C4   1.5 .56
54 2.5 Eb4  1.5 .60
54 4   Db4  1.4 .54
56 1   C4   1.5 .56
56 2.5 Eb4  1.5 .60
56 4   Db4  1.4 .54
57 1   G3   8   .52
59 1   F3   8   .52
61 1   G3   8   .42
63 1   F3   7   .38
""",
}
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
        tune.save_row("boss", {"stems": list(stems), "layers": [[0, 0, -80], [0, 0, 0], [0, -80, 0]], "by_boss": {"izel": 2}})
        raw, clean, base = {}, {}, None  # この PC は空きが 2 GB を切ることがある。使い終えた大きな配列から手放す
        back = {name: tune.measured(path).astype(np.float32) for name, path in zip(stems, paths)}
        stems = {}
        sizes = sorted({len(x) for x in back.values()})
        heard = {"ガルム（土台 + 櫂）": OUT / "boss_garum.ogg", "ガルム後半（3 層）": OUT / "boss_garum_half.ogg", "イゼル（土台 + 声）": OUT / "boss_izel.ogg"}
        mixes = {name: sum(back[stem] for stem in used) for name, used in zip(heard, (("boss", "boss_drum"), tuple(back), ("boss", "boss_voice")))}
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
