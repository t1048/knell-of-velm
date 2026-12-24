extends RefCounted
## character_preview.gd の --mode=npc。話せる 3 人 (エダ・トルク・巡礼) を撮る。
##   godot_npc_pack.png     巡礼の荷 4 段階 (全部・2 つ・1 つ・なし)。上 = 前、下 = 後ろ
##   godot_npc_close.png    手もと・顔のあたり・腰の拡大
##   godot_npc_cast.png     主人公・民・エダ・トルク・巡礼の並び。明るい所の前と後ろ、暗い所、灯鐘のそば
##   godot_npc_far.png      遠目 (左 12 m、右 20 m)。上 = 暗い所、下 = 白黒の輪郭
##   godot_npc_living.png   生きている 2 人と巡礼を、暗い所と灯鐘のそばで近くから
##   godot_npc_<ID>_<クリップ>.png  全部のクリップのコマ並び (acts)。上 2 段 = 斜め前、下 2 段 = 横 (rest は斜め後ろ)
##   godot_npc_hands.png    エダの手と網、トルクの槌が金床に当たる前後の拡大 (hands)
##   godot_npc_rest.png     巡礼が眠る所を、story.md 9.4 の秒で (rest)。段と柱は仮の箱
##   godot_npc_loads.png    巡礼の荷 4 段階 × クリップ (loads)
## 1 回の起動で全部撮る (約 45 秒)。--clips=pack,close,cast,living,acts,hands,rest,loads で選ぶ。
## --clips=film は、3 人の待機 (仕事) → 話す → 待機と、眠る所を続けて再生する (約 18 秒。--write-movie と一緒に使う)。

const Preview = preload("res://tools/preview/character_preview.gd")
const FAR_CROP: Vector2i = Vector2i(720, 220)
const FLAME := Color("#FFB765")

var _p: Preview
var _lamp: Node3D


func run(preview: Preview) -> void:
	_p = preview
	(_p.get_model() as Node3D).visible = false
	if _wants("pack"):
		await _pack()
	if _wants("close"):
		await _close()
	if _wants("acts"):
		await _acts()
	if _wants("hands"):
		await _hands()
	if _wants("rest"):
		await _rest()
	if _wants("loads"):
		await _loads()
	if _p.only.has("film"):
		await _film()
	if _wants("cast"):
		await _cast()
	if _wants("living"):
		await _living()


func _wants(part: String) -> bool:
	return _p.only.is_empty() or _p.only.has(part)


## clip の time 秒で止めた 1 体。clip を書かなければ待機 (トルクは work)。look は <ID>_clips.json の姿の名前。
func _stand(id: String, look: String, at: Vector3, yaw: float = 0.0, time: float = 0.0, clip: String = "") -> Node3D:
	var folder: String = "res://assets/characters/%s/%s" % [id, id]
	var body: Node3D = (load(folder + ".glb") as PackedScene).instantiate()
	_p.add_child(body)
	body.position = at
	body.rotation_degrees.y = 180.0 + yaw
	if look != "":
		var table: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(folder + "_clips.json"))
		var wear: Dictionary = table["looks"][look]
		Preview.dress(body, table, str(wear["color"]), PackedStringArray(wear["parts"]))
	_seek(body, clip if clip != "" else "work" if id == "tolk" else "idle", time)
	return body


func _seek(body: Node3D, clip: String, time: float) -> void:
	var player := body.find_child("AnimationPlayer", true, false) as AnimationPlayer
	player.play(clip)
	player.seek(time, true)
	player.pause()


func _hero(at: Vector3, yaw: float = 0.0) -> Node3D:
	var hero: Node3D = _stand("player", "", at, yaw)
	_p.hold(hero, &"WeaponR", "res://assets/characters/weapons/keeper_sword.glb")
	_p.hold(hero, &"WeaponL", "res://assets/characters/weapons/keeper_shield.glb")
	return hero


func _free(row: Array[Node3D]) -> void:
	for body: Node3D in row:
		body.queue_free()
	row.clear()


func _pack() -> void:
	var row: Array[Node3D] = []
	for i: int in 4:
		row.append(_stand("pilgrim", ["full", "two", "one", "none"][i], Vector3(2.1 - 1.4 * i, 0, 0)))
	var shots: Array[Image] = []
	for azimuth: float in [0.0, 180.0, 90.0]:
		if azimuth == 90.0:
			for i: int in 4:
				row[i].rotation_degrees.y = 180.0 + 125.0
		_p.look(180.0 if azimuth == 180.0 else 0.0, 0.3, 6.0, Vector3(0, 0.95, 0))
		shots.append(await _p.shot(Vector2i(1280, 720)))
	_p.save(shots, 1, "godot_npc_pack.png")
	_free(row)


