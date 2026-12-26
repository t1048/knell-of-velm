"""灯持ちのクリップ 14。癖 MANNER と、待機・移動・被弾・跳びのき・致命・起き上がり・死亡。技 3 つは lantern_bearer_attacks.py。
どの動きでも、体より先に提灯を守る: 提げた左手は、よろけても刺されても床へ落とさない。揺れるのは提灯のほう。
腕の値は、水平の胸の座標 (kov/shared.py の先頭)。左手の道筋だけは、体の中心から見た世界の位置。時刻は data/moves/lantern_bearer.json。
"""
import numpy as np
from kov import evade, shared, shared_hits
from kov.clips import times
from kov.polearm import go
from kov.rig import Rig
from lantern_bearer_attacks import HAND, HITBOX, Moves, NAMES as ATTACKS  # noqa: F401  (HITBOX は check_actor.py と build.py が読む)
from lantern_bearer_lamp import STAND, carry, swing
from lantern_bearer_model import BUILD

MANNER = shared.Manner(Rig(BUILD), hunch=34, crouch=.045, skew=.35, head=(14, 4, 9), step=(-.105, .085), width=.115, toes=(12, -20), hang=(0, 0), loose=.12, drag=(0, .30),
                       hold=dict(handL=(.640, -.170, .050), shield=(0, 0, 1), elbowL=(.25, .75, -.75), handR=(-.225, -.255, -.455), blade=(.25, -1, .10), elbowR=(-1, .5, -.55)),
                       tip=.17, sway=1.4, breath=1.6, weight=.9)
NAMES = ["idle", "walk_f", "run_f", "walk_b", "hit_light", "stagger", "crit_victim_front", "crit_victim_back", "rise", "death", *ATTACKS, "evade_b"]
KNEEL_L = np.array([.500, -.430, STAND + .004])             # 崩れた後も提灯を立てておく左手の位置 (底が床に着く)


def idle(L):
    """塔の鐘を聞こうと首をかしげて待つ。重い息で背が上下し、体は左右へ揺れるが、掲げた手は止まっている。"""
    m, w = MANNER, 2 * np.pi / L

    def wave(key, a1, a2=(0, 0, 0), lag=0.0):
        base = np.asarray(m.stance[key], float)
        return lambda t: base + np.outer(np.sin(w * np.asarray(t) - lag), a1) + np.outer(np.sin(2 * w * np.asarray(t) - 2 * lag + .9), a2)
    return shared.act(m, "idle", L, dict(
        hips=wave("hips", (.012, .004, -.006), (.003, 0, -.002)), hips_rot=wave("hips_rot", (.8, 1.4, .9), (0, .3, 0), .3), spine=wave("spine", (-3.0, -1.0, -1.0), (-1.2, 0, .4), .15),
        head=wave("head", (1.6, 2.4, 1.2), (.4, .8, .6), .95), shrugR=lambda t: np.outer(np.sin(w * t - .25), (3.0, 0)), shrugL=lambda t: np.outer(np.sin(w * t - .4), (1.0, 0)),
        openR=lambda t: .42 + .06 * np.sin(w * np.asarray(t) - 1.1)[:, None],
    ), loop=True, loose=.15, reach=dict(L=([(0, 1), (L, 1)], [(0, HAND)])), wind=(.35, .10, 0))


def gait(name, L, speed, at, bob, surge=.03, wind=1.0, **kw):
    """歩き・走り。提灯の手は体の揺れを受けず、1 周に 1 回だけ、ゆっくり上下する (遠くから見える灯の動き)。at = 手の位置 (体の中心から見た世界)。"""
    c = shared.gait(MANNER.but(sway=1.1), L, speed, name, **kw)
    c.wind = c.wind * wind                                   # 長い裾は風を受けやすい。下がるときは弱める
    t, w = np.linspace(0, L, int(round(L * 60)) + 1), 2 * np.pi / L
    path = np.asarray(at) + np.outer(np.sin(w * t - .5), (0, 0, bob)) + np.outer(np.cos(w * t - .9), (0, -surge, 0))
    path[-1] = path[0]
    return carry(MANNER, c, list(zip(t, path)))


