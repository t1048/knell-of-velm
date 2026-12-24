"""沈王オルドレンの確認用の待機と、体の癖 (MANNER)。移動・崩れ・登場・技は CHR-22・23 が足す。

構え: 両手剣の先を右前の床に付けたまま片手で支え、左の素手は、寝台の子を寝かしつける高さに浮いている。体は動かず、息だけが大きい。
両手で握るときは poleL の割合を 1 にする (左手は GRIP2 の所へ付く)。

TRY は形を確かめる下見の動き (glb には入らない。kov/build.py に --try を付けたときだけ計算する):
  try_leap 跳び込み 9 m、try_sweep 大薙ぎ、try_brace 剣にすがる片膝、try_sit 背を向けて座った登場の始まり、try_walk 歩き
"""
import os
import sys

import numpy as np
from kov import shared
from kov.clips import times
from kov.mathx import frame, norm, rot, UP
from kov.polearm import strike
from kov.rig import Rig
import izel_hem
from oldren_model import BUILD, GRIP2, SWORD_BUTT, SWORD_TIP

izel_hem.use("oldren_model", ("Cloak", "Skirt"))
TRY = ["try_leap", "try_sweep", "try_brace", "try_sit", "try_walk"]
if "--try" in sys.argv:
    os.environ["OLDREN_TRY"] = "1"                          # 並行に計算する側 (solve_clips.py) にも伝わる
NAMES = ["idle"] + (TRY if "OLDREN_TRY" in os.environ else [])

# まっすぐ立つ王の背に、重さだけが乗っている。頭は王冠の中へ垂れる
MANNER = shared.Manner(Rig(BUILD), hunch=10, crouch=.022, skew=.22, head=(17, -3, 4), step=(-.070, .075), width=.155, toes=(14, -22), hang=(0, 0), loose=0,
                       hold=dict(handR=(-.500, -.150, -.775), blade=norm([-.16, -.60, -.77]), elbowR=(-1, .15, -.1), handL=(.345, -.440, -.590), shield=(.10, -.28, 1), elbowL=(.95, .45, -.45)),
                       pole=GRIP2, tip=SWORD_TIP, sway=.5, breath=1.6, weight=1.9)
MANNER.stance["poleL"] = (0, GRIP2)
MANNER.stance["openL"] = (.62,)


def m_first(m):
    """構えの姿勢の指示 (右手は構えの位置)。"""
    c = shared.act(m, "stand", 1.0, {}, loop=True).sample([0])
    return {k: v[0] for k, v in c.items()}


def planted(clip, m, tip, rounds=3):
    """剣の先を床の 1 点 tip に付けたままにする。手は体と一緒に動くので、剣の向きのほうを直す。"""
    t = np.linspace(0, clip.length, clip.frames)
    for _ in range(rounds):
        c, new = clip.sample(t), []
        for i in range(len(t)):
            g = m.solver.solve({k: v[i] for k, v in c.items()}, "arms")
            new.append(g["UpperChest"][0].T @ norm(np.asarray(tip, float) - g["WeaponR"][1]))
        clip.ch["blade"] = list(zip(t, new))
    return clip


def lying(clip):
    """マントと腰の布を、床の上に寝かせる。"""
    first, loop = clip.after, clip.loop

    def after(rig, Gs, t):
        if first:
            first(rig, Gs, t)
        izel_hem.lay(rig, Gs, t, loop)
    clip.after = after
    return clip


