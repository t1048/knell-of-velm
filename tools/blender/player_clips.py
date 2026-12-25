"""主人公のクリップ。長さ・速さ・技の時刻は data/moves/player.json、回避の距離と時間配分は data/player.json から読む。"""
import numpy as np
import player_attacks
import player_cleaver
import player_reactions
import player_rites
import player_royal
import player_spear
from kov.anim import Clip
from kov.clips import ground_dir, idle, keyed, locomotion, roll, roll_back, step_out, times, travelled, tuning

# 左足を前に、盾を前に、剣は右の低い所で前へ向ける
STANCE = dict(
    hips=(-.010, .015, -.050), hips_rot=(5, -20, 0), spine=(8, 4, 0), head=(4, 0, 0),
    footL=(.125, -.255, 0), footR=(-.150, .075, 0), footL_rot=(0, 6, 0), footR_rot=(0, -38, 0),
    kneeL=(.18, -1, 0), kneeR=(-.38, -1, 0),
    handR=(-.300, -.135, -.425), blade=(.16, -1, -.30), elbowR=(-.75, .75, -.3),
    handL=(.175, -.300, -.215), shield=(.42, -1, .06), elbowL=(.95, .15, -.75),
)


def sword_light_1(tm):
    """右上から左下への袈裟斬り。腰 -> 胸 -> 腕 -> 剣先の順に動き出し、左足から踏み込む。"""
    clip, mv = tm["clips"]["sword_light_1"], tm["moves"]["sword_light_1"]
    L, (a, b) = clip["length"], mv["active"][0]
    l0, l1, dist = mv["lunge"]
    m, w, s = (a + b) / 2, a - .065, STANCE        # m = 当たりの中心、w = 溜めの始まり
    fwd = np.array([0, -dist, 0])
    fl, fr = np.array(s["footL"]), np.array(s["footR"])
    ch = keyed(s, L, dict(
        root=[(0, (0, 0, 0)), (l0, (0, 0, 0))] + [(l0 + (l1 - l0) * f, fwd * f) for f in (.25, .5, .75)] + [(l1, fwd), (L, fwd)],
        hips=[(w - .10, (-.045, .055, -.060)), (w, (-.050, .080, -.075)), (a - .02, (-.040, .060, -.085)), (m, (.010, -.020, -.120)), (b, (.020, -.030, -.135)), (b + .14, (.018, -.020, -.125)), (L - .06, None)],
        hips_rot=[(w - .11, (3, -36, 2)), (w - .02, (0, -46, 4)), (a - .03, (2, -42, 3)), (m, (11, 4, -4)), (b, (13, 24, -6)), (b + .13, (12, 25, -5)), (L - .10, (6, -17, 0))],
        spine=[(w - .08, (0, -14, 3)), (w + .01, (-7, -27, 6)), (a - .01, (-6, -26, 5)), (m, (8, 6, -4)), (b + .01, (14, 29, -8)), (b + .15, (14, 31, -7)), (L - .08, (9, 6, 0))],
        head=[(w, (2, -6, 2)), (m, (8, 2, -2)), (b + .05, (12, 6, -4)), (b + .16, (10, 5, -3)), (L - .06, None)],
        handR=[(w - .10, (-.40, -.13, -.02)), (w, (-.315, -.015, .200)), (a - .012, (-.330, -.030, .215)), (a + .025, (-.320, -.300, .170)), (m, (-.130, -.525, .000)), (b - .02, (.120, -.490, -.200)),
               (b + .03, (.215, -.400, -.330)), (b + .15, (.205, -.360, -.350)), (L - .22, (-.140, -.330, -.370)), (L - .10, (-.265, -.200, -.415))],
        blade=[(w - .10, (-.15, -.45, .9)), (w, (.25, .75, .75)), (a - .012, (.28, .85, .62)), (a + .025, (-.10, .25, 1.0)), (m, (-.30, -.80, .62)), (b - .02, (.45, -1.0, -.12)),
               (b + .03, (.95, -.40, -.30)), (b + .15, (.97, -.12, -.22)), (L - .22, (.42, -1.0, .10)), (L - .10, (.22, -1.0, -.18))],
        edge=[(0, (0, 0, 0)), (a - .02, (0, 0, 0)), (a + .02, (.35, -.80, -.1)), (m, (.60, -.30, -.70)), (b, (.55, .10, -.75)), (b + .08, (.2, 0, -.3)), (b + .16, (0, 0, 0))],
        elbowR=[(w, (-1, .30, .15)), (a, (-1, .15, .10)), (m, (-.8, .20, -.7)), (b, (-.6, -.20, -.8)), (b + .15, (-.6, -.2, -.8)), (L - .1, None)],
        shrugR=[(0, (0, 0)), (w, (9, -10)), (a, (8, -6)), (m, (2, 14)), (b, (0, 18)), (b + .15, (0, 14)), (L, (0, 0))],
        handL=[(w, (.130, -.430, -.090)), (a, (.150, -.420, -.110)), (m, (.330, -.260, -.200)), (b, (.420, -.050, -.260)), (b + .15, (.410, -.060, -.260)), (L - .08, None)],
        shield=[(w, (.25, -1, .1)), (a, (.35, -1, .1)), (m, (.95, -.7, 0)), (b, (1, -.10, 0)), (b + .15, (1, -.15, 0)), (L - .06, None)],
        # 足は世界に固定する。左足が踏み込み、右足はつま先を引きずって追いつく
        footL=[(0, fl), (l0 - .055, fl), (l0 + .03, fl + fwd * .35 + [0, 0, .075]), (m - .035, fl + fwd * .985 + [0, 0, .030]), (m - .005, fl + fwd), (L, fl + fwd)],
        footL_rot=[(0, None), (l0 - .055, None), (l0 + .02, (14, 6, 0)), (m - .035, (-14, 4, 0)), (m + .02, (0, 4, 0)), (L, None)],
        footR=[(0, fr), (a - .03, fr), (m, fr + fwd * .42 + [.02, 0, .022]), (b + .015, fr + fwd * .72 + [.02, 0, .012]), (b + .05, fr + fwd * .74 + [.02, 0, 0]), (L - .36, fr + fwd * .74 + [.02, 0, 0]), (L - .25, fr + fwd * .95 + [0, 0, .045]), (L - .14, fr + fwd), (L, fr + fwd)],
        footR_rot=[(0, None), (w, (4, -38, 0)), (a, (20, -26, 0)), (m, (42, -8, 0)), (b + .05, (46, -4, 0)), (L - .36, (42, -8, 0)), (L - .25, (24, -24, 0)), (L - .14, None)],
        kneeR=[(w, (-.38, -1, 0)), (m, (-.12, -1, 0)), (b + .15, (-.12, -1, 0)), (L - .1, None)],
    ))
    return Clip("sword_light_1", L, ch, events={"active": [a, b], "lunge": [l0, l1, dist]})