def hit_light(L):
    """ひるみ。のけぞっても、提灯の手は横へ逃がして体から離す。灯だけが大きく揺れる。"""
    u = L / .5
    return carry(MANNER, shared_hits.hit_light(MANNER, L), [(0, HAND), (.07 * u, HAND + [.02, .13, .06]), (.15 * u, HAND + [0, .12, -.02]), (.30 * u, HAND + [0, -.03, -.03]), (L, HAND)])


def evade_b(L, hit):
    """連打から抜ける。提灯を体の後ろへかばい、右肩を相手へ向けてひねりながら、重い右足で床を押して下がる。右手は火と相手の間に出す。
    左足、右足の順に着き、腰が沈む。前へ置いていかれた提灯が、止まった体を追い越して後ろへ振れ、手だけが元の高さへ戻る。"""
    m, move = MANNER, evade.back(2.2)
    (root, f), fl, fr, a, b = go(move), np.array(m.stance["footL"]), np.array(m.stance["footR"]), evade.LAND, evade.SECOND
    l1, r1 = fl + f, fr + f
    d = lambda *ks: [(t, m.off("hips", *v)) for t, v in ks]
    clip = shared.act(m, "evade_b", L, dict(
        root=root,
        hips=d((.05, (0, .060, -.105)), (.10, (.010, .090, -.060)), (.19, (.015, .010, .045)), (.29, (.020, .0, .030)), (11 / 30, (.020, .040, -.055)), (b - .02, (.020, .125, -.160)), (b + .04, (.012, .110, -.145)), (L, (0, .025, -.045))),
        hips_rot=[(.06, (13, 12, 2)), (.14, (15, 28, 3)), (.28, (8, 38, 4)), (11 / 30, (10, 34, 2)), (b - .01, (20, 22, -2)), (b + .05, (18, 16, -1)), (L, m.off("hips_rot", 3, 3, 0))],
        spine=[(.07, (34, 8, -2)), (.15, (31, 20, -4)), (.30, (22, 24, -4)), (.38, (25, 20, -2)), (b, (33, 12, -4)), (b + .05, (32, 9, -4)), (L, m.off("spine", 4, 2, 0))],
        head=[(.05, (12, 4, 6)), (.15, (22, -8, 4)), (.30, (10, -10, 8)), (b, (26, -4, 8)), (L, m.off("head", 2, -2, 0))],
        footL=[(2 / 30, fl), (.10, fl + f * .07 + [.01, .03, .035]), (.20, fl + f * .43 + [.03, .08, .120]), (.30, fl + f * .81 + [.02, .03, .105]), (11 / 30, fl + f * .985 + [0, 0, .020]), (a, l1), (L, l1)],
        footL_rot=[(.04, (6, 12, 0)), (.10, (34, 14, 0)), (.20, (40, 24, 0)), (.32, (26, 22, 0)), (a, (22, 14, 0)), (b, (4, 12, 0)), (L, None)],
        footR=[(.10, fr), (4 / 30, fr + f * .10 + [0, 0, .035]), (.20, fr + f * .31 + [0, 0, .085]), (.30, fr + f * .66 + [0, 0, .080]), (a, fr + f * .93 + [0, 0, .022]), (b, r1), (L, r1)],
        footR_rot=[(.04, (8, -20, 0)), (.10, (46, -18, 0)), (.15, (54, -16, 0)), (.27, (34, -10, 0)), (a, (20, -16, 0)), (b, (12, -20, 0)), (b + .06, (4, -20, 0)), (L, None)],
        shrugR=[(0, (0, 0)), (.16, (12, 14)), (.32, (10, 12)), (L, (0, 0))], shrugL=[(0, (0, 0)), (.18, (6, -12)), (.36, (4, -8)), (L, (0, 0))],
        openR=[(0, (.42,)), (.12, (.95,)), (a, (.9,)), (L, (.42,))],
    ), dict(handR=[(0, None), (.14, (-.40, -.33, -.12)), (.27, (-.48, -.27, -.02)), (11 / 30, (-.47, -.28, -.06)), (b, (-.34, -.31, -.30)), (L, None)],
            blade=[(0, None), (.12, (-.1, -.35, .9)), (.27, (-.25, -.15, .95)), (.38, (-.25, -.2, .95)), (b + .01, (.0, -.6, .8)), (L, None)], elbowR=[(0, None), (.14, (-.8, .5, -.8)), (.34, (-.8, .5, -.8)), (L, None)],
            elbowL=[(0, None), (.16, (.5, .7, -.6)), (.32, (.6, .6, -.4)), (b - .03, (.8, .5, .35)), (b + .06, (.8, .5, .3)), (L, None)]),
        reach=dict(L=([(0, 1), (L, 1)], [(0, HAND), (.07, (.660, -.150, 1.360)), (.16, (.600, .0, 1.220)), (.29, (.550, .110, 1.160)), (11 / 30, (.590, .060, 1.130)), (b, (.680, -.130, 1.190)), (L, HAND + [-.015, .03, -.05])])),
        loose=0, weight=1.4, drag=.25, after=swing(4.5, 44, home=(.86, 1.0), first=(hit, evade.HIT)))
    return evade.from_hit(clip, hit)


