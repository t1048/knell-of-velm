class_name LevelRoot
extends Node3D
## 各区域のシーンの根（architecture.md 5.9）。子ノードの形は全区域で同じ。
# STUB: WLD-2 … 今は目印を探さず、敵も戻さない。

@warning_ignore_start("unused_parameter")

@export var region_id: StringName


## Markers の下の Marker3D の位置。
func get_marker(marker_id: StringName) -> Transform3D:
	return Transform3D.IDENTITY


## 敵を戻す。倒したボスは戻さない。
func reset_actors() -> void:
	pass


## EnemyDirector が無ければ null。
func get_director() -> EnemyDirector:
	return get_node_or_null(^"EnemyDirector") as EnemyDirector
