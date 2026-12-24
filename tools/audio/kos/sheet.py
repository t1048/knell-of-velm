"""効果音の行 1 つ分の仕上げ: audio.md の表を読み、書き出し・sounds.json・検査・実測の表・図・試聴用の 1 本を作る。

長さ・数・山・同時・置き方・優先は audio.md 4 章の表が正本で、ここでは写すだけ（手で書き写さない）。
使い方は tools/audio/sfx_combat.py が見本。
"""

from __future__ import annotations

import json
import re
import time
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from . import core, export, foley, measure, space

ROOT = Path(__file__).resolve().parents[3]
SFX = ROOT / "assets/audio/sfx"
SOUNDS = ROOT / "data/sounds.json"
REACH = {"近": "near", "中": "mid", "遠": "far", "広": "wide", "平": "flat", "画": "flat"}


@dataclass(frozen=True)
class Row:
    id: str
    scene: str
    seconds: float
    takes: int
    peak: float
    voices: int
    reach: str
    priority: int
    loop: bool

    def files(self) -> list[str]:
        return [self.id] if self.takes == 1 else [f"{self.id}_{chr(97 + i)}" for i in range(self.takes)]


@dataclass(frozen=True)
class Recipe:
    """build(take, seconds) は Stack を返す。extra は sounds.json に足す値（pitch・duck など）。"""
    build: Callable[[int, float], foley.Stack]
    tail: float = 0.06  # 終わりを消す秒
    pitch: float | None = None  # None なら、数が 2 以上の物に 0.04
    extra: dict | None = None
    press: float = 3.0  # 山を抑えて本体を持ち上げる dB
    loud: float | None = None  # 変化どうしの大きさをそろえる LUFS（足音）。山は表の値を超えない


def rows(owner: str) -> dict[str, Row]:
    """audio.md 4 章と 5.2 の表から、行 owner（例 "AUD-2"）の分を読む。"""
    text = (ROOT / "docs/design/audio.md").read_text(encoding="utf-8")
    found = {}
    for line in text.splitlines():
        c = [x.strip() for x in line.strip().strip("|").split("|")]
        if len(c) == 9:  # 5.2 の表には「場面」の列が無い
            c.insert(1, "環境音の間に、時々")
        if len(c) != 10 or c[-1] != owner or not re.fullmatch(r"`[a-z0-9_]+`", c[0]):
            continue
        name = c[0].strip("`")
        found[name] = Row(name, c[1], float(c[2].split()[-1]), int(c[4]), float(c[5].replace("−", "-")), int(c[6]),
                          REACH[c[7][0]], int(c[8]), "輪" in c[7] + c[2])
    return found


def finish(stack: foley.Stack, row: Row, recipe: Recipe) -> np.ndarray:
    if row.loop:  # 端を消すと、1 周ごとに途切れる
        return export.level_peak(space.loop_band(stack.data, 32.0, 16000.0), max(row.peak, -23.9))
    x = foley.press(core.band(stack.data, 32.0, None), recipe.press)
    x = export.level_peak(core.fade_edges(x, 0.001, recipe.tail), max(row.peak, -23.9))  # 検査の下限が −24.0
    return x if recipe.loud is None else x * min(1.0, core.gain(recipe.loud - export.loudness(x)))


def _make(job: tuple[Recipe, Row, int]) -> tuple[str, np.ndarray, list[str], dict[str, float], np.ndarray]:
    recipe, row, take = job
    stack = recipe.build(take, row.seconds)
    x = finish(stack, row, recipe)
    name = row.files()[take]
    export.write_wav(SFX / f"{name}.wav", x)
    return name, x, [part for part, _ in stack.layers], facts(x), _bands(x)


