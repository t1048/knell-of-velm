"""塩の聖女イゼルと沈王オルドレンの音 24 ID・34 本（audio.md 4.5、行 AUD-6b）。

    .venv/Scripts/python.exe tools/audio/sfx_saint_king.py                 … 全部
    .venv/Scripts/python.exe tools/audio/sfx_saint_king.py izel_dash_voice … 名指しした ID だけ（作業中）
    .venv/Scripts/python.exe tools/audio/sfx_saint_king.py --measure       … 声の形・4 音目・大鐘の大きさ・合図との重なりだけ測る

assets/audio/sfx/ と data/sounds.json を書き、実測の表・図・試聴用の 1 本を docs/screenshots/aud6b/ に置く。
イゼルは sfx_izel.py、沈王は sfx_oldren.py。
"""

from __future__ import annotations

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import soundfile as sf

sys.path.insert(0, str(Path(__file__).parent))
import sfx_izel as iz  # noqa: E402
import sfx_oldren as ol  # noqa: E402
import sfx_world  # noqa: E402
from kos import core, export, sheet  # noqa: E402
from kos.sheet import Recipe  # noqa: E402

OUT = sheet.ROOT / "docs/screenshots/aud6b"
TELL, SWING = 0.02, 0.03  # 高さの揺らぎ。予備動作は、隣の声と取り違えない ±0.35 半音
DUCK = {"duck": [-4, 0.7, 0.4]}  # 予備動作の声の間、曲を引く（audio.md 6.6）
VOICE = {"pitch": TELL, "press": 10, "loud": -18.5, "extra": DUCK}
RECIPES: dict[str, Recipe] = {
    "izel_intro": Recipe(iz.izel_intro, 0.1, loud=-20), "izel_dash_voice": Recipe(iz.izel_dash_voice, **VOICE), "izel_blade_voice": Recipe(iz.izel_blade_voice, **VOICE),
    "izel_ground_voice": Recipe(iz.izel_ground_voice, **VOICE), "izel_shard_voice": Recipe(iz.izel_shard_voice, **VOICE), "izel_die": Recipe(iz.izel_die, 0.4, loud=-19),
    "swing_salt": Recipe(iz.swing_salt, pitch=SWING), "salt_dash": Recipe(iz.salt_dash, 0.1, 0.02), "salt_spikes": Recipe(iz.salt_spikes, 0.2, 0.02),
    "salt_ring": Recipe(iz.salt_ring, 0.3, 0.02), "salt_shard": Recipe(iz.salt_shard), "shard_hit": Recipe(iz.shard_hit), "pillar_break": Recipe(iz.pillar_break, 0.4),
    "oldren_intro": Recipe(ol.oldren_intro, 0.1, loud=-18.5), "oldren_quick_voice": Recipe(ol.oldren_quick_voice, **VOICE), "oldren_thrust_voice": Recipe(ol.oldren_thrust_voice, **VOICE),
    "oldren_heavy_voice": Recipe(ol.oldren_heavy_voice, **VOICE), "oldren_wide_voice": Recipe(ol.oldren_wide_voice, **VOICE),
    "oldren_phase": Recipe(ol.oldren_phase, 0.2), "oldren_die": Recipe(ol.oldren_die, 0.4), "swing_king": Recipe(ol.swing_king, 0.08, SWING),
    "oldren_toll": Recipe(ol.oldren_toll, 2.0, press=10.5, extra={"duck": [-5, 1.2, 1.0, -8]}),
    "toll_slam": Recipe(ol.toll_slam, 0.4), "tide_sweep": Recipe(ol.tide_sweep, 0.2, SWING),
}
TELLS = {"izel_dash_voice": 0.70, "izel_blade_voice": 0.45, "izel_ground_voice": 0.90, "izel_shard_voice": 0.80,  # いちばん早い判定（combat.md 14 章）
         "oldren_quick_voice": 0.50, "oldren_thrust_voice": 0.70, "oldren_heavy_voice": 1.10, "oldren_wide_voice": 1.00}
SAMPLE = [*list(TELLS)[:4], "salt_dash", "swing_salt", "salt_spikes", "salt_ring", "salt_shard", "shard_hit", "pillar_break", "izel_intro", "izel_die",
          *list(TELLS)[4:], "swing_king", "toll_slam", "tide_sweep", "oldren_toll", "oldren_intro", "oldren_phase", "oldren_die"]
