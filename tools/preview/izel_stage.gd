extends RefCounted
## character_preview.gd の --mode=izel。塩の聖女イゼルを撮る。
##   godot_izel_looks.png   刃を出した姿（上）としまった姿（下）を 6 方向から
##   godot_izel_blades.png  刃 0・50・100%（列）。前、斜め、右手、左手（行）
##   godot_izel_close.png   顔の布、冠（前・後ろ）、左の肩、裾の塩、引き裾、帯
##   godot_izel_wait.png    待機のコマ並び（斜め前と横）
##   godot_izel_cast.png    民・兵・槍兵・主人公・ガルムとの並び。暗い所、明るい前と後ろ、白黒の輪郭
##   godot_izel_dark.png    聖堂の暗さの 8・14・25 m（1920x1080 の真ん中を縮めずに切り出す）。行 = イゼル、槍兵、塩の像の代わり
##   godot_izel_kneel.png   登場の始まりの姿 (intro の 0 秒)。上から細い青い光。霧の入口 11 m と 8 m、近くの斜め後ろ
##   godot_izel_walk.png・godot_izel_run.png   歩きと走りのコマ並び（後ろ寄りの斜めと横）
## --clips=looks,blades,close,wait,cast,dark,kneel,walk で選ぶ。--resolution 1920x1080 で動かす。
## 技・崩れ・登場・撃破は --mode=moves（boss_moves.gd）、致命は --mode=duel --distance=1.6,0.9。

const Preview = preload("res://tools/preview/character_preview.gd")
const Lancer = preload("res://tools/preview/lancer_stage.gd")
const ID := "izel"

var _p: Preview
var _extra: Array[Node3D] = []


func run(preview: Preview) -> void:
	_p = preview
	(_p.get_model() as Node3D).visible = false
	for part: String in ["looks", "blades", "close", "wait", "walk", "cast", "dark", "kneel"]:
		if _p.only.is_empty() or _p.only.has(part):
			await call("_" + part)
			await _clear()


## 塩の刃の出ている割合。0 = しまった、1 = 全部（BOS-3 も同じ手順）。
## 太さが先に出て、長さが後から伸びる。0 では面ごと隠す（拡大率 0 の骨を描かない）。
static func grow(body: Node, share: float) -> void:
	var skeleton := body.find_child("Skeleton3D", true, false) as Skeleton3D
	var size := Vector3(minf(1.0, 0.25 + share * 1.5), share, minf(1.0, 0.25 + share * 1.5)).max(Vector3.ONE * 0.01)
	for bone: StringName in [&"BladeR", &"BladeL"]:
		skeleton.set_bone_pose_scale(skeleton.find_bone(bone), size)
	(body.find_child("Blades", true, false) as Node3D).visible = share > 0.0


## クリップのその時刻の、刃の出ている割合。data/moves/izel.json の events の blade（値は "割合,かける秒"）から決める。
static func share_at(clip: String, time: float) -> float:
	var table: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/moves/izel.json"))
	var share := 1.0
	for event: Array in (table["clips"][clip] as Dictionary).get("events", []):
		if event[1] == "blade" and float(event[0]) <= time:
			var goal: PackedFloat64Array = str(event[2]).split_floats(",")
			share = lerpf(share, goal[0], 1.0 if goal[1] <= 0.0 else clampf((time - float(event[0])) / goal[1], 0.0, 1.0))
	return share


func _put(body: Node3D, at: Vector3, yaw: float) -> Node3D:
	_p.add_child(body)
	body.position = at
	body.rotation_degrees.y = 180.0 + yaw
	_extra.append(body)
	return body


func _stand(id: String, look: String, at: Vector3, yaw: float = 0.0, time: float = 0.0) -> Node3D:
	var folder: String = "res://assets/characters/%s/%s" % [id, id]
	var body: Node3D = _put((load(folder + ".glb") as PackedScene).instantiate(), at, yaw)
	_at(body, "idle", time)
	if look != "":
		var table: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(folder + "_clips.json"))
		var wear: Dictionary = table["looks"][look]
		Preview.dress(body, table, str(wear["color"]), PackedStringArray(wear["parts"]))
	if id == "salt_lancer":
		Lancer.light_up(body, 1.0)
	return body


