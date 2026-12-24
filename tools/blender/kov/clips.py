"""どの人型でも使い回す動きの生成関数。体格・構え・速さを渡して Clip を返す。

構え (stance) は「指示の名前 -> 値」の辞書。すべてのクリップは構えから始まり、構えへ戻る。
"""
import json
import os
import numpy as np
from .anim import Clip, cyclic
from .mathx import body_rot, norm, pchip, smoothstep, UP

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))


def times(character):
    """クリップと技の時刻。data/moves/<ID>.json を優先し、無いものだけ控えから取る。"""
    fb = json.load(open(os.path.join(ROOT, "tools", "blender", "moves_fallback.json"), encoding="utf8")).get(character, {})
    out = {k: dict(fb.get(k, {})) for k in ("clips", "moves")}
    p = os.path.join(ROOT, "data", "moves", character + ".json")
    if os.path.exists(p):
        d = json.load(open(p, encoding="utf8"))
        for k in out:
            for n, v in d.get(k, {}).items():
                out[k][n] = {**out[k].get(n, {}), **v}
    return out


def tuning(character):
    """data/<ID>.json の数値 (回避の距離と時間配分など)。"""
    return json.load(open(os.path.join(ROOT, "data", character + ".json"), encoding="utf8"))[character]


def ground_dir(heading):
    """進む向き (度。0 = 前、90 = 左、-90 = 右、180 = 後ろ) の単位ベクトル。"""
    a = np.radians(heading)
    return np.array([np.sin(a), -np.cos(a), 0.0])


def add(stance, name, *off):
    return tuple(np.asarray(stance[name], float) + np.asarray(off, float))


def pose_at(clip, t):
    """クリップの時刻 t の指示。root を 0 に戻し、足もその分ずらす。続きの技の始まりの姿勢に使う。"""
    v = {k: a[0].copy() for k, a in clip.sample([t]).items()}
    for f in ("footL", "footR"):
        v[f] = v[f] - v["root"]
    v["root"] = v["root"] * 0
    for f in ("hips_rot", "head"):                  # 転がりの後は 1 回転ぶん多い
        v[f] = (v[f] + 180) % 360 - 180
    return v


def aim(yaw, v):
    """世界で見た向き v を、yaw 度だけ左を向いた胸から見た向きに直す。blade・edge・shield のキーを世界の向きで書ける。"""
    a = np.radians(yaw)
    x, y, z = v
    return (x * np.cos(a) + y * np.sin(a), -x * np.sin(a) + y * np.cos(a), z)


def lean(hips_rot, spine, v):
    """世界で見た位置や向き v を、腰と背骨を曲げた胸から見た値に直す。猫背の敵の hand・blade・shield・elbow を世界の値で書ける。"""
    return tuple((body_rot(*hips_rot) @ body_rot(*spine)).T @ np.asarray(v, float))


def keyed(stance, length, keys, start=None):
    """keys: 名前 -> [(時刻, 値), ...]。値が None の所は構えの値。書いていない指示は構えのまま。
    先頭と末尾に構えのキーが無ければ足す。start (pose_at の返り値) を渡すと、先頭は構えでなくその姿勢になる。"""
    out = {k: [(0, v)] for k, v in stance.items()}
    if start is not None:
        keys = {**{k: [(length * .75, None)] for k in stance if k not in keys}, **keys}
    for n, ks in keys.items():
        if callable(ks):
            out[n] = ks
            continue
        base = stance.get(n)
        ks = [(t, base if v is None else v) for t, v in ks]
        if base is not None and ks[0][0] > 1e-6:
            ks = [(0, base if start is None else start[n])] + ks
        elif start is not None and ks[0][0] > 1e-6:
            ks = [(0, start[n])] + ks
        if base is not None and ks[-1][0] < length - 1e-6:
            ks = ks + [(length, base)]
        out[n] = ks
    return out


