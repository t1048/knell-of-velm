extends RefCounted
## character_preview.gd の --mode=giant。通路に立つ大型の敵 (鐘割り) を撮る。
##   godot_<ID>_views.png   6 方向の全身
##   godot_<ID>_close.png   両手の握り、頭、背の物
##   godot_<ID>_glow.png    glow の面を光らせる前と後 (正面・斜め・背中、暗い所)
##   godot_<ID>_idle.png    先頭のクリップのコマ並び (斜め前と横)
##   godot_<ID>_cast.png    主人公・兵・ガルムと並べた大きさ (前・後ろ・白黒の輪郭)
##   godot_<ID>_hall.png    幅 4 m の通路の奥 12 m と 20 m。上から 街の光、墓所の暗さ、白黒の輪郭、同じ所に立つガルムの輪郭
## --clips=views,close,glow,idle,cast,hall で選ぶ。

const Preview = preload("res://tools/preview/character_preview.gd")
const DANGER := Color("#FF4B1F")
const PLAY_FOV: float = 60.0

var _p: Preview
var _extra: Array[Node3D] = []
var _first: String = ""


func run(preview: Preview) -> void:
	_p = preview
	_first = (_p.info["clips"] as Dictionary).keys()[0]
	_p.pose(_first, 0.0)
	_report_hold()
	if _wants("views"):
		await _views()
	if _wants("close"):
		await _close()
	if _wants("idle"):
		await _strip()
	if _wants("glow"):
		await _glows()
	if _wants("cast"):
		await _cast()
	if _wants("hall"):
		await _hall()


func _wants(part: String) -> bool:
	return _p.only.is_empty() or _p.only.has(part)


## 武器の先が床の上を滑らないか、左手が柄の端から離れないかを、待機の 1 周で測る。
func _report_hold() -> void:
	var length: float = float(_p.info["clips"][_first]["length"])
	var box := AABB()
	var gap := AABB()
	for i: int in 29:
		_p.pose(_first, length * i / 28.0)
		var tip: Vector3 = _bone(&"WeaponR", Vector3(0, 1.43, 0))
		var hand: Vector3 = _bone(&"WeaponL") - _bone(&"WeaponR", Vector3(0, -0.53, 0))
		box = AABB(tip, Vector3.ZERO) if i == 0 else box.expand(tip)
		gap = AABB(hand, Vector3.ZERO) if i == 0 else gap.expand(hand)
	print("REPORT 槌の先 位置=", box.get_center().snappedf(0.001), " 動いた幅 mm=", (box.size * 1000.0).snappedf(0.1))
	print("REPORT 左手の握りの中心と石突き m=", gap.get_center().snappedf(0.001), " 動いた幅 mm=", (gap.size * 1000.0).snappedf(0.1))
	_p.pose(_first, 0.0)


func _views() -> void:
	var shots: Array[Image] = []
	for azimuth: float in [0.0, 40.0, 90.0, 145.0, 180.0, 270.0]:
		_p.look(azimuth, 0.3, 7.2, Vector3(0, 1.38, 0))
		shots.append(await _p.shot(Vector2i(560, 640)))
	_p.save(shots, 6, "godot_%s_views.png" % _p.character)


func _close() -> void:
	var shots: Array[Image] = []
	for spot: Array in [[&"WeaponR", -40.0, 0.2, 2.0], [&"WeaponL", 25.0, 0.5, 2.0], [&"Head", 8.0, 0.0, 2.6], [&"Head", -60.0, 0.2, 3.0],
			[&"Bell", 185.0, 0.6, 3.8], [&"Bell", 120.0, 0.4, 3.8], [&"UpperChest", 20.0, 1.6, 4.2], [&"LeftFoot", 30.0, 0.4, 3.0]]:
		_p.look(spot[1], spot[2], spot[3], _bone(spot[0]))
		shots.append(await _p.shot(Vector2i(560, 560)))
	_p.save(shots, 4, "godot_%s_close.png" % _p.character)


func _strip() -> void:
	var shots: Array[Image] = []
	var length: float = float(_p.info["clips"][_first]["length"])
	for azimuth: float in [30.0, 90.0]:
		for i: int in 12:
			_p.pose(_first, length * i / 12.0)
			_p.look(azimuth, 0.3, 6.6, Vector3(0, 1.38, 0))
			shots.append(await _p.shot(Vector2i(300, 360)))
	_p.save(shots, 6, "godot_%s_idle.png" % _p.character)
	_p.pose(_first, 0.0)


func _glows() -> void:
	var shots: Array[Image] = []
	_dark()
	for lit: bool in [false, true]:
		_glow(lit)
		for azimuth: float in [0.0, 35.0, 180.0, 215.0]:
			_p.look(azimuth, 0.5, 6.6, Vector3(0, 1.45, 0))
			shots.append(await _p.shot(Vector2i(560, 600)))
	_glow(false)
	_light()
	_p.save(shots, 4, "godot_%s_glow.png" % _p.character)


