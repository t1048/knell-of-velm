class_name CameraRig
extends Node3D
## 背後から追うカメラ（architecture.md 5.4、combat.md 10 章）。値は data/camera.json。
## 描画のフレームごとに 入力 → ロックオン → 向き → 注視点 → 腕（壁よけ）→ 揺れ の順で 1 回動かす。

const AUTO_EASE := 0.5  ## 背後へ回る速さが上限に届くまでの秒
const AUTO_SLOW := 27.0  ## 背後まで残りこの角度から、回る速さを落とす 度
const HOME := deg_to_rad(0.5)  ## 背後へ戻し終えたとみなす残りの角度
const PITCH_NEAR := 2.0  ## 相手がこれより近くても、上下の角度はこの距離のものとして計算する m

var _target: Player
var _yaw := CameraSpring.new()  ## ラジアン。0 で −Z を向く
var _pitch := CameraSpring.new()  ## ラジアン。見上げるほうが正
var _x := CameraSpring.new()
var _ground := CameraSpring.new()  ## ならした足元の高さ
var _z := CameraSpring.new()
var _height := CameraSpring.new()  ## 注視点の、足元からの高さ
var _range := CameraSpring.new()  ## 壁がないときの距離
var _fov := CameraSpring.new()
var _pivot: Vector3  ## 前のフレームの注視点
var _idle: float = 0.0  ## 視点に触っていない秒
var _auto: float = 0.0  ## 背後へ回る今の速さ 度/秒
var _homing: bool = false  ## 背後へ戻している途中
var _home_yaw: float = 0.0
var _faded: bool = false
var _override: Node3D
var _overriding: bool = false
var _blend_from: Transform3D
var _blend_fov: float = 0.0
var _blend_time: float = 0.0
var _blend_left: float = 0.0

@onready var _tuning := DataDB.get_camera()
@onready var _boom := CameraBoom.new(_tuning)
@onready var _shake := CameraShake.new(_tuning)
@onready var _camera := $Camera as Camera3D
@onready var _lock := $LockOn as LockOnController
@onready var _input := $Input as CameraInput


func _ready() -> void:
	Events.player_spawned.connect(_on_player_spawned)
	Events.player_died.connect(_on_player_died)


func setup(target: Player) -> void:
	_target = target
	_lock.setup(self, target)
	snap_behind()


## 移動入力をワールドの向きへ直す。水平の回転だけ。揺れや演出の影響は受けない。
func get_flat_basis() -> Basis:
	return Basis(Vector3.UP, _yaw.value)


## 復帰・移動の直後。
func snap_behind() -> void:
	if not is_instance_valid(_target):
		return
	_homing = false
	_idle = 0.0
	_auto = 0.0
	_yaw.jump(_get_yaw(_target.get_facing()))
	_pitch.jump(deg_to_rad(_tuning.home_pitch))
	var body := _target.global_position
	_x.jump(body.x)
	_ground.jump(body.y)
	_z.jump(body.z)
	_height.jump(_tuning.height)
	_range.jump(_tuning.distance)
	_fov.jump(_tuning.fov)
	_boom.reset()
	_pivot = Vector3(body.x, body.y + _tuning.height, body.z)
	_place(body, 0.0, 0.0)


## 背後へなめらかに戻す。終わるまで視点の入力は受けない（0.5 秒以内）。
func recenter() -> void:
	if is_instance_valid(_target):
		_homing = true
		_home_yaw = _get_yaw(_target.get_facing())


## strength は 0〜1。
func shake(strength: float, seconds: float) -> void:
	_shake.start(strength, seconds)


## 演出。point の位置と向きへ、blend 秒で移る（Camera3D なら視野角も）。null で戻す。
func set_override(point: Node3D, blend: float = 0.6) -> void:
	_override = point
	_overriding = point != null
	_blend_from = _camera.global_transform
	_blend_fov = _camera.fov
	_blend_time = blend
	_blend_left = blend


func get_camera() -> Camera3D:
	return get_node(^"Camera") as Camera3D


func get_lock_on() -> LockOnController:
	return get_node(^"LockOn") as LockOnController


func _process(delta: float) -> void:
	if not is_instance_valid(_target):
		return
	_input.sample(delta)
	if _input.is_lock_pressed():
		_lock.toggle()
	elif _input.get_flick() != 0:
		_lock.cycle(_input.get_flick())
	_lock.update(delta)
	var body := _target.get_global_transform_interpolated().origin
	var foe := _lock.get_target()
	var yaw := _yaw.value
	if foe != null:
		_aim_at_foe(foe, body, delta)
	elif _homing:
		_aim_home(delta)
	else:
		_aim_free(delta)
	var turn := angle_difference(yaw, _yaw.value) / delta if delta > 0.0 else 0.0
	_x.follow_within(body.x, _tuning.follow_time, _tuning.follow_max, delta)
	_ground.follow_within(body.y, _tuning.rise_time, _tuning.rise_max, delta)
	_z.follow_within(body.z, _tuning.follow_time, _tuning.follow_max, delta)
	_place(body, turn, delta)


# --- 向き ---

func _aim_free(delta: float) -> void:
	var look := _input.get_look(delta)
	if _input.is_looking():
		_idle = 0.0
		_auto = 0.0
	else:
		_idle += delta
		_auto = move_toward(_auto, _get_auto_speed(), _tuning.auto_speed / AUTO_EASE * delta)
	_yaw.jump(wrapf(_yaw.value + deg_to_rad(look.x + _auto * delta), -PI, PI))
	_pitch.jump(clampf(_pitch.value + deg_to_rad(look.y),
			deg_to_rad(_tuning.pitch_limit.x), deg_to_rad(_tuning.pitch_limit.y)))
	_frame(_tuning.distance, _tuning.height, _tuning.fov, delta)


