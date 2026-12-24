extends Node
## 槍兵が膝をつき、槍を床に寝かせて置く。膝をつく動きは rise の逆回し、槍と右腕はここで骨を書く。EndingActor（still）の子。

const CLIP := &"rise"
const KNEEL := Vector2(0.95, 0.0)  ## rise の、始めの秒 → 終わりの秒
const KNEEL_TIME := 0.9
const LAY := Vector2(0.30, 1.35)  ## 槍を寝かせ始める秒と、床に着く秒
const FLOOR := Vector3(-0.16, 0.05, 0.62)  ## 置いた槍の握りの位置（モデルの m。+Z が前、−X が右）
const ALONG := Vector3(0.93, 0.0, 0.37)  ## 置いた槍の、穂先の向き
const HAND_LIFT := 0.07  ## 手は槍の上に載る m
const SPEAR := &"WeaponR"
const ARM: Array[StringName] = [&"RightUpperArm", &"RightLowerArm", &"RightHand"]

var _time: float = 0.0

@onready var _actor := get_parent() as EndingActor


func _init() -> void:
	process_physics_priority = 10  # 体の姿勢が決まった後


## 画の始まりに呼ぶ。
func start() -> void:
	_time = 0.0
	_pose()


func _physics_process(delta: float) -> void:
	_time += delta
	_pose()
	var share := smoothstep(0.0, 1.0, _time / KNEEL_TIME)
	_actor.get_anim().hold_pose(CLIP, lerpf(KNEEL.x, KNEEL.y, share))  # 次の刻みの姿勢


func _pose() -> void:
	var skeleton := _actor.get_anim().get_skeleton()
	var spear := skeleton.find_bone(SPEAR)
	var hand := skeleton.find_bone(ARM[2])
	var held := skeleton.get_bone_global_pose(spear)
	var grip := skeleton.get_bone_global_pose(hand).affine_inverse() * held
	var along := ALONG.normalized()
	var flat := Basis(along.cross(Vector3.UP), along, Vector3.UP).orthonormalized()
	var share := smoothstep(LAY.x, LAY.y, _time)
	var turn := held.basis.orthonormalized().get_rotation_quaternion().slerp(flat.get_rotation_quaternion(), share)
	var laid := Transform3D(Basis(turn), held.origin.lerp(FLOOR, share))
	_reach(skeleton, (laid * grip.affine_inverse()).origin.lerp(FLOOR + Vector3.UP * HAND_LIFT, share))
	skeleton.set_bone_pose(spear, skeleton.get_bone_global_pose(hand).affine_inverse() * laid)


## 右腕の 2 本の骨を曲げて、手首を to へ届かせる。肘の向きは、元の姿勢の側のまま。
func _reach(skeleton: Skeleton3D, to: Vector3) -> void:
	var bones: Array[int] = []
	for bone: StringName in ARM:
		bones.append(skeleton.find_bone(bone))
	var shoulder := skeleton.get_bone_global_pose(bones[0]).origin
	var elbow := skeleton.get_bone_global_pose(bones[1]).origin
	var wrist := skeleton.get_bone_global_pose(bones[2]).origin
	var upper := shoulder.distance_to(elbow)
	var lower := elbow.distance_to(wrist)
	var way := (to - shoulder).normalized()
	var reach := clampf(shoulder.distance_to(to), absf(upper - lower) + 0.01, upper + lower - 0.004)
	var out := (elbow - shoulder).slide(way).normalized()
	var along := (upper * upper + reach * reach - lower * lower) / (2.0 * reach)
	var bent := shoulder + way * along + out * sqrt(maxf(upper * upper - along * along, 0.0))
	_swing(skeleton, bones[0], elbow - shoulder, bent - shoulder)
	var now := skeleton.get_bone_global_pose(bones[2]).origin - skeleton.get_bone_global_pose(bones[1]).origin
	_swing(skeleton, bones[1], now, shoulder + way * reach - bent)


func _swing(skeleton: Skeleton3D, bone: int, before: Vector3, after: Vector3) -> void:
	var turn := Basis(Quaternion(before.normalized(), after.normalized()))
	var parent := skeleton.get_bone_global_pose(skeleton.get_bone_parent(bone)).basis
	var now := skeleton.get_bone_global_pose(bone).basis
	skeleton.set_bone_pose_rotation(bone, (parent.inverse() * turn * now).get_rotation_quaternion())
