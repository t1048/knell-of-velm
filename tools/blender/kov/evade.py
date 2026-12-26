"""ひるみから跳びのく動き (evade_b) の共通の部品。使うのは risen_folk_clips.py・salt_lancer_clips.py・lantern_bearer_clips.py。

ゲームは hit_light の HIT 秒からこのクリップへ移り、GO〜STOP 秒に体を等速で後ろへ運ぶ (クリップの根元はその場)。
足は、着地する所も含めて世界の位置で書く (root = GO〜STOP の移動)。先に着く足は STOP より後のコマ (LAND) で床に着けるので、移動の進み方が違っても、着いた後は滑らない。
"""
import numpy as np

from .mathx import smoothstep

HIT, GO, STOP, LAND, SECOND = .20, .08, .38, 12 / 30, 14 / 30      # ひるみから移る秒 / 体が動き始める・止まる / 1 歩目・2 歩目が着く秒 (30 fps のコマに載せる)


def back(dist):
    """後ろへ dist m。strike・_go の lunge に渡す形。"""
    return [GO, STOP, -dist]


def from_hit(clip, hit, until=.07):
    """clip の始まりを、ひるみ hit の HIT 秒の姿勢にして、until 秒までに clip の動きへ移す。布も、ひるみの流れを引き継ぐ。"""
    L = clip.length
    t = np.linspace(0, L, int(round(L * 120)) + 1)
    w = smoothstep(0, until, t)[:, None]
    a, b = hit.sample([HIT]), clip.sample(t)
    for k in (set(hit.ch) | set(clip.ch)) - {"root"}:
        clip.ch[k] = list(zip(t, a[k] * (1 - w) + b[k] * w))
    clip.lead = (hit, HIT)
    return clip
