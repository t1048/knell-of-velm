extends RefCounted
## character_preview.gd の --mode=arms。主人公の武器を、直剣と並べて撮る (--character=risen_folk --arm=cleaver)。
##   godot_<武器>_pair.png     直剣と並べた待機 (前・横・後ろ)、武器だけの並び、握りの拡大
##   godot_<武器>_tells.png    溜めと振りかぶりを、ゲームのカメラに近い後ろから。上 = 素材あり、下 = 白黒の輪郭。左の 2 列は直剣
##   godot_<相手>_crit_*.png   致命と背後攻撃をこの武器で行ったとき (crit_duel.gd)
##   godot_weapons_rack.png    武器 4 つの見分け: 武器だけ、待機の前と後ろ、待機・走り・盾の構えの後ろ姿の白黒の輪郭
## --arm=long_spear,royal_sword のように並べると、1 回の起動で順に撮る。--clips=rack,pair,tells,crit で選ぶ (書かなければ rack 以外)

const Preview = preload("res://tools/preview/character_preview.gd")

const ALL: Array[String] = ["keeper_sword", "cleaver", "long_spear", "royal_sword"]
## 武器 -> その武器だけが使うクリップの名前の頭
const FAMILY: Dictionary[String, String] = {"cleaver": "cleaver", "long_spear": "spear", "royal_sword": "royal"}
## 共用のクリップで、槍を握りの中で起こす角度 (tools/blender/player_spear.py の HOLD と同じ)
const SPEAR_HOLD_DEG: float = 15.0

var _p: Preview
var _heroes: Array[Node3D] = []


func run(preview: Preview) -> void:
	_p = preview
	_p.get_body().visible = false
	if _p.only.has("rack"):
		await _rack()
	for arm: String in _p.arm.split(","):
		_p.arm = arm
		if _wants("pair") or _wants("tells"):
			for weapon: String in ["keeper_sword", arm]:
				_heroes.append(_hero(weapon))
			if _wants("pair"):
				await _pair()
			if _wants("tells"):
				await _tells()
			_clear()
		if _wants("crit"):
			_p.get_body().visible = true
			_p.set_fov(32.0)
			await (load("res://tools/preview/crit_duel.gd") as GDScript).new().run(_p)
			_p.get_body().visible = false


func _wants(part: String) -> bool:
	return _p.only.is_empty() or _p.only.has(part)


func _clear() -> void:
	for hero: Node3D in _heroes:
		hero.free()
	_heroes.clear()


func _hero(weapon: String) -> Node3D:
	var hero := Node3D.new()
	_p.add_child(hero)
	hero.rotation_degrees.y = 180.0
	hero.add_child((load("res://assets/characters/player/player.glb") as PackedScene).instantiate())
	_p.hold(hero, &"WeaponR", "res://assets/characters/weapons/%s.glb" % weapon)
	_p.hold(hero, &"WeaponL", "res://assets/characters/weapons/keeper_shield.glb")
	return hero


func _pose(hero: Node3D, clip: String, time: float) -> void:
	var player := hero.find_child("AnimationPlayer", true, false) as AnimationPlayer
	player.play(clip)
	player.seek(time, true)
	player.pause()
	for weapon: Node in hero.find_children("long_spear*", "Node3D", true, false):
		if weapon.get_parent() is BoneAttachment3D:
			(weapon as Node3D).rotation_degrees.x = 0.0 if clip.begins_with("spear") or clip.begins_with("crit") else -SPEAR_HOLD_DEG


func _rack() -> void:
	var shots: Array[Image] = []
	var size := Vector2i(960, 470)
	var bare: Array[Node3D] = []
	for i: int in ALL.size():
		var one := (load("res://assets/characters/weapons/%s.glb" % ALL[i]) as PackedScene).instantiate() as Node3D
		_p.add_child(one)
		one.position = Vector3(0.75 * (i - 1.5), 0.45, 0)
		one.rotation_degrees.y = -90.0
		bare.append(one)
	_p.set_fov(32.0)
	_p.look(0.0, 0.1, 5.0, Vector3(0, 1.15, 0))
	shots.append(await _p.shot(size))
	for one: Node3D in bare:
		one.free()
	for i: int in ALL.size():
		_heroes.append(_hero(ALL[i]))
		_pose(_heroes[i], "idle", 0.0)
	# 1 体ずつ同じ角度で見えるように、遠くから狭い画角で撮る
	_p.set_fov(12.0)
	for azimuth: float in [-35.0, 180.0, 205.0]:
		_stand(azimuth, 1.55)
		shots.append(await _p.shot(size))
	_blacken()
	for clip: String in ["idle", "run_f", "guard_idle"]:
		for azimuth: float in [180.0, 205.0]:
			for hero: Node3D in _heroes:
				_pose(hero, clip, 0.1)
			_stand(azimuth, 1.55)
			shots.append(await _p.shot(size))
	_p.save(shots, 2, "godot_weapons_rack.png")
	_restore()
	_clear()


