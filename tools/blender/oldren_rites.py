"""沈王オルドレンの崩れ (stagger)・致命を受ける (crit_victim_front)・撃破 (death)・登場 (intro)。

崩れと致命は、右前の床に突いた剣にすがり、右の片膝で耐える。倒れず、剣を頼りに立ち直る (D-016)。剣先は、正面 1.6 m に立つ主人公の体と盾の外 (TIP)。
登場と撃破の秒の表は story.md 9.1・9.2。歌の時刻は、音 oldren_intro・oldren_die (tools/audio/sfx_oldren.py) の 3 音に合わせてある。
座った形 (SIT) は、寝台の横の床に腰を下ろした形。登場はそこから始まり、撃破はそこで終わる。
"""
import numpy as np
from kov.anim import Clip
from kov.mathx import UP, norm, pchip, rot, smoothstep
from kov.pose import blend_rot
from izel_hem import _turn
from kov.shared_hits import PULL, STAB
from oldren_hold import HOME, HOME_TIP, OPEN, ride, steps, stuck, swing  # noqa: F401
from oldren_model import GRIP2, SWORD_TIP

TIP = np.array([-1.20, -1.55, .030])                    # すがる剣の先 (体の中心から)
WAY = (.5, -.87, 0)                                     # 左手が柄を離れる・取る間の、手の甲の向き (oldren_hold.py の let_go)
LEAN = (-42, -43)                                       # すがる剣の向き (方位, 仰角)
SONG_IN = ((2.0, 2.92), (2.92, 3.38), (3.38, 4.35))     # 登場の歌の 3 音 (始め, 終わり)
SONG_OUT = ((1.0, 1.50), (1.50, 1.77), (1.77, 2.22))    # 撃破の歌の 3 音


def scaled(L, full, after=0.0):
    """時刻を、標準の長さ full から L へ合わせる関数。after までの時刻は変えない。"""
    return lambda *ks: [(t if t <= after else after + (t - after) * (L - after) / (full - after), *v) for t, *v in ks]


def braced(m):
    """右膝をつき、床に突いた剣に両手ですがった姿勢。"""
    k = m.k
    z = m.rig.build.thigh + .075 * k - m.rig["RightUpperLeg"].head[2]
    return dict(hips=(0, .15, z), hips_rot=(13, -4, 0), spine=(25, -8, 2), head=(40, -2, 5), footL=(.22, -.46, 0), footR=(-.25, .66, .098), footL_rot=(0, 12, 0), footR_rot=(62, -8, 0),
                kneeL=(.30, -1, 0), kneeR=(-.20, -1, 0))


