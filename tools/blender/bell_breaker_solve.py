"""両腕の道 (肘の向きと、手を柄のまわりに回す角度) を計算して bell_breaker_arms.py へ書く (Blender なし。1 クリップの片腕で約 30 秒)。
  <Blender 同梱の python> tools/blender/bell_breaker_solve.py atk_slam R [L]      左手は右手の武器に付くので、右を先に解く。R- と書くと、待機と同じ側のひねりだけを使う (槌を下へ向けたままの技)
手首が裏返って見えないように、全コマの (肘の回し, 手の回し) を総当たりし、ひねりが ±LIMIT 度の中に収まり、180 度をまたがず、手と肘がコマの間で飛ばない道を選ぶ。
体・太刀筋・手の位置は変えない。技の体や太刀筋を直したら、解き直す。始めと終わりは待機の腕に固定する。
"""
import os
import sys
from concurrent.futures import ProcessPoolExecutor

for k in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS"):
    os.environ.setdefault(k, "1")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.stdout.reconfigure(encoding="utf-8")
import numpy as np  # noqa: E402
import bell_breaker_arms as store  # noqa: E402
import bell_breaker_clips as clips  # noqa: E402
import bell_breaker_hold as hold  # noqa: E402
from kov import pose  # noqa: E402
from kov.mathx import mat_to_quat, norm, rot  # noqa: E402

LIMIT, CORES, FPS = 104.0, 6, 30
SIDE = {"R": ("Right", -1), "L": ("Left", 1)}
REST = {"R": 52.0, "L": 0.0}                    # 待機での、手の回し角


def raw(name, S):
    """腕を選ぶ前の指示。"""
    hold.wrists = hold.aim_face = lambda *a, **k: None
    store.ARMS.setdefault(name, {})[S] = None
    return clips.MANNER, clips.build([name])[0]


def wrung(rig, g, nm):
    """見た目のひねり = 前腕のひねり (全体の 6 割) + 手の骨のひねり。手首を曲げると、握りの角度の差 (hold._twist) より大きくなる。"""
    tw, R = hold._twist(rig, g, nm), rig[nm + "Hand"].R
    fore, hinge0 = norm(g[nm + "Hand"][1] - g[nm + "LowerArm"][1]), norm(np.cross(rig[nm + "UpperArm"].dir, rig[nm + "LowerArm"].dir))
    D = pose.basis(fore, g[nm + "UpperArm"][0] @ hinge0) @ pose.basis(rig[nm + "LowerArm"].dir, hinge0).T @ rot(rig[nm + "LowerArm"].dir, np.radians(tw * .6))
    x, y, z, w = mat_to_quat(R.T @ D.T @ g[nm + "Hand"][0] @ R)[[1, 2, 3, 0]]
    return tw * .6 + (np.degrees(2 * np.arctan2(y, w)) + 180) % 360 - 180


def solve_at(name, S, frames, AA, BB):
    """各コマで候補を解く。返り値 (コマ, 候補, [ひねり, 曲げ, 向きの補正, 胸から見た肘 3, 肘の位置 3, 手の向き 9])。"""
    m, clip = raw(name, S)
    sv, (nm, s) = m.solver, SIDE[S]
    c, out = clip.sample(np.asarray(frames) / FPS), []
    for i in range(len(frames)):
        v = {k: x[i] for k, x in c.items()}
        g, u = hold._axis(m, v, nm)
        D, pc = g["UpperChest"]
        chest, row = pc + D @ (sv.chest0 - m.rig["UpperChest"].head), []
        for a, b in zip(AA[i], BB[i]):
            sv.report, o = {}, dict(g)
            sv._arm({**v, "elbow" + S: rot(u, np.radians(a)) @ norm(v["elbow" + S]), "turn" + S: (b,)}, o, nm, s, D, pc, chest)
            fix = sv.report.get("左の握りの向きの補正(度)" if S == "L" else "剣の向きの補正(度)", 0)
            el = o[nm + "LowerArm"][1]
            row.append(np.concatenate([[wrung(m.rig, o, nm), sv.report[f"wrist{S}_曲げ(度)"], fix], (D.T @ (el - pc)) * [-s, 1, 1], el, o[nm + "Hand"][0].ravel()]))
        out.append(row)
    return np.array(out)


def table(name, S, n, AA, BB):
    parts = [np.arange(n)[k::CORES] for k in range(CORES)]
    T = np.zeros((n, AA.shape[1], 18))
    with ProcessPoolExecutor(CORES) as ex:
        for p, x in zip(parts, ex.map(solve_at, [name] * CORES, [S] * CORES, parts, [AA[p] for p in parts], [BB[p] for p in parts])):
            T[p] = x
    return T


