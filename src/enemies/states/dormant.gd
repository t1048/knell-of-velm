extends EnemyState
## 伏せて待つ。近づかれるか、当てられると起きる（EnemyBrain）。仲間の知らせと物音では起きない。

const LOW := 0.45  ## ロックオンの印の高さ。身長に対する割合

var _lock_height: float = 0.0


func enter(_from: StringName, _params: Dictionary) -> void:
	_lock_height = enemy.lock_height
	enemy.lock_height = data.height * LOW
	enemy.get_anim().play_loop(&"dormant", looks.get_pace(), 0.0)


func exit(_to: StringName) -> void:
	enemy.lock_height = _lock_height


func physics_update(delta: float) -> void:
	motor.stand(delta)


func uses_gait() -> bool:
	return false


func can_notice() -> bool:
	return true


func can_rest() -> bool:
	return true
