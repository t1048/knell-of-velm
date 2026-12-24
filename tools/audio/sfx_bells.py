"""灯鐘・三つの鐘・残響・拾い物・休息・死亡の音（audio.md 4.3、行 AUD-4b）。書き出しは sfx_world.py が行う。

鐘の役割は、高さ・立ち上がり・余韻で分ける。
- 灯鐘: A3。綿を巻いた撞木のようにゆっくり立ち上がり、高い倍音も金属音もない。暗い短 3 度の倍音を引いて、落ち着かせる。
- 三つの鐘: D3・F3・E♭3。遠い鐘（ambience.py）と同じ鋳型を、近くで強く打つ。
- 受け流し: D4 から。すぐ鳴り、金属音が立つ（sfx_combat.py）。
4 音目（完全 4 度下がる音）は、どこにも入れない（audio.md 1.2）。
"""

from __future__ import annotations

from dataclasses import replace

import numpy as np

import ambience
from kos import bell, core, foley as fo, players, space, throat as th

FAR_STEP = 2.4  # 遠い鐘どうしの間（data/audio_mix.json の far_bell_step と同じ）


def soft_start(x: np.ndarray, rise: float) -> np.ndarray:
    env = 1.0 - np.exp(-np.arange(len(x)) / core.SR / rise)
    return x * (env if x.ndim == 1 else env[:, None])


def cut(x: np.ndarray, seconds: float) -> np.ndarray:
    return x[:core.samples(seconds)]


def run_at(x: np.ndarray, speed: list[tuple[float, float]], seconds: float) -> np.ndarray:
    """再生の速さを動かす。speed は（秒, 倍）で、高さも一緒に動く。"""
    place = np.cumsum(core.curve(speed, seconds))
    return np.interp(place, np.arange(len(x)), x, right=0.0)


def mono(x: np.ndarray) -> np.ndarray:
    return x.mean(axis=1) if x.ndim == 2 else x


# ── 灯鐘 ───────────────────────────────────────────
def hearth(note: str = "A3", name: str = "hearth") -> bell.Bell:
    """灯鐘。基音と 1 オクターブ下を太く、短 3 度を引く。うなりは寝息ほどの速さ。"""
    return bell.Bell(name, note, ring=22.0, beat=0.16, bright=-7.0, metal=-60.0, thud=-26.0, rough=0.002,
                     levels={"hum": 2.0, "prime": 3.0, "tierce": -9.0, "quint": 1.0, "nominal": -5.0, "duodeciem": -6.0})


def flame_breath(name: str, seconds: float, top: float, fall: float) -> np.ndarray:
    """鐘に押されて、火が 1 度ふくらんで静まる。はぜは控えめ。"""
    t = core.time(seconds)
    env = np.where(t < top, (t / top) ** 1.6, np.exp(-(t - top) / fall))
    return core.band(fo.fire(name, seconds, 1.0, 0.16), 90, 1900, 1) * env


def rest_bell(take: int, sec: float) -> fo.Stack:
    s = fo.Stack(sec)
    tone = soft_start(bell.ring(hearth(), sec, 0.7, "rest"), 0.014)
    s.add("鐘", tone, 0.0, 0)
    s.add("撞木", fo.thump("rest", 104, 0.075, 1.25, 0.8, 1.1), 0.0, -13)
    s.add("響き", cut(space.reverb(core.band(tone, 100, 1500), "crypt", 0.0, -120.0), sec), 0.0, -9)
    s.add("火", flame_breath("rest", 3.2, 0.55, 0.75), 0.10, -19)
    return s


