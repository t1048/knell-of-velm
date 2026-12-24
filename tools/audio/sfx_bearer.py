"""灯持ちと火の音 11 ID と、灯持ちの足（audio.md 4.2・4.4、行 AUD-6）。書き出しは sfx_deep.py が行う。

体は、布越しの長い息と提灯の金具。声は出さない。技は時間の形で分ける。
- 投げる: 金具は鳴らず、低い息が 1 回で広がって遠ざかる。
- 撒く: 粘る水が先に落ち、0.15 秒後（火だまりが出る時刻）に着火して、終わりへ向けて太くなる。防げない合図も重なる。
- 振る: 金具の軋み → 速い風切り → 金具の返り。いちばん短い。
"""

from __future__ import annotations

import numpy as np

import ambience
from kos import core, foley as fo, throat as th
from sfx_foes import leather, shaped

LAMP = (1.0, 1.47, 2.13, 3.6)  # 薄い鉄の枠と釣り手


def flicker(name: str, n: int, turns: int, depth: float) -> np.ndarray:
    """輪になる炎のゆらぎ。1 周に turns 回、強さがばらばらに変わる。"""
    knots = core.rng("flicker:" + name).standard_normal(turns)
    x = np.interp(np.arange(n) / n * turns, np.arange(turns + 1), np.append(knots, knots[0]))
    return np.clip(1.0 + depth * x, 0.3, None)


def frame(name: str, pitch: float = 1.0, life: float = 0.09, count: int = 4) -> np.ndarray:
    """提灯の枠と釣り手。小さく乾いた鉄。"""
    return fo.clank("lamp:" + name, 940 * pitch, life, count, 0.35, ratios=LAMP)


def swivel(name: str, rate: float, bend: float, force: fo.Points, size: float = 1.0) -> np.ndarray:
    """釣り手の環がこすれる軋み。"""
    return shaped(fo.creak("swivel:" + name, force[-1][0], rate, (760 * size, 1320 * size, 2250 * size), 0.3, bend, 0.09), force)


def veil(name: str, force: fo.Points, center: fo.Points, wet: float = 0.15) -> np.ndarray:
    """布越しの息。高い所が布に吸われ、水気は少ない。"""
    return core.band(th.sigh("veil:" + name, force, center, wet, 1.0), 260, 2100, 1)


def flame(name: str, force: fo.Points, low: float = 90, high: float = 1500, crackle: float = 0.25) -> np.ndarray:
    return shaped(core.band(fo.fire(name, force[-1][0], 1.0, crackle), low, high, 1), force)


def bearer_idle(take: int, sec: float) -> fo.Stack:
    k, ring_at, turn = ((1.0, 0.35, 0.80), (0.91, 1.25, 0.70), (1.08, 0.75, 0.90))[take]
    s = fo.Stack(sec)
    s.add("火", flame(f"bi{take}", [(0, 0.0), (0.4, 0.8), (1.5, 1.0), (2.0, 0.0)], 120, 900, 0.5), 0.0, -9)
    s.add("爆ぜ", fo.crumble(f"bi{take}", 1.5, 9, 900, 3000, 0.7, 2.2), 0.15, -5)
    s.add("金具", swivel(f"bi{take}", 26, 0.8, [(0, 0.3), (0.10, 1.0), (0.26, 0.0)], k), ring_at, -5)
    s.add("金具", frame(f"bi{take}", k, 0.10), ring_at + 0.22, 0)
    s.add("息", veil(f"bi_in{take}", [(0, 0.0), (0.5, 0.7), (turn, 0.0)], [(0, 480 * k), (turn, 820 * k)]), 0.0, -8)
    s.add("息", veil(f"bi_out{take}", [(0, 0.0), (0.2, 1.0), (1.0, 0.0)], [(0, 700 * k), (1.0, 400 * k)]), turn + 0.05, -5)
    return s


