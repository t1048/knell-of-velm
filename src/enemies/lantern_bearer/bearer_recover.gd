extends EnemyState
## 灯持ちの、技の後の間。少し立ち止まってから、待つ間も間合いを取り直す（bearer_chase）。

const SETTLE := 0.35  ## 立ち止まる秒。反撃できる隙

var _time: float = 0.0


func enter(_from: StringName, _params: Dictionary) -> void:
	_time = 0.0


func decide() -> void:
	if _time >= SETTLE:
		machine.request(EnemyBase.CHASE)


func physics_update(delta: float) -> void:
	_time += delta
	motor.stand(delta, brain.get_direction())


func can_leave() -> bool:
	return true