def stagger(m, L):
    """剣ごと弾かれてのけぞり、右足を引き、右膝が落ちる (0.62 秒)。剣を床へ突いて止まり、左手も柄を取って、額を寄せてすがる (0.80〜2.05 秒。致命を入れられる)。剣を頼りに立つ。"""
    T, q = scaled(L, 2.6), L / 2.6
    B, s, o = braced(m), m.stance, m.off
    fl, fr = np.asarray(s["footL"]), np.asarray(s["footR"])
    mv = lambda n, *v: tuple(np.asarray(B[n], float) + v)
    drop = HOME_TIP - TIP
    S, down = stuck(T((.60, *LEAN), (.74, LEAN[0], -41), (.92, LEAN[0], -42), (1.35, LEAN[0] + 1, -40.5), (1.85, *LEAN), (2.02, *LEAN), (2.24, -36, -49), (2.36, -28, -52, drop * .5 + [0, 0, .06]), (2.50, *HOME, drop), (2.6, *HOME, drop)), TIP)
    return swing(m, "stagger", L, dict(
        hips=T((.07, o("hips", 0, .07, .01)), (.18, o("hips", -.01, .15, -.02)), (.34, o("hips", 0, .16, -.16)), (.54, mv("hips", 0, .02, .05)), (.63, mv("hips", 0, 0, -.006)), (.80, B["hips"]), (1.30, mv("hips", .010, -.012, .006)), (1.80, mv("hips", -.006, 0, 0)), (2.02, B["hips"]), (2.24, (0, .10, -.42)), (2.42, o("hips", 0, .02, -.10)), (2.6, None)),
        hips_rot=T((.07, (-8, -8, -3)), (.18, (-14, -12, -4)), (.36, (-5, -10, -3)), (.60, (8, -8, 0)), (.84, B["hips_rot"]), (1.30, mv("hips_rot", 2, 0, 1)), (2.02, B["hips_rot"]), (2.26, (14, -4, 0)), (2.44, (7, -1, 0)), (2.6, None)),
        spine=T((.08, (-18, -12, -6)), (.20, (-24, -14, -8)), (.38, (-10, -10, -5)), (.64, (20, -8, 0)), (.90, mv("spine", 6, 0, 0)), (1.08, B["spine"]), (1.35, mv("spine", 4, 0, 1)), (1.80, mv("spine", -2, 0, 0)), (2.05, B["spine"]), (2.28, (20, -5, 0)), (2.46, (11, -2, 0)), (2.6, None)),
        head=T((.04, (26, -3, 4)), (.13, (-18, -10, -4)), (.27, (-20, -10, -6)), (.48, (6, -6, 0)), (.76, (52, -4, 5)), (1.0, B["head"]), (1.42, mv("head", 5, 0, 2)), (1.90, mv("head", -2, 0, 0)), (2.10, B["head"]), (2.38, (26, -2, 5)), (2.6, None)),
        footR=T((.10, fr), (.22, (fr + B["footR"]) / 2 + [0, 0, .08]), (.36, B["footR"]), (2.10, B["footR"]), (2.26, (fr + B["footR"]) / 2 + [0, 0, .07]), (2.42, fr), (2.6, fr)),
        footL=T((.38, fl), (.50, (fl + B["footL"]) / 2 + [0, 0, .05]), (.62, B["footL"]), (2.34, B["footL"]), (2.45, (fl + B["footL"]) / 2 + [0, 0, .04]), (2.56, fl), (2.6, fl)),
        footL_rot=T((.05, (-5, 14, 0)), (.20, (-12, 14, 0)), (.34, (0, 14, 0)), (.62, B["footL_rot"]), (2.36, B["footL_rot"]), (2.6, None)),
        footR_rot=T((.10, None), (.22, (16, -20, 0)), (.36, (16, -14, 0)), (.60, B["footR_rot"]), (2.10, B["footR_rot"]), (2.26, (34, -16, 0)), (2.42, None), (2.6, None)),
        kneeL=T((.3, None), (.62, B["kneeL"]), (2.1, B["kneeL"]), (2.5, None), (2.6, None)), kneeR=T((.3, None), (.60, B["kneeR"]), (2.1, B["kneeR"]), (2.4, None), (2.6, None)),
        poleL=T((0, (0, GRIP2)), (.66, (0, GRIP2)), (.92, (1, GRIP2)), (2.06, (1, GRIP2)), (2.40, (0, GRIP2)), (2.6, (0, GRIP2))),
        openL=T((0, (OPEN,)), (.10, (.8,)), (.70, (.6,)), (.92, (0,)), (2.06, (0,)), (2.24, (.5,)), (2.6, (OPEN,))),
    ), [*T((.05, HOME[0], HOME[1] + 6), (.15, -28, -26), (.28, -40, -14), (.44, -44, -26)), *down], [(0, 0, 0), (.50 * q, 0, .2), (.75 * q, 0, .9), (2.02 * q, 0, .9), (2.40 * q, 0, 0), (L, 0, 0)],
        dict(handR=T((0, None), (.14, (-.56, -.42, -.30)), (.27, (-.60, -.34, -.22)), (.46, (-.50, -.56, -.44)), (2.6, None)),
             elbowR=T((0, None), (.20, (-1, .3, -.4)), (.66, (-1, .2, -.6)), (2.05, (-1, .2, -.6)), (2.5, None), (2.6, None)),
             handL=T((0, None), (.04, None), (.15, (.66, -.24, .02)), (.30, (.70, -.16, -.10)), (.56, (.46, -.56, -.36)), (2.6, None)),
             shield=T((0, None), (.16, (.7, .2, .5)), (.60, WAY), (2.30, WAY), (2.55, None), (2.6, None)),
             elbowL=T((0, None), (.16, (.8, .6, -.4)), (.66, (1, .2, -.5)), (2.05, (1, .2, -.5)), (2.5, None), (2.6, None))),
        right=[(0, 0, S[0][2]), (.30 * q, 0, S[0][2]), *[(t, 1, p) for t, _, p in S]], events={"brace": round(.62 * q, 3)}, weight=3.0, cling=1)


