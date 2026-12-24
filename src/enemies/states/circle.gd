extends EnemyState
## 攻める順番を待つ。間合いを保ち、仲間と角度を空けながら、相手の周りを歩いては止まる。
## 横歩きのクリップが無い敵は、進むほうを向いて歩き、止まって相手へ向き直る。

const WALK_TIME := Vector2(0.9, 1.8)
const STAND_TIME := Vector2(0.5, 1.2)
const CROWDED := 15.0  ## 隣と詰まっている角度がこれを超えたら、空いたほうへ動く 度
const TURN_BACK := 0.35  ## 前と逆へ回り始める確率
const SIDE_PUSH := 0.8  ## 間合いの真ん中へ戻る強さ。横へ歩く強さを 1 とする
const BACK_PUSH := 2.0  ## 間合いの内側に入られたとき。まず離れる
const FAR := 1.2  ## 間合いの外へこれだけ離れたら追う m

var _side: float = 1.0 if randf() < 0.5 else -1.0  ## 1 = 上から見て左回り
var _walking: bool = false
var _time: float = 0.0


func enter(_from: StringName, _params: Dictionary) -> void:
	if randf() < TURN_BACK:
		_side = -_side
	# 横歩きのある敵は、すぐ回り始める（待つ時間が短いので、立っているだけになるのを防ぐ）。
	_walking = looks.has_clip(&"strafe_l")
	_time = randf_range(WALK_TIME.x, WALK_TIME.y) if _walking else randf_range(STAND_TIME.x, STAND_TIME.y) * 0.5


func decide() -> void:
	if brain.is_lost() or brain.get_distance() > brain.get_ring().y + FAR:
		machine.request(EnemyBase.CHASE)
	elif brain.take_turn():
		machine.request(EnemyBase.CHASE)


func physics_update(delta: float) -> void:
	var ring := brain.get_ring()
	var distance := brain.get_distance()
	var toward := brain.get_direction()
	var strafes := looks.has_clip(&"strafe_l")
	var director := enemy.get_director()
	var gap := director.get_spread(enemy) if director != null else 0.0
	var push := gap * data.spread_share
	_time -= delta
	if _time <= 0.0:
		_walking = not _walking
		var span := WALK_TIME if _walking else STAND_TIME
		_time = randf_range(span.x, span.y)
	var crowded := absf(push) > CROWDED
	if crowded:
		_side = signf(push)
		_walking = true
	elif absf(gap) > CROWDED:
		_side = signf(gap)  # 自分からは詰めない。民が横にいれば、その間に残る
	if motor.is_stuck():
		_side = -_side
		_walking = false
		_time = STAND_TIME.x
	# 背を向けて離れないよう、横歩きの無い敵は、近い間は立って向き合う。詰まっているときだけ、横へ抜けて場所を空ける。
	if not _walking or distance < ring.x * 0.85 and not strafes and not crowded:
		motor.stand(delta, toward)
		return
	var out := -toward
	var radial := clampf((ring.x + ring.y) * 0.5 - distance, -1.0, 1.0)
	var way := (out.rotated(Vector3.UP, _side * PI * 0.5) + out * radial * (BACK_PUSH if strafes and distance < ring.x else SIDE_PUSH)).normalized()
	if strafes:
		motor.slide(way, get_walk_speed(), toward, delta)
	else:
		motor.steer(way, get_walk_speed(), delta)


func can_leave() -> bool:
	return true


func can_guard() -> bool:
	return true
