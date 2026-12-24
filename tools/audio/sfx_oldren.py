"""沈王オルドレンの声・演出と技 4 種の音（audio.md 4.5、行 AUD-6b）。書き出しは sfx_saint_king.py が行う。

声は兜の中の、低い 1 人の歌。怒鳴らない。歌は D–F–E♭ の 3 音で必ず止まり、4 音目（完全 4 度下）はどこにも入れない（D-014）。
"""

from __future__ import annotations

from dataclasses import replace

import numpy as np

import sfx_body
from kos import bell, core, foley as fo, throat as th
from sfx_bells import mono
from sfx_breaker import rubble
from sfx_foes import groan, leather, rain, shaped, surge

# 兜の中の低い声。「o」が、鉄の空洞（300・720 Hz）で太る
MOUTH = ([(270, 90, 0), (700, 160, -15), (1900, 300, -34)],
         [(410, 110, 0), (780, 150, -4), (2150, 340, -16)])
SONG = tuple(core.hz(n) for n in ("D3", "F3", "Eb3"))  # 3 音で終わり。足さない
BLADE = replace(bell.great("D3"), name="king_blade", ring=5.0, drone=None, bright=-5.0, metal=-30.0, thud=-40.0,
                levels={"hum": 1.0, "prime": 2.0, "tierce": -8.0})  # 王の剣は、大鐘と同じ鉄を打った物。D だけで鳴る


def helm(x: np.ndarray) -> np.ndarray:
    return fo.unit(x + 0.55 * fo.unit(core.resonate(x, 300, 70)) + 0.30 * fo.unit(core.resonate(x, 720, 130)))


def chant(name: str, pitch: fo.Points, force: fo.Points, mouth: fo.Points, rough: fo.Points | None = None, air: float = 0.20, split: float = 0.55) -> np.ndarray:
    return helm(th.sing("king:" + name, pitch, force, mouth, MOUTH, rough, air, 11.0, 950.0, split))


def lullaby(name: str, long: float, short: float, last: float, falter: float) -> np.ndarray:
    """子守歌の 3 音（長・短・長）。3 音目の途中で、息だけ残して止まる。falter は声の割れの強さ。"""
    d, f, e = SONG
    a, b, c = long, long + short, long + short + last
    pitch = [(0, d * 0.97), (0.09, d), (a - 0.03, d), (a + 0.05, f), (b - 0.03, f), (b + 0.06, e), (c, e)]
    force = [(0, 0.0), (0.12, 0.8), (a * 0.7, 0.9), (a, 0.6), (a + 0.08, 0.85), (b, 0.65), (b + 0.12, 1.0), (c - 0.10, 0.8), (c, 0.0)]
    return chant(name, pitch, force, [(0, 0.35), (a, 0.6), (c, 0.5)], [(0, 0.05), (b, 0.1 * falter), (c, falter)], split=0.0)


def plates(name: str, count: int, seconds: float, pitch: float = 1.0) -> np.ndarray:
    """重い鎧の板がずれて、順に当たる。"""
    page, gen = core.Canvas(seconds), core.rng("plates:" + name)
    for i in range(count):
        at = (seconds - 0.2) * (i + 0.5 * gen.random()) / count
        page.add(fo.clank(f"{name}{i}", 300 * pitch * gen.uniform(0.85, 1.25), 0.13, 5, 0.32), at, gen.uniform(-8, 0))
        page.add(fo.thump(f"{name}{i}", 110 * pitch, 0.03, 1.4, 1.1, 1.3), at, gen.uniform(-10, -4))
    return mono(page.data)


def hum(name: str, seconds: float, force: float = 0.8) -> np.ndarray:
    return mono(bell.ring(BLADE, seconds, force, name))


