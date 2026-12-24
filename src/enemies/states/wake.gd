extends EnemyState
## 伏せた姿から起き上がる。後ろ半分で相手へ向き直り、終わると追う。途中で当てられるとひるむ。

const TURN_FROM := 0.5  ## クリップの、この割合から向き直る

var _time: float = 0.0


func enter(_from: StringName, _params: Dictionary) -> void:
	_time = 0.0
	enemy.get_anim().play_clip(&"wake", 0.1)


func decide() -> void:
	if _time >= looks.get_length(&"wake") - TIME_EPSILON:
		resume()


func physics_update(delta: float) -> void:
	_time += delta
	var turning := _time >= looks.get_length(&"wake") * TURN_FROM and enemy.is_aggro()
	motor.stand(delta, brain.get_direction() if turning else Vector3.ZERO)


func uses_gait() -> bool:
	return false