def crit_victim_front(m, L):
    """剣にすがったまま顔を上げ、胸を突かれる (刺さり切るのは 0.55 秒)。柄を離した左手が、主人公の刃をつかむ。抜かれて (1.25 秒) 剣へのめり、左手で膝を押し、剣を頼りに立って、待機へ戻る。倒れない。
    1.25 秒までは主人公と同じ時刻。その後だけ、長さに合わせて伸び縮みする。"""
    T, s = scaled(L, 2.4, PULL), m.stance
    B = braced(m)
    fl, fr = np.asarray(s["footL"]), np.asarray(s["footR"])
    mv = lambda n, *v: tuple(np.asarray(B[n], float) + v)
    drop = HOME_TIP - TIP
    S, path = stuck(T((0, *LEAN), (.47, LEAN[0], -44), (STAB + .02, LEAN[0] + 2, -46), (1.08, LEAN[0] + 1, -45.5), (PULL + .05, LEAN[0] - 1, -41), (1.50, LEAN[0], -41.5), (1.68, *LEAN), (1.98, -36, -49), (2.12, -28, -52, drop * .5 + [0, 0, .06]), (2.28, *HOME, drop), (2.4, *HOME, drop)), TIP)
    lap = np.array([.30, -.62, .92])                          # 立てた左膝の上
    return swing(m, "crit_victim_front", L, dict(
        hips=T((0, B["hips"]), (.30, mv("hips", 0, -.06, .02)), (.47, mv("hips", 0, -.10, .02)), (STAB, mv("hips", 0, -.035, .0)), (.66, mv("hips", 0, -.025, -.004)), (1.08, mv("hips", 0, -.03, -.004)), (PULL, mv("hips", 0, -.09, 0)), (1.42, mv("hips", 0, -.05, 0)), (1.66, mv("hips", 0, 0, .04)), (1.94, (0, .08, -.42)), (2.16, m.off("hips", 0, .02, -.10)), (2.4, s["hips"])),
        hips_rot=T((0, B["hips_rot"]), (.30, mv("hips_rot", -8, 2, 0)), (.47, mv("hips_rot", -10, 3, 0)), (STAB, mv("hips_rot", -3, 3, 0)), (.66, mv("hips_rot", -1, 3, 0)), (1.08, mv("hips_rot", -1, 3, 0)), (PULL, mv("hips_rot", 4, 0, 0)), (1.42, mv("hips_rot", 4, 0, 0)), (1.70, mv("hips_rot", 3, 0, 0)), (1.98, (13, -4, 0)), (2.4, s["hips_rot"])),
        spine=T((0, B["spine"]), (.32, mv("spine", -18, 4, -2)), (.47, mv("spine", -22, 6, -2)), (STAB + .01, mv("spine", -2, 4, -3)), (.68, mv("spine", 4, 2, -6)), (.90, mv("spine", -1, 2, -7)), (1.08, mv("spine", 3, 2, -7)), (PULL, mv("spine", 4, 0, 0)), (1.42, mv("spine", 8, 0, 0)), (1.72, mv("spine", 2, 0, 0)), (2.02, (18, -5, 0)), (2.4, s["spine"])),
        head=T((0, B["head"]), (.32, (8, 2, 4)), (.48, (0, 2, 4)), (.54, (-8, 2, 2)), (.64, (40, -4, -4)), (.86, (16, -2, -8)), (1.08, (22, -2, -8)), (1.18, (0, 0, -2)), (PULL + .05, (6, 0, 2)), (1.48, (54, -2, 6)), (1.74, (48, -2, 7)), (2.06, (28, -2, 5)), (2.4, s["head"])),
        footL=T((0, B["footL"]), (2.12, B["footL"]), (2.23, (fl + B["footL"]) / 2 + [0, 0, .04]), (2.34, fl), (2.4, fl)), footR=T((0, B["footR"]), (1.70, B["footR"]), (1.88, (fr + B["footR"]) / 2 + [0, 0, .07]), (2.06, fr), (2.4, fr)),
        footL_rot=T((0, B["footL_rot"]), (2.12, B["footL_rot"]), (2.4, s["footL_rot"])), footR_rot=T((0, B["footR_rot"]), (STAB, mv("footR_rot", 6, 0, 0)), (1.70, B["footR_rot"]), (1.88, (34, -16, 0)), (2.08, s["footR_rot"]), (2.4, s["footR_rot"])),
        kneeL=T((0, B["kneeL"]), (1.75, B["kneeL"]), (2.25, s["kneeL"]), (2.4, s["kneeL"])), kneeR=T((0, B["kneeR"]), (1.75, B["kneeR"]), (2.1, s["kneeR"]), (2.4, s["kneeR"])),
        openL=T((0, (.5,)), (.50, (.6,)), (.66, (.8,)), (.84, (.12,)), (1.10, (.12,)), (1.24, (.6,)), (1.50, (.4,)), (2.0, (.5,)), (2.4, (OPEN,))),
    ), path, T((0, 0, .9), (1.70, 0, .9), (2.15, 0, 0), (2.4, 0, 0)),
        dict(elbowR=T((0, (-1, .2, -.6)), (1.70, (-1, .2, -.6)), (2.25, m.hold["elbowR"]), (2.4, m.hold["elbowR"])),
             shield=T((0, (.6, -.7, .3)), (.48, (.6, -.7, .3)), (.80, (.7, -.7, .1)), (1.12, (.7, -.7, .1)), (1.46, (.2, -.2, 1)), (1.9, (.2, -.2, 1)), (2.3, None), (2.4, None)),
             elbowL=T((0, (1, .2, -.5)), (.6, (1, .3, -.4)), (1.8, (1, .2, -.5)), (2.3, None), (2.4, None))),
        right=S, left=T((0, 1, (.18, -.62, 1.14)), (.30, 1, (.30, -.60, 1.16)), (.47, 1, (.32, -.58, 1.18)), (.60, 1, (.24, -.66, 1.06)), (.80, 1, (.11, -.60, 1.05)), (1.10, 1, (.11, -.58, 1.05)), (1.20, 1, (.13, -.84, 1.04)), (1.46, 1, lap), (1.84, 1, lap + [0, 0, .04]), (2.14, 0, lap), (2.4, 0, lap)),
        ends=(-1,), events={"stab": STAB, "pull": PULL}, weight=2.6, cling=1)