RUN = dict(handR=(-.325, -.050, -.405), swingR=(.02, .150, .050), blade=(-.10, -1, -.02), elbowR=(-.45, 1, -.2),
           handL=(.215, -.270, -.215), swingL=(.02, .075, .025), shield=(.75, -1, .10), elbowL=(1, .35, -.7))
# ロックオン中は相手へ盾を向けたまま。腕の振りは小さくする
LOCK = dict(handR=(-.320, -.120, -.400), swingR=(.01, .060, .020), blade=(.06, -1, -.14), elbowR=(-.70, .80, -.3),
            handL=(.190, -.310, -.190), swingL=(.01, .030, .015), shield=(.42, -1, .06), elbowL=(1, .20, -.7))


def moves(clips):
    """移動のループ。左足の着地を周の 0%、右足を 50% にそろえる。ロックオン中の前後左右は接地の割合も 25% でそろえ、斜めに混ぜても滑らない。"""
    def go(name, **kw):
        c = clips[name]
        return locomotion(STANCE, c["length"], c["speed"], name=name, **kw)
    return [
        go("walk_f", stance_ratio=.52, reach=.465, width=.080, drop=.094, bob=-.020, lean=5, twist=6, roll=2.5, lift=.055, kick=.13, toe_off=50, land=-16, head=(3, 0, 0),
           arms=dict(handR=(-.315, -.100, -.430), swingR=(.01, .085, .020), blade=(.04, -1, -.30), elbowR=(-.55, 1, -.2),
                     handL=(.205, -.265, -.245), swingL=(.01, .035, .012), shield=(.60, -1, .04), elbowL=(1, .30, -.7))),
        go("run_f", arms=RUN),
        go("run_b", heading=180.0, reach=.34, width=.105, drop=.105, bob=.022, lean=3, twist=6, roll=2.5, lift=.15, foot_yaw=8, wind=.16,
           pitch=[(0, 34), (.25, 16), (.50, 2), (.80, -2), (1, 2), (1.15, 8), (1.45, 24), (1.75, 40), (1.93, 38)], arms=LOCK),
        go("run_l", heading=90.0, hip_yaw=56.0, chest_yaw=6.0, reach=.34, width=.075, drop=.100, bob=.026, lean=8, twist=5, roll=3.0, lift=.13, kick=.26, toe_off=44, wind=.25, arms=LOCK),
        go("run_r", heading=-90.0, hip_yaw=-58.0, chest_yaw=-20.0, reach=.34, width=.075, drop=.100, bob=.026, lean=8, twist=5, roll=3.0, lift=.13, kick=.26, toe_off=44, wind=.25, arms=LOCK),
        go("sprint", stance_ratio=.21, reach=.33, width=.070, drop=.095, bob=.034, lean=19, twist=11, roll=4.0, lift=.22, kick=.46, toe_off=58, land=-6, head=(6, 0, 0), wind=.27,
           arms=dict(handR=(-.345, -.020, -.370), swingR=(.03, .200, .080), blade=(-.32, -1, -.15), elbowR=(-.45, 1, -.1),
                     handL=(.235, -.235, -.225), swingL=(.03, .110, .045), shield=(1, -.75, .10), elbowL=(1, .5, -.6))),
    ]


