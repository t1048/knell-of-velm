"""回避の終わりの足のすべりを、ゲームと同じ進み方・同じつなぎ (走り・待機へ 0.15 秒) で計算する。Godot も Blender も起動せず、数秒で終わる。
  python tools/blender/check_dodge.py [--glb <player.glb>] [--feet]      (Blender 同梱の Python)
--glb を渡すと書き出し済みの glb を、無ければ player_clips.py を計算して測る。--feet は 1 刻みごとの両足の位置 (進む向き・高さ) も出す。
すべり = 床から 3 cm より低い足のうち、遅いほうが動いた距離 (両足とも浮いている間は数えない)。倒したままの値は、走りの足へ混ざる間も含む。
進み方の式は src/player/states/dodge.gd の写し。そちらを変えたら、ここも直す。
"""
import json
import os
import struct
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.stdout.reconfigure(encoding="utf-8")
from kov.clips import ROOT, cubic_travel, ground_dir, tuning  # noqa: E402

D, FADE = 1 / 60, .15
PT = tuning("player")
LEG = ["Hips"] + [s + b for s in ("Left", "Right") for b in ("UpperLeg", "LowerLeg", "Foot", "Toes")]
# 回避 -> (進む向き, つなぐ走り, 倒したままの速さ, 進み方の値の頭)
ROWS = {"dodge_f": (0, "run_f", PT["run_speed"], "dodge"), "dodge_b": (180, "run_b", PT["lock_back_speed"], "dodge"), "dodge_l": (90, "run_l", PT["lock_side_speed"], "dodge"),
        "dodge_r": (-90, "run_r", PT["lock_side_speed"], "dodge"), "backstep": (180, "run_b", PT["lock_back_speed"], "backstep")}
WANT = [*ROWS, "run_f", "run_b", "run_l", "run_r", "idle"]


def nlerp(a, b, w):
    q = a * (1 - w) + np.where((a * b).sum(-1, keepdims=True) < 0, -b, b) * w
    return q / np.linalg.norm(q, axis=-1, keepdims=True)


def mat(q):
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def quat(m):
    from kov.mathx import mat_to_quat
    w, x, y, z = mat_to_quat(m)
    return np.array([x, y, z, w])


