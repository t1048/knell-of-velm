"""塩の聖女イゼルの声と技 7 種の音（audio.md 4.5、行 AUD-6b）。書き出しは sfx_saint_king.py が行う。

声は 1 人の高い聖歌。叫ばず、塩で割れる。技の音は塩の結晶だけで作り、土や鉄は混ぜない。
3〜5 kHz は受け流しの合図の場所なので、結晶の鳴りの中心は 3 kHz までに置く。
"""

from __future__ import annotations

import numpy as np

import sfx_body
from kos import core, foley as fo, players, throat as th
from sfx_bells import mono
from sfx_deep import crust, salt
from sfx_foes import shaped

# 高い声の口。閉じた口は鼻へ抜け、上が弱い
MOUTH = ([(560, 260, 0), (1240, 260, -7), (2450, 380, -15)],
         [(820, 260, 0), (1450, 260, +1), (2650, 380, -7)])
D5 = core.hz("D5")


def aria(name: str, pitch: fo.Points, force: fo.Points, mouth: fo.Points, rough: fo.Points | None = None, air: float = 0.10) -> np.ndarray:
    return th.sing("izel:" + name, pitch, force, mouth, MOUTH, rough, air, 15.0, 4200.0)


def rub(name: str, freq: float, force: fo.Points) -> np.ndarray:
    """縁をこすった鐘を、手で断ち切る。予備動作の終わりに余韻を残さない。"""
    x = mono(players.rubbed(freq, force[-1][0] * 0.5, 1.0, "izel:" + name))[:core.samples(force[-1][0])]
    return shaped(x, force)


# ── 声 ────────────────────────────────────────────
def izel_intro(take: int, sec: float) -> fo.Stack:
    """0.0 口を閉じた歌／2.0 胸の鐘が揺れて、歌が止まる（鐘は主人公の側の音）／2.8 立って腕を広げ、声が割れる／3.8 塩の刃が伸びる。"""
    s = fo.Stack(sec)
    s.add("歌", aria("intro", [(0, D5 * 0.985), (0.25, D5), (2.05, D5)], [(0, 0.0), (0.45, 0.55), (0.85, 0.8), (1.25, 1.0), (1.65, 0.75), (1.92, 0.65), (2.03, 0.0)], [(0, 0.0), (2.05, 0.08)]), 0.0, -7)
    s.add("息", th.sigh("izel_in", [(0, 0.0), (0.3, 1.0), (0.42, 0.0)], [(0, 700), (0.42, 1500)], 0.0, 1.2), 2.36, -21)
    s.add("割れる声", aria("crack", [(0, D5), (0.30, D5 * 1.02), (0.62, D5 * 1.12), (0.98, D5 * 1.06)], [(0, 0.0), (0.08, 0.9), (0.40, 1.0), (0.98, 0.0)],
                    [(0, 0.2), (0.25, 1.0)], [(0, 0.0), (0.18, 0.2), (0.50, 0.9), (0.98, 1.0)]), 2.80, -1)
    s.add("塩", fo.snap("izel_open", 1150, 0.2, 14), 3.05, -7)
    s.add("塩", fo.crumble("izel_open", 1.0, 70, 1500, 5600, 0.3, 1.5), 3.08, -8)
    s.add("衣", fo.cloth("izel_open", 0.5, 0.2, 2, 260, 2600), 2.80, -16)
    for i, (size, force) in enumerate(((0.66, [(0, 0.5), (0.18, 1.0), (0.40, 0.0)]), (0.84, [(0, 0.0), (0.16, 0.2), (0.36, 1.0), (0.56, 0.0)]), (1.05, [(0, 0.0), (0.34, 0.2), (0.60, 1.0), (0.68, 0.0)]))):
        s.add("刃", salt(f"izel_grow{i}", 30 + 45 * i, 2.2, force, size), 3.78, -6 + i)  # 鳴る高さを受け渡して、伸びていく
    s.add("刃", fo.snap("izel_grow", 1420, 0.2, 10), 4.44, -3)
    s.add("粒", fo.crumble("izel_grow", 0.5, 16, 1800, 5200, 0.35), 4.48, -14)
    return s


