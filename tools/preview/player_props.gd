extends RefCounted
## character_preview.gd の --mode=props。主人公が物に触れるクリップを、実物の鐘・扉・梃子と並べて撮る。
## 物は player_clips.json の props の表のとおりに動かす。ゲームで動かすときの手本。置き方の値は characters.md 5.2i。
##   --clips= で選ぶ: rest,kneel,toll,door_2,door_4,lever,pickup,arts,rope,swap

const Preview = preload("res://tools/preview/character_preview.gd")
const COMMON: String = "res://assets/world/common/%s.glb"
const PAD: float = 0.043            ## ひざまずく石の高さ。体をこの分だけ上げる
const ROPE_Z: float = -0.40         ## 大鐘の綱。体の中心から前へ
const HOLD: Array[float] = [1.73, 1.56]
const CELL: Vector2i = Vector2i(460, 440)
const VIEWS: Array[String] = ["rest", "kneel", "toll", "door_2", "door_4", "lever", "pickup", "arts", "rope", "swap"]

var _p: Preview
var _things: Array[Node3D] = []


func run(preview: Preview) -> void:
	_p = preview
	for view: String in VIEWS:
		if _p.only.is_empty() or _p.only.has(view):
			await call("_" + view)
			for thing: Node3D in _things:
				thing.free()
			_things.clear()
			_stand(Vector3.ZERO)


func _stand(at: Vector3) -> void:
	_p.get_body().position = at


## 部品を原点へ置く。show = 見せるメッシュ。空なら全部。
func _place(part: String, show: PackedStringArray = [], at: Vector3 = Vector3.ZERO) -> Node3D:
	var node := (load(COMMON % part) as PackedScene).instantiate() as Node3D
	node.position = at
	_p.add_child(node)
	_things.append(node)
	for mesh: Node in node.find_children("*", "MeshInstance3D", true, false):
		if not show.is_empty():
			(mesh as MeshInstance3D).visible = show.has(str(mesh.name))
	return node


## props の表から、その時刻の値。
func track(clip: String, prop: String, time: float) -> float:
	var keys: Array = _p.info["clips"][clip]["props"][prop]
	for i: int in range(1, keys.size()):
		if time <= float(keys[i][0]):
			return lerpf(float(keys[i - 1][1]), float(keys[i][1]), inverse_lerp(float(keys[i - 1][0]), float(keys[i][0]), time))
	return float(keys[-1][1])


## times の各時刻を、views (横の角度, 高さ, 距離, 見る点) ごとに 1 行で撮る。
func _film(clip: String, times: Array[float], views: Array[Array], move: Callable, file: String, cols: int = 0) -> void:
	var shots: Array[Image] = []
	for view: Array in views:
		for time: float in times:
			_p.pose(clip, time)
			if move.is_valid():
				move.call(time)
			_p.look(view[0], view[1], view[2], view[3])
			shots.append(await _p.shot(CELL))
	_p.save(shots, cols if cols > 0 else times.size(), "props_%s.png" % file)


func _bell(lit: bool) -> Node3D:
	var node := _place("rest_bell")
	for part: String in ["rest_bell_crust"] if lit else ["rest_bell_glow", "rest_bell_halo"]:
		(node.find_child(part, true, false) as Node3D).visible = false
	if lit:
		var lamp := OmniLight3D.new()
		lamp.position = Vector3(0, 1.1, 0)
		lamp.light_color = Color("#FFB765")
		lamp.light_energy = 2.4
		lamp.omni_range = 14.0
		lamp.shadow_enabled = true
		node.add_child(lamp)
	return node


func _rest() -> void:
	var node := _bell(true)
	var rope := node.find_child("rest_bell_rope", true, false) as Node3D
	_stand(Vector3(0, PAD, 1.30))
	var move := func(time: float) -> void: rope.rotation_degrees.x = track("strike_bell", "rest_bell_rope_degrees", time)
	var close := Vector3(0, 1.35, 0.72)
	await _film("strike_bell", [0.0, 0.24, 0.42, 0.70, 1.10, 1.30, 1.50, 1.80], [[90.0, 0.5, 5.6, Vector3(0, 1.25, 0.8)], [160.0, 0.9, 5.6, Vector3(0, 1.2, 0.8)]], move, "rest")
	await _film("strike_bell", [0.30, 0.42, 0.56, 0.70], [[90.0, 0.1, 1.5, close], [-60.0, 0.25, 1.5, close], [150.0, 0.6, 2.2, close]], move, "rest_close")


