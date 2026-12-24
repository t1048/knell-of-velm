class_name PlayerItems
extends Node
## 主人公の持ち物の効き目: 澄み水で戻る体力と、武器の持ち替え。Player の子。
## 飲む動きは states/use_item.gd、持ち替えは移動しながら（states/move.gd）。

signal drunk  ## 澄み水が効いた瞬間

const SWAP := &"weapon_swap"
const SWAP_INTENTS: Array[PlayerInput.Intent] = [PlayerInput.Intent.WEAPON_NEXT, PlayerInput.Intent.WEAPON_PREV]

var _player: Player
var _health: Health
var _healing: float = 0.0  ## まだ戻していない体力
var _swap_to: StringName  ## 替える相手。替わった後は空
var _swap_left: float = 0.0  ## 持ち替えの動きの残り


func setup(player: Player) -> void:
	_player = player
	_health = player.get_node(^"Health")
	player.get_anim().action_event.connect(_on_action_event)


## 復帰・瞬間移動の後。
func reset() -> void:
	_healing = 0.0
	cancel_swap()


## 物理の刻みごとに 1 回。命中の停止の間は呼ばれない。
func tick(delta: float) -> void:
	if _healing > 0.0:
		var growth := DataDB.get_growth()
		var step := minf(_healing, _health.get_maximum() * growth.heal_ratio * delta / growth.heal_time)
		_healing = _healing - step if _player.is_alive() else 0.0
		if _player.is_alive():
			_health.heal(step)
	if _swap_left > 0.0:
		_swap_left -= delta
		if _swap_left <= 0.0001:
			cancel_swap()
	_deny_swap()


## 効く瞬間。回数を 1 減らし、体力を戻し始める。飲んだ後に攻撃を受けても、戻り続ける。
func drink() -> void:
	if GameState.use_heal():
		_healing += _health.get_maximum() * DataDB.get_growth().heal_ratio
		drunk.emit()


# --- 武器の持ち替え ---

## direction は 1 = 次、-1 = 前。替えられる武器がほかに無ければ false。
func begin_swap(direction: int) -> bool:
	var next := _find_next(direction)
	if is_swapping() or next == &"":
		return false
	_swap_to = next
	_swap_left = _player.get_looks().get_length(SWAP)
	_player.get_looks().prepare_weapon(next)
	_player.get_looks().play_overlay(SWAP)
	return true


## 替えられる武器をほかに持っていない。行動の途中でも、押すたびに 1 回知らせる（鐘技の切替と同じ）。
func _deny_swap() -> void:
	var input := _player.get_input()
	if SWAP_INTENTS.has(input.peek_intent()) and _player.is_alive() and _find_next(1) == &"":
		input.consume_intent()
		_player.action_denied.emit(&"weapon")


## 持ち替えの動きの間。攻撃とガードを受け付けない。
func is_swapping() -> bool:
	return _swap_left > 0.0


## 動きを終える。手が替わる時刻より前なら、武器は替わらない。
func cancel_swap() -> void:
	if is_swapping():
		_player.get_looks().stop_overlay()
	_swap_left = 0.0
	_swap_to = &""


func _on_action_event(event_name: StringName, value: String) -> void:
	if event_name == &"use" and value == "swap" and _swap_to != &"":
		var id := _swap_to
		_swap_to = &""
		GameState.set_current_weapon(id)  # Events.weapon_changed を聞いて、Player が持ち替える


## 持っている武器を順にたどる。技の動きか見た目がまだ無い武器は飛ばす。
func _find_next(direction: int) -> StringName:
	var owned := GameState.get_owned_weapons()
	var now := owned.find(GameState.get_current_weapon())
	for step: int in range(1, owned.size()):
		var id := owned[posmod(now + step * direction, owned.size())]
		if can_use(id):
			return id
	return &""


## 技の動きと見た目がそろっていて、持てる武器か。ポーズの所持品も使う。
func can_use(id: StringName) -> bool:
	var weapon := DataDB.get_weapon(id)
	var looks := _player.get_looks()
	return looks.has_model(id) and (weapon.light + [weapon.heavy, weapon.run, weapon.dodge]).all(
			func(move: StringName) -> bool: return looks.has_clip(DataDB.get_move(_player.actor_id, move).clip))