func _close() -> void:
	var shots: Array[Image] = []
	for one: Array in [
			["eda", "home", 0.0, 12.0, 0.05, 1.9, Vector3(0, 0.72, 0)], ["eda", "home", 1.95, 28.0, 0.45, 1.1, Vector3(0, 0.66, -0.22)], ["eda", "home", 0.0, 0.0, -0.10, 0.9, Vector3(0, 0.98, -0.2)], ["eda", "home", 0.0, 155.0, 0.4, 2.2, Vector3(0, 0.6, 0)],
			["tolk", "forge", 0.0, 20.0, 0.25, 2.9, Vector3(0, 0.95, -0.2)], ["tolk", "forge", 0.0, 25.0, 0.30, 1.5, Vector3(0, 0.90, -0.45)], ["tolk", "forge", 0.0, 12.0, -0.05, 1.3, Vector3(0, 1.35, -0.1)], ["tolk", "forge", 0.0, -110.0, 0.1, 1.4, Vector3(0, 0.80, 0)],
			["pilgrim", "full", 0.0, 18.0, 0.1, 2.4, Vector3(0, 0.80, 0)], ["pilgrim", "full", 0.0, 10.0, 0.0, 1.1, Vector3(0, 1.15, 0)], ["pilgrim", "full", 0.0, 150.0, 0.3, 2.6, Vector3(0, 1.15, 0)], ["pilgrim", "full", 0.0, 35.0, 0.2, 1.4, Vector3(0, 0.28, 0)]]:
		var body: Node3D = _stand(one[0], one[1], Vector3.ZERO, 0.0, one[2])
		_p.look(one[3], one[4], one[5], one[6])
		shots.append(await _p.shot(Vector2i(560, 560)))
		body.queue_free()
	_p.save(shots, 4, "godot_npc_close.png")


## 全部のクリップのコマ並び。布・髪・網・前掛けが、動きの途中で破綻しないかを見る。
func _acts() -> void:
	for one: Array in [["eda", "home", ["idle", "talk"], 2.3, 0.62], ["tolk", "forge", ["work", "talk"], 3.4, 0.85], ["pilgrim", "full", ["idle", "talk"], 3.9, 0.95], ["pilgrim", "none", ["rest"], 3.4, 0.62]]:
		var body: Node3D = _stand(one[0], one[1], Vector3.ZERO)
		var player := body.find_child("AnimationPlayer", true, false) as AnimationPlayer
		var count: int = 0
		for node: Node in body.find_children("*", "MeshInstance3D", true, false):
			for i: int in (node as MeshInstance3D).mesh.get_surface_count():
				count += (node as MeshInstance3D).mesh.surface_get_array_index_len(i) / 3
		print("REPORT npc ", one[0], " bones=", (body.find_child("Skeleton3D", true, false) as Skeleton3D).get_bone_count(), " tris=", count, " clips=", player.get_animation_list())
		for clip: String in one[2]:
			var length: float = player.get_animation(clip).length
			var steps: Node3D = _steps() if clip == "rest" else null
			var shots: Array[Image] = []
			for azimuth: float in [30.0, 150.0 if clip == "rest" else 90.0]:
				for i: int in 12:
					_seek(body, clip, length * i / (11.0 if clip == "rest" else 12.0))
					_p.look(azimuth, 0.3, one[3], Vector3(0, one[4], 0))
					shots.append(await _p.shot(Vector2i(320, 340)))
			_p.save(shots, 6, "godot_npc_%s_%s.png" % [one[0], clip])
			if steps != null:
				steps.queue_free()
		body.queue_free()


## 手と物の拡大。1 段目 = エダ idle、2 段目 = エダ talk (止まる所は 1.75〜2.25 秒)、3・4 段目 = トルクの槌。
func _hands() -> void:
	var shots: Array[Image] = []
	for row: Array in [["eda", "home", "idle", [0.5, 1.0, 2.6, 3.0]], ["eda", "home", "talk", [0.4, 0.85, 2.0, 2.6]], ["tolk", "forge", "work", [0.5, 0.6, 0.7, 0.9]], ["tolk", "forge", "talk", [0.2, 0.3, 0.7, 1.5]]]:
		var body: Node3D = _stand(row[0], row[1], Vector3.ZERO)
		for time: float in row[3]:
			_seek(body, row[2], time)
			if row[0] == "eda":
				_p.look(28.0, 0.35, 1.3, Vector3(0, 0.72, -0.20))
			else:
				_p.look(35.0, 0.10, 1.5, Vector3(0, 0.90, -0.50))
			shots.append(await _p.shot(Vector2i(480, 440)))
		body.queue_free()
	_p.save(shots, 4, "godot_npc_hands.png")