def pin(solver, ch, length, weight, rate=60, **world):
    """手と剣・盾を、体の動きに関係なく世界の位置と向きに留める (突き刺した剣、床に投げ出した腕)。ch を書き換えて返す。
    weight: [(時刻, 0..1), ...]。world: handR・handL は位置、blade・edge・shield・elbowR・elbowL は向き。どれも [(時刻, 値), ...]。
    root が動くクリップでは、値は技の始まりの体の中心から見た位置。"""
    n = int(np.ceil(length * rate)) + 1
    t = np.linspace(0, length, n)
    w = pchip(*zip(*weight), t)
    c = Clip("pin", length, ch).sample(t)
    goal = {k: pchip([a for a, _ in v], [b for _, b in v], t) for k, v in world.items()}
    val = {k: c[k].copy() for k in world}
    for i in np.nonzero(w > 1e-4)[0]:
        D, p = solver.solve({k: v[i] for k, v in c.items()})["UpperChest"]
        o = p + D @ (solver.chest0 - solver.b["UpperChest"].head)
        for k in world:
            g = D.T @ (goal[k][i] - (o if k.startswith("hand") else 0))
            a = val[k][i]
            if not k.startswith("hand"):
                g, a = norm(g), a / max(np.linalg.norm(a), 1.0)
            val[k][i] = a * (1 - w[i]) + g * w[i]
    for k in world:
        ch[k] = list(zip(t, val[k]))
    return ch


def idle(stance, length, breath=1.0, sway=1.0, name="idle"):
    """呼吸と重心の揺れ。腰 -> 胸 -> 腕の順に少しずつ遅れる。"""
    def wave(base, amp, lag=0.0, k=1):
        base, amp = np.asarray(base, float), np.asarray(amp, float)
        return lambda t: base + amp * np.sin(2 * np.pi * k * (np.asarray(t) / length - lag))[:, None]
    s = dict(stance)
    ch = {k: [(0, v)] for k, v in s.items()}
    b, w = breath, sway
    ch["hips"] = lambda t: np.asarray(s["hips"], float) + np.stack(
        [.010 * w * np.sin(2 * np.pi * t / length), .004 * w * np.sin(2 * np.pi * t / length + 1), -.006 * b * np.sin(2 * np.pi * t / length + .4)], 1)
    ch["hips_rot"] = wave(s["hips_rot"], (.5 * b, 1.2 * w, .7 * w), .05)
    ch["spine"] = wave(s["spine"], (-2.6 * b, -.8 * w, -.8 * w), .02)
    ch["head"] = wave(s["head"], (1.2 * b, 1.6 * w, .4 * w), .15)
    ch["shrugR"] = wave(s.get("shrugR", (0, 0)), (2.0 * b, 0), .04)
    ch["shrugL"] = wave(s.get("shrugL", (0, 0)), (2.0 * b, 0), .06)
    ch["handR"] = wave(s["handR"], (-.003, .004, .010 * b), .12)
    ch["handL"] = wave(s["handL"], (.003, -.004, .009 * b), .16)
    ch["blade"] = wave(s["blade"], (.020 * w, 0, .030 * b), .20)
    return Clip(name, length, ch, loop=True)


# 足の振り出し [(振りの割合, 進む向きの位置, 高さ), ...]。位置は 着地 (+1) と離地 (-1) を基準にした割合
SWING_F = lambda reach, back, lift, kick, v: [(.14, -(back + (.035 + .05 * v / 4.6) * min(1, kick / .3)), .075 * min(1, kick / .3)), (.30, -back * .62, kick * .82), (.46, -back * .10, kick * .72), (.66, reach * .62, lift), (.84, reach * 1.16, lift * .50)]
SWING_B = lambda reach, back, lift, kick, v: [(.12, -(back + .020), lift * .30), (.30, -back * .66, lift * .85), (.50, reach * .05, lift), (.72, reach * .74, lift * .75), (.89, reach * 1.08, lift * .28)]


