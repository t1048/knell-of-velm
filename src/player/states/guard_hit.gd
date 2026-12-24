extends PlayerState
## 盾で受けた反動（combat.md 5・7 章）。この間も盾は効いていて、続く攻撃も防げる。
## params: hit … HitData。

const RAISE_TIME := 0.12  ## 終わりのこれだけ前から構えを重ね始める（重ねが効ききるまでの秒）
const TIME_EPSILON := 0.0001

var _time: float = 0.0
var _since: float = 0.0  ## 続けて受けている間の、最初の 1 回からの秒
var _length: float = 0.0


func enter(from: StringName, params: Dictionary) -> void:
	_time = 0.0
	if from != name:
		_since = 0.0
	_length = player.get_looks().get_length(&"guard_hit")
	player.get_looks().play_once(&"guard_hit", 0.05)
	player.get_motor().start_shove((params["hit"] as HitData).direction, tuning.guard_push)


func decide() -> void:
	if player.try_dodge() or player.try_parry() or player.try_attack() or player.try_art():
		return
	machine.request(Player.MOVE)


func allows(to: StringName) -> bool:
	if to == Player.MOVE:
		return _time >= _length - TIME_EPSILON
	return _since >= tuning.guard_hit_cancel - TIME_EPSILON


func physics_update(delta: float) -> void:
	_time += delta
	_since += delta
	player.turn_to_lock(tuning.attack_turn_speed, delta)
	player.get_motor().shove(delta)


func is_guarding() -> bool:
	return true


func shows_guard() -> bool:
	return _time >= _length - RAISE_TIME and player.get_input().is_guard_held()
