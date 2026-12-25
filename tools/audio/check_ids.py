"""音の ID の照合: docs/design/audio.md と、データ・ほかの設計書の食い違いを探す。

    .venv/Scripts/python.exe tools/audio/check_ids.py        … 食い違いがあれば終了コード 1
    .venv/Scripts/python.exe tools/audio/check_ids.py --files … assets/audio と sounds.json の有無も見る
"""

from __future__ import annotations

import collections
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TICK = re.compile(r"`([a-z][a-z0-9_]*)`")
SURFACES = ("stone", "water", "sand", "wood", "metal")


def section(text: str, start: str, end: str) -> str:
    return text.split(f"\n{start}", 1)[1].split(f"\n{end}", 1)[0]


def cells(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def sound_rows(text: str) -> list[list[str]]:
    """「行」の列まで 10 列（5.2 は 9 列）そろった効果音の表の行。"""
    rows = [cells(line) for line in text.splitlines() if re.match(r"\| `[a-z0-9_]+` \|", line)]
    return [r for r in rows if re.fullmatch(r"(?:AUD|POL)-\d+[a-z]?", r[-1])]


def numbered(names: list[str]) -> list[str]:
    """同じ名前が 2 回出たら「名前 2」にする（atk_sweep は槍兵と鐘割りの 2 つある）。"""
    seen: collections.Counter = collections.Counter()
    out = []
    for name in names:
        seen[name] += 1
        out.append(name if seen[name] == 1 else f"{name} {seen[name]}")
    return out


def moves_of(combat: str) -> list[str]:
    """combat.md の 13・14 章の技。表の 1 列目の最後の ID。"""
    found: list[str] = []
    for line in section(combat, "## 13.", "## 15.").splitlines():
        first = cells(line)[0] if line.startswith("|") else ""
        ids = TICK.findall(first)
        if ids and len(cells(line)) > 10:
            found.append(ids[-1])
    return numbered(found)


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    read = lambda p: (ROOT / p).read_text(encoding="utf-8")
    audio, combat, ui = (read(f"docs/design/{n}.md") for n in ("audio", "combat", "ui"))
    rows = sound_rows(section(audio, "## 4.", "## 6."))
    ids = [r[0].strip("`") for r in rows]
    known, errors = set(ids), []

    def need(source: str, wanted, have=known) -> None:
        wanted = set(wanted)
        missing = sorted(wanted - set(have))
        print(f"{source}: {len(wanted)} 件、漏れ {len(missing)}")
        errors.extend(f"{source}: {m} が audio.md にない" for m in missing)

    errors += [f"同じ ID が 2 行ある: {i}" for i, n in collections.Counter(ids).items() if n > 1]
    for path in sorted((ROOT / "data/moves").glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        lines = [*data.get("clips", {}).values(), *data.get("moves", {}).values()]
        need(f"data/moves/{path.name} の sfx", {e[2] for x in lines for e in x.get("events", []) if e[1] == "sfx"})
    need("ui.md 8 章の画面の音", re.findall(r"^\| `(ui_[a-z_]+)` \|", section(ui, "## 8.", "## 9."), re.M))
    need("床の材質 5 の足音", {f"step_{s}" for s in SURFACES})

    link = section(audio, "### 3.2", "## 4.")
    rows_of = [cells(x) for x in link.splitlines() if x.startswith("| ") and TICK.search(x)]
    table = [r for r in rows_of if not r[0].startswith("`")]  # 1 列目が声の ID の表は、下で別に見る
    voices = {r[0].strip("`"): TICK.findall(r[3]) for r in rows_of if r[0].endswith("_voice`")}
    listed = collections.Counter(m for v in voices.values() for m in v)
    owned = {m: r[2].strip("`") for r in table if r[0] in ("イゼル", "沈王") for m in TICK.findall(r[1])}
    print(f"イゼルと沈王の技と声: 技 {len(owned)}、声 {len(voices)}")
    errors += [f"{m}: 声の対応表に {listed[m]} 回出る" for m in sorted(set(owned) | set(listed)) if listed[m] != 1 or m not in owned]
    errors += [f"{m}: 3.2 の 2 つの表で声が違う" for m, v in owned.items() if m not in voices.get(v, [])]
    need("combat.md 13・14 章の技（3.2 の表）", moves_of(combat),
         numbered([m for r in table for m in TICK.findall(r[1])]))
    need("3.2 の表が使う ID", {m for r in table for c in r[2:] for m in TICK.findall(c)})
    events = [cells(x) for x in section(audio, "### 3.1", "### 3.2").splitlines() if x.startswith("| ")][1:]
    need("3.1 の出来事が使う ID", {m for r in events for m in TICK.findall(r[1])})

    songs = set(re.findall(r"^\| `([a-z]+)` \|", section(audio, "### 2.2", "### 2.3"), re.M))
    regions = json.loads(read("data/regions.json"))["regions"].values()
    bosses = json.loads(read("data/bosses.json"))["bosses"].values()
    # 空の ID は「鳴らさない」の指定（検証用の部屋。architecture.md 5.7）なので、漏れに数えない
    need("曲の ID（データと全体設計 6.3）", ({r["music"] for r in regions} | {b.get("music", "boss") for b in bosses}
         | {"title", "ending"}) - {""}, songs)
    beds = set(re.findall(r"^\| `([a-z]+)`（", section(audio, "### 5.1", "### 5.2"), re.M))
    need("環境音の ID", {r["ambience"] for r in regions} - {""}, beds)
    need("5.1 の時々鳴る音", re.findall(r"`(amb_[a-z_]+)`", section(audio, "### 5.1", "### 5.2")))

    owners = collections.Counter(r[-1] for r in rows)
    takes = collections.Counter()
    for r in rows:
        number = r[4] if len(r) == 10 else r[3]
        if not number.isdigit():
            errors.append(f"{r[0]}: 変化の数が読めない: {number}")
            continue
        takes[r[-1]] += int(number)
        if len(r) == 10 and r[7] not in ("近", "中", "遠", "広", "平", "画") or r[-2] not in "12345":
            errors.append(f"{r[0]}: 置き方か優先が決まりの外")
    print(f"\n効果音 {len(ids)} ID・{sum(takes.values())} ファイル、曲 {len(songs)}、環境音 {len(beds)}")
    print("行ごと（ID／ファイル）: " + "、".join(f"{k} {owners[k]}／{takes[k]}" for k in sorted(owners)))

    if "--files" in sys.argv:
        path = ROOT / "data/sounds.json"
        sounds = json.loads(path.read_text(encoding="utf-8"))["sounds"] if path.exists() else {}
        errors += [f"sounds.json にない: {i}" for i in sorted(known - set(sounds))]
        errors += [f"audio.md にない: {i}" for i in sorted(set(sounds) - known)]
        errors += [f"ファイルがない: {f}.wav" for s in sounds.values() for f in s["files"]
                   if not (ROOT / f"assets/audio/sfx/{f}.wav").exists()]
    print("\n".join(errors) if errors else "食い違い 0")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
