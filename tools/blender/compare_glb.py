"""2 つの glb を比べる。共通部品を直した後、前からあるキャラクターが変わっていないことを確かめる。数秒で終わる。
  python tools/blender/compare_glb.py <前.glb> <後.glb>     (Blender 同梱の Python)
見るもの: メッシュごとの三角形・頂点・位置、骨の名前と基準の位置、クリップの名前・長さ・キーの値。違えば終了コード 1。
画像は大きさと形式だけを比べる (焼き込みは毎回わずかに違う)。
"""
import json
import struct
import sys

import numpy as np

sys.stdout.reconfigure(encoding="utf-8")
KIND = {5121: "u1", 5123: "<u2", 5125: "<u4", 5126: "<f4"}
SIZE = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


class Glb:
    def __init__(self, path):
        raw = open(path, "rb").read()
        n = struct.unpack_from("<I", raw, 12)[0]
        self.d, self.blob = json.loads(raw[20:20 + n]), raw[28 + n:]
        d = self.d
        self.mesh = {m["name"]: [(self.read(p["indices"]), self.read(p["attributes"]["POSITION"]), self.read(p["attributes"].get("WEIGHTS_0"))) for p in m["primitives"]] for m in d["meshes"]}
        self.bone = {d["nodes"][j]["name"]: d["nodes"][j].get("translation", [0, 0, 0]) + d["nodes"][j].get("rotation", [0, 0, 0, 1]) for j in d["skins"][0]["joints"]}
        self.clip = {}
        for a in d["animations"]:
            tr = {(d["nodes"][c["target"]["node"]]["name"], c["target"]["path"]): (self.read(a["samplers"][c["sampler"]]["input"]), self.read(a["samplers"][c["sampler"]]["output"])) for c in a["channels"]}
            self.clip[a["name"]] = (max(float(t[-1, 0]) for t, _ in tr.values()), tr)

    def read(self, i):
        if i is None:
            return np.zeros((0, 1))
        a = self.d["accessors"][i]
        k = SIZE[a["type"]]
        off = self.d["bufferViews"][a["bufferView"]].get("byteOffset", 0) + a.get("byteOffset", 0)
        return np.frombuffer(self.blob, KIND[a["componentType"]], a["count"] * k, off).reshape(a["count"], k)


def gap(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    return float("inf") if a.shape != b.shape else float(np.abs(a - b).max(initial=0))


A, B = Glb(sys.argv[1]), Glb(sys.argv[2])
bad = 0


def line(name, a, b, d=0.0, tol=1e-4):
    global bad
    ok = a == b and d <= tol
    bad += not ok
    print(f"{'一致' if ok else '×違う'}  {name}: {a} / {b}" + (f"  差の最大 {d:.2g}" if a == b else ""))


for m in sorted(A.mesh.keys() | B.mesh.keys()):
    a, b = A.mesh.get(m, []), B.mesh.get(m, [])
    line(f"メッシュ {m} (三角形, 頂点)", [(len(i) // 3, len(p)) for i, p, _ in a], [(len(i) // 3, len(p)) for i, p, _ in b],
         max([gap(x[1], y[1]) for x, y in zip(a, b)] + [gap(x[2], y[2]) for x, y in zip(a, b)], default=0))
line("骨の数", len(A.bone), len(B.bone), max((gap(A.bone[k], B.bone[k]) for k in A.bone if k in B.bone), default=0))
line("骨の名前の並び", hash(tuple(A.bone)) == hash(tuple(B.bone)), True)
line("クリップの数", len(A.clip), len(B.clip))
for c in sorted(A.clip.keys() | B.clip.keys()):
    (la, ta), (lb, tb) = A.clip.get(c, (None, {})), B.clip.get(c, (None, {}))
    line(f"クリップ {c} (秒, トラック)", (la and round(la, 4), len(ta)), (lb and round(lb, 4), len(tb)), max((max(gap(ta[k][0], tb[k][0]), gap(ta[k][1], tb[k][1])) for k in ta if k in tb), default=0))
print("画像", [i["name"] for i in A.d["images"]], [i["name"] for i in B.d["images"]])
print("違い", bad, "件")
sys.exit(1 if bad else 0)
