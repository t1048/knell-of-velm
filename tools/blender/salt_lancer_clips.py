"""塩の槍兵のクリップ 17。癖 MANNER と、待機・移動・ひるみ・跳びのき。技 4 つは salt_lancer_attacks.py、槍にすがる動き (崩れ・致命・起き上がり・死亡) は salt_lancer_hits.py。
時刻は data/moves/salt_lancer.json から読む。腕の値は、水平の胸の座標 (kov/shared.py の先頭)。

槍は両手で持つ。右手が石突きの側、左手が穂の側 (Manner.pole が正)。左手は柄に自動で付く。
"""
import numpy as np
from kov import evade, shared, shared_hits
from kov.clips import times
from kov.mathx import norm
from kov.polearm import go, strike
from kov.rig import Rig
import salt_lancer_hits as hits
from salt_lancer_attacks import HITBOX, Moves, NAMES as ATTACKS  # noqa: F401  (HITBOX は check_actor.py と build.py が読む)
from salt_lancer_model import BUILD, GRIP2, LANCE_TIP

# 半身に立ち、槍を右の腰から左の頭上へ斜めに構える。正面・横・後ろのどこから見ても、長い斜めの線になる。息は浅く、重心だけがゆっくり流れる (止まって見えると、塩の像と紛れる)
MANNER = shared.Manner(Rig(BUILD), hunch=9, crouch=.053, skew=-.9, head=(5, 6, -4), step=(-.215, .150), width=.120, toes=(4, -42), hang=(0, 0), loose=.10,
                       hold=dict(handR=(-.285, -.270, -.430), blade=norm([.52, -.40, .76]), elbowR=(-.8, .6, -.5), handL=(.10, -.50, -.10), shield=(.3, -.5, -.8), elbowL=(.9, .1, -.6)),
                       pole=GRIP2, tip=LANCE_TIP, sway=1.5, breath=.9, weight=1.0)
# 間合いを取る構え: 穂先を相手の胸の高さへ下ろし、腰を落とす。横へ回るときも下がるときも、穂先は相手から外れない
GUARD = MANNER.but(crouch=.098, hunch=11, head=(5, 3, -2), step=(-.225, .165), sway=.7,
                   hold=dict(MANNER.hold, handR=(-.310, .040, -.390), blade=norm([.22, -.90, .32]), elbowR=(-.8, .8, -.4)))
NAMES = ["idle", "walk_f", "run_f", "walk_b", "strafe_l", "strafe_r", "hit_light", "stagger", "crit_victim_front", "crit_victim_back", "rise", "death", *ATTACKS, "evade_b"]


def hit_light(L):
    """ひるみ。共通の動きのまま、左手の中で柄を滑らせる (滑らせないと、のけぞったときに左手が届かない)。"""
    clip = shared_hits.hit_light(MANNER, L)
    clip.ch["poleL"] = [(0, (1, GRIP2)), (.09 * L / .5, (1, GRIP2 - .14)), (.30 * L / .5, (1, GRIP2 - .10)), (L, (1, GRIP2))]
    return clip


