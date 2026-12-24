"""足音・体・鐘技・潮起きの民の効果音 25 ID・60 本（audio.md 4.2 と 4.4 の folk_*、行 AUD-2b）。

    .venv/Scripts/python.exe tools/audio/sfx_body.py             … 全部
    .venv/Scripts/python.exe tools/audio/sfx_body.py step_stone  … 名指しした ID だけ（作業中）

assets/audio/sfx/ と data/sounds.json を書き、実測の表・図・試聴用の 2 本を docs/screenshots/aud2b/ に置く。
足音はずっと鳴るので、床の違いは低い所と長さで付け、3〜5 kHz（合図と受け流しの専用）を空ける。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal

sys.path.insert(0, str(Path(__file__).parent))
from kos import bell, core, export, foley as fo, sheet, space, throat as th  # noqa: E402
from kos.sheet import Recipe  # noqa: E402

OUT = sheet.ROOT / "docs/screenshots/aud2b"
FLOORS = ("stone", "water", "sand", "wood", "metal")


# ── 足音。踵・つま先の 2 つの当たりに、床の鳴りと、主人公の布と真鍮をごく小さく重ねる ─────────
def dress(s: fo.Stack, name: str, take: int, db: float = 0.0) -> None:
    """濡れた外套の裾と、真鍮の金具。金具は 1 歩ごとに強さが違い、鳴らない歩もある。"""
    s.add("布", fo.cloth("hem:" + name, 0.17, 0.45, 1, 260, 2600), 0.012, -15 + db)
    ring = (-19, -25, None, -21, -27)[take]
    if ring is not None:
        s.add("真鍮", fo.clank("buckle:" + name, 1180 + 95 * take, 0.075, 4, 0.35, ratios=(1.0, 1.52, 2.09, 5.1)), 0.028 + 0.006 * take, ring + db)


# 踵の高さの倍率、つま先までの秒、つま先の強さ dB。左右の足のように、交互に少し違える
GAIT = ((1.0, 0.040, -6), (0.92, 0.047, -4), (1.07, 0.036, -8), (0.96, 0.052, -5), (1.03, 0.043, -7))


def step_stone(take: int, sec: float) -> fo.Stack:
    pitch, toe, soft = GAIT[take]
    s = fo.Stack(sec)
    s.add("踵", fo.thump(f"st{take}", 160 * pitch, 0.024, 1.5, 0.9, 1.4), 0.0, 0)
    s.add("踵", fo.knock(f"st{take}", 600, 2300, 0.0035), 0.0, -4)
    s.add("つま先", fo.thump(f"st_toe{take}", 215 * pitch, 0.017, 1.4, 1.0, 1.3), toe, soft)
    s.add("粒", fo.crumble(f"st{take}", 0.14, 20, 900, 2500, 0.30, 1.6), 0.010, -9)
    dress(s, f"st{take}", take)
    return s


def step_water(take: int, sec: float) -> fo.Stack:
    pitch, toe, soft = GAIT[take]
    s = fo.Stack(sec)
    s.add("踵", fo.thump(f"sw{take}", 118 * pitch, 0.034, 1.6, 1.0, 1.4), 0.0, -4)
    s.add("水", fo.splash(f"sw{take}", 0.34, 420 * pitch, 1900, 0.050 + 0.006 * (take % 3), 0.7), 0.003, -2)
    s.add("水", fo.splash(f"sw_lift{take}", 0.24, 600, 2300, 0.035, 0.6), toe + 0.075, soft - 4)  # 足が水を離れる
    s.add("泡", fo.drops(f"sw{take}", 0.34, 12, 380 * pitch, 1500, 0.32), 0.05, -8)
    dress(s, f"sw{take}", take, -3)
    return s


def grind(name: str, seconds: float, low: float, high: float, rise: float) -> np.ndarray:
    """体重がかかって粒がずれ合う、角のない擦れ。"""
    gen = core.rng("grind:" + name)
    n = core.samples(seconds)
    grains = np.clip(0.55 + 0.9 * core.drift(gen, n, 330.0), 0.0, None)
    return fo.unit(core.band(gen.standard_normal(n) * grains, low, high, 2) * core.swell(seconds, rise, seconds - rise))


def step_sand(take: int, sec: float) -> fo.Stack:
    pitch, toe, soft = GAIT[take]
    s = fo.Stack(sec)
    s.add("粒", grind(f"sa{take}", 0.17 + 0.012 * (take % 3), 380 * pitch, 1500, 0.040), 0.0, 0)
    s.add("粒", grind(f"sa_toe{take}", 0.15, 460 * pitch, 1800, 0.030), toe + 0.055, soft + 1)
    s.add("踵", fo.thump(f"sa{take}", 96 * pitch, 0.032, 1.3, 1.0, 1.2), 0.012, -5)
    dress(s, f"sa{take}", take, -3)
    return s


def plank(name: str, pitch: float, life: float = 0.045) -> np.ndarray:
    """踏まれた板。下が空いているので、低い 3 つの高さが短く膨らむ。"""
    gen = core.rng("plank:" + name)
    t = core.time(life * 5)
    hit = core.band(gen.standard_normal(len(t)) * np.exp(-t / 0.004), 90, 1600, 1)
    out = hit * 0.4
    for f, width, a in ((210, 26, 1.0), (340, 44, 0.8), (560, 80, 0.55)):
        out += fo.unit(core.resonate(hit, f * pitch * gen.uniform(0.97, 1.03), width)) * a
    return fo.unit(out)


def step_wood(take: int, sec: float) -> fo.Stack:
    pitch, toe, soft = GAIT[take]
    s = fo.Stack(sec)
    s.add("板", plank(f"wd{take}", pitch), 0.0, 0)
    s.add("踵", fo.thump(f"wd{take}", 112 * pitch, 0.030, 1.4, 0.8, 1.4), 0.0, -4)
    s.add("板", plank(f"wd_toe{take}", pitch * 1.09), toe + 0.012, soft)
    if take in (1, 3):  # きしむのは 2 歩に 1 歩だけ
        s.add("きしみ", fo.creak(f"wd{take}", 0.15, (64, 82)[take // 2], (390, 820, 1500), 0.3, (1.3, 0.8)[take // 2]), 0.07, -14)
    dress(s, f"wd{take}", take)
    return s


def step_metal(take: int, sec: float) -> fo.Stack:
    pitch, toe, soft = GAIT[take]
    s = fo.Stack(sec)
    s.add("踵", fo.thump(f"mt{take}", 138 * pitch, 0.024, 1.4, 0.9, 1.4), 0.0, -6)
    s.add("鉄", fo.clank(f"mt{take}", 455 * pitch, 0.36, 5, 0.62), 0.0, 0)
    s.add("鉄", fo.clank(f"mt_toe{take}", 560 * pitch, 0.24, 4, 0.55), toe, soft - 5)
    s.add("鎖", fo.clank(f"mt_link{take}", 890 + 70 * take, 0.08, 3, 0.4), 0.105 + 0.014 * take, -13)
    dress(s, f"mt{take}", take, -2)
    return s


# ── 体。時刻は player の動きに合わせる（転がり: 肩 0.10、腰 0.31、足 0.42 秒） ─────────────
def touch(name: str, seconds: float, force: float) -> np.ndarray:
    """胸の割れた小鐘に、舌が 1 回触れる。"""
    return bell.ring(bell.chest(), seconds, force, name)


def dodge_roll(take: int, sec: float) -> fo.Stack:
    pitch, late = ((1.0, 0.0), (0.90, 0.012), (1.10, -0.010))[take]
    s = fo.Stack(sec)
    s.add("布", fo.cloth(f"dr{take}", 0.46, 0.5, 3, 220, 2700), 0.0, -4)
    s.add("布", fo.whoosh(f"dr{take}", [(0, 260 * pitch), (0.2, 620 * pitch), (0.45, 300 * pitch)], [(0, 0.1), (0.16, 1.0), (0.30, 0.6), (0.45, 0.0)], 0.6, 0.8), 0.0, -6)
    s.add("体", fo.thump(f"dr_a{take}", 104 * pitch, 0.045, 1.5, 1.0, 1.6), 0.10 + late, -1)
    s.add("体", fo.thump(f"dr_b{take}", 86 * pitch, 0.055, 1.5, 1.0, 1.6), 0.31 + late, 0)
    s.add("足", fo.thump(f"dr_c{take}", 150 * pitch, 0.022, 1.4, 1.0, 1.4), 0.43 + late, -7)
    s.add("金具", fo.clank(f"dr{take}", 940 * pitch, 0.09, 5, 0.4), 0.105 + late, -15)
    s.add("小鐘", touch(f"dr{take}", 0.35, (0.35, 0.28, 0.42)[take]), (0.27, 0.33, 0.24)[take], -14)
    return s


def dodge_step(take: int, sec: float) -> fo.Stack:
    pitch = (1.0, 0.88)[take]
    s = fo.Stack(sec)
    s.add("足", fo.thump(f"ds{take}", 142 * pitch, 0.026, 1.5, 1.0, 1.4), 0.0, -2)
    s.add("足", grind(f"ds{take}", 0.20, 320 * pitch, 2100, 0.05), 0.015, -3)
    s.add("布", fo.cloth(f"ds{take}", 0.26, 0.45, 2, 240, 2800), 0.02, -3)
    s.add("足", fo.thump(f"ds_b{take}", 118 * pitch, 0.030, 1.4, 1.0, 1.4), (0.225, 0.245)[take], -3)
    s.add("金具", fo.clank(f"ds{take}", 1010 * pitch, 0.07, 4, 0.4), 0.235, -17)
    return s


def land(take: int, sec: float) -> fo.Stack:
    pitch = (1.0, 0.90)[take]
    s = fo.Stack(sec)
    s.add("当たり", fo.knock(f"la{take}", 260, 1900, 0.007), 0.0, -6)
    s.add("体", fo.thump(f"la{take}", 80 * pitch, 0.105, 2.0, 0.9, 2.2), 0.0, 0)
    s.add("体", fo.thump(f"la_knee{take}", 124 * pitch, 0.040, 1.5, 1.0, 1.6), (0.075, 0.095)[take], -5)
    s.add("金具", fo.clank(f"la{take}", 560 * pitch, 0.20, 6, 0.45), 0.004, -11)
    s.add("布", fo.cloth(f"la{take}", 0.38, 0.55, 2, 200, 2500), 0.03, -8)
    s.add("小鐘", touch(f"la{take}", 0.7, (0.6, 0.5)[take]), (0.045, 0.06)[take], -10)
    return s


def chest_bell(take: int, sec: float) -> fo.Stack:
    """割れた鐘の短い音。同じ 1 つの鐘なので高さは変えず、触れ方だけを変える（旋律にしない）。"""
    hits = (((0.0, 0.40),), ((0.0, 0.22), (0.105, 0.36)), ((0.0, 0.32), (0.070, 0.18), (0.19, 0.14)), ((0.0, 0.28), (0.16, 0.20)))[take]
    short = np.exp(-core.time(sec) / (0.17, 0.13, 0.15, 0.20)[take])
    s = fo.Stack(sec)
    for i, (at, force) in enumerate(hits):
        s.add("小鐘", core.band(touch(f"cb{take}{i}", sec, force).mean(axis=1), 300, 2800, 1) * short, at, 20 * np.log10(force / 0.4))
    s.add("布", fo.cloth(f"cb{take}", 0.14, 0.4, 1, 260, 2200), 0.0, -17)
    return s


def fall_knee(take: int, sec: float) -> fo.Stack:
    s = fo.Stack(sec)
    s.add("当たり", fo.knock("fk", 350, 2400, 0.005), 0.0, -6)
    s.add("体", fo.thump("fk", 92, 0.070, 1.8, 0.9, 2.0), 0.0, 0)
    s.add("金具", fo.clank("fk", 610, 0.22, 7, 0.5), 0.0, -5)
    s.add("金具", fo.clank("fk_b", 760, 0.12, 5, 0.45), 0.085, -12)
    s.add("布", fo.cloth("fk", 0.40, 0.7, 3, 200, 2300), 0.02, -7)
    return s


def fall_helm(take: int, sec: float) -> fo.Stack:
    """鐘形の兜。厚い胴の中が空なので、240 Hz の空洞が金属より長く残る。"""
    s = fo.Stack(sec)
    for i, (at, db, pitch) in enumerate(((0.0, 0, 1.0), (0.185, -7, 1.02), (0.265, -15, 1.03))):
        s.add("当たり", fo.knock(f"fh{i}", 500, 3000, 0.003), at, db - 7)
        s.add("金属", fo.clank(f"fh{i}", 240 * pitch, 0.95, 8, 0.62), at, db + 1)
        s.add("体", fo.thump(f"fh{i}", 96 * pitch, 0.060, 1.6, 0.9, 1.8), at, db - 5)
    hollow = core.noise(core.rng("fh_air"), 0.5) * np.exp(-core.time(0.5) / 0.11)
    s.add("空洞", core.resonate(hollow, 240, 16), 0.004, -4)
    s.add("粒", fo.crumble("fh", 0.3, 14, 900, 2600, 0.4, 1.5), 0.03, -22)
    return s


def fall_bell(take: int, sec: float) -> fo.Stack:
    s = fo.Stack(sec)
    for i, (at, force, hold) in enumerate(((0.0, 0.85, 9.0), (0.42, 0.55, 9.0), (0.90, 0.34, 0.30))):
        t = core.time(sec - at)
        x = touch(f"fb{i}", sec - at, force).mean(axis=1)
        x *= np.where(t < hold, 1.0, np.exp(-(np.maximum(t - hold, 0.0)) / 0.012))  # 最後だけ、手で止めたように切れる
        s.add("小鐘", x, at, (0, -5, -10)[i])
    s.add("手", fo.cloth("fb", 0.12, 0.6, 1, 180, 1500), 1.17, -22)
    return s


# ── 道具 ───────────────────────────────────────────
def weapon_swap(take: int, sec: float) -> fo.Stack:
    """替わった瞬間（動きの 0.22 秒）に鳴り始める。噛んでいた金具が外れ、革の中を滑って、収まる。"""
    pitch = (1.0, 1.15)[take]
    s = fo.Stack(sec)
    s.add("金具", fo.clank(f"wp{take}", 820 * pitch, 0.08, 5, 0.5), 0.0, -3)
    s.add("革", fo.creak(f"wp{take}", 0.16, 105 * pitch, (340, 800, 1500), bend=1.4), 0.01, -9)
    s.add("鞘", fo.scrape(f"wp{take}", 0.24, 1100 * pitch, 2300 * pitch, (1.3, 0.8)[take], 0.5), 0.02, -4)
    s.add("金具", fo.clank(f"wp_b{take}", 610 * pitch, 0.13, 5, 0.45), (0.225, 0.250)[take], -2)
    s.add("体", fo.thump(f"wp{take}", 170 * pitch, 0.026, 1.4, 1.0, 1.3), (0.225, 0.250)[take], -7)
    return s


def drink(take: int, sec: float) -> fo.Stack:
    """瓶が見える 0.24 秒に栓、面頬に当てている 0.54〜0.84 秒に 3 口。1 口ごとに泡が低くなる。"""
    s = fo.Stack(sec)
    s.add("革", fo.creak("dk", 0.12, 95, (420, 950, 1700)), 0.09, -14)
    s.add("栓", fo.thump("dk", 430, 0.014, 0.6, 0.7, 1.2), 0.24, -3)
    s.add("栓", fo.knock("dk", 600, 2400, 0.003), 0.24, -10)
    s.add("水", fo.drops("dk_slosh", 0.22, 6, 600, 1500, 0.5), 0.33, -14)
    for i, (at, f) in enumerate(((0.55, 520), (0.68, 440), (0.81, 365))):
        t = core.time(0.10)
        swallow = np.sin(2 * np.pi * np.cumsum(f * (1.25 - 3.4 * t)) / core.SR) * np.exp(-t / 0.026) * (1 - np.exp(-t / 0.004))
        s.add("水", core.band(swallow, 150, 1500, 1), at, -2 - i)
        s.add("水", th.gurgle(f"dk{i}", [(0, 1.0), (0.11, 0.2)], 90, f * 0.8, f * 2.0), at, -6 - i)
    return s


def drink_empty(take: int, sec: float) -> fo.Stack:
    s = fo.Stack(sec)
    gen = core.rng("de")
    hit = core.noise(gen, 0.34) * np.exp(-core.time(0.34) / 0.006)
    blow = core.noise(gen, 0.34) * core.swell(0.34, 0.08, 0.22) * 0.03
    s.add("器", core.resonate(hit + blow, 205, 20) + 0.35 * core.resonate(hit, 640, 60), 0.02, 0)
    s.add("栓", fo.knock("de", 500, 2000, 0.003), 0.02, -9)
    t = core.time(0.09)
    s.add("しずく", np.sin(2 * np.pi * np.cumsum(780 * (1 + 7 * t)) / core.SR) * np.exp(-t / 0.010) * (1 - np.exp(-t / 0.001)), 0.29, -6)
    return s


def pure(name: str, note: str, ring: float, beat: float = 1.1, hum: float = -6.0) -> bell.Bell:
    """割れのない澄んだ鐘。清鐘の家族（hit_clear・charge_ready と同じ側）。打った金属音を持たない。"""
    return bell.Bell(name, note, ring=ring, beat=beat, bright=-1.5, metal=-45.0, thud=-60.0, levels={"hum": hum, "tierce": -5.0})


def heal(take: int, sec: float) -> fo.Stack:
    s = fo.Stack(sec)
    for i in range(6):  # 泡が上へ開いていく
        f = 330 * 1.42 ** i
        s.add("水", fo.drops(f"he{i}", 0.26, 7, f, f * 1.7, 0.4), 0.07 * i, -3 - 1.2 * i)
    s.add("水", fo.whoosh("he", [(0, 320), (0.5, 2200), (0.8, 2600)], [(0, 0.15), (0.12, 0.8), (0.4, 0.6), (0.8, 0.0)], 0.5, 0.9), 0.0, -9)
    s.add("鐘", core.fade_edges(bell.ring(pure("heal", "A5", 3.2), sec - 0.05, 0.5, "one"), 0.012, 0.01), 0.05, -4)
    s.add("余韻", space.reverb(bell.ring(pure("heal", "A5", 3.2), 0.6, 0.4, "far"), "crypt", 0.0, -120.0)[:core.samples(sec - 0.05)], 0.05, -15)
    return s


# ── 鐘技。技の時刻（響撃 0.45 秒、清鐘 0.70 秒）に ID が呼ばれるので、山をファイルの頭に置く ──────
def art_shockwave(take: int, sec: float) -> fo.Stack:
    """胸の割れ鐘を柄頭で打ち、床の低い所を押し出す。受け流しは高く澄んで止まる音、こちらは低く濁って前へ走る音。"""
    voice = bell.Bell("shock", "D4", ring=7.5, beat=2.8, bright=-3.5, metal=-22.0, thud=-14.0, crack=0.35, rough=0.012,
                      drone=(core.hz("D2"), -9.0), levels={"hum": 3.0, "prime": 0.0, "tierce": 1.0, "nominal": -3.0})
    s = fo.Stack(sec)
    s.add("当たり", fo.knock("aw", 220, 1500, 0.007), 0.0, 0)
    s.add("本体", fo.press(core.band(bell.ring(voice, sec, 1.0, "one"), None, 2600, 1), 5), 0.0, -1)
    t = core.time(0.75)
    sweep = 45 + 45 * np.clip(t / 0.30, 0, 1)  # 空気の押し 45→90 Hz
    gen = core.rng("aw")
    push = np.sin(2 * np.pi * np.cumsum(sweep) / core.SR) * (1 + 0.5 * core.drift(gen, len(t), 30.0))
    push = fo.drive(push, 2.2) * (1 - np.exp(-t / 0.006)) * np.exp(-(t / 0.24) ** 1.3)
    s.add("押し", push, 0.0, -5)
    s.add("押し", fo.thump("aw", 62, 0.10, 2.2, 1.0, 2.4), 0.0, 0)
    # 波は 18 m/秒で、0.33 秒後に 6 m 先へ届く。走る雑音も、その間に低くなりながら遠のく
    s.add("走り", fo.whoosh("aw", [(0, 1300), (0.12, 900), (0.34, 420), (0.7, 200)], [(0, 0.35), (0.05, 1.0), (0.30, 0.65), (0.42, 0.25), (0.7, 0.0)], 0.6, 0.9), 0.0, -5)
    s.add("走り", fo.crumble("aw", 0.45, 45, 700, 2400, 0.35, 2.0), 0.03, -16)
    far = space.reverb(core.band(bell.ring(voice, 1.0, 0.8, "far"), 80, 1200), "crypt", 0.0, -120.0)[:core.samples(sec)]
    s.add("余韻", far, 0.0, -14)
    return s


def art_clear(take: int, sec: float) -> fo.Stack:
    """割れていない鐘が D5 → A5 と開く。打つ音を付けず、こすったグラスのようにふくらんで長く残る。"""
    low, high = pure("clear_low", "D5", 5.5, 0.8, -3.0), pure("clear_high", "A5", 5.0, 0.9, -9.0)
    s = fo.Stack(sec)
    first = 0.62 + 0.38 * np.exp(-core.time(sec) / 0.16)  # 技の時刻に山を置き、そこから長く引く
    s.add("本体", core.fade_edges(bell.ring(low, sec, 0.8, "one"), 0.005, 0.01) * first[:, None], 0.0, 0)
    s.add("本体", core.fade_edges(bell.ring(high, sec - 0.13, 0.6, "one"), 0.030, 0.01), 0.13, -11)
    s.add("当たり", fo.whoosh("ac", [(0, 700), (0.10, 1700), (0.5, 1200)], [(0, 0.6), (0.03, 1.0), (0.5, 0.0)], 0.5, 0.4), 0.0, -15)
    blade = fo.scrape("ac", 1.5, 5400, 7600, 1.08, 0.35) * (0.7 + 0.5 * core.drift(core.rng("ac_blade"), core.samples(1.5), 9.0))
    s.add("刃", blade, 0.06, -23)
    far = space.reverb(bell.ring(high, 1.0, 0.5, "far") + bell.ring(low, 1.0, 0.5, "far"), "crypt", 0.0, -120.0)[:core.samples(sec)]
    s.add("余韻", far, 0.0, -12)
    return s


def art_clear_end(take: int, sec: float) -> fo.Stack:
    t = core.time(sec)
    hand = np.where(t < 0.30, 1.0, np.exp(-np.maximum(t - 0.30, 0.0) / 0.028))
    s = fo.Stack(sec)
    tone = bell.ring(pure("clear_high", "A5", 5.0, 0.9, -9.0), sec, 0.5, "end") + 0.7 * bell.ring(pure("clear_low", "D5", 5.5, 0.8, -3.0), sec, 0.5, "end")
    s.add("本体", tone.mean(axis=1) * hand * (1 - np.exp(-t / 0.03)), 0.0, 0)
    s.add("手", fo.cloth("ae", 0.16, 0.3, 1, 240, 2200), 0.27, -10)
    s.add("手", fo.thump("ae", 210, 0.018, 1.2, 1.0, 1.2), 0.295, -13)
    s.add("余韻", tone.mean(axis=1) * np.clip((t - 0.30) / 0.05, 0, 1) * np.exp(-np.maximum(t - 0.3, 0) / 0.12), 0.0, -20)
    return s


# ── 潮起きの民。胸の鐘に寄ってくる、街と岸の人だった物。言いかけて、やめる ──────────────────
def folk_idle(take: int, sec: float) -> fo.Stack:
    """寝息。吸って、少し止まり、吐く途中で水が上がる。3 本目だけ、声になりかける。"""
    turn, low = ((0.62, 1.0), (0.52, 0.88), (0.70, 1.08))[take]
    s = fo.Stack(sec)
    s.add("息", th.sigh(f"fi_in{take}", [(0, 0.0), (0.25, 0.7), (turn - 0.08, 0.5), (turn, 0.0)], [(0, 380 * low), (turn, 760 * low)], 0.5), 0.0, -5)
    s.add("息", th.sigh(f"fi_out{take}", [(0, 0.0), (0.12, 1.0), (0.45, 0.5), (sec - turn - 0.1, 0.0)], [(0, 620 * low), (0.8, 300 * low)], 0.7), turn + 0.08, 0)
    s.add("泡", th.gurgle(f"fi{take}", [(0, 0.2), (0.25, 1.0), (0.7, 0.15)], (22, 30, 16)[take], 150, 560), turn + 0.12, -4)
    if take == 2:
        s.add("声", th.moan("fi", [(0, 168), (0.35, 142)], [(0, 0.0), (0.10, 0.8), (0.22, 0.5), (0.35, 0.0)], [(0, 0.1), (0.35, 0.0)], 0.6, 0.5, 0.7, top=1200), turn + 0.14, -8)
    return s


def folk_alert(take: int, sec: float) -> fo.Stack:
    """喉が開き、聞き返すように高さが上がって、そこで止まる。"""
    s = fo.Stack(sec)
    if take == 0:
        s.add("息", th.sigh("fa0", [(0, 0.2), (0.07, 1.0), (0.17, 0.0)], [(0, 420), (0.17, 1100)], 0.4), 0.0, -7)
        pitch = [(0, 138), (0.16, 152), (0.42, 262), (0.50, 296)]
        s.add("声", th.moan("fa0", pitch, [(0, 0.0), (0.05, 0.7), (0.30, 1.0), (0.45, 0.85), (0.485, 0.0), (0.50, 0.0)], [(0, 0.1), (0.42, 0.85), (0.5, 0.9)], 0.45, 0.35, 0.5), 0.10, 0)
        s.add("泡", th.gurgle("fa0", [(0, 0.9), (0.22, 0.1)], 40, 220, 800), 0.60, -9)
    else:
        pitch = [(0, 176), (0.13, 158), (0.20, 150)]
        s.add("声", th.moan("fa1a", pitch, [(0, 0.3), (0.04, 0.9), (0.13, 0.7), (0.18, 0.0), (0.20, 0.0)], [(0, 0.3), (0.2, 0.1)], 0.5, 0.35, 0.6, 0.86), 0.0, -3)
        s.add("息", th.sigh("fa1", [(0, 0.0), (0.06, 0.8), (0.14, 0.0)], [(0, 500), (0.14, 900)], 0.4), 0.20, -11)
        pitch = [(0, 164), (0.20, 226), (0.40, 248)]
        s.add("声", th.moan("fa1b", pitch, [(0, 0.0), (0.05, 0.8), (0.20, 1.0), (0.32, 0.5), (0.40, 0.0)], [(0, 0.2), (0.25, 0.8), (0.4, 0.8)], 0.55, 0.4, 0.6, 0.86), 0.31, 0)
        s.add("泡", th.gurgle("fa1", [(0, 0.8), (0.20, 0.1)], 36, 200, 700), 0.66, -9)
    s.add("布", fo.cloth(f"fa{take}", 0.3, 1.0, 2, 180, 1700), 0.12, -14)
    return s


def folk_windup(take: int, sec: float) -> fo.Stack:
    """鋭く吸い込み（ここが合図）、力んだうなりで腕を上げる。0.55 秒の振りの前に声が切れる。"""
    size, draw = ((0.92, 0.17), (0.84, 0.21), (1.0, 0.14))[take]
    pitch = ([(0, 126), (0.16, 188), (0.36, 164)], [(0, 172), (0.10, 146), (0.34, 204)], [(0, 148), (0.22, 232), (0.36, 218)])[take]
    s = fo.Stack(sec)
    s.add("息", th.sigh(f"fw{take}", [(0, 0.5), (0.05, 1.0), (draw * 0.8, 0.9), (draw, 0.0)], [(0, 560), (draw, 1500)], 0.3, size), 0.0, -3)
    s.add("声", th.moan(f"fw{take}", pitch, [(0, 0.2), (0.05, 0.9), (0.20, 1.0), (0.30, 0.6), (0.34, 0.0)], [(0, 0.15), (0.3, 0.6)], (0.4, 0.55, 0.45)[take], 0.3, (0.7, 0.5, 0.6)[take], size), draw, 0)
    s.add("布", fo.cloth(f"fw{take}", 0.34, 1.0, 2, 180, 1800), 0.08, -10)
    s.add("泡", th.gurgle(f"fw{take}", [(0, 0.3), (0.2, 0.9), (0.34, 0.1)], 34, 180, 640), draw + 0.02, -10)
    return s


def folk_hurt(take: int, sec: float) -> fo.Stack:
    """悲鳴にしない。息が水で詰まって、短く落ちる。"""
    size = (0.92, 0.85, 1.0)[take]
    pitch = ([(0, 236), (0.16, 158)], [(0, 172), (0.06, 208), (0.21, 134)], [(0, 268), (0.10, 196), (0.17, 206)])[take]
    last = pitch[-1][0]
    s = fo.Stack(sec)
    s.add("声", th.moan(f"fu{take}", pitch, [(0, 0.8), (0.03, 1.0), (last * 0.6, 0.6), (last - 0.02, 0.0), (last, 0.0)], [(0, 0.55), (last, 0.05)], 0.35, 0.45, 0.6, size, 2200), 0.0, 0)
    s.add("泡", th.gurgle(f"fu{take}", [(0, 1.0), (0.12, 0.6), (0.28, 0.1)], (44, 34, 52)[take], 180, 680), last * 0.7, -4)
    s.add("息", th.sigh(f"fu{take}", [(0, 0.0), (0.05, 0.8), (0.22, 0.0)], [(0, 620), (0.22, 330)], 0.6, size), last * 0.65, -9)
    s.add("布", fo.cloth(f"fu{take}", 0.2, 1.0, 1, 180, 1700), 0.0, -11)
    return s


def folk_die(take: int, sec: float) -> fo.Stack:
    """力の抜けた声が下がりながらほどけ、泡だけになり、水が流れて終わる。苦しむより、やっと寝る音にする。"""
    pitch, size = (([(0, 212), (0.22, 228), (0.62, 150), (0.95, 118)], 0.92), ([(0, 168), (0.18, 154), (0.40, 182), (0.85, 112)], 0.85))[take]
    last = pitch[-1][0]
    s = fo.Stack(sec)
    s.add("声", th.moan(f"fd_a{take}", pitch, [(0, 0.3), (0.06, 1.0), (0.32, 0.75), (0.6, 0.35), (last, 0.0)], [(0, 0.6), (last, 0.0)], 0.3, 0.4, 0.45, size, 2000), 0.0, 0)
    s.add("声", th.moan(f"fd_b{take}", pitch, [(0, 0.0), (0.3, 0.3), (0.55, 0.9), (last, 0.0)], [(0, 0.3), (last, 0.0)], 1.0, 0.9, 0.9, size, 1300), 0.0, -5)
    s.add("泡", th.gurgle(f"fd{take}", [(0, 0.0), (0.35, 0.5), (0.7, 1.0), (1.2, 0.3), (1.45, 0.0)], (34, 28)[take], 150, 620), 0.15, -5)
    s.add("水", fo.splash(f"fd{take}", 0.8, 320, 1700, 0.20, 0.9), 0.56 + 0.06 * take, -10)
    s.add("息", th.sigh(f"fd{take}", [(0, 0.0), (0.45, 0.8), (1.05, 0.0)], [(0, 520), (1.05, 260)], 0.7, size), 0.45, -8)
    s.add("泡", fo.drops(f"fd{take}", 0.55, 6, 420, 1200, 0.5), 1.15, -17)
    return s


def folk_wake(take: int, sec: float) -> fo.Stack:
    """0.14 秒に腰が浮き、0.8 秒までに吊り上がる動きに合わせる。濡れた布が床からはがれ、骨が 3 つ鳴り、最後に息を吸う。"""
    pitch, bones = ((1.0, (0.40, 0.66, 0.98)), (0.9, (0.34, 0.74, 0.90)))[take]
    s = fo.Stack(sec)
    s.add("布", fo.cloth(f"fk{take}", 0.75, 1.0, 5, 170, 1900), 0.10, -2)
    s.add("水", fo.splash(f"fk{take}", 0.7, 380 * pitch, 1800, 0.16, 0.9), 0.16, -3)
    s.add("水", fo.creak(f"fk_suck{take}", 0.24, 52, (230 * pitch, 520, 1050), 0.5, 1.9), 0.12, -7)
    for i, at in enumerate(bones):
        s.add("骨", core.band(fo.snap(f"fk{take}{i}", (430 + 90 * i) * pitch, 0.10, 4), None, 2600, 1), at, -5 - i)
    s.add("泡", fo.drops(f"fk{take}", 0.8, 14, 420, 1500, 0.4), 0.40, -11)
    s.add("息", th.sigh(f"fk{take}", [(0, 0.0), (0.22, 1.0), (0.36, 0.0)], [(0, 380), (0.36, 900)], 0.5), 0.88, -7)
    return s


STEP = {"press": 6.0, "pitch": 0.06}  # loud は床ごとに決め、歩ごとの大きさのばらつきをなくす
RECIPES: dict[str, Recipe] = {
    "step_stone": Recipe(step_stone, loud=-33, **STEP), "step_water": Recipe(step_water, 0.12, loud=-30, **STEP), "step_sand": Recipe(step_sand, loud=-32.5, **STEP),
    "step_wood": Recipe(step_wood, loud=-33.5, **STEP), "step_metal": Recipe(step_metal, 0.12, loud=-33.5, **STEP),
    # 小鐘が混じる物は、高さをほとんど揺らさない（同じ 1 つの鐘だから）
    "dodge_roll": Recipe(dodge_roll, 0.1, 0.01), "dodge_step": Recipe(dodge_step), "land": Recipe(land, 0.2, 0.01),
    "chest_bell": Recipe(chest_bell, 0.2, 0.0), "fall_knee": Recipe(fall_knee, 0.1), "fall_helm": Recipe(fall_helm, 0.2),
    "fall_bell": Recipe(fall_bell, 0.1), "weapon_swap": Recipe(weapon_swap), "drink": Recipe(drink), "drink_empty": Recipe(drink_empty),
    "heal": Recipe(heal, 0.4), "art_shockwave": Recipe(art_shockwave, 0.5, extra={"duck": [-4, 0.6, 0.4]}, press=1.5),
    "art_clear": Recipe(art_clear, 0.7, press=1.5), "art_clear_end": Recipe(art_clear_end, 0.2),
    "folk_idle": Recipe(folk_idle, 0.2), "folk_alert": Recipe(folk_alert, 0.1, press=0), "folk_windup": Recipe(folk_windup, press=0),
    "folk_hurt": Recipe(folk_hurt, press=0), "folk_die": Recipe(folk_die, 0.3, press=0), "folk_wake": Recipe(folk_wake, 0.1),
}
SAMPLE = [*(f"step_{f}" for f in FLOORS), "dodge_roll", "land", "chest_bell", "weapon_swap", "drink", "heal", "art_shockwave", "art_clear",
          "art_clear_end", "folk_idle", "folk_alert", "folk_windup", "folk_hurt", "folk_die", "folk_wake", "fall_knee", "fall_helm", "fall_bell"]
PICTURES = {
    "steps": [f"step_{f}_a" for f in FLOORS],
    "body": ["dodge_roll_a", "dodge_step_a", "land_a", "chest_bell_b", "fall_bell"],
    "tools": ["weapon_swap_a", "drink", "drink_empty", "heal", "fall_helm"],
    "arts": ["art_shockwave", "art_clear", "art_clear_end"],
    "folk_calls": ["folk_idle_a", "folk_idle_c", "folk_alert_a", "folk_alert_b", "folk_wake_a"],
    "folk_fight": ["folk_windup_a", "folk_windup_b", "folk_windup_c", "folk_hurt_a", "folk_hurt_b"],
    "folk_die": ["folk_die_a", "folk_die_b", "folk_hurt_c"],
}


# ── この行だけの実測と、歩きの試聴 ─────────────────────────────────
def load(name: str) -> np.ndarray:
    return sf.read(sheet.SFX / f"{name}.wav")[0]


def reserved(x: np.ndarray) -> float:
    """合図の専用の高さ 3〜5 kHz が占める割合 %。"""
    mono = core.stereo(x).mean(axis=1)
    power = np.abs(np.fft.rfft(mono)) ** 2
    freq = np.fft.rfftfreq(len(mono), 1 / core.SR)
    return float(power[(freq > 3000) & (freq < 5000)].sum() / power.sum() * 100)


def summary(table: dict[str, sheet.Row]) -> list[str]:
    out = ["## 床ごとの足音（変化の平均）", "", "| 床 | 高さの重心 Hz | −20 dB までの長さ ms | 山 dBFS | 大きさ LUFS（幅） | 200 Hz 未満 % | 3〜5 kHz % |", "|---|---|---|---|---|---|---|"]
    for floor in FLOORS:
        takes = [load(f) for f in table[f"step_{floor}"].files()]
        f = [sheet.facts(x) for x in takes]
        mean = lambda key: float(np.mean([v[key] for v in f]))
        loud = [v["lufs"] for v in f]
        out.append(f"| {floor} | {mean('center'):.0f} | {mean('last_ms'):.0f} | {mean('peak'):.1f} | {mean('lufs'):.1f}（{max(loud) - min(loud):.1f}） | "
                   f"{mean('low'):.0f} | {np.mean([reserved(x) for x in takes]):.1f} |")
    out += ["", "## 鐘技と受け流しの違い", "", "| 音 | 山の時刻 ms | 高さの重心 Hz | 200 Hz 未満 % | 3〜5 kHz % | 頭 0.1 秒の 3〜5 kHz % |", "|---|---|---|---|---|---|"]
    for name in ("parry", "art_shockwave", "poise_break", "art_clear", "charge_ready", "hit_clear_a"):
        x, v = load(name), sheet.facts(load(name))
        out.append(f"| {name} | {v['peak_ms']:.0f} | {v['center']:.0f} | {v['low']:.0f} | {reserved(x):.1f} | {reserved(x[:core.samples(0.1)]):.1f} |")
    out += ["", "## 民の声の高さ（書き出した波形からの実測。2 半音以上の動きだけ数える）", "",
            "声は 1 回おきに弱まるので、作り方の高さの半分（1 オクターブ下）を拾う所がある。作り方の高さは `sfx_body.py` の `pitch`。", "",
            "| 音 | 高さの分かる長さ ms | 始め → 終わり Hz | 最低〜最高 Hz | 向きが変わった回数 |", "|---|---|---|---|---|"]
    for name, row in table.items():
        for file in row.files() if name.startswith("folk") and name != "folk_wake" else []:
            m = th.melody(load(file))
            out.append(f"| {file} | {m['voiced_ms']:.0f} | {m['start']:.0f} → {m['end']:.0f} | {m['low']:.0f}〜{m['high']:.0f} | {m['turns']} |" if "turns" in m
                       else f"| {file} | {m.get('voiced_ms', 0):.0f} | 声なし（息と水） | — | — |")
    return [*out, ""]


def play(page: np.ndarray, name: str, at: float, db: float = 0.0, pitch: float = 1.0) -> None:
    x = load(name)
    x = core.stereo(signal.resample(x, int(len(x) / pitch))) * core.gain(db)
    start = core.samples(at)
    page[start:start + len(x)] += x[:max(len(page) - start, 0)]


def walk(path: Path) -> list[str]:
    """ゲームと同じ選び方（直前と同じ物を避け、高さ ±6%）で各床を走り、最後に民と戦う。音量は距離の減りを入れていない。"""
    gen = core.rng("walk")
    sounds = json.loads(sheet.SOUNDS.read_text(encoding="utf-8"))["sounds"]
    last: dict[str, str] = {}
    page = np.zeros((core.samples(60.0), 2))

    def put(name: str, at: float, db: float = 0.0, slow: float = 1.0) -> None:
        files = [f for f in sounds[name]["files"] if f != last.get(name)] or sounds[name]["files"]
        last[name] = str(gen.choice(files))
        spread = sounds[name].get("pitch", 0.0)
        play(page, last[name], at, db, slow * (1 + gen.uniform(-spread, spread)))
    lines, at = ["| 時刻 | 場面 |", "|---|---|"], 0.5
    mark = lambda text: lines.append(f"| {int(at // 60)}:{at % 60:05.2f} | {text} |")
    for floor in FLOORS:
        mark(f"`step_{floor}`: 歩き 4 歩（0.525 秒おき）→ 走り 8 歩（0.35 秒おき）")
        for i in range(12):
            put(f"step_{floor}", at)
            at += 0.525 if i < 4 else 0.35
        at += 0.5
    mark("石の床を走る。民が気配 → 気づき → 近づく足音 → 振りかぶり → 振り。転がって避け、3 回斬って倒す")
    for i in range(6):
        put("step_stone", at + 0.35 * i)
    for name, when in (("folk_idle", 0.2), ("folk_alert", 2.3), ("folk_windup", 5.0), ("swing_claw", 5.52), ("dodge_roll", 5.35),
                       ("swing_sword", 6.4), ("hit_light", 6.5), ("folk_hurt", 6.5), ("swing_sword", 7.1), ("hit_light", 7.2), ("folk_hurt", 7.2),
                       ("swing_sword", 7.9), ("hit_light", 8.0), ("folk_die", 8.0), ("enemy_down", 8.0), ("echo_gain", 8.25)):
        put(name, at + when)
    for i in range(4):
        put("step_stone", at + 3.0 + 0.55 * i, -6, 0.9)
    at += 10.6
    mark("澄み水を飲む（0.70 秒で効く）→ 響撃 → 受け流し（比べる用）→ 清鐘")
    for name, when in (("drink", 0), ("heal", 0.7), ("art_shockwave", 2.7), ("parry", 5.2), ("art_clear", 7.8)):
        put(name, at + when)
    at += 10.4
    page = page[:core.samples(at)]
    export.write_wav(path, page * min(1.0, 0.89 / np.abs(page).max()))
    return ["## 場面で聴く 1 本 " + path.name, "", *lines, ""]


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    only = sys.argv[1:]
    code = sheet.run("AUD-2b", RECIPES, OUT, SAMPLE, PICTURES, only)
    extra = summary(sheet.rows("AUD-2b"))
    if not only:
        extra = walk(OUT / "walk.wav") + extra
        with (OUT / "measure.md").open("a", encoding="utf-8", newline="\n") as file:
            file.write("\n".join(["", *extra]))
    print("\n".join(extra))
    raise SystemExit(code)
