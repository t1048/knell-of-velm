"""曲 crypt（AUD-5）: 塩の墓所。閉じた口の声が、大鐘の 3 音を上下逆さに歌う。4 音目の所では、声が息だけになって消える。

    .venv/Scripts/python.exe tools/audio/music_crypt.py

48・5/4・20 小節・125.0 秒（1 拍 = 55,125 標本）。2 層:
crypt = 探索（声・縁をこすった鐘・太鼓 1 打・息）、crypt_fight = 戦い（太鼓・弦の刻み・低いうなり。旋律なし）。
E♭ と B♭ の 5 度に D・E・A を当て、長短を決める G は、どの層にも置かない（反転の形の 4 音目でもある）。
太鼓は 1 回りに 1 打だけ。遅れてくる 3 音目の、本来の場所（17 小節の頭）で鳴る。
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from kos import core, field, instruments as ins, players, score, space, tune  # noqa: E402

METER = score.Meter(48, 5, 20)
AIR = space.Room(4.4, 3.8, 1.2, 0.034, 12)  # 塩の壁の広間

SCORE = {
    "声・一": """
 1 1   Eb3 6   .46
 2 2   Bb3 5   .52 ~
 3 2   A3  2.5 .46 ~
 3 4.5 Bb3 6   .40 ~
 5 1   Bb3 5   .44
 6 1   A3  4   .54 ~
 7 1   Bb3 6   .50
 8 2   A3  5   .58 ~    # いちばん張る所
 9 3   C4  2   .44 ~
 9 5   A3  5   .36 ~
""",
    "声・二": """
 5 3   Eb3 7   .42
 6 5   E3  6   .48 ~    # 5 度の中で、半音だけずれる
 8 1   Eb3 5   .46 ~
 9 2   D3  7   .40
""",
    "声・三": """
 6 2   Bb2 8   .44
 7 5   A2  6   .50 ~
 9 1   Bb2 8   .42
""",
    "声・全": """
15 1   Eb3 5   .50      # 反転の 3 音。1 音 5 拍
16 1   C3  5.6 .56 ~
17 2   D3  7   .52      # 1 拍遅れる。歌い終わる前に、声が抜けて息になる
""",
    "声・底": """
15 1   Eb2 5   .40
16 1   C3  4.5 .24 ~
17 2   D2  6   .40
""",
    "こすった鐘": """
 1 1   Bb3 7   .20      # 頭の 5 度。遠く
10 4   Eb4 9   .46      # 声が消える前から、こすり始めている
12 1   Bb4 7   .30
12 4   Eb3 8   .36
13 3   A4  6   .34
14 1   E4  5   .30
18 3   D4  5   .16
""",
}
BREATHS = ((18, 5.0, 4.6, 0.50), (19, 4.5, 5.2, 0.62), (20, 3.2, 6.0, 0.44))  # 小節、拍、秒、強さ。最後の息は頭へかかる
KNOCK = (17, 1, 0.80)

# ── 戦いの層: 1 小節 = 16 分 20 個で 1 行。3 + 2 拍 ──
DRUMS = {
    "大太鼓": """
X...........x.......  X...........x...o...
X.......o...x.......  X.......o...X.....x.
X...........x...x...  X.....x.....X.......
X.......x...x.....o.  X.....x.....X...x.xx
X.......o...x.......  X.....x...o.X...x...
X...........X.......  X.....x.....X.....x.
X.......x...X...x...  X..x....X..x....X.xx
X...................  X...........x.......
X.....x.....X...o...  X.......x...X.....x.
X.......o...x...x...  X.....x...x.X..xx.xX
""",
    "中太鼓": """
......o.........o...  ......o...o.....o..o
......o.o.......x.o.  ....o...x.o...o...oo
......x...o.....o.o.  ....o..ox.......x.oo
......x...o...o.x...  ....o..ox.o...x..o.r
......x...o.....x.o.  ....o..ox.....o.x..o
....o.x...o...o.x.o.  ....x..ox.o...x..o.r
....x.o...x.o...x.oo  ......x.......x...r.
....................  ........o.......o.o.
....o..ox.......x.oo  ....x.o...x...o.x..o
......x...o...o.x.o.  ....o..ox.oox...o..r
""",
}
SHAPES = {
    "s": "R...........r.......", "a": "R...r...r.r.R...r...", "b": "R...r.n.r.r.R..rr.n.",
    "c": "R..rr...R..rr...R.rn", "d": "R.r.r.nrr.r.R.r.nrrd", "e": "R.rrn.r.R.rrR.r.n.rr",
}
CHOP = """
s Eb2 D2   a Eb2 E2   b Eb2 E2   e Eb2 D2
a Eb2 E2   b Eb2 E2   d Eb2 E2   e A1 Bb1
b Bb1 A1   d Bb1 A1   a Eb2 E2   d Eb2 E2
c Eb2 E2   c Eb2 D2   s Eb2 D2   a C2 D2
e D2 Eb2   b D2 Eb2   d D2 Eb2   e Bb1 A1
"""
WAVES = (0.72, 0.78, 0.84, 0.92, 0.84, 0.90, 0.96, 1.04, 0.88, 0.94, 0.90, 0.98, 1.04, 1.12, 0.66, 0.74, 0.94, 0.90, 0.88, 1.02)
LOW = {
    "うなり": """
 1 1 Eb2 15 .34
 4 1 Eb2 20 .40 ~
 8 1 A1  5  .46 ~
 9 1 Bb1 10 .42 ~
