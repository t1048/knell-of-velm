extends EnemyState
## ひるみ。当て直されるたびに始めからやり直す。軽い攻撃で続けてひるんだら、途中から evade へ移る。params: hit … HitData。

const DELAY := Vector2(0.2, 0.5)  ## ひるんだ後、次に攻めるまでの最短 秒
const GUARD_AT := 0.3  ## 盾を構え直す時刻 秒。軽攻撃の連打で固まり続けないように

var _time: float = 0.0
var _breaks: bool = false  ## 今回のひるみの途中で、連打から抜けるか


func enter(_from: StringName, params: Dictionary) -> void:
	var hit: HitData = params["hit"]
	_time = 0.0
	_breaks = enemy.is_cornered_by_hits()
	enemy.get_anim().play_clip(&"hit_light", 0.05)
	motor.start_shove(hit.direction,
			tuning.push_light if hit.weight == Defs.HitWeight.LIGHT else tuning.push_heavy)


func decide() -> void:
	if _breaks and _time >= data.break_away.at - TIME_EPSILON and enemy.can_break_away():
		machine.force(EnemyBase.EVADE)
	elif _time >= looks.get_length(&"hit_light") - TIME_EPSILON:
		brain.delay_attack(randf_range(DELAY.x, DELAY.y))
		resume()


func physics_update(delta: float) -> void:
	_time += delta
	motor.shove(delta)


func uses_gait() -> bool:
	return false


func can_guard() -> bool:
	return _time >= GUARD_AT
