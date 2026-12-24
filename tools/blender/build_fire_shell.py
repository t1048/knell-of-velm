"""灯持ちが投げて飛ぶ玉 (火の付いた油の小壺) を assets/characters/lantern_bearer/fire_shell.glb に書き出す。
blender --background --python tools/blender/build_fire_shell.py     (約 15 秒)
原点 = 玉の中心、首 = +Y。形は灯持ちの部品 Shell と同じ。燃える油布だけ別の面 (素材 shell_ember)。炎と煙は効果の担当が足す。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from kov import export, materials, mesh, render  # noqa: E402
import lantern_bearer_model as M  # noqa: E402

NAME, ROOT = "fire_shell", os.path.dirname(os.path.dirname(HERE))
bpy.ops.wm.read_factory_settings(use_empty=True)
parts = M.shell()
ob = mesh.assemble(parts, NAME, materials.make(["lan_clay", "lan_ember"], M.EXTRA))
mesh.pack_uv(ob, .008)
me = ob.data
was = [me.materials[p.material_index].name for p in me.polygons]
materials.bake(ob, 256, 12, os.path.join(HERE, "_tmp", "bake"), NAME)
ember = me.materials[0].copy()
ember.name = "shell_ember"
me.materials.append(ember)
me.polygons.foreach_set("material_index", [int(n == "lan_ember") for n in was])
print("TRIS", NAME, sum(p.tris() for p in parts))
export.glb(os.path.join(ROOT, "assets", "characters", "lantern_bearer", NAME + ".glb"), [ob])
st = render.stage(floor=False)
render.contact([render.shot(st, a, 12, (0, 0, .01), .75, (420, 420)) for a in (0, 90, 200)], 3, os.path.join(ROOT, "docs", "screenshots", "chr15", NAME + ".png"))
