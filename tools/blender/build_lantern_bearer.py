"""灯持ちを組み立てて assets/characters/lantern_bearer/lantern_bearer.glb を書き出す。提灯も同じ glb に入る。
blender --background --python tools/blender/build_lantern_bearer.py -- [引数]   引数と流れは kov/build.py の先頭。
投げて飛ぶ玉だけの glb は build_fire_shell.py。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kov import build  # noqa: E402
import lantern_bearer_clips  # noqa: E402
import lantern_bearer_model  # noqa: E402

C, PX = (.12, 0, .90), (460, 640)
build.run(build.Character(
    "lantern_bearer", lantern_bearer_model, lantern_bearer_clips.build, shots="chr15", size=1.12,
    views=[(az, 6, C, 4.7, PX) for az in (0, 40, 90, 140, 180, 270)],
    closeups=[(15, 0, (0, -.25, 1.50), 1.5), (30, 5, (.62, -.30, 1.22), 1.5), (-35, 8, (-.15, -.2, .95), 1.7), (160, 14, (0, .1, 1.25), 2.0)]))
