"""戦いの効果音 27 ID・55 本（audio.md 4.1、行 AUD-2）。

    .venv/Scripts/python.exe tools/audio/sfx_combat.py            … 全部
    .venv/Scripts/python.exe tools/audio/sfx_combat.py parry block … 名指しした ID だけ（作業中）

assets/audio/sfx/ と data/sounds.json を書き、実測の表・図・試聴用の 1 本を docs/screenshots/aud2/ に置く。
どの音も「当たり・本体・余韻」の層で作る。潮起きは濡れた布・塩の殻・水で鳴らし、血や骨の音にしない。
take は変化の番号。種だけでなく、高さ・速さ・層の釣り合いも変えて、続けて鳴っても同じに聞こえないようにする。
"""

from __future__ import annotations

import sys
from dataclasses import replace
from functools import partial
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from kos import bell, core, foley as fo, instruments as ins, sheet, space  # noqa: E402
from kos.sheet import Recipe  # noqa: E402

OUT = sheet.ROOT / "docs/screenshots/aud2"


def warp(points: fo.Points, pitch: float = 1.0, speed: float = 1.0) -> fo.Points:
    return [(at / speed, value * pitch) for at, value in points]


# ── 振り。判定の 0.03 秒前に鳴り始め、判定の間にいちばん強くなる ─────────────
def swing_sword(take: int, sec: float) -> fo.Stack:
    pitch, speed, edge = ((1.0, 1.0, 0.30), (1.14, 1.10, 0.22), (0.88, 0.92, 0.38))[take]
    force = warp([(0, 0.05), (0.035, 0.45), (0.085, 1.0), (0.13, 0.55), (0.20, 0.16), (0.33, 0.0)], 1, speed)
    s = fo.Stack(sec)
    s.add("本体", fo.whoosh(f"sword{take}", warp([(0, 500), (0.085, 1800), (0.33, 700)], pitch, speed), force, 0.42, 0.4, edge))
    s.add("重さ", fo.whoosh(f"sword_low{take}", warp([(0, 240), (0.085, 520), (0.33, 260)], pitch, speed), force, 0.5, 0.5), 0.0, -8)
    s.add("余韻", fo.scrape(f"sword_edge{take}", 0.20, 2300 * pitch, 3000 * pitch, 0.92, 0.3), 0.05 / speed, -19)
    s.add("当たり", fo.cloth(f"sword_sleeve{take}", 0.12, 0.2, 1), 0.0, -17)
    return s


def swing_cleaver(take: int, sec: float) -> fo.Stack:
    pitch, speed, flutter = ((1.0, 1.0, 27.0), (0.86, 0.92, 22.0), (1.13, 1.08, 31.0))[take]
    force = warp([(0, 0.05), (0.06, 0.4), (0.125, 1.0), (0.18, 0.75), (0.28, 0.25), (0.46, 0.0)], 1, speed)
    s = fo.Stack(sec)
    s.add("本体", fo.whoosh(f"cleaver{take}", warp([(0, 220), (0.125, 900), (0.46, 300)], pitch, speed), force, 0.55, 0.6), 0.0, -2)
    # 幅の広い刃が空気を押す、不規則に脈打つ低いうなり
    low = fo.whoosh(f"cleaver_low{take}", warp([(0, 105), (0.125, 230), (0.46, 120)], pitch, speed), force, 0.5, 0.3)
    beat = np.clip(0.75 + 0.8 * core.drift(core.rng(f"cleaver_beat{take}"), len(low), flutter * 2), 0.1, None)
    s.add("重さ", low * beat, 0.0, 0)
    s.add("余韻", fo.clank(f"cleaver_hum{take}", 310 * pitch, 0.30, 4, 0.5), 0.10 / speed, -20)
    s.add("当たり", fo.creak(f"cleaver_grip{take}", 0.10, 95, (380, 900, 1700)), 0.0, -18)
    return s


