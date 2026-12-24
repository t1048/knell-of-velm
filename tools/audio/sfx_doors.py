"""扉・閂・梃子・門・昇降機・壊れる物の音（audio.md 4.3、行 AUD-4b）。書き出しは sfx_world.py が行う。

重さは「動き出しの遅さ・低い擦れ・止まった時の打」の 3 つで伝える。止まる時刻は、ゲームの動きに合わせる。
"""

from __future__ import annotations

import numpy as np

import ambience
from kos import bell, core, foley as fo, space, throat as th
from sfx_body import grind, plank
from sfx_bells import cut, mono, soft_start


def stone_drag(name: str, seconds: float, low: float, high: float, rate: float, rise: float = 0.10) -> np.ndarray:
    """石が石の上を引きずられる。低いうなりが、引っ掛かりながら進む。"""
    gen = core.rng("drag:" + name)
    n = core.samples(seconds)
    grip = np.clip(0.55 + 0.8 * core.drift(gen, n, rate), 0.05, None)
    body = core.band(gen.standard_normal(n), low, high, 2) * grip
    body = fo.unit(body) + 0.55 * fo.unit(fo.creak(name, seconds, rate * 1.6, (low * 1.5, low * 2.6, low * 4.4), 0.45, 0.8, 0.22))
    return fo.unit(body * core.swell(seconds, rise, min(0.25, seconds * 0.3)))


def block_fall(s: fo.Stack, name: str, at: float, freq: float, db: float) -> None:
    """石の塊が 1 つ床に落ちる。"""
    s.add("塊", fo.thump(name, freq, 0.075, 1.8, 1.0, 2.2), at, db)
    s.add("塊", fo.knock(name, 260, 1700, 0.007), at, db - 6)


def chain(s: fo.Stack, name: str, times: np.ndarray, pitch: float, db: float) -> None:
    for i, at in enumerate(times):
        k = core.rng(f"{name}{i}")
        s.add("鎖", fo.clank(f"{name}{i}", pitch * k.uniform(0.9, 1.12), 0.11, 6, 0.55), float(at), db + k.uniform(-4, 0))


# ── 扉 ────────────────────────────────────────────
def door_wood(take: int, sec: float) -> fo.Stack:
    """手が離れた扉が、自分の重さで回って止まる。蝶番は低くきしみ、遅くなるほど間が空く。"""
    k, rate, stop = ((1.0, 44, 0.98), (0.88, 36, 1.08))[take]
    s = fo.Stack(sec)
    s.add("掛け金", fo.clank(f"dw{take}", 620 * k, 0.09, 5, 0.4), 0.0, -9)
    s.add("板", plank(f"dw{take}", 0.62 * k, 0.05), 0.0, -4)
    x = fo.creak(f"dw{take}", stop, rate, (205 * k, 430 * k, 790 * k, 1350 * k), 0.30, 0.38, 0.11)
    s.add("蝶番", core.band(x, 120, 2400, 1) * core.swell(stop, 0.12, 0.30), 0.03, -1)
    s.add("風", core.band(core.rng(f"dw{take}").standard_normal(core.samples(stop)), 90, 420) * core.swell(stop, 0.3, 0.5), 0.0, -17)
    s.add("止まる", fo.thump(f"dw{take}", 82 * k, 0.085, 1.4, 1.0, 1.8), stop, -2)
    s.add("止まる", plank(f"dw_end{take}", 0.55 * k, 0.07), stop, -3)
    s.add("戻り", plank(f"dw_back{take}", 0.60 * k, 0.05), stop + 0.17, -13)
    return s


