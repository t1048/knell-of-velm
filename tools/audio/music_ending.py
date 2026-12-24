"""曲 ending（AUD-8）: 結末。4 音が初めて最後まで鳴り、待たせた分だけ静かに解ける。

    .venv/Scripts/python.exe tools/audio/music_ending.py

50・4/4・28 小節・134.4 秒（1 拍 = 52,920 標本）。譜は score_ending.py。38.4 秒へ戻る。3 層:
ending = 風と遠い波（1〜8 小節だけ）、弦・琴・笛。ending_knell = 大鐘の 4 打と、その後に残る胴の息。
ending_silence = 低い声の 4 音（1 人 → 数人 → 十数人 → 全員）と、弦の下に残る声。32.0 秒に胸の割れた小鐘。
弔鐘は ending + ending_knell、沈黙は ending + ending_silence。沈黙には、大鐘も三つの鐘も入れない。

繰り返しの作り: 9〜28 小節は、終わりの余韻が 9 小節目へ回り込む輪。1 回目の 9 小節目にも同じ余韻が要るので、
28 小節目（終わらせない F の和音）を、36.0〜38.0 秒でそっと入れておく。弦が息を吸ってから歌い出すように聞こえる。
"""

from __future__ import annotations

import inspect
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path

import numpy as np
import soundfile as sf

sys.path.insert(0, str(Path(__file__).parent))
import score_ending as sheet  # noqa: E402
import sfx_orm  # noqa: E402
import sfx_world  # noqa: E402
from kos import bell, core, export, field, hall, instruments as ins, players, score, space, tune  # noqa: E402

METER = sheet.METER
LUFS, PEAK = -20.0, -2.0
LOOP = METER.at(sheet.LOOP_BAR) * METER.beat  # 38.4 秒
HEAD, BODY = core.samples(LOOP), core.samples(METER.seconds) - core.samples(LOOP)
LAYERS = [[0, 0, -80], [0, -80, 0], [0, -80, -80]]  # 弔鐘、沈黙、大鐘を orm_1〜4 で 1 打ずつ鳴らす時
OUT = tune.ROOT / "docs/screenshots/aud8"
AIR = (3.2, 1900.0, 0.040)  # 響きの秒、暗さ Hz、始まりの遅れ
FAR = (4.8, 1200.0, 0.070)  # 塔の下から上ってくる声
STRINGS = {  # 胴, 人数, 明るさ, 立ち上がり, 左右の中心, 広がり
    "弦・歌": ("cello", 5, 1500, 0.9, -0.10, 0.40), "弦・高": ("small", 5, 1500, 1.2, -0.30, 0.45), "弦・中": ("viola", 5, 1050, 1.4, 0.20, 0.50),
    "チェロ": ("cello", 4, 900, 1.4, 0.25, 0.30), "低弦": ("bass", 4, 760, 1.2, 0.0, 0.25),
}
WETS = {"弦・歌": -6.0, "弦・高": -4.0, "弦・中": -6.0, "チェロ": -7.0, "低弦": -11.0, "笛": -3.0, "琴": -6.0, "声・支え": -3.0, "声・支え上": -3.0}
WIRE = ("Bb1", "F2", "Bb2", "D3", "F3", "G3", "Bb3", "D4")  # 琴の、弾いていない弦
GROUPS = {
    "ending": {"弦・歌": -4.0, "弦・高": 0.0, "弦・中": -4.0, "チェロ": -5.0, "低弦": -8.0, "笛": -2.0, "琴": 5.0, "風": -15.0, "波": 2.0},
    "ending_knell": {"大鐘": -10.0, "胴の息": -14.0},
    "ending_silence": {"声・4 音": 0.0, "声・支え": -11.0, "声・支え上": -13.0, "胸の小鐘": -9.0},
}
WAVES = ((22.9, 0.70, -0.3), (27.2, 0.60, 0.35), (34.4, 0.66, -0.15))  # 砕ける秒、大きさ、岸のどちら側
BREATHS = ((9, 1), (12, 3), (17, 1), (21, 2), (25, 1))  # 大鐘の胴が、息のようにふくらむ所。どれも B♭ の和音


