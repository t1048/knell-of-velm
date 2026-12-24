"""鐘割りを組み立てて assets/characters/bell_breaker/bell_breaker.glb を書き出す。背の鐘と大槌も同じ glb に入る。
blender --background --python tools/blender/build_bell_breaker.py -- [引数]   引数と流れは kov/build.py の先頭。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kov import build  # noqa: E402
import bell_breaker_clips  # noqa: E402
import bell_breaker_model  # noqa: E402

PX, C = (560, 680), (0, .05, 1.46)
build.run(build.Character(
    "bell_breaker", bell_breaker_model, bell_breaker_clips.build, shots="chr18b", bake=2048, size=1.62,
    views=[(az, 5, C, 7.4, PX) for az in (0, 40, 90, 140, 180, 270)],
    closeups=[(5, 0, (0, -.35, 2.15), 3.4), (195, 14, (0, .4, 2.0), 4.0), (-35, 8, (-.40, -.55, 1.75), 2.6), (40, 6, (.1, -.45, 1.95), 2.6),
              (-20, 10, (-.50, -.75, .30), 3.0), (90, 6, (0, .4, 1.9), 4.4), (30, 8, (.15, 0, .55), 3.4), (15, 30, (-.15, -.9, 1.9), 1.9)]))
