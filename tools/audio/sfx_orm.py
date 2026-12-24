"""結末で大鐘オルムが鳴る 4 打 4 ID・4 本（audio.md 4.3、行 AUD-8）。4 音目が入っている効果音は、このゲームで orm_4 だけ。

    .venv/Scripts/python.exe tools/audio/sfx_orm.py            … 4 本を作り、sounds.json・検査・実測・図
    .venv/Scripts/python.exe tools/audio/sfx_orm.py --measure  … 高さ・低い帯域・小さなスピーカーの表だけ

曲 ending_knell の 4 打も、ここの strike() が作る（同じ鐘、同じ打ち方）。どちらか一方だけを鳴らす。
"""

from __future__ import annotations

import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path

import numpy as np
import soundfile as sf

sys.path.insert(0, str(Path(__file__).parent))
from kos import bell, core, export, foley as fo, hall, measure, sheet  # noqa: E402
from kos.sheet import Recipe  # noqa: E402

OUT = sheet.ROOT / "docs/screenshots/aud8"
TIMES = (0.0, 4.8, 9.6, 16.8)  # 打つ秒（audio.md 2.3）
FORCE = (0.96, 0.90, 0.92, 0.92)  # 4 打目は強く打たない。長く残ることで大きく聞こえる
TRIM = (1.0, 0.0, 0.0, 1.0)  # 聞こえる大きさをそろえる dB
LIFE = (22.0, 22.0, 20.0, 32.0)  # いちばん低い音が消えるまでの秒。4 打目だけ長い
# 撞き座ごとの直し: 胴の D2（どこを打っても鳴る）の大きさ、倍音の大きさ dB
# F・E♭ は、低い倍音（87・78 Hz）が胴の D2（73 Hz）とぶつかって震えるので引く。
# B♭ は、短 3 度の倍音（D♭）を引き、長 3 度（D）を立てる。3 つ目までの暗さが、ここで明るく裏返る
SEATS = (
    ("D3", -11.0, {"hum": -4.0, "prime": -1.0}),
    ("F3", -9.0, {"hum": -11.0, "prime": 0.0, "tierce": -4.0}),
    ("Eb3", -9.0, {"hum": -16.0, "prime": 0.0, "tierce": -4.0}),
    ("Bb2", -8.0, {"hum": -6.0, "prime": 1.0, "tierce": -17.0, "deciem": 6.0, "undeciem": -14.0, "octave2": 1.0}),
)
WET = -7.0
ANSWER = (("D3", -13.0, 9.0), ("F3", -15.0, 8.0), ("Bb3", -21.0, 6.0), ("D4", -20.0, 5.0), ("F4", -25.0, 4.0))  # 高さ、大きさ dB、消える秒


def answer(seconds: float) -> np.ndarray:
    """4 打目に、先に打った撞き座が打たれずに鳴り返す。1.4 秒かけてふくらみ、変ロ長調の和音になる。"""
    gen, n = core.rng("orm:answer"), core.samples(seconds)
    t, out = np.arange(n) / core.SR, np.zeros((n, 2))
    for note, db, ring in ANSWER:
        freq, beat, first = core.hz(note), gen.uniform(0.18, 0.32), gen.uniform(0, 6.28)
        env = (1 - np.exp(-(t / 1.4) ** 1.8)) * np.exp(-6.908 * np.maximum(t - 1.5, 0) / (ring * 2.4)) * core.gain(db)
        for side in (0, 1):
            out[:, side] += env * (np.sin(2 * np.pi * freq * t + first + side * 0.6) + 0.35 * np.sin(2 * np.pi * (freq + beat) * t + first + side * 1.4))
    return out


def strike(index: int, seconds: float) -> np.ndarray:
    """index 番目（0〜3）の 1 打。0.0 秒 = 撞木が当たる瞬間。塔の響きを含む。"""
    note, drone, levels = SEATS[index]
    seat = replace(bell.great(note), drone=(core.hz("D2"), drone), levels=levels, ring=LIFE[index], bright=-1.0, metal=-12.0, thud=-5.0)
    x = bell.ring(seat, seconds, FORCE[index], take="ending")
    if index == 3:
        x += answer(seconds)
    return hall.reverb(x, "orm", 5.0, WET, bright=1500.0, delay=0.05) * core.gain(TRIM[index])


def build(index: int):
    def one(_take: int, seconds: float) -> fo.Stack:
        stack = fo.Stack(seconds, stereo=True)
        x = strike(index, seconds)
        stack.data += x
        stack.layers.append(("大鐘", x))
        return stack
    return one