func _cast() -> void:
	_stand("player", Vector3(1.75, 0, 0), 180.0, ["keeper_sword", "keeper_shield"])
	var soldier: Node3D = _stand("risen_soldier", Vector3(2.95, 0, 0), 184.0, [])
	var table: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://assets/characters/risen_soldier/risen_soldier_clips.json"))
	Preview.dress(soldier, table, str(table["looks"]["gate"]["color"]), PackedStringArray(table["looks"]["gate"]["parts"]))
	_stand("garum", Vector3(-2.7, 0, 0), 180.0, [])
	var shots: Array[Image] = []
	for look: int in 3:
		if look == 2:
			_blacken(true)
		_p.look(180.0 if look == 1 else 0.0, 0.6, 11.0, Vector3(-0.1, 1.7, 0))
		shots.append(await _p.shot(Vector2i(1200, 675)))
	_blacken(false)
	_clear()
	_p.save(shots, 1, "godot_%s_cast.png" % _p.character)


## 幅 4 m・高さ 5 m の通路の奥に立たせ、主人公の背中越しに見る。
func _hall() -> void:
	var hall := Node3D.new()
	_p.add_child(hall)
	var stone := StandardMaterial3D.new()
	stone.albedo_color = Color("#50585A")
	stone.roughness = 0.9
	for box: Array in [[Vector3(-2.6, 2.5, -12), Vector3(1.2, 5, 44)], [Vector3(2.6, 2.5, -12), Vector3(1.2, 5, 44)], [Vector3(0, 5.4, -12), Vector3(6.4, 0.8, 44)], [Vector3(0, 2.5, 8), Vector3(6.4, 5, 1)]]:
		_block(hall, box[0], box[1], stone)
	for z: float in [-20.0, -14.0, -8.0, -2.0, 4.0]:
		for x: float in [-1.85, 1.85]:
			_block(hall, Vector3(x, 2.5, z), Vector3(0.35, 5, 0.6), stone)
	var bed := StandardMaterial3D.new()
	bed.albedo_color = Color("#4A5153")
	bed.roughness = 0.8
	var was: Material = _p.floor_mesh.material_override
	_p.floor_mesh.material_override = bed
	_p.set_fov(PLAY_FOV)
	var hero: Node3D = _stand("player", Vector3.ZERO, 0.0, ["keeper_sword", "keeper_shield"])
	var other: Node3D = _stand("garum", Vector3.ZERO, 180.0, [])
	other.visible = false
	var lamps: Array[OmniLight3D] = []
	for at: Vector3 in [Vector3(0, 4.4, 2.0), Vector3(0, 4.4, -9.0), Vector3(0, 4.4, -18.0)]:
		var lamp := OmniLight3D.new()
		lamp.position = at
		lamp.omni_range = 11.0
		lamp.light_color = Color("#C9D6DA")
		hall.add_child(lamp)
		lamps.append(lamp)
	var shots: Array[Image] = []
	for look: int in 4:
		_p.environment.fog_light_color = Color("#2A3D45")
		for lamp: OmniLight3D in lamps:
			lamp.light_energy = 2.2 if look == 0 else 0.6
		_p.suns[0].visible = false
		_p.suns[1].visible = false
		_p.environment.ambient_light_energy = 0.30 if look == 0 else 0.10
		if look == 2:
			hall.visible = false
			_blacken(true)
		if look == 3:
			other.visible = true
			(_p.get_model() as Node3D).visible = false
		for distance: float in [12.0, 20.0]:
			hero.position = Vector3(0.9, 0, -distance)
			_p.look(0.0, 0.75, distance + 4.0, Vector3(0.25, 1.55, 0))
			shots.append(await _p.shot(Vector2i(1120, 630)))
	(_p.get_model() as Node3D).visible = true
	_blacken(false)
	_clear()
	hall.queue_free()
	_p.floor_mesh.material_override = was
	_p.save(shots, 2, "godot_%s_hall.png" % _p.character)


func _block(parent: Node3D, at: Vector3, size: Vector3, material: Material) -> void:
	var node := MeshInstance3D.new()
	var box := BoxMesh.new()
	box.size = size
	node.mesh = box
	node.material_override = material
	node.position = at
	parent.add_child(node)


func _dark() -> void:
	_p.environment.background_color = Color(0.020, 0.034, 0.042)
	_p.environment.ambient_light_energy = 0.22
	_p.suns[0].light_energy = 0.25
	_p.suns[1].light_energy = 0.45


func _light() -> void:
	_p.environment.background_color = Color(0.075, 0.115, 0.135)
	_p.environment.ambient_light_energy = 0.55
	_p.suns[0].light_energy = 1.7
	_p.suns[1].light_energy = 1.1


## 輪郭だけにする (床も霧も消す)。
func _blacken(on: bool) -> void:
	var flat: StandardMaterial3D = null
	if on:
		flat = StandardMaterial3D.new()
		flat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		flat.albedo_color = Color.BLACK
		flat.cull_mode = BaseMaterial3D.CULL_DISABLED
	for body: Node in _extra + ([_p.get_model()] as Array[Node]):
		for node: Node in body.find_children("*", "MeshInstance3D", true, false):
			(node as MeshInstance3D).material_override = flat
	_p.floor_mesh.visible = not on
	_p.environment.background_color = Color(0.7, 0.7, 0.7) if on else Color(0.075, 0.115, 0.135)
	_p.environment.fog_enabled = not on


## glow にある名前の面だけを光らせる (ゲームの BossGlow と同じ値)。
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
