class_name ShownItem
extends Node3D
## 拾う前から見えている品（台に刺さった大鉈など）。見た目だけで、拾うのは隣に置いた Pickup。拾った印が立つと消える。

@export var part: PackedScene  ## 品の .glb
@export var flag_id: StringName  ## Pickup と同じ印


func _ready() -> void:
	if GameState.has_flag(flag_id):
		queue_free()
		return
	add_child(part.instantiate())
	Events.flag_changed.connect(_on_flag_changed)


func _on_flag_changed(flag: StringName, value: bool) -> void:
	if value and flag == flag_id:
		hide()
