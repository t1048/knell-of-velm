"""鐘割りの構えと待機。ほかのクリップ 10 は CHR-18b。時刻は data/moves/bell_breaker.json から読む (できるまでは moves_fallback.json)。

構え: 大槌の頭を右前の床に立て、石突きの上に左の手のひらを重ね、そこへ額を寄せて休む。手と槌は床に留まったまま、体だけが息で上下する。
両手で握るときは poleL の割合を 1 にする (左手は GRIP2 の所へ付く)。技の構えの値は SWING。
"""
import numpy as np
from kov import shared
from kov.clips import times
from kov.mathx import norm, UP
from kov.rig import Rig
from bell_breaker_model import BUILD, MAUL_BUTT, MAUL_TIP

GRIP2 = -.40                                    # 両手で振るとき、左手が握る所 (右手の握りから。負 = 石突きの側)
FOOT = np.array([-.55, -.82, .035])               # 槌の頭の底の中心 (体の中心から)。柄が傾くので、角が床に着く分だけ浮かせる
SHAFT = norm([.20, -.05, 1])                     # 床から石突きへの向き
RIGHT = FOOT + SHAFT * MAUL_TIP                 # 右手の握りの中心
PALM = FOOT + SHAFT * (MAUL_TIP - MAUL_BUTT)    # 石突きの上
LEFT_AT = PALM + np.array([.02, -.005, .030])   # 左手の握りの中心 (手のひらが石突きに載る)

MANNER = shared.Manner(Rig(BUILD), hunch=31, crouch=.070, skew=.10, head=(24, -12, -5), step=(-.075, .110), width=.245, toes=(18, -24), hang=(0, 0), loose=0,
                       hold=dict(handR=(-.4, -.5, -.3), blade=-SHAFT, elbowR=(-1.3, -1, 2), handL=(-.3, -.5, .1), shield=(.35, 0, 1), elbowL=(1.5, -1, .1)),
                       pole=GRIP2, tip=MAUL_TIP - .06, butt=-MAUL_BUTT, sway=.55, breath=1.9, weight=1.9)
MANNER.stance["poleL"] = (0, GRIP2)
MANNER.stance["turnR"] = (52,)                  # 親指が槌の頭を向く握りなので、手を柄のまわりに回して手首を楽にする
MANNER.stance["roll"] = (90,)                   # 槌の頭の長い向きを、体の左右へ
SWING = dict(handR=(-.34, -.56, -.30), blade=norm([-.45, -.25, .85]), elbowR=(-.8, .5, -.7), elbowL=(.8, .4, -.5))
NAMES = ["idle"]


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


def build(only=None):
    m, tm = MANNER, times("bell_breaker")
    make = {"idle": lambda: idle(m, tm["clips"]["idle"]["length"])}
    return [make[k]() for k in NAMES if only is None or k in only]