## 眠る所。前から 12 コマと、後ろから 6 コマ (頭が下がり、杖が離れる所)。
func _rest() -> void:
	var steps: Node3D = _steps()
	var body: Node3D = _stand("pilgrim", "none", Vector3.ZERO, 0.0, 0.0, "rest")
	var shots: Array[Image] = []
	for shot: Array in [[12.0, [0.0, 2.1, 4.2, 4.5, 4.8, 5.2, 5.4, 5.5, 5.6, 5.7, 5.8, 6.0]], [-150.0, [4.2, 4.8, 5.4, 5.6, 5.8, 6.0]]]:
		for time: float in shot[1]:
			_seek(body, "rest", time)
			_p.look(shot[0], 0.45, 3.6, Vector3(0.35, 0.62, 0))
			shots.append(await _p.shot(Vector2i(480, 420)))
	_p.save(shots, 6, "godot_npc_rest.png")
	steps.queue_free()
	body.queue_free()


## 荷の 4 段階を並べて、動きの大きい瞬間を前と後ろから。rest は荷なしで使うが、荷があるときの姿も撮っておく。
func _loads() -> void:
	var row: Array[Node3D] = []
	for i: int in 4:
		row.append(_stand("pilgrim", ["full", "two", "one", "none"][i], Vector3(2.1 - 1.4 * i, 0, 0)))
	var shots: Array[Image] = []
	for moment: Array in [["idle", 1.2], ["idle", 2.7], ["talk", 0.85], ["talk", 1.94], ["rest", 4.0]]:
		for body: Node3D in row:
			_seek(body, moment[0], moment[1])
		for azimuth: float in [20.0, 160.0]:
			_p.look(azimuth, 0.3, 6.0, Vector3(0, 0.95, 0))
			shots.append(await _p.shot(Vector2i(960, 440)))
	_p.save(shots, 2, "godot_npc_loads.png")
	_free(row)


## 続けて再生する。切り替えはゲームと同じくなめらかにつなぐ (0.3 秒)。
func _film() -> void:
	var row: Array[Node3D] = [_stand("eda", "home", Vector3(1.35, 0, 0), -10.0), _stand("tolk", "forge", Vector3(0, 0, 0.2)), _stand("pilgrim", "full", Vector3(-1.35, 0, 0), 10.0)]
	_p.look(0.0, 0.35, 5.2, Vector3(0, 0.85, 0))
	for part: Array in [[["idle", "work", "idle"], 4.6], [["talk", "talk", "talk"], 4.4], [["idle", "work", "idle"], 2.5]]:
		for i: int in row.size():
			(row[i].find_child("AnimationPlayer", true, false) as AnimationPlayer).play(part[0][i], 0.3)
		await _p.get_tree().create_timer(part[1]).timeout
	_free(row)
	var steps: Node3D = _steps()
	var body: Node3D = _stand("pilgrim", "none", Vector3.ZERO, 0.0, 0.0, "rest")
	_p.look(12.0, 0.45, 3.6, Vector3(0.35, 0.62, 0))
	(body.find_child("AnimationPlayer", true, false) as AnimationPlayer).play("rest")
	await _p.get_tree().create_timer(6.8).timeout
	steps.queue_free()
	body.queue_free()


## 階段の 1 段 (高さ 0.30 m) と、体の左の柱の代わりの箱。寸法は animation-notes.md 15 章。
func _steps() -> Node3D:
	var root := Node3D.new()
	_p.add_child(root)
	var stone := StandardMaterial3D.new()
	stone.albedo_color = Color(0.20, 0.23, 0.24)
	stone.roughness = 0.95
	for one: Array in [[Vector3(4.0, 0.30, 1.4), Vector3(0, 0.15, 0.53)], [Vector3(0.6, 2.6, 0.6), Vector3(-0.565, 1.6, 0.17)]]:
		var box := MeshInstance3D.new()
		var mesh := BoxMesh.new()
		mesh.size = one[0]
		mesh.material = stone
		box.mesh = mesh
		box.position = one[1]
		root.add_child(box)
	return root


func _row() -> Array[Node3D]:
	return [_stand("risen_folk", "towns", Vector3(3.5, 0, 0), 8.0, 0.4), _hero(Vector3(2.3, 0, 0)), _stand("eda", "home", Vector3(1.0, 0, 0.1), -6.0), _stand("tolk", "forge", Vector3(-0.6, 0, 0.35), 6.0),
			_stand("pilgrim", "full", Vector3(-2.0, 0, 0), 4.0), _stand("pilgrim", "none", Vector3(-3.1, 0, 0), 10.0), _stand("risen_folk", "fisher", Vector3(-4.1, 0, 0), -10.0, 1.1)]


