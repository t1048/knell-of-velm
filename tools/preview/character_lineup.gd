extends RefCounted
## character_preview.gd の --mode=lineup。looks のあるキャラクターが、群れでも遠目でも見分けられるかを撮る。
##   godot_<ID>_colors.png    行 = 色、列 = 姿 (前と後ろ)
##   godot_<ID>_group.png     色と部品を混ぜた 6 体と、右端に主人公。明るい所と暗い所
##   godot_<ID>_far.png       同じ並びの遠目 (左 12 m、右 20 m)。上 = 暗い所、下 = 白黒の輪郭
## --mode=cast は、いろいろな相手と並べる (cast の説明)。
## 遠目の画像は縮小せずに真ん中だけを切り出す (1280x720 の画面で見える大きさのまま)。

const Preview = preload("res://tools/preview/character_preview.gd")
const TURNS: Array[float] = [15.0, -30.0, 40.0, -10.0, 70.0, -60.0]
const FAR_FOV: float = 45.0
const FAR_CROP: Vector2i = Vector2i(720, 220)

var _p: Preview


func run(preview: Preview) -> void:
	_p = preview
	_p.pose((_p.info["clips"] as Dictionary).keys()[0], 0.0)
	await _colors()
	var row: Array[Node3D] = _make_row()
	var shots: Array[Image] = []
	_p.look(0.0, 0.5, 9.0, Vector3(0, 0.9, 0))
	shots.append(await _wide())
	_go_dark()
	shots.append(await _wide())
	_p.save(shots, 1, "godot_%s_group.png" % _p.character)
	shots = await _far()
	_blacken(row)
	shots.append_array(await _far())
	_p.save(shots, 2, "godot_%s_far.png" % _p.character)


func _colors() -> void:
	var looks: Dictionary = _p.info["looks"]
	var model: Node = _p.get_model()
	var shots: Array[Image] = []
	for color: String in _p.info["colors"]:
		for look_name: String in looks:
			Preview.dress(model, _p.info, color, PackedStringArray(looks[look_name]["parts"]))
			for azimuth: float in [30.0, 205.0]:
				_p.look(azimuth, 0.35, 3.6, Vector3(0, 0.80, 0))
				shots.append(await _p.shot(Preview.CELL))
	_p.save(shots, looks.size() * 2, "godot_%s_colors.png" % _p.character)
	(model as Node3D).visible = false


func _make_row() -> Array[Node3D]:
	var hero: Node3D = _stand("player", Vector3(-3.3, 0, 0), 180.0, 0.0)
	_p.hold(hero, &"WeaponR", "res://assets/characters/weapons/keeper_sword.glb")
	_p.hold(hero, &"WeaponL", "res://assets/characters/weapons/keeper_shield.glb")
	var row: Array[Node3D] = [hero]
	var looks: Array = (_p.info["looks"] as Dictionary).values()
	var colors: Array = _p.info["colors"]
	for i: int in TURNS.size():
		var body: Node3D = _stand(_p.character, Vector3(-2.1 + 1.1 * i, 0, 0.5 * (i % 2)), 180.0 + TURNS[i], 0.45 * i)
		@warning_ignore("integer_division")
		var color: String = colors[(i + i / looks.size()) % colors.size()]
		Preview.dress(body, _p.info, color, PackedStringArray(looks[i % looks.size()]["parts"]))
		row.append(body)
	return row


## 待機 (か clip) の time 秒の姿勢で止めた 1 体。
func _stand(id: String, at: Vector3, yaw: float, time: float, clip: String = "idle") -> Node3D:
	var body: Node3D = (load("res://assets/characters/%s/%s.glb" % [id, id]) as PackedScene).instantiate()
	_p.add_child(body)
	body.position = at
	body.rotation_degrees.y = yaw
	var player := body.find_child("AnimationPlayer", true, false) as AnimationPlayer
	player.play(clip)
	player.seek(time, true)
	player.pause()
	return body


func _wide() -> Image:
	return await _p.shot(Vector2i(1280, 720))


func _far(azimuth: float = 0.0) -> Array[Image]:
	var shots: Array[Image] = []
	_p.set_fov(FAR_FOV)
	for distance: float in [12.0, 20.0]:
		_p.look(azimuth, 1.2, distance, Vector3(0, 0.9, 0))
		var img: Image = await _wide()
		shots.append(img.get_region(Rect2i((img.get_size() - FAR_CROP) / 2, FAR_CROP)))
	return shots


