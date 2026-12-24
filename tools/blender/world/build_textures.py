"""背景の共通の画像 5 枚を作る (art.md 5 章)。
  .venv/Scripts/python tools/blender/world/build_textures.py [--only slab,ashlar] [--view]
1 層 = 4 m = 1024 px。変わっていない層は _tmp/ の前回の結果を使う (全部で約 20 秒、変わりが無ければ約 5 秒)。--only は確認用に、その層だけを _tmp/ へ出す (本番の画像は書き換えない)。
出力: assets/world/shared/ kit_color.jpg・kit_surf.jpg (4 列 x 3 行 = 12 層)、kit_overlay.png、kit_marks.png、water_normal.png
"""
import hashlib
import inspect
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import layers  # noqa: E402
import marks  # noqa: E402
import noise as nz  # noqa: E402

ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
OUT = os.path.join(ROOT, "assets", "world", "shared")
TMP = os.path.join(HERE, "..", "_tmp", "world")
COLS, ROWS = 4, 3


def to8(a):
    return (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)


def make(name):
    color, rough, height = getattr(layers, name)()
    n = nz.normal(height)
    surf = np.stack([n[..., 0], n[..., 1], rough], -1)
    return name, to8(nz.encode(color)), to8(surf)


def key(name):
    """その層の結果を決めるソースの指紋。同じなら前回の結果を使う。"""
    if name in layers.NAMES:
        parts = [nz, layers.tone, layers.cracks, layers.pits, layers.spall, getattr(layers, name), make]
    else:
        parts = [nz, marks]
    return hashlib.sha1("".join(inspect.getsource(x) for x in parts).encode()).hexdigest()[:12]


def job(name):
    path = os.path.join(TMP, f"{name}_{key(name)}.npz")
    if os.path.exists(path):
        z = np.load(path)
        return name, z["c"], z["s"] if "s" in z else None
    out = fresh(name)
    for f in os.listdir(TMP):
        if f.startswith(name + "_") and f.endswith(".npz"):
            os.remove(os.path.join(TMP, f))
    np.savez(path, c=out[1], **({} if out[2] is None else {"s": out[2]}))
    view(*out)
    return out


def view(n, c, s):
    """確認用の絵。面は、色の横に、斜めの光を当てた絵を並べる。"""
    if s is not None:
        nrm = s[..., :2] / 255 * 2 - 1
        z = np.sqrt(np.clip(1 - (nrm ** 2).sum(-1), 0, 1))
        lit = np.clip(nrm[..., 0] * -.55 + nrm[..., 1] * .5 + z * .67, 0, 1)[..., None]
        c = np.hstack([c, to8(nz.encode(nz_lin(c) * (.18 + 1.6 * lit)))])
    Image.fromarray(c[..., :3] if n == "overlay" else c).save(os.path.join(TMP, n + ".png"), compress_level=1)


def fresh(name):
    if name == "overlay":
        return name, to8(marks.overlay()), None
    if name == "marks":
        return name, to8(marks.marks()), None
    if name == "water":
        return name, to8(marks.water()), None
    return make(name)


def main():
    t0 = time.time()
    only = next((sys.argv[i + 1].split(",") for i, a in enumerate(sys.argv) if a == "--only"), None)
    names = only or layers.NAMES + ["overlay", "marks", "water"]
    os.makedirs(TMP, exist_ok=True)
    os.makedirs(OUT, exist_ok=True)
    with ProcessPoolExecutor(8) as pool:
        got = {n: (c, s) for n, c, s in pool.map(job, names)}
    for n, (c, s) in got.items():
        lab = c[::8, ::8, :3].reshape(-1, 3).mean(0)
        print(f"{n:10s} 平均の色 #{int(lab[0]):02x}{int(lab[1]):02x}{int(lab[2]):02x}", "" if s is None else f"粗さ {s[::8, ::8, 2].mean() / 255:.2f}")
    print("計算の秒", round(time.time() - t0, 1))
    if only:
        return
    def atlas(k, file):
        rows = [np.hstack([got[layers.NAMES[r * COLS + c]][k] for c in range(COLS)]) for r in range(ROWS)]
        Image.fromarray(np.vstack(rows)).save(os.path.join(OUT, file), quality=92, subsampling=0)

    def flat(name, file):
        Image.fromarray(got[name][0]).save(os.path.join(OUT, file))

    with ThreadPoolExecutor(5) as pool:
        for f in [pool.submit(atlas, 0, "kit_color.jpg"), pool.submit(atlas, 1, "kit_surf.jpg"), pool.submit(flat, "overlay", "kit_overlay.png"),
                  pool.submit(flat, "marks", "kit_marks.png"), pool.submit(flat, "water", "water_normal.png")]:
            f.result()
    for f in sorted(os.listdir(OUT)):
        if f.endswith((".jpg", ".png")):
            print(f, round(os.path.getsize(os.path.join(OUT, f)) / 1e6, 2), "MB")
    print("秒", round(time.time() - t0, 1))


def nz_lin(c8):
    c = c8 / 255
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


if __name__ == "__main__":
    main()
