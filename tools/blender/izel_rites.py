"""塩の聖女イゼルの崩れ (stagger)・致命を受ける (crit_victim_front)・撃破 (death)・登場 (intro)。秒の表は story.md 9.1・9.2。

崩れと致命は、両膝をつく形 (片膝だと、前の裾が板のように突き出す)。倒れず、最後に立ち直る (D-016)。刃は体の両脇の床に寝かせ、主人公の通る正面を空ける。
刃をしまった場面 (登場の 3.8 秒まで、撃破) では、両手を胸の前で組む。撃破の終わりの形 (両手を組んで上を向く) は、塩の像 statue_choir と同じ。
ここの刃の方位は、胸の向きから数える (izel_blades.py の world=False)。体ごと振り向いても、腕が付いてくる。
"""
import numpy as np
from izel_blades import sweep
from kov.mathx import UP, pchip, rot, smoothstep
from kov.pose import blend_rot
from kov.shared_hits import PULL, STAB

CLASP = dict(handR=(-.036, -.285, -.170), handL=(.036, -.300, -.185), elbowR=(-.8, .1, -.8), elbowL=(.8, .1, -.8))       # 胸の前で組んだ両手
CLASP_R, CLASP_L = (12, 63), (-12, 63)                  # そのときの、握りの向き (方位, 仰角)


def kneeling(m, sag=0.0):
    """両膝をついた姿勢。sag 0 = 腿を立てて体を起こす、1 = 力が抜けて沈む。"""
    return dict(hips=(0, .10 + .07 * sag, -.525 - .075 * sag), hips_rot=(5 + 11 * sag, 0, 0), spine=(8 + 20 * sag, 0, -2), head=(14 + 32 * sag, 0, 5 + 3 * sag),
                footL=(.095, .430, 0), footR=(-.095, .440, 0), footL_rot=(64, 4, 0), footR_rot=(64, -4, 0), kneeL=(.10, -1, 0), kneeR=(-.10, -1, 0))


def scaled(L, full, after=0.0):
    """時刻を、標準の長さ full から L へ合わせる関数。after までの時刻は変えない。"""
    return lambda *ks: [(t if t <= after else after + (t - after) * (L - after) / (full - after), *v) for t, *v in ks]


def rise(m, K, T, t0, t1):
    """両膝から立つ足: 左足を前へ立ててから、右足を寄せる。t0〜t1 秒。裾の中なので、床を擦るくらいの低さで運ぶ。返り値 (足 4 つのキー)。"""
    fl, fr, u = np.asarray(m.stance["footL"]), np.asarray(m.stance["footR"]), t1 - t0
    kl, kr = np.asarray(K["footL"]), np.asarray(K["footR"])
    return dict(footL=[(t0, kl), (t0 + u * .25, (fl + kl) / 2 + [0, 0, .035]), (t0 + u * .5, fl), (t1, fl)], footR=[(t0 + u * .45, kr), (t0 + u * .7, (fr + kr) / 2 + [0, 0, .035]), (t0 + u * .95, fr), (t1, fr)],
                footL_rot=[(t0, K["footL_rot"]), (t0 + u * .25, (30, 8, 0)), (t0 + u * .5, None), (t1, None)], footR_rot=[(t0 + u * .45, K["footR_rot"]), (t0 + u * .7, (34, -10, 0)), (t0 + u * .95, None), (t1, None)])


# 崩れて刃を垂らした腕: 手は体の脇、刃の先は両脇の少し前の床
LOW = dict(R=(-.34, -.12, -.44), L=(.34, -.10, -.46))
LOW_R, LOW_L = (-62, -30), (62, -28)


