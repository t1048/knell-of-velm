"""沈王オルドレンのクリップ。待機・移動と、体の癖 (MANNER) をここに書く。技は oldren_attacks.py (1 段階目) と oldren_second.py (2 段階目と段階の変わり目)、崩れ・致命・登場・撃破は oldren_rites.py、剣を動かす道具は oldren_hold.py。
時刻は data/moves/oldren.json から読む。腕の値は、水平の胸の座標 (kov/shared.py の先頭)。

構え: 両手剣の先を右前の床に付けたまま片手で支え、左の素手は、寝台の子を寝かしつける高さに浮いている。体は動かず、息だけが大きい。
両手で握るときは poleL の割合を 1 にする (左手は GRIP2 の所へ付く)。
動きの共通の癖: 急がない。歩幅だけが広く、上体は揺れない。左手は、歩いても走っても、寝かしつける高さから下りない。

TRY は形を確かめる下見の動き (glb には入らない。kov/build.py に --try を付けたときだけ計算する): try_sweep 大薙ぎ (2 段階目の tide_sweep の元)
"""
import os
import sys

import numpy as np
from kov import shared
from kov.clips import times
from kov.mathx import norm, UP
from kov.polearm import strike
from kov.rig import Rig
import izel_hem
import oldren_rites as rites
import oldren_second as second
from oldren_attacks import HITBOX, NAMES as ATTACKS  # noqa: F401  (HITBOX は check_actor.py と build.py が読む)
from oldren_hold import heel
from oldren_model import BUILD, GRIP2, SWORD_TIP

izel_hem.use("oldren_model", ("Cloak", "Skirt"))
CLIPS = ["idle", "walk_f", "run_f", "strafe_l", "strafe_r", "stagger", "crit_victim_front", "death", "intro", "phase_change", *ATTACKS, *second.NAMES]
TRY = ["try_sweep"]
if "--try" in sys.argv:
    os.environ["OLDREN_TRY"] = "1"                          # 並行に計算する側 (solve_clips.py) にも伝わる
NAMES = CLIPS + (TRY if "OLDREN_TRY" in os.environ else [])

# まっすぐ立つ王の背に、重さだけが乗っている。頭は王冠の中へ垂れる
MANNER = shared.Manner(Rig(BUILD), hunch=10, crouch=.022, skew=.22, head=(17, -3, 4), step=(-.070, .075), width=.155, toes=(14, -22), hang=(0, 0), loose=0,
                       hold=dict(handR=(-.500, -.150, -.775), blade=norm([-.153, -.573, -.805]), elbowR=(-1, .15, -.1), handL=(.345, -.440, -.590), shield=(.10, -.28, 1), elbowL=(.95, .45, -.45)),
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


# ---------------------------------------------------------------- 移動
def quiet(c, share):
    """マントが受ける風を弱める (歩きでは、裾を床から離さない)。靴が大きいので、着くときのかかとと、蹴るときのつま先が床へ入る分だけ、足を上げる。"""
    c.wind = c.wind * share
    for S in "LR":
        way, turn = c.ch["foot" + S], c.ch[f"foot{S}_rot"]
        more = lambda p: heel(MANNER, p) * (1 - 1 / MANNER.k) + .032 * np.clip((p - 15) / 40, 0, 1)
        c.ch["foot" + S] = lambda t, way=way, turn=turn: way(t) + np.outer(more(turn(t)[:, 0]), UP)
    return c


def walk(L, v):
    """剣の先を床から少し浮かせて、右前へ低く提げる。頭の高さがほとんど変わらない、長い歩幅。"""
    return quiet(shared.gait(MANNER, L, v, swing=(.020, .012), land=-8, arms=dict(handR=(-.50, -.14, -.74), blade=norm([-.30, -.76, -.50]), elbowR=(-.8, .75, -.2))), .35)


def run(L, v):
    """走っても慌てない。上体を少しだけ前へ倒し、剣を右へ流して提げ、左手を相手へ差し出したまま、滑るように詰める。"""
    return quiet(shared.gait(MANNER, L, v, "run_f", run=True, lean=9, swing=(.030, .020), land=-7, lift=.16, kick=.26, arms=dict(handR=(-.56, -.02, -.70), blade=norm([-.66, -.52, -.38]), elbowR=(-.8, .75, -.1), handL=(.34, -.62, -.40))), .75)


def strafe(L, v, name, side):
    """横歩き。剣の先を相手へ向けて低く構え、腰から下だけが運ばれる。"""
    return quiet(shared.gait(MANNER, L, v, name, heading=90 * side, hip_yaw=44 * side, swing=(.010, .008), land=-8, arms=dict(handR=(-.42, -.40, -.60), blade=norm([.02, -.93, -.30]))), .35)


# ---------------------------------------------------------------- 下見 (形を確かめるためだけの動き)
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


def build(only=None):
    m, tm = MANNER, times("oldren")
    n, v = (lambda k: tm["clips"][k]["length"]), (lambda k: tm["clips"][k]["speed"])
    moves = second.Second(m, tm)
    make = {"idle": lambda: idle(n("idle")), "walk_f": lambda: walk(n("walk_f"), v("walk_f")), "run_f": lambda: run(n("run_f"), v("run_f")),
            "strafe_l": lambda: strafe(n("strafe_l"), v("strafe_l"), "strafe_l", 1), "strafe_r": lambda: strafe(n("strafe_r"), v("strafe_r"), "strafe_r", -1),
            **{k: (lambda k=k: getattr(rites, k)(m, n(k))) for k in ("stagger", "crit_victim_front", "death", "intro")},
            "phase_change": lambda: second.phase_change(m, n("phase_change")), **{k: getattr(moves, k) for k in [*ATTACKS, *second.NAMES]}, **{k: globals()[k] for k in TRY}}
    clips = [lying(make[k]()) for k in [*CLIPS, *TRY] if (k in NAMES if only is None else k in only)]
    for c in clips:                                         # 登場と撃破では剣が手を離れる。ほかのクリップにも剣の位置のキーを書き、途中で切り替わっても手へ戻るようにする
        c.free = ("WeaponR",)
    return clips
