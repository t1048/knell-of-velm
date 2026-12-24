extends EnemyState
## 灯持ちの間合い: 6〜14 m で立って投げ、近づかれると相手を向いたまま下がる。待つ間もここにいる（circle は使わない）。
## 下がる先はナビの面で選ぶので、縁から落ちず、壁に張り付かない。どこへも下がれなければ、踏み込んで提灯を振る。

const REACHED := 0.8  ## 最後に見た場所に着いたとみなす距離 m
const FAR_MARGIN := 1.0  ## 間合いの外側から、これだけ内へ入って止まる m
const RUN_MARGIN := 3.0  ## 間合いの外側から、これより離れていれば走る m
const EASE := 1.0  ## 下がり始めたら、間合いの内側からこれだけ離れるまで下がる m
const PEEK := 1.5  ## 近くで見えなくなった相手を、これだけ待ってから回り込む 秒
const CHOOSE := 0.25  ## 下がる向きを選び直す間隔 秒
const STEP := 1.3  ## 下がる先を調べる距離 m
const BACK: Array[float] = [0.0, 25.0, -25.0, 45.0, -45.0]  ## 相手と反対の向きからの角度。後ろ歩きのまま下がれる範囲
const SIDE: Array[float] = [85.0, -85.0, 115.0, -115.0]  ## 後ろが塞がっているときに、横へ抜ける向き
const SLIP := 2.4  ## 相手がこれより近ければ、背を向けて横へ抜けない m
const SHIFT_TIME := 1.1  ## 仲間が前にいるとき、横へ歩く秒

var _backing: bool = false
var _wait: float = 0.0
var _way: Vector3  ## 今選んでいる向き。ZERO なら下がれない
var _turned: bool = false  ## _way が横へ抜ける向きか
var _shift: float = 0.0
var _side: float = 1.0

var _bearer: BearerBrain:
	get:
		return brain as BearerBrain


func enter(_from: StringName, _params: Dictionary) -> void:
	_backing = false
	_wait = 0.0
	_shift = 0.0


func exit(to: StringName) -> void:
	_bearer.set_cornered(false)
	if to != EnemyBase.ATTACK:
		brain.drop_turn()


func decide() -> void:
	if brain.is_lost():
		brain.drop_turn()
		if brain.get_distance() <= REACHED or motor.is_stuck(1.0):
			machine.request(EnemyBase.SEARCH)
		return
	if brain.is_turn_stale() or _bearer.is_plan_spoiled():
		brain.drop_turn()
	if brain.take_turn():
		brain.try_attack()


func physics_update(delta: float) -> void:
	var distance := brain.get_distance()
	var toward := brain.get_direction()
	var keep := data.keep_distance
	var plan := brain.get_plan()
	_backing = distance < (keep.x + EASE if _backing else keep.x)
	_shift = maxf(_shift - delta, 0.0)
	if not _backing:
		_bearer.set_cornered(false)
	if _bearer.get_unseen() > tuning.memory_time:
		if distance > keep.x or _bearer.get_unseen() > PEEK:
			_approach(distance, delta)
		else:
			motor.stand(delta, toward)
	elif distance > keep.y - FAR_MARGIN:
		_approach(distance, delta)
	elif plan != null and plan.id == BearerBrain.SWING:
		motor.go_to(brain.get_known_position(), get_walk_speed(), delta)
	elif _backing:
		_back_off(-toward, distance, delta)
	elif _shift > 0.0 or brain.get_wait() <= 0.0 and not _bearer.is_lane_open():
		_step_aside(toward, delta)
	else:
		motor.stand(delta, toward)


func can_leave() -> bool:
	return true


func _approach(distance: float, delta: float) -> void:
	motor.go_to(brain.get_known_position(),
			get_run_speed() if distance > data.keep_distance.y + RUN_MARGIN else get_walk_speed(), delta)


func _back_off(away: Vector3, distance: float, delta: float) -> void:
	_wait -= delta
	if _wait <= 0.0 or motor.is_stuck(0.2):
		_wait = CHOOSE if not _turned else CHOOSE * 3.0
		_way = _find_way(away, BACK)
		_turned = _way == Vector3.ZERO
		if _turned and distance > SLIP:
			_way = _find_way(away, SIDE)
	_bearer.set_cornered(_turned)
	if _way == Vector3.ZERO:
		motor.stand(delta, -away)
	elif _turned:
		motor.steer(_way, get_walk_speed(), delta)
	else:
		motor.slide(_way, get_walk_speed(), -away, delta)


## 仲間か柱が玉の道を塞いでいる。横へ少し歩いて、道を空ける。
func _step_aside(toward: Vector3, delta: float) -> void:
	if _shift <= 0.0 or motor.is_stuck(0.2):
		_shift = SHIFT_TIME
		_side = -_side if motor.is_stuck(0.2) or randf() < 0.3 else _side
		_way = _find_way(toward, [_side * 80.0, _side * -80.0, _side * 50.0, _side * -50.0])
		_side = signf(toward.signed_angle_to(_way, Vector3.UP)) if _way != Vector3.ZERO else _side
	if _way == Vector3.ZERO:
		motor.stand(delta, toward)
	else:
		motor.steer(_way, get_walk_speed(), delta)


## base からの角度の並びを前から順に見て、STEP 先まで歩ける向きを返す。無ければ ZERO。
func _find_way(base: Vector3, angles: Array[float]) -> Vector3:
	for angle: float in angles:
		var way := base.rotated(Vector3.UP, deg_to_rad(angle))
		if motor.can_walk(way, STEP):
			return way
	return Vector3.ZERO
