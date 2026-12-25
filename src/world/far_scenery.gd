class_name FarScenery
extends Node3D
## 遠景（大鐘楼・鎖の塔・街・岸）。区域の外に 1 組だけ置き、区域が替わっても作り直さない。
## どれを見せるかは LevelRoot.far。裾の霞の色は、区域の霧に合わせる（LevelSky が渡す）。影も当たりも無い。

const SCENE := "res://assets/world/common/%s.glb"
const MATERIAL := "res://assets/world/shared/kit_far.tres"
## 歩く所のすぐそばに立つ物の材質。周りの石壁と同じ月・環境光・影を受ける（ほかの遠景は、光を受けず自分の色で描く）
const NEAR := "res://assets/world/shared/kit_far_near.tres"
const NEAR_PIECES: Array[StringName] = [&"chain_tower"]
const SHORE_BELL := &"bell_a1"  ## 岸の遠景の灯は、この灯鐘を灯した後だけ見せる
## 部品ごとに違う霞の値（kit_far.gdshader）。塔より低いので、裾の霞を低くして、屋根と尾根の石を見せる
const VEILS: Dictionary[StringName, Dictionary] = {
	&"town": {&"air": 0.16, &"haze_low": -3.0, &"haze_high": 17.0},
	&"shore": {&"air": 0.20, &"haze_low": -2.0, &"haze_high": 15.0},
}
const LIT := 1.21  ## 月の当たる側は、霧の色のこの倍（sRGB の値で掛ける）
const PALE := 0.55  ## 石の色を、霧の色から灰色へ寄せる割合。寄せないと、画像を重ねたときに青緑が鮮やかになりすぎる
## 名前: [部品, メッシュ, 位置, 向き 度]。位置は tools/blender/world/README.md 7 章
const PIECES: Dictionary[StringName, Array] = {
	&"tower": ["far_tower", "far_tower_a", Vector3(0, -4, -190), 0.0],
	&"chain_tower": ["far_tower", "far_tower_b", Vector3(25, 0, -13), 0.0],
	&"town": ["far_town", "far_town_a", Vector3(150, 0, -20), -90.0],
	&"shore": ["far_town", "far_town_b", Vector3(-46, -2, 58), 90.0],
	&"shore_light": ["far_town", "far_town_b_light", Vector3(-46, -2, 58), 90.0],
}

var _pieces: Dictionary[StringName, MeshInstance3D] = {}
var _shown: Array[StringName] = []
var _material := load(MATERIAL).duplicate() as ShaderMaterial
var _looks: Array[ShaderMaterial] = [_material]  ## 霞の色を合わせる材質の全部
var _haze := Color(0.180, 0.263, 0.298)


func _ready() -> void:
	Events.bell_lit.connect(func(_bell: StringName) -> void: show_pieces(_shown))


## 初めて見せるときに読むファイル。区域と一緒に、裏で読んでおく（LevelRoot.get_later_files）。
static func get_files(names: Array[StringName]) -> PackedStringArray:
	var paths := PackedStringArray([MATERIAL])
	for id: StringName in names:
		if NEAR_PIECES.has(id):
			paths.append(NEAR)
		var path := SCENE % PIECES[id][0]
		if not paths.has(path):
			paths.append(path)
	return paths


## 初めて見せるときに作る。以後は見せ消しだけ。
func show_pieces(names: Array[StringName]) -> void:
	_shown = names
	for id: StringName in PIECES:
		var wanted := names.has(id)
		if id == &"shore_light":
			wanted = names.has(&"shore") and GameState.is_bell_lit(SHORE_BELL)
		if wanted and not _pieces.has(id):
			_pieces[id] = _build(id)
		if _pieces.has(id):
			_pieces[id].visible = wanted


func set_haze(color: Color) -> void:
	_haze = color
	for look: ShaderMaterial in _looks:
		tint(look, color)


## 遠景の材質へ、霞の色と、月の当たる側・当たらない側の色を入れる。2 つの色も霧の色から作る（art.md 4 章の区域 A・B の値に近い）。
static func tint(look: ShaderMaterial, color: Color) -> void:
	look.set_shader_parameter(&"haze", color)
	var grey := color.get_luminance()
	var stone := color.lerp(Color(grey, grey, grey), PALE)
	look.set_shader_parameter(&"lit", Color(stone.r * LIT, stone.g * LIT, stone.b * LIT))
	look.set_shader_parameter(&"shade", Color(stone.r * 0.38, stone.g * 0.40, stone.b * 0.43))


## 遠景の材質を、部品ごとの霞の値で作る。
static func make_look(id: StringName) -> ShaderMaterial:
	var look := (load(NEAR if NEAR_PIECES.has(id) else MATERIAL) as ShaderMaterial).duplicate() as ShaderMaterial
	for key: StringName in VEILS.get(id, {}):
		look.set_shader_parameter(key, VEILS[id][key])
	return look


func _build(id: StringName) -> MeshInstance3D:
	var row := PIECES[id]
	var piece := MeshInstance3D.new()
	piece.mesh = PartBatch.find_mesh(load(SCENE % row[0]) as PackedScene, row[1])
	piece.position = row[2]
	piece.rotation_degrees.y = row[3]
	piece.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	if not String(row[1]).ends_with("light"):
		piece.material_override = _find_look(id)
	add_child(piece)
	return piece


func _find_look(id: StringName) -> ShaderMaterial:
	if not VEILS.has(id) and not NEAR_PIECES.has(id):
		return _material
	var look := make_look(id)
	tint(look, _haze)
	_looks.append(look)
	return look
