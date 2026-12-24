"""塩の聖女イゼルを組み立てて assets/characters/izel/izel.glb を書き出す。塩の刃も同じ glb に入る (メッシュ Blades)。
blender --background --python tools/blender/build_izel.py -- [引数]   引数と流れは kov/build.py の先頭。
  --trial   待機のほかに、下見の動き (歩き・走り・ひざまずき) も入れる。--out と一緒に使い、assets には入れない
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kov import build  # noqa: E402
import izel_clips  # noqa: E402
import izel_model  # noqa: E402

C, PX = (.0, .12, 1.22), (520, 680)
build.run(build.Character(
    "izel", izel_model, izel_clips.build, shots="chr19", bake=2048, size=1.35,
    views=[(az, 5, C, 7.2, PX) for az in (0, 40, 90, 140, 180, 270)],
    closeups=[(12, 2, (0, 0, 1.95), 2.3), (165, 12, (0, .05, 1.85), 2.9), (70, 6, (.1, 0, 1.55), 2.6), (-30, 8, (-.25, -.15, 1.08), 1.6), (35, 8, (.28, -.1, 1.08), 1.6), (120, 14, (0, .35, .35), 3.4), (0, 3, (0, 0, 1.35), 2.6), (95, 4, (.1, 0, .85), 3.0)]))