def idle(L):
    """大きく遅い息。吸う間 (0〜1.2 秒) に胸と顔が上がり、左手も、拍を取るように浮く。歌い出しそうな所で止まり (〜1.6)、声にならずに吐く。左手は何にも触れずに下りる。"""
    m, u = MANNER, L / 2.8
    air = shared.cyclic(L, [(a * u, v) for a, v in ((0, 0), (.35, .20), (1.18, 1), (1.58, .97), (2.25, .22), (2.62, .02))])
    a = lambda t, lag=0.0: air(np.asarray(t, float) - lag * u)[:, 0]
    w = 2 * np.pi / L

    def wave(key, breath, slow=(0, 0, 0), lag=0.0):
        base = np.asarray(m.stance[key], float)
        return lambda t: base + np.outer(a(t, lag), breath) + np.outer(np.sin(w * np.asarray(t)), slow)
    arm = lambda key, *d: (lambda t: np.asarray(m.hold[key], float) + np.outer(a(t, d[0]), d[1]))
    g = m.solver.solve(m_first(m), "arms")
    p, d = g["WeaponR"][1], norm(np.array([-.16, -.60, 0]))
    tip = p * [1, 1, 0] + d * np.sqrt(SWORD_TIP**2 - (p[2] - .012)**2) + UP * .012
    clip = shared.act(m, "idle", L, dict(
        hips=wave("hips", (0, -.006, .012), (.008, 0, 0)), hips_rot=wave("hips_rot", (-1.0, 0, 0), (0, .5, .4)),
        spine=wave("spine", (-5.5, 0, 0), (0, -.4, -.5), .02), head=wave("head", (-11.0, 1.5, -2.0), (0, .7, .3), .12),
        shrugR=lambda t: np.outer(a(t, .04), (5.0, -2)), shrugL=lambda t: np.outer(a(t, .05), (6.5, -2)),
        openL=lambda t: .62 + .22 * a(t, .10)[:, None],
    ), dict(handL=arm("handL", .16, (.004, -.018, .052)),
            shield=lambda t: norm(np.asarray(m.hold["shield"], float) + np.outer(a(t, .20), (0, .22, 0)))), loop=True, reach={"R": ([(0, 1)], [(0, p)])})      # 右手と剣は床に留まったまま、体だけが息で動く
    return planted(clip, m, tip)


# ---------------------------------------------------------------- 下見 (形を確かめるためだけの動き)
def _still(name, body, arms, reach=None, **kw):
    m = MANNER
    return shared.act(m, name, 1.0, {k: (lambda t, v=v: np.tile(np.asarray(v, float), (len(t), 1))) for k, v in body.items()}, {k: [(0, v)] for k, v in arms.items()}, loop=True,
                      reach={S: ([(0, 1)], [(0, p)]) for S, p in (reach or {}).items()}, **kw)


def try_brace():
    """片膝をつき、床に突いた剣に両手ですがる。"""
    m = MANNER
    hand, tip = np.array([-.06, -.72, 1.36]), np.array([.0, -1.76, .01])
    c = _still("try_brace", dict(hips=(0, .06, -.735), hips_rot=(16, 0, 0), spine=(20, 0, 0), head=(34, 0, 2), footL=(.20, -.42, 0), footR=(-.20, .56, 0), footR_rot=(46, -8, 0), kneeL=(.25, -1, 0), kneeR=(-.15, -1, 0), poleL=(1, GRIP2), openL=(0,), turnR=(0,)),
               dict(blade=norm(tip - hand), elbowR=(-1, .3, -.5), elbowL=(1, .3, -.5)), {"R": hand})
    return planted(c, m, tip)


def try_sit():
    """大鐘の下で、背を向けて座っている。剣は右の床に刺さったまま。"""
    c = _still("try_sit", dict(hips=(0, .10, -1.245), hips_rot=(-4, 0, 1), spine=(24, 2, 1), head=(34, 6, 5), footL=(.26, -.66, 0), footR=(-.10, -.50, 0), footR_rot=(0, -50, 0), kneeL=(.35, -1, .6), kneeR=(-1, -.5, .10), openL=(.7,), openR=(.7,), poleL=(0, GRIP2)),
               dict(blade=(.2, -1, 0), elbowR=(-1, .5, -.4), elbowL=(1, .4, -.4), shield=(.1, -.3, 1)), {"R": (-.46, -.42, .56), "L": (.27, -.50, .98)})

    def after(rig, Gs, t):
        b = rig["WeaponR"]
        y = norm([.05, .07, -1])
        for g in Gs:
            g["WeaponR"] = (frame(y, [1, .25, 0]) @ b.R.T, np.array([-1.02, .02, -.13]) - y * SWORD_TIP)
    c.after, c.free = after, ("WeaponR",)
    return c


