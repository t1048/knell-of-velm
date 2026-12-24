class_name LockOnController
extends Node
## ロックオンと左右の切替（architecture.md 5.4、combat.md 10 章）。CameraRig の子 LockOn。
## 候補は、グループ lockable に入った生きている ActorBase。カメラの向きは CameraRig が決める。

signal target_changed(target: ActorBase)

const LOCKABLE := &"lockable"
const WALL_MASK := 0b1

var _rig: CameraRig
var _player: Player
var _target: ActorBase
var _engaged: bool = false  ## 対象がいる。消えた相手は null と等しく見えるので、別に覚える
var _hidden: float = 0.0  ## 続けて遮られている秒

@onready var _tuning := DataDB.get_camera()


func setup(rig: CameraRig, player: Player) -> void:
	release()
	_rig = rig
	_player = player


## 描画のフレームごとに、CameraRig が 1 回呼ぶ。外れる規則を調べる。
func update(delta: float) -> void:
	if not _engaged:
		return
	if not is_instance_valid(_target) or not _is_candidate(_target):
		_set_target(_pick(_tuning.lock_next_range, 180.0))  # 倒れた・消えた
		return
	_hidden = 0.0 if _can_see(_target) else _hidden + delta
	if _hidden >= _tuning.lock_lose_time or _get_distance(_target) > _tuning.lock_lose_range:
		release()


## 対象が無ければカメラを背後へ戻す。
func toggle() -> void:
	if is_locked():
		release()
		return
	if _rig == null:
		return
	_set_target(_pick(_tuning.lock_range, _tuning.lock_angle))
	if not _engaged:
		_rig.recenter()


## -1 左、+1 右。画面の横の並びで、いちばん近い相手へ移る。その側にいなければ何もしない。
func cycle(direction: int) -> void:
	if not is_locked() or direction == 0:
		return
	var from := _get_side_angle(_target)
	var best: ActorBase = null
	var best_gap := INF
	for actor: ActorBase in _get_candidates(_tuning.lock_range):
		var side := _get_side_angle(actor)
		var gap := (side - from) * signi(direction)
		if actor != _target and gap > 0.0 and gap < best_gap and absf(side) <= _tuning.lock_switch_angle:
			best = actor
			best_gap = gap
	if best != null:
		_set_target(best)


func release() -> void:
	_set_target(null)


## 無ければ null。
func get_target() -> ActorBase:
	return _target if is_locked() else null


func is_locked() -> bool:
	return _engaged and is_instance_valid(_target) and _target.is_alive()


## 印を出す位置（描画に合わせてならした、相手の胸の高さ）。対象が無ければ INF。
func get_target_point() -> Vector3:
	return get_point(_target) if is_locked() else Vector3.INF


## 印を出す画面の位置（ビューポートの座標）。対象が無いか、カメラの後ろなら INF。
func get_screen_position() -> Vector2:
	var point := get_target_point()
	var camera := _rig.get_camera() if _rig != null else null
	if camera == null or not point.is_finite() or camera.is_position_behind(point):
		return Vector2.INF
	return camera.unproject_position(point)


static func get_point(actor: ActorBase) -> Vector3:
	return actor.get_global_transform_interpolated().origin + Vector3.UP * actor.lock_height


# --- 中身 ---

func _set_target(target: ActorBase) -> void:
	_hidden = 0.0
	if target == _target and _engaged == (target != null):
		return
	_target = target
	_engaged = target != null
	target_changed.emit(target)
	Events.lock_target_changed.emit(target)


## 点数の最も高い相手。angle は、画面の中央からの角度の上限。いなければ null。
func _pick(reach: float, angle: float) -> ActorBase:
	var best: ActorBase = null
	var best_score := -INF
	for actor: ActorBase in _get_candidates(reach):
		var away := _get_view_angle(actor)
		if away > angle:
			continue
		var score := _tuning.lock_center_weight * (1.0 - away / angle) \
				+ (1.0 - _tuning.lock_center_weight) * (1.0 - _get_distance(actor) / reach)
		if score > best_score:
			best = actor
			best_score = score
	return best


## 主人公から reach メートル以内で、遮られていない相手。
func _get_candidates(reach: float) -> Array[ActorBase]:
	var found: Array[ActorBase] = []
	for node: Node in get_tree().get_nodes_in_group(LOCKABLE):
		var actor := node as ActorBase
		if _is_candidate(actor) and _get_distance(actor) <= reach and _can_see(actor):
			found.append(actor)
	return found


func _is_candidate(actor: ActorBase) -> bool:
	return is_instance_valid(actor) and actor.is_inside_tree() and actor.is_in_group(LOCKABLE) \
			and actor.is_alive() and not actor.is_queued_for_deletion()


func _get_distance(actor: ActorBase) -> float:
	return _player.global_position.distance_to(actor.global_position)


## 主人公の頭かカメラの、どちらかから見えていればよい。
func _can_see(actor: ActorBase) -> bool:
	var space := _player.get_world_3d().direct_space_state
	var point := get_point(actor)
	for eye: Vector3 in [_player.global_position + Vector3.UP * _tuning.height, _rig.get_camera().global_position]:
		if space.intersect_ray(PhysicsRayQueryParameters3D.create(eye, point, WALL_MASK)).is_empty():
			return true
	return false


## 画面の中央からの角度。度。
func _get_view_angle(actor: ActorBase) -> float:
	var camera := _rig.get_camera()
	return rad_to_deg((-camera.global_basis.z).angle_to(get_point(actor) - camera.global_position))


## 画面の中央からの、横の角度。度。右が正。
func _get_side_angle(actor: ActorBase) -> float:
	var local := _rig.get_flat_basis().inverse() * (get_point(actor) - _rig.get_camera().global_position)
	return rad_to_deg(atan2(local.x, -local.z))
