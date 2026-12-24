"""世界の物と画面の効果音 43 ID・57 本（audio.md 4.3・4.6、行 AUD-4b）。

    .venv/Scripts/python.exe tools/audio/sfx_world.py            … 全部
    .venv/Scripts/python.exe tools/audio/sfx_world.py rest_bell  … 名指しした ID だけ（作業中）
    .venv/Scripts/python.exe tools/audio/sfx_world.py --measure  … 作らずに鐘と連打だけ測る

assets/audio/sfx/ と data/sounds.json を書き、実測の表・図・試聴用の 1 本を docs/screenshots/aud4b/ に置く。
作り方は sfx_bells.py（鐘と残響）・sfx_doors.py（扉と仕掛け）・sfx_screen.py（画面）。
鐘の高さ・減衰・4 音目が無いことの実測は bells.md、選ぶ音の連打は repeat.md。
"""

from __future__ import annotations

import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import soundfile as sf

sys.path.insert(0, str(Path(__file__).parent))
import sfx_bells as be  # noqa: E402
import sfx_doors as do  # noqa: E402
import sfx_screen as sc  # noqa: E402
from kos import core, export, measure, sheet  # noqa: E402
from kos.sheet import Recipe  # noqa: E402

OUT = sheet.ROOT / "docs/screenshots/aud4b"

# [曲 dB, 続く秒, 戻す秒, 環境音 dB]（audio.md 5.3・6.6）
REST = {"duck": [-10, 0.8, 4.0, -8]}
RECIPES: dict[str, Recipe] = {
    "rest_bell": Recipe(be.rest_bell, 1.6, press=1.0, extra=REST), "rest_bell_first": Recipe(be.rest_bell_first, 2.0, press=1.5, extra=REST),
    "rest_hum": Recipe(be.rest_hum, extra={"volume": -5}),
    "toll_a": Recipe(be.toll_a, 4.0, press=6.0, extra={"duck": [-60, 10, 4, -12]}), "toll_b": Recipe(be.toll_b, 3.0, press=3.0, extra={"duck": [-60, 10, 4, -12]}),
    "toll_c": Recipe(be.toll_c, 2.5, press=3.0, extra={"duck": [-60, 13, 4, -12]}),
    "pickup": Recipe(be.pickup, 0.15, 0.0), "echo_drop": Recipe(be.echo_drop, 0.2), "echo_pool": Recipe(be.echo_pool),
    "echo_recover": Recipe(be.echo_recover, 0.6), "travel": Recipe(be.travel, 0.5),
    "door_wood": Recipe(do.door_wood, 0.15, press=7), "door_stone": Recipe(do.door_stone, 0.5), "door_locked": Recipe(do.door_locked),
    "lever": Recipe(do.lever, 0.1), "gate_water": Recipe(do.gate_water, 0.5, extra={"volume": -8}), "gate_great": Recipe(do.gate_great, 0.7),
    "wall_hint": Recipe(do.wall_hint, 0.4, 0.0), "wall_dull": Recipe(do.wall_dull), "wall_break": Recipe(do.wall_break, 0.4),
    "barrel_break": Recipe(do.barrel_break, 0.1), "fog_pass": Recipe(be.fog_pass, 0.4), "boss_down": Recipe(be.boss_down, 1.6, press=1.0),
    "fall_death": Recipe(be.fall_death, 0.12), "lift_move": Recipe(do.lift_move), "lift_stop": Recipe(do.lift_stop, 0.15),
    "ui_move": Recipe(sc.ui_move, 0.03, 0.0), "ui_accept": Recipe(sc.ui_accept, 0.25, 0.0), "ui_cancel": Recipe(sc.ui_cancel, 0.05, 0.0),
    "ui_tab": Recipe(sc.ui_tab, 0.03, 0.0), "ui_slide": Recipe(sc.ui_slide, 0.03, 0.0), "ui_denied": Recipe(sc.ui_denied, 0.08, 0.0),
    "ui_open": Recipe(sc.ui_open, 0.12), "ui_close": Recipe(sc.ui_close, 0.10),
    "ui_text": Recipe(sc.ui_text, 0.02, 0.0, extra={"volume": -6}),  # 表の −30 は検査の下限より小さいので、volume で下げる
    "ui_level_up": Recipe(sc.ui_level_up, 0.6), "ui_trade": Recipe(sc.ui_trade, 0.15, 0.0), "ui_forge": Recipe(sc.ui_forge, 0.6),
    "ui_item": Recipe(sc.ui_item, 0.4), "ui_banner": Recipe(sc.ui_banner, 1.2, press=1.0), "ui_death": Recipe(sc.ui_death, 0.8, press=2.0),
    "ui_art_ready": Recipe(sc.ui_art_ready, 0.2), "ui_no_stamina": Recipe(sc.ui_no_stamina, 0.04, 0.0),
}
SAMPLE = ["rest_bell_first", "rest_bell", "rest_hum", "toll_a", "toll_b", "toll_c", "travel", "pickup", "echo_drop", "echo_pool", "echo_recover",
          "fall_death", "ui_death", "door_wood", "door_locked", "lever", "door_stone", "gate_water", "gate_great", "wall_hint", "wall_dull", "wall_break",
          "barrel_break", "lift_move", "lift_stop", "fog_pass", "boss_down", *[k for k in RECIPES if k.startswith("ui_") and k != "ui_death"]]
