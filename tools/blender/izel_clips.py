"""塩の聖女イゼルのクリップ。今は確認用の待機 1 つ。残りは CHR-20 が、ここの癖 MANNER から作る。
walk_f・run_f・dash・slash・kneel は、裾の絡みと登場の始まりを見るための下見で、build_izel.py の --trial を付けたときだけ書き出す。
時刻は data/moves/izel.json (無ければ moves_fallback.json) から読む。腕の値は、水平の胸の座標 (kov/shared.py の先頭)。

刃は両手に 1 本ずつ。右は blade、左は gripL で向ける (Manner.upright = 左の刃の構え。胸の座標)。
"""
import sys

import numpy as np
from kov import shared
from kov.clips import times
from kov.mathx import norm, pchip, rot
from izel_model import BLADE_TIP, make_rig

# 細く真っすぐ立ち、頭だけを垂れる。塩の重さで左の肩が下がり、首もそちらへ傾く。刃は両脇に下げて、縦の線を崩さない
MANNER = shared.Manner(make_rig(), hunch=5, crouch=.012, skew=-.25, head=(15, 5, 7), step=(-.075, .055), width=.090, toes=(9, -14), hang=(0, 0), loose=.10,
                       hold=dict(handR=(-.236, -.030, -.590), blade=norm([-.07, -.74, -.67]), elbowR=(-.42, .90, 0), handL=(.246, -.005, -.608), shield=(.9, -.2, 0), elbowL=(.42, .90, 0)),
                       upright=tuple(norm([.08, -.68, -.73])), tip=BLADE_TIP, sway=.8, breath=1.0, weight=1.2)
DROOP = (-5, 2)                                             # 塩の重さで下がった左の鎖骨 (上げ, 前へ)
NAMES = ["idle"] + (["walk_f", "run_f", "dash", "slash", "kneel"] if "--trial" in sys.argv else [])


def idle(L):
    """歌う前の息。ゆっくり深く吸い (0〜1.15 秒)、胸と顔が上がって止まり (〜1.50)、声にならないまま、吐いてうなだれる。"""
    m, u = MANNER, L / 2.8
    air = shared.cyclic(L, [(a * u, v) for a, v in ((0, 0), (.35, .22), (1.10, 1), (1.48, .97), (2.15, .22), (2.55, .02))])
    a = lambda t, lag=0.0: air(np.asarray(t, float) - lag * u)[:, 0]
    w = 2 * np.pi / L

    def wave(key, breath, slow=(0, 0, 0), lag=0.0):
        base = np.asarray(m.stance[key], float)
        return lambda t: base + np.outer(a(t, lag), breath) + np.outer(np.sin(w * np.asarray(t)), slow)
    up = lambda k: (lambda t: np.tile(DROOP if k == "L" else (0, 0), (len(t), 1)) + np.outer(a(t, .04), (6.5 if k == "R" else 4.0, -2)))
    puff = lambda t: 5.0 * np.gradient(a(t, .05), t) * u          # 顔の布: 吸うと口へ寄り、吐くと浮く

    def after(rig, Gs, t):
        q = np.array(t, float)
        q[-1] = L
        for g, v in zip(Gs, puff(q)):
            D, p = g["Veil_1"]
            g["Veil_1"] = (rot(g["Head"][0][:, 0], np.radians(v)) @ D, p)
        Gs[-1]["Veil_1"] = Gs[0]["Veil_1"]
    return shared.act(m, "idle", L, dict(
        hips=wave("hips", (0, -.004, .007), (.006, 0, 0)), hips_rot=wave("hips_rot", (-.8, 0, 0), (0, .5, .5)),
        spine=wave("spine", (-5.0, 0, 0), (0, -.4, -.6), .02), head=wave("head", (-9.5, -1.5, -2.0), (0, .8, .3), .10), shrugR=up("R"), shrugL=up("L"),
    ), dict(
        handR=lambda t: np.asarray(m.hold["handR"]) + np.outer(a(t, .10), (-.012, -.006, .014)), handL=lambda t: np.asarray(m.hold["handL"]) + np.outer(a(t, .14), (.008, -.004, .008)),
    ), loop=True, after=after)


def walk(L, v):
    c = shared.gait(MANNER.but(sway=.6), L, v, swing=(.030, .016))
    c.wind = c.wind * .35                                   # 歩きでは、引き裾の先を床から離さない
    return c


