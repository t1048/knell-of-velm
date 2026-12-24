extends "res://src/enemies/states/attack.gd"
## 塩の槍兵の技。突進だけは、相手に当たる・防がれる、槍が壁や柱を突く、体がつかえる、仲間が前にいる、のどれかで止まる。
## 止まると、走っている途中からクリップの「槍を引く」区間へ移る。隙の長さは、走り切ったときと同じ。

const CHARGE_KEEP := 1.1  ## 前にいる相手の、これだけ手前で止まる m（転がりの無敵で槍が抜けたとき）
const LANE := 0.7  ## 相手が進む線からこれより横へ外れていれば、脇を走り抜ける m
const TIP_REACH := 2.25  ## 体の中心から穂先まで m
const TIP_HEIGHT := 0.95
const FRIEND_WIDTH := 0.45  ## 仲間がこれより近く、槍の前にいれば止まる m
const BLOCKED := -0.5  ## ぶつかった面の向きと進む向きの内積がこれより小さければ、正面からつかえた
const PULL_BLEND := 0.12

var _stopped: bool = false

var _lancer: SaltLancer:
	get:
		return enemy as SaltLancer


func enter(from: StringName, params: Dictionary) -> void:
	super(from, params)
	_stopped = false
	_lancer.clear_contact()


func physics_update(delta: float) -> void:
	if _move.id != LancerBrain.CHARGE:
		super(delta)
		return
	var time := enemy.get_anim().get_time()
	enemy.get_combat().update_armor(time)
	if time < _move.track_until and enemy.get_target() != null:
		enemy.turn_toward(brain.get_direction(), data.attack_turn_speed, delta)
	if not _stopped and time > _move.lunge.x and time < _move.lunge.y and _is_blocked():
		_stop()
	motor.lunge(delta, _find_ahead(), CHARGE_KEEP, true)


func _is_blocked() -> bool:
	if _lancer.has_contact():
		return true
	var from := enemy.global_position + Vector3.UP * TIP_HEIGHT
	var tip := from + enemy.get_facing() * TIP_REACH
	var wall := enemy.get_world_3d().direct_space_state.intersect_ray(
			PhysicsRayQueryParameters3D.create(from, tip, Hitbox.WALL_MASK))
	if not wall.is_empty():
		_lancer.strike_wall(wall["position"], wall["normal"])
		return true
	var director := enemy.get_director()
	return director != null and director.blocks_lane(enemy, tip, FRIEND_WIDTH) or _is_body_blocked()


## 前の刻みの動きで、相手以外の物に正面からつかえたか（腰までの壁、霧の壁、仲間）。
func _is_body_blocked() -> bool:
	for index: int in enemy.get_slide_collision_count():
		var hit := enemy.get_slide_collision(index)
		if hit.get_normal().dot(enemy.get_facing()) < BLOCKED and hit.get_collider() != enemy.get_target():
			return true
	return false


func _stop() -> void:
	_stopped = true
	enemy.get_anim().play_clip(_move.clip, PULL_BLEND, _move.lunge.y)
	_lancer.dim_seam()


## 進む線の上に、まだ前にいる相手。脇へ避けたか、通り過ぎていれば null。
func _find_ahead() -> ActorBase:
	var target := enemy.get_target()
	if target == null:
		return null
	var gap := target.global_position - enemy.global_position
	gap.y = 0.0
	var along := gap.dot(enemy.get_facing())
	return target if along > 0.0 and (gap - enemy.get_facing() * along).length() < LANE else null
