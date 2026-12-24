extends RefCounted
## character_preview.gd の --mode=lantern。光る持ち物を持つ敵（灯持ち）を、灯の入った状態で撮る。
##   godot_<ID>_lit.png      灯の強さ 3 段（消えた・ふだん・投げる前）。暗い所の全身と、提灯の拡大
##   godot_<ID>_hood.png     正面・灯の側・反対の側から見た頭巾の奥、右手に玉を持った所、握り、背の壺
##   godot_<ID>_dark.png     真っ暗な所の 8・14・25・40 m（1920x1080 の画面の真ん中を、縮めずに切り出す）。行 = 街・墓所・灯鐘
##   godot_<ID>_cast.png     暗い所で、主人公・民・兵・灯持ち 2 体を並べる。明るい所と、白黒の輪郭
##   godot_<ID>_wait.png     待機のコマ並び（正面と斜め）
##   godot_<ID>_far14.png・_far25.png  真っ暗な所の 14 m と 25 m で、技の灯の動き（行 = 投げる・注ぐ・振る・歩く。縮めずに切り出す）
##   godot_<ID>_acts.png     灯を入れた技と死亡のコマ並び（近く）
## --clips=lit,hood,dark,cast,wait,far,acts で選ぶ。灯の強さは data/moves/<ID>.json の events の lamp（"強さ,かける秒"）に従う。ゲームでは light_up と同じ手順で、面の素材を写して emission を動かす。

const Preview = preload("res://tools/preview/character_preview.gd")
const FIRE := Color("#FF9440")  ## art.md 1 章の提灯の火
const SKIN := Color("#FF6420")  ## 革を透けた火。灯鐘より赤い
const CORE := Color("#FFB070")
const LEVELS: Array[float] = [0.0, 1.0, 2.4]  ## 消えた、ふだん、投げる前
const LAMP_ENERGY: float = 1.6
const LAMP_RANGE: float = 9.0
const FLAME_AT := Vector3(0.0, 0.34, 0.0)  ## 骨 Lamp_1 から見た炎の真ん中

var _p: Preview
var _extra: Array[Node] = []


func run(preview: Preview) -> void:
	_p = preview
	_p.pose("idle", 0.0)
	_night()
	(_p.get_model() as Node3D).visible = false
	if _wants("lit"):
		await _lit()
	if _wants("hood"):
		await _hood()
	if _wants("wait"):
		await _wait()
	if _wants("dark"):
		await _dark()
	if _wants("far"):
		await _far()
	if _wants("acts"):
		await _acts()
	if _wants("cast"):
		await _cast()


func _wants(part: String) -> bool:
	return _p.only.is_empty() or _p.only.has(part)


## 区域 C の暗さ（art.md 4 章）: 月なし、環境光 0.30、霧 8 → 40 m。
func _night() -> void:
	var env: Environment = _p.environment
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
	for sun: DirectionalLight3D in _p.suns:
		sun.visible = false
	var stone := StandardMaterial3D.new()
	stone.albedo_color = Color("#555C5F")
	stone.roughness = 0.85
	_p.floor_mesh.material_override = stone