# ── 声と演出 ──────────────────────────────────────────
def oldren_intro(take: int, sec: float) -> fo.Stack:
    """0.0 風／1.0 石の座から立つ／2.0 歌が 3 音まで来て、4.35 秒に止まる／4.6 振り向く（胸の鐘は主人公の側の音）／5.4 床から剣を抜く。"""
    s = fo.Stack(sec)
    s.add("風", fo.whoosh("ki", [(0, 210), (1.2, 330), (2.2, 190)], [(0, 0.4), (0.9, 1.0), (2.2, 0.0)], 0.6, 0.8), 0.0, -23)
    s.add("石", shaped(sfx_body.grind("ki", 0.85, 90, 800, 0.3), [(0, 0.5), (0.4, 1.0), (0.85, 0.0)]), 1.0, -6)
    s.add("石", fo.thump("ki", 52, 0.10, 1.5, 1.2, 1.7), 1.06, -4)
    s.add("鎧", plates("ki", 6, 0.95, 0.9), 1.05, -7)
    s.add("鎧", leather("ki", 17, 1.4, [(0, 0.4), (0.4, 1.0), (0.75, 0.0)], 0.7), 1.05, -13)
    s.add("歌", lullaby("intro", 0.92, 0.46, 0.97, 0.35), 2.0, -2)
    s.add("鎧", plates("ki_turn", 4, 0.7, 0.85), 4.62, -12)
    s.add("衣", fo.cloth("ki_turn", 0.6, 0.6, 2, 160, 1500), 4.62, -14)
    s.add("剣", fo.scrape("ki", 0.42, 900, 2100, 1.3, 0.7), 5.38, -7)
    s.add("剣", shaped(sfx_body.grind("ki_draw", 0.3, 160, 1300, 0.1), [(0, 1.0), (0.3, 0.0)]), 5.38, -8)
    s.add("剣", hum("ki", 0.55, 1.0), 5.44, -5)
    return s


def oldren_quick_voice(take: int, sec: float) -> fo.Stack:
    """二連斬り 0.65・乱れ 0.60・退き斬り 0.50 秒: 短く詰めた 1 声と、鎧の 1 打。0.42 秒より前に止まる。"""
    s = fo.Stack(sec)
    s.add("鎧", plates("kq", 2, 0.34, 1.15), 0.0, -5)
    s.add("声", chant("quick", [(0, 118), (0.12, 142), (0.36, 122)], [(0, 0.6), (0.05, 1.0), (0.22, 0.8), (0.38, 0.0)], [(0, 0.3), (0.15, 1.0), (0.36, 0.5)], [(0, 0.15), (0.36, 0.3)]), 0.0, 0)
    s.add("革", leather("kq", 46, 1.8, [(0, 0.8), (0.20, 1.0), (0.34, 0.0)], 0.9), 0.0, -8)
    return s


def oldren_thrust_voice(take: int, sec: float) -> fo.Stack:
    """突き 0.70 秒: 刃を引く擦れと声が、一緒に締まりながら上がる。0.58 秒で止まる。"""
    s = fo.Stack(sec)
    s.add("声", chant("thrust", [(0, 88), (0.3, 112), (0.56, 160)], [(0, 0.2), (0.15, 0.6), (0.50, 1.0), (0.58, 0.0)], [(0, 0.1), (0.55, 1.0)], [(0, 0.1), (0.56, 0.4)]), 0.0, 0)
    s.add("刃", shaped(fo.scrape("kt", 0.60, 900, 1700, 1.5, 0.7)[::-1], [(0, 0.3), (0.5, 1.0), (0.58, 0.0)]), 0.0, -4)
    s.add("革", groan("kt", 26, 3.2, [(0, 0.4), (0.45, 1.0), (0.57, 0.0)], (420, 860, 1500), 0.12), 0.0, -7)
    return s


def oldren_heavy_voice(take: int, sec: float) -> fo.Stack:
    """振り下ろし 1.15・跳び込み 1.20・響き割り 1.10 秒: 重さで声が低く沈み、鎧のきしみが遅くなって止まる。"""
    s = fo.Stack(sec)
    s.add("声", chant("heavy", [(0, 132), (0.35, 112), (0.86, 80)], [(0, 0.2), (0.2, 0.8), (0.6, 1.0), (0.88, 0.0)], [(0, 0.7), (0.86, 0.1)], [(0, 0.0), (0.86, 0.45)], 0.26), 0.0, 0)
    s.add("鎧", groan("kh", 26, 0.6, [(0, 0.8), (0.2, 1.0), (0.5, 0.0)], (330, 700, 1450), 0.16), 0.0, -3)
    s.add("鎧", groan("kh_b", 17, 0.45, [(0, 0.0), (0.25, 0.4), (0.62, 1.0), (0.84, 0.0)], (170, 390, 860), 0.16), 0.0, -2)
    s.add("鎧", plates("kh", 2, 0.45, 0.75), 0.0, -9)
    return s


