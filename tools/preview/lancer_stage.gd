extends RefCounted
## character_preview.gd の --mode=lancer。目地の光る塩の槍兵を撮る。
##   godot_<ID>_looks.png   2 通りの姿（行）を 6 方向から
##   godot_<ID>_lit.png     目地を消した姿（上）と点けた姿（下）。墓所の暗さ
##   godot_<ID>_close.png   右手・左手の握り、頭、穂、槍の細旗、腰の名札
##   godot_<ID>_wait.png    待機のコマ並び（斜め前と横）
##   godot_<ID>_dark.png    墓所の暗さの 8・14・25 m（1920x1080 の真ん中を縮めずに切り出す）。行 = 番、近衛、塩の像の代わり、兵
##   godot_<ID>_cast.png    主人公（長槍）・兵・灯持ち・鐘割りとの並び。暗い所、明るい前と後ろ、白黒の輪郭
## --clips=looks,lit,close,wait,dark,cast で選ぶ。--resolution 1920x1080 で動かす。
## 塩の像は KIT-4 がまだ無いので、組んだ手と頭のある簡単な立体で代える。

const Preview = preload("res://tools/preview/character_preview.gd")
const SEAM := Color("#5FB8FF")  ## art.md 9 章の目地の光
const SEAM_ENERGY: float = 3.2
const ID := "salt_lancer"

var _p: Preview
var _extra: Array[Node3D] = []


func run(preview: Preview) -> void:
	_p = preview
	(_p.get_model() as Node3D).visible = false
	for part: String in ["looks", "close", "wait", "lit", "dark", "cast"]:
		if _p.only.is_empty() or _p.only.has(part):
			await call("_" + part)
			_clear()


## 目地の光の強さを変える。0 = 消えた。glow の名前の面だけ素材を写して emission を動かす（ENM-4 も同じ手順）。
static func light_up(body: Node, level: float) -> void:
	for node: Node in body.find_children("*", "MeshInstance3D", true, false):
		var mesh := node as MeshInstance3D
		for i: int in mesh.mesh.get_surface_count():
			var base := mesh.mesh.surface_get_material(i) as BaseMaterial3D
			if base == null or base.resource_name != "lancer_seam":
				continue
			var hot := base.duplicate() as BaseMaterial3D
			hot.emission_enabled = level > 0.0
			hot.emission_texture = base.albedo_texture
			hot.emission_operator = BaseMaterial3D.EMISSION_OP_MULTIPLY
			hot.emission = SEAM
			hot.emission_energy_multiplier = SEAM_ENERGY * level
			hot.disable_fog = level > 0.0  # 遠くで、目地の点だけは霧に沈めない
			hot.albedo_color = Color(0.4, 0.4, 0.4)
			mesh.set_surface_override_material(i, hot)


func _stand(id: String, look: String, at: Vector3, yaw: float = 0.0, time: float = 0.0) -> Node3D:
	var folder: String = "res://assets/characters/%s/%s" % [id, id]
	var body: Node3D = (load(folder + ".glb") as PackedScene).instantiate()
	_p.add_child(body)
	body.position = at
	body.rotation_degrees.y = 180.0 + yaw
	_at(body, time)
	if look != "":
		var table: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(folder + "_clips.json"))
		var wear: Dictionary = table["looks"][look]
		Preview.dress(body, table, str(wear["color"]), PackedStringArray(wear["parts"]))
	if id == ID:
		light_up(body, 1.0)
	_extra.append(body)
	return body


func _at(body: Node3D, time: float) -> void:
	var player := body.find_child("AnimationPlayer", true, false) as AnimationPlayer
	player.play("idle")
	player.seek(time, true)
	player.pause()


func _bone(body: Node3D, bone: StringName, offset: Vector3 = Vector3.ZERO) -> Vector3:
	var skeleton := body.find_child("Skeleton3D", true, false) as Skeleton3D
	return skeleton.global_transform * (skeleton.get_bone_global_pose(skeleton.find_bone(bone)) * offset)


func _clear() -> void:
	for body: Node3D in _extra:
		body.queue_free()
	_extra.clear()


