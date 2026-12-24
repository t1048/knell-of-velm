"""岸守のエダの確認用の待機。座ったまま、網の目を 1 つ結んで引き締める。話す・働くクリップは CHR-12 が足す。
手は世界の値で書き、to_chest で胸の値へ直す (体が息で動いても、手もとは網から離れない)。"""
import numpy as np
from kov.anim import Clip, cyclic
from kov.mathx import norm
from kov.posed import to_chest
from kov.pose import DEFAULTS, Solver
from kov.rig import Rig
from eda_model import BUILD, HANDS, STANCE

NAMES = ["idle"]


def seated(name, L, body, hands, loop=True, rate=30):
    """座った構えに、体の動き body と世界の手 hands (どれも 時刻の配列 -> 値 の関数) を重ねたクリップ。"""
    s = Solver(Rig(BUILD))
    t = np.linspace(0, L, int(L * rate) + 1)
    val = {k: np.tile(np.asarray(v, float), (len(t), 1)) for k, v in {**DEFAULTS, **STANCE}.items()}
    val.update({k: np.asarray(f(t), float) for k, f in body.items()})
    w = {k: hands[k](t) if k in hands else np.tile(np.asarray(v, float), (len(t), 1)) for k, v in HANDS.items()}
    out = [to_chest(s, {k: v[i] for k, v in val.items()}, {k: v[i] for k, v in w.items()}) for i in range(len(t))]
    return Clip(name, L, {k: list(zip(t, [o[k] for o in out])) for k in out[0]}, loop=loop, wind=(0, 0, 0))


def idle(L):
    w = 2 * np.pi / L
    wave = lambda key, a, lag=0., k=1: (lambda t: np.asarray(STANCE[key], float) + np.outer(np.sin(k * w * t - lag), a))
    add = lambda key, ks: (lambda t: np.asarray(HANDS[key], float) + cyclic(L, ks)(t))
    # 右手: 網針を目の下からくぐらせ (0.5〜1.2)、右上へ引いて締め (1.5〜2.1)、戻る。左手は、締める時だけ少し引かれる
    R = [(0, (0, 0, 0)), (.55, (.030, .012, -.030)), (1.05, (.062, -.004, -.004)), (1.35, (.048, -.012, .030)), (1.95, (-.050, -.018, .052)), (2.35, (-.056, -.014, .050)), (3.1, (-.012, .002, .010))]
    H = [(0, (0, 0, 0)), (1.05, (.004, .004, -.006)), (1.95, (.014, .004, -.004)), (2.35, (.016, .004, -.004)), (3.0, (0, 0, 0))]
    turn = [(0, (0, 0, 0)), (.55, (.10, .10, -.42)), (1.05, (.05, -.05, -.10)), (1.95, (-.25, -.05, .35)), (2.35, (-.25, -.05, .35)), (3.1, (0, 0, 0))]
    return seated("idle", L, dict(
        hips_rot=wave("hips_rot", (.5, .3, .3), .3), spine=wave("spine", (-1.5, .5, .4), .1),        # 息: 背がゆっくりふくらむ
        head=lambda t: np.asarray(STANCE["head"], float) + cyclic(L, [(0, (0, 0, 0)), (1.05, (2.0, 2, 0)), (2.1, (-2.5, -4, 2)), (3.2, (0, -1, .5))])(t),
        shrugR=lambda t: np.outer(np.sin(w * t - .3), (1.6, 0)), shrugL=lambda t: np.outer(np.sin(w * t - .4), (1.6, 0))),
        dict(handR=add("handR", R), handL=add("handL", H), blade=add("blade", turn)))


def build(only=None):
    return [idle(4.0)]
