class_name RoomOccluder
extends OccluderInstance3D
## 部屋の床と壁の、遮る形。tools/world/build_level.gd が作る。
## 形の資源（ArrayOccluder3D）は場面に保存せず、木に入ってから作る。エンジンの遮る形の ID は、裏のスレッドで作ると、
## 本体のスレッドで前の区域を片付けるのと重なって壊れる（"Attempting to initialize the wrong RID"）。

@export var vertices: PackedVector3Array
@export var indices: PackedInt32Array


func _enter_tree() -> void:
	if occluder == null:
		var shape := ArrayOccluder3D.new()
		shape.set_arrays(vertices, indices)
		occluder = shape