def locomotion(stance, length, speed, name="run_f", heading=0.0, hip_yaw=0.0, chest_yaw=0.0, foot_yaw=5.0, stance_ratio=.25, reach=.36, width=.085, drop=.078, bob=.030,
               lean=9.0, twist=9.0, roll=3.5, lift=.16, kick=.36, toe_off=52, land=-12, pitch=None, arms=None, head=(3, 0, 0), wind=.36):
    """走る・歩く (その場)。接地中の足は、体から見て speed で真っすぐ後ろへ流れるので滑らない。
    どの向きでも、左足は周の 0%、右足は 50% で着地する。stance_ratio もそろえれば、向きの違うクリップを混ぜても足が滑らない。
    heading: 進む向き。hip_yaw / chest_yaw: 腰と胸の向き (横走りは腰だけ進む向きへひねり、胸は相手へ向ける)。foot_yaw: 足先の外向き (腰から見て)。
    stance_ratio: 1 周期のうち片足が着いている割合。reach: 着地する位置 (腰から進む向きへ m)。kick: 後ろへ蹴り上げる高さ。
    bob: 走りは + (着地の真ん中で沈む)、歩きは - (両足が着くときに沈む)。pitch: かかとの上がりのキーを丸ごと差し替える。"""
    T = length
    S = stance_ratio * T
    back = speed * S - reach                       # 離地する位置 (腰から後ろへ)
    bwd = abs(heading) > 120
    n = 9
    pos = [(S * i / (n - 1), (reach - speed * S * i / (n - 1), 0.0)) for i in range(n)]
    sw = T - S
    pos += [(S + .012, (-back - speed * .012, .010)), (T - .012, (reach + speed * .012, .004))]   # 着地と離地の速さを地面に合わせる
    pos += [(S + sw * f, (u, z)) for f, u, z in (SWING_B if bwd else SWING_F)(reach, back, lift, kick, speed)]
    path = cyclic(T, pos)
    pit = cyclic(T, [(S * a if a <= 1 else S + sw * (a - 1), v) for a, v in pitch] if pitch else
                 [(0, land), (S * .22, 0), (S * .50, 2), (S * .78, toe_off * .45), (S, toe_off), (S + sw * .16, toe_off * 1.35), (S + sw * .42, toe_off * .75), (S + sw * .70, 6), (S + sw * .92, land * 1.1)])
    go = ground_dir(heading)
    side = ground_dir(heading + 90) * (-1 if bwd else 1)          # 左足のある側
    ahead = .095 * np.sin(np.radians(heading - hip_yaw))          # 腰をひねり残した分だけ、左の股関節が進む向きへ出る

    def foot(sign, ph):
        def f(t):
            q = path(np.asarray(t) + ph)
            heel = .17 * np.sin(np.radians(np.maximum(0, -pit(np.asarray(t) + ph)[:, 0])))     # かかとから着くとき、指の付け根は浮く
            return np.outer(q[:, 0] + sign * ahead, go) + side * sign * width + np.outer(q[:, 1] + heel, UP)
        return f

    def footrot(sign, ph):
        def f(t):
            q = pit(np.asarray(t) + ph)[:, 0]
            return np.stack([q, np.full(len(q), hip_yaw + sign * foot_yaw), 0 * q], 1)
        return f
    w = 2 * np.pi / T
    mid = S * .5                                   # 左足の真ん中の接地 = 走りでは体がいちばん低い
    c2 = lambda t: np.cos(2 * w * (np.asarray(t) - mid - .02))
    c1 = lambda t: np.cos(w * (np.asarray(t) - 0.0))    # 左足が進む向きへ出る +
    tw = -twist if bwd else twist
    ch = {k: [(0, v)] for k, v in stance.items()}
    ch["footL"], ch["footR"] = foot(1, 0), foot(-1, T / 2)
    ch["footL_rot"], ch["footR_rot"] = footrot(1, 0), footrot(-1, T / 2)
    for k, sg in (("kneeL", 1), ("kneeR", -1)):    # 膝の向きは腰から見て決めるので、足先の向き (世界) の分を戻す
        a = np.radians(-.6 * hip_yaw)
        x, y = sg * .12, -1.0
        ch[k] = [(0, (x * np.cos(a) - y * np.sin(a), x * np.sin(a) + y * np.cos(a), 0))]
    ch["hips"] = lambda t: np.outer(.014 * np.sin(w * (t - mid) + np.pi / 2), side) + np.outer(.010 - .012 * np.sin(2 * w * (t - mid)), go) + np.outer(-drop - bob * c2(t), UP)
    ch["hips_rot"] = lambda t: np.stack([lean * .45 + 1.5 * c2(t), hip_yaw - tw * c1(t), roll * np.cos(w * (t - mid))], 1)
    ch["spine"] = lambda t: np.stack([lean * .75 - 1.5 * c2(t - .03), chest_yaw - hip_yaw + tw * 2.1 * c1(t - .02), -1.15 * roll * np.cos(w * (t - mid - .02))], 1)
    ch["head"] = lambda t: np.stack([head[0] - 1.0 * c2(t - .04), head[1] + (2.0 if not bwd else -2.0) * c1(t - .03), 0 * t], 1)
    a = arms or {}
    for S_, sg in (("R", 1), ("L", -1)):           # 腕は反対の足と一緒に前へ出る。右手は左足と同じ
        base = np.asarray(a.get("hand" + S_, stance["hand" + S_]), float)
        amp = np.asarray(a.get("swing" + S_, (0, .10, .04)), float) * (-1 if bwd else 1)
        ch["hand" + S_] = lambda t, base=base, amp=amp, sg=sg: base + np.stack(
            [amp[0] * sg * c1(t - .03), -amp[1] * sg * c1(t - .03), amp[2] * sg * c1(t - .03) + .012 * c2(t - .05)], 1)
    for k in ("blade", "shield", "elbowR", "elbowL", "edge"):
        if k in a:
            ch[k] = [(0, a[k])] if not callable(a[k]) else a[k]
    return Clip(name, length, ch, loop=True, speed=speed, heading=heading, wind=-go * speed * wind, note=f"接地 {stance_ratio:.2f}、歩幅 {speed * T / 2:.2f} m")


