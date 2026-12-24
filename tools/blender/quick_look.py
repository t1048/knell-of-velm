"""動きの下見。Blender も Godot も起動せず、書き出し済みの glb の形に、今のスクリプトの動きを付けて並べる (1 クリップ 5〜15 秒。クリップごとに分けて同時に走らせてよい)。
  .venv/Scripts/python.exe tools/blender/quick_look.py <ID> <クリップ>[@秒,秒,...] ... [--az=15,80] [--out=docs/screenshots/<行 ID>] [--hide=Shroud] [--px=100] [--wide=4.2] [--tall=4.0] [--black]
秒を省くと等間隔の 12 コマ。--az は見る角度 (0 = 正面、90 = 体の左)。--hide は描かない部品。--black は白黒の輪郭。前進は体と一緒に動かして描く (地面の線は 1 m おき)。
赤い線は、判定の間の当たりの形 (<ID>_clips.py の HITBOX)。
"""
import io
import json
import os
import struct
import sys
from importlib import import_module

for k in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS"):
    os.environ.setdefault(k, "1")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.stdout.reconfigure(encoding="utf-8")
import numpy as np  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402
from kov import anim, pose  # noqa: E402
from kov.clips import ROOT, times  # noqa: E402

OPT = dict(a[2:].split("=", 1) if "=" in a else (a[2:], "1") for a in sys.argv[1:] if a.startswith("--"))
ID, *WANT = [a for a in sys.argv[1:] if not a.startswith("--")]
PX, W, H = float(OPT.get("px", 100)), float(OPT.get("wide", 4.2)), float(OPT.get("tall", 4.0))     # 1 m の画素、1 コマの幅と高さ (m)


def load():
    """glb の面。返り値 (頂点, 法線, 重み {骨: (番号, 重み)}, 面, 面の色)。座標は Blender の向き。"""
    folder = os.path.join(ROOT, "assets", "characters", ID)
    raw = open(os.path.join(folder, ID + ".glb"), "rb").read()
    n = struct.unpack_from("<I", raw, 12)[0]
    doc, blob = json.loads(raw[20:20 + n]), raw[28 + n:]
    kind = {5121: "u1", 5123: "<u2", 5125: "<u4", 5126: "<f4"}

    def read(i):
        a = doc["accessors"][i]
        v, k, t = doc["bufferViews"][a["bufferView"]], {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]], np.dtype(kind[a["componentType"]])
        off, step = v.get("byteOffset", 0) + a.get("byteOffset", 0), v.get("byteStride", 0) or t.itemsize * k
        return np.ndarray((a["count"], k), t, blob, off, (step, t.itemsize)).astype(float if t.kind == "f" else int)
    V, N, J, Wt, F, C, at = [], [], [], [], [], [], 0
    for nd in doc["nodes"]:
        if "mesh" not in nd or nd.get("name") in OPT.get("hide", "").split(","):
            continue
        joints = [doc["nodes"][j]["name"] for j in doc["skins"][nd["skin"]]["joints"]]
        for p in doc["meshes"][nd["mesh"]]["primitives"]:
            q, m = p["attributes"], doc["materials"][p["material"]]
            pos, nor, f = read(q["POSITION"]), read(q["NORMAL"]), read(p["indices"]).reshape(-1, 3)
            tex, dark = m.get("pbrMetallicRoughness", {}).get("baseColorTexture"), m.get("extensions", {}).get("KHR_materials_unlit") is not None
            if tex and not dark:
                img = doc["images"][doc["textures"][tex["index"]]["source"]]
                if "uri" in img:
                    pic = Image.open(os.path.join(folder, img["uri"]))
                else:
                    v = doc["bufferViews"][img["bufferView"]]
                    pic = Image.open(io.BytesIO(blob[v.get("byteOffset", 0):v.get("byteOffset", 0) + v["byteLength"]]))
                pic = np.asarray(pic.convert("RGB").resize((512, 512)), float)
                uv = np.mod(read(q["TEXCOORD_0"])[f].mean(1), 1)
                C.append(pic[(uv[:, 1] * 511).astype(int), (uv[:, 0] * 511).astype(int)])
            else:
                C.append(np.zeros((len(f), 3)))
            w = read(q["WEIGHTS_0"])
            V.append(pos[:, [0, 2, 1]] * [1, -1, 1])
            N.append(nor[:, [0, 2, 1]] * [1, -1, 1])
            J.append(np.array(joints)[read(q["JOINTS_0"])])
            Wt.append(w / w.sum(1, keepdims=True))
            F.append(f + at)
            at += len(pos)
    J, Wt = np.concatenate(J), np.concatenate(Wt)
    use = {b: np.where((J == b) & (Wt > 0), Wt, 0).sum(1) for b in np.unique(J)}
    return np.concatenate(V), np.concatenate(N), {b: (np.flatnonzero(w), w[w > 0]) for b, w in use.items() if w.any()}, np.concatenate(F), np.concatenate(C)


