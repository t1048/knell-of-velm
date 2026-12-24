extends PlayerState
## 死亡。操作を受けず、最後の姿勢のまま残る。抜けるのは Player.spawn_at だけ。
## 空中で死んだら、床に着くまで落ち続けてから倒れる。

var _collapsed: bool = false


func enter(_from: StringName, _params: Dictionary) -> void:
	_collapsed = false
	if player.get_motor().is_grounded():
		_collapse()
	else:
		player.get_looks().loop(&"fall", 0.2)


func allows(_to: StringName) -> bool:
	return false


func physics_update(delta: float) -> void:
	if not _collapsed and player.get_motor().is_grounded():
		_collapse()
	if _collapsed:
		player.get_motor().shove(delta)
	else:
		player.get_motor().drift(delta)


func _collapse() -> void:
	_collapsed = true
	player.get_looks().play_once(&"death", 0.1)