def door_stone(take: int, sec: float) -> fo.Stack:
    """境の通路の扉が動く 0.8 秒に合わせ、0.80 秒に止まる。後は砂が落ち、低い響きが残る。"""
    s = fo.Stack(sec)
    s.add("動き出し", fo.thump("ds_go", 70, 0.07, 1.4, 1.0, 1.8), 0.0, -6)
    s.add("擦れ", stone_drag("ds", 0.84, 62, 400, 24, 0.07), 0.0, 0)
    s.add("粒", grind("ds", 0.80, 420, 1500, 0.15), 0.02, -12)
    s.add("止まる", fo.thump("ds_stop", 44, 0.17, 1.9, 1.0, 2.4), 0.80, 1)
    s.add("止まる", fo.knock("ds_stop", 180, 1300, 0.009), 0.80, -7)
    s.add("砂", fo.crumble("ds", 1.0, 42, 900, 3000, 0.35, 1.8), 0.86, -18)
    s.add("響き", mono(cut(space.reverb(fo.thump("ds_stop", 52, 0.17, 1.9, 1.0, 2.0), "crypt", 0.0, -120.0), 1.55)), 0.82, -11)
    return s


def door_locked(take: int, sec: float) -> fo.Stack:
    s = fo.Stack(sec)
    for i, (at, db, k) in enumerate(((0.0, 0, 1.0), (0.165, -4, 0.94))):
        s.add("閂", fo.thump(f"dl{i}", 148 * k, 0.040, 1.4, 0.9, 1.6), at, db)
        s.add("閂", plank(f"dl{i}", 0.75 * k), at, db - 3)
        s.add("鉄", fo.clank(f"dl{i}", 410 * k, 0.10, 5, 0.35), at + 0.006, db - 9)
    return s


def lever(take: int, sec: float) -> fo.Stack:
    """閂は 0.04〜0.32 秒に滑る。0.32 秒に噛む。"""
    s = fo.Stack(sec)
    iron = fo.creak("lever", 0.31, 120, (310, 690, 1240), 0.35, 1.5, 0.10) + 0.5 * fo.unit(grind("lever", 0.31, 380, 1700, 0.08))
    s.add("鉄の擦れ", iron * core.swell(0.31, 0.06, 0.05), 0.02, -5)
    s.add("噛む", fo.thump("lever", 94, 0.065, 1.6, 0.9, 2.0), 0.32, 0)
    s.add("噛む", fo.clank("lever", 360, 0.28, 7, 0.5), 0.32, -4)
    s.add("遊び", fo.clank("lever_b", 470, 0.12, 5, 0.4), 0.43, -14)
    return s


# ── 門 ────────────────────────────────────────────
def gate_water(take: int, sec: float) -> fo.Stack:
    """鎖が張り、鉄の板がうなって上がり、せき止めていた水が落ちる。3.2 秒で上がり切る。"""
    s = fo.Stack(sec)
    chain(s, "gw", 0.05 + np.arange(17) * 0.185, 520, -11)
    s.add("張る", fo.thump("gw_go", 60, 0.12, 1.6, 1.0, 2.0), 0.0, -4)
    s.add("鉄の板", fo.creak("gw", 3.1, 26, (74, 131, 212, 345), 0.35, 1.35, 0.10) * core.swell(3.1, 0.5, 0.5), 0.10, -3)
    n, gen = core.samples(sec), core.rng("gw")
    fall = core.curve([(0, 0.0), (0.6, 0.1), (1.6, 0.8), (3.0, 1.0), (sec, 0.45)], sec)
    lump = np.clip(0.75 + 0.35 * core.drift(gen, n, 16.0), 0.2, None)
    s.add("水", core.band(gen.standard_normal(n), 110, 900, 1) * fall * lump, 0.0, -5)
    s.add("水", core.band(gen.standard_normal(n), 900, 2600, 1) * fall ** 2 * lump, 0.0, -15)
    s.add("泡", th.gurgle("gw", [(0, 0.0), (0.8, 0.7), (2.4, 1.0), (3.2, 0.3)], 36, 130, 620), 0.6, -10)
    s.add("止まる", fo.thump("gw_stop", 42, 0.17, 1.8, 0.9, 2.4), 3.22, 0)
    s.add("止まる", fo.clank("gw_stop", 190, 0.55, 8, 0.45), 3.22, -8)
    return s


