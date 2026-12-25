"""仕掛け・自然・遠景の部品 10 の一覧 (KIT-1b)。parts.py が読み込む。動く部品は、原点を回る軸に置いて分けてある。"""
import numpy as np

import parts_bells as B
import parts_far as F
import parts_lift as L
import parts_light as G
import parts_nature as N

O = (0, 0, 0)
box = lambda size, at, **k: dict(shape="box", size=size, at=at, **k)
ABC = "abc"


def kinds(name, fn, mat, n):
    return [(f"{name}_{ABC[v]}", fn(v), mat, O, None) for v in range(n)]


def rest_bell():
    axle = (0, B.AXLE, 0)
    bell = "rest_bell_bell"
    return [("rest_bell_base", B.rest_bell_base(), "kit", O, None), ("rest_bell_marks", B.rest_bell_marks(), "kit_marks", O, None),
            (bell, B.rest_bell_bell(), "kit", axle, None), ("rest_bell_rope", B.rest_bell_rope(), "kit", B.ROPE_AT, bell),
            ("rest_bell_clapper", B.rest_bell_clapper(), "kit", O, bell), ("rest_bell_glow", B.rest_bell_glow(), "kit_glow", O, bell),
            ("rest_bell_halo", B.rest_bell_halo(), "kit_halo", axle, None), ("rest_bell_crust", B.rest_bell_crust(), "kit", O, None)]


def toll_bell():
    bell = "toll_bell_bell"
    return [("toll_bell_base", B.toll_bell_base(), "kit", O, None), (bell, B.toll_bell_bell(), "kit", (0, B.T_AXLE, 0), None),
            ("toll_bell_crack", B.toll_bell_crack(), "kit_marks", O, bell),
            *[(f"toll_bell_mark_{v}", B.toll_bell_mark(v), "kit_marks", O, bell) for v in ABC],
            ("toll_bell_striker", B.toll_bell_striker(), "kit", B.BOOM, None)]


def lift_6():
    return [("lift_6_deck", L.lift_deck(), "kit", O, None), ("lift_6_rail_2", L.lift_rail(2), "kit", O, None), ("lift_6_rail_1", L.lift_rail(1), "kit", O, None),
            ("lift_6_jamb", L.lift_jamb(), "kit", O, None), ("lift_6_gate", L.lift_gate(), "kit", O, None),
            ("lift_6_lever_base", L.lift_lever_base(), "kit", O, None), ("lift_6_lever", L.lift_lever(), "kit", (0, L.LEVER_AXLE, 0), "lift_6_lever_base")]


