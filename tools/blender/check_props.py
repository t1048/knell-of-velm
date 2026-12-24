"""主人公の手と、触れる物 (鐘の綱・丸太・扉・梃子・大鐘の綱・胸の小鐘・兜) のへだたりを、実際のメッシュで測る。Blender を起動しない。
組ごとに分けて同時に走らせる (約 15 秒)。
  <Blender 同梱の python> tools/blender/check_props.py [組の名前 ...]
体の重みは check_floor.py と同じ _tmp/player_skin.npz (形を作り直した後だけ、check_floor.py を Blender で動かして作り直す)。
値は mm。+ = 離れている、- = めり込み。物は player_clips.json の props と同じ表のとおりに動かす。組の並びと置き方は CASES。
"""
import json
import os
import struct
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.stdout.reconfigure(encoding="utf-8")
import numpy as np  # noqa: E402
import player_clips  # noqa: E402
import player_model  # noqa: E402
import player_rites as rites  # noqa: E402
from kov import anim, pose  # noqa: E402
from kov.mathx import pchip, rot  # noqa: E402

X, Y = np.array([1., 0, 0]), np.array([0, 1., 0])


def meshes(path):
    """glb のメッシュ {名前: (点, 三角形)}。点は、その部品の原点から見た値。"""
    raw = open(os.path.join(ROOT, path), "rb").read()
    n = struct.unpack_from("<I", raw, 12)[0]
    d, blob = json.loads(raw[20:20 + n]), raw[28 + n:]

    def read(i, kind):
        a = d["accessors"][i]
        off = d["bufferViews"][a["bufferView"]].get("byteOffset", 0) + a.get("byteOffset", 0)
        k = {"SCALAR": 1, "VEC3": 3}[a["type"]]
        return np.frombuffer(blob, kind or {5123: "<u2", 5125: "<u4"}[a["componentType"]], a["count"] * k, off).reshape(-1, k)
    out = {}
    for nd in d["nodes"]:
        if "mesh" in nd:
            P, T, k = [], [], 0
            for p in d["meshes"][nd["mesh"]]["primitives"]:
                v = read(p["attributes"]["POSITION"], "<f4").astype(float)
                P.append(v)
                T.append(read(p["indices"], None).reshape(-1, 3).astype(int) + k)
                k += len(v)
            out[nd["name"]] = (np.concatenate(P), np.concatenate(T), np.array(nd.get("translation", [0, 0, 0]), float))
    return out


def dense(P, T, step=.012, keep=None):
    """三角形の面に、step おきの点を並べる。返り値 (点, 面の向き)。"""
    if keep is not None:
        T = T[keep(P[T].mean(1))]
    out, nrm = [], []
    for a, b, c in P[T]:
        n = np.cross(b - a, c - a)
        size = np.linalg.norm(n)
        if size < 1e-10:
            continue
        k = max(1, int(np.ceil(max(np.linalg.norm(b - a), np.linalg.norm(c - a), np.linalg.norm(c - b)) / step)))
        i, j = np.meshgrid(np.arange(k + 1), np.arange(k + 1))
        i, j = i[i + j <= k] / k, j[i + j <= k] / k
        out.append(a + np.outer(i, b - a) + np.outer(j, c - a))
        nrm.append(np.tile(n / size, (len(i), 1)))
    return np.concatenate(out), np.concatenate(nrm)


def gap(A, B, N):
    """点 A から面 B (向き N) への最小のへだたり。面の裏なら負。15 cm より遠ければ inf。先に粗く測って、近い所だけを細かく測る。"""
    far = .15
    for size in (600, 4000):
        A = A[((A > B.min(0) - far) & (A < B.max(0) + far)).all(1)]
        if not len(A):
            return np.inf
        use = ((B > A.min(0) - far) & (B < A.max(0) + far)).all(1)
        if not use.any():
            return np.inf
        B, N = B[use], N[use]
        rng = np.random.default_rng(1)
        i, j = rng.permutation(len(A))[:size], rng.permutation(len(B))[:size]
        d = near(A[i], B[j])[0]
        k = int(d.argmin())
        far = min(far, float(d[k]) + .02)
        A = A[np.linalg.norm(A - A[i][k], axis=1) < far + .08]
    d, k = near(A, B)
    side = ((A - B[k]) * N[k]).sum(1)
    return float(np.where((side < 0) & (d < .06), -np.abs(side), d).min())


