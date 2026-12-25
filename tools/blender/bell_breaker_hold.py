"""鐘割りの大槌と背の鐘を動かす道具。技 (bell_breaker_attacks.py) と崩れ・死亡 (bell_breaker_hits.py) で共用する。

どのクリップも、待機の姿勢 (槌の頭を床に立て、右手は柄、左の手のひらは石突きの上) から始まり、そこへ戻る。
  planted  床に着いた槌の 1 点を動かさずに、柄だけを傾ける。右手の位置と柄の向きのキーを、細かく作って返す
  swing    kov/polearm.py の strike に、待機の手 (床に立てた槌) との行き来と、槌の頭の向き (打つ面) を足したもの
  quake    背の鐘を、体と別に揺らす (歩くたびの遅れ、打たれた後の震え)
  knock    背の鐘の 1 点を槌の頭で打つときの、右手の位置・槌の向き・打つ面を、その瞬間の体の姿勢から逆算する
"""
import hashlib
import os

import numpy as np
from kov import pose
from kov.anim import Clip
from kov.clips import keyed
from kov.mathx import body_rot, norm, pchip, rot, smoothstep, UP
from kov.polearm import CACHE, _axis, _choose, angles, ray, side, strike  # noqa: F401
from bell_breaker_arms import ARMS
from bell_breaker_model import BELL, BELL_AT, BELL_LAG, MAUL_BUTT, MAUL_C, MAUL_FACE, MAUL_TIP

GRIP2 = -.40                                    # 両手で振るとき、左手が握る所 (右手の握りから。負 = 石突きの側)
FOOT = np.array([-.55, -.82, .035])             # 槌の頭の底の中心 (体の中心から)。柄が傾くので、角が床に着く分だけ浮かせる
SHAFT = norm([.20, -.05, 1])                    # 床から石突きへの向き
RIGHT = FOOT + SHAFT * MAUL_TIP                 # 右手の握りの中心
PALM = FOOT + SHAFT * (MAUL_TIP - MAUL_BUTT)    # 石突きの上
LEFT_AT = PALM + np.array([.02, -.005, .030])   # 左手の握りの中心 (手のひらが石突きに載る)
HOME = angles(-SHAFT)                           # 待機の槌の向き (方位, 仰角)
HOME_FACE = np.array([-.787, -.604, .127])      # 待機の、打つ面の向き (世界)


def planted(keys, point=FOOT, dist=MAUL_TIP, step=1 / 30):
    """床の point に、右手から dist の所が留まったまま、柄の向きだけが変わる。keys: [(秒, 方位, 仰角[, 点のずれ (x, y, z)]), ...]。
    返り値 (右手の位置のキー, 太刀筋のキー)。方位は回り込まないので、離れた 2 つの向きの間は、向きそのものを補う。"""
    T = [k[0] for k in keys]
    t = np.unique(np.concatenate([np.arange(T[0], T[-1], step), T]))
    v = norm_rows(pchip(T, np.array([ray(k[1], k[2]) for k in keys]), t))
    o = pchip(T, np.array([k[3] if len(k) > 3 else (0, 0, 0) for k in keys], float), t)
    hand = np.asarray(point, float) + o - v * dist
    az, last = [], keys[0][1]
    for x in v:
        a = angles(x)[0]
        last = a + 360 * round((last - a) / 360)
        az.append(last)
    return list(zip(t, hand)), [(q, a, angles(x)[1]) for q, a, x in zip(t, az, v)]


def cap(p):
    """石突きの上に載せた左手の位置。p は右手の位置 (槌の頭は FOOT に着いている)。"""
    return p + (p - FOOT) * (-MAUL_BUTT / MAUL_TIP) + [.02, -.005, .030]


def norm_rows(v):
    return v / np.linalg.norm(v, axis=1, keepdims=True)