## 灯の強さを変える。0 = 消えた。光る面（glow の名前の素材）を写して emission を動かし、炎の真ん中（骨 Lamp_1 の先）に光源を置く。
func light_up(body: Node, level: float) -> void:
	var table: Dictionary = _p.info
	for node: Node in body.find_children("*", "MeshInstance3D"):          # 後から足した暈の板は、持ち主が無いので入らない
		var mesh := node as MeshInstance3D
		for i: int in mesh.mesh.get_surface_count():
			var base := mesh.mesh.surface_get_material(i) as BaseMaterial3D
			var part: String = base.resource_name
			if not (table["glow"] as Array).has(part):
				continue
			var hot := base.duplicate() as BaseMaterial3D
			hot.emission_enabled = level > 0.0
			hot.emission_texture = base.albedo_texture          # 革のしみと骨の影が、光にも出る
			hot.emission_operator = BaseMaterial3D.EMISSION_OP_MULTIPLY
			hot.emission = SKIN if part == "lantern_skin" else CORE
			hot.emission_energy_multiplier = level * {"lantern_skin": 1.9, "lantern_flame": 3.0, "shell_ember": 1.6}[part]
			hot.disable_fog = level > 0.0                        # 灯の点だけは霧に沈めない。体は霧に溶け、灯が先に見える
			hot.albedo_color = Color(0.35, 0.35, 0.35) if level > 0.0 else Color(0.30, 0.32, 0.33)
			mesh.set_surface_override_material(i, hot)
	var skeleton := body.find_child("Skeleton3D", true, false) as Skeleton3D
	var lamp := skeleton.get_node_or_null("Flame/Lamp") as OmniLight3D
	if lamp == null:
		var holder := BoneAttachment3D.new()
		holder.name = "Flame"
		skeleton.add_child(holder)
		holder.bone_name = &"Lamp_1"
		lamp = OmniLight3D.new()
		lamp.name = "Lamp"
		holder.add_child(lamp)
		lamp.position = FLAME_AT
		lamp.light_color = FIRE
		lamp.omni_range = LAMP_RANGE
		lamp.add_child(_make_halo())
	lamp.visible = level > 0.0
	lamp.light_energy = LAMP_ENERGY * level
	((lamp.get_child(0) as MeshInstance3D).material_override as StandardMaterial3D).albedo_color.a = 0.38 * level


## 灯のまわりの暈。いつもカメラを向く 1 枚の板。灯鐘の暈（直径 3.4 m）より小さく、赤い。
func _make_halo() -> MeshInstance3D:
	var fade := Gradient.new()
	fade.set_color(0, Color.WHITE)
	fade.set_color(1, Color(0, 0, 0, 1))
	fade.add_point(0.35, Color(0.30, 0.30, 0.30))
	var image := GradientTexture2D.new()
	image.gradient = fade
	image.fill = GradientTexture2D.FILL_RADIAL
	image.fill_from = Vector2(0.5, 0.5)
	image.fill_to = Vector2(1.0, 0.5)
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	mat.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
	mat.disable_fog = true
	mat.albedo_texture = image
	mat.albedo_color = SKIN
	var quad := QuadMesh.new()
	quad.size = Vector2(1.6, 1.6)
	var halo := MeshInstance3D.new()
	halo.mesh = quad
	halo.material_override = mat
	halo.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return halo


func _bearer(look: String, at: Vector3, yaw: float, time: float = 0.0, shell: bool = false) -> Node3D:
	var body: Node3D = _stand("lantern_bearer", at, yaw, time)
	var wear: Dictionary = _p.info["looks"][look]
	var parts := PackedStringArray(wear["parts"])
	if shell:
		parts.append("Shell")
	Preview.dress(body, _p.info, str(wear["color"]), parts)
	light_up(body, 1.0)
	return body


func _stand(id: String, at: Vector3, yaw: float, time: float = 0.0) -> Node3D:
	var body: Node3D = (load("res://assets/characters/%s/%s.glb" % [id, id]) as PackedScene).instantiate()
	_p.add_child(body)
	body.position = at
	body.rotation_degrees.y = 180.0 + yaw
	_at(body, time)
	_extra.append(body)
	return body


func _at(body: Node3D, time: float) -> void:
	var player := body.find_child("AnimationPlayer", true, false) as AnimationPlayer
	player.play("idle")
	player.seek(time, true)
	player.pause()


func _bone(body: Node3D, bone: StringName) -> Vector3:
	var skeleton := body.find_child("Skeleton3D", true, false) as Skeleton3D
	return skeleton.global_transform * skeleton.get_bone_global_pose(skeleton.find_bone(bone)).origin


