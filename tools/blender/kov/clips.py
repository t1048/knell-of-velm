"""どの人型でも使い回す動きの生成関数。体格・構え・速さを渡して Clip を返す。

構え (stance) は「指示の名前 -> 値」の辞書。すべてのクリップは構えから始まり、構えへ戻る。
"""
import json
import os
import numpy as np
from .anim import Clip, cyclic
from .mathx import pchip, smoothstep, UP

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


def add(stance, name, *off):
    return tuple(np.asarray(stance[name], float) + np.asarray(off, float))


def keyed(stance, length, keys):
    """keys: 名前 -> [(時刻, 値), ...]。値が None の所は構えの値。書いていない指示は構えのまま。
    先頭と末尾に構えのキーが無ければ足す。"""
    out = {k: [(0, v)] for k, v in stance.items()}
    for n, ks in keys.items():
        if callable(ks):
            out[n] = ks
            continue
        base = stance.get(n)
        ks = [(t, base if v is None else v) for t, v in ks]
        if base is not None and ks[0][0] > 1e-6:
            ks = [(0, base)] + ks
        if base is not None and ks[-1][0] < length - 1e-6:
            ks = ks + [(length, base)]
        out[n] = ks
    return out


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


def locomotion(stance, length, speed, name="run_f", stance_ratio=.25, reach=.36, width=.085, drop=.078, bob=.030, lean=9.0, twist=9.0,
               lift=.16, kick=.36, toe_off=52, land=-12, arms=None, head=(3, 0, 0)):
    """前へ走る・歩く (その場)。接地中の足は、体から見て speed で真っすぐ後ろへ流れるので滑らない。
    stance_ratio: 1 周期のうち片足が着いている割合。reach: 着地する位置 (腰から前へ m)。kick: 後ろへ蹴り上げる高さ。"""
    T = length
    S = stance_ratio * T
    back = speed * S - reach                       # 離地する位置 (腰から後ろへ)
    n = 9
    pos = [(S * i / (n - 1), (-(reach) + speed * S * i / (n - 1), 0.0)) for i in range(n)]
    sw = T - S
    pos += [(S + .012, (back + speed * .012, .004)), (T - .012, (-reach - speed * .012, .004))]   # 着地と離地の速さを地面に合わせる
    pos += [(S + sw * .14, (back + .035 + .05 * speed / 4.6, .075)), (S + sw * .30, (back * .62, kick * .82)), (S + sw * .46, (back * .10, kick * .72)), (S + sw * .66, (-reach * .62, lift)),
            (S + sw * .84, (-reach * 1.16, lift * .50))]
    path = cyclic(T, pos)
    pit = cyclic(T, [(0, land), (S * .22, 0), (S * .50, 2), (S * .78, toe_off * .45), (S, toe_off), (S + sw * .16, toe_off * 1.35), (S + sw * .42, toe_off * .75), (S + sw * .70, 6), (S + sw * .92, land * 1.1)])

    def foot(sign, ph):
        def f(t):
            q = path(np.asarray(t) + ph)
            return np.stack([np.full(len(q), sign * width), q[:, 0], q[:, 1]], 1)
        return f

    def footrot(sign, ph):
        def f(t):
            q = pit(np.asarray(t) + ph)[:, 0]
            return np.stack([q, np.full(len(q), sign * 5.0), 0 * q], 1)
        return f
    w = 2 * np.pi / T
    mid = S * .5                                   # 左足の真ん中の接地 = 体がいちばん低い
    c2 = lambda t: np.cos(2 * w * (np.asarray(t) - mid - .02))
    c1 = lambda t: np.cos(w * (np.asarray(t) - 0.0))    # 左足が前 +
    ch = {k: [(0, v)] for k, v in stance.items()}
    ch["footL"], ch["footR"] = foot(1, 0), foot(-1, T / 2)
    ch["footL_rot"], ch["footR_rot"] = footrot(1, 0), footrot(-1, T / 2)
    ch["hips"] = lambda t: np.stack([.014 * np.sin(w * (t - mid) + np.pi / 2), -.010 + .012 * np.sin(2 * w * (t - mid)), -drop - bob * c2(t)], 1)
    ch["hips_rot"] = lambda t: np.stack([lean * .45 + 1.5 * c2(t), -twist * c1(t), 3.5 * np.cos(w * (t - mid))], 1)
    ch["spine"] = lambda t: np.stack([lean * .75 - 1.5 * c2(t - .03), twist * 2.1 * c1(t - .02), -4.0 * np.cos(w * (t - mid - .02))], 1)
    ch["head"] = lambda t: np.stack([head[0] - 1.0 * c2(t - .04), head[1] + 2.0 * c1(t - .03), 0 * t], 1)
    a = arms or {}
    for side, sg in (("R", 1), ("L", -1)):         # 腕は反対の足と一緒に前へ出る。右手は左足と同じ
        base = np.asarray(a.get("hand" + side, stance["hand" + side]), float)
        amp = np.asarray(a.get("swing" + side, (0, .10, .04)), float)
        ch["hand" + side] = lambda t, base=base, amp=amp, sg=sg: base + np.stack(
            [amp[0] * sg * c1(t - .03), -amp[1] * sg * c1(t - .03), amp[2] * sg * c1(t - .03) + .012 * c2(t - .05)], 1)
    for k in ("blade", "shield", "elbowR", "elbowL", "edge"):
        if k in a:
            ch[k] = [(0, a[k])] if not callable(a[k]) else a[k]
    return Clip(name, length, ch, loop=True, speed=speed, note=f"接地 {stance_ratio:.2f}、歩幅 {speed * T / 2:.2f} m")


