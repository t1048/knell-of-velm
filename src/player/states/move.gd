class_name PlayerMoveState
extends PlayerState
## 待機・歩き・走り・ダッシュ・ガード（combat.md 4・5・7 章）。ロックオン中は相手を向いて前後左右へ動く。
## ガードは上半身だけの構えで、歩きながら使える。ダッシュの間は盾を下ろす。武器の持ち替えの間は、回避と落下だけができる。

const GAIT_MARGIN := 0.05  ## 走りから歩きへ戻る傾きを少し低くして、境で行き来しないようにする
const AXIS_MARGIN := 1.15  ## ロックオン中の前後と左右も同じ
const STALL_SPEED := 0.5  ## 壁に向かって進めないときは、足踏みせずに立つ m/s
const STALL_TIME := 0.2

var _running: bool = false
var _sprinting: bool = false
var _sideways: bool = false
var _spent: bool = false  ## ダッシュでスタミナが尽きた。ボタンを離すまで走りのまま
var _stall: float = 0.0


func enter(_from: StringName, _params: Dictionary) -> void:
	_stall = 0.0
	_sprinting = false


func exit(_to: StringName) -> void:
	player.get_looks().set_twist(0.0)
	player.get_items().cancel_swap()


func decide() -> void:
	if player.try_dodge() or player.try_parry() or player.try_attack():
		return
	if player.try_art() or player.try_heal() or player.try_interact():
		return
	player.try_swap()


func allows(to: StringName) -> bool:
	return to in [Player.DODGE, Player.FALL] or not player.get_items().is_swapping()


func physics_update(delta: float) -> void:
	var wish := player.get_wish()
	var tilt := wish.length()
	var target := player.get_lock_target()
	_sprinting = _update_sprint(tilt, delta)
	_running = tilt >= tuning.run_threshold - (GAIT_MARGIN if _running else 0.0) and not _is_slow()
	var guarding := is_guarding()
	var clip := &"sprint"
	var speed := tuning.sprint_speed
	if guarding:
		clip = &"walk_f"
		speed = tuning.guard_speed if _running else tuning.walk_speed
	elif not _sprinting:
		clip = &"run_f" if _running else &"walk_f"
		speed = tuning.run_speed if _running else tuning.walk_speed
	if _is_slow():
		speed = tuning.heal_speed
	var facing := wish
	var twist := 0.0
	if target != null and not _sprinting:
		facing = target.global_position - player.global_position
		facing.y = 0.0
		if tilt > 0.0 and facing.length_squared() > 0.0001:
			var strafe := _strafe(wish / tilt, facing.normalized())
			if _running and not guarding:
				speed = strafe["speed"]
			if _running and not guarding or strafe["clip"] != &"run_f":
				clip = strafe["clip"]
			twist = strafe["twist"]
	player.turn_toward(facing, tuning.turn_speed, delta)
	player.get_motor().drive(wish.normalized() * speed, delta)
	player.get_looks().set_twist(twist)
	_animate(clip, tilt > 0.0, delta)


func is_guarding() -> bool:
	return not _sprinting and player.get_input().is_guard_held() and not player.get_items().is_swapping()


## 飲みながらのゆっくりした歩き（use_item）。
func _is_slow() -> bool:
	return false


func _update_sprint(tilt: float, delta: float) -> bool:
	if not player.get_input().is_sprint_held():
		_spent = false
		return false
	var stamina := player.get_stamina()
	if tilt == 0.0 or _spent:
		return false
	_spent = not stamina.can_start() or not stamina.drain(tuning.sprint_stamina, delta)
	return not _spent


## 相手を向いたままの移動。前後と左右の速さを、向きに応じて楕円でつなぐ。
## 斜めは近いほうのクリップを使い、見た目だけを進む向きへひねって足の滑りを消す（twist。度、左が正）。
func _strafe(direction: Vector3, forward: Vector3) -> Dictionary:
	var ahead := direction.dot(forward)
	var side := direction.dot(forward.cross(Vector3.UP))  # 右が正
	_sideways = absf(side) * (AXIS_MARGIN if _sideways else 1.0 / AXIS_MARGIN) > absf(ahead)
	var along := tuning.lock_forward_speed if ahead >= 0.0 else tuning.lock_back_speed
	var speed := 1.0 / Vector2(ahead / along, side / tuning.lock_side_speed).length()
	var clip := &"run_f"
	var heading := forward  # そのクリップが進む向き
	if _sideways:
		clip = &"run_r" if side > 0.0 else &"run_l"
		heading = forward.cross(Vector3.UP) * signf(side)
	elif ahead < 0.0:
		clip = &"run_b"
		heading = -forward
	return {"speed": speed, "clip": clip, "twist": rad_to_deg(heading.signed_angle_to(direction, Vector3.UP))}


func _animate(clip: StringName, moving: bool, delta: float) -> void:
	var speed := player.get_move_speed()
	_stall = _stall + delta if moving and speed < STALL_SPEED else 0.0
	if moving and _stall < STALL_TIME:
		player.get_looks().loop_stride(clip, speed)
	else:
		player.get_looks().loop(&"idle", 0.2)