def swing(m, name, L, body, path, face=None, hands=None, right=(), left=(), **kw):
    """path: 太刀筋 [(秒, 方位, 仰角), ...]。先頭と末尾に待機の向きが無ければ足す。
    right: 右手を世界の位置へ留める [(秒, 効き 0..1, 位置), ...]。left: 左手も同じ (柄に付ける間は、効きでなく body の poleL)。
    face: 打つ面 [(秒, side の turn, 効き 0..1), ...]。効き 0 の間は、待機の向き (HOME_FACE) のまま。
    bell_breaker_arms.py に道があるクリップの腕は、それを使う (自動で選ばない)。
    arm (kw): 右腕を自動で選ばず、手で書いたキーで決める [(秒, 肘の向き (胸から見て), 手を柄のまわりに回す角度), ...]。下を向いた武器を頭の上まで上げて打つ技は、
    自動で選ぶとひねりが 180 度をまたぐ。肘を内側から下へ抜いて返すと、またがない。"""
    path = [tuple(k) for k in path]
    if path[0][0] > 0:
        path.insert(0, (0, *HOME))
    if path[-1][0] < L and kw.pop("home", True):
        path.append((L, *HOME))
    kw.pop("home", None)
    reach = {S: ([(t, w) for t, w, _ in ks], [(t, p) for t, _, p in ks]) for S, ks in (("R", right), ("L", left)) if len(ks)}
    arm = kw.pop("arm", None)
    ready = ARMS.get(name, {})
    clip = strike(m, name, L, body, path, None, hands, reach=reach, ends=(False, False), wrists="", **kw)
    if arm:
        clip.ch["elbowR"], clip.ch["turnR"] = [(t, norm(p)) for t, p, _ in arm], [(t, (a,)) for t, _, a in arm]
    for S, keys in ready.items():
        if keys:                                    # bell_breaker_solve.py が解いた道
            clip.ch["elbow" + S], clip.ch["turn" + S] = [(k[0], k[1:4]) for k in keys], [(k[0], k[4:]) for k in keys]
    for S in [S for S in ("L" if arm else "RL") if not ready.get(S)]:
        rest = clip.sample([0.0])["elbow" + S][0]
        wrists(m, clip, S)
        if arm:                                     # 端の 0.15 秒は待機の腕へ寄せる (次の動きとの行き来で跳ばない)
            near = lambda t: float(smoothstep(0, .15, min(t, L - t)))
            clip.ch["elbow" + S] = [(t, norm(rest * (1 - near(t)) + p * near(t))) for t, p in clip.ch["elbow" + S]]
            clip.ch["turn" + S] = [(t, np.asarray(a) * near(t)) for t, a in clip.ch["turn" + S]]
    clip.after = forearms
    aim_face(m, clip, face or [(0, 0, 0), (L, 0, 0)])
    return clip


def _angle(A, B):
    """回転の並び A (n, 3, 3) と B (k, 3, 3) の、組ごとの角度の差 (度)。"""
    return np.degrees(np.arccos(np.clip((np.einsum("nij,kij->nk", A, B) - 1) / 2, -1, 1)))


