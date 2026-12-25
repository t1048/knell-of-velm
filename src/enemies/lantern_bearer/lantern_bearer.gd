class_name LanternBearer
extends EnemyBase
## 灯持ち（combat.md 13 章）。固有なのは、提灯の灯・右手の玉・火の玉・火だまり。間合いの取り方は BearerBrain と BearerChase。

const HAND := &"WeaponR"
const SHELL := "Shell"  ## 右手に持つ玉のメッシュ
const CHEST := 0.95  ## 狙う高さ。相手の足もとから m
const AIM_ANGLE := 25.0  ## 体の正面から、これより横へは投げない 度
const BLIND_RANGE := 10.0  ## 相手がいないときに投げる距離 m

var _shell: Node3D
var _grip: Vector3  ## 骨 HAND から見た、玉の真ん中

@onready var _lamp := $Lamp as BearerLamp


func _ready() -> void:
	super()
	get_combat().fired.connect(_on_fired)
	_shell = get_anim().find_child(SHELL, true, false) as Node3D
	_lamp.setup(get_anim())
	_measure_grip()
	_shell.hide()
	_warm_trail()
	_mark_void_flat()


func _mark_void_flat() -> void:
	for node: Node in get_anim().find_children("*", "MeshInstance3D", true, false):
		var mesh := (node as MeshInstance3D).mesh
		if mesh == null:
			continue
		for surface: int in mesh.get_surface_count():
			var mat := mesh.surface_get_material(surface)
			if mat != null and mat.resource_name == "hood_void":
				mat.set_meta(&"flat_ok", "顔を見せないための頭巾の中の暗がり（vision 6 章）")


func reset_to_spawn() -> void:
	super()
	if _shell != null:  # 始めの 1 回は、まだ見た目がそろっていない
		_shell.hide()
		_lamp.reset()


## 玉を放す所。
func get_hand() -> Vector3:
	var skeleton := get_anim().get_skeleton()
	return skeleton.global_transform * (skeleton.get_bone_global_pose(skeleton.find_bone(HAND)) * _grip)


func get_lamp() -> BearerLamp:
	return _lamp


## 判定の形が無い 2 つの技だけがここへ来る。
func _on_fired(move: MoveData, _index: int, hit: HitData) -> void:
	if move.id == BearerBrain.THROW:
		_throw(hit)
	elif move.id == BearerBrain.POUR:
		var special := get_enemy_data().special
		FirePool.pour(get_parent() as Node3D, hit, global_position,
				special[&"pool_radius"], special[&"pool_time"], special[&"pool_interval"])


func _throw(hit: HitData) -> void:
	var special := get_enemy_data().special
	var from := get_hand()
	var chest := Vector3(global_position.x, from.y, global_position.z)
	if not get_world_3d().direct_space_state.intersect_ray(
			PhysicsRayQueryParameters3D.create(chest, from, Projectile.WALL)).is_empty():
		from = chest  # 壁に手が埋まっている
	var speed: float = special[&"fire_speed"]
	var fall: float = special[&"fire_gravity"]
	var shell := FireShell.new()
	shell.gravity = fall
	get_parent().add_child(shell)
	shell.launch(hit, from, Projectile.solve_arc(from, _aim(from, speed, special[&"fire_lead"]), speed, fall),
			special[&"fire_homing"], get_target())
	_shell.hide()


## 着く頃に相手がいる所。前後の動きは全部、横の動きは lead の割合だけ先を読む。走り続ける相手には横へ外れる。
func _aim(from: Vector3, speed: float, lead: float) -> Vector3:
	var target := get_target()
	if target == null:
		return from + get_facing() * BLIND_RANGE + Vector3.DOWN * (from.y - global_position.y)
	var foot := target.global_position
	var gap := Vector3(foot.x - from.x, 0.0, foot.z - from.z)
	var way := gap.normalized()
	var pace := Vector3(target.velocity.x, 0.0, target.velocity.z)
	var along := way * pace.dot(way)
	var at := gap
	for pass_index: int in 2:
		at = gap + (along + (pace - along) * lead) * (at.length() / speed)
	var turn := get_facing().signed_angle_to(at, Vector3.UP)
	var limit := deg_to_rad(AIM_ANGLE)
	if absf(turn) > limit:
		at = get_facing().rotated(Vector3.UP, clampf(turn, -limit, limit)) * at.length()
	return Vector3(from.x + at.x, foot.y + CHEST, from.z + at.z)


func _on_action_event(event_name: StringName, value: String) -> void:
	super(event_name, value)
	match event_name:
		&"lamp":
			_lamp.follow(value)
		&"shell":
			_shell.visible = value == "show"


## 技の途中で止められたら、持っていた玉は消える。
func _on_transitioned(from: StringName, to: StringName) -> void:
	super(from, to)
	if _shell != null and to != ATTACK:
		_shell.hide()


func _measure_grip() -> void:
	var skeleton := get_anim().get_skeleton()
	var rest := skeleton.get_bone_global_rest(skeleton.find_bone(HAND))
	_grip = rest.affine_inverse() * (_shell as MeshInstance3D).get_aabb().get_center()


## 提灯の振りの軌跡は、火の色にする。
func _warm_trail() -> void:
	var trail := WeaponTrail.find_on($Hitboxes/lantern as Hitbox)
	if trail != null:
		var look := trail.material_override.duplicate() as ShaderMaterial
		look.set_shader_parameter(&"tint", FireLight.FIRE)
		look.set_shader_parameter(&"opacity", 0.5)
		trail.material_override = look