def stagger(L):
    """よろけ。右腕も首も垂れるのに、提灯だけは床に着く前に持ちこたえる。"""
    u, low = L / 2.6, np.array([.560, -.300, .985])
    return carry(MANNER, shared_hits.stagger(MANNER, L), [(0, HAND), (.10 * u, (.66, -.10, 1.55)), (.24 * u, (.66, .04, 1.50)), (.50 * u, (.62, -.06, 1.16)), (.80 * u, low), (1.25 * u, low + [.03, .02, -.03]), (1.75 * u, low + [-.02, 0, .01]), (2.02 * u, low), (2.42 * u, HAND + [0, .02, -.03]), (L, HAND)])


def crit(L, back):
    """致命を受ける。右手は刃をつかみ、左手は提灯を刃と主人公から遠い所へ逃がす。崩れるときは、先に提灯を床へ立てる。"""
    m = MANNER.but(hold={k: v for k, v in MANNER.hold.items() if k in ("handL", "shield", "elbowL")}, hang=(1, 0))
    c = shared_hits.crit_victim(m, L, back=back)
    if not back:                                             # 深い頭巾が主人公の兜に当たらないよう、刺さっている間は胸を起こし、顔を提灯の側へ背ける
        for name, d in (("spine", (-9, 0, 0)), ("head", (-6, 26, 6))):
            c.ch[name] = [(t, np.asarray(v, float) + d if .56 < t < 1.2 else v) for t, v in c.ch[name]]
    q = lambda t: 1.25 + (t - 1.25) * (L - 1.25) / 1.15
    first = [(0, HAND), (.46, HAND + [0, .02, 0]), (.58, (.64, -.14, 1.46)), (.86, (.64, -.10, 1.50))] if back else [(0, (.560, -.260, .985)), (.40, (.64, -.02, 1.22)), (.56, (.62, .06, 1.26)), (.70, (.62, .05, 1.20))]
    last = np.array(first[-1][1])
    return carry(MANNER, c, [*first, (1.08, last), (1.26, last + [0, -.08, -.04]), (q(1.46), (.60, -.22, 1.00)), (q(1.66), KNEEL_L + [.03, .02, .05]), (q(1.80), KNEEL_L), (L, KNEEL_L)])


