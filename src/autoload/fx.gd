extends Node
## 粒子などの効果のプール（architecture.md 5.11）。
# STUB: FX-1 … 今は何も出さない。無い効果は debug ビルドで 1 回だけ警告する。

@warning_ignore_start("unused_parameter")

var _warned: Dictionary[StringName, bool] = {}


func spawn(id: StringName, position: Vector3, direction: Vector3 = Vector3.UP) -> void:
	_warn_missing(id)


func attach(id: StringName, to: Node3D, seconds: float) -> void:
	_warn_missing(id)


## 防げない攻撃の赤橙の光。
func warn_flash(actor: ActorBase, seconds: float) -> void:
	pass


func _warn_missing(id: StringName) -> void:
	if OS.is_debug_build() and not _warned.has(id):
		_warned[id] = true
		push_warning("Fx: 無い効果: " + id)
