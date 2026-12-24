"""癖 (kov/shared.py の Manner) の試し着せ。敵の形ができる前に、主人公の体で共通の動きを見る。
  blender --background --python tools/blender/try_manner.py -- --reuse --no-glb --sheets [walk_f,stagger,...] --fast --shots <行 ID>/manner
先に build_player.py を 1 回動かしておく (形は _tmp/player.blend を開くだけ。assets は変えない)。値を変えて、何度でも動かしてよい。
骨の長さは主人公のまま (Build の変化は見られない)。体格を変えた数値だけを見るなら、Manner(Rig(Build(...))) を anim.build に渡す。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kov import build, shared, shared_hits  # noqa: E402
from kov.rig import Rig  # noqa: E402
import player_model  # noqa: E402

if "--no-glb" not in build.ARGS or "--reuse" not in build.ARGS:
    sys.exit("--reuse --no-glb を付ける (主人公の glb を書き換えないため)")

# 剣と盾を構える、背筋の伸びた兵に近い癖。CHR-7 の出発点
M = shared.Manner(Rig(), hunch=16, crouch=.06, skew=.3, head=(6, 0, 3), loose=.2, drag=(0, .25), sway=1.2, weight=1.1,
                  hold=dict(handR=(-.30, -.20, -.36), blade=(.10, -1, .25), elbowR=(-.8, .6, -.4), handL=(.20, -.34, -.14), shield=(.35, -1, .05), elbowL=(.9, .2, -.7)),
                  limp=dict(blade=(-.1, -.7, -.7), shield=(1, -.3, 0)))


def clips():
    return [shared.idle(M, 2.8), shared.gait(M, 1.1, 1.6), shared.gait(M, 1.1, 1.3, "strafe_l", heading=90, hip_yaw=40), shared.gait(M, .75, 3.8, "run_f", run=True),
            shared_hits.hit_light(M, .5), shared_hits.stagger(M, 2.6), shared_hits.crit_victim(M, 2.4), shared_hits.death(M, 2.2)]


build.run(build.Character("player", player_model, clips, shots="manner", held=[("weapons/keeper_sword", "WeaponR"), ("weapons/keeper_shield", "WeaponL")]))
