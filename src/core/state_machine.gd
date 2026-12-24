class_name StateMachine
extends Node
## 状態機械（architecture.md 4.5）。体の直下に置き、子の ActorState を切り替える。
## 自分では動かない。体の _physics_process が physics_update を 1 回呼ぶ。

signal transitioned(from: StringName, to: StringName)

@export var initial_state: StringName

var _states: Dictionary[StringName, ActorState] = {}
var _current: ActorState
var _exiting: bool = false
var _forced: Dictionary = {}  ## exit の途中で force された行き先


## 最初の状態に入る。復帰のときに呼び直してもよい。
func start() -> void:
	_collect()
	_change(initial_state, {})


## 今の状態が断れば false。同じ状態へ入り直すこともできる（連撃の次の段など）。
func request(to: StringName, params: Dictionary = {}) -> bool:
	if _current == null or _exiting or not _has_state(to) or not _current.allows(to):
		return false
	_change(to, params)
	return true


## 被弾・死亡・演出用。今の状態に聞かずに移る。
func force(to: StringName, params: Dictionary = {}) -> void:
	if _states.is_empty():
		_collect()
	_change(to, params)


## start の前は空。
func get_current() -> StringName:
	return _current.name if _current != null else &""


func physics_update(delta: float) -> void:
	if _current != null:
		_current.physics_update(delta)


func _collect() -> void:
	var actor := get_parent() as ActorBase
	_states.clear()
	for child: Node in get_children():
		var state := child as ActorState
		if state != null:
			state.actor = actor
			state.machine = self
			_states[state.name] = state


func _change(to: StringName, params: Dictionary) -> void:
	if not _has_state(to):
		return
	if _exiting:
		_forced = {"to": to, "params": params}
		return
	var from := get_current()
	if _current != null:
		_exiting = true
		_current.exit(to)
		_exiting = false
		if not _forced.is_empty():
			# exit の途中で死亡などが割り込んだ。そちらを優先する。
			to = _forced["to"]
			params = _forced["params"]
			_forced = {}
	_current = _states[to]
	# enter の中で次へ移っても、知らせの順番が入れ替わらないように先に出す。
	transitioned.emit(from, to)
	if _current == _states[to]:
		_current.enter(from, params)


func _has_state(id: StringName) -> bool:
	if _states.has(id):
		return true
	push_error("StateMachine: 状態 %s がない（%s）" % [id, get_path() if is_inside_tree() else name])
	return false
