"""鐘割りと大型の音 8 ID（audio.md 4.4、行 AUD-6）。書き出しは sfx_deep.py が行う。

王に雇われた石工が、最後に割った鐘を背負っている。体のどの音にも、同じ割れ鐘が小さく混じる。
割れ鐘は E3 と、半音の半分だけ外れた F3 の 2 つが一緒に鳴る。大鐘の 4 音（D・F・E♭・B♭）のどれとも合わない。
"""

from __future__ import annotations

from dataclasses import replace

import numpy as np

import sfx_body
from kos import bell, core, foley as fo, instruments as ins, throat as th
from sfx_bells import mono, soft_start
from sfx_foes import groan, low_voice, shaped, surge

SOUR = core.shift(core.hz("F3"), 0.5)  # ずれた F3。F とも F♯ とも 50 セント離れる
# 名前で鋳型（うなりの相方の高さ）が決まる。強い倍音が 4 音のどれにも寄らない物を、14 個の中から選んだ
BROKEN = bell.Bell("breaker6", "E3", ring=18.0, beat=1.6, bright=-2.0, metal=-14.0, thud=-6.0, crack=0.9, rough=0.012,
                   levels={"hum": -3.0, "prime": 1.0})
HALF = replace(BROKEN, name="breaker_half6", note=SOUR, ring=12.0)  # 割れ目の向こう側


def broken(name: str, seconds: float, force: float) -> np.ndarray:
    """割れ鐘 1 打。割れ目の両側が、違う高さで鳴る。"""
    return mono(bell.ring(BROKEN, seconds, force, name) + 0.62 * bell.ring(HALF, seconds, force, name))


def muffled(name: str, seconds: float, top: float, fall: float, force: float = 0.4) -> np.ndarray:
    """背中に押さえられた割れ鐘。鳴りかけて止まる。"""
    x = core.band(broken(name, seconds, force), 60, top, 1)
    return x * np.exp(-np.arange(len(x)) / core.SR / fall)


def chain(name: str, count: int, seconds: float, pitch: float = 1.0) -> np.ndarray:
    """吊り鎖の環が、順に張る。間が詰まり、後ほど強い。"""
    page, gen = core.Canvas(seconds), core.rng("chain:" + name)
    for i in range(count):
        at = (seconds - 0.12) * (i / count) ** 0.75
        page.add(fo.clank(f"{name}{i}", 430 * pitch * gen.uniform(0.92, 1.12), 0.09, 5, 0.4), at, -9 + 9 * i / count)
    return page.data.mean(axis=1)


def rubble(name: str, seconds: float, count: int, early: float = 0.2) -> np.ndarray:
    """石の破片。塩の粒より低く、重い。"""
    return fo.crumble("rubble:" + name, seconds, count, 500, 2600, early, 3.2)


def breaker_idle(take: int, sec: float) -> fo.Stack:
    k, first, second = ((1.0, 0.30, 1.35), (0.92, 0.55, 1.15), (1.06, 0.20, 1.60))[take]
    s = fo.Stack(sec)
    for i, (at, db) in enumerate(((first, 0), (second, -5))):
        s.add("鐘", muffled(f"ki{take}{i}", 0.8, 760, 0.17), at, db)
        s.add("当たり", fo.thump(f"ki{take}{i}", 112 * k, 0.05, 1.3, 1.2, 1.3), at, db - 5)
    s.add("綱", groan(f"ki{take}", 13 * k, 0.8, [(0, 0.2), (0.3, 1.0), (0.7, 0.0)], (210, 470, 900)), first + 0.25, -8)
    s.add("息", low_voice(f"ki{take}", [(0, 52 * k), (1.0, 46 * k)], [(0, 0.0), (0.4, 1.0), (1.2, 0.0)], [(0, 0.1), (1.2, 0.0)], 0.3, 1.3, 900), 0.75, -9)
    return s


