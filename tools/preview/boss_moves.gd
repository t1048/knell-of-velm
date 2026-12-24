extends RefCounted
## character_preview.gd の --mode=moves。敵とボスの技を、data/moves/<ID>.json の時刻と前進のとおりに進めて撮る。
##   godot_<ID>_tells.png   予備動作の見分け。主人公の背中越しに、全部の技の「止まる」瞬間。上 = 岸の光、中 = 白黒の輪郭、下 = 斜め前からの輪郭
##   godot_<ID>_move_<技>.png  8 つの瞬間 (始め・振りかぶり・止まる・判定の始め・中・終わり・余韻・戻り) を正面と横から。判定の形を赤い線で重ねる
##   godot_<ID>_<クリップ>.png  移動・崩れ・登場・撃破のコマ並び
## --clips=tells,oar_sweep,intro で選ぶ。

const Preview = preload("res://tools/preview/character_preview.gd")
const Izel = preload("res://tools/preview/izel_stage.gd")
const Oldren = preload("res://tools/preview/oldren_stage.gd")
const DANGER := Color("#FF4B1F")
const STILLS: Dictionary[String, Array] = {
	"intro": [0.0, 1.1, 1.4, 2.6, 2.9, 3.2, 3.6, 4.0, 4.3, 5.0],
	"death": [0.0, 0.4, 1.0, 1.4, 1.9, 2.16, 2.5, 2.7, 3.0, 3.4],
	"izel intro": [0.0, 1.9, 2.3, 2.6, 2.8, 3.1, 3.4, 3.7, 4.0, 4.3],  # story.md 9.1 の秒
	"izel death": [0.0, 0.15, 0.3, 0.6, 0.8, 1.0, 1.4, 1.8, 2.2, 3.0],
	"oldren intro": [0.0, 1.0, 1.4, 2.0, 4.35, 4.6, 5.0, 5.4, 5.65, 6.0],
	"oldren phase_change": [0.0, 0.3, 0.85, 1.0, 1.9, 2.8, 3.55, 3.7, 4.4, 4.96, 5.06, 5.4, 5.7, 6.0],
	"oldren death": [0.0, 0.16, 0.42, 0.64, 1.0, 1.5, 2.22, 2.62, 3.0, 3.4],
}

var _p: Preview
var _hero: Node3D
var _moves: Dictionary = {}
var _lines := ImmediateMesh.new()
var _shapes: Dictionary = {}
var _k: float = 1.0  # 撮る距離と高さの倍率。大きい相手 = 1、人の大きさ = 0.55


func run(preview: Preview) -> void:
	_p = preview
	var table: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/moves/%s.json" % _p.character))
	_moves = table["moves"]
	_shapes = _p.info.get("hitbox", {})
	var skeleton := _p.get_skeleton()
	_k = 1.0 if skeleton.get_bone_global_rest(skeleton.find_bone(&"Head")).origin.y > 1.9 else 0.55
	var mesh := MeshInstance3D.new()
	mesh.mesh = _lines
	var red := StandardMaterial3D.new()
	red.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	red.albedo_color = Color(1, 0.15, 0.1)
	red.no_depth_test = true
	mesh.material_override = red
	_p.add_child(mesh)
	for clip: String in _p.info["clips"]:
		if clip == "idle" or not (_p.only.is_empty() or _p.only.has(clip)):
			continue
		if _moves.has(clip):
			await _strip_move(clip, _moves[clip])
		else:
			await _strip_clip(clip)
	_lines.clear_surfaces()
	if _p.only.is_empty() or _p.only.has("tells"):
		await _tells()


