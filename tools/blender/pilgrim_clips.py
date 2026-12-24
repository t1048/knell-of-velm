"""無名の巡礼の動き。立って待つ (idle)、話す (talk)、階段の段に座り柱にもたれて眠る (rest)。

しゃんと立ち、杖を両手で持って遠くを見る。荷の重さで、体の重みがゆっくり左右の足を行き来する。
**息をしない**: 胸 (spine の前傾) と肩 (shrug) は、息の周期では動かさない。エダとトルクは動かす。違いはそこだけに置く。"""
import numpy as np
from kov.anim import Clip, cyclic
from kov.clips import times
from kov.mathx import norm, ortho, pchip, rot, rot_between, frame, smoothstep, FRONT, UP
from kov.pose import DEFAULTS, Solver
from kov.posed import to_chest
from kov.rig import Rig
from pilgrim_model import BUILD, SCALE, STAFF_LOW, STAFF_TOP

NAMES = ["idle", "talk", "rest"]
LOW, TOP = -STAFF_LOW * SCALE, STAFF_TOP * SCALE            # 杖の、握りから下の端・上の端まで
STAFF_AT = np.array([-.125, -.262, .004])                   # 杖を突く所
STAFF_UP = norm([-.045, .035, 1])                           # 杖の向き。上を右へ逃がし、顔の前に来ないようにする
LEFT_GRIP = .165                                            # 左手は、右の握りからこれだけ上
STANCE = dict(hips=(0, .004, -.010), hips_rot=(2.0, 0, 0), spine=(3.0, 0, 0), head=(-3, 0, 0), footL=(.074, -.105, 0), footR=(-.076, -.070, 0), footL_rot=(0, 9, 0), footR_rot=(0, -11, 0),
              kneeL=(.08, -1, 0), kneeR=(-.08, -1, 0), poleL=(1, LEFT_GRIP))
HANDS = dict(handR=STAFF_AT + STAFF_UP * LOW, blade=STAFF_UP, elbowR=(-.8, .35, -1), handL=STAFF_AT + STAFF_UP * (LOW + LEFT_GRIP), shield=(.55, -.75, .10), elbowL=(.9, .35, -.9))
# ---- rest。床 z = 0 は、足を置く段。座る段はその 0.30 m 上 (階段の 1 段。world.md)
SEAT = .30
EDGE = -.17                                                 # 座る段の角の y。足の段は、ここから前へ 0.30 m 以上
FOOT = np.array([-.165, -.345, .004])                       # 杖の下の端
HOLD = .60                                                  # 右手は、杖の下の端からここ


def posed(name, L, stance, base, body, hands, loop=True, rate=30, after=None, **kw):
    """構え stance に、体の動き body と世界の手 hands (どれも 時刻の配列 -> 値) を重ねたクリップ。"""
    s = Solver(Rig(BUILD).scale(SCALE))
    t = np.linspace(0, L, int(L * rate) + 1)
    tile = lambda v: np.tile(np.asarray(v, float), (len(t), 1))
    val = {**{k: tile(v) for k, v in {**DEFAULTS, **stance}.items()}, **{k: np.asarray(f(t), float) for k, f in body.items()}}
    w = {k: hands[k](t) if k in hands else tile(v) for k, v in base.items()}
    out = [to_chest(s, {k: v[i] for k, v in val.items()}, {k: v[i] for k, v in w.items()}) for i in range(len(t))]

    def finish(rig, Gs, t):
        for g in Gs:
            tuck(rig, g)
        if after:
            after(rig, Gs, t)
    return Clip(name, L, {k: list(zip(t, [o[k] for o in out])) for k in out[0]}, loop=loop, wind=(0, 0, 0), after=finish, free=("WeaponR",), **kw)       # 杖の骨は、rest で手から離れる。どのクリップにも位置を書き、切り替えたときに手へ戻す


def tuck(rig, g, turn=26):
    """襟巻きの端を胸の真ん中へ寄せる。左腕が胸の前を横切るので、作った形のままでは二の腕を突き抜ける。"""
    R = g["UpperChest"][0] @ rot([0, 1, 0], np.radians(turn)) @ g["UpperChest"][0].T
    p = g["Veil_1"][1]
    for b in ("Veil_1", "Veil_2"):
        D = R @ g[b][0]
        g[b] = (D, p)
        p = p + D @ (rig[b].tail - rig[b].head)


def plus(L, base):
    return lambda key, ks: (lambda t: np.asarray(base[key], float) + cyclic(L, ks)(t))


def staff(tilt):
    """突いた所を動かさずに杖を傾けたときの、右手の位置と向き。tilt: 時刻 -> (左へ, 後ろへ) の傾き。"""
    d = lambda t: norm(STAFF_UP + np.concatenate([tilt(t), np.zeros((len(t), 1))], 1))
    return dict(handR=lambda t: STAFF_AT + d(t) * LOW, blade=d)