## 区域 C の暗さ（art.md 4 章）: 月なし、環境光 0.30、霧 8 → 40 m。
func _night(on: bool) -> void:
	var env: Environment = _p.environment
	for sun: DirectionalLight3D in _p.suns:
		sun.visible = not on
	if not on:
		env.ambient_light_energy = 0.55
		return
	env.background_color = Color("#0A1014")
	env.ambient_light_color = Color("#86969B")
	env.ambient_light_energy = 0.30
	env.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED
	env.fog_mode = Environment.FOG_MODE_DEPTH
	env.fog_light_color = Color("#0D151A")
	env.fog_depth_begin = 8.0
	env.fog_depth_end = 40.0
	env.fog_depth_curve = 1.0
	env.fog_density = 1.0
	env.tonemap_exposure = 1.25
	env.glow_enabled = true
	env.glow_intensity = 0.35
	env.glow_hdr_threshold = 1.0
	var stone := StandardMaterial3D.new()
	stone.albedo_color = Color("#555C5F")
	stone.roughness = 0.85
	_p.floor_mesh.material_override = stone


func _looks() -> void:
	var shots: Array[Image] = []
	for look: String in ["warden", "royal"]:
		_stand(ID, look, Vector3.ZERO)
		for azimuth: float in [0.0, 40.0, 90.0, 145.0, 180.0, 270.0]:
			_p.look(azimuth, 0.4, 6.4, Vector3(0, 1.28, 0))
			shots.append(await _p.shot(Vector2i(420, 520)))
		_clear()
		await _p.get_tree().process_frame
	_p.save(shots, 6, "godot_%s_looks.png" % ID)


func _close() -> void:
	var shots: Array[Image] = []
	for look: String in ["warden", "royal"]:
		var body: Node3D = _stand(ID, look, Vector3.ZERO)
		for spot: Array in [[&"WeaponR", Vector3.ZERO, -50.0, 0.1, 1.1], [&"WeaponL", Vector3.ZERO, 40.0, 0.1, 1.1], [&"Head", Vector3(0, 0.05, 0), 12.0, 0.0, 1.8],
				[&"Head", Vector3.ZERO, 150.0, 0.5, 2.6], [&"WeaponR", Vector3(0, 1.45, 0), 60.0, 0.0, 2.6], [&"LeftUpperLeg", Vector3.ZERO, 100.0, 0.2, 2.2]]:
			_p.look(spot[2], spot[3], spot[4], _bone(body, spot[0], spot[1]))
			shots.append(await _p.shot(Vector2i(460, 460)))
		_clear()
		await _p.get_tree().process_frame
	_p.save(shots, 6, "godot_%s_close.png" % ID)


func _wait() -> void:
	var shots: Array[Image] = []
	var body: Node3D = _stand(ID, "royal", Vector3.ZERO)
	for azimuth: float in [30.0, 90.0]:
		for i: int in 8:
			_at(body, 2.8 * i / 8.0)
			_p.look(azimuth, 0.4, 6.4, Vector3(0, 1.28, 0))
			shots.append(await _p.shot(Vector2i(320, 420)))
	_p.save(shots, 8, "godot_%s_wait.png" % ID)


func _lit() -> void:
	_night(true)
	var shots: Array[Image] = []
	var body: Node3D = _stand(ID, "warden", Vector3.ZERO)
	for level: float in [0.0, 1.0]:
		light_up(body, level)
		for azimuth: float in [0.0, 40.0, 90.0, 180.0]:
			_p.look(azimuth, 0.4, 5.6, Vector3(0, 1.20, 0))
			shots.append(await _p.shot(Vector2i(480, 560)))
	_p.save(shots, 4, "godot_%s_lit.png" % ID)


## 主人公の後ろのカメラと同じ視野 60 度で、距離ごとに見る。縮めずに切り出す。
func _dark() -> void:
	_night(true)
	_p.set_fov(60.0)
	var shots: Array[Image] = []
	for row: String in ["warden", "royal", "statue", "soldier"]:
		if row == "statue":
			_statue(Vector3.ZERO)
		elif row == "soldier":
			_stand("risen_soldier", "gate", Vector3.ZERO)
		else:
			_stand(ID, row, Vector3.ZERO)
		for distance: float in [8.0, 14.0, 25.0]:
			_p.look(0.0, 0.7, distance, Vector3(0, 1.3, 0))
			await RenderingServer.frame_post_draw
			await RenderingServer.frame_post_draw
			var img: Image = _p.get_viewport().get_texture().get_image()
			img.convert(Image.FORMAT_RGB8)
			shots.append(img.get_region(Rect2i((img.get_width() - 480) / 2, (img.get_height() - 420) / 2, 480, 420)))
		_clear()
		await _p.get_tree().process_frame
	_p.set_fov(32.0)
	_p.save(shots, 3, "godot_%s_dark.png" % ID)


