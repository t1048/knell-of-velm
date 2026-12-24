"""書き出した glb を直接読んで確かめる。Blender も Godot も起動せず数秒で終わる。
  "D:/Program Files/Blender Foundation/Blender 5.3/5.3/python/bin/python.exe" tools/blender/check_glb.py [player]
見るもの: (1) data/moves/<ID>.json との名前・長さ・ループ・速さの差、(2) 足の滑り (mm)、(3) 前後左右を半分ずつ混ぜたときの滑り、(4) 布の高さと終わりの垂れ。
Godot の取り込みと同じ細かさ (.import の animation/fps) に取り直し、間は直線で補った動きを測る。
"""
import json
import os
import re
import struct
import sys

import numpy as np

sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ID = next((a for a in sys.argv[1:] if not a.startswith("--")), "player")
DIR = os.path.join(ROOT, "assets", "characters", ID)
raw = open(os.path.join(DIR, ID + ".glb"), "rb").read()
n = struct.unpack_from("<I", raw, 12)[0]
doc, blob = json.loads(raw[20:20 + n]), raw[28 + n:]
info = json.load(open(os.path.join(DIR, ID + "_clips.json"), encoding="utf8"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kov.clips import times  # noqa: E402
want = times(ID)["clips"]          # data/moves/<ID>.json。無い相手は moves_fallback.json の控え
nodes = doc["nodes"]
BAKE = float(re.search(r"animation/fps=(\d+)", open(os.path.join(DIR, ID + ".glb.import"), encoding="utf8").read()).group(1))
parent = {c: i for i, nd in enumerate(nodes) for c in nd.get("children", [])}
index = {nd.get("name"): i for i, nd in enumerate(nodes)}


def read(i):
    a, k = doc["accessors"][i], {"SCALAR": 1, "VEC3": 3, "VEC4": 4}[doc["accessors"][i]["type"]]
    off = doc["bufferViews"][a["bufferView"]].get("byteOffset", 0) + a.get("byteOffset", 0)
    return np.frombuffer(blob, "<f4", a["count"] * k, off).reshape(a["count"], k)


def nlerp(a, b, w):
    b = np.where((a * b).sum(-1, keepdims=True) < 0, -b, b)
    q = a * (1 - w) + b * w
    return q / np.linalg.norm(q, axis=-1, keepdims=True)


def at(ts, v, t, quat):
    i = np.clip(np.searchsorted(ts, t, side="right") - 1, 0, max(len(ts) - 2, 0))
    j = np.minimum(i + 1, len(ts) - 1)
    w = np.clip((t - ts[i]) / np.maximum(ts[j] - ts[i], 1e-9), 0, 1)[:, None]
    return nlerp(v[i], v[j], w) if quat else v[i] * (1 - w) + v[j] * w


class Clip:
    def __init__(self, an):
        self.name, self.tr = an["name"].replace("_loop_loop", "_loop"), {}       # export.retime を見る
        self.length = max(doc["accessors"][s["input"]]["max"][0] for s in an["samplers"])
        grid = np.append(np.arange(0, self.length - 1e-6, 1 / BAKE), self.length)
        for c in an["channels"]:
            s, p = an["samplers"][c["sampler"]], c["target"]["path"]
            if p != "scale":
                self.tr[c["target"]["node"], p] = (grid, at(read(s["input"])[:, 0], read(s["output"]), grid, p == "rotation"))

    def local(self, phase):
        """{(骨, 種類): 値}。phase は 0..1 の配列。"""
        t = np.asarray(phase) * self.length
        return {k: at(g, v, t, k[1] == "rotation") for k, (g, v) in self.tr.items()}


def mat(q):
    x, y, z, w = np.moveaxis(q, -1, 0)
    return np.stack([np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], -1), np.stack([2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], -1),
                     np.stack([2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)], -1)], -2)


def world(loc, name, m, cache):
    """骨の (回転, 位置)。loc: local() の結果、m: コマ数。"""
    i = index[name] if isinstance(name, str) else name
    if i not in cache:
        nd = nodes[i]
        R = mat(loc.get((i, "rotation"), np.tile(np.array(nd.get("rotation", [0, 0, 0, 1]), float), (m, 1))))
        p = loc.get((i, "translation"), np.tile(np.array(nd.get("translation", [0, 0, 0]), float), (m, 1)))
        if i in parent:
            Rp, pp = world(loc, parent[i], m, cache)
            R, p = Rp @ R, pp + np.einsum("nij,nj->ni", Rp, p)
        cache[i] = (R, p)
    return cache[i]


STEPS = 240
PH = np.arange(STEPS) / STEPS
REST = world({}, "LeftToes", 1, {})[1][0, 1]


def slip(loc, stride):
    """足が床にある間に、床の上で動いた長さ (mm)。stride: 1 周で進む量 (x, z)。返り値 [全体, 着地と離地の前後 1/30 秒を除く], 床への沈み (mm)。"""
    cache, res, low = {}, [], 0.0
    for b in ("LeftToes", "RightToes"):
        p = world(loc, b, STEPS, cache)[1]
        low = min(low, float(p[:, 1].min() - REST))
        x = np.concatenate([p[:, [0, 2]] + np.outer(PH + k, stride) for k in range(2)])
        on = np.tile(p[:, 1] - REST < .004, 2)
        edge = np.flatnonzero(np.diff(on.astype(int)))
        runs = [(a + 1, b2 + 1) for a, b2 in zip(edge, edge[1:]) if on[a + 1]]
        a, b2 = max(runs, key=lambda r: r[1] - r[0])
        e = max(1, int(round(STEPS / 30 / .7)))
        res.append([float(np.linalg.norm(np.ptp(x[s:f], axis=0))) * 1000 if f > s else 0 for s, f in ((a, b2), (a + e, b2 - e))] + [(b2 - a) / STEPS, (a % STEPS) / STEPS])
    return res, low * 1000


