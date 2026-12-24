"""無名の巡礼の確認用の待機。話す・座って眠る (rest) クリップは CHR-12 が足す。

しゃんと立ち、遠くを見る。頭だけがゆっくり動き、荷の重さを一度だけ背負い直す。
**息をしない**: 胸 (spine の前傾) と肩 (shrug) は、息の周期では動かさない。エダとトルクは動かす。違いはそこだけに置く。"""
import numpy as np
from kov.anim import Clip, cyclic
from kov.mathx import norm
from kov.pose import DEFAULTS, Solver
from kov.posed import to_chest
from kov.rig import Rig
from pilgrim_model import BUILD, SCALE, STAFF_LOW

NAMES = ["idle"]
STAFF_AT = (-.272, -.154)                       # 杖を突く所 (体の中心から見た x, y)
STANCE = dict(hips=(0, .004, -.010), hips_rot=(2.0, 0, 0), spine=(3.0, 0, 0), head=(-3, 0, 0), footL=(.074, -.105, 0), footR=(-.076, -.070, 0), footL_rot=(0, 9, 0), footR_rot=(0, -11, 0),
              kneeL=(.08, -1, 0), kneeR=(-.08, -1, 0))
# 右手は杖、左手は肩の紐の前 (袖に隠れて、体の前に下がる)
HANDS = dict(handR=(*STAFF_AT, -STAFF_LOW * SCALE * .998), blade=(0, 0, 1), elbowR=(-.6, .5, -1), handL=(.154, -.128, .719), shield=(.75, -.60, .10), elbowL=(.7, .6, -.8))


def standing(name, L, body, hands, loop=True, rate=30):
    """立った構えに、体の動き body と世界の手 hands を重ねたクリップ。杖は床に突いたまま動かない。"""
    s = Solver(Rig(BUILD).scale(SCALE))
    t = np.linspace(0, L, int(L * rate) + 1)
    tile = lambda v: np.tile(np.asarray(v, float), (len(t), 1))
    val = {**{k: tile(v) for k, v in {**DEFAULTS, **STANCE}.items()}, **{k: np.asarray(f(t), float) for k, f in body.items()}}
    w = {k: hands[k](t) if k in hands else tile(v) for k, v in HANDS.items()}
    out = [to_chest(s, {k: v[i] for k, v in val.items()}, {k: v[i] for k, v in w.items()}) for i in range(len(t))]
    return Clip(name, L, {k: list(zip(t, [o[k] for o in out])) for k in out[0]}, loop=loop, wind=(0, 0, 0))


def idle(L):
    add = lambda key, ks, base: (lambda t: np.asarray(base[key], float) + cyclic(L, ks)(t))
    # 遠くを、左から右へゆっくり見渡す。2.6〜3.1 秒に、荷を軽く背負い直す (膝がわずかに沈んで戻る)
    look = [(0, (0, 0, 0)), (.9, (-1, 9, 1)), (1.6, (-1, 9, 1)), (2.5, (1, -5, -1)), (3.3, (0, -4, 0))]
    hitch = [(0, (0, 0, 0)), (2.45, (0, 0, 0)), (2.70, (0, 0, -.012)), (2.90, (0, -.004, .004)), (3.15, (0, 0, 0))]
    lean = [(0, (0, 0, 0)), (2.45, (0, 0, 0)), (2.70, (2.5, 0, 0)), (2.95, (-1.0, 0, 0)), (3.25, (0, 0, 0))]
    return standing("idle", L, dict(head=add("head", look, STANCE), hips=add("hips", hitch, STANCE), spine=add("spine", lean, STANCE)), {})


def build(only=None):
    return [idle(4.0)]