NODES = {
    "rest_bell": rest_bell, "toll_bell": toll_bell, "lift_6": lift_6,
    "chain_4": lambda: kinds("chain_4", L.chain_4, "kit", 1),
    "rubble_2": lambda: kinds("rubble_2", N.rubble_2, "kit", 3),
    "rock_4": lambda: kinds("rock_4", N.rock_4, "kit", 3),
    "fog_gate": lambda: kinds("fog_gate", G.fog_gate, "kit_fog", 2),
    "echo_pool": lambda: kinds("echo_pool", G.echo_pool, "kit_echo", 2),
    "far_tower": lambda: kinds("far_tower", F.far_tower, "kit_far", 2),
    "far_town": lambda: kinds("far_town", F.far_town, "kit_far", 2) + [("far_town_b_light", F.shore_light(), "kit_far_light", O, "far_town_b")],
}
leg = lambda k: [B.leg_line(k)[0][i] for i in (0, 3)]
LEGS = [box([.40, 2.0, .40], [round(float(x), 2) for x in np.mean(leg(k), 0) * (1, 0, 1) + (0, 1.3, 0)]) for k in range(3)]
# ひざまずく石: 上の面 0.043 m。縁を坂にして、足が引っかからないようにする
KNEEL = dict(shape="hull", points=[[x * k, y, 1.465 + z * k] for k, y in ((1, 0), (.93, .043)) for x, z in ((-.55, -.35), (.55, -.35), (.55, .36), (-.55, .36))])
rail = lambda n, long: box([long, 1.1, .16], [0, .55, 0], layers=[2], follows=n)
PARTS = {
    "rest_bell": (None, 1, 3500, [box([2, .38, 2], [0, .19, 0])] + [box([.32, 2.0, .46], [s * .90, 1.3, 0]) for s in (-1, 1)] + [KNEEL], 1, {}),
    "toll_bell": (None, 1, 5000, [dict(shape="cylinder", radius=1.5, height=.3, at=[0, .15, 0]), dict(shape="cylinder", radius=1.16, height=.6, at=[0, .3, 0]),
                                  dict(shape="cylinder", radius=.86, height=1.9, at=[0, 2.15, 0])] + LEGS, 1, {}),
    "lift_6": (None, 1, 1800, [box([5.94, .3, 5.94], [0, -.15, 0], follows="lift_6_deck"), rail("lift_6_rail_2", 2), rail("lift_6_rail_1", 1), rail("lift_6_gate", 2),
                               box([.44, .42, .70], [0, .21, 0], follows="lift_6_lever_base", layers=[2])], 1, {}),
    "chain_4": (None, 1, 640, [dict(shape="cylinder", radius=.2, height=4, at=[0, 2, 0], optional=True)], 2, {}),
    "rubble_2": (None, 3, 500, [box([1.6, .8, 1.6], [0, .4, 0], layers=[2], not_for=["rubble_2_c"]), box([1.5, .4, 1.5], [0, .2, 0], layers=[2], only_for=["rubble_2_c"])], 3, {}),
    "rock_4": (None, 3, 600, [dict(shape="hull", points=N.rock_hull(v), only_for=[f"rock_4_{ABC[v]}"]) for v in range(3)], 3, {}),
    "fog_gate": (None, 2, 64, [box([4, 4.5, .4], [0, 2.25, 0], layers=[9])], 0, {}),
    "echo_pool": (None, 2, 120, [], 0, {}),
    "far_tower": (None, 2, 4000, [], 0, {}),
    "far_town": (None, 2, 4000, [], 0, {}),
}
SURFACE = {"lift_6": "wood"}
R3 = lambda v: [round(float(x), 3) for x in v]
NOTES = {
    "rest_bell": {
        "axes": [{"node": "rest_bell_bell", "at": R3((0, B.AXLE, 0)), "axis": "X", "swing_degrees": 14}, {"node": "rest_bell_rope", "at": R3(B.ROPE_AT), "parent": "rest_bell_bell", "axis": "X", "keep_vertical": True},
                 {"node": "rest_bell_clapper", "at": [0, 0, 0], "parent": "rest_bell_bell", "axis": "X", "swing_degrees": 10}],
        "states": {"asleep": {"show": ["rest_bell_crust"], "hide": ["rest_bell_glow", "rest_bell_halo"], "light": False}, "lit": {"show": ["rest_bell_glow", "rest_bell_halo"], "hide": ["rest_bell_crust"], "light": True}},
        "light": {"at": [0, 1.10, 0], "color": "#FFB765", "energy": 2.4, "range": 14, "shadow": True},
        "markers": {"strike": {"at": [0, 0, 1.30], "yaw": 0, "hand": [0, 1.30, .68]}, "kneel": {"at": [0, 0, 1.52], "yaw": 0}, "spawn": {"at": [0, 0, 2.20], "yaw": 0}}},
    "toll_bell": {
        "axes": [{"node": "toll_bell_bell", "at": R3((0, B.T_AXLE, 0)), "axis": "X", "swing_degrees": 5}, {"node": "toll_bell_striker", "at": R3(B.BOOM), "axis": "X", "hit_degrees": 15, "pull_degrees": -6}],
        "choose_one": ["toll_bell_mark_a", "toll_bell_mark_b", "toll_bell_mark_c"], "glow_nodes": ["toll_bell_mark_a", "toll_bell_mark_b", "toll_bell_mark_c", "toll_bell_crack"],
        "light": {"at": [0, 2.0, 1.2], "color": "#A9E4F0", "energy": 1.2, "range": 10, "shadow": False},
        "markers": {"strike": {"at": [0, 0, 3.075], "yaw": 0, "hand": [0, B.LOG_Y, 2.46]}}},
    "lift_6": {
        "axes": [{"node": "lift_6_lever", "at": [0, L.LEVER_AXLE, 0], "parent": "lift_6_lever_base", "axis": "X", "swing_degrees": 28}],
        "slides": [{"node": "lift_6_gate", "open": [0, -1.14, 0]}], "rail_line": L.RAIL, "chain_at": [[s * L.RAIL, 1.47, t * L.RAIL] for s in (-1, 1) for t in (-1, 1)]},
    "chain_4": {"repeats_y": 4},
    "fog_gate": {"fits": "arch_4", "wide_opening": "fog_gate_b"},
    "echo_pool": {"kinds": {"echo_pool_a": "響き溜まり", "echo_pool_b": "拾い物"}},
}
