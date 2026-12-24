"""潮起きの民を組み立てて assets/characters/risen_folk/risen_folk.glb を書き出す。
blender --background --python tools/blender/build_risen_folk.py -- [引数]   引数と流れは kov/build.py の先頭。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kov import build  # noqa: E402
import risen_folk_clips  # noqa: E402
import risen_folk_model  # noqa: E402

build.run(build.Character(
    "risen_folk", risen_folk_model, risen_folk_clips.build, shots="chr5",
    closeups=[(20, 2, (0, -.30, 1.32), 1.7), (150, 22, (0, -.05, 1.25), 1.9), (55, 5, (.1, -.25, .72), 1.6), (25, 14, (0, 0, .25), 1.8)]))
