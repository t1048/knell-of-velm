class_name AnimDriver
extends Node3D
## アニメーションの再生（architecture.md 4.6）。ActorBase の子 Visual に付ける。
# STUB: CORE-8 … 今は何も再生せず、安全な既定値を返す。

@warning_ignore_start("unused_parameter", "unused_signal")

signal action_event(event_name: StringName, value: String)  ## 技の events（9.2）
signal action_finished(clip: StringName)


func setup(character_id: StringName) -> void:
	pass


func play_loop(clip: StringName, speed_scale: float = 1.0, blend: float = 0.15) -> void:
	pass


func play_action(move: MoveData, blend: float = 0.08) -> void:
	pass


## 技でない 1 回再生。
func play_clip(clip: StringName, blend: float = 0.10) -> void:
	pass


## ガードなどを上半身へ重ねる。
func set_upper_body(clip: StringName, weight: float) -> void:
	pass


## 溜めの姿勢で止める。
func hold(active: bool) -> void:
	pass


func set_frozen(frozen: bool) -> void:
	pass


## 今の技の経過秒。
func get_time() -> float:
	return 0.0


func has_clip(clip: StringName) -> bool:
	return false


## slot は &"WeaponR" か &"WeaponL"。
func attach_weapon(slot: StringName, scene: PackedScene) -> void:
	pass


## 無ければ null。
func get_skeleton() -> Skeleton3D:
	return null
