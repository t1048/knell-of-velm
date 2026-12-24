"""潮起きの兵のクリップ。今は形を確かめるための待機と盾の構えだけ (移動・被弾・技は CHR-8)。
癖 MANNER は、この後の全クリップで使う。腕の値は、水平の胸の座標 (kov/shared.py の先頭)。
"""
import sys
import numpy as np
from kov import shared, shared_hits
from kov.clips import times
from kov.mathx import norm
from kov.rig import Rig
from risen_soldier_model import BUILD, SWORD_TIP

# 背筋を伸ばして立つ番兵。剣は右肩の前に立て、盾は体の左前に立てる。塩の重さで、わずかに左へ傾く
MANNER = shared.Manner(Rig(BUILD), hunch=6, crouch=.030, skew=.30, head=(5, 0, 5), step=(-.125, .095), width=.125, toes=(8, -26), hang=(0, 0), loose=.12, drag=(.25, 0),
                       hold=dict(handR=(-.290, -.235, -.395), blade=norm([-.14, -.24, 1]), elbowR=(-.45, .8, -.7), handL=(.030, -.335, -.400), shield=(.26, -1, .02), elbowL=(1, .10, -.5)),
                       upright=(0, .12, 1), tip=SWORD_TIP, sway=.95, breath=1.2, weight=1.2)
# 盾の構え: 盾の陰へ胴を入れ、剣を引いて前へ向ける
GUARD = MANNER.but(hunch=17, upright=(0, .38, 1), crouch=.085, head=(9, 0, 2), step=(-.200, .135), width=.140,
                   hold=dict(handR=(-.335, -.060, -.365), blade=norm([.14, -1, .20]), elbowR=(-.5, 1, -.5), handL=(-.070, -.350, -.250), shield=(.07, -1, .03), elbowL=(1, -.05, -.45)))
PROBE = ["stagger"]                     # 盾が下がった姿を見るためだけのクリップ (共通の動きそのまま)。glb には入れない
NAMES = ["idle", "guard_idle"] + (PROBE if {"--no-glb", "--look"} & set(sys.argv) else [])


def build(only=None):
    tm = times("risen_soldier")["clips"]
    n = lambda name, default: tm.get(name, {}).get("length", default)
    make = {"idle": lambda: shared.idle(MANNER, n("idle", 2.8)),
            "guard_idle": lambda: shared.idle(GUARD.but(sway=.6, breath=1.0), n("guard_idle", 2.0), "guard_idle"),
            "stagger": lambda: shared_hits.stagger(MANNER, n("stagger", 2.6))}
    return [make[k]() for k in (only or NAMES)]