def rest_bell_first(take: int, sec: float) -> fo.Stack:
    """塩と錆が割れ、鳴り、火がつき、3 度上の C5 が重なって上へ開く。打った音は 0 秒から鳴らし、割れは同時に散らす。"""
    s = fo.Stack(sec)
    for i, (at, freq, db) in enumerate(((0.0, 620, -15), (0.07, 880, -18), (0.19, 740, -21))):
        s.add("錆", fo.snap(f"first{i}", freq, 0.22, 10), at, db)
    s.add("錆", fo.crumble("first", 1.1, 46, 1100, 3400, 0.30, 1.8), 0.05, -26)
    low = soft_start(bell.ring(hearth(), sec, 0.7, "rest"), 0.014)
    s.add("鐘", low, 0.0, 0)
    s.add("撞木", fo.thump("rest", 104, 0.075, 1.25, 0.8, 1.1), 0.0, -12)
    s.add("着火", flame_breath("first", 4.0, 0.42, 1.2), 0.42, -13)
    high = bell.ring(replace(hearth("C5", "hearth_c"), ring=9.0), sec - 0.95, 0.55, "first")
    s.add("開く", soft_start(high, 0.16), 0.95, -9)
    # 響きが遅れて満ちる: 始めは低い所だけ、2 秒かけて上まで開く
    both = mono(low).copy()
    both[core.samples(0.95):] += mono(high)[:len(both) - core.samples(0.95)] * 0.5
    wet = mono(cut(space.reverb(both, "tower", 0.0, -120.0), sec))
    opened = core.curve([(0, 0.0), (0.5, 0.15), (2.2, 1.0), (sec, 1.0)], sec)
    s.add("広がり", core.band(wet, 90, 700) * (0.35 + 0.65 * opened) + core.band(wet, 700, 2800) * opened, 0.0, -6)
    return s


def rest_hum(take: int, sec: float) -> fo.Stack:
    """輪。どの高さも 1 周で整数回なので、継ぎ目が切れない。"""
    n = core.samples(sec)
    s = fo.Stack(sec)
    t = np.arange(n) / n
    hum = np.zeros(n)
    for freq, level, slow in ((110.0, 1.0, 3), (220.0, 0.50, 4), (330.0, 0.10, 5), (440.0, 0.05, 7)):
        turns = round(freq * sec)
        hum += level * (np.sin(2 * np.pi * turns * t) + 0.38 * np.sin(2 * np.pi * (turns + slow) * t + 1.0))
    s.lay("鐘", hum * (0.8 + 0.2 * ambience.tide("灯鐘の息", n, (2, 5))), 0)
    lick = ambience.tide("灯鐘の火", n, (9, 17, 29, 43))
    s.lay("火", mono(ambience.hiss("灯鐘の火", n, 110, 620, 0.0)) * (0.35 + 0.65 * lick), -9)
    sparks = core.Canvas(sec, loop=True)
    gen = core.rng("灯鐘のはぜ")
    for i in range(20):
        sparks.add(core.fade_edges(fo.crumble(f"灯{i}", 0.10, 2, 1100, 2800, 0.2, 2.0), 0.0005, 0.02), i * sec / 20 + gen.uniform(0, 0.5), gen.uniform(-14, 0))
    s.lay("はぜ", mono(sparks.data), -20)
    return s


# ── 三つの鐘 ─────────────────────────────────────────
def cast(note: str) -> bell.Bell:
    """遠い鐘と同じ鋳型（名前が同じなら、うなりも同じ）。胴の D2 は大鐘だけの物なので付けない。"""
    return replace(bell.great(note), name="toll:" + note, ring=24.0, drone=None, metal=-15.0, thud=-7.0, bright=-2.0,
                   levels={"hum": -1.0, "prime": 2.0, "tierce": 0.0})


def sea_back(tone: np.ndarray, seconds: float) -> np.ndarray:
    """海へ出た音が、崖と水面から遅れて返る。"""
    return mono(cut(space.reverb(core.band(tone, 80, 900), space.Room(5.0, 3.6, 0.8, 0.42, 5), 0.0, -120.0), seconds))


