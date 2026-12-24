"""試作（DOC-4）: 鐘 3 種、大鐘の 4 音、ほかの楽器の見本。結果は docs/screenshots/doc4/。

    .venv/Scripts/python.exe tools/audio/demo.py
"""

from __future__ import annotations

import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from kos import bell, core, export, instruments as ins, measure, space  # noqa: E402

OUT = Path(__file__).resolve().parents[2] / "docs/screenshots/doc4"


def great_bell() -> np.ndarray:
    return bell.ring(bell.great("D3"), 16.0)


def small_bell() -> np.ndarray:
    return bell.ring(bell.chest(), 2.4, 0.8)


def parry_bell() -> np.ndarray:
    return bell.ring(bell.parry("D4"), 2.4)


def motif() -> np.ndarray:
    """大鐘の 4 音を 1 回。4 音目の前だけ 1.5 倍待つ。鐘楼の響き。"""
    page = core.Canvas(26.0)
    for at, note, force in ((0.0, "D3", 0.9), (2.4, "F3", 0.8), (4.8, "Eb3", 0.85), (8.4, "Bb2", 1.0)):
        page.add(bell.ring(bell.great(note), 17.0, force), at)
    return space.reverb(page.data, "tower", -13.0)[:core.samples(26.0)]


def strings() -> np.ndarray:
    page = core.Canvas(7.0)
    for note, db in (("D2", 0), ("A2", -3), ("F3", -6)):
        page.add(ins.bowed(note, 5.5, "demo"), 0.0, db)
    return space.reverb(page.data, "tower", -8.0)[:core.samples(7.0)]


def pluck() -> np.ndarray:
    page = core.Canvas(9.0)
    for at, note in ((0.05, "D3"), (1.25, "F3"), (2.45, "Eb3")):
        page.add(ins.plucked(note, 4.0, "demo"), at, 0.0, -0.2)
    return space.reverb(page.data, "shore", -12.0)[:core.samples(9.0)]


def choir() -> np.ndarray:
    page = core.Canvas(8.0)
    for note, db in (("D2", 0), ("A2", -2), ("D3", -4)):
        page.add(ins.voices(note, 6.0, "demo", "u", "o"), 0.0, db)
    return space.reverb(page.data, "crypt", -7.0)[:core.samples(8.0)]


def flute() -> np.ndarray:
    page = core.Canvas(8.0)
    for at, note, long in ((0.0, "D4", 1.7), (1.8, "F4", 1.5), (3.4, "Eb4", 2.8)):
        page.add(ins.breath(note, long, "demo"), at, 0.0, 0.15)
    return space.reverb(page.data, "shore", -9.0)[:core.samples(8.0)]


def drums() -> np.ndarray:
    page = core.Canvas(5.0)
    for i, (at, freq, force) in enumerate(((0.0, 58, 1.0), (0.9, 58, 0.5), (1.35, 86, 0.7), (1.8, 58, 1.0), (2.7, 86, 0.5))):
        page.add(ins.drum(f"demo{i}", freq, force=force), at)
    return space.reverb(page.data, "town", -14.0)[:core.samples(5.0)]


def wind_loop() -> np.ndarray:
    """環境音のループの見本: 風。帯域も強さも、継ぎ目で途切れない作り方。"""
    n = core.samples(24.0)
    t = np.arange(n) / n
    gen = core.rng("wind_loop")
    out = np.zeros((n, 2))
    for low, high, turns, db in ((60, 260, 2, 0.0), (300, 900, 3, -9.0), (900, 2600, 5, -18.0)):
        gust = 0.6 + 0.4 * np.sin(2 * np.pi * (turns * t + gen.random())) * np.sin(2 * np.pi * (t + gen.random()))
        out += space.loop_band(gen.standard_normal((n, 2)), low, high) * gust[:, None] * core.gain(db)
    return out


def tune_loop() -> np.ndarray:
    """曲のループの見本: 24 秒ごとに戻る弦と撥弦。余韻は先頭へ回り込む。"""
    page = core.Canvas(24.0, loop=True)
    for i, note in enumerate(("D2", "Bb1", "C2", "D2")):
        page.add(ins.bowed(note, 7.0, "tune"), i * 6.0, -4.0)
    for at, note in ((0.0, "D3"), (4.0, "F3"), (8.0, "Eb3"), (18.0, "A3"), (22.0, "C4")):
        page.add(ins.plucked(note, 4.0, "tune"), at, 0.0, -0.2)
    return space.reverb(page.data, "shore", -9.0, loop=True)


