"""曲 tower（AUD-7）: 大鐘楼。同じ 3 音を、弦・声・低い鐘が違う速さで重ねる。歯車が噛むたびに、1 段ずつ高くなる。

    .venv/Scripts/python.exe tools/audio/music_tower.py

60・4/4・32 小節・128.0 秒（1 拍 = 44,100 標本）。2 層:
tower = 探索（弦の群れ・声・低い鐘・歯車）、tower_fight = 戦い（太鼓・歯車の刻み・弦の刻み・低いうなり。旋律なし）。
3 音の長さの比は 2:2:3 拍と、4 音目の席 1 拍。弦は 1 倍（2 小節）、声は 2 倍（4 小節）、低い鐘は 4 倍（8 小節）。
8 小節ごとに D → E → F♯ と上がり、上がる直前の 4 音目の席で、歯車が 1 回だけ重く噛む。
F♯–A–G の 4 音目は D なので、D へ落ちる前に E♭ の 2 小節を挟み、21 小節からの弦と声は 3 音目の手前で止める。
"""

from __future__ import annotations

import inspect
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from kos import bell, core, field, foley as fo, instruments as ins, players, score, space, tune  # noqa: E402

METER = score.Meter(60, 4, 32)
AIR = space.Room(4.4, 3.4, 1.2, 0.050, 12)  # 吹き抜けの塔。space の tower より少し短く、低い音が濁らない

SCORE = {
    "弦": """
 1 1  D3  2 .34
 1 3  F3  2 .38 ~
 2 1  Eb3 2.8 .42 ~
 3 1  D3  2 .38
 3 3  F3  2 .43 ~
 4 1  Eb3 2.8 .45 ~
 5 1  D3  2 .42
 5 3  F3  2 .48 ~
 6 1  Eb3 2.8 .50 ~
 7 1  D3  2 .46
 7 3  F3  2 .53 ~
 8 1  Eb3 2.8 .56 ~
 9 1  E3  2 .44       # 1 段上
 9 3  G3  2 .49 ~
10 1  F3  2.8 .52 ~
11 1  E3  2 .47
11 3  G3  2 .52 ~
12 1  F3  2.8 .55 ~
13 1  E3  2 .50
13 3  G3  2 .56 ~
14 1  F3  2.8 .58 ~
15 1  E3  2 .54
15 3  G3  2 .60 ~
16 1  F3  2.8 .62 ~
17 1  F#3 2 .52       # もう 1 段
17 3  A3  2 .58 ~
18 1  G3  2.8 .61 ~
19 1  F#3 2 .56
19 3  A3  2 .62 ~
20 1  G3  2.8 .64 ~
21 1  F#3 2 .60
21 3  A3  2 .66 ~
22 1  G3  2.8 .66 ~
23 1  F#3 2 .60
23 3  A3  1.8 .66 ~   # 3 音目を踏む前に、床がなくなる
""",
    "弦・上": """
 3 1  A3  7.6 .26
 5 1  C4  8   .32
 7 1  D4  7.4 .38 ~
 9 1  B3  8   .34
11 1  D4  8   .40 ~
13 1  E4  11  .46 ~
17 1  C#4 8   .42
19 1  E4  8   .50 ~
21 1  F#4 11.6 .56 ~
""",
    "低弦": """
 1 1  D2  8   .20
 3 1  D2  15.6 .34 ~
 7 1  D2  7.6 .42
 9 1  E2  16  .44
13 1  E2  15.6 .48
17 1  F#2 16  .50
21 1  F#2 12  .56
25 1  Eb2 7.8 .46     # D へは直に落ちない
27 1  D2  15.6 .38 ~
31 1  Eb2 7.8 .32
""",
    "声": """
 9 1  E3  4  .36      # 弦の 2 倍の長さ
10 1  G3  4  .42 ~
11 1  F3  5.8 .44 ~
13 1  E3  4  .44
14 1  G3  4  .50 ~
15 1  F3  5.8 .52 ~
17 1  F#3 4  .48
18 1  A3  4  .54 ~
19 1  G3  5.8 .54 ~
21 1  F#3 4  .54
22 1  A3  7.6 .60 ~   # 上がったまま、下りてこない
""",
    "低い鐘": """
17 1  F#2 8  .62      # 弦の 4 倍の長さ
19 1  A2  8  .62
21 1  G2  12 .66
25 1  Eb2 8  .44      # G から D へ直に行かない
27 1  D2  4  .56
28 1  F2  4  .52
29 1  Eb2 6  .56
""",
}
BITES = ((8, 4, 0.74), (16, 3, 0.86), (24, 1, 1.00), (30, 3, 0.80))  # 4 音目の席。小節、拍、強さ

