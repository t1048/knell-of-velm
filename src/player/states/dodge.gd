extends PlayerState
## 回避（combat.md 4 章）。方向の入力があれば転がり、無ければ後退。
## params: direction … ワールドの向き（長さ 1）。ZERO なら後退。

const TURN_TIME := 0.08  ## 転がる向きへ体を回し切る秒
const TIME_EPSILON := 0.0001

var _time: float = 0.0
var _length: float = 0.0
var _rolling: bool = false
var _direction: Vector3
var _facing: Vector3
var _turn_speed: float = 0.0
var _invuln: Vector2
var _travel: Array[Vector2] = []
var _distance: float = 0.0


func enter(_from: StringName, params: Dictionary) -> void:
	_time = 0.0
	_direction = params.get("direction", Vector3.ZERO)
	_rolling = _direction != Vector3.ZERO
	var clip := &"backstep"
	if _rolling:
		clip = _choose_roll()
		_invuln = tuning.dodge_repeat_invuln if player.is_roll_repeated() else tuning.dodge_invuln
		_travel = tuning.dodge_travel
		_distance = tuning.dodge_distance
		player.get_stamina().spend(tuning.dodge_stamina)
	else:
		_facing = player.get_facing()
		_direction = -_facing
		_invuln = tuning.backstep_invuln
		_travel = tuning.backstep_travel
		_distance = tuning.backstep_distance
		player.get_stamina().spend(tuning.backstep_stamina)
	_turn_speed = rad_to_deg(player.get_facing().angle_to(_facing)) / TURN_TIME
	_length = player.get_looks().get_length(clip)
	player.get_looks().play_once(clip, 0.06)


func exit(_to: StringName) -> void:
	if _rolling:
		player.note_roll_end()


func decide() -> void:
	if player.try_dodge() or player.try_parry() or player.try_attack() or player.try_art():
		return
	if _reached(_length) or player.get_wish() != Vector3.ZERO or player.get_input().is_guard_held():
		machine.request(Player.MOVE)


func allows(to: StringName) -> bool:
	if to == Player.MOVE:
		return _reached(minf(tuning.dodge_cancel_move if _rolling else tuning.backstep_cancel_move, _length))
	return _reached(tuning.dodge_cancel_action if _rolling else tuning.backstep_cancel_action)


func physics_update(delta: float) -> void:
	var before := _travelled()
	_time += delta
	player.turn_toward(_facing, _turn_speed, delta)
	player.get_motor().push(_direction * (_travelled() - before) / delta, delta)


func is_invulnerable() -> bool:
	return _time >= _invuln.x - TIME_EPSILON and _time <= _invuln.y + TIME_EPSILON


## ロックオン中は、体を相手へ向けたまま 4 方向のクリップから選ぶ。体は、クリップの進む向きが入力の向きと重なるように回す。
func _choose_roll() -> StringName:
	_facing = _direction
	var target := player.get_lock_target()
	if target == null:
		return &"dodge_f"
	var forward := target.global_position - player.global_position
	forward.y = 0.0
	var angle := rad_to_deg(forward.signed_angle_to(_direction, Vector3.UP))  # 左が正
	var clip := &"dodge_f"
	var heading := 0.0
	if absf(angle) > 135.0:
		clip = &"dodge_b"
		heading = 180.0
	elif absf(angle) > 45.0:
		clip = &"dodge_l" if angle > 0.0 else &"dodge_r"
		heading = 90.0 if angle > 0.0 else -90.0
	_facing = _direction.rotated(Vector3.UP, -deg_to_rad(heading))
	return clip


func _reached(time: float) -> bool:
	return _time >= time - TIME_EPSILON


## ここまでに進んだ距離 m。
func _travelled() -> float:
	for index: int in range(1, _travel.size()):
		var from := _travel[index - 1]
		var to := _travel[index]
		if _time < to.x:
			return _distance * remap(_time, from.x, to.x, from.y, to.y)
	return _distance