def izel_dash_voice(take: int, sec: float) -> fo.Stack:
    """突進 0.70 秒: 切れ目のない 1 本が、せり上がって 0.60 秒で断ち切れる。"""
    s = fo.Stack(sec)
    s.add("声", aria("dash", [(0, 520), (0.2, 575), (0.58, 860)], [(0, 0.12), (0.20, 0.38), (0.50, 1.0), (0.55, 1.0), (0.60, 0.0)], [(0, 0.1), (0.5, 1.0)], [(0, 0.0), (0.35, 0.1), (0.6, 0.5)]), 0.0, 0)
    s.add("こすり", rub("dash", 575, [(0, 0.3), (0.45, 1.0), (0.58, 0.8), (0.62, 0.0)]), 0.0, -8)
    s.add("塩", salt("iv_dash", 40, 3.0, [(0, 0.2), (0.5, 1.0), (0.60, 0.0)], 0.8), 0.0, -10)
    return s


def izel_blade_voice(take: int, sec: float) -> fo.Stack:
    """塩刃 0.55 秒・引き斬り 0.45 秒: 短く切った 2 声。0.40 秒より前に止まる。"""
    s = fo.Stack(sec)
    for i, (at, f, db) in enumerate(((0.0, 640, -2), (0.20, 760, 0))):
        s.add("声", aria(f"blade{i}", [(0, f * 0.96), (0.05, f), (0.17, f * 0.97)], [(0, 0.5), (0.03, 1.0), (0.11, 0.9), (0.17, 0.0)], [(0, 0.7), (0.17, 1.0)], [(0, 0.25), (0.17, 0.3)]), at, db)
        s.add("こすり", rub(f"blade{i}", f, [(0, 0.8), (0.05, 1.0), (0.12, 0.8), (0.18, 0.0)]), at, db - 8)
        s.add("塩", fo.snap(f"iv_blade{i}", 1500 + 200 * i, 0.10, 5), at, db - 9)
    return s


def izel_ground_voice(take: int, sec: float) -> fo.Stack:
    """塩柱 0.90 秒・塩の輪 1.10 秒: いきなり高く立ち、長く沈んでいく。粗い塩のきしみが詰まってくる。0.76 秒で止む。

    輪は防げないので cue_unguardable（300〜700 Hz のざらつき）が重なる。そこを空けて、声もきしみも 750 Hz より上に置く。
    """
    s = fo.Stack(sec)
    voice = aria("ground", [(0, 1180), (0.12, 1120), (0.74, 770)], [(0, 0.9), (0.03, 1.0), (0.45, 0.85), (0.76, 0.0)], [(0, 1.0), (0.7, 0.3)], [(0, 0.0), (0.4, 0.15), (0.76, 0.5)])
    s.add("声", core.band(voice, 720, None, 3), 0.0, 0)
    s.add("こすり", core.band(rub("ground", 790, [(0, 0.2), (0.5, 1.0), (0.66, 0.8), (0.77, 0.0)]), 700, None, 2), 0.0, -9)
    s.add("塩", core.band(fo.creak("iv_ground", 0.76, 13, (980, 1540, 2300), 0.25, 5.5, 0.10) * core.swell(0.76, 0.3, 0.08), 750, None, 2), 0.0, -4)
    s.add("塩", fo.crumble("iv_ground", 0.62, 40, 1300, 3600, 0.6, 1.8)[::-1], 0.12, -9)
    return s


def izel_shard_voice(take: int, sec: float) -> fo.Stack:
    """塩片 0.80 秒: 1 つの声が 5 つに震えて分かれる。飛ぶ数を先に言う。0.68 秒で止む。"""
    s = fo.Stack(sec)
    for i in range(5):
        f, at = 700 + 14 * (i % 2), 0.137 * i
        s.add("声", aria(f"shard{i}", [(0, f), (0.13, f * 0.985)], [(0, 0.6), (0.015, 1.0), (0.045, 0.6), (0.08, 0.0), (0.13, 0.0)], [(0, 0.4), (0.13, 0.6)]), at, -5 + i * 1.1)
        s.add("塩", fo.clank(f"iv_shard{i}", 1580 + 90 * i, 0.07, 3, 0.35), at, -8 + i)
        s.add("こすり", rub(f"shard{i}", 700, [(0, 0.7), (0.02, 1.0), (0.06, 0.4), (0.085, 0.0)]), at, -12 + i)
    return s