def whole(head: np.ndarray | None, body: np.ndarray | None) -> np.ndarray:
    """1〜8 小節（1 回だけ）と 9〜28 小節（輪）をつなぐ。輪の終わりを、36.0〜38.0 秒でそっと入れておく。"""
    out = np.zeros((HEAD + BODY, 2))
    if body is not None:
        t = np.arange(HEAD) / core.SR
        rise = np.clip((t - (LOOP - 2.4)) / 2.0, 0.0, 1.0)
        out[HEAD:] = body
        out[:HEAD] += body[BODY - HEAD:] * (rise * rise * (3 - 2 * rise))[:, None]
    if head is not None:  # 1 回だけの音は、38.4 秒までに消し切る
        n = min(len(head), HEAD)
        t = np.arange(n) / core.SR
        out[:n] += head[:n] * (0.5 + 0.5 * np.cos(np.pi * np.clip((t - (LOOP - 3.4)) / 3.0, 0.0, 1.0)))[:, None]
    return out


# ── 1〜8 小節 ──
def bells() -> np.ndarray:
    page = core.Canvas(LOOP)
    for i, at in enumerate(sfx_orm.TIMES):
        page.add(core.fade_edges(sfx_orm.strike(i, LOOP - at), 0.0005, 0.5), at)
    return page.data


def singer(name: str, events: list[players.Event], open_: float, attack: float, release: float, side: float, near: float) -> np.ndarray:
    """1 人の声。near 0〜1 が小さいほど、遠くこもる。"""
    x = players.hum_line(events, name, 1, open_, 0.07, attack=attack, release=release, center=side)
    return core.band(x, None, 700 + 1900 * near, 1) * (0.45 + 0.55 * near)


def crowd() -> np.ndarray:
    """1 人 → 数人（5）→ 十数人（14）→ 全員（34）。前の人は歌い続け、後の人は自分の音から入る。"""
    page, gen = core.Canvas(LOOP), core.rng("ending:crowd")
    d, f, e, b = (core.hz(n) for n in ("D3", "F3", "Eb3", "Bb2"))
    one, two, three, four = sfx_orm.TIMES
    for i in range(14):
        near = 0.62 if i == 0 else gen.uniform(0.15, 0.7)
        side = 0.0 if i == 0 else gen.uniform(-0.8, 0.8)
        begin = 0 if i == 0 else (1 if i < 5 else 2)
        late = 0.0 if i == 0 else gen.uniform(0.0, 0.22)
        line = [(one, 4.75, d, 0.50, False), (two, 4.75, f, 0.55, True), (three, 1.95 + gen.uniform(-0.12, 0.12), e, 0.60, True)][begin:]
        start = line[0][0]
        events = [(at - start + 0.02, long, freq * 2 ** (gen.normal(0, 5) / 1200), force * gen.uniform(0.85, 1.1), slur) for at, long, freq, force, slur in line]
        page.add(singer(f"crowd{i}", events, 0.45 + 0.1 * begin, 0.40, 0.45, side, near), start + late, 0.0 if i == 0 else -5.0 if i < 5 else -8.0)
    # 4 つ目。旋律の B♭ がいちばん多く、上に D・F・B♭ が重なって、主和音になる。帰る人から順に声が止む
    parts = [b] * 16 + [core.hz("F3")] * 7 + [core.hz("D3")] * 5 + [core.hz("Bb3")] * 4 + [core.hz("D4")] * 2
    for i, freq in enumerate(parts):
        near, tune_ = gen.uniform(0.2, 0.9), freq == b
        late = 0.0 if i < 5 else gen.uniform(0.0, 0.35) if tune_ else gen.uniform(0.25, 1.1)
        long = gen.uniform(5.0, 9.5) - late
        x = singer(f"all{i}", [(0.02, long, freq * 2 ** (gen.normal(0, 6) / 1200), 0.60 * gen.uniform(0.85, 1.1), False)],
                   0.9, 0.42 if i < 5 else 0.7, 2.6, gen.uniform(-0.9, 0.9), near)
        page.add(x, four + late, -4.0 if tune_ else -7.5 if freq < 180 else -12.0)
    for note, db in (("Bb2", -13.0), ("F3", -18.0), ("D4", -25.0)):  # 口を開けた群れを薄く敷く
        page.add(ins.voices(note, 8.0, "ending", "o", "u", 9, 0.8, 3.5, 0.04), four, db)
    return hall.reverb(page.data, "far", FAR[0], 0.0, -4.0, *FAR[1:])