func _saint(at: Vector3 = Vector3.ZERO, yaw: float = 0.0) -> Node3D:
	return _stand(ID, "", at, yaw)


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


## 区域 C の暗さ（art.md 4 章）。値は槍兵の場面と同じ物を使う。
func _night(on: bool) -> void:
	var stage := Lancer.new()
	stage._p = _p
	stage._night(on)
	_p.environment.fog_enabled = on


func _crop(size: Vector2i) -> Image:
	await RenderingServer.frame_post_draw
	await RenderingServer.frame_post_draw
	var img: Image = _p.get_viewport().get_texture().get_image()
	img.convert(Image.FORMAT_RGB8)
	return img.get_region(Rect2i((img.get_size() - size) / 2, size))


func _looks() -> void:
	var shots: Array[Image] = []
	var body: Node3D = _saint()
	for share: float in [1.0, 0.0]:
		grow(body, share)
		for azimuth: float in [0.0, 40.0, 90.0, 145.0, 180.0, 270.0]:
			_p.look(azimuth, 0.4, 6.0, Vector3(0, 1.22, 0))
			shots.append(await _p.shot(Vector2i(420, 560)))
	_p.save(shots, 6, "godot_izel_looks.png")


func _blades() -> void:
	var shots: Array[Image] = []
	var body: Node3D = _saint()
	for row: Array in [[Vector3(0, 1.1, 0), 0.0, 0.3, 5.0], [Vector3(0, 1.1, 0), 60.0, 0.3, 5.0], [&"WeaponR", -60.0, 0.15, 1.15], [&"WeaponL", 60.0, 0.15, 1.15]]:
		for share: float in [0.0, 0.5, 1.0]:
			grow(body, share)
			_p.look(row[1], row[2], row[3], _bone(body, row[0]) if row[0] is StringName else row[0])
			shots.append(await _p.shot(Vector2i(480, 480)))
	_p.save(shots, 3, "godot_izel_blades.png")


func _close() -> void:
	var shots: Array[Image] = []
	var body: Node3D = _saint()
	for spot: Array in [[Vector3(0, 1.88, 0), 8.0, 0.0, 1.7], [Vector3(0, 1.98, 0), -35.0, 0.1, 2.2], [Vector3(0, 1.95, 0), 165.0, 0.4, 2.4], [Vector3(-0.1, 1.60, 0), 65.0, 0.2, 2.0],
			[Vector3(0, 0.62, 0), 95.0, 0.3, 2.8], [Vector3(0, 0.25, 0.5), 150.0, 0.8, 3.0], [Vector3(0, 0.95, 0), 0.0, 0.1, 2.6], [Vector3(0, 1.45, 0), 200.0, 0.4, 2.8]]:
		_p.look(spot[1], spot[2], spot[3], spot[0])
		shots.append(await _p.shot(Vector2i(560, 560)))
	_p.save(shots, 4, "godot_izel_close.png")


func _wait() -> void:
	var shots: Array[Image] = []
	var body: Node3D = _saint()
	for azimuth: float in [30.0, 90.0]:
		for i: int in 8:
			_at(body, "idle", 2.8 * i / 8.0)
			_p.look(azimuth, 0.2, 4.4, Vector3(0, 1.45, 0))
			shots.append(await _p.shot(Vector2i(320, 420)))
	_p.save(shots, 8, "godot_izel_wait.png")


func _walk() -> void:
	var body: Node3D = _saint()
	for clip: Array in [["walk_f", 1.1], ["run_f", 0.75]]:
		var shots: Array[Image] = []
		for azimuth: float in [130.0, 90.0, 30.0]:
			for i: int in 8:
				_at(body, clip[0], float(clip[1]) * i / 8.0)
				_p.look(azimuth, 0.5, 6.0, Vector3(0, 1.12, 0.2))
				shots.append(await _p.shot(Vector2i(320, 380)))
		_p.save(shots, 8, "godot_izel_%s.png" % str(clip[0]).get_slice("_", 0))