func _kneel() -> void:
	_bell(true)
	_stand(Vector3(0, PAD, 1.30))
	var middle := Vector3(0, 0.65, 1.45)
	await _film("kneel_loop", [0.0, 0.75, 1.5, 2.25], [[90.0, 0.5, 3.6, middle], [180.0, 1.0, 4.6, Vector3(0, 0.9, 1.2)], [-140.0, 0.8, 3.6, middle]], Callable(), "kneel")
	await _film("kneel_up", [0.0, 0.15, 0.30, 0.45, 0.60, 0.80, 1.0], [[90.0, 0.4, 4.4, Vector3(0, 0.9, 1.3)], [180.0, 0.9, 4.6, Vector3(0, 0.9, 1.3)]], Callable(), "kneel_up")


func _toll() -> void:
	var node := _place("toll_bell")
	for v: String in ["b", "c"]:
		(node.find_child("toll_bell_mark_" + v, true, false) as Node3D).visible = false
	var log_part := node.find_child("toll_bell_striker", true, false) as Node3D
	_stand(Vector3(0, 0, 3.075))
	var move := func(time: float) -> void: log_part.rotation_degrees.x = track("strike_bell", "toll_bell_striker_degrees", time)
	await _film("strike_bell", [0.24, 0.42, 0.70, 1.0, 1.35, 1.80], [[90.0, 0.4, 8.0, Vector3(0, 1.7, 1.4)], [155.0, 0.9, 8.0, Vector3(0, 1.7, 1.4)]], move, "toll")
	await _film("strike_bell", [0.30, 0.42, 0.56, 0.70], [[90.0, 0.1, 1.5, Vector3(0, 1.4, 2.4)], [-50.0, 0.25, 1.5, Vector3(0, 1.4, 2.4)]], move, "toll_close")


const PUSH_AT: Array[float] = [0.20, 0.34, 0.60, 0.80, 1.10, 1.40]


func _door_2() -> void:
	_place("arch_2")
	var leaf := _place("door_2", ["door_2_door"]).find_child("door_2_door", true, false) as Node3D
	_stand(Vector3(0, 0, 0.606))
	var move := func(time: float) -> void: leaf.rotation.y = atan(track("push", "fist_forward", time) / 1.08)
	await _film("push", PUSH_AT, [[165.0, 1.0, 4.6, Vector3(0, 1.1, 0.3)], [115.0, 0.4, 3.6, Vector3(0, 1.1, 0.4)], [-140.0, 0.5, 1.7, Vector3(0.15, 1.25, 0.1)]], move, "door_2")


func _door_4() -> void:
	_place("arch_4")
	var node := _place("door_4")
	var left := node.find_child("door_4_door_l", true, false) as Node3D
	var right := node.find_child("door_4_door_r", true, false) as Node3D
	_stand(Vector3(0, 0, 0.655))
	var move := func(time: float) -> void:
		left.rotation.y = atan(track("push", "shield_forward", time) / 1.645)
		right.rotation.y = -atan(track("push", "fist_forward", time) / 1.71)
	await _film("push", PUSH_AT, [[165.0, 1.2, 6.4, Vector3(0, 1.6, 0.3)], [115.0, 0.4, 3.8, Vector3(0, 1.1, 0.4)], [-140.0, 0.5, 1.7, Vector3(0.15, 1.25, 0.1)]], move, "door_4")


func _lever() -> void:
	var base := _place("lift_6", ["lift_6_lever_base", "lift_6_lever"], Vector3(0.23, 0, 0))
	var arm := base.find_child("lift_6_lever", true, false) as Node3D
	_stand(Vector3(0, 0, 1.082))
	var move := func(time: float) -> void: arm.rotation.x = asin((1.075 * sin(deg_to_rad(28.0)) - track("push", "fist_forward", time)) / 1.075)
	await _film("push", PUSH_AT, [[165.0, 0.8, 4.2, Vector3(0, 0.95, 0.5)], [-70.0, 0.3, 3.4, Vector3(0, 0.95, 0.5)]], move, "lever")


func _pickup() -> void:
	_place("echo_pool", ["echo_pool_b"], Vector3(0.09, 0, -0.60))
	await _film("pickup", [0.0, 0.12, 0.24, 0.32, 0.45, 0.60], [[60.0, 0.4, 3.8, Vector3(0, 0.8, -0.2)], [165.0, 1.0, 4.4, Vector3(0, 0.8, -0.2)]], Callable(), "pickup")


