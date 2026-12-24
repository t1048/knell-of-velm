"""塩の槍兵を組み立てて assets/characters/salt_lancer/salt_lancer.glb を書き出す。槍も同じ glb に入る。
blender --background --python tools/blender/build_salt_lancer.py -- [引数]   引数と流れは kov/build.py の先頭。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kov import build  # noqa: E402
import salt_lancer_clips  # noqa: E402
import salt_lancer_model  # noqa: E402

C, PX = (.05, -.15, 1.30), (540, 660)
build.run(build.Character(
    "salt_lancer", salt_lancer_model, salt_lancer_clips.build, shots="chr16", size=1.45,
    views=[(az, 5, C, 6.6, PX) for az in (0, 40, 90, 140, 180, 270)],
    closeups=[(15, 2, (0, -.10, 1.62), 2.1), (155, 14, (0, .10, 1.45), 2.6), (-35, 8, (-.10, -.25, 1.10), 2.4), (30, 6, (.05, 0, .45), 2.6)]))
