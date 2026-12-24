class_name BossState
extends EnemyState
## ボスの状態の土台。技を選んでいない間の動き（間合いを保って横へ歩く）を持つ。

const SLACK := 0.5  ## 保つ間合いの外へ、これだけ出たら寄る m
const TIME := Vector2(0.7, 1.6)  ## 横へ歩く、または立ち止まる秒
const STAND_SHARE := 0.35  ## 立ち止まる割合
const FLIP_REST := 0.6  ## 引っかかって向きを替えてから、また替えるまで 秒

var boss: BossBase:
	get:
		return actor as BossBase

var _side: float = 1.0
var _standing: bool = false
var _left: float = 0.0


## 間合いを保つ。近すぎれば横へ開き、遠ければ歩いて寄る。背は向けない。
func prowl(delta: float) -> void:
	var distance := brain.get_distance()
	var toward := brain.get_direction()
	var keep := data.keep_distance
	_left -= delta
	if _left <= 0.0:
		_left = randf_range(TIME.x, TIME.y)
		_side = 1.0 if randf() < 0.5 else -1.0
		_standing = randf() < STAND_SHARE
	if motor.is_stuck() and _left < TIME.y:
		_side = -_side
		_left = TIME.y + FLIP_REST  # 戻り始めるまでの間に、また向きを替えない
	if distance > keep.y + SLACK:
		motor.go_to(brain.get_known_position(), get_walk_speed(), delta)
	elif not looks.has_clip(&"strafe_l") or _standing and distance >= keep.x:
		motor.stand(delta, toward)
	else:
		var out := -toward
		var radial := clampf((keep.x + keep.y) * 0.5 - distance, -1.0, 1.0) * 0.5
		motor.slide((out.rotated(Vector3.UP, _side * PI * 0.5) + out * radial).normalized(),
				get_walk_speed(), toward, delta)