PICTURES = {
    "izel_tells": list(TELLS)[:4], "oldren_tells": list(TELLS)[4:], "izel_scenes": ["izel_intro", "izel_die", "pillar_break"],
    "izel_moves": ["swing_salt_a", "salt_dash_a", "salt_spikes", "salt_ring", "salt_shard_a", "shard_hit_a"],
    "oldren_scenes": ["oldren_intro", "oldren_phase", "oldren_die"], "oldren_moves": ["swing_king_a", "toll_slam", "tide_sweep_a", "oldren_toll"],
}


# ── 実測 ────────────────────────────────────────────
def load(name: str) -> np.ndarray:
    x = sf.read(sheet.SFX / f"{name}.wav")[0]
    return x if x.ndim == 1 else x.mean(axis=1)


def level(x: np.ndarray, hop: float = 0.02) -> np.ndarray:
    size = core.samples(hop)
    return np.array([core.to_db(np.sqrt((x[i:i + size] ** 2).mean())) for i in range(0, len(x) - size + 1, size)])


def pitch_at(x: np.ndarray, start: float, seconds: float, low: float, high: float) -> float:
    piece = x[core.samples(start):core.samples(start + seconds)]
    spec = np.abs(np.fft.rfft(piece * np.hanning(len(piece)), 1 << 18))
    freq = np.fft.rfftfreq(1 << 18, 1 / core.SR)
    # 低い声は 2 倍音の方が強いので、3 つの倍音の積で決める
    score = sum(np.log(np.interp(freq * k, freq, spec) + 1e-9) for k in ((1,) if low > 300 else (1, 2, 3)))
    ok = (freq > low) & (freq < high)
    return float(freq[ok][score[ok].argmax()])


def tune_row(job: tuple[str, float, float, float, float]) -> tuple[bool, str]:
    """歌の 3 音の高さ（各音の後ろ半分）。"""
    name, start, long, short, last = job
    x, at, cells, good = load(name), start, [], True
    for note, size in zip(("D3", "F3", "Eb3"), (long, short, last)):
        cents = 1200 * np.log2(pitch_at(x, at + size * 0.4, size * 0.5, 130, 195) / core.hz(note))
        good &= abs(cents) < 35
        cells.append(f"{at:.2f} 秒 {note.replace('b', '♭')} {cents:+.0f} セント")
        at += size
    return good, f"| {name} | " + " | ".join(cells) + f" | {at:.2f} |"


def shape_row(name: str) -> tuple[bool, str]:
    """始まり方（山の 3 dB 下に着くまで）、鳴り終わり（−20 dB）、山の数、300〜700 Hz の割合。鳴り終わりは、いちばん早い判定より前。"""
    x = load(name)
    db = level(x)
    top = db.max()
    start, end = np.argmax(db > top - 3) * 0.02, (np.nonzero(db > top - 20)[0][-1] + 1) * 0.02
    count, up = 0, False
    for v in db:  # 6 dB 沈んでから立ち直った数
        if not up and v > top - 9:
            count, up = count + 1, True
        elif up and v < top - 15:
            up = False
    power, freq = np.abs(np.fft.rfft(x)) ** 2, np.fft.rfftfreq(len(x), 1 / core.SR)
    share = power[(freq > 300) & (freq < 700)].sum() / power.sum() * 100
    centers = [pitch_at(x, a * end, 0.10, *((450, 1300) if name.startswith("izel") else (110 if "wide" in name else 75, 185))) for a in (0.12, 0.78)]
    good = end < TELLS[name]
    return good, f"| `{name}` | {start:.2f} | {count} | {end:.2f} | {TELLS[name]:.2f} | {centers[0]:.0f} → {centers[1]:.0f} | {share:.0f} |"


def clash_row(name: str) -> tuple[bool, str]:
    """防げない合図と重なったとき、合図の場所（300〜700 Hz）で合図の方が何 dB 大きいか。8 dB 以上なら濁らない。"""
    cue, voice = load("cue_unguardable"), load(name)
    n = min(len(cue), len(voice))
    gap = [core.to_db(np.sqrt((core.band(x[:n], 300, 700, 4) ** 2).mean())) for x in (cue, voice)]
    return gap[0] - gap[1] >= 8, f"| `{name}` | {gap[0]:.1f} | {gap[1]:.1f} | {gap[0] - gap[1]:+.1f} |"


