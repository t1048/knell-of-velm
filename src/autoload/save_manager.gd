extends Node
## 3 枠のファイルの読み書き（architecture.md 5.8・10 章）。
# STUB: SAV-2 … 今は何も書かず、どの枠も空と答える。

@warning_ignore_start("unused_parameter", "unused_signal")

signal saved(slot: int)
signal save_failed(slot: int, reason: String)


## state は "empty"・"ok"・"broken"。
func get_slot_info(slot: int) -> Dictionary:
	return {"state": "empty", "level": 0, "region": &"", "play_seconds": 0.0, "saved_at": ""}


func save_slot(slot: int) -> bool:
	return false


## 成功すると GameState に入る。
func load_slot(slot: int) -> bool:
	return false


func delete_slot(slot: int) -> void:
	pass


## 1〜3。無ければ 0。
func get_active_slot() -> int:
	return 0


func set_active_slot(slot: int) -> void:
	pass


## 1 秒以内の重複はまとめる。
func request_autosave() -> void:
	pass
