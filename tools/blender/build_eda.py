"""岸守のエダを組み立てて assets/characters/eda/eda.glb を書き出す。腰掛け・杖・籠・網も同じ glb に入る。
blender --background --python tools/blender/build_eda.py -- [引数]   引数と流れは kov/build.py の先頭。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kov import build  # noqa: E402
import eda_clips  # noqa: E402
import eda_model  # noqa: E402

C, PX = (.02, -.04, .56), (560, 560)
build.run(build.Character(
    "eda", eda_model, eda_clips.build, shots="chr11", size=.72,
    views=[(az, 9, C, 3.3, PX) for az in (0, 40, 90, 140, 180, 270)],
    closeups=[(12, -6, (0, -.15, .95), 1.35), (35, 16, (0, -.22, .66), 1.35), (150, 20, (0, .05, .75), 2.0), (-35, 14, (0, -.25, .30), 2.0)]))
