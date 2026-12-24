class_name PlayerMotor
extends Node
## 主人公の移動・重力・段差・着地（combat.md 4 章）。Player の子。値は data/player.json。
## 状態が physics_update の中で drive・push・lunge・shove・drift のどれか 1 つを呼び、体が動いた後に Player が after_move を呼ぶ。

signal landed(height: float)  ## 足が着いた。height は、床を離れてからのいちばん高い所との差 m

const STEP_MASK := 0b11  ## 段差として上る物: world と world_low
const PROBE_INSET := 0.04  ## 段の縁から、これだけ奥の高さを段の高さとする m
const SKIN := 0.02  ## 段の高さの測り誤差の余裕 m
const HUG_SPEED := 8.0  ## 段を下りるとき、床へ寄せる速さの上限 m/s
const SMOOTH_TIME := 0.07  ## 段差で跳んだ高さを、見た目だけ遅らせてならす時定数 秒
const WEDGE_TIME := 0.25  ## 空中のまま動けない（急な坂の谷など）とき、これだけ待って床の扱いにする
const WEDGE_PRESS := 2.0  ## その間、下へ押す速さ m/s
const NUDGE_TIME := 0.12  ## 見た目のずれを入れる・戻す秒
const EDGE_MARGIN := 0.05  ## 縁までの余裕 m
const EASY_DROP := 0.6  ## 下りても傷を負わず、勢いも切らない段の高さ m（水路の縁など）
const STILL := 0.002  ## 1 刻みの高さの変化がこれ未満なら、落ちていない m

var _body: Player
var _tuning: PlayerTuning
var _min_floor_y: float = 0.0  ## 歩ける床の法線の y の下限

var _grounded: bool = true
var _wedged: bool = false
var _climbed: bool = false  ## この刻みに段を上った
var _gap: float = 0.0  ## 段を下りる途中の、床までの高さ
var _floor_y: float = 0.0  ## 最後に床へ着いていた高さ。段の高さはここから測る
var _top_y: float = 0.0
var _air_time: float = 0.0
var _still_time: float = 0.0
var _last_position: Vector3
var _offset: float = 0.0  ## 見た目の高さのずれ
var _nudge: Vector3  ## 物に手を合わせるための、見た目だけのずれ（体から見た向き）
var _nudge_wanted: Vector3
var _nudge_speed: float = 0.0
var _carry: Vector3  ## 攻撃に入ったときの勢い
var _shove: Vector3  ## 攻撃に押されて進む向きと距離
var _shove_time: float = 0.0
var _shove_length: float = 0.0


func setup(body: Player) -> void:
	_body = body
	_tuning = DataDB.get_player()
	var limit := deg_to_rad(_tuning.slope_angle)
	_min_floor_y = cos(limit) - 0.001
	body.floor_max_angle = limit
	body.floor_snap_length = _tuning.step_height
	body.floor_constant_speed = true
	reset()


## 瞬間移動の後。
func reset() -> void:
	_body.velocity = Vector3.ZERO
	_grounded = true
	_wedged = false
	_climbed = false
	_gap = 0.0
	_floor_y = _body.global_position.y
	_top_y = _floor_y
	_air_time = 0.0
	_still_time = 0.0
	_last_position = _body.global_position
	_offset = 0.0
	_nudge = Vector3.ZERO
	_nudge_wanted = Vector3.ZERO
	_shove_length = 0.0
	_show_offset()


## 段を上り下りする途中も true。
func is_grounded() -> bool:
	return _grounded


func get_air_time() -> float:
	return _air_time


## 足場がないとみなすか。段差や坂で一瞬浮いただけ（fall_delay 秒まで）なら false。
func is_airborne() -> bool:
	return _air_time >= _tuning.fall_delay


## 歩き・走り。水平の速度を wanted へ近づける。止まるときは ZERO。
func drive(wanted: Vector3, delta: float) -> void:
	_body.move_toward_velocity(wanted, _tuning.acceleration, _tuning.deceleration, delta)
	_finish(delta)