# 歯車の歩み。1 小節 = 8 分 8 つで 1 行。噛む前の 2 拍と、噛んだ後は止まる
PACE = """
........  ........  ........  ........
....o...  ....o...  ....o...  ........
o...o...  o...o...  o...o...  o...o.o.
o...o...  o...o.o.  o...o...  o.......
o.o.o.o.  o.o.o.o.  o.o.o.o.  o.o.o.oo
x.o.o.o.  x.o.o.o.  x.o.x.o.  ........
....x...  o...x...  x...o...  x...o...
x...o...  x.......  ....o...  ....o...
"""

# ── 戦いの層: 1 小節 = 16 分 16 個で 1 行 ──
DRUMS = {
    "大太鼓": """
X.........x.....  X.........x...o.  X.........x.....  X.....x...x.....
X.....o...x.....  X.....x...x...o.  X.....o...x.....  X.....x...x.....
X.....x...X.....  X.....x...X...o.  X.....x...X.....  X..x..x...X...x.
X.....x...X..x..  X.....x...X...x.  X..x..x...X..x..  X..x..x.X.......
X..x..x...X..x..  X..x..x...X...x.  X..x..x...X..x..  X..x..x.X...X.x.
X..x..X...X..x..  X..x..X...X...x.  X..x..X..xX..x..  X.......x.......
X...........o...  X.........x.....  X.....o...x.....  X.........x...o.
X.....x...x.....  X.......X.......  X.........x.....  X.....x...x...x.
""",
    "中太鼓": """
....o.......o...  ....o.......o.o.  ....o..o....o...  ....o.......o.oo
....x..o....o.o.  ....x..o....x...  ....x..o....o.o.  ....x..o....o...
..o.x..o..o.x...  ..o.x..o..o.x.o.  ..o.x..o..o.x...  ..o.x..o..o.x.oo
..o.x..o.oo.x.o.  ..o.x..o.oo.x.o.  ..o.x.oo.oo.x.o.  ..o.x..o....o.r.
o.o.x.oo.oo.x.o.  o.o.x.oo.oo.x.oo  o.o.x.oo.oo.x.o.  o.o.x.oo.oo.x.r.
o.oox.oo.oo.x.oo  o.oox.oo.oo.x.oo  o.oox.oo.oo.x.r.  ............o.o.
....x.......o...  ....x.......o.o.  ....x..o....o...  ....x..o....x...
..o.x..o....o.o.  ....x.......o...  ....x..o....x...  ....x..o..o.x.oo
""",
    "歯車の刻み": """
o.......o.......  o.......o.......  o.......o.......  o.......o...o...
o...o...o...o...  o...o...o...o...  o...o...o...o...  o...o...o.......
x...o...x...o...  x...o...x...o...  x...o...x...o...  x...o...x...o.o.
x...o.o.x...o.o.  x...o.o.x...o.o.  x...o.o.x...o.o.  x...o.o.........
x.o.o.o.x.o.o.o.  x.o.o.o.x.o.o.o.  x.o.o.o.x.o.o.o.  x.o.o.o.x.o.oooo
x.o.x.o.x.o.x.o.  x.o.x.o.x.o.x.o.  x.o.x.o.x.o.oooo  ................
x.......x.......  x.......x.......  x...o...x...o...  x...o...x...o...
x...o...x...o...  x...o...........  x.......x.......  x...o...x...o...
""",
}
SHAPES = {
    "s": "R.......r...r...", "a": "R...r...R...r.r.", "b": "R..rr.r.R..rr.n.", "c": "R.r.r.r.R.r.r.n.",
    "d": "R.rrr.rrR.rrn.rr", "e": "R.rrr.rrR.nrr.rd", "x": "R.......R.......",
}
CHOP = """
s D2 Eb2   s D2 Eb2   a D2 Eb2   a D2 Eb2   a D2 Eb2   b D2 Eb2   b D2 Eb2   a D2 Eb2
b E2 F2    b E2 F2    c E2 F2    b E2 F2    c E2 F2    c E2 F2    c E2 F2    a E2 F2
d F#2 G2   d F#2 G2   d F#2 G2   e F#2 G2   d F#2 G2   e F#2 G2   e F#2 G2   x F#2 G2
s Eb2 G2   a Eb2 G2   a D2 Eb2   b D2 Eb2   b D2 Eb2   a D2 Eb2   a Eb2 D2   b Eb2 D2
"""
WAVES = (0.72, 0.74, 0.77, 0.80, 0.82, 0.84, 0.86, 0.84, 0.86, 0.88, 0.90, 0.92, 0.93, 0.95, 0.97, 0.94,
         0.98, 1.00, 1.02, 1.05, 1.06, 1.08, 1.10, 1.00, 0.74, 0.78, 0.82, 0.86, 0.88, 0.84, 0.82, 0.86)