func _stand(azimuth: float, gap: float) -> void:
	var side := Vector3.LEFT.rotated(Vector3.UP, deg_to_rad(azimuth))
	for i: int in _heroes.size():
		_heroes[i].position = side * gap * (i - 1.5) * (-1.0)
	_p.look(azimuth, 2.4, 17.0, Vector3(0, 0.95, 0))


func _pair() -> void:
	var shots: Array[Image] = []
	for hero: Node3D in _heroes:
		_pose(hero, "idle", 0.0)
	for azimuth: float in [-30.0, -90.0, 180.0]:
		var side := Vector3.RIGHT.rotated(Vector3.UP, deg_to_rad(azimuth)) * 0.85
		_heroes[0].position = -side
		_heroes[1].position = side
		_p.look(azimuth, 0.3, 5.0, Vector3(0, 0.95, 0))
		shots.append(await _p.shot(Vector2i(640, 520)))
	var bare: Array[Node3D] = []
	for hero: Node3D in _heroes:
		hero.visible = false
	for weapon: String in ["keeper_sword", _p.arm]:
		var one := (load("res://assets/characters/weapons/%s.glb" % weapon) as PackedScene).instantiate() as Node3D
		_p.add_child(one)
		one.position = Vector3(-0.35 if bare.is_empty() else 0.35, 0.5, 0)
		one.rotation_degrees.y = -90.0
		bare.append(one)
	for azimuth: float in [0.0, 40.0]:
		_p.look(azimuth, 0.1, 2.9, Vector3(0, 0.90, 0))
		shots.append(await _p.shot(Vector2i(640, 520)))
	for one: Node3D in bare:
		one.free()
	_heroes[1].visible = true
	_heroes[1].position = Vector3.ZERO
	var skeleton := _heroes[1].find_child("Skeleton3D", true, false) as Skeleton3D
	_p.look(-50.0, 0.1, 1.1, skeleton.global_transform * skeleton.get_bone_global_pose(skeleton.find_bone(&"WeaponR")).origin)
	shots.append(await _p.shot(Vector2i(640, 520)))
	_p.save(shots, 3, "godot_%s_pair.png" % _p.arm)


func _tells() -> void:
	var family: String = FAMILY[_p.arm]
	var moves: Dictionary = (JSON.parse_string(FileAccess.get_file_as_string("res://data/moves/player.json")) as Dictionary)["moves"]
	var shots: Array[Image] = []
	_p.set_fov(60.0)
	for row: int in 2:
		if row == 1:
			_blacken()
		for id: String in ["sword_light_1", "sword_heavy"] + moves.keys().filter(func(key: String) -> bool: return key.begins_with(family + "_")):
			var move: Dictionary = moves[id]
			var hero: Node3D = _heroes[0 if id.begins_with("sword") else 1]
			_heroes[0].visible = hero == _heroes[0]
			_heroes[1].visible = hero == _heroes[1]
			hero.position = Vector3.ZERO
			_pose(hero, id, float(move.get("hold_at", float(move["active"][0][0]) - 0.05)))
			_p.look(180.0, 0.7, 3.6, Vector3(0, 1.35, 0))
			shots.append(await _p.shot(Vector2i(340, 400)))
	_p.save(shots, shots.size() / 2, "godot_%s_tells.png" % _p.arm)
	_restore()


func _restore() -> void:
	_p.environment.background_color = Color(0.075, 0.115, 0.135)
	_p.environment.fog_enabled = true
	_p.floor_mesh.visible = true


func _blacken() -> void:
	var black := StandardMaterial3D.new()
	black.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	black.albedo_color = Color.BLACK
	_p.environment.background_color = Color.WHITE
	_p.environment.fog_enabled = false
	_p.floor_mesh.visible = false
	for hero: Node3D in _heroes:
		for mesh: Node in hero.find_children("*", "MeshInstance3D", true, false):
			(mesh as MeshInstance3D).material_override = black
