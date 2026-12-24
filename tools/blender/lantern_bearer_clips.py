"""灯持ちの動き。今は確認用の待機だけ (移動と技は CHR-15b がこのファイルに足す)。
背は息で動くのに、提灯を掲げた左手だけは、床から見てまったく動かない。揺れるのは提灯のほう。
腕の値は、水平の胸の座標 (kov/shared.py の先頭)。時刻は data/moves/lantern_bearer.json (無い間は moves_fallback.json)。
"""
import numpy as np
from kov import shared
from kov.clips import times
from kov.rig import Rig
from lantern_bearer_model import BUILD, CHAIN, FLAME, LAMP_LOW

MANNER = shared.Manner(Rig(BUILD), hunch=34, crouch=.045, skew=.35, head=(14, 4, 9), step=(-.105, .085), width=.115, toes=(12, -20), hang=(0, 0), loose=.12,
                       hold=dict(handL=(.640, -.170, .050), shield=(0, 0, 1), elbowL=(.25, .75, -.75), handR=(-.225, -.255, -.455), blade=(.25, -1, .10), elbowR=(-1, .5, -.55)),
                       sway=1.4, breath=1.6, weight=.9)
NAMES = ["idle"]
HAND = np.array([.655, -.300, 1.440])                       # 待機で提灯を提げる左手の位置 (体の中心から見て)
HITBOX = {"lantern": ["Lamp_1", CHAIN, CHAIN + FLAME + LAMP_LOW, .13]}   # 提灯 (骨 Lamp_1 の +Y に沿った始め, 終わり, 半径)


def idle(L):
    """塔の鐘を聞こうと首をかしげて待つ。重い息で背が上下し、体は左右へ揺れるが、掲げた手は止まっている。"""
    m, w = MANNER, 2 * np.pi / L

    def wave(key, a1, a2=(0, 0, 0), lag=0.0):
        base = np.asarray(m.stance[key], float)
        return lambda t: base + np.outer(np.sin(w * np.asarray(t) - lag), a1) + np.outer(np.sin(2 * w * np.asarray(t) - 2 * lag + .9), a2)
    return shared.act(m, "idle", L, dict(
        hips=wave("hips", (.012, .004, -.006), (.003, 0, -.002)), hips_rot=wave("hips_rot", (.8, 1.4, .9), (0, .3, 0), .3), spine=wave("spine", (-3.0, -1.0, -1.0), (-1.2, 0, .4), .15),
        head=wave("head", (1.6, 2.4, 1.2), (.4, .8, .6), .95), shrugR=lambda t: np.outer(np.sin(w * t - .25), (3.0, 0)), shrugL=lambda t: np.outer(np.sin(w * t - .4), (1.0, 0)),
        openR=lambda t: .42 + .06 * np.sin(w * np.asarray(t) - 1.1)[:, None],
    ), loop=True, loose=.15, reach=dict(L=([(0, 1), (L, 1)], [(0, HAND)])), wind=(.35, .10, 0))


def build(only=None):
    T = times("lantern_bearer")["clips"]
    make = {"idle": lambda: idle(T["idle"]["length"])}
    return [make[n]() for n in NAMES if not only or n in only]
