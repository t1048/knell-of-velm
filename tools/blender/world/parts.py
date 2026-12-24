"""共通の部品の一覧: 作る関数・三角形の上限・当たりの形。build_kit.py と check_kit.py が読む。

部品を 1 つ足す手順は README.md。当たりの形 (Godot の座標、部品の原点から):
  box      {"size": [x, y, z], "at": [中心]}
  cylinder {"radius", "height", "at"}
  hull     {"points": [[x, y, z], ...]}   坂など
layers は architecture.md 6 章の番号。書かなければ [1] (world)。follows = そのメッシュと一緒に動く。only_for・not_for = 形違いごとの当たり。
仕掛け・自然・遠景の 10 個は parts_more.py、区域 A の 10 個は parts_shore.py、区域 B の 11 個は parts_town.py、区域 C の 6 個は parts_tomb.py、区域 D の 4 個は parts_tower.py。
"""
import parts_build as B
import parts_more as M
import parts_shore as A
import parts_stone as S
import parts_tomb as C
import parts_tower as D
import parts_town as T

box = lambda size, at, **k: dict(shape="box", size=size, at=at, **k)


def ramp(half, z0, z1, y0, y1, under=0.0):
    """z0 (手前) で y0、z1 (奥) で y1 になる坂。"""
    return dict(shape="hull", points=[[x, y, z] for x in (-half, half) for y, z in ((under, z0), (y0, z0), (y1, z1), (under, z1))])


def curb(half, s):
    """階段の縁石。地面から縁石の上まで。手前の端は、内側を 0.45 m そいで斜めにする（角で体が止まらず、段へ滑り込む）。"""
    x_in, x_out = s * (half - .2), s * half
    back = [(3.2, -2.4), (3.2, -3), (0, -3)]
    return dict(shape="hull", points=[[x, y, z] for x, front in ((x_in, [(0, 2.55), (.725, 2.55)]), (x_out, [(0, 3), (.5, 3)])) for y, z in front + back])


def stair(half):
    # 坂は段の先を結ぶ線より 0.15 m 低い所を通る。1 段目の前の縁は 0.15 m (上れる段差 0.35 m より低い)
    w = half - .2
    slope = dict(shape="hull", points=[[x, y, z] for x in (-w, w) for y, z in ((0, 3), (.15, 3), (3, -2.7), (3, -3), (0, -3))], ramp_degrees=26.6)
    return [slope, curb(half, -1), curb(half, 1)]


def arch(half, height, depth, mouth, top):
    w = half - mouth
    return [box([w, height, depth], [s * (mouth + w / 2), height / 2, 0]) for s in (-1, 1)] + [box([mouth * 2, height - top, depth], [0, (height + top) / 2, 0])]


