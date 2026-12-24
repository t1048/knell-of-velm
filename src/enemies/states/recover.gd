extends EnemyState
## 技の後の間。その場で相手へ向き直るだけで、次の順番はまだ取らない。反撃できる隙。
## 横歩きのある敵と、兵の前に詰まった仲間は、少し立ち止まってから、待つ間を横へ回りながら過ごす（circle）。

const SETTLE := 0.35  ## 立ち止まる秒

var _time: float = 0.0


func enter(_from: StringName, _params: Dictionary) -> void:
	_time = 0.0


func decide() -> void:
	if brain.get_wait() <= 0.0:
		machine.request(EnemyBase.CHASE)
	elif _time >= SETTLE and (looks.has_clip(&"strafe_l") or _is_crowding()):
		machine.request(EnemyBase.CIRCLE)


func physics_update(delta: float) -> void:
	_time += delta
	motor.stand(delta, brain.get_direction())


func _is_crowding() -> bool:
	var director := enemy.get_director()
	return director != null and director.crowds_front(enemy)


func can_leave() -> bool:
	return true


func can_guard() -> bool:
	return true