def stagger(m, L):
    """声が切れ、のけぞって 1 歩下がり、両膝が落ちる (0.60・0.68 秒)。刃の先が床に着き、うなだれて止まる (0.80〜2.05 秒。致命を入れられる)。左足から静かに立つ。"""
    T = scaled(L, 2.6)
    K, U = kneeling(m, 1), kneeling(m, .5)
    fr, fl = np.asarray(m.stance["footR"]), np.asarray(m.stance["footL"])
    mv = lambda n, *v: tuple(np.asarray(K[n], float) + v)
    up = rise(m, K, T, 2.02, 2.52)
    o = m.off
    body = dict(
        hips=T((.07, o("hips", 0, .05, .006)), (.18, o("hips", 0, .11, -.02)), (.34, o("hips", 0, .15, -.13)), (.58, (0, .13, -.47)), (.68, (0, .13, -.53)), (.78, (0, .15, -.515)), (1.0, K["hips"]), (1.45, mv("hips", .006, 0, .006)), (1.9, K["hips"]), (2.08, U["hips"]), (2.30, (0, .05, -.24)), (2.48, o("hips", 0, .01, -.04)), (2.6, None)),
        hips_rot=T((.07, (-9, -6, -2)), (.18, (-13, -8, -3)), (.36, (-5, -5, -2)), (.62, (6, 0, 0)), (.92, K["hips_rot"]), (1.45, mv("hips_rot", -1, 0, 1)), (1.9, K["hips_rot"]), (2.10, (18, 0, 0)), (2.34, (12, 0, 0)), (2.6, None)),
        spine=T((.08, (-20, -10, -5)), (.20, (-25, -12, -7)), (.38, (-14, -8, -5)), (.66, (18, 0, 0)), (.90, (34, 0, 0)), (1.06, K["spine"]), (1.50, mv("spine", -3, 0, 1)), (1.95, K["spine"]), (2.14, (24, 0, 0)), (2.38, (10, 0, 0)), (2.6, None)),
        head=T((.04, (24, 5, 7)), (.13, (-24, -8, -4)), (.27, (-28, -8, -6)), (.48, (-4, -4, 0)), (.76, (52, 0, 6)), (1.0, K["head"]), (1.55, mv("head", -4, 0, 1)), (2.0, K["head"]), (2.24, (30, 2, 6)), (2.6, None)),
        footR=[*T((.10, fr), (.21, fr + [-.01, .13, .05]), (.32, fr + [-.01, .24, 0]), (.46, fr + [0, .24, 0]), (.62, K["footR"])), *T(*up["footR"])], footL=[*T((.36, fl), (.50, (fl + K["footL"]) / 2 + [0, 0, .02]), (.66, K["footL"])), *T(*up["footL"])],
        footR_rot=[*T((.10, None), (.21, (18, -14, 0)), (.32, (14, -14, 0)), (.60, K["footR_rot"])), *T(*up["footR_rot"])], footL_rot=[*T((.06, (-5, 9, 0)), (.20, (-10, 9, 0)), (.34, (4, 9, 0)), (.66, K["footL_rot"])), *T(*up["footL_rot"])],
        kneeL=T((.36, None), (.66, K["kneeL"]), (2.1, K["kneeL"]), (2.5, None), (2.6, None)), kneeR=T((.36, None), (.6, K["kneeR"]), (2.1, K["kneeR"]), (2.5, None), (2.6, None)))
    wide = lambda s: (s * .54, -.16, -.02)
    hand = lambda s, S: T((0, None), (.04, None), (.13, wide(s)), (.28, (s * .56, -.04, -.08)), (.58, (s * .42, -.16, -.34)), (.80, LOW[S]), (2.06, LOW[S]), (2.36, (s * .30, -.10, -.54)), (2.6, None))
    return sweep(m, "stagger", L, body, T((.13, -58, 26), (.28, -74, 30), (.58, -66, -6), (.72, *LOW_R), (2.08, *LOW_R), (2.36, -24, -40)), T((.13, 58, 22), (.28, 74, 26), (.58, 66, -6), (.72, *LOW_L), (2.08, *LOW_L), (2.36, 30, -44)),
                 dict(handR=hand(-1, "R"), handL=hand(1, "L"), elbowR=T((0, None), (.14, (-.8, .6, -.6)), (.7, (-.9, .8, 0)), (2.1, (-.9, .8, 0)), (2.5, None), (2.6, None)), elbowL=T((0, None), (.14, (.8, .6, -.6)), (.7, (.9, .8, 0)), (2.1, (.9, .8, 0)), (2.5, None), (2.6, None))),
                 world=False, events={"knee": [.6, .68]})


