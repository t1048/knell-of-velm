extends RefCounted
## character_preview.gd の --mode=oldren。沈王オルドレンを撮る。
##   godot_oldren_looks.png   1 段階目（上）と 2 段階目（下）を 6 方向から
##   godot_oldren_glow.png    胸の光 0・50・100% と、弔い布がほどける 0・35・70・100%
##   godot_oldren_close.png   頭と王冠、胸、右手の握り、左の素手、両手の握り（下見の動き）、背中
##   godot_oldren_wait.png    待機のコマ並び（斜め前と横）
##   godot_oldren_cast.png    鐘割り・ガルム・イゼル・主人公との並び。大鐘楼の明るさ、明るい前と後ろ、白黒の輪郭
##   godot_oldren_hall.png    大鐘楼の明るさの 8・14・25 m（1920x1080 の真ん中を縮めずに切り出す）。行 = 1 段階目、2 段階目、ガルム
##   godot_oldren_sit.png     背を向けて座った姿（登場の始まり）。霧の入口 16 m、8 m、近くの斜め後ろ
##   godot_oldren_sword.png   両手剣と、拾える王の剣
## --clips=looks,glow,close,wait,cast,hall,sit,sword で選ぶ。--resolution 1920x1080 で動かす。
## 下見の動き（座る・両手の握り）は、クリップ intro がまだ無い間だけ docs/screenshots/chr21/try/oldren.glb（build_oldren.py -- --reuse --try --out …）から読む。

const Preview = preload("res://tools/preview/character_preview.gd")
const Lancer = preload("res://tools/preview/lancer_stage.gd")
const ID := "oldren"
const TONGUE := Color("#A9E4F0")  ## art.md 1 章の青白（鳴った鐘と同じ色）
const TONGUE_ENERGY: float = 3.4
const TRY_FILE := "res://docs/screenshots/chr21/try/oldren.glb"

var _p: Preview
var _extra: Array[Node3D] = []


func run(preview: Preview) -> void:
	_p = preview
	(_p.get_model() as Node3D).visible = false
	for part: String in ["looks", "glow", "close", "wait", "cast", "hall", "sit", "sword"]:
		if _p.only.is_empty() or _p.only.has(part):
			await call("_" + part)
			await _clear()


## 段階を変える。1 = 弔い布、2 = 布が無く、胸の舌が光る。
static func phase(body: Node, number: int) -> void:
	unwrap(body, 0.0 if number == 1 else 1.0)
	light_up(body, 0.0 if number == 1 else 1.0)


## 胸の鐘の舌の光。0 = 消えた、1 = 全部。glow の名前の面だけ、素材を写して emission を動かす（BOS-5 も同じ手順）。
## 拍で脈打たせるときは、この値を 2.4 秒の周期で動かす（art.md 9 章）。
static func light_up(body: Node, level: float) -> void:
	for node: Node in body.find_children("*", "MeshInstance3D", true, false):
		var mesh := node as MeshInstance3D
		for i: int in mesh.mesh.get_surface_count():
			var base := mesh.mesh.surface_get_material(i) as BaseMaterial3D
			if base == null or base.resource_name != "oldren_tongue":
				continue
			var hot := base.duplicate() as BaseMaterial3D
			hot.emission_enabled = level > 0.0
			hot.emission_texture = base.albedo_texture
			hot.emission_operator = BaseMaterial3D.EMISSION_OP_MULTIPLY
			hot.emission = TONGUE
			hot.emission_energy_multiplier = TONGUE_ENERGY * level * level  # 2 乗にすると、50% が目にも半分に見える
			hot.albedo_color = Color.WHITE.lerp(Color(0.45, 0.45, 0.45), level)
			mesh.set_surface_override_material(i, hot)


