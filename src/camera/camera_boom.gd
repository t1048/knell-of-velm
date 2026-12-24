class_name CameraBoom
extends RefCounted
## カメラを支える腕。注視点から後ろへ球で探り、壁・柱・天井の手前に置く（combat.md 10 章）。
## 遮る物（レイヤー world）があれば即座に縮み、無くなれば少し待ってからゆっくり伸びる。
## 今の動きのまま foresee_time の間に当たる壁には、前もって縮み始める（角や門を曲がるときに画面が飛ばない）。
## 向きを変えた直後は注視点の動きが遅れるので、体の今の速さで進み、見る向きがこのまま止まる場合も見る。

const WALL_MASK := 0b1
const FORESEE_STEPS := 5
const SKIN := 0.05  ## 注視点を、触れた板からこれだけ離す m。触れたままだと、そこから先を探れず、腕の長さが 0 になる
const SAME_WAY := 0.15  ## 2 通りの先読みの行き先がこれより近ければ、1 回で済ませる m
const SAME_TURN := 0.05  ## 同じく、向きの違い（ラジアン）
const MOVING := 0.05  ## これより遅い動きでは先を見ない（m/s、rad/s）

var _tuning: CameraTuning
var _query := PhysicsShapeQueryParameters3D.new()
var _space: PhysicsDirectSpaceState3D
var _length := CameraSpring.new()
var _wait: float = 0.0


func _init(tuning: CameraTuning) -> void:
	_tuning = tuning
	var ball := SphereShape3D.new()
	ball.radius = tuning.probe_radius
	_query.shape = ball
	_query.collision_mask = WALL_MASK


## 次の update で、壁までの距離いっぱいに置く。
func reset() -> void:
	_length.jump(INF)
	_wait = 0.0


## カメラの姿勢を返す。anchor は体の中の必ず空いている点、pivot は注視点、view は見る向き、reach は望む距離。
## drift は注視点の速度 m/s、heading は体の速度 m/s、turn は見る向きの横の回転 rad/s。
func update(space: PhysicsDirectSpaceState3D, anchor: Vector3, pivot: Vector3, view: Basis, reach: float,
		drift: Vector3, heading: Vector3, turn: float, delta: float) -> Transform3D:
	_space = space
	pivot = _slide(anchor, pivot)
	var limit := reach * _sweep(pivot, pivot + view.z * reach)
	var pull := 0.0
	if _length.value <= reach:
		pull = _foresee(pivot, view.z, reach, drift, turn)
		if ((heading - drift) * _tuning.foresee_time).length() > SAME_WAY or absf(turn) * _tuning.foresee_time > SAME_TURN:
			pull = maxf(pull, _foresee(pivot, view.z, reach, heading, 0.0))
	_wait += delta
	if pull > 0.0:
		_length.jump(maxf(minf(limit, _length.value - pull * delta), 0.0))
		_wait = 0.0
	elif limit <= _length.value:
		_length.jump(limit)
		if limit < reach - 0.001:
			_wait = 0.0
	elif _wait >= _tuning.return_delay:
		_length.follow(limit, _tuning.return_time / CameraSpring.SETTLE, delta)
	return _lift(pivot, view)


## body から up だけ真上と、back だけ後ろの真上に、球が上がれる高さのうち低いほう m。天井の低い所で、カメラを上げすぎないため。
func get_headroom(space: PhysicsDirectSpaceState3D, body: Vector3, back: Vector3, up: float) -> float:
	_space = space
	var behind := _slide(body, body + back)
	var rise := Vector3.UP * up
	return up * minf(_sweep(body, body + rise), _sweep(behind, behind + rise))


## 注視点を pivot に置いて back へ伸ばすときに、壁までに取れる長さ m。
func get_room(space: PhysicsDirectSpaceState3D, anchor: Vector3, pivot: Vector3, back: Vector3, reach: float) -> float:
	_space = space
	pivot = _slide(anchor, pivot)
	return reach * _sweep(pivot, pivot + back * reach)


## 先の時刻に腕が届く長さを見て、間に合うように縮む速さ m/s。当たらなければ 0。
func _foresee(pivot: Vector3, back: Vector3, reach: float, drift: Vector3, turn: float) -> float:
	if drift.length() < MOVING and absf(turn) < MOVING:
		return 0.0
	var speed := 0.0
	var way := drift * _tuning.foresee_time
	var free := _sweep(pivot, pivot + way)  # 進む道はまっすぐなので、1 回で全部の時刻が分かる
	for step: int in range(1, FORESEE_STEPS + 1):
		var time := _tuning.foresee_time * step / FORESEE_STEPS
		var at := pivot + way * minf(float(step) / FORESEE_STEPS, free)
		var limit := reach * _sweep(at, at + back.rotated(Vector3.UP, turn * time) * reach)
		speed = maxf(speed, (_length.value - limit) / time)
	return speed


## 背中が壁に付くほど近いときは、頭の上へ逃がして少し見下ろす。壁には入れない。
func _lift(pivot: Vector3, view: Basis) -> Transform3D:
	var near := smoothstep(0.0, 1.0, 1.0 - _length.value / _tuning.min_distance)
	if near > 0.0:
		pivot = _slide(pivot, pivot + Vector3.UP * _tuning.near_rise * near)
	var arm := view.z * _length.value
	var at := pivot + arm * _sweep(pivot, pivot + arm)
	return Transform3D(view * Basis(Vector3.RIGHT, deg_to_rad(-_tuning.near_tilt * near)), at)


func _slide(from: Vector3, to: Vector3) -> Vector3:
	var share := _sweep(from, to)
	return to if share >= 1.0 else from.lerp(to, maxf(share - SKIN / from.distance_to(to), 0.0))


## 球を動かせる割合 0〜1。
func _sweep(from: Vector3, to: Vector3) -> float:
	if from.is_equal_approx(to):
		return 1.0
	_query.transform = Transform3D(Basis.IDENTITY, from)
	_query.motion = to - from
	return _space.cast_motion(_query)[0]
