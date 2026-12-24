extends EnemyState
## 技の後の間。その場で相手へ向き直るだけで、次の順番はまだ取らない。反撃できる隙。

func decide() -> void:
	if brain.get_wait() <= 0.0:
		machine.request(EnemyBase.CHASE)


func physics_update(delta: float) -> void:
	motor.stand(delta, brain.get_direction())


func can_leave() -> bool:
	return true
