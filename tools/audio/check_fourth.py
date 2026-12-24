"""4 音目の総点検（audio.md 1.2）: 「上 3・下 2・下 5（半音）」と続く 4 音が、結末の外に 1 つも無いか。

    .venv/Scripts/python.exe tools/audio/check_fourth.py   … 結末の外に 1 件でもあるか、結末に無ければ終了コード 1

曲は譜で調べる（全部の曲は譜から作るので、譜に無い音は鳴らない）。効果音と環境音は、書き出した音そのものを、
12 の高さ（移調）すべてで聴く。1 本の中で 4 つの音が順に立ち上がった所を探し、対照として、わざと 4 音を入れた物も通す。
間が 0.2 秒より短い並びと、0.45 秒より短くて A3 より低い並びは、聴き分けられない。
"""

from __future__ import annotations

import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal

sys.path.insert(0, str(Path(__file__).parent))
from kos import bell, core, export, score, tune  # noqa: E402

AUDIO = tune.ROOT / "assets/audio"
RATE = 4410  # 1/10 に落として調べる（2 kHz まで）
# 窓の秒、刻みの秒、調べる高さ（MIDI）、隣の音までの秒。遅い並びは低い所まで、速い並びは A3 から上だけ聴き分けられる
# 遅い方の下限 0.45 秒は、1 打の中の倍音（E♭ の鐘は B♭ を持つ）を、次の音と数えないため
SLOW = (0.8, 0.1, 41, 84, (0.45, 9.0))
FAST = (0.3, 0.05, 57, 93, (0.2, 0.6))
RANGE = 24.0  # その音の中の最大から、この dB まで


def songs() -> dict[str, tuple[dict[str, list[score.Note]], score.Meter]]:
    import music_boss
    import music_crypt
    import music_shore
    import music_title
    import music_tower
    import music_town
    import score_ending
    import score_oldren
    calm, fight = music_shore.notes()
    boss = music_boss.notes()
    out = {"title": (music_title.notes(), music_title.METER), "shore": (calm | fight, music_shore.METER),
           "boss": ({k: v for layer in boss.values() for k, v in layer.items()}, music_boss.METER), "oldren": (score_oldren.EVERY, score_oldren.METER)}
    for module in (music_town, music_crypt, music_tower):
        song = module.SONG
        out[song.name] = ({k: v for k, v in (song.calm | song.fight).items() if k not in song.unpitched}, song.meter)
    return out | {"ending": (score_ending.EVERY, score_ending.METER)}


