"""沈王オルドレンの両手剣を動かす道具。技 (oldren_attacks.py) と、崩れ・致命・登場・撃破 (oldren_rites.py) で共用する。

どのクリップも、待機の姿勢 (剣の先を右前の床に付け、右手だけで支える。左の素手は寝かしつける高さ) から始まり、そこへ戻る。
  swing   kov/polearm.py の strike に、手首の選び方 (bell_breaker_hold.py の wrists・forearms) と、待機の手とのつなぎを足したもの
  grip    左手が柄に付いている割合と、指の開き。待機では離れている
  stuck   剣の先を床の 1 点に留めたまま、柄だけを傾ける (崩れ・致命で、剣にすがる)
  ride    体と一緒に運ばれる足 (長い踏み込み・跳び込み・跳び退き)
"""
import numpy as np
from bell_breaker_hold import forearms, planted, wrists
from kov.anim import Clip
from kov.clips import keyed
from kov.mathx import UP, norm
from kov.polearm import feather, go, strike
from oldren_model import GRIP2, SWORD_TIP

HOME = (-14.9, -53.6)                               # 待機の剣の向き (方位, 仰角)
HOME_TIP = np.array([-.758, -1.185, .030])          # 待機の剣先 (体の中心から)
OPEN = .62                                          # 待機の、左手の開き


def swing(m, name, L, body, path, face=None, hands=None, right=(), left=(), ends=(0, -1), dig=0.0, wring=None, **kw):
    """path: 太刀筋 [(秒, 方位, 仰角), ...] (頭の上を越える所で [[...], [...]] と分ける)。先頭と末尾に待機の向きを足す。
    face: 刃の向き [(秒, side の turn, 効き 0..1), ...]。right・left: 手を世界の位置へ留める [(秒, 効き 0..1, 位置), ...]。
    ends: 待機の姿勢である端 (0 = 始め、-1 = 終わり)。dig: 剣先が床の下へ入ってよい深さ (m)。床に刺した剣を持つときだけ。wring: 右の前腕のひねりを収める (下, 上) 度 (wrists)。"""
    if dig:
        stance = m.stance
        m = m.but(tip=m.tip - dig * 1.1)
        m.stance = stance
    body = dict(body)
    for S in "LR":                                          # かかとから着く足は、靴の大きさの分だけ浮かせる (関数で書いた足は、act が直さない)
        way, turn = body.get("foot" + S), body.get(f"foot{S}_rot")
        if callable(way) and turn is not None and not callable(turn):
            pitch = Clip("pitch", L, keyed(m.stance, L, {f"foot{S}_rot": turn}))
            body["foot" + S] = lambda t, way=way, pitch=pitch, S=S: way(t) + np.outer(heel(m, pitch.sample(t)[f"foot{S}_rot"][:, 0]), UP)
    reach = {S: ([(t, w) for t, w, _ in ks], [(t, p) for t, _, p in ks]) for S, ks in (("R", right), ("L", left)) if len(ks)}
    clip = strike(m, name, L, body, path, None, hands, reach=reach, wrists="", ends=(0 in ends, -1 in ends), **kw)
    for S in "RL":
        wrists(m, clip, S, rest=0.0, ends=ends, wring=wring if S == "R" else None)
    after = clip.after

    def finish(rig, Gs, t):
        forearms(rig, Gs, t)
        if after:
            after(rig, Gs, t)
    clip.after = finish
    if face:
        feather(m, clip, np.linspace(0, L, clip.frames), face)
    return clip


def heel(m, pitch):
    """足の傾き (度) から、かかと (−) とつま先 (+) が床へ入らないように足を上げる高さ。"""
    return .175 * m.k * np.sin(np.radians(np.maximum(0, -pitch)))


def grip(L, on, off, back=.40, at=GRIP2, slide=()):
    """左手を、on 秒までに柄へ寄せ、off 秒から離して back 秒かけて待機の高さへ戻す。at は握る所 (右の握りから m)。slide: 途中で握りをすべらせる [(秒, m), ...]。"""
    return dict(poleL=[(0, (0, at)), (max(.02, on - .28), (0, at)), (on, (1, slide[0][1] if slide else at)), *[(t, (1, x)) for t, x in slide], (off, (1, at)), (off + back, (0, at)), (L, (0, at))],
                openL=[(0, (OPEN,)), (on - .06, (.40,)), (on + .03, (0,)), (off, (0,)), (off + back * .45, (.5,)), (L, (OPEN,))])


def let_go(L, off, back=.40, way=(.6, -.6, .3)):
    """左手が柄を離れる間の、手の甲の向き。柄を握った向き (親指が下) から待機の向き (甲が上) へは、外を回して返す。書かないと、途中で前腕が裏返る。"""
    return [(0, None), (.05, None), (.30, way), (off + back * .65, way), (min(L, off + back * 1.05), None), (L, None)]


def stuck(keys, tip):
    """剣の先を床の tip に留めて、柄を傾ける。keys: [(秒, 方位, 仰角[, 先のずれ]), ...]。返り値 (右手を留めるキー, 太刀筋のキー)。"""
    hand, path = planted(keys, np.asarray(tip, float), SWORD_TIP)
    return [(t, 1, p) for t, p in hand], path


def ride(base, L, lunge, keys):
    """体と一緒に運ばれる足の位置。keys: [(秒, 構えの足からのずれ (体の中心から見て)), ...]。進んでいる間は床から浮かせる。"""
    root, _ = go(lunge)
    base = np.asarray(base, float)
    ks = [(0, base), *[(t, base + v) for t, v in keys if t > 0]]
    if ks[-1][0] < L:
        ks.append((L, base))
    c = Clip("feet", L, dict(footL=ks))
    return lambda t: c.sample(t)["footL"] + root(np.asarray(t, float))


def steps(ks):
    """足の置き場所のキー。[(離れる秒, 着く秒, 位置, 高さ), ...] を、浮いて運ばれる足のキーにする。先頭は (0, 0, 始めの位置, 0)。"""
    out, now = [(0, np.asarray(ks[0][2], float))], np.asarray(ks[0][2], float)
    for t0, t1, p, h in ks[1:]:
        p = np.asarray(p, float)
        out += [(t0, now), (t0 + (t1 - t0) * .5, (now + p) / 2 + [0, 0, h]), (t1, p)]
        now = p
    return out


def unit(v):
    return norm(np.asarray(v, float))
