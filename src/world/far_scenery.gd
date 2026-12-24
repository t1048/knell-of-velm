class_name FarScenery
extends Node3D
## 遠景（大鐘楼・鎖の塔・街・岸）。区域の外に 1 組だけ置き、区域が替わっても作り直さない。
## どれを見せるかは LevelRoot.far。裾の霞の色は、区域の霧に合わせる（LevelSky が渡す）。影も当たりも無い。

const SCENE := "res://assets/world/common/%s.glb"
const MATERIAL := "res://assets/world/shared/kit_far.tres"
const SHORE_BELL := &"bell_a1"  ## 岸の遠景の灯は、この灯鐘を灯した後だけ見せる
## 名前: [部品, メッシュ, 位置, 向き 度]。位置は tools/blender/world/README.md 7 章
const PIECES: Dictionary[StringName, Array] = {
	&"tower": ["far_tower", "far_tower_a", Vector3(0, -4, -190), 0.0],
	&"chain_tower": ["far_tower", "far_tower_b", Vector3(25, 0, -13), 0.0],
	&"town": ["far_town", "far_town_a", Vector3(150, 0, -20), -90.0],
	&"shore": ["far_town", "far_town_b", Vector3(6, 0, 30), 90.0],
	&"shore_light": ["far_town", "far_town_b_light", Vector3(6, 0, 30), 90.0],
}

var _pieces: Dictionary[StringName, MeshInstance3D] = {}
var _shown: Array[StringName] = []
var _material := load(MATERIAL).duplicate() as ShaderMaterial


func _ready() -> void:
	Events.bell_lit.connect(func(_bell: StringName) -> void: show_pieces(_shown))


## 初めて見せるときに作る。以後は見せ消しだけ。
func show_pieces(names: Array[StringName]) -> void:
	_shown = names
	for id: StringName in PIECES:
		var wanted := names.has(id)
		if id == &"shore_light":
			wanted = names.has(&"shore") and GameState.is_bell_lit(SHORE_BELL)
		if wanted and not _pieces.has(id):
			_pieces[id] = _build(PIECES[id])
		if _pieces.has(id):
			_pieces[id].visible = wanted


## 月の当たる側と当たらない側の色も、霧の色から作る（art.md 4 章の区域 A・B の値に近い）。
func set_haze(color: Color) -> void:
	_material.set_shader_parameter(&"haze", color)
	_material.set_shader_parameter(&"lit", Color(color.r * 1.12, color.g * 1.12, color.b * 1.12))
	_material.set_shader_parameter(&"shade", Color(color.r * 0.36, color.g * 0.38, color.b * 0.42))


func _build(row: Array) -> MeshInstance3D:
	var piece := MeshInstance3D.new()
	piece.mesh = PartBatch.find_mesh(load(SCENE % row[0]) as PackedScene, row[1])
	piece.position = row[2]
	piece.rotation_degrees.y = row[3]
	piece.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	if not String(row[1]).ends_with("light"):
		piece.material_override = _material
	add_child(piece)
	return piece
