"""区域 B「沈み街」の部品 11 の一覧 (KIT-3)。parts.py が読み込む。書き方は parts_shore.py と同じ。"""
import numpy as np

import parts_canal as C
import parts_forge as F
import parts_house as H
import parts_roof as R
import parts_wares as W

O = (0, 0, 0)
ABC = "abcd"
box = lambda size, at, **k: dict(shape="box", size=size, at=at, **k)
only = lambda part, v: dict(only_for=[f"{part}_{x}" for x in v])


def kinds(name, fn, n, marks=None, marked=None):
    out = []
    for v in range(n):
        node = f"{name}_{ABC[v]}"
        out.append((node, fn(v), "kit", O, None))
        if marks and (marked is None or v in marked):
            out.append((node + "_marks", marks(v), "kit_marks", O, node))
    return out


def tide_gate_4():
    n = "tide_gate_4_"
    return [(n + "frame", C.tide_gate_frame(), "kit", O, None), (n + "wheel", C.tide_gate_wheel(), "kit", C.AXLE, None), (n + "door", C.tide_gate_door(), "kit", O, None),
            *[(n + "mark_" + k, C.tide_gate_mark(k), "kit_marks", O, n + "door") for k in "ab"]]


NODES = {
    "house_8": lambda: kinds("house_8", H.house_8, 4, H.house_8_marks),
    "roof_4": lambda: kinds("roof_4", R.roof_4, 3),
    "roof_ridge_4": lambda: kinds("roof_ridge_4", R.roof_ridge_4, 3),
    "canal_4": lambda: kinds("canal_4", C.canal_4, 2),
    "bridge_6": lambda: kinds("bridge_6", C.bridge_6, 1),
    "chimney": lambda: kinds("chimney", R.chimney, 2),
    "stall_3": lambda: kinds("stall_3", W.stall_3, 3),
    "tide_gate_4": tide_gate_4,
    "forge_set": lambda: kinds("forge_set", F.forge_set, 2) + [("forge_set_ember", F.forge_ember(), "kit_glow", O, None)],
    "cloth_2": lambda: kinds("cloth_2", W.cloth_2, 3, W.cloth_2_marks, (2,)),
    "barrel": lambda: kinds("barrel", W.barrel, 3),
}
P3 = lambda q: [round(float(x), 4) for x in q]
# 屋根の当たり: 瓦の山と谷の間の高さを通る 1 枚の坂。厚さ 0.4 m
ROOF = [dict(shape="hull", points=[P3(R.on(x, z, h)) for x in (-2, 2) for z in (-2, 2) for h in (R.STAND, R.STAND - .4)], ramp_degrees=15)]
# 棟: 屋根から 38 度で上がり、真ん中が平ら。縁で足が引っかからない
RIDGE = dict(shape="hull", points=[[x, y, s * z] for x in (-2, 2) for s in (-1, 1) for y, z in ((.17, .15), (-.075, .50), (-.30, .50))], not_for=["roof_ridge_4_c"])
VERGE = dict(shape="hull", points=[P3(R.on(0, z, h) + (s * x, 0, 0)) for z in (-2, 2) for s in (-1, 1) for x, h in ((.13, .17), (.30, .03), (.30, -.24))], only_for=["roof_ridge_4_c"])
PARTS = {
    "house_8": (None, 4, 1200, [box([8, 6, 2], [0, 3, 0])], 3, {}),
    "roof_4": (None, 3, 500, ROOF, 3, {}),
    "roof_ridge_4": (None, 3, 240, [RIDGE, VERGE], 3, {}),
    "canal_4": (None, 2, 160, [box([4, .6, .5], [0, -.3, -.25]), box([4, .3, .5], [0, -.45, .25])], 3, {}),
    "bridge_6": (None, 1, 500, [box([4, .6, 6], [0, -.3, 0])] + [dict(shape="cylinder", radius=.22, height=.66, at=[s * 1.70, .33, t * 2.70], layers=[2]) for s in (-1, 1) for t in (-1, 1)], 3, {}),
    "chimney": (None, 2, 260, [box([1.2, 2.8, 1.2], [0, 1.0, 0])], 3, {}),
    "stall_3": (None, 3, 900, [box([3, 1, 1.6], [0, .5, 0])], 2, {}),
    "tide_gate_4": (None, 1, 1800, [box([3.9, 4.5, .4], [0, 2.25, 0], follows="tide_gate_4_door")], 2, {}),
    "forge_set": (None, 2, 2600, [box([1.5, 2.4, 1.2], [F.FX, 1.2, -.40]), box([.36, .7, .36], [float(F.ANVIL[0]), .35, float(F.ANVIL[2])], layers=[2]), box([2.34, 2.05, .45], [.77, 1.025, -.775])], 1, {}),
    "cloth_2": (None, 3, 160, [], 3, {}),
    "barrel": (None, 3, 220, [dict(shape="cylinder", radius=.45, height=1.1, at=[0, .55, 0], layers=[2], not_for=["barrel_c"]), dict(shape="cylinder", radius=.45, height=.82, at=[0, .41, 0], layers=[2], only_for=["barrel_c"])], 2, {}),
}
SURFACE = {"stall_3": "wood", "barrel": "wood", "tide_gate_4": "metal"}
_g = "tide_gate_4_"
NOTES = {
    # 表で形違いを書かないと、open_top_only の形は選ばれない (落ちる縁・端・横の縁は、置く人が決める)
    "roof_4": {"rise": round(R.RISE, 4), "open_top_only": ["roof_4_c"], "edge": "roof_4_c"},
    "roof_ridge_4": {"open_top_only": ["roof_ridge_4_b", "roof_ridge_4_c"]},
    "house_8": {"eaves_front": ["house_8_a", "house_8_b"], "gable_front": ["house_8_c", "house_8_d"]},
    "tide_gate_4": {"fits": "arch_4", "axes": [{"node": _g + "wheel", "at": list(C.AXLE), "axis": "X", "turns_per_meter": round(1 / (2 * np.pi * .125), 3)}],
                    "slides": [{"node": _g + "door", "open": [0, C.LIFT, 0]}], "choose_one": [_g + "mark_a", _g + "mark_b"], "glow_nodes": [_g + "mark_a", _g + "mark_b"],
                    "light": {"at": [0, C.EYE, 1.2], "color": "#A9E4F0", "energy": 1.2, "range": 10, "shadow": False}},
    "forge_set": {"states": {"cold": {"show": [], "hide": ["forge_set_ember"], "light": False}, "lit": {"show": ["forge_set_ember"], "hide": [], "light": True}},
                  "light": {"at": [F.FX, .85, .55], "color": "#FF8A3A", "energy": 2.0, "range": 8, "shadow": False},
                  "markers": {"tolk": {"at": P3(F.STAND), "yaw": 180}, "hit": {"at": P3(F.ANVIL)}, "note": {"at": [1.72, F.SHELF_Y[0], -.72]}}},
    "barrel": {"kinds": {"barrel_a": "樽", "barrel_b": "ふたの割れた樽", "barrel_c": "染め桶"}},
}
