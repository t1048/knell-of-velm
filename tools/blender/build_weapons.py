"""武器と盾の glb を作る。
blender --background --python tools/blender/build_weapons.py -- [--bake 1024] [--look] [--shots フォルダ] [名前 ...]
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import bpy  # noqa: E402
from kov import export, materials, mesh, render  # noqa: E402
from kov.rig import Rig  # noqa: E402
import numpy as np  # noqa: E402
import weapons_model as W  # noqa: E402

OUT = os.path.join(ROOT, "assets", "characters", "weapons")
VIAL_OUT = os.path.join(ROOT, "assets", "characters", "player")      # 回復で手に持つ瓶は主人公だけの物
SHOTS = os.path.join(ROOT, "docs", "screenshots", "a0")
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SHOTS = SHOTS if "--shots" not in ARGS else os.path.join(ROOT, "docs", "screenshots", ARGS[ARGS.index("--shots") + 1])
SIZE = int(ARGS[ARGS.index("--bake") + 1]) if "--bake" in ARGS else 1024


def shield_side():
    r = Rig()
    return float(np.sign(np.dot(r["WeaponL"].R[:, 0], r.hand["Left"]["along"])))


ITEMS = {"keeper_sword": lambda: W.keeper_sword(), "cleaver": lambda: W.cleaver(), "long_spear": lambda: W.long_spear(), "royal_sword": lambda: W.royal_sword(), "keeper_shield": lambda: W.keeper_shield(shield_side()), "clear_vial": lambda: W.clear_vial()}
names = [a for a in ARGS if a in ITEMS] or list(ITEMS)
for name in names:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    materials.GRAPHS.clear()
    render.STAGE.clear()                                # 前の武器の灯りは、上の初期化で消えている
    part = ITEMS[name]()
    mats = materials.make(sorted(set(part.mat)), W.extra_materials(shield_side()))
    ob = mesh.assemble([part], name, mats)
    mesh.pack_uv(ob, .006)
    print("TRIS", name, part.tris(), "dims", tuple(round(x, 3) for x in ob.dimensions))
    if "--look" not in ARGS:
        materials.bake(ob, SIZE, 12, os.path.join(HERE, "_tmp", "bake"), name)
        export.glb(os.path.join(VIAL_OUT if name == "clear_vial" else OUT, name + ".glb"), [ob])
    st = render.stage(floor=False)
    long = name in ("keeper_sword", "cleaver", "long_spear", "royal_sword")
    c = (0, 0, .69 if name == "long_spear" else .40) if long else (0, -.05, 0)
    d = (5.2 if name == "long_spear" else 3.0) if long else 2.4
    big = [render.shot(st, a, 8, c, d, (420, 620)) for a in (0, 60, 90, 180)]
    if long:
        big = [render.shot(st, 90, 5, c, d, (420, 620)), render.shot(st, 60, 5, c, d, (420, 620)), render.shot(st, 75, 12, (0, 0, 0), .95, (420, 620)), render.shot(st, 20, -20, (0, 0, -.03), .8, (420, 620))]
    if name == "long_spear":
        big[2:] = [render.shot(st, 75, 12, (0, 0, 1.44), 1.6, (420, 620)), render.shot(st, 40, 5, (0, 0, -.13), 1.4, (420, 620))]
    elif name == "royal_sword":
        big[2:] = [render.shot(st, 75, 12, (0, 0, .06), 1.2, (420, 620)), render.shot(st, 60, 5, (0, 0, .85), 1.3, (420, 620))]
    render.contact(big, 4, os.path.join(SHOTS, f"weapon_{name}.png"))
