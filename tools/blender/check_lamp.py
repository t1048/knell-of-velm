"""灯持ちの提灯の数値確認: 炎の高さの変化、傾き、床と衣からの離れ、技の玉・油・灯の位置。Blender を起動せず数秒で終わる (check_clips.py と同じ Python)。
  python tools/blender/check_lamp.py [クリップ名 ...] [--every=0.1]   --every を付けると、その間隔で炎の位置を並べる
位置は、技の始まりの体の中心から見て (左 +, 前 +, 高さ)。衣との離れは、直立に近いコマだけ、裾までの衣の太さで測る (負なら衣の中)。
"""
import os
import sys
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.stdout.reconfigure(encoding="utf-8")
import numpy as np  # noqa: E402


def one(name, every):
    from kov import anim, pose
    from kov.clips import times
    import lantern_bearer_clips as C
    import lantern_bearer_lamp as K
    import lantern_bearer_model as M
    rig, _ = M.build_parts()
    clip = C.build([name])[0]
    Gs, _ = anim.build(rig, clip, pose.Solver(rig), anim.Sway(rig))
    t = np.arange(len(Gs)) / clip.fps
    F = np.array([K.flame(rig, g) for g in Gs])
    show = lambda p: f"左 {p[0]:+.2f} 前 {-p[1]:+.2f} 高さ {p[2]:.2f}"
    tilt, floor, robe = [], [], []
    for g in Gs:
        D, p = g["Lamp_1"]
        u = D @ rig["Lamp_1"].dir
        tilt.append(np.degrees(np.arccos(np.clip(-u[2], -1, 1))))
        floor.append(K.low(p, u))
        Dh, ph = g["Hips"]
        gap = 9.0
        if Dh[2, 2] > .85:
            for s, r in K.EDGE[:2]:
                q = Dh.T @ (p + u * s - ph) + rig["Hips"].head
                if .1 < q[2] < 1.4:
                    a = np.degrees(np.arctan2(q[0], -q[1]))
                    gap = min(gap, float(np.linalg.norm(q[:2]) - np.linalg.norm(M.ROBE.at(a, q[2])[:2])) - r)
        robe.append(gap)
    i, j, k = int(F[:, 2].argmin()), int(F[:, 2].argmax()), int(np.argmin(robe))
    out = [f"{name}: 炎の高さ {F[i, 2]:.2f} ({t[i]:.2f} 秒)〜{F[j, 2]:.2f} ({t[j]:.2f} 秒) 差 {F[j, 2] - F[i, 2]:.2f}、傾き 最大 {max(tilt):.0f} 度、床まで 最小 {min(floor) * 100:.0f} cm、衣まで 最小 {robe[k] * 100:.0f} cm ({t[k]:.2f} 秒)"]
    mv = times("lantern_bearer")["moves"].get(name)
    if mv:
        for ev in mv["events"]:
            if ev[1] in ("throw", "pour"):
                g = Gs[int(round(ev[0] * clip.fps))]
                D, p = g[ev[2]]
                bone = rig[ev[2]]
                at = p + D @ bone.R[:, 1] * .118 if ev[1] == "throw" else p + D @ (np.array([0, .345, 1.185]) + np.array([0, .0995, .995]) * .17 - bone.head)
                ax = D @ np.array([0, .0995, .995]) if ev[1] == "pour" else None
                out.append(f"  {ev[1]} {ev[0]:.2f} 秒 {ev[2]}: {show(at)}" + (f"、壺の口の向き 水平から {np.degrees(np.arcsin(ax[2])):+.0f} 度" if ax is not None else ""))
    if every:
        out += [f"  {x:.2f} 秒 炎 {show(F[n])} 傾き {tilt[n]:.0f}" for x in np.arange(0, clip.length + 1e-6, every) for n in [min(int(round(x * clip.fps)), len(F) - 1)]]
    return "\n".join(out)


if __name__ == "__main__":
    import lantern_bearer_clips
    names = [a for a in sys.argv[1:] if not a.startswith("--")] or lantern_bearer_clips.NAMES
    every = float(next((a.split("=")[1] for a in sys.argv if a.startswith("--every=")), 0))
    with ProcessPoolExecutor(6) as pool:
        print("\n".join(pool.map(one, names, [every] * len(names))))