def try_leap():
    """跳び込みの下見 (combat.md: 判定 1.20〜1.38、全長 2.7、9 m)。"""
    m, L, a, b, go = MANNER, 2.7, 1.20, 1.38, 7.4
    f, fl, fr = np.array([0, -go, 0]), np.array(MANNER.stance["footL"]), np.array(MANNER.stance["footR"])
    h = lambda *ks: [(t, None if v is None else m.off("hips", *v)) for t, v in ks]
    l1, r1 = fl + f + [.02, -.34, 0], fr + f + [-.04, .30, 0]
    c = strike(m, "try_leap", L, dict(
        hips=h((.30, (0, .06, -.16)), (.62, (0, .10, -.30)), (.72, (0, .02, -.16)), (.96, (0, -.05, .62)), (1.12, (0, -.05, .30)), (b - .06, (0, -.04, -.36)), (b + .10, (0, -.02, -.44)), (b + .55, (0, -.02, -.40)), (L - .30, (0, 0, -.10)), (L, None)),
        hips_rot=[(.60, (10, -10, 0)), (.95, (-4, -4, 0)), (1.14, (6, 0, 0)), (b, (26, 0, 0)), (b + .5, (26, 0, 0)), (L - .3, (6, 0, 0)), (L, None)],
        spine=[(.60, (6, -8, 0)), (.95, (-14, -4, 0)), (1.14, (-4, 0, 0)), (b, (34, 0, 0)), (b + .5, (34, 0, 0)), (L - .3, (8, 0, 0)), (L, None)],
        head=[(.60, (4, 0, 0)), (1.0, (14, 0, 0)), (b, (24, 0, 0)), (b + .5, (26, 0, 0)), (L, None)],
        footL=[(.70, fl), (.96, (fl + l1) / 2 + [0, 0, .85]), (1.10, l1 + [0, .10, .32]), (a + .02, l1), (L - .5, l1), (L - .38, (l1 + fl + f) / 2 + [0, 0, .05]), (L - .25, fl + f), (L, fl + f)],
        footR=[(.74, fr), (.98, (fr + r1) / 2 + [0, .25, .80]), (1.14, r1 + [0, .10, .30]), (a + .06, r1), (L - .75, r1), (L - .62, (r1 + fr + f) / 2 + [0, 0, .05]), (L - .50, fr + f), (L, fr + f)],
        footL_rot=[(.55, None), (.72, (38, 0, 0)), (.98, (30, 0, 0)), (1.14, (-14, 0, 0)), (a + .06, (0, 4, 0)), (L, None)], footR_rot=[(.55, None), (.76, (46, 0, 0)), (1.0, (52, 0, 0)), (1.16, (24, 0, 0)), (a + .10, (30, -8, 0)), (L - .75, (30, -8, 0)), (L - .5, None), (L, None)],
        poleL=[(0, (0, GRIP2)), (.30, (1, GRIP2)), (L - .55, (1, GRIP2)), (L - .15, (0, GRIP2))], openL=[(0, (.62,)), (.24, (.3,)), (.32, (0,)), (L - .5, (0,)), (L - .3, (.5,)), (L, (.62,))],
    ), [[(.30, -20, -20), (.62, -14, 70), (.95, -8, 128), (1.12, -4, 118), (a, 0, 62), (b, 0, -22), (b + .08, 0, -30), (b + .55, 0, -30), (L - .35, -10, -40)]],
        [(0, 0, 0), (.6, -90, .8), (b + .1, -90, .8), (L - .5, -90, 0), (L, 0, 0)],
        dict(handR=[(0, None), (.34, (-.20, -.62, -.45)), (.66, (-.10, -.50, .10)), (.95, (-.06, -.36, .56)), (1.12, (-.06, -.44, .54)), (a, (-.05, -.72, .30)), (b, (-.04, -.80, -.36)), (b + .55, (-.04, -.80, -.36)), (L - .32, (-.30, -.50, -.60)), (L, None)],
             elbowR=[(0, None), (.6, (-1, .2, -.4)), (b, (-1, .2, -.5)), (L, None)], elbowL=[(0, None), (.6, (1, .2, -.4)), (b, (1, .2, -.5)), (L, None)]),
        still=(a,), lunge=[.72, a, go])
    return c


