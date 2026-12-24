class_name PausePage
extends Control
## ポーズの札 1 枚の中身（docs/design/ui.md 6.3）。一覧に何を並べるかを答え、選んだ物の中身を右に出す。
## 一覧の行と選択は PauseScreen が持つ。札を開くたびに新しく作るので、前の札の様子は残らない。
## 自分の左上が、一覧の左上（160, 208）。大きさは 1600 × 712。

signal changed  ## 進行を変えた。一覧と中身を読み直してほしい

const RIGHT := Rect2(824, 0, 776, 712)  ## 中身の場所
const LIST_WIDE := 760.0

var ui: UiRoot  ## PauseScreen が入れる


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE


## 一覧に並べる物。空なら「まだ何もない」になる。
func get_ids() -> Array[StringName]:
	return []


## 行の名前・値・印を、今の進行に合わせる。
func fill(_row: PauseRow) -> void:
	pass


## 選んだ物の中身を右に出す。
func show_item(_id: StringName) -> void:
	pass


## 決定で起きることの文言のキー。何も起きない物は &""。
func get_action(_id: StringName) -> StringName:
	return &""


## 決定。get_action が &"" でない物だけに来る。
func use(_id: StringName) -> void:
	pass


## 一覧の幅。
func get_list_wide() -> float:
	return LIST_WIDE


## 送れる長い文。無ければ null。
func get_scroll() -> ScrollText:
	return null