## 弔い布のほどけ具合。0 = 巻いてある、1 = 無い。巻いた帯（骨 Wrap1〜3）はゆるんで王冠の輪の中へ滑り落ち、胸へ垂れた端（Veil_1）は床まで落ちる。
## クリップは骨の位置と拡大率を持たないので、再生中でも書ける。位置は、頭の骨から見た元の位置に足す。
static func unwrap(body: Node, share: float) -> void:
	var skeleton := body.find_child("Skeleton3D", true, false) as Skeleton3D
	var slide: PackedFloat32Array = [0.0, 0.40, 0.29, 0.15]
	for i: int in 4:
		var loose: float = clampf(share * 2.6 - 0.35 * maxf(0.0, 3 - i), 0.0, 1.0)  # 下の帯から先にゆるむ
		var wide: float = 1.0 + 0.62 * smoothstep(0.0, 0.7, loose)
		var flat: float = 1.0 - 0.45 * loose
		if i == 0:  # 下に張った布は、ほどけ始めたら消す
			wide = 1.0 if share <= 0.0 else 0.01
			flat = wide
		var down: float = slide[i] * loose * loose + 0.55 * smoothstep(0.75, 1.0, share) * signf(i)
		_drop(skeleton, "Wrap%d" % i, down, Vector3(wide, flat, wide))
	_drop(skeleton, "Veil_1", 2.6 * pow(clampf((share - 0.2) / 0.8, 0.0, 1.0), 2.0), Vector3.ONE)
	(body.find_child("Shroud", true, false) as Node3D).visible = share < 1.0
	(body.find_child("Bare", true, false) as Node3D).visible = share > 0.0


static func _drop(skeleton: Skeleton3D, bone_name: String, down: float, size: Vector3) -> void:
	var bone: int = skeleton.find_bone(bone_name)
	skeleton.set_bone_pose_scale(bone, size)
	skeleton.set_bone_pose_position(bone, skeleton.get_bone_rest(bone).origin + Vector3(0.0, -down, 0.0))


func _put(body: Node3D, at: Vector3, yaw: float) -> Node3D:
	_p.add_child(body)
	body.position = at
	body.rotation_degrees.y = 180.0 + yaw
	_extra.append(body)
	return body


func _king(number: int, at: Vector3 = Vector3.ZERO, yaw: float = 0.0) -> Node3D:
	var body: Node3D = _put((load("res://assets/characters/oldren/oldren.glb") as PackedScene).instantiate(), at, yaw)
	_at(body, "idle", 0.0)
	phase(body, number)
	return body


## 下見の動きの入った glb。無ければ null。
func _trial(clip: String, number: int, at: Vector3 = Vector3.ZERO, yaw: float = 0.0) -> Node3D:
	var path: String = ProjectSettings.globalize_path(TRY_FILE)
	if not FileAccess.file_exists(path):
		push_warning("下見の glb が無い: " + path)
		return null
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	if doc.append_from_file(path, state) != OK:
		return null
	var body: Node3D = _put(doc.generate_scene(state) as Node3D, at, yaw)
	_at(body, clip, 0.0)
	phase(body, number)
	var real: Node = (load("res://assets/characters/oldren/oldren.glb") as PackedScene).instantiate()  # 実行中に読んだ glb には画像が付かないので、素材を借りる
	for part: String in ["Body", "Shroud", "Bare"]:
		var from := (real.find_child(part, true, false) as MeshInstance3D).mesh
		for i: int in from.get_surface_count():
			(body.find_child(part, true, false) as MeshInstance3D).set_surface_override_material(i, from.surface_get_material(i))
	real.free()
	return body


func _seated(at: Vector3 = Vector3.ZERO, yaw: float = 0.0) -> Node3D:
	var body: Node3D = _king(1, at, yaw)
	if (body.find_child("AnimationPlayer", true, false) as AnimationPlayer).has_animation("intro"):
		_at(body, "intro", 0.0)
		return body
	_extra.erase(body)
	body.free()
	return _trial("try_sit", 1, at, yaw)


func _stand(id: String, at: Vector3, yaw: float = 0.0) -> Node3D:
	var body: Node3D = _put((load("res://assets/characters/%s/%s.glb" % [id, id]) as PackedScene).instantiate(), at, yaw)
	_at(body, "idle", 0.0)
	return body


func _at(body: Node3D, clip: String, time: float) -> void:
	var player := body.find_child("AnimationPlayer", true, false) as AnimationPlayer
	player.play(clip)
	player.seek(time, true)
	player.pause()


func _bone(body: Node3D, bone: StringName, offset: Vector3 = Vector3.ZERO) -> Vector3:
	var skeleton := body.find_child("Skeleton3D", true, false) as Skeleton3D
	return skeleton.global_transform * (skeleton.get_bone_global_pose(skeleton.find_bone(bone)).orthonormalized() * offset)


func _clear() -> void:
	for body: Node3D in _extra:
		body.queue_free()
	_extra.clear()
	await _p.get_tree().process_frame