def oldren_wide_voice(take: int, sec: float) -> fo.Stack:
    """大薙ぎ 1.00・大鐘 1.60 秒: 歌の 1 音目だけを、動かさずに長く伸ばす。ゆっくりふくらみ、剣の鉄が鳴り返す。

    大鐘は防げないので cue_unguardable が重なる。声は 200 Hz より下と 1000 Hz より上だけ、息と水も 1000 Hz より上に置き、間を空ける。
    """
    d = SONG[0]
    voice = chant("wide", [(0, d * 0.96), (0.12, d), (0.88, d)], [(0, 0.0), (0.15, 0.6), (0.62, 1.0), (0.88, 0.0)], [(0, 0.3), (0.62, 1.0), (0.88, 0.6)], [(0, 0.0), (0.88, 0.15)], 0.25, 0.0)
    s = fo.Stack(sec)
    s.add("声", core.band(voice, None, 205, 6), 0.0, 0)
    s.add("声", core.band(voice, 1000, 2800, 5), 0.0, -1)
    s.add("息", core.band(th.sigh("kw", [(0, 0.0), (0.2, 0.6), (0.62, 1.0), (0.88, 0.0)], [(0, 1100), (0.88, 1800)], 0.0, 1.0), 1000, 3000, 4), 0.0, -7)
    s.add("剣", core.band(shaped(hum("kw", 0.9, 0.7), [(0, 0.0), (0.3, 0.5), (0.7, 1.0), (0.9, 0.0)]), None, 205, 6), 0.0, -6)
    s.add("水", surge("kw", [(0, 900), (0.85, 1700)], [(0, 0.1), (0.7, 1.0), (0.88, 0.0)], 0.30), 0.0, -7)
    return s


def oldren_phase(take: int, sec: float) -> fo.Stack:
    """0.0 片ひざ／1.0・1.9・2.8・3.7 剣の柄が床を打ち、頭上の楔が抜けて落ちる／4.4 胴が動き始める／5.0 塩が一面に落ちる。

    5.0 秒の大鐘は入れない。クリップの events が oldren_toll を呼ぶ（曲を引く値と 8 秒の余韻を、そのまま使うため）。
    """
    s = fo.Stack(sec)
    s.add("ひざ", fo.thump("kp", 58, 0.10, 1.7, 1.2, 2.0), 0.12, -5)
    s.add("ひざ", plates("kp", 4, 0.55, 0.85), 0.05, -9)
    for i, at in enumerate((1.0, 1.9, 2.8, 3.7)):
        k = 1.0 - 0.05 * i  # 楔が減るほど、胴が低く応える
        s.add("柄", fo.thump(f"kp{i}", 78, 0.06, 1.7, 1.1, 2.0), at, -4 + i)
        s.add("柄", fo.knock(f"kp{i}", 300, 2200, 0.005), at, -7 + i)
        s.add("楔が抜ける", fo.clank(f"kp{i}", 520 * k, 0.32, 7, 0.5), at + 0.05, -4 + i)
        s.add("楔が抜ける", fo.scrape(f"kp{i}", 0.16, 1100, 2300, 1.2, 0.6), at + 0.04, -9)
        s.add("楔が落ちる", fo.clank(f"kp_fall{i}", 690 * k, 0.16, 6, 0.45), at + 0.56, -10)
        s.add("楔が落ちる", fo.thump(f"kp_fall{i}", 120, 0.03, 1.4, 1.1, 1.4), at + 0.56, -9)
        body = core.band(mono(bell.ring(bell.great("D3"), 0.85, 0.35, f"kp{i}")), None, 190, 2)
        s.add("胴", shaped(body, [(0, 0.0), (0.12, 1.0), (0.85, 0.0)]), at + 0.05, -9 + 2 * i)
    # 胴のうなり: 打った音の無い、低い倍音だけがふくらむ
    drone = core.band(mono(bell.ring(bell.great("D3"), 2.0, 0.6, "kp_drone")), None, 200, 2)[core.samples(0.2):]
    sway = 1.0 + 0.35 * np.sin(2 * np.pi * 1.7 * np.arange(len(drone)) / core.SR)
    s.add("胴", shaped(drone * sway, [(0, 0.0), (0.45, 0.6), (0.62, 1.0), (1.2, 0.5), (1.6, 0.0)]), 4.38, -1)
    s.add("綱と梁", groan("kp", 11, 1.8, [(0, 0.3), (0.45, 1.0), (0.65, 0.0)], (140, 310, 620)), 4.40, -8)
    s.add("塩", shaped(sfx_body.grind("kp", 1.0, 900, 4600, 0.2), [(0, 0.6), (0.12, 1.0), (1.0, 0.0)]), 5.0, -8)
    s.add("塩", fo.crumble("kp", 0.98, 120, 1200, 5200, 0.35, 1.6), 5.0, -6)
    return s


