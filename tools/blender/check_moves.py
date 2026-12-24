"""攻撃と連撃の数値確認。Blender を起動せず数秒で終わる (check_clips.py と同じ Python で動かす)。
  python tools/blender/check_moves.py [技の名前の頭 ...] [--arm=cleaver]      例: check_moves.py cleaver
(1) 判定の区間: 刃先と刃の中ほどの高さ、刃が胴の高さ (0.8〜1.4 m) にあるときの届く距離、当たる相手の距離の範囲
(2) つなぎ目: 前の技を cancel_attack で切った姿勢と、次の技の 1 コマ目の、骨の向きの差 (度)
距離は、技の始まりの体の中心から前へ測る (+) 。相手は半径 0.32 m・高さ 1.7 m のカプセル (主人公の Hurtbox と同じ)。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.stdout.reconfigure(encoding="utf-8")
import numpy as np  # noqa: E402
from kov import anim, pose  # noqa: E402
from kov.clips import times  # noqa: E402
import player_clips  # noqa: E402
import player_model  # noqa: E402

TIP = {"cleaver": 1.00, "sword": .95, "spear": 1.75, "royal": 1.10}                    # 刃の先 (data/weapons.json の blade_length)。技の名前の頭で選ぶ
ARM = next((a.split("=")[1] for a in sys.argv if a.startswith("--arm=")), "sword")      # 致命を何で行うか
LOOK = [a for a in sys.argv[1:] if not a.startswith("--") and a != "player"]            # 見る技の名前の頭 (書かなければ全部)
THICK, R, H = .04, .32, 1.7     # 刃の太さ、相手の半径と高さ
rig, _ = player_model.build_parts()
NEED = [n for n in player_clips.NAMES if not LOOK or n.startswith(tuple(LOOK)) or n in ("run_f", "dodge_f", "dodge_b")]      # 見る技だけ計算する (約 10 秒)
clips = {c.name: c for c in player_clips.build(NEED)}
moves = times("player")["moves"]
solver = pose.Solver(rig)


def solve(clip, t):
    c = clip.sample([t])
    return solver.solve({k: v[0] for k, v in c.items()})


def blade(g, name=""):
    D, p = g["WeaponR"]
    y = D @ rig["WeaponR"].R[:, 1]
    return p + y * .07, p + y * TIP.get(name.split("_")[0], TIP[ARM])


def gap(p, q, dist, off=0.0):
    """刃 p-q と、前へ dist・左へ off の所に立つ相手の芯との距離。"""
    s = np.linspace(0, 1, 23)[:, None]
    x = p + (q - p) * s
    z = np.clip(x[:, 2], R, H - R)
    return np.linalg.norm(x - np.stack([np.full(23, off), np.full(23, -dist), z], 1), axis=1).min()


print("== 判定の区間 ==  高さと距離は m。届く = 刃が胴の高さにあるときの、いちばん前の点")
for name, mv in moves.items():
    if name not in clips or name.split("_")[0] not in TIP or LOOK and not name.startswith(tuple(LOOK)):
        continue
    a, b = mv["active"][0]
    ts = np.linspace(a, b, int(round((b - a) * 240)) + 1)
    G = [solve(clips[name], t) for t in ts]
    seg = [blade(g, name) for g in G]
    tip = np.array([q for _, q in seg])
    pts = np.array([p + (q - p) * s for p, q in seg for s in np.linspace(0, 1, 20)])
    torso = pts[(pts[:, 2] > .8) & (pts[:, 2] < 1.4)]
    share = np.mean([any(.8 < (p + (q - p) * s)[2] < 1.4 for s in np.linspace(.2, 1, 9)) for p, q in seg])
    roots = np.array([g["Root"][1][1] for g in G])
    ang = np.degrees(np.arctan2(tip[:, 0], -(tip[:, 1] - roots)))
    ds = np.arange(.5, 5.5, .05)
    hit = [d for d in ds if any(gap(p, q, d) < R + THICK for p, q in seg)]
    side = [round(float(max([d for d in ds if any(gap(p, q, d, o) < R + THICK for p, q in seg)], default=0)), 2) for o in (.5, -.5)]
    edge = np.array([g["WeaponR"][0] @ rig["WeaponR"].R[:, 2] for g in G])            # 切る側と、刃先が動く向きの角度 (0 なら刃筋が通っている)
    v = np.gradient(tip, ts, axis=0)
    y = (tip - np.array([p for p, _ in seg]))
    v -= y * (np.sum(v * y, 1) / np.sum(y * y, 1))[:, None]
    slant = np.degrees(np.arccos(np.clip(np.sum(v * edge, 1) / np.linalg.norm(v, axis=1), -1, 1)))
    when = next((t for t, (p, q) in zip(ts, seg) if gap(p, q, mv["lunge"][2] + .9) < R + THICK), None)
    print(f"{name:14s} 判定 {a:.2f}-{b:.2f} | 刃先の高さ {tip[0, 2]:.2f} → {tip[len(tip) // 2, 2]:.2f} → {tip[-1, 2]:.2f} | 胴の高さにある割合 {share:.0%} | 届く {-torso[:, 1].min():.2f} (うち前進 {mv['lunge'][2]}) | "
          f"刃先の向き {ang[0]:.0f} → {ang[len(ang) // 2]:.0f} → {ang[-1]:.0f} 度 | 正面の相手 {min(hit, default=0):.2f}..{max(hit, default=0):.2f} | 左右 0.5 m の相手 {side} | ロックオンの 0.9 m 手前で当たる時刻 {when and round(when, 3)} | 刃筋のずれ {slant[2:-2].max():.0f} 度")
print("== つなぎ目 ==  骨ごとの向きの差 (度)。0 なら飛びなし")
MAIN = ["Hips", "UpperChest", "Head", "RightUpperArm", "RightLowerArm", "RightHand", "LeftUpperArm", "LeftHand", "LeftUpperLeg", "LeftLowerLeg", "RightUpperLeg", "RightLowerLeg"]
pairs = [("sword_light_1", "sword_light_2", None), ("sword_light_2", "sword_light_3", None), ("sword_light_3", "sword_light_1", None), ("dodge_f", "sword_dodge", .5),
         ("cleaver_light_1", "cleaver_light_2", None), ("cleaver_light_2", "cleaver_light_1", None), ("cleaver_heavy", "cleaver_light_1", None), ("dodge_f", "cleaver_dodge", .5), ("dodge_b", "cleaver_dodge", .5), ("run_f", "cleaver_run", 0),
         ("spear_light_1", "spear_light_2", None), ("spear_light_2", "spear_light_1", None), ("spear_heavy", "spear_light_1", None), ("dodge_f", "spear_dodge", .5), ("dodge_b", "spear_dodge", .5), ("run_f", "spear_run", 0), ("royal_heavy", "sword_light_1", None),
         ("dodge_b", "sword_dodge", .5), ("dodge_l", "sword_dodge", .5), ("dodge_r", "sword_dodge", .5), ("sword_heavy", "sword_light_1", None), ("guard_idle", "guard_hit", 0), ("guard_idle", "guard_break", 0)]
for x, y, t in pairs:
    if x in clips and y in clips and not (LOOK and not y.startswith(tuple(LOOK))):
        t = moves[x]["cancel_attack"] if t is None else t
        g, h = solve(clips[x], t), solve(clips[y], 0)
        d = {n: np.degrees(np.arccos(np.clip((np.trace(g[n][0].T @ h[n][0]) - 1) / 2, -1, 1))) for n in MAIN}
        gr, hr = (k["WeaponR"][1] - k["Root"][1] for k in (g, h))
        # 直後 1/30 秒の動きの速さとの比べ: つなぎの後に、剣先が逆へ動き出さないか
        print(f"{x} ({t:.2f}) → {y}: 最大 {max(d.values()):.1f} ({max(d, key=d.get)}), 平均 {np.mean(list(d.values())):.1f}, 握りの位置の差 {np.linalg.norm(gr - hr) * 1000:.0f} mm")
print("== 致命 ==  相手の Hips は (0, 正面 distance)。x は左が +、前は体の中心から前へ +。体の厚み ±0.15 m として、刃先が入る・抜ける時刻")
for name in ("crit_front", "crit_back"):
    if name not in clips or LOOK and not name.startswith(tuple(LOOK)):
        continue
    c = clips[name]
    dist = c.events["distance"]
    ts = np.arange(0, c.length, 1 / 240)
    tip = np.array([blade(solve(c, t))[1] for t in ts])
    near = (abs(tip[:, 0]) < .22) & (ts < 1.4)          # 抜いた後の相手は倒れていくので見ない
    inside = near & (-tip[:, 1] > dist - .15)
    out = near & (-tip[:, 1] > dist + .15)
    early = inside & (ts < .4)
    print(f"{name}: 距離 {dist} | 刃先が体に入る {ts[inside & ~early][0]:.3f}、背へ抜ける {ts[out][0]:.3f}、体から出る {ts[inside][-1]:.3f}、始まりに重なっている時間 {early.sum() / 240:.3f}")
    for t in (.46, .55, .64, .85, 1.08, 1.17, 1.25, 1.33):
        g = solve(c, t)
        a, b = blade(g)
        u = (b - a) / np.linalg.norm(b - a)
        at = a + u * ((dist + a[1]) / -u[1]) if -b[1] > dist else None
        hand, hips = g["WeaponR"][1], g["Hips"][1]
        print(f"  {t:.2f} 秒 | 握り 前 {-hand[1]:.2f} 高さ {hand[2]:.2f} x {hand[0]:+.2f} | 刃先 前 {-b[1]:.2f} 高さ {b[2]:.2f} | 刃の上向き {np.degrees(np.arcsin(u[2])):.0f} 度 左向き {np.degrees(np.arctan2(u[0], -u[1])):.0f} 度 | "
              + (f"相手の軸を通る所 高さ {at[2]:.2f} x {at[0]:+.2f}" if at is not None else "相手の軸に届いていない") + f" | 主人公の腰 前 {-hips[1]:.2f}")