FALL = dict(hips=(0, .03, .050), hips_rot=(12, -14, 0), spine=(6, 6, 0), head=(14, 0, 0),
            footL=(.135, -.230, .190), footR=(-.150, .200, .030), footL_rot=(14, 6, 0), footR_rot=(58, -16, 0),
            handR=(-.430, -.110, -.215), blade=(-.55, -1, .05), elbowR=(-1, .50, -.2), handL=(.330, -.290, -.090), shield=(.70, -1, -.15), elbowL=(1, .35, -.4))


def fall(length):
    """落下。膝を軽く曲げて着地に備え、腕を開いて釣り合いを取る。布は下からの風で開く。"""
    s = {**STANCE, **FALL}
    w = 2 * np.pi / length

    def wave(k, amp, lag=0.0, m=1):
        b, a = np.asarray(s[k], float), np.asarray(amp, float)
        return lambda t: b + np.outer(np.sin(m * w * (np.asarray(t) - lag)), a)
    ch = {k: [(0, v)] for k, v in s.items()}
    ch.update(hips=wave("hips", (.004, .006, .010)), hips_rot=wave("hips_rot", (2.0, 1.5, 2.2)), spine=wave("spine", (2.5, -1.5, -2.5), .05), head=wave("head", (1.5, 0, 1), .10),
              footL=wave("footL", (0, -.060, .035)), footR=wave("footR", (0, .060, .025), .06), footL_rot=wave("footL_rot", (6, 0, 0), .04), footR_rot=wave("footR_rot", (-6, 0, 0), .04),
              handR=wave("handR", (-.012, .018, .030), .08), handL=wave("handL", (.010, -.012, .026), .14), blade=wave("blade", (.04, 0, .09), .14))
    return Clip("fall", length, ch, loop=True, wind=(0, .7, 1.9), gust=5.0)