def gate_great(take: int, sec: float) -> fo.Stack:
    """石の擦れの奥で、三つの鐘の低い所だけが、壁の中で順に目を覚ます。3 つで止まる。"""
    s = fo.Stack(sec)
    s.add("動き出し", fo.thump("gg_go", 40, 0.20, 1.6, 1.0, 2.4), 0.0, -3)
    s.add("擦れ", stone_drag("gg", 3.7, 42, 300, 11, 0.45), 0.05, -4)
    s.add("粒", grind("gg", 3.5, 300, 1100, 0.6), 0.1, -15)
    for i, note in enumerate(("D3", "F3", "Eb3")):
        tone = bell.ring(bell.Bell("toll:" + note, note, ring=11.0, beat=0.42, bright=-9.0, metal=-60.0, thud=-60.0, rough=0.005), sec - 0.9 * i - 0.5, 0.5, "wall")
        s.add("壁の鐘", core.band(soft_start(tone, 0.20), None, 260, 3), 0.5 + 0.9 * i, -2)
    s.add("止まる", fo.thump("gg_stop", 36, 0.24, 2.0, 1.0, 2.6), 3.75, 1)
    s.add("止まる", fo.knock("gg_stop", 140, 900, 0.012), 3.75, -8)
    s.add("砂", fo.crumble("gg", 1.1, 60, 700, 2600, 0.35, 2.2), 3.80, -17)
    return s


# ── 壊れる壁と桶 ───────────────────────────────────────
def wall_hint(take: int, sec: float) -> fo.Stack:
    """壁の奥で、高い小鐘がこもって鳴る。こぼれた塩が少し落ちる。"""
    s = fo.Stack(sec)
    tone = bell.ring(bell.Bell("hint", "D6", ring=3.6, beat=1.2, bright=-6.0, metal=-40.0, thud=-40.0, levels={"hum": 0.0, "nominal": -12.0}),
                     sec, (0.5, 0.38)[take], f"h{take}")
    s.add("鐘", soft_start(tone, 0.012), 0.0, -2)
    s.add("壁の中", cut(space.reverb(tone, "small", 0.0, -120.0), sec), 0.02, -7)
    s.add("塩", fo.crumble(f"hint{take}", 0.7, 12, 1800, 4800, 0.5), (0.30, 0.18)[take], -20)
    return s


def wall_dull(take: int, sec: float) -> fo.Stack:
    k = (1.0, 0.88)[take]
    s = fo.Stack(sec)
    s.add("打", fo.thump(f"du{take}", 112 * k, 0.045, 1.4, 1.2, 1.9), 0.0, 0)
    s.add("打", fo.knock(f"du{take}", 240, 1300, 0.006), 0.0, -5)
    s.add("粒", fo.crumble(f"du{take}", 0.28, 14, 1100, 3000, 0.3, 1.4), 0.03, -15)
    return s


def wall_break(take: int, sec: float) -> fo.Stack:
    """ひび → 石板が割れる → 塊が落ちる → こもっていた空気が抜ける。"""
    s = fo.Stack(sec)
    s.add("当たり", fo.knock("wb", 260, 3000, 0.009), 0.0, -4)
    s.add("当たり", fo.thump("wb", 50, 0.17, 2.2, 1.0, 2.6), 0.002, 0)
    for i, (at, freq, db) in enumerate(((0.0, 380, -1), (0.045, 610, -3), (0.12, 460, -5), (0.21, 820, -8))):
        s.add("割れ", fo.snap(f"wb{i}", freq, 0.26, 13), at, db)
    s.add("崩れ", fo.crumble("wb", 1.3, 150, 700, 4200, 0.22, 2.6), 0.03, -4)
    for i, (at, freq, db) in enumerate(((0.26, 76, -4), (0.41, 92, -7), (0.55, 68, -6), (0.78, 105, -11), (1.02, 88, -14))):
        block_fall(s, f"wb_b{i}", at, freq, db)
    air = fo.whoosh("wb", [(0, 260), (0.5, 420), (1.8, 170)], [(0, 0.0), (0.35, 1.0), (0.8, 0.5), (1.8, 0.0)], 0.7, 0.5)
    s.add("空気", air, 0.35, -11)
    s.add("塩", fo.crumble("wb_salt", 1.2, 40, 2200, 6500, 0.5, 1.0), 0.8, -21)
    return s


