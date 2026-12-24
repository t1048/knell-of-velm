"""無名の巡礼を組み立てて assets/characters/pilgrim/pilgrim.glb を書き出す。荷 3 つと杖も同じ glb に入る。
blender --background --python tools/blender/build_pilgrim.py -- [引数]   引数と流れは kov/build.py の先頭。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kov import build  # noqa: E402
import pilgrim_clips  # noqa: E402
import pilgrim_model  # noqa: E402

C, PX = (.0, .02, .92), (440, 700)
build.run(build.Character(
    "pilgrim", pilgrim_model, pilgrim_clips.build, shots="chr11", size=1.0,
    views=[(az, 6, C, 4.7, PX) for az in (0, 40, 90, 140, 180, 270)],
    closeups=[(14, 0, (0, -.05, 1.14), 1.5), (-40, 6, (-.10, -.05, .78), 1.7), (165, 10, (0, .15, 1.10), 2.6), (30, 10, (0, 0, .35), 1.9)]))