def swing_spear(take: int, sec: float) -> fo.Stack:
    pitch, speed, bow = ((1.0, 1.0, 1.0), (1.16, 1.14, 1.2), (0.87, 0.94, 0.85))[take]
    force = warp([(0, 0.05), (0.03, 0.5), (0.065, 1.0), (0.095, 0.35), (0.15, 0.10), (0.27, 0.0)], 1, speed)
    s = fo.Stack(sec)
    s.add("本体", fo.whoosh(f"spear{take}", warp([(0, 900), (0.065, 2600), (0.27, 2000)], pitch, speed), force, 0.26, 0.3, 0.2))
    s.add("重さ", fo.whoosh(f"spear_low{take}", warp([(0, 330), (0.065, 620), (0.27, 420)], pitch, speed), force, 0.4), 0.0, -13)
    # 突き切った柄のしなり: 木の短い震え
    s.add("余韻", fo.clank(f"spear_shaft{take}", 235 * bow, 0.13, 4, 0.35, ratios=(1.0, 2.76, 5.4, 8.9)), 0.075 / speed, -11)
    s.add("当たり", fo.cloth(f"spear_hand{take}", 0.08, 0.0, 1), 0.0, -18)
    return s


def swing_claw(take: int, sec: float) -> fo.Stack:
    pitch, speed, flaps = ((1.0, 1.0, 2), (0.85, 0.9, 3), (1.18, 1.1, 1))[take]
    force = warp([(0, 0.05), (0.045, 0.5), (0.10, 1.0), (0.17, 0.5), (0.36, 0.0)], 1, speed)
    s = fo.Stack(sec)
    s.add("本体", fo.whoosh(f"claw{take}", warp([(0, 300), (0.10, 900), (0.36, 380)], pitch, speed), force, 0.5, 0.8), 0.0, -2)
    s.add("当たり", fo.cloth(f"claw_rag{take}", 0.28, 1.0, flaps, 220, 1900), 0.02, -5)
    s.add("余韻", fo.drops(f"claw_drip{take}", 0.28, 7 + take * 2, 700, 2600, 0.4), 0.11, -8)
    return s


def charge_ready(take: int, sec: float) -> fo.Stack:
    s = fo.Stack(sec)
    small = bell.ring(bell.chest(), sec, 0.45, "ready")
    rise = 1.0 - np.exp(-core.time(sec) / 0.012)  # 打たずに、共鳴で鳴り出す
    s.add("本体", core.band(small, 1050, 9000, 3) * rise[:, None])
    s.add("当たり", fo.creak("ready_grip", 0.09, 120, (520, 1200, 2300)), 0.0, -13)
    s.add("余韻", fo.scrape("ready_air", 0.45, 3800, 6200, 1.12, 0.2), 0.04, -21)
    return s


# ── 命中。停止（軽 0.06 秒、重 0.10 秒）の間に当たりと本体が鳴り切り、動き出しと一緒に余韻が散る ──
def hit_light(take: int, sec: float) -> fo.Stack:
    freq, wet, spray, late = ((128, 0.7, -6, 0.050), (146, 0.5, -4, 0.042), (114, 0.85, -8, 0.060), (137, 0.6, -5, 0.036))[take]
    s = fo.Stack(sec)
    s.add("当たり", fo.knock(f"hl{take}", 700, 3600, 0.0035), 0.0, -4)
    s.add("本体", fo.thump(f"hl{take}", freq, 0.050, 2.1, 1.0, 1.8), 0.001, -1)
    s.add("本体", fo.cloth(f"hl{take}", 0.14, wet, 1, 260, 3400), 0.001, -4)
    s.add("余韻", fo.splash(f"hl{take}", 0.28, 1000, 3000, 0.035 + 0.008 * take, 0.6), 0.004, spray + 5)
    s.add("余韻", fo.drops(f"hl{take}", 0.24, 6 + take, 800, 2600, 0.35), late + 0.03, -13)
    return s