def chest() -> np.ndarray:
    """胸の割れた小鐘。低く、短く、割れた 1 回（沈黙の 32.0 秒）。"""
    page = core.Canvas(LOOP)
    cast = replace(bell.chest(), note="D4", ring=1.5, crack=0.85, metal=-20.0, bright=-3.0)
    page.add(bell.ring(cast, 2.2, 0.55, "ending"), 32.0, 0.0, 0.0)
    return space.reverb(page.data, "shore", -10.0)[:HEAD]


def wind() -> np.ndarray:
    """塔の上の風。4 つ目を待つ 7.2 秒で、いちばん聞こえる。"""
    gen, t = core.rng("ending:wind"), np.arange(HEAD) / core.SR
    level = np.interp(t, [0, 2, 9, 12.5, 16.4, 18.5, 24, 31, 35], [0, 0.35, 0.45, 0.95, 1.0, 0.45, 0.55, 0.4, 0.0])
    out = np.zeros((HEAD, 2))
    for low, high, db, turn in ((130, 420, 0.0, 0.17), (380, 900, -7.0, 0.29), (900, 2400, -19.0, 0.43)):
        gust = 0.72 + 0.4 * core.drift(gen, HEAD, turn * 2)
        x = core.band(gen.standard_normal((HEAD, 2)), low, high)
        out += x / x.std() * core.gain(db) * np.maximum(gust, 0.1)[:, None] * 0.25
    return out * level[:, None]


def sea() -> np.ndarray:
    page, t = core.Canvas(LOOP), np.arange(HEAD) / core.SR
    for i, (at, size, side) in enumerate(WAVES):
        x, crest = players.surf(f"ending{i}", size, side)
        page.add(core.band(x, None, 2200, 1), at - crest)
    return page.data + players.swell_bed("ending", LOOP) * np.interp(t, [19.0, 25.0], [0, 1])[:, None]


# ── 9〜28 小節 ──
def spot(bar: float, beat: float = 1.0) -> float:
    return (METER.at(bar, beat) - METER.at(sheet.LOOP_BAR)) * METER.beat


def hull() -> np.ndarray:
    """打たれていない大鐘の胴が、息のようにふくらんで引く。立ち上がり 1.8 秒。打った音にしない。"""
    n = BODY
    t, out, gen = np.arange(n) / core.SR, np.zeros((n, 2)), core.rng("ending:hull")
    level = np.zeros(n)
    for bar, beat in BREATHS:
        since = np.mod(t - spot(bar, beat), n / core.SR)
        level += np.where(since < 1.8, 0.5 - 0.5 * np.cos(np.pi * since / 1.8), np.exp(-(since - 1.8) / 3.2))
    for freq, db in ((core.hz("Bb1"), -2.0), (core.hz("F2"), -5.0), (core.hz("Bb2"), -3.0), (core.hz("F3"), -14.0), (core.hz("Bb3"), -17.0)):
        for add, weak in ((0.0, 1.0), (gen.uniform(0.2, 0.4), 0.35)):
            turns = round((freq + add) * n / core.SR) * core.SR / n  # 1 周で整数回
            for side in (0, 1):
                out[:, side] += np.sin(2 * np.pi * turns * t + gen.uniform(0, 6.28)) * weak * core.gain(db) * 0.25
    return out * level[:, None]


def played(part: str) -> np.ndarray:
    page, notes = core.Canvas(BODY / core.SR, loop=True), score.shifted(sheet.EVERY[part], -METER.at(sheet.LOOP_BAR))
    if part == "琴":
        for i, (at, _long, freq, force, _s) in enumerate(score.seconds(notes, METER, "ending:harp", loose=0.018, uneven=0.07)):
            page.add(players.harp(freq, 12.0 if freq < 120 else 8.0, force, f"ending{i}", strings=WIRE), at, 0.0, -0.22 + 0.10 * np.log2(freq / 150))
    else:
        voice = {
            "笛": lambda events, name: core.pan(players.flute_line(events, name, air=0.15, attack=0.18, release=0.7), 0.25),  # shore と同じ笛
            "声・支え": lambda events, name: players.hum_line(events, name, 6, 0.15, 0.05, attack=1.0, release=1.4, width=0.6),
            "声・支え上": lambda events, name: players.hum_line(events, name, 4, 0.15, 0.05, attack=1.1, release=1.4, width=0.75),
        }.get(part) or field.strings(*STRINGS[part])
        field.lines(page, "ending", part, notes, METER, voice)
    return hall.reverb(page.data, "ending", AIR[0], WETS[part], 0.0, *AIR[1:], loop=True)


