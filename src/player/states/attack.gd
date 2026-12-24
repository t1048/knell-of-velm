extends PlayerState
## 攻撃 1 振り（combat.md 5・6・8 章）。連撃の次の段は、この状態へ入り直す。
## 予備動作と判定の間は打ち消せない。例外は、溜めて止まっている間の回避と落下だけ。
## params: move … MoveData。hold … 強攻撃を押し続けているか（溜め）。

const TIME_EPSILON := 0.0001

var _move: MoveData
var _length: float = 0.0
var _holding: bool = false  ## 溜めるつもりで押し続けている
var _held: float = 0.0  ## 構えで止まっている秒
var _target: ActorBase


func enter(_from: StringName, params: Dictionary) -> void:
	_move = params["move"]
	_length = player.get_looks().get_length(_move.clip)
	_held = 0.0
	_target = null
	player.get_motor().start_lunge()
	player.get_combat().begin(_move)
	_holding = params.get("hold", false) and _move.hold_at >= 0.0
	player.get_anim().hold(_holding)


func exit(_to: StringName) -> void:
	player.get_combat().finish()


func decide() -> void:
	if player.try_dodge() or player.try_parry() or player.try_attack() or player.try_art():
		return
	if _reached(_length) or player.get_wish() != Vector3.ZERO or player.get_input().is_guard_held():
		machine.request(Player.MOVE)


func allows(to: StringName) -> bool:
	if to == Player.ATTACK:
		return _reached(_move.cancel_attack)
	if to == Player.MOVE and not player.get_input().is_guard_held():
		return _reached(_move.cancel_move)
	return _reached(_move.cancel_dodge) or to in [Player.DODGE, Player.FALL] and _is_stopped()


func physics_update(delta: float) -> void:
	_update_hold(delta)
	var time := player.get_anim().get_time()
	player.get_combat().update_armor(time)
	if time < _move.track_until:
		_aim(delta)
	player.get_motor().lunge(delta, _target if is_instance_valid(_target) else null, player.get_weapon().stop_distance)


## 離すか、上限まで溜めたら放つ。
func _update_hold(delta: float) -> void:
	if not _holding:
		return
	if _is_stopped():
		var before := _held
		_held += delta
		if before < tuning.charge_min - TIME_EPSILON and _held >= tuning.charge_min - TIME_EPSILON:
			player.get_combat().charge()
	if not player.get_input().is_heavy_held() or _held >= _move.hold_max - TIME_EPSILON:
		_holding = false
		player.get_anim().hold(false)


## 相手がいればそちらへ、いなければ移動の入力の向きへ、ゆっくり向き直る。
func _aim(delta: float) -> void:
	var wish := player.get_wish()
	_target = player.get_combat().find_target(wish)
	if _target != null:
		wish = _target.global_position - player.global_position
	player.turn_toward(wish, tuning.attack_turn_speed, delta)


func _is_stopped() -> bool:
	return _holding and _reached(_move.hold_at)


## data に無い時刻（INF）は、技の終わりまで移れない。
func _reached(time: float) -> bool:
	return player.get_anim().get_time() >= minf(time, _length) - TIME_EPSILON
