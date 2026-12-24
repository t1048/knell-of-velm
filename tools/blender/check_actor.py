"""敵の攻撃が届く距離と、致命を受ける位置の数値確認。Blender を起動せず数秒で終わる (check_clips.py と同じ Python)。
  python tools/blender/check_actor.py reach [--character=risen_folk]   判定の間の手の高さと届く距離を、data の range と比べる (武器の技は、<ID>_clips の HITBOX の形で測る)
  python tools/blender/check_actor.py crit  [--character=risen_folk] [--distance=1.6]   主人公の刃が、相手の体のどこを通るか (鐘割りとボスは 1.6 m)
2 つは分けて同時に走らせてよい。距離は、技の始まりの体の中心から前へ測る。
"""
import os
import sys
from importlib import import_module

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.stdout.reconfigure(encoding="utf-8")
import numpy as np  # noqa: E402
from kov import anim, pose  # noqa: E402
from kov.clips import times  # noqa: E402

ID = next((a.split("=")[1] for a in sys.argv if a.startswith("--character=")), "risen_folk")
make = import_module(ID + "_clips").build
rig = import_module(ID + "_model").build_parts()[0] if "Lamp" in str(getattr(import_module(ID + "_clips"), "HITBOX", "")) else import_module(ID + "_clips").MANNER.rig       # 判定が揺れ骨にある相手は、揺れ骨の入った骨格を使う
solver = pose.Solver(rig)
TARGET, HAND = .32, .13                 # 主人公の当たりの半径、手の判定の半径の目安 (m)


def solve(sv, clip, t):
    return sv.solve({k: v[0] for k, v in clip.sample([t]).items()})


def swung(clip):
    """揺れ骨 (提灯など) も入れた姿勢を、好きな時刻で返す関数。コマの間は、骨の頭と向きを直線で補う。"""
    Gs, _ = anim.build(rig, clip, solver, anim.Sway(rig))

    def at(t):
        x = min(t * clip.fps, len(Gs) - 1)
        i = min(int(x), len(Gs) - 2)
        a, b, w = Gs[i], Gs[i + 1], x - i
        return {n: (pose.blend_rot(a[n][0], b[n][0], w), a[n][1] * (1 - w) + b[n][1] * w) for n in a}
    return at


def claws(g, side):
    """手の中心と、爪の先 (世界)。"""
    D, p = g[side + "Hand"]
    tip = rig[side + "MiddleDistal"].tail - rig[side + "Hand"].head
    mid = rig["Weapon" + side[0]].head - rig[side + "Hand"].head
    return p + D @ mid, p + D @ tip


def weapon(moves, shapes):
    """武器の技: 判定の形 (カプセル) が当たる相手の間合い。間合いは、技の始まりの体の中心から相手の中心まで。相手は動かない。"""
    print("技 | 判定 秒 | 形の真ん中の高さ 始め→中→終わり m | 正面で当たる間合い m (= 懐の空き〜届く距離) | data の range | 3.0 m の相手に当たる方位 (左 +) | 当たる横のずれ m")
    for name, mv in moves.items():
        if mv.get("hitbox") not in shapes:
            continue
        shape = shapes[mv["hitbox"]]
        each = [shapes[k] for k in shape] if shape[0] in shapes else [shape]      # 両手をまとめた判定は、名前の並び
        r = each[0][3]
        clip = make([name])[0]
        at = swung(clip) if any(s[0] in c["bones"] for c in rig.chains.values() for s in each) else (lambda t: solve(solver, clip, t))
        for a, b in mv["active"]:
            seg = []
            many = np.ndim(clip.events.get("lunge")) == 2                  # 何度も突進する技は、その突進の始まりの体の中心から測る
            base = solve(solver, clip, max(x[0] for x in clip.events["lunge"] if x[0] <= a + .01))["Root"][1] if many else np.zeros(3)
            for t in np.linspace(a, b, max(2, int(round((b - a) * 240)))):
                g = {n: (D, p - base) for n, (D, p) in at(t).items()}
                seg.append(np.concatenate([g[bone][1] + np.outer(np.linspace(z0, z1, 15), g[bone][0] @ rig[bone].R[:, 1]) for bone, z0, z1, _ in each]))
            seg = np.array(seg)                                     # (コマ, 形に沿った点, 3)

            def touch(x, y):
                z = np.clip(seg[..., 2], TARGET, 1.7 - TARGET)
                return (np.linalg.norm(seg - np.stack([0 * z + x, 0 * z + y, z], -1), axis=-1) < TARGET + r).any()
            hit = [d for d in np.arange(.3, 11, .05) if touch(0, -d)]
            turn = [q for q in range(-180, 181, 5) if touch(3 * np.sin(np.radians(q)), -3 * np.cos(np.radians(q)))]
            mid = (min(hit) + max(hit)) / 2 if hit else 0
            wide = [x for x in np.arange(-3, 3.01, .05) if touch(x, -mid)]
            far = max(range(len(each)), key=lambda k: np.linalg.norm(np.diff(seg[:, 15 * k + 14], axis=0), axis=1).sum())      # 大きく動いたほうの手の、形の真ん中
            h = seg[:, 15 * far + 7, 2]
            print(f"{name} | {a:.2f}-{b:.2f} | {h[0]:.2f}→{h[len(h) // 2]:.2f}→{h[-1]:.2f} | {min(hit, default=0):.2f}〜{max(hit, default=0):.2f} | {mv['range']} | {min(turn, default=0)}〜{max(turn, default=0)} | {min(wide, default=0):+.2f}〜{max(wide, default=0):+.2f} (間合い {mid:.1f})")