# ---------------------------------------------------------------- 座った形と、歌う息
def sung(notes, stop):
    """歌の息の度合い (0..1): 音の前に吸い、音の間に吐く。stop 秒で、吐き切らずに止まる。返り値 [(秒, 度合い), ...]。"""
    out = [(notes[0][0] - .45, 0)]
    for i, (a, b) in enumerate(notes):
        out += [(a - .03, (1, .72, .86)[i]), (b - (.14 if i < 2 else 0), (.42, .40, .30)[i])]
    return [*out[:-1], (stop, .30)]


# 座った形 (体が相手を向いているときの値)。左膝を立て、右足は体の横へ畳む。左手は、寝かしつける高さ
SIT = dict(hips=(.02, .10, -1.235), hips_rot=(-3, 0, 1), spine=(24, 2, 1), head=(36, 6, 5), footL=(.26, -.66, 0), footL_rot=(0, 10, 0), kneeL=(.35, -1, .6))


def intro(m, L):
    """0.0 背を向けて座り、眠る子を寝かしつける高さに左手を置いている。1.0 立って、大鐘を見上げる。2.0〜4.35 歌う。肩と胸だけが動き、三つ目で止まる。
    4.6 主人公の胸の鐘が揺れ、右へゆっくり振り向きながら、床に刺した剣の柄を取る。5.4 剣を抜き、向き直る。6.0 構え。"""
    T, u, s = scaled(L, 6.0), L / 6.0, m.stance
    way = lambda ks: (lambda t: pchip(*zip(*T(*ks)), np.asarray(t, float)).reshape(len(t), -1))
    hip = way([(0, 180), (4.60, 180), (4.82, 166), (5.05, 118), (5.24, 92), (5.42, 84), (5.60, 46), (5.82, 6), (5.92, 0), (6, 0)])                       # 腰の向き (0 = 主人公)
    chest = way([(0, 0), (4.58, 0), (4.80, -14), (5.04, -14), (5.24, 8), (5.42, 8), (5.60, -10), (5.84, -5), (6, 0)])
    toeR = way([(0, 130), (1.10, 130), (1.32, 160), (4.70, 160), (4.96, 84), (5.46, 84), (5.70, -22), (6, -22)])
    toeL = way([(0, 190), (.86, 190), (1.05, 194), (4.92, 194), (5.18, 100), (5.62, 100), (5.86, 14), (6, 14)])
    turned = lambda v, a=180: rot(UP, np.radians(a)) @ np.asarray(v, float)
    place = lambda f, a: turned(np.asarray(f, float) + [0, 0, 0], a)
    fl, fr = np.asarray(s["footL"]), np.asarray(s["footR"])
    back = np.array([0, .34, 0])                              # 座った体を、立つ場所より後ろへずらす分 (足が体の真下へ来るように)
    lift = lambda *at: way([(0, 0), *sorted(v for c, h, w in at for v in ((c - w, 0), (c, h), (c + w, 0))), (6, 0)])

    def spin(ks):                                             # 体の向きに付いて回る位置
        f = way(ks)
        return lambda t: np.stack([turned(q, a) for a, q in zip(hip(t)[:, 0], f(t))])

    def foot(ks, up):
        f = way([(t, tuple(p)) for t, p in ks])
        return lambda t: f(t) + np.outer(up(t)[:, 0], UP)
    face = lambda ks, turn, extra=None: (lambda t: way(ks)(t) + np.outer(turn(t)[:, 0], (0, 1, 0)) + (0 if extra is None else extra(t)))
    knee = lambda ks, toe: (lambda t: np.stack([rot(UP, np.radians(-.6 * (a - h))) @ q for a, h, q in zip(toe(t)[:, 0], np.where(np.asarray(t) < 4.6 * u, 180, hip(t)[:, 0]), way(ks)(t))]))
    air = way([(0, .3), (.30, .55), (.62, .3), (.98, .3), *sung(SONG_IN, 4.35), (4.60, .30), (5.0, .5), (5.45, .9), (6, 0)])
    puff = lambda d: (lambda t: np.outer(air(t)[:, 0], d))
    f0, f1 = turned(np.array(SIT["footL"]) + back), place((.24, -.10, 0), 180)
    r0, r1 = turned(np.array([-.12, -.48, 0]) + back), place((-.25, .06, 0), 180)
    up = lambda *v: tuple(np.asarray(SIT["hips"]) + back + v)
    yaw_free = lambda v: (v[0], 0, v[2])
    body = dict(
        hips=lambda t: spin([(0, up(0, 0, 0)), (.92, up(0, 0, 0)), (1.12, up(0, -.24, .10)), (1.36, up(0, -.42, .52)), (1.62, (0, -.02, -.16)), (1.90, (0, .03, -.030)), (4.6, (0, .03, -.030)), (4.95, (0, .02, -.07)), (5.24, (0, -.05, -.11)), (5.42, (0, -.04, -.08)), (5.62, (0, 0, -.06)), (6, s["hips"])])(t),
        hips_rot=face([(0, (-3, 0, 1)), (.90, (-3, 0, 1)), (1.14, (24, 0, 0)), (1.36, (30, 0, 0)), (1.64, (10, 0, 0)), (1.92, (1, 0, 0)), (4.6, (1, 0, 0)), (4.95, (2, 0, 0)), (5.24, (6, 0, 0)), (5.42, (4, 0, 0)), (5.7, (3, 0, 0)), (6, (s["hips_rot"][0], s["hips_rot"][1], s["hips_rot"][2]))], hip),
        spine=face([(0, (26, 0, 1)), (.90, (26, 0, 1)), (1.14, (34, 0, 0)), (1.38, (28, 0, 0)), (1.66, (8, 0, 0)), (1.94, (3, 0, 0)), (4.6, (3, 0, 0)), (4.95, (6, 0, 0)), (5.24, (15, 0, 3)), (5.42, (11, 0, 2)), (5.62, (8, 0, 0)), (6, s["spine"])], chest, puff((-6.5, 0, 0))),
        head=(lambda t: way([(0, (38, 186, -5)), (.90, (38, 186, -5)), (1.20, (34, 182, -2)), (1.60, (2, 180, 0)), (1.92, (-34, 180, 0)), (4.35, (-34, 180, 0)), (4.62, (-32, 180, 0)), (4.80, (-6, 158, 3)), (5.02, (12, 84, 5)), (5.24, (18, 46, 4)), (5.44, (16, 32, 3)), (5.66, (14, 4, 2)), (6, s["head"])])(t) + puff((-2.0, 0, 0))(t)),
        footL=foot([(0, f0), (.86, f0), (1.05, f1), (4.92, f1), (5.18, place((.20, .02, 0), 92)), (5.62, place((.20, .02, 0), 92)), (5.86, fl), (6, fl)], lift((.955, .05, .095), (5.05, .09, .13), (5.74, .08, .12))),
        footR=foot([(0, r0), (1.10, r0), (1.32, r1), (4.70, r1), (4.96, place((-.24, -.12, 0), 92)), (5.46, place((-.24, -.12, 0), 92)), (5.70, fr), (6, fr)], lift((1.21, .06, .11), (4.83, .09, .13), (5.58, .08, .12))),
        footL_rot=face([(0, (0, 0, 0)), (6, (0, 0, 0))], toeL), footR_rot=face([(0, (0, 0, 0)), (6, (0, 0, 0))], toeR),
        kneeL=knee([(0, (.35, -1, .6)), (.95, (.35, -1, .6)), (1.5, (.156, -1, 0)), (6, s["kneeL"])], toeL), kneeR=knee([(0, (-1, -.5, .10)), (1.05, (-1, -.5, .10)), (1.5, (-.20, -1, 0)), (5.5, (-.20, -1, 0)), (6, s["kneeR"])], toeR),
        shrugR=puff((9.0, -2)), shrugL=puff((9.0, -2)),
        openL=T((0, (.7,)), (6, (OPEN,))), openR=T((0, (.55,)), (4.95, (.55,)), (5.14, (.75,)), (5.26, (0,)), (6, (0,))),
    )
    sword = unit3([-.03, -.07, -1])                           # 床に刺さった剣の向き (世界)
    point = np.array([.94, -.16, -.13])                       # 剣先 (床の下)
    hilt = point - sword * SWORD_TIP
    az, el = np.degrees(np.arctan2(sword[0], -sword[1])), np.degrees(np.arcsin(sword[2]))
    seatR, seatL = turned(np.array([-.48, -.40, .54]) + back), turned(np.array([.25, -.52, .96]) + back)
    clip = swing(m, "intro", L, body, T((0, 176, -30), (.95, 176, -30), (1.6, 172, -62), (4.7, 172, -62), (4.98, 120, -40), (5.14, 60, -70), (5.22, az, el), (5.46, az, el), (5.60, 46, -66), (5.76, 6, -40), (5.90, -12, -48)), None,
                 dict(handR=T((0, (-.44, -.30, -.60)), (1.4, (-.44, -.30, -.60)), (1.8, (-.50, -.06, -.80)), (4.7, (-.50, -.06, -.80)), (5.0, (-.40, -.60, -.50)), (5.5, (-.30, -.72, -.30)), (5.70, (-.34, -.62, -.42)), (5.88, (-.48, -.30, -.68)), (6, None)),
                      elbowR=T((0, (-1, .5, -.4)), (1.5, (-1, .4, -.2)), (4.7, (-1, .4, -.2)), (5.2, (-1, .2, -.6)), (5.6, (-1, .2, -.6)), (6, None)),
                      handL=T((0, (.34, -.44, -.60)), (1.3, (.40, -.40, -.62)), (1.9, (.42, -.28, -.70)), (4.7, (.42, -.28, -.70)), (5.3, (.50, -.10, -.70)), (5.7, (.44, -.34, -.62)), (6, None)),
                      elbowL=T((0, (1, .4, -.4)), (1.6, (.95, .45, -.45)), (6, None)), shield=T((0, (.1, -.3, 1)), (1.6, (.4, -.2, .9)), (4.7, (.4, -.2, .9)), (6, None))),
                 right=T((0, 1, seatR), (.95, 1, seatR), (1.35, 0, seatR), (4.96, 0, hilt), (5.20, 1, hilt), (5.38, 1, hilt), (5.52, 1, hilt + [.0, .0, .30]), (5.74, 0, hilt + [0, 0, .30]), (6, 0, hilt)),
                 left=T((0, 1, seatL), (.95, 1, seatL), (1.35, 0, seatL), (6, 0, seatL)),
                 ends=(-1,), dig=.14, weight=1.2, events={"listen": round(4.6 * u, 3), "draw": round(5.4 * u, 3)})
    first = clip.after

    def after(rig, Gs, t):                                    # 5.30 秒までは、剣は床に刺さったまま。その時刻の手の中の剣を、そのまま始めから置く
        first(rig, Gs, t)
        i = int(np.searchsorted(t, 5.30 * u))
        keep = Gs[i]["WeaponR"]
        for j in range(i):
            Gs[j]["WeaponR"] = keep
        for g, x in zip(Gs, t / u):                           # 座っている間は、丸めた背の帯がマントから覗くので、布の真ん中を少し後ろへ出す
            w = 1 - float(smoothstep(1.0, 1.5, x))
            for c in ("CloakB_", "CloakC_") if w > 0 else ():
                _turn(g, rig.chains[c]["bones"], 1, g["Hips"][0][:, 0] * np.radians(6.0) * w)
    clip.after = after
    # 布の計算だけは、立った姿から腰を下ろして 2 秒待った所から始める。座った形からいきなり始めると、床の上のマントがねじれて溜まる
    down = 1.95 * u
    clip.lead = (Clip("before", down + 2.0, {k: (lambda t, k=k: clip.sample(np.maximum(0.0, down - np.asarray(t, float)))[k]) for k in clip.ch}), down + 1.95)
    return clip