def near(A, B):
    """A の点ごとの、いちばん近い B までの距離と番号。"""
    d, k = [], []
    for a in np.array_split(A, max(1, len(A) * len(B) // 1_000_000)):
        q = (a * a).sum(1)[:, None] + (B * B).sum(1)[None] - 2 * a @ B.T
        k.append(q.argmin(1))
        d.append(np.sqrt(np.maximum(q.min(1), 0)))
    return np.concatenate(d), np.concatenate(k)


skin = np.load(os.path.join(HERE, "_tmp", "player_skin.npz"))
CO, W, GROUPS = skin["co"], skin["W"], [str(x) for x in skin["names"]]
MAIN = W.argmax(1)
rig, _ = player_model.build_parts()
SWORD, SHIELD = meshes("assets/characters/weapons/keeper_sword.glb"), meshes("assets/characters/weapons/keeper_shield.glb")
sword, shield = (dense(*next(iter(m.values()))[:2], .012)[0] for m in (SWORD, SHIELD))
SHIELD_FRONT = np.random.default_rng(0).permutation(shield[shield[:, 2] > .10])[:4000]         # 表だけ。多すぎると遅い
pick = lambda *keys: np.isin(MAIN, [i for i, g in enumerate(GROUPS) if any(k in g for k in keys)])
PARTS = {"拳": pick("RightHand", "RightIndex", "RightMiddle"), "左手": pick("LeftHand", "LeftIndex", "LeftMiddle"), "小鐘": pick("ChestBell"), "兜": pick("Head")}


def skinned(G, mask):
    out = np.zeros((mask.sum(), 3))
    for k, b in enumerate(GROUPS):
        w = W[mask, k]
        if w.any():
            D, p = G[b]
            out += w[:, None] * ((CO[mask] - rig[b].head) @ D.T + p)
    return out


def held(G, bone, P):
    D, p = G[bone]
    return P @ (D @ rig[bone].R).T + p


def hero(G, part):
    if part == "柄頭":
        return held(G, "WeaponR", sword[sword[:, 1] < -.083])
    if part == "刃":
        return held(G, "WeaponR", sword[sword[:, 1] > .10])
    if part == "剣":
        return held(G, "WeaponR", sword)
    if part == "盾":
        return held(G, "WeaponL", SHIELD_FRONT)
    return skinned(G, PARTS[part])


def track(clip, name, t):
    k = clip.events["props"][name]
    return float(np.interp(t, *zip(*k)))


def world(path, node, pivot, at, lift=0.0, turn=None, child=None, keep=None, step=.012):
    """Godot の物を、立つ位置 at (x, z) から見た Blender の座標へ置く。turn(clip, t) = (軸, 度)。lift は体を上げる高さ。"""
    P, T, off = meshes(path)[node]
    V, N = dense(P, T, step, keep)

    def f(clip, t):
        R = rot(*(lambda a, d: (a, np.radians(d)))(*turn(clip, t))) if turn else np.eye(3)
        q = V @ R.T + pivot - [at[0], lift, at[1]]
        n = N @ R.T
        return np.stack([-q[:, 0], q[:, 2], q[:, 1]], 1), np.stack([-n[:, 0], n[:, 2], n[:, 1]], 1)
    return f


C, G2 = "assets/world/common/", rites.GAP
arc = lambda name, r, sign: (lambda c, t: (Y, sign * np.degrees(np.arctan2(track(c, name, t), r))))
FX, SX = -rites.FIST[0], -rites.SHIELD_AT[0]                                    # Godot の x (体の右 +)
z2, z4 = .046 + G2, .095 + G2                                                   # 立つ位置 = 板の面 + GAP
lean = lambda c, t: (X, -np.degrees(np.arcsin(np.clip((1.075 * np.sin(np.radians(-28)) + track(c, "fist_forward", t)) / 1.075, -1, 1))))
lever_z = G2 + 1.075 * np.sin(np.radians(28)) + .017
CASES = {
    "灯鐘": ("strike_bell", ["柄頭"], world(C + "rest_bell.glb", "rest_bell_rope", (0, 2.385, .675), (0, 1.30), .043, lambda c, t: (X, track(c, "rest_bell_rope_degrees", t))), [.30, .42, .50, .60, .70, .80, .86, 1.0]),
    "灯鐘の縁と綱": ("strike_bell", ["剣", "拳"], world(C + "rest_bell.glb", "rest_bell_bell", (0, 2.30, 0), (0, 1.30), .043), [.42, .70, .86]),
    "三つの鐘": ("strike_bell", ["拳", "柄頭"], world(C + "toll_bell.glb", "toll_bell_striker", (0, 3.56, 1.86), (0, 3.075), 0, lambda c, t: (X, track(c, "toll_bell_striker_degrees", t)), keep=lambda q: q[:, 1] < -1.9), [.30, .42, .50, .60, .70, .80, 1.0]),
    "小扉": ("push", ["拳", "盾"], world(C + "door_2.glb", "door_2_door", (-.93, 0, 0), (0, z2), 0, arc("fist_forward", .93 + FX, 1), keep=lambda q: abs(q[:, 1] - 1) < .75, step=.025), [.24, .34, .42, .60, .80, 1.0, 1.10]),
    "大扉の左": ("push", ["盾"], world(C + "door_4.glb", "door_4_door_l", (-1.86, 0, 0), (0, z4), 0, arc("shield_forward", 1.86 + SX, 1), keep=lambda q: q[:, 1] < 1.8, step=.025), [.24, .34, .42, .60, .80, 1.0, 1.10]),
    "大扉の右": ("push", ["拳", "盾"], world(C + "door_4.glb", "door_4_door_r", (1.86, 0, 0), (0, z4), 0, arc("fist_forward", 1.86 - FX, -1), keep=lambda q: q[:, 1] < 1.8, step=.025), [.24, .34, .42, .60, .80, 1.0, 1.10]),
    "梃子": ("push", ["拳", "盾"], world(C + "lift_6.glb", "lift_6_lever", (FX + .080, .30, 0), (0, lever_z), 0, lean), [.24, .34, .42, .60, .80, 1.0, 1.10]),
}


def rope(clip, t, r=.016):
    a = np.arange(16) * np.pi / 8
    z = np.arange(.6, 2.6, .01)
    A, Z = np.meshgrid(a, z)
    n = np.stack([np.cos(A), np.sin(A), 0 * A], -1).reshape(-1, 3)
    return n * r + np.stack([0 * Z, 0 * Z + rites.ROPE[1], Z], -1).reshape(-1, 3), n


def main():
    names = [a for a in sys.argv[1:] if not a.startswith("--")]
    solver = pose.Solver(rig)
    need = {CASES[n][0] for n in names if n in CASES} | ({"ring_great_bell"} if "大鐘" in names else set()) | ({"art_shockwave", "art_clear"} if "鐘技" in names else set())
    clips = {c.name: c for c in player_clips.build(list(need))}
    done = {}

    def pose_at(name, t):
        if name not in done:
            done[name] = anim.build(rig, clips[name], solver, anim.Sway(rig) if name == "art_shockwave" else None)[0]     # 布が要るのは小鐘だけ
        return done[name][int(round(t * clips[name].fps))]
    for case, (name, parts, thing, times) in CASES.items():
        if case not in names:
            continue
        for part in parts:
            print(f"{case} / {part}: " + "  ".join(f"{t:.2f}秒 {gap(hero(pose_at(name, t), part), *thing(clips[name], t)) * 1000:.0f}" for t in times))
    if "大鐘" in names:
        for side, hold, bone in (("右手", 0, "WeaponR"), ("左手", 1, "WeaponL")):
            row = []
            for t in (.4, .6, 1.0, 1.5, 1.8, 2.1, 2.5, 2.9, 3.1, 3.2, 3.4, 4.0, 5.0):
                D, p = pose_at("ring_great_bell", t)[bone]
                h = rites.HOLD[hold] + track(clips["ring_great_bell"], "rope_up", t)
                axis = D @ rig[bone].R[:, 1]
                row.append(f"{t:.2f}秒 {np.hypot(p[0] - rites.ROPE[0], p[1] - rites.ROPE[1]) * 1000:.0f}/{(p[2] - h) * 1000:.0f}/{np.degrees(np.arccos(min(1, abs(axis[2])))):.0f}°")
            print(f"大鐘の綱 / {side} (綱の軸から / すり減った所との高さの差 / 握りの傾き): " + "  ".join(row))
    if "鐘技" in names:
        for name, part, target, times in (("art_shockwave", "柄頭", "小鐘", (.36, .42, .45, .48)), ("art_clear", "刃", "兜", (.50, .60, .667, .70, .80, .95, 1.03))):
            row = []
            for t in times:
                G = pose_at(name, t)
                a, b = hero(G, part), hero(G, target)
                row.append(f"{t:.2f}秒 {near(a, b)[0].min() * 1000:.0f}")
            print(f"{name} / {part} と {target} (点どうし): " + "  ".join(row))


if [a for a in sys.argv[1:] if not a.startswith("--")]:
    main()
else:
    with ThreadPoolExecutor(5) as pool:
        for r in pool.map(lambda n: subprocess.run([sys.executable, os.path.abspath(__file__), n], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60), [*CASES, "大鐘", "鐘技"]):
            print((r.stdout + r.stderr).rstrip())
