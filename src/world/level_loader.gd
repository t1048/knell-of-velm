class_name LevelLoader
extends Node
## 区域の読み込みと入れ替え（architecture.md 5.9・11 章）。World の下に置く。
# STUB: WLD-2 … 今は何も読み込まない。

@warning_ignore_start("unused_parameter", "unused_signal")

signal region_ready(region_id: StringName)


## 裏で読む。
func preload_region(region_id: StringName) -> void:
	pass


## 足して、前の区域を外す。await できる。
func enter_region(region_id: StringName) -> void:
	pass


## 無ければ null。
func get_current() -> LevelRoot:
	return null


func is_ready(region_id: StringName) -> bool:
	return false
