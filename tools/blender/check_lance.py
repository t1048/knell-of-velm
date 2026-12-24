"""塩の槍兵の槍の数値確認 (Blender を起動しない。1 クリップ数秒)。クリップごとに分けて同時に走らせてよい。
  <Blender 同梱の python> tools/blender/check_lance.py [クリップ名 ...] [--every=3]
出すもの: 穂先と石突きの床からの高さ、柄の軸と体の面 (手と槍を除く全部の頂点) のいちばん近い距離を部品ごとに。柄の半径は 0.02 m なので、0.02 より小さい所は刺さっている。
          最初のコマの、兜の頂と全体のいちばん高い所。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.stdout.reconfigure(encoding="utf-8")
import numpy as np  # noqa: E402
import salt_lancer_clips as C  # noqa: E402
import salt_lancer_model as M  # noqa: E402
from kov import anim, pose  # noqa: E402

EVERY = int(next((a.split("=")[1] for a in sys.argv if a.startswith("--every=")), 3))
names = [a for a in sys.argv[1:] if not a.startswith("--")]
anim.HELD[:] = M.HELD
rig, groups = M.build_parts()
SKIP = ("Weapon", "Pennon", "LeftHand", "RightHand", "Index", "Middle", "Thumb")
parts = [(g, p) for g, ps in groups.items() for p in ps]


def skin(p, G):
    return sum(w[:, None] * (G[n][1] + (p.V - rig[n].head) @ G[n][0].T) for n, w in p.W.items())


for clip in C.build(names or None):
    Gs, rep = anim.build(rig, clip, pose.Solver(rig), anim.Sway(rig))
    print(anim.summary(rig, clip, Gs, rep))
    A, X = (np.array([g["WeaponR"][k] if k else g["WeaponR"][0] @ rig["WeaponR"].R[:, 1] for g in Gs]) for k in (1, 0))
    for n, d in (("穂先", M.LANCE_TIP), ("石突き", -M.LANCE_BUTT)):
        z = (A + X * d)[:, 2]
        print(f"  {n} の高さ {z.min():.3f}〜{z.max():.3f} m")
    near = {}
    for i in range(0, len(Gs), EVERY):
        for g, p in parts:
            if g == "Lance" or any(k.startswith(SKIP) or any(s in k for s in SKIP[2:]) for k in p.W):
                continue
            V = skin(p, Gs[i]) - A[i]
            s = np.clip(V @ X[i], -M.LANCE_BUTT, M.LANCE_TIP)
            d = np.linalg.norm(V - s[:, None] * X[i], axis=1)
            j = int(np.argmin(d))
            if d[j] < near.get((g, p.name), (9,))[0]:
                near[g, p.name] = (float(d[j]), i / clip.fps, float(s[j]))
    for (g, n), (d, t, s) in sorted(near.items(), key=lambda x: x[1])[:7]:
        print(f"  柄の軸と {g}/{n}: {d:.3f} m ({t:.2f} 秒、握りから {s:+.2f} m){'  ×刺さる' if d < .02 else ''}")
    if clip.name == "idle":
        top = {g: max(float(skin(p, Gs[0])[:, 2].max()) for q, p in parts if q == g) for g in groups}
        cap = max(float(skin(p, Gs[0])[:, 2].max()) for g, p in parts if p.name == "cap")
        print(f"  待機の高さ: 鉄の兜の頂 {cap:.3f} m、", {k: round(v, 3) for k, v in top.items()})
