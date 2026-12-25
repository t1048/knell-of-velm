extends Node
## 背中から見て分かる、大きなひと息。今の動きの上に、胸を反らせ、肩と頭を上げる分だけを足す。EndingActor の子に置き、合図 draw で始める。

const LIFTS: Dictionary[StringName, float] = {&"Chest": 5.0, &"UpperChest": 6.0, &"Neck": 5.0, &"Head": 8.0}  ## 反らす度
const SHOULDERS: Dictionary[StringName, float] = {&"LeftShoulder": 11.0, &"RightShoulder": -11.0}  ## 肩を上げる度

@export var draw_time: float = 1.7  ## 吸い切るまで 秒
@export var shoulders: float = 1.0  ## 肩を上げる割合。手に物を持つ人は 0

var _time: float = 0.0


func _init() -> void:
	process_physics_priority = 10  # 体の姿勢が決まった後


func _ready() -> void:
	set_physics_process(false)


## 息を吸い始める。
func draw() -> void:
	_time = 0.0
	set_physics_process(true)


func _physics_process(delta: float) -> void:
	_time += delta
	var share := smoothstep(0.0, draw_time, _time)
	var skeleton := (get_parent() as EndingActor).get_anim().get_skeleton()
	for bone: StringName in LIFTS:
		_bend(skeleton, bone, Basis(Vector3.LEFT, deg_to_rad(LIFTS[bone]) * share))
	for bone: StringName in SHOULDERS:
		_bend(skeleton, bone, Basis(Vector3.BACK, deg_to_rad(SHOULDERS[bone]) * share * shoulders))


## 骨を、体から見た軸で回す。
func _bend(skeleton: Skeleton3D, bone_name: StringName, turn: Basis) -> void:
	var bone := skeleton.find_bone(bone_name)
	var parent := skeleton.get_bone_global_pose(skeleton.get_bone_parent(bone)).basis
	var now := skeleton.get_bone_global_pose(bone).basis
	skeleton.set_bone_pose_rotation(bone, (parent.inverse() * turn * now).get_rotation_quaternion())
