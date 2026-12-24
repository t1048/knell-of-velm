"""潮起きの兵を組み立てて assets/characters/risen_soldier/risen_soldier.glb を書き出す。剣と盾も同じ glb に入る。
blender --background --python tools/blender/build_risen_soldier.py -- [引数]   引数と流れは kov/build.py の先頭。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kov import build  # noqa: E402
import risen_soldier_clips  # noqa: E402
import risen_soldier_model  # noqa: E402

C, PX = (0, 0, .92), (420, 640)
build.run(build.Character(
    "risen_soldier", risen_soldier_model, risen_soldier_clips.build, shots="chr7", size=1.12,
    views=[(az, 6, C, 4.7, PX) for az in (0, 40, 90, 140, 180, 270)],
    closeups=[(20, 2, (0, -.12, 1.55), 1.9), (150, 18, (.05, 0, 1.40), 2.2), (-40, 8, (0, -.05, 1.10), 2.4), (28, 8, (.10, -.2, .45), 2.2)]))
