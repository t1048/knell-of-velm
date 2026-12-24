"""槍兵・灯持ち・鐘割りと火、王の剣の波（audio.md 4.2・4.4、行 AUD-6）。

    .venv/Scripts/python.exe tools/audio/sfx_deep.py               … 全部
    .venv/Scripts/python.exe tools/audio/sfx_deep.py bearer_windup … 名指しした ID だけ（作業中）
    .venv/Scripts/python.exe tools/audio/sfx_deep.py --measure     … 割れ鐘の高さと、輪の継ぎ目だけ測る

assets/audio/sfx/ と data/sounds.json を書き、実測の表・図・試聴用の 1 本を docs/screenshots/aud6/ に置く。
灯持ちと火は sfx_bearer.py、鐘割りと大型は sfx_breaker.py。槍兵は塩の結晶だけで鳴り、声も息も無い。
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import soundfile as sf

sys.path.insert(0, str(Path(__file__).parent))
import sfx_bearer as sb  # noqa: E402
import sfx_body  # noqa: E402
import sfx_breaker as sk  # noqa: E402
import sfx_world  # noqa: E402
from kos import bell, core, foley as fo, measure, sheet  # noqa: E402
from kos.sheet import Recipe  # noqa: E402
from sfx_bells import mono  # noqa: E402
from sfx_foes import shaped  # noqa: E402

OUT = sheet.ROOT / "docs/screenshots/aud6"


# ── 槍兵。塩の結晶のきしみ。3〜5 kHz は受け流しの合図の場所なので、中心をその下に置く ─────────────────
def salt(name: str, rate: float, bend: float, force: fo.Points, size: float = 1.0, sharp: float = 0.05) -> np.ndarray:
    """結晶がこすれるきしみ。rate が低いと粒が 1 つずつ聞こえ、高いとガラスを擦る鳴りになる。"""
    x = fo.creak("salt:" + name, force[-1][0], rate, (1540 * size, 2230 * size, 2950 * size), 0.28, bend, sharp)
    return shaped(core.band(x, 900, 6500, 1), force)


def crust(name: str, pitch: float = 1.0) -> np.ndarray:
    """塩を踏み砕く 1 歩。"""
    x = fo.snap("crust:" + name, 980 * pitch, 0.12, 14)
    grit = fo.crumble("crust:" + name, 0.12, 26, 1500, 5200, 0.2, 1.4)
    low = fo.thump("crust:" + name, 118 * pitch, 0.024, 1.4, 1.2, 1.5)[:len(x)]
    return fo.unit(x[:len(grit)] * 0.7 + grit[:len(x)] * 0.8 + np.pad(low, (0, len(x) - len(low)))[:len(grit)])


def lancer_idle(take: int, sec: float) -> fo.Stack:
    k, second = ((1.0, 0.95), (0.9, 1.15), (1.09, 0.75))[take]
    s = fo.Stack(sec)
    s.add("きしみ", salt(f"li{take}", 15, 1.5, [(0, 0.2), (0.3, 1.0), (0.6, 0.0)], k), 0.08, 0)
    s.add("きしみ", salt(f"li_b{take}", 24, 0.6, [(0, 0.8), (0.15, 1.0), (0.45, 0.0)], 0.9 * k), second, -4)
    s.add("粒", fo.crumble(f"li{take}", 1.5, 13, 1800, 5000, 0.6, 1.3), 0.2, -9)
    return s


def lancer_alert(take: int, sec: float) -> fo.Stack:
    k = (1.0, 0.9)[take]
    s = fo.Stack(sec)
    s.add("割れ", fo.snap(f"la{take}", 1250 * k), 0.0, -5)
    # 鳴る高さを 3 段で受け渡し、下から上へ滑らせる
    for i, (size, force) in enumerate(((0.72, [(0, 0.2), (0.15, 0.6), (0.38, 0.0)]), (0.90, [(0, 0.0), (0.15, 0.1), (0.38, 0.9), (0.60, 0.0)]),
                                       (1.12, [(0, 0.0), (0.36, 0.1), (0.62, 1.0), (0.78, 0.0)]))):
        s.add("擦れ", salt(f"la{take}{i}", 90 + 45 * i, 1.4, force, size * k, 0.045), 0.04, -3 + 1.5 * i)
    s.add("擦れ", fo.scrape(f"la{take}", 0.72, 1100 * k, 2100 * k, 1.5, 0.8), 0.06, -6)
    s.add("粒", fo.crumble(f"la{take}", 0.4, 14, 2000, 5200, 0.3), 0.56, -11)
    return s


def lancer_windup(take: int, sec: float) -> fo.Stack:
    """粒が詰まって締まり、0.52 秒で止まる（いちばん早い判定が 0.60 秒）。"""
    k = (1.0, 0.9, 1.1)[take]
    s = fo.Stack(sec)
    s.add("締まる", salt(f"lw{take}", 22, 5.0, [(0, 0.5), (0.15, 0.7), (0.45, 1.0), (0.52, 0.0)], k), 0.0, 0)
    s.add("粒", fo.crumble(f"lw{take}", 0.44, 34, 1300, 4300, 0.6, 1.6)[::-1], 0.04, -4)
    s.add("体", fo.creak(f"lw{take}", 0.46, 17, (420 * k, 830 * k), 0.25, 2.4, 0.16) * core.swell(0.46, 0.08, 0.10), 0.0, -7)
    s.add("止まる", fo.snap(f"lw{take}", 1500 * k, 0.12, 5), 0.50, -11)
    return s


def lancer_hurt(take: int, sec: float) -> fo.Stack:
    k = (1.0, 0.87, 1.13)[take]
    s = fo.Stack(sec)
    s.add("ひび", fo.snap(f"lh{take}", 1150 * k, 0.18, 12), 0.0, 0)
    s.add("鳴り", salt(f"lh{take}", 130, 0.5, [(0, 1.0), (0.10, 0.6), (0.26, 0.0)], k, 0.04), 0.012, -3)
    s.add("粒", fo.crumble(f"lh{take}", 0.4, 18, 1900, 5400, 0.25), 0.03, -8)
    return s


def lancer_die(take: int, sec: float) -> fo.Stack:
    """ひびが 3 度走り、0.62 秒に崩れ、砂になって流れ終わる。"""
    k = (1.0, 0.9)[take]
    s = fo.Stack(sec)
    for i, (at, db) in enumerate(((0.0, -5), (0.24, -7), (0.43, -4))):
        s.add("ひび", fo.snap(f"ld{take}{i}", (1300 - 170 * i) * k, 0.18, 12), at, db)
    s.add("鳴り", salt(f"ld{take}", 60, 2.4, [(0, 0.3), (0.45, 1.0), (0.60, 0.0)], 0.9 * k), 0.02, -9)
    s.add("崩れ", fo.snap(f"ld_fall{take}", 620 * k, 0.24, 14), 0.62, 0)
    s.add("崩れ", fo.thump(f"ld{take}", 92 * k, 0.09, 1.6, 1.3, 1.7), 0.63, -2)
    s.add("板", fo.crumble(f"ld_slab{take}", 0.6, 30, 800, 2600, 0.25, 3.5), 0.64, -4)
    sand = sfx_body.grind(f"ld{take}", 1.25, 900 * k, 4200, 0.10)
    s.add("砂", shaped(sand, [(0, 0.6), (0.15, 1.0), (0.6, 0.45), (1.25, 0.0)]), 0.70, -7)
    s.add("砂", fo.crumble(f"ld_sand{take}", 1.2, 90, 1600, 5200, 0.35), 0.72, -7)
    return s


def lancer_charge(take: int, sec: float) -> fo.Stack:
    """判定は 0.03〜0.58 秒。5 歩が近づき、間も詰まる。突き終わりで風が切れ、砕けた塩が残る。"""
    s = fo.Stack(sec)
    for i, at in enumerate((0.0, 0.135, 0.26, 0.375, 0.48)):
        s.add("足", crust(f"lc{i}", 1.0 + 0.05 * (i % 2)), at, -6 + 1.5 * i)
    s.add("風", fo.whoosh("lc", [(0, 420), (0.45, 1700), (0.80, 700)], [(0, 0.2), (0.25, 0.5), (0.50, 1.0), (0.60, 0.4), (0.80, 0.0)], 0.38, 0.5), 0.0, -4)
    s.add("粒", fo.crumble("lc_end", 0.32, 30, 1500, 4800, 0.3, 1.4), 0.56, -8)
    return s


# ── 王の剣 ───────────────────────────────────────────
def royal_wave(take: int, sec: float) -> fo.Stack:
    """暗い F4 が刃から離れ、風が前へ走って遠のく。受け流しの F4 とは、金属音が無く、ゆっくり立つことで分ける。"""
    dark = bell.Bell("royal", "F4", ring=5.0, beat=1.1, bright=-6.0, metal=-30.0, thud=-14.0, rough=0.004, levels={"hum": 2.0, "prime": 1.0, "nominal": -2.0})
    s = fo.Stack(sec)
    s.add("鐘", mono(bell.ring(dark, sec, 0.8, "royal")) * (1.0 - np.exp(-core.time(sec) / 0.010)), 0.0, 0)
    s.add("押し", fo.thump("royal", 74, 0.09, 1.6, 1.0, 1.6), 0.0, -6)
    s.add("走る", fo.whoosh("royal", [(0, 340), (0.16, 1300), (1.05, 420)], [(0, 0.3), (0.10, 1.0), (0.35, 0.6), (1.05, 0.0)], 0.45, 0.6), 0.0, -2)
    return s


TELL, SWING = 0.02, 0.03  # 高さの揺らぎ。予備動作は小さく
STEP = {"press": 5.0, "pitch": 0.06}
RECIPES: dict[str, Recipe] = {
    "lancer_idle": Recipe(lancer_idle, 0.2, press=8), "lancer_alert": Recipe(lancer_alert, 0.1), "lancer_windup": Recipe(lancer_windup, pitch=TELL, press=6),
    "lancer_hurt": Recipe(lancer_hurt), "lancer_die": Recipe(lancer_die, 0.2), "lancer_charge": Recipe(lancer_charge, 0.1, press=5),
    "royal_wave": Recipe(royal_wave, 0.3),
    "bearer_idle": Recipe(sb.bearer_idle, 0.2, press=8), "bearer_alert": Recipe(sb.bearer_alert, 0.1), "bearer_windup": Recipe(sb.bearer_windup, pitch=TELL, press=6),
    "bearer_hurt": Recipe(sb.bearer_hurt), "bearer_die": Recipe(sb.bearer_die, 0.1), "step_robe": Recipe(sb.step_robe, loud=-36, **STEP),
    "swing_lantern": Recipe(sb.swing_lantern, pitch=SWING), "fire_throw": Recipe(sb.fire_throw, 0.1, SWING), "fire_fly": Recipe(sb.fire_fly),
    "fire_hit": Recipe(sb.fire_hit, 0.15), "fire_pour": Recipe(sb.fire_pour, 0.12), "fire_pool": Recipe(sb.fire_pool),
    "breaker_idle": Recipe(sk.breaker_idle, 0.2, press=6), "breaker_alert": Recipe(sk.breaker_alert, 0.2), "breaker_windup": Recipe(sk.breaker_windup, pitch=TELL, press=6),
    "breaker_hurt": Recipe(sk.breaker_hurt), "breaker_die": Recipe(sk.breaker_die, 0.15), "breaker_toll": Recipe(sk.breaker_toll, 0.4),
    "swing_giant": Recipe(sk.swing_giant, 0.1, SWING), "slam_ground": Recipe(sk.slam_ground, 0.2, SWING, press=4),
}
SAMPLE = ["bearer_windup", "fire_throw", "fire_pour", "swing_lantern", "fire_fly", "fire_hit", "fire_pool", "bearer_idle", "bearer_alert", "bearer_hurt", "bearer_die", "step_robe",
          "breaker_windup", "swing_giant", "slam_ground", "breaker_toll", "breaker_idle", "breaker_alert", "breaker_hurt", "breaker_die",
          "lancer_windup", "lancer_charge", "lancer_idle", "lancer_alert", "lancer_hurt", "lancer_die", "royal_wave"]
PICTURES = {
    "bearer": ["bearer_idle_a", "bearer_alert_a", "bearer_windup_a", "bearer_hurt_a", "bearer_die_a", "step_robe_a"],
    "fire": ["fire_throw_a", "fire_pour", "swing_lantern_a", "fire_fly", "fire_hit_a", "fire_pool"],
    "breaker": ["breaker_idle_a", "breaker_alert", "breaker_windup_a", "breaker_hurt_a", "breaker_die"],
    "giant": ["breaker_toll", "swing_giant_a", "slam_ground_a", "royal_wave"],
    "lancer": ["lancer_idle_a", "lancer_alert_a", "lancer_windup_a", "lancer_hurt_a", "lancer_die_a", "lancer_charge"],
}


# ── 実測 ────────────────────────────────────────────
def off_key(name: str) -> tuple[bool, list[str]]:
    """強い倍音 8 本が、4 音（どのオクターブでも）から何セント離れているか。打音（nominal の半分）も見る。"""
    x = sf.read(sheet.SFX / f"{name}.wav")[0]
    notes = {n: core.hz(n + "3") for n in ("D", "F", "Eb", "Bb")}

    def near(freq: float) -> tuple[str, float]:
        gaps = {n: (1200 * np.log2(freq / f) + 600) % 1200 - 600 for n, f in notes.items()}
        return min(gaps.items(), key=lambda g: abs(g[1]))
    found = [p for p in measure.peaks(x, 0.04, 0.7, -30.0) if 70 < p[0] < 1500]
    heard = [max((p for p in found if abs(p[0] / (2 * base) - 1) < 0.02), key=lambda p: p[1], default=(0.0, -99.0)) for base in (core.hz("E3"), sk.SOUR)]
    lines, good = ["| 何 | Hz | 強さ dB | いちばん近い 4 音 | 離れ セント |", "|---|---|---|---|---|"], True
    for title, (freq, db) in zip(("打音 1（E3）", "打音 2（ずれた F3）"), heard):
        if not freq:
            return False, [*lines, f"| {title} | 見つからない | | | |"]
        note, gap = near(freq / 2)
        good &= abs(gap) >= 35
        lines.append(f"| {title} | {freq / 2:.1f} | {db:.0f} | {note} | {gap:+.0f} |")
    for freq, db in sorted(found, key=lambda p: -p[1])[:8]:
        note, gap = near(freq)
        good &= db < -15 or abs(gap) >= 35
        lines.append(f"| 倍音 | {freq:.1f} | {db:.0f} | {note} | {gap:+.0f} |")
    return good, lines


def seam(name: str) -> tuple[bool, str]:
    """継ぎ目の段差（ふだんの隣どうしの差の 99.9% 点と比べる）と、継ぎ目の前後 50 ミリ秒の大きさの差が、輪の中のほかの所と比べて何番目か。"""
    x = sf.read(sheet.SFX / f"{name}.wav")[0]
    jump = abs(x[0] - x[-1]) / np.quantile(np.abs(np.diff(x)), 0.999)
    hop = core.samples(0.05)
    level = np.array([core.to_db(np.sqrt((x[i:i + hop] ** 2).mean())) for i in range(0, len(x) - hop + 1, hop)])
    steps = np.abs(np.diff(level))
    here = abs(level[0] - level[-1])
    good = jump <= 1.0 and here <= np.quantile(steps, 0.95)
    return good, f"| {name} | {len(x) / core.SR:.3f} | {jump:.2f} | {here:.1f} | {np.median(steps):.1f}／{np.quantile(steps, 0.95):.1f} |"


def extra() -> tuple[bool, str]:
    good, lines = off_key("breaker_toll")
    text = ["# 割れ鐘の高さと、輪の継ぎ目（tools/audio/sfx_deep.py が書く）", "", "合格: 打音 2 つと、−15 dB より強い倍音が、4 音のどれからも 35 セント以上離れる。", "", *lines, "",
            "4 音目（B♭2）が打たれた時刻。無いのが正しい。", ""]
    for name in ("breaker_toll", "breaker_alert", "breaker_die", "royal_wave"):
        hits = sfx_world.strikes(sfx_world.load(name))["Bb2"]
        good &= not hits
        text.append(f"- {name}: {hits or 'なし'}")
    text += ["", "| 輪 | 長さ 秒 | 継ぎ目の段差（1 以下が合格） | 継ぎ目の大きさの差 dB | 輪の中の差 dB 真ん中／95% |", "|---|---|---|---|---|"]
    for ok, line in map(seam, ("fire_fly", "fire_pool")):
        good &= ok
        text.append(line)
    return good, "\n".join(text)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    only = [x for x in sys.argv[1:] if x != "--measure"]
    code = 0 if "--measure" in sys.argv else sheet.run("AUD-6", RECIPES, OUT, SAMPLE, PICTURES, only)
    if not only:
        fine, report = extra()
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / "pitch_and_seam.md").write_text(report, encoding="utf-8", newline="\n")
        print(report, "合格" if fine else "不合格", sep="\n\n")
        code = code or (0 if fine else 1)
    raise SystemExit(code)