def hit_heavy(take: int, sec: float) -> fo.Stack:
    freq, crack, gap = ((70, 620, 0.034), (62, 520, 0.046), (79, 740, 0.026))[take]
    s = fo.Stack(sec)
    s.add("当たり", fo.knock(f"hh{take}", 400, 2800, 0.006), 0.0, -4)
    s.add("本体", fo.thump(f"hh{take}", freq, 0.105, 2.4, 1.0, 2.6), 0.001, -1)
    s.add("本体", fo.thump(f"hh_mid{take}", freq * 2.3, 0.055, 1.6, 1.0, 1.8), 0.002, -3)
    s.add("本体", fo.cloth(f"hh{take}", 0.20, 0.9, 2, 220, 3000), 0.002, -7)
    # 潮起きを覆う塩の殻が 2 か所で割れる（骨の音にしない）
    s.add("割れ", fo.snap(f"hh_a{take}", crack), 0.004, -2)
    s.add("割れ", fo.snap(f"hh_b{take}", crack * 1.36), gap, -5)
    s.add("余韻", fo.splash(f"hh{take}", 0.46, 700, 2600, 0.075, 0.8), 0.012, -3)
    s.add("余韻", fo.crumble(f"hh{take}", 0.40, 24, 1800, 5200, 0.35), 0.09, -20)
    return s


def hit_salt(take: int, sec: float) -> fo.Stack:
    freq, plate, early = ((190, 1500, 0.13), (222, 1820, 0.18), (165, 1240, 0.10))[take]
    s = fo.Stack(sec)
    s.add("当たり", fo.snap(f"hs{take}", plate, 0.12, 6), 0.0, -2)
    s.add("本体", fo.thump(f"hs{take}", freq, 0.034, 1.8, 1.0, 1.6), 0.006, -8)
    s.add("本体", fo.crumble(f"hs{take}", 0.36, 60, 2000, 7000, early, 1.2), 0.008, 0)
    s.add("余韻", fo.crumble(f"hs_fall{take}", 0.26, 16, 3000, 7000, 0.6, 1.0), 0.11, -10)
    return s


def hit_salt_heavy(take: int, sec: float) -> fo.Stack:
    freq, plates = ((90, (700, 980, 1420)), (80, (590, 1130, 1290)))[take]
    s = fo.Stack(sec)
    s.add("当たり", fo.knock(f"hsh{take}", 500, 4200, 0.005), 0.0, -4)
    s.add("本体", fo.thump(f"hsh{take}", freq, 0.090, 2.2, 1.0, 2.5), 0.002, -3)
    for i, (plate, at, db) in enumerate(zip(plates, (0.0, 0.022 + 0.01 * take, 0.055 + 0.018 * take), (0, -2, -4))):
        s.add("割れ", fo.snap(f"hsh{take}{i}", plate, 0.20, 10), at, db)
    s.add("本体", fo.crumble(f"hsh{take}", 0.50, 95, 1600, 6500, 0.16, 1.7), 0.008, 0)
    s.add("余韻", fo.crumble(f"hsh_fall{take}", 0.46, 30, 1100, 4200, 0.45, 2.2), 0.16, -9)
    return s


def hit_clear(take: int, sec: float) -> fo.Stack:
    tone = bell.Bell("clear", "D5", ring=2.0, beat=2.4, bright=1.5, metal=-8.0, thud=-30.0, levels={"hum": -8.0})
    s = fo.Stack(sec)
    s.add("本体", bell.ring(tone, sec, (0.75, 0.55)[take], f"clear{take}"))
    s.add("当たり", fo.clank(f"clear{take}", (3100, 2700)[take], 0.05, 4, 0.8), 0.0, -14)
    s.add("余韻", fo.scrape(f"clear{take}", 0.6, 4200, 7600, (1.2, 0.85)[take], 0.3), 0.03, -25)
    return s