def toll(note: str, answers: tuple[int, ...], start: float, sec: float) -> fo.Stack:
    """answers は、後から答える遠い鐘の番号（0 = D、1 = F、2 = E♭）。"""
    s = fo.Stack(sec)
    tone = bell.ring(cast(note), sec, 1.0, "toll")
    if answers:  # 遠い鐘が聞こえるよう、近い鐘を早めに引かせる
        tone = tone * np.exp(-np.maximum(core.time(sec) - start * 0.6, 0) / 3.2)[:, None]
    s.add("鐘", tone, 0.0, 0)
    s.add("丸太", fo.thump("toll:" + note, 58, 0.16, 1.7, 0.9, 1.8), 0.0, -7)
    s.add("丸太", fo.knock("toll:" + note, 180, 1100, 0.007), 0.0, -14)
    s.add("海の返り", sea_back(tone, sec), 0.0, -8)
    swell, crest = players.surf("toll:" + note, 0.8)
    s.add("海", core.band(mono(swell), 60, 900, 1), 0.0, -29)
    for i, pick in enumerate(answers):
        far = ambience.far_bell(pick, min(9.0, sec - start - FAR_STEP * i)).data
        s.add("遠い鐘", far, start + FAR_STEP * i, -10)
    return s


def toll_a(take: int, sec: float) -> fo.Stack:
    return toll("D3", (), 0.0, sec)


def toll_b(take: int, sec: float) -> fo.Stack:
    return toll("F3", (0, 1), 3.6, sec)


def toll_c(take: int, sec: float) -> fo.Stack:
    """遠い D・F・E♭ が 3.6・6.0・8.4 秒に答え、次の 1 打が来るはずの 12.0 秒には何も来ない。"""
    return toll("Eb3", (0, 1, 2), 3.6, sec)


def boss_down(take: int, sec: float) -> fo.Stack:
    s = fo.Stack(sec, stereo=True)
    dark = replace(cast("D3"), metal=-40.0, thud=-12.0, bright=-4.0, ring=13.0)
    tone = core.band(bell.ring(dark, sec, 0.8, "down"), None, 1500)
    s.add("鐘", cut(space.reverb(tone, "tower", -5.0), sec), 0.0, 0)
    s.add("重さ", fo.thump("down", 46, 0.22, 1.6, 0.6, 1.8), 0.0, -9)
    wave, crest = players.surf("down", 1.0, -0.2)
    s.add("海", wave[core.samples(crest - 3.0):], 0.0, -13)
    s.add("海", players.swell_bed("down", sec) * core.swell(sec, 2.6, 1.6)[:, None], 0.0, -20)
    return s


# ── 残響: 声になりかけた息と、水 ─────────────────────────────
def pool_voice(name: str, n: int) -> np.ndarray:
    """言葉になる手前の息。口の形の雑音が、ゆっくり開いて閉じる。輪。"""
    freq = np.fft.rfftfreq(n, 1 / core.SR)
    raw = np.fft.rfft(core.rng(name).standard_normal(n))
    out = np.zeros(n)
    for f, width, db, turns in ((430, 70, 0, (3, 5)), (820, 100, -3, (4, 7)), (1500, 170, -10, (3, 8)), (2450, 260, -19, (5, 9))):
        part = np.fft.irfft(raw * np.exp(-0.5 * ((freq - f) / width) ** 2), n)
        out += part / part.std() * core.gain(db) * ambience.tide(f"{name}{f}", n, turns) ** 1.4
    return out


def rubbed(name: str, n: int, notes: tuple[tuple[str, float], ...], sec: float) -> np.ndarray:
    """縁をこすった鐘。1 周で整数回の高さを、別々の遅さでふくらませる。"""
    t = np.arange(n) / n
    out = np.zeros(n)
    for note, level in notes:
        turns = round(core.hz(note) * sec)
        wave = np.sin(2 * np.pi * turns * t) + 0.5 * np.sin(2 * np.pi * (turns + 7) * t + 2.0)
        out += level * wave * (0.25 + 0.75 * ambience.tide(name + note, n, (2, 5, 7)))
    return out