def bearer_alert(take: int, sec: float) -> fo.Stack:
    """火が背を伸ばし、長く吸い込む。吸い終わりで金具が止まる。"""
    k = (1.0, 0.9)[take]
    s = fo.Stack(sec)
    s.add("金具", frame(f"ba{take}", 1.1 * k, 0.13), 0.0, -4)
    s.add("火", fo.whoosh(f"ba{take}", [(0, 190 * k), (0.6, 620 * k), (0.95, 480 * k)], [(0, 0.15), (0.15, 0.5), (0.58, 1.0), (0.95, 0.0)], 0.75, 1.5), 0.02, 0)
    s.add("爆ぜ", fo.crumble(f"ba{take}", 0.7, 16, 1200, 3600, 0.5, 1.8), 0.15, -8)
    s.add("息", veil(f"ba{take}", [(0, 0.1), (0.3, 0.7), (0.70, 1.0), (0.80, 0.0)], [(0, 430 * k), (0.75, 1350 * k)]), 0.05, -1)
    return s


def bearer_windup(take: int, sec: float) -> fo.Stack:
    """炎が吸われて縮む。広い音が 0.42 秒までに細く高くなり、後は芯だけが残る（いちばん早い判定が 0.50 秒）。"""
    k = (1.0, 0.9)[take]
    s = fo.Stack(sec)
    s.add("火", flame(f"bw{take}", [(0, 0.8), (0.06, 1.0), (0.30, 0.35), (0.42, 0.0)], 110, 1100, 0.1), 0.0, -3)
    s.add("吸う", fo.whoosh(f"bw{take}", [(0, 330 * k), (0.25, 820 * k), (0.42, 1900 * k)], [(0, 0.35), (0.10, 0.6), (0.36, 1.0), (0.43, 0.0)], 0.42, 0.9), 0.0, 0)
    s.add("息", veil(f"bw{take}", [(0, 0.3), (0.12, 0.8), (0.36, 1.0), (0.44, 0.0)], [(0, 520 * k), (0.42, 1500 * k)]), 0.0, -3)
    s.add("金具", swivel(f"bw{take}", 38, 1.7, [(0, 0.6), (0.10, 1.0), (0.22, 0.0)], k), 0.0, -7)
    s.add("芯", fo.whoosh(f"bw_core{take}", [(0, 1500 * k), (0.32, 1900 * k)], [(0, 0.4), (0.05, 1.0), (0.32, 0.0)], 0.22, 1.6), 0.42, -14)
    return s


def bearer_hurt(take: int, sec: float) -> fo.Stack:
    k = (1.0, 0.88, 1.12)[take]
    s = fo.Stack(sec)
    s.add("布", fo.cloth(f"bh{take}", 0.24, 0.55, 1, 180, 2000), 0.0, 0)
    s.add("体", fo.thump(f"bh{take}", 122 * k, 0.04, 1.5, 1.2, 1.4), 0.004, -2)
    s.add("金具", frame(f"bh{take}", 1.05 * k, 0.12), 0.02 + 0.014 * take, -4)
    s.add("金具", frame(f"bh_b{take}", 1.3 * k, 0.07, 3), 0.13 + 0.02 * take, -11)
    s.add("息", veil(f"bh{take}", [(0, 0.8), (0.04, 1.0), (0.26, 0.0)], [(0, 950 * k), (0.26, 480 * k)]), 0.02, -6)
    s.add("火", flame(f"bh{take}", [(0, 1.0), (0.10, 0.4), (0.30, 0.0)], 150, 1200), 0.03, -9)
    return s