LOW = {
    "うなり": """
 1 1  D2  31  .36
 9 1  E2  32  .42 ~
17 1  F#2 31  .48 ~
25 1  Eb2 8   .42
27 1  D2  16  .40 ~
31 1  Eb2 7.8 .38 ~
""",
    "震え": """
 5 1  A3  15  .26
 9 1  B3  16  .30
13 1  B3  15  .36
17 1  C#4 16  .38
21 1  C#4 11.6 .46
29 1  A3  8   .28
31 1  G3  7.6 .32 ~
""",
}
STRINGS = {  # 胴, 人数, 明るさ, 立ち上がり, 左右の中心, 広がり, 震え
    "弦": ("viola", 6, 900, 0.8, -0.10, 0.6), "弦・上": ("viola", 5, 1150, 2.4, 0.15, 0.7), "低弦": ("bass", 4, 520, 1.8, 0.0, 0.3),
    "うなり": ("bass", 4, 460, 2.2, 0.0, 0.35), "震え": ("viola", 6, 950, 2.6, 0.0, 0.65, 9.0),
}
SKINS = {"大太鼓": (48.0, 1.1, 0.24, 1.9, 0.0), "中太鼓": (88.0, 0.6, 0.28, 1.1, 0.25)}
WETS = {"弦": -8.0, "弦・上": -6.0, "低弦": -14.0, "うなり": -16.0, "震え": -10.0}
GAINS = {"弦": -1.0, "弦・上": -5.0, "低弦": -8.0, "声": 3.0, "低い鐘": -4.0, "歯車": 7.0, "噛む": 0.0}
FIGHT_GAINS = {"大太鼓": 2.0, "中太鼓": 5.0, "歯車の刻み": 3.0, "刻み": -2.5, "うなり": -17.0, "震え": -13.0}

CALM = {name: score.read(text, METER) for name, text in SCORE.items()}
FIGHT = {"刻み": field.chops(CHOP, SHAPES, 0.25, WAVES), **{name: score.read(text, METER) for name, text in LOW.items()}}


def low_bell(note: str, force: float, take: str) -> np.ndarray:
    """塔の内側で鳴る、布を巻いた撞木の鐘。衝撃波の大鐘と取り違えないよう、打った瞬間の金属音を持たない。"""
    cast = bell.Bell("tower:" + note, note, ring=20.0, beat=0.5, bright=-2.0, metal=-32.0, thud=-22.0, rough=0.004, levels={"quint": -8.0, "hum": -9.0})
    return bell.ring(cast, 18.0, force, take)


def tooth(name: str, force: float) -> np.ndarray:
    """木の歯車の歯が 1 つ進む。低い木の胴と、心棒の鉄が少し。"""
    gen, n = core.rng("tooth:" + name), core.samples(0.4)
    out = np.zeros(n)
    for piece, db in ((ins.drum(name, 132 * gen.uniform(0.97, 1.03), 0.20, 1.0, 0.16, 0.4), 0.0),
                      (fo.clank(name, 270 * gen.uniform(0.96, 1.04), 0.09, 5, 0.25), -9.0)):
        piece = np.asarray(piece)[:n]
        out[:len(piece)] += piece * core.gain(db)
    return core.band(out, None, 1500, 1) * force


