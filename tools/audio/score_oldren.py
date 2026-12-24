"""曲 oldren の譜（tools/audio/music_oldren.py が弾く）。書き方は kos/score.py。B♭（4 音目）は、どこにも書かない。

100・4/4・52 小節・124.8 秒。子守歌の 1 句は「長・短・長」（3 拍・1 拍・4 拍）。
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from kos import field, score  # noqa: E402

METER = score.Meter(100, 4, 52)
MARKS = {1: "低い弦", 5: "子守歌 1 番", 21: "声だけ", 29: "子守歌 2 番", 45: "崩れる"}

# ── oldren: 1 段階目も 2 段階目も鳴る土台 ──
BASE = {
    "低弦": """
 1 1  D2  7.8 .40
 3 1  D2  4   .42
 4 1  A1  3.8 .40 ~
 5 1  D2  4   .46
 6 1  C2  4   .44 ~
 7 1  G1  4   .44 ~
 8 1  D2  3.8 .44 ~
 9 1  D2  4   .46
10 1  C2  4   .46 ~
11 1  F2  4   .50 ~
12 1  D2  3.8 .46 ~
13 1  A1  4   .52
14 1  C2  4   .50 ~
15 1  A1  4   .48 ~
16 1  D2  3.8 .44 ~
17 1  D2  4   .44
18 1  Eb2 8   .46 ~    # 歌が止まる所。根も一緒に浮いたまま
20 1  A1  3.6 .34
21 1  D2  8   .34
23 1  C2  7.6 .34 ~
25 1  D2  4   .36
26 1  C2  4   .36 ~
27 1  F2  4   .38 ~
28 1  A1  3.8 .40 ~
29 1  D2  4   .52
30 1  C2  4   .52 ~
31 1  G1  4   .52 ~
32 1  D2  3.8 .52 ~
33 1  D2  4   .54
34 1  C2  4   .54 ~
35 1  F2  4   .58 ~
36 1  D2  3.8 .54 ~
37 1  A1  4   .60
38 1  C2  4   .58 ~
39 1  A1  4   .56 ~
40 1  D2  3.8 .52 ~
41 1  D2  4   .52
42 1  Eb2 8   .54 ~
44 1  A1  3.8 .46
49 1  C2  7.8 .34
51 1  Eb2 7.6 .42 ~
""",
    "弦・中": """
21 1  A3  7.6 .22
23 1  G3  7.6 .22
29 1  A3  4   .34
30 1  G3  8   .34 ~
32 1  F3  3.8 .32 ~
33 1  A3  4   .36
34 1  G3  4   .36 ~
35 1  A3  7.8 .40 ~
37 1  C4  8   .44
39 1  A3  7.8 .40 ~
41 1  A3  4   .38
42 1  G3  7.8 .38 ~
""",
}
# 1 小節 = 8 分 8 つ。ゆりかごの揺れ（1 拍目に重さ、3 拍目に返し）。45 小節から、揺れが崩れて刻みだけになる
SHAPES = {
    "-": "........", "p": "R.......", "l": "R...r...", "m": "R...r.r.", "n": "R..rr.r.",
    "r": "R.r.r.r.", "t": "R.r.r.rn", "u": "R.rrR.rn", "v": "RrrnRrrn", "w": "R.r..r..", "x": "R..r..r.",
}
CHOP = """
p D2 Eb2   l D2 Eb2   m D2 Eb2   m A1 C2
m D2 Eb2   m C2 D2    m G1 A1    m D2 Eb2   m D2 Eb2   m C2 D2    n F2 E2    m D2 Eb2
n A1 G1    n C2 D2    n A1 G1    m D2 Eb2   m D2 Eb2   l Eb2 F2   p Eb2 F2   - A1 G1
- D2 Eb2   - D2 Eb2   - C2 D2    - C2 D2    p D2 Eb2   p C2 D2    l F2 E2    m A1 G1
r D2 Eb2   r C2 D2    r G1 A1    r D2 Eb2   t D2 Eb2   r C2 D2    t F2 E2    t D2 Eb2
t A1 G1    t C2 D2    u A1 G1    t D2 Eb2   t D2 Eb2   t Eb2 F2   r Eb2 F2   u A1 G1
u D2 Eb2   v D2 Eb2   x D2 Eb2   u D2 Eb2   w C2 D2    x C2 D2    w Eb2 D2   p Eb2 D2
"""
WAVES = (0.62, 0.64, 0.66, 0.66, 0.68, 0.68, 0.70, 0.70, 0.72, 0.72, 0.76, 0.72, 0.78, 0.76, 0.74, 0.68, 0.68, 0.64, 0.56, 0.5,
         0.5, 0.5, 0.5, 0.5, 0.52, 0.54, 0.60, 0.72,
         0.80, 0.82, 0.84, 0.84, 0.86, 0.88, 0.92, 0.90, 0.96, 0.96, 0.98, 0.92, 0.90, 0.92, 0.88, 0.96,
         1.04, 1.08, 0.94, 1.02, 0.86, 0.80, 0.76, 0.60)

# ── oldren_song: 1 段階目の子守歌。2 段階目では遠くなる ──
SONG = {
    "独奏": """
 5 1  D4  3   .46      # 1 句目。3 音で止まる
 5 4  F4  1   .48 ~
 6 1  Eb4 3.6 .50 ~
 7 1  G4  3   .50
 7 4  F4  1   .46 ~
 8 1  D4  3.4 .42 ~
 9 1  D4  3   .48
 9 4  F4  1   .50 ~