def write_sounds(recipes: dict[str, Recipe], table: dict[str, Row]) -> None:
    """この行の ID だけを差し替える。ほかの行の分と volume の直しは残す。"""
    data = json.loads(SOUNDS.read_text(encoding="utf-8")) if SOUNDS.exists() else {"format": 1, "sounds": {}}
    for name, row in table.items():
        recipe = recipes[name]
        pitch = recipe.pitch if recipe.pitch is not None else (0.04 if row.takes > 1 else 0.0)
        entry = {"files": row.files(), "reach": row.reach, "max": row.voices, "priority": row.priority}
        entry |= {"pitch": pitch} if pitch else {}
        entry |= {"loop": True} if row.loop else {}
        entry |= recipe.extra or {}
        volume = data["sounds"].get(name, {}).get("volume")
        data["sounds"][name] = entry | ({"volume": volume} if volume else {})
    lines = ",\n".join(f"    {json.dumps(k)}: {json.dumps(v)}" for k, v in data["sounds"].items())
    SOUNDS.write_text(f'{{\n  "format": 1,\n  "sounds": {{\n{lines}\n  }}\n}}\n', encoding="utf-8", newline="\n")


# ── 実測 ────────────────────────────────────────────
def _bands(x: np.ndarray) -> np.ndarray:
    """1/3 オクターブ × 10 ミリ秒の強さ dB。変化どうしの違いを測る。"""
    mono = core.stereo(x).mean(axis=1)
    hop = core.samples(0.01)
    frames = np.lib.stride_tricks.sliding_window_view(np.pad(mono, (0, 2048)), 2048)[::hop] * np.hanning(2048)
    power = np.abs(np.fft.rfft(frames, axis=1)) ** 2
    freq = np.fft.rfftfreq(2048, 1 / core.SR)
    edges = 80 * 2 ** (np.arange(0, 23) / 3)
    out = np.stack([power[:, (freq >= a) & (freq < max(b, a + 22))].sum(axis=1) for a, b in zip(edges, edges[1:])], axis=1)
    level = 10 * np.log10(out + 1e-9)
    return np.maximum(level, level.max() - 50)


def facts(x: np.ndarray) -> dict[str, float]:
    mono = core.stereo(x).mean(axis=1)
    power = np.abs(np.fft.rfft(mono)) ** 2
    freq = np.fft.rfftfreq(len(mono), 1 / core.SR)
    total = power.sum() + 1e-20
    ok = (freq > 40) & (freq < 16000)
    cum = np.cumsum(mono ** 2) / ((mono ** 2).sum() + 1e-20)
    loud = np.convolve(mono ** 2, np.ones(441) / 441, "same")
    above = np.nonzero(loud > loud.max() * 1e-2)[0]
    return {"seconds": len(x) / core.SR, "center": float(2 ** ((power[ok] * np.log2(freq[ok])).sum() / power[ok].sum())),
            "low": float(power[freq < 200].sum() / total * 100), "high": float(power[freq > 3000].sum() / total * 100),
            "peak": core.to_db(np.abs(x).max()), "peak_ms": float(np.abs(mono).argmax() / core.SR * 1000),
            "half_ms": float(np.searchsorted(cum, 0.5) / core.SR * 1000),
            "last_ms": float((above[-1] - above[0]) / core.SR * 1000), "lufs": export.loudness(x)}


def report(table: dict[str, Row], results: list[tuple]) -> list[str]:
    lines = ["| 音 | 長さ 秒 | 山 dBFS | 大きさ LUFS | 高さの重心 Hz | 200 Hz 未満 % | 3 kHz 超 % | 山の時刻 ms | 力の半分 ms | −20 dB までの長さ ms | 層 |",
             "|---|---|---|---|---|---|---|---|---|---|---|"]
    parts, data, maps_of = ({r[0]: r[i] for r in results} for i in (2, 3, 4))
    apart = ["| ID | 変化の数 | 互いの違い dB（いちばん近い組） | 重心の幅 Hz |", "|---|---|---|---|"]
    for name, row in table.items():
        seen = []
        for file in row.files():
            f = data[file]
            seen.append(f["center"])
            lines.append(f"| {file} | {f['seconds']:.2f} | {f['peak']:.1f} | {f['lufs']:.1f} | {f['center']:.0f} | {f['low']:.0f} | "
                         f"{f['high']:.0f} | {f['peak_ms']:.0f} | {f['half_ms']:.0f} | {f['last_ms']:.0f} | {len(parts[file])}（{'・'.join(dict.fromkeys(parts[file]))}） |")
        if row.takes > 1:
            maps = [maps_of[f] for f in row.files()]
            gaps = [np.sqrt(((a - b) ** 2).mean()) for i, a in enumerate(maps) for b in maps[i + 1:]]
            apart.append(f"| {name} | {row.takes} | {min(gaps):.1f} | {min(seen):.0f}〜{max(seen):.0f} |")
    return ["## 実測", "", *lines, "", "## 変化どうしの違い", "", *apart, ""]