## 走っている間に背後へ回る速さ 度/秒。手前へ走るときは回らない（回り続けて向きを見失うため）。
func _get_auto_speed() -> float:
	if _idle < _tuning.auto_delay or _target.get_move_speed() < _tuning.auto_min_speed:
		return 0.0
	var gap := angle_difference(_yaw.value, _get_yaw(_target.velocity))
	var ease_in := clampf(rad_to_deg(absf(gap)) / AUTO_SLOW, 0.0, 1.0)
	var away := clampf(1.0 + cos(gap), 0.0, 1.0)  # 真横までは 1、真後ろで 0
	return signf(gap) * _tuning.auto_speed * ease_in * away


func _aim_home(delta: float) -> void:
	var pitch := deg_to_rad(_tuning.home_pitch)
	var limit := deg_to_rad(_tuning.recenter_speed)
	_yaw.follow_angle(_home_yaw, _tuning.recenter_time, delta, limit)
	_pitch.follow(pitch, _tuning.recenter_time, delta, limit)
	_frame(_tuning.distance, _tuning.height, _tuning.fov, delta)
	_idle = 0.0
	if absf(angle_difference(_yaw.value, _home_yaw)) < HOME and absf(_pitch.value - pitch) < HOME:
		_homing = false


## 主人公と相手の両方が画面に入る向き。近い相手や、背後へ回った相手へは、ゆっくり向き直る。
func _aim_at_foe(foe: ActorBase, body: Vector3, delta: float) -> void:
	_homing = false
	_idle = 0.0
	_auto = 0.0
	var gap := LockOnController.get_point(foe) - (body + Vector3.UP * _tuning.height)
	var flat := Vector3(gap.x, 0.0, gap.z)
	var limit := deg_to_rad(_tuning.lock_turn_speed)
	var near := smoothstep(_tuning.lock_near.x, _tuning.lock_near.y, flat.length())
	_yaw.follow_angle(_get_yaw(flat), _tuning.lock_turn_time, delta,
			lerpf(deg_to_rad(_tuning.lock_near_speed), limit, near))
	var slope := rad_to_deg(atan2(gap.y, maxf(flat.length(), PITCH_NEAR)))
	var pitch := clampf(_tuning.lock_pitch + slope * _tuning.lock_pitch_ratio,
			_tuning.lock_pitch_limit.x, _tuning.lock_pitch_limit.y)
	_pitch.follow(deg_to_rad(pitch), _tuning.lock_turn_time, delta, limit)
	var boss := foe as BossBase
	var shift := clampf(gap.y * _tuning.lock_height_ratio, -_tuning.lock_height_shift, _tuning.lock_height_shift)
	_frame(_get_boss_distance(boss) if boss != null else _tuning.lock_distance, _tuning.height + shift,
			_tuning.lock_boss_fov if boss != null else _tuning.fov, delta)


func _get_boss_distance(boss: BossBase) -> float:
	var data := boss.get_boss_data()
	if data == null or data.phases.is_empty():
		return _tuning.lock_distance
	return data.phases[clampi(boss.get_phase(), 1, data.phases.size()) - 1].camera_distance


func _frame(distance: float, height: float, fov: float, delta: float) -> void:
	_range.follow(distance, _tuning.range_time, delta)
	_height.follow(height, _tuning.range_time, delta)
	_fov.follow(fov, _tuning.range_time, delta)


## 水平の向き → 横の角度。ラジアン。
func _get_yaw(direction: Vector3) -> float:
	return atan2(-direction.x, -direction.z) if Vector2(direction.x, direction.z).length() > 0.001 else _yaw.value


# --- 置く ---

func _place(body: Vector3, turn: float, delta: float) -> void:
	var pivot := Vector3(_x.value, _ground.value + _height.value, _z.value)
	var drift := (pivot - _pivot) / delta if delta > 0.0 else Vector3.ZERO
	_pivot = pivot
	var view := Basis.from_euler(Vector3(_pitch.value, _yaw.value, 0.0))
	var pose := _boom.update(get_world_3d().direct_space_state, body + Vector3.UP * _tuning.height, pivot, view,
			_range.value, drift, turn, delta)
	var fov := _fov.value
	if _overriding and not is_instance_valid(_override):
		set_override(null)  # 演出の点が先に消えた
	if _overriding:
		pose = _override.global_transform.orthonormalized()
		if _override is Camera3D:
			fov = (_override as Camera3D).fov
	if _blend_left > 0.0:
		_blend_left = maxf(_blend_left - delta, 0.0)
		var done := smoothstep(0.0, 1.0, 1.0 - _blend_left / _blend_time)
		pose = _blend_from.interpolate_with(pose, done)
		fov = lerpf(_blend_fov, fov, done)
	_camera.global_transform = pose * _shake.advance(delta)
	_camera.fov = fov
	_fade(pose.origin.distance_to(body + Vector3.UP * _tuning.height))


## 近すぎるときは主人公を薄くして、前が見えるようにする。
func _fade(distance: float) -> void:
	var clear := (1.0 - _tuning.fade_alpha) * (1.0 - smoothstep(_tuning.fade_distance.x, _tuning.fade_distance.y, distance))
	if clear <= 0.0 and not _faded:
		return
	_faded = clear > 0.0
	for part: Node in _target.get_anim().find_children("*", "GeometryInstance3D", true, false):
		(part as GeometryInstance3D).transparency = clear


func _on_player_spawned(player: Player) -> void:
	if player == _target:
		_lock.release()
		snap_behind()


func _on_player_died(_position: Vector3) -> void:
	_lock.release()
