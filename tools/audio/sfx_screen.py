"""画面の音 17（audio.md 4.6、行 AUD-4b）。小さな真鍮・木・布・水だけで作る。書き出しは sfx_world.py が行う。

鐘は高い方の D・F・A だけ。3〜5 kHz は合図と受け流しの場所なので、鐘の明るい倍音を引いておく。
"""

from __future__ import annotations

from dataclasses import replace

import numpy as np

from kos import bell, core, foley as fo, space, throat as th
from sfx_bells import cast, cut, soft_start
from sfx_body import plank


def brass(note: str, ring: float = 2.2, bright: float = -5.0, metal: float = -34.0) -> bell.Bell:
    """手のひらに乗る真鍮の鐘。"""
    return bell.Bell("ui:" + note, note, ring=ring, beat=1.1, bright=bright, metal=metal, thud=-26.0, rough=0.006,
                     levels={"hum": 0.0, "nominal": -7.0, "tierce": -9.0, "duodeciem": -5.0})


def held(x: np.ndarray, at: float, hand: float) -> np.ndarray:
    """at 秒に、手で止める。"""
    t = np.arange(len(x)) / core.SR
    return x * np.where(t < at, 1.0, np.exp(-np.maximum(t - at, 0.0) / hand))[:, None]


def ui_move(take: int, sec: float) -> fo.Stack:
    """連打される音。打つ音を持たず、木の爪が縁に触れるだけ。"""
    s = fo.Stack(sec, stereo=True)
    s.add("縁", soft_start(held(bell.ring(brass("A6", 1.0, -9.0, -60.0), sec, (0.4, 0.32)[take], f"m{take}"), 0.0, (0.020, 0.024)[take]), 0.0012), 0.0, -3)
    s.add("爪", plank(f"ui_m{take}", (3.1, 2.8)[take], 0.010), 0.0, -4)
    return s


def ui_accept(take: int, sec: float) -> fo.Stack:
    s = fo.Stack(sec, stereo=True)
    s.add("鐘", bell.ring(brass("D5", 2.6), sec, 0.7, "accept"), 0.0, 0)
    s.add("木", plank("ui_a", 1.9, 0.016), 0.0, -10)
    return s


def ui_cancel(take: int, sec: float) -> fo.Stack:
    """高い F から低い A へ下りて閉じる。手で止めず、短い鐘が自分で消える。決定（D5 の 1 打）とは、始まりの高さも形も違う。"""
    s = fo.Stack(sec, stereo=True)
    s.add("鐘", soft_start(bell.ring(brass("F5", 0.55, -8.0, -46.0), sec, 0.5, "cancel1"), 0.002), 0.0, -6)
    s.add("鐘", soft_start(bell.ring(brass("A4", 0.95, -6.0, -46.0), sec - 0.07, 0.6, "cancel2"), 0.004), 0.07, 0)
    s.add("木", plank("ui_c", 1.3, 0.014), 0.07, -14)
    return s


def ui_tab(take: int, sec: float) -> fo.Stack:
    k = (1.0, 0.88)[take]
    s = fo.Stack(sec, stereo=True)
    s.add("綱", core.band(fo.creak(f"ui_t{take}", 0.17, 82 * k, (390 * k, 820 * k, 1500 * k), 0.3, 1.4, 0.18), None, 2600, 1) * core.swell(0.17, 0.03, 0.08), 0.0, 0)
    s.add("木", plank(f"ui_t{take}", 1.6 * k, 0.018), 0.150, -5)
    return s


def ui_slide(take: int, sec: float) -> fo.Stack:
    """しずく 1 つ。高さが少しずつ違う。"""
    s = fo.Stack(sec, stereo=True)
    s.add("しずく", drip((820, 930, 740)[take], 0.016, 9.0, sec), 0.0, 0)
    s.add("水面", fo.knock(f"ui_s{take}", 500, 2200, 0.002), 0.0, -18)
    return s