func _statue(at: Vector3) -> void:
	var salt := StandardMaterial3D.new()
	salt.albedo_color = Color("#C9D1CE")
	salt.roughness = 0.7
	var root := Node3D.new()
	_p.add_child(root)
	root.position = at
	for part: Array in [[0.20, 0.40, 1.45, Vector3(0, 0.72, 0)], [0.10, 0.12, 0.30, Vector3(0, 1.72, 0.03)], [0.07, 0.10, 0.34, Vector3(0, 1.25, -0.24)]]:
		var shape := CylinderMesh.new()
		shape.top_radius = part[0]
		shape.bottom_radius = part[1]
		shape.height = part[2]
		shape.radial_segments = 10
		var node := MeshInstance3D.new()
		node.mesh = shape
		node.material_override = salt
		node.position = part[3]
		root.add_child(node)
	_extra.append(root)


func _cast() -> void:
	_night(true)
	var hero: Node3D = _stand("player", "", Vector3(3.6, 0, 0))
	_p.hold(hero, &"WeaponR", "res://assets/characters/weapons/long_spear.glb")
	_p.hold(hero, &"WeaponL", "res://assets/characters/weapons/keeper_shield.glb")
	var holder := hero.find_child("Skeleton3D", true, false).get_child(-2) as Node3D
	(holder.get_child(0) as Node3D).rotation_degrees.x = -15.0  # 槍を起こして持つ（characters-notes.md 10.2）
	_stand("risen_soldier", "gate", Vector3(2.0, 0, 0), 8.0)
	_stand(ID, "warden", Vector3(0.6, 0, 0), 0.0)
	_stand(ID, "royal", Vector3(-1.1, 0, 0), 0.0, 1.0)
	var lamp_man: Node3D = _stand("lantern_bearer", "street", Vector3(-3.1, 0, 0))
	_flame(lamp_man)
	_stand("bell_breaker", "", Vector3(-5.6, 0, 0))
	var target := Vector3(-1.0, 1.35, 0)
	var shots: Array[Image] = []
	_p.look(0.0, 0.5, 13.5, target)
	shots.append(await _p.shot(Vector2i(1500, 640)))
	_night(false)
	for azimuth: float in [0.0, 180.0]:
		_p.look(azimuth, 0.5, 13.5, target)
		shots.append(await _p.shot(Vector2i(1500, 640)))
	var flat := StandardMaterial3D.new()
	flat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	flat.albedo_color = Color.BLACK
	var meshes: Array[MeshInstance3D] = []
	for body: Node3D in _extra:
		for node: Node in body.find_children("*", "MeshInstance3D", true, false):
			meshes.append(node as MeshInstance3D)
			for i: int in (node as MeshInstance3D).mesh.get_surface_count():
				(node as MeshInstance3D).set_surface_override_material(i, flat)
	_p.floor_mesh.visible = false
	_p.environment.background_color = Color(0.7, 0.7, 0.7)
	_p.environment.fog_enabled = false
	_p.look(0.0, 0.5, 13.5, target)
	shots.append(await _p.shot(Vector2i(1500, 640)))
	_p.save(shots, 1, "godot_%s_cast.png" % ID)


## 灯持ちの提灯だけを、色を見比べるために灯す（正しい灯は lantern_stage.gd）。
func _flame(body: Node3D) -> void:
	for node: Node in body.find_children("*", "MeshInstance3D", true, false):
		var mesh := node as MeshInstance3D
		for i: int in mesh.mesh.get_surface_count():
			var base := mesh.mesh.surface_get_material(i) as BaseMaterial3D
			if base != null and base.resource_name in ["lantern_skin", "lantern_flame"]:
				var hot := base.duplicate() as BaseMaterial3D
				hot.emission_enabled = true
				hot.emission = Color("#FF6420")
				hot.emission_energy_multiplier = 1.9
				mesh.set_surface_override_material(i, hot)
	var lamp := OmniLight3D.new()
	lamp.light_color = Color("#FF9440")
	lamp.light_energy = 1.6
	lamp.omni_range = 9.0
	body.add_child(lamp)
	lamp.global_position = _bone(body, &"Lamp_1", Vector3(0, 0.34, 0))
