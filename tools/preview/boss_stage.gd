extends RefCounted
## character_preview.gd の --mode=boss。大きい相手と長い武器を、霧の浅瀬で撮る。
##   godot_<ID>_views.png    6 方向の全身
##   godot_<ID>_close.png    両手の握り、頭、武器の先 (ふだんと、光らせたとき)
##   godot_<ID>_idle.png     先頭のクリップのコマ並び (斜め前と横)
##   godot_<ID>_scale.png    主人公・民と並べた大きさ
##   godot_<ID>_mist.png     主人公の背中越しに 10 m と 25 m。上 = 岸の光、中 = 濃い霧、下 = 白黒の輪郭
## --clips=views,close,idle,scale,mist で選ぶ。光らせる面の名前は <ID>_clips.json の glow。

const Preview = preload("res://tools/preview/character_preview.gd")
const DANGER := Color("#FF4B1F")
const PLAY_FOV: float = 60.0
const VIEW: Vector2i = Vector2i(520, 560)

var _p: Preview
var _extra: Array[Node3D] = []


func run(preview: Preview) -> void:
	_p = preview
	var first: String = (_p.info["clips"] as Dictionary).keys()[0]
	_p.pose(first, 0.0)
	_shore_light()
	_report_grip(first)
	if _wants("views"):
		await _views()
	if _wants("close"):
		await _close(first)
	if _wants("idle"):
		await _strip(first)
	_p.pose(first, 0.0)
	if _wants("scale"):
		await _scale()
	if _wants("mist"):
		await _mist()


## 両手武器の確かめ: 左の握りの中心が、柄の軸 (WeaponR の +Y) から何 mm 離れ、右の握りから何 m の所にあるか。
func _report_grip(first: String) -> void:
	var length: float = float(_p.info["clips"][first]["length"])
	var line: String = ""
	for i: int in 15:
		_p.pose(first, length * i / 14.0)
		var at: Vector3 = _bone(&"WeaponL") - _bone(&"WeaponR")
		var shaft: Vector3 = (_bone(&"WeaponR", Vector3.UP) - _bone(&"WeaponR")).normalized()
		line += " %.1fs:%.1fmm@%.2fm" % [length * i / 14.0, (at - shaft * at.dot(shaft)).length() * 1000.0, at.dot(shaft)]
	print("REPORT 左手と柄", line)


func _wants(part: String) -> bool:
	return _p.only.is_empty() or _p.only.has(part)


## 区域 A の光と霧 (art.md 4 章)。床は浅瀬の底、その上に 0.3 m の水。
func _shore_light() -> void:
	var env: Environment = _p.environment
	env.background_color = Color("#40565E")
	env.ambient_light_color = Color("#8CA2AB")
	env.ambient_light_energy = 0.55
	env.fog_mode = Environment.FOG_MODE_DEPTH
	env.fog_light_color = Color("#2E434C")
	env.fog_depth_begin = 25.0
	env.fog_depth_end = 110.0
	env.fog_depth_curve = 1.3
	env.fog_density = 0.92
	_p.suns[0].rotation_degrees = Vector3(-42, -148, 0)
	_p.suns[0].light_color = Color("#DDE5E8")
	_p.suns[0].light_energy = 1.3
	_p.suns[1].light_color = Color("#9DB4BE")
	_p.suns[1].light_energy = 0.35


func _views() -> void:
	var shots: Array[Image] = []
	for azimuth: float in [0.0, 40.0, 90.0, 145.0, 180.0, 270.0]:
		_p.look(azimuth, 0.2, 10.5, Vector3(0.4 * cos(deg_to_rad(azimuth)), 1.95, 0.4 * sin(deg_to_rad(azimuth))))
		shots.append(await _p.shot(VIEW))
	_p.save(shots, 3, "godot_%s_views.png" % _p.character)


func _close(first: String) -> void:
	var shots: Array[Image] = []
	for spot: Array in [[&"WeaponR", -30.0, 0.15, 2.2, 0.0], [&"WeaponL", 25.0, 0.2, 2.2, 0.0], [&"WeaponL", 15.0, 0.25, 2.2, 2.7], [&"Head", 15.0, -0.35, 3.0, 0.0], [&"UpperChest", 200.0, 0.9, 5.6, 0.0]]:
		_p.pose(first, spot[4])
		_p.look(spot[1], spot[2], spot[3], _bone(spot[0]))
		shots.append(await _p.shot(Vector2i(560, 560)))
	_p.pose(first, 0.0)
	var tip: Vector3 = _bone(&"WeaponR", Vector3(0, 2.6, 0))
	for lit: bool in [false, true]:
		_glow(lit)
		_p.look(0.0, 0.0, 3.6, tip)
		shots.append(await _p.shot(Vector2i(560, 560)))
	_p.look(20.0, 0.2, 11.0, Vector3(0.6, 1.95, 0))
	shots.append(await _p.shot(Vector2i(560, 560)))
	_glow(false)
	_p.save(shots, 4, "godot_%s_close.png" % _p.character)


