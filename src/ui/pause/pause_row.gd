class_name PauseRow
extends UiItem
## ポーズの一覧の 1 行（docs/design/ui.md 6.3）。UiItem に、右の小さな言葉と小さな鐘を足したもの。
## 押しても何も起きない行（inert）は、決定の音も鳴らさない。理由（reason）は、行の下でなく右の中身に出す。

const BELL := 30.0
const RIGHT := 16.0  ## 右の端から値まで
const GAP := 24.0

var id: StringName
var inert: bool = false
var tag: String:  ## 値の左に出す小さな言葉（使用中）
	set(value):
		tag = value
		queue_redraw()
var bell: bool = false:  ## まだ読んでいない印
	set(value):
		bell = value
		queue_redraw()


func _init(of_id: StringName, label: String) -> void:
	super(label)
	id = of_id


func accept() -> void:
	if reason != "":
		AudioManager.play_ui(&"ui_denied")
		denied.emit()
	elif not inert:
		super()


func _draw_face() -> void:
	super()
	var middle := size.y * 0.5
	var right := size.x - RIGHT
	if value_text != "":
		right -= UiStyle.get_text_width(value_text, UiStyle.SIZE_BODY) + GAP
	if tag != "":
		UiStyle.draw_text(self, tag, Vector2(right, middle), UiStyle.SIZE_NOTE, UiStyle.TEXT, HORIZONTAL_ALIGNMENT_RIGHT)
	if bell:
		UiShapes.draw_bell(self, Vector2(right - BELL * 0.5, middle - BELL * 0.5), BELL, UiStyle.ROPE, UiStyle.PANEL)