def land(length):
    """高い所からの着地。落下の姿勢で足が着き、腰が深く沈んで胸と剣先が遅れて落ち、ためてから立つ。"""
    s, a = STANCE, {**STANCE, **FALL}
    fl, fr = np.array(s["footL"]), np.array(s["footR"])
    fl0, fr0 = fl + [.02, .02, 0], fr + [-.03, .02, 0]
    k = length / .55
    ch = keyed(s, length, dict(
        hips=[(0, (0, .02, -.060)), (.045 * k, (0, .025, -.240)), (.105 * k, (-.005, .050, -.385)), (.170 * k, (-.005, .050, -.390)), (.300 * k, (-.010, .035, -.240)), (.430 * k, (-.010, .018, -.085)), (length, None)],
        hips_rot=[(0, a["hips_rot"]), (.05 * k, (18, -14, 0)), (.115 * k, (30, -16, -2)), (.18 * k, (30, -17, -2)), (.31 * k, (18, -19, 0)), (length, None)],
        spine=[(0, a["spine"]), (.06 * k, (16, 5, 0)), (.135 * k, (33, 2, -3)), (.20 * k, (31, 2, -3)), (.33 * k, (17, 4, 0)), (length, None)],
        head=[(0, a["head"]), (.06 * k, (16, 0, 0)), (.14 * k, (30, 0, 0)), (.21 * k, (24, 0, 0)), (.34 * k, (6, 0, 0)), (length, None)],
        footL=[(0, fl0), (.32 * k, fl0), (.40 * k, (fl0 + fl) / 2 + [0, 0, .018]), (.47 * k, fl), (length, fl)],
        footR=[(0, fr0), (.24 * k, fr0), (.32 * k, (fr0 + fr) / 2 + [0, 0, .022]), (.40 * k, fr), (length, fr)],
        footL_rot=[(0, (14, 8, 0)), (.035 * k, (0, 8, 0)), (.32 * k, (0, 8, 0)), (.40 * k, (10, 7, 0)), (.47 * k, None)],
        footR_rot=[(0, (36, -26, 0)), (.05 * k, (28, -28, 0)), (.11 * k, (40, -26, 0)), (.20 * k, (38, -28, 0)), (.32 * k, (22, -34, 0)), (.40 * k, None)],
        kneeL=[(0, None), (.11 * k, (.34, -1, 0)), (.22 * k, (.34, -1, 0)), (.42 * k, None)],
        kneeR=[(0, None), (.11 * k, (-.50, -1, 0)), (.22 * k, (-.50, -1, 0)), (.40 * k, None)],
        handR=[(0, a["handR"]), (.05 * k, (-.44, -.13, -.17)), (.13 * k, (-.43, -.20, -.27)), (.21 * k, (-.42, -.20, -.28)), (.36 * k, (-.34, -.15, -.41)), (length, None)],
        blade=[(0, a["blade"]), (.06 * k, (-.85, -1, .55)), (.145 * k, (-.90, -1, .95)), (.22 * k, (-.80, -1, 1.0)), (.36 * k, (-.15, -1, .15)), (length, None)],
        elbowR=[(0, a["elbowR"]), (.22 * k, (-1, .5, -.2)), (length, None)],
        handL=[(0, a["handL"]), (.06 * k, (.33, -.32, -.08)), (.14 * k, (.25, -.40, -.22)), (.22 * k, (.24, -.40, -.23)), (.38 * k, (.19, -.32, -.22)), (length, None)],
        shield=[(0, a["shield"]), (.14 * k, (.55, -1, .25)), (.22 * k, (.55, -1, .25)), (.42 * k, None)],
        elbowL=[(0, a["elbowL"]), (.22 * k, (1, .3, -.5)), (length, None)],
    ))
    return Clip("land", length, ch, wind=(0, 0, 0))


