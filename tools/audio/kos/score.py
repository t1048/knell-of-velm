"""譜: 人が読める文字の表 → 音の並び。4 音目の規則と、知っている旋律との似かたも、ここで調べる。

1 行 = 「小節 拍 高さ 長さ(拍) 強さ [~]」。`#` から後ろは注記。
- 高さは `D3`、同時に弾く物は `D2+D3`（低い方から少しずらして弾く）。
- 強さは 0〜1（0.3 で弱く、0.6 で前に出る）。
- `~` は前の音からなめらかにつなぐ（笛は息を切らない、弦は弓を返さない）。
"""

from __future__ import annotations

import re
from dataclasses import dataclass, replace

from . import core

STEP = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
NAMES = ("C", "C♯", "D", "E♭", "E", "F", "F♯", "G", "A♭", "A", "B♭", "B")


@dataclass(frozen=True)
class Note:
    at: float  # 曲の頭からの拍（0 始まり）
    pitch: str
    beats: float
    force: float
    slur: bool = False

    @property
    def midi(self) -> int:
        return midi(self.pitch)

    @property
    def end(self) -> float:
        return self.at + self.beats


@dataclass(frozen=True)
class Meter:
    bpm: float
    beats: int  # 1 小節の拍
    bars: int

    @property
    def beat(self) -> float:
        return 60.0 / self.bpm

    @property
    def seconds(self) -> float:
        return self.beat * self.beats * self.bars

    def at(self, bar: float, beat: float = 1.0) -> float:
        """小節と拍（どちらも 1 始まり）→ 曲の頭からの拍。"""
        return (bar - 1) * self.beats + beat - 1

    def place(self, at: float) -> str:
        return f"{int(at // self.beats) + 1}:{at % self.beats + 1:g}"


def midi(pitch: str) -> int:
    step, rest = STEP[pitch[0]], pitch[1:]
    while rest[0] in "#b":
        step += 1 if rest[0] == "#" else -1
        rest = rest[1:]
    return step + 12 * (int(rest) + 1)


def read(text: str, meter: Meter) -> list[Note]:
    notes = []
    for line in text.splitlines():
        cells = re.split(r"(?:^|\s)#", line)[0].split()  # 空白の後ろの # が注記。F#4 の # は残る
        if not cells:
            continue
        bar, beat, pitches, beats, force = cells[:5]
        for pitch in pitches.split("+"):
            notes.append(Note(meter.at(int(bar), float(beat)), pitch, float(beats), float(force), "~" in cells[5:]))
    return sorted(notes, key=lambda n: (n.at, n.midi))


def breaths(notes: list[Note], gap: float = 0.05) -> list[list[Note]]:
    """休みで区切った、ひと息ずつのまとまり。"""
    out: list[list[Note]] = []
    for note in notes:
        if out and note.at - out[-1][-1].end <= gap:
            out[-1].append(note)
        else:
            out.append([note])
    return out


def shifted(notes: list[Note], beats: float) -> list[Note]:
    return [replace(n, at=n.at + beats) for n in notes]


# ── 検査 ───────────────────────────────────────────────
def line_of(notes: list[Note]) -> list[Note]:
    """同時に鳴る音は、いちばん上だけを旋律とみなす。"""
    top: dict[float, Note] = {}
    for n in notes:
        if n.at not in top or n.midi > top[n.at].midi:
            top[n.at] = n
    return [top[at] for at in sorted(top)]


def fourth_note(parts: dict[str, list[Note]], meter: Meter, wait_bars: float = 4.0) -> list[str]:
    """4 音目の規則（audio.md 1.2）に触れる所。空なら合格。

    1. どのパートのどの高さでも、上 3・下 2・下 5（半音）と続く所がない（1 オクターブの違いは同じとみなす）。
    2. 3 音がそろった後の wait_bars 小節、どのパートも「4 音目の高さ」を新しく鳴らさない（曲の頭へ戻る所も見る）。
    3. 変ロ長調の和音（B♭・D・F）が重ならない。結末で初めて鳴る和音なので取っておく。
    """
    total, bad = meter.beats * meter.bars, []
    for name, notes in parts.items():
        for line in (line_of(notes), sorted({n.at: n for n in reversed(notes)}.values(), key=lambda n: n.at)):
            ring = line + shifted(line[:3], total)
            for a, b, c, *rest in (ring[i:i + 4] for i in range(len(ring) - 2)):
                if ((b.midi - a.midi) % 12, (c.midi - b.midi) % 12) != (3, 10):
                    continue
                if rest and (rest[0].midi - c.midi) % 12 == 7:
                    bad.append(f"{name} {meter.place(a.at % total)}: 4 音目まで続いている")
                goal = (c.midi - 5) % 12
                for other, theirs in parts.items():
                    for n in theirs:
                        if n.midi % 12 == goal and 0 < (n.at - c.at) % total <= wait_bars * meter.beats:
                            bad.append(f"{name} {meter.place(c.at % total)} の 3 音目の後に、{other} {meter.place(n.at)} {n.pitch}")
    every = [n for notes in parts.values() for n in notes]
    for n in every:
        chord = {m.midi % 12 for m in every if m.at <= n.at < m.end - 1e-6}
        if {10, 2, 5} <= chord:
            bad.append(f"{meter.place(n.at)}: B♭・D・F が重なる")
    return sorted(set(bad))