func _strip(first: String) -> void:
	var shots: Array[Image] = []
	var length: float = float(_p.info["clips"][first]["length"])
	for azimuth: float in [25.0, 90.0]:
		for i: int in 12:
			_p.pose(first, length * i / 12.0)
			_p.look(azimuth, 0.2, 7.4, Vector3(0.1, 1.55, 0))
			shots.append(await _p.shot(Vector2i(300, 380)))
	_p.save(shots, 6, "godot_%s_idle.png" % _p.character)


func _scale() -> void:
	_stand("player", Vector3(-1.9, 0, -0.2), 180.0, ["keeper_sword", "keeper_shield"])
	var folk: Node3D = _stand("risen_folk", Vector3(-3.1, 0, 0), 165.0, [])
	var table: Variant = JSON.parse_string(FileAccess.get_file_as_string("res://assets/characters/risen_folk/risen_folk_clips.json"))
	Preview.dress(folk, table, "b", PackedStringArray(["Hood", "Creel"]))
	var shots: Array[Image] = []
	_p.look(0.0, 0.3, 11.5, Vector3(0.0, 1.8, 0))
	shots.append(await _p.shot(Vector2i(1100, 720)))
	_p.look(160.0, 0.6, 11.5, Vector3(-0.4, 1.8, 0))
	shots.append(await _p.shot(Vector2i(1100, 720)))
	_p.save(shots, 2, "godot_%s_scale.png" % _p.character)
	_clear()


func _mist() -> void:
	var water := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(160, 160)
	water.mesh = plane
	water.position.y = 0.3
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(Color("#2B484D"), 0.82)
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.roughness = 0.12
	mat.normal_enabled = true
	mat.normal_texture = load("res://assets/world/shared/water_normal.png")
	mat.normal_scale = 0.35
	mat.uv1_scale = Vector3(40, 40, 1)
	water.material_override = mat
	_p.add_child(water)
	var bed := StandardMaterial3D.new()
	bed.albedo_color = Color(0.09, 0.10, 0.10)
	_p.floor_mesh.material_override = bed
	_p.set_fov(PLAY_FOV)
	var hero: Node3D = _stand("player", Vector3.ZERO, 0.0, ["keeper_sword", "keeper_shield"])
	var shots: Array[Image] = []
	for look: int in 3:
		if look == 1:
			_p.environment.fog_light_color = Color("#3E545C")
			_p.environment.fog_depth_begin = 3.0
			_p.environment.fog_depth_end = 52.0
			_p.environment.fog_depth_curve = 0.9
			_p.environment.background_color = Color("#3E545C")
			_p.environment.fog_density = 0.97
		elif look == 2:
			_blacken()
			water.visible = false
		for distance: float in [10.0, 25.0]:
			hero.position = Vector3(1.0, 0, -distance)
			_p.look(0.0, 0.55, distance + 4.2, Vector3(0, 1.75, 0))
			shots.append(await _p.shot(Vector2i(1120, 630)))
	_p.save(shots, 2, "godot_%s_mist.png" % _p.character)


func _blacken() -> void:
	var flat := StandardMaterial3D.new()
	flat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	flat.albedo_color = Color.BLACK
	flat.cull_mode = BaseMaterial3D.CULL_DISABLED
	for body: Node in _extra + ([_p.get_model()] as Array[Node]):
		for node: Node in body.find_children("*", "MeshInstance3D", true, false):
			(node as MeshInstance3D).material_override = flat
	_p.floor_mesh.visible = false
	_p.environment.background_color = Color(0.7, 0.7, 0.7)
	_p.environment.fog_enabled = false


## glow にある名前の面だけを光らせる。ゲームでも同じ手順でよい (面の素材を写し、emission を動かす)。
func _glow(lit: bool) -> void:
	for node: Node in _p.get_model().find_children("*", "MeshInstance3D", true, false):
		var mesh := node as MeshInstance3D
		for i: int in mesh.mesh.get_surface_count():
			var base := mesh.mesh.surface_get_material(i) as BaseMaterial3D
			if not (_p.info.get("glow", []) as Array).has(base.resource_name):
				continue
			var hot: BaseMaterial3D = null
			if lit:
				hot = base.duplicate() as BaseMaterial3D
				hot.emission_enabled = true
				hot.emission = DANGER
				hot.emission_energy_multiplier = 0.9
				hot.albedo_color = Color(0.25, 0.25, 0.25)
			mesh.set_surface_override_material(i, hot)


func _bone(bone: StringName, offset: Vector3 = Vector3.ZERO) -> Vector3:
	var skeleton: Skeleton3D = _p.get_skeleton()
	return skeleton.global_transform * (skeleton.get_bone_global_pose(skeleton.find_bone(bone)) * offset)


func _stand(id: String, at: Vector3, yaw: float, weapons: Array) -> Node3D:
	var body: Node3D = (load("res://assets/characters/%s/%s.glb" % [id, id]) as PackedScene).instantiate()
	_p.add_child(body)
	body.position = at
	body.rotation_degrees.y = yaw
	var player := body.find_child("AnimationPlayer", true, false) as AnimationPlayer
	player.play("idle")
	player.seek(0.0, true)
	player.pause()
	for i: int in weapons.size():
		_p.hold(body, [&"WeaponR", &"WeaponL"][i], "res://assets/characters/weapons/%s.glb" % weapons[i])
	_extra.append(body)
	return body


func _clear() -> void:
	for body: Node3D in _extra:
		body.queue_free()
	_extra.clear()