def echo_pool(take: int, sec: float) -> fo.Stack:
    n = core.samples(sec)
    s = fo.Stack(sec)
    s.lay("こすった鐘", rubbed("溜まり", n, (("D5", 1.0), ("D6", 0.28), ("A5", 0.12)), sec), -3)
    s.lay("息", pool_voice("溜まりの息", n), -2)
    water = core.Canvas(sec, loop=True)
    gen = core.rng("溜まりの水")
    for i in range(9):
        piece = fo.drops(f"溜まり{i}", 0.9, 6, 420, 1500, 0.4)
        water.add(core.fade_edges(piece, 0.01, 0.2), i * sec / 9 + gen.uniform(0, 0.8), gen.uniform(-9, 0))
    s.lay("水", mono(space.reverb(water.data, "crypt", -4.0, loop=True)), -8)
    return s


def echo_drop(take: int, sec: float) -> fo.Stack:
    """胸の鐘の鳴りが逆に巻かれて体から抜け、低くなりながら水へ沈む。"""
    s = fo.Stack(sec)
    back = mono(bell.ring(bell.chest(), 1.0, 0.7, "drop"))[::-1]
    s.add("鐘", run_at(back, [(0, 1.15), (0.55, 1.0), (1.0, 0.62)], 1.05), 0.0, -2)
    s.add("息", th.sigh("drop", [(0, 0.0), (0.45, 0.6), (0.85, 1.0), (1.35, 0.0)], [(0, 1300), (0.8, 760), (1.35, 330)], 0.3), 0.0, -8)
    s.add("声", th.moan("drop", [(0, 214), (0.5, 190), (0.95, 128)], [(0, 0.0), (0.35, 0.8), (0.95, 0.0)], [(0, 0.5), (0.95, 0.0)], 0.4, 0.8, 0.2), 0.40, -8)
    s.add("水", fo.splash("drop", 0.5, 300, 1500, 0.09, 0.9), 0.93, -5)
    s.add("沈む", th.gurgle("drop", [(0, 0.8), (0.25, 1.0), (0.75, 0.0)], 24, 150, 560, 2.5), 0.96, -3)
    return s


def echo_recover(take: int, sec: float) -> fo.Stack:
    """溜まりの声が上へ吸い込まれ、割れた小鐘が、この時だけ濁らずに 1 回鳴る。"""
    s = fo.Stack(sec)
    loop = echo_pool(0, 10.0).data
    rise = core.curve([(0, 0.15), (0.55, 0.7), (0.80, 1.0), (0.90, 0.0)], 0.9)
    s.add("溜まり", run_at(loop, [(0, 0.8), (0.5, 1.15), (0.9, 2.0)], 0.9) * rise, 0.0, -5)
    s.add("息", th.sigh("recover", [(0, 0.1), (0.6, 0.7), (0.82, 1.0), (0.92, 0.0)], [(0, 480), (0.5, 900), (0.9, 2100)], 0.2), 0.0, -6)
    s.add("水", fo.drops("recover", 0.8, 22, 480, 2200, 0.55), 0.10, -9)
    whole = replace(bell.chest(), crack=0.0, metal=-24.0, bright=-2.0, ring=4.5, beat=0.9)
    tone = bell.ring(whole, sec - 0.88, 0.8, "whole")
    s.add("小鐘", tone, 0.88, 0)
    s.add("響き", cut(space.reverb(tone, "crypt", 0.0, -120.0), sec - 0.88), 0.88, -9)
    return s


def pickup(take: int, sec: float) -> fo.Stack:
    pitch, ting = ((1.0, 0.085), (0.9, 0.11))[take]
    s = fo.Stack(sec)
    s.add("指先", fo.clank(f"pick{take}", 1250 * pitch, 0.05, 4, 0.4), 0.0, -7)
    s.add("布", fo.cloth(f"pick{take}", 0.16, 0.3, 1, 260, 2200), 0.0, -8)
    small = bell.Bell("pick", "A5", ring=2.2, beat=1.4, bright=-5.0, metal=-30.0, thud=-40.0, levels={"hum": -2.0, "nominal": -8.0, "tierce": -8.0})
    s.add("鐘", bell.ring(small, sec - ting, (0.5, 0.4)[take], f"p{take}"), ting, -2)
    return s


