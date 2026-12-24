"""区域 D「大鐘楼」の部品 4 の一覧 (KIT-5)。parts.py が読み込む。書き方は parts_tomb.py と同じ。"""
import numpy as np

import parts_gear as G
import parts_great_bell as B
import parts_remains as R

O = (0, 0, 0)
box = lambda size, at, **k: dict(shape="box", size=size, at=at, **k)
P3 = lambda q: [round(float(x), 4) for x in q]


def great_bell():
    n = "great_bell_"
    out = [(n + "beam", B.great_bell_beam(), "kit", O, None), (n + "bell", B.great_bell_bell(), "kit", (0, B.AXLE, 0), None), (n + "bell_marks", B.great_bell_marks(), "kit_marks", O, n + "bell"),
           (n + "clapper", B.great_bell_clapper(), "kit", (0, B.HINGE - B.AXLE, 0), n + "bell"), (n + "clapper_glow", B.great_bell_clapper_glow(), "kit_echo", O, n + "clapper")]
    out += [(f"{n}wedge_{k}", B.great_bell_wedge(k), "kit", tuple(P3(B.wedge_place(k)[0])), None) for k in range(4)]
    return out + [(n + "rope", B.great_bell_rope(), "kit", (0, B.ROPE_TOP, 0), None)]


NODES = {
    "great_bell": great_bell,
    "gear_6": lambda: [(f"gear_6_{'ab'[v]}", G.gear_6(v), "kit", O, None) for v in range(2)],
    "round_table": lambda: [("round_table_a", R.round_table(), "kit", O, None)],
    "bed_child": lambda: [("bed_child_a", R.bed_child(), "kit", O, None), ("bed_child_a_marks", R.bed_child_marks(), "kit_marks", O, "bed_child_a")],
}
PARTS = {
    "great_bell": (None, 1, 7000, [], 1, {}),
    "gear_6": (None, 2, 1400, [dict(shape="cylinder", radius=3, height=.6, at=[0, .3, 0], only_for=["gear_6_a"]), box([6, 6, .6], [0, 3, 0], only_for=["gear_6_b"])], 2, {}),
    "round_table": (None, 1, 2600, [box([1.30, .80, 2.7], [-.72, .40, 0]), box([1.35, .66, 2.7], [.86, .33, .05]), box([.60, 1.5, .66], [R.KING[0], .75, R.KING[1]])], 2, {}),
    "bed_child": (None, 1, 2000, [box([1.2, .6, 2.0], [0, .3, 0])], 1, {}),
}
SURFACE = {"gear_6": "metal", "round_table": "wood", "bed_child": "wood"}


def wedge_note(k):
    at, out, _ = B.wedge_place(k)
    dip, yaw, _ = B.WEDGE[k]
    side = np.array([out[2], 0, -out[0]])                       # 楔の横の向き。これを軸に、傾きの分だけ戻すと床に寝る
    return {"node": f"great_bell_wedge_{k}", "at": P3(at), "out": P3(out), "length": 2.1, "lie_axis": P3(side), "lie_degrees": round(float(dip), 1), "rest_y": round(B.FLOOR + .20, 3)}


NOTES = {
    "great_bell": {
        "place": {"origin": "口の高さの真ん中", "above_floor": 9.0, "ceiling": 18.0, "top": 9.5},
        "axes": [{"node": "great_bell_bell", "at": [0, B.AXLE, 0], "axis": "X", "swing_degrees": 5},
                 {"node": "great_bell_clapper", "at": [0, B.HINGE - B.AXLE, 0], "parent": "great_bell_bell", "axis": "X", "swing_degrees": 12}],
        "wedges": [wedge_note(k) for k in range(4)],
        "loose_wedge": f"great_bell_wedge_{B.LOOSE}",
        "glow_nodes": ["great_bell_clapper_glow", "great_bell_bell_marks"],
        "light": {"at": [0, .2, 0], "color": "#A9E4F0", "energy": 1.2, "range": 10, "shadow": False},
        "rope": {"node": "great_bell_rope", "at": [0, B.ROPE_TOP, 0], "hands_above_floor": [1.73, 1.56], "stand": [0, .4], "moves": "rope_up"},
        "hidden_at_start": ["great_bell_clapper_glow", "great_bell_rope"],
    },
    "gear_6": {"walk": {"node": "gear_6_a", "top": .6}, "open": "gear_6_b", "axis": {"gear_6_a": {"at": [0, .3, 0], "axis": "Y"}, "gear_6_b": {"at": [0, 3, 0], "axis": "Z"}}, "teeth": 24, "mesh_distance": 5.62},
    "round_table": {"looks_to": "-X"},
    "bed_child": {"markers": {"toy": {"at": P3((R.STAND[0], R.STAND[1] + .2, R.STAND[2])), "yaw": 90}}},
}
