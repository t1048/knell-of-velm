extends RefCounted
## character_preview.gd の --mode=lancer_moves。塩の槍兵の動きを、data/moves の時刻・前進・目地の強さ（events の seam）のとおりに撮る。
##   godot_<ID>_tells.png      構えの見分け。列 = 待機と技 4 つの「止まる」瞬間。行 = 正面の光、正面の輪郭、斜め 40 度の輪郭、墓所の暗さの 8 m と 14 m（視野 60 度のまま切り出す）
##   godot_<ID>_move_<技>.png   8 つの瞬間を斜め前と横から。判定の形を赤い線で重ねる
##   godot_<ID>_<クリップ>.png   ほかのクリップのコマ並び（墓所の暗さではなく、明るい所）
##   godot_<ID>_death_dark.png  墓所の暗さで、目地が消えていく死亡
## --clips=tells,atk_thrust,death,dark で選ぶ。--look=royal で近衛。--resolution 1920x1080 で動かす。

const Preview = preload("res://tools/preview/character_preview.gd")
const Stage = preload("res://tools/preview/lancer_stage.gd")
const HEIGHT: float = 1.15

var _p: Preview
var _stage := Stage.new()
var _table: Dictionary = {}
var _lines := ImmediateMesh.new()


func run(preview: Preview) -> void:
	_p = preview
	_stage._p = preview
	_table = JSON.parse_string(FileAccess.get_file_as_string("res://data/moves/%s.json" % _p.character))
	var mesh := MeshInstance3D.new()
	mesh.mesh = _lines
	var red := StandardMaterial3D.new()
	red.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	red.albedo_color = Color(1, 0.15, 0.1)
	red.no_depth_test = true
	mesh.material_override = red
	_p.add_child(mesh)
	for clip: String in _p.info["clips"]:
		if not _wants(clip):
			continue
		if (_table["moves"] as Dictionary).has(clip):
			await _strip_move(clip)
		else:
			await _strip_clip(clip)
	_lines.clear_surfaces()
	_p.get_body().position = Vector3.ZERO
	if _wants("dark"):
		await _death_dark()
	if _wants("tells"):
		await _tells()


func _wants(part: String) -> bool:
	return _p.only.is_empty() or _p.only.has(part)


## その時刻の目地の強さ。[秒, "seam", "強さ,かける秒"] = その時刻から、その秒をかけて移る。
func _level(clip: String, time: float) -> float:
	var events: Array = (_table["clips"][clip] as Dictionary).get("events", []) + (_table["moves"].get(clip, {}) as Dictionary).get("events", [])
	var level: float = 1.0
	for event: Array in events:
		if event[1] == "seam" and float(event[0]) <= time:
			var to: PackedFloat64Array = str(event[2]).split_floats(",")
			level = lerpf(level, to[0], clampf((time - float(event[0])) / maxf(to[1], 0.001), 0.0, 1.0))
	return level


func _at(clip: String, time: float) -> void:
	_p.pose(clip, time)
	Stage.light_up(_p.get_model(), _level(clip, time))
	var lunge: Array = (_table["moves"].get(clip, {}) as Dictionary).get("lunge", [0.0, 1.0, 0.0])
	_p.get_body().position.z = -float(lunge[2]) * clampf(inverse_lerp(float(lunge[0]), float(lunge[1]), time), 0.0, 1.0)


func _strip_move(id: String) -> void:
	var move: Dictionary = _table["moves"][id]
	var active: Array = move["active"]
	var from: float = active[0][0]
	var to: float = active[-1][1]
	var length: float = _table["clips"][id]["length"]
	var times: Array[float] = [0.0, from * 0.45, from - 0.06, from, (from + to) * 0.5, to, to + 0.25, (to + length) * 0.5 + 0.1]
	if active.size() > 1:
		times = [0.0, from - 0.06, (from + active[0][1]) * 0.5, active[0][1], active[1][0] - 0.06, (active[1][0] + to) * 0.5, to, to + 0.35]
	var shots: Array[Image] = []
	var far: bool = float(move["lunge"][2]) > 3.0
	for azimuth: float in [25.0, 90.0]:
		for time: float in times:
			_at(id, time)
			_draw_shape(move, time)
			var middle := Vector3(0, HEIGHT, -0.7 if not far else -2.6)
			_p.look(azimuth, 0.4, 7.4 if not far else 13.0, middle)
			shots.append(await _p.shot(Vector2i(460, 360)))
	_p.save(shots, 4, "godot_%s_move_%s.png" % [_p.character, id])