HEADS = {"大鐘": bells, "声・4 音": crowd, "胸の小鐘": chest, "風": wind, "波": sea}


def render(part: str) -> np.ndarray:
    if part in HEADS:
        return whole(HEADS[part](), None)
    return whole(None, hull() if part == "胴の息" else played(part))


def recipe(part: str) -> str:
    own = {"大鐘": Path(sfx_orm.__file__).read_text(encoding="utf-8").split("RECIPES =")[0], "波": repr(WAVES), "胴の息": repr(BREATHS)}.get(part) or repr(sheet.EVERY.get(part))
    makers = {"声・4 音": (crowd, singer), "胴の息": (hull, spot)}.get(part) or (HEADS.get(part, played),)
    return repr((part, METER, own, STRINGS.get(part), WETS.get(part), WIRE if part == "琴" else 0, AIR, FAR)) + "".join(map(inspect.getsource, (whole, *makers))) + inspect.getsource(hall)


# ── 仕上げ ──
def tidy(x: np.ndarray) -> np.ndarray:
    """帯域の加工。1 回目の頭は続きの音と、輪は輪のまま加工するので、38.4 秒でも繰り返しでも段差が出ない。"""
    pad = np.zeros((core.samples(2.0), 2))
    first = tune.clear_cues(np.concatenate([x, pad]))[:HEAD]
    return np.concatenate([first, tune.clear_cues(x[HEAD:])])


def seams(x: np.ndarray) -> tuple[float, float, float, float]:
    """(1 回目に 38.4 秒を越える段差の比, 繰り返しの段差の比, 繰り返しの前後 0.1 秒の大きさの差 dB, 1 回目の終わりと繰り返しの終わり 0.1 秒の違い dB)。"""
    around = [x[HEAD - 256:HEAD], x[HEAD:HEAD + 256], x[-256:]]
    usual = np.mean([np.abs(np.diff(p, axis=0)).mean() for p in around]) + 1e-9
    size = core.samples(0.1)

    def loud(piece: np.ndarray) -> float:
        return core.to_db(np.sqrt((piece ** 2).mean()))
    same = loud(x[HEAD - size:HEAD] - x[-size:]) - loud(x[-size:])
    return (float(np.abs(x[HEAD] - x[HEAD - 1]).max() / usual), float(np.abs(x[HEAD] - x[-1]).max() / usual),
            loud(x[HEAD:HEAD + size]) - loud(x[-size:]), same)


def zone_row(name: str, x: np.ndarray) -> str:
    """4 つの音のそれぞれで、低い声（大鐘）がどの帯域にあるか。全体との差 dB と、その間の大きさ LUFS。"""
    cells = []
    for at, long in zip(sfx_orm.TIMES, (4.6, 4.6, 2.0, 6.0)):
        piece = x[core.samples(at):core.samples(at + long)]
        power, freq = np.abs(np.fft.rfft(piece.mean(axis=1))) ** 2, np.fft.rfftfreq(len(piece), 1 / core.SR)
        zones = "・".join(f"{10 * np.log10(power[(freq >= a) & (freq < b)].sum() / power.sum() + 1e-12):.0f}" for a, b in ((40, 100), (100, 200), (200, 400), (400, 800), (800, 3000)))
        cells.append(f"{export.loudness(piece):.1f}（{zones}）")
    return f"| {name} | " + " | ".join(cells) + " |"


def heard_at(x: np.ndarray, at: float) -> float:
    """打つ時刻から、その 1 打の山の 1/4 に着くまでのミリ秒（圧縮した後の音で）。"""
    piece = np.abs(x[max(0, core.samples(at) - 441):core.samples(at + 0.3)]).max(axis=1)
    before = piece[:441].max() if at else 0.0  # 前の打の余韻
    return float((np.argmax(piece > before + (piece.max() - before) * 0.25) - (441 if at else 0)) / core.SR * 1000)


