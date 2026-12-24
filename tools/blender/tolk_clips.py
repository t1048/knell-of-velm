"""鋳掛けのトルクの動き。槌を打つ (work)、軽く打ちながら話す (talk)。

両手は世界の値で書く (reach を常に 1 にする)。槌の打つ面と、やっとこの先が来る所を書けば、手の位置は grip / jaw が出す。
だから体の動きを直しても、槌は必ず金床の上面に当たる。長さと打つ時刻は data/moves/tolk.json (strike)。"""
import numpy as np
from kov import shared
from kov.anim import cyclic
from kov.clips import times
from kov.mathx import norm, rot, UP
from kov.rig import Rig
from tolk_model import ANVIL, BUILD

# 金床へ少しかがみ、足を開いて立つ。重い体なので揺れは小さく、息は深い
MANNER = shared.Manner(Rig(BUILD), hunch=19, crouch=.055, skew=.25, head=(17, 1, 2), step=(-.150, .110), width=.165, toes=(16, -26), hang=(0, 0), loose=.10,
                       hold=dict(handR=(-.185, -.420, -.330), blade=norm([.72, -.62, .10]), edge=norm([0, -1, -.75]), elbowR=(-1, .25, -.05), handL=(.225, -.440, -.345), shield=(.2, .3, 1), elbowL=(1, .0, .7)),
                       upright=tuple(norm([-.92, -.24, -.06])), slack=1.0,
                       tip=.30, sway=.7, breath=1.7, weight=1.3)
NAMES = ["work", "talk"]
FACE = (.235, .096)                                         # 槌の打つ面: 握りから、柄の向きへ・打つ側へ (m)
HIT = np.array([*ANVIL])                                    # 打つ所
JAW = .262                                                  # やっとこの、握りから先まで
FLAT = norm([.94, -.34, 0])                                 # 当たる瞬間の柄の向き (水平)


def path(L, keys):
    """1 周する動き。keys: [(秒, 値, 進み方), ...]。進み方は、その時刻へ着くまでの緩急: 0 = なめらか、2 以上 = 加速したまま着く (打つ)、0〜1 = 速く出て緩む (跳ね返る)。"""
    T = np.array([k[0] for k in keys] + [keys[0][0] + L])
    V = np.array([np.asarray(k[1], float) for k in keys] + [np.asarray(keys[0][1], float)])
    E = [k[2] for k in keys] + [keys[0][2]]

    def f(t):
        out = []
        for x in np.atleast_1d(t):
            x = T[0] + (x - T[0]) % L
            i = min(int(np.searchsorted(T, x + 1e-9, side="right")) - 1, len(T) - 2)
            u = np.clip((x - T[i]) / (T[i + 1] - T[i]), 0, 1)
            e = E[i + 1]
            u = u * u * (3 - 2 * u) if e == 0 else u**e
            out.append(V[i] * (1 - u) + V[i + 1] * u)
        return np.array(out)
    return f


def forge(name, L, body, hammer, tongs, turn):
    """hammer: [(秒, 打つ面の位置, 柄の向き, 打つ側の向き, 進み方)]、tongs: [(秒, 先の位置, 柄の向き, 進み方)]。どれも世界の値。turn: 左手の中でやっとこを回す角度。"""
    m = MANNER
    t = np.linspace(0, L, int(round(L * 30)) + 1)
    B = {k: cyclic(L, [(a, m.off(k, *d)) for a, d in v]) for k, v in body.items()}
    face, haft, down = (path(L, [(k[0], k[j], k[4]) for k in hammer]) for j in (1, 2, 3))
    jaw, lay = (path(L, [(k[0], k[j], k[3]) for k in tongs]) for j in (1, 2))
    h, l = norm(haft(t)), norm(lay(t))
    d = down(t)
    d = norm(d - h * (d * h).sum(1, keepdims=True))
    R, S = face(t) - h * FACE[0] - d * FACE[1], jaw(t) - l * JAW
    yaw = B["hips_rot"](t)[:, 1] + B["spine"](t)[:, 1]      # act は胸の左向きに付いて回すので、先に戻しておく
    back = lambda v: [(a, rot(UP, np.radians(y)).T @ x) for a, y, x in zip(t, yaw, v)]
    B["turnL"] = cyclic(L, [(a, (v,)) for a, v in turn])
    one = [(0, 1), (L, 1)]
    return shared.act(m, name, L, B, dict(blade=back(h), edge=back(d), gripL=back(l)),
                      loop=True, loose=0, reach=dict(R=(one, list(zip(t, R))), L=(one, list(zip(t, S)))))