10 1  Eb4 2   .52 ~
10 3  F4  1   .50 ~
10 4  G4  1   .52 ~
11 1  A4  3   .56 ~
11 4  G4  1   .50 ~
12 1  F4  3.4 .46 ~
13 1  C5  3   .58      # いちばん高い所。寝顔をのぞき込む
13 4  A4  1   .52 ~
14 1  G4  3.6 .48 ~
15 1  A4  2   .50
15 3  G4  1   .46 ~
15 4  E4  1   .42 ~
16 1  F4  1.5 .42 ~
16 2.5 D4 2   .38 ~
17 1  D4  3   .42
17 4  F4  1   .42 ~
18 1  Eb4 5.6 .42 ~    # 続きを待つ。来ない
29 1  D4  3   .52      # 2 番。同じ歌を、起こさないように
29 4  F4  1   .54 ~
30 1  Eb4 3.6 .56 ~
31 1  G4  3   .56
31 4  F4  1   .52 ~
32 1  D4  3.4 .48 ~
33 1  D4  3   .54
33 4  F4  1   .56 ~
34 1  Eb4 2   .58 ~
34 3  F4  1   .56 ~
34 4  G4  1   .58 ~
35 1  A4  3   .62 ~
35 4  G4  1   .56 ~
36 1  F4  3.4 .52 ~
37 1  C5  3   .66
37 4  D5  1   .64 ~    # 1 番より 1 音だけ高く届く
38 1  C5  1.5 .60 ~
38 2.5 A4 .5  .54 ~
38 3  G4  1.8 .52 ~
39 1  A4  2   .56
39 3  G4  1   .52 ~
39 4  E4  1   .48 ~
40 1  F4  1.5 .48 ~
40 2.5 D4 2   .44 ~
41 1  D4  3   .46
41 4  F4  1   .46 ~
42 1  Eb4 5.6 .46 ~
45 1  D4  3   .40      # 言い出しだけが残る
45 4  F4  1   .36 ~
47 1  D4  2.6 .30
""",
    "笛": """
30 1  D5  3   .30      # 1 小節遅れて、1 オクターブ上の影
30 4  F5  1   .30 ~
31 1  Eb5 3   .30 ~
34 1  D5  3   .32
34 4  F5  1   .32 ~
35 1  Eb5 2.4 .32 ~
39 1  C5  2.6 .34
39 4  A4  1   .30 ~
40 1  G4  2.6 .28 ~
42 1  D5  3   .30
42 4  F5  1   .30 ~
43 1  Eb5 5   .30 ~
""",
    "声": """
21 1  D4  5   .46      # 2 倍の長さで歌ってみる
22 2  F4  2   .48 ~
22 4  Eb4 6   .50 ~
25 1  D4  3   .48
25 4  F4  1   .50 ~
26 1  Eb4 4   .52 ~
27 1  C4  6   .46 ~    # 続きを思い出したつもりの、違う音
""",
}

# ── oldren_toll: 2 段階目。優しいままでは続けられなくなった歌 ──
TOLL = {
    "声の群れ": """
 1 1  D3  7.6 .30
 5 1  D4  6   .46
 6 3  F4  2   .50 ~
 7 1  Eb4 8   .54 ~
 9 1  C4  7.6 .50 ~    # 4 つ目を歌う。違う音
13 1  A4  6   .54
14 3  G4  2   .52 ~
15 1  F4  4   .50 ~
16 1  E4  3.8 .46 ~
17 1  Eb4 6   .46
18 3  C4  9   .46 ~
21 1  D4  6   .62      # 声だけの間。ここだけ、いちばん前に出る
22 3  F4  2   .64 ~
23 1  Eb4 8   .70 ~
25 1  C4  14  .64 ~
29 1  D4  3   .58      # 半分の長さ
29 4  F4  1   .60 ~
30 1  Eb4 4   .64 ~
31 1  C4  7.6 .58 ~
33 1  D4  3   .60
33 4  F4  1   .62 ~
34 1  Eb4 4   .66 ~
35 1  C4  7.6 .60 ~
37 1  C5  4   .70
38 1  A4  4   .66 ~
39 1  G4  4   .62 ~
40 1  F4  3.8 .58 ~
41 1  D4  3   .58
41 4  F4  1   .60 ~
42 1  Eb4 4   .62 ~
43 1  C4  7.6 .54 ~
47 1  C4  5   .34
""",
    "声・下": """
 7 1  C3  15.6 .36
