"""曲の仕上げ: パートの釣り合い、合図の場所のへこみ、層の大きさ、OGG、検査、記録と図。

曲の行（music_title.py が見本）は、パートごとの Canvas を渡すだけ。audio.md 2.2 の値は TARGETS に写す。
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import soundfile as sf

from . import core, export, score

ROOT = Path(__file__).resolve().parents[3]
MUSIC = ROOT / "assets/audio/music"
TABLE = ROOT / "data/music.json"
ZONES = ((40, 100), (100, 300), (300, 700), (700, 1500), (1500, 3000), (3000, 5000), (5000, 12000))


CACHE = ROOT / "tools/audio/_tmp_parts"  # 作り終えたパートの控え（Git に入らない）


def _part(render: Callable[[str], np.ndarray], song: str, index: int, name: str, recipe: str) -> Path:
    """recipe（譜と弾き方の値）と kos の中身が前と同じなら、控えを使う。違えば作り直し、古い控えを消す。"""
    code = b"".join((Path(__file__).parent / f"{x}.py").read_bytes() for x in ("core", "bell", "instruments", "players", "score", "space"))
    path = CACHE / f"{song}_{index:02}_{hashlib.sha256(code + recipe.encode('utf-8')).hexdigest()[:16]}.npy"
    if not path.exists():
        x = render(name).astype(np.float32)
        CACHE.mkdir(exist_ok=True)
        for old in CACHE.glob(f"{song}_{index:02}_*.npy"):
            old.unlink()
        np.save(path, x)
    return path


def play(pool: ProcessPoolExecutor, render: Callable[[str], np.ndarray], song: str, recipes: dict[str, str]) -> dict[str, Path]:
    """全パートを同時に作り、控えの場所を返す（1 本 40 MB あるので、中身は要る時に 1 本ずつ読む）。
    recipes は、パート名 → そのパートの音を決める値を全部並べた文字。"""
    jobs = {name: pool.submit(_part, render, song, i, name, recipe) for i, (name, recipe) in enumerate(recipes.items())}
    return {name: job.result() for name, job in jobs.items()}


def clear_cues(x: np.ndarray) -> np.ndarray:
    """3〜5 kHz を 6 dB へこませる（受け流しの合図の場所。audio.md 6.5）。ループの継ぎ目は切れない。"""
    freq = np.fft.rfftfreq(len(x), 1 / core.SR)
    octaves = np.log2(np.maximum(freq, 1.0) / 3870.0)
    shape = core.gain(-6.0) ** np.exp(-(octaves / 0.62) ** 4)
    rumble = 1.0 / np.sqrt(1.0 + (30.0 / np.maximum(freq, 1e-3)) ** 6)  # 30 Hz より下は、鳴らないのに場所だけ取る
    return np.stack([np.fft.irfft(np.fft.rfft(x[:, side]) * shape * rumble, len(x)) for side in (0, 1)], axis=1)


def dip(x: np.ndarray, low: float, high: float, db: float) -> np.ndarray:
    """low〜high Hz を db へこませる（ボスの曲で、敵の合図の場所を空ける）。ループの継ぎ目は切れない。"""
    freq = np.fft.rfftfreq(len(x), 1 / core.SR)
    middle, half = np.sqrt(low * high), np.log2(high / low) / 2
    shape = core.gain(db) ** np.exp(-(np.log2(np.maximum(freq, 1.0) / middle) / (half * 1.15)) ** 4)
    return np.stack([np.fft.irfft(np.fft.rfft(x[:, side]) * shape, len(x)) for side in (0, 1)], axis=1)


def blend(parts: dict[str, Path], gains: dict[str, float]) -> np.ndarray:
    out = None
    for name in gains:
        x = np.load(parts[name], mmap_mode="r")
        out = np.zeros(x.shape) if out is None else out
        out += x * np.float32(core.gain(gains[name]))
    return out


def fit_layer(base: np.ndarray, extra: np.ndarray, lufs: float) -> np.ndarray:
    """base に重ねた時に合計が lufs になるよう、extra の大きさを決める。"""
    db = lufs - export.loudness(extra)
    for _ in range(6):  # 大きさの差だけ動かす。1 回ごとに差が半分より小さくなる
        db += (lufs - export.loudness(base + extra * core.gain(db))) * 1.5
    return extra * core.gain(db)


def measured(path: Path) -> np.ndarray:
    return sf.read(path)[0]


def describe(name: str, x: np.ndarray) -> str:
    """圧縮した後の実測 1 行。"""
    mono = x.mean(axis=1)
    power = np.abs(np.fft.rfft(mono)) ** 2
    freq = np.fft.rfftfreq(len(mono), 1 / core.SR)
    zones = " / ".join(f"{10 * np.log10(power[(freq >= a) & (freq < b)].sum() / power.sum() + 1e-12):.0f}" for a, b in ZONES)
    hop = core.samples(0.5)
    level = np.array([core.to_db(np.sqrt((x[i:i + hop] ** 2).mean())) for i in range(0, len(x) - hop + 1, hop)])
    quiet = float((level < level.max() - 24).mean() * 100)
    return (f"| {name} | {len(x)} | {len(x) / core.SR:.4f} | {export.loudness(x):.1f} | {core.to_db(np.abs(x).max()):.1f} | "
            f"{zones} | {level.max():.0f} 〜 {level.min():.0f} | {quiet:.0f}% |")


def describe_file(name: str, path: Path) -> str:
    """長い曲を何本も測る時に使う。中身を受け渡さず、1 本ずつ読むので、メモリが少なくて済む。"""
    return describe(name, measured(path))


def share(path: Path, db: float) -> float:
    return export.loudness(np.load(path)) + db


def shares(pool: ProcessPoolExecutor, parts: dict[str, Path], gains: dict[str, float], whole: np.ndarray) -> list[str]:
    """パートごとの大きさ（鳴っている所だけ。全体との差）。"""
    level = export.loudness(whole)
    each = pool.map(share, [parts[name] for name in gains], gains.values())
    return ["| パート | 全体との差 LU |", "|---|---|", *(f"| {name} | {x - level:.1f} |" for name, x in zip(gains, each))]


HEAD = ("| 音 | 標本 | 秒 | LUFS | 山 dBFS | 帯域の割合 dB（" + "・".join(f"{a}-{b}" for a, b in ZONES) + "） | 0.5 秒ごとの大きさ dB | 静かな時間（最大 −24 dB より下） |\n"
        "|---|---|---|---|---|---|---|---|")


def save_row(row_id: str, row: dict, kind: str = "music") -> None:
    """data/music.json の、この曲の行だけを書き替える。kind を "ambience" にすると環境音の行。"""
    data = json.loads(TABLE.read_text(encoding="utf-8")) if TABLE.exists() else {"format": 1, "music": {}, "ambience": {}}
    data[kind][row_id] = row
    text = ['{', '  "format": 1,']
    groups = ("music", "ambience")
    for group in groups:
        rows = [f'    {json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}' for k, v in data[group].items()]
        body = "{\n" + ",\n".join(rows) + "\n  }" if rows else "{}"
        text.append(f'  "{group}": {body}' + ("," if group != groups[-1] else ""))
    TABLE.write_text("\n".join([*text, "}", ""]), encoding="utf-8", newline="\n")


def notation(parts: dict[str, list[score.Note]], meter: score.Meter) -> list[str]:
    """譜の検査と表。"""
    bad = score.fourth_note(parts, meter)
    lines = [f"- 4 音目の規則: {'触れる所 0' if not bad else '**不合格** ' + '／'.join(bad)}（{sum(map(len, parts.values()))} 音）"]
    for name, notes in parts.items():
        if len(notes) < 5:
            continue
        near = [f"{tune} {same}/{total}" for tune, same, total in score.resembles(notes)[:4]]
        lines.append(f"- 似ている旋律（続けて同じ動き/その曲の動き）{name}: {'、'.join(near)}")
    return lines + [""] + score.table(parts, meter) + [""]


def roll(parts: dict[str, list[score.Note]], meter: score.Meter, sounds: dict[str, np.ndarray], path: Path, marks: dict[int, str]) -> None:
    """上 = 譜（横の線が音）、中 = 周波数の図（対数）、下 = 大きさ。同じ時間の軸で並べる。"""
    import matplotlib
    matplotlib.use("Agg")
    matplotlib.rcParams["font.family"] = ["Meiryo", "Yu Gothic", "DejaVu Sans"]
    from matplotlib import pyplot as plt
    from scipy import signal
    fig, axes = plt.subplots(1 + 2 * len(sounds), 1, figsize=(20, 5 + 5.4 * len(sounds)), sharex=True,
                             height_ratios=[4] + [4, 1.3] * len(sounds))
    colors = plt.get_cmap("tab10")
    for i, (name, notes) in enumerate(parts.items()):
        for j, n in enumerate(notes):
            axes[0].plot([n.at * meter.beat, n.end * meter.beat], [n.midi] * 2, lw=1.5 + 7 * n.force, color=colors(i), alpha=0.75,
                         solid_capstyle="butt", label=name if j == 0 else None)
    axes[0].legend(loc="upper right", ncol=6)
    axes[0].set_ylabel("MIDI")
    for k, (name, x) in enumerate(sounds.items()):
        ax, line = axes[1 + 2 * k], axes[2 + 2 * k]
        f, t, s = signal.stft(x.mean(axis=1).astype(np.float32), core.SR, nperseg=8192, noverlap=4096)
        rows = np.geomspace(30, 9000, 320)  # 対数の目盛りへ写してから 1 枚の絵にする（点ごとに描くと遅い）
        level = 20 * np.log10(np.abs(s[np.round(rows * 8192 / core.SR).astype(int)]) + 1e-9)
        ax.imshow(level, origin="lower", aspect="auto", extent=(0, t[-1], 0, len(rows)), vmin=level.max() - 75, vmax=level.max(), cmap="magma")
        ticks = (50, 100, 200, 500, 1000, 2000, 5000)
        ax.set_yticks([np.log(v / 30) / np.log(300) * len(rows) for v in ticks], [str(v) for v in ticks])
        ax.set_ylabel(f"{name} Hz")
        hop = core.samples(0.1)
        rms = [core.to_db(np.sqrt((x[i:i + hop] ** 2).mean())) for i in range(0, len(x), hop)]
        line.plot(np.arange(len(rms)) * 0.1, rms, lw=0.9)
        line.set_ylim(max(rms) - 45, max(rms) + 3)
        line.grid(alpha=0.3)
        line.set_ylabel("dB")
    for ax in axes:
        for bar, label in marks.items():
            ax.axvline((bar - 1) * meter.beats * meter.beat, color="0.6", lw=0.8, ls="--")
            if ax is axes[0]:
                ax.text((bar - 1) * meter.beats * meter.beat, ax.get_ylim()[1], f" {bar} {label}", va="top", fontsize=9)
    axes[-1].set_xlim(0, meter.seconds)
    axes[-1].set_xlabel("s")
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=70)
    plt.close(fig)
