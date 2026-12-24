"""渡し守ガルムを組み立てて assets/characters/garum/garum.glb を書き出す。大櫂も同じ glb に入る (メッシュ Oar)。
blender --background --python tools/blender/build_garum.py -- [引数]   引数と流れは kov/build.py の先頭。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kov import build  # noqa: E402
import garum_clips  # noqa: E402
import garum_model  # noqa: E402

WIDE, C = (620, 700), (-.45, 0, 1.75)
build.run(build.Character(
    "garum", garum_model, garum_clips.build, shots="chr10", bake=2048, size=2.1,
    views=[(az, 5, C, 8.6, WIDE) for az in (0, 40, 90, 140, 180, 270)],
    closeups=[(10, -4, (0, -.35, 2.05), 3.4), (150, 14, (.1, .2, 1.9), 4.6), (25, 5, (0, -.35, 1.45), 3.0), (30, 12, (0, 0, .45), 3.0),
              (-35, 8, (-.42, -.6, 1.6), 1.7), (35, 8, (.12, -.6, 1.15), 1.7), (0, 4, (-2.3, 0, 3.3), 3.6), (-90, 20, (0, .1, 2.2), 4.6)]))
