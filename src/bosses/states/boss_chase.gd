extends BossState
## 戦いの基本の状態。技を 1 つ決め、届く所まで寄って出す。決まっていない間は間合いを保つ。

const HYSTERESIS := 1.2  ## 走りと歩きの切り替えを行き来しない幅 m
const BLOCKED := 0.8  ## 寄ろうとしてこれだけ進めなければ、阻まれているとみなす 秒
const STOP_SHARE := 0.8  ## 技の range の上限の、この割合まで寄る

var _running: bool = false


func enter(_from: StringName, _params: Dictionary) -> void:
	_running = brain.get_distance() > data.run_beyond


func exit(to: StringName) -> void:
	if to != EnemyBase.ATTACK:
		brain.drop_turn()


func decide() -> void:
	if enemy.get_target() == null:
		machine.request(EnemyBase.RETURN)
		return
	if motor.is_stuck(BLOCKED):
		(brain as BossBrain).strike_from_here()
		return
	if brain.is_turn_stale():
		brain.drop_turn()  # 届かない技にこだわらず、今の間合いで選び直す
	if brain.take_turn():
		brain.try_attack()


func physics_update(delta: float) -> void:
	var plan := brain.get_plan()
	if plan == null:
		prowl(delta)
		return
	var distance := brain.get_distance()
	if distance < plan.range.x:
		prowl(delta)  # 近すぎる。横へ開いて間を取る
		return
	if distance <= maxf(plan.range.y * STOP_SHARE, plan.range.x):
		motor.stand(delta, brain.get_direction())
		return
	_running = distance > (data.run_beyond - HYSTERESIS if _running else data.run_beyond)
	motor.go_to(brain.get_known_position(), get_run_speed() if _running else get_walk_speed(), delta)


func can_leave() -> bool:
	return true