def idle(L):
    """遠くを、左から右へゆっくり見渡す。重みは 1 周で左右の足を 1 回ずつ行き来し、杖と荷が少し遅れて付いてくる。2.45〜3.15 秒に、荷を軽く背負い直す。"""
    add, w = plus(L, STANCE), 2 * np.pi / L
    look = [(0, (0, 0, 0)), (.9, (-1, 9, 1)), (1.6, (-1, 9, 1)), (2.5, (1, -5, -1)), (3.3, (0, -4, 0))]
    hitch = [(0, (0, 0, 0)), (2.45, (0, 0, 0)), (2.70, (0, 0, -.012)), (2.90, (0, -.004, .004)), (3.15, (0, 0, 0))]
    lean = [(0, (0, 0, 0)), (2.45, (0, 0, 0)), (2.70, (2.5, 0, 0)), (2.95, (-1.0, 0, 0)), (3.25, (0, 0, 0))]
    side = lambda t, lag=0.: np.sin(w * t - lag)
    return posed("idle", L, STANCE, HANDS, dict(
        head=add("head", look), hips=lambda t: add("hips", hitch)(t) + np.outer(side(t), (.011, 0, 0)), hips_rot=lambda t: np.asarray(STANCE["hips_rot"]) + np.outer(side(t, .2), (0, .8, 1.1)),
        spine=lambda t: add("spine", lean)(t) + np.outer(side(t, .5), (0, -.6, -1.7))), staff(lambda t: np.outer(side(t, .4), (.010, 0))))


def talk(L):
    """小さな事実を言い、首をかしげて考える (0.2〜1.4)。それから、左手を杖から離して、余った右の袖口を直す (1.55〜2.45)。"""
    add, w = plus(L, STANCE), 2 * np.pi / L
    head = [(0, (-6, 0, 0)), (.20, (-3, 1, 0)), (.55, (-7, 5, 17)), (.95, (-5, 6, 19)), (1.10, (1, 5, 17)), (1.28, (-6, 4, 14)), (1.62, (8, -8, 1)), (2.20, (10, -9, 0)), (2.55, (-7, -1, -1)), (2.75, (-2, 0, 0))]
    turn = [(0, (0, 0, 0)), (.6, (0, 3, 4)), (1.2, (0, 3, 4)), (1.75, (2, -5, 0)), (2.25, (2, -5, 0)), (2.65, (0, 0, 0))]
    grip = [(0, (1, LEFT_GRIP)), (1.45, (1, LEFT_GRIP)), (1.68, (0, LEFT_GRIP)), (2.36, (0, LEFT_GRIP)), (2.62, (1, LEFT_GRIP))]
    cuff = HANDS["handR"] + [.035, -.030, .055]             # 右の袖口の上
    fix = [(0, HANDS["handL"]), (1.42, HANDS["handL"]), (1.56, HANDS["handL"] + [.045, -.030, .010]), (1.76, cuff), (1.94, cuff + [.010, -.028, -.040]), (2.06, cuff + [.004, -.006, -.010]), (2.24, cuff + [.010, -.030, -.044]), (2.44, HANDS["handL"] + [.045, -.030, -.010]), (2.64, HANDS["handL"])]
    side = lambda t: np.sin(w * t - .4)
    return posed("talk", L, STANCE, HANDS, dict(
        head=add("head", head), hips=lambda t: np.asarray(STANCE["hips"]) + np.outer(side(t), (.007, 0, 0)), hips_rot=lambda t: np.asarray(STANCE["hips_rot"]) + np.outer(side(t), (0, .5, .7)), spine=add("spine", turn), poleL=cyclic(L, grip)),
        dict(staff(lambda t: np.outer(side(t), (.006, 0))), handL=cyclic(L, fix)))


# ---------------------------------------------------------------- rest
UP0, UP1 = norm([-.085, .235, .80]), np.array([-1., .03, .010])     # 抱いた杖の向き (右の肩にもたせる) → 段に横になった向き


def fall(t, sleep, off, land):
    """杖の倒れた割合 (0..1)。眠ると手がゆるんで傾きはじめ、off で手を離れ、重さで加速して land に着く。小さく 1 回跳ねる。"""
    slip = .15 * smoothstep(sleep + .55, off + .25, t)**1.6
    s0 = .15 * float(smoothstep(sleep + .55, off + .25, off))**1.6
    u = np.clip((t - off) / (land - off), 0, 1)
    f = np.where(t < off, slip, s0 + (1 - s0) * (.30 * u + .70 * u**2.6))
    v = np.clip((t - land) / .09, 0, 1)
    return f - np.where(t > land, .012 * np.sin(np.pi * v), 0)