def oldren_die(take: int, sec: float) -> fo.Stack:
    """0.0 剣が落ちる／1.0 見上げて、歌おうとする／2.2 3 音目で止まる／鎧が座り込んで、動かなくなる。"""
    s = fo.Stack(sec)
    s.add("息", core.band(th.sigh("kd_king", [(0, 0.8), (0.08, 1.0), (0.4, 0.0)], [(0, 520), (0.4, 260)], 0.1, 0.65), None, 1500), 0.0, -10)
    s.add("剣", fo.thump("kd_king", 66, 0.08, 1.7, 1.0, 1.9), 0.16, -3)
    s.add("剣", fo.clank("kd_king", 330, 0.42, 8, 0.45), 0.16, -2)
    s.add("剣", hum("kd", 1.2, 1.0) * np.exp(-core.time(1.2) / 0.35), 0.17, -4)
    for i, (at, db) in enumerate(((0.40, -8), (0.56, -12), (0.66, -16))):
        s.add("剣", fo.clank(f"kd_king{i}", 350 + 14 * i, 0.16, 6, 0.4), at, db)
    s.add("歌", lullaby("die", 0.50, 0.27, 0.45, 0.8), 1.0, -3)
    s.add("息", core.band(th.sigh("kd_last", [(0, 0.5), (0.1, 0.8), (0.8, 0.0)], [(0, 480), (0.8, 220)], 0.0, 0.65), None, 1300), 2.24, -15)
    s.add("鎧", plates("kd_king", 4, 0.7, 0.8), 2.42, -12)
    s.add("鎧", fo.thump("kd_sit", 60, 0.09, 1.4, 1.2, 1.4), 2.62, -10)
    s.add("粒", fo.crumble("kd_king", 1.0, 14, 1100, 3200, 0.4, 1.6), 2.75, -21)
    return s


# ── 技 ────────────────────────────────────────────
def swing_king(take: int, sec: float) -> fo.Stack:
    """鳴る高さは 3 本とも同じ D。変えると、続けて振ったときに旋律に聞こえる。"""
    k, top = ((1.0, 0.12), (0.88, 0.13), (1.12, 0.11))[take]
    s = fo.Stack(sec)
    s.add("本体", fo.whoosh(f"kz{take}", [(0, 250 * k), (top, 1100 * k), (0.45, 330 * k)], [(0, 0.15), (top * 0.5, 0.5), (top, 1.0), (top + 0.08, 0.55), (0.45, 0.0)], 0.52, 0.5), 0.0, 0)
    s.add("重さ", fo.whoosh(f"kz_low{take}", [(0, 100), (top, 210 * k), (0.4, 115)], [(0, 0.2), (top, 1.0), (0.4, 0.0)], 0.5, 0.6), 0.0, -3)
    s.add("鳴り", shaped(hum(f"kz{take}", 0.46, 0.9), [(0, 0.2), (top, 1.0), (0.46, 0.0)]), 0.03, -6)
    return s


