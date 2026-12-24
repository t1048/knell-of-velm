class_name Projectile
extends Node3D
## 飛ぶ弾（architecture.md 5.2）。灯持ちの火の玉と、ボスの弾の土台。見た目は子クラスが足し、_on_break で砕ける様子を出す。
## 使い方: 撃った者の子でなく区域に足し、下の値を決めてから launch。何かに当たるか、寿命が尽きると、自分で消える。
## 回避の無敵の間に触れた相手はすり抜け、その弾はもう当たらない。
## 壁（world）で砕ける。手すりと瓦礫（world_low）は、上から落ちてきた面でだけ砕け、横からは越える（視線と同じ）。

signal struck(target: Hurtbox, result: HitResult)
signal broke(at: Vector3)

const WALL := 1
const WALL_OR_LOW := 0b11
const FLAT := 0.7  ## 面の向きの上向きの割合が、これ以上なら床
const HOMING_NEAR := 1.6  ## 相手がこれより近ければ、もう曲がらない m
const HOMING_ANGLE := 60.0  ## 進む向きから、これより横にいる相手は追わない 度
const MAX_TARGETS := 8

var gravity: float = 0.0  ## m/s²
var radius: float = 0.22  ## 当たる太さ m
var lifetime: float = 5.0
var linger: float = 0.0  ## 砕けてから、光などを消し切るまで残る秒

var _hit: HitData
var _velocity: Vector3
var _homing: float = 0.0
var _target: ActorBase
var _struck: Array[Hurtbox] = []
var _age: float = 0.0
var _broken: bool = false


func _init() -> void:
	process_physics_priority = 100  # 体の動きが決まった後に調べる（Hitbox と同じ）
	set_physics_process(false)


## hit は雛形。homing は水平の向きを変える速さ 度/秒。target が無ければまっすぐ飛ぶ。
func launch(hit: HitData, from: Vector3, velocity: Vector3, homing_deg_per_sec: float, target: ActorBase) -> void:
	_hit = hit
	_hit.stops_attacker = false  # 離れた所で当たる。投げ終えた者は止めない
	_velocity = velocity
	_homing = homing_deg_per_sec
	_target = target
	global_position = from
	reset_physics_interpolation()
	set_physics_process(true)


func get_velocity() -> Vector3:
	return _velocity


func is_broken() -> bool:
	return _broken


## from から to へ、水平の速さ speed で投げ上げたときの始めの速度。着くまでの秒は「水平の距離 ÷ speed」。
static func solve_arc(from: Vector3, to: Vector3, speed: float, fall: float) -> Vector3:
	var flat := Vector3(to.x - from.x, 0.0, to.z - from.z)
	var seconds := maxf(flat.length() / speed, 0.05)
	return flat.normalized() * speed + Vector3.UP * ((to.y - from.y) / seconds + 0.5 * fall * seconds)


func _physics_process(delta: float) -> void:
	_age += delta
	if _broken:
		if _age >= linger:
			queue_free()
		return
	_steer(delta)
	var from := global_position
	var step := _velocity * delta + Vector3.DOWN * 0.5 * gravity * delta * delta
	_velocity.y -= gravity * delta
	var wall := _find_wall(from, from + step)
	var to: Vector3 = wall["position"] if not wall.is_empty() else from + step
	_strike(from, to)
	if _broken:
		return
	global_position = to
	if not wall.is_empty():
		shatter(to, wall["normal"], _is_water(wall["collider"] as Object, to))
	elif _age >= lifetime:
		shatter(to, Vector3.UP, false)


## その場で砕ける。normal は当たった面の向き。
func shatter(at: Vector3, normal: Vector3, wet: bool) -> void:
	if _broken:
		return
	_broken = true
	_age = 0.0
	_on_break(at, normal, wet)
	broke.emit(at)
	if linger <= 0.0:
		queue_free()


## 子クラスが、砕ける様子を出す。
func _on_break(_at: Vector3, _normal: Vector3, _wet: bool) -> void:
	pass


## 水平の向きだけを、相手のほうへ少しずつ曲げる。
func _steer(delta: float) -> void:
	if _homing <= 0.0 or not is_instance_valid(_target) or not _target.is_alive():
		return
	var flat := Vector3(_velocity.x, 0.0, _velocity.z)
	var gap := _target.global_position - global_position
	gap.y = 0.0
	if gap.length() < HOMING_NEAR or flat.length_squared() < 0.0001:
		return
	var angle := flat.signed_angle_to(gap, Vector3.UP)
	if absf(rad_to_deg(angle)) <= HOMING_ANGLE:
		var limit := deg_to_rad(_homing) * delta
		_velocity = _velocity.rotated(Vector3.UP, clampf(angle, -limit, limit))


func _find_wall(from: Vector3, to: Vector3) -> Dictionary:
	var query := PhysicsRayQueryParameters3D.create(from, to, WALL_OR_LOW)
	var space := get_world_3d().direct_space_state
	var hit := space.intersect_ray(query)
	if hit.is_empty() or (hit["normal"] as Vector3).y >= FLAT \
			or (hit["collider"] as CollisionObject3D).collision_layer & WALL != 0:
		return hit
	query.collision_mask = WALL
	return space.intersect_ray(query)


func _strike(from: Vector3, to: Vector3) -> void:
	var ball := SphereShape3D.new()
	ball.radius = radius
	var query := PhysicsShapeQueryParameters3D.new()
	query.shape = ball
	query.collision_mask = Hitbox.get_target_mask(_hit.attacker if is_instance_valid(_hit.attacker) else null)
	query.collide_with_areas = true
	query.collide_with_bodies = false
	var space := get_world_3d().direct_space_state
	var steps := maxi(ceili(from.distance_to(to) / radius), 1)
	for index: int in range(1, steps + 1):
		query.transform.origin = from.lerp(to, float(index) / steps)
		for entry: Dictionary in space.intersect_shape(query, MAX_TARGETS):
			var target := entry["collider"] as Hurtbox
			if target != null and not _struck.has(target) and target.receiver is ActorBase:
				_touch(target, query.transform.origin)
				if _broken:
					return


func _touch(target: Hurtbox, at: Vector3) -> void:
	if Hitbox.is_blocked(get_world_3d().direct_space_state, at, (target.receiver as ActorBase).get_lock_point(), target):
		return
	_struck.append(target)
	var hit := _hit.copy()
	hit.position = at
	hit.direction = Vector3(_velocity.x, 0.0, _velocity.z).normalized()
	var result := target.take_hit(hit)
	struck.emit(target, result)
	if not result.outcome in [Defs.Outcome.NONE, Defs.Outcome.EVADED]:
		global_position = at
		shatter(at, -hit.direction, false)


func _is_water(ground: Object, at: Vector3) -> bool:
	return WaterFeet.get_water_height(ground, at.y) - at.y > 0.0