## 区域 D（大鐘楼の屋内）の光（art.md 4 章）: 月 1.4・補助 0.25・環境光 0.42、霧 15 → 60 m。
func _tower(on: bool) -> void:
	var env: Environment = _p.environment
	_p.suns[0].light_energy = 1.4 if on else 1.7
	_p.suns[0].light_color = Color("#DFE4E6") if on else Color(1.0, 0.95, 0.86)
	_p.suns[1].light_energy = 0.25 if on else 1.1
	_p.suns[1].light_color = Color("#A3AFB8") if on else Color(0.55, 0.80, 0.95)
	env.ambient_light_color = Color("#8E979F")
	env.ambient_light_energy = 0.42 if on else 0.55
	env.background_color = Color("#1D252D")
	env.fog_mode = Environment.FOG_MODE_DEPTH
	env.fog_light_color = Color("#1D252D")
	env.fog_depth_begin = 15.0
	env.fog_depth_end = 60.0
	env.fog_depth_curve = 1.1
	env.fog_density = 0.95
	env.fog_enabled = on
	env.glow_enabled = true
	env.glow_intensity = 0.35
	env.glow_hdr_threshold = 1.0
	var stone := StandardMaterial3D.new()
	stone.albedo_color = Color("#5F6468")
	stone.roughness = 0.85
	_p.floor_mesh.material_override = stone


## 屋内なので、月は窓の分しか入らない。体は環境光と補助光で見える、いちばん暗い側の見え方。
func _shade() -> void:
	_tower(true)
	_p.suns[0].light_energy = 0.35


func _crop(size: Vector2i) -> Image:
	await RenderingServer.frame_post_draw
	await RenderingServer.frame_post_draw
	var img: Image = _p.get_viewport().get_texture().get_image()
	img.convert(Image.FORMAT_RGB8)
	return img.get_region(Rect2i((img.get_size() - size) / 2, size))


func _looks() -> void:
	_tower(true)
	var shots: Array[Image] = []
	for number: int in [1, 2]:
		_king(number)
		for azimuth: float in [0.0, 40.0, 90.0, 145.0, 180.0, 270.0]:
			_p.look(azimuth, 0.3, 7.4, Vector3(0, 1.45, 0))
			shots.append(await _p.shot(Vector2i(440, 600)))
		await _clear()
	_p.save(shots, 6, "godot_oldren_looks.png")


func _glow() -> void:
	_shade()
	var shots: Array[Image] = []
	var body: Node3D = _king(2)
	for level: float in [0.0, 0.5, 1.0]:
		light_up(body, level)
		_p.look(-12.0, 0.0, 2.6, Vector3(0, 2.05, 0))
		shots.append(await _p.shot(Vector2i(480, 560)))
	_p.look(20.0, 0.1, 7.4, Vector3(0, 1.45, 0))
	shots.append(await _p.shot(Vector2i(480, 560)))
	light_up(body, 0.0)
	for share: float in [0.0, 0.35, 0.7, 1.0]:
		unwrap(body, share)
		_p.look(20.0, 0.1, 6.4, Vector3(0, 1.65, 0))
		shots.append(await _p.shot(Vector2i(480, 560)))
	_p.save(shots, 4, "godot_oldren_glow.png")


func _close() -> void:
	_tower(true)
	var shots: Array[Image] = []
	var body: Node3D = _king(1)
	for spot: Array in [[Vector3(0, 2.50, 0), 8.0, 0.0, 2.6, 1], [Vector3(0, 2.50, 0), 8.0, 0.0, 2.6, 2], [Vector3(0, 2.05, 0), 0.0, 0.0, 2.4, 2], [&"WeaponR", 25.0, 0.5, 1.8, 1], [&"WeaponL", 30.0, 0.35, 1.8, 1], [Vector3(0, 2.05, 0), 165.0, 0.7, 4.0, 1]]:
		phase(body, spot[4])
		_p.look(spot[1], spot[2], spot[3], _bone(body, spot[0]) if spot[0] is StringName else spot[0])
		shots.append(await _p.shot(Vector2i(560, 560)))
	await _clear()
	body = _trial("try_brace", 1)
	if body != null:
		for spot: Array in [[&"WeaponR", -70.0, 0.25, 2.4], [Vector3(0, 0.95, 0), 40.0, 0.4, 6.0]]:
			_p.look(spot[1], spot[2], spot[3], _bone(body, spot[0]) if spot[0] is StringName else spot[0])
			shots.append(await _p.shot(Vector2i(560, 560)))
	_p.save(shots, 4, "godot_oldren_close.png")