ONE, TWO, THREE, FOUR = (build(i) for i in range(4))


def first(take: int, seconds: float) -> fo.Stack: return ONE(take, seconds)
def second(take: int, seconds: float) -> fo.Stack: return TWO(take, seconds)
def third(take: int, seconds: float) -> fo.Stack: return THREE(take, seconds)
def fourth(take: int, seconds: float) -> fo.Stack: return FOUR(take, seconds)


RECIPES = {name: Recipe(make, tail, press=0.0) for name, make, tail in
           (("orm_1", first, 3.0), ("orm_2", second, 3.0), ("orm_3", third, 3.0), ("orm_4", fourth, 5.0))}


# ── 実測 ────────────────────────────────────────────
def heard(x: np.ndarray, base: float) -> float:
    """打音 = nominal の半分。決まりとのずれをセントで返す。"""
    size = 1 << 20
    piece = x[core.samples(0.08):core.samples(2.2)].mean(axis=1)
    spec = np.abs(np.fft.rfft(piece * np.hanning(len(piece)), size))
    freq = np.fft.rfftfreq(size, 1 / core.SR)
    near = (freq > base * 1.6) & (freq < base * 2.4)
    return float(1200 * np.log2(freq[near][spec[near].argmax()] / 2 / base))


def row(index: int) -> tuple[bool, str]:
    x = core.stereo(sf.read(sheet.SFX / f"orm_{index + 1}.wav")[0])
    base = core.hz(SEATS[index][0])
    small = core.band(x, 200, None, 4)  # 小さなスピーカー: 200 Hz より下が出ない
    head = x[:core.samples(4.8)].mean(axis=1)
    power, freq = np.abs(np.fft.rfft(head)) ** 2, np.fft.rfftfreq(len(head), 1 / core.SR)
    total = power.sum()

    def zone(low: float, high: float) -> float:
        return 10 * np.log10(power[(freq >= low) & (freq < high)].sum() / total + 1e-12)
    top = [f for f, _db in sorted(measure.peaks(small, 0.08, 2.0), key=lambda p: -p[1])[:3]]
    cents, thin = heard(x, base), heard(small, base)
    rings = "／".join(f"{measure.ring_time(x, f):.1f}" for f in (core.hz("D2"), base * 0.996, base * 2))
    env = np.abs(x).max(axis=1)
    good = abs(cents) <= 10 and abs(thin) <= 10
    return good, (f"| `orm_{index + 1}` | {SEATS[index][0].replace('b', '♭')} {base:.1f} | {cents:+.0f} | {zone(66, 82):.1f} | {zone(40, 100):.1f} | {zone(200, 1000):.1f} | "
                  f"{thin:+.0f} | {'・'.join(f'{f / base:.2f}' for f in top)} | {export.loudness(small) - export.loudness(x):+.1f} | {rings} | "
                  f"{env.argmax() / core.SR * 1000:.0f} | {np.argmax(env > env.max() * 0.25) / core.SR * 1000:.1f} | {core.to_db(env.max()):.1f} | {export.loudness(x):.1f} |")


def table() -> tuple[bool, str]:
    with ProcessPoolExecutor(min(3, export.WORKERS)) as pool:
        rows = list(pool.map(row, range(4)))
    return all(r[0] for r in rows), "\n".join([
        "# 大鐘 4 打の実測（tools/audio/sfx_orm.py が書く）", "", "小さなスピーカー = 200 Hz より下を 24 dB/オクターブで切った音。帯域は、打ってから 4.8 秒の全体との差 dB。", "",
        "| 音 | 決まり Hz | 高さのずれ セント | 胴の D2（66〜82 Hz） | 40〜100 Hz | 200〜1000 Hz | 小さなスピーカーでの高さのずれ セント | そこで強い倍音（基音との比） | そこでの大きさの減り LU | 減衰 D2／基音／2 倍音 秒 | 山の時刻 ms | 山の 1/4 に着く ms | 山 dBFS | LUFS |",
        "|" + "---|" * 14, *(r[1] for r in rows), ""])


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    code = 0 if "--measure" in sys.argv else sheet.run("AUD-8", RECIPES, OUT, list(RECIPES), {"orm": list(RECIPES)})
    fine, text = table()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "orm.md").write_text(text, encoding="utf-8", newline="\n")
    print(text, "合格" if fine else "不合格")
    raise SystemExit(code or (0 if fine else 1))