## 沈み街や墓所のような暗さ: 弱い青い光だけにする。
func _go_dark() -> void:
	_p.environment.background_color = Color(0.020, 0.034, 0.042)
	_p.environment.ambient_light_energy = 0.16
	_p.environment.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED
	_p.environment.fog_light_color = Color(0.030, 0.050, 0.060)
	_p.suns[0].light_energy = 0.10
	_p.suns[1].light_energy = 0.45
	_p.suns[1].rotation_degrees = Vector3(-30, 20, 0)


## 輪郭だけにする。床も消す。
func _blacken(row: Array[Node3D]) -> void:
	var flat := StandardMaterial3D.new()
	flat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	flat.albedo_color = Color.BLACK
	for body: Node3D in row:
		for node: Node in body.find_children("*", "MeshInstance3D", true, false):
			(node as MeshInstance3D).material_override = flat
	_p.floor_mesh.visible = false
	_p.environment.background_color = Color(0.7, 0.7, 0.7)
	_p.environment.fog_enabled = false


## --mode=herd。6 体が、始まりと速さ (0.9〜1.1 倍) をずらして同じクリップを再生しているときの、いくつかの瞬間。
##   godot_<ID>_herd.png   歩き 3 コマ、待機、伏せ、起き上がりの途中
func herd(preview: Preview) -> void:
	_p = preview
	(_p.get_model() as Node3D).visible = false
	var row: Array[Node3D] = _make_row()
	row.pop_front().queue_free()
	var shots: Array[Image] = []
	for moment: Array in [["walk_f", 5.0], ["walk_f", 5.3], ["walk_f", 5.6], ["idle", 5.0], ["dormant", 5.0], ["wake", 0.35]]:
		for i: int in row.size():
			var player := row[i].find_child("AnimationPlayer", true, false) as AnimationPlayer
			var length: float = player.get_animation(str(moment[0])).length
			var time: float = float(moment[1]) * (0.9 + 0.2 * fmod(i * 0.618, 1.0)) + length * fmod(i * 0.37, 1.0)
			player.play(str(moment[0]))
			player.seek(minf(float(moment[1]) + 0.09 * i, length) if moment[0] == "wake" else fmod(time, length), true)
			player.pause()
		_p.look(8.0, 1.0, 7.6, Vector3(0.6, 0.85, 0))
		shots.append(await _p.shot(Vector2i(900, 506)))
	_p.save(shots, 2, "godot_%s_herd.png" % _p.character)


## --mode=cast。主人公・兵 (番兵の待機と構え、近衛)・民 2 体・ガルムを 1 列に並べる。
##   godot_cast.png       明るい所の前と後ろ、暗い所の前
##   godot_cast_far.png   遠目 (左 12 m、右 20 m)。上から: 暗い所の前、白黒の輪郭の前、後ろ
func cast(preview: Preview) -> void:
	_p = preview
	(_p.get_model() as Node3D).visible = false
	var hero: Node3D = _stand("player", Vector3(3.0, 0, 0), 180.0, 0.0)
	_p.hold(hero, &"WeaponR", "res://assets/characters/weapons/keeper_sword.glb")
	_p.hold(hero, &"WeaponL", "res://assets/characters/weapons/keeper_shield.glb")
	var row: Array[Node3D] = [hero]
	for one: Array in [["risen_soldier", "gate", 1.85, 5.0, "idle"], ["risen_soldier", "gate", 0.75, -4.0, "guard_idle"], ["risen_soldier", "guard", -0.35, 8.0, "idle"],
			["risen_folk", "fisher", -1.35, -12.0, "idle"], ["risen_folk", "towns", -2.25, 14.0, "idle"]]:
		var body: Node3D = _stand(one[0], Vector3(one[2], 0, 0), 180.0 + float(one[3]), 0.3, one[4])
		var table: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://assets/characters/%s/%s_clips.json" % [one[0], one[0]]))
		var wear: Dictionary = table["looks"][one[1]]
		Preview.dress(body, table, str(wear["color"]), PackedStringArray(wear["parts"]))
		row.append(body)
	row.append(_stand("garum", Vector3(-3.9, 0, 0.6), 180.0, 0.0))
	var near: Array[Image] = []
	var far: Array[Image] = []
	for back: bool in [false, true]:
		_p.look(180.0 if back else 0.0, 0.6, 10.5, Vector3(-0.3, 1.15, 0))
		near.append(await _wide())
	_go_dark()
	_p.look(0.0, 0.6, 10.5, Vector3(-0.3, 1.15, 0))
	near.append(await _wide())
	far.append_array(await _far())
	_blacken(row)
	far.append_array(await _far())
	far.append_array(await _far(180.0))
	_p.save(near, 1, "godot_cast.png")
	_p.save(far, 2, "godot_cast_far.png")