## 回避など、進む距離が決まっている動き。
func push(velocity: Vector3, delta: float) -> void:
	_body.velocity.x = velocity.x
	_body.velocity.z = velocity.z
	_finish(delta)


## 今の速さから止まるまでに通る所に、床が続いているか。上れる段・下りてよい段（EASY_DROP）・歩ける坂の分までの上り下りは、続いているとみなす。
func can_stop_before_edge(direction: Vector3, speed: float, delta: float) -> bool:
	var reach := speed * speed / (2.0 * _tuning.deceleration) + speed * delta + EDGE_MARGIN
	var slope := reach * tan(_body.floor_max_angle)
	var at := _body.global_position + direction * reach
	return not _cast_ray(at + Vector3.UP * (slope + _tuning.step_height), at + Vector3.DOWN * (slope + EASY_DROP)).is_empty()


## 攻撃の始まり。今の勢いを覚え、lunge が減速しながら使い切る（走りから急に止まらない）。
func start_lunge() -> void:
	_carry = Vector3(_body.velocity.x, 0.0, _body.velocity.z)


## 技の前進（data の lunge）。toward がいれば、その keep m 手前で止まる。
func lunge(delta: float, toward: ActorBase, keep: float) -> void:
	_carry = _carry.move_toward(Vector3.ZERO, _tuning.deceleration * delta)
	_body.apply_lunge(delta, toward, keep)
	var speed := _carry.length()
	if speed > Vector2(_body.velocity.x, _body.velocity.z).length():
		if toward != null:
			var gap := toward.global_position - _body.global_position
			gap.y = 0.0
			speed = minf(speed, maxf(gap.length() - keep, 0.0) / delta)
		_body.velocity.x = _carry.normalized().x * speed
		_body.velocity.z = _carry.normalized().z * speed
	_finish(delta)


## 攻撃に押される始まり。push は x = 距離 m、y = 進み切るまでの秒。今の勢いは消える。
func start_shove(direction: Vector3, push_by: Vector2) -> void:
	_shove = Vector3(direction.x, 0.0, direction.z).normalized() * push_by.x
	_shove_time = 0.0
	_shove_length = push_by.y


## 押された分を、始めを速く、だんだん遅く進む。進み切ったら止まる。
func shove(delta: float) -> void:
	if _shove_time >= _shove_length:
		drive(Vector3.ZERO, delta)
		return
	var before := ease(_shove_time / _shove_length, 0.4)
	_shove_time = minf(_shove_time + delta, _shove_length)
	push(_shove * (ease(_shove_time / _shove_length, 0.4) - before) / delta, delta)


## 落下。離れたときの勢いのまま進む。
func drift(delta: float) -> void:
	_finish(delta)


func _finish(delta: float) -> void:
	_climbed = false
	if not _grounded:
		_body.apply_gravity(_tuning.gravity, _tuning.max_fall_speed, delta)
	elif _wedged:
		_body.velocity.y = -WEDGE_PRESS
	else:
		_body.velocity.y = -minf(_gap / delta, HUG_SPEED)
		_climb(delta)


## 進む先に step_height 以下の段があれば、縁をまたげる高さまで体を上げる。
## カプセルの底は丸いので、1 段を 2〜5 刻みかけて越える。
func _climb(delta: float) -> void:
	var motion := Vector3(_body.velocity.x, 0.0, _body.velocity.z) * delta
	if motion.length_squared() < 0.000001:
		return
	var hit := _body.move_and_collide(motion, true, 0.001, false, 4)
	if hit == null:
		return
	for index: int in hit.get_collision_count():
		var normal := hit.get_normal(index)
		if normal.y >= _min_floor_y or normal.y < -0.1:
			continue
		var into := Vector3(-normal.x, 0.0, -normal.z).normalized()
		var top := _find_step_top(hit.get_position(index) + into * PROBE_INSET)
		if top > _body.global_position.y and _try_lift(top - _body.global_position.y + SKIN, motion):
			return