def bite(name: str, force: float) -> tuple[np.ndarray, float]:
    """歯車が重く噛む 1 回と、噛む時刻。軋みが遅くなって止まり、塔ごと落ちるように当たる。"""
    lead = 0.9
    page = core.Canvas(4.5)
    page.add(fo.unit(fo.creak(name, lead, 26.0, (150.0, 340.0, 690.0), 0.3)) * np.linspace(0.2, 1.0, core.samples(lead)) ** 1.5, 0.0, -15.0)
    page.add(ins.drum(name, 43.0, 1.7, 1.0, 0.14, 3.0), lead, 0.0)
    page.add(fo.unit(fo.clank(name, 148.0, 0.5, 7, 0.25)), lead, -8.0, -0.15)
    page.add(fo.unit(fo.clank(name + "back", 196.0, 0.22, 5, 0.25)), lead + 0.24, -17.0, 0.2)  # 遊びの分だけ、わずかに戻る
    return core.band(page.data, None, 2200, 1) * force, lead


def render(part: str) -> np.ndarray:
    page = core.Canvas(METER.seconds, loop=True)
    if part in ("歯車", "歯車の刻み"):
        quick = part == "歯車の刻み"
        width, step = (16, 0.25) if quick else (8, 0.5)
        gen = core.rng("tower:" + part)
        for i, (beat, mark, row) in enumerate(field.marks(DRUMS[part] if quick else PACE, width, step)):
            force = field.FORCE[mark] * gen.uniform(0.92, 1.06) * WAVES[row]
            page.add(tooth(f"tower{part}{i}", force), beat * METER.beat, 0.0, 0.35 if i % 2 else -0.35)
        return field.wet(page, AIR, -12.0 if quick else -6.0)
    if part == "噛む":
        for i, (bar, beat, force) in enumerate(BITES):
            sound, lead = bite(f"tower_bite{i}", force)
            page.add(sound, METER.at(bar, beat) * METER.beat - lead)
        return field.wet(page, AIR, -7.0)
    if part in DRUMS:
        field.play_drum(page, "tower", part, field.marks(DRUMS[part], 16, 0.25), METER, 0.25, WAVES, SKINS[part])
        return field.wet(page, AIR, -14.0)
    line = (CALM | FIGHT)[part]
    if part == "刻み":
        field.play_chops(page, "tower", line, METER, 1100)
        return field.wet(page, AIR, -16.0)
    if part == "低い鐘":
        for i, note in enumerate(line):
            page.add(low_bell(note.pitch, note.force, f"tower{i}"), note.at * METER.beat)
        return field.wet(page, AIR, -8.0)
    if part == "声":
        field.lines(page, "tower", part, line, METER, lambda events, name: players.hum_line(events, name, 6, 0.55, 0.05, width=0.65), loose=0.03)
        return field.wet(page, AIR, -5.0)
    field.lines(page, "tower", part, line, METER, field.strings(*STRINGS[part]))
    return field.wet(page, AIR, WETS[part])


def recipe(part: str) -> str:
    own = {"噛む": BITES, "歯車": PACE}.get(part) or (CALM | FIGHT).get(part) or DRUMS.get(part)
    return repr((part, METER, own, WAVES if part in (*DRUMS, "歯車", "刻み") else 0, STRINGS.get(part), SKINS.get(part), WETS.get(part), AIR)) + \
        "".join(inspect.getsource(x) for x in {"低い鐘": (low_bell,), "噛む": (bite,), "歯車": (tooth,), "歯車の刻み": (tooth,)}.get(part, ())) + inspect.getsource(render)


SONG = field.Song("tower", METER, CALM, FIGHT, DRUMS, GAINS, FIGHT_GAINS, (-27.0, -22.0),
                  {1: "D・弦だけ", 9: "E・声が 2 倍", 17: "F♯・鐘が 4 倍", 25: "落ちる", 27: "D・鐘と歯車"}, recipe, tune.ROOT / "docs/screenshots/aud7",
                  dips=((140, 215, -6.0), (300, 700, -3.0)))  # 鐘割りの割れ鐘と、防げない合図の場所

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(field.finish(SONG, render))
