class_name LockOnController
extends Node
## ロックオンと左右の切替（architecture.md 5.4、combat.md 10 章）。CameraRig の子 LockOn。
# STUB: CAM-2 … 今は何も狙わず、安全な既定値を返す。

@warning_ignore_start("unused_parameter", "unused_signal")

signal target_changed(target: ActorBase)


## 対象が無ければカメラを背後へ戻す。
func toggle() -> void:
	pass


## -1 左、+1 右。
func cycle(direction: int) -> void:
	pass


func release() -> void:
	pass


## 無ければ null。
func get_target() -> ActorBase:
	return null


func is_locked() -> bool:
	return false