# ── 盾 ─────────────────────────────────────────────
def block(take: int, sec: float) -> fo.Stack:
    plate, wood, second = ((720, 180, 0.031), (805, 196, 0.022), (640, 166, 0.040))[take]
    s = fo.Stack(sec)
    s.add("当たり", fo.knock(f"bl{take}", 1200, 5200, 0.0025), 0.0, -5)
    s.add("本体", fo.clank(f"bl{take}", plate, 0.26, 8, 1.0), 0.0, 0)
    s.add("本体", fo.thump(f"bl{take}", wood, 0.050, 1.5, 0.9, 1.8), 0.001, -5)
    s.add("本体", fo.clank(f"bl_rim{take}", plate * 1.9, 0.15, 5, 0.9), second, -7)
    s.add("余韻", fo.scrape(f"bl{take}", 0.16, 1500, 3400, 0.8, 0.8), 0.02, -13)
    s.add("余韻", fo.creak(f"bl_strap{take}", 0.18, 70, (330, 760, 1500)), 0.10, -20)
    return s


def guard_up(take: int, sec: float) -> fo.Stack:
    s = fo.Stack(sec)
    s.add("本体", fo.creak(f"gu{take}", 0.17, (88, 112)[take], ((360, 850, 1700), (430, 1010, 2050))[take], bend=(1.35, 0.8)[take]), 0.0, -3)
    s.add("本体", fo.cloth(f"gu{take}", 0.18, 0.1, (1, 2)[take], 350, 4200), 0.0, -4)
    s.add("当たり", fo.clank(f"gu{take}", (1450, 1730)[take], 0.06, 5, 0.6), (0.085, 0.060)[take], -5)
    s.add("余韻", fo.clank(f"gu_b{take}", (2100, 1880)[take], 0.05, 3, 0.5), (0.135, 0.150)[take], -14)
    return s


def guard_break(take: int, sec: float) -> fo.Stack:
    s = fo.Stack(sec)
    s.add("当たり", fo.knock("gb", 500, 4200, 0.006), 0.0, -3)
    s.add("本体", fo.thump("gb", 74, 0.14, 2.4, 1.0, 2.6), 0.001, -2)
    s.add("割れ", fo.snap("gb_a", 330, 0.26, 14), 0.0, 0)
    s.add("割れ", fo.snap("gb_b", 520, 0.20, 9), 0.048, -3)
    s.add("本体", fo.clank("gb", 430, 0.80, 9, 1.0), 0.002, -1)
    # 盾の縁が石を打って、間を詰めながらはねる
    for i, (at, db) in enumerate(((0.36, -9), (0.52, -12), (0.62, -15), (0.68, -18))):
        s.add("余韻", fo.clank(f"gb_fall{i}", 780 * (1 + 0.03 * i), 0.26, 7, 0.95), at, db)
    s.add("余韻", chest_stumble("gb", 0.9, ((0.0, 0.8), (0.085, 0.5), (0.21, 0.35))), 0.10, -9)
    return s


def parry_swing(take: int, sec: float) -> fo.Stack:
    pitch = (1.0, 1.2)[take]
    s = fo.Stack(sec)
    s.add("本体", fo.whoosh(f"ps{take}", warp([(0, 380), (0.09, 1000), (0.28, 520)], pitch),
                          [(0, 0.05), (0.04, 0.5), (0.09, 1.0), (0.15, 0.35), (0.28, 0.0)], 0.6, 0.5))
    s.add("当たり", fo.creak(f"ps{take}", 0.12, (105, 130)[take], (420, 990, 1900), bend=1.5), 0.0, -8)
    s.add("余韻", fo.clank(f"ps{take}", 1600 * pitch, 0.05, 4, 0.5), 0.13, -16)
    s.add("余韻", fo.cloth(f"ps{take}", 0.18, 0.15, 1), 0.08, -13)
    return s