def crit_victim_front(m, L):
    """両膝の姿勢のまま、顔を上げて刃を受ける (刺さり切るのは 0.55 秒)。両腕が開いて震え、抜かれて (1.25 秒) 前へのめる。両手の刃を床に突いて体を起こし、構えへ戻る。
    1.25 秒までは主人公と同じ時刻。その後だけ、長さに合わせて伸び縮みする。"""
    T = scaled(L, 2.4, PULL)
    K, U = kneeling(m, 1), kneeling(m, 0)
    mv = lambda P, n, *v: tuple(np.asarray(P[n], float) + v)
    up = rise(m, K, T, 1.70, 2.20)
    body = dict(
        hips=T((0, K["hips"]), (.30, mv(U, "hips", 0, -.02, .0)), (.47, mv(U, "hips", 0, -.03, .0)), (STAB, mv(U, "hips", 0, .025, .0)), (.66, mv(U, "hips", 0, .03, -.004)), (1.08, mv(U, "hips", 0, .025, -.006)), (PULL, mv(U, "hips", 0, -.07, -.01)), (1.44, mv(K, "hips", 0, -.04, .0)), (1.70, mv(K, "hips", 0, -.03, .02)), (1.96, (0, .04, -.26)), (2.18, m.off("hips", 0, .01, -.05)), (2.4, m.stance["hips"])),
        hips_rot=T((0, K["hips_rot"]), (.30, (4, 0, 0)), (.47, (2, 0, 0)), (STAB, (7, 0, 0)), (.66, (8, 0, 0)), (1.08, (8, 0, 0)), (PULL, (14, 0, 0)), (1.44, (22, 0, 0)), (1.70, (22, 0, 0)), (1.98, (12, 0, 0)), (2.4, m.stance["hips_rot"])),
        spine=T((0, K["spine"]), (.32, (4, 0, -1)), (.47, (0, 0, -1)), (STAB + .01, (16, 0, -2)), (.68, (20, -2, -4)), (.88, (15, -2, -5)), (1.08, (18, -2, -5)), (PULL, (20, 0, 0)), (1.44, (36, 0, 2)), (1.72, (32, 0, 2)), (2.02, (12, 1, 1)), (2.4, m.stance["spine"])),
        head=T((0, K["head"]), (.32, (4, 0, 4)), (.48, (-6, 0, 3)), (.54, (-10, 0, 2)), (.64, (30, -4, -3)), (.84, (-8, -4, -6)), (1.08, (-14, -3, -7)), (1.20, (-6, 0, 0)), (PULL + .06, (18, 0, 2)), (1.50, (58, 0, 6)), (1.78, (50, 2, 8)), (2.08, (26, 4, 8)), (2.4, m.stance["head"])),
        **{k: T((0, K[k]), *v) for k, v in up.items()}, kneeL=T((0, K["kneeL"]), (1.8, K["kneeL"]), (2.2, None), (2.4, None)), kneeR=T((0, K["kneeR"]), (1.8, K["kneeR"]), (2.2, None), (2.4, None)))
    hand = lambda s, S: T((0, LOW[S]), (.40, (s * .36, -.10, -.46)), (.48, (s * .36, -.10, -.46)), (.60, (s * .58, -.14, -.06)), (.86, (s * .56, -.10, -.16)), (1.08, (s * .55, -.10, -.18)), (PULL, (s * .52, -.24, -.20)), (1.46, (s * .36, -.36, -.42)), (1.74, (s * .36, -.34, -.46)), (2.06, (s * .30, -.14, -.54)), (2.4, None))
    way = lambda s, q: T((0, s * 62, q), (.48, s * 66, q), (.60, s * 84, 20), (.86, s * 88, 4), (1.08, s * 86, 0), (PULL, s * 70, -6), (1.46, s * 40, -34), (1.74, s * 38, -36), (2.06, s * 24, -42))
    return sweep(m, "crit_victim_front", L, body, way(-1, -30), way(1, -28),
                 dict(handR=hand(-1, "R"), handL=hand(1, "L"), elbowR=T((0, (-.9, .8, 0)), (1.8, (-.9, .8, 0)), (2.2, None), (2.4, None)), elbowL=T((0, (.9, .8, 0)), (1.8, (.9, .8, 0)), (2.2, None), (2.4, None))),
                 world=False, ends=(False, True), events={"stab": STAB, "pull": PULL})


