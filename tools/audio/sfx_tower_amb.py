"""大鐘楼の足りない環境音（POL-1b）: 王女の寝所（D-l）の遠い海 `amb_sea_far` と、外壁・窓（D-d・D-h・D-k）の風の吹き抜け `amb_wind_gust`。

    .venv/Scripts/python.exe tools/audio/sfx_tower_amb.py

3D の SoundSpot で鳴らすモノラル WAV（assets/audio/sfx/）。ID が `amb_` で始まるので、
SfxPlayer が Ambience バスへ送り、環境音の音量・戦いの合図の下げ（duck）・距離減衰に従う。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from kos import core, export, players, space, tune  # noqa: E402

ROOT = tune.ROOT
SFX = ROOT / "assets/audio/sfx"
SOUNDS_JSON = ROOT / "data/sounds.json"


def make_sea_far(take: int) -> np.ndarray:
    """王女の寝所の窓から届く遠い波。砕けの鋭い高域を落とし、うねりと引き波の重さだけを残す。"""
    sec = 6.2
    n = core.samples(sec)
    gen = core.rng(f"寝所の海{take}")
    size = (0.72, 0.58, 0.84)[take]
    wave, crest = players.surf(f"寝所の波{take}", size, 0.0)
    page = core.Canvas(sec)
    page.add(wave, max(0.2, 2.4 - crest + gen.uniform(-0.25, 0.25)), 0.0, 0.0)
    swell = players.swell_bed(f"寝所の沖{take}", sec) * core.gain(-3.0)
    mono = (page.data + swell).mean(axis=1)
    # 窓越しなので高域を落とし、戦いの合図（3〜5 kHz）と重ならないようにする
    mono = core.band(mono, 55.0, 950.0, 2)
    wet = space.reverb(mono, "small", -11.0).mean(axis=1)[:n]
    env = core.swell(sec, 1.1, 1.8)
    out = core.fade_edges(wet * env, 0.25, 0.45)
    return export.level_peak(out, -19.0)


def make_wind_gust(take: int) -> np.ndarray:
    """外壁と開いた窓を抜ける突風。太い押しと石の縁の低い鳴り。合図の帯（300〜700 Hz、3〜5 kHz）は控えめにする。"""
    sec = 4.6
    n = core.samples(sec)
    gen = core.rng(f"塔の突風単発{take}")
    rise, fall = ((1.1, 1.9), (0.85, 2.1), (1.35, 1.75))[take]
    env = core.swell(sec, rise, fall)
    # 太い低中域と石の縁の細い風切り（300〜700 Hz は抑えて合図を邪魔しない）
    low = core.band(gen.standard_normal(n), 75.0, 260.0, 2)
    mid = core.band(gen.standard_normal(n), 720.0, 1450.0, 2)
    # 石の窓枠の低い鳴り（165〜235 Hz）
    center = (175.0, 212.0, 192.0)[take]
    bend = 0.22 * env
    phase = 2.0 * np.pi * np.cumsum(center * (2.0 ** bend)) / core.SR
    slow = core.band(gen.standard_normal(n), 0.8, 12.0, 1)
    slow = slow / (slow.std() + 1e-9)
    howl = slow * np.sin(phase) * (env ** 1.6)
    mix = (
        low / (low.std() + 1e-9) * core.gain(0.0)
        + mid / (mid.std() + 1e-9) * core.gain(-10.0)
        + howl * core.gain(-7.0)
    ) * env
    wet = space.reverb(mix, "tower", -10.0).mean(axis=1)[:n]
    out = core.fade_edges(wet, 0.20, 0.35)
    return export.level_peak(out, -18.0)


def update_sounds_json() -> None:
    data = json.loads(SOUNDS_JSON.read_text(encoding="utf-8"))
    sounds = data["sounds"]
    sounds["amb_sea_far"] = {
        "files": ["amb_sea_far_a", "amb_sea_far_b", "amb_sea_far_c"],
        "reach": "near",
        "max": 1,
        "priority": 1,
        "pitch": 0.03,
    }
    sounds["amb_wind_gust"] = {
        "files": ["amb_wind_gust_a", "amb_wind_gust_b", "amb_wind_gust_c"],
        "reach": "mid",
        "max": 2,
        "priority": 1,
        "pitch": 0.04,
    }
    lines = ['{', f'  "format": {data["format"]},', '  "sounds": {']
    items = list(sounds.items())
    for idx, (k, v) in enumerate(items):
        comma = "," if idx + 1 < len(items) else ""
        lines.append(f'    {json.dumps(k, ensure_ascii=False)}: {json.dumps(v, ensure_ascii=False)}{comma}')
    lines.append('  }')
    lines.append('}')
    SOUNDS_JSON.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


def main() -> int:
    SFX.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for idx, suffix in enumerate(("a", "b", "c")):
        p_sea = SFX / f"amb_sea_far_{suffix}.wav"
        export.write_wav(p_sea, make_sea_far(idx))
        written.append(p_sea)
        p_wind = SFX / f"amb_wind_gust_{suffix}.wav"
        export.write_wav(p_wind, make_wind_gust(idx))
        written.append(p_wind)

    update_sounds_json()

    good, text = export.check(written, "sfx", "--max-sfx-sec", "10", "--min-peak-db", "-30")
    print(text)
    for p in written:
        x = tune.measured(p)
        loud = export.loudness(x)
        peak = core.to_db(float(np.abs(x).max()) + 1e-12)
        print(f"  {p.name}: peak={peak:.1f} dBFS, LUFS={loud:.1f}")
    return 0 if good else 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