def cubic_travel(travel, t):
    """travel [(時刻, 進んだ割合), ...] を、体を進めるコード (src/player/states/dodge.gd) と同じ 3 次の補間で読む。"""
    T, V = np.array(travel, float).T
    ta, va = np.concatenate([[2 * T[0] - T[1]], T, [2 * T[-1] - T[-2]]]), np.concatenate([[2 * V[0] - V[1]], V, [V[-1]]])
    t = np.asarray(t, float)
    i = np.clip(np.searchsorted(T, t, side="right") - 1, 0, len(T) - 2)
    pre, a, b, post = (va[i + k] for k in range(4))
    tp, t0, t1, t2 = (ta[i + k] for k in range(4))
    # Godot の cubic_interpolate_in_time (Barry-Goldman)
    x, to, before, after = np.clip(t - t0, 0, t1 - t0), t1 - t0, tp - t0, t2 - t0
    mix = lambda p, q, w: p + (q - p) * w
    a1, a2, a3 = mix(pre, a, (x - before) / -before), mix(a, b, x / to), mix(b, post, (x - to) / (after - to))
    b1, b2 = mix(a1, a2, (x - before) / (to - before)), mix(a2, a3, x / after)
    return np.where(t >= T[-1], V[-1], mix(b1, b2, x / to))


def travelled(distance, travel, heading):
    """回避の root: コードが体を進める量と同じ。travel: [(時刻, 進んだ割合), ...]。点が 3 つまでなら折れ線。"""
    go = ground_dir(heading)
    return lambda t: np.outer(distance * (cubic_travel(travel, t) if len(travel) > 3 else np.interp(t, *zip(*travel))), go)


def step_out(ch, stance, end, stride, at, second, settle, foot_yaw=0.0):
    """回避の終わりの足を差し替える。左足は、つなぐ走り stride の 1 歩目と同じ所へ at 秒に着き、右足は構えの所へ second 秒に着く。
    左足は、右足に乗ってから settle = (上げる秒, 下ろす秒) で構えの所へ踏み直す。どちらの足も、床にある間は世界に止まる。
    倒したままなら at 秒から走りへ混ざるので、同じ足が同じ所に着いて滑らない。離せば、残りの勢いを 2 歩で受け止めて止まる。"""
    L, R = np.asarray(stance["footL"], float) + end, np.asarray(stance["footR"], float) + end
    step = stride.sample([0.0])
    yaw = float(step["footL_rot"][0, 1])
    here = ch["root"](np.array([at]))[0]
    P = here + step["footL"][0] * [1, 1, 0]
    a, b = settle
    up = lambda p, z: p + UP * z
    before = lambda ks, t: [k for k in ks if k[0] < t - 1e-6]
    last = ch["footL"][-1][0]
    ch["footL"] = before(ch["footL"], at - .09) + [(at - .07, up(P, .13)), (at - .03, up(P, .045)), (at, P), (a, P), (a + (b - a) * .45, up(P * .5 + L * .5, .055)), (b, L), (last, L)]
    ch["footR"] = before(ch["footR"], at - .09) + [(second - .11, up(R, .17)), (second - .045, up(R, .065)), (second, R), (last, R)]
    ch["footL_rot"] = before(ch["footL_rot"], at - .10) + [(at - .04, (2, yaw, 0)), (at + .03, (0, yaw, 0)), (a - .01, (6, yaw * .8, 0)), (a + (b - a) * .4, (20, yaw * .4 + 3, 0)), (b, stance["footL_rot"]), (last, stance["footL_rot"])]
    ch["footR_rot"] = before(ch["footR_rot"], at - .10) + [(second - .05, (28, -20 + foot_yaw, 0)), (second, (24, -24 + foot_yaw * .5, 0)), (a + .03, (6, -34, 0)), (b, stance["footR_rot"]), (last, stance["footR_rot"])]
    if "foot_local" in ch:
        ch["foot_local"] = before(ch["foot_local"], at - .13) + [(at - .10, 1), (at - .015, 0), (last, 0)]


