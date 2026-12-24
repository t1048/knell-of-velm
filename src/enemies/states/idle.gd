extends EnemyState
## 持ち場に立つ。気づきは EnemyBrain が見る。

var _voice: float = 0.0


func enter(_from: StringName, _params: Dictionary) -> void:
	_voice = randf_range(tuning.voice_interval.x, tuning.voice_interval.y)


func physics_update(delta: float) -> void:
	motor.stand(delta, -enemy.get_home().basis.z)
	_voice -= delta
	if _voice <= 0.0:
		_voice = randf_range(tuning.voice_interval.x, tuning.voice_interval.y)
		enemy.speak("idle")


func can_notice() -> bool:
	return true


func can_rest() -> bool:
	return true