def path(T, AA, BB, S, pin, stay=False):
    """動的計画法。T は table の返り値。"""
    tw, bend, fix, q, el, H = T[..., 0], T[..., 1], T[..., 2], T[..., 3:6], T[..., 6:9], T[..., 9:].reshape(*T.shape[:2], 3, 3)
    wide = .93 * .45
    deep = np.where(q[..., 2] < .25, np.maximum(0, 1 - np.hypot(q[..., 0] / wide, q[..., 1] / (wide * .8))), 0)
    cost = (np.maximum(0, abs(tw) - 80) / 25)**2 + (np.maximum(0, abs(tw) - LIMIT) / 2)**2 + (np.maximum(0, bend - 45) / 11)**2 + (np.maximum(0, bend - 70) / 5)**2 + (fix / .5)**2 + 30 * deep**2
    cost += (np.maximum(0, .15 - q[..., 0]) / .12)**2 + (np.maximum(0, q[..., 2] - .75) / .08)**2        # 肘が体の内側・頭の上へ行かない (q の x は外向きが +)
    if stay:                                    # 待機と同じ側 (右手は負) だけを使い、肘を返さない
        cost += (np.maximum(0, tw * (1 if S == "R" else -1)) / 3)**2
    if pin:
        for i in (0, -1):
            cost[i] += 1e4 * ((AA[i] != 0) | (BB[i] != 60 * (S == "R")))
    best, back = cost[0], []
    for i in range(1, len(T)):
        turn = hold._angle(H[i - 1], H[i])
        step = (turn / 13)**2 + (np.maximum(0, turn - 30) / 2)**2 + (np.linalg.norm(el[i - 1][:, None] - el[i][None], axis=-1) / .10)**2
        step += (np.maximum(0, abs(tw[i - 1][:, None] - tw[i][None]) - 20) / 9)**2
        step += (np.maximum(0, abs(tw[i - 1][:, None] - tw[i][None]) - 50) / 6)**2      # 180 度をまたぐと、差が 300 度を超える
        k = best[:, None] + step
        back.append(k.argmin(0))
        best = k.min(0) + cost[i]
    j = [int(best.argmin())]
    for b in back[::-1]:
        j.append(int(b[j[-1]]))
    print("  費用", round(float(best.min()), 1), flush=True)
    return np.array(j[::-1])


def solve(name, S, stay=False):
    m, clip = raw(name, S)
    n = clip.frames
    A, B = (x.ravel().astype(float) for x in np.meshgrid(np.arange(-180, 180, 30), np.arange(-180, 180, 20), indexing="ij"))
    AA, BB, at = np.tile(A, (n, 1)), np.tile(B, (n, 1)), np.arange(n)
    j = path(table(name, S, n, AA, BB), AA, BB, S, True, stay)
    a, b = np.unwrap(AA[at, j], period=360), np.unwrap(BB[at, j], period=360)
    for step in (14, 7, 4):
        a[1:-1], b[1:-1] = ((x[:-2] + 2 * x[1:-1] + x[2:]) / 4 for x in (a, b))
        da, db = (x.ravel() * step for x in np.meshgrid(np.arange(-2, 3), np.arange(-2, 3)))
        AA, BB = a[:, None] + da, b[:, None] + db
        for i in (0, -1):
            AA[i], BB[i] = 360 * np.round(a[i] / 360), REST[S] + 360 * np.round((b[i] - REST[S]) / 360)
        T = table(name, S, n, AA, BB)
        j = path(T, AA, BB, S, False, stay)
        a, b = AA[at, j], BB[at, j]
    T = T[at, j]
    H = T[:, 9:].reshape(n, 3, 3)
    spin = [hold._angle(x[None], y[None])[0, 0] for x, y in zip(H, H[1:])]
    print(f"{name} {S}: ひねり {T[:, 0].min():.0f}〜{T[:, 0].max():.0f}、曲げ 最大 {T[:, 1].max():.0f}、手の回り 最大 {max(spin):.0f} 度 ({np.argmax(spin) / FPS:.2f} 秒)、柄の補正 最大 {T[:, 2].max():.1f}")
    c, keys = clip.sample(at / FPS), []
    for i in at:
        v = {k: x[i] for k, x in c.items()}
        pole = rot(hold._axis(m, v, SIDE[S][0])[1], np.radians(a[i])) @ norm(v["elbow" + S])
        keys.append((round(float(i / FPS), 3), *(round(float(x), 3) for x in pole), round(float(b[i]), 1)))
    return keys


def write(new):
    """new: {(クリップ, 手): キー}。ほかのクリップは残す。"""
    space = {}
    exec(open(store.__file__, encoding="utf8").read(), space)
    old = {k: dict(v) for k, v in space["ARMS"].items()}
    for (name, S), keys in new.items():
        old.setdefault(name, {})[S] = keys
    head = open(store.__file__, encoding="utf8").read().split("ARMS = ")[0]
    rows = []
    for name in sorted(old):
        rows.append(f'    "{name}": {{')
        for S in sorted(old[name], reverse=True):
            ks = [str(k) for k in old[name][S]]
            rows += [f'        "{S}": [', *("            " + ", ".join(ks[i:i + 5]) + "," for i in range(0, len(ks), 5)), "        ],"]
        rows.append("    },")
    with open(store.__file__, "w", encoding="utf8", newline="\n") as f:
        f.write(head + "ARMS = {\n" + "\n".join(rows) + "\n}\n")
    store.ARMS.clear()                          # 続けてもう片方の手を解くとき、今の道を使う (bell_breaker_hold.py と同じ辞書)
    store.ARMS.update(old)


if __name__ == "__main__":
    for S in sys.argv[2:]:
        write({(sys.argv[1], S[0]): solve(sys.argv[1], S[0], S.endswith("-"))})
