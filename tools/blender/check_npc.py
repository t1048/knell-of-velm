"""話せる 3 人の動きの確認。Blender を起動しない。約 20 秒。Blender 同梱の Python で動かす。
  python tools/blender/check_npc.py [eda|tolk|pilgrim]     (3 つを同時に走らせてよい)
見るもの (mm): 手と網・杖・金床のへだたり、槌が当たる時刻、rest の時刻、2 つのクリップを混ぜた途中 (どの位相からでも) での同じ値。
混ぜる計算は Godot と同じく、骨ごとの向きを補間する。"""
import os
import sys
from importlib import import_module

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.stdout.reconfigure(encoding="utf-8")
import numpy as np  # noqa: E402
from kov import anim, pose  # noqa: E402
from kov.clips import times  # noqa: E402
from kov.pose import blend_rot  # noqa: E402

ID = sys.argv[1]
clips, model = import_module(ID + "_clips"), import_module(ID + "_model")
rig, _ = model.build_parts()
solver, sway = pose.Solver(rig), anim.Sway(rig)
data = times(ID)["clips"]
made = {c.name: (c, anim.build(rig, c, solver, sway)[0]) for c in clips.build()}


def mix(A, B, w):
    """2 つの姿勢を、親から見た向きで混ぜる。"""
    out = {}
    for n, b in rig.bones.items():
        if b.parent is None:
            out[n] = (np.eye(3), np.zeros(3))
            continue
        L = [G[b.parent][0].T @ G[n][0] for G in (A, B)]
        P = [G[b.parent][0].T @ (G[n][1] - G[b.parent][1]) for G in (A, B)]
        Dp, pp = out[b.parent]
        out[n] = (Dp @ blend_rot(L[0], L[1], w), pp + Dp @ (P[0] * (1 - w) + P[1] * w))
    return out


def axes(g, bone):
    D, p = g[bone]
    return p, D @ rig[bone].R


def on_staff(g, point):
    """点から杖の軸までの距離。"""
    p, R = axes(g, "WeaponR")
    v = point - p
    return float(np.linalg.norm(v - R[:, 1] * (v @ R[:, 1])))


def measure(g):
    mm = {}
    pR, R = axes(g, "WeaponR")
    pL, L = axes(g, "WeaponL")
    if ID == "eda":                                         # 糸は針の先から左手の網まで。伸び縮みの幅で見る。網の端は左手に付いているので、離れない
        mm["針の先と左手"] = float(np.linalg.norm(pR + R[:, 1] * .070 - pL)) * 1000
        mm["左手と膝の網の口"] = float(np.linalg.norm(pL - clips.HANDS["handL"])) * 1000
    if ID == "tolk":
        face = pR + R[:, 1] * clips.FACE[0] + R[:, 2] * clips.FACE[1]
        mm["槌の面の高さ (金床から)"] = float(face[2] - model.ANVIL[2]) * 1000
        mm["槌の面の横のずれ"] = float(np.linalg.norm(face[:2] - model.ANVIL[:2])) * 1000
        mm["やっとこの先の高さ (金床から)"] = float((pL + L[:, 1] * clips.JAW)[2] - model.ANVIL[2]) * 1000
    if ID == "pilgrim":
        foot = pR - R[:, 1] * clips.LOW
        mm["杖の先の高さ"] = float(foot[2]) * 1000
        mm["左手と杖"] = on_staff(g, pL) * 1000
        mm["右手と杖"] = on_staff(g, g["RightHand"][1] + g["RightHand"][0] @ (rig["WeaponR"].head - rig["RightHand"].head)) * 1000
    return mm


def show(title, rows):
    for k in rows[0]:
        v = np.array([r[k] for r in rows])
        print(f"  {title} {k}: 最小 {v.min():.0f} / 最大 {v.max():.0f}")


for n, (c, Gs) in made.items():
    print(n, c.length, "秒")
    rows = [measure(g) for g in Gs]
    show("全体", rows)
    if c.loop:
        print(f"  継ぎ目の差 {max(np.degrees(np.arccos(np.clip((np.trace(Gs[0][b][0].T @ Gs[-1][b][0]) - 1) / 2, -1, 1))) for b in rig.bones):.2f} 度")
    # 手の速さの最大 (急な動きの確認)
    for b in ("RightHand", "LeftHand", "Head"):
        p = np.array([g[b][1] + g[b][0] @ (rig[b].tail - rig[b].head) for g in Gs])
        s = np.linalg.norm(np.diff(p, axis=0), axis=1) * c.fps
        print(f"  {b} の速さの最大 {s.max():.2f} m/s ({(s.argmax() + 1) / c.fps:.2f} 秒)")
    if ID == "tolk":
        for t in [e[0] for e in data[n].get("events", []) if e[1] == "strike"]:
            i = int(round(t * c.fps))
            print(f"  打つ {t} 秒:", " ".join(f"{(i + k) / c.fps:.2f}秒={rows[(i + k) % (len(rows) - 1)]['槌の面の高さ (金床から)']:.0f}" for k in range(-3, 4)), f"横 {rows[i]['槌の面の横のずれ']:.0f}")
    if n == "rest":
        t = np.arange(len(Gs)) / c.fps
        head = np.array([np.degrees(np.arcsin(np.clip((g["Head"][0] @ [0, 1, 0])[2], -1, 1))) for g in Gs])
        staff = np.array([np.degrees(np.arccos(np.clip(axes(g, "WeaponR")[1][2, 1], -1, 1))) for g in Gs])
        low = np.array([r["右手と杖"] for r in rows])
        for x in (0, 2.1, 4.1, 4.2, 4.3, 4.5, 4.8, 5.2, 5.3, 5.4, 5.5, 5.6, 5.7, 5.8, 5.9, 6.0):
            i = int(round(x * c.fps))
            print(f"  {x:.1f} 秒: 頭の前傾 {head[i]:.0f} 度、杖の傾き {staff[i]:.0f} 度、右手と杖 {low[i]:.0f} mm")
loops = [k for k, (c, _) in made.items() if c.loop]
(ca, A), (cb, B) = made[loops[0]], made[loops[1]]
rows, far = [], (0, None)
for i in range(0, len(A) - 1, 6):
    for j in range(0, len(B) - 1, 6):
        for w in (.25, .5, .75):
            rows.append(measure(mix(A[i], B[j], w)))
        d = max(np.linalg.norm(A[i][b][1] - B[j][b][1]) for b in ("RightHand", "LeftHand", "Head", "Hips"))
        far = max(far, (d, (round(i / ca.fps, 2), round(j / cb.fps, 2))), key=lambda x: x[0])
print(f"{loops[0]} と {loops[1]} を混ぜた途中 ({len(rows)} 通り)。姿勢の差の最大 {far[0] * 1000:.0f} mm (時刻 {far[1]})")
show("途中", rows)