## 上れる段の上面の高さ。無ければ -INF。
func _find_step_top(at: Vector3) -> float:
	var highest := _floor_y + _tuning.step_height + SKIN
	var hit := _cast_ray(Vector3(at.x, highest, at.z), Vector3(at.x, _floor_y, at.z))
	if hit.is_empty() or (hit["normal"] as Vector3).y < _min_floor_y:
		return -INF
	return (hit["position"] as Vector3).y


## 頭と前が空いていれば、進んだ先で縁に触れる高さまで上げる。
func _try_lift(lift: float, motion: Vector3) -> bool:
	var from := _body.global_transform
	var raised := from.translated(Vector3.UP * lift)
	if _body.test_move(from, Vector3.UP * lift) or _body.test_move(raised, motion):
		return false
	var drop := KinematicCollision3D.new()
	var rise := lift
	if _body.test_move(raised.translated(motion), Vector3.DOWN * lift, drop):
		rise -= drop.get_travel().length()
	if rise > 0.0:
		_body.global_position.y += rise + 0.002
		_body.velocity.y = 0.0
		_climbed = true
	return true


## 体を動かさず、見た目だけをワールドの offset へ短い時間でずらす。ZERO で戻る。
func set_nudge(offset: Vector3) -> void:
	_nudge_wanted = _body.global_basis.inverse() * offset
	_nudge_speed = _nudge.distance_to(_nudge_wanted) / NUDGE_TIME


## 体の move_and_slide の後に 1 回。床にいるかを決め、着地を知らせる。
func after_move(delta: float) -> void:
	var position := _body.global_position
	var moved := position - _last_position
	_last_position = position
	var was := _grounded
	_gap = 0.0
	_nudge = _nudge.move_toward(_nudge_wanted, _nudge_speed * delta)
	if _body.is_on_floor():
		_grounded = true
		_wedged = false
		_floor_y = position.y
	elif _wedged:
		_wedged = absf(moved.y) < STILL
		_grounded = _wedged
	else:
		_grounded = _climbed or (was and _find_floor_below(position))
		_check_wedge(moved.y, delta)
	if _grounded:
		var height := _top_y - position.y
		_top_y = position.y
		_air_time = 0.0
		if was:
			_smooth(moved - _body.get_platform_velocity() * delta, delta)  # 昇降機に乗っている分は、段でない
		else:
			_offset = 0.0
			_show_offset()
			landed.emit(maxf(height, 0.0))
	else:
		_air_time += delta
		_top_y = maxf(_top_y, position.y)
		_offset *= exp(-delta / SMOOTH_TIME)
		_show_offset()


## 段を下りる途中か。体の真下の step_height 以内に歩ける床があれば、落ちたことにしない。
func _find_floor_below(position: Vector3) -> bool:
	var reach := _tuning.step_height + SKIN
	var hit := _cast_ray(position + Vector3.UP * reach, position + Vector3.DOWN * reach)
	if hit.is_empty() or (hit["normal"] as Vector3).y < _min_floor_y:
		return false
	_gap = maxf(position.y - (hit["position"] as Vector3).y, 0.0)
	return true


func _check_wedge(moved_y: float, delta: float) -> void:
	_still_time = _still_time + delta if not _grounded and absf(moved_y) < STILL else 0.0
	if _still_time >= WEDGE_TIME:
		_still_time = 0.0
		_wedged = true
		_grounded = true
		_floor_y = _body.global_position.y


func _cast_ray(from: Vector3, to: Vector3) -> Dictionary:
	var query := PhysicsRayQueryParameters3D.create(from, to, STEP_MASK, [_body.get_rid()])
	return _body.get_world_3d().direct_space_state.intersect_ray(query)


## 体は 1 刻みで段の高さへ移る。坂では説明できない高さの変化だけを、見た目で遅らせてならす。
func _smooth(moved: Vector3, delta: float) -> void:
	var slope := Vector2(moved.x, moved.z).length() * tan(_body.floor_max_angle) + STILL
	_offset -= moved.y - clampf(moved.y, -slope, slope)
	_offset = clampf(_offset * exp(-delta / SMOOTH_TIME), -_tuning.step_height, _tuning.step_height)
	_show_offset()


func _show_offset() -> void:
	_body.get_anim().position = _nudge + Vector3.UP * _offset