def song_row(name: str) -> tuple[bool, str]:
    """対照は、歌が止まった所に 4 音目をわざと足した音。これが見つからなければ、検査の方が壊れている。"""
    base, _, control = name.partition("+")
    x = load(base)
    if control:
        at = {"oldren_intro": 4.40, "oldren_die": 2.30}[base]
        extra = ol.chant("control", [(0, core.hz("Bb2")), (0.9, core.hz("Bb2"))], [(0, 0.0), (0.1, 1.0), (0.8, 0.9), (0.9, 0.0)], [(0, 0.5), (0.9, 0.5)]) * np.abs(x).max() * 0.5
        start = core.samples(at)
        x[start:start + len(extra)] += extra[:len(x) - start]
    hits = sfx_world.strikes(core.stereo(x))
    return bool(hits["Bb2"] or hits["Bb3"]) == bool(control), f"| {name} | " + " | ".join("、".join(f"{t:.1f}" for t in h) or "なし" for h in hits.values()) + " |"


def loud_row(name: str) -> tuple[float, float, str]:
    x = sf.read(sheet.SFX / f"{name}.wav")[0]
    return export.loudness(x), core.to_db(np.abs(x).max()), name


def extra() -> tuple[bool, str]:
    sounds = json.loads(sheet.SOUNDS.read_text(encoding="utf-8"))["sounds"]
    files = {f: v.get("volume", 0) for v in sounds.values() for f in v["files"]}
    with ProcessPoolExecutor(min(3, export.WORKERS)) as pool:
        shapes, clash = list(pool.map(shape_row, TELLS)), list(pool.map(clash_row, ["izel_ground_voice", "oldren_wide_voice"]))
        songs = list(pool.map(song_row, ["oldren_intro", "oldren_die", "oldren_phase", "oldren_toll", "toll_slam", "izel_intro", "izel_die", "salt_ring", *ol_controls()]))
        tunes = list(pool.map(tune_row, [("oldren_intro", 2.0, 0.92, 0.46, 0.97), ("oldren_die", 1.0, 0.50, 0.27, 0.45)]))
        ranks = sorted(((lufs + files[n], peak + files[n], n) for lufs, peak, n in pool.map(loud_row, files, chunksize=20)), reverse=True)
    lines = ["# 声の形・4 音目・大きさの実測（tools/audio/sfx_saint_king.py が書く）", "",
             "| 声 | 山に着く 秒 | 切れ目で数えた声の数 | 鳴り終わり 秒 | いちばん早い判定 秒 | 声の高さ 始め → 終わり Hz | 300〜700 Hz % |", "|---|---|---|---|---|---|---|", *[r[1] for r in shapes], "",
             "防げない合図との重なり（300〜700 Hz の大きさ dB。差 8 以上が合格）", "", "| 声 | 合図 | 声 | 差 |", "|---|---|---|---|", *[r[1] for r in clash], "",
             "打った（歌った）時刻 秒。B♭ が無いのが正しい。D の鐘は F3 を倍音に持つ。", "",
             "| 歌 | 1 音目 | 2 音目 | 3 音目 | 歌が止まる 秒 |", "|---|---|---|---|---|", *[x[1] for x in tunes], "",
             "| 音 | D3 | F3 | E♭3 | B♭2（4 音目） | B♭3 |", "|---|---|---|---|---|---|", *[r[1] for r in songs], "",
             f"大きさの順（全 {len(ranks)} 本。sounds.json の volume を足した値）", "", "| 順 | 音 | LUFS | 山 dBFS |", "|---|---|---|---|",
             *[f"| {i + 1} | {n} | {a:.1f} | {b:.1f} |" for i, (a, b, n) in enumerate(ranks[:8])]]
    good = all(r[0] for r in shapes + clash + songs + tunes) and ranks[0][2] == "oldren_toll"
    return good, "\n".join(lines)


def ol_controls() -> list[str]:
    return ["oldren_intro+4音目（対照）", "oldren_die+4音目（対照）"]


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    only = [x for x in sys.argv[1:] if x != "--measure"]
    code = 0 if "--measure" in sys.argv else sheet.run("AUD-6b", RECIPES, OUT, SAMPLE, PICTURES, only)
    if not only:
        fine, report = extra()
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / "shapes.md").write_text(report, encoding="utf-8", newline="\n")
        print(report, "合格" if fine else "不合格", sep="\n\n")
        code = code or (0 if fine else 1)
    raise SystemExit(code)
