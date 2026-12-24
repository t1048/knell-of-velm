extends PlayerState
## 受け流し（combat.md 7 章）。受付の間に、正面から受け流せる攻撃が来れば成功。外れれば動けない間に当たる。

const RAISE_TIME := 0.12  ## 終わりのこれだけ前から構えを重ね始める
const TIME_EPSILON := 0.0001

var _time: float = 0.0
var _length: float = 0.0
var _succeeded: bool = false


func enter(_from: StringName, _params: Dictionary) -> void:
	_time = 0.0
	_succeeded = false
	_length = player.get_looks().get_length(&"parry")
	player.get_stamina().spend(tuning.parry_stamina)
	player.get_looks().play_once(&"parry", 0.05)


func decide() -> void:
	if player.try_attack() or player.try_dodge() or player.try_parry() or player.try_art():
		return
	if _reached(_length) or player.get_wish() != Vector3.ZERO or player.get_input().is_guard_held():
		machine.request(Player.MOVE)


func allows(to: StringName) -> bool:
	return _reached(tuning.parry_success_cancel if _succeeded and to == Player.ATTACK else tuning.parry_cancel)


func physics_update(delta: float) -> void:
	_time += delta
	player.turn_to_lock(tuning.turn_speed, delta)
	player.get_motor().drive(Vector3.ZERO, delta)


func get_parry_angle() -> float:
	var window := tuning.parry_window
	return tuning.parry_angle if _reached(window.x) and _time <= window.y + TIME_EPSILON else -1.0


func note_parried() -> void:
	_succeeded = true


func shows_guard() -> bool:
	return _reached(tuning.parry_cancel - RAISE_TIME) and player.get_input().is_guard_held()


func _reached(time: float) -> bool:
	return _time >= time - TIME_EPSILON
