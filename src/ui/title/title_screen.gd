class_name TitleScreen
extends UiScreen
## 題の画面（docs/design/ui.md 6.1）。遊べる記録があれば「続きから」を出し、それを選んでおく。

const ROWS := Rect2(160, 540, 620, UiItem.ROW)
const NAME_SIZE := 112
const SUB_GAP := 8.0  ## 副題の字の間

var _latest: int = 0  ## 「続きから」の枠。無ければ 0
var _resume := UiItem.new()
var _rows: Array[UiItem] = []
var _rope := UiRope.new()


func _init() -> void:
	super()
	pauses_game = false
	open_sound = &""


func open(params: Dictionary) -> void:
	super(params)
	var backdrop := TitleBackdrop.new()
	backdrop.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(backdrop)
	move_child(backdrop, 0)
	put(_rope, Rect2())
	var name_part := put(Control.new(), Rect2(160, 200, 1100, 230))
	name_part.draw.connect(_draw_name.bind(name_part))
	_add_row(_resume, DataDB.get_text(&"title_continue"), _on_resume)
	_add_row(UiItem.new(), DataDB.get_text(&"slot_empty"), _on_new)
	_add_row(UiItem.new(), DataDB.get_text(&"slots_title"), _on_slots)
	_add_row(UiItem.new(), DataDB.get_text(&"title_settings"), func() -> void: ui.open_screen(&"settings"))
	_add_row(UiItem.new(), DataDB.get_text(&"title_quit"), _on_quit)
	var bar := put(HintBar.new(), Rect2(160, 964, 1600, 56)) as HintBar
	bar.set_hints([[&"ui_accept", &"hint_accept"]])
	_refresh()


## 旅を消して戻ってきたときのため、読み直す。
func on_revealed() -> void:
	_refresh()


## B では閉じない。「終了」へ選択を移すだけ。
func on_cancel() -> bool:
	select(_rows[-1])
	return false


func _add_row(row: UiItem, text: String, action: Callable) -> void:
	row.text = text
	row.accepted.connect(action)
	_rows.append(row)
	put(row, ROWS)


## 記録を読み直して、並べ直す。「続きから」が無ければ、残りを上へ詰める。
func _refresh() -> void:
	_latest = SaveManager.get_latest_slot()
	_resume.visible = _latest != 0
	if _latest != 0:
		var info := SaveManager.get_slot_info(_latest)
		_resume.value_text = SlotCard.get_place(info)
	var y := ROWS.position.y
	for row: UiItem in _rows:
		if row.visible:
			row.position.y = y
			y += UiItem.ROW
	_rope.position = Vector2(118, -200)  # 画面の上の外から下がる
	_rope.size = Vector2(24, y + 200.0)


func _draw_name(on: Control) -> void:
	# 題は大きいので、文字の大きさの設定を掛けない
	var font := UiStyle.get_font()
	var base := Vector2(0, 112)
	var title := DataDB.get_text(&"title_name")
	on.draw_string_outline(font, base, title, HORIZONTAL_ALIGNMENT_LEFT, -1, NAME_SIZE, 14, Color(UiStyle.PANEL, 0.55))
	on.draw_string(font, base, title, HORIZONTAL_ALIGNMENT_LEFT, -1, NAME_SIZE, UiStyle.TEXT)
	var x := 8.0
	for letter: String in DataDB.get_text(&"title_sub"):
		UiStyle.draw_text(on, letter, Vector2(x, 192), UiStyle.SIZE_BODY, UiStyle.ROPE)
		x += UiStyle.get_text_width(letter, UiStyle.SIZE_BODY) + SUB_GAP


func _on_resume() -> void:
	Game.continue_game(_latest)
	if SaveManager.get_active_slot() != _latest:  # 開いている間に壊れた
		_refresh()
		ui.open_screen(&"slots")


## 空の枠があれば、すぐ始める。無ければ、消す枠を選んでもらう。
func _on_new() -> void:
	for slot: int in range(1, SaveManager.SLOTS + 1):
		if SaveManager.get_slot_info(slot)["state"] == "empty":
			Game.new_game(slot)
			return
	ui.open_screen(&"slots", {"replace": true})


func _on_slots() -> void:
	ui.open_screen(&"slots")


func _on_quit() -> void:
	if await ui.ask(&"confirm_quit"):
		await ui.fade_out(0.3)
		Game.quit_game()
