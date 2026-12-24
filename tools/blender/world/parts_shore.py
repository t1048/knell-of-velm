"""区域 A「弔いの岸」の部品 17 の一覧 (KIT-2。暮らしの跡 7 つは WLD-6)。parts.py が読み込む。書き方は parts_more.py と同じ。"""
import numpy as np

import parts_boats as B
import parts_coast as C
import parts_gate as T
import parts_graves as G
import parts_hut as H
import parts_life as L

O = (0, 0, 0)
ABC = "abc"


def wrap(P):
    """点を包む凸形 (24 点まで)。"""
    dirs = [(np.cos(a), y, np.sin(a)) for y, n in ((-.6, 6), (.15, 8), (1.2, 6)) for a in np.arange(n) * 2 * np.pi / n + .2] + [(0, 1, 0), (.1, -1, 0)]
    return [list(map(float, p)) for p in sorted({tuple(np.round(P[int(np.argmax(P @ np.array(d)))], 3)) for d in dirs})]


box = lambda size, at, **k: dict(shape="box", size=size, at=at, **k)
only = lambda part, *v: dict(only_for=[f"{part}_{x}" for x in v])


def kinds(name, fn, n, marks=None):
    out = []
    for v in range(n):
        node = f"{name}_{ABC[v]}"
        out.append((node, fn(v), "kit", O, None))
        if marks:
            out.append((node + "_marks", marks(v), "kit_marks", O, node))
    return out


def hut_8():
    return kinds("hut_8", H.hut_8, 2) + [("hut_8_door", H.hut_8_door(), "kit", (H.DOOR_X + H.HINGE, 0, H.DOOR_Z), None)]


def great_gate_6():
    n = "great_gate_6_"
    out = [(n + "frame", T.gate_frame(), "kit", O, None)]
    for side, s in (("l", -1), ("r", 1)):
        door = n + "door_" + side
        out.append((door, T.great_gate_leaf(s), "kit", (s * T.HINGE, 0, 0), None))
        key = "a" if s < 0 else "b"
        out += [(n + "mark_" + key, T.gate_mark(key, s), "kit_marks", O, door), (n + "mark_c_" + side, T.gate_mark("c", s), "kit_marks", O, door),
                (n + "seam_" + side, T.gate_seam(s), "kit_marks", O, door)]
    return out


NODES = {
    "pier_4": lambda: kinds("pier_4", C.pier_4, 3),
    "aqueduct_8": lambda: kinds("aqueduct_8", C.aqueduct_8, 2),
    "hut_8": hut_8, "great_gate_6": great_gate_6,
    "boat_a": lambda: kinds("boat_a", B.boat_a, 2),
    "wreck_12": lambda: kinds("wreck_12", B.wreck_12, 2),
    "grave_a": lambda: kinds("grave_a", G.grave_a, 3, G.grave_a_marks),
    "grave_b": lambda: kinds("grave_b", G.grave_b, 2),
    "post_3": lambda: kinds("post_3", G.post_3, 2, G.post_3_marks),
    "net_rack": lambda: kinds("net_rack", G.net_rack, 2, G.net_rack_marks),
    "tub_a": lambda: kinds("tub_a", L.tub_a, 2), "firewood": lambda: kinds("firewood", L.firewood, 2), "gear": lambda: kinds("gear", L.gear, 3) + [("gear_c_marks", L.gear_marks(2), "kit_marks", O, "gear_c")],
    "sand_drift": lambda: kinds("sand_drift", L.sand_drift, 2), "paving_gap": lambda: kinds("paving_gap", L.paving_gap, 2),
    "small_coffin": lambda: kinds("small_coffin", L.small_coffin, 1),
}
# 難破船の当たり。中へは入れない。低い所はレイヤー 2 (カメラを遮らない)、板の残る左の舷と舳先だけ 1
_a, _b = (np.array(B.wreck_12(v).P) for v in (0, 1))
_hull = lambda P, v, layers: dict(shape="hull", points=wrap(P), layers=layers, only_for=[f"wreck_12_{v}"])
_bow = _a[(_a[:, 2] > 4.3) & (_a[:, 1] < 4.6)]
_left = _a[(_a[:, 0] < -1.15) & (_a[:, 1] < 2.6) & (_a[:, 2] < 4.4)]
_low = lambda P: P[(P[:, 1] < 1.0) & (P[:, 1] > -.3)] * (1, 1, 1)
_mast = np.array([p + np.array(d) * .17 for p in B.MAST[[0, 2]] for d in ((1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1))])
WRECK = [_hull(_low(_a), "a", [2]), _hull(_left[_left[:, 2] < 0], "a", [1]), _hull(_left[_left[:, 2] >= 0], "a", [1]), _hull(_bow, "a", [1]), _hull(_mast, "a", [2]),
         _hull(_b[(_b[:, 1] < 1.0) & (_b[:, 1] > .12)], "b", [2])]