def wrists(m, clip, S, grain=15, rest=None, ends=None, wring=None):
    """肘の向きと、手が柄のまわりで回る角度を、手と前腕がコマの間で飛ばないように選ぶ (手首が裏返らない)。
    kov/polearm.py の elbows は指示の値の近さで選ぶが、こちらは手と前腕の向きそのものの近さで選ぶ。槌の頭が下から上へ回るときに、親指の向きが大きく変わるため。
    待機から始まり待機で終わるクリップでは、両端も待機の手に近い組を選ぶ。結果は _tmp/elbows/ に控える。
    rest: 待機での、手の回し角 (度。既定は鐘割りの右手 52・左手 0)。ends: 待機の手に寄せる端 (0 = 始め、-1 = 終わり)。書かなければ、武器を床に立てているかで決める。
    wring: 前腕のひねり (符号つき) を、この (下, 上) 度の間に収める (外れる組を強く避ける)。武器を真下へ立て直すときに、ひねりが 180 度をまたいで、前腕が 1 周するのを防ぐ。"""
    sv, side_, s = m.solver, "Right" if S == "R" else "Left", -1 if S == "R" else 1
    T = np.linspace(0, clip.length, int(np.ceil(clip.length * grain)) + 1)
    c = clip.sample(T)
    key = hashlib.sha1(("wrists6" + S + ("" if rest is None and ends is None else f"{rest}{ends}") + ("" if wring is None else f"signed{wring}") + open(pose.__file__, encoding="utf8").read() + repr(m.rig.build)).encode())
    for k in sorted(c):
        key.update(k.encode() + np.round(c[k], 6).tobytes())
    path = os.path.join(CACHE, key.hexdigest() + ".npy")
    if os.path.exists(path):
        ab = np.load(path)
    else:
        A, B = (x.ravel().astype(float) for x in np.meshgrid(np.arange(-120, 121, 30), np.arange(-200, 201, 40), indexing="ij"))
        wide = .93 * m.rig.build.shoulder_w
        cost, F, H = np.zeros((len(T), len(A))), [], []
        for i in range(len(T)):
            v = {k: a[i] for k, a in c.items()}
            g, u = _axis(m, v, side_)
            D, pc = g["UpperChest"]
            chest, f, h = pc + D @ (sv.chest0 - m.rig["UpperChest"].head), [], []
            for j, (a, b) in enumerate(zip(A, B)):
                sv.report, out = {}, dict(g)
                sv._arm({**v, "elbow" + S: rot(u, np.radians(a)) @ norm(v["elbow" + S]), "turn" + S: (b,)}, out, side_, s, D, pc, chest)
                tw, bend, fix = sv.report[f"wrist{S}_ひねり(度)"], sv.report[f"wrist{S}_曲げ(度)"], sv.report.get("左の握りの向きの補正(度)" if S == "L" else "剣の向きの補正(度)", 0)
                q = D.T @ (out[side_ + "LowerArm"][1] - pc)
                deep = max(0.0, 1 - np.hypot(q[0] / wide, q[1] / (wide * .8))) if q[2] < .25 else 0
                cost[i, j] = (max(0, tw - 70) / 30)**2 + (max(0, bend - 50) / 12)**2 + (a / 120)**2 + (b / 400)**2 + 30 * deep**2 + (fix / 12)**2 + (0 if wring is None else (max(0, _twist(m.rig, out, side_) - wring[1], wring[0] - _twist(m.rig, out, side_)) / 6)**2)
                f.append(norm(out[side_ + "Hand"][1] - out[side_ + "LowerArm"][1]))
                h.append(out[side_ + "Hand"][0])
            F.append(np.array(f))
            H.append(np.array(h))
        sv.report = {}
        rest = rest if rest is not None else 52.0 if S == "R" else 0.0
        for i in ends if ends is not None else (0, -1) if float(c["poleL"][0, 0]) < .5 and float(c["poleL"][-1, 0]) < .5 and (S == "L" or c["blade"][-1, 2] < -.5) else (0,):
            cost[i] += (A / 20)**2 + ((B - rest) / 20)**2
        step = ((A[:, None] - A[None]) / 45)**2 + ((B[:, None] - B[None]) / 50)**2      # 160 度と −200 度は同じ向きだが、間を補うと 1 周してしまう
        best, back = cost[0], []
        for i in range(1, len(T)):
            k = best[:, None] + step + ((np.degrees(np.arccos(np.clip(F[i - 1] @ F[i].T, -1, 1))) / 20)**2 + (_angle(H[i - 1], H[i]) / 13)**2)
            back.append(k.argmin(0))
            best = k.min(0) + cost[i]
        j = [int(best.argmin())]
        for b in back[::-1]:
            j.append(int(b[j[-1]]))
        ab = np.stack([A, B], 1)[j[::-1]]
        ab[1:-1] = (ab[:-2] + 2 * ab[1:-1] + ab[2:]) / 4
        os.makedirs(CACHE, exist_ok=True)
        tmp = f"{path[:-4]}_{os.getpid()}.npy"
        np.save(tmp, ab)
        os.replace(tmp, path)
    t = np.linspace(0, clip.length, clip.frames)
    ab, c, poles = pchip(T, ab, t), clip.sample(t), []
    for i in range(len(t)):
        v = {k: x[i] for k, x in c.items()}
        poles.append(rot(_axis(m, v, side_)[1], np.radians(ab[i, 0])) @ norm(v["elbow" + S]))
    clip.ch["elbow" + S], clip.ch["turn" + S] = list(zip(t, poles)), list(zip(t, ab[:, 1:]))


def _twist(rig, g, side_):
    """前腕から見た手のひねり (符号つき、度)。kov/pose.py の「ひねり」と同じ測り方。"""
    ua, la = rig[side_ + "UpperArm"], rig[side_ + "LowerArm"]
    hinge0, fore = norm(np.cross(ua.dir, la.dir)), norm(g[side_ + "Hand"][1] - g[side_ + "LowerArm"][1])
    D = pose.basis(fore, g[side_ + "UpperArm"][0] @ hinge0) @ pose.basis(la.dir, hinge0).T
    v = D.T @ g[side_ + "Hand"][0] @ hinge0
    v = v - la.dir * (v @ la.dir)
    return float(np.degrees(np.arctan2(np.cross(hinge0, v) @ la.dir, hinge0 @ v)))