def barrel_break(take: int, sec: float) -> fo.Stack:
    k, times = ((1.0, (0.0, 0.035, 0.085, 0.16)), (0.87, (0.0, 0.05, 0.075, 0.19)))[take]
    s = fo.Stack(sec)
    s.add("当たり", fo.thump(f"bb{take}", 104 * k, 0.06, 1.6, 1.0, 2.0), 0.0, -1)
    for i, at in enumerate(times):
        s.add("板", fo.snap(f"bb{take}{i}", (430, 560, 380, 690)[i] * k, 0.17, 8), at, -2 * i)
        s.add("板", plank(f"bb{take}{i}", 0.9 * k), at, -4 - 2 * i)
    s.add("たが", fo.clank(f"bb{take}", 540 * k, 0.26, 6, 0.35), 0.21, -12)
    for i, at in enumerate((0.31, 0.44, 0.52)):
        s.add("落ちる", plank(f"bb_f{take}{i}", (1.15 - 0.1 * i) * k, 0.035), at, -9 - 3 * i)
    return s


# ── 昇降機 ──────────────────────────────────────────
def lift_move(take: int, sec: float) -> fo.Stack:
    """輪。鎖の歯が毎秒 3 回噛み、床の木がうなる。1 つおきに強く噛ませ、回る物の重さを出す。"""
    n, count = core.samples(sec), round(sec * 3)
    gen = core.rng("lift")
    teeth, wood = core.Canvas(sec, loop=True), core.Canvas(sec, loop=True)
    for i in range(count):
        at, db = i / 3 + gen.uniform(-0.012, 0.012) + 0.05, (0.0 if i % 2 else -3.5) + gen.uniform(-1.5, 0)
        teeth.add(core.fade_edges(fo.clank(f"lift{i}", 330 * gen.uniform(0.94, 1.06), 0.13, 6, 0.4), 0.0005, 0.02), at, db - 5)
        teeth.add(core.fade_edges(fo.thump(f"lift{i}", 96 * gen.uniform(0.95, 1.05), 0.045, 1.4, 1.0, 1.7), 0.0005, 0.02), at, db)
    for i, (at, long, rate) in enumerate(((0.4, 2.1, 17), (2.9, 1.7, 22), (5.2, 2.4, 14))):
        x = fo.creak(f"lift{i}", long, rate, (92, 178, 305, 520), 0.32, 1.25, 0.14)
        wood.add(core.band(x, 60, 1100, 1) * core.swell(long, 0.6, 0.8), at, (0, -4, -2)[i])
    s = fo.Stack(sec)
    s.lay("鎖の歯", mono(teeth.data), 0)
    s.lay("木", mono(wood.data), -4)
    s.lay("うなり", mono(ambience.hiss("昇降機", n, 45, 190, 0.0)) * (0.7 + 0.3 * ambience.tide("昇降機", n, (3, 8, 24))), -9)
    return s


def lift_stop(take: int, sec: float) -> fo.Stack:
    s = fo.Stack(sec)
    s.add("噛む", fo.thump("ls", 50, 0.13, 1.8, 1.0, 2.4), 0.0, 0)
    s.add("噛む", fo.clank("ls", 270, 0.38, 8, 0.45), 0.0, -4)
    s.add("噛む", fo.clank("ls_b", 350, 0.18, 6, 0.4), 0.10, -10)
    sway = fo.creak("ls", 0.85, 24, (105, 205, 360), 0.30, 0.5, 0.14) * core.swell(0.85, 0.10, 0.5)
    s.add("揺れ", core.band(sway, 70, 1100, 1), 0.16, -6)
    s.add("鎖", fo.clank("ls_c", 610, 0.12, 5, 0.4), 0.42, -16)
    return s
