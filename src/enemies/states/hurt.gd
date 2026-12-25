extends EnemyState
## ひるみ。当て直されるたびに始めからやり直す。params: hit … HitData。

const DELAY := Vector2(0.2, 0.5)  ## ひるんだ後、次に攻めるまでの最短 秒
const GUARD_AT := 0.3  ## 盾を構え直す時刻 秒。軽攻撃の連打で固まり続けないように

var _time: float = 0.0
var _from_light: bool = false


func enter(_from: StringName, params: Dictionary) -> void:
	var hit: HitData = params["hit"]
	_time = 0.0
	_from_light = hit.weight == Defs.HitWeight.LIGHT
	enemy.get_anim().play_clip(&"hit_light", 0.05)
	motor.start_shove(hit.direction,
			tuning.push_light if _from_light else tuning.push_heavy)


func decide() -> void:
	if _time >= looks.get_length(&"hit_light") - TIME_EPSILON:
		if _from_light and enemy.is_flinch_capped():
			enemy.queue_flinch_counter()
			if enemy.get_state() == EnemyBase.ATTACK:
				return
		brain.delay_attack(randf_range(DELAY.x, DELAY.y))
		resume()


func physics_update(delta: float) -> void:
	_time += delta
	motor.shove(delta)


func uses_gait() -> bool:
	return false


func can_guard() -> bool:
	return _time >= GUARD_AT