func _wait() -> void:
	_tower(true)
	var shots: Array[Image] = []
	var body: Node3D = _king(1)
	for azimuth: float in [30.0, 90.0]:
		for i: int in 8:
			_at(body, "idle", 2.8 * i / 8.0)
			_p.look(azimuth, 0.1, 5.4, Vector3(0, 1.95, 0))
			shots.append(await _p.shot(Vector2i(340, 420)))
	_p.save(shots, 8, "godot_oldren_wait.png")


func _cast() -> void:
	_stand("bell_breaker", Vector3(5.2, 0, 0))
	_stand("garum", Vector3(2.3, 0, 0))
	_king(1, Vector3(-0.4, 0, 0))
	_stand("izel", Vector3(-2.7, 0, 0))
	var hero: Node3D = _stand("player", Vector3(-4.3, 0, 0))
	_p.hold(hero, &"WeaponR", "res://assets/characters/weapons/royal_sword.glb")
	_p.hold(hero, &"WeaponL", "res://assets/characters/weapons/keeper_shield.glb")
	var target := Vector3(0.4, 1.75, 0)
	var shots: Array[Image] = []
	_shade()
	_p.look(0.0, 0.4, 14.5, target)
	shots.append(await _p.shot(Vector2i(1500, 620)))
	_tower(false)
	for azimuth: float in [0.0, 180.0]:
		_p.look(azimuth, 0.4, 14.5, target)
		shots.append(await _p.shot(Vector2i(1500, 620)))
	var flat := StandardMaterial3D.new()
	flat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	flat.albedo_color = Color.BLACK
	for body: Node3D in _extra:
		for node: Node in body.find_children("*", "MeshInstance3D", true, false):
			for i: int in (node as MeshInstance3D).mesh.get_surface_count():
				(node as MeshInstance3D).set_surface_override_material(i, flat)
	_p.floor_mesh.visible = false
	_p.environment.background_color = Color(0.7, 0.7, 0.7)
	_p.look(0.0, 0.4, 14.5, target)
	shots.append(await _p.shot(Vector2i(1500, 620)))
	_p.floor_mesh.visible = true
	_p.save(shots, 2, "godot_oldren_cast.png")


## 主人公の後ろのカメラと同じ視野 60 度で、距離ごとに見る。縮めずに切り出す。
func _hall() -> void:
	_shade()
	_p.set_fov(60.0)
	var shots: Array[Image] = []
	for row: String in ["first", "second", "garum"]:
		if row == "garum":
			_stand("garum", Vector3.ZERO)
		else:
			_king(1 if row == "first" else 2)
		for distance: float in [8.0, 14.0, 25.0]:
			_p.look(0.0, 0.5, distance, Vector3(0, 1.6, 0))
			shots.append(await _crop(Vector2i(520, 460)))
		await _clear()
	_p.set_fov(32.0)
	_p.save(shots, 3, "godot_oldren_hall.png")


## 登場の始まり（story.md 9.1）: 大鐘の真下で、背を向けて座っている。霧の入口 (0, −45) から 16 m。
func _sit() -> void:
	if _seated(Vector3.ZERO, 180.0) == null:
		return
	_shade()
	var shots: Array[Image] = []
	_p.set_fov(60.0)
	for distance: float in [16.0, 8.0]:
		_p.look(0.0, 0.7, distance, Vector3(0, 1.1, 0))
		shots.append(await _crop(Vector2i(640, 520)))
	_p.set_fov(32.0)
	_p.look(28.0, 0.8, 6.4, Vector3(-0.1, 0.85, 0))
	shots.append(await _p.shot(Vector2i(640, 520)))
	_p.save(shots, 3, "godot_oldren_sit.png")


## 2 本の剣を立てて並べる。沈王の剣は、下見の座った姿で床に刺さっている物を使う。
func _sword() -> void:
	_tower(true)
	var body: Node3D = _seated()
	if body == null:
		return
	var hilt: Vector3 = _bone(body, &"WeaponR")
	var small: Node3D = (load("res://assets/characters/weapons/royal_sword.glb") as PackedScene).instantiate()
	_p.add_child(small)
	_extra.append(small)
	small.position = Vector3(hilt.x + 0.55, 1.05, hilt.z - 0.1)
	small.rotation_degrees = Vector3(180, 90, 0)
	var shots: Array[Image] = []
	for spot: Array in [[Vector3(hilt.x + 0.25, 1.15, hilt.z), 5.4], [Vector3(hilt.x + 0.20, 1.65, hilt.z), 2.4]]:
		_p.look(-6.0, 0.0, spot[1], spot[0])
		shots.append(await _p.shot(Vector2i(640, 720)))
	_p.save(shots, 2, "godot_oldren_sword.png")