# 音の動き（半音）。書いた人が音名を確かに覚えている旋律だけ。網羅ではない
KNOWN: dict[str, str] = {
    "ウェストミンスターの鐘 1": "G#4 F#4 E4 B3", "ウェストミンスターの鐘 2": "E4 G#4 F#4 B3",
    "ウェストミンスターの鐘 3": "E4 F#4 G#4 E4", "怒りの日": "F4 E4 F4 D4 E4 C4 D4 D4",
    "B-A-C-H": "Bb4 A4 C5 B4", "D-S-C-H": "D4 Eb4 C4 B3",
    "グリーンスリーブス": "A4 C5 D5 E5 F5 E5 D5 B4 G4 A4 B4 C5 A4 A4 G#4 A4 B4 G#4 E4",
    "スカボロー・フェア": "D4 D4 A4 A4 E4 F4 E4 D4 A4 C5 D5 C5 A4 B4 G4 A4",
    "ブラームスの子守歌": "E4 E4 G4 E4 E4 G4 E4 G4 C5 B4 A4 A4 G4", "きよしこの夜": "G4 A4 G4 E4 G4 A4 G4 E4 D5 D5 B4 C5 C5 G4",
    "アメイジング・グレイス": "D4 G4 B4 G4 B4 A4 G4 E4 D4", "新世界の第 2 楽章": "E4 G4 G4 E4 D4 C4 D4 E4 G4 E4 D4",
    "白鳥の湖": "A4 D4 E4 F4 G4 A4 F4 A4 F4 A4 D4 F4 D4 Bb3 F4 D4", "さくらさくら": "A4 A4 B4 A4 A4 B4 A4 B4 C5 B4 A4 B4 A4 F4",
    "歓喜の歌": "E4 E4 F4 G4 G4 F4 E4 D4 C4 C4 D4 E4 E4 D4 D4", "キャロル・オブ・ザ・ベル": "Bb4 A4 Bb4 G4 Bb4 A4 Bb4 G4",
    "フレール・ジャック（長調）": "F4 G4 A4 F4 F4 G4 A4 F4 A4 Bb4 C5", "フレール・ジャック（短調）": "D4 E4 F4 D4 D4 E4 F4 D4 F4 G4 A4",
    "蛍の光": "G3 C4 C4 C4 E4 D4 C4 D4 E4 C4 C4 E4 G4 A4", "グリーグの朝": "G4 E4 D4 C4 D4 E4 G4 E4 D4 C4 D4 E4 D4 E4",
    "トッカータとフーガ ニ短調": "A4 G4 A4 G4 F4 E4 D4 C#4 D4", "ショパンの葬送行進曲": "Bb3 Bb3 Bb3 Bb3 Db4 C4 C4 Bb3 Bb3 A3 Bb3",
    "ヴォルガの舟歌": "Eb4 C4 F4 C4 Eb4 C4 F4 C4", "帝国のマーチ": "G4 G4 G4 Eb4 Bb4 G4 Eb4 Bb4 G4", "山の魔王の宮殿にて": "B3 C#4 D4 E4 F#4 D4 F#4",
    "ゼルダの子守歌": "B4 D5 A4 B4 D5 A4", "嵐の歌": "D4 F4 D5 D4 F4 D5", "時の歌": "A4 D4 F4 A4 D4 F4", "いやしの歌": "B4 A4 F4 B4 A4 F4",
}


def moves(line: list[int]) -> list[int]:
    return [b - a for a, b in zip(line, line[1:])]


def resembles(notes: list[Note]) -> list[tuple[str, int, int]]:
    """(曲名, 続けて同じ動きの数, 動きの数) を長い順に。移調は無視する。リズムは見ない。"""
    mine, found = moves([n.midi for n in line_of(notes)]), []
    for name, tune in KNOWN.items():
        theirs = moves([midi(p) for p in tune.split()])
        best = 0
        for i in range(len(mine)):
            for j in range(len(theirs)):
                k = 0
                while i + k < len(mine) and j + k < len(theirs) and mine[i + k] == theirs[j + k]:
                    k += 1
                best = max(best, k)
        found.append((name, best, len(theirs)))
    return sorted(found, key=lambda x: (-x[1] / x[2], -x[1]))


def table(parts: dict[str, list[Note]], meter: Meter) -> list[str]:
    """小節ごとの譜の表（Markdown）。音名の後ろは「拍・長さ・強さ」。"""
    lines = ["| 小節 | " + " | ".join(parts) + " |", "|---|" + "---|" * len(parts)]
    for bar in range(1, meter.bars + 1):
        cells = []
        for notes in parts.values():
            here = [n for n in notes if meter.at(bar) <= n.at < meter.at(bar + 1)]
            cells.append("、".join(f"{'⌒' if n.slur else ''}{n.pitch} ({n.at % meter.beats + 1:g}拍・{n.beats:g}・{n.force:g})" for n in here) or "—")
        lines.append(f"| {bar} | " + " | ".join(cells) + " |")
    return lines


def seconds(notes: list[Note], meter: Meter, name: str, loose: float = 0.014, uneven: float = 0.08) -> list[tuple[float, float, float, float, bool]]:
    """人の手のずれを付けて (秒, 長さ秒, Hz, 強さ, つなぐ) にする。loose は秒、uneven は強さの割合。"""
    gen, out, last, lift = core.rng("hand:" + name), [], None, 0.0
    for n in notes:
        if n.at != last:
            slip, lift = float(gen.normal(0, loose)), 0.0
            slip = max(-2 * loose, min(2 * loose, slip))
        else:
            lift += float(gen.uniform(0.028, 0.055))  # 和音は低い方から崩す
        last = n.at
        force = n.force * (1.0 + uneven * max(-2.0, min(2.0, float(gen.standard_normal()))))
        out.append((max(0.0, n.at * meter.beat + slip + lift), n.beats * meter.beat, core.hz(n.pitch), force, n.slur))
    return out