func _strip_move(id: String, move: Dictionary) -> void:
	var active: Array = move["active"]
	var from: float = active[0][0]
	var to: float = active[-1][1]
	var length: float = _p.info["clips"][id]["length"]
	var times: Array[float] = [0.0, from * 0.45, from - 0.06, from, (from + to) * 0.5, to, minf(to + 0.30, length), (to + length) * 0.5]
	if to - from < 0.01:  # 輪や飛び道具を出す技は、判定が一瞬
		times = [0.0, from * 0.45, from - 0.25, from - 0.05, from, from + 0.10, minf(to + 0.40, length), (to + length) * 0.5]
	if active.size() > 1:
		times = [0.0, from - 0.06, (from + active[0][1]) * 0.5, active[0][1], active[1][0] - 0.06, (active[1][0] + to) * 0.5, to, to + 0.35]
	if active.size() > 2:  # 3 連より多い技は、どの判定も始めと終わりを撮る
		times = [0.0, from - 0.1]
		for span: Array in active:
			times.append_array([span[0], (float(span[0]) + float(span[1])) * 0.5, span[1]])
		times.append_array([float(active[-1][0]) - 0.5, float(active[-1][0]) - 0.1, to + 0.5, to + 1.0, (to + 1.0 + length) * 0.5])
		times.sort()
	var shots: Array[Image] = []
	for azimuth: float in [12.0, 90.0]:
		for time: float in times:
			_at(id, move, time)
			_draw_shape(move, time)
			_glow(_is_lit(move, time))
			var middle := _p.get_body().position * 0.5 + Vector3(0, 1.6 * _k, -0.9 * _k if azimuth > 45.0 else 0.0)
			_p.look(azimuth, 0.6 * _k, 12.0 * _k if float(move.get("lunge", [0.0, 0.0, 0.0])[2]) < 3.0 else 17.0, middle)
			shots.append(await _p.shot(Vector2i(440, 380)))
	_p.save(shots, 4, "godot_%s_move_%s.png" % [_p.character, id])
	_glow(false)
	_p.get_body().position = Vector3.ZERO


func _strip_clip(clip: String) -> void:
	_lines.clear_surfaces()
	var info: Dictionary = _p.info["clips"][clip]
	var times: Array = STILLS.get("%s %s" % [_p.character, clip], STILLS.get(clip, []))
	if times.is_empty() or float(times[-1]) > float(info["length"]) + 0.001:
		times = []
		var count := 8 if info["loop"] else 10
		for i: int in count:
			times.append(float(info["length"]) * i / (count if info["loop"] else count - 1))
	var shots: Array[Image] = []
	for azimuth: float in [15.0, 80.0]:
		for time: float in times:
			_p.pose(clip, time)
			_dress(clip, time)
			if _p.character == "izel":
				Izel.grow(_p.get_model(), Izel.share_at(clip, time))
			_p.look(azimuth, 0.4, 9.5 * _k, Vector3(0, 1.75 * _k, 0))
			shots.append(await _p.shot(Vector2i(400, 400)))
	if _p.character == "izel":
		Izel.grow(_p.get_model(), 1.0)
	_p.save(shots, times.size() / 2, "godot_%s_%s.png" % [_p.character, clip])


## 主人公の背中越し (ゲームのカメラに近い画角) で、全部の技の、止まって見える瞬間。3 段目は、同じ瞬間を斜め前から見た輪郭。
func _tells() -> void:
	_hero = (load("res://assets/characters/player/player.glb") as PackedScene).instantiate()
	_p.add_child(_hero)
	var player := _hero.find_child("AnimationPlayer", true, false) as AnimationPlayer
	player.play("idle")
	player.seek(0.0, true)
	player.pause()
	_p.set_fov(60.0)
	var shots: Array[Image] = []
	for row: int in 3:
		var dark := row > 0
		if row == 1:
			_blacken()
		for id: String in ["idle"] + _moves.keys():
			var move: Dictionary = _moves.get(id, {})
			var gap: float = 4.0 if move.is_empty() else clampf((float(move["range"][0]) + float(move["range"][1])) * 0.5, 1.5, 7.0)
			var time: float = 0.0 if move.is_empty() else float(move["active"][0][0]) - 0.05
			if not move.is_empty() and move.has("lunge") and float(move["active"][0][0]) - float(move["lunge"][0]) > 0.19:  # 跳び込みと大薙ぎは、踏み切りの前に止まる
				time = float(move["lunge"][0]) - 0.1
			if move.is_empty():
				_p.pose("idle", 0.0)
				_dress("idle", 0.0)
			else:
				_at(id, move, time)
				if not dark:
					_glow(_is_lit(move, time))
			_hero.position = Vector3(0.45, 0, -gap)
			_p.look(40.0 if row == 2 else 0.0, 0.7, gap + 4.2 * maxf(_k, 0.7), Vector3(0, 1.7 * maxf(_k, 0.7), 0))
			shots.append(await _p.shot(Vector2i(560, 400)))
			if not dark:
				_glow(false)
	_p.save(shots, _moves.size() + 1 if _moves.size() < 6 else 5 if _moves.size() == 9 else 4, "godot_%s_tells.png" % _p.character)