## クリップと技の events を合わせた、その時刻の灯の強さ。[秒, "lamp", "強さ,かける秒"] = その時刻から、その秒をかけて移る。
func _level(table: Dictionary, clip: String, time: float) -> float:
	var events: Array = (table["clips"][clip] as Dictionary).get("events", []) + (table["moves"].get(clip, {}) as Dictionary).get("events", [])
	var level: float = 1.0
	for event: Array in events:
		if event[1] == "lamp" and float(event[0]) <= time:
			var to: PackedFloat64Array = str(event[2]).split_floats(",")
			level = lerpf(level, to[0], clampf((time - float(event[0])) / maxf(to[1], 0.001), 0.0, 1.0))
	return level


## 技の途中の姿勢・灯・玉・体の移動を、data の時刻のとおりにする。
func _act(body: Node3D, table: Dictionary, clip: String, time: float) -> void:
	var player := body.find_child("AnimationPlayer", true, false) as AnimationPlayer
	player.play(clip)
	player.seek(time, true)
	player.pause()
	light_up(body, _level(table, clip, time))
	var move: Dictionary = table["moves"].get(clip, {})
	var lunge: Array = move.get("lunge", [0.0, 1.0, 0.0])
	body.position.z = -float(lunge[2]) * clampf(inverse_lerp(float(lunge[0]), float(lunge[1]), time), 0.0, 1.0)
	var held := false
	for event: Array in move.get("events", []):
		if float(event[0]) <= time and event[1] in ["shell", "throw"]:
			held = event[1] == "shell"
	(body.find_child("Shell", true, false) as Node3D).visible = held


## 灯だけで技を見分けられるか。明るい所の重心と量も REPORT に出す（画面の px。上が +）。
func _far() -> void:
	var table: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/moves/%s.json" % _p.character))
	var body: Node3D = _bearer("street", Vector3.ZERO, 0.0)
	_p.set_fov(60.0)
	for distance: float in [14.0, 25.0]:
		var shots: Array[Image] = []
		var base := Vector2.ZERO
		for clip: String in ["atk_throw", "atk_pour", "atk_swing", "walk_f"]:
			var line: String = ""
			for i: int in 8:
				var time: float = float(table["clips"][clip]["length"]) * i / 8.0 if clip == "walk_f" else [0.0, 0.2, 0.4, 0.55, 0.7, 0.8, 0.95, 1.2][i]
				_act(body, table, clip, time)
				_p.look(0.0, 0.7, distance, Vector3(0, 1.2, 0))
				var img: Image = await _full()
				img = img.get_region(Rect2i((img.get_width() - 220) / 2, (img.get_height() - 220) / 2, 220, 220))
				var spot: Vector3 = _hot(img)
				if shots.is_empty():
					base = Vector2(spot.x, spot.y)
				line += " %.2f秒(%+.0f,%+.0f 量%.0f)" % [time, spot.x - base.x, base.y - spot.y, spot.z]
				shots.append(img)
			print("REPORT 灯 %.0f m %s:%s" % [distance, clip, line])
		_p.save(shots, 8, "godot_%s_far%.0f.png" % [_p.character, distance])
	_p.set_fov(32.0)
	_clear()


## 明るい所（輝度 0.5 以上）の重心 x・y と、画素の数。
func _hot(img: Image) -> Vector3:
	var sum := Vector3.ZERO
	for y: int in img.get_height():
		for x: int in img.get_width():
			if img.get_pixel(x, y).get_luminance() > 0.5:
				sum += Vector3(x, y, 1.0)
	return Vector3(sum.x / maxf(sum.z, 1.0), sum.y / maxf(sum.z, 1.0), sum.z)


