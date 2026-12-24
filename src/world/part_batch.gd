@tool
class_name PartBatch
extends MultiMeshInstance3D
## 同じ形の背景の部品を、部屋ごとに 1 回の描画でまとめて出す。tools/world/build_level.gd が作る。
## メッシュは .glb から取るので、部品を作り直しても、区域を組み直さずに新しい形が出る。

const STRIDE := 16  ## 1 個分の数: 位置と向き 12、custom_data 4（塩・濡れと苔・明るさ・ずらし）

@export var part: PackedScene  ## 部品の .glb
@export var mesh_name: String
@export var places: PackedFloat32Array


func _enter_tree() -> void:
	build()


## 裏のスレッドから先に呼んでよい（LevelLoad）。木に入った瞬間の仕事を減らすため。
func build() -> void:
	if multimesh != null or part == null:
		return
	var multi := MultiMesh.new()
	multi.transform_format = MultiMesh.TRANSFORM_3D
	multi.use_custom_data = true
	multi.mesh = find_mesh(part, mesh_name)
	multi.instance_count = places.size() / STRIDE
	multi.buffer = places
	multimesh = multi


## 組み上げた束は場面に保存しない（places から作れる）。
func _validate_property(property: Dictionary) -> void:
	if property["name"] == "multimesh":
		property["usage"] = PROPERTY_USAGE_NONE


## .glb の場面を作らずに、名前でメッシュを取る。無ければ null。
static func find_mesh(scene: PackedScene, wanted: String) -> Mesh:
	var state := scene.get_state()
	for node: int in state.get_node_count():
		if String(state.get_node_name(node)) != wanted:
			continue
		for property: int in state.get_node_property_count(node):
			if state.get_node_property_name(node, property) == &"mesh":
				return state.get_node_property_value(node, property) as Mesh
	push_error("PartBatch: %s に %s が無い" % [scene.resource_path, wanted])
	return null