def roll(stance, length, distance, travel, name="dodge_f", tuck=None):
    """前へ転がる。travel: [(時刻, 進んだ割合), ...]。体を丸め、いちばん低い所を床に合わせながら 1 回転する。"""
    k = length / .70
    st, d = stance, distance
    R = lambda t: (0, -d * np.interp(t, [a for a, _ in travel], [b for _, b in travel]), 0)
    fl, fr = np.asarray(st["footL"], float), np.asarray(st["footR"], float)
    end = np.array([0, -d, 0])
    p0, s0, h0 = st["hips_rot"], st["spine"], st["head"]
    tk = dict(handL=(.15, -.30, -.10), handR=(-.36, -.12, -.20), blade=(-1, -.12, -.10), shield=(.15, -1, .25))
    tk.update(tuck or {})
    hp = [(0, p0[0]), (.05 * k, 26), (.11 * k, 72), (.18 * k, 140), (.26 * k, 215), (.34 * k, 292), (.41 * k, 350), (.47 * k, 378), (.56 * k, 374), (length, 360 + p0[0])]
    sp = [(0, s0[0]), (.05 * k, 30), (.12 * k, 62), (.30 * k, 66), (.40 * k, 46), (.48 * k, 24), (.58 * k, 12), (length, s0[0])]
    tilt = lambda t: smoothstep(.02, .14, t / k) - smoothstep(.34, .50, t / k)
    hip = lambda t: np.stack([pchip(*zip(*hp), t), p0[1] * (1 - tilt(t)), 10 * tilt(t) + p0[2] * (1 - tilt(t))], 1)
    spn = lambda t: np.stack([pchip(*zip(*sp), t), s0[1] * (1 - tilt(t)), s0[2] + 6 * tilt(t)], 1)

    def head(t):                                   # 転がる間は胸に付いて顎を引く。前後は前を見る
        w = smoothstep(.03, .10, t / k) * (1 - smoothstep(.38, .52, t / k))
        a = hip(t)[:, 0] + spn(t)[:, 0] + 22
        far = np.where(t / k > .25, 360 + h0[0], h0[0])
        return np.stack([far * (1 - w) + a * w, h0[1] * (1 - w), 6 * tilt(t)], 1)
    ch = keyed(st, length, dict(
        root=lambda t: np.array([R(x) for x in t]),
        hips=[(0, None), (.05 * k, (0, -.06, -.20)), (.12 * k, (0, -.05, -.30)), (.36 * k, (0, .02, -.42)), (.45 * k, (0, .05, -.36)), (.55 * k, (0, .03, -.17)), (length, None)],
        hips_rot=hip, spine=spn, head=head,
        ground=[(0, 0), (.07 * k, 0), (.13 * k, 1), (.36 * k, 1), (.45 * k, 0), (length, 0)],
        foot_local=[(0, 0), (.03 * k, 0), (.10 * k, 1), (.33 * k, 1), (.43 * k, 0), (length, 0)],
        footL=[(0, fl), (.02 * k, fl), (.10 * k, fl + [0, -.5, .1]), (.30 * k, fl + end + [0, .10, .10]), (.43 * k, fl + end), (length, fl + end)],
        footR=[(0, fr), (.04 * k, fr), (.12 * k, fr + [0, -.5, .1]), (.30 * k, fr + end + [0, .10, .16]), (.46 * k, fr + end + [0, .06, 0]), (.54 * k, fr + end + [0, .06, 0]), (.61 * k, fr + end + [0, .02, .03]), (.67 * k, fr + end), (length, fr + end)],
        footL_rot=[(0, None), (.05 * k, (35, 5, 0)), (.14 * k, (30, 0, 0)), (.34 * k, (10, 0, 0)), (.43 * k, (4, 10, 0)), (.50 * k, None)],
        footR_rot=[(0, None), (.05 * k, (50, -5, 0)), (.14 * k, (40, 0, 0)), (.34 * k, (20, 0, 0)), (.46 * k, (38, -12, 0)), (.55 * k, (34, -20, 0)), (.67 * k, None)],
        tuckL=[(0, (.12, -.20, -.55)), (.12 * k, (.12, -.16, -.44)), (.20 * k, (.12, -.30, -.30)), (.30 * k, (.12, -.34, -.34)), (.42 * k, (.12, -.30, -.50))],
        tuckR=[(0, (-.12, .10, -.70)), (.12 * k, (-.12, .10, -.60)), (.20 * k, (-.12, -.20, -.36)), (.30 * k, (-.12, -.27, -.38)), (.42 * k, (-.12, -.10, -.50))],
        handL=[(0, None), (.06 * k, (.17, -.42, -.10)), (.14 * k, tk["handL"]), (.36 * k, tk["handL"]), (.50 * k, (.22, -.32, -.20)), (length, None)],
        handR=[(0, None), (.06 * k, (-.36, -.24, -.18)), (.14 * k, tk["handR"]), (.36 * k, tk["handR"]), (.50 * k, (-.38, -.08, -.26)), (length, None)],
        blade=[(0, None), (.08 * k, (-.8, -.6, -.1)), (.14 * k, tk["blade"]), (.38 * k, tk["blade"]), (.50 * k, (-.75, -.7, -.1)), (length, None)],
        shield=[(0, None), (.12 * k, tk["shield"]), (.36 * k, tk["shield"]), (length, None)],
        elbowR=[(0, None), (.14 * k, (-.7, .5, -.4)), (.38 * k, (-.7, .5, -.4)), (length, None)],
    ))
    return Clip(name, length, ch, events={"distance": distance, "travel": travel}, note=f"移動 {distance} m (コードが進める)")