def draw(mesh, rig, g, az, shape):
    V, N, use, F, C = mesh
    P, Q = np.zeros_like(V), np.zeros_like(V)
    for b, (i, w) in use.items():
        D, p = g[b]
        P[i] += w[:, None] * ((V[i] - rig[b].head) @ D.T + p)
        Q[i] += w[:, None] * (N[i] @ D.T)
    a, o = np.radians(az), g["Root"][1]
    right, back = np.array([np.cos(a), np.sin(a), 0]), np.array([np.sin(a), -np.cos(a), 0])      # 画面の右、カメラの向き
    w, h = int(W * PX), int(H * PX)
    see = lambda X: ((X - o) @ right * PX + w / 2, h - .28 * PX - X[..., 2] * PX - (X - o) @ back * PX * .10, (X - o) @ back + X[..., 2] * .10)
    black = "black" in OPT
    pic = np.full((h, w, 3), 178. if black else 96.)
    if not black:
        pic[int(h - .28 * PX):] = 84
    x, y, z = see(P)
    n = Q[F].mean(1)
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
    col = np.zeros_like(C) if black else np.clip(C * (.75 + .95 * np.maximum(0, n @ [.45, -.55, .70]))[:, None] + 12, 0, 255)
    out = Image.fromarray(pic.astype(np.uint8))
    pen = ImageDraw.Draw(out)
    xy = np.stack([x, y], 1)[F].reshape(len(F), 6)
    order = np.argsort(z[F].mean(1))                       # 奥の面から塗る
    for q, c in zip(xy[order].tolist(), col[order].astype(int).tolist()):
        pen.polygon(q, fill=tuple(c))
    if not black:
        for m in range(-8, 9):                             # 1 m おきの地面の線 (体は前へ進む)
            q = see(np.array([[-.9, float(m), 0], [.9, float(m), 0]]) + [o[0], 0, 0])
            if abs(m - o[1]) < 2.2:
                pen.line([(q[0][0], q[1][0]), (q[0][1], q[1][1])], fill=(70, 78, 84))
    if shape:
        b, z0, z1, r = shape
        R, p = g[b][0] @ rig[b].R[:, 1], g[b][1]
        q = see(np.stack([p + R * z0, p + R * z1]))
        pen.line([(q[0][0], q[1][0]), (q[0][1], q[1][1])], fill=(255, 50, 30), width=2)
    return out


def main():
    clips = import_module(ID + "_clips")
    rig, _ = import_module(ID + "_model").build_parts()
    solver, sway, mesh, moves = pose.Solver(rig), anim.Sway(rig), load(), times(ID).get("moves", {})
    for one in WANT:
        name, _, at = one.partition("@")
        clip = clips.build([name])[0]
        Gs, rep = anim.build(rig, clip, solver, sway)
        print(anim.summary(rig, clip, Gs, rep), flush=True)
        T = [float(x) for x in at.split(",")] if at else list(np.linspace(0, clip.length, 12))
        mv, rows = moves.get(name, {}), [float(a) for a in OPT.get("az", "15,80").split(",")]
        shapes = getattr(clips, "HITBOX", {})
        cols = min(len(T), 6 if len(T) in (6, 12) else 8)
        lines = -(-len(T) // cols)
        sheet = Image.new("RGB", (int(W * PX) * cols, int(H * PX) * lines * len(rows)))
        for r, az in enumerate(rows):
            for i, t in enumerate(T):
                on = "black" not in OPT and any(a - 1e-3 <= t <= b + 1e-3 for a, b in mv.get("active", []))
                cell = draw(mesh, rig, Gs[min(len(Gs) - 1, int(round(t * clip.fps)))], az, shapes.get(mv.get("hitbox")) if on else None)
                ImageDraw.Draw(cell).text((4, 3), f"{t:.2f}", fill=(255, 255, 255))
                sheet.paste(cell, (int(W * PX) * (i % cols), int(H * PX) * (r * lines + i // cols)))
        folder = os.path.join(ROOT, OPT.get("out", "docs/screenshots/quick"))
        os.makedirs(folder, exist_ok=True)
        sheet.save(os.path.join(folder, f"quick_{name}{'_black' if 'black' in OPT else ''}.png"))


main()