def onsets(x: np.ndarray, how: tuple = SLOW, steady: bool = False) -> dict[int, list[float]]:
    """高さ（MIDI）→ はっきりした高さの音が立ち上がった秒。前後の窓を比べ、後だけに、両隣より 8 dB 高い山がある所。

    steady は風と水の輪に使う。雑音の中の偶然の山は次の窓で消えるので、重ならない次の窓にも残る音だけを数える。
    """
    window, hop_s, low, high, _gap = how
    mono = signal.resample_poly(core.stereo(x).mean(axis=1), 1, core.SR // RATE)
    size, hop = int(window * RATE), int(hop_s * RATE)
    y = np.pad(mono, (size, size))
    frames = np.lib.stride_tricks.sliding_window_view(y, size)[::hop] * np.hanning(size)
    t, pitches = np.arange(size) / RATE, np.arange(low, high + 1)
    freq = 440.0 * 2.0 ** ((pitches - 69) / 12.0)

    def level(ratio: float) -> np.ndarray:
        wave = np.exp(-2j * np.pi * t[:, None] * (freq * 2 ** (ratio / 12.0))[None, :])
        return 20 * np.log10(np.abs(frames @ wave) + 1e-7)
    peak = np.max([level(r) for r in (-0.18, 0.0, 0.18)], axis=0)
    apart = 0.68 if window > 0.5 else 1.5  # 短い窓は高さがぼやけるので、離れた所と比べる
    side = np.max([level(r) for r in (-apart - 0.08, -apart + 0.08, apart - 0.08, apart + 0.08)], axis=0)
    top, step = peak.max(), size // hop
    after, rise = peak[step:], peak[step:] - peak[:-step]
    jump = 6.0 if window > 0.5 else 2.5  # 速い並びでは、前の鐘の倍音が次の音に重なって、立ち上がりが小さい
    clear = (rise > jump) & (after > top - RANGE) & (after > side[step:] + 8.0) & (after > -60.0)
    if steady:
        clear[:-step] &= after[step:][:, :] > side[2 * step:] + 8.0
        clear[-step:] = False
    found, near = {}, step if window > 0.5 else step // 2
    for i, pitch in enumerate(pitches):
        best = [k for k in np.nonzero(clear[:, i])[0] if rise[k, i] >= rise[max(k - near, 0):k + near + 1, i].max()]
        if best:
            found[int(pitch)] = [k * hop_s for k in best]
    return found


def motif(found: dict[int, list[float]], gap: tuple[float, float] = SLOW[4]) -> list[str]:
    """4 つの音が、同じ高さの組（1 オクターブの違いは 4 音目だけ許す）で順に立ち上がった所。"""
    out = []
    for first, times in found.items():
        fourth = sorted({t for shift in (-4, 8) for t in found.get(first + shift, [])})
        for a in times:
            for b in found.get(first + 3, []):
                for c in found.get(first + 1, []):
                    for d in fourth:
                        if all(gap[0] <= y - x <= gap[1] for x, y in ((a, b), (b, c), (c, d))):
                            out.append(f"{score.NAMES[first % 12]}{first // 12 - 1} {a:.1f}→{b:.1f}→{c:.1f}→{d:.1f} 秒")
    return out


def listen(path: Path) -> tuple[str, float, list[str]]:
    x = sf.read(path)[0]
    seconds, bed, hits = len(x) / core.SR, path.parent.name == "ambience", []
    if seconds > 1.4:
        hits += motif(onsets(x, SLOW, bed))
    if seconds > 0.45 and path.parent.name == "sfx":
        hits += ["速い並び " + h for h in motif(onsets(x, FAST), FAST[4])]
    return path.stem, seconds, hits


def controls() -> list[tuple[str, bool]]:
    """対照: 4 打をつないだ物は見つかり、4 打目を抜いた物は見つからないのが正しい。5 半音上げた物も見つかる。"""
    hits = [core.stereo(sf.read(AUDIO / f"sfx/orm_{i}.wav")[0]) for i in range(1, 5)]
    out = []
    for name, count, want, pitch in (("4 打", 4, True, 0), ("4 打目を抜いた 3 打", 3, False, 0), ("5 半音上げた 4 打", 4, True, 5)):
        page = core.Canvas(24.0)
        for x, at in zip(hits[:count], (0.0, 4.8, 9.6, 16.8)):
            page.add(x, at)
        y = page.data
        if pitch:
            y = signal.resample(y, int(len(y) / 2 ** (pitch / 12)))
        out.append((f"対照（{name}）", bool(motif(onsets(y))) == want))
    for name, notes, want in (("受け流しの鐘を 0.3 秒おきに 4 音", ("D4", "F4", "Eb4", "Bb3"), True), ("同じ、3 音まで", ("D4", "F4", "Eb4"), False)):
        page = core.Canvas(3.0)
        for i, note in enumerate(notes):
            page.add(bell.ring(bell.parry(note), 0.8, 0.8), i * 0.3)
        out.append((f"対照（{name}）", bool(motif(onsets(page.data, FAST), FAST[4])) == want))
    bed = sf.read(AUDIO / "ambience/town_water.ogg")[0][:core.samples(24.0)]  # 山 −20 dBFS で混ぜた 4 音が見つかるか。−28 dBFS では見つからない（聴き分けの限り）
    for x, at in zip(hits, (0.0, 4.8, 9.6, 16.8)):
        part = x[:len(bed) - core.samples(at)]
        bed[core.samples(at):core.samples(at) + len(part)] += part * core.gain(-18.0)
    out.append(("対照（街の水の輪に、小さな 4 打を混ぜた物）", bool(motif(onsets(bed, SLOW, True)))))
    return out


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    lines, good = ["| 曲 | 音の数 | 4 音目まで続く所 |", "|---|---|---|"], True
    for name, (parts, meter) in songs().items():
        hits = [x for x in score.fourth_note(parts, meter) if name != "ending" or "4 音目まで" in x]
        good &= bool(hits) == (name == "ending")
        lines.append(f"| {name} | {sum(map(len, parts.values()))} | {len(hits)}{'（' + '／'.join(hits) + '）' if hits else ''} |")
    paths = sorted((AUDIO / "sfx").glob("*.wav")) + sorted((AUDIO / "ambience").glob("*.ogg"))
    with ProcessPoolExecutor(min(3, export.WORKERS)) as pool:
        heard = list(pool.map(listen, paths, chunksize=8))
        ends = list(pool.map(listen, [AUDIO / "music/ending_knell.ogg", AUDIO / "music/ending_silence.ogg"]))
    found = [(name, hits) for name, _s, hits in heard if hits]
    long = sum(seconds > 0.45 for _n, seconds, _h in heard)
    lines += ["", f"- 効果音と環境音 {len(paths)} 本（うち 0.45 秒を超えて聴いた {long} 本。短い物は 4 音が入らない）: 見つかった物 {len(found)}"]
    lines += [f"  - {name}: {'／'.join(hits[:3])}" for name, hits in found]
    for name, _s, hits in ends:
        good &= bool(hits)
        lines.append(f"- 結末の層 {name}: {len(hits)} 件（{'／'.join(hits[:2])}）")
    for name, fine in controls():
        good &= fine
        lines.append(f"- {name}: {'正しい' if fine else '**検査が壊れている**'}")
    good &= not found
    print("\n".join([*lines, "合格" if good else "不合格"]))
    return 0 if good else 1


if __name__ == "__main__":
    raise SystemExit(main())