def roll(stance, length, distance, travel, name="dodge_f", heading=0.0, tuck=None, stride=None, land=(.38, .44), settle=(.465, .575)):
    """heading の向きへ体を回し、そのまま前転する (0 = 前、90 = 左、-90 = 右)。起き上がりながら構えの向きへ戻る。
    体を丸め、いちばん低い所を床に合わせながら 1 回転する。stride (つなぐ走りのクリップ) を渡すと、終わりの足を step_out で置く。land は左足・右足が着く秒。"""
    k = length / .70
    st, go = stance, ground_dir(heading)
    fl, fr = np.asarray(st["footL"], float), np.asarray(st["footR"], float)
    end = go * distance
    at = lambda u, z: go * u + UP * z              # 進む向きに u、上に z
    p0, s0, h0 = st["hips_rot"], st["spine"], st["head"]
    tk = dict(handL=(.15, -.30, -.10), handR=(-.37, -.14, -.27), blade=(-1, -.30, .06), shield=(.15, -1, .25), elbowR=(-.6, .4, -.8))
    tk.update(tuck or {})
    hp = [(0, p0[0]), (.05 * k, 26), (.11 * k, 72), (.18 * k, 140), (.26 * k, 215), (.34 * k, 292), (.41 * k, 350), (.47 * k, 378), (.56 * k, 374), (length, 360 + p0[0])]
    sp = [(0, s0[0]), (.05 * k, 30), (.12 * k, 62), (.30 * k, 66), (.40 * k, 46), (.48 * k, 24), (.58 * k, 12), (length, s0[0])]
    side = heading != 0
    turn = lambda t: smoothstep(-.02 if side else .02, .11 if side else .14, t / k) - smoothstep(.35 if side else .34, .58 if side else .50, t / k)
    tilt = lambda t: smoothstep(.02, .14, t / k) - smoothstep(.34, .50, t / k)
    turn0 = turn(np.zeros(1))[0]
    turned = lambda t: np.clip((turn(t) - turn0) / (1 - turn0), 0, 1)
    hip = lambda t: np.stack([pchip(*zip(*hp), t), p0[1] * (1 - turned(t)) + heading * turned(t), 10 * tilt(t) + p0[2] * (1 - tilt(t))], 1)
    spn = lambda t: np.stack([pchip(*zip(*sp), t), s0[1] * (1 - tilt(t)), s0[2] + 6 * tilt(t)], 1)

    def head(t):                                   # 転がる間は胸に付いて顎を引く。前後は前を見る
        w = smoothstep(.03, .10, t / k) * (1 - smoothstep(.38, .52, t / k))
        a = hip(t)[:, 0] + spn(t)[:, 0] + 22
        far = np.where(t / k > .25, 360 + h0[0], h0[0])
        return np.stack([far * (1 - w) + a * w, h0[1] * (1 - w) + heading * turned(t) * w, 6 * tilt(t)], 1)
    hy = heading * .6                              # 踏み切る足も、進む向きへ回す
    ch = keyed(st, length, dict(
        root=travelled(distance, travel, heading),
        hips=[(0, None), (.05 * k, at(.06, -.20)), (.12 * k, at(.05, -.30)), (.36 * k, at(-.02, -.42)), (.45 * k, at(-.05, -.36)), (.55 * k, at(-.03, -.17)), (length, None)],
        hips_rot=hip, spine=spn, head=head,
        ground=[(0, 0), (.07 * k, 0), (.13 * k, 1), (.36 * k, 1), (.45 * k, 0), (length, 0)],
        foot_local=[(0, 0), (.03 * k, 0), (.10 * k, 1), (.33 * k, 1), (.43 * k, 0), (length, 0)],
        footL=[(0, fl), (.02 * k, fl), (.10 * k, fl + at(.5, .1)), (.30 * k, fl + end + at(-.10, .10)), (.43 * k, fl + end), (length, fl + end)],
        footR=[(0, fr), (.04 * k, fr), (.12 * k, fr + at(.5, .1)), (.30 * k, fr + end + at(-.10, .16)), (.46 * k, fr + end + at(-.06, 0)), (.54 * k, fr + end + at(-.06, 0)), (.61 * k, fr + end + at(-.02, .03)), (.67 * k, fr + end), (length, fr + end)],
        footL_rot=[(0, None), (.05 * k, (35, 5 + hy, 0)), (.14 * k, (30, 0, 0)), (.34 * k, (10, 0, 0)), (.43 * k, (4, 10 + hy * .3, 0)), (.50 * k, None)],
        footR_rot=[(0, None), (.05 * k, (50, -5 + hy, 0)), (.14 * k, (40, 0, 0)), (.34 * k, (20, 0, 0)), (.46 * k, (38, -12, 0)), (.55 * k, (34, -20, 0)), (.67 * k, None)],
        tuckL=[(0, (.12, -.20, -.55)), (.12 * k, (.12, -.16, -.44)), (.20 * k, (.12, -.30, -.30)), (.30 * k, (.12, -.34, -.34)), (.42 * k, (.12, -.30, -.50))],
        tuckR=[(0, (-.12, .10, -.70)), (.12 * k, (-.12, .10, -.60)), (.20 * k, (-.12, -.20, -.36)), (.30 * k, (-.12, -.27, -.38)), (.42 * k, (-.12, -.10, -.50))],
        handL=[(0, None), (.06 * k, (.17, -.42, -.10)), (.14 * k, tk["handL"]), (.36 * k, tk["handL"]), (.50 * k, (.22, -.32, -.20)), (length, None)],
        handR=[(0, None), (.06 * k, (-.36, -.20, -.28)), (.14 * k, tk["handR"]), (.36 * k, tk["handR"]), (.50 * k, (-.37, -.10, -.34)), (length, None)],
        blade=[(0, None), (.08 * k, (-.8, -.7, .25)), (.14 * k, tk["blade"]), (.38 * k, tk["blade"]), (.50 * k, (-.55, -.9, .0)), (length, None)],
        shield=[(0, None), (.12 * k, tk["shield"]), (.36 * k, tk["shield"]), (length, None)],
        elbowR=[(0, None), (.14 * k, tk["elbowR"]), (.38 * k, tk["elbowR"]), (length, None)],
    ))
    if stride:
        step_out(ch, st, end, stride, land[0], land[1], settle, heading * .15)
    return Clip(name, length, ch, heading=heading, rate=60, events={"distance": distance, "travel": travel}, note=f"移動 {distance} m (コードが進める)")


