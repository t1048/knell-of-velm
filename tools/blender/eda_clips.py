"""岸守のエダの動き。座ったまま網を編み続ける (idle)、編みながら話す (talk)。
手は世界の値で書き、to_chest で胸の値へ直す (体が息で動いても、手もとは網から離れない)。
長さは data/moves/eda.json。両方とも同じ構えのまわりだけを動くので、どの瞬間からでも切り替えられる。"""
import numpy as np
from kov.anim import Clip, cyclic
from kov.clips import times
from kov.posed import to_chest
from kov.pose import DEFAULTS, Solver
from kov.rig import Rig
from eda_model import BUILD, HANDS, STANCE

NAMES = ["idle", "talk"]


def seated(name, L, body, hands, loop=True, rate=30):
    """座った構えに、体の動き body と世界の手 hands (どれも 時刻の配列 -> 値 の関数) を重ねたクリップ。"""
    s = Solver(Rig(BUILD))
    t = np.linspace(0, L, int(L * rate) + 1)
    val = {k: np.tile(np.asarray(v, float), (len(t), 1)) for k, v in {**DEFAULTS, **STANCE}.items()}
    val.update({k: np.asarray(f(t), float) for k, f in body.items()})
    w = {k: hands[k](t) if k in hands else np.tile(np.asarray(v, float), (len(t), 1)) for k, v in HANDS.items()}
    out = [to_chest(s, {k: v[i] for k, v in val.items()}, {k: v[i] for k, v in w.items()}) for i in range(len(t))]
    return Clip(name, L, {k: list(zip(t, [o[k] for o in out])) for k in out[0]}, loop=loop, wind=(0, 0, 0))


# 網の 1 目: 針を目の下からくぐらせ、右上へ引いて締め、戻る。(時の割合, 右手, 左手, 針の向き)。左手は、締める時だけ少し引かれる
STITCH = [(0, (0, 0, 0), (0, 0, 0), (0, 0, 0)), (.14, (.030, .012, -.030), (.001, .001, -.002), (.10, .10, -.42)), (.28, (.062, -.004, -.004), (.004, .004, -.006), (.05, -.05, -.10)), (.37, (.048, -.012, .030), (.006, .004, -.006), (-.05, -.05, .12)),
          (.53, (-.050, -.018, .052), (.014, .004, -.004), (-.25, -.05, .35)), (.64, (-.056, -.014, .050), (.016, .004, -.004), (-.25, -.05, .35)), (.86, (-.012, .002, .010), (.003, .001, -.001), (-.04, 0, .05))]


def stitch(t0, T, k=1.0, pull=(0, 0, 0)):
    """t0 秒から T 秒かけて編む 1 目。k は動きの大きさ、pull は締めるときに右手へ足す量。"""
    out = []
    for u, r, h, d in STITCH:
        tug = np.asarray(pull) * (1.0 if .5 < u < .7 else 0)
        out.append((t0 + u * T, np.asarray(r) * k + tug, np.asarray(h) * k, np.asarray(d) * k))
    return out


def sew(L, keys):
    f = lambda j, key: (lambda t: np.asarray(HANDS[key], float) + cyclic(L, [(k[0], k[j]) for k in keys])(t))
    return dict(handR=f(1, "handR"), handL=f(2, "handL"), blade=f(3, "blade"))


def body(L, head, spine, breaths=1):
    """息 (背と肩がゆっくりふくらむ) に、頭と背のキー (構えからのずれ) を足す。"""
    w = 2 * np.pi * breaths / L
    base = lambda k: np.asarray(STANCE[k], float)
    return dict(hips_rot=lambda t: base("hips_rot") + np.outer(np.sin(w * t - .3), (.5, .3, .3)),
                spine=lambda t: base("spine") + np.outer(np.sin(w * t - .1), (-1.5, .5, .4)) + cyclic(L, spine)(t), head=lambda t: base("head") + cyclic(L, head)(t),
                shrugR=lambda t: np.outer(np.sin(w * t - .3), (1.6, 0)), shrugL=lambda t: np.outer(np.sin(w * t - .4), (1.6, 0)))


def idle(L):
    """1 目目は手早く、2 目目はゆっくり、高く引いて締め具合を見る。同じ手が 2 回続かないので、繰り返しが目立たない。"""
    keys = stitch(0, .44 * L, .85) + stitch(.44 * L, .56 * L, 1.0, (-.022, -.006, .026))
    head = [(0, (0, 0, 0)), (.5, (2.5, 2, 0)), (.95, (-1, -2, 1)), (1.6, (1, 0, 0)), (2.3, (4, 3, -1)), (2.95, (-6, -7, 3)), (3.25, (-6, -7, 3)), (3.7, (-1, -1, .5))]
    return seated("idle", L, body(L, head, [(0, (0, 0, 0)), (2.3, (1.0, 0, 0)), (3.0, (-2.0, -1.5, 0)), (3.6, (0, 0, 0))]), sew(L, keys))


def talk(L):
    """相手を見上げ、言葉の切れ目でうなずく。手は編み続ける。1.75〜2.25 秒だけ、針が目に入ったまま止まり、顔が網へ逃げる (言いにくい所)。"""
    a, b = stitch(0, 1.45, .8), stitch(1.45, 1.55, .8)
    at = [1.45, 1.75, 2.25, 2.36, 2.55, 2.66, 2.86]                        # 2 目目は、針をくぐらせた所で止まってから引く
    b = [(t, *k[1:]) for t, k in zip(at, [b[0], b[1], (0, *b[1][1:]), *b[3:]])]
    head = [(0, (-18, -1, 2)), (.22, (-23, -3, 3)), (.46, (-15, -2, 3)), (.72, (-22, -5, 5)), (1.00, (-16, -4, 5)), (1.25, (-20, -2, 2)), (1.50, (-18, 0, 1)), (1.86, (-4, 9, -2)), (2.22, (-3, 10, -2)), (2.55, (-17, 1, 1)), (2.75, (-21, -1, 2))]
    lean = [(0, (-4, 0, 0)), (.30, (-6, -1, 0)), (.75, (-3, -2, 1)), (1.4, (-5, 0, 0)), (1.95, (-1, 1.5, 0)), (2.25, (-1, 1.5, 0)), (2.65, (-5, 0, 0))]
    return seated("talk", L, body(L, head, lean), sew(L, a + b))


def build(only=None):
    T = times("eda")["clips"]
    return [dict(idle=idle, talk=talk)[n](T[n]["length"]) for n in (only or NAMES)]