# 名前: (作る関数, 種類, 大きさ, 図の上限 Hz)
ITEMS = {
    "great_bell": (great_bell, "bell", -3.0, 2500), "small_bell": (small_bell, "bell", -6.0, 9000),
    "parry_bell": (parry_bell, "bell", -3.0, 6000), "motif": (motif, "motif", -19.0, 1500),
    "strings": (strings, "part", -20.0, 3000), "pluck": (pluck, "part", -20.0, 3000), "choir": (choir, "part", -20.0, 3000),
    "wind_loop": (wind_loop, "ambient", -32.0, 3000), "tune_loop": (tune_loop, "bgm", -26.0, 1500),
    "flute": (flute, "part", -20.0, 5000), "drums": (drums, "part", -18.0, 1500),
}


def make(name: str) -> tuple[str, np.ndarray, Path]:
    build, kind, level, _top = ITEMS[name]
    x = build()
    if kind not in ("ambient", "bgm"):  # ループの端は消さない
        x = core.fade_edges(x, 0.0005, 0.4)
    if kind == "bell":
        x = export.level_peak(x, level)
        return name, x, export.write_wav(OUT / f"{name}.wav", x)
    x = export.level_loud(x, level)
    return name, x, export.write_ogg(OUT / f"{name}.ogg", x)


def report(name: str, x: np.ndarray, base: float, seconds: float) -> list[str]:
    lines = [f"## {name}（基音 {base:.1f} Hz）", "", "| 倍音 | 設計 Hz | 実測 Hz | 比 | 強さ dB | 60 dB 減衰 秒 | うなり Hz | 深さ dB |",
             "|---|---|---|---|---|---|---|---|"]
    found = measure.peaks(x, 0.08, seconds, -55.0)
    for label, ratio, _level, _life in bell.PARTIALS[:11]:
        near = [p for p in found if abs(p[0] / (base * ratio) - 1) < 0.02]
        if not near:
            lines.append(f"| {label} | {base * ratio:.1f} | なし | | | | | |")
            continue
        freq, level = max(near, key=lambda p: p[1])
        life = measure.ring_time(x, freq)
        rate, depth = measure.beat_rate(x, freq, min(max(life * 0.6, 0.8), seconds + 4))
        lines.append(f"| {label} | {base * ratio:.1f} | {freq:.1f} | {freq / base:.3f} | {level:.1f} | {life:.2f} | {rate:.2f} | {depth:.1f} |")
    bright = [measure.centroid(x, at, 0.1) for at in (0.0, 0.5, 1.5)]
    lines += ["", f"- −55 dB までの倍音の数 {len(found)}、明るさの中心 0 秒 {bright[0]:.0f} → 0.5 秒 {bright[1]:.0f} → 1.5 秒 {bright[2]:.0f} Hz、"
              f"いちばん大きい時刻 {np.abs(x).max(axis=1).argmax() / core.SR * 1000:.1f} ms、{export.loudness(x):.1f} LUFS", ""]
    return lines


def main() -> int:
    started = time.time()
    with ProcessPoolExecutor(8) as pool:
        made = {name: (x, path) for name, x, path in pool.map(make, ITEMS)}
        jobs = [pool.submit(report, n, made[n][0], core.hz(note), sec)
                for n, note, sec in (("great_bell", "D3", 4.0), ("small_bell", "D5", 1.2), ("parry_bell", "D4", 1.5))]
        pics = [pool.submit(measure.picture, [(n, made[n][0], ITEMS[n][3]) for n in group], OUT / file)
                for file, group in (("bells.png", ("great_bell", "small_bell", "parry_bell")), ("motif.png", ("motif",)),
                                    ("instruments.png", ("strings", "pluck", "choir", "flute", "drums")))]
        lines = ["# 試作の実測（tools/audio/demo.py が書く）", ""] + sum((j.result() for j in jobs), [])
        for p in pics:
            p.result()
    good, text = True, []
    for mode, extra in (("sfx", ("--max-sfx-sec", "30")), ("ambient", ()), ("bgm", ())):
        group = [made[n][1] for n in ITEMS if (ITEMS[n][1] if ITEMS[n][1] in ("ambient", "bgm") else "sfx") == mode]
        ok, found = export.check(group, mode, *extra)
        good &= ok
        text.append(found)
    lines += ["## check_audio.py", "", "```", *text, "```", ""]
    (OUT / "measure.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))
    print(f"{time.time() - started:.1f} 秒、検査 {'合格' if good else '不合格'}")
    return 0 if good else 1


if __name__ == "__main__":
    raise SystemExit(main())
