"""区域 C「塩の墓所」の部品 6 の一覧 (KIT-4)。parts.py が読み込む。書き方は parts_town.py と同じ。"""
import numpy as np

import parts_choir as H
import parts_crypt as Y
import parts_salt as S

O = (0, 0, 0)
ABC = "abcd"
box = lambda size, at, **k: dict(shape="box", size=size, at=at, **k)
P3 = lambda q: [round(float(x), 4) for x in q]
SHARD_AT = S.shard_places()


def kinds(name, fn, n, marks=None):
    out = []
    for v in range(n):
        node = f"{name}_{ABC[v]}"
        out.append((node, fn(v), "kit", O, None))
        if marks:
            out.append((node + "_marks", marks(v), "kit_marks", O, node))
    return out


def salt_pillar():
    n = "salt_pillar_"
    return kinds("salt_pillar", S.salt_pillar, 3) + [(n + "broken", S.pillar_broken(), "kit", O, None), (n + "hang", S.pillar_hang(), "kit", O, None)] + \
        [(f"{n}shard_{i}", S.pillar_shard(i), "kit", tuple(P3(SHARD_AT[i][0][0])), None) for i in range(8)]


def coffin():
    out = kinds("coffin", Y.coffin, 2, Y.coffin_marks)
    for v in range(2):
        node = f"coffin_lid_{ABC[v]}"
        out += [(node, Y.coffin_lid(v), "kit", (0, Y.RIM, 0), None), (node + "_marks", Y.coffin_lid_marks(v), "kit_marks", O, node)]
    return out + [("coffin_fill_salt", Y.fill_salt(), "kit", O, None), ("coffin_fill_wrap", Y.fill_wrap(), "kit", O, None), ("coffin_fill_left", Y.fill_left(), "kit", O, None)]


NODES = {
    "salt_pillar": salt_pillar,
    "salt_cluster": lambda: kinds("salt_cluster", S.salt_cluster, 3),
    "coffin": coffin,
    "shelf_4": lambda: kinds("shelf_4", Y.shelf_4, 3, Y.shelf_4_marks),
    "statue_choir": lambda: kinds("statue_choir", H.statue_choir, 4),
    "lectern": lambda: kinds("lectern", Y.lectern, 2, Y.lectern_marks) + [("lectern_book", Y.book(), "kit", O, None), ("lectern_book_marks", Y.book_marks(), "kit_marks", O, "lectern_book")],
}
# 折れた根元: まわりから 29 度で上がる低い台。足も突進も止まらない (高さ 0.3 m)
_ring = lambda r, y: [P3((r * np.cos(a), y, r * np.sin(a))) for a in np.arange(8) * np.pi / 4]
STUMP = dict(shape="hull", points=_ring(.88, 0) + _ring(.34, .30), only_for=["salt_pillar_broken"], optional=True)
PARTS = {
    "salt_pillar": (None, 3, 1200, [dict(shape="cylinder", radius=.6, height=6, at=[0, 3, 0], not_for=["salt_pillar_broken"]), STUMP], 1, {}),
    "salt_cluster": (None, 3, 500, [box([1.1, .7, 1.1], [0, .35, 0], layers=[2])], 1, {}),
    "coffin": (None, 2, 420, [box([1, .8, 2.2], [0, .4, 0], layers=[2])], 3, {}),
    "shelf_4": (None, 3, 900, [box([4, 3, .8], [0, 1.5, 0])], 3, {}),
    "statue_choir": (None, 4, 2200, [dict(shape="cylinder", radius=.4, height=2, at=[0, 1, 0])], 1, {}),
    "lectern": (None, 2, 900, [box([.9, 1.2, .7], [0, .6, 0], only_for=["lectern_a"]), box([1.4, 1.2, .8], [0, .6, 0], only_for=["lectern_b"])], 2, {}),
}
SURFACE = {}
NOTES = {
    "salt_pillar": {"boss_room": ["salt_pillar_a", "salt_pillar_b"], "broken": "salt_pillar_broken", "hang": {"node": "salt_pillar_hang", "ceiling": 9.0},
                    "shards": [{"node": f"salt_pillar_shard_{i}", "at": P3(a), "turn": P3(ta), "rest_at": P3(b), "rest_turn": P3(tb)} for i, ((a, ta), (b, tb)) in enumerate(SHARD_AT)]},
    "coffin": {"lids": ["coffin_lid_a", "coffin_lid_b"], "fills": {"salt": "coffin_fill_salt", "wrap": "coffin_fill_wrap", "left": "coffin_fill_left"},
               "lid_states": {"closed": {"at": [0, Y.RIM, 0], "turn": [0, 0, 0]}, "shifted": {"at": [.20, Y.RIM, .16], "turn": [0, 9, 0]}, "open": {"at": [.62, .455, .05], "turn": [0, 0, -65]}},
               "open_collision": box([.5, .9, 2.0], [.72, .45, .05], layers=[2])},
    "statue_choir": {"open_top_only": ["statue_choir_d"], "singers": ["statue_choir_a", "statue_choir_b", "statue_choir_c"], "thirteenth": "statue_choir_d"},
    "lectern": {"kinds": {"lectern_a": "書見台", "lectern_b": "祭壇"}, "book": "lectern_book", "markers": {"reader": {"at": [0, 0, .95], "yaw": 0}, "spear": {"at": [.62, 0, .10]}}},
}