def breaker_alert(take: int, sec: float) -> fo.Stack:
    """体を起こすと背の鐘が内側で鳴り出し、低い声が付いてくる。声は上がり切らずに止まる。"""
    s = fo.Stack(sec)
    s.add("当たり", fo.thump("ka", 74, 0.09, 1.5, 1.1, 1.7), 0.0, -4)
    s.add("鐘", core.band(soft_start(broken("ka", 1.55, 0.6), 0.09), 60, 1500, 1), 0.02, 0)
    s.add("鎖", chain("ka", 5, 0.42, 0.9), 0.06, -10)
    s.add("声", low_voice("ka", [(0, 48), (0.5, 62), (1.1, 55)], [(0, 0.0), (0.3, 0.9), (0.6, 1.0), (1.15, 0.0)], [(0, 0.05), (0.5, 0.4), (1.1, 0.1)], 0.25, 0.8, 1200), 0.28, 0)
    return s


def breaker_windup(take: int, sec: float) -> fo.Stack:
    """鎖が張り切り、低い声が 0.62 秒まで上がって止む（いちばん早い判定が 0.70 秒）。後は張った綱だけ。"""
    k, count = ((1.0, 7), (0.9, 6))[take]
    s = fo.Stack(sec)
    s.add("鎖", chain(f"kw{take}", count, 0.62, k), 0.0, -3)
    s.add("声", low_voice(f"kw{take}", [(0, 50 * k), (0.58, 88 * k)], [(0, 0.2), (0.15, 0.7), (0.50, 1.0), (0.62, 0.0)], [(0, 0.0), (0.58, 0.55)], 0.2, 0.7, 1300), 0.0, 0)
    s.add("綱", groan(f"kw{take}", 22 * k, 2.4, [(0, 0.3), (0.45, 1.0), (0.60, 0.0)], (240 * k, 540 * k, 1100 * k), 0.16), 0.02, -4)
    s.add("鐘", muffled(f"kw{take}", 0.45, 900, 0.12), 0.04, -8)
    s.add("張り", groan(f"kw_hold{take}", 9, 1.0, [(0, 1.0), (0.30, 0.0)], (240 * k, 540 * k, 1100 * k), 0.2), 0.66, -13)
    return s


def breaker_hurt(take: int, sec: float) -> fo.Stack:
    k = (1.0, 0.9, 1.1)[take]
    s = fo.Stack(sec)
    s.add("体", fo.thump(f"kh{take}", 66 * k, 0.08, 1.5, 1.4, 1.9), 0.0, 0)
    s.add("革", fo.cloth(f"kh{take}", 0.26, 0.7, 1, 140, 1300), 0.0, -4)
    s.add("粉", rubble(f"kh{take}", 0.4, 12), 0.03, -10)
    s.add("鐘", muffled(f"kh{take}", 0.5, 1000, 0.10), 0.05 + 0.015 * take, -5)
    s.add("息", core.band(th.sigh(f"kh{take}", [(0, 0.7), (0.05, 1.0), (0.30, 0.0)], [(0, 520 * k), (0.30, 260 * k)], 0.25, 0.7), None, 1200), 0.03, -6)
    return s