# ── 受け流しの鐘。停止 0.18 秒の間に頭が立ち、動き出しても余韻が残る ───────────────
def parry_bell(note: str, take: int, sec: float) -> fo.Stack:
    s = fo.Stack(sec)
    # 打った音は別の層で足すので、鐘は胴の鳴りに力を寄せる
    voice = replace(bell.parry(note), metal=-5.0, thud=-30.0, bright=2.0, ring=6.5,
                    levels={"hum": -7.0, "prime": 0.0, "tierce": -1.0, "nominal": 1.0, "duodeciem": 1.0})
    tone = bell.ring(voice, sec, 1.0, "one")
    s.add("本体", fo.press(tone, 9 if note == "D4" else 6), 0.0, -3 if note == "D4" else -4)  # 頭の 0.18 秒を平らに保ち、当たりはこの上に立てる
    # 刃が盾の縁で弾ける「キン」。3〜5 kHz はこの音と合図の専用（audio.md 6.5）
    s.add("当たり", fo.clank("parry:" + note, 3350, 0.10, 4, 0.9, ratios=(1.0, 1.37, 1.92, 2.6)), 0.0, -5)
    s.add("当たり", fo.knock("parry:" + note, 1500, 7000, 0.002), 0.0, -6)
    s.add("重さ", fo.thump("parry:" + note, 98, 0.045, 1.9, 0.7, 2.0), 0.0, -7)
    s.add("余韻", fo.scrape("parry:" + note, 0.40, 3000, 5200, 1.35, 0.7), 0.012, -18)
    far = space.reverb(core.band(tone, 220, 5200), "town", 0.0, -120.0)[:core.samples(sec)]
    s.add("余韻", far, 0.0, -12)
    return s


parry, parry_2, parry_3 = (partial(parry_bell, note) for note in ("D4", "F4", "Eb4"))


def poise_break(take: int, sec: float) -> fo.Stack:
    dark = bell.Bell("poise", "D3", ring=7.0, beat=0.9, bright=-5.0, metal=-60.0, thud=-60.0, rough=0.006,
                     levels={"hum": 1.0, "nominal": -3.0, "tierce": 1.5})
    s = fo.Stack(sec)
    s.add("当たり", fo.knock("pb", 250, 1900, 0.008), 0.0, -7)
    s.add("本体", fo.thump("pb", 58, 0.18, 2.6, 0.8, 2.6), 0.001, 0)
    s.add("本体", bell.ring(dark, sec, 0.9, "one"), 0.0, -3)
    s.add("割れ", fo.crumble("pb", 0.5, 40, 1200, 4200, 0.2, 1.8), 0.02, -17)
    s.add("余韻", fo.cloth("pb", 0.45, 0.9, 2), 0.16, -17)
    return s


# ── 致命 ────────────────────────────────────────────
def crit_stab(take: int, sec: float) -> fo.Stack:
    freq, rise = ((66, 1.3), (74, 1.12))[take]
    s = fo.Stack(sec)
    s.add("当たり", fo.knock(f"cs{take}", 600, 4800, 0.004), 0.0, -4)
    s.add("本体", fo.thump(f"cs{take}", freq, 0.100, 2.6, 1.0, 2.6), 0.002, -2)
    s.add("本体", fo.cloth(f"cs{take}", 0.18, 1.0, 1, 240, 2800), 0.004, 0)
    s.add("本体", fo.scrape(f"cs{take}", 0.12 + 0.02 * take, 2100, 4600, rise, 0.7), 0.008, -3)
    s.add("割れ", fo.snap(f"cs{take}", 640 + 130 * take, 0.18, 8), 0.030, -3)
    s.add("余韻", fo.splash(f"cs{take}", 0.36, 600, 2400, 0.07, 0.9), 0.05, -5)
    return s


def crit_pull(take: int, sec: float) -> fo.Stack:
    s = fo.Stack(sec)
    s.add("当たり", fo.scrape("cp", 0.26, 1900, 4400, 1.4, 0.8), 0.0, -10)
    s.add("本体", fo.cloth("cp", 0.32, 1.0, 3, 200, 2600), 0.0, -7)
    s.add("本体", fo.creak("cp_suck", 0.24, 62, (300, 640, 1250), 0.5, 2.0), 0.02, -7)
    s.add("本体", fo.splash("cp", 0.55, 500, 2600, 0.10, 1.0), 0.20, -1)
    s.add("重さ", fo.thump("cp", 82, 0.09, 1.8, 0.9, 2.0), 0.205, -5)
    far = space.reverb(core.band(bell.ring(bell.great("D3"), sec, 0.7, "far"), 60, 900), "crypt", -3.0, -8.0)
    s.add("余韻", far[:core.samples(sec)], 0.20, -5)
    s.add("余韻", fo.drops("cp", 1.1, 14, 450, 1700, 0.35), 0.45, -14)
    return s