# 名前: (作る関数, 形違いの数, 三角形の上限, 当たり, 塩の段, そのほか)
PARTS = {
    "floor_4": (S.floor_4, 3, 96, [box([4, .3, 4], [0, -.15, 0])], 3, {}),
    "floor_2": (S.floor_2, 2, 48, [box([2, .3, 2], [0, -.15, 0])], 3, {}),
    "wall_4": (S.wall_4, 4, 220, [box([4, 3, .5], [0, 1.5, 0])], 3, {}),
    "wall_4h": (S.wall_4h, 3, 360, [box([4, 6, .6], [0, 3, 0])], 3, {}),
    "wall_2": (S.wall_2, 2, 140, [box([2, 3, .5], [0, 1.5, 0])], 3, {}),
    "wall_broken_4": (S.wall_broken_4, 3, 420, [box([2, 3, .6], [-1, 1.5, 0]), box([2, 1.5, .6], [1, .75, 0])], 3, {}),
    "wall_crack_2": (S.wall_crack_2, 1, 700, [box([2, 2.6, .5], [0, 1.3, 0], layers=[1, 6])], 1, {"mark": B.crack_marks, "shards": 10}),
    "arch_2": (S.arch_2, 2, 420, arch(2, 3, .5, .92, 2.5), 3, {}),
    "arch_4": (S.arch_4, 2, 800, arch(3, 6, .8, 1.86, 4.4), 3, {}),
    "door_2": (None, 1, 500, [box([1.94, 2.55, .15], [.93, 1.275, 0], follows="door_2_door")], 2, {}),
    "door_4": (None, 1, 900, [box([1.94, 4.4, .24], [s * -.90, 2.2, 0], follows="door_4_" + n) for s, n in ((-1, "door_l"), (1, "door_r"))], 2, {}),
    "pillar_6": (B.pillar_6, 2, 420, [dict(shape="cylinder", radius=.4, height=6, at=[0, 3, 0])], 3, {}),
    "vault_4": (B.vault_4, 2, 260, [box([4, .3, 4], [0, .85, 0])], 2, {}),
    "stair_2": (B.stair_2, 2, 360, stair(1), 3, {}),
    "stair_4": (B.stair_4, 2, 420, stair(2), 3, {}),
    "parapet_2": (B.parapet_2, 3, 180, [box([2, 1.1, .3], [0, .55, 0], layers=[2], not_for=["parapet_2_c"])], 3, {}),
    "read_slab": (B.read_slab, 2, 160, [], 2, {"mark_v": B.read_slab_marks}),
}
PARTS.update(M.PARTS)
PARTS.update(A.PARTS)
PARTS.update(T.PARTS)
PARTS.update(C.PARTS)
PARTS.update(D.PARTS)
SURFACE = {"door_2": "wood", "door_4": "wood", **M.SURFACE, **A.SURFACE, **T.SURFACE, **C.SURFACE, **D.SURFACE}
NODES = {**M.NODES, **A.NODES, **T.NODES, **C.NODES, **D.NODES}                    # メッシュを自分で並べる部品
GROUP = {**{name: "a_shore" for name in A.PARTS}, **{name: "b_town" for name in T.PARTS}, **{name: "c_crypt" for name in C.PARTS}, **{name: "d_tower" for name in D.PARTS}}      # 置き場の組。書いていない物は common


def meshes(name):
    """[(ノード名, Mesh, 材質, 置く位置, 親), ...]"""
    if name in NODES:
        return NODES[name]()
    fn, n, _, _, _, more = PARTS[name]
    if name == "door_2":
        at = (B.HINGE_2, 0, 0)
        return [("door_2_door", B.door_2(), "kit", at, None), ("door_2_bar", B.door_2_bar(), "kit", (0, 0, 0), "door_2_door")]
    if name == "door_4":
        return [("door_4_door_l", B.door_4(-1), "kit", (-B.HINGE_4, 0, 0), None), ("door_4_door_r", B.door_4(1), "kit", (B.HINGE_4, 0, 0), None)]
    out = []
    for v in range(n):
        node = f"{name}_{'abcd'[v]}"
        out.append((node, fn(v), "kit", (0, 0, 0), None))
        if "mark_v" in more:
            out.append((node + "_marks", more["mark_v"](v), "kit_marks", (0, 0, 0), node))
        if "mark" in more:
            out.append((node + "_marks", more["mark"](), "kit_marks", (0, 0, 0), node))
    for i in range(more.get("shards", 0)):
        m, at = S.crack_shard(i)
        out.append((f"{name}_shard_{i}", m, "kit", tuple(at), None))
    return out


def notes(name):
    """区域を組む人と、扉・壊れる壁を動かす人が使う値。"""
    for table in (M.NOTES, A.NOTES, T.NOTES, C.NOTES, D.NOTES):
        if name in table:
            return table[name]
    if name == "door_2":
        return {"doors": [{"node": "door_2_door", "axis": [B.HINGE_2, 0, 0], "open_degrees": 95}], "bar": {"node": "door_2_bar", "side": "+Z", "slide": [.45, 0, 0]}, "fits": "arch_2"}
    if name == "door_4":
        return {"doors": [{"node": "door_4_door_l", "axis": [-B.HINGE_4, 0, 0], "open_degrees": 95}, {"node": "door_4_door_r", "axis": [B.HINGE_4, 0, 0], "open_degrees": -95}], "fits": "arch_4"}
    if name == "wall_crack_2":
        return {"fits": "arch_2", "shards": [{"node": f"wall_crack_2_shard_{i}", "at": [round(float(x), 4) for x in S.crack_shard(i)[1]]} for i in range(10)]}
    if name in ("wall_4", "wall_4h"):
        return {"open_top_only": [name + ("_d" if name == "wall_4" else "_c")]}
    return {}