def evade_b(L, hit):
    """連打から抜ける。左足で床を蹴り、右足を後ろへ伸ばして大きく 1 歩。槍は体の前に横にして、柄で受けられる形のまま跳ぶ。
    右足、左足の順に着いて腰を沈め、同時に穂先が左から正面へ回って止まる。終わりは、突きの引き始め (atk_thrust の 0.18 秒) に近い構え。"""
    m, move = MANNER, evade.back(2.2)
    f, fl, fr, a, b = go(move)[1], np.array(m.stance["footL"]), np.array(m.stance["footR"]), evade.LAND, evade.SECOND
    l1, r1 = fl + f, fr + f
    d = lambda n, *ks: [(t, m.off(n, *v)) for t, v in ks]
    clip = strike(m, "evade_b", L, dict(
        hips=d("hips", (.05, (0, .070, -.105)), (.10, (0, .105, -.050)), (.18, (0, .030, .030)), (.28, (0, .0, .020)), (11 / 30, (0, .045, -.065)), (b - .03, (0, .135, -.175)), (b + .035, (0, .125, -.160)), (L, (0, .035, -.055))),
        hips_rot=d("hips_rot", (.05, (6, -4, 0)), (.12, (12, -8, 0)), (.20, (4, -16, 2)), (11 / 30, (0, -20, 0)), (b - .02, (10, -14, -2)), (b + .05, (9, -10, -1)), (L, (3, -3, 0))),
        spine=d("spine", (.06, (10, 0, 0)), (.13, (13, 0, 0)), (.22, (2, 2, 0)), (11 / 30, (1, 2, 0)), (b - .01, (14, 4, 0)), (b + .05, (12, 4, 0)), (L, (4, 1, 0))),
        head=d("head", (.05, (8, 0, 0)), (.14, (-2, -4, 0)), (.30, (-4, -4, 2)), (b, (7, -4, 2)), (L, (1, -3, 2))),
        footR=[(2 / 30, fr), (.10, fr + f * .07 + [0, .03, .040]), (.20, fr + f * .42 + [0, .10, .110]), (.30, fr + f * .80 + [0, .03, .085]), (11 / 30, fr + f * .985 + [0, 0, .022]), (a, r1), (L, r1)],
        footR_rot=[(.04, (4, -42, 0)), (.10, (34, -40, 0)), (.20, (44, -40, 0)), (.32, (30, -42, 0)), (a, (24, -42, 0)), (b, (4, -42, 0)), (L, None)],
        footL=[(.10, fl), (4 / 30, fl + f * .10 + [0, 0, .045]), (.20, fl + f * .31 + [0, 0, .095]), (.30, fl + f * .67 + [0, 0, .090]), (a, fl + f * .93 + [0, 0, .035]), (b, l1), (L, l1)],
        footL_rot=[(.04, (4, 4, 0)), (.10, (46, 4, 0)), (.15, (54, 4, 0)), (.27, (22, 4, 0)), (a, (6, 4, 0)), (b, (8, 4, 0)), (b + .05, (0, 4, 0)), (L, None)],
        poleL=[(0, (1, GRIP2)), (.14, (1, .62)), (.30, (1, .62)), (b, (1, .52)), (L, (1, .56))],
    ), [(.07, 64, 30), (.14, 77, 12), (.27, 75, 8), (11 / 30, 48, 7), (b - .03, 22, 8), (b + .03, 14, 11), (L, 22, 22)],
        hands=dict(handR=[(0, None), (.07, (-.29, -.32, -.30)), (.14, (-.30, -.36, -.17)), (.28, (-.30, -.36, -.15)), (11 / 30, (-.31, -.26, -.22)), (b, (-.32, -.04, -.30)), (L, (-.305, -.08, -.38))],
                   elbowR=[(0, None), (.14, (-.9, .5, -.4)), (.28, (-.9, .5, -.4)), (b, (-.8, .8, -.3)), (L, (-.8, .7, -.4))], elbowL=[(0, None), (.14, (.8, .2, -.7)), (L, (.9, .2, -.6))]),
        lunge=move, ends=(True, False), weight=1.4, drag=.6, grain=30)
    return evade.from_hit(clip, hit)


def build(only=None):
    tm = times("salt_lancer")
    n, v = (lambda name: tm["clips"][name]["length"]), (lambda name: tm["clips"][name]["speed"])
    m, g = MANNER, GUARD
    moves = Moves(m, tm)
    make = {
        "idle": lambda: shared.idle(m, n("idle")),
        # 聖歌隊の行列。歩幅はそろい、上体も槍もほとんど揺れない
        "walk_f": lambda: shared.gait(m.but(sway=.7, crouch=.070), n("walk_f"), v("walk_f"), swing=(.015, 0)),
        # 槍を右の腰へ引き付け、穂先を前へ下ろして走る
        "run_f": lambda: shared.gait(m, n("run_f"), v("run_f"), "run_f", run=True, lean=11, swing=(.035, 0), arms=dict(handR=(-.315, .09, -.39), blade=norm([.20, -1, .22]), elbowR=(-.7, 1, -.3))),
        "walk_b": lambda: shared.gait(g, n("walk_b"), v("walk_b"), "walk_b", heading=180, lean=0, swing=(.010, 0),
                                      pitch=[(0, 26), (.25, 12), (.50, 2), (.80, -2), (1, 2), (1.15, 8), (1.45, 20), (1.75, 30), (1.93, 28)]),
        "strafe_l": lambda: shared.gait(g, n("strafe_l"), v("strafe_l"), "strafe_l", heading=90, hip_yaw=34, swing=(.008, 0)),
        "strafe_r": lambda: shared.gait(g, n("strafe_r"), v("strafe_r"), "strafe_r", heading=-90, hip_yaw=-34, swing=(.008, 0)),
        "hit_light": lambda: hit_light(n("hit_light")),
        "stagger": lambda: hits.stagger(m, n("stagger")),
        "crit_victim_front": lambda: hits.crit_front(m, n("crit_victim_front")),
        "crit_victim_back": lambda: hits.crit_back(m, n("crit_victim_back")),
        "rise": lambda: hits.rise(m, n("rise")),
        "death": lambda: hits.death(m, n("death")),
        **{k: getattr(moves, k) for k in ATTACKS},
        "evade_b": lambda: evade_b(n("evade_b"), hit_light(n("hit_light")))}
    return [make[k]() for k in NAMES if only is None or k in only]