def audition(names: list[str], table: dict[str, Row], made: dict[str, np.ndarray], path: Path, gap: float = 0.7) -> list[str]:
    """代表の音を順に並べた 1 本と、名前と時刻の表。変化のある音は続けて全部鳴らす。"""
    lines, pieces, at = ["| 時刻 | 音 | 場面 |", "|---|---|---|"], [np.zeros((core.samples(0.3), 2))], 0.3
    for name in names:
        for file in table[name].files():
            x = core.stereo(np.concatenate([made[file]] * 2) if table[name].loop else made[file])  # 輪は 2 周。継ぎ目を聴く
            lines.append(f"| {int(at // 60)}:{at % 60:05.2f} | `{file}` | {table[name].scene} |")
            pause = np.zeros((core.samples(0.25 if file != table[name].files()[-1] else gap), 2))
            pieces += [x, pause]
            at += (len(x) + len(pause)) / core.SR
    export.write_wav(path, np.concatenate(pieces))
    return ["## 試聴用の 1 本 " + path.name, "", *lines, ""]


def run(owner: str, recipes: dict[str, Recipe], out: Path, sample: list[str], pictures: dict[str, list[str]],
        only: list[str] | None = None) -> int:
    """作って検査する。戻り値は終了コード。only に ID を渡すと、その分だけ作り直して実測する（作業中の確認用）。"""
    started = time.time()
    table = rows(owner)
    if set(table) != set(recipes):
        print("audio.md の表と作り方が合わない:", sorted(set(table) ^ set(recipes)))
        return 1
    if only:
        table = {k: r for k, r in table.items() if k in only}
    jobs = [(recipes[r.id], r, i) for r in table.values() for i in range(r.takes)]
    with ProcessPoolExecutor(export.WORKERS) as pool:
        results = list(pool.map(_make, jobs))
        made = {r[0]: r[1] for r in results}
        longest = max(r.seconds for r in table.values())  # 登場や撃破の音は、検査の既定 2.5 秒より長いのが設計どおり
        loops = [SFX / f"{n}.wav" for r in table.values() if r.loop for n in r.files()]
        shorts = [SFX / f"{n}.wav" for n in made if SFX / f"{n}.wav" not in loops]
        checking = [pool.submit(export.check, shorts, "sfx", "--max-sfx-sec", str(max(2.5, longest + 0.1)))] if shorts else []
        checking += [pool.submit(export.check, loops, "ambient", "--min-loop-sec", "3")] if loops else []
        shots = [pool.submit(measure.picture, [(n, made[n], 9000.0) for n in group], out / f"{file}.png")
                 for file, group in pictures.items() if set(group) <= set(made)]
        for s in shots:
            s.result()
        good = all([c.result()[0] for c in checking])
        text = "\n".join(c.result()[1] for c in checking)
    if only:
        print("\n".join([*report(table, results), text]))
        return 0 if good else 1
    write_sounds(recipes, table)
    lines = [f"# {owner} の効果音の実測（{len(table)} ID・{len(made)} 本）", ""]
    lines += audition(sample, table, made, out / "audition.wav") + report(table, results)
    lines += ["## check_audio.py", "", "```", text, "```", ""]
    out.mkdir(parents=True, exist_ok=True)
    (out / "measure.md").write_text("\n".join(lines), encoding="utf-8", newline="\n")
    print("\n".join(lines))
    print(f"{len(made)} 本、{time.time() - started:.1f} 秒、検査 {'合格' if good else '不合格'}")
    return 0 if good else 1
