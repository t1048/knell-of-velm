extends Node3D
## 隠し戸の裏の面。扉の葉に石の板を貼り、裏（−Z）の側からは塞がれた口に見せる。扉と一緒に動く。
## 扉より後に置く。part は wall_crack_2（ひびの印は使わない）。

const MESH := "wall_crack_2_a"
const LEAF := "door_2_door"
const THIN := 0.3  ## 厚さ 0.5 m の板を縮める割合
const BEHIND := 0.16  ## 葉の真ん中から、板の真ん中まで m

@export var door: NodePath
@export var part: PackedScene
@export var kit: Material


func _ready() -> void:
	var leaf := get_node(door).find_child(LEAF, true, false) as MeshInstance3D
	var panel := WorldPart.copy_mesh(leaf, part, MESH)
	panel.position = Vector3(-leaf.position.x, 0.0, -BEHIND)
	panel.scale = Vector3(0.96, 0.985, THIN)
	panel.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	if kit != null:
		panel.material_override = kit