def izel_die(take: int, sec: float) -> fo.Stack:
    """0.0 刃が粉になる／0.5 から長い声／1.0 手を組んで上を向く／2.2 その形で固まり、声が息になって止まる／塩が降って静まる。"""
    s = fo.Stack(sec)
    s.add("刃", fo.snap("id_blade", 1300, 0.2, 14), 0.0, -7)
    s.add("刃", fo.crumble("id_blade", 0.9, 80, 1700, 5600, 0.25, 1.3), 0.02, -9)
    s.add("声", aria("die", [(0, D5 * 0.94), (0.35, D5), (1.6, D5), (1.95, D5 * 0.985)], [(0, 0.0), (0.35, 0.55), (0.85, 1.0), (1.25, 0.7), (1.6, 0.45), (1.95, 0.0)],
                  [(0, 0.1), (0.7, 0.75), (1.5, 0.3), (1.95, 0.0)], [(0, 0.0), (1.2, 0.0), (1.7, 0.5), (1.95, 0.8)], 0.13), 0.42, 0)
    s.add("固まる", salt("id_set", 12, 5.0, [(0, 0.1), (0.7, 1.0), (0.86, 0.0)], 0.8), 1.42, -11)
    s.add("固まる", fo.snap("id_set", 760, 0.2, 9), 2.24, -8)
    s.add("固まる", fo.thump("id_set", 105, 0.05, 1.4, 1.2, 1.4), 2.25, -11)
    s.add("降る塩", shaped(sfx_body.grind("id_fall", 1.6, 1500, 5200, 0.25), [(0, 0.4), (0.3, 1.0), (1.0, 0.35), (1.6, 0.0)]), 2.26, -17)
    s.add("降る塩", fo.crumble("id_fall", 1.6, 70, 1500, 5400, 0.34), 2.28, -12)
    return s


# ── 技。判定の 0.03 秒前に鳴り始める物（刃・突進）と、判定の瞬間に鳴る物（柱・輪・塩片） ─────────────────
def swing_salt(take: int, sec: float) -> fo.Stack:
    k = (1.0, 0.88, 1.13)[take]
    s = fo.Stack(sec)
    s.add("本体", fo.whoosh(f"iw{take}", [(0, 700 * k), (0.08, 2300 * k), (0.32, 950 * k)], [(0, 0.2), (0.035, 0.6), (0.08, 1.0), (0.15, 0.5), (0.34, 0.0)], 0.34, 0.4), 0.0, 0)
    s.add("ガラス", fo.scrape(f"iw{take}", 0.24, 2300 * k, 3100 * k, 0.88, 0.5), 0.03, -7)
    s.add("重さ", fo.whoosh(f"iw_low{take}", [(0, 260), (0.08, 520 * k), (0.28, 280)], [(0, 0.2), (0.08, 1.0), (0.28, 0.0)], 0.45, 0.5), 0.0, -7)
    s.add("粒", fo.crumble(f"iw{take}", 0.22, 12, 1900, 5200, 0.35), 0.12, -13)
    return s


def salt_dash(take: int, sec: float) -> fo.Stack:
    """0.35 秒滑って近づき、止まる足で塩が砕けて散る。"""
    k = (1.0, 0.9)[take]
    s = fo.Stack(sec)
    s.add("滑る", shaped(sfx_body.grind(f"ix{take}", 0.55, 900 * k, 4300, 0.30), [(0, 0.35), (0.20, 0.7), (0.36, 1.0), (0.42, 0.4), (0.55, 0.0)]), 0.0, -2)
    s.add("風", fo.whoosh(f"ix{take}", [(0, 330 * k), (0.34, 1350 * k), (0.60, 520 * k)], [(0, 0.3), (0.10, 0.55), (0.34, 1.0), (0.44, 0.4), (0.62, 0.0)], 0.5, 0.7), 0.0, 0)
    s.add("蹴り", crust(f"ix{take}", 0.85 * k), 0.0, -4)
    s.add("止まる", crust(f"ix_stop{take}", 0.75 * k), 0.37, -2)
    s.add("粒", fo.crumble(f"ix{take}", 0.36, 34, 1500, 5200, 0.3, 1.4), 0.39, -7)
    return s


def salt_spikes(take: int, sec: float) -> fo.Stack:
    """1 打ごとに、床が割れて結晶が伸びる。9 打が 0.095 秒おきに走る。"""
    s = fo.Stack(sec)
    for i in range(9):
        at, k = 0.095 * i, 1.0 + 0.035 * i
        db = -0.45 * abs(i - 3)
        s.add("割れ", fo.snap(f"ik{i}", 720 * k, 0.16, 9), at, db - 1)
        s.add("突く", fo.thump(f"ik{i}", 92 * k, 0.035, 1.7, 1.2, 1.9), at + 0.008, db - 1)
        s.add("伸びる", fo.clank(f"ik{i}", 1240 * k, 0.09, 4, 0.4), at + 0.012, db - 9)
    s.add("粒", fo.crumble("ik", 1.3, 110, 1400, 5400, 0.45, 1.5), 0.04, -5)
    return s