def breaker_die(take: int, sec: float) -> fo.Stack:
    """膝 0.62・0.80 秒、鐘が床へ 1.56 秒。鳴りは breaker_toll が同時に受け持つので、ここは当たりと割れと転がりだけ。"""
    s = fo.Stack(sec)
    s.add("声", low_voice("kd", [(0, 70), (0.3, 62), (1.3, 42)], [(0, 0.4), (0.12, 1.0), (0.6, 0.5), (1.35, 0.0)], [(0, 0.4), (1.3, 0.0)], 0.2, 1.1, 1000), 0.0, -4)
    for i, (at, db) in enumerate(((0.62, -5), (0.80, -3))):
        s.add("膝", fo.thump(f"kd{i}", 56 + 6 * i, 0.10, 1.7, 1.2, 2.0), at, db)
        s.add("膝", rubble(f"kd{i}", 0.45, 18), at, db - 9)
    s.add("鎖", chain("kd", 6, 0.55, 0.85), 1.0, -12)
    s.add("鐘が落ちる", fo.thump("kd_bell", 46, 0.16, 2.0, 1.1, 2.4), 1.56, 0)
    s.add("鐘が落ちる", fo.clank("kd_bell", 208, 0.45, 8, 0.45), 1.56, -5)
    s.add("割れ", fo.snap("kd_bell", 480, 0.22, 12), 1.57, -4)
    s.add("割れ", rubble("kd_bell", 0.9, 44, 0.25), 1.58, -7)
    at, gap, db = 1.90, 0.23, -9.0
    for i in range(6):  # 縁で転がり、間が詰まって止まる
        s.add("転がる", fo.clank(f"kd_roll{i}", 236 + 9 * i, 0.12, 6, 0.35), at, db)
        s.add("転がる", fo.thump(f"kd_roll{i}", 92, 0.03, 1.3, 1.1, 1.2), at, db - 3)
        at, gap, db = at + gap, gap * 0.76, db - 2.0
    s.add("転がる", sfx_body.grind("kd", 0.85, 130, 700, 0.12), 1.85, -12)
    return s


def breaker_toll(take: int, sec: float) -> fo.Stack:
    """合わない 2 つの高さが喧嘩して、びびりながら早く死ぬ。輪が広がる間（0.8 秒）、低い空気が押す。"""
    s = fo.Stack(sec)
    s.add("鐘", broken("kt", sec, 1.0), 0.0, 0)
    s.add("打", fo.thump("kt", 58, 0.14, 1.8, 1.0, 2.0), 0.0, -4)
    s.add("割れ", fo.clank("kt", 390, 0.22, 7, 0.5), 0.002, -9)
    s.add("押し", surge("kt", [(0, 110), (0.3, 210), (0.85, 120)], [(0, 0.3), (0.10, 1.0), (0.45, 0.6), (0.85, 0.0)], 0.6), 0.02, -7)
    return s


def swing_giant(take: int, sec: float) -> fo.Stack:
    """判定は 0.03〜0.28 秒、叩きつけは 0.18 秒に床へ。山は 0.15 秒。"""
    k = (1.0, 0.87)[take]
    s = fo.Stack(sec)
    s.add("本体", fo.whoosh(f"kg{take}", [(0, 130 * k), (0.15, 500 * k), (0.32, 330 * k), (0.68, 130 * k)], [(0, 0.2), (0.07, 0.6), (0.15, 1.0), (0.26, 0.6), (0.68, 0.0)], 0.55, 0.7), 0.0, 0)
    s.add("押し", fo.whoosh(f"kg_low{take}", [(0, 92), (0.16, 160 * k), (0.5, 95)], [(0, 0.2), (0.15, 1.0), (0.28, 0.5), (0.5, 0.0)], 0.5, 0.9), 0.0, -2)
    s.add("柄", groan(f"kg{take}", 40, 0.6, [(0, 1.0), (0.12, 0.5), (0.24, 0.0)], (190 * k, 430 * k, 880 * k)), 0.0, -9)
    return s


def slam_ground(take: int, sec: float) -> fo.Stack:
    k = (1.0, 0.91, 1.08)[take]
    s = fo.Stack(sec)
    s.add("当たり", fo.knock(f"ks{take}", 220, 2400, 0.009), 0.0, -4)
    s.add("鼓", ins.drum(f"ks{take}", 40 * k, 1.1, 1.0, 0.3, 1.3).reshape(-1), 0.0, 0)
    s.add("打", fo.thump(f"ks{take}", 58 * k, 0.13, 2.0, 1.2, 2.4), 0.0, 0)
    s.add("割れ", fo.snap(f"ks{take}", 430 * k, 0.2, 12), 0.004, -5)
    s.add("破片", rubble(f"ks{take}", 1.1, 58, 0.22), 0.03, -5)
    s.add("破片", shaped(sfx_body.grind(f"ks{take}", 0.8, 150 * k, 900, 0.05), [(0, 1.0), (0.8, 0.0)]), 0.05, -8)
    return s
