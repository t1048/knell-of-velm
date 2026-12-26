extends EnemyState
## 盾で軽攻撃を防いだ反動。この間も盾は効く。防いだときに決めた確率で、盾の陰から打ち返す。
## params: hit … HitData。answers … 連打から抜けるために盾を上げていた（evade）。必ず返す。

const COUNTER_AT := 0.22  ## 反動のこの時刻から打ち返せる 秒
const PUSH_SHARE := 0.4  ## ひるみで押される距離に対する割合

var _time: float = 0.0
var _counters: bool = false
var _answers: bool = false


func enter(_from: StringName, params: Dictionary) -> void:
	_time = 0.0
	_answers = params.get("answers", false)
	_counters = _answers or randf() < data.counter_chance
	enemy.get_anim().play_clip(&"guard_hit", 0.05)
	motor.start_shove((params["hit"] as HitData).direction, tuning.push_light * Vector2(PUSH_SHARE, 1.0))


## 返しの順番だけを取ったまま止められたら、仲間へ返す。
func exit(to: StringName) -> void:
	if to not in [EnemyBase.ATTACK, EnemyBase.CHASE]:
		brain.drop_turn()


func decide() -> void:
	if _counters and _time >= COUNTER_AT and (brain.answer(false) if _answers else brain.counter()):
		return
	if _time >= looks.get_length(&"guard_hit") - TIME_EPSILON:
		resume()


func physics_update(delta: float) -> void:
	_time += delta
	motor.shove(delta)


func uses_gait() -> bool:
	return false


func can_guard() -> bool:
	return true


func must_guard() -> bool:
	return _answers


func is_breaking_away() -> bool:
	return _answers


func shows_guard() -> bool:
	return false  # 盾が押し込まれる動きは、全身のクリップにある