def roll_back(stance, length, distance, travel, name="dodge_b", tuck=None, stride=None, land=(.38, .44), settle=(.465, .575)):
    """前を向いたまま後ろへ転がる。しゃがんで尻 -> 背中 -> 肩の順に着き、足が頭を越えて着地する。stride・land・settle は roll と同じ。"""
    k = length / .70
    st, go = stance, ground_dir(180)
    fl, fr = np.asarray(st["footL"], float), np.asarray(st["footR"], float)
    end = go * distance
    at = lambda u, z: go * u + UP * z
    p0, s0, h0 = st["hips_rot"], st["spine"], st["head"]
    tk = dict(handL=(.17, -.32, -.08), handR=(-.37, -.14, -.27), blade=(-1, -.30, .06), shield=(.15, -1, .25), elbowR=(-.6, .4, -.8))
    tk.update(tuck or {})
    hp = [(0, p0[0]), (.045 * k, 6), (.10 * k, -34), (.17 * k, -100), (.24 * k, -172), (.31 * k, -240), (.38 * k, -300), (.45 * k, -338), (.55 * k, -350), (length, -360 + p0[0])]
    sp = [(0, s0[0]), (.05 * k, 32), (.12 * k, 58), (.30 * k, 64), (.38 * k, 48), (.46 * k, 30), (.57 * k, 15), (length, s0[0])]
    tilt = lambda t: smoothstep(.01, .10, t / k) - smoothstep(.36, .54, t / k)
    hip = lambda t: np.stack([pchip(*zip(*hp), t), p0[1] * (1 - tilt(t)), 8 * tilt(t) + p0[2] * (1 - tilt(t))], 1)
    spn = lambda t: np.stack([pchip(*zip(*sp), t), s0[1] * (1 - tilt(t)), s0[2] + 5 * tilt(t)], 1)

    def head(t):                                   # しゃがみまでは相手を見て、転がる間は顎を引き、起きたらまた相手を見る
        w = smoothstep(.05, .13, t / k) * (1 - smoothstep(.36, .50, t / k))
        a = hip(t)[:, 0] + spn(t)[:, 0] + 20
        far = np.where(t / k > .22, -360 + h0[0], h0[0])
        return np.stack([far * (1 - w) + a * w, h0[1] * (1 - w), 5 * tilt(t)], 1)
    ch = keyed(st, length, dict(
        root=travelled(distance, travel, 180),
        hips=[(0, None), (.05 * k, at(-.10, -.26)), (.11 * k, at(-.02, -.46)), (.34 * k, at(.05, -.42)), (.43 * k, at(.06, -.36)), (.55 * k, at(.02, -.16)), (length, None)],
        hips_rot=hip, spine=spn, head=head,
        ground=[(0, 0), (.06 * k, 0), (.12 * k, 1), (.33 * k, 1), (.42 * k, 0), (length, 0)],
        foot_local=[(0, 0), (.04 * k, 0), (.13 * k, 1), (.30 * k, 1), (.39 * k, 0), (length, 0)],
        footL=[(0, fl), (.04 * k, fl), (.13 * k, fl + at(.6, .2)), (.30 * k, fl + end + at(.06, .16)), (.41 * k, fl + end + at(.10, 0)), (.50 * k, fl + end + at(.10, 0)), (.57 * k, fl + end + at(.04, .03)), (.64 * k, fl + end), (length, fl + end)],
        footR=[(0, fr), (.02 * k, fr), (.12 * k, fr + at(.6, .2)), (.30 * k, fr + end + at(.04, .12)), (.39 * k, fr + end), (length, fr + end)],
        footL_rot=[(0, None), (.04 * k, (0, 4, 0)), (.12 * k, (-10, 0, 0)), (.24 * k, (20, 0, 0)), (.32 * k, (40, 0, 0)), (.41 * k, (34, 4, 0)), (.50 * k, (20, 6, 0)), (.64 * k, None)],
        footR_rot=[(0, None), (.04 * k, (0, -20, 0)), (.12 * k, (-10, 0, 0)), (.24 * k, (20, 0, 0)), (.32 * k, (40, 0, 0)), (.39 * k, (40, -16, 0)), (.50 * k, (12, -34, 0)), (.60 * k, None)],
        tuckL=[(0, (.12, -.34, -.46)), (.13 * k, (.12, -.36, -.30)), (.22 * k, (.12, -.32, -.30)), (.30 * k, (.12, -.34, -.44)), (.40 * k, (.12, -.26, -.60))],
        tuckR=[(0, (-.13, -.28, -.48)), (.13 * k, (-.13, -.32, -.34)), (.22 * k, (-.13, -.28, -.32)), (.30 * k, (-.13, -.26, -.50)), (.40 * k, (-.13, -.10, -.66))],
        handL=[(0, None), (.06 * k, (.19, -.38, -.12)), (.14 * k, tk["handL"]), (.32 * k, tk["handL"]), (.44 * k, (.22, -.36, -.18)), (length, None)],
        handR=[(0, None), (.06 * k, (-.36, -.16, -.30)), (.14 * k, tk["handR"]), (.32 * k, tk["handR"]), (.46 * k, (-.37, -.13, -.34)), (length, None)],
        blade=[(0, None), (.08 * k, (-.8, -.7, .25)), (.14 * k, tk["blade"]), (.34 * k, tk["blade"]), (.47 * k, (-.55, -.9, .0)), (length, None)],
        shield=[(0, None), (.12 * k, tk["shield"]), (.34 * k, tk["shield"]), (length, None)],
        elbowR=[(0, None), (.14 * k, tk["elbowR"]), (.36 * k, tk["elbowR"]), (length, None)],
    ))
    if stride:
        step_out(ch, st, end, stride, land[0], land[1], settle)
    return Clip(name, length, ch, heading=180.0, drag=.4, rate=60, events={"distance": distance, "travel": travel}, note=f"移動 {distance} m (コードが進める)")