def death(m, L):
    """0.0 刃が粉になり、よろけて止まる。空いた両手を見て、1.0 胸の前で組み、上を向く。2.2 から後は、裾まで動かない (白く固まる)。構えへは戻らない。"""
    T = scaled(L, 3.0)
    o, fl, fr = m.off, np.asarray(m.stance["footL"]), np.asarray(m.stance["footR"])
    l1, r1 = np.array([.080, -.020, 0]), np.array([-.085, .010, 0])
    still = 2.2 * L / 3.0
    end = dict(hips=(0, .012, -.004), hips_rot=(-3, 0, 0), spine=(-9, 0, -1), head=(-34, 0, 3))
    hold = lambda k: [(1.86, end[k]), (3.0, end[k])]

    def freeze(rig, Gs, t):                                  # 揺れ骨も、2.0〜2.2 秒でゆっくり止める
        i0, i1 = int(np.searchsorted(t, still - .35)), int(np.searchsorted(t, still))
        names = [b for c in rig.chains.values() for b in c["bones"]]
        past = [{b: g[b] for b in names} for g in Gs]
        stop = (i0 + i1) // 2
        for i in range(i0, len(Gs)):
            u = min(1.0, (i - i0) / max(1, i1 - i0))
            x = i0 + (stop - i0) * (2 * u - u * u)
            for b in names:
                Gs[i][b] = past[min(int(round(x)), stop)][b]
    hand = lambda s, S: T((0, None), (.05, None), (.20, (s * .44, -.20, -.34)), (.46, (s * .30, -.38, -.34)), (.62, (s * .24, -.40, -.32)), (1.0, CLASP["hand" + S]), (3.0, CLASP["hand" + S]))
    return sweep(m, "death", L, dict(
        hips=T((.10, o("hips", 0, .05, -.01)), (.26, o("hips", 0, .06, -.06)), (.60, o("hips", 0, .02, -.05)), (1.0, o("hips", 0, .01, -.02)), *hold("hips")),
        hips_rot=T((.10, (-6, -5, -2)), (.28, (3, -3, 0)), (.62, (5, 0, 0)), (1.05, (2, 0, 0)), *hold("hips_rot")),
        spine=T((.11, (-14, -8, -4)), (.32, (10, -4, 0)), (.64, (15, 0, 1)), (1.10, (6, 0, 0)), *hold("spine")),
        head=T((.05, (22, 5, 7)), (.15, (-14, -5, 0)), (.40, (30, -3, 4)), (.70, (38, 0, 6)), (1.0, (26, 0, 5)), (1.45, (-20, 0, 4)), *hold("head")),
        footR=T((.10, fr), (.20, fr + [0, .07, .03]), (.30, fr + [0, .13, 0]), (.66, fr + [0, .13, 0]), (.80, (fr + r1) / 2 + [0, .06, .02]), (.94, r1), (3.0, r1)), footL=T((.74, fl), (.88, (fl + l1) / 2 + [0, 0, .02]), (1.02, l1), (3.0, l1)),
        footR_rot=T((.10, None), (.30, (8, -12, 0)), (.66, (8, -12, 0)), (.94, (0, -8, 0)), (3.0, (0, -8, 0))), footL_rot=T((.74, None), (1.02, (0, 8, 0)), (3.0, (0, 8, 0))),
        openR=T((0, (0,)), (.30, (.70,)), (.66, (.62,)), (1.0, (.22,)), (3.0, (.22,))), openL=T((0, (0,)), (.30, (.70,)), (.66, (.62,)), (1.0, (.30,)), (3.0, (.30,))),
    ), T((.20, -40, 10), (.62, 0, 40), (1.0, *CLASP_R), (3.0, *CLASP_R)), T((.20, 40, 10), (.62, 0, 40), (1.0, *CLASP_L), (3.0, *CLASP_L)),
        dict(handR=hand(-1, "R"), handL=hand(1, "L"), elbowR=T((0, None), (.9, CLASP["elbowR"]), (3.0, CLASP["elbowR"])), elbowL=T((0, None), (.9, CLASP["elbowL"]), (3.0, CLASP["elbowL"]))),
        world=False, ends=(True, False), relax=False, after=freeze, events={"clasp": round(1.0 * L / 3.0, 3), "still": round(still, 3)})