PICTURES = {
    "rest": ["rest_bell", "rest_bell_first", "rest_hum", "travel"], "tolls": ["toll_a", "toll_b", "toll_c", "boss_down"],
    "echo": ["echo_drop", "echo_pool", "echo_recover", "pickup_a", "fall_death", "fog_pass"],
    "doors": ["door_wood_a", "door_stone", "door_locked", "lever", "gate_water", "gate_great"],
    "breaks": ["wall_hint_a", "wall_dull_a", "wall_break", "barrel_break_a", "lift_move", "lift_stop"],
    "ui_small": ["ui_move_a", "ui_accept", "ui_cancel", "ui_tab_a", "ui_slide_a", "ui_denied", "ui_open", "ui_close"],
    "ui_large": ["ui_level_up", "ui_trade_a", "ui_forge", "ui_item", "ui_banner", "ui_death", "ui_art_ready", "ui_no_stamina_a"],
}


def load(name: str) -> np.ndarray:
    return core.stereo(sf.read(sheet.SFX / f"{name}.wav")[0])


NOTES = ("D3", "F3", "Eb3", "Bb2", "Bb3")


def strikes(x: np.ndarray) -> dict[str, list[float]]:
    """高さごとの、打った時刻。前の 0.8 秒と後の 0.8 秒を比べ、後だけにはっきりした高さの山が立った所。

    山 = その高さ ±1.5 Hz が、両隣（±5〜7 Hz）より 8 dB 以上高く、4 音の中の最大から 26 dB 以内。A2 と B♭2 の差は 6.5 Hz。
    """
    size, hop = core.samples(0.8), core.samples(0.1)
    y = np.pad(x.mean(axis=1), (size, size))
    frames = np.lib.stride_tricks.sliding_window_view(y, size)[::hop] * np.hanning(size)
    t = np.arange(size) / core.SR

    def level(freq: float) -> np.ndarray:
        return 20 * np.log10(np.abs(frames @ np.exp(-2j * np.pi * freq * t)) + 1e-6)
    peak = {n: np.max([level(core.hz(n) + d) for d in (-1.5, 0.0, 1.5)], axis=0) for n in NOTES}
    side = {n: np.max([level(core.hz(n) + d) for d in (-7.0, -5.0, 5.0, 7.0)], axis=0) for n in NOTES}
    top, found = max(v.max() for v in peak.values()), {}
    for n in NOTES:
        rise = peak[n][8:] - peak[n][:-8]  # i 番の後の窓は、i × 0.1 秒から始まる
        after, beside = peak[n][8:], side[n][8:]
        found[n] = [i * 0.1 for i in range(len(rise)) if rise[i] > 6.0 and after[i] > top - 26 and after[i] > beside[i] + 8.0
                    and rise[i] >= rise[max(i - 8, 0):i + 9].max()]
    return found


