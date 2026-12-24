extends EnemyState
## 体幹が崩れた、または受け流された。stagger_time の間だけ正面の致命を受ける。終わると体幹が全快する。
## params: hit … HitData。受け流されたときは無い。

var _time: float = 0.0


func enter(_from: StringName, params: Dictionary) -> void:
	_time = 0.0
	enemy.get_anim().play_clip(&"stagger", 0.08)
	if params.has("hit"):
		motor.start_shove((params["hit"] as HitData).direction, tuning.push_heavy)
	else:
		motor.start_shove(-enemy.get_facing(), tuning.push_light)


func exit(_to: StringName) -> void:
	enemy.get_poise().restore_full()


func decide() -> void:
	if _time >= data.stagger_time - TIME_EPSILON:
		resume()


func physics_update(delta: float) -> void:
	_time += delta
	motor.shove(delta)


func uses_gait() -> bool:
	return false


func resists_hurt() -> bool:
	return true
