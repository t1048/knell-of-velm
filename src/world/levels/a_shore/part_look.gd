extends Node3D
## 動く部品・仕掛けの見た目だけを置く。part の .glb から、hidden にあるメッシュを消し、turned にあるメッシュを Y 軸で回す。
# STUB: WLD-4・BOS … 霧の壁と小屋の戸は、本物のシーンができたら同じ場所の物と入れ替える。

@export var part: PackedScene
@export var hidden: PackedStringArray = []
@export var turned: Dictionary[String, float] = {}  ## メッシュの名前 → 度
@export var material: Material  ## 入れると、見えるメッシュの材質を全部これに替える


func _ready() -> void:
	var look := part.instantiate()
	add_child(look)
	move_child(look, 0)
	for mesh_name: String in hidden:
		(look.find_child(mesh_name, true, false) as Node3D).hide()
	for mesh_name: String in turned:
		(look.find_child(mesh_name, true, false) as Node3D).rotation_degrees.y = turned[mesh_name]
	if material != null:
		for mesh: Node in look.find_children("*", "MeshInstance3D", true, false):
			(mesh as MeshInstance3D).material_override = material