def run(L, v):
    """上体を前へ倒し、刃を両脇に下げたまま走る (下見)。"""
    return shared.gait(MANNER, L, v, "run_f", run=True, lean=14, swing=(.06, .05))


def ease(t, keys):
    return pchip([a for a, _ in keys], [b for _, b in keys], np.asarray(t, float))


def dash(L=1.95):
    """突進 8.5 m の下見。裾が脚と刃に絡まないかだけを見る (技の形は CHR-20)。"""
    m = MANNER
    go = lambda t: np.outer(ease(t, ((0, 0), (.70, 0), (.78, 1.4), (.97, 7.3), (1.05, 8.5), (L, 8.5))), (0, -1, 0))
    low = lambda t: ease(t, ((0, 0), (.55, 1), (1.15, 1), (1.75, 0), (L, 0)))
    st = {k: np.asarray(v, float) for k, v in m.stance.items()}
    mix = lambda k, d: (lambda t: st[k] + np.outer(low(t), d))
    return shared.act(m, "dash", L, dict(root=go, hips=mix("hips", (0, -.05, -.16)), hips_rot=mix("hips_rot", (14, 0, 0)), spine=mix("spine", (14, 0, 0)), head=mix("head", (-6, 0, 0)),
                                         footL=lambda t: st["footL"] + go(t) + np.outer(low(t), (0, -.34, 0)), footR=lambda t: st["footR"] + go(t) + np.outer(low(t), (0, .38, 0)), footR_rot=mix("footR_rot", (38, 0, 0))))


def slash(L=1.4):
    """右から左へ振り抜く斬りの下見。振りかぶった刃と引き裾の近さだけを見る (技の形は CHR-20)。"""
    m = MANNER
    k = ((0, 0), (.45, -1), (.55, -1), (.68, 1), (.90, 1), (L, 0))
    yaw = lambda t: ease(t, k)
    st = {n: np.asarray(v, float) for n, v in m.stance.items()}
    arm = [(0, m.hold["handR"]), (.45, (-.50, .02, -.05)), (.55, (-.50, .02, -.05)), (.61, (-.10, -.58, -.12)), (.68, (.30, -.42, -.20)), (.90, (.30, -.38, -.24)), (L, m.hold["handR"])]
    aim = [(0, m.hold["blade"]), (.45, norm([-.75, .55, .35])), (.55, norm([-.75, .55, .35])), (.61, norm([-.35, -.93, 0])), (.68, norm([.90, -.40, -.10])), (.90, norm([.88, -.20, -.30])), (L, m.hold["blade"])]
    return shared.act(m, "slash", L, dict(hips_rot=lambda t: st["hips_rot"] + np.outer(yaw(t), (0, 22, 0)), spine=lambda t: st["spine"] + np.outer(yaw(t), (0, 38, 0)), hips=lambda t: st["hips"] + np.outer(np.abs(yaw(t)), (0, 0, -.07))),
                      dict(handR=arm, blade=aim))


def kneel(L):
    """登場の始まりの姿 (下見): 両膝をつき、手を胸の前で組み、うなだれる。刃は出ていない。"""
    m = MANNER.but(hold=dict(handR=(-.042, -.290, -.205), blade=norm([.10, -.45, .90]), elbowR=(-.8, .1, -.8), handL=(.040, -.300, -.215), shield=(.8, -.5, 0), elbowL=(.8, .1, -.8)), upright=tuple(norm([-.10, -.45, .90])))
    s = dict(hips=(0, .10, -.620), hips_rot=(4, 0, 0), spine=(10, 0, -2), head=(30, 0, 5), footL=(.085, .430, 0), footR=(-.085, .440, 0), footL_rot=(62, 4, 0), footR_rot=(62, -4, 0), kneeL=(.10, -1, 0), kneeR=(-.10, -1, 0))
    m.stance.update(s)
    return shared.act(m, "kneel", L, {k: (lambda t, v=v: np.tile(np.asarray(v, float), (len(t), 1))) for k, v in s.items()}, loop=True, loose=0)


def build(only=None):
    tm = times("izel")["clips"]
    n, v = (lambda k: tm[k]["length"]), (lambda k: tm[k]["speed"])
    make = {"idle": lambda: idle(n("idle")), "walk_f": lambda: walk(n("walk_f"), v("walk_f")), "run_f": lambda: run(n("run_f"), v("run_f")), "dash": dash, "slash": slash, "kneel": lambda: kneel(2.0)}
    return [f() for k, f in make.items() if k in (only or NAMES)]
