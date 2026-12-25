class_name LevelGeometry
extends Node3D
## 部屋の表から組んだ地形の根（docs/design/architecture.md 11 章）。tools/world/build_level.gd が作る。手で直さない。
## 子は部屋ごとに 1 つ。部屋の下の Looks（見た目）だけを見せ消しし、当たりはいつも残す。

const LOOKS := ^"Looks"

@export var rooms: Dictionary[StringName, AABB] = {}  ## 部屋の ID → 囲む箱（ワールド）
@export var sees: Dictionary[StringName, PackedStringArray] = {}  ## その部屋から見える部屋。自分と、隣も入っている
@export var sides: Dictionary[StringName, StringName] = {}  ## 境の通路だけ。部屋 → &"a" か &"b"


## 裏のスレッドから呼んでよい。
func prepare() -> void:
	for node: Node in find_children("*", "PartBatch", true, false):
		(node as PartBatch).build()


func _ready() -> void:
	for room: StringName in rooms:
		var looks := get_node_or_null(NodePath("%s/%s" % [room, LOOKS]))
		if looks == null:
			continue
		for child: Node in looks.get_children():
			if child is MeshInstance3D and (child as MeshInstance3D).cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY:
				child.add_to_group(&"flat_ok")


## その点のある部屋。重なるなら小さいほう。どこにも無ければ &""。
func find_room(point: Vector3, margin: float = 0.0) -> StringName:
	var best := &""
	var best_size := INF
	for room: StringName in rooms:
		var box := rooms[room]
		if box.grow(margin).has_point(point) and box.get_volume() < best_size:
			best = room
			best_size = box.get_volume()
	return best


## from のどれかの部屋から見える部屋だけを見せる。from が空なら全部見せる。戻り値は、見せた部屋。
func show_from(from: Array[StringName]) -> PackedStringArray:
	var shown := PackedStringArray()
	for room: StringName in rooms:
		var visible_now := from.is_empty()
		for origin: StringName in from:
			visible_now = visible_now or sees[origin].has(String(room))
		if visible_now:
			shown.append(room)
		var looks := get_node_or_null(NodePath("%s/%s" % [room, LOOKS])) as Node3D
		if looks != null:
			looks.visible = visible_now
	return shown