def evade(take: int, sec: float) -> fo.Stack:
    pitch, cut = ((1.0, 0.20), (0.82, 0.22))[take]
    s = fo.Stack(sec)
    # 逆向きの包絡: 吸い込まれるように強まり、すぐ抜ける
    s.add("本体", fo.whoosh(f"ev{take}", warp([(0, 1500), (cut, 4200), (0.29, 5200)], pitch),
                          [(0, 0.02), (cut * 0.6, 0.25), (cut * 0.92, 1.0), (cut + 0.03, 0.2), (0.29, 0.0)], 0.45, 0.3))
    s.add("重さ", fo.whoosh(f"ev_low{take}", warp([(0, 420), (cut, 900), (0.29, 600)], pitch),
                          [(0, 0.05), (cut * 0.85, 1.0), (cut + 0.04, 0.2), (0.29, 0.0)], 0.5), 0.0, -10)
    s.add("余韻", fo.cloth(f"ev{take}", 0.12, 0.0, 1, 500, 5000), cut - 0.03, -12)
    return s


# ── 被弾。声の代わりに胸の割れた小鐘が乱れる ───────────────────────────
def chest_stumble(name: str, seconds: float, touches: tuple[tuple[float, float], ...]) -> np.ndarray:
    """胸の小鐘が、体の揺れで不ぞろいに触れる。前の鳴りは次の触れで半分止まる。"""
    out = np.zeros((core.samples(seconds), 2))
    for i, (at, force) in enumerate(touches):
        start = core.samples(at)
        out[start:] *= 0.5 + 0.5 * np.exp(-np.arange(len(out) - start) / core.SR / 0.01)[:, None]
        out[start:] += bell.ring(bell.chest(), seconds, force, f"{name}{i}")[:len(out) - start]
    return out


def hurt_light(take: int, sec: float) -> fo.Stack:
    touches = (((0.0, 0.8), (0.115, 0.5)), ((0.0, 0.6), (0.075, 0.8)), ((0.0, 0.9), (0.165, 0.35)))[take]
    s = fo.Stack(sec)
    s.add("本体", chest_stumble(f"hurt{take}", sec, touches), 0.004, 0)
    s.add("当たり", fo.knock(f"hu{take}", 300, 2400, 0.006), 0.0, -7)
    s.add("本体", fo.thump(f"hu{take}", (120, 134, 108)[take], 0.050, 1.8, 0.8, 1.6), 0.0, -4)
    s.add("余韻", fo.cloth(f"hu{take}", 0.32, 0.45, 2), 0.01, -9)
    return s


def hurt_heavy(take: int, sec: float) -> fo.Stack:
    touches = (((0.0, 1.0), (0.09, 0.55), (0.27, 0.8), (0.36, 0.35), (0.62, 0.45)),
               ((0.0, 0.9), (0.15, 0.8), (0.22, 0.4), (0.47, 0.65), (0.79, 0.3)))[take]
    s = fo.Stack(sec)
    s.add("本体", chest_stumble(f"hurt_h{take}", sec, touches), 0.004, -1)
    s.add("当たり", fo.knock(f"huh{take}", 250, 2600, 0.008), 0.0, -5)
    s.add("本体", fo.thump(f"huh{take}", (60, 68)[take], 0.14, 2.3, 0.8, 2.5), 0.0, 0)
    s.add("本体", fo.clank(f"huh{take}", (520, 460)[take], 0.20, 6, 0.55), 0.002, -13)
    s.add("余韻", fo.cloth(f"huh{take}", 0.55, 0.5, 3), 0.02, -9)
    return s