func _acts() -> void:
	var table: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/moves/%s.json" % _p.character))
	var body: Node3D = _bearer("street", Vector3.ZERO, 0.0)
	var shots: Array[Image] = []
	for row: Array in [["atk_throw", 0.0, 0.18, 0.4, 0.6, 0.78, 0.84, 0.95, 1.2], ["atk_pour", 0.0, 0.35, 0.58, 0.8, 0.95, 1.1, 1.3, 1.6], ["atk_swing", 0.0, 0.3, 0.44, 0.5, 0.57, 0.64, 0.8, 1.05], ["death", 0.1, 0.35, 0.6, 0.9, 1.25, 1.45, 1.7, 2.2]]:
		for i: int in 8:
			_act(body, table, row[0], row[i + 1])
			_p.look(25.0, 0.4, 5.2, Vector3(0, 1.0, 0))
			shots.append(await _p.shot(Vector2i(320, 340)))
	_p.save(shots, 8, "godot_%s_acts.png" % _p.character)
	_clear()


func _clear() -> void:
	for body: Node in _extra:
		body.queue_free()
	_extra.clear()


func _lit() -> void:
	var shots: Array[Image] = []
	var body: Node3D = _bearer("street", Vector3.ZERO, 0.0)
	for level: float in LEVELS:
		light_up(body, level)
		_p.look(20.0, 0.3, 4.4, Vector3(-0.15, 0.95, 0))
		shots.append(await _p.shot(Vector2i(560, 620)))
	for level: float in LEVELS:
		light_up(body, level)
		_p.look(35.0, 0.10, 1.5, _bone(body, &"Lamp_1") - Vector3(0, 0.24, 0))
		shots.append(await _p.shot(Vector2i(560, 620)))
	_p.save(shots, 3, "godot_%s_lit.png" % _p.character)
	_clear()


func _hood() -> void:
	var shots: Array[Image] = []
	var body: Node3D = _bearer("crypt", Vector3.ZERO, 0.0, 0.0, true)
	var head: Vector3 = _bone(body, &"Head") + Vector3(0, 0.05, 0)
	for azimuth: float in [0.0, 40.0, -35.0]:
		_p.look(azimuth, 0.0, 1.7, head)
		shots.append(await _p.shot(Vector2i(560, 560)))
	_p.look(-40.0, 0.1, 1.3, _bone(body, &"WeaponR"))
	shots.append(await _p.shot(Vector2i(560, 560)))
	_p.look(150.0, 0.25, 1.2, _bone(body, &"WeaponL"))
	shots.append(await _p.shot(Vector2i(560, 560)))
	_p.look(165.0, 0.5, 2.4, Vector3(0, 1.2, 0))
	shots.append(await _p.shot(Vector2i(560, 560)))
	_p.save(shots, 3, "godot_%s_hood.png" % _p.character)
	_clear()


func _wait() -> void:
	var shots: Array[Image] = []
	var body: Node3D = _bearer("street", Vector3.ZERO, 0.0)
	for azimuth: float in [0.0, 50.0]:
		for i: int in 8:
			_at(body, 2.8 * i / 8.0)
			_p.look(azimuth, 0.3, 4.6, Vector3(-0.15, 0.92, 0))
			shots.append(await _p.shot(Vector2i(320, 380)))
	_p.save(shots, 8, "godot_%s_wait.png" % _p.character)
	_clear()


## 主人公の背中越しに見た距離で並べる。カメラは体の 4 m 後ろ、視野 60 度。
func _dark() -> void:
	var shots: Array[Image] = []
	_p.set_fov(60.0)
	for row: String in ["street", "crypt", "bell"]:
		var body: Node3D
		if row == "bell":
			body = _rest_bell()
		else:
			body = _bearer(row, Vector3.ZERO, 0.0)
		for distance: float in [8.0, 14.0, 25.0, 40.0]:
			_p.look(0.0, 0.7, distance, Vector3(0, 1.2, 0))
			var img: Image = await _full()
			shots.append(img.get_region(Rect2i((img.get_width() - 480) / 2, (img.get_height() - 400) / 2, 480, 400)))
		_clear()
		body = null
	_p.save(shots, 4, "godot_%s_dark.png" % _p.character)
	var bell: Node3D = _rest_bell()
	bell.position = Vector3(3.2, 0, 1.0)
	_bearer("street", Vector3(-1.5, 0, 0), 0.0)
	shots = []
	_p.look(0.0, 0.7, 11.0, Vector3(0.8, 1.2, 0))
	shots.append(await _p.shot(Vector2i(1280, 720)))
	_p.save(shots, 1, "godot_%s_bell.png" % _p.character)
	_clear()
	_p.set_fov(32.0)