class FromGlb:
    """glb の骨の回転を読む。座標は Blender に直して返す。"""

    def __init__(self, path):
        raw = open(path, "rb").read()
        n = struct.unpack_from("<I", raw, 12)[0]
        self.d, self.blob = json.loads(raw[20:20 + n]), raw[28 + n:]
        nodes = self.d["nodes"]
        self.at = {nd.get("name"): i for i, nd in enumerate(nodes)}
        self.up = {c: i for i, nd in enumerate(nodes) for c in nd.get("children", [])}
        self.clip = {a["name"]: a for a in self.d["animations"]}
        self.memo = {}

    def read(self, i):
        a = self.d["accessors"][i]
        k = {"SCALAR": 1, "VEC3": 3, "VEC4": 4}[a["type"]]
        return np.frombuffer(self.blob, "<f4", a["count"] * k, self.d["bufferViews"][a["bufferView"]].get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(-1, k).astype(float)

    def pose(self, name, t):
        if name not in self.memo:
            a = self.clip[name]
            self.memo[name] = {(self.d["nodes"][c["target"]["node"]]["name"], c["target"]["path"]): (self.read(a["samplers"][c["sampler"]]["input"])[:, 0], self.read(a["samplers"][c["sampler"]]["output"])) for c in a["channels"]}
        tr, out = self.memo[name], {}
        for b in LEG:
            nd = self.d["nodes"][self.at[b]]
            got = []
            for path, rest in (("rotation", [0, 0, 0, 1]), ("translation", [0, 0, 0])):
                ts, v = tr.get((b, path), (np.zeros(1), np.array([nd.get(path, rest)], float)))
                i = int(np.clip(np.searchsorted(ts, t, side="right") - 1, 0, max(len(ts) - 2, 0)))
                j = min(i + 1, len(ts) - 1)
                w = np.clip((t - ts[i]) / max(ts[j] - ts[i], 1e-9), 0, 1)
                got.append(nlerp(v[i], v[j], w) if path == "rotation" else v[i] * (1 - w) + v[j] * w)
            out[b] = tuple(got)
        return out

    def toes(self, pose):
        """足の指の付け根の位置 {Left, Right} (Blender の座標、床からの高さ)。"""
        base = np.eye(4)
        i = self.up.get(self.at["Hips"])
        while i is not None:
            nd = self.d["nodes"][i]
            m = np.eye(4)
            m[:3, :3], m[:3, 3] = mat(nd.get("rotation", [0, 0, 0, 1])), nd.get("translation", [0, 0, 0])
            base, i = m @ base, self.up.get(i)
        return {s: (lambda p: np.array([p[0], -p[2], p[1]]))(chain(pose, s, base[:3, :3], base[:3, 3])) for s in ("Left", "Right")}


def chain(pose, side, R, p):
    for b in ["Hips"] + [side + x for x in ("UpperLeg", "LowerLeg", "Foot", "Toes")]:
        q, o = pose[b]
        p, R = p + R @ o, R @ mat(q)
    return p


class FromClips:
    """player_clips.py をその場で解く。布は計算しない。"""

    def __init__(self):
        import player_clips
        import player_model
        from kov import anim, pose
        self.rig, _ = player_model.build_parts()
        solver, self.g = pose.Solver(self.rig), {}
        for c in player_clips.build(WANT):
            Gs, _ = anim.build(self.rig, c, solver)
            self.g[c.name] = (c.fps, anim.in_place(Gs))
        self.memo = {}

    def local(self, name, i):
        if (name, i) not in self.memo:
            g, out = self.g[name][1][i], {}
            for b in LEG:
                R, p = g[b]
                if b == "Hips":
                    out[b] = (quat(R), p)
                else:
                    up = self.rig.bones[b].parent
                    out[b] = (quat(g[up][0].T @ R), g[up][0].T @ (p - g[up][1]))
            self.memo[name, i] = out
        return self.memo[name, i]

    def pose(self, name, t):
        fps, Gs = self.g[name]
        x = min(max(t * fps, 0), len(Gs) - 1 - 1e-9)
        a, b, w = self.local(name, int(x)), self.local(name, int(x) + 1), x - int(x)
        return {k: (nlerp(a[k][0], b[k][0], w), a[k][1] * (1 - w) + b[k][1] * w) for k in LEG}

    def toes(self, pose):
        return {s: chain(pose, s, np.eye(3), np.zeros(3)) for s in ("Left", "Right")}


def play(src, name, held, lengths):
    """1 刻みごとの (秒, 体の進み, 左足, 右足)。足は床に固定した座標 (進む向き, 横, 高さ)。"""
    head, run, want, key = ROWS[name]
    go, side = ground_dir(head), ground_dir(head + 90)
    dist, travel, run_at, length = PT[key + "_distance"], PT[key + "_travel"], PT[key + "_run_at"], lengths[name]
    gone = lambda t: dist * float(cubic_travel(travel, [t])[0])
    x = t = pace = phase = 0.0
    mode, since, out = "clip", 0.0, []
    for _ in range(int(.9 / D)):
        before, t = gone(t), t + D
        speed = max(gone(t) - before, 0) / D
        if t >= run_at - 1e-4 and t < length:
            goal = want if held else 0.0
            step = (PT["acceleration"] if goal > pace else PT["deceleration"]) * D
            speed = max(speed, pace + np.clip(goal - pace, -step, step))
            if held and mode == "clip":
                mode, since, phase = run, t - D, 0.0
        elif t >= length:
            speed = want if held else 0.0
            if mode == "clip":
                mode, since, phase = "idle", t - D, 0.0
        rate, pace = np.clip(pace / dict(run_f=4.6, run_b=3.4, run_l=4.0, run_r=4.0).get(run), .35, 1.3), speed
        x += speed * D
        pose = src.pose(name, min(t, length))
        if mode != "clip":
            phase = (phase + D * (rate if mode == run else 1)) % lengths[mode]
            to, w = src.pose(mode, phase), min((t - since) / FADE, 1)
            pose = {b: (nlerp(pose[b][0], to[b][0], w), pose[b][1] * (1 - w) + to[b][1] * w) for b in LEG}
        toes = src.toes(pose)
        out.append((t, x, *[np.array([x + p @ go, p @ side, p[2]]) for p in (toes["Left"], toes["Right"])]))
    return out


def slip(rows, a, b, floor):
    total, worst, each = 0.0, 0.0, [0.0, 0.0]
    for p, q in zip(rows, rows[1:]):
        if not a - .001 <= q[0] <= b + .001:
            continue
        v = [np.linalg.norm(q[i][:2] - p[i][:2]) for i in (2, 3)]
        low = [q[i][2] < floor + .03 for i in (2, 3)]
        for i in (0, 1):
            each[i] += v[i] * (q[i + 2][2] < floor + .010)
        if any(low):
            m = min(v[i] for i in (0, 1) if low[i])
            total, worst = total + m, max(worst, m / D)
    return total, worst, each


if __name__ == "__main__":
    src = FromGlb(sys.argv[sys.argv.index("--glb") + 1]) if "--glb" in sys.argv else FromClips()
    lengths = {k: v["length"] for k, v in json.load(open(os.path.join(ROOT, "data", "moves", "player.json"), encoding="utf8"))["clips"].items()}
    stand = src.toes(src.pose("idle", 0))
    floor = max(p[2] for p in stand.values())
    for name in ROWS:
        a, b = (.38, .60) if name != "backstep" else (.25, .45)
        for held in (False, True):
            rows = play(src, name, held, lengths)
            s, w, each = slip(rows, a, b, floor)
            more = slip(rows, b, .88, floor)
            print(f"{name:9s} {'倒したまま' if held else '離す　　　'} {a:.2f}〜{b:.2f} 秒 すべり {s:.3f} m (最大 {w:.1f} m/s)  床に着いた足ごと 左 {each[0]:.3f} 右 {each[1]:.3f}  その後 0.9 秒まで {more[0]:.3f}")
            if "--feet" in sys.argv:
                for r in rows:
                    if a - .1 <= r[0] <= b + .12:
                        print(f"   {r[0]:.3f} 体 {r[1]:.2f}  " + "  ".join(f"{n} 進 {p[0]:.3f} 横 {p[1]:+.3f} 高 {p[2] - floor:+.3f}" for n, p in (("左", r[2]), ("右", r[3]))))
