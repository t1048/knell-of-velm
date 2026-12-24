extends RefCounted
## character_preview.gd の --mode=arms。主人公の武器を、直剣と並べて撮る (--character=risen_folk --arm=cleaver)。
##   godot_<武器>_pair.png     直剣と並べた待機 (前・横・後ろ)、武器だけの並び、握りの拡大
##   godot_<武器>_tells.png    溜めと振りかぶりを、ゲームのカメラに近い後ろから。上 = 素材あり、下 = 白黒の輪郭。左の 2 列は直剣
##   godot_<相手>_crit_*.png   致命と背後攻撃をこの武器で行ったとき (crit_duel.gd)

const Preview = preload("res://tools/preview/character_preview.gd")

var _p: Preview
var _heroes: Array[Node3D] = []


func run(preview: Preview) -> void:
	_p = preview
	_p.get_body().visible = false
	for weapon: String in ["keeper_sword", _p.arm]:
		_heroes.append(_hero(weapon))
	await _pair()
	await _tells()
	for hero: Node3D in _heroes:
		hero.free()
	_p.get_body().visible = true
	_p.set_fov(32.0)
	await (load("res://tools/preview/crit_duel.gd") as GDScript).new().run(_p)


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
	var family: String = _p.arm.get_slice("_", 0)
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