def bell_row(job: tuple[str, str]) -> tuple[bool, str]:
    """高さは打音（nominal の半分）、減衰は 60 dB 下がる秒。"""
    name, note = job
    x, base, size = load(name), core.hz(note), 1 << 20
    begin = x[core.samples(0.08):core.samples(2.2)].mean(axis=1)
    spec = np.abs(np.fft.rfft(begin * np.hanning(len(begin)), size))
    freq = np.fft.rfftfreq(size, 1 / core.SR)
    near = (freq > base * 2 * 0.97) & (freq < base * 2 * 1.03)
    heard = float(freq[near][spec[near].argmax()] / 2)
    cents = 1200 * np.log2(heard / base)
    rings = "／".join(f"{measure.ring_time(x, base * r):.1f}" for r in (0.5, 0.996, 2.0))
    env = np.convolve(np.abs(x).max(axis=1), np.ones(220) / 220, "same")
    rise = (np.argmax(env > env.max() * 0.9) - np.argmax(env > env.max() * 0.1)) / core.SR * 1000
    fall = "／".join(f"{core.to_db(np.sqrt((x[core.samples(a):core.samples(a + 0.4)] ** 2).mean()) / np.sqrt((x[:core.samples(0.4)] ** 2).mean())):.0f}" for a in (1.0, 2.0, 3.0) if a + 0.4 < len(x) / core.SR)
    return abs(cents) <= 10, f"| {name} | {note} {base:.1f} | {heard:.1f} | {cents:+.0f} | {rings} | {rise:.0f} | {measure.centroid(x, 0.0, 0.3):.0f} | {fall} |"


def strike_row(name: str) -> tuple[bool, str]:
    """対照は、toll_c の 12.0 秒に 4 音目をわざと足した音。これが見つからなければ、検査の方が壊れている。"""
    x = load(name.split("+")[0])
    if "+" in name:
        extra = core.stereo(be.toll("Bb2", (), 0.0, 2.0).data) * 0.25
        x[core.samples(12.0):core.samples(12.0) + len(extra)] += extra[:len(x) - core.samples(12.0)]
    hits = strikes(x)
    good = bool(hits["Bb2"]) == ("+" in name)
    return good, f"| {name} | " + " | ".join("、".join(f"{t:.1f}" for t in h) or "なし" for h in hits.values()) + " |"


def bells() -> tuple[bool, str]:
    tuned = [("rest_bell", "A3"), ("rest_bell_first", "A3"), ("toll_a", "D3"), ("toll_b", "F3"), ("toll_c", "Eb3"), ("boss_down", "D3"), ("ui_death", "D3"), ("parry", "D4")]
    with ProcessPoolExecutor(8) as pool:
        first = pool.map(bell_row, tuned)
        second = pool.map(strike_row, ["toll_a", "toll_b", "toll_c", "gate_great", "boss_down", "rest_bell", "rest_bell_first", "toll_c+4音目（対照）"])
        first, second = list(first), list(second)
    lines = ["# 鐘の実測（tools/audio/sfx_world.py が書く）", "",
             "| 音 | 決まり Hz | 聞こえる高さ Hz | ずれ セント | 減衰 hum／prime／nominal 秒 | 立ち上がり ms | 明るさ 0〜0.3 秒 Hz | 始めと比べた 1／2／3 秒後 dB |", "|---|---|---|---|---|---|---|---|",
             *[r[1] for r in first], "", "打った時刻（秒）。D の鐘は F3 を、E♭ の鐘は B♭3 を倍音に持つので、同じ時刻に出るのは設計どおり（audio.md 1.2）。", "",
             "| 音 | D3 | F3 | E♭3 | B♭2（4 音目） | B♭3 |", "|---|---|---|---|---|---|", *[r[1] for r in second]]
    return all(r[0] for r in first + second), "\n".join(lines)


def repeat() -> str:
    """選ぶ音を 1 秒に 10 回、2 秒間。直前と違う変化を選ぶので、2 つが交互に鳴る。"""
    page = core.Canvas(2.2)
    for i in range(20):
        page.add(load("ui_move_" + "ab"[i % 2]), i * 0.1)
    export.write_wav(OUT / "ui_move_10.wav", page.data)
    rows = [("ui_move を 1 秒に 10 回", page.data), ("ui_move 1 回", load("ui_move_a")), ("ui_accept 1 回", load("ui_accept"))]
    text = ["# 選ぶ音の連打", "", "| 音 | 大きさ LUFS | 山 dBFS |", "|---|---|---|"]
    return "\n".join(text + [f"| {n} | {export.loudness(x):.1f} | {core.to_db(np.abs(x).max()):.1f} |" for n, x in rows])


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    only = [x for x in sys.argv[1:] if x != "--measure"]
    code = 0 if "--measure" in sys.argv else sheet.run("AUD-4b", RECIPES, OUT, SAMPLE, PICTURES, only)
    if not only:
        good, text = bells()
        (OUT / "bells.md").write_text(text, encoding="utf-8")
        (OUT / "repeat.md").write_text(repeat(), encoding="utf-8")
        print(text, repeat(), sep="\n\n")
        code = code or (0 if good else 1)
    raise SystemExit(code)