def reach():
    only = [a for a in sys.argv[2:] if not a.startswith("--")]
    moves = {k: v for k, v in times(ID)["moves"].items() if not only or k in only}
    shapes = getattr(import_module(ID + "_clips"), "HITBOX", {})
    if shapes:
        weapon(moves, shapes)
    if any(mv.get("hitbox") in ("hand_r", "hands") for mv in moves.values()):
        print("技 | 判定 秒 | 手 | 手の高さ 始め→中→終わり m | 爪の先が届く m (うち前進) | 当たる相手の距離 m | data の range | 判定")
    for name, mv in moves.items():
        if mv.get("hitbox") not in ("hand_r", "hands"):
            continue
        clip = make([name])[0]
        wind = [solve(solver, clip, t) for t in np.linspace(0, mv["active"][0][0], 24)]
        for a, b in mv["active"]:
            G = [solve(solver, clip, t) for t in np.linspace(a, b, 25)]
            hit = []
            for side in ("Right",) if mv["hitbox"] == "hand_r" else ("Right", "Left"):
                c = np.array([claws(g, side) for g in G])               # (コマ, 中心か先, 3)
                body = (c[:, 1, 2] > .25) & (c[:, 0, 2] < 1.75)
                far = -c[body, 1, 1].min() if body.any() else 0
                for d in np.arange(.4, 4, .05):                          # 正面 d に立つ相手 (高さ 0.3〜1.7 m の柱)
                    q = c.reshape(-1, 3)
                    z = np.clip(q[:, 2], .3, 1.7)
                    if (np.linalg.norm(q - np.stack([0 * z, 0 * z - d, z], 1), axis=1) < TARGET + HAND).any():
                        hit.append(d)
                print(f"{name} | {a:.2f}-{b:.2f} | {'右' if side == 'Right' else '左'} | {c[0, 0, 2]:.2f}→{c[12, 0, 2]:.2f}→{c[-1, 0, 2]:.2f} | {far:.2f} ({mv['lunge'][2]}) | ", end="")
                print(f"{min(hit, default=0):.2f}〜{max(hit, default=0):.2f} | {mv['range']} | {'届く' if hit and max(hit) >= mv['range'][1] - 1e-6 else '×届かない'}")
        top = max(max(claws(g, s)[1][2] for s in ("Right", "Left")) for g in wind)
        head = max((g["Head"][1] + g["Head"][0] @ [0, 0, .23])[2] for g in wind[-6:])
        print(f"    予備動作で爪がいちばん高い所 {top:.2f} m (頭の頂 {head:.2f} m)")


def crit():
    import player_clips
    import player_model
    prig, _ = player_model.build_parts()
    ps = pose.Solver(prig)
    pc = {c.name: c for c in player_clips.build() if c.name.startswith("crit")}
    chain = ["Hips", "Spine", "Chest", "UpperChest", "Neck", "Head"]
    for name, mine in (("crit_front", "crit_victim_front"), ("crit_back", "crit_victim_back")):
        made = make([mine])
        if not made:
            continue
        clip, back = made[0], name == "crit_back"
        dist = float(next((a.split("=")[1] for a in sys.argv if a.startswith("--distance=")), pc[name].events["distance"]))
        print(f"== {mine} == 腰まで {dist} m。通る所 = 刃が背骨にいちばん近い点 (相手の体の中心から見て、左 +・前 +・高さ)。へだたり = 刃と背骨の距離")
        for t in (.40, .46, .48, .50, .52, .55, .64, .85, 1.08, 1.16, 1.20, 1.24, 1.30, 1.45):
            g, p = solve(solver, clip, t), solve(ps, pc[name], t)
            D, o = p["WeaponR"]
            y = D @ prig["WeaponR"].R[:, 1]
            seg = np.array([o + y * s for s in np.linspace(.07, .95, 60)])
            seg = seg - [0, -dist, 0]
            if not back:
                seg = seg * [-1, -1, 1]
            pts = np.array([g[b][1] for b in chain])
            pts = pts - g["Root"][1]
            names = [(i, u) for i in range(len(chain) - 1) for u in np.linspace(0, 1, 9)]
            spine = np.array([pts[i] * (1 - u) + pts[i + 1] * u for i, u in names])
            d = np.linalg.norm(seg[:, None] - spine[None], axis=-1)
            i, j = np.unravel_index(d.argmin(), d.shape)
            h = pts[0]
            grab = [np.linalg.norm(seg - (claws(g, s)[0] - g["Root"][1]), axis=1).min() for s in ("Right", "Left")]
            through = (59 - i) / 59 * .88
            print(f"  {t:.2f} 秒 | {chain[names[j][0]]:10s} | 刃の通る所 左 {seg[i, 0]:+.2f} 前 {-seg[i, 1]:+.2f} 高さ {seg[i, 2]:.2f} | へだたり {d.min():.2f} | 刃先は背骨の {through:.2f} m 先 | 腰 左 {h[0]:+.2f} 前 {-h[1]:+.2f} 高さ {h[2]:.2f} | 手と刃 右 {grab[0]:.2f} 左 {grab[1]:.2f} | 主人公の腰との距離 {np.linalg.norm((p['Hips'][1] - [0, -dist, 0])[:2] * ([1, 1] if back else [-1, -1]) - h[:2]):.2f}")


{"reach": reach, "crit": crit}[sys.argv[1] if len(sys.argv) > 1 else "reach"]()
