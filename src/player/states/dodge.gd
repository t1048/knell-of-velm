extends PlayerState
## 回避（combat.md 4 章）。方向の入力があれば転がり、無ければ後退。
## 進みは data の travel のとおりに遅くなり、短くすべって止まる。進む向きへ倒したままなら、run_at から走り（歩き）の速さへつなぐ。
## params: direction … ワールドの向き（長さ 1）。ZERO なら後退。

const TURN_TIME := 0.08  ## 転がる向きへ体を回し切る秒
const TIME_EPSILON := 0.0001
const SAME_WAY := 0.5  ## 進む向きから 60 度までに倒していれば、勢いを保つ（向きの違いの余弦）
const STRIDES: Dictionary[StringName, StringName] = {  ## 起き上がりからつなぐ走り。進む向きが同じ物
	&"dodge_f": &"run_f", &"dodge_b": &"run_b", &"dodge_l": &"run_l", &"dodge_r": &"run_r", &"backstep": &"run_b",
}

var _time: float = 0.0
var _length: float = 0.0
var _rolling: bool = false
var _direction: Vector3
var _facing: Vector3
var _turn_speed: float = 0.0
var _invuln: Vector2
var _travel: Array[Vector2] = []
var _distance: float = 0.0
var _run_at: float = 0.0
var _stride: StringName
var _pace: float = 0.0  ## 前の刻みに押した速さ m/s。壁に当たって体が遅くなっても変わらない
var _striding: bool = false  ## 足が走りへつながった

@onready var _walk := $"../move" as PlayerMoveState


func enter(_from: StringName, params: Dictionary) -> void:
	_time = 0.0
	_direction = params.get("direction", Vector3.ZERO)
	_rolling = _direction != Vector3.ZERO
	_striding = false
	_pace = 0.0
	var clip := &"backstep"
	if _rolling:
		clip = _choose_roll()
		_invuln = tuning.dodge_repeat_invuln if player.is_roll_repeated() else tuning.dodge_invuln
		_travel = tuning.dodge_travel
		_distance = tuning.dodge_distance
		_run_at = tuning.dodge_run_at
		player.get_stamina().spend(tuning.dodge_stamina)
	else:
		_facing = player.get_facing()
		_direction = -_facing
		_invuln = tuning.backstep_invuln
		_travel = tuning.backstep_travel
		_distance = tuning.backstep_distance
		_run_at = tuning.backstep_run_at
		player.get_stamina().spend(tuning.backstep_stamina)
	_turn_speed = rad_to_deg(player.get_facing().angle_to(_facing)) / TURN_TIME
	_stride = STRIDES[clip]
	_length = player.get_looks().get_length(clip)
	player.get_looks().play_once(clip, 0.06)


func exit(_to: StringName) -> void:
	if _rolling:
		player.note_roll_end()


func decide() -> void:
	if player.try_dodge() or player.try_parry() or player.try_attack() or player.try_art():
		return
	if _reached(_length) or _striding or player.get_wish() != Vector3.ZERO or player.get_input().is_guard_held():
		machine.request(Player.MOVE)


func allows(to: StringName) -> bool:
	if to == Player.MOVE:
		return _reached(minf(tuning.dodge_cancel_move if _rolling else tuning.backstep_cancel_move, _length))
	return _reached(tuning.dodge_cancel_action if _rolling else tuning.backstep_cancel_action)


func physics_update(delta: float) -> void:
	var before := _travelled()
	_time += delta
	player.turn_toward(_facing, _turn_speed, delta)
	var speed := maxf(_travelled() - before, 0.0) / delta
	if _reached(_run_at):
		speed = maxf(speed, _keep_speed(delta))
	_pace = speed
	player.get_motor().push(_direction * speed, delta)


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


## 走り（歩き）へつなぐ速さ。離していれば、足が止まるまで減速する。止まれないほど近くに縁があるときは、離しているのと同じに扱う。
## 壁に斜めに当たっている間も押す速さは保つ。体は走りと同じに、壁に沿って流れる。
func _keep_speed(delta: float) -> float:
	var wish := player.get_wish()
	var wanted := 0.0
	if wish.normalized().dot(_direction) >= SAME_WAY:
		wanted = _walk.choose_gait(_direction * wish.length())["speed"]
		if _stride == &"run_b":
			wanted = minf(wanted, tuning.lock_back_speed)
		var motor := player.get_motor()
		var way := _direction
		var speed := maxf(_pace, wanted)
		if player.is_on_wall():  # 縁は、壁の向こうでなく、流れていく先で見る
			speed = player.get_move_speed()
			way = Vector3(player.velocity.x, 0.0, player.velocity.z).normalized()
		if motor.is_grounded() and not motor.can_stop_before_edge(way, speed, delta):
			wanted = 0.0
	_show_stride(wanted, player.get_move_speed())
	return move_toward(_pace, wanted, (tuning.acceleration if wanted > _pace else tuning.deceleration) * delta)


func _show_stride(wanted: float, now: float) -> void:
	if wanted > 0.0:
		_striding = true
		var walking := _stride == &"run_f" and wanted <= tuning.guard_speed
		player.get_looks().loop_stride(&"walk_f" if walking else _stride, now)
	elif _striding:
		player.get_looks().loop(&"idle")


func _reached(time: float) -> bool:
	return _time >= time - TIME_EPSILON


## ここまでに進んだ距離 m。
func _travelled() -> float:
	for index: int in range(1, _travel.size()):
		var from := _travel[index - 1]
		var to := _travel[index]
		if _time < to.x:
			var before := _travel[index - 2] if index > 1 else 2.0 * from - to
			var after := _travel[index + 1] if index + 1 < _travel.size() else Vector2(2.0 * to.x - from.x, to.y)
			return _distance * cubic_interpolate_in_time(from.y, to.y, before.y, after.y, inverse_lerp(from.x, to.x, _time),
					to.x - from.x, before.x - from.x, after.x - from.x)
	return _distance