func _full() -> Image:
	await RenderingServer.frame_post_draw
	await RenderingServer.frame_post_draw
	var img: Image = _p.get_viewport().get_texture().get_image()
	img.convert(Image.FORMAT_RGB8)
	return img


## 灯った灯鐘。見た目の glb に、灯鐘と同じ光（rest_bell.gd の値）を置く。
func _rest_bell() -> Node3D:
	var bell: Node3D = (load("res://assets/world/common/rest_bell.glb") as PackedScene).instantiate()
	_p.add_child(bell)
	var lamp := OmniLight3D.new()
	lamp.light_color = Color("#FFB765")
	lamp.light_energy = 2.4
	lamp.omni_range = 14.0
	lamp.position.y = 1.1
	bell.add_child(lamp)
	(bell.find_child("rest_bell_crust", true, false) as Node3D).visible = false
	_extra.append(bell)
	return bell


func _cast() -> void:
	var hero: Node3D = _stand("player", Vector3(2.9, 0, 0), 0.0)
	_p.hold(hero, &"WeaponR", "res://assets/characters/weapons/keeper_sword.glb")
	_p.hold(hero, &"WeaponL", "res://assets/characters/weapons/keeper_shield.glb")
	for one: Array in [["risen_soldier", "gate", 1.7], ["risen_folk", "towns", 0.6], ["risen_folk", "fisher", -0.3]]:
		var body: Node3D = _stand(one[0], Vector3(one[2], 0, 0), 8.0, 0.3)
		var table: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://assets/characters/%s/%s_clips.json" % [one[0], one[0]]))
		var wear: Dictionary = table["looks"][one[1]]
		Preview.dress(body, table, str(wear["color"]), PackedStringArray(wear["parts"]))
	_bearer("street", Vector3(-1.7, 0, 0), 0.0)
	_bearer("crypt", Vector3(-3.4, 0, 0), 8.0, 0.8)
	var shots: Array[Image] = []
	var target := Vector3(-0.4, 0.95, 0)
	_p.look(0.0, 0.5, 9.5, target)
	shots.append(await _p.shot(Vector2i(1280, 560)))
	for sun: DirectionalLight3D in _p.suns:
		sun.visible = true
	_p.environment.ambient_light_energy = 0.55
	for azimuth: float in [0.0, 180.0]:
		_p.look(azimuth, 0.5, 9.5, target)
		shots.append(await _p.shot(Vector2i(1280, 560)))
	var flat := StandardMaterial3D.new()
	flat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	flat.albedo_color = Color.BLACK
	for body: Node in _extra:
		for node: Node in body.find_children("*", "MeshInstance3D", true, false):
			var mesh := node as MeshInstance3D
			mesh.material_override = flat
			mesh.visible = mesh.visible and not mesh.mesh is QuadMesh          # 暈は輪郭に入れない
	_p.floor_mesh.visible = false
	_p.environment.background_color = Color(0.7, 0.7, 0.7)
	_p.environment.fog_enabled = false
	_p.look(0.0, 0.5, 15.0, target)
	shots.append(await _p.shot(Vector2i(1280, 560)))
	_p.save(shots, 1, "godot_%s_cast.png" % _p.character)
	for body: Node in _extra:                                   # 素材を差し替えた面に黒を重ねたまま片付けると、終了時に ERROR が出る
		for node: Node in body.find_children("*", "MeshInstance3D", true, false):
			(node as MeshInstance3D).material_override = null
	await _p.get_tree().process_frame