def forearms(rig, Gs, t):
    """前腕のひねりを、時間に沿ってつなぎ直す。kov/pose.py は手のひねりの 6 割を前腕へ配るが、ひねりが ±180 度をまたぐコマで、前腕が 1 コマに 140 度以上回る。"""
    for side_ in ("Right", "Left"):
        ua, la = rig[side_ + "UpperArm"], rig[side_ + "LowerArm"]
        hinge0 = norm(np.cross(ua.dir, la.dir))
        base, tw = [], []
        for g in Gs:
            fore = norm(g[side_ + "Hand"][1] - g[side_ + "LowerArm"][1])
            D = pose.basis(fore, g[side_ + "UpperArm"][0] @ hinge0) @ pose.basis(la.dir, hinge0).T
            v = D.T @ g[side_ + "Hand"][0] @ hinge0
            v = v - la.dir * (v @ la.dir)
            base.append(D)
            tw.append(np.arctan2(np.cross(hinge0, v) @ la.dir, hinge0 @ v))
        go = np.unwrap(tw)
        turns = np.round((go[-1] - tw[-1]) / (2 * np.pi))
        go = go - 2 * np.pi * turns * smoothstep(.45, 1, np.linspace(0, 1, len(go)))       # 1 周ずれて終わるときは、後半でゆっくり戻す
        for g, D, a in zip(Gs, base, go):
            g[side_ + "LowerArm"] = (D @ rot(la.dir, a * .6), g[side_ + "LowerArm"][1])


def aim_face(m, clip, face):
    """槌の頭を、柄の中で回して打つ面へ向ける (roll)。両の面は同じとみなし、近いほうへ回す。"""
    t = np.linspace(0, clip.length, clip.frames * 2 - 1)
    c, f = clip.sample(t), pchip([a[0] for a in face], [a[1:] for a in face], t)
    c["roll"] = c["roll"] * 0
    H, F = [], []
    for i in range(len(t)):
        g = m.solver.solve({k: a[i] for k, a in c.items()}, "arms")
        R = g["WeaponR"][0] @ m.rig["WeaponR"].R
        az, el = angles(R[:, 1])
        for z, out in ((HOME_FACE, H), (side(np.array(az), np.array(el), np.array(f[i, 0])), F)):
            out.append(np.degrees(np.arctan2(np.dot(np.cross(R[:, 2], z), R[:, 1]), np.dot(R[:, 2], z))))
    m.solver.report = {}
    w, H, F = np.clip(f[:, 1], 0, 1), np.array(H), np.array(F)
    d = np.unwrap(F - H, period=180)
    if w.max() > 0:
        d -= 180 * np.round(d[int(np.argmax(w > .5))] / 180)
    clip.ch["roll"] = list(zip(t, np.unwrap(H + d * w, period=360)))


def steady(m, clip, turn, right=None):
    """歩き・走り: 手首が楽な肘と手の回し方を、1 周を通して 1 つだけ選ぶ (つなぎ目が飛ばない)。turn: 打つ面の向き (side の度)。
    right: 右手の (肘の回し, 手の回し) を自分で決める。待機と同じ側へひねった手首にそろえるため。"""
    T = np.linspace(0, clip.length, 9)[:-1]
    A, B = np.meshgrid(np.arange(-120, 121, 30), np.arange(-120, 121, 40), indexing="ij")
    t = np.linspace(0, clip.length, clip.frames)
    for S in "RL":
        nm, s = ("Right", -1) if S == "R" else ("Left", 1)
        a, b = right if right and S == "R" else np.median(_choose(m, clip.sample(T), S, nm, s, A.ravel().astype(float), B.ravel().astype(float)), 0)
        c = clip.sample(t)
        pole = [rot(_axis(m, {k: x[i] for k, x in c.items()}, nm)[1], np.radians(a)) @ norm(c["elbow" + S][i]) for i in range(len(t))]
        clip.ch["elbow" + S], clip.ch["turn" + S] = list(zip(t, pole)), [(0, (b,))]
    c = clip.sample([0.0])
    g = m.solver.solve({k: v[0] * (0 if k == "roll" else 1) for k, v in c.items()}, "arms")
    R = g["WeaponR"][0] @ m.rig["WeaponR"].R
    z = side(*(np.array(x) for x in angles(R[:, 1])), np.array(turn))
    a = np.degrees(np.arctan2(np.dot(np.cross(R[:, 2], z), R[:, 1]), np.dot(R[:, 2], z)))
    clip.ch["roll"] = [(0, ((a + 90) % 180 - 90,))]
    m.solver.report = {}
    return clip