def save_row() -> None:
    """data/music.json の結末の行だけを足す。ほかの担当が並行して書くので、ほかの行の文字には触らない。"""
    row = f'    "ending": {json.dumps({"stems": list(GROUPS), "layers": LAYERS, "loop_from": LOOP})}'
    lines = tune.TABLE.read_text(encoding="utf-8").split("\n")
    begin = next(i for i, line in enumerate(lines) if line.startswith('  "music": {'))
    end = next(i for i in range(begin, len(lines)) if lines[i].startswith("  }"))
    kept = [line for line in lines[begin + 1:end] if not line.startswith('    "ending":')]
    kept[-1] = kept[-1].rstrip(",") + ","
    text = "\n".join([*lines[:begin + 1], *kept, row, *lines[end:]])
    json.loads(text)
    tune.TABLE.write_text(text, encoding="utf-8", newline="\n")


def main() -> int:
    started = time.time()
    with ProcessPoolExecutor(min(3, export.WORKERS)) as pool:
        parts = tune.play(pool, render, "ending", {part: recipe(part) for gains in GROUPS.values() for part in gains})
        print(f"パート {time.time() - started:.0f} 秒", flush=True)
        raw, balance = {}, []
        for name, gains in GROUPS.items():
            x = tune.blend(parts, gains)
            balance += [f"{name}:", "", *tune.shares(pool, parts, gains, x), ""]
            raw[name] = tidy(x)
        base = raw["ending"] * core.gain(LUFS - 1.0 - export.loudness(raw["ending"][HEAD:]))  # 弦の所は、全体より 1 LU 静か
        stems = {"ending": base, **{name: tune.fit_layer(base, raw[name], LUFS) for name in list(GROUPS)[1:]}}
        del raw
        hold = np.minimum(*(export.calm_peaks(base + stems[name], PEAK) for name in list(GROUPS)[1:]))[:, None]
        paths = [tune.MUSIC / f"{name}.ogg" for name in stems]
        for path, x in zip(paths, stems.values()):
            export.write_ogg(path, x * hold)
        lowest = core.to_db(float(hold.min()))
        del base, stems, hold
        save_row()
        print(f"混ぜて書く {time.time() - started:.0f} 秒", flush=True)
        back = {name: tune.measured(path) for name, path in zip(GROUPS, paths)}
        mixes = {"弔鐘": back["ending"] + back["ending_knell"], "沈黙": back["ending"] + back["ending_silence"]}
        heard = {"弔鐘": OUT / "ending_knell.ogg", "沈黙": OUT / "ending_silence.ogg"}
        for name, path in heard.items():
            export.write_ogg(path, mixes[name])
        # 試聴: 繰り返しの継ぎ目の前後 12 秒（継ぎ目は 12.0 秒）と、大鐘だけ
        x, near = mixes["弔鐘"], core.samples(12.0)
        export.write_ogg(OUT / "ending_seam.ogg", np.concatenate([x[-near:], x[HEAD:HEAD + near]]) * np.interp(np.arange(2 * near) / core.SR, [0, 0.3, 23.0, 24.0], [0, 1, 1, 0])[:, None])
        export.write_ogg(OUT / "ending_bell.ogg", back["ending_knell"][:HEAD])
        figure = pool.submit(tune.roll, sheet.EVERY, METER, {k: v.astype(np.float32) for k, v in mixes.items()}, OUT / "ending.png", sheet.MARKS)
        sizes = {name: len(x) for name, x in back.items()}
        joints = {name: seams(x) for name, x in (back | mixes).items()}
        loud = {name: export.loudness(x) for name, x in mixes.items()}
        tops = {name: core.to_db(float(np.abs(x).max())) for name, x in (back | mixes).items()}
        struck = [core.to_db(float(np.abs(back["ending_knell"][core.samples(at):core.samples(at + 1.0)]).max())) for at in sfx_orm.TIMES]
        rises = [heard_at(back["ending_knell"], at) for at in sfx_orm.TIMES]
        hits = {name: sfx_world.strikes(back[name][:HEAD]) for name in list(GROUPS)[1:]}
        facts = [tune.describe(name, x) for name, x in (back | mixes).items()]
        zones = [zone_row(name, x) for name, x in (("大鐘だけ", back["ending_knell"]), ("声だけ", back["ending_silence"]), ("ending だけ（風）", back["ending"]), *mixes.items())]
        # 検査: 繰り返す所だけを 1 本の輪として渡す（38.4 秒へ戻る曲なので、ファイルの頭と終わりはつながらない）
        rings = []
        for name, x in (back | mixes).items():
            rings.append(tune.CACHE / f"ending_loop_{name}.wav")
            sf.write(rings[-1], x[HEAD:], core.SR, subtype="PCM_16")
        del back, mixes, x
        figure.result()
    checks = [export.check(rings[i:i + 3], "bgm", "--min-peak-db", "-40") for i in (0, 3)]  # 3 本ずつ（1 本 700 MB 使う）
    checks += [export.check(paths, "bgm", "--min-peak-db", "-40", "--max-rms-diff-db", "120", "--seam-abs-exempt", "2")]  # 全体は割れ・山・長さだけ
    for path in rings:
        path.unlink()
    off = {name: size - round(METER.seconds * core.SR) for name, size in sizes.items()}
    rule = [x for x in score.fourth_note(sheet.EVERY, METER) if "4 音目まで" in x]
    mixes_of = list(loud)
    want = [sfx_orm.TIMES[3], sfx_orm.TIMES[0]]
    timed = all(any(abs(t - want[0]) <= 0.5 for t in h["Bb2"]) and not any(t < want[0] - 0.9 for t in h["Bb2"]) for h in hits.values())
    joined = all(a <= 4 and b <= 4 and abs(c) <= 3 for name in mixes_of for a, b, c, _d in [joints[name]])  # 層だけの頭と終わりはほぼ無音なので、重ねた音で見る
    good = all(ok for ok, _ in checks) and not any(off.values()) and len(rule) >= 3 and timed and joined and max(tops.values()) <= -1.0 and all(abs(v - LUFS) <= 1.0 for v in loud.values())
    tones = "、".join(f"{n} {v:.1f}" for n, v in zip(("D", "F", "E♭", "B♭"), struck))
    near = {name: score.resembles(sheet.EVERY[name])[:3] for name in ("弦・歌", "弦・高", "笛")}
    text = ["# ending（tools/audio/music_ending.py が書く）", "", f"- 4 音が最後まで続く所（1 以上が合格）: {'／'.join(rule)}",
            f"- 3 層の標本の数 {sizes}、設計の長さ {METER.seconds:.1f} 秒との差 {list(off.values())}、戻る所 {HEAD} 標本（{LOOP} 秒）",
            "- 重ねた時: " + "、".join(f"{name} {loud[name]:.1f} LUFS・山 {tops[name]:.1f} dBFS" for name in loud) + f"（目標 {LUFS}）。割れを防ぐために下げた最大 {lowest:.1f} dB", "",
            "| 音 | 1 回目に 38.4 秒を越える段差の比 | 繰り返しの段差の比（上限 4） | 前後 0.1 秒の大きさの差 dB | 1 回目と繰り返しで、手前 0.1 秒の違い dB |", "|---|---|---|---|---|",
            *(f"| {name} | {a:.2f} | {b:.2f} | {c:+.1f} | {d:.0f} |" for name, (a, b, c, d) in joints.items()), "",
            "4 音のそれぞれの大きさ LUFS（帯域 40-100・100-200・200-400・400-800・800-3000 Hz の、全体との差 dB）", "", "| 音 | D 0〜4.6 秒 | F 4.8〜9.4 | E♭ 9.6〜11.6 | B♭ 16.8〜22.8 |", "|---|---|---|---|---|", *zones, "",
            f"- 大鐘 4 打の山 dBFS: {tones}。打つ時刻からの遅れ ms: {'、'.join(f'{x:.1f}' for x in rises)}", "",
            "鳴り始めの秒（圧縮した後の音から。0.1 秒刻み）", "", "| 層 | " + " | ".join(sfx_world.NOTES) + " |", "|---|---|---|---|---|---|",
            *(f"| {name} | " + " | ".join("、".join(f"{t:.1f}" for t in v) or "なし" for v in h.values()) + " |" for name, h in hits.items()), "",
            *(f"- 似ている旋律 {name}: " + "、".join(f"{k} {a}/{b}" for k, a, b in rows) for name, rows in near.items()), "",
            *score.table(sheet.EVERY, METER), "", "## 実測（圧縮した後）", "", tune.HEAD, *facts, "", *balance, "```", *(line for _ok, line in checks), "```", ""]
    (OUT / "ending.md").write_text("\n".join(text), encoding="utf-8")
    stop = next(i for i, line in enumerate(text) if line.startswith("| 小節"))
    print("\n".join([*text[2:stop], *facts, *balance, *(line for _ok, line in checks)]))
    print(f"{time.time() - started:.1f} 秒、検査 {'合格' if good else '不合格'}")
    return 0 if good else 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
