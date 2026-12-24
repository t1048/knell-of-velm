extends EnemyState
## 寄る。遠ければ走り、近ければ歩く。近づいたら攻める順番を取り、取れれば技の届く所まで、取れなければ間合いの外で circle へ。

const HYSTERESIS := 1.2  ## 走りと歩きの切り替えを行き来しない幅 m
const WEAVE_TIME := 2.1  ## よろめきの 1 周 秒
const STOP_SHARE := 0.85  ## 技の range の上限の、この割合まで寄る
const SPREAD_LIMIT := 50.0  ## 仲間と違う向きから寄るために、道を曲げる角度の上限 度
const NEAR := 2.0  ## これより近ければ、まっすぐ寄る m
const HURRY := 0.8  ## 間合いを保つ敵は、順番を取ってからこの秒で届かなければ、走って踏み込む（横へ逃げ続ける相手に追いつく）
const REACHED := 0.8  ## 最後に見た場所に着いたとみなす距離 m

var _running: bool = false
var _weave: float = 0.0


func enter(_from: StringName, _params: Dictionary) -> void:
	_running = brain.get_distance() > data.run_beyond
	_weave = randf() * TAU


func exit(to: StringName) -> void:
	if to != EnemyBase.ATTACK:
		brain.drop_turn()


func decide() -> void:
	var distance := brain.get_distance()
	if brain.is_lost():
		brain.drop_turn()
		if distance <= REACHED or motor.is_stuck(1.0):
			machine.request(EnemyBase.SEARCH)
		return
	if brain.is_turn_stale():
		brain.rest()  # 離れていても返す。持ったままだと、近くの仲間が攻められない
		if distance <= tuning.approach_range:
			machine.request(EnemyBase.CIRCLE)
	elif distance <= tuning.approach_range and brain.take_turn():
		brain.try_attack()
	elif distance <= brain.get_ring().y:
		machine.request(EnemyBase.CIRCLE)


func physics_update(delta: float) -> void:
	var distance := brain.get_distance()
	var plan := brain.get_plan()
	var goal := brain.get_known_position()
	if plan != null:
		var stop := maxf(plan.range.y * STOP_SHARE, plan.range.x)
		if distance <= stop:
			_hold(plan, distance, delta)
			return
		goal = _spread_goal(goal, distance, stop)
	_running = distance > (data.run_beyond - HYSTERESIS if _running else data.run_beyond) \
			or data.keep_distance.x > 0.0 and brain.get_plan_time() > HURRY
	_weave += delta / WEAVE_TIME * TAU
	if _running:
		motor.go_to(goal, get_run_speed(), delta)
	else:
		# よろめき: 向きが揺れ、足を引きずるたびに速さも揺れる。
		var surge := 1.0 + 0.012 * data.weave * sin(_weave * 2.0)
		motor.go_to(goal, get_walk_speed() * surge, delta, sin(_weave) * data.weave)


func can_leave() -> bool:
	return true


## 届く所まで来た。向き直って待つ。近づかれすぎたら、下がれる敵は下がる。
func _hold(plan: MoveData, distance: float, delta: float) -> void:
	var toward := brain.get_direction()
	if distance < plan.range.x and looks.has_clip(&"walk_b"):
		motor.slide(-toward, get_walk_speed(), toward, delta)
	else:
		motor.stand(delta, toward)


## 仲間と詰まっていれば、相手の周りの空いた角度から寄る。
func _spread_goal(target: Vector3, distance: float, stop: float) -> Vector3:
	var director := enemy.get_director()
	if director == null or distance < NEAR and not director.crowds_front(enemy):
		return target
	var out := (-brain.get_direction()).rotated(Vector3.UP,
			deg_to_rad(clampf(director.get_spread(enemy) * data.spread_share, -SPREAD_LIMIT, SPREAD_LIMIT)))
	return target + out * stop


func can_guard() -> bool:
	return true