def quake(clip, fn):
    """背の鐘と、鐘に付いた舌・縄を、鐘の中心のまわりに回す。fn(秒の配列) -> (前へ傾く度, 左へ傾く度)。布の計算の後に足す。"""
    before = clip.after

    def after(rig, Gs, t):
        if before:
            before(rig, Gs, t)
        a = np.stack([np.broadcast_to(x, np.shape(t)) for x in fn(np.asarray(t))], 1)
        sub = ["Bell"] + [b for ch in rig.chains.values() if ch["parent"] == "Bell" for b in ch["bones"]]
        for g, (x, y) in zip(Gs, a):
            D, p = g["UpperChest"][0], g["Bell"][1]
            R = D @ body_rot(x, 0, y) @ D.T
            for n in sub:
                g[n] = (R @ g[n][0], p + R @ (g[n][1] - p))
    clip.after = after
    return clip


def shock(t0, size, hz=4.2, fade=.28):
    """t0 秒に打たれて、震えながら収まる揺れ。"""
    return lambda t: np.where(t > t0, size * np.exp(-np.maximum(t - t0, 0) / fade) * np.sin(2 * np.pi * hz * (t - t0)), 0.0)


def knock(m, L, body, at, spot, spin, sink=.0, back=0.0):
    """at 秒に、槌の頭の打つ面を、背の鐘の spot (口のまわりの角度, 高さ 0..1) へまっすぐ当てる。
    spin: 柄を、面の向きのまわりのどこから出すか (度)。sink: 面を鐘へ沈める深さ (m)。back: 当たる形から、手を留めたまま槌を引き戻す角度 (度。当たる直前のコマで、鐘を突き抜けずに近づける)。body: strike へ渡す体の指示 (hips・hips_rot・spine)。
    返り値 (handR のキーの値 (水平の胸の座標), 方位, 仰角, 打つ面の turn)。鐘が体から遅れる分 (anim.ride) も数える。"""
    n = int(round(at * 30)) + 1
    c = Clip("knock", L, keyed(m.stance, L, {k: body[k] for k in ("hips", "hips_rot", "spine")})).sample(np.arange(n) / 30)
    gs = [m.solver.solve({k: v[i] for k, v in c.items()}, "torso") for i in range(n)]
    lag, most = BELL_LAG
    S = gs[0]["UpperChest"][0]
    for g in gs:
        D = g["UpperChest"][0]
        S = pose.blend_rot(S, D, 1 - np.exp(-1 / (30 * lag)))
        far = np.degrees(np.arccos(np.clip((np.trace(S.T @ D) - 1) / 2, -1, 1)))
        S = pose.blend_rot(S, D, 1 - most / far) if far > most else S
    D, pc = gs[-1]["UpperChest"]
    up = m.rig["UpperChest"].head
    p0 = BELL.at(*spot, 0.0)
    p = pc + D @ (BELL_AT - up) + S @ (p0 - BELL_AT)
    z = -(S @ norm(BELL.at(*spot, .1) - p0))                    # 打つ向き
    u = norm(np.cross(-z, UP))
    b = np.cos(np.radians(spin)) * u + np.sin(np.radians(spin)) * np.cross(-z, u)
    hand = p - z * (MAUL_FACE - sink) - b * MAUL_C
    chest, yaw = pc + D @ (m.solver.chest0 - up), rot(UP, np.radians(c["hips_rot"][-1, 1] + c["spine"][-1, 1]))
    q = np.radians(back)
    b, z = b * np.cos(q) - z * np.sin(q), z * np.cos(q) + b * np.sin(q)
    az, el = angles(b)
    e0, e90 = side(np.array(az), np.array(el), np.array(0.)), side(np.array(az), np.array(el), np.array(90.))
    turn = float(np.degrees(np.arctan2(z @ e90, z @ e0)))
    return yaw.T @ (hand - chest), az - 360 * (az > 0), el, (turn + 90) % 180 - 90