func _arts() -> void:
	var around: Array[Array] = [[35.0, 0.3, 4.4, Vector3(0, 1.0, 0)], [180.0, 0.9, 4.6, Vector3(0, 1.1, 0)]]
	await _film("art_shockwave", [0.0, 0.20, 0.33, 0.45, 0.50, 0.56, 0.70, 0.80], around, Callable(), "art_shockwave")
	await _film("art_clear", [0.0, 0.25, 0.50, 0.65, 0.70, 0.90, 1.10, 1.25], around, Callable(), "art_clear")
	await _film("art_shockwave", [0.42, 0.45, 0.48], [[-75.0, 0.25, 1.5, Vector3(0, 1.25, -0.2)], [-20.0, 0.5, 1.5, Vector3(0, 1.25, -0.2)]], Callable(), "art_shockwave_close")
	await _film("art_clear", [0.60, 0.70, 0.90], [[80.0, 0.1, 1.3, Vector3(0, 1.55, -0.2)]], Callable(), "art_clear_close")


func _rope() -> void:
	var rope := Node3D.new()
	_p.add_child(rope)
	_things.append(rope)
	_tube(rope, 0.016, 5.0, 3.1, Color("#6E6552"))
	for height: float in HOLD:                      # すり減って細く、白い所
		_tube(rope, 0.0175, 0.13, height, Color("#B9B4A2"))
	rope.position.z = ROPE_Z
	_p.show_weapons(false)
	var move := func(time: float) -> void: rope.position.y = track("ring_great_bell", "rope_up", time)
	var all: Array[float] = [0.0, 0.40, 0.70, 1.40, 1.80, 2.30, 2.80, 3.20, 3.30, 4.05, 5.0]
	await _film("ring_great_bell", all, [[90.0, 0.2, 5.0, Vector3(0, 1.1, -0.1)], [150.0, 0.5, 5.0, Vector3(0, 1.1, -0.1)]], move, "rope", 11)
	var close: Array[Array] = [[60.0, 0.1, 2.2, Vector3(0, 1.5, -0.3)], [-120.0, 0.3, 2.2, Vector3(0, 1.5, -0.3)]]
	await _film("ring_great_bell", [0.80, 3.20, 3.31, 4.90], close, move, "rope_close")
	_p.show_weapons(true)


func _tube(parent: Node3D, radius: float, length: float, middle: float, color: Color) -> void:
	var node := MeshInstance3D.new()
	var mesh := CylinderMesh.new()
	mesh.top_radius = radius
	mesh.bottom_radius = radius
	mesh.height = length
	var material := StandardMaterial3D.new()
	material.albedo_color = color
	material.roughness = 0.95
	mesh.material = material
	node.mesh = mesh
	node.position.y = middle
	parent.add_child(node)


## 持ち替えを、歩きの上に重ねる。背骨から先だけを weapon_swap の姿勢にする (AnimUpperLayer と同じ考え方の簡単な版)。
func _swap() -> void:
	var skeleton := _p.get_skeleton()
	var upper: Array[int] = []
	for bone: int in skeleton.get_bone_count():
		var up: int = bone
		while up >= 0 and skeleton.get_bone_name(up) != "Spine":
			up = skeleton.get_bone_parent(up)
		if up >= 0 and not skeleton.get_bone_name(bone).begins_with("Cloak"):
			upper.append(bone)
	var spine: int = skeleton.find_bone("Spine")
	var shots: Array[Image] = []
	for view: Array in [[90.0, 0.3], [180.0, 0.9], [-50.0, 0.5]]:
		for time: float in [0.0, 0.08, 0.16, 0.22, 0.32, 0.45]:
			_p.pose("weapon_swap", time)
			var turns: Array[Quaternion] = []
			for bone: int in upper:
				turns.append(skeleton.get_bone_pose_rotation(bone))
			var chest: Basis = skeleton.get_bone_global_pose(spine).basis
			_p.pose("walk_f", fmod(0.2 + time, 1.05))
			for i: int in upper.size():
				skeleton.set_bone_pose_rotation(upper[i], turns[i])
			var hips: Basis = skeleton.get_bone_global_pose(skeleton.get_bone_parent(spine)).basis
			skeleton.set_bone_pose_rotation(spine, (hips.inverse() * chest).get_rotation_quaternion())
			_p.look(view[0], view[1], 4.2, Vector3(0, 0.95, 0))
			shots.append(await _p.shot(CELL))
	_p.save(shots, 6, "props_swap.png")
