"""敵の合図が、曲と環境音に埋もれないか。合図のファイルを、曲のあらゆる時刻に重ねて比べる。

    .venv/Scripts/python.exe tools/audio/cue_room.py [曲の組み合わせの名前…]

合図 1 つにつき、1/3 オクターブごとの大きさの差を、曲の 0.25 秒おきの全部の時刻で測る。
「差」= その時刻で、合図がいちばん抜けている 3 つの帯の平均（dB）。0 より上なら、その帯では合図の方が大きい。
合図は 3D で小さくなる分（PLACE）を引く。sounds.json の duck で曲が下がる分は足していない（右の列）。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

sys.path.insert(0, str(Path(__file__).parent))
from kos import core, tune  # noqa: E402

CUES = {"garum": ["garum_sweep_voice", "garum_combo_voice", "garum_slam_voice", "garum_thrust_voice", "garum_scoop_voice",
                  "garum_shove_voice", "garum_voice", "cue_unguardable", "cue_parry"],
        "foes": ["folk_windup", "soldier_windup", "lancer_windup", "bearer_windup", "breaker_windup", "fire_throw", "fire_pour",
                 "swing_lantern", "lancer_charge", "swing_giant", "breaker_toll"]}
CUES["izel"] = ["izel_dash_voice", "izel_blade_voice", "izel_ground_voice", "izel_shard_voice", "salt_dash", "salt_shard", "cue_unguardable", "cue_parry"]
CUES["oldren"] = ["oldren_quick_voice", "oldren_thrust_voice", "oldren_heavy_voice", "oldren_wide_voice", "oldren_toll", "toll_slam", "swing_king", "tide_sweep", "cue_unguardable", "cue_parry"]
CUES["town"] = CUES["crypt"] = CUES["tower"] = [*CUES["foes"], "cue_unguardable", "cue_parry"]
# 相手にする曲と、一緒に鳴る環境音。環境音がまだ無い区域は、岸の環境音で代わりに測る（設計の大きさは岸の方が大きい）
BEDS = {"garum": ("boss", ""), "izel": ("boss", ""), "oldren": ("oldren", ""), "foes": ("shore", "shore"), "town": ("town", "town"), "crypt": ("crypt", "crypt"),
        "tower": ("tower", "tower")}
# いちばん悪い値を出す層。書いていない組は 0 と 1。イゼルの曲は層 2（music.json の by_boss）だけ
WORST = {"izel": (2,)}
SIZE, HOP = 4096, 1024  # 93 ミリ秒の窓を 23 ミリ秒ずつ
EDGES = 80 * 2 ** (np.arange(0, 20) / 3)  # 80 Hz〜6.5 kHz
STEP = 0.25
PLACE = -5.0  # 戦いの間合い（3〜5 m）で、3D の音がファイルより小さくなる量。ゲームの録音の照合で -4〜-7 dB（AUD-4c）


def bands(x: np.ndarray) -> np.ndarray:
    """(時刻, 帯) の強さ。"""
    mono = core.stereo(x).mean(axis=1).astype(np.float32)
    out = []
    for start in range(0, max(len(mono) - SIZE, 1), HOP * 512):
        piece = np.pad(mono[start:start + HOP * 511 + SIZE], (0, SIZE))
        count = min(512, max(1, (len(mono) - SIZE - start) // HOP + 1))
        frames = np.lib.stride_tricks.sliding_window_view(piece, SIZE)[:count * HOP:HOP] * np.hanning(SIZE)
        power = np.abs(np.fft.rfft(frames, axis=1)) ** 2
        freq = np.fft.rfftfreq(SIZE, 1 / core.SR)
        out.append(np.stack([power[:, (freq >= a) & (freq < b)].sum(axis=1) for a, b in zip(EDGES, EDGES[1:])], axis=1))
    return np.concatenate(out)


def gaps(cue: np.ndarray, bed: np.ndarray) -> np.ndarray:
    """曲の時刻ごとの、いちばん抜けている 3 帯の差 dB。合図の鳴っている間のうち、強い半分のコマで比べる。"""
    loud = cue[cue.sum(axis=1) >= np.quantile(cue.sum(axis=1), 0.5)].mean(axis=0)
    size = len(cue)
    total = np.cumsum(np.concatenate([np.zeros((1, bed.shape[1])), bed]), axis=0)
    starts = np.arange(0, len(bed) - size, max(1, round(STEP * core.SR / HOP)))
    under = (total[starts + size] - total[starts]) / size
    diff = 10 * np.log10(loud / (under + 1e-12) + 1e-12)
    diff[:, loud < loud.max() * 10 ** (-1.8)] = -99.0  # 合図の中で 18 dB より弱い帯は、手がかりに数えない
    diff = diff[:, diff.max(axis=0) > -90]
    return np.sort(diff, axis=1)[:, -3:].mean(axis=1) + PLACE


def stand_in(name: str) -> str:
    """環境音の行が music.json に無ければ、岸。"""
    return name if not name or name in json.loads(tune.TABLE.read_text(encoding="utf-8"))["ambience"] else "shore"


def ambience(name: str, size: int) -> np.ndarray:
    """環境音の風と水を、曲の長さまで繰り返して足した物。"""
    if not name:
        return np.zeros((size, 2))
    entry = json.loads(tune.TABLE.read_text(encoding="utf-8"))["ambience"][name]
    parts = [tune.measured(tune.ROOT / f"assets/audio/ambience/{entry[k]}.ogg") for k in ("wind", "water")]
    return sum(np.resize(x, (size, 2)) for x in parts)


def measure(group: str) -> None:
    song, place = BEDS[group][0], stand_in(BEDS[group][1])
    songs = json.loads(tune.TABLE.read_text(encoding="utf-8"))["music"][song]
    layers = {stem: tune.measured(tune.MUSIC / f"{stem}.ogg") for stem in songs["stems"]}
    air = ambience(place, len(next(iter(layers.values()))))
    sounds = json.loads((tune.ROOT / "data/sounds.json").read_text(encoding="utf-8"))["sounds"]
    print("| 合図 | " + " | ".join(f"層 {i}: 真ん中／悪い 1 割" for i in range(len(songs["layers"]))) + " | 鳴ると曲が下がる dB |")
    print("|---|" + "---|" * (len(songs["layers"]) + 1))
    beds = [bands(air + sum(layers[stem] * core.gain(db) for stem, db in zip(songs["stems"], row) if db > -60)) for row in songs["layers"]]
    worst = 99.0
    for name in CUES[group]:
        cue = bands(sf.read(tune.ROOT / f"assets/audio/sfx/{sounds[name]['files'][0]}.wav")[0])
        cells = [(np.median(g), np.quantile(g, 0.1)) for g in (gaps(cue, bed) for bed in beds)]
        worst = min(worst, *(cells[i][1] for i in WORST.get(group, (0, 1))))
        print(f"| `{name}` | " + " | ".join(f"{m:+.0f}／{low:+.0f}" for m, low in cells) + f" | {sounds[name].get('duck', [0])[0]} |")
    print(f"いちばん悪い値 {worst:+.1f} dB")


def main() -> int:
    for group in sys.argv[1:] or CUES:
        print(f"\n{group}: 曲 {BEDS[group][0]}、環境音 {stand_in(BEDS[group][1]) or 'なし'}")
        measure(group)
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
