"""沈王オルドレンを組み立てて assets/characters/oldren/oldren.glb を書き出す。王冠と両手剣は体と同じメッシュ、弔い布 (Shroud) と布の下の頭 (Bare) は別のメッシュ。
blender --background --python tools/blender/build_oldren.py -- [引数]   引数と流れは kov/build.py の先頭。
--try を付けると、下見の動き (oldren_clips.py の TRY) も使える。--out と一緒なら、下見の動きの入った glb を assets の外へ書く。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kov import build  # noqa: E402
import oldren_clips  # noqa: E402
import oldren_model  # noqa: E402

C, PX = (-.05, 0, 1.50), (560, 700)
build.run(build.Character(
    "oldren", oldren_model, oldren_clips.build, shots="chr21", bake=2048, size=1.72,
    views=[(az, 5, C, 8.4, PX) for az in (0, 40, 90, 140, 180, 270)],
    closeups=[(8, 0, (0, -.1, 2.50), 2.5), (-40, 10, (0, 0, 2.45), 2.9), (160, 14, (0, .1, 2.30), 3.4), (0, 2, (0, -.2, 2.02), 2.0), (-40, 8, (-.5, -.3, 1.45), 2.2), (35, 8, (.25, -.5, 1.55), 2.0), (20, 8, (0, 0, .75), 3.6), (150, 14, (0, .5, .45), 4.2)]))