# ── 倒した・得た ───────────────────────────────────────
def enemy_down(take: int, sec: float) -> fo.Stack:
    note, fall = (("G2", 0.34), ("E2", 0.42))[take]
    gen = core.rng(f"down{take}")
    s = fo.Stack(sec)
    fade = np.exp(-core.time(0.8) / 0.20)[:, None]
    s.add("本体", ins.voices(note, 0.8, f"down{take}", "o", "u", 4, 0.05, 0.4, 0.5) * fade, 0.0, -5)
    sigh = core.noise(gen, 0.7) * core.swell(0.7, 0.12, 0.5)  # 声が雑音だけになって抜ける
    s.add("本体", core.resonate(sigh, 620 - 90 * take, 260) + 0.5 * core.resonate(sigh, 1500, 500), 0.05, -6)
    s.add("当たり", fo.cloth(f"down{take}", 0.40, 1.0, 2, 180, 2400), fall - 0.06, -3)
    s.add("当たり", fo.thump(f"down{take}", 88 - 10 * take, 0.08, 1.7, 0.9, 1.8), fall, -2)
    s.add("本体", fo.splash(f"down{take}", 0.75, 500, 2700, 0.13, 1.0), fall + 0.01, 0)
    s.add("余韻", fo.drops(f"down{take}", 0.65, 14, 500, 2000, 0.4), fall + 0.12, -11)
    return s


def echo_gain(take: int, sec: float) -> fo.Stack:
    def tone(note: str) -> bell.Bell:
        return bell.Bell("echo:" + note, note, ring=2.6, beat=1.6, bright=-3.0, metal=-24.0, thud=-40.0, levels={"hum": -4.0})
    gap = (0.13, 0.19)[take]
    s = fo.Stack(sec, stereo=True)
    s.add("本体", core.fade_edges(bell.ring(tone("D6"), sec, (0.45, 0.3)[take], f"e{take}"), 0.006, 0.01), 0.0, 0)
    s.add("本体", core.fade_edges(bell.ring(tone("A6"), sec, 0.35, f"e{take}"), 0.006, 0.01), gap, (-5, -3)[take])
    s.add("当たり", fo.whoosh(f"echo{take}", [(0, 1200), (0.25, 3200), (0.5, 2400)], [(0, 0.05), (0.14, 1.0), (0.5, 0.0)], 0.5, 0.3), 0.0, -17)
    far = space.reverb(bell.ring(tone("D6"), 0.8, 0.35, f"far{take}"), "crypt", 0.0, -120.0)[:core.samples(sec)]
    s.add("余韻", far, 0.02, -13)
    return s


# ── 合図。聞けば避けられる音 ──────────────────────────────────
def cue_unguardable(take: int, sec: float) -> fo.Stack:
    """重い金具がきしんで、うなり出す。0.1 秒で立ち上がり、300〜700 Hz のざらつきで場所が分かる。"""
    t = core.time(sec)
    env = (np.minimum(t / 0.10, 1.0) ** 1.4) * np.where(t < 0.45, 1.0, np.exp(-(t - 0.45) / 0.16))
    gen = core.rng("cue_u")
    s = fo.Stack(sec)
    growl = fo.creak("cue_u", sec, 95, (210, 360, 520, 690), 0.10, 0.90, 0.22)
    s.add("本体", fo.drive(growl, 2.2) * env, 0.0, 0)
    rasp = core.band(gen.standard_normal(len(t)), 300, 700, 2) * np.clip(0.5 + 0.9 * core.drift(gen, len(t), 47.0), 0.0, None)
    s.add("ざらつき", rasp * env, 0.0, 0)
    body = sum(np.sin(2 * np.pi * np.cumsum(95 * r * (1 - 0.06 * t / sec) * (1 + 0.012 * core.drift(gen, len(t), 14.0))) / core.SR) * a
               for r, a in ((1.0, 1.0), (2.03, 0.55)))
    s.add("重さ", fo.drive(body, 1.8) * env, 0.0, -10)
    s.add("当たり", fo.scrape("cue_u", 0.30, 700, 1500, 0.8, 0.9), 0.0, -14)
    return s


