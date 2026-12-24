"""塩の聖女イゼルのクリップ 16。待機・移動と、体の癖 (MANNER) をここに書く。技 7 つは izel_attacks.py、崩れ・致命・登場・撃破は izel_rites.py。
時刻は data/moves/izel.json から読む。腕の値は、水平の胸の座標 (kov/shared.py の先頭)。

刃は両手に 1 本ずつ。右は blade、左は gripL で向ける (Manner.upright = 左の刃の構え。胸の座標)。技では izel_blades.py の sweep が両方を書く。
動きの共通の癖: 歌うように静かに動き、足音も息も乱さない。技の前には必ず止まり、振り終わるとまた縦の線へ戻る。
"""
import numpy as np
from kov import shared
from kov.clips import lean, times
from kov.mathx import norm, rot
from izel_attacks import HITBOX, Moves, NAMES as ATTACKS  # noqa: F401  (HITBOX は check_actor.py と build.py が読む)
from izel_hem import tidy
from izel_model import BLADE_TIP, make_rig

# 細く真っすぐ立ち、頭だけを垂れる。塩の重さで左の肩が下がり、首もそちらへ傾く。刃は両脇に下げて、縦の線を崩さない
MANNER = shared.Manner(make_rig(), hunch=5, crouch=.012, skew=-.25, head=(15, 5, 7), step=(-.075, .055), width=.090, toes=(9, -14), hang=(0, 0), loose=.10,
                       hold=dict(handR=(-.236, -.030, -.590), blade=norm([-.07, -.74, -.67]), elbowR=(-.42, .90, 0), handL=(.246, -.005, -.608), shield=(.9, -.2, 0), elbowL=(.42, .90, 0)),
                       upright=tuple(norm([.08, -.68, -.73])), tip=BLADE_TIP, sway=.8, breath=1.0, weight=1.2)
DROOP = (-5, 2)                                             # 塩の重さで下がった左の鎖骨 (上げ, 前へ)
# 走り: 腕を後ろへ引き、両刃を裾の外へ八の字に流す。刃を真後ろへ向けると手首が裏返るので、外の下へ向け、手を柄のまわりに 30 度回す
RUN = MANNER.but(hold=dict(MANNER.hold, handR=(-.380, .300, -.500), blade=norm([-.70, .10, -.62]), elbowR=(-.6, .9, .1), handL=(.360, .300, -.510), elbowL=(.6, .9, .1)), upright=lean((7, 0, 0), (12, 0, 0), norm([.70, .10, -.62])))
# 横歩き: 刃の先を相手へ向けたまま、腰から下だけが滑るように動く
GUARD = MANNER.but(crouch=.052, sway=.5, hold=dict(MANNER.hold, handR=(-.270, -.160, -.500), blade=norm([.06, -.90, -.36]), handL=(.280, -.130, -.520)), upright=tuple(norm([-.04, -.86, -.40])))
NAMES = ["idle", "walk_f", "run_f", "strafe_l", "strafe_r", "stagger", "crit_victim_front", "death", "intro", *ATTACKS]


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
    """上体を前へ倒し、刃を後ろへ流したまま走る。"""
    c = shared.gait(RUN, L, v, "run_f", run=True, lean=14, swing=(.04, .035))
    c.ch["turnR"], c.ch["turnL"] = [(0, (-30,))], [(0, (30,))]
    return c


def strafe(L, v, name, side):
    """横歩き。裾の中で足だけが運ばれ、上体は相手から外れない。腰を進む向きへ大きく回す (脚を真横へ開くと、脇の裾を突き抜ける)。"""
    c = shared.gait(GUARD, L, v, name, heading=90 * side, hip_yaw=66 * side, swing=(.008, .006))
    c.wind = c.wind * .35
    return c


def build(only=None):
    import izel_rites as rites
    m, tm = MANNER, times("izel")
    n, v = (lambda k: tm["clips"][k]["length"]), (lambda k: tm["clips"][k]["speed"])
    moves = Moves(m, tm)
    make = {"idle": lambda: idle(n("idle")), "walk_f": lambda: walk(n("walk_f"), v("walk_f")), "run_f": lambda: run(n("run_f"), v("run_f")),
            "strafe_l": lambda: strafe(n("strafe_l"), v("strafe_l"), "strafe_l", 1), "strafe_r": lambda: strafe(n("strafe_r"), v("strafe_r"), "strafe_r", -1),
            **{k: (lambda k=k: getattr(rites, k)(m, n(k))) for k in ("stagger", "crit_victim_front", "death", "intro")},
            **{k: getattr(moves, k) for k in ATTACKS}}
    return [tidy(make[k]()) for k in NAMES if only is None or k in only]
