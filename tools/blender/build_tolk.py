"""鋳掛けのトルクを組み立てて assets/characters/tolk/tolk.glb を書き出す。槌・やっとこ・金床も同じ glb に入る。
blender --background --python tools/blender/build_tolk.py -- [引数]   引数と流れは kov/build.py の先頭。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kov import build  # noqa: E402
import tolk_clips  # noqa: E402
import tolk_model  # noqa: E402

C, PX = (.0, -.10, .84), (480, 640)
build.run(build.Character(
    "tolk", tolk_model, tolk_clips.build, shots="chr11",
    views=[(az, 7, C, 4.5, PX) for az in (0, 40, 90, 140, 180, 270)],
    closeups=[(15, -4, (0, -.12, 1.42), 1.6), (-60, 8, (-.10, 0, .86), 1.6), (30, 14, (0, -.40, .95), 2.0), (90, 6, (0, -.1, .55), 2.3)]))