def bearer_die(take: int, sec: float) -> fo.Stack:
    """息が抜け、1.10 秒に提灯が落ちて 1 度燃え上がり、1.30 秒から水で消える（lantern_bearer.json の death）。"""
    k = (1.0, 0.91)[take]
    s = fo.Stack(sec)
    s.add("息", veil(f"bd{take}", [(0, 0.5), (0.15, 1.0), (0.95, 0.0)], [(0, 900 * k), (0.95, 330 * k)], 0.35), 0.0, -4)
    s.add("金具", frame(f"bd_a{take}", 1.1 * k, 0.09), 0.10, -13)
    s.add("布", fo.cloth(f"bd{take}", 0.5, 0.6, 3, 160, 1600), 0.55, -8)
    s.add("体", fo.thump(f"bd{take}", 82 * k, 0.08, 1.5, 1.2, 1.6), 0.86, -4)
    s.add("提灯", frame(f"bd_b{take}", 0.72 * k, 0.24, 4), 1.10, 0)
    s.add("提灯", fo.thump(f"bd_b{take}", 170 * k, 0.03, 1.4, 1.0, 1.4), 1.10, -4)
    s.add("提灯", frame(f"bd_c{take}", 0.84 * k, 0.12), 1.24 + 0.03 * take, -8)
    s.add("火", flame(f"bd{take}", [(0, 0.3), (0.10, 1.0), (0.24, 0.6), (0.34, 0.0)], 110, 1300), 1.10, -2)
    hiss = shaped(core.band(core.rng(f"消える{take}").standard_normal(core.samples(0.62)), 900 * k, 3400, 1), [(0, 0.0), (0.03, 1.0), (0.20, 0.5), (0.62, 0.0)])
    s.add("消える", hiss * np.clip(1 + 0.7 * core.drift(core.rng(f"消えむら{take}"), len(hiss), 70.0), 0.1, None), 1.32, -6)
    s.add("水", fo.drops(f"bd{take}", 0.55, 14, 420, 1600, 0.4), 1.38, -9)
    return s


def step_robe(take: int, sec: float) -> fo.Stack:
    """灯持ちの足。乾かない長い裾が先に床を払い、革の底は軽い。水は鳴らない。"""
    k = (1.0, 0.9, 1.1)[take]
    s = fo.Stack(sec)
    s.add("裾", fo.cloth(f"ro{take}", 0.30, 0.4, 2, 220, 2300), 0.0, 0)
    s.add("底", fo.thump(f"ro{take}", 150 * k, 0.022, 1.3, 1.2, 1.2), 0.03, -4)
    s.add("革", leather(f"ro{take}", 60, 1.4, [(0, 0.6), (0.05, 1.0), (0.12, 0.0)], 1.15 * k), 0.06, -9)
    return s


# ── 技 ─────────────────────────────────────────────
def swing_lantern(take: int, sec: float) -> fo.Stack:
    """判定は 0.04〜0.18 秒。山を 0.10 秒に置く。"""
    k = (1.0, 0.89)[take]
    s = fo.Stack(sec)
    s.add("金具", swivel(f"sl{take}", 70, 1.5, [(0, 0.8), (0.05, 1.0), (0.10, 0.0)], 1.1 * k), 0.0, -5)
    s.add("本体", fo.whoosh(f"sl{take}", [(0, 420 * k), (0.10, 1250 * k), (0.32, 480 * k)], [(0, 0.2), (0.05, 0.7), (0.10, 1.0), (0.18, 0.45), (0.34, 0.0)], 0.4, 0.6), 0.0, 0)
    s.add("火", flame(f"sl{take}", [(0, 0.2), (0.10, 1.0), (0.22, 0.6), (0.42, 0.0)], 130, 800, 0.2), 0.02, -3)
    s.add("金具", frame(f"sl{take}", 1.0 * k, 0.15), 0.21, -5)
    return s


def fire_throw(take: int, sec: float) -> fo.Stack:
    k = (1.0, 0.9)[take]
    s = fo.Stack(sec)
    s.add("息", fo.whoosh(f"ft{take}", [(0, 620 * k), (0.12, 380 * k), (0.55, 170 * k)], [(0, 0.3), (0.04, 0.9), (0.09, 1.0), (0.25, 0.5), (0.58, 0.0)], 0.7, 1.1), 0.0, 0)
    s.add("押し", fo.thump(f"ft{take}", 78 * k, 0.07, 1.5, 1.3, 1.5), 0.025, -3)
    s.add("火", flame(f"ft{take}", [(0, 0.6), (0.06, 1.0), (0.30, 0.4), (0.55, 0.0)], 160, 1900, 0.3), 0.02, -4)
    return s


