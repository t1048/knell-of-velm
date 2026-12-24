extends EnemyState
## 気づいて、声を上げながら向き直る。主人公に、見つかったことを知らせる間。

var _time: float = 0.0


func enter(_from: StringName, _params: Dictionary) -> void:
	_time = 0.0
	enemy.speak("alert")


func decide() -> void:
	if _time >= tuning.alert_time - TIME_EPSILON:
		machine.request(EnemyBase.CHASE)


func physics_update(delta: float) -> void:
	_time += delta
	motor.stand(delta, brain.get_direction())


func can_leave() -> bool:
	return true