def backstep(length, distance, travel, stride=None, land=(.27, .325), settle=(.345, .45)):
    """構えたまま後ろへ低く跳ぶ。前の足で蹴り、後ろの足から着いて沈み、構えに戻る。"""
    s, k = STANCE, length / .55
    go = ground_dir(180)
    fl, fr, end = np.array(s["footL"]), np.array(s["footR"]), go * distance
    at = lambda u, z: go * u + np.array([0, 0, z])
    ch = keyed(s, length, dict(
        root=travelled(distance, travel, 180),
        hips=[(0, None), (.035 * k, at(-.13, -.130)), (.10 * k, at(-.10, -.070)), (.18 * k, at(-.02, -.060)), (.27 * k, at(.05, -.130)), (.345 * k, at(.05, -.185)), (.42 * k, at(.045, -.150)), (length, None)],
        hips_rot=[(0, None), (.04 * k, (10, -22, 0)), (.11 * k, (17, -26, 0)), (.20 * k, (15, -26, 0)), (.30 * k, (8, -24, 0)), (.37 * k, (6, -22, 0)), (length, None)],
        spine=[(0, None), (.05 * k, (14, 6, 0)), (.13 * k, (17, 9, 0)), (.24 * k, (13, 8, 0)), (.36 * k, (16, 5, 0)), (length, None)],
        head=[(0, None), (.12 * k, (2, 0, 0)), (.36 * k, (7, 0, 0)), (length, None)],
        footL=[(0, fl), (.030 * k, fl), (.10 * k, fl + at(.50, .070)), (.18 * k, fl + at(distance * .60, .105)), (.26 * k, fl + at(distance * .90, .060)), (.325 * k, fl + end), (length, fl + end)],
        footR=[(0, fr), (.008 * k, fr), (.08 * k, fr + at(.62, .070)), (.16 * k, fr + at(distance * .74, .085)), (.245 * k, fr + at(distance * .98, .030)), (.275 * k, fr + end), (length, fr + end)],
        footL_rot=[(0, None), (.055 * k, (-8, 5, 0)), (.12 * k, (12, 4, 0)), (.25 * k, (24, 4, 0)), (.325 * k, (18, 5, 0)), (.39 * k, None)],
        footR_rot=[(0, None), (.03 * k, (6, -34, 0)), (.10 * k, (26, -26, 0)), (.20 * k, (36, -28, 0)), (.275 * k, (34, -30, 0)), (.34 * k, (10, -36, 0)), (.40 * k, None)],
        handR=[(0, None), (.05 * k, (-.31, -.16, -.40)), (.14 * k, (-.36, -.24, -.33)), (.28 * k, (-.36, -.20, -.36)), (.38 * k, (-.32, -.12, -.44)), (length, None)],
        blade=[(0, None), (.14 * k, (-.05, -1, -.02)), (.28 * k, (-.05, -1, -.05)), (.38 * k, (.10, -1, -.34)), (length, None)],
        handL=[(0, None), (.05 * k, (.17, -.34, -.17)), (.14 * k, (.16, -.40, -.11)), (.28 * k, (.16, -.38, -.13)), (.38 * k, (.175, -.31, -.22)), (length, None)],
        shield=[(0, None), (.12 * k, (.25, -1, .08)), (.30 * k, (.28, -1, .08)), (length, None)],
    ))
    if stride:
        step_out(ch, s, end, stride, land[0], land[1], settle)
    return Clip("backstep", length, ch, heading=180.0, drag=.2, events={"distance": distance, "travel": travel})


def build(only=None):
    """only に名前の並びを渡すと、そのクリップだけを返す。"""
    tm, pt = times("player"), tuning("player")
    c = tm["clips"]
    dodge = lambda n: (STANCE, c[n]["length"], pt["dodge_distance"], pt["dodge_travel"], n)
    go = moves(c)
    run = {k.name: k for k in go}
    out = [
        idle(STANCE, c["idle"]["length"]),
        *go,
        fall(c["fall"]["length"]),
        land(c["land"]["length"]),
        roll(*dodge("dodge_f"), stride=run["run_f"]),
        roll_back(*dodge("dodge_b"), stride=run["run_b"]),
        roll(*dodge("dodge_l"), heading=90.0, stride=run["run_l"]),
        roll(*dodge("dodge_r"), heading=-90.0, stride=run["run_r"]),
        backstep(c["backstep"]["length"], pt["backstep_distance"], pt["backstep_travel"], stride=run["run_b"]),
        sword_light_1(tm),
    ]
    # 回避後の攻撃 3 つは、この転がりの 0.5 秒の姿勢から始まる。回避を作り直しても攻撃が変わらないよう、作ったときの転がり (3.8 m、0.45 秒で止まる) を渡す
    made = lambda: {**{k.name: k for k in out}, "dodge_f": roll(STANCE, .70, 3.8, [[0, 0], [.2, .6], [.45, 1]])}
    want = lambda part: not only or set(only) & set(part.NAMES)       # 要らない組は作らない (手を留める計算が重い)
    out += player_attacks.build(tm, pt, STANCE, RUN, made()) if want(player_attacks) else []
    out += player_cleaver.build(tm, pt, STANCE, RUN, made(), only) if want(player_cleaver) else []
    for part in (player_spear, player_royal):
        out += part.build(tm, pt, STANCE, RUN, made(), only) if want(part) else []
    out += player_reactions.build(tm, pt, STANCE) if want(player_reactions) else []
    out += player_rites.build(tm, STANCE, only) if want(player_rites) else []
    return [k for k in out if k.name in only] if only else out


NAMES = ["idle", "walk_f", "run_f", "run_b", "run_l", "run_r", "sprint", "fall", "land", "dodge_f", "dodge_b", "dodge_l", "dodge_r", "backstep",
         "sword_light_1", *player_attacks.NAMES, *player_cleaver.NAMES, *player_spear.NAMES, *player_royal.NAMES, *player_reactions.NAMES, *player_rites.NAMES]          # 並行に計算する (kov/build.py)
