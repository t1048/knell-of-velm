"""曲の弾き手の見本と実測（AUD-3）: 高さのずれ、余韻、倍音、周波数の図。

    .venv/Scripts/python.exe tools/audio/players_demo.py      → docs/screenshots/aud3/players.png・players.md
"""

from __future__ import annotations

import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from kos import core, instruments as ins, measure, players, tune  # noqa: E402

OUT = tune.ROOT / "docs/screenshots/aud3"
LINE = (("D4", 1.6, 0.42), ("E4", 0.8, 0.46), ("G4", 1.6, 0.56), ("F4", 2.6, 0.42))
LOW = (("D3", 1.6, 0.46), ("E3", 0.8, 0.46), ("G3", 1.6, 0.60), ("F3", 2.6, 0.44))


def events(line) -> list[players.Event]:
    out, at = [], 0.05
    for i, (note, long, force) in enumerate(line):
        out.append((at, long, core.hz(note), force, i % 2 == 1))
        at += long
    return out


def harps() -> np.ndarray:
    page = core.Canvas(9.0)
    for at, note, force in ((0.05, "D2", 0.6), (0.10, "D3", 0.5), (2.5, "A3", 0.3), (3.4, "D4", 0.38), (5.0, "D3", 0.25), (6.5, "D3", 0.75)):
        page.add(players.harp(core.hz(note), 8.0, force, f"demo{at}"), at)
    return page.data


def beats() -> np.ndarray:
    page = core.Canvas(6.0)
    for i, force in enumerate((0.95, 0.4, 0.66, 0.34, 0.5)):
        page.add(ins.drum(f"d{i}", 57, 1.5, force, 0.28, 2.4), 0.05 + i * 0.36)
        page.add(players.stroke(core.hz("D2"), 0.3, force, f"d{i}"), 2.1 + i * 0.36)
        page.add(ins.drum(f"m{i}", 92, 0.8, force, 0.32, 1.4), 4.0 + i * 0.2, -3.0)
        page.add(players.rim(f"r{i}", force), 5.1 + i * 0.16, -6.0)
    return page.data


ITEMS = {
    "harp": (harps, 5000), "flute": (lambda: players.flute_line(events(LINE), "demo"), 5000),
    "solo cello": (lambda: players.bowed_line(events(LOW), "demo", "cello", 1, 1900, 0.3, 1.4, 15.0, 0.0), 5000),
    "strings": (lambda: players.bowed_line(events(LOW), "demo", "viola", 5, 1300), 5000),
    "drums": (beats, 3000), "surf": (lambda: players.surf("demo")[0], 7000),
}


def make(name: str) -> np.ndarray:
    return ITEMS[name][0]()


def cents(x: np.ndarray, start: float, long: float, freq: float) -> float:
    """倍音 1〜4 の山から見た、高さのずれ（セント）。"""
    mono = core.stereo(x).mean(axis=1)[core.samples(start):core.samples(start + long)]
    size = 1 << 20
    spec = np.abs(np.fft.rfft(mono * np.hanning(len(mono)), size))
    found = []
    for k in (1, 2, 3, 4):
        a, b = (int(freq * k * 2 ** (c / 1200) * size / core.SR) for c in (-60, 60))
        peak = a + int(spec[a:b].argmax())
        found.append((spec[peak], 1200 * np.log2(peak * core.SR / size / freq / k)))
    return float(sum(w * c for w, c in found) / sum(w for w, _ in found))


def string(note: str) -> str:
    freq = core.hz(note)
    x = players.harp(freq, 10.0, 0.5, "tune")
    soft, hard = (measure.centroid(players.harp(freq, 1.0, f, "tune"), 0.0, 0.3) for f in (0.25, 0.75))
    return f"| 琴 {note} | {cents(x, 0.2, 3.0, freq):+.1f} | {measure.ring_time(x, freq):.1f} | {soft:.0f} → {hard:.0f} |"


def main() -> int:
    with ProcessPoolExecutor(8) as pool:
        sounds = dict(zip(ITEMS, pool.map(make, ITEMS)))
        rows = list(pool.map(string, ("Eb2", "D2", "F2", "A2", "D3", "A3", "E4")))
        halves = [list(ITEMS)[:3], list(ITEMS)[3:]]
        jobs = [pool.submit(measure.picture, [(n, sounds[n], ITEMS[n][1]) for n in half], OUT / f"players_{i + 1}.png") for i, half in enumerate(halves)]
        for job in jobs:
            job.result()
    lines = ["# 弾き手の実測（tools/audio/players_demo.py が書く）", "", "| 音 | 高さのずれ セント | 60 dB の減衰 秒 | 明るさの中心 Hz（弱く → 強く） |", "|---|---|---|---|", *rows]
    for name, line in (("flute", LINE), ("solo cello", LOW), ("strings", LOW)):
        for at, long, freq, _force, _slur in events(line):
            if long > 1:
                lines.append(f"| {name} {freq:.0f} Hz | {cents(sounds[name], at + 0.4, long - 0.5, freq):+.1f} | — | {measure.centroid(sounds[name], at + 0.4, long - 0.5):.0f} |")
    (OUT / "players.md").write_text("\n".join([*lines, ""]), encoding="utf-8")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