def intro(m, L):
    """0.0 背を向けて両膝をつき、手を組み、口を閉じて歌っている。2.0 主人公の胸の鐘が揺れ、声と息が止まり、顔が上がる。
    2.35 立ちながら振り向き、2.8 両腕を横へ広げる (奥へ通さない)。3.8 手から塩の刃が伸びる。5.0 構え。"""
    T = scaled(L, 5.0)
    K, s = kneeling(m, .45), m.stance
    K["head"] = (32, 0, 6)
    mv = lambda P, n, *v: tuple(np.asarray(P[n], float) + v)
    fl, fr = np.asarray(s["footL"]), np.asarray(s["footR"])
    kl, kr = np.asarray(K["footL"]), np.asarray(K["footR"])
    way = lambda ks: (lambda t: pchip(*zip(*T(*ks)), np.asarray(t, float)).reshape(len(t), -1))
    hip = way([(0, 180), (2.42, 180), (2.62, 170), (2.95, 96), (3.24, 20), (3.42, 0), (5, 0)])                               # 腰の向き (0 = 主人公)
    chest = way([(0, 0), (2.40, 0), (2.62, -12), (2.95, -22), (3.24, -10), (3.46, 0), (5, 0)])                              # 胸は、少し先に回る
    toeL = way([(0, 180), (2.44, 180), (2.56, 150), (2.86, 150), (3.0, 60), (3.10, 60), (3.24, 0), (5, 0)])
    toeR = way([(0, 180), (2.58, 180), (2.72, 120), (2.98, 120), (3.12, 30), (3.22, 30), (3.36, 0), (5, 0)])
    lift = lambda *at: way([(0, 0), *sorted(v for c in at for v in ((c - .07, 0), (c, .03), (c + .07, 0))), (5, 0)])
    upL, upR = lift(2.50, 2.93, 3.17), lift(2.65, 3.05, 3.29)

    def spin(ks, turn):                                     # 向きの分だけ、体の中心のまわりに回した位置
        f = way(ks)
        return lambda t: np.stack([rot(UP, np.radians(a)) @ q for a, q in zip(turn(t)[:, 0], f(t))])

    def foot(ks, turn, up):
        f = spin(ks, turn)
        return lambda t: f(t) + np.outer(up(t)[:, 0], UP)
    face = lambda ks, turn: (lambda t: way(ks)(t) + np.outer(turn(t)[:, 0], (0, 1, 0)))
    knee = lambda base, toe: (lambda t: np.stack([rot(UP, np.radians(-.6 * a)) @ np.asarray(base, float) for a in toe(t)[:, 0]]))
    breathe = [(.0, 0), (.55, 1), (1.05, 0), (1.55, 1), (1.98, .35), (2.3, .35)]                                             # 歌の息
    song = lambda P, n, d: [(t, mv(P, n, *(np.asarray(d) * w))) for t, w in breathe]
    body = dict(
        hips=spin([*song(K, "hips", (0, 0, .006)), (2.42, mv(K, "hips", 0, -.02, .03)), (2.62, (0, .03, -.30)), (2.86, (0, .02, -.06)), (3.4, (0, .015, .004)), (3.80, (0, .02, .006)), (4.05, (0, .02, -.01)), (4.35, m.off("hips", 0, .0, -.02)), (5, s["hips"])], hip),
        hips_rot=face([*song(K, "hips_rot", (-1, 0, 0)), (2.42, (14, 0, 0)), (2.62, (14, 0, 0)), (2.88, (2, 0, 0)), (3.46, (-3, 0, 0)), (4.05, (-3, 0, 0)), (4.5, (2, 0, 0)), (5, s["hips_rot"])], hip),
        spine=face([*song(K, "spine", (-4, 0, 0)), (2.10, mv(K, "spine", -5, 0, 2)), (2.42, (18, 0, 0)), (2.64, (15, 0, 0)), (2.92, (0, 0, 0)), (3.50, (-9, 0, 0)), (4.05, (-8, 0, 0)), (4.5, (4, 0, 0)), (5, s["spine"])], chest),
        head=face([*[(t, mv(K, "head", -4 * w, 0, 0)) for t, w in breathe[:4]], (1.98, (30, 0, 6)), (2.16, (-2, 0, 0)), (2.38, (-2, 0, 0)), (2.66, (14, -10, 2)), (2.95, (6, -16, 2)), (3.40, (2, 0, 2)), (4.05, (2, 0, 2)), (4.5, (10, 2, 4)), (5, s["head"])], hip),
        footL=foot([(0, kl), (2.40, kl), (2.58, fl), (5, fl)], toeL, upL), footR=foot([(0, kr), (2.54, kr), (2.74, fr), (5, fr)], toeR, upR),
        footL_rot=face([(0, K["footL_rot"]), (2.40, K["footL_rot"]), (2.58, s["footL_rot"]), (5, s["footL_rot"])], toeL), footR_rot=face([(0, K["footR_rot"]), (2.54, K["footR_rot"]), (2.74, s["footR_rot"]), (5, s["footR_rot"])], toeR),
        kneeL=knee(s["kneeL"], toeL), kneeR=knee(s["kneeR"], toeR),
        openR=T((0, (.22,)), (2.5, (.22,)), (2.85, (.85,)), (3.62, (.95,)), (3.80, (.10,)), (3.9, (0,)), (5, (0,))), openL=T((0, (.30,)), (2.5, (.30,)), (2.85, (.85,)), (3.62, (.95,)), (3.80, (.10,)), (3.9, (0,)), (5, (0,))),
        shrugR=T((0, (0, 0)), (3.4, (6, -8)), (4.05, (6, -8)), (4.6, (0, 0)), (5, (0, 0))), shrugL=T((0, (0, 0)), (3.4, (6, -8)), (4.05, (6, -8)), (4.6, (0, 0)), (5, (0, 0))))
    hand = lambda s_, S: T((0, CLASP["hand" + S]), (2.40, CLASP["hand" + S]), (2.62, (s_ * .10, -.34, -.24)), (2.86, (s_ * .36, -.34, -.24)), (3.20, (s_ * .60, -.16, -.10)), (3.52, (s_ * .68, -.05, -.05)), (4.10, (s_ * .68, -.05, -.04)), (4.50, (s_ * .48, -.16, -.34)), (5, None))
    blade = lambda s_, c: T((0, *c), (2.44, *c), (2.86, s_ * 40, 20), (3.40, s_ * 74, -4), (3.80, s_ * 76, -6), (4.12, s_ * 78, -6), (4.55, s_ * 40, -34))
    elbow = lambda s_: T((0, CLASP["elbowR" if s_ < 0 else "elbowL"]), (2.6, (s_ * .8, .1, -.8)), (3.4, (s_ * .6, .5, -1)), (4.2, (s_ * .6, .5, -1)), (4.8, None), (5, None))

    def cover(rig, Gs, t):                                  # ひざまずいている間、引き裾は始めの形のまま足を隠す (計算のままだと、息のたびに横へ滑って靴が出る)
        for c in (c for n, c in rig.chains.items() if n.startswith("Train")):
            first = {b: Gs[0][b][0] for b in c["bones"]}
            for g, x in zip(Gs, t):
                w = 1 - float(smoothstep(2.35 * L / 5, 2.65 * L / 5, x))
                if w <= 0:
                    break
                p = g[c["bones"][0]][1]
                for b in c["bones"]:
                    D = blend_rot(g[b][0], first[b], w)
                    g[b] = (D, p)
                    p = p + D @ (rig[b].tail - rig[b].head)
    return sweep(m, "intro", L, body, blade(-1, CLASP_R), blade(1, CLASP_L), dict(handR=hand(-1, "R"), handL=hand(1, "L"), elbowR=elbow(-1), elbowL=elbow(1)),
                 world=False, ends=(False, True), after=cover, events={"listen": round(2.0 * L / 5, 3), "blades": round(3.8 * L / 5, 3)})