def rise(L):
    """致命に耐えて起き上がる。まず提灯を持ち上げ、灯が戻るのを見てから、右手で膝を押して立つ。"""
    m, u, H = MANNER, L / 1.4, shared_hits.heap(MANNER)
    t = lambda *ks: [(a * u, v) for a, v in ks]
    fl, fr = np.array(m.stance["footL"]), np.array(m.stance["footR"])
    kl, kr = np.array(H["footL"]), np.array(H["footR"])
    dr = shared_hits.rest_hands(m, 0, .1, L)["R"][1][0][1]
    return shared.act(m, "rise", L, dict(
        hips=t((.10, H["hips"]), (.30, (.02, .12, -.58)), (.50, (.02, .08, -.47)), (.72, (.02, .06, -.31)), (.95, (.015, .05, -.16)), (1.18, m.off("hips", 0, .01, -.03)), (1.4, None)),
        hips_rot=t((.10, H["hips_rot"]), (.30, (46, 6, 5)), (.50, (32, 8, 5)), (.72, (28, 4, 4)), (.95, (22, 2, 3)), (1.18, (13, 3, 1)), (1.4, None)),
        spine=t((.08, H["spine"]), (.28, (46, 0, 4)), (.50, (38, 0, 2)), (.72, (40, -4, 0)), (.95, (36, -3, -2)), (1.20, (27, -3, -2)), (1.4, None)),
        head=t((.04, H["head"]), (.24, (66, 34, 8)), (.46, (34, 30, 6)), (.72, (26, 14, 7)), (1.0, (18, 4, 8)), (1.4, None)),
        footL=t((.36, kl), (.48, (kl + fl) / 2 + [.02, 0, .05]), (.60, fl + [.01, -.02, 0]), (1.10, fl + [.01, -.02, 0]), (1.18, fl + [0, -.01, .01]), (1.26, fl), (1.4, fl)),
        footL_rot=t((.30, H["footL_rot"]), (.48, (30, 8, 0)), (.60, (0, 8, 0)), (1.4, None)),
        footR=t((.72, kr), (.87, (kr + fr) / 2 + [-.02, 0, .035]), (1.0, fr), (1.4, fr)),
        footR_rot=t((.30, H["footR_rot"]), (.72, (70, -14, 0)), (.87, (40, -20, 0)), (1.0, (12, -20, 0)), (1.12, None), (1.4, None)),
        kneeL=t((.2, H["kneeL"]), (.60, (.75, -1, 0)), (.90, (.60, -1, 0)), (1.15, None), (1.4, None)), kneeR=t((.5, H["kneeR"]), (.90, (-.35, -1, 0)), (1.15, None), (1.4, None)),
    ), start=H, hang=[(0, 1, 0), (.10 * u, 1, 0), (.9 * u, .4, 0), (1.2 * u, 0, 0), (L, 0, 0)],
        reach=dict(R=(t((0, 1), (.26, 1), (.50, 1), (.92, 1), (1.22, 0), (1.4, 0)), t((0, dr), (.20, dr), (.52, (-.10, -.34, .56)), (.90, (-.12, -.28, .66)), (1.4, (-.12, -.28, .66)))),
                   L=(t((0, 1), (1.4, 1)), t((0, KNEEL_L), (.12, KNEEL_L), (.36, (.56, -.44, .86)), (.60, (.58, -.42, .96)), (.95, (.63, -.36, 1.24)), (1.2, HAND + [0, -.01, .02]), (1.4, HAND)))),
        loose=t((0, 0), (1.4, 0)), weight=1.5, after=swing(4))


