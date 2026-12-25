"""pck の中身の一覧と点検。

    python tools/release/list_pck.py [pck]

1. 入ってはいけない物（文書・道具・見本・確認用の部屋）が無いか。
2. コードと表に書かれた res:// の物が、全部入っているか。%s を含むパスは、手もとで当てはまる物を全部調べる。
3. 場面（.tscn・.tres）に書いた並びの値（Packed…Array・Array・Dictionary）が、書き出しで落ちていないか。
   Godot 4.8 は、場面をバイナリに直すとき、スクリプトの Packed…Array の値を黙って捨てることがある（REL-1）。
4. どこからも名前の出てこない素材（要らないかもしれない物）を、大きい順に知らせる。
"""
import re
import struct
import sys
from collections import defaultdict
from pathlib import Path

from common import NAME, OUT, ROOT

BANNED = re.compile(r"(?:^|/)_tmp|^(?:docs/|tools/|build/|compile_check|src/main/(?:samples/|test_)|src/world/levels/_sample/|src/bosses/sample_boss/)")
TEXT = {".gd", ".json", ".tscn", ".tres", ".gdshader", ".gdshaderinc", ".godot", ".import"}


def read(pck):
    """{パス: 大きさ}"""
    return {path: size for path, (_at, size) in read_places(pck).items()}


def read_places(pck):
    """{パス: (ファイルの中の位置, 大きさ)}"""
    with open(pck, "rb") as file:
        if file.read(4) != b"GDPC":
            raise ValueError("pck でない")
        version, *_engine = struct.unpack("<4I", file.read(16))
        _flags, base = struct.unpack("<IQ", file.read(12))
        if version >= 3:
            file.seek(struct.unpack("<Q", file.read(8))[0])
        else:
            file.read(64)
        files = {}
        for _ in range(struct.unpack("<I", file.read(4))[0]):
            length = struct.unpack("<I", file.read(4))[0]
            path = file.read(length).rstrip(b"\0").decode("utf-8").removeprefix("res://")
            offset, size = struct.unpack("<QQ", file.read(16))
            file.read(20)
            files[path] = (base + offset, size)
    return files


def find_lost(pck):
    """場面に書いてあるのに、書き出した物に名前の無い並びの値。["場面: 名前 = 値"]"""
    places = read_places(pck)
    lost = []
    with open(pck, "rb") as file:
        def load(path):
            file.seek(places[path][0])
            return file.read(places[path][1])
        for source in sorted([*(ROOT / "src").rglob("*.t[sr][ce][ns]"), *(ROOT / "assets").rglob("*.tres")]):
            path = source.relative_to(ROOT).as_posix()
            if path + ".remap" in places:
                body = load(re.search(r'path="res://([^"]+)"', load(path + ".remap").decode("utf-8")).group(1))
            elif path in places:
                body = load(path)
            else:
                continue
            if body[:4] == b"RSCC":  # 圧縮してある。中は見られない
                continue
            for name, value in re.findall(r"^(\w+) = ((?:Packed\w+Array|Array\[|Dictionary\[|\[|\{).*)$", source.read_text(encoding="utf-8"), re.M):
                if name.encode() not in body and not re.search(r"\((\[\]|\{\})?\)$|^\[\]$|^\{\}$", value):
                    lost.append(f"{path}: {name} = {value[:80]}")
    return lost


def has(files, path):
    return any(path + end in files for end in ("", ".remap", ".import"))


def check(pck, report=None):
    files = read(pck)
    lines = [f"pck: {pck}  {len(files)} 個  {sum(files.values()) / 1e6:.1f} MB"]
    groups = defaultdict(lambda: [0, 0])
    for path, size in files.items():
        key = "/".join(path.split("/")[:3 if path.startswith(("assets/", ".godot/")) else 2][:-1] or [path])
        if path.startswith(".godot/imported/"):
            key = ".godot/imported/*." + path.rsplit(".", 1)[-1]
        groups[key][0] += 1
        groups[key][1] += size
    for key, (count, size) in sorted(groups.items(), key=lambda row: -row[1][1]):
        lines.append(f"  {size / 1e6:8.2f} MB {count:5}  {key}")

    banned = sorted(path for path in files if BANNED.search(path))
    lines.append(f"入ってはいけない物: {len(banned)}")
    lines += [f"  {path}" for path in banned]

    # 書かれている名前
    named, patterns = defaultdict(set), defaultdict(set)
    sources = [path for folder in ("src", "data", "assets") for path in (ROOT / folder).rglob("*") if path.suffix in TEXT]
    for source in sources + [ROOT / "project.godot"]:
        here = source.relative_to(ROOT).as_posix()
        if BANNED.search(here):
            continue
        for path in re.findall(r'res://([^"\'\s\)\],]+\.\w+)', source.read_text(encoding="utf-8", errors="replace")):
            (patterns if "%" in path else named)[path].add(here)
    for pattern, users in patterns.items():
        for path in ROOT.glob(re.sub(r"%[sd]", "*", pattern)):
            named[path.relative_to(ROOT).as_posix()] |= users
    missing = []
    for path, users in sorted(named.items()):
        users = {user for user in users if user != path + ".import"}
        if users and not path.startswith(".godot/") and (ROOT / path).exists() and not has(files, path) and not BANNED.search(path):
            missing.append(f"{path}  ← {', '.join(sorted(users)[:3])}")
    lines.append(f"名前が書かれているのに入っていない物: {len(missing)}")
    lines += [f"  {row}" for row in missing]

    lost = find_lost(pck)
    lines.append(f"場面に書いた並びの値で、落ちた物: {len(lost)}")
    lines += [f"  {row}" for row in lost]

    # 名前の出てこない素材。大きさは、取り込んだ後の物
    unused = []
    for path in files:
        if path.endswith(".import"):
            asset = path.removesuffix(".import")
            users = {user for user in named.get(asset, ()) if user != path}
            if not users:
                text = (ROOT / path).read_text(encoding="utf-8", errors="replace")
                made = re.findall(r'res://(\.godot/imported/[^"]+)', text)
                unused.append((sum(files.get(name, 0) for name in set(made)), asset))
    lines.append(f"名前がどこにも出てこない素材（.scn・.res・.glb の中からの参照は数えていない）: {len(unused)}")
    lines += [f"  {size / 1e6:7.2f} MB  {path}" for size, path in sorted(unused, reverse=True)]
    if report:
        Path(report).write_text("\n".join(lines + ["", "全部:"] + [f"{size:10} {path}" for path, size in sorted(files.items())]),
                                encoding="utf-8")
    print("\n".join(line for line in lines if not line.startswith("  ")))
    print(f"（全部は {report}）" if report else "")
    return not banned and not missing and not lost


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else OUT / f"{NAME}.pck"
    sys.exit(0 if check(target, ROOT / "build/logs/pck.txt") else 1)
