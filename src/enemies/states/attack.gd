extends EnemyState
## 技 1 つ。向き直りは技の track_until で止まるので、振り始めてから横へ回れば当たらない。
## params: move … MoveData。

const KEEP := 0.75  ## 前進は、相手のこれだけ手前で止まる m

var _move: MoveData
var _length: float = 0.0


func enter(_from: StringName, params: Dictionary) -> void:
	_move = params["move"]
	_length = looks.get_length(_move.clip)
	enemy.get_combat().begin(_move)
	brain.note_move(_move)


func exit(_to: StringName) -> void:
	if not _move.active.is_empty() and enemy.get_anim().get_time() < _move.active[0].x:
		brain.note_cut(_move)
	enemy.get_combat().finish()
	brain.rest()


func decide() -> void:
	if enemy.get_anim().get_time() >= _length - TIME_EPSILON:
		machine.force(EnemyBase.RECOVER if enemy.is_aggro() else EnemyBase.RETURN)


func physics_update(delta: float) -> void:
	var time := enemy.get_anim().get_time()
	enemy.get_combat().update_armor(time)
	if time < _move.track_until and enemy.get_target() != null:
		var speed := data.attack_turn_speed if data.attack_turn_speed >= 0.0 else data.turn_speed
		enemy.turn_toward(brain.get_direction(), speed, delta)
	motor.lunge(delta, enemy.get_target(), KEEP, _move.lunge.z >= tuning.charge_distance)


func allows(_to: StringName) -> bool:
	return false


func uses_gait() -> bool:
	return false


func is_breaking_away() -> bool:
	return brain.is_answering()