func _strip_clip(clip: String) -> void:
	_lines.clear_surfaces()
	var length: float = _table["clips"][clip]["length"]
	var loops: bool = _table["clips"][clip]["loop"]
	var shots: Array[Image] = []
	for azimuth: float in [25.0, 90.0]:
		for i: int in 8:
			_at(clip, length * i / (8.0 if loops else 7.0))
			_p.look(azimuth, 0.4, 6.8, Vector3(0, 1.3, 0))
			shots.append(await _p.shot(Vector2i(360, 380)))
	_p.save(shots, 8, "godot_%s_%s.png" % [_p.character, clip])


func _death_dark() -> void:
	_stage._night(true)
	var shots: Array[Image] = []
	for time: float in [0.0, 0.3, 0.6, 0.9, 1.2, 1.45, 1.7, 2.2]:
		_at("death", time)
		_p.look(25.0, 0.4, 6.4, Vector3(0, 1.25, 0))
		shots.append(await _p.shot(Vector2i(420, 440)))
	_p.save(shots, 4, "godot_%s_death_dark.png" % _p.character)
	_stage._night(false)


func _tells() -> void:
	var names: Array = ["idle"] + (_table["moves"] as Dictionary).keys()
	var shots: Array[Image] = []
	_p.set_fov(60.0)
	for distance: float in [8.0, 14.0]:
		_stage._night(true)
		for id: String in names:
			_still(id)
			_p.look(0.0, 0.7, distance, Vector3(0, 1.3, 0))
			await RenderingServer.frame_post_draw
			await RenderingServer.frame_post_draw
			var img: Image = _p.get_viewport().get_texture().get_image()
			img.convert(Image.FORMAT_RGB8)
			shots.append(img.get_region(Rect2i((img.get_width() - 460) / 2, (img.get_height() - 360) / 2, 460, 360)))
	_stage._night(false)
	for id: String in names:
		_still(id)
		_p.look(0.0, 0.7, 5.0, Vector3(0, 1.3, 0))
		shots.append(await _p.shot(Vector2i(460, 360)))
	_p.floor_mesh.visible = false
	_p.environment.background_color = Color(0.7, 0.7, 0.7)
	_p.environment.fog_enabled = false
	_p.environment.glow_enabled = false
	for azimuth: float in [0.0, 40.0]:
		for id: String in names:
			_still(id)
			_blacken()
			_p.look(azimuth, 0.7, 5.0, Vector3(0, 1.3, 0))
			shots.append(await _p.shot(Vector2i(460, 360)))
	_p.save(shots, names.size(), "godot_%s_tells.png" % _p.character)
	_p.set_fov(32.0)


func _still(id: String) -> void:
	_at(id, 0.0 if id == "idle" else float(_table["moves"][id]["active"][0][0]) - 0.06)
	_p.get_body().position = Vector3.ZERO


func _blacken() -> void:
	var flat := StandardMaterial3D.new()
	flat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	flat.albedo_color = Color.BLACK
	flat.cull_mode = BaseMaterial3D.CULL_DISABLED
	for node: Node in _p.get_model().find_children("*", "MeshInstance3D", true, false):
		for i: int in (node as MeshInstance3D).mesh.get_surface_count():
			(node as MeshInstance3D).set_surface_override_material(i, flat)


func _draw_shape(move: Dictionary, time: float) -> void:
	_lines.clear_surfaces()
	var on: bool = (move["active"] as Array).any(func(span: Array) -> bool: return time >= float(span[0]) - 0.001 and time <= float(span[1]) + 0.001)
	var shape: Array = (_p.info.get("hitbox", {}) as Dictionary).get(move.get("hitbox", ""), [])
	if not on or shape.is_empty():
		return
	var skeleton := _p.get_skeleton()
	var bone := skeleton.global_transform * skeleton.get_bone_global_pose(skeleton.find_bone(shape[0]))
	_lines.surface_begin(Mesh.PRIMITIVE_LINES)
	for i: int in 12:
		var a := TAU * i / 12.0
		var side := Vector3(cos(a), 0, sin(a)) * float(shape[3])
		_lines.surface_add_vertex(bone * (side + Vector3(0, float(shape[1]), 0)))
		_lines.surface_add_vertex(bone * (side + Vector3(0, float(shape[2]), 0)))
	_lines.surface_end()
