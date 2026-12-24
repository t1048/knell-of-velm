"""塩の槍兵のクリップ。今は待機だけ (移動と技は CHR-17)。癖 MANNER をここに書く。
時刻は data/moves/salt_lancer.json (無い間は moves_fallback.json) から読む。腕の値は、水平の胸の座標 (kov/shared.py の先頭)。

槍は両手で持つ。右手が石突きの側、左手が穂の側 (Manner.pole が正)。左手は柄に自動で付く。
"""
from kov import shared
from kov.clips import times
from kov.mathx import norm
from kov.rig import Rig
from salt_lancer_model import BUILD, GRIP2, LANCE_TIP

# 半身に立ち、槍を右の腰から左の頭上へ斜めに構える。正面・横・後ろのどこから見ても、長い斜めの線になる。息は浅く、重心だけがゆっくり流れる (止まって見えると、塩の像と紛れる)
MANNER = shared.Manner(Rig(BUILD), hunch=9, crouch=.053, skew=-.9, head=(5, 6, -4), step=(-.215, .150), width=.120, toes=(4, -42), hang=(0, 0), loose=.10,
                       hold=dict(handR=(-.285, -.270, -.430), blade=norm([.52, -.40, .76]), elbowR=(-.8, .6, -.5), handL=(.10, -.50, -.10), shield=(.3, -.5, -.8), elbowL=(.9, .1, -.6)),
                       pole=GRIP2, tip=LANCE_TIP, sway=1.5, breath=.9, weight=1.0)
NAMES = ["idle"]


def build(only=None):
    tm = times("salt_lancer")
    n = lambda name: tm["clips"][name]["length"]
    make = {"idle": lambda: shared.idle(MANNER, n("idle"))}
    return [make[k]() for k in NAMES if only is None or k in only]
