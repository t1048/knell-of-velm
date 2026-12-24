"""潮起きの兵のクリップ 17。癖 MANNER と、移動・盾・被弾・起き上がり・死亡。技 3 つは risen_soldier_attacks.py。
時刻は data/moves/risen_soldier.json から読む。腕の値は、水平の胸の座標 (kov/shared.py の先頭)。
"""
import numpy as np
from kov import shared, shared_hits
from kov.clips import times
from kov.mathx import norm
from kov.rig import Rig
from risen_soldier_attacks import HITBOX, Moves, NAMES as ATTACKS  # noqa: F401  (HITBOX は check_actor.py と build.py が読む)
from risen_soldier_model import BUILD, EDGE, SWORD_TIP

HEAP_L = (.52, -.55, .16)                # 致命の後、盾を置く手の位置
# 背筋を伸ばして立つ番兵。剣は右肩の前に立て、盾は体の左前に立てる。塩の重さで、わずかに左へ傾く
MANNER = shared.Manner(Rig(BUILD), hunch=6, crouch=.030, skew=.30, head=(5, 0, 5), step=(-.125, .095), width=.125, toes=(8, -26), hang=(0, 0), loose=.12, drag=(.25, 0),
                       hold=dict(handR=(-.290, -.235, -.395), blade=norm([-.14, -.24, 1]), elbowR=(-.45, .8, -.7), handL=(.030, -.335, -.400), shield=(.26, -1, .02), elbowL=(1, .10, -.5)),
                       limp=dict(blade=(.04, -.80, -.55), elbowR=(-.7, .7, 0), shield=(.90, -.45, .10), elbowL=(.7, .7, 0)),
                       upright=(0, .12, 1), slack=.30, lay=(.50, 0, 1), edge=EDGE, rest=dict(heap=((-.58, -.59, .095), HEAP_L), fall=((-.49, -.71, .095), (.68, -.40, .16))),
                        tip=SWORD_TIP, sway=.95, breath=1.2, weight=1.2)
# 盾の構え: 盾の陰へ胴を入れ、剣を引いて前へ向ける。横へ回る・下がるときも、この構えのまま
GUARD = MANNER.but(hunch=17, upright=(0, .38, 1), crouch=.085, head=(9, 0, 2), step=(-.200, .135), width=.140,
                   hold=dict(handR=(-.335, -.060, -.365), blade=norm([.14, -1, .20]), elbowR=(-.5, 1, -.5), handL=(-.070, -.350, -.250), shield=(.07, -1, .03), elbowL=(1, -.05, -.45)))
NAMES = ["idle", "walk_f", "run_f", "walk_b", "strafe_l", "strafe_r", "guard_idle", "guard_hit", "hit_light", "stagger", "crit_victim_front", "crit_victim_back", "rise", "death", *ATTACKS]


def guard_hit(L):
    """盾で受ける。盾が胸まで押し込まれ、上の縁が手前へ倒れる。後ろ足で踏ん張り、押し返して構えへ戻る。足は動かない。"""
    m, u = GUARD, L / .4
    d = lambda name, *ks: [(a * u, None if v is None else m.off(name, *v)) for a, v in ks]
    raw = lambda *ks: [(a * u, v) for a, v in ks]
    return shared.act(m, "guard_hit", L, dict(
        hips=d("hips", (.05, (-.01, .075, -.025)), (.11, (-.01, .080, -.045)), (.24, (0, .025, -.020)), (.4, (0, 0, 0))),
        hips_rot=d("hips_rot", (.05, (-6, 5, 0)), (.11, (-3, 5, 0)), (.24, (2, -1, 0)), (.4, (0, 0, 0))),
        spine=d("spine", (.055, (-11, 5, 2)), (.12, (-6, 5, 2)), (.25, (4, -1, 0)), (.4, (0, 0, 0))),
        head=d("head", (.035, (-4, 0, 0)), (.09, (9, 2, 2)), (.24, (3, 0, 0)), (.4, (0, 0, 0))),
        footR_rot=raw((.05, (8, -28, 0)), (.16, (0, -27, 0)), (.4, None)),
    ), dict(handL=raw((0, None), (.045, (-.020, -.235, -.255)), (.11, (-.020, -.240, -.275)), (.25, (-.070, -.375, -.245)), (.4, None)),
            gripL=raw((0, None), (.045, (.04, .30, 1)), (.11, (.03, .20, 1)), (.25, None), (.4, None)),
            handR=raw((0, None), (.06, (-.355, .0, -.35)), (.13, (-.35, .0, -.38)), (.4, None))), loose=0, weight=1.6)


