extends EnemyState
## 軽い攻撃の連打から抜ける（combat.md 12 章）。値は data/enemies.json の break_away。
## 跳ぶ種類は、相手を向いたまま後ろへ跳びのき、着いてから返す。跳ぶ場所が無ければ、その場で近い間合いの技を返す。
## 盾の種類（distance が 0）は、盾を上げて次の正面の軽攻撃を必ず受ける。返すのは guard_hit。

const CLIP := &"evade_b"
const STAND_IN := &"hit_light"  ## CLIP の無い体
const AIR := Vector2(0.08, 0.38)  ## CLIP の、足が床を離れている間 秒。体はこの間だけ進む
const TURN_SPEED := 540.0  ## 跳んでいる間の、相手への向き直り 度/秒
const ANGLES: Array[float] = [0.0, 25.0, -25.0, 45.0, -45.0]  ## 相手と反対の向きからの角度。後ろへ跳ぶクリップのまま使える範囲
const PROBES := 4  ## 跳ぶ先までの床を調べる点の数
const CROWD := 0.6  ## 仲間がこれより近くにいる向きは、ほかに無いときだけ使う m

var _plan: BreakAwayData
var _time: float = 0.0
var _braces: bool = false
var _way: Vector3  ## 跳ぶ向き。ZERO なら跳ばない


func enter(_from: StringName, _params: Dictionary) -> void:
	_plan = data.break_away
	_time = 0.0
	_braces = _plan.distance <= 0.0
	_way = Vector3.ZERO if _braces else _find_way()
	if _braces:
		enemy.get_anim().play_loop(EnemyGuard.READY, 1.0, 0.1)
	elif _way != Vector3.ZERO:
		enemy.get_anim().play_clip(CLIP if enemy.get_anim().has_clip(CLIP) else STAND_IN, 0.05)
	enemy.speak("alert")


func decide() -> void:
	if _braces:
		if _time >= _plan.time - TIME_EPSILON:
			resume()
	elif _way == Vector3.ZERO or _time >= _plan.time - TIME_EPSILON and motor.is_grounded():
		if not brain.answer(_way == Vector3.ZERO):
			resume()


func physics_update(delta: float) -> void:
	var before := clampf(_time, AIR.x, AIR.y)
	_time += delta
	if _way == Vector3.ZERO:
		motor.stand(delta, brain.get_direction())
		return
	enemy.turn_toward(brain.get_direction(), TURN_SPEED, delta)
	motor.hop(_way * _plan.distance * (clampf(_time, AIR.x, AIR.y) - before) / (AIR.y - AIR.x) / delta, delta)


func uses_gait() -> bool:
	return false


func is_breaking_away() -> bool:
	return true


func can_guard() -> bool:
	return _braces


func must_guard() -> bool:
	return _braces


## 歩ける面が続く向き。仲間のいない向きを先に選ぶ。無ければ ZERO。
func _find_way() -> Vector3:
	var director := enemy.get_director()
	var crowded := Vector3.ZERO
	for angle: float in ANGLES:
		var way := (-brain.get_direction()).rotated(Vector3.UP, deg_to_rad(angle))
		if not motor.can_walk(way, _plan.distance, PROBES):
			continue
		if director == null or not director.blocks_lane(enemy, enemy.global_position + way * _plan.distance, CROWD):
			return way
		if crowded == Vector3.ZERO:
			crowded = way
	return crowded
