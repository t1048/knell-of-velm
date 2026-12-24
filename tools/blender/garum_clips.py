"""渡し守ガルムのクリップ 16。待機と、共通の動きの癖 (MANNER) をここに書く。技 7 つは garum_attacks.py、登場と撃破は garum_rites.py。
時刻は data/moves/garum.json から読む。

大櫂は両手で持つ。左手は Manner.pole が、右手の握りから柄に沿った所へ自動で付ける (kov/pose.py の poleL)。
左手を離すときは poleL の割合を 0 へ、手のひらを開くときは openL を 1 へ動かす。
"""
import numpy as np
from kov import shared, shared_hits
from kov.clips import times
from kov.mathx import norm, pchip
from kov.rig import Rig
from garum_attacks import HITBOX, Moves, NAMES as ATTACKS  # noqa: F401  (HITBOX は check_actor.py が読む)
from garum_model import BUILD, OAR_BUTT, OAR_TIP

# 舳先の重さで背が丸い。大櫂は、水かきを右上へ斜めに構える
GRIP2 = -.64
MANNER = shared.Manner(Rig(BUILD), hunch=31, crouch=.045, skew=.25, head=(17, -2, 3), step=(-.170, .135), width=.200, toes=(14, -26), hang=(0, 0), loose=.12,
                       hold=dict(handR=(-.40, -.52, -.22), blade=norm([-.74, -.08, .66]), elbowR=(-.7, .4, -.9), handL=(.08, -.58, -.62), shield=(.3, -.5, -.8), elbowL=(.8, .5, -.5)),
                       pole=GRIP2, tip=OAR_TIP, butt=-OAR_BUTT, sway=1.5, breath=2.0, weight=1.7)
MOVES = ["walk_f", "run_f", "strafe_l", "strafe_r"]
NAMES = ["idle", *MOVES, "stagger", "crit_victim_front", "death", "intro", *ATTACKS]