def drip(freq: float, life: float, climb: float, seconds: float) -> np.ndarray:
    """水に閉じこめられた泡が、縮みながら高くなって消える。胴鳴りを重ねて、裸の正弦波にしない。"""
    t = core.time(seconds)
    out = np.zeros(len(t))
    for ratio, level, last in ((1.0, 1.0, 1.0), (1.62, 0.28, 0.6), (0.52, 0.22, 1.3)):
        out += level * np.sin(2 * np.pi * np.cumsum(freq * ratio * (1 + climb * t)) / core.SR) * np.exp(-t / (life * last))
    return out * (1 - np.exp(-t / 0.0012))


def ui_denied(take: int, sec: float) -> fo.Stack:
    s = fo.Stack(sec, stereo=True)
    broken = bell.Bell("ui_broken", "D4", ring=1.6, beat=3.0, bright=-7.0, metal=-40.0, thud=-10.0, crack=0.9, rough=0.02, levels={"hum": -3.0})
    s.add("割れ鐘", core.band(held(bell.ring(broken, sec, 0.6, "no"), 0.10, 0.06), None, 2200), 0.0, 0)
    s.add("木", fo.thump("ui_n", 128, 0.030, 1.2, 0.9, 1.4), 0.0, -5)
    return s


def water_door(name: str, sec: float, opening: bool) -> fo.Stack:
    """水面をくぐる。沈む時は高い音から閉じ、出る時は高い音まで開く。"""
    s = fo.Stack(sec, stereo=True)
    path = [(0, 1500), (0.12, 900), (sec, 240)] if opening else [(0, 260), (0.20, 800), (sec, 1700)]
    force = [(0, 0.2), (0.07, 1.0), (0.24, 0.45), (sec, 0.0)] if opening else [(0, 0.15), (0.20, 1.0), (0.29, 0.4), (sec, 0.0)]
    s.add("水", fo.whoosh(name, path, force, 0.55, 0.8), 0.0, 0)
    s.add("泡", fo.drops(name, sec * 0.8, 9, 260 if opening else 420, 900 if opening else 1500, 0.35), 0.05 if opening else 0.18, -8)
    tone = held(bell.ring(brass("D5" if opening else "A5", 1.4, -9.0, -60.0), sec, 0.3, name), 0.12, 0.09)
    s.add("真鍮", soft_start(tone, 0.02), 0.0 if opening else 0.16, -11)
    return s


def ui_open(take: int, sec: float) -> fo.Stack:
    return water_door("ui_o", sec, True)


def ui_close(take: int, sec: float) -> fo.Stack:
    return water_door("ui_x", sec, False)


def ui_text(take: int, sec: float) -> fo.Stack:
    s = fo.Stack(sec, stereo=True)
    s.add("しずく", drip((610, 690, 550, 760)[take], 0.009, 7.0, sec), 0.0, 0)
    return s


def ui_level_up(take: int, sec: float) -> fo.Stack:
    s = fo.Stack(sec, stereo=True)
    low, high = bell.ring(brass("D5", 4.0), sec, 0.7, "lv"), bell.ring(brass("A5", 4.0), sec - 0.24, 0.7, "lv")
    s.add("鐘", low, 0.0, -2)
    s.add("鐘", high, 0.24, 0)
    s.add("響き", cut(space.reverb(high, "crypt", 0.0, -120.0), sec - 0.24), 0.24, -10)
    s.add("息", th.sigh("lv", [(0, 0.0), (0.30, 1.0), (0.9, 0.0)], [(0, 500), (0.35, 1300), (0.9, 800)], 0.2), 0.0, -18)
    return s


def ui_trade(take: int, sec: float) -> fo.Stack:
    s = fo.Stack(sec, stereo=True)
    for i, (at, note, db) in enumerate((((0.0, "A5", 0), (0.075, "D6", -3), (0.19, "F5", -5)), ((0.0, "D6", -2), (0.095, "A5", 0), (0.17, "F5", -6)))[take]):
        piece = held(bell.ring(brass(note, 1.3, -6.0, -22.0), sec - at, 0.6, f"tr{take}{i}"), 0.05, 0.07)
        s.add("鐘片", core.pan(piece.mean(axis=1), (-0.25, 0.2, 0.0)[i]), at, db)
        s.add("鐘片", fo.clank(f"tr{take}{i}", 980 + 160 * i, 0.05, 4, 0.35), at, db - 9)
    s.add("布", fo.cloth(f"tr{take}", 0.25, 0.1, 2, 260, 1900), 0.05, -13)
    return s