func _at(id: String, move: Dictionary, time: float) -> void:
	_p.pose(id, time)
	_dress(id, time)
	var steps: Array = [move.get("lunge", [0.0, 1.0, 0.0])]
	for event: Array in move.get("events", []):
		if event[1] == "dash":  # 2 回目からの前進。"距離 m,秒"
			var parts := (event[2] as String).split_floats(",")
			steps.append([event[0], float(event[0]) + parts[1], parts[0]])
	var gone := 0.0
	for step: Array in steps:
		gone += float(step[2]) * clampf((time - float(step[0])) / (float(step[1]) - float(step[0])), 0.0, 1.0)
	_p.get_body().position.z = -gone


## 沈王は、段階で頭と胸の光が変わる。1 段階目の技と動きは弔い布、2 段階目の技は布の無い姿、変わり目はその途中。
func _dress(id: String, time: float) -> void:
	if _p.character != "oldren":
		return
	if id == "phase_change":
		Oldren.unwrap(_p.get_model(), clampf(time, 0.0, 1.0))
		Oldren.light_up(_p.get_model(), clampf((time - 4.4) / 0.6, 0.0, 1.0))
	else:
		Oldren.phase(_p.get_model(), 2 if id in ["bell_toll", "toll_slam", "tide_sweep", "king_frenzy"] else 1)


func _is_lit(move: Dictionary, time: float) -> bool:
	var lit := false
	for event: Array in move.get("events", []):
		if event[1] == "glow" and float(event[0]) <= time + 0.001:
			lit = event[2] == "on"
	return lit


## 判定の形の軸と太さを、判定の間だけ線で描く。
func _draw_shape(move: Dictionary, time: float) -> void:
	_lines.clear_surfaces()
	var on: bool = (move["active"] as Array).any(func(span: Array) -> bool: return time >= float(span[0]) - 0.001 and time <= float(span[1]) + 0.001)
	if not on or not _shapes.has(move.get("hitbox", "")):
		return
	var shape: Array = _shapes[move["hitbox"]]
	var skeleton := _p.get_skeleton()
	_lines.surface_begin(Mesh.PRIMITIVE_LINES)
	for one: Array in (shape.map(func(id: String) -> Array: return _shapes[id]) if _shapes.has(shape[0]) else [shape]):  # 両手をまとめた判定は、名前の並び
		var bone := skeleton.global_transform * skeleton.get_bone_global_pose(skeleton.find_bone(one[0]))
		for i: int in 12:
			var a := TAU * i / 12.0
			var side := Vector3(cos(a), 0, sin(a)) * float(one[3])
			_lines.surface_add_vertex(bone * (side + Vector3(0, float(one[1]), 0)))
			_lines.surface_add_vertex(bone * (side + Vector3(0, float(one[2]), 0)))
	_lines.surface_end()


func _blacken() -> void:
	var flat := StandardMaterial3D.new()
	flat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	flat.albedo_color = Color.BLACK
	flat.cull_mode = BaseMaterial3D.CULL_DISABLED
	for node: Node in _p.get_model().find_children("*", "MeshInstance3D", true, false):
		(node as MeshInstance3D).material_override = flat
	_hero.visible = false
	_p.floor_mesh.visible = false
	_p.environment.background_color = Color(0.7, 0.7, 0.7)
	_p.environment.fog_enabled = false


func _glow(lit: bool) -> void:
	for node: Node in _p.get_model().find_children("*", "MeshInstance3D", true, false):
		var mesh := node as MeshInstance3D
		for i: int in mesh.mesh.get_surface_count():
			var base := mesh.mesh.surface_get_material(i) as BaseMaterial3D
			if not (_p.info.get("glow", []) as Array).has(base.resource_name) or _p.character == "oldren":  # 沈王の光る面は胸の舌。_dress が決める
				continue
			var hot: BaseMaterial3D = null
			if lit:
				hot = base.duplicate() as BaseMaterial3D
				hot.emission_enabled = true
				hot.emission = DANGER
				hot.emission_energy_multiplier = 0.9
				hot.albedo_color = Color(0.25, 0.25, 0.25)
			mesh.set_surface_override_material(i, hot)
