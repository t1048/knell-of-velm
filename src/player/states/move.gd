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


func exit(_to: StringName) -> void:
	_sprinting = false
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
	_sprinting = _update_sprint(wish.length(), delta)
	var gait := choose_gait(wish)
	var ahead := _get_lock_way()
	player.turn_toward(ahead if ahead != Vector3.ZERO else wish, tuning.turn_speed, delta)
	player.get_motor().drive(wish.normalized() * gait["speed"], delta)
	player.get_looks().set_twist(gait["twist"])
	_animate(gait["clip"], wish != Vector3.ZERO, delta)


## wish の向きへ動くときの、クリップ・速さ m/s・見た目のひねり。回避の終わりが、同じ速さへつなぐのにも使う。
func choose_gait(wish: Vector3) -> Dictionary:
	var tilt := wish.length()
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
	var twist := 0.0
	var ahead := _get_lock_way()
	if tilt > 0.0 and ahead != Vector3.ZERO:
		var strafe := _strafe(wish / tilt, ahead)
		if _running and not guarding:
			speed = strafe["speed"]
		if _running and not guarding or strafe["clip"] != &"run_f":
			clip = strafe["clip"]
		twist = strafe["twist"]
	return {"clip": clip, "speed": speed, "twist": twist}


func is_guarding() -> bool:
	return not _sprinting and player.get_input().is_guard_held() and not player.get_items().is_swapping()


## ロックオン中に体を向ける、相手の向き（長さ 1）。相手がいないか、ダッシュの間は ZERO。
func _get_lock_way() -> Vector3:
	var target := player.get_lock_target()
	if target == null or _sprinting:
		return Vector3.ZERO
	var way := target.global_position - player.global_position
	way.y = 0.0
	return way.normalized() if way.length_squared() > 0.0001 else Vector3.ZERO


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