def idle(L):
    """重い息を 2 回。1 回目の終わりに、左手が櫂を離れて手のひらを出しかけ (舟賃)、途中で止まり、握って、櫂へ戻る。"""
    m, k = MANNER, MANNER.k
    s = m.stance
    w = 2 * np.pi / L
    u = L / 5.6
    T = lambda *ks: ([a * u for a, _ in ks], [b for _, b in ks])
    out = T((0, 0), (1.35, 0), (2.45, 1), (3.05, 1), (3.35, .92), (4.55, 0), (5.6, 0))         # 手を差し出している度合い
    sigh = T((0, 0), (2.9, 0), (3.6, 1), (4.3, .75), (5.4, 0), (5.6, 0))                        # やめて、うなだれる
    o = lambda t: pchip(*out, t)
    g = lambda t: pchip(*sigh, t)

    def wave(key, breath, slow=(0, 0, 0), reach=(0, 0, 0), low=(0, 0, 0), lag=0.0):
        base = np.asarray(s[key], float)
        return lambda t: base + np.outer(np.sin(2 * w * t - lag), breath) + np.outer(np.sin(w * t - lag), slow) + np.outer(o(t), reach) + np.outer(g(t), low)
    keys = lambda *ks: [(a * u, v) for a, v in ks]
    palm = (.40, -.78, -.36)
    return shared.act(m, "idle", L, dict(
        hips=wave("hips", (0, 0, -.009 * k), (.012 * k, 0, 0), (.012, -.020, -.008), (0, .012, -.020)),
        hips_rot=wave("hips_rot", (.8, 0, 0), (0, .8, .8), (1.5, -4, 1), (1, 1, 0), .3),
        spine=wave("spine", (-3.4, 0, 0), (0, -.6, -.9), (2, -7, 2), (4.5, 2, 0), .1),
        head=wave("head", (2.4, 0, 0), (0, 1.2, .5), (3, 5, 3), (13, -2, 2), .8),
        shrugR=lambda t: np.outer(np.sin(2 * w * t - .2), (3.6, 0)) + np.outer(g(t), (-3, 0)), shrugL=lambda t: np.outer(np.sin(2 * w * t - .35), (3.6, 0)) + np.outer(o(t), (0, 6)) + np.outer(g(t), (-4, 0)),
        poleL=keys((0, (1, GRIP2)), (1.25, (1, GRIP2)), (1.85, (0, GRIP2)), (3.75, (0, GRIP2)), (4.55, (1, GRIP2)), (5.6, (1, GRIP2))),
        openL=keys((0, (0,)), (1.15, (0,)), (1.45, (.42,)), (1.85, (.40,)), (2.55, (.88,)), (2.98, (.84,)), (3.40, (.10,)), (3.70, (.14,)), (4.15, (.46,)), (4.40, (.34,)), (4.62, (0,)), (5.6, (0,))),
    ), dict(
        handR=keys((0, m.hold["handR"]), (1.3, m.hold["handR"]), (2.4, (-.42, -.50, -.27)), (3.6, (-.42, -.49, -.30)), (4.7, m.hold["handR"]), (5.6, m.hold["handR"])),
        blade=keys((0, m.hold["blade"]), (1.3, m.hold["blade"]), (2.4, norm([-.76, -.04, .57])), (3.6, norm([-.76, -.03, .54])), (4.8, m.hold["blade"]), (5.6, m.hold["blade"])),
        handL=keys((0, m.hold["handL"]), (1.5, m.hold["handL"]), (2.45, palm), (3.0, palm), (3.4, (.36, -.66, -.44)), (4.3, m.hold["handL"]), (5.6, m.hold["handL"])),
        shield=keys((0, (.6, -.6, -.5)), (1.4, (.6, -.6, -.5)), (2.3, (.10, .20, -1)), (3.4, (.15, .10, -1)), (4.3, (.6, -.6, -.5)), (5.6, (.6, -.6, -.5))),
        elbowL=keys((0, m.hold["elbowL"]), (1.4, m.hold["elbowL"]), (2.4, (.7, .5, -.9)), (3.4, (.7, .5, -.9)), (4.4, m.hold["elbowL"]), (5.6, m.hold["elbowL"])),
    ), loop=True, events={"offer": [round(2.45 * u, 3), round(3.05 * u, 3)]})


def build(only=None):
    import garum_rites as rites
    m, tm = MANNER, times("garum")
    n, v = (lambda name: tm["clips"][name]["length"]), (lambda name: tm["clips"][name]["speed"])
    moves = Moves(m, tm)
    make = {
        "idle": lambda: idle(n("idle")),
        # 1 歩ごとに舳先の重さが乗り、腰が落ちる。櫂は体に付いて揺れる
        "walk_f": lambda: shared.gait(m, n("walk_f"), v("walk_f"), swing=(.03, 0)),
        # 走ると櫂を右の腰の後ろへ引きずるように下げ、前へのめる
        "run_f": lambda: shared.gait(m, n("run_f"), v("run_f"), "run_f", run=True, lean=16, swing=(.05, 0), arms=dict(handR=(-.42, -.35, -.35), blade=norm([-.42, .90, -.06]), elbowR=(-1, .2, .4))),
        "strafe_l": lambda: shared.gait(m, n("strafe_l"), v("strafe_l"), "strafe_l", heading=90, hip_yaw=34, swing=(.02, 0)),
        "strafe_r": lambda: shared.gait(m, n("strafe_r"), v("strafe_r"), "strafe_r", heading=-90, hip_yaw=-34, swing=(.02, 0)),
        "stagger": lambda: shared_hits.stagger(m, n("stagger")),
        "crit_victim_front": lambda: shared_hits.crit_victim(m, n("crit_victim_front")),
        "death": lambda: rites.death(m, n("death")),
        "intro": lambda: rites.intro(m, n("intro")),
        **{k: getattr(moves, k) for k in ATTACKS}}
    return [make[k]() for k in NAMES if only is None or k in only]