PARAPET = lambda x, long, s: box([long, 1.1, .3], [x, C.DECK + .55, s * 1.85], layers=[2])
WALL = lambda size, at: box(size, at)
_x0, _x1 = H.DOOR_X - .66, H.DOOR_X + .66                          # 戸口の左右の端
PARTS = {
    "pier_4": (None, 3, 360, [box([4, .3, 4], [0, -.15, 0])], 3, {}),
    "aqueduct_8": (None, 2, 1100, [box([8, .6, 4], [0, 8.7, 0]), box([1.0, 8.4, 4.4], [-3.5, 4.2, 0]), box([1.0, 8.4, 4.4], [3.5, 4.2, 0]), PARAPET(0, 8, -1),
                                   dict(PARAPET(0, 8, 1), only_for=["aqueduct_8_a"]), dict(PARAPET(-3.55, .9, 1), only_for=["aqueduct_8_b"]), dict(PARAPET(3.55, .9, 1), only_for=["aqueduct_8_b"])], 3, {}),
    "hut_8": (None, 2, 3200, [box([H.W * 2, H.H, H.T], [0, H.H / 2, -H.DOOR_Z]), *[box([H.T, H.H, H.D * 2], [s * (H.W - H.T / 2), H.H / 2, 0]) for s in (-1, 1)],
                              box([_x0 + H.W, H.H, H.T], [(_x0 - H.W) / 2, H.H / 2, H.DOOR_Z]), box([H.W - _x1, H.H, H.T], [(_x1 + H.W) / 2, H.H / 2, H.DOOR_Z]),
                              dict(shape="hull", points=[[x, y, z] for x, y, z in [(a * 4.3, H.H, b * 2.0) for a in (-1, 1) for b in (-1, 1)] + [(a * 3.2, H.H, b * 3.0) for a in (-1, 1) for b in (-1, 1)]
                                                         + [(a * 3.0, 3.5, b * 1.9) for a in (-1, 1) for b in (-1, 1)] + [(-3.4, 4.05, 0), (3.0, 4.05, 0)]]),
                              box([1.24, 1.98, .10], [.62, 1.0, 0], follows="hut_8_door", surface="wood", optional=True)], 2, {}),
    "great_gate_6": (None, 1, 5000, [box([1, 6, 1], [s * 3.5, 3, 0]) for s in (-1, 1)] + [box([6, 1, 1], [0, 5.5, 0])]
                     + [box([2.84, 4.95, .6], [-s * 1.42, 2.48, 0], follows="great_gate_6_door_" + n) for s, n in ((-1, "l"), (1, "r"))], 1, {}),
    "boat_a": (None, 2, 900, [box([1.4, .8, 4.2], [0, .4, 0])], 3, {}),
    "wreck_12": (None, 2, 4500, WRECK, 2, {}),
    "grave_a": (None, 3, 180, [box([.80, 1.3, .30], [0, .65, .06], layers=[2], **only("grave_a", "a")), box([.84, .75, .30], [0, .375, 0], layers=[2], **only("grave_a", "b")),
                               box([.54, 1.45, .32], [0, .725, .12], layers=[2], **only("grave_a", "c"))], 3, {}),
    "grave_b": (None, 2, 320, [dict(shape="cylinder", radius=.45, height=1.5, at=[0, .75, .05])], 3, {}),
    "post_3": (None, 2, 160, [dict(shape="cylinder", radius=.2, height=3, at=[0, 1.5, 0])], 3, {}),
    "net_rack": (None, 2, 500, [box([3, 1.2, .4], [0, .6, 0], layers=[2])], 2, {}),
    "tub_a": (None, 2, 520, [box([1.0, .4, .55], [.08, .2, -.05], layers=[2], **only("tub_a", "a")), dict(shape="cylinder", radius=.52, height=.4, at=[0, .2, 0], layers=[2], **only("tub_a", "b"))], 2, {}),
    "firewood": (None, 2, 820, [box([.55, .75, 1.5], [0, .375, 0], layers=[2], **only("firewood", "a")), dict(shape="cylinder", radius=.27, height=.4, at=[0, .2, 0], layers=[2], **only("firewood", "b"))], 2, {}),
    "gear": (None, 3, 760, [dict(shape="cylinder", radius=.36, height=.25, at=[0, .125, 0], layers=[2], **only("gear", "a"))], 2, {}),
    "sand_drift": (None, 2, 160, [], 1, {}), "paving_gap": (None, 2, 480, [], 2, {}),
    "small_coffin": (None, 1, 120, [box([.5, .35, 1.26], [0, .175, 0], layers=[2])], 1, {}),
}
SURFACE = {"boat_a": "wood", "wreck_12": "wood", "post_3": "wood", "net_rack": "wood", "tub_a": "wood", "firewood": "wood", "gear": "wood", "sand_drift": "sand", "small_coffin": "wood"}
lamp = lambda x, y: {"at": [x, y, 1.0], "color": "#A9E4F0", "energy": 0.9, "range": 5, "shadow": False}
_g = "great_gate_6_"
NOTES = {
    "sand_drift": {"flat": True}, "paving_gap": {"flat": True},                # 影を落とさない
    "hut_8": {"doors": [{"node": "hut_8_door", "axis": [round(H.DOOR_X + H.HINGE, 3), 0, round(H.DOOR_Z, 3)], "open_degrees": 100}]},
    "great_gate_6": {
        "doors": [{"node": _g + "door_l", "axis": [-T.HINGE, 0, 0], "open_degrees": 90}, {"node": _g + "door_r", "axis": [T.HINGE, 0, 0], "open_degrees": -90}],
        "marks": {"a": {"nodes": [_g + "mark_a"], "light": lamp(*T.EMBLEM["a"])}, "b": {"nodes": [_g + "mark_b"], "light": lamp(*T.EMBLEM["b"])},
                  "c": {"nodes": [_g + "mark_c_l", _g + "mark_c_r"], "light": lamp(*T.EMBLEM["c"])}, "seam": {"nodes": [_g + "seam_l", _g + "seam_r"], "light": lamp(*T.LOCK)}}},
}
