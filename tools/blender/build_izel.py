"""塩の聖女イゼルを組み立てて assets/characters/izel/izel.glb を書き出す。塩の刃も同じ glb に入る (メッシュ Blades)。
blender --background --python tools/blender/build_izel.py -- [引数]   引数と流れは kov/build.py の先頭。
刃をしまっている場面 (登場の 3.8 秒まで、撃破の 0.6 秒から) は、コマ並びの画像でも刃を隠す。ゲームでは events の blade で出し入れする。
"""
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kov import build  # noqa: E402
import izel_clips  # noqa: E402
import izel_model  # noqa: E402



def show(clip, t):
    """撮る直前に、刃を見せるか隠すかを決める。"""
    ob = bpy.data.objects.get("Blades")
    if ob:
        ob.hide_render = (clip.name == "intro" and t < 3.8) or (clip.name == "death" and t > .3)


C, PX = (.0, .12, 1.22), (520, 680)
build.run(build.Character(
    "izel", izel_model, izel_clips.build, shots="chr20", show=show, bake=2048, size=1.35,
    views=[(az, 5, C, 7.2, PX) for az in (0, 40, 90, 140, 180, 270)],
    closeups=[(12, 2, (0, 0, 1.95), 2.3), (165, 12, (0, .05, 1.85), 2.9), (70, 6, (.1, 0, 1.55), 2.6), (-30, 8, (-.25, -.15, 1.08), 1.6), (35, 8, (.28, -.1, 1.08), 1.6), (120, 14, (0, .35, .35), 3.4), (0, 3, (0, 0, 1.35), 2.6), (95, 4, (.1, 0, .85), 3.0)]))
