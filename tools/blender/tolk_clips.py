"""鋳掛けのトルクの確認用の待機と、前掛けを確かめる槌の振り下ろし (swing。下見だけで、glb には入れない)。話す・働くクリップは CHR-12 が足す。
腕は「水平の胸の座標」で書き (kov/shared.py)、槌と金床が触れる所だけ reach で世界の位置に留める。"""
import sys
import numpy as np
from kov import shared
from kov.mathx import norm
from kov.rig import Rig
from tolk_model import ANVIL, BUILD

# 金床へ少しかがみ、足を開いて立つ。重い体なので揺れは小さく、息は深い
MANNER = shared.Manner(Rig(BUILD), hunch=19, crouch=.055, skew=.25, head=(17, 1, 2), step=(-.150, .110), width=.165, toes=(16, -26), hang=(0, 0), loose=.10,
                       hold=dict(handR=(-.185, -.420, -.330), blade=norm([.72, -.62, .10]), edge=norm([0, -1, -.75]), elbowR=(-.9, .45, -.45), handL=(.225, -.440, -.345), shield=(.2, .3, 1), elbowL=(1, .35, -.45)),
                       upright=tuple(norm([-.92, -.24, -.06])), slack=1.0,
                       tip=.30, sway=.7, breath=1.7, weight=1.3)
NAMES = ["idle"] + (["swing"] if "--look" in sys.argv or "--no-glb" in sys.argv else [])


def swing(L):
    """槌を肩の上から金床へ振り下ろす (前掛けと袖の確かめ用)。"""
    m = MANNER
    k = lambda *ks: [(a, None if v is None else v) for a, v in ks]
    return shared.act(m, "swing", L, dict(
        hips=k((.35, m.off("hips", 0, .03, .01)), (.60, m.off("hips", 0, -.03, -.07)), (.8, m.off("hips", 0, -.03, -.06)), (L, None)),
        hips_rot=k((.35, m.off("hips_rot", -4, -12, 0)), (.60, m.off("hips_rot", 14, 6, 0)), (.8, m.off("hips_rot", 12, 5, 0)), (L, None)),
        spine=k((.35, m.off("spine", -14, -14, -4)), (.60, m.off("spine", 18, 8, 3)), (.8, m.off("spine", 14, 6, 2)), (L, None))),
        dict(handR=k((0, None), (.35, (-.330, .02, .22)), (.60, (-.130, -.46, -.42)), (.8, (-.130, -.45, -.38)), (L, None)), blade=k((0, None), (.35, norm([.1, .45, 1])), (.60, norm([.75, -.62, 0])), (.8, norm([.75, -.62, 0])), (L, None)), elbowR=k((0, None), (.35, (-1, .2, -.3)), (.6, None), (L, None)), edge=[(0, norm([0, -1, -.75])), (.35, (0, -1, .1)), (.55, (0, -.1, -1)), (L, norm([0, -1, -.75]))]),
        reach=dict(R=([(0, 0), (.48, 0), (.60, 1), (.80, 1), (1.1, 0), (L, 0)], [(0, (-.150, -.500, ANVIL[2] + .097))])))


def build(only=None):
    make = dict(idle=lambda: shared.idle(MANNER, 4.0), swing=lambda: swing(1.4))
    return [make[n]() for n in (only or NAMES)]
