"""長い裾の揺れ方を、揺れ骨の先の高さと角度で見る。Blender を起動しない (1 クリップ約 2 秒)。
  <Blender 同梱の python> tools/blender/check_hem.py [--character=izel] [クリップ名 ...] [--set=列の頭:値=数,値=数 ...]
--set は、揺れ骨の値を一時的に変えて試す (例 --set=SkirtF:damp=9,grav=16)。形のスクリプトは書き換えない。
出る値: 列ごとに、先の床からの高さ (m) の最小..最大、付け根から先への傾き (度。0 = 真下) の最大、先の速さの最大 (m/s)。
引き裾 (Train で始まる列) か、床まで届くマント (Cloak) があれば、刃 (model の HELD)・すねと、裾の骨との近さの最小 (m) と時刻も出す。
"""
import os
import sys
from importlib import import_module

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.stdout.reconfigure(encoding="utf-8")
import numpy as np  # noqa: E402
from kov import anim, pose  # noqa: E402

ID = next((a.split("=")[1] for a in sys.argv if a.startswith("--character=")), "izel")
rig, _ = import_module(ID + "_model").build_parts()
for a in sys.argv[1:]:
    if a.startswith("--set="):
        head, vals = a[6:].split(":")
        for n, c in rig.chains.items():
            if n.startswith(head):
                c.update({k: float(v) for k, v in (x.split("=") for x in vals.split(","))})
names = [a for a in sys.argv[1:] if not a.startswith("--")] or ["idle"]
solver, sway = pose.Solver(rig), anim.Sway(rig)
for clip in import_module(ID + "_clips").build(names):
    Gs, _ = anim.build(rig, clip, solver, sway)
    print(clip.name, " ".join(a for a in sys.argv if a.startswith("--set=")))
    for n, c in rig.chains.items():
        a, b = c["bones"][0], c["bones"][-1]
        root = np.array([g[a][1] for g in Gs])
        tip = np.array([g[b][1] + g[b][0] @ (rig[b].tail - rig[b].head) for g in Gs])
        d = tip - root
        tilt = np.degrees(np.arccos(-d[:, 2] / np.linalg.norm(d, axis=1)))
        v = np.linalg.norm(np.diff(tip, axis=0), axis=1).max() * clip.fps
        print(f"  {n:9s} 先の高さ {tip[:, 2].min():.2f}..{tip[:, 2].max():.2f}  傾き {tilt.max():3.0f}  速さ {v:.1f}")
    train = [b for n, c in rig.chains.items() if n.startswith(("Train", "Cloak")) for b in c["bones"]]
    lines = {name: (bone, pts[0]) for bone, name, pts in getattr(import_module(ID + "_model"), "HELD", [])}
    for name, (bone, tip) in (lines.items() if train else ()):
        far = []
        for g in Gs:
            D, p = g[bone]
            S = p + (D @ rig[bone].R @ np.outer(tip, np.linspace(0, 1, 24))).T
            T = np.concatenate([g[b][1] + np.outer(np.linspace(0, 1, 6), g[b][0] @ (rig[b].tail - rig[b].head)) for b in train])
            far.append(np.linalg.norm(S[:, None] - T[None], axis=-1).min())
        print(f"  {name} と引き裾: {min(far):.2f} m ({int(np.argmin(far)) / clip.fps:.2f} 秒)")
    for side in ("Left", "Right") if train else ():
        far = []
        for g in Gs:
            S = g[side + "LowerLeg"][1] + np.outer(np.linspace(0, 1, 10), g[side + "Foot"][1] - g[side + "LowerLeg"][1])
            T = np.concatenate([g[b][1] + np.outer(np.linspace(0, 1, 6), g[b][0] @ (rig[b].tail - rig[b].head)) for b in train])
            far.append(np.linalg.norm(S[:, None] - T[None], axis=-1).min())
        print(f"  {side} のすねと引き裾: {min(far):.2f} m ({int(np.argmin(far)) / clip.fps:.2f} 秒)")