def fire_hit(take: int, sec: float) -> fo.Stack:
    k = (1.0, 0.88)[take]
    s = fo.Stack(sec)
    s.add("当たり", fo.knock(f"fh{take}", 350, 2400, 0.006), 0.0, -4)
    s.add("打", fo.thump(f"fh{take}", 68 * k, 0.11, 1.8, 1.2, 2.0), 0.0, 0)
    s.add("割れ", fo.snap(f"fh{take}", 720 * k), 0.0, -7)
    s.add("火", flame(f"fh{take}", [(0, 1.0), (0.05, 0.9), (0.20, 0.55), (0.75, 0.0)], 110, 2200, 0.0), 0.005, -2)
    s.add("火の粉", fo.crumble(f"fh{take}", 0.8, 46, 1200, 4200, 0.25, 1.5), 0.04, -6)
    return s


def fire_pour(take: int, sec: float) -> fo.Stack:
    s = fo.Stack(sec)
    s.add("油", th.gurgle("fp", [(0, 1.0), (0.18, 0.9), (0.42, 0.0)], 60, 150, 520, 3.0), 0.0, 0)
    s.add("油", fo.splash("fp", 0.4, 260, 1300, 0.09, 1.0), 0.03, -2)
    s.add("着火", fo.thump("fp", 62, 0.12, 1.5, 1.4, 1.6), 0.16, -2)
    s.add("着火", fo.whoosh("fp", [(0, 150), (0.25, 420), (0.72, 260)], [(0, 0.2), (0.10, 0.8), (0.24, 1.0), (0.45, 0.6), (0.73, 0.0)], 0.85, 1.4), 0.15, 0)
    s.add("火の粉", fo.crumble("fp", 0.6, 24, 1200, 3800, 0.4, 1.7), 0.22, -9)
    return s


# ── 輪。どの強さの動きも 1 周で元へ戻る ──────────────────────────────────
def sparks(name: str, sec: float, count: int, low: float, high: float) -> np.ndarray:
    page, gen = core.Canvas(sec, loop=True), core.rng("sparks:" + name)
    for i in range(count):
        grain = core.fade_edges(fo.crumble(f"{name}{i}", 0.10, 3, low, high, 0.2, 2.2), 0.0005, 0.02)
        page.add(grain, (i + gen.uniform(0, 0.9)) * sec / count, gen.uniform(-13, 0))
    return page.data.mean(axis=1)


def roar(name: str, n: int, low: float, high: float, turns: int, depth: float) -> np.ndarray:
    return ambience.hiss(name, n, low, high, 0.0).mean(axis=1) * flicker(name, n, turns, depth)


def fire_fly(take: int, sec: float) -> fo.Stack:
    """空気に叩かれてはためく玉。毎秒 17 回ほどの速い揺れで、火だまりと分ける。"""
    n = core.samples(sec)
    s = fo.Stack(sec)
    s.lay("うなり", roar("玉", n, 150, 480, round(17 * sec), 0.55), 0)
    s.lay("うなり", roar("玉の縁", n, 450, 900, round(23 * sec), 0.7), -5)
    s.lay("爆ぜ", sparks("玉", sec, 18, 1100, 2800), -11)
    return s


def fire_pool(take: int, sec: float) -> fo.Stack:
    """床に広がる火。ゆっくりうねる低い炎の上に、爆ぜを厚く。"""
    n = core.samples(sec)
    s = fo.Stack(sec)
    s.lay("炎", roar("溜", n, 90, 420, round(5 * sec), 0.30), 0)
    s.lay("炎", roar("溜の舌", n, 400, 1500, round(9 * sec), 0.55), -8)
    s.lay("爆ぜ", sparks("溜", sec, 66, 900, 3600), -3)
    s.lay("爆ぜ", sparks("溜の太い", sec, 11, 420, 1300), -2)
    return s