def death(L):
    """死ぬ。膝が落ちる間も提灯を体の前へ引き寄せ、床に立てる。両手と頭巾でおおい、最後に一度だけ明るくなった火が消えると、提灯に寄りかかるように沈む。"""
    m, k = MANNER, MANNER.k
    e = L / 2.2
    t = lambda *ks: [(a * e, v) for a, v in ks]
    fl, fr = np.array(m.stance["footL"]), np.array(m.stance["footR"])
    kl, kr = np.array([.15, .40, 0]) * k, np.array([-.17, .44, 0]) * k
    put = np.array([.340, -.430, STAND - .021])
    clip = shared.act(m, "death", L, dict(
        hips=t((.10, m.off("hips", 0, .03, .02)), (.26, (0, .06 * k, -.16 * k)), (.50, (.0, .12 * k, -.47 * k)), (.60, (.0, .12 * k, -.50 * k)), (1.00, (.0, .17 * k, -.56 * k)), (1.50, (-.005, .18 * k, -.575 * k)), (1.80, (-.02, .19 * k, -.60 * k)), (2.2, (-.02, .19 * k, -.60 * k))),
        hips_rot=t((.10, (2, 0, 0)), (.30, (8, 2, 0)), (.52, (14, 4, 0)), (.64, (22, 6, 1)), (1.00, (36, 12, 2)), (1.50, (40, 14, 2)), (1.80, (45, 16, 7)), (2.2, (45, 16, 7))),
        spine=t((.10, m.off("spine", -14, 0, 0)), (.30, (18, 0, 0)), (.52, (22, 2, 0)), (.66, (34, 8, 2)), (1.02, (42, 14, 5)), (1.50, (45, 15, 5)), (1.82, (54, 14, 9)), (2.2, (54, 14, 9))),
        head=t((.10, (-8, 6, 4)), (.34, (14, 4, 4)), (.60, (42, 22, 4)), (1.02, (58, 40, 4)), (1.50, (62, 42, 5)), (1.84, (92, 34, 12)), (2.2, (92, 34, 12))),
        footL=t((.22, fl), (.36, (fl + kl) / 2 + [0, 0, .02]), (.50, kl), (2.2, kl)), footR=t((.20, fr), (.34, (fr + kr) / 2 + [0, 0, .02]), (.47, kr), (2.2, kr)),
        footL_rot=t((.14, None), (.36, (42, 8, 0)), (.50, (80, 6, 0)), (.90, (90, 6, 0)), (2.2, (90, 6, 0))), footR_rot=t((.14, None), (.34, (44, -14, 0)), (.47, (80, -10, 0)), (.90, (92, -10, 0)), (2.2, (92, -10, 0))),
        kneeL=t((.3, None), (.55, (.35, -1, 0)), (2.2, (.35, -1, 0))), kneeR=t((.3, None), (.55, (-.40, -1, 0)), (2.2, (-.40, -1, 0))),
        openR=t((0, (.42,)), (.5, (.8,)), (1.5, (.7,)), (1.8, (.45,)), (2.2, (.45,))),
    ), dict(blade=t((0, None), (.8, (.2, -.2, .95)), (1.5, (.2, -.2, .95)), (1.85, (.9, -.4, .1)), (2.2, (.9, -.4, .1))), elbowR=t((0, None), (.8, (-1, .3, -.1)), (2.2, (-1, .3, -.1))),
            elbowL=t((0, None), (.8, (1, .3, .1)), (2.2, (1, .3, .1)))),
        reach=dict(L=([(0, 1), (L, 1)], t((0, HAND), (.10, HAND + [0, .06, .05]), (.34, (.54, -.42, 1.12)), (.60, (.42, -.46, .80)), (.86, put), (2.2, put))),
                   R=(t((0, 0), (.20, 0), (.70, 1), (2.2, 1)), t((0, (-.10, -.54, .60)), (.90, (.130, -.590, .360)), (1.50, (.140, -.585, .340)), (1.84, (.05, -.66, .070)), (2.2, (.05, -.66, .070))))),
        loose=0, relax=False, weight=1.6, after=swing(6))
    return clip


def build(only=None):
    tm = times("lantern_bearer")
    n, v = (lambda name: tm["clips"][name]["length"]), (lambda name: tm["clips"][name]["speed"])
    moves = Moves(MANNER, tm)
    make = {
        "idle": lambda: idle(n("idle")),
        # 夜回りの足取り。右足が重く、灯は 1 周に 1 回、ゆっくり上下する
        "walk_f": lambda: gait("walk_f", n("walk_f"), v("walk_f"), HAND + [0, -.02, .0], .040, swing=(.05, 0)),
        # 走るときは、提灯が体に当たらないよう、腕を伸ばして前へ出す
        "run_f": lambda: gait("run_f", n("run_f"), v("run_f"), HAND + [-.01, -.10, .02], .035, run=True, lean=9, swing=(.08, 0)),
        # 下がるときは、相手とのあいだに提灯を突き出す
        "walk_b": lambda: gait("walk_b", n("walk_b"), v("walk_b"), HAND + [-.13, -.22, .03], .035, surge=.02, wind=.3, heading=180, lean=-3, swing=(.02, 0),
                               pitch=[(0, 26), (.25, 12), (.50, 2), (.80, -2), (1, 2), (1.15, 8), (1.45, 20), (1.75, 30), (1.93, 28)]),
        "hit_light": lambda: hit_light(n("hit_light")),
        "stagger": lambda: stagger(n("stagger")),
        "crit_victim_front": lambda: crit(n("crit_victim_front"), False),
        "crit_victim_back": lambda: crit(n("crit_victim_back"), True),
        "rise": lambda: rise(n("rise")),
        "death": lambda: death(n("death")),
        **{k: getattr(moves, k) for k in ATTACKS},
        "evade_b": lambda: evade_b(n("evade_b"), hit_light(n("hit_light")))}
    return [make[k]() for k in NAMES if only is None or k in only]
