extends PlayerMoveState
## 澄み水を飲む（combat.md 5・9 章）。動きは上半身だけに重ね、足は歩き続ける。
## 効く時刻（heal_at）より前に、攻撃でよろけるなどしてこの状態を離れたら、回数は減らない。
## 残りが 0 なら、口もとまで運んで、空だと分かってやめる。

const TIME_EPSILON := 0.0001

var _time: float = 0.0
var _length: float = 0.0
var _empty: bool = false
var _drunk: bool = false


func enter(from: StringName, params: Dictionary) -> void:
	super(from, params)
	_time = 0.0
	_drunk = false
	_empty = GameState.get_heal_charges() <= 0
	_length = tuning.heal_empty_time if _empty else player.get_looks().get_length(&"drink")
	player.get_looks().play_overlay(&"drink")
	if _empty:
		player.action_denied.emit(&"heal")


func exit(to: StringName) -> void:
	super(to)
	player.get_looks().stop_overlay()
	player.get_looks().show_vial(false)


func decide() -> void:
	if player.try_dodge() or player.try_heal() or player.try_art():
		return
	if _reached(_length) or player.get_wish() != Vector3.ZERO or player.get_input().is_guard_held():
		machine.request(Player.MOVE)


func allows(_to: StringName) -> bool:
	return _reached(minf(tuning.heal_cancel, _length))


func physics_update(delta: float) -> void:
	_time += delta
	super(delta)
	if not _empty and not _drunk and _reached(tuning.heal_at):
		_drunk = true
		player.get_items().drink()
	player.get_looks().show_vial(_reached(tuning.heal_vial.x) and _time < minf(tuning.heal_vial.y, _length))


func is_guarding() -> bool:
	return false


func _update_sprint(_tilt: float, _delta: float) -> bool:
	return false


func _is_slow() -> bool:
	return true


func _reached(time: float) -> bool:
	return _time >= time - TIME_EPSILON
