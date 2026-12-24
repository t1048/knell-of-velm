extends PlayerState
## 鐘技（combat.md 5・6・9 章）。効く時刻と打ち消せる時刻は data/moves/player.json、中身は PlayerArts。
## 攻撃と同じく、打ち消せる時刻までは回避でもやめられない。効く前によろけたら、何も起きずゲージも減らない。

const BLEND := 0.10
const RAISE_TIME := 0.12  ## 盾を押していれば、打ち消せる時刻のこれだけ前から構えを重ね始める
const TIME_EPSILON := 0.0001

var _move: MoveData
var _length: float = 0.0


func enter(_from: StringName, _params: Dictionary) -> void:
	_move = player.get_arts().begin()
	_length = player.get_looks().get_length(_move.clip)
	player.get_anim().play_action(_move, BLEND)


func exit(_to: StringName) -> void:
	player.get_arts().finish()


func decide() -> void:
	if player.try_dodge() or player.try_parry() or player.try_attack() or player.try_art():
		return
	if _reached(_length) or player.get_wish() != Vector3.ZERO or player.get_input().is_guard_held():
		machine.request(Player.MOVE)


func allows(to: StringName) -> bool:
	if to == Player.ATTACK or to == Player.BELL_ART:
		return _reached(_move.cancel_attack)
	if to == Player.MOVE and not player.get_input().is_guard_held():
		return _reached(_move.cancel_move)
	return _reached(_move.cancel_dodge)


func physics_update(delta: float) -> void:
	if player.get_anim().get_time() < _move.track_until:
		_aim(delta)
	player.get_motor().drive(Vector3.ZERO, delta)


func shows_guard() -> bool:
	return _reached(_move.cancel_dodge - RAISE_TIME) and player.get_input().is_guard_held()


## 攻撃と同じ選び方で、波の届く相手か、移動の入力の向きへ向き直る。
func _aim(delta: float) -> void:
	var wish := player.get_wish()
	var target := player.get_combat().find_ahead(wish, player.get_arts().get_reach(), _move.track_until)
	if target != null:
		wish = target.global_position - player.global_position
	player.turn_toward(wish, tuning.attack_turn_speed, delta)


## data に無い時刻（INF）は、技の終わりまで移れない。
func _reached(time: float) -> bool:
	return player.get_anim().get_time() >= minf(time, _length) - TIME_EPSILON