func _cast() -> void:
	_night(true)
	_stand("risen_folk", "fisher", Vector3(4.6, 0, 0))
	_stand("risen_soldier", "gate", Vector3(3.2, 0, 0), 8.0)
	_stand("salt_lancer", "warden", Vector3(1.7, 0, 0))
	_saint(Vector3(-0.2, 0, 0))
	var hero: Node3D = _stand("player", "", Vector3(-1.9, 0, 0))
	_p.hold(hero, &"WeaponR", "res://assets/characters/weapons/keeper_sword.glb")
	_p.hold(hero, &"WeaponL", "res://assets/characters/weapons/keeper_shield.glb")
	_stand("garum", "", Vector3(-4.6, 0, 0))
	var target := Vector3(-0.3, 1.45, 0)
	var shots: Array[Image] = []
	_p.look(0.0, 0.5, 13.0, target)
	shots.append(await _p.shot(Vector2i(1500, 660)))
	_night(false)
	for azimuth: float in [0.0, 180.0]:
		_p.look(azimuth, 0.5, 13.0, target)
		shots.append(await _p.shot(Vector2i(1500, 660)))
	var flat := StandardMaterial3D.new()
	flat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	flat.albedo_color = Color.BLACK
	for body: Node3D in _extra:
		for node: Node in body.find_children("*", "MeshInstance3D", true, false):
			for i: int in (node as MeshInstance3D).mesh.get_surface_count():
				(node as MeshInstance3D).set_surface_override_material(i, flat)
	_p.floor_mesh.visible = false
	var back: Color = _p.environment.background_color
	_p.environment.background_color = Color(0.7, 0.7, 0.7)
	_p.look(0.0, 0.5, 13.0, target)
	shots.append(await _p.shot(Vector2i(1500, 660)))
	_p.floor_mesh.visible = true
	_p.environment.background_color = back
	_p.save(shots, 1, "godot_izel_cast.png")


## 主人公の後ろのカメラと同じ視野 60 度で、距離ごとに見る。縮めずに切り出す。
func _dark() -> void:
	_night(true)
	_p.set_fov(60.0)
	var shots: Array[Image] = []
	for row: String in ["izel", "lancer", "statue"]:
		if row == "izel":
			_saint()
		elif row == "lancer":
			_stand("salt_lancer", "warden", Vector3.ZERO)
		else:
			_statue()
		for distance: float in [8.0, 14.0, 25.0]:
			_p.look(0.0, 0.7, distance, Vector3(0, 1.3, 0))
			shots.append(await _crop(Vector2i(480, 420)))
		await _clear()
	_p.set_fov(32.0)
	_p.save(shots, 3, "godot_izel_dark.png")


func _statue() -> void:
	var stage := Lancer.new()
	stage._p = _p
	stage._statue(Vector3.ZERO)
	_extra.append_array(stage._extra)


## 登場の始まり（story.md 9.1）: 主人公に背を向けてひざまずく。上から細い青い光。霧の入口から 11 m。
func _kneel() -> void:
	var body: Node3D = _saint()
	grow(body, 0.0)
	_at(body, "intro", 0.0)
	_night(true)
	_p.set_fov(60.0)
	var shots: Array[Image] = []
	var lamp := SpotLight3D.new()  # 仮の光。色は art.md 4 章の区域 C の補いの光。強さと幅は、部屋を作る担当（WLD）が決める
	lamp.light_color = Color("#A9BCC2")
	lamp.light_energy = 3.0
	lamp.spot_range = 9.5
	lamp.spot_angle = 11.0
	lamp.spot_attenuation = 0.6
	lamp.position = Vector3(0, 8.6, 0)
	lamp.rotation_degrees.x = -90.0
	_p.add_child(lamp)
	for lit: bool in [false, true]:
		lamp.visible = lit
		for distance: float in [11.0, 8.0]:
			_p.look(0.0, 0.9, distance, Vector3(0, 1.1, 0))
			shots.append(await _crop(Vector2i(560, 480)))
		_p.set_fov(32.0)
		_p.look(25.0, 0.7, 5.6, Vector3(0, 0.75, 0))
		shots.append(await _p.shot(Vector2i(560, 480)))
		_p.set_fov(60.0)
	lamp.queue_free()
	_p.set_fov(32.0)
	_p.save(shots, 3, "godot_izel_kneel.png")
