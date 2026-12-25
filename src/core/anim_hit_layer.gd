class_name AnimHitLayer
extends RefCounted
## ひるまない軽い攻撃を受けたときの上体だけの短い揺れ（ENM-6b）。
## AnimDriver がクリップと上半身を重ねた後に、胸と頭だけを当たった向きへ傾ける。
## 技の判定（active）の間は 0 にして武器の通り道を変えず、続けて当たっても積もらない。

const CHEST := &"UpperChest"
const CHEST_FALLBACK := &"Chest"
const HEAD := &"Head"
const CHEST_SHARE := 0.55  ## 胸と頭で分ける割合。子は一緒に動くので合計が 1.0 倍になる

var _skeleton: Skeleton3D
var _chest: int = -1
var _head: int = -1
var _active: bool = false
var _time: float = 0.0
var _in_time: float = 0.05
var _out_time: float = 0.18
var _peak: float = 0.0
var _axis: Vector3 = Vector3.LEFT


func _init(skeleton: Skeleton3D) -> void:
	_skeleton = skeleton
	_chest = skeleton.find_bone(CHEST)
	if _chest < 0:
		_chest = skeleton.find_bone(CHEST_FALLBACK)
	_head = skeleton.find_bone(HEAD)


## 当たった向き（ワールド）へ上体を傾ける揺れを始める。続けて呼ばれても積もらずやり直す。
func trigger(world_direction: Vector3, angle_deg: float, times: Vector2) -> void:
	if _skeleton == null or angle_deg <= 0.0:
		return
	var local_dir := _skeleton.global_transform.basis.inverse() * world_direction
	local_dir.y = 0.0
	local_dir = local_dir.normalized() if local_dir.length_squared() > 0.0001 else Vector3.FORWARD
	_axis = Vector3.UP.cross(local_dir).normalized()
	_peak = deg_to_rad(angle_deg)
	_in_time = maxf(times.x, 0.001)
	_out_time = maxf(times.y, 0.001)
	_time = 0.0
	_active = true


func reset() -> void:
	_active = false
	_time = 0.0


## AnimDriver._apply_pose から毎刻み呼ぶ。suppressed が true（技の active 中）なら骨を触らない。
func apply(delta: float, suppressed: bool) -> void:
	if not _active or delta <= 0.0:
		return
	_time += delta
	var total := _in_time + _out_time
	if _time >= total:
		_active = false
		return
	if suppressed:
		return
	var weight := sin((_time / _in_time) * PI * 0.5) if _time < _in_time \
			else cos(((_time - _in_time) / _out_time) * PI * 0.5)
	var angle := _peak * clampf(weight, 0.0, 1.0)
	_bend(_chest, _axis, angle * CHEST_SHARE)
	_bend(_head, _axis, angle * (1.0 - CHEST_SHARE))


## 骨を、Skeleton から見た軸で回す（NpcGaze._bend と同じ手順）。
func _bend(bone: int, axis: Vector3, angle: float) -> void:
	if bone < 0 or absf(angle) < 0.0001:
		return
	var turn := Basis(axis, angle)
	var parent_id := _skeleton.get_bone_parent(bone)
	var parent := _skeleton.get_bone_global_pose(parent_id).basis if parent_id >= 0 else Basis.IDENTITY
	var now := _skeleton.get_bone_global_pose(bone).basis
	_skeleton.set_bone_pose_rotation(bone, (parent.inverse() * turn * now).get_rotation_quaternion())