def try_sweep():
    """潮の大薙ぎの下見 (判定 1.00〜1.28、全長 2.6)。右後ろから左後ろまで、腰の高さを薙ぐ。"""
    m, L, a, b, go = MANNER, 2.6, 1.00, 1.28, .9
    f, fl, fr, mid = np.array([0, -go, 0]), np.array(MANNER.stance["footL"]), np.array(MANNER.stance["footR"]), 1.14
    h = lambda *ks: [(t, None if v is None else m.off("hips", *v)) for t, v in ks]
    l1, r0 = fl + f + [.05, -.10, 0], fr + [-.06, .16, 0]
    return strike(m, "try_sweep", L, dict(
        hips=h((.30, (-.03, .10, -.08)), (a - .20, (-.10, .18, -.20)), (mid, (.01, -.05, -.21)), (b, (.06, -.09, -.21)), (b + .34, (.10, -.08, -.20)), (L - .4, (.04, 0, -.12)), (L, None)),
        hips_rot=[(.30, (6, -20, 0)), (a - .16, (9, -50, 3)), (mid - .03, (12, -4, 0)), (b, (12, 28, -2)), (b + .3, (12, 48, -3)), (L - .4, (8, 14, 0)), (L, None)],
        spine=[(.30, (10, -18, 0)), (a - .14, (12, -40, 3)), (mid, (14, -4, 0)), (b, (14, 28, -3)), (b + .3, (14, 40, -4)), (L - .4, (10, 8, 0)), (L, None)],
        head=[(.2, None), (a - .1, (10, -4, 2)), (b, (12, 8, 0)), (b + .3, (16, 34, 2)), (L - .4, (16, 6, 3)), (L, None)],
        footL=[(a - .10, fl), (a - .01, (fl + l1) / 2 + [0, 0, .09]), (a + .08, l1), (L - .5, l1), (L - .38, (l1 + fl + f) / 2 + [0, 0, .04]), (L - .26, fl + f), (L, fl + f)],
        footR=[(.12, fr), (.24, (fr + r0) / 2 + [0, 0, .04]), (.36, r0), (b - .05, r0 + [.04, -.06, 0]), (b + .14, (r0 + fr + f) / 2 + [0, 0, .07]), (b + .30, fr + f), (L, fr + f)],
        footR_rot=[(.12, None), (.36, (0, -46, 0)), (a, (12, -42, 0)), (b, (40, -14, 0)), (b + .30, None), (L, None)],
        poleL=[(0, (0, GRIP2)), (.32, (1, GRIP2)), (L - .5, (1, GRIP2)), (L - .12, (0, GRIP2))], openL=[(0, (.62,)), (.26, (.3,)), (.34, (0,)), (L - .45, (0,)), (L - .25, (.5,)), (L, (.62,))],
    ), [[(.34, -60, -10), (a - .20, -150, 6), (a - .05, -156, 5), (a, -126, 0), (mid, -14, -6), (b, 78, -7), (b + .14, 118, -8), (b + .36, 132, -22), (L - .5, 80, -30), (L - .28, 0, -46)]],
        [(0, 0, 0), (a - .20, 0, .8), (b + .1, 0, .8), (b + .4, 0, 0), (L, 0, 0)],
        dict(handR=[(0, None), (.34, (-.36, -.50, -.45)), (a - .16, (-.48, -.52, -.26)), (mid, (-.16, -.76, -.32)), (b, (-.12, -.74, -.32)), (b + .3, (-.04, -.76, -.36)), (L - .30, (-.30, -.56, -.60)), (L, None)],
             elbowR=[(0, None), (a - .15, (-.9, .3, -.3)), (mid, (-.8, .2, -.7)), (b + .3, (-.7, .1, -.8)), (L, None)], elbowL=[(0, None), (a - .15, (.7, .3, -.8)), (mid, (.8, .3, -.6)), (b + .3, (.8, .5, -.4)), (L, None)]),
        still=(a,), lunge=[a - .06, a + .20, go])


def try_walk():
    """歩きの下見。剣の先を右の後ろへ引きずらず、低く提げる。"""
    c = shared.gait(MANNER, 1.1, 1.6, "try_walk", swing=(.02, .02), arms=dict(handR=(-.50, -.10, -.76), blade=norm([-.34, -.72, -.50])))
    c.wind = c.wind * .35
    return c


def build(only=None):
    tm = times("oldren")
    make = {"idle": lambda: idle(tm["clips"]["idle"]["length"]), **{n: globals()[n] for n in TRY}}
    clips = [lying(make[n]()) for n in ["idle", *TRY] if (n in NAMES if only is None else n in only)]
    if "OLDREN_TRY" in os.environ:                          # 剣の位置をキーに書く try_sit の後でも、剣が手に戻るように
        for c in clips:
            c.free = ("WeaponR",)
    return clips