def work(L):
    """大きく 1 打、跳ね返って軽く 1 打。残りの間に、左手が鉄を持ち上げて回す。"""
    a, b = (e[0] for e in times("tolk")["clips"]["work"]["events"] if e[1] == "strike")
    up = HIT + [-.30, .28, .80]
    hammer = [(a - .26, up, (.10, .50, 1), (.2, -1, .45), 0), (a - .19, up + [0, .01, .005], (.10, .56, 1), (.2, -1, .5), 0),
              (a, HIT, FLAT, (0, 0, -1), 2.2), (a + .11, HIT + [-.01, .01, .085], (.90, -.33, .30), (0, -.2, -1), .6), (b, HIT + [.012, 0, 0], FLAT, (0, 0, -1), 1.7),
              (b + .10, HIT + [-.02, .02, .055], (.92, -.34, .18), (0, -.1, -1), .6), (b + .55, HIT + [-.10, .06, .12], (.84, -.34, .40), (0, -.4, -1), 0)]
    rest, dirL = HIT + [.052, .020, .014], (-.94, -.34, -.25)
    tongs = [(a - .02, rest, dirL, 0), (a + .02, rest - [0, 0, .004], dirL, 0), (b + .04, rest, dirL, 0), (b + .24, rest + [.02, .02, .045], (-.95, -.34, -.12), 0), (b + .44, rest + [.02, .02, .040], (-.95, -.34, -.14), 0), (b + .62, rest, dirL, 0)]
    turn = [(0, 0), (b + .10, 0), (b + .34, 48), (b + .50, 48), (b + .68, 0)]
    c = lambda *k: list(k)
    return forge("work", L, dict(
        hips=c((a - .24, (0, .025, .012)), (a - .02, (0, -.022, -.045)), (a + .08, (0, -.020, -.040)), (b, (0, -.016, -.034)), (b + .40, (0, 0, 0)), (b + .60, (0, .002, 0))),
        hips_rot=c((a - .26, (-3, -9, 0)), (a - .04, (8, 5, 0)), (a + .10, (7, 4, 0)), (b, (6, 3, 0)), (b + .45, (0, 0, 0))),
        spine=c((a - .24, (-10, -10, -3)), (a - .02, (12, 6, 2)), (a + .10, (10, 5, 2)), (b, (10, 4, 1)), (b + .40, (1, 2, 0)), (b + .60, (0, 0, 0))),
        head=c((a - .24, (-3, 2, 0)), (a + .02, (9, 0, 0)), (a + .12, (5, 0, 0)), (b + .02, (7, 0, 0)), (b + .34, (6, 5, 5)), (b + .60, (2, 1, 1)))), hammer, tongs, turn)


def talk(L):
    """軽く 2 打。顔を上げて短く言い切り、槌の頭で相手を一度だけ指す。その間も左手は鉄を回している。"""
    a, b = (e[0] for e in times("tolk")["clips"]["talk"]["events"] if e[1] == "strike")
    tick = lambda s, h: [(s - .16, HIT + [-.03, .03, h], (.88, -.34, .34), (0, -.3, -1), 0), (s, HIT, FLAT, (0, 0, -1), 1.8), (s + .09, HIT + [-.01, .01, .040], (.93, -.34, .16), (0, -.1, -1), .6)]
    hammer = tick(a, .15) + tick(b, .13) + [(1.15, HIT + [-.10, .08, .13], (.80, -.36, .46), (.1, -.5, -1), 0), (1.38, HIT + [-.12, .02, .24], (.40, -.70, .60), (.2, -.8, -.7), 0), (1.52, HIT + [-.10, -.05, .20], (.40, -.84, .36), (.2, -.6, -1), 0),
                                            (1.80, HIT + [-.11, .05, .17], (.72, -.45, .50), (.1, -.5, -1), 0), (2.45, HIT + [-.09, .06, .13], (.82, -.36, .44), (.1, -.4, -1), 0)]
    rest, dirL = HIT + [.052, .020, .014], (-.94, -.34, -.25)
    tongs = [(a - .05, rest, dirL, 0), (b + .05, rest, dirL, 0), (1.05, rest + [.03, .02, .040], (-.95, -.34, -.13), 0), (1.60, rest + [.03, .02, .030], (-.95, -.34, -.17), 0), (2.10, rest + [.02, .02, .045], (-.95, -.34, -.12), 0), (2.60, rest, dirL, 0)]
    turn = [(0, 0), (.80, 0), (1.15, 40), (1.65, 30), (2.10, -20), (2.60, 0)]
    c = lambda *k: list(k)
    return forge("talk", L, dict(
        hips=c((0, (0, 0, -.006)), (b, (0, -.008, -.016)), (1.35, (0, .012, .006)), (2.0, (0, .010, .004)), (2.7, (0, 0, -.004))),
        hips_rot=c((0, (1, 0, 0)), (b, (3, 2, 0)), (1.35, (-3, -2, 0)), (2.0, (-2, -1, 0)), (2.6, (1, 0, 0))),
        spine=c((0, (2, 1, 0)), (a, (5, 3, 1)), (b, (5, 3, 1)), (1.35, (-6, -3, -1)), (1.55, (-3, -1, 0)), (2.05, (-5, -2, -1)), (2.55, (1, 1, 0))),
        head=c((0, (3, 0, 0)), (b, (6, 0, 0)), (.92, (3, 0, 0)), (1.18, (-22, -1, -1)), (1.42, (-24, -2, -2)), (1.56, (-14, -1, -1)), (1.78, (-22, 1, 1)), (1.98, (-17, 1, 1)), (2.14, (-20, 1, 1)), (2.48, (2, 1, 1)))), hammer, tongs, turn)


def build(only=None):
    T = times("tolk")["clips"]
    return [dict(work=work, talk=talk)[n](T[n]["length"]) for n in (only or NAMES)]