def salt_ring(take: int, sec: float) -> fo.Stack:
    """こすっていた鐘が破れ、塩が輪になって外へ走る（0.2 秒で届き切る）。後は降る粒。"""
    s = fo.Stack(sec)
    s.add("破れ", fo.snap("ir", 560, 0.24, 16), 0.0, -1)
    s.add("打", fo.thump("ir", 62, 0.11, 2.0, 1.1, 2.2), 0.004, -1)
    s.add("鐘", mono(players.rubbed(core.hz("Eb5"), 0.02, 1.0, "ir"))[:core.samples(1.7)] * np.exp(-core.time(1.7) / 0.42), 0.0, -9)
    s.add("鐘", fo.clank("ir", core.hz("Eb5") * 1.03, 0.7, 6, 0.55), 0.003, -6)
    s.add("走る", fo.whoosh("ir", [(0, 420), (0.16, 1900), (0.75, 620)], [(0, 0.5), (0.05, 1.0), (0.22, 0.85), (0.75, 0.0)], 0.7, 0.8), 0.0, 0)
    s.add("粒", fo.crumble("ir", 1.6, 150, 1300, 5600, 0.22, 1.7), 0.03, -2)
    return s


def salt_shard(take: int, sec: float) -> fo.Stack:
    k = (1.0, 1.1, 0.91)[take]
    s = fo.Stack(sec)
    s.add("離れる", fo.snap(f"ij{take}", 1750 * k, 0.09, 5), 0.0, -2)
    s.add("鳴り", fo.clank(f"ij{take}", 1480 * k, 0.20, 4, 0.45), 0.006, 0)
    s.add("風", fo.whoosh(f"ij{take}", [(0, 900 * k), (0.07, 2200 * k), (0.32, 1100 * k)], [(0, 0.4), (0.05, 1.0), (0.32, 0.0)], 0.35, 0.5), 0.01, -3)
    return s


def shard_hit(take: int, sec: float) -> fo.Stack:
    k = (1.0, 0.86, 1.14)[take]
    s = fo.Stack(sec)
    s.add("割れ", fo.snap(f"ih{take}", 1180 * k, 0.12, 8), 0.0, 0)
    s.add("当たり", fo.thump(f"ih{take}", 175 * k, 0.022, 1.5, 1.2, 1.5), 0.004, -6)
    s.add("粒", fo.crumble(f"ih{take}", 0.34, 26, 1800, 5600, 0.22), 0.01, -4)
    return s


def pillar_break(take: int, sec: float) -> fo.Stack:
    """太い塩の柱。芯が折れ、塊が 5 つ落ち、砂が流れて止まる。"""
    s = fo.Stack(sec)
    s.add("折れ", fo.snap("ip", 380, 0.26, 18), 0.0, 0)
    s.add("折れ", fo.snap("ip_b", 640, 0.22, 12), 0.055, -4)
    s.add("打", fo.thump("ip", 55, 0.13, 2.0, 1.2, 2.3), 0.005, -1)
    for i, (at, k, db) in enumerate(((0.36, 1.0, -4), (0.55, 1.25, -7), (0.79, 0.85, -3), (1.12, 1.35, -9), (1.42, 1.1, -11))):
        s.add("塊", fo.thump(f"ip{i}", 88 * k, 0.06, 1.6, 1.3, 1.9), at, db)
        s.add("塊", fo.snap(f"ip{i}", 640 * k, 0.16, 8), at, db - 3)
        s.add("塊", fo.crumble(f"ip{i}", 0.4, 22, 1000, 3600, 0.25, 2.4), at + 0.01, db - 6)
    s.add("砂", shaped(sfx_body.grind("ip", 2.0, 800, 4300, 0.3), [(0, 0.6), (0.4, 1.0), (1.2, 0.4), (2.0, 0.0)]), 0.40, -14)
    s.add("砂", fo.crumble("ip_sand", 2.2, 130, 1300, 5200, 0.33), 0.1, -9)
    return s