def travel(take: int, sec: float) -> fo.Stack:
    """灯鐘の余韻が逆に巻いて集まり、暗くなり切る 0.7 秒の少し後に、水が頭の上で閉じる。"""
    s = fo.Stack(sec, stereo=True)
    long = space.reverb(bell.ring(hearth(), 1.6, 0.7, "rest"), "crypt", -5.0)[:core.samples(1.6)]
    s.add("鐘", long[::-1][core.samples(0.65):], 0.0, 0)
    s.add("吸う", th.sigh("travel", [(0, 0.1), (0.75, 1.0), (0.93, 0.0)], [(0, 380), (0.9, 900)], 0.4), 0.0, -18)
    s.add("水", core.band(fo.splash("travel", 1.0, 220, 1300, 0.16, 0.8), None, 1500), 0.90, -4)
    s.add("水", fo.thump("travel", 62, 0.13, 1.5, 0.6, 1.5), 0.90, -6)
    s.add("泡", th.gurgle("travel", [(0, 1.0), (0.4, 0.6), (1.2, 0.0)], 18, 140, 480, 3.0), 1.0, -9)
    after = core.band(cut(space.reverb(bell.ring(hearth(), 1.4, 0.4, "after"), "crypt", 0.0, -8.0), 1.45), None, 420)
    s.add("水の下", after, 0.95, -11)
    return s


def fall_death(take: int, sec: float) -> fo.Stack:
    """風が速まり、胸の小鐘が離れていき、1.34 秒に水で全部が切れる。"""
    s = fo.Stack(sec, stereo=True)
    hit = 1.34
    wind = fo.whoosh("fall", [(0, 240), (0.7, 520), (hit, 1250)], [(0, 0.15), (0.6, 0.5), (hit - 0.05, 1.0), (hit, 0.0)], 0.7, 0.6)
    s.add("風", wind, 0.0, -1)
    for i, (at, top) in enumerate(((0.06, 5000), (0.34, 2600), (0.66, 1500), (0.98, 900))):
        s.add("小鐘", core.band(bell.ring(bell.chest(), 0.36, 0.6, f"fall{i}"), None, top), at, -7 - 4 * i)
    s.add("水", fo.thump("fall", 54, 0.13, 2.0, 0.9, 2.2), hit, -1)
    s.add("水", core.band(fo.splash("fall", 0.45, 260, 1500, 0.08, 0.7), None, 1600), hit, -5)
    return s


def fog_pass(take: int, sec: float) -> fo.Stack:
    """冷たい息が左の耳から右へ抜け、後ろで低い D が遠のく。2.2 秒は、幕を抜けて歩き切る長さ。"""
    s = fo.Stack(sec, stereo=True)
    for name, side, late in (("l", -0.75, 0.0), ("r", 0.75, 0.42)):
        breath = th.sigh("fog_" + name, [(0, 0.0), (0.55, 1.0), (0.85, 0.75), (1.6, 0.0)], [(0, 520), (0.6, 1050), (1.6, 430)], 0.15)
        s.add("息", core.pan(breath, side), late, -2 if late else 0)
    low = core.band(bell.ring(replace(cast("D3"), metal=-60.0, thud=-40.0), sec, 0.5, "fog"), None, 420)
    s.add("低い D", soft_start(low, 0.12) * np.exp(-core.time(sec) / 0.9)[:, None], 0.10, -5)
    s.add("粒", fo.crumble("fog", 1.4, 34, 1800, 5200, 0.5, 0.8), 0.25, -27)
    return s
