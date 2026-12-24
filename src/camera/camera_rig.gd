class_name CameraRig
extends Node3D
## 背後から追うカメラ（architecture.md 5.4、combat.md 10 章）。シーンは src/camera/camera_rig.tscn。
# STUB: CAM-1 … 今は追わず、シーンに置いた位置から動かない。

@warning_ignore_start("unused_parameter")


func setup(target: Player) -> void:
	pass


## 移動入力をワールドの向きへ直す。水平の回転だけ。
func get_flat_basis() -> Basis:
	return Basis(Vector3.UP, global_rotation.y)


## 復帰・移動の直後。
func snap_behind() -> void:
	pass


## strength は 0〜1。
func shake(strength: float, seconds: float) -> void:
	pass


## 演出。null で戻す。
func set_override(point: Node3D, blend: float = 0.6) -> void:
	pass


func get_camera() -> Camera3D:
	return get_node(^"Camera") as Camera3D


func get_lock_on() -> LockOnController:
	return get_node(^"LockOn") as LockOnController
