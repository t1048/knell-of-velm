class_name IzelBlades
extends Node
## 両手の塩の刃の出し入れ。割合 0 = しまった、1 = 全部。イゼルの子。
## 太さが先に出て、長さが後から伸びる。見た目だけで、判定は縮まない骨 WeaponR・WeaponL に付いている（izel.tscn）。
## 骨の拡大率はクリップに無いので、姿勢が決まった後に毎刻み入れる。

const BONES: Array[StringName] = [&"BladeR", &"BladeL"]
const MESH := "Blades"
const THIN := 0.01  ## 0 にすると骨の向きが失われる
const HALF := Vector3(0.0, 0.55, 0.0)  ## 刃の真ん中。握りから m
const TIP := Vector3(0.0, 1.05, 0.0)

var _anim: AnimDriver
var _skeleton: Skeleton3D
var _mesh: Node3D
var _share: float = 1.0
var _goal: float = 1.0
var _rate: float = 0.0  ## 1 秒に動く割合


func _init() -> void:
	process_physics_priority = 10  # AnimDriver の後


func setup(anim: AnimDriver) -> void:
	_anim = anim
	_skeleton = anim.get_skeleton()
	_mesh = anim.find_child(MESH, true, false) as Node3D
	if _skeleton == null or _mesh == null or _skeleton.find_bone(BONES[0]) < 0:
		push_error("IzelBlades: 刃のメッシュか骨が無い")
		_skeleton = null


## すぐにその割合にする。
func put(share: float) -> void:
	_share = share
	_goal = share
	_show()


func move_to(share: float, seconds: float) -> void:
	if seconds <= 0.0:
		put(share)
		return
	_goal = share
	_rate = absf(share - _share) / seconds


## 刃の上の点（世界）。side は 0 = 右、1 = 左。
func get_point(side: int, along: Vector3 = TIP) -> Vector3:
	var bone := _skeleton.find_bone(&"WeaponR" if side == 0 else &"WeaponL")
	return _skeleton.global_transform * (_skeleton.get_bone_global_pose(bone).orthonormalized() * along)


func _physics_process(delta: float) -> void:
	if _skeleton == null or (get_parent() as ActorBase).is_frozen():
		return
	if _share != _goal:
		_share = move_toward(_share, _goal, _rate * delta)
	_show()


func _show() -> void:
	if _skeleton == null:
		return
	var thick := minf(1.0, 0.25 + _share * 1.5)
	var size := Vector3(thick, _share, thick).max(Vector3.ONE * THIN)
	for bone: StringName in BONES:
		_skeleton.set_bone_pose_scale(_skeleton.find_bone(bone), size)
	_mesh.visible = _share > 0.0
