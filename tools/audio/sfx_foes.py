"""兵とガルムの効果音、だれの足かを分ける足の音 27 ID・53 本（audio.md 4.2・4.4・4.5、行 AUD-4c）。

    .venv/Scripts/python.exe tools/audio/sfx_foes.py                  … 全部
    .venv/Scripts/python.exe tools/audio/sfx_foes.py garum_slam_voice … 名指しした ID だけ（作業中）

assets/audio/sfx/ と data/sounds.json を書き、実測の表・図・試聴用の 1 本を docs/screenshots/aud4c/ に置く。
ガルムは「木のしなり・水の重さ・水を通した息」。技ごとに、きしみの形（長い 1 本・2 回・重くなって止まる・速く締まる・水）を変える。
防げない合図（95 回/秒のうなり、300〜700 Hz）と紛れないよう、きしみは 1 つずつ聞こえる遅さにし、突進の声にはきしみを入れない。
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import sfx_body  # noqa: E402
from kos import core, foley as fo, instruments as ins, sheet, throat as th  # noqa: E402
from kos.sheet import Recipe  # noqa: E402

OUT = sheet.ROOT / "docs/screenshots/aud4c"
OAR = (165.0, 370.0, 760.0)  # 3 m の櫂の胴。人の道具より低い


def shaped(x: np.ndarray, force: fo.Points) -> np.ndarray:
    """できた音に、強さの動き（秒, 0〜1）を掛ける。"""
    xs, ys = zip(*force)
    env = np.interp(np.arange(len(x)) / core.SR, xs, ys)
    return x * core.band(np.concatenate([np.full(2000, env[0]), env]), None, 60.0, 1)[2000:]


def groan(name: str, rate: float, bend: float, force: fo.Points, bodies: tuple[float, ...] = OAR, jitter: float = 0.22) -> np.ndarray:
    """柄がしなるきしみ。rate は 1 秒の引っ掛かりの数、bend は終わりまでに何倍速くなるか。"""
    return shaped(fo.creak(name, force[-1][0], rate, bodies, jitter, bend, 0.13), force)


def low_voice(name: str, pitch: fo.Points, force: fo.Points, mouth: fo.Points, wet: float = 0.55, air: float = 0.7, top: float = 1300.0) -> np.ndarray:
    """ガルムの声。人の倍ほどの胴なので共鳴が低い。息を多くして、怒鳴り声にしない。"""
    return th.moan(name, pitch, force, mouth, wet, air, 0.35, 0.66, top)


def surge(name: str, pitch: fo.Points, force: fo.Points, width: float = 0.8) -> np.ndarray:
    """体や板に押された水のかたまり。むらの大きい、幅の広い雑音。"""
    return fo.whoosh(name, pitch, force, width, 1.5)


def rain(name: str, seconds: float, count: int, low: float, high: float, early: float = 0.35) -> np.ndarray:
    return fo.drops(name, seconds, count, low, high, early)


# ── ガルムの予備動作。0.0 秒に呼ばれる。形で技が分かるように、振りの前に必ず止む ────────────────
def garum_voice(take: int, sec: float) -> fo.Stack:
    s = fo.Stack(sec)
    s.add("声", low_voice("gv", [(0, 58), (0.35, 74), (0.88, 56)], [(0, 0.1), (0.14, 0.9), (0.45, 1.0), (0.88, 0.0)], [(0, 0.0), (0.4, 0.35), (0.88, 0.1)], top=420), 0.0, 0)
    s.add("息", core.band(th.sigh("gv", [(0, 0.2), (0.15, 1.0), (0.5, 0.6), (0.88, 0.0)], [(0, 1100), (0.88, 800)], 0.7, 1.0), 750, 2400), 0.0, -9)
    s.add("泡", th.gurgle("gv", [(0, 0.3), (0.3, 1.0), (0.8, 0.0)], 18, 90, 240), 0.05, -6)
    return s


def garum_sweep_voice(take: int, sec: float) -> fo.Stack:
    """横薙ぎ 0.80 秒: 長い 1 本が、だんだん速く高くなり、0.70 秒で放れる。"""
    rate, size = ((17, 1.0), (15, 0.94))[take]
    s = fo.Stack(sec)
    s.add("きしみ", groan(f"gs{take}", rate, 2.7, [(0, 0.25), (0.12, 0.6), (0.60, 1.0), (0.70, 0.0)], tuple(b * size for b in OAR)), 0.0, 0)
    s.add("声", low_voice(f"gs{take}", [(0, 62), (0.55, 88 - 5 * take), (0.75, 80)], [(0, 0.0), (0.2, 0.6), (0.55, 1.0), (0.75, 0.0)], [(0, 0.1), (0.7, 0.6)]), 0.0, -4)
    s.add("水", rain(f"gs{take}", 0.6, 7, 380, 1300, 0.5), 0.05, -14)
    return s


def garum_combo_voice(take: int, sec: float) -> fo.Stack:
    """二連薙ぎ 0.70 秒: 短いきしみ 2 回が、2 撃の数を先に言う。"""
    s = fo.Stack(sec)
    for i, (at, db) in enumerate(((0.02, -1), (0.33, 0))):
        s.add("きしみ", groan(f"gc{i}", 30, 1.5, [(0, 0.9), (0.05, 1.0), (0.15, 0.5), (0.20, 0.0)], tuple(b * (1.0 + 0.12 * i) for b in OAR), 0.15), at, db)
        s.add("当たり", fo.thump(f"gc{i}", 120, 0.03, 1.3, 1.0, 1.4), at, -8)
    s.add("声", low_voice("gc", [(0, 72), (0.18, 84), (0.34, 74), (0.60, 92)], [(0, 0.5), (0.1, 0.9), (0.24, 0.1), (0.34, 0.3), (0.45, 1.0), (0.60, 0.0)], [(0, 0.1), (0.6, 0.5)]), 0.0, -4)
    return s


def garum_slam_voice(take: int, sec: float) -> fo.Stack:
    """振り下ろし 1.00 秒: 持ち上がる重さで、きしみが遅く低くなり、0.75 秒で止む。頭上の水だけが落ちる。"""
    rate, size = ((21, 0.72), (18, 0.67))[take]
    s = fo.Stack(sec)
    s.add("水", surge(f"gl{take}", [(0, 240), (0.3, 620)], [(0, 0.5), (0.06, 1.0), (0.32, 0.0)]), 0.0, -9)
    s.add("きしみ", groan(f"gl{take}", rate, 0.42, [(0, 0.3), (0.2, 0.8), (0.60, 1.0), (0.74, 0.0)], tuple(b * size for b in OAR), 0.16), 0.02, 0)
    s.add("声", low_voice(f"gl{take}", [(0, 88), (0.4, 72), (0.74, 58)], [(0, 0.1), (0.25, 0.8), (0.55, 1.0), (0.74, 0.0)], [(0, 0.3), (0.74, 0.0)]), 0.0, -3)
    s.add("しずく", rain(f"gl{take}", 0.40, 6, 600, 1700, 0.8), 0.66, -13)
    return s


def garum_thrust_voice(take: int, sec: float) -> fo.Stack:
    """突き 0.65 秒: 引き絞る。乾いた高いきしみが速く締まり、0.45 秒で息ごと止まる。"""
    size = (1.0, 1.09)[take]
    s = fo.Stack(sec)
    s.add("きしみ", groan(f"gt{take}", 34, 3.0, [(0, 0.5), (0.10, 0.7), (0.38, 1.0), (0.45, 0.0)], (560 * size, 1040 * size, 1750 * size), 0.12), 0.0, 0)
    s.add("息", core.band(th.sigh(f"gt{take}", [(0, 0.2), (0.10, 0.8), (0.40, 1.0), (0.47, 0.0)], [(0, 380), (0.45, 1000 * size)], 0.35, 0.8), None, 1900), 0.0, -12)
    s.add("手", fo.cloth(f"gt{take}", 0.16, 0.9, 1, 180, 1500), 0.02, -11)
    return s


def garum_scoop_voice(take: int, sec: float) -> fo.Stack:
    """掬い波 0.95 秒: 水かきを沈め（0.62 秒）、重い水を引きずって持ち上げる。きしみは遠い。"""
    size = (1.0, 0.9)[take]
    s = fo.Stack(sec)
    s.add("声", low_voice(f"go{take}", [(0, 70), (0.5, 60), (0.9, 78)], [(0, 0.1), (0.2, 0.7), (0.5, 0.5), (0.85, 0.9), (0.95, 0.0)], [(0, 0.1), (0.9, 0.4)]), 0.0, -6)
    s.add("沈む", fo.splash(f"go{take}", 0.36, 300 * size, 1500, 0.07, 1.0), 0.60, -2)
    s.add("沈む", th.gurgle(f"go{take}", [(0, 1.0), (0.35, 0.6), (0.38, 0.0)], 46, 150 * size, 520), 0.62, 0)
    s.add("水", surge(f"go{take}", [(0, 200 * size), (0.6, 260 * size), (0.95, 760 * size)], [(0, 0.2), (0.3, 0.4), (0.62, 0.7), (0.90, 1.0), (0.96, 0.0)], 0.7), 0.0, -1)
    s.add("きしみ", groan(f"go{take}", 14, 1.4, [(0, 0.6), (0.3, 1.0), (0.55, 0.0)]), 0.02, -11)
    return s


def garum_shove_voice(take: int, sec: float) -> fo.Stack:
    """突き放し 0.45 秒: 柄を持ち替える木の打 2 つ。きしむ間もない近さの合図。"""
    s = fo.Stack(sec)
    for i, at in enumerate((0.0, 0.13)):
        s.add("木", sfx_body.plank(f"gh{i}", 0.92 + 0.25 * i, 0.05), at, -2 + 2 * i)
        s.add("当たり", fo.knock(f"gh{i}", 400, 1900, 0.004), at, -8)
    s.add("声", low_voice("gh", [(0, 96), (0.10, 104), (0.27, 78)], [(0, 0.9), (0.06, 1.0), (0.18, 0.5), (0.27, 0.0)], [(0, 0.5), (0.27, 0.0)], 0.3), 0.12, -1)
    return s


# ── ガルムの振りと水。判定の 0.03 秒前に鳴り始める ────────────────────────────────
def swing_oar_sweep(take: int, sec: float) -> fo.Stack:
    k = (1.0, 0.88)[take]
    s = fo.Stack(sec)
    s.add("本体", fo.whoosh(f"os{take}", [(0, 150 * k), (0.14, 560 * k), (0.30, 420 * k), (0.62, 190 * k)], [(0, 0.15), (0.05, 0.5), (0.14, 1.0), (0.25, 0.85), (0.42, 0.3), (0.62, 0.0)], 0.5, 0.7), 0.0, 0)
    s.add("重さ", fo.whoosh(f"os_low{take}", [(0, 95), (0.15, 190 * k), (0.5, 110)], [(0, 0.1), (0.15, 1.0), (0.3, 0.6), (0.5, 0.0)], 0.5, 0.8), 0.0, -4)
    s.add("しずく", rain(f"os{take}", 0.48, 16, 500, 2100, 0.4), 0.17, -9)
    return s


def swing_oar_slam(take: int, sec: float) -> fo.Stack:
    """振り下ろし。0.17 秒後に水を叩くので、そこへ向けて低く落ちていき、すぐ切れる。"""
    s = fo.Stack(sec)
    s.add("本体", fo.whoosh("ol", [(0, 420), (0.16, 170), (0.40, 110)], [(0, 0.35), (0.06, 0.7), (0.145, 1.0), (0.19, 0.35), (0.40, 0.0)], 0.55, 0.6), 0.0, 0)
    t = core.time(0.30)
    push = np.sin(2 * np.pi * np.cumsum(92 - 110 * t) / core.SR) * (1 + 0.5 * core.drift(core.rng("ol"), len(t), 40.0))
    s.add("押し", shaped(push, [(0, 0.0), (0.13, 1.0), (0.20, 0.4), (0.30, 0.0)]), 0.0, -4)
    return s


def swing_oar_thrust(take: int, sec: float) -> fo.Stack:
    s = fo.Stack(sec)
    s.add("本体", fo.whoosh("ot", [(0, 380), (0.09, 1300), (0.30, 760)], [(0, 0.25), (0.035, 0.7), (0.08, 1.0), (0.15, 0.4), (0.30, 0.0)], 0.32, 0.4), 0.0, 0)
    s.add("重さ", fo.whoosh("ot_low", [(0, 160), (0.09, 300), (0.25, 180)], [(0, 0.2), (0.08, 1.0), (0.25, 0.0)], 0.4, 0.5), 0.0, -7)
    s.add("しなり", groan("ot", 62, 0.6, [(0, 1.0), (0.10, 0.6), (0.26, 0.0)], (310, 690, 1400), 0.15), 0.09, -7)
    s.add("しずく", rain("ot", 0.25, 6, 700, 2200, 0.4), 0.12, -13)
    return s


def oar_splash(take: int, sec: float) -> fo.Stack:
    """3 m の板が浅瀬の底まで叩く。打 → 立つ水柱 → 落ちる水。"""
    s = fo.Stack(sec)
    s.add("当たり", fo.knock("op", 250, 2000, 0.008), 0.0, -4)
    s.add("打", fo.thump("op", 54, 0.13, 2.1, 1.0, 2.2), 0.0, 0)
    s.add("木", sfx_body.plank("op", 0.62, 0.06), 0.002, -6)
    s.add("水柱", fo.splash("op", 0.9, 260, 2300, 0.17, 0.7), 0.015, 1)
    s.add("水柱", surge("op", [(0, 260), (0.16, 900), (0.7, 420)], [(0, 0.5), (0.05, 1.0), (0.3, 0.5), (0.7, 0.0)]), 0.01, -1)
    s.add("落ちる水", shaped(fo.splash("op_fall", 0.85, 380, 2100, 0.40, 1.0), [(0, 0.0), (0.18, 1.0), (0.85, 0.2)]), 0.42, -6)
    s.add("落ちる水", rain("op", 0.8, 34, 420, 1900, 0.45), 0.48, -11)
    return s


def oar_scoop(take: int, sec: float) -> fo.Stack:
    """水を掬って前へ放つ。叩く打が無く、下から上へ開く。"""
    s = fo.Stack(sec)
    s.add("掬う", surge("oc", [(0, 260), (0.18, 1250), (0.55, 1700), (0.8, 900)], [(0, 0.5), (0.09, 1.0), (0.28, 0.6), (0.8, 0.0)], 0.6), 0.0, 0)
    s.add("掬う", surge("oc_low", [(0, 130), (0.25, 300), (0.5, 180)], [(0, 0.4), (0.10, 1.0), (0.5, 0.0)], 0.5), 0.0, -4)
    s.add("飛沫", fo.splash("oc", 0.8, 700, 2700, 0.15, 0.6), 0.04, -5)
    s.add("しずく", rain("oc", 0.75, 30, 650, 2300, 0.45), 0.34, -11)
    return s


def wave_fly(take: int, sec: float) -> fo.Stack:
    """10.4 m を 0.95 秒で走る水の弧。だんだん高まり、届き切った所で崩れる。"""
    s = fo.Stack(sec)
    s.add("走る水", surge("wf", [(0, 420), (0.9, 980), (1.35, 360)], [(0, 0.3), (0.25, 0.6), (0.88, 1.0), (1.0, 0.5), (1.35, 0.0)], 0.55), 0.0, 0)
    s.add("走る水", surge("wf_low", [(0, 150), (0.9, 230), (1.3, 120)], [(0, 0.4), (0.8, 1.0), (1.3, 0.0)], 0.5), 0.0, -5)
    s.add("崩れ", fo.splash("wf", 0.5, 420, 2300, 0.11, 1.0), 0.90, -6)
    return s


def garum_charge(take: int, sec: float) -> fo.Stack:
    """0.88 秒に鳴り、0.72 秒走る。胸で浅瀬を割って近づき、終わりへ向けて高くなり、止まって波だけが残る。"""
    s = fo.Stack(sec)
    s.add("割る水", surge("gr", [(0, 190), (0.45, 360), (0.72, 760), (1.3, 240)], [(0, 0.35), (0.12, 0.6), (0.66, 1.0), (0.78, 0.55), (1.3, 0.0)], 0.75), 0.0, 0)
    s.add("割る水", fo.splash("gr", 0.8, 500, 2400, 0.55, 0.8), 0.02, -9)
    s.add("重さ", surge("gr_low", [(0, 95), (0.7, 150), (1.2, 95)], [(0, 0.3), (0.1, 0.8), (0.7, 1.0), (1.2, 0.0)], 0.4), 0.0, -3)
    s.add("声", low_voice("gr", [(0, 70), (0.70, 118), (0.80, 110)], [(0, 0.5), (0.6, 1.0), (0.74, 0.4), (0.80, 0.0)], [(0, 0.1), (0.7, 0.7)]), 0.0, -7)
    s.add("落ちる水", rain("gr", 0.55, 20, 420, 1700, 0.4), 0.76, -11)
    return s


# ── ガルムの登場と撃破。時刻は story.md 9.1・9.2 と garum.json の events ─────────────────────
def garum_intro(take: int, sec: float) -> fo.Stack:
    """1.4 櫂が底を打つ／2.6 振り向いて手を出す。頼む声（低く始まって上がり、答えを待って止まる）／4.0 手を握る／4.62 握り直す。"""
    s = fo.Stack(sec)
    s.add("足もとの水", shaped(surge("gi", [(0, 260), (1.3, 190)], [(0, 0.5), (0.5, 0.8), (1.3, 0.2), (1.38, 0.0)], 0.6), [(0, 0.5), (0.3, 1.0), (1.38, 1.0)]), 0.0, -19)
    s.add("足もとの水", rain("gi", 1.2, 9, 360, 1100, 0.9), 0.1, -21)
    s.add("きしみ", groan("gi", 9, 1.8, [(0, 0.2), (0.5, 1.0), (0.62, 0.0)]), 0.76, -15)
    s.add("打", fo.thump("gi", 50, 0.17, 1.9, 0.8, 2.0), 1.4, 0)
    s.add("木", sfx_body.plank("gi", 0.55, 0.10), 1.4, -4)
    s.add("水の輪", fo.splash("gi", 1.1, 240, 1700, 0.24, 0.9), 1.41, -7)
    s.add("水の輪", surge("gi_ring", [(0, 300), (1.0, 170)], [(0, 0.2), (0.3, 1.0), (1.0, 0.0)]), 1.55, -14)
    s.add("吸う息", th.sigh("gi", [(0, 0.0), (0.2, 0.8), (0.34, 0.0)], [(0, 300), (0.34, 620)], 0.6, 0.7), 2.26, -15)
    s.add("声", low_voice("gi_a", [(0, 78), (0.22, 84), (0.42, 70)], [(0, 0.0), (0.08, 0.7), (0.25, 0.8), (0.42, 0.0)], [(0, 0.05), (0.2, 0.35), (0.42, 0.1)], 0.18, 0.8, 1100), 2.62, -7)
    s.add("声", low_voice("gi_b", [(0, 72), (0.30, 80), (0.66, 106), (0.82, 109)], [(0, 0.0), (0.12, 0.8), (0.40, 1.0), (0.66, 0.6), (0.82, 0.0)], [(0, 0.05), (0.7, 0.6), (0.82, 0.65)], 0.18, 0.8, 1100), 3.12, -5)
    s.add("泡", th.gurgle("gi", [(0, 0.5), (0.5, 0.9), (1.2, 0.0)], 13, 110, 330), 2.66, -13)
    s.add("手", fo.cloth("gi", 0.22, 1.0, 1, 150, 1300), 4.0, -16)
    s.add("きしみ", groan("gi_grip", 24, 1.4, [(0, 0.8), (0.12, 1.0), (0.26, 0.0)]), 4.62, -9)
    s.add("木", sfx_body.plank("gi_grip", 0.8, 0.05), 4.62, -9)
    return s


def garum_die(take: int, sec: float) -> fo.Stack:
    """0.4 櫂を杖に／1.0 から長い安堵の息／1.9 櫂を水に寝かせる／2.62 座り込み、水に崩れる。"""
    s = fo.Stack(sec)
    s.add("息", th.sigh("gd_cut", [(0, 0.9), (0.08, 1.0), (0.26, 0.0)], [(0, 700), (0.26, 380)], 0.5, 0.7), 0.0, -10)
    s.add("木", sfx_body.plank("gd", 0.6, 0.09), 0.4, -4)
    s.add("打", fo.thump("gd", 58, 0.10, 1.6, 0.9, 1.6), 0.4, -4)
    s.add("水", fo.splash("gd_butt", 0.5, 280, 1500, 0.10, 0.9), 0.41, -11)
    s.add("声", low_voice("gd", [(0, 92), (0.25, 97), (0.8, 72), (1.25, 57)], [(0, 0.0), (0.18, 0.75), (0.45, 0.8), (0.9, 0.4), (1.25, 0.0)], [(0, 0.45), (0.3, 0.6), (1.25, 0.0)], 0.15, 1.1, 1100), 0.78, -3)
    s.add("息", th.sigh("gd", [(0, 0.0), (0.25, 0.7), (0.7, 1.0), (1.55, 0.0)], [(0, 640), (1.55, 250)], 0.25, 0.7), 0.85, -7)
    s.add("櫂", sfx_body.plank("gd_lay", 0.7, 0.06), 1.9, -10)
    s.add("櫂", surge("gd_lay", [(0, 420), (0.6, 200)], [(0, 0.3), (0.12, 1.0), (0.6, 0.0)]), 1.9, -8)
    s.add("体", fo.thump("gd_sit", 46, 0.15, 1.4, 1.2, 1.4), 2.62, -5)
    s.add("体", surge("gd_sit", [(0, 200), (0.2, 520), (0.85, 170)], [(0, 0.3), (0.10, 1.0), (0.35, 0.5), (0.85, 0.0)]), 2.62, -1)
    s.add("崩れる水", th.gurgle("gd", [(0, 0.8), (0.3, 1.0), (0.8, 0.1)], 30, 120, 480), 2.68, -8)
    s.add("崩れる水", rain("gd", 0.75, 20, 340, 1300, 0.5), 2.72, -12)
    return s


# ── 兵。水門の番兵。濡れた革と板の盾が先に立ち、鎧の鉄は奥。声は出さず、兜の中の息だけ ────────────
def helm(name: str, force: fo.Points, center: fo.Points, wet: float = 0.35) -> np.ndarray:
    """兜の中の息。狭い空洞が 430・910 Hz で鳴る。"""
    x = th.sigh("helm:" + name, force, center, wet, 0.95)
    return fo.unit(x * 0.35 + core.resonate(x, 430, 90) + 0.6 * core.resonate(x, 910, 170))


def leather(name: str, rate: float, bend: float, force: fo.Points, size: float = 1.0) -> np.ndarray:
    """水を吸った革帯が張る。"""
    return shaped(fo.creak("leather:" + name, force[-1][0], rate, (300 * size, 690 * size, 1350 * size), 0.35, bend, 0.24), force)


def board(name: str, pitch: float = 1.0, life: float = 0.05) -> np.ndarray:
    """板の盾の胴。塩と貝が育って重い。"""
    return fo.unit(sfx_body.plank("board:" + name, pitch * 0.85, life) + 0.6 * fo.thump("board:" + name, 98 * pitch, life, 1.4, 1.0, 1.5)[:core.samples(life * 5)])


def soldier_idle(take: int, sec: float) -> fo.Stack:
    turn, creak_at, k = ((0.60, 0.95, 1.0), (0.72, 0.20, 0.9), (0.54, 1.10, 1.08))[take]
    s = fo.Stack(sec)
    s.add("息", helm(f"si_in{take}", [(0, 0.0), (0.3, 0.6), (turn, 0.0)], [(0, 420 * k), (turn, 760 * k)]), 0.0, -9)
    s.add("息", helm(f"si_out{take}", [(0, 0.0), (0.15, 1.0), (0.8, 0.0)], [(0, 700 * k), (0.8, 380 * k)]), turn + 0.10, -4)
    s.add("革", leather(f"si{take}", 24, 0.7, [(0, 0.3), (0.12, 1.0), (0.34, 0.0)], k), creak_at, 0)
    return s


def soldier_alert(take: int, sec: float) -> fo.Stack:
    """盾を構え、縁を剣で 1 打。仲間を呼ぶ拍子木のように、板が先に鳴る。"""
    k, hit = ((1.0, 0.16), (0.9, 0.20))[take]
    s = fo.Stack(sec)
    s.add("革", leather(f"sa{take}", 40, 1.7, [(0, 0.5), (0.10, 1.0), (0.18, 0.0)], k), 0.0, -8)
    s.add("板", board(f"sa{take}", 1.25 * k, 0.07), hit, 0)
    s.add("当たり", fo.knock(f"sa{take}", 500, 2300, 0.003), hit, -4)
    s.add("縁の鉄", fo.clank(f"sa{take}", 760 * k, 0.16, 4, 0.35), hit, -10)
    s.add("息", helm(f"sa{take}", [(0, 0.2), (0.10, 1.0), (0.42, 0.0)], [(0, 520 * k), (0.42, 880 * k)]), hit + 0.13, -4)
    return s


def soldier_windup(take: int, sec: float) -> fo.Stack:
    """革帯が締まりながら息を吸い、0.45 秒より前に止まる（盾打ちの判定）。"""
    k, rate = ((1.0, 30), (0.88, 25), (1.1, 34))[take]
    s = fo.Stack(sec)
    s.add("革", leather(f"sw{take}", rate, 2.2, [(0, 0.5), (0.08, 0.8), (0.28, 1.0), (0.36, 0.0)], k), 0.0, 0)
    s.add("息", helm(f"sw{take}", [(0, 0.4), (0.08, 0.9), (0.30, 1.0), (0.38, 0.0)], [(0, 480 * k), (0.38, 900 * k)], 0.2), 0.0, -10)
    s.add("布", fo.cloth(f"sw{take}", 0.28, 0.9, 2, 180, 1700), 0.04, -9)
    s.add("金具", fo.clank(f"sw{take}", 620 * k, 0.06, 3, 0.3), 0.06 + 0.05 * take, -18)
    return s


def soldier_hurt(take: int, sec: float) -> fo.Stack:
    k = (1.0, 0.88, 1.12)[take]
    s = fo.Stack(sec)
    s.add("息", helm(f"sh{take}", [(0, 0.9), (0.03, 1.0), (0.14, 0.45), (0.27 + 0.03 * take, 0.0)], [(0, 980 * k), (0.27, 420 * k)], 0.25), 0.0, -3)
    s.add("革", fo.cloth(f"sh{take}", 0.20, 1.0, 1, 170, 1500), 0.0, -5)
    s.add("革", leather(f"sh{take}", 46, 0.6, [(0, 1.0), (0.18, 0.0)], k), 0.03, -2)
    s.add("板", board(f"sh{take}", 1.1 * k, 0.03), 0.02 + 0.02 * take, -3)
    return s


def soldier_die(take: int, sec: float) -> fo.Stack:
    """膝 0.50 秒、体と盾 1.08 秒。盾は縁で回り、間が詰まって止まる。"""
    k = (1.0, 0.92)[take]
    s = fo.Stack(sec)
    s.add("息", helm(f"sd{take}", [(0, 0.3), (0.12, 1.0), (0.9, 0.0)], [(0, 820 * k), (0.9, 300 * k)], 0.6), 0.0, -4)
    s.add("革", leather(f"sd{take}", 34, 0.4, [(0, 0.8), (0.3, 1.0), (0.48, 0.0)], k), 0.06, -9)
    s.add("体", fo.thump(f"sd_knee{take}", 98 * k, 0.05, 1.6, 1.1, 1.6), 0.50, -4)
    s.add("革", fo.cloth(f"sd{take}", 0.4, 1.0, 3, 160, 1500), 0.50, -7)
    s.add("体", fo.thump(f"sd{take}", 74 * k, 0.09, 1.6, 1.1, 1.8), 1.04, -1)
    s.add("板", board(f"sd{take}", 0.95 * k, 0.09), 1.08, 0)
    s.add("縁の鉄", fo.clank(f"sd{take}", 520 * k, 0.18, 5, 0.35), 1.08, -11)
    at, gap, db = 1.08, (0.20, 0.23)[take], -5.0
    for i in range(7):  # 縁で回る。間が 0.76 倍ずつ詰まる
        at, gap, db = at + gap, gap * 0.76, db - 2.2
        s.add("板", board(f"sd_spin{take}{i}", (1.12 + 0.05 * i) * k, 0.035), at, db)
    s.add("鍵", fo.clank(f"sd_key{take}", 1240, 0.07, 3, 0.3), 1.16, -19)
    return s


def swing_shield(take: int, sec: float) -> fo.Stack:
    k = (1.0, 0.86)[take]
    s = fo.Stack(sec)
    s.add("本体", fo.whoosh(f"ss{take}", [(0, 200 * k), (0.09, 600 * k), (0.34, 240 * k)], [(0, 0.2), (0.04, 0.6), (0.09, 1.0), (0.17, 0.5), (0.34, 0.0)], 0.6, 0.7), 0.0, 0)
    s.add("押し", fo.thump(f"ss{take}", 104 * k, 0.045, 1.3, 1.2, 1.3), 0.045, -5)
    s.add("革", leather(f"ss{take}", 58, 0.6, [(0, 1.0), (0.16, 0.0)], k), 0.0, -8)
    return s


# ── 足。床の音に重ねて、だれの足かを分ける ──────────────────────────────────
def step_gear(take: int, sec: float) -> fo.Stack:
    """主人公: 濡れた外套の裾と、真鍮の金具。1 つは金具が鳴らない歩。"""
    s = fo.Stack(sec)
    s.add("布", fo.cloth(f"hem:gear{take}", 0.17, 0.45, 1, 260, 1900), 0.012, 0)
    ring = (-4, -9, None, -6)[take]
    if ring is not None:
        s.add("真鍮", fo.clank(f"buckle:gear{take}", 1180 + 95 * take, 0.075, 4, 0.35, ratios=(1.0, 1.52, 2.09, 5.1)), 0.028 + 0.006 * take, ring)
    return s


def step_bare(take: int, sec: float) -> fo.Stack:
    """民: 濡れた足の裏が張りつき、はがれる。踵が鳴らない。後から裾が床を擦る。"""
    k = (1.0, 0.88, 1.12)[take]
    s = fo.Stack(sec)
    s.add("足の裏", core.band(fo.knock(f"sb{take}", 220 * k, 1300 * k, 0.010), None, 1700, 1), 0.0, 0)
    s.add("足の裏", fo.thump(f"sb{take}", 118 * k, 0.026, 1.2, 1.3, 1.1), 0.0, -4)
    s.add("はがれ", fo.splash(f"sb{take}", 0.12, 500, 1700, 0.02, 1.0), 0.10 + 0.012 * take, -9)
    s.add("布", fo.cloth(f"sb{take}", 0.24, 1.0, 2, 160, 1500), 0.08, -7)
    return s


def step_boot(take: int, sec: float) -> fo.Stack:
    """兵: 水を吸った革の底。踏むと中の水が鳴る。"""
    k = (1.0, 0.9, 1.08)[take]
    s = fo.Stack(sec)
    s.add("底", fo.thump(f"so{take}", 142 * k, 0.028, 1.4, 1.1, 1.4), 0.0, 0)
    s.add("底", fo.knock(f"so{take}", 350, 1500, 0.005), 0.0, -6)
    s.add("革", leather(f"so{take}", 70, 1.5, [(0, 0.6), (0.05, 1.0), (0.13, 0.0)], k), 0.035, -7)
    s.add("水", th.gurgle(f"so{take}", [(0, 1.0), (0.09, 0.3), (0.12, 0.0)], 60, 260 * k, 700), 0.03, -9)
    return s


def step_wade(take: int, sec: float) -> fo.Stack:
    """大型が浅瀬を割る。すねが水を押し、足が底に着き、水が閉じる。"""
    k = (1.0, 0.88, 1.1)[take]
    s = fo.Stack(sec)
    s.add("押す水", surge(f"wa{take}", [(0, 170 * k), (0.10, 520 * k), (0.5, 210 * k)], [(0, 0.5), (0.05, 1.0), (0.18, 0.6), (0.5, 0.0)]), 0.0, 0)
    s.add("飛沫", fo.splash(f"wa{take}", 0.5, 330 * k, 1900, 0.09, 1.0), 0.01, -4)
    s.add("閉じる水", th.gurgle(f"wa{take}", [(0, 1.0), (0.2, 0.7), (0.36, 0.0)], 32, 130 * k, 430), 0.12, -6)
    s.add("しずく", rain(f"wa{take}", 0.4, 9, 420, 1500, 0.5), 0.25, -14)
    return s


def step_giant(take: int, sec: float) -> fo.Stack:
    k, lag = ((1.0, 0.09), (0.92, 0.11), (1.07, 0.08), (0.96, 0.12))[take]
    s = fo.Stack(sec)
    s.add("足", fo.thump(f"gi_st{take}", 48 * k, 0.085, 1.9, 0.9, 2.2), 0.0, 0)
    s.add("足", ins.drum(f"gi_st{take}", 58 * k, 0.35, 0.8, 0.1, 0.5).reshape(-1), 0.0, -6)
    s.add("足", fo.thump(f"gi_toe{take}", 82 * k, 0.04, 1.5, 1.1, 1.6), lag, -8)
    s.add("擦れ", sfx_body.grind(f"gi_st{take}", 0.28, 160 * k, 900, 0.09), 0.05, -13)
    return s


TELL, SWING = 0.012, 0.03  # 高さの揺らぎ。予備動作は、技の違いを崩さないよう小さく
DUCK = {"duck": [-4, 0.7, 0.4]}  # 予備動作の声の間、曲を引く（audio.md 6.6）
STEP = {"press": 5.0, "pitch": 0.06}
RECIPES: dict[str, Recipe] = {
    "garum_voice": Recipe(garum_voice, 0.1, TELL, loud=-23, extra=DUCK), "garum_sweep_voice": Recipe(garum_sweep_voice, pitch=TELL, press=6, loud=-22, extra=DUCK),
    "garum_combo_voice": Recipe(garum_combo_voice, pitch=TELL, press=6, loud=-22, extra=DUCK), "garum_slam_voice": Recipe(garum_slam_voice, pitch=TELL, press=6, loud=-22, extra=DUCK),
    "garum_thrust_voice": Recipe(garum_thrust_voice, pitch=TELL, press=6, loud=-22, extra=DUCK), "garum_scoop_voice": Recipe(garum_scoop_voice, pitch=TELL, press=6, loud=-22, extra=DUCK),
    "garum_shove_voice": Recipe(garum_shove_voice, pitch=TELL, press=6, loud=-22, extra=DUCK),
    "swing_oar_sweep": Recipe(swing_oar_sweep, 0.1, SWING), "swing_oar_slam": Recipe(swing_oar_slam, pitch=SWING),
    "swing_oar_thrust": Recipe(swing_oar_thrust, pitch=SWING),
    "oar_splash": Recipe(oar_splash, 0.3, SWING), "oar_scoop": Recipe(oar_scoop, 0.25, SWING), "wave_fly": Recipe(wave_fly, 0.15, SWING),
    "garum_charge": Recipe(garum_charge, 0.2, 0.02, loud=-18), "garum_intro": Recipe(garum_intro, 0.1), "garum_die": Recipe(garum_die, 0.2),
    "soldier_idle": Recipe(soldier_idle, 0.2, press=8), "soldier_alert": Recipe(soldier_alert, 0.1), "soldier_windup": Recipe(soldier_windup, press=6, loud=-25),
    "soldier_hurt": Recipe(soldier_hurt), "soldier_die": Recipe(soldier_die, 0.1), "swing_shield": Recipe(swing_shield),
    # 真鍮と裾は、床の音より 15 dB ほど下。検査の下限（−24 dBFS）で書き出し、残りは volume で下げる
    "step_gear": Recipe(step_gear, extra={"volume": -10}, **STEP), "step_bare": Recipe(step_bare, loud=-36, **STEP),
    "step_boot": Recipe(step_boot, loud=-36, **STEP), "step_wade": Recipe(step_wade, 0.15, loud=-28, **STEP),
    "step_giant": Recipe(step_giant, 0.1, loud=-28, **STEP),  # 戦いの間ずっと鳴る。振り（約 −20）より 8 dB 下
}
TELLS = ["garum_sweep_voice", "garum_combo_voice", "garum_slam_voice", "garum_thrust_voice", "garum_scoop_voice", "garum_shove_voice", "garum_voice"]
SAMPLE = [*TELLS, "swing_oar_sweep", "swing_oar_slam", "oar_splash", "swing_oar_thrust", "oar_scoop", "wave_fly", "garum_charge", "garum_intro", "garum_die",
          "soldier_idle", "soldier_alert", "soldier_windup", "swing_shield", "soldier_hurt", "soldier_die", "step_gear", "step_bare", "step_boot", "step_wade", "step_giant"]
PICTURES = {
    "tells": ["garum_sweep_voice_a", "garum_combo_voice", "garum_slam_voice_a", "garum_thrust_voice_a", "garum_scoop_voice_a", "garum_shove_voice", "garum_voice"],
    "swings": ["swing_oar_sweep_a", "swing_oar_slam", "swing_oar_thrust", "oar_splash", "oar_scoop", "wave_fly", "garum_charge"],
    "garum_scenes": ["garum_intro", "garum_die"],
    "soldier": ["soldier_idle_a", "soldier_alert_a", "soldier_windup_a", "soldier_hurt_a", "soldier_die_a", "swing_shield_a"],
    "feet": ["step_gear_a", "step_bare_a", "step_boot_a", "step_wade_a", "step_giant_a"],
}

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(sheet.run("AUD-4c", RECIPES, OUT, SAMPLE, PICTURES, sys.argv[1:]))