13 1  A2  7.6 .40
21 1  D3  8   .42
23 1  C3  8   .46 ~
25 1  C3  14  .42
29 1  A2  4   .40
30 1  C3  11.6 .42 ~
34 1  C3  11.6 .44
37 1  F3  4   .46
38 1  C3  11.6 .44 ~
42 1  C3  11.6 .42
""",
}
# 逆さの歌: 後ろから 2 つ目の音で始まり、「長・短・長」を 1 小節に詰める。E♭–F–D
BACKWARD = {
    "a": ((0, "Eb4", 1.5), (1.5, "F4", .5), (2, "D4", 2)),
    "b": ((0, "Eb4", 1.5), (1.5, "F4", .5), (2, "D4", 1), (3, "C4", 1)),
    "c": ((0, "G4", 1.5), (1.5, "A4", .5), (2, "F4", 2)),
    "d": ((0, "E4", 1.5), (1.5, "G4", .5), (2, "C4", 2)),
    "-": (),
}
ORDER = "---- a-b-a-c- a-b-a--- -------- abacabac adcbabab a-b-a---".replace(" ", "")
DRUMS = {  # 1 小節 = 8 分 8 つ。皮を手で押さえた太鼓。大鐘の打と取り違えない、短く低い歩み
    "歩み": """
x.......  x.......  x...o...  x...o...
x...o...  x...o.o.  x...o...  x...o.o.  x...o...  x...o.o.  x..oo...  x...o.oo
x..ox...  x..ox.o.  x..ox...  x..ox.o.  x...o...  x...o.o.  x...o...  x.......
........  ........  ........  ........  o.......  o.......  o...o...  o...o.oo
X..ox...  X..ox.o.  X..ox...  X..ox.oo  X..ox...  X..ox.o.  X..ox...  X..ox.oo
X..ox.o.  X..ox.o.  X..oX.o.  X..ox.oo  X..ox...  X..ox.o.  X..ox...  X.oox.oo
X..oX.oo  X.ooX.oo  X..x..x.  X..x..x.  x..o..o.  x..o....  x.......  o.......
""",
    "細かい皮": """
........  ........  ..o...o.  ..o...o.
..o...o.  ..o..oo.  ..o...o.  ..o..oo.  ..o...o.  ..o..oo.  ..o...o.  ..o.oooo
.oo..oo.  .oo..oo.  .oo..oo.  .oo.oooo  ..o...o.  ..o..oo.  ..o...o.  ........
........  ........  ........  ........  ........  ........  ..o...o.  .oo.oorr
.oo.xoo.  .oo.xooo  .oo.xoo.  .oo.xorr  .oo.xoo.  .oo.xooo  .oo.xoo.  .oo.xorr
oooox.oo  oooox.oo  oooox.oo  oooox.rr  .oo.xoo.  .oo.xooo  .oo.xoo.  .oo.xrrr
oooooooo  oooooorr  o..o..o.  o..o.oo.  o..o....  o..o....  o.......  ........
""",
}


def backward() -> list[score.Note]:
    out = []
    for i, word in enumerate(ORDER):
        for at, pitch, long in BACKWARD[word]:
            out.append(score.Note(METER.at(i + 1) + at, pitch, long, round((0.72 if long > 0.5 else 0.5) * (0.5 + 0.5 * WAVES[i]), 3)))
    return out


BASE_NOTES = {name: score.read(text, METER) for name, text in BASE.items()} | {"刻み": field.chops(CHOP, SHAPES, 0.5, WAVES)}
SONG_NOTES = {name: score.read(text, METER) for name, text in SONG.items()}
TOLL_NOTES = {name: score.read(text, METER) for name, text in TOLL.items()} | {"逆さの歌": backward()}
EVERY = BASE_NOTES | SONG_NOTES | TOLL_NOTES

# 音の動きを覚えている子守歌を足して比べる（ブラームスは score.py にある）
LULLABIES = {
    "シューベルトの子守歌": "E4 G4 D4 D4 E4 F4 E4 E4 D4 C4 B3 C4 D4 G3",
    "ハッシュ・リトル・ベイビー": "G3 E4 E4 E4 F4 E4 D4 D4 D4",
    "きらきら星": "C4 C4 G4 G4 A4 A4 G4 F4 F4 E4 E4 D4 D4 C4",
}
score.KNOWN.update(LULLABIES)


def verify() -> None:
    """表の行の数が合っているか。"""
    assert len(ORDER) == len(WAVES) == METER.bars == len(CHOP.split()) // 3, (len(ORDER), len(WAVES), len(CHOP.split()) / 3)
    for name, text in DRUMS.items():
        assert len(field.cells(text, 8)) == METER.bars, (name, len(field.cells(text, 8)))
