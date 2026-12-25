"""鐘割りのクリップ 11。待機と移動、共通の動きの癖 (MANNER) をここに書く。技 4 つは bell_breaker_attacks.py、ひるみ・崩れ・致命・死亡は bell_breaker_hits.py。
時刻は data/moves/bell_breaker.json から読む。

構え: 大槌の頭を右前の床に立て、石突きの上に左の手のひらを重ね、そこへ額を寄せて休む。手と槌は床に留まったまま、体だけが息で上下する。
両手で握るときは poleL の割合を 1 にする (左手は GRIP2 の所へ付く)。
"""
import numpy as np
import bell_breaker_hits as hits
from kov import shared
from kov.clips import times
from kov.mathx import norm, UP
from kov.polearm import ray
from kov.rig import Rig
from bell_breaker_attacks import HITBOX, NAMES as ATTACKS, Moves  # noqa: F401  (HITBOX は check_actor.py が読む)
from bell_breaker_hold import GRIP2, LEFT_AT, RIGHT, SHAFT, quake, steady
from bell_breaker_model import BUILD, MAUL_BUTT, MAUL_TIP

MANNER = shared.Manner(Rig(BUILD), hunch=31, crouch=.070, skew=.10, head=(24, -12, -5), step=(-.075, .110), width=.245, toes=(18, -24), hang=(0, 0), loose=0,
                       hold=dict(handR=(-.4, -.5, -.3), blade=-SHAFT, elbowR=(-1.3, -1, 2), handL=(-.3, -.5, .1), shield=(.35, 0, 1), elbowL=(1.5, -1, .1)),
                       pole=GRIP2, tip=MAUL_TIP - .06, butt=-MAUL_BUTT, sway=.55, breath=1.9, weight=1.9)
MANNER.stance["poleL"] = (0, GRIP2)
MANNER.stance["turnR"] = (52,)                  # 親指が槌の頭を向く握りなので、手を柄のまわりに回して手首を楽にする
MANNER.stance["roll"] = (90,)                   # 槌の頭の長い向きを、体の左右へ
# 歩くときの癖: 槌を両手で、体の右の後ろへ低く提げる (待機と同じ向きの手首のまま。右前へ提げると、手が裏返った)。背の鐘が重く、1 歩ごとに肩が左右へ大きく揺れる
CARRY = MANNER.but(sway=2.2)
CARRY.stance["poleL"] = (1, GRIP2)
NAMES = ["idle", "walk_f", "run_f", "hit_light", "stagger", "crit_victim_front", "death", *ATTACKS]


def idle(m, L):
    w, k = 2 * np.pi / L, m.k
    s = m.stance

    def wave(key, a1, a2=(0, 0, 0), lag=0.0):
        base = np.asarray(s[key], float)
        return lambda t: base + np.outer(np.sin(w * np.asarray(t) - lag), a1) + np.outer(np.sin(2 * w * np.asarray(t) - 2 * lag + .9), a2)
    yaw = lambda t: np.radians(s["hips_rot"][1] + s["spine"][1] + .5 * np.sin(w * np.asarray(t) - .3))

    def fixed(v):
        """体のねじれを引いて、世界で動かない向きにする。"""
        def f(t):
            a = yaw(t)
            return np.stack([v[0] * np.cos(a) + v[1] * np.sin(a), -v[0] * np.sin(a) + v[1] * np.cos(a), 0 * a + v[2]], 1)
        return f
    return shared.act(m, "idle", L, dict(
        hips=wave("hips", (.005 * k, .004 * k, -.013 * k), (0, 0, -.003 * k)), hips_rot=wave("hips_rot", (.8, .5, .4), lag=.3),
        spine=wave("spine", (-5.6, 0, -.6), (-1.4, 0, 0), .15), head=wave("head", (4.2, 1.0, .8), (1.2, 0, 0), .8),
        shrugR=lambda t: np.outer(np.sin(w * t - .25), (6.5, 0)), shrugL=lambda t: np.outer(np.sin(w * t - .4), (6.5, 0)),
        openL=lambda t: np.outer(np.ones_like(t), (.36,)),
    ), dict(blade=fixed(-SHAFT)), loop=True, reach={"R": ([(0, 1)], [(0, RIGHT)]), "L": ([(0, 1)], [(0, LEFT_AT)])})


def carried(L, speed, name, bell, late, right=None, **kw):
    """歩き・走り。背の鐘は、足が着くたびに late 秒遅れて前へのめり (bell[0] 度)、左右へは 1 周で 1 往復する (bell[1] 度)。"""
    clip = steady(CARRY, shared.gait(CARRY, L, speed, name, **kw), 0, right)
    w = 2 * np.pi / L
    return quake(clip, lambda t: (bell[0] * np.cos(2 * w * (t - late)), bell[1] * np.sin(w * (t - late))))


def build(only=None):
    m, tm = MANNER, times("bell_breaker")
    n, v = (lambda name: tm["clips"][name]["length"]), (lambda name: tm["clips"][name]["speed"])
    moves = Moves(m, tm)
    make = {
        "idle": lambda: idle(m, n("idle")),
        "walk_f": lambda: carried(n("walk_f"), v("walk_f"), "walk_f", (3.4, 2.6), .15, (-120, 0), lean=4, swing=(.03, 0),
                                  arms=dict(handR=(-.44, -.58, -.70), blade=ray(-138, -32), elbowR=(-1, .5, -.4), elbowL=(1, .4, -.5))),
        # 走ると槌を右の後ろへ引きずるように下げ、鐘に押されて前へのめる
        "run_f": lambda: carried(n("run_f"), v("run_f"), "run_f", (4.5, 2.4), .11, run=True, lean=14, swing=(.05, 0),
                                 arms=dict(handR=(-.48, -.46, -.55), blade=norm([-.50, .86, -.12]), elbowR=(-1, .3, .1), elbowL=(.8, .2, -.8))),
        "hit_light": lambda: hits.hit_light(m, n("hit_light")),
        "stagger": lambda: hits.stagger(m, n("stagger")),
        "crit_victim_front": lambda: hits.crit_victim(m, n("crit_victim_front")),
        "death": lambda: hits.death(m, n("death")),
        **{k: getattr(moves, k) for k in ATTACKS}}
    return [make[k]() for k in NAMES if only is None or k in only]
