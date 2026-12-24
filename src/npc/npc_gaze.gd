class_name NpcGaze
extends Node
## 話せる人の首を、相手のほうへ少し向ける。AnimDriver がその刻みの姿勢を決めた後に、首と頭だけを回して足す。
## 腰から下と手は動かさない（網・槌・杖から手が離れる）。クリップのうなずきと目をそらす動きは、残した上に重ねる。

const HEAD := &"Head"
const NECK := &"Neck"
const NECK_SHARE := 0.45  ## 向きのうち、首の付け根で曲げる割合
const EASE := 0.22  ## 向き終えるまでの、おおよその秒
const BEHIND := 110.0  ## これより後ろの相手は見ない 度
const RAISE_LIMIT := 40.0  ## 上げ下げの上限 度

var _skeleton: Skeleton3D
var _limit: float = 0.0
var _point: Vector3
var _turn_goal: float = 0.0
var _lift_goal: float = 0.0
var _turn: float = 0.0
var _lift: float = 0.0
var _yaw: float = 0.0  ## 今の横の角度。相手が動いても、急に振り向かない


func _init() -> void:
	process_physics_priority = 10  # AnimDriver の後


func setup(skeleton: Skeleton3D, limit: float) -> void:
	_skeleton = skeleton
	_limit = deg_to_rad(limit)


## turn は横へ向ける割合、lift は顔の上げ下げを相手に合わせる割合（0 なら、クリップの上げ下げのまま）。どちらも 0〜1。
func watch(point: Vector3, turn: float, lift: float) -> void:
	_point = point
	_turn_goal = turn
	_lift_goal = lift


## 仕事へ戻る。
func rest() -> void:
	_turn_goal = 0.0
	_lift_goal = 0.0


func _physics_process(delta: float) -> void:
	if _skeleton == null:
		return
	var share := 1.0 - exp(-delta / (EASE * 0.5))
	var head := _skeleton.find_bone(HEAD)
	var neck := _skeleton.find_bone(NECK)
	var pose := _skeleton.get_bone_global_pose(head)
	var to := _skeleton.global_transform.affine_inverse() * _point - pose.origin
	var aim := atan2(to.x, to.z)  # モデルの正面は +Z
	var seen := absf(aim) < deg_to_rad(BEHIND)
	_turn = lerpf(_turn, _turn_goal if seen else 0.0, share)
	_lift = lerpf(_lift, _lift_goal if seen else 0.0, share)
	_yaw = lerpf(_yaw, clampf(aim, -_limit, _limit) if seen else 0.0, share)
	if _turn < 0.002 and _lift < 0.002:
		return
	# 今の顔の向き。基準の姿勢では正面を向いている
	var face := (pose.basis * _skeleton.get_bone_global_rest(head).basis.inverse() * Vector3.BACK).normalized()
	var raise := clampf(atan2(to.y, Vector2(to.x, to.z).length()) - asin(clampf(face.y, -1.0, 1.0)),
			-deg_to_rad(RAISE_LIMIT), deg_to_rad(RAISE_LIMIT)) * _lift
	var side := face.cross(Vector3.UP).normalized()
	_bend(neck, side, raise * NECK_SHARE, _yaw * _turn * NECK_SHARE)
	_bend(head, side, raise * (1.0 - NECK_SHARE), _yaw * _turn * (1.0 - NECK_SHARE))


## 骨を、体から見た軸で回す。子の骨は一緒に動くので、頭は首の分の残りだけ回す。
func _bend(bone: int, side: Vector3, raise: float, yaw: float) -> void:
	var turn := Basis(Vector3.UP, yaw) * Basis(side, raise)
	var parent := _skeleton.get_bone_global_pose(_skeleton.get_bone_parent(bone)).basis
	var now := _skeleton.get_bone_global_pose(bone).basis
	_skeleton.set_bone_pose_rotation(bone, (parent.inverse() * turn * now).get_rotation_quaternion())