def oldren_toll(take: int, sec: float) -> fo.Stack:
    """大鐘。0.0 秒 = 輪が出る瞬間。打った音・胴・押される空気を同時に立て、8 秒かけて引く。この作品でいちばん大きい。"""
    s = fo.Stack(sec)
    s.add("鐘", mono(bell.ring(replace(bell.great("D3"), bright=3.0, metal=-3.0), sec, 1.15, "wave")), 0.0, 0)
    s.add("撞木", fo.thump("ko", 47, 0.20, 2.0, 1.0, 2.3), 0.0, -3)
    s.add("撞木", fo.knock("ko", 160, 2400, 0.009), 0.0, -2)
    s.add("押し", fo.whoosh("ko", [(0, 150), (0.25, 420), (2.2, 130)], [(0, 0.5), (0.08, 1.0), (0.6, 0.55), (2.2, 0.0)], 0.7, 0.9), 0.0, -8)
    s.add("塩", fo.crumble("ko", 1.8, 70, 1200, 4300, 0.35, 1.7), 0.10, -19)
    s.data = fo.drive(s.data, 2.4)  # 山を抑えるだけだと、打った瞬間が 1 秒ほど平らにつぶれる。わずかな歪みと半分ずつ分ける
    return s


def toll_slam(take: int, sec: float) -> fo.Stack:
    """剣が床を打ち、0.35 秒後に小さな輪。輪の鐘は A4 の暗い鳴りで、受け流し（D4・F4・E♭4、金属音が立つ）と分ける。"""
    ring = bell.Bell("king_ring", "A4", ring=3.2, beat=2.4, bright=-3.0, metal=-20.0, thud=-16.0, rough=0.006, levels={"hum": 2.0, "prime": 1.0})
    s = fo.Stack(sec)
    s.add("打", fo.knock("kl", 220, 2400, 0.009), 0.0, -4)
    s.add("打", fo.thump("kl", 50, 0.15, 2.1, 1.2, 2.4), 0.0, 0)
    s.add("床", fo.snap("kl", 420, 0.2, 12), 0.004, -5)
    s.add("床", rubble("kl", 0.8, 40, 0.2), 0.02, -8)
    s.add("剣", hum("kl", 0.5, 1.0), 0.0, -7)
    s.add("輪", mono(bell.ring(ring, 1.45, 0.9, "kl")), 0.35, -2)
    s.add("輪", fo.whoosh("kl", [(0, 320), (0.14, 1300), (0.60, 480)], [(0, 0.5), (0.06, 1.0), (0.25, 0.6), (0.60, 0.0)], 0.6, 0.7), 0.34, -4)
    return s


def tide_sweep(take: int, sec: float) -> fo.Stack:
    """0.03〜0.31 秒の長い薙ぎ。刃の後を、水の壁が追いかけて崩れる。"""
    k = (1.0, 0.89)[take]
    s = fo.Stack(sec)
    s.add("本体", fo.whoosh(f"kq{take}", [(0, 220 * k), (0.20, 980 * k), (0.60, 280 * k)], [(0, 0.2), (0.07, 0.6), (0.20, 1.0), (0.32, 0.7), (0.60, 0.0)], 0.55, 0.6), 0.0, 0)
    s.add("水の壁", surge(f"kq{take}", [(0, 160 * k), (0.26, 640 * k), (1.0, 220 * k)], [(0, 0.3), (0.12, 0.7), (0.27, 1.0), (0.5, 0.6), (1.0, 0.0)], 0.8), 0.02, 0)
    s.add("水の壁", fo.splash(f"kq{take}", 0.9, 340 * k, 2300, 0.20, 0.9), 0.24, -4)
    s.add("重さ", surge(f"kq_low{take}", [(0, 85), (0.25, 150 * k), (0.8, 85)], [(0, 0.3), (0.22, 1.0), (0.8, 0.0)], 0.4), 0.0, -4)
    s.add("鳴り", shaped(hum(f"kq{take}", 0.7, 0.9), [(0, 0.2), (0.2, 1.0), (0.7, 0.0)]), 0.02, -9)
    s.add("しずく", rain(f"kq{take}", 0.7, 26, 450, 2000, 0.4), 0.45, -11)
    return s