def cue_parry(take: int, sec: float) -> fo.Stack:
    """刃が光る「チィン」。2 本だけの高い鳴り。鐘と間違えないよう、低い響きと長い余韻を付けない。"""
    s = fo.Stack(sec)
    for i, (freq, db) in enumerate(((3400, 0), (4600, -2))):
        s.add("本体", fo.clank(f"cue_p{i}", freq, 0.34, 1, 0.9, sec, ratios=(1.0,)), 0.0, db)
    s.add("当たり", fo.knock("cue_p", 2800, 7000, 0.0015), 0.0, -8)
    s.add("余韻", fo.scrape("cue_p", 0.24, 3200, 5000, 1.10, 0.3), 0.004, -13)
    return s


CUE, WEIGHTY = {"duck": [-4, 0.6, 0.3]}, {"duck": [-6, 0.8, 0.6]}  # audio.md 6.6
RING = {"duck": [-4, 0.6, 0.4]}
RECIPES: dict[str, Recipe] = {
    "swing_sword": Recipe(swing_sword), "swing_cleaver": Recipe(swing_cleaver, 0.1), "swing_spear": Recipe(swing_spear),
    "swing_claw": Recipe(swing_claw), "charge_ready": Recipe(charge_ready, 0.2),
    "hit_light": Recipe(hit_light), "hit_heavy": Recipe(hit_heavy, 0.1), "hit_salt": Recipe(hit_salt),
    "hit_salt_heavy": Recipe(hit_salt_heavy, 0.1), "hit_clear": Recipe(hit_clear, 0.3, 0.0),
    "block": Recipe(block, 0.1), "guard_up": Recipe(guard_up), "guard_break": Recipe(guard_break, 0.2),
    "parry_swing": Recipe(parry_swing), "parry": Recipe(parry, 0.6, extra=RING, press=2), "parry_2": Recipe(parry_2, 0.6, extra=RING, press=2),
    "parry_3": Recipe(parry_3, 0.6, extra=RING, press=2), "poise_break": Recipe(poise_break, 0.6, extra=WEIGHTY, press=3),
    "crit_stab": Recipe(crit_stab, 0.1, extra=WEIGHTY), "crit_pull": Recipe(crit_pull, 0.5), "evade": Recipe(evade, 0.04),
    # 鐘が主役の音は、高さを揺らさない（audio.md 4 章）
    "hurt_light": Recipe(hurt_light, 0.3, 0.0), "hurt_heavy": Recipe(hurt_heavy, 0.4, 0.0),
    "enemy_down": Recipe(enemy_down, 0.25), "echo_gain": Recipe(echo_gain, 0.4, 0.0),
    "cue_unguardable": Recipe(cue_unguardable, 0.1, extra=CUE), "cue_parry": Recipe(cue_parry, 0.08, extra=CUE),
}
SAMPLE = ["swing_sword", "hit_light", "swing_cleaver", "hit_salt_heavy", "block", "guard_break", "parry", "crit_stab"]
PICTURES = {
    "swings": ["swing_sword_a", "swing_cleaver_a", "swing_spear_a", "swing_claw_a", "evade_a"],
    "hits": ["hit_light_a", "hit_heavy_a", "hit_salt_a", "hit_salt_heavy_a", "crit_stab_a"],
    "shield": ["block_a", "guard_up_a", "guard_break", "parry_swing_a", "crit_pull"],
    "bells": ["parry", "parry_2", "parry_3", "poise_break", "hit_clear_a"],
    "body": ["hurt_light_a", "hurt_heavy_a", "enemy_down_a", "echo_gain_a", "charge_ready"],
    "cues": ["cue_unguardable", "cue_parry"],
}

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(sheet.run("AUD-2", RECIPES, OUT, SAMPLE, PICTURES, sys.argv[1:]))