def drift(loc, length):
    """混ぜた動きが実際に進む速さと向きを足から求める。返り値は足ごとの [m/s, 向き (度), その速さで進めたときのずれ mm, 高さの最小 mm]。"""
    cache, out = {}, []
    for b, off in (("LeftToes", 0), ("RightToes", STEPS // 2)):
        i = (off + np.arange(int(.05 * STEPS), int(.21 * STEPS))) % STEPS
        p = world(loc, b, STEPS, cache)[1][i]
        t = np.arange(len(i)) / STEPS * length
        f = np.polyfit(t, p[:, [0, 2]], 1)
        rest = p[:, [0, 2]] - np.outer(t, f[0]) - f[1]
        out.append((float(np.linalg.norm(f[0])), float(np.degrees(np.arctan2(-f[0][0], -f[0][1]))), float(np.ptp(rest, axis=0).max()) * 1000, float(p[:, 1].min() - REST) * 1000))
    return out


def stride_of(c):
    i = info["clips"][c.name]
    h = np.radians(i.get("heading", 0))
    return np.array([np.sin(h), np.cos(h)]) * i["speed"] * c.length


clips = {c.name: c for c in map(Clip, doc["animations"])}
bad = 0
print("== data/moves との照合 ==")
for name, c in clips.items():
    w, i = want.get(name), info["clips"].get(name)
    ok = w is not None and abs(c.length - w["length"]) < 1e-4 and i["loop"] == w["loop"] and i.get("speed", 0) == w.get("speed", 0)
    bad += not ok
    print(f"{name:14s} glb {c.length:.4f} 秒 / JSON {w and w['length']} loop {i['loop']} speed {i.get('speed', '-')} {'一致' if ok else '×不一致'}")
print("まだ無いクリップ:", len([k for k in want if k not in clips]), [k for k in want if k not in clips][:4], "...")
print("== 足の滑り (mm) ==  全体 / 接地の中ほど, 接地の割合, 着地の位相")
for name, c in clips.items():
    if "speed" in info["clips"][name]:
        r, low = slip(c.local(PH), stride_of(c))
        print(f"{name:10s} {info['clips'][name]['speed']} m/s  " + "  ".join(f"{s} {a:.0f} / {b:.1f}, {k:.2f}, {p:.2f}" for s, (a, b, k, p) in zip("LR", r)) + f"  沈み {low:.0f}")
print("== 半分ずつ混ぜたとき (同じ位相) ==")
for a, b in (("run_f", "run_l"), ("run_f", "run_r"), ("run_b", "run_l"), ("run_b", "run_r"), ("walk_f", "run_f"), ("run_f", "sprint")):
    if a in clips and b in clips:
        la, lb = clips[a].local(PH), clips[b].local(PH)
        mix = {k: nlerp(la[k], lb[k], .5) if k[1] == "rotation" else (la[k] + lb[k]) / 2 for k in la if k in lb}
        length = (clips[a].length + clips[b].length) / 2
        print(f"{a}+{b}: " + " | ".join(f"{s} {v:.1f} m/s 向き {h:.0f} 度, ずれ {e:.0f}, 床から {z:.0f}" for s, (v, h, e, z) in zip("LR", drift(mix, length))))
if "CloakA_1" in index:
    print("== 布 ==  外套の先が体のいちばん高い所より上に出た最大 (mm)、体が立っているコマで付け根より上、終わりの付け根からの傾き (度)")
for name, c in clips.items() if "CloakA_1" in index else ():
    loc, cache = c.local(np.linspace(0, 1, 60)), {}
    R, head = world(loc, "Head", 60, cache)
    top = np.max([(head + R[:, :, 1] * .30)[:, 1]] + [world(loc, b, 60, cache)[1][:, 1] for b in ("Hips", "LeftLowerLeg", "RightLowerLeg", "LeftFoot", "RightFoot")], axis=0)
    up = world(loc, "Chest", 60, cache)[0][:, 1, 1] > .5
    tops, over, tilt = [], [], []
    for k in [q for q in "ABCDE" if f"Cloak{q}_1" in index]:
        root = world(loc, f"Cloak{k}_1", 60, cache)[1]
        Rt, p3 = world(loc, f"Cloak{k}_3", 60, cache)
        tip = p3 + Rt[:, :, 1] * .35
        tops.append((tip[:, 1] - top).max())
        over.append((tip[:, 1] - root[:, 1])[up].max())
        d = tip[-1] - root[-1]
        tilt.append(np.degrees(np.arccos(-d[1] / np.linalg.norm(d))))
    print(f"{name:14s} 体より上 {max(0, max(tops)) * 1000:4.0f}  付け根より上 {max(0, max(over)) * 1000:4.0f}  終わりの傾き {max(tilt):.0f}")
sys.exit(1 if bad else 0)