def ui_forge(take: int, sec: float) -> fo.Stack:
    s = fo.Stack(sec, stereo=True)
    for i, (at, db) in enumerate(((0.0, -4), (0.3, -2), (0.6, 0))):
        s.add("槌", fo.thump(f"fg{i}", 122 + 5 * i, 0.045, 1.5, 0.9, 1.9), at, db)
        s.add("金床", fo.clank(f"fg{i}", 860 + 35 * i, 0.24, 6, 0.45), at, db - 6)
    done = bell.ring(brass("A5", 4.5), sec - 0.9, 0.75, "fg")
    s.add("鐘", done, 0.9, -1)
    s.add("響き", cut(space.reverb(done, "crypt", 0.0, -120.0), sec - 0.9), 0.9, -11)
    return s


def ui_item(take: int, sec: float) -> fo.Stack:
    s = fo.Stack(sec, stereo=True)
    s.add("水", fo.whoosh("ui_i", [(0, 320), (0.26, 1300)], [(0, 0.2), (0.20, 1.0), (0.34, 0.0)], 0.5, 0.8), 0.0, -7)
    s.add("しずく", fo.drops("ui_i", 0.8, 13, 480, 1700, 0.35), 0.20, -11)
    tone = bell.ring(brass("A6", 2.6, -9.0, -46.0), sec - 0.26, 0.5, "it")
    s.add("鐘", tone, 0.26, 0)
    s.add("響き", cut(space.reverb(tone, "crypt", 0.0, -120.0), sec - 0.26), 0.26, -10)
    return s


def ui_banner(take: int, sec: float) -> fo.Stack:
    s = fo.Stack(sec, stereo=True)
    far = bell.Bell("ui_far", "D4", ring=6.5, beat=0.25, bright=-9.0, metal=-60.0, thud=-34.0, levels={"hum": -9.0, "prime": 2.0, "tierce": -8.0, "nominal": -4.0})
    tone = core.band(soft_start(bell.ring(far, sec, 0.5, "bn"), 0.03), None, 900)
    s.add("鐘", cut(space.reverb(tone, "tower", -9.0), sec), 0.0, 0)
    return s


def ui_death(take: int, sec: float) -> fo.Stack:
    """鳴った鐘を、0.9 秒で手が止める。止めた手の音の後は、部屋の響きだけ。"""
    s = fo.Stack(sec, stereo=True)
    tone = held(bell.ring(replace(cast("D3"), metal=-24.0, bright=-3.0), sec, 0.9, "death"), 0.9, 0.035)
    s.add("鐘", tone, 0.0, 0)
    s.add("打", fo.thump("death", 52, 0.16, 1.7, 0.8, 2.0), 0.0, -6)
    s.add("手", fo.thump("death_hand", 96, 0.045, 1.2, 1.2, 1.4), 0.89, -14)
    s.add("手", fo.cloth("death", 0.16, 0.4, 1, 200, 1400), 0.88, -15)
    s.add("響き", cut(space.reverb(core.band(tone, 60, 1300), "crypt", 0.0, -120.0), sec), 0.0, -12)
    return s


def ui_art_ready(take: int, sec: float) -> fo.Stack:
    s = fo.Stack(sec, stereo=True)
    s.add("鐘", bell.ring(brass("D6", 1.6, -8.0, -46.0), sec, 0.45, "ar"), 0.0, 0)
    s.add("舌", bell.ring(brass("D6", 1.6, -8.0, -46.0), sec - 0.09, 0.3, "ar2"), 0.09, -8)
    return s


def ui_no_stamina(take: int, sec: float) -> fo.Stack:
    k = (1.0, 0.86)[take]
    s = fo.Stack(sec, stereo=True)
    s.add("息", core.band(th.sigh(f"ns{take}", [(0, 0.3), (0.05, 1.0), (0.19, 0.0)], [(0, 900 * k), (0.19, 480 * k)], 0.1), None, 2600), 0.0, 0)
    s.add("布", fo.cloth(f"ns{take}", 0.17, 0.4, 1, 220, 1700), 0.01, -3)
    return s