def rise(L):
    """致命に耐えて起き上がる。伏せた体の横から盾を起こして下の縁を床に突き、それにすがって左足、右足の順に立つ。
    立ち切る前から、盾は体の前にある。民の wake と違い、頭は先に上がって相手を見る。"""
    m, u, H = MANNER, L / 1.4, shared_hits.heap(MANNER)
    t = lambda *ks: [(a * u, v) for a, v in ks]
    fl, fr = np.array(m.stance["footL"]), np.array(m.stance["footR"])
    kl, kr = np.array(H["footL"]), np.array(H["footR"])
    down = shared_hits.rest_hands(m, 0, .1, L)
    dr, dl = down["R"][1][0][1], down["L"][1][0][1]
    return shared.act(m, "rise", L, dict(
        hips=t((.10, H["hips"]), (.30, (.02, .12, -.60)), (.50, (.02, .07, -.50)), (.72, (.02, .05, -.37)), (.95, (.015, .05, -.20)), (1.18, m.off("hips", 0, .01, -.03)), (1.4, None)),
        hips_rot=t((.10, H["hips_rot"]), (.30, (48, 4, 5)), (.50, (30, 6, 5)), (.72, (24, 4, 4)), (.95, (18, 2, 3)), (1.18, (6, 2, 1)), (1.4, None)),
        spine=t((.08, H["spine"]), (.28, (46, -4, 4)), (.50, (34, -6, 2)), (.72, (32, -4, 0)), (.95, (26, -3, -2)), (1.20, (10, -3, -2)), (1.4, None)),
        head=t((.04, H["head"]), (.20, (92, 8, 10)), (.42, (34, 2, 8)), (.72, (18, 0, 7)), (1.0, (14, 0, 6)), (1.4, None)),
        footL=t((.36, kl), (.48, (kl + fl) / 2 + [.02, 0, .05]), (.60, fl + [.01, -.02, 0]), (1.10, fl + [.01, -.02, 0]), (1.18, fl + [0, -.01, .01]), (1.26, fl), (1.4, fl)),
        footL_rot=t((.30, H["footL_rot"]), (.48, (30, 8, 0)), (.60, (0, 8, 0)), (1.4, None)),
        footR=t((.72, kr), (.87, (kr + fr) / 2 + [-.02, 0, .035]), (1.0, fr), (1.4, fr)),
        footR_rot=t((.30, H["footR_rot"]), (.72, (70, -14, 0)), (.87, (40, -20, 0)), (1.0, (12, -24, 0)), (1.12, None), (1.4, None)),
        kneeL=t((.2, H["kneeL"]), (.60, (.25, -1, 0)), (1.0, None), (1.4, None)), kneeR=t((.5, H["kneeR"]), (.90, (-.35, -1, 0)), (1.15, None), (1.4, None)),
    ), dict(shield=t((0, None), (.08, None), (.20, (.1, -.5, .9)), (.32, (0, -1, .35)), (.44, (0, -1, .05)), (.80, None), (1.4, None)), gripL=t((0, (0, 0, 0)), (.32, (0, 0, .1)), (.46, None), (1.4, None))),
        start=H, hang=[(0, 1, 1), (.10 * u, 1, 1), (.45 * u, 1, 0), (.70 * u, .8, 0), (1.05 * u, 0, 0), (L, 0, 0)],
        reach=dict(R=(t((0, 1), (.30, 1), (.60, 0), (1.4, 0)), [(0, dr)]),
                   L=(t((0, 1), (.90, 1), (1.20, 0), (1.4, 0)), t((0, dl), (.08, dl), (.20, (.34, -.60, .22)), (.32, (.17, -.58, .45)), (.44, (.12, -.56, .62)), (.90, (.09, -.47, .62)), (1.10, (.06, -.38, .80))))),
        loose=t((0, 0), (1.4, 0)), weight=1.5)


def build(only=None):
    tm = times("risen_soldier")
    n, v = (lambda name: tm["clips"][name]["length"]), (lambda name: tm["clips"][name]["speed"])
    m, g = MANNER, GUARD.but(sway=.6, breath=1.0)
    moves = Moves(m, tm)
    make = {
        "idle": lambda: shared.idle(m, n("idle")),
        # 行進。歩幅はそろい、上体は揺れない。左足だけ、塩の重さで少し遅れて落ちる
        "walk_f": lambda: shared.gait(m.but(crouch=.052), n("walk_f"), v("walk_f"), swing=(.035, .008)),
        # 盾を前に立てたまま、剣を腰だめに前へ向けて走る
        "run_f": lambda: shared.gait(m.but(upright=(0, .34, 1)), n("run_f"), v("run_f"), "run_f", run=True, lean=12, swing=(.06, .012),
                                     arms=dict(handR=(-.335, .0, -.36), blade=norm([.10, -1, .26]), elbowR=(-.5, 1, -.5), handL=(-.01, -.34, -.32))),
        "walk_b": lambda: shared.gait(g, n("walk_b"), v("walk_b"), "walk_b", heading=180, lean=0, swing=(.015, .005),
                                      pitch=[(0, 26), (.25, 12), (.50, 2), (.80, -2), (1, 2), (1.15, 8), (1.45, 20), (1.75, 30), (1.93, 28)]),
        "strafe_l": lambda: shared.gait(g, n("strafe_l"), v("strafe_l"), "strafe_l", heading=90, hip_yaw=34, swing=(.012, .004)),
        "strafe_r": lambda: shared.gait(g, n("strafe_r"), v("strafe_r"), "strafe_r", heading=-90, hip_yaw=-34, swing=(.012, .004)),
        "guard_idle": lambda: shared.idle(g, n("guard_idle"), "guard_idle"),
        "guard_hit": lambda: guard_hit(n("guard_hit")),
        "hit_light": lambda: shared_hits.hit_light(m.but(weight=.80), n("hit_light")),          # 盾に隠れても分かるよう、大きめに
        "stagger": lambda: shared_hits.stagger(m, n("stagger")),
        "crit_victim_front": lambda: shared_hits.crit_victim(m, n("crit_victim_front")),
        "crit_victim_back": lambda: shared_hits.crit_victim(m, n("crit_victim_back"), back=True),
        "rise": lambda: rise(n("rise")),
        "death": lambda: shared_hits.death(m, n("death")),
        **{k: getattr(moves, k) for k in ATTACKS}}
    return [make[k]() for k in NAMES if only is None or k in only]
