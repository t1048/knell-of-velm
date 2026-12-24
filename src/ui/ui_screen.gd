class_name UiScreen
extends Control
## すべての画面の親（architecture.md 5.5）。開け閉めは UiRoot が行う。
# STUB: UI-2 … 今は表示の切り替えだけ。フォーカスの移動とポーズはまだ無い。

@warning_ignore_start("unused_parameter")

@export var pauses_game: bool = true


func open(params: Dictionary) -> void:
	show()


func close() -> void:
	hide()


## コントローラーの最初の位置。押せる物が無い画面は null。
func get_first_focus() -> Control:
	return null


## true なら閉じる。
func on_cancel() -> bool:
	return true
