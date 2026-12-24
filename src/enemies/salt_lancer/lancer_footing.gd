class_name LancerFooting
extends RefCounted
## 塩の槍兵の足: 近づかれたとき、相手を向いたまま間合いの内側まで下がる（combat.md 13 章）。
## 下がる先はナビの面で選ぶので、縁から落ちず、壁に張り付かない。下がれなければ false を返し、LancerBrain が払いを選ぶ。

const EASE := 0.35  ## 下がり始めたら、間合いの内側からこれだけ離れるまで下がる m
const CHOOSE := 0.25  ## 下がる向きを選び直す間隔 秒
const STEP := 1.0  ## 下がる先を調べる距離 m
const PAUSE := 1.0  ## 下がり続けた後、踏みとどまる秒。いつまでも逃げない
const ANGLES: Array[float] = [0.0, 25.0, -25.0, 45.0, -45.0]  ## 相手と反対の向きからの角度。後ろ歩きのまま下がれる範囲

var _enemy: EnemyBase
var _backing: bool = false
var _spent: float = 0.0  ## 続けて下がっている秒
var _pause: float = 0.0
var _choose: float = 0.0
var _way: Vector3


func setup(enemy: EnemyBase) -> void:
	_enemy = enemy


func reset() -> void:
	_backing = false
	_spent = 0.0
	_pause = 0.0
	_choose = 0.0
	_way = Vector3.ZERO


## 間合いの内側に入られていれば下がる。下がったら true（体を動かし終えている）。物理の刻みごとに 1 回。
func retreat(delta: float) -> bool:
	var special := _enemy.get_enemy_data().special
	var inner := _enemy.get_enemy_data().keep_distance.x
	_backing = _enemy.get_brain().get_distance() < (inner + EASE if _backing else inner)
	_pause = maxf(_pause - delta, 0.0)
	if not _backing or _pause > 0.0:
		_spent = maxf(_spent - delta, 0.0)
		return false
	_spent += delta
	if _spent >= special[&"retreat_time"]:
		_spent = 0.0
		_pause = PAUSE
	return step_back(delta)


## 間合いを問わず 1 刻みだけ下がる。下がる先が無ければ、動かずに false。
func step_back(delta: float) -> bool:
	_choose -= delta
	if _choose <= 0.0 or _enemy.get_motor().is_stuck(0.2):
		_choose = CHOOSE
		_way = _find_way()
	if _way == Vector3.ZERO:
		return false
	_enemy.get_motor().slide(_way, _enemy.get_enemy_data().special[&"retreat_speed"],
			_enemy.get_brain().get_direction(), delta)
	return true


## 今、後ろへ下がれるか。
func has_way() -> bool:
	return _find_way() != Vector3.ZERO


func _find_way() -> Vector3:
	var away := -_enemy.get_brain().get_direction()
	for angle: float in ANGLES:
		var way := away.rotated(Vector3.UP, deg_to_rad(angle))
		if _enemy.get_motor().can_walk(way, STEP):
			return way
	return Vector3.ZERO
