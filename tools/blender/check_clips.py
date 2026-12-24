"""動きの数値確認。Blender を起動せず数秒で終わる。numpy の入った Python (Blender 同梱のもの) で動かす。
  "D:/Program Files/Blender Foundation/Blender 5.3/5.3/python/bin/python.exe" tools/blender/check_clips.py [クリップ名 ...] [--wrist] [--character=player]
--wrist: 右手首の曲げ・ひねりをコマごとに出す (ひねりが 100 度を超える所は、手が裏返っている)
"""
import os
import sys
from importlib import import_module

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.stdout.reconfigure(encoding="utf-8")
import numpy as np  # noqa: E402
from kov import anim, pose  # noqa: E402

ID = next((a.split("=")[1] for a in sys.argv if a.startswith("--character=")), "player")
if ID != "player":
    anim.HELD[:] = getattr(import_module(ID + "_model"), "HELD", [])          # 剣と盾の端の点検
SWORD = anim.HELD[0] if anim.HELD else None
rig, _ = import_module(ID + "_model").build_parts()
sway = anim.Sway(rig)


def pierced(clip, Gs):
    """盾の板を貫く物: 剣、兜 (頭の軸と、鍔の前後左右)、胴、右の前腕、両脚。盾を持つ敵の model に BOARD = (x の始め, 終わり, y の始め, 終わり, z) (骨 WeaponL の座標) があるときだけ。"""
    x0, x1, y0, y1, z = BOARD
    tip, brim = float(anim.HELD[0][2][0][1]), getattr(import_module(ID + "_model"), "BRIM", None)
    out = {}
    for i, g in enumerate(Gs):
        P = lambda b: g[b][1]
        D, p = g["WeaponL"]
        R = D @ rig["WeaponL"].R
        h, Dh = P("Head"), g["Head"][0]
        c = h + Dh @ [0, 0, (brim or 0) - rig["Head"].head[2]]
        lines = {"剣": (P("WeaponR"), P("WeaponR") + g["WeaponR"][0] @ rig["WeaponR"].R[:, 1] * tip), "頭": (P("Neck"), h + Dh @ [0, 0, .22]), "胴": (P("Hips"), P("Neck")), "右腕": (P("RightLowerArm"), P("RightHand")),
                 "左腿": (P("LeftUpperLeg"), P("LeftLowerLeg")), "左すね": (P("LeftLowerLeg"), P("LeftFoot")), "右腿": (P("RightUpperLeg"), P("RightLowerLeg")), "右すね": (P("RightLowerLeg"), P("RightFoot"))}
        if brim:
            lines["鍔の横"], lines["鍔の前後"] = (c - Dh[:, 0] * .25, c + Dh[:, 0] * .25), (c - Dh[:, 1] * .17, c + Dh[:, 1] * .17)
        for k, (a, b) in lines.items():
            a, b = R.T @ (a - p), R.T @ (b - p)
            if (a[2] - z) * (b[2] - z) < 0:
                q = a + (b - a) * (z - a[2]) / (b[2] - a[2])
                if x0 < q[0] < x1 and y0 < q[1] < y1:
                    out.setdefault(k, []).append(i / clip.fps)
    return out


names = [a for a in sys.argv[1:] if not a.startswith("--")]
make = import_module(ID + "_clips").build
BOARD = getattr(import_module(ID + "_model"), "BOARD", None)
for clip in make(names) if names and make.__code__.co_argcount else make():
    if names and clip.name not in names:
        continue
    s = pose.Solver(rig)
    if ID == "player":                          # 大鉈は幅が広く、刃の角が床に近い
        anim.HELD[0] = {"cleaver": ("WeaponR", "刃の角", [(0, 1.00, .178), (0, .95, -.06)]), "spear": ("WeaponR", "穂先と石突き", [(0, 1.75, 0), (0, -.38, 0)]),
                        "royal": ("WeaponR", "剣先", [(0, 1.10, 0)])}.get(clip.name.split("_")[0], SWORD)
    Gs, rep = anim.build(rig, clip, s, sway)
    print(anim.summary(rig, clip, Gs, rep))
    if BOARD:
        hits = {k: v for k, v in pierced(clip, Gs).items() if v}
        print("  盾の板を貫く物 (秒)", {k: " ".join(f"{x:.2f}" for x in v[::max(1, len(v) // 6)]) + f" 計 {len(v)} コマ" for k, v in hits.items()} or "なし")
    if "--wrist" in sys.argv:
        t = np.arange(clip.frames) / clip.fps
        c = clip.sample(t)
        rows = {k: [] for k in ("wristR_曲げ(度)", "wristR_ひねり(度)", "wristL_曲げ(度)", "wristL_ひねり(度)", "剣の向きの補正(度)")}
        for i in range(clip.frames):
            s.report = {}
            s.solve({k: v[i] for k, v in c.items()})
            for k in rows:
                rows[k].append(s.report.get(k, 0))
        for k, v in rows.items():
            print("   ", k, " ".join(f"{x:.0f}" for x in (v if clip.frames < 40 else v[::3])))
