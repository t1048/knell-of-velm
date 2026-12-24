class_name ShownItem
extends Node3D
## 拾う前から見えている品（台に刺さった大鉈など）。見た目だけで、拾うのは隣に置いた Pickup。拾った印が立つと消える。

@export var part: PackedScene  ## 品の .glb
@export var flag_id: StringName  ## Pickup と同じ印
@export_range(0, 20) var light_layer: int = 0  ## この品だけを照らす光のための、描く層を足す。0 なら足さない


func _ready() -> void:
	if GameState.has_flag(flag_id):
		queue_free()
		return
	var look := part.instantiate()
	add_child(look)
	if light_layer > 0:
		for node: Node in look.find_children("*", "MeshInstance3D", true, false):
			(node as MeshInstance3D).set_layer_mask_value(light_layer, true)
	Events.flag_changed.connect(_on_flag_changed)


func _on_flag_changed(flag: StringName, value: bool) -> void:
	if value and flag == flag_id:
		hide()