def unit3(v):
    return norm(np.asarray(v, float))


def death(m, L):
    """0.0 のけぞって、剣が手を離れる (0.16 先が床を打つ、0.42 柄が落ちて跳ねる)。0.62 右膝をつく。1.0 見上げて、歌う。左手が拍を取るように上がり、2.22 三つ目で止まる。
    2.62 座り込み、頭が垂れ、左手が寝かしつける高さから下りる。3.2 から後は、マントの裾まで動かない。構えへは戻らない。"""
    T, u, s, o = scaled(L, 3.4), L / 3.4, m.stance, m.off
    B = braced(m)
    fl, fr = np.asarray(s["footL"]), np.asarray(s["footR"])
    z = B["hips"][2]
    kl, kr = np.array([.23, -.42, 0]), np.array([-.24, .62, .092])
    sl, sr = np.array([.25, -.56, 0]), np.array([-.40, .36, .108])
    end = dict(hips=(.02, .20, -1.20), hips_rot=(2, 0, 2), spine=(36, 2, 3), head=(58, 5, 7))
    hold = lambda k: [(3.10, end[k]), (3.4, end[k])]
    note = lambda t: pchip(*zip(*T((0, 0), (.9, 0), *sung(SONG_OUT, 2.22), (2.40, .30), (2.75, 0), (3.4, 0))), np.asarray(t, float)).reshape(-1)
    beat = lambda t: pchip(*zip(*T((0, 0), (.95, 0), (1.18, .45), (1.46, .30), (1.62, .72), (1.75, .60), (1.98, 1), (2.22, 1), (2.42, .96), (2.9, 0), (3.4, 0))), np.asarray(t, float)).reshape(-1)
    add = lambda ks, d: (lambda t: pchip(*zip(*T(*ks)), np.asarray(t, float)) + np.outer(note(t), d))
    body = dict(
        hips=T((0, s["hips"]), (.08, o("hips", 0, .07, .01)), (.20, o("hips", 0, .13, -.06)), (.38, o("hips", 0, .13, -.26)), (.56, (0, .14, z + .05)), (.64, (0, .14, z - .006)), (.80, (0, .13, z)), (1.10, (0, .10, z + .012)), (2.30, (0, .10, z + .012)), (2.46, (.01, .14, -.98)), (2.62, (.02, .20, -1.205)), (2.70, (.02, .20, -1.19)), (2.82, end["hips"]), (3.4, end["hips"])),
        hips_rot=T((0, s["hips_rot"]), (.08, (-8, -6, -2)), (.22, (-10, -8, -3)), (.40, (4, -5, 0)), (.64, (8, 0, 0)), (.86, (10, 0, 0)), (1.15, (0, 0, 0)), (2.32, (0, 0, 0)), (2.62, (4, 0, 2)), *hold("hips_rot")),
        spine=add([(0, s["spine"]), (.09, (-14, -10, -4)), (.24, (-16, -10, -5)), (.44, (12, -4, 0)), (.68, (30, 0, 1)), (.86, (30, 0, 1)), (1.16, (-1, 0, 0)), (2.32, (-1, 0, 0)), (2.62, (22, 0, 2)), (2.84, (38, 2, 3)), *hold("spine")], (-7, 0, 0)),
        head=T((0, s["head"]), (.04, (24, -3, 4)), (.14, (-14, -8, -4)), (.30, (-10, -6, -4)), (.52, (24, 0, 2)), (.74, (46, 0, 4)), (.90, (44, 0, 4)), (1.20, (-28, 0, 0)), (1.98, (-33, 0, 0)), (2.36, (-33, 0, 0)), (2.62, (2, 2, 3)), (2.92, (56, 5, 7)), *hold("head")),
        footR=T((0, fr), (.10, fr), (.22, (fr + kr) / 2 + [0, 0, .08]), (.36, kr), (2.32, kr), (2.60, sr), (3.4, sr)), footL=T((0, fl), (.40, fl), (.52, (fl + kl) / 2 + [0, 0, .05]), (.64, kl), (2.36, kl), (2.60, sl), (3.4, sl)),
        footR_rot=T((0, s["footR_rot"]), (.10, s["footR_rot"]), (.24, (18, -18, 0)), (.38, (24, -12, 0)), (.60, (62, -8, 0)), (2.32, (62, -8, 0)), (2.60, (92, 26, 0)), (3.4, (92, 26, 0))), footL_rot=T((0, s["footL_rot"]), (.10, (-8, 14, 0)), (.22, (-10, 14, 0)), (.40, (4, 14, 0)), (.64, (0, 12, 0)), (3.4, (0, 12, 0))),
        kneeL=T((0, s["kneeL"]), (.3, s["kneeL"]), (.64, (.30, -1, 0)), (2.3, (.30, -1, 0)), (2.62, (.30, -1, .4)), (3.4, (.30, -1, .4))), kneeR=T((0, s["kneeR"]), (.3, s["kneeR"]), (.60, (-.20, -1, 0)), (2.3, (-.20, -1, 0)), (2.62, (-.60, -1, 0)), (3.4, (-.60, -1, 0))),
        shrugR=lambda t: np.outer(note(t), (9, -2)), shrugL=lambda t: np.outer(note(t), (9, -2)),
        openR=T((0, (0,)), (.06, (.8,)), (.4, (.8,)), (1.0, (.6,)), (3.4, (.6,))), openL=T((0, (OPEN,)), (.12, (.8,)), (1.0, (.62,)), (2.3, (.8,)), (3.0, (.6,)), (3.4, (.6,))),
    )
    patL = np.array([.30, -.62, 1.06])
    L_at = lambda t: patL + np.outer(beat(t), (.0, -.03, .26))
    tt = np.linspace(.9 * u, 2.42 * u, 40)
    lap = np.array([.30, -.50, .70])
    clip = swing(m, "death", L, body, T((0, *HOME), (.10, HOME[0] - 8, HOME[1] + 6), (.35, -40, -40), (.8, -10, -70), (1.2, -20, -76), (2.4, -20, -76), (2.65, -50, -30), (3.4, -50, -30)), None,
                 dict(handR=T((0, None), (.12, (-.58, -.30, -.40)), (.28, (-.64, -.14, -.34)), (.60, (-.50, -.30, -.70)), (.85, (-.46, -.36, -.76)), (1.2, (-.52, -.10, -.82)), (2.4, (-.52, -.10, -.82)), (3.4, (-.52, -.20, -.70))),
                      elbowR=T((0, None), (.3, (-1, .5, -.2)), (3.4, (-1, .5, -.2))),
                      handL=T((0, None), (.04, None), (.16, (.60, -.28, -.10)), (.30, (.64, -.20, -.20)), (.60, (.42, -.44, -.60)), (3.4, (.40, -.44, -.60))),
                      shield=T((0, None), (.16, (.6, .2, .7)), (.7, (.3, -.2, 1)), (3.4, (.15, -.25, 1))), elbowL=T((0, None), (.2, (.9, .5, -.4)), (3.4, (.95, .4, -.4)))),
                 right=T((0, 0, (-.70, -.05, .16)), (2.40, 0, (-.70, -.05, .16)), (2.66, 1, (-.70, -.05, .16)), (3.4, 1, (-.70, -.05, .16))),
                 left=[(0, 0, L_at([.9 * u])[0]), (.55 * u, 0, L_at([.9 * u])[0]), *[(t, 1, p) for t, p in zip(tt, L_at(tt))], *T((2.66, 1, (.30, -.60, 1.02)), (2.98, 1, lap), (3.4, 1, lap))],
                 ends=(0,), relax=False, weight=3.0, cling=1, events={"sit": round(2.62 * u, 3), "still": round(3.20 * u, 3)})
    first = clip.after

    def after(rig, Gs, t):
        first(rig, Gs, t)
        fall(rig, Gs, t / u)
        freeze(rig, Gs, t, 3.20 * u)
    clip.after = after
    return clip


