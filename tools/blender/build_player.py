"""主人公「鳴らし手」を組み立てて assets/characters/player/player.glb を書き出す。
blender --background --python tools/blender/build_player.py -- [引数]   引数と流れは kov/build.py の先頭。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
from kov import build, render  # noqa: E402
import player_clips  # noqa: E402
import player_model  # noqa: E402


ARMS = {"sword": "keeper_sword", "cleaver": "cleaver", "spear": "long_spear", "royal": "royal_sword"}      # クリップの名前の頭 -> 右手の武器


def show_vial(clip=None, t=0.0):
    """手に持つ瓶は、drink の瓶を持っている間だけ見せる。右手の武器は、クリップの名前で選ぶ (--arm cleaver なら、どのクリップでも大鉈)。"""
    arm = build.opt("--arm", ARMS.get(clip.name.split("_")[0] if clip else "", "keeper_sword"))
    a, b = clip.events.get("vial", (9, 9)) if clip else (9, 9)
    for o in bpy.data.objects:
        if o.get("held") == "clear_vial":
            o.hide_render = not a <= t <= b
        elif "held" in o:                       # 大鐘の綱は両手で引く。剣も盾も持たない
            o.hide_render = bool(clip) and clip.events.get("weapons") is False or o["held"] in ARMS.values() and o["held"] != arm


def hands(job):
    """握りの拡大 (--sheets hands): 待機の右手・左手と、斬る瞬間の右手。"""
    st, shots = render.stage(floor=False), []
    show_vial()
    for clip, fr, bone, az, el in (("idle", 0, "WeaponR", -60, 10), ("idle", 0, "WeaponR", 30, 5), ("idle", 0, "WeaponR", -120, 20), ("idle", 0, "WeaponL", 200, 25), ("idle", 0, "WeaponL", 130, 5),
                                   ("sword_light_1", 7, "WeaponR", -60, 10), ("sword_light_1", 11, "WeaponR", -60, 25), ("sword_light_1", 14, "WeaponR", 0, 20), ("run_f", 0, "WeaponR", -80, 10), ("dodge_f", 9, "WeaponR", 0, 20)):
        job.arm.animation_data.action = bpy.data.actions[clip]
        bpy.context.scene.frame_set(fr)
        shots.append(render.shot(st, az, el, tuple(job.arm.pose.bones[bone].matrix.translation), 1.0, (420, 420), lens=60))
    render.contact(shots, 5, os.path.join(job.shots, "grip.png"))


build.run(build.Character(
    "player", player_model, player_clips.build, bake=2048, stand=False,
    held=[("weapons/keeper_sword", "WeaponR"), ("weapons/cleaver", "WeaponR"), ("weapons/long_spear", "WeaponR"), ("weapons/royal_sword", "WeaponR"), ("weapons/keeper_shield", "WeaponL"), ("player/clear_vial", "WeaponR")],
    show=show_vial, extra_sheets={"hands": hands}))
