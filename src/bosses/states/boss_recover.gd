extends BossState
## 技の後の間。少し立ち止まってから、間合いを取り直す。反撃できる隙。

const SETTLE := 0.3  ## 立ち止まる秒

var _time: float = 0.0


func enter(_from: StringName, _params: Dictionary) -> void:
	_time = 0.0


func decide() -> void:
	if brain.get_wait() <= 0.0:
		machine.request(EnemyBase.CHASE)


func physics_update(delta: float) -> void:
	_time += delta
	if _time < SETTLE:
		motor.stand(delta, brain.get_direction())
	else:
		prowl(delta)


func can_leave() -> bool:
	return true
