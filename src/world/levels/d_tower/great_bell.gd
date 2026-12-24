extends Node3D
## 大鐘オルムの見た目（tools/blender/world/README.md 11 章）。原点は口の高さの真ん中。
## 舌の光は隠しておく。綱は、沈王を倒した後だけ下りている。楔・揺れ・舌の光は、闘技場と結末の側が動かす。

const PART := "res://assets/world/d_tower/great_bell.glb"
const GLOW := "great_bell_clapper_glow"
const ROPE := "great_bell_rope"

@export var kit: Material  ## 区域の材質
@export var defeat_flag: StringName = &"d.boss.oldren"

var _look: Node3D


func _ready() -> void:
	_look = WorldPart.place(self, load(PART) as PackedScene, [], kit)
	get_mesh(GLOW).hide()
	show_rope(GameState.has_flag(defeat_flag))


## 部品の中のメッシュ。名前と軸は assets/world/parts.json の great_bell。
func get_mesh(mesh_name: String) -> MeshInstance3D:
	return WorldPart.find(_look, mesh_name)


func show_rope(shown: bool) -> void:
	get_mesh(ROPE).visible = shown