func _cast() -> void:
	var row: Array[Node3D] = _row()
	var near: Array[Image] = []
	for azimuth: float in [0.0, 180.0]:
		_p.look(azimuth, 0.5, 9.0, Vector3(-0.3, 0.95, 0))
		near.append(await _p.shot(Vector2i(1280, 720)))
	_dark()
	_p.look(0.0, 0.5, 9.0, Vector3(-0.3, 0.95, 0))
	near.append(await _p.shot(Vector2i(1280, 720)))
	var far: Array[Image] = await _far()
	_light_bell(Vector3(0.2, 0, -1.9))
	_p.look(0.0, 1.1, 9.4, Vector3(-0.3, 0.95, 0))
	near.append(await _p.shot(Vector2i(1280, 720)))
	_lamp.queue_free()
	_p.save(near, 1, "godot_npc_cast.png")
	var flat := StandardMaterial3D.new()
	flat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	flat.albedo_color = Color.BLACK
	for body: Node3D in row:
		for node: Node in body.find_children("*", "MeshInstance3D", true, false):
			(node as MeshInstance3D).material_override = flat
	_p.floor_mesh.visible = false
	_p.environment.background_color = Color(0.7, 0.7, 0.7)
	_p.environment.fog_enabled = false
	far.append_array(await _far())
	_p.save(far, 2, "godot_npc_far.png")
	_p.floor_mesh.visible = true
	_p.environment.fog_enabled = true
	_p.set_fov(32.0)
	_free(row)


func _far() -> Array[Image]:
	var shots: Array[Image] = []
	_p.set_fov(45.0)
	for distance: float in [12.0, 20.0]:
		_p.look(0.0, 1.2, distance, Vector3(0, 0.9, 0))
		var img: Image = await _p.shot(Vector2i(1280, 720))
		shots.append(img.get_region(Rect2i((img.get_size() - FAR_CROP) / 2, FAR_CROP)))
	_p.set_fov(32.0)
	return shots


## 生きている 2 人と巡礼を近くから。暗い所 → 灯鐘のそば。
func _living() -> void:
	_dark()
	var row: Array[Node3D] = [_stand("eda", "home", Vector3(1.25, 0, 0), -12.0), _stand("tolk", "talk", Vector3(0.05, 0, 0.2)), _stand("pilgrim", "none", Vector3(-0.95, 0, 0), 12.0), _stand("risen_folk", "towns", Vector3(-1.95, 0, 0), 16.0, 0.4)]
	var shots: Array[Image] = []
	_p.look(0.0, 0.35, 4.6, Vector3(-0.3, 0.80, 0))
	shots.append(await _p.shot(Vector2i(1280, 720)))
	_light_bell(Vector3(-0.35, 0, -2.6))
	_lamp.get_child(0).visible = false              # 鐘そのものは画面をふさぐので、火の光だけを残す
	shots.append(await _p.shot(Vector2i(1280, 720)))
	_p.look(0.0, 0.1, 2.3, Vector3(-0.45, 1.0, 0))
	shots.append(await _p.shot(Vector2i(1280, 720)))
	_p.look(-15.0, 0.15, 2.3, Vector3(-1.0, 0.45, 0))
	shots.append(await _p.shot(Vector2i(1280, 720)))
	_p.save(shots, 2, "godot_npc_living.png")
	_lamp.queue_free()
	_free(row)


## 沈み街や墓所のような暗さ。
func _dark() -> void:
	_p.environment.background_color = Color(0.020, 0.034, 0.042)
	_p.environment.ambient_light_energy = 0.16
	_p.environment.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED
	_p.environment.fog_light_color = Color(0.030, 0.050, 0.060)
	_p.suns[0].light_energy = 0.10
	_p.suns[1].light_energy = 0.45
	_p.suns[1].rotation_degrees = Vector3(-30, 20, 0)


## 灯鐘の部品と、その火の色の光 (art.md 3 章。鐘の裾から下へこぼれる円い光)。
func _light_bell(at: Vector3) -> void:
	_lamp = Node3D.new()
	_p.add_child(_lamp)
	_lamp.position = at
	_lamp.add_child((load("res://assets/world/common/rest_bell.glb") as PackedScene).instantiate())
	var flame := OmniLight3D.new()
	flame.light_color = FLAME
	flame.light_energy = 3.0
	flame.omni_range = 8.0
	flame.position = Vector3(0, 1.7, 0.2)
	_lamp.add_child(flame)
