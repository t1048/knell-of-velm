"""道具の絵を assets/ui/items/ に作る（docs/design/ui.md 7 章。全部で 13 枚）。
武器と盾は .glb を横から写した白い影絵。まだ .glb が無い武器は飛ばすので、できたら動かし直す。
使い方: .venv/Scripts/python tools/ui/make_items.py [一覧の画像の保存先]"""
import json
import math
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image

from strokes import Canvas, arc, rounded

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "assets/ui/items"
MODELS = ROOT / "assets/characters/weapons"
ARMS = {"keeper_sword": 45, "cleaver": 45, "long_spear": 45, "royal_sword": 45, "keeper_shield": 0}  # 傾き 度
C = 64
items = {}


def item(name):
    items[name] = Canvas()
    return items[name]


def read_mesh(path):
    """根の変換を持たない .glb（武器の約束）の、全部の三角形。"""
    raw = path.read_bytes()
    size = struct.unpack_from("<I", raw, 12)[0]
    doc = json.loads(raw[20:20 + size])
    blob = raw[28 + size:]
    kinds = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}

    def read(index):
        a = doc["accessors"][index]
        view = doc["bufferViews"][a["bufferView"]]
        kind = np.dtype(kinds[a["componentType"]])
        parts = {"SCALAR": 1, "VEC3": 3}[a["type"]]
        stride = view.get("byteStride", kind.itemsize * parts)
        start = view.get("byteOffset", 0) + a.get("byteOffset", 0)
        rows = np.ndarray((a["count"], parts), kind, blob, start, (stride, kind.itemsize))
        return rows.copy()

    return [read(p["attributes"]["POSITION"])[read(p["indices"]).reshape(-1, 3)]
            for mesh in doc["meshes"] for p in mesh["primitives"]]


def silhouette(name, tilt):
    path = MODELS / (name + ".glb")
    if not path.exists():
        print("まだ無い:", path.name)
        return
    faces = np.concatenate(read_mesh(path))
    spread = np.ptp(faces.reshape(-1, 3), axis=0)
    flat = faces[:, :, [0 if spread[0] > spread[2] else 2, 1]] * (1, -1)  # 広く見える側から
    turn = math.radians(tilt)
    flat = flat @ np.array([[math.cos(turn), math.sin(turn)], [-math.sin(turn), math.cos(turn)]])
    low, high = flat.reshape(-1, 2).min(0), flat.reshape(-1, 2).max(0)
    flat = (flat - (low + high) / 2) * (112 / (high - low).max()) + C
    canvas = item(name)
    for face in flat:
        canvas.fill([tuple(p) for p in face])


def drawings():
    wave = item("art_shockwave")
    for y, half, bulge in ((76, 34, 34), (50, 56, 42)):  # 先のとがった三日月の波が、前へ広がる
        wave.fill(arc(C, y, half, bulge, 180, 360, 40) + arc(C, y, half, bulge * 0.68, 360, 180, 40))
    wave.fill([(56, 92), (72, 92), (78, 112), (84, 118), (44, 118), (50, 112)])
    clear = item("art_clear")
    for r in (16, 34, 52):
        clear.line(arc(C, C, r, r, 0, 360, 72), 8)
    clear.dot(C, C, 5)
    shard = item("bell_shard")
    shard.shape([(38, 20), (84, 12), (76, 48), (98, 74), (80, 112), (24, 104), (34, 62)], 8)
    shard.line([(26, 92), (86, 100)], 6)
    for name, r in (("echo_small", 13), ("echo_large", 20)):
        echo = item(name)
        echo.dot(C, C, r)
        for more in ((22,) if name == "echo_small" else (18, 34)):
            echo.line(arc(C, C, r + more, r + more, -60, 60), 7)
            echo.line(arc(C, C, r + more, r + more, 120, 240), 7)
    vessel = item("clear_vessel")
    vessel.shape(arc(C, 52, 44, 58, 0, 180) + [(20, 52)], 8)
    vessel.line([(12, 52), (116, 52)], 8)
    vessel.fill([(64, 8), (74, 26)] + arc(C, 30, 11, 11, 0, 180, 12) + [(54, 26)])
    note = item("note")
    note.shape([(28, 12), (100, 12), (100, 104), (88, 96), (76, 110), (64, 98), (52, 112), (40, 100), (28, 108)], 8)
    for y in (36, 54, 72):
        note.line([(44, y), (84, y)], 6)
    vial = item("vial")
    vial.shape(rounded(38, 34, 90, 118, 16), 8)
    vial.fill(rounded(48, 70, 80, 108, 8))
    vial.line([(50, 34), (50, 14), (78, 14), (78, 34)], 8)


if __name__ == "__main__":
    for arm, angle in ARMS.items():
        silhouette(arm, angle)
    drawings()
    OUT.mkdir(parents=True, exist_ok=True)
    for key, canvas in items.items():
        canvas.save(OUT / (key + ".png"))
    print("items:", len(items), "/ 13")
    if len(sys.argv) > 1:
        page = Image.new("RGB", (150 * len(items), 150), (22, 36, 44))
        for i, key in enumerate(items):
            page.paste(items[key].image.resize((128, 128)), (i * 150 + 11, 11), items[key].image.resize((128, 128)))
        page.save(sys.argv[1])