def rest(L):
    """座って柱 (体の左) にもたれ、杖を抱く。頭を柱に預けてから眠り、頭が垂れ、手がゆるみ、杖が右へ倒れて段に横になる。最後の姿勢のまま止まる。"""
    ev = times("pilgrim")["clips"]["rest"]["events"]
    sleep, off, land = (next(e[0] for e in ev if e[1:] == k) for k in (["sleep", "start"], ["staff", "release"], ["staff", "land"]))
    hip = Rig(BUILD).scale(SCALE)["LeftUpperLeg"].head[2]
    st = dict(hips=(0, 0, SEAT + .078 - hip), hips_rot=(-3, 0, 6), spine=(8, -4, 13), head=(0, -6, 10), footL=(.088, -.330, 0), footR=(-.078, -.318, 0), footL_rot=(0, 8, 0), footR_rot=(0, -10, 0), kneeL=(.10, -1, .3), kneeR=(-.06, -1, .3))
    K = lambda *ks: (lambda t: pchip([a for a, _ in ks], [np.asarray(b, float) for _, b in ks], t))
    s = sleep
    off0 = lambda key, *ks: K(*[(a, np.asarray(st[key], float) + d) for a, d in ks])
    angle = float(np.arccos(UP0 @ UP1))
    axis = np.cross(UP0, UP1)
    lean = lambda t: np.array([rot(axis, angle * f) @ UP0 for f in fall(np.asarray(t, float), sleep, off, land)])
    held = lambda t: FOOT + lean(np.minimum(t, off)) * HOLD
    lap = np.array([-.150, -.225, SEAT + .150])             # 力の抜けた右手が落ちる所 (右の腿の上)
    gone = lambda t: smoothstep(off, off + .34, t)[:, None]
    handR = lambda t: held(t) * (1 - gone(t)) + lap * gone(t)
    left0, left1 = FOOT + UP0 * HOLD + [.105, -.030, -.020], np.array([.020, -.235, SEAT + .155])
    dirR = lambda t: norm(lean(np.minimum(t, off)) * (1 - gone(t)) + np.array([.25, -.85, .35]) * gone(t))

    def after(rig, Gs, t):
        d = lean(t)
        for i, g in enumerate(Gs):
            b = rig["WeaponR"]
            p = FOOT + UP * .009 * float(d[i] @ UP1 > .9) + d[i] * LOW
            g["WeaponR"] = (frame(d[i], FRONT) @ b.R.T, p)
            drape(rig, g)
    base = dict(handR=(0, 0, 0), blade=UP, elbowR=(-1, .5, -.7), handL=(0, 0, 0), shield=(.1, -.6, .8), elbowL=(.8, .5, -.8))
    return posed("rest", L, st, base, dict(
        head=off0("head", (0, (-3, 0, -3)), (.9, (-3, 0, -3)), (2.1, (0, 4, 10)), (s, (0, 4, 10)), (s + .45, (13, 5, 10)), (s + 1.0, (38, 8, 4)), (s + 1.25, (43, 8, 3)), (s + 1.5, (41, 8, 3)), (L, (41, 8, 3))),
        spine=off0("spine", (0, (0, 0, 0)), (.9, (0, 0, 0)), (2.1, (0, 0, 2)), (s, (0, 0, 2)), (s + 1.2, (9, 1, 3)), (L, (9.5, 1, 3))),
        shrugR=K((0, (0, 0)), (s, (0, 0)), (s + 1.1, (-4, 3)), (L, (-4, 3))), shrugL=K((0, (0, 0)), (s, (0, 0)), (s + 1.1, (-4, 3)), (L, (-4, 3)))),
        dict(handR=handR, blade=dirR, handL=K((0, left0), (s + .4, left0), (s + 1.3, left1), (L, left1))), loop=False, relax=False, after=after)


def drape(rig, g):
    """座った裾。前の 2 列は腿に載って膝の先で折れて垂れ、後ろの 2 列は座る段の上に広がる。"""
    for S, side, x in (("L", "Left", 1), ("R", "Right", -1)):
        knee = g[side + "LowerLeg"][1]
        for n, ds in ((f"SkirtF{S}_", None), (f"SkirtB{S}_", None)):
            b1, b2 = rig[n + "1"], rig[n + "2"]
            Dh, ph = g["Hips"]
            p = ph + Dh @ (b1.head - rig["Hips"].head)
            if n[5] == "F":
                d1 = norm(knee + np.array([.045 * x, -.035, .075]) - p)
                d2 = norm([.06 * x, -.10, -1])
            else:
                z = np.clip((SEAT + .016 - p[2]) / b1.length, -.95, .95)
                side = .04 if x > 0 else .30                 # 左は柱があるので、まっすぐ後ろへ流す
                out = norm([side * x, .95, 0])
                d1 = out * np.sqrt(1 - z * z) + UP * z
                d2 = norm([(side - .12 if x > 0 else .55) * x, .80, 0])
            for b, d in ((b1, d1), (b2, d2)):
                D = rot_between(Dh @ b.dir, d) @ Dh
                g[b.name] = (D, p)
                p = p + D @ (b.tail - b.head)


def build(only=None):
    T = times("pilgrim")["clips"]
    return [dict(idle=idle, talk=talk, rest=rest)[n](T[n]["length"]) for n in (only or NAMES)]