def fall(rig, Gs, t):
    """手を離れた剣。先を床に付けたまま柄が外へ倒れ、0.42 秒に落ちて、2 回小さく跳ねる (音 oldren_die の 0.40・0.56・0.66 秒)。"""
    W = rig["WeaponR"]
    i = int(np.searchsorted(t, .07))
    D0, p0 = Gs[i]["WeaponR"]
    y0 = D0 @ W.R[:, 1]
    tip0 = p0 + y0 * SWORD_TIP
    tip1 = np.array([-.78, -1.42, .035])
    y1 = norm(np.array([.30, -1, -.006]))                     # 倒れた後の向き。刃の平を床に付ける
    x1 = norm(np.cross(y1, UP))
    R1 = min((np.stack([s * UP, y1, np.cross(s * UP, y1)], 1) for s in (1, -1)), key=lambda R: -np.trace(R.T @ D0 @ W.R))
    D1 = R1 @ W.R.T
    for j in range(i, len(Gs)):
        x = np.clip((t[j] - t[i]) / (.41 - t[i]), 0, 1)
        w = x**2 * (1 - .15 * (1 - x))                        # 落ちるほど速い
        tip = tip0 * (1 - smoothstep(0, 1, x)) + tip1 * smoothstep(0, 1, x)
        hop = sum(h * max(0.0, 1 - ((t[j] - c) / r)**2) for c, r, h in ((.485, .075, .055), (.61, .05, .02)))
        D = blend_rot(D0, D1, w)
        y = D @ W.R[:, 1]
        g = tip - y * SWORD_TIP
        g[2] = max(g[2], .055) + hop
        Gs[j]["WeaponR"] = (D, g)


def freeze(rig, Gs, t, still, ease=.45):
    """揺れ骨 (マントと布) も、still 秒に向けてゆっくり止める。"""
    i0, i1 = int(np.searchsorted(t, still - ease)), int(np.searchsorted(t, still))
    names = [b for c in rig.chains.values() for b in c["bones"]]
    past, stop = [{b: g[b] for b in names} for g in Gs], (i0 + i1) // 2
    for i in range(i0, len(Gs)):
        w = min(1.0, (i - i0) / max(1, i1 - i0))
        x = min(i0 + (stop - i0) * (2 * w - w * w), stop)
        a, k = int(x), x - int(x)
        for b in names:
            A, B = past[a][b], past[min(a + 1, stop)][b]
            Gs[i][b] = (blend_rot(A[0], B[0], k), A[1] * (1 - k) + B[1] * k)