11 1 Eb2 20 .44
15 1 Eb2 5  .34
16 1 C2  5  .36 ~
17 1 D2  15 .42 ~
20 1 Bb1 4.6 .42 ~
""",
    "震え": """
 4 1 Bb3 10 .24
 6 1 A3  10 .30 ~
 8 1 E4  10 .28 ~
11 1 Bb3 10 .32
13 1 A3  9.5 .42 ~
17 1 A3  10 .30
19 1 D4  9.5 .36 ~
""",
}
VOICES = {  # 人数, 口の開き, 息, 声が抜ける秒, 左右の中心と広がり
    "声・一": (1, 0.10, 0.05, 1.8, -0.10, 0.0), "声・二": (1, 0.0, 0.06, 2.2, 0.40, 0.0), "声・三": (1, 0.05, 0.05, 2.2, -0.45, 0.0),
    "声・全": (5, 0.12, 0.05, 5.0, 0.0, 0.6), "声・底": (2, 0.0, 0.05, 4.0, 0.0, 0.2),
}
STRINGS = {"うなり": ("bass", 4, 460, 2.4, 0.0, 0.35), "震え": ("viola", 6, 950, 3.0, 0.0, 0.65, 9.0)}
SKINS = {"大太鼓": (46.0, 1.4, 0.26, 2.2, 0.0), "中太鼓": (84.0, 0.8, 0.28, 1.3, 0.25)}
GAINS = {"声・一": 0.0, "声・二": -1.5, "声・三": -1.0, "声・全": 1.0, "声・底": -3.0, "こすった鐘": -8.0, "息": 1.0, "1 打": -4.0}
FIGHT_GAINS = {"大太鼓": 2.0, "中太鼓": 3.0, "刻み": 0.0, "うなり": -17.0, "震え": -12.0}

CALM = {name: score.read(text, METER) for name, text in SCORE.items()}
FIGHT = {"刻み": field.chops(CHOP, SHAPES, 0.25, WAVES), **{name: score.read(text, METER) for name, text in LOW.items()}}


def sing(part: str, events: list[players.Event], name: str) -> np.ndarray:
    count, mouth, air, leave, center, width = VOICES[part]
    if part in ("声・全", "声・底") and len(events) > 1:
        leave = 1.0  # E♭ と C は最後まで声のまま。息になって消えるのは、3 音目だけ
    return players.hum_line(events, name, count, mouth, air, leave, center=center, width=width)


def render(part: str) -> np.ndarray:
    page = core.Canvas(METER.seconds, loop=True)
    if part in DRUMS:
        field.play_drum(page, "crypt", part, field.marks(DRUMS[part], 20, 0.25), METER, 0.25, WAVES, SKINS[part])
        return field.wet(page, AIR, -13.0)
    if part == "息":
        for i, (bar, beat, long, force) in enumerate(BREATHS):
            page.add(players.exhale(long, force, f"crypt{i}"), METER.at(bar, beat) * METER.beat, 0.0, (-0.2, 0.25, 0.0)[i])
        return field.wet(page, AIR, -7.0)
    if part == "1 打":
        page.add(ins.drum("crypt_knock", 52.0, 2.6, KNOCK[2], 0.16, 3.4), METER.at(*KNOCK[:2]) * METER.beat, 0.0, 0.0)
        return field.wet(page, AIR, -5.0)
    line = (CALM | FIGHT)[part]
    if part == "こすった鐘":
        for i, (at, long, freq, force, _s) in enumerate(score.seconds(line, METER, "crypt:rub", loose=0.05)):
            page.add(players.rubbed(freq, long, force, f"crypt{i}"), at)
        return field.wet(page, AIR, -7.0)
    if part == "刻み":
        field.play_chops(page, "crypt", line, METER, 1050)
        return field.wet(page, AIR, -15.0)
    if part in VOICES:
        field.lines(page, "crypt", part, line, METER, lambda events, name: sing(part, events, name), loose=0.03)
        return field.wet(page, AIR, -5.0)
    field.lines(page, "crypt", part, line, METER, field.strings(*STRINGS[part]))
    return field.wet(page, AIR, -12.0)


def recipe(part: str) -> str:
    code = Path(__file__).read_text(encoding="utf-8")
    own = {"息": BREATHS, "1 打": KNOCK}.get(part) or (CALM | FIGHT).get(part) or DRUMS.get(part)
    return repr((part, METER, own, WAVES if part in (*DRUMS, "刻み") else 0, STRINGS.get(part), VOICES.get(part), SKINS.get(part), AIR)) + \
        code[code.index("def sing" if part in VOICES else "def render"):code.index("def recipe")]


SONG = field.Song("crypt", METER, CALM, FIGHT, DRUMS, GAINS, FIGHT_GAINS, (-31.0, -25.0),
                  {1: "声 1 つ", 5: "声 3 つ", 11: "こすった鐘だけ", 15: "反転の 3 音", 19: "息"}, recipe, tune.ROOT / "docs/screenshots/aud5")

if __name__ == "__main__":
    raise SystemExit(field.finish(SONG, render))
